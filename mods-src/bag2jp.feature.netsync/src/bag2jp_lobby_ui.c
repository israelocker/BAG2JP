#include "bag2jp_lobby_ui.h"
#include "bag2jp_lobby_client.h"
#include "host_osd.h"
#include "host_overlay.h"
#include "mod_plugins.h"
#include <dr_libs/dr_flac.h>

#include <SDL3/SDL.h>
#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#include <GL/gl.h>
#endif
#include <stdarg.h>
#include <stdint.h>
#include <time.h>

/* Opt-in lobby diagnostics: set BAG2JP_LOBBY_TRACE=1 to write a trace and an
 * unhandled-exception report next to the exe (bag2jp_lobby_crash.log).
 * The crash filter only reports and lets the process terminate as usual. */
static int s_diag_on = 0, s_diag_checked = 0;
static char s_diag_path[1024];

static void diag_init(void) {
    if (s_diag_checked) return;
    s_diag_checked = 1;
    const char* v = getenv("BAG2JP_LOBBY_TRACE");
    s_diag_on = (v && v[0] && v[0] != '0');
    const char* base = SDL_GetBasePath();
    snprintf(s_diag_path, sizeof(s_diag_path), "%sbag2jp_lobby_crash.log", base ? base : "");
    if (s_diag_on) {
        time_t now = time(NULL);
        struct tm tmv;
#ifdef _WIN32
        localtime_s(&tmv, &now);
#else
        localtime_r(&now, &tmv);
#endif
        char stamp[32];
        strftime(stamp, sizeof(stamp), "%Y-%m-%d %H:%M:%S", &tmv);
        FILE* f = fopen(s_diag_path, "a");
        if (f) {
            fprintf(f, "=== lobby trace session %s ===\n", stamp);
            fclose(f);
        }
    }
}

static void diag_write(const char* fmt, ...) {
    char buf[1024];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n <= 0) return;
    FILE* f = fopen(s_diag_path, "a");
    if (!f) return;
    fputs(buf, f);
    fputc('\n', f);
    fclose(f);
}

#define TRACE(...) do { diag_init(); if (s_diag_on) diag_write(__VA_ARGS__); } while (0)

#ifdef _WIN32
static void diag_module(const char* tag, void* addr) {
    HMODULE mod = NULL;
    char name[MAX_PATH] = "?";
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           (LPCSTR)addr, &mod) && mod) {
        GetModuleFileNameA(mod, name, sizeof(name));
        diag_write("%s %p = %s+0x%llX", tag, addr, name,
                   (unsigned long long)((uintptr_t)addr - (uintptr_t)mod));
    } else {
        diag_write("%s %p = ?", tag, addr);
    }
}

static LONG WINAPI diag_crash_filter(EXCEPTION_POINTERS* ep) {
    diag_init();
    diag_write("=== lobby crash: unhandled exception ===");
    if (ep && ep->ExceptionRecord) {
        const EXCEPTION_RECORD* er = ep->ExceptionRecord;
        diag_write("code 0x%08lX flags 0x%08lX at %p", (unsigned long)er->ExceptionCode,
                   (unsigned long)er->ExceptionFlags, er->ExceptionAddress);
        diag_module("fault", er->ExceptionAddress);
#if defined(_M_X64) || defined(__x86_64__)
        for (DWORD i = 0; i < 8; ++i)
            diag_write("param[%lu] = %p", (unsigned long)i,
                       (void*)(uintptr_t)er->ExceptionInformation[i]);
#endif
    }
    void* frames[40];
    USHORT n = CaptureStackBackTrace(1, 40, frames, NULL);
    for (USHORT i = 0; i < n; ++i) {
        char tag[24];
        snprintf(tag, sizeof(tag), "bt[%u]", (unsigned)i);
        diag_module(tag, frames[i]);
    }
    diag_write("=== end of crash report ===");
    return EXCEPTION_CONTINUE_SEARCH;
}
#endif

extern void bag2jp_netsync_apply_lobby_match(const char* room_code);
extern void bag2jp_netsync_disconnect_lobby(void);
extern void gl_renderer_draw_host_movie(const void* argb, int w, int h, int upload, int fb_w, int fb_h);
extern void bag2jp_hud_add(void (*cb)(int, int, void*), void* ctx);
extern uint32_t psx_mod_read_word(uint32_t addr);

typedef enum {
    UI_CLOSED = 0,
    UI_LOBBY = 1,
    UI_ROOM = 2,
    UI_PROFILE = 3
} LobbyUiMode;

typedef struct {
    const char* name;
    float r, g, b;
    float acc_r, acc_g, acc_b;
} Bag2AvatarInfo;

static const Bag2AvatarInfo s_avatars[] = {
    { "HEAT",     0.85f, 0.16f, 0.14f, 0.98f, 0.78f, 0.12f },
    { "HIRO",     0.18f, 0.36f, 0.85f, 0.96f, 0.96f, 0.98f },
    { "KITTY-N",  0.92f, 0.28f, 0.62f, 0.98f, 0.88f, 0.25f },
    { "KELLY",    0.16f, 0.62f, 0.88f, 0.98f, 0.68f, 0.82f },
    { "STRIKE",   0.22f, 0.52f, 0.28f, 0.94f, 0.82f, 0.22f },
    { "TSUTOMU",  0.88f, 0.45f, 0.12f, 0.24f, 0.72f, 0.92f },
    { "SHORTY",   0.95f, 0.52f, 0.72f, 0.98f, 0.92f, 0.32f },
    { "GAS-O",    0.38f, 0.68f, 0.22f, 0.78f, 0.24f, 0.78f },
    { "COMET",    0.45f, 0.32f, 0.86f, 0.32f, 0.92f, 0.88f },
    { "CAPOEIRA", 0.14f, 0.72f, 0.52f, 0.98f, 0.86f, 0.16f },
    { "ROBO-Z",   0.78f, 0.64f, 0.16f, 0.88f, 0.22f, 0.18f },
    { "PANDER",   0.22f, 0.22f, 0.26f, 0.96f, 0.96f, 0.98f },
    { "BAG1 HEAT",   0.85f, 0.16f, 0.14f, 0.98f, 0.78f, 0.12f },
    { "BAG1 STRIKE", 0.22f, 0.52f, 0.28f, 0.94f, 0.82f, 0.22f },
    { "BAG1 GAS-O",  0.38f, 0.68f, 0.22f, 0.78f, 0.24f, 0.78f },
    { "BAG1 FRIDA",  0.45f, 0.32f, 0.86f, 0.32f, 0.92f, 0.88f }
};
#define BAG2_AVATAR_COUNT 12

static LobbyUiMode s_mode = UI_CLOSED;
static int s_selected_room = 0;
static int s_local_ready = 0;
static int s_editing_name = 0;
static char s_chat_input[200] = {0}; /* LobbyChatMsg.text holds 208 bytes */
static int s_chat_len = 0;
static char s_player_name[32] = "Player";
static int s_player_avatar = 0;          /* small profile picture (0..11) */
static int s_avatar_char = 0;            /* 3D big-head avatar character (0..9) */
static int s_avatar_pose = 0;            /* 3D big-head avatar pose loop (0..3) */
static int s_prof_row = 0;               /* UI_PROFILE cursor (0 name, 1 pic, 2 avatar, 3 pose) */
#define BAG2_MAX_CLIP_CHARS 64
static int s_clip_char_count = 16;
static char s_clip_char_names[BAG2_MAX_CLIP_CHARS][32] = {
    "HEAT", "HIRO", "KITTY-N", "KELLY", "STRIKE", "TSUTOMU", "SHORTY", "BI-O",
    "COMET", "CAPOEIRA", "ROBO-Z GOLD", "PANDER",
    "BAG1 HEAT", "BAG1 STRIKE", "BAG1 GAS-O", "BAG1 FRIDA"
};
static void roster_load(void) {
    FILE* f = fopen("online_avatars/models/roster.txt", "r");
    if (!f) return;
    char line[96]; int n = 0;
    while (fgets(line, sizeof(line), f) && n < BAG2_MAX_CLIP_CHARS) {
        char* sep = strchr(line, '|');
        if (!sep) continue;
        char* name = sep + 1;
        size_t len = strlen(name);
        while (len > 0 && (name[len - 1] == '\r' || name[len - 1] == '\n')) name[--len] = '\0';
        if (len > 0) { snprintf(s_clip_char_names[n], sizeof(s_clip_char_names[n]), "%s", name); n++; }
    }
    fclose(f);
    if (n > 0) s_clip_char_count = n;
}
#define BAG2_CLIP_CHARS (s_clip_char_count)
#define BAG2_CLIP_POSES 4
static const char* const s_pose_names[BAG2_CLIP_POSES] = { "IDLE", "GROOVE", "DANCE", "SPECIAL" };
static char s_server_host[64] = "127.0.0.1";
static uint16_t s_server_port = 47400;
static uint8_t s_prev_keys[256] = {0};

/* P1: Fade-to-black transition state (14 frames out + 14 frames in at 60fps) */
static int s_fade_phase = 0; /* 0=none, 1=out, 2=in */
static int s_fade_step = 0;  /* 0..14 */
static LobbyUiMode s_fade_target = UI_CLOSED;
static int s_frame_counter = 0;

/* P2/P3: SFX & Visual feedback state */
static unsigned s_prev_chat_seq = 0;
static int s_chat_scroll = 0; /* wrapped history lines above the newest */
static int s_prev_guest_ready = 0;
static char s_prev_error[128] = {0};
static char s_banner_text[96] = {0};
static int s_banner_frames = 0;

/* P4: Dynamic XInput gamepad state + SDL3 per-window input sink queue */
static uint16_t s_prev_pad = 0;
static uint8_t s_sink_vk[256] = {0};
/* SDL_GetTicksNS() when the lobby last opened; older presses belong to the menu. */
static Uint64 s_open_ns = 0;
static uint8_t s_frame_vk[256] = {0};
/* UTF-8 text from SDL_EVENT_TEXT_INPUT, sink -> per-frame copy like the VK queue. */
static char s_sink_text[128] = {0};
static char s_frame_text[128] = {0};
static int s_sink_wheel = 0, s_frame_wheel = 0; /* +1 per notch up */
static int s_sink_bgm_step = 0, s_frame_bgm_step = 0; /* song selector clicks */
/* Room focus: arrows move it, circle acts on / enters the focused item, cross leaves. */
enum { FOC_PROFILE, FOC_READY, FOC_SONG, FOC_MODE, FOC_MUTE, FOC_CHAT };
#define BTN_CROSS 1
#define BTN_CIRCLE 2
#define BTN_PAD 4 /* the button came from a controller, not a (letter) key */
static volatile int s_last_input_pad = 0; /* hints follow the last device used */
static int s_room_focus = FOC_READY, s_room_engaged = 0;
static volatile int s_sink_btn = 0, s_sink_chat_click = 0;
static SDL_Keycode s_key_cross = SDLK_X, s_key_circle = SDLK_S; /* keybinds.ini [player1] */

static void load_room_keys(void) {
    char path[1024];
    const char* base = SDL_GetBasePath();
    snprintf(path, sizeof(path), "%skeybinds.ini", base ? base : "");
    FILE* f = fopen(path, "r");
    if (!f) return;
    char line[256];
    int in_p1 = 0;
    while (fgets(line, sizeof(line), f)) {
        char* p = line;
        while (*p == ' ' || *p == '\t') p++;
        if (*p == '[') { in_p1 = strncmp(p, "[player1]", 9) == 0; continue; }
        if (!in_p1 || *p == '#' || *p == ';') continue;
        SDL_Keycode* dst = strncmp(p, "cross", 5) == 0 ? &s_key_cross
                         : strncmp(p, "circle", 6) == 0 ? &s_key_circle : NULL;
        char* eq = strchr(p, '=');
        if (!dst || !eq) continue;
        char* v = eq + 1;
        while (*v == ' ' || *v == '\t') v++;
        size_t n = strcspn(v, ",\r\n"); /* first binding only */
        while (n > 0 && (v[n - 1] == ' ' || v[n - 1] == '\t')) n--;
        v[n] = '\0';
        SDL_Keycode k = SDL_GetKeyFromName(v);
        if (k != SDLK_UNKNOWN) *dst = k;
    }
    fclose(f);
}
/* Room song list: CD FLACs under music_cd/ next to the exe, keyed by relative path. */
#define BGM_MAX_TRACKS 64
static char s_bgm_keys[BGM_MAX_TRACKS][96];
static int s_bgm_count = 0;
static volatile int s_bgm_req = -1; /* track the audio thread should play; -1 = menu song */
static volatile int s_bgm_mute = 0;   /* local only: never sent to the peer */
static volatile int s_bgm_ended = 0;  /* bumped by the audio thread when a song reaches its end */
static int s_seen_bgm_ended = 0;
static int s_sink_bgm_mode = 0, s_sink_bgm_mute = 0; /* bar button clicks */

static int bgm_key_cmp(const void* a, const void* b) { return strcmp((const char*)a, (const char*)b); }

static void bgm_scan(void) {
    const char* base = SDL_GetBasePath();
    char dir[1024];
    snprintf(dir, sizeof dir, "%smusic_cd", base ? base : "");
    int n = 0;
    char** files = SDL_GlobDirectory(dir, "*/*.flac", SDL_GLOB_CASEINSENSITIVE, &n);
    if (!files) return;
    for (int i = 0; i < n && s_bgm_count < BGM_MAX_TRACKS; i++) {
        if (strlen(files[i]) >= sizeof s_bgm_keys[0]) continue;
        char* k = s_bgm_keys[s_bgm_count++];
        snprintf(k, sizeof s_bgm_keys[0], "%s", files[i]);
        for (char* p = k; *p; p++) if (*p == '\\') *p = '/';
    }
    SDL_free(files);
    qsort(s_bgm_keys, (size_t)s_bgm_count, sizeof s_bgm_keys[0], bgm_key_cmp);
    /* The glob can report a file twice; a duplicate key would make a step a no-op. */
    int u = 0;
    for (int i = 0; i < s_bgm_count; i++)
        if (u == 0 || strcmp(s_bgm_keys[u - 1], s_bgm_keys[i]) != 0)
            memmove(s_bgm_keys[u++], s_bgm_keys[i], sizeof s_bgm_keys[0]);
    s_bgm_count = u;
}

/* Room song key -> list index; unknown or empty keys fall back to the first track. */
static int bgm_index(const char* key) {
    if (s_bgm_count <= 0) return -1;
    for (int i = 0; key && key[0] && i < s_bgm_count; i++)
        if (strcmp(s_bgm_keys[i], key) == 0) return i;
    return 0;
}

/* Display name: file name without folder, extension and leading track number. */
static void bgm_title(const char* key, char* out, size_t sz) {
    const char* s = strrchr(key, '/');
    s = s ? s + 1 : key;
    while (*s >= '0' && *s <= '9') s++;
    while (*s == ' ' || *s == '.' || *s == '-' || *s == '_') s++;
    snprintf(out, sz, "%s", s);
    char* dot = strrchr(out, '.');
    if (dot) *dot = '\0';
}
/* Chat drag-scroll: pointer travel as a fraction of the window height. */
static int s_chat_dragging = 0;
static float s_drag_last_y = 0.0f, s_sink_drag = 0.0f, s_drag_rest = 0.0f;
static int s_chat_lh = 19; /* chat line height in canvas pixels, set while drawing */
static int s_chat_total = 0, s_chat_hist_rows = 1; /* wrapped history size, set while drawing */
static float s_chat_bar_nx = 0.90f; /* scrollbar left edge, normalized canvas x */
static SDL_Cursor* s_cur_grab = NULL;
static SDL_Cursor* s_cur_hand = NULL;

/* 16x16 closed "grabbing" hand: X = black outline, . = white fill. */
static SDL_Cursor* make_grab_cursor(void) {
    static const char* img[16] = {
        "                ", "                ", "                ", "                ",
        "    XX XX XX    ", "   X..X..X..XX  ", "   X........X.X ", "  XX..........X ",
        " X.X..........X ", " X............X ", " X...........X  ", "  X..........X  ",
        "   X.........X  ", "    X.......X   ", "    X.......X   ", "                ",
    };
    Uint8 data[32] = {0}, mask[32] = {0};
    for (int y = 0; y < 16; ++y)
        for (int x = 0; x < 16; ++x) {
            int bit = 0x80 >> (x & 7), i = y * 2 + x / 8;
            if (img[y][x] == 'X') { data[i] |= bit; mask[i] |= bit; }
            else if (img[y][x] == '.') mask[i] |= bit;
        }
    return SDL_CreateCursor(data, mask, 16, 16, 8, 9);
}

/* Window point -> normalized lobby canvas, matching the 4:3 letterbox of
 * gl_renderer_draw_host_movie (1280x960 canvas). */
static int window_to_canvas(SDL_WindowID wid, float x, float y, float* nx, float* ny) {
    SDL_Window* w = SDL_GetWindowFromID(wid);
    int ww = 0, wh = 0;
    if (!w || !SDL_GetWindowSize(w, &ww, &wh) || ww <= 0 || wh <= 0) return 0;
    float dw = (float)ww, dh = (float)ww * 0.75f;
    if (dh > (float)wh) { dh = (float)wh; dw = (float)wh / 0.75f; }
    *nx = (x - ((float)ww - dw) * 0.5f) / dw;
    *ny = (y - ((float)wh - dh) * 0.5f) / dh;
    return 1;
}

/* Room layout below the avatar cards: song selector bar, then the chat box. */
#define BGM_BAR_Y 0.726f
#define BGM_BAR_H 0.040f
#define CHAT_BOX_Y 0.772f
#define CHAT_BOX_H 0.150f

