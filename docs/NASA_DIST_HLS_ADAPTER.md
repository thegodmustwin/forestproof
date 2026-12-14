# NASA OPERA DIST-HLS adapter candidate

## Verified access-path facts — 14 December 2026

The AWS Open Data Registry listing for V1 identifies `lp-protected/OPERA_L3_DIST-ALERT-HLS_V1.001`, `us-west-2`, `RequesterPays: false`, `ControlledAccess: https://data.lpdaac.earthdatacloud.nasa.gov/s3credentials`, and a CC BY 4.0 license. The supplied CMR UMM instead links this specific granule under the distinct `lp-prod-protected/...V1` path. The earlier anonymous 403s tested a constructed key on the registry route; with the explicit controlled-access label, those responses are consistent with the access control and do not establish whether the key exists.

[`tools/nasa_dist_research/check_lpdaac_access.ps1`](../tools/nasa_dist_research/check_lpdaac_access.ps1) is a one-time diagnostic for the exact CMR-linked route. It uses the documented Earthdata Login redirect exchange in a Windows credential dialog, requests LP DAAC's temporary S3 credentials in memory, and issues `HEAD` requests to the CMR distribution URLs using the Earthdata access cookie. It does not use or save the temporary S3 keys. It downloads no response bodies or alert records, writes no files, and prints/saves no password, token, temporary credential, response body, or signed URL. LP DAAC says temporary credentials are valid for one hour. The owner's 14 December run authenticated successfully, and both exact object HEADs returned HTTP 303 to `d1nklfio7vscoe.cloudfront.net`. The exact hostname appears in an Earthdata support example for protected LP DAAC HLS distribution, consistent with NASA's documentation that authenticated protected-file requests redirect to signed delivery URLs ([Earthdata example](https://forum.earthdata.nasa.gov/viewtopic.php?t=5207); [NASA Cumulus API](https://nasa.github.io/cumulus-distribution-api/)). The helper now allows only this exact CloudFront host over HTTPS on the default port. Object metadata access is still unverified pending a rerun. A successful `HEAD` establishes only that this account could read object metadata at that moment; it does not approve storage, processing, retention or publication.

## Actual local replay and CRS provenance — 14 December 2026

The owner supplied the public CMR UMM record for the Dec 5 T37MBV granule; it is sufficient for the offline replay and contains the exact protected `.cmr.json` S3 key. That sidecar is not among the four local TIFF layers. A no-credential HTTPS HEAD to the exact sidecar URL returned 303 and retrieved no body. Three complete local scenes pass replay: Nov 3 T37MBV, Dec 5 T37MBV, and Dec 5 T36MZE. Their public CMR records use tile IDs without the filename's leading `T` and publish a null horizontal CRS code. The adapter uses and reports GeoTIFF CRS provenance only after validating CRS, tile zone, CMR origin, and cross-layer grid agreement. Exact aggregate outputs are withheld from Git pending source-handling/reuse review. The separate AWS Registry `lp-protected/...V1.001` route returned 403 for two constructed exact-granule no-sign HEAD probes; this does not prove those objects are absent. Earthdata access and source rights remain unresolved. See the [14 December replay and access checkpoint](../execution/OPERATION_FIRST_LIGHT_20261214.md).

`tools/nasa_dist_research/replay_opera_dist_hls.py` reports one source granule's exact identity, grid alignment, source bytes, sampled/complete/current-land-assessed cells, native status and mask counts, eligible full-cell candidates, date ranges, elapsed time and Python-managed peak memory. It emits no cell coordinates, makes no network requests, and creates no source receipt. It distinguishes a validated empty result from malformed input. The Geta rectangle requires an explicit flag and remains provisional.

The adapter's optional diagnostics are aggregate-only and bounded by its 4-million-pixel window and candidate cap. Counts are per granule/tile; do not sum overlapping tiles as an area total. `not_eligible_under_adapter_filter` is a remainder, not a breakdown of mutually exclusive exclusion causes. Python memory excludes native GDAL allocations.

### Previous checkpoint — 12–13 December (superseded)

The four Dec 5 T37MBV TIFF layers are in Downloads, but the matching sidecar is not. CMR UMM has `HORIZONTAL_CS_CODE="Null"`; no real replay or receipt has occurred. The current exact sidecar URL and source-access notes are in [the First Light checkpoint](../execution/OPERATION_FIRST_LIGHT_20261213.md).

**Status: offline engineering candidate, not an approved feed or launch feature.**
This document records a source-bound replay design for NASA OPERA DIST-ALERT-HLS
V1. It does not establish official Geta coverage, a verified alert, source terms,
deployment readiness, or permission to publish records. The research rectangle
used elsewhere in ForestProof remains provisional.

#### Real-file checkpoint — 12 December 2026

Six synthetic adapter tests and the 67-test worker suite pass. The downloaded
granule layer sets have not passed a real replay because the local downloads do
not include the packaged `cmr.json`. Read-only CMR UMM search responses matched
the raster tile and upper-left coordinates, but did not supply a usable
`HORIZONTAL_CS_CODE`; unauthenticated access to the extended-metadata asset
returned HTTP 403. The adapter therefore has not emitted a real candidate or
receipt. An owner-authenticated retrieval of the official sidecar is still
needed.

