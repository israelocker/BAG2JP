"""Execute the real ending vblank with host RAM/movie stubs (no game run)."""
import struct
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_endings.c'

# Immutable system/004 identity from ending-routing-seam.json, not stage data.
# Do not use the mutable movie-hold prologue as the only module proof.
SIGNATURES = {
    0x8009269C: 0x27BDFFE8,
    0x80092784: 0x0C00D0B7,
    0x80092788: 0xAC62923C,
    0x800928E4: 0x2402001B,
    0x800928E8: 0xAC62D3D4,
    0x80092A4C: 0x0C00D0B7,
    0x80092A50: 0x24040001,
}
MUTABLE_SIGNATURE_ADDRESSES = (
    0x80092B9C, 0x80099C20, 0x8009A508, 0x8009A558,
    0x80055318, 0x8005533C, 0x800929E0, 0x800929E4,
)


class FridaEndingGuardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Verify the fixture against the canonical overlay, not the production
        # predicate: a wrong guard cannot redefine the positive test authority.
        overlay = (ROOT / 'assets/archive/system/004.dbi').read_bytes()[12:]
        for address, word in SIGNATURES.items():
            actual, = struct.unpack_from('<I', overlay, address - 0x8008F890)
            if actual != word:
                raise AssertionError(f'system/004 authority mismatch at {address:08x}')
        source = SOURCE.read_text()
        data = (SOURCE.parent / 'bag2jp_bag1_ending_data.h').read_text()
        code = source[source.index('typedef struct { unsigned character;'):
                      source.index('static void ending_reset(void)')]
        fixture = '\n'.join(
            f'    psx_mod_write_word(0x{a:08x}u,0x{w:08x}u);'
            for a, w in SIGNATURES.items())
        harness = r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
static uint8_t ram[0x800000], before[0x800000];
static unsigned writes, code_writes, movie_starts, zero_models;
#define RAM(a) (ram+((a)&0x7fffff))
uint8_t psx_mod_read_byte(uint32_t a) { return *RAM(a); }
uint16_t psx_mod_read_half(uint32_t a) { uint16_t v; memcpy(&v,RAM(a),2); return v; }
uint32_t psx_mod_read_word(uint32_t a) { uint32_t v; memcpy(&v,RAM(a),4); return v; }
void psx_mod_write_byte(uint32_t a,uint8_t v) { ++writes; *RAM(a)=v; }
void psx_mod_write_half(uint32_t a,uint16_t v) { ++writes; memcpy(RAM(a),&v,2); }
void psx_mod_write_word(uint32_t a,uint32_t v) {
    ++writes;
    if ((a==0x8005531cu || a==0x80055340u) && !(v&0xffffu)) ++zero_models;
    memcpy(RAM(a),&v,4);
}
void psx_mod_write_code_word(uint32_t a,uint32_t v) { ++code_writes; psx_mod_write_word(a,v); }
int psx_mod_current_resource_path(const char* name,char* buf,size_t sz) {
    (void)name; snprintf(buf,sz,"/mock/movies"); return 1;
}
static int playing;
static char last_movie[256];
int bag2jp_movie_start(const char* path) {
    ++movie_starts; snprintf(last_movie,sizeof last_movie,"%s",path); playing=1; return 1;
}
int bag2jp_movie_playing(void) { return playing; }
void bag2jp_movie_stop(void) { playing=0; }
void bag2jp_movie_tick(void) {}
int bag2jp_bag1_has_version(int chr) { return chr==0 || chr==1 || chr==2 || chr==9; }
int bag2jp_bag1_get_version(int chr,int side) { return bag2jp_bag1_has_version(chr) && side<2; }
const char* SDL_GetBasePath(void) { return "/tmp/"; }
'''
        main = r'''