static int point_in_chat(SDL_WindowID wid, float x, float y) {
    float nx, ny;
    if (!window_to_canvas(wid, x, y, &nx, &ny)) return 0;
    return nx >= 0.08f && nx <= 0.92f && ny >= CHAT_BOX_Y && ny <= CHAT_BOX_Y + CHAT_BOX_H;
}

/* Room READY / START button: same rectangle the keyboard focus draws. */
static int point_in_ready(SDL_WindowID wid, float x, float y) {
    float nx, ny;
    if (!window_to_canvas(wid, x, y, &nx, &ny)) return 0;
    return nx >= 0.38f && nx <= 0.62f && ny >= 0.625f && ny <= 0.710f;
}

/* Song bar buttons, right end of the bar (canvas x fractions). */
#define BGM_BTN_MODE_X 0.700f
#define BGM_BTN_MUTE_X 0.810f
#define BGM_BTN_W 0.100f
enum { BGM_HIT_NONE, BGM_HIT_PREV, BGM_HIT_NEXT, BGM_HIT_MODE, BGM_HIT_MUTE };

static int bgm_bar_hit(SDL_WindowID wid, float x, float y) {
    float nx, ny;
    if (!window_to_canvas(wid, x, y, &nx, &ny)) return BGM_HIT_NONE;
    if (nx < 0.08f || nx > 0.92f || ny < BGM_BAR_Y || ny > BGM_BAR_Y + BGM_BAR_H) return BGM_HIT_NONE;
    if (nx >= BGM_BTN_MUTE_X) return BGM_HIT_MUTE;
    if (nx >= BGM_BTN_MODE_X) return BGM_HIT_MODE;
    return nx < 0.39f ? BGM_HIT_PREV : BGM_HIT_NEXT;
}

static void set_chat_cursor(int grab, int hover) {
    if (!s_cur_grab) s_cur_grab = make_grab_cursor();
    if (!s_cur_hand) s_cur_hand = SDL_CreateSystemCursor(SDL_SYSTEM_CURSOR_POINTER);
    SDL_Cursor* want = grab ? s_cur_grab : hover ? s_cur_hand : SDL_GetDefaultCursor();
    if (want && SDL_GetCursor() != want) SDL_SetCursor(want);
}
static SDL_Window* s_text_window = NULL;

static void sync_text_input(void) {
    if (s_mode != UI_CLOSED) {
        SDL_Window* w = SDL_GetKeyboardFocus();
        if (w && w != s_text_window && SDL_StartTextInput(w)) {
            if (s_text_window) SDL_StopTextInput(s_text_window);
            s_text_window = w;
        }
    } else if (s_mode == UI_CLOSED && s_text_window) {
        SDL_StopTextInput(s_text_window);
        s_text_window = NULL;
    }
}

static int sdl_key_to_vk(SDL_Keycode k) {
    /* NumLock off: the keypad navigates like Windows does (8/2/9/3/. keys). */
    if (!(SDL_GetModState() & SDL_KMOD_NUM)) {
        switch (k) {
            case SDLK_KP_8:      return 0x26;
            case SDLK_KP_2:      return 0x28;
            case SDLK_KP_9:      return 0x21;
            case SDLK_KP_3:      return 0x22;
            case SDLK_KP_4:      return 0x25;
            case SDLK_KP_6:      return 0x27;
            case SDLK_KP_PERIOD: return 0x2E;
            default: break;
        }
    }
    if (k >= 'a' && k <= 'z') return (int)(k - 'a' + 'A');
    if (k >= 'A' && k <= 'Z') return (int)k;
    if (k >= '0' && k <= '9') return (int)k;
    switch (k) {
        case SDLK_RETURN:    return 0x0D;
        case SDLK_ESCAPE:    return 0x1B;
        case SDLK_BACKSPACE: return 0x08;
        case SDLK_SPACE:     return 0x20;
        case SDLK_PAGEUP:    return 0x21;
        case SDLK_PAGEDOWN:  return 0x22;
        case SDLK_DELETE:    return 0x2E;
        case SDLK_LEFT:      return 0x25;
        case SDLK_UP:        return 0x26;
        case SDLK_RIGHT:     return 0x27;
        case SDLK_DOWN:      return 0x28;
        case SDLK_F2:        return 0x71;
        case SDLK_F3:        return 0x72;
        case SDLK_F4:        return 0x73;
        case SDLK_F5:        return 0x74;
        case SDLK_F6:        return 0x75;
        case SDLK_F7:        return 0x76;
        case SDLK_F8:        return 0x77;
        case SDLK_F9:        return 0x78;
        default:             return 0;
    }
}

static int lobby_input_sink(const void* ev_ptr, void* ctx) {
    (void)ctx;
    if (!ev_ptr) return 0;
    const SDL_Event* ev = (const SDL_Event*)ev_ptr;
    sync_text_input();
    if (ev->type == SDL_EVENT_TEXT_INPUT) {
        if (s_mode == UI_CLOSED || !ev->text.text) return 0;
        size_t have = strlen(s_sink_text), add = strlen(ev->text.text);
        if (have + add < sizeof(s_sink_text)) memcpy(s_sink_text + have, ev->text.text, add + 1);
        return 1;
    }
    if (ev->type == SDL_EVENT_KEY_DOWN && ev->key.repeat && s_mode != UI_CLOSED) {
        /* Held erase/scroll keys auto-repeat; other keys stay edge-triggered. */
        int vk = sdl_key_to_vk(ev->key.key);
        if (vk == 0x08 || vk == 0x2E || vk == 0x21 || vk == 0x22 || vk == 0x26 || vk == 0x28)
            s_sink_vk[vk] = 1;
        return 1;
    }
    if (ev->type == SDL_EVENT_MOUSE_WHEEL && s_mode != UI_CLOSED) {
        float dy = ev->wheel.direction == SDL_MOUSEWHEEL_FLIPPED ? -ev->wheel.y : ev->wheel.y;
        s_sink_wheel += dy > 0 ? 1 : dy < 0 ? -1 : 0;
        return 1;
    }
    if (ev->type == SDL_EVENT_MOUSE_BUTTON_DOWN && ev->button.button == SDL_BUTTON_LEFT &&
        s_mode == UI_ROOM && bgm_bar_hit(ev->button.windowID, ev->button.x, ev->button.y)) {
        switch (bgm_bar_hit(ev->button.windowID, ev->button.x, ev->button.y)) {
        case BGM_HIT_PREV: s_sink_bgm_step--; break;
        case BGM_HIT_NEXT: s_sink_bgm_step++; break;
        case BGM_HIT_MODE: s_sink_bgm_mode++; break;
        default: s_sink_bgm_mute++; break;
        }
        return 1;
    }
    if (ev->type == SDL_EVENT_MOUSE_BUTTON_DOWN && ev->button.button == SDL_BUTTON_LEFT &&
        s_mode == UI_ROOM && point_in_ready(ev->button.windowID, ev->button.x, ev->button.y)) {
        /* A click on READY/START reuses the keyboard toggle (guest ready, or host
         * start with the same guest-ready validation). */
        const LobbyClientState* rst = bag2jp_lobby_state();
        s_last_input_pad = 0;
        s_room_focus = FOC_READY;
        s_sink_vk[(rst && rst->is_host) ? VK_F6 : VK_F5] = 1;
        return 1;
    }
    if (ev->type == SDL_EVENT_MOUSE_BUTTON_DOWN && ev->button.button == SDL_BUTTON_LEFT &&
        s_mode == UI_ROOM && point_in_chat(ev->button.windowID, ev->button.x, ev->button.y)) {
        float nx, ny;
        if (window_to_canvas(ev->button.windowID, ev->button.x, ev->button.y, &nx, &ny)) {
            s_chat_dragging = nx >= s_chat_bar_nx ? 2 : 1; /* 2 = scrollbar thumb */
            s_drag_last_y = ny;
            s_sink_chat_click = 1; /* clicking the chat focuses it for typing */
            set_chat_cursor(1, 1);
        }
        return 1;
    }
    if (ev->type == SDL_EVENT_MOUSE_BUTTON_UP && ev->button.button == SDL_BUTTON_LEFT && s_chat_dragging) {
        s_chat_dragging = 0;
        set_chat_cursor(0, s_mode == UI_ROOM &&
                           (point_in_chat(ev->button.windowID, ev->button.x, ev->button.y) ||
                            point_in_ready(ev->button.windowID, ev->button.x, ev->button.y)));
        return 1;
    }
    if (ev->type == SDL_EVENT_MOUSE_MOTION &&
        (s_chat_dragging || s_mode == UI_ROOM ||
         (SDL_GetCursor() && (SDL_GetCursor() == s_cur_grab || SDL_GetCursor() == s_cur_hand)))) {
        float nx, ny;
        if (s_chat_dragging && s_mode == UI_ROOM &&
            window_to_canvas(ev->motion.windowID, ev->motion.x, ev->motion.y, &nx, &ny)) {
            s_sink_drag += ny - s_drag_last_y;
            s_drag_last_y = ny;
            return 1;
        }
        if (s_chat_dragging) s_chat_dragging = 0; /* room closed mid-drag */
        set_chat_cursor(0, s_mode == UI_ROOM &&
                           (point_in_chat(ev->motion.windowID, ev->motion.x, ev->motion.y) ||
                            point_in_ready(ev->motion.windowID, ev->motion.x, ev->motion.y)));
        return 0;
    }
    if (ev->type == SDL_EVENT_KEY_DOWN && !ev->key.repeat) {
        int vk = sdl_key_to_vk(ev->key.key);
        if (vk == 0x78) { /* F9: allow toggling Lobby on any window regardless of focus */
            s_sink_vk[vk] = 1;
            return 1;
        }
        if (s_mode == UI_CLOSED) return 0;
        if (ev->key.timestamp < s_open_ns) return 1; /* the press that opened us */
        s_last_input_pad = 0;
        if (ev->key.key == s_key_cross) s_sink_btn |= BTN_CROSS;
        if (ev->key.key == s_key_circle) s_sink_btn |= BTN_CIRCLE;
        if (vk > 0 && vk < 256) {
            s_sink_vk[vk] = 1;
        }
        return 1; /* consume while Lobby/Room is open */
    }
    if (ev->type == SDL_EVENT_GAMEPAD_BUTTON_DOWN && s_mode != UI_CLOSED) {
        /* The menu confirm (circle = EAST = Escape here) can be delivered
         * after ui_open; drop presses that happened before the lobby opened. */
        if (ev->gbutton.timestamp < s_open_ns) return 1;
        int vk = 0;
        s_last_input_pad = 1;
        switch (ev->gbutton.button) {
            case SDL_GAMEPAD_BUTTON_DPAD_UP:        vk = VK_UP; break;
            case SDL_GAMEPAD_BUTTON_DPAD_DOWN:      vk = VK_DOWN; break;
            case SDL_GAMEPAD_BUTTON_DPAD_LEFT:      vk = VK_LEFT; break;
            case SDL_GAMEPAD_BUTTON_DPAD_RIGHT:     vk = VK_RIGHT; break;
            case SDL_GAMEPAD_BUTTON_SOUTH:          vk = VK_RETURN; break;
            case SDL_GAMEPAD_BUTTON_EAST:           vk = VK_ESCAPE; break;
            case SDL_GAMEPAD_BUTTON_WEST:           vk = (s_mode == UI_LOBBY) ? 'C' : VK_F5; break;
            case SDL_GAMEPAD_BUTTON_NORTH:          vk = (s_mode == UI_LOBBY) ? 'R' : VK_F4; break;
            case SDL_GAMEPAD_BUTTON_LEFT_SHOULDER:
            case SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER: vk = (s_mode == UI_LOBBY) ? 'P' : VK_F4; break;
            case SDL_GAMEPAD_BUTTON_START:          vk = (s_mode == UI_ROOM && bag2jp_lobby_state()->is_host) ? VK_F6 : VK_F5; break;
            case SDL_GAMEPAD_BUTTON_BACK:           vk = (s_mode == UI_LOBBY) ? VK_F2 : (s_mode == UI_ROOM && bag2jp_lobby_state()->is_host) ? VK_F7 : 0; break;
            default: break;
        }
        if (s_mode == UI_ROOM && (vk == VK_RETURN || vk == VK_ESCAPE)) {
            s_sink_btn |= (vk == VK_RETURN ? BTN_CROSS : BTN_CIRCLE) | BTN_PAD;
            vk = 0;
        }
        if (vk > 0 && vk < 256) s_sink_vk[vk] = 1;
        return 1;
    }
    return 0;
}

/* P2: Native PS1 SPU SFX queue (drained on guest CPU thread via FUN_8002e478) */
static volatile uint32_t s_pending_sfx = 0;
static volatile int s_pending_start_2p = 0;
static int s_in_online_match = 0;

uint32_t bag2jp_lobby_pop_sfx(void) {
    uint32_t id = s_pending_sfx;
    if (id != 0u) s_pending_sfx = 0u;
    return id;
}

int bag2jp_lobby_pop_start_2p(void) {
    int v = s_pending_start_2p;
    if (v != 0) s_pending_start_2p = 0;
    return v;
}

static void play_ui_sfx(const char* wav_name) {
    if (!wav_name) return;
    if (strcmp(wav_name, "sfx_cursor.wav") == 0)       s_pending_sfx = 0x200u;
    else if (strcmp(wav_name, "sfx_confirm.wav") == 0) s_pending_sfx = 0x201u;
    else if (strcmp(wav_name, "sfx_cancel.wav") == 0)  s_pending_sfx = 0x202u;
    else if (strcmp(wav_name, "sfx_error.wav") == 0)   s_pending_sfx = 0x203u;
    else if (strcmp(wav_name, "sfx_ready.wav") == 0)   s_pending_sfx = 0x201u;
    else if (strcmp(wav_name, "sfx_chat.wav") == 0)    s_pending_sfx = 0x200u;
}

#ifdef _WIN32

typedef struct {
    DWORD dwPacketNumber;
    WORD  wButtons;
    BYTE  bLeftTrigger;
    BYTE  bRightTrigger;
    SHORT sThumbLX;
    SHORT sThumbLY;
    SHORT sThumbRX;
    SHORT sThumbRY;
} Bag2XInputState;
typedef DWORD (WINAPI *PFN_XInputGetState)(DWORD, Bag2XInputState*);
static PFN_XInputGetState p_XInputGetState = NULL;
static int s_xinput_init = 0;

static uint16_t poll_gamepad_edges(void) {
    if (!s_xinput_init) {
        s_xinput_init = 1;
        HMODULE hm = LoadLibraryA("xinput1_4.dll");
        if (!hm) hm = LoadLibraryA("xinput9_1_0.dll");
        if (hm) p_XInputGetState = (PFN_XInputGetState)GetProcAddress(hm, "XInputGetState");
    }
    if (!p_XInputGetState) return 0;
    DWORD fg_pid = 0;
    HWND fg = GetForegroundWindow();
    if (fg) GetWindowThreadProcessId(fg, &fg_pid);
    if (fg_pid != GetCurrentProcessId()) { s_prev_pad = 0; return 0; }
    Bag2XInputState xs;
    if (p_XInputGetState(0, &xs) != 0) { s_prev_pad = 0; return 0; }
    uint16_t cur = (uint16_t)xs.wButtons;
    uint16_t edges = (uint16_t)(cur & ~s_prev_pad);
    s_prev_pad = cur;
    return edges;
}
#else
static uint16_t poll_gamepad_edges(void) { return 0; }
#endif

static void show_banner(const char* msg) {
    if (!msg || !msg[0]) return;
    snprintf(s_banner_text, sizeof(s_banner_text), "%.90s", msg);
    s_banner_frames = 150; /* ~2.5s at 60fps */
}

static void start_fade_to(LobbyUiMode target) {
    if (s_mode == target && s_fade_phase == 0) return;
    TRACE("fade_to target=%d from mode=%d phase=%d", (int)target, (int)s_mode, s_fade_phase);
    s_fade_target = target;
    s_fade_phase = 1; /* FADE_OUT */
    if (s_fade_step == 0) s_fade_step = 1;
}

static const char* PROFILE_FILE = "bag2jp_online_profile.ini";

static void profile_load(void) {
    FILE* f = fopen(PROFILE_FILE, "r");
    if (!f) return;
    char line[128];
    while (fgets(line, sizeof(line), f)) {
        size_t n = strlen(line);
        while (n > 0 && (line[n - 1] == '\r' || line[n - 1] == '\n')) line[--n] = '\0';
        if (strncmp(line, "name=", 5) == 0 && line[5] != '\0') {
            snprintf(s_player_name, sizeof(s_player_name), "%s", line + 5);
            /* Older profiles allowed longer names: keep the first 10 code points. */
            int cps = 0;
            for (char* p = s_player_name; *p; ++p)
                if (((unsigned char)*p & 0xC0) != 0x80 && ++cps > 10) { *p = '\0'; break; }
            /* snprintf may have cut a code point: drop a dangling lead byte. */
            size_t nl = strlen(s_player_name), k = nl;
            while (k > 0 && ((unsigned char)s_player_name[k - 1] & 0xC0) == 0x80) --k;
            if (k > 0 && (unsigned char)s_player_name[k - 1] >= 0xC0) {
                unsigned char b = (unsigned char)s_player_name[k - 1];
                size_t need = b >= 0xF0 ? 4 : b >= 0xE0 ? 3 : 2;
                if (nl - (k - 1) < need) s_player_name[k - 1] = '\0';
            }
        } else if (strncmp(line, "avatar=", 7) == 0) {
            int av = atoi(line + 7);
            if (av >= 0 && av < BAG2_AVATAR_COUNT) s_player_avatar = av;
        } else if (strncmp(line, "avatar_char=", 12) == 0) {
            int ac = atoi(line + 12);
            if (ac >= 0 && ac < BAG2_CLIP_CHARS) s_avatar_char = ac;
        } else if (strncmp(line, "avatar_pose=", 12) == 0) {
            int ap = atoi(line + 12);
            if (ap >= 0 && ap < BAG2_CLIP_POSES) s_avatar_pose = ap;
        }
    }
    fclose(f);
}

