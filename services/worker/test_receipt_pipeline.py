from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

import pytest

from services.worker.fixture_runner import FixtureArtifact, FixtureRunner
from services.worker.ingestion_queue import CheckpointConflict, JobQueue, QueueError
from services.worker.source_policy import PolicyDenied, SourcePolicy, SourcePolicyRegistry
from services.worker.source_receipts import ReceiptError, ReceiptIntegrityError, SourceReceipt, SourceReceiptStore


NOW = datetime(2026, 12, 11, 14, 0, tzinfo=timezone.utc)
AREA_SHA256 = "a" * 64
EVIDENCE_SHA256 = "b" * 64
POLICY_ID = "fixture-policy-geta"
SOURCE_ID = "fixture-source"
PRODUCT_ID = "fixture-product-v1"
AREA_ID = "fixture-area-v1"
FIXTURE_KEY = "fixture-observation-1"
PAYLOAD = b'{"fixture":true,"value":"local-only"}'


def evidence(path: str) -> dict[str, str]:
    return {
        "uri": f"https://example.invalid/{path}",
        "sha256": EVIDENCE_SHA256,
        "reviewed_at": "2026-12-10T12:00:00Z",
        "reviewed_by": "reviewer",
    }


def policy_mapping(**overrides) -> dict:
    value = {
        "schema_version": 1,
        "policy_id": POLICY_ID,
        "revision": 1,
        "status": "APPROVED",
        "source_id": SOURCE_ID,
        "product_id": PRODUCT_ID,
        "area_id": AREA_ID,
        "area_sha256": AREA_SHA256,
        "access_mode": "PUBLIC",
        "terms_evidence": evidence("terms"),
        "coverage_evidence": evidence("coverage"),
        "access_evidence": evidence("access"),
        "cost_evidence": evidence("cost"),
        "quota_evidence": evidence("quota"),
        "attribution": "Local fixture exercise; no provider data.",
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
        "valid_from": "2026-12-10T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "approved_by": "owner",
        "approved_at": "2026-12-11T13:00:00Z",
    }
    value.update(overrides)
    return value


def setup_pipeline(tmp_path, *, policy_overrides=None):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    queue_path = private / "worker.sqlite3"
    queue = JobQueue(queue_path, clock=lambda: NOW)
    queue.prepare()
    policies = SourcePolicyRegistry(
        private / "policy.sqlite3", queue_database=queue_path,
    )
    policy = SourcePolicy.from_mapping(policy_mapping(**(policy_overrides or {})))
    policies.record(policy, recorded_at=NOW)
    receipts = SourceReceiptStore(queue_path, queue_database=queue_path)
    fixture = FixtureArtifact(
        source_record_id="observation-2026-12-10",
        source_version="provider-revision-1",
        observed_at="2026-12-10T11:30:00Z",
        acquired_at="2026-12-11T14:00:00Z",
        payload=PAYLOAD,
    )
    runner = FixtureRunner(
        queue, policies, receipts, {FIXTURE_KEY: fixture}, clock=lambda: NOW,
    )
    queue.set_enabled(True, operator_id="owner", reason_code="TEST_SETUP")
    return queue, policies, receipts, runner, policy


def enqueue(
    runner: FixtureRunner,
    *,
    idempotency_key="receipt-run-0001",
    expected_version=0,
    checkpoint_value=None,
):
    return runner.enqueue(
        idempotency_key=idempotency_key,
        policy_id=POLICY_ID,
        policy_revision=1,
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        area_id=AREA_ID,
        area_sha256=AREA_SHA256,
        fixture_key=FIXTURE_KEY,
        checkpoint_name="catalog-cursor",
        checkpoint_value=checkpoint_value or {"after": "observation-2026-12-10"},
        expected_checkpoint_version=expected_version,
        request_limit=1,
        byte_limit=1024,
    )


