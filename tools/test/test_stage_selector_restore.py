"""Host-only selector authority guards, not atomic savestate-load validation."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.test import test_frida_stage_runtime as stage_runtime

REL = 'mods-src/bag2jp.feature.bag1-content/'
HEADER = ROOT / REL / 'bag2jp_stage_select_patches.h'
SOURCE = ROOT / REL / 'bag2jp_stage_select.inc'


class SelectorRestoreRepro(unittest.TestCase):
    def probe(self, version: int, latch: int, row: int, assertion: str) -> None:
        """Run actual patcher against stock(0), legacy(1), new(2), corrupt(3) RAM."""
        source = SOURCE.read_text(encoding='utf-8')
        patcher = source[source.index('static int cs_stage_patch(int expand) {'):
                         source.index('static void cs_stage_vblank(void) {')]
        old = subprocess.run(['git', '-C', str(ROOT), 'show',
                              'e7157a2:' + REL + 'bag2jp_stage_select_patches.h'],
                             check=True, capture_output=True, text=True).stdout
        old = old.replace('#pragma once', '').replace('CsStagePatch', 'OldStagePatch')
        old = old.replace('cs_stage_', 'old_stage_')
        harness = r'''
#undef NDEBUG
#include <assert.h>
#include <stdint.h>
#include <string.h>
static uint8_t ram[0x10000];
static int cs_stage_patched;
static unsigned writes;
#define cs_log(...) ((void)0)
static unsigned off(uint32_t a) {assert(a>=0x80090000 && a<0x800a0000);return a-0x80090000;}
static uint8_t psx_mod_read_byte(uint32_t a) {return ram[off(a)];}
static uint32_t psx_mod_read_word(uint32_t a) {uint32_t v;memcpy(&v,ram+off(a),4);return v;}
static void psx_mod_write_byte(uint32_t a,uint8_t v) {ram[off(a)]=v;writes++;}
static void psx_mod_write_code_word(uint32_t a,uint32_t v) {memcpy(ram+off(a),&v,4);writes++;}
''' + HEADER.read_text(encoding='utf-8').replace('#pragma once', '') + old + patcher + r'''
static void setup(int version,int latch,int row) {
 memset(ram,0,sizeof ram);cs_stage_patched=latch;
 for(unsigned i=0;i<sizeof cs_stage_patches/sizeof cs_stage_patches[0];i++) {
  uint32_t word=version==1?old_stage_patches[i].expanded:
                version>=2?cs_stage_patches[i].expanded:cs_stage_patches[i].stock;
  psx_mod_write_code_word(cs_stage_patches[i].addr,word);
 }
 const uint8_t* order=version==1?old_stage_order_expanded:
                       version>=2?cs_stage_order_expanded:cs_stage_order_stock;
 const uint8_t* inv=version==1?old_stage_inverse_expanded:
                     version>=2?cs_stage_inverse_expanded:cs_stage_inverse_stock;
 for(unsigned i=0;i<16;i++) {
  psx_mod_write_byte(0x800963d0+i,order[i]);
  psx_mod_write_byte(0x800963e0+i,inv[i]);
 }
 psx_mod_write_byte(0x8009722e,row);psx_mod_write_byte(0x8009722f,row);
 if(version==3) ram[off(0x800963df)]^=0x80;
 writes=0;
}
int main(void) {
''' + f'setup({version},{latch},{row});\n' + assertion + '\nreturn 0;\n}\n'
        stage_runtime.FridaStageRuntimeTests.compile_and_run(harness)

    def test_legacy_random_with_stale_latch_must_not_be_accepted_as_frida(self) -> None:
        self.probe(1, 1, 15, 'assert(!cs_stage_patch(1));assert(!writes);')

    def test_corrupt_unknown_authority_with_stale_latch_must_fail_closed(self) -> None:
        self.probe(3, 1, 15, 'assert(!cs_stage_patch(1));assert(!writes);')

    def test_current_frida_without_latch_must_be_recognized_without_remap(self) -> None:
        self.probe(2, 0, 15, 'assert(cs_stage_patch(1));assert(psx_mod_read_byte(0x8009722e)==15);')

    def test_current_random_without_latch_must_be_recognized_without_remap(self) -> None:
        self.probe(2, 0, 16, 'assert(cs_stage_patch(1));assert(psx_mod_read_byte(0x8009722e)==16);')

    def test_legacy_without_latch_is_already_rejected_without_writes(self) -> None:
        self.probe(1, 0, 15, 'assert(!cs_stage_patch(1));assert(!writes);')

    def test_all_legacy_rows_are_rejected_without_guest_writes(self) -> None:
        self.probe(1, 0, 0, 'for(int row=0;row<16;row++) {setup(1,1,row);'
                   'assert(!cs_stage_patch(1));assert(!writes);assert(!cs_stage_patched);'
                   'assert(psx_mod_read_byte(0x8009722e)==row);'
                   'assert(psx_mod_read_byte(0x8009722f)==row);}')

    def test_new_frida_random_and_sushi_rows_preserved_for_either_latch(self) -> None:
        self.probe(2, 0, 2, 'const int rows[]={2,15,16};'
                   'for(int latch=0;latch<2;latch++) for(unsigned i=0;i<3;i++) {'
                   'setup(2,latch,rows[i]);assert(cs_stage_patch(1));assert(!writes);'
                   'assert(psx_mod_read_byte(0x8009722e)==rows[i]);'
                   'assert(psx_mod_read_byte(0x8009722f)==rows[i]);}')

    def test_mixed_opcode_authority_is_rejected_without_writes(self) -> None:
        self.probe(2, 1, 15, 'for(unsigned i=0;i<sizeof cs_stage_patches/sizeof cs_stage_patches[0];i++) {'
                   'if(cs_stage_patches[i].stock==cs_stage_patches[i].expanded) continue;'
                   'setup(2,1,15);psx_mod_write_code_word(cs_stage_patches[i].addr,cs_stage_patches[i].stock);'
                   'writes=0;assert(!cs_stage_patch(1));assert(!writes);assert(!cs_stage_patched);}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
