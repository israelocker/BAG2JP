"""Exercise the universal closing Pose selector against synthetic guest RAM."""
from pathlib import Path
import subprocess
import tempfile
import tomllib
import unittest

from tools.test.test_bag1_leash import ROOT, linux_path


class FinalPoseTest(unittest.TestCase):
    def test_overlay_preimages_and_registered_instruction_sites(self) -> None:
        """Pin the hook to native closing stores, not a global WAIT replacement."""
        overlay = (ROOT / 'assets/archive/system/005.dbi').read_bytes()
        for address, expected in ((0x8009CA18, 0x2403006A),
                                  (0x8009CA1C, 0xA4430018),
                                  (0x8009CA54, 0x2403006A),
                                  (0x8009CA58, 0xA443003C)):
            offset = 12 + address - 0x8008F890
            self.assertEqual(int.from_bytes(overlay[offset:offset + 4], 'little'), expected)
        source = (ROOT / 'mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_versions.c').read_text()
        for side in ('P1', 'P2'):
            self.assertTrue(
                f'FINAL_POSE_{side}_SITE, FINAL_POSE_{side}_WORD, b1v_final_pose_hook)' in source,
                f'Missing closing instruction callback for {side}')
        config = tomllib.loads((ROOT / 'patches/BAG2JP-game.toml').read_text())
        for site in ('0x8009CA1C', '0x8009CA58'):
            self.assertIn(site, config['recompiler']['mod_instruction_sites'])

    def test_selects_only_valid_holding_pose_without_character_filter(self) -> None:
        """A nonholding first Pose must fall back to the holding second Pose."""
        fixture = r'''
#include <stdint.h>
#include <string.h>
#include <assert.h>
static uint8_t ram[0x800000];
static uint32_t psx_mod_read_word(uint32_t a) {
    assert(a >= 0x80000000u && a <= 0x807ffffcu);
    uint32_t v; memcpy(&v, ram+a-0x80000000u, 4); return v;
}
static void put(uint32_t a, uint32_t v) { memcpy(ram+a-0x80000000u,&v,4); }
#include "bag2jp_final_pose.h"
struct CPUState { uint32_t gpr[32]; };
static int b1v_active=1;
static uint32_t b1v_frame;
#define b1v_log(...) ((void)0)
CALLBACK
int main(void) {
    const uint32_t actor=0x80200000u, frames=0x80210000u, bank=0x80211000u;
    ram[0x5181c+101]=67; ram[0x5181c+102]=68;
    put(actor+0x828,frames); put(actor+0x82c,bank);
    put(frames+67*2,60u|(55u<<16));
    put(bank+67*4,0x80212000u); put(bank+68*4,0x80213000u);
    ram[0x213005]=1;
    for (unsigned c=0;c<255;c++) {
        ram[actor-0x80000000u+4]=c;
        assert(final_pose_request(actor)==102);
    }
    ram[0x212005]=1; assert(final_pose_request(actor)==101);
    put(0x8005d3d4u,19); put(0x8005d3d8u,1); put(0x8005d3dcu,4);
    put(0x8005d2c4u,2); put(0x8005f808u,actor); put(0x8005f820u,actor);
    put(0x8009ca18u,0x2403006au); put(0x8009ca1cu,0xa4430018u);
    put(0x8009ca54u,0x2403006au); put(0x8009ca58u,0xa443003cu);
    assert(final_pose_closing_request(0x8009ca1cu,0x8005cf08u,106)==101);
    struct CPUState cpu={{0}};
    for (unsigned i=0;i<32;i++) cpu.gpr[i]=i+1000;
    cpu.gpr[2]=0x8005cf08u; cpu.gpr[3]=106;
    struct CPUState expected=cpu; expected.gpr[3]=101;
    b1v_final_pose_hook(&cpu,0x8009ca1cu);
    assert(memcmp(&cpu,&expected,sizeof cpu)==0);
    cpu.gpr[3]=106; expected=cpu; b1v_active=0;
    b1v_final_pose_hook(&cpu,0x8009ca1cu);
    assert(memcmp(&cpu,&expected,sizeof cpu)==0); b1v_active=1;
    put(0x8005f810u,actor); put(0x8005f8b8u,actor);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,106)==101);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,102)==102);
    assert(final_pose_closing_request(0x8009ca5cu,0x8005cf08u,106)==106);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf0cu,106)==106);
    put(0x8005d3e0u,3);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,106)==106);
    put(0x8005d3e0u,6);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,106)==106);
    put(0x8005d3e0u,0); put(0x8005d3dcu,3);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,106)==106);
    put(0x8005d3dcu,4); put(0x8005d3e4u,1);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,106)==106);
    put(0x8005d3e4u,0); put(0x8009ca54u,0);
    assert(final_pose_closing_request(0x8009ca58u,0x8005cf08u,106)==106);
    ram[0x212005]=0; ram[0x213005]=0; assert(final_pose_request(actor)==0);
    ram[0x213005]=1; put(frames+67*2,60); assert(final_pose_request(actor)==0);
    put(frames+67*2,60u|(55u<<16));
    put(bank+68*4,0x807ffffcu); assert(final_pose_request(actor)==0);
    assert(final_pose_request(actor+1)==0);
    assert(final_pose_request(0)==0);
    return 0;
}
'''
        production = (ROOT / 'mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_versions.c').read_text()
        callback = production[production.index('static void b1v_final_pose_hook('):]
        callback = callback[:callback.index('/* Before the native JAL')]
        fixture = fixture.replace('CALLBACK', callback).replace(
            'static uint32_t b1v_frame;', '')
        with tempfile.TemporaryDirectory(dir=ROOT / '_work') as temporary:
            folder = Path(temporary)
            source = folder / 'final_pose.c'
            source.write_text(fixture, encoding='utf-8')
            result = subprocess.run(
                ['wsl.exe', '-d', 'Ubuntu', '--exec', 'gcc', '-std=c11',
                 '-Wall', '-Wextra', '-Werror',
                 '-I' + linux_path(ROOT / 'mods-src/bag2jp.feature.bag1-content'),
                 linux_path(source), '-o', linux_path(folder / 'final_pose')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run(
                ['wsl.exe', '-d', 'Ubuntu', '--exec', linux_path(folder / 'final_pose')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
