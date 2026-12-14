from __future__ import annotations

import io
import json
import zipfile
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from copy import deepcopy

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon

from services.worker import opera_dist_hls as adapter
from services.worker.area_geometry import canonical_area_geometry
from services.worker.source_policy import SourcePolicy, SourcePolicyRegistry
from services.worker.source_receipts import SourceReceipt
from tools.nasa_dist_research import replay_opera_dist_hls as replay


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
                    # CMR's MGRS_TILE_ID omits the leading T used in the filename.
                    {"Name": "MGRS_TILE_ID", "Values": ["36MZE"]},
                    # Exercise the real public-record case: CRS is null in CMR
                    # and must be taken from, then checked against, the GeoTIFF.
                    {"Name": "HORIZONTAL_CS_CODE", "Values": ["Null"]},
                    {"Name": "ULX", "Values": [str(transform.c)]},
                    {"Name": "ULY", "Values": [str(transform.f)]},
                    # July 2026 onward can include out-of-order inputs; retain
                    # the source's full, possibly comma-separated lineage.
                    {"Name": "Input_DIST-ALERT_granule", "Values": ["input-a,input-b"]},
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


def authorize_synthetic_policy(tmp_path, candidate, area):
    """Authorize only a synthetic fixture so the public receipt path is tested."""
    geometry = area
    _, geometry_sha256 = canonical_area_geometry(geometry)
    assert geometry_sha256 == candidate.area_sha256
    reviewed_at = ACQUIRED + timedelta(days=2)

    def evidence(name):
        return {
            "uri": f"https://example.invalid/synthetic/{name}",
            "sha256": "b" * 64,
            "reviewed_at": "2026-12-01T00:00:00Z",
            "reviewed_by": "fixture-reviewer",
        }

    policy = SourcePolicy.from_mapping({
        "schema_version": 2,
        "policy_id": "synthetic-opera-fixture",
        "revision": 1,
        "status": "APPROVED",
        "source_id": adapter.SOURCE_ID,
        "product_id": adapter.PRODUCT_ID,
        "area_id": candidate.area_id,
        "area_sha256": candidate.area_sha256,
        "area_geometry": geometry,
        "access_mode": "PUBLIC",
        "terms_evidence": evidence("terms"),
        "coverage_evidence": evidence("coverage"),
        "access_evidence": evidence("access"),
        "cost_evidence": evidence("cost"),
        "quota_evidence": evidence("quota"),
        "attribution": "Synthetic fixture only; this is not an approved NASA policy.",
        "retain_source_bytes": "ALLOW",
        "retain_normalized_records": "ALLOW",
        "retain_receipt_metadata": "ALLOW",
        "publish_record_level": "DENY",
        "publish_aggregates": "DENY",
        "retention_days": 30,
        "max_requests_per_cycle": 4,
        "max_transfer_bytes_per_cycle": 1_000_000,
        "max_storage_bytes": 10_000_000,
        "max_vendor_cost_minor": 0,
        "currency": "USD",
        "valid_from": "2026-01-01T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "approved_by": "fixture-reviewer",
        "approved_at": "2026-12-01T00:00:00Z",
    })
    registry = SourcePolicyRegistry(tmp_path / "synthetic-policy.sqlite3")
    registry.record(policy, recorded_at=reviewed_at)
    return registry.authorize(
        policy_id=policy.policy_id,
        revision=policy.revision,
        source_id=policy.source_id,
        product_id=policy.product_id,
        area_id=policy.area_id,
        area_sha256=policy.area_sha256,
        now=reviewed_at,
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


def test_bounded_diagnostics_count_sample_assessment_and_candidates_without_coordinates(tmp_path):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    diagnostics = {}

    candidates = list(adapter._iter_eligible_cells(
        paths, area, area_id="synthetic-area", cmr_metadata=metadata,
        expected_size=SMALL_GRID, max_candidates=100, diagnostics=diagnostics,
    ))

    assert len(candidates) == 1
    assert diagnostics["granule_id"] == GRANULE
    assert diagnostics["source_crs_epsg"] == 32636
    assert diagnostics["source_crs_provenance"] == "GEOTIFF_CMR_NULL"
    assert diagnostics["sampled_cell_centres"] == 9
    assert diagnostics["complete_layer_cells"] == 5
    assert diagnostics["current_land_assessed_cells"] == 3
    assert diagnostics["eligible_alert_cells_before_full_cell_check"] == 1
    assert diagnostics["eligible_full_cells"] == 1
    assert diagnostics["eligible_status_counts"] == {"3": 1}
    assert diagnostics["scan_complete"] is True
    assert "geometry" not in diagnostics and "coordinates" not in diagnostics


def test_offline_replay_report_separates_valid_candidate_from_source_error(tmp_path, monkeypatch):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    metadata_path = tmp_path / f"{GRANULE}.cmr.json"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    monkeypatch.setattr(adapter, "PRODUCT_GRID_SIZE", SMALL_GRID)
    # Keep the tiny fixture internal to this test; production reports use the
    # fixed provisional research rectangle and production-size product grid.
    monkeypatch.setattr(replay, "AREA_GEOMETRY", area)

    report = replay.build_report(
        tmp_path, GRANULE, metadata_path=metadata_path, use_provisional_area=True,
    )

    assert report["status"] == "VALID_SOURCE_CANDIDATES_FOUND"
    assert report["candidate_count"] == 1
    assert report["pixel_accounting"]["sampled_cell_centres_in_area"] == 9
    assert report["pixel_accounting"]["eligible_native_status_counts"] == {"3": 1}
    assert report["source_grid"]["grid_and_layer_alignment"] == "PASS"
    assert report["source_grid"]["crs_provenance"] == "GEOTIFF_CMR_NULL"
    assert "coordinates" not in json.dumps(report)

    explicit_epsg_metadata = deepcopy(metadata)
    explicit_epsg_metadata["items"][0]["umm"]["AdditionalAttributes"][1]["Values"] = ["EPSG:32636"]
    metadata_path.write_text(json.dumps(explicit_epsg_metadata), encoding="utf-8")
    explicit_epsg = replay.build_report(
        tmp_path, GRANULE, metadata_path=metadata_path, use_provisional_area=True,
    )
    assert explicit_epsg["status"] == "VALID_SOURCE_CANDIDATES_FOUND"
    assert explicit_epsg["source_grid"]["crs_provenance"] == "CMR_AND_GEOTIFF_MATCH"

    capped = replay.build_report(
        tmp_path, GRANULE, metadata_path=metadata_path, use_provisional_area=True, max_candidates=1,
    )
    assert capped["pixel_accounting"]["candidate_limit_hit"] is True
    assert capped["pixel_accounting"]["scan_complete"] is False
    assert capped["pixel_accounting"]["not_eligible_under_adapter_filter"] is None


def test_offline_replay_distinguishes_valid_zero_candidates_from_invalid_grid(tmp_path, monkeypatch):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    metadata_path = tmp_path / f"{GRANULE}.cmr.json"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    with rasterio.open(paths["status"], "r+") as dataset:
        status = dataset.read(1)
        status[1, 1] = 7  # A finished native state is valid input, not a new candidate.
        dataset.write(status, 1)
    monkeypatch.setattr(adapter, "PRODUCT_GRID_SIZE", SMALL_GRID)
    monkeypatch.setattr(replay, "AREA_GEOMETRY", area)

    empty = replay.build_report(
        tmp_path, GRANULE, metadata_path=metadata_path, use_provisional_area=True,
    )
    assert empty["status"] == "VALID_SOURCE_NO_ELIGIBLE_CANDIDATES"
    assert empty["candidate_count"] == 0
    assert empty["source_grid"]["grid_and_layer_alignment"] == "PASS"

    invalid_metadata = deepcopy(metadata)
    invalid_metadata["items"][0]["umm"]["AdditionalAttributes"][1]["Values"] = ["EPSG:32736"]
    metadata_path.write_text(json.dumps(invalid_metadata), encoding="utf-8")
    invalid = replay.build_report(
        tmp_path, GRANULE, metadata_path=metadata_path, use_provisional_area=True,
    )
    assert invalid["status"] == "INVALID_OR_INCOMPLETE_PRODUCT"


def test_null_cmr_crs_requires_a_source_geotiff_epsg(tmp_path):
    paths, _area, metadata = make_synthetic_granule(tmp_path)
    identity = adapter.parse_granule_paths(paths)

    with pytest.raises(adapter.DistHlsError, match="CRS is Null"):
        adapter._parse_grid_metadata(metadata, identity)

    grid, _payload = adapter._parse_grid_metadata(metadata, identity, raster_epsg=32636)
    assert grid.epsg == 32636
    assert grid.tile_id == "T36MZE"
    assert grid.crs_provenance == "GEOTIFF_CMR_NULL"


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


def test_public_receipt_creation_replays_exact_synthetic_policy_and_preserves_multi_granule_lineage(tmp_path, monkeypatch):
    paths, area, metadata = make_synthetic_granule(tmp_path)
    candidate = extract_candidate(paths, area, metadata)[0]
    snapshot = authorize_synthetic_policy(tmp_path, candidate, area)
    retrieved_at = ACQUIRED + timedelta(days=2)
    monkeypatch.setattr(adapter, "PRODUCT_GRID_SIZE", SMALL_GRID)

    receipt = adapter.create_source_receipt(paths, candidate, snapshot, retrieved_at=retrieved_at)

    assert receipt.policy_id == snapshot.policy.policy_id
    assert receipt.policy_revision == snapshot.policy.revision
    assert receipt.policy_sha256 == snapshot.sha256
    assert receipt.source_record_id == candidate.source_record_id
    assert adapter.validate_nasa_opera_dist_hls_v1(receipt, candidate.normalized_observation) == adapter.QUALITY_CHECKS
    with zipfile.ZipFile(io.BytesIO(receipt.payload), "r") as archive:
        preserved_metadata = json.loads(archive.read("source-metadata.json"))
    attributes = preserved_metadata["items"][0]["umm"]["AdditionalAttributes"]
    lineage = next(item for item in attributes if item["Name"] == "Input_DIST-ALERT_granule")
    assert lineage["Values"] == ["input-a,input-b"]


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

    with pytest.raises(adapter.DistHlsError, match="coordinate-system|UTM zone|source GeoTIFF CRS|expected north-up 30 m MGRS grid"):
        extract_candidate(paths, area, wrong_crs)

    wrong_origin = deepcopy(metadata)
    wrong_origin["items"][0]["umm"]["AdditionalAttributes"][2]["Values"] = ["500000"]
    with pytest.raises(adapter.DistHlsError, match="expected north-up 30 m MGRS grid"):
        extract_candidate(paths, area, wrong_origin)
