from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
import unittest
from unittest import mock
import zipfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from services.worker.area_geometry import canonical_area_geometry
from services.worker.source_policy import SourcePolicy
from services.worker.source_receipts import SourceReceipt
from services.worker.trusted_validators import (
    TrustedSourceValidatorRegistry,
    ValidatorRegistration,
)
from tools.live_recovery import encrypted_bundle as recovery


PASSPHRASE = "fixture-only-long-random-recovery-phrase-123"


def _validate_recovery_fixture(receipt: SourceReceipt, normalized: dict) -> tuple[str, ...]:
    if (
        receipt.source_id != "fixture-source"
        or receipt.product_id != "fixture-product"
        or receipt.validator_id != "fixture-validator"
        or receipt.validator_version != "v1"
        or receipt.payload != b"recovery-only source bytes"
    ):
        raise ValueError("unexpected recovery fixture payload")
    if normalized.get("quality_flags") != ["NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS"]:
        raise ValueError("unexpected recovery fixture checks")
    return ("NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS")


RECOVERY_FIXTURE_VALIDATORS = TrustedSourceValidatorRegistry((ValidatorRegistration(
    source_id="fixture-source",
    product_id="fixture-product",
    validator_id="fixture-validator",
    validator_version="v1",
    validate=_validate_recovery_fixture,
),))


