/* Synthetic RAM around the production selector callbacks; no SDL renderer. */
#include <assert.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include "hd_texture_override.h"

struct CPUState { uint32_t gpr[32]; };
static uint8_t ram[0x200000];
static int versions[2], uploads;
static uint32_t last_upload;
static uint16_t uploaded_marker[2];
static uint16_t vram[512][1024];
static HdTextureOverride forced[HD_TEXTURE_OVERRIDE_MAX];
static size_t forced_count;
int psx_mod_set_hd_texture_overrides(const HdTextureOverride *rules, size_t count) {
    assert(count <= HD_TEXTURE_OVERRIDE_MAX);
    forced_count = count;
    if (count) memcpy(forced, rules, count * sizeof *rules);
    return 1;
}
static uint32_t offset(uint32_t address) {
    assert(address >= 0x80000000u && address < 0x80200000u);
    return address - 0x80000000u;
}
static uint8_t psx_mod_read_byte(uint32_t a) { return ram[offset(a)]; }
static uint16_t psx_mod_read_half(uint32_t a) {
    return psx_mod_read_byte(a) | (uint16_t)psx_mod_read_byte(a + 1) << 8;
}
static uint32_t psx_mod_read_word(uint32_t a) {
    return psx_mod_read_half(a) | (uint32_t)psx_mod_read_half(a + 2) << 16;
}
static void psx_mod_write_byte(uint32_t a, uint8_t v) { ram[offset(a)] = v; }
static void psx_mod_write_half(uint32_t a, uint16_t v) {
    psx_mod_write_byte(a, v); psx_mod_write_byte(a + 1, v >> 8);
}
static void psx_mod_write_word(uint32_t a, uint32_t v) {
    psx_mod_write_half(a, v); psx_mod_write_half(a + 2, v >> 16);
}
#define write_word psx_mod_write_word
static int bag2jp_bag1_get_version(int chr, int side) {
    assert((chr == 9 || chr == 2) && side >= 0 && side < 2);
    return versions[side];
}
static int psx_mod_psyq_load_image(uint32_t x, uint32_t y, uint32_t w,
                                   uint32_t h, uint32_t source) {
    assert(x + w <= 1024 && y + h <= 512 && w && h);
    assert(source < 0x80200000u); /* Runtime rejects sources outside main RAM. */
    ++uploads; last_upload = source;
    for (uint32_t row = 0; row < h; ++row)
        for (uint32_t col = 0; col < w; ++col)
            vram[y + row][x + col] = psx_mod_read_half(source + (row * w + col) * 2u);
    for (int side = 0; side < 2; ++side)
        uploaded_marker[side] = vram[240 + side * 8][512 + 235];
    return 1;
}
static uint32_t psx_mod_alloc_guest_memory(uint32_t size, uint32_t align) {
    assert(size >= 16 && align == 4); return 0x80190000u;
}
static uint32_t psx_mod_call_guest(struct CPUState *cpu, uint32_t fn,
                                 uint32_t ret, uint32_t a, uint32_t b,
                                 uint32_t c, uint32_t d) {
    (void)cpu; (void)fn; (void)ret; (void)a; (void)b; (void)c; (void)d;
    assert(!"Unexpected guest sound call"); return 0;
}
static void cs_log(const char *fmt, ...) { (void)fmt; }
static void cs_stage_vblank(void) {}
static void cs_publish(void) {}

/* PRODUCTION_CALLBACKS */

static void setup(int side) {
    const uint32_t player = CS_PLAYER + (uint32_t)side * 0x20u;
    s_enabled = 1;
    s_cur_gaso[0] = s_cur_gaso[1] = -1;
    write_word(CS_GUARD1, CS_GUARD1_W);
    write_word(CS_GUARD2, CS_GUARD2_W);
    write_word(0x80090258u, 0x27BDFFD8u);
    write_word(0x8005d3d4u, 13);
    psx_mod_write_byte(player + 0x19u, side);
    psx_mod_write_byte(player + 0x1au, 9);
    psx_mod_write_byte(player + 0x1eu, 1);
    write_word(0x8005e6a0u + (uint32_t)side * 4, 0xff);
    write_word(0x80096438u + 9 * 48 + 0x18u, 0x80180000u);
    write_word(0x800967c8u + 9 * 48 + 0x18u, 0x80181000u);
    for (int s = 0; s < 2; ++s) {
        s_pop[s].chr = 9; /* Popups in these scenarios belong to Bi-O/Gas-O. */
        const uint32_t rect = 0x80096458u + (uint32_t)s * 48;
        psx_mod_write_half(rect, 512);
        psx_mod_write_half(rect + 2, (uint16_t)(240 + s * 8));
        psx_mod_write_half(rect + 4, 256);
        psx_mod_write_half(rect + 6, 1);
    }
    /* Real stage-image descriptors are NOT the per-player portrait destinations.
     * Measured at the broken transition: stage e0=(512,511), e1=(0,0). */
    for (int s = 0; s < 2; ++s) {
        const uint32_t rect = 0x800967e8u + (uint32_t)s * 48;
        psx_mod_write_half(rect, s ? 0 : 512);
        psx_mod_write_half(rect + 2, s ? 0 : 511);
        psx_mod_write_half(rect + 4, 256);
        psx_mod_write_half(rect + 6, 1);
    }
}

