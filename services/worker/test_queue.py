from __future__ import annotations

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from services.worker.ingestion_queue import (
    BudgetExceeded,
    CheckpointConflict,
    IdempotencyConflict,
    InvalidTransition,
    JobQueue,
    LeaseLost,
    main,
)
from services.worker.source_policy import PolicyDenied


class Clock:
    def __init__(self) -> None:
        self.value = datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.value

    def advance(self, seconds: int) -> None:
        self.value += timedelta(seconds=seconds)


def make_queue(tmp_path, clock: Clock | None = None) -> JobQueue:
    queue = JobQueue(tmp_path / "private" / "ingestion-queue.sqlite3", clock=clock or Clock())
    queue.prepare()
    return queue


def enqueue(queue: JobQueue, key: str = "catalog-date-001", **overrides):
    values = {
        "idempotency_key": key,
        "source_id": "nasa-opera",
        "product_id": "dist-alert-hls-v1",
        "area_id": "research-area-v1",
        "operation": "discover",
        "request": {"start": "2026-11-01", "end": "2026-11-30"},
    }
    values.update(overrides)
    return queue.enqueue(**values)


def enable(queue: JobQueue) -> None:
    queue.set_enabled(True, operator_id="owner", reason_code="TEST_SETUP")


def test_queue_is_disabled_by_default_and_enqueue_is_idempotent(tmp_path):
    queue = make_queue(tmp_path)
    first = enqueue(queue)
    duplicate = enqueue(queue)

    assert queue.snapshot()["enabled"] is False
    assert queue.claim_next("worker-a") is None
    assert duplicate.id == first.id
    assert duplicate.status == "QUEUED"
    with pytest.raises(IdempotencyConflict):
        enqueue(queue, request={"start": "2026-11-02", "end": "2026-11-30"})

    enable(queue)
    claimed = queue.claim_next("worker-a")
    assert claimed is not None
    assert claimed.lease_token
    assert claimed.lease_token not in repr(claimed)


def test_expired_lease_is_reclaimed_and_stale_worker_cannot_commit(tmp_path):
    clock = Clock()
    queue = make_queue(tmp_path, clock)
    enable(queue)
    original = enqueue(queue)
    first = queue.claim_next("worker-a", lease_seconds=30)
    assert first is not None and first.id == original.id

    clock.advance(31)
    replacement = queue.claim_next("worker-a", lease_seconds=30)
    assert replacement is not None
    assert replacement.id == first.id
    assert replacement.attempts == 2
    assert replacement.lease_token != first.lease_token
    with pytest.raises(LeaseLost):
        queue.complete(first.id, first.lease_token or "")
    assert queue.complete(replacement.id, replacement.lease_token or "").status == "SUCCEEDED"


def test_revoked_policy_dead_letters_expired_lease_and_clears_lease_fields(tmp_path):
    clock = Clock()
    queue = make_queue(tmp_path, clock)
    enable(queue)
    original = enqueue(queue)
    claimed = queue.claim_next("worker-a", lease_seconds=10)
    assert claimed is not None and claimed.id == original.id

    clock.advance(11)

    def deny_policy(_job):
        raise PolicyDenied("revoked")

    assert queue.claim_next("worker-b", pre_claim=deny_policy) is None
    denied = queue.get_job(original.id)
    assert denied.status == "DEAD_LETTER"
    assert denied.last_error_code == "POLICY_DENIED"
    with sqlite3.connect(queue.database) as db:
        fields = db.execute(
            "SELECT lease_owner, lease_token, lease_expires_at FROM ingestion_jobs WHERE id = ?",
            (original.id,),
        ).fetchone()
        audit = db.execute(
            "SELECT action, reason_code FROM queue_audit_events WHERE job_id = ? ORDER BY id DESC LIMIT 1",
            (original.id,),
        ).fetchone()
    assert fields == (None, None, None)
    assert audit == ("JOB_POLICY_DENIED", "POLICY_DENIED")


