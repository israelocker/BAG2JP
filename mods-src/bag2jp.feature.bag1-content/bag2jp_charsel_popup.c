/* Character-select popup: game version (BAG1/BAG2, for characters imported from Bust A Groove 1)
 * and costume (A/B) per player (package bag2jp.feature.bag1-content, feature "select-popup").
 *
 * Character select = module system/007.dbi (base 0x8008F890). Per-player state 0x800971D4 + side*0x20:
 *   +0x19 side (pad index), +0x1A cursor index (= char id, Heat 0), +0x1C costume (0 A, 1 B),
 *   +0x1E state (1 choosing, 2 difficulty popup, 3 done), +0x1F difficulty.
 * In state 1 FUN_80091DB0 confirms on Circle (costume A; costume B when Select or Start is held) or
 * Triangle (costume B) if the index is selectable (mask 0x80096FA8). So BAG2 always had a hidden
 * costume choice; the popup makes it visible and adds the version.
 * Flow (pad transform, per port): Circle/Triangle on a selectable character opens the popup and is
 * kept from the game; while open the game gets a neutral pad; Circle confirms (version -> bag1
 * versions plugin, then the confirm is replayed to the game: Circle for costume A, Triangle for B),
 * Cross closes it. After closing, buttons stay hidden from the game until released.
 * The game's mirror rule (same character + costume -> the later pick switches costume) is skipped
 * when the two players picked different game versions (instruction hook at 0x80091B6C).
 * Online (bag2jp_netsync.c): each PC runs the popup for its own side on its own pad before the buttons
 * are sent; the version pick is sent as a message (the costume travels as the replayed button).
 * Drawn on the host HUD as an alpha overlay over the 4:3 picture, with the game's font 1 glyph table
 * over the HD font atlases (resource popup_assets: font_a05/a06.png, font_a03.png for Heat stage names). */
#include "mod_plugins.h"
#include "cpu_state.h"
#include "gpu_gl_renderer.h"
#include "bag2jp_hud.h"
#include "bag2jp_vs_cpu.h"
#include "../psxrecomp/runtime/third_party/stb_image.h"
#include <SDL3/SDL.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <math.h>

#define CS_PLAYER     0x800971D4u
#define CS_GUARD1     0x80091DB0u   /* FUN_80091DB0: addiu sp,sp,-0x38 */
#define CS_GUARD1_W   0x27BDFFC8u
#define CS_GUARD2     0x80093138u   /* FUN_80093138: addiu sp,sp,-0x50 */
#define CS_GUARD2_W   0x27BDFFB0u
#define CS_SELECTABLE 0x80096FA8u
#define CS_MODE       0x8005D2C4u
#define CS_HUMAN      0x8005E6C8u
#define CS_FONTS      0x8005E2B8u
#define CS_NAME_TABLE 0x80096DD8u     /* Selector name descriptors, 8 bytes per character. */
#define CS_CLUT_MAX_BYTES 512u        /* 256-entry 16-bit portrait CLUT. */
#define CS_PORTRAIT_TABLE 0x80096438u
#define CS_CLUT_SETTLE_FRAMES 8u      /* Frames a side CLUT is re-uploaded after a portrait change. */
#define CS_GASO_NAME_ENTRY 0x80096E20u /* Character 9's selector name descriptor. */
#define CS_NAME_FIELDS 5u             /* u, v, width, height, texture sheet. */
#define CS_NAME_DRAW_SITE 0x80093474u /* Before JAL to per-player name consumer. */
#define CS_NAME_DRAW_WORD 0x0C024D41u /* jal 0x80093504, original JP overlay007. */
#define CS_ROOT_ADDR 0x8005D3D4u     /* native root module id */
#define CS_ROOT_SELECT 12u
#define CS_ROOT_SELECT_ALT 13u
#define CS_PHASE_ADDR 0x80096F94u    /* selector phase: 1 choosing, >=2 confirmed/stage */
#define CS_CONFIRMED_CHR 0x8005E6A0u /* + side*4 */
/* Final HD portrait identity per side (installed bag2jp_charsel_hd pack keys). */
#define CS_HD_PAGE_X 512u
#define CS_HD_PAGE_STEP 128u
#define CS_HD_CLUT_X 512u
#define CS_HD_CLUT_Y 240u
#define CS_HD_CLUT_STEP 8u
#define CS_HD_DEPTH_8BPP 1u
#define CS_HD_PALETTE_MAX 235u
#define CS_HD_FRIDA_SRC 0x0DF543E9547BF883ull
#define CS_HD_FRIDA_PAL 0x8F9ED1396FFD8B12ull
#define CS_HD_COMET_PAL 0x23F92BC8D5B5AAD3ull
#define CS_HD_GASO_SRC 0xD1F36DAEBACA74C2ull
#define CS_HD_GASO_PAL 0x61E197B20D89CB1Eull
#define CS_HD_BIO_PAL 0x1B5B54D6C25AC7A0ull

/* SIO-order pad bits (active low in the frames) */
#define B_UP 0x0010u
#define B_RIGHT 0x0020u
#define B_DOWN 0x0040u
#define B_LEFT 0x0080u
#define B_TRI 0x1000u
#define B_CIRCLE 0x2000u
#define B_CROSS 0x4000u

int bag2jp_bag1_has_version(int chr);
int bag2jp_bag1_get_version(int chr, int side);
void bag2jp_bag1_set_version(int chr, int side, int v);
int bag2jp_mods_menu_pad_filter(const PSXModPadFrame* in, PSXModPadOutput* out);
int bag2jp_netsync_linked(void);
void bag2jp_netsync_send_pick(int side, int chr, int version);

enum { P_IDLE, P_OPEN, P_REPLAY, P_SWALLOW };
typedef struct {
    int phase, chr, side, row, version, costume, has_version, replay_t, open_t;
    uint32_t replay_btn, prev;
} CsPopup;
static CsPopup s_pop[2];
static int s_enabled;
static int s_cur_gaso[2] = {-1, -1};
static char s_dir[1024];
static atomic_int s_dirty, s_visible;
static atomic_uint s_pending_sfx;

