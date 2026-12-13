import os
import shutil
import struct
import tempfile
import unittest
import zlib

from lesslag.anvil import RegionFile, discover_regions, parse_region_coords
from lesslag.demo import build_demo_world
from lesslag.nbt import dumps_nbt
from lesslag.players import find_players
from lesslag.report import write_html, write_json, write_png_minimap
from lesslag.scanner import scan_world


class TestAnvil(unittest.TestCase):
    def test_parse_coords(self):
        self.assertEqual(parse_region_coords("r.0.0.mca"), (0, 0))
        self.assertEqual(parse_region_coords("r.-1.2.mca"), (-1, 2))
        self.assertIsNone(parse_region_coords("level.dat"))
        self.assertIsNone(parse_region_coords("r.x.y.mca"))

    def test_corrupt_region_never_crashes(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.0.0.mca")
            with open(p, "wb") as fh:
                fh.write(b"tiny")
            r = RegionFile(p)
            self.assertFalse(r.header_ok)
            self.assertEqual(list(r.iter_chunks()), [])
            # Garbage header + garbage chunk records.
            with open(p, "wb") as fh:
                fh.write(b"\xff" * 8192)
                fh.write(b"\xff" * 4096)
            r2 = RegionFile(p)
            for _ in r2.iter_chunks():  # must not raise
                pass

    def test_corrupt_chunk_skipped_others_scanned(self):
        with tempfile.TemporaryDirectory() as d:
            world = build_demo_world(os.path.join(d, "world"))
            # Corrupt the first chunk record's compression byte area by
            # truncating the file mid-way through chunk data.
            rp = os.path.join(world, "region", "r.0.0.mca")
            with open(rp, "r+b") as fh:
                fh.seek(8192 + 10)
                fh.write(b"\x00\x01\x02\x03")
            result = scan_world(world)
            self.assertGreaterEqual(result.chunks_scanned, 3)
            # At least the uncorrupted chunks still produced findings.
            self.assertGreater(len(result.scores), 0)


class TestEndToEnd(unittest.TestCase):
    def test_demo_world_scan(self):
        with tempfile.TemporaryDirectory() as d:
            world = build_demo_world(os.path.join(d, "world"))
            players = find_players(world)
            self.assertEqual(len(players), 1)
            self.assertEqual(players[0]["name"], "DemoPlayer")
            result = scan_world(world, players=players)
            self.assertEqual(result.chunks_scanned, 4)
            top = result.sorted_scores()[0]
            self.assertEqual((top.chunk_x, top.chunk_z), (0, 0))
            self.assertEqual(top.verdict, "likely base")
            self.assertTrue(any(s.is_hidden_bedrock for s in result.scores))
            self.assertTrue(any(s.is_stash for s in result.scores))
            # Reports write cleanly.
            html_path = os.path.join(d, "r.html")
            json_path = os.path.join(d, "r.json")
            png_path = os.path.join(d, "r.png")
            write_html(result, html_path)
            write_json(result, json_path)
            write_png_minimap(result, png_path)
            self.assertGreater(os.path.getsize(html_path), 1000)
            self.assertGreater(os.path.getsize(json_path), 100)
            self.assertGreater(os.path.getsize(png_path), 50)
            with open(png_path, "rb") as fh:
                self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")

    def test_missing_world_is_graceful(self):
        result = scan_world("/nonexistent/path/xyz")
        self.assertEqual(result.chunks_scanned, 0)
        self.assertTrue(result.errors)
        self.assertEqual(find_players("/nonexistent/path/xyz"), [])

    def test_empty_folder_is_graceful(self):
        with tempfile.TemporaryDirectory() as d:
            result = scan_world(d)
            self.assertEqual(result.chunks_scanned, 0)
            self.assertTrue(result.errors)

    def test_min_score_filter_and_fast_mode(self):
        with tempfile.TemporaryDirectory() as d:
            world = build_demo_world(os.path.join(d, "world"))
            deep = scan_world(world, min_score=50)
            self.assertTrue(all(s.score >= 50 for s in deep.scores))
            fast = scan_world(world, fast=True)
            self.assertGreater(len(fast.scores), 0)

    def test_nether_and_end_dimensions_discovered(self):
        with tempfile.TemporaryDirectory() as d:
            world = build_demo_world(os.path.join(d, "world"))
            shutil.copy(os.path.join(world, "region", "r.0.0.mca"),
                        os.path.join(world, "region", "r.1.0.mca"))
            os.makedirs(os.path.join(world, "DIM-1", "region"))
            shutil.copy(os.path.join(world, "region", "r.0.0.mca"),
                        os.path.join(world, "DIM-1", "region", "r.0.0.mca"))
            regions = discover_regions(world)
            dims = {r.dimension for r in regions}
            self.assertIn("nether", dims)
            self.assertIn("overworld", dims)


if __name__ == "__main__":
    unittest.main()


class TestNoiseDoesNotBuryRealBases(unittest.TestCase):
    def test_real_bases_rank_above_cave_noise(self):
        from lesslag.demo import _chunk, _section, _sign, _chest, _write_region
        with tempfile.TemporaryDirectory() as d:
            world = os.path.join(d, "world")
            os.makedirs(os.path.join(world, "region"))
            chunks = {}
            for cx in range(6):
                for cz in range(6):
                    chunks[(cx, cz)] = _chunk(
                        cx, cz, [_section(4, ["stone", "torch", "coal_ore", "lava"],
                                          [3300, 60, 150, 20])], [])
            chunks[(20, 20)] = _chunk(
                20, 20, [_section(4, ["stone", "chest", "furnace", "wheat",
                                      "farmland", "oak_planks"],
                                  [4000, 2, 2, 12, 12, 40])],
                [_sign(-620, 66, -620, "home")])
            chunks[(40, 40)] = _chunk(
                40, 40, [_section(-4, ["deepslate", "chest"], [4090, 1])],
                [_chest(-1280, -60, -1280)])
            _write_region(os.path.join(world, "region", "r.0.0.mca"), chunks)
            result = scan_world(world)
            top = result.sorted_scores()
            self.assertEqual((top[0].chunk_x, top[0].chunk_z), (20, 20))
            self.assertEqual((top[1].chunk_x, top[1].chunk_z), (40, 40))
            self.assertEqual(top[0].verdict, "likely base")
            # Every remaining finding is genuine evidence, not cave noise.
            for s in top[2:]:
                self.assertNotIn(s.verdict, ("likely base", "possible base"))

    def test_fast_scan_survives_a_noisy_world(self):
        from lesslag.demo import _chunk, _section, _write_region
        with tempfile.TemporaryDirectory() as d:
            world = os.path.join(d, "world")
            os.makedirs(os.path.join(world, "region"))
            chunks = {}
            for cx in range(4):
                for cz in range(4):
                    chunks[(cx, cz)] = _chunk(
                        cx, cz, [_section(4, ["stone", "torch", "coal_ore"],
                                          [3300, 60, 150])], [])
            _write_region(os.path.join(world, "region", "r.0.0.mca"), chunks)
            result = scan_world(world, fast=True)
            self.assertEqual(result.chunks_scanned, 16)
            self.assertFalse(result.errors)
