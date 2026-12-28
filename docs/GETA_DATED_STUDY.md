# Geta dated study · operator checklist

The public study answers a narrow question. For a part of the Geta research area in Kenya, which dates let someone inspect the same places? The December study contains three selected Sentinel-2 observations. The rolling visibility report still describes two grids independently. The optional historical catalogue retains its strict v3 contract. The local candidate's public visual guide explains this fixed real study; the protected case-review workflow remains synthetic. The current hosted release remains the 24 December version.

## Visual learning refinement · 28 December 2026

The candidate `/tour` now presents five visual steps: location/elevation context, actual November 8/13 Sentinel-2 imagery, the aggregate December 18/20 count split, a conceptual example of an unassessed point, and the intended human-owned review sequence. The November crops and their 6,424/27,722 and 3/27,722 visibility counts are labelled as a separate historical teaching example. The December comparison separately shows 2,932 usable centres on 18 December, 7,932 on 20 December, 1,100 on both, 1,832 on 18 only, 6,832 on 20 only, and 17,958 on neither selected date. Those four categories partition the fixed 27,722-centre sample. The proportional bar has no coordinates and is explicitly not a map. The conceptual point illustration likewise has no real pixel location. This UI change does not modify the observation record or publication grant.

The common public `Help & tour` panel links to the visual sequence from each page; page-specific teaching remains available. The optional 3D terrain stays in Atlas as elevation context, while the guided explanation uses 2D sourced material and count diagrams. The local candidate was reviewed at desktop, phone and narrow phone widths with no horizontal overflow or browser/off-site request errors. It has not been merged or deployed; the live study remains the approved 24 December release.

## Public release