static FILE* s_logf;
static void cs_log(const char* fmt, ...) {
    if (!s_logf) {
        const char* b = SDL_GetBasePath(); char p[1024];
        snprintf(p, sizeof p, "%sbag2jp_charsel_popup.log", b ? b : "");
        s_logf = fopen(p, "w"); if (!s_logf) return;
    }
    va_list ap; va_start(ap, fmt); vfprintf(s_logf, fmt, ap); va_end(ap);
    fputc('\n', s_logf); fflush(s_logf);
}

/* ------------------------------------------------------------------ drawing (render thread) */
#define CV_W 1280
#define CV_H 960
#define CV_SX (CV_W / 512.0)
#define CV_SY (CV_H / 240.0)
typedef struct { int w, h; unsigned char* px; } CsImg;
/* Rows 5 (normal), 6 (selected) and 3 (native stage names) of font atlas a. */
#define CS_FONT_STAGE 2
static CsImg s_font[3];
static uint8_t s_glyph[96][3], s_glyph_h;
static int s_have_glyphs;
static uint32_t* s_canvas;
static CsPopup s_draw[2];                   /* snapshot for the render thread */
static int s_popup_transform, s_popup_dx;
static double s_popup_scale, s_popup_center; /* render-thread-only opening transform */

static int cs_load_png(const char* name, CsImg* im) {
    char p[1200]; snprintf(p, sizeof p, "%s/%s", s_dir, name);
    im->px = NULL;
    FILE* f = fopen(p, "rb"); if (!f) return 0;
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return 0; }
    long n = ftell(f);
    if (n <= 0 || n > 2 * 1024 * 1024 || fseek(f, 0, SEEK_SET) != 0) { fclose(f); return 0; }
    unsigned char* buf = (unsigned char*)malloc((size_t)n);
    if (!buf || fread(buf, 1, (size_t)n, f) != (size_t)n) { fclose(f); free(buf); return 0; }
    fclose(f);
    int c; im->px = stbi_load_from_memory(buf, (int)n, &im->w, &im->h, &c, 4); free(buf);
    return im->px != NULL;
}
static CsImg* cs_font(int style) {
    static const char* const names[3] = {"font_a05.png", "font_a06.png", "font_a03.png"};
    const int i = style == CS_FONT_STAGE ? CS_FONT_STAGE : style ? 1 : 0;
    CsImg* im = &s_font[i];
    if (!im->px) cs_load_png(names[i], im);
    return im->px ? im : NULL;
}
static void cv_blend(uint32_t* o, unsigned r, unsigned g, unsigned b, double a) {
    if (s_popup_transform) {
        const size_t pos = (size_t)(o - s_canvas);
        const int x = (int)(pos % CV_W) + s_popup_dx;
        const int y = (int)(s_popup_center + ((int)(pos / CV_W) - s_popup_center) * s_popup_scale + 0.5);
        if (x < 0 || x >= CV_W || y < 0 || y >= CV_H) return;
        o = &s_canvas[y * CV_W + x];
    }
    const double oa = ((*o >> 24) & 255) / 255.0, na = a + oa * (1 - a);
    if (na <= 0) return;
    const unsigned orr = (*o >> 16) & 255, og = (*o >> 8) & 255, ob = *o & 255;
    const unsigned rr = (unsigned)((r * a + orr * oa * (1 - a)) / na), gg = (unsigned)((g * a + og * oa * (1 - a)) / na),
                   bb = (unsigned)((b * a + ob * oa * (1 - a)) / na);
    *o = ((unsigned)(na * 255 + 0.5) << 24) | (rr << 16) | (gg << 8) | bb;
}
static void cv_round_rect(double px0, double py0, double px1, double py1, double r, uint32_t c) {
    const double x0 = px0 * CV_SX, y0 = py0 * CV_SY, x1 = px1 * CV_SX, y1 = py1 * CV_SY, R = r * CV_SX;
    const double ca = ((c >> 24) & 255) / 255.0;
    for (int y = (int)y0; y < (int)y1; ++y) for (int x = (int)x0; x < (int)x1; ++x) {
        if (x < 0 || y < 0 || x >= CV_W || y >= CV_H) continue;
        double dx = 0, dy = 0;
        if (x + 0.5 < x0 + R) dx = x0 + R - x - 0.5; else if (x + 0.5 > x1 - R) dx = x + 0.5 - (x1 - R);
        if (y + 0.5 < y0 + R) dy = y0 + R - y - 0.5; else if (y + 0.5 > y1 - R) dy = y + 0.5 - (y1 - R);
        double a = R + 0.5 - sqrt(dx * dx + dy * dy); if (a <= 0) continue; if (a > 1) a = 1;
        cv_blend(&s_canvas[y * CV_W + x], (c >> 16) & 255, (c >> 8) & 255, c & 255, a * ca);
    }
}
static void cv_dot(double px, double py, double r_canvas, uint32_t c) {
    const double cx = px * CV_SX, cy = py * CV_SY;
    for (int y = (int)(cy - r_canvas - 1); y <= (int)(cy + r_canvas + 1); ++y)
        for (int x = (int)(cx - r_canvas - 1); x <= (int)(cx + r_canvas + 1); ++x) {
            if (x < 0 || y < 0 || x >= CV_W || y >= CV_H) continue;
            const double d = sqrt((x + 0.5 - cx) * (x + 0.5 - cx) + (y + 0.5 - cy) * (y + 0.5 - cy));
            double a = r_canvas + 0.5 - d; if (a <= 0) continue; if (a > 1) a = 1;
            cv_blend(&s_canvas[y * CV_W + x], (c >> 16) & 255, (c >> 8) & 255, c & 255, a);
        }
}
static void cv_glyph(const CsImg* at, int u, int v, int w, int h, double px, double py, double k) {
    const double S = at->w / 256.0;
    const int dw = (int)(w * CV_SX * k + 0.5), dh = (int)(h * CV_SY * k + 0.5);
    const int X = (int)(px * CV_SX), Y = (int)(py * CV_SY);
    for (int j = 0; j < dh; ++j) {
        const double sy = (v + (j + 0.5) / dh * h) * S - 0.5;
        const int y0 = (int)sy; const double fy = sy - y0;
        if (Y + j < 0 || Y + j >= CV_H || y0 < 0 || y0 + 1 >= at->h) continue;
        for (int i = 0; i < dw; ++i) {
            const double sx = (u + (i + 0.5) / dw * w) * S - 0.5;
            const int x0 = (int)sx; const double fx = sx - x0;
            if (X + i < 0 || X + i >= CV_W || x0 < 0 || x0 + 1 >= at->w) continue;
            const unsigned char* a = at->px + ((size_t)y0 * at->w + x0) * 4;
            const unsigned char* b = a + 4; const unsigned char* c = a + (size_t)at->w * 4; const unsigned char* d = c + 4;
            double col[4];
            for (int ch = 0; ch < 4; ++ch)
                col[ch] = (a[ch] * (1 - fx) + b[ch] * fx) * (1 - fy) + (c[ch] * (1 - fx) + d[ch] * fx) * fy;
            const double al = col[3] / 255.0; if (al < 0.02) continue;
            cv_blend(&s_canvas[(Y + j) * CV_W + X + i], (unsigned)col[0], (unsigned)col[1], (unsigned)col[2], al);
        }
    }
}
static double cv_text_w(const char* s, double k) {
    double w = 0;
    for (; *s; ++s) {
        const int c = (unsigned char)*s - 0x20;
        w += (c <= 0 || c >= 96 || s_glyph[c][0] == 0xFF) ? 9 * k : s_glyph[c][2] * k;
    }
    return w;
}
static void cv_text(const char* s, double x, double y, int selected, double k) {
    const CsImg* at = cs_font(selected); if (!at || !s_have_glyphs) return;
    for (; *s; ++s) {
        const int c = (unsigned char)*s - 0x20;
        if (c <= 0 || c >= 96 || s_glyph[c][0] == 0xFF) { x += 9 * k; continue; }
        cv_glyph(at, s_glyph[c][0], s_glyph[c][1], s_glyph[c][2], s_glyph_h, x, y, k);
        x += s_glyph[c][2] * k;
    }
}

