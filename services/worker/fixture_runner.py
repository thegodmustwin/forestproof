"""Local-fixture-only rehearsal of policy → queue → receipt → checkpoint.

The runner accepts only caller-supplied in-memory fixtures. It has no network
client, scheduler, source adapter, or route to real provider credentials.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from services.worker.ingestion_queue import BudgetExceeded, Job, JobQueue
from services.worker.source_policy import PolicyDenied, PolicyError, PolicySnapshot, SourcePolicyRegistry
from services.worker.source_receipts import (
    ReceiptError,
    ReceiptStorageLimitExceeded,
    SourceReceipt,
    SourceReceiptStore,
)


@dataclass(frozen=True)
class FixtureArtifact:
    source_record_id: str
    source_version: str
    observed_at: str
    acquired_at: str
    payload: bytes = field(repr=False)
    media_type: str = "application/json"
    quality_status: str = "PASS"
    quality_checks: tuple[str, ...] = ("FIXTURE_SHAPE_VALID",)
    validator_id: str = "fixture-validator"
    validator_version: str = "v1"
    source_id: str = "fixture-source"
    product_id: str = "fixture-product-v1"
    area_id: str = "fixture-area-v1"
    area_sha256: str = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    normalized_observation: Mapping[str, Any] | None = None


class FixtureRunner:
    """Run one locally supplied fixture through an approved policy and queue."""

    _REQUEST_FIELDS = frozenset({
        "policy_id", "policy_revision", "policy_sha256", "area_sha256", "fixture_key",
        "checkpoint_name", "checkpoint_value", "expected_checkpoint_version",
    })
    def __init__(
        self,
        queue: JobQueue,
        policy_registry: SourcePolicyRegistry,
        receipt_store: SourceReceiptStore,
        fixtures: Mapping[str, FixtureArtifact],
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.queue = queue
        self.policy_registry = policy_registry
        self.receipt_store = receipt_store
        self.fixtures = dict(fixtures)
        self.clock = clock
        if policy_registry.database.resolve(strict=False) == queue.database.resolve(strict=False):
            raise ValueError("Policy registry must remain separate from queue and receipt storage.")
        if receipt_store.database.resolve(strict=False) != queue.database.resolve(strict=False):
            raise ValueError("Receipt ledger must share the queue database for atomic completion.")
        for key, artifact in self.fixtures.items():
            if not isinstance(key, str) or not key.startswith("fixture-"):
                raise ValueError("Fixture keys must be explicitly marked fixture-.")
            if not isinstance(artifact, FixtureArtifact):
                raise ValueError("FixtureRunner accepts only FixtureArtifact values.")

    def enqueue(
        self,
        *,
        idempotency_key: str,
        policy_id: str,
        policy_revision: int,
        source_id: str,
        product_id: str,
        area_id: str,
        area_sha256: str,
        fixture_key: str,
        checkpoint_name: str,
        checkpoint_value: Mapping[str, object],
        expected_checkpoint_version: int,
        request_limit: int = 1,
        byte_limit: int = 1024 * 1024,
    ) -> Job:
        """Check exact policy scope before placing a fixture job on the queue."""
        snapshot = self._authorize_scope(
            policy_id=policy_id,
            policy_revision=policy_revision,
            source_id=source_id,
            product_id=product_id,
            area_id=area_id,
            area_sha256=area_sha256,
        )
        self._require_retention(snapshot)
        if fixture_key not in self.fixtures:
            raise ValueError("Fixture key is not present in the local fixture set.")
        if request_limit < 1 or request_limit > snapshot.policy.max_requests_per_cycle:
            raise PolicyDenied("The job request limit exceeds the reviewed policy budget.")
        if byte_limit < 1 or byte_limit > snapshot.policy.max_transfer_bytes_per_cycle:
            raise PolicyDenied("The job transfer limit exceeds the reviewed policy budget.")
        if type(expected_checkpoint_version) is not int or expected_checkpoint_version < 0:
            raise ValueError("expected_checkpoint_version must be a non-negative integer.")
        request = {
            "policy_id": policy_id,
            "policy_revision": policy_revision,
            "policy_sha256": snapshot.sha256,
            "area_sha256": area_sha256,
            "fixture_key": fixture_key,
            "checkpoint_name": checkpoint_name,
            "checkpoint_value": dict(checkpoint_value),
            "expected_checkpoint_version": expected_checkpoint_version,
        }
        return self.queue.enqueue(
            idempotency_key=idempotency_key,
            source_id=source_id,
            product_id=product_id,
            area_id=area_id,
            operation="retrieve",
            request=request,
            request_limit=request_limit,
            byte_limit=byte_limit,
        )

    def _authorize_scope(
        self,
        *,
        policy_id: str,
        policy_revision: int,
        source_id: str,
        product_id: str,
        area_id: str,
        area_sha256: str,
    ) -> PolicySnapshot:
        return self.policy_registry.authorize(
            policy_id=policy_id,
            revision=policy_revision,
            source_id=source_id,
            product_id=product_id,
            area_id=area_id,
            area_sha256=area_sha256,
            now=self.clock(),
        )

    @staticmethod
    def _require_retention(snapshot: PolicySnapshot) -> None:
        if snapshot.policy.retain_source_bytes != "ALLOW":
            raise PolicyDenied("This fixture rehearsal requires explicit permission to retain source bytes.")
        if snapshot.policy.retain_receipt_metadata != "ALLOW":
            raise PolicyDenied("This fixture rehearsal requires explicit permission to retain receipt metadata.")

    def _authorize_job(self, job: Job) -> PolicySnapshot:
        if job.operation != "retrieve" or set(job.request) != self._REQUEST_FIELDS:
            raise PolicyDenied("Only a correctly scoped fixture retrieval job may be claimed.")
        if (
            not isinstance(job.request.get("fixture_key"), str)
            or not job.request["fixture_key"].startswith("fixture-")
            or not isinstance(job.request.get("checkpoint_name"), str)
            or not isinstance(job.request.get("checkpoint_value"), Mapping)
            or type(job.request.get("expected_checkpoint_version")) is not int
            or job.request["expected_checkpoint_version"] < 0
        ):
            raise PolicyDenied("The queued fixture or checkpoint metadata is invalid.")
        revision = job.request["policy_revision"]
        if type(revision) is not int:
            raise PolicyDenied("The queued policy revision is invalid.")
        snapshot = self._authorize_scope(
            policy_id=job.request["policy_id"],
            policy_revision=revision,
            source_id=job.source_id,
            product_id=job.product_id,
            area_id=job.area_id,
            area_sha256=job.request["area_sha256"],
        )
        if job.request["policy_sha256"] != snapshot.sha256:
            raise PolicyDenied("The queued policy digest does not match the current approved revision.")
        self._require_retention(snapshot)
        if (
            job.request_limit > snapshot.policy.max_requests_per_cycle
            or job.byte_limit > snapshot.policy.max_transfer_bytes_per_cycle
        ):
            raise PolicyDenied("The queued budgets exceed the current reviewed policy.")
        return snapshot

    def run_one(self, worker_id: str = "fixture-worker") -> Job | None:
        """Claim and process at most one fixture job; never performs network I/O."""
        job = self.queue.claim_next(worker_id, pre_claim=self._authorize_job)
        if job is None:
            return None
        token = job.lease_token
        if token is None:
            raise RuntimeError("Claimed fixture job is missing its private lease token.")

        try:
            policy = self._authorize_job(job)
        except PolicyError:
            return self.queue.fail(job.id, token, error_code="POLICY_REVOKED", retryable=False)

        artifact = self.fixtures.get(job.request["fixture_key"])
        if artifact is None:
            return self.queue.fail(job.id, token, error_code="FIXTURE_NOT_FOUND", retryable=False)
        if (
            (artifact.source_id, artifact.product_id, artifact.area_id, artifact.area_sha256)
            != (job.source_id, job.product_id, job.area_id, job.request["area_sha256"])
        ):
            return self.queue.fail(job.id, token, error_code="FIXTURE_SCOPE_MISMATCH", retryable=False)

        try:
            receipt = SourceReceipt.create(
                source_id=artifact.source_id,
                product_id=artifact.product_id,
                area_id=artifact.area_id,
                area_sha256=artifact.area_sha256,
                source_record_id=artifact.source_record_id,
                source_version=artifact.source_version,
                observed_at=artifact.observed_at,
                acquired_at=artifact.acquired_at,
                policy_id=policy.policy.policy_id,
                policy_revision=policy.policy.revision,
                policy_sha256=policy.sha256,
                validator_id=artifact.validator_id,
                validator_version=artifact.validator_version,
                quality_status=artifact.quality_status,
                quality_checks=artifact.quality_checks,
                media_type=artifact.media_type,
                payload=artifact.payload,
                normalized_observation=artifact.normalized_observation,
            )
        except ReceiptError:
            return self.queue.fail(job.id, token, error_code="RECEIPT_INVALID", retryable=False)

        try:
            self.queue.charge_usage(
                job.id,
                token,
                requests=1,
                transferred_bytes=receipt.payload_bytes,
            )
        except BudgetExceeded:
            return self.queue.get_job(job.id)

        try:
            current_policy = self._authorize_job(job)
            self._require_retention(current_policy)
            return self.queue.complete(
                job.id,
                token,
                result={
                    "execution_mode": "FIXTURE",
                    "receipt_id": receipt.receipt_id,
                    "receipt_sha256": receipt.envelope_sha256(),
                    "quality_status": receipt.quality_status,
                    "normalized_sha256": receipt.normalized_observation_sha256,
                },
                receipt=receipt,
                max_storage_bytes=current_policy.policy.max_storage_bytes,
                checkpoint_name=job.request["checkpoint_name"],
                checkpoint_value=job.request["checkpoint_value"],
                expected_checkpoint_version=job.request["expected_checkpoint_version"],
            )
        except PolicyError:
            return self.queue.fail(job.id, token, error_code="POLICY_REVOKED", retryable=False)
        except ReceiptStorageLimitExceeded:
            return self.queue.fail(job.id, token, error_code="STORAGE_BUDGET", retryable=False)
        except ReceiptError:
            return self.queue.fail(job.id, token, error_code="RECEIPT_INVALID", retryable=False)
