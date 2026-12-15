# Operation First Light — 15 December 2026

## Decision

Continue local-only OPERA DIST-HLS qualification. The two acquisition dates already on the owner's laptop show very different usable optical quality. That is a reason to keep testing the same bounded research area across more acquisitions, not a basis to claim dependable monitoring. The provisional Geta research rectangle is not an official or approved operating boundary.

## Latest transfer attempt — 15 December 2026

After two HTTP 401 attempts, the owner authenticated successfully. NASA supplied four T36MZE OPERA TIFF layers. The matching HLS Fmask request returned HTTP 200 with `Content-Type: binary/octet-stream`; the helper was updated to allow that exact label while still requiring transfer limits and a recognized TIFF signature before committing bytes. A retry completed all ten TIFF downloads and reused the four earlier verified files. It also saved the four public CMR metadata receipts and a local SHA-256 manifest. A separate inventory verified all fourteen manifest records, all TIFF signatures, and the absence of unmanifested/partial files. The sample remains owner-local research, not a live feed.

The bounded offline replay and HLS quality screen were run for both tiles. Both source grids and layer sets validated. In this acquisition, the OPERA data mask indicates that the provisional-area pixels are not land for algorithm assessment, while the matching HLS Fmask has no valid values in that area. Therefore the zero-candidate replay status cannot be interpreted as evidence that no disturbance occurred. NASA defines DATA-MASK as the pixels to which the algorithm is applied, based on source HLS Fmask, and code 0 as “Not land.” Detailed cell counts, hashes and raster-derived outputs were not saved to the repository; source-handling terms remain unresolved. The product specification also carries an export-control warning. Do not transfer the rasters to Contabo, GitHub or a public service pending source-handling clarification.

## Prior local quality checks

The same offline layer inspector and matching HLS Fmask were previously applied to two earlier acquisitions for both tiles. Those few samples showed date-to-date variation, but do not establish repeat coverage, normal usability, freshness, or a reliable refresh schedule. The screen excludes cloud, cloud/shadow adjacency, shadow, snow, water and high aerosol; it is a ForestProof research rule, not NASA's native alert eligibility or proof of forest cover. The two tile rows for one date share one acquisition and are not independent temporal observations. Detailed per-pixel counts, percentages, and raster-derived results remain local pending source-handling clarification.

## 12 December sample transfer — complete, owner-local

Public CMR metadata identifies a shared 12 December 2026 Landsat acquisition for the same two tiles. The OPERA layers were processed on 14 December, roughly 45 hours after acquisition. The matching HLS Fmask records use the same sensing time. The exact catalog records are [OPERA T36MZE](https://cmr.earthdata.nasa.gov/search/granules.umm_json?concept_id%5B%5D=G4455652346-LPCLOUD&page_size=1), [OPERA T37MBV](https://cmr.earthdata.nasa.gov/search/granules.umm_json?concept_id%5B%5D=G4455652403-LPCLOUD), [HLS T36MZE](https://cmr.earthdata.nasa.gov/search/granules.umm_json?concept_id%5B%5D=G4455436850-LPCLOUD), and [HLS T37MBV](https://cmr.earthdata.nasa.gov/search/granules.umm_json?concept_id%5B%5D=G4455434415-LPCLOUD). CMR documents exact granule searches by concept ID and related file URLs in its [search API guide](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html#granule-search-by-parameters).

The Windows-only `tools/nasa_dist_research/download_dec12_sample.ps1` helper prepares this fixed owner-local sample of eight OPERA TIFF layers, two matching HLS Fmask TIFFs and four public CMR metadata receipts. Its no-network plan and public CMR preflight passed before the owner authenticated locally. Early attempts exposed a Windows PowerShell manifest-replacement issue, an Earthdata redirect, and a generic `binary/octet-stream` label on one TIFF response. The helper was updated to use a same-folder manifest backup, safely recover verified staged receipts, permit only the observed redirect host and media type, and retain transfer limits, TIFF-signature checks and SHA-256 manifest validation. The owner then completed the download: six TIFFs were downloaded, four already verified TIFFs were reused, and all four CMR receipts were saved. The independent local audit matched every manifest length and SHA-256, validated all TIFF signatures and found no partial or unmanifested files. The full transfer and offline replay are complete; do not rerun the fixed sample unless refreshing it is explicitly needed. No source data have been transferred to a server, paid service activated, feed enabled or result published.

## Rights, cost and launch boundary

The [AWS Open Data Registry](https://registry.opendata.aws/nasa-operal3dist-alert-hlsv1/) lists CC BY 4.0 and RequesterPays: false. Those facts do not settle the separate export-control notice in the product specification, Kenya-hosted retention, transfer, attribution for ForestProof's exact presentation, or ongoing server and bandwidth costs. This bounded local download is research only; no source bytes should be copied to Contabo or served publicly until the handling and cost questions are resolved.

An owner-review-only [LP DAAC source-handling inquiry draft](../docs/OPERA_SOURCE_HANDLING_INQUIRY_DRAFT.md) is prepared. It has not been sent.

No live ingestion, live database, production owner authentication, public live-alert projection, field verification or new launch criterion has been completed. The public product remains a research preview; an owner-only live pilot and a public live launch are both not ready.

## Exact next action

The transfer and local validation are complete; do not download the fixed sample again. Keep the ten rasters and numerical replay output local. The next gate is to clarify source handling and export-control scope before any transfer, publication or external sharing. After that, extend the local acquisition comparison and qualify a radar alternative against the same area.
