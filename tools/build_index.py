#!/usr/bin/env python3
"""Generate index.json from the cell archives present (contributors never edit index.json by hand).

usage: python3 tools/build_index.py          (writes index.json at the repo root)

index.json lists every archive (path, layer, cell id + bounds + SW corner, zoom range, bytes, sha256, generator,
build date, region), plus per-region and per-layer summaries. The output is deterministic (sorted, no wall-clock
timestamp), so two pull requests touching different cells both regenerate the same index after merging.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pmtiles_meta as P  # noqa: E402
from validate import CELL_ZOOMS, FORMAT, PATH_RE, ROOT  # noqa: E402


def build():
    archives, legend = [], None
    for d, _, fs in os.walk(os.path.join(ROOT, "cells")):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/")
            m = PATH_RE.match(rel)
            if not m:
                continue
            data = open(os.path.join(ROOT, rel), "rb").read()
            h = P.header(data)
            md = P.metadata(data, h)
            cell = md.get("cell", {})
            gen = md.get("generator", {})
            archives.append({
                "path": rel, "layer": m[4], "kind": "overview" if int(m[1]) < max(CELL_ZOOMS) else "cell",
                "cell": {"z": int(m[1]), "x": int(m[2]), "y": int(m[3])},
                "name": cell.get("name"), "bounds_wgs84": cell.get("bounds_wgs84"), "sw_corner": cell.get("sw_corner"),
                "zoom_range": md.get("zoom_range") or [h["min_zoom"], h["max_zoom"]],
                "tiles": h["addressed_tiles"], "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                "format_version": md.get("format_version"), "layer_version": md.get("layer_version"),
                "generator": f"{gen.get('name', '?')} {gen.get('version', '?')}" + (f" ({gen['commit'][:7]})" if gen.get("commit") else ""),
                "built_utc": md.get("built_utc"), "region": (md.get("region") or {}).get("id"),
                "license": md.get("license"), "attribution": md.get("attribution"),
            })
            if m[4] == "material" and md.get("legend") and legend is None:
                legend = md["legend"]
    archives.sort(key=lambda a: (a["cell"]["z"], a["cell"]["x"], a["cell"]["y"], a["layer"]))
    regions, layers = {}, {}
    for a in archives:
        r = regions.setdefault(a["region"] or "unknown", {"archives": 0, "bytes": 0, "cells": set(), "layers": set(),
                                                         "built_utc": "", "generators": set()})
        r["archives"] += 1
        r["bytes"] += a["bytes"]
        r["layers"].add(a["layer"])
        r["generators"].add(a["generator"])
        r["built_utc"] = max(r["built_utc"], a["built_utc"] or "")
        if a["kind"] == "cell":
            r["cells"].add(f"{a['cell']['z']}/{a['cell']['x']}/{a['cell']['y']}")
        L = layers.setdefault(a["layer"], {"archives": 0, "bytes": 0})
        L["archives"] += 1
        L["bytes"] += a["bytes"]
    for r in regions.values():
        r["cells"] = len(r["cells"])
        r["layers"] = sorted(r["layers"])
        r["generators"] = sorted(r["generators"])
    sizes = sorted(a["bytes"] for a in archives if a["kind"] == "cell")
    out = {
        "map_format": FORMAT, "format_version": 1,
        "generated_by": "tools/build_index.py (do not edit by hand)",
        "url_pattern": "cells/z{cell_z}/{x}/{y}/{layer}.pmtiles",
        "cell_zoom": max(CELL_ZOOMS), "overview_cell_zoom": min(CELL_ZOOMS),
        "cell_zoom_ranges": {str(k): list(v) for k, v in sorted(CELL_ZOOMS.items())},
        "layers": {k: {**v, **({"legend": legend} if k == "material" and legend else {})} for k, v in sorted(layers.items())},
        "regions": dict(sorted(regions.items())),
        "totals": {"archives": len(archives), "bytes": sum(a["bytes"] for a in archives),
                   "cell_archive_bytes": {"min": sizes[0] if sizes else 0, "median": sizes[len(sizes) // 2] if sizes else 0,
                                          "max": sizes[-1] if sizes else 0}},
        "archives": archives,
    }
    return json.loads(json.dumps(out))


def main():
    out = build()
    with open(os.path.join(ROOT, "index.json"), "w") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print(f"index.json: {out['totals']['archives']} archives, {out['totals']['bytes']} bytes")


if __name__ == "__main__":
    main()
