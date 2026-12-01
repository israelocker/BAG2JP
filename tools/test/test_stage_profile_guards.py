"""Fail-closed profile/layout regressions, independent of game assets."""
import struct
import unittest
from unittest.mock import patch

from tools.test import test_stage_package_paths as fixtures
from tools.test import test_stage_bone_stride as stride_fixtures
from tools.bag1import import port_bag1_stage as porter

builder = fixtures.builder


class StageProfileGuardTests(unittest.TestCase):
    def test_texture_underflow_without_padding_rejected(self):
        fixture = fixtures.DestinationLayoutTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.profile['package']['padding_texture_entry'] = None
        with self.assertRaisesRegex(ValueError, 'texture'):
            fixture.build(13, 12)

    def test_stock_ordinals_not_just_count(self):
        fixture = fixtures.DestinationLayoutTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.build(13, 12)
        stock = fixture.root / 'stock'
        (stock / '002.tim').write_bytes(b'duplicate ordinal')
        with self.assertRaisesRegex(ValueError, 'ordinal'):
            fixture.build(13, 12)

    def test_unknown_globals_reject_package(self):
        with self.assertRaisesRegex(ValueError, 'global'):
            builder.validate_references([('global', '0x801e1234', '0x80060000')])

    def test_guarded_patches_reject_invalid_offsets_atomically(self):
        base = porter.B2_BASE
        for offset in (-4, 5, 0, 0x20, 0x40):
            with self.subTest(offset=offset):
                payload = bytearray(0x40)
                profile = {'source_base': base, 'code_end': base + 0x20,
                           'patches': [(base + 4, 0, 1), (base + offset, 0, 2)],
                           'tail_address': porter.SHIM + 0x100,
                           'sprite_helper': porter.SHIM - 0x40}
                before = bytes(payload)
                with patch.object(porter, 'validate_profile_callbacks'), self.assertRaises(ValueError):
                    porter.build_profile_image(payload, 0, {}, [], b'', None, profile, b'')
                self.assertEqual(bytes(payload), before)

    def test_valid_instruction_patch_and_guard_mismatch(self):
        payload = bytearray(32)
        base = porter.B2_BASE
        profile = dict(source_base=base, code_end=base + 16,
                       patches=[(base + 4, 0, 0xFFFFFFFF)])
        porter.patch_profile_instructions(payload, profile)
        self.assertEqual(struct.unpack_from('<I', payload, 4)[0], 0xFFFFFFFF)
        before = bytes(payload)
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            porter.patch_profile_instructions(payload, profile)
        self.assertEqual(bytes(payload), before)

    def test_stride_reservation_must_not_overlap_unlisted_code_allocation(self):
        image, config = stride_fixtures.BoneStrideTests().fixture()
        before = bytes(image)
        base = porter.B2_BASE
        with self.assertRaises(ValueError):
            porter.patch_bone_strides(image, config, base,
                                     [(base, base + 0x80),
                                      (base + 0x100, base + 0x180)], [])
        self.assertEqual(bytes(image), before)

    def port_pair(self, address, **extra):
        base = porter.B1_BASE
        words = (0, 0x3C080000 | ((address >> 16) & 0xFFFF),
                 0x35090000 | (address & 0xFFFF), 0)
        dbi = struct.pack('<4sII4I', b'DBI_', 16, 0, *words)
        profile = dict(source_base=base, code_end=base + 16,
                       functions={}, globals=[], **extra)
        return porter.port(dbi, profile)[3]

    def test_unknown_global_detection_covers_high_ram(self):
        self.assertEqual(self.port_pair(0x801F1234),
                         [('global', hex(porter.B1_BASE + 8), '0x801f1234')])

    def test_optional_global_regions_and_known_constants(self):
        self.assertEqual(self.port_pair(0x90001234, global_ranges=[[0x90000000, 0x90010000]]),
                         [('global', hex(porter.B1_BASE + 8), '0x90001234')])
        self.assertEqual(self.port_pair(0x801F1234, global_constants=[0x801F1234]), [])
        self.assertEqual(self.port_pair(0x1F800100), [])
        self.assertEqual(self.port_pair(0x12345678), [])

    def test_return_does_not_leak_lui_into_next_function(self):
        base = porter.B1_BASE
        words = (0, 0x3C048006, 0x03E00008, 0, 0x00808821, 0xAE220000)
        dbi = struct.pack('<4sII6I', b'DBI_', 24, 0, *words)
        profile = dict(source_base=base, code_end=base + 24, functions={}, globals=[])
        self.assertEqual(porter.port(dbi, profile)[3], [])

    def test_invalid_global_region_declarations_rejected(self):
        for extra in ({'global_ranges': [[10, 9]]}, {'global_ranges': [[0, True]]},
                      {'global_constants': [-1]}, {'global_constants': 'anything'}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.port_pair(0x801F1234, **extra)


if __name__ == '__main__':
    unittest.main()
