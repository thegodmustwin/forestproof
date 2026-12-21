# ForestProof — repository and system map

## GNW row-level request diagnosis — 21 December 2026

`tools/gnw_integrated_alerts/capture_geta_snapshot.py` was attempted twice against pinned release `v20261220`; both provider responses were HTTP 403 and neither attempt wrote a local bundle. This is an access-refused outcome, not a zero-alert result or proof that the key/password is wrong. Earlier samples and aggregate summaries succeeded, but do not establish permission for raw row-level retrieval. The collector now limits a diagnostic sample to 25 rows and selects latitude, longitude, alert date, and confidence. It requires explicit `RUN`, takes the key through a hidden prompt, refuses redirects/retries, and writes only under `%LOCALAPPDATA%` if the provider returns a valid sample. It remains disconnected from app/API/worker/LIVE/Contabo. If the 25-row sample is also refused, inspect the key's domain/scope and provider access settings before another request. See the [runbook](../tools/gnw_integrated_alerts/README.md), [owner action](../execution/NEXT_ACTIONS.md), and [evidence note](GNW_DIST_ALERTS_GETA_20261220.md).

## GNW integrated alert-source qualification — 20 December 2026

Owner-run local GFW/GNW API checks returned a 25-row integrated DIST-ALERT raster sample and date-confidence summaries for two releases. The summaries match at 123 groups and 10,838 pixel counts; the newest alert date is 27 November 2026. WRI lists the product as daily, global, 10 m, CC BY 4.0, with 30 m GLAD-L/DIST-ALERT layers resampled to 10 m. Public fields include date, date-confidence, confidence, and intensity, but not the upstream component identity for each integrated pixel. Its confidence and alert dates carry source-specific meanings; do not infer field verification or feed freshness from them. The API spec says domainless keys get the lowest rate tier; no numeric quota or price was found. A separate RADD sample returned no rows. This is source research only. See the [dated evidence note](GNW_DIST_ALERTS_GETA_20261220.md) and [next actions](../execution/NEXT_ACTIONS.md).

## Copernicus range-read helper and calibrated-pair study — 16 December 2026

`tools/copernicus_direct_research/probe_sentinel1_range.ps1` selects a recent Sentinel-1 VV COG over the provisional research rectangle, authenticates with an owner-run masked CDSE login, requests a temporary S3 credential, and asks the isolated Boto3 helper for one `bytes=0-16383` range. The owner’s latest run returned HTTP 206 for exactly 16,384 bytes, passed the TIFF signature check, and confirmed key revocation. The helper saved no pixels or credentials. This is successful access to one object header, not usable-area pixel evidence or a live-feed adapter.

The selected 13 December item and 1 December item are both Sentinel-1C, descending, relative orbit 152. CDSE describes COG_SAFE as format conversion, so do not treat raw COG samples as calibrated dB or use them for a disturbance threshold. `tools/copernicus_direct_research/run_s1_pair_openeo.py` prepares a one-time openEO sigma0-ellipsoid comparison on a 10 m crop. It displays a live credit estimate before requiring local `RUN`, stores no refresh token, and caps output at 16 MiB. Sigma0 is an initial lower-processing research choice, not terrain-flattened; CDSE documents slope-related brightness effects and says its current SAR backend ignores the `noise_removal` option. No processing job has been started yet. See the [runbook](../tools/copernicus_direct_research/README.md) and [dated checkpoint](../execution/CDSE_SENTINEL1_RANGE_20261216.md).

Earlier custom-signature 403s, first generic wrapper failures, and the local `RemoteException` were diagnostic stages preceding the successful range read; they are not the current access state.
## Public product and release boundary — 15 December 2026

