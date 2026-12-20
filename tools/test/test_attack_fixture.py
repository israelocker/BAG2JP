"""Compile the attack-input seam and check all write guards."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class AttackFixtureTests(unittest.TestCase):
    def test_ordered_duel_ignores_e0_and_preserves_guards_and_schedule(self) -> None:
        """Exercise the helper only; callback site/under-attack checks are external."""
        header = ROOT / 'mods-src/bag2jp.debug.anim-trace/bag2jp_attack_fixture.h'
        self.assertIn('bag2_ordered_duel_fixture_tick', header.read_text())
        out = ROOT / '_work/character_import/heat/ordered-duel-tests'
        out.mkdir(parents=True, exist_ok=True)
        source = '''#include <stdint.h>
#undef NDEBUG
#include <assert.h>
static unsigned writes, busy, e0=25, bad_address, bad_value, selected_side;
uint32_t psx_mod_read_word(uint32_t a) {
 if(a==bad_address) return bad_value;
 switch(a) {
 case 0x8004E2D8:return 0x54535542; case 0x8004E2DC:return 0x4D5F415F;
 case 0x8005D3D4:return 19; case 0x8005D2C4:return 2; case 0x8005D3D8:return 1;
 case 0x8005D3DC:return 3; case 0x8005D3E0:return e0; case 0x8009B084:return 0xAC510020;
 case 0x8005E6A0:return 0; case 0x8005E6A4:return 1;
 default: assert(a==0x8005E754 || a==0x8005E786 || a==0x8005E748 || a==0x8005E77A);return busy;
 }
}
uint16_t psx_mod_read_half(uint32_t a){(void)a;return 0;}
void psx_mod_write_half(uint32_t a,uint16_t v){
 const uint32_t offsets[]={8,12,20}, values[]={0,0,0x6e};
 assert(a==0x8005CF08+selected_side*0x24+offsets[writes%3]);
 assert(v==values[writes%3]);writes++;
}
''' + f'#include "{header.as_posix()}"\n' + '''
int main(void){
 /* Native DC=3 can retain E0=25; no E0 writes are permitted. */
 const uint32_t e0_values[]={25,0,3,91};
 for(unsigned i=0;i<4;i++){
  Bag2OrderedDuel ready={0,100};e0=e0_values[i];writes=0;
  assert(bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,100,&ready));
  assert(ready.count==1 && ready.next_frame==580 && writes==3);
  writes=0;
  assert(bag2_side_attack_fixture_tick(1,0,0x8005CF08,0)==(e0==3));
  assert(writes==(e0==3?3u:0u));
 }
 e0=25;writes=0;
 const uint32_t negatives[][2]={
  {0x8004E2D8,0},{0x8004E2DC,0},{0x8005D3D4,18},{0x8005D2C4,1},
  {0x8005D3D8,0},{0x8005D3DC,2},{0x8005D3DC,4},{0x8005D3DC,7},
  {0x8009B084,0},{0x8005E748,1},{0x8005E77A,1},
  {0x8005E754,1},{0x8005E786,1}
 };
 for(unsigned i=0;i<sizeof negatives/sizeof negatives[0];i++){
  Bag2OrderedDuel denied={0,100};bad_address=negatives[i][0];bad_value=negatives[i][1];
  assert(!bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,100,&denied));
  assert(denied.count==0 && denied.next_frame==100 && writes==0);
 }
 bad_address=0;
 for(unsigned p=0;p<2;p++){
  for(unsigned flag=0;flag<2;flag++){
   Bag2OrderedDuel masked={0,0};
   bad_address=(flag?0x8005E754:0x8005E748)+p*0x32;
   bad_value=flag?0xffffff00:0xffff0000;
   assert(bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,100,&masked));
   assert(masked.count==1 && masked.next_frame==580 && writes==3);writes=0;
  }
 }
 bad_address=0;
 Bag2OrderedDuel state={0,0};
 assert(!bag2_ordered_duel_fixture_tick(0,0,0x8005CF08,100,&state));
 assert(!bag2_ordered_duel_fixture_tick(1,1,0x8005CF2C,100,&state));
 assert(!bag2_ordered_duel_fixture_tick(1,2,0x8005CF50,100,&state));
 assert(!bag2_ordered_duel_fixture_tick(1,0,0x8005CF2C,100,&state));
 assert(state.count==0 && state.next_frame==0 && writes==0);
 busy=1;assert(!bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,100,&state));
 assert(state.count==0 && writes==0);busy=0;
 assert(bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,100,&state));
 assert(state.count==1 && writes==3);
 assert(!bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,579,&state));
 assert(state.count==1 && state.next_frame==580 && writes==3);
 assert(bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,580,&state));
 assert(state.count==2 && writes==6);
 assert(!bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,1060,&state));
 assert(state.count==2 && state.next_frame==1060 && writes==6);selected_side=1;
 assert(bag2_ordered_duel_fixture_tick(1,1,0x8005CF2C,1060,&state));
 assert(bag2_ordered_duel_fixture_tick(1,1,0x8005CF2C,1540,&state));
 assert(state.count==4 && state.next_frame==2020 && writes==12);
 assert(!bag2_ordered_duel_fixture_tick(1,1,0x8005CF2C,3000,&state));
 assert(!bag2_ordered_duel_fixture_tick(1,0,0x8005CF08,3000,&state));
 assert(writes==12);return 0;
}
'''
        source = source.replace(header.as_posix(), '/mnt/d/' + header.as_posix()[3:])
        (out / 'test.c').write_text(source)
        linux = '/mnt/d/' + out.as_posix()[3:]
        prefix = ['wsl.exe', '-d', 'Ubuntu', '--exec']
        subprocess.run(prefix + ['gcc', '-Wall', '-Wextra', '-Werror', linux + '/test.c', '-o', linux + '/test'], check=True)
        subprocess.run(prefix + [linux + '/test'], check=True)

    def test_both_sides_keep_independent_attack_guards(self):
        header = ROOT / 'mods-src/bag2jp.debug.anim-trace/bag2jp_attack_fixture.h'
        out = ROOT / '_work/character_import/heat/duel-fixture-tests'
        out.mkdir(parents=True, exist_ok=True)
        source = '''#include <stdint.h>
#include <assert.h>
static unsigned side, writes, blocked;
uint32_t psx_mod_read_word(uint32_t a) {
 switch(a) {
 case 0x8004E2D8:return 0x54535542; case 0x8004E2DC:return 0x4D5F415F;
 case 0x8005D3D4:return 19; case 0x8005D2C4:return 2; case 0x8005D3D8:return 1;
 case 0x8005D3DC:case 0x8005D3E0:return 3; case 0x8009B084:return 0xAC510020;
 case 0x8005E6A0:return 0; case 0x8005E6A4:return 1;
 default: assert(a==0x8005E754+side*0x32 || a==0x8005E748+side*0x32);return blocked;
 }
}
uint16_t psx_mod_read_half(uint32_t a){(void)a;return 0;}
void psx_mod_write_half(uint32_t a,uint16_t v){
 uint32_t input=0x8005CF08+side*0x24;
 assert((a==input+8 && !v)||(a==input+12 && !v)||(a==input+20 && v==0x6e));writes++;
}
''' + f'#include "{header.as_posix()}"\n' + '''
int main(void){
 for(side=0;side<2;side++){
  uint32_t input=0x8005CF08+side*0x24;
  writes=0;blocked=1;assert(!bag2_side_attack_fixture_tick(1,side,input,side));assert(!writes);
  blocked=0;assert(!bag2_side_attack_fixture_tick(0,side,input,side));
  assert(!bag2_side_attack_fixture_tick(1,side,input,1-side));assert(!writes);
  assert(bag2_side_attack_fixture_tick(1,side,input,side));assert(writes==3);
 }
 assert(!bag2_side_attack_fixture_tick(1,2,0x8005CF50,0));
 return 0;
}
'''
        source = source.replace(header.as_posix(), '/mnt/d/' + header.as_posix()[3:])
        (out / 'test.c').write_text(source)
        linux = '/mnt/d/' + out.as_posix()[3:]
        prefix = ['wsl.exe', '-d', 'Ubuntu', '--exec']
        subprocess.run(prefix + ['gcc', '-Wall', '-Wextra', '-Werror', linux + '/test.c', '-o', linux + '/test'], check=True)
        subprocess.run(prefix + [linux + '/test'], check=True)

    def test_attack_input_and_guards(self):
        header = ROOT / 'mods-src/bag2jp.debug.anim-trace/bag2jp_attack_fixture.h'
        self.assertTrue(header.exists(), 'Attack fixture is not implemented')
        out = ROOT / '_work/character_import/strike/attack-hook-tests'
        out.mkdir(parents=True, exist_ok=True)
        source = '''#include <stdint.h>
#include <assert.h>
static int bad, writes;
static const uint32_t guards[][2] = {
 {0x8004E2D8,0x54535542}, {0x8004E2DC,0x4D5F415F},
 {0x8005D3D4,19}, {0x8005D2C4,2}, {0x8005D3D8,1},
 {0x8005D3DC,3}, {0x8005D3E0,3}, {0x8009B084,0xAC510020},
 {0x8005E6A0,1}, {0x8005E754,0xFF000000}, {0x8005E748,0x12340000}
};
uint32_t psx_mod_read_word(uint32_t a) {
 for(int i=0;i<11;i++) if(a==guards[i][0]) return guards[i][1]^(bad==i+1?1:0);
 assert(0);return 0;
}
uint16_t psx_mod_read_half(uint32_t a) { (void)a; assert(0); return 0; }
void psx_mod_write_half(uint32_t a,uint16_t v) {
 assert((a==0x8005CF1C && v==0x6e)||(a==0x8005CF14 && v==0)||(a==0x8005CF10 && v==0));writes++;
}
''' + f'#include "{header.as_posix()}"\n' + '''
int main(void) {
 for(bad=1;bad<=11;bad++){writes=0;assert(!bag2_attack_fixture_tick(1,0,0x8005CF08));assert(writes==0);}
 bad=0;assert(!bag2_attack_fixture_tick(0,0,0x8005CF08));
 assert(!bag2_attack_fixture_tick(1,1,0x8005CF08));
 assert(!bag2_attack_fixture_tick(1,0,0x8005CF2C));assert(writes==0);
 assert(bag2_attack_fixture_tick(1,0,0x8005CF08));assert(writes==3);
 writes=0;assert(!bag2_heat_attack_fixture_tick(1,0,0x8005CF08));assert(writes==0);
 return 0;
}
'''
        # WSL compiler needs a Linux include path.
        source = source.replace(header.as_posix(), '/mnt/d/' + header.as_posix()[3:])
        (out / 'test.c').write_text(source)
        linux = '/mnt/d/' + out.as_posix()[3:]
        prefix = ['wsl.exe', '-d', 'Ubuntu', '--exec']
        subprocess.run(prefix + ['gcc', '-Wall', '-Wextra', '-Werror', linux + '/test.c', '-o', linux + '/test'], check=True)
        subprocess.run(prefix + [linux + '/test'], check=True)

    def test_p2_defense_cleared_only_under_attack(self):
        header = ROOT / 'mods-src/bag2jp.debug.anim-trace/bag2jp_attack_fixture.h'
        out = ROOT / '_work/character_import/heat/defense-fixture-tests'
        out.mkdir(parents=True, exist_ok=True)
        source = '''#include <stdint.h>
#include <assert.h>
static int bad, writes; static uint16_t command = 0xaa;
static uint32_t e0 = 3;
static const uint32_t guards[][2] = {
 {0x8004E2D8,0x54535542}, {0x8004E2DC,0x4D5F415F},
 {0x8005D3D4,19}, {0x8005D2C4,2}, {0x8005D3D8,1},
 {0x8005D3DC,3}, {0x8005D3E0,3}, {0x8009B084,0xAC510020}, {0x8005E6A0,0}
};
uint32_t psx_mod_read_word(uint32_t a) {
  if(a==0x8005D3E0 && !bad) return e0;
  for(int i=0;i<9;i++) if(a==guards[i][0]) return guards[i][1]^(bad==i+1?1:0);
 assert(0);return 0;
}
uint16_t psx_mod_read_half(uint32_t a) { assert(a==0x8005CF40); return command; }
void psx_mod_write_half(uint32_t a,uint16_t v) { assert(a==0x8005CF40 && v==0); writes++; }
''' + f'#include "{header.as_posix()}"\n' + '''
int main(void) {
 for(bad=1;bad<=9;bad++){assert(!bag2_heat_defense_fixture_tick(1,1,0x8005CF2C,1));}
  bad=0; assert(writes==0);
  e0=25; assert(!bag2_heat_defense_fixture_tick(1,1,0x8005CF2C,1)); assert(writes==0);e0=3;
 assert(!bag2_heat_defense_fixture_tick(0,1,0x8005CF2C,1));
 assert(!bag2_heat_defense_fixture_tick(1,0,0x8005CF2C,1));
 assert(!bag2_heat_defense_fixture_tick(1,1,0x8005CF08,1));
 assert(!bag2_heat_defense_fixture_tick(1,1,0x8005CF2C,0));
 command=0x12; assert(!bag2_heat_defense_fixture_tick(1,1,0x8005CF2C,1)); assert(writes==0);
 command=0xaa; assert(bag2_heat_defense_fixture_tick(1,1,0x8005CF2C,1)); assert(writes==1);
 command=0x6e; assert(bag2_heat_defense_fixture_tick(1,1,0x8005CF2C,1)); assert(writes==2);
 return 0;
}
'''
        source = source.replace(header.as_posix(), '/mnt/d/' + header.as_posix()[3:])
        (out / 'test.c').write_text(source)
        linux = '/mnt/d/' + out.as_posix()[3:]
        prefix = ['wsl.exe', '-d', 'Ubuntu', '--exec']
        subprocess.run(prefix + ['gcc', '-Wall', '-Wextra', '-Werror', linux + '/test.c', '-o', linux + '/test'], check=True)
        subprocess.run(prefix + [linux + '/test'], check=True)


if __name__ == '__main__':
    unittest.main()
