import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestShortyAssets(unittest.TestCase):
    def test_profile_and_dbi_spec_valid(self):
        profile = json.loads((ROOT / "tools/bag1import/profiles/shorty.json").read_text(encoding="utf-8"))
        self.assertEqual(profile["character"], "shorty")
        self.assertEqual(profile["target_character_id"], 5)
        self.assertEqual(profile["target_entries"]["packs_a"], [71, 72])
        self.assertEqual(profile["target_entries"]["models_a"], [107, 108])
        self.assertEqual(profile["target_entries"]["stage"], 208)
        self.assertEqual(profile["slot_map"]["shorty_normal"][13:16], [255, 255, 13])

        spec = json.loads((ROOT / profile["dbi_patch_spec"]).read_text(encoding="utf-8"))
        self.assertEqual(spec["target_slot"]["char_id"], 5)
        for v in ("a_p1", "a_p2", "b_p1", "b_p2"):
            self.assertIn(v, spec["variants"])

    def test_built_dfs_and_colombo_preserved(self):
        for region in ("usa", "jp"):
            out_dir = ROOT / f"_work/shorty/phase3/build/{region}"
            manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest), 9)
            for fname in (
                "entry_107_model_a_p1.dfs",
                "entry_108_model_a_p2.dfs",
                "entry_179_model_b_p1.dfs",
                "entry_180_model_b_p2.dfs",
            ):
                # Shorty model DFS must preserve Colombo (members 2 & 3 -> 4 total members)
                self.assertEqual(len(manifest[fname]["members"]), 4, f"{region}/{fname}")

    def test_payload_index_and_manifest_consistent(self):
        pkg = ROOT / "mods-src/bag2jp.feature.bag1-content/1.0.0"
        alt_sha = hashlib.sha256((pkg / "payload/bag1_alt.bin").read_bytes()).hexdigest()
        man = (pkg / "manifest.toml").read_text(encoding="utf-8")
        self.assertIn(f'sha256 = "{alt_sha}"', man)
        self.assertIn('id = "shorty_p1"', man)
        self.assertIn('id = "shorty_p2"', man)

        idx_h = (ROOT / "mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_alt_index.h").read_text(encoding="utf-8")
        self.assertIn(f"#define B1_ALT_CONTENT_TAG 0x{alt_sha[:8].upper()}u", idx_h)
        for entry in (31, 71, 72, 107, 108, 143, 144, 179, 180, 208):
            self.assertRegex(idx_h, rf"(?m)^\s*\{{{entry},\s*5,", f"Missing Shorty entry {entry}")

    def test_stage_profile_valid(self):
        st = json.loads((ROOT / "tools/bag1import/profiles/stages/shorty.json").read_text(encoding="utf-8"))
        self.assertEqual(st["stage_id"], 208)
        self.assertEqual(st["chart_id"], 5)
        self.assertEqual(st["callback_table_index"], 5)
        self.assertEqual(st["package"]["destination_layout"]["member_count"], 17)

    def test_ending_and_songs_wired(self):
        pkg = ROOT / "mods-src/bag2jp.feature.bag1-content/1.0.0"
        self.assertTrue((pkg / "ending_movies/SOTY_END.mpg").is_file())
        self.assertTrue((pkg / "bag1_music/shorty_game_japanese.flac").is_file())
        self.assertTrue((pkg / "bag1_music/shorty_game_international.flac").is_file())

        endings_c = (ROOT / "mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_endings.c").read_text(encoding="utf-8")
        self.assertIn('{5, {107,179}, "SOTY_END.mpg"}', endings_c)

        stage_c = (ROOT / "mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_stage.c").read_text(encoding="utf-8")
        self.assertIn("B1S_SHORTY_STAGE_ENTRY 208u", stage_c)
        self.assertIn('{B1S_SHORTY_STAGE_ID, 5, B1S_SHORTY_STAGE_ID, 149, "shorty_game"}', stage_c)
        self.assertIn("if (id == B1S_SHORTY_STAGE_ID && !b1s_is_shorty_bag1()) return NULL;", stage_c)
        self.assertIn("if (stage_id == B1S_SHORTY_STAGE_ID && !b1s_is_shorty_bag1())", stage_c)
        self.assertIn('profile->stage == B1S_SHORTY_STAGE_ID ? "bag1_shorty"', stage_c)


if __name__ == "__main__":
    unittest.main()