static void profile_save(void) {
    FILE* f = fopen(PROFILE_FILE, "w");
    if (!f) return;
    fprintf(f, "name=%s\navatar=%d\navatar_char=%d\navatar_pose=%d\n",
            s_player_name, s_player_avatar, s_avatar_char, s_avatar_pose);
    fclose(f);
}

static int key_pressed(int vk) {
    if (vk > 0 && vk < 256 && s_frame_vk[vk]) {
        s_frame_vk[vk] = 0;
        s_prev_keys[vk & 0xFF] = 1;
        return 1;
    }
#ifdef _WIN32
    DWORD fg_pid = 0;
    HWND fg = GetForegroundWindow();
    if (fg) GetWindowThreadProcessId(fg, &fg_pid);
    if (fg_pid != GetCurrentProcessId()) {
        s_prev_keys[vk & 0xFF] = 0;
        return 0;
    }
    SHORT st = GetAsyncKeyState(vk);
    uint8_t down = (st & 0x8000) ? 1 : 0;
    int edge = down && !s_prev_keys[vk & 0xFF];
    s_prev_keys[vk & 0xFF] = down;
    return edge;
#else
    (void)vk;
    return 0;
#endif
}

#define PLAYER_NAME_MAX_CPS 10 /* fits the chat's fixed name column */

static int utf8_cp_count(const char* s);

/* max_cps limits code points (0 = only the byte limit applies). */
static void poll_text_input(char* buf, int* len, int max_len, int max_cps) {
#ifdef _WIN32
    /* Printable keys arrive as UTF-8 text events; drop their VK edges so they
     * cannot fire hotkeys later in the frame. */
    for (int vk = 'A'; vk <= 'Z'; ++vk) s_frame_vk[vk] = 0;
    for (int vk = '0'; vk <= '9'; ++vk) s_frame_vk[vk] = 0;
    s_frame_vk[VK_SPACE] = 0;
    int erase = key_pressed(VK_BACK);
    erase |= key_pressed(VK_DELETE); /* no caret: Delete also erases backwards */
    if (erase && *len > 0) {
        /* Remove one whole UTF-8 code point (skip continuation bytes). */
        do { (*len)--; } while (*len > 0 && ((unsigned char)buf[*len] & 0xC0) == 0x80);
        buf[*len] = '\0';
    }
    for (const unsigned char* p = (const unsigned char*)s_frame_text; *p; ) {
        int n = 1;
        if (*p >= 0xF0) n = 4; else if (*p >= 0xE0) n = 3; else if (*p >= 0xC0) n = 2;
        if (*p < 0x20 || *p == 0x7F) { p++; continue; }
        if (*len + n > max_len - 1) break;
        if (max_cps > 0 && utf8_cp_count(buf) >= max_cps) break;
        for (int k = 0; k < n && *p; ++k) buf[(*len)++] = (char)*p++;
        buf[*len] = '\0';
    }
    s_frame_text[0] = '\0';
#else
    (void)buf; (void)len; (void)max_len; (void)max_cps;
#endif
}

static void cycle_avatar(void) {
    s_player_avatar = (s_player_avatar + 1) % BAG2_AVATAR_COUNT;
    profile_save();
    play_ui_sfx("sfx_cursor.wav");
    if (s_mode == UI_ROOM) {
        bag2jp_lobby_set_avatar(s_player_avatar);
    }
}

void bag2jp_lobby_ui_open(int open) {
    TRACE("ui_open open=%d mode=%d fade_phase=%d", open, (int)s_mode, s_fade_phase);
    if (open) {
        if (s_mode == UI_CLOSED) {
            s_mode = UI_LOBBY;
            s_fade_phase = 2; /* FADE_IN from black */
            s_fade_step = 14;
            s_selected_room = 0;
            s_local_ready = 0;
            s_editing_name = 0;
            s_chat_len = 0;
            s_chat_input[0] = '\0';
            s_banner_frames = 0;
            /* The confirm button that opened the lobby is still held: absorb
             * it so it is not read as a fresh edge (B/0x2000 closes the lobby). */
            (void)poll_gamepad_edges();
            s_open_ns = SDL_GetTicksNS();
            psx_host_set_ui_capture(1);
            if (!bag2jp_lobby_state()->connected) {
                bag2jp_lobby_connect(s_server_host, s_server_port);
            }
            bag2jp_lobby_list_rooms();
            host_osd_set_status("");
        }
    } else {
        if (s_mode == UI_ROOM) {
            bag2jp_lobby_leave_room();
        }
        play_ui_sfx("sfx_cancel.wav");
        start_fade_to(UI_CLOSED);
        host_osd_set_status("");
    }
}

int bag2jp_lobby_ui_is_open(void) {
    return (s_mode != UI_CLOSED) || (s_fade_phase != 0);
}

void bag2jp_lobby_ui_tick(void) {
#ifdef _WIN32
    memcpy(s_frame_vk, s_sink_vk, sizeof(s_frame_vk));
    memset(s_sink_vk, 0, sizeof(s_sink_vk));
    memcpy(s_frame_text, s_sink_text, sizeof(s_frame_text));
    s_sink_text[0] = '\0';
    s_frame_wheel = s_sink_wheel;
    s_sink_wheel = 0;
    s_frame_bgm_step = s_sink_bgm_step;
    s_sink_bgm_step = 0;
    int bgm_mode_clicks = s_sink_bgm_mode, bgm_mute_clicks = s_sink_bgm_mute;
    s_sink_bgm_mode = s_sink_bgm_mute = 0;
    int btn = s_sink_btn, chat_click = s_sink_chat_click;
    s_sink_btn = s_sink_chat_click = 0;
    s_frame_counter++;
    if (s_banner_frames > 0) s_banner_frames--;
    if ((s_frame_counter % 120) == 0) {
        TRACE("tick frame=%u mode=%d phase=%d target=%d focus=%d engaged=%d match=%d",
              (unsigned)s_frame_counter, (int)s_mode, s_fade_phase, (int)s_fade_target,
              s_room_focus, s_room_engaged, s_in_online_match);
    }

    /* Advance P1 fade-to-black state machine */
    if (s_fade_phase == 1) {
        s_fade_step++;
        if (s_fade_step >= 14) {
            s_mode = s_fade_target;
            s_fade_phase = (s_mode == UI_CLOSED) ? 0 : 2;
            if (s_mode == UI_CLOSED) {
                s_fade_step = 0;
                psx_host_set_ui_capture(0);
                if (!s_in_online_match) bag2jp_netsync_disconnect_lobby();
            }
        }
        return;
    } else if (s_fade_phase == 2) {
        if (s_fade_step > 0) s_fade_step--;
        if (s_fade_step <= 0) s_fade_phase = 0;
    }

    /* F9 only toggles the room list; inside a room, leave with ESC/LEAVE so
     * the peer is notified (hiding the room left a ghost guest behind). */
    if (key_pressed(VK_F9) && s_mode != UI_ROOM) {
        bag2jp_lobby_ui_open(s_mode == UI_CLOSED ? 1 : 0);
    }
    if (s_mode == UI_CLOSED) {
        /* Keep the lobby MQTT session alive (PINGREQ) during an online match;
         * otherwise the broker drops it and the room shows DISCONNECTED after. */
        if (s_in_online_match) bag2jp_lobby_poll();
        return;
    }

    bag2jp_lobby_poll();
    bag2jp_lobby_set_local_look(s_avatar_char, s_avatar_pose); /* no-op unless changed */
    const LobbyClientState* st = bag2jp_lobby_state();
    /* The host owns song picks that nobody asked for: a random song for a new
     * room, and the next random song when shuffle reaches the end of one. */
    int ended = s_bgm_ended;
    if (st->in_room && st->is_host && s_bgm_count > 0) {
        int cur = bgm_index(st->bgm);
        if (!st->bgm[0] || (st->bgm_shuffle && ended != s_seen_bgm_ended)) {
            int i = SDL_rand(s_bgm_count);
            if (st->bgm[0] && s_bgm_count > 1 && i == cur) i = (i + 1) % s_bgm_count;
            bag2jp_lobby_set_bgm(s_bgm_keys[i]);
        }
    }
    s_seen_bgm_ended = ended;
    s_bgm_req = (st->in_room && s_mode == UI_ROOM) ? bgm_index(st->bgm) : -1;

    /* P2/P3: React to incoming chat, READY!, and server errors */
    if (st->chat_seq != s_prev_chat_seq) {
        play_ui_sfx("sfx_chat.wav");
        s_chat_scroll = 0;
    }
    s_prev_chat_seq = st->chat_seq;

    if (st->guest_ready && !s_prev_guest_ready) {
        play_ui_sfx("sfx_ready.wav");
    }
    s_prev_guest_ready = st->guest_ready;

    if (st->last_error[0] && strcmp(st->last_error, s_prev_error) != 0) {
        snprintf(s_prev_error, sizeof(s_prev_error), "%.120s", st->last_error);
        play_ui_sfx("sfx_error.wav");
        show_banner(st->last_error);
    }

    if (st->match_started && st->match_room_code[0]) {
        play_ui_sfx("sfx_confirm.wav");
        bag2jp_netsync_apply_lobby_match(st->match_room_code);
        s_in_online_match = 1;
        s_pending_start_2p = 1;
        psx_host_set_ui_capture(0);
        start_fade_to(UI_CLOSED);
        host_osd_set_status("");
        return;
    }

    if (st->in_room && s_mode == UI_LOBBY) {
        s_local_ready = 0;
        s_editing_name = 0;
        s_prev_chat_seq = st->chat_seq;
        s_chat_scroll = 0;
        s_prev_guest_ready = 0;
        s_room_focus = FOC_READY;
        s_room_engaged = 0;
        play_ui_sfx("sfx_confirm.wav");
        start_fade_to(UI_ROOM);
        return;
    } else if (!st->in_room && s_mode == UI_ROOM) {
        bag2jp_lobby_list_rooms();
        start_fade_to(UI_LOBBY);
        return;
    }

    /* P3: Auto-refresh room list every 3s in Lobby */
    if (s_mode == UI_LOBBY && st->connected && (s_frame_counter % 180) == 0) {
        bag2jp_lobby_list_rooms();
    }

    /* P4: Poll XInput gamepad edges (DPad=0x0001..8, Start=0x0010, LB=0x0100, RB=0x0200, A=0x1000, B=0x2000) */
    uint16_t pad = poll_gamepad_edges();
    if (pad) s_last_input_pad = 1;

    if (s_mode == UI_ROOM) { /* XInput pad: A = cross, B = circle */
        if (pad & 0x1000) btn |= BTN_CROSS | BTN_PAD;
        if (pad & 0x2000) btn |= BTN_CIRCLE | BTN_PAD;
        pad &= (uint16_t)~0x3000;
        if (s_room_engaged && key_pressed(VK_ESCAPE)) {
            if (s_room_focus == FOC_PROFILE) profile_save();
            s_room_engaged = 0;
            play_ui_sfx("sfx_cancel.wav");
            return;
        }
        if (!s_room_engaged && (btn & BTN_CROSS)) s_frame_vk[VK_ESCAPE] = 1;
    }
    if (key_pressed(VK_ESCAPE) || (pad & 0x2000)) {
        if (s_editing_name) {
            s_editing_name = 0;
            play_ui_sfx("sfx_cancel.wav");
        } else if (s_mode == UI_PROFILE) {
            profile_save();
            play_ui_sfx("sfx_cancel.wav");
            s_mode = UI_LOBBY;
        } else if (s_mode == UI_ROOM) {
            bag2jp_lobby_leave_room();
            play_ui_sfx("sfx_cancel.wav");
            bag2jp_lobby_list_rooms();
            start_fade_to(UI_LOBBY);
        } else {
            bag2jp_lobby_ui_open(0);
        }
        return;
    }

    if (s_mode == UI_LOBBY) {
        if (s_editing_name) {
            int nlen = (int)strlen(s_player_name);
            poll_text_input(s_player_name, &nlen, (int)sizeof(s_player_name), PLAYER_NAME_MAX_CPS);
            if (key_pressed(VK_RETURN)) {
                if (s_player_name[0] == '\0') snprintf(s_player_name, sizeof(s_player_name), "Player");
                profile_save();
                play_ui_sfx("sfx_confirm.wav");
                s_editing_name = 0;
            }
            return;
        }
        if (key_pressed(VK_F2) || key_pressed('P')) {
            s_mode = UI_PROFILE; s_prof_row = 0; s_editing_name = 0;
            play_ui_sfx("sfx_confirm.wav");
            return;
        }
        if (pad & 0x0300) cycle_avatar();
        if (key_pressed('N')) { s_editing_name = 1; play_ui_sfx("sfx_cursor.wav"); }
        if (key_pressed('R')) { bag2jp_lobby_list_rooms(); play_ui_sfx("sfx_cursor.wav"); }
        if (key_pressed('C')) {
            char rname[48];
            int nb = 0, ncp = 0; /* first 16 code points, never split UTF-8 */
            while (s_player_name[nb] && ncp < 16) {
                nb++;
                while (((unsigned char)s_player_name[nb] & 0xC0) == 0x80) nb++;
                ncp++;
            }
            snprintf(rname, sizeof(rname), "%.*s'S ROOM", nb, s_player_name);
            bag2jp_lobby_create_room(rname, s_player_name, s_player_avatar, 0);
        }
        if (key_pressed(VK_UP) || key_pressed(VK_LEFT) || (pad & 0x0005)) {
            if (s_selected_room > 0) { s_selected_room--; play_ui_sfx("sfx_cursor.wav"); }
        }
        if (key_pressed(VK_DOWN) || key_pressed(VK_RIGHT) || (pad & 0x000A)) {
            if (s_selected_room + 1 < st->room_count) { s_selected_room++; play_ui_sfx("sfx_cursor.wav"); }
        }
        if ((key_pressed(VK_RETURN) || (pad & 0x1000)) && st->room_count > 0 && s_selected_room < st->room_count) {
            bag2jp_lobby_join_room(st->rooms[s_selected_room].room_id, s_player_name, s_player_avatar, 0);
        }
    } else if (s_mode == UI_PROFILE) {
        if (s_editing_name) {
            int nlen = (int)strlen(s_player_name);
            poll_text_input(s_player_name, &nlen, (int)sizeof(s_player_name), PLAYER_NAME_MAX_CPS);
            if (key_pressed(VK_RETURN) || key_pressed(VK_ESCAPE)) {
                if (s_player_name[0] == '\0') snprintf(s_player_name, sizeof(s_player_name), "Player");
                profile_save();
                play_ui_sfx("sfx_confirm.wav");
                s_editing_name = 0;
            }
            return;
        }
        if (key_pressed(VK_ESCAPE) || key_pressed(VK_F2)) {
            profile_save();
            play_ui_sfx("sfx_cancel.wav");
            s_mode = UI_LOBBY;
            return;
        }
        if (key_pressed(VK_UP)) { s_prof_row = (s_prof_row + 3) % 4; play_ui_sfx("sfx_cursor.wav"); }
        if (key_pressed(VK_DOWN)) { s_prof_row = (s_prof_row + 1) % 4; play_ui_sfx("sfx_cursor.wav"); }
        int lr = key_pressed(VK_LEFT) ? -1 : key_pressed(VK_RIGHT) ? 1 : 0;
        if (lr) {
            if (s_prof_row == 1) s_player_avatar = (s_player_avatar + BAG2_AVATAR_COUNT + lr) % BAG2_AVATAR_COUNT;
            else if (s_prof_row == 2) s_avatar_char = (s_avatar_char + BAG2_CLIP_CHARS + lr) % BAG2_CLIP_CHARS;
            else if (s_prof_row == 3) s_avatar_pose = (s_avatar_pose + BAG2_CLIP_POSES + lr) % BAG2_CLIP_POSES;
            profile_save();
            play_ui_sfx("sfx_cursor.wav");
        }
        if (key_pressed(VK_RETURN)) {
            if (s_prof_row == 0) { s_editing_name = 1; play_ui_sfx("sfx_cursor.wav"); }
            else { profile_save(); play_ui_sfx("sfx_confirm.wav"); s_mode = UI_LOBBY; }
        }
    } else if (s_mode == UI_ROOM) {
        int typing = s_room_engaged && s_room_focus == FOC_CHAT;
        int act = 0; /* circle on the focused, not yet engaged item */
        if (chat_click && !typing) {
            s_room_focus = FOC_CHAT; s_room_engaged = 1; typing = 1;
            s_frame_text[0] = '\0';
        } else if (typing) {
            /* bound keys are letters here; only a controller's circle/cross leaves */
            if ((btn & BTN_PAD) && (btn & (BTN_CIRCLE | BTN_CROSS))) {
                s_room_engaged = 0;
                play_ui_sfx("sfx_cancel.wav");
            }
            btn = 0;
        } else if (s_room_engaged) {
            if (btn & (BTN_CIRCLE | BTN_CROSS)) {
                if (s_room_focus == FOC_PROFILE) profile_save();
                s_room_engaged = 0;
                play_ui_sfx("sfx_cancel.wav");
                btn = 0;
            }
        } else {
            act = (btn & BTN_CIRCLE) || key_pressed(VK_RETURN);
            s_frame_text[0] = '\0'; /* letters typed while not chatting are dropped */
            /* Grid: [own card | READY] [SONG | MODE | MUTE] [CHAT]; the guest card is on the right. */
            int f = s_room_focus;
            int own_left = st->is_host;
            if (key_pressed(VK_UP) || (pad & 0x0001)) {
                if (f == FOC_CHAT) f = FOC_SONG;
                else if (f == FOC_SONG) f = own_left ? FOC_PROFILE : FOC_READY;
                else if (f == FOC_MODE) f = FOC_READY;
                else if (f == FOC_MUTE) f = own_left ? FOC_READY : FOC_PROFILE;
            }
            if (key_pressed(VK_DOWN) || (pad & 0x0002)) {
                if (f == FOC_PROFILE) f = own_left ? FOC_SONG : FOC_MUTE;
                else if (f == FOC_READY) f = FOC_MODE;
                else if (f == FOC_SONG || f == FOC_MODE || f == FOC_MUTE) f = FOC_CHAT;
            }
            int lr = (key_pressed(VK_RIGHT) || (pad & 0x0008)) - (key_pressed(VK_LEFT) || (pad & 0x0004));
            if (lr) {
                if (f == FOC_PROFILE || f == FOC_READY) {
                    int left = own_left ? FOC_PROFILE : FOC_READY;
                    f = lr > 0 ? (left == FOC_PROFILE ? FOC_READY : FOC_PROFILE) : left;
                } else if (f >= FOC_SONG && f <= FOC_MUTE) {
                    f += lr;
                    if (f < FOC_SONG) f = FOC_SONG;
                    if (f > FOC_MUTE) f = FOC_MUTE;
                }
            }
            if (f != s_room_focus) { s_room_focus = f; play_ui_sfx("sfx_cursor.wav"); }
            if (act) {
                if (s_room_focus == FOC_READY) {
                    s_frame_vk[st->is_host ? VK_F6 : VK_F5] = 1;
                } else if (s_room_focus == FOC_MODE) {
                    bgm_mode_clicks++;
                } else if (s_room_focus == FOC_MUTE) {
                    bgm_mute_clicks++;
                } else {
                    s_room_engaged = 1;
                    play_ui_sfx("sfx_confirm.wav");
                }
            }
        }
        if (s_room_engaged && s_room_focus == FOC_SONG) {
            s_frame_bgm_step += key_pressed(VK_RIGHT) - key_pressed(VK_LEFT) +
                                ((pad & 0x0008) ? 1 : 0) - ((pad & 0x0004) ? 1 : 0);
        } else if (s_room_engaged && s_room_focus == FOC_PROFILE) {
            int dc = (key_pressed(VK_RIGHT) || (pad & 0x0008)) - (key_pressed(VK_LEFT) || (pad & 0x0004));
            int dp = (key_pressed(VK_DOWN) || (pad & 0x0002)) - (key_pressed(VK_UP) || (pad & 0x0001));
            if (dc) s_avatar_char = (s_avatar_char + BAG2_CLIP_CHARS + dc) % BAG2_CLIP_CHARS;
            if (dp) s_avatar_pose = (s_avatar_pose + BAG2_CLIP_POSES + dp) % BAG2_CLIP_POSES;
            if (dc || dp) play_ui_sfx("sfx_cursor.wav");
        }
        if (key_pressed(VK_F4) || (pad & 0x0300)) {
            cycle_avatar();
        } else if (st->is_host && key_pressed(VK_F7) && st->guest_name[0]) {
            bag2jp_lobby_kick_guest();
            play_ui_sfx("sfx_cancel.wav");
            show_banner("GUEST KICKED");
        } else if (st->is_host && (key_pressed(VK_F6) || (pad & 0x0010))) {
            if (!st->guest_name[0] || !st->guest_ready) {
                play_ui_sfx("sfx_error.wav");
                show_banner("GUEST IS NOT READY!");
            }
            bag2jp_lobby_start_match();
        } else if (!st->is_host && (key_pressed(VK_F5) || (pad & 0x0010))) {
            s_local_ready = !s_local_ready;
            bag2jp_lobby_set_ready(s_local_ready);
        } else {
            /* Host and guest both pick the room song; the host's state is shared. */
            int step = s_frame_bgm_step; /* clicks, or arrows while the selector is engaged */
            if (step && s_bgm_count > 0) {
                int i = bgm_index(st->bgm);
                i = ((i + step) % s_bgm_count + s_bgm_count) % s_bgm_count;
                bag2jp_lobby_set_bgm(s_bgm_keys[i]);
                play_ui_sfx("sfx_cursor.wav");
            }
            if ((bgm_mode_clicks + key_pressed(VK_F3)) & 1) {
                bag2jp_lobby_set_bgm_shuffle(!st->bgm_shuffle);
                play_ui_sfx("sfx_cursor.wav");
            }
            if ((bgm_mute_clicks + key_pressed(VK_F8)) & 1) {
                s_bgm_mute = !s_bgm_mute; /* this player only */
                play_ui_sfx("sfx_cursor.wav");
            }
            if (typing) poll_text_input(s_chat_input, &s_chat_len, (int)sizeof(s_chat_input) - 1, 0);
            int sc = s_frame_wheel * 3;
            /* Drag down reveals older lines, like grabbing the page. */
            float drag = s_sink_drag;
            s_sink_drag = 0.0f;
            float lh_px = (float)(s_chat_lh > 0 ? s_chat_lh : 1);
            if (s_chat_dragging == 2) /* thumb follows the pointer: down = newer */
                s_drag_rest -= drag * 960.0f /* LOBBY_CH */ * (float)s_chat_total /
                               (lh_px * (float)(s_chat_hist_rows > 0 ? s_chat_hist_rows : 1));
            else
                s_drag_rest += drag * 960.0f /* LOBBY_CH */ / lh_px;
            int dl = (int)s_drag_rest;
            s_drag_rest -= (float)dl;
            if (!s_chat_dragging) s_drag_rest = 0.0f;
            sc += dl;
            if (key_pressed(VK_UP)) sc += 1;
            if (key_pressed(VK_DOWN)) sc -= 1;
            if (key_pressed(VK_PRIOR)) sc += 4;
            if (key_pressed(VK_NEXT)) sc -= 4;
            s_chat_scroll += sc; /* clamped while drawing */
            if (s_chat_scroll < 0) s_chat_scroll = 0;
            if (typing && key_pressed(VK_RETURN) && s_chat_len > 0) {
                bag2jp_lobby_send_chat(s_chat_input);
                s_chat_len = 0;
                s_chat_input[0] = '\0';
                s_chat_scroll = 0;
            }
        }
    }
#endif
}