def test_fixture_runner_commits_receipt_checkpoint_and_job_together(tmp_path):
    queue, _, receipts, runner, policy = setup_pipeline(tmp_path)
    queued = enqueue(runner)

    completed = runner.run_one()

    assert completed is not None and completed.id == queued.id
    assert completed.status == "SUCCEEDED"
    assert completed.requests_used == 1
    assert completed.bytes_used == len(PAYLOAD)
    assert completed.result["execution_mode"] == "FIXTURE"
    assert completed.result["quality_status"] == "PASS"
    assert receipts.summary() == {"receipt_count": 1, "retained_payload_bytes": len(PAYLOAD)}
    receipt = receipts.get(completed.result["receipt_id"])
    assert receipt is not None
    assert receipt.payload == PAYLOAD
    assert receipt.policy_sha256 == policy.fingerprint()
    checkpoint = queue.checkpoint(
        source_id=SOURCE_ID, product_id=PRODUCT_ID, area_id=AREA_ID, name="catalog-cursor",
    )
    assert checkpoint is not None and checkpoint.version == 1
    assert checkpoint.last_job_id == queued.id
    with sqlite3.connect(queue.database) as connection:
        actions = [row[0] for row in connection.execute(
            "SELECT action FROM queue_audit_events WHERE job_id = ? ORDER BY id", (queued.id,),
        )]
    assert "SOURCE_RECEIPT_COMMITTED" in actions
    assert "SOURCE_CHECKPOINT_ADVANCED" in actions
    assert "JOB_COMPLETED" in actions


def test_exact_replay_is_idempotent_but_checkpoint_advances_for_new_job(tmp_path):
    queue, _, receipts, runner, _ = setup_pipeline(tmp_path)
    first = enqueue(runner)
    runner.run_one()
    second = enqueue(
        runner,
        idempotency_key="receipt-run-0002",
        expected_version=1,
        checkpoint_value={"after": "observation-2026-12-10"},
    )

    completed = runner.run_one()

    assert completed is not None and completed.id == second.id
    assert completed.status == "SUCCEEDED"
    assert receipts.summary()["receipt_count"] == 1
    assert queue.checkpoint(
        source_id=SOURCE_ID, product_id=PRODUCT_ID, area_id=AREA_ID, name="catalog-cursor",
    ).version == 2
    with sqlite3.connect(queue.database) as connection:
        actions = [row[0] for row in connection.execute(
            "SELECT action FROM queue_audit_events WHERE job_id = ? ORDER BY id", (second.id,),
        )]
    assert "SOURCE_RECEIPT_REPLAYED" in actions
    assert queue.get_job(first.id).status == "SUCCEEDED"


def test_superseded_policy_denies_claim_and_audits_dead_letter(tmp_path):
    queue, policies, receipts, runner, _ = setup_pipeline(tmp_path)
    queued = enqueue(runner)
    revised = SourcePolicy.from_mapping(policy_mapping(revision=2, status="PROPOSED"))
    policies.record(revised, recorded_at=NOW)

    assert runner.run_one() is None

    assert queue.get_job(queued.id).status == "DEAD_LETTER"
    assert queue.get_job(queued.id).last_error_code == "POLICY_DENIED"
    assert receipts.summary()["receipt_count"] == 0
    with sqlite3.connect(queue.database) as connection:
        action = connection.execute(
            "SELECT action FROM queue_audit_events WHERE job_id = ? ORDER BY id DESC LIMIT 1",
            (queued.id,),
        ).fetchone()[0]
    assert action == "JOB_POLICY_DENIED"


def test_receipt_and_checkpoint_roll_back_together_on_checkpoint_conflict(tmp_path):
    queue, _, receipts, runner, _ = setup_pipeline(tmp_path)
    queued = enqueue(runner, expected_version=4)

    with pytest.raises(CheckpointConflict):
        runner.run_one()

    assert receipts.summary()["receipt_count"] == 0
    assert queue.checkpoint(
        source_id=SOURCE_ID, product_id=PRODUCT_ID, area_id=AREA_ID, name="catalog-cursor",
    ) is None
    assert queue.get_job(queued.id).status == "LEASED"


def test_storage_cap_failure_keeps_receipt_and_checkpoint_unwritten(tmp_path):
    queue, _, receipts, runner, _ = setup_pipeline(tmp_path, policy_overrides={"max_storage_bytes": 1})
    queued = enqueue(runner)

    completed = runner.run_one()

    assert completed is not None and completed.id == queued.id
    assert completed.status == "DEAD_LETTER"
    assert completed.last_error_code == "STORAGE_BUDGET"
    assert receipts.summary()["receipt_count"] == 0
    assert queue.checkpoint(
        source_id=SOURCE_ID, product_id=PRODUCT_ID, area_id=AREA_ID, name="catalog-cursor",
    ) is None


def test_policy_must_allow_bytes_and_metadata_before_enqueue(tmp_path):
    _, _, _, runner, _ = setup_pipeline(tmp_path, policy_overrides={"retain_source_bytes": "DENY"})

    with pytest.raises(PolicyDenied, match="retain source bytes"):
        enqueue(runner)


