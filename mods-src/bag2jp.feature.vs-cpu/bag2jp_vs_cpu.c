/* VS CPU mode inside 2-player game (package bag2jp.feature.vs-cpu). */
#include "bag2jp_vs_cpu.h"
#include "bag2jp_vs_cpu_logic.h"
#include "bag2jp_vs_cpu_art.h"
#include "cpu_state.h"
#include "gpu_gl_renderer.h"
#include "bag2jp_hud.h"
#include <SDL3/SDL.h>
#include <math.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* External plugin hooks */
int bag2jp_netsync_linked(void);
int bag2jp_charsel_popup_open(int side);
int bag2jp_charsel_filter_side(int side, const PSXModPadFrame* in, PSXModPadOutput* out);
void bag2jp_charsel_mark_dirty(void);

#define VSCPU_PKG  "bag2jp.feature.vs-cpu"
#define VSCPU_FEAT "vs-cpu"

/* Game RAM addresses (SLPM-86219 + overlays) */
#define A_MODE          0x8005D2C4u
#define A_MATCH_STATE   0x8005D3DCu
#define A_CPU_SKILL     0x8005E661u
#define A_CHALLENGER    0x8005E681u
#define A_WINNER        0x8005E699u
#define A_HUMAN_PLAYER  0x8005E6C8u
#define A_P2_DANCER     0x8005F810u
#define A_P2_COMPANION  0x8005F814u

/* 002.dbi residency */
#define MM_GUARD_ADDR   0x80093744u
#define MM_GUARD_WORD   0x2442F958u

/* 007.dbi residency & state */
#define CS_GUARD1       0x80091DB0u
#define CS_GUARD1_W     0x27BDFFC8u
#define CS_GUARD2       0x80093138u
#define CS_GUARD2_W     0x27BDFFB0u
#define CS_PHASE        0x80096F94u
#define CS_CANCEL_WHO   0x80096FBAu
#define CS_PLAYER       0x800971D4u
#define CS_FN_ENTRY     0x80090258u
#define CS_FN_ENTRY_W   0x27BDFFD8u

/* 005.dbi residency & AI / winner banner sites */
#define M_PAD_SITE      0x8009A9DCu
#define M_PAD_WORD      0x3C038006u
#define M_SETUP_SITE    0x8009ADB4u
#define M_SETUP_WORD    0x145100B3u
#define M_HUMAN_SITE    0x8009ADC8u
#define M_HUMAN_WORD    0x128200AEu
#define M_BANNER_SITE   0x80093BECu
#define M_BANNER_STOCK  0x14820011u
#define M_BANNER_PATCH  0x10000011u

static VsCpuCtx s_ctx;
static int s_enabled = 0;
static int s_env_human_2p = 0;
static int s_vram_mode = -1; /* -1 unknown, 0 stock 2p, 1 Cpu */
static atomic_int s_want_vram = 0;
static atomic_uint s_pending_sfx = 0;
static atomic_int s_hud_active = 0;
static atomic_int s_side2_cpu = 0;
static atomic_int s_level_open = 0;
static atomic_int s_level_sel = 1;
static atomic_int s_level_open_t = 0;

static uint16_t s_last_raw_p0 = 0xFFFFu;
static uint16_t s_last_raw_p1 = 0xFFFFu;
static uint16_t s_last_eff_p0 = 0xFFFFu;
static uint16_t s_last_eff_p1 = 0xFFFFu;

static FILE* s_logf;
static void vscpu_log(const char* fmt, ...) {
    if (!s_logf) {
        const char* b = SDL_GetBasePath();
        char p[1024];
        snprintf(p, sizeof p, "%sbag2jp_vs_cpu.log", b ? b : "");
        s_logf = fopen(p, "w");
        if (!s_logf) return;
    }
    va_list ap;
    va_start(ap, fmt);
    vfprintf(s_logf, fmt, ap);
    va_end(ap);
    fputc('\n', s_logf);
    fflush(s_logf);
}

