# Next Actions

## Founder visual walkthrough · 28 December 2026

The candidate now has a five-step visual guide at `http://127.0.0.1:18913/tour` on the owner computer. To try it: (1) open `/welcome` first and say what you think the product does before opening Help; (2) open **Help & tour** and choose **Start the five-step visual tour**; (3) follow Place → Image → Counts → Unknowns → Next, or use **Jump to the December counts**; (4) note which visual or sentence first makes you hesitate, and whether the November examples feel separate from the December study; (5) use Help again from another page to see whether the guide remains easy to find. The tour is skippable and page Help can be reopened. The 18/20 December bar is a count diagram, not a map; the November crops are real but are not the December study images.

The owner-local preview does not mount `/study/geta`, so the tour's final action opens the currently published Geta study on the hosted ForestProof site. That destination is the 24 December release, not this candidate. This is an interface walkthrough, not a new public release. Record misunderstandings and proposed changes before changing data wording. The live 24 December site and existing approval remain unchanged.

## Five-step product momentum plan · 27 December 2026

The active work is recorded in [`docs/FIRST_USER_AND_SOURCE_QUALIFICATION_PLAN_20261227.md`](../docs/FIRST_USER_AND_SOURCE_QUALIFICATION_PLAN_20261227.md). This plan separates the live 24 December public release from the candidate in draft PR #80.

