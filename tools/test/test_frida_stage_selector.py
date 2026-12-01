"""Exercise the actual carousel callback; host-only, not rendered acceptance."""
from pathlib import Path
import re
import unittest

from tools.test import test_frida_stage_runtime as stage_runtime

ROOT = Path(__file__).resolve().parents[2]
SELECTOR = ROOT / 'mods-src/bag2jp.feature.bag1-content/bag2jp_stage_select.inc'
HEADER = SELECTOR.with_name('bag2jp_stage_select_patches.h')


class FridaStageSelectorTests(unittest.TestCase):
    """Keep native Sushi Planet distinct from the imported Frida stage."""

    def run_callback(self, checks: str) -> None:
        """Compile the unchanged production callback with bounded synthetic RAM."""
        source = SELECTOR.read_text(encoding='utf-8')
        callback = source[source.index('static void cs_stage_vblank(void) {'):
                          source.index('static void cs_stage_compose(void) {')]
        harness = r'''
#undef NDEBUG
#include <assert.h>
#include <stdint.h>
typedef struct { int kind, x, y, label_y, random; } CsStageView;
struct CPUState {uint32_t gpr[32];};
static CsStageView published;
static int s_enabled=1, cs_stage_assets_ready=1, cs_stage_patched;
static int s_have_glyphs=1, cs_stage_random_row;
static int row, chr, chosen_chr, chosen_version;
static int cs_screen_active(void) {return 1;}
static int cs_stage_patch(int wanted) {return wanted;}
static int bag2jp_bag1_has_version(int c) {(void)c;return 1;}
static void bag2jp_bag1_set_stage_choice(int c,int v) {chosen_chr=c;chosen_version=v;}
static void cs_stage_publish(CsStageView v) {published=v;}
static void cs_read_glyphs(void) {}
static uint32_t psx_mod_read_word(uint32_t a) {return a==0x80096f94u?2:0x80090000u;}
static uint8_t psx_mod_read_byte(uint32_t a) {
 return a==0x8009722Eu ? row : a==0x80097231u ? chr : 0;
}
static uint16_t psx_mod_read_half(uint32_t a) {(void)a;return 0;}
''' + HEADER.read_text(encoding='utf-8').replace('#pragma once', '') + callback + '\nint main(void) {\n' + checks + '\nreturn 0;\n}\n'
        stage_runtime.FridaStageRuntimeTests.compile_and_run(harness)

    def test_native_sushi_planet_keeps_native_label(self) -> None:
        """An explicit stock stage must not paint the FRIDA BAG1 replacement."""
        self.run_callback('row=2;chr=2;cs_stage_vblank();'
                          'assert(chosen_chr==2 && chosen_version==0);'
                          'assert(published.kind==0);')

    def test_dedicated_frida_bag1_row_exists(self) -> None:
        """Both regions need an actual explicit choice, not a renamed stock row."""
        self.run_callback('int found=0;chr=2;'
                          'for(row=0;row<=16;row++) {'
                          'cs_stage_vblank();'
                          'if(chosen_chr==2 && chosen_version==1) found++;}'
                          'assert(found==1);')

    def test_existing_heat_strike_gaso_rows_are_explicit(self) -> None:
        """Preserve existing adjacent native/alternate choices as the baseline."""
        self.run_callback('const int rows[]={0,1,4,5,11,12};'
                          'const int chars[]={0,0,1,1,9,9};'
                          'for(int i=0;i<6;i++) {row=rows[i];chr=chars[i];'
                          'cs_stage_vblank();assert(chosen_chr==chars[i]);'
                          'assert(chosen_version==(i%2));}')

    def test_frida_random_and_direct_choices_keep_stock_negative(self) -> None:
        """Both direct and random variants publish the matching choice/image."""
        self.run_callback('chr=2;row=15;cs_stage_vblank();'
                          'assert(chosen_chr==2 && chosen_version==1 && published.kind==7);'
                          'row=16;cs_stage_random_row=15;cs_stage_vblank();'
                          'assert(chosen_chr==2 && chosen_version==1 && published.random);'
                          'cs_stage_random_row=2;cs_stage_vblank();'
                          'assert(chosen_chr==2 && chosen_version==0 && published.kind==0);')

    def test_patch_tables_round_trip_and_fail_closed(self) -> None:
        """Exercise real patch/restore with sentinels and all cursor mappings."""
        source = SELECTOR.read_text(encoding='utf-8')
        patcher = source[source.index('static int cs_stage_patch(int expand) {'):
                         source.index('static void cs_stage_vblank(void) {')]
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
static uint32_t psx_mod_read_word(uint32_t a) {uint32_t v;assert(!(a&3));memcpy(&v,ram+off(a),4);return v;}
static void psx_mod_write_byte(uint32_t a,uint8_t v) {ram[off(a)]=v;writes++;}
static void psx_mod_write_code_word(uint32_t a,uint32_t v) {assert(!(a&3));memcpy(ram+off(a),&v,4);writes++;}
''' + HEADER.read_text(encoding='utf-8').replace('#pragma once', '') + patcher + r'''
static void setup(int cursor) {
 memset(ram,0xa5,sizeof ram);cs_stage_patched=0;
 for(unsigned i=0;i<sizeof cs_stage_patches/sizeof cs_stage_patches[0];i++)
  psx_mod_write_code_word(cs_stage_patches[i].addr,cs_stage_patches[i].stock);
 for(unsigned i=0;i<16;i++) {
  psx_mod_write_byte(0x800963d0+i,cs_stage_order_stock[i]);
  psx_mod_write_byte(0x800963e0+i,cs_stage_inverse_stock[i]);
 }
 psx_mod_write_byte(0x8009722e,cursor);psx_mod_write_byte(0x8009722f,cursor);writes=0;
}
int main(void) {
 const uint8_t expected[]={0,2,3,4,6,7,8,9,10,11,13,14,16};
 for(int cursor=0;cursor<=12;cursor++) {
  setup(cursor);assert(cs_stage_patch(1));
  assert(psx_mod_read_byte(0x8009722e)==expected[cursor]);
  assert(psx_mod_read_byte(0x8009722f)==expected[cursor]);
  assert(psx_mod_read_byte(0x800963cf)==0xa5 && psx_mod_read_byte(0x800963f0)==0xa5);
  /* Native RANDOM index16 is a READ of inverse[0], not an extra write. */
  assert(psx_mod_read_byte(0x800963d0+16)==0);
  for(unsigned chr=0;chr<12;chr++)
   assert(psx_mod_read_byte(0x800963d0+psx_mod_read_byte(0x800963e0+chr))==chr);
  unsigned before=writes;assert(cs_stage_patch(1));assert(writes==before);
  assert(cs_stage_patch(0));
  assert(psx_mod_read_byte(0x8009722e)==cursor && psx_mod_read_byte(0x8009722f)==cursor);
  for(unsigned i=0;i<16;i++) {
   assert(psx_mod_read_byte(0x800963d0+i)==cs_stage_order_stock[i]);
   assert(psx_mod_read_byte(0x800963e0+i)==cs_stage_inverse_stock[i]);
  }
 }
 for(unsigned row=0;row<17;row++) {
  setup(0);assert(cs_stage_patch(1));
  psx_mod_write_byte(0x8009722e,row);psx_mod_write_byte(0x8009722f,row);
  assert(cs_stage_patch(0));
  int stock=psx_mod_read_byte(0x8009722e);
  assert(stock>=0 && stock<=12);
  assert(cs_stage_order_stock[stock]==(row==16?0:cs_stage_order_expanded[row]));
 }
 setup(255);assert(cs_stage_patch(1));assert(psx_mod_read_byte(0x8009722e)==0);
 setup(0);ram[off(cs_stage_patches[0].addr)]^=1;assert(!cs_stage_patch(1) && !writes);
 setup(0);ram[off(0x800963e0)]^=1;assert(!cs_stage_patch(1) && !writes);
 setup(0);ram[off(0x800963df)]^=1;assert(!cs_stage_patch(1) && !writes);
 return 0;
}
'''
        stage_runtime.FridaStageRuntimeTests.compile_and_run(harness)

    def test_random_hook_bounds_and_native_label_isolation(self) -> None:
        """The new Frida row is not confused with RANDOM or native Sushi."""
        self.run_callback('struct CPUState cpu={0};cs_stage_patched=1;'
                          'cpu.gpr[2]=15;cs_stage_random_hook(&cpu,0);assert(cs_stage_random_row==15);'
                          'cpu.gpr[2]=16;cs_stage_random_hook(&cpu,0);assert(cs_stage_random_row==0);'
                          'cpu.gpr[2]=0xffffffff;cs_stage_random_hook(&cpu,0);assert(cs_stage_random_row==0);'
                          'for(unsigned i=0;i<=17;i++) {cpu.gpr[2]=i;cs_stage_name_hook(&cpu,0);'
                          'assert(cpu.gpr[2]==(i==16?12:i==12?16:i));}'
                          'chr=2;row=2;cpu.gpr[2]=123;cs_stage_heat_label_hook(&cpu,0);assert(cpu.gpr[2]==123);'
                          'row=15;cs_stage_heat_label_hook(&cpu,0);assert(cpu.gpr[2]==0x80090004u);'
                          'row=16;cpu.gpr[2]=123;cs_stage_heat_label_hook(&cpu,0);assert(cpu.gpr[2]==123);')

    def test_entry199_choice_is_region_independent_and_stock_overrides_character(self) -> None:
        """Use the real version decision and index, excluding ending execution."""
        versions = SELECTOR.with_name('bag2jp_bag1_versions.c').read_text(encoding='utf-8')
        wanted = versions[versions.index('static int b1v_wanted('):
                          versions.index('static int b1v_has_alt(uint32_t chr) {')]
        setter = versions[versions.index('void bag2jp_bag1_set_stage_choice('):
                          versions.index('void bag2jp_bag1_set_stage_version(')]
        index = SELECTOR.with_name('bag2jp_bag1_alt_index.h').read_text(encoding='utf-8')
        entry = re.search(r'\{199, 2, 3, ([^}]+)\}', index)
        self.assertIsNotNone(entry)
        values = [int(v.strip().rstrip('u'), 0) for v in entry.group(1).split(',')]
        # Both regional stage extents are present. Byte/content identity and song
        # selection belong to package/audio tests, not this selector seam.
        self.assertGreater(values[3], 0)
        self.assertGreater(values[5], 0)
        defines = '\n'.join(line for line in versions.splitlines()
                            if line.startswith('#define B1V_'))
        harness = r'''
