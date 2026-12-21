# CDSE Sentinel-1 bounded access and calibrated-pair plan

**Updated:** 16 December 2026
**Purpose:** record the first successful authenticated Copernicus object read and define the next bounded science check.
**Area:** provisional research rectangle `[36.60, -0.49, 36.63, -0.46]` WGS84. This is not an authorized operating boundary.

## What succeeded

The owner ran `tools/copernicus_direct_research/probe_sentinel1_range.ps1` on Windows and shared the result. The public CDSE STAC lookup selected this recent Sentinel-1 GRD COG item:

- Item: `S1C_IW_GRDH_1SDV_20261213T031916_20261213T031941_010750_015841_AF8C_COG`
- Acquisition: 13 December 2026 03:19:16 UTC
- Pass: descending, relative orbit 152
- Requested asset: VV
- Object-store response: HTTP 206 for exactly 16,384 bytes
- TIFF header signature: valid
- Temporary S3 credential: revoked successfully
- Full imagery, image pixels, password, token, and key: not saved by the helper

This proves authenticated, range-limited access to the beginning of one COG object. It does not yet prove that the research rectangle contains usable raster pixels, that two scenes can be compared scientifically, or that a feed, alert, or public release is permitted.

The same public STAC query returned a pair of same-platform, same-direction, same-relative-orbit candidates 12 days apart:

| Date | STAC item | Relative orbit |
| --- | --- | ---:|
| 1 December 2026 | `S1C_IW_GRDH_1SDV_20261201T031917_20261201T031942_010575_015269_8294_COG` | 152 |
| 13 December 2026 | `S1C_IW_GRDH_1SDV_20261213T031916_20261213T031941_010750_015841_AF8C_COG` | 152 |

Both are Sentinel-1C, descending, IW, and advertise VV/VH. [Reproducible public STAC search](https://stac.dataspace.copernicus.eu/v1/search?collections=sentinel-1-grd&bbox=36.60%2C-0.49%2C36.63%2C-0.46&datetime=2026-12-01T00%3A00%3A00Z%2F2026-12-14T00%3A00%3A00Z&limit=100).

## Important measurement constraint

Do not interpret raw values from these `COG_SAFE` VV/VH assets as calibrated backscatter or feed them straight into a dB-change threshold. CDSE describes conversion of original GRD measurement GeoTIFFs into COGs as a file-format conversion (tiling, compression, overviews, and nodata metadata); it does not describe that conversion as radiometric calibration. ESA's Sentinel-1 product specification requires the product calibration LUT to convert measurement DN values into beta0, sigma0, or gamma0; it separately describes thermal-noise subtraction. See [CDSE's COG_SAFE conversion notes](https://documentation.dataspace.copernicus.eu/Data/Others/Sentinel1_COG.html#how-were-original-sentinel-1-grd-products-converted-to-cog_safe-products) and the [Sentinel-1 Product Specification, calibration section](https://sentiwiki.copernicus.eu/__attachments/1673968/S1-RS-MDA-52-7441-Sentinel-1-Product-Specification-2025-3.16.3.pdf#page=196).

## Next experiment

The candidate `tools/copernicus_direct_research/run_s1_pair_openeo.py` uses the official CDSE openEO backend to calibrate a small, same-orbit comparison as sigma0-ellipsoid, convert it to dB, and export only a 10 m crop of the provisional rectangle. It filters descending relative orbit 152, IW, VV/VH and the 1–13 December window. This is a deliberately bounded first comparison, not a final detector recipe: CDSE's SAR guide says sigma0 has slope-facing brightness effects, while its `noise_removal` option is currently ignored by the backend. The same guide's terrain-flattened gamma0 path costs more processing. The output is downloaded only to the owner's `%LOCALAPPDATA%` ForestProof research folder; it is never copied into the repository or sent to Contabo.

The script uses an interactive OIDC device flow without saving a refresh token. It creates a non-running job, prints CDSE's own time/credit estimate, and requires the owner to type `RUN` locally before processing starts. Anything else deletes the unstarted job. It will refuse to download outputs with missing/oversized metadata and caps downloaded raster bytes at 16 MiB. CDSE general-user quotas and credits are finite and can change; use the in-account estimate and quota dashboard, not a historical estimate, to decide whether to run it. The output job and its result can remain in the CDSE workspace until deletion or expiry.

The resulting per-date valid-pixel summaries and same-grid VV/VH dB differences are descriptive research measurements only. They are not a forest mask, detector validation, a documented-change/control benchmark, ground confirmation, an alert, or evidence of continuous monitoring. If the provider cannot return exactly two date-identifiable outputs on the same grid within the bound, the script does not produce a paired result.

Official references: [CDSE openEO SAR processing](https://documentation.dataspace.copernicus.eu/APIs/openEO/guides/sar_processing.html), [openEO quotas](https://documentation.dataspace.copernicus.eu/Quotas.html), and [openEO batch-job estimates](https://open-eo.github.io/openeo-python-client/batch_jobs.html).

## Launch status

This advances the source-access check, not launch readiness. There is still no approved operating boundary, source/area policy, public-alert permission review, recurring scheduler, production LIVE source adapter, independently validated detector, production owner case, or independent production restore. Keep all research outputs local and LIVE disabled.
