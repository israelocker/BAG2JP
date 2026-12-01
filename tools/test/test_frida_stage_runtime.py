"""Run the real stage shim/profile/duration functions against bounded host RAM."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class FridaStageRuntimeTests(unittest.TestCase):
    def test_native_stage_and_entry_are_distinct(self) -> None:
        """Verify selection, startup guards, restoration and duration write bounds."""
        source = (ROOT / 'mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_stage.c').read_text()
        shim = source[source.index('#define B1S_SHIM'):source.index('/* ---- song audio ---- */')]
        profiles = source[source.index('typedef struct {\n    uint8_t stage, channel, length_index;'):source.index('static int b1m_open(')]
        duration = source[source.index('#define B1M_SONG_LEN_TABLE'):source.index('/* Song names for settings.toml')]
        harness = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
static uint8_t ram[0x800000];
static unsigned writes;
static int alt199, alt197;
#define RAM(a) (ram+((a)&0x7fffff))
uint8_t psx_mod_read_byte(uint32_t a) {return *RAM(a);}
uint16_t psx_mod_read_half(uint32_t a) {uint16_t v;memcpy(&v,RAM(a),2);return v;}
uint32_t psx_mod_read_word(uint32_t a) {uint32_t v;memcpy(&v,RAM(a),4);return v;}
void psx_mod_write_byte(uint32_t a,uint8_t v) {*RAM(a)=v;writes++;}
void psx_mod_write_half(uint32_t a,uint16_t v) {memcpy(RAM(a),&v,2);writes++;}
void psx_mod_write_word(uint32_t a,uint32_t v) {memcpy(RAM(a),&v,4);writes++;}
int bag2jp_bag1_entry_is_alt(unsigned e) {return e==199?alt199:e==197?alt197:0;}
#define b1m_log(...) ((void)0)
''' + shim + profiles + duration + r'''
static void setup(unsigned id,int alt,int magic,unsigned root,unsigned mode) {
 psx_mod_write_word(0x8005D3D4,0);b1s_vblank();
 memset(ram,0,sizeof ram);memset(b1m_len_valid,0,sizeof b1m_len_valid);
 alt199=alt;alt197=alt;
 psx_mod_write_word(0x80089200,0x80200000);psx_mod_write_byte(0x80200000,id);
 psx_mod_write_word(0x8005D3D4,root);psx_mod_write_word(0x8005D2C4,mode);
 psx_mod_write_word(B1S_SHIM,magic?B1S_MAGIC:0);
 psx_mod_write_half(0x8005E2E8,256);psx_mod_write_word(0x8005E6F8,20000);
 psx_mod_write_half(0x8005E2D0,1);psx_mod_write_half(0x8005E658,100);
 memset(RAM(B1M_SONG_LEN_TABLE-2),0xA5,404);
 writes=0;
}
static void bounds(void) {
 assert(psx_mod_read_half(B1M_SONG_LEN_TABLE-2)==0xA5A5);
 for(unsigned i=16;i<=200;i++) assert(psx_mod_read_half(B1M_SONG_LEN_TABLE+2*i)==0xA5A5);
}
static void rejected(unsigned id,int alt,int magic,unsigned root,unsigned mode) {
 setup(id,alt,magic,root,mode);
 assert(b1m_stage_profile()==0);b1s_vblank();b1m_song_length();
 assert(writes==0);bounds();
}
int main(void) {
 setup(2,1,1,0x13,0);
 const B1MusicProfile* p=b1m_stage_profile();
 assert(p && p->stage==2 && p->channel==2 && p->length_index==2);
 assert(p->seconds==145 && !strcmp(p->name,"frida_game"));
 b1s_vblank();assert(psx_mod_read_byte(B1S_SHIM+8)==2);
 assert(psx_mod_read_byte(B1S_SHIM+9)==0);
 psx_mod_write_half(0x8005E2D0,2);psx_mod_write_half(0x8005E684,2);b1s_vblank();
 assert(psx_mod_read_word(B1S_SHIM+4)==0x11);
 b1m_song_length();assert(psx_mod_read_half(B1M_SONG_LEN_TABLE+4)==145);bounds();
 for(unsigned i=0;i<16;i++) if(i!=2) assert(psx_mod_read_half(B1M_SONG_LEN_TABLE+2*i)==0xA5A5);
 alt199=0;b1m_song_length();assert(psx_mod_read_half(B1M_SONG_LEN_TABLE+4)==0xA5A5);
 for(unsigned i=0;i<16;i++) assert(psx_mod_read_half(B1M_SONG_LEN_TABLE+2*i)==0xA5A5);
 rejected(2,0,1,0x13,0);rejected(2,1,0,0x13,0);
 rejected(199,1,1,0x13,0);rejected(199,0,1,0x13,0);
 rejected(2,1,1,0,0);rejected(2,1,1,0x19,2);rejected(2,1,1,0x17,4);
 setup(2,1,1,0x19,4);assert(b1m_stage_profile());b1s_vblank();assert(writes==0);
 setup(2,1,1,0x17,3);assert(b1m_stage_profile());b1s_vblank();assert(writes==0);
 setup(2,1,1,0x13,0);psx_mod_write_word(0x80089200,0);writes=0;
 assert(!b1m_stage_profile());b1s_vblank();b1m_song_length();assert(writes==0);
 const unsigned ids[]={0,1,9}, seconds[]={129,129,150};
 for(unsigned i=0;i<3;i++) {
  setup(ids[i],1,1,0x13,0);p=b1m_stage_profile();assert(p && p->stage==ids[i]);
  b1s_vblank();assert(psx_mod_read_byte(B1S_SHIM+8)==2);
  b1m_song_length();assert(psx_mod_read_half(B1M_SONG_LEN_TABLE+2*ids[i])==seconds[i]);bounds();
 }
 rejected(9,0,1,0x13,0);
 return 0;
}
'''
        self.compile_and_run(harness)
        # Score levels on the shared shim (Gas-O pattern): BAG2 dance level 2 -> 1,
        # dance level 4 -> 2, never down; a new match (root change) resets +8/+9;
        # stock Sushi Planet (entry 199 not ALT) never writes.
        levels = harness[:harness.index('int main(void) {')] + r'''
static void score(int32_t s) {psx_mod_write_word(0x8005E6F8,s);b1s_vblank();}
int main(void) {
 setup(2,1,1,0x13,0);psx_mod_write_word(0x8005E6F8,0);writes=0;
 score(0);assert(psx_mod_read_byte(B1S_SHIM+8)==0);
 score(9299);assert(psx_mod_read_byte(B1S_SHIM+8)==0);
 score(9300);assert(psx_mod_read_byte(B1S_SHIM+8)==1);
 score(18899);assert(psx_mod_read_byte(B1S_SHIM+8)==1);
 score(18900);assert(psx_mod_read_byte(B1S_SHIM+8)==2);
 score(0);assert(psx_mod_read_byte(B1S_SHIM+8)==2);
 assert(psx_mod_read_byte(B1S_SHIM+9)==0); /* +9 belongs to the DBI update helper */
 psx_mod_write_byte(B1S_SHIM+9,2);
 psx_mod_write_word(0x8005D3D4,0);b1s_vblank();psx_mod_write_word(0x8005D3D4,0x13);
 score(0);assert(psx_mod_read_byte(B1S_SHIM+8)==0 && psx_mod_read_byte(B1S_SHIM+9)==0);
 setup(2,0,1,0x13,0);score(20000);assert(writes==1);
 assert(psx_mod_read_byte(B1S_SHIM+8)==0 && psx_mod_read_word(B1S_SHIM+4)==0);
 return 0;
}
'''
        self.compile_and_run(levels)

    def test_st_frie_branches_only_on_levels_0_to_2(self) -> None:
        """ST_FRIE reads level 0x8006F638 at 8 sites and compares it with 1, <2, >0 or prev only."""
        dfs = ROOT / '_work/bag1jp_disc_full/STAGE/ST_FRIE.DFS'
        if not dfs.is_file():
            self.skipTest('local ST_FRIE.DFS unavailable')
        data = dfs.read_bytes()
        code, base = data[0x48 + 12:0x48 + 0x364F], 0x801DCDF8
        word = lambda a: int.from_bytes(code[a - base:a - base + 4], 'little')
        reads = [base + i for i in range(0, len(code) - 3, 4)
                 if word(base + i) & 0xFC00FFFF == 0x8000F638]
        self.assertEqual(reads, [0x801DD68C, 0x801DD6C0, 0x801DD76C, 0x801DE548,
                                 0x801DEC58, 0x801DF8CC, 0x801DFE00, 0x801DFE48])
        # Level constants used next to those reads (addiu 1/2, slti 2): nothing above 2.
        for site in reads:
            for a in range(site, site + 24, 4):
                w = word(a)
                if w >> 26 in (0x09, 0x0A):  # addiu / slti
                    self.assertLessEqual(w & 0xFFFF, 2, hex(a))
                    break

    @staticmethod
    def compile_and_run(harness: str) -> None:
        with tempfile.TemporaryDirectory(prefix='frida-stage-', dir=ROOT / '_work') as directory:
            out = Path(directory)
            (out / 'runtime.c').write_text(harness)
            path = '/mnt/' + out.drive[0].lower() + out.as_posix()[2:]
            subprocess.run(['wsl.exe', '-d', 'Ubuntu', '--exec', 'gcc', '-std=c11',
                            '-Wall', '-Werror', '-Wno-unused-variable', '-Wno-unused-function',
                            f'{path}/runtime.c', '-o', f'{path}/runtime'], check=True)
            subprocess.run(['wsl.exe', '-d', 'Ubuntu', '--exec', f'{path}/runtime'], check=True)
