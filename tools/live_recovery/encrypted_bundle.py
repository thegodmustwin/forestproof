"""Encrypted recovery bundle for the isolated ForestProof LIVE pilot.

The v1 bundle contains consistent SQLite snapshots of the LIVE case store,
owner-auth store, ingestion queue/receipt ledger, and source-policy registry;
the private evidence tree; and the two generated runtime secret files. The entire ZIP payload is authenticated and encrypted with
AES-256-GCM using a scrypt-derived key. It is a project-specific format.

This tool is intended for the Linux production host. It never uploads or
transfers a backup. Python cannot promise memory zeroization, so decrypted
contents exist in process memory during verify and restore.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import getpass
import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shlex
import sqlite3
import stat
import sys
import tempfile
from urllib.parse import urlsplit
import warnings
import zipfile

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from services.worker.source_policy import PolicyError, SourcePolicy
from services.worker.source_receipts import ReceiptIntegrityError, SourceReceipt
from services.worker.area_geometry import geometry_is_within_area
from services.worker.trusted_validators import (
    TrustedSourceValidatorRegistry,
    TrustedValidatorError,
    configured_live_source_validators,
)


MAGIC = b"FPLB1\x00"
SALT_SIZE = 16
NONCE_SIZE = 12
HEADER_SIZE = len(MAGIC) + SALT_SIZE + NONCE_SIZE
TAG_SIZE = 16
MAX_DATABASE_BYTES = 64 * 1024 * 1024
MAX_EVIDENCE_FILE_BYTES = 32 * 1024 * 1024
MAX_EVIDENCE_TOTAL_BYTES = 128 * 1024 * 1024
MAX_SECRET_FILE_BYTES = 64 * 1024
MAX_PLAINTEXT_BYTES = 256 * 1024 * 1024
MAX_ENVELOPE_BYTES = MAX_PLAINTEXT_BYTES + HEADER_SIZE + TAG_SIZE
MAX_ENTRIES = 4096

LIVE_APPLICATION_ID = 0x4650574C
LIVE_SCHEMA_VERSION = 2
LIVE_SUPPORTED_SCHEMA_VERSIONS = frozenset({1, 2})
LIVE_REQUIRED_TABLES_V1 = frozenset({
    "observations", "investigation_cases", "case_events", "evidence_assets",
    "case_assignments", "case_actions", "follow_up_assessments", "audit_events",
})
LIVE_REQUIRED_TABLES_V2 = LIVE_REQUIRED_TABLES_V1 | {"live_import_ledger"}
LIVE_IMPORT_REQUIRED_TRIGGERS = frozenset({"live_import_ledger_no_update", "live_import_ledger_no_delete"})
OWNER_AUTH_REQUIRED_TABLES = frozenset({"owner_sessions", "owner_login_limits", "owner_auth_events"})
OWNER_AUTH_REQUIRED_TRIGGERS = frozenset({"owner_auth_events_no_update", "owner_auth_events_no_delete"})
QUEUE_REQUIRED_TABLES = frozenset({
    "queue_control", "ingestion_jobs", "source_checkpoints", "queue_audit_events", "source_receipts",
})
QUEUE_REQUIRED_TRIGGERS = frozenset({
    "queue_audit_events_no_update", "queue_audit_events_no_delete",
    "source_receipts_no_update", "source_receipts_no_delete",
})
POLICY_APPLICATION_ID = 0x46505750
POLICY_REQUIRED_TABLES = frozenset({"policy_revisions"})
POLICY_REQUIRED_TRIGGERS = frozenset({"policy_revisions_no_update", "policy_revisions_no_delete"})
REQUIRED_ENTRIES = frozenset({
    "case.sqlite3", "owner-auth.sqlite3", "queue-receipts.sqlite3", "source-policies.sqlite3",
    "secrets/api-secrets.env", "secrets/web-secrets.env", "config/runtime.json",
})
_RUNTIME_CONFIG_FIELDS = frozenset({
    "schema_version", "mode", "owner_auth_enabled", "live_case_store_enabled",
    "live_acquisition_enabled", "public_projection_enabled", "owner_subject", "web_origin", "storage",
})
_RUNTIME_STORAGE_FIELDS = frozenset({
    "case_database", "owner_auth_database", "queue_receipts_database", "source_policy_database", "evidence_directory",
})
_API_SECRET_KEYS = frozenset({
    "FORESTPROOF_OWNER_PASSWORD_VERIFIER",
    "FORESTPROOF_OWNER_SESSION_PEPPER",
    "FORESTPROOF_INTERNAL_API_TOKEN",
})
_WEB_SECRET_KEYS = frozenset({"FORESTPROOF_INTERNAL_API_TOKEN"})
_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")
_PASSWORD_VERIFIER_PATTERN = re.compile(r"scrypt\$32768\$8\$1\$[0-9a-f]{32}\$[0-9a-f]{64}")


class RecoveryError(ValueError):
    """Sanitized bundle validation or recovery failure."""


def _key(passphrase: str, salt: bytes) -> bytes:
    if not isinstance(passphrase, str) or not 24 <= len(passphrase) <= 512:
        raise RecoveryError("Recovery passphrase must contain 24 to 512 characters.")
    try:
        encoded = passphrase.encode("utf-8")
    except UnicodeError as error:
        raise RecoveryError("Recovery passphrase is not valid UTF-8.") from error
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(encoded)


def _reject_symlink_components(path: Path) -> Path:
    absolute = Path(os.path.abspath(path))
    for component in (absolute, *absolute.parents):
        if component.is_symlink():
            raise RecoveryError("Recovery input paths cannot contain symbolic links.")
    return absolute


def _read_private_file(path: Path, *, limit: int, label: str) -> bytes:
    absolute = _reject_symlink_components(Path(path))
    try:
        metadata = absolute.stat(follow_symlinks=False)
        if not stat.S_ISREG(metadata.st_mode):
            raise RecoveryError(f"{label} must be a regular file.")
        if os.name == "posix":
            if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600:
                raise RecoveryError(f"{label} must be owned by the service account with mode 0600.")
            if metadata.st_nlink != 1:
                raise RecoveryError(f"{label} cannot be a hard link.")
        if metadata.st_size <= 0 or metadata.st_size > limit:
            raise RecoveryError(f"{label} is empty or exceeds its supported size limit.")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(absolute, flags)
        try:
            opened = os.fstat(descriptor)
            if (not stat.S_ISREG(opened.st_mode) or opened.st_dev != metadata.st_dev
                    or opened.st_ino != metadata.st_ino or opened.st_nlink != 1):
                raise RecoveryError(f"{label} changed while it was being opened.")
            if os.name == "posix" and (opened.st_uid != os.geteuid() or stat.S_IMODE(opened.st_mode) != 0o600):
                raise RecoveryError(f"{label} permissions changed while it was being opened.")
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                data = stream.read(limit + 1)
        finally:
            os.close(descriptor)
    except OSError as error:
        raise RecoveryError(f"{label} could not be read safely.") from error
    if len(data) != metadata.st_size or len(data) > limit:
        raise RecoveryError(f"{label} changed or exceeds its supported size limit.")
    return data


def _validate_database(data: bytes, *, kind: str) -> None:
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_DATABASE_BYTES:
        raise RecoveryError("A database snapshot is empty or exceeds its supported size limit.")
    memory = sqlite3.connect(":memory:")
    try:
        memory.deserialize(data)
        if [row[0] for row in memory.execute("PRAGMA integrity_check")] != ["ok"]:
            raise RecoveryError("A database snapshot failed its integrity check.")
        tables = {
            row[0] for row in memory.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        triggers = {row[0] for row in memory.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")}

        def require_columns(expected: dict[str, set[str]]) -> None:
            for table, columns in expected.items():
                actual = {row[1] for row in memory.execute(f'PRAGMA table_info("{table}")')}
                if not columns.issubset(actual):
                    raise RecoveryError("A recovery database is missing required schema fields.")

        if kind == "case":
            app_id = int(memory.execute("PRAGMA application_id").fetchone()[0])
            version = int(memory.execute("PRAGMA user_version").fetchone()[0])
            if app_id != LIVE_APPLICATION_ID or version not in LIVE_SUPPORTED_SCHEMA_VERSIONS:
                raise RecoveryError("The case database is not the supported ForestProof LIVE schema.")
            expected_tables = LIVE_REQUIRED_TABLES_V1 if version == 1 else LIVE_REQUIRED_TABLES_V2
            if tables != expected_tables:
                raise RecoveryError("The LIVE case database has missing or unexpected tables.")
            require_columns({
                "observations": {"id", "organization_id", "source_id", "source_product", "source_record_id", "observation_type", "classification", "confidence_value", "confidence_meaning", "spatial_resolution_meters", "observed_at", "published_at", "ingested_at", "processing_version", "forest_classification", "quality_flags_json", "geometry_json", "raw_evidence_ref", "created_at"},
                "investigation_cases": {"id", "organization_id", "observation_id", "title", "status", "owner_organization", "reviewer", "created_at", "updated_at"},
                "case_events": {"id", "case_id", "event_type", "actor", "occurred_at", "payload_json"},
                "evidence_assets": {"id", "case_id", "file_name", "media_type", "storage_key", "sha256", "byte_size", "source_description", "observed_at", "uploaded_at", "uploaded_by", "integrity_status"},
                "case_assignments": {"id", "case_id", "assignee", "role", "assigned_by", "assigned_at"},
                "case_actions": {"id", "case_id", "action_type", "summary", "occurred_at", "recorded_at", "recorded_by"},
                "follow_up_assessments": {"id", "case_id", "assessment", "summary", "observed_at", "recorded_at", "recorded_by"},
                "audit_events": {"id", "organization_id", "aggregate_type", "aggregate_id", "action", "actor", "occurred_at", "metadata_json"},
            })
            if version == 2:
                require_columns({
                    "live_import_ledger": {
                        "observation_id", "job_id", "receipt_id", "receipt_sha256", "policy_id",
                        "policy_revision", "policy_sha256", "area_id", "area_sha256", "source_record_id",
                        "source_version", "normalized_sha256", "normalized_json", "record_key_kind",
                        "imported_by", "imported_at",
                    },
                })
                if triggers != LIVE_IMPORT_REQUIRED_TRIGGERS:
                    raise RecoveryError("The LIVE import lineage audit guards are missing or unexpected.")
            if list(memory.execute("PRAGMA foreign_key_check")):
                raise RecoveryError("The LIVE case database has broken references.")
        elif kind == "owner-auth":
            if tables != OWNER_AUTH_REQUIRED_TABLES:
                raise RecoveryError("The owner-auth database has missing or unexpected tables.")
            require_columns({
                "owner_sessions": {"session_hash", "subject", "created_at", "last_seen_at", "expires_at", "revoked_at"},
                "owner_login_limits": {"client_hash", "window_started_at", "failed_count", "blocked_until", "updated_at"},
                "owner_auth_events": {"action", "reason_code", "subject", "client_hash", "occurred_at"},
            })
            if triggers != OWNER_AUTH_REQUIRED_TRIGGERS:
                raise RecoveryError("The owner-auth audit guards are missing or unexpected.")
        elif kind == "queue-receipts":
            app_id = int(memory.execute("PRAGMA application_id").fetchone()[0])
            version = int(memory.execute("PRAGMA user_version").fetchone()[0])
            if app_id != 0 or version != 2 or tables != QUEUE_REQUIRED_TABLES:
                raise RecoveryError("The worker queue and receipt database is not the supported schema.")
            require_columns({
                "queue_control": {"singleton", "enabled", "updated_at"},
                "ingestion_jobs": {"id", "idempotency_key", "request_sha256", "source_id", "product_id", "area_id", "operation", "request_json", "status", "attempts", "max_attempts", "request_limit", "byte_limit", "requests_used", "bytes_used", "available_at", "lease_owner", "lease_token", "lease_expires_at", "last_error_code", "result_json", "created_at", "updated_at"},
                "source_checkpoints": {"source_id", "product_id", "area_id", "name", "version", "value_json", "updated_at", "last_job_id"},
                "queue_audit_events": {"id", "action", "operator_id", "reason_code", "job_id", "occurred_at", "metadata_json"},
                "source_receipts": {"receipt_id", "policy_id", "source_id", "product_id", "area_id", "metadata_json", "envelope_sha256", "payload_sha256", "payload_bytes", "payload", "recorded_at"},
            })
            if triggers != QUEUE_REQUIRED_TRIGGERS:
                raise RecoveryError("Queue and source-receipt audit guards are missing or unexpected.")
            if list(memory.execute("PRAGMA foreign_key_check")):
                raise RecoveryError("The queue and source-receipt database has broken references.")
        elif kind == "source-policies":
            app_id = int(memory.execute("PRAGMA application_id").fetchone()[0])
            version = int(memory.execute("PRAGMA user_version").fetchone()[0])
            if (app_id, version) != (POLICY_APPLICATION_ID, 1) or tables != POLICY_REQUIRED_TABLES:
                raise RecoveryError("The source-policy database is not the supported schema.")
            require_columns({"policy_revisions": {"policy_id", "revision", "payload_json", "sha256", "recorded_at"}})
            if triggers != POLICY_REQUIRED_TRIGGERS:
                raise RecoveryError("Source-policy audit guards are missing or unexpected.")
        else:
            raise RecoveryError("Unknown database type in recovery bundle.")
    except sqlite3.Error as error:
        raise RecoveryError("A database snapshot could not be validated.") from error
    finally:
        memory.close()


def _validate_policy_receipt_links(queue_data: bytes, policy_data: bytes) -> None:
    """Verify every stored receipt against its exact immutable policy revision."""
    queue = sqlite3.connect(":memory:")
    policies_db = sqlite3.connect(":memory:")
    try:
        queue.deserialize(queue_data)
        policies_db.deserialize(policy_data)
        policies: dict[tuple[str, int], SourcePolicy] = {}
        latest_revision: dict[str, int] = {}
        for row in policies_db.execute(
            "SELECT policy_id, revision, payload_json, sha256 FROM policy_revisions ORDER BY policy_id, revision"
        ):
            policy = SourcePolicy.from_json(row[2])
            if (policy.policy_id != row[0] or policy.revision != row[1]
                    or policy.canonical_json() != row[2]
                    or not hmac.compare_digest(policy.fingerprint(), row[3])):
                raise RecoveryError("A stored source policy failed its identity or digest check.")
            expected_revision = latest_revision.get(policy.policy_id, 0) + 1
            if policy.revision != expected_revision:
                raise RecoveryError("Stored source-policy history has a missing revision.")
            latest_revision[policy.policy_id] = policy.revision
            policies[(policy.policy_id, policy.revision)] = policy

        for row in queue.execute(
            "SELECT receipt_id, policy_id, source_id, product_id, area_id, metadata_json, "
            "envelope_sha256, payload_sha256, payload_bytes, payload FROM source_receipts"
        ):
            receipt = SourceReceipt.from_stored(row[5], bytes(row[9]), row[6])
            if ((row[0], row[1], row[2], row[3], row[4])
                    != (receipt.receipt_id, receipt.policy_id, receipt.source_id, receipt.product_id, receipt.area_id)
                    or row[7] != receipt.payload_sha256 or row[8] != receipt.payload_bytes):
                raise RecoveryError("A stored source receipt failed its identity or payload check.")
            policy = policies.get((receipt.policy_id, receipt.policy_revision))
            if (policy is None or policy.fingerprint() != receipt.policy_sha256
                    or (policy.source_id, policy.product_id, policy.area_id, policy.area_sha256)
                    != (receipt.source_id, receipt.product_id, receipt.area_id, receipt.area_sha256)):
                raise RecoveryError("A source receipt does not match its exact stored policy revision.")
    except (PolicyError, ReceiptIntegrityError, sqlite3.Error, TypeError, ValueError, UnicodeError) as error:
        if isinstance(error, RecoveryError):
            raise
        raise RecoveryError("Stored source-policy and receipt history could not be validated.") from error
    finally:
        queue.close()
        policies_db.close()


def _validate_normalized_observation(value: object) -> dict[str, object]:
    """Validate the small v1 normalized record without importing the API stack."""
    required = {
        "schema_version", "observation_type", "classification", "confidence_value", "confidence_meaning",
        "spatial_resolution_meters", "published_at", "forest_classification", "quality_flags", "geometry",
        "record_key_kind",
    }
    if not isinstance(value, dict) or set(value) != required or type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise RecoveryError("A LIVE normalized source record has an unsupported shape.")
    observation_type, classification = value["observation_type"], value["classification"]
    if (not isinstance(observation_type, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", observation_type)
            or not isinstance(classification, str) or not classification.strip() or len(classification) > 128):
        raise RecoveryError("A LIVE normalized source classification is invalid.")
    confidence, meaning = value["confidence_value"], value["confidence_meaning"]
    if confidence is not None and (type(confidence) is not float or not 0 <= confidence <= 1):
        raise RecoveryError("A LIVE normalized confidence value is invalid.")
    if meaning is not None and (not isinstance(meaning, str) or not meaning.strip() or len(meaning) > 160):
        raise RecoveryError("A LIVE normalized confidence meaning is invalid.")
    if (confidence is None) != (meaning is None):
        raise RecoveryError("A LIVE normalized confidence value is missing its meaning.")
    resolution = value["spatial_resolution_meters"]
    if resolution is not None and (type(resolution) is not float or not 0 < resolution <= 1_000_000):
        raise RecoveryError("A LIVE normalized spatial resolution is invalid.")
    for text_field, maximum in (("forest_classification", 128),):
        text_value = value[text_field]
        if text_value is not None and (not isinstance(text_value, str) or not text_value.strip() or len(text_value) > maximum):
            raise RecoveryError("A LIVE normalized classification field is invalid.")
    published_at = value["published_at"]
    if published_at is not None:
        if not isinstance(published_at, str) or len(published_at) > 64:
            raise RecoveryError("A LIVE normalized publication timestamp is invalid.")
        try:
            timestamp = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        except ValueError as error:
            raise RecoveryError("A LIVE normalized publication timestamp is invalid.") from error
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise RecoveryError("A LIVE normalized publication timestamp has no timezone.")
    flags = value["quality_flags"]
    if (not isinstance(flags, list) or not 1 <= len(flags) <= 50
            or len(flags) != len(set(flags))
            or any(not isinstance(flag, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", flag)
                   or flag in {"DEMO_DATA", "NOT_A_LIVE_DETECTION"} or flag.startswith("FIXTURE_") for flag in flags)):
        raise RecoveryError("A LIVE normalized quality list is invalid.")
    if value["record_key_kind"] not in {"PROVIDER_NATIVE", "DERIVED_CELL"}:
        raise RecoveryError("A LIVE normalized source key kind is invalid.")

    geometry = value["geometry"]
    if not isinstance(geometry, dict) or set(geometry) != {"type", "coordinates"}:
        raise RecoveryError("A LIVE normalized geometry is invalid.")

    def position(point: object) -> bool:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            return False
        longitude, latitude = point[:2]
        return (
            type(longitude) in {int, float} and type(latitude) in {int, float}
            and math.isfinite(longitude) and math.isfinite(latitude)
            and -180 <= longitude <= 180 and -90 <= latitude <= 90
        )

    def ring(candidate: object) -> bool:
        return (isinstance(candidate, list) and len(candidate) >= 4 and all(position(p) for p in candidate)
                and candidate[0][:2] == candidate[-1][:2])

    kind, coordinates = geometry["type"], geometry["coordinates"]
    if kind == "Point":
        valid_geometry = position(coordinates)
    elif kind == "Polygon":
        valid_geometry = isinstance(coordinates, list) and bool(coordinates) and all(ring(item) for item in coordinates)
    elif kind == "MultiPolygon":
        valid_geometry = (
            isinstance(coordinates, list) and bool(coordinates)
            and all(isinstance(polygon, list) and bool(polygon) and all(ring(item) for item in polygon)
                    for polygon in coordinates)
        )
    else:
        valid_geometry = False
    if not valid_geometry:
        raise RecoveryError("A LIVE normalized geometry is invalid.")
    return value


def _validate_live_import_links(
    case_data: bytes,
    queue_data: bytes,
    policy_data: bytes,
    *,
    validators: TrustedSourceValidatorRegistry | None = None,
) -> None:
    """Re-run the shared trusted validator against each exact restored receipt."""
    trusted_validators = validators if validators is not None else configured_live_source_validators()
    case_db = sqlite3.connect(":memory:")
    queue_db = sqlite3.connect(":memory:")
    policy_db = sqlite3.connect(":memory:")
    try:
        case_db.deserialize(case_data)
        schema_version = int(case_db.execute("PRAGMA user_version").fetchone()[0])
        if schema_version == 1:
            return
        queue_db.deserialize(queue_data)
        policy_db.deserialize(policy_data)
        for lineage in case_db.execute(
            """SELECT observation_id, job_id, receipt_id, receipt_sha256, policy_id, policy_revision,
                      policy_sha256, area_id, area_sha256, source_record_id, source_version,
                      normalized_sha256, normalized_json, record_key_kind
               FROM live_import_ledger ORDER BY observation_id"""
        ):
            (observation_id, job_id, receipt_id, receipt_sha256, policy_id, policy_revision,
             policy_sha256, area_id, area_sha256, source_record_id, source_version,
             normalized_sha256, normalized_json, record_key_kind) = lineage
            job_row = queue_db.execute(
                "SELECT status, source_id, product_id, area_id, operation, request_json, result_json, requests_used, bytes_used "
                "FROM ingestion_jobs WHERE id = ?", (job_id,),
            ).fetchone()
            receipt_row = queue_db.execute(
                """SELECT receipt_id, policy_id, source_id, product_id, area_id, metadata_json,
                          envelope_sha256, payload_sha256, payload_bytes, payload
                   FROM source_receipts WHERE receipt_id = ?""", (receipt_id,),
            ).fetchone()
            policy_row = policy_db.execute(
                "SELECT payload_json, sha256 FROM policy_revisions WHERE policy_id = ? AND revision = ?",
                (policy_id, policy_revision),
            ).fetchone()
            observation = case_db.execute(
                """SELECT id, organization_id, source_id, source_product, source_record_id, observation_type,
                          classification, confidence_value, confidence_meaning, spatial_resolution_meters,
                          observed_at, published_at, processing_version, forest_classification,
                          quality_flags_json, geometry_json, raw_evidence_ref
                   FROM observations WHERE id = ?""", (observation_id,),
            ).fetchone()
            if job_row is None or receipt_row is None or policy_row is None or observation is None:
                raise RecoveryError("A LIVE import is missing a linked job, receipt, policy, or observation.")
            (job_status, job_source, job_product, job_area, job_operation, request_json, result_json,
             requests_used, bytes_used) = job_row
            request, result = json.loads(request_json), json.loads(result_json)
            expected_result_fields = {"execution_mode", "receipt_id", "receipt_sha256", "quality_status", "normalized_sha256"}
            if (
                job_status != "SUCCEEDED" or job_operation != "retrieve" or requests_used < 1
                or result.get("execution_mode") != "PROVIDER" or set(result) != expected_result_fields
                or result.get("receipt_id") != receipt_id or result.get("receipt_sha256") != receipt_sha256
                or result.get("normalized_sha256") != normalized_sha256 or result.get("quality_status") != "PASS"
                or request.get("policy_id") != policy_id or request.get("policy_revision") != policy_revision
                or request.get("policy_sha256") != policy_sha256 or request.get("area_sha256") != area_sha256
            ):
                raise RecoveryError("A LIVE import does not match its successful provider job result.")
            receipt = SourceReceipt.from_stored(receipt_row[5], bytes(receipt_row[9]), receipt_row[6])
            if (
                (receipt_row[0], receipt_row[1], receipt_row[2], receipt_row[3], receipt_row[4])
                != (receipt.receipt_id, receipt.policy_id, receipt.source_id, receipt.product_id, receipt.area_id)
                or receipt_row[7] != receipt.payload_sha256 or receipt_row[8] != receipt.payload_bytes
                or not hmac.compare_digest(receipt.envelope_sha256(), receipt_sha256)
                or receipt.receipt_id != receipt_id or receipt.quality_status != "PASS"
                or receipt.policy_sha256 != policy_sha256 or receipt.area_sha256 != area_sha256
                or receipt.source_record_id != source_record_id or receipt.source_version != source_version
                or receipt.normalized_observation_json != normalized_json
            ):
                raise RecoveryError("A LIVE import source receipt failed its integrity or lineage check.")
            policy = SourcePolicy.from_json(policy_row[0])
            if (
                not hmac.compare_digest(policy.fingerprint(), policy_sha256)
                or policy.status != "APPROVED"
                or (policy.policy_id, policy.revision, policy.source_id, policy.product_id, policy.area_id, policy.area_sha256)
                != (policy_id, policy_revision, receipt.source_id, receipt.product_id, area_id, area_sha256)
                or policy.retain_source_bytes != "ALLOW"
                or policy.retain_normalized_records != "ALLOW"
                or policy.retain_receipt_metadata != "ALLOW"
            ):
                raise RecoveryError("A LIVE import is not bound to its exact approved source policy.")
            try:
                normalized_value = _validate_normalized_observation(json.loads(normalized_json))
                canonical_normalized = json.dumps(
                    normalized_value, sort_keys=True, separators=(",", ":"),
                    ensure_ascii=False, allow_nan=False,
                )
            except (TypeError, ValueError, json.JSONDecodeError) as error:
                raise RecoveryError("A LIVE normalized source record is invalid.") from error
            if (policy.schema_version != 2 or policy.area_geometry is None
                    or not geometry_is_within_area(policy.area_geometry, normalized_value["geometry"])):
                raise RecoveryError("A LIVE observation is outside its exact versioned approved area.")
            trusted_validators.validate(receipt, normalized_value)
            if (
                canonical_normalized != normalized_json
                or not hmac.compare_digest(hashlib.sha256(normalized_json.encode("utf-8")).hexdigest(), normalized_sha256)
                or receipt.normalized_observation_sha256 != normalized_sha256
                or not set(receipt.quality_checks).issubset(normalized_value["quality_flags"])
            ):
                raise RecoveryError("A LIVE normalized record failed its canonical digest check.")
            (row_id, organization_id, source_id, product_id, row_record_id, observation_type, classification,
             confidence_value, confidence_meaning, resolution, observed_at, published_at, processing_version,
             forest_classification, quality_flags_json, geometry_json, raw_evidence_ref) = observation
            method = json.dumps({
                "normalizer": "forestproof-normalized-observation-v1",
                "validator_id": receipt.validator_id,
                "validator_version": receipt.validator_version,
            }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
            expected_processing = "normalizer-v1-" + hashlib.sha256(method.encode("utf-8")).hexdigest()[:32]
            identity = json.dumps({
                "source_id": receipt.source_id, "product_id": receipt.product_id,
                "source_record_id": receipt.source_record_id, "source_version": receipt.source_version,
                "processing_version": expected_processing,
            }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
            expected_id = "live-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
            if (
                row_id != observation_id or row_id != expected_id or organization_id != "forestproof-live-owner"
                or (job_source, job_product, job_area) != (receipt.source_id, receipt.product_id, receipt.area_id)
                or (source_id, product_id, row_record_id, raw_evidence_ref)
                != (receipt.source_id, receipt.product_id, receipt.source_record_id, receipt.receipt_id)
                or (observation_type, classification, confidence_value, confidence_meaning, resolution,
                    observed_at, published_at, processing_version, forest_classification)
                != (normalized_value["observation_type"], normalized_value["classification"],
                    normalized_value["confidence_value"], normalized_value["confidence_meaning"],
                    normalized_value["spatial_resolution_meters"], receipt.observed_at,
                    normalized_value["published_at"], expected_processing, normalized_value["forest_classification"])
                or json.loads(quality_flags_json) != normalized_value["quality_flags"]
                or json.loads(geometry_json) != normalized_value["geometry"]
                or record_key_kind != normalized_value["record_key_kind"]
                or bytes_used < receipt.payload_bytes
            ):
                raise RecoveryError("A LIVE observation does not match its normalized receipt lineage.")
    except (PolicyError, ReceiptIntegrityError, TrustedValidatorError, sqlite3.Error,
            TypeError, ValueError, UnicodeError) as error:
        if isinstance(error, RecoveryError):
            raise
        raise RecoveryError("LIVE import lineage could not be verified.") from error
    finally:
        case_db.close()
        queue_db.close()
        policy_db.close()


def _snapshot_database(path: Path, *, kind: str) -> bytes:
    absolute = _reject_symlink_components(Path(path))
    if not absolute.is_file():
        raise RecoveryError("A required database file is missing.")
    # Check filesystem privacy before opening SQLite. A read-only online backup
    # includes committed WAL data without copying an inconsistent main file.
    if os.name == "posix":
        metadata = absolute.stat(follow_symlinks=False)
        if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600 or metadata.st_nlink != 1:
            raise RecoveryError("Database files must be private, service-owned, regular single-link files.")
        if not stat.S_ISREG(metadata.st_mode):
            raise RecoveryError("Database paths must identify regular files.")
        parent = absolute.parent.stat(follow_symlinks=False)
        if parent.st_uid != os.geteuid() or stat.S_IMODE(parent.st_mode) != 0o700:
            raise RecoveryError("Database directories must be private and service-owned (mode 0700).")
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(absolute) + suffix)
            if sidecar.exists() or sidecar.is_symlink():
                side = sidecar.stat(follow_symlinks=False)
                if (not stat.S_ISREG(side.st_mode) or side.st_uid != os.geteuid()
                        or stat.S_IMODE(side.st_mode) != 0o600 or side.st_nlink != 1):
                    raise RecoveryError("Database sidecars must be private service-owned files.")
    try:
        with closing(sqlite3.connect(absolute.as_uri() + "?mode=ro", uri=True)) as source:
            source.execute("PRAGMA query_only = ON")
            page_count = int(source.execute("PRAGMA page_count").fetchone()[0])
            page_size = int(source.execute("PRAGMA page_size").fetchone()[0])
            if page_count <= 0 or page_size <= 0 or page_count * page_size > MAX_DATABASE_BYTES:
                raise RecoveryError("A database exceeds its supported snapshot size limit.")
            with closing(sqlite3.connect(":memory:")) as snapshot:
                source.backup(snapshot)
                data = snapshot.serialize()
        _validate_database(data, kind=kind)
        return data
    except (OSError, sqlite3.Error) as error:
        raise RecoveryError("A required database snapshot could not be created safely.") from error


def _revoke_restored_sessions(data: bytes) -> tuple[bytes, int]:
    """Invalidate cookies captured in a backup before its auth store is staged."""
    memory = sqlite3.connect(":memory:")
    try:
        memory.deserialize(data)
        columns = {row[1] for row in memory.execute("PRAGMA table_info(owner_sessions)")}
        event_columns = {row[1] for row in memory.execute("PRAGMA table_info(owner_auth_events)")}
        if not {"session_hash", "subject", "revoked_at"}.issubset(columns) or not {
            "action", "reason_code", "subject", "client_hash", "occurred_at",
        }.issubset(event_columns):
            raise RecoveryError("The restored owner-auth schema cannot safely revoke prior sessions.")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        memory.execute("BEGIN IMMEDIATE")
        cursor = memory.execute("UPDATE owner_sessions SET revoked_at = ? WHERE revoked_at IS NULL", (now,))
        if cursor.rowcount:
            memory.execute(
                "INSERT INTO owner_auth_events(action, reason_code, subject, client_hash, occurred_at) "
                "VALUES (?, ?, ?, ?, ?)",
                ("SESSIONS_REVOKED", "RECOVERY_RESTORE", None, "recovery-tool", now),
            )
        memory.commit()
        restored = memory.serialize()
        _validate_database(restored, kind="owner-auth")
        return restored, cursor.rowcount
    except sqlite3.Error as error:
        raise RecoveryError("Existing owner sessions could not be safely revoked after restore.") from error
    finally:
        memory.close()


def _evidence_files(root: Path) -> dict[str, bytes]:
    absolute = _reject_symlink_components(Path(root))
    if not absolute.is_dir():
        raise RecoveryError("The private evidence directory is missing.")
    if os.name == "posix":
        metadata = absolute.stat(follow_symlinks=False)
        if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o700:
            raise RecoveryError("The evidence directory must be service-owned with mode 0700.")
    result: dict[str, bytes] = {}
    total = 0
    for item in sorted(absolute.rglob("*")):
        relative = item.relative_to(absolute).as_posix()
        if item.is_symlink():
            raise RecoveryError("Evidence trees cannot contain symbolic links.")
        if item.is_dir():
            if os.name == "posix":
                metadata = item.stat(follow_symlinks=False)
                if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o700:
                    raise RecoveryError("Evidence subdirectories must be service-owned with mode 0700.")
            continue
        if not item.is_file():
            raise RecoveryError("Evidence trees may contain only regular files and directories.")
        payload = _read_private_file(item, limit=MAX_EVIDENCE_FILE_BYTES, label="Evidence file")
        total += len(payload)
        if total > MAX_EVIDENCE_TOTAL_BYTES:
            raise RecoveryError("Evidence tree exceeds the total supported size limit.")
        result[f"evidence/{relative}"] = payload
        if len(result) > MAX_ENTRIES - len(REQUIRED_ENTRIES) - 1:
            raise RecoveryError("Evidence tree contains too many files.")
    return result


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise RecoveryError("The runtime configuration contains duplicate fields.")
        result[key] = value
    return result


def _validate_runtime_config(data: bytes, *, expected_storage: dict[str, Path] | None = None) -> None:
    """Accept only a strict, secret-free description of the recovered runtime."""
    try:
        value = json.loads(data, object_pairs_hook=_unique_json_object)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RecoveryError("The non-secret runtime configuration snapshot is invalid.") from error
    if not isinstance(value, dict) or set(value) != _RUNTIME_CONFIG_FIELDS:
        raise RecoveryError("The runtime configuration snapshot has unsupported fields.")
    if (
        type(value.get("schema_version")) is not int or value.get("schema_version") != 1
        or value.get("mode") != "live"
        or value.get("owner_auth_enabled") is not True
        or value.get("live_case_store_enabled") is not True
        or type(value.get("live_acquisition_enabled")) is not bool
        or type(value.get("public_projection_enabled")) is not bool
    ):
        raise RecoveryError("The runtime snapshot is not a configured single-owner LIVE environment.")
    owner = value.get("owner_subject")
    if not isinstance(owner, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", owner):
        raise RecoveryError("The runtime owner subject is invalid.")
    origin = value.get("web_origin")
    if not isinstance(origin, str) or len(origin) > 2048:
        raise RecoveryError("The runtime web origin is invalid.")
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.netloc or parsed.path not in {"", "/"}
            or parsed.query or parsed.fragment or parsed.username or parsed.password):
        raise RecoveryError("The runtime web origin must be a plain HTTPS origin.")
    storage = value.get("storage")
    if not isinstance(storage, dict) or set(storage) != _RUNTIME_STORAGE_FIELDS:
        raise RecoveryError("The runtime storage map is incomplete.")
    paths: list[Path] = []
    for field in sorted(_RUNTIME_STORAGE_FIELDS):
        item = storage[field]
        if not isinstance(item, str) or not item or ".." in PurePosixPath(item).parts:
            raise RecoveryError("The runtime storage map contains an invalid path.")
        candidate = Path(item)
        if not candidate.is_absolute():
            raise RecoveryError("The runtime storage map must use absolute Linux paths.")
        _reject_symlink_components(candidate)
        paths.append(candidate.resolve(strict=False))
    if len(set(paths)) != len(paths):
        raise RecoveryError("The runtime storage map contains aliased paths.")
    if expected_storage is not None:
        for field, expected in expected_storage.items():
            if Path(storage[field]).resolve(strict=False) != expected.resolve(strict=False):
                raise RecoveryError("The runtime configuration paths do not match the selected recovery inputs.")


def _parse_secret_environment(data: bytes, *, expected_keys: frozenset[str], label: str) -> dict[str, str]:
    """Parse the exact generated env-file shape without evaluating shell code."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise RecoveryError(f"The {label} is not valid UTF-8.") from error
    result: dict[str, str] = {}
    try:
        for line in text.splitlines():
            fields = shlex.split(line, comments=True, posix=True)
            if not fields:
                continue
            if len(fields) != 1 or "=" not in fields[0]:
                raise RecoveryError(f"The {label} contains an unsupported line.")
            key, value = fields[0].split("=", 1)
            if key not in expected_keys or key in result or not value:
                raise RecoveryError(f"The {label} has missing, duplicate, or unsupported values.")
            result[key] = value
    except ValueError as error:
        raise RecoveryError(f"The {label} contains invalid shell quoting.") from error
    if set(result) != expected_keys:
        raise RecoveryError(f"The {label} does not contain the complete expected credential set.")
    return result


