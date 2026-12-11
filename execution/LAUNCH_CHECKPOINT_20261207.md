# ForestProof launch checkpoint — 7 December 2026

This is the current operational handoff. The 6 December checkpoint and older dated sections remain historical evidence.

## What the public site is today

The [ForestProof research preview](https://vmi3711898.contaboserver.net/welcome) is shareable as an educational product. Its Sentinel-2 visibility page reports usable optical coverage for dated scenes; it is not a forest-disturbance alert feed. The practice investigation is fictional. The research rectangle around Geta remains provisional and is not an official forest boundary.

## Owner-review recovery

The encrypted owner-review ledger was restored from removable storage to a new local file. The restore tool validated the encrypted envelope, SQLite integrity, archived documents and review linkage. A separate read-only check confirmed FP-RESEARCH-001, one saved owner review with a follow-up, and that the source receipt bytes match the original ledger. Private notes and hashes were not printed.

This proves same-computer restore from removable storage. It does not prove recovery after laptop/profile loss or access to the recovery phrase from another device. The ledger does not contain the ten original NASA rasters or the website/server deployment. A plaintext test restore remains locally and should be deleted after inspection; it is not in GitHub.

## NASA follow-up catalog check

A public, metadata-only NASA CMR query for collection C2746980408-LPCLOUD and the provisional rectangle (36.60, -0.49, 36.63, -0.46), from 4 November through 7 December UTC, returned 24 footprint-intersecting granule entries on 12 acquisition dates: 8, 10, 18, 19, 20, 23, 26, 27, 28 and 30 November, and 3 and 5 December.

The newest pair is the 5 December acquisition at 07:42:53 UTC:

- T36MZE: granule G4442823724-LPCLOUD; product generation timestamp 7 December 02:01:23 UTC.
- T37MBV: granule G4442926443-LPCLOUD; product generation timestamp 7 December 05:06:57 UTC.

[Reproduce the bounded CMR query](https://cmr.earthdata.nasa.gov/search/granules.json?collection_concept_id=C2746980408-LPCLOUD&bounding_box=36.60%2C-0.49%2C36.63%2C-0.46&temporal=2026-11-04T00%3A00%3A00Z%2C2026-12-07T23%3A59%3A59Z&sort_key=-start_date&page_size=100). This CMR step is footprint metadata only; it did not query alert rasters or record rows, and it establishes no pixel validity, current status, cause or field condition. Separate local raster checks now cover both tiles on 3 November and 5 December. They do not determine or change the owner's case disposition. FP-RESEARCH-001 remains an owner-reviewed historical research case with a follow-up date of 23 November.

## Private raster follow-up and QA interpretation — 7 December

A bounded local aggregate check used both T36MZE and T37MBV DIST-HLS inputs and their matching HLS Fmask for the 3 November and 5 December acquisitions. All four tile/date combinations passed filename, layer, grid and data-type validation. Each tile/date selection contained 12,432 pixel centres; the overlapping tile counts are not additive, and a deduplicated mosaic has not been calculated. The conservative HLS screen passed 237 centres per tile on 3 November and 12,339 per tile on 5 December. Twelve November centres per tile lacked a usable Fmask value; none were missing in the December sample. The clear contrast between these two dates is not a cadence, alert accuracy, or freshness estimate.

A separate private point-level follow-up reconstructed the original FP-RESEARCH-001 sample in memory from the owner-held selector and reproduced the November source values. Both December tiles assessed that point and retained a below-50% vegetation-anomaly classification, while differing between provisional and confirmed source confidence. The sample passed the HLS research screen. These are algorithm outputs, not a field finding or cause attribution; the disagreement should remain open for human review. The owner disposition has not changed. Exact values, coordinates, file hashes and full output remain local and are not included here.

Review against the April 2026 HLS User Guide caught and corrected the human-readable aerosol label: Fmask QA value 64 has aerosol code 1, which means **low aerosol**. This label correction does not change the conservative research screen, which excludes high aerosol rather than low/medium aerosol. The offline checker now reports both numeric codes and names, with regression tests for all four levels. It remains a local research tool, not an ingestion adapter.

NASA access and reuse evidence is now documented in `docs/DIRECT_SOURCE_EVALUATION.md`: the product-specific AWS listing gives CC BY 4.0, no subscription and no requester-pays charge; the README preserves citation and modified-Copernicus attribution. Contabo operating costs and repeat usable coverage remain unmeasured. Keep private pixel details out of public files.

## Source cost, access and area

The unauthenticated RADD dataset metadata endpoint still reports alert release v20261129 with content date 29 November 2026 and metadata updated on 2 December. Its coverage dataset alias points to release v20240704. This was metadata-only; no MyGNW API key was used and no alert records were queried.

WUR lists RADD data under CC BY 4.0. That dataset license does not set the Global Nature Watch API fee or quota. The published API guide says API keys normally expire after one year, keys without an allowed domain receive the lowest rate-limit tier, and users should contact WRI if their quota is inadequate; it does not publish a price or numeric quota. WUR's approximate USD 0.0075/km²/month EECU figure is a producer-side Earth Engine compute estimate, not a ForestProof or GNW API quote. See [WUR RADD guidance](https://www.wur.nl/en/research/products-services/radd-forest-disturbance-alert), [GNW terms](https://globalnaturewatch.org/terms/) and [GFW API key guide](https://globalnaturewatch.org/help/developers/guides/create-and-use-an-api-key/).

The [official Kenya NFMS-FIP boundary page](https://nfms.kenyaforestservice.org/forest-data-maps/forest-boundaries-and-gazetted-forests?tab=boundary-map) lists a boundary map as available. Its [terms page](https://nfms.kenyaforestservice.org/legal/terms-of-use) says terms will be published once approved by KFS; the NFMS FAQ says reuse depends on each dataset's license, attribution, access classification and KFS policy. We therefore do not treat that map as permission to redistribute an official boundary. The owner-selected research envelope can still be used for internal, clearly labelled research; it must not be described as the legal Geta Forest boundary.

## Launch decision and next actions

**Ready to share:** the labelled research and education preview.

**Not ready to launch as a public live forest-monitoring service.** A live launch still needs a clearly defined, permitted operating area; a source with repeat useful pixels and confirmed cost/quota/reuse; owner authentication and isolated durable live storage; idempotent ingestion and source receipts; one genuine observation through owner review and follow-up; and an independent restore of the ledger and permitted original evidence.

1. Delete the temporary plaintext restore file after inspection, preserving the encrypted backup and original ledger.
2. Verify that the Bitwarden recovery phrase can be retrieved from a separate device without sharing it.
3. Review the private 5 December FP-RESEARCH-001 point follow-up in the owner workspace. The two overlapping tiles disagree on source confidence, so keep the case open unless new independent evidence supports a different decision. Record the dated source note and a new follow-up under the owner's name; do not send the point or exact pixel output to chat or GitHub. In parallel, extend the paired local check to additional CMR-listed dates with matching HLS quality inputs, including low-visibility passes, report per-tile denominators separately, and measure source generation lag.
4. Keep the GNW key unused. NASA DIST-HLS is first for bounded qualification, but LIVE still needs an honestly described operating AOI, repeated usable observations, source receipts, restart-safe refresh, measured Contabo costs, person-level authentication, isolated durable storage and independent recovery.
5. After those gates pass, complete one permitted observation through owner review and follow-up, then verify the attributed public projection and private-route protection. Do not automatically change the owner's disposition.

No credentials, API keys, recovery phrases, private notes, source receipts or private hashes are included here.
