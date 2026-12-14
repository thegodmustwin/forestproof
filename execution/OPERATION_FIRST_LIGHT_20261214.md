# Operation First Light — local source replay — 14 December 2026

## Result

The owner supplied the public NASA CMR UMM granule record for the 5 December 2026 T37MBV OPERA DIST-ALERT-HLS V1 scene. It is a CMR catalog record, not the protected `.cmr.json` package sidecar. The four matching TIFF layers were already in the owner's Downloads folder. Public CMR metadata for the locally present 3 November T37MBV scene and 5 December T36MZE scene was retrieved read-only; those small metadata responses were kept in the local temporary directory. No raster was uploaded or transferred.

The replay now passes for three complete local scene sets:

- T37MBV, 3 November 2026
- T37MBV, 5 December 2026
- T36MZE, 5 December 2026

The replay validated exact granule identity; CMR tile/origin; CRS; matching raster dimensions, transforms, layer types and fill values; asset bytes; source status/date semantics; and assessed land-mask state. On T37MBV, the two acquisitions are 32 days apart. An in-memory comparison matched exact canonical 30 m cell polygons and compared native status transitions. It emitted and saved no per-cell coordinates.

**The numeric aggregate outputs remain in the owner's review context and are not versioned here.** Source reuse, retention and export/handling terms have not been fully resolved; keep derived source results off public pages and out of further redistribution until that review is complete. Raw source rasters and CMR responses are not in this repository.

## Catalog metadata census — metadata only

A second, read-only CMR query was made on 14 December 2026 at approximately 06:02 UTC against collection `C2746980408-LPCLOUD` for `MGRS_TILE_ID` values `37MBV` and `36MZE`, from 1 October through 14 December. The official [CMR Search API](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html) documents these collection, temporal, and attribute filters. Reproducible queries: [T37MBV](https://cmr.earthdata.nasa.gov/search/granules.json?collection_concept_id=C2746980408-LPCLOUD&attribute%5B%5D=string%2CMGRS_TILE_ID%2C37MBV&temporal=2026-10-01T00%3A00%3A00Z%2C2026-12-15T00%3A00%3A00Z&page_size=2000&sort_key=-start_date) and [T36MZE](https://cmr.earthdata.nasa.gov/search/granules.json?collection_concept_id=C2746980408-LPCLOUD&attribute%5B%5D=string%2CMGRS_TILE_ID%2C36MZE&temporal=2026-10-01T00%3A00%3A00Z%2C2026-12-15T00%3A00%3A00Z&page_size=2000&sort_key=-start_date).

- T37MBV: 53 catalog granules on 41 distinct acquisition dates; the largest separation between represented dates was 5 days. T36MZE: 55 granules on 43 dates; largest separation was 6 days.
- Sensing-to-processing time parsed from the granule identifiers had a 47.6 h median, 184.2 h linearly interpolated 90th percentile and 450.4 h maximum for T37MBV; T36MZE was 48.2 h, 176.9 h and 285.6 h. One T37MBV Landsat 9 acquisition on 27 November has two processing versions (3 and 4 December). Do not count it as two independent observations.
- The latest granule in each tile was acquired on 12 December and processed around 05:00 UTC on 14 December; the catalog response snapshot was around 06:02 UTC.

These are CMR catalog metadata counts and filename timestamps only. They do not mean the entire tile, provisional area, or each date had cloud-free, land-assessed, usable alert pixels. The 5–6 day largest separations are gaps in the list of catalog acquisition dates, not measured gaps in operational alert delivery. Product-processing latency varies and one product was reprocessed. The three local raster replays remain the only pixel-level checks; no extra granule rasters were downloaded for this census.

## Adapter correction

The public CMR records use the MGRS tile without the leading `T` present in the product filename, and publish `HORIZONTAL_CS_CODE="Null"`. The adapter now accepts that exact tile convention and has a narrow CRS fallback: it requires an EPSG code embedded in the status GeoTIFF, checks that its UTM zone matches the tile, compares the source CMR upper-left origin with the raster transform, and verifies that every layer shares the same CRS/grid. If CMR provides an EPSG code, that code must match the GeoTIFF. Reports state whether CRS provenance is `GEOTIFF_CMR_NULL` or `CMR_AND_GEOTIFF_MATCH`; a missing raster CRS still fails closed.

This follows the OPERA specification's MGRS spelling and the official HLS projected-grid convention. The EPSG hemisphere is read from the GeoTIFF, never inferred from a tile-name latitude letter. See the [OPERA DIST-HLS V1 specification](https://lpdaac.usgs.gov/documents/1766/OPERA_DIST_HLS_Product_Specification_V1.pdf) and [NASA HLS data products](https://hls.gsfc.nasa.gov/data-products/).

## Meaning and limits

OPERA V1 codes 1–6 represent first, provisional or provider-confirmed algorithm states at two anomaly thresholds. Codes 7–8 are finished states, and code 0 means no disturbance. The word “confirmed” is the product's algorithm state, not field confirmation. The replay is one bounded research sample over the provisional Geta rectangle; it does not establish an official boundary, forest classification, cause, legal finding, field truth, ordinary update cadence, feed freshness, alert accuracy or public suitability. Counts from overlapping tiles must not be summed as a deduplicated area total.

The replay does not create source receipts, owner cases or LIVE observations. The NASA validator remains outside the production registry, no source policy is approved, no scheduler/provider connection is enabled, and nothing was deployed to Contabo. The synthetic DEMO path remains separate.

## Verification

- The focused OPERA adapter/replay suite passes 11 tests on Python 3.12; the full worker suite passes 72 tests; the API suite passes; owner-review passes 9 tests; recovery/retention passes 21 tests with 10 platform-specific skips. Python compileall and `git diff --check` pass.
- These are local Windows checks. The source replay and dependency fix are pushed to `codex/operation-first-light-nasa-hls`. Draft [PR #79](https://github.com/thegodmustwin/forestproof/pull/79) passes all eight checks on head `7c8a9a3`: [hosted run](https://github.com/thegodmustwin/forestproof/actions/runs/49223413551). The first hosted API run exposed missing `libexpat.so.1`; installing `libexpat1` fixed the Rasterio import check. The Docker image builds and its worker import check now passes. Image size and startup impact remain unmeasured.
- The raster replays are offline. One run's elapsed time and Python-managed memory do not establish production hosting cost or latency; native GDAL/Rasterio memory is not included.

## Next gate

Next, measure a catalog-level and locally useful multi-scene history for the same exact tile/area, including gaps, stale dates and late revisions; do not infer cadence from two dates. Then complete source terms, retention, attribution, access and total cost review before retaining more source bytes, approving an exact area policy, registering a validator or enabling LIVE. Owner authentication, deduplicated evidence storage, independent LIVE recovery and a genuine review/action/follow-up/dossier remain launch requirements.
