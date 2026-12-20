"""Stage package locations resolve through the configured work root."""
import shutil, sys, tempfile, unittest
import copy
import struct
from contextlib import ExitStack
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "bag1import"))
sys.path.insert(0, str(ROOT))
import build_stage_package as builder
from tools.workflow import project_config as pc

PROFILE = {
    "stage_id": 1,
    "package": {
        "source": "_work/stage/disc/ST_STRI.DFS",
        "common": "_work/stage/disc/G_COMMON.DFS",
        "exe": "_work/stage/disc/SLPS_012.32",
        "stock": "assets/archive/stages/209_vault_factory",
        "model_entry": 5,
    },
}


class PackagePathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        self.work = self.root / "relocated_work"
        for name in ("ST_STRI.DFS", "G_COMMON.DFS", "SLPS_012.32"):
            (self.work / "stage" / "disc").mkdir(parents=True, exist_ok=True)
            (self.work / "stage" / "disc" / name).write_bytes(name.encode())
        (self.work / "mainexe").mkdir(parents=True)
        (self.work / "mainexe" / "slpm.bin").write_bytes(b"main exe")

    def configure(self, text):
        (self.root / "config" / "project.toml").write_text(text, encoding="utf-8")

    def test_relocated_work_root_resolves_package_inputs(self):
        self.configure('schema_version=1\n[paths]\nwork_root="relocated_work"\n'
                       '[inputs]\nbag2_main_exe="relocated_work/mainexe/slpm.bin"\n')
        config = pc.load_config(repo_root=self.root)
        paths = builder.package_paths(self.root, PROFILE, config)
        self.assertEqual(paths["source"], (self.work / "stage" / "disc" / "ST_STRI.DFS").resolve())
        self.assertEqual(paths["common"].read_bytes(), b"G_COMMON.DFS")
        self.assertEqual(paths["exe"].name, "SLPS_012.32")
        self.assertEqual(paths["stock"], (self.root / "assets" / "archive" / "stages" / "209_vault_factory").resolve())
        self.assertEqual(builder.main_exe_path(self.root, config), (self.work / "mainexe" / "slpm.bin").resolve())
        self.assertFalse((self.root / "_work").exists())

    def test_default_work_root_matches_project_relative_bytes(self):
        (self.root / "_work" / "stage" / "disc").mkdir(parents=True)
        shutil.copytree(self.work / "stage" / "disc", self.root / "_work" / "stage" / "disc",
                        dirs_exist_ok=True)
        (self.root / "_work" / "mainexe").mkdir()
        shutil.copyfile(self.work / "mainexe" / "slpm.bin", self.root / "_work" / "mainexe" / "slpm.bin")
        self.configure('schema_version=1\n[paths]\nwork_root="_work"\n'
                       '[inputs]\nbag2_main_exe="_work/mainexe/slpm.bin"\n')
        config = pc.load_config(repo_root=self.root)
        paths = builder.package_paths(self.root, PROFILE, config)
        self.assertEqual(paths["source"], (self.root / "_work" / "stage" / "disc" / "ST_STRI.DFS").resolve())
        self.assertEqual(builder.main_exe_path(self.root, config),
                         (self.root / "_work" / "mainexe" / "slpm.bin").resolve())

    def test_main_exe_follows_its_configuration_key(self):
        other = self.root / "elsewhere" / "main.bin"
        other.parent.mkdir()
        other.write_bytes(b"other exe")
        self.configure('schema_version=1\n[paths]\nwork_root="relocated_work"\n'
                       '[inputs]\nbag2_main_exe="elsewhere/main.bin"\n')
        config = pc.load_config(repo_root=self.root)
        self.assertEqual(builder.main_exe_path(self.root, config), other.resolve())

    def test_missing_main_exe_key_is_not_silently_defaulted(self):
        self.configure('schema_version=1\n[paths]\nwork_root="relocated_work"\n')
        config = pc.load_config(repo_root=self.root)
        with self.assertRaises(pc.ConfigError):
            builder.main_exe_path(self.root, config)

    def test_missing_work_root_is_not_silently_defaulted(self):
        self.configure("schema_version=1\n")
        config = pc.load_config(repo_root=self.root)
        with self.assertRaises(pc.ConfigError):
            builder.package_paths(self.root, PROFILE, config)

    def test_package_input_cannot_be_absolute_or_escape(self):
        self.configure('schema_version=1\n[paths]\nwork_root="relocated_work"\n')
        config = pc.load_config(repo_root=self.root)
        for declared in ("C:/elsewhere/ST_STRI.DFS", "_work/../ST_STRI.DFS", "_work/.. /ST_STRI.DFS"):
            with self.subTest(declared=declared):
                profile = {"stage_id": 1, "package": dict(PROFILE["package"], source=declared)}
                with self.assertRaisesRegex(ValueError, "project-relative|escape the project"):
                    builder.package_paths(self.root, profile, config)

    def test_build_requires_a_configuration_snapshot(self):
        with self.assertRaises(pc.ConfigError):
            builder.build_from_project(self.root, "missing-profile-without-config")


