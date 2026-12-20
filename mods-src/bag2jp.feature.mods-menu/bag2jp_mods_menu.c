/* In-game MODS menu (package bag2jp.feature.mods-menu).
 *
 * Adds a 4th entry "MODS" to the game's OPTION MODE menu (module system/002.dbi, base 0x8008F890,
 * FUN_80093388) and opens an HD, game-styled screen where every BAG2JP mod choice can be changed
 * with the pad. Choices are saved to mods/state.toml (psx_mod_feature_set_option / _enable +
 * psx_mod_save_selection, main = emulation thread); live-capable ones apply at once, the others on
 * the next start (marked '*'). The KEYBOARD row opens a second page that rebinds player 1's keyboard
 * keys (same keybinds.ini and rebind API as the launcher's Controls page).
 *
 * Game side (all guarded by the expected instruction words of module 002):
 *  - cursor limit of menu 0: byte 0x8009C794 2 -> 4; cursor position slots 3/4 of menu 0
 *    (0x8009C83C + i*8) -> (70,170) MODS and (70,199) SOUNDTRACKS below VIBRATION (70,141);
 *    slot 4 was (0,0), unused by the native menu (bag2jp_soundtracks.inc);
 *  - label: the VIBRATION text call `jal 0x8001FBFC` at 0x80093764 is redirected to a mod-defined
 *    guest function (0x0F000100) that draws VIBRATION and then "MODS" at y 172 (colour 6 when the
 *    cursor is on it, else 5), with the game's own text routine;
 *  - Circle on MODS: instruction hooks on the two `andi v0,v0,0x20` (Circle pressed, P1/P2) at
 *    0x8009355C / 0x80093570 clear the bit when the cursor is 3, so the game does not start its
 *    sub-menu transition, and open our screen instead;
 *  - while the screen is open (and until every button is released after closing) a pad transform
 *    gives the game a neutral pad and drives the screen.
 * Text uses the game's font 1 glyph table (pointer 0x8005E2B8[1]: +2 height, +4 3-byte u/v/width
 * records from ' ') over the HD font atlases of the texture pack (resource menu_assets). */
#include "mod_plugins.h"
#include "cpu_state.h"
#include "gpu_gl_renderer.h"
#include "bag2jp_hud.h"
#include "psx_keybinds.h"
#include "../psxrecomp/runtime/third_party/stb_image.h"
#include <SDL3/SDL.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <math.h>

/* ------------------------------------------------------------------ game addresses (JP) */
#define MM_FN_TEXT       0x8001FBFCu
#define MM_CALL_SITE     0x80093764u        /* jal 0x8001FBFC (VIBRATION) */
#define MM_CALL_WORD     0x0C007EFFu
#define MM_GUEST_FN      0x0F000100u
#define MM_CALL_PATCHED  (0x0C000000u | ((MM_GUEST_FN >> 2) & 0x03FFFFFFu))
#define MM_GUARD_ADDR    0x80093744u        /* addiu v0,v0,-0x6a8 ("VIBRATION") */
#define MM_GUARD_WORD    0x2442F958u
#define MM_CIRCLE_P1     0x8009355Cu
#define MM_CIRCLE_P2     0x80093570u
#define MM_ANDI_20       0x30420020u
#define MM_LIMIT         0x8009C794u
#define MM_CURSOR_POS3   (0x8009C83Cu + 3u * 8u)
#define MM_CURSOR_POS4   (0x8009C83Cu + 4u * 8u)
#define MM_CURSOR        0x80191EBDu
#define MM_FONT_TABLES   0x8005E2B8u
#define MM_VIB_Y         143
#define MM_MODS_Y        172

/* ------------------------------------------------------------------ menu model */
typedef struct {
    const char* label;
    const char* pkg; const char* feat; const char* opt;   /* opt NULL = feature switch */
    int nvals; const char* vals[5]; const char* names[5];
    int def; int live;
    int cur, boot;
    int kind;                                             /* 0 choice, 1 room code (text file), 2 keyboard page */
} MmItem;

#define REG "bag2jp.localization.regional", "regional"
#define JPI 2, {"japanese", "international"}, {"JAPANESE", "INTERNATIONAL"}
static MmItem s_items[] = {
    {"TITLE SCREEN",    REG, "title_screen",    JPI, 1, 0},
    {"BOOT LOGOS",      REG, "boot_logos",      JPI, 1, 0},
    {"HIRO ICON",       REG, "hiro_icon",       JPI, 1, 0},
    {"STAGE SIGNS",     REG, "stage_signs",     JPI, 1, 0},
    {"SONGS",           REG, "songs", 3, {"japanese", "international", "cd"}, {"JAPANESE", "ENGLISH", "CD QUALITY"}, 0, 0},
    {"ANNOUNCER",       REG, "announcer",       JPI, 0, 0},
    {"COMMAND BUTTONS", REG, "command_buttons", JPI, 1, 0},
    {"VS SCREEN",       REG, "vs_screen",       JPI, 1, 0},
    {"HD INTRO",        "bag2jp.enhancement.hd-intro", "hd-intro", NULL, 2, {"false", "true"}, {"OFF", "ON"}, 1, 0},
    {"HD FONT",         "psx.enhancement.hd-textures", "hd-textures", NULL, 2, {"false", "true"}, {"OFF", "ON"}, 0, 0},
    {"FRAME GEN",       "bag2jp.enhancement.frame-gen", "frame-gen", "multiplier", 3, {"off", "60", "120"}, {"OFF", "60 FPS", "120 FPS"}, 2, 1},
    {"AUTOPLAY",        "bag2jp.feature.autoplay", "autoplay", "active", 2, {"false", "true"}, {"OFF", "ON"}, 1, 1},
    {"VS CPU",          "bag2jp.feature.vs-cpu", "vs-cpu", "active", 2, {"false", "true"}, {"OFF", "ON"}, 1, 1},
    {"CPU LEVEL",       "bag2jp.feature.vs-cpu", "vs-cpu", "cpu_level", 4, {"easy", "normal", "hard", "very_hard"}, {"EASY", "NORMAL", "HARD", "VERY HARD"}, 1, 1},
    {"KEYBOARD",        "", "", NULL, 1, {""}, {""}, 0, 1, 0, 0, 2},
    {"SOUNDTRACKS",     "", "", NULL, 1, {""}, {""}, 0, 1, 0, 0, 3},
};
#define MM_N ((int)(sizeof s_items / sizeof s_items[0]))

