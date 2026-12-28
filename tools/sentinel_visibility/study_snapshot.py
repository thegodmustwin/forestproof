"""One dated Geta study. No network or raster dependency in the HTTP reader."""
from __future__ import annotations

import base64
from datetime import date, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import tempfile
import zlib

SCHEMA = "forestproof.geta-study.v1"
AREA = "Geta research area, Kenya"
GRID = "T36MZE"
METHOD = "scl-456-centres-west-south-inclusive-v1"
AREA_VERSION = "geta-research-window-v1"
CREDIT = "Contains modified Copernicus Sentinel data [2026]"
DAYS = ("2026-12-13", "2026-12-18", "2026-12-20")
WIDTH, HEIGHT = 167, 166
N = WIDTH * HEIGHT
RGB = (335, 333)
# One extra 10 m column/row in the image. Neither has an included 20 m centre.
FRAME = {"width": WIDTH, "height": HEIGHT, "image": list(RGB), "step": 2,
         "origin": [0, 0], "grid": GRID, "area": AREA_VERSION}
REQUIRED = ("area", "images", "masks", "counts", "citation", "retention")
H = re.compile("[0-9a-f]{64}")
MAX_PAGE = 1000000


def require(condition, why="Invalid study"):
    if not condition:
        raise ValueError(why)


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(obj):
    return digest(canonical(obj))


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), "Duplicate field")
    return obj


def read(path, limit=MAX_PAGE):
    require(not path.is_symlink())
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    require(len(raw) <= limit, "Size limit")
    return raw


def load(path, limit=MAX_PAGE):
    return json.loads(read(path, limit), object_pairs_hook=unique)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), "Unexpected fields")


def utc(value):
    t = datetime.fromisoformat(value)
    require(t.utcoffset() == timedelta(0))
    return t


def encode(data):
    return base64.b64encode(data).decode("ascii")


def decode(s):
    raw = base64.b64decode(s, validate=True)
    require(encode(raw) == s)
    return raw


def pack(bits):
    require(len(bits) == N)
    return encode(int("".join("1" if b else "0" for b in bits), 2).to_bytes((N+7)//8, "big"))


def unpack(s):
    b = decode(s)
    n = int.from_bytes(b, "big")
    require(len(b) == (N+7)//8 and n.bit_length() <= N)
    return n


def png(pixels):
    """Lossless native RGB, metadata-free. Only three known PNG chunks allowed."""
    w, h = RGB
    require(len(pixels) == w*h*3)
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + pixels[i:i+3*w] for i in range(0, len(pixels), 3*w))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w,h,8,2,0,0,0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def check_png(raw):
    require(57 < len(raw) <= 340000)
    n = int.from_bytes(raw[33:37], "big")
    require(len(raw) == 57 + n)
    reader = zlib.decompressobj()
    stride = RGB[0]*3 + 1
    rows = reader.decompress(raw[41:41+n], RGB[1]*stride+1)
    require(reader.eof and len(rows) == RGB[1]*stride and not reader.unused_data)
    pixels = b"".join(rows[i+1:i+stride] for i in range(0, len(rows), stride))
    require(any(pixels) and raw == png(pixels), "Unexpected PNG content")


def observation_id(row):
    return identity({"record": {k:v for k,v in row.items() if k != "revision"},
                     "frame": FRAME, "method": METHOD})


def snapshot(rows):
    data = dict(schema=SCHEMA, area=AREA, frame=FRAME, method=METHOD, credit=CREDIT,
                as_of=DAYS[-1], observations=rows)
    validate(data)
    return data


def validate(data):
    fields(data, "schema area frame method credit as_of observations")
    require(data["schema"] == SCHEMA and data["area"] == AREA and data["method"] == METHOD
            and data["as_of"] == DAYS[-1] and data["credit"] == CREDIT
            and canonical(data["frame"]) == canonical(FRAME))
    rows = data["observations"]
    require(type(rows) is list and len(rows) == len(DAYS))
    for day, row in zip(DAYS, rows, strict=True):
        fields(row, "date scene acquisition mask usable image source revision")
        require(row["date"] == day and utc(row["acquisition"]).date().isoformat() == day)
        require(re.fullmatch(r"S2[ABC]_36MZE_" + day.replace("-", "") + r"_[0-9]+_L2A", row["scene"]))
        require(H.fullmatch(row["source"]) and row["revision"] == observation_id(row))
        require(type(row["usable"]) is int and unpack(row["mask"]).bit_count() == row["usable"])
        if row["image"] is not None:
            check_png(decode(row["image"]))
    require(len(canonical(data)) <= MAX_PAGE)


def score(dates, masks, anchor, region, span=7):
    """Missing denominator, no qualifying earlier pass, and zero overlap are distinct."""
    require(len(dates) == len(masks) and 0 <= anchor < len(dates))
    require(dates == sorted(set(dates)))
    if not region:
        return {"state": "empty"}
    when = date.fromisoformat(dates[anchor])
    candidates = [(int(region & masks[i] & masks[anchor]).bit_count(), i)
                  for i in range(anchor) if (when - date.fromisoformat(dates[i])).days <= span]
    if not candidates:
        return {"state": "no-prior"}
    count, i = max(candidates)
    return {"state": "ok" if count else "no-overlap", "count": count,
            "reference": dates[i], "total": region.bit_count()}


def last_seen(dates, masks, anchor, region, span):
    remaining, result = region, {}
    for i in range(anchor, -1, -1):
        if (date.fromisoformat(dates[anchor]) - date.fromisoformat(dates[i])).days <= span:
            result[dates[i]] = (remaining & masks[i]).bit_count()
            remaining &= ~masks[i]
    return {**result, "unseen": remaining.bit_count()}


def atomic(path, raw, *, immutable=False):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        if immutable:
            try:
                os.link(tmp, path)
            except FileExistsError:
                require(read(path, len(raw)) == raw, "Immutable version collision")
        else:
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def preserve(root, data):
    validate(data)
    version = identity(data)
    atomic(root / (version + ".json"), canonical(data), immutable=True)
    return version


def version_at(root, version):
    require(H.fullmatch(version))
    data = load(root / (version + ".json"))
    require(identity(data) == version)
    validate(data)
    return data


def authorize(root, version, now):
    """Operator-controlled allowlist independent of any snapshot or restored pointer."""
    policy = load(root / "rights.json", 65536)
    fields(policy, "schema label terms_sha256 decision valid_from expires versions")
    require(policy["schema"] == "forestproof.geta-rights.v1" and policy["label"] == AREA
            and H.fullmatch(policy["terms_sha256"]) and policy["decision"] == "approved"
            and utc(policy["valid_from"]) <= now < utc(policy["expires"]))
    require(type(policy["versions"]) is dict and H.fullmatch(version))
    grant = policy["versions"].get(version)
    fields(grant, "area images masks counts citation retention summary expires")
    require(all(grant[k] is True for k in REQUIRED) and type(grant["summary"]) is bool
            and now < utc(grant["expires"]))
    return grant["summary"]


def activate(root, version, now):
    version_at(root, version)
    authorize(root, version, now)
    atomic(root / "current.json", canonical({"version": version}))


def resolve(root, version, now):
    """Check rights on every request, even for a previously approved exact version."""
    if version is None:
        pointer = load(root / "current.json", 256)
        fields(pointer, "version")
        version = pointer["version"]
    share = authorize(root, version, now)
    data = version_at(root, version)
    return data, share
