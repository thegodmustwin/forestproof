"""Build one research study using retained local bytes. No network or activation."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import io
import itertools
import math
from pathlib import Path
import platform
import re
import warnings
import zlib

import numpy as np
import rasterio as rio
from rasterio.warp import transform, transform_bounds
from rasterio.windows import Window, from_bounds

from . import inspect_visibility as rolling
from . import study_snapshot as s
from .study_snapshot import DAYS, HEIGHT, WIDTH, GRID, RGB, digest, encode, identity, load, read, require, utc

EPSG = 32736
FOLDER = Path(__file__).parent


def match(row, item, colour):
    """Both assets must come from one STAC item for the same native product."""
    day, name = row["date"], row["item"]
    prop = item["properties"]
    code = name[:3]
    require(re.fullmatch(r"S2[ABC]_36MZE_" + day.replace("-", "") + r"_[0-9]+_L2A", name))
    require(item["id"] == name and item["collection"] == "sentinel-2-l2a"
            and prop["platform"] == "sentinel-2" + code[-1].lower()
            and prop["proj:epsg"] == EPSG and utc(prop["datetime"]) == utc(row["time"])
            and utc(row["time"]).date().isoformat() == day)
    product = prop["s2:product_uri"]
    take = prop["s2:datatake_id"]
    baseline = prop["s2:processing_baseline"]
    require(re.fullmatch(r"\d{2}\.\d{2}", baseline))
    m = re.fullmatch(code + "_MSIL2A_(" + day.replace("-", "") + r"T\d{6})_N"
                     + baseline.replace(".", "") + r"_R\d{3}_" + GRID + r"_\d{8}T\d{6}\.SAFE", product)
    require(m and re.fullmatch("G" + code + "_" + m[1] + r"_\d{6}_N" + re.escape(baseline), take))
    prefix = f"{rolling.ASSETS}/36/M/ZE/{day[:4]}/{day[5:7]}/{name}/"
    for obj, key, band, step in ((row, "scl", "SCL", 20), (colour, "visual", "TCI", 10)):
        if obj is None:
            continue
        asset = item["assets"][key]
        size = 109800 // step
        require(obj["date"] == day and obj["url"] == asset["href"] == prefix + band + ".tif"
                and re.fullmatch(r'"[a-f0-9]{32}(?:-\d+)?"', obj["etag"])
                and asset["gsd"] == step and asset["proj:shape"] == [size, size]
                and asset["proj:transform"] == [step, 0, 799980, 0, -step, 10000000])
        require(len(asset["raster:bands"]) == (1 if step == 20 else 3)
                and all(b["data_type"] == "uint8" and b["nodata"] == 0
                        and b["spatial_resolution"] == step for b in asset["raster:bands"]))
        if step == 10:
            require([b["name"] for b in asset["eo:bands"]] == ["B04", "B03", "B02"])
    return dict(provider="https://earth-search.aws.element84.com/v1", collection=item["collection"],
                item=name, platform=prop["platform"], acquisition=row["time"],
                datatake=take, baseline=baseline, product=product)


def geometry(src, step):
    bands = 3 if step == 10 else 1
    require(src.driver == "GTiff" and src.count == bands and src.dtypes == ("uint8",) * bands
            and src.crs.to_epsg() == EPSG and src.width == src.height == 109800 // step
            and list(src.transform)[:6] == [step, 0, 799980, 0, -step, 10000000])
    box = from_bounds(*transform_bounds("EPSG:4326", src.crs, *rolling.BOUNDS), transform=src.transform)
    w = Window.from_slices((math.floor(box.row_off), math.ceil(box.row_off + box.height)),
                           (math.floor(box.col_off), math.ceil(box.col_off + box.width)))
    extent = [w.col_off, w.row_off, w.width, w.height]
    require(extent == ([5043, 2547, 168, 167] if step == 20 else [10086, 5094, *RGB]))
    affine = list(src.window_transform(w))[:6]
    require(affine == [step, 0, 900840, 0, -step, 9949060])
    return w, dict(epsg=EPSG, metres=step, window=extent, transform=affine, resampling="none")


def classify(data):
    with rio.MemoryFile(data) as file, file.open(driver="GTiff") as src:
        w, geo = geometry(src, 20)
        classes = src.read(1, window=w)
        y, x = np.indices(classes.shape)
        east, north = src.window_transform(w) * (x.ravel() + .5, y.ravel() + .5)
        lon, lat = map(np.asarray, transform(src.crs, "EPSG:4326", east, north))
    a, b, c, d = rolling.BOUNDS
    inside = ((a <= lon) & (lon < c) & (b <= lat) & (lat < d)).reshape(x.shape)
    require(np.array_equal(inside, (x < WIDTH) & (y < HEIGHT)) and classes.max() <= 11)
    centres = classes[inside]
    return (s.pack((centres >= 4) & (centres <= 6)),
            dict(geometry=geo, reasons=encode(classes.tobytes()), footprint=encode(np.packbits(inside)),
                 valid=s.pack(centres != 0), rule=s.METHOD, bounds=rolling.BOUNDS,
                 area=s.AREA_VERSION, codebook="Sentinel-2 L2A SCL 0-11. 0 is no data."))


class Reader(io.RawIOBase):
    """Present only the retained ranges. A gap always fails the read."""
    def __init__(self, blocks, size):
        self.blocks = blocks
        self.size = size
        self.pos = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        require(self.pos >= 0)
        return self.pos

    def read(self, n=-1):
        end = self.size if n is None or n < 0 else min(self.size, self.pos + n)
        result = []
        for a, b, block in self.blocks:
            if a <= self.pos < b and self.pos < end:
                limit = min(end, b)
                result.append(block[self.pos-a:limit-a])
                self.pos = limit
        require(self.pos >= end, "Unretained range")
        return b"".join(result)

    def readinto(self, buf):
        raw = self.read(len(buf))
        buf[:len(raw)] = raw
        return len(raw)


def colour_image(obj, consume):
    blocks = []
    require(0 < len(obj["ranges"]) <= 64 and 0 < obj["total"] <= 2**31)
    for a, b, sha in sorted(obj["ranges"]):
        require(0 <= a < b <= obj["total"] and s.H.fullmatch(sha)
                and (not blocks or a >= blocks[-1][1]))
        blocks.append((a, b, consume(sha + ".part", b-a, sha)))
    require(sum(b-a for a, b, _ in blocks) == obj["transferred"])

    def opener(path, mode="rb", **kwargs):
        if str(path) != "/geta.tif" or mode not in ("r", "rb"):
            raise FileNotFoundError()
        return Reader(blocks, obj["total"])

    with rio.open("/geta.tif", driver="GTiff", opener=opener) as src:
        w, geo = geometry(src, 10)
        require((obj["w"], obj["h"]) == RGB and obj["dx"] == obj["dy"] == 0)
        pixels = src.read(window=w)
    # Compare with the handoff's GDAL-encoded PNG before stripping ancillary chunks.
    with warnings.catch_warnings(), rio.MemoryFile() as original:
        warnings.simplefilter("ignore", rio.errors.NotGeoreferencedWarning)
        with original.open(driver="PNG", width=RGB[0], height=RGB[1], count=3, dtype="uint8") as dst:
            dst.write(pixels)
        require(digest(original.read()) == obj["digest"], "Original PNG did not reproduce")
    return encode(s.png(pixels.transpose(1, 2, 0).tobytes())), geo


def replay(src):
    record = load(src / "records.json")
    catalogue = load(src / "catalog.json", 512*1024)
    rows, rgb = record["optical"]["rows"], record["rgb"]
    items = {item["id"]: item for item in catalogue["features"]}
    days = [row["date"] for row in rows]
    require(len(rows) == len(items) == len(catalogue["features"]) == 8
            and days == sorted(set(days)) and tuple(days[-3:]) == DAYS
            and [r["date"] for r in rgb] == list(DAYS))
    colours = {r["date"]: r for r in rgb}
    proofs, masks, results, clocks = [], [], [], {}
    used = 0

    def record_clock(filename):
        stamp = read(src / (filename + ".clock"), 64).decode().strip()
        clocks[filename] = utc(stamp).isoformat()

    def consume(filename, length, checksum):
        nonlocal used
        used += length
        require(0 < length and used <= 48 * 1024**2, "Replay budget exceeded")
        raw = read(src / filename, length)
        require(len(raw) == length and digest(raw) == checksum, "Source bytes changed")
        record_clock(filename)
        return raw

    record_clock("catalog.json")
    with rio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_NUM_THREADS="1",
                 GDAL_HTTP_MAX_RETRY="0", GDAL_GEOREF_SOURCES="INTERNAL"):
        for row in rows:
            colour = colours.get(row["date"])
            proof = match(row, items[row["item"]], colour)
            raw = consume(row["item"] + ".tif", row["bytes"], row["sha256"])
            mask, details = classify(raw)
            usable = s.unpack(mask).bit_count()
            require(usable == row["visible"])
            proof.update(scl=row, classification=details, mask=mask)
            proofs.append(proof)
            masks.append(s.unpack(mask))
            if colour:
                image, geo = colour_image(colour, consume)
                proof.update(tci=colour, colour_grid=geo)
                obs = dict(date=row["date"], scene=row["item"], acquisition=row["time"],
                           mask=mask, usable=usable, image=image, source=identity(proof))
                obs["revision"] = s.observation_id(obs)
                results.append(obs)
    region = (1 << s.N) - 1
    report = dict(days=days, bytes=used, counts=[m.bit_count() for m in masks],
                  overlaps=[(masks[a] & masks[b]).bit_count()
                            for a, b in itertools.combinations(range(len(days)), 2)],
                  choices=[s.score(days, masks, i, region) for i in range(1, len(days))],
                  last=s.last_seen(days, masks, 7, region, 7))
    return s.snapshot(results), proofs, clocks, report


def build(src, root):
    data, proofs, clocks, report = replay(src)
    version = s.preserve(root, data)
    versions = dict(python=platform.python_version(), numpy=np.__version__, rasterio=rio.__version__,
                    gdal=rio.__gdal_version__, proj=rio.__proj_version__, zlib=zlib.ZLIB_RUNTIME_VERSION)
    code = {name: digest((FOLDER / name).read_bytes()) for name in
            ("study_builder.py", "study_snapshot.py", "inspect_visibility.py")}
    receipt = dict(version=version, evidence=proofs, report=report, dependencies=versions, code=code,
                   catalog=identity(load(src / "catalog.json")), policy="private-research-only-v1")
    evidence = root / "private"
    s.atomic(evidence / (identity(receipt) + ".json"), s.canonical(receipt), immutable=True)
    delivery = dict(receipt=identity(receipt), replay_retrieval=clocks,
                    original_study_check=load(src / "records.json")["optical"]["checked"],
                    built=datetime.now(UTC).isoformat())
    s.atomic(evidence / (identity(delivery) + ".json"), s.canonical(delivery), immutable=True)
    return data, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    data, report = build(args.inputs, args.output)
    print("Offline replay complete", identity(data), report["counts"], report["last"])
    if args.preview:
        from .study_page import render
        s.atomic(args.preview, render(data, local=True).encode())


if __name__ == "__main__":
    main()
