from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from copy import deepcopy

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon

from services.worker import opera_dist_hls as adapter
from services.worker.source_receipts import SourceReceipt


GRANULE = "OPERA_L3_DIST-ALERT-HLS_T36MZE_20261205T100000Z_20261206T120000Z_S2A_30_v1"
ACQUIRED = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)
FIRST_DETECTED = date(2026, 10, 20)
LAST_ASSESSED = ACQUIRED.date()
SMALL_GRID = 3


def make_synthetic_granule(tmp_path):
    acquisition_day = (LAST_ASSESSED - adapter.EPOCH).days
    status = np.full((SMALL_GRID, SMALL_GRID), 255, dtype=np.uint8)
    first = np.full((SMALL_GRID, SMALL_GRID), -1, dtype=np.int16)
    last = np.full((SMALL_GRID, SMALL_GRID), -1, dtype=np.int16)
    mask = np.zeros((SMALL_GRID, SMALL_GRID), dtype=np.uint8)

    # Only the middle cell is a current active land state. Other cells exercise
    # finished, water, stale-assessment, and out-of-window exclusions.
    status[1, 1], first[1, 1], last[1, 1], mask[1, 1] = (
        3, (FIRST_DETECTED - adapter.EPOCH).days, acquisition_day, 1
    )
    status[0, 0], first[0, 0], last[0, 0], mask[0, 0] = 7, acquisition_day - 1, acquisition_day, 1
    status[0, 1], first[0, 1], last[0, 1], mask[0, 1] = 2, acquisition_day - 1, acquisition_day, 2
    status[1, 2], first[1, 2], last[1, 2], mask[1, 2] = 1, acquisition_day - 1, acquisition_day - 1, 1
    status[2, 2], first[2, 2], last[2, 2], mask[2, 2] = 4, acquisition_day - 400, acquisition_day, 1

    arrays = {"status": status, "first_date": first, "last_date": last, "mask": mask}
    paths = {}
    # These are deliberately synthetic UTM pixels, not a real project area.
    transform = from_origin(499955, -545, 30, 30)
    for layer, (suffix, dtype, nodata) in adapter.LAYERS.items():
        path = tmp_path / f"{GRANULE}_{suffix}.tif"
        with rasterio.open(
            path, "w", driver="GTiff", count=1, width=SMALL_GRID, height=SMALL_GRID,
            crs="EPSG:32636", transform=transform, dtype=dtype, nodata=nodata,
            compress="deflate",
        ) as dataset:
            dataset.write(arrays[layer], 1)
        paths[layer] = path

    with rasterio.open(paths["status"]) as dataset:
        corners = [
            dataset.transform @ point
            for point in ((0, 0), (SMALL_GRID, 0), (SMALL_GRID, SMALL_GRID), (0, SMALL_GRID), (0, 0))
        ]
        area = adapter._to_wgs84_polygon(Polygon(corners), dataset.crs)
    cmr_metadata = {
        "items": [{
            "umm": {
                "GranuleUR": GRANULE,
                "AdditionalAttributes": [
                    {"Name": "MGRS_TILE_ID", "Values": ["T36MZE"]},
                    {"Name": "HORIZONTAL_CS_CODE", "Values": ["EPSG:32636"]},
                    {"Name": "ULX", "Values": [str(transform.c)]},
                    {"Name": "ULY", "Values": [str(transform.f)]},
                ],
            },
        }],
    }
    return paths, area, cmr_metadata


def extract_candidate(paths, area, cmr_metadata):
    return list(adapter._iter_eligible_cells(
        paths, area, area_id="synthetic-area", cmr_metadata=cmr_metadata,
        expected_size=SMALL_GRID, max_candidates=100,
    ))


def make_receipt(paths, candidate):
    payload = adapter._asset_payload(
        paths, candidate.identity, candidate.grid_metadata, candidate.grid_metadata_payload,
    )
    return SourceReceipt.create(
        source_id=adapter.SOURCE_ID,
        product_id=adapter.PRODUCT_ID,
        area_id=candidate.area_id,
        area_sha256=candidate.area_sha256,
        source_record_id=candidate.source_record_id,
        source_version=candidate.identity.source_version,
        observed_at=candidate.identity.sensing_at.isoformat().replace("+00:00", "Z"),
        acquired_at=(ACQUIRED + timedelta(days=2)).isoformat().replace("+00:00", "Z"),
        policy_id="synthetic-policy",
        policy_revision=1,
        policy_sha256="a" * 64,
        validator_id=adapter.VALIDATOR_ID,
        validator_version=adapter.VALIDATOR_VERSION,
        quality_status="PASS",
        quality_checks=adapter.QUALITY_CHECKS,
        media_type="application/octet-stream",
        payload=payload,
        normalized_observation=candidate.normalized_observation,
    )


