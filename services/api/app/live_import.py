"""Policy-bound bridge from a completed worker job into the private LIVE store.

The browser supplies only a worker job id. Source identity, normalized values,
receipt bytes, quality and policy scope are read and verified server-side.
This module does not perform provider network access or schedule workers.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sqlite3
import stat
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from services.worker.area_geometry import AreaGeometryError, geometry_is_within_area
from services.worker.ingestion_queue import JobQueue
from services.worker.source_policy import PolicyError, SourcePolicyRegistry
from services.worker.source_receipts import ReceiptError, ReceiptIntegrityError, SourceReceipt, SourceReceiptStore
from services.worker.trusted_validators import TrustedSourceValidatorRegistry, TrustedValidatorError

from .config import Settings
from .models import Geometry
from .source_provenance import SourceProvenance
from .store import Store


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_JOB_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_QUALITY_FLAG = re.compile(r"[A-Z][A-Z0-9_]{0,63}\Z")
_PROVIDER_ATTRIBUTE = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")
_SENSITIVE_PROVIDER_ATTRIBUTE = re.compile(
    r"(authorization|api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret|credential|private[_-]?key)",
    re.IGNORECASE,
)
_QUEUE_TABLES = frozenset({
    "queue_control", "ingestion_jobs", "source_checkpoints", "queue_audit_events", "source_receipts",
})


class LiveImportError(RuntimeError):
    """Sanitized, user-safe refusal from the private LIVE import boundary."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class LiveImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    worker_job_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class NormalizedObservation(BaseModel):
    """Small source-neutral envelope that preserves provider-specific semantics."""

    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: Literal[1]
    observation_type: str = Field(min_length=1, max_length=64, pattern=r"^[A-Z][A-Z0-9_]{0,63}$")
    classification: str = Field(min_length=1, max_length=128)
    confidence_value: float | None = Field(..., ge=0, le=1)
    confidence_meaning: str | None = Field(..., min_length=1, max_length=160)
    spatial_resolution_meters: float | None = Field(..., gt=0, le=1_000_000)
    published_at: str | None = Field(..., max_length=64)
    forest_classification: str | None = Field(..., min_length=1, max_length=128)
    quality_flags: list[str] = Field(min_length=1, max_length=50)
    provider_attributes: dict[str, str | int | float | bool | None] = Field(default_factory=dict, max_length=24)
    geometry: Geometry
    record_key_kind: Literal["PROVIDER_NATIVE", "DERIVED_CELL"]

    @field_validator("classification", "confidence_meaning", "forest_classification")
    @classmethod
    def nonblank_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Text fields cannot be blank")
        return value

    @field_validator("published_at")
    @classmethod
    def published_time_has_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("published_at must be an ISO 8601 timestamp") from error
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("published_at must include a timezone")
        return value

    @field_validator("quality_flags")
    @classmethod
    def safe_quality_flags(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not _QUALITY_FLAG.fullmatch(value) for value in values):
            raise ValueError("quality_flags must be unique, bounded check codes")
        prohibited = {"DEMO_DATA", "NOT_A_LIVE_DETECTION"}
        if any(value in prohibited or value.startswith("FIXTURE_") for value in values):
            raise ValueError("Synthetic flags cannot be imported as LIVE evidence")
        return values

    @field_validator("provider_attributes")
    @classmethod
    def bounded_provider_attributes(cls, values: dict[str, str | int | float | bool | None]) -> dict[str, str | int | float | bool | None]:
        if len(values) > 24:
            raise ValueError("provider_attributes exceeds its supported size")
        for key, value in values.items():
            if (not isinstance(key, str) or not _PROVIDER_ATTRIBUTE.fullmatch(key)
                    or _SENSITIVE_PROVIDER_ATTRIBUTE.search(key)):
                raise ValueError("Provider attribute names must be bounded lower-case identifiers")
            if value is None or type(value) is bool:
                continue
            if type(value) is int:
                if abs(value) > 1_000_000_000_000:
                    raise ValueError("Provider integer attributes exceed the supported range")
                continue
            if type(value) is float:
                if not isfinite(value) or abs(value) > 1_000_000_000_000:
                    raise ValueError("Provider numeric attributes must be finite and bounded")
                continue
            if type(value) is str:
                if len(value) > 160 or any(ord(char) < 0x20 for char in value):
                    raise ValueError("Provider text attributes exceed the supported size")
                continue
            raise ValueError("Provider attributes must be simple scalar values")
        return values

    @model_validator(mode="after")
    def confidence_has_meaning(self) -> "NormalizedObservation":
        if (self.confidence_value is None) != (self.confidence_meaning is None):
            raise ValueError("A confidence value and its meaning must be present together")
        return self


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timestamp is not timezone-aware")
    return parsed.astimezone(timezone.utc)


