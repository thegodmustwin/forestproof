"""A self-contained private file or a gated, first-party study page."""
from datetime import timedelta
from html import escape
from pathlib import Path

from . import study_snapshot as s

ASSETS = Path(__file__).with_name("assets")
PATH = "/study/geta"
JS = "/assets/geta-study.js"
ZONES = ("Whole area", "Northwest", "North", "Northeast", "West", "Centre",
         "East", "Southwest", "South", "Southeast")
LIMIT = "Visibility alone cannot establish forest loss, cause or conditions on the ground."


def unavailable():
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Study unavailable · ForestProof</title><main style="max-width:36rem;'
            'margin:10vh auto;padding:1rem;font:1.2rem/1.6 system-ui"><b>ForestProof</b>'
            '<h1>Study unavailable</h1><p>We cannot show this exact record. Its approval may '
            'have expired or the evidence may have been withdrawn. No other dates have been '
            'substituted.</p><a href="/visibility">Open the separate rolling report</a></main></html>')


def health(root, now):
    """Optional prospective check ledger, deliberately separate from observation identity."""
    if not (root / "check.json").exists():
        return ""
    try:
        row = s.load(root / "check.json", 1024)
        s.fields(row, "attempted checked outcome")
        last, attempted = s.utc(row["checked"]), s.utc(row["attempted"])
        s.require(last <= attempted <= now)
        status = {"failed": "Source check failed.", "unchanged": "No new pass.",
                  "cloudy": "Cloudy pass received.", "success": "Source check succeeded."}[row["outcome"]]
        s.require(row["outcome"] == "failed" or last == attempted)
        overdue = " Check overdue." if now - last > timedelta(hours=13) else ""
        return (f"{status}{overdue} Last successful check {last:%d %b %Y %H:%M} UTC "
                f"({(now-last)//timedelta(hours=1)} hours ago). This dated study stays fixed.")
    except (ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        return "Check status unavailable. This dated study stays fixed."


def text_view(masks):
    """Whole-area comparison for readers without JavaScript."""
    total = s.N
    single = [mask.bit_count() for mask in masks]
    shared = [(masks[a] & masks[b]).bit_count() for a, b in ((0, 2), (1, 2), (0, 1))]
    history = s.last_seen(list(s.DAYS), masks, 2, (1 << total) - 1, 7)

    def metric(count):
        percent = "<0.1" if 0 < count / total < .001 else f"{100 * count / total:.1f}"
        return f"{count:,} of {total:,} ({escape(percent)}%)"

    unseen = (f'{history["unseen"]:,} points had no usable date in this window.'
              if history["unseen"] else "All points were seen at least once during this window.")
    return f"""<section id="fallback" aria-labelledby="fallback-heading">
<h2 id="fallback-heading">Whole area · December 2026</h2>
<p>Each pair counts the same points usable on both dates. Individual blocks need JavaScript.</p>
<dl class="text-counts">
<dt>13 and 20 Dec</dt><dd>{metric(shared[0])} shared</dd>
<dt>18 and 20 Dec</dt><dd>{metric(shared[1])} shared</dd>
<dt>13 and 18 Dec</dt><dd>{metric(shared[2])} shared</dd>
</dl>
<h3>Single dates</h3>
<p>{single[0]:,} points were usable on 13 Dec. {single[1]:,} points were usable on 18 Dec.
{single[2]:,} points were usable on 20 Dec.</p>
<h3>Last seen through 20 Dec</h3>
<p>Each point counts once. The last usable date for {history[s.DAYS[1]]:,} points was 18 Dec.
For {history[s.DAYS[0]]:,} it was 13 Dec and for {history[s.DAYS[2]]:,} it was 20 Dec.
{unseen}</p>
<p class="limit">{LIMIT}</p></section>"""


def render(data, *, local=False, share=False, notice=""):
    s.validate(data)
    rows = data["observations"]
    version = s.identity(data)
    masks = [s.unpack(r["mask"]) for r in rows]
    payload = dict(version=version, zones=ZONES, frame=s.FRAME, method=s.METHOD,
                   records=[{key: row[key] for key in ("date", "revision", "mask")} for row in rows],
                   share=share and not local)
    heading = ("Private preview" if local else "Dated study")
    links = "" if local else ('<a href="/welcome">Home</a><a href="/atlas/geta">Atlas</a>'
                              '<a href="/visibility">Rolling report</a>')
    reset = ('Reopen the preview without the selection.' if local else
             f'<a href="{PATH}?v={version}">Choose dates in this version</a>')
    credit = escape(s.CREDIT)
    choices = "".join(f'<option value="{i}">{name}</option>' for i, name in enumerate(ZONES))
    cells = "".join(f'<button class="zone" data-zone="{i}" aria-label="Select {name}">'
                    f'<span>{i}</span></button>' for i, name in enumerate(ZONES) if i)
    images, details = "", ""
    for i, row in enumerate(rows):
        day = row["date"][-2:] + " Dec"
        if row["image"]:
            images += (f'<img hidden id="photo{i}" width="335" height="333" '
                       f'alt="Sentinel-2 true colour on {day} 2026" src="data:image/png;base64,{row["image"]}">')
        state = "" if row["image"] else " · image unavailable"
        details += (f'<li>{day} at {row["acquisition"][11:19]} UTC · {row["usable"]:,} usable{state}'
                    f'<br><code>{row["scene"]}</code><br>Revision <code>{row["revision"]}</code></li>')
    view_choices = "".join(f'<button data-view="{k}">{v}</button>' for k, v in
                           (("first", "Earlier"), ("end", "Later"), ("joint", "Both dates"), ("last", "Last seen")))
    if payload["share"]:
        share_button = '<button id="copy">Copy summary and link</button><output id="copied"></output>'
    elif local:
        share_button = '<p class="muted">This offline preview has no summary copy button.</p>'
    else:
        share_button = ('<p class="muted">Summary copying is disabled. The page address identifies '
                        'this version and selection while the study is available.</p>')
    js = ('<script>' + (ASSETS / "geta-study.js").read_text("utf-8") + '</script>'
          if local else f'<script src="{JS}" defer></script>')
    css = (ASSETS / "geta-study.css").read_text("utf-8")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>Compare Geta satellite views · December 2026 · ForestProof</title>
<style>{css}</style></head><body><header><div class="wrap bar">
<b class="brand"><svg width="30" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor"
stroke-width="1.7" aria-hidden="true"><path d="M5 26Q-2 7 27 3Q31 29 5 26ZM2 30L21 10M11 20L11 13M11 20L20 20"/></svg>ForestProof</b>
<nav>{links}<span>{heading}</span></nav></div></header>
<main class="wrap">
<div class="intro">
<p class="eyebrow">Fixed study · Kenya · 13, 18 and 20 Dec 2026</p>
<h1>Geta satellite views</h1>
</div>
{f'<p class="warning">{escape(notice)}</p>' if notice else ''}
{text_view(masks)}
<p id="selection-error" class="warning" hidden>This selection is unavailable. {reset}</p>
<section id="explore" hidden aria-label="Geta comparison">
<p id="announce" class="sr" role="status" aria-atomic="true"></p>
<div class="columns">
<div class="select-line"><label for="place">Choose a block</label><select id="place">{choices}</select></div>
<section class="reading" aria-labelledby="answer">
<div class="eyebrow" id="scope"></div><h2 id="answer"></h2><p id="sentence"></p>
<p id="context" class="muted" hidden></p>
</section>
<section class="comparisons" aria-labelledby="compare-title">
<div class="compare-label"><h3 id="compare-title">Compare two dates</h3><span id="explain"></span></div>
<div id="pairs" role="group" aria-label="Choose two observations" aria-describedby="trade">
<button id="best"></button><button id="prev"></button><button id="long"></button><button id="older"></button>
</div><p id="trade"></p>
</section>
<section class="map" aria-label="Geta map">
<div class="stage">
<div class="map-caption"><span id="stamp"></span><span aria-hidden="true">↑ N</span></div>
<div id="frame">{images}<canvas width="334" height="332" aria-hidden="true"></canvas>
<div id="zones" role="group" aria-label="Select a block on the map">{cells}</div></div>
</div>
<div class="modes" role="group" aria-label="Map layer" aria-describedby="hint">{view_choices}</div>
<p class="hint" id="hint"></p>
</section>
<section class="history" aria-labelledby="cutoff" hidden>
<h3 id="cutoff"></h3><div id="history"></div><p id="unknown" class="muted"></p>
</section>
</div>
<p class="limit">{LIMIT}</p>
<details id="question"><summary>Could I check a particular date?</summary>
<label for="target">Day of interest in December 2026</label>
<input id="target" type="date" min="2026-12-13" max="2026-12-20"><p id="check"></p></details>
<details><summary>Read the dated summary</summary><p id="summary"></p>{share_button}</details>
</section>
<details><summary>Source, method and revisions</summary>
<p>Sentinel-2 Level-2A via Earth Search / Element 84, collection sentinel-2-l2a. {credit}.
Three selected acquisitions in the provisional Geta research area, Kenya. This rectangle has no official boundary status.</p>
<p>The study uses one grid, T36MZE. Each point represents the centre of a 20 m cell. The satellite
classification marks vegetation, bare ground or water as usable (SCL 4–6). Shadows, cloud,
missing data and all other classes stay unassessed. Some classifications may be wrong.
The 10 m colour views share the same acquisitions. Only the footprint of the counted cells is shown.
A usable point gives no verdict on forest condition.</p>
<p>Each percentage uses every sample point in the chosen area. The shared count includes a point
only when both dates were usable at that same place. Last seen uses observations from up to seven
elapsed days before the selected later date, plus that date. Both endpoints are included, so a
seven-day difference can cover eight calendar dates. Each point is counted once on its latest usable date.
For a fixed end date, the suggested pair has the most shared points within that window. A tie favours the more recent pass.
The earlier pair moves the end date back. The study is fixed and may omit other observations.</p>
<ul>{details}</ul><p>Study version <code>{version}</code><br>Area <code>{s.AREA_VERSION}</code> · Method <code>{s.METHOD}</code></p></details>
<footer>Sentinel-2 &nbsp; / &nbsp; {credit} · Earth Search / Element 84</footer></main>
<script type="application/json" id="study">{s.canonical(payload).decode()}</script>{js}</body></html>"""
