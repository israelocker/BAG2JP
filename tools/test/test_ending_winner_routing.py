"""Execute the actual versions TU at its registered native-loader entry seam."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.workflow.project_config import load_config, require_paths, require_values, to_wsl_path

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / 'mods-src/bag2jp.feature.bag1-content'

C_MAIN = r'''
static const uint32_t guards[][2] = {
 {0x800342dc,0x27bdffb0},{0x800342e0,0xafbf004c},{0x800342e4,0xafbe0048},
 {0x8009269c,0x27bdffe8},{0x80092784,0x0c00d0b7},{0x80092788,0xac62923c},
 {0x800928e4,0x2402001b},{0x800928e8,0xac62d3d4},
 {0x80092a4c,0x0c00d0b7},{0x80092a50,0x24040001}};
static void setup(int pair, int side, int costume) {
 memset(ram,0,sizeof ram); b1v_reset(); activate();
 memset(b1v_bag2_off,0,sizeof b1v_bag2_off);
 b1v_force_stock=0; b1v_version[2][0]=pair>>1; b1v_version[2][1]=pair&1;
 psx_mod_write_word(0x8005d410,TABLE); psx_mod_write_word(TABLE,0x5f324644);
 psx_mod_write_word(TABLE+4,400);
 for(unsigned i=0;i<sizeof b1_alt_entries/sizeof b1_alt_entries[0];++i){
  const B1AltEntry* e=&b1_alt_entries[i];
  psx_mod_write_word(df2(e->entry),e->off);psx_mod_write_word(df2(e->entry)+4,e->size);
 }
 for(unsigned i=0;i<sizeof guards/sizeof guards[0];++i)
  psx_mod_write_word(guards[i][0],guards[i][1]);
 psx_mod_write_word(B1V_ROOT,0x1b); psx_mod_write_half(B1V_GAME_MODE,5);
 psx_mod_write_byte(B1V_HUMAN_SIDE,(uint8_t)side);
 psx_mod_write_word(B1V_CHAR_P1,2); psx_mod_write_word(B1V_CHAR_P1+4,2);
 psx_mod_write_byte(0x8005e668+side,(uint8_t)costume);
 psx_mod_write_byte(B1V_SELECTED,(uint8_t)(2|(costume<<5)));
 psx_mod_write_byte(B1V_SELECTED+1,18);
 psx_mod_write_word(B1R_RAM_SIZE_WORD,B1R_RAM_8MB);
 psx_mod_write_word(B1R_BASE_P1,0x8009cb58);
 psx_mod_write_word(B1R_BASE_P2,0x80113df4);
 psx_mod_write_word(0x80089218,0x8009cb58);
 psx_mod_write_word(df2(260),0x123456);psx_mod_write_word(df2(260)+4,777);
 psx_mod_write_word(0x800552e8,0x345678);
}
static void loader(unsigned state, uint32_t ra, unsigned argument) {
 struct CPUState cpu={0},before;
 for(unsigned i=0;i<32;++i)cpu.gpr[i]=0x100+i;
 cpu.gpr[4]=argument;cpu.gpr[31]=ra;before=cpu;
 psx_mod_write_byte(B1R_LOADER_STATE,(uint8_t)state);
 unsigned frame=b1v_frame;
 assert(loader_entry);loader_entry(&cpu,0x800342dc);
 assert(memcmp(&cpu,&before,sizeof cpu)==0 && b1v_frame==frame);
 /* Original addiu sp,sp,-80 remains the dispatcher's job. */
 assert(psx_mod_read_word(0x800342dc)==0x27bdffb0);
}
static void expected(int pair,int side,enum Route regional) {
 for(unsigned kind=0;kind<2;++kind){
  const unsigned ids[2][4]={{57,93,129,165},{58,94,130,166}};
  for(unsigned i=0;i<4;++i)expect_route(indexed(ids[kind][i],kind),
    ((side<0)?(kind?(pair&1):(pair>>1)):(side?(pair&1):(pair>>1)))?regional:STOCK);
 }
 assert(psx_mod_read_word(df2(260))==0x123456);
 assert(psx_mod_read_word(df2(260)+4)==777);
 assert(psx_mod_read_word(0x800552e8)==0x345678);
 assert(b1v_version[2][0]==(pair>>1) && b1v_version[2][1]==(pair&1));
}
int main(int argc,char**argv){
 (void)bag2jp_strike_shot_tick;(void)read_pack;
 assert(argc==2);model_region=argv[1];
 enum Route regional=strcmp(model_region,"japanese")==0?JP:USA;
 assert(activate&&restore&&vblank&&pack_read&&loader_entry);
 for(int pair=0;pair<4;++pair)for(int side=0;side<2;++side)for(int costume=0;costume<2;++costume){
  setup(pair,side,costume);loader(0,0x80092a54,1);expected(pair,side,regional);
  assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
  vblank();expected(pair,side,regional);loader(1,0x80092a54,1);expected(pair,side,regional);
  assert(psx_mod_read_word(B1R_BASE_P1)==((side?(pair&1):(pair>>1))?0x80200000:0x8009cb58));
  assert(psx_mod_read_word(B1R_BASE_P2)==0x80113df4);
  assert(psx_mod_read_word(0x80089218)==0x8009cb58);
  restore();loader(6,0x80092a54,1);expected(pair,side,regional);
  psx_mod_write_word(B1V_ROOT,0x21);loader(0,0x80012345,1);expected(pair,-1,regional);
 }
 const unsigned states[]={0,1,5,6,7,8,12};
 const uint32_t bases[]={0x8009cb58,0x80200000,0,0x90000000};
 for(unsigned i=0;i<7;++i)for(unsigned j=0;j<4;++j)for(unsigned mb=0;mb<2;++mb){
  setup(1,1,0);psx_mod_write_word(B1R_BASE_P1,bases[j]);
  if(!mb)psx_mod_write_word(B1R_RAM_SIZE_WORD,0x200000);
  loader(states[i],0x80092a54,1);
  int move=mb&&j==0&&states[i]>=1&&states[i]<=6;
  assert(psx_mod_read_word(B1R_BASE_P1)==(move?0x80200000:bases[j]));
  assert(psx_mod_read_word(B1R_BASE_P2)==0x80113df4);
  assert(psx_mod_read_word(0x80089218)==0x8009cb58);
 }
 /* Every immutable overlay sentinel independently rejects winner ownership. */
 for(unsigned i=3;i<sizeof guards/sizeof guards[0];++i){
  setup(1,1,0);psx_mod_write_word(guards[i][0],0);
  loader(6,0x80092a54,1);expected(1,-1,regional);
  assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
 }
 const uint32_t neg[][2]={{B1V_ROOT,0x1a},{B1V_ROOT,0x18},{B1V_ROOT,0x21},{B1V_ROOT,7},
 {B1V_GAME_MODE,2},{B1V_HUMAN_SIDE,2},{B1V_HUMAN_SIDE,255},
 {B1V_CHAR_P1+4,18},{B1V_CHAR_P1+4,3},{0x8005e668,0x200},
 {B1V_SELECTED,0x1203},{B1V_SELECTED,0x1102}};
 for(unsigned i=0;i<sizeof neg/sizeof neg[0];++i){
  setup(1,1,0);psx_mod_write_word(neg[i][0]&~3u,neg[i][1]);
  loader(6,0x80092a54,1);expected(1,-1,regional);
  assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
 }
 setup(1,1,0);loader(6,0x80012345,1);assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
 setup(1,1,0);b1v_force_stock=1;loader(6,0x80092a54,1);expect_route(indexed(57,0),STOCK);
 setup(1,1,0);b1v_reset();loader(6,0x80092a54,1);expect_route(indexed(57,0),STOCK);
 setup(1,1,0);loader(6,0x80092a54,0);expect_route(indexed(57,0),STOCK);
 setup(1,1,0);psx_mod_write_word(0x8005d410,0);loader(6,0x80092a54,1);
 expect_route(indexed(57,0),STOCK);assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
 setup(1,1,0);psx_mod_write_word(TABLE,0);loader(6,0x80092a54,1);expect_route(indexed(57,0),STOCK);
 setup(1,1,0);psx_mod_write_word(TABLE+4,57);loader(6,0x80092a54,1);expect_route(indexed(57,0),STOCK);
 /* Added after the first RED freeze: stronger isolation, never weaker assertions. */
 setup(1,1,0);loader(1,0x80012345,1);
 assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
 for(unsigned i=0;i<3;++i){
  setup(1,1,0);psx_mod_write_word(guards[i][0],0);
  struct CPUState cpu={0};cpu.gpr[4]=1;cpu.gpr[31]=0x80092a54;
  psx_mod_write_byte(B1R_LOADER_STATE,6);loader_entry(&cpu,0x800342dc);
  expect_route(indexed(57,0),STOCK);
  assert(psx_mod_read_word(B1R_BASE_P1)==0x8009cb58);
 }
 setup(1,1,0);psx_mod_write_word(B1V_ROOT,0x21);loader(0,0x80012345,1);
 uint32_t ordinary[sizeof b1_alt_entries/sizeof b1_alt_entries[0]][2];
 for(unsigned i=0;i<sizeof b1_alt_entries/sizeof b1_alt_entries[0];++i){
  ordinary[i][0]=psx_mod_read_word(df2(b1_alt_entries[i].entry));
  ordinary[i][1]=psx_mod_read_word(df2(b1_alt_entries[i].entry)+4);
 }
 psx_mod_write_word(B1V_ROOT,0x1b);loader(0,0x80092a54,1);
 for(unsigned i=0;i<sizeof b1_alt_entries/sizeof b1_alt_entries[0];++i)
  if(b1_alt_entries[i].chr!=2 || b1_alt_entries[i].kind>=2){
   assert(psx_mod_read_word(df2(b1_alt_entries[i].entry))==ordinary[i][0]);
   assert(psx_mod_read_word(df2(b1_alt_entries[i].entry)+4)==ordinary[i][1]);
  }
 /* The existing read observer must see the synchronous chosen pack, not a table write. */
 psx_mod_write_word(READ_SITE-4,0x3c028006);psx_mod_write_word(READ_SITE,READ_WORD);
 psx_mod_write_word(READ_SITE+4,0x8c92000c);
 assert(!b1load_hud_loaded_alt(57));read_pack(57);assert(b1load_hud_loaded_alt(57));
 restore();assert(!b1load_hud_loaded_alt(57));
 /* Movie hold and overlay callback changes cannot invalidate immutable identity. */
 setup(1,1,0);psx_mod_write_word(0x800929e0,0x03e00008);
 psx_mod_write_word(0x800929e4,0);loader(0,0x80092a54,1);expected(1,1,regional);
 for(unsigned state=0;state<=7;++state){
  setup(1,1,0);restore();loader(state,0x80092a54,1);expected(1,1,regional);
  assert(psx_mod_read_word(B1R_BASE_P1)==(state>=1&&state<=6?0x80200000:0x8009cb58));
 }
 puts("Ending winner matrix and native pre-VBlank seam: OK");return 0;
}
'''


class EndingWinnerRoutingTest(unittest.TestCase):
    """Reuse the adjacent full-TU fixture, replacing only its scenario/observer."""

    def test_native_loader_before_vblank(self) -> None:
        """Compile real C; assert routing, guards, restoration and relocation timing."""
        config = load_config(repo_root=ROOT)
        build, work = require_paths(config, ('paths.build_root', 'paths.work_root'))
        distro, mount = require_values(config, ('wsl.distribution', 'wsl.mount_root'))
        wsl = ['wsl.exe', '-d', distro, '--exec']

        def linux(path: Path) -> str:
            return to_wsl_path(path, mount_root=mount)

        fixture = (ROOT / 'tools/test/frida_routing_harness.c').read_text(encoding='utf-8')
        fixture = fixture[:fixture.index('int main(int argc, char** argv)')]
        fixture = fixture.replace('static PSXModFunctionEntryCallback pack_read;',
                                  'static PSXModFunctionEntryCallback pack_read, loader_entry;')
        fixture = fixture.replace('check_plugin(id);\n    if (address == READ_SITE)',
                                  'check_plugin(id);\n    if (address == 0x800342dc) { '
                                  'assert(expected == 0x27bdffb0); loader_entry = cb; }\n'
                                  '    if (address == READ_SITE)')
        with tempfile.TemporaryDirectory(prefix='ending-winner-', dir=work) as directory:
            source = Path(directory) / 'test.c'
            binary = Path(directory) / 'test'
            source.write_text(fixture + C_MAIN, encoding='utf-8', newline='\n')
            result = subprocess.run([
                *wsl, 'gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections',
                '-I' + linux(build / 'psxrecomp/runtime/include'),
                '-I' + linux(build / 'build-win-codex/_deps/sdl3-src/include'),
                '-I' + linux(MOD), linux(source), '-o', linux(binary),
            ], capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for region in ('international', 'japanese'):
                with self.subTest(region=region):
                    result = subprocess.run([
                        *wsl, 'sh', '-c', 'ulimit -c 0; exec "$@"',
                        'ending-winner', linux(binary), region,
                    ], capture_output=True, text=True, timeout=15)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
