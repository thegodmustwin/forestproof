# ForestProof Roadmap

## GNW next micro-milestone — 21 December 2026

**Row-level access is unresolved.** Two owner-run attempts to request records from pinned integrated release `v20261220` returned HTTP 403 and saved nothing. A smaller 25-row request is prepared as one diagnostic sample with only latitude, longitude, date, and confidence. If it also returns 403, stop provider requests and inspect key domain/scope and account access settings. A successful 25-row sample would only prove access to that small sample; it would not establish full-area coverage or support a public alert map. Keep the app projection and live feed disabled. Quota/cost, retention/publication handling, completeness, and repeatable useful coverage remain unverified. See [`tools/gnw_integrated_alerts/README.md`](../tools/gnw_integrated_alerts/README.md) and [`execution/NEXT_ACTIONS.md`](NEXT_ACTIONS.md).

## Release truth — 16 December 2026

**Stage available now:** public research preview for feedback. Canonical entry: [`/welcome`](https://vmi3711898.contaboserver.net/welcome). It explains real geography and sampled satellite visibility, a fictional practice case, and the absence of active live forest-disturbance monitoring. The public research site is already online; a new domain is optional.

**Stage not ready:** owner-only operational live pilot and public live-data product. No approved source/area, production provider runner/scheduler, registered live validator, deployed owner-only LIVE store, genuine end-to-end owner case, independent LIVE restore or allowlisted public live projection is verified. The queue/import/recovery work is candidate code in an unmerged draft stack, not an activated service. OPERA's 12 December local sample did not assess the provisional area as land; that is an unavailable assessment for that scene, not evidence of no disturbance. Dataset license metadata alone does not settle processing/retention/publication handling or total operating cost.

**Next milestone:** resolve source handling and select one source/area pair with repeat usable coverage; then connect that source to the disabled operational foundations, prove one genuine case and off-host recovery, and only then release a public live projection. See [the detailed launch gate report](PUBLIC_LAUNCH_READINESS_20261215.md) and [next actions](NEXT_ACTIONS.md).

**Low-cost source direction — 16 December:** official Copernicus CDSE remains the preferred no-subscription route to qualify first. The owner has a CDSE account. Public STAC selected a Sentinel-1 VV COG on relative orbit 152. Two authenticated owner runs created and revoked temporary credentials, but both range requests returned 403; the latest safe provider code was `SignatureDoesNotMatch`. No image bytes were saved. The five-second wait did not resolve it, so the current candidate delegates signing to the Boto3 SDK used in CDSE's example to distinguish a signer defect from provider-side validation. Candidate `c725e8b` passed both hosted workflows; the owner has not run the new probe yet. Pixel usability, same-orbit repeat comparison, Sentinel-2 local quality and compute cost remain unverified. CDSE quotas are finite and server, backup, bandwidth and maintenance still cost money. See the [bounded catalog report](../docs/CDSE_BOUNDED_CATALOG_20261215.md).

**Candidate verification update:** First Light commit `c725e8b` passed its Verify ForestProof and Raster research checks. PR #79 is still a draft, stacked on draft #78. No PR was merged and no server was changed. The header check also identified missing HSTS and a visible backend banner for review before any live rollout.

## Operation First Light — verified local replay — 14 December 2026

The offline OPERA DIST-HLS V1 adapter replays three complete local scenes, using a fail-closed GeoTIFF CRS fallback when CMR publishes `Null`. A read-only October–December catalog census shows repeated tile products and variable processing delay, not usable-pixel or freshness guarantees. The supplied CMR UMM includes the exact `lp-prod-protected` sidecar key and LP DAAC credential endpoint; a no-credential HTTPS HEAD returned 303. Two no-sign HEAD probes against constructed keys in the separate AWS Registry `lp-protected/...V1.001` route returned 403, which does not prove the objects are absent. The owner's 14 December authenticated check returned HTTP 200 for the exact CMR sidecar and vegetation status TIFF metadata, with no body downloaded. Permitted retention/publication, export handling, attribution and total costs remain unqualified. Candidate commit `4c3d433` passed all seven main workflow jobs [49323350376](https://github.com/thegodmustwin/forestproof/actions/runs/49323350376) and raster-research run [49323350123](https://github.com/thegodmustwin/forestproof/actions/runs/49323350123). The validator remains unregistered, and this is not a live feed, pilot acceptance or launch milestone. See the [dated checkpoint](OPERATION_FIRST_LIGHT_20261214.md).

**Next gates:** confirm use/transfer/retention/publication conditions and full costs; then expand pixel usability and revision checks across cataloged dates; approve an exact area and validator; complete owner identity, separate LIVE storage, permitted receipt workflow and independent restore. Keep source activation and public live projection disabled until those gates pass.

## Latest retention milestone — declared-copy visibility — 12 December 2026

The roadmap now includes a read-only, private manifest audit for known copy classes after the encrypted-bundle retention inventory. This reduces one visibility gap while explicitly leaving completeness, remote verification, restore proof, and erasure unresolved. It is draft PR #78, stacked on retention-inventory PR #77, not a production feature. The implementation commit `471c382` passed all seven hosted jobs in [run 48934272870](https://github.com/thegodmustwin/forestproof/actions/runs/48934272870). Next is independent review, followed by an owner-populated private register and separately tested restores. Source/area qualification and the genuine owner workflow remain launch-critical dependencies.


## Operation Living Earth — read-only retention inventory — 11 December 2026

The next independent slice is `tools/live_retention/inventory.py` on `codex/operation-living-earth-retention-inventory`, stacked on PR #76. It inspects one encrypted recovery snapshot through the existing bundle verifier, writes only a redacted aggregate report to stdout, checks source receipt retention dates and case/evidence dependencies, and always plans zero deletions. Local isolated Python 3.12 checks passed (two unit checks; one Linux-only bundle integration skipped on Windows), as did compileall and diff checks. Hosted Linux CI is pending. This is a visibility and review tool, not a purge mechanism or an all-copies inventory.

**Next gates:** verify the Linux bundle path; define separate retention rules for source bytes, normalized observations, human case material, owner-auth/audit logs, and exports; inventory all backup destinations; then implement and verify a policy-approved, append-only purge/withdrawal workflow. Keep real intake closed until the exact source/area and rights are qualified. No owner-only pilot or public live launch readiness is claimed.

## Operation Living Earth — exact area/validator code gate — 11 December 2026

Implemented locally and published as draft [PR #76](https://github.com/thegodmustwin/forestproof/pull/76), stacked on #75. Source-policy v2 pins exact canonical WGS84 area geometry, import/read/recovery enforce containment, and one immutable source-specific validator registry is shared across live ingestion, owner reads and encrypted restore. Legacy policy v1 is readable but cannot import. The production validator registry is empty; no feed is enabled. Local checks pass (61 worker, 198 API: 188 passed/10 platform skips, 18 recovery: 10 passed/8 Windows-only skips, compileall). All seven hosted jobs passed on implementation commit `168d3f9` ([run 48829304655](https://github.com/thegodmustwin/forestproof/actions/runs/48829304655)); use PR #76 for current-head status. See [LIVE_AREA_VALIDATION.md](../docs/LIVE_AREA_VALIDATION.md).

**Next gates:** expiry/withdrawal erasure inventory and dry-run across all evidence stores/backups/exports; exact source/product/area qualification; registered source-specific validator and bounded adapter; real case loop; independently controlled recovery; approved public projection. The area geometry hash records which geometry a policy reviewed; it does not make the geometry authoritative. No launch status changes until external evidence and owner-operated acceptance gates pass.

## Operation Living Earth — source-bound import candidate — 11 December 2026

Draft [PR #75](https://github.com/thegodmustwin/forestproof/pull/75), branch `codex/operation-living-earth-live-import`, adds the next stack layer above #74: a default-off owner import route from verified provider-mode worker job to immutable receipt, current exact policy, normalized observation and single-owner LIVE case store. The LIVE database migrates to schema v2 with an append-only import ledger. Same-job replay is idempotent; fixture jobs and unlinked observations are rejected; owner reads recheck the receipt and still-active policy/retention; recovery tooling checks each imported row against its complete job/receipt/policy chain. API tests pass locally on Python 3.12 (184 passed, 10 skips); worker/receipt/policy tests pass on Python 3.12 (44 passed); compileall and diff checks pass. Initial hosted run [48810015642](https://github.com/thegodmustwin/forestproof/actions/runs/48810015642) found missing API-to-worker packaging/import configuration and a private-directory fixture issue. Follow-up [48812760388](https://github.com/thegodmustwin/forestproof/actions/runs/48812760388) passed API/container/web/recovery jobs but found the worker future-schema fixture database was not mode 0600. The fixture is corrected; hosted run [48813900689](https://github.com/thegodmustwin/forestproof/actions/runs/48813900689) passed all seven jobs on head `3c3521c`. Code review remains pending. Code review remains pending.

This does not activate a source. There is no provider adapter, actual provider-mode job, approved source/area, known terms/cost/quota, trusted geometry/quality validator, automated retention purge, imported-case independent restore, public projection, merge or deployment. The next build must define approved area geometry and trusted validator registration, add cross-store retention deletion/withdrawal, test an imported v2 recovery bundle on a separate Linux destination, and continue exact source qualification in parallel. Only then can the adapter/scheduler, genuine owner workflow and approved public projection proceed.

## Operation Living Earth — recovery stack checkpoint — 11 December 2026 (superseded by import candidate above)

The review stack is Explore PR #67, queue PR #68, source policy PR #69, receipt runner PR #70, backend owner auth PR #71, same-origin web owner sign-in PR #72, isolated LIVE store/provisioner PR #73, and encrypted LIVE recovery PR #74. #74 is stacked on #73 and adds a manual Linux-only backup/verify/staged-restore command. It includes case and follow-up history, owner auth, queue/receipt, source policies, private evidence, provisioned secrets and a secret-free runtime snapshot. It is encrypted with AES-256-GCM and scrypt; it never uploads, activates or restarts a service. Windows Python 3.12 compileall and diff checks passed; the focused suite ran 15 cases, seven passed and eight Linux-only cases skipped. Initial hosted run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) exposed an incomplete queue test fixture; six recovery tests errored before bundle creation while the other six jobs passed. The fixture was expanded to the application schema. Follow-up hosted run [48794247128](https://github.com/thegodmustwin/forestproof/actions/runs/48794247128) ran all 15 Linux recovery cases: 14 passed and one no-overwrite test failed because it supplied an invalid five-byte envelope, which the writer correctly rejected before reaching the overwrite check. The test now uses a valid encrypted envelope to isolate no-overwrite behavior. Corrected hosted run [48794915073](https://github.com/thegodmustwin/forestproof/actions/runs/48794915073) passed all seven workflow jobs, including all 15 Linux recovery cases. The #73 helper's hosted run [48781259464](https://github.com/thegodmustwin/forestproof/actions/runs/48781259464) passed all six jobs, including all 189 Linux API tests and POSIX credential tests. All six hosted checks passed for #72 head `9ca135c` at [run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863), and the #71 API suite passed locally (174 tests on Python 3.13). No operational branch is merged or deployed; acquisition remains fixture-only and provider-free.

Next: review the #73/#74 stack; implement authenticated policy/receipt-bound manual import; establish case/evidence-to-dossier continuity; and prove recovery on a separately controlled destination before genuine use. Qualify one source/product/area, terms, usable coverage, cost and quota in parallel. Only after those gates should a provider adapter and scheduler, genuine owner case and public projection be connected. The #73 store is empty; #74 is tooling and is not an independent recovery result. No real records or provider feed are active. See [next actions](NEXT_ACTIONS.md) and [owner-auth design](../docs/OWNER_AUTH_FOUNDATION.md) for boundaries and acceptance gates.

### Earlier queue-only checkpoint (superseded)

Draft PR #68 provides the disabled-by-default SQLite queue; stacked draft PR #69 provides the append-only source-policy registry. The newer receipt candidate and current launch gates are described above.

Next milestones: (1) review PRs #67–#69 in stack order; (2) implement immutable source receipts and a fixture-only runner; (3) integrate policy → queue claim → receipt → atomic checkpoint and test replay/recovery boundaries; (4) implement person-level owner identity and isolated LIVE storage; (5) make permitted manual evidence imports recoverable; (6) qualify a real source and exact area; (7) complete one genuine owner case and independent restore; (8) publish an approved, source-attributed public projection. No scheduler, feed, source policy, LIVE receipt, production identity or public live alert is active. The existing preview remains research/demo scope. See [Operation Living Earth](../docs/OPERATION_LIVING_EARTH.md).

## Operation Living Earth — staged operational build — 11 December 2026

The owner approved implementation of the three operational capabilities without weakening source, owner, privacy or recovery gates. This is a separate campaign from the Explore release candidate; PR #67 remains unchanged. Pushed branch `codex/operation-living-earth-queue` is open as draft PR #68 and begins from candidate commit `6887bfe`. It implements the first queue foundation: file-backed SQLite, disabled by default, idempotent jobs, lease-based restart recovery, request/byte budgets, bounded retry/dead-letter, emergency disable, replay/cancel, append-only lifecycle events, and transactional source checkpoints. Fourteen tests pass locally on Python 3.13; the queue's Python 3.12 job and full shared workflow pass at `2f8300a` ([run](https://github.com/thegodmustwin/forestproof/actions/runs/48724937267)). No merge or deployment occurred.

**Next build milestones:** (1) review draft PR #68; (2) source/area policy and immutable receipt contracts with a fixture-only pipeline; (3) person-level owner identity plus isolated LIVE storage; (4) recoverable manual evidence import and dossier; (5) bounded source qualification; (6) one genuine owner case; (7) approved public projection and state-derived Mission Control. The queue has no source adapter, scheduler, worker-integrated receipt storage or API integration today. Existing offline receipt rehearsals are separate. The source remains unqualified, LIVE disabled and public alert publication inactive. See [Operation Living Earth](../docs/OPERATION_LIVING_EARTH.md) for detailed definitions of done and activation stop conditions.

## Release stabilization — 11 December 2026

**Explore 1.0 remains PARTIAL.** Draft [PR #67](https://github.com/thegodmustwin/forestproof/pull/67) publishes the integrated candidate combining PR #65 then #66 and preserving both historical checkpoints. It includes the 11 December review fixes: clearer public scope, recomputation of each exact archive record's canonical content digest, and an isolated synthetic-only desktop/mobile browser flow. The browser check also caught a missing Discovery search hook on archived rows, now fixed. Forty focused Environmental Memory, catalog, route and publication tests and JavaScript syntax checks passed locally. Final candidate `d9c132f` passed both [Verify ForestProof](https://github.com/thegodmustwin/forestproof/actions/runs/48693618958) and [Raster research checks](https://github.com/thegodmustwin/forestproof/actions/runs/48693619174), including the new hosted Chromium check at desktop and mobile widths. PR #67 is the review target; no merge or Contabo deployment has occurred.

A bounded same-window Sentinel-2 comparison found 7 paired dates in the current legacy collection and 8 in C1; six C1 SCL objects passed limited range checks. Pixel usefulness, stable repeat access, host cost, C1 source-policy interpretation, and real archive replay/recovery are still open. The public archive is disabled. Sentinel-2 coverage must not be presented as a forest-disturbance alert feed. See [bounded access qualification](../docs/SENTINEL2_BOUNDED_ACCESS_20261211.md).

**Verification:** forty focused Environmental Memory, catalog, route and publication tests passed locally after digest validation and the Discovery search-hook fix. `node --check` passed for the new archive smoke script. Hosted CI passed the full PR #67 candidate, including Node 20/24 web tests, typechecks, builds, API and dependency audit, owner backup tests, public geography, and the synthetic desktop/mobile archive navigation. The screenshot artifact is linked from [current status](CURRENT_STATUS.md). This proves the candidate's automated checks, not deployment or real-data operation.

Release order: complete the combined candidate checks; review the candidate; get owner authorization before external merge/deploy; verify Contabo routes and rollback; then, separately, qualify and approve one source/area policy before any genuine archive activation. Public Explore research release and operational Live launch remain distinct milestones.

The 11 December read-only Contabo check found `/welcome`, `/visibility`, `/atlas/geta`, `/discovery`, `/tour`, and `/guide` online (HTTP 200), while `/` is gated (HTTP 401). It verifies current route reachability only; it does not identify the deployed revision or show PR #67 on the host.

## 2026-12-08 deployment and recovery checkpoint

The public research route and protected synthetic app are reachable on Contabo; no live feed is active. The owner's private review archive restores locally but is not part of the shared demo database or a verified independent server backup. Continue source/area qualification and implement a separate LIVE identity/storage path before the owner-only pilot. See [the full checkpoint](LAUNCH_CHECKPOINT_20261208.md).

## 2026-12-07 launch convergence checkpoint

Freeze nonessential feature work while qualifying one complete operational slice. NASA OPERA DIST-ALERT-HLS V1 is first to qualify; it is not activated. The immediate source gate is repeated, quality-screened coverage over an explicitly approved area, followed by measured Contabo operation cost. The wider launch definition is one source → immutable receipt/replay → authenticated owner review → action/follow-up → reproducible dossier → independent restore. The [source matrix](../docs/DIRECT_SOURCE_EVALUATION.md#forestproof-10-source-qualification-matrix--2026-12-07) and [current action sequence](NEXT_ACTIONS.md#current-priority-sequence--7-december-2026) carry the gate evidence. The public research preview is shareable; public live monitoring is not ready.

## Living Atlas product experience

The current design milestone connects the public observatory to readable source coverage and the protected evidence workflow. It includes canonical tokens, a NASA-based orbital entry, dated pass exploration, map lifecycle repair, on-demand terrain and selected-case lineage. Source qualification and production owner/recovery work continue as launch requirements.

**Explore 1.0 — PARTIAL, 10 December snapshot superseded by PR #67:** Atlas, Discovery and the observation laboratory share an Evidence X-Ray; exact IDs, dates and grids follow records between Atlas and lab. Catalog v3 preserves every policy-granted version of an observation, pins every generated archive link to its exact version hash, and fails closed for ambiguous unpinned links. The catalog path remains opt-in and disabled; no production policy or real cumulative record is approved or loaded. At that snapshot, thirty focused tests and six hosted Actions jobs passed on commit `363707c`, and the exact-version route had desktop-only local rendering. PR #67 now adds canonical digest validation and a hosted synthetic desktop/mobile route check; its current result is linked from the PR. The source-rights review finds a general Copernicus basis for lawful public reuse with attribution, but Earth Search is best-effort, historical backfill is paused, and host cost/repeated access are not measured. See [source review](../docs/ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md). Do not call this a live feed, cumulative public archive, or released Explore 1.0; no deployment occurred.

The time rail remains one component of Explore, not the release destination. It uses the one-to-three-acquisition public rolling report and is not a live alert feed or cumulative archive. The reviewed Environmental Memory history is opt-in, exact-versioned and still unactivated.

## Public understanding milestone

Publish one coherent main-branch entry containing the deployed homepage, Geta report, plain-language product tour and regional research. Verify anonymous repository and raw-file reads independently of ordinary browser access to Contabo.

**Hosting update, 2026-11-10:** Contabo `vmi3711898` is now the target. The laptop reached it via a read-only strict-host-key SSH test. Cloud access, backup transfer and ForestProof deployment are unverified. Preserve other projects and keep RDP private over its existing SSH tunnel. Older OVH entries below are historical.

The public homepage and Geta walkthrough give visitors a self-serve path into the visibility report. A custom domain can point to the same Contabo service after DNS, HTTPS and access boundaries are verified.

## Status legend
The owner-approved [Geta visibility page](https://vmi3711898.contaboserver.net/visibility) publishes verified native grid counts and source-check age independently of the case API. Its scheduled Contabo check and exact public route have been verified. The owner pilot still needs an approved operational area and an eligible alert source with verified access and rights.

The [radar research checkpoints](../docs/DIRECT_SOURCE_EVALUATION.md#mount-kenya-fire-backtest---2026-11-17) cover repeat usable inputs in the provisional Geta window, a reproducible external benchmark and an independent local fire comparison. The tested dual-band rule missed most mapped Mount Kenya burn at every tested threshold. Evaluate revisions against separately documented canopy change and stable periods, then measure CPU and storage in isolation before enabling a radar alert feed.

The [source-status staging path](../tools/source_status/README.md#isolated-staging) now tracks separate check, report, and underlying observation dates. Public publication and recurring release work still depend on area and source rights. The owner case workflow still needs a qualified record-level feed.

The [source-status publication preview](../tools/source_status/README.md) is a local static candidate. Production publication still requires a source and geography decision, rights review, recurring updates, and stale handling. The owner workflow, approved alert feed, and public release remain separate milestones.

- WORKING: implemented and verified at the stated scope.
- PARTIAL: implemented in part; limitations are named.
- PLANNED: designed but not yet implemented.
- BLOCKED: cannot safely proceed without an external dependency or decision.
- DEFERRED: intentionally outside the current milestone.
- DOCUMENTED_NOT_TESTED: documentation exists; operational behaviour is unverified.

## P0 — smallest complete evidence loop

The [private alert publication rehearsal](../tools/alert_publication/README.md) verifies projection and stale behaviour with controlled inputs. A public alert release still depends on source qualification, explicit record approval and a real owner-pilot restore.

The [local historical review](../tools/owner_review/README.md) demonstrated named review and receipt recovery for a private archive. A real owner disposition, off-device restore, and production alert ingestion remain separate pilot milestones.

| Order | Milestone | Status | Completion evidence / remaining work |
| --- | --- | --- | --- |
| 1 | Repository and development environment | PARTIAL | The current Cloud task recovered after a readiness failure and can access the checkout and GitHub. Draft revision 10 publication and fresh-task restoration are not verified. The owner also has an OVH remote desktop; its CLI shell and GitHub authentication need follow-up. |
| 2 | Architecture and source verification | PARTIAL | Architecture and source manifest exist; a PFMP-derived envelope is available for non-operational coverage work. A clearly labeled wider-area pilot may be considered after geometry assumptions, lawful use and live-provider validation; it cannot establish an official forest boundary. |
| 3 | PostGIS database and monitored area | PARTIAL | SQL target exists; API still uses SQLite. The provisional Geta envelope is not the official boundary or an operational AOI. |
| 4 | Typed observation schema | PARTIAL | Pydantic geometry and source metadata are present; production persistence and provider contract need extension. |
| 5 | Deterministic DEMO provider | WORKING | Synthetic fixtures are idempotent and explicitly labeled. |
| 6 | One approved live provider | PARTIAL — NASA DIST-HLS qualification | NASA OPERA DIST-ALERT-HLS V1 is the first qualification candidate. The current AWS Open Data Registry lists CC BY 4.0 and `RequesterPays: false`, but marks the bucket `ControlledAccess` and points to LP DAAC's Earthdata-authenticated temporary-credential endpoint. A body-free owner-local HEAD check for the exact CMR-linked objects is prepared; authenticated access is not yet verified. CC BY listing and request-payer status do not settle export handling, storage jurisdiction, retention, attribution, publication, or Contabo transfer/egress cost. CMR shows catalog dates and the local sample tiles pass research replay, but repeat usable area coverage, revisions/staleness, a deduplicated area view, an owner-approved AOI and live ingestion remain. RADD and GLAD-L stay alternatives. [Qualification matrix](../docs/DIRECT_SOURCE_EVALUATION.md#forestproof-10-source-qualification-matrix--2026-12-07). |
| 7 | Observation map and detail | WORKING (DEMO) | Map/detail UI accepts explicitly labelled DEMO records; missing source values are no longer filled from unrelated fixtures. The current display rejects live records and is not a live operational map. |
| 8 | Case and review workflow | WORKING (DEMO) | Dashboard and queue show saved API cases; the web flow records synthetic actions and follow-ups, preserves the correct observation link, and checks that required records exist before advancing. API and browser tests passed locally. |
| 9 | Evidence and integrity | PARTIAL | Local evidence metadata and SHA-256 checks work; production storage, malware scanning, access classes, and retention remain. |
| 10 | Legal context references | PLANNED | No official order/permit corpus or qualified review is configured. |
| 11 | Actions and outcomes | WORKING (DEMO) | Actions, follow-ups, and bounded outcome labels are available; no causal claims. |
| 12 | EvidenceProof dossier | PARTIAL | JSON dossier and hash status exist. The [offline OPERA rehearsal](../docs/PROJECT_MAP.md#private-historical-research-case) exercises exact receipt replay and a local dossier restore with synthetic inputs. Production manifest, off-host recovery and PDF output remain. |
| 13 | Authentication and tenancy | PARTIAL (SYNTHETIC ONLY) | The isolated candidate links one authenticated gateway subject to the review audit trail, with separate service secrets and browser Origin checks. Verify credential lifecycle and isolation on the eventual private live deployment. |
| 14 | End-to-end acceptance | PARTIAL (DEMO) | An isolated browser test exercised observation → case → saved action → saved follow-up → closure through the owner gateway, web app and API. A real-data, protected-storage and deployed-owner acceptance test remains open. |
| 15 | Deployment and external feedback | WORKING (PROTECTED SYNTHETIC PREVIEW) | Contabo serves verified preview release `38881dc` behind HTTPS with shared tester access. The owner-only live pilot still needs person-level identity, a verified feed, separate protected storage and tested off-host recovery. See execution/CURRENT_STATUS.md. |

## P1 — only after P0 evidence warrants it

- Multi-sensor corroboration with provenance-aware independence handling.
- Suitable before/after imagery comparison.
- Source-health dashboard and transparent catchment-priority heuristic.
- Improved duplicate/cluster handling and evidence-completeness scoring.
- Field-friendly mobile workflow and follow-up monitoring.

## P2 — only after external validation

- Multi-organization onboarding, billing, subscriptions, API/webhooks, retention plans, and institutional integrations.

## P3 — research and expansion

- Validated predictive prioritization, restoration monitoring, water/catchment analysis, multi-country support, and advanced outcome methods.

No roadmap row is evidence of completion by itself. Update statuses only after implementation and verification.

## 2026-11-06 verified launch scope

See `docs/LAUNCH_STRATEGY.md`. Latest main's synthetic workflow and desktop/mobile command center were exercised locally; live mode, live UI contracts, source ingestion and production recovery still require implementation. Account setup is a parallel dependency, not the entire remaining task. The minimum proposed pilot is one owner/region/source and a source-linked review/action/follow-up/dossier loop, with field/personal uploads disabled initially and a tested private storage/restore design. Current OVH reachability is unconfirmed; no new deployment is recorded. Repository skills were copied into this runtime's user directory; automatic discovery and fresh-session persistence remain unverified.


## 2026-10-28 owner-only pilot checkpoint

- WORKING (offline groundwork): immutable synthetic RADD cell/release snapshots and field-level comparison of two saved releases. No missing-row retraction inference.
- PARTIAL / UNVERIFIED: WUR dataset licensing and attribution source documented; local RADD coverage, GFW Data API account access, service cost, quotas, exact attribution mapping, retention, and response shape remain open.
- PLANNED: owner authentication, production storage and tested backups, permitted live ingestion, and a non-disruptive Contabo deployment after the host inventory.

- COMPLETED DEPENDENCY WORK: the lockfile moved from unsupported Next.js 14 through 16.4.3 to 16.5.1 after the moderate advisory was found. The moderate-severity audit, Node 20/24 web checks and Node 24 container build pass on the candidate in hosted CI run [49273050925](https://github.com/thegodmustwin/forestproof/actions/runs/49273050925).

- PILOT SECURITY GATE: verify the supported Node 24 runtime and the owner browser/map on the intended production host before public deployment; current dependency and CI audit gates pass, but no production host deployment has been checked.

- COMPLETED DEPENDENCY WORK: the initial Python dependency audit was addressed, runtime/test dependencies were separated, and candidate CI/audit passed. Recheck advisories for the production release.

- PARTIAL (offline): bounded candidate GFW response envelope parser based on pinned WRI source and synthetic fixtures; no deployed-service response has been validated.

- PARTIAL: a loopback-only owner gateway over an authenticated SSH tunnel is under CI verification; it is not installed on the VPS and does not satisfy live-feed or production-storage gates.


## 2026-11-05 design quality and economic resilience

- PARTIAL: original UI skill set installed locally and packaged in the repository; visual upgrade candidate and rendered desktop/mobile checks added. Test evidence describes the branch, not an OVH release.
- DOCUMENTED_NOT_TESTED: direct GLAD-L and NASA OPERA as alternative alert/vegetation products; no activation or paid dependency. MyGFW API costs remain unverified.
- PLANNED / HYPOTHESIS: validate a one-project review-to-dossier workflow offer with actual practitioners, measured analyst/reporting effort and willingness to pay before billing expansion.
