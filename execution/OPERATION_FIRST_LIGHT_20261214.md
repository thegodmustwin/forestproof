# Operation First Light — local source replay — 14 December 2026

## Result

The owner supplied the public NASA CMR UMM record for granule `OPERA_L3_DIST-ALERT-HLS_T37MBV_20261205T074253Z_20261207T050657Z_L8_30_v1`. It is a catalog record, not the protected `.cmr.json` package sidecar. Its acquisition began 5 Dec 2026 07:42:53 UTC; CMR recorded production on 7 Dec 05:06:57 UTC, tile `37MBV`, `HORIZONTAL_CS_CODE="Null"`, UTM zone 37, upper-left origin `(199980, 0)`, 43% cloud cover, and 85% `SPATIAL_COVERAGE`. Its data links point to `lp-prod-protected`. The four matching TIFF layers were already in Downloads. Metadata for two other locally available scene sets was retrieved read-only; no raster was uploaded or transferred.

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

## Access, reuse and cross-border handling gate

### Updated access finding — 14 December 2026

The current AWS Open Data Registry entry explicitly labels its `lp-protected/OPERA_L3_DIST-ALERT-HLS_V1.001` resource `ControlledAccess` and points to LP DAAC's Earthdata-authenticated `/s3credentials` endpoint. It lists `RequesterPays: false` and CC BY 4.0. This explains why a credential-free 403 is consistent with the published access design. The owner-supplied CMR UMM links the tested granule under a different `lp-prod-protected/...V1` path, so the previous 403 probes against the registry path are not a test of that exact CMR object. See the official [AWS Registry entry](https://github.com/awslabs/open-data-registry/blob/main/datasets/nasa-operal3dist-alert-hlsv1.yaml), [LP DAAC credential guide](https://data.lpdaac.earthdatacloud.nasa.gov/s3credentialsREADME), and [Cumulus Distribution API docs](https://nasa.github.io/cumulus-distribution-api/).

The prepared [`check_lpdaac_access.ps1`](../tools/nasa_dist_research/check_lpdaac_access.ps1) performs a minimal, local, metadata-only access check. It uses a native Windows credential prompt for Earthdata Login, never stores the password, requests temporary S3 credentials in process memory, and sends two `HEAD` requests to the exact metadata sidecar and vegetation status TIFF URLs published in the supplied CMR record using the Earthdata access cookie. The temporary S3 keys are not used to sign those requests. It does not fetch a raster or alert record, create a token, write credentials, or upload anything. The documented temporary AWS credentials are valid for one hour.

**Owner-run result — 14 December 2026:** Earthdata authentication succeeded and temporary credentials were held in memory only. Both exact object HEAD checks first returned HTTP 303 to `d1nklfio7vscoe.cloudfront.net`; after allowing only this exact CloudFront host, HTTPS, and the default port, a rerun returned HTTP 200 for the `.cmr.json` sidecar and vegetation status TIFF. No response body or file was retrieved or saved. The checks establish that this account could read metadata for both objects at that moment. They do not establish permission to store, process, retain, or publish the source or derivatives.

This check addresses only whether that Earthdata account can retrieve object metadata now. It does not resolve the separate Product Specification export-control notice or determine whether ForestProof may process, retain, move to Kenya, attribute, or publish source/derived content. CC BY 4.0 and `RequesterPays: false` are relevant provider metadata, not a complete legal or operating-cost determination. No provider activation, dataset transfer, deployment, paid service, or public live-data release has occurred.

