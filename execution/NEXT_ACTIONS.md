# Next Actions

## GNW alert-source qualification — 20 December 2026

The owner has completed the initial local API checks. One exact, private point-data capture is now prepared; it requires one PowerShell command and an explicit `RUN` because it may consume account credits. The integrated DIST-ALERT API previously returned a 25-row sample and matching date-confidence summaries for releases `v20261219` and `v20261220`; the newest alert date in those summaries is 27 November. RADD's separate coverage-layer query returned no rows for its sample. Read the [full finding and limits](../docs/GNW_DIST_ALERTS_GETA_20261220.md).

1. **Use integrated alerts as the lead source candidate, not an approved or live feed.** The WRI dataset catalogue now establishes CC BY 4.0, daily catalogue update frequency, global reach, a 10 m integration grid, and the four contributing alert systems. Keep CDSE imagery as independent context/validation.
2. **Build around the actual meanings:** the integrated fields catalogue lists `date_conf`, `date`, `confidence`, and `intensity`; confidence codes are nominal/high/highest. `high` means repeated detection by one component under its own rule; `highest` means at least two components report the pixel. The integrated API fields do not identify which component contributed a pixel, and intensity currently has no field description/unit in the catalogue response. The product detects vegetation disturbances, not just forest loss, and cannot identify cause. Its date can persist under the documented 180-day event rule. Do not make alert date a freshness timestamp, confidence a human-verification mark, or pixel totals an area/incident estimate.
3. **Set the API operating envelope before automation.** The OpenAPI spec says a domainless key is in the lowest rate-limiting tier; the key guide says it expires after one year. No numeric request quota or price is published in the material reviewed. Keep the current research key off the server/browser; if production proceeds, use a separate host-side secret after the domain is settled. No repeated polling until actual allowed usage is established.
4. **Row-level request check still open.** The owner ran the first collector version twice; both requests returned HTTP 403 and created no files. The collector is now reduced to a 25-row sample and four fields. If the owner chooses to try this materially smaller request, share only its final status line. If it also returns 403, stop and inspect the API key's domain/scope and provider access settings before making any further API request. Never share the key, coordinates, response body, or local snapshot files.
5. **Review the actual capture before adding a display.** Confirm the response schema, returned versus locally retained cell-centre counts, date/confidence meanings, and whether the result is useful. Keep completeness UNKNOWN because the API response's completeness guarantees remain unverified. Do not publish the private output or wire it into the app until retention and endpoint attribution are reviewed and the usage tier/credit cost is established. Keep LIVE ingestion and recurring service disabled; all existing source-policy, validator, owner-review, security, and independent-recovery gates remain.

## Owner action — optional 25-row GNW diagnostic — 21 December 2026

Two earlier attempts returned HTTP 403 and saved nothing. The updated collector is now a **25-row access diagnostic only**, not a full release capture. It may still consume an unknown amount of account quota. If you want to try it once, run this command in PowerShell:

```powershell
py -3.12 "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\gnw_integrated_alerts\capture_geta_snapshot.py"
```

It first explains the 25-row limit and asks for exact `RUN`; pressing Enter cancels without a request. Only after `RUN` does it ask for the GFW API key in a hidden prompt. If it returns HTTP 403 again, do not rerun it: inspect the key's domain/scope and provider access settings. Report only the final status line. Do not send credentials, coordinates, GeoJSON, response JSON, or individual records.

## Public launch — immediate sequence — 16 December 2026