def _validate_secret_pair(api_data: bytes, web_data: bytes) -> None:
    """Ensure only provisioned owner-auth secrets are recoverable and paired."""
    api = _parse_secret_environment(api_data, expected_keys=_API_SECRET_KEYS, label="API secret file")
    web = _parse_secret_environment(web_data, expected_keys=_WEB_SECRET_KEYS, label="web secret file")
    if not _PASSWORD_VERIFIER_PATTERN.fullmatch(api["FORESTPROOF_OWNER_PASSWORD_VERIFIER"]):
        raise RecoveryError("The API secret file has an unsupported owner password verifier.")
    if not _TOKEN_PATTERN.fullmatch(api["FORESTPROOF_OWNER_SESSION_PEPPER"]):
        raise RecoveryError("The API secret file has an unsupported session pepper.")
    if (not _TOKEN_PATTERN.fullmatch(api["FORESTPROOF_INTERNAL_API_TOKEN"])
            or not _TOKEN_PATTERN.fullmatch(web["FORESTPROOF_INTERNAL_API_TOKEN"])
            or not hmac.compare_digest(api["FORESTPROOF_INTERNAL_API_TOKEN"], web["FORESTPROOF_INTERNAL_API_TOKEN"])):
        raise RecoveryError("The API and web secret files do not contain a matching provisioned service token.")