static int s_enabled, s_have_assets;
static char s_dir[1024];
static int s_open, s_sel, s_swallow;       /* emulation thread */
static uint32_t s_prev_buttons = 0xFFFFu;
static atomic_int s_visible, s_dirty;

static FILE* s_logf;
static void mm_sfx(unsigned mask);
static void mm_log(const char* fmt, ...) {
    if (!s_logf) {
        const char* b = SDL_GetBasePath(); char p[1024];
        snprintf(p, sizeof p, "%sbag2jp_mods_menu.log", b ? b : "");
        s_logf = fopen(p, "w"); if (!s_logf) return;
    }
    va_list ap; va_start(ap, fmt); vfprintf(s_logf, fmt, ap); va_end(ap);
    fputc('\n', s_logf); fflush(s_logf);
}

/* ------------------------------------------------------------------ state.toml (current selection) */
static void mm_load_selection(void) {
    for (int i = 0; i < MM_N; ++i) s_items[i].cur = s_items[i].def;
    const char* b = SDL_GetBasePath(); char p[1200];
    snprintf(p, sizeof p, "%smods/state.toml", b ? b : "");
    FILE* f = fopen(p, "rb"); if (!f) return;
    char line[512], pkg[160] = "", feat[160] = "";
    int in_values = 0;
    while (fgets(line, sizeof line, f)) {
        char* s = line; while (*s == ' ' || *s == '\t') ++s;
        char* e = s + strlen(s); while (e > s && (e[-1] == '\n' || e[-1] == '\r' || e[-1] == ' ')) *--e = 0;
        if (!strcmp(s, "[[feature]]")) { pkg[0] = feat[0] = 0; in_values = 0; continue; }
        if (!strcmp(s, "[feature.values]")) { in_values = 1; continue; }
        if (s[0] == '[') { in_values = 0; pkg[0] = feat[0] = 0; continue; }
        char key[128], val[256];
        if (sscanf(s, "%127[^ =] = \"%255[^\"]\"", key, val) != 2 &&
            sscanf(s, "%127[^ =] = %255s", key, val) != 2) continue;
        if (!in_values && !strcmp(key, "package_id")) { snprintf(pkg, sizeof pkg, "%s", val); continue; }
        if (!in_values && !strcmp(key, "id")) { snprintf(feat, sizeof feat, "%s", val); continue; }
        for (int i = 0; i < MM_N; ++i) {
            MmItem* it = &s_items[i];
            if (it->kind || strcmp(it->pkg, pkg) || strcmp(it->feat, feat)) continue;
            const char* want = it->opt ? (in_values ? it->opt : NULL) : (!in_values ? "enabled" : NULL);
            if (!want || strcmp(key, want)) continue;
            for (int k = 0; k < it->nvals; ++k) if (!strcmp(val, it->vals[k])) it->cur = k;
        }
    }
    fclose(f);
}