def test_extraction_keeps_native_state_and_excludes_finished_water_and_stale_cells(tmp_path):
    paths, area, metadata = make_synthetic_granule(tmp_path)

    candidates = extract_candidate(paths, area, metadata)

    assert len(candidates) == 1
    item = candidates[0]
    assert item.status_code == 3
    assert item.first_detection_date == FIRST_DETECTED
    assert item.last_assessed_date == LAST_ASSESSED
    assert item.normalized_observation["classification"] == "OPERA_VEG_DIST_STATUS_3"
    assert item.normalized_observation["provider_attributes"]["opera_dist_status_meaning"] == "confirmed <50%"
    assert item.normalized_observation["provider_attributes"]["opera_dist_data_mask_code"] == 1
    assert item.normalized_observation["confidence_value"] is None
    assert item.normalized_observation["record_key_kind"] == "DERIVED_CELL"


def test_public_extractor_does_not_allow_test_grid_override(tmp_path):
    paths, area, metadata = make_synthetic_granule(tmp_path)

    with pytest.raises(adapter.DistHlsError, match="CMR metadata document is required"):
        list(adapter.iter_eligible_cells(paths, area, area_id="synthetic-area"))

    with pytest.raises(adapter.DistHlsError, match="expected north-up 30 m MGRS grid"):
        list(adapter.iter_eligible_cells(paths, area, area_id="synthetic-area", cmr_metadata=metadata))


def test_validator_rederives_receipt_cell_and_rejects_mutated_envelope(tmp_path, monkeypatch):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    candidate = extract_candidate(paths, area, metadata)[0]

    # Shrink only the test fixture's grid constant; the public extractor keeps
    # its fixed production grid and has a separate fail-closed test above.
    monkeypatch.setattr(adapter, "PRODUCT_GRID_SIZE", SMALL_GRID)
    receipt = make_receipt(paths, candidate)

    assert adapter.validate_nasa_opera_dist_hls_v1(receipt, candidate.normalized_observation) == adapter.QUALITY_CHECKS

    altered_record = replace(receipt, source_record_id="another-record")
    with pytest.raises(adapter.DistHlsError, match="does not identify exactly one native source cell|record key"):
        adapter.validate_nasa_opera_dist_hls_v1(altered_record, candidate.normalized_observation)

    altered_bytes = replace(receipt, payload=b"not the archived granule")
    with pytest.raises(adapter.DistHlsError):
        adapter.validate_nasa_opera_dist_hls_v1(altered_bytes, candidate.normalized_observation)

    altered_normalized = dict(candidate.normalized_observation)
    altered_normalized["provider_attributes"] = {
        **candidate.normalized_observation["provider_attributes"],
        "opera_dist_status_code": 6,
    }
    with pytest.raises(adapter.DistHlsError, match="immutable receipt envelope"):
        adapter.validate_nasa_opera_dist_hls_v1(receipt, altered_normalized)


def test_receipt_creation_requires_a_policy_snapshot(tmp_path):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    candidate = extract_candidate(paths, area, metadata)[0]

    with pytest.raises(adapter.DistHlsError, match="authorized immutable source-policy snapshot"):
        adapter.create_source_receipt(paths, candidate, None, retrieved_at=ACQUIRED + timedelta(days=2))


def test_granule_layers_must_share_one_exact_v1_identity(tmp_path):
    paths, _, _ = make_synthetic_granule(tmp_path)
    alternate = paths["mask"].with_name(paths["mask"].name.replace("20261206T120000Z", "20261207T120000Z"))
    alternate.write_bytes(paths["mask"].read_bytes())
    paths["mask"] = alternate

    with pytest.raises(adapter.DistHlsError, match="same granule"):
        adapter.parse_granule_paths(paths)


def test_cmr_grid_metadata_must_match_the_granule_and_raster(tmp_path):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    duplicate_field = deepcopy(metadata)
    duplicate_field["items"][0]["umm"]["AdditionalAttributes"].append(
        deepcopy(duplicate_field["items"][0]["umm"]["AdditionalAttributes"][1])
    )

    with pytest.raises(adapter.DistHlsError, match="duplicate grid identity fields"):
        extract_candidate(paths, area, duplicate_field)

    wrong_crs = deepcopy(metadata)
    wrong_crs["items"][0]["umm"]["AdditionalAttributes"][1]["Values"] = ["EPSG:32736"]

    with pytest.raises(adapter.DistHlsError, match="coordinate-system|UTM zone|expected north-up 30 m MGRS grid"):
        extract_candidate(paths, area, wrong_crs)

    wrong_origin = deepcopy(metadata)
    wrong_origin["items"][0]["umm"]["AdditionalAttributes"][2]["Values"] = ["500000"]
    with pytest.raises(adapter.DistHlsError, match="expected north-up 30 m MGRS grid"):
        extract_candidate(paths, area, wrong_origin)