static void cv_tri(double px, double py, double size, int right, uint32_t c) {   /* small arrow */
    const double cx = px * CV_SX, cy = py * CV_SY, s = size * CV_SY;
    for (int y = (int)(cy - s - 1); y <= (int)(cy + s + 1); ++y)
        for (int x = (int)(cx - s - 1); x <= (int)(cx + s + 1); ++x) {
            if (x < 0 || y < 0 || x >= CV_W || y >= CV_H) continue;
            const double dx = right ? x + 0.5 - (cx - s * 0.5) : (cx + s * 0.5) - (x + 0.5);
            const double half = s - dx * 0.9;             /* tip at dx = s/0.9 */
            const double a = half + 0.5 - fabs(y + 0.5 - cy);
            if (dx < -0.5 || a <= 0) continue;
            cv_blend(&s_canvas[y * CV_W + x], (c >> 16) & 255, (c >> 8) & 255, c & 255, a > 1 ? 1 : a);
        }
}
static void cs_compose_one(const CsPopup* p) {
    const double w = 150, x0 = p->side ? 512 - 6 - w : 6, x1 = x0 + w, k = 0.6;
    const int rows = p->has_version ? 2 : 1;
    const double row_h = s_glyph_h * k + 8, top = 92, y0 = top - 26, y1 = top + rows * row_h + 20;
    /* Difficulty unfolds vertically over eight game frames; add the short metal-impact shake. */
    static const int shake[8] = {0, -2, 2, -1, 1, -1, 1, 0};
    s_popup_transform = p->open_t < 8;
    s_popup_scale = (p->open_t + 1) / 8.0;
    s_popup_center = (y0 + y1) * 0.5 * CV_SY;
    s_popup_dx = s_popup_transform ? (int)(shake[p->open_t] * CV_SX) : 0;
    cv_round_rect(x0 + 3, y0 + 3, x1 + 3, y1 + 3, 6, 0x90303848u);       /* shadow */
    cv_round_rect(x0, y0, x1, y1, 6, 0xFFF2F2F2u);
    cv_text(p->side ? (bag2jp_vs_cpu_is_side2_cpu() ? "CPU" : "PLAYER 2") : "PLAYER 1", x0 + 9, y0 + 6, 1, 0.85);
    for (int r = 0; r < rows; ++r) {
        const int is_version = p->has_version && r == 0;
        const int sel = r == p->row;
        const double y = top + r * row_h, cy = y + s_glyph_h * k * 0.5;
        if (sel) cv_dot(x0 + 8, cy, 7.0, 0xFFD85840u);
        cv_text(is_version ? "GAME" : "COSTUME", x0 + 14, y, sel, k);
        const char* v;
        if (is_version) {
            if (p->chr == 9) v = p->version ? "GAS-O" : "BI-O";
            else if (p->chr == 2) v = p->version ? "FRIDA" : "COMET";
            else v = p->version ? "BAG 1" : "BAG 2";
        } else {
            v = p->costume ? "B" : "A";
        }
        const double vw = cv_text_w(v, k), vc = x1 - 24;          /* value centred between arrows */
        cv_text(v, vc - vw / 2, y, sel, k);
        if (sel) { cv_tri(vc - vw / 2 - 7, cy, 2.6, 0, 0xFFD85840u); cv_tri(vc + vw / 2 + 7, cy, 2.6, 1, 0xFFD85840u); }
    }
    cv_text("O OK  X BACK", x0 + 9, y1 - 14, 0, 0.58);
    s_popup_transform = 0;
}
static void cs_compose_level_popup(const Bag2jpVsCpuLevelView* lv) {
    static const char* const k_names[4] = {"EASY", "NORMAL", "HARD", "VERY HARD"};
    const double w = 150, x0 = 512 - 6 - w, x1 = x0 + w, k = 0.6;
    const int rows = 4;
    const double row_h = s_glyph_h * k + 8, top = 74, y0 = top - 26, y1 = top + rows * row_h + 20;
    static const int shake[8] = {0, -2, 2, -1, 1, -1, 1, 0};
    const int ot = lv->open_t < 0 ? 0 : (lv->open_t > 8 ? 8 : lv->open_t);
    s_popup_transform = ot < 8;
    s_popup_scale = (ot + 1) / 8.0;
    s_popup_center = (y0 + y1) * 0.5 * CV_SY;
    s_popup_dx = s_popup_transform ? (int)(shake[ot] * CV_SX) : 0;
    cv_round_rect(x0 + 3, y0 + 3, x1 + 3, y1 + 3, 6, 0x90303848u);
    cv_round_rect(x0, y0, x1, y1, 6, 0xFFF2F2F2u);
    cv_text("CPU LEVEL", x0 + 9, y0 + 6, 1, 0.85);
    for (int r = 0; r < rows; ++r) {
        const int sel = (r == lv->sel);
        const double y = top + r * row_h, cy = y + s_glyph_h * k * 0.5;
        if (sel) cv_dot(x0 + 8, cy, 7.0, 0xFFD85840u);
        cv_text(k_names[r], x0 + 18, y, sel, k);
    }
    cv_text("O OK  X BACK", x0 + 9, y1 - 14, 0, 0.58);
    s_popup_transform = 0;
}
#include "bag2jp_stage_select.inc"

