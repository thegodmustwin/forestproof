# FORESTPROOF Project Brain

## GNW row-level request diagnosis — 21 December 2026

Three owner-run row-level requests against integrated release `v20261220` returned HTTP 403; none wrote a snapshot. The latest attempt was capped at 25 rows and selected only latitude, longitude, date, and confidence. This is provider refusal, not a no-alert result. The local key-creation script sends an empty `domains` list, so a domain allowlist is unlikely to explain the result if the same key was pasted. Earlier successful PowerShell calls selected only date/confidence from `latest` or computed grouped date/confidence aggregates; they did not request coordinates. Remaining differences include the special coordinate fields and the Python HTTP client. No further provider query should be made until this discrepancy is resolved. No local point snapshot or public projection exists. See [execution/NEXT_ACTIONS.md](execution/NEXT_ACTIONS.md), [the runbook](tools/gnw_integrated_alerts/README.md), and [the evidence note](docs/GNW_DIST_ALERTS_GETA_20261220.md).

## GNW integrated-alert research result — 20 December 2026

The owner's local API checks returned a 25-row integrated DIST-ALERT raster sample and matching grouped date-confidence summaries for releases `v20261219` and `v20261220`. Each summary totaled 10,838 pixels across 123 date-confidence groups; newest alert date was 27 November. WRI's dataset metadata identifies the product as global, 10 m, daily, and CC BY 4.0; high confidence is repeated detection from one alert system, highest is overlap across multiple systems. The public integrated fields do not expose per-pixel component identity. The pixel date persists under a 180-day rule, so it is not a refresh timestamp. The documented API key service puts domainless keys in its lowest rate tier; no numeric quota or price was found. A separate RADD sample returned no rows. Integrated alerts lead the next source qualification, while Copernicus remains an independent imagery/context route. This is not an activated live feed: pixel totals are not incidents, grouped equality is not a pixel-by-pixel comparison, and ground conditions remain unknown. The detailed evidence is in [the 20 December note](docs/GNW_DIST_ALERTS_GETA_20261220.md).

## Public launch readiness — 15 December 2026