The product specification's export-control notice and the applicable access,
processing, retention, attribution, and redistribution terms remain unresolved.
Do not transfer these raw layers to Contabo, include them in Git, or publish
records until the handling rules are confirmed. No production validator is
registered and no live feed is active.

## What the product is

OPERA DIST-HLS is a 30 m, Landsat/Sentinel-derived disturbance product. ForestProof
would consume an upstream raster and preserve its source identity, dates, native
algorithm state, quality checks, and a bounded derived cell as evidence for human
review. It does not operate a satellite, decide the cause of change, establish
forest tenure or legality, or verify what happened on the ground. See the [NASA
JPL product overview](https://www.jpl.nasa.gov/go/opera/products/) and the [official
DIST-HLS V1 specification](https://lpdaac.usgs.gov/documents/1766/OPERA_DIST_HLS_Product_Specification_V1.pdf).

The V1 status numbers are algorithm states:

| Code | Native meaning | ForestProof interpretation |
| --- | --- | --- |
| 0 | No disturbance | No active disturbance state in this product cell |
| 1–3 | First, provisional, or confirmed below the product's 50% threshold | Active algorithm state; review needed |
| 4–6 | First, provisional, or confirmed at/above that threshold | Active algorithm state; review needed |
| 7–8 | Finished below/at-or-above the threshold | Historical/finished state; not a new current alert |

The product's word **confirmed** describes its algorithmic state. It is not field
confirmation, a legal finding, or proof that ForestProof independently observed
forest loss. `DATA-MASK` is preserved as source metadata; this adapter selects only
code `1` (land) and does not turn mask codes into a legal or ecological conclusion.
V1 defines mask codes 0 (not land), 1 (land), and 2 (water), and does not declare a
nodata value for this layer. The adapter does not treat 255 as mask nodata.

## Candidate replay contract

`services/worker/opera_dist_hls.py` is intentionally offline: it has no catalog
client, network access, scheduler, or production registration. Given four
caller-supplied layers from the exact same V1 granule plus its source-published
CMR metadata document, it:

1. Checks the filename identity, acquisition and processing times, exact source
   CMR metadata, standard MGRS tile spelling, upper-left raster origin, 30 m
   north-up grid, dimensions, data types, fill values, and exact layer set. If
   CMR contains an EPSG code it must match the GeoTIFF. If CMR says `Null`, the
   adapter requires the GeoTIFF's embedded EPSG and records that provenance. It
   does not infer the EPSG hemisphere from the MGRS latitude-band letter.
2. Reads only the bounded raster window intersecting the supplied WGS84 area.
3. Emits up to a caller-bounded number of **derived cell candidates** only for
   active states 1–6 on land, assessed on the scene date, with a first-detection
   date no more than 366 days before that scene, and a complete cell contained
   by the supplied area.
4. Keeps source values and dates in `provider_attributes`. It leaves confidence
   and forest classification unknown rather than inventing them.
5. Can validate a source receipt against the exact source raster bytes, tile,
   version, acquisition time, selected pixel, normalized fields, and cell
   geometry. Receipt integrity is not a provider signature or independent proof
   of where a downloaded file came from.

The HLS Fmask review is a separate research screen. It is not the OPERA product's
official eligibility rule, is not silently bundled with the OPERA receipt, and
would need its own source/policy decision before it could affect a live import.
The local two-date comparison found the 3 November sample substantially obscured
under that conservative screen and the 5 December sample much clearer. Two scenes
cannot establish normal cadence, sustained coverage, or field truth.

## Receipt and scale boundary

The candidate archive packages the four original OPERA layers, the CMR metadata
document, and their hashes inside the existing bounded receipt format. It requires an authorized,
source/product/area-specific policy that explicitly permits retaining source
bytes, normalized records, and receipt metadata. No such NASA policy is currently
approved, so production import remains closed.

**This archive design is suitable only for a one-record replay.** Each record
would otherwise repeat the same multi-megabyte granule. Before recurring or
multi-record ingestion, design and test a content-addressed shared source-object
store (or an equally reproducible, rights-approved representation) so a granule
is retained and verified once while cell receipts refer to its immutable digest.
Do not loop `create_source_receipt` over a tile's candidates as a production
pipeline.

The adapter's `PASS` means its mechanical checks passed. It does not mean the
source/area has been scientifically qualified or approved. The production
trusted-validator registry remains empty. There is no approved source-policy
snapshot, no live scheduler, no live record, and no public projection.

## Access, rights, and activation gates

Before enabling any remote retrieval or hosting retained source assets:

- Confirm the exact area is eligible and produces repeated usable observations.
- Reconcile current NASA/LP DAAC access and reuse terms, attribution, retention,
  redistribution, and the export-control notice in the V1 specification. Public
  catalog availability or an account login is not the same as approval to retain
  or republish a source product.
- Measure request limits, transfer, storage, processing, and host cost; no
  recurring cost or paid service has been approved.
- Approve exact area geometry and an authorized policy revision, then register
  the exact validator version only after independent code/scientific review.
- Prove duplicate/revision/retry behavior, staleness, emergency stop, private
  owner review, and an independent restore before any pilot acceptance.

NASA source materials remain on the owner's computer and are not part of this
repository. Development raster dependencies are included through the pinned
NASA research requirements for tests only; the API runtime dependency list is
unchanged. The existing synthetic DEMO path remains separate.
