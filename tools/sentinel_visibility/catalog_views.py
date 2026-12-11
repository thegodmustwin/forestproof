"""Shared public rendering for reviewed Environmental Memory records."""

from __future__ import annotations

from datetime import datetime
from html import escape
from urllib.parse import urlencode

from tools.sentinel_visibility.evidence_xray import render_evidence_xray
from tools.sentinel_visibility.published_catalog import resolve_memory_request
from tools.source_status.build_source_status import time_label


def _percent_label(visible: int, sampled: int) -> str:
    percent = 100 * visible / sampled
    if visible == 0:
        return "0%"
    if percent < 0.1:
        return "&lt;0.1%"
    return f"{percent:.1f}%"


def catalog_records(catalog: dict | None) -> list[dict]:
    """Flatten only validated public projection fields for the shared X-Ray."""
    if not catalog or catalog.get("state") != "available":
        return []
    records = []
    for item in catalog["observations"]:
        measure = item["measurement"]
        records.append({
            "record_kind": "environmental-memory",
            "observation_id": item["id"],
            "identity_basis": "forestproof-source-date-grid-item",
            "date": item["acquisition"]["date"],
            "acquisition": item["acquisition"],
            "grid": item["grid"]["id"],
            "visible": measure["surface_classified_visible"],
            "sampled": measure["sampled_centres"],
            "vegetation": measure["vegetation_classified_visible"],
            "version": item["version"],
            "revision": item["revision"],
            "latest_captured": item["latest_captured"],
            "last_checked_at": item["last_checked_at"],
            "source": item["source"],
            "area": item["area"],
            "grid_metadata": item["grid"],
            "measurement": measure,
            "limitations": item["limitations"],
            "publication_policy": catalog["publication_policy"],
        })
    return records


def _memory_href(identifier: str, version: str, route: str) -> str:
    query = urlencode({"memory": identifier, "version": version})
    return f"{route}?{query}#environmental-memory-record"


def _catalog_entry(record: dict, *, records: list[dict], destination: str, include_xray: bool) -> str:
    identifier = record["observation_id"]
    acquired = record["date"]
    grid = record["grid"]
    source_item = record["source"]["native_record_id"]
    visible, sampled, vegetation = record["visible"], record["sampled"], record["vegetation"]
    share = _percent_label(visible, sampled)
    quality = "clearer" if visible / sampled >= 0.1 else "limited"
    href = escape(_memory_href(identifier, record["version"], "/atlas/geta"), quote=True)
    revision_state = "latest captured revision" if record["latest_captured"] else "earlier captured revision"
    xray = ""
    if include_xray:
        checked = datetime.fromisoformat(record["last_checked_at"])
        xray = render_evidence_xray(
            records, record=record, checked=checked, destination=destination,
        )
    return f'''<article class="result memory-result" data-search-record data-kind="observation"
 data-observation-id="{escape(identifier, quote=True)}" data-observation-version="{escape(record['version'], quote=True)}" data-place="geta" data-source="sentinel-2"
 data-quality="{quality}" data-date="{escape(acquired, quote=True)}" data-grid="{escape(grid, quote=True)}"
 data-search="geta kenya sentinel-2 retained environmental memory archived visibility surface coverage unassessed unknown {escape(source_item.lower(), quote=True)} {escape(grid.lower(), quote=True)} {escape(acquired, quote=True)} {escape(datetime.fromisoformat(acquired).strftime('%d %B %Y').lower(), quote=True)} {escape(datetime.fromisoformat(acquired).strftime('%d %b %Y').lower(), quote=True)} {escape(identifier.lower(), quote=True)}">
<p class="eyebrow">Retained observation · Copernicus Sentinel-2 · {escape(grid)}</p>
<h3><a href="{href}">Geta · <time datetime="{escape(acquired, quote=True)}">{escape(acquired)}</time> · {escape(grid)}</a></h3>
<p>{visible:,} of {sampled:,} sampled centres had a usable surface view ({share}); {vegetation:,} were classified as vegetation.</p>
<p class="limit">Source-backed SCL coverage, not a forest-change alert. Unassessed centres remain unknown.</p>
<p class="why">Native product <code>{escape(source_item)}</code> · revision {record['revision']} ({revision_state}) · version <code>{escape(record['version'][:12])}</code> · checked {time_label(datetime.fromisoformat(record['last_checked_at']))}</p>
<p class="why" data-why><a href="{href}">Inspect this exact record and its Evidence X-Ray →</a></p>
{xray}
</article>'''


