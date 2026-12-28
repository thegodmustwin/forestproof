"""Refresh and serve the independent Geta visibility page."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
import re
from datetime import UTC, datetime, timedelta
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.sax.saxutils import escape
from urllib.parse import parse_qs, urlsplit

from tools.sentinel_visibility import study_page, study_snapshot
from tools.sentinel_visibility.build_home_page import render_home
from tools.sentinel_visibility.build_atlas_page import render_atlas
from tools.sentinel_visibility.build_discovery_page import render_discovery
from tools.sentinel_visibility.build_product_pages import render_product_page
from tools.sentinel_visibility.build_visibility_page import render
from tools.sentinel_visibility.project_visibility import project
from tools.sentinel_visibility.published_catalog import load_public_catalog
from tools.source_status.build_source_status import read_report, write_page


ASSETS = Path(__file__).with_name("assets")

LEARNING_ROUTES = {"/welcome", "/atlas/geta", "/discovery", "/visibility", "/tour",
                   "/research", "/guide", study_page.PATH}
LEARNING_UI = '''
<aside class="fp-learning-dock" aria-label="ForestProof help">
  <button class="fp-learning-trigger" type="button" data-fp-help-toggle aria-expanded="false" aria-controls="fp-learning-panel" hidden>
    <span aria-hidden="true">?</span><span>Help &amp; tour</span>
  </button>
  <section class="fp-learning-panel" id="fp-learning-panel" aria-labelledby="fp-learning-title" hidden>
    <p class="fp-learning-eyebrow">A guide that stays with you</p>
    <h2 id="fp-learning-title">Start with the page you’re on.</h2>
    <p>Explore dated satellite observations and their limits. The public Geta study shows visibility only; it is not a live forest-loss alert.</p>
    <div class="fp-learning-actions">
      <a class="fp-learning-visual-link" href="/tour#step-place"><strong>Start the five-step visual tour</strong><small>See the location, imagery, counts and open questions in order.</small></a>
      <button class="fp-learning-start" type="button" data-fp-tour-start>Walk me through this page</button>
      <a href="/guide">Read the full guide</a>
    </div>
    <p class="fp-learning-note">Skip or close the tour at any time. It does not change the page or save a case.</p>
  </section>
</aside>
<section class="fp-tour-card" data-fp-tour-card role="dialog" aria-labelledby="fp-tour-title" aria-describedby="fp-tour-copy" hidden>
  <div class="fp-tour-topline"><p class="fp-learning-eyebrow" data-fp-tour-progress></p><button class="fp-tour-close" type="button" data-fp-tour-close aria-label="Close guided tour">×</button></div>
  <h2 id="fp-tour-title" data-fp-tour-heading></h2>
  <p id="fp-tour-copy" data-fp-tour-copy></p>
  <div class="fp-tour-actions">
    <button class="fp-tour-skip" type="button" data-fp-tour-skip>Skip tour</button>
    <div><button class="fp-tour-back" type="button" data-fp-tour-back>Back</button><button class="fp-tour-next" type="button" data-fp-tour-next>Next</button></div>
  </div>
</section>
<script src="/assets/learning-tour.js" defer></script>
'''


def add_learning_layer(body: bytes, route: str) -> bytes:
    """Add a local, optional teaching layer to approved public HTML routes only."""
    if route not in LEARNING_ROUTES:
        return body
    page = body.decode("utf-8")
    if 'data-fp-help-toggle' in page:
        return body
    page = page.replace("</head>", '<link rel="stylesheet" href="/assets/learning-tour.css">\n</head>', 1)
    if "</body>" in page:
        page = page.replace("</body>", LEARNING_UI + "</body>", 1)
    elif "</html>" in page:
        page = page.replace("</html>", LEARNING_UI + "</html>", 1)
    return page.encode("utf-8")


def context_images():
    """Use the same checked historical assets for both legacy screens."""
    table = {}
    for item in json.loads((ASSETS / "geta-context.json").read_bytes())["items"]:
        day, name = item["date"], item["png"]
        key = item["grid"] + ":" + day
        if (key in table or item["grid"] != "T36MZE" or not re.fullmatch(r"\d{4}-\d\d-\d\d", day)
                or name != f"geta-context-{day}.png"
                or not re.fullmatch(r"S2[ABC]_36MZE_" + day.replace("-", "") + r"_\d+_L2A", item["scene"])
                or not study_snapshot.H.fullmatch(item["sha256"])):
            raise ValueError("Invalid context asset")
        table[key] = dict(src="/assets/" + name, **{k: item[k] for k in ("scene", "alt", "heading", "caption")})
    return table


CONTEXT = context_images()
IMAGE_HASHES = {"/assets/" + r["png"]: r["sha256"]
                for r in json.loads((ASSETS / "geta-context.json").read_bytes())["items"]}

ASSET_PATHS = {
    "/assets/atlas.css": (Path(__file__).resolve().parents[2] / "packages" / "ui" / "living-atlas.css", "text/css; charset=utf-8"),
    "/assets/earth-east.jpg": (Path(__file__).with_name("assets") / "earth-east.jpg", "image/jpeg"),
    "/assets/visibility.js": (Path(__file__).with_name("assets") / "visibility.js", "text/javascript; charset=utf-8"),
    "/assets/observation-tour.css": (ASSETS / "observation-tour.css", "text/css; charset=utf-8"),
    "/assets/home.js": (Path(__file__).with_name("assets") / "home.js", "text/javascript; charset=utf-8"),
    "/assets/learning-tour.js": (ASSETS / "learning-tour.js", "text/javascript; charset=utf-8"),
    "/assets/learning-tour.css": (ASSETS / "learning-tour.css", "text/css; charset=utf-8"),
    "/assets/discovery.js": (Path(__file__).with_name("assets") / "discovery.js", "text/javascript; charset=utf-8"),
    **{path: (ASSETS / Path(path).name, "image/png") for path in IMAGE_HASHES},
    study_page.JS: (ASSETS / "geta-study.js", "text/javascript; charset=utf-8"),
    "/assets/geta-context.json": (Path(__file__).with_name("assets") / "geta-context.json", "application/json; charset=utf-8"),
}
for _name, _mime in {
    "atlas.js": "text/javascript; charset=utf-8",
    "geta-geography.json": "application/json; charset=utf-8",
    "geography-provenance.json": "application/json; charset=utf-8",
    "geta-relief.png": "image/png",
    "atlas-runtime.json": "application/json; charset=utf-8",
    "world-context.geojson": "application/geo+json; charset=utf-8",
    "maplibre-gl.mjs": "text/javascript; charset=utf-8",
    "maplibre-gl-shared.mjs": "text/javascript; charset=utf-8",
    "maplibre-gl-worker.mjs": "text/javascript; charset=utf-8",
    "maplibre-gl.css": "text/css; charset=utf-8",
    "maplibre-LICENSE.txt": "text/plain; charset=utf-8",
}.items():
    ASSET_PATHS[f"/assets/{_name}"] = (Path(__file__).with_name("assets") / _name, _mime)
for _x in (615, 616):
    for _y in (512, 513):
        _name = f"terrain/10/{_x}/{_y}.png"
        ASSET_PATHS[f"/assets/{_name}"] = (Path(__file__).with_name("assets") / _name, "image/png")
PRODUCT_PAGES = {"/guide": "guide", "/research": "research"}
PUBLIC_PATHS = {study_page.PATH, "/atlas/geta", "/discovery", "/visibility", "/welcome", "/tour", *PRODUCT_PAGES, "/project.txt", "/robots.txt", "/sitemap.xml", *ASSET_PATHS}
DOCUMENT_PATHS = {"/project.txt", "/robots.txt", "/sitemap.xml"}
GUIDE = Path(__file__).resolve().parents[2] / "docs" / "PUBLIC_GUIDE.md"
ERRORS = (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError, AttributeError, HTTPException)


def public_document(route, hostname):
    """Serve the published guide and discovery files independently of report state."""
    if route == "/project.txt":
        try:
            body = GUIDE.read_text(encoding="utf-8").encode("utf-8")
            return 200, body, "text/plain; charset=utf-8"
        except (OSError, UnicodeError):
            return 503, b"ForestProof project guide unavailable. Please try again later.\n", "text/plain; charset=utf-8"
    if route == "/robots.txt":
        allowed = "\n".join(f"Allow: {path}$" for path in sorted(PUBLIC_PATHS))
        body = f"User-agent: *\nDisallow: /\n{allowed}\nSitemap: https://{hostname}/sitemap.xml\n"
        return 200, body.encode("utf-8"), "text/plain; charset=utf-8"
    if route != "/sitemap.xml":
        raise ValueError("Unknown public document route")
    urls = "".join(
        f"<url><loc>https://{escape(hostname)}{path}</loc></url>"
        for path in ("/welcome", "/atlas/geta", "/discovery", "/visibility", "/tour", "/research", "/guide", "/project.txt")
    )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{urls}</urlset>\n"
    )
    return 200, body.encode("utf-8"), "application/xml; charset=utf-8"


def read_state(path, now):
    state = read_report(path)
    if not isinstance(state, dict) or set(state) != {"attempted_at", "failed", "report"}:
        raise ValueError("Unexpected visibility state")
    attempted = datetime.fromisoformat(state["attempted_at"])
    failed = state["failed"]
    if attempted.utcoffset() != timedelta(0) or attempted > now or type(failed) is not bool:
        raise ValueError("Inconsistent check state")
    report = state["report"]
    snapshot = project(report, now=now) if report is not None else None
    if (snapshot and snapshot["checked"] > attempted) or (snapshot is None and not failed):
        raise ValueError("Inconsistent report state")
    return state, snapshot


def fetch(previous, now):
    # Raster packages are used only by the one-shot refresh.
    from tools.sentinel_visibility.inspect_visibility import inspect_recent
    return inspect_recent(previous, now)


def refresh(path, *, clock=lambda: datetime.now(UTC), inspect=fetch):
    try:
        state, _ = read_state(path, clock())
        previous = state["report"]
    except ERRORS:
        previous = None
    try:
        from rasterio.errors import RasterioError
    except ImportError:
        RasterioError = OSError
    start = clock()
    report = previous
    try:
        candidate = inspect(previous, start)
        finished = clock()
        snapshot = project(candidate, now=finished)
        if snapshot["checked"] < start:
            raise ValueError("Candidate report predates this check")
        report, failed = candidate, False
    except (*ERRORS, RasterioError, ImportError):
        finished = clock()
        failed = True
    write_page(path, json.dumps({"attempted_at": finished.isoformat(), "failed": failed, "report": report}))
    return failed


def study_entry(root, now):
    """Link only to the current, authorized version. Other pages remain independent."""
    if not root:
        return ""
    try:
        data, _ = study_snapshot.resolve(Path(root), None, now)
        return f"{study_page.PATH}?v={study_snapshot.identity(data)}"
    except ERRORS:
        return ""


def response_for(path, *, now, route="/visibility", query=None, catalog_path=None, study_root=None):
    if route == study_page.PATH:
        try:
            if not study_root:
                return 404, add_learning_layer(study_page.unavailable().encode(), route)
            root = Path(study_root)
            if query and (set(query) != {"v"} or len(query["v"]) != 1):
                raise ValueError("Invalid version")
            version = query["v"][0] if query else None
            data, share = study_snapshot.resolve(root, version, now)
            body = study_page.render(data, share=share, notice=study_page.health(root, now)).encode()
            return 200, add_learning_layer(body, route)
        except ERRORS:
            return 410, add_learning_layer(study_page.unavailable().encode(), route)
    study_url = study_entry(study_root, now) if route in ("/welcome", "/guide", "/atlas/geta", "/visibility") else ""
    status, body = rolling_response(path, now=now, route=route, query=query, catalog_path=catalog_path,
                                    study_url=study_url)
    if route in ("/visibility", "/atlas/geta"):
        table = json.dumps(CONTEXT, ensure_ascii=True).replace("<", "\\u003c")
        element = f'<script id="context-images" type="application/json">{table}</script>'
        body = body.replace(b"</head>", element.encode() + b"</head>", 1)
    return status, add_learning_layer(body, route)


def rolling_response(path, *, now, route, query, catalog_path, study_url=""):
    if route in PRODUCT_PAGES:
        return 200, render_product_page(PRODUCT_PAGES[route], study_url=study_url).encode("utf-8")
    if route == "/tour":
        return 200, Path(__file__).with_name("observation-tour.html").read_bytes()
    try:
        state, snapshot = read_state(path, now)
    except ERRORS:
        state, snapshot = None, None
    failed_at = datetime.fromisoformat(state["attempted_at"]) if state and state["failed"] else None
    catalog = load_public_catalog(catalog_path, now=now) if route in {"/atlas/geta", "/discovery", "/visibility"} else None
    if route == "/welcome":
        return 200, render_home(snapshot, now=now, failed_at=failed_at, study_url=study_url).encode("utf-8")
    if route == "/atlas/geta":
        return 200, render_atlas(
            snapshot, now=now, failed_at=failed_at, requested=query, catalog=catalog, study_url=study_url,
        ).encode("utf-8")
    if route == "/discovery":
        return 200, render_discovery(
            snapshot, now=now, failed_at=failed_at, catalog=catalog,
        ).encode("utf-8")
    body = render(snapshot, now=now, public=True, failed_at=failed_at,
                  requested=query if route == "/visibility" else None, catalog=catalog, study_url=study_url)
    return (200 if snapshot or (catalog and catalog["state"] == "available") else 503), body.encode("utf-8")


def serve(path, port, hostname):
    allowed_hosts = {hostname, f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self._page()

        def do_HEAD(self):
            self._page()

        def _page(self):
            if self.headers.get("Host") not in allowed_hosts:
                self.send_error(400)
                return
            parsed = urlsplit(self.path)
            route = parsed.path
            if route not in PUBLIC_PATHS:
                self.send_error(404)
                return
            try:
                if route in ASSET_PATHS:
                    asset, content_type = ASSET_PATHS[route]
                    status, body = 200, asset.read_bytes()
                    if route in IMAGE_HASHES and sha256(body).hexdigest() != IMAGE_HASHES[route]:
                        raise ValueError("Unexpected image bytes")
                elif route in DOCUMENT_PATHS:
                    status, body, content_type = public_document(route, hostname)
                else:
                    query = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=8)
                    status, body = response_for(
                        path, now=datetime.now(UTC), route=route, query=query,
                        catalog_path=os.environ.get("FORESTPROOF_PUBLIC_CATALOG_PATH"),
                        study_root=os.environ.get("FORESTPROOF_GETA_STUDY_DIR"),
                    )
                    content_type = "text/html; charset=utf-8"
            except ERRORS:
                self.send_error(503)
                return
            asset_etag = f'"{sha256(body).hexdigest()}"' if route in ASSET_PATHS else None
            cache_control = "public, max-age=0, must-revalidate" if asset_etag else "no-store"
            if asset_etag and self.headers.get("If-None-Match") == asset_etag:
                self.send_response(304)
                self.send_header("ETag", asset_etag)
                self.send_header("Cache-Control", cache_control)
                self.end_headers()
                return
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache_control)
            if asset_etag:
                self.send_header("ETag", asset_etag)
            self.send_header("X-Content-Type-Options", "nosniff")
            policy = "default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
            if route == study_page.PATH:
                policy = policy.replace("img-src 'self'", "img-src 'self' data:")
                self.send_header("Referrer-Policy", "no-referrer")
            if route == "/atlas/geta":
                policy = "default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; worker-src 'self'; connect-src 'self'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
            self.send_header("Content-Security-Policy", policy)
            self.end_headers()
            if self.command == "GET":
                self.wfile.write(body)

        def log_request(self, code="-", size="-"):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("refresh")
    listener = commands.add_parser("serve")
    listener.add_argument("--port", required=True, type=int)
    listener.add_argument("--hostname", required=True)
    args = parser.parse_args()

    try:
        if args.command == "refresh":
            failed = refresh(args.state)
            print("Visibility refresh failed. Last valid data retained." if failed else "Visibility report verified.")
            return int(failed)
        if not 1024 <= args.port <= 65535:
            parser.error("Choose an unprivileged listener port")
        serve(args.state, args.port, args.hostname)
    except ERRORS:
        parser.exit(1, "Visibility service failed. Check its state path or listener.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