def _private_database(path: Path, label: str) -> None:
    absolute = Path(os.path.abspath(path))
    if any(component.is_symlink() for component in (absolute, *absolute.parents)) or not absolute.is_file():
        raise LiveImportError(503, f"The configured {label} store is unavailable or unsafe.")
    try:
        metadata = absolute.stat(follow_symlinks=False)
        parent = absolute.parent.stat(follow_symlinks=False)
    except OSError:
        raise LiveImportError(503, f"The configured {label} store is unavailable or unsafe.") from None
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise LiveImportError(503, f"The configured {label} store is unavailable or unsafe.")
    if os.name == "posix" and (
        metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600
        or parent.st_uid != os.geteuid() or stat.S_IMODE(parent.st_mode) != 0o700
    ):
        raise LiveImportError(503, f"The configured {label} store is unavailable or unsafe.")


def _validate_queue_database(path: Path) -> None:
    try:
        uri = path.resolve(strict=True).as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            connection.execute("PRAGMA query_only = ON")
            app_id = int(connection.execute("PRAGMA application_id").fetchone()[0])
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            tables = frozenset(row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ))
            integrity = connection.execute("PRAGMA quick_check").fetchone()[0]
    except (OSError, sqlite3.Error, ValueError):
        raise LiveImportError(503, "The worker queue store could not be verified.") from None
    if app_id != 0 or version != 2 or tables != _QUEUE_TABLES or integrity != "ok":
        raise LiveImportError(503, "The worker queue store has an unsupported or damaged schema.")