#undef NDEBUG
#include <stdint.h>
#include <assert.h>
typedef struct {uint16_t entry;uint8_t chr,kind;} B1AltEntry;
static int b1v_force_stock,b1v_stage_choice_chr,b1v_stage_choice_version,b1v_stage_version;
static int b1v_version[12][2];
static int b1v_ending_side(uint32_t* c) {(void)c;return -1;}
static int b1v_side_of(uint32_t c) {(void)c;return 0;}
static uint32_t psx_mod_read_word(uint32_t a) {(void)a;return 0;}
static uint16_t psx_mod_read_half(uint32_t a) {(void)a;return 0;}
static uint8_t psx_mod_read_byte(uint32_t a) {(void)a;return 0;}
''' + defines + '\n' + wanted + setter + r'''
int main(void) {
 B1AltEntry stage={199,2,3};
 b1v_version[2][0]=b1v_version[2][1]=1;
 bag2jp_bag1_set_stage_choice(2,0);assert(b1v_wanted(&stage)==0);
 b1v_version[2][0]=b1v_version[2][1]=0;
 bag2jp_bag1_set_stage_choice(2,1);assert(b1v_wanted(&stage)==1);
 b1v_force_stock=1;assert(b1v_wanted(&stage)==0);
 return 0;
}
'''
        stage_runtime.FridaStageRuntimeTests.compile_and_run(harness)