int main(int argc,char** argv) {
    assert(argc==7);
    unsigned chr=(unsigned)strtoul(argv[1],NULL,0);
    unsigned stage=(unsigned)strtoul(argv[2],NULL,0);
    unsigned bad=(unsigned)strtoul(argv[3],NULL,0);
    unsigned side=(unsigned)strtoul(argv[4],NULL,0);
    unsigned finish=(unsigned)strtoul(argv[5],NULL,0);
    unsigned changed=(unsigned)strtoul(argv[6],NULL,0);
    memset(ram,0xa5,sizeof ram);
    ending_activate();
FIXTURE
    /* Historical positive fixture: retain the pre-existing guard requirements
       too. These are not substitutes for immutable system/004 identity. */
    psx_mod_write_word(0x800929e0u,0x27bdff38u);
    psx_mod_write_word(0x800929e4u,0xafbf00c4u);
    psx_mod_write_word(0x80092b9cu,0x0c02486fu);
    psx_mod_write_word(0x80099c20u,0x8008fa20u);
    psx_mod_write_word(0x8009a508u,0x8008fc5cu);
    psx_mod_write_word(0x8009a558u,0x8008fc64u);
    psx_mod_write_half(0x80055318u,304);
    psx_mod_write_half(0x8005533cu,305);
    psx_mod_write_half(0x8005531cu,278);
    psx_mod_write_half(0x80055340u,279);
    psx_mod_write_byte(0x80089200u,(uint8_t)stage);
    psx_mod_write_word(0x8005d3d4u,0x1b);
    psx_mod_write_word(0x8005d2c4u,5);
    psx_mod_write_byte(0x8005e6c8u,(uint8_t)side);
    psx_mod_write_word(0x8005e6a0u+side*4,chr);
    psx_mod_write_half(0x8005e872u+side*8,0);
    if (bad) psx_mod_write_word(bad,psx_mod_read_word(bad)^1u);
    memcpy(before,ram,sizeof ram);
    writes=code_writes=zero_models=0;
    ending_vblank();
    if (bad) {
        /* Separate observable assertions: a movie rejection alone cannot hide
           writes, including writing a zero model and then restoring it. */
        assert(zero_models==0 && "never install model zero");
        assert(movie_starts==0 && "invalid module/profile must not start movie");
        assert(code_writes==0 && "invalid module/profile must not patch code");
        assert(writes==0 && "invalid module/profile must not mutate guest RAM");
        assert(memcmp(before,ram,sizeof ram)==0);
    } else {
        unsigned a=chr==0?95:chr==1?109:chr==2?93:89;
        unsigned b=chr==0?167:chr==1?181:chr==2?165:161;
        const char* movie=chr==0?"HEAT_END.mpg":chr==1?"STRI_END.mpg":
                          chr==2?"FRIE_END.mpg":"GAS_END.mpg";
        assert(movie_starts==1 && strstr(last_movie,movie));
        assert(code_writes>0);
        assert(psx_mod_read_half(0x80055318u+chr*2)==a);
        assert(psx_mod_read_half(0x8005533cu+chr*2)==b);
        assert(psx_mod_read_half(0x8005531au+chr*2)==
               (uint16_t)(before[(0x5531au+chr*2)]|before[(0x5531bu+chr*2)]<<8));
        assert(zero_models==0);
        if (finish) {
            /* Exact words installed by configure_dance, not a pristine overlay. */
            assert(psx_mod_read_word(0x80092b9cu)==0);
            assert(psx_mod_read_word(0x800929e0u)==0x03e00008u);
            assert(psx_mod_read_word(0x800929e4u)==0);
            assert(psx_mod_read_word(0x80099c20u+chr*4)==0x80096630u);
            assert(psx_mod_read_word(0x8009a508u+chr*4)==0x80096630u);
            assert(psx_mod_read_word(0x8009a558u+chr*4)==0x80096630u);
            if (changed) psx_mod_write_word(changed,psx_mod_read_word(changed)^1u);
            memcpy(before,ram,sizeof ram);
            writes=code_writes=0;
            playing=0;
            ending_vblank();
            if (changed) {
                assert(writes==0 && code_writes==0);
                assert(memcmp(before,ram,sizeof ram)==0);
            } else {
                assert(psx_mod_read_word(0x800929e0u)==0x27bdff38u &&
                       "movie completion must release native dance");
                assert(psx_mod_read_word(0x800929e4u)==0xafbf00c4u);
                assert(psx_mod_read_word(0x80092b9cu)==0);
                psx_mod_write_word(0x8005d3d4u,0);
                ending_vblank();
                assert(psx_mod_read_word(0x80092b9cu)==0x0c02486fu);
                assert(psx_mod_read_word(0x80099c20u)==0x8008fa20u);
                assert(psx_mod_read_half(0x80055318u)==304);
            }
        }
    }
    return 0;
}
'''.replace('FIXTURE', fixture)
        out = ROOT / '_work/endings-tests/frida-guards'
        out.mkdir(parents=True, exist_ok=True)
        (out / 'frida_guards.c').write_text(harness + data + code + main)
        path = '/mnt/d/' + out.as_posix()[3:]
        cls.binary = f'{path}/frida_guards'
        subprocess.run(['wsl.exe', '-d', 'Ubuntu', '--exec', 'gcc', '-std=c11',
                        '-Wall', '-Werror', '-Wno-unused-const-variable',
                        f'{path}/frida_guards.c', '-o', cls.binary], check=True)

    def run_case(self, chr, stage, bad=0, side=0, finish=0, changed=0):
        result = subprocess.run(
            ['wsl.exe', '-d', 'Ubuntu', '--exec', self.binary,
             str(chr), str(stage), str(bad), str(side), str(finish), str(changed)],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_bad_module_fails_closed_regardless_of_stage(self):
        for stage in (0, 9, 199, 255):
            for address in (*SIGNATURES, *MUTABLE_SIGNATURE_ADDRESSES):
                with self.subTest(stage=stage, signature=hex(address)):
                    self.run_case(1, stage, address)

    def test_frida_profile_uses_her_normal_dance_models(self):
        # Owner 2026-11-29: Ending View and campaign. 93/165 are 0x80055258[2]
        # and its costume B row (+72), as Heat 95/167, Strike 109/181, Gas-O 89/161.
        source = SOURCE.read_text()
        self.assertIn('{2, {93,165}, "FRIE_END.mpg"}', source)
        # A placeholder row must still fail closed (no zero model is installed).
        self.assertIn('if (!profiles[i].models[0] || !profiles[i].models[1]) return;', source)

    def test_movie_completion_releases_all_profiles_and_restores_on_exit(self):
        for chr in (0, 1, 2, 9):
            for side in (0, 1):
                with self.subTest(chr=chr, side=side):
                    self.run_case(chr, 199, side=side, finish=1)

    def test_movie_completion_rejects_changed_overlay_or_owned_words(self):
        for chr in (0, 1, 2, 9):
            for address in (*SIGNATURES, *MUTABLE_SIGNATURE_ADDRESSES):
                with self.subTest(chr=chr, address=hex(address)):
                    self.run_case(chr, 199, finish=1, changed=address)

    def test_signed_module_keeps_existing_characters_working(self):
        for chr in (0, 1, 2, 9):
            for stage in (0, 9, 199):
                for side in (0, 1):
                    with self.subTest(chr=chr, stage=stage, side=side):
                        self.run_case(chr, stage, side=side)


if __name__ == '__main__':
    unittest.main()
