#!/usr/bin/env python3
"""Validate cell archives (run by CI on every pull request; Python standard library only).

usage: python3 tools/validate.py [paths...]      (default: every archive under cells/)
       python3 tools/validate.py --index          (also check index.json is up to date)

Checks, per archive (docs/FORMAT.md + CONTRIBUTING.md):
  - path is cells/z<cz>/<x>/<y>/<layer>.pmtiles with cz in CELL_ZOOMS and a known layer name
  - PMTiles v3, tile type matches the layer, size <= MAX_BYTES
  - metadata: format/format_version, layer, cell {z,x,y,bounds_wgs84,sw_corner} matching the path,
    zoom_range, generator name+version, sources (each with a license), attribution, license
  - every tile is inside the cell (an ancestor-or-self of the cell tile at the cell zoom) and within the zoom range
    allowed for that cell zoom
  - privacy: no photo / aerial imagery layers; material tiles must be 8-bit indexed PNGs (classes, not pictures)
  - license: archives built from OpenStreetMap must say ODbL-1.0 and credit "OpenStreetMap contributors"
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pmtiles_meta as P  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMAT, FORMAT_VERSIONS = "avioweave-map-package", (1,)
CELL_ZOOMS = {11: (11, 17), 7: (7, 10)}          # cell zoom -> (min, max) tile zoom inside its archives
MAX_BYTES = 25 * 1000 * 1000                      # GitHub rejects files over 100 MB; keep cells far below
# allowed layers: tile type and whether tiles must be indexed (class) PNGs. Vector layers are MVT tiles.
LAYERS = {
    "material": {"tile_type": "png", "indexed_png": True},
    "roads": {"tile_type": "mvt"},
    "markings": {"tile_type": "mvt"},
    "rail": {"tile_type": "mvt"},
}
FORBIDDEN_LAYER_WORDS = ("photo", "aerial", "ortho", "imagery", "naip", "satellite", "tint", "rgb")
PATH_RE = re.compile(r"^cells/z(\d+)/(\d+)/(\d+)/([a-z][a-z0-9_-]*)\.pmtiles$")


def tile_lonlat_bounds(z, x, y):
    n = 2 ** z
    lat = lambda yy: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / n))))  # noqa: E731
    return [x / n * 360 - 180, lat(y + 1), (x + 1) / n * 360 - 180, lat(y)]


def check(rel, data=None):
    errs = []
    m = PATH_RE.match(rel)
    if not m:
        return [f"{rel}: path must be cells/z<cell zoom>/<x>/<y>/<layer>.pmtiles"]
    cz, cx, cy, layer = int(m[1]), int(m[2]), int(m[3]), m[4]
    if cz not in CELL_ZOOMS:
        errs.append(f"{rel}: cell zoom z{cz} not allowed (use {sorted(CELL_ZOOMS)})")
    if any(w in layer for w in FORBIDDEN_LAYER_WORDS):
        errs.append(f"{rel}: layer '{layer}' looks like imagery; photo/aerial layers are not accepted (privacy)")
    elif layer not in LAYERS:
        errs.append(f"{rel}: unknown layer '{layer}' (allowed: {sorted(LAYERS)}; propose new layers in docs/FORMAT.md first)")
    if not (0 <= cx < 2 ** cz and 0 <= cy < 2 ** cz):
        errs.append(f"{rel}: x/y outside zoom {cz}")
    path = os.path.join(ROOT, rel)
    if data is None:
        size = os.path.getsize(path)
        if size > MAX_BYTES:
            return errs + [f"{rel}: {size} bytes is over the {MAX_BYTES} byte cap"]
        data = open(path, "rb").read()
    if len(data) > MAX_BYTES:
        errs.append(f"{rel}: {len(data)} bytes is over the {MAX_BYTES} byte cap")
    try:
        h = P.header(data)
        md = P.metadata(data, h)
    except Exception as ex:  # noqa: BLE001
        return errs + [f"{rel}: not a readable PMTiles v3 archive ({ex})"]
    spec = LAYERS.get(layer, {})
    if spec and h["tile_type"] != spec["tile_type"]:
        errs.append(f"{rel}: tile type {h['tile_type']} but layer '{layer}' needs {spec['tile_type']}")
    # released convention (avioweave-terrain 0.3.0 rail, 0.4.0 roads): "format" = tile format, "map_format" = package id
    legacy_rail = layer == "rail" and "map_format" not in md and md.get("format") == "pbf"
    if not legacy_rail and md.get("map_format") != FORMAT:
        errs.append(f"{rel}: metadata map_format must be {FORMAT!r}")
    if md.get("format_version") not in FORMAT_VERSIONS:
        errs.append(f"{rel}: metadata format_version must be one of {FORMAT_VERSIONS}")
    want_fmt = {"png": "png", "mvt": "pbf"}.get(spec.get("tile_type")) if spec else None
    if want_fmt and md.get("format") != want_fmt:
        errs.append(f"{rel}: metadata format (tile format) must be {want_fmt!r} for layer '{layer}'")
    if md.get("layer") != layer:
        errs.append(f"{rel}: metadata layer {md.get('layer')!r} does not match the file name")
    cell = md.get("cell") or {}
    if (cell.get("z"), cell.get("x"), cell.get("y")) != (cz, cx, cy):
        errs.append(f"{rel}: metadata cell {cell.get('z')}/{cell.get('x')}/{cell.get('y')} does not match the path")
    want = tile_lonlat_bounds(cz, cx, cy)
    got = cell.get("bounds_wgs84") or []
    if len(got) != 4 or any(abs(a - b) > 1e-5 for a, b in zip(got, want)):
        errs.append(f"{rel}: metadata cell.bounds_wgs84 {got} != cell bounds {[round(v, 6) for v in want]}")
    sw = cell.get("sw_corner") or []
    if len(sw) != 2 or abs(sw[0] - want[1]) > 1e-5 or abs(sw[1] - want[0]) > 1e-5:
        errs.append(f"{rel}: metadata cell.sw_corner must be [lat, lon] of the SW corner")
    gen = md.get("generator") or {}
    if not gen.get("name") or not gen.get("version"):
        errs.append(f"{rel}: metadata generator needs name and version")
    srcs = md.get("sources") or []
    if not srcs or any(not s.get("name") or not s.get("license") for s in srcs):
        errs.append(f"{rel}: metadata sources must list every input with a name and a license")
    if not md.get("attribution") or not md.get("license"):
        errs.append(f"{rel}: metadata needs attribution and license")
    if any("openstreetmap" in (s.get("name", "") + s.get("license", "")).lower() for s in srcs):
        if "odbl" not in str(md.get("license", "")).lower():
            errs.append(f"{rel}: built from OpenStreetMap, so license must be ODbL-1.0")
        if "openstreetmap contributors" not in str(md.get("attribution", "")).lower():
            errs.append(f"{rel}: built from OpenStreetMap, so attribution must credit 'OpenStreetMap contributors'")
    if layer == "material" and not md.get("legend"):
        errs.append(f"{rel}: material archives must carry the class legend in metadata")
    zmin, zmax = CELL_ZOOMS.get(cz, (cz, cz))
    nbad = 0
    first_png = None
    for tid, off, ln in P.tile_entries(data, h):
        z, x, y = P.tileid_to_zxy(tid)
        if not (zmin <= z <= zmax) or (x >> (z - cz), y >> (z - cz)) != (cx, cy):
            nbad += 1
        elif first_png is None:
            first_png = data[h["data_offset"] + off:h["data_offset"] + off + ln]
    if nbad:
        errs.append(f"{rel}: {nbad} tiles outside the cell or outside zooms {zmin}-{zmax}")
    if spec.get("indexed_png") and first_png is not None:
        # IHDR: bytes 24 = bit depth, 25 = color type (3 = indexed). Photos would be RGB (2) or RGBA (6).
        if first_png[:8] != b"\x89PNG\r\n\x1a\n" or first_png[25] != 3:
            errs.append(f"{rel}: material tiles must be indexed PNGs (class ids), not RGB images")
    return errs


def main(argv):
    want_index = "--index" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        paths = []
        for d, _, fs in os.walk(os.path.join(ROOT, "cells")):
            paths += [os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/") for f in fs]
    errs = []
    for rel in sorted(paths):
        rel = os.path.relpath(os.path.join(ROOT, rel), ROOT).replace(os.sep, "/") if os.path.isabs(rel) else rel
        if not rel.startswith("cells/"):
            continue
        if not os.path.exists(os.path.join(ROOT, rel)):
            continue                      # deleted in this change: fine
        if not rel.endswith(".pmtiles"):
            errs.append(f"{rel}: only .pmtiles archives belong under cells/")
            continue
        errs += check(rel)
    if want_index:
        import build_index
        fresh = build_index.build()
        cur = json.load(open(os.path.join(ROOT, "index.json"))) if os.path.exists(os.path.join(ROOT, "index.json")) else None
        if cur != fresh:
            errs.append("index.json is out of date: run python3 tools/build_index.py (CI regenerates it on merge)")
    for e in errs:
        print("ERROR", e)
    print(f"{len(paths)} paths checked, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