def test_retry_backoff_is_bounded_and_dead_letter_replay_preserves_original(tmp_path):
    clock = Clock()
    queue = make_queue(tmp_path, clock)
    enable(queue)
    job = enqueue(queue, max_attempts=2)

    first = queue.claim_next("worker-a")
    assert first is not None
    retried = queue.fail(first.id, first.lease_token or "", error_code="HTTP_503", retryable=True)
    assert retried.status == "QUEUED"
    assert retried.available_at == "2026-12-11T09:00:30.000000Z"
    assert queue.claim_next("worker-a") is None

    clock.advance(30)
    second = queue.claim_next("worker-a")
    assert second is not None and second.attempts == 2
    dead = queue.fail(second.id, second.lease_token or "", error_code="HTTP_503", retryable=True)
    assert dead.status == "DEAD_LETTER"
    assert dead.last_error_code == "HTTP_503"

    replay = queue.replay(
        dead.id, operator_id="owner", reason_code="AFTER_FIX", replay_key="replay-key-01"
    )
    repeated_replay = queue.replay(
        dead.id, operator_id="owner", reason_code="AFTER_FIX", replay_key="replay-key-01"
    )
    assert replay.id != dead.id
    assert replay.id == repeated_replay.id
    assert replay.status == "QUEUED"
    assert replay.request == dead.request
    assert queue.get_job(dead.id).status == "DEAD_LETTER"


def test_request_and_byte_budgets_stop_job_at_the_limit(tmp_path):
    queue = make_queue(tmp_path)
    enable(queue)
    job = enqueue(queue, request_limit=1, byte_limit=16)
    claimed = queue.claim_next("worker-a")
    assert claimed is not None
    within_budget = queue.charge_usage(
        job.id, claimed.lease_token or "", requests=1, transferred_bytes=16
    )
    assert within_budget.requests_used == 1
    assert within_budget.bytes_used == 16

    with pytest.raises(BudgetExceeded):
        queue.charge_usage(job.id, claimed.lease_token or "", transferred_bytes=1)
    assert queue.get_job(job.id).status == "DEAD_LETTER"
    with pytest.raises(LeaseLost):
        queue.complete(job.id, claimed.lease_token or "")


def test_checkpoint_and_job_completion_commit_atomically_with_compare_and_swap(tmp_path):
    queue = make_queue(tmp_path)
    enable(queue)
    enqueue(queue, "run-a")
    enqueue(queue, "run-b")

    first = queue.claim_next("worker-a")
    assert first is not None
    queue.complete(
        first.id,
        first.lease_token or "",
        result={"products_seen": 2},
        checkpoint_name="catalog-cursor",
        checkpoint_value={"last_item": "scene-2026-11-03"},
        expected_checkpoint_version=0,
    )
    saved = queue.checkpoint(
        source_id="nasa-opera", product_id="dist-alert-hls-v1",
        area_id="research-area-v1", name="catalog-cursor",
    )
    assert saved is not None and saved.version == 1
    assert saved.last_job_id == first.id

    second = queue.claim_next("worker-a")
    assert second is not None and second.id != first.id
    with pytest.raises(CheckpointConflict):
        queue.complete(
            second.id, second.lease_token or "", checkpoint_name="catalog-cursor",
            checkpoint_value={"last_item": "scene-2026-11-04"}, expected_checkpoint_version=0,
        )
    assert queue.get_job(second.id).status == "LEASED"
    completed = queue.complete(
        second.id, second.lease_token or "", checkpoint_name="catalog-cursor",
        checkpoint_value={"last_item": "scene-2026-11-04"}, expected_checkpoint_version=1,
    )
    assert completed.status == "SUCCEEDED"
    assert queue.checkpoint(
        source_id="nasa-opera", product_id="dist-alert-hls-v1",
        area_id="research-area-v1", name="catalog-cursor",
    ).version == 2


def test_emergency_disable_cancels_leases_and_prevents_late_commit(tmp_path):
    queue = make_queue(tmp_path)
    enable(queue)
    job = enqueue(queue)
    claimed = queue.claim_next("worker-a")
    assert claimed is not None

    queue.set_enabled(False, operator_id="owner", reason_code="SOURCE_TERMS_EXPIRED")
    assert queue.snapshot()["enabled"] is False
    assert queue.get_job(job.id).status == "CANCELLED"
    with pytest.raises(LeaseLost):
        queue.charge_usage(job.id, claimed.lease_token or "", requests=1)
    assert queue.claim_next("worker-a") is None