The public research preview can be shared now at [`/welcome`](https://vmi3711898.contaboserver.net/welcome). It is not a live forest-alert service. No separate ChatGPT review is needed to continue. The blocker is proving a legal, useful, repeatable source-to-review workflow and running it safely on the existing host.

1. **Candidate update complete.** Draft PR #79 is on `codex/operation-first-light-nasa-hls` at `2443cfa`; all eight hosted checks passed in [run 49788700036](https://github.com/thegodmustwin/forestproof/actions/runs/49788700036). Keep PR #79 draft and unmerged while source handling, scientific qualification and the owner workflow remain open. The readiness report is [here](PUBLIC_LAUNCH_READINESS_20261215.md).
2. **Completed: confirm bounded CDSE access.** The owner ran the Boto3 probe; CDSE returned HTTP 206 for exactly 16,384 bytes, the TIFF header signature passed, and the temporary key was revoked. No image pixels were saved by that helper. See the [16 December checkpoint](CDSE_SENTINEL1_RANGE_20261216.md). Do not repeat the same prefix read.
3. **Next: compare two calibrated passes under an estimate gate.** The 1 and 13 December Sentinel-1C acquisitions share descending relative orbit 152. Raw COG measurement values are not calibrated dB. Use the new fixed-extent CDSE openEO script for a 10 m sigma0-ellipsoid crop. It shows the current processing estimate before it can start; the owner types `RUN` locally only after reviewing the quota estimate. Record actual dates, same-grid validity, VV/VH distributions, paired differences, credits and duration. Results remain local and descriptive; no alert or feed is created.
4. **Check optical context and detection evidence.** Separately inspect a small Sentinel-2 SCL window for the same area, then compare the fixed radar method against an independently documented change and matched stable controls. Keep no-data, unassessed, candidate and stable states distinct. No threshold should be promoted from this two-date research comparison.
5. **Select one operational area and source.** The provisional rectangle is research-only. Require repeat useful observations in the same area, explicit no-data/not-assessed semantics, measured cadence and staleness, source attribution, retention and publication rights, and known access/hosting cost.
6. **Build and deploy the real owner path.** Connect one permitted source to a scheduled, idempotent worker and exact immutable source policy; register an independently reviewed source validator; configure the single owner identity and separate LIVE store. Keep DEMO and LIVE separate and fail closed.
7. **Prove one real case and recovery.** Record owner review, action and dated follow-up for one genuine attributed source record; reproduce its dossier; restore the complete LIVE backup to an independently controlled destination and verify it.
8. **Release a bounded public live view.** Publish an allowlisted projection with attribution, observation/check times, gaps/staleness, unavailable and withdrawal states. Verify private route denial, monitoring, incident/rollback procedures and recovery. Only then decide on a live-launch announcement and custom domain.

**No extra NASA download is needed for the CDSE test.** The December NASA sample remains a local research artifact; its next NASA dependency is the documented handling decision. The CDSE account exists, and the local access helper is ready in the candidate worktree. Before live data is enabled, review the missing HSTS header, exposed backend banner, host ingress policy and operational security controls; no server security settings were changed during this check.

## Free public-data route — bounded next experiment — 16 December 2026

The first sustainable route to qualify is official Copernicus data through CDSE plus open-source processing, with a narrowly bounded research area and same-orbit Sentinel-1 comparisons. Satellite imagery has no provider subscription under the Copernicus Sentinel legal notice, but “free imagery” is not “free service”: CDSE has finite quotas, account and availability conditions; VPS compute, disk, backup, network egress and maintenance remain real costs. Do not promise an inexhaustible feed or continuous alert cadence.

1. **Done:** the Boto3 helper authenticated and made one 16 KiB range read; CDSE returned HTTP 206, the TIFF signature passed, and the temporary key was revoked.
2. **Current:** run the one-time calibrated 1/13 December same-orbit pair through CDSE openEO. Review the live cost estimate in the local console before typing `RUN`; otherwise cancel. The 16 MiB output cap and local-only output path are fixed in the script.
3. Inspect valid-pixel share, same-grid alignment, VV/VH dB distributions and descriptive pair differences. Stop and report if dates or grids do not match, output-size metadata is absent, output exceeds the cap, or the estimate is unacceptable.
4. Inspect a small Sentinel-2 SCL window as independent optical context; then use independently documented change and stable controls to evaluate detector performance. Do not publish thresholds or alert claims from the two-date pair alone.
5. Keep CDSE's account quotas and availability limits in view; they are finite and may change. The one-time sample does not authorize polling or a scheduled feed. Treat ASF HyP3 Basic only as an optional limited-credit comparison, and keep private case facts out of job metadata.

This step qualifies a research input. It does not authorize ingestion, a public alert, transfer to a server, an operating-area claim or a launch.

## Operation First Light — next evidence step — 15 December 2026

1. The fixed 12 December sample is complete and locally integrity-verified: ten TIFFs, four public CMR receipts, matching manifest hashes and no partial/unmanifested files. The two-tile offline replay and HLS mask check also completed. Do not rerun the downloader unless the owner wants to refresh this fixed sample.
2. Interpret the latest scene as an unavailable assessment for this area, not “no disturbance”: the OPERA `DATA-MASK` labels the sampled area as not land for that acquisition, and the matching HLS Fmask has no valid values inside the provisional rectangle. NASA defines this mask as the area where algorithms are applied and documents code 0 as “Not land” in the [DIST-HLS product specification](https://lpdaac.usgs.gov/documents/1766/OPERA_DIST_HLS_Product_Specification_V1.pdf#page=9). This does not prove the rectangle is permanently nonforest or establish why that scene has no eligible land pixels. Keep detailed numeric raster outputs local; do not add them to Git until source-handling questions are resolved.
3. Resolve whether NASA's product specification and related terms permit the owner's intended use, Kenya-based retention/processing, transfer to Contabo, derived-result publication and grant/demo sharing. The specification carries an export-control warning; do not infer its legal application or copy source data to a server until clarified. An [LP DAAC inquiry draft](../docs/OPERA_SOURCE_HANDLING_INQUIRY_DRAFT.md) is ready for owner review; nothing has been sent.
4. Continue source/area qualification with more acquisition dates and a same-area radar comparison. Treat each acquisition as one time sample even when two tiles overlap; distinguish no-data, not-land, assessed-with-no-candidate and candidate-found. RADD remains an alternative but still needs coverage, API access, rights, attribution and cost verification.
5. Only after source handling and repeated area coverage are established should the team connect a permitted source to scheduled live ingestion, owner review and recovery, then design a carefully bounded public projection. This research download does not make a live pilot or public live launch ready.

The prepared helper is described in the [NASA research tools README](../tools/nasa_dist_research/README.md), and the local validation boundary is in the [15 December checkpoint](OPERATION_FIRST_LIGHT_20261215.md). PowerShell parsing, no-network plan mode, public CMR preflight, offline manifest recovery and the completed ten-file sample audit passed. Detailed raster-derived outputs remain local; source handling is the current gate.

## Operation First Light — next launch gate — 14 December 2026

**Completed:** the owner-local authenticated check returned HTTP 200 for both the exact CMR `.cmr.json` metadata object and the vegetation status TIFF. This proves metadata access at that moment, not a full-file download. No more Earthdata sign-in is needed for this metadata check.

**Next: resolve whether this source can be handled for a Kenya-hosted ForestProof service.** Review the product-specific specification, the registry's CC BY 4.0 and `RequesterPays: false` fields, LP DAAC's usage guidance, and the export-control notice together. Do not treat public login, free access, or a CC BY field as a determination that storing the source, making derivatives, or serving results from Kenya is permitted. Do not transfer new source bytes to Contabo or enable live ingestion until the applicable handling scope is clear.

1. Record the known terms and attribution requirements, while separating the source license, technical access control, and export/transfer conditions.
2. Check whether the product documentation explicitly resolves use by this owner, project, storage location, retention period, and public display of derived results. If it does not, keep OPERA research-only and prepare a narrowly scoped question for LP DAAC rather than guessing.
3. Estimate total operating cost separately: `RequesterPays: false` does not price data transfer, server storage, backups, or bandwidth from Contabo.
4. In parallel, compare a source whose access, coverage, and reuse terms better fit public service; do not activate it until the exact area, attribution, refresh cadence, and costs are qualified.

### LP DAAC clarification to request

The [product registry](https://registry.opendata.aws/nasa-operal3dist-alert-hlsv1/) lists CC BY 4.0 and `RequesterPays: false`. LP DAAC's [FAQ](https://forum.earthdata.nasa.gov/viewtopic.php?t=6891) says current products may be reused, sold, and redistributed with proper citation. The specification's warning is worded as applying to technical data “in this document,” although it is repeated throughout the file. These sources suggest the data product is reusable with attribution; they do not conclusively resolve that notice for product files, derived outputs, or a Kenya-hosted service. This is a clarification gate, not a basis to assume the product is prohibited.

Draft for LP DAAC User Services (not sent):

> ForestProof is evaluating the public OPERA_L3_DIST-ALERT-HLS V1 product for a service hosted in Kenya. We plan to retrieve selected 30 m COG layers, retain source provenance and bounded copies for reproducibility, and display attributed derived change summaries to users. The AWS product entry lists CC BY 4.0 and `RequesterPays: false`; the LP DAAC FAQ says current products have no restrictions on reuse, sale, or redistribution with citation. The Product Specification describes the product as provided for open distribution but repeats a notice that technical data in the document is controlled under U.S. export regulations. Does that notice apply only to the specification document, or also to the raster product, source copies, or derived outputs? Are there additional conditions for retrieval, caching, processing, or public display from Kenya, and what citation/attribution should we use?

Send this through [LP DAAC User Services](https://www.earthdata.nasa.gov/centers/lp-daac/contact) when ready. No passwords or API keys are needed. While awaiting a reply, continue offline pixel usability and date/revision checks using already downloaded samples. Do not transfer data to Contabo, activate recurring ingestion, or publish a live layer yet. The source notes are in [the NASA adapter boundary](../docs/NASA_DIST_HLS_ADAPTER.md), the [source evaluation](../docs/DIRECT_SOURCE_EVALUATION.md), and the [dated replay checkpoint](OPERATION_FIRST_LIGHT_20261214.md). This remains research—not a live feed, verified event, or launch milestone.

## Operation First Light — 14 December 2026

1. **Resolve the source and handling decision.** NASA OPERA's product-specific registry says CC BY 4.0 and `RequesterPays: false`; authenticated metadata access now succeeds for the exact CMR sidecar and vegetation status TIFF. The Product Specification still carries a separate export-control notice. Determine whether this source can be retrieved, processed, stored in Kenya, retained and published under terms that apply to ForestProof. If published documentation cannot settle that, keep OPERA in research and compare RADD/GLAD-L or another source whose terms fit the launch. No new raster transfer is needed to make this decision.
2. **Measure the source/area pair.** If the handling route is acceptable, replay a small number of cataloged dates over an explicitly authorized operating area. Measure usable pixels, delay, staleness, revisions and tile overlap. Keep the current Geta research rectangle provisional; catalog counts do not prove freshness or operational coverage.
3. **Prove the closed loop.** After source and area qualify, use an approved policy and validator to prove bounded repeat/revision ingestion, owner authentication, isolated LIVE storage, one human-reviewed real case, dated follow-up, dossier replay and independent off-host restore.
4. **Prepare a separate public projection.** After pilot acceptance, implement an allowlisted projection with freshness/gap, withdrawal and attribution behavior. Public research pages and an owner-only live pilot remain separate.
5. **Keep PR #79 reviewable.** Redirect-diagnostic commit `5035968` passed the main workflow [49312660939](https://github.com/thegodmustwin/forestproof/actions/runs/49312660939) and separate raster-research suite [49312660961](https://github.com/thegodmustwin/forestproof/actions/runs/49312660961). The PR remains draft and unmerged. Do not deploy as part of this verification.

No user action is needed for the completed local replay, dependency update or hosted checks. If a later access test needs the owner's Earthdata session, give one precise local step and explain what the request retrieves before asking. No deployment, provider activation, paid service, external contact or public record publication is authorized by this work.

## Prior action list — 13 December 2026 (superseded)

1. Download the exact T37MBV Dec 5 `.cmr.json` sidecar from the protected LP DAAC URL in [`OPERATION_FIRST_LIGHT_20261213.md`](OPERATION_FIRST_LIGHT_20261213.md) using the already signed-in Earthdata browser. Save it to `C:\Users\Owner\Downloads` with its original name; do not share credentials or upload the file to GitHub/chat.
2. Run `tools/nasa_dist_research/replay_opera_dist_hls.py` locally against that sidecar and the four existing TIFFs. Review source/raster alignment, per-tile pixel accounting, status/date distributions, candidate count, runtime and memory limitations. A valid zero-candidate result is a source/area result, not a failed detector; malformed or mismatched input is an input failure.
3. If the sample passes, repeat only for a few dated granules chosen to test usable coverage, late arrivals and staleness. Keep overlapping tiles separate until a spatially deduplicated area calculation is implemented. No automated recurring fetch yet.
4. Before retaining recurring full rasters, implement content-addressed shared assets. Before recurring alerts can create or update cases, model human-controlled observation-to-episode links, revisions and late arrivals. Keep source receipt lineage immutable.
5. Resolve exact source access/reuse/retention/export-control questions and measure owner/Contabo compute, transfer, storage and serving cost. Keep the NASA validator unregistered until an exact reviewed source/product/area policy exists.
6. Then complete owner identity, isolated LIVE storage, one genuine review→action→follow-up→dossier, and an independently hosted restore. Public live projection remains a later approved step.

No deployment, account activation, data transfer, provider activation, paid service, PR, merge or external contact is included in this candidate task.

## Next source-qualification actions — 12 December 2026

1. Using the existing Earthdata sign-in in the browser, obtain the official packaged `cmr.json` metadata sidecar for one of the already-downloaded OPERA granules. Save it privately in Downloads; do not paste credentials, upload the file to GitHub, or send secrets in chat. The current public CMR search response lacks a usable coordinate-system code, so the TIFFs alone cannot pass the grid-identity check.
2. Resolve the source handling gate before moving any OPERA files to Contabo or publishing results: review the V1 specification's export-control notice and confirm the applicable access, processing, retention, attribution, and publication terms for the owner and intended host. No legal conclusion has been made.
3. Replay the local granule with its metadata sidecar. Require the catalog tile, CRS code, and ULX/ULY to match the raster; then measure eligible pixels, source dates, repeated coverage, and the separate Fmask research screen. A failed match or an empty usable area means this source/area pair is not qualified.
4. Only after source and area are qualified and an exact retention policy is approved, exercise the source receipt and idempotent import with one real observation. Carry it through owner review, response, dated follow-up, dossier export, and a restore in an independent destination.
5. Keep public projection and production activation behind the existing gates: verified freshness/gaps, approved attribution and public fields, protected private routes, no-store owner views, and a tested emergency stop. Do not add a paid access path until cost and quota are evidenced.

The adapter is an offline engineering candidate, not a deployed or live feed. See [`docs/NASA_DIST_HLS_ADAPTER.md`](../docs/NASA_DIST_HLS_ADAPTER.md) and [`docs/DIRECT_SOURCE_EVALUATION.md`](../docs/DIRECT_SOURCE_EVALUATION.md).

## Next actions — copy register and launch gates — 12 December 2026

1. Review the private copy-register candidate and its hosted checks. Keep the operator's working manifest outside Git; populate only copies the owner can actually identify, attach evidence for declared checks, and mark unknowns as unknown. Do not turn undeclared classes into claims that no copy exists.
2. Once a private manifest is deliberately populated, run the redacted register audit and review local presence/digest disagreements. Independently restore each relevant backup using the separate recovery tool and record that result; the register does not test restoration.
3. Continue the launch gates separately: approve one source/product/area with evidenced coverage, freshness, rights and cost; register an exact trusted validator; connect a genuine receipt to the owner workflow; test recovery on an independent destination; then publish only approved, attributed fields with freshness/gap behavior.

The register itself discovers nothing and is not a production inventory. See tools/live_retention/README.md and docs/OPERATION_LIVING_EARTH.md.


## Current priority — review retention and copy-register stack — 12 December 2026

The read-only retention inventory is on draft [PR #77](https://github.com/thegodmustwin/forestproof/pull/77), stacked on [PR #76](https://github.com/thegodmustwin/forestproof/pull/76). `tools.live_retention.inventory` accepts up to 100 explicitly supplied encrypted recovery bundles, prompts separately for their passphrases, and returns redacted per-snapshot aggregate counts after in-memory decryption and recovery validation. Counts are kept separate because snapshots can overlap. Hosted run [48836832249](https://github.com/thegodmustwin/forestproof/actions/runs/48836832249) passed all seven jobs for the initial implementation. Current-head run [48840563856](https://github.com/thegodmustwin/forestproof/actions/runs/48840563856) passed all seven jobs for multi-snapshot commit `18d011f`, including the Linux encrypted-bundle integration. This remains a read-only inventory, not a purge or proof of erasure. Draft PR #78 adds the private declaration audit on top of #77. Its Windows Python 3.12 checks ran eight copy-register cases (seven passed; the Linux-only network-mount fixture skipped) plus the existing inventory suite (four passed; one Linux-only encrypted-bundle fixture skipped). All seven hosted jobs passed on implementation commit `471c382` in [run 48934272870](https://github.com/thegodmustwin/forestproof/actions/runs/48934272870).

1. Review PR #77 and #78 in stack order, especially redaction, entry-to-manifest mapping, filesystem boundaries, exact retention deadlines, and the no-plaintext/no-mutation guarantee. Keep both drafts until the independent code review is complete; hosted verification has passed.
2. After the declaration audit is reviewed, add narrowly scoped adapters for host snapshots, dossier exports and separate Environmental Memory archives only where their actual formats and access methods are known. Remote/provider copies remain declaration-only unless a separately authorized adapter is implemented. Do not claim erasure until all copies are enumerated and withdrawal/expiry is propagated or the copy has expired.
3. Review source-byte retention separately from human case, action and audit-event retention. An expired source permission does not by itself decide what human-authored records may be kept; define how legal holds and minimum provenance work without retaining prohibited source bytes.
4. Only after source terms and owner-approved policy define what may be removed, design an explicit, authenticated, append-only deletion workflow with backup invalidation/expiry and a recovery proof. No deletion or source-data intake is authorized by PR #77.
5. In parallel, qualify one exact alert source/product/area and its actual repeat coverage, access method, cost/quota, attribution, retention and redistribution rights. The production source-specific validator registry remains empty.
6. After source, area, policy, owner identity and independent restore gates pass, carry one permitted genuine observation through owner review, response, dated follow-up, dossier reproduction and restore. Only then can an owner-only pilot be accepted; public projection needs a separate publication decision.

The public site remains the research preview. The single-owner LIVE store is a code candidate, empty and not deployed. No real feed is active; full owner-only and public live launches remain NOT READY.

## Current priority — review area and source-validator candidate — 11 December 2026

Draft [PR #76](https://github.com/thegodmustwin/forestproof/pull/76), stacked on PR #75, extends the source-bound import candidate without changing PR #67 or the original checkout. Local Python 3.12 checks pass: 61 worker tests, 198 API tests (188 passed, 10 platform skips), 18 recovery tests (10 passed, 8 Windows-only skips), and compileall. All seven hosted jobs passed on implementation commit `168d3f9` ([run 48829304655](https://github.com/thegodmustwin/forestproof/actions/runs/48829304655)); the PR shows current-head checks. Keep review separate from deployment or feed activation.

1. Keep the current-head checks green after this documentation update; then review the complete #73 → #76 stack and resolve code-review feedback before merge is considered.
2. Next independent engineering milestone: design and implement auditable expiry/withdrawal deletion across LIVE observations, receipt payloads, queue records, memory projections, private evidence and backup snapshots. Start with an inventory/dry-run report and explicit retention-policy linkages; deletion must not silently bypass append-only audit controls or leave old copies claimably erased. Do not run destructive purges against actual evidence before the applicable source rules and owner policy are reviewed.
3. In parallel, qualify one exact source/product/area: official geometry and native eligibility, repeated usable observations, latency, API/service access, actual costs/quotas, attribution, retention, redistribution, and publication rights. Do not use an unverified GNW key or activate an account-based/paid path.
4. Only then add the source-specific adapter/validator registration and bounded scheduler. Prove duplicate delivery, source revision, partial transfer, outage, retry budget, stale status, emergency stop and exact-validator recovery with fixtures; then request any remaining source/area decision from the owner.
5. With a verified source and approved area, run one genuine record through owner review, recorded response, dated follow-up and dossier. Verify an off-host restore before building/activating a public allowlisted projection and Mission Control.

**No user action is needed for the current code work.** Source/area approval, cost/terms decisions, owner-auth enrollment and independent server recovery require their own evidence or private owner action. Current preview is research/demo; owner-only pilot and public live monitoring remain **NOT READY**.

## Current priority — review the source-bound LIVE import candidate — 11 December 2026

Draft [PR #75](https://github.com/thegodmustwin/forestproof/pull/75), branch `codex/operation-living-earth-live-import`, is pushed on top of recovery PR #74. Local API tests pass (184 passed, 10 platform skips) and worker/receipt/policy tests pass (44 passed). Initial hosted run [48810015642](https://github.com/thegodmustwin/forestproof/actions/runs/48810015642) found a missing API-to-worker import path and a Linux permission fixture failure. Follow-up [48812760388](https://github.com/thegodmustwin/forestproof/actions/runs/48812760388) passed API, container packaging, smoke, web and recovery jobs, but found a 0644 SQLite fixture in the worker future-schema test; the fixture now sets 0600. Corrected run [48813900689](https://github.com/thegodmustwin/forestproof/actions/runs/48813900689) passed all seven workflow jobs on head `3c3521c`. The next engineering slice is trusted area geometry and source-specific validator binding; PR #75 still awaits review and remains a draft. The PR remains a draft and awaits review. No provider adapter or real source approval exists.

1. Review the complete #73 → #74 → #75 stack and resolve hosted CI and code-review findings before considering merge. Keep Explore PR #67 separate.
2. Build an approved area registry that stores the exact reviewed geometry alongside its digest, then require source-specific validation to prove every imported record is within that area. Register/allowlist a validator version and make its quality checks auditable; a receipt's `PASS` label alone is not independent scientific validation.
3. Continue qualifying one exact source/product/area in parallel: native eligibility, repeated usable observations, latency, terms, attribution, access, quota, cost and retention/publication rights. No external feed or paid service is authorized by this code.
4. Implement retention expiry/deletion and withdrawal handling across the case store, receipt ledger, worker database, backups and exports before retaining genuine records. Current behavior blocks exposure after expiry but does not purge stored copies.
5. Add private evidence upload and reproducible dossier reconstruction, then exercise an actual v2 import bundle through the Linux recovery tool and restore it to a separately controlled destination. Confirm source receipt and ledger hashes survive; do not activate the restored service automatically.
6. Only after source, area, cost/terms, owner identity, storage, validator, retention and recovery gates pass, build the source adapter and bounded scheduler. Demonstrate repeat ingestion, idempotent replay, stale/unavailable handling, audit, and emergency stop using a reviewed real source.
7. Complete one genuine owner review, recorded response, dated follow-up and recoverable dossier. Then build a separate public projector that exposes only source-authorized fields and verified attribution, freshness, uncertainty, withdrawal and cache behavior.

The public site remains a research preview; the owner-only live pilot and public live monitoring are NOT READY. No user action is needed for the local implementation work; qualification, provider setup or server work will require separate verified access/authority at their own gates.

## Previous priority — recoverable LIVE data path and bounded source qualification — 11 December 2026 (superseded above)

Draft [PR #74](https://github.com/thegodmustwin/forestproof/pull/74), `codex/operation-living-earth-recovery`, is stacked on [PR #73](https://github.com/thegodmustwin/forestproof/pull/73). It adds a manual Linux-only encrypted bundle for the complete LIVE case/follow-up store, owner-auth sessions/audit, queue and source receipts, policy revisions, private evidence, provisioned API/web secrets, and secret-free runtime configuration. Restore validates the payload, stages into a new private directory, revokes captured sessions, and never activates or transfers the data. Windows Python 3.12 compileall and diff checks pass; the focused suite ran 15 tests, seven passed and eight Linux-only cases skipped. Initial hosted run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) exposed an incomplete queue fixture; six recovery tests errored before bundle creation while the other six jobs passed. The fixture was expanded to the application schema. Follow-up hosted run [48794247128](https://github.com/thegodmustwin/forestproof/actions/runs/48794247128) ran all 15 Linux recovery cases: 14 passed and one no-overwrite test failed because it supplied an invalid five-byte envelope, which the writer correctly rejected before reaching the overwrite check. The test now uses a valid encrypted envelope to isolate no-overwrite behavior. Corrected hosted run [48794915073](https://github.com/thegodmustwin/forestproof/actions/runs/48794915073) passed all seven workflow jobs, including all 15 Linux recovery cases. The candidate is unmerged and undeployed.

1. Let the Linux CI for #74 complete; inspect both code and the full #73 → #74 stack. Fix any failed Linux restore, schema or permission case before treating the tool as a candidate.
2. Build the policy/receipt-validated manual import. Require the authenticated owner, current exact source/product/area policy, retained immutable receipt, source-native IDs/timestamps/processing identity, idempotent replay and an audit event. Missing or expired authorization must fail closed. No provider access is needed for fixture-driven implementation.
3. Add the protected evidence workflow and dossier reconstruction only after import has a defined receipt-to-case link. Keep evidence private and include it in the recovery proof.
4. Perform an independent recovery drill to a separately controlled destination only after an actual target service is provisioned. Verify case, assignments, decisions, actions, follow-ups, receipts, policy revision and evidence hashes; confirm old sessions are invalid and the service remains staged until reviewed.
5. In parallel, qualify one exact source/product/area: native eligibility, repeat useful observations, latency, terms/reuse/attribution, access method, quota, and total operating cost. NASA DIST-HLS, RADD and GLAD-L remain candidates; none is approved or active.
6. After source, terms, identity, storage and recovery gates pass, connect policy → bounded queue → source adapter → validated receipt → LIVE import/checkpoint. Demonstrate repeat ingestion, stale/unavailable handling, and emergency stop.
7. Carry one permitted genuine observation through owner review, response, dated follow-up, dossier export and independent restore. Then expose only explicitly approved fields through a public projection with attribution, uncertainty, freshness, expiry, withdrawal, rollback and private-route exclusion.

The public site is still a research preview. The queue/receipt runner remains fixture-only; the #73 store is empty and has no import or evidence-upload route; #74 is recovery tooling, not an independent recovery result. No source is approved, no LIVE feed is active, no production service is configured, and no public live-monitoring launch is ready. The #73 provisioner passed its hosted Linux checks but has not generated any credentials.

## Previous priority — policy, receipts and replayable acquisition — 11 December 2026 (superseded)

1. Review PRs #67, #68 and #69 in stack order. CI passing is evidence about the tested code, not approval to merge or launch.
2. Build an immutable private source-receipt envelope/store and a fixture-only runner. Preserve source/product/area identity, exact source version and permitted bytes/reference, hashes, observation/acquisition times, processing identity, quality results, and the policy revision used. Identical receipts must be idempotent; changed source versions must append rather than overwrite.
3. Integrate policy authorization before queue claim; enforce request/byte limits while retrieving fixtures; validate the receipt; persist it; then commit the source checkpoint atomically. Exercise restart, duplicate, changed revision, partial transfer, expired policy, cancellation and exhausted budgets with local fixtures only.
4. Then implement person-level owner authentication and explicit LIVE database/evidence paths with migrations and fail-closed DEMO/LIVE separation. The existing owner_demo gateway is synthetic, not production identity.
5. Extend encrypted backup/restore to the future LIVE store and permitted receipt objects; prove recovery in an independently controlled destination.
6. Continue source/product/area qualification one at a time. NASA DIST-HLS remains first to qualify, not selected or active. Establish repeat useful coverage, exact rights, access, costs/quota, source lag and area suitability before ingestion.
7. After those gates, complete one genuine owner review → response → dated follow-up → dossier; then build and approve the public projection and state-derived Mission Control.

No task below this point changes the boundary above: the current public research preview is not a live-monitoring service.

## Current priority — Operation Living Earth engineering — 11 December 2026

The first independent operational component is pushed on branch `codex/operation-living-earth-queue` as draft [PR #68](https://github.com/thegodmustwin/forestproof/pull/68), based on PR #67 candidate commit `6887bfe`. It adds a disabled-by-default durable queue. Fourteen tests pass locally; the Python 3.12 queue job and full shared workflow pass at `2f8300a` ([run](https://github.com/thegodmustwin/forestproof/actions/runs/48724937267)). PR #67 remains untouched; neither PR has been merged or deployed.

1. Review draft PR #68 for state-transition, recovery, privacy and scope issues. Keep the queue disabled and provider-free.
2. Add a source-policy contract that binds an exact provider/product/area to reviewed terms evidence, access path, attribution, retention/publication permissions, request/byte/storage budgets, expiry and explicit owner approval. No provider or area is approved by the existence of this schema.
3. Add an immutable source-receipt contract and a fixture-only adapter/runner that demonstrates discovery → bounded retrieval → digest/size validation → receipt persistence → checkpoint commit. Test duplicates, revisions, partial transfers, restart, cancellation, expired policy and budget exhaustion. Do not make external requests in the test runner.
4. In a separate reviewable slice, implement person-level owner authentication and an explicit LIVE database/evidence path with migrations and fail-closed DEMO/LIVE separation. The current `owner_demo` gateway is synthetic and is not production identity.
5. Extend encrypted backup/restore to the future LIVE store and permitted receipt objects; prove recovery in an independently controlled destination before pilot use.
6. Continue one source/product/area qualification at a time. NASA DIST-HLS is the first disturbance candidate, not selected or active; establish repeat quality-screened coverage, exact rights, costs/quota, source lag and area suitability before any ingestion.
7. After those gates, use permitted evidence for one genuine owner review → response → dated follow-up → dossier; then build and approve the public projector and operational Mission Control.

The separate [PR #67 research release](https://github.com/thegodmustwin/forestproof/pull/67) remains its own owner review. The [Operation Living Earth program](../docs/OPERATION_LIVING_EARTH.md) defines acceptance for all three launches. No action in this list authorizes spending, account enrollment, provider activation, public publication or deployment.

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