static void cs_compose(void) {
    if (!s_canvas) s_canvas = (uint32_t*)malloc((size_t)CV_W * CV_H * 4);
    if (!s_canvas) return;
    memset(s_canvas, 0, (size_t)CV_W * CV_H * 4);
    for (int i = 0; i < 2; ++i) if (s_draw[i].phase == P_OPEN) cs_compose_one(&s_draw[i]);
    Bag2jpVsCpuLevelView lv = {0};
    bag2jp_vs_cpu_get_level_view(&lv);
    if (lv.open) cs_compose_level_popup(&lv);
    cs_stage_compose();
}
static void cs_draw(int width, int height, void* ctx) {
    (void)ctx;
    Bag2jpVsCpuLevelView lv = {0};
    bag2jp_vs_cpu_get_level_view(&lv);
    if (!atomic_load(&s_visible) && !atomic_load(&cs_stage_visible) && !lv.open) return;
    const int upload = atomic_exchange(&s_dirty, 0);
    if (upload) cs_compose();
    if (s_canvas) gl_renderer_draw_host_overlay(s_canvas, CV_W, CV_H, upload, width, height);
}

/* ------------------------------------------------------------------ game side (emulation thread) */
static int cs_screen_active(void) {
    return psx_mod_read_word(CS_GUARD1) == CS_GUARD1_W && psx_mod_read_word(CS_GUARD2) == CS_GUARD2_W;
}
static void cs_read_glyphs(void) {
    const uint32_t t = psx_mod_read_word(CS_FONTS + 4u);
    if ((t & 0xFF000000u) != 0x80000000u) { s_have_glyphs = 0; return; }
    s_glyph_h = psx_mod_read_byte(t + 2u);
    for (int c = 0; c < 96; ++c)
        for (int k = 0; k < 3; ++k) s_glyph[c][k] = psx_mod_read_byte(t + 4u + (uint32_t)c * 3u + (uint32_t)k);
    s_have_glyphs = s_glyph_h > 0 && s_glyph_h < 40;
}
static void cs_publish(void) {
    memcpy(s_draw, s_pop, sizeof s_draw);
    atomic_store(&s_visible, s_pop[0].phase == P_OPEN || s_pop[1].phase == P_OPEN);
    atomic_store(&s_dirty, 1);
}
static void cs_queue_sfx(unsigned cue) {
    if (cue >= 0x200u && cue <= 0x202u) atomic_fetch_or(&s_pending_sfx, 1u << (cue - 0x200u));
}
/* Characters whose BAG1 version swaps the selector portrait (Bi-O->Gas-O, Comet->Frida). */
#define CS_CHR_FRIDA 2
#define CS_CHR_GASO 9
static int cs_is_alt_portrait_chr(int chr) { return chr == CS_CHR_GASO || chr == CS_CHR_FRIDA; }
static int cs_alt_preview(int side, int chr) {
    const CsPopup* p = &s_pop[side];
    /* The native confirmed-character slot is cleared on selector reentry.
     * Outside an open/replayed choice, preview the retained version instead. */
    if ((p->phase == P_OPEN || p->phase == P_REPLAY) && p->chr == chr) return p->version != 0;
    return bag2jp_bag1_get_version(chr, side) != 0;
}
static void cs_set_alt_name(int chr, int want_alt) {
    /* Embedded GAS-O/FRIDA (042.tim) and native BI-O/COMET (041.tim) asset rectangles;
     * stock values read from 007.dbi 0x80096DD8 + char*8. */
    static const uint8_t gaso[CS_NAME_FIELDS] = {0, 226, 115, 29, 1};
    static const uint8_t bio[CS_NAME_FIELDS] = {0, 62, 129, 31, 0};
    static const uint8_t frida[CS_NAME_FIELDS] = {0, 190, 115, 29, 1};
    static const uint8_t comet[CS_NAME_FIELDS] = {0, 37, 168, 25, 0};
    const uint8_t* name = chr == CS_CHR_FRIDA ? (want_alt ? frida : comet) : (want_alt ? gaso : bio);
    for (uint32_t i = 0; i < CS_NAME_FIELDS; ++i)
        psx_mod_write_byte(CS_NAME_TABLE + (uint32_t)chr * 8u + i, name[i]);
}
/* Pin each player's final HD portrait to the chosen version. Stage loading reuploads one
 * shared CLUT for both sides, so the native palette cannot carry the identity there. */