The public research preview is already reachable at [`/welcome`](https://vmi3711898.contaboserver.net/welcome), with public Atlas, visibility, walkthrough, research and guide pages. It is suitable to share for feedback when described accurately: real geography and sampled satellite visibility, fictional practice case, no active live forest-disturbance monitoring. The protected `/` command center is not the public entry. A read-only route audit and Contabo inventory made no production changes.

This does **not** mean the owner-only live pilot or public live-data service is launch-ready. The live source/area/terms/cost are unqualified; the production trusted-validator registry is empty; no provider scheduler is connected; LIVE defaults off; the candidate owner/store/auth code is not deployed; no genuine LIVE case or independent production restore exists; and no public live projection is active. The First Light candidate PR #79 is still draft/unmerged. No extra ChatGPT review is required; the unresolved steps require source evidence and a deliberate provider-handling decision. See [the readiness report](execution/PUBLIC_LAUNCH_READINESS_20261215.md) and [next actions](execution/NEXT_ACTIONS.md).

The candidate includes a small Copernicus range-access helper and a separate, bounded openEO research runner. Commit `2443cfa` in draft PR #79 passed all eight hosted checks in [workflow run 49788700036](https://github.com/thegodmustwin/forestproof/actions/runs/49788700036). The owner's 16 December run proved only a 16 KiB authenticated range read from one Sentinel-1 COG; it did not retrieve usable pixels. The one-time openEO comparison is staged behind an owner-reviewed quota estimate and explicit local `RUN` gate. PR #79 remains draft/unmerged. A public response-header check also found missing HSTS and an exposed backend banner; these need security review before a live-data rollout. No server configuration was changed.

**Affordable data direction — 16 December:** qualify official Copernicus CDSE first. The owner’s Boto3 check succeeded with HTTP 206 for a 16,384-byte range from the 13 December Sentinel-1C VV COG on descending relative orbit 152; the TIFF signature passed and the temporary key was revoked. This proves header-range access only. STAC shows a same-orbit Sentinel-1C pair on 1 and 13 December. The COG_SAFE files are format-converted GRD measurements, not calibrated dB backscatter, so raw values cannot be thresholded as change. The next bounded step is a one-time CDSE openEO sigma0 comparison with a live estimate and local `RUN` gate. Data access is open under terms but quotas are finite; server, storage, backup, egress and operations still cost money.

The failed custom-signature 403s and subsequent PowerShell/Boto3 preflight errors are historical and superseded. The current access result, scientific boundary and one-time procedure are in [the 16 December checkpoint](execution/CDSE_SENTINEL1_RANGE_20261216.md) and [helper runbook](tools/copernicus_direct_research/README.md). The one-time pair script has not yet been run; calibrated local pixels, detector validation, area suitability, source/publication terms and recurring operating cost remain unqualified.

## Operation First Light — 14 December 2026

### Authenticated access clarification — 14 December 2026

The current AWS Open Data Registry explicitly marks its `lp-protected/...V1.001` resource `ControlledAccess`, identifies LP DAAC's `/s3credentials` endpoint, lists CC BY 4.0, and says `RequesterPays: false`. Those facts explain why the earlier no-sign 403 probes against a constructed registry-path key do not establish object absence. The owner-supplied CMR UMM points to separate `lp-prod-protected/...V1` object URLs. On 14 December the owner-run local PowerShell check authenticated, held temporary credentials in memory, followed the exact LP DAAC CloudFront host, and received HTTP 200 for both exact object HEAD checks. No body was downloaded and no credential was saved. Metadata access is verified at that moment, but export control, reuse, storage, retention, attribution, publication, and total cost remain unresolved. The allowlist update at commit `4c3d433` passed all seven main workflow jobs [49323350376](https://github.com/thegodmustwin/forestproof/actions/runs/49323350376) and raster-research workflow [49323350123](https://github.com/thegodmustwin/forestproof/actions/runs/49323350123). See the [access-check script](tools/nasa_dist_research/check_lpdaac_access.ps1) and [First Light checkpoint](execution/OPERATION_FIRST_LIGHT_20261214.md).

Three locally complete OPERA DIST-HLS V1 scene sets pass offline replay; the supplied 5 Dec T37MBV CMR UMM record was sufficient for that research replay and includes the exact S3 key for the protected `.cmr.json` sidecar. The four matching TIFFs are in Downloads; the sidecar itself is not. A no-credential HTTPS HEAD to its exact `lp-prod-protected` URL returned 303, while no body or credentials were sent. Two exact-granule object HEAD probes against the distinct AWS Registry `lp-protected/...V1.001` route returned 403; the key was constructed for that route, so this does not establish object absence. On 14 December, the authenticated local check followed the exact CloudFront distribution host and returned HTTP 200 for both CMR object HEAD checks; no body or file was retrieved. The adapter handles CMR tile `37MBV` and CRS `Null` by requiring a matching EPSG/grid embedded in all TIFF layers. The metadata-only two-tile census shows catalog history and variable processing delays, not usable-pixel or freshness guarantees. The AWS listing labels V1 CC BY 4.0 and points to LP DAAC's Earthdata-authenticated temporary-credential endpoint; the separate Product Specification export-control notice still needs product-specific resolution. No raster or sidecar bytes were fetched in the access check, no source bytes were moved to Contabo, and the validator remains unregistered. The allowlist update at commit `4c3d433` passed all seven main CI jobs [49323350376](https://github.com/thegodmustwin/forestproof/actions/runs/49323350376) and raster-research workflow [49323350123](https://github.com/thegodmustwin/forestproof/actions/runs/49323350123). This is research, not a live feed or launch milestone. See the [First Light checkpoint](execution/OPERATION_FIRST_LIGHT_20261214.md).

### OPERA use-rights read — 14 December 2026

Public source evidence now strongly points toward reuse and redistribution of the OPERA raster product with attribution: the product-specific AWS Registry lists CC BY 4.0, and LP DAAC's current-product FAQ says reuse, sale, and redistribution are unrestricted and requests citation. The Product Specification describes the product as provided to LP DAAC for open distribution, but repeats a notice that the technical data “in this document” is controlled under U.S. Export Regulations. Do not treat that sentence as a blanket prohibition on the data product; its exact scope for product files, derived outputs, and Kenya-hosted service still needs a written LP DAAC clarification. No external inquiry has been sent. Continue offline product/area assessment, but keep production ingestion and public live output disabled until the handling question is resolved. The OPERA ATBD separately warns that alerts do not identify causes and may reflect cloud/mask errors; ForestProof must label them as observations, preserve uncertainty, and keep causes/legal conclusions unknown without independent evidence. See [source terms and limits](docs/DIRECT_SOURCE_EVALUATION.md#opera-reuse-and-interpretation--14-december-2026).

## OPERA adapter qualification gate — 12 December 2026

An offline OPERA DIST-HLS V1 adapter candidate checks official CMR grid metadata against source rasters and preserves it with source bytes in a bounded receipt. It does not infer EPSG from an MGRS latitude band. The V1 `DATA-MASK` is `0=not land`, `1=land`, `2=water`, without a declared nodata value. The owner's real TIFFs remain unqualified because the packaged `cmr.json` is missing and the public UMM response lacks a usable CRS. No source-retention policy exists. The Product Specification's document-level export-control notice and the dataset's CC BY 4.0 listing are distinct evidence; clarify exact source/access/jurisdiction and reuse terms before Contabo transfer or LIVE. This is implementation progress, not feed qualification or launch readiness.

## Operation Living Earth — declared-copy visibility candidate — 12 December 2026

The next retention slice is a read-only register for operator-declared copies in draft [PR #78](https://github.com/thegodmustwin/forestproof/pull/78), stacked on draft PR #77. It can count declared copy classes/data classes and check only explicitly declared local-file presence or match to an operator-supplied SHA-256. It does not search devices or services, inspect remote references, prove a claimed restore, establish a complete inventory, or delete/expire anything. The report gives the operator redacted entry statuses indexed by manifest order plus aggregate counts, omits copy identifiers and locations, and always says discovery is incomplete. The template is empty; populate any working register privately, never in Git. This is not evidence of a production backup inventory because ForestProof's production LIVE store and feed are not active. Implementation commit `471c382` passed all seven hosted jobs in [run 48934272870](https://github.com/thegodmustwin/forestproof/actions/runs/48934272870). Read `docs/LIVE_RETENTION_INVENTORY.md` and `execution/NEXT_ACTIONS.md`.


## Operation Living Earth — retention review foundation — 11 December 2026

`tools/live_retention/inventory.py` is a read-only, aggregate-only inspection of up to 100 explicitly supplied encrypted LIVE recovery bundles per run. It decrypts each only in process memory, reuses recovery validation, checks receipt/policy deadlines and links to human cases/evidence, and always reports zero mutations/deletions. It emits separate per-snapshot counts because records may overlap; it does not discover other backup copies or exports, and source expiry does not authorize deleting the human case. Its branch is stacked on area-validation PR #76 and does not alter Explore PR #67. Current launch remains NOT READY: no source validator, verified source/area policy, genuine LIVE record, independent-host restore, or public live projector is active.

Read [the retention inventory contract](docs/LIVE_RETENTION_INVENTORY.md) and [current actions](execution/NEXT_ACTIONS.md) before touching source or case data.

## Operation Living Earth — exact area and validator boundary — 11 December 2026

Draft [PR #76](https://github.com/thegodmustwin/forestproof/pull/76) is the next import-safety slice, stacked on PR #75 and independent of Explore PR #67. Policy schema v2 stores the canonical operating geometry and binds its SHA-256 digest in the immutable policy revision; v1 stays readable but cannot authorize LIVE import. The importer checks that the normalized observation is fully covered by the exact geometry, then reruns code-registered validation for the exact source, product, validator and version. The same production registry is used on owner reads and recovery, where the validator is rerun on the retained receipt. The live registry is empty, so no provider data can enter yet.

Local Python 3.12 verification: worker 61 passed; API 188 passed and 10 platform skips; recovery 10 passed and 8 Windows-only skips; compileall passed. All seven hosted jobs passed on implementation commit `168d3f9` ([run 48829304655](https://github.com/thegodmustwin/forestproof/actions/runs/48829304655)); consult PR #76 for the current-head result. This prevents out-of-area and unvalidated LIVE rows but does not qualify or approve a real area/source, automate retention erasure, prove a separate-host restore, or enable production. Keep the original checkout and Contabo unchanged. See [the detailed contract](docs/LIVE_AREA_VALIDATION.md).

## Operation Living Earth — recovery stack checkpoint — 11 December 2026 (superseded below)

The owner approved the larger operating vision while keeping real-source activation behind evidence and safety gates. PR #67 remains the separate Explore release candidate. Draft PRs #68–#70 add the disabled queue, source-policy registry, and fixture-only immutable receipt pipeline. Draft PR #71 adds the single-owner API session foundation; PR #72 adds same-origin web sign-in and a server-side proxy. Draft [PR #73](https://github.com/thegodmustwin/forestproof/pull/73), `codex/operation-living-earth-live-case-store`, adds an explicit `FORESTPROOF_LIVE_CASE_STORE_ENABLED` gate and an empty, isolated, single-owner SQLite workspace. Draft [PR #74](https://github.com/thegodmustwin/forestproof/pull/74), `codex/operation-living-earth-recovery`, adds an encrypted manual backup/verify/staged-restore tool stacked on #73. It covers the full case/follow-up store, owner auth, queue/receipts, policy history, evidence, provisioned API/web secrets and secret-free runtime config; it transfers or activates nothing. The code validates complete case schema, size bounds, path safety and the exact generated secret pair, and restore revokes captured sessions. PR #71 passed 174 local tests on Python 3.13 and all six hosted jobs ([run 48753301800](https://github.com/thegodmustwin/forestproof/actions/runs/48753301800)); PR #72 passed all six hosted jobs ([run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863)); PR #73 passed all six hosted jobs ([run 48781259464](https://github.com/thegodmustwin/forestproof/actions/runs/48781259464)). No operational code is merged or deployed.

The #73 API store's corrected fixture and credential provisioner passed hosted Linux CI. Draft #74 adds the recovery code. Windows Python 3.12 compileall and diff checks passed locally; 15 focused tests ran with seven passing and eight Linux-only cases skipped. Initial hosted Verify ForestProof run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) exposed an incomplete queue fixture; six recovery tests errored before bundle creation while the other six jobs passed. The fixture was expanded to the application schema. Follow-up hosted run [48794247128](https://github.com/thegodmustwin/forestproof/actions/runs/48794247128) ran all 15 Linux recovery cases: 14 passed and one no-overwrite test failed because it supplied an invalid five-byte envelope, which the writer correctly rejected before reaching the overwrite check. The test now uses a valid encrypted envelope to isolate no-overwrite behavior. Corrected hosted run [48794915073](https://github.com/thegodmustwin/forestproof/actions/runs/48794915073) passed all seven workflow jobs, including all 15 Linux recovery cases. This is not a real bundle, production backup, independent host restore, or cryptographic audit. There is still no observation import, evidence upload, source-policy bridge into the case store, or independent off-host recovery. No genuine source, scheduler, or public live projection is active. Next: review the #73/#74 stack; implement policy/receipt-validated manual import and prove separate-destination recovery, while qualifying a source/area in parallel. Full purpose and gates: docs/OPERATION_LIVING_EARTH.md; auth design: docs/OWNER_AUTH_FOUNDATION.md.

## Operation Living Earth — current source-bound import candidate — 11 December 2026

Pushed draft [PR #75](https://github.com/thegodmustwin/forestproof/pull/75), `codex/operation-living-earth-live-import`, stacks on recovery PR #74. It adds a server-side, default-off import boundary that accepts only a private worker job ID, verifies the successful provider-mode job against its immutable receipt and the latest still-approved exact source/product/area policy, validates and hashes the normalized record, then atomically writes the observation and append-only import lineage into LIVE schema v2. It rejects fixture jobs, missing/mismatched receipts and policies, changed digests, disallowed retention, and unlinked LIVE rows. Owner reads revalidate the lineage, active permission and retention window; policy withdrawal or expiry makes the observation unavailable. Recovery verification now checks the v2 ledger back to the job, receipt and exact policy. Full local API tests passed on Python 3.12 (184 passed, 10 platform skips); worker/receipt/policy tests passed on Python 3.12 (44 passed); compileall and diff checks passed. Initial hosted run [48810015642](https://github.com/thegodmustwin/forestproof/actions/runs/48810015642) exposed a missing API-to-worker import path in CI/runtime smoke and a Linux test directory-permission fixture. Follow-up hosted run [48812760388](https://github.com/thegodmustwin/forestproof/actions/runs/48812760388) verified the API image/import path and web smoke but exposed a SQLite worker schema fixture with mode 0644. The fixture now sets 0600 before the intended future-schema check. Corrected hosted run [48813900689](https://github.com/thegodmustwin/forestproof/actions/runs/48813900689) passed all seven workflow jobs on head `3c3521c`. PR #75 remains draft, unmerged and undeployed. This remains a candidate: there is no provider adapter, verified source/area approval, live job, retention purge, independent restore, public projection, merge or deployment. See `docs/OPERATION_LIVING_EARTH.md` and `execution/CURRENT_STATUS.md`.

## Previous Operation Living Earth checkpoint — queue and policy foundation — 11 December 2026 (superseded)

Draft PR #68 adds the disabled-by-default SQLite ingestion queue; stacked draft PR #69 adds the versioned, append-only source-policy registry. PR #67 remains the separate Explore release candidate. The full hosted workflows for #68 and #69 passed (https://github.com/thegodmustwin/forestproof/actions/runs/48726455956 and https://github.com/thegodmustwin/forestproof/actions/runs/48729658175), and 34 combined queue/policy cases passed locally on Python 3.13. The operational PRs remain unmerged and undeployed; no source request, payment or activation occurred.

The policy is empty and not connected to the queue. Its evidence references and approval actor are not authenticated; geometry is not independently checked; budgets/deletion duties are not enforced at runtime. The queue has no scheduler, provider adapter, or connected LIVE receipt store; existing RADD/OPERA receipt rehearsals remain separate offline tools. Production authentication, isolated LIVE storage, independent recovery and public live projection remain unfinished. Next build the immutable receipt envelope/store and fixture-only runner, then integrate policy authorization → queue → receipt → checkpoint. Keep provider access disabled until exact source/product/area terms, coverage, access, cost/quota, owner identity and recovery gates pass. Full purpose and acceptance gates: docs/OPERATION_LIVING_EARTH.md.

## Previous Operation Living Earth checkpoint — queue foundation only (superseded)

The owner authorized building the larger operational vision. Keep draft PR #67 as its own Explore release candidate. Pushed branch `codex/operation-living-earth-queue` starts from candidate commit `6887bfe` and is open as draft [PR #68](https://github.com/thegodmustwin/forestproof/pull/68). It adds the first real worker-engine component: a disabled-by-default file-backed SQLite queue with idempotency, budgets, leases, bounded retries, dead letters, transactional source checkpoints, emergency disablement, replay/cancellation, and append-only audit events. Fourteen tests pass locally on Python 3.13; the pinned Python 3.12 queue job and full shared workflow passed at `2f8300a` ([run](https://github.com/thegodmustwin/forestproof/actions/runs/48724937267)). Neither PR is merged or deployed, and no source/feed was activated.

This queue does not yet have a scheduler, source adapter or connected LIVE receipt/object store; existing RADD/OPERA rehearsals are offline and separate. Production authentication, isolated LIVE case storage, owner workflow, independent recovery and public live projection remain unfinished. The next engineering step is to review PR #68 and add an explicit source/area policy and immutable source-receipt contract, then build a fixture-only acquisition path. Continue with person-level owner identity and a separate LIVE database/evidence boundary before genuine case work. Do not enable provider retrieval until exact source/product/area rights, quality, quota/cost, retention, and owner policy are established. Full sequence: `docs/OPERATION_LIVING_EARTH.md`.

## Release stabilization and Sentinel-2 access — 11 December 2026

The independent release review is directionally right: freeze feature expansion and finish a reviewable Explore release before adding speculative interfaces. The integrated `codex/release-candidate-20261211` branch is published as draft PR #67, based on PR #65 first and PR #66 second; both dated histories survived resolution of the three shared-document conflicts. PR #67 is the integration check target. PRs #65/#66 remain open drafts, no branch is merged, and Contabo is unchanged.

A same-window Earth Search v1 query over the provisional Geta rectangle found 14 legacy records across 7 paired dates and 16 C1 records across 8. Six C1 SCL objects for the three newest paired acquisitions passed ETag-conditioned byte-range checks; no complete raster was fetched or pixel statistic computed. C1 is therefore reachable but not yet selected or qualified for a public archive. Its STAC collection metadata's `proprietary` label, linked Copernicus legal notice and Element84's `tbd` dataset note must be reconciled. See `docs/SENTINEL2_BOUNDED_ACCESS_20261211.md` for methods and limits.

The crucial product distinction remains: this is Sentinel-2 surface-visibility research, not disturbance detection. Neither PR merge, current catalog match nor COG availability activates Environmental Memory. Combined candidate CI is complete on `d9c132f`: both main workflows passed, including the synthetic exact-version desktop/mobile flow. Continue with bounded C1 pixel validation, source-policy review, repeated host-specific cost/reliability measurements, and only then a narrowly approved genuine archive sample. Production owner identity, isolated live storage, qualified alert feed, genuine case/recovery and public-live gates remain separate.

The 11 December pre-merge review found three focused closure items: align the public guide and launch status, render the exact-version archive at mobile width, and recompute the published content digest. The candidate includes these changes and a fix for a missing search-results insertion hook on archived Discovery rows, found during browser verification. Final candidate `d9c132f` passed [Verify ForestProof](https://github.com/thegodmustwin/forestproof/actions/runs/48693618958) and [Raster research checks](https://github.com/thegodmustwin/forestproof/actions/runs/48693619174); hosted Chromium confirmed the synthetic archive round trip on desktop and mobile. The content hash checks that the payload matches its named version; it is not a signature or proof of source truth. No real archive, alert feed, policy, production identity or live storage was activated.

## Exact-version memory and source-rights snapshot — 10 December 2026 (superseded)

The current `codex/forestproof-explore` candidate adds v3 public-catalog history: the same native observation can have multiple immutable source-derived versions, every generated link pins the version hash, and ambiguous unpinned links fail closed. It shows a local revision number and “latest captured” state without claiming that the upstream source is current. Thirty focused storage/catalog/route tests pass. All six GitHub Actions jobs pass on `363707c` ([run 48500003269](https://github.com/thegodmustwin/forestproof/actions/runs/48500003269)); the exact-version desktop route was rendered locally with an explicit synthetic-fixture warning, while mobile rendering remains unchecked. The public archive stays disabled; no real records, paid source, production deployment, or policy approval exist. See `docs/ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md`: Copernicus terms allow lawful public reuse with attribution, while Earth Search has no guaranteed service and AWS registry reports a historical-backfill pause; our hosting cost and repeated access are still unmeasured.

Near-term objective: review the two draft PRs and resolve their shared-document conflicts. Their implementation paths are separate, but `PROJECT_BRAIN.md`, `execution/CURRENT_STATUS.md`, and `execution/NEXT_ACTIONS.md` conflict in a branch-to-branch merge simulation. Preserve both dated checkpoints, choose merge order, rerun CI, then qualify bounded source access and hosting cost. Only after that create an owner-approved scope policy and ingest genuine visibility records. Keep disturbance-alert qualification, production identity, isolated live storage, genuine case workflow and independent recovery as separate live-launch gates.

## Explore continuity and Environmental Memory — 9 December 2026

The `codex/forestproof-explore` review candidate now connects one public path: place → exact dated observation → shared Evidence X-Ray → observation laboratory → exact Atlas return, with Discovery results entering the same exact-record path. Stable source/date/grid/product IDs follow links; stale IDs fail closed with a clear unavailable message. The X-Ray distinguishes source/check/acquisition dates, sampled coverage, available context images and methodological limits. This protects evidence meaning when the rolling report advances.

The same branch begins a permission-gated Environmental Memory module. It accepts only a validated Sentinel-2 visibility report after an explicit reviewed policy approves the exact research area/source, terms, attribution and retention/publication fields. It records immutable source versions and check times and can produce a public allowlisted projection. It is not connected to the public server, no policy/real record is loaded, and the current one-to-three-acquisition report remains the only published history. Treat this as a storage contract and test foundation—not a launched archive or a complete Explore release.

The exact code candidate `f5de262` passed the hosted Verify ForestProof workflow ([run 48344842107](https://github.com/thegodmustwin/forestproof/actions/runs/48344842107)) and Raster research checks ([run 48344842365](https://github.com/thegodmustwin/forestproof/actions/runs/48344842365)). The geographic browser job rendered the current Atlas, Discovery, Time Machine, narrow-width and no-WebGL states. I inspected its desktop Atlas and 390 px Time Machine captures; dated comparison links preserve their exact Atlas record IDs. Local Playwright is unavailable, so the rendered evidence is from CI rather than this machine. PR #66 remains draft and unmerged; PR #65 is separate, draft and unmerged. Neither has submitted review comments, and both report passing checks.

The next coherent engineering milestone is one fail-closed public catalog path: exact source/product/date/grid selection, same-day product disambiguation, and catalog-backed search/compare/inspection across Atlas, Discovery and the observation laboratory. The current routes must continue to use the existing one-to-three-pass report until a cumulative projection is explicitly approved. No policy is approved and no real record has been ingested. This is connected Explore groundwork, not Explore 1.0 complete. Keep archive ingestion/publication disabled until source and area rights are reviewed; keep production deployment, live-source qualification, owner identity, isolated live storage and independent recovery as separate launch gates.

## Latest status — 8 December 2026

The public research view is online and the interactive preview is protected synthetic DEMO. The owner's local review and encrypted same-laptop restore are verified, but that private ledger is separate from Contabo's shared synthetic API database and has not been transferred. The live source/area, production identity/storage, and independent recovery gates remain open; use [the dated checkpoint](execution/LAUNCH_CHECKPOINT_20261208.md) as the current handoff.

## ForestProof 1.0 convergence — 7 December 2026

The immediate goal is a complete, recoverable real-data workflow, not another disconnected feature: one approved area, one qualified recurring source, immutable provenance, authenticated owner review, recorded response, dated follow-up, reproducible dossier and independent restore. The public observatory, science workbench and case workflow exist at different maturity levels; recurring real observations still do not feed the operational case application.

NASA OPERA DIST-ALERT-HLS V1 is first to qualify, not yet accepted or activated. RADD and GLAD-L remain alternatives. The provisional Geta rectangle is research-only. Current source, cost, freshness and coverage evidence is in `docs/DIRECT_SOURCE_EVALUATION.md`; the dated launch gates are in `execution/LAUNCH_CHECKPOINT_20261207.md` and `execution/NEXT_ACTIONS.md`. The HLS Fmask v2 aerosol decoder now correctly labels code 1 / QA value 64 as low aerosol, with regression coverage; this does not change the conservative screen or the private owner case.

On 7 December, paired local checks covered T36MZE and T37MBV for 3 November and 5 December. The conservative quality screen passed 237/12,432 centres per tile on 3 November and 12,339/12,432 per tile on 5 December. Do not sum overlapping tile denominators. A private point recheck reproduced the November case sample; both December tiles retained a below-50% disturbance classification but differed on provisional versus confirmed confidence. This source-level disagreement is not ground verification. The case disposition remains unchanged pending owner review. Two acquisitions do not establish recurring useful coverage.

## Living Atlas — 19 November 2026

Contabo serves the public Living Atlas homepage and dated Geta pass explorer. The protected demo uses the same design language for its command center, case desk, evidence review and saved-case lineage. Desktop/mobile public rendering and the actual saved synthetic case have been inspected. Read [the current release verification](execution/CURRENT_STATUS.md#living-atlas-release--19-november-2026) for exact source pins and map checks. That entry supersedes older deployment and rendering claims below.

The public coverage counts remain distinct from the protected synthetic case workflow. An operational record-level alert feed, actual owner identity and independently recoverable live storage remain separate launch requirements. The original Windows checkout and private research evidence are preserved.

## Public product guide — 18 November 2026

Read [the public guide](docs/PUBLIC_GUIDE.md) for the visitor journey and current hosted capabilities. The source repository and historical context have public read access at the owner’s request. Runtime credentials and private research evidence remain in protected storage.

New contributors and AI platforms: begin with [AGENTS.md](AGENTS.md),
[PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md), and
[PROJECT_MAP.md](docs/PROJECT_MAP.md). Original inception prompts are archived
under docs/origin/ as historical material, not verified current facts.

**Current hosting and preview (verified 2026-11-13):** Contabo `vmi3711898` serves the protected synthetic preview at pinned source `38881dc79f04de9d21997fe85dea8712ef78e91d`. Its shared tester gate, DEMO API, upload denial, TLS and local SQLite snapshot/restore were checked; the deployed browser rendering and off-host production recovery were not. This is not a live or owner-authenticated production pilot. Keep RDP private and preserve other projects. The old OVH alias `content-engine-vps` is historical. See [deployment context](docs/DEPLOYMENT.md) and [release checks](execution/CURRENT_STATUS.md).

## Purpose

ForestProof is an environmental-intelligence and evidence-workflow platform. Its first operating context is the Aberdare water tower in Kenya. The product does not decide whether activity is illegal. It helps authorized people turn a sourced environmental observation into a reviewable case, documented response, and evidence-backed follow-up.

**Tagline:** From satellite warning to verified protection.

## P0 outcome

The first coherent vertical slice is:

1. Ingest a clearly labelled DEMO observation, or a live observation only when an approved provider is configured.
2. Preserve source, geometry, timestamps, method, quality flags, and processing version.
3. Show it on an Aberdare monitoring map and open its provenance.
4. Create a human-owned investigation case.
5. Attach evidence, record assignment, review, and action, and append an audit event.
6. Record a follow-up outcome with uncertainty.
7. Produce an EvidenceProof dossier.

## Non-negotiable evidence rules

- An environmental observation is not an incident, accusation, legal conclusion, or proof of harm.
- Keep observation, publication, ingestion, investigation, and follow-up timestamps separate.
- Show what is observed, derived, inferred, verified, unknown, and disputed separately.
- Preserve original source metadata and uploaded evidence hashes.
- Never present DEMO records as Kenyan incidents or current environmental statistics.
- Legal context is source-grounded, time-aware, and requires qualified human review for consequential conclusions.
- External escalation requires authorized human approval.

## Current implementation truth

| Area | Status | Meaning |
| --- | --- | --- |
| Application vertical slice | WORKING (local) | The API seeds deterministic observations, creates cases, preserves evidence hashes, gates workflow steps, produces dossiers, and serves the map UI; automated verification is recorded in `execution/CURRENT_STATUS.md`. |
| DEMO mode | WORKING | Synthetic records carry explicit DEMO quality flags and are isolated from live-provider code paths. |
| Live forest-alert provider | QUALIFICATION IN PROGRESS; NOT ACTIVE | NASA OPERA DIST-ALERT-HLS V1 is first to qualify; repeated usable coverage, approved AOI, automated retrieval, operating cost, provenance, production identity/storage and independent recovery are still unverified. RADD and GLAD-L remain alternatives. |
| Legal corpus | PLANNED | No court order or permit is treated as authoritative until an official source and human review are recorded. |
| Outcome Graph | WORKING (P0) | A relational observation → case → action/follow-up graph is exposed; it does not assert environmental causality. |
| Deployment | WORKING (PROTECTED SYNTHETIC PREVIEW ONLY) | Contabo serves pinned release `38881dc` behind HTTPS and shared tester access. Gateway and API upload denial, DEMO health/source labels and a local SQLite restore passed. The deployed browser was not visually inspected. Person-level owner identity, off-host production recovery and a live pilot remain unfinished. OVH and Railway deployment notes are historical. See execution/CURRENT_STATUS.md. |

## Product boundary

ForestProof coordinates evidence and workflow above upstream observation providers. It does not operate a satellite constellation, replace Kenya Forest Service, make legal findings, or claim that alerts prevented deforestation.

## P0 priorities

1. Reliable, timestamped, source-attributed observation ingestion.
2. Defensible evidence and case records.
3. Closed review/action/follow-up loop.
4. Clear DEMO versus LIVE separation.
5. Tests for integrity, geometry, workflow, and access controls.

## Deferred until evidence warrants it

- Predictive disturbance models and automated prioritization beyond transparent heuristics.
- Multi-sensor corroboration claims.
- Offline field synchronization.
- Billing, public portal, integrations, and global expansion.
- Causal claims about water yield, enforcement, or conservation impact.

## Decision record convention

Material design decisions belong in the relevant document under a dated Decision record entry. Implementation status must use one of: WORKING, PARTIAL, PLANNED, BLOCKED, DEFERRED, or DOCUMENTED_NOT_TESTED.
