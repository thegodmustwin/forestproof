"""Offline research: bounded aggregate NASA DIST-HLS V1 layer cross-check.

No alerts, claims of forest loss or individual pixel locations are produced.
All inputs must belong to the same local granule and the provisional research
rectangle is not an official boundary.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from datetime import date, timedelta
import hashlib
import json
import math
from pathlib import Path
import re
import warnings
from getpass import GetPassWarning, getpass

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform, transform_geom
from rasterio.windows import Window, from_bounds
from rasterio.windows import transform as window_transform
def _box_polygon(bounds, segments=32):
    """Densify WGS84 rectangle edges for reprojection; no boundary is implied."""
    try:
        west, south, east, north = (float(x) for x in bounds)
    except (TypeError, ValueError):
        raise ValueError("Four finite WGS84 bounds are required") from None
    if (not all(math.isfinite(x) for x in (west, south, east, north))
            or not (-180 <= west < east <= 180 and -90 <= south < north <= 90)
            or east - west > 1 or north - south > 1):
        raise ValueError("WGS84 bounds must be ordered and no larger than one degree")
    points = []
    for a, b in (((west, south), (east, south)), ((east, south), (east, north)),
                 ((east, north), (west, north)), ((west, north), (west, south))):
        points.extend([(a[0] + (b[0] - a[0]) * i / segments,
                        a[1] + (b[1] - a[1]) * i / segments)
                       for i in range(segments)])
    points.append(points[0])
    return {"type": "Polygon", "coordinates": [points]}

LAYERS = {
    'status': ('VEG-DIST-STATUS', 'uint8', 255),
    'first_date': ('VEG-DIST-DATE', 'int16', -1),
    'last_date': ('VEG-LAST-DATE', 'int16', -1),
    'mask': ('DATA-MASK', 'uint8', 255),
    'fmask': ('Fmask', 'uint8', 255),
}
EPOCH = date(2020, 12, 31)
DIST_GRANULE = re.compile(
    r'OPERA_L3_DIST-ALERT-HLS_(T\d{2}[A-Z]{3})_(\d{8}T\d{6})Z_'
    r'\d{8}T\d{6}Z_(L8|L9|S2A|S2B|S2C)_30_v1'
)
FMASK_BITS = {
    'cloud': 1, 'adjacent_to_cloud_or_shadow': 2, 'cloud_shadow': 3,
    'snow_or_ice': 4, 'water': 5,
}
AEROSOL_LEVEL_NAMES = {
    0: 'climatology', 1: 'low', 2: 'medium', 3: 'high',
}


def _sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _counts(values):
    keys, counts = np.unique(values, return_counts=True)
    return {str(int(k)): int(v) for k, v in zip(keys, counts)}


def _span(values):
    positive = values[values > 0]
    if not positive.size:
        return None
    return {'earliest': (EPOCH + timedelta(days=int(positive.min()))).isoformat(),
            'latest': (EPOCH + timedelta(days=int(positive.max()))).isoformat(),
            'pixels_with_date': int(positive.size)}


def _aerosol_level_name(fmask_value):
    """Decode HLS Fmask v2.0 AOT bits 6-7 into the user-guide level."""
    code = (int(fmask_value) >> 6) & 0b11
    return AEROSOL_LEVEL_NAMES[code]


def _fmask_summary(values, missing, acquisition_day):
    qa = values['fmask']
    present = ~missing['fmask']
    flags = {name: (qa & (1 << bit)) != 0 for name, bit in FMASK_BITS.items()}
    aot = qa >> 6
    screened = present & ((qa & 0b00111110) == 0) & (aot != 3)
    result = {
        'present_count': int(present.sum()),
        'flag_counts_nonexclusive': {name: int((present & flag).sum()) for name, flag in flags.items()},
        'aerosol_level_counts': _counts(aot[present]),
        'aerosol_level_code_meaning': {str(code): name for code, name in AEROSOL_LEVEL_NAMES.items()},
        'aerosol_level_counts_by_name': {
            name: int((present & (aot == code)).sum())
            for code, name in AEROSOL_LEVEL_NAMES.items()
        },
        'passes_conservative_hls_screen_count': int(screened.sum()),
    }
    if 'mask' in values:
        comparable = present & ~missing['mask']
        result['hls_and_dist_mask_present_count'] = int(comparable.sum())
        result['screen_pass_by_dist_mask_code'] = _counts(values['mask'][comparable & screened])
    if 'last_date' in values:
        comparable = present & ~missing['last_date']
        date_matched = comparable & (values['last_date'] == acquisition_day)
        result['hls_and_last_assessed_present_count'] = int(comparable.sum())
        result['last_assessed_on_acquisition_count'] = int(date_matched.sum())
        result['last_assessed_on_acquisition_and_screen_pass_count'] = int((date_matched & screened).sum())
    return result


def _private_point(point, bounds):
    if not isinstance(point, (tuple, list)) or len(point) != 2:
        raise ValueError('A private longitude, latitude pair is required')
    if any(isinstance(value, bool) for value in point):
        raise ValueError('The private sample point must contain two finite coordinates')
    try:
        lon, lat = (float(value) for value in point)
    except (TypeError, ValueError):
        raise ValueError('The private sample point must contain two finite coordinates') from None
    west, south, east, north = bounds
    if (not math.isfinite(lon) or not math.isfinite(lat)
            or not -180 <= lon <= 180 or not -90 <= lat <= 90
            or not west <= lon <= east or not south <= lat <= north):
        raise ValueError('The private sample point must be inside the supplied research rectangle')
    return lon, lat


def analyze(paths, bounds, *, point=None):
    paths = {name: Path(paths[name]) for name in LAYERS if paths.get(name) is not None}
    if 'status' not in paths or len(paths.keys() - {'fmask'}) < 2:
        raise ValueError('Status plus at least one additional DIST layer required')
    prefix = None
    for name in paths:
        if name == 'fmask':
            continue
        suffix, _, _ = LAYERS[name]
        expected = '_' + suffix + '.tif'
        path = paths[name]
        if not path.is_file() or not path.name.endswith(expected):
            raise ValueError('Input layer missing or filename suffix invalid')
        this_prefix = path.name[:-len(expected)]
        if prefix is None:
            prefix = this_prefix
        if this_prefix != prefix:
            raise ValueError('Layers do not belong to the same granule')
    match = DIST_GRANULE.fullmatch(prefix)
    if not match:
        raise ValueError('Unexpected OPERA granule name')
    tile, sensing, satellite = match.groups()
    acquisition = date(int(sensing[:4]), int(sensing[4:6]), int(sensing[6:8]))
    if 'fmask' in paths:
        product = 'L30' if satellite.startswith('L') else 'S30'
        doy = (acquisition - date(acquisition.year, 1, 1)).days + 1
        expected = f'HLS.{product}.{tile}.{acquisition.year:04d}{doy:03d}T{sensing[9:]}.v2.0.Fmask.tif'
        if not paths['fmask'].is_file() or paths['fmask'].name != expected:
            raise ValueError('Fmask filename must match the HLS tile, sensing time, and product')
    max_day = (acquisition - EPOCH).days
    with ExitStack() as stack:
        datasets = {name: stack.enter_context(rasterio.open(path)) for name, path in paths.items()}
        base = datasets['status']
        if base.crs is None or base.transform.b != 0 or base.transform.d != 0:
            raise ValueError('Missing CRS or unsupported rotated raster')
        for name, ds in datasets.items():
            if (ds.count != 1 or ds.dtypes != (LAYERS[name][1],) or ds.crs != base.crs
                    or ds.transform != base.transform or ds.width != base.width or ds.height != base.height):
                raise ValueError('Layer grids or data types do not match')
        wgs84_rectangle = _box_polygon(bounds)
        point_coordinates = _private_point(point, bounds) if point is not None else None
        geom = transform_geom('EPSG:4326', base.crs, wgs84_rectangle)
        xs, ys = zip(*geom['coordinates'][0])
        raw = from_bounds(min(xs), min(ys), max(xs), max(ys), base.transform)
        col0, row0 = max(0, math.floor(raw.col_off)), max(0, math.floor(raw.row_off))
        col1 = min(base.width, math.ceil(raw.col_off + raw.width))
        row1 = min(base.height, math.ceil(raw.row_off + raw.height))
        if col1 <= col0 or row1 <= row0:
            raise ValueError('Tile does not intersect the research rectangle')
        if (col1 - col0) * (row1 - row0) > 4_000_000:
            raise ValueError('Research window exceeds the pixel limit')
        window = Window(col0, row0, col1-col0, row1-row0)
        inside = geometry_mask([geom], out_shape=(int(window.height), int(window.width)),
                               transform=window_transform(window, base.transform), invert=True)
        arrays = {name: ds.read(1, window=window, masked=True) for name, ds in datasets.items()}
        if not inside.any():
            raise ValueError('No pixel centres in the intersection')
        values = {name: a.data[inside] for name, a in arrays.items()}
        missing = {name: np.ma.getmaskarray(a)[inside] | (values[name] == LAYERS[name][2])
                   for name, a in arrays.items()}
        for name in ('status', 'mask'):
            if name not in values:
                continue
            legal = set(range(9)) if name == 'status' else {0, 1, 2}
            if any(int(x) not in legal for x in np.unique(values[name][~missing[name]])):
                raise ValueError('Unexpected status or mask code')
        for name in ('first_date', 'last_date'):
            if name not in values:
                continue
            present = values[name][~missing[name]]
            if np.any(present < 0) or np.any(present > max_day) or (name == 'last_date' and np.any(present == 0)):
                raise ValueError('Date value falls outside product specification or acquisition date')
        valid_all = ~np.logical_or.reduce(list(missing.values()))
        result = {
            'granule': prefix, 'acquisition_date': acquisition.isoformat(),
            'file_sha256': {name: _sha(path) for name, path in paths.items()},
            'intersection_pixel_centres': int(inside.sum()),
            'layer_missing_counts': {name: int(mask.sum()) for name, mask in missing.items()},
            'status_counts_all': _counts(values['status'][~missing['status']]),
            'all_supplied_layers_present_count': int(valid_all.sum()),
            'caveats': ['One tile intersection of a user-supplied research rectangle, not an official boundary.',
                'Dates are source detection/last quality-assessed observation dates, not exact event dates.',
                'DATA-MASK is a scene processing mask, not complete cloud quality, forest cover, or historical quality.',
                'Vegetation disturbance status does not prove deforestation, illegality or ground conditions.',
                'This diagnostic does not establish field verification.'],
        }
        if 'fmask' in values:
            result['hls_fmask'] = _fmask_summary(values, missing, max_day)
            result['caveats'].append(
                'The HLS screen excludes cloud, adjacency, shadow, snow, water, and high aerosol. '
                'It is a research rule, not an implementation of OPERA processing eligibility.'
            )
        if 'mask' in values:
            paired = ~missing['status'] & ~missing['mask']
            result['land_water_processing_mask_counts'] = _counts(values['mask'][~missing['mask']])
            result['status_by_scene_mask_for_status_and_mask_present'] = {
                str(code): _counts(values['status'][paired & (values['mask'] == code)])
                for code in (0, 1, 2)
            }
            result['status_and_mask_present_count'] = int(paired.sum())
        if 'first_date' in values:
            paired = ~missing['status'] & ~missing['first_date']
            active = paired & (values['status'] > 0)
            result['status_and_first_date_present_count'] = int(paired.sum())
            result['disturbance_status_first_detection_span'] = _span(values['first_date'][active])
            result['first_detection_span_by_status'] = {
                str(code): _span(values['first_date'][active & (values['status'] == code)])
                for code in range(1, 9)
            }
            result['positive_status_with_no_initial_date_count'] = int((active & (values['first_date'] == 0)).sum())
        if 'last_date' in values:
            result['all_valid_last_assessed_span'] = _span(values['last_date'][~missing['last_date']])
        if 'first_date' in values and 'last_date' in values:
            comparable = ~missing['status'] & ~missing['first_date'] & ~missing['last_date']
            result['positive_status_last_before_first_count'] = int((comparable & (values['status'] > 0) & (values['first_date'] > 0) & (values['last_date'] < values['first_date'])).sum())
        if point is not None:
            lon, lat = point_coordinates
            point_x, point_y = transform('EPSG:4326', base.crs, [lon], [lat])
            point_row, point_col = base.index(point_x[0], point_y[0])
            local_row, local_col = point_row - row0, point_col - col0
            if not (0 <= local_row < int(window.height) and 0 <= local_col < int(window.width)):
                raise ValueError('The private sample point is not covered by this granule')
            if not inside[local_row, local_col]:
                raise ValueError('The private sample point resolves to a cell outside the selected research rectangle')
            pixel = {}
            fields = {
                'status': 'status_code', 'first_date': 'first_detection_date',
                'last_date': 'last_assessed_date', 'mask': 'data_mask_code',
                'fmask': 'hls_fmask_code',
            }
            for name, array in arrays.items():
                value = array.data[local_row, local_col]
                absent = bool(np.ma.getmaskarray(array)[local_row, local_col]) or value == LAYERS[name][2]
                if absent:
                    pixel[fields[name]] = None
                elif name in ('first_date', 'last_date'):
                    day = int(value)
                    pixel[fields[name]] = (EPOCH + timedelta(days=day)).isoformat() if day > 0 else None
                else:
                    pixel[fields[name]] = int(value)
            if 'fmask' in arrays:
                fmask_value = pixel['hls_fmask_code']
                pixel['hls_fmask_aerosol_level'] = (
                    _aerosol_level_name(fmask_value) if fmask_value is not None else None
                )
            result['private_sample_pixel'] = {
                'tile': tile,
                'acquisition_date': acquisition.isoformat(),
                'values': pixel,
                'method': 'The supplied coordinate was mapped to its containing raster cell; the coordinate and pixel indices are omitted.',
                'caveat': 'Source codes and dates describe this granule only. They do not prove a ground event, cause, legality, or current field condition.',
            }
        return result


def main():
    parser = argparse.ArgumentParser(description='Bounded local synthetic/research-only NASA layer inspection')
    for name in LAYERS:
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=name == 'status')
    parser.add_argument('--bounds', type=float, nargs=4, required=True,
                        metavar=('WEST', 'SOUTH', 'EAST', 'NORTH'))
    parser.add_argument('--private-point', action='store_true',
                        help='Prompt without echo for one longitude, latitude pair; the output omits the coordinate and pixel indices')
    args = parser.parse_args()
    paths = {name: getattr(args, name) for name in LAYERS}
    try:
        point = None
        if args.private_point:
            with warnings.catch_warnings():
                warnings.simplefilter('error', GetPassWarning)
                raw_point = getpass('Private sample point — longitude, latitude (hidden): ').strip()
            parts = raw_point.replace(',', ' ').split()
            if len(parts) != 2:
                raise ValueError('Enter two numbers: longitude, latitude')
            point = (float(parts[0]), float(parts[1]))
        print(json.dumps(analyze(paths, args.bounds, point=point), indent=2))
    except GetPassWarning:
        print('Inspection did not complete: private input was not hidden')
        return 1
    except (OSError, ValueError, rasterio.errors.RasterioError) as exc:
        print('Inspection did not complete:', type(exc).__name__)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

