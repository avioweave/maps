"""Tests for the collection tools (standard library only). Run: python3 -m unittest discover -s tools -p "test_*.py"
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_index  # noqa: E402
import pmtiles_meta as P  # noqa: E402
import validate as V  # noqa: E402


def any_archive():
    for d, _, fs in os.walk(os.path.join(V.ROOT, "cells")):
        for f in fs:
            if f.endswith(".pmtiles"):
                return os.path.relpath(os.path.join(d, f), V.ROOT).replace(os.sep, "/")
    return None


class Tools(unittest.TestCase):
    def test_tileid_roundtrip_known_values(self):
        self.assertEqual(P.tileid_to_zxy(0), (0, 0, 0))
        self.assertEqual([P.tileid_to_zxy(i) for i in range(1, 5)], [(1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)])

    def test_cell_bounds(self):
        w, s, e, n = V.tile_lonlat_bounds(11, 579, 783)
        self.assertAlmostEqual(w, -78.2226562, places=6)
        self.assertTrue(s < 38.9 < n)

    def test_repo_archives_validate(self):
        rel = any_archive()
        if not rel:
            self.skipTest("no archives yet")
        self.assertEqual(V.check(rel), [])

    def test_wrong_path_and_forbidden_layers_are_rejected(self):
        rel = any_archive()
        if not rel:
            self.skipTest("no archives yet")
        data = open(os.path.join(V.ROOT, rel), "rb").read()
        z, x, y = [int(v.lstrip("z")) for v in rel.split("/")[1:4]]
        moved = f"cells/z{z}/{x + 1}/{y}/material.pmtiles"
        errs = V.check(moved, data)
        self.assertTrue(any("does not match the path" in e for e in errs), errs)
        self.assertTrue(any("photo/aerial" in e for e in V.check(f"cells/z{z}/{x}/{y}/aerial.pmtiles", data)))
        self.assertTrue(any("path must be" in e for e in V.check("cells/foo.pmtiles", data)))
        self.assertTrue(any("over the" in e for e in V.check(rel, data + b"\0" * (V.MAX_BYTES + 1))))

    def test_index_is_deterministic(self):
        self.assertEqual(build_index.build(), build_index.build())


if __name__ == "__main__":
    unittest.main()