The owner approved the dated [Geta study](https://vmi3711898.contaboserver.net/study/geta) for publication on Contabo. Release `geta-20261224-185791fe2445` became available on 24 December 2026 at 03:18:13 UTC. It serves one version, `7bd9280724d1376055f0843c27f3d07b759be747023c7e1e7ee19d456fe83cf0`. The scope covers the Geta research area, three Sentinel-2 images and usability masks for 13, 18 and 20 December 2026, nine coarse blocks and their counts. Keep **Contains modified Copernicus Sentinel data [2026]** visible. Summary copying is off. No new provider requests are scheduled for this study.

The owner handles corrections and withdrawal. Review public availability, source copies, derived files and encrypted backups before **24 March 2027 at 03:12:33 UTC**. At expiry, without renewed approval, both pinned and current study URLs stop serving the evidence and the entry links disappear. Expiry does not delete copies. The rolling report remains separate. Keep private decisions and recovery materials outside Git.

The deployed service passed 36 GET and HEAD checks over HTTPS. The private root and API required sign-in. A wrong version returned 410 and a study POST returned 405. The rolling state hash was unchanged through the switch and its timer was active. The installed gateway validated the proposed and prior configurations. The [rollback rehearsal](#installed-baseline-and-rollback-rehearsal) used synthetic data. No production rollback was needed.

External browser checks covered the study at widths 1,440, 390 and 320 and terrain at 1,440 and 390. A recount from the published masks found 7,932 shared centres for 13–20 December, 1,100 for 18–20 and 2,932 for 13–18. The [Southwest example](https://vmi3711898.contaboserver.net/study/geta?v=7bd9280724d1376055f0843c27f3d07b759be747023c7e1e7ee19d456fe83cf0#block=7&pair=01&pick=older&view=joint) had 1,076 of 3,080 on 13–18 and only 15 on either later pair. Those counts describe visibility.

## Local review after launch

The 25 December review starts from local commit `c1fcd45` on `codex/geta-release-20261224`. Reapplying the preserved release patch to its base reproduced all 81 deployment files. Pinning the original archive timestamp reproduced the ZIP itself. The 24 December study page was 805,809 bytes with SHA-256 `5a0ae005fc0c9be79685d4224f3fd9bb86fe1ceb59d90211d064c11ae0d572cc`. The version above identifies the canonical observation data. Rendering the same observations with a different interface produces a different HTML checksum.

The local `codex/geta-comprehension` candidate starts in **Both dates**. The selected block, layer and dates determine the headline, key, accessible status and dated summary. A single photo uses the classification count for its own date. Last seen assigns each point to its most recent usable date within the selected window. The comparison controls mark ties for 20 December and explain the earlier end date. Once chosen, the exact date pair remains selected when the visitor changes blocks, even when another pair has more shared points there. The recommendation remains separately identified. The URL encodes the explicit pair. Exact links remain subject to authorization.

The fixed study appears beside the Atlas on Home and in the guide only while authorized. The rolling report and Atlas provide a separately dated study link when a selected photo is missing. Checks use the fixed projection and a synthetic rolling report. See [current status](../execution/CURRENT_STATUS.md) for the local results. The hosted release remains the 24 December version.

## Independent review follow-up · 25 December 2026

The independent review found three visitor-facing issues in the local candidate: changing a block could silently replace a chosen date pair; a date question could show counts from observations outside the chosen pair without explaining those dates or the pair's own count; and unavailable exact Atlas records could leave a generic laboratory link that opened a different observation. The candidate now preserves the chosen pair, names the actual observations before and after a requested day, reports the selected pair's shared count, and hides exact-record actions when that record is unavailable. A missing day is described as missing from this fixed study; the wording does not claim that no change occurred.

Regression coverage checks the selected pair across all 270 origin/pair/destination transitions and the South block on 19 December, where no observation was acquired, 1,782 of 3,025 centres were usable on earlier and later observations, and the selected 18–20 pair had zero shared centres. Atlas publication tests cover both hidden unavailable links and exact links for a valid record. The full Python 3.12 suite passed all 78 tests with the declared NumPy and Rasterio requirements. Node 20 and the pinned Playwright Core 1.64.1 ran the fresh-preview study regression: all 30 area/pair combinations, 270 explicit-pair transitions, phone widths 320/390/430, keyboard navigation, forced colours, enlarged text, and seven synthetic states passed; there were no page errors or unexpected external requests. The Atlas smoke passed at desktop, mobile and narrow widths; the archive smoke passed at desktop and mobile, including exact-version round trips.

The independent review's two file counts refer to different scopes: the final comprehension commit changed 22 paths; the 25-path source-review patch also includes the preceding release-record documentation commit. The smoke scripts now use `py -3.12` by default on Windows and still honor an explicit `PYTHON` override because this machine's bare `python` resolves to Python 3.14 first. With the supported runtime and pinned Playwright, the prior Atlas/archive navigation timeouts did not recur; both browser smoke flows passed, and exact rendered record handoffs were exercised. The first dated-study run used an older review-bundle HTML with embedded old wording and was discarded as stale input. A fresh local preview was rebuilt from retained inputs before the passing candidate study regression. The hosted 24 December release remains unchanged.

## Release lineage

The candidate branches from the reviewed public preview in [draft #67](https://github.com/thegodmustwin/forestproof/pull/67), commit `6887bfe415edcc20c1ba62efc15b65632ae3b5ec`. A comparison against the [review reference](https://github.com/thegodmustwin/forestproof/tree/09954ed4c8fc48e2b35f62f138623ddffc9005c9) found the same visibility implementation there. This branch has no dependency on the NASA and operations changes in draft #79. The origin main reference at review was `a8f293048603e0d6e8f73973d245966023043e99`.

The repository is public. Keep originals, private receipts, clocks, policy, snapshots, screenshots of the real study, coordinates and exports outside it. Code alone does not grant permission to publish further versions. There is no scheduled colour acquisition.

## Reproduce without a provider

1. Use Python 3.12 with the project's raster stack. Use Node 20 with Playwright Core and a matching Chromium executable for the optional browser check. No database, account or container is required.
2. The input directory must be private. Supply the study's `records.json`, the matching Earth Search v1 feature collection in `catalog.json`, one retained SCL GeoTIFF per item named by item ID, and each original TCI byte interval in a file named by SHA-256 ending in `.part`. Append `.clock` to each downloaded filename for its UTC retrieval timestamp. Treat these records as trusted local inputs only after checking the original handoff and collection. An incomplete capture stops the replay. The builder never infers a transform from the illustrated report.
3. Run these commands from the repository. Substitute private, absolute directory names. Use a separate second output directory and compare the version filenames and file bytes. Do not serve either folder.

```text
python -m tools.sentinel_visibility.study_builder INPUTS BUILD_A --preview PRIVATE/Geta.html
python -m tools.sentinel_visibility.study_builder INPUTS BUILD_B
python -m unittest discover -s tools/sentinel_visibility -p test_*.py
python -m tools.sentinel_visibility.study_fixtures PRIVATE/fixtures
node tools/sentinel_visibility/check_study.cjs PRIVATE/Geta.html PRIVATE/fixtures PRIVATE/screens CHROMIUM_EXECUTABLE
```

The browser script expects the verified December projection rendered as an offline preview. It checks the headline, map key, accessible status and summary against the selection, recounts all 30 pairs from the masks, and exercises the synthetic failure states. Resolve Playwright Core via the web project's node_modules directory in NODE_PATH. The automated synthetic tests need no real study. For a separate arithmetic cross-check run the supplied independent audit against the original ZIP in isolation. Compare its counts, all combinations in chronological order, seven earlier-only selections and the southwest sector. A matching digest establishes byte consistency only. The original handoff, independent audit program and research material stay outside Git.

## What is fixed

- The private recipe uses one T36MZE grid, one version of the provisional bounds and one centre rule. The SCL window includes one outer row and column beyond the 167 by 166 accepted centres. West and south edges are inclusive. East and north are exclusive. The private receipt contains the full window's SCL bytes, packed footprint, nonzero mask and 4–6 eligibility mask. Missing, shadowed and cloudy cells stay in the denominator. The TCI grid starts at the same native corner and has twice the resolution. The displayed footprint clips the extra 10 m edge row and column.
- Compare only when the later observation is no more than seven elapsed days after the earlier observation; both endpoints count. A seven-day difference can therefore span eight calendar dates. Rank by shared usable centres and favour the closer earlier date on ties. Counts always refer to the chosen block. Unseen points are explicit. A date question names the included observations before and after the requested day and reports their common eligible centres separately from the selected comparison-pair count. The available classifications cannot establish what happened on an unobserved day. Colour is optional context. A missing image requires an explicit null in a newly checked version. An incomplete or corrupt acquisition must never replace an existing version.
- The v1 schema is dedicated to these dates. The canonical record binds each source identity, timestamp, mask, image and revision, grid and method. The version hashes the complete serialized content. The URL pins that version and the selection pins the exact ordered row indices, block, mode, layer and optional question date. Use a new schema for changes to bounds, blocks, scoring, dates or interpretation. New input creates a new digest. Delivery clocks and code/runtime provenance are separate. Keep an explicit private register of superseded versions and their reason. A correction never rewrites an old URL.
- Both legacy screens read a single vetted context inventory. The exact Caddy paths remain a second boundary. Membership is tested against the service. No raw private file route exists.

## Source review · 22 December 2026

| Scope | Finding for this study |
|---|---|
| Source permissions | [Article 53 of Regulation (EU) 2021/696](https://eur-lex.europa.eu/eli/reg/2021/696/oj/eng) and the [European Commission Sentinel notice](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice) support lawful reuse, modification and public distribution of Sentinel data. Check third-party rights, security restrictions and service protection limits. The data carry no suitability guarantee. Avoid suggesting official endorsement. |
| Credit | Keep **Contains modified Copernicus Sentinel data [2026]** with the page, copied summaries and any approved derivatives. Verified in the offline page, snapshot and summary code. The notice PDF accessed on 22 December was 115,881 bytes with SHA-256 `fa2955ff48a1d82e77fc7296d63681670ecdb9d2811a0505ae60d0683b62fa64`. That hash identifies a document only. It cannot authorize a release. |
| Source route | [Sentinel-2 Cloud-Optimized GeoTIFFs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) accessed on 21 December 2026 via [Element 84 Earth Search](https://element84.com/earth-search/). Keep the access date with the citation. The study derives cropped colour images from TCI and usable point masks from SCL. A visitor does not need a provider account. A successful read gives no future availability or volume guarantee. |
| Retention | No mandatory deletion interval for these derived files was identified in the sources above. [Element 84's retention policy](https://element84.com/dataretentionpolicy/) describes its handling of records. It does not set a ForestProof backup lifetime. The owner approved a 90-day review for this release. See [Public release](#public-release) for timing. No automatic deletion was enabled. |
| Limits | This check concerns the three-date study only. Separate terrain data, basemaps, case files and third-party alert products need their own source records. A coarse grid can still be geolocated from imagery. Check sensitivity even if coordinates are omitted. |

## Recovery and rollback evidence · 22 December 2026

An encrypted copy of the real dated projection, self-contained page and selection receipt was retrieved from a private location on a separate VPS. The operator checked remote file permissions, the ciphertext checksum, authenticated decryption, both original file digests and the selected observation version. The same comparison reopened offline in Chromium after reload. A portable recovery function also reproduced the files locally and refused a wrong key, truncated file and existing output directory.

This was a single snapshot. No grant, key, raw rasters, server configuration or case records went into the archive. A replacement computer and permanent loss of the server remain untested. Keep the key and instructions accessible from a separate trusted device. Keep an independent copy outside the server that hosts any future service.

The local HTTP test used synthetic records. It switched between two permitted versions, returned to the original page byte for byte, then withdrew the second version. Its exact GET and HEAD links became unavailable while the original remained readable. Removing the policy made both current and exact routes unavailable. This tests the reader and data switch.

## Installed baseline and rollback rehearsal

**24 December 2026.** The owner reported the saved study key matched. Both laptop copies of the encrypted object still matched the original receipt. Keep key custody separate from the VPS. This check did not exercise a second computer.

The visibility process working directory and current release link agreed on [`a3edd00b80c247dcc9bc01ce5a89a71b28a62ffb`](https://github.com/thegodmustwin/forestproof/commit/a3edd00b80c247dcc9bc01ce5a89a71b28a62ffb). Hashes matched for 57 files in the deployment scope and three systemd unit files. The existing gateway file contained one matching public route block before private authentication. The refresh timer was active and the most recent refresh process result was success. A successful process result alone cannot establish observation freshness.

The seven public pages at `/welcome`, `/atlas/geta`, `/discovery`, `/visibility`, `/tour`, `/research` and `/guide` returned HTTPS 200. The Atlas and visibility scripts matched the installed revision over HTTPS. The root returned 401. No December study link was present on those pages.

A local rehearsal packaged the candidate by applying the review patch to its own base, then started separate loopback processes with a fixed synthetic report and clock. The public path list in each gateway fragment exactly matched its application. This exercised the Python services and route declarations. No live service restart or gateway reload was attempted.

| Phase | Verified result |
|---|---|
| Installed baseline | All 34 declared paths served the expected GET and HEAD responses. The study paths were absent. |
| Candidate with the study disabled | 36 declared paths. The study returned 404 and no study links appeared on the three entry pages. |
| Synthetic approval and withdrawal | Only `/study/geta` and `/assets/geta-study.js` were added. The study opened at its exact version. Withdrawing the fixture policy returned 410 on current and pinned links and removed the entry links. |
| Restored baseline | The 34 original paths reproduced the same status, body hashes, content type, content length, cache controls, ETags, content security and referrer headers. The original gateway fragment matched and the source fixture was unchanged. |

For any later authorized switch, recheck the release link, process and gateway before changing them. Keep an independent private copy of the active gateway configuration, including its existing protections. Validate the proposed configuration with the installed gateway. Start the study disabled. Only a current decision for the exact snapshot may enable it. On failure withdraw the study first, restore the saved route block and the original release using the [deployment runbook](../infrastructure/deployment/sentinel-visibility/README.md), then repeat the public page and protected-root checks. Never reinstate an expired grant. Do not change the demo database, case service or refresh schedule.

## Atlas regression checks

Opening evidence used to stretch the map. The map now has an independent desktop height, a scrollable inspector and a status message that follows the controls when they wrap. The map loads its local assets together, bounds the drawing buffer and reports terrain readiness after the elevation source has loaded and the map is idle. A timeout keeps the 2D evidence available.

With Node 20, Playwright Core, Chromium and the project's Python environment installed, leave `FORESTPROOF_PUBLIC_ORIGIN` and `FORESTPROOF_GETA_STUDY_DIR` unset. Run `node apps/web/scripts/smoke-public-atlas.mjs` and `node apps/web/scripts/smoke-public-archive.mjs` from the checkout. The launcher requests Direct3D 11 on Windows and SwiftShader elsewhere. Set `FORESTPROOF_ATLAS_RENDERER=swiftshader` for the slow software path. Local Windows checks used Direct3D 11. The earlier forced software renderer timed out on this laptop. Mobile widths are Chromium simulations. The phone study uses six uncoached first-time visitors on physical devices. Start with the deployed home page before showing any local revision. Use the [test plan](../execution/NEXT_ACTIONS.md) and keep the facilitator key out of view.

## Checklist for each release

Repeat the following checks for any new release. The December decision applies to the version above only.

- [ ] Owner confirms the public area label and block precision, permitted derivatives, credit, summary sharing, retention including backups, correction contact and withdrawal process. Record the applicable terms, scope, named reviewer and date. Keep any real decision outside Git. The example schema and tests grant no rights.
- [ ] Independently inspect the maps and exact image pairing. Record last available negative check, first positive check, source processing time when supported, capture, retrieval, build, successful check and eventual publication separately. Leave unavailable times unknown. Provider object modification time alone cannot establish publication time.
- [ ] Build outside the web root. Keep only reviewed projections in a separate read-only delivery directory. No directory configured means disabled. An authorized operator would need a separate `FORESTPROOF_GETA_STUDY_DIR`, a current `rights.json` and an explicit activation. Read `study_snapshot.authorize` for the exact schema. Required booleans cover area, images, masks, counts, citation and retention. Summary copying is a separate grant. Both policy and individual version expiry apply on every request. The owner must protect the integrity of that policy file. The code does not authenticate the signatory.
- [ ] For an authorized rehearsal, verify the projection digest and grant first. Only `activate` switches `current.json` via same-directory atomic replacement. Keep publication time in the operator log. Test the full URL with its query and fragment. Verify headers, GET and HEAD, rejection of unrelated paths and absence of third-party traffic. Changing the current pointer does not withdraw an old version. Remove its grant first to block old links. Expired or missing versions return unavailable. Rollback requires an independently permitted intact version. Offline copies already obtained cannot be remotely recalled.
- [x] Retrieve and restore the real encrypted study from an independent destination into isolation. Verify the digest and reopen the exact comparison.
- [ ] Test recovery on a separate device with the independently held key. Before publication recheck current rights separately. Study recovery does not test case recovery.
- [ ] Get separate, explicit human release approval before any further production change. Verify the protected routes and preserve the separate refresh schedule.

## Prospective work with separate approval

The rolling 48 MiB and three-minute limits remain intact. A colour worker needs approved request, retry, transfer, time, storage and cost limits before use. The transport-independent range guard requires an exact ETag, length, 206 and Content-Range. Reject redirects, recompute hashes and charge failed reservations. Cache repeated blocks. No automatic retries or configured live transport. Reuse the original SCL bytes where permitted. Bind the transport to a checked object and enforce deadlines while reading. Do not enable recurring use from a successful replay.

For a later 30-day trial, fix the first UTC slot before collection. The proposed accounting CLI is `python -m tools.sentinel_visibility.study_trial FIRST_UTC PRIVATE_LOG.jsonl`. Use one row per attempted slot. Missing rows count as absences. Each row contains slot, attempted, outcome (success, cloudy, unchanged or failed), and the numeric counters named in TOTALS, PEAKS and VIOLATIONS in the module. Keep retries inside the slot. Log availability bounds, new usable points by block, age and gaps, baseline lag, useful pair, missing images, operator time and failure details separately. Use `availability` to bracket alternate twice-daily discovery assuming continuous availability between observations. Unbounded or intermittent intervals remain unknown. Never add calls to test a scheduling theory.

The optional check status projection contains attempted, checked and outcome. The candidate recomputes elapsed time on read, flags checks older than 13 hours and describes failures separately. This one-hour grace period is provisional. Automatic logging, a schedule and freshness commitments are out of scope.

Proposed internal review thresholds are 60 slots reconciled, 57 or more successful checks, zero silent stale states, mismatched images, unauthorized disclosures or cap violations, one independent restore and evidence of a useful revisit. Extend observation if the period has too few passes. These targets remain unmeasured.

With consent, counterbalance the existing explorer and candidate across four practitioners and two residents. Use equivalent blocks, an obscured pair and a missing image. Time unaided answers about last use, a valid comparison and uncertainty. Aim for five of six correct within 60 seconds, zero forest-loss interpretations and at least two practitioners returning voluntarily across the next two real briefing opportunities. Record the previous workflow, actual minutes saved and whether each visit was prompted. Avoid exact sensitive sites.

## Separate research backlog

| Work | Evidence and next decision |
|---|---|
| GNW integrated alerts and RADD | Grouped results cannot establish incidents. Row access remains unresolved. Review source authorization, coverage and costs separately. |
| NASA HLS | Keep private sampled observations and the case work on their own release path. A successful download alone cannot qualify monitoring. |
| Copernicus openEO and radar | A small authenticated byte read succeeded. Cost estimation remained unsupported in the reviewed run. Separate radar experiments do not validate a detector. |
| Operational case pilot | Require a safe area, forest reference, independent regional event and stable control labels, calibrated methods, isolated owner access, tested case recovery, review capacity, recorded action and follow-up. Resolve corrections, redaction, escalation and service ownership before alerts. |