/* ------------------------------------------------------------------ helpers */
static int cs_screen_active(void) {
    return psx_mod_read_word(CS_GUARD1) == CS_GUARD1_W &&
           psx_mod_read_word(CS_GUARD2) == CS_GUARD2_W;
}
static int mm_screen_active(void) {
    return psx_mod_read_word(MM_GUARD_ADDR) == MM_GUARD_WORD;
}
static int match_screen_active(void) {
    return psx_mod_read_word(M_PAD_SITE) == M_PAD_WORD &&
           psx_mod_read_word(M_SETUP_SITE) == M_SETUP_WORD &&
           psx_mod_read_word(M_HUMAN_SITE) == M_HUMAN_WORD;
}
static VsCpuScreen current_screen(void) {
    if (cs_screen_active()) return VSCPU_SCR_CHARSEL;
    if (match_screen_active()) return VSCPU_SCR_MATCH;
    if (mm_screen_active()) return VSCPU_SCR_MAIN_MENU;
    return VSCPU_SCR_OTHER;
}
static int parse_level_opt(const char* v) {
    if (!v) return 1;
    if (strcmp(v, "easy") == 0) return 0;
    if (strcmp(v, "hard") == 0) return 2;
    if (strcmp(v, "very_hard") == 0) return 3;
    return 1;
}
static void read_options(void) {
    char val[32] = {0};
    if (psx_mod_option_value(VSCPU_PKG, VSCPU_FEAT, "active", val, sizeof val) > 0)
        s_enabled = !(val[0] == 'f' || val[0] == '0');
    const char* env_off = getenv("BAG2JP_VS_CPU");
    if (env_off && env_off[0] == '0' && env_off[1] == '\0') s_enabled = 0;
    const char* env_hum = getenv("BAG2JP_TEST_2P_HUMAN");
    s_env_human_2p = (env_hum && env_hum[0] == '1');
    if (psx_mod_option_value(VSCPU_PKG, VSCPU_FEAT, "cpu_level", val, sizeof val) > 0) {
        const int idx = parse_level_opt(val);
        s_ctx.default_level_idx = idx;
        if (s_ctx.state == VSCPU_INACTIVE) s_ctx.cpu_level_idx = idx;
    }
}

/* ------------------------------------------------------------------ virtual Port 2 source */
static int vscpu_port2_neutral_source(PSXModControllerState* out) {
    if (!out || !s_enabled || bag2jp_netsync_linked()) return 0;
    out->buttons = 0xFFFFu;
    out->lx = out->ly = out->rx = out->ry = 0x80u;
    return 1;
}
void bag2jp_vs_cpu_reattach(void) {
    if (s_enabled && !bag2jp_netsync_linked())
        (void)psx_mod_set_controller_source(1u, vscpu_port2_neutral_source);
    else
        (void)psx_mod_set_controller_source(1u, NULL);
}

/* ------------------------------------------------------------------ public queries */
int bag2jp_vs_cpu_is_side2_cpu(void) {
    return atomic_load(&s_side2_cpu);
}
void bag2jp_vs_cpu_get_level_view(Bag2jpVsCpuLevelView* out) {
    if (!out) return;
    out->open = atomic_load(&s_level_open);
    out->sel = atomic_load(&s_level_sel);
    out->open_t = atomic_load(&s_level_open_t);
}

