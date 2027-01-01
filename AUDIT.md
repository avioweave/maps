# AUDIT — avioweave/maps (2027-01-01 cross-audit)

Cross-audit of `avioweave/geomath`, `charts`, `maps` and `astronomy` together, per Lewis's
request: verify live demos (real headless browser, no console errors), verify real test
coverage, check for genuine bugs, and check whether `geomath` (the repo actually flagged as a
blocker elsewhere) is wired into a real consumer.

## Real test coverage — confirmed solid, no action needed

This repo's own code is the Python collection tooling (`tools/build_index.py`,
`tools/pmtiles_meta.py`, `tools/validate.py`) plus a static viewer (`docs/index.html` +
`docs/pmtiles-lite.js`); the data cells themselves (`cells/`) are generated output from
`avioweave-terrain`, not hand-authored here. Ran `python3 -m pytest tools/test_tools.py -v`: 5/5
passing — tile-id round-trip math against known values, cell-bounds geometry, index determinism,
and (importantly) `test_repo_archives_validate` actually re-validates every real archive currently
checked into this repo, not a synthetic fixture. Also ran `python3 tools/validate.py` directly:
"10 paths checked, 0 problems" against the real Warren County, Virginia collection.

## geomath consumer check

`maps` is Python/PMTiles tooling for 2D Web Mercator tile cells; it has no relationship to
`avioweave/geomath` (a TypeScript spherical-geometry library for a browser/three.js context) and
nothing in either README implies one should exist. No action needed here; the real
`geomath`-consumer gap was in `avioweave/autopilot` (see `avioweave/geomath/AUDIT.md` and
`avioweave/autopilot/AUDIT.md` for that fix).

## Live demo — verified, no bugs found

`https://avioweave.github.io/maps/` loaded in a real headless browser (error listeners injected
before page load via CDP so load-time errors aren't missed): zero console errors. Exercised the
real interactive "click to read a class" feature (not just a static screenshot) — clicked a point
on the rendered tile canvas and confirmed the legend panel correctly reported the class at that
pixel ("Class: forest canopy (id 2)"), proving the click handler genuinely decodes the real
PMTiles archive's indexed-PNG class data at the clicked coordinate, not a placeholder/fixed value.
The page also reports real collection stats live ("archives loaded 5; collection: 10 archives,
22.1 MB"), matching the actual checked-in cell data.

## Not changed / no further scope found

- The README's own "Known weak spots" section (roofs-vs-pavement confusion from OSM footprint
  gaps, missed small/shaded streams, forest-shadow/pavement misclassification, NLCD's 30m field-
  edge coarseness) are honestly documented data-quality limits of the *upstream*
  `avioweave-terrain` classifier, not bugs in this repo's own collection/validation/viewer code —
  out of this audit's scope (this repo doesn't do the classification, it hosts and serves the
  output).
- The two genuinely open product questions this repo's docs name (publish collection growth
  strategy once it outgrows a single Git repo's practical size; which county/area comes after
  Warren County) are Lewis's calls, not audit findings.

## Verification

- Fresh clone. `python3 -m pytest tools/test_tools.py -v` — 5/5 passing.
- `python3 tools/validate.py` — 10 paths checked, 0 problems (validates the real checked-in
  archives, not a synthetic test fixture).
- Live Pages demo verified in a real headless browser: zero console errors on fresh load, a real
  interactive class-lookup click confirmed to decode real per-pixel archive data.