/* ------------------------------------------------------------------ room code (bag2jp_online.txt) */
#define CODE_LEN 4
static char s_code[CODE_LEN + 1] = "BAG2";
static int s_edit, s_edit_pos;
static const char CODE_CHARS[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";

static void mm_code_path(char* p, size_t n) {
    const char* b = SDL_GetBasePath(); snprintf(p, n, "%sbag2jp_online.txt", b ? b : "");
}
static void mm_code_load(void) {
    char p[1100], line[64]; mm_code_path(p, sizeof p);
    strcpy(s_code, "BAG2");
    FILE* f = fopen(p, "r"); if (!f) return;
    if (fgets(line, sizeof line, f)) {
        int k = 0;
        for (char* c = line; *c && k < CODE_LEN; ++c) {
            const char u = (char)((*c >= 'a' && *c <= 'z') ? *c - 32 : *c);
            if (strchr(CODE_CHARS, u) && u) s_code[k++] = u;
        }
        for (; k < CODE_LEN; ++k) s_code[k] = 'A';
        s_code[CODE_LEN] = 0;
    }
    fclose(f);
}
/* Keeps every line after the first (direct IP settings). */
static void mm_code_save(void) {
    char p[1100], rest[2048] = ""; mm_code_path(p, sizeof p);
    FILE* f = fopen(p, "r");
    if (f) { char line[512]; int first = 1;
             while (fgets(line, sizeof line, f)) { if (first) { first = 0; continue; }
                                                   strncat(rest, line, sizeof rest - strlen(rest) - 1); }
             fclose(f); }
    f = fopen(p, "w"); if (!f) return;
    fprintf(f, "%s\n%s", s_code, rest); fclose(f);
    mm_log("room code %s saved", s_code);
}

/* ------------------------------------------------------------------ keyboard page (keybinds.ini, player 1)
 * Same bindings as the launcher's Controls page (psx_keybinds rebind API): a change applies at once
 * and is saved to keybinds.ini. Two columns; the last row restores the default keys. */
typedef struct { int button; const char* label; } KbRow;
static const KbRow s_kb_rows[] = {
    {PSX_KB_UP, "UP"}, {PSX_KB_DOWN, "DOWN"}, {PSX_KB_LEFT, "LEFT"}, {PSX_KB_RIGHT, "RIGHT"},
    {PSX_KB_CROSS, "CROSS"}, {PSX_KB_CIRCLE, "CIRCLE"}, {PSX_KB_SQUARE, "SQUARE"}, {PSX_KB_TRIANGLE, "TRIANGLE"},
    {PSX_KB_L1, "L1"}, {PSX_KB_R1, "R1"}, {PSX_KB_L2, "L2"}, {PSX_KB_R2, "R2"},
    {PSX_KB_START, "START"}, {PSX_KB_SELECT, "SELECT"}, {-1, "DEFAULT KEYS"},
};
#define KB_N ((int)(sizeof s_kb_rows / sizeof s_kb_rows[0]))
#define KB_LEFT 8                                   /* rows 0..7 left column, 8.. right column */
static int s_page, s_kb_sel, s_kb_wait, s_kb_hold;
static uint64_t s_kb_wait_t;
static uint8_t s_kb_prev[SDL_SCANCODE_COUNT];
static char s_kb_note[40];                           /* short message in the footer */

/* The left stick follows the d-pad keys, as in the default map. */
static int kb_stick_of(int b) {
    return b == PSX_KB_UP ? PSX_KB_LS_UP : b == PSX_KB_DOWN ? PSX_KB_LS_DOWN :
           b == PSX_KB_LEFT ? PSX_KB_LS_LEFT : b == PSX_KB_RIGHT ? PSX_KB_LS_RIGHT : -1;
}
static void kb_key_name(SDL_Scancode sc, char* out, size_t n) {
    if (sc == SDL_SCANCODE_UNKNOWN) { snprintf(out, n, "NONE"); return; }
    if (sc == SDL_SCANCODE_RETURN) { snprintf(out, n, "ENTER"); return; }
    const char* nm = PSXKB_IS_MOUSE_SC(sc) ? "MOUSE" : SDL_GetScancodeName(sc);
    size_t k = 0;
    for (; nm && *nm && k + 1 < n; ++nm) out[k++] = (char)((*nm >= 'a' && *nm <= 'z') ? *nm - 32 : *nm);
    out[k] = 0;
    if (!k) snprintf(out, n, "KEY %d", (int)sc);
}
static int kb_reserved(SDL_Scancode sc) {          /* host hotkeys and the cancel key */
    return sc == SDL_SCANCODE_ESCAPE || sc == SDL_SCANCODE_TAB || (sc >= SDL_SCANCODE_F1 && sc <= SDL_SCANCODE_F12);
}
static void kb_set(int button, SDL_Scancode sc) {
    const SDL_Scancode old = psx_keybinds_get_button(1, button);
    for (int r = 0; r < KB_N; ++r) {                 /* key already used: the two buttons swap keys */
        const int b = s_kb_rows[r].button;
        if (b < 0 || b == button || psx_keybinds_get_button(1, b) != sc) continue;
        psx_keybinds_set_button(1, b, old);
        if (kb_stick_of(b) >= 0) psx_keybinds_set_button(1, kb_stick_of(b), old);
        mm_log("keyboard: %s now %d (swapped)", psx_keybinds_button_name(b), (int)old);
    }
    psx_keybinds_set_button(1, button, sc);
    if (kb_stick_of(button) >= 0) psx_keybinds_set_button(1, kb_stick_of(button), sc);
    psx_keybinds_save();
    mm_log("keyboard: %s = %s (was %d)", psx_keybinds_button_name(button), SDL_GetScancodeName(sc), (int)old);
}
static void kb_start_wait(void) {
    const uint8_t* ks = (const uint8_t*)SDL_GetKeyboardState(NULL);
    for (int i = 0; i < SDL_SCANCODE_COUNT; ++i) s_kb_prev[i] = ks && ks[i];
    s_kb_wait = 1; s_kb_wait_t = SDL_GetTicks(); s_kb_note[0] = 0;
}
/* While waiting: the first key that goes down binds; Esc or 10 s cancel. Called every pad frame. */
static void kb_poll_wait(void) {
    const uint8_t* ks = (const uint8_t*)SDL_GetKeyboardState(NULL);
    if (!ks) return;
    for (int i = 1; i < SDL_SCANCODE_COUNT; ++i) {
        const int now = ks[i] ? 1 : 0, was = s_kb_prev[i]; s_kb_prev[i] = (uint8_t)now;
        if (!now || was) continue;
        const SDL_Scancode sc = (SDL_Scancode)i;
        s_kb_wait = 0; s_kb_hold = 1;
        if (sc == SDL_SCANCODE_ESCAPE) { snprintf(s_kb_note, sizeof s_kb_note, "CANCELLED"); return; }
        if (kb_reserved(sc)) { snprintf(s_kb_note, sizeof s_kb_note, "THAT KEY IS RESERVED"); return; }
        kb_set(s_kb_rows[s_kb_sel].button, sc);
        mm_sfx(2u);
        return;
    }
    if (SDL_GetTicks() - s_kb_wait_t > 10000) { s_kb_wait = 0; snprintf(s_kb_note, sizeof s_kb_note, "CANCELLED"); }
}

static void mm_apply(MmItem* it) {
    if (it->kind) return;
    const char* v = it->vals[it->cur];
    int ok, live = 0;
    if (it->opt) {
        ok = psx_mod_feature_set_option(it->pkg, it->feat, it->opt, v);
        if (it->live) live = psx_mod_set_option_live(it->pkg, it->feat, it->opt, v) == 1;
    } else {
        ok = psx_mod_feature_enable(it->pkg, it->feat, it->cur != 0);
    }
    const int saved = psx_mod_save_selection();
    mm_log("set %s/%s/%s = %s (selection %d, saved %d, live %d)", it->pkg, it->feat,
           it->opt ? it->opt : "<enabled>", v, ok, saved, live);
}

/* ------------------------------------------------------------------ HD text rendering (render thread) */
#define CV_W 1280
#define CV_H 960
#define CV_SX (CV_W / 512.0)
#define CV_SY (CV_H / 240.0)
typedef struct { int w, h; unsigned char* px; } MmImg;
static MmImg s_font[2][16];                 /* [a=000.tim, b=001.tim][row] HD atlases (x6) */
static uint8_t s_glyph[96][3], s_glyph_h;   /* font 1, copied from guest RAM when opening */
static int s_have_glyphs;
static uint32_t* s_canvas;
static int st_open_flag;                    /* SOUNDTRACKS screen (bag2jp_soundtracks.inc) */
static atomic_int st_blackout;              /* black curtain during TEST PLAY transitions */
static atomic_int st_fade;                  /* 0 = clear, 1..15 = fade to black */
static atomic_uint st_pending_sfx;          /* bit 0: 0x200 move, bit 1: 0x201 confirm/change, bit 2: 0x202 cancel */
static void mm_sfx(unsigned mask) { atomic_fetch_or(&st_pending_sfx, mask); }
static void st_compose(void);

static int mm_load_png(const char* name, MmImg* im) {
    char p[1200]; snprintf(p, sizeof p, "%s/%s", s_dir, name);
    im->px = NULL;
    FILE* f = fopen(p, "rb"); if (!f) return 0;
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char* buf = (unsigned char*)malloc((size_t)n);
    if (!buf || fread(buf, 1, (size_t)n, f) != (size_t)n) { fclose(f); free(buf); return 0; }
    fclose(f);
    int c; im->px = stbi_load_from_memory(buf, (int)n, &im->w, &im->h, &c, 4); free(buf);
    return im->px != NULL;
}
static MmImg* mm_font(int set, int row) {
    MmImg* im = &s_font[set][row & 15];
    if (!im->px) { char n[32]; snprintf(n, sizeof n, "font_%c%02d.png", set ? 'b' : 'a', row & 15); mm_load_png(n, im); }
    return im->px ? im : NULL;
}

static void cv_fill(int x0, int y0, int x1, int y1, uint32_t c) {
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > CV_W) x1 = CV_W; if (y1 > CV_H) y1 = CV_H;
    for (int y = y0; y < y1; ++y) for (int x = x0; x < x1; ++x) s_canvas[y * CV_W + x] = c;
}
static void cv_round_rect(double px0, double py0, double px1, double py1, double r, uint32_t c) {
    const int x0 = (int)(px0 * CV_SX), y0 = (int)(py0 * CV_SY), x1 = (int)(px1 * CV_SX), y1 = (int)(py1 * CV_SY);
    const double R = r * CV_SX;
    for (int y = y0; y < y1; ++y) for (int x = x0; x < x1; ++x) {
        double dx = 0, dy = 0;
        if (x < x0 + R) dx = x0 + R - x; else if (x > x1 - R) dx = x - (x1 - R);
        if (y < y0 + R) dy = y0 + R - y; else if (y > y1 - R) dy = y - (y1 - R);
        if (dx * dx + dy * dy <= R * R && x >= 0 && y >= 0 && x < CV_W && y < CV_H) s_canvas[y * CV_W + x] = c;
    }
}

