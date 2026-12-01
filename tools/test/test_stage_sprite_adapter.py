"""Pinned machine-code differential tests; no GTE or runtime acceptance."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
import itertools
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/bag1import'))
import stage_sprite_adapter as adapter


def signed(value, bits=32):
    value &= (1 << bits)-1
    return value - (1 << bits) if value >> (bits-1) else value


class Machine:
    """Small MIPS-I window interpreter with delay slots and external SDK seams.

    No GTE simulation: both projection calls receive identical fixed outputs.
    Memory is byte-addressed; unsupported instructions fail rather than skip.
    Load hazards are not modeled (these windows already contain native nops).
    """
    def __init__(self, image, base, start, hooks, allocator, sine):
        self.memory = {}
        self.image, self.base = image, base
        self.pc = start
        self.r = [0]*32
        self.r[29] = 0x80180000
        self.r[31] = 0x12345678
        self.hi = self.lo = 0
        self.pending = None
        self.hooks = hooks
        self.allocator = allocator
        self.sine = sine

    def read(self, address, size):
        def byte(at):
            at &= 0xffffffff
            if at in self.memory:
                return self.memory[at]
            offset = at-self.base
            return self.image[offset] if 0 <= offset < len(self.image) else 0
        return sum(byte(address+i) << (8*i) for i in range(size))

    def write(self, address, value, size):
        for i in range(size):
            self.memory[(address+i)&0xffffffff] = (value >> (8*i)) & 255

    def run(self, args, z, flag):
        self.r[4:8] = args[:4]
        for i, value in enumerate(args[4:]):
            self.write(self.r[29]+16+4*i, value, 4)
        self.write(self.allocator, 0x80100000, 4)
        self.write(args[13]+4*z-0x180, 0xab345678, 4)
        # Use the independently stored native sine tables, not a Python formula.
        for _ in range(2000):
            if self.pc == 0x12345678:
                return (bytes(self.read(0x80100000+i, 1) for i in range(40)),
                        self.read(args[13]+4*z-0x180, 4), self.read(self.allocator, 4))
            word = self.read(self.pc, 4)
            op, rs, rt, rd, sh, fn = word>>26, (word>>21)&31, (word>>16)&31, (word>>11)&31, (word>>6)&31, word&63
            imm = signed(word & 65535, 16)
            a, b = self.r[rs], self.r[rt]
            target = self.pending
            self.pending = None
            if op == 0:
                if fn == 0: self.r[rd] = b << sh
                elif fn == 2: self.r[rd] = b >> sh
                elif fn == 3: self.r[rd] = signed(b) >> sh
                elif fn == 8: self.pending = a
                elif fn == 16: self.r[rd] = self.hi
                elif fn == 18: self.r[rd] = self.lo
                elif fn == 24:
                    product = signed(a)*signed(b)
                    self.lo, self.hi = product & 0xffffffff, (product >> 32)&0xffffffff
                elif fn == 26:
                    if b == 0: raise AssertionError('division by zero')
                    q = abs(signed(a)) // abs(signed(b))
                    if (signed(a)<0) != (signed(b)<0): q = -q
                    self.lo, self.hi = q&0xffffffff, (signed(a)-q*signed(b))&0xffffffff
                elif fn == 33: self.r[rd] = a+b
                elif fn == 35: self.r[rd] = a-b
                elif fn == 36: self.r[rd] = a&b
                elif fn == 37: self.r[rd] = a|b
                else: raise AssertionError((hex(self.pc), hex(word)))
            elif op == 3:
                self.r[31] = self.pc+8
                self.pending = ((self.pc+4)&0xf0000000)|((word&0x3ffffff)<<2)
            elif op in (1, 4, 5):
                take = signed(a)<0 if op == 1 else (a == b if op == 4 else a != b)
                if take: self.pending = self.pc+4+imm*4
            elif op == 9: self.r[rt] = a+imm
            elif op == 11: self.r[rt] = int(a < (imm&0xffffffff))
            elif op == 12: self.r[rt] = a & (word&65535)
            elif op == 13: self.r[rt] = a | (word&65535)
            elif op == 15: self.r[rt] = (word&65535)<<16
            elif op in (32, 33, 35, 36, 37):
                size = {32:1, 33:2, 35:4, 36:1, 37:2}[op]
                value = self.read((a+imm)&0xffffffff, size)
                self.r[rt] = signed(value, size*8) if op in (32, 33) else value
            elif op in (40, 41, 43): self.write((a+imm)&0xffffffff, b, {40:1,41:2,43:4}[op])
            else: raise AssertionError((hex(self.pc), hex(word)))
            self.r = [v&0xffffffff for v in self.r]
            self.r[0] = 0
            self.pc = target if target is not None else self.pc+4
            if self.pc in self.hooks:
                hook = self.hooks[self.pc]
                if hook == 'projection':
                    self.write(self.r[5], 0x00b000a0, 4)
                    self.write(self.r[6], 0, 4)
                    self.write(self.r[7], flag, 4)
                    self.r[2] = z&0xffffffff
                elif hook == 'poly':
                    self.write(self.r[4]+3, 9, 1)
                    self.write(self.r[4]+7, 0x2c, 1)
                elif hook == 'semi':
                    self.write(self.r[4]+7, self.read(self.r[4]+7, 1)|2, 1)
                self.pc = self.r[31]
        raise AssertionError('instruction budget exhausted')


class SpriteAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = (ROOT / '_work/mainexe/slpm.bin').read_bytes()
        cls.contract = json.loads((ROOT / '_work/frida/phase5/sprite-abi-contract.json').read_text())

    def test_clone_has_independently_pinned_hash_and_fifteen_changes(self):
        clone = adapter.build_audited_sprite_variant(self.main)
        self.assertEqual(hashlib.sha256(clone).hexdigest(),
                         'f8a677235f82ab418442593505ee63a538b9cc50d378980335da1d6b0a04dfa1')
        original = self.main[0x1f824:0x1fbec]
        self.assertEqual(sum(a != b for a, b in zip(struct.iter_unpack('<I', original),
                                                   struct.iter_unpack('<I', clone))), 15)

    def test_full_input_corruption_is_rejected(self):
        for offset in (0, 0x1f8e4, 0x1fa80, len(self.main)-1):
            with self.subTest(offset=offset):
                damaged = bytearray(self.main)
                damaged[offset] ^= 1
                with self.assertRaises(ValueError):
                    adapter.build_audited_sprite_variant(bytes(damaged))

    def test_truncated_input_is_rejected(self):
        with self.assertRaises(ValueError):
            adapter.build_audited_sprite_variant(self.main[:0x1fbeb])

    def test_body_guard_even_if_main_identity_is_updated(self):
        damaged = bytearray(self.main)
        damaged[0x1fa80] ^= 1
        with patch.object(adapter, 'MAIN_SHA256', hashlib.sha256(damaged).hexdigest()):
            with self.assertRaisesRegex(ValueError, 'Complete native sprite body'):
                adapter.build_audited_sprite_variant(bytes(damaged))

    def test_word_guard_even_if_both_hash_authorities_are_updated(self):
        damaged = bytearray(self.main)
        damaged[0x1f8e4] ^= 1
        with patch.object(adapter, 'MAIN_SHA256', hashlib.sha256(damaged).hexdigest()), \
                patch.object(adapter, 'BODY_SHA256', hashlib.sha256(damaged[0x1f824:0x1fbec]).hexdigest()):
            with self.assertRaisesRegex(ValueError, 'word mismatch'):
                adapter.build_audited_sprite_variant(bytes(damaged))

    def test_executed_jp_and_patched_packet_ot_equivalence(self):
        source = (ROOT / self.contract['inputs']['jp']['path']).read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), self.contract['inputs']['jp']['sha256'])
        target = bytearray(self.main)
        target[0x1f824:0x1fbec] = adapter.build_audited_sprite_variant(self.main)
        self.assertEqual(hashlib.sha256(source[2048+0x23d20:2048+0x240d4]).hexdigest(),
                         'f7c8d68a2de55e649f132b9419577257b8490bd80fbb0a7eeb9d80a02659eff9')
        # SDK call targets are read from independently pinned native instructions.
        def make(image, start, end, allocator, projection, poly, semi):
            hooks = {}
            for address in range(start, end, 4):
                word = struct.unpack_from('<I', image, address-0x80010000)[0]
                if word >> 26 == 3:
                    call = 0x80000000 | ((word&0x3ffffff)<<2)
                    hooks[call] = {projection:'projection',poly:'poly',semi:'semi'}.get(call, 'camera')
            return Machine(image, 0x80010000, start, hooks, allocator, 0)
        jp = source[2048:]
        # Actual JP SDK addresses obtained from source machine words (not adapter).
        for width, height, scale, angle, z, semi, flag in itertools.product(
                (0, 1, -1, 32767, -32768), (17, -23),
                (0, 4096, -4096, 0x7fffffff, -0x80000000), (0, 1023, 4095, 0x1001, -1),
                (95, 96, 4191, 4192), (0, 1, 3), (0, 0x80000000)):
            args = [128, 257, -1, 0x80170000, 253, 254, 0x9876,
                    width, height, 0x60, scale, angle, semi, 0x80120000]
            a = make(jp, 0x80033d20, 0x800340d4, 0x80052a74,
                     0x800474cc, 0x80048d3c, 0x80048c88)
            b = make(target, 0x8002f824, 0x8002fbec, 0x80051a88,
                     0x80044a04, 0x80049824, 0x80049754)
            with self.subTest(width=width,height=height,scale=scale,angle=angle,z=z,semi=semi,flag=flag):
                expected, actual = a.run(args,z,flag), b.run(args,z,flag)
                self.assertEqual(expected, actual)
                visible = 96 <= z <= 4191 and flag == 0
                self.assertEqual(actual[2], 0x80100028 if visible else 0x80100000)
                self.assertEqual(actual[1], 0xab100000 if visible else 0xab345678)
                if visible:
                    packet = actual[0]
                    self.assertEqual(packet[7], 0x2e if semi else 0x2c)
                    self.assertEqual(packet[0x14], (253+width-1)&255)
                    self.assertEqual(packet[0x1d], (254+height-1)&255)
                    self.assertEqual(struct.unpack_from('<H',packet,0x16)[0],
                                     (0x60 | ((semi-1)<<5))&65535 if semi else 0x60)

    def test_native_geometry_mutant_is_detected(self):
        clone = adapter.build_audited_sprite_variant(self.main)
        mutated = bytearray(self.main)
        mutated[0x1f824:0x1fbec] = clone
        # Reintroduce BAG2 vertical <<10, leaving the corrected denominator.
        struct.pack_into('<I', mutated, 0x1f9bc, 0x00021280)
        hooks = {0x800442a4:'camera', 0x80044334:'camera',
                 0x80044a04:'projection',0x80049824:'poly',0x80049754:'semi'}
        good = bytearray(self.main)
        good[0x1f824:0x1fbec] = clone
        args = [128,128,128,0x80170000,0,0,0,32,32,0x60,4096,0,0,0x80120000]
        results = [Machine(image,0x80010000,0x8002f824,hooks,0x80051a88,0).run(args,96,0)
                   for image in (good, mutated)]
        self.assertNotEqual(results[0], results[1])
