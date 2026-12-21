"""Capture one bounded, local-only snapshot of one pinned GNW alert release.

This is a research utility, not an application adapter, scheduler, or public
data endpoint. It reads the already-established local research rectangle from
the owner's private PowerShell query helper, prompts for the API key without
echoing it, and makes exactly one read-only request after an explicit RUN.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import math
import os
import re
import shutil
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


DATASET = "gfw_integrated_dist_alerts"
RELEASE = "v20261220"
API_ORIGIN = "https://data-api.globalforestwatch.org"
MAX_ROWS = 10_000
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
TIMEOUT_SECONDS = 45
PRIVATE_HELPER_NAME = "query_gfw_dist_alerts_geta.ps1"
CONFIDENCE_FIELD = "gfw_integrated_dist_alerts__confidence"
DATE_FIELD = "gfw_integrated_dist_alerts__date"
DATE_CONF_FIELD = "gfw_integrated_dist_alerts__date_conf"
INTENSITY_FIELD = "gfw_integrated_dist_alerts__intensity"


class SafeCaptureError(RuntimeError):
    """A user-safe failure message with no request body or credential data."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req: Request, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        # Never forward x-api-key to a redirect destination.
        return None


def _private_area_of_interest() -> tuple[dict[str, Any], Path]:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        raise SafeCaptureError("Windows LOCALAPPDATA is unavailable; no request was made.")
    source = Path(local_app_data) / "ForestProof" / PRIVATE_HELPER_NAME
    try:
        text = source.read_text(encoding="utf-8-sig")
    except OSError:
        raise SafeCaptureError(
            "The existing private Geta research helper was not found; no request was made."
        ) from None

    matches = re.findall(
        r"^\s*\$geometry\s*=\s*ConvertFrom-Json\s+'(\{.*\})'\s*$",
        text,
        flags=re.MULTILINE,
    )
    if len(matches) != 1:
        raise SafeCaptureError(
            "The private research rectangle could not be read safely; no request was made."
        )
    try:
        geometry = json.loads(matches[0])
    except json.JSONDecodeError:
        raise SafeCaptureError(
            "The private research rectangle is not valid GeoJSON; no request was made."
        ) from None
    _validate_rectangle(geometry)
    return geometry, source


def _validate_rectangle(geometry: Any) -> tuple[float, float, float, float]:
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        raise SafeCaptureError("The local area must be one rectangular GeoJSON Polygon.")
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or len(coordinates) != 1:
        raise SafeCaptureError("The local area must have one exterior ring and no holes.")
    ring = coordinates[0]
    if not isinstance(ring, list) or len(ring) != 5:
        raise SafeCaptureError("The local area must be a closed four-corner rectangle.")
    points: list[tuple[float, float]] = []
    for item in ring:
        if not isinstance(item, list) or len(item) != 2:
            raise SafeCaptureError("The local rectangle has an unsupported coordinate shape.")
        x, y = item
        if isinstance(x, bool) or isinstance(y, bool):
            raise SafeCaptureError("The local rectangle contains invalid coordinates.")
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            raise SafeCaptureError("The local rectangle contains invalid coordinates.")
        if not math.isfinite(float(x)) or not math.isfinite(float(y)):
            raise SafeCaptureError("The local rectangle contains non-finite coordinates.")
        if not (-180 <= float(x) <= 180 and -90 <= float(y) <= 90):
            raise SafeCaptureError("The local rectangle is outside WGS84 limits.")
        points.append((float(x), float(y)))
    west = min(point[0] for point in points)
    east = max(point[0] for point in points)
    south = min(point[1] for point in points)
    north = max(point[1] for point in points)
    expected = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    if points != expected or west >= east or south >= north:
        raise SafeCaptureError("The local area is not the expected closed rectangle.")
    if east - west > 0.1 or north - south > 0.1:
        raise SafeCaptureError("The local rectangle exceeds the 0.1-degree research limit.")
    return west, south, east, north


def _read_response_limited(response: Any) -> bytes:
    length = response.headers.get("Content-Length")
    if length is not None:
        text_length = str(length)
        if (len(text_length) > 10 or not text_length.isascii() or not text_length.isdigit()
                or int(text_length) > MAX_RESPONSE_BYTES):
            raise SafeCaptureError("The provider response exceeded the local size limit; nothing was saved.")
    encoding = response.headers.get("Content-Encoding", "identity").lower()
    if encoding not in ("", "identity"):
        raise SafeCaptureError("The provider returned an unsupported encoding; nothing was saved.")
    content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise SafeCaptureError("The provider returned a non-JSON response; nothing was saved.")
    body = bytearray()
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while True:
        if time.monotonic() > deadline:
            raise SafeCaptureError("The provider response exceeded the time limit; nothing was saved.")
        chunk = response.read(min(65_536, MAX_RESPONSE_BYTES + 1 - len(body)))
        if time.monotonic() > deadline:
            raise SafeCaptureError("The provider response exceeded the time limit; nothing was saved.")
        if not isinstance(chunk, bytes):
            raise SafeCaptureError("The provider response could not be read safely; nothing was saved.")
        if not chunk:
            break
        body.extend(chunk)
        if len(body) > MAX_RESPONSE_BYTES:
            raise SafeCaptureError("The provider response exceeded the local size limit; nothing was saved.")
    if length is not None and len(body) != int(length):
        raise SafeCaptureError("The provider response was incomplete; nothing was saved.")
    return bytes(body)


