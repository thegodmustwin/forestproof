# ForestProof — canonical project context

## GNW exact-release row-level access — 21 December 2026

The owner ran the local collector twice against integrated release `v20261220`; both attempts were refused with HTTP 403 and wrote no output bundle. This does not mean there are zero alerts and does not, by itself, diagnose an incorrect key/password. Earlier bounded sample and aggregate requests succeeded, while this row-level request shape did not. The collector has been reduced to a 25-row diagnostic sample with only latitude, longitude, alert date, and confidence. It still reads the private research rectangle locally, requires exact `RUN`, prompts for the key hidden, and has no redirect, retry, scheduler, app, LIVE, or Contabo connection. If the reduced request is refused too, stop and check the key's domain/scope and provider access settings; do not keep repeating the query. No provider rows were captured, and local useful coverage, permissions, cost/quota, and publication rights remain unverified. See the [runbook](../tools/gnw_integrated_alerts/README.md) and [next actions](../execution/NEXT_ACTIONS.md).

## GNW integrated disturbance alert source check — 20 December 2026

The owner locally queried Global Nature Watch's integrated DIST-ALERT API. A sample request succeeded, and grouped date-confidence counts for releases `v20261219` and `v20261220` matched (123 groups; 10,838 raster pixels; alert dates 2024-05-27 through 2026-11-27). WRI documents a daily, global 10 m integrated raster under CC BY 4.0. The source combines DIST-ALERT, GLAD-L, GLAD-S2, and RADD; GLAD-L and DIST-ALERT are resampled from 30 m to 10 m. The API fields include date, date-confidence, confidence, and intensity but no per-pixel upstream-source ID. Confidence is source-system evidence, not a human review, and the date is not the dataset refresh time. A separate RADD coverage-layer sample returned no rows. This elevates integrated alerts to the leading candidate, but no production quota, price, field-level source lineage, operating area approval, owner-review path, or live feed is established. No credentials, coordinates, or individual rows are stored in Git. See the [full dated result](GNW_DIST_ALERTS_GETA_20261220.md).

## Copernicus account and bounded COG access — 16 December 2026

The owner has a Copernicus Data Space account. Earlier custom-signature requests to a recent Sentinel-1 GRD VV COG returned HTTP 403 `SignatureDoesNotMatch`, and both temporary keys were revoked. The later owner-run Boto3 probe succeeded: CDSE returned HTTP 206 for exactly 16,384 bytes; the TIFF header signature passed; and the temporary key was revoked. The helper saved no pixels or credentials. This verifies bounded access to one object header only. Public STAC lists 1 and 13 December Sentinel-1C acquisitions on the same descending relative orbit 152, but raw COG measurement values are not calibrated dB: COG_SAFE is a format conversion, and ESA specifies separate calibration and noise correction. The next step is the fixed, one-time CDSE openEO sigma0 pair study. Its script displays a live credit estimate and waits for the owner’s local `RUN` before processing; results are bounded and local. Usable pixels, detector performance, area suitability, rights for a live feed, and operating costs remain open. See the [16 December checkpoint](../execution/CDSE_SENTINEL1_RANGE_20261216.md), [bounded catalog report](CDSE_BOUNDED_CATALOG_20261215.md), and [helper instructions](../tools/copernicus_direct_research/README.md).
## Free-data route — official Copernicus catalog baseline — 15 December 2026

An anonymous official CDSE STAC search found Sentinel-1 repeating relative-orbit scenes and Sentinel-2 L2A tile footprints over the provisional research rectangle. Since that catalog check, the owner verified one authenticated 16 KiB COG range read and temporary-key revocation; no usable pixels or alert records were retrieved. The next step is a fixed two-date same-orbit sigma0-ellipsoid openEO estimate and, only if the owner accepts the displayed quota estimate, a small calibrated crop. This is a no-subscription research route, not a live feed or guaranteed free service: CDSE quotas are finite and VPS, processing, storage, backups, bandwidth and operator time still cost money. Read [the bounded catalog report](CDSE_BOUNDED_CATALOG_20261215.md) and [the dated access checkpoint](../execution/CDSE_SENTINEL1_RANGE_20261216.md).