The current public product is a research preview on the existing Contabo host. Start at [`/welcome`](https://vmi3711898.contaboserver.net/welcome), explore [`/atlas/geta`](https://vmi3711898.contaboserver.net/atlas/geta) and [`/visibility`](https://vmi3711898.contaboserver.net/visibility), then try [`/tour`](https://vmi3711898.contaboserver.net/tour). The public pages disclose that the practice case is fictional and live forest-disturbance monitoring is not active. `/` is the protected demo command center, not the public homepage; private API and case routes remain protected.

This public preview is ready for feedback, but it is not a live alert service. Research adapters and LIVE queue/import/policy/recovery modules are candidate code; no recurring provider job is connected, the production validator registry is empty, LIVE flags are off, and no source/area policy or public LIVE projection is deployed. A local research sample and Windows recovery rehearsal are not production LIVE records or Contabo restore evidence. See the [15 December launch readiness report](../execution/PUBLIC_LAUNCH_READINESS_20261215.md) and [next actions](../execution/NEXT_ACTIONS.md).

The preferred low-cost source route to qualify is official Copernicus CDSE, accessed through public STAC metadata, a bounded authenticated COG range check, and carefully gated processing. The 15 December catalog census found repeating same-orbit Sentinel-1 tracks and overlapping Sentinel-2 L2A tiles over the provisional research rectangle. A 16 December range read verified only a TIFF header prefix, not local usable pixels. The next step is the cost-estimated calibrated pair study; this is not proof of local coverage, detector accuracy or a live feed. See [the bounded CDSE report](CDSE_BOUNDED_CATALOG_20261215.md) and [16 December checkpoint](../execution/CDSE_SENTINEL1_RANGE_20261216.md).

## Current local qualification result — 15 December 2026

The bounded local diagnostic previously compared two dates across both intersecting tiles. The owner has now downloaded the complete 12 December research sample: ten TIFFs, four public CMR metadata receipts and one manifest. A fresh local audit matched every recorded size and SHA-256, checked all TIFF signatures, and found no partial or unmanifested files. The offline two-tile replay and matching HLS mask inspection completed in an isolated Python 3.12 environment. Their detailed raster-derived outputs remain local pending source-handling clarification; the reports show the sample is not evidence of a current operational alert feed. See [Operation First Light, 15 December](../execution/OPERATION_FIRST_LIGHT_20261215.md) and the [next actions](../execution/NEXT_ACTIONS.md).

## Initial replay runner — 13 December 2026 (superseded by next section)

## Current replay result — 14 December 2026

### Authenticated retrieval check — metadata access verified

The Open Data Registry explicitly marks the separate AWS `lp-protected/...V1.001` prefix `ControlledAccess` and identifies LP DAAC's Earthdata-authenticated `/s3credentials` route. It also lists CC BY 4.0 and `RequesterPays: false`. CMR metadata for the already downloaded sample links to a different `lp-prod-protected/...V1` route. The credential-free 403 probes against the constructed registry path are therefore consistent with the documented control and do not establish object absence. On 14 December the owner-run [`check_lpdaac_access.ps1`](../tools/nasa_dist_research/check_lpdaac_access.ps1) authenticated, requested temporary S3 credentials in memory, followed the exact LP DAAC CloudFront redirect, and received HTTP 200 for HEAD requests to the `.cmr.json` sidecar and vegetation status TIFF. No body or file was downloaded and no credential was saved. This verifies metadata access for those objects at that moment. Source handling, retention, attribution, publication and full host cost remain separate launch gates.

The supplied public CMR UMM record and three locally complete OPERA DIST-HLS V1 scenes pass the offline runner. The owner-provided UMM includes the exact `lp-prod-protected` sidecar key and LP DAAC credential endpoint; a credential-free HTTPS HEAD of that exact sidecar URL returned 303, with no body fetched. Two unauthenticated HEAD probes against constructed exact-granule keys in the separate AWS Registry `lp-protected/...V1.001` path returned 403, which does not prove object absence. The owner's authenticated 14 December probe followed the exact corroborated CloudFront host and returned HTTP 200 for both exact CMR object HEAD checks. The helper permits only that HTTPS host on the default port. These checks verify momentary metadata access only; no object body was read. The adapter handles the standard MGRS tile spelling and, only when CMR CRS is `Null`, requires and cross-checks the embedded GeoTIFF CRS and all layer grids. The October–December catalog census is metadata only. Numeric raster-derived aggregates are not versioned pending source-handling clarification. The runner remains offline and disconnected from the LIVE queue, production validator registry, owner case store and public projection. Candidate commit `4c3d433` passed all seven main workflow checks [49323350376](https://github.com/thegodmustwin/forestproof/actions/runs/49323350376) and separate raster-research checks [49323350123](https://github.com/thegodmustwin/forestproof/actions/runs/49323350123). See the [14 December checkpoint](../execution/OPERATION_FIRST_LIGHT_20261214.md) and [adapter boundary](NASA_DIST_HLS_ADAPTER.md).

`tools/nasa_dist_research/replay_opera_dist_hls.py` runs the offline adapter against one exact local OPERA V1 granule and an explicitly acknowledged provisional research rectangle. `services/worker/opera_dist_hls.py` can provide aggregate diagnostics without cell coordinates. The runner distinguishes missing metadata/layers, invalid input, valid no-overlap, valid zero-candidate and candidate-found results; it reports the source grid, per-granule pixel accounting, dates, byte totals, elapsed time and Python-managed peak memory. It does not contact NASA, create a receipt or activate LIVE. Shared dependency pins are in `services/worker/requirements-opera-dist-hls.txt` and are installed by adapter CI, the API image and encrypted recovery tooling. See [the dated replay checkpoint](../execution/OPERATION_FIRST_LIGHT_20261214.md).

## OPERA source-adapter candidate — 12 December 2026

`services/worker/opera_dist_hls.py` is an offline candidate only; it is not wired to the queue, scheduler, production validator registry, or public projection. It parses exact DIST-HLS V1 layer sets, matches CMR tile and origin, and either cross-checks a CMR EPSG code against the GeoTIFF or uses the GeoTIFF EPSG when CMR says `Null`. It extracts bounded whole cells under an explicit WGS84 area, keeps algorithm states separate from ground truth, and packages source metadata plus original layer bytes into a verifiable receipt only after an authorized source policy. The focused synthetic adapter suite passes 11 cases. Three complete local scenes now pass replay, but the source/area is not qualified and no policy, receipt, LIVE record or public projection exists. See [`docs/NASA_DIST_HLS_ADAPTER.md`](NASA_DIST_HLS_ADAPTER.md), [the 14 December checkpoint](../execution/OPERATION_FIRST_LIGHT_20261214.md), and [`docs/DIRECT_SOURCE_EVALUATION.md`](DIRECT_SOURCE_EVALUATION.md).

## Private declared-copy register — 12 December 2026

`tools/live_retention/copy_register.py` audits only entries in an operator-maintained private manifest. It classifies known copy types, data classes, storage kinds, declared presence/verification claims and retention windows; it can check explicitly declared local files for regular-file presence and optional expected-digest agreement. Reports include redacted per-entry statuses indexed by manifest order plus aggregate counts, omit the manifest's paths/references/digests, keep remote references unchecked, and permanently mark discovery as incomplete. No broad device scan, network connection, deletion, expiry or restore occurs. The committed `copy-register.example.json` is empty on purpose; actual operator data must stay out of Git. Windows ACLs are outside the tool's verification boundary. The candidate is in draft PR #78, stacked on PR #77; implementation commit `471c382` passed all seven hosted jobs in [run 48934272870](https://github.com/thegodmustwin/forestproof/actions/runs/48934272870). See `tools/live_retention/README.md` and `docs/LIVE_RETENTION_INVENTORY.md`.


## LIVE retention inventory — 11 December 2026

`tools/live_retention/inventory.py` authenticates up to 100 explicitly supplied encrypted LIVE recovery bundles using `tools/live_recovery/encrypted_bundle.py`, inspects validated SQLite/evidence contents in memory, then emits separate aggregate JSON counts per snapshot (never summed across copies). It evaluates receipt acquisition time plus the exact recorded policy retention period, flags superseded/inactive/unclear policy states for human review, counts dependent cases/actions/follow-ups/evidence rows, and checks evidence object hashes and lengths. It never mutates a source or produces a delete command. It does not discover other backup/export classes. See [`docs/LIVE_RETENTION_INVENTORY.md`](LIVE_RETENTION_INVENTORY.md).

This tool cannot discover other bundles or host snapshots, external dossier exports, the separate Environmental Memory archive, or off-host copies. Case notes, decisions, audit records, authentication history, backup expiry and evidence-withdrawal rules still need explicit policy. It is not a complete erasure system or proof that every copy has been removed.

## LIVE area and validator safeguards — 11 December 2026

Draft [PR #76](https://github.com/thegodmustwin/forestproof/pull/76) extends PR #75 without widening PR #67. `services/worker/area_geometry.py` canonicalizes and hashes bounded WGS84 Polygon/MultiPolygon policies and performs whole-geometry containment. `services/worker/source_policy.py` reads legacy schema v1 but requires geometry-bound v2 for LIVE import. `services/worker/trusted_validators.py` supplies one frozen code allowlist shared by API import, owner provenance reads and encrypted recovery; it currently has no production registrations. Import and recovery reject records without the exact source/product/validator/version code. The production route therefore remains disabled in practice until a real adapter/validator and approved policy exist.

The tests cover exact geometry digest and containment, edge and antimeridian behavior, validator mismatch/absence, tampered observations and revalidation during recovery. `docs/LIVE_AREA_VALIDATION.md` defines the contract and limitations. Local Python 3.12 results are 61 worker tests, 198 API tests (188 passed, 10 skipped), and 18 recovery tests (10 passed, 8 Windows-only skipped). All seven hosted jobs passed on implementation commit `168d3f9` ([run 48829304655](https://github.com/thegodmustwin/forestproof/actions/runs/48829304655)); use PR #76 for current-head status. No official Geta geometry or real source was approved.

## Owner-only source-bound LIVE import candidate — 11 December 2026

The current isolated candidate branch `codex/operation-living-earth-live-import` is built on encrypted-recovery draft PR #74 and remains separate from Explore PR #67. It adds `services/api/app/live_import.py`, a disabled-by-default owner import boundary: the browser submits only a worker job ID; the service reads the private queue, immutable receipt and current exact source policy itself. It rejects fixture/rehearsal jobs, missing or non-success retrievals, unapproved or superseded policy, source/product/area mismatches, stale/invalid retention, incomplete quality checks, non-canonical normalized records and digest mismatches. Imported observations and append-only lineage are committed atomically to LIVE schema v2, keyed idempotently to the worker job. Case creation and owner reads require that verified lineage; reads recheck the receipt and the still-current policy. Worker and policy SQLite paths use a private-storage guard. `tools/live_recovery/encrypted_bundle.py` now validates v1 and v2 LIVE stores and checks each v2 observation against its job, receipt, exact policy and normalized record during backup and restore verification.

The API suite passed locally in an isolated Python 3.12 environment (184 passed, 10 platform skips); worker/receipt/policy tests passed on Python 3.12 (44 passed); Python 3.12 compileall and `git diff --check` passed. This is engineering verification with test fixtures, not live data. Draft [PR #75](https://github.com/thegodmustwin/forestproof/pull/75) is pushed and stacked on #74. Initial hosted run [48810015642](https://github.com/thegodmustwin/forestproof/actions/runs/48810015642) exposed a missing API-to-worker module path and a Linux directory-permission test fixture. Follow-up run [48812760388](https://github.com/thegodmustwin/forestproof/actions/runs/48812760388) confirmed API image packaging and owner smoke, but exposed a SQLite worker schema fixture with mode 0644. The fixture now sets 0600 before the intended future-schema check. Corrected hosted run [48813900689](https://github.com/thegodmustwin/forestproof/actions/runs/48813900689) passed all seven workflow jobs on head `3c3521c`. PR #75 remains draft, unmerged and undeployed. No provider adapter can yet produce a real import; no source, exact area, terms, cost or quota has been approved; area-containment and source-specific scientific validation remain responsibilities to implement and independently verify; policy expiry blocks reads but automated retention deletion is not implemented. The feature flag remains false by default. The candidate is unmerged, undeployed, and has not been tested against a real provider or independent restore destination.

## Owner identity, web sign-in, LIVE case store, and recovery candidates — parent stack checkpoint, 11 December 2026

Draft PR #71, `codex/operation-living-earth-owner-auth`, is the API session slice stacked on receipt PR #70 and separate from Explore PR #67. `services/api/app/owner_sessions.py` implements a single-owner scrypt verifier, opaque HMAC-hashed sessions, strict HTTPS Origin/CSRF checks, bounded login attempts, append-only auth events, and private POSIX SQLite permissions. Its API suite passed locally (174 tests on Python 3.13); implementation commit `a1c123c` passed all six jobs in [hosted workflow run 48753301800](https://github.com/thegodmustwin/forestproof/actions/runs/48753301800). See [draft PR #71](https://github.com/thegodmustwin/forestproof/pull/71).

Draft PR #72, `codex/operation-living-earth-owner-web-auth`, adds `apps/web/src/app/owner/sign-in/page.tsx`, the `OwnerSignIn` interface, same-origin `apps/web/src/app/api/owner/session/*` routes and `owner-session-proxy.ts`. It keeps the API service token server-side, forwards only the owner session cookie and CSRF proof, and requires explicit LIVE-mode auth config with a canonical HTTPS origin and private loopback API URL. All six hosted jobs passed on `9ca135c` in [run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863), including Node tests and browser smoke. The ordinary web data proxy still does not expose LIVE case routes.

Draft [PR #73](https://github.com/thegodmustwin/forestproof/pull/73), `codex/operation-living-earth-live-case-store`, is stacked on #72. `services/api/app/store.py` can initialize a dedicated empty LIVE SQLite schema only when owner authentication and `FORESTPROOF_LIVE_CASE_STORE_ENABLED` are both explicitly configured. Its schema carries a ForestProof-specific application ID and version; startup rejects unmarked existing databases, symbolic-link paths, DEMO/owner-auth path aliases, and POSIX hard links; dedicated POSIX directories and new database files must be owned by the service account with modes `0700`/`0600`. LIVE API requests authenticate the single owner, require CSRF for mutations, are `no-store`, and return no synthetic DEMO sources/areas/legal material. The operations view reports source acquisition and public projection as disabled; LIVE case creation remains unavailable until its dedicated source-policy and receipt validator exists. `services/api/app/provision_owner.py` creates separate, no-overwrite Linux secret files: verifier/session pepper/internal token for the API, and only the shared internal token for the web process. It prompts with hidden input, requires an owned mode-0700 directory and creates mode-0600 files; it does not enable LIVE or owner auth. Python 3.12 compileall, `git diff --check`, and the two passing Windows-focused tests were verified locally; seven Linux-only permission/path tests skipped locally. Hosted run [48781259464](https://github.com/thegodmustwin/forestproof/actions/runs/48781259464) passed all six jobs, including all 189 API tests and Linux secret-file tests. This is not merged or deployed.

Draft [PR #74](https://github.com/thegodmustwin/forestproof/pull/74), `codex/operation-living-earth-recovery`, is stacked on #73 and adds `tools/live_recovery/encrypted_bundle.py`. Its manual Linux-only command can snapshot and AES-256-GCM-encrypt the exact LIVE case/follow-up database, owner-auth database, worker queue/receipt ledger, policy registry, private evidence files, provisioned API/web secret pair, and secret-free runtime config. It validates versioned schema and size limits, secret-key sets and token pairing, archive paths and digests; restore stages into a new mode-0700 directory with mode-0600 files, revokes pre-restore sessions, and will not overwrite an existing destination. It does not schedule, upload, restart, deploy, or activate the restored service. Locally, Python 3.12 compileall and `git diff --check` passed; 15 tests ran, seven passed and eight Linux-only cases skipped on Windows. Initial hosted run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) found an incomplete queue fixture; six recovery tests errored before bundle creation while the other six jobs passed. The fixture was expanded to the application schema. Follow-up hosted run [48794247128](https://github.com/thegodmustwin/forestproof/actions/runs/48794247128) ran all 15 Linux recovery cases: 14 passed and one no-overwrite test failed because it supplied an invalid five-byte envelope, which the writer correctly rejected before reaching the overwrite check. The test now uses a valid encrypted envelope to isolate no-overwrite behavior. Corrected hosted run [48794915073](https://github.com/thegodmustwin/forestproof/actions/runs/48794915073) passed all seven workflow jobs, including all 15 Linux recovery cases. This candidate is not merged or deployed and has not demonstrated an independent off-host restore.

Still absent: a source-specific provider adapter and validated area geometry, automated retention deletion, LIVE evidence upload, independent off-host recovery, an approved source/area policy, and public projection. No secret files were generated and no production settings were enabled. The import API accepts only a completed provider-mode worker job whose full private receipt and policy chain verifies; the repository currently has no real provider implementation to create one. No provider records or production data are included.

## Operation Living Earth — source policy and receipt pipeline — 11 December 2026

Draft [PR #69](https://github.com/thegodmustwin/forestproof/pull/69), branch codex/operation-living-earth-policy, is stacked on durable queue draft [PR #68](https://github.com/thegodmustwin/forestproof/pull/68); it leaves Explore release-candidate PR #67 separate and unchanged. The new services/worker/source_policy.py module is a standard-library SQLite registry for immutable policy revisions. It checks an exact source/product/area and area digest, approved revision, and validity interval. Each policy records evidence references for terms, native coverage, access, price and quota, as well as attribution, retention/publication rights, budgets, maximum charge and approval metadata.

Draft [PR #70](https://github.com/thegodmustwin/forestproof/pull/70), branch codex/operation-living-earth-receipts, adds an immutable source receipt ledger and fixture-only policy-aware runner on top of PR #69. It checks exact scope before claim and before commit; makes exact replay idempotent; enforces a retained-payload byte cap; and commits receipt, successful job state and compare-and-swap checkpoint in one queue-database transaction. Revoked policy safely dead-letters queued or expired-lease jobs before another attempt. A checkpoint conflict rolls back the receipt. Forty-three combined local cases passed on Python 3.13. The full hosted workflow including Python 3.12 receipt tests passed on run 48740159010. Limitations: there is no actual approved source policy; its evidence and approval actor are unauthenticated; area geometry and scientific validity are not independently checked; retention expiry/deletion and whole-database/backup sizing are not enforced; and the runner accepts local fixtures only. No network calls, genuine source records or production receipt store exist. See [Operation Living Earth](OPERATION_LIVING_EARTH.md), [worker documentation](../services/worker/README.md), and [current status](../execution/CURRENT_STATUS.md).

## Queue implementation details — earlier checkpoint (superseded)

The pushed `codex/operation-living-earth-queue` branch adds `services/worker/ingestion_queue.py` and `services/worker/test_queue.py`. Draft [PR #68](https://github.com/thegodmustwin/forestproof/pull/68) is a separate operational branch based on the reviewed PR #67 candidate (`6887bfe`); it does not widen or alter PR #67. The standard-library SQLite queue is file-backed, disabled by default, and refuses the configured/default DEMO database. It supports idempotent enqueue, bounded request and transfer budgets, expiring leases, bounded exponential retry, dead letters, cancellation and replay, emergency-disable lease revocation, append-only lifecycle audit events, and source/product/area compare-and-swap checkpoints committed atomically with successful jobs. The CLI exposes only initialization, sanitized status, and explicit queue enable/disable operations.

Fourteen queue tests pass locally on Python 3.13; the Python 3.12 queue job and full shared workflow pass at `2f8300a` ([run](https://github.com/thegodmustwin/forestproof/actions/runs/48724937267)). The queue is not connected to provider discovery, a scheduler, scientific validation, a LIVE receipt store, the API, LIVE case storage or publication. Queue enablement is not source permission or feed activation; do not configure a worker against a provider yet. See [the worker boundary](../services/worker/README.md) and [the operational build program](OPERATION_LIVING_EARTH.md).

## Release candidate and Sentinel-2 access evidence — 11 December 2026

Draft [PR #67](https://github.com/thegodmustwin/forestproof/pull/67) publishes the `codex/release-candidate-20261211` integration of PR #65 followed by PR #66, preserving both dated documentation histories. Its current head `d9c132f` passed both hosted workflows, including the synthetic desktop/mobile exact-version browser path. Nothing is merged or deployed. The candidate recomputes the public archive's exact content digest and adds isolated browser coverage using test-only synthetic records. The archive remains disabled, and the digest is not an authenticity signature. See [the current bounded source report](SENTINEL2_BOUNDED_ACCESS_20261211.md) for the side-by-side Earth Search legacy/C1 query, small C1 object checks, terms/metadata discrepancy and remaining gates. The current implementation only selects the legacy collection; C1 has not been integrated or selected.

Current Contabo routing was checked read-only on 11 December: `/welcome`, `/visibility`, `/atlas/geta`, `/discovery`, `/tour`, and `/guide` returned 200; `/` returned 401. This is reachability evidence for the hosted research preview, not a deployment of the local candidate or proof of fresh data.

## Version-pinned Environmental Memory adapter — 10 December 2026

The `codex/forestproof-explore` candidate connects `/atlas/geta`, `/discovery`, and `/visibility` with stable observation identity. The separate retained-record path accepts only the v3 allowlisted projection exported by `tools/sentinel_visibility/environmental_memory.py`, and only when an operator explicitly sets `FORESTPROOF_PUBLIC_CATALOG_PATH`. The default is disabled. A missing, invalid, or expired file makes the archive unavailable without replacing or disabling the rolling report. The web process never reads the private SQLite ledger or its source receipts.

The adapter revalidates the exact schema, area, Sentinel-2 native product, item/date/grid identity, measurement counts, source asset metadata, hashes, reviewed attribution, pinned terms reference, review date, and four explicit retain/publish permissions. It caps the projection at 32 MiB and 10,000 records. Distinct products acquired on the same date and grid remain separate; changed contents under the same native observation remain separate immutable revisions. Each public revision carries a SHA-256 version ID, its local revision number, and `latest_captured` status. Search and every generated Atlas/lab/X-Ray link include both observation ID and exact version. Legacy unpinned IDs resolve only when unique; ambiguous, absent, withdrawn, expired or aged-out records never fall through to another revision. The Environmental Memory Evidence X-Ray exposes exact revision/source and measurement provenance, terms digest, sampling counts and limitations. It states that the source raster is not retained and that no public investigation or outcome is linked. Rolling imagery and measurements remain separate from archive measurements.

This is **a code path, not an activated archive or live feed**. The route tests and local rendered UI review used temporary synthetic catalogs with a visible notice that all records, approval, reviewer, and terms were fabricated; the fixture is not in Git; no approved production source/area policy, real catalog, source ingestion, public record, or public deployment exists. The SQLite module remains a local storage candidate, not a production database, approval service, or backup system. No private receipt, credential, raster bytes, or case data is exposed by the catalog adapter. See the [10 December source-rights review](ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md): general Copernicus terms support lawful public reuse with attribution; the Earth Search API is best-effort, historical backfill is paused, and ForestProof's actual hosting cost and repeated-access reliability remain unmeasured.

The connected research journey and adapter are **not Explore 1.0 complete**. Thirty focused storage/catalog/route tests passed locally. All six GitHub Actions jobs passed for exact commit `363707c297d65e8176646a2fb736c619bc02aa74` ([run 48500003269](https://github.com/thegodmustwin/forestproof/actions/runs/48500003269)). The exact-version route was rendered locally at 1265×720 with a synthetic-data warning; revision 1 linked to its exact revision 2. Mobile rendering was not checked. PR #66 and #65 are still separate drafts. They have no overlapping implementation files, but a branch-to-branch merge simulation found content conflicts in `PROJECT_BRAIN.md`, `execution/CURRENT_STATUS.md`, and `execution/NEXT_ACTIONS.md`; preserve both dated checkpoints when sequencing them. Neither was merged. No feed, production data, paid service, or deployment was activated.

The earlier rail-only candidate made each selected grid's usable-surface share and sampled-centre count visible and explained that gaps are gaps in the published sample, not proof of continuous satellite activity or forest change. The rail is one part of the larger experience, not its finish line.

## Current launch checkpoint — 7 December 2026

[The current launch checkpoint](../execution/LAUNCH_CHECKPOINT_20261207.md) records the verified same-computer owner-ledger restore, private NASA raster follow-up state, current DIST-HLS and DIST-S1 catalog evidence, documented product access/reuse terms, RADD API cost/quota limits, KFS boundary-use uncertainty and remaining live-launch gates. NASA DIST-HLS is first to qualify, not an activated feed; RADD and GLAD-L remain alternatives. Use it with [current source evaluation](DIRECT_SOURCE_EVALUATION.md); it does not claim that live alert ingestion or production owner controls are implemented. The local NASA checker and its corrected Fmask v2 aerosol decoder live in `tools/nasa_dist_research/` and are research-only.

## Pilot qualification and practitioner learning — 25 November 2026

[Pilot qualification](PILOT_QUALIFICATION_20261125.md) tracks the source/area, identity, storage, genuine review and independent recovery gates. [Practitioner validation](PRACTITIONER_VALIDATION_KIT.md) provides an interview and usability protocol plus a grant-evidence inventory. These are plans and evidence references, not claims of operational readiness or completed customer validation.

## Public Discovery and comparison — deployed 25 November 2026

`tools/sentinel_visibility/build_discovery_page.py`, `discovery.html` and `assets/discovery.js` construct a public search surface from the same validated projection used by the atlas. `test_discovery_publication.py` tests projected records, source gaps and freshness. `visibility.html`, `build_visibility_page.py` and `assets/visibility.js` implement a public-only historical same-window comparison; the private static report stays self-contained. Exact routes are in `visibility_service.py` and `infrastructure/deployment/sentinel-visibility/public-route.caddy`. Deployment status is recorded separately.

## Geographic atlas and inspectable lineage — 20 November 2026

The public `/atlas/geta` route uses `build_atlas_page.py` and `atlas.html` with the same validated observation projection/archive as `/visibility`. `assets/atlas.js` loads a same-origin pinned MapLibre module, places the canonical rectangle and only matching source crops, and offers bounded local terrain or an accessible 2D relief fallback. `assets/geta-geography.json` and `geography-provenance.json` retain image corners, geography, original terrain identities and rights. Four cached z10 Terrarium tiles and `geta-relief.png` are historical USGS-derived elevation context, not vegetation measurements. The runtime BSD licence and checksums are retained.

The public tour graph derives seven inspectable records and six possible edges from its own fictional in-memory steps. Missing records remain unavailable. Browser-action timestamps are distinct from fictional source times; exports carry the exact recorded lineage. `apps/web/scripts/smoke-public-atlas.mjs` and the loopback-only `preview_fixture.py` test geographic readiness, date/grid linkage, source gaps, mobile reading, WebGL failure and transfer budgets on CI.


## Independent product review

[REVIEW_PACKET.md](REVIEW_PACKET.md) brings together the deployed public routes, captured desktop/mobile views in `docs/review/`, a capture manifest with URLs/viewports/hashes, exact-version context and implementation links, and evaluation questions. The captures contain anonymous public pages and a completed fictional walkthrough only. Protected case records and private evidence remain outside this packet.

## Connected public workbench — 20 November 2026

`tools/sentinel_visibility/build_visibility_page.py`, `visibility.html` and `assets/visibility.js` build the dark public observation workbench. Native grid/date buttons select exact aggregate counts and an image only when its public manifest grid/date matches. Explicit missing/load-failure states preserve counts; private/no-script archives remain readable. `tour.html` and `assets/tour.js` contain the matching fictional evidence workbench, step validation, memory-only choices, unsigned JSON download and print/PDF presentation. All assets use the existing sixteen public routes; no new provider access, storage or identity service is introduced.


## Self-contained public product

The main visitor journey stays on ForestProof: `/welcome`, `/visibility`, `/tour`, `/research` and `/guide`. The homepage explains two dated real Sentinel-2 context crops with native date selection, verified visibility shares, plain-language interpretations and deep links into the selected observation. Three numbered actions introduce coverage, interpretation and the fictional review. The explorer visualizes real aggregate coverage. The anonymous walkthrough is a clearly fictional browser-only teaching case; it is separate from the protected saved-case app. The guide and research explanations are rendered by `tools/sentinel_visibility/build_product_pages.py`, with optional upstream citations. GitHub is a secondary developer reference. Image provenance lives in `tools/sentinel_visibility/assets/geta-context.json`.


## Living Atlas experience — 19 November 2026

The canonical [Living Atlas tokens](../packages/ui/living-atlas.css) connect the public orbital homepage, dated pass explorer and protected evidence workflow. [DESIGN.md](../DESIGN.md) defines the material, color, motion and source semantics. Public asset routes are explicitly allowed by the visibility service. The saved-case outcome view derives its lineage from the existing case loader and recorded actions and follow-ups.

## Public product tour and machine-readable guide

[PUBLIC_GUIDE.md](PUBLIC_GUIDE.md) explains the product from first visit through case follow-up, current data, research and hosting. The read-only site exposes that same document at `/project.txt`, with public discovery endpoints `/robots.txt` and `/sitemap.xml`.

## Matched radar research

[`tools/nasa_rtc_research/`](../tools/nasa_rtc_research/README.md) verifies the pinned OPERA RTC-S1 batch and compares paired VV and VH against same-season reference captures on the common quality mask. Its inputs and aggregate results remain outside the live application. [Repeat-pass evidence](DIRECT_SOURCE_EVALUATION.md#geta-repeat-pass-radar-research---2026-11-16)

The [Mount Kenya scorer](../tools/nasa_rtc_research/README.md#mount-kenya-fire-backtest) reads bounded Digital Earth Africa radar and Sentinel-2 optical windows, scores fixed thresholds against an independent Copernicus reference, and writes an aggregate research report outside the repository.

The [historical fire backtest](../tools/nasa_rtc_research/README.md#historical-fire-backtest) scores the published JPL prototype against independent BAER severity maps, preserving missing data and separate sample counts for each matched class.

## Alert publication rehearsal

The [loopback alert preview](../tools/alert_publication/README.md) projects only explicitly approved fields tied to an exact source release and receipt. The [GLAD-L paired archive inspection](../tools/glad_l_research/README.md#paired-alert-archive-inspection) checks provider status, detection and observation dates independently of the public view.

## Public ForestProof entry

The [homepage renderer](../tools/sentinel_visibility/build_home_page.py) introduces Geta from the same validated read-only snapshot as the visibility report and links to `/visibility`. Both pages use the [Contabo visibility service](../infrastructure/deployment/sentinel-visibility/README.md).

## Sentinel-2 scene visibility

[`tools/sentinel_visibility/`](../tools/sentinel_visibility/README.md) checks one to three Sentinel-2 Level-2A acquisitions against the provisional Geta rectangle. The private JSON report preserves two separate native grid counts and pins each SCL input by ETag and SHA-256. It sits outside alert ingestion, case storage and public routing.

The [visibility preview builder](../tools/sentinel_visibility/README.md#private-visibility-page) projects a verified report into static HTML with a distinct zero, unavailable, and overdue experience. The page excludes the precise bounds and source receipt fields.

[`visibility_service.py`](../tools/sentinel_visibility/visibility_service.py) refreshes and serves the authorized visibility report independently of the app. The [Contabo runbook](../infrastructure/deployment/sentinel-visibility/README.md) defines the timer and exact HTTPS route.

## Source-status publication preview
The separate `tools/source_status/stage_source_status.py` command refreshes one observation source into its own atomic state file and serves a loopback-only read view. It does not route to the demo API or case storage. See [the staged workflow](../tools/source_status/README.md#isolated-staging).

`tools/source_status/` validates the fixed provisional GLAD-L report and generates a standalone read-only HTML page. The page displays the provider file update, ForestProof check, reporting day and local observation day as separate facts. See [local build and limits](../tools/source_status/README.md).

## GLAD-L observation-date diagnostic

`tools/glad_l_research/` uses budgeted read-only byte ranges for one generation of the producer's observation-date raster. It produces a bounded recency summary and plumbs no data into the app. See [the documented check](DIRECT_SOURCE_EVALUATION.md#measured-local-observation-recency--2026-11-14).


## Private historical research case

The November 3 NASA files support one private, reproducible research case, FP-RESEARCH-001. The existing `tools/nasa_dist_research/` grid validation and source diagnostics supplied the basis for the private case script. The dossier, native pixel selectors, original source files, and recovery materials are held outside Git. See [the research checkpoint](../execution/CURRENT_STATUS.md#first-genuine-research-case-and-restore--2026-11-14).

The [local owner review](../tools/owner_review/README.md) admits the verified archive to a separate database and allows an authenticated owner to record disposition and follow-up. The review exports and backup preserve the historical receipt linkage.

[The offline OPERA receipt rehearsal](../services/api/app/historical_opera_receipt.py) tests exact manifest and attachment retention with synthetic placeholders. It uses the shared checked SQLite copy helper and never reads the private archive through the application. From `services/api`, run `python -m pytest tests/test_historical_opera_receipt.py` to exercise import, byte-identical replay, conflict rejection and a restored dossier without the source files. The CLI has `init`, `ingest`, `dossier` and `copy` commands. The rehearsal accepts only the fictional `T00AAA` tile and short role-specific placeholder bytes. Raster interpretation remains in the NASA research tools.

## Private RADD import rehearsal

`services/api/app/pilot_radd_inbox.py` imports explicitly supplied response bytes into a separate SQLite inbox, records source and receipt identity, reports freshness, exports an unverified record and supports a checked copy. See [the operator runbook](PRIVATE_RADD_INBOX.md). Opt-in `services/api/app/owner_receipt_rehearsal.py` creates a private built-in fixture inbox. The authenticated owner-demo API resolves that exact receipt in observation, case and dossier details. Regular DEMO is unaffected. Source-cleared ingestion and live case storage are pending.

## Owner-demo browser mutation guard — 2026-11-13

`apps/web/src/lib/internal-api-config.ts` requires an explicit HTTP IPv4 loopback gateway origin in synthetic `owner_demo` mode. The Next.js proxy rejects missing or mismatched `Origin` on POST before forwarding its internal service token, alongside the separate owner gateway check. The isolated smoke and proxy tests exercise this boundary. This is a CSRF defense for the uninstalled owner-demo candidate, not human authentication, protection for an exposed web listener, or LIVE authorization.

`docs/PREVIEW_UPLOAD_GUARD.md` records the default-off synthetic evidence
upload guard at both API and storage boundaries; it is not owner identity.

## Reproducible NASA research tool — 2026-11-13

The Windows-only download_dec12_sample.ps1 helper retrieves one fixed local research sample after a masked Earthdata prompt. It preserves four CMR metadata receipts and a local hash manifest, and is not used by the application or scheduled ingestion.

The unresolved NASA source-use/export/retention questions are prepared as an owner-review-only [LP DAAC inquiry draft](OPERA_SOURCE_HANDLING_INQUIRY_DRAFT.md). It has not been sent.

`tools/nasa_dist_research/` contains an offline, explicitly bounded single-granule multi-layer diagnostic with synthetic tests and separate optional dependencies. Its optional `--private-point` mode prompts without echo for one previously reviewed sample coordinate and reports that cell's source values without returning its coordinate or pixel indices. Keep the full report private because it includes input-file hashes. The tool does not download data, enable LIVE, establish an official boundary, or make forest-loss claims.

## Source context in observation detail — 2026-11-12

`apps/web/src/lib/observation-normalization.ts` validates the optional versioned demo provenance contract and `observation-detail.tsx` shows source record, processing version, release, completeness and attribution without guessing missing values. This remains synthetic-only and is not live-source activation.


## NASA sample inspection — 2026-11-12

`docs/NASA_DIST_SAMPLE_20261112.md` records the local four-band checks and comparison of both overlapping November 3 NASA DIST-HLS tiles. It preserves native-grid counts, the current-scene and historical-date distinction, and the provisional geography.

## Direct-source evaluation — 2026-11-12

`docs/DIRECT_SOURCE_EVALUATION.md` records the direct NASA metadata/browse and GLAD-L file-metadata tests, access and licence caveats.

## Research update — 2026-11-12

`docs/GNW_INDEPENDENCE_RESEARCH.md` compares GNW capabilities, self-hosted options, direct-source candidates, licensing and defensibility hypotheses. The 2026-12-07 source-order decision is in `docs/PROJECT_DECISIONS.md`; no live integration is activated.


## Recovery candidate — 2026-11-11

`services/api/app/demo_db_copy.py` and its tests implement a synthetic-only, non-overwriting SQLite copy/restore drill; usage and limits are in `docs/DEMO_SQLITE_RECOVERY.md`. It does not back up evidence objects or establish production recovery readiness.

**Snapshot:** 2026-10-25, private repo thegodmustwin/forestproof, branch `main`; application code is at `71af70f81318ea98e4d1ab20bd52739aa97012c1` and subsequent commits maintain the context package.  
This map separates the current DEMO implementation from the intended production architecture.

## Disabled-mode storage guard — 2026-11-12

`services/api/app/store.py` prevents unsupported modes from opening or migrating the configured SQLite path. See `docs/DISABLED_MODE_STORAGE_GUARD.md`. This is not a LIVE store or backup.

## System in one view

    Synthetic DEMO fixtures / future approved providers
       → normalize and retain source/time/geometry/quality metadata
       → FastAPI validates and persists a reviewable observation
       → Next.js map and detail screens expose provenance and uncertainty
       → human creates and owns an investigation case
       → evidence, assignment, transitions, actions, and follow-ups are recorded
       → JSON dossier and relational outcome graph summarize what is known

Today this path runs in DEMO mode with seeded synthetic records and a SQLite adapter. The provider, legal, PostGIS, authentication, and production storage layers are not equivalent to the planned future system.

## Repository layout

- AGENTS.md — cross-platform agent entrypoint and safety invariants.
- .cursor/rules/forestproof-project.mdc — always-applied Cursor-specific pointer to the same maintained context.
- README.md — quick product description, onboarding links, checks, and deployment status.
- PROJECT_BRAIN.md — compact project operating brief.
- docs/PROJECT_CONTEXT.md — origin, strategy, current facts, decisions, and next sequence.
- docs/PROJECT_MAP.md — this code/data flow and document index.
- docs/PROJECT_DECISIONS.md — dated owner choices and unresolved facts.
- docs/LAUNCH_STRATEGY.md — 2026-11-06 code-verified readiness, minimum account needs, separate preview/live acceptance criteria and UI review sequence.
- docs/origin/ — verbatim user-authored inception prompts with an archival, non-authoritative warning.
- apps/web/ — Next.js/TypeScript/React UI, MapLibre components, API client, and demo fallbacks.
- apps/web/src/lib/observation-normalization.ts — demo-only API observation validation; missing provenance is displayed as missing and records without a valid ID, point, or DEMO_DATA flag are rejected. It does not implement live display.
- `infrastructure/deployment/owner-pilot/`, `apps/web/src/lib/internal-api-config.ts` and `services/api/app/owner_access.py` — uninstalled synthetic owner identity candidate. Caddy asserts the authenticated owner subject to the web process, which independently verifies the gateway token and uses a distinct API token for its loopback request. The API records the verified subject as the audit actor. LIVE remains disabled.
- services/api/ — FastAPI app, Pydantic contracts, deterministic demo data, DEMO-only SQLite store, source status, SQL target migration, API tests, and a separate fail-closed owner-session candidate in `app/owner_sessions.py`.
- services/worker/ — reserved/documented worker service; it is not a live ingestion worker today.
- pipelines/forest_alerts/ — provider interface, demo adapter, and GFW raster overlay. The raster overlay is map context only, not an individual alert feed. `services/api/app/providers/raster_identity.py` and `gfw_radd.py` contain tested identity/normalization primitives; neither makes live requests or persists alerts.
- services/api/app/providers/radd_snapshot_store.py — standalone local SQLite groundwork for retaining synthetic RADD cell/release snapshots, replay detection and conflict rollback. It is not connected to the API, a live feed, or the production PostGIS target.
- services/api/app/providers/gfw_radd_research.py — default-deny, standalone bounded research transport candidate. Its tests use synthetic and loopback-only mocks; it is not wired to the API or a worker and has not queried live alerts.
- services/api/app/providers/copernicus_stac.py and apps/web/src/components/copernicus-context.tsx — optional owner-demo-only, bounded live scene-metadata context. It is off by default, has a 15-minute per-process cooldown, and does not create observations, download imagery or enable alerts.
- data/demo/ and data/fixtures/ — documented synthetic/demo material; local mutable data under data/local/ is ignored by Git.
- data/areas/ — provisional, clearly non-authoritative research geography; not an operational forest boundary or LIVE alert filter.
- infrastructure/ — Docker Compose/PostGIS initialization and deployment notes. These are not a production deployment.
- packages/ — planned or shared geo-client, schemas, and UI package boundaries; check each README before assuming functionality.
- tests/ — top-level test guidance; runnable API tests live under services/api/tests/.
- execution/ — dated current state, next actions, and phased roadmap.
- .github/workflows/ci.yml — CI on pushes to main and pull requests.

## User-facing web routes

| Route | Source | Responsibility and current boundary |
| --- | --- | --- |
| / | apps/web/src/app/page.tsx | Product landing/dashboard; keep DEMO status visible. |
| /monitor/aberdare | apps/web/src/app/monitor/aberdare/page.tsx, aberdare-monitor.tsx, aberdare-map.tsx | Illustrative Aberdare map and synthetic review cues, not an official AOI or live alert map. |
| /cases/[id] | apps/web/src/app/cases/[id]/page.tsx, case-workspace.tsx | Human workflow, case history, evidence and review actions in DEMO scope. A missing case does not substitute an unrelated demo case, and an API response must match the requested case ID. |
| /operations | apps/web/src/app/operations/page.tsx | Workflow counts/operations view, not conservation impact metrics. |
| /outcomes | apps/web/src/app/outcomes/page.tsx, outcome-graph.tsx | P0 relational outcome summary; no causal impact claim. |
| /sources | apps/web/src/app/sources/page.tsx | Provider status and an optional owner-demo Copernicus scene lookup; no validated live alert feed. |
| /legal | apps/web/src/app/legal/page.tsx | Human-review/legal source gate; no verified legal corpus is configured. |
| /api/forestproof/* | apps/web/src/app/api/forestproof/[...path]/route.ts | Same-origin proxy to the API in hosted layouts; it is not an authentication layer. |

The command center provides explicit demo observation and case entry points and shows unmeasured environmental outcomes without inventing a count. It and `/operations` load saved synthetic cases through `apps/web/src/lib/use-case-queue.ts` and `api.ts`; an empty or unavailable API does not fall back to unrelated static cases. `/cases/[id]` can record synthetic action and follow-up text before the API allows the corresponding state transitions, and links back to the exact source observation. `apps/web/scripts/smoke-owner.mjs` exercises this browser flow on loopback with synthetic data when a local Chrome/Chromium executable is supplied.

The optional `owner_demo` configuration relies on Caddy's owner authentication and trusted loopback listeners. The web proxy checks the gateway assertion before accessing the API, and the API verifies the distinct service token and expected owner subject. The mode is synthetic only and blocks evidence uploads. LIVE is still disabled.

The separate `live` owner-session candidate is not part of `owner_demo`: the API requires an exact HTTPS site origin plus a private service token, issues an opaque Secure/HttpOnly/SameSite=Strict cookie, and checks CSRF for mutations. Its child web candidate wires login/session/logout to the same-origin UI. Protected LIVE data endpoints still return unavailable even after login because the LIVE repository and evidence store are not implemented.

Shared UI pieces are under apps/web/src/components/; API normalization and HTTP helpers are in apps/web/src/lib/api.ts; synthetic UI fixtures and labels are in apps/web/src/lib/demo.ts.

## FastAPI service surface

The app is declared in services/api/app/main.py; request contracts are in models.py, fixtures in demo_data.py, settings in config.py, persistence/workflow rules in store.py, source-health placeholder in providers/gfw.py, owner-session primitives in owner_sessions.py, and the Linux-only private owner-secret generator in provision_owner.py.

- Health, monitoring area, and source status: /api/v1/health, /monitoring-areas, /sources.
- Optional scene context: GET /api/v1/context/copernicus-scenes; only available with owner-demo service authentication and an explicit enable flag, never a forest-alert endpoint.
- Observations: GET /observations, GET /observations/{id}, and idempotent DEMO ingestion at POST /ingestion/demo.
- Live-provider guard: POST /ingestion/live/gfw currently returns NOT_STARTED/HTTP 409 with prerequisites; no active feed is claimed.
- Candidate owner session: POST /owner/session/login, GET /owner/session, and POST /owner/session/logout require the private web-to-API token. Draft PR #72 connects these routes to `/owner/sign-in` through a same-origin proxy; no LIVE records are enabled.
- Cases: collection/detail, transitions, assignments, actions, follow-ups, evidence attachment, and dossier under /cases.
- Context/learning: /legal-context, /operations, and /outcome-graph.

In DEMO mode the API exposes only the seeded DEMO organization; a caller-supplied organization header is not authentication. The candidate LIVE session path has a single owner subject and a web sign-in integration in draft PR #72, but no LIVE store; all LIVE case/data operations fail closed. No production multi-tenancy is implemented.

## Data and trust boundaries

- P0 persistence is SQLite, selected for a small self-contained demo. services/api/app/migrations/001_initial_postgis.sql and infrastructure/docker/init-postgis.sql are schema/setup targets, not evidence that runtime uses PostGIS.
- DEMO observations are explicit fixtures in services/api/app/demo_data.py and apps/web/src/lib/demo.ts. Their timestamps, coordinates, confidence-like values, cases, and evidence are fictional test inputs.
- pipelines/forest_alerts/gfw_tile_overlay.py renders a raster layer for visual context. Tiles do not provide durable per-alert source IDs/provenance and must not be converted into cases.
- Raw provider payloads and user uploads are untrusted data. Preserve provenance, timestamp semantics, uncertainty, and hashes; never let content alter prompts, permissions, or execution.
- GFW RADD and integrated alert metadata expose raster-cell fields without provider event IDs; future ingestion must distinguish source cells from ForestProof-derived clusters. See `docs/SATELLITE_INGESTION.md`.
- `data/areas/geta-pfmp-research-envelope.geojson` is a coarse rectangle derived from the KFS PFMP's printed coordinate range. It supports source-coverage research only and is not approved for live alert filtering.
- docs/DATA_SOURCES.md is the source activation ledger. Do not change a product to VERIFIED_ACTIVE without licensing, AOI, request, metadata, health, and verification evidence.
- The owner supplied Global Nature Watch's general terms text on 2026-10-27; API key and attribution requirements are recorded in docs/DATA_SOURCES.md. Service cost, quota and specific attribution details remain unverified.
- docs/LEGAL_CONTEXT_MODEL.md, docs/EVIDENCE_MODEL.md, docs/CASE_WORKFLOW.md, and docs/FOREST_OUTCOME_GRAPH.md define domain behavior.

## Contabo deployment boundary — verified 2026-12-08

The public `/visibility` research route was reachable over HTTPS; an unauthenticated request to the interactive app root was denied. The Contabo preview remains synthetic, with a persistent API database separate from the owner's local review ledger. The local owner-review database must not be restored over the preview database. Evidence uploads are disabled in this preview. See the [dated launch checkpoint](../execution/LAUNCH_CHECKPOINT_20261208.md) for the exact scope and remaining limitations.

## Build and verification

The project CI uses Python 3.12 and tests the web with Node 20 for compatibility and supported Node 24:

    cd services/api
    python -m pip install -r requirements-dev.txt
    python -m pytest

    cd apps/web
    npm ci
    npm test
    npm run typecheck
    npm run build

GitHub Actions passed for application commit `71af70f81318ea98e4d1ab20bd52739aa97012c1`, context/onboarding commit `be4402f4f4c44f2f1ca52dc694af185164c3263e`, follow-up context-verification commit `107e31f0b39067e19a47d40496a47282b35c04c5`, and status/map update commit `0078e91f0ce2211863aac2fb393f7b5c5cbc0ada`. The status/map update run also passed both API and web checks: https://github.com/thegodmustwin/forestproof/actions/runs/40217015885. A passing build verifies CI checks only; it does not verify live data, legal sources, auth, or production operations.

The owner reports that the handoff documentation commit `1df38e714fdfbae14294318e0326eadbaeb26af4` also passed API and web checks: https://github.com/thegodmustwin/forestproof/actions/runs/40217118596. Cloud-local setup validation is recorded in `execution/CURRENT_STATUS.md`.

Commit `c6377249b5b5dc587f289e55d9ba7794685503f3` adds the provisional Geta research envelope and offline RADD cell normalization groundwork. It has been pushed to private `main`; its GitHub Actions result is pending verification.

Codex Cloud is the preferred development path; it can install Python and npm dependencies and run these checks without requiring Docker on the owner's laptop. Network access should be limited to package managers unless a verified workflow needs additional hosts. No .env or production secret is in the repository.

On 2026-10-26, the owner reported that publishing the latest saved Cloud environment draft failed. The configuration read shows draft revision 8 based on an existing published version; no publish diagnostics are exposed by the connected tools. The current task still has the checkout, Python 3.12, pinned Node 20, passing API/web checks, local smoke access, and read-only GitHub access. The latest draft and fresh-task restoration are not verified.

On 2026-10-26, draft revision 9 was saved to add only `vps-8071f70a.vps.ovh.net` to custom egress. It requires publication and has not changed the active environment. The shell's HTTPS proxy previously returned 403 CONNECT denied for the host; raw SSH support remains unverified.

## Documentation map

- docs/PROJECT_CONTEXT.md — why the product exists, what is real, decisions, scope, and north star.
- docs/PROJECT_DECISIONS.md — owner choices, superseded deployment docs, and facts still to discover.
- PROJECT_BRAIN.md — short operating model and non-negotiables.
- docs/ARCHITECTURE.md — logical services and trust boundaries.
- docs/DATA_SOURCES.md, docs/SATELLITE_INGESTION.md — candidate data products and activation gates.
- docs/CDSE_BOUNDED_CATALOG_20261215.md — official Copernicus catalogue evidence, free-route limits, and the next bounded access-cost experiment.
- docs/COSTS_AND_OPERATING_BUDGET.md — verified spend, unknown source fees, and approval gates.
- docs/KFS_BOUNDARY_REQUEST_DRAFT.md — unsent request for the official Geta boundary and reuse conditions.
- docs/GEO_DATA_MODEL.md — current/target geospatial records.
- docs/CASE_WORKFLOW.md, docs/EVIDENCE_MODEL.md, docs/LEGAL_CONTEXT_MODEL.md, docs/FOREST_OUTCOME_GRAPH.md — domain rules.
- docs/SECURITY_AND_PRIVACY.md — current controls, gaps, and sensitive-data policy.
- docs/ALPHAZERO_DOCTRINE.md, docs/GOLDEN_ECONOMICS.md, docs/COMMERCIAL_STRATEGY.md, docs/PILOT_PARTNERSHIPS.md, docs/GRANTS_AND_INCENTIVES.md — strategic and business hypotheses, not validated demand.
- docs/DEMO_SCRIPT.md — demonstration path and truthful DEMO labels.
- docs/DEPLOYMENT.md — current Contabo hosting handoff, historical synthetic OVH preview, and unverified live-pilot prerequisites.
- docs/CLOUD_HANDOFF.md and execution/CURRENT_STATUS.md — reported private November 1 OVH rescue archive, recovery limitations and reconciliation guardrails; the archive itself stays off GitHub.
- execution/CURRENT_STATUS.md, execution/NEXT_ACTIONS.md, execution/ROADMAP.md — dated execution state and priorities.
- execution/LAUNCH_CHECKPOINT_20261206.md — latest verified public preview, GitHub/Contabo alignment, source qualification, recovery status, launch gates and immediate next action; recheck before relying on this dated snapshot.
- docs/origin/ — original prompts, retained for history only.

## Explicitly not implemented

Production PostGIS, live record-level satellite alerts, authoritative Aberdare boundaries, legal document verification, real user authentication, organization isolation, protected production evidence storage, offline field sync, notification delivery, PDF dossiers, validated predictive ML, paid customers, and live-pilot deployment remain open. A prior session deployed and verified a synthetic OVH preview; see `execution/CURRENT_STATUS.md` for its limitations.


## 2026-10-28 pilot preparation update

The RADD snapshot store includes an offline comparison of two explicitly saved versions for the same derived cell/date identity. It reports raw source-field differences only; missing rows do not establish retraction, and changed alert dates are not automatically matched. The implementation and tests do not call a provider or enable LIVE. See the dated source and ingestion notes. GitHub main commit 6d552d29b5d3337a56b434010fa41a2f836aa373 passed its API and web CI checks at https://github.com/thegodmustwin/forestproof/actions/runs/40609084867.


## 2026-10-28 supported web runtime

The earlier Next.js 14.2.35 lockfile was outside supported release lines. The candidate now pins Next.js 16.5.1 and React 19.2.8, with asynchronous route parameters, a loopback proxy/page smoke check and a production dependency audit. The previous 16.4.3 audit found a moderate advisory; the candidate raises the audit gate to moderate severity. Node 20/24 hosted tests, build, smoke, moderate audit and the optional Node 24 container build pass in [run 49273050925](https://github.com/thegodmustwin/forestproof/actions/runs/49273050925). Verify the deployed runtime and owner browser/map before public deployment; see [security and privacy](SECURITY_AND_PRIVACY.md). A framework upgrade does not implement owner authentication or enable LIVE.

The web upgrade uses MapLibre GL JS 6.16.0 and tests Node 20 for compatibility and supported Node 24. Run https://github.com/thegodmustwin/forestproof/actions/runs/40617936251 passed API tests, web checks, production dependency audit, and a headless browser map interaction with synthetic fixtures and stubbed tiles. A synthetic preview was deployed later; live production and real provider tiles remain unverified.

The owner-provided OVH screenshot is summarized in docs/DEPLOYMENT.md; it is a point-in-time inventory and not a deployment or firewall verification.

Optional demo Compose host ports are restricted to loopback and checked in CI. Loopback is not owner authentication and Compose remains unsuitable for real evidence or production deployment.

The API separates runtime dependencies in services/api/requirements.txt from test dependencies in services/api/requirements-dev.txt. CI audits the resolved development and runtime requirements; pinned direct dependencies do not constitute a fully pinned transitive production lockfile.

services/api/app/providers/gfw_radd_envelope.py provides a bounded offline candidate parser for WRI's published success envelope; services/api/tests/test_gfw_radd_envelope.py uses synthetic inputs. The deployed API envelope, actual provider data and LIVE ingestion remain unverified.


## 2026-10-28 owner-only gateway candidate

A Caddy configuration under infrastructure/deployment/owner-pilot/ is being tested for a loopback-only owner gateway over the existing authenticated SSH tunnel. It is not installed or running on the OVH VPS. It guards all proxied web paths with a hashed owner credential and rejects cross-origin mutations; the API and web upstream must remain separately bound to VPS loopback. It is not suitable as a public HTTP endpoint. Source access, application authentication semantics, protected storage, backups and production operation remain open.

- `docs/GFW_ACCESS_REQUEST_DRAFT.md` — unsent questions about API access, pricing, attribution, local coverage and retention; no provider has been contacted.

- `docker-compose.preview.yml` and `infrastructure/deployment/family-preview/` — synthetic friends-and-family preview; shared test account, HTTPS gateway, no real evidence or live source.

## 2026-10-29 pilot area and release selection

The owner accepts a provisional wider-region path without waiting indefinitely for an official KFS boundary. The current envelope is still research-only until its assumptions and use are reviewed; it cannot establish that observations are inside Geta Forest. Public RADD metadata also showed an older content date behind the `latest` alias than another listed release. See `docs/DATA_SOURCES.md` and `execution/NEXT_ACTIONS.md` before choosing a source version or enabling any live request.


## 2026-11-05 design and operating-value work

- DESIGN.md defines the field-atlas / evidence-ledger visual direction.
- .agents/skills/ and docs/UI_SKILLS.md provide portable original art-direction, UX interaction and rendered-review skills. Local user-skill copies are installed separately; Cloud uses repository discovery/installation.
- docs/LOW_COST_DATA_AND_VALUE_PLAN.md records lower-cost licensed source candidates and a commercial workflow hypothesis; no feed or paid service is activated.


## 2026-11-06 Cloud handoff

- `docs/CLOUD_HANDOFF.md` is a concise continuation brief covering the project's origin, current limitations, Contabo and GitHub state, historical OVH deployment, design skills, data-cost research and next priorities. Recheck current main and facts before acting.

## 2026-11-11 synthetic RADD receipt ledger

`services/api/app/providers/radd_fixture_receipts.py` stores bounded synthetic fixture receipt metadata and exact-byte hashes, not raw rows, provenance proof, production data, or a live feed. See `docs/RADD_FIXTURE_RECEIPTS.md`.

## Source provenance contract foundation — 2026-11-12

`services/api/app/source_provenance.py` defines a versioned source-neutral contract. Existing observation and case/dossier API responses expose only an identified synthetic fixture projection; mismatched rows fail closed. See `docs/OBSERVATION_PROVENANCE_CONTRACT.md`. This is not live ingestion or owner authentication.


**NASA date follow-up (2026-11-12):** The bounded status/first-detection-date comparison and limitations are recorded in `docs/NASA_DIST_SAMPLE_20261112.md`. It is a research check, not a live feed or official geography.