static void cs_update_forced_portraits(void) {
    HdTextureOverride rules[2];
    size_t count = 0;
    const uint32_t root = psx_mod_read_word(CS_ROOT_ADDR);
    if (s_enabled && cs_screen_active() && (root == CS_ROOT_SELECT || root == CS_ROOT_SELECT_ALT)) {
        const uint32_t phase = psx_mod_read_word(CS_PHASE_ADDR);
        for (int s = 0; s < 2; ++s) {
            const int chr = phase >= 2u ? (int)psx_mod_read_word(CS_CONFIRMED_CHR + (uint32_t)s * 4u)
                                        : (int8_t)psx_mod_read_byte(CS_PLAYER + 0x20u * (uint32_t)s + 0x1Au);
            if (!cs_is_alt_portrait_chr(chr)) continue;
            const int alt = phase >= 2u ? bag2jp_bag1_get_version(chr, s) != 0 : cs_alt_preview(s, chr);
            const int frida = chr == CS_CHR_FRIDA;
            rules[count++] = (HdTextureOverride){
                .source_hash = frida ? CS_HD_FRIDA_SRC : CS_HD_GASO_SRC,
                .palette_hash = frida ? (alt ? CS_HD_FRIDA_PAL : CS_HD_COMET_PAL)
                                      : (alt ? CS_HD_GASO_PAL : CS_HD_BIO_PAL),
                .page_x = (uint16_t)(CS_HD_PAGE_X + (uint32_t)s * CS_HD_PAGE_STEP),
                .page_y = 0,
                .clut_x = (uint16_t)CS_HD_CLUT_X,
                .clut_y = (uint16_t)(CS_HD_CLUT_Y + (uint32_t)s * CS_HD_CLUT_STEP),
                .depth = (uint8_t)CS_HD_DEPTH_8BPP,
                .palette_min = 0,
                .palette_max = (uint8_t)CS_HD_PALETTE_MAX,
            };
        }
    }
    /* The runtime ignores unchanged rule sets; an empty set restores native matching. */
    psx_mod_set_hd_texture_overrides(count ? rules : NULL, count);
}
/* Function-entry callback: guest calls are forbidden from instruction/pad callbacks. */
static void cs_feedback_hook(struct CPUState* cpu, uint32_t address) {
    const unsigned pending = atomic_exchange(&s_pending_sfx, 0);
    if (!s_enabled || !cs_screen_active() || psx_mod_read_word(address) != 0x27BDFFD8u) return;
    for (unsigned i = 0; i < 3; ++i) if (pending & (1u << i)) {
        const uint32_t slot = psx_mod_call_guest(cpu, 0x8002E478u, address, 0x200u + i, ~0u, ~0u, ~0u);
        cs_log("feedback: cue %04x slot %d", 0x200u + i, (int32_t)slot);
    }
    /* Per-side BAG1 portrait selection, including the transition to stage select. */
    const uint32_t select_phase = psx_mod_read_word(0x80096F94u);
    static int s_last_stage_phase = -1;
    const int is_stage_phase = (select_phase >= 2u) ? 1 : 0;
    if (is_stage_phase != s_last_stage_phase) {
        s_last_stage_phase = is_stage_phase;
        s_cur_gaso[0] = -1;
        s_cur_gaso[1] = -1;
    }
    int act[2], want[2];
    for (int s = 0; s < 2; ++s) {
        const int chr = (int8_t)psx_mod_read_byte(CS_PLAYER + 0x20u * (uint32_t)s + 0x1Au);
        /* During stage select (phases 2, 3, etc.), player slots are frozen/reused; check confirmed character */
        act[s] = (select_phase >= 2) ? (int)psx_mod_read_word(0x8005E6A0u + (uint32_t)s * 4u) : chr;
        want[s] = !cs_is_alt_portrait_chr(act[s]) ? 0
                : (select_phase >= 2) ? (bag2jp_bag1_get_version(act[s], s) != 0) : cs_alt_preview(s, chr);
    }
    /* Same character on both sides with different versions: the shared palette can only hold one entry
     * 235, and native re-uploads (stage select entry, cursor moves) copy it to both sides. */
    const int conflict = act[0] == act[1] && want[0] != want[1];
    for (int s = 0; s < 2; ++s) {
        const uint32_t b = CS_PLAYER + 0x20u * (uint32_t)s;
        const int anim = (uint8_t)psx_mod_read_byte(b + 0x18u);
        const int want_gaso = want[s];
        const int active_chr = act[s];
        /* want_gaso: the BAG1 portrait (Gas-O or Frida) for active_chr */
        if (!cs_is_alt_portrait_chr(active_chr)) {
            s_cur_gaso[s] = -1;
        } else {
            /* Note: We do NOT overwrite the global table at 0x80096414 with Gas-O color,
             * because that shared global would overwrite Bi-O's background when returning to char select!
             * The per-player background tint is handled in cs_char_name_hook before the name draw. */

            static int s_cur_alt_chr[2] = {-1, -1};
            if (s_cur_alt_chr[s] != active_chr) { s_cur_alt_chr[s] = active_chr; s_cur_gaso[s] = -1; }
            {
                const int was_switch = (s_cur_gaso[s] != -1 && want_gaso != s_cur_gaso[s]);
                const int changed = (want_gaso != s_cur_gaso[s]);
                s_cur_gaso[s] = want_gaso;
                /* Toggle CLUT entry 235 (011-028.tim max index): 0x7FFF = stock portrait, 0x7FFE = BAG1 portrait.
                 * Bi-O 1B5B54D6C25AC7A0 / Gas-O 61E197B20D89CB1E; Comet/Frida hashes come from gen_charsel_pack.py.
                 * The source palette is per character (chr*48 + 0x18) and shared when both sides pick the same
                 * character: set this side's entry and upload it to this side's CLUT rect (side*48 + 0x20)
                 * right away (LoadImage copies synchronously), so the other side can reuse the buffer.
                 * The source must be main RAM: psx_mod_psyq_load_image rejects Expansion 1 guest memory. */
                const uint32_t chr_off = (uint32_t)active_chr * 48u;
                /* Native 007.dbi 80090644/8009064C still call portrait loader 80092318 at
                 * stage entry. It uses 80096438 for both source and side rect; 800967C8
                 * belongs to stage images (loader 800923D0), not the character portraits. */
                const uint32_t src_clut = psx_mod_read_word(CS_PORTRAIT_TABLE + chr_off + 0x18u);
                const uint32_t rect_addr = CS_PORTRAIT_TABLE + 0x20u + (uint32_t)s * 48u;
                /* Native code re-uploads the portrait on cursor moves, possibly a frame after the change is
                 * seen here, so keep correcting the side rect for a few frames after each change, and every
                 * frame while both sides share the palette with different versions. */
                static uint8_t s_settle[2];
                if (changed || conflict) s_settle[s] = CS_CLUT_SETTLE_FRAMES;
                if (src_clut != 0) psx_mod_write_half(src_clut + 235u * 2u, want_gaso ? 0x7FFEu : 0x7FFFu);
                if (src_clut != 0 && s_settle[s] != 0) {
                    --s_settle[s];
                    const uint32_t rx = psx_mod_read_half(rect_addr + 0u);
                    const uint32_t ry = psx_mod_read_half(rect_addr + 2u);
                    const uint32_t rw = psx_mod_read_half(rect_addr + 4u);
                    const uint32_t rh = psx_mod_read_half(rect_addr + 6u);
                    if (rw > 0 && rh > 0 && rx < 1024u && ry < 512u && rw * rh * 2u <= CS_CLUT_MAX_BYTES &&
                        !psx_mod_psyq_load_image(rx, ry, rw, rh, src_clut))
                        cs_log("charsel: side %d CLUT upload refused (src %08x)", s, src_clut);
                }
                if (!changed) continue;

                /* If switching versions between Bi-O and Gas-O on the same slot, trigger the native portrait vibration/shake */
                if (was_switch && select_phase < 2u && anim > 2) {
                    psx_mod_write_byte(b + 0x18u, 0);
                }
                if (select_phase < 2u) {
                    static const char* const names[2][2] = {{"Comet", "Frida"}, {"Bi-O", "Gas-O"}};
                    cs_log("charsel: side %d portrait -> %s", s, names[active_chr == CS_CHR_GASO][want_gaso]);
                }
            }
        }
    }
}
static void cs_neutral(PSXModPadOutput* out, uint32_t buttons) {
    out->buttons = buttons; out->type = PSX_MOD_PAD_DIGITAL;
    out->lx = out->ly = out->rx = out->ry = 0x80;
}