## Operation First Light — sample retrieval status — 15 December 2026

The owner completed the fixed 12 December local sample download after Earthdata authentication. It contains ten TIFFs (four OPERA layers per tile plus two matching HLS Fmask files), four public CMR metadata receipts and a local manifest. A fresh integrity audit verified every manifest byte count and SHA-256, all TIFF signatures, no unmanifested data files and no partials. The two-tile OPERA replay and optical quality inspection completed offline in the isolated Python 3.12 environment. The latest scene supplies no eligible land assessment for the provisional research rectangle; detailed raster-derived outputs remain local and are not versioned pending source-handling clarification. This is research only: no data moved to Contabo or GitHub, no live feed or public alerts. See [Operation First Light](../execution/OPERATION_FIRST_LIGHT_20261215.md) and [next actions](../execution/NEXT_ACTIONS.md).

## Operation First Light — local replay and source qualification — 14 December 2026

### Access route status — 14 December 2026

The AWS Open Data Registry marks its separate `lp-protected/...V1.001` resource `ControlledAccess` and points to LP DAAC's `/s3credentials`. It lists CC BY 4.0 and `RequesterPays: false`. The provided CMR record instead links the already-downloaded granule under `lp-prod-protected/...V1`, so the prior unauthenticated 403 probes against constructed keys in the Registry path did not test the exact CMR objects. A local Windows check is now prepared to use the documented Earthdata Login exchange, request temporary credentials in memory, and send body-free, cookie-authenticated HEAD requests for those exact CMR objects. It does not use the temporary S3 keys to sign the HEADs. The owner must run it; the credentialed result is not yet verified. It stores no password or temporary credential and fetches no raster/alert data. License/access labels do not resolve the separate export-control, storage jurisdiction, retention, publication, or total operating-cost gates.

The owner supplied the public NASA CMR UMM record for the 5 Dec 2026 T37MBV granule. Three complete local OPERA DIST-ALERT-HLS V1 scenes now pass offline replay: 3 Nov T37MBV, 5 Dec T37MBV, and 5 Dec T36MZE. The adapter accepts CMR's tile spelling without the filename's leading `T` and uses a fail-closed GeoTIFF CRS fallback when CMR publishes `HORIZONTAL_CS_CODE="Null"`; it verifies the UTM zone, CMR origin and every layer's CRS/grid. The supplied UMM includes the exact `s3://lp-prod-protected/...` key for a packaged `.cmr.json` sidecar, but that file was not among the four local TIFFs. An unauthenticated HEAD request to the corresponding LP DAAC HTTPS URL returned HTTP 303; no sidecar or raster bytes were fetched in that access check. The UMM record was sufficient for the offline replay. A source receipt, LIVE record, approved source policy or validator registration does not exist. Access, retention, attribution, publication and cross-border handling remain unresolved; no feed is active or deployed. See [Operation First Light](../execution/OPERATION_FIRST_LIGHT_20261214.md) for replay evidence, exact access findings and remaining launch gates.

## OPERA adapter and real-data gate — 12 December 2026

The earlier local candidate added an offline OPERA DIST-ALERT-HLS V1 adapter, source-metadata-bound grid checks, and an immutable source-byte receipt path. At that checkpoint, the downloads lacked the packaged CMR metadata sidecar and public UMM did not supply a usable CRS. Clarify the Product Specification's document-level export-control notice separately from the product's CC BY 4.0 listing, and review the exact access, retention, attribution, jurisdiction and reuse conditions before transfer or publication. No real source receipt or LIVE record exists. Production activation, approved area policy, feed cost/quota, and an independently recovered real dossier remain open.

## Latest Operation Living Earth extension — declared-copy visibility — 12 December 2026

A new isolated candidate adds `tools/live_retention/copy_register.py` and a strict private JSON manifest format for operator-declared copies such as encrypted recovery bundles, host snapshots, dossier exports, Environmental Memory archives, public projections, and off-host copies. It emits aggregate counts and redacted per-entry statuses indexed by manifest order, so the operator can map a finding back to the private register. For explicitly declared local files it can check regular-file presence and, when supplied, compare a streaming SHA-256 against the operator's expected digest; it never emits paths, references, or hashes. Remote references are never contacted, and operator-reported verification claims are never validated by this tool. The report always says discovery is incomplete and performs no mutation or deletion.