int main(int argc, char **argv) {
    assert(argc == 2);
    const int scenario = atoi(argv[1]);
    const int side = scenario == 1 ? 1 : 0;
    const uint32_t player = CS_PLAYER + (uint32_t)side * 0x20;
    const uint32_t label = 0x80096dd8u + 9 * 8;
    struct CPUState cpu = {0};
    setup(side);
    cpu.gpr[19] = player; cpu.gpr[29] = 0x801f0000u;
    versions[side] = scenario != 2;
    if (scenario == 18) {
        setup(1);
        for (int chr = 2; chr <= 9; chr += 7) {
            for (int reverse = 0; reverse < 2; ++reverse) {
                versions[0] = !reverse; versions[1] = reverse;
                for (int s = 0; s < 2; ++s) {
                    s_pop[s].chr = chr;
                    psx_mod_write_byte(CS_PLAYER + s * 0x20u + 0x1au, chr);
                    write_word(0x8005e6a0u + s * 4u, chr);
                }
                const int phases[] = {1, 2, 3, 1};
                for (unsigned p = 0; p < sizeof phases / sizeof phases[0]; ++p) {
                    write_word(0x80096f94u, phases[p]);
                    /* Simulate exactly the real failure: both CLUTs are stock. */
                    vram[240][747] = vram[248][747] = 0x7fff;
                    cs_vblank();
                    assert(forced_count == 2);
                    for (int s = 0; s < 2; ++s) {
                        assert(forced[s].page_x == 512 + s * 128 && forced[s].page_y == 0);
                        assert(forced[s].clut_x == 512 && forced[s].clut_y == 240 + s * 8);
                        assert(forced[s].depth == 1 && forced[s].palette_max == 235);
                        assert(forced[s].source_hash == (chr == 2 ? UINT64_C(0x0DF543E9547BF883) : UINT64_C(0xD1F36DAEBACA74C2)));
                        const uint64_t expected = chr == 2 ?
                            (versions[s] ? UINT64_C(0x8F9ED1396FFD8B12) : UINT64_C(0x23F92BC8D5B5AAD3)) :
                            (versions[s] ? UINT64_C(0x61E197B20D89CB1E) : UINT64_C(0x1B5B54D6C25AC7A0));
                        assert(forced[s].palette_hash == expected);
                    }
                }
            }
        }
        write_word(0x8005d3d4u, 19); cs_vblank(); assert(forced_count == 0);
        write_word(0x8005d3d4u, 13); s_enabled = 0; cs_vblank(); assert(forced_count == 0);
        s_enabled = 1;
        for (int s = 0; s < 2; ++s) psx_mod_write_byte(CS_PLAYER + s * 0x20u + 0x1au, 0);
        cs_vblank(); assert(forced_count == 0);
        return 0;
    }
    if (scenario == 6 || scenario == 11) {
        setup(1);
        versions[0] = 1; versions[1] = 0;
        if (scenario == 11) { s_pop[1].phase = P_OPEN; s_pop[1].version = 1; }
        cs_feedback_hook(&cpu, 0x80090258u);
        assert(uploaded_marker[0] == 0x7ffe);
        assert(uploaded_marker[1] == (scenario == 11 ? 0x7ffe : 0x7fff));
        if (scenario == 11) {
            s_pop[1].phase = P_SWALLOW;
            cs_feedback_hook(&cpu, 0x80090258u);
            assert(uploaded_marker[0] == 0x7ffe && uploaded_marker[1] == 0x7fff);
        }
        for (int s = 0; s < 2; ++s) {
            cpu.gpr[19] = CS_PLAYER + (uint32_t)s * 0x20;
            cs_char_name_hook(&cpu, 0x8009347cu);
            assert(psx_mod_read_byte(label + 1) == (s ? 62 : 226));
        }
        return 0;
    }
    if (scenario == 14) {
        /* Comet slot: FRIDA (042.tim) for BAG1, stock COMET otherwise; Bi-O entry untouched. */
        const uint32_t comet = 0x80096dd8u + 2 * 8;
        psx_mod_write_byte(player + 0x1au, 2);
        psx_mod_write_byte(label + 1, 0xaa);
        for (int v = 1; v >= 0; --v) {
            versions[side] = v;
            cs_char_name_hook(&cpu, TEST_NAME_SITE);
            assert(psx_mod_read_byte(comet + 1) == (v ? 190 : 37));
            assert(psx_mod_read_byte(comet + 2) == (v ? 115 : 168));
            assert(psx_mod_read_byte(comet + 4) == (v ? 1 : 0));
            assert(psx_mod_read_byte(label + 1) == 0xaa);
        }
        return 0;
    }
    if (scenario == 13) {
        setup(1);
        for (int reversed = 0; reversed < 2; ++reversed) {
            versions[0] = !reversed; versions[1] = reversed;
            cs_feedback_hook(&cpu, 0x80090258u);
            for (int s = 0; s < 2; ++s) {
                cpu.gpr[19] = CS_PLAYER + (uint32_t)s * 0x20;
                /* Retail code calls the name consumer at JAL80093474.
                 * Dispatch only a callback registered BEFORE that call. */
                if (TEST_NAME_SITE == 0x80093474u)
                    cs_char_name_hook(&cpu, TEST_NAME_SITE);
                assert(psx_mod_read_byte(label + 1) == (versions[s] ? 226 : 62));
                assert(psx_mod_read_byte(label + 2) == (versions[s] ? 115 : 129));
                assert(psx_mod_read_byte(label + 3) == (versions[s] ? 29 : 31));
                assert(psx_mod_read_byte(label + 4) == (versions[s] ? 1 : 0));
                if (TEST_NAME_SITE == 0x8009347cu)
                    cs_char_name_hook(&cpu, TEST_NAME_SITE);
            }
        }
        return 0;
    }
    if (scenario == 7) { s_pop[side].phase = P_REPLAY; s_pop[side].version = 0; }
    if (scenario == 8) {
        psx_mod_write_byte(player + 0x1a, 0); /* Heat is untouched. */
        psx_mod_write_byte(label + 1, 0xaa);
        cs_feedback_hook(&cpu, 0x80090258u);
        cs_char_name_hook(&cpu, 0x8009347cu);
        assert(uploads == 0 && psx_mod_read_byte(label + 1) == 0xaa);
        return 0;
    }
    if (scenario == 9) {
        write_word(0x80096f94u, 2); /* Stage select uses confirmed character. */
        write_word(0x8005e6a0u, 9);
        psx_mod_write_byte(player + 0x1a, 0);
        cs_feedback_hook(&cpu, 0x80090258u);
        /* The confirmed character still uses its portrait palette, not the stage image. */
        assert(last_upload == 0x80180000u);
        assert(uploaded_marker[0] == 0x7ffe);
        return 0;
    }
    if (scenario == 10) {
        for (unsigned i = 0; i < CS_CLUT_SETTLE_FRAMES + 3u; ++i) {
            cs_feedback_hook(&cpu, 0x80090258u);
            cs_vblank();
        }
        /* Re-uploaded for a few frames after a change only, to win over native re-uploads. */
        assert(uploads == (int)CS_CLUT_SETTLE_FRAMES);
        assert(last_upload == 0x80180000u && psx_mod_read_half(last_upload + 235 * 2) == 0x7ffe);
        return 0;
    }
    if (scenario == 15) {
        /* Gas-O vs Bi-O in stage select share one palette: keep correcting both sides every frame,
         * also after a native re-upload copied the shared entry to the wrong side. */
        setup(1);
        write_word(0x80096f94u, 2);
        write_word(0x8005e6a0u, 9); write_word(0x8005e6a4u, 9);
        versions[0] = 1; versions[1] = 0;
        for (unsigned i = 0; i < 3u * CS_CLUT_SETTLE_FRAMES; ++i) {
            uploaded_marker[0] = uploaded_marker[1] = 0;
            cs_feedback_hook(&cpu, 0x80090258u);
            assert(uploaded_marker[0] == 0x7ffe && uploaded_marker[1] == 0x7fff);
        }
        return 0;
    }
    if (scenario == 17) {
        /* Both imported slots, both side orders: preserve portrait VRAM across the
         * native phase1 -> phase2 -> phase3 re-upload and back to character select. */
        for (int test = 0; test < 4; ++test) {
            const int chr = test < 2 ? 2 : 9;
            setup(0); setup(1);
            write_word(0x80096438u + (uint32_t)chr * 48u + 0x18u, 0x80180000u);
            write_word(0x800967c8u + (uint32_t)chr * 48u + 0x18u, 0x80181000u);
            psx_mod_write_half(0x80181000u + 235 * 2, 0x1234);
            versions[0] = !(test & 1); versions[1] = test & 1;
            for (int side = 0; side < 2; ++side) {
                psx_mod_write_byte(CS_PLAYER + (uint32_t)side * 0x20u + 0x1au, chr);
                s_pop[side].chr = chr;
                write_word(0x8005e6a0u + (uint32_t)side * 4u, chr);
            }
            const int phases[] = {1, 2, 3, 1};
            for (unsigned p = 0; p < sizeof phases / sizeof phases[0]; ++p) {
                write_word(0x80096f94u, phases[p]);
                vram[240][512 + 235] = vram[248][512 + 235] = 0x7fff;
                for (unsigned frame = 0; frame < CS_CLUT_SETTLE_FRAMES + 2u; ++frame) {
                    cs_feedback_hook(&cpu, 0x80090258u);
                    assert(vram[240][512 + 235] == (versions[0] ? 0x7ffe : 0x7fff));
                    assert(vram[248][512 + 235] == (versions[1] ? 0x7ffe : 0x7fff));
                    /* The unrelated stage image palette must not be modified. */
                    assert(psx_mod_read_half(0x80181000u + 235 * 2) == 0x1234);
                }
            }
        }
        return 0;
    }
    if (scenario == 16) {
        /* NOW LOADING: per-side BAG1 names; the shared name table stays stock. */
        static const struct { uint32_t in; int side, version; uint32_t out; } cases[] = {
            {0x80010330u, 0, 1, 0x80190008u}, {0x80010330u, 1, 0, 0x80010330u},
            {0x80010368u, 1, 1, 0x80190000u}, {0x80010368u, 0, 0, 0x80010368u},
            {0x80010000u, 0, 1, 0x80010000u},
        };
        for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
            versions[cases[i].side] = cases[i].version;
            cpu.gpr[2] = cases[i].in;
            cs_vs_name_hook(&cpu, cases[i].side ? 0x80034AE0u : 0x80034A50u);
            assert(cpu.gpr[2] == cases[i].out);
        }
        assert(psx_mod_read_word(0x80190008u) == 0x2D534147u && psx_mod_read_word(0x80190000u) == 0x44495246u);
        return 0;
    }
    if (scenario == 3) { s_pop[side].phase = P_OPEN; s_pop[side].version = 0; }
    if (scenario == 4) { s_pop[side].phase = P_SWALLOW; s_pop[side].version = 0; }
    if (scenario == 5) {
        /* Native overlay reload restores stock CLUTs but not host statics. */
        write_word(0x8005e6a0u, 9);
        cs_feedback_hook(&cpu, 0x80090258u);
        assert(uploads == 1);
        write_word(CS_GUARD1, 0);
        cs_vblank();
        write_word(CS_GUARD1, CS_GUARD1_W);
        psx_mod_write_half(0x80180000u + 235 * 2, 0x7fff);
        write_word(0x8005e6a0u, 9);
        cs_feedback_hook(&cpu, 0x80090258u);
        assert(uploads == 2);
        assert(last_upload == 0x80180000u);
        assert(psx_mod_read_half(last_upload + 235 * 2) == 0x7ffe);
        return 0;
    }
    cs_feedback_hook(&cpu, 0x80090258u);
    if (scenario == 12) {
        if (TEST_NAME_SITE == 0x80093474u) cs_char_name_hook(&cpu, TEST_NAME_SITE);
        /* Initial consumer must see GAS-O, not the descriptor from another player. */
        assert(psx_mod_read_byte(label + 1) == 226);
        assert(psx_mod_read_byte(label + 4) == 1);
        return 0;
    }
    cs_char_name_hook(&cpu, 0x8009347cu);
    const int expected_gaso = scenario != 2 && scenario != 3 && scenario != 7;
    assert(uploaded_marker[side] == (expected_gaso ? 0x7ffe : 0x7fff));
    assert(psx_mod_read_byte(label + 1) == (expected_gaso ? 226 : 62));
    assert(psx_mod_read_byte(cpu.gpr[29] + 0x28) == (expected_gaso ? 0x20 : 0x40));
    assert(versions[side] == (scenario != 2));
    return 0;
}