#ifdef _WIN32
/* Compact 5x7 uppercase/ASCII pixel-art font for PS1 UI rendering via glScissor+glClear */
static const uint8_t* glyph_5x7(char c) {
    static const uint8_t g_sp[7] = {0,0,0,0,0,0,0};
    static const uint8_t g_ex[7] = {4,4,4,4,4,0,4};
    static const uint8_t g_ha[7] = {10,31,10,10,31,10,0};
    static const uint8_t g_ap[7] = {4,4,0,0,0,0,0};
    static const uint8_t g_lp[7] = {2,4,8,8,8,4,2};
    static const uint8_t g_rp[7] = {8,4,2,2,2,4,8};
    static const uint8_t g_mi[7] = {0,0,0,31,0,0,0};
    static const uint8_t g_dt[7] = {0,0,0,0,0,4,4};
    static const uint8_t g_sl[7] = {1,2,2,4,8,8,16};
    static const uint8_t g_cl[7] = {0,4,4,0,4,4,0};
    static const uint8_t g_gt[7] = {16,8,4,2,4,8,16};
    static const uint8_t g_qm[7] = {14,17,2,4,4,0,4};
    static const uint8_t g_lb[7] = {14,8,8,8,8,8,14};
    static const uint8_t g_rb[7] = {14,2,2,2,2,2,14};
    static const uint8_t g_us[7] = {0,0,0,0,0,0,31};
    static const uint8_t g_num[10][7] = {
        {14,17,19,21,25,17,14}, {4,12,4,4,4,4,14},     {14,17,1,6,8,16,31},
        {30,1,1,14,1,1,30},     {2,6,10,18,31,2,2},    {31,16,30,1,1,17,14},
        {14,16,30,17,17,17,14}, {31,1,2,4,8,8,8},      {14,17,17,14,17,17,14},
        {14,17,17,15,1,2,12}
    };
    static const uint8_t g_alp[26][7] = {
        {14,17,17,31,17,17,17}, {30,17,17,30,17,17,30}, {14,17,16,16,16,17,14},
        {28,18,17,17,17,18,28}, {31,16,16,30,16,16,31}, {31,16,16,30,16,16,16},
        {14,17,16,23,17,17,14}, {17,17,17,31,17,17,17}, {14,4,4,4,4,4,14},
        {7,2,2,2,18,18,12},     {17,18,20,24,20,18,17}, {16,16,16,16,16,16,31},
        {17,27,21,21,17,17,17}, {17,25,21,19,17,17,17}, {14,17,17,17,17,17,14},
        {30,17,17,30,16,16,16}, {14,17,17,17,21,18,13}, {30,17,17,30,20,18,17},
        {15,16,16,14,1,1,30},   {31,4,4,4,4,4,4},       {17,17,17,17,17,17,14},
        {17,17,17,17,17,10,4},  {17,17,17,21,21,27,17}, {17,17,10,4,10,17,17},
        {17,17,10,4,4,4,4},     {31,1,2,4,8,16,31}
    };
    /* Lowercase keeps rows 0-1 free (except ascenders) so accents fit above. */
    static const uint8_t g_low[26][7] = {
        {0,0,14,1,15,17,15},    {16,16,22,25,17,17,30}, {0,0,14,16,16,17,14},
        {1,1,13,19,17,17,15},   {0,0,14,17,31,16,14},   {6,9,8,28,8,8,8},
        {0,15,17,17,15,1,14},   {16,16,22,25,17,17,17}, {4,0,12,4,4,4,14},
        {2,0,6,2,2,18,12},      {16,16,18,20,24,20,18}, {12,4,4,4,4,4,14},
        {0,0,26,21,21,17,17},   {0,0,22,25,17,17,17},   {0,0,14,17,17,17,14},
        {0,0,30,17,30,16,16},   {0,0,13,19,15,1,1},     {0,0,22,25,16,16,16},
        {0,0,14,16,14,1,30},    {8,8,28,8,8,9,6},       {0,0,17,17,17,19,13},
        {0,0,17,17,17,10,4},    {0,0,17,17,21,21,10},   {0,0,17,10,4,10,17},
        {0,0,17,17,15,1,14},    {0,0,31,2,4,8,31}
    };
    static const uint8_t g_qt[7] = {10,10,0,0,0,0,0};
    static const uint8_t g_dl[7] = {4,15,20,14,5,30,4};
    static const uint8_t g_pc[7] = {24,25,2,4,8,19,3};
    static const uint8_t g_am[7] = {12,18,20,8,21,18,13};
    static const uint8_t g_st[7] = {0,4,21,14,21,4,0};
    static const uint8_t g_pl[7] = {0,4,4,31,4,4,0};
    static const uint8_t g_cm[7] = {0,0,0,0,12,4,8};
    static const uint8_t g_sc[7] = {0,12,12,0,12,4,8};
    static const uint8_t g_lt[7] = {2,4,8,16,8,4,2};
    static const uint8_t g_eq[7] = {0,0,31,0,31,0,0};
    static const uint8_t g_at[7] = {14,17,1,13,21,21,14};
    static const uint8_t g_bs[7] = {16,8,8,4,2,2,1};
    static const uint8_t g_ca[7] = {4,10,17,0,0,0,0};
    static const uint8_t g_bq[7] = {8,4,0,0,0,0,0};
    static const uint8_t g_lc[7] = {2,4,4,8,4,4,2};
    static const uint8_t g_vb[7] = {4,4,4,4,4,4,4};
    static const uint8_t g_rc[7] = {8,4,4,2,4,4,8};
    static const uint8_t g_ti[7] = {0,0,8,21,2,0,0};
    unsigned char uc = (unsigned char)c;
    if (uc >= '0' && uc <= '9') return g_num[uc - '0'];
    if (uc >= 'A' && uc <= 'Z') return g_alp[uc - 'A'];
    if (uc >= 'a' && uc <= 'z') return g_low[uc - 'a'];
    switch (uc) {
        case ' ': return g_sp;
        case '!': return g_ex; case '#': return g_ha; case '\'': return g_ap;
        case '(': return g_lp; case ')': return g_rp; case '-': return g_mi;
        case '.': return g_dt; case '/': return g_sl; case ':': return g_cl;
        case '>': return g_gt; case '?': return g_qm; case '[': return g_lb;
        case ']': return g_rb; case '_': return g_us; case '"': return g_qt;
        case '$': return g_dl; case '%': return g_pc; case '&': return g_am;
        case '*': return g_st; case '+': return g_pl; case ',': return g_cm;
        case ';': return g_sc; case '<': return g_lt; case '=': return g_eq;
        case '@': return g_at; case '\\': return g_bs; case '^': return g_ca;
        case '`': return g_bq; case '{': return g_lc; case '|': return g_vb;
        case '}': return g_rc; case '~': return g_ti; default: return g_qm;
    }
}

/* Decode one UTF-8 code point and advance; invalid bytes yield '?'. */
static uint32_t utf8_next(const char** pp) {
    const unsigned char* p = (const unsigned char*)*pp;
    uint32_t cp = *p;
    int n = 0;
    if (cp >= 0xF0 && cp < 0xF8) { cp &= 0x07; n = 3; }
    else if (cp >= 0xF8) { *pp += 1; return '?'; }
    else if (cp >= 0xE0) { cp &= 0x0F; n = 2; }
    else if (cp >= 0xC0) { cp &= 0x1F; n = 1; }
    else if (cp >= 0x80) { *pp += 1; return '?'; }
    p++;
    for (int i = 0; i < n; ++i) {
        if ((*p & 0xC0) != 0x80) { *pp = (const char*)p; return '?'; }
        cp = (cp << 6) | (*p++ & 0x3F);
    }
    *pp = (const char*)p;
    return cp;
}

enum { ACC_NONE, ACC_ACUTE, ACC_GRAVE, ACC_CIRC, ACC_DIAER, ACC_TILDE };

/* Map a code point to a base glyph plus an optional 2-row accent. */
static const uint8_t* glyph_cp(uint32_t cp, int* accent) {
    static const uint8_t g_dli[7] = {0,0,12,4,4,4,14};   /* dotless i */
    static const uint8_t g_ccl[7] = {0,0,14,16,17,14,4}; /* c cedilla */
    static const uint8_t g_Ccl[7] = {14,17,16,16,17,14,4};
    static const uint8_t g_iex[7] = {4,0,4,4,4,4,4};
    static const uint8_t g_iqm[7] = {4,0,4,4,8,17,14};
    static const uint8_t g_deg[7] = {12,18,12,0,0,0,0};
    static const uint8_t g_ord[7] = {14,1,15,17,15,0,31};
    static const uint8_t g_eur[7] = {7,8,30,8,30,8,7};
    static const uint8_t g_ssz[7] = {12,18,18,22,17,17,22};
    static const uint8_t g_lgq[7] = {0,5,10,20,10,5,0};
    static const uint8_t g_rgq[7] = {0,20,10,5,10,20,0};
    /* Latin-1 letters U+00C0..U+00FF: base ASCII letter and accent. */
    static const char lat_base[64] =
        "AAAAAA?CEEEEIIII?NOOOOO?OUUUUY??aaaaaa?ceeeeiiii?nooooo?ouuuuy?y";
    static const uint8_t lat_acc[64] = {
        2,1,3,5,4,0,0,0, 2,1,3,4,2,1,3,4, 0,5,2,1,3,5,4,0, 0,2,1,3,4,1,0,0,
        2,1,3,5,4,0,0,0, 2,1,3,4,2,1,3,4, 0,5,2,1,3,5,4,0, 0,2,1,3,4,1,0,4 };
    *accent = ACC_NONE;
    if (cp < 0x80) return glyph_5x7((char)cp);
    switch (cp) {
        case 0xA1: return g_iex; case 0xBF: return g_iqm;
        case 0xB0: case 0xBA: return g_deg; case 0xAA: return g_ord;
        case 0x20AC: return g_eur; case 0xDF: return g_ssz;
        case 0xAB: return g_lgq; case 0xBB: return g_rgq;
        case 0xC7: return g_Ccl; case 0xE7: return g_ccl;
        case 0x2018: case 0x2019: return glyph_5x7('\'');
        case 0x201C: case 0x201D: return glyph_5x7('"');
        case 0x2013: case 0x2014: return glyph_5x7('-');
        default: break;
    }
    if (cp >= 0xC0 && cp <= 0xFF && lat_base[cp - 0xC0] != '?') {
        char b = lat_base[cp - 0xC0];
        *accent = lat_acc[cp - 0xC0];
        if (b == 'i' && *accent) return g_dli;
        return glyph_5x7(b);
    }
    return glyph_5x7('?');
}

static const uint8_t* accent_rows(int accent) {
    static const uint8_t a[6][2] = {
        {0,0}, {2,4}, {8,4}, {4,10}, {10,0}, {13,22}
    };
    return (accent > 0 && accent < 6) ? a[accent] : NULL;
}

static int utf8_cp_count(const char* s) {
    int n = 0;
    while (s && *s) { (void)utf8_next(&s); ++n; }
    return n;
}

