"""Render the public Living Atlas entry from the reviewed visibility snapshot."""

from html import escape
from pathlib import Path
from string import Template

from tools.sentinel_visibility.build_visibility_page import CHECK_MAX_AGE
from tools.source_status.build_source_status import day_label, time_label

TEMPLATE = Path(__file__).with_name("welcome.html")


def hero(study_url):
    if not study_url:
        return {
            "headline": "Every landscape has a story.<em>Follow the evidence.</em>",
            "lede": "Explore real satellite visibility measurements over Geta, Kenya, and learn what those observations can and cannot establish.",
            "actions": ('<a class="button" href="/atlas/geta">Explore Geta Atlas</a>'
                        '<a class="text-link" href="/visibility">Open the rolling report</a>'),
        }
    return {
        "headline": "Every landscape<em>has a memory.</em>",
        "lede": ("Where could a satellite see the same ground twice? Explore nine blocks in Geta, Kenya, "
                 "in a fixed study of 13, 18 and 20 December 2026."),
        "actions": (f'<a class="button" data-study-entry href="{escape(study_url, quote=True)}">'
                    'Compare Geta satellite views</a>'
                    '<a class="text-link" href="/atlas/geta">Explore Geta Atlas</a>'),
    }


def render_home(snapshot, *, now, failed_at=None, study_url=""):
    template = Template(TEMPLATE.read_text(encoding="utf-8"))
    intro = hero(study_url)
    if snapshot is None:
        return template.substitute(
            **intro,
            snapshot=(
                '<p class="eyebrow">Geta visibility</p><h3>Report unavailable</h3>'
                '<p class="brief-intro">Check back after the next verified source report.</p>'
                '<p class="brief-footer"><a href="/visibility">View report status</a></p>'
            ),
            attribution="",
        )

    latest = snapshot["acquisitions"][0]
    rows = []
    for tile in latest["tiles"]:
        percent = tile["visible"] / tile["sampled"] * 100
        label = "&lt;0.1%" if 0 < percent < 0.1 else f"{percent:.1f}%" if percent else "0%"
        rows.append(
            f'<li><span class="grid-label">{tile["grid"]}</span>'
            f'<span class="track" aria-hidden="true"><span style="width:{percent:.6f}%"></span></span>'
            f'<strong>{label}<span hidden> visible</span></strong></li>'
        )
    checked = snapshot["checked"]
    if now - checked >= CHECK_MAX_AGE:
        status = "<strong>Source check overdue.</strong> Last verified "
    elif failed_at:
        status = "<strong>Latest source check failed.</strong> Last verified "
    else:
        status = "Source files checked "
    return template.substitute(
        **intro,
        snapshot=(
            '<p class="eyebrow">Rolling report · Latest sampled pass</p>'
            f'<h3>{day_label(latest["date"])}</h3>'
            '<p class="brief-intro">Usable coverage in each overlapping grid.</p>'
            f'<ul class="quick-read" aria-label="Visible share by grid">{"".join(rows)}</ul>'
            f'<p class="brief-caption">{status}{time_label(checked)}.</p>'
            '<p class="brief-footer"><a href="/visibility">Open the rolling report</a></p>'
        ),
        attribution=f'· Contains modified Copernicus Sentinel data [{latest["date"].year}]',
    )
