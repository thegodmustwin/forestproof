"""Canonical WGS84 operating-area geometry and fail-closed containment checks."""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from typing import Any

from shapely.geometry import shape
from shapely.errors import ShapelyError


class AreaGeometryError(ValueError):
    """An area or observation geometry is malformed or outside the supported contract."""


def _positions(value: Any):
    if not isinstance(value, (list, tuple)) or not value:
        raise AreaGeometryError("Geometry coordinates are malformed.")
    if len(value) == 2 and all(not isinstance(item, (list, tuple)) for item in value):
        longitude, latitude = value
        if (isinstance(longitude, bool) or isinstance(latitude, bool)
                or not isinstance(longitude, (int, float)) or not isinstance(latitude, (int, float))
                or not math.isfinite(longitude) or not math.isfinite(latitude)
                or not -180 <= longitude <= 180 or not -90 <= latitude <= 90):
            raise AreaGeometryError("Coordinates must be finite WGS84 longitude/latitude pairs.")
        yield longitude, latitude
        return
    for child in value:
        yield from _positions(child)


def _parse_geometry(value: Any, *, area: bool):
    allowed = {"Polygon", "MultiPolygon"} if area else {"Point", "Polygon", "MultiPolygon"}
    if not isinstance(value, Mapping) or set(value) != {"type", "coordinates"}:
        raise AreaGeometryError("Geometry must be a GeoJSON object with only type and coordinates.")
    if value.get("type") not in allowed:
        raise AreaGeometryError("Geometry type is not supported for this record.")
    coordinates = value.get("coordinates")
    if value["type"] in {"Polygon", "MultiPolygon"}:
        polygons = [coordinates] if value["type"] == "Polygon" else coordinates
        if not isinstance(polygons, (list, tuple)) or not polygons:
            raise AreaGeometryError("Polygon coordinates must contain at least one ring.")
        for polygon in polygons:
            if not isinstance(polygon, (list, tuple)) or not polygon:
                raise AreaGeometryError("Polygon coordinates must contain at least one ring.")
            for ring in polygon:
                if (not isinstance(ring, (list, tuple)) or len(ring) < 4
                        or ring[0] != ring[-1]):
                    raise AreaGeometryError("Polygon linear rings must contain four or more closed positions.")
    try:
        positions = tuple(_positions(coordinates))
        geometry = shape({"type": value["type"], "coordinates": coordinates})
    except AreaGeometryError:
        raise
    except (ShapelyError, TypeError, ValueError, OverflowError):
        raise AreaGeometryError("Geometry coordinates are malformed.") from None
    if (not positions or geometry.is_empty or not geometry.is_valid or geometry.has_z
            or geometry.geom_type != value["type"]):
        raise AreaGeometryError("Geometry must be non-empty, valid, two-dimensional WGS84 GeoJSON.")
    if geometry.geom_type in {"Polygon", "MultiPolygon"}:
        polygons = [geometry] if geometry.geom_type == "Polygon" else list(geometry.geoms)
        for polygon in polygons:
            longitudes = [point[0] for point in polygon.exterior.coords]
            for ring in polygon.interiors:
                longitudes.extend(point[0] for point in ring.coords)
            # A boundary crossing the antimeridian must be split into narrow
            # MultiPolygon pieces. This avoids a planar 358-degree envelope.
            if max(longitudes) - min(longitudes) >= 180:
                label = "Area" if area else "Observation"
                raise AreaGeometryError(
                    f"{label} polygons spanning 180 degrees or more must be split at the antimeridian."
                )
    return geometry


def canonical_area_geometry(value: Any) -> tuple[str, str]:
    """Return canonical GeoJSON and its SHA-256 digest after topology checks."""
    if not isinstance(value, Mapping) or set(value) != {"type", "coordinates"}:
        raise AreaGeometryError("Geometry must be a GeoJSON object with only type and coordinates.")
    try:
        canonical = json.dumps(
            {"type": value["type"], "coordinates": value["coordinates"]},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError, RecursionError):
        raise AreaGeometryError("Area geometry must be bounded JSON data.") from None
    if len(canonical.encode("utf-8")) > 128 * 1024:
        raise AreaGeometryError("Area geometry exceeds its storage bound.")
    geometry = _parse_geometry(value, area=True)
    if geometry.geom_type != value["type"]:
        raise AreaGeometryError("Area GeoJSON type is inconsistent.")
    return canonical, hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def geometry_is_within_area(area_value: Any, observation_value: Any) -> bool:
    """Check exact spatial containment; boundary contact is considered covered."""
    area = _parse_geometry(area_value, area=True)
    observation = _parse_geometry(observation_value, area=False)
    try:
        return bool(area.covers(observation))
    except ShapelyError:
        raise AreaGeometryError("The spatial containment check could not be completed.") from None