/* ------------------------------------------------------------------ pad routing */
static void vscpu_neutral(PSXModPadOutput* out, uint16_t buttons) {
    out->buttons = buttons;
    out->type = PSX_MOD_PAD_DIGITAL;
    out->lx = out->ly = out->rx = out->ry = 0x80u;
}
static void vscpu_run_step(void) {
    VsCpuInput in;
    memset(&in, 0, sizeof in);
    in.enabled = s_enabled && !s_env_human_2p;
    in.netsync_linked = bag2jp_netsync_linked();
    in.challenger_flag = (int)psx_mod_read_byte(A_CHALLENGER);
    in.soundtrack_test = 0;
    in.mode = (int16_t)psx_mod_read_half(A_MODE);
    in.screen = current_screen();
    if (in.screen == VSCPU_SCR_CHARSEL) {
        in.cs_phase = psx_mod_read_word(CS_PHASE);
        in.p1_state = (int)psx_mod_read_byte(CS_PLAYER + 0x1Eu);
        in.p2_state = (int)psx_mod_read_byte(CS_PLAYER + 0x20u + 0x1Eu);
        in.p2_popup_open = bag2jp_charsel_popup_open(1);
    } else if (in.screen == VSCPU_SCR_MATCH) {
        in.match_winner = (int)psx_mod_read_byte(A_WINNER);
        in.match_state = (int)psx_mod_read_word(A_MATCH_STATE);
    }
    in.raw_p0 = s_last_raw_p0;
    in.raw_p1 = s_last_raw_p1;

    const VsCpuState prev_state = s_ctx.state;
    const int prev_sel = s_ctx.cpu_level_idx;
    const VsCpuOutput res = vscpu_step(&s_ctx, &in);
    s_last_eff_p0 = res.eff_p0;
    s_last_eff_p1 = res.eff_p1;

    if (res.stage_cancel_fix) psx_mod_write_byte(CS_CANCEL_WHO, 1u);
    if (res.sfx_mask) atomic_fetch_or(&s_pending_sfx, res.sfx_mask);
    atomic_store(&s_want_vram, res.want_vram_cpu);
    atomic_store(&s_side2_cpu, (s_enabled && !s_env_human_2p && !in.netsync_linked &&
                                vscpu_is_side2_cpu_state(s_ctx.state)) ? 1 : 0);
    atomic_store(&s_level_open, (s_ctx.state == VSCPU_LEVEL_POPUP && s_ctx.replay_t == 0) ? 1 : 0);
    atomic_store(&s_level_sel, s_ctx.cpu_level_idx);
    atomic_store(&s_level_open_t, s_ctx.level_open_t);
    if (prev_state != s_ctx.state) {
        vscpu_log("state %d -> %d (mode=%d scr=%d phase=%u p1=%d p2=%d want=%d)",
                  (int)prev_state, (int)s_ctx.state, in.mode, (int)in.screen,
                  in.cs_phase, in.p1_state, in.p2_state, res.want_vram_cpu);
    }
    if (prev_state != s_ctx.state || prev_sel != s_ctx.cpu_level_idx)
        bag2jp_charsel_mark_dirty();
}

int bag2jp_vs_cpu_port0(const PSXModPadFrame* in, PSXModPadOutput* out) {
    if (!s_enabled || s_env_human_2p || bag2jp_netsync_linked()) return 0;
    s_last_raw_p0 = (uint16_t)(in->buttons & 0xFFFFu);
    vscpu_run_step();
    if (!vscpu_is_side2_cpu_state(s_ctx.state)) return 0;
    if (s_last_eff_p0 == s_last_raw_p0) return 0;
    vscpu_neutral(out, s_last_eff_p0);
    return 1;
}

int bag2jp_vs_cpu_port1(const PSXModPadFrame* in, PSXModPadOutput* out) {
    if (!s_enabled || s_env_human_2p || bag2jp_netsync_linked()) return 0;
    s_last_raw_p1 = (uint16_t)(in->buttons & 0xFFFFu);
    /* In PICK_RIVAL, route eff_p1 through charsel_popup side 1 so BAG1/Costume works for CPU. */
    if (s_ctx.state == VSCPU_PICK_RIVAL) {
        PSXModPadFrame routed = *in;
        routed.buttons = s_last_eff_p1;
        if (bag2jp_charsel_filter_side(1, &routed, out)) return 1;
        vscpu_neutral(out, s_last_eff_p1);
        return 1;
    }
    if (vscpu_is_side2_cpu_state(s_ctx.state)) {
        vscpu_neutral(out, s_last_eff_p1);
        return 1;
    }
    if (s_last_eff_p1 != s_last_raw_p1) {
        vscpu_neutral(out, s_last_eff_p1);
        return 1;
    }
    return 0;
}

