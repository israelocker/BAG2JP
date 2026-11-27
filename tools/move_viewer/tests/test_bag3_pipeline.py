"""Tests for the viewer-only BAG3 (PS2) -> BAG2 (PS1) pipeline (32 dancers, articulated + animated)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from types import SimpleNamespace

from tools.move_viewer import app, bag3_codec, bank_source, model_codec, pose, render_offline
from tools.workflow.project_config import load_config, require_paths

ROOT = Path(__file__).resolve().parents[3]


class TestBag3PilotPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = load_config(repo_root=ROOT)
        cls.bag3_work, cls.viewer_work = require_paths(
            cls.config, ("paths.bag3_work", "paths.move_viewer_work")
        )
        cls.tbreak_extracted = cls.bag3_work / "extracted" / "teams" / "break"
        cls.tbreak_converted = cls.viewer_work / "bag3_characters" / "break"

    def test_tbreak_pilot_decodes_all_4_dancers_with_full_geometry_and_textures(self) -> None:
        if not self.tbreak_extracted.is_dir():
            self.skipTest("BAG3 T_BREAK extraction not present under _work/bag3")
        for d_idx in range(4):
            d_dir = self.tbreak_extracted / f"dancer_{d_idx}"
            mdl = bag3_codec.parse_mdl((d_dir / "model.mdl").read_bytes())
            pom = bag3_codec.parse_pom((d_dir / "tex.pom").read_bytes())
            total_tris = sum(len(c.triangles) for c in mdl.chunks)
            self.assertGreater(len(mdl.bones), 60)
            self.assertGreater(total_tris, 1500, f"break/dancer_{d_idx} triangle count too low")
            self.assertEqual((pom.width, pom.height), (256, 768))
            self.assertGreaterEqual(len(pom.cluts), 6)
            anm_files = sorted((d_dir / "anims").glob("*.anm"))
            self.assertEqual(len(anm_files), 47)
            anm0 = bag3_codec.parse_anm(anm_files[0].read_bytes())
            self.assertGreater(anm0.frame_count, 0)
            self.assertGreater(len(anm0.tracks), 20)

    def test_tbreak_pilot_bag2_packages_parse_and_render_cleanly(self) -> None:
        if not self.tbreak_converted.is_dir():
            self.skipTest("BAG3 T_BREAK converted packages not present under _work/move-viewer")
        for d_idx in range(4):
            d_dir = self.tbreak_converted / f"dancer_{d_idx}"
            meta = json.loads((d_dir / "meta.json").read_text(encoding="utf-8"))
            self.assertTrue(meta.get("viewer_only"))
            mdl = model_codec.parse_model((d_dir / "model.bin").read_bytes())
            self.assertGreater(len(mdl.nodes), 10)
            texs = [model_codec.parse_tim((d_dir / f).read_bytes()) for f in meta["texture_files"]]
            self.assertEqual(len(texs), 3)
            dec = pose.decode_motion((d_dir / "motions_bag2.bin").read_bytes(), 71)
            mp = pose.sample_motion(dec, 0.0)
            mats = pose.pose_model(mdl, mp, meta["slot_map"])
            meshes = pose.world_meshes(mdl, mats)
            img = render_offline.render(mdl, meshes, texs, (120, 160), 180)
            self.assertEqual(img.size, (120, 160))

    def test_all_32_bag3_characters_load_in_app_and_fail_closed_in_generate_mod(self) -> None:
        if not (self.viewer_work / "bag3_characters" / "break" / "dancer_0" / "model.bin").is_file():
            self.skipTest("BAG3 converted packages not present under _work/move-viewer")
        self.assertEqual(len(app.BAG3_CHARACTERS), 32)
        for team, dancer, _label in app.BAG3_CHARACTERS:
            src = app.bag3_character_source(team, dancer)
            self.assertIsNotNone(src, f"missing BAG3 viewer source for {team}/{dancer}")
            assert src is not None
            self.assertTrue(src.viewer_only)
            self.assertIsNotNone(src.model_data)
            self.assertGreater(len(src.texture_data), 0)
        opts = app.available_costumes({"bag3_key": ("break", "dancer_0"), "character": "BREAK #1 (BAG3)"})
        self.assertEqual(opts, [("Japonesa (JP) — Base", ("jp", "a"))])
        sample = app.bag3_character_source("break", "dancer_0")
        assert sample is not None
        with self.assertRaises(ValueError):
            app.generate_mod(Path("dummy.bin"), [(0, 0)], cross=SimpleNamespace(source=sample, target=sample))
        bag3_bank = self.viewer_work / "bag3_characters" / "break" / "dancer_0" / "motions_bag2.bin"
        with self.assertRaises(ValueError):
            app.generate_mod(bag3_bank, [(0, 0)], cross=None)


if __name__ == "__main__":
    unittest.main()
