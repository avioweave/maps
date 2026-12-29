# Contributing cells

Cells from anywhere are welcome. Each pull request adds or replaces archives under `cells/`; CI checks them.

## 1. Build cells for your area

You need Python 3.11+ and avioweave-terrain (0.6.0 or newer).

```sh
git clone https://github.com/avioweave/terrain && cd terrain
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp configs/us-va-warren-county.region.json configs/<your-region>.region.json
```

Edit the copy: `id` (e.g. `us-pa-adams-county`), `name`, `boundary` (a US county's Census GEOID, or
`{"geojson": "path/to/boundary.geojson"}` for any area), `area_km2`, and the `pyramid.areas` that should get the
finest zoom (an airport, a town center; keep them small). Then:

```sh
AVT_CACHE=/somewhere/with/space .venv/bin/python -m avt.region all configs/<your-region>.region.json /path/to/avioweave-maps --workers 4
```

The run is resumable (rerun the same command after an interruption) and never stores aerial photos: imagery is read
in small pieces, classified in memory and thrown away. A county takes roughly an hour on a home connection and needs
well under 1 GB of cache. Today the classifier is tuned for USDA NAIP, i.e. the United States; other imagery sources
are welcome as avioweave-terrain changes.

## 2. Check and index

```sh
cd /path/to/avioweave-maps
python3 tools/validate.py        # every archive: path, metadata, licenses, size, privacy
python3 tools/build_index.py     # regenerate index.json (never edit it by hand)
```

Commit the `cells/...` archives you added or changed **and** the regenerated `index.json`. If someone else's merge
changes `index.json` first, just rerun `build_index.py` after rebasing; it is generated, so it never needs a manual
merge.

## What CI checks (tools/validate.py)

- The archive sits at its own cell path: `cells/z11/<x>/<y>/<layer>.pmtiles` (tiles z11-z17) or
  `cells/z7/<x>/<y>/<layer>.pmtiles` (tiles z7-z10), and every tile inside belongs to that cell.
- PMTiles v3 metadata: `map_format` (`avioweave-map-package`) and `format_version`, `format` = tile format (`png` /
  `pbf`), layer name matching the file name, cell z/x/y, bounds and SW corner matching the path, zoom range, generator
  name and version, sources (each with a license), attribution, license.
- Allowed layers only: `material` (indexed PNG), and the reserved vector layers `roads`, `markings`, `rail` (MVT).
  New layers are proposed in docs/FORMAT.md first.
- **Privacy:** no photo, aerial, ortho or tint layers; material tiles must be indexed (class) PNGs, never RGB images.
- **Licenses:** anything built from OpenStreetMap must be `ODbL-1.0` and credit "OpenStreetMap contributors". Only
  use inputs whose license allows redistribution (public domain, ODbL, CC BY with credit).
- Size: at most 25 MB per file (GitHub's hard limit is 100 MB; small cells load faster).
- `index.json` matches the archives (`validate.py --index`).

## Replacing or updating a cell

Write the new archive to the same path. Its metadata carries the new generator version and build date, and the
index entry's sha256 changes, which is how clients and caches notice. Say in the pull request why it changed (new
imagery year, classifier fix, larger area).

**Border cells** (a cell that already has another area's data): build from a region that covers both areas (merge the
two boundaries), otherwise your archive replaces the other side with "no data". The `region` field in the index makes
this visible in review.

## Licensing of contributions

By contributing cells you agree they are published under the ODbL 1.0 (see DATA-LICENSE.md). Code contributions are
MIT.
