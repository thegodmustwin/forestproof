# Environmental Memory source-rights and access review — 10 December 2026

## Decision summary

The general Copernicus Sentinel data policy provides a strong basis for retaining and publicly communicating lawful derived Sentinel-2 visibility measurements with the required attribution. That is a **source-rights finding**, not approval of ForestProof's specific production catalog or proof that this research rectangle is an official forest boundary.

The current archive remains disabled. No live acquisition, real record ingestion, publication policy, paid service, or server change was activated as part of this review. The network's actual operating cost and sustained access reliability are still unmeasured, and the approved research area remains provisional.

## Sources reviewed

1. **Copernicus Sentinel Data Legal Notice** — <https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice> (reviewed 10 December 2026). It describes Sentinel data access as free, full and open for lawful use, including reproduction, distribution, communication to the public, adaptation, modification and combination. It also disclaims warranties, reserves narrow limits for security, third-party rights and service-disruption risks, and requires attribution when distributing or communicating Sentinel data.
2. **Copernicus Data Space FAQ** — <https://documentation.dataspace.copernicus.eu/FAQ.html> (reviewed 10 December 2026). It repeats the required wording: `Copernicus Sentinel data [Year]` for source data and `Contains modified Copernicus Sentinel data [Year]` where data have been adapted or modified.
3. **AWS Registry of Open Data: Sentinel-2 Cloud-Optimized GeoTIFFs** — <https://registry.opendata.aws/sentinel-2-l2a-cogs/> (reviewed 10 December 2026). It describes the COG collection as Sentinel-2 data converted from JP2K to COG, lists public S3 resources including the `sentinel-cogs` bucket in `us-west-2`, and says an AWS account is not required. It currently warns that historical backfill is paused at the original provider's request. This availability warning means the catalog must not be assumed complete or continuously backfilled.
4. **Element84 Earth Search README** — <https://github.com/Element84/earth-search> (reviewed 10 December 2026). Earth Search describes its STAC API as free-to-use and explicitly best-effort, with no guaranteed service. Its README distinguishes unauthenticated public HTTPS assets from requester-pays assets represented by `s3://` URLs.

## What this means for ForestProof

- The product's current Sentinel-2 archive is a **sampled optical surface-visibility diagnostic** based on the SCL band. It reports sampled centres that have a usable surface classification and those classified as vegetation. It does not detect forest disturbance, prove forest cover, establish an event's cause, or qualify an operational alert feed.
- The source legal notice gives a credible general basis for derived public measurements, subject to lawful use and attribution. The production `policy.v1` must still record the exact source terms URL and reviewed-document digest, precise scope, retention/publication choices, reviewer, and review date. This review did not create or approve that production policy.
- For adapted measurements, keep the existing per-acquisition attribution: `Contains modified Copernicus Sentinel data [Year]`. A public release should also identify the Element84 Earth Search COG/catalog route and access date, and explain ForestProof's sampling method and limits. No raw SCL raster is retained or emitted by this archive projection.
- The public Earth Search API is not a guaranteed production dependency. Public metadata and S3 access without an AWS account do not establish zero infrastructure cost: no subscription or provider fee was found for the reviewed access route, but bandwidth, compute, retries, storage and user-serving costs on ForestProof's own host have not been measured. The registry's Open Data listing alone is not evidence that every transfer from the bucket is covered by sponsorship.
- The provisional Geta rectangle is still only a research envelope, not an authoritative forest boundary or approved alert filter. Area labels and per-record bounds must preserve that distinction.

## Release gate and next measurement

Keep `FORESTPROOF_PUBLIC_CATALOG_PATH` unset until the owner approves a source-and-area policy and an eligible report has been checked for the intended retention and publication scope. Before qualifying the archive for recurring use, run a bounded consecutive-date sample through the actual public access path and record: requested and returned scene counts; gaps and unavailable assets; response times and retry behavior; object bytes transferred; report-to-access lag; and any hosting-bandwidth charge attributable to those reads. Repeatedly ingest the permitted sample and verify idempotency, distinct acquisition retention, exact version links, and a restore of the private ledger plus source receipts.

The feed for disturbance investigations remains a separate qualification. This Sentinel-2 archive does not satisfy the record-level alert, owner-authentication, genuine case, or independent-recovery requirements for a live operational pilot.
