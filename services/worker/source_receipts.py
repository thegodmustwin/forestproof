"""Immutable, content-verified source receipts for the private worker store.

The receipt ledger shares the queue database so a receipt, job completion and
source checkpoint can commit in one SQLite transaction. This is storage
groundwork for bounded records, not a provider adapter or production store.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_CHECK_CODE = re.compile(r"[A-Z][A-Z0-9_]{0,63}\Z")
_MEDIA_TYPE = re.compile(r"application/(?:json|octet-stream)\Z")
_MAX_PAYLOAD_BYTES = 32 * 1024 * 1024
_MAX_NORMALIZED_BYTES = 64 * 1024
_FIELDS_V1 = frozenset({
    "schema_version", "receipt_id", "source_id", "product_id", "area_id",
    "area_sha256", "source_record_id", "source_version", "observed_at",
    "acquired_at", "policy_id", "policy_revision", "policy_sha256",
    "validator_id", "validator_version", "quality_status", "quality_checks",
    "media_type", "payload_sha256", "payload_bytes",
})
_FIELDS_V2 = _FIELDS_V1 | {"normalized_observation"}
_SENSITIVE_KEY = re.compile(
    r"(authorization|api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret|credential|private[_-]?key)",
    re.IGNORECASE,
)


class ReceiptError(ValueError):
    """A source receipt is malformed or cannot be retained."""


class ReceiptConflict(ReceiptError):
    """An immutable source version already exists with different bytes."""


class ReceiptIntegrityError(ReceiptError):
    """A stored receipt does not match its recorded content digest."""


class ReceiptStorageLimitExceeded(ReceiptError):
    """Retaining this receipt would exceed the policy storage cap."""


def _identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ReceiptError(f"{name} must be a stable, non-secret identifier.")
    return value


def _digest(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _DIGEST.fullmatch(value):
        raise ReceiptError(f"{name} must be a lowercase SHA-256 digest.")
    return value


def _timestamp(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ReceiptError(f"{name} must be an ISO 8601 timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ReceiptError(f"{name} must be an ISO 8601 timestamp.") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ReceiptError(f"{name} must include a timezone.")
    return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _canonical(value: Mapping[str, Any]) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise ReceiptError("Receipt metadata must contain JSON-compatible values.") from error


def _reject_sensitive_keys(value: Any, path: str = "normalized_observation") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if not isinstance(key, str) or _SENSITIVE_KEY.search(key):
                raise ReceiptError("Normalized observation contains a prohibited field.")
            _reject_sensitive_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_sensitive_keys(child, f"{path}[{index}]")


@dataclass(frozen=True)
class SourceReceipt:
    receipt_id: str
    source_id: str
    product_id: str
    area_id: str
    area_sha256: str
    source_record_id: str
    source_version: str
    observed_at: str
    acquired_at: str
    policy_id: str
    policy_revision: int
    policy_sha256: str
    validator_id: str
    validator_version: str
    quality_status: str
    quality_checks: tuple[str, ...]
    media_type: str
    payload_sha256: str
    payload_bytes: int
    payload: bytes = field(repr=False, compare=False)
    normalized_observation_json: str | None = field(default=None, repr=False, compare=False)

    @classmethod
    def create(
        cls,
        *,
        source_id: str,
        product_id: str,
        area_id: str,
        area_sha256: str,
        source_record_id: str,
        source_version: str,
        observed_at: str,
        acquired_at: str,
        policy_id: str,
        policy_revision: int,
        policy_sha256: str,
        validator_id: str,
        validator_version: str,
        quality_status: str,
        quality_checks: list[str] | tuple[str, ...],
        media_type: str,
        payload: bytes,
        normalized_observation: Mapping[str, Any] | None = None,
    ) -> SourceReceipt:
        source_id = _identifier(source_id, "source_id")
        product_id = _identifier(product_id, "product_id")
        area_id = _identifier(area_id, "area_id")
        source_record_id = _identifier(source_record_id, "source_record_id")
        source_version = _identifier(source_version, "source_version")
        policy_id = _identifier(policy_id, "policy_id")
        validator_id = _identifier(validator_id, "validator_id")
        validator_version = _identifier(validator_version, "validator_version")
        area_sha256 = _digest(area_sha256, "area_sha256")
        policy_sha256 = _digest(policy_sha256, "policy_sha256")
        observed_at = _timestamp(observed_at, "observed_at")
        acquired_at = _timestamp(acquired_at, "acquired_at")
        if datetime.fromisoformat(observed_at.replace("Z", "+00:00")) > datetime.fromisoformat(
            acquired_at.replace("Z", "+00:00")
        ):
            raise ReceiptError("acquired_at cannot precede observed_at.")
        if type(policy_revision) is not int or policy_revision < 1:
            raise ReceiptError("policy_revision must be a positive integer.")
        if not isinstance(quality_status, str) or quality_status not in {"PASS", "REVIEW", "FAIL"}:
            raise ReceiptError("quality_status must be PASS, REVIEW, or FAIL.")
        if not isinstance(quality_checks, (list, tuple)) or not quality_checks or len(quality_checks) > 64:
            raise ReceiptError("quality_checks must contain 1 to 64 check codes.")
        checks = tuple(quality_checks)
        if any(not isinstance(code, str) or not _CHECK_CODE.fullmatch(code) for code in checks):
            raise ReceiptError("quality_checks must contain uppercase codes, not free text.")
        if len(set(checks)) != len(checks):
            raise ReceiptError("quality_checks cannot contain duplicates.")
        if not isinstance(media_type, str) or not _MEDIA_TYPE.fullmatch(media_type):
            raise ReceiptError("media_type must be application/json or application/octet-stream.")
        if not isinstance(payload, bytes) or not payload:
            raise ReceiptError("payload must be non-empty bytes.")
        if len(payload) > _MAX_PAYLOAD_BYTES:
            raise ReceiptError(f"payload exceeds the {_MAX_PAYLOAD_BYTES}-byte receipt limit.")
        normalized_json: str | None = None
        if normalized_observation is not None:
            if not isinstance(normalized_observation, Mapping) or not normalized_observation:
                raise ReceiptError("normalized_observation must be a non-empty JSON object.")
            _reject_sensitive_keys(normalized_observation)
            normalized_json = _canonical(normalized_observation)
            if len(normalized_json.encode("utf-8")) > _MAX_NORMALIZED_BYTES:
                raise ReceiptError("normalized_observation exceeds the supported size limit.")
        identity = {
            "area_id": area_id,
            "area_sha256": area_sha256,
            "policy_id": policy_id,
            "policy_revision": policy_revision,
            "product_id": product_id,
            "source_id": source_id,
            "source_record_id": source_record_id,
            "source_version": source_version,
        }
        receipt_id = hashlib.sha256(_canonical(identity).encode("utf-8")).hexdigest()
        return cls(
            receipt_id=receipt_id,
            source_id=source_id,
            product_id=product_id,
            area_id=area_id,
            area_sha256=area_sha256,
            source_record_id=source_record_id,
            source_version=source_version,
            observed_at=observed_at,
            acquired_at=acquired_at,
            policy_id=policy_id,
            policy_revision=policy_revision,
            policy_sha256=policy_sha256,
            validator_id=validator_id,
            validator_version=validator_version,
            quality_status=quality_status,
            quality_checks=checks,
            media_type=media_type,
            payload_sha256=hashlib.sha256(payload).hexdigest(),
            payload_bytes=len(payload),
            payload=payload,
            normalized_observation_json=normalized_json,
        )

    @property
    def normalized_observation(self) -> dict[str, Any] | None:
        if self.normalized_observation_json is None:
            return None
        return json.loads(self.normalized_observation_json)

    @property
    def normalized_observation_sha256(self) -> str | None:
        if self.normalized_observation_json is None:
            return None
        return hashlib.sha256(self.normalized_observation_json.encode("utf-8")).hexdigest()

    def as_dict(self) -> dict[str, Any]:
        metadata = {
            "schema_version": 2 if self.normalized_observation_json is not None else 1,
            "receipt_id": self.receipt_id,
            "source_id": self.source_id,
            "product_id": self.product_id,
            "area_id": self.area_id,
            "area_sha256": self.area_sha256,
            "source_record_id": self.source_record_id,
            "source_version": self.source_version,
            "observed_at": self.observed_at,
            "acquired_at": self.acquired_at,
            "policy_id": self.policy_id,
            "policy_revision": self.policy_revision,
            "policy_sha256": self.policy_sha256,
            "validator_id": self.validator_id,
            "validator_version": self.validator_version,
            "quality_status": self.quality_status,
            "quality_checks": list(self.quality_checks),
            "media_type": self.media_type,
            "payload_sha256": self.payload_sha256,
            "payload_bytes": self.payload_bytes,
        }
        if self.normalized_observation_json is not None:
            metadata["normalized_observation"] = self.normalized_observation
        return metadata

    def canonical_json(self) -> str:
        return _canonical(self.as_dict())

    def envelope_sha256(self) -> str:
        return hashlib.sha256(self.canonical_json().encode("utf-8")).hexdigest()

    @classmethod
    def from_stored(cls, metadata_json: str, payload: bytes, envelope_sha256: str) -> SourceReceipt:
        try:
            metadata = json.loads(metadata_json)
        except (TypeError, json.JSONDecodeError) as error:
            raise ReceiptIntegrityError("Stored receipt metadata is not valid JSON.") from error
        if not isinstance(metadata, dict) or type(metadata.get("schema_version")) is not int:
            raise ReceiptIntegrityError("Stored receipt metadata has an unsupported shape.")
        schema_version = metadata["schema_version"]
        expected_fields = _FIELDS_V1 if schema_version == 1 else _FIELDS_V2 if schema_version == 2 else None
        if expected_fields is None or set(metadata) != expected_fields:
            raise ReceiptIntegrityError("Stored receipt metadata has an unsupported shape.")
        if _canonical(metadata) != metadata_json:
            raise ReceiptIntegrityError("Stored receipt metadata is not canonical.")
        try:
            restored = cls.create(
                source_id=metadata["source_id"],
                product_id=metadata["product_id"],
                area_id=metadata["area_id"],
                area_sha256=metadata["area_sha256"],
                source_record_id=metadata["source_record_id"],
                source_version=metadata["source_version"],
                observed_at=metadata["observed_at"],
                acquired_at=metadata["acquired_at"],
                policy_id=metadata["policy_id"],
                policy_revision=metadata["policy_revision"],
                policy_sha256=metadata["policy_sha256"],
                validator_id=metadata["validator_id"],
                validator_version=metadata["validator_version"],
                quality_status=metadata["quality_status"],
                quality_checks=metadata["quality_checks"],
                media_type=metadata["media_type"],
                payload=payload,
                normalized_observation=metadata.get("normalized_observation"),
            )
        except ReceiptError as error:
            raise ReceiptIntegrityError("Stored receipt failed validation.") from error
        if restored.canonical_json() != metadata_json or restored.receipt_id != metadata["receipt_id"]:
            raise ReceiptIntegrityError("Stored receipt identity or payload digest does not match.")
        if restored.envelope_sha256() != envelope_sha256:
            raise ReceiptIntegrityError("Stored receipt envelope digest does not match.")
        return restored


def prepare_receipt_schema(connection: sqlite3.Connection) -> None:
    """Create receipt tables on the queue connection before worker use."""
    connection.execute(
        """CREATE TABLE IF NOT EXISTS source_receipts (
            receipt_id TEXT PRIMARY KEY,
            policy_id TEXT NOT NULL,
            source_id TEXT NOT NULL,
            product_id TEXT NOT NULL,
            area_id TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            envelope_sha256 TEXT NOT NULL,
            payload_sha256 TEXT NOT NULL,
            payload_bytes INTEGER NOT NULL CHECK (payload_bytes > 0),
            payload BLOB NOT NULL,
            recorded_at TEXT NOT NULL
        )"""
    )
    connection.execute(
        """CREATE INDEX IF NOT EXISTS idx_source_receipts_policy
           ON source_receipts(policy_id, recorded_at)"""
    )
    connection.execute(
        """CREATE TRIGGER IF NOT EXISTS source_receipts_no_update
           BEFORE UPDATE ON source_receipts
           BEGIN SELECT RAISE(ABORT, 'source receipts are append-only'); END"""
    )
    connection.execute(
        """CREATE TRIGGER IF NOT EXISTS source_receipts_no_delete
           BEFORE DELETE ON source_receipts
           BEGIN SELECT RAISE(ABORT, 'source receipts are append-only'); END"""
    )


def insert_receipt(
    connection: sqlite3.Connection,
    receipt: SourceReceipt,
    *,
    max_storage_bytes: int,
    recorded_at: str,
) -> bool:
    """Insert an immutable receipt in the caller's transaction; return False for exact replay."""
    if not isinstance(receipt, SourceReceipt):
        raise ReceiptError("A validated SourceReceipt is required.")
    checked = SourceReceipt.create(
        source_id=receipt.source_id,
        product_id=receipt.product_id,
        area_id=receipt.area_id,
        area_sha256=receipt.area_sha256,
        source_record_id=receipt.source_record_id,
        source_version=receipt.source_version,
        observed_at=receipt.observed_at,
        acquired_at=receipt.acquired_at,
        policy_id=receipt.policy_id,
        policy_revision=receipt.policy_revision,
        policy_sha256=receipt.policy_sha256,
        validator_id=receipt.validator_id,
        validator_version=receipt.validator_version,
        quality_status=receipt.quality_status,
        quality_checks=receipt.quality_checks,
        media_type=receipt.media_type,
        payload=receipt.payload,
        normalized_observation=receipt.normalized_observation,
    )
    if checked.canonical_json() != receipt.canonical_json() or checked.payload != receipt.payload:
        raise ReceiptError("Receipt object failed revalidation.")
    if type(max_storage_bytes) is not int or max_storage_bytes < 0:
        raise ReceiptError("max_storage_bytes must be a non-negative integer.")
    if not isinstance(recorded_at, str) or not recorded_at.endswith("Z"):
        raise ReceiptError("recorded_at must be a normalized UTC timestamp.")
    metadata_json = receipt.canonical_json()
    envelope_sha256 = receipt.envelope_sha256()
    existing = connection.execute(
        "SELECT metadata_json, envelope_sha256, payload_sha256, payload_bytes, payload "
        "FROM source_receipts WHERE receipt_id = ?",
        (receipt.receipt_id,),
    ).fetchone()
    if existing is not None:
        if (
            existing[0] != metadata_json
            or existing[1] != envelope_sha256
            or existing[2] != receipt.payload_sha256
            or existing[3] != receipt.payload_bytes
            or bytes(existing[4]) != receipt.payload
        ):
            raise ReceiptConflict("The same source identity was received with different content or metadata.")
        return False

    retained = connection.execute(
        "SELECT COALESCE(SUM(payload_bytes), 0) FROM source_receipts WHERE policy_id = ?",
        (receipt.policy_id,),
    ).fetchone()[0]
    if retained + receipt.payload_bytes > max_storage_bytes:
        raise ReceiptStorageLimitExceeded("Receipt storage would exceed the approved policy cap.")

    connection.execute(
        """INSERT INTO source_receipts(
            receipt_id, policy_id, source_id, product_id, area_id, metadata_json,
            envelope_sha256, payload_sha256, payload_bytes, payload, recorded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            receipt.receipt_id, receipt.policy_id, receipt.source_id, receipt.product_id,
            receipt.area_id, metadata_json, envelope_sha256, receipt.payload_sha256,
            receipt.payload_bytes, sqlite3.Binary(receipt.payload), recorded_at,
        ),
    )
    return True


class SourceReceiptStore:
    """Read/verify the immutable receipt ledger sharing the worker queue database."""

    def __init__(
        self,
        database: str | Path,
        *,
        queue_database: str | Path,
        demo_database: str | Path | None = None,
    ):
        self.database = Path(database)
        queue_path = Path(queue_database).resolve(strict=False)
        target = self.database.resolve(strict=False)
        if target != queue_path:
            raise ValueError("Receipt ledger and queue must share one database for atomic completion.")
        if self.database.is_symlink():
            raise ValueError("Receipt database cannot be a symbolic link.")
        default_demo = Path(__file__).resolve().parents[2] / "data" / "local" / "forestproof.db"
        configured_demo = Path(demo_database) if demo_database is not None else default_demo
        if target == configured_demo.resolve(strict=False):
            raise ValueError("Receipt database must be separate from DEMO case storage.")
        configured_path = os.getenv("FORESTPROOF_SQLITE_PATH")
        if configured_path and target == Path(configured_path).resolve(strict=False):
            raise ValueError("Receipt database must be separate from configured DEMO case storage.")

    def _connection(self) -> sqlite3.Connection:
        if not self.database.exists():
            raise RuntimeError("Initialize the worker queue before reading receipts.")
        connection = sqlite3.connect(self.database, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def get(self, receipt_id: str) -> SourceReceipt | None:
        if not isinstance(receipt_id, str) or not _DIGEST.fullmatch(receipt_id):
            raise ReceiptError("receipt_id must be a SHA-256 identifier.")
        with closing(self._connection()) as connection:
            row = connection.execute(
                """SELECT receipt_id, policy_id, source_id, product_id, area_id,
                          metadata_json, envelope_sha256, payload_sha256, payload_bytes, payload
                   FROM source_receipts WHERE receipt_id = ?""",
                (receipt_id,),
            ).fetchone()
        if row is None:
            return None
        payload = bytes(row["payload"])
        receipt = SourceReceipt.from_stored(row["metadata_json"], payload, row["envelope_sha256"])
        if (
            row["receipt_id"] != receipt.receipt_id
            or (row["policy_id"], row["source_id"], row["product_id"], row["area_id"])
            != (receipt.policy_id, receipt.source_id, receipt.product_id, receipt.area_id)
            or row["payload_sha256"] != receipt.payload_sha256
            or row["payload_bytes"] != receipt.payload_bytes
        ):
            raise ReceiptIntegrityError("Stored source payload digest or length does not match.")
        return receipt

    def summary(self) -> dict[str, int]:
        with closing(self._connection()) as connection:
            row = connection.execute(
                "SELECT COUNT(*), COALESCE(SUM(payload_bytes), 0) FROM source_receipts"
            ).fetchone()
        return {"receipt_count": int(row[0]), "retained_payload_bytes": int(row[1])}
