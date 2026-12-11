from __future__ import annotations

import pytest

from services.worker.area_geometry import AreaGeometryError, canonical_area_geometry, geometry_is_within_area


AREA = {
    "type": "Polygon",
    "coordinates": [[[10, 10], [11, 10], [11, 11], [10, 11], [10, 10]]],
}


def test_canonical_area_digest_is_stable_and_uses_exact_coordinates():
    canonical, digest = canonical_area_geometry(AREA)
    assert '"type":"Polygon"' in canonical
    assert len(digest) == 64
    assert canonical_area_geometry(AREA) == (canonical, digest)


@pytest.mark.parametrize("point", ([10.5, 10.5], [10, 10.5], [11, 11]))
def test_area_covers_interior_and_boundary_points(point):
    assert geometry_is_within_area(AREA, {"type": "Point", "coordinates": point})


def test_area_rejects_outside_points_and_partly_outside_polygons():
    assert not geometry_is_within_area(AREA, {"type": "Point", "coordinates": [11.01, 10.5]})
    partly_outside = {
        "type": "Polygon",
        "coordinates": [[[10.5, 10.5], [11.1, 10.5], [11.1, 10.8], [10.5, 10.8], [10.5, 10.5]]],
    }
    assert not geometry_is_within_area(AREA, partly_outside)


def test_area_rejects_self_intersections_extra_geojson_fields_and_altitude():
    bow_tie = {
        "type": "Polygon",
        "coordinates": [[[10, 10], [11, 11], [10, 11], [11, 10], [10, 10]]],
    }
    with pytest.raises(AreaGeometryError):
        canonical_area_geometry(bow_tie)
    with pytest.raises(AreaGeometryError):
        canonical_area_geometry({**AREA, "crs": {"type": "name"}})
    unclosed = {
        "type": "Polygon",
        "coordinates": [[[10, 10], [11, 10], [11, 11], [10, 11]]],
    }
    with pytest.raises(AreaGeometryError, match="closed positions"):
        canonical_area_geometry(unclosed)
    with pytest.raises(AreaGeometryError):
        geometry_is_within_area(AREA, {"type": "Point", "coordinates": [10.5, 10.5, 20]})


def test_area_rejects_ambiguous_antimeridian_polygon_but_accepts_split_geometry():
    crossing = {
        "type": "Polygon",
        "coordinates": [[[179, 0], [-179, 0], [-179, 1], [179, 1], [179, 0]]],
    }
    with pytest.raises(AreaGeometryError, match="antimeridian"):
        canonical_area_geometry(crossing)
    split = {
        "type": "MultiPolygon",
        "coordinates": [
            [[[179, 0], [180, 0], [180, 1], [179, 1], [179, 0]]],
            [[[-180, 0], [-179, 0], [-179, 1], [-180, 1], [-180, 0]]],
        ],
    }
    assert len(canonical_area_geometry(split)[1]) == 64


def test_observation_polygon_must_split_antimeridian_crossings():
    crossing_observation = {
        "type": "Polygon",
        "coordinates": [[[179, 0], [-179, 0], [-179, 1], [179, 1], [179, 0]]],
    }
    with pytest.raises(AreaGeometryError, match="Observation polygons.*antimeridian"):
        geometry_is_within_area(AREA, crossing_observation)
