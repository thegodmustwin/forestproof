# Bounded Sentinel-2 access qualification — 11 December 2026

## Decision and scope

This is a read-only, short-window qualification of Earth Search's two Sentinel-2 Level-2A v1 collections over the **provisional Geta research rectangle**. It is not an approved boundary, complete historical archive, disturbance-alert feed, live ingestion, or production policy. The request originated on the Windows workstation over public HTTPS. No credentials, API key, payment method, subscription, alert-record query, server access, or deployment were used.

**Current recommendation:** retain `sentinel-2-l2a` as the implementation's existing collection while treating `sentinel-2-c1-l2a` as a technically credible alternative requiring explicit policy and adapter review. Do not silently mix the collections or call either one a forest-change alert source. C1 adds one dated pair to this sampled 30-day window, but both collections expose the same latest date and the same two research grids.

## Bounded query

- API: [Earth Search STAC v1](https://earth-search.aws.element84.com/v1/search)
- Window: `2026-11-11T00:00:00Z` through `2026-12-11T00:00:00Z`
- Bbox: `36.60,-0.49,36.63,-0.46` (research-only)
- `limit=50`; the response's reported matched and returned counts were equal for both queries.
- Collections queried independently: `sentinel-2-l2a` and `sentinel-2-c1-l2a`.

| Collection | Items returned | Paired acquisition dates | Catalog response | One query latency |
| --- | ---: | ---: | ---: | ---: |
| `sentinel-2-l2a` | 14 | 7 | 294,103 bytes | 2,276 ms |
| `sentinel-2-c1-l2a` | 16 | 8 | 284,500 bytes | 2,123 ms |

Both collections returned T36MZE and T37MBV items for 10 Dec, 8 Dec, 3 Dec, 30 Nov, 28 Nov, 20 Nov and 13 Nov. C1 additionally returned a paired 23 Nov acquisition. These are catalog hits in one bounded query, not proof that every expected orbit/pass is present, that missed dates are satellite gaps, or that these are repeatable useful-observation rates. They do not establish an operating boundary.

## C1 source-object check

For the three newest C1 acquisitions, each grid's `scl` asset advertised a Cloud-Optimized GeoTIFF. Six object `HEAD` requests returned HTTP 200, and six ETag-conditioned byte-range reads (`bytes=0-4095`) returned HTTP 206 with the matching `Content-Range`. Each 4,096-byte sample began with the TIFF signature `49 49 2a 00`.

| Acquisition | T36MZE COG length | T37MBV COG length | Item processing baseline |
| --- | ---: | ---: | --- |
| 2026-12-10 | 2,407,091 B | 3,483,852 B | 05.13 |
| 2026-12-08 | 2,436,109 B | 3,458,607 B | 05.13 |
| 2026-12-03 | 2,255,348 B | 3,661,274 B | 05.13 |

The six objects' advertised full lengths sum to 17,702,281 bytes (about 16.9 MiB); **only 24,576 range bytes were read**. `HEAD` calls took about 0.89–1.01 seconds and range calls about 0.97–1.04 seconds in this single session. C1 metadata marked these items `storage:requester_pays=false`. The six successful requests show that these exact objects could be reached once; they are not a service-level reliability estimate.

The `created` metadata was 2.97–6.67 hours after the item's acquisition time in the 16 returned records. This is a difference between two metadata timestamps—not a measurement of when the scene first became downloadable or when a refresh job would first discover it. No clocked polling or repeated observation was performed.

**Pixel utility is still unverified.** No full raster was downloaded or decoded. The 4 KiB checks establish TIFF/COG access and file identity only; they do not establish valid pixel coverage, cloud-free area, agreement with the existing SCL measurements, or usefulness for any user task. The current environment has no `rasterio`, GDAL, `tifffile`, or NumPy installed, so the established pixel inspector could not be used without adding a processing dependency. No dependency was installed.

## Rights, reliability, and cost gates

- The live Earth Search C1 collection response currently reports `license: proprietary`, while its license link points to the Copernicus Sentinel legal notice. Earth Search's collection documentation still labels the C1 public-dataset mapping `tbd`, although the AWS Open Data Registry lists the `e84-earth-search-sentinel-data` C1 bucket in `us-west-2`. This metadata/registry combination needs to be reconciled in the precise production policy; it is not a legal determination.
- The [Copernicus Sentinel legal notice](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice) gives a general basis for lawful access, modification and public communication, with the required attribution (including `Contains modified Copernicus Sentinel data [Year]` for altered data). It does not itself approve ForestProof's exact source-processing route, retention scope, geography, or publication projection.
- Earth Search describes its public catalog as free-to-use and best-effort with no guaranteed service. The [AWS registry](https://registry.opendata.aws/sentinel-2-l2a-cogs/) describes unauthenticated public S3 access; C1 item metadata says it is not requester-pays. None of those facts estimates ForestProof's Contabo bandwidth, CPU, storage, backup, retry, or visitor-serving cost, and none supplies an uptime commitment.
- The C1 collection is not a drop-in replacement in this code: current visibility and memory tools select `sentinel-2-l2a` and construct that collection's item/asset identities. C1 item IDs, item paths and bucket differ. The [Element84 collection notes](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md) distinguish v1 legacy and C1 content and document schema/version changes. Open [issue #68](https://github.com/Element84/earth-search/issues/68) describes baseline 05.09 being included in C1 despite ESA's Collection 1 definition; all six sampled recent C1 items were 05.13, but historical selection still needs explicit validation. The legacy collection has a separate open [issue #79](https://github.com/Element84/earth-search/issues/79) describing a bounded group of JP2-only/no-COG items; that issue does not describe the December samples tested here.

## What is and is not unlocked

This qualifies a source route for **historical optical surface-visibility research**. The SCL layer classifies surface/scene conditions; it does not identify forest disturbance, cause, legality, or a ground response. This work does not qualify RADD, GLAD-L, OPERA, or another alert feed. It does not activate the public archive, create a permitted retention/publication policy, or establish genuine-case ingestion.

No full source objects, catalog history or user access were measured on Contabo. There is no monthly operating-cost estimate. No genuine C1 measurements entered the ledger or public projection. Archive activation must remain disabled until the exact collection/area/terms/attribution/retention decisions are reviewed and approved, the pixels are inspected, repeat access and host costs are measured, and replay/restore are verified.

## Next actions

1. Finish the local combined release candidate for PR #65 then #66 and run the combined repository checks; keep both PRs and production unchanged until owner review.
2. Inspect pixel usability for the recent paired scenes in a bounded, reproducible environment. Keep source samples and any exact coordinates private; add no heavy processing dependency to the default onboarding path.
3. Resolve the C1 `proprietary`/Copernicus terms metadata and C1 public-dataset wording into a specific source policy. If not resolved, use no C1 archive publication. Do not silently switch the existing legacy adapter.
4. Run repeated bounded refreshes and measure Contabo resource use, delivered bytes, error/retry behavior, and stale-state handling before estimating hosting cost.
5. Only after owner approval, ingest a small genuine observation sample into the separate memory ledger, replay it to prove no duplicates and exact version retrieval, generate the allowlisted view, then restore its ledger and permitted receipt from independently controlled backup.
6. Continue disturbance-feed qualification separately. An Explore release with historical Sentinel-2 visibility must be named and described as research, not as live deforestation monitoring.

## Sources and implementation points

- [Earth Search Sentinel-2 collection notes](https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md)
- [Earth Search service/asset behavior](https://github.com/Element84/earth-search/blob/main/README.md)
- [AWS Sentinel-2 COG registry entry](https://registry.opendata.aws/sentinel-2-l2a-cogs/)
- [Copernicus Sentinel legal notice](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice)
- Current ForestProof selection code: `tools/sentinel_visibility/inspect_visibility.py`, `project_visibility.py`, `environmental_memory.py`, and `published_catalog.py`.