1. **Candidate render gate:** draft [PR #80](https://github.com/thegodmustwin/forestproof/pull/80) is stacked on PR #67. UI/render commit `7b7a55d44b49a4d61fe293bc3895ff10c8434bf7` passed both hosted workflows, including Node 20 web tests, typecheck, build and smoke. The subsequent documentation-only commit `d54e1eb2047921941a63fbe770ad9d0e753bb06f` also passed [Verify ForestProof](https://github.com/thegodmustwin/forestproof/actions/runs/52123771242) and [Raster research checks](https://github.com/thegodmustwin/forestproof/actions/runs/52123771200). A Chromium render at 1440 × 900, 390 × 844 and 320 × 900 fixed a contrast failure, reduced the mobile Help intro by 67 px and confirmed the six-step guide opens without horizontal overflow. All eight public routes showed Help at 390 px. The local preview lacks source-state files, so `/visibility` is unavailable and `/study/geta` is not present; this does not test provider health. The protected Next.js Page guide still needs rendered review, though its build and smoke passed in hosted CI. This is a reviewable candidate—not the production site.
2. **Founder self-test:** when ready, use the first-user worksheet at the candidate preview `http://127.0.0.1:18913/welcome`, not the deployed 24 December site. This preview runs on this computer and has no rolling report fixture; start at Welcome, do not open the plan first, and record what you thought the product did before using Help. A founder self-test is diagnostic, not novice-user proof. The public draft PR contains source and CI, not a public running preview.
3. **Evidence-led UX iteration:** fix repeated task failures and any false beliefs about live data, forest loss, real case records, legal findings, or external actions. Keep speculative structural changes as hypotheses until tested.
4. **Practitioner sessions:** prepare five or six consented sessions with one repeat task and no sensitive evidence. No prospective user or partner has been contacted as part of this work.
5. **Source qualification:** reconcile exact product/version, useful area/time coverage, rights, API access, recurring cost, update/failure behavior, validation labels, and independent recovery. Keep any live alert path disabled until those gates pass.

**Immediate sequence:** complete the owner’s uncoached candidate walkthrough; record what the page seemed to mean before Help, the first tap, one interpretation of the coverage count, and the exact point of confusion. Use those notes to decide whether to change the interface. Then visually review the protected Page guide and plan consented practitioner sessions. Keep the public 24 December release unchanged until the separate release decision. Do not treat a successful one-off provider check as a launch gate pass.

## First-visit teaching layer · 26 December 2026

1. The current local candidate preview is at `http://127.0.0.1:18913/welcome` while its loopback server is running. Start at Welcome. Before clicking **Help & tour**, write one sentence about what you think ForestProof does. Then open Help, skip/close it, reopen it, and go to `http://127.0.0.1:18913/tour` for the **Observation walkthrough**. The walkthrough is read-only and its dated counts come from the fixed December study. The local preview has no rolling report or dated-study file, so `/visibility` and `/study/geta` can honestly appear unavailable.
2. Do not use the protected app as the first test yet: its Page guide is in the candidate source, but the local app build is blocked before type checking by the missing `maplibre-gl` package. The protected records are synthetic in any case; the preview must not be described as live cases.
3. After using the public tour, explain in your own words: what the real published observations say, what the coverage count counts, why some places are unassessed, what the data cannot prove, and what you would do next. Record the first point where you hesitated or guessed and the exact word/control that caused it. Do not read this plan until after the initial route; it can cue your answers.
4. Fix repeated misunderstandings before inviting other people. Then, if the owner considers the journey ready, run consented, uncoached phone sessions with fresh visitors and keep results separate from this owner review and the unchanged public release baseline.
5. Review the candidate as a separate release decision. The public 24 December release remains in place; the candidate is not merged or deployed.

## Geta comprehension review · 25 December 2026

1. Use the [published welcome page](https://vmi3711898.contaboserver.net/welcome) for six individual phone sessions on the unchanged live site. Ask each person for consent to record anonymous results. Use the same prompts, time the first unaided route to the study, and record the first tap, detours, hints and exact misunderstandings. Technical checks on the local candidate are complete; do not silently substitute it for the live version in this baseline.
2. Check whether each visitor can explain the Southwest trade-off, distinguish 4.0% shared coverage from 28.6% on 20 December alone, and explain North's zero shared points. Ask what blue and stripes mean. Record guesses about tree loss or alerts.
3. Review the six baseline sessions. If the candidate still needs comparison, repeat with fresh visitors using the locally qualified candidate and label those results separately. Aim for at least five of six unaided successes per task, including reaching the study within 45 seconds, and zero claims of confirmed forest loss or live alerts. These are usability targets, not observed results.
4. Keep the approval review due before **24 March 2027 at 06:12:33 EAT**. Any new deployment requires a separate decision. Keep the exact source, private recovery materials and user notes in their respective storage locations.

## After publication · 24 December 2026

1. Open the public [Geta study](https://vmi3711898.contaboserver.net/study/geta) on a physical phone. Check whether a first-time visitor can explain why Southwest has more shared coverage on 13–18 December yet that comparison ends earlier. Keep reports of a display problem separate from claims about the ground.
2. Review continued publication, attribution, corrections and retention of public and private copies with the owner before 24 March 2027 at 03:12:33 UTC. The current grant expires then. With no renewal, verify that the study is unavailable, entry links disappear and the separate rolling report remains readable. Do not automatically delete backups.
3. Check access to the saved key and recovery instructions from a second trusted device. Keep key custody separate from the VPS.
4. Use the [Geta study checklist](../docs/GETA_DATED_STUDY.md) to plan any separately authorized measurement of reliability and voluntary reuse. No new polling, alerting or provider subscription was enabled.

## Current priority — PR #67 release stabilization — 11 December 2026

1. Treat draft [PR #67](https://github.com/thegodmustwin/forestproof/pull/67) as the single integration review target for PR #65 followed by PR #66. Candidate `d9c132f` includes clearer public scope, exact-version payload-digest validation and the synthetic-only desktop/mobile archive-navigation smoke; forty focused local tests and both hosted workflows passed. The candidate is ready for owner review. Merge and deployment remain separate owner-authorized actions.
2. Inspect a bounded set of C1 pixels with a reproducible raster environment; the current 4 KiB reads validate file signatures only. Preserve the default install path and do not add large dependencies without need.
3. Resolve the source-policy ambiguity: C1's live STAC metadata says `proprietary`, its license link points to the Copernicus notice, and the current Element84 collection notes label the C1 public-dataset mapping `tbd`. Decide an exact collection and source/area retention/publication policy only after this is reconciled. Do not switch the existing legacy adapter silently.
4. Repeat the bounded refresh on the intended host to measure catalog and asset failures, retries, host transfer/CPU/storage use, and stale behavior. Current measurements came from the Windows workstation and do not estimate Contabo cost.
5. Only after owner approval, ingest a small genuine sample into Environmental Memory, replay it to prove no duplicate records and exact-version retrieval, publish only the allowlisted projection, and independently restore the ledger plus permitted source receipt.
6. Keep the disturbance-alert pilot separate: qualify native eligibility, repeat useful alert records, access/quota/cost, attribution and reuse for an approved operating area; then complete owner authentication, isolated LIVE storage and the real review→response→follow-up→dossier loop.

**Current release boundary:** the existing public research preview can be shared with its research limits. A cumulative genuine archive is not active. A live public forest-monitoring product and owner-only live pilot are not ready.

## Previous product and launch checkpoint — 10 December 2026 (superseded)

At the 10 December checkpoint, the `codex/forestproof-explore` candidate connected the public research journey and included a fail-closed optional archive reader. That work is now integrated into PR #67 with the subsequent PR #65 → #66 merge and the review fixes recorded above. `FORESTPROOF_PUBLIC_CATALOG_PATH` remains unset by default; tests use temporary synthetic projections only. No production policy, real archive or live source is active. The rolling one-to-three-pass report and hosted site are unchanged. No paid service, secret, deployment or public data release was activated.

The 10 December [source-rights and access review](../docs/ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md) finds a strong general basis in Copernicus terms for lawful public communication of derived Sentinel-2 measurements with the prescribed attribution. It also records that Earth Search's API is best-effort, the AWS registry reports historical backfill paused, and ForestProof's actual bandwidth/compute costs and repeat access remain unmeasured. This is a rights assessment, not the owner-approved production policy.

**Planned sequence at the 10 December checkpoint (superseded):** review and combine the separate draft PRs, keep the real archive disabled while measuring bounded retrieval, then consider an owner-approved source/area policy and small genuine sample only after rights, utility and operating cost are established. Separately qualify a record-level disturbance feed and operating area, then complete production owner identity, isolated live storage, one genuine observation through review/action/follow-up/dossier, and independently controlled recovery. The current release and source actions are listed at the top of this file.

The live public launch remains governed by the [7 December launch checkpoint](LAUNCH_CHECKPOINT_20261207.md). The operational gates remain: source eligibility over a clearly described area; repeat usable observations; costs, quota, attribution and reuse; production owner identity and isolated live storage; one approved genuine record through human review and follow-up; and independent restore of its dossier and permitted receipt. A source key, source footprints, synthetic test records, or public visibility page do not satisfy those gates.

## Current priority sequence — 8 December 2026

The [8 December launch checkpoint](LAUNCH_CHECKPOINT_20261208.md) records the completed local recovery test and read-only Contabo audit. Keep the private owner-review database separate from the shared synthetic preview database; do not copy it into that volume.

1. Extend NASA HLS qualification across more acquisition dates, including low-visibility passes, and define a minimum useful coverage/revisit rule for an honestly described pilot area.
2. Resolve source reuse, attribution, retrieval, freshness, and operating-cost gates before activating any feed. Keep RADD and GLAD-L as alternatives under the same criteria; do not use the GNW key until its API cost/quota and terms are established.
3. Build the smallest source-neutral LIVE path only after source and area qualification: bounded restart-safe ingestion, immutable receipts, replay/no-duplicate handling, stale/unavailable states, person-level owner identity, and a separate durable LIVE store.
4. Verify the owner's recovery credential on an independent device and plan an independent restore of the future LIVE ledger and permitted source receipt.
5. Accept an owner-only live pilot only after one permitted real observation completes review, action, dated follow-up, dossier export, and recovery. Approve a public live projection only after those gates pass.

The public educational research preview is shareable; live monitoring is not ready. The detailed 7 December research evidence below remains useful, while its owner-review-pending statement is superseded by the 8 December checkpoint.

## Current priority sequence — 7 December 2026

The [launch checkpoint](LAUNCH_CHECKPOINT_20261207.md) is the current factual handoff. The public preview is available, but the real-data launch gates remain open. Move through these gates in order:

1. **Extend source-data qualification across dates.** The owner now has the four DIST-HLS layers and matching HLS Fmask for both tiles on 3 November and 5 December. The offline checker accepted each tile/date set. The conservative HLS screen passed 237 of 12,432 centres per tile on 3 November and 12,339 of 12,432 per tile on 5 December. Keep native tile counts separate; the checker does not deduplicate a mosaic. Select more distinct CMR-listed acquisitions, including low-visibility passes, with matching Fmask; then measure quality per date and publication lag. Keep pixel-level output private.
2. **Set the pilot geography and acceptance rule.** The current rectangle is a provisional research AOI. Define an owner-chosen, honestly described operating area and a minimum useful revisit/usable-coverage threshold before reviewing the next acquisition sequence. Do not claim official Geta boundary status without reusable authoritative geometry.
3. **Keep NASA DIST-HLS first for qualification, not activation.** CC BY 4.0 and no listed source subscription are documented; preserve the product citation and modified-Copernicus notice. Measure Contabo download, compute, storage and serving costs, and maintain the documented RADD/GLAD-L fallback decision. Do not incur a new recurring charge.
4. **Implement the smallest source-neutral live vertical slice once gates 1–3 pass.** Add scheduled, bounded, restart-safe ingestion; immutable source receipts and replay/no-duplicate behavior; an isolated LIVE store; person-level owner authentication; and explicit stale/unavailable states. Keep DEMO data separate and LIVE fail-closed.
5. **Complete operational recovery and the genuine case loop.** Remove the temporary plaintext restore after verifying the encrypted source remains intact; verify Bitwarden recovery from a separate device; process one permitted real observation through owner review, action and dated follow-up; then restore the ledger and allowed source receipt/evidence from independently controlled storage.
6. **Only then approve a bounded public live projection.** Publish the minimum permitted, attributed fields, protect private case routes, verify freshness and failure states, and test first-user comprehension. The educational preview is shareable today; the live monitoring service is not ready.

The 7 December CMR query listed 24 HLS footprints on 12 dates over the provisional rectangle. Local checks now cover both tiles on 3 November and 5 December with matching Fmask. The November scene passed the conservative HLS quality screen at a much lower rate than December; this is only two acquisitions and per-tile counts are not a deduplicated area total. A private follow-up also reproduced the original FP-RESEARCH-001 sample and checked it on both December tiles. The tiles disagree on source confidence; the point result remains private and awaits the owner's next recorded review. More dates are required to assess repeated coverage. The checker now labels Fmask aerosol code 1 as low; its screening rule is unchanged. No GNW alert rows were queried. The RADD API key remains unused while service cost/quota and intended-use conditions are not fully established.
The official Kenya NFMS-FIP page lists a boundary map, but its terms of use say publication awaits KFS approval. For continued no-permission research, use the existing owner-defined envelope only as a provisional research AOI and do not present it as an official forest boundary.

Do not redeploy the public app simply to align code: the current public runtime and GitHub `main` differ only in workflow, documentation and backup-tool files, not public application code. Do not describe the visibility report as a live alert feed or the provisional research rectangle as an official forest boundary.

The [25 November direct GLAD-L observation-date check](../docs/GLAD_OBSERVATION_DATE_20261125.md) shows some recent clear observations in the provisional research rectangle. Continue qualifying native alert eligibility, repeated availability, service cost, rights and an authorized operating area; do not treat observation dates as disturbance alerts or RADD eligibility.

Review and test the encrypted owner-review backup candidate, then privately establish owner-held recovery credentials, durable protected off-device storage and a fresh restore from the retrieved object. Verify separate original source imagery and independent access to the backup host. Fixture tests and ephemeral restores do not establish disaster recovery.

## After the genuine cross-device restore rehearsal — 25 November 2026

The actual historical review, original receipt and reconstructed dossier were restored and verified on Contabo in temporary memory-only storage. This proves the transfer/restore path for that snapshot, but no durable backup or independently held recovery key was retained, and the ten source raster files were not part of the exercise. Set up an owner-controlled encrypted backup outside the application host, independently accessible recovery credentials, and a restore test of both the review and separate raster archive. Continue native source/area eligibility, exact service costs and reuse checks before live ingestion; the public research area remains provisional.

## Owner pilot and practitioner validation — 25 November 2026

Use [the pilot qualification checkpoint](../docs/PILOT_QUALIFICATION_20261125.md) to establish actual source and area eligibility, applicable costs and reuse, person-level identity, separate live storage and independent restoration of the genuine owner review and source receipt. The saved historical review shown by the owner is not a qualified live feed. Use [the practitioner validation kit](../docs/PRACTITIONER_VALIDATION_KIT.md) to run consented first-use tasks and interviews when the owner selects participants. Targets are not achieved outcomes. Keep private notes and evidence out of Git and do not send invitations without explicit direction.

The actual saved historical review and existing backup were verified to match on the laptop, including receipt bytes and follow-up. Next prove recovery on an independently accessible device or storage destination with an owner-controlled recovery method; do not treat the same-device copy as independent recovery.

## After Discovery release — 25 November 2026

Gather first-user feedback on finding an observation, understanding its limits and comparing the historical images. Expand deterministic query interpretation, stable typed indexing, accessible side-by-side comparison and the unified evidence inspector only after matching each to real records and permissions. The current public search is not a general natural-language or protected-case search. Continue qualifying one legitimate operating area and source, production owner identity, isolated live storage and independent recovery of the genuine review in parallel.

## Discovery release candidate — 25 November 2026

Complete code review, clean-environment CI, desktop/mobile and failure-state checks before considering the public candidate for deployment. Verify the current Contabo release and exact allowlists, preserve the report state and other services, and retain rollback. Discovery currently covers a small public curated set; coordinate search, natural-language interpretation, protected case search and a universal evidence inspector remain future work. Continue area/source qualification and real owner-case recovery independently.

## After the geographic release — 20 November 2026

The public planet → place → selected observation journey is installed on Contabo. Use the newest CURRENT_STATUS entry for exact source and verification. Obtain first-user feedback on finding Geta, choosing a date, distinguishing coverage from change and tracing a fictional decision into its dossier.

The next design phase is deeper comparison and magnification of compatible, correctly dated source imagery in the observation laboratory. The guide already includes a capability register; keep it accurate as work proceeds. Refine the protected workspace only against real review tasks. The larger Living Atlas brief remains a staged direction, not a claim that every phase is implemented.

The operational launch milestone remains one qualified area/feed with useful repeat observations and confirmed access/reuse costs, person-level owner identity, isolated live storage and independent recovery of the genuine review and source receipt. The public atlas, historical optical coverage and fictional exports do not satisfy those gates.


## After the connected workbench — 20 November 2026

Try the public explorer's grid/date selection, read the matching image and coverage together, then complete the fictional walkthrough and download its labelled example dossier. Collect feedback on comprehension and the review task. For the operational pilot, continue the existing source/area qualification, person-level owner identity and independent genuine-case recovery gates. Exporting a fictional example does not establish signed real evidence.


## After the first-visit clarification — 20 November 2026

Use the homepage's real observation example and numbered See → Understand → Review path for first-time feedback. Keep its historical examples separate from refreshed coverage and its fictional review separate from private saved cases. The next functional launch milestone remains qualified source/area access, person-level owner review and independent recovery; this interface change does not activate a forest-alert feed.


## After the Living Atlas release

The public homepage/pass explorer and protected review workspace are deployed. Desktop/mobile pass selection, no-JavaScript reading, real terrain activation/return, map persistence, source-failure fallback and saved-case lineage were checked. The current release record contains the exact pins and safety checks. Share the public experience for feedback, then continue source qualification and real owner/recovery work under the existing launch milestones. Further UI polish does not replace those requirements.

## Use the public project guide

Share the homepage, repository root and docs/PUBLIC_GUIDE.md as the starting point for visitors and AI readers. Preserve dated claims and verify the running release separately from GitHub main. The remaining record-level alert milestone requires qualified area/source access, owner identity and independent real-case recovery.

## After the public homepage

Share the public homepage under the temporary Contabo hostname. When the owner registers a domain, prepare its DNS and Caddy mapping and verify HTTPS and public/private routing before sharing the new URL. Continue alert qualification in its own milestone.

## Extend the Kenyan radar validation

The [Mount Kenya backtest](../docs/DIRECT_SOURCE_EVALUATION.md#mount-kenya-fire-backtest---2026-11-17) verified a reproducible local comparison and showed limited recall for the simple dual-band rule. Keep the first fire outcome in the record and use a separate documented canopy disturbance to evaluate any revised method. Sample multiple stable periods and vegetation types before considering a public threshold. Measure CPU and storage on a bounded window before any full-tile Contabo experiment. Source cadence, an approved pilot area and a recoverable private workflow remain publication gates.

## Advance the alert launch gates

The [private alert preview](../tools/alert_publication/README.md) is ready for integration after source and owner review. The [paired GLAD-L archive comparison](../docs/DIRECT_SOURCE_EVALUATION.md#paired-glad-l-archive-checks--2026-11-15) verified bounded repeatable reads and historical records. Establish current usable coverage, authorized access and exact publication rights before choosing GLAD-L or RADD. Complete FP-RESEARCH-001 in the existing local owner review and test an independent recovery of the actual signed-in decision. The public visibility release is independent of these checkpoints.

## Open the genuine historical case review

The [local owner review](../tools/owner_review/README.md) is ready to record an explicit disposition and follow-up for FP-RESEARCH-001. Finish the owner sign-in privately, then preserve and restore the real review ledger using a protected copy. Continue source qualification independently. WUR's Earth Engine collection exposes the native `forest_baseline` layer. Definitive pilot eligibility needs a bounded sample of an agreed area through a project authorized for the intended use. The catalogue lookup alone has not established eligibility or access costs. [WUR dataset and access guidance](https://www.wur.nl/en/research/products-services/radd-forest-disturbance-alert)


## After the public visibility release — 2026-11-15

The approved [Geta visibility page](https://vmi3711898.contaboserver.net/visibility) and twice-daily checks are running on Contabo. Use the [release runbook](../infrastructure/deployment/sentinel-visibility/README.md) for status and rollback. The next pilot milestone is one genuine disturbance record in a geographically eligible area, with verified provider access and rights, a named owner review and follow-up, and a reproducible restore of the receipt and dossier. Continue native RADD eligibility and access checks. Keep the historical FP-RESEARCH-001 disposition independent of visibility publication.

## Owner pilot and publication gates — 2026-11-15

The [separate staging worker](../tools/source_status/README.md#isolated-staging) can verify a source refresh, detect an unchanged generation, and distinguish stale, failed and unavailable data. The threshold applies to the check age. The raster's local observation date remains independent. Verify publishable geography and rights for the exact aggregate layer before any public exposure, and set the recurring refresh interval during deployment.

The November 15 source review found no new GLAD-L date generation and no later NASA DIST-HLS or HLS entries for the provisional rectangle. Copernicus Sentinel-2 L2A listed new footprints on November 8, 10 and 13. Coverage on the ground and a verified record-level disturbance feed remain open. Qualify the exact feed and area before enabling a scheduled alert import. Keep FP-RESEARCH-001's genuine historical observation, recovery record, and pending owner sign-off distinct from the live workflow.

## Source-status publication — 2026-11-14

Use the [standalone source-status preview](../tools/source_status/README.md) to check the wording and experience. Before a public release, select a publishable area and verify source rights for the aggregate metrics. Prove a recurring refresh and an explicit stale state. In parallel, qualify a record-level source and run one approved owner case through review, follow-up and recoverable storage; publish only reviewed records that are authorized for public use.

## Recurring source qualification for public launch — 2026-11-14

Recheck GLAD-L on the next distinct published generation and qualify its alert eligibility separately. RADD remains a candidate for places explicitly covered by its native baseline. A zoom-14 map check is sparse across the provisional rectangle, and raw radar footprints cannot establish RADD processing. Obtain an authorized native coverage clip and check the documented Boolean baseline against its values, then select an approved monitoring area with a source that can serve it. Build the public read view from separately published, approved data with upstream update time, useful local observation age, gaps and attribution visible. Establish repeatable acquisition, usage rights, budget and a private review path before publishing real disturbance records. [Source checks](../docs/DIRECT_SOURCE_EVALUATION.md#radd-baseline-and-radar-acquisitions--2026-11-14)


## First genuine research case follow-up — 2026-11-14

Record the owner's decision on FP-RESEARCH-001 separately from the technical recommendation. Check the same location when a later quality-assessed acquisition is available. Keep the original bytes and case history immutable, then version and back up the updated review separately. The [research recovery](CURRENT_STATUS.md#first-genuine-research-case-and-restore--2026-11-14) was demonstrated with the existing laptop and Contabo archive. Before relying on recovery after device loss, arrange an owner-controlled portable recovery key and test it on an independent machine. Live feed access and cadence, operating area, authenticated runtime and production storage still need verification.

The synthetic-only receipt rehearsal exercises replay and a restored dossier. For an actual private historical workflow, first match an immutable manifest to the existing verified archive and raster-inspection output under approved retention terms. Then use a person-level owner identity, preserve the owner's disposition separately from the receipt, and verify a private off-device restore. Repeatable source access and an approved geography remain separate requirements for scheduled live operation.

## Private pilot acceptance — 2026-11-14

The [owner case rehearsal](../docs/PRIVATE_RADD_INBOX.md#owner-case-rehearsal) passed with synthetic input and local restores. Use the same acceptance path for the next tranche of runtime work: one authenticated owner, one source-cleared observation linked to its original receipt, review and documented follow-up, a reproducible dossier, and a restore from an off-host backup of both the observation and case records. The built-in synthetic receipt is now resolved by the runtime API. Use one approved real record to qualify the equivalent private path once the source, geography and storage checks pass. Preserve its source date, receipt time and quality limits through review and export.

The [NASA quality check](../docs/NASA_DIST_SAMPLE_20261112.md#nasa-quality-results-for-november-3) is complete for November 3. The product assessed 5.8% of centres on that date and 1.9% of centres also passed ForestProof's conservative quality screen. Use consecutive acquisitions to estimate usable coverage and delivery lag if evaluating NASA for the pilot.

## Private pilot import handoff — 2026-11-14

Rehearse with the [private RADD inbox](../docs/PRIVATE_RADD_INBOX.md) while verifying local eligibility and terms. Wire a verified source through scheduled receipt handling and authenticated case review before enabling LIVE. Run the restore from a protected off-host backup and confirm a genuine record's case export matches after recovery. Keep alternative sources in consideration as long as RADD coverage or access is uncertain.

## After verified Contabo preview release — 2026-11-13

The protected synthetic preview now serves pinned source `38881dc79f04de9d21997fe85dea8712ef78e91d` on Contabo. Use `execution/CURRENT_STATUS.md` for the verified TLS, gateway/API denial, demo database restore, and host-service checks. The preview still uses shared tester access and synthetic data; do not collect real evidence or personal data. Review `docs/PREVIEW_UPLOAD_GUARD.md` before a future deployment and keep uploads denied at both gateway and API boundaries.

The highest-priority real pilot work is person-level owner authentication, separate protected LIVE storage with tested off-host recovery, and one legally usable record-level feed with verified terms, cost/quota, provenance, geography, quality and freshness. Continue offline contract and workflow tests while these inputs are checked. Keep LIVE fail-closed. Before any future preview release, compare GitHub main with the deployed commit and repeat targeted staging, database restore and access/service checks. The deployed site's browser rendering is still unverified; inspect the actual authenticated desktop and mobile workflow when feasible without exposing credentials.


## Next NASA quality check — 2026-11-14

Use a consecutive window of matched Landsat and Sentinel-2 acquisitions over the fixed provisional rectangle. Measure the fraction of locations assessed at least once, gaps between valid assessments, and publication lag. Compare the provider's last-assessed dates with the stricter ForestProof screen. Handle overlapping tiles as one observation of the area per acquisition and retain missing inputs and dates. Set an operational target only after geography and intended-use terms are verified. Continue RADD coverage and access qualification independently.

## Reproducible NASA research — 2026-11-13

Use `tools/nasa_dist_research/` only for isolated, explicitly bounded local research. Verify cloud/quality layers, neighboring tiles, data rights and operational area before considering any provider integration. Never interpret source disturbance status as proof of forest loss or legality.

## Source context follow-up — 2026-11-12

The demo observation detail exposes validated optional provenance. Future live adapters must independently implement and verify source-specific semantics, access and storage before enabling any real-data path; do not promote fixture metadata into live evidence.


## NASA science sample follow-up — 2026-11-12

Review the bounded status-layer findings in `docs/NASA_DIST_SAMPLE_20261112.md`; verify additional overlapping tiles, quality/cloud and date semantics, source terms and an authorized geography before considering integration. Keep LIVE disabled and demo/real storage separate until identity, storage, recovery and source gates are met.

## Direct-source evaluation — 2026-11-12

Review `docs/DIRECT_SOURCE_EVALUATION.md`, verify GLAD-L product-specific reuse conditions and build on the owner-downloaded Earthdata sample and verify further science pixels. Keep LIVE disabled until source, area, owner auth, storage and recovery gates are met.

## Data-source independence research — 2026-11-12

Review `docs/GNW_INDEPENDENCE_RESEARCH.md` and compare a bounded direct-source candidate with the GNW route after access, rights, costs, coverage and geography are verified. Keep source decisions and LIVE disabled until the existing gates are met.


**GNW account update (2026-11-11):** The owner supplied a screenshot of the laptop setup reporting successful creation and Windows CurrentUser DPAPI-protected storage of an API key, after successful email/password authentication and a zero-item existing-key check. The reviewed helper is designed to read back and verify its encrypted file before reporting success. A subsequent nonsecret metadata check independently confirmed that the protected file exists and the pending marker is absent; the key itself and live-record access were not independently tested. The protected file is `%LOCALAPPDATA%\ForestProof\gnw-api-key.secure.txt` on that Windows account. It is not automatically available to Codex Cloud or Contabo. Never put the key, its file, passwords or tokens in chat, Git, logs or screenshots. No alert-record query or feed activation was made. API price, quota, applicable terms, attribution, retention, source coverage and real feed access remain unverified; no paid subscription is authorized.

## Demo recovery candidate — 2026-11-11

Review `docs/DEMO_SQLITE_RECOVERY.md` and the synthetic test results. Before depending on recovery for a real pilot, separately design and test encrypted off-host database and evidence backup, retention, access controls, integrity, operational restores and reconciliation with the private OVH archive. No private archive was accessed by this candidate.

Start with the code-verified [launch strategy](../docs/LAUNCH_STRATEGY.md), assessed on 2026-11-06. Prioritize the real-data backend/UI and private persistence/restore while source access is resolved; a key alone cannot activate the current synthetic implementation. Inventory the new Contabo host and verify any backup transfer before planning a preview update. For UI review, begin with monitoring/source detail and the case workspace rather than another homepage redesign.

## Private recovery context — 2026-11-10

**Owner-provided recovery context (2026-11-10):** Another chat reported a private laptop archive `C:\Users\Owner\Documents\OVH-Rescue-2026-10-30\forestproof-rescue-2026-11-01.tar.gz`, plus an older 2026-10-30 copy in the same folder. The 2026-11-01 archive reportedly contains the old synthetic preview's website/API files, deployment configuration, a SQLite snapshot, and private preview credentials/configuration. At creation the database reportedly passed an integrity check and the transferred archive matched the OVH copy. This is historical reported evidence; this session has not inspected the archive, independently rechecked integrity, or tested a restore. It cannot contain changes made after 2026-11-01. The separate PostgreSQL volume's project ownership is unknown; do not associate it with ForestProof without evidence. The old OVH preview was reported running when checked on 2026-11-01; its present status is unknown. ForestProof has not yet been transferred to Contabo.

Keep the archive and all credentials private and out of GitHub, chat, logs, and shared environments. This is recovery context, not permission to restore, deploy, or replace newer work. The GitHub `main` source and ongoing Cloud development must be preserved: if recovery is later authorized, inventory the archive safely in isolation, compare versions and configuration with current `main`, reconcile only needed data/configuration without overwriting newer code or existing services, then verify a private restore and database integrity before relying on it. Never execute archived scripts or trust old credentials by default; identify the PostgreSQL volume separately before any use. Cloud cannot assume it has the laptop archive or SSH key.

## Current host handoff — 2026-11-10

**Current hosting update (2026-11-10):** The owner has selected Contabo `vmi3711898` (Ubuntu 24.04.5 LTS verified by read-only SSH) for next-stage hosting. A read-only SSH test using the laptop's existing key and strict host-key checking reached `vmi3711898` on 2026-11-10. This confirms laptop connectivity, not Codex Cloud access or deployment readiness. The owner reports the private ForestProof backup is on the laptop; transfer to Contabo has not been completed or verified. `content-engine-vps` names the old OVH server, not Contabo. A read-only listener check found RDP on loopback; keep it private over the existing SSH tunnel and preserve existing services, projects and recovery access. Do not reinstall the server. Cloud tasks must not assume access to Windows files or SSH keys; arrange a separately configured secure connection if needed. Never put passwords, passphrases or private keys in chat or Git.

1. On the laptop only, read `D:\content-engine\docs\CONTABO_AGENT_HANDOFF.md` and use its verified connection approach. In Cloud, request a separately configured secure connection only if access is needed; never request credentials in chat.
2. Inspect host identity, occupied ports, running services, firewall, storage and existing project ownership read-only before choosing paths or making changes. Keep SSH and tunnel-only RDP usable; do not reinstall or stop other projects.
3. Identify the private laptop backup without exposing its contents or credentials, then plan a safe, conflict-free transfer and a restore verification before claiming Contabo has the project or recoverable data.
4. Continue live-feed, access-control, storage and UI work independently; do not claim a live service or deployment without verification.

Older OVH-specific tasks below are historical unless explicitly updated.

## Immediate: define a credible first pilot

The owner authenticated to My GNW and the laptop setup helper reported protected API key creation on 2026-11-11. Verify applicable real-feed access, quota, price and terms without collecting credentials in chat. Continue a screen-by-screen review of the synthetic preview while the live pilot gates below are completed.

1. Complete the initial release for one authenticated owner. The synthetic `owner_demo` candidate now authenticates the web service to the API and uses server-derived owner audit labels, but it still relies on the separate owner gateway for human authentication. Verify deployment topology, credentials, rate limiting, person-level identity and storage before real use; defer multi-organization onboarding.
   The synthetic web case queue, action and follow-up workflow now uses persisted API records and has a browser-level test; continue from this implementation rather than assuming the demo fixtures are saved cases.
2. Use `data/areas/geta-pfmp-research-envelope.geojson` now for engineering dry-runs and coarse coverage research. It is a PFMP-text-derived bounding rectangle, not the Geta forest boundary and not approved for LIVE alert filtering.
3. After exact terms/cost, area use, attribution, retention, account and coverage are established, verify a permitted bounded response against the standalone default-deny RADD research transport and parser. Its SQL, HTTP behavior and caller attestations are candidates, not evidence of operational authorization. Preserve cell provenance; treat any ForestProof grouping as a derived cluster, never a provider alert ID.
4. Follow up on the owner-supplied Global Nature Watch general terms: verify the linked API attribution requirements, dataset-specific conditions, cost, account access, rate limits, local coverage, and retention before making an alert-record query. The original terms page and linked attribution requirements were subsequently read on 2026-10-28; applicability to this exact API integration still needs clarification. Do not infer $0 from CC BY 4.0. A bounded, opt-in Copernicus Sentinel scene lookup now works locally without a paid account, but scenes are context rather than validated detections and do not satisfy the live-alert pilot requirement.
5. Obtain the official KFS GIS geometry and reuse conditions when available, without making a response a prerequisite for an honestly labeled wider-area owner pilot. Before any provisional pilot use, verify the region's assumptions, lawful use and source coverage; never claim its rectangle establishes Geta Forest membership. Check official replacement geometry for CRS, topology, area against the 21,644.37 ha PFMP figure, source/version, and use permission.
6. Keep LIVE disabled and fail closed until source terms/cost, AOI permissions, credentials, response shape, persistence, and health checks pass. Then exercise the owner-only observation-to-case-to-follow-up flow against real source data.

## Storage isolation follow-up — 2026-11-12

See `docs/DISABLED_MODE_STORAGE_GUARD.md`. Design a separately configured LIVE store, real identity controls, migrations, private off-host backups and an operational restore test before enabling LIVE. This disabled-mode guard does not classify or secure data in an explicitly configured DEMO database.

## Before pilot or deployment

- Implement authenticated identity, server-side role/tenant checks, protected object storage, upload scanning, retention, rate limits, monitoring, and tested backup/restore before real evidence.
- Continue development in the working Cloud task while available, preserving work in source control; fresh-task restoration is not verified. The failed environment publication is not a Contabo hosting prerequisite.
- On Contabo, audit occupied ports and services, firewall, backups, DNS/domain/TLS, runtime and operating cost before deployment. Direct access from Cloud and GitHub authentication on the VPS are unverified; do not request passwords or private keys in chat.
- Choose and document a deployment method only after the Contabo inventory and production controls are understood. Railway is not the current choice.
- Obtain practitioner feedback and one design partner before expanding billing, enterprise features, or predictive ML.
- Get explicit current approval before recurring paid services, public deployment, external outreach, notifications, or legally consequential communication.


## Historical 2026-10-28 immediate pilot work — OVH

The section below preserves the original plan and OVH inventory as history. It is not authorization or an instruction to deploy on OVH; see the Contabo handoff above. Apply any still-relevant general security or live-feed gates independently to Contabo after verifying its current conditions.

1. Recheck the read-only VPS inventory immediately before deployment; SSH access and the initial listener, firewall and container inventory were verified on 2026-10-28. Keep remote desktop and existing services available.
2. Implement and verify owner-only authentication and a private API boundary, production storage and a restore-tested off-host backup plan. The existing DEMO path is not suitable for real evidence.
3. Verify RADD's actual coverage over a lawfully reusable area, provider account/access, API pricing and quota, exact attribution and retention, then test a bounded response before wiring a live adapter. The provisional rectangle remains research-only.
   Public catalog metadata on 2026-10-29 returned an older content date for the `latest` alias than for another listed release; recheck and resolve freshness and version choice instead of assuming the alias is newest.
4. Integrate release comparisons only after the actual response and completeness semantics are established; missing rows alone are not retractions.
5. Keep the existing VPS and recurring costs unchanged until the host audit and any new cost approval are complete. Codex Cloud publishing is not a prerequisite for OVH.

Before exposure, verify the exact supported web release and committed lockfile through CI, review dependency advisories, and exercise the intended owner workflow.

Use a currently supported Node.js runtime for an OVH deployment; Node 20 remains a compatibility check only. A headless browser check covers synthetic markers and stubbed tiles; verify the intended owner's browser and permitted provider tiles before deployment.

The owner supplied a read-only VPS screenshot on 2026-10-28: inspect Docker containers, firewall, backup status, DNS/TLS and authentication before deployment. Preserve SSH and loopback xrdp.


The verified read-only VPS inventory found UFW active with only an SSH rule, no containers listed at that moment, and no Node/npm in PATH. Recheck before installation; preserve SSH, xrdp, Docker and firewall rules. Verify a real backup/restore and domain/TLS before deployment. The API dependency upgrade and audit must pass before any exposure.

Validate the offline GFW envelope parser against a permitted, bounded RADD response only after API pricing, terms, account access and a suitable research area are established. Keep the provider disabled until the remaining pilot gates pass.

The owner-only SSH-tunnel gateway candidate passed isolated runner checks in run 40625015460. Before installing or starting it on OVH, plan host-specific ports, private secrets, API binding and recovery, and test the full owner workflow.


## Historical 2026-10-28 friends-and-family test — OVH

This was the original OVH preview plan, retained as history. Do not perform its host-specific instructions on OVH or assume the preview exists on Contabo.

Verify the synthetic preview's localhost health and full user flow, then configure and verify password-protected HTTPS on the OVH hostname without changing existing SSH or remote desktop. Clearly distinguish it from the requested live pilot. Record the actual deployment result, URL, limitations and recovery instructions if and only if verified. Confirm feed access, terms, price and area coverage separately; do not represent the Geta research envelope as an official boundary.


## Historical deployed preview follow-up — OVH

This follow-up concerned the earlier OVH preview. Its password location and deployment state must not be assumed to apply to Contabo.

Ask the owner to privately retrieve the test password from the VPS and share it only with intended testers. Confirm their browser map and navigation; never collect real evidence or personal data in this shared synthetic database. Continue verified live-source access, cost and coverage work, authorized boundary, production storage and backups, identity and audit controls; do not claim the preview satisfies those gates. Preserve the existing VPS services and document any subsequent firewall or service changes.


## Historical 2026-11-05 design and source-cost follow-up

The OVH-specific instruction below is historical; use the Contabo host handoff above. The design and source-verification principles remain useful.

Use the portable UI skills and DESIGN.md for subsequent interface work. Inspect the synthetic desktop/mobile captures, test keyboard/focus and the primary workflow, and re-establish OVH access before deploying a new UI release. Verify the exact MyGFW Data API terms, price and quota before any alert query; evaluate direct GLAD-L and NASA OPERA only after their specific assets, reuse conditions, local coverage and semantics are checked. Test the narrow project-manager offer through authorized practitioner feedback; do not contact anyone without the owner's instruction.


## Historical 2026-11-06 Cloud continuation

The OVH availability instruction below is historical and superseded by the Contabo host handoff above.

Begin with `docs/CLOUD_HANDOFF.md`, then inspect the current code, main and execution status. Verify the MyGFW account type and applicable source costs/terms before any alert-record query. Continue source-independent implementation, identity/storage/backup preparation and meaningful tests while access is resolved. Recheck OVH availability without disturbing existing services. Apply the repository design skills to appropriate UI tasks and preserve the current DEMO/LIVE distinction.

## 2026-11-11 receipt provenance follow-up

The synthetic-only receipt ledger is groundwork, not an ingestion path. Before real data, establish source and retention terms, protected storage and recovery, provenance verification, authorized geography, and identity controls. Do not treat fixture hashes or empty responses as provider proof.

## Source-neutral provenance follow-up — 2026-11-12

Review `docs/OBSERVATION_PROVENANCE_CONTRACT.md`. Define provider-specific mappings and actual verified source semantics before connecting live records. Build real owner authentication, source verification, isolated storage and restore controls; do not enable LIVE merely because the contract exists.


## NASA date/quality follow-up — 2026-11-12

The owner supplied a first-detection-date band; its bounded status comparison is documented in `docs/NASA_DIST_SAMPLE_20261112.md`. The matching last-assessed-date and current-scene-mask bands have also been examined. Resolve the mask's code-0 terminology against authoritative metadata; separately evaluate relevant quality/cloud layers and overlapping tiles before making current-coverage claims. Keep provider detection dates separate from actual event dates and do not infer an official boundary or legal finding. Continue source-neutral integration, owner authentication, separate storage and recovery; LIVE remains disabled.
