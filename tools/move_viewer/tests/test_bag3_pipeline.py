"""Tests for the viewer-only BAG3 (PS2) -> BAG2 (PS1) pipeline (32 dancers, articulated + animated)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from types import SimpleNamespace

from tools.move_viewer import app, bag3_anim_encode, bag3_codec, bag3_to_bag2, bank_source, model_codec, pose, render_offline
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
            self.assertGreaterEqual(len(pom.cluts), 5)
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

    def test_hipw_school_mates_aux_8bpp_gouraud_and_skinned_exports(self) -> None:
        hipw_dir = self.viewer_work / "bag3_characters" / "hipw"
        if not (hipw_dir / "dancer_2" / "model.bin").is_file():
            self.skipTest("BAG3 HIPW converted packages not present under _work/move-viewer")
        expected_names = ("Banbi", "Candy", "Betty", "Olive")
        for idx, expected_name in enumerate(expected_names):
            ddir = hipw_dir / f"dancer_{idx}"
            meta = json.loads((ddir / "meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["display_name"], expected_name)
            mdl = model_codec.parse_model((ddir / "model.bin").read_bytes())
            texs = [model_codec.parse_tim((ddir / f).read_bytes()) for f in meta["texture_files"]]
            kinds = {p.kind for n in mdl.nodes if n.mesh for p in n.mesh.primitives}
            self.assertIn(0x2D, kinds, f"{expected_name} missing GT3 Gouraud textured primitives")
            self.assertIn(0x2E, kinds, f"{expected_name} missing G3 Gouraud shaded primitives")
            total_exports = sum(len(n.mesh.exports) for n in mdl.nodes if n.mesh)
            total_imports = sum(len(n.mesh.imports) for n in mdl.nodes if n.mesh)
            self.assertGreater(total_exports, 50, f"{expected_name} missing cross-bone vertex exports")
            self.assertGreater(total_imports, 50, f"{expected_name} missing cross-bone vertex imports")
            if expected_name == "Betty":
                self.assertEqual(len(texs), 3)
                self.assertEqual(texs[2].bpp, 8, "Betty aux rainbow pants TIM must be 8bpp")
                self.assertEqual(texs[2].pixels.shape, (128, 256))
            dec = pose.decode_motion((ddir / "motions_bag2.bin").read_bytes(), 71)
            mp = pose.sample_motion(dec, 15.0)
            mats = pose.pose_model(mdl, mp, meta["slot_map"])
            meshes = pose.world_meshes(mdl, mats)
            img = render_offline.render(mdl, meshes, texs, (120, 160), 180)
            self.assertEqual(img.size, (120, 160))

    def test_codec_and_converter_bounds_guards(self) -> None:
        import numpy as np
        with self.assertRaises(ValueError):
            bag3_to_bag2.pom_to_tim_pages(
                bag3_codec.Bag3Texture(width=16, height=16, indices=np.zeros((16, 16), dtype=np.uint8), cluts=())
            )
        with self.assertRaises(ValueError):
            bag3_to_bag2.pom_to_tim_pages(
                bag3_codec.Bag3Texture(
                    width=14, height=16, indices=np.zeros((16, 14), dtype=np.uint8),
                    cluts=(np.zeros((16, 4), dtype=np.uint8),), bpp=4,
                )
            )
        # 8bpp POM -> 8bpp TIM roundtrip
        clut256 = np.full((256, 4), 255, dtype=np.uint8)
        tims_8 = bag3_to_bag2.pom_to_tim_pages(
            bag3_codec.Bag3Texture(
                width=16, height=8, indices=np.arange(128, dtype=np.uint8).reshape(8, 16),
                cluts=(clut256,), bpp=8,
            )
        )
        self.assertEqual(len(tims_8), 1)
        parsed_8 = model_codec.parse_tim(tims_8[0])
        self.assertEqual(parsed_8.bpp, 8)
        self.assertEqual(parsed_8.pixels.shape, (8, 16))
        with self.assertRaises(ValueError):
            bag3_codec.parse_mdl(b"MDL\x00" + b"\x00" * 16 + b"\xff\xff\x00\x00" + b"\x00" * 32)
        with self.assertRaises(ValueError):
            bag3_codec.parse_anm(b"ANM\x00" + b"\x00" * 12 + b"\x00\x01\x00\x00" + b"\x00\x02\x00\x00" + b"\x00" * 20)
        # _pack_mesh_bag2 bounds guards
        v3 = np.zeros((3, 3), dtype=np.float32)
        t1 = np.array([[0, 1, 2]], dtype=np.int32)
        uv1 = np.zeros((1, 3, 2), dtype=np.float32)
        with self.assertRaises(ValueError):
            bag3_to_bag2._pack_mesh_bag2(v3, t1, uv1, num_pages=0)
        with self.assertRaises(ValueError):
            bag3_to_bag2._pack_mesh_bag2(v3, t1, uv1, num_pages=33)
        with self.assertRaises(ValueError):
            bag3_to_bag2._pack_mesh_bag2(v3, t1, uv1, imports=[(0, 2)])  # import slot overlaps local verts
        with self.assertRaises(ValueError):
            bag3_to_bag2._pack_mesh_bag2(v3, np.array([[0, 1, 5]], dtype=np.int32), uv1)  # tri index OOB

    def test_synthetic_skinned_exports_slot_rgbs_none_and_root_scale_parity(self) -> None:
        import numpy as np
        # 2-bone synthetic model (bone 0 -> bone 1 at +10 Y) with 1 cross-bone triangle and slot_rgbs=None
        m0 = np.zeros((4, 4), dtype=np.float32)
        m0[2, :3] = [1.0, 1.0, 1.0]
        m1 = m0.copy()
        m1[3, :3] = [0.0, 10.0, 0.0]
        bones = (
            bag3_codec.Bag3Bone(0, -1, 1, -1, (0,) * 8, m0),
            bag3_codec.Bag3Bone(1, 0, -1, -1, (0,) * 8, m1),
        )
        verts = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0]], dtype=np.float32)
        chunk = bag3_codec.Bag3Chunk(
            index=0, bone_index=0, bone_indices=(0, 1),
            vertex_bone_ids=np.array([0, 0, 1], dtype=np.int32),
            vertices=verts, blend_start=3,
            blend_indices=np.zeros((0, 4), dtype=np.int32),
            normals=np.zeros((0, 3), dtype=np.float32),
            colors=np.array([[140, 140, 140, 64]], dtype=np.uint8),
            triangles=np.array([[0, 1, 2]], dtype=np.int32),
            tri_uvs=np.zeros((1, 3, 2), dtype=np.float32),
            slot_rgbs=None,
        )
        mdl_b2, info = bag3_to_bag2.convert_bag3_model_to_bag2(
            bag3_codec.Bag3Model(bones=bones, chunks=(chunk,)),
            anm_bone_pairs=[(0, 0), (1, 1)],
        )
        self.assertEqual(info["exported_verts"], 2)
        parsed = model_codec.parse_model(mdl_b2)
        # Encode a synthetic animation shifting root by (+10, +20, 0) in BAG3 units;
        # verify rendered BAG2 world root displacement matches bone-1 rest Y (+10 -> +10*12/32 = +3.75).
        anm = bag3_codec.Bag3Animation(
            frame_count=6,
            tracks=(
                bag3_codec.Bag3AnimTrack(
                    bone_id=0,
                    rot_keys=np.array([[0, 0, 0, 0], [0, 0, 0, 5]], dtype=np.int32),
                    pos_keys=np.array([[10.0, 20.0, 0.0, 0.0], [10.0, 20.0, 0.0, 5.0]], dtype=np.float32),
                ),
            ),
        )
        blob = bag3_anim_encode.encode_bag3_anm_to_bag2(
            anm, anm_bone_pairs=[(0, 0), (1, 1)],
            rest_world_rots=info["rest_world_rots"],
            mdl_parent_of_node=info["primary_parent_node"],
            world_scale=bag3_to_bag2.BAG2_WORLD_SCALE,
        )
        import motion_codec
        dec = motion_codec.decode(blob)
        mp = pose.sample_motion(dec, 0.0)
        poses = pose.pose_model(parsed, mp, info["slot_map"])
        # Non-root bone 1 offset (+10 BAG3 Y) -> +3.75 BAG2 world; root (+10 X, +20 Y) -> (-3.75, +7.5)
        bone1_dy = poses[1].translation[1] - poses[0].translation[1]
        self.assertAlmostEqual(bone1_dy, 10.0 * bag3_to_bag2.BAG2_WORLD_SCALE / 32.0, delta=0.1)
        self.assertAlmostEqual(poses[0].translation[0], -10.0 * bag3_to_bag2.BAG2_WORLD_SCALE / 32.0, delta=0.6)
        self.assertAlmostEqual(poses[0].translation[1], 20.0 * bag3_to_bag2.BAG2_WORLD_SCALE / 32.0, delta=0.6)


if __name__ == "__main__":
    unittest.main()