#define CS_MIRROR_SB   0x80091B6Cu
#define CS_MIRROR_W    0xA0C2001Cu

static void cs_mirror_patch(void) {
    if (!s_enabled || !cs_screen_active()) return;
    if (psx_mod_read_word(CS_MIRROR_SB - 4u) != 0x38E20001u) return;
    const uint32_t w = psx_mod_read_word(CS_MIRROR_SB);
    if (w != CS_MIRROR_W && w != 0u) return;
    const int g0 = (int8_t)psx_mod_read_byte(CS_PLAYER + 0x1Au);
    const int g1 = (int8_t)psx_mod_read_byte(CS_PLAYER + 0x20u + 0x1Au);
    const int c0 = (g0 >= 0 && g0 < 18) ? (int)psx_mod_read_word(0x80096D80u + (uint32_t)g0 * 4u) : -1;
    const int c1 = (g1 >= 0 && g1 < 18) ? (int)psx_mod_read_word(0x80096D80u + (uint32_t)g1 * 4u) : -1;
    const int want_nop = (c0 >= 0 && c0 == c1 && bag2jp_bag1_has_version(c0) &&
                          bag2jp_bag1_get_version(c0, 0) != bag2jp_bag1_get_version(c0, 1)) ? 1 : 0;
    if (want_nop && w != 0u) {
        psx_mod_write_code_word(CS_MIRROR_SB, 0u);
        cs_log("mirror-patch: skip flip char %d (v0=%d v1=%d)", c0,
               bag2jp_bag1_get_version(c0, 0), bag2jp_bag1_get_version(c0, 1));
    } else if (!want_nop && w != CS_MIRROR_W) {
        psx_mod_write_code_word(CS_MIRROR_SB, CS_MIRROR_W);
    }
}

/* side = the player block this pad drives (0/1); state is kept per side */
static int cs_run(int side, const PSXModPadFrame* in, PSXModPadOutput* out) {
    CsPopup* p = &s_pop[side];
    const uint32_t down = ~in->buttons & 0xFFFFu, press = down & ~p->prev;
    p->prev = down;
    if (p->phase == P_IDLE) {
        if (!(press & (B_CIRCLE | B_TRI)) || !cs_screen_active()) return 0;
        const uint32_t b = CS_PLAYER + 0x20u * (uint32_t)side;
        if ((int8_t)psx_mod_read_byte(b + 0x19u) != side || psx_mod_read_byte(b + 0x1Eu) != 1) return 0;
        const int idx = (int8_t)psx_mod_read_byte(b + 0x1Au);
        if (idx < 0 || idx > 31 || !(psx_mod_read_word(CS_SELECTABLE) & (1u << idx))) return 0;
        if (!s_have_glyphs) cs_read_glyphs();
        p->side = (int8_t)psx_mod_read_byte(b + 0x19u);
        p->chr = idx;
        p->has_version = bag2jp_bag1_has_version(idx);
        p->version = bag2jp_bag1_get_version(idx, p->side);
        /* Triangle (or Select/Start + Circle) is the game's own costume B shortcut: start there */
        p->costume = (press & B_TRI) || (down & 0x0009u) ? 1 : 0;
        p->row = 0; p->open_t = 0; p->phase = P_OPEN;
        cs_queue_sfx(0x201u);
        cs_log("open: side %d char %d (bag1 version %d, current %d)", p->side, idx, p->has_version, p->version);
        cs_publish();
        cs_neutral(out, 0xFFFFu); return 1;
    }
    if (p->phase == P_OPEN) {
        const int rows = p->has_version ? 2 : 1;
        if (!cs_screen_active()) { p->phase = P_SWALLOW; cs_publish(); }
        else if (press & (B_UP | B_DOWN)) { p->row = (p->row + 1) % rows; cs_queue_sfx(0x200u); }
        else if (press & (B_LEFT | B_RIGHT)) {
            if (p->has_version && p->row == 0) p->version ^= 1; else p->costume ^= 1;
            cs_queue_sfx(0x200u);
        } else if (press & B_CIRCLE) {
            if (p->has_version) {
                bag2jp_bag1_set_version(p->chr, p->side, p->version);
                bag2jp_netsync_send_pick(p->side, p->chr, p->version);   /* online: the other PC too */
            }
            cs_mirror_patch();
            p->replay_btn = p->costume ? B_TRI : B_CIRCLE;
            p->replay_t = 0; p->phase = P_REPLAY;
            cs_log("confirm: side %d char %d version %s costume %c", p->side, p->chr,
                   p->has_version ? (p->version ? "BAG1" : "BAG2") : "-", p->costume ? 'B' : 'A');
        } else if (press & B_CROSS) { p->phase = P_SWALLOW; cs_queue_sfx(0x202u); cs_log("cancel: side %d", p->side); }
        if (press) cs_publish();
        cs_neutral(out, 0xFFFFu); return 1;
    }
    if (p->phase == P_REPLAY) {
        /* a few neutral polls, then the confirm button held for a few polls (the game samples
         * pressed = held & ~previous once per game frame) */
        const int t = p->replay_t++;
        cs_neutral(out, t >= 4 && t < 10 ? (0xFFFFu & ~p->replay_btn) : 0xFFFFu);
        if (p->replay_t >= 10) p->phase = P_SWALLOW;
        return 1;
    }
    /* P_SWALLOW: hand the pad back once everything is released */
    if (!down) { p->phase = P_IDLE; return 0; }
    cs_neutral(out, 0xFFFFu); return 1;
}

