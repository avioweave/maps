<a href="https://avioweave.github.io/"><img src="https://avioweave.github.io/brand/avioweave-icon-rounded.svg" width="32" height="32" alt="AvioWeave" align="left"></a>

# AvioWeave Maps

<img src="icon.svg" width="72" height="72" alt="icon" align="right">


[![AvioWeave Maps: Land cover by location. A glowing tiled map of green fields, forest, farmland and small towns along a winding blue river, one tile highlighted.](docs/social-preview-640.jpg)](docs/social-preview.jpg)

A world-wide, community-built collection of **ground material cells** for browser flight and driving sims: what the
ground is made of (grass, forest, fields, asphalt, concrete, water, gravel, ...) on a fixed Web Mercator grid,
without any aerial photos. Part of the AvioWeave family. The first consumer is
[AvioWeave Sim](https://github.com/avioweave/sim); the cells are made with
[avioweave-terrain](https://github.com/avioweave/terrain).

**First area: Warren County, Virginia** (Front Royal). Anyone can add an area with a pull request: see
[CONTRIBUTING.md](CONTRIBUTING.md).

**See the family together:** [AvioWeave Sim](https://github.com/avioweave/sim) is a browser sim where you drive
and fly a real county (Warren County, Virginia). Live demo: https://avioweave.github.io/sim/ (its ground is drawn
from these cells). All AvioWeave libraries: https://github.com/avioweave

**Viewer:** https://avioweave.github.io/maps/ (pan the cells in your browser; material classes only). The same site
serves every archive at `https://avioweave.github.io/maps/cells/...`, so a sim can use that as its base URL.

## How it is organized

Look up any place by its coordinates, with no table needed:

```
cells/z11/<x>/<y>/<layer>.pmtiles     detail cell (~15 km at 39 N), tiles z11-z17
cells/z7/<x>/<y>/<layer>.pmtiles      overview cell (~240 km), tiles z7-z10 for far views
index.json                            generated list of every archive (never edit by hand)
```

`<x>/<y>` is the Web Mercator (XYZ, OpenStreetMap-style) tile that contains the place at zoom 11 (or 7). Each file is
a [PMTiles v3](https://github.com/protomaps/PMTiles) archive holding one layer's 256 px tile pyramid for that cell.
Today the only layer here is `material` (8-bit indexed PNG: pixel value = class id); `rail` (avioweave-terrain
0.3.0) and `roads` / `markings` (0.4.0) are vector-tile layers on the same cells, not added here yet. Each archive's metadata has the cell bounds, its SW corner lat/lon and a readable name
such as `n38.823_w078.223__z11_579_783`, plus sources, licenses and the generator version. Full spec:
[docs/FORMAT.md](docs/FORMAT.md).

From lat/lon to a URL (JavaScript):

```js
const z = 11, n = 2 ** z, s = Math.sin(lat * Math.PI / 180);
const x = Math.floor((lon + 180) / 360 * n), y = Math.floor((0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n);
const url = `${base}cells/z${z}/${x}/${y}/material.pmtiles`;   // 404 = no data there yet: use the z7 overview
```

## How AvioWeave Sim uses it

The sim is given a base URL (its tile manifest's `maps.base`, or `?maps=<url>`). As you move it fetches the overview
cell, the cell you are in and the cells ahead along your direction of travel (farther ahead when faster or higher),
keeps them in the browser cache, and frees far ones. Each terrain tile is shaded per class with small procedural
detail (grass, tree crowns, field rows, asphalt grain); where no cell exists it keeps its own height and slope
shading. A missing tile inside a cell means "use the parent tile" (tiles that are all one class are left out).

## Warren County, Virginia

| | |
|---|---|
| cells | see `index.json` → `regions.us-va-warren-county` |
| resolution | z16 (~1.9 m) county-wide, z17 (~0.93 m) at Front Royal-Warren County Airport and downtown Front Royal |
| imagery | USDA NAIP 2025, 0.3 m, 4-band (read at its 0.6 m overview, classified, never stored or shipped) |
| regenerate | `AVT_CACHE=<scratch dir> python -m avt.region all configs/us-va-warren-county.region.json <this checkout> --workers 4` then `python3 tools/build_index.py` (avioweave-terrain 0.6.0 or newer) |

Known weak spots (from avioweave-terrain's pilot notes): roofs vs pavement come only from OpenStreetMap footprints;
small or shaded streams are missed; forest shadows sometimes read as gray pavement; field edges follow NLCD's 30 m
cells in places.

The archives were written by the avioweave-terrain cell writer at commit 2a71f97, before it was released; their
metadata says `avioweave-terrain 0.5.0 (2a71f97)`. That code shipped unchanged as avioweave-terrain 0.6.0 (0.5.0 went
out first with rail corrections), so the version in the metadata is the pre-release label, not the 0.5.0 release.

Preview images (material classes only): `docs/preview/`. To pan the cells yourself, open
https://avioweave.github.io/maps/ or serve this folder (`python3 -m http.server`) and open `http://localhost:8000/docs/`.

## Privacy

Material classes only. No photos, no color tint taken from photos, no addresses, no names. A building shows up only as
a roof class where OpenStreetMap already maps it. The validator rejects photo or aerial imagery layers.

## Data sources and credits

Each archive's metadata lists its exact sources, item ids, dates and licenses. For Warren County, Virginia:

| source | used for | license / terms |
|---|---|---|
| [USDA FSA NAIP](https://naip-usdaonline.hub.arcgis.com/) 2025, 0.3 m 4-band (via [Microsoft Planetary Computer](https://planetarycomputer.microsoft.com/dataset/naip)) | classified into ground classes; the imagery itself is never stored or shipped | public domain (US government work) |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | roads, buildings (roof class), parking, water, woods masks | ODbL 1.0, © OpenStreetMap contributors |
| [MRLC NLCD 2021](https://www.mrlc.gov/data) land cover | a weak forest and crop prior | public domain |
| [US Census TIGER](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html) county boundary | which tiles to build | public domain |

Virginia's VGIN layers (VBMP orthophotos, E911 road centerlines, building footprints) are **not** used in these cells:
VBMP photos can't be redistributed and the others aren't needed for classes. AvioWeave Terrain keeps a
per-source record of terms (what is used, what is not, and why): [docs/sources](https://github.com/avioweave/terrain/tree/main/docs/sources),
and the cell format is [docs/FORMAT.md](docs/FORMAT.md) (also in
[avioweave/terrain](https://github.com/avioweave/terrain/blob/main/docs/FORMAT.md)).

When you use or show the cells, credit: "© OpenStreetMap contributors; USDA FSA NAIP; MRLC NLCD".

## Licenses

- **Cells (data): ODbL 1.0.** They are derived from OpenStreetMap (roads, buildings, parking, water). Credit
  "© OpenStreetMap contributors" when you use or show them. See [DATA-LICENSE.md](DATA-LICENSE.md).
- The other inputs are public domain: USDA FSA NAIP imagery, MRLC NLCD 2021 land cover, US Census TIGER boundaries.
- **Code** (`tools/`, `index.html`, `docs/*.html`, `docs/*.js`): MIT, see [LICENSE](LICENSE).
- The AvioWeave name, icons (`docs/brand/`, the README icon) and social preview images (`docs/social-preview*.jpg`)
  are © Lewis Moten and follow the
  [AvioWeave trademark terms](https://github.com/avioweave/brand-kit/blob/main/TRADEMARKS.md), not the MIT license.

## Hosting limits (honest numbers)

Git hosts and static hosts have limits: GitHub rejects files over 100 MB (cells here stay under 25 MB, typically a
few MB), recommends repositories stay under a few GB, and GitHub Pages sites cap at about 1 GB. Warren County is a
few tens of MB, so hundreds of counties fit before that matters. If the collection outgrows a Git repository, the
archives move to release assets or another static host (any HTTPS server that serves files works, range requests
optional) with **the same paths**, and the repo keeps the tools, the index and the docs. Clients only need a base URL.