class LiveImportService:
    """Validate one completed provider job, then import it atomically for the owner."""

    def __init__(
        self,
        settings: Settings,
        store: Store,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        validators: TrustedSourceValidatorRegistry | None = None,
    ):
        self.settings = settings
        self.store = store
        self.clock = clock
        self.validators = validators if validators is not None else TrustedSourceValidatorRegistry()
        if settings.mode != "live" or not settings.live_case_store_enabled:
            raise LiveImportError(503, "The private LIVE case store is not available.")
        if settings.live_worker_database_path is None or settings.live_source_policy_database_path is None:
            raise LiveImportError(503, "LIVE worker and policy stores are not configured.")
        self.queue_path = Path(settings.live_worker_database_path)
        self.policy_path = Path(settings.live_source_policy_database_path)
        protected_paths = [settings.database_path, settings.owner_auth_database_path, settings.demo_database_path,
                           settings.evidence_directory, settings.demo_evidence_directory]
        for candidate in (self.queue_path, self.policy_path):
            if any(candidate.resolve(strict=False) == other.resolve(strict=False)
                   for other in protected_paths if other is not None):
                raise LiveImportError(503, "LIVE worker and policy stores must be isolated from application data.")
            if any(
                candidate.resolve(strict=False) == other.resolve(strict=False)
                or candidate.resolve(strict=False).is_relative_to(other.resolve(strict=False))
                or other.resolve(strict=False).is_relative_to(candidate.resolve(strict=False))
                for other in protected_paths if other is not None
            ):
                raise LiveImportError(503, "LIVE worker and policy stores must be isolated from application data.")
        queue_target = self.queue_path.resolve(strict=False)
        policy_target = self.policy_path.resolve(strict=False)
        if (queue_target == policy_target or queue_target.is_relative_to(policy_target)
                or policy_target.is_relative_to(queue_target)):
            raise LiveImportError(503, "The worker and policy stores must be separate.")
        self.queue = JobQueue(self.queue_path)
        self.policies = SourcePolicyRegistry(self.policy_path, queue_database=self.queue_path,
                                             demo_database=settings.demo_database_path)
        self.receipts = SourceReceiptStore(self.queue_path, queue_database=self.queue_path,
                                           demo_database=settings.demo_database_path)

    def _require_stores(self) -> None:
        _private_database(self.queue_path, "worker queue")
        _private_database(self.policy_path, "source policy")
        _validate_queue_database(self.queue_path)

    @staticmethod
    def _processing_version(receipt: SourceReceipt) -> str:
        method = _canonical_json({
            "normalizer": "forestproof-normalized-observation-v1",
            "validator_id": receipt.validator_id,
            "validator_version": receipt.validator_version,
        })
        return "normalizer-v1-" + hashlib.sha256(method.encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _observation_id(receipt: SourceReceipt, processing_version: str) -> str:
        identity = _canonical_json({
            "source_id": receipt.source_id,
            "product_id": receipt.product_id,
            "source_record_id": receipt.source_record_id,
            "source_version": receipt.source_version,
            "processing_version": processing_version,
        })
        return "live-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()

    def _verified_job_and_receipt(self, job_id: str) -> tuple[Any, SourceReceipt, Any, NormalizedObservation, str]:
        self._require_stores()
        if not isinstance(job_id, str) or not _JOB_ID.fullmatch(job_id):
            raise LiveImportError(422, "worker_job_id is invalid.")
        try:
            job = self.queue.get_job(job_id)
        except (OSError, sqlite3.Error, RuntimeError, ValueError):
            raise LiveImportError(503, "The worker queue store could not be read.") from None
        if job is None:
            raise LiveImportError(404, "The completed worker job was not found.")
        if job.status != "SUCCEEDED" or job.operation != "retrieve":
            raise LiveImportError(409, "Only a successfully completed retrieval job can be imported.")
        result = job.result
        expected_result_fields = {"execution_mode", "receipt_id", "receipt_sha256", "quality_status", "normalized_sha256"}
        if not isinstance(result, dict) or set(result) != expected_result_fields:
            raise LiveImportError(409, "The completed job does not contain a supported evidence result.")
        if result.get("execution_mode") != "PROVIDER":
            raise LiveImportError(409, "Fixture and rehearsal results cannot enter the LIVE case store.")
        if result.get("quality_status") != "PASS":
            raise LiveImportError(409, "The source record did not pass its required quality checks.")
        receipt_id = result.get("receipt_id")
        receipt_digest = result.get("receipt_sha256")
        normalized_digest = result.get("normalized_sha256")
        if (not isinstance(receipt_id, str) or not _SHA256.fullmatch(receipt_id)
                or not isinstance(receipt_digest, str) or not _SHA256.fullmatch(receipt_digest)
                or not isinstance(normalized_digest, str) or not _SHA256.fullmatch(normalized_digest)):
            raise LiveImportError(409, "The completed job evidence link is invalid.")
        try:
            receipt = self.receipts.get(receipt_id)
        except (OSError, sqlite3.Error, ReceiptError, RuntimeError, ValueError):
            raise LiveImportError(503, "The source receipt could not be verified.") from None
        if receipt is None:
            raise LiveImportError(409, "The completed job has no retained source receipt.")
        if (not hmac.compare_digest(receipt.envelope_sha256(), receipt_digest)
                or receipt.quality_status != "PASS"
                or receipt.normalized_observation is None
                or receipt.normalized_observation_sha256 is None
                or not hmac.compare_digest(receipt.normalized_observation_sha256, normalized_digest)):
            raise LiveImportError(409, "The source receipt, normalized record, or quality result does not match the job.")
        if (
            (job.source_id, job.product_id, job.area_id)
            != (receipt.source_id, receipt.product_id, receipt.area_id)
            or job.requests_used < 1 or job.bytes_used < receipt.payload_bytes
            or job.request.get("policy_id") != receipt.policy_id
            or job.request.get("policy_revision") != receipt.policy_revision
            or job.request.get("policy_sha256") != receipt.policy_sha256
            or job.request.get("area_sha256") != receipt.area_sha256
        ):
            raise LiveImportError(409, "The worker job scope does not match its retained source receipt.")
        try:
            policy_snapshot = self.policies.authorize(
                policy_id=receipt.policy_id,
                revision=receipt.policy_revision,
                source_id=receipt.source_id,
                product_id=receipt.product_id,
                area_id=receipt.area_id,
                area_sha256=receipt.area_sha256,
                now=self.clock(),
            )
        except (PolicyError, OSError, sqlite3.Error, RuntimeError, ValueError):
            raise LiveImportError(409, "The exact source, product, area, or current policy is no longer approved.") from None
        policy = policy_snapshot.policy
        if policy_snapshot.sha256 != receipt.policy_sha256:
            raise LiveImportError(409, "The source receipt is not bound to the exact approved policy revision.")
        if (policy.retain_source_bytes != "ALLOW" or policy.retain_normalized_records != "ALLOW"
                or policy.retain_receipt_metadata != "ALLOW" or policy.retention_days is None):
            raise LiveImportError(409, "The approved policy does not permit retaining all required evidence.")
        try:
            retention_deadline = _timestamp(receipt.acquired_at) + timedelta(days=policy.retention_days)
        except ValueError:
            raise LiveImportError(409, "The receipt acquisition time is invalid.") from None
        if self.clock().astimezone(timezone.utc) >= retention_deadline:
            raise LiveImportError(409, "The receipt is outside its approved retention window.")
        raw_normalized = receipt.normalized_observation
        try:
            normalized = NormalizedObservation.model_validate(raw_normalized)
            canonical_normalized = _canonical_json(normalized.model_dump(mode="json"))
        except (ValidationError, TypeError, ValueError):
            raise LiveImportError(409, "The normalized source record failed its import contract.") from None
        if canonical_normalized != receipt.normalized_observation_json:
            raise LiveImportError(409, "The normalized source record is not in its canonical validated form.")
        if not set(receipt.quality_checks).issubset(normalized.quality_flags):
            raise LiveImportError(409, "The normalized record omits one or more receipt quality checks.")
        if receipt.source_version.strip().lower() == "latest":
            raise LiveImportError(409, "A concrete source version is required for LIVE import.")
        if policy.area_geometry is None:
            raise LiveImportError(409, "The current policy has no immutable WGS84 area geometry.")
        try:
            if not geometry_is_within_area(policy.area_geometry, normalized.geometry.model_dump(mode="json")):
                raise LiveImportError(409, "The observation geometry falls outside the exact approved area.")
        except AreaGeometryError:
            raise LiveImportError(409, "The policy or observation geometry failed spatial validation.") from None
        try:
            self.validators.validate(receipt, normalized.model_dump(mode="json"))
        except TrustedValidatorError:
            raise LiveImportError(409, "No trusted source-specific validator verified this receipt.") from None
        return job, receipt, policy_snapshot, normalized, canonical_normalized

    def import_job(self, job_id: str, *, actor: str) -> tuple[dict[str, Any], bool]:
        if not self.settings.live_import_enabled:
            raise LiveImportError(503, "Policy-bound LIVE import is disabled.")
        if not self.settings.owner_auth_enabled or not self.settings.owner_subject or actor != self.settings.owner_subject:
            raise LiveImportError(503, "Authenticated owner identity is not configured for LIVE import.")
        job, receipt, policy_snapshot, normalized, canonical_normalized = self._verified_job_and_receipt(job_id)
        now = self.clock().astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        processing_version = self._processing_version(receipt)
        normalized_sha256 = hashlib.sha256(canonical_normalized.encode("utf-8")).hexdigest()
        if receipt.normalized_observation_sha256 != normalized_sha256:
            raise LiveImportError(409, "The normalized observation digest does not match its source receipt.")
        observation_id = self._observation_id(receipt, processing_version)
        geometry = normalized.geometry.model_dump(mode="json")
        observation = {
            "id": observation_id,
            "organization_id": "forestproof-live-owner",
            "source_id": receipt.source_id,
            "source_product": receipt.product_id,
            "source_record_id": receipt.source_record_id,
            "observation_type": normalized.observation_type,
            "classification": normalized.classification,
            "confidence_value": normalized.confidence_value,
            "confidence_meaning": normalized.confidence_meaning,
            "spatial_resolution_meters": normalized.spatial_resolution_meters,
            "observed_at": receipt.observed_at,
            "published_at": normalized.published_at,
            "ingested_at": now,
            "processing_version": processing_version,
            "forest_classification": normalized.forest_classification,
            "quality_flags": normalized.quality_flags,
            "geometry": geometry,
            "raw_evidence_ref": receipt.receipt_id,
            "created_at": now,
        }
        lineage = {
            "job_id": job.id,
            "receipt_id": receipt.receipt_id,
            "receipt_sha256": receipt.envelope_sha256(),
            "policy_id": receipt.policy_id,
            "policy_revision": receipt.policy_revision,
            "policy_sha256": receipt.policy_sha256,
            "area_id": receipt.area_id,
            "area_sha256": receipt.area_sha256,
            "source_record_id": receipt.source_record_id,
            "source_version": receipt.source_version,
            "normalized_sha256": normalized_sha256,
            "normalized_json": canonical_normalized,
            "record_key_kind": normalized.record_key_kind,
            "imported_by": actor,
            "imported_at": now,
        }
        try:
            if self.store.get_live_import_lineage_by_job(job.id) is not None:
                return self.store.import_live_observation(observation, lineage)
            retained_receipt_bytes = self.receipts.summary()["retained_payload_bytes"]
            retained_normalized_bytes = self.store.live_import_storage_bytes()
            proposed_bytes = len(canonical_normalized.encode("utf-8"))
            if retained_receipt_bytes + retained_normalized_bytes + proposed_bytes > policy_snapshot.policy.max_storage_bytes:
                raise LiveImportError(409, "The approved source storage budget would be exceeded.")
            return self.store.import_live_observation(observation, lineage)
        except LiveImportError:
            raise
        except (OSError, sqlite3.Error, RuntimeError, ValueError):
            raise LiveImportError(503, "The verified observation could not be committed to private LIVE storage.") from None

    def source_provenance(self, observation: dict[str, Any]) -> dict[str, Any]:
        """Recheck the stored lineage before exposing a LIVE observation to its owner."""
        try:
            self._require_stores()
        except LiveImportError:
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.") from None
        lineage = self.store.get_live_import_lineage(observation["id"])
        if lineage is None:
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.")
        try:
            job = self.queue.get_job(lineage["job_id"])
            receipt = self.receipts.get(lineage["receipt_id"])
            policy_snapshot = self.policies.authorize(
                policy_id=lineage["policy_id"],
                revision=lineage["policy_revision"],
                source_id=observation.get("source_id", ""),
                product_id=observation.get("source_product", ""),
                area_id=lineage["area_id"],
                area_sha256=lineage["area_sha256"],
                now=self.clock(),
            )
        except (OSError, sqlite3.Error, ReceiptError, PolicyError, RuntimeError, ValueError):
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.") from None
        if job is None or receipt is None or policy_snapshot is None:
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.")
        try:
            if policy_snapshot.policy.retention_days is None:
                raise ValueError("The current policy does not define a retention period")
            retention_deadline = _timestamp(receipt.acquired_at) + timedelta(days=policy_snapshot.policy.retention_days)
            if self.clock().astimezone(timezone.utc) >= retention_deadline:
                raise ValueError("The source record is beyond its approved retention period")
        except (TypeError, ValueError):
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.") from None
        result = job.result
        expected_result_fields = {"execution_mode", "receipt_id", "receipt_sha256", "quality_status", "normalized_sha256"}
        normalized_sha256 = hashlib.sha256(lineage["normalized_json"].encode("utf-8")).hexdigest()
        if (
            job.status != "SUCCEEDED" or job.operation != "retrieve"
            or not isinstance(result, dict) or set(result) != expected_result_fields
            or result.get("execution_mode") != "PROVIDER"
            or result.get("receipt_id") != lineage["receipt_id"]
            or result.get("receipt_sha256") != lineage["receipt_sha256"]
            or result.get("normalized_sha256") != lineage["normalized_sha256"]
            or result.get("quality_status") != "PASS"
            or (job.source_id, job.product_id, job.area_id)
            != (receipt.source_id, receipt.product_id, receipt.area_id)
            or job.request.get("policy_id") != lineage["policy_id"]
            or job.request.get("policy_revision") != lineage["policy_revision"]
            or job.request.get("policy_sha256") != lineage["policy_sha256"]
            or job.request.get("area_sha256") != lineage["area_sha256"]
            or job.requests_used < 1 or job.bytes_used < receipt.payload_bytes
            or not hmac.compare_digest(receipt.envelope_sha256(), lineage["receipt_sha256"])
            or not hmac.compare_digest(normalized_sha256, lineage["normalized_sha256"])
            or not hmac.compare_digest(receipt.policy_sha256, lineage["policy_sha256"])
            or receipt.receipt_id != observation.get("raw_evidence_ref")
            or receipt.normalized_observation_json != lineage["normalized_json"]
            or receipt.normalized_observation_sha256 != lineage["normalized_sha256"]
            or policy_snapshot.sha256 != lineage["policy_sha256"]
            or policy_snapshot.policy.status != "APPROVED"
            or policy_snapshot.policy.retain_source_bytes != "ALLOW"
            or policy_snapshot.policy.retain_normalized_records != "ALLOW"
            or policy_snapshot.policy.retain_receipt_metadata != "ALLOW"
            or (policy_snapshot.policy.source_id, policy_snapshot.policy.product_id,
                policy_snapshot.policy.area_id, policy_snapshot.policy.area_sha256)
            != (receipt.source_id, receipt.product_id, receipt.area_id, receipt.area_sha256)
            or (receipt.policy_id, receipt.policy_revision, receipt.area_id, receipt.area_sha256)
            != (lineage["policy_id"], lineage["policy_revision"], lineage["area_id"], lineage["area_sha256"])
            or (receipt.source_id, receipt.product_id, receipt.source_record_id, receipt.source_version)
            != (observation.get("source_id"), observation.get("source_product"),
                observation.get("source_record_id"), lineage["source_version"])
        ):
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.")
        try:
            normalized_value = json.loads(lineage["normalized_json"])
            normalized = NormalizedObservation.model_validate(normalized_value)
            if _canonical_json(normalized.model_dump(mode="json")) != lineage["normalized_json"]:
                raise ValueError("Stored normalized record is not canonical")
            if not set(receipt.quality_checks).issubset(normalized.quality_flags):
                raise ValueError("Stored quality checks do not match normalized observation")
            area_geometry = policy_snapshot.policy.area_geometry
            if area_geometry is None or not geometry_is_within_area(
                area_geometry, normalized.geometry.model_dump(mode="json")
            ):
                raise ValueError("Stored geometry is not covered by its immutable approved area")
            self.validators.validate(receipt, normalized.model_dump(mode="json"))
            if (
                observation.get("observation_type") != normalized.observation_type
                or observation.get("classification") != normalized.classification
                or observation.get("confidence_value") != normalized.confidence_value
                or observation.get("confidence_meaning") != normalized.confidence_meaning
                or observation.get("spatial_resolution_meters") != normalized.spatial_resolution_meters
                or observation.get("observed_at") != receipt.observed_at
                or observation.get("published_at") != normalized.published_at
                or observation.get("forest_classification") != normalized.forest_classification
                or observation.get("quality_flags") != normalized.quality_flags
                or observation.get("geometry") != normalized.geometry.model_dump(mode="json")
                or observation.get("processing_version") != self._processing_version(receipt)
                or lineage.get("record_key_kind") != normalized.record_key_kind
            ):
                raise ValueError("Stored observation does not match normalized source record")
            provenance = SourceProvenance(
                data_mode="LIVE",
                source_id=receipt.source_id,
                product=receipt.product_id,
                source_release=receipt.source_version,
                processing_version=observation["processing_version"],
                record_key=receipt.source_record_id,
                record_key_kind=lineage["record_key_kind"],
                observed_at=receipt.observed_at,
                published_at=normalized.published_at,
                received_at=receipt.acquired_at,
                quality_flags=normalized.quality_flags,
                provider_attributes=normalized.provider_attributes,
                attribution=policy_snapshot.policy.attribution,
            )
        except (ValidationError, TypeError, ValueError, KeyError):
            raise LiveImportError(503, "Verified LIVE source provenance is unavailable.") from None
        return provenance.model_dump(mode="json")