def _safe_entry(name: str) -> bool:
    if (not isinstance(name, str) or not name or "\\" in name or name.startswith("/")
            or any(ord(character) < 32 or ord(character) == 127 for character in name)):
        return False
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return False
    if PurePosixPath(name).as_posix() != name:
        return False
    return name in REQUIRED_ENTRIES or (name.startswith("evidence/") and len(parts) >= 2)


def _build_plaintext(files: dict[str, bytes], created_at: datetime) -> bytes:
    if created_at.tzinfo is None or created_at.utcoffset() is None:
        raise RecoveryError("Backup creation time must include a timezone.")
    if not REQUIRED_ENTRIES.issubset(files) or len(files) + 1 > MAX_ENTRIES:
        raise RecoveryError("Recovery bundle is missing required components.")
    manifest = {
        "format": "ForestProof-LIVE-Recovery",
        "version": 1,
        "created_at": created_at.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "files": [
            {"path": name, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
            for name, payload in sorted(files.items())
        ],
    }
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, payload in sorted(files.items()):
            if not _safe_entry(name) or not isinstance(payload, bytes) or not payload:
                raise RecoveryError("Recovery bundle contains an invalid file entry.")
            archive.writestr(name, payload)
        archive.writestr("manifest.json", json.dumps(manifest, sort_keys=True, separators=(",", ":")))
    data = stream.getvalue()
    if len(data) > MAX_PLAINTEXT_BYTES:
        raise RecoveryError("Recovery bundle exceeds its supported size limit.")
    return data


def create_bundle(
    *,
    case_database: Path,
    owner_auth_database: Path,
    queue_receipts_database: Path,
    source_policy_database: Path,
    evidence_directory: Path,
    api_secrets_file: Path,
    web_secrets_file: Path,
    runtime_config_file: Path,
    passphrase: str,
    created_at: datetime | None = None,
) -> bytes:
    """Create an authenticated encrypted bundle from an explicit file set."""
    if os.name != "posix":
        raise RecoveryError("LIVE recovery bundles must be created on the Linux service host.")
    resolved = [
        _reject_symlink_components(Path(case_database)),
        _reject_symlink_components(Path(owner_auth_database)),
        _reject_symlink_components(Path(queue_receipts_database)),
        _reject_symlink_components(Path(source_policy_database)),
        _reject_symlink_components(Path(evidence_directory)),
        _reject_symlink_components(Path(api_secrets_file)),
        _reject_symlink_components(Path(web_secrets_file)),
        _reject_symlink_components(Path(runtime_config_file)),
    ]
    if len(set(resolved)) != len(resolved):
        raise RecoveryError("Recovery inputs must be distinct paths.")
    evidence_root = resolved[4]
    if any(path.is_relative_to(evidence_root) for path in (*resolved[:4], *resolved[5:])):
        raise RecoveryError("Database and secret files must be outside the evidence tree.")
    runtime_config = _read_private_file(resolved[7], limit=MAX_SECRET_FILE_BYTES, label="Runtime configuration file")
    _validate_runtime_config(runtime_config, expected_storage={
        "case_database": resolved[0],
        "owner_auth_database": resolved[1],
        "queue_receipts_database": resolved[2],
        "source_policy_database": resolved[3],
        "evidence_directory": resolved[4],
    })
    api_secrets = _read_private_file(resolved[5], limit=MAX_SECRET_FILE_BYTES, label="API secret file")
    web_secrets = _read_private_file(resolved[6], limit=MAX_SECRET_FILE_BYTES, label="web secret file")
    _validate_secret_pair(api_secrets, web_secrets)
    files: dict[str, bytes] = {
        "case.sqlite3": _snapshot_database(resolved[0], kind="case"),
        "owner-auth.sqlite3": _snapshot_database(resolved[1], kind="owner-auth"),
        "queue-receipts.sqlite3": _snapshot_database(resolved[2], kind="queue-receipts"),
        "source-policies.sqlite3": _snapshot_database(resolved[3], kind="source-policies"),
        "secrets/api-secrets.env": api_secrets,
        "secrets/web-secrets.env": web_secrets,
        "config/runtime.json": runtime_config,
        **_evidence_files(resolved[4]),
    }
    _validate_policy_receipt_links(files["queue-receipts.sqlite3"], files["source-policies.sqlite3"])
    _validate_live_import_links(files["case.sqlite3"], files["queue-receipts.sqlite3"], files["source-policies.sqlite3"])
    plaintext = _build_plaintext(files, created_at or datetime.now(timezone.utc))
    salt, nonce = secrets.token_bytes(SALT_SIZE), secrets.token_bytes(NONCE_SIZE)
    header = MAGIC + salt + nonce
    return header + AESGCM(_key(passphrase, salt)).encrypt(nonce, plaintext, header)


def _read_zip_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo, *, limit: int) -> bytes:
    unix_mode = (info.external_attr >> 16) & 0xFFFF
    if stat.S_ISLNK(unix_mode) or info.is_dir() or info.flag_bits & 0x1:
        raise RecoveryError("Recovery archive contains an unsupported file type.")
    if info.file_size <= 0 or info.file_size > limit:
        raise RecoveryError("Recovery archive entry is empty or too large.")
    if info.compress_size == 0 or info.file_size > info.compress_size * 1000:
        raise RecoveryError("Recovery archive entry has an unsafe compression ratio.")
    try:
        with archive.open(info, "r") as stream:
            data = stream.read(limit + 1)
    except (OSError, RuntimeError, zipfile.BadZipFile) as error:
        raise RecoveryError("Recovery archive entry could not be read.") from error
    if len(data) != info.file_size or len(data) > limit:
        raise RecoveryError("Recovery archive entry size does not match its header.")
    return data


