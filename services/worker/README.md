# Worker boundary and durable queue

`ingestion_queue.py` is the first operational-engine foundation for Operation Living Earth. It is standard-library-only Python and uses one explicit, file-backed SQLite database. Initialize it with:

```powershell
python -m services.worker.ingestion_queue --database C:\ForestProof\private\ingestion-queue.sqlite3 init
python -m services.worker.ingestion_queue --database C:\ForestProof\private\ingestion-queue.sqlite3 status
```

Choose a private path with owner-only filesystem access. The CLI reports counts and whether claims are enabled; it never prints requests, lease tokens, or provider data. The queue refuses the default/configured DEMO case database. Do not place secrets, raw evidence, personal field details, or sensitive exact locations in job metadata. The module does not encrypt the SQLite file; host ACLs and protected backups remain necessary.

Worker claims are **disabled by default**. `enable` and `disable` control job claims only; enabling the queue does not authorize a provider, approve an area, establish reuse rights, or activate a feed. No live adapter or scheduler is connected. Do not enable a worker process until a reviewed source/area policy, owner identity, isolated LIVE storage and operational budget exist.

The queue provides:

- Stable idempotency keys; a duplicate request is suppressed and a key reused for different work is rejected.
- Bounded request metadata, request count and transfer bytes. Workers must charge actual requests and byte chunks before proceeding; an overrun dead-letters the job and revokes its lease.
- Exclusive time-limited leases; an expired worker cannot commit. The queue can re-lease unfinished work after restart and dead-letters it when its attempt budget is exhausted.
- Bounded exponential retry (30 seconds, doubling to a one-hour ceiling), sanitized error codes and dead letters without provider response bodies.
- Explicit operator cancellation/replay and a kill switch. Emergency disablement prevents new claims, cancels current leases, and requires workers to re-check lease ownership before each request and before persisting evidence.
- Source/product/area-bound compare-and-swap checkpoints. Advancing a checkpoint and marking a job complete share one SQLite transaction, so a stale concurrent run cannot silently move the cursor backward.
- Append-only queue audit events for lifecycle and operator actions. Audit events contain identifiers and reason codes, not request contents or secrets.

This is a tested queue component, not a running ingestion engine. It has no source adapter, scheduler, source terms registry, scientific validator, connected LIVE source-receipt/object store, API integration, owner-authenticated control plane, LIVE case workflow, public projection, backup/restore integration or host deployment. Existing RADD fixture and historical OPERA receipt rehearsals are separate offline components and do not prove LIVE provenance. Those are separate milestones described in [Operation Living Earth](../../docs/OPERATION_LIVING_EARTH.md). The queue's local tests use isolated fixtures and do not query any provider.

Run its tests from the repository root:

```powershell
python -m pytest -q services/worker/test_queue.py
```