def private_file(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    if os.name == "posix":
        path.chmod(0o600)


def fixture_policy() -> SourcePolicy:
    evidence = {
        "uri": "https://example.invalid/fixture-evidence",
        "sha256": "b" * 64,
        "reviewed_at": "2026-12-01T00:00:00Z",
        "reviewed_by": "reviewer",
    }
    area_geometry = {
        "type": "Polygon",
        "coordinates": [[[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]]],
    }
    _, area_sha256 = canonical_area_geometry(area_geometry)
    return SourcePolicy.from_mapping({
        "schema_version": 2,
        "policy_id": "fixture-policy",
        "revision": 1,
        "status": "APPROVED",
        "source_id": "fixture-source",
        "product_id": "fixture-product",
        "area_id": "fixture-area",
        "area_sha256": area_sha256,
        "area_geometry": area_geometry,
        "access_mode": "PUBLIC",
        "terms_evidence": evidence,
        "coverage_evidence": evidence,
        "access_evidence": evidence,
        "cost_evidence": evidence,
        "quota_evidence": evidence,
        "attribution": "Fixture-only; no provider data.",
        "retain_source_bytes": "ALLOW",
        "retain_normalized_records": "ALLOW",
        "retain_receipt_metadata": "ALLOW",
        "publish_record_level": "DENY",
        "publish_aggregates": "DENY",
        "retention_days": 30,
        "max_requests_per_cycle": 4,
        "max_transfer_bytes_per_cycle": 1024 * 1024,
        "max_storage_bytes": 10 * 1024 * 1024,
        "max_vendor_cost_minor": 0,
        "currency": "USD",
        "valid_from": "2026-12-02T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "approved_by": "owner",
        "approved_at": "2026-12-02T00:00:00Z",
    })


def fixture_receipt() -> SourceReceipt:
    policy = fixture_policy()
    return SourceReceipt.create(
        source_id=policy.source_id,
        product_id=policy.product_id,
        area_id=policy.area_id,
        area_sha256=policy.area_sha256,
        source_record_id="fixture-record",
        source_version="fixture-v1",
        observed_at="2026-12-01T00:00:00Z",
        acquired_at="2026-12-03T00:00:00Z",
        policy_id=policy.policy_id,
        policy_revision=policy.revision,
        policy_sha256=policy.fingerprint(),
        validator_id="fixture-validator",
        validator_version="v1",
        quality_status="PASS",
        quality_checks=["PAYLOAD_NONEMPTY"],
        media_type="application/octet-stream",
        payload=b"original-receipt-fixture",
    )


def make_case_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE observations (
                id TEXT PRIMARY KEY, organization_id TEXT NOT NULL, source_id TEXT NOT NULL,
                source_product TEXT NOT NULL, source_record_id TEXT NOT NULL,
                observation_type TEXT NOT NULL, classification TEXT NOT NULL,
                confidence_value REAL, confidence_meaning TEXT, spatial_resolution_meters REAL,
                observed_at TEXT NOT NULL, published_at TEXT, ingested_at TEXT NOT NULL,
                processing_version TEXT NOT NULL, forest_classification TEXT,
                quality_flags_json TEXT NOT NULL, geometry_json TEXT NOT NULL,
                raw_evidence_ref TEXT, created_at TEXT NOT NULL
            );
            CREATE TABLE investigation_cases (
                id TEXT PRIMARY KEY, organization_id TEXT NOT NULL,
                observation_id TEXT NOT NULL REFERENCES observations(id), title TEXT NOT NULL,
                status TEXT NOT NULL, owner_organization TEXT NOT NULL, reviewer TEXT,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE case_events (
                id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES investigation_cases(id),
                event_type TEXT NOT NULL, actor TEXT NOT NULL, occurred_at TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE TABLE evidence_assets (
                id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES investigation_cases(id),
                file_name TEXT NOT NULL, media_type TEXT NOT NULL, storage_key TEXT NOT NULL UNIQUE,
                sha256 TEXT NOT NULL, byte_size INTEGER NOT NULL, source_description TEXT NOT NULL,
                observed_at TEXT, uploaded_at TEXT NOT NULL, uploaded_by TEXT NOT NULL,
                integrity_status TEXT NOT NULL DEFAULT 'PENDING'
            );
            CREATE TABLE case_assignments (
                id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES investigation_cases(id),
                assignee TEXT NOT NULL, role TEXT NOT NULL, assigned_by TEXT NOT NULL,
                assigned_at TEXT NOT NULL
            );
            CREATE TABLE case_actions (
                id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES investigation_cases(id),
                action_type TEXT NOT NULL, summary TEXT NOT NULL, occurred_at TEXT NOT NULL,
                recorded_at TEXT NOT NULL, recorded_by TEXT NOT NULL
            );
            CREATE TABLE follow_up_assessments (
                id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES investigation_cases(id),
                assessment TEXT NOT NULL, summary TEXT NOT NULL, observed_at TEXT NOT NULL,
                recorded_at TEXT NOT NULL, recorded_by TEXT NOT NULL
            );
            CREATE TABLE audit_events (
                id TEXT PRIMARY KEY, organization_id TEXT NOT NULL, aggregate_type TEXT NOT NULL,
                aggregate_id TEXT NOT NULL, action TEXT NOT NULL, actor TEXT NOT NULL,
                occurred_at TEXT NOT NULL, metadata_json TEXT NOT NULL
            );
            PRAGMA user_version = 1;
        """)
        db.execute(f"PRAGMA application_id = {recovery.LIVE_APPLICATION_ID}")
        db.execute(
            "INSERT INTO observations (id, organization_id, source_id, source_product, source_record_id, "
            "observation_type, classification, observed_at, ingested_at, processing_version, "
            "quality_flags_json, geometry_json, raw_evidence_ref, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("fixture-live-observation", "forestproof", "fixture-source", "fixture-product", "fixture-record",
             "DISTURBANCE", "UNKNOWN", "2026-12-01T00:00:00Z", "2026-12-02T00:00:00Z", "fixture-v1",
             "[]", "{}", fixture_receipt().receipt_id, "2026-12-02T00:00:00Z"),
        )
        db.execute(
            "INSERT INTO investigation_cases (id, organization_id, observation_id, title, status, "
            "owner_organization, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("fixture-live-case", "forestproof", "fixture-live-observation", "Fixture case", "NEW",
             "ForestProof", "2026-12-02T00:00:00Z", "2026-12-02T00:00:00Z"),
        )
        db.execute(
            "INSERT INTO case_events VALUES (?, ?, ?, ?, ?, ?)",
            ("fixture-event", "fixture-live-case", "OWNER_REVIEW", "owner", "2026-12-03T00:00:00Z", "{}"),
        )
        db.execute(
            "INSERT INTO evidence_assets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("fixture-evidence", "fixture-live-case", "receipt.bin", "application/octet-stream",
             "source/receipt.bin", hashlib.sha256(b"original-receipt-fixture").hexdigest(),
             len(b"original-receipt-fixture"), "Original source receipt", "2026-12-01T00:00:00Z",
             "2026-12-03T00:00:00Z", "owner", "VERIFIED"),
        )
        db.execute(
            "INSERT INTO case_assignments VALUES (?, ?, ?, ?, ?, ?)",
            ("fixture-assignment", "fixture-live-case", "owner", "REVIEWER", "owner", "2026-12-03T00:00:00Z"),
        )
        db.execute(
            "INSERT INTO case_actions VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("fixture-action", "fixture-live-case", "REQUEST_RECHECK", "Check a later usable pass.",
             "2026-12-03T00:00:00Z", "2026-12-03T00:00:00Z", "owner"),
        )
        db.execute(
            "INSERT INTO follow_up_assessments VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("fixture-follow-up", "fixture-live-case", "UNCONFIRMED", "No later observation reviewed yet.",
             "2026-12-03T00:00:00Z", "2026-12-03T00:00:00Z", "owner"),
        )
        db.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("fixture-audit", "forestproof", "CASE", "fixture-live-case", "REVIEW_RECORDED", "owner",
             "2026-12-03T00:00:00Z", "{}"),
        )
    if os.name == "posix":
        path.chmod(0o600)


def make_auth_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE owner_sessions (
                session_hash TEXT PRIMARY KEY, subject TEXT NOT NULL, created_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL, expires_at TEXT NOT NULL, revoked_at TEXT
            );
            CREATE TABLE owner_login_limits (
                client_hash TEXT PRIMARY KEY, window_started_at TEXT NOT NULL,
                failed_count INTEGER NOT NULL, blocked_until TEXT, updated_at TEXT NOT NULL
            );
            CREATE TABLE owner_auth_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL, reason_code TEXT NOT NULL,
                subject TEXT, client_hash TEXT NOT NULL, occurred_at TEXT NOT NULL
            );
            CREATE TRIGGER owner_auth_events_no_update BEFORE UPDATE ON owner_auth_events
                BEGIN SELECT RAISE(ABORT, 'owner auth events are append-only'); END;
            CREATE TRIGGER owner_auth_events_no_delete BEFORE DELETE ON owner_auth_events
                BEGIN SELECT RAISE(ABORT, 'owner auth events are append-only'); END;
        """)
        db.execute("INSERT INTO owner_sessions VALUES ('hash-only-fixture', 'owner', 'now', 'now', 'later', NULL)")
        db.execute("INSERT INTO owner_auth_events(action, reason_code, subject, client_hash, occurred_at) "
                   "VALUES ('LOGIN', 'SUCCESS', 'owner', 'fixture-hash', 'now')")
    if os.name == "posix":
        path.chmod(0o600)


def make_queue_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE queue_control (
                singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)), updated_at TEXT NOT NULL
            );
            CREATE TABLE ingestion_jobs (
                id TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL UNIQUE,
                request_sha256 TEXT NOT NULL, source_id TEXT NOT NULL, product_id TEXT NOT NULL,
                area_id TEXT NOT NULL, operation TEXT NOT NULL, request_json TEXT NOT NULL,
                status TEXT NOT NULL, attempts INTEGER NOT NULL, max_attempts INTEGER NOT NULL,
                request_limit INTEGER NOT NULL, byte_limit INTEGER NOT NULL,
                requests_used INTEGER NOT NULL DEFAULT 0, bytes_used INTEGER NOT NULL DEFAULT 0,
                available_at TEXT NOT NULL, lease_owner TEXT, lease_token TEXT, lease_expires_at TEXT,
                last_error_code TEXT, result_json TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                CHECK (
                    (status = 'LEASED' AND lease_owner IS NOT NULL AND lease_token IS NOT NULL AND lease_expires_at IS NOT NULL)
                    OR (status <> 'LEASED' AND lease_owner IS NULL AND lease_token IS NULL AND lease_expires_at IS NULL)
                )
            );
            CREATE TABLE source_checkpoints (
                source_id TEXT NOT NULL, product_id TEXT NOT NULL, area_id TEXT NOT NULL,
                name TEXT NOT NULL, version INTEGER NOT NULL, value_json TEXT NOT NULL,
                updated_at TEXT NOT NULL, last_job_id TEXT NOT NULL REFERENCES ingestion_jobs(id),
                PRIMARY KEY (source_id, product_id, area_id, name)
            );
            CREATE TABLE queue_audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL, operator_id TEXT NOT NULL,
                reason_code TEXT NOT NULL, job_id TEXT REFERENCES ingestion_jobs(id),
                occurred_at TEXT NOT NULL, metadata_json TEXT NOT NULL
            );
            CREATE TABLE source_receipts (
                receipt_id TEXT PRIMARY KEY, policy_id TEXT NOT NULL, source_id TEXT NOT NULL,
                product_id TEXT NOT NULL, area_id TEXT NOT NULL, metadata_json TEXT NOT NULL,
                envelope_sha256 TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
                payload_bytes INTEGER NOT NULL CHECK (payload_bytes > 0),
                payload BLOB NOT NULL, recorded_at TEXT NOT NULL
            );
            CREATE TRIGGER queue_audit_events_no_update BEFORE UPDATE ON queue_audit_events
                BEGIN SELECT RAISE(ABORT, 'queue audit events are append-only'); END;
            CREATE TRIGGER queue_audit_events_no_delete BEFORE DELETE ON queue_audit_events
                BEGIN SELECT RAISE(ABORT, 'queue audit events are append-only'); END;
            CREATE TRIGGER source_receipts_no_update BEFORE UPDATE ON source_receipts
                BEGIN SELECT RAISE(ABORT, 'source receipts are append-only'); END;
            CREATE TRIGGER source_receipts_no_delete BEFORE DELETE ON source_receipts
                BEGIN SELECT RAISE(ABORT, 'source receipts are append-only'); END;
            PRAGMA user_version = 2;
        """)
        stamp = "2026-12-01T00:00:00.000000Z"
        job_id = "fixture-worker-job"
        db.execute("INSERT INTO queue_control VALUES (1, 0, ?)", (stamp,))
        db.execute(
            "INSERT INTO ingestion_jobs (id, idempotency_key, request_sha256, source_id, product_id, "
            "area_id, operation, request_json, status, attempts, max_attempts, request_limit, byte_limit, "
            "requests_used, bytes_used, available_at, lease_owner, lease_token, lease_expires_at, "
            "last_error_code, result_json, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, NULL, ?, ?, ?)",
            (job_id, "fixture-idempotency-key", "a" * 64, "fixture-source", "fixture-product",
             "fixture-area", "import", "{}", "SUCCEEDED", 1, 3, 1, 1024, 1, 128,
             stamp, "{}", stamp, stamp),
        )
        db.execute(
            "INSERT INTO source_checkpoints VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("fixture-source", "fixture-product", "fixture-area", "observed-through", 1, "{}", stamp, job_id),
        )
        db.execute(
            "INSERT INTO queue_audit_events(action, operator_id, reason_code, job_id, occurred_at, metadata_json) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            ("JOB_SUCCEEDED", "owner", "FIXTURE_REPLAY", job_id, stamp, "{}"),
        )
        receipt = fixture_receipt()
        db.execute(
            "INSERT INTO source_receipts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (receipt.receipt_id, receipt.policy_id, receipt.source_id, receipt.product_id, receipt.area_id,
             receipt.canonical_json(), receipt.envelope_sha256(), receipt.payload_sha256,
             receipt.payload_bytes, receipt.payload, stamp),
        )
    if os.name == "posix":
        path.chmod(0o600)


def make_policy_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE policy_revisions (policy_id TEXT, revision INTEGER, payload_json TEXT, sha256 TEXT, recorded_at TEXT)")
        db.execute("CREATE TRIGGER policy_revisions_no_update BEFORE UPDATE ON policy_revisions "
                   "BEGIN SELECT RAISE(ABORT, 'policy revisions are append-only'); END")
        db.execute("CREATE TRIGGER policy_revisions_no_delete BEFORE DELETE ON policy_revisions "
                   "BEGIN SELECT RAISE(ABORT, 'policy revisions are append-only'); END")
        db.execute(f"PRAGMA application_id = {recovery.POLICY_APPLICATION_ID}")
        db.execute("PRAGMA user_version = 1")
        policy = fixture_policy()
        db.execute("INSERT INTO policy_revisions VALUES (?, ?, ?, ?, ?)",
                   (policy.policy_id, policy.revision, policy.canonical_json(), policy.fingerprint(),
                    "2026-12-02T00:00:00.000000Z"))
    if os.name == "posix":
        path.chmod(0o600)


def live_import_link_fixture(geometry: dict | None = None) -> tuple[bytes, bytes, bytes]:
    """Build a complete, synthetic v2 job → receipt → policy → observation chain."""
    policy = fixture_policy()
    normalized = {
        "schema_version": 1,
        "observation_type": "VEGETATION_SIGNAL",
        "classification": "SOURCE_CLASS_A",
        "confidence_value": 0.73,
        "confidence_meaning": "Provider score; not a probability",
        "spatial_resolution_meters": 10.0,
        "published_at": "2026-12-10T00:00:00Z",
        "forest_classification": None,
        "quality_flags": ["NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS"],
        "geometry": geometry or {"type": "Point", "coordinates": [0, 0]},
        "record_key_kind": "PROVIDER_NATIVE",
    }
    normalized_json = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    normalized_sha256 = hashlib.sha256(normalized_json.encode("utf-8")).hexdigest()
    receipt = SourceReceipt.create(
        source_id=policy.source_id,
        product_id=policy.product_id,
        area_id=policy.area_id,
        area_sha256=policy.area_sha256,
        source_record_id="recovery-fixture-record",
        source_version="fixture-release-2026-12-11",
        observed_at="2026-12-10T00:00:00Z",
        acquired_at="2026-12-11T00:00:00Z",
        policy_id=policy.policy_id,
        policy_revision=policy.revision,
        policy_sha256=policy.fingerprint(),
        validator_id="fixture-validator",
        validator_version="v1",
        quality_status="PASS",
        quality_checks=("NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS"),
        media_type="application/json",
        payload=b"recovery-only source bytes",
        normalized_observation=normalized,
    )
    receipt_sha256 = receipt.envelope_sha256()
    processing_method = json.dumps({
        "normalizer": "forestproof-normalized-observation-v1",
        "validator_id": receipt.validator_id,
        "validator_version": receipt.validator_version,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    processing_version = "normalizer-v1-" + hashlib.sha256(processing_method.encode("utf-8")).hexdigest()[:32]
    identity = json.dumps({
        "source_id": receipt.source_id,
        "product_id": receipt.product_id,
        "source_record_id": receipt.source_record_id,
        "source_version": receipt.source_version,
        "processing_version": processing_version,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    observation_id = "live-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()

    policy_db = sqlite3.connect(":memory:")
    policy_db.execute("CREATE TABLE policy_revisions (policy_id TEXT, revision INTEGER, payload_json TEXT, sha256 TEXT, recorded_at TEXT)")
    policy_db.execute(
        "INSERT INTO policy_revisions VALUES (?, ?, ?, ?, ?)",
        (policy.policy_id, policy.revision, policy.canonical_json(), policy.fingerprint(), "2026-12-09T00:00:00Z"),
    )
    policy_db.commit()
    policy_data = policy_db.serialize()
    policy_db.close()

    queue_db = sqlite3.connect(":memory:")
    queue_db.executescript("""
        CREATE TABLE ingestion_jobs (
            id TEXT PRIMARY KEY, status TEXT, source_id TEXT, product_id TEXT, area_id TEXT,
            operation TEXT, request_json TEXT, result_json TEXT, requests_used INTEGER, bytes_used INTEGER
        );
        CREATE TABLE source_receipts (
            receipt_id TEXT PRIMARY KEY, policy_id TEXT, source_id TEXT, product_id TEXT, area_id TEXT,
            metadata_json TEXT, envelope_sha256 TEXT, payload_sha256 TEXT, payload_bytes INTEGER, payload BLOB
        );
    """)
    job_id = "recovery-fixture-job"
    request = {
        "policy_id": policy.policy_id,
        "policy_revision": policy.revision,
        "policy_sha256": policy.fingerprint(),
        "area_sha256": policy.area_sha256,
    }
    result = {
        "execution_mode": "PROVIDER",
        "receipt_id": receipt.receipt_id,
        "receipt_sha256": receipt_sha256,
        "quality_status": "PASS",
        "normalized_sha256": normalized_sha256,
    }
    queue_db.execute(
        "INSERT INTO ingestion_jobs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (job_id, "SUCCEEDED", receipt.source_id, receipt.product_id, receipt.area_id, "retrieve",
         json.dumps(request, sort_keys=True), json.dumps(result, sort_keys=True), 1, receipt.payload_bytes),
    )
    queue_db.execute(
        "INSERT INTO source_receipts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (receipt.receipt_id, receipt.policy_id, receipt.source_id, receipt.product_id, receipt.area_id,
         receipt.canonical_json(), receipt_sha256, receipt.payload_sha256, receipt.payload_bytes, receipt.payload),
    )
    queue_db.commit()
    queue_data = queue_db.serialize()
    queue_db.close()

    case_db = sqlite3.connect(":memory:")
    case_db.executescript("""
        CREATE TABLE live_import_ledger (
            observation_id TEXT, job_id TEXT, receipt_id TEXT, receipt_sha256 TEXT, policy_id TEXT,
            policy_revision INTEGER, policy_sha256 TEXT, area_id TEXT, area_sha256 TEXT,
            source_record_id TEXT, source_version TEXT, normalized_sha256 TEXT, normalized_json TEXT,
            record_key_kind TEXT, imported_by TEXT, imported_at TEXT
        );
        CREATE TABLE observations (
            id TEXT, organization_id TEXT, source_id TEXT, source_product TEXT, source_record_id TEXT,
            observation_type TEXT, classification TEXT, confidence_value REAL, confidence_meaning TEXT,
            spatial_resolution_meters REAL, observed_at TEXT, published_at TEXT, processing_version TEXT,
            forest_classification TEXT, quality_flags_json TEXT, geometry_json TEXT, raw_evidence_ref TEXT
        );
        PRAGMA user_version = 2;
    """)
    stamp = "2026-12-11T00:05:00Z"
    case_db.execute(
        "INSERT INTO live_import_ledger VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (observation_id, job_id, receipt.receipt_id, receipt_sha256, policy.policy_id, policy.revision,
         policy.fingerprint(), policy.area_id, policy.area_sha256, receipt.source_record_id, receipt.source_version,
         normalized_sha256, normalized_json, normalized["record_key_kind"], "owner", stamp),
    )
    case_db.execute(
        "INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (observation_id, "forestproof-live-owner", receipt.source_id, receipt.product_id,
         receipt.source_record_id, normalized["observation_type"], normalized["classification"],
         normalized["confidence_value"], normalized["confidence_meaning"],
         normalized["spatial_resolution_meters"], receipt.observed_at, normalized["published_at"],
         processing_version, normalized["forest_classification"],
         json.dumps(normalized["quality_flags"], separators=(",", ":")),
         json.dumps(normalized["geometry"], sort_keys=True, separators=(",", ":")), receipt.receipt_id),
    )
    case_db.commit()
    case_data = case_db.serialize()
    case_db.close()
    return case_data, queue_data, policy_data


class TestEncryptedBundle(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.case_db = self.root / "private" / "case.sqlite3"
        self.auth_db = self.root / "private" / "auth.sqlite3"
        self.queue_db = self.root / "private" / "queue.sqlite3"
        self.policy_db = self.root / "private" / "policy.sqlite3"
        self.evidence = self.root / "private" / "evidence"
        self.api_secrets = self.root / "private" / "api-secrets.env"
        self.web_secrets = self.root / "private" / "web-secrets.env"
        self.runtime_config = self.root / "private" / "runtime.json"
        self.output = self.root / "output"
        self.output.mkdir()
        if os.name == "posix":
            (self.root / "private").mkdir(mode=0o700)
            (self.root / "private").chmod(0o700)
            self.output.chmod(0o700)
        make_case_database(self.case_db)
        make_auth_database(self.auth_db)
        make_queue_database(self.queue_db)
        make_policy_database(self.policy_db)
        self.evidence.mkdir(parents=True, exist_ok=True)
        if os.name == "posix":
            self.evidence.chmod(0o700)
        self.evidence_file = self.evidence / "source" / "receipt.bin"
        private_file(self.evidence_file, b"original-receipt-fixture")
        if os.name == "posix":
            self.evidence_file.parent.chmod(0o700)
        private_file(
            self.api_secrets,
            b"# generated fixture\n"
            b"FORESTPROOF_OWNER_PASSWORD_VERIFIER=scrypt$32768$8$1$"
            b"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa$"
            b"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\n"
            b"FORESTPROOF_OWNER_SESSION_PEPPER=" + b"B" * 43 + b"\n"
            b"FORESTPROOF_INTERNAL_API_TOKEN=" + b"A" * 43 + b"\n",
        )
        private_file(self.web_secrets, b"FORESTPROOF_INTERNAL_API_TOKEN=" + b"A" * 43 + b"\n")
        config = {
            "schema_version": 1,
            "mode": "live",
            "owner_auth_enabled": True,
            "live_case_store_enabled": True,
            "live_acquisition_enabled": False,
            "public_projection_enabled": False,
            "owner_subject": "owner",
            "web_origin": "https://forestproof.example",
            "storage": {
                "case_database": str(self.case_db),
                "owner_auth_database": str(self.auth_db),
                "queue_receipts_database": str(self.queue_db),
                "source_policy_database": str(self.policy_db),
                "evidence_directory": str(self.evidence),
            },
        }
        private_file(self.runtime_config, json.dumps(config, sort_keys=True).encode())

    def create(self, *, phrase: str = PASSPHRASE) -> bytes:
        return recovery.create_bundle(
            case_database=self.case_db,
            owner_auth_database=self.auth_db,
            queue_receipts_database=self.queue_db,
            source_policy_database=self.policy_db,
            evidence_directory=self.evidence,
            api_secrets_file=self.api_secrets,
            web_secrets_file=self.web_secrets,
            runtime_config_file=self.runtime_config,
            passphrase=phrase,
            created_at=datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
        )

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_encrypt_restore_all_components_and_private_modes(self) -> None:
        envelope = self.create()
        self.assertNotIn(b"FORESTPROOF_INTERNAL_API_TOKEN", envelope)
        self.assertNotIn(b"fixture-only", envelope)
        restored = recovery.restore_bundle(envelope, PASSPHRASE, self.root / "restore")
        self.assertEqual(restored, {"restored_files": 8, "evidence_files": 1, "owner_sessions_revoked": 1})
        target = self.root / "restore"
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((target / "evidence").stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((target / "evidence" / "source").stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((target / "case.sqlite3").stat().st_mode), 0o600)
        self.assertEqual((target / "evidence" / "source" / "receipt.bin").read_bytes(), b"original-receipt-fixture")
        with closing(sqlite3.connect(target / "case.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT id FROM investigation_cases").fetchone()[0], "fixture-live-case")
            self.assertEqual(db.execute("SELECT id FROM case_actions").fetchone()[0], "fixture-action")
            self.assertEqual(db.execute("SELECT id FROM follow_up_assessments").fetchone()[0], "fixture-follow-up")
            evidence = db.execute("SELECT storage_key, sha256 FROM evidence_assets").fetchone()
            self.assertEqual(evidence[0], "source/receipt.bin")
            self.assertEqual(evidence[1], hashlib.sha256((target / "evidence" / evidence[0]).read_bytes()).hexdigest())
        with closing(sqlite3.connect(target / "owner-auth.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT session_hash FROM owner_sessions").fetchone()[0], "hash-only-fixture")
            self.assertIsNotNone(db.execute("SELECT revoked_at FROM owner_sessions").fetchone()[0])
            self.assertEqual(db.execute("SELECT reason_code FROM owner_auth_events ORDER BY id DESC LIMIT 1").fetchone()[0], "RECOVERY_RESTORE")
        with closing(sqlite3.connect(target / "queue-receipts.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT receipt_id FROM source_receipts").fetchone()[0], fixture_receipt().receipt_id)
            self.assertEqual(db.execute("SELECT last_job_id FROM source_checkpoints").fetchone()[0], "fixture-worker-job")
        with closing(sqlite3.connect(target / "source-policies.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT policy_id, revision FROM policy_revisions").fetchone(), ("fixture-policy", 1))
        self.assertEqual((target / "secrets" / "api-secrets.env").read_bytes(), self.api_secrets.read_bytes())
        self.assertEqual((target / "config" / "runtime.json").read_bytes(), self.runtime_config.read_bytes())

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_wrong_phrase_and_tampering_fail_before_restore(self) -> None:
        envelope = self.create()
        with self.assertRaises(recovery.RecoveryError):
            recovery.decrypt_bundle(envelope, "wrong-recovery-phrase-long-enough")
        altered = bytearray(envelope)
        altered[-1] ^= 0x40
        with self.assertRaises(recovery.RecoveryError):
            recovery.decrypt_bundle(bytes(altered), PASSPHRASE)
        destination = self.root / "not-created"
        with self.assertRaises(recovery.RecoveryError):
            recovery.restore_bundle(bytes(altered), PASSPHRASE, destination)
        self.assertFalse(destination.exists())

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_restore_never_overwrites_existing_destination(self) -> None:
        envelope = self.create()
        destination = self.root / "existing"
        destination.mkdir()
        marker = destination / "keep.txt"
        marker.write_text("leave me")
        with self.assertRaises(recovery.RecoveryError):
            recovery.restore_bundle(envelope, PASSPHRASE, destination)
        self.assertEqual(marker.read_text(), "leave me")

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_failed_restore_cleanup_preserves_a_concurrent_file(self) -> None:
        envelope = self.create()
        destination = self.root / "restore-race"
        original_write = recovery._write_new_file
        marker = destination / "case.sqlite3"

        def collide(path: Path, data: bytes, *, mode: int, created_files: list[tuple[Path, int, int]]) -> None:
            if path == marker:
                path.write_text("concurrent file", encoding="utf-8")
            original_write(path, data, mode=mode, created_files=created_files)

        with mock.patch.object(recovery, "_write_new_file", side_effect=collide):
            with self.assertRaises(FileExistsError):
                recovery.restore_bundle(envelope, PASSPHRASE, destination)
        self.assertEqual(marker.read_text(encoding="utf-8"), "concurrent file")

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_source_files_must_be_private_and_bundle_destination_is_no_overwrite(self) -> None:
        self.api_secrets.chmod(0o644)
        with self.assertRaises(recovery.RecoveryError):
            self.create()
        self.api_secrets.chmod(0o600)
        envelope = self.create()
        destination = self.output / "backup.fplb"
        recovery.write_new_envelope(destination, envelope)
        self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o600)
        with self.assertRaises(FileExistsError):
            recovery.write_new_envelope(destination, envelope)

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_symlink_inside_evidence_tree_is_rejected(self) -> None:
        link = self.evidence / "linked-receipt"
        link.symlink_to(self.evidence_file)
        with self.assertRaises(recovery.RecoveryError):
            self.create()

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_wrong_database_identity_is_rejected(self) -> None:
        with closing(sqlite3.connect(self.case_db)) as db, db:
            db.execute("PRAGMA application_id = 123")
        with self.assertRaises(recovery.RecoveryError):
            self.create()

    def test_database_validator_rejects_demo_and_broken_database(self) -> None:
        wrong = self.root / "wrong.sqlite3"
        with closing(sqlite3.connect(wrong)) as db, db:
            db.execute("CREATE TABLE synthetic (id TEXT)")
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_database(wrong.read_bytes(), kind="case")
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_database(b"not a sqlite file", kind="owner-auth")

    def test_case_database_requires_the_full_review_and_follow_up_schema(self) -> None:
        incomplete = self.root / "incomplete-live.sqlite3"
        make_case_database(incomplete)
        with closing(sqlite3.connect(incomplete)) as db, db:
            db.execute("DROP TABLE follow_up_assessments")
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_database(incomplete.read_bytes(), kind="case")

    def test_v2_live_import_recovery_checks_job_receipt_policy_and_observation(self) -> None:
        case_data, queue_data, policy_data = live_import_link_fixture()
        recovery._validate_live_import_links(
            case_data, queue_data, policy_data, validators=RECOVERY_FIXTURE_VALIDATORS,
        )

        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(case_data)
            db.execute("UPDATE observations SET classification = 'TAMPERED_AFTER_IMPORT'")
            db.commit()
            tampered_case = db.serialize()
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_live_import_links(
                tampered_case, queue_data, policy_data, validators=RECOVERY_FIXTURE_VALIDATORS,
            )

    def test_v2_live_import_recovery_requires_the_code_trusted_validator(self) -> None:
        case_data, queue_data, policy_data = live_import_link_fixture()
        with self.assertRaisesRegex(recovery.RecoveryError, "could not be verified"):
            recovery._validate_live_import_links(case_data, queue_data, policy_data)

    def test_v2_live_import_recovery_rejects_geometry_outside_approved_area(self) -> None:
        case_data, queue_data, policy_data = live_import_link_fixture(
            {"type": "Point", "coordinates": [2, 0]},
        )
        with self.assertRaisesRegex(recovery.RecoveryError, "outside its exact versioned approved area"):
            recovery._validate_live_import_links(
                case_data, queue_data, policy_data, validators=RECOVERY_FIXTURE_VALIDATORS,
            )

    def test_scrypt_key_derivation_has_expected_size_and_phrase_bounds(self) -> None:
        key = recovery._key(PASSPHRASE, b"0123456789abcdef")
        self.assertEqual(len(key), 32)
        with self.assertRaises(recovery.RecoveryError):
            recovery._key("too-short", b"0123456789abcdef")

    def test_recovery_rechecks_receipt_digests_and_exact_policy_revision(self) -> None:
        queue_data = self.queue_db.read_bytes()
        policy_data = self.policy_db.read_bytes()
        recovery._validate_policy_receipt_links(queue_data, policy_data)

        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(policy_data)
            db.execute("DROP TRIGGER policy_revisions_no_update")
            changed_policy = SourcePolicy.from_mapping({
                **fixture_policy().as_dict(),
                "attribution": "A different immutable policy revision.",
            })
            db.execute(
                "UPDATE policy_revisions SET payload_json = ?, sha256 = ?",
                (changed_policy.canonical_json(), changed_policy.fingerprint()),
            )
            db.commit()
            changed_policy_data = db.serialize()
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_policy_receipt_links(queue_data, changed_policy_data)

        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(queue_data)
            db.execute("DROP TRIGGER source_receipts_no_update")
            db.execute("UPDATE source_receipts SET payload_sha256 = ?", ("f" * 64,))
            db.commit()
            changed_receipt_data = db.serialize()
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_policy_receipt_links(changed_receipt_data, policy_data)

    def test_archive_path_validation_rejects_traversal_and_platform_paths(self) -> None:
        for name in ("../escape", "evidence/../escape", "evidence\\receipt", "/absolute", "evidence/", "evidence/receipt\x00.bin"):
            self.assertFalse(recovery._safe_entry(name), name)
        self.assertTrue(recovery._safe_entry("evidence/a/receipt.bin"))
        self.assertTrue(recovery._safe_entry("case.sqlite3"))

    def test_runtime_config_rejects_secrets_duplicates_and_path_mismatch(self) -> None:
        valid = json.loads(self.runtime_config.read_bytes())
        valid["FORESTPROOF_INTERNAL_API_TOKEN"] = "must-never-be-archived-as-runtime-config"
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_runtime_config(json.dumps(valid).encode())
        valid = json.loads(self.runtime_config.read_bytes())
        valid["web_origin"] = "http://localhost:3000"
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_runtime_config(json.dumps(valid).encode())
        duplicate = b'{"schema_version":1,"schema_version":1}'
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_runtime_config(duplicate)

    def test_secret_files_require_exact_generated_credentials_and_matching_token(self) -> None:
        api = self.api_secrets.read_bytes()
        web = self.web_secrets.read_bytes()
        recovery._validate_secret_pair(api, web)
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_secret_pair(api + b"UNEXPECTED=secret\n", web)
        mismatched_web = web.replace(b"A" * 43, b"C" * 43)
        with self.assertRaises(recovery.RecoveryError):
            recovery._validate_secret_pair(api, mismatched_web)

    @unittest.skipUnless(os.name == "posix", "LIVE bundle creation is Linux-only")
    def test_authenticated_payload_cannot_supply_path_traversal(self) -> None:
        envelope = self.create()
        salt = envelope[len(recovery.MAGIC):len(recovery.MAGIC) + recovery.SALT_SIZE]
        nonce = envelope[len(recovery.MAGIC) + recovery.SALT_SIZE:recovery.HEADER_SIZE]
        plaintext = AESGCM(recovery._key(PASSPHRASE, salt)).decrypt(
            nonce, envelope[recovery.HEADER_SIZE:], envelope[:recovery.HEADER_SIZE]
        )
        # Test the ZIP reader independently with an authenticated but unsafe archive.
        # A valid envelope cannot contain unsafe names through the production builder.
        self.assertTrue(plaintext.startswith(b"PK"))
        memory = io.BytesIO()
        with zipfile.ZipFile(memory, "w") as archive:
            archive.writestr("../escape", b"unsafe")
        salt, nonce = os.urandom(recovery.SALT_SIZE), os.urandom(recovery.NONCE_SIZE)
        header = recovery.MAGIC + salt + nonce
        bad = header + AESGCM(recovery._key(PASSPHRASE, salt)).encrypt(nonce, memory.getvalue(), header)
        with self.assertRaises(recovery.RecoveryError):
            recovery.decrypt_bundle(bad, PASSPHRASE)


if __name__ == "__main__":
    unittest.main()