def decrypt_bundle(envelope: bytes, passphrase: str) -> dict[str, bytes]:
    """Authenticate, validate and return bundle contents without writing files."""
    if not isinstance(envelope, bytes) or not HEADER_SIZE + TAG_SIZE < len(envelope) <= MAX_ENVELOPE_BYTES:
        raise RecoveryError("Encrypted recovery bundle size is invalid.")
    header = envelope[:HEADER_SIZE]
    if not header.startswith(MAGIC):
        raise RecoveryError("Encrypted recovery bundle format is not recognized.")
    salt, nonce = header[len(MAGIC):len(MAGIC) + SALT_SIZE], header[-NONCE_SIZE:]
    try:
        plaintext = AESGCM(_key(passphrase, salt)).decrypt(nonce, envelope[HEADER_SIZE:], header)
    except InvalidTag as error:
        raise RecoveryError("Recovery passphrase is wrong or the bundle is damaged.") from error
    if not 0 < len(plaintext) <= MAX_PLAINTEXT_BYTES:
        raise RecoveryError("Decrypted recovery bundle size is invalid.")
    try:
        archive = zipfile.ZipFile(io.BytesIO(plaintext), "r")
    except (OSError, zipfile.BadZipFile) as error:
        raise RecoveryError("Encrypted recovery bundle contents are not a supported archive.") from error
    with archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(infos) > MAX_ENTRIES or len(names) != len(set(names)):
            raise RecoveryError("Recovery archive contains too many or duplicate entries.")
        if "manifest.json" not in names:
            raise RecoveryError("Recovery archive has no manifest.")
        for name in names:
            if name != "manifest.json" and not _safe_entry(name):
                raise RecoveryError("Recovery archive contains an unsafe path.")
        manifest_info = next(info for info in infos if info.filename == "manifest.json")
        manifest_bytes = _read_zip_member(archive, manifest_info, limit=1024 * 1024)
        try:
            manifest = json.loads(manifest_bytes, object_pairs_hook=_unique_json_object)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise RecoveryError("Recovery manifest is invalid.") from error
        if (
            not isinstance(manifest, dict)
            or set(manifest) != {"format", "version", "created_at", "files"}
            or manifest.get("format") != "ForestProof-LIVE-Recovery"
            or manifest.get("version") != 1
            or not isinstance(manifest.get("created_at"), str)
            or not isinstance(manifest.get("files"), list)
        ):
            raise RecoveryError("Recovery manifest schema is not supported.")
        try:
            created = datetime.fromisoformat(manifest["created_at"].replace("Z", "+00:00"))
        except ValueError as error:
            raise RecoveryError("Recovery creation time is invalid.") from error
        if created.tzinfo is None:
            raise RecoveryError("Recovery creation time must include a timezone.")
        entries: dict[str, tuple[int, str]] = {}
        for item in manifest["files"]:
            if not isinstance(item, dict) or set(item) != {"path", "bytes", "sha256"}:
                raise RecoveryError("Recovery manifest file entry is invalid.")
            name, size, digest = item["path"], item["bytes"], item["sha256"]
            if not _safe_entry(name) or type(size) is not int or size <= 0:
                raise RecoveryError("Recovery manifest file identity is invalid.")
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise RecoveryError("Recovery manifest digest is invalid.")
            if name in entries:
                raise RecoveryError("Recovery manifest contains duplicate paths.")
            entries[name] = (size, digest)
        if not REQUIRED_ENTRIES.issubset(entries) or set(names) != set(entries) | {"manifest.json"}:
            raise RecoveryError("Recovery manifest does not match the required archive contents.")
        result: dict[str, bytes] = {}
        total = 0
        for name, (expected_size, expected_digest) in entries.items():
            limit = MAX_DATABASE_BYTES if name in {
                "case.sqlite3", "owner-auth.sqlite3", "queue-receipts.sqlite3", "source-policies.sqlite3",
            } else (MAX_SECRET_FILE_BYTES if name.startswith("secrets/") or name == "config/runtime.json"
                   else MAX_EVIDENCE_FILE_BYTES)
            info = next(info for info in infos if info.filename == name)
            if info.file_size != expected_size:
                raise RecoveryError("Recovery archive length does not match its manifest.")
            data = _read_zip_member(archive, info, limit=limit)
            if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), expected_digest):
                raise RecoveryError("A recovery archive file failed its digest check.")
            result[name] = data
            total += len(data)
            if total > MAX_PLAINTEXT_BYTES:
                raise RecoveryError("Recovery archive exceeds its supported expanded size.")
        if sum(len(data) for name, data in result.items() if name.startswith("evidence/")) > MAX_EVIDENCE_TOTAL_BYTES:
            raise RecoveryError("Recovered evidence exceeds its supported total size.")
    _validate_database(result["case.sqlite3"], kind="case")
    _validate_database(result["owner-auth.sqlite3"], kind="owner-auth")
    _validate_database(result["queue-receipts.sqlite3"], kind="queue-receipts")
    _validate_database(result["source-policies.sqlite3"], kind="source-policies")
    _validate_policy_receipt_links(result["queue-receipts.sqlite3"], result["source-policies.sqlite3"])
    _validate_live_import_links(result["case.sqlite3"], result["queue-receipts.sqlite3"], result["source-policies.sqlite3"])
    _validate_secret_pair(result["secrets/api-secrets.env"], result["secrets/web-secrets.env"])
    _validate_runtime_config(result["config/runtime.json"])
    return result