class DestinationLayoutTests(unittest.TestCase):
    """Synthetic package seams isolate ordinal writes from asset conversion."""

    SIX_TEXTURE_LAYOUT = {
        "member_count": 11, "texture_start": 2, "texture_count": 6,
        "model_index": 8, "camera_index": 9, "animation_list_index": 10,
    }

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        (self.root / "config/project.toml").write_text("schema_version=1\n", encoding="utf-8")
        self.config = pc.load_config(repo_root=self.root)
        self.source_camera = self.camera([0, 10, 20])
        self.stock_camera = self.camera([100, 200]) + b"stock second track"
        self.source = [b"source code", b"sfx", b"tex0", b"tex1", self.source_camera,
                       b"source model", b"padding"]
        self.profile = {"stage_id": 2, "package": {
            "chart_table": 0, "texture_entries": [2, 3], "common_textures": [],
            "padding_texture_entry": 6, "model_entry": 5, "camera_entry": 4,
            "empty_animation_list": True,
        }}

    @staticmethod
    def camera(values: list[int]) -> bytes:
        """Build one native eye/target track plus its list sentinel."""
        return (struct.pack("<II", 4 + 12 * len(values), len(values)) +
                b"".join(struct.pack("<6h", *([value] * 6)) for value in values) + bytes(4))

    def build(self, count: int, camera_index: int) -> tuple[bytes, list[bytes]]:
        """Run the real container/writes with deterministic conversion seams."""
        stock = self.root / "stock"
        stock.mkdir(exist_ok=True)
        members = [f"stock {i}".encode() for i in range(count)]
        members[camera_index] = self.stock_camera
        for i, member in enumerate(members):
            (stock / f"{i:03}.bin").write_bytes(member)
        paths = {}
        for key, contents in (("source", builder.build_container(self.source)),
                              ("common", builder.build_container([b"common"])),
                              ("exe", b"exe")):
            paths[key] = self.root / key
            paths[key].write_bytes(contents)
        paths["stock"] = stock
        with ExitStack() as stack:
            for target, value in (("stage.load_profile", self.profile),
                                  ("package_paths", paths),
                                  ("main_exe_path", paths["exe"]),
                                  ("stage.bag1_chart", []),
                                  ("stage.build", (b"converted code", {}, None, [])),
                                  ("model.convert", (b"converted model", {}, b"")),
                                  ("model.check_bag2", []),
                                  ("stage_geometry.subdivide_ft4_meshes", b"subdivided model")):
                stack.enter_context(patch("build_stage_package." + target, return_value=value))
            result, _ = builder.build_from_project(self.root, "synthetic", config=self.config)
        return result, members

    def test_six_texture_layout_writes_native_ordinals_and_resamples_stock_camera(self):
        self.profile["package"].update(destination_layout=self.SIX_TEXTURE_LAYOUT, camera_speed=2)
        result, stock = self.build(11, 9)
        members = builder.dfs_entries(result)
        expected = stock[:]
        expected[0] = b"converted code"
        expected[2:8] = [b"tex0", b"tex1"] + [b"padding"] * 4
        expected[8] = b"subdivided model"
        expected[9] = self.camera([0, 20])[:-4] + bytes(4) + b"stock second track"
        expected[10] = bytes(4)
        self.assertEqual(result, builder.build_container(expected))
        self.assertEqual(members, expected)

    def test_legacy_defaults_keep_exact_container_bytes(self):
        for count in (13, 14):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as temp:
                self.root = Path(temp)
                (self.root / "config").mkdir()
                (self.root / "config/project.toml").write_text("schema_version=1\n", encoding="utf-8")
                self.config = pc.load_config(repo_root=self.root)
                result, stock = self.build(count, 12)
                expected = stock[:]
                expected[0] = b"converted code"
                expected[2:11] = [b"tex0", b"tex1"] + [b"padding"] * 7
                expected[11] = b"subdivided model"
                expected[12] = self.source_camera[:-4] + bytes(4) + b"stock second track"
                if count == 14:
                    expected[13] = bytes(4)
                self.assertEqual(result, builder.build_container(expected))

    def test_rejects_texture_overflow_for_six_descriptors(self):
        self.profile["package"].update(destination_layout=self.SIX_TEXTURE_LAYOUT,
                                        texture_entries=[2] * 7)
        with self.assertRaisesRegex(ValueError, "Too many textures"):
            self.build(11, 9)

    def test_rejects_inconsistent_or_unaudited_explicit_layouts(self):
        variants = [None, {}, dict(self.SIX_TEXTURE_LAYOUT, member_count=14),
                    dict(self.SIX_TEXTURE_LAYOUT, texture_start=1),
                    dict(self.SIX_TEXTURE_LAYOUT, texture_count=7),
                    dict(self.SIX_TEXTURE_LAYOUT, model_index=9),
                    dict(self.SIX_TEXTURE_LAYOUT, camera_index=8),
                    dict(self.SIX_TEXTURE_LAYOUT, animation_list_index=None),
                    dict(self.SIX_TEXTURE_LAYOUT, member_count=True),
                    dict(self.SIX_TEXTURE_LAYOUT, extra=1),
                    {"member_count": 12, "texture_start": 2, "texture_count": 7,
                     "model_index": 9, "camera_index": 10, "animation_list_index": 11}]
        for layout in variants:
            with self.subTest(layout=layout):
                self.profile["package"]["destination_layout"] = copy.deepcopy(layout)
                with self.assertRaisesRegex(ValueError, "destination layout"):
                    self.build(11, 9)

    def test_explicit_layout_must_match_stock_count(self):
        self.profile["package"]["destination_layout"] = self.SIX_TEXTURE_LAYOUT
        with self.assertRaisesRegex(ValueError, "destination layout"):
            self.build(13, 9)


if __name__ == "__main__":
    unittest.main()
