"""Synthetic guarded stage stride contracts; no game assets or deployment."""
import struct
import unittest
from unittest.mock import patch
from tools.bag1import import port_bag1_stage as porter


class BoneStrideTests(unittest.TestCase):
    def fixture(self):
        base = porter.B2_BASE
        image = bytearray(0x200)
        sites = []
        for offset, add in ((0x10, 0x00431021), (0x30, 0x00431021),
                            (0x50, 0x02028021)):
            struct.pack_into('<2I', image, offset, 0x00121200, add)
            sites.append({'address': base + offset,
                          'old_words': [0x00121200, add]})
        config = {'address': base + 0x100, 'size': 96, 'sites': sites}
        return image, config

    def apply(self, image, config, occupied=None):
        porter.patch_bone_strides(image, config, porter.B2_BASE,
                                 [(porter.B2_BASE, porter.B2_BASE + 0x80)],
                                 occupied or [(porter.B2_BASE, porter.B2_BASE + 0x80)])

    def test_three_spans_execute_without_scratch_or_special_register_changes(self):
        image, config = self.fixture()
        self.apply(image, config)
        for site_index in range(3):
            words = struct.unpack_from('<8I', image, 0x100 + site_index * 32)
            for index in [*range(27), 0x7FFFFFFF, 0xFFFFFFFF]:
                regs = [i * 0x1234567 & 0xFFFFFFFF for i in range(32)]
                regs[0], regs[18] = 0, index
                expected = regs.copy()
                expected[2] = (index * 176) & 0xFFFFFFFF
                if site_index < 2:
                    expected[2] = (expected[2] + regs[3]) & 0xFFFFFFFF
                else:
                    expected[16] = (regs[16] + expected[2]) & 0xFFFFFFFF
                pc = config['sites'][site_index]['address']
                resume = pc + 8
                pending = None
                hi, lo = 0xABCDEF01, 0x12345678
                for _ in range(10):  # site J/NOP, then eight adapter words
                    word = struct.unpack_from('<I', image, pc - porter.B2_BASE)[0]
                    next_pc = pending if pending is not None else pc + 4
                    pending = None
                    if word >> 26 == 2:
                        pending = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
                        pc = next_pc
                        continue
                    rs, rt, rd, shift = ((word >> 21) & 31, (word >> 16) & 31,
                                         (word >> 11) & 31, (word >> 6) & 31)
                    fn = word & 63
                    self.assertIn(fn, (0, 0x21, 0x23))
                    value = (regs[rt] << shift if fn == 0 else
                             regs[rs] + regs[rt] if fn == 0x21 else regs[rs] - regs[rt])
                    regs[rd] = value & 0xFFFFFFFF
                    regs[0] = 0
                    pc = next_pc
                self.assertEqual(regs, expected)
                self.assertEqual((pc, hi, lo), (resume, 0xABCDEF01, 0x12345678))
                self.assertEqual(words[6] & 0x3FFFFFF,
                                 (config['sites'][site_index]['address'] + 8) >> 2 & 0x3FFFFFF)
                self.assertEqual(words[7], 0)
        for site in config['sites']:
            offset = site['address'] - porter.B2_BASE
            self.assertEqual(struct.unpack_from('<I', image, offset + 4)[0], 0)

    def test_preserves_following_jump_and_store_delay_slot(self):
        image, config = self.fixture()
        following = (0x0807792C, 0xAC4000F0)
        struct.pack_into('<2I', image, 0x18, *following)
        self.apply(image, config)
        self.assertEqual(struct.unpack_from('<2I', image, 0x18), following)

    def test_source_addresses_relocate_without_character_specific_selection(self):
        image, config = self.fixture()
        source = 0x801DCDF8
        for site in config['sites']:
            site['address'] += source - porter.B2_BASE
        self.assertEqual(porter.patch_bone_strides(
            image, config, source, [(porter.B2_BASE, porter.B2_BASE + 0x80)],
            [(porter.B2_BASE, porter.B2_BASE + 0x80)]), 3)

    def test_build_reserves_against_every_shared_allocation(self):
        payload, config = self.fixture()
        base = porter.B2_BASE
        payload = payload[:0x80]
        callbacks = [porter.SHIM + 0x80 + i * 8 for i in range(4)]
        profile = {'source_base': base, 'code_end': base + 0x80,
                   'tail_address': porter.SHIM + 0x100,
                   'sprite_helper': porter.SHIM - 0x40,
                   'stage_id': 1, 'callbacks': callbacks,
                   'update': base + 4, 'setup': base + 8,
                   'chart_halfwords': 4, 'bone_stride': config}
        main = bytearray(0x50000)
        for table, callback in zip(porter.STAGE_CALLBACK_TABLES, callbacks):
            struct.pack_into('<I', main, table - porter.MAIN_EXE_BASE + 4, callback)
        stock_size = profile['tail_address'] - base + 0x100
        stock = struct.pack('<4sII', b'DBI_', stock_size, 0x10) + bytes(stock_size)
        def build(bss=0, sprite_size=0x20):
            with patch.object(porter, 'build_sprite_helper', return_value=bytes(sprite_size)):
                return porter.build_profile_image(payload.copy(), bss, {}, [], stock,
                                                  None, profile, main)
        self.assertEqual(build()[1]['bone_stride'], 3)
        for address in (base + 0x40, profile['sprite_helper'], porter.SHIM,
                        porter.SHIM + 0x10, callbacks[0], profile['tail_address']):
            with self.subTest(address=hex(address)):
                config['address'] = address
                with self.assertRaises(ValueError): build()
        config['address'] = base + 0x100
        with self.assertRaises(ValueError): build(0x100)
        profile['sprite_helper'] = porter.SHIM - 0x1000
        config['address'] = profile['sprite_helper'] + 700
        self.assertEqual(build(sprite_size=660)[1]['bone_stride'], 3)
        with self.assertRaisesRegex(ValueError, 'allocated storage'):
            build(sprite_size=968)
        config['address'] = profile['sprite_helper'] + 968
        self.assertEqual(build(sprite_size=968)[1]['bone_stride'], 3)
        del profile['bone_stride']
        self.assertNotIn('bone_stride', build()[1])

    def test_rejects_guard_duplicate_overlap_and_inbound_target_atomically(self):
        for problem in ('guard', 'duplicate', 'overlap', 'inbound', 'jump_target',
                        'region', 'delay', 'size', 'alignment', 'absent'):
            with self.subTest(problem=problem):
                image, config = self.fixture()
                occupied = None
                if problem == 'guard': config['sites'][0]['old_words'][0] = 0
                if problem == 'duplicate': config['sites'][1] = config['sites'][0]
                if problem == 'overlap': occupied = [(porter.B2_BASE + 0x110, porter.B2_BASE + 0x120)]
                if problem == 'inbound':
                    struct.pack_into('<I', image, 4, 0x10000003)  # target base+0x14
                if problem == 'region': config['address'] = 0x901DB010
                if problem == 'delay': struct.pack_into('<I', image, 0xC, 0x10000000)
                if problem == 'jump_target':
                    struct.pack_into('<I', image, 4, 0x08000000 |
                                     (((porter.B2_BASE + 0x14) >> 2) & 0x3FFFFFF))
                if problem == 'size': config['size'] = 64
                if problem == 'alignment': config['address'] += 1
                if problem == 'absent': config['sites'][0]['address'] += 0x400
                before = bytes(image)
                with self.assertRaises(ValueError): self.apply(image, config, occupied)
                self.assertEqual(bytes(image), before)


if __name__ == '__main__':
    unittest.main()
