"""Tests for the viewer-only BAG1 -> BAG2 14-character (costumes A and B) pipeline."""
from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from tools.move_viewer import app, bag1_roster, bank_source, model_codec, slot_map
from tools.move_viewer.pose import animlib
from tools.workflow.project_config import load_config, require_paths

ROOT = Path(__file__).resolve().parents[3]


class TestBag1ViewerRoster(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(repo_root=ROOT)
        cls.disc_dir, cls.viewer_work = require_paths(
            cls.config, ("inputs.bag1_usa_extraction", "paths.move_viewer_work")
        )

    def test_roster_has_14_characters_and_14_app_entries(self) -> None:
        self.assertEqual(len(bag1_roster.BAG1_ROSTER), 14)
        self.assertEqual(len(app.BAG1_CHARACTERS), 14)

    def test_derive_bag1_slot_map_matches_known_references_and_all_28(self) -> None:
        known_prefixes = {
            "HEAT": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 255, 13, 14, 15, 16, 17, 18],
            "FRIE": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 255, 255, 13, 14, 15, 16, 17, 18],
            "STRI": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 255, 13, 14, 15, 255, 16, 17, 18],
            "GAS_": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 255, 12, 13, 14, 15, 16, 17, 18],
        }
        for spec in bag1_roster.BAG1_ROSTER:
            for cos, folder, num in (("a", "PLAYER1E", 1), ("b", "PLAYER3E", 3)):
                dbi = bank_source._members(
                    (self.disc_dir / f"{folder}/P_{spec.prefix}A{num}.DFS").read_bytes()
                )[3]
                derived = slot_map.derive_bag1_slot_map(dbi, costume=0 if cos == "a" else 1)
                self.assertEqual(len(derived), 30)
                self.assertEqual(derived[0], 0)
                if cos == "a" and spec.prefix in known_prefixes:
                    ref = known_prefixes[spec.prefix]
                    self.assertEqual(derived[: len(ref)], ref, f"mismatch for {spec.slug}")

    def test_all_28_prepared_packages_load_in_bag2_format(self) -> None:
        for spec in bag1_roster.BAG1_ROSTER:
            for cos in bag1_roster.COSTUMES:
                pkg = bank_source.bag1_viewer_source(self.viewer_work, spec.slug, cos)
                self.assertIsNotNone(pkg, f"missing prepared package for {spec.slug}:{cos}")
                assert pkg is not None
                mdl = model_codec.parse_model(pkg.model_data)
                self.assertGreater(len(mdl.nodes), 10)
                anims = animlib.anim_list(pkg.bank)
                self.assertEqual(len(anims), 101, f"{spec.slug}:{cos} should have 101 BAG2 slots")
                self.assertGreater(len(pkg.texture_data), 0)
                for tim in pkg.texture_data:
                    img = model_codec.parse_tim(tim)
                    self.assertGreater(img.pixels.shape[0], 0)
                    self.assertGreater(img.pixels.shape[1], 0)

        for _cid, _display, key in app.BAG1_CHARACTERS:
            src = app.bag1_character_source(key)
            self.assertIsNotNone(src, f"missing app BAG1 source for {key}")
            assert src is not None
            self.assertEqual(len(animlib.anim_list(src.bank)), 101)

    def test_hiro_uses_bag2_char_id_8(self) -> None:
        hiro_rows = [row for row in app.BAG1_CHARACTERS if row[2] == "hiro"]
        self.assertEqual(len(hiro_rows), 1)
        self.assertEqual(hiro_rows[0][0], 8)

    def test_available_costumes_for_bag1_and_bag2(self) -> None:
        b1_opts = app.available_costumes({"bag1_folder": "frida", "character": "FRIDA (BAG1)"})
        self.assertEqual(
            [v for _, v in b1_opts],
            [("usa", "a"), ("usa", "b"), ("jp", "a"), ("jp", "b")],
        )
        b2_opts = app.available_costumes({"character": "HEAT"})
        self.assertIn(("jp", "a"), [v for _, v in b2_opts])
        self.assertIn(("jp", "b"), [v for _, v in b2_opts])

    def test_choreography_handles_fever_bounds_and_bag2_folder_aliases(self) -> None:
        # Fever slot within prepared BAG1 Fever bank returns valid bank + local_slot
        bank, local_slot = app.bag1_choreography_bank_for_move("frida:b", "Fever", 101)
        self.assertIsNotNone(bank)
        self.assertEqual(local_slot, 0)
        # Duet fallback for gas_o:b / robo_z resolves bi_o / robo_z_gold stock choreography
        for key in ("gas_o:b", "robo_z", "robo_z:b"):
            duet_bank, duet_local = app.bag1_choreography_bank_for_move(key, "Duet end", 126)
            self.assertIsNotNone(duet_bank, f"missing Duet fallback for {key}")
            self.assertEqual(duet_local, 0)

    def test_generate_mod_refuses_viewer_only_bag1_source(self) -> None:
        real_src = bank_source.bag1_viewer_source(self.viewer_work, "hamm", "a")
        self.assertIsNotNone(real_src)
        assert real_src is not None
        self.assertTrue(real_src.viewer_only)
        fake_cross = SimpleNamespace(source=real_src, target=real_src)
        with self.assertRaises(ValueError):
            app.generate_mod(Path("dummy.bin"), [(0, 0)], cross=fake_cross)
        viewer_bank = self.viewer_work / "bag1_characters" / "hamm" / "a" / "motions_bag2.bin"
        with self.assertRaises(ValueError):
            app.generate_mod(viewer_bank, [(0, 0)], cross=None)


if __name__ == "__main__":
    unittest.main()