def render_catalog_section(
    catalog: dict | None,
    *,
    requested: dict | None = None,
    destination: str = "atlas",
    include_entries: bool = True,
    heading: str = "Retained observations",
) -> str:
    """Render archive state and exact records; destination is the X-Ray link target.

    Never replace a missing key with a different record.
    """
    if destination not in {"atlas", "laboratory"}:
        raise ValueError("Catalog links must target Atlas or the observation laboratory")
    records = catalog_records(catalog)
    selected, has_request, unavailable = resolve_memory_request(catalog, requested)
    if catalog is None or catalog.get("state") == "disabled":
        status = "The historical archive is not connected in this preview. Explore the currently published rolling observations on this page."
        records = []
    elif catalog.get("state") != "available":
        status = "The historical archive could not be verified, so archived records are not shown or substituted. The rolling report remains separate."
        records = []
    elif not records:
        status = "The reviewed archive is ready, but there are no retained observations to publish yet."
    else:
        policy = catalog["publication_policy"]
        status = (
            f"{len(records):,} retained record(s) · catalog prepared {time_label(datetime.fromisoformat(catalog['generated_at']))}. "
            f"Publication policy review due {escape(policy['review_due'])}. These are sampled optical-visibility records, not alerts."
        )

    detail = ""
    if has_request:
        if unavailable or selected is None:
            detail = '''<div class="memory-unavailable" role="status" data-memory-unavailable>
<strong>Exact archived observation unavailable.</strong> The requested identifier is not in the currently verified catalog. ForestProof has not replaced it with a different date or product.
</div>'''
        else:
            selected_record = next(
                item for item in records
                if item["observation_id"] == selected["id"] and item["version"] == selected["version"]
            )
            date = escape(selected_record["date"])
            grid = escape(selected_record["grid"])
            revision_state = "latest captured revision" if selected_record["latest_captured"] else "earlier captured revision"
            xray = render_evidence_xray(
                records,
                record=selected_record,
                checked=datetime.fromisoformat(selected_record["last_checked_at"]),
                destination=destination,
            )
            current_route = "/atlas/geta" if destination == "laboratory" else "/visibility"
            copy_href = escape(_memory_href(selected["id"], selected["version"], current_route), quote=True)
            detail = f'''<article class="memory-selected" id="environmental-memory-record" data-memory-record="{escape(selected['id'], quote=True)}" data-memory-version="{escape(selected['version'], quote=True)}">
<p class="eyebrow">Exact retained record · {grid}</p>
<h3>{date} · {grid} · {escape(selected_record['source']['native_record_id'])}</h3>
<p>Captured revision {selected_record['revision']} ({revision_state}) · version <code>{escape(selected['version'])}</code>. This dated SCL measurement comes from the approved catalog. The map and rolling evidence panel still show the current rolling report; this exact record is not substituted into either view.</p>
<button class="memory-copy-link" type="button" data-copy-memory-link data-copy-href="{copy_href}" hidden>Copy link to this exact record</button><span class="memory-copy-status" role="status" aria-live="polite" data-copy-memory-status></span>
{xray}
</article>'''

    entries = ""
    if include_entries and records:
        entries = "".join(_catalog_entry(
            record, records=records, destination=destination,
            include_xray=False,
        ) for record in records)
        entries = f'<details class="memory-browse"><summary>Browse {len(records):,} retained records</summary><div class="memory-results">{entries}</div></details>'
    elif records:
        entries = '<p class="memory-search-link"><a href="/discovery?type=observation&amp;place=geta&amp;source=sentinel-2">Search and filter the retained archive in Discovery →</a></p>'
    terms = ""
    if catalog and catalog.get("state") == "available":
        policy = catalog["publication_policy"]
        terms = (
            f'<p class="memory-policy">Reviewed source terms: '
            f'<a href="{escape(policy["terms_uri"], quote=True)}" rel="noreferrer">open terms</a> · '
            f"reviewed by {escape(policy['reviewer_role'])} on {escape(policy['reviewed_at'])}. "
            "This approval is scoped to the specified source and provisional Geta research area.</p>"
        )
    return f'''<section class="memory-catalog" id="environmental-memory" aria-labelledby="memory-title" data-catalog-state="{escape((catalog or {}).get('state', 'disabled'), quote=True)}">
<p class="eyebrow">Environmental Memory · separate historical archive</p>
<h2 id="memory-title">{escape(heading)}</h2>
<p class="memory-status" role="status">{status}</p>
{terms}{detail}{entries}
</section>'''


def render_catalog_search_results(catalog: dict | None) -> str:
    """Add source-approved archive rows to the existing deterministic Discovery index."""
    records = catalog_records(catalog)
    return "\n".join(
        _catalog_entry(record, records=records, destination="atlas", include_xray=False)
        for record in records
    )