def test_cancel_is_audited_and_terminal_jobs_cannot_be_cancelled(tmp_path):
    queue = make_queue(tmp_path)
    job = enqueue(queue)
    cancelled = queue.cancel(job.id, operator_id="owner", reason_code="AREA_WITHDRAWN")
    assert cancelled.status == "CANCELLED"
    with pytest.raises(InvalidTransition):
        queue.cancel(job.id, operator_id="owner", reason_code="AREA_WITHDRAWN")
    with sqlite3.connect(queue.database) as db:
        events = db.execute("SELECT action, operator_id, reason_code FROM queue_audit_events").fetchall()
    assert events == [
        ("JOB_ENQUEUED", "system", "IDEMPOTENT_CREATE"),
        ("JOB_CANCELLED", "owner", "AREA_WITHDRAWN"),
    ]


def test_jobs_and_checkpoints_survive_reopening_queue_file(tmp_path):
    queue = make_queue(tmp_path)
    job = enqueue(queue)
    reopened = JobQueue(queue.database)
    reopened.prepare()
    assert reopened.get_job(job.id).request == job.request
    assert reopened.snapshot()["jobs"]["queued"] == 1
    assert reopened.snapshot()["enabled"] is False


def test_secret_fields_are_rejected_and_cli_status_is_non_sensitive(tmp_path, capsys):
    queue = make_queue(tmp_path)
    with pytest.raises(ValueError, match="Secret-like"):
        enqueue(queue, request={"catalog": {"api_key": "must-never-be-stored"}})
    assert main(["--database", str(queue.database), "status"]) == 0
    output = capsys.readouterr().out
    parsed = json.loads(output)
    assert parsed["enabled"] is False
    assert "must-never-be-stored" not in output
    assert "lease_token" not in output


def test_queue_requires_file_backed_storage_and_validates_worker_ids(tmp_path):
    with pytest.raises(ValueError, match="file-backed"):
        JobQueue(":memory:")
    queue = make_queue(tmp_path)
    enable(queue)
    enqueue(queue)
    with pytest.raises(ValueError, match="operator_id"):
        queue.claim_next("Bad Worker")


def test_audit_events_are_append_only_and_leases_exhaust_to_dead_letter(tmp_path):
    clock = Clock()
    queue = make_queue(tmp_path, clock)
    enable(queue)
    job = enqueue(queue, max_attempts=1)
    claimed = queue.claim_next("worker-a", lease_seconds=1)
    assert claimed is not None
    clock.advance(2)
    assert queue.claim_next("worker-a") is None
    assert queue.get_job(job.id).status == "DEAD_LETTER"

    with sqlite3.connect(queue.database) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("UPDATE queue_audit_events SET reason_code = 'ALTERED' WHERE job_id = ?", (job.id,))
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM queue_audit_events WHERE job_id = ?", (job.id,))
        exhausted = db.execute(
            "SELECT action, reason_code FROM queue_audit_events WHERE job_id = ? ORDER BY id DESC LIMIT 1",
            (job.id,),
        ).fetchone()
    assert exhausted == ("JOB_DEAD_LETTERED", "LEASE_EXHAUSTED")


def test_queue_database_cannot_be_the_configured_demo_database(tmp_path, monkeypatch):
    demo_database = tmp_path / "forestproof-demo.sqlite3"
    monkeypatch.setenv("FORESTPROOF_SQLITE_PATH", str(demo_database))
    with pytest.raises(ValueError, match="separate from DEMO"):
        JobQueue(demo_database)


def test_concurrent_workers_cannot_claim_the_same_job(tmp_path):
    queue = make_queue(tmp_path)
    enable(queue)
    enqueue(queue)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(queue.claim_next, ("worker-a", "worker-b")))
    claimed = [job for job in results if job is not None]
    assert len(claimed) == 1
    assert queue.snapshot()["jobs"]["leased"] == 1


def test_schema_version_is_recorded_and_future_schema_is_rejected(tmp_path):
    queue = make_queue(tmp_path)
    with sqlite3.connect(queue.database) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 2

    future_path = tmp_path / "future" / "queue.sqlite3"
    future_path.parent.mkdir(mode=0o700)
    with sqlite3.connect(future_path) as db:
        db.execute("PRAGMA user_version = 3")
    future_path.chmod(0o600)
    with pytest.raises(RuntimeError, match="newer than this worker supports"):
        JobQueue(future_path).prepare()