The [AWS Open Data Registry](https://github.com/awslabs/open-data-registry/blob/main/datasets/nasa-operal3dist-alert-hlsv1.yaml) labels V1 **CC BY 4.0**, lists `lp-protected/OPERA_L3_DIST-ALERT-HLS_V1.001` in `us-west-2`, says `RequesterPays: false`, and points to [LP DAAC's Earthdata Cloud temporary-credential endpoint](https://data.lpdaac.earthdatacloud.nasa.gov/s3credentialsREADME). The supplied CMR UMM record links the exact granule and its `.cmr.json` metadata in the separate `lp-prod-protected` bucket, plus the LP DAAC `/s3credentials` endpoint. A credential-free HTTPS HEAD to the exact `.cmr.json` HTTPS path returned HTTP 303; no redirect was followed, no credentials were supplied, and no response body was retrieved. A later authenticated metadata-only check on 14 December returned HTTP 200 for both exact objects; no response body was retrieved.

Two no-sign HEAD requests to constructed exact-granule keys under the AWS Registry's `lp-protected/OPERA_L3_DIST-ALERT-HLS_V1.001` path (the CMR-linked `.cmr.json` filename and the `VEG-DIST-STATUS.tif` filename) returned HTTP 403. These checks retrieved no raster bytes. The paths were constructed by matching the registry prefix to the supplied UMM granule ID, and 403 does not distinguish a missing/mismatched object key from access denial; no anonymous access route is qualified. The [product specification](https://lpdaac.usgs.gov/documents/1766/OPERA_DIST_HLS_Product_Specification_V1.pdf) separately repeats that technical data is controlled under U.S. Export Regulations and release to foreign persons may require authorization. No legal conclusion has been made about which notice or access condition applies to ForestProof, the product copies, derived outputs, storage in Kenya, or public service. Before another raster is copied to Contabo or source-derived results are served, resolve this product-specific route and handling question, confirm retention/publication/attribution conditions, and estimate request, transfer, hosting and egress costs. No paid API or subscription was started, and no raster or sidecar was downloaded for this access check.

## Adapter correction

The public CMR records use the MGRS tile without the leading `T` present in the product filename, and publish `HORIZONTAL_CS_CODE="Null"`. The adapter now accepts that exact tile convention and has a narrow CRS fallback: it requires an EPSG code embedded in the status GeoTIFF, checks that its UTM zone matches the tile, compares the source CMR upper-left origin with the raster transform, and verifies that every layer shares the same CRS/grid. If CMR provides an EPSG code, that code must match the GeoTIFF. Reports state whether CRS provenance is `GEOTIFF_CMR_NULL` or `CMR_AND_GEOTIFF_MATCH`; a missing raster CRS still fails closed.

This follows the OPERA specification's MGRS spelling and the official HLS projected-grid convention. The EPSG hemisphere is read from the GeoTIFF, never inferred from a tile-name latitude letter. See the [OPERA DIST-HLS V1 specification](https://lpdaac.usgs.gov/documents/1766/OPERA_DIST_HLS_Product_Specification_V1.pdf) and [NASA HLS data products](https://hls.gsfc.nasa.gov/data-products/).

## Meaning and limits

OPERA V1 codes 1–6 represent first, provisional or provider-confirmed algorithm states at two anomaly thresholds. Codes 7–8 are finished states, and code 0 means no disturbance. The word “confirmed” is the product's algorithm state, not field confirmation. The replay is one bounded research sample over the provisional Geta rectangle; it does not establish an official boundary, forest classification, cause, legal finding, field truth, ordinary update cadence, feed freshness, alert accuracy or public suitability. Counts from overlapping tiles must not be summed as a deduplicated area total.

The replay does not create source receipts, owner cases or LIVE observations. The NASA validator remains outside the production registry, no source policy is approved, no scheduler/provider connection is enabled, and nothing was deployed to Contabo. The synthetic DEMO path remains separate.

## Verification

- The focused OPERA adapter/replay suite passes 11 tests on Python 3.12; the full worker suite passes 72 tests; the API suite passes; owner-review passes 9 tests; recovery/retention passes 21 tests with 10 platform-specific skips. Python compileall and `git diff --check` pass.
- These are local Windows checks. The source replay and dependency fix are pushed to `codex/operation-first-light-nasa-hls`. Draft [PR #79](https://github.com/thegodmustwin/forestproof/pull/79) had all eight checks pass on code/catalog head `657a089`: [hosted run](https://github.com/thegodmustwin/forestproof/actions/runs/49224736942). The current branch adds a documentation clarification for the access-path mismatch; check PR #79 for the latest hosted status. The first hosted API run exposed missing `libexpat.so.1`; installing `libexpat1` fixed the Rasterio import check. The Docker image builds and its worker import check passes. Image size and startup impact remain unmeasured.
- The raster replays are offline. One run's elapsed time and Python-managed memory do not establish production hosting cost or latency; native GDAL/Rasterio memory is not included.

## Next gate

Next, resolve the mismatch between the CMR Earthdata-protected object path and the separately listed AWS `lp-protected` route; the advertised unsigned route returned HTTP 403 in this environment and remains unverified. Resolve applicable licensing, export/transfer handling, retention, publication and attribution conditions, and full access/hosting cost before downloading or transferring another raster batch. Then run a wider local pixel-usability and revision sample across the already cataloged dates. Only after these gates pass should an exact area policy and validator be approved. Owner authentication, deduplicated evidence storage, independent LIVE recovery and a genuine review/action/follow-up/dossier remain launch requirements.
