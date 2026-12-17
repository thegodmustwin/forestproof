# Copernicus free-data route: bounded catalogue check

**Checked:** 15 December 2026
**Purpose:** assess whether official Copernicus Sentinel catalogues offer a plausible no-subscription input for a small ForestProof research pilot.
**Research area:** provisional rectangle 36.60, -0.49, 36.63, -0.46. This is not an approved Geta boundary or operational area.

## Recommendation in one paragraph

Use the official Copernicus Data Space Ecosystem (CDSE) catalogue as the first no-subscription route to qualify, and keep the area and processing workload deliberately small. Discover observations from public STAC metadata, select one Sentinel-1 relative orbit so viewing geometry stays comparable, and test a bounded cloud-optimized GeoTIFF (COG) range read before downloading any full scene. Process with open-source tools on the already-owned host only after access, source-handling and server capacity are checked. Keep Sentinel-2 as an optical cross-check when local pixels are clear. ASF HyP3 Basic can be a useful finite-credit research comparison for radar terrain correction, but should not be the foundation of a service expected to run indefinitely.

This route can avoid a per-alert vendor subscription. It cannot make a public service literally free or inexhaustible: satellite observations have a cadence, CDSE applies finite quotas and service terms, a VPS consumes storage/CPU/bandwidth, backups need capacity, and upstream policy or availability may change.

## What was checked

Unauthenticated, read-only GET requests were made to the official CDSE STAC search endpoint for:

- Sentinel-1 GRD, 1 November through 15 December 2026 UTC.
- Sentinel-2 Level-2A, the same dates.
- Bounding box 36.60, -0.49, 36.63, -0.46; result limit 100.