typedef struct {
    int ox, oy, cw, ch; /* 4:3 PS1 canvas in window pixels */
} Ps1Canvas;

#define LOBBY_CW 1280
#define LOBBY_CH 960
static uint32_t* s_lobby_canvas = NULL;

static uint32_t lobby_rgb(float r, float g, float b) {
    int ri = (int)(r * 255.0f + 0.5f); if (ri < 0) ri = 0; if (ri > 255) ri = 255;
    int gi = (int)(g * 255.0f + 0.5f); if (gi < 0) gi = 0; if (gi > 255) gi = 255;
    int bi = (int)(b * 255.0f + 0.5f); if (bi < 0) bi = 0; if (bi > 255) bi = 255;
    return 0xFF000000u | ((uint32_t)ri << 16) | ((uint32_t)gi << 8) | (uint32_t)bi;
}

static void fill_px(int x, int y_top, int w, int h, int win_h, float r, float g, float b) {
    (void)win_h;
    if (!s_lobby_canvas || w <= 0 || h <= 0) return;
    int x0 = x < 0 ? 0 : x, y0 = y_top < 0 ? 0 : y_top;
    int x1 = x + w > LOBBY_CW ? LOBBY_CW : x + w;
    int y1 = y_top + h > LOBBY_CH ? LOBBY_CH : y_top + h;
    const uint32_t col = lobby_rgb(r, g, b);
    for (int y = y0; y < y1; ++y) {
        uint32_t* row = s_lobby_canvas + y * LOBBY_CW;
        for (int i = x0; i < x1; ++i) row[i] = col;
    }
}

static void fill_c(const Ps1Canvas* c, int win_h, float nx, float ny, float nw, float nh,
                   float r, float g, float b) {
    int x = c->ox + (int)(nx * c->cw);
    int y = c->oy + (int)(ny * c->ch);
    int w = (int)(nw * c->cw);
    int h = (int)(nh * c->ch);
    fill_px(x, y, w, h, win_h, r, g, b);
}

static void draw_box_c(const Ps1Canvas* c, int win_h, float nx, float ny, float nw, float nh,
                       int border_px, float r, float g, float b, float br, float bg, float bb) {
    int x = c->ox + (int)(nx * c->cw);
    int y = c->oy + (int)(ny * c->ch);
    int w = (int)(nw * c->cw);
    int h = (int)(nh * c->ch);
    fill_px(x, y, w, h, win_h, br, bg, bb);
    fill_px(x + border_px, y + border_px, w - 2 * border_px, h - 2 * border_px, win_h, r, g, b);
}

static void draw_text_px(int x, int y_top, int scale, int win_h, const char* text,
                         float r, float g, float b, int outline, float or_, float og, float ob) {
    if (!text) return;
    int cx = x;
    for (const char* p = text; *p; ) {
        int accent = ACC_NONE;
        const uint8_t* base = glyph_cp(utf8_next(&p), &accent);
        /* rows[0..1] sit above the cell (uppercase accents); rows[2..8] are the 5x7 glyph. */
        uint8_t rows[9] = {0};
        memcpy(rows + 2, base, 7);
        const uint8_t* acc = accent_rows(accent);
        if (acc) {
            int at = (base[0] == 0 && base[1] == 0) ? 2 : 0; /* lowercase: inside the cell */
            rows[at] |= acc[0];
            rows[at + 1] |= acc[1];
        }
        int y0 = y_top - 2 * scale;
        if (outline) {
            for (int ry = 0; ry < 9; ++ry) {
                for (int rx = 0; rx < 5; ++rx) {
                    if (rows[ry] & (1 << (4 - rx))) {
                        fill_px(cx + rx * scale - 1, y0 + ry * scale - 1, scale + 2, scale + 2, win_h, or_, og, ob);
                    }
                }
            }
        }
        for (int ry = 0; ry < 9; ++ry) {
            for (int rx = 0; rx < 5; ++rx) {
                if (rows[ry] & (1 << (4 - rx))) {
                    fill_px(cx + rx * scale, y0 + ry * scale, scale, scale, win_h, r, g, b);
                }
            }
        }
        cx += 6 * scale;
    }
}

static void draw_text_c(const Ps1Canvas* c, int win_h, float nx, float ny, int scale,
                        const char* text, float r, float g, float b, int outline, float or_, float og, float ob) {
    int x = c->ox + (int)(nx * c->cw);
    int y = c->oy + (int)(ny * c->ch);
    draw_text_px(x, y, scale, win_h, text, r, g, b, outline, or_, og, ob);
}

static void lobby_line(int x0, int y0, int x1, int y1, uint32_t col) {
    int dx = abs(x1 - x0), dy = abs(y1 - y0), n = dx > dy ? dx : dy;
    if (n <= 0 || !s_lobby_canvas) return;
    for (int i = 0; i <= n; ++i) {
        int x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n;
        for (int oy = -1; oy <= 1; ++oy)
            for (int ox = -1; ox <= 1; ++ox) {
                int px = x + ox, py = y + oy;
                if (px >= 0 && px < LOBBY_CW && py >= 0 && py < LOBBY_CH)
                    s_lobby_canvas[py * LOBBY_CW + px] = col;
            }
    }
}

static void lobby_btn_icon(char code, int cx, int cy, int R) {
    if (!s_lobby_canvas || R < 4) return;
    int r2o = (R + 1) * (R + 1), r2i = R * R;
    for (int dy = -(R + 1); dy <= R + 1; ++dy) {
        int py = cy + dy; if (py < 0 || py >= LOBBY_CH) continue;
        for (int dx = -(R + 1); dx <= R + 1; ++dx) {
            int px = cx + dx; if (px < 0 || px >= LOBBY_CW) continue;
            int d2 = dx * dx + dy * dy;
            if (d2 <= r2i) s_lobby_canvas[py * LOBBY_CW + px] = 0xFF2E3036u;
            else if (d2 <= r2o) s_lobby_canvas[py * LOBBY_CW + px] = 0xFF586070u;
        }
    }
    int ir = R * 68 / 100;
    if (code == 'O') {
        int ro = ir * ir, ri = (ir - 2) * (ir - 2);
        for (int dy = -ir; dy <= ir; ++dy)
            for (int dx = -ir; dx <= ir; ++dx) {
                int d2 = dx * dx + dy * dy;
                if (d2 <= ro && d2 >= ri && cy + dy >= 0 && cy + dy < LOBBY_CH && cx + dx >= 0 && cx + dx < LOBBY_CW)
                    s_lobby_canvas[(cy + dy) * LOBBY_CW + cx + dx] = 0xFFE84860u;
            }
    } else if (code == 'X') {
        int d = ir * 70 / 100;
        lobby_line(cx - d, cy - d, cx + d, cy + d, 0xFF8898F8u);
        lobby_line(cx + d, cy - d, cx - d, cy + d, 0xFF8898F8u);
    } else if (code == 'T') {
        int ax = cx, ay = cy - ir, bx = cx - ir * 85 / 100, by = cy + ir * 65 / 100, cx2 = cx + ir * 85 / 100;
        lobby_line(ax, ay, bx, by, 0xFF30D898u);
        lobby_line(bx, by, cx2, by, 0xFF30D898u);
        lobby_line(cx2, by, ax, ay, 0xFF30D898u);
    } else if (code == 'S') {
        int d = ir * 68 / 100;
        lobby_line(cx - d, cy - d, cx + d, cy - d, 0xFFE878C0u);
        lobby_line(cx + d, cy - d, cx + d, cy + d, 0xFFE878C0u);
        lobby_line(cx + d, cy + d, cx - d, cy + d, 0xFFE878C0u);
        lobby_line(cx - d, cy + d, cx - d, cy - d, 0xFFE878C0u);
    }
}

/* Keyboard hints: each key is drawn as a small beveled keycap instead of a bare
 * letter. `{O}`/`{X}`/`{S}`/`{T}` keep the controller icons on pad and become the
 * key bound in keybinds.ini (or its keyboard equivalent) otherwise; `[LABEL]` is
 * always a keycap. */
static const char* hint_key_label(char code, char* buf, size_t n) {
    if (s_mode == UI_LOBBY || s_mode == UI_PROFILE) {
        if (code == 'S') return "C";
        if (code == 'T') return "R";
        if (code == 'X') return "ENTER";
        if (code == 'O') return "ESC";
        return NULL;
    }
    if (code == 'X') return "ESC"; /* cross leaves the room */
    if (code == 'S') return "C";
    if (code == 'T') return "R";
    if (code == 'O') {
        const char* kn = SDL_GetKeyName(s_key_circle);
        snprintf(buf, n, "%.12s", kn && kn[0] ? kn : "?");
        return buf;
    }
    return NULL;
}

static int keycap_px_w(int scale, const char* label) {
    int w = utf8_cp_count(label) * 6 * scale + 8;
    int minw = 10 * scale;
    return w < minw ? minw : w;
}

/* Keycap: dark beveled body with a lighter face and a white legend. */
static void draw_keycap(int x, int y_top, int scale, const char* label) {
    int w = keycap_px_w(scale, label);
    int h = 9 * scale + 2;
    int top = y_top - scale;
    int tw = utf8_cp_count(label) * 6 * scale;
    fill_px(x + 1, top + h - 2, w - 2, 2, 0, 0.14f, 0.16f, 0.20f);  /* bottom shadow */
    fill_px(x, top, w, h - 2, 0, 0.16f, 0.18f, 0.22f);              /* dark border */
    fill_px(x + 2, top + 2, w - 4, h - 6, 0, 0.36f, 0.40f, 0.47f);  /* face */
    fill_px(x + 2, top + 2, w - 4, 1, 0, 0.62f, 0.66f, 0.74f);      /* top highlight */
    fill_px(x + 2, top + h - 5, w - 4, 1, 0, 0.24f, 0.27f, 0.32f);  /* bottom shade */
    draw_text_px(x + (w - tw) / 2, y_top, scale, 0, label, 0.98f, 0.99f, 1.0f, 0, 0, 0, 0);
}

static int hint_px_w(int scale, const char* text) {
    int w = 0, R = scale * 4 + 1;
    char lbl[16];
    for (const char* p = text; *p; ) {
        if (p[0] == '{' && p[1] && p[2] == '}') {
            const char* lab = s_last_input_pad ? NULL : hint_key_label(p[1], lbl, sizeof(lbl));
            w += lab ? keycap_px_w(scale, lab) + scale * 2 : R * 2 + scale * 2;
            p += 3;
        } else if (p[0] == '[') {
            int i = 1;
            while (p[i] && p[i] != ']' && i < 15) ++i;
            if (p[i] == ']') {
                snprintf(lbl, sizeof(lbl), "%.*s", i - 1, p + 1);
                w += keycap_px_w(scale, lbl) + scale * 2;
                p += i + 1;
            } else { w += 6 * scale; ++p; }
        } else { w += 6 * scale; ++p; }
    }
    return w;
}

/* Split UTF-8 text into lines of at most `cols` glyphs, breaking at the last
 * space when possible. Returns the line count (capped at max). */
static int chat_wrap(const char* s, int cols, const char** starts, int* lens, int max) {
    int n = 0;
    if (cols < 1) cols = 1;
    while (*s && n < max) {
        const char* p = s;
        const char* brk = NULL;
        int count = 0;
        while (*p && count < cols) {
            if (*p == ' ') brk = p;
            (void)utf8_next(&p);
            ++count;
        }
        const char* end = p;
        if (*p && *p != ' ' && brk && brk > s) end = brk; /* word would split */
        starts[n] = s;
        lens[n] = (int)(end - s);
        ++n;
        s = end;
        while (*s == ' ') ++s;
    }
    return n;
}

#define CHAT_MAX_LINES 512
#define CHAT_INPUT_ROWS 4