def read_envelope(path: Path) -> bytes:
    absolute = _reject_symlink_components(Path(path))
    try:
        if not absolute.is_file():
            raise RecoveryError("Encrypted recovery bundle was not found.")
        with absolute.open("rb") as stream:
            envelope = stream.read(MAX_ENVELOPE_BYTES + 1)
    except OSError as error:
        raise RecoveryError("Encrypted recovery bundle could not be read.") from error
    if len(envelope) > MAX_ENVELOPE_BYTES:
        raise RecoveryError("Encrypted recovery bundle exceeds its supported size limit.")
    return envelope


def _write_new_file(
    path: Path,
    data: bytes,
    *,
    mode: int,
    created_files: list[tuple[Path, int, int]],
) -> None:
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, mode)
    metadata = os.fstat(descriptor)
    created_files.append((path, metadata.st_dev, metadata.st_ino))
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name == "posix":
            os.fchmod(descriptor, mode)
    finally:
        os.close(descriptor)


def restore_bundle(envelope: bytes, passphrase: str, destination: Path) -> dict[str, int]:
    """Verify then restore to a newly created private directory without overwrite."""
    if os.name != "posix":
        raise RecoveryError("LIVE recovery bundles must be restored on the Linux service host.")
    files = decrypt_bundle(envelope, passphrase)
    files["owner-auth.sqlite3"], revoked_sessions = _revoke_restored_sessions(files["owner-auth.sqlite3"])
    target = _reject_symlink_components(Path(destination))
    if target.exists():
        raise RecoveryError("Restore destination must not already exist.")
    created_files: list[tuple[Path, int, int]] = []
    try:
        target.mkdir(mode=0o700, parents=False, exist_ok=False)
        os.chmod(target, 0o700)
        for name, payload in sorted(files.items()):
            output = target.joinpath(*PurePosixPath(name).parts)
            pending = [parent for parent in output.parents if parent != target and parent.is_relative_to(target)]
            for folder in reversed(pending):
                folder.mkdir(mode=0o700, exist_ok=True)
                os.chmod(folder, 0o700)
            _write_new_file(output, payload, mode=0o600, created_files=created_files)
        directory_fd = os.open(target, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        # Remove only files written by this invocation. Never recursively erase
        # a path that another process may have populated concurrently.
        for path, device, inode in created_files:
            try:
                metadata = path.stat(follow_symlinks=False)
                if metadata.st_dev == device and metadata.st_ino == inode:
                    path.unlink(missing_ok=True)
            except OSError:
                pass
        for folder in sorted((p for p in target.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True) if target.exists() else []:
            try:
                folder.rmdir()
            except OSError:
                pass
        try:
            target.rmdir()
        except OSError:
            pass
        raise
    return {
        "restored_files": len(files),
        "evidence_files": sum(name.startswith("evidence/") for name in files),
        "owner_sessions_revoked": revoked_sessions,
    }


def write_new_envelope(destination: Path, envelope: bytes) -> None:
    destination = _reject_symlink_components(Path(destination))
    if not isinstance(envelope, bytes) or not HEADER_SIZE + TAG_SIZE < len(envelope) <= MAX_ENVELOPE_BYTES:
        raise RecoveryError("Encrypted recovery bundle size is invalid.")
    if not destination.parent.is_dir():
        raise RecoveryError("Backup destination directory does not exist.")
    if os.name == "posix":
        metadata = destination.parent.stat(follow_symlinks=False)
        if metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o700:
            raise RecoveryError("Backup destination directory must be service-owned with mode 0700.")
    descriptor, temp_name = tempfile.mkstemp(prefix=".fp-live-backup-", dir=destination.parent)
    temp_path = Path(temp_name)
    try:
        if os.name == "posix":
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(envelope)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp_path, destination)
        if os.name == "posix":
            directory_fd = os.open(destination.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        temp_path.unlink(missing_ok=True)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create, verify, or restore an encrypted ForestProof LIVE recovery bundle.")
    commands = parser.add_subparsers(dest="command", required=True)
    backup = commands.add_parser("backup", help="snapshot all required private LIVE components")
    backup.add_argument("--case-db", required=True, type=Path)
    backup.add_argument("--owner-auth-db", required=True, type=Path)
    backup.add_argument("--queue-receipts-db", required=True, type=Path)
    backup.add_argument("--source-policies-db", required=True, type=Path)
    backup.add_argument("--evidence-dir", required=True, type=Path)
    backup.add_argument("--api-secrets", required=True, type=Path)
    backup.add_argument("--web-secrets", required=True, type=Path)
    backup.add_argument("--runtime-config", required=True, type=Path,
                        help="secret-free JSON snapshot of LIVE mode, origin, feature gates and exact storage paths")
    backup.add_argument("destination", type=Path)
    verify = commands.add_parser("verify", help="authenticate and inspect without writing recovered files")
    verify.add_argument("bundle", type=Path)
    restore = commands.add_parser("restore", help="restore to a new isolated destination")
    restore.add_argument("bundle", type=Path)
    restore.add_argument("destination", type=Path)
    return parser


def main() -> int:
    args = _parser().parse_args()
    if os.name != "posix":
        print("LIVE recovery commands are supported on the Linux service host only.", file=sys.stderr)
        return 1
    if not sys.stdin.isatty():
        print("A private interactive terminal is required.", file=sys.stderr)
        return 1
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            phrase = getpass.getpass("Recovery passphrase (hidden): ")
            if args.command == "backup" and phrase != getpass.getpass("Confirm recovery passphrase (hidden): "):
                raise RecoveryError("Passphrases did not match.")
        if args.command == "backup":
            envelope = create_bundle(
                case_database=args.case_db,
                owner_auth_database=args.owner_auth_db,
                queue_receipts_database=args.queue_receipts_db,
                source_policy_database=args.source_policies_db,
                evidence_directory=args.evidence_dir,
                api_secrets_file=args.api_secrets,
                web_secrets_file=args.web_secrets,
                runtime_config_file=args.runtime_config,
                passphrase=phrase,
            )
            write_new_envelope(args.destination, envelope)
            print("Encrypted LIVE recovery bundle created. No remote transfer was performed.")
        else:
            if args.command == "verify":
                files = decrypt_bundle(read_envelope(args.bundle), phrase)
                print(f"Recovery authenticated: {len(files)} protected files, "
                      f"{sum(name.startswith('evidence/') for name in files)} evidence files. No files were restored.")
            else:
                result = restore_bundle(read_envelope(args.bundle), phrase, args.destination)
                print(f"Recovery verified and restored to the private destination ({result['restored_files']} files; "
                      f"{result['owner_sessions_revoked']} prior sessions revoked).")
        return 0
    except (RecoveryError, OSError, sqlite3.Error, ValueError, UnicodeError, getpass.GetPassWarning, zipfile.BadZipFile):
        print("LIVE backup or recovery did not complete; check private inputs and destination.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
