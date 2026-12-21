# Operation First Light — 13 December 2026

## Purpose

Move ForestProof from a source-adapter candidate to a reproducible, evidence-bounded replay of one real NASA OPERA DIST-ALERT-HLS V1 granule over the provisional research rectangle. A successful raster replay would qualify only that data sample and area geometry for further review. It would not activate a feed, create an approved source policy, verify a real-world event, or make ForestProof launch-ready.

## Verified state

- Candidate commit `03a936e` is pushed to `codex/operation-first-light-nasa-hls` (based on `fa58f24284fc2cd356c36398d3e1dafef35f78e8`); the remote ref matches. The original `D:\FORESTPROOF` checkout was not available in this session; changes are confined to the isolated candidate worktree.
- The owner’s Downloads folder contains the four exact V1 GeoTIFF layers for `OPERA_L3_DIST-ALERT-HLS_T37MBV_20261205T074253Z_20261207T050657Z_L8_30_v1`. The matching `.cmr.json` sidecar is not there yet.
- Public CMR granule `G4442926443-LPCLOUD` identifies this granule and exposes the tile and upper-left coordinate values, but its `HORIZONTAL_CS_CODE` is the literal string `Null`. Those values are insufficient to establish the raster CRS. The adapter must not guess a CRS from the tile name.
- CMR links the exact sidecar at the protected LP DAAC asset URL below. Authenticated Earthdata access is required; an unauthenticated request previously returned HTTP 403:

  `https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/OPERA_L3_DIST-ALERT-HLS_V1/OPERA_L3_DIST-ALERT-HLS_T37MBV_20261205T074253Z_20261207T050657Z_L8_30_v1/OPERA_L3_DIST-ALERT-HLS_T37MBV_20261205T074253Z_20261207T050657Z_L8_30_v1.cmr.json`

- Because the sidecar is missing, no real raster replay, real candidate, source receipt, or live record has been produced. A zero-candidate conclusion would be premature.

## Work added in this candidate

- The offline adapter now returns optional bounded diagnostics for source identity, CMR/raster alignment, input bytes, sampled centers, complete layer sets, current land cells assessed on the acquisition, source-native states and mask classes, eligible alert cells, dates, and whether the candidate cap prevented a complete scan. Diagnostics contain no cell coordinates.
- `tools/nasa_dist_research/replay_opera_dist_hls.py` runs one exact local granule against the explicitly acknowledged provisional WGS84 rectangle. It is offline, limits processing to the adapter’s bounded pixel window and candidate count, reports elapsed time and Python-managed peak memory, and distinguishes a valid zero-candidate result from invalid/incomplete input. The memory figure excludes native GDAL/Rasterio allocations. It never creates a receipt or reads credentials.
- Synthetic tests now exercise an authorized fixture-only policy through the public `create_source_receipt` function and the exact trusted validator. The test also proves the full comma-separated `Input_DIST-ALERT_granule` metadata value is preserved in the receipt.
- A single pinned NumPy/Rasterio dependency file is shared by adapter tests, the API image, and recovery tooling. CI will import the exact validator in API and recovery environments while asserting that the production validator registry is still empty. The API image preserves the repository-relative requirements include. Image size, build duration, memory use, and cold-start impact are not measured.

## Temporal lineage and receipt limits

NASA’s product documentation says that granules processed from 21 July 2026 onward may list multiple prior input granules in `Input_DIST-ALERT_granule`, as a comma-separated value, to account for out-of-order HLS arrivals. ForestProof preserves that metadata as received; it does not treat it as a single input or infer event order from processing order. This sample replay does not yet implement recurring late-arrival, source-revision, or disturbance-episode association.

The current receipt includes the four full source layers for a selected cell. That is appropriate for a one-record reproducibility trial, but repeats the same imagery in every record receipt. Before recurring ingestion, replace repeated bundles with an immutable content-addressed evidence store (or an equivalently deduplicated design) while keeping each record linked to exact asset digests and policy revision.

An imported observation is not an investigation episode. The operational case schema anchors a case to one observation and does not yet model a human-controlled relationship between multiple acquisitions and one continuing episode. Do not auto-create cases from repeated records. Design human review for linking, correcting, and separating observations before recurring ingestion.

## Access, reuse and handling limits

The product-specific AWS Open Data Registry lists CC BY 4.0 and describes the bucket as controlled access; the public listing also carries the modified-Copernicus notice. The owner has retrieved sample layers through Earthdata Login. Registry and marketplace metadata are useful evidence about dataset terms and access, but do not establish ForestProof’s own transfer, compute, storage, hosting or public-serving costs. NASA’s July 2026 processing note is a separate source-lineage fact.

The export-control notice appears in the OPERA Product Specification document and says technical data in that document may require authorization for release to foreign persons. It is not by itself a determination that the separately catalogued raster dataset has identical restrictions; CC BY 4.0 also does not by itself resolve every access or jurisdiction question. Keep the specification and source data distinct, make no legal conclusion, and obtain authoritative clarification before copying technical documentation or source material to Contabo or distributing derived records. No cost, quota, retention, publication or export-control policy is approved by this engineering candidate.

## Acceptance result and boundary

Local Python 3.12 verification passed: focused adapter/replay suite (10 tests); full worker suite (71 tests); recovery and retention suite (21 passed, 10 platform-specific skips); and API suite (passed). `compileall` and `git diff --check` passed. `pip-audit` 2.10.1 found no known vulnerabilities in `services/api/requirements-dev.txt`. The recovery fixture was corrected to match the shared validator contract, which receives the immutable receipt rather than raw payload bytes. These Windows checks do not substitute for hosted Linux CI or a Docker image build. The real input remains blocked at the replay step by the missing authenticated CMR metadata sidecar. A successful run must show exact source identity and matching grid metadata; bounded per-granule counts; native state and date distributions; eligible candidates; run time and memory caveat; and all quality checks. Invalid input must remain an input error, while a validated granule with zero eligible cells must be reported as a valid zero-candidate result.

No source policy has been approved, the trusted validator registry remains empty, no provider is connected to the queue, no LIVE store or public live projection is configured, and nothing was deployed or transferred to Contabo. Owner authentication, deduplicated source storage, episode linkage, independent LIVE recovery, delivery freshness and host cost remain launch gates.

## Immediate next action

Using the already signed-in Earthdata browser, download only the exact `.cmr.json` sidecar from the URL above into `C:\Users\Owner\Downloads`, keeping its downloaded filename unchanged. Do not send the file or any credentials in chat. Then the existing four TIFF layers and that sidecar can be replayed locally with the new tool. The browser download itself was not completed by this session.

## Sources

- [NASA Open Data Portal: DIST-HLS V1, including the 21 July 2026 multiple-input-granule note](https://data.nasa.gov/dataset/opera-land-surface-disturbance-alert-from-harmonized-landsat-sentinel-2-product-version-1-07059)
- [AWS Open Data Registry: product description, CC BY 4.0, modified-Copernicus notice, and controlled-access bucket](https://registry.opendata.aws/nasa-operal3dist-alert-hlsv1/)
- [OPERA DIST-HLS V1 Product Specification](https://lpdaac.usgs.gov/documents/1766/OPERA_DIST_HLS_Product_Specification_V1.pdf)
- [OPERA DIST Algorithm Theoretical Basis Document](https://lpdaac.usgs.gov/documents/1835/OPERA_DIST_ATBD__V1.pdf)
