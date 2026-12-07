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

[Reproduce the bounded CMR query](https://cmr.earthdata.nasa.gov/search/granules.json?collection_concept_id=C2746980408-LPCLOUD&bounding_box=36.60%2C-0.49%2C36.63%2C-0.46&temporal=2026-11-04T00%3A00%3A00Z%2C2026-12-07T23%3A59%3A59Z&sort_key=-start_date&page_size=100). This is catalog footprint metadata only. No alert raster or alert-record rows were downloaded or queried, and no pixel validity, current alert status, cause or field condition has been established. The new acquisition makes a private follow-up analysis possible; it does not determine or change the owner's case disposition. FP-RESEARCH-001 remains an owner-reviewed historical research case with a follow-up date of 23 November.

NASA source-use language still needs careful handling before external publication: the existing source evaluation records differing NASA catalog and AWS Registry license descriptions. Keep any new pixel analysis private until the intended reuse and attribution are clear.

## Source cost, access and area

The unauthenticated RADD dataset metadata endpoint still reports alert release v20261129 with content date 29 November 2026 and metadata updated on 2 December. Its coverage dataset alias points to release v20240704. This was metadata-only; no MyGNW API key was used and no alert records were queried.

WUR lists RADD data under CC BY 4.0. That dataset license does not set the Global Nature Watch API fee or quota. The published API guide says API keys normally expire after one year, keys without an allowed domain receive the lowest rate-limit tier, and users should contact WRI if their quota is inadequate; it does not publish a price or numeric quota. WUR's approximate USD 0.0075/km²/month EECU figure is a producer-side Earth Engine compute estimate, not a ForestProof or GNW API quote. See [WUR RADD guidance](https://www.wur.nl/en/research/products-services/radd-forest-disturbance-alert), [GNW terms](https://globalnaturewatch.org/terms/) and [GFW API key guide](https://globalnaturewatch.org/help/developers/guides/create-and-use-an-api-key/).

The [official Kenya NFMS-FIP boundary page](https://nfms.kenyaforestservice.org/forest-data-maps/forest-boundaries-and-gazetted-forests?tab=boundary-map) lists a boundary map as available. Its [terms page](https://nfms.kenyaforestservice.org/legal/terms-of-use) says terms will be published once approved by KFS; the NFMS FAQ says reuse depends on each dataset's license, attribution, access classification and KFS policy. We therefore do not treat that map as permission to redistribute an official boundary. The owner-selected research envelope can still be used for internal, clearly labelled research; it must not be described as the legal Geta Forest boundary.

## Launch decision and next actions

**Ready to share:** the labelled research and education preview.

**Not ready to launch as a public live forest-monitoring service.** A live launch still needs a clearly defined, permitted operating area; a source with repeat useful pixels and confirmed cost/quota/reuse; owner authentication and isolated durable live storage; idempotent ingestion and source receipts; one genuine observation through owner review and follow-up; and an independent restore of the ledger and permitted original evidence.

1. Delete the temporary plaintext restore file after inspection, preserving the encrypted backup and original ledger.
2. Verify that the Bitwarden recovery phrase can be retrieved from a separate device without sharing it.
3. For the historical case follow-up, download the matching 5 December T36MZE `VEG-DIST-STATUS`, `VEG-DIST-DATE`, `VEG-LAST-DATE` and `DATA-MASK` layers, then run `tools/nasa_dist_research/inspect_dist_layers.py --private-point`. Enter the case sample only into its hidden local prompt. The new mode omits coordinates and pixel indices, but the full report includes local file hashes and must remain private. Let the owner decide any case disposition.
4. Keep the GNW API key unused until API cost/quota and intended-use terms are established. Decide whether the operating area is an owner-defined research AOI or a separately licensed official boundary.
5. Only after those gates pass, implement the live feed and owner workflow with storage isolated from DEMO, then verify backup and public-field access controls before a limited pilot.

No credentials, API keys, recovery phrases, private notes, source receipts or private hashes are included here.
