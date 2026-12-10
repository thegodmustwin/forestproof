"""Shared, allowlisted evidence inspector for the public Explore surfaces."""

from __future__ import annotations

from datetime import date, datetime
from html import escape
from urllib.parse import quote, urlencode

from tools.sentinel_visibility.project_visibility import observation_id
from tools.source_status.build_source_status import time_label


IMAGE_CONTEXT = {
    ("2026-11-08", "T36MZE"),
    ("2026-11-13", "T36MZE"),
}


def report_records(acquisitions: list[dict]) -> list[dict]:
    """Flatten only fields already admitted by the public visibility projection."""
    records = []
    for day in acquisitions:
        acquired = day["date"]
        if not isinstance(acquired, date):
            raise ValueError("Expected a validated acquisition date")
        for tile in day["tiles"]:
            identifier = tile.get("observation_id") or observation_id(acquired, tile["grid"])
            records.append({
                "observation_id": identifier,
                "date": acquired.isoformat(),
                "grid": tile["grid"],
                "visible": tile["visible"],
                "sampled": tile["sampled"],
                "vegetation": tile["vegetation"],
                "identity_basis": tile.get("identity_basis", "forestproof-derived-date-grid"),
            })
    return records


def select_record(records: list[dict], *, identifier=None, acquired_date=None, grid=None) -> dict | None:
    """Resolve an exact selection. Partial or mismatched values never fall back."""
    if identifier is not None:
        return next((record for record in records
                     if record["observation_id"] == identifier
                     and (acquired_date is None or record["date"] == acquired_date)
                     and (grid is None or record["grid"] == grid)), None)
    if acquired_date is not None and grid is not None:
        matches = [record for record in records
                   if record["date"] == acquired_date and record["grid"] == grid]
        return matches[0] if len(matches) == 1 else None
    if acquired_date is not None or grid is not None:
        return None
    if not records:
        return None
    default_grid = records[0]["grid"]
    candidates = [record for record in records if record["grid"] == default_grid]
    return max(candidates, key=lambda record: record["visible"] / record["sampled"])


def _exact_href(record: dict) -> str:
    if record.get("record_kind") == "environmental-memory":
        identifier = quote(record["observation_id"], safe="")
        version = quote(record["version"], safe="")
        return f"/atlas/geta?memory={identifier}&version={version}#environmental-memory-record"
    identifier = quote(record["observation_id"], safe="")
    grid = quote(record["grid"], safe="")
    acquired = quote(record["date"], safe="")
    return f"/atlas/geta?observation={identifier}&grid={grid}&date={acquired}#obs-{identifier}"


def _route_href(record: dict, destination: str) -> str:
    """Build a route link that carries one exact observation selection."""
    if record.get("record_kind") == "environmental-memory":
        target = "/visibility" if destination == "laboratory" else "/atlas/geta"
        query = urlencode({"memory": record["observation_id"], "version": record["version"]})
        return f"{target}?{query}#environmental-memory-record"
    if destination == "laboratory":
        query = urlencode({
            "observation": record["observation_id"],
            "grid": record["grid"],
            "date": record["date"],
        })
        return f"/visibility?{query}"
    return _exact_href(record)


