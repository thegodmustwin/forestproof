"""A small, durable, fail-closed job queue for future source adapters.

This module performs no network access and does not activate a data source.
Workers must be explicitly enabled by an operator after source, area, rights,
identity, and storage gates have been satisfied. The queue database is a
separate operational store; it must not share the DEMO case database.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping

from services.worker.source_receipts import SourceReceipt, insert_receipt, prepare_receipt_schema
from services.worker.source_policy import PolicyError
from services.worker.private_storage import ensure_private_sqlite_path


_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_OPERATOR = re.compile(r"[a-z][a-z0-9._-]{0,62}\Z")
_IDEMPOTENCY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,254}\Z")
_ERROR_CODE = re.compile(r"[A-Z][A-Z0-9_-]{0,63}\Z")
_REPLAY_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{7,95}\Z")
_SECRET_FIELD = re.compile(
    r"(authorization|api[_-]?key|access[_-]?token|refresh[_-]?token|"
    r"password|passwd|secret|credential|private[_-]?key)",
    re.IGNORECASE,
)
_OPERATIONS = frozenset({"discover", "retrieve", "validate", "import"})
_MAX_REQUEST_BYTES = 64 * 1024
_MAX_RESULT_BYTES = 32 * 1024
_MAX_LEASE_SECONDS = 3600
_MAX_ATTEMPTS = 20
_RETRY_BASE_SECONDS = 30
_RETRY_MAX_SECONDS = 3600


class QueueError(RuntimeError):
    """Base class for queue contract errors."""


class IdempotencyConflict(QueueError):
    """An idempotency key was reused for different work."""


class InvalidTransition(QueueError):
    """A requested job state transition is not allowed."""


class LeaseLost(QueueError):
    """The caller no longer owns a live job lease."""


class BudgetExceeded(QueueError):
    """A job exceeded its explicitly recorded request or transfer budget."""


class CheckpointConflict(QueueError):
    """A source checkpoint changed since this job read it."""


@dataclass(frozen=True)
class Job:
    id: str
    idempotency_key: str
    source_id: str
    product_id: str
    area_id: str
    operation: str
    request: Mapping[str, Any]
    status: str
    attempts: int
    max_attempts: int
    request_limit: int
    byte_limit: int
    requests_used: int
    bytes_used: int
    available_at: str
    lease_owner: str | None
    lease_expires_at: str | None
    last_error_code: str | None
    result: Mapping[str, Any] | None
    created_at: str
    updated_at: str
    lease_token: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Checkpoint:
    source_id: str
    product_id: str
    area_id: str
    name: str
    version: int
    value: Mapping[str, Any]
    updated_at: str
    last_job_id: str


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A timezone-aware timestamp is required")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _validate_identifier(value: str, label: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"{label} must be a stable, non-secret identifier")
    return value


def _validate_operator(value: str) -> str:
    if not isinstance(value, str) or not _OPERATOR.fullmatch(value):
        raise ValueError("operator_id must be a pseudonymous lower-case identifier")
    return value


def _validate_reason(value: str) -> str:
    if not isinstance(value, str) or not _ERROR_CODE.fullmatch(value):
        raise ValueError("reason_code must be a short uppercase code, not free text")
    return value


def _validate_no_secret_fields(value: Any, path: str = "request") -> None:
    if isinstance(value, Mapping):
        for key, nested in value.items():
            if not isinstance(key, str):
                raise ValueError("Request object keys must be strings")
            if _SECRET_FIELD.search(key):
                raise ValueError(f"Secret-like field is not permitted in {path}")
            _validate_no_secret_fields(nested, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, nested in enumerate(value):
            _validate_no_secret_fields(nested, f"{path}[{index}]")


def _canonical_json(value: Mapping[str, Any], *, maximum_bytes: int, label: str) -> tuple[str, str]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be an object")
    _validate_no_secret_fields(value, label)
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} must contain JSON-compatible values") from error
    raw = encoded.encode("utf-8")
    if len(raw) > maximum_bytes:
        raise ValueError(f"{label} exceeds the {maximum_bytes}-byte limit")
    return encoded, hashlib.sha256(raw).hexdigest()


def _row_to_job(row: sqlite3.Row) -> Job:
    return Job(
        id=row["id"],
        idempotency_key=row["idempotency_key"],
        source_id=row["source_id"],
        product_id=row["product_id"],
        area_id=row["area_id"],
        operation=row["operation"],
        request=json.loads(row["request_json"]),
        status=row["status"],
        attempts=row["attempts"],
        max_attempts=row["max_attempts"],
        request_limit=row["request_limit"],
        byte_limit=row["byte_limit"],
        requests_used=row["requests_used"],
        bytes_used=row["bytes_used"],
        available_at=row["available_at"],
        lease_owner=row["lease_owner"],
        lease_expires_at=row["lease_expires_at"],
        last_error_code=row["last_error_code"],
        result=json.loads(row["result_json"]) if row["result_json"] is not None else None,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        lease_token=row["lease_token"],
    )


class JobQueue:
    """Transactional SQLite queue with leases, budgets, retries and CAS checkpoints.

    The engine deliberately has no provider adapter or scheduler. A future
    adapter must supply only non-secret, bounded request metadata and must be
    separately gated by its source/area policy before creating work.
    """

    def __init__(self, database: str | Path, *, clock: Callable[[], datetime] = _utc_now):
        if str(database) == ":memory:":
            raise ValueError("Use a private file-backed queue so restart recovery can be tested")
        self.database = Path(database)
        default_demo_database = Path(__file__).resolve().parents[2] / "data" / "local" / "forestproof.db"
        configured_demo_database = os.getenv("FORESTPROOF_SQLITE_PATH")
        demo_paths = [default_demo_database]
        if configured_demo_database:
            demo_paths.append(Path(configured_demo_database))
        if any(self.database.resolve(strict=False) == path.resolve(strict=False) for path in demo_paths):
            raise ValueError("The ingestion queue must use a dedicated database separate from DEMO storage")
        self._clock = clock

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        ensure_private_sqlite_path(self.database)
        connection = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            yield connection
        finally:
            connection.close()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                yield connection
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def prepare(self) -> None:
        """Create or validate the dedicated queue schema; disabled by default."""
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            schema_version = connection.execute("PRAGMA user_version").fetchone()[0]
            if schema_version > 2:
                raise RuntimeError("Queue database schema is newer than this worker supports")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS queue_control (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)),
                    updated_at TEXT NOT NULL
                );
                INSERT OR IGNORE INTO queue_control(singleton, enabled, updated_at)
                VALUES (1, 0, '1970-01-01T00:00:00.000000Z');

                CREATE TABLE IF NOT EXISTS ingestion_jobs (
                    id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    request_sha256 TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    area_id TEXT NOT NULL,
                    operation TEXT NOT NULL CHECK (operation IN ('discover', 'retrieve', 'validate', 'import')),
                    request_json TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('QUEUED', 'LEASED', 'SUCCEEDED', 'DEAD_LETTER', 'CANCELLED')),
                    attempts INTEGER NOT NULL CHECK (attempts >= 0),
                    max_attempts INTEGER NOT NULL CHECK (max_attempts BETWEEN 1 AND 20),
                    request_limit INTEGER NOT NULL CHECK (request_limit >= 0),
                    byte_limit INTEGER NOT NULL CHECK (byte_limit >= 0),
                    requests_used INTEGER NOT NULL DEFAULT 0 CHECK (requests_used >= 0),
                    bytes_used INTEGER NOT NULL DEFAULT 0 CHECK (bytes_used >= 0),
                    available_at TEXT NOT NULL,
                    lease_owner TEXT,
                    lease_token TEXT,
                    lease_expires_at TEXT,
                    last_error_code TEXT,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    CHECK (
                        (status = 'LEASED' AND lease_owner IS NOT NULL AND lease_token IS NOT NULL AND lease_expires_at IS NOT NULL)
                        OR
                        (status <> 'LEASED' AND lease_owner IS NULL AND lease_token IS NULL AND lease_expires_at IS NULL)
                    )
                );
                CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_ready
                    ON ingestion_jobs(status, available_at, created_at);
                CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_lease
                    ON ingestion_jobs(status, lease_expires_at);

                CREATE TABLE IF NOT EXISTS source_checkpoints (
                    source_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    area_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    version INTEGER NOT NULL CHECK (version > 0),
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_job_id TEXT NOT NULL REFERENCES ingestion_jobs(id),
                    PRIMARY KEY (source_id, product_id, area_id, name)
                );

                CREATE TABLE IF NOT EXISTS queue_audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    operator_id TEXT NOT NULL,
                    reason_code TEXT NOT NULL,
                    job_id TEXT REFERENCES ingestion_jobs(id),
                    occurred_at TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS queue_audit_events_no_update
                    BEFORE UPDATE ON queue_audit_events
                    BEGIN SELECT RAISE(ABORT, 'queue audit events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS queue_audit_events_no_delete
                    BEFORE DELETE ON queue_audit_events
                    BEGIN SELECT RAISE(ABORT, 'queue audit events are append-only'); END;
                """
            )
            prepare_receipt_schema(connection)
            connection.execute("PRAGMA user_version = 2")

    def _audit(
        self,
        connection: sqlite3.Connection,
        action: str,
        operator_id: str,
        reason_code: str,
        job_id: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        operator_id = _validate_operator(operator_id)
        reason_code = _validate_reason(reason_code)
        if not isinstance(action, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", action):
            raise ValueError("action must be a sanitized uppercase code")
        metadata_json, _ = _canonical_json(metadata or {}, maximum_bytes=4096, label="metadata")
        connection.execute(
            """INSERT INTO queue_audit_events(action, operator_id, reason_code, job_id, occurred_at, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (action, operator_id, reason_code, job_id, _timestamp(self._clock()), metadata_json),
        )

    def enqueue(
        self,
        *,
        idempotency_key: str,
        source_id: str,
        product_id: str,
        area_id: str,
        operation: str,
        request: Mapping[str, Any],
        max_attempts: int = 5,
        request_limit: int = 20,
        byte_limit: int = 32 * 1024 * 1024,
    ) -> Job:
        if not isinstance(idempotency_key, str) or not _IDEMPOTENCY.fullmatch(idempotency_key):
            raise ValueError("idempotency_key must be a stable, non-secret identifier")
        source_id = _validate_identifier(source_id, "source_id")
        product_id = _validate_identifier(product_id, "product_id")
        area_id = _validate_identifier(area_id, "area_id")
        if operation not in _OPERATIONS:
            raise ValueError("operation must be discover, retrieve, validate, or import")
        if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not 1 <= max_attempts <= _MAX_ATTEMPTS:
            raise ValueError("max_attempts must be between 1 and 20")
        for name, value in (("request_limit", request_limit), ("byte_limit", byte_limit)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        request_json, digest = _canonical_json(request, maximum_bytes=_MAX_REQUEST_BYTES, label="request")
        now = _timestamp(self._clock())

        with self._transaction() as connection:
            existing = connection.execute(
                "SELECT * FROM ingestion_jobs WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if existing is not None:
                same_identity = (
                    existing["request_sha256"] == digest
                    and existing["source_id"] == source_id
                    and existing["product_id"] == product_id
                    and existing["area_id"] == area_id
                    and existing["operation"] == operation
                    and existing["max_attempts"] == max_attempts
                    and existing["request_limit"] == request_limit
                    and existing["byte_limit"] == byte_limit
                )
                if not same_identity:
                    raise IdempotencyConflict("Idempotency key already identifies different work")
                self._audit(
                    connection, "DUPLICATE_JOB_SUPPRESSED", "system", "IDEMPOTENT_REPLAY",
                    existing["id"],
                )
                return _row_to_job(existing)

            job_id = f"job_{uuid.uuid4().hex}"
            connection.execute(
                """INSERT INTO ingestion_jobs(
                    id, idempotency_key, request_sha256, source_id, product_id, area_id, operation,
                    request_json, status, attempts, max_attempts, request_limit, byte_limit,
                    available_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'QUEUED', 0, ?, ?, ?, ?, ?, ?)""",
                (
                    job_id, idempotency_key, digest, source_id, product_id, area_id, operation,
                    request_json, max_attempts, request_limit, byte_limit, now, now, now,
                ),
            )
            self._audit(
                connection, "JOB_ENQUEUED", "system", "IDEMPOTENT_CREATE", job_id,
                {"source_id": source_id, "product_id": product_id, "area_id": area_id, "operation": operation},
            )
            row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            assert row is not None
            return _row_to_job(row)

    def _require_live_lease(self, connection: sqlite3.Connection, job_id: str, lease_token: str) -> sqlite3.Row:
        row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
        now = _timestamp(self._clock())
        if (
            row is None
            or row["status"] != "LEASED"
            or row["lease_token"] != lease_token
            or row["lease_expires_at"] <= now
        ):
            raise LeaseLost("The job lease is absent, expired, or owned by another worker")
        return row

    def claim_next(
        self,
        worker_id: str,
        *,
        lease_seconds: int = 300,
        pre_claim: Callable[[Job], None] | None = None,
    ) -> Job | None:
        worker_id = _validate_operator(worker_id)
        if not isinstance(lease_seconds, int) or isinstance(lease_seconds, bool) or not 1 <= lease_seconds <= _MAX_LEASE_SECONDS:
            raise ValueError("lease_seconds must be between 1 and 3600")
        now_dt = self._clock()
        now = _timestamp(now_dt)
        expires = _timestamp(now_dt + timedelta(seconds=lease_seconds))
        with self._transaction() as connection:
            enabled = connection.execute("SELECT enabled FROM queue_control WHERE singleton = 1").fetchone()
            if enabled is None or enabled["enabled"] != 1:
                return None
            exhausted = connection.execute(
                "SELECT id FROM ingestion_jobs WHERE status = 'LEASED' AND lease_expires_at <= ? AND attempts >= max_attempts",
                (now,),
            ).fetchall()
            connection.execute(
                """UPDATE ingestion_jobs
                   SET status = 'DEAD_LETTER', last_error_code = 'LEASE_EXHAUSTED',
                       lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                   WHERE status = 'LEASED' AND lease_expires_at <= ? AND attempts >= max_attempts""",
                (now, now),
            )
            for expired in exhausted:
                self._audit(connection, "JOB_DEAD_LETTERED", worker_id, "LEASE_EXHAUSTED", expired["id"])
            row = connection.execute(
                """SELECT * FROM ingestion_jobs
                   WHERE attempts < max_attempts AND (
                     (status = 'QUEUED' AND available_at <= ?)
                     OR (status = 'LEASED' AND lease_expires_at <= ?)
                   )
                   ORDER BY available_at ASC, created_at ASC, id ASC
                   LIMIT 1""",
                (now, now),
            ).fetchone()
            if row is None:
                return None
            if pre_claim is not None:
                try:
                    pre_claim(_row_to_job(row))
                except PolicyError:
                    connection.execute(
                        """UPDATE ingestion_jobs SET status = 'DEAD_LETTER',
                           last_error_code = 'POLICY_DENIED', lease_owner = NULL,
                           lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                           WHERE id = ? AND status IN ('QUEUED', 'LEASED')""",
                        (now, row["id"]),
                    )
                    self._audit(
                        connection, "JOB_POLICY_DENIED", worker_id, "POLICY_DENIED", row["id"],
                    )
                    return None
            lease_token = uuid.uuid4().hex + uuid.uuid4().hex
            lease_reclaimed = row["status"] == "LEASED"
            connection.execute(
                """UPDATE ingestion_jobs
                   SET status = 'LEASED', attempts = attempts + 1, lease_owner = ?,
                       lease_token = ?, lease_expires_at = ?, updated_at = ?
                   WHERE id = ?""",
                (worker_id, lease_token, expires, now, row["id"]),
            )
            claimed = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (row["id"],)).fetchone()
            assert claimed is not None
            self._audit(
                connection,
                "JOB_LEASE_RECLAIMED" if lease_reclaimed else "JOB_LEASED",
                worker_id,
                "LEASE_EXPIRED" if lease_reclaimed else f"ATTEMPT_{claimed['attempts']}",
                row["id"],
                {"attempt": claimed["attempts"], "lease_expires_at": expires},
            )
            return _row_to_job(claimed)

    def renew_lease(self, job_id: str, lease_token: str, *, lease_seconds: int = 300) -> Job:
        if not isinstance(lease_seconds, int) or isinstance(lease_seconds, bool) or not 1 <= lease_seconds <= _MAX_LEASE_SECONDS:
            raise ValueError("lease_seconds must be between 1 and 3600")
        now_dt = self._clock()
        now = _timestamp(now_dt)
        expires = _timestamp(now_dt + timedelta(seconds=lease_seconds))
        with self._transaction() as connection:
            self._require_live_lease(connection, job_id, lease_token)
            connection.execute(
                "UPDATE ingestion_jobs SET lease_expires_at = ?, updated_at = ? WHERE id = ?",
                (expires, now, job_id),
            )
            row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            assert row is not None
            return _row_to_job(row)

    def charge_usage(
        self,
        job_id: str,
        lease_token: str,
        *,
        requests: int = 0,
        transferred_bytes: int = 0,
    ) -> Job:
        for name, value in (("requests", requests), ("transferred_bytes", transferred_bytes)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if requests == 0 and transferred_bytes == 0:
            raise ValueError("At least one usage counter must increase")
        breach = False
        with self._transaction() as connection:
            row = self._require_live_lease(connection, job_id, lease_token)
            request_total = row["requests_used"] + requests
            byte_total = row["bytes_used"] + transferred_bytes
            if request_total > row["request_limit"] or byte_total > row["byte_limit"]:
                now = _timestamp(self._clock())
                connection.execute(
                    """UPDATE ingestion_jobs SET status = 'DEAD_LETTER', last_error_code = 'BUDGET_EXCEEDED',
                       lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                       WHERE id = ?""",
                    (now, job_id),
                )
                self._audit(
                    connection, "JOB_DEAD_LETTERED", row["lease_owner"], "BUDGET_EXCEEDED", job_id,
                    {"requests_used": request_total, "bytes_used": byte_total},
                )
                breach = True
            else:
                now = _timestamp(self._clock())
                connection.execute(
                    """UPDATE ingestion_jobs SET requests_used = ?, bytes_used = ?, updated_at = ?
                       WHERE id = ?""",
                    (request_total, byte_total, now, job_id),
                )
                row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
                assert row is not None
                result = _row_to_job(row)
        if breach:
            raise BudgetExceeded("The job exceeded its request or transfer budget and was stopped")
        return result

    def fail(
        self,
        job_id: str,
        lease_token: str,
        *,
        error_code: str,
        retryable: bool,
    ) -> Job:
        if not isinstance(error_code, str) or not _ERROR_CODE.fullmatch(error_code):
            raise ValueError("error_code must be a sanitized uppercase code")
        if not isinstance(retryable, bool):
            raise ValueError("retryable must be true or false")
        now_dt = self._clock()
        now = _timestamp(now_dt)
        with self._transaction() as connection:
            row = self._require_live_lease(connection, job_id, lease_token)
            worker_id = row["lease_owner"]
            can_retry = retryable and row["attempts"] < row["max_attempts"]
            delay = min(_RETRY_BASE_SECONDS * (2 ** max(0, row["attempts"] - 1)), _RETRY_MAX_SECONDS)
            available = _timestamp(now_dt + timedelta(seconds=delay)) if can_retry else now
            state = "QUEUED" if can_retry else "DEAD_LETTER"
            connection.execute(
                """UPDATE ingestion_jobs SET status = ?, available_at = ?, last_error_code = ?,
                   lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                   WHERE id = ?""",
                (state, available, error_code, now, job_id),
            )
            self._audit(
                connection,
                "JOB_RETRY_SCHEDULED" if can_retry else "JOB_DEAD_LETTERED",
                worker_id,
                error_code,
                job_id,
                {"attempt": row["attempts"], "retry_at": available if can_retry else None},
            )
            updated = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            assert updated is not None
            return _row_to_job(updated)

    def complete(
        self,
        job_id: str,
        lease_token: str,
        *,
        result: Mapping[str, Any] | None = None,
        receipt: SourceReceipt | None = None,
        max_storage_bytes: int | None = None,
        checkpoint_name: str | None = None,
        checkpoint_value: Mapping[str, Any] | None = None,
        expected_checkpoint_version: int | None = None,
    ) -> Job:
        result_json: str | None = None
        if result is not None:
            result_json, _ = _canonical_json(result, maximum_bytes=_MAX_RESULT_BYTES, label="result")
        if receipt is not None and not isinstance(receipt, SourceReceipt):
            raise ValueError("receipt must be a validated SourceReceipt.")
        if receipt is not None and checkpoint_name is None:
            raise ValueError("A source receipt and its source checkpoint must commit together.")
        if receipt is not None and (
            not isinstance(max_storage_bytes, int)
            or isinstance(max_storage_bytes, bool)
            or max_storage_bytes < 0
        ):
            raise ValueError("A receipt requires an explicit non-negative storage cap.")
        if receipt is None and max_storage_bytes is not None:
            raise ValueError("max_storage_bytes is only valid when committing a receipt.")
        if checkpoint_name is not None:
            _validate_identifier(checkpoint_name, "checkpoint_name")
            if checkpoint_value is None or expected_checkpoint_version is None:
                raise ValueError("Checkpoint updates require a value and expected version")
            if not isinstance(expected_checkpoint_version, int) or isinstance(expected_checkpoint_version, bool) or expected_checkpoint_version < 0:
                raise ValueError("expected_checkpoint_version must be a non-negative integer")
            checkpoint_json, _ = _canonical_json(
                checkpoint_value, maximum_bytes=_MAX_RESULT_BYTES, label="checkpoint"
            )
        elif checkpoint_value is not None or expected_checkpoint_version is not None:
            raise ValueError("A checkpoint name is required for checkpoint updates")
        now = _timestamp(self._clock())
        with self._transaction() as connection:
            job = self._require_live_lease(connection, job_id, lease_token)
            worker_id = job["lease_owner"]
            if receipt is not None:
                request = json.loads(job["request_json"])
                if (
                    (receipt.source_id, receipt.product_id, receipt.area_id)
                    != (job["source_id"], job["product_id"], job["area_id"])
                    or request.get("area_sha256") != receipt.area_sha256
                    or request.get("policy_id") != receipt.policy_id
                    or request.get("policy_revision") != receipt.policy_revision
                    or request.get("policy_sha256") != receipt.policy_sha256
                ):
                    raise QueueError("Receipt scope does not match the claimed job policy and area.")
                if job["requests_used"] < 1:
                    raise QueueError("A receipt cannot be committed without a charged retrieval request.")
                if receipt.payload_bytes > job["byte_limit"] or job["bytes_used"] < receipt.payload_bytes:
                    raise QueueError("The complete receipt payload must fit the claimed and charged byte budget.")
                inserted = insert_receipt(
                    connection,
                    receipt,
                    max_storage_bytes=max_storage_bytes or 0,
                    recorded_at=now,
                )
                self._audit(
                    connection,
                    "SOURCE_RECEIPT_COMMITTED" if inserted else "SOURCE_RECEIPT_REPLAYED",
                    worker_id,
                    "RECEIPT_INSERTED" if inserted else "IDEMPOTENT_RECEIPT",
                    job_id,
                    {"receipt_id": receipt.receipt_id, "envelope_sha256": receipt.envelope_sha256()},
                )
            if checkpoint_name is not None:
                current = connection.execute(
                    """SELECT version FROM source_checkpoints
                       WHERE source_id = ? AND product_id = ? AND area_id = ? AND name = ?""",
                    (job["source_id"], job["product_id"], job["area_id"], checkpoint_name),
                ).fetchone()
                current_version = current["version"] if current is not None else 0
                if current_version != expected_checkpoint_version:
                    raise CheckpointConflict("Source checkpoint changed; reread it before completing this job")
                new_version = current_version + 1
                connection.execute(
                    """INSERT INTO source_checkpoints(
                       source_id, product_id, area_id, name, version, value_json, updated_at, last_job_id
                       ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(source_id, product_id, area_id, name) DO UPDATE SET
                         version = excluded.version, value_json = excluded.value_json,
                         updated_at = excluded.updated_at, last_job_id = excluded.last_job_id""",
                    (
                        job["source_id"], job["product_id"], job["area_id"], checkpoint_name,
                        new_version, checkpoint_json, now, job_id,
                    ),
                )
                self._audit(
                    connection, "SOURCE_CHECKPOINT_ADVANCED", worker_id, "CHECKPOINT_COMMITTED", job_id,
                    {"checkpoint_name": checkpoint_name, "version": new_version},
                )
            connection.execute(
                """UPDATE ingestion_jobs SET status = 'SUCCEEDED', result_json = ?, last_error_code = NULL,
                   lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                   WHERE id = ?""",
                (result_json, now, job_id),
            )
            self._audit(connection, "JOB_COMPLETED", worker_id, "COMPLETED", job_id)
            row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            assert row is not None
            return _row_to_job(row)

    def checkpoint(
        self, *, source_id: str, product_id: str, area_id: str, name: str
    ) -> Checkpoint | None:
        source_id = _validate_identifier(source_id, "source_id")
        product_id = _validate_identifier(product_id, "product_id")
        area_id = _validate_identifier(area_id, "area_id")
        name = _validate_identifier(name, "checkpoint_name")
        with self._connection() as connection:
            row = connection.execute(
                """SELECT * FROM source_checkpoints
                   WHERE source_id = ? AND product_id = ? AND area_id = ? AND name = ?""",
                (source_id, product_id, area_id, name),
            ).fetchone()
        if row is None:
            return None
        return Checkpoint(
            source_id=row["source_id"], product_id=row["product_id"], area_id=row["area_id"],
            name=row["name"], version=row["version"], value=json.loads(row["value_json"]),
            updated_at=row["updated_at"], last_job_id=row["last_job_id"],
        )

    def cancel(
        self,
        job_id: str,
        *,
        operator_id: str,
        reason_code: str,
        lease_token: str | None = None,
    ) -> Job:
        operator_id = _validate_operator(operator_id)
        reason_code = _validate_reason(reason_code)
        now = _timestamp(self._clock())
        with self._transaction() as connection:
            row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            if row is None:
                raise KeyError("Job was not found")
            if row["status"] == "LEASED" and row["lease_token"] != lease_token:
                raise LeaseLost("Cancelling a leased job requires its current lease token")
            if row["status"] not in {"QUEUED", "LEASED"}:
                raise InvalidTransition(f"Cannot cancel a job in {row['status']} state")
            connection.execute(
                """UPDATE ingestion_jobs SET status = 'CANCELLED', last_error_code = ?,
                   lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                   WHERE id = ?""",
                (reason_code, now, job_id),
            )
            self._audit(connection, "JOB_CANCELLED", operator_id, reason_code, job_id)
            updated = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            assert updated is not None
            return _row_to_job(updated)

    def replay(
        self,
        job_id: str,
        *,
        operator_id: str,
        reason_code: str,
        replay_key: str,
    ) -> Job:
        operator_id = _validate_operator(operator_id)
        reason_code = _validate_reason(reason_code)
        if not isinstance(replay_key, str) or not _REPLAY_KEY.fullmatch(replay_key):
            raise ValueError("replay_key must be a unique, non-secret identifier")
        idempotency_key = f"replay:{job_id}:{replay_key}"
        if not _IDEMPOTENCY.fullmatch(idempotency_key):
            raise ValueError("Replay key creates an invalid idempotency key")
        with self._transaction() as connection:
            original = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
            if original is None:
                raise KeyError("Job was not found")
            if original["status"] != "DEAD_LETTER":
                raise InvalidTransition("Only a dead-letter job can be replayed")
            existing = connection.execute(
                "SELECT * FROM ingestion_jobs WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
            if existing is not None:
                self._audit(connection, "JOB_REPLAY_REUSED", operator_id, reason_code, existing["id"], {"original_job_id": job_id})
                return _row_to_job(existing)
            new_id = f"job_{uuid.uuid4().hex}"
            now = _timestamp(self._clock())
            connection.execute(
                """INSERT INTO ingestion_jobs(
                    id, idempotency_key, request_sha256, source_id, product_id, area_id, operation,
                    request_json, status, attempts, max_attempts, request_limit, byte_limit,
                    available_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'QUEUED', 0, ?, ?, ?, ?, ?, ?)""",
                (
                    new_id, idempotency_key, original["request_sha256"], original["source_id"],
                    original["product_id"], original["area_id"], original["operation"],
                    original["request_json"], original["max_attempts"], original["request_limit"],
                    original["byte_limit"], now, now, now,
                ),
            )
            self._audit(connection, "JOB_REPLAY_CREATED", operator_id, reason_code, new_id, {"original_job_id": job_id})
            row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (new_id,)).fetchone()
            assert row is not None
            return _row_to_job(row)

    def set_enabled(self, enabled: bool, *, operator_id: str, reason_code: str) -> None:
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be true or false")
        operator_id = _validate_operator(operator_id)
        reason_code = _validate_reason(reason_code)
        now = _timestamp(self._clock())
        with self._transaction() as connection:
            connection.execute(
                "UPDATE queue_control SET enabled = ?, updated_at = ? WHERE singleton = 1",
                (int(enabled), now),
            )
            if not enabled:
                active = connection.execute(
                    "SELECT id FROM ingestion_jobs WHERE status = 'LEASED'"
                ).fetchall()
                connection.execute(
                    """UPDATE ingestion_jobs SET status = 'CANCELLED', last_error_code = 'QUEUE_DISABLED',
                       lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL, updated_at = ?
                       WHERE status = 'LEASED'""",
                    (now,),
                )
                for row in active:
                    self._audit(
                        connection,
                        "JOB_CANCELLED_BY_EMERGENCY_DISABLE",
                        operator_id,
                        reason_code,
                        row["id"],
                    )
            self._audit(
                connection,
                "QUEUE_ENABLED" if enabled else "QUEUE_DISABLED",
                operator_id,
                reason_code,
            )

    def get_job(self, job_id: str) -> Job | None:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM ingestion_jobs WHERE id = ?", (job_id,)).fetchone()
        return _row_to_job(row) if row is not None else None

    def snapshot(self) -> dict[str, Any]:
        """Return non-sensitive operational counts; never includes request payloads or tokens."""
        now = _timestamp(self._clock())
        with self._connection() as connection:
            control = connection.execute("SELECT enabled, updated_at FROM queue_control WHERE singleton = 1").fetchone()
            counts = {
                row["status"]: row["total"]
                for row in connection.execute(
                    "SELECT status, COUNT(*) AS total FROM ingestion_jobs GROUP BY status"
                ).fetchall()
            }
            expired = connection.execute(
                "SELECT COUNT(*) AS total FROM ingestion_jobs WHERE status = 'LEASED' AND lease_expires_at <= ?",
                (now,),
            ).fetchone()["total"]
        if control is None:
            raise RuntimeError("Queue schema is not initialized")
        return {
            "enabled": bool(control["enabled"]),
            "control_updated_at": control["updated_at"],
            "jobs": {state.lower(): counts.get(state, 0) for state in ("QUEUED", "LEASED", "SUCCEEDED", "DEAD_LETTER", "CANCELLED")},
            "expired_leases": expired,
        }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect or safely pause the local ForestProof ingestion queue.")
    parser.add_argument("--database", required=True, help="Private, dedicated queue SQLite path.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Initialize a disabled, empty queue database.")
    commands.add_parser("status", help="Print non-sensitive queue health counts.")
    for name in ("enable", "disable"):
        command = commands.add_parser(name, help=f"Explicitly {name} worker job claims.")
        command.add_argument("--operator-id", required=True)
        command.add_argument("--reason-code", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    queue = JobQueue(args.database)
    queue.prepare()
    if args.command == "init":
        print(json.dumps({"initialized": True, "queue": queue.snapshot()}, sort_keys=True))
    elif args.command == "status":
        print(json.dumps(queue.snapshot(), sort_keys=True))
    else:
        queue.set_enabled(args.command == "enable", operator_id=args.operator_id, reason_code=args.reason_code)
        print(json.dumps(queue.snapshot(), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