/* ------------------------------------------------------------------ VRAM swap & SFX (007.dbi) */
static int vscpu_upload_vram(struct CPUState* cpu, uint32_t rx, uint32_t ry,
                             uint32_t rw, uint32_t rh, const uint8_t* data, size_t len) {
    (void)cpu;
    const uint32_t scratch = 0x801FF000u; /* < 2 MB main RAM (psx_mod_psyq_load_image rejects > 2 MB) */
    uint8_t saved[1344];
    if (len > sizeof saved) return 0;
    for (size_t i = 0; i < len; i += 4) {
        const uint32_t w = psx_mod_read_word(scratch + (uint32_t)i);
        saved[i + 0] = (uint8_t)(w & 0xFFu);
        saved[i + 1] = (uint8_t)((w >> 8) & 0xFFu);
        saved[i + 2] = (uint8_t)((w >> 16) & 0xFFu);
        saved[i + 3] = (uint8_t)((w >> 24) & 0xFFu);
        const uint32_t nw = (uint32_t)data[i] | ((uint32_t)data[i + 1] << 8) |
                            ((uint32_t)data[i + 2] << 16) | ((uint32_t)data[i + 3] << 24);
        psx_mod_write_word(scratch + (uint32_t)i, nw);
    }
    const int ok = psx_mod_psyq_load_image(rx, ry, rw, rh, scratch);
    for (size_t i = 0; i < len; i += 4) {
        const uint32_t ow = (uint32_t)saved[i] | ((uint32_t)saved[i + 1] << 8) |
                            ((uint32_t)saved[i + 2] << 16) | ((uint32_t)saved[i + 3] << 24);
        psx_mod_write_word(scratch + (uint32_t)i, ow);
    }
    return ok;
}

static void vscpu_cs_entry_hook(struct CPUState* cpu, uint32_t address) {
    if (!s_enabled || s_env_human_2p || bag2jp_netsync_linked() ||
        (int16_t)psx_mod_read_half(A_MODE) != 2 || psx_mod_read_byte(A_CHALLENGER) != 0 ||
        !cs_screen_active() || psx_mod_read_word(address) != CS_FN_ENTRY_W) return;
    const unsigned pending = atomic_exchange(&s_pending_sfx, 0u);
    for (unsigned i = 0; i < 3; ++i) {
        if (pending & (1u << i))
            (void)psx_mod_call_guest(cpu, 0x8002E478u, address, 0x200u + i, ~0u, ~0u, ~0u);
    }
    const uint32_t phase = psx_mod_read_word(CS_PHASE);
    if (phase == 0u) { s_vram_mode = -1; return; }
    const int want = atomic_load(&s_want_vram);
    if (want != s_vram_mode) {
        const int ok1 = vscpu_upload_vram(cpu, 534u, 348u, 24u, 28u,
                                          want ? VSCPU_ART_BANNER_CPU : VSCPU_ART_BANNER_2P,
                                          sizeof VSCPU_ART_BANNER_CPU);
        const int ok2 = vscpu_upload_vram(cpu, 544u, 384u, 5u, 8u,
                                          want ? VSCPU_ART_BADGE_CPU : VSCPU_ART_BADGE_2P,
                                          sizeof VSCPU_ART_BADGE_CPU);
        vscpu_log("vram upload want=%d ok_banner=%d ok_badge=%d", want, ok1, ok2);
        s_vram_mode = want;
    }
}