static void cv_dot(double px, double py, double r_canvas, uint32_t c) {
    const double cx = px * CV_SX, cy = py * CV_SY;
    for (int y = (int)(cy - r_canvas - 1); y <= (int)(cy + r_canvas + 1); ++y)
        for (int x = (int)(cx - r_canvas - 1); x <= (int)(cx + r_canvas + 1); ++x) {
            if (x < 0 || y < 0 || x >= CV_W || y >= CV_H) continue;
            const double d = sqrt((x + 0.5 - cx) * (x + 0.5 - cx) + (y + 0.5 - cy) * (y + 0.5 - cy));
            double a = r_canvas + 0.5 - d; if (a <= 0) continue; if (a > 1) a = 1;
            uint32_t* o = &s_canvas[y * CV_W + x];
            const unsigned r = (unsigned)(((c >> 16) & 255) * a + ((*o >> 16) & 255) * (1 - a));
            const unsigned g = (unsigned)(((c >> 8) & 255) * a + ((*o >> 8) & 255) * (1 - a));
            const unsigned b = (unsigned)((c & 255) * a + (*o & 255) * (1 - a));
            *o = 0xFF000000u | (r << 16) | (g << 8) | b;
        }
}

/* draw one glyph region (atlas texels u,v,w,h at 1x) at psx position, scale k (1 = native size) */
static void cv_glyph(const MmImg* at, int u, int v, int w, int h, double px, double py, double k) {
    const double S = at->w / 256.0;               /* HD atlas scale */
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
            uint32_t* o = &s_canvas[(Y + j) * CV_W + X + i];
            const unsigned ob = *o & 255, og = (*o >> 8) & 255, orr = (*o >> 16) & 255;
            const unsigned r = (unsigned)(col[0] * al + orr * (1 - al)), g = (unsigned)(col[1] * al + og * (1 - al)),
                           bb = (unsigned)(col[2] * al + ob * (1 - al));
            *o = 0xFF000000u | (r << 16) | (g << 8) | bb;
        }
    }
}
static double cv_text_w(const char* s, double k) {
    double w = 0;
    for (; *s; ++s) {
        const int c = (unsigned char)*s - 0x20;
        if (c <= 0 || c >= 96 || s_glyph[c][0] == 0xFF) { w += 9 * k; continue; }
        w += s_glyph[c][2] * k;
    }
    return w;
}
static void cv_text(const char* s, double x, double y, int set, int row, double k) {
    const MmImg* at = mm_font(set, row); if (!at || !s_have_glyphs) return;
    for (; *s; ++s) {
        const int c = (unsigned char)*s - 0x20;
        if (c <= 0 || c >= 96 || s_glyph[c][0] == 0xFF) { x += 9 * k; continue; }
        cv_glyph(at, s_glyph[c][0], s_glyph[c][1], s_glyph[c][2], s_glyph_h, x, y, k);
        x += s_glyph[c][2] * k;
    }
}