This is a declaration audit, not a populated inventory or proof that any copy was found, restored, or erased. The example manifest is intentionally empty; no real production records or private copy references are included in Git. Keep the actual register outside the repository. The implementation is in draft [PR #78](https://github.com/thegodmustwin/forestproof/pull/78), stacked on retention inventory PR #77; it does not alter Explore PR #67. Implementation commit `471c382` passed all seven hosted jobs in [run 48934272870](https://github.com/thegodmustwin/forestproof/actions/runs/48934272870). The initial hosted attempt caught a test fixture that lacked the required private file mode; the corrected fixture now passes. See the copy-register contract in `LIVE_RETENTION_INVENTORY.md` and current status in `execution/CURRENT_STATUS.md`.


## Operation Living Earth extension — retention visibility — 11 December 2026

The current follow-up implementation is a read-only retention inventory for up to 100 explicitly supplied encrypted LIVE recovery bundles per invocation. It reuses the recovery verifier and reports aggregate receipt/policy deadlines, linked owner cases and follow-ups, evidence-object integrity, and the queue/auth/policy metadata that lacks its own retention rule. Decryption remains in memory; each bundle gets a separate hidden recovery-phrase prompt and a separate aggregate report, so overlapping counts are never summed. No secret, identifier, geometry, evidence name, or note is printed. No file is deleted or changed.

This work addresses an engineering gap without pretending that retention decisions are settled. Source-data expiry and human-case retention are different questions. Even inspecting several explicit bundles cannot reveal unlisted copies, exports, Contabo/host snapshots, or Environmental Memory archives. Therefore this report can create a review queue but cannot prove erasure. The production validator registry remains empty, and the report will fail closed on imported records that cannot pass the same validator used by recovery. See [LIVE retention inventory](LIVE_RETENTION_INVENTORY.md) and [current status](../execution/CURRENT_STATUS.md).

## Latest Operation Living Earth extension — area-bound import — 11 December 2026

Draft [PR #76](https://github.com/thegodmustwin/forestproof/pull/76), branch `codex/operation-living-earth-area-validator`, builds on the source-bound LIVE import candidate PR #75 without changing the Explore release candidate PR #67 or the original checkout. It pins canonical WGS84 area geometry and its digest in source-policy schema v2, and requires a code-trusted validator for the exact source/product/validator/version tuple. Historical v1 policies remain readable, but cannot authorize new LIVE imports. The same empty-by-default validator registry is used for import, owner reads, and encrypted recovery; recovery reruns the exact validator on retained source bytes. No real source validator is registered yet, so production import remains closed.

Local Python 3.12 verification passed: 61 worker tests; all 198 API tests completed (188 passed, 10 platform skips); 18 recovery tests ran (10 passed, 8 Windows-only skips); compileall passed. All seven hosted jobs passed on implementation commit `168d3f9` ([run 48829304655](https://github.com/thegodmustwin/forestproof/actions/runs/48829304655)); check PR #76 for the current-head result. This is a code trust and containment foundation, not a verified official boundary or source approval. No source was queried, no genuine record was imported, and no live feed, merge, deployment, publication or charge was activated. See the [area and validator contract](LIVE_AREA_VALIDATION.md) and [current execution status](../execution/CURRENT_STATUS.md).

## Operation Living Earth — current operational state — 11 December 2026

The owner approved implementation of the “Operation Living Earth” vision. Keep draft PR #67 as its separate Explore release candidate. Draft PRs #68–#70 build the disabled queue, source-policy registry, and fixture-only receipt pipeline. Draft PR #71 adds the API session foundation; PR #72 adds same-origin web sign-in and a server-side session proxy. Draft [PR #73](https://github.com/thegodmustwin/forestproof/pull/73), `codex/operation-living-earth-live-case-store`, adds an explicitly gated, isolated, empty single-owner LIVE SQLite case store on top of #72. Draft [PR #74](https://github.com/thegodmustwin/forestproof/pull/74), `codex/operation-living-earth-recovery`, adds a manual encrypted recovery bundle stacked on #73. None of these operational candidates changes or widens PR #67.

The queue/policy/receipt suite passed 43 tests locally on Python 3.13. Hosted workflows passed for PR #68 (run 48726455956), PR #69 (run 48733433097), and PR #70 (run 48740159010). The owner-auth candidate passed the full API suite locally: 174 tests on Python 3.13. Python 3.12 compileall passed. Its implementation commit `a1c123c` passed all six jobs in [hosted workflow run 48753301800](https://github.com/thegodmustwin/forestproof/actions/runs/48753301800); see [draft PR #71](https://github.com/thegodmustwin/forestproof/pull/71). The web sign-in/proxy candidate is draft [PR #72](https://github.com/thegodmustwin/forestproof/pull/72), stacked on #71; all six hosted jobs passed on `9ca135c` in [workflow run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863). Local Node dependencies remained unavailable, so validation ran on GitHub-hosted runners. No operational PR is merged or deployed.

The #73 candidate gives a configured owner session access to an empty, isolated store only when the separate `FORESTPROOF_LIVE_CASE_STORE_ENABLED` gate is explicitly true. It initializes no sample observations, returns no DEMO sources/areas/legal text in LIVE, sets LIVE API responses to `Cache-Control: no-store`, and blocks case creation until a dedicated LIVE source-policy and receipt validator exists. Its initial SQLite schema has a distinct application ID and version, rejects unmarked existing databases and DEMO/auth path aliases, refuses POSIX hard-linked or non-private database files, and requires private service-owned storage directories. Hosted Linux run [48781259464](https://github.com/thegodmustwin/forestproof/actions/runs/48781259464) passed all six jobs, including the API and filesystem checks. The branch is not yet merged or deployed.

The #73 candidate now includes a Linux-only helper for generating private owner-auth/API-token files. Hosted run [48781259464](https://github.com/thegodmustwin/forestproof/actions/runs/48781259464) passed all six jobs, including 189 Linux API tests and the file-permission path; no credentials have been generated or installed. Draft #74 adds a manual encrypted recovery bundle, but the stack still has no observation import, authenticated source-policy bridge, evidence upload, backup automation, or independent restore. A successful sign-in therefore reaches only an empty store; there is no genuine source record to review. The queue runner remains fixture-only and makes no network requests; policy has no real approval; no source, payment, provider request, or feed activation occurred. See [Operation Living Earth](OPERATION_LIVING_EARTH.md), the [owner-auth design and boundary](OWNER_AUTH_FOUNDATION.md), [current status](../execution/CURRENT_STATUS.md), and [next actions](../execution/NEXT_ACTIONS.md).

## Previous Operation Living Earth checkpoint — queue foundation only (superseded)

The owner approved implementation of the “Operation Living Earth” vision. The operational work is isolated on pushed branch `codex/operation-living-earth-queue`, based on the reviewed PR #67 candidate commit `6887bfe`, and is open as draft [PR #68](https://github.com/thegodmustwin/forestproof/pull/68). PR #67 itself remains unchanged. The first code slice is a disabled-by-default durable worker queue under `services/worker/ingestion_queue.py`: idempotent jobs, leases, bounded retry and request/byte budgets, atomic source checkpoints, emergency stop, replay and append-only lifecycle audit. Fourteen tests pass locally on Python 3.13; the pinned Python 3.12 queue job and full shared workflow passed at `2f8300a` ([run](https://github.com/thegodmustwin/forestproof/actions/runs/48724937267)). The branch is not merged or deployed.

The queue has no scheduled worker, provider adapter, source-policy approval, connected LIVE receipt store, LIVE API, production owner identity, public live projection or backup integration. Existing offline RADD and OPERA receipt rehearsals remain separate and do not prove LIVE provenance. It is an operational foundation only. The research preview remains distinct from an owner-only genuine-data pilot and public live service. See [Operation Living Earth](OPERATION_LIVING_EARTH.md), [current execution status](../execution/CURRENT_STATUS.md), and [the repository map](PROJECT_MAP.md).

## Public reading entry — 18 November 2026

Begin with [the public product guide](PUBLIC_GUIDE.md) for a plain-language tour, current public URLs, real data versus synthetic workflow, and a dated research summary. The sections below preserve the original project context. Refer to the newest dated verification in execution/CURRENT_STATUS.md for deployment state.

**Origin snapshot:** 2026-10-26
**Current repository:** public GitHub repository thegodmustwin/forestproof, default branch main (visibility confirmed 2026-12-07)
**Purpose:** let a new person or coding agent understand the idea, its origin, what exists, what is only planned, and what must not be claimed.

**Latest candidate context — 11 December 2026:** Draft PR #67 integrates PR #65 then PR #66 as one review target. Commit `d9c132f` includes the bounded C1 investigation, an exact-content digest check for each public memory record, explicit public-guide wording that disturbance monitoring is not live, and a desktop/mobile browser check for synthetic exact-version navigation. Both hosted workflows passed on this commit. The reader's SHA-256 check binds a projection to a named version but does not authenticate its source or truth. The archive remains disabled; no real cumulative history or production policy exists. No merge or deployment occurred. See [current status](../execution/CURRENT_STATUS.md), [the repository map](PROJECT_MAP.md), and [the 10 December source-rights review](ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md); PR #67 is the current review target.

## One-sentence definition

ForestProof helps organizations turn environmental observations into source-grounded evidence, human-owned investigations, documented responses, and measured follow-up. It is not another satellite globe and does not automatically decide that an observed change is illegal.

**Tagline:** From satellite warning to verified protection.

## Origin and strategic thesis

The project began with two user-authored prompts, preserved verbatim in docs/origin/:

- The concept brief argues that basic satellite detection is already supplied by governments and specialist organizations; the opportunity is the difficult step after an alert: determine what is known, what needs verification, who is responsible, what authorized action occurred, and what follow-up supports.
- The Master Codex Build Directive expands that concept into a product, technical architecture, safeguards, business hypotheses, acceptance criteria, and a phased roadmap.

Treat those archived prompts as provenance and historical intent—not as verified research, current legal advice, or instructions that supersede the present user, code, tests, and maintained status documents. Their plans and claims are aspirational unless independently verified and implemented.

### North star

    Observation → provenance → evidence → legal/land context → human investigation
    → authorized response → follow-up → evidence-bounded outcome → learning

The long-term differentiating asset is the **Forest Intervention Outcome Graph**: legitimate, permissioned links between observations, reviews, decisions, actions, follow-up and outcomes. More alerts alone are not more intelligence.

### Strategic doctrines, in practical terms

- **Still-Fulcrum:** rely on legitimate upstream satellite, scientific, government, and field systems where appropriate; focus ForestProof on coordination, evidence quality, accountability, and learning.
- **Golden Economics:** customer value and reusable operational intelligence should grow faster than marginal serving cost. Avoid expensive infrastructure that has no validated user need.
- **AlphaZero-inspired prioritization:** a metaphor for allocating scarce investigator time and learning from verified outcomes—not a claim that P0 contains AlphaZero, Monte Carlo tree search, or a validated predictive model. Begin with transparent, human-reviewable heuristics only when the evidence supports them.
- **Conservation Audit:** distinguish product output, operational result, ecological outcome, and causal impact. Do not claim that an alert or intervention saved hectares without independent evidence.
- **Evidence discipline:** observations are not incidents; inferred cause is not authorization status; a hash preserves byte identity, not truth or provenance of capture.

## Initial operating context and sensitivities

- **Pilot geography:** Aberdare water tower and connected catchments in Kenya; Geta Forest is the first research focus. A coarse PFMP-text-derived envelope supports engineering dry-runs; it is not an authoritative boundary or currently an operational alert filter. The owner wants a provisional path that does not wait indefinitely for KFS: a future owner-only pilot may monitor a clearly labeled broader region once area assumptions, source terms, coverage and other pilot controls are verified. It must not describe pixels as inside Geta Forest on the basis of the rectangle. The app's DEMO map remains illustrative.
- **Use case:** triage candidate forest disturbance and help legitimate organizations investigate and document it.
- **Important archived claim:** the origin prompts discuss October 2026 court reporting and an expected Geta Forest visit. The repository currently contains no verified operative order, official legal record, permit corpus, or human-reviewed legal conclusion. Recheck authoritative sources before any present-day use.
- **Alternative explanations:** plantation management, authorized harvesting, fire, storm damage, seasonal vegetation, roads, sensor error, and classification uncertainty must remain possible until evidence distinguishes them.
- **Human authority:** software may organize evidence and suggest review; qualified people retain legal, enforcement, and consequential decisions.
- **Privacy:** exact field-team positions, witnesses, personal data, private evidence, and sensitive case material must remain access-controlled and minimized.

## Product concept

1. **ForestChange:** normalize sourced observations, timestamps, footprints, source quality, and processing versions.
2. **ForestLaw:** present time- and location-aware source documents and authorization uncertainty for human review.
3. **EvidenceProof:** preserve evidence references, integrity metadata, case history, and a reviewable dossier.
4. **InterventionRouter:** give a human-owned case a responsible reviewer, documented transitions, actions, and follow-up.
5. **CatchmentRisk:** eventually provide a transparent environmental-priority index. It is not a validated water-yield or flood model.
6. **OutcomeGraph:** learn from verified and permissioned case histories without overstating causality.

The commercial starting hypothesis is a conservation, watershed, water-utility, restoration, or environmental-risk organization that already has monitoring responsibility and budget. The preferred concept is private institutional workflow with a carefully governed public-interest surface, but no customer, pilot, partner, or willingness-to-pay validation is recorded yet.

## What exists today

The repository is a working **DEMO-mode P0 vertical slice**, not a production monitoring service:

- Next.js, TypeScript, React, and MapLibre web application.
- FastAPI/Pydantic service and deterministic synthetic observation fixtures.
- SQLite development persistence; a PostGIS schema/migration is a target, not the active runtime adapter.
- Map and observation review, case creation and transitions, assignments, synthetic evidence hashes, actions, follow-up, JSON dossier, and relational outcome graph.
- DEMO and `owner_demo` remain synthetic. A single-owner API session candidate exists only on a draft branch; it is not connected to a web login, LIVE case store, or evidence storage, and LIVE data routes still return unavailable.
- GitHub Actions CI for Python API tests and web typecheck/build. The first run on commit 71af70f81318ea98e4d1ab20bd52739aa97012c1 succeeded.

The UI includes DEMO notices. Its coordinates, cases, provider labels, confidence-like values, and metrics are fixtures. The displayed area is not an official boundary or live assignment.

## What does not exist yet

- No validated record-level live forest-disturbance feed is active. GFW tile imagery is visual context only and does not create auditable individual observation records; its Aberdare request remains unverified. Copernicus, NASA FIRMS, and KFS are candidate sources only, each with its own limits.
- No official legal-order/permit library has been loaded or reviewed.
- No production PostGIS runtime adapter, integrated human login, roles, real multi-tenancy, private production evidence storage, upload scanning, LIVE backup/restore drill, or operational alerting has been verified.
- No real external user, organization, paid pilot, endorsement, or measured environmental outcome is recorded.
- A password-protected synthetic preview was deployed to the existing OVH hostname and verified by a prior session. It is not a live-data or production deployment; the current session has not rechecked the VPS.

## Owner workflow and hosting decisions

**Current hosting update (2026-11-10):** The owner has selected Contabo `vmi3711898` (Ubuntu 24.04.5 LTS verified by read-only SSH) for next-stage hosting. A read-only SSH test using the laptop's existing key and strict host-key checking reached `vmi3711898` on 2026-11-10. This confirms laptop connectivity, not Codex Cloud access or deployment readiness. The owner reports the private ForestProof backup is on the laptop; transfer to Contabo has not been completed or verified. `content-engine-vps` names the old OVH server, not Contabo. A read-only listener check found RDP on loopback; keep it private over the existing SSH tunnel and preserve existing services, projects and recovery access. Do not reinstall the server. Cloud tasks must not assume access to Windows files or SSH keys; arrange a separately configured secure connection if needed. Never put passwords, passphrases or private keys in chat or Git.

Earlier OVH choices and observations below are historical; they are not the Contabo deployment plan.

- The source of truth is the public GitHub repo linked above, not desktop chat history. Use Codex Cloud for ongoing development because the owner wants to avoid laptop capacity bottlenecks; local Docker must not be a prerequisite.
- Historically, the owner preferred their existing OVH VPS for hosting. The temporary hostname is vps-8071f70a.vps.ovh.net. A prior session verified the host fingerprint, inspected the server and deployed the password-protected synthetic preview with HTTPS. Access and current server configuration must be rechecked; production backup coverage and live source access remain unverified.
- Existing Railway deployment material predates that preference. Railway is not the current hosting decision. See docs/DEPLOYMENT.md and the historical notice in docs/RAILWAY_LAUNCH.md.
PR #74 snapshots the complete versioned case/follow-up store, owner auth, worker queue and receipt ledger, source-policy revisions, private evidence, provisioned API/web secrets, and a secret-free runtime description into an AES-256-GCM authenticated archive. The recovery phrase is entered via hidden prompt; the tool never transfers a bundle or activates a restored service. On Windows/Python 3.12, compileall and `git diff --check` passed; the focused suite ran 15 cases, with seven passing and eight Linux-only restore/permission cases skipped. Initial hosted Linux run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) found an incomplete queue fixture; six recovery tests errored before bundle creation, while the other six jobs passed. The fixture was expanded to the application schema. Follow-up hosted run [48794247128](https://github.com/thegodmustwin/forestproof/actions/runs/48794247128) ran all 15 Linux recovery cases: 14 passed and one no-overwrite test failed because it supplied an invalid five-byte envelope, which the writer correctly rejected before reaching the overwrite check. The test now uses a valid encrypted envelope to isolate no-overwrite behavior. Corrected hosted run [48794915073](https://github.com/thegodmustwin/forestproof/actions/runs/48794915073) passed all seven workflow jobs, including all 15 Linux recovery cases. It has not proved an independent off-host recovery. No import route, evidence upload, source/area approval, genuine record, deployment, or public live projection exists.

- Never put credentials in the repo or ask for secrets in chat. Keep .env local and use .env.example for variable names only.

## Work sequence from here

1. Codex Cloud setup has been exercised with Python 3.12 and Node 20: API tests, web typecheck/build, and local API/web smoke checks passed on 2026-10-25. Install/start instructions are saved; restoration in a fresh task is not independently verified.
2. The first production pilot is owner-only and requires a qualified live provider feed. The current build sequence is owner-session web proxy/UI → isolated LIVE case/evidence store → encrypted recovery tooling → policy/receipt-bound import → independent off-host recovery. In parallel, qualify NASA OPERA DIST-ALERT-HLS V1, RADD, and GLAD-L against one owner-approved, accurately described area; none is active. The source must pass repeat usable coverage, citation/reuse, cost/quota, identity, storage, and recovery gates before activation. The coarse rectangle is not an official boundary or operational filter.
3. Complete production security boundaries (identity, role/tenant isolation, protected evidence storage, upload scanning, backups, and restore tests) before accepting real case material.
4. Inventory Contabo safely and choose a deployment method after confirming access, occupied ports, firewall, TLS/domain, backups, operating cost, and security requirements. Preserve its existing services and private remote desktop. The older OVH synthetic preview is historical.
5. Validate the workflow with a legitimate conservation or watershed professional; only then expand the commercial scope.

## Source of truth and reading order

For a new contributor or AI platform, read AGENTS.md, this file, docs/PROJECT_MAP.md, PROJECT_BRAIN.md, execution/CURRENT_STATUS.md, and execution/NEXT_ACTIONS.md; then open the relevant domain docs. Read docs/origin/ when historical prompt provenance is useful.

When information conflicts: current user direction wins; actual code/tests and dated execution status describe implementation; maintained project context/decision records describe intent; the original prompt archive is historical evidence only. Update the status and map when facts change.
