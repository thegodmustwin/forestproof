"""Permission-gated, append-only memory for validated Sentinel-2 visibility records.

This is a storage and projection foundation, not a provider connector. It reads a
report already produced by ``inspect_visibility`` and will retain nothing unless
an explicit, reviewed policy permits both retention and publication. It never
stores raster bytes, credentials, or the complete provider response.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import UTC, date, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from urllib.parse import urlparse

from tools.sentinel_visibility.project_visibility import BOUNDS, GRID_COUNTS, observation_id, project


POLICY_SCHEMA = "forestproof.environmental_memory.policy.v1"
CATALOG_SCHEMA = "forestproof.environmental_memory.public_catalog.v3"
OBSERVATION_SCHEMA = "forestproof.environmental_memory.observation.v1"
OBSERVATION_IDENTITY_KIND = "forestproof-source-date-grid-item"
SOURCE_PRODUCT = "copernicus-sentinel-2-l2a-scl"
AREA_ID = "geta-provisional-research-rectangle-v1"
AREA_LABEL = "Provisional Geta research area"
ASSET_HOST = "sentinel-cogs.s3.us-west-2.amazonaws.com"
MAX_SOURCE_BYTES = 8 * 1024 * 1024
ITEM_ID = re.compile(r"(?P<platform>S2[ABC])_(?P<grid>[0-9A-Z]{5})_(?P<day>[0-9]{8})_(?P<sequence>[0-9]+)_L2A\Z")
ETAG = re.compile(r'"[0-9a-f]{32}(?:-[0-9]+)?"\Z')
HEX_256 = re.compile(r"[0-9a-f]{64}\Z")
_NO = object()


def _aware(value, label: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{label} is missing")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{label} is not an ISO-8601 timestamp") from error
    if parsed.utcoffset() is None:
        raise ValueError(f"{label} must include a timezone")
    return parsed.astimezone(UTC)


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def content_version_id(payload: dict) -> str:
    """Return the stable digest for one canonical, immutable observation payload."""
    return sha256(_canonical(payload).encode("utf-8")).hexdigest()


def validate_policy(policy: dict, *, now: datetime | None = None) -> tuple[str, dict]:
    """Fail closed unless a current source-and-area permission record is explicit."""
    now = (now or datetime.now(UTC)).astimezone(UTC)
    if not isinstance(policy, dict) or policy.get("schema") != POLICY_SCHEMA:
        raise ValueError("No valid Environmental Memory policy; retention is disabled")
    if policy.get("status") != "approved":
        raise ValueError("Environmental Memory policy is not approved; no records were retained")
    if policy.get("area_id") != AREA_ID or policy.get("source_product") != SOURCE_PRODUCT:
        raise ValueError("Policy does not match this source product and research area")
    permissions = policy.get("permissions")
    if not isinstance(permissions, dict) or any(
        permissions.get(name) is not True
        for name in (
            "retain_source_metadata",
            "retain_derived_measurements",
            "publish_source_metadata",
            "publish_derived_measurements",
        )
    ):
        raise ValueError("Source metadata and derived measurements each need explicit retention and publication approval")
    terms_uri = policy.get("terms_uri")
    parsed_uri = urlparse(terms_uri) if isinstance(terms_uri, str) else None
    if not parsed_uri or parsed_uri.scheme != "https" or not parsed_uri.netloc:
        raise ValueError("Policy must cite the reviewed source terms over HTTPS")
    terms_sha256 = policy.get("terms_sha256")
    if not isinstance(terms_sha256, str) or not HEX_256.fullmatch(terms_sha256):
        raise ValueError("Policy must pin the reviewed source terms with a SHA-256 digest")
    for basis_name in ("retention_basis", "publication_basis"):
        basis = policy.get(basis_name)
        if not isinstance(basis, str) or not basis.strip() or len(basis) > 500:
            raise ValueError(f"Policy must document its {basis_name.replace('_', ' ')}")
    if policy.get("attribution_reviewed") is not True:
        raise ValueError("Source attribution must be explicitly reviewed")
    reviewer_role = policy.get("reviewer_role")
    if not isinstance(reviewer_role, str) or not reviewer_role.strip() or len(reviewer_role) > 100:
        raise ValueError("Policy must identify the reviewing role")
    reviewed_at = _aware(policy.get("reviewed_at"), "Policy review time")
    if reviewed_at > now:
        raise ValueError("Policy review time cannot be in the future")
    review_due = policy.get("review_due")
    try:
        due = date.fromisoformat(review_due)
    except (TypeError, ValueError) as error:
        raise ValueError("Policy must include an ISO review_due date") from error
    if due < now.date():
        raise ValueError("Environmental Memory policy review is overdue")
    policy_id = policy.get("policy_id")
    if not isinstance(policy_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{3,100}", policy_id):
        raise ValueError("Policy must include a stable policy_id")
    normalized = {
        "schema": POLICY_SCHEMA,
        "policy_id": policy_id,
        "status": "approved",
        "area_id": AREA_ID,
        "source_product": SOURCE_PRODUCT,
        "permissions": {
            "retain_source_metadata": True,
            "retain_derived_measurements": True,
            "publish_source_metadata": True,
            "publish_derived_measurements": True,
        },
        "terms_uri": terms_uri,
        "terms_sha256": terms_sha256,
        "retention_basis": policy["retention_basis"].strip(),
        "publication_basis": policy["publication_basis"].strip(),
        "attribution_reviewed": True,
        "reviewer_role": reviewer_role.strip(),
        "reviewed_at": reviewed_at.isoformat(),
        "review_due": due.isoformat(),
    }
    return sha256(_canonical(normalized).encode("utf-8")).hexdigest(), normalized


def _record(report: dict, day: dict, tile: dict, *, now: datetime) -> dict:
    """Map one checked report tile into a strict allowlisted memory record."""
    acquired_date = date.fromisoformat(day["date"])
    grid = tile["tile"]
    item_id = tile.get("item_id")
    match = ITEM_ID.fullmatch(item_id) if isinstance(item_id, str) else None
    if not match or match.group("grid") != grid or match.group("day") != acquired_date.strftime("%Y%m%d"):
        raise ValueError("A provider-native Sentinel-2 item identity is required for archival")
    datatake = tile.get("datatake")
    if not isinstance(datatake, str) or not datatake.startswith(
        f"G{match.group('platform')}_{acquired_date:%Y%m%d}T"
    ):
        raise ValueError("Provider datatake identity does not match the acquisition")
    tile_time = _aware(tile.get("tile_time"), "Acquisition timestamp")
    if tile_time.date() != acquired_date:
        raise ValueError("Acquisition timestamp and date do not agree")
    checked_at = _aware(report.get("checked_at"), "Report check time")
    measured_at = _aware(tile.get("measured_at"), "Measurement time")
    if checked_at > now or measured_at > checked_at or tile_time > checked_at:
        raise ValueError("Source or measurement timestamps are inconsistent")

    source_url = tile.get("source_url")
    expected_path = (
        f"/sentinel-s2-l2a-cogs/{grid[:2]}/{grid[2]}/{grid[3:]}/"
        f"{acquired_date:%Y/%m}/{item_id}/SCL.tif"
    )
    parsed_source = urlparse(source_url) if isinstance(source_url, str) else None
    if (not parsed_source or parsed_source.scheme != "https" or parsed_source.netloc != ASSET_HOST
            or parsed_source.path != expected_path or parsed_source.query or parsed_source.fragment):
        raise ValueError("Source asset reference does not match the validated public SCL route")
    etag = tile.get("etag")
    digest = tile.get("sha256")
    modified = tile.get("source_modified")
    size = tile.get("bytes")
    if (not isinstance(etag, str) or not ETAG.fullmatch(etag)
            or not isinstance(digest, str) or not HEX_256.fullmatch(digest)
            or not isinstance(modified, str) or not modified.strip() or len(modified) > 100
            or type(size) is not int or not 0 < size <= MAX_SOURCE_BYTES):
        raise ValueError("Pinned source-object identity is incomplete")

    counts = tile.get("scl_counts_0_to_11")
    sampled = tile.get("sampled_centres")
    visible = tile.get("surface_classified_visible")
    vegetation = tile.get("vegetation_classified_visible")
    if (not isinstance(counts, list) or len(counts) != 12
            or any(type(count) is not int or count < 0 for count in counts)
            or type(sampled) is not int or type(visible) is not int or type(vegetation) is not int
            or sampled != sum(counts) or visible != sum(counts[4:7]) or vegetation != counts[4]):
        raise ValueError("Native SCL quality counts do not reconcile")

    record_id = observation_id(acquired_date, f"T{grid}", item_id)
    attribution = day.get("attribution")
    if attribution != f"Contains modified Copernicus Sentinel data [{acquired_date.year}]":
        raise ValueError("Per-acquisition Copernicus attribution is missing or inconsistent")
    payload = {
        "schema": OBSERVATION_SCHEMA,
        "observation_id": record_id,
        "identity_kind": OBSERVATION_IDENTITY_KIND,
        "area": {
            "id": AREA_ID,
            "label": AREA_LABEL,
            "bounds_wgs84": list(BOUNDS),
            "boundary_status": "provisional research rectangle; not an official forest boundary",
        },
        "acquisition": {"date": acquired_date.isoformat(), "datetime": tile_time.isoformat()},
        "grid": {"id": f"T{grid}", "native_resolution_metres": 20},
        "source": {
            "provider": "Copernicus Sentinel-2",
            "collection": SOURCE_PRODUCT,
            "native_record_id": item_id,
            "datatake_id": datatake,
            "asset_uri": source_url,
            "entity_tag": etag,
            "source_modified": modified,
            "source_bytes": size,
            "source_sha256": digest,
            "attribution": attribution,
            "asset_evidence": {
                "availability": "retrieved-and-measured",
                "retained_by_forestproof": False,
                "media_type": "image/tiff; application=geotiff",
            },
        },
        "measurement": {
            "method": "forestproof.sentinel2_visibility.v1",
            "sampled_centres": sampled,
            "surface_classified_visible": visible,
            "vegetation_classified_visible": vegetation,
            "unassessed_centres": sampled - visible,
            "scl_counts_0_to_11": list(counts),
        },
        "limitations": [
            "This is a sampled optical surface-visibility measurement, not a forest-change alert.",
            "Unassessed centres have unknown ground conditions.",
            "The overlapping grids are separate samples and must not be summed.",
            "The research rectangle is provisional and is not an official forest boundary.",
        ],
    }
    return {
        "observation_id": record_id,
        "native_record_id": item_id,
        "grid_id": f"T{grid}",
        "acquired_on": acquired_date.isoformat(),
        "checked_at": checked_at.isoformat(),
        "asset_retrieved_at": measured_at.isoformat(),
        "measurement_at": measured_at.isoformat(),
        "payload": payload,
        "payload_json": _canonical(payload),
        "version_id": content_version_id(payload),
    }


def prepare_records(report: dict, *, policy: dict, now: datetime | None = None) -> tuple[str, dict, list[dict]]:
    now = (now or datetime.now(UTC)).astimezone(UTC)
    policy_digest, normalized_policy = validate_policy(policy, now=now)
    snapshot = project(report, now=now)
    raw_by_date = {scene["date"]: scene for scene in report["acquisitions"]}
    records = []
    for projected_day in snapshot["acquisitions"]:
        raw_day = raw_by_date[projected_day["date"].isoformat()]
        raw_tiles = {tile["tile"]: tile for tile in raw_day["tiles"]}
        for projected_tile in projected_day["tiles"]:
            raw_tile = raw_tiles[projected_tile["grid"][1:]]
            records.append(_record(report, raw_day, raw_tile, now=now))
    return policy_digest, normalized_policy, records


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = DELETE")
    return connection


@contextmanager
def _managed_connection(path: Path):
    """Use sqlite's transaction handling and always release the file handle."""
    connection = _connect(path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def _initialize(connection: sqlite3.Connection) -> None:
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version not in (0, 1):
        raise ValueError("Unsupported Environmental Memory database version")
    if version == 1:
        return
    connection.executescript("""
        CREATE TABLE observations (
            observation_id TEXT PRIMARY KEY,
            native_record_id TEXT NOT NULL,
            grid_id TEXT NOT NULL,
            acquired_on TEXT NOT NULL,
            first_seen_at TEXT NOT NULL,
            latest_version_id TEXT NOT NULL,
            last_checked_at TEXT NOT NULL
        );
        CREATE TABLE observation_versions (
            observation_id TEXT NOT NULL REFERENCES observations(observation_id),
            version_id TEXT NOT NULL,
            revision INTEGER NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (observation_id, version_id),
            UNIQUE (observation_id, revision)
        );
        CREATE TABLE source_checks (
            observation_id TEXT NOT NULL REFERENCES observations(observation_id),
            checked_at TEXT NOT NULL,
            version_id TEXT NOT NULL,
            asset_retrieved_at TEXT NOT NULL,
            measurement_at TEXT NOT NULL,
            PRIMARY KEY (observation_id, checked_at, version_id),
            FOREIGN KEY (observation_id, version_id)
                REFERENCES observation_versions(observation_id, version_id)
        );
        CREATE TABLE publication_grants (
            observation_id TEXT NOT NULL,
            version_id TEXT NOT NULL,
            policy_id TEXT NOT NULL,
            policy_sha256 TEXT NOT NULL,
            approved_at TEXT NOT NULL,
            PRIMARY KEY (observation_id, version_id, policy_sha256),
            FOREIGN KEY (observation_id, version_id)
                REFERENCES observation_versions(observation_id, version_id)
        );
        CREATE TRIGGER observation_versions_are_immutable_update
        BEFORE UPDATE ON observation_versions
        BEGIN SELECT RAISE(ABORT, 'observation versions are append-only'); END;
        CREATE TRIGGER observation_versions_are_immutable_delete
        BEFORE DELETE ON observation_versions
        BEGIN SELECT RAISE(ABORT, 'observation versions are append-only'); END;
        CREATE TRIGGER source_checks_are_immutable_update
        BEFORE UPDATE ON source_checks
        BEGIN SELECT RAISE(ABORT, 'source checks are append-only'); END;
        CREATE TRIGGER source_checks_are_immutable_delete
        BEFORE DELETE ON source_checks
        BEGIN SELECT RAISE(ABORT, 'source checks are append-only'); END;
        CREATE TRIGGER publication_grants_are_immutable_update
        BEFORE UPDATE ON publication_grants
        BEGIN SELECT RAISE(ABORT, 'publication grants are append-only'); END;
        CREATE TRIGGER publication_grants_are_immutable_delete
        BEFORE DELETE ON publication_grants
        BEGIN SELECT RAISE(ABORT, 'publication grants are append-only'); END;
        PRAGMA user_version = 1;
    """)


def ingest(report: dict, *, policy: dict, database: Path, now: datetime | None = None) -> dict:
    """Idempotently retain an approved report, preserving changed versions."""
    now = (now or datetime.now(UTC)).astimezone(UTC)
    policy_digest, normalized_policy, records = prepare_records(report, policy=policy, now=now)
    checked_at = _aware(report["checked_at"], "Report check time").isoformat()
    result = {"created_observations": 0, "created_versions": 0, "unchanged_versions": 0, "checks_recorded": 0}
    with _managed_connection(database) as connection:
        _initialize(connection)
        connection.execute("BEGIN IMMEDIATE")
        for record in records:
            observation = connection.execute(
                "SELECT * FROM observations WHERE observation_id = ?", (record["observation_id"],)
            ).fetchone()
            if observation and (observation["native_record_id"] != record["native_record_id"]
                                or observation["grid_id"] != record["grid_id"]
                                or observation["acquired_on"] != record["acquired_on"]):
                raise ValueError("Stable observation identity conflicts with a different provider record")
            if not observation:
                connection.execute(
                    "INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (record["observation_id"], record["native_record_id"], record["grid_id"],
                     record["acquired_on"], checked_at, record["version_id"], checked_at),
                )
                connection.execute(
                    "INSERT INTO observation_versions VALUES (?, ?, 1, ?, ?)",
                    (record["observation_id"], record["version_id"], record["payload_json"], checked_at),
                )
                result["created_observations"] += 1
                result["created_versions"] += 1
            else:
                old_version = connection.execute(
                    "SELECT version_id FROM observation_versions WHERE observation_id = ? AND version_id = ?",
                    (record["observation_id"], record["version_id"]),
                ).fetchone()
                if old_version:
                    result["unchanged_versions"] += 1
                else:
                    revision = connection.execute(
                        "SELECT COALESCE(MAX(revision), 0) + 1 FROM observation_versions WHERE observation_id = ?",
                        (record["observation_id"],),
                    ).fetchone()[0]
                    connection.execute(
                        "INSERT INTO observation_versions VALUES (?, ?, ?, ?, ?)",
                        (record["observation_id"], record["version_id"], revision,
                         record["payload_json"], checked_at),
                    )
                    result["created_versions"] += 1
                connection.execute(
                    "UPDATE observations SET latest_version_id = ?, last_checked_at = ? WHERE observation_id = ?",
                    (record["version_id"], checked_at, record["observation_id"]),
                )
            before = connection.total_changes
            connection.execute(
                "INSERT OR IGNORE INTO source_checks VALUES (?, ?, ?, ?, ?)",
                (record["observation_id"], checked_at, record["version_id"],
                 record["asset_retrieved_at"], record["measurement_at"]),
            )
            result["checks_recorded"] += int(connection.total_changes > before)
            connection.execute(
                "INSERT OR IGNORE INTO publication_grants VALUES (?, ?, ?, ?, ?)",
                (record["observation_id"], record["version_id"], normalized_policy["policy_id"],
                 policy_digest, normalized_policy["reviewed_at"]),
            )
        connection.execute("COMMIT")
    try:
        os.chmod(database, 0o600)
    except OSError:
        pass
    return result


