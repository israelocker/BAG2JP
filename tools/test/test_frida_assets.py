"""Frida (BAG1) -> Comet asset builder: DBI contract, voice/event rebase, containers, models."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/bag1import"))
sys.path.insert(0, str(ROOT))

import build_character_assets as builder
from animlib import anim_list, info
from model_bag1_to_bag2 import check_bag2
from preserve_announcer import banks, cue_records
from rebuild_dfs_members import read_members
from tools.workflow.project_config import ConfigError, load_config
from vab_budget import Vab

PROFILE = ROOT / "tools/bag1import/profiles/frida.json"
PROTO = ROOT / "_work/frida/phase3/dbi"
MOTIONS = ROOT / "_work/character_import/frida/001_remapped.bin"
FEVER_REFERENCE = ROOT / "_work/character_import/frida/choreography_a_000.bin"
STOCK = ROOT / "assets/archive/characters/comet"
VARIANTS = ("a_p1", "a_p2", "b_p1", "b_p2")
STOCK_DBI = {"a_p1": "pack_a_p1/001.dbi", "a_p2": "pack_a_p2/000.dbi",
             "b_p1": "pack_b_p1/001.dbi", "b_p2": "pack_b_p2/000.dbi"}
CUE_LO, CUE_COUNT, CUE_NEW = 0x1100, 7, 0x6200


def cue_events(data: bytes) -> list[int]:
    return [value for kind, _, value in info(data)[1] if kind in (2, 3)]


def bank_cues(sedt: bytes) -> list[int]:
    return [struct.unpack_from("<H", record)[0]
            for _, _, table in banks(sedt) for record in cue_records(table)]


class ProfileTests(unittest.TestCase):
    def test_profile_carries_every_build_field(self):
        profile = builder.load_profile(PROFILE)
        entries = profile["target_entries"]
        self.assertEqual(entries["packs_a"] + entries["packs_b"] + entries["models_a"] + entries["models_b"],
                         [57, 58, 129, 130, 93, 94, 165, 166])
        self.assertEqual(entries["fever_choreography"][0], 21)
        self.assertEqual(profile["hud_name"]["text"], "FRIDA")
        self.assertEqual(profile["announcer"]["voice_cues"], {"0x1208": "0x2020"})
        self.assertEqual(profile["announcer"]["vs_cues"], {"p1": {"0x3020": "0x2020"}, "p2": {"0x3021": "0x2021"}})
        self.assertEqual(profile["voice_bank"]["rebased_cue_base"], "0x6200")

    def test_incomplete_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.json"
            path.write_text(json.dumps({"character": "x"}))
            with self.assertRaises(ConfigError):
                builder.load_profile(path)


class DbiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = json.loads((ROOT / builder.load_profile(PROFILE)["dbi_patch_spec"]).read_text())

    def test_patched_dbi_equals_prototype_byte_for_byte(self):
        for variant in VARIANTS:
            with self.subTest(variant=variant):
                proto = PROTO / f"proto_{variant}.dbi"
                if not proto.is_file():
                    self.skipTest(f"prototype missing: {proto}")
                stock = (STOCK / STOCK_DBI[variant]).read_bytes()
                patched = builder.patch_dbi(self.spec, variant, stock)
                self.assertEqual(len(patched), len(stock))
                self.assertEqual(patched, proto.read_bytes())

    def test_contract_is_code_relative_and_guarded(self):
        stock = (STOCK / STOCK_DBI["a_p1"]).read_bytes()
        contract = builder.dbi_contract(self.spec, "a_p1", stock)
        self.assertEqual(contract["source_sha256"], [self.spec["variants"]["a_p1"]["sha256"]])
        self.assertTrue(contract["patches"])
        for patch in contract["patches"]:
            self.assertEqual(patch["offset"] % 4, 0)
            self.assertEqual(contract["word_guards"][f"{patch['offset']:#x}"], patch["expected"])
            self.assertEqual(struct.unpack_from("<I", stock, 12 + patch["offset"])[0], int(patch["expected"], 16))

    def test_wrong_stock_or_tampered_word_is_rejected(self):
        stock = bytearray((STOCK / STOCK_DBI["a_p1"]).read_bytes())
        stock[0x3868 + 8] ^= 1  # inside the replaced init routine
        with self.assertRaises(ValueError):
            builder.patch_dbi(self.spec, "a_p1", bytes(stock))
        with self.assertRaises(ValueError):  # P2 DBI is not the recorded P1 original
            builder.patch_dbi(self.spec, "a_p1", (STOCK / STOCK_DBI["a_p2"]).read_bytes())


class AnimationEventTests(unittest.TestCase):
    @unittest.skipUnless(MOTIONS.is_file(), "remapped Frida motion bank missing")
    def test_motion_bank_events_rebase_to_comet_range(self):
        bank = MOTIONS.read_bytes()
        before = [cue_events(a) for a in anim_list(bank) if len(a) >= 8]
        raw = sum(1 for events in before for v in events if CUE_LO <= v < CUE_LO + CUE_COUNT)
        self.assertGreater(raw, 0)
        rebased, moved = builder.rebase_motion_bank(bank, CUE_LO, CUE_NEW, CUE_COUNT)
        self.assertEqual(moved, raw)
        self.assertEqual(len(rebased), len(bank))
        after = [cue_events(a) for a in anim_list(rebased) if len(a) >= 8]
        self.assertEqual(len(after), len(before))
        for old, new in zip(before, after):
            self.assertEqual(len(old), len(new))
            for a, b in zip(old, new):
                self.assertEqual(b, a - CUE_LO + CUE_NEW if CUE_LO <= a < CUE_LO + CUE_COUNT else a)
        self.assertFalse([v for events in after for v in events if CUE_LO <= v < CUE_LO + CUE_COUNT])
        # Only the event words change.
        self.assertEqual(len(bank), len(rebased))
        self.assertEqual(builder.rebase_motion_bank(rebased, CUE_LO, CUE_NEW, CUE_COUNT)[1], 0)

    def test_empty_animations_and_terminator_survive(self):
        bank = struct.pack("<I", 4) + b"\0\0\0\0" + b"\0\0\0\0"
        self.assertEqual(builder.rebase_motion_bank(bank, CUE_LO, CUE_NEW, CUE_COUNT), (bank, 0))


class GlyphTests(unittest.TestCase):
    def test_derived_f_keeps_native_pixels_and_changes_only_the_bottom_row(self):
        from tim_retarget import parse
        label = builder.load_profile(PROFILE)["hud_name"]
        glyph = label["glyphs"][0]
        self.assertEqual(glyph["character"], "F")
        source = (ROOT / glyph["source"]).read_bytes()
        derived = builder.derive_glyph(source, tuple(glyph["rect"]), glyph["derived"])
        self.assertEqual(len(derived), len(source))
        old, new = parse(source)[2]["data"], parse(derived)[2]["data"]
        x0, y0, x1, y1 = glyph["rect"]
        width = parse(source)[2]["w"] * 2

        def pixel(data, x, y):
            return (data[y * width + x // 2] >> (4 * (x & 1))) & 0xF

        for y in range(y0, y1):
            for x in range(x0, x1):
                expected = pixel(old, x, y0 + 4) if y == y0 + 5 else pixel(old, x, y)
                self.assertEqual(pixel(new, x, y), expected)
        self.assertEqual(old[:y0 * width], new[:y0 * width])


class BuildTests(unittest.TestCase):
    """Runs the real builder for both regions into a temporary directory (inputs required)."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.config = load_config()
            cls.temp = tempfile.TemporaryDirectory()
            cls.profile = builder.load_profile(PROFILE)
            cls.out = {}
            for region in ("usa", "jp"):
                cls.out[region] = Path(cls.temp.name) / region
                cls.manifest = builder.build(PROFILE, region, cls.out[region], config=cls.config)
        except (ConfigError, FileNotFoundError, KeyError) as error:
            raise unittest.SkipTest(f"build inputs unavailable: {error}")

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "temp"):
            cls.temp.cleanup()

    def members(self, region: str, name: str) -> list[bytes]:
        return read_members((self.out[region] / name).read_bytes())[0]

    def test_all_nine_containers_per_region(self):
        names = {f"entry_{n}_pack_{k}.dfs" for n, k in
                 ((57, "a_p1"), (58, "a_p2"), (129, "b_p1"), (130, "b_p2"))}
        names |= {f"entry_{n}_model_{k}.dfs" for n, k in
                  ((93, "a_p1"), (94, "a_p2"), (165, "b_p1"), (166, "b_p2"))}
        names.add("entry_21_choreography_a.dfs")
        for region in self.out:
            self.assertEqual({p.name for p in self.out[region].glob("entry_*.dfs")}, names)
            recorded = json.loads((self.out[region] / "manifest.json").read_text())
            for name in names:
                self.assertEqual(recorded[name]["bytes"], (self.out[region] / name).stat().st_size)

    def test_pack_member_counts_and_stock_members(self):
        for region in self.out:
            for number, key, count in ((57, "a_p1", 7), (58, "a_p2", 6), (129, "b_p1", 7), (130, "b_p2", 6)):
                with self.subTest(region=region, key=key):
                    members = self.members(region, f"entry_{number}_pack_{key}.dfs")
                    self.assertEqual(len(members), count)
                    stock = builder.read_stock_members(STOCK / f"pack_{key}")
                    layout = self.profile["stock_target"]["pack_members"][key[2:]]
                    self.assertEqual(members[layout["extra"]], stock[layout["extra"]])
                    if "portrait" in layout:
                        self.assertEqual(members[layout["portrait"]], stock[layout["portrait"]])
                    self.assertEqual(len(members[layout["dbi"]]), 24288)
                    for role in ("body1", "body2"):  # retargeted textures keep the stock TIM size class
                        self.assertEqual(members[layout[role]][:8], stock[layout[role]][:8])
                        self.assertEqual(len(members[layout[role]]), len(stock[layout[role]]))

    def test_voice_and_vs_banks(self):
        budget = self.profile["voice_bank"]["max_body_bytes"]
        for region in self.out:
            for number, key in ((57, "a_p1"), (58, "a_p2"), (129, "b_p1"), (130, "b_p2")):
                with self.subTest(region=region, key=key):
                    members = self.members(region, f"entry_{number}_pack_{key}.dfs")
                    stock = builder.read_stock_members(STOCK / f"pack_{key}")
                    layout = self.profile["stock_target"]["pack_members"][key[2:]]
                    voice, vs = members[layout["voice"]], members[layout["vs"]]
                    self.assertEqual(bank_cues(voice),
                                     [0x6200 + i for i in range(7)] + [0x1208])
                    self.assertLessEqual(Vab(voice).body_bytes(), budget)
                    cue = 0x3020 if key.endswith("p1") else 0x3021
                    self.assertIn(cue, bank_cues(vs))
                    self.assertLessEqual(Vab(vs).body_bytes(), Vab(stock[layout["vs"]]).body_bytes())
                    if key.endswith("p1"):
                        self.assertIn(0x3130, bank_cues(vs))

    def test_models_pass_bag2_layout_and_carry_rebased_motions(self):
        for region in self.out:
            for number, key in ((93, "a_p1"), (94, "a_p2"), (165, "b_p1"), (166, "b_p2")):
                with self.subTest(region=region, key=key):
                    members = self.members(region, f"entry_{number}_model_{key}.dfs")
                    self.assertEqual(len(members), 2)
                    self.assertEqual(check_bag2(members[0]), 0)
                    events = [v for a in anim_list(members[1]) if len(a) >= 8 for v in cue_events(a)]
                    self.assertTrue(any(0x6200 <= v <= 0x6206 for v in events))
                    self.assertFalse([v for v in events if 0x1100 <= v <= 0x1106])

    def test_regional_models_differ_but_costume_sides_share_a_model(self):
        self.assertNotEqual(self.members("usa", "entry_93_model_a_p1.dfs")[0],
                            self.members("jp", "entry_93_model_a_p1.dfs")[0])
        for region in self.out:
            self.assertEqual(self.members(region, "entry_93_model_a_p1.dfs")[0],
                             self.members(region, "entry_94_model_a_p2.dfs")[0])

    @unittest.skipUnless(FEVER_REFERENCE.is_file(), "Frida fever reference missing")
    def test_solo_fever_matches_rebased_reference_and_keeps_stock_member(self):
        stock = builder.read_stock_members(STOCK / "choreography_a")
        reference = anim_list(FEVER_REFERENCE.read_bytes())
        for region in self.out:
            members = self.members(region, "entry_21_choreography_a.dfs")
            self.assertEqual(len(members), 2)
            self.assertEqual(members[1], stock[1])
            fever = anim_list(members[0])
            self.assertEqual(len(fever), len(anim_list(stock[0])))
            for built, raw in zip(fever[:3], reference):
                self.assertEqual(len(built), len(raw))
                self.assertEqual(cue_events(built), [v - CUE_LO + CUE_NEW if CUE_LO <= v < CUE_LO + CUE_COUNT else v
                                                      for v in cue_events(raw)])

    def test_output_cannot_collapse_with_inputs(self):
        with self.assertRaises(ConfigError):
            builder.build(PROFILE, "usa", STOCK / "pack_a_p1", config=self.config)


if __name__ == "__main__":
    unittest.main()
