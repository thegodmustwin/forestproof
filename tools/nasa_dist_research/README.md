# Offline NASA DIST-HLS V1 layer check

The layer inspector is a **research-only**, local-file diagnostic for one
user-supplied NASA OPERA DIST-ALERT-HLS V1 granule. It makes no network
requests and is not a live-feed adapter, evidence store, land-cover map or an
official boundary.

## Fixed December 12 sample downloader

The separate Windows-only download_dec12_sample.ps1 helper retrieves one
fixed 12 December 2026 research sample for tiles T36MZE and T37MBV. It fetches
eight OPERA layers, two matching HLS Fmask rasters and four public CMR metadata
receipts into %USERPROFILE%\Downloads\ForestProof-OPERA-20261212. The exact
granules are checked against CMR before a credential prompt appears. Use its
PlanOnly switch to inspect the scope without network access or file creation.
The PreflightOnly switch checks the four exact public CMR records and the ten
expected file paths; it makes no login prompt and creates no local files.
The RecoverOnly switch performs offline recovery of an interrupted manifest
write: it validates the staged records against the fixed sample and each local
file's byte count and SHA-256 before adopting them. It makes no network request,
login prompt or raster download.

## Current owner-local transfer status — 15 December 2026

The owner authenticated successfully and downloaded the complete sample: ten
TIFFs, four public CMR metadata receipts and a local manifest. One HLS Fmask
response used `Content-Type: binary/octet-stream`. The helper permits that
exact observed generic label, then requires length and size limits and a
recognized TIFF signature before adding it to the manifest. An independent
local audit matched all manifest lengths and SHA-256 values and found no
partial or unmanifested data files. The owner-local two-tile replay and quality
screen completed; derived results remain private pending source-handling
clarification. This is not an operational feed.

From the repository root in Windows PowerShell, run:

    & .\tools\nasa_dist_research\download_dec12_sample.ps1 -PlanOnly
    & .\tools\nasa_dist_research\download_dec12_sample.ps1 -PreflightOnly
    & .\tools\nasa_dist_research\download_dec12_sample.ps1

Use `-RecoverOnly` only after an interrupted run leaves a staged manifest under
the sample's Downloads folder. It is not part of the normal download sequence.

The actual run asks for Earthdata Login in a local masked prompt. It does not
print or persist the password, Basic authorization header, response cookie,
signed URL or temporary AWS key.
NASA's [LP DAAC cURL guide](https://github.com/nasa/LPDAAC-Data-Resources/blob/main/guides/bulk_download_using_curl.md)
documents direct HTTPS downloads with Earthdata credentials, cookies and
redirect following. This helper manually follows only checked HTTPS redirects
and recognizes the exact `urs.earthdata.nasa.gov` login host seen in the
owner's failed run. Its in-memory Basic credential cache is scoped only to
`https://urs.earthdata.nasa.gov/`; credentials are not configured for the
LP DAAC data or CDN hosts. The separate
[`/s3credentials` guide](https://data.lpdaac.earthdatacloud.nasa.gov/s3credentialsREADME)
describes temporary credentials for direct S3 clients; this HTTP downloader
does not use or save those AWS credentials. If a different redirect is
blocked, share only its sanitized host and status properties so the route can
be checked before changing the allowlist; the URL path and query stay hidden.
The transfer is limited to 50 MiB per TIFF and 100 MiB total, validates TIFF
signatures and refuses to replace files without a matching local manifest.
Windows PowerShell 5.1 manifest updates use a unique same-folder backup during
replacement. If an interrupted staged manifest is found, the helper verifies
its sample identity, allowed filenames, byte counts and hashes before merging
it; failures report a fixed phase label without showing exception text.
The pending-raster total explicitly handles an empty raster list, as expected
before the first successful imagery download under Windows PowerShell 5.1.
This is laptop-only sample retrieval, not feed activation or authorization to
transfer source bytes to a server or publish derived alerts. Do not put the
downloaded TIFFs or complete inspector output in Git, chat or shared logs.

Use an isolated Python 3.12 environment and install `requirements.txt` there.
Never put NASA credentials, downloaded rasters, precise location results or
private information into Git, chat or shared logs.

```text
python -m pip install -r requirements.txt
python -m unittest -v test_inspect_dist_layers
python inspect_dist_layers.py --status PATH --first-date PATH --last-date PATH --mask PATH --bounds WEST SOUTH EAST NORTH
python inspect_dist_layers.py --status PATH --first-date PATH --last-date PATH --mask PATH --bounds WEST SOUTH EAST NORTH --private-point
```

`--status` and at least one of the other bands are required. Supply a small
WGS84 rectangle as four explicit values; there is no default project geography.
It cannot exceed one degree in either axis or four million selected window
pixels. The rectangle is not an official boundary or approval for LIVE use.
Inputs must be local files from the same granule, with matching grids, CRS,
dimensions, band count, and data type. Only the single tile's intersection is
examined; no other tile, attribution or upstream checksum is verified. Hashes
are locally calculated identifiers, not authentication.

Add `--fmask PATH` to include the original HLS v2.0 quality band for the
same tile and sensing time. Match the input granule named in OPERA's catalog
metadata. The tool checks its filename and grid, excludes missing values,
and counts each flag independently because one pixel can have several flags.
It also counts pixels that pass a conservative research screen: no cloud,
cloud or shadow adjacency, shadow, snow, water, or high aerosol. That screen
does not reproduce OPERA's algorithm eligibility. With `--last-date` and
`--mask`, the report compares HLS quality with the supplied DIST bands.
[NASA HLS User Guide V2.0, April 2026](https://lpdaac.usgs.gov/documents/1698/HLS_User_Guide_V2.pdf), Table 9.

For HLS Fmask v2.0, the two aerosol bits are decoded as `(QA >> 6) & 3`:
code `0` means climatology, `1` low, `2` medium, and `3` high. For example,
QA value `64` has aerosol code `1` and means **low aerosol**. The report keeps
numeric counts for reproducibility and also includes named counts and a named
level for the optional private sample. This corrects an earlier interpretation
of code `1`; the conservative screen rule is unchanged.

The utility reports aggregate statuses, date spans, mask codes and the number
of pixel centres in each denominator; it does not export pixel locations.
For a follow-up to one previously reviewed sample, `--private-point` prompts
for longitude and latitude without echoing them. The point must lie inside the
supplied research rectangle and its containing pixel centre must be selected
by that rectangle. The report adds that pixel's source codes and source dates,
but omits its coordinate and raster row/column. The report still contains
local input-file hashes; keep the complete output private and share only a
separately sanitized summary if needed.
First detection is an algorithm observation, not necessarily the date of a
ground event. Last assessed is a source-defined observation date, not proof of
current conditions. DATA-MASK is a current-scene processing mask rather than
complete cloud quality or a forest mask. NASA V1's specification labels mask
0 as “not land”; the observed sample TIFF described it as “no data or masked”.
Do not infer the cause or permanent land cover. No alert, deforestation,
illegality, loss-area or coverage-completeness claim follows from these counts.

The tool does not enable LIVE operation. Verify source rights, quality, date,
area, source accuracy, identity and protected storage before any real pilot.
The observed sample and limitations are documented in
`docs/NASA_DIST_SAMPLE_20261112.md`.
