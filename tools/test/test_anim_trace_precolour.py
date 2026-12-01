"""Compile the real pre-colour observer: raw state, never inferred actor roles."""
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from tools.test.test_anim_trace_samples import ROOT, linux_path


class PreColourCaptureTest(unittest.TestCase):
    def test_raw_gte_is_opt_in_caller_guarded_and_io_fail_closed(self):
        text = (ROOT / 'mods-src/bag2jp.debug.anim-trace/bag2jp_anim_trace.c').read_text()
        marker = '#define BAG2_PRE_COLOUR_ADDR'
        # A temporary no-op seam lets the first RED assert missing output, rather
        # than failing to import/compile before any behaviour is exercised.
        block = (text[text.index(marker):text.index('#define BAG2_PRE_DRAW_ADDR')]
                 if marker in text else
                 'static void at_pre_colour(struct CPUState* cpu, uint32_t address) {}')
        harness = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
struct CPUState { uint32_t gpr[32], gte_data[32], gte_ctrl[32]; };
static FILE *s_log;
static uint32_t s_trace_frame = 100;
static unsigned opens;
static int mode;
const char *SDL_GetBasePath(void) { return ""; }
uint32_t psx_mod_read_word(uint32_t address) {
    if (address == 0x8008e780u) return 0x27bdf7c0u;
    if (address == 0x8008e810u) return mode == 5 ? 0u : 0x0c009f71u;
    if (address == 0x8008e814u) return 0x02852821u;
    abort();
}
static FILE *capture_open(const char *path, const char *flags) {
    if (strcmp(path, "bag2jp_precolour_100.v1.bin") || strcmp(flags, "ab")) abort();
    ++opens;
    return mode == 1 ? NULL : stdout;
}
static size_t capture_write(const void *data, size_t size, size_t count, FILE *stream) {
    if (mode == 2) { fwrite(data, 1, 12, stream); return 0; }
    return fwrite(data, size, count, stream);
}
static int capture_close(FILE *stream) { fflush(stream); return mode == 3 ? EOF : 0; }
#define fopen capture_open
#define fwrite capture_write
#define fclose capture_close
''' + block + r'''
int main(int argc, char **argv) {
    mode = argc > 1 ? atoi(argv[1]) : 0;
    struct CPUState cpu = {{0}, {0}, {0}};
    s_log = stderr;
    for (unsigned i = 0; i < 32; ++i) {
        cpu.gpr[i] = 0x1000u + i;
        cpu.gte_data[i] = 0x2000u + i;
        cpu.gte_ctrl[i] = 0x3000u + i;
    }
    cpu.gpr[31] = mode == 4 ? 0x8008e820u : 0x8008e818u;
    struct CPUState original = cpu;
    at_pre_colour(&cpu, 0x80027dc4u);
    if (mode >= 1 && mode <= 3) {
        s_trace_frame = 101;
        at_pre_colour(&cpu, 0x80027dc4u);
    }
    if (memcmp(&cpu, &original, sizeof cpu)) abort();
    fprintf(stderr, "opens=%u\n", opens);
    return 0;
}
'''
        with tempfile.TemporaryDirectory(dir=ROOT / '_work') as temporary:
            source, binary = Path(temporary) / 'colour.c', Path(temporary) / 'colour'
            source.write_text(harness)
            subprocess.run(['wsl.exe', '-d', 'Ubuntu', '--exec', 'gcc', '-std=c11',
                            '-Wall', '-Werror', *(['-Wno-unused-function'] if marker not in text else []),
                            linux_path(source), '-o', linux_path(binary)],
                           check=True, capture_output=True)

            def run(mode=0, **overrides):
                env = {'BAG2JP_PRECOLOUR': '1', 'BAG2JP_PREHISTORY_FRAME': '100',
                       'BAG2JP_PREHISTORY_COUNT': '2', **overrides}
                return subprocess.run(['wsl.exe', '-d', 'Ubuntu', '--exec', 'env',
                                       *(f'{key}={value}' for key, value in env.items()),
                                       linux_path(binary), str(mode)], check=True, capture_output=True)

            result = run()
            self.assertEqual(len(result.stdout), 396)
            words = struct.unpack('<99I', result.stdout)
            self.assertEqual(words[:3], (0x31565447, 100, 0x8008e818))
            expected_gpr = list(range(0x1000, 0x1020)); expected_gpr[31] = 0x8008e818
            self.assertEqual(words[3:35], tuple(expected_gpr))
            self.assertEqual(words[35:67], tuple(range(0x2000, 0x2020)))
            self.assertEqual(words[67:], tuple(range(0x3000, 0x3020)))
            for mode, length in ((1, 0), (2, 12), (3, 396)):
                failed = run(mode)
                self.assertEqual(len(failed.stdout), length)
                self.assertIn(b'precolour capture failed', failed.stderr)
                self.assertIn(b'opens=1', failed.stderr)
            for mode in (4, 5):
                rejected = run(mode)
                self.assertEqual(rejected.stdout, b'')
                self.assertEqual(rejected.stderr, b'opens=0\n')
            for overrides in ({'BAG2JP_PRECOLOUR': ''}, {'BAG2JP_PRECOLOUR': 'yes'},
                              {'BAG2JP_PREHISTORY_FRAME': ''}, {'BAG2JP_PREHISTORY_FRAME': '101'},
                              {'BAG2JP_PREHISTORY_FRAME': '2147483648'},
                              {'BAG2JP_PREHISTORY_COUNT': '241'},
                              {'BAG2JP_PREHISTORY_COUNT': '0'}):
                self.assertEqual(run(**overrides).stdout, b'')
