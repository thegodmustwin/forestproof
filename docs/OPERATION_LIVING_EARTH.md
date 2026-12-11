# Operation Living Earth

**Purpose:** deliver the operational machinery for ForestProof while keeping every real-data activation behind its own evidence, rights, owner, and recovery gates.

This campaign follows the owner’s 11 December 2026 direction in the “Operation Living Earth” brief. It is a build program, not a claim of production readiness. The core strategy is to integrate legitimate upstream science, preserve enough provenance to reproduce decisions, and build ForestProof’s lasting value in the accountable workflow from observation to follow-up. The system must never turn a satellite signal into a legal conclusion or an environmental outcome claim by itself.

## Product north star

`permitted observation → source receipt → quality assessment → named human review → documented response → dated follow-up → later evidence → bounded assessment → recoverable dossier`

The long-term asset is the permissioned, source-grounded history connecting observations, human decisions, actions, and follow-up. Owning satellites or rebuilding every detection algorithm is not the objective. Keep operating cost and retained data bounded; use a relational store and a small worker until measured workload proves they are inadequate.

## Three operational capabilities

### 1. Environmental Memory

A cumulative, versioned history of permitted observations that survives rolling-report refreshes. It needs source/product/area and processing identity; exact version retrieval; duplicate-safe imports; receipt linkage; reviewed retention and publication grants; expiry and withdrawal; temporal/geographic search; budgets; and independent backup and restore. The existing Environmental Memory candidate is a gated Sentinel-2 surface-visibility archive, not a disturbance alert archive. No real archive policy or record is activated.

### 2. Owner-only operational pilot

A privately authenticated named owner works with genuine records in a dedicated LIVE database and protected evidence store, isolated from DEMO. The Studio should support an inbox, evidence inspector, case history, decision register, response, follow-up, subsequent evidence, and reproducible dossier. A genuine historical import may validate the workflow before recurring monitoring, but cannot be called a live-feed pilot. The saved `FP-RESEARCH-001` review is owner-authored; software must not invent or change its disposition.

### 3. Public live-monitoring service

A publication projector exposes only approved fields from approved records, with attribution, provenance, uncertainty, source status, dates, freshness, exact versions, expiry/withdrawal and cache controls. It follows—not precedes—a successful owner pilot, qualified repeated source use, private-data exclusion, independent recovery and an explicit publication decision. The current public Explore experience remains a research preview, not live disturbance monitoring.

## Current baseline and work completed

### Current implementation update — 11 December 2026

The operational work is a review stack separate from Explore PR #67: PR #68 supplies the disabled-by-default SQLite queue; PR #69 adds a versioned, fail-closed source-policy registry; PR #70 adds immutable receipts and a fixture-only policy-aware runner; PR #71 adds the single-owner API session foundation; PR #72 adds same-origin web sign-in and its server-side proxy; draft PR #73 adds an explicitly gated, isolated, empty LIVE SQLite case store; draft PR #74 adds a manual encrypted recovery bundle stacked on #73. PR #67 remains unchanged.

The combined queue/policy/receipt suite passed 43 cases locally on Python 3.13. Hosted checks passed for PR #68 (run 48726455956), PR #69 (run 48733433097), and PR #70 (run 48740159010). The owner-auth branch passed all 174 API tests locally on Python 3.13, including DEMO regression, password redaction, session/CSRF behavior, throttling, storage permissions, and fail-closed LIVE access. Python 3.12 compileall and `git diff --check` passed. The complete hosted Verify ForestProof workflow passed on implementation commit `a1c123c` (run [48753301800](https://github.com/thegodmustwin/forestproof/actions/runs/48753301800), all six jobs); the candidate is [draft PR #71](https://github.com/thegodmustwin/forestproof/pull/71). No operational branch is merged or deployed; no provider request, source approval, payment or activation occurred.