static void cv_line(int x0, int y0, int x1, int y1, int thick, uint32_t c) {
    const int dx = abs(x1 - x0), dy = abs(y1 - y0), n = dx > dy ? dx : dy;
    if (n <= 0) return;
    for (int i = 0; i <= n; ++i) {
        const int x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n;
        cv_fill(x - thick, y - thick, x + thick + 1, y + thick + 1, c);
    }
}
static void cv_btn_icon(char code, double cx, double cy, double r) {
    const int X = (int)(cx * CV_SX), Y = (int)(cy * CV_SY);
    const int R = (int)(r * CV_SY);
    if (R < 4) return;
    /* Compact PlayStation button badge matching the native OPTION MODE icons */
    cv_dot(cx, cy, (double)R + 1.5, 0xFF586070u);
    cv_dot(cx, cy, (double)R, 0xFF2E3036u);
    const int t = R >= 10 ? 2 : 1;
    const int ir = R * 72 / 100;
    if (code == 'O') {
        const int r2o = ir * ir, r2i = (ir - (t + 2)) * (ir - (t + 2));
        for (int dy = -ir; dy <= ir; ++dy)
            for (int dx = -ir; dx <= ir; ++dx) {
                const int d2 = dx * dx + dy * dy;
                if (d2 <= r2o && d2 >= r2i && Y + dy >= 0 && Y + dy < CV_H && X + dx >= 0 && X + dx < CV_W)
                    s_canvas[(Y + dy) * CV_W + X + dx] = 0xFFE84860u;
            }
    } else if (code == 'X') {
        const int d = ir * 72 / 100;
        cv_line(X - d, Y - d, X + d, Y + d, t, 0xFF8898F8u);
        cv_line(X + d, Y - d, X - d, Y + d, t, 0xFF8898F8u);
    } else if (code == 'T') {
        const int ax = X, ay = Y - ir, bx = X - ir * 88 / 100, by = Y + ir * 65 / 100, cx2 = X + ir * 88 / 100, cy2 = by;
        cv_line(ax, ay, bx, by, t, 0xFF30D898u);
        cv_line(bx, by, cx2, cy2, t, 0xFF30D898u);
        cv_line(cx2, cy2, ax, ay, t, 0xFF30D898u);
    } else if (code == 'S') {
        const int d = ir * 72 / 100;
        cv_line(X - d, Y - d, X + d, Y - d, t, 0xFFE878C0u);
        cv_line(X + d, Y - d, X + d, Y + d, t, 0xFFE878C0u);
        cv_line(X + d, Y + d, X - d, Y + d, t, 0xFFE878C0u);
        cv_line(X - d, Y + d, X - d, Y - d, t, 0xFFE878C0u);
    } else if (code == 'U' || code == 'D' || code == 'L' || code == 'R') {
        const uint32_t col = 0xFFF0E060u;
        const int d = ir * 85 / 100;
        for (int j = -d; j <= d; ++j) {
            const int py = Y + j; if (py < 0 || py >= CV_H) continue;
            for (int i = -d; i <= d; ++i) {
                const int px = X + i; if (px < 0 || px >= CV_W) continue;
                int ok = 0;
                if (code == 'U') ok = abs(i) * 2 * d <= (j + d) * d;
                else if (code == 'D') ok = abs(i) * 2 * d <= (d - j) * d;
                else if (code == 'L') ok = abs(j) * 2 * d <= (i + d) * d;
                else if (code == 'R') ok = abs(j) * 2 * d <= (d - i) * d;
                if (ok) s_canvas[py * CV_W + px] = col;
            }
        }
    }
}
static double cv_hint_w(const char* s, double k) {
    double w = 0; const double iw = s_glyph_h * k * 1.45;
    for (const char* p = s; *p; ) {
        if (p[0] == '{' && p[1] && p[2] == '}') { w += iw + 2.0; p += 3; }
        else { char b[2] = { *p++, 0 }; w += cv_text_w(b, k); }
    }
    return w;
}
static void cv_hint(const char* s, double x, double y, int row, double k) {
    const double r = s_glyph_h * k * 0.68, cy = y + s_glyph_h * k * 0.5, iw = s_glyph_h * k * 1.45;
    double cx = x;
    for (const char* p = s; *p; ) {
        if (p[0] == '{' && p[1] && p[2] == '}') {
            cv_btn_icon(p[1], cx + iw * 0.5, cy, r);
            cx += iw + 2.0; p += 3;
        } else {
            char b[64]; int n = 0;
            while (*p && !(p[0] == '{' && p[1] && p[2] == '}') && n < 63) b[n++] = *p++;
            b[n] = 0;
            cv_text(b, cx, y, 0, row, k);
            cx += cv_text_w(b, k);
        }
    }
}

static void mm_compose_keyboard(void) {
    cv_text("KEYBOARD", 28, 8, 0, 6, 1.6);
    const double k = 0.72, row_h = (200.0 - 50) / KB_LEFT;
    for (int r = 0; r < KB_N; ++r) {
        const int col = r >= KB_LEFT, i = col ? r - KB_LEFT : r;
        const double x0 = col ? 262 : 34, x1 = col ? 476 : 242, y = 50 + i * row_h;
        const int sel = r == s_kb_sel, row = sel ? 6 : 5;
        if (sel) cv_dot(x0 - 4, y + s_glyph_h * k * 0.5, 8.5, 0xFFD85840u);
        cv_text(s_kb_rows[r].label, x0 + 6, y, 0, row, k);
        if (s_kb_rows[r].button < 0) continue;
        char v[40];
        if (sel && s_kb_wait) snprintf(v, sizeof v, "PRESS A KEY");
        else kb_key_name(psx_keybinds_get_button(1, s_kb_rows[r].button), v, sizeof v);
        cv_text(v, x1 - cv_text_w(v, k), y, 0, row, k);
    }
    const char* foot = s_kb_wait ? "PRESS THE NEW KEY   ESC CANCEL"
                     : s_kb_note[0] ? s_kb_note : "{U}{D}{L}{R} MOVE   {O} CHANGE   {X} BACK";
    cv_hint(foot, 24, 218, 5, 0.66);
}