/* Room song selector: "<  NOW PLAYING: title  >", changed with Left/Right or a click. */
static void draw_bgm_bar(const Ps1Canvas* c, int win_h, const LobbyClientState* st, int scale) {
    draw_box_c(c, win_h, 0.08f, BGM_BAR_Y, 0.84f, BGM_BAR_H, 2, 0.10f, 0.08f, 0.20f, 0.86f, 0.90f, 0.96f);
    int x_l = c->ox + (int)(0.08f * c->cw), x_r = x_l + (int)(0.84f * c->cw);
    int y = c->oy + (int)((BGM_BAR_Y + BGM_BAR_H * 0.5f) * c->ch) - (7 * scale) / 2;
    draw_text_px(x_l + 4 * scale, y, scale, win_h, "<", 1.0f, 0.86f, 0.30f, 0, 0, 0, 0);
    /* Mode and mute buttons own the right end; '>' sits just before them. */
    int bx_mode = c->ox + (int)(BGM_BTN_MODE_X * c->cw), bx_mute = c->ox + (int)(BGM_BTN_MUTE_X * c->cw);
    int bw = (int)(BGM_BTN_W * c->cw) - 4;
    float by = BGM_BAR_Y + 0.006f, bh = BGM_BAR_H - 0.012f;
    draw_box_c(c, win_h, BGM_BTN_MODE_X, by, BGM_BTN_W - 0.006f, bh, 1,
               st->bgm_shuffle ? 0.20f : 0.16f, st->bgm_shuffle ? 0.42f : 0.14f, st->bgm_shuffle ? 0.30f : 0.30f,
               0.86f, 0.90f, 0.96f);
    draw_box_c(c, win_h, BGM_BTN_MUTE_X, by, BGM_BTN_W - 0.006f, bh, 1,
               s_bgm_mute ? 0.50f : 0.16f, s_bgm_mute ? 0.14f : 0.14f, s_bgm_mute ? 0.14f : 0.30f,
               0.86f, 0.90f, 0.96f);
    const char* mode_lbl = st->bgm_shuffle ? "SHUFFLE" : "REPEAT";
    const char* mute_lbl = s_bgm_mute ? "MUTED" : "SOUND";
    draw_text_px(bx_mode + (bw - (int)strlen(mode_lbl) * 6 * scale) / 2, y, scale, win_h, mode_lbl, 1, 1, 1, 0, 0, 0, 0);
    draw_text_px(bx_mute + (bw - (int)strlen(mute_lbl) * 6 * scale) / 2, y, scale, win_h, mute_lbl, 1, 1, 1, 0, 0, 0, 0);
    x_r = bx_mode - 2 * scale;
    draw_text_px(x_r - 10 * scale, y, scale, win_h, ">", 1.0f, 0.86f, 0.30f, 0, 0, 0, 0);
    char title[96], text[128];
    int i = bgm_index(st->bgm);
    if (i < 0) snprintf(text, sizeof text, "NO CD SONGS (music_cd)");
    else { bgm_title(s_bgm_keys[i], title, sizeof title); snprintf(text, sizeof text, "%d/%d  %s", i + 1, s_bgm_count, title); }
    int max_cps = ((x_r - x_l) / (6 * scale)) - 6;
    int nb = 0, ncp = 0; /* trim by code points, never split UTF-8 */
    while (text[nb] && ncp < max_cps) {
        nb++;
        while (((unsigned char)text[nb] & 0xC0) == 0x80) nb++;
        ncp++;
    }
    text[nb] = '\0';
    int w = ncp * 6 * scale;
    draw_text_px((x_l + x_r - w) / 2, y, scale, win_h, text, 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
}

/* Room chat: scrollable wrapped history above an input box that grows upward. */
static void draw_room_chat(const Ps1Canvas* c, int win_h, const LobbyClientState* st, int scale) {
    static const char* starts[CHAT_MAX_LINES];
    static int lens[CHAT_MAX_LINES];
    static unsigned char own[CHAT_MAX_LINES];
    static short name_of[CHAT_MAX_LINES]; /* message index whose name starts this line, or -1 */
    static char fmt[LOBBY_MAX_CHAT][260];
    const char* in_starts[64];
    int in_lens[64];
    char line[260];

    draw_box_c(c, win_h, 0.08f, CHAT_BOX_Y, 0.84f, CHAT_BOX_H, 2, 0.07f, 0.12f, 0.22f, 0.86f, 0.90f, 0.96f);
    int pad = 3 * scale;
    int x0 = c->ox + (int)(0.08f * c->cw) + pad + 2;
    int top = c->oy + (int)(CHAT_BOX_Y * c->ch) + pad + 2 * scale; /* room for accents */
    int bottom = c->oy + (int)((CHAT_BOX_Y + CHAT_BOX_H) * c->ch) - pad;
    int lh = 9 * scale + 1;
    s_chat_lh = lh;
    int cols = ((int)(0.84f * c->cw) - 2 * pad - 4) / (6 * scale) - 2; /* 2 cols: scrollbar */
    /* Fixed name column (PLAYER_NAME_MAX_CPS + ": ") so every message wraps to the same width. */
#define CHAT_NAME_COLS PLAYER_NAME_MAX_CPS
    int tcols = cols - (CHAT_NAME_COLS + 2);
    if (tcols < 8) tcols = 8;
    int rows = (bottom - top) / lh;
    if (rows < 2) rows = 2;

    char inp[sizeof(s_chat_input) + 8];
    snprintf(inp, sizeof(inp), "> %s_", s_chat_input);
    int in_n = chat_wrap(inp, cols, in_starts, in_lens, 64);
    int in_rows = in_n < 1 ? 1 : in_n > CHAT_INPUT_ROWS ? CHAT_INPUT_ROWS : in_n;
    if (in_rows > rows - 1) in_rows = rows - 1;
    int hist_rows = rows - in_rows;

    int total = 0;
    /* Sender colors: host = 1P yellow, guest = 2P blue, anyone else by name hash. */
    static const float pal[6][3] = {
        {0.98f, 0.86f, 0.30f}, {0.45f, 0.82f, 1.00f}, {0.60f, 0.95f, 0.55f},
        {1.00f, 0.60f, 0.75f}, {0.80f, 0.68f, 1.00f}, {1.00f, 0.68f, 0.40f},
    };
    for (int i = 0; i < st->chat_count && total < CHAT_MAX_LINES; ++i) {
        const LobbyChatMsg* m = &st->chat[i];
        /* Consecutive messages from one sender show the name only once. */
        int same = i > 0 && strcmp(st->chat[i - 1].sender, m->sender) == 0;
        snprintf(fmt[i], sizeof(fmt[i]), "%s", m->text);
        int ci;
        if (st->host_name[0] && strcmp(m->sender, st->host_name) == 0) ci = 0;
        else if (st->guest_name[0] && strcmp(m->sender, st->guest_name) == 0) ci = 1;
        else {
            unsigned hsh = 5381;
            for (const char* p = m->sender; *p; ++p) hsh = hsh * 33u + (unsigned char)*p;
            ci = 2 + (int)(hsh % 4u);
        }
        int k = chat_wrap(fmt[i], tcols, starts + total, lens + total, CHAT_MAX_LINES - total);
        if (k < 1 && total < CHAT_MAX_LINES) { starts[total] = fmt[i]; lens[total] = 0; k = 1; }
        for (int j = 0; j < k; ++j) {
            own[total + j] = (unsigned char)ci;
            name_of[total + j] = (j == 0 && !same) ? (short)i : (short)-1;
        }
        total += k;
    }
    int max_scroll = total > hist_rows ? total - hist_rows : 0;
    if (s_chat_scroll > max_scroll) s_chat_scroll = max_scroll;
    int first = total - hist_rows - s_chat_scroll;
    for (int r = 0; r < hist_rows; ++r) {
        int li = first + r;
        if (li < 0 || li >= total) continue;
        float lr = pal[own[li]][0], lg = pal[own[li]][1], lb = pal[own[li]][2];
        if (name_of[li] >= 0) { /* name column: first line of a sender's run only */
            const char* nm = st->chat[name_of[li]].sender;
            int nb = 0, cps = 0;
            while (nm[nb] && cps < CHAT_NAME_COLS) {
                ++cps;
                do { ++nb; } while (((unsigned char)nm[nb] & 0xC0) == 0x80);
            }
            snprintf(line, sizeof(line), "%.*s", nb, nm);
            /* Right-align the name against the ':' so it sits next to the text. */
            draw_text_px(x0 + (CHAT_NAME_COLS - cps) * 6 * scale, top + r * lh, scale, win_h,
                         line, lr, lg, lb, 0, 0, 0, 0);
            draw_text_px(x0 + CHAT_NAME_COLS * 6 * scale, top + r * lh, scale, win_h, ":",
                         0.55f, 0.60f, 0.70f, 0, 0, 0, 0);
        }
        snprintf(line, sizeof(line), "%.*s", lens[li], starts[li]);
        draw_text_px(x0 + (CHAT_NAME_COLS + 2) * 6 * scale, top + r * lh, scale, win_h, line,
                     0.92f, 0.94f, 0.97f, 0, 0, 0, 0);
    }
    /* Scrollbar in the reserved right columns: track plus a thumb sized to the
     * visible share of the history (drag it, or drag the text itself). */
    {
        int bw = 4 * scale, bx = x0 + cols * 6 * scale + 2 * scale;
        int by = top - scale, bh = hist_rows * lh;
        fill_px(bx, by, bw, bh, win_h, 0.16f, 0.22f, 0.32f);
        int th = total > hist_rows ? bh * hist_rows / total : bh;
        if (th < 6 * scale) th = 6 * scale;
        int ty = max_scroll > 0 ? by + (bh - th) * (max_scroll - s_chat_scroll) / max_scroll : by;
        int hot = s_chat_dragging == 2;
        fill_px(bx, ty, bw, th, win_h, hot ? 0.98f : 0.70f, hot ? 0.86f : 0.78f, hot ? 0.30f : 0.90f);
        s_chat_total = total;
        s_chat_hist_rows = hist_rows;
        s_chat_bar_nx = (float)(bx - c->ox - 2 * scale) / (float)c->cw;
    }

    int in_top = top + hist_rows * lh;
    fill_px(x0 - 2, in_top - scale - 1, cols * 6 * scale + 2, 1, win_h, 0.40f, 0.48f, 0.60f);
    int in_first = in_n - in_rows; /* keep the caret line visible */
    for (int r = 0; r < in_rows; ++r) {
        int li = in_first + r;
        if (li < 0 || li >= in_n) continue;
        snprintf(line, sizeof(line), "%.*s", in_lens[li], in_starts[li]);
        draw_text_px(x0, in_top + r * lh, scale, win_h, line, 0.96f, 0.96f, 0.98f, 0, 0, 0, 0);
    }
}

static void draw_hint_centered(const Ps1Canvas* c, int win_h, float ny, int scale,
                               const char* text, float r, float g, float b) {
    int w = hint_px_w(scale, text);
    int cx = c->ox + (c->cw - w) / 2;
    int y = c->oy + (int)(ny * c->ch);
    int R = scale * 4 + 1;
    int cy = y + (7 * scale) / 2;
    char lbl[16];
    for (const char* p = text; *p; ) {
        if (p[0] == '{' && p[1] && p[2] == '}') {
            const char* lab = s_last_input_pad ? NULL : hint_key_label(p[1], lbl, sizeof(lbl));
            if (lab) {
                draw_keycap(cx, y, scale, lab);
                cx += keycap_px_w(scale, lab) + scale * 2;
            } else {
                lobby_btn_icon(p[1], cx + R, cy, R);
                cx += R * 2 + scale * 2;
            }
            p += 3;
        } else if (p[0] == '[') {
            int i = 1;
            while (p[i] && p[i] != ']' && i < 15) ++i;
            if (p[i] == ']') {
                snprintf(lbl, sizeof(lbl), "%.*s", i - 1, p + 1);
                draw_keycap(cx, y, scale, lbl);
                cx += keycap_px_w(scale, lbl) + scale * 2;
                p += i + 1;
            } else {
                draw_text_px(cx, y, scale, win_h, "[", r, g, b, 0, 0, 0, 0);
                cx += 6 * scale;
                ++p;
            }
        } else {
            char buf[64]; int n = 0;
            while (*p && !(p[0] == '{' && p[1] && p[2] == '}') && p[0] != '[' && n < 63) buf[n++] = *p++;
            buf[n] = 0;
            draw_text_px(cx, y, scale, win_h, buf, r, g, b, 0, 0, 0, 0);
            cx += utf8_cp_count(buf) * 6 * scale;
        }
    }
}

#define AVATAR_TEX_W 128
#define AVATAR_TEX_H 160

static unsigned char* s_avatar_px[BAG2_AVATAR_COUNT] = {0};
static int s_avatar_tried[BAG2_AVATAR_COUNT] = {0};

typedef struct {
    const char* path;
    int w, h;
    unsigned char* px;
    int tried;
} UiSpriteTex;

static UiSpriteTex s_ui_sprites[5] = {
    { "online_avatars/hdr_lobby.rgba",  320,  56, NULL, 0 },
    { "online_avatars/hdr_room.rgba",   320,  56, NULL, 0 },
    { "online_avatars/vs_badge.rgba",    96,  64, NULL, 0 },
    { "online_avatars/side_left.rgba",   48, 448, NULL, 0 },
    { "online_avatars/side_right.rgba",  48, 448, NULL, 0 }
};

static unsigned char* load_rgba_buf(const char* path, int w, int h) {
    FILE* f = fopen(path, "rb");
    if (!f) return NULL;
    size_t sz = (size_t)w * (size_t)h * 4;
    unsigned char* pixels = (unsigned char*)malloc(sz);
    if (!pixels) { fclose(f); return NULL; }
    size_t rd = fread(pixels, 1, sz, f);
    fclose(f);
    if (rd != sz) { free(pixels); return NULL; }
    return pixels;
}

static void blit_rgba_buf(const unsigned char* src, int sw, int sh, int dx, int dy, int dw, int dh) {
    if (!s_lobby_canvas || !src || sw <= 0 || sh <= 0 || dw <= 0 || dh <= 0) return;
    for (int j = 0; j < dh; ++j) {
        int py = dy + j; if (py < 0 || py >= LOBBY_CH) continue;
        int sy = sh - 1 - (j * sh / dh);
        for (int i = 0; i < dw; ++i) {
            int px = dx + i; if (px < 0 || px >= LOBBY_CW) continue;
            int sx = i * sw / dw;
            const unsigned char* p = src + ((size_t)sy * (size_t)sw + (size_t)sx) * 4;
            unsigned a = p[3];
            if (a < 8) continue;
            if (a >= 248) {
                s_lobby_canvas[py * LOBBY_CW + px] = 0xFF000000u | ((uint32_t)p[0] << 16) | ((uint32_t)p[1] << 8) | p[2];
            } else {
                uint32_t d = s_lobby_canvas[py * LOBBY_CW + px];
                unsigned dr = (d >> 16) & 0xFFu, dg = (d >> 8) & 0xFFu, db = d & 0xFFu;
                unsigned r = (p[0] * a + dr * (255u - a)) / 255u;
                unsigned g = (p[1] * a + dg * (255u - a)) / 255u;
                unsigned b = (p[2] * a + db * (255u - a)) / 255u;
                s_lobby_canvas[py * LOBBY_CW + px] = 0xFF000000u | (r << 16) | (g << 8) | b;
            }
        }
    }
}

static int blit_ui_sprite(int idx, const Ps1Canvas* c, int win_h, float nx, float ny, float nw, float nh) {
    (void)win_h;
    if (idx < 0 || idx >= 5) return 0;
    UiSpriteTex* sp = &s_ui_sprites[idx];
    if (!sp->px && !sp->tried) {
        sp->tried = 1;
        sp->px = load_rgba_buf(sp->path, sp->w, sp->h);
    }
    if (!sp->px) return 0;
    int x0 = c->ox + (int)(nx * c->cw);
    int y_top = c->oy + (int)(ny * c->ch);
    int pw = (int)(nw * c->cw);
    int ph = (int)(nh * c->ch);
    blit_rgba_buf(sp->px, sp->w, sp->h, x0, y_top, pw, ph);
    return 1;
}

static int ensure_avatar_tex(int avatar_id) {
    if (avatar_id < 0 || avatar_id >= BAG2_AVATAR_COUNT) return 0;
    if (s_avatar_px[avatar_id]) return 1;
    if (s_avatar_tried[avatar_id]) return 0;
    s_avatar_tried[avatar_id] = 1;
    char path[128];
    snprintf(path, sizeof(path), "online_avatars/avatar_%d.rgba", avatar_id);
    s_avatar_px[avatar_id] = load_rgba_buf(path, AVATAR_TEX_W, AVATAR_TEX_H);
    return s_avatar_px[avatar_id] != NULL;
}

static void draw_avatar_portrait(const Ps1Canvas* c, int win_h, float nx, float ny, float nw, float nh,
                                 int avatar_id, int empty, const char* label) {
    if (avatar_id < 0 || avatar_id >= BAG2_AVATAR_COUNT) avatar_id = 0;
    const Bag2AvatarInfo* av = &s_avatars[avatar_id];
    int s = c->ch / 220;
    if (s < 2) s = 2;
    /* Outer black PS1 frame + flat shadow */
    fill_c(c, win_h, nx + 0.012f, ny + 0.015f, nw, nh, 0.25f, 0.25f, 0.28f);
    if (empty) {
        draw_box_c(c, win_h, nx, ny, nw, nh, 3, 0.78f, 0.80f, 0.82f, 0.08f, 0.08f, 0.10f);
        draw_text_c(c, win_h, nx + nw * 0.42f, ny + nh * 0.36f, s * 2, "?", 0.45f, 0.48f, 0.52f, 0, 0, 0, 0);
        return;
    }
    draw_box_c(c, win_h, nx, ny, nw, nh, 3, av->r, av->g, av->b, 0.06f, 0.06f, 0.08f);
    if (ensure_avatar_tex(avatar_id)) {
        int x0 = c->ox + (int)(nx * c->cw) + 3;
        int y_top = c->oy + (int)(ny * c->ch) + 3;
        int pw = (int)(nw * c->cw) - 6;
        int ph = (int)(nh * c->ch) - 6;
        blit_rgba_buf(s_avatar_px[avatar_id], AVATAR_TEX_W, AVATAR_TEX_H, x0, y_top, pw, ph);
    } else {
        /* Fallback stylized silhouette */
        fill_c(c, win_h, nx + 0.012f, ny + nh * 0.68f, nw - 0.024f, nh * 0.28f, av->acc_r, av->acc_g, av->acc_b);
        fill_c(c, win_h, nx + nw * 0.32f, ny + nh * 0.14f, nw * 0.36f, nh * 0.32f, 0.10f, 0.10f, 0.12f);
        fill_c(c, win_h, nx + nw * 0.22f, ny + nh * 0.48f, nw * 0.56f, nh * 0.26f, 0.10f, 0.10f, 0.12f);
    }
    /* User name plate at bottom of portrait */
    fill_c(c, win_h, nx + 0.008f, ny + nh - 0.055f, nw - 0.016f, 0.048f, 0.08f, 0.08f, 0.12f);
    draw_text_c(c, win_h, nx + 0.022f, ny + nh - 0.045f, s, (label && label[0]) ? label : "PLAYER", 0.98f, 0.95f, 0.25f, 0, 0, 0, 0);
}

#include "bag2jp_avatar3d.inc"

static void lobby_release_gfx(void) {
    free(s_lobby_canvas);
    s_lobby_canvas = NULL;
    for (int i = 0; i < BAG2_AVATAR_COUNT; ++i) { free(s_avatar_px[i]); s_avatar_px[i] = NULL; }
    for (int i = 0; i < 5; ++i) { free(s_ui_sprites[i].px); s_ui_sprites[i].px = NULL; s_ui_sprites[i].tried = 0; }
    b2m_release_all();
}

static void lobby_draw_cb(int fb_w, int fb_h, void* ctx) {
    (void)ctx;
    if (fb_w <= 0 || fb_h <= 0) return;
    static int s_draw_mode = -1;
    if ((int)s_mode != s_draw_mode) {
        s_draw_mode = (int)s_mode;
        TRACE("draw frame=%u mode=%d canvas=%p fb=%dx%d", (unsigned)s_frame_counter,
              (int)s_mode, (void*)s_lobby_canvas, fb_w, fb_h);
    }
    if (s_mode == UI_CLOSED) {
        /* Nothing of the lobby is drawn outside it: free its buffers instead of hiding them. */
        if (s_lobby_canvas) { TRACE("draw: releasing gfx at mode CLOSED"); lobby_release_gfx(); }
        return;
    }
    if (!s_lobby_canvas) s_lobby_canvas = (uint32_t*)malloc((size_t)LOBBY_CW * LOBBY_CH * 4);
    if (!s_lobby_canvas) return;
    memset(s_lobby_canvas, 0, (size_t)LOBBY_CW * LOBBY_CH * 4);

    const LobbyClientState* st = bag2jp_lobby_state();
    Ps1Canvas c = { 0, 0, LOBBY_CW, LOBBY_CH };
    const int win_h = LOBBY_CH;
    (void)win_h;

    int s_sm = c.ch / 260; if (s_sm < 2) s_sm = 2;
    int s_md = c.ch / 190; if (s_md < 2) s_md = 2;
    int s_lg = c.ch / 115; if (s_lg < 3) s_lg = 3;

    if (s_mode == UI_LOBBY) {
        /* Flat sky-blue PS1 background + vertical graffiti side-banners */
        fill_c(&c, fb_h, 0.0f, 0.0f, 1.0f, 1.0f, 0.40f, 0.72f, 0.91f);
        if (!blit_ui_sprite(3, &c, fb_h, 0.0f, 0.0f, 0.072f, 0.930f)) {
            fill_c(&c, fb_h, 0.0f, 0.0f, 0.065f, 1.0f, 0.85f, 0.72f, 0.12f);
            fill_c(&c, fb_h, 0.012f, 0.04f, 0.040f, 0.92f, 0.18f, 0.78f, 0.24f);
        }
        if (!blit_ui_sprite(4, &c, fb_h, 0.928f, 0.0f, 0.072f, 0.930f)) {
            fill_c(&c, fb_h, 0.935f, 0.0f, 0.065f, 1.0f, 0.85f, 0.72f, 0.12f);
            fill_c(&c, fb_h, 0.948f, 0.04f, 0.040f, 0.92f, 0.18f, 0.78f, 0.24f);
        }

        /* Custom BAG2 graffiti header (with fallback) */
        if (!blit_ui_sprite(0, &c, fb_h, 0.20f, 0.020f, 0.60f, 0.105f)) {
            draw_text_c(&c, fb_h, 0.24f, 0.045f, s_lg, "ONLINE LOBBY", 0.99f, 0.88f, 0.10f, 1, 0.82f, 0.08f, 0.06f);
        }

        /* Top-right Profile badge (nickname + avatar) */
        char prof[64];
        snprintf(prof, sizeof(prof), "%s%s [%s]", s_player_name, s_editing_name ? "_" : "", s_avatars[s_player_avatar].name);
        draw_box_c(&c, fb_h, 0.09f, 0.135f, 0.82f, 0.060f, 2, 0.68f, 0.85f, 0.96f, 0.08f, 0.08f, 0.10f);
        draw_text_c(&c, fb_h, 0.11f, 0.150f, s_sm, prof, 0.08f, 0.10f, 0.16f, 0, 0, 0, 0);

        /* 2x4 Grid of PS1 rounded-look white tiles with automatic pagination (8 per page, up to 32 rooms) */
        int page = (s_selected_room >= 0) ? (s_selected_room / 8) : 0;
        int total_pages = (st->room_count > 0) ? ((st->room_count + 7) / 8) : 1;
        for (int i = 0; i < 8; ++i) {
            int idx = page * 8 + i;
            int col = i % 4;
            int row = i / 4;
            float rx = 0.095f + col * 0.208f;
            float ry = 0.225f + row * 0.265f;
            float rw = 0.186f;
            float rh = 0.235f;

            /* Flat grey PS1 drop shadow */
            fill_c(&c, fb_h, rx + 0.010f, ry + 0.014f, rw, rh, 0.35f, 0.42f, 0.48f);

            if (idx < st->room_count) {
                const LobbyRoomSummary* rm = &st->rooms[idx];
                int sel = (idx == s_selected_room);
                int playing = (strcmp(rm->state, "Playing") == 0);
                if (sel) {
                    draw_box_c(&c, fb_h, rx, ry, rw, rh, 4, 0.98f, 0.98f, 0.99f, 0.86f, 0.06f, 0.28f);
                    /* 1P red tab */
                    fill_c(&c, fb_h, rx, ry, 0.055f, 0.042f, 0.86f, 0.06f, 0.28f);
                    draw_text_c(&c, fb_h, rx + 0.008f, ry + 0.009f, s_sm, "1P", 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
                } else {
                    draw_box_c(&c, fb_h, rx, ry, rw, rh, 2, 0.98f, 0.98f, 0.99f, 0.72f, 0.76f, 0.80f);
                }
                char id_s[16], nm_s[16], st_s[16];
                snprintf(id_s, sizeof(id_s), "#%d", rm->room_id);
                snprintf(nm_s, sizeof(nm_s), "%.10s", rm->room_name);
                snprintf(st_s, sizeof(st_s), "%s %d/%d", playing ? "PLAY" : "WAIT", rm->players, rm->max_players);
                draw_text_c(&c, fb_h, rx + 0.065f, ry + 0.025f, s_sm, id_s, 0.08f, 0.08f, 0.10f, 0, 0, 0, 0);
                draw_text_c(&c, fb_h, rx + 0.014f, ry + 0.085f, s_sm, nm_s, 0.08f, 0.08f, 0.10f, 0, 0, 0, 0);
                fill_c(&c, fb_h, rx + 0.014f, ry + 0.165f, rw - 0.028f, 0.050f,
                       playing ? 0.92f : 0.10f, playing ? 0.48f : 0.64f, playing ? 0.06f : 0.16f);
                draw_text_c(&c, fb_h, rx + 0.022f, ry + 0.178f, s_sm, st_s, 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
            } else {
                /* Empty muted '?' tile */
                fill_c(&c, fb_h, rx, ry, rw, rh, 0.80f, 0.82f, 0.84f);
                draw_text_c(&c, fb_h, rx + 0.075f, ry + 0.082f, s_lg, "?", 0.50f, 0.54f, 0.58f, 0, 0, 0, 0);
            }
        }

        /* Translucent pale-blue info/status box */
        fill_c(&c, fb_h, 0.095f, 0.775f, 0.810f, 0.130f, 0.66f, 0.84f, 0.96f);
        char info1[80];
        if (!st->connected) {
            snprintf(info1, sizeof(info1), "DISCONNECTED: %.48s", st->last_error);
        } else if (st->room_count == 0) {
            snprintf(info1, sizeof(info1), "NO ROOMS YET. PRESS {S} TO CREATE");
        } else if (total_pages > 1) {
            snprintf(info1, sizeof(info1), "ROOMS: %d   PAGE %d/%d   {X} JOIN", st->room_count, page + 1, total_pages);
        } else {
            snprintf(info1, sizeof(info1), "ROOMS: %d   PRESS {X} TO JOIN ROOM", st->room_count);
        }
        draw_hint_centered(&c, fb_h, 0.800f, s_sm, info1, 0.06f, 0.08f, 0.12f);
        draw_hint_centered(&c, fb_h, 0.855f, s_sm, "SELECT / [F2] EDIT PROFILE", 0.12f, 0.22f, 0.36f);

        /* Bottom white PS1 hotkey strip */
        fill_c(&c, fb_h, 0.0f, 0.930f, 1.0f, 0.070f, 0.94f, 0.96f, 0.98f);
        draw_hint_centered(&c, fb_h, 0.948f, s_sm, "{S} CREATE   {T} REFRESH   {X} JOIN   {O} BACK", 0.06f, 0.06f, 0.08f);
    } else if (s_mode == UI_PROFILE) {
        /* Dedicated Profile Editor Popup */
        fill_c(&c, fb_h, 0.0f, 0.0f, 1.0f, 1.0f, 0.16f, 0.68f, 0.90f);
        draw_box_c(&c, fb_h, 0.06f, 0.06f, 0.88f, 0.84f, 3, 0.22f, 0.12f, 0.40f, 0.96f, 0.86f, 0.24f);
        draw_text_c(&c, fb_h, 0.10f, 0.095f, s_md, "EDIT PROFILE", 0.98f, 0.88f, 0.20f, 1, 0.08f, 0.04f, 0.14f);

        /* Large Big-Head Animated Avatar box on the left */
        draw_box_c(&c, fb_h, 0.10f, 0.20f, 0.30f, 0.56f, 3, 0.12f, 0.08f, 0.24f, 0.35f, 0.85f, 0.98f);
        draw_anim_avatar(&c, 0.11f, 0.22f, 0.28f, 0.46f, s_avatar_char, s_avatar_pose);
        fill_c(&c, fb_h, 0.108f, 0.695f, 0.284f, 0.055f, 0.06f, 0.06f, 0.12f);
        draw_text_c(&c, fb_h, 0.125f, 0.708f, s_sm, s_player_name, 0.98f, 0.95f, 0.25f, 0, 0, 0, 0);

        /* Small Profile Picture overlapping top-left corner of Avatar box */
        draw_box_c(&c, fb_h, 0.075f, 0.165f, 0.095f, 0.135f, 2, 0.10f, 0.10f, 0.16f, 1.0f, 1.0f, 1.0f);
        if (ensure_avatar_tex(s_player_avatar)) {
            blit_rgba_buf(s_avatar_px[s_player_avatar], AVATAR_TEX_W, AVATAR_TEX_H,
                          (int)(0.079f * LOBBY_CW), (int)(0.170f * LOBBY_CH),
                          (int)(0.087f * LOBBY_CW), (int)(0.125f * LOBBY_CH));
        }

        /* 4 editable rows on the right */
        const char* rlabels[4] = { "NAME", "PROFILE PIC", "AVATAR", "POSE" };
        char rvals[4][40];
        snprintf(rvals[0], sizeof(rvals[0]), "%s%s", s_player_name, s_editing_name ? "_" : "");
        snprintf(rvals[1], sizeof(rvals[1]), "< %s >", s_avatars[s_player_avatar].name);
        snprintf(rvals[2], sizeof(rvals[2]), "< %s >",
                 (s_avatar_char >= 0 && s_avatar_char < s_clip_char_count) ? s_clip_char_names[s_avatar_char] : "HEAT");
        snprintf(rvals[3], sizeof(rvals[3]), "< %s >", s_pose_names[s_avatar_pose]);
        for (int r = 0; r < 4; ++r) {
            float ry = 0.32f + r * 0.115f;
            int sel = (r == s_prof_row);
            draw_box_c(&c, fb_h, 0.44f, ry, 0.46f, 0.090f, 2,
                       sel ? 0.36f : 0.16f, sel ? 0.22f : 0.10f, sel ? 0.58f : 0.30f,
                       sel ? 0.98f : 0.45f, sel ? 0.85f : 0.40f, sel ? 0.20f : 0.60f);
            draw_text_c(&c, fb_h, 0.46f, ry + 0.014f, s_sm, rlabels[r],
                        sel ? 0.98f : 0.75f, sel ? 0.90f : 0.82f, sel ? 0.25f : 0.95f, 0, 0, 0, 0);
            draw_text_c(&c, fb_h, 0.46f, ry + 0.050f, s_sm, rvals[r], 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
        }

        fill_c(&c, fb_h, 0.0f, 0.930f, 1.0f, 0.070f, 0.94f, 0.96f, 0.98f);
        draw_hint_centered(&c, fb_h, 0.948f, s_sm,
                           s_editing_name ? "TYPE NAME   {X} CONFIRM" : "{X} EDIT   {O} SAVE / BACK",
                           0.06f, 0.06f, 0.08f);
    } else if (s_mode == UI_ROOM) {
        /* Exact Character Select split: Mustard-yellow (1P/HOST) | Sky-blue (2P/GUEST) */
        fill_c(&c, fb_h, 0.0f, 0.0f, 0.50f, 1.0f, 0.85f, 0.72f, 0.12f);
        fill_c(&c, fb_h, 0.50f, 0.0f, 0.50f, 1.0f, 0.40f, 0.72f, 0.91f);

        /* Custom BAG2 Room Header (with fallback) */
        if (!blit_ui_sprite(1, &c, fb_h, 0.20f, 0.020f, 0.60f, 0.105f)) {
            char hdr[48];
            snprintf(hdr, sizeof(hdr), "ROOM #%d - 1V1", st->room_id);
            draw_text_c(&c, fb_h, 0.24f, 0.040f, s_lg, hdr, 0.99f, 0.88f, 0.10f, 1, 0.82f, 0.08f, 0.06f);
        }

        /* Left (1P / HOST) name box + 1P flash tag */
        fill_c(&c, fb_h, 0.12f, 0.175f, 0.32f, 0.135f, 0.95f, 0.90f, 0.68f);
        draw_box_c(&c, fb_h, 0.03f, 0.180f, 0.10f, 0.085f, 2, 0.96f, 0.86f, 0.10f, 0.85f, 0.10f, 0.10f);
        draw_text_c(&c, fb_h, 0.055f, 0.205f, s_md, "1P", 0.88f, 0.08f, 0.08f, 0, 0, 0, 0);
        draw_text_c(&c, fb_h, 0.16f, 0.190f, s_sm, "HOST", 0.98f, 0.98f, 0.98f, 1, 0.86f, 0.42f, 0.08f);
        draw_text_c(&c, fb_h, 0.16f, 0.250f, s_sm, st->host_name[0] ? st->host_name : s_player_name, 0.08f, 0.08f, 0.10f, 0, 0, 0, 0);

        /* Right (2P / GUEST) name box + 2P flash tag + READY! badge */
        int has_guest = (st->guest_name[0] != '\0');
        fill_c(&c, fb_h, 0.56f, 0.175f, 0.32f, 0.135f, 0.78f, 0.90f, 0.98f);
        draw_box_c(&c, fb_h, 0.87f, 0.180f, 0.10f, 0.085f, 2, 0.16f, 0.72f, 0.98f, 0.08f, 0.16f, 0.55f);
        draw_text_c(&c, fb_h, 0.895f, 0.205f, s_md, "2P", 0.98f, 0.98f, 1.0f, 0, 0, 0, 0);
        if (has_guest) {
            draw_text_c(&c, fb_h, 0.58f, 0.190f, s_sm, "GUEST", 0.98f, 0.98f, 0.98f, 1, 0.10f, 0.40f, 0.85f);
            draw_text_c(&c, fb_h, 0.58f, 0.250f, s_sm, st->guest_name, 0.08f, 0.08f, 0.12f, 0, 0, 0, 0);
        } else {
            draw_text_c(&c, fb_h, 0.58f, 0.215f, s_sm, "WAITING...", 0.08f, 0.08f, 0.12f, 0, 0, 0, 0);
        }
        if (has_guest && st->guest_ready) {
            draw_box_c(&c, fb_h, 0.76f, 0.295f, 0.18f, 0.075f, 2, 0.12f, 0.86f, 0.20f, 0.06f, 0.06f, 0.08f);
            draw_text_c(&c, fb_h, 0.785f, 0.315f, s_sm, "READY!", 0.04f, 0.12f, 0.04f, 0, 0, 0, 0);
        }

        /* Character 3D Avatars (Host left + top-left profile pic, Guest right + top-right profile pic) */
        const char* hname = st->host_name[0] ? st->host_name : s_player_name;
        const char* gname = has_guest ? st->guest_name : "WAITING...";
        int h_pic = st->is_host ? s_player_avatar : st->host_avatar;
        int h_3d  = st->is_host ? s_avatar_char
                  : (st->host_char >= 0 && st->host_char < BAG2_CLIP_CHARS) ? st->host_char
                  : (st->host_avatar % BAG2_CLIP_CHARS); /* peer without char field */
        int h_pos = st->is_host ? s_avatar_pose
                  : (st->host_pose >= 0 && st->host_pose < BAG2_CLIP_POSES) ? st->host_pose : 0;
        /* Host (1P) card */
        fill_c(&c, fb_h, 0.11f + 0.010f, 0.355f + 0.014f, 0.24f, 0.365f, 0.24f, 0.26f, 0.30f);
        draw_box_c(&c, fb_h, 0.11f, 0.355f, 0.24f, 0.365f, 3, 0.10f, 0.07f, 0.22f, 0.06f, 0.06f, 0.08f);
        draw_anim_avatar(&c, 0.116f, 0.362f, 0.228f, 0.295f, h_3d, h_pos);
        fill_c(&c, fb_h, 0.118f, 0.355f + 0.365f - 0.055f, 0.224f, 0.048f, 0.08f, 0.08f, 0.12f);
        draw_text_c(&c, fb_h, 0.132f, 0.355f + 0.365f - 0.045f, s_sm, hname, 0.98f, 0.86f, 0.30f, 0, 0, 0, 0); /* chat 1P color */
        if (ensure_avatar_tex(h_pic)) {
            draw_box_c(&c, fb_h, 0.082f, 0.330f, 0.074f, 0.098f, 2, 0.10f, 0.10f, 0.14f, 1.0f, 1.0f, 1.0f);
            blit_rgba_buf(s_avatar_px[h_pic], AVATAR_TEX_W, AVATAR_TEX_H,
                          (int)(0.085f * LOBBY_CW), (int)(0.334f * LOBBY_CH),
                          (int)(0.068f * LOBBY_CW), (int)(0.090f * LOBBY_CH));
        }
        /* Guest (2P) card */
        if (!has_guest) {
            draw_avatar_portrait(&c, fb_h, 0.65f, 0.355f, 0.24f, 0.365f, st->guest_avatar, 1, gname);
        } else {
            int g_pic = !st->is_host ? s_player_avatar : st->guest_avatar;
            int g_3d  = !st->is_host ? s_avatar_char
                      : (st->guest_char >= 0 && st->guest_char < BAG2_CLIP_CHARS) ? st->guest_char
                      : (st->guest_avatar % BAG2_CLIP_CHARS);
            int g_pos = !st->is_host ? s_avatar_pose
                      : (st->guest_pose >= 0 && st->guest_pose < BAG2_CLIP_POSES) ? st->guest_pose : 0;
            fill_c(&c, fb_h, 0.65f + 0.010f, 0.355f + 0.014f, 0.24f, 0.365f, 0.24f, 0.26f, 0.30f);
            draw_box_c(&c, fb_h, 0.65f, 0.355f, 0.24f, 0.365f, 3, 0.10f, 0.07f, 0.22f, 0.06f, 0.06f, 0.08f);
            draw_anim_avatar(&c, 0.656f, 0.362f, 0.228f, 0.295f, g_3d, g_pos);
            fill_c(&c, fb_h, 0.658f, 0.355f + 0.365f - 0.055f, 0.224f, 0.048f, 0.08f, 0.08f, 0.12f);
            draw_text_c(&c, fb_h, 0.672f, 0.355f + 0.365f - 0.045f, s_sm, gname, 0.45f, 0.82f, 1.00f, 0, 0, 0, 0); /* chat 2P color */
            if (ensure_avatar_tex(g_pic)) {
                draw_box_c(&c, fb_h, 0.844f, 0.330f, 0.074f, 0.098f, 2, 0.10f, 0.10f, 0.14f, 1.0f, 1.0f, 1.0f);
                blit_rgba_buf(s_avatar_px[g_pic], AVATAR_TEX_W, AVATAR_TEX_H,
                              (int)(0.847f * LOBBY_CW), (int)(0.334f * LOBBY_CH),
                              (int)(0.068f * LOBBY_CW), (int)(0.090f * LOBBY_CH));
            }
        }

        /* Center VS emblem + START / READY button */
        if (!blit_ui_sprite(2, &c, fb_h, 0.41f, 0.400f, 0.18f, 0.125f)) {
            draw_text_c(&c, fb_h, 0.445f, 0.415f, s_lg, "VS", 0.98f, 0.98f, 0.98f, 1, 0.06f, 0.06f, 0.08f);
        }
        int can_start = (st->is_host && has_guest && st->guest_ready);
        fill_c(&c, fb_h, 0.388f, 0.635f, 0.24f, 0.085f, 0.25f, 0.28f, 0.32f); /* flat grey shadow */
        if (st->is_host) {
            draw_box_c(&c, fb_h, 0.38f, 0.625f, 0.24f, 0.085f, 2,
                       can_start ? 0.16f : 0.48f, can_start ? 0.82f : 0.52f, can_start ? 0.22f : 0.56f,
                       0.06f, 0.06f, 0.08f);
            draw_text_c(&c, fb_h, 0.405f, 0.652f, s_sm, can_start ? "START [F6]" : "WAIT READY", 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
        } else {
            draw_box_c(&c, fb_h, 0.38f, 0.625f, 0.24f, 0.085f, 2,
                       s_local_ready ? 0.16f : 0.22f, s_local_ready ? 0.82f : 0.52f, s_local_ready ? 0.22f : 0.92f,
                       0.06f, 0.06f, 0.08f);
            draw_text_c(&c, fb_h, 0.405f, 0.652f, s_sm, s_local_ready ? "READY [F5]" : "SET READY", 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
        }

        /* Bottom Dark-Navy Chat Box: scrollable history + growing input, smaller font */
        draw_bgm_bar(&c, fb_h, st, s_sm > 1 ? s_sm * 2 / 3 : 1);
        draw_room_chat(&c, fb_h, st, s_sm > 1 ? s_sm * 2 / 3 : 1);

        /* Focus frame: yellow while browsing, green while the item is engaged */
        {
            float fx = 0.08f, fy = CHAT_BOX_Y, fw = 0.84f, fh = CHAT_BOX_H;
            switch (s_room_focus) {
            case FOC_PROFILE: fx = st->is_host ? 0.11f : 0.65f; fy = 0.355f; fw = 0.24f; fh = 0.365f; break;
            case FOC_READY:   fx = 0.38f; fy = 0.625f; fw = 0.24f; fh = 0.085f; break;
            case FOC_SONG:    fx = 0.08f; fy = BGM_BAR_Y; fw = BGM_BTN_MODE_X - 0.09f; fh = BGM_BAR_H; break;
            case FOC_MODE:    fx = BGM_BTN_MODE_X; fy = BGM_BAR_Y; fw = BGM_BTN_W; fh = BGM_BAR_H; break;
            case FOC_MUTE:    fx = BGM_BTN_MUTE_X; fy = BGM_BAR_Y; fw = BGM_BTN_W; fh = BGM_BAR_H; break;
            default: break;
            }
            float t = 0.006f, r = s_room_engaged ? 0.20f : 1.0f, g = s_room_engaged ? 0.95f : 0.85f, b = 0.10f;
            fill_c(&c, fb_h, fx - t, fy - t, fw + 2 * t, t, r, g, b);
            fill_c(&c, fb_h, fx - t, fy + fh, fw + 2 * t, t, r, g, b);
            fill_c(&c, fb_h, fx - t, fy, t, fh, r, g, b);
            fill_c(&c, fb_h, fx + fw, fy, t, fh, r, g, b);
        }

        /* Bottom white PS1 hotkey strip: what the buttons do for the focused item */
        char hint_buf[96];
        const char* hint;
        if (s_room_engaged && s_room_focus == FOC_CHAT)
            hint = s_last_input_pad ? "{O} BACK" : "[ENTER] SEND   [ESC] BACK";
        else if (s_room_engaged && s_room_focus == FOC_SONG)
            hint = s_last_input_pad ? "< > SONG   {O} BACK" : "[<] [>] SONG   {O} BACK";
        else if (s_room_engaged && s_room_focus == FOC_PROFILE)
            hint = s_last_input_pad ? "< > CHARACTER  ^ v POSE  {O} BACK"
                                    : "[<] [>] CHARACTER  [^] [v] POSE  {O} BACK";
        else if (s_last_input_pad)
            hint = "{O} SELECT   {X} LEAVE";
        else {
            const char* kn = SDL_GetKeyName(s_key_circle);
            snprintf(hint_buf, sizeof(hint_buf), "[%.12s] SELECT   [ESC] LEAVE", kn && kn[0] ? kn : "?");
            hint = hint_buf;
        }
        fill_c(&c, fb_h, 0.16f, 0.930f, 0.68f, 0.060f, 0.94f, 0.96f, 0.98f);
        draw_hint_centered(&c, fb_h, 0.946f, s_sm, hint, 0.06f, 0.06f, 0.08f);
    }

    /* P3: Temporary red PS1 error/alert banner */
    if (s_banner_frames > 0 && s_banner_text[0]) {
        draw_box_c(&c, fb_h, 0.16f, 0.525f, 0.68f, 0.080f, 3, 0.82f, 0.10f, 0.14f, 0.98f, 0.92f, 0.20f);
        draw_text_c(&c, fb_h, 0.21f, 0.550f, s_sm, s_banner_text, 1.0f, 1.0f, 1.0f, 0, 0, 0, 0);
    }

    /* P1: Smooth PS1 CRT scan-band fade-to-black transition (s_fade_step 0..14) */
    if (s_fade_step > 0) {
        int band = 14;
        int fill_h = (s_fade_step >= 14) ? band : ((s_fade_step * band + 7) / 14);
        if (fill_h >= band) {
            fill_c(&c, fb_h, 0.0f, 0.0f, 1.0f, 1.0f, 0.0f, 0.0f, 0.0f);
        } else if (fill_h > 0) {
            for (int y = c.oy; y < c.oy + c.ch; y += band) {
                int h = fill_h;
                if (y + h > c.oy + c.ch) h = (c.oy + c.ch) - y;
                fill_px(c.ox, y, c.cw, h, fb_h, 0.0f, 0.0f, 0.0f);
            }
        }
    }

    gl_renderer_draw_host_movie(s_lobby_canvas, LOBBY_CW, LOBBY_CH, 1, fb_w, fb_h);
}
#endif

/* Lobby BGM: BAG1 menu song (BAG1 disc XA/DANCEXA2.XA ch4, 44.1 kHz FLAC next to the
 * exe), streamed from disk and looped. While the lobby is open it replaces the
 * game's mix (the attract mode keeps running underneath), with a short fade in/out.
 * Nothing stays decoded or open once the lobby has faded out. */
#define LOBBY_BGM_FILE "bag2jp_lobby_bgm.flac"
#define LOBBY_BGM_FADE_FRAMES 22050u
#define BGM_SRC_MENU (-1)
#define BGM_SRC_NONE (-2)
static uint32_t s_bgm_gain; /* 0..LOBBY_BGM_FADE_FRAMES: lobby music vs game mix */
#define LOBBY_BGM_SWAP_FRAMES 8820u /* 0.2 s song change fade */
static uint32_t s_trk_gain = LOBBY_BGM_SWAP_FRAMES;

/* dr_flac is built with DR_FLAC_NO_STDIO; feed it through FILE* callbacks. */
static size_t bgm_rd(void* u, void* p, size_t n) { return fread(p, 1, n, (FILE*)u); }
static drflac_bool32 bgm_sk(void* u, int off, drflac_seek_origin o) {
    int w = o == DRFLAC_SEEK_SET ? SEEK_SET : o == DRFLAC_SEEK_END ? SEEK_END : SEEK_CUR;
    return fseek((FILE*)u, off, w) == 0;
}
static drflac_bool32 bgm_tl(void* u, drflac_int64* c) {
    long p = ftell((FILE*)u);
    if (p < 0) return 0;
    *c = p;
    return 1;
}

/* s_play_cur (audio thread) is the source being heard (BGM_SRC_MENU, a music_cd
 * index, or BGM_SRC_NONE); a change of s_bgm_req fades it out, swaps, and fades in.
 * Disk reads and FLAC decoding never run on the audio thread: a decoder thread
 * fills a lock-free single-producer/single-consumer ring and the audio thread only
 * copies from it, so a slow read cannot stall the mix. */
static int s_play_cur = BGM_SRC_NONE;
static int s_mute_gain = LOBBY_BGM_SWAP_FRAMES; /* local mute fade; the game stays ducked */
static drflac* s_dec;   /* decoder thread only */
static FILE* s_dec_fp;  /* decoder thread only */

#define BGM_RING_FRAMES 65536u /* ~1.5 s of 44.1 kHz stereo, power of two */
static int16_t s_ring[BGM_RING_FRAMES * 2];
static SDL_AtomicInt s_ring_wr;  /* frames written (decoder thread) */
static SDL_AtomicInt s_ring_rd;  /* frames consumed (audio thread) */
static SDL_AtomicInt s_req_src;  /* source the audio thread wants */
static SDL_AtomicInt s_req_gen;  /* bumped on every request */
static SDL_AtomicInt s_ring_gen; /* request the ring content belongs to */

static void bgm_open_track(int idx) {
    if (s_dec) { drflac_close(s_dec); s_dec = NULL; }
    if (s_dec_fp) { fclose(s_dec_fp); s_dec_fp = NULL; }
    const char* base = SDL_GetBasePath();
    char path[1024];
    if (idx == BGM_SRC_MENU) snprintf(path, sizeof path, "%s%s", base ? base : "", LOBBY_BGM_FILE);
    else if (idx >= 0 && idx < s_bgm_count) snprintf(path, sizeof path, "%smusic_cd/%s", base ? base : "", s_bgm_keys[idx]);
    else return;
    s_dec_fp = fopen(path, "rb");
    if (!s_dec_fp) return;
    s_dec = drflac_open(bgm_rd, bgm_sk, bgm_tl, s_dec_fp, NULL);
    if (s_dec && (s_dec->channels != 2 || s_dec->sampleRate != 44100)) { drflac_close(s_dec); s_dec = NULL; }
    if (!s_dec) { fclose(s_dec_fp); s_dec_fp = NULL; }
}

/* Decoder thread: follows s_req_src and keeps the ring full. On a new request it
 * stops writing, waits until the audio thread has discarded the old content
 * (rd == wr), then opens the new source and publishes s_ring_gen. */
static int SDLCALL bgm_decoder_thread(void* unused) {
    (void)unused;
    int gen = -1, cur = BGM_SRC_NONE;
    TRACE("decoder: thread start");
    for (;;) {
        int want_gen = SDL_GetAtomicInt(&s_req_gen);
        if (want_gen != gen) {
            if (SDL_GetAtomicInt(&s_ring_rd) != SDL_GetAtomicInt(&s_ring_wr)) {
                SDL_Delay(2);
                continue;
            }
            gen = want_gen;
            cur = SDL_GetAtomicInt(&s_req_src);
            bgm_open_track(cur);
            SDL_SetAtomicInt(&s_ring_gen, gen);
            TRACE("decoder: open src=%d gen=%d dec=%p", cur, gen, (void*)s_dec);
        }
        uint32_t wr = (uint32_t)SDL_GetAtomicInt(&s_ring_wr);
        uint32_t room = BGM_RING_FRAMES - (wr - (uint32_t)SDL_GetAtomicInt(&s_ring_rd));
        if (!s_dec || room < 4096) { SDL_Delay(5); continue; }
        uint32_t pos = wr & (BGM_RING_FRAMES - 1);
        uint32_t n = 4096;
        if (n > BGM_RING_FRAMES - pos) n = BGM_RING_FRAMES - pos;
        uint32_t got = (uint32_t)drflac_read_pcm_frames_s16(s_dec, n, s_ring + pos * 2);
        if (got < n) { /* loop; shuffle moves on to another room song */
            drflac_seek_to_pcm_frame(s_dec, 0);
            if (cur >= 0) s_bgm_ended++;
        }
        SDL_SetAtomicInt(&s_ring_wr, (int)(wr + got));
    }
    return 0;
}

static void bgm_request(int idx) { /* audio thread */
    TRACE("bgm_request src=%d gen=%d", idx, SDL_GetAtomicInt(&s_req_gen));
    s_play_cur = idx;
    SDL_SetAtomicInt(&s_req_src, idx);
    SDL_AddAtomicInt(&s_req_gen, 1);
}

/* Next n stereo frames of the current source into out; never blocks (silence on
 * underrun or while the decoder thread switches sources). */
static void bgm_source_read(int16_t* out, uint32_t n) {
    uint32_t got = 0;
    uint32_t wr = (uint32_t)SDL_GetAtomicInt(&s_ring_wr);
    uint32_t rd = (uint32_t)SDL_GetAtomicInt(&s_ring_rd);
    if (SDL_GetAtomicInt(&s_ring_gen) != SDL_GetAtomicInt(&s_req_gen)) {
        SDL_SetAtomicInt(&s_ring_rd, (int)wr); /* drop the old source */
    } else {
        uint32_t avail = wr - rd;
        got = avail < n ? avail : n;
        for (uint32_t i = 0; i < got; i++) {
            uint32_t p = (rd + i) & (BGM_RING_FRAMES - 1);
            out[i * 2] = s_ring[p * 2];
            out[i * 2 + 1] = s_ring[p * 2 + 1];
        }
        SDL_SetAtomicInt(&s_ring_rd, (int)(rd + got));
    }
    if (got < n) memset(out + got * 2, 0, (size_t)(n - got) * 4);
}

void bag2jp_lobby_bgm_mix(int16_t* stereo, uint32_t frames) {
    int open = bag2jp_lobby_ui_is_open() && !s_in_online_match;
    int target = s_bgm_req;
    if (!open && s_bgm_gain == 0) {
        if (s_play_cur != BGM_SRC_NONE) bgm_request(BGM_SRC_NONE);
        if (SDL_GetAtomicInt(&s_ring_gen) != SDL_GetAtomicInt(&s_req_gen)) /* let it close */
            SDL_SetAtomicInt(&s_ring_rd, SDL_GetAtomicInt(&s_ring_wr));
        return;
    }
    int16_t src[512 * 2];
    while (frames > 0) {
        /* The game stays ducked while songs swap; only the song itself fades. */
        if (s_play_cur != target && s_trk_gain == 0) {
            bgm_request(target);
        }
        int same = s_play_cur == target;
        uint32_t n = frames < 512 ? frames : 512;
        bgm_source_read(src, n);
        for (uint32_t i = 0; i < n; i++) {
            if (open) { if (s_bgm_gain < LOBBY_BGM_FADE_FRAMES) s_bgm_gain++; }
            else if (s_bgm_gain > 0) s_bgm_gain--;
            if (same) { if (s_trk_gain < LOBBY_BGM_SWAP_FRAMES) s_trk_gain++; }
            else if (s_trk_gain > 0) s_trk_gain--;
            float g = (float)s_bgm_gain / (float)LOBBY_BGM_FADE_FRAMES;
            if (s_bgm_mute) { if (s_mute_gain > 0) s_mute_gain--; }
            else if (s_mute_gain < LOBBY_BGM_SWAP_FRAMES) s_mute_gain++;
            float t = g * (float)s_trk_gain / (float)LOBBY_BGM_SWAP_FRAMES *
                      (float)s_mute_gain / (float)LOBBY_BGM_SWAP_FRAMES;
            for (int c = 0; c < 2; c++) {
                float game = stereo[i * 2 + c];
                stereo[i * 2 + c] = (int16_t)(game * (1.0f - g) + (float)src[i * 2 + c] * t);
            }
        }
        stereo += n * 2;
        frames -= n;
    }
}

void bag2jp_lobby_ui_init(const char* server_host, uint16_t server_port,
                          const char* player_name, uint32_t content_id) {
    (void)content_id;
    /* The mod constructor and the activation hook both call this. Everything
     * here is process-wide: a second call would start a second decoder thread
     * and register the HUD/input hooks twice. The decoder owns s_dec/s_ring, so
     * two of them corrupt the FLAC state and crash. */
    static int s_init_done = 0;
    if (s_init_done) {
        /* The first call can run before the host can list the music folder:
         * retry the scan, but never start a second decoder thread or hook. */
        if (s_bgm_count == 0) bgm_scan();
        TRACE("init: already initialised, scan=%d", s_bgm_count);
        return;
    }
    s_init_done = 1;
    diag_init();
#ifdef _WIN32
    if (s_diag_on) {
        SetUnhandledExceptionFilter(diag_crash_filter);
        TRACE("init: crash filter installed");
    }
#endif
    bgm_scan();
    SDL_SetAtomicInt(&s_req_src, BGM_SRC_NONE); /* before the decoder starts */
    SDL_Thread* dec = SDL_CreateThread(bgm_decoder_thread, "lobby_bgm", NULL);
    if (dec) SDL_DetachThread(dec);
    TRACE("init: decoder thread %s", dec ? "created" : "FAILED");
    load_room_keys();
    if (server_host && server_host[0]) snprintf(s_server_host, sizeof(s_server_host), "%s", server_host);
    if (server_port > 0) s_server_port = server_port;
    if (player_name && player_name[0]) snprintf(s_player_name, sizeof(s_player_name), "%.23s", player_name);
    roster_load();
    profile_load();
    const char* env_host = getenv("BAG2JP_LOBBY_HOST");
    if (env_host && env_host[0]) snprintf(s_server_host, sizeof(s_server_host), "%s", env_host);
    const char* env_port = getenv("BAG2JP_LOBBY_PORT");
    if (env_port && env_port[0]) {
        int p = atoi(env_port);
        if (p > 0 && p < 65536) s_server_port = (uint16_t)p;
    }
    const char* env_name = getenv("BAG2JP_PLAYER_NAME");
    if (env_name && env_name[0]) snprintf(s_player_name, sizeof(s_player_name), "%.23s", env_name);
#ifdef _WIN32
    psx_host_set_input_sink(lobby_input_sink, NULL);
    bag2jp_hud_add(lobby_draw_cb, NULL);
#endif
}

void bag2jp_lobby_ui_return_from_match(void) {
    if (!s_in_online_match) return;
    s_in_online_match = 0;
    s_local_ready = 0;
    bag2jp_lobby_finish_match();
    s_mode = UI_ROOM;
    s_fade_phase = 2; /* FADE_IN from black back into 1v1 Waiting Room */
    s_fade_step = 14;
    psx_host_set_ui_capture(1);
    host_osd_set_status("");
}

void bag2jp_lobby_ui_shutdown(void) {
    bag2jp_lobby_ui_open(0);
    bag2jp_lobby_disconnect();
}