The auth candidate uses a scrypt password verifier, opaque HMAC-hashed sessions, a `Secure`/`HttpOnly`/`SameSite=Strict` cookie, exact HTTPS Origin plus CSRF for state changes, 12-hour absolute and 30-minute idle expiry, hashed client identifiers, append-only audit events, and a private POSIX SQLite directory/file. PR #72 adds the server-side same-origin session routes. All six hosted checks passed on PR #72 head `9ca135c` in [run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863), including browser smoke at desktop, mobile and narrow widths. The #73 store is initialized only when owner auth is configured and the separate `FORESTPROOF_LIVE_CASE_STORE_ENABLED` flag is explicitly true. It creates a distinct, version-marked SQLite schema, refuses to adopt an unmarked database or POSIX hard link, requires private service-owned POSIX paths, returns no synthetic LIVE sources/areas/legal records, and adds `Cache-Control: no-store` to LIVE API responses. LIVE case creation remains blocked until its own source-policy and receipt validator exists; it never accepts DEMO provenance. #73 includes a Linux-only credential provisioner but no credentials were generated or runtime flag enabled.

Draft #74 adds `tools/live_recovery/encrypted_bundle.py`: an interactive Linux-only AES-256-GCM/scrypt backup, verify and staged-restore command covering the complete LIVE case/follow-up schema, owner authentication, queue and source receipts, source-policy history, private evidence, provisioned API/web secret files, and a strict secret-free runtime snapshot. It enforces bounded sizes and exact expected schemas/credential names, writes restored files privately without overwriting, and revokes sessions captured in a restored auth database. It performs no transfer, scheduling, activation or service restart. On Python 3.12 Windows, compileall and `git diff --check` passed; 15 focused tests ran, seven passed and eight Linux-only cases skipped. Initial hosted run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) exposed an incomplete queue test fixture: six recovery tests failed before bundle creation, while the other six workflow jobs passed. The fixture now matches the application queue schema; corrected Linux CI is pending the next push. The bundle is a recovery mechanism candidate, not evidence of an independent off-host restore, and it has not been independently cryptographically audited.

The receipt pipeline is still fixture-only and makes no network requests. The policy registry has no real approvals; its evidence references and approval actor are not authenticated, geometry and scientific validity are not independently checked, and retention expiry/deletion and whole-database/backup sizing remain unenforced. Next: review the #73/#74 stack, implement a manual import that binds an authenticated owner, current exact-source/product/area approval, and immutable source receipt to a LIVE observation, and prove recovery on a separate controlled destination before genuine use. In parallel, qualify one real source/product/area and its rights, usable coverage, access cost and quota. The owner-only pilot and public live service remain NOT READY.

### Previous queue-only baseline (superseded)

