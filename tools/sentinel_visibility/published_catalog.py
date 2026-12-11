"""Validate and read only the allowlisted Environmental Memory projection.

The web service never reads the private SQLite archive or permission document.
An operator must explicitly configure a projection exported by
``environmental_memory.public_projection``. A missing or invalid projection
leaves the rolling report available and the historical catalog unavailable.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
import json
from pathlib import Path
import re
from urllib.parse import urlparse

from tools.sentinel_visibility.environmental_memory import (
    AREA_ID,
    AREA_LABEL,
    ASSET_HOST,
    CATALOG_SCHEMA,
    OBSERVATION_IDENTITY_KIND,
    OBSERVATION_SCHEMA,
    ITEM_ID,
    SOURCE_PRODUCT,
    content_version_id,
)
from tools.sentinel_visibility.project_visibility import BOUNDS, GRID_COUNTS, observation_id


MAX_CATALOG_BYTES = 32 * 1024 * 1024
MAX_CATALOG_RECORDS = 10_000
HEX_256 = re.compile(r"[0-9a-f]{64}\Z")
ETAG = re.compile(r'"[0-9a-f]{32}(?:-[0-9]+)?"\Z')
POLICY_ID = re.compile(r"[A-Za-z0-9._:-]{3,100}\Z")
_POLICY_PERMISSIONS = {
    "retain_source_metadata",
    "retain_derived_measurements",
    "publish_source_metadata",
    "publish_derived_measurements",
}


def _keys(value, expected: set[str], label: str) -> None:
    if not isinstance(value, dict) or set(value) != expected:
        raise ValueError(f"Invalid published catalog {label}")


def _timestamp(value, label: str, *, no_later_than: datetime) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"Invalid published catalog {label}")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"Invalid published catalog {label}") from error
    if parsed.utcoffset() is None:
        raise ValueError(f"Invalid published catalog {label}")
    parsed = parsed.astimezone(UTC)
    if parsed > no_later_than:
        raise ValueError(f"Future published catalog {label}")
    return parsed


def _policy(value: dict, *, now: datetime) -> dict:
    _keys(value, {
        "policy_id", "status", "area_id", "source_product", "permissions",
        "attribution_reviewed", "reviewer_role", "reviewed_at", "terms_uri",
        "terms_sha256", "review_due",
    }, "publication policy")
    if (not isinstance(value["policy_id"], str) or not POLICY_ID.fullmatch(value["policy_id"])
            or value["status"] != "approved" or value["area_id"] != AREA_ID
            or value["source_product"] != SOURCE_PRODUCT):
        raise ValueError("Published catalog policy is not approved for this source and area")
    permissions = value["permissions"]
    _keys(permissions, _POLICY_PERMISSIONS, "policy permissions")
    if any(permissions[name] is not True for name in _POLICY_PERMISSIONS):
        raise ValueError("Published catalog lacks explicit retention and publication permissions")
    if value["attribution_reviewed"] is not True:
        raise ValueError("Published catalog attribution has not been reviewed")
    reviewer_role = value["reviewer_role"]
    if not isinstance(reviewer_role, str) or not reviewer_role.strip() or len(reviewer_role) > 100:
        raise ValueError("Published catalog reviewer role is missing")
    reviewed_at = _timestamp(value["reviewed_at"], "policy review time", no_later_than=now)
    terms_uri = value["terms_uri"]
    parsed_terms = urlparse(terms_uri) if isinstance(terms_uri, str) else None
    if (not parsed_terms or parsed_terms.scheme != "https" or not parsed_terms.netloc
            or parsed_terms.username or parsed_terms.password):
        raise ValueError("Published catalog terms reference is invalid")
    if not isinstance(value["terms_sha256"], str) or not HEX_256.fullmatch(value["terms_sha256"]):
        raise ValueError("Published catalog terms digest is invalid")
    if not isinstance(value["review_due"], str):
        raise ValueError("Published catalog policy review date is missing")
    try:
        review_due = date.fromisoformat(value["review_due"])
    except ValueError as error:
        raise ValueError("Published catalog policy review date is invalid") from error
    if review_due.isoformat() != value["review_due"] or review_due < now.date():
        raise ValueError("Published catalog policy review is overdue")
    return {
        **value,
        "reviewed_at": reviewed_at.isoformat(),
        "permissions": dict(permissions),
    }


def _observation(value: dict, *, generated_at: datetime, policy: dict) -> dict:
    _keys(value, {
        "id", "version", "revision", "latest_captured", "last_checked_at",
        "acquisition", "area", "grid", "source", "measurement", "limitations",
    }, "observation")
    identifier, version = value["id"], value["version"]
    if (not isinstance(identifier, str) or len(identifier) > 200
            or not isinstance(version, str) or not HEX_256.fullmatch(version)
            or type(value["revision"]) is not int or value["revision"] < 1
            or type(value["latest_captured"]) is not bool):
        raise ValueError("Published catalog observation identity is invalid")
    checked_at = _timestamp(value["last_checked_at"], "observation check time", no_later_than=generated_at)

    acquisition = value["acquisition"]
    _keys(acquisition, {"date", "datetime"}, "acquisition")
    try:
        acquired = date.fromisoformat(acquisition["date"])
    except (TypeError, ValueError) as error:
        raise ValueError("Published catalog acquisition date is invalid") from error
    if acquired.isoformat() != acquisition["date"] or acquired > generated_at.date():
        raise ValueError("Published catalog acquisition date is invalid")
    acquired_at = _timestamp(acquisition["datetime"], "acquisition time", no_later_than=checked_at)
    if acquired_at.date() != acquired:
        raise ValueError("Published catalog acquisition date and time disagree")

    area = value["area"]
    _keys(area, {"id", "label", "bounds_wgs84", "boundary_status"}, "area")
    if (area["id"] != AREA_ID or area["label"] != AREA_LABEL
            or area["bounds_wgs84"] != list(BOUNDS)
            or area["boundary_status"] != "provisional research rectangle; not an official forest boundary"):
        raise ValueError("Published catalog area is outside the reviewed research scope")

    grid = value["grid"]
    _keys(grid, {"id", "native_resolution_metres"}, "grid")
    grid_id = grid["id"]
    if (not isinstance(grid_id, str) or not grid_id.startswith("T")
            or grid_id[1:] not in GRID_COUNTS or grid["native_resolution_metres"] != 20):
        raise ValueError("Published catalog grid is not supported")

    source = value["source"]
    _keys(source, {
        "provider", "collection", "native_record_id", "datatake_id", "asset_uri",
        "entity_tag", "source_modified", "source_bytes", "source_sha256", "attribution",
        "asset_evidence",
    }, "source")
    item_id = source["native_record_id"]
    match = ITEM_ID.fullmatch(item_id) if isinstance(item_id, str) else None
    if (source["provider"] != "Copernicus Sentinel-2" or source["collection"] != SOURCE_PRODUCT
            or not match or match.group("grid") != grid_id[1:]
            or match.group("day") != acquired.strftime("%Y%m%d")):
        raise ValueError("Published catalog native source identity does not match its date and grid")
    if identifier != observation_id(acquired, grid_id, item_id):
        raise ValueError("Published catalog observation key does not match the native record")
    datatake = source["datatake_id"]
    if (not isinstance(datatake, str)
            or not datatake.startswith(f"G{match.group('platform')}_{acquired:%Y%m%d}T")):
        raise ValueError("Published catalog datatake identity is invalid")
    expected_uri = (
        f"https://{ASSET_HOST}/sentinel-s2-l2a-cogs/{grid_id[1:3]}/{grid_id[3]}/{grid_id[4:]}/"
        f"{acquired:%Y/%m}/{item_id}/SCL.tif"
    )
    uri = source["asset_uri"]
    if uri != expected_uri:
        raise ValueError("Published catalog source asset reference is invalid")
    if (not isinstance(source["entity_tag"], str) or not ETAG.fullmatch(source["entity_tag"])
            or not isinstance(source["source_sha256"], str) or not HEX_256.fullmatch(source["source_sha256"])
            or not isinstance(source["source_modified"], str) or not source["source_modified"].strip()
            or len(source["source_modified"]) > 100
            or type(source["source_bytes"]) is not int or not 0 < source["source_bytes"] <= 8 * 1024 * 1024
            or source["attribution"] != f"Contains modified Copernicus Sentinel data [{acquired.year}]" ):
        raise ValueError("Published catalog source evidence is incomplete")
    _keys(source["asset_evidence"], {"availability", "retained_by_forestproof", "media_type", "retrieved_at"}, "asset evidence")
    evidence = source["asset_evidence"]
    if (evidence["availability"] != "retrieved-and-measured"
            or evidence["retained_by_forestproof"] is not False
            or evidence["media_type"] != "image/tiff; application=geotiff"):
        raise ValueError("Published catalog source asset evidence is invalid")
    retrieved_at = _timestamp(evidence["retrieved_at"], "asset retrieval time", no_later_than=checked_at)

    measurement = value["measurement"]
    _keys(measurement, {
        "method", "sampled_centres", "surface_classified_visible",
        "vegetation_classified_visible", "unassessed_centres", "scl_counts_0_to_11", "measured_at",
    }, "measurement")
    counts = measurement["scl_counts_0_to_11"]
    sampled = measurement["sampled_centres"]
    visible = measurement["surface_classified_visible"]
    vegetation = measurement["vegetation_classified_visible"]
    unassessed = measurement["unassessed_centres"]
    if (measurement["method"] != "forestproof.sentinel2_visibility.v1"
            or not isinstance(counts, list) or len(counts) != 12
            or any(type(count) is not int or count < 0 for count in counts)
            or any(type(count) is not int for count in (sampled, visible, vegetation, unassessed))
            or sampled != GRID_COUNTS[grid_id[1:]] or sampled != sum(counts)
            or visible != sum(counts[4:7]) or vegetation != counts[4]
            or unassessed != sampled - visible):
        raise ValueError("Published catalog measurement counts do not reconcile")
    measured_at = _timestamp(measurement["measured_at"], "measurement time", no_later_than=checked_at)
    if measured_at < retrieved_at:
        raise ValueError("Published catalog measurement predates source retrieval")

    limitations = value["limitations"]
    if (not isinstance(limitations, list) or not limitations or len(limitations) > 20
            or any(not isinstance(item, str) or not item.strip() or len(item) > 500 for item in limitations)):
        raise ValueError("Published catalog limitations are missing")

    # The version ID is the canonical digest of the immutable observation
    # payload written by Environmental Memory. Retrieval/check timestamps are
    # intentionally attached by the projection and do not create a new version.
    versioned_source = {
        **source,
        "asset_evidence": {key: item for key, item in evidence.items() if key != "retrieved_at"},
    }
    versioned_measurement = {key: item for key, item in measurement.items() if key != "measured_at"}
    versioned_payload = {
        "schema": OBSERVATION_SCHEMA,
        "observation_id": identifier,
        "identity_kind": OBSERVATION_IDENTITY_KIND,
        "area": area,
        "acquisition": {"date": acquired.isoformat(), "datetime": acquired_at.isoformat()},
        "grid": grid,
        "source": versioned_source,
        "measurement": versioned_measurement,
        "limitations": limitations,
    }
    if content_version_id(versioned_payload) != version:
        raise ValueError("Published catalog content digest does not match its exact version")

    return {
        **value,
        "acquisition": {"date": acquired.isoformat(), "datetime": acquired_at.isoformat()},
        "last_checked_at": checked_at.isoformat(),
        "source": {**source, "asset_evidence": {**evidence, "retrieved_at": retrieved_at.isoformat()}},
        "measurement": {**measurement, "measured_at": measured_at.isoformat()},
    }


def validate_public_catalog(projection: dict, *, now: datetime | None = None) -> dict:
    """Validate an explicitly approved, public-only projection; reject mixed data."""
    now = (now or datetime.now(UTC)).astimezone(UTC)
    _keys(projection, {"schema", "generated_at", "publication_policy", "observations"}, "document")
    if projection["schema"] != CATALOG_SCHEMA:
        raise ValueError("Published catalog schema is not supported")
    generated_at = _timestamp(projection["generated_at"], "generation time", no_later_than=now)
    policy = _policy(projection["publication_policy"], now=now)
    observations = projection["observations"]
    if not isinstance(observations, list) or len(observations) > MAX_CATALOG_RECORDS:
        raise ValueError("Published catalog record count is invalid")
    records = [_observation(item, generated_at=generated_at, policy=policy) for item in observations]
    version_keys = [(record["id"], record["version"]) for record in records]
    revisions = [(record["id"], record["revision"]) for record in records]
    if len(version_keys) != len(set(version_keys)):
        raise ValueError("Published catalog contains duplicate observation versions")
    if len(revisions) != len(set(revisions)):
        raise ValueError("Published catalog contains duplicate revision numbers")
    latest_counts = {}
    for record in records:
        latest_counts[record["id"]] = latest_counts.get(record["id"], 0) + int(record["latest_captured"])
    if any(count > 1 for count in latest_counts.values()):
        raise ValueError("Published catalog marks multiple latest captured versions")
    records.sort(key=lambda item: (
        item["acquisition"]["date"], item["grid"]["id"], item["id"], item["revision"],
    ), reverse=True)
    return {
        "state": "available",
        "schema": CATALOG_SCHEMA,
        "generated_at": generated_at.isoformat(),
        "publication_policy": policy,
        "observations": records,
    }


def read_public_catalog(path: Path, *, now: datetime | None = None) -> dict:
    """Read and validate one configured projection without opening private storage."""
    path = Path(path)
    try:
        if not path.is_file() or path.stat().st_size > MAX_CATALOG_BYTES:
            raise ValueError("Published catalog file is unavailable or too large")
        projection = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Published catalog file is unavailable or invalid") from error
    if not isinstance(projection, dict):
        raise ValueError("Published catalog document is invalid")
    return validate_public_catalog(projection, now=now)


def load_public_catalog(path: str | Path | None, *, now: datetime | None = None) -> dict:
    """Return a sanitized availability state; absent/invalid archives stay off."""
    if path is None or not str(path).strip():
        return {"state": "disabled", "observations": [], "generated_at": None, "publication_policy": None}
    try:
        return read_public_catalog(Path(path), now=now)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        return {"state": "unavailable", "observations": [], "generated_at": None, "publication_policy": None}


def resolve_memory_request(catalog: dict | None, requested: dict | None) -> tuple[dict | None, bool, bool]:
    """Resolve an exact observation/version pair; unpinned multi-version IDs fail closed."""
    if not isinstance(requested, dict) or "memory" not in requested:
        return None, False, False
    raw = requested.get("memory")
    if not isinstance(raw, list) or len(raw) != 1 or not isinstance(raw[0], str) or not raw[0]:
        return None, True, True
    records = catalog.get("observations", []) if catalog and catalog.get("state") == "available" else []
    matches = [record for record in records if record["id"] == raw[0]]
    requested_version = requested.get("version")
    if requested_version is None:
        # Legacy unpinned links remain valid only while the ID maps to one revision.
        if len(matches) != 1:
            return None, True, True
        return matches[0], True, False
    if (not isinstance(requested_version, list) or len(requested_version) != 1
            or not isinstance(requested_version[0], str)
            or not HEX_256.fullmatch(requested_version[0])):
        return None, True, True
    exact = [record for record in matches if record["version"] == requested_version[0]]
    if len(exact) != 1:
        return None, True, True
    return exact[0], True, False
