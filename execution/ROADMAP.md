# ForestProof Roadmap

## User comprehension and affordable source qualification · 27 December 2026

The next milestone is evidence, not another claim of launch readiness. The local candidate adds a public real-observation walkthrough and page-specific teaching while preserving the synthetic boundary in the protected app. It is not yet browser-reviewed at its exact branch, and it is not the unchanged live 24 December release. Use [`docs/FIRST_USER_AND_SOURCE_QUALIFICATION_PLAN_20261227.md`](../docs/FIRST_USER_AND_SOURCE_QUALIFICATION_PLAN_20261227.md) for the five gates and worksheet.

The immediate work is: (1) obtain a render/build of the exact candidate in a suitable isolated environment; (2) run an owner diagnostic against the correctly labelled build; (3) make revisions only from observed comprehension failures; (4) later run consented first-visitor/practitioner sessions; and (5) qualify exact data-product status, repeated coverage, rights, access, recurring cost, validation, and recovery before any live alert path. No provider query, participant contact, merge, or deployment is part of this roadmap entry. OPERA DIST-S1 is a status-check candidate because authoritative product references require reconciliation; do not call it integrated or operational.

## Real-observation-first comprehension · local candidate · 26 December 2026

A local candidate removes the fictional public review case and replaces `/tour` with a read-only guided walkthrough of real published Geta observations. The page uses the real 13/18/20 December study dates and verified counts; it explains visibility and uncertainty without pretending that a case, reviewer, response or event exists. Public route guides remain available everywhere. The protected app now includes route-aware Page guide steps for every app route and clearly labels that workspace's records as synthetic.

Earlier local loopback review covered desktop and a 390 × 844 phone viewport, tour continuation and keyboard-accessible help. The new public `/tour` returned HTTP 200 and Python/JavaScript syntax and diff checks passed, but a fresh browser render was blocked by the in-app browser timeout. The protected-app build stopped because `maplibre-gl` is missing from the local web dependencies; dependencies were not installed. No novice comprehension has been measured; the live release remains unchanged. Next evidence is the owner’s self-guided comprehension review, followed by separately labelled fresh-visitor sessions after fixes.

## Geta after launch · 25 December 2026

**Public release preserved.** The 24 December application archive was reproduced byte for byte and its source is on a local branch. The [dated study](../docs/GETA_DATED_STUDY.md#public-release) covers three Sentinel-2 observations and nine comparison blocks. A local usability revision puts the selected answer beside its dates and alternatives.

The 25 December independent review found three comprehension/link defects. The local follow-up preserves the selected pair across blocks, separates day-of-interest coverage from the chosen pair, and removes the generic Atlas laboratory link when the exact record is missing. The full Python suite (78 tests) and Node 20/Playwright browser checks pass, including 270 pair-preservation transitions, Atlas/archive smoke flows and desktop/mobile study rendering. These are review fixes in a local candidate, not a new release. Six uncoached phone sessions on the unchanged public site remain the next product evidence.

**Next evidence.** Test comprehension on physical phones using the [participant tasks](NEXT_ACTIONS.md#geta-comprehension-review--25-december-2026). The numerical checks establish agreement with the study. User understanding, repeated acquisition reliability and operating costs require their own measurements. A future observation trial would need a defined area, source, permitted use and resource limits. The investigation pilot remains separate.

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
| 6 | One approved live provider | PARTIAL — NASA DIST-HLS qualification | NASA OPERA DIST-ALERT-HLS V1 is the first qualification candidate; its product-specific CC BY 4.0 listing and no-subscription access are documented, and CMR shows 12 recent footprint dates. Paired tiles on two dates now pass the local checker; the conservative HLS screen varies sharply between those dates. Repeat usable coverage, a deduplicated area view, measured Contabo costs, an owner-approved AOI and the live ingestion path remain. RADD and GLAD-L stay alternatives. [Qualification matrix](../docs/DIRECT_SOURCE_EVALUATION.md#forestproof-10-source-qualification-matrix--2026-12-07). |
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

- COMPLETED DEPENDENCY WORK: the lockfile was upgraded from Next.js 14 to Next.js 16.4.3; a local Node 24 build passed and prior candidate CI passed. A framework upgrade does not establish production security.

- PILOT SECURITY GATE: recheck current dependency advisories and the intended owner's browser/map for the production release. Prior candidate CI and dependency audits passed; verify a supported Node runtime on the eventual production host.

- COMPLETED DEPENDENCY WORK: the initial Python dependency audit was addressed, runtime/test dependencies were separated, and candidate CI/audit passed. Recheck advisories for the production release.

- PARTIAL (offline): bounded candidate GFW response envelope parser based on pinned WRI source and synthetic fixtures; no deployed-service response has been validated.

- PARTIAL: a loopback-only owner gateway over an authenticated SSH tunnel is under CI verification; it is not installed on the VPS and does not satisfy live-feed or production-storage gates.


## 2026-11-05 design quality and economic resilience

- PARTIAL: original UI skill set installed locally and packaged in the repository; visual upgrade candidate and rendered desktop/mobile checks added. Test evidence describes the branch, not an OVH release.
- DOCUMENTED_NOT_TESTED: direct GLAD-L and NASA OPERA as alternative alert/vegetation products; no activation or paid dependency. MyGFW API costs remain unverified.
- PLANNED / HYPOTHESIS: validate a one-project review-to-dossier workflow offer with actual practitioners, measured analyst/reporting effort and willingness to pay before billing expansion.