- Draft [PR #67](https://github.com/thegodmustwin/forestproof/pull/67) is the separate Explore release candidate, based on PR #65 followed by PR #66. Its hosted workflows passed on `d9c132f`; the candidate is not merged or deployed. This campaign must not widen that PR.
- Pushed branch `codex/operation-living-earth-queue` is based on PR #67’s reviewed candidate commit `6887bfe` and is open as draft [PR #68](https://github.com/thegodmustwin/forestproof/pull/68), stacked on PR #67. PR #67 itself is unchanged.
- `services/worker/ingestion_queue.py` now supplies a file-backed SQLite job queue that is disabled by default. It includes stable idempotency, bounded requests and bytes, expiring leases, restart recovery, exponential retry, dead letters, explicit cancellation/replay, emergency disablement, append-only lifecycle audit events, and compare-and-swap source checkpoints committed atomically with job completion.
- The queue rejects secret-like request fields, returns only sanitized operational counts from its CLI, and rejects the configured/default DEMO database path. It has no provider adapter, timer, network access, connected LIVE receipt/object store, API route, or production activation. Existing RADD fixture and historical OPERA receipt rehearsals are isolated, offline test mechanisms—not queue integrations or evidence of LIVE provenance. Queue code alone does not qualify a source, authorize an area, secure host storage, or provide source provenance.
- Fourteen worker-queue tests pass locally on Python 3.13; the queue suite also passes in the pinned Python 3.12 job. The full shared workflow passed at commit `2f8300a` ([run](https://github.com/thegodmustwin/forestproof/actions/runs/48724937267)). This is component verification only.
- Current service facts remain as recorded in [CURRENT_STATUS.md](../execution/CURRENT_STATUS.md): DEMO and `owner_demo` are synthetic; no production human login or LIVE case store is configured; no recurring disturbance feed is active; no real public alert projection is enabled; independent recovery of a production service has not been demonstrated.

## Architecture and delivery sequence

The small-system target is a dedicated worker process plus a durable SQLite queue on the single application host, with an isolated LIVE database and private evidence storage. Every provider adapter is source-specific behind a common job contract. A source policy binds an exact provider, product, operating area, access pathway, terms evidence, retention, publication, quota, and budgets. The default is disabled. Scheduler and worker must check that policy before every discovery/retrieval cycle; network calls, byte counts, quality validation and receipt persistence must be explicit. Public UI reads only a reviewed projection and never reads private case storage.

1. **Release boundary:** keep PR #67 untouched; keep the new queue work in its own branch. Review the reported web dependency advisory against the built application before public release.
2. **Durable acquisition core:** review queue PR #68, source-policy PR #69 and receipt PR #70 in stack order. The queue, fail-closed policy check, immutable receipt ledger and fixture-only runner now exist. Keep provider access disabled while reviewing their limits. The queue-policy-receipt path has 43 local passing cases; hosted Python 3.12 and shared workflow checks passed on run 48740159010.
3. **Genuine identity and storage:** the API session foundation, CI-verified same-origin sign-in, empty isolated LIVE case store, and Linux credential provisioner now exist as a draft stack. Review the stack; do not represent the `owner_demo` gateway as production identity.
4. **Evidence and recovery:** a manual encrypted bundle candidate now covers the complete case, auth, queue/receipt, policy, evidence, secrets, and runtime snapshot. Review it, then connect policy-validated manual import and prove a restore on a separately controlled destination. The candidate alone is not a production backup service or independent recovery evidence.
5. **Qualification laboratory:** use one exact source/product/area at a time. Establish acceptance thresholds before examining results. Report native eligibility, repeated usable observations, latency, quality, total bytes/compute/storage, quota/cost, attribution, retention/publication rights and reproducibility. DIST-HLS is the first disturbance candidate; RADD and GLAD-L remain alternatives. Sentinel-2 SCL remains visibility context, never a disturbance detector.
6. **Owner pilot activation:** only after the source-area policy, cost/terms, owner identity, LIVE isolation and independent recovery are in place, import permitted real evidence; repeat the import; complete the owner’s real review, response and dated follow-up; restore the receipt and dossier.
7. **Public live projection and Mission Control:** after the owner pilot passes, expose approved observations and actual source freshness/failures. Derive operational status from the worker, store, policy, backups, review queue and projection; do not use readiness percentages or synthetic tests as a substitute.

Dependencies do not force source research to block identity, queue, recovery tooling, manual evidence workflow, or truthful operational surfaces. Conversely, completing those engineering parts does not bypass external rights, time, owner action, recovery or practitioner-validation gates.

## Activation stop conditions

Keep genuine acquisition disabled when the source or area is unapproved; the applicable service terms, quota or cost are unknown; credentials are missing/expired; source identity or quality cannot be validated; retention or publication is unclear; the owner or storage path is not protected; a transfer exceeds its budget; the service is stale/unavailable; or required evidence cannot be independently recovered. A failed or empty query is not proof of no environmental change. Do not log credentials, personal field data, precise sensitive locations or raw evidence in job metadata.

## Definition of done

- **Environmental Memory:** permitted genuine records are searchable, exact-versioned, duplicate-safe, correctly attributed and independently recoverable.
- **Owner pilot:** one qualified recurring disturbance source supplies genuine observations in isolated production storage; the authenticated owner records a real review, response and follow-up; receipt and dossier survive independent restore.
- **Public live service:** the pilot passes; recurrence and source-failure behavior are demonstrated; only approved, attributed records are discoverable; freshness, expiry, withdrawal, rollback and private-route protections work.

The release preview, synthetic case walkthrough, a working queue, a source API key, a catalog footprint, or one historic image alone satisfies none of these operational definitions.
