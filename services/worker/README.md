# Worker boundary, queue, and source policy

`ingestion_queue.py` is the first operational-engine foundation for Operation Living Earth. It is standard-library-only Python and uses one explicit, file-backed SQLite database. Initialize it with:

```powershell
python -m services.worker.ingestion_queue --database C:\ForestProof\private\ingestion-queue.sqlite3 init
python -m services.worker.ingestion_queue --database C:\ForestProof\private\ingestion-queue.sqlite3 status
```

Choose a private path with owner-only filesystem access. The CLI reports counts and whether claims are enabled; it never prints requests, lease tokens, or provider data. The queue refuses the default/configured DEMO case database. Do not place secrets, raw evidence, personal field details, or sensitive exact locations in job metadata. The module does not encrypt the SQLite file; host ACLs and protected backups remain necessary.

Worker claims are **disabled by default**. `enable` and `disable` control job claims only; enabling the queue does not authorize a provider, approve an area, establish reuse rights, or activate a feed. No live adapter or scheduler is connected. Do not enable a worker process until a reviewed source/area policy, owner identity, isolated LIVE storage and operational budget exist.

## Source and area policy registry

`source_policy.py` stores append-only, versioned policy snapshots in a dedicated file-backed SQLite database. An APPROVED revision must bind the exact source, product, area identifier and reviewed area digest to separate human-reviewed evidence for terms, coverage, access, cost and quota. It also requires explicit attribution, retention and publication rights, retention duration, cost currency/ceiling, byte/request/storage budgets, a validity window and an approval actor/time. The actor fields are operator assertions until an authenticated owner control plane exists; this registry cannot prove who approved a policy. Credentials are not policy fields.

`authorize()` denies proposed, suspended, withdrawn, expired or superseded revisions and any source/product/area/digest mismatch. Recording a newer revision supersedes the old one immediately; a proposed replacement therefore closes the gate until that revision is approved. The registry makes no network requests and has no real provider policy loaded. It stores operator assertions and evidence references; it does not fetch or authenticate the referenced documents, make a legal determination, verify the area geometry, execute budgets, enforce later deletion/expiry, or sign the registry against a database administrator. Its digests detect inconsistent edits, not a malicious rewrite of both content and digest.

The raw queue is a general primitive and does not require a policy callback for every caller. The local fixture runner below supplies the policy check before claim and checks the exact current revision again before commit. A future LIVE worker must make this authorization path mandatory before every external request and before committing a result.

## Immutable source receipts and fixture-only runner

The source receipt ledger is stored in the same dedicated SQLite file as its queue. This lets JobQueue.complete insert a typed receipt, update its compare-and-swap source checkpoint, and mark the job successful in one transaction. If receipt validation, the storage cap or checkpoint comparison fails, the transaction leaves no receipt or checkpoint change. Receipt rows are append-only, content-addressed by a stable source identity, and checked against both the exact payload digest and canonical metadata when read. Identical replays are idempotent; a changed payload or envelope for the same source version is a conflict.

FixtureRunner accepts only caller-supplied FixtureArtifact objects under keys beginning with fixture-. It performs no HTTP, cloud, catalog or provider request. It checks the exact approved source/product/area/digest and policy fingerprint before claim and again before receipt commit, requires explicit permission to retain source bytes and receipt metadata, applies request/transfer caps, and commits a checkpoint only with a valid receipt. The policy storage limit currently caps retained payload bytes for that policy, not total SQLite file size, metadata overhead or backup size. The fixture validator only records fixture-supplied status; it is not a scientific validation method.

The receipt ledger stores bytes directly in SQLite. The database is not encrypted by the module; production use still requires authenticated ownership, protected host ACLs, encryption at rest/backups, expiry enforcement and independent recovery. No provider policy is loaded, no genuine data is stored, and this rehearsal does not make the product live.

The queue provides:

- Stable idempotency keys; a duplicate request is suppressed and a key reused for different work is rejected.
- Bounded request metadata, request count and transfer bytes. Workers must charge actual requests and byte chunks before proceeding; an overrun dead-letters the job and revokes its lease.
- Exclusive time-limited leases; an expired worker cannot commit. The queue can re-lease unfinished work after restart and dead-letters it when its attempt budget is exhausted.
- Bounded exponential retry (30 seconds, doubling to a one-hour ceiling), sanitized error codes and dead letters without provider response bodies.
- Explicit operator cancellation/replay and a kill switch. Emergency disablement prevents new claims, cancels current leases, and requires workers to re-check lease ownership before each request and before persisting evidence.
- Source/product/area-bound compare-and-swap checkpoints. Advancing a checkpoint and marking a job complete share one SQLite transaction, so a stale concurrent run cannot silently move the cursor backward.
- A source receipt and the checkpoint/job completion can be committed together. Receipt payload and canonical envelope digests are rechecked when loaded; raw bytes never appear in queue status output.
- Append-only queue audit events for lifecycle and operator actions. Audit events contain identifiers and reason codes, not request contents or secrets.

This is a tested fixture rehearsal, not a running ingestion engine. It has no source adapter, scheduler, provider-verified terms or loaded and approved LIVE source policy, scientific validator, API integration, owner-authenticated control plane, LIVE case workflow, public projection, production backup/restore or host deployment. Existing RADD fixture and historical OPERA receipt rehearsals remain separate offline components and do not prove LIVE provenance. Those are separate milestones described in [Operation Living Earth](../../docs/OPERATION_LIVING_EARTH.md). The tests use isolated local fixtures and do not query any provider.

Run its tests from the repository root:

```powershell
python -m pytest -q services/worker/test_queue.py services/worker/test_source_policy.py services/worker/test_receipt_pipeline.py
```
