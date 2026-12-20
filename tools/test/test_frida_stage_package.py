"""Exercise the real shared package builder with pinned local Frida assets.

These are local-asset integration tests, not portable fixtures or game acceptance.
"""
import hashlib
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/bag1import'))
import build_stage_package as builder
import port_bag1_stage as porter
from stage_sprite_adapter import CLONE_SHA256


class FridaStagePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data, cls.report = builder.build_from_project(ROOT, 'frida')
        cls.members = builder.dfs_entries(cls.data)

    def test_no_unresolved_references_and_native_layout(self) -> None:
        self.assertEqual(self.report['unmapped_calls'], [])
        self.assertEqual(self.report['relocations']['bone_stride'], 3)
        self.assertEqual(len(self.members), 11)
        self.assertEqual(self.report['model'], {1: 27})
        self.assertTrue(self.report['experimental'])

    def test_private_sprite_and_strides_are_in_the_built_dbi(self) -> None:
        image = self.members[0][12:]
        offset = 0x801DF6B4 - porter.B2_BASE
        self.assertEqual(hashlib.sha256(image[offset:offset + 968]).hexdigest(), CLONE_SHA256)
        for index, source_pc in enumerate((0x801DE388, 0x801DE454, 0x801DE8A0)):
            relocated = source_pc + porter.B2_BASE - 0x801DCDF8
            word, delay = struct.unpack_from('<2I', image, relocated - porter.B2_BASE)
            self.assertEqual(word, 0x08000000 | ((0x801DFA80 + 32 * index) >> 2 & 0x3FFFFFF))
            self.assertEqual(delay, 0)
        # The shared runtime recognizes this stage shim independently of helpers.
        self.assertEqual(image[porter.SHIM - porter.B2_BASE:porter.SHIM - porter.B2_BASE + 4], b'B1ST')


if __name__ == '__main__':
    unittest.main()
