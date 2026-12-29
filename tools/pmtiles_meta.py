"""Read a PMTiles v3 archive's header, metadata and tile ids with the Python standard library only (used by the
index builder and the PR validator, so CI needs no pip install)."""
import gzip
import json
import struct

TILE_TYPES = {0: "unknown", 1: "mvt", 2: "png", 3: "jpeg", 4: "webp", 5: "avif", 6: "mlt"}


def _decompress(b, kind):
    if kind in (0, 1):
        return b
    if kind == 2:
        return gzip.decompress(b)
    raise ValueError(f"unsupported PMTiles internal compression {kind}")


def header(data):
    if data[:7] != b"PMTiles" or data[7] != 3:
        raise ValueError("not a PMTiles v3 archive")
    q = struct.unpack_from("<11Q", data, 8)
    keys = ["root_offset", "root_length", "metadata_offset", "metadata_length", "leaf_offset", "leaf_length",
            "data_offset", "data_length", "addressed_tiles", "tile_entries", "tile_contents"]
    h = dict(zip(keys, q))
    h["clustered"], h["internal_compression"], h["tile_compression"], tt, h["min_zoom"], h["max_zoom"] = data[96:102]
    h["tile_type"] = TILE_TYPES.get(tt, "unknown")
    b = struct.unpack_from("<4i", data, 102)
    h["bounds"] = [v / 1e7 for v in b]
    return h


def metadata(data, h=None):
    h = h or header(data)
    raw = data[h["metadata_offset"]:h["metadata_offset"] + h["metadata_length"]]
    return json.loads(_decompress(raw, h["internal_compression"]) or b"{}")


def _varints(b):
    p = 0
    while p < len(b):
        v, shift = 0, 0
        while True:
            byte = b[p]
            p += 1
            v |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                break
        yield v


def _directory(b):
    it = _varints(b)
    n = next(it)
    ids, last = [], 0
    for _ in range(n):
        last += next(it)
        ids.append(last)
    runs = [next(it) for _ in range(n)]
    lens = [next(it) for _ in range(n)]
    offs = []
    for i in range(n):
        v = next(it)
        offs.append(offs[i - 1] + lens[i - 1] if v == 0 and i > 0 else v - 1)
    return list(zip(ids, runs, lens, offs))


def tile_entries(data, h=None):
    """Yield (tile_id, offset, length) for every addressed tile (run lengths expanded)."""
    h = h or header(data)

    def walk(off, ln, depth):
        if depth > 4:
            raise ValueError("PMTiles directory too deep")
        for tid, run, length, o in _directory(_decompress(data[off:off + ln], h["internal_compression"])):
            if run == 0:
                yield from walk(h["leaf_offset"] + o, length, depth + 1)
            else:
                for r in range(run):
                    yield tid + r, o, length
    yield from walk(h["root_offset"], h["root_length"], 0)


def tileid_to_zxy(tile_id):
    z = ((3 * tile_id + 1).bit_length() - 1) // 2
    acc = ((1 << (z * 2)) - 1) // 3
    pos = tile_id - acc
    x = y = 0
    s = 1
    n = 1 << z
    t = pos
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x += s * rx
        y += s * ry
        t //= 4
        s *= 2
    return z, x, y