def _fetch_once(api_key: str, geometry: dict[str, Any]) -> tuple[bytes, dict[str, Any], str]:
    sql = (
        "SELECT latitude, longitude, "
        f"{DATE_FIELD}, {DATE_CONF_FIELD}, {CONFIDENCE_FIELD}, {INTENSITY_FIELD} "
        f"FROM results LIMIT {MAX_ROWS + 1}"
    )
    request_body = json.dumps({"sql": sql, "geometry": geometry}, separators=(",", ":"), allow_nan=False).encode()
    request = Request(
        f"{API_ORIGIN}/dataset/{DATASET}/{RELEASE}/query/json",
        data=request_body,
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "Cache-Control": "no-store",
            "Content-Type": "application/json",
            "User-Agent": "ForestProof bounded research snapshot/0.1",
            "x-api-key": api_key,
        },
        method="POST",
    )
    try:
        with build_opener(_NoRedirect()).open(request, timeout=TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise SafeCaptureError(f"The provider returned HTTP {response.status}; nothing was saved.")
            raw = _read_response_limited(response)
    except HTTPError as error:
        status = error.code
        error.close()
        raise SafeCaptureError(f"The provider returned HTTP {status}; response details were withheld.") from None
    except (URLError, TimeoutError, OSError):
        raise SafeCaptureError("The provider request failed or timed out; sensitive details were withheld.") from None

    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SafeCaptureError("The provider response was not valid JSON; nothing was saved.") from None
    if not isinstance(payload, dict) or payload.get("status") != "success" or not isinstance(payload.get("data"), list):
        raise SafeCaptureError("The provider response did not match the expected success envelope; nothing was saved.")
    rows = payload["data"]
    if len(rows) > MAX_ROWS:
        raise SafeCaptureError("The response reached the row guardrail; narrow the query before any capture.")
    return raw, payload, hashlib.sha256(request_body).hexdigest()


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _build_snapshot(payload: dict[str, Any], geometry: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int], list[str]]:
    west, south, east, north = _validate_rectangle(geometry)
    rows = payload["data"]
    features: list[dict[str, Any]] = []
    out_of_rectangle = 0
    dates: list[str] = []
    confidence_values: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise SafeCaptureError("The provider returned an unsupported row; nothing was saved.")
        required_fields = {"latitude", "longitude", DATE_FIELD, DATE_CONF_FIELD, CONFIDENCE_FIELD, INTENSITY_FIELD}
        if not required_fields.issubset(row):
            raise SafeCaptureError("The provider row fields changed; nothing was saved.")
        longitude = _finite_number(row.get("longitude"))
        latitude = _finite_number(row.get("latitude"))
        if longitude is None or latitude is None or not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
            raise SafeCaptureError("A returned row had invalid coordinates; nothing was saved.")
        if not (west <= longitude <= east and south <= latitude <= north):
            out_of_rectangle += 1
            continue

        alert_date = row.get(DATE_FIELD)
        confidence = row.get(CONFIDENCE_FIELD)
        date_confidence = row.get(DATE_CONF_FIELD)
        intensity = row.get(INTENSITY_FIELD)
        if alert_date is not None and not isinstance(alert_date, (str, int, float)):
            raise SafeCaptureError("A returned alert date had an unsupported value; nothing was saved.")
        if confidence is not None and not isinstance(confidence, (str, int, float)):
            raise SafeCaptureError("A returned confidence value had an unsupported type; nothing was saved.")
        if date_confidence is not None and not isinstance(date_confidence, (str, int, float)):
            raise SafeCaptureError("A returned date-confidence value had an unsupported type; nothing was saved.")
        if intensity is not None and not isinstance(intensity, (str, int, float)):
            raise SafeCaptureError("A returned intensity value had an unsupported type; nothing was saved.")
        if alert_date is not None:
            dates.append(str(alert_date))
        if confidence is not None:
            confidence_values.add(str(confidence))
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
                "properties": {
                    "provider_alert_date": alert_date,
                    "provider_confidence": confidence,
                    "provider_date_confidence": date_confidence,
                    # The public field catalogue does not define a unit for intensity.
                    "provider_intensity_uninterpreted": intensity,
                },
            }
        )
    collection = {"type": "FeatureCollection", "features": features}
    summary = {"returned_rows": len(rows), "included_cell_centres": len(features), "outside_rectangle_excluded": out_of_rectangle}
    return collection, summary, sorted(confidence_values)


