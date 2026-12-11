import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/bag1import"))
import build_stage_package as bsp


class TestShortyStagePackage(unittest.TestCase):
    def test_build_shorty_stage_clean(self):
        data, report = bsp.build_from_project(ROOT, "shorty")
        self.assertEqual(report["profile"], "shorty")
        self.assertEqual(report["unmapped_calls"], [])
        self.assertGreater(report["bytes"], 300000)
        self.assertEqual(report["relocations"]["jal"], 133)
        self.assertEqual(report["relocations"]["pairs"], 339)
        self.assertEqual(report["relocations"]["data"], 0)
        self.assertEqual(data[:4], b"DFS_")
        self.assertIn(b"B1ST", data)
        entries = bsp.dfs_entries(data)
        self.assertEqual(len(entries), 17)
        source_entries = bsp.dfs_entries((ROOT / "_work/bag1jp_disc_full/STAGE/ST_SYOW.DFS").read_bytes())
        for idx in range(2, 15):
            self.assertEqual(entries[idx], source_entries[idx], f"TIM m[{idx}] mismatch")

    def test_shorty_thumbnail_distinct(self):
        p_dir = ROOT / "mods-src/bag2jp.feature.bag1-content/1.0.0/popup_assets"
        s_png = p_dir / "shorty_bag1.png"
        f_png = p_dir / "frida_bag1.png"
        self.assertTrue(s_png.is_file())
        self.assertNotEqual(
            hashlib.sha256(s_png.read_bytes()).hexdigest(),
            hashlib.sha256(f_png.read_bytes()).hexdigest(),
        )


if __name__ == "__main__":
    unittest.main()
