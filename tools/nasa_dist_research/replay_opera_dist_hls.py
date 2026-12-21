"""Run one offline, bounded OPERA DIST-HLS granule replay.

This tool does not fetch data, create a source receipt, approve policy, or
publish individual cells. Its report is aggregate-only and explicitly labels
the Geta rectangle as provisional research geometry.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
import tracemalloc
from typing import Any

from services.worker import opera_dist_hls as adapter


AREA_ID = "geta-provisional-research-rectangle-v1"
AREA_BOUNDS_WGS84 = (36.60, -0.49, 36.63, -0.46)
AREA_GEOMETRY = {
    "type": "Polygon",
    "coordinates": [[[36.60, -0.49], [36.63, -0.49], [36.63, -0.46], [36.60, -0.46], [36.60, -0.49]]],
}


def build_report(
    directory: str | Path,
    granule_id: str,
    *,
    metadata_path: str | Path | None = None,
    use_provisional_area: bool = False,
    max_candidates: int = 1000,
) -> dict[str, Any]:
    """Validate and replay one local source granule into a bounded summary."""
    started = time.perf_counter()
    tracemalloc.start()
    report: dict[str, Any] = {
        "report_schema_version": 1,
        "status": "INVALID_OR_INCOMPLETE_PRODUCT",
        "source": {"source_id": adapter.SOURCE_ID, "product_id": adapter.PRODUCT_ID, "granule_id": granule_id},
        "area": {
            "area_id": AREA_ID,
            "bounds_wgs84": list(AREA_BOUNDS_WGS84),
            "boundary_status": "Provisional research rectangle; not an official boundary or approved operational filter.",
        },
        "interpretation_limit": (
            "This replay reports source algorithm states only. A candidate is not field verification, "
            "a cause attribution, a legal finding, or a measured forest-loss outcome."
        ),
    }
    try:
        if not use_provisional_area:
            report["status"] = "BLOCKED_AREA_NOT_ACKNOWLEDGED"
            report["failure"] = "Pass the explicit provisional-area flag to run this research-only rectangle."
            return report
        if type(max_candidates) is not int or not 1 <= max_candidates <= 1000:
            report["failure"] = "max_candidates must be from 1 through 1000."
            return report
        if (
            not isinstance(granule_id, str)
            or Path(granule_id).name != granule_id
            or "/" in granule_id
            or "\\" in granule_id
            or not granule_id.startswith("OPERA_L3_DIST-ALERT-HLS_T")
        ):
            report["status"] = "INVALID_GRANULE_IDENTIFIER"
            report["failure"] = "Provide the exact source granule identifier, without a path or layer suffix."
            return report

        root = Path(directory)
        if root.is_symlink() or not root.is_dir():
            report["status"] = "BLOCKED_SOURCE_DIRECTORY_UNAVAILABLE"
            report["failure"] = "The supplied local source directory is unavailable or unsafe."
            return report
        paths = {
            name: root / f"{granule_id}_{suffix}.tif"
            for name, (suffix, _, _) in adapter.LAYERS.items()
        }
        missing = [name for name, path in paths.items() if path.is_symlink() or not path.is_file()]
        cmr_path = Path(metadata_path) if metadata_path is not None else root / f"{granule_id}.cmr.json"
        if cmr_path.is_symlink() or not cmr_path.is_file():
            report["status"] = "BLOCKED_MISSING_SOURCE_METADATA"
            report["failure"] = "The matching CMR metadata sidecar is missing; the four TIFF layers alone cannot establish the exact grid."
            report["missing_metadata"] = cmr_path.name
            return report
        if missing:
            report["status"] = "BLOCKED_MISSING_SOURCE_LAYERS"
            report["failure"] = "One or more exact V1 source layers for this granule are missing."
            report["missing_layers"] = missing
            return report
        metadata_size = cmr_path.stat().st_size
        if not 1 <= metadata_size <= 1_048_576:
            report["status"] = "INVALID_OR_INCOMPLETE_PRODUCT"
            report["failure"] = "The matching CMR metadata sidecar is empty or exceeds the 1 MiB input limit."
            return report
        metadata = cmr_path.read_bytes()
        if len(metadata) != metadata_size:
            report["status"] = "SOURCE_READ_ERROR"
            report["failure"] = "The metadata file changed while being read; local paths are omitted from this report."
            return report
        layer_bytes = {name: path.stat().st_size for name, path in paths.items()}
        report["input"] = {
            "metadata_filename": cmr_path.name,
            "metadata_bytes": len(metadata),
            "source_layer_bytes": layer_bytes,
            "source_bytes_total": sum(layer_bytes.values()) + len(metadata),
        }

        diagnostics: dict[str, Any] = {}
        candidate_count = 0
        candidates = adapter.iter_eligible_cells(
            paths,
            AREA_GEOMETRY,
            area_id=AREA_ID,
            cmr_metadata=metadata,
            max_candidates=max_candidates,
            diagnostics=diagnostics,
        )
        for _candidate in candidates:
            candidate_count += 1
        report["source_grid"] = {
            "granule_id": diagnostics["granule_id"],
            "tile_id": diagnostics["tile_id"],
            "sensor": diagnostics["sensor"],
            "sensing_at": diagnostics["sensing_at"],
            "processing_at": diagnostics["processing_at"],
            "crs_epsg": diagnostics["source_crs_epsg"],
            "crs_provenance": diagnostics["source_crs_provenance"],
            "upper_left_x_m": diagnostics["grid_upper_left_x_m"],
            "upper_left_y_m": diagnostics["grid_upper_left_y_m"],
            "cmr_metadata_bytes": diagnostics["cmr_metadata_bytes"],
            "area_intersects_granule": diagnostics["area_intersects_granule"],
            "grid_and_layer_alignment": "PASS",
        }
        report["pixel_accounting"] = {
            "bounding_window_pixels": diagnostics["bounding_window_pixels"],
            "sampled_cell_centres_in_area": diagnostics["sampled_cell_centres"],
            "all_four_layers_present": diagnostics["complete_layer_cells"],
            "current_land_cells_assessed_on_this_scene": diagnostics["current_land_assessed_cells"],
            "native_status_counts_in_sample": diagnostics["native_status_counts_in_sample"],
            "data_mask_counts_in_sample": diagnostics["data_mask_counts_in_sample"],
            "active_alert_states_before_full_cell_boundary_check": diagnostics["eligible_alert_cells_before_full_cell_check"],
            "fully_contained_eligible_cells": diagnostics["eligible_full_cells"],
            "not_eligible_under_adapter_filter": (
                max(0, diagnostics["sampled_cell_centres"] - diagnostics["eligible_full_cells"])
                if diagnostics["scan_complete"] else None
            ),
            "eligible_native_status_counts": diagnostics["eligible_status_counts"],
            "eligible_first_detection_date_range": diagnostics["eligible_first_detection_date_range"],
            "eligible_last_assessed_date_range": diagnostics["eligible_last_assessed_date_range"],
            "scan_complete": diagnostics["scan_complete"],
            "candidate_limit_hit": diagnostics["candidate_limit_hit"],
            "counting_note": (
                "Counts are for this granule and tile only. Do not sum overlapping tiles as a deduplicated area total. "
                "Not-eligible is sampled centres minus emitted fully-contained cells, not an exclusive reason breakdown."
            ),
        }
        if not diagnostics["area_intersects_granule"]:
            report["status"] = "VALID_GRANULE_NO_AREA_INTERSECTION"
        elif candidate_count == 0:
            report["status"] = "VALID_SOURCE_NO_ELIGIBLE_CANDIDATES"
        else:
            report["status"] = "VALID_SOURCE_CANDIDATES_FOUND"
        report["candidate_count"] = candidate_count
        report["quality_checks"] = list(adapter.QUALITY_CHECKS)
    except adapter.DistHlsError as error:
        report["status"] = "INVALID_OR_INCOMPLETE_PRODUCT"
        report["failure"] = str(error)
    except OSError:
        report["status"] = "SOURCE_READ_ERROR"
        report["failure"] = "A source file could not be read; local paths are omitted from this report."
    finally:
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        report["runtime"] = {
            "elapsed_seconds": round(time.perf_counter() - started, 3),
            "peak_python_managed_bytes": peak,
            "memory_measurement_limit": "Python allocations only; native GDAL/Rasterio memory is not included.",
        }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--granule-id", required=True, help="Exact OPERA_L3_DIST-ALERT-HLS granule identifier, without a layer suffix.")
    parser.add_argument("--metadata", type=Path, help="Matching .cmr.json file; defaults to <directory>/<granule-id>.cmr.json.")
    parser.add_argument("--use-provisional-geta-research-rectangle", action="store_true", required=True,
                        help="Explicitly use the provisional WGS84 research rectangle, not an official boundary.")
    parser.add_argument("--max-candidates", type=int, default=1000)
    args = parser.parse_args(argv)
    report = build_report(
        args.directory,
        args.granule_id,
        metadata_path=args.metadata,
        use_provisional_area=args.use_provisional_geta_research_rectangle,
        max_candidates=args.max_candidates,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"].startswith("VALID_SOURCE_") or report["status"] == "VALID_GRANULE_NO_AREA_INTERSECTION" else 2


if __name__ == "__main__":
    sys.exit(main())