def render_evidence_xray(
    records: list[dict],
    *,
    record: dict | None,
    checked: datetime | None,
    dynamic: bool = False,
    destination: str = "atlas",
) -> str:
    """Render the same source/quality/method panel for Atlas, Discovery and lab.

    `records` must come from `report_records` or the validated public memory projection,
    never from the provider's private receipt or unvalidated response.
    Dynamic callers update the selected record with textContent and DOM-created links.
    """
    if destination not in {"atlas", "laboratory"}:
        raise ValueError("Evidence X-Ray destination must be atlas or laboratory")
    attrs = (
        ' data-evidence-xray'
        + (' data-xray-dynamic' if dynamic else '')
        + f' data-xray-destination="{destination}"'
    )
    memory_record = bool(record and record.get("record_kind") == "environmental-memory")
    if record is None:
        identity = "No exact observation is selected. Choose a dated observation to inspect its evidence."
        observation_id = acquired_date = grid = "—"
        visible = sampled = vegetation = unassessed = "—"
        image = False
    else:
        basis = record.get("identity_basis", "forestproof-derived-date-grid")
        identity = (
            "The stable key uses a validated source item plus its date and grid. "
            "It is a ForestProof continuity key, not a provider URL."
            if "source-date-grid-item" in basis else
            "The stable key is derived from this report's date and grid; it does not identify a retained provider item."
        )
        observation_id = record["observation_id"]
        acquired_date = record["date"]
        grid = record["grid"]
        visible = f"{record['visible']:,}"
        sampled = f"{record['sampled']:,}"
        vegetation = f"{record['vegetation']:,}"
        unassessed = f"{record['sampled'] - record['visible']:,}"
        image = False if memory_record else (acquired_date, grid) in IMAGE_CONTEXT

    route_href = _route_href(record, destination) if record else "#"
    route_label = (
        "Continue with this exact observation in the observation lab →"
        if destination == "laboratory" else
        "Locate this exact observation in the Atlas →"
    )
    route_link = (
        f'<a class="evidence-xray-route" data-xray-route-link href="{escape(route_href, quote=True)}">'
        f'{route_label}</a>'
        if record else
        f'<a class="evidence-xray-route" data-xray-route-link href="#" hidden>{route_label}</a>'
    )

    def attr(name: str) -> str:
        return f' data-xray-{name}'

    date_markup = (
        f'<time{attr("date")} datetime="{escape(acquired_date, quote=True)}">{escape(acquired_date)}</time>'
        if record else f'<span{attr("date")}>—</span>'
    )
    checked_markup = time_label(checked) if checked is not None else "Not available"
    image_text = (
        "This catalog item is a retained derived SCL measurement; ForestProof does not retain its source raster."
        if memory_record else
        "A matching, published Sentinel-2 image crop is available."
        if image else "No published image crop matches this date and grid."
    )
    image_link = (
        '<a data-xray-image-link href="/assets/geta-context.json">Inspect image provenance →</a>'
        if image else '<a data-xray-image-link href="/assets/geta-context.json" hidden>Inspect image provenance →</a>'
    )

    if memory_record:
        source = record["source"]
        area = record["area"]
        policy = record["publication_policy"]
        version = escape(record["version"])
        terms_digest = escape(policy["terms_sha256"])
        retrieved_at = time_label(datetime.fromisoformat(source["asset_evidence"]["retrieved_at"]))
        source_asset = (
            f'<a href="{escape(source["asset_uri"], quote=True)}" rel="noreferrer">open source SCL asset</a>'
        )
        source_markup = (
            f"{escape(source['provider'])} · {escape(source['collection'])}; "
            f"native product <code>{escape(source['native_record_id'])}</code>; "
            f"{escape(source['attribution'])}. {source_asset}"
        )
        area_markup = (
            f"{escape(area['label'])} · {escape(area['boundary_status'])}. "
            f"Grid resolution {record['grid_metadata']['native_resolution_metres']} m; "
            f"WGS84 bounds {escape(', '.join(map(str, area['bounds_wgs84'])))}."
        )
        checked_markup = time_label(datetime.fromisoformat(record["last_checked_at"]))
        measurement_method = escape(record["measurement"]["method"])
        acquired_at_markup = escape(record["acquisition"]["datetime"])
        measured_at = time_label(datetime.fromisoformat(record["measurement"]["measured_at"]))
        source_evidence_markup = (
            f"Retrieved {retrieved_at}; upstream modified {escape(source['source_modified'])}; "
            f"measured {measured_at}; "
            f"{source['source_bytes']:,} bytes; ETag <code>{escape(source['entity_tag'])}</code>; "
            f"SHA-256 <code>{escape(source['source_sha256'])}</code>."
        )
        scl_counts = record["measurement"]["scl_counts_0_to_11"]
        classification_markup = ", ".join(
            f"{index}: {count:,}" for index, count in enumerate(scl_counts)
        )
        method_markup = (
            f"{measurement_method}; version <code>{version}</code>; measured {measured_at}. "
            f"The public catalog policy <code>{escape(policy['policy_id'])}</code> is approved through "
            f"{escape(policy['review_due'])}; <a href=\"{escape(policy['terms_uri'], quote=True)}\" "
            f"rel=\"noreferrer\">reviewed source terms</a>; terms SHA-256 <code>{terms_digest}</code>."
        )
        limit_text = " ".join(record["limitations"])
        retention_text = (
            "This exact record comes from the allowlisted published Environmental Memory projection. "
            "ForestProof stores derived measurements and source metadata under the reviewed policy; "
            "the source raster itself is not retained here."
        )
        image_link = ""
    else:
        acquired_at_markup = "Not separately retained for this rolling report."
        source_evidence_markup = "The rolling report does not retain this source-asset receipt."
        classification_markup = "Detailed SCL code counts are not separately retained in the rolling report."
        source_markup = (
            "Sentinel-2 Level-2A · Scene Classification Layer (SCL) coverage. "
            "The rolling aggregate report has no provider-native record link. "
            "The separate image manifest describes only the published context crops, not an alert feed."
        )
        area_markup = "Geta, Kenya · provisional research rectangle, not an official forest boundary."
        method_markup = (
            "SCL classes 4–6 count as visible surface; class 4 alone is counted as vegetation. "
            "Counts are 20 m pixel-centre samples and do not identify disturbance."
        )
        limit_text = (
            "Visibility is not forest change. Cloud, shadow, unclassified and missing centres remain unknown. "
            "SCL classes 4–6 count as visible surface; class 4 alone is counted as vegetation. "
            "Counts are 20 m pixel-centre samples within the provisional research rectangle."
        )
        retention_text = (
            "This page uses the current rolling report, not a connected historical archive. "
            "A shared key may later resolve to an explicit unavailable notice if its record is no longer published."
        )

    revisions = []
    if record and memory_record:
        revisions = [item for item in records
                     if item["observation_id"] == observation_id and item["version"] != record["version"]]
    revision_markup = "".join(
        f'<li><a href="{escape(_exact_href(item), quote=True)}">'
        f'Revision {item["revision"]} · {escape(item["version"][:12])} · '
        f'{"latest captured" if item["latest_captured"] else "earlier captured"} · exact version</a></li>'
        for item in revisions[:8]
    )
    if len(revisions) > 8:
        revision_markup += f'<li>{len(revisions) - 8:,} more retained revisions are not listed here.</li>'
    if not revision_markup:
        revision_markup = '<li data-xray-revisions-empty>No other captured revision is included in the reviewed archive.</li>'

    related = []
    if record:
        related = [item for item in records
                   if item["grid"] == grid and item["observation_id"] != observation_id]
    related_markup = "".join(
        f'<li><a href="{escape(_exact_href(item), quote=True)}">'
        f'{escape(date.fromisoformat(item["date"]).strftime("%d %b %Y"))} · {escape(item["grid"])} · exact observation</a></li>'
        for item in related[:8]
    )
    if len(related) > 8:
        related_markup += f'<li>{len(related) - 8:,} more same-grid records are available in <a href="/discovery?type=observation&amp;place=geta&amp;source=sentinel-2&amp;grid={quote(grid, safe="")}">Discovery</a>.</li>'
    if not related_markup:
        empty_related = (
            "No other retained record in this grid is included in the reviewed archive."
            if memory_record else
            "No other date in this grid is included in the current report."
        )
        related_markup = f'<li data-xray-related-empty>{escape(empty_related)}</li>'

    return f'''<details class="evidence-xray"{attrs}>
<summary>Evidence X-Ray · source, quality and method</summary>
<p class="evidence-xray-intro" data-xray-identity>{escape(identity)}</p>
<dl>
<div><dt>ForestProof observation key</dt><dd><code{attr("id")}>{escape(observation_id)}</code></dd></div>
<div><dt>Source and product</dt><dd>{source_markup}</dd></div>
<div><dt>Acquisition and grid</dt><dd>{date_markup} · <span{attr("grid")}>{escape(grid)}</span></dd></div>
<div><dt>Acquisition time</dt><dd>{acquired_at_markup}</dd></div>
<div><dt>Place</dt><dd>{area_markup}</dd></div>
<div><dt>Report check</dt><dd>{checked_markup}</dd></div>
<div><dt>Source asset evidence</dt><dd>{source_evidence_markup}</dd></div>
<div><dt>Method and publication</dt><dd>{method_markup}</dd></div>
<div><dt>Sample and uncertainty</dt><dd><span{attr("visible")}>{escape(visible)}</span> visible of <span{attr("sampled")}>{escape(sampled)}</span> sampled centres; <span{attr("vegetation")}>{escape(vegetation)}</span> classified as vegetation; <span{attr("unassessed")}>{escape(unassessed)}</span> remain unassessed.</dd></div>
<div><dt>SCL code counts, 0–11</dt><dd>{classification_markup}</dd></div>
{f'<div><dt>Other captured revisions</dt><dd><ul data-xray-revisions>{revision_markup}</ul></dd></div>' if memory_record else ''}
<div><dt>Image context</dt><dd><span data-xray-image>{escape(image_text)}</span> {image_link}</dd></div>
<div><dt>Related observations</dt><dd><ul data-xray-related>{related_markup}</ul></dd></div>
<div><dt>Investigation relationship</dt><dd>No public investigation or outcome is linked to this observation.</dd></div>
</dl>
{route_link}
<p class="evidence-xray-limit"><strong>Interpretation limit.</strong> {escape(limit_text)}</p>
<p class="evidence-xray-retention">{retention_text}</p>
<a class="evidence-xray-method" href="/guide#coverage">Read the sampling method and limits →</a>
</details>'''