Reproduce the metadata searches: [Sentinel-1 GRD query](https://stac.dataspace.copernicus.eu/v1/search?collections=sentinel-1-grd&bbox=36.60%2C-0.49%2C36.63%2C-0.46&datetime=2026-11-01T00%3A00%3A00Z%2F2026-12-15T23%3A59%3A59Z&limit=100) · [Sentinel-2 L2A query](https://stac.dataspace.copernicus.eu/v1/search?collections=sentinel-2-l2a&bbox=36.60%2C-0.49%2C36.63%2C-0.46&datetime=2026-11-01T00%3A00%3A00Z%2F2026-12-15T23%3A59%3A59Z&limit=100).

The requests returned catalogue metadata only. No account, credential, image pixel, alert record or paid service was used. A footprint match means the catalogue geometry intersects the rectangle; it does not prove that a pixel is forest, clear, valid, or suitable for detecting change.

## Catalogue results

### Sentinel-1 radar

The search returned 15 intersecting scene footprints on 15 acquisition dates, from 2 November to 13 December. They belong to four relative-orbit tracks:

| Direction / relative orbit | Acquisition dates in the check |
| --- | --- |
| Ascending 57 | 6, 18, 30 November; 12 December |
| Ascending 130 | 11, 23 November; 5 December |
| Descending 79 | 2, 14, 26 November; 8 December |
| Descending 152 | 7, 19 November; 1, 13 December |

Each consistently repeated track returned about every 12 days in this window. Combining all tracks makes the calendar look more frequent, but mixes look angles and directions; that can make change comparisons less coherent. For a first radar experiment, compare a single relative orbit with its own earlier acquisitions and matched stable controls.

The catalogue's asset-size metadata reported about 547–662 MB for each polarization asset, or roughly 1.1–1.2 GB for a full VV+VH scene. Four full scenes from one track would therefore be roughly 4.5–5 GB. That is a full-file upper-bound estimate, not a measured cost for a small rectangle. The assets are described as COGs, so an HTTP byte-range window may transfer much less. **That saving has not yet been demonstrated.** A no-auth HEAD probe returned 405, which only says that this request method was unsupported; it does not prove whether authenticated range GETs work.

For the 15 catalog records, the listed catalogue-creation time was 1.16–6.68 hours after acquisition (median 1.75 hours). This is a small historical metadata sample, not a delivery promise, observation-quality result or public freshness guarantee.

### Sentinel-2 optical context

The search returned 22 Level-2A tile items over 11 dates, usually the two intersecting tiles T36MZE and T37MBV. The catalogue-listed SCL_20m assets total about 35 MiB across those 22 items; the individual assets were approximately 0.28–2.88 MB.

Scene-wide cloud percentages describe each whole tile, not the local research rectangle. The latest 13 December tiles reported around 3% cloud at tile scale, but this says nothing definitive about cloud at the specific points ForestProof would assess. A bounded local quality read is still required.

## Free and low-cost route comparison

| Route | What is free or open | Limits and hidden cost | Role for ForestProof |
| --- | --- | --- | --- |
| Official CDSE Sentinel data | Sentinel data are described as free and open under the Copernicus legal notice, with attribution. Public STAC search works without sign-in. | An account is required to access EO assets. CDSE quotas and availability conditions apply. Full-scene data can be large; actual range-read bytes, VPS CPU, storage, backup and egress cost are not yet measured. | Preferred source-access route to qualify. Start with one area, one orbit and a range-read test. |
| ASF HyP3 Basic | NASA-funded, Earthdata Login access includes a limited monthly credit allocation for selected processing jobs. | Current documentation lists 8,000 credits/month, products expire after 14 days, and jobs use a shared queue. The allocation depends on NASA funding and can change. Jobs, metadata and products can be publicly visible to HyP3 users. | Optional research benchmark for RTC, not an indefinite or private production dependency. Never put private case details in a job name. |
| RADD through GNW API | The RADD dataset is CC BY 4.0; the underlying dataset is a valuable candidate where its baseline covers the area. | Dataset license does not establish API price, quota, domain rules, coverage or permitted publication through the API. These are still unverified. | Keep as an alternative; do not activate or schedule API requests until those terms are known. |
| Earth Search / third-party mirrors | Convenient catalogue and cloud-hosted access may be available. | The mirror metadata reviewed for this project labels relevant collections proprietary while linking indirectly to Copernicus terms; the mismatch and service guarantees need resolution. | Do not make a public production dependency until lineage and terms are reconciled. |

Relevant primary sources:

- [Copernicus Sentinel Data Legal Notice](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice): open use requires the prescribed source acknowledgement; adapted data must be identified.
- [CDSE Terms and Conditions](https://dataspace.copernicus.eu/terms-and-conditions): Sentinel data access, account and service conditions. Portal services are not an unconditional uptime guarantee.
- [CDSE quotas](https://documentation.dataspace.copernicus.eu/Quotas.html): the current documentation lists finite service limits, including 12 TB rolling 30-day transfer for specified access routes and 50,000 direct HTTP COG requests per month. These are platform-wide limits subject to change, not a per-project allowance or guaranteed capacity.
- [ASF HyP3 Basic](https://hyp3-docs.asf.alaska.edu/about/hyp3_basic/), [credit costs](https://hyp3-docs.asf.alaska.edu/using/credits/), [product support](https://hyp3-docs.asf.alaska.edu/products/), and [usage guidance](https://hyp3-docs.asf.alaska.edu/usage_guidelines/).
- [RADD product and license](https://www.wur.nl/en/research/products-services/radd-forest-disturbance-alert) and [GNW API key guide](https://globalnaturewatch.org/help/developers/guides/create-and-use-an-api-key/).

## What “inexhaustible” can realistically mean

The sustainable advantage is not an unlimited free feed. It is an architecture that can keep working if one source, quota or grant ends:

1. **Use open, replaceable inputs.** Keep source adapters behind one ForestProof observation contract; never make a single provider's format the database schema.
2. **Spend bytes only where useful.** Discover scenes with metadata, request only the small area and layers required, cap bytes and requests, cache by source identity, and avoid duplicate downloads.
3. **Keep computation proportional to the question.** Start with one small research area and one same-orbit radar series. Expand only after a detector beats stable controls and a documented change target.
4. **Retain compact, auditable evidence.** Preserve the source identity, acquisition and publication times, processing version, checks, attribution and bounded receipt needed to reproduce a case. Do not retain whole scenes forever by default; define a reviewed retention policy first.
5. **Make gaps visible.** “No usable observation” and “source unavailable” must never become “no disturbance.” Publish observation age and uncertainty, not an invented continuous feed.
6. **Avoid avoidable subscriptions.** Use open data and open-source processing on the existing VPS if measured resource use fits. Treat domain registration, storage, backups, network egress and operator time as real costs even when the imagery itself has no subscription price.
7. **Preserve an exit route.** Keep adapters, derived records, policy, source citations and backups portable; make provider replacement a planned capability, not an emergency rewrite.

## Next bounded experiment

The catalogue check supports proceeding to a measured, account-backed qualification test, not activating live monitoring:

1. Verify whether the owner already has a CDSE account. Earthdata Login is a different account and does not automatically authenticate CDSE.
2. Select one Sentinel-1 relative orbit and at most two acquisitions initially; choose a same-season reference and a documented change/control pair before scaling to four scenes.
3. With the owner's local CDSE sign-in, test one small authenticated COG byte range and record bytes transferred, status, asset identity and reproducibility. Do not fetch a full granule. If the service will not support safe bounded reads, stop and compare an available processing route before increasing the workload.
4. Inspect a small Sentinel-2 SCL window at the same area and dates; report local valid/clear fractions and missingness without presenting tile-wide cloud statistics as local truth.
5. Benchmark processing time and peak memory on the intended host or a CI-equivalent environment before scheduling anything. Record the measured costs and include an emergency stop and request/byte budget.
6. Run the radar method against a documented change and matched stable controls. No threshold or public alert should be selected from this catalogue census alone.

The owner will need to complete only the private account sign-in when that test is prepared. No password, token or key should be sent in chat. No source data should be copied to Contabo until CDSE access/terms, local test results, server security and storage/retention choices have been reviewed.

## Current decision

**Preferred low-cost research path:** official CDSE catalog + one small same-orbit Sentinel-1 COG range-read experiment, with Sentinel-2 used as optical context.
**Optional helper:** HyP3 Basic for a small, non-sensitive RTC comparison, with its credit, expiry and public-visibility limits acknowledged.
**Not yet approved:** automated polling, public alerts, full-scene ingestion, transfer of source files to Contabo, a production source/area policy, or a claim of continuous monitoring.

This is a metadata qualification report. It does not establish usable local pixels, detector accuracy, user demand, legal boundary, source-handling approval, production access, uptime, or launch readiness.

## Follow-up: the COG route and local range probe — 16 December 2026

A fresh public STAC query covering the most recent 45 days selected the 13 December 2026 Sentinel-1 GRD COG item on relative orbit 152. Its `vv` and `vh` assets are `s3://eodata/...` object references; its generic HTTPS `Product` asset is a product download route and is not appropriate for a byte-range COG check. The official CDSE documentation describes the S3 endpoint as `eodata.dataspace.copernicus.eu`, requires account-generated S3 credentials, and provides a key-manager API for creating and deleting temporary credentials. The read path uses the documented SigV4 S3 region value `default`.

`tools/copernicus_direct_research/probe_sentinel1_range.ps1` selects the latest public VV COG and can run in two modes. `-MetadataOnly` makes no login, credential-manager, or image-data request. Normal mode checks for an isolated Python 3.12 virtual environment with the pinned Boto3 SDK before it asks for login, obtains an OAuth token in memory, requests one temporary S3 credential, waits five seconds as in the official CDSE example, and passes the credential to a bounded helper over stdin. Boto3 signs and sends one `bytes=0-16383` GET to the fixed S3 host. The helper does not write the COG or print credentials, URLs, paths or error bodies; it reports only an allowlisted error code. The PowerShell wrapper attempts key revocation in a `finally` block. If revocation cannot be confirmed, the owner must revoke the key in CDSE before further work.

**Owner-run results:** both CDSE password exchanges succeeded, both temporary S3 credentials were created and confirmed revoked, and both bounded GETs returned HTTP 403. The second returned `SignatureDoesNotMatch` after the five-second wait. The helper read/saved no image bytes. This points to S3 signing or provider-side signature validation, rather than the account password. The current candidate replaces hand-written SigV4 with the Boto3 SDK used in CDSE's documented access example, installing it only in an isolated local Python environment to distinguish those causes. The revised SDK helper passed both hosted workflows, but has not yet been owner-run; its one-time dependency setup, HTTP 206 result, range byte count, GeoTIFF signature, local pixels, and detector suitability remain unverified. See the [helper runbook](../tools/copernicus_direct_research/README.md).

**Boto3 diagnostic follow-up:** the first displayed owner run after installing the isolated SDK reached the public catalogue match, then printed the wrapper's generic failure. The screenshot contains no credential-prompt, authentication, key-manager, range-request, or revocation output. It does not show a password rejection. Because the prior catch suppressed the failure stage, the precise local error and any cleanup state cannot be proven from that capture. The wrapper now prints only a fixed stage label and sanitized exception class for unexpected errors. The next run should stop at the stage it reports; enter CDSE credentials only if the masked Windows prompt appears, and share only the final status plus any cleanup line.

The next owner run localized the error to the isolated Boto3 import check (`RemoteException`), before the credential prompt. A direct local import from the configured `%LOCALAPPDATA%` environment returned version `1.45.0` successfully, confirming that the pinned package is present. The wrapper now launches this non-network preflight through .NET process stream capture to avoid native-command error handling in Windows PowerShell. No CDSE credential or temporary key was requested in the captured run; authenticated range access remains untested.

## Owner result and calibration boundary — 16 December 2026

The owner subsequently ran the updated Boto3 probe. It authenticated, received a temporary S3 credential, requested the 13 December 2026 Sentinel-1C VV COG on descending relative orbit 152, and received HTTP 206 for exactly 16,384 bytes. The TIFF header signature passed, and the helper confirmed credential revocation. It saved no image bytes, password, token, or key. The header-range access check is now complete; the older error sequence above is historical.

Public STAC also shows the 1 December Sentinel-1C scene on that same relative orbit, 12 days earlier. This is a candidate pair, not proof that both scenes contain usable local pixels. CDSE's COG_SAFE documentation describes format conversion of original measurement TIFFs, not radiometric calibration. ESA's Sentinel-1 product specification requires calibration LUTs and separately covers thermal-noise removal. Raw pixel samples must not be treated as dB backscatter or used directly for a change threshold.

The next bounded study is the fixed CDSE openEO sigma0-ellipsoid comparison in `tools/copernicus_direct_research/run_s1_pair_openeo.py`. It creates an unstarted job, shows a current estimate, and requires the owner to type `RUN` locally before consuming account quota. It keeps the derived crop under local app data and caps downloads at 16 MiB. No openEO processing job has been started and no derived crop has been downloaded. See the [dated execution checkpoint](../execution/CDSE_SENTINEL1_RANGE_20261216.md) and [runbook](../tools/copernicus_direct_research/README.md).