/* ------------------------------------------------------------------ 005.dbi CPU AI hooks */
static int vscpu_match_active(void) {
    return s_enabled && !s_env_human_2p && !bag2jp_netsync_linked() &&
           s_ctx.state == VSCPU_MATCH && (int16_t)psx_mod_read_half(A_MODE) == 2;
}
static void vscpu_m_pad_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!vscpu_match_active()) return;
    cpu->gpr[18] = 0u; /* $s2 = 0 -> P2 uses FUN_80099c0c */
    cpu->gpr[6]  = 0u; /* $a2 = 0 */
}
static void vscpu_m_setup_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!vscpu_match_active()) return;
    if ((cpu->gpr[20] & 1u) == 1u) cpu->gpr[2] = cpu->gpr[17]; /* $v0 = $s1 */
}
static void vscpu_m_human_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!vscpu_match_active()) return;
    if ((cpu->gpr[20] & 1u) == 1u) cpu->gpr[2] = 0u;
}

/* ------------------------------------------------------------------ breathing HUD hint */
#define HINT_W 512
#define HINT_H 240
static uint32_t* s_hint_base;
static uint32_t* s_hint_draw;
static uint64_t s_hint_last_ns;

/* Minimal 5x7 uppercase bitmap font for "P2 PRESS START" */
static const uint8_t* hint_glyph(char ch) {
    static const uint8_t k_sp[5] = {0,0,0,0,0};
    static const uint8_t k_P[5]  = {0x7F,0x09,0x09,0x09,0x06};
    static const uint8_t k_2[5]  = {0x42,0x61,0x51,0x49,0x46};
    static const uint8_t k_R[5]  = {0x7F,0x09,0x19,0x29,0x46};
    static const uint8_t k_E[5]  = {0x7F,0x49,0x49,0x49,0x41};
    static const uint8_t k_S[5]  = {0x46,0x49,0x49,0x49,0x31};
    static const uint8_t k_T[5]  = {0x01,0x01,0x7F,0x01,0x01};
    static const uint8_t k_A[5]  = {0x7E,0x11,0x11,0x11,0x7E};
    switch (ch) {
        case 'P': return k_P; case '2': return k_2; case 'R': return k_R;
        case 'E': return k_E; case 'S': return k_S; case 'T': return k_T;
        case 'A': return k_A; default: return k_sp;
    }
}
static void hint_init_buf(void) {
    if (s_hint_base) return;
    s_hint_base = (uint32_t*)calloc((size_t)HINT_W * HINT_H, 4);
    s_hint_draw = (uint32_t*)calloc((size_t)HINT_W * HINT_H, 4);
    if (!s_hint_base || !s_hint_draw) return;
    const int x0 = 374, y0 = 217, bw = 128, bh = 16;
    for (int y = y0; y < y0 + bh; ++y)
        for (int x = x0; x < x0 + bw; ++x)
            s_hint_base[y * HINT_W + x] = 0xB8101824u;
    const char* txt = "P2 PRESS START";
    int cx = x0 + 8;
    for (const char* p = txt; *p; ++p) {
        const uint8_t* g = hint_glyph(*p);
        for (int col = 0; col < 5; ++col)
            for (int row = 0; row < 7; ++row)
                if (g[col] & (1u << row))
                    s_hint_base[(y0 + 5 + row) * HINT_W + (cx + col)] = 0xFFFFE040u;
        cx += 8;
    }
}
static void vscpu_hint_draw(int width, int height, void* ctx) {
    (void)ctx;
    if (!atomic_load(&s_hud_active)) return;
    hint_init_buf();
    if (!s_hint_base || !s_hint_draw) return;
    const uint64_t now = SDL_GetTicksNS();
    int upload = 0;
    if (now - s_hint_last_ns >= 33000000ull) {
        s_hint_last_ns = now;
        const double t = (double)now / 1e9;
        const double a = 0.22 + 0.78 * (0.5 + 0.5 * sin(t * 2.0 * 3.14159265 / 2.2));
        for (int y = 216; y < 235; ++y) {
            for (int x = 372; x < 504; ++x) {
                const uint32_t px = s_hint_base[y * HINT_W + x];
                const uint32_t oa = (px >> 24) & 0xFFu;
                const uint32_t na = (uint32_t)(oa * a + 0.5);
                s_hint_draw[y * HINT_W + x] = (na << 24) | (px & 0x00FFFFFFu);
            }
        }
        upload = 1;
    }
    gl_renderer_draw_host_overlay(s_hint_draw, HINT_W, HINT_H, upload, width, height);
}

