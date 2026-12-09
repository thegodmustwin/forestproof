"""Project a fixed Sentinel-2 research report onto fields safe for a read-only page."""

from datetime import date, datetime, timedelta
import re


BOUNDS = [36.60, -0.49, 36.63, -0.46]
GRID_COUNTS = {"36MZE": 27_722, "37MBV": 27_724}
SOURCE_ITEM = re.compile(r"(?P<platform>S2[ABC])_(?P<grid>[0-9A-Z]{5})_(?P<day>[0-9]{8})_(?P<sequence>[0-9]+)_L2A\Z")
SOURCE_COLLECTION = "sentinel-2-l2a"


def observation_id(day: date, grid: str, source_record_id: str | None = None) -> str:
    """Return a stable key for one Sentinel-2 product/date/native-grid view.

    This is not a provider-native ID. A report may be refreshed or aged out while
    the key remains stable. When available, the provider item ID contributes its
    platform and product sequence so two same-day items cannot collide. A
    date/grid-only key is retained for safe, non-archival fixtures without a
    validated provider identity.
    """
    if grid not in {f"T{name}" for name in GRID_COUNTS}:
        raise ValueError("Unsupported Sentinel-2 research grid")
    if not isinstance(day, date):
        raise ValueError("Expected an acquisition date")
    prefix = f"fp-s2-scl-geta-{day:%Y%m%d}-{grid.lower()}"
    if source_record_id is None:
        return prefix
    match = SOURCE_ITEM.fullmatch(source_record_id) if isinstance(source_record_id, str) else None
    if (not match or match.group("grid") != grid[1:]
            or match.group("day") != day.strftime("%Y%m%d")):
        raise ValueError("Provider item identity does not match the observation date and grid")
    return f"{prefix}-{match.group('platform').lower()}-{match.group('sequence')}"


def _public_source_identity(tile: dict, *, day: date, grid: str) -> dict | None:
    """Keep only validated, non-secret catalog identity in the public projection."""
    item_id = tile.get("item_id")
    match = SOURCE_ITEM.fullmatch(item_id) if isinstance(item_id, str) else None
    if not match or match.group("grid") != grid[1:] or match.group("day") != day.strftime("%Y%m%d"):
        return None
    catalog_url = f"https://earth-search.aws.element84.com/v1/collections/{SOURCE_COLLECTION}/items/{item_id}"
    return {"provider_record_id": item_id, "catalog_url": catalog_url}


def project(report: dict, *, now: datetime) -> dict:
    if (not isinstance(report, dict)
            or report.get("schema") != "forestproof.sentinel2_visibility.v1"
            or report.get("area") != "Provisional Geta research rectangle"
            or report.get("bounds_wgs84") != BOUNDS
            or report.get("native_resolution_metres") != 20):
        raise ValueError("Expected a Sentinel-2 report for the fixed research rectangle")
    checked_at = report.get("checked_at")
    if not isinstance(checked_at, str):
        raise ValueError("Expected a report check timestamp")
    checked = datetime.fromisoformat(checked_at)
    if checked.utcoffset() != timedelta(0) or checked > now:
        raise ValueError("Expected a check timestamp in UTC at or before now")

    scenes = report.get("acquisitions")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 3:
        raise ValueError("Expected one to three acquisitions")
    acquisitions = {}
    for scene in scenes:
        if not isinstance(scene, dict) or not isinstance(scene.get("date"), str):
            raise ValueError("Expected a dated acquisition")
        day = date.fromisoformat(scene["date"])
        if day.isoformat() != scene["date"] or day > checked.date() or day in acquisitions:
            raise ValueError("Invalid or duplicate acquisition date")

        tiles = scene.get("tiles")
        if not isinstance(tiles, list) or len(tiles) != len(GRID_COUNTS):
            raise ValueError("Expected the two native grids")
        by_grid = {}
        for tile in tiles:
            if not isinstance(tile, dict) or not isinstance(tile.get("tile"), str):
                raise ValueError("Expected a native grid identifier")
            grid = tile["tile"]
            if grid not in GRID_COUNTS or grid in by_grid:
                raise ValueError("Invalid or duplicate native grid identifier")
            sampled = tile.get("sampled_centres")
            visible = tile.get("surface_classified_visible")
            vegetation = tile.get("vegetation_classified_visible")
            counts = tile.get("scl_counts_0_to_11")
            if (not isinstance(counts, list) or len(counts) != 12
                    or any(type(count) is not int or count < 0 for count in counts)
                    or any(type(count) is not int for count in (sampled, visible, vegetation))
                    or sampled != GRID_COUNTS[grid] or sampled != sum(counts)
                    or visible != sum(counts[4:7]) or vegetation != counts[4]):
                raise ValueError("Native grid counts did not reconcile")
            source_identity = _public_source_identity(tile, day=day, grid=f"T{grid}")
            public_tile = {
                "grid": f"T{grid}", "sampled": sampled, "visible": visible,
                "vegetation": vegetation,
                "observation_id": observation_id(day, f"T{grid}", tile.get("item_id") if source_identity else None),
                "identity_basis": (
                    "forestproof-source-date-grid-item" if source_identity
                    else "forestproof-derived-date-grid"
                ),
            }
            by_grid[grid] = public_tile
        acquisitions[day] = {"date": day, "tiles": [by_grid[grid] for grid in GRID_COUNTS]}

    return {"checked": checked, "acquisitions": [acquisitions[day] for day in sorted(acquisitions, reverse=True)]}