/* offline: port -> side (2P: same; 1P: port 1 drives the human's side) */
static int cs_filter(int port, const PSXModPadFrame* in, PSXModPadOutput* out) {
    if (!s_enabled || port < 0 || port > 1 || bag2jp_netsync_linked()) return 0;
    const int mode = (int16_t)psx_mod_read_half(CS_MODE);
    int side = port;
    if (mode != 2) { if (port != 0) return 0; side = (int8_t)psx_mod_read_byte(CS_HUMAN) & 1; }
    return cs_run(side, in, out);
}
int bag2jp_charsel_pad_filter(const PSXModPadFrame* in, PSXModPadOutput* out) {
    if ((int)in->player == 0 && bag2jp_vs_cpu_port0(in, out)) return 1;
    if ((int)in->player == 1 && bag2jp_vs_cpu_port1(in, out)) return 1;
    return cs_filter((int)in->player, in, out);
}
/* online (bag2jp_netsync.c): this PC's own pad drives its own side only, before the buttons are
 * sent; the other player's buttons arrive already resolved by their PC's popup */
int bag2jp_charsel_filter_side(int side, const PSXModPadFrame* in, PSXModPadOutput* out) {
    if (!s_enabled || side < 0 || side > 1) return 0;
    return cs_run(side, in, out);
}
static int cs_port0(const PSXModPadFrame* in, PSXModPadOutput* out) {
    if (bag2jp_mods_menu_pad_filter(in, out)) return 1;      /* MODS screen first */
    return bag2jp_charsel_pad_filter(in, out);
}
static int cs_port1(const PSXModPadFrame* in, PSXModPadOutput* out) {
    return bag2jp_charsel_pad_filter(in, out);
}
int bag2jp_charsel_popup_open(int side) {
    return (side >= 0 && side <= 1) ? (s_pop[side].phase != P_IDLE) : 0;
}
void bag2jp_charsel_mark_dirty(void) {
    atomic_store(&s_dirty, 1);
}

static const PSXModPadTransform s_tr0 = { sizeof(PSXModPadTransform), PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DIGITAL) |
                                          PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DUALSHOCK), PSX_MOD_PAD_DIGITAL, cs_port0 };
static const PSXModPadTransform s_tr1 = { sizeof(PSXModPadTransform), PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DIGITAL) |
                                          PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DUALSHOCK), PSX_MOD_PAD_DIGITAL, cs_port1 };
/* netsync puts these back when an online link ends */
void bag2jp_charsel_reattach(void) {
    if (!s_enabled) return;
    (void)psx_mod_set_pad_transform(0, &s_tr0);
    (void)psx_mod_set_pad_transform(1, &s_tr1);
}
int bag2jp_charsel_enabled(void) { return s_enabled; }

/* Mirror rule (FUN_80091AE8): when both players pick the same character and costume, the later one
 * gets the other costume (`sb v0,0x1c(a2)` at 0x80091B6C, v0 = costume ^ 1). Not needed when they
 * picked different game versions of that character: keep the costume. */
static void cs_mirror_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!s_enabled) return;
    const uint32_t b = cpu->gpr[6];
    const int side = (int8_t)psx_mod_read_byte(b + 0x19u) & 1, idx = (int8_t)psx_mod_read_byte(b + 0x1Au);
    if (!bag2jp_bag1_has_version(idx) || bag2jp_bag1_get_version(idx, side) == bag2jp_bag1_get_version(idx, side ^ 1)) return;
    cpu->gpr[2] = cpu->gpr[7];                     /* store the costume it already has */
    cs_log("mirror: player %d keeps costume %c (other game version)", side + 1, cpu->gpr[7] ? 'B' : 'A');
}

/* Prepare the shared descriptor before EACH player's name consumer, not after
 * its draw call (8009347C), which would display the other player's last name. */
static void cs_char_name_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!s_enabled || !cs_screen_active()) return;
    const uint32_t s3 = cpu->gpr[19]; /* $s3 = current player block pointer */
    if (s3 < CS_PLAYER || s3 > CS_PLAYER + 0x40u) return;
    const int side = (int8_t)psx_mod_read_byte(s3 + 0x19u);
    const int chr = (int8_t)psx_mod_read_byte(s3 + 0x1Au);
    if (!cs_is_alt_portrait_chr(chr) || side < 0 || side > 1) return;
    const int confirmed_chr = (int)psx_mod_read_word(0x8005E6A0u + (uint32_t)side * 4u);
    const uint32_t select_phase = psx_mod_read_word(0x80096F94u);
    int want_gaso = 0;
    if (select_phase >= 2) {
        if (confirmed_chr == chr) want_gaso = (bag2jp_bag1_get_version(chr, side) != 0);
    } else {
        want_gaso = cs_alt_preview(side, chr);
    }
    const uint32_t sp = cpu->gpr[29];
    cs_set_alt_name(chr, want_gaso);
    if (chr == CS_CHR_FRIDA) {
        /* Frida keeps Comet's native tint unless her BAG1 version is shown: BAG1 orange. */
        if (want_gaso) {
            psx_mod_write_byte(sp + 0x28u, 0xF8u);
            psx_mod_write_byte(sp + 0x29u, 0x68u);
            psx_mod_write_byte(sp + 0x2Au, 0x08u);
        }
        return;
    }
    if (want_gaso) {
        /* Independent per-player background tint on CPU stack:
         * 0x80093480 lbu $a0, 0x28($sp) (R)
         * 0x80093484 lbu $a1, 0x29($sp) (G)
         * 0x8009348c lbu $a2, 0x2a($sp) (B)
         * Toxic green Gas-O: R=0x20, G=0xE0, B=0x30 */
        psx_mod_write_byte(sp + 0x28u, 0x20u);
        psx_mod_write_byte(sp + 0x29u, 0xE0u);
        psx_mod_write_byte(sp + 0x2Au, 0x30u);
    } else {
        /* Stock Bi-O blue/purple: R=0x40, G=0x48, B=0x90 */
        psx_mod_write_byte(sp + 0x28u, 0x40u);
        psx_mod_write_byte(sp + 0x29u, 0x48u);
        psx_mod_write_byte(sp + 0x2Au, 0x90u);
    }
}