def _write_private_capture(raw: bytes, collection: dict[str, Any], manifest: dict[str, Any]) -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        raise SafeCaptureError("Windows LOCALAPPDATA is unavailable; no output was written.")
    root = Path(local_app_data) / "ForestProof" / "GNWResearch"
    root.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex[:12]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    final_dir = root / f"geta-{RELEASE}-{stamp}-{run_id}"
    partial_dir = root / f".{run_id}.partial"
    partial_dir.mkdir(exist_ok=False)
    try:
        response_path = partial_dir / "source-response.json"
        snapshot_path = partial_dir / "snapshot.geojson"
        manifest_path = partial_dir / "manifest.json"
        response_path.write_bytes(raw)
        snapshot_path.write_text(json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        partial_dir.rename(final_dir)
    except Exception:
        shutil.rmtree(partial_dir, ignore_errors=True)
        raise
    return final_dir


def main() -> int:
    try:
        geometry, private_helper = _private_area_of_interest()
        geometry_bytes = json.dumps(geometry, separators=(",", ":"), allow_nan=False).encode()
        print("ForestProof Geta research snapshot")
        print(f"Pinned dataset release: {DATASET}/{RELEASE}")
        print("One read-only API request; no retry; no scheduled polling.")
        print(f"Maximum response: {MAX_ROWS:,} returned rows and {MAX_RESPONSE_BYTES:,} response bytes.")
        print("The request may consume GNW API credits or quota; published numeric cost is unknown.")
        print("Output stays under your Windows LOCALAPPDATA, outside the repository.")
        print("The rectangle is read from your existing private local helper and is never printed.")
        try:
            approval = input("Type RUN to make this one request, or press Enter to cancel: ")
        except (EOFError, KeyboardInterrupt):
            print("Cancelled. No API request was made.")
            return 0
        if approval != "RUN":
            print("Cancelled. No API request was made.")
            return 0

        try:
            api_key = getpass.getpass("Paste the GFW API key from Bitwarden (hidden): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("Cancelled. No API request was made.")
            return 0
        if not api_key or len(api_key) > 512 or any(ord(char) < 33 or ord(char) > 126 for char in api_key):
            raise SafeCaptureError("The API key input was empty or had an unsupported format; no request was made.")

        print("Sending one bounded request to the pinned release...")
        try:
            raw, payload, request_sha256 = _fetch_once(api_key, geometry)
        finally:
            # Drop the local reference. Python cannot guarantee immediate
            # erasure of immutable strings from process memory.
            api_key = ""
        collection, counts, confidence = _build_snapshot(payload, geometry)
        alert_dates = [str(item) for item in (feature["properties"]["provider_alert_date"] for feature in collection["features"]) if item is not None]
        manifest = {
            "capture_kind": "private local research snapshot; not a live feed",
            "dataset": DATASET,
            "source_release": RELEASE,
            "source_url": f"{API_ORIGIN}/dataset/{DATASET}/{RELEASE}/query/json",
            "checked_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "private_area_source": private_helper.name,
            "private_area_sha256": hashlib.sha256(geometry_bytes).hexdigest(),
            "request_body_sha256": request_sha256,
            "response_sha256": hashlib.sha256(raw).hexdigest(),
            "response_bytes": len(raw),
            "api_status": payload.get("status"),
            **counts,
            "row_guardrail": MAX_ROWS,
            "response_byte_guardrail": MAX_RESPONSE_BYTES,
            "completeness": "unknown; the client row guardrail was not exceeded, but provider completeness semantics are not verified",
            "result_state": "rows_returned" if counts["included_cell_centres"] else "no_cell_centres_in_rectangle",
            "alert_date_min": min(alert_dates) if alert_dates else None,
            "alert_date_max": max(alert_dates) if alert_dates else None,
            "provider_confidence_values": confidence,
            "intensity_interpretation": "uninterpreted; catalogue unit/description was not found",
            "citation": "Global Integrated Disturbance Alerts. UMD/GLAD and WUR, accessed through Global Nature Watch.",
            "limitations": [
                "Point coordinates are source-reported raster cell centres, not incident boundaries.",
                "The query returning no rows or no cell centres does not prove no disturbance or complete source coverage.",
                "Provider alert dates and confidence are not ground verification, cause, legality, or ForestProof review.",
                "Pixel rows are not incidents or an area estimate; the integrated product includes vegetation disturbance.",
                "This local capture does not establish permitted public redistribution, service quota, or recurring cost.",
            ],
        }
        out = _write_private_capture(raw, collection, manifest)
        print(f"Capture written locally: {out}")
        print(f"Rows returned: {counts['returned_rows']:,}")
        print(f"Cell centres inside the research rectangle: {counts['included_cell_centres']:,}")
        print(f"Boundary-intersecting centres outside the rectangle excluded: {counts['outside_rectangle_excluded']:,}")
        if alert_dates:
            print(f"Provider alert-date range: {manifest['alert_date_min']} through {manifest['alert_date_max']}")
        print("No key, coordinates, or individual alert rows were printed.")
        print("Keep this directory private; do not commit or upload its GeoJSON or source response.")
        return 0
    except SafeCaptureError as error:
        print(f"CAPTURE DID NOT COMPLETE: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Cancelled. No further request was made.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