static void mm_compose(void) {
    if (!s_canvas) s_canvas = (uint32_t*)malloc((size_t)CV_W * CV_H * 4);
    if (!s_canvas) return;
    if (atomic_load(&st_blackout)) { cv_fill(0, 0, CV_W, CV_H, 0xFF000000u); return; }
    /* background like OPTION MODE: light blue, white rounded panel */
    for (int y = 0; y < CV_H; ++y) {
        const unsigned t = (unsigned)(y * 40 / CV_H);
        cv_fill(0, y, CV_W, y + 1, 0xFF000000u | ((110 - t) << 16) | ((185 - t) << 8) | (225 - t / 2));
    }
    cv_round_rect(26, 44, 494, 212, 8, 0xFF9AA4B4u);     /* shadow */
    cv_round_rect(20, 38, 488, 206, 8, 0xFFF0F0F0u);
    if (st_open_flag) {
        st_compose();
        const int f = atomic_load(&st_fade);
        if (f > 0) {
            const unsigned keep = f >= 15 ? 0u : (unsigned)(15 - f);
            for (int i = 0; i < CV_W * CV_H; ++i) {
                const uint32_t c = s_canvas[i];
                const unsigned r = (((c >> 16) & 0xFFu) * keep) / 15u;
                const unsigned g = (((c >> 8) & 0xFFu) * keep) / 15u;
                const unsigned b = ((c & 0xFFu) * keep) / 15u;
                s_canvas[i] = 0xFF000000u | (r << 16) | (g << 8) | b;
            }
        }
        return;
    }
    if (s_page == 1) { mm_compose_keyboard(); return; }
    cv_text("MODS", 28, 8, 0, 6, 1.6);
    /* rows fill the panel: the natural size (0.72) when they fit, smaller otherwise */
    const double top = 45, avail = 200 - top;
    double k = 0.72, row_h = s_glyph_h * k + 2.4;
    if (row_h * MM_N > avail) { row_h = avail / MM_N; k = (row_h - 1.6) / s_glyph_h; }
    for (int i = 0; i < MM_N; ++i) {
        const MmItem* it = &s_items[i];
        const int sel = i == s_sel, row = sel ? 6 : 5;
        const double y = top + i * row_h;
        const double cy = y + s_glyph_h * k * 0.5;
        if (sel) cv_dot(33, cy, 8.5, 0xFFD85840u);           /* the game's cursor dot */
        cv_text(it->label, 42, y, 0, row, k);
        const char* v = it->kind == 1 ? s_code : it->kind == 2 ? "CHANGE KEYS" : it->kind == 3 ? "SYNC & TEST" : it->names[it->cur];
        const double vw = cv_text_w(v, k);
        cv_text(v, 470 - vw, y, 0, row, k);
        if (it->kind == 1 && s_edit && sel) {                     /* underline the letter being changed */
            char pre[CODE_LEN + 1]; memcpy(pre, s_code, (size_t)s_edit_pos); pre[s_edit_pos] = 0;
            char one[2] = { s_code[s_edit_pos], 0 };
            const double x0 = 470 - vw + cv_text_w(pre, k), w = cv_text_w(one, k);
            const double uy = y + s_glyph_h * k + 0.4;
            cv_fill((int)(x0 * CV_SX), (int)(uy * CV_SY), (int)((x0 + w) * CV_SX), (int)((uy + 0.8) * CV_SY), 0xFFD85840u);
        }
        if (!it->live && it->cur != it->boot) cv_dot(478, cy, 6.5, 0xFFE8A030u);   /* pending: next start */
    }
    cv_hint(s_edit ? "{U}{D} LETTER   {L}{R} MOVE   {O} OK"
                   : (s_items[s_sel].kind == 1 ? "{O} EDIT   {X} EXIT" : (s_items[s_sel].kind == 2 || s_items[s_sel].kind == 3) ? "{O} OPEN   {X} EXIT"
                                                                                      : "{L}{R} CHANGE   {X} EXIT"), 24, 218, 5, 0.66);
    if (!s_edit) {
        const double nw = cv_text_w("APPLIES ON NEXT START", 0.66);
        cv_dot(488 - nw - 8, 218 + s_glyph_h * 0.33, 6.5, 0xFFE8A030u);
        cv_text("APPLIES ON NEXT START", 488 - nw, 218, 0, 5, 0.66);
    }
}

static void mm_draw(int width, int height, void* ctx) {
    (void)ctx;
    if (!atomic_load(&s_visible)) return;
    const int upload = atomic_exchange(&s_dirty, 0);
    if (upload) mm_compose();
    if (s_canvas) gl_renderer_draw_host_movie(s_canvas, CV_W, CV_H, upload, width, height);
}

/* ------------------------------------------------------------------ emulation thread */
static void mm_read_glyphs(void) {
    const uint32_t t = psx_mod_read_word(MM_FONT_TABLES + 4u);
    if ((t & 0xFF000000u) != 0x80000000u) { s_have_glyphs = 0; return; }
    s_glyph_h = psx_mod_read_byte(t + 2u);
    for (int c = 0; c < 96; ++c)
        for (int k = 0; k < 3; ++k) s_glyph[c][k] = psx_mod_read_byte(t + 4u + (uint32_t)c * 3u + (uint32_t)k);
    s_have_glyphs = s_glyph_h > 0 && s_glyph_h < 40;
    mm_log("font 1 table %08X height %u ('A' u%u v%u w%u)", t, s_glyph_h, s_glyph['A' - 32][0],
           s_glyph['A' - 32][1], s_glyph['A' - 32][2]);
}

static void mm_open(void) {
    static int boot_known;
    if (s_open) return;
    mm_load_selection();
    if (!boot_known) { for (int i = 0; i < MM_N; ++i) s_items[i].boot = s_items[i].cur; boot_known = 1; }
    mm_read_glyphs();
    mm_code_load(); s_edit = 0; s_page = 0; s_kb_wait = 0;
    s_open = 1; s_sel = 0; s_swallow = 1;
    atomic_store(&s_dirty, 1); atomic_store(&s_visible, 1);
    mm_log("open");
}
static void mm_close(void) {
    s_open = 0; atomic_store(&s_visible, 0);
    mm_log("close");
}

#include "bag2jp_soundtracks.inc"