/* VS / NOW LOADING names (FUN_800342dc, main exe): v0 = 0x8005147C[chr & 0x1F] was just loaded for
 * side 0 (chr byte 0x80089250, site 0x80034A50) or side 1 (0x80089251, site 0x80034AE0); both sites
 * are `li a3,0x44`. The name table is shared (Ghidra: its only readers are these two loads), so the
 * BAG1 names are swapped per side here (FRIDA VS COMET, GAS-O VS BI-O). */
#define CS_VS_NAME_W     0x24070044u
#define CS_VS_COMET_STR  0x80010368u
#define CS_VS_BIO_STR    0x80010330u
static void cs_vs_name_hook(struct CPUState* cpu, uint32_t address) {
    const int side = address == 0x80034AE0u;
    if (!s_enabled) return;
    const int alt = cpu->gpr[2] == CS_VS_COMET_STR ? 0 : cpu->gpr[2] == CS_VS_BIO_STR ? 1 : -1;
    if (alt < 0 || bag2jp_bag1_get_version(alt ? CS_CHR_GASO : CS_CHR_FRIDA, side) == 0) return;
    static uint32_t s_alt_str = 0; /* "FRIDA\0\0\0" then "GAS-O\0\0\0" */
    if (s_alt_str == 0) {
        s_alt_str = psx_mod_alloc_guest_memory(16u, 4u);
        if (s_alt_str == 0) return;
        psx_mod_write_word(s_alt_str, 0x44495246u);       /* "FRID" */
        psx_mod_write_word(s_alt_str + 4u, 0x00000041u);  /* "A\0\0\0" */
        psx_mod_write_word(s_alt_str + 8u, 0x2D534147u);  /* "GAS-" */
        psx_mod_write_word(s_alt_str + 12u, 0x0000004Fu); /* "O\0\0\0" */
    }
    cpu->gpr[2] = s_alt_str + (uint32_t)alt * 8u;
}

static void cs_vblank(void) {
    if (cs_screen_active() && !s_have_glyphs) cs_read_glyphs();
    cs_update_forced_portraits();
    cs_stage_vblank();
    cs_mirror_patch();
    /* Overlay reload restores stock CLUTs independently of our host cache. */
    if (!cs_screen_active()) s_cur_gaso[0] = s_cur_gaso[1] = -1;
    for (int i = 0; i < 2; ++i) if (s_pop[i].phase == P_OPEN && s_pop[i].open_t < 8) {
        ++s_pop[i].open_t; cs_publish();
    }
    /* close any popup left open when the screen goes away */
    if (!s_enabled || (s_pop[0].phase != P_OPEN && s_pop[1].phase != P_OPEN) || cs_screen_active()) return;
    for (int i = 0; i < 2; ++i) if (s_pop[i].phase == P_OPEN) s_pop[i].phase = P_SWALLOW;
    cs_publish();
}
static void cs_activate(void) {
    memset(s_pop, 0, sizeof s_pop);
    s_cur_gaso[0] = -1;
    s_cur_gaso[1] = -1;
    atomic_store(&s_pending_sfx, 0);
    if (psx_mod_current_resource_path("popup_assets", s_dir, sizeof s_dir) <= 0) s_dir[0] = 0;
    s_enabled = 1;
    cs_stage_activate();
    const int a = psx_mod_set_pad_transform(0, &s_tr0), b = psx_mod_set_pad_transform(1, &s_tr1);
    bag2jp_hud_add(cs_draw, NULL);
    cs_publish();
    cs_log("activate: assets '%s', pad transforms %d %d", s_dir, a, b);
}
static void cs_reset(void) {
    atomic_store(&s_pending_sfx, 0);
    s_enabled = 0;
    psx_mod_set_hd_texture_overrides(NULL, 0);
    s_cur_gaso[0] = -1;
    s_cur_gaso[1] = -1;
    atomic_store(&s_visible, 0);
    cs_stage_publish((CsStageView){0});
}

PSX_MOD_CONSTRUCTOR(bag2jp_register_charsel_popup) {
    (void)psx_mod_register_activation_plugin("bag2jp.charsel_popup", cs_activate);
    (void)psx_mod_register_session_reset_plugin("bag2jp.charsel_popup", cs_reset);
    (void)psx_mod_register_vblank_plugin("bag2jp.charsel_popup", cs_vblank);
    (void)psx_mod_register_function_entry_plugin("bag2jp.charsel_popup", 0x80090258u, cs_feedback_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", CS_MIRROR_SB, CS_MIRROR_W, cs_mirror_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", CS_NAME_DRAW_SITE, CS_NAME_DRAW_WORD, cs_char_name_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", 0x80034A50u, CS_VS_NAME_W, cs_vs_name_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", 0x80034AE0u, CS_VS_NAME_W, cs_vs_name_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", 0x800917A8u, 0x00531021u, cs_stage_random_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", 0x80093DB0u, 0x145E0002u, cs_stage_name_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.charsel_popup", 0x80093E38u, 0x0C007EFFu, cs_stage_heat_label_hook);
}
