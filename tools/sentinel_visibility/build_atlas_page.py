"""Render the public geographic atlas from the same reviewed visibility projection."""

from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlencode

from tools.sentinel_visibility.build_visibility_page import CHECK_MAX_AGE, percent_label, scene
from tools.sentinel_visibility.evidence_xray import render_evidence_xray, report_records, select_record
from tools.sentinel_visibility.catalog_views import render_catalog_section
from tools.sentinel_visibility.observation_selection import resolve_request
from tools.source_status.build_source_status import day_label, time_label


TEMPLATE = Path(__file__).with_name("atlas.html")


def time_rail(snapshot):
    """Render a progressive, dated index from the same public projection as the atlas."""
    if snapshot is None or not snapshot.get("acquisitions"):
        return '''<section class="atlas-time" id="atlas-time" aria-labelledby="atlas-time-title">
<p class="atlas-eyebrow">A place, across time</p><h2 id="atlas-time-title">Follow the observations</h2>
<p class="atlas-time-unavailable">No verified dated observations are available in this report yet. <a href="/visibility">Check report status</a>.</p>
</section>'''

    acquisitions = snapshot["acquisitions"]
    grid = acquisitions[0]["tiles"][0]["grid"]
    stops = []
    for day in sorted(acquisitions, key=lambda item: item["date"]):
        tile = next((item for item in day["tiles"] if item["grid"] == grid), None)
        if tile is None:
            continue
        date = day["date"].isoformat()
        label = day["date"].strftime("%d %b %Y")
        visible, sampled = tile["visible"], tile["sampled"]
        percent = 100 * visible / sampled
        displayed_percent = percent_label(visible, sampled)
        spoken_percent = "less than 0.1%" if visible and percent < 0.1 else f"{percent:.1f}%"
        aria_label = escape(
            f"Select {label}: {spoken_percent} of sampled centres had a usable surface view "
            f"in {grid}, {visible:,} of {sampled:,} centres.",
            quote=True,
        )
        identifier = tile["observation_id"]
        href = escape(
            f"/atlas/geta?observation={identifier}&grid={grid}&date={date}#obs-{identifier}",
            quote=True,
        )
        stops.append(f'''<li><a class="atlas-time-stop" href="{href}" data-atlas-time-choice
 data-time-date="{date}" data-time-grid="{escape(grid, quote=True)}"
 data-time-visible="{visible}" data-time-sampled="{sampled}" aria-label="{aria_label}">
 <span class="atlas-time-top"><time class="atlas-time-date" datetime="{date}">{escape(label)}</time>
 <strong class="atlas-time-share" data-atlas-time-share>{displayed_percent} visible</strong></span>
 <span class="atlas-time-track" aria-hidden="true"><span data-atlas-time-fill style="width:{percent:.4f}%"></span></span>
 <span class="atlas-time-detail" data-atlas-time-detail>{visible:,} of {sampled:,} sampled centres · {escape(grid)}</span>
</a></li>''')

    return f'''<section class="atlas-time" id="atlas-time" aria-labelledby="atlas-time-title">
<div class="atlas-time-heading"><div><p class="atlas-eyebrow">A place, across time</p>
<h2 id="atlas-time-title">Follow the observations</h2></div>
<p>Each stop is a dated satellite pass in this report. Choose one to update the map and evidence panel.</p></div>
<p class="atlas-time-live" data-atlas-time-live role="status" aria-live="polite">{len(stops)} dated passes in this report. The selected grid is {escape(grid)}.</p>
<ol class="atlas-time-list" aria-label="Dated satellite passes">{''.join(stops)}</ol>
<p class="atlas-time-hint">Swipe sideways to browse all of the recorded dates.</p>
<p class="atlas-time-note"><strong>Read the gaps carefully.</strong> A gap between these stops is a gap in this published sample. It does not show what happened between observations. Usable surface coverage is not a forest-change alert.</p>
</section>'''


