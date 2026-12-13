import unittest

from lesslag.chunk import ChunkInfo, SignInfo, BlockEntityInfo, extract_chunk_info
from lesslag.demo import _chunk, _section, _sign, _chest
from lesslag.scanner import score_chunk


def _info(nbt, cx=0, cz=0, fast=False):
    return extract_chunk_info(nbt, cx, cz, fast=fast)


class TestChunkDecode(unittest.TestCase):
    def test_palette_counts(self):
        nbt = _chunk(0, 0, [_section(4, ["stone", "chest"], [4000, 96])], [])
        info = _info(nbt)
        self.assertEqual(info.block_counts["chest"], 96)
        self.assertEqual(info.block_counts["stone"], 4000)

    def test_fast_mode_palette_presence(self):
        nbt = _chunk(0, 0, [_section(4, ["stone", "chest", "wheat"], [4000, 50, 46])], [])
        info = _info(nbt, fast=True)
        self.assertIn("chest", info.palette_names)
        self.assertIn("wheat", info.palette_names)

    def test_sign_extraction_modern_and_legacy(self):
        nbt = _chunk(0, 0, [], [_sign(8, 66, 8, "hi there")])
        info = _info(nbt)
        self.assertEqual(len(info.signs), 1)
        self.assertIn("hi there", info.signs[0].text)
        legacy = {"DataVersion": 0, "Level": {
            "xPos": 5, "zPos": 6, "Sections": [],
            "TileEntities": [{"id": "Sign", "x": 1, "y": 2, "z": 3,
                              "Text1": "legacy", "Text2": "sign"}]}}
        info2 = extract_chunk_info(legacy, 5, 6)
        self.assertEqual(len(info2.signs), 1)
        self.assertIn("legacy", info2.signs[0].text)

    def test_garbage_nbt_never_crashes(self):
        for bad in (None, {}, {"sections": "nope"}, {"sections": [None, 42, {}]},
                    {"Level": {"Sections": [{"Y": "x"}]}}):
            info = extract_chunk_info(bad, 0, 0)
            self.assertIsInstance(info.block_counts, dict)


class TestScoring(unittest.TestCase):
    def test_base_scores_high(self):
        nbt = _chunk(0, 0,
                     [_section(4, ["stone", "chest", "furnace", "wheat",
                                    "farmland", "oak_planks", "torch"],
                               [4000, 4, 2, 30, 30, 20, 10])],
                     [_sign(8, 66, 8, "BASE"), _chest(9, 65, 8)])
        s = score_chunk(_info(nbt))
        self.assertGreaterEqual(s.score, 50)
        self.assertEqual(s.verdict, "likely base")
        self.assertTrue(any("BASE" in r for r in s.reasons))

    def test_empty_stone_scores_zero(self):
        nbt = _chunk(1, 0, [_section(4, ["stone", "dirt"], [4000, 96])], [])
        s = score_chunk(_info(nbt))
        self.assertEqual(s.score, 0)
        self.assertEqual(s.verdict, "nothing")

    def test_torches_alone_stay_low(self):
        nbt = _chunk(0, 0, [_section(4, ["stone", "torch"], [4080, 16])], [])
        s = score_chunk(_info(nbt))
        self.assertLess(s.score, 25)

    def test_stash_flag(self):
        nbt = _chunk(2, 0, [_section(4, ["stone", "chest"], [4090, 6])],
                     [_chest(40, 65, 8), _chest(41, 65, 8), _chest(42, 65, 8)])
        s = score_chunk(_info(nbt))
        self.assertTrue(s.is_stash)

    def test_bedrock_hidden_flag(self):
        nbt = _chunk(3, 0, [_section(-4, ["deepslate", "chest"], [4092, 4])],
                     [_chest(56, -50, 8)])
        s = score_chunk(_info(nbt))
        self.assertTrue(s.is_hidden_bedrock)
        self.assertTrue(any("bedrock" in r.lower() for r in s.reasons))

    def test_farm_cluster_bonus(self):
        nbt = _chunk(0, 0, [_section(4, ["stone", "wheat", "farmland"], [4000, 50, 46])], [])
        s = score_chunk(_info(nbt))
        self.assertGreaterEqual(s.farm_blocks, 10)
        self.assertIn("farm_cluster", s.categories)


if __name__ == "__main__":
    unittest.main()
