"""Render discovery from the already validated, public visibility projection.

Only explicitly selected public fields enter the page; no raw provider receipts,
private records or source-state files are indexed.
"""
from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

from tools.sentinel_visibility.build_visibility_page import CHECK_MAX_AGE, percent_label
from tools.sentinel_visibility.evidence_xray import IMAGE_CONTEXT, render_evidence_xray, report_records
from tools.sentinel_visibility.catalog_views import catalog_records, render_catalog_search_results
from tools.sentinel_visibility.project_visibility import observation_id
from tools.source_status.build_source_status import time_label

TEMPLATE = Path(__file__).with_name("discovery.html")


def _observation(day, tile, *, checked, records):
    date = day["date"]
    grid = tile["grid"]
    visible, sampled = tile["visible"], tile["sampled"]
    image = (date.isoformat(), grid) in IMAGE_CONTEXT
    share = percent_label(visible, sampled)
    quality = "clearer" if visible / sampled >= .1 else "limited"
    image_text = "Published image context available." if image else "Matching image context unavailable."
    identifier = tile.get("observation_id") or observation_id(date, grid)
    url = f"/atlas/geta?grid={escape(grid, quote=True)}&amp;date={date.isoformat()}&amp;observation={escape(identifier, quote=True)}"
    record = next(item for item in records if item["observation_id"] == identifier)
    xray = render_evidence_xray(records, record=record, checked=checked, destination="atlas")
    return f'''<article class="result" data-search-record data-kind="observation" data-observation-id="{escape(identifier, quote=True)}" data-place="geta" data-source="sentinel-2" data-quality="{quality}" data-date="{date.isoformat()}" data-grid="{escape(grid, quote=True)}" data-search="geta kenya sentinel-2 sentinel optical coverage visibility observation surface unassessed unknown {identifier} {date.isoformat()} {date.strftime('%d %B %Y').lower()} {date.strftime('%d %b %Y').lower()} {escape(grid.lower(), quote=True)} {'image available' if image else 'missing imagery'}">
<p class="eyebrow">Optical coverage · Sentinel-2 · {escape(grid)}</p>
<h3><a href="{url}">Geta · <time datetime="{date.isoformat()}">{date.strftime('%d %b %Y')}</time> · {escape(grid)}</a></h3>
<p>{visible:,} of {sampled:,} sampled centres visible ({share}). {image_text}</p>
<p class="limit">Usable optical coverage, not a forest-loss alert. The research rectangle is provisional.</p>
<p class="why" data-why>Included in the published visibility report. <a href="/guide#coverage">How coverage is measured</a>{' · <a href="/assets/geta-context.json">Image provenance</a>' if image else ''}</p>
{xray}
</article>'''


def render_discovery(
    snapshot: dict | None, *, now: datetime, failed_at: datetime | None = None,
    catalog: dict | None = None,
) -> str:
    if snapshot is None:
        status = '<strong>Observation report unavailable.</strong> Published observations will appear after a report is verified.'
        observations = ''
    else:
        checked = snapshot["checked"]
        if now - checked >= CHECK_MAX_AGE:
            prefix = '<strong>Source check overdue.</strong> Last verified '
        elif failed_at:
            prefix = '<strong>Latest source check failed.</strong> Last verified '
        else:
            prefix = '<strong>Report verified</strong> '
        status = prefix + time_label(checked) + '. Observation dates are separate.'
        records = report_records(snapshot["acquisitions"])
        observations = '\n'.join(
            _observation(day, tile, checked=checked, records=records)
            for day in snapshot['acquisitions'] for tile in day['tiles']
        )
    archive_records = catalog_records(catalog)
    if archive_records:
        observations = '''<aside class="memory-search-note" role="note"><strong>Historical archive results</strong><span>These are retained, approved derived SCL measurements. Open a result to inspect its stable source identity and Evidence X-Ray. The current rolling report and retained archive have separate availability.</span></aside>
''' + observations + '\n' + render_catalog_search_results(catalog)
    catalog_state = (catalog or {}).get('state', 'disabled')
    if catalog_state == 'available':
        status += f' · Environmental Memory: {len(archive_records):,} approved retained record(s).'
    elif catalog_state == 'unavailable':
        status += ' · Environmental Memory is temporarily unavailable; the rolling report remains separate.'
    else:
        status += ' · The historical archive is not connected in this preview.'

    date_values = set()
    if snapshot is not None:
        date_values.update(day['date'].isoformat() for day in snapshot['acquisitions'])
    date_values.update(record['date'] for record in archive_records)
    dates = ''.join(
        f'<option value="{value}">{datetime.fromisoformat(value).strftime("%d %b %Y")}</option>'
        for value in sorted(date_values, reverse=True)
    )
    suggested_date = ''
    if snapshot and snapshot['acquisitions']:
        day = snapshot['acquisitions'][0]['date']
        label = day.strftime('%d %B %Y').lstrip('0')
        suggested_date = f'<button type="button" data-suggestion="{escape(label, quote=True)}">{escape(label)}</button>'
    elif archive_records:
        label = datetime.fromisoformat(archive_records[0]['date']).strftime('%d %B %Y').lstrip('0')
        suggested_date = f'<button type="button" data-suggestion="{escape(label, quote=True)}">{escape(label)}</button>'
    suggested_grid = ''
    if snapshot and any(tile['grid'] == 'T36MZE' for day in snapshot['acquisitions'] for tile in day['tiles']):
        suggested_grid = '<button type="button" data-suggestion="T36MZE">T36MZE</button>'
    elif any(record['grid'] == 'T36MZE' for record in archive_records):
        suggested_grid = '<button type="button" data-suggestion="T36MZE">T36MZE</button>'
    suggested_date += '<button type="button" data-suggestion="unassessed">What stayed unassessed?</button>'
    suggested_grid += '<button type="button" data-quality-suggestion="clearer">Show clearer views</button>'
    suggested_grid += '<button type="button" data-quality-suggestion="limited">Show limited views</button>'
    return Template(TEMPLATE.read_text(encoding='utf-8')).substitute(status=status, observations=observations, dates=dates, suggested_date=suggested_date, suggested_grid=suggested_grid)