def _request_unavailable(snapshot, requested):
    """Explain an exact deep link that cannot be resolved in the current report."""
    selection, has_request, unavailable = resolve_request(snapshot, requested)
    if not has_request or not unavailable:
        return ""

    grid = selection.get("grid") if selection else None
    requested_date = selection.get("date") if selection else None

    detail = ""
    if isinstance(requested_date, str) and len(requested_date) == 10 and requested_date[4:5] == "-":
        try:
            from datetime import date
            parsed = date.fromisoformat(requested_date)
            if parsed.isoformat() == requested_date:
                detail = f" Requested date: {requested_date}."
        except ValueError:
            pass
    if isinstance(grid, str) and len(grid) == 6 and grid.startswith("T") and grid[1:].isalnum():
        detail += f" Grid: {escape(grid)}."
    return f'''<section class="atlas-request-status" role="status" data-atlas-request-status>
<strong>Exact observation unavailable.</strong><span>{detail} This exact record is not in the currently published report. The page keeps the latest report only; a cumulative archive is not connected, so ForestProof will not substitute another observation.</span>
<a href="/discovery">Search the observations currently published →</a></section>'''


def _evidence_xray(snapshot, requested):
    acquisitions = snapshot["acquisitions"] if snapshot else []
    records = report_records(acquisitions)
    selection, has_request, unavailable = resolve_request(snapshot, requested)
    if has_request:
        record = None if unavailable else select_record(
            records,
            identifier=selection.get("observation"),
            acquired_date=selection.get("date"),
            grid=selection.get("grid"),
        )
    else:
        record = select_record(records)
    return render_evidence_xray(
        records,
        record=record,
        checked=snapshot.get("checked") if snapshot else None,
        dynamic=True,
        destination="laboratory",
    )


def _laboratory_link(snapshot, requested):
    """Give both Atlas laboratory links an exact target, or disable them."""
    acquisitions = snapshot["acquisitions"] if snapshot else []
    records = report_records(acquisitions)
    selection, has_request, unavailable = resolve_request(snapshot, requested)
    if not records or (has_request and unavailable):
        return "data-atlas-laboratory hidden"
    record = select_record(
        records,
        identifier=selection.get("observation"),
        acquired_date=selection.get("date"),
        grid=selection.get("grid"),
    ) if has_request else select_record(records)
    if not record:
        return "data-atlas-laboratory hidden"
    query = urlencode((
        ("observation", record["observation_id"]),
        ("grid", record["grid"]),
        ("date", record["date"]),
    ))
    return f'href="/visibility?{escape(query, quote=True)}" data-atlas-laboratory'


def render_atlas(snapshot, *, now, failed_at=None, requested=None, catalog=None, study_url=""):
    if snapshot is None:
        status = '<p class="status overdue"><strong>Observation report unavailable.</strong> Geography remains contextual; open the report to check its status.</p>'
        archive = '<p>No verified observation report is available. <a href="/visibility">View report status</a>.</p>'
    else:
        checked = snapshot["checked"]
        if now - checked >= CHECK_MAX_AGE:
            prefix = '<strong>Source check overdue.</strong> Last verified '
        elif failed_at:
            prefix = '<strong>Latest source check failed.</strong> Last verified '
        else:
            prefix = '<strong>Report verified</strong> '
        status = f'<p class="status">{prefix}{time_label(checked)}. Observation dates are separate.</p>'
        archive = "\n".join(
            scene(day, latest=index == 0, exact_links=True)
            for index, day in enumerate(snapshot["acquisitions"])
        )
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        atlas_styles='<link rel="stylesheet" href="/assets/atlas.css"><link rel="stylesheet" href="/assets/maplibre-gl.css">',
        atlas_script='<script type="module" src="/assets/atlas.js"></script>',
        laboratory_link=_laboratory_link(snapshot, requested),
        study_link=(f'<a class="atlas-secondary" data-study-entry href="{escape(study_url, quote=True)}">'
                    'Open the fixed study · 13, 18 and 20 Dec 2026</a>') if study_url else "",
        observation_archive=archive,
        observation_timeline=time_rail(snapshot),
        environmental_memory=render_catalog_section(
            catalog, requested=requested, destination="laboratory",
            include_entries=False, heading="Historical archive",
        ),
        observation_request_status=_request_unavailable(snapshot, requested),
        evidence_xray=_evidence_xray(snapshot, requested),
        status=status,
    )