def test_receipt_table_is_append_only_and_reader_detects_payload_tampering(tmp_path):
    queue, _, receipts, runner, _ = setup_pipeline(tmp_path)
    queued = enqueue(runner)
    completed = runner.run_one()
    assert completed is not None and completed.id == queued.id
    receipt_id = completed.result["receipt_id"]

    with sqlite3.connect(queue.database) as connection:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM source_receipts WHERE receipt_id = ?", (receipt_id,))
    with sqlite3.connect(queue.database) as connection:
        connection.execute("DROP TRIGGER source_receipts_no_update")
        connection.execute(
            "UPDATE source_receipts SET payload = ? WHERE receipt_id = ?",
            (sqlite3.Binary(b"tampered"), receipt_id),
        )
    with pytest.raises(ReceiptIntegrityError, match="payload digest"):
        receipts.get(receipt_id)


def test_receipt_cannot_be_committed_without_charged_retrieval(tmp_path):
    queue, _, receipts, runner, policy = setup_pipeline(tmp_path)
    queued = enqueue(runner)
    claimed = queue.claim_next("fixture-worker")
    assert claimed is not None
    receipt = SourceReceipt.create(
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        area_id=AREA_ID,
        area_sha256=AREA_SHA256,
        source_record_id="observation-2026-12-10",
        source_version="provider-revision-1",
        observed_at="2026-12-10T11:30:00Z",
        acquired_at="2026-12-11T14:00:00Z",
        policy_id=POLICY_ID,
        policy_revision=1,
        policy_sha256=policy.fingerprint(),
        validator_id="fixture-validator",
        validator_version="v1",
        quality_status="PASS",
        quality_checks=("FIXTURE_SHAPE_VALID",),
        media_type="application/json",
        payload=PAYLOAD,
    )

    with pytest.raises(QueueError, match="charged retrieval request"):
        queue.complete(
            claimed.id,
            claimed.lease_token or "",
            receipt=receipt,
            max_storage_bytes=policy.max_storage_bytes,
            checkpoint_name="catalog-cursor",
            checkpoint_value={"after": "observation-2026-12-10"},
            expected_checkpoint_version=0,
        )

    assert queue.get_job(queued.id).status == "LEASED"
    assert receipts.summary()["receipt_count"] == 0


def test_v2_receipt_binds_a_normalized_observation_and_rejects_sensitive_keys():
    normalized = {"schema_version": 1, "classification": "SOURCE_CLASS"}
    receipt = SourceReceipt.create(
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        area_id=AREA_ID,
        area_sha256=AREA_SHA256,
        source_record_id="observation-normalized-1",
        source_version="provider-revision-1",
        observed_at="2026-12-10T11:30:00Z",
        acquired_at="2026-12-11T14:00:00Z",
        policy_id=POLICY_ID,
        policy_revision=1,
        policy_sha256="c" * 64,
        validator_id="fixture-validator",
        validator_version="v1",
        quality_status="PASS",
        quality_checks=("FIXTURE_SHAPE_VALID",),
        media_type="application/json",
        payload=PAYLOAD,
        normalized_observation=normalized,
    )

    assert receipt.as_dict()["schema_version"] == 2
    assert receipt.normalized_observation == normalized
    restored = SourceReceipt.from_stored(receipt.canonical_json(), receipt.payload, receipt.envelope_sha256())
    assert restored.normalized_observation == normalized
    assert restored.normalized_observation_sha256 == receipt.normalized_observation_sha256

    altered = {**receipt.as_dict(), "normalized_observation": {**normalized, "classification": "ALTERED"}}
    altered_json = json.dumps(altered, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    with pytest.raises(ReceiptIntegrityError, match="envelope digest"):
        SourceReceipt.from_stored(altered_json, receipt.payload, receipt.envelope_sha256())

    with pytest.raises(ReceiptError, match="prohibited field"):
        SourceReceipt.create(
            source_id=SOURCE_ID, product_id=PRODUCT_ID, area_id=AREA_ID, area_sha256=AREA_SHA256,
            source_record_id="observation-secret-1", source_version="provider-revision-1",
            observed_at="2026-12-10T11:30:00Z", acquired_at="2026-12-11T14:00:00Z",
            policy_id=POLICY_ID, policy_revision=1, policy_sha256="c" * 64,
            validator_id="fixture-validator", validator_version="v1", quality_status="PASS",
            quality_checks=("FIXTURE_SHAPE_VALID",), media_type="application/json", payload=PAYLOAD,
            normalized_observation={"api_key": "never-allowed"},
        )
