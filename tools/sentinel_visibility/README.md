# Sentinel-2 visibility inspection

Inspect the two native 20 m Scene Classification Layer grids that overlap the provisional Geta research rectangle. Use this to distinguish satellite acquisitions with an observable surface from acquisitions obscured by clouds, shadow, or other unclassified pixels.

Activate an isolated Python 3.12 environment from the repository root.

```text
python -m pip install -r tools/nasa_dist_research/requirements.txt
python -m unittest discover -s tools/sentinel_visibility -v
python tools/sentinel_visibility/inspect_visibility.py 2026-11-08 2026-11-10 2026-11-13
```

Supply one to three distinct UTC scene dates. The command checks that the Earth Search catalog identifies both grids from the same datatake. It accepts only the expected public SCL asset path for each item. An anonymous HEAD and ETag-conditional byte range read verify each object's identity and length. Each band download is capped at 8 MiB. The JSON receipt records the item and datatake IDs, the source URL, object modification time, ETag and SHA-256. Save successful output outside the checkout. The inspector keeps the rasters in memory. An offline reproduction would need a separate copy of the original bytes. The command uses no token or paid API.

Each grid is measured separately in its native projection, using pixel centres inside the rectangle. Codes 4, 5 and 6 are the provider's vegetation, nonvegetated and water classes. Their combined count is a visibility indicator. Cloud, shadow, unclassified and no-data centres remain in the denominator. The output distinguishes visible vegetation from all visible surface. A missing tile or ambiguous acquisition fails the run with a diagnostic. The two grids overlap and cannot be summed to produce an area percentage. Use this classification for visibility checks.

Use the per-acquisition Copernicus attribution when reproducing aggregate results, and credit the delivery service and access date. This bounded research tool has no alert records, publishing endpoint, approved operational geography, or service guarantee. [Sentinel-2 classification documentation](https://sentiwiki.copernicus.eu/web/s2-processing#S2Processing-ClassificationMaskGeneration) · [Copernicus data terms](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice) · [Public COG delivery](https://registry.opendata.aws/sentinel-2-l2a-cogs/)

## Private visibility page

From the repository root, render the JSON from the current inspector into a standalone HTML preview. Keep the input and output outside Git.

```text
python -m tools.sentinel_visibility.build_visibility_page --report /private/sentinel-report.json --output /private/visibility.html
```

The builder verifies the fixed research extent, both grids, and the class totals before it replaces any page. The HTML contains the acquisition days, check time, denominators, visible and vegetation counts, the method, and Copernicus credit. The private report retains the precise bounds and source receipts. An omitted report generates an unavailable state. A check at least 36 hours old renders an overdue banner and keeps the last measured counts. The freshness banner is evaluated when the page is built. An operational release needs a periodic rebuild and a monitored refresh.

Keep the test listener on loopback with only the generated HTML in its served directory. The preview is independent of the case API and storage.

## Recurring public visibility

The owner approved aggregate publication under the label **Provisional Geta research area**. The [published page](https://vmi3711898.contaboserver.net/visibility) uses the timer, loopback web process and exact HTTPS route in the [Contabo release runbook](../../infrastructure/deployment/sentinel-visibility/README.md). The service evaluates stale and failed-check status independently of the static preview.

## Stable links and Environmental Memory candidate — 9 December 2026

The public Atlas, Discovery results and observation laboratory carry a ForestProof observation key in exact links. A shared Evidence X-Ray explains the current source/product, acquisition, grid, area, report-check time, sample counts, image-context availability, related dates and method limits. Atlas → laboratory → Atlas preserves the same ID, date and grid; Discovery opens the exact Atlas result. When a key is no longer in the currently published rolling report, Atlas and the laboratory explain that it is unavailable and do not choose a replacement pass. The report still contains only one to three acquisitions; this behavior does not create a historical archive. The updated browser journey is covered by the public geographic CI smoke test; local checks do not replace rendered desktop/mobile review.

`environmental_memory.py` is an opt-in local SQLite foundation for retaining a previously validated SCL report. It does not query the provider. Before any record is retained or exported, the operator must supply a currently reviewed, source/product/area-specific policy with a pinned HTTPS terms document and digest, reviewed attribution, and explicit source-metadata and measurement retention/publication permissions. There is no approved ForestProof policy for this use and no real record has been ingested. Do not create a policy from general dataset availability or from this example contract.

When permitted, record versions are keyed by source item/date/grid/product and content, repeated checks add verification events without generating new source versions, and changed source content appends a version. The export is an allowlisted public projection and excludes full receipts, credentials and raster bytes. SQLite here is a local prototype; it has not been connected to Atlas, Discovery or the serving process and has no production backup/restore or PostGIS guarantees. Production setup requires reviewed terms, a service design, independent recovery and integration/regression validation first.


## Self-contained public product

The same independent read-only service serves the public homepage, richer pass explorer, fictional practice case, research and plain-language guide at `/welcome`, `/visibility`, `/tour`, `/research` and `/guide`. Main navigation stays inside ForestProof. External sources are optional citations or developer references.

`build_product_pages.py` accepts only the published guide/research page names and inlines `assets/product-pages.css`. The tour uses a same-origin script and memory-only demonstration choices. Without JavaScript its full teaching narrative remains visible. The explorer keeps a full native archive without scripting and exposes shareable selected grid/date queries when enhanced.

The homepage context crops are pinned historical Sentinel-2 visualizations, independent of the scheduled SCL report. `assets/geta-context.json` records their identities, crop windows and output hashes. `prepare_context_images.py` is a manual maintainer tool using the existing raster environment; serving pages never invokes it. Static image dates must remain visible as the live aggregate source check advances. The private review API and storage are not used by any public teaching page.

## Connected observation and practice workbenches — 20 November 2026

The explorer opens the clearest sampled pass by default, retaining explicit date/grid URL selections. Its source-image plane uses only exact T36MZE matches for 8 and 13 November; other dates/grids get an explicit unavailable-image state. Failed image loads retain counts and a reload suggestion. The ring describes aggregate counts, never spatial alert locations. No-script and private reports retain the complete dated archive.

The fictional tour's completion gate enables a browser-generated JSON download and print/save-PDF layout. The JSON uses `forestproof.fictional_walkthrough.v1`, `classification: FICTIONAL_DEMO` and `unsigned: true`. It includes synthetic source identity, selected review/response/follow-up, example role and limitations. No local/browser storage or server mutation is added. Printed dossiers retain their fictional label and unresolved outcome.
