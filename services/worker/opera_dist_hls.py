"""Offline NASA OPERA DIST-ALERT-HLS V1 adapter candidate.

This module has no network client or production registration. It reads four
caller-supplied source layers, extracts one fully-contained 30 m cell at a time,
and can bind an approved policy snapshot to an immutable source receipt. Source
states are preserved as algorithm states; they are not field verification,
legal findings, or measured forest loss.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
from typing import Any, Iterator, Mapping
import zipfile

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from rasterio.windows import Window, from_bounds
from rasterio.windows import transform as window_transform
from shapely.geometry import Polygon, shape

from services.worker.area_geometry import AreaGeometryError, canonical_area_geometry, geometry_is_within_area
from services.worker.source_policy import PolicySnapshot
from services.worker.source_receipts import SourceReceipt
from services.worker.trusted_validators import ValidatorRegistration


SOURCE_ID = "NASA_OPERA_LP_DAAC"
PRODUCT_ID = "OPERA_DIST_ALERT_HLS_V1"
VALIDATOR_ID = "nasa-opera-dist-hls-v1"
VALIDATOR_VERSION = "1.0.0"
RECEIPT_SCHEMA_VERSION = 1
PIXEL_SIZE_METERS = 30.0
PRODUCT_GRID_SIZE = 3660
MAX_WINDOW_PIXELS = 4_000_000
MAX_BUNDLE_BYTES = 32 * 1024 * 1024
EPOCH = date(2020, 12, 31)

LAYERS: dict[str, tuple[str, str, int | None]] = {
    "status": ("VEG-DIST-STATUS", "uint8", 255),
    "first_date": ("VEG-DIST-DATE", "int16", -1),
    "last_date": ("VEG-LAST-DATE", "int16", -1),
    # V1 defines DATA-MASK values 0/1/2 but does not define a nodata value.
    "mask": ("DATA-MASK", "uint8", None),
}
ACTIVE_STATUS_MEANINGS = {
    1: "first <50%",
    2: "provisional <50%",
    3: "confirmed <50%",
    4: "first >=50%",
    5: "provisional >=50%",
    6: "confirmed >=50%",
}
QUALITY_CHECKS = (
    "OPERA_GRANULE_IDENTITY_MATCHED",
    "OPERA_CMR_GRID_METADATA_MATCHED",
    "OPERA_ASSET_DIGESTS_VERIFIED",
    "OPERA_GRID_AND_LAYER_TYPES_MATCHED",
    "OPERA_STATUS_DATE_SEMANTICS_VALID",
    "OPERA_CURRENT_LAND_PIXEL_ASSESSED",
)
_GRANULE = re.compile(
    r"OPERA_L3_DIST-ALERT-HLS_(T\d{2}[A-Z]{3})_(\d{8}T\d{6})Z_"
    r"(\d{8}T\d{6})Z_(L8|L9|S2A|S2B|S2C)_30_v1\Z"
)
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


class DistHlsError(ValueError):
    """A supplied granule, candidate, or receipt is invalid for this adapter."""


@dataclass(frozen=True)
class GranuleIdentity:
    granule_id: str
    tile_id: str
    sensing_at: datetime
    processing_at: datetime
    sensor: str

    @property
    def source_version(self) -> str:
        return "v1-" + self.processing_at.strftime("%Y%m%dT%H%M%SZ")

    @property
    def acquisition_day(self) -> int:
        return (self.sensing_at.date() - EPOCH).days


@dataclass(frozen=True)
class DistCellCandidate:
    """One source-native state mapped to its exact derived raster-cell polygon."""

    area_id: str
    area_sha256: str
    identity: GranuleIdentity
    grid_metadata: "GranuleGridMetadata"
    grid_metadata_payload: bytes
    source_record_id: str
    status_code: int
    first_detection_date: date
    last_assessed_date: date
    normalized_observation: Mapping[str, Any]


@dataclass(frozen=True)
class GranuleGridMetadata:
    """CMR grid identity cross-checked against the source raster header."""

    tile_id: str
    epsg: int
    upper_left_x: float
    upper_left_y: float
    crs_provenance: str


def _utc_compact(value: str) -> datetime:
    return datetime.strptime(value, "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)


def parse_granule_paths(paths: Mapping[str, str | Path]) -> GranuleIdentity:
    """Require the exact four V1 layers from one published DIST granule."""
    if not isinstance(paths, Mapping) or set(paths) != set(LAYERS):
        raise DistHlsError("Exactly the four required DIST-ALERT-HLS V1 layers are required.")
    prefixes: set[str] = set()
    for layer, (suffix, _, _) in LAYERS.items():
        path = Path(paths[layer])
        if path.is_symlink() or not path.is_file():
            raise DistHlsError("A required source layer is unavailable or unsafe.")
        if path.name.endswith("_" + suffix + ".tif"):
            prefixes.add(path.name[: -(len(suffix) + 5)])
        else:
            raise DistHlsError("A source layer filename does not match its required V1 role.")
    if len(prefixes) != 1:
        raise DistHlsError("Source layers do not belong to the same granule.")
    granule = prefixes.pop()
    match = _GRANULE.fullmatch(granule)
    if match is None:
        raise DistHlsError("The source granule identifier is not a supported DIST-ALERT-HLS V1 record.")
    tile, sensing_raw, processing_raw, sensor = match.groups()
    try:
        sensing_at = _utc_compact(sensing_raw)
        processing_at = _utc_compact(processing_raw)
    except ValueError:
        raise DistHlsError("The granule timestamps are invalid.") from None
    if processing_at < sensing_at:
        raise DistHlsError("The product processing timestamp precedes its source acquisition.")
    return GranuleIdentity(granule, tile, sensing_at, processing_at, sensor)


def _canonical_cell_geometry(value: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    if not isinstance(value, Mapping) or set(value) != {"type", "coordinates"} or value.get("type") != "Polygon":
        raise DistHlsError("A single-cell WGS84 polygon is required.")
    try:
        polygon = shape(value)
    except Exception:
        raise DistHlsError("The observation geometry is invalid.") from None
    if polygon.is_empty or not polygon.is_valid or polygon.geom_type != "Polygon" or polygon.area <= 0:
        raise DistHlsError("The observation geometry is invalid.")
    if any(len(point) != 2 for point in polygon.exterior.coords):
        raise DistHlsError("A two-dimensional WGS84 cell polygon is required.")
    coords = [[round(float(x), 8), round(float(y), 8)] for x, y in polygon.exterior.coords]
    geometry = {"type": "Polygon", "coordinates": [coords]}
    encoded = json.dumps(geometry, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return geometry, hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _source_record_id(identity: GranuleIdentity, geometry: Mapping[str, Any]) -> str:
    _, cell_digest = _canonical_cell_geometry(geometry)
    return f"OPERA-CELL-{identity.tile_id}-{identity.sensing_at:%Y%m%dT%H%M%SZ}-{cell_digest[:20]}"


def _cmr_records(document: Mapping[str, Any]) -> list[tuple[str | None, list[Any]]]:
    """Extract granule identifiers and AdditionalAttributes from CMR JSON forms."""
    records: list[tuple[str | None, list[Any]]] = []
    feed = document.get("feed")
    if isinstance(feed, Mapping):
        entries = feed.get("entry", [])
        if isinstance(entries, list):
            for entry in entries:
                if not isinstance(entry, Mapping):
                    continue
                granule_id = entry.get("producer_granule_id") or entry.get("granule_ur") or entry.get("GranuleUR")
                attributes = entry.get("additional_attributes") or entry.get("AdditionalAttributes") or []
                records.append((granule_id if isinstance(granule_id, str) else None, attributes if isinstance(attributes, list) else []))
    items = document.get("items")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, Mapping):
                continue
            umm = item.get("umm", item)
            if not isinstance(umm, Mapping):
                continue
            granule_id = umm.get("GranuleUR") or umm.get("producer_granule_id") or umm.get("granule_ur")
            attributes = umm.get("AdditionalAttributes") or umm.get("additional_attributes") or []
            records.append((granule_id if isinstance(granule_id, str) else None, attributes if isinstance(attributes, list) else []))
    if "AdditionalAttributes" in document or "additional_attributes" in document:
        granule_id = document.get("GranuleUR") or document.get("producer_granule_id") or document.get("granule_ur")
        attributes = document.get("AdditionalAttributes") or document.get("additional_attributes") or []
        records.append((granule_id if isinstance(granule_id, str) else None, attributes if isinstance(attributes, list) else []))
    return records


def _parse_grid_metadata(
    cmr_metadata: bytes | Mapping[str, Any], identity: GranuleIdentity, *, raster_epsg: int | None = None,
) -> tuple[GranuleGridMetadata, bytes]:
    """Bind CMR identity/origin to a raster CRS, with a narrow null-CRS fallback.

    OPERA CMR's MGRS_TILE_ID omits the filename's leading ``T``. Some public
    records publish ``HORIZONTAL_CS_CODE`` as the literal ``Null``; in that
    case the CRS must come from the source GeoTIFF header. When CMR supplies an
    EPSG code, it must agree with that same header.
    """
    if isinstance(cmr_metadata, bytes):
        raw = cmr_metadata
        if not 1 <= len(raw) <= 1_048_576:
            raise DistHlsError("The CMR metadata document is missing or exceeds its size limit.")
        try:
            document = json.loads(raw, object_pairs_hook=_reject_duplicate_fields)
        except (ValueError, TypeError):
            raise DistHlsError("The CMR metadata document is not valid JSON.") from None
    elif isinstance(cmr_metadata, Mapping):
        try:
            raw = json.dumps(cmr_metadata, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
            document = json.loads(raw, object_pairs_hook=_reject_duplicate_fields)
        except (ValueError, TypeError, OverflowError):
            raise DistHlsError("The CMR metadata document is not valid JSON.") from None
        if not 1 <= len(raw) <= 1_048_576:
            raise DistHlsError("The CMR metadata document is missing or exceeds its size limit.")
    else:
        raise DistHlsError("The source-published CMR metadata document is required.")
    records = [attributes for granule_id, attributes in _cmr_records(document) if granule_id == identity.granule_id]
    if len(records) != 1:
        raise DistHlsError("CMR metadata must identify exactly this source granule.")
    required_attributes = {"MGRS_TILE_ID", "HORIZONTAL_CS_CODE", "ULX", "ULY"}
    attributes: dict[str, Any] = {}
    for item in records[0]:
        if not isinstance(item, Mapping):
            continue
        name = item.get("Name", item.get("name"))
        if name not in required_attributes:
            continue
        if name in attributes:
            raise DistHlsError("CMR metadata contains duplicate grid identity fields.")
        values = item.get("Values", item.get("values"))
        if not isinstance(values, list) or len(values) != 1:
            raise DistHlsError("CMR metadata grid identity fields must each have one value.")
        value = values[0]
        if isinstance(value, Mapping):
            value = value.get("Value", value.get("value"))
        attributes[name] = value
    if set(attributes) != required_attributes:
        raise DistHlsError("CMR metadata is missing required grid identity fields.")
    tile = attributes.get("MGRS_TILE_ID")
    code = attributes.get("HORIZONTAL_CS_CODE")
    ulx = attributes.get("ULX")
    uly = attributes.get("ULY")
    cmr_tile = identity.tile_id[1:] if identity.tile_id.startswith("T") else identity.tile_id
    if tile not in {identity.tile_id, cmr_tile}:
        raise DistHlsError("CMR metadata MGRS tile does not match the granule identifier.")
    cmr_epsg: int | None = None
    if isinstance(code, str) and re.fullmatch(r"EPSG:\d{5}", code):
        cmr_epsg = int(code.split(":", 1)[1])
    elif code != "Null":
        raise DistHlsError("CMR metadata coordinate-system code is neither EPSG nor the supported Null value.")
    if raster_epsg is not None and type(raster_epsg) is not int:
        raise DistHlsError("The source GeoTIFF does not provide a supported EPSG coordinate-system code.")
    if cmr_epsg is None and raster_epsg is None:
        raise DistHlsError("CMR metadata CRS is Null and the source GeoTIFF does not provide an EPSG code.")
    epsg = cmr_epsg if cmr_epsg is not None else raster_epsg
    assert epsg is not None
    zone = int(identity.tile_id[1:3])
    if not 32601 <= epsg <= 32660 and not 32701 <= epsg <= 32760:
        raise DistHlsError("The source coordinate system is not a supported UTM CRS.")
    if epsg % 100 != zone:
        raise DistHlsError("Source UTM zone does not match the granule tile.")
    if raster_epsg is not None and raster_epsg != epsg:
        raise DistHlsError("CMR coordinate system does not match the source GeoTIFF CRS.")
    try:
        upper_left_x, upper_left_y = float(ulx), float(uly)
    except (TypeError, ValueError, OverflowError):
        raise DistHlsError("CMR metadata does not contain valid raster origin coordinates.") from None
    if not math.isfinite(upper_left_x) or not math.isfinite(upper_left_y):
        raise DistHlsError("CMR metadata raster origin coordinates are not finite.")
    crs_provenance = "CMR_AND_GEOTIFF_MATCH" if cmr_epsg is not None else "GEOTIFF_CMR_NULL"
    return GranuleGridMetadata(identity.tile_id, epsg, upper_left_x, upper_left_y, crs_provenance), raw


def _open_and_check(
    paths: Mapping[str, str | Path], *, cmr_metadata: bytes | Mapping[str, Any], expected_size: int
) -> tuple[GranuleIdentity, GranuleGridMetadata, bytes, ExitStack, dict[str, Any]]:
    identity = parse_granule_paths(paths)
    stack = ExitStack()
    try:
        datasets = {name: stack.enter_context(rasterio.open(paths[name])) for name in LAYERS}
        base = datasets["status"]
        raster_epsg = base.crs.to_epsg() if base.crs is not None else None
        grid_metadata, metadata_payload = _parse_grid_metadata(
            cmr_metadata, identity, raster_epsg=raster_epsg,
        )
        if (base.crs is None or base.crs.to_epsg() != grid_metadata.epsg
                or base.width != expected_size or base.height != expected_size
                or base.transform.b != 0 or base.transform.d != 0
                or not math.isclose(base.transform.a, PIXEL_SIZE_METERS, abs_tol=1e-9)
                or not math.isclose(base.transform.e, -PIXEL_SIZE_METERS, abs_tol=1e-9)
                or not math.isclose(base.transform.c, grid_metadata.upper_left_x, abs_tol=1e-6)
                or not math.isclose(base.transform.f, grid_metadata.upper_left_y, abs_tol=1e-6)):
            raise DistHlsError("The source raster is not the expected north-up 30 m MGRS grid.")
        for name, dataset in datasets.items():
            _, dtype, nodata = LAYERS[name]
            if (dataset.count != 1 or dataset.dtypes != (dtype,) or dataset.nodata != nodata
                    or dataset.crs != base.crs or dataset.transform != base.transform
                    or dataset.width != base.width or dataset.height != base.height):
                raise DistHlsError("The source layers have mismatched grids, types, or fill values.")
        return identity, grid_metadata, metadata_payload, stack, datasets
    except Exception:
        stack.close()
        raise


def _cell_polygon(dataset: Any, row: int, col: int) -> Polygon:
    transform = dataset.window_transform(Window(col, row, 1, 1))
    corners = [transform @ point for point in ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))]
    return Polygon(corners)


def _to_wgs84_polygon(projected_cell: Polygon, crs: Any) -> dict[str, Any]:
    transformed = transform_geom(crs, "EPSG:4326", projected_cell.__geo_interface__)
    canonical, _ = _canonical_cell_geometry(transformed)
    return canonical


def _iter_eligible_cells(
    paths: Mapping[str, str | Path],
    area_geometry: Mapping[str, Any],
    *,
    area_id: str,
    cmr_metadata: bytes | Mapping[str, Any] | None = None,
    expected_size: int,
    max_candidates: int = 100,
    diagnostics: dict[str, Any] | None = None,
) -> Iterator[DistCellCandidate]:
    """Yield bounded source-state candidates whose complete 30 m cell is in-area.

    Only codes 1–6 are new/ongoing alerts; finished codes 7–8 are not emitted as
    fresh alerts. DATA-MASK must be land and VEG-LAST-DATE must equal this scene.
    This is source-qualification logic, not field confirmation.
    """
    if not isinstance(area_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", area_id):
        raise DistHlsError("A stable approved area identifier is required.")
    if type(max_candidates) is not int or not 1 <= max_candidates <= 1000:
        raise DistHlsError("The candidate output limit must be from 1 through 1000.")
    try:
        _, area_sha256 = canonical_area_geometry(area_geometry)
    except AreaGeometryError:
        raise DistHlsError("The approved WGS84 area geometry is invalid.") from None
    if cmr_metadata is None:
        raise DistHlsError("The source-published CMR metadata document is required.")
    identity, grid_metadata, metadata_payload, stack, datasets = _open_and_check(
        paths, cmr_metadata=cmr_metadata, expected_size=expected_size,
    )
    try:
        base = datasets["status"]
        if diagnostics is not None:
            diagnostics.clear()
            diagnostics.update({
                "granule_id": identity.granule_id,
                "tile_id": identity.tile_id,
                "sensor": identity.sensor,
                "sensing_at": identity.sensing_at.isoformat().replace("+00:00", "Z"),
                "processing_at": identity.processing_at.isoformat().replace("+00:00", "Z"),
                "source_crs_epsg": grid_metadata.epsg,
                "source_crs_provenance": grid_metadata.crs_provenance,
                "grid_upper_left_x_m": grid_metadata.upper_left_x,
                "grid_upper_left_y_m": grid_metadata.upper_left_y,
                "cmr_metadata_bytes": len(metadata_payload),
                "source_layer_bytes": {name: Path(paths[name]).stat().st_size for name in LAYERS},
                "bounding_window_pixels": 0,
                "sampled_cell_centres": 0,
                "complete_layer_cells": 0,
                "current_land_assessed_cells": 0,
                "eligible_alert_cells_before_full_cell_check": 0,
                "eligible_full_cells": 0,
                "native_status_counts_in_sample": {},
                "data_mask_counts_in_sample": {},
                "eligible_status_counts": {},
                "eligible_first_detection_date_range": None,
                "eligible_last_assessed_date_range": None,
                "candidate_limit_hit": False,
                "scan_complete": True,
                "area_intersects_granule": False,
            })
        area_in_source_crs = transform_geom("EPSG:4326", base.crs, area_geometry)
        area_projected = shape(area_in_source_crs)
        raw = from_bounds(*area_projected.bounds, base.transform)
        col0 = max(0, math.floor(raw.col_off))
        row0 = max(0, math.floor(raw.row_off))
        col1 = min(base.width, math.ceil(raw.col_off + raw.width))
        row1 = min(base.height, math.ceil(raw.row_off + raw.height))
        if col1 <= col0 or row1 <= row0:
            return
        window = Window(col0, row0, col1 - col0, row1 - row0)
        if diagnostics is not None:
            diagnostics["area_intersects_granule"] = True
            diagnostics["bounding_window_pixels"] = int(window.width) * int(window.height)
        if int(window.width) * int(window.height) > MAX_WINDOW_PIXELS:
            raise DistHlsError("The approved-area source window exceeds the pixel processing limit.")
        inside_centres = geometry_mask(
            [area_in_source_crs], out_shape=(int(window.height), int(window.width)),
            transform=window_transform(window, base.transform), invert=True,
        )
        arrays = {name: dataset.read(1, window=window, masked=True) for name, dataset in datasets.items()}
        values = {name: array.data for name, array in arrays.items()}
        absent = {
            name: np.ma.getmaskarray(array)
            | ((values[name] == nodata) if nodata is not None else False)
            for name, array in arrays.items()
            for nodata in (LAYERS[name][2],)
        }
        status = values["status"]
        first_date = values["first_date"]
        last_date = values["last_date"]
        data_mask = values["mask"]
        max_day = identity.acquisition_day
        sampled_count = int(np.count_nonzero(inside_centres))
        complete_layers = inside_centres & ~absent["status"] & ~absent["first_date"] & ~absent["last_date"] & ~absent["mask"]
        if diagnostics is not None:
            diagnostics["sampled_cell_centres"] = sampled_count
            diagnostics["complete_layer_cells"] = int(np.count_nonzero(complete_layers))
            assessed = complete_layers & (data_mask == 1) & (last_date == max_day)
            diagnostics["current_land_assessed_cells"] = int(np.count_nonzero(assessed))
            status_codes, status_counts = np.unique(status[complete_layers], return_counts=True)
            diagnostics["native_status_counts_in_sample"] = {
                str(int(code)): int(count) for code, count in zip(status_codes, status_counts)
            }
            mask_codes, mask_counts = np.unique(data_mask[complete_layers], return_counts=True)
            diagnostics["data_mask_counts_in_sample"] = {
                str(int(code)): int(count) for code, count in zip(mask_codes, mask_counts)
            }
        valid = (
            inside_centres
            & ~absent["status"] & ~absent["first_date"] & ~absent["last_date"] & ~absent["mask"]
            & np.isin(status, tuple(ACTIVE_STATUS_MEANINGS))
            & (data_mask == 1)
            & (last_date == max_day)
            & (first_date >= 0) & (first_date <= max_day)
            & (first_date >= max_day - 366)
        )
        if diagnostics is not None:
            diagnostics["eligible_alert_cells_before_full_cell_check"] = int(np.count_nonzero(valid))
        area = shape(area_in_source_crs)
        emitted = 0
        first_dates: list[str] = []
        last_dates: list[str] = []
        status_counts: dict[str, int] = {}
        for local_row, local_col in np.argwhere(valid):
            row, col = row0 + int(local_row), col0 + int(local_col)
            projected_cell = _cell_polygon(base, row, col)
            if not area.covers(projected_cell):
                continue
            geometry = _to_wgs84_polygon(projected_cell, base.crs)
            if not geometry_is_within_area(area_geometry, geometry):
                continue
            code = int(status[local_row, local_col])
            first_day = int(first_date[local_row, local_col])
            last_day = int(last_date[local_row, local_col])
            first_on = EPOCH + timedelta(days=first_day)
            last_on = EPOCH + timedelta(days=last_day)
            record_id = _source_record_id(identity, geometry)
            normalized = {
                "schema_version": 1,
                "observation_type": "VEGETATION_DISTURBANCE_STATE",
                "classification": f"OPERA_VEG_DIST_STATUS_{code}",
                "confidence_value": None,
                "confidence_meaning": None,
                "spatial_resolution_meters": PIXEL_SIZE_METERS,
                "published_at": None,
                "forest_classification": None,
                "quality_flags": list(QUALITY_CHECKS),
                "provider_attributes": {
                    "opera_dist_status_code": code,
                    "opera_dist_status_meaning": ACTIVE_STATUS_MEANINGS[code],
                    "opera_dist_first_detection_date": first_on.isoformat(),
                    "opera_dist_last_assessed_date": last_on.isoformat(),
                    "opera_dist_data_mask_code": int(data_mask[local_row, local_col]),
                    "opera_dist_acquisition_date": identity.sensing_at.date().isoformat(),
                    "opera_dist_processing_datetime": identity.processing_at.isoformat().replace("+00:00", "Z"),
                    "opera_dist_tile": identity.tile_id,
                    "opera_dist_grid_epsg": grid_metadata.epsg,
                    "opera_dist_sensor": identity.sensor,
                },
                "geometry": geometry,
                "record_key_kind": "DERIVED_CELL",
            }
            status_counts[str(code)] = status_counts.get(str(code), 0) + 1
            first_dates.append(first_on.isoformat())
            last_dates.append(last_on.isoformat())
            if diagnostics is not None:
                diagnostics["eligible_full_cells"] = emitted + 1
                diagnostics["eligible_status_counts"] = dict(sorted(status_counts.items()))
                diagnostics["eligible_first_detection_date_range"] = [min(first_dates), max(first_dates)]
                diagnostics["eligible_last_assessed_date_range"] = [min(last_dates), max(last_dates)]
            yield DistCellCandidate(
                area_id=area_id, area_sha256=area_sha256, identity=identity,
                grid_metadata=grid_metadata, grid_metadata_payload=metadata_payload,
                source_record_id=record_id, status_code=code,
                first_detection_date=first_on, last_assessed_date=last_on,
                normalized_observation=normalized,
            )
            emitted += 1
            if emitted >= max_candidates:
                if diagnostics is not None:
                    diagnostics["candidate_limit_hit"] = True
                    diagnostics["scan_complete"] = False
                return
    except (OSError, rasterio.errors.RasterioError, ValueError, TypeError, OverflowError) as error:
        if isinstance(error, DistHlsError):
            raise
        raise DistHlsError("The source layers could not be safely read for this area.") from None
    finally:
        stack.close()


def iter_eligible_cells(
    paths: Mapping[str, str | Path],
    area_geometry: Mapping[str, Any],
    *,
    area_id: str,
    cmr_metadata: bytes | Mapping[str, Any] | None = None,
    max_candidates: int = 100,
    diagnostics: dict[str, Any] | None = None,
) -> Iterator[DistCellCandidate]:
    """Yield bounded candidates on the fixed 3660 × 3660 product grid."""
    yield from _iter_eligible_cells(
        paths, area_geometry, area_id=area_id, cmr_metadata=cmr_metadata, max_candidates=max_candidates,
        diagnostics=diagnostics,
        expected_size=PRODUCT_GRID_SIZE,
    )


def _asset_payload(
    paths: Mapping[str, str | Path], identity: GranuleIdentity,
    grid_metadata: GranuleGridMetadata, cmr_metadata_payload: bytes,
) -> bytes:
    if not 1 <= len(cmr_metadata_payload) <= 1_048_576:
        raise DistHlsError("The CMR metadata document is missing or exceeds its size limit.")
    assets: dict[str, bytes] = {}
    layers: dict[str, dict[str, str]] = {}
    total = 0
    for layer, (suffix, _, _) in LAYERS.items():
        path = Path(paths[layer])
        expected_name = f"{identity.granule_id}_{suffix}.tif"
        if path.name != expected_name:
            raise DistHlsError("The source layer name does not match the parsed granule.")
        size = path.stat().st_size
        if size < 1 or size > MAX_BUNDLE_BYTES:
            raise DistHlsError("A source layer exceeds the receipt size bound.")
        data = path.read_bytes()
        total += len(data)
        if total > MAX_BUNDLE_BYTES - 4096:
            raise DistHlsError("The original source granule exceeds the receipt size bound.")
        assets[layer] = data
        layers[layer] = {"filename": expected_name, "sha256": hashlib.sha256(data).hexdigest()}
    manifest = {
        "schema_version": RECEIPT_SCHEMA_VERSION,
        "source_id": SOURCE_ID,
        "product_id": PRODUCT_ID,
        "granule_id": identity.granule_id,
        "tile_id": identity.tile_id,
        "sensor": identity.sensor,
        "sensing_at": identity.sensing_at.isoformat().replace("+00:00", "Z"),
        "processing_at": identity.processing_at.isoformat().replace("+00:00", "Z"),
        "source_version": identity.source_version,
        "epsg": grid_metadata.epsg,
        "grid_upper_left_x": grid_metadata.upper_left_x,
        "grid_upper_left_y": grid_metadata.upper_left_y,
        "cmr_metadata_sha256": hashlib.sha256(cmr_metadata_payload).hexdigest(),
        "width": PRODUCT_GRID_SIZE,
        "height": PRODUCT_GRID_SIZE,
        "pixel_size_meters": PIXEL_SIZE_METERS,
        "layers": layers,
    }
    manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as archive:
        entries = [
            ("manifest.json", manifest_bytes),
            ("source-metadata.json", cmr_metadata_payload),
            *[(layers[key]["filename"], assets[key]) for key in LAYERS],
        ]
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o600 << 16
            archive.writestr(info, data)
    payload = buffer.getvalue()
    if len(payload) > MAX_BUNDLE_BYTES:
        raise DistHlsError("The immutable source receipt exceeds the supported byte limit.")
    return payload


def create_source_receipt(
    paths: Mapping[str, str | Path],
    candidate: DistCellCandidate,
    policy_snapshot: PolicySnapshot,
    *,
    retrieved_at: datetime,
) -> SourceReceipt:
    """Create one PASS receipt only against a complete, approved retention policy.

    The caller must obtain ``policy_snapshot`` from SourcePolicyRegistry.authorize
    for the exact source/product/area and current time. There is no such approved
    NASA policy in the project today, so this function is currently fixture-only.
    """
    if not isinstance(policy_snapshot, PolicySnapshot):
        raise DistHlsError("An authorized immutable source-policy snapshot is required.")
    policy = policy_snapshot.policy
    if (
        policy.status != "APPROVED"
        or (policy.source_id, policy.product_id, policy.area_id, policy.area_sha256)
        != (SOURCE_ID, PRODUCT_ID, candidate.area_id, candidate.area_sha256)
        or policy.retain_source_bytes != "ALLOW"
        or policy.retain_normalized_records != "ALLOW"
        or policy.retain_receipt_metadata != "ALLOW"
        or policy.area_geometry is None
    ):
        raise DistHlsError("The exact NASA source, area, and retention policy is not approved.")
    try:
        canonical_area, digest = canonical_area_geometry(policy.area_geometry)
    except AreaGeometryError:
        raise DistHlsError("The approved source area geometry is unavailable.") from None
    if digest != candidate.area_sha256 or not geometry_is_within_area(
        json.loads(canonical_area), candidate.normalized_observation["geometry"]
    ):
        raise DistHlsError("The candidate cell does not match the approved source area.")
    if not isinstance(retrieved_at, datetime) or retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise DistHlsError("The source retrieval time must include a timezone.")
    retrieved_utc = retrieved_at.astimezone(timezone.utc)
    if retrieved_utc < candidate.identity.sensing_at:
        raise DistHlsError("The source retrieval time precedes the scene acquisition.")
    identity = parse_granule_paths(paths)
    with rasterio.open(paths["status"]) as status_dataset:
        raster_epsg = status_dataset.crs.to_epsg() if status_dataset.crs is not None else None
    grid_metadata, cmr_metadata_payload = _parse_grid_metadata(
        candidate.grid_metadata_payload, identity, raster_epsg=raster_epsg,
    )
    if identity != candidate.identity or grid_metadata != candidate.grid_metadata:
        raise DistHlsError("The candidate does not match the supplied source granule.")
    payload = _asset_payload(paths, identity, grid_metadata, cmr_metadata_payload)
    receipt = SourceReceipt.create(
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        area_id=candidate.area_id,
        area_sha256=candidate.area_sha256,
        source_record_id=candidate.source_record_id,
        source_version=identity.source_version,
        observed_at=identity.sensing_at.isoformat().replace("+00:00", "Z"),
        acquired_at=retrieved_utc.isoformat(timespec="microseconds").replace("+00:00", "Z"),
        policy_id=policy.policy_id,
        policy_revision=policy.revision,
        policy_sha256=policy_snapshot.sha256,
        validator_id=VALIDATOR_ID,
        validator_version=VALIDATOR_VERSION,
        quality_status="PASS",
        quality_checks=QUALITY_CHECKS,
        media_type="application/octet-stream",
        payload=payload,
        normalized_observation=candidate.normalized_observation,
    )
    validate_nasa_opera_dist_hls_v1(receipt, candidate.normalized_observation)
    return receipt


def _reject_duplicate_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def _read_bundle(
    receipt: SourceReceipt,
) -> tuple[GranuleIdentity, dict[str, bytes], dict[str, Any], GranuleGridMetadata]:
    if not isinstance(receipt.payload, bytes) or not 1 <= len(receipt.payload) <= MAX_BUNDLE_BYTES:
        raise DistHlsError("The immutable source bundle is invalid or exceeds its size bound.")
    try:
        with zipfile.ZipFile(io.BytesIO(receipt.payload), "r") as archive:
            infos = archive.infolist()
            names = [item.filename for item in infos]
            if len(names) != len(set(names)) or "manifest.json" not in names:
                raise DistHlsError("The source bundle has duplicate or missing entries.")
            if any("/" in name or "\\" in name or name in {".", ".."} for name in names):
                raise DistHlsError("The source bundle contains an unsafe path.")
            if any(item.compress_type != zipfile.ZIP_STORED or item.file_size > MAX_BUNDLE_BYTES for item in infos):
                raise DistHlsError("The source bundle uses an unsupported or oversized entry.")
            if sum(item.file_size for item in infos) > MAX_BUNDLE_BYTES:
                raise DistHlsError("The source bundle expands beyond its byte bound.")
            manifest = json.loads(archive.read("manifest.json"), object_pairs_hook=_reject_duplicate_fields)
            if not isinstance(manifest, dict) or set(manifest) != {
                "schema_version", "source_id", "product_id", "granule_id", "tile_id", "sensor",
                "sensing_at", "processing_at", "source_version", "epsg", "grid_upper_left_x",
                "grid_upper_left_y", "cmr_metadata_sha256", "width", "height", "pixel_size_meters", "layers",
            }:
                raise DistHlsError("The source manifest fields do not match the supported schema.")
            match = _GRANULE.fullmatch(manifest["granule_id"])
            if match is None:
                raise DistHlsError("The source manifest granule identifier is invalid.")
            tile, sensing_raw, processing_raw, sensor = match.groups()
            identity = GranuleIdentity(
                granule_id=manifest["granule_id"], tile_id=tile,
                sensing_at=_utc_compact(sensing_raw), processing_at=_utc_compact(processing_raw),
                sensor=sensor,
            )
            if identity.processing_at < identity.sensing_at:
                raise DistHlsError("The product processing timestamp precedes its source acquisition.")
            if (
                type(manifest["schema_version"]) is not int
                or manifest["schema_version"] != RECEIPT_SCHEMA_VERSION
                or manifest["source_id"] != SOURCE_ID or manifest["product_id"] != PRODUCT_ID
                or manifest["tile_id"] != identity.tile_id or manifest["sensor"] != identity.sensor
                or manifest["sensing_at"] != identity.sensing_at.isoformat().replace("+00:00", "Z")
                or manifest["processing_at"] != identity.processing_at.isoformat().replace("+00:00", "Z")
                or manifest["source_version"] != identity.source_version
                or type(manifest["epsg"]) is not int or manifest["width"] != PRODUCT_GRID_SIZE
                or manifest["height"] != PRODUCT_GRID_SIZE or manifest["pixel_size_meters"] != PIXEL_SIZE_METERS
                or not isinstance(manifest["cmr_metadata_sha256"], str)
                or not _HEX.fullmatch(manifest["cmr_metadata_sha256"])
                or type(manifest["grid_upper_left_x"]) not in (int, float)
                or type(manifest["grid_upper_left_y"]) not in (int, float)
            ):
                raise DistHlsError("The source manifest identity or product grid is inconsistent.")
            metadata_payload = archive.read("source-metadata.json")
            if hashlib.sha256(metadata_payload).hexdigest() != manifest["cmr_metadata_sha256"]:
                raise DistHlsError("The source metadata digest does not match its immutable receipt.")
            if not isinstance(manifest["layers"], dict) or set(manifest["layers"]) != set(LAYERS):
                raise DistHlsError("The source manifest does not list exactly the required layers.")
            assets: dict[str, bytes] = {}
            expected_names = {"manifest.json", "source-metadata.json"}
            for layer in LAYERS:
                item = manifest["layers"][layer]
                expected_name = f"{identity.granule_id}_{LAYERS[layer][0]}.tif"
                if (not isinstance(item, dict) or set(item) != {"filename", "sha256"}
                        or item["filename"] != expected_name or not isinstance(item["sha256"], str)
                        or not _HEX.fullmatch(item["sha256"])):
                    raise DistHlsError("A source asset identity or digest is invalid.")
                expected_names.add(expected_name)
                assets[layer] = archive.read(expected_name)
                if not hashlib.sha256(assets[layer]).hexdigest() == item["sha256"]:
                    raise DistHlsError("A source asset digest does not match its immutable receipt.")
            if set(names) != expected_names:
                raise DistHlsError("The source bundle contains unexpected or missing entries.")
            with rasterio.io.MemoryFile(assets["status"]) as memory_file:
                with memory_file.open() as status_dataset:
                    raster_epsg = status_dataset.crs.to_epsg() if status_dataset.crs is not None else None
            grid_metadata, _ = _parse_grid_metadata(metadata_payload, identity, raster_epsg=raster_epsg)
            if (
                manifest["epsg"] != grid_metadata.epsg
                or not math.isclose(float(manifest["grid_upper_left_x"]), grid_metadata.upper_left_x, abs_tol=1e-6)
                or not math.isclose(float(manifest["grid_upper_left_y"]), grid_metadata.upper_left_y, abs_tol=1e-6)
            ):
                raise DistHlsError("The source manifest grid does not match the CMR metadata and raster CRS.")
            return identity, assets, manifest, grid_metadata
    except DistHlsError:
        raise
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, json.JSONDecodeError):
        raise DistHlsError("The source bundle could not be verified.") from None


def validate_nasa_opera_dist_hls_v1(receipt: SourceReceipt, normalized: Mapping[str, Any]) -> tuple[str, ...]:
    """Re-derive the exact selected pixel from the receipt bytes and full metadata."""
    if (
        not isinstance(receipt, SourceReceipt)
        or receipt.source_id != SOURCE_ID or receipt.product_id != PRODUCT_ID
        or receipt.validator_id != VALIDATOR_ID or receipt.validator_version != VALIDATOR_VERSION
        or receipt.quality_status != "PASS" or tuple(receipt.quality_checks) != QUALITY_CHECKS
        or receipt.media_type != "application/octet-stream"
        or not isinstance(receipt.area_id, str) or not _IDENTIFIER.fullmatch(receipt.area_id)
        or not isinstance(receipt.area_sha256, str) or not _HEX.fullmatch(receipt.area_sha256)
        or not isinstance(receipt.policy_id, str) or not _IDENTIFIER.fullmatch(receipt.policy_id)
        or type(receipt.policy_revision) is not int or receipt.policy_revision < 1
        or not isinstance(receipt.policy_sha256, str) or not _HEX.fullmatch(receipt.policy_sha256)
        or not isinstance(receipt.source_record_id, str) or not _IDENTIFIER.fullmatch(receipt.source_record_id)
        or type(receipt.payload_bytes) is not int or receipt.payload_bytes != len(receipt.payload)
        or not isinstance(receipt.payload_sha256, str) or not _HEX.fullmatch(receipt.payload_sha256)
        or hashlib.sha256(receipt.payload).hexdigest() != receipt.payload_sha256
        or not isinstance(receipt.normalized_observation_json, str)
        or not isinstance(normalized, Mapping)
    ):
        raise DistHlsError("The source receipt is not registered for this exact validator version.")
    try:
        receipt_normalized = json.loads(receipt.normalized_observation_json)
    except (TypeError, ValueError):
        raise DistHlsError("The immutable receipt does not contain a valid normalized observation.") from None
    if receipt_normalized != dict(normalized):
        raise DistHlsError("The normalized observation does not match the immutable receipt envelope.")
    identity, assets, _, grid_metadata = _read_bundle(receipt)
    expected_observed_at = identity.sensing_at.isoformat(timespec="microseconds").replace("+00:00", "Z")
    if receipt.observed_at != expected_observed_at or receipt.source_version != identity.source_version:
        raise DistHlsError("The receipt source version or observation time does not match the source granule.")
    expected_attribute_keys = {
        "opera_dist_status_code", "opera_dist_status_meaning", "opera_dist_first_detection_date",
        "opera_dist_last_assessed_date", "opera_dist_data_mask_code", "opera_dist_acquisition_date",
        "opera_dist_processing_datetime", "opera_dist_tile", "opera_dist_grid_epsg", "opera_dist_sensor",
    }
    if (
        normalized.get("schema_version") != 1
        or normalized.get("observation_type") != "VEGETATION_DISTURBANCE_STATE"
        or normalized.get("record_key_kind") != "DERIVED_CELL"
        or normalized.get("confidence_value") is not None
        or normalized.get("confidence_meaning") is not None
        or normalized.get("spatial_resolution_meters") != PIXEL_SIZE_METERS
        or normalized.get("published_at") is not None
        or normalized.get("forest_classification") is not None
        or tuple(normalized.get("quality_flags", ())) != QUALITY_CHECKS
    ):
        raise DistHlsError("The normalized observation changed the adapter's source-neutral contract.")
    attributes = normalized.get("provider_attributes")
    if not isinstance(attributes, Mapping) or set(attributes) != expected_attribute_keys:
        raise DistHlsError("The normalized record does not preserve the required OPERA source semantics.")
    geometry, _ = _canonical_cell_geometry(normalized.get("geometry", {}))
    if geometry != normalized.get("geometry"):
        raise DistHlsError("The normalized source cell geometry is not canonical.")
    with ExitStack() as stack:
        datasets: dict[str, Any] = {}
        for layer in LAYERS:
            datasets[layer] = stack.enter_context(rasterio.open(io.BytesIO(assets[layer])))
        base = datasets["status"]
        if (base.crs is None or base.crs.to_epsg() != grid_metadata.epsg
                or base.width != PRODUCT_GRID_SIZE or base.height != PRODUCT_GRID_SIZE
                or base.transform.b != 0 or base.transform.d != 0
                or not math.isclose(base.transform.a, PIXEL_SIZE_METERS, abs_tol=1e-9)
                or not math.isclose(base.transform.e, -PIXEL_SIZE_METERS, abs_tol=1e-9)
                or not math.isclose(base.transform.c, grid_metadata.upper_left_x, abs_tol=1e-6)
                or not math.isclose(base.transform.f, grid_metadata.upper_left_y, abs_tol=1e-6)):
            raise DistHlsError("The receipt does not contain the expected OPERA 30 m grid.")
        for name, dataset in datasets.items():
            _, dtype, nodata = LAYERS[name]
            if (dataset.count != 1 or dataset.dtypes != (dtype,) or dataset.nodata != nodata
                    or dataset.crs != base.crs or dataset.transform != base.transform
                    or dataset.width != base.width or dataset.height != base.height):
                raise DistHlsError("Receipt layers do not match the source grid and data types.")
        cell_in_source_crs = shape(transform_geom("EPSG:4326", base.crs, geometry))
        centroid = cell_in_source_crs.centroid
        row, col = base.index(centroid.x, centroid.y)
        if not (0 <= row < base.height and 0 <= col < base.width):
            raise DistHlsError("The normalized source cell is outside its raster.")
        expected_geometry = _to_wgs84_polygon(_cell_polygon(base, row, col), base.crs)
        if expected_geometry != geometry:
            raise DistHlsError("The normalized geometry does not identify exactly one native source cell.")
        values: dict[str, int] = {}
        for name, dataset in datasets.items():
            nodata = LAYERS[name][2]
            value = dataset.read(1, window=Window(col, row, 1, 1), masked=True)[0, 0]
            if np.ma.is_masked(value) or (nodata is not None and int(value) == nodata):
                raise DistHlsError("The selected source cell contains a fill value.")
            values[name] = int(value)
    max_day = identity.acquisition_day
    status = values["status"]
    first_day = values["first_date"]
    last_day = values["last_date"]
    if (
        status not in ACTIVE_STATUS_MEANINGS
        or values["mask"] != 1
        or last_day != max_day
        or not max_day - 366 <= first_day <= max_day
    ):
        raise DistHlsError("The selected pixel is not a current, land-masked active DIST state.")
    first_on = EPOCH + timedelta(days=first_day)
    last_on = EPOCH + timedelta(days=last_day)
    expected_attributes = {
        "opera_dist_status_code": status,
        "opera_dist_status_meaning": ACTIVE_STATUS_MEANINGS[status],
        "opera_dist_first_detection_date": first_on.isoformat(),
        "opera_dist_last_assessed_date": last_on.isoformat(),
        "opera_dist_data_mask_code": 1,
        "opera_dist_acquisition_date": identity.sensing_at.date().isoformat(),
        "opera_dist_processing_datetime": identity.processing_at.isoformat().replace("+00:00", "Z"),
        "opera_dist_tile": identity.tile_id,
        "opera_dist_grid_epsg": grid_metadata.epsg,
        "opera_dist_sensor": identity.sensor,
    }
    if (
        dict(attributes) != expected_attributes
        or normalized.get("classification") != f"OPERA_VEG_DIST_STATUS_{status}"
        or receipt.source_record_id != _source_record_id(identity, geometry)
    ):
        raise DistHlsError("The normalized class, date, tile, or record key does not match the source pixel.")
    return QUALITY_CHECKS


def nasa_dist_hls_candidate_registration() -> ValidatorRegistration:
    """Return the reviewed candidate validator; production remains opt-in and empty."""
    return ValidatorRegistration(
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        validator_id=VALIDATOR_ID,
        validator_version=VALIDATOR_VERSION,
        validate=validate_nasa_opera_dist_hls_v1,
    )


def _bundle_from_paths_for_candidate(
    paths: Mapping[str, str | Path], identity: GranuleIdentity,
    grid_metadata: GranuleGridMetadata, cmr_metadata_payload: bytes,
) -> bytes:
    return _asset_payload(paths, identity, grid_metadata, cmr_metadata_payload)
