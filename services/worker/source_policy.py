"""Append-only, fail-closed source/area policy snapshots.

This module stores reviewed operator assertions. It does not fetch or verify
provider terms, coverage, pricing, access, or legal permissions, and makes no
network requests. No policy is active unless an operator explicitly records a
complete APPROVED revision and every requested scope field matches exactly.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

from services.worker.area_geometry import AreaGeometryError, canonical_area_geometry
from services.worker.private_storage import ensure_private_sqlite_path


_SCHEMA_VERSION = 1
_APPLICATION_ID = 0x46505750
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_REVIEWER = re.compile(r"[a-z][a-z0-9._-]{0,62}\Z")
_SECRET_FIELD = re.compile(
    r"(authorization|api[_-]?key|access[_-]?token|refresh[_-]?token|"
    r"password|passwd|secret|credential|private[_-]?key)",
    re.IGNORECASE,
)
_POLICY_FIELDS_V1 = frozenset({
    "schema_version", "policy_id", "revision", "status", "source_id",
    "product_id", "area_id", "area_sha256", "access_mode",
    "terms_evidence", "coverage_evidence", "access_evidence", "cost_evidence", "quota_evidence", "attribution",
    "retain_source_bytes", "retain_normalized_records",
    "retain_receipt_metadata", "publish_record_level", "publish_aggregates",
    "retention_days", "max_requests_per_cycle", "max_transfer_bytes_per_cycle",
    "max_storage_bytes", "max_vendor_cost_minor", "currency",
    "valid_from", "expires_at", "approved_by", "approved_at",
})
_POLICY_FIELDS_V2 = _POLICY_FIELDS_V1 | {"area_geometry"}
_EVIDENCE_FIELDS = frozenset({"uri", "sha256", "reviewed_at", "reviewed_by"})
_RIGHTS = frozenset({"UNKNOWN", "ALLOW", "DENY"})
_STATUSES = frozenset({"PROPOSED", "APPROVED", "SUSPENDED", "WITHDRAWN"})
_ACCESS_MODES = frozenset({"UNKNOWN", "PUBLIC", "ACCOUNT", "API_KEY", "MANUAL"})


class PolicyError(ValueError):
    """A policy is malformed or cannot authorize acquisition."""


class PolicyConflict(PolicyError):
    """An immutable policy revision already exists with different content."""


class PolicyDenied(PolicyError):
    """No current, approved policy matches the requested acquisition scope."""


def _no_secret_fields(value: Any, path: str = "policy") -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise PolicyError("Policy object keys must be strings.")
            if _SECRET_FIELD.search(key):
                raise PolicyError(f"Secret-like field is not permitted in {path}.")
            _no_secret_fields(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for nested in value:
            _no_secret_fields(nested, path)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PolicyError("Policy JSON contains a duplicate field.")
        result[key] = value
    return result


def _timestamp(value: Any, label: str, *, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value or len(value) > 64:
        raise PolicyError(f"{label} must be an ISO 8601 timestamp with a timezone.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise PolicyError(f"{label} must be an ISO 8601 timestamp with a timezone.") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PolicyError(f"{label} must include a timezone.")
    return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise PolicyError(f"{label} must be a stable non-secret identifier.")
    return value


def _reviewer(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _REVIEWER.fullmatch(value):
        raise PolicyError(f"{label} must be a pseudonymous lower-case identifier.")
    return value


def _bounded_int(value: Any, label: str, *, minimum: int, maximum: int, optional: bool = False) -> int | None:
    if value is None and optional:
        return None
    if type(value) is not int or value < minimum or value > maximum:
        raise PolicyError(f"{label} must be an integer from {minimum} through {maximum}.")
    return value


@dataclass(frozen=True)
class EvidenceReference:
    uri: str
    sha256: str
    reviewed_at: str
    reviewed_by: str

    @classmethod
    def parse(cls, value: Any, label: str) -> EvidenceReference | None:
        if value is None:
            return None
        if not isinstance(value, Mapping) or set(value) != _EVIDENCE_FIELDS:
            raise PolicyError(f"{label} must contain exactly a URI, digest, review time, and reviewer.")
        uri = value["uri"]
        try:
            parts = urlsplit(uri) if isinstance(uri, str) else None
        except ValueError:
            parts = None
        if (
            parts is None or parts.scheme != "https" or not parts.hostname
            or parts.username or parts.password or parts.query or parts.fragment
        ):
            raise PolicyError(f"{label}.uri must be a credential-free HTTPS evidence URL without query or fragment.")
        digest = value["sha256"]
        if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
            raise PolicyError(f"{label}.sha256 must be a lowercase SHA-256 digest.")
        reviewed_at = _timestamp(value["reviewed_at"], f"{label}.reviewed_at")
        reviewed_by = _reviewer(value["reviewed_by"], f"{label}.reviewed_by")
        return cls(uri=uri, sha256=digest, reviewed_at=reviewed_at or "", reviewed_by=reviewed_by)

    def as_dict(self) -> dict[str, str]:
        return {
            "uri": self.uri,
            "sha256": self.sha256,
            "reviewed_at": self.reviewed_at,
            "reviewed_by": self.reviewed_by,
        }


@dataclass(frozen=True)
class SourcePolicy:
    schema_version: int
    policy_id: str
    revision: int
    status: str
    source_id: str
    product_id: str
    area_id: str
    area_sha256: str
    area_geometry_json: str | None
    access_mode: str
    terms_evidence: EvidenceReference | None
    coverage_evidence: EvidenceReference | None
    access_evidence: EvidenceReference | None
    cost_evidence: EvidenceReference | None
    quota_evidence: EvidenceReference | None
    attribution: str | None
    retain_source_bytes: str
    retain_normalized_records: str
    retain_receipt_metadata: str
    publish_record_level: str
    publish_aggregates: str
    retention_days: int | None
    max_requests_per_cycle: int
    max_transfer_bytes_per_cycle: int
    max_storage_bytes: int
    max_vendor_cost_minor: int | None
    currency: str | None
    valid_from: str | None
    expires_at: str | None
    approved_by: str | None
    approved_at: str | None

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> SourcePolicy:
        if not isinstance(value, Mapping):
            raise PolicyError("Policy must be a JSON object.")
        _no_secret_fields(value)
        schema_version = value.get("schema_version")
        if type(schema_version) is not int or schema_version not in {1, 2}:
            raise PolicyError("Unsupported source policy schema version.")
        expected_fields = _POLICY_FIELDS_V1 if schema_version == 1 else _POLICY_FIELDS_V2
        if set(value) != expected_fields:
            raise PolicyError("Policy fields do not match the supported schema.")
        policy_id = _identifier(value["policy_id"], "policy_id")
        source_id = _identifier(value["source_id"], "source_id")
        product_id = _identifier(value["product_id"], "product_id")
        area_id = _identifier(value["area_id"], "area_id")
        revision = _bounded_int(value["revision"], "revision", minimum=1, maximum=1_000_000)
        status = value["status"]
        if not isinstance(status, str) or status not in _STATUSES:
            raise PolicyError("Unsupported policy status.")
        area_sha256 = value["area_sha256"]
        if not isinstance(area_sha256, str) or not _DIGEST.fullmatch(area_sha256):
            raise PolicyError("area_sha256 must fingerprint the exact reviewed area.")
        area_geometry_json = None
        if schema_version == 2:
            try:
                area_geometry_json, geometry_sha256 = canonical_area_geometry(value["area_geometry"])
            except (AreaGeometryError, TypeError, ValueError):
                raise PolicyError("area_geometry must be valid, canonicalizable WGS84 GeoJSON.") from None
            if not hmac.compare_digest(area_sha256, geometry_sha256):
                raise PolicyError("area_sha256 must match the exact canonical area_geometry.")
        access_mode = value["access_mode"]
        if not isinstance(access_mode, str) or access_mode not in _ACCESS_MODES:
            raise PolicyError("Unsupported access_mode.")
        terms = EvidenceReference.parse(value["terms_evidence"], "terms_evidence")
        coverage = EvidenceReference.parse(value["coverage_evidence"], "coverage_evidence")
        access_evidence = EvidenceReference.parse(value["access_evidence"], "access_evidence")
        cost_evidence = EvidenceReference.parse(value["cost_evidence"], "cost_evidence")
        quota_evidence = EvidenceReference.parse(value["quota_evidence"], "quota_evidence")
        attribution = value["attribution"]
        if attribution is not None and (not isinstance(attribution, str) or not attribution.strip() or len(attribution) > 1000):
            raise PolicyError("attribution must be a non-empty bounded string or null.")
        rights = {}
        for field in ("retain_source_bytes", "retain_normalized_records", "retain_receipt_metadata",
                      "publish_record_level", "publish_aggregates"):
            if not isinstance(value[field], str) or value[field] not in _RIGHTS:
                raise PolicyError(f"{field} must be UNKNOWN, ALLOW, or DENY.")
            rights[field] = value[field]
        retention_days = _bounded_int(value["retention_days"], "retention_days", minimum=1, maximum=36500, optional=True)
        requests = _bounded_int(value["max_requests_per_cycle"], "max_requests_per_cycle", minimum=0, maximum=10000)
        transfer = _bounded_int(value["max_transfer_bytes_per_cycle"], "max_transfer_bytes_per_cycle", minimum=0, maximum=10_000_000_000)
        storage = _bounded_int(value["max_storage_bytes"], "max_storage_bytes", minimum=0, maximum=100_000_000_000)
        cost = _bounded_int(value["max_vendor_cost_minor"], "max_vendor_cost_minor", minimum=0, maximum=10_000_000_000, optional=True)
        currency = value["currency"]
        if currency is not None and (not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency)):
            raise PolicyError("currency must be a three-letter uppercase code or null.")
        valid_from = _timestamp(value["valid_from"], "valid_from", optional=True)
        expires_at = _timestamp(value["expires_at"], "expires_at", optional=True)
        approved_by = value["approved_by"]
        if approved_by is not None:
            approved_by = _reviewer(approved_by, "approved_by")
        approved_at = _timestamp(value["approved_at"], "approved_at", optional=True)

        policy = cls(
            schema_version=schema_version, policy_id=policy_id, revision=revision or 0, status=status,
            source_id=source_id, product_id=product_id, area_id=area_id,
            area_sha256=area_sha256, area_geometry_json=area_geometry_json, access_mode=access_mode,
            terms_evidence=terms, coverage_evidence=coverage,
            access_evidence=access_evidence, cost_evidence=cost_evidence, quota_evidence=quota_evidence,
            attribution=attribution, retain_source_bytes=rights["retain_source_bytes"],
            retain_normalized_records=rights["retain_normalized_records"],
            retain_receipt_metadata=rights["retain_receipt_metadata"],
            publish_record_level=rights["publish_record_level"],
            publish_aggregates=rights["publish_aggregates"],
            retention_days=retention_days, max_requests_per_cycle=requests or 0,
            max_transfer_bytes_per_cycle=transfer or 0, max_storage_bytes=storage or 0,
            max_vendor_cost_minor=cost, currency=currency, valid_from=valid_from,
            expires_at=expires_at, approved_by=approved_by, approved_at=approved_at,
        )
        policy._validate_complete_approval()
        return policy

    @classmethod
    def from_json(cls, content: bytes | str) -> SourcePolicy:
        if isinstance(content, bytes):
            if not 0 < len(content) <= 256 * 1024:
                raise PolicyError("Policy JSON size is invalid.")
            try:
                raw = content.decode("utf-8")
            except UnicodeDecodeError:
                raise PolicyError("Policy must be valid UTF-8 JSON.") from None
        elif isinstance(content, str) and 0 < len(content.encode("utf-8")) <= 256 * 1024:
            raw = content
        else:
            raise PolicyError("Policy JSON size is invalid.")
        try:
            value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=lambda _: (_ for _ in ()).throw(PolicyError("Non-finite JSON number is invalid.")))
        except (json.JSONDecodeError, RecursionError):
            raise PolicyError("Policy JSON is invalid.") from None
        return cls.from_mapping(value)

    def _validate_complete_approval(self) -> None:
        if self.status != "APPROVED":
            return
        required = (
            self.terms_evidence, self.coverage_evidence, self.access_evidence,
            self.cost_evidence,
            self.quota_evidence, self.attribution,
            self.valid_from, self.expires_at, self.approved_by, self.approved_at,
            self.max_vendor_cost_minor, self.currency,
        )
        if any(value is None for value in required):
            raise PolicyError("APPROVED policy requires reviewed terms, coverage, access, cost, quota, attribution, dates, and an approval actor.")
        if self.access_mode == "UNKNOWN":
            raise PolicyError("APPROVED policy requires a verified access mode.")
        if any(getattr(self, field) == "UNKNOWN" for field in (
            "retain_source_bytes", "retain_normalized_records", "retain_receipt_metadata",
            "publish_record_level", "publish_aggregates",
        )):
            raise PolicyError("APPROVED policy must resolve every retention and publication right.")
        if self.retain_receipt_metadata != "ALLOW":
            raise PolicyError("APPROVED acquisition policy must allow receipt metadata retention.")
        if (
            any(getattr(self, field) == "ALLOW" for field in (
                "retain_source_bytes", "retain_normalized_records", "retain_receipt_metadata",
            ))
            and self.retention_days is None
        ):
            raise PolicyError("Allowed retained data requires an explicit retention period.")
        if self.max_requests_per_cycle < 1 or self.max_transfer_bytes_per_cycle < 1 or self.max_storage_bytes < 1:
            raise PolicyError("APPROVED policy requires positive request, transfer, and storage budgets.")
        starts = datetime.fromisoformat((self.valid_from or "").replace("Z", "+00:00"))
        ends = datetime.fromisoformat((self.expires_at or "").replace("Z", "+00:00"))
        if starts >= ends:
            raise PolicyError("Policy validity window must be non-empty.")
        approved = datetime.fromisoformat((self.approved_at or "").replace("Z", "+00:00"))
        if approved >= ends:
            raise PolicyError("Policy approval must precede policy expiry.")
        for evidence in (self.terms_evidence, self.coverage_evidence, self.access_evidence,
                         self.cost_evidence, self.quota_evidence):
            reviewed = datetime.fromisoformat(evidence.reviewed_at.replace("Z", "+00:00"))
            if reviewed > approved:
                raise PolicyError("Evidence must be reviewed no later than policy approval.")

    def as_dict(self) -> dict[str, Any]:
        value = {
            "schema_version": self.schema_version, "policy_id": self.policy_id, "revision": self.revision,
            "status": self.status, "source_id": self.source_id, "product_id": self.product_id,
            "area_id": self.area_id, "area_sha256": self.area_sha256, "access_mode": self.access_mode,
            "terms_evidence": self.terms_evidence.as_dict() if self.terms_evidence else None,
            "coverage_evidence": self.coverage_evidence.as_dict() if self.coverage_evidence else None,
            "access_evidence": self.access_evidence.as_dict() if self.access_evidence else None,
            "cost_evidence": self.cost_evidence.as_dict() if self.cost_evidence else None,
            "quota_evidence": self.quota_evidence.as_dict() if self.quota_evidence else None,
            "attribution": self.attribution, "retain_source_bytes": self.retain_source_bytes,
            "retain_normalized_records": self.retain_normalized_records,
            "retain_receipt_metadata": self.retain_receipt_metadata,
            "publish_record_level": self.publish_record_level, "publish_aggregates": self.publish_aggregates,
            "retention_days": self.retention_days, "max_requests_per_cycle": self.max_requests_per_cycle,
            "max_transfer_bytes_per_cycle": self.max_transfer_bytes_per_cycle,
            "max_storage_bytes": self.max_storage_bytes, "max_vendor_cost_minor": self.max_vendor_cost_minor,
            "currency": self.currency, "valid_from": self.valid_from, "expires_at": self.expires_at,
            "approved_by": self.approved_by, "approved_at": self.approved_at,
        }
        if self.schema_version == 2:
            value["area_geometry"] = json.loads(self.area_geometry_json or "null")
        return value

    @property
    def area_geometry(self) -> dict[str, Any] | None:
        """Return a fresh copy so callers cannot mutate the immutable policy snapshot."""
        if self.area_geometry_json is None:
            return None
        value = json.loads(self.area_geometry_json)
        return value if isinstance(value, dict) else None

    def canonical_json(self) -> str:
        return json.dumps(self.as_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    def fingerprint(self) -> str:
        return hashlib.sha256(self.canonical_json().encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class PolicySnapshot:
    policy: SourcePolicy
    sha256: str
    recorded_at: str


class SourcePolicyRegistry:
    """Append-only SQLite snapshots. No network access or provider activation."""

    def __init__(
        self, database: str | Path, *, demo_database: str | Path | None = None,
        queue_database: str | Path | None = None,
    ):
        if str(database) == ":memory:":
            raise ValueError("Use a private file-backed policy registry.")
        self.database = Path(database)
        if self.database.is_symlink():
            raise ValueError("Policy registry database cannot be a symbolic link.")
        protected: list[Path] = []
        default_demo = Path(__file__).resolve().parents[2] / "data" / "local" / "forestproof.db"
        protected.append(Path(demo_database) if demo_database else default_demo)
        configured_demo = os.getenv("FORESTPROOF_SQLITE_PATH")
        if configured_demo:
            protected.append(Path(configured_demo))
        if queue_database:
            protected.append(Path(queue_database))
        target = self.database.resolve(strict=False)
        if any(target == path.resolve(strict=False) for path in protected):
            raise ValueError("Policy registry must be separate from DEMO and worker queue storage.")

    def _connect(self) -> sqlite3.Connection:
        ensure_private_sqlite_path(self.database)
        connection = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def prepare(self) -> None:
        if self.database.exists():
            with closing(self._connect()) as db:
                app_id = db.execute("PRAGMA application_id").fetchone()[0]
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if (app_id, version) != (_APPLICATION_ID, _SCHEMA_VERSION):
                    raise RuntimeError("Policy registry database has an unsupported identity or schema.")
            return
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute(
                    "CREATE TABLE policy_revisions ("
                    "policy_id TEXT NOT NULL, revision INTEGER NOT NULL, payload_json TEXT NOT NULL, "
                    "sha256 TEXT NOT NULL, recorded_at TEXT NOT NULL, "
                    "PRIMARY KEY (policy_id, revision))"
                )
                db.execute(
                    "CREATE TRIGGER policy_revisions_no_update BEFORE UPDATE ON policy_revisions "
                    "BEGIN SELECT RAISE(ABORT, 'policy revisions are append-only'); END"
                )
                db.execute(
                    "CREATE TRIGGER policy_revisions_no_delete BEFORE DELETE ON policy_revisions "
                    "BEGIN SELECT RAISE(ABORT, 'policy revisions are append-only'); END"
                )
                db.execute(f"PRAGMA application_id = {_APPLICATION_ID}")
                db.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def record(self, policy: SourcePolicy, *, recorded_at: datetime) -> str:
        if not isinstance(policy, SourcePolicy):
            raise PolicyError("A validated SourcePolicy is required.")
        policy = SourcePolicy.from_mapping(policy.as_dict())
        if (not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None
                or recorded_at.utcoffset() is None):
            raise PolicyError("recorded_at must include a timezone.")
        stamp = recorded_at.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        payload = policy.canonical_json()
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        self.prepare()
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                existing = db.execute(
                    "SELECT payload_json, sha256 FROM policy_revisions WHERE policy_id = ? AND revision = ?",
                    (policy.policy_id, policy.revision),
                ).fetchone()
                if existing is not None:
                    if existing != (payload, digest):
                        raise PolicyConflict("Policy revision already exists with different content.")
                    db.commit()
                    return "unchanged"
                previous = db.execute(
                    "SELECT MAX(revision) FROM policy_revisions WHERE policy_id = ?", (policy.policy_id,)
                ).fetchone()[0]
                expected = 1 if previous is None else previous + 1
                if policy.revision != expected:
                    raise PolicyError("Policy revisions must be recorded in order without gaps.")
                db.execute(
                    "INSERT INTO policy_revisions VALUES (?, ?, ?, ?, ?)",
                    (policy.policy_id, policy.revision, payload, digest, stamp),
                )
                db.commit()
                return "inserted"
            except BaseException:
                db.rollback()
                raise

    def get(self, policy_id: str, revision: int | None = None) -> PolicySnapshot | None:
        if not isinstance(policy_id, str) or not _IDENTIFIER.fullmatch(policy_id):
            raise PolicyError("policy_id must be a stable identifier.")
        if revision is not None and (type(revision) is not int or revision < 1):
            raise PolicyError("revision must be a positive integer.")
        self.prepare()
        with closing(self._connect()) as db:
            if revision is None:
                row = db.execute(
                    "SELECT payload_json, sha256, recorded_at FROM policy_revisions "
                    "WHERE policy_id = ? ORDER BY revision DESC LIMIT 1", (policy_id,),
                ).fetchone()
            else:
                row = db.execute(
                    "SELECT payload_json, sha256, recorded_at FROM policy_revisions "
                    "WHERE policy_id = ? AND revision = ?", (policy_id, revision),
                ).fetchone()
        if row is None:
            return None
        try:
            policy = SourcePolicy.from_json(row[0])
        except PolicyError as error:
            raise PolicyError("Stored policy snapshot failed its integrity check.") from error
        computed = hashlib.sha256(row[0].encode("utf-8")).hexdigest()
        if computed != row[1] or policy.fingerprint() != computed:
            raise PolicyError("Stored policy snapshot failed its integrity check.")
        return PolicySnapshot(policy=policy, sha256=computed, recorded_at=row[2])

    def authorize(
        self, *, policy_id: str, revision: int, source_id: str, product_id: str,
        area_id: str, area_sha256: str, now: datetime,
    ) -> PolicySnapshot:
        snapshot = self.get(policy_id, revision)
        latest = self.get(policy_id)
        if snapshot is None or latest is None:
            raise PolicyDenied("No policy exists for the requested source.")
        if snapshot.policy.revision != latest.policy.revision:
            raise PolicyDenied("The requested policy revision is superseded.")
        policy = snapshot.policy
        if policy.status != "APPROVED":
            raise PolicyDenied("The current source policy is not approved.")
        if (not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None):
            raise PolicyDenied("An explicit timezone is required for policy evaluation.")
        instant = now.astimezone(timezone.utc)
        starts = datetime.fromisoformat((policy.valid_from or "").replace("Z", "+00:00"))
        ends = datetime.fromisoformat((policy.expires_at or "").replace("Z", "+00:00"))
        if not starts <= instant < ends:
            raise PolicyDenied("The source policy is outside its approved validity window.")
        requested = (source_id, product_id, area_id, area_sha256)
        approved = (policy.source_id, policy.product_id, policy.area_id, policy.area_sha256)
        if requested != approved:
            raise PolicyDenied("The source, product, or exact reviewed area does not match policy.")
        return snapshot