/* pad transform: active-low buttons, SIO order (bit 4 Up, 5 Right, 6 Down, 7 Left, 13 Circle, 14 Cross) */
static int mm_pad(const PSXModPadFrame* in, PSXModPadOutput* out) {
    const uint32_t inject = atomic_load(&st_inject);
    if (inject) {                               /* TEST PLAY return: native button presses */
        out->buttons = (uint16_t)(~inject & 0xFFFFu);
        out->type = PSX_MOD_PAD_DIGITAL;
        out->lx = out->ly = out->rx = out->ry = 0x80;
        return 1;
    }
    if (!s_open && !st_open_flag && !s_swallow) { s_prev_buttons = in->buttons; return 0; }
    const uint32_t down = ~in->buttons & 0xFFFFu, prev = ~s_prev_buttons & 0xFFFFu;
    uint32_t press = down & ~prev;
    s_prev_buttons = in->buttons;
    if (st_open_flag) { st_pad(press, down); press = 0; }
    if (s_open && s_page == 1) {
        if (s_kb_wait) { kb_poll_wait(); press = 0; atomic_store(&s_dirty, 1); }
        if (s_kb_hold) { press = 0; if (!down) s_kb_hold = 0; }    /* the bound key is still held */
        if (press) {
            const int col = s_kb_sel >= KB_LEFT, i = col ? s_kb_sel - KB_LEFT : s_kb_sel;
            const int n = col ? KB_N - KB_LEFT : KB_LEFT;
            s_kb_note[0] = 0;
            if (press & 0x0010u) { s_kb_sel = (col ? KB_LEFT : 0) + (i + n - 1) % n; mm_sfx(1u); }
            else if (press & 0x0040u) { s_kb_sel = (col ? KB_LEFT : 0) + (i + 1) % n; mm_sfx(1u); }
            else if (press & (0x0020u | 0x0080u)) {
                const int on = col ? KB_LEFT : KB_N - KB_LEFT, ni = i < on ? i : on - 1;
                s_kb_sel = col ? ni : KB_LEFT + ni;
                mm_sfx(1u);
            } else if (press & 0x2000u) {
                mm_sfx(2u);
                if (s_kb_rows[s_kb_sel].button >= 0) kb_start_wait();
                else { psx_keybinds_reset_player(1); psx_keybinds_save(); s_kb_hold = 1;
                       snprintf(s_kb_note, sizeof s_kb_note, "DEFAULT KEYS RESTORED"); mm_log("keyboard: defaults"); }
            } else if (press & 0x4000u) { s_page = 0; mm_sfx(2u); }
            atomic_store(&s_dirty, 1);
        }
        press = 0;
    }
    if (s_open && press && s_edit) {
        const int n = (int)sizeof CODE_CHARS - 1;
        int ci = (int)(strchr(CODE_CHARS, s_code[s_edit_pos]) - CODE_CHARS);
        if (press & 0x0010u) { s_code[s_edit_pos] = CODE_CHARS[(ci + 1) % n]; mm_sfx(1u); }
        else if (press & 0x0040u) { s_code[s_edit_pos] = CODE_CHARS[(ci + n - 1) % n]; mm_sfx(1u); }
        else if (press & 0x0020u) { s_edit_pos = (s_edit_pos + 1) % CODE_LEN; mm_sfx(1u); }
        else if (press & 0x0080u) { s_edit_pos = (s_edit_pos + CODE_LEN - 1) % CODE_LEN; mm_sfx(1u); }
        else if (press & (0x2000u | 0x4000u)) { s_edit = 0; mm_code_save(); mm_sfx(2u); }
        atomic_store(&s_dirty, 1);
    } else if (s_open && press) {
        MmItem* it = &s_items[s_sel];
        if (it->kind == 1 && (press & 0x2000u)) { s_edit = 1; s_edit_pos = 0; mm_sfx(2u); }
        else if (it->kind == 2 && (press & 0x2000u)) { s_page = 1; s_kb_sel = 0; s_kb_wait = s_kb_hold = 0; s_kb_note[0] = 0; mm_sfx(2u); }
        else if (it->kind == 3 && (press & 0x2000u)) { mm_sfx(2u); st_open(); }
        else if (it->kind && (press & (0x0020u | 0x0080u))) { /* text item: no left/right */ }
        else if (press & 0x0010u) { s_sel = (s_sel + MM_N - 1) % MM_N; mm_sfx(1u); }
        else if (press & 0x0040u) { s_sel = (s_sel + 1) % MM_N; mm_sfx(1u); }
        else if (press & (0x0020u | 0x0080u | 0x2000u)) {
            const int step = (press & 0x0080u) ? it->nvals - 1 : 1;
            it->cur = (it->cur + step) % it->nvals;
            mm_apply(it);
            mm_sfx(2u);
        } else if (press & 0x4000u) { mm_sfx(2u); mm_close(); }
        atomic_store(&s_dirty, 1);
    }
    if (!s_open && !st_open_flag && !down) s_swallow = 0;   /* released after closing: hand the pad back */
    out->buttons = 0xFFFFu;                 /* neutral pad for the game */
    out->type = PSX_MOD_PAD_DIGITAL;
    out->lx = out->ly = out->rx = out->ry = 0x80;
    return 1;
}

static void mm_circle_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!s_enabled) return;
    const uint8_t cur = psx_mod_read_byte(MM_CURSOR);
    if (cur == 3) {
        if (cpu->gpr[2] & 0x20u) { mm_sfx(2u); mm_open(); }
        cpu->gpr[2] &= ~0x20u;                  /* the game must not start its sub-menu transition */
    }
}

/* One extra OPTION MODE label with the game's text routine (same arguments as the VIBRATION
 * call): y at sp+0x10, colour at sp+0x14 (6 under the cursor, else 5), string at sp+0x20. The
 * string lives for the call in unused stack below the callee; stack words are restored. */
static uint32_t mm_text_label(struct CPUState* cpu, uint32_t ra, uint32_t sp, const uint32_t* a,
                              const uint32_t* text, int words, uint32_t y, int cursor) {
    const uint32_t a0 = a[0], a1 = a[1], a2 = a[2], a3 = a[3];
    const uint32_t str = (sp - 0x400u) & ~3u;
    uint32_t keep[4], save[5];
    for (int i = 0; i < words; ++i) { keep[i] = psx_mod_read_word(str + 4u * (uint32_t)i); psx_mod_write_word(str + 4u * (uint32_t)i, text[i]); }
    for (int i = 0; i < 5; ++i) save[i] = psx_mod_read_word(sp + 0x10u + 4u * (uint32_t)i);
    psx_mod_write_word(sp + 0x10u, y);
    psx_mod_write_word(sp + 0x14u, psx_mod_read_byte(MM_CURSOR) == cursor ? 6u : 5u);
    psx_mod_write_word(sp + 0x20u, str);
    const uint32_t v = psx_mod_call_guest(cpu, MM_FN_TEXT, ra, a0, a1, a2, a3);
    for (int i = 0; i < 5; ++i) psx_mod_write_word(sp + 0x10u + 4u * (uint32_t)i, save[i]);
    for (int i = 0; i < words; ++i) psx_mod_write_word(str + 4u * (uint32_t)i, keep[i]);
    return v;
}