def public_projection(*, policy: dict, database: Path, now: datetime | None = None) -> dict:
    """Project approved exact versions while preserving their captured revision history."""
    now = (now or datetime.now(UTC)).astimezone(UTC)
    policy_digest, normalized_policy = validate_policy(policy, now=now)
    if not database.is_file():
        raise ValueError("Environmental Memory archive is not configured")
    connection = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        connection.row_factory = sqlite3.Row
        if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
            raise ValueError("Environmental Memory archive has not been initialized")
        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Environmental Memory archive integrity check failed")
        rows = connection.execute("""
            SELECT o.observation_id, o.latest_version_id, v.version_id, v.revision,
                   c.checked_at AS last_checked_at, v.payload_json,
                   c.asset_retrieved_at, c.measurement_at
            FROM observations AS o
            JOIN observation_versions AS v
              ON v.observation_id = o.observation_id
            JOIN source_checks AS c
              ON c.observation_id = o.observation_id
             AND c.version_id = v.version_id
             AND c.checked_at = (
                SELECT MAX(c2.checked_at)
                FROM source_checks AS c2
                WHERE c2.observation_id = o.observation_id
                  AND c2.version_id = v.version_id
             )
            JOIN publication_grants AS g
              ON g.observation_id = o.observation_id
             AND g.version_id = v.version_id
             AND g.policy_sha256 = ?
            ORDER BY o.acquired_on DESC, o.grid_id ASC, o.observation_id ASC, v.revision DESC
        """, (policy_digest,)).fetchall()
    finally:
        connection.close()
    observations = []
    for row in rows:
        payload = json.loads(row["payload_json"])
        payload["source"]["asset_evidence"]["retrieved_at"] = row["asset_retrieved_at"]
        payload["measurement"]["measured_at"] = row["measurement_at"]
        # Explicit published fields only. Internal policy/audit tables never reach the browser.
        observations.append({
            "id": row["observation_id"],
            "version": row["version_id"],
            "revision": row["revision"],
            "latest_captured": row["version_id"] == row["latest_version_id"],
            "last_checked_at": row["last_checked_at"],
            "acquisition": payload["acquisition"],
            "area": payload["area"],
            "grid": payload["grid"],
            "source": payload["source"],
            "measurement": payload["measurement"],
            "limitations": payload["limitations"],
        })
    return {
        "schema": CATALOG_SCHEMA,
        "generated_at": now.isoformat(),
        "publication_policy": {
            "policy_id": normalized_policy["policy_id"],
            "status": "approved",
            "area_id": normalized_policy["area_id"],
            "source_product": normalized_policy["source_product"],
            "permissions": normalized_policy["permissions"],
            "attribution_reviewed": normalized_policy["attribution_reviewed"],
            "reviewer_role": normalized_policy["reviewer_role"],
            "reviewed_at": normalized_policy["reviewed_at"],
            "terms_uri": normalized_policy["terms_uri"],
            "terms_sha256": normalized_policy["terms_sha256"],
            "review_due": normalized_policy["review_due"],
        },
        "observations": observations,
    }


def write_public_projection(projection: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output.parent,
                                         prefix=f".{output.name}.", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(projection, stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, output)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Input file is unavailable or invalid JSON") from error
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("ingest", help="Append a policy-approved report to the private catalogue")
    add.add_argument("--report", required=True, type=Path)
    add.add_argument("--policy", required=True, type=Path)
    add.add_argument("--database", required=True, type=Path)
    export = commands.add_parser("export", help="Write the currently approved public projection")
    export.add_argument("--policy", required=True, type=Path)
    export.add_argument("--database", required=True, type=Path)
    export.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        policy = _read_json(args.policy)
        if args.command == "ingest":
            result = ingest(_read_json(args.report), policy=policy, database=args.database)
            print("Environmental Memory update complete: " + ", ".join(
                f"{key.replace('_', ' ')}={value}" for key, value in result.items()
            ))
            return 0
        projection = public_projection(policy=policy, database=args.database)
        write_public_projection(projection, args.output)
        print(f"Public projection written with {len(projection['observations'])} approved observation(s).")
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(1, f"Environmental Memory unavailable: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