/* ------------------------------------------------------------------ vblank & lifecycle */
static void vscpu_vblank(void) {
    if (!cs_screen_active()) s_vram_mode = -1;
    if (s_ctx.state == VSCPU_LEVEL_POPUP && s_ctx.level_open_t < 8) {
        ++s_ctx.level_open_t;
        atomic_store(&s_level_open_t, s_ctx.level_open_t);
        bag2jp_charsel_mark_dirty();
    }
    const int hud = bag2jp_vs_cpu_is_side2_cpu() && cs_screen_active() &&
                    psx_mod_read_word(CS_PHASE) >= 1u;
    atomic_store(&s_hud_active, hud);

    if (match_screen_active()) {
        const int active = vscpu_match_active();
        if (active) {
            psx_mod_write_byte(A_CPU_SKILL, vscpu_skill_for_level(s_ctx.cpu_level_idx));
            psx_mod_write_byte(A_HUMAN_PLAYER, 0u);
            const uint32_t p2d = psx_mod_read_word(A_P2_DANCER);
            if (p2d >= 0x80010000u && p2d < 0x801FFFF0u) psx_mod_write_byte(p2d + 7u, 1u);
            const uint32_t p2c = psx_mod_read_word(A_P2_COMPANION);
            if (p2c >= 0x80010000u && p2c < 0x801FFFF0u) psx_mod_write_byte(p2c + 7u, 1u);
        }
        const uint32_t bw = psx_mod_read_word(M_BANNER_SITE);
        if (active && bw == M_BANNER_STOCK)
            psx_mod_write_code_word(M_BANNER_SITE, M_BANNER_PATCH);
        else if (!active && bw == M_BANNER_PATCH)
            psx_mod_write_code_word(M_BANNER_SITE, M_BANNER_STOCK);
    }
}

static void vscpu_activate(void) {
    s_enabled = 1;
    vscpu_init(&s_ctx, 1);
    read_options();
    s_vram_mode = -1;
    bag2jp_vs_cpu_reattach();
    bag2jp_hud_add(vscpu_hint_draw, NULL);
    vscpu_log("activate: enabled=%d env_human=%d level=%d",
              s_enabled, s_env_human_2p, s_ctx.default_level_idx);
}
static void vscpu_reset(void) {
    s_enabled = 0;
    vscpu_init(&s_ctx, 1);
    s_vram_mode = -1;
    atomic_store(&s_hud_active, 0);
    atomic_store(&s_side2_cpu, 0);
    atomic_store(&s_level_open, 0);
    (void)psx_mod_set_controller_source(1u, NULL);
}
static int vscpu_option_changed(const char* option_id, const char* value) {
    (void)option_id; (void)value;
    read_options();
    bag2jp_vs_cpu_reattach();
    return 1;
}

PSX_MOD_CONSTRUCTOR(bag2jp_register_vs_cpu) {
    (void)psx_mod_register_activation_plugin("bag2jp.vs_cpu", vscpu_activate);
    (void)psx_mod_register_session_reset_plugin("bag2jp.vs_cpu", vscpu_reset);
    (void)psx_mod_register_option_changed_plugin("bag2jp.vs_cpu", vscpu_option_changed);
    (void)psx_mod_register_vblank_plugin("bag2jp.vs_cpu", vscpu_vblank);
    (void)psx_mod_register_function_entry_plugin("bag2jp.vs_cpu", CS_FN_ENTRY, vscpu_cs_entry_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.vs_cpu", M_PAD_SITE, M_PAD_WORD, vscpu_m_pad_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.vs_cpu", M_SETUP_SITE, M_SETUP_WORD, vscpu_m_setup_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.vs_cpu", M_HUMAN_SITE, M_HUMAN_WORD, vscpu_m_human_hook);
}