/* jal target replacing the VIBRATION text call: draw it, then "MODS" and "SOUNDTRACKS" below */
static void mm_text_fn(struct CPUState* cpu, uint32_t address) {
    (void)address;
    const uint32_t ra = cpu->gpr[31], sp = cpu->gpr[29];
    const uint32_t a0 = cpu->gpr[4], a1 = cpu->gpr[5], a2 = cpu->gpr[6], a3 = cpu->gpr[7];
    const uint32_t v0 = psx_mod_call_guest(cpu, MM_FN_TEXT, ra, a0, a1, a2, a3);
    static int logged;
    if (logged < 3) {
        logged++;
        mm_log("text fn: ra %08X sp %08X a3 %u y %u col %u str %08X -> v0 %u", ra, sp, a3,
               psx_mod_read_word(sp + 0x10u), psx_mod_read_word(sp + 0x14u), psx_mod_read_word(sp + 0x20u), v0);
    }
    if (s_enabled) {
        static const uint32_t mods[] = {0x53444F4Du, 0};                            /* "MODS" */
        const uint32_t args[4] = {a0, a1, a2, a3};
        const uint32_t v1 = mm_text_label(cpu, ra, sp, args, mods, 2, MM_MODS_Y, 3);
        if (logged < 4) { logged++; mm_log("MODS call -> %u", v1); }
        st_guest(cpu, ra);
    }
    cpu->gpr[2] = v0;
}

static void mm_vblank(void) {
    if (!s_enabled) return;
    song_sync_tick(song_sync_now_ms());
    st_vblank(psx_mod_read_word(0x8005D3D4u));
    if (psx_mod_read_word(MM_GUARD_ADDR) != MM_GUARD_WORD) {
        if (s_open && !atomic_load(&st_blackout)) mm_close();
        if (st_open_flag) {                     /* module 002 gone: no guest context to stop music */
            st_open_flag = 0;
            if (!atomic_load(&st_blackout)) atomic_store(&s_visible, 0);
            bag2jp_bag1_music_preview(-1);
            st_menu_restart(1);
            mm_log("soundtracks: option module unloaded, closed");
        }
        return;
    }
    const uint32_t call = psx_mod_read_word(MM_CALL_SITE);
    if (call == MM_CALL_WORD) {
        psx_mod_write_code_word(MM_CALL_SITE, MM_CALL_PATCHED);
        psx_mod_write_byte(MM_LIMIT, 3);
        psx_mod_write_half(MM_CURSOR_POS3, 70);
        psx_mod_write_half(MM_CURSOR_POS3 + 4u, MM_MODS_Y - 2);
        mm_log("option menu patched");
    } else if (call == MM_CALL_PATCHED &&
               (psx_mod_read_byte(MM_LIMIT) != 3 ||
                psx_mod_read_half(MM_CURSOR_POS3) != 70 ||
                psx_mod_read_half(MM_CURSOR_POS3 + 4u) != (uint16_t)(MM_MODS_Y - 2))) {
        psx_mod_write_byte(MM_LIMIT, 3);
        psx_mod_write_half(MM_CURSOR_POS3, 70);
        psx_mod_write_half(MM_CURSOR_POS3 + 4u, MM_MODS_Y - 2);
        mm_log("option menu limit/pos3 repaired");
    }
}

/* Online play (bag2jp_netsync.c) owns port 1's transform while two PCs are linked; it runs this
 * menu first and puts the menu's transform back when the link ends. */
int bag2jp_mods_menu_pad_filter(const PSXModPadFrame* in, PSXModPadOutput* out) {
    return s_enabled ? mm_pad(in, out) : 0;
}
/* Port 1's transform also runs the character-select popup (bag2jp_charsel_popup.c), whichever of
 * the two plugins installed its transform last. */
int bag2jp_charsel_pad_filter(const PSXModPadFrame* in, PSXModPadOutput* out);
static int mm_transform(const PSXModPadFrame* in, PSXModPadOutput* out) {
    if (mm_pad(in, out)) return 1;
    return bag2jp_charsel_pad_filter(in, out);
}
void bag2jp_mods_menu_reattach(void) {
    static const PSXModPadTransform tr = { sizeof(PSXModPadTransform), PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DIGITAL) |
                                           PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DUALSHOCK), PSX_MOD_PAD_DIGITAL, mm_transform };
    if (s_enabled) (void)psx_mod_set_pad_transform(0, &tr);
}

static void mm_activate(void) {
    s_enabled = 0; s_open = 0; atomic_store(&s_visible, 0);
    s_have_assets = psx_mod_current_resource_path("menu_assets", s_dir, sizeof s_dir) > 0;
    static const PSXModPadTransform tr = { sizeof(PSXModPadTransform), PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DIGITAL) |
                                           PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DUALSHOCK), PSX_MOD_PAD_DIGITAL, mm_transform };
    const int pad_ok = psx_mod_set_pad_transform(0, &tr);
    bag2jp_hud_add(mm_draw, NULL);
    s_enabled = 1;
    mm_log("activate: assets '%s' (%d), pad transform %d", s_dir, s_have_assets, pad_ok);
}

PSX_MOD_CONSTRUCTOR(bag2jp_register_mods_menu) {
    (void)psx_mod_register_activation_plugin("bag2jp.mods_menu", mm_activate);
    (void)psx_mod_register_vblank_plugin("bag2jp.mods_menu", mm_vblank);
    (void)psx_mod_register_guest_function_plugin("bag2jp.mods_menu", MM_GUEST_FN, mm_text_fn);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", MM_CIRCLE_P1, MM_ANDI_20, mm_circle_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", MM_CIRCLE_P2, MM_ANDI_20, mm_circle_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", 0x8009A9DCu, 0x3C038006u, st_p2_pad_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", 0x8009ADB4u, 0x145100B3u, st_p2_setup_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", 0x8009ADC8u, 0x128200AEu, st_p2_human_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", 0x8009ADF0u, 0x0062202Au, st_p2_judge_hook);
    (void)psx_mod_register_instruction_plugin("bag2jp.mods_menu", 0x80099CD0u, 0x1C600002u, st_p2_fumble_hook);
}
