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


def render(data, *, local=False, share=False, notice=""):
    s.validate(data)
    rows = data["observations"]
    version = s.identity(data)
    region = (1 << s.N) - 1
    masks = [s.unpack(r["mask"]) for r in rows]
    dates = list(s.DAYS)
    best = s.score(dates, masks, 2, region)
    last = s.last_seen(dates, masks, 2, region, 7)
    title = "When was this part of Geta last visible?"
    payload = dict(version=version, zones=ZONES, frame=s.FRAME, method=s.METHOD,
                   records=[{key: row[key] for key in ("date", "revision", "mask")} for row in rows],
                   share=share and not local)
    heading = ("Private preview" if local else "Dated study")
    links = "" if local else '<a href="/welcome">Home</a><a href="/atlas/geta">Geta Atlas</a>'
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
    share_button = ('<button id="copy">Copy summary and link</button><output id="copied"></output>'
                    if payload["share"] else '<p class="muted">Sharing is off for this record.</p>')
    js = ('<script>' + (ASSETS / "geta-study.js").read_text("utf-8") + '</script>'
          if local else f'<script src="{JS}" defer></script>')
    css = (ASSETS / "geta-study.css").read_text("utf-8")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>Geta · 20 December 2026 · ForestProof</title>
<style>{css}</style></head><body><header><div class="wrap bar">
<b class="brand"><svg width="30" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor"
stroke-width="1.7" aria-hidden="true"><path d="M5 26Q-2 7 27 3Q31 29 5 26ZM2 30L21 10M11 20L11 13M11 20L20 20"/></svg>ForestProof</b>
<nav>{links}<span>{heading}</span></nav></div></header>
<main class="wrap"><div class="eyebrow">Geta, Kenya &nbsp; / &nbsp; 13–20 Dec 2026</div>
<h1>{title}</h1>
{f'<p class="warning">{escape(notice)}</p>' if notice else ''}
<p id="fallback">This text view always describes the whole area as of 20 Dec 2026. Out of {s.N:,} sample points, {last[dates[2]]:,} were
last usable on 20 Dec, {last[dates[1]]:,} on 18 Dec and {last[dates[0]]:,} on 13 Dec.
{last["unseen"]:,} have no usable view. The largest overlap with 20 Dec among these dates was
{best["count"]:,} points on {best["reference"][-2:]} Dec. The previous pass shared
{(masks[1]&masks[2]).bit_count():,}. {LIMIT} Turn on JavaScript to explore individual blocks.</p>
<section id="explore" hidden><p id="announce" class="sr" role="status" aria-atomic="true"></p>
<div class="columns"><section class="left" aria-label="Landscape">
<div class="select-line"><label for="place">Choose a block</label><select id="place">{choices}</select></div>
<div class="stage"><div id="frame">{images}<canvas width="334" height="332" aria-hidden="true"></canvas>
<div id="zones">{cells}</div></div><div class="tag" id="stamp"></div><span class="north" aria-hidden="true">↑ N</span></div>
<div class="modes" role="group" aria-label="Map layer">{view_choices}</div>
<p class="hint" id="hint"></p></section>
<section class="right" aria-label="What was visible">
<div class="eyebrow" id="scope"></div><h2 id="answer"></h2><p id="sentence"></p>
<div id="history"></div><p id="unknown" class="muted"></p>
<div class="rule"></div><h3>Compare two dates</h3><p id="explain"></p>
<div id="pairs" role="group" aria-label="Choose two observations">
<button id="best"></button><button id="prev"></button><button id="long"></button><button id="older"></button>
</div><p id="trade"></p><p class="limit">{LIMIT}</p>
</section></div>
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
<p>Each percentage uses every sample point in the chosen block. Last seen uses the seven days
ending on the selected later date, inclusive of both endpoints. The recommended earlier pass has
the largest number of points usable on both dates within that interval. A tie favours the more recent pass.
The earlier pair moves the end date back. The study is fixed and may omit other observations.</p>
<ul>{details}</ul><p>Study version <code>{version}</code><br>Area <code>{s.AREA_VERSION}</code> · Method <code>{s.METHOD}</code></p></details>
<footer>Sentinel-2 &nbsp; / &nbsp; {credit} · Earth Search / Element 84</footer></main>
<script type="application/json" id="study">{s.canonical(payload).decode()}</script>{js}</body></html>"""
