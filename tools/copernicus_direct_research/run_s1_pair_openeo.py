"""One-time, owner-approved, bounded Sentinel-1 backscatter research comparison.

This is not a feed, detector, official boundary, or public alert publisher.
It uses CDSE openEO for radiometric calibration, writes only the small derived
research crop under LOCALAPPDATA, and requires the owner to approve the live
credit estimate before starting the processing job.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import openeo
import rasterio
from openeo import collection_property
from openeo.rest import OpenEoApiError


ENDPOINT = "https://openeo.dataspace.copernicus.eu"
AREA = {"west": 36.60, "south": -0.49, "east": 36.63, "north": -0.46, "crs": "EPSG:4326"}
START_DATE = "2026-12-01"
END_DATE = "2026-12-13"
RELATIVE_ORBIT = 152
OUTPUT_LIMIT_BYTES = 16 * 1024 * 1024
OUTPUT_DIR_NAME = "cdse-s1-pair-20261201-20261213"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _date_in_text(value: str) -> str | None:
    compact = re.sub(r"[^0-9]", "", value)
    matches = [date for date in ("20261201", "20261213") if date in compact]
    if len(matches) != 1:
        return None
    date = matches[0]
    return f"{date[:4]}-{date[4:6]}-{date[6:8]}"


def _polarization_in_text(value: str) -> str | None:
    match = re.search(r"(?<![A-Z0-9])(VV|VH)(?![A-Z0-9])", value.upper())
    return match.group(1) if match else None


def _finite_stats(values: np.ndarray) -> dict[str, float | int | None]:
    valid = np.isfinite(values)
    sample = values[valid]
    if sample.size == 0:
        return {"valid_pixels": 0, "valid_fraction": 0.0, "p10_db": None, "median_db": None, "p90_db": None}
    p10, median, p90 = np.percentile(sample, [10, 50, 90])
    return {
        "valid_pixels": int(sample.size),
        "valid_fraction": float(sample.size / values.size) if values.size else 0.0,
        "p10_db": float(p10),
        "median_db": float(median),
        "p90_db": float(p90),
    }


def _inspect_rasters(paths: list[Path]) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    dated_bands: dict[str, dict[str, list[dict[str, Any]]]] = {}
    unidentified_dates: list[str] = []

    for path in paths:
        with rasterio.open(path) as dataset:
            band_stats: list[dict[str, Any]] = []
            date = _date_in_text(path.name)
            if date is None:
                unidentified_dates.append(path.name)
            for band_index in range(1, dataset.count + 1):
                raw = dataset.read(band_index, masked=True, out_dtype="float32")
                values = np.asarray(raw.filled(np.nan), dtype=np.float32)
                description = dataset.descriptions[band_index - 1] or f"band_{band_index}"
                band_stats.append({"band": description, **_finite_stats(values)})
                polarization = _polarization_in_text(description)
                if polarization is None and dataset.count == 1:
                    polarization = _polarization_in_text(path.stem)
                label = polarization or (f"band_{band_index}" if dataset.count > 1 else "single_band_unidentified")
                if date:
                    dated_bands.setdefault(date, {}).setdefault(label, []).append({
                        "path": path.name,
                        "width": dataset.width,
                        "height": dataset.height,
                        "crs": dataset.crs,
                        "transform": dataset.transform,
                        "values": values,
                    })

            files.append({
                "file": path.name,
                "date_from_filename": date,
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
                "width": dataset.width,
                "height": dataset.height,
                "crs": str(dataset.crs) if dataset.crs else None,
                "transform": list(dataset.transform)[:6],
                "nodata": dataset.nodata,
                "bands": band_stats,
            })

    pair: dict[str, Any] = {"status": "not-comparable"}
    older = dated_bands.get(START_DATE)
    newer = dated_bands.get(END_DATE)
    if unidentified_dates:
        pair = {
            "status": "not-comparable",
            "reason": "At least one output filename did not identify its acquisition date; no date was inferred from folder order.",
            "unidentified_files": unidentified_dates,
        }
    elif set(dated_bands) != {START_DATE, END_DATE} or not older or not newer:
        pair = {
            "status": "not-comparable",
            "reason": "Expected output files for exactly the two requested acquisition dates.",
            "dates_found": sorted(dated_bands),
        }
    else:
        old_labels = set(older)
        new_labels = set(newer)
        if old_labels != new_labels or any(len(rows) != 1 for rows in [*older.values(), *newer.values()]):
            pair = {
                "status": "not-comparable",
                "reason": "Output bands were missing, duplicated, or could not be paired unambiguously across dates.",
                "bands_on_first_date": sorted(old_labels),
                "bands_on_second_date": sorted(new_labels),
            }
        else:
            deltas: list[dict[str, Any]] = []
            for label in sorted(old_labels):
                old = older[label][0]
                new = newer[label][0]
                grids_match = (
                    old["width"] == new["width"]
                    and old["height"] == new["height"]
                    and old["crs"] == new["crs"]
                    and old["transform"] == new["transform"]
                )
                if not grids_match:
                    pair = {
                        "status": "not-comparable",
                        "reason": f"The {label} outputs do not share an identical raster grid.",
                    }
                    break
                valid = np.isfinite(old["values"]) & np.isfinite(new["values"])
                change = new["values"][valid] - old["values"][valid]
                delta_stats = _finite_stats(change)
                delta_stats["valid_fraction"] = float(np.count_nonzero(valid) / valid.size) if valid.size else 0.0
                deltas.append({
                    "band": label,
                    "first_file": old["path"],
                    "second_file": new["path"],
                    **delta_stats,
                })
            else:
                pair = {
                    "status": "same-grid descriptive comparison",
                    "from": START_DATE,
                    "to": END_DATE,
                    "bands": deltas,
                    "interpretation": "Descriptive backscatter differences only; not a detector result, forest-change finding, or ground confirmation.",
                }

    return {"files": files, "pair_summary": pair}


def main() -> int:
    if sys.version_info[:2] != (3, 12):
        print("STOP: run this helper with Python 3.12.")
        return 2

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        print("STOP: Windows LOCALAPPDATA is unavailable; no output path was selected.")
        return 2

    output_dir = Path(local_app_data) / "ForestProof" / "Research" / OUTPUT_DIR_NAME
    if output_dir.exists():
        print("STOP: the research output folder already exists; it will not be overwritten.")
        print("Move or rename that folder locally before intentionally running this experiment again.")
        return 2

    print("ForestProof bounded Sentinel-1 pair study")
    print("Research rectangle only; not an official boundary or live monitoring area.")
    print(f"Dates: {START_DATE} and {END_DATE}; descending relative orbit {RELATIVE_ORBIT}; VV and VH.")
    print("Processing: calibrated sigma0-ellipsoid backscatter, version 3; small EPSG:3857 crop at 10 m.")
    print("Research limit: sigma0 is not terrain-flattened; CDSE documents the current noise_removal option as ignored.")
    print("Authentication uses a Copernicus browser device-code flow. The script does not request or save your password or refresh token.")
    print("The process graph is estimated before it can start; CDSE free-tier credits are limited and can change.")

    job = None
    stage = "connect"
    try:
        connection = openeo.connect(ENDPOINT).authenticate_oidc_device(store_refresh_token=False)
        stage = "build bounded process graph"
        cube = connection.load_collection(
            "SENTINEL1_GRD",
            spatial_extent=AREA,
            temporal_extent=[START_DATE, "2026-12-14"],
            bands=["VV", "VH"],
            properties=[
                collection_property("sat:relative_orbit") == RELATIVE_ORBIT,
                collection_property("sat:orbit_state") == "descending",
                collection_property("sar:instrument_mode") == "IW",
            ],
        )
        cube = cube.sar_backscatter(
            coefficient="sigma0-ellipsoid",
            options={"implementation_version": "3"},
        )
        cube = cube.apply(lambda value: 10 * value.log(base=10))
        cube = cube.resample_spatial(projection=3857, resolution=10)

        stage = "create non-running estimate job"
        job = cube.create_job(
            out_format="GTiff",
            title="ForestProof bounded S1 pair study 2026-12-01 to 2026-12-13",
            description=(
                "One-time research-only, 10 m sigma0-ellipsoid comparison over a provisional rectangle; "
                "descending relative orbit 152, VV/VH. Not a live feed or alert."
            ),
        )
        stage = "estimate processing cost"
        estimate = job.estimate()
        print("\nCDSE estimate (job has not started):")
        print(estimate)
        print("\nOnly type RUN if you accept the displayed estimate and want this one-time job to consume account quota.")
        if input("Type RUN to start, or press Enter to cancel: ").strip() != "RUN":
            job.delete()
            print("CANCELLED: the unstarted estimate job was deleted; no processing ran.")
            return 0

        stage = "run one-time bounded processing job"
        started = time.perf_counter()
        job.start()
        deadline = started + 45 * 60
        last_status = None
        while time.perf_counter() < deadline:
            status = job.status()
            if status != last_status:
                print(f"Processing status: {status}")
                last_status = status
            if status in {"finished", "error", "canceled"}:
                break
            time.sleep(10)
        elapsed_seconds = time.perf_counter() - started
        if job.status() != "finished":
            final_status = job.status()
            if final_status in {"queued", "running"}:
                try:
                    job.stop()
                    print("Processing exceeded the 45-minute wait limit; a stop was requested.")
                except Exception:
                    print("Processing exceeded the 45-minute wait limit; check its status in the CDSE openEO dashboard.")
            print(f"PROCESSING DID NOT FINISH: status={final_status}; job ID={job.job_id}.")
            return 1

        stage = "check bounded output metadata"
        results = job.get_results()
        result_metadata = results.get_metadata()
        assets = result_metadata.get("assets", {})
        sizes = [asset.get("file:size") for asset in assets.values()]
        if not assets or any(not isinstance(size, int) or size < 0 for size in sizes):
            print(f"STOP: result assets lack verifiable byte sizes; job ID={job.job_id}; no result was downloaded.")
            return 1
        declared_total = sum(sizes)
        if declared_total > OUTPUT_LIMIT_BYTES:
            print(f"STOP: derived output is {declared_total} bytes, above the {OUTPUT_LIMIT_BYTES}-byte cap; no result was downloaded.")
            return 1

        stage = "download bounded result locally"
        output_dir.mkdir(parents=True, exist_ok=False)
        results.download_files(str(output_dir))
        rasters = sorted(path for path in output_dir.rglob("*") if path.suffix.lower() in {".tif", ".tiff"})
        downloaded_total = sum(path.stat().st_size for path in rasters)
        if not rasters or downloaded_total > OUTPUT_LIMIT_BYTES:
            print(f"STOP: downloaded outputs did not satisfy the local {OUTPUT_LIMIT_BYTES}-byte cap; files remain only in the local research folder.")
            return 1

        stage = "summarize local calibrated outputs"
        raster_summary = _inspect_rasters(rasters)
        report = {
            "study": "ForestProof bounded CDSE Sentinel-1 research pair",
            "research_only": True,
            "area_bbox_wgs84": [AREA["west"], AREA["south"], AREA["east"], AREA["north"]],
            "collection": "SENTINEL1_GRD",
            "catalog_items": [
                "S1C_IW_GRDH_1SDV_20261201T031917_20261201T031942_010575_015269_8294_COG",
                "S1C_IW_GRDH_1SDV_20261213T031916_20261213T031941_010750_015841_AF8C_COG",
            ],
            "dates_requested": [START_DATE, END_DATE],
            "relative_orbit": RELATIVE_ORBIT,
            "orbit_state": "descending",
            "bands_requested": ["VV", "VH"],
            "backscatter": "sigma0-ellipsoid, implementation version 3, converted to dB",
            "output_projection": "EPSG:3857",
            "output_resolution_m": 10,
            "job_id": job.job_id,
            "elapsed_seconds": round(elapsed_seconds, 2),
            "declared_result_bytes": declared_total,
            "downloaded_raster_bytes": downloaded_total,
            **raster_summary,
            "limits": [
                "This is not a forest mask, change detector, independently documented change/control validation, or ground confirmation.",
                "No source imagery or credentials are retained by this script; only the small derived output is stored locally.",
                "The CDSE job/result may remain in the account workspace under CDSE retention rules until the owner deletes it or it expires.",
                "A new pass pair is not a live feed, a cadence guarantee, or permission to publish an alert.",
            ],
        }
        manifest_path = output_dir / "research-summary.json"
        manifest_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print("\nPAIR PROCESS COMPLETE: local summary and bounded calibrated GeoTIFF outputs are ready.")
        print(f"Local research folder: {output_dir}")
        print(f"Summary: {manifest_path.name}")
        print(f"Downloaded raster bytes: {downloaded_total}; processing seconds: {elapsed_seconds:.2f}.")
        print("No account password or refresh token was saved. The CDSE job/result remains subject to its workspace retention policy.")
        print("This remains a research comparison, not an alert, verified change, or live feed.")
        return 0
    except Exception as exc:  # Deliberately suppress URLs, response bodies, and auth internals.
        if job is not None:
            try:
                if job.status() == "created":
                    job.delete()
            except Exception:
                pass
        if isinstance(exc, OpenEoApiError):
            print(
                f"STUDY DID NOT COMPLETE at stage '{stage}': {type(exc).__name__}; "
                f"HTTP {exc.http_status_code}; API code={exc.code}; "
                f"reference={exc.id or 'not provided'}; response details were withheld."
            )
        else:
            print(f"STUDY DID NOT COMPLETE at stage '{stage}': {type(exc).__name__}; sensitive request details were withheld.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
