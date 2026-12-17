/* OPTION MODE > SOUNDTRACKS (included by bag2jp_mods_menu.c; shares its canvas, font and pad).
 *
 * Lists every dance song (bag1-content: 16 BAG2 XA songs + BAG1 profiles), previews it with the
 * game's own CD music routines and edits its [song_sync] offset (song_sync API, persisted to
 * settings.toml). Guest calls run inside the option menu's per-frame text hook (st_guest), where a
 * CPU context exists; the pad side only queues commands.
 *  - FUN_800358BC(song, loop): Setfilter/Setmode/Setloc(0x80089270[song>>3])/ReadS, only when
 *    0x800892E8 == -1; sets 0x800892E8 = song, 0x800892E0 = loop.
 *  - FUN_80035A10(): Pause, 0x800892E8 = -1, CdMix back to the base volume byte 0x800892F4.
 *  - FUN_80035AE8(vol): CdMix with vol (preview volume, never persisted).
 * The menu song (0x800892E8/0x800892E0 at opening) is stopped while the screen is open and restarted
 * when it closes. */
#include "song_sync.h"
#include "bag2jp_soundtracks_sync.h"

#define ST_FN_PLAY      0x800358BCu
#define ST_FN_STOP      0x80035A10u
#define ST_FN_MIX       0x80035AE8u
#define ST_FN_SFX       0x8002E478u
#define ST_FN_VAB_FREE  0x8002E120u          /* frees VAB banks >= arg */
#define ST_SONG         0x800892E8u
#define ST_LOOP         0x800892E0u
#define ST_BASE_VOL     0x800892F4u
#define ST_VOL_STEPS    10
#define ST_ROWS         6                      /* song, volume, global sync, song sync, beat guide, test play */

/* TEST PLAY: the native 2P path a character-select confirm uses (007 0x80090D64):
 * mode 2, module slot 0 (005.dbi), next root 0x12; 0x8009D3B4 then starts the battle,
 * whose load states draw NOW LOADING while they load stage and characters. */
#define ST_ROOT         0x8005D3D4u
#define ST_NEXT_SLOT    0x8005F7CCu            /* byte: module slot for the transition */
#define ST_NEXT_ROOT    0x8005F7C8u            /* word: root after the module load */
#define ST_MODE         0x8005D2C4u            /* half: 0 dance view, 1 practice?, 2 VS, 3 practice, 4 dance */
#define ST_P1_CHAR      0x8005E6A0u
#define ST_P2_CHAR      0x8005E6A4u
#define ST_P1_COST      0x8005E668u
#define ST_P2_COST      0x8005E669u
#define ST_STAGE        0x8005E666u            /* half, low byte read */
#define ST_HUMAN_SIDE   0x8005E6C8u            /* byte: human side (0 = P1) */
#define ST_VS_LOAD      0x80089215u            /* FUN_800342dc load state */
#define ST_VS_SND       0x80089234u            /* FUN_800342dc voice request step */
#define ST_VS_CHR1      0x80089250u            /* VS screen P1 load id, 0xFF = none */
#define ST_VS_CHR2      0x80089251u
#define ST_TRANSITION   0x21u
#define ST_MENU_ROOT    6u
#define ST_TITLE_SLOT   4u                     /* 002.dbi: title prompt, main menu, OPTIONS */
#define ST_VS_MENU_SLOT 2u
#define ST_VS_MENU_ROOT 0x10u
#define ST_MAIN_MENU_ROOT 7u                   /* slot 1; netsync uses it to leave a stage */
#define ST_VS_STATE     0x8005D3D8u            /* VS root: 0 load, 1 song, 2 results */
#define ST_RESULTS_FRAMES 360
#define ST_PAD_START    0x0008u                /* raw pad bit (active-high here) */
#define ST_RESULTS_CURSOR 0x8005E718u          /* 005 results: 0 = replay, 1 = leave */
#define ST_OPTIONS_ROOT 0x15u
#define ST_VS_ENTER     0x12u                  /* 005 0x8009D3B4: resets substates, root 0x13 */
#define ST_VS_ROOT      0x13u                  /* 005 0x8009D264: local 2P VS (0x17 is the CPU path) */
#define ST_ENTER_OPTIONS 0x14u                 /* 002 (slot 4) root 7 -> 0x14 -> OPTIONS 0x15 */
#define ST_CURSOR       0x80191EBDu            /* OPTIONS cursor byte (mm_menu) */
#define ST_MAX_STAGE    12                     /* 12..15 have no VS stage */
#define ST_AP_OPT_P1    "p1_2p"
#define ST_AP_OPT_P2    "p2_2p"

extern int bag2jp_bag1_song_count(void);
extern int bag2jp_bag1_song_info(int index, const char** name, int* xa_song, int* is_bag1);
extern void bag2jp_bag1_music_preview(int index);
extern int bag2jp_bag1_get_version(int chr, int side);
extern void bag2jp_bag1_set_version(int chr, int side, int version);

enum { ST_CMD_NONE, ST_CMD_PLAY, ST_CMD_STOP, ST_CMD_VOL, ST_CMD_CLOSE, ST_CMD_TESTPLAY };
static int st_open_flag, st_row, st_song, st_vol = ST_VOL_STEPS, st_global_sync, st_sync, st_playing, st_cmd;
static int st_fade_dir;                           /* +1 fading out to TEST PLAY, -1 fading in */
static int st_ret, st_ret_seen, st_p2_ap_force;   /* TEST PLAY return & forced P2 autoplay */
static int st_vs_dbg;                            /* VS debug log counter, reset per test play */
static uint32_t st_ret_frames;
static atomic_uint st_inject;                     /* buttons pressed for the game (active-high) */
static int st_match_p1 = -1, st_saved_ver, st_match_p2 = -1, st_saved_ver_p2, st_saved_p1 = -1, st_saved_p2 = -1, st_saved_act = -1;
static int st_menu_song = -1, st_menu_loop, st_entered, st_bar_patched, st_beat_guide = 1;
static StSyncRepeat st_rep;
static MmImg st_thumb[64];
static uint8_t st_thumb_tried[64];

static int st_song_now(void) { return (int16_t)(psx_mod_read_word(ST_SONG) & 0xFFFFu); }  /* lh */

/* Overlay 002 option loop (0x80093290) restarts the menu song whenever 0x800892E8 == -1; while the
 * screen is open its "bne v1,v0" at 0x8009329C becomes an unconditional branch to the same target. */
#define ST_RESTART_ADDR 0x8009329Cu
#define ST_RESTART_ORIG 0x14620020u            /* bne v1, v0, 0x80093320 */
#define ST_RESTART_SKIP 0x10000020u            /* beq zero, zero, 0x80093320 */
static void st_menu_restart(int allow) {
    const uint32_t w = psx_mod_read_word(ST_RESTART_ADDR);
    if (!allow && w == ST_RESTART_ORIG) psx_mod_write_code_word(ST_RESTART_ADDR, ST_RESTART_SKIP);
    else if (allow && w == ST_RESTART_SKIP) psx_mod_write_code_word(ST_RESTART_ADDR, ST_RESTART_ORIG);
    else if (w != ST_RESTART_ORIG && w != ST_RESTART_SKIP) mm_log("soundtracks: restart guard %08X", w);
}

static int st_song_has_stage(int i) {
    int xa = -1;
    return bag2jp_bag1_song_info(i, NULL, &xa, NULL) && xa >= 0 && xa < ST_MAX_STAGE;
}
static const char* st_name(int i) {
    const char* n = NULL; return bag2jp_bag1_song_info(i, &n, NULL, NULL) ? n : "";
}
static void st_label(int i, char* out, size_t n) {
    const char* s = st_name(i); size_t k = 0;
    for (; *s && k + 1 < n; ++s) out[k++] = (char)(*s == '_' ? ' ' : (*s >= 'a' && *s <= 'z') ? *s - 32 : *s);
    out[k] = 0;
}
static void st_select_song(int i) {
    st_song = i;
    st_sync = song_sync_get(st_name(i));
    st_cmd = ST_CMD_PLAY;   /* changing song immediately previews the new song */
}

static void st_open(void) {
    if (st_open_flag) return;
    mm_read_glyphs();
    st_open_flag = 1; st_entered = 0; st_row = 0; st_cmd = ST_CMD_PLAY;
    st_rep.dir = st_rep.held = 0;
    if (st_song >= bag2jp_bag1_song_count() || !st_song_has_stage(st_song)) st_song = 0;
    st_global_sync = song_sync_get("start_offset_ms");
    st_sync = song_sync_get(st_name(st_song));
    s_swallow = 1;
    atomic_store(&s_dirty, 1); atomic_store(&s_visible, 1);
    mm_log("soundtracks: open (%d songs)", bag2jp_bag1_song_count());
}

/* Autoplay options: TEST PLAY leaves only P2 on autoplay (P1 is the human) and restores
 * the player's previous values when SOUNDTRACKS reopens. */
#define ST_AP_PKG     "bag2jp.feature.autoplay"
#define ST_AP_FEATURE "autoplay"
#define ST_AP_OPT_ACTIVE "active"

static int st_ap_read(const char* id) {
    char v[8] = {0};
    if (psx_mod_option_value(ST_AP_PKG, ST_AP_FEATURE, id, v, sizeof v) <= 0) return -1;
    return strcmp(v, "1") == 0 || strcmp(v, "true") == 0;
}
static int st_ap_write(const char* id, int on) {
    return psx_mod_set_option_live(ST_AP_PKG, ST_AP_FEATURE, id, on ? "1" : "0");
}

/* Emulation thread, inside the option menu text hook: performs the queued command. */
static void st_guest(struct CPUState* cpu, uint32_t ra) {
    const unsigned sfx = atomic_exchange(&st_pending_sfx, 0);
    for (unsigned i = 0; i < 3; ++i)
        if (sfx & (1u << i))
            psx_mod_call_guest(cpu, ST_FN_SFX, ra, 0x200u + i, ~0u, ~0u, ~0u);
    if (!st_open_flag) return;
    if (!st_entered) {                         /* stop the menu song, remember it for the exit */
        st_entered = 1;
        st_menu_song = st_song_now();
        st_menu_loop = (int)psx_mod_read_word(ST_LOOP);
        st_menu_restart(0);
        if (st_menu_song != -1) psx_mod_call_guest(cpu, ST_FN_STOP, ra, 0, 0, 0, 0);
        mm_log("soundtracks: menu song %d loop %d stopped", st_menu_song, st_menu_loop);
    }
    const int cmd = st_cmd; st_cmd = ST_CMD_NONE;
    if (cmd == ST_CMD_PLAY || cmd == ST_CMD_STOP || cmd == ST_CMD_CLOSE || cmd == ST_CMD_TESTPLAY) {
        if (st_song_now() != -1) psx_mod_call_guest(cpu, ST_FN_STOP, ra, 0, 0, 0, 0);
        bag2jp_bag1_music_preview(-1);
    }
    if (cmd == ST_CMD_PLAY) {
        int xa = 0;
        bag2jp_bag1_song_info(st_song, NULL, &xa, NULL);
        bag2jp_bag1_music_preview(st_song);
        psx_mod_call_guest(cpu, ST_FN_PLAY, ra, (uint32_t)xa, 1u, 0, 0);
        mm_log("soundtracks: play song=%s xa=%d audio_offset_ms=%d -> %d", st_name(st_song), xa,
               song_sync_get(st_name(st_song)), st_song_now());
    }
    if (cmd == ST_CMD_PLAY || cmd == ST_CMD_VOL) {
        const uint32_t base = psx_mod_read_byte(ST_BASE_VOL);
        psx_mod_call_guest(cpu, ST_FN_MIX, ra, base * (uint32_t)st_vol / ST_VOL_STEPS, 0, 0, 0);
    }
    if (cmd == ST_CMD_STOP) mm_log("soundtracks: stop song=%s", st_name(st_song));
    if (cmd == ST_CMD_TESTPLAY) {
        int xa = 0, bag1 = 0;
        bag2jp_bag1_song_info(st_song, NULL, &xa, &bag1);
        if (xa < 0 || xa >= ST_MAX_STAGE) {
            mm_log("soundtracks: test play %s has no VS stage (%d)", st_name(st_song), xa);
            atomic_store(&s_dirty, 1);
        } else {
            song_sync_flush();
            st_menu_restart(1);
            s_open = 0; st_open_flag = 0;
            atomic_store(&st_blackout, 1); atomic_store(&s_visible, 1); atomic_store(&s_dirty, 1);
            /* P1 keeps the stage owner in its own version; the rival is a standard BAG2 dancer (0..9,
             * excluding bosses 10 Pander / 11 Robo-Z Gold which can hang the 2P VS loader). */
            int rival;
            do { rival = rand() % 10; } while (rival == xa);
            st_match_p1 = xa;
            st_saved_ver = bag2jp_bag1_get_version(xa, 0);
            if (st_saved_ver < 0) st_saved_ver = 0;
            st_match_p2 = rival;
            st_saved_ver_p2 = bag2jp_bag1_get_version(rival, 1);
            if (st_saved_ver_p2 < 0) st_saved_ver_p2 = 0;
            bag2jp_bag1_set_version(xa, 0, bag1 ? 1 : 0);
            bag2jp_bag1_set_version(rival, 1, 0);
            st_saved_p1 = st_ap_read(ST_AP_OPT_P1);
            st_saved_p2 = st_ap_read(ST_AP_OPT_P2);
            st_saved_act = st_ap_read(ST_AP_OPT_ACTIVE);
            /* "active" is the 1P word patch: it turns 0x8009ADC8 into a nop, which the
             * 2P hooks (p2_2p) need intact, so it stays off for the match. */
            int r1 = st_ap_write(ST_AP_OPT_ACTIVE, 0);
            int r2 = st_ap_write(ST_AP_OPT_P1, 0);
            int r3 = st_ap_write(ST_AP_OPT_P2, 1);
            mm_log("soundtracks: autoplay on (live r=%d/%d/%d, now %d/%d/%d)", r1, r2, r3,
                   st_ap_read(ST_AP_OPT_ACTIVE), st_ap_read(ST_AP_OPT_P1), st_ap_read(ST_AP_OPT_P2));
            /* The native VS exit (FUN_8001e744) frees VABs >= 2; this return path redirects that transition, so the match banks would pile up until the SPU overflows and the VS loader hangs in SystemError. Repeat its sound cleanup. */
            psx_mod_call_guest(cpu, ST_FN_VAB_FREE, ra, 2u, 0, 0, 0);            mm_log("soundtracks: vab free before test play");
            psx_mod_write_half(ST_MODE, 2);
            psx_mod_write_word(ST_P1_CHAR, (uint32_t)xa);
            psx_mod_write_word(ST_P2_CHAR, (uint32_t)rival);
            psx_mod_write_byte(ST_P1_COST, 0);
            psx_mod_write_byte(ST_P2_COST, 0);
            psx_mod_write_half(ST_STAGE, (uint16_t)xa);
            psx_mod_write_byte(ST_HUMAN_SIDE, 0);
            psx_mod_write_byte(ST_NEXT_SLOT, 0);        /* 005.dbi: match + loading screen */
            psx_mod_write_word(ST_NEXT_ROOT, ST_VS_ENTER);  /* VS screen: NOW LOADING */
            psx_mod_write_word(ST_ROOT, ST_TRANSITION);
            st_p2_ap_force = 1;
            st_ret = 1; st_ret_seen = 0; st_ret_frames = 0; st_vs_dbg = 0;
            mm_log("soundtracks: test play song=%s xa=%d bag1=%d p1=%d p2=%d", st_name(st_song),
                   xa, bag1, xa, rival);
        }
    }
    if (cmd == ST_CMD_CLOSE) {
        song_sync_flush();
        st_menu_restart(1);
        if (st_menu_song != -1) psx_mod_call_guest(cpu, ST_FN_PLAY, ra, (uint32_t)st_menu_song,
                                                   (uint32_t)st_menu_loop & 1u, 0, 0);
        st_open_flag = 0;
        atomic_store(&s_visible, s_open ? 1 : 0);
        atomic_store(&s_dirty, 1);
        mm_log("soundtracks: close, menu song %d restarted -> %d", st_menu_song, st_song_now());
    }
    const int playing = st_song_now() != -1;
    if (playing != st_playing) { st_playing = playing; atomic_store(&s_dirty, 1); }
}

/* Vblank (mods-menu): bring the player back to SOUNDTRACKS after the TEST PLAY match.
 * It runs in every module, so it follows roots while 005.dbi is resident (the option
 * module guard is gone then). Root 0x13 runs the song and its results; leaving them
 * natively returns to the title prompt (root 6), then main menu (7) -> OPTIONS (0x14). */
/* Practice timing bar (005.dbi): 0x80098450 gates drawing the bar+window below the
 * command line on mode==3; 0x80097f78 gates the moving beat cursor (and reuses $s0=3
 * as cursor height). Patched only during SOUNDTRACKS TEST PLAY and restored on exit. */
#define ST_BAR_GATE_ADDR    0x80098450u
#define ST_BAR_GATE_ORIG    0x8443D2C4u  /* lh $v1, -0x2d3c($v0) */
#define ST_BAR_GATE_PATCH   0x24030003u  /* addiu $v1, $zero, 3  */
#define ST_BAR_CUR_ADDR     0x80097F78u
#define ST_BAR_CUR_ORIG     0x8450D2C4u  /* lh $s0, -0x2d3c($v0) */
#define ST_BAR_CUR_PATCH    0x24100003u  /* addiu $s0, $zero, 3  */
static void st_timing_bar_set(int enable) {
    if (enable) {
        if (psx_mod_read_word(ST_BAR_GATE_ADDR) == ST_BAR_GATE_ORIG &&
            psx_mod_read_word(ST_BAR_CUR_ADDR) == ST_BAR_CUR_ORIG) {
            psx_mod_write_code_word(ST_BAR_GATE_ADDR, ST_BAR_GATE_PATCH);
            psx_mod_write_code_word(ST_BAR_CUR_ADDR, ST_BAR_CUR_PATCH);
            st_bar_patched = 1;
            mm_log("soundtracks: practice timing bar enabled");
        }
    } else if (st_bar_patched) {
        if (psx_mod_read_word(ST_BAR_GATE_ADDR) == ST_BAR_GATE_PATCH)
            psx_mod_write_code_word(ST_BAR_GATE_ADDR, ST_BAR_GATE_ORIG);
        if (psx_mod_read_word(ST_BAR_CUR_ADDR) == ST_BAR_CUR_PATCH)
            psx_mod_write_code_word(ST_BAR_CUR_ADDR, ST_BAR_CUR_ORIG);
        st_bar_patched = 0;
    }
}

static void st_restore_session(void) {
    st_p2_ap_force = 0;
    st_timing_bar_set(0);
    if (st_match_p1 >= 0) bag2jp_bag1_set_version(st_match_p1, 0, st_saved_ver);
    if (st_match_p2 >= 0) bag2jp_bag1_set_version(st_match_p2, 1, st_saved_ver_p2);
    if (st_saved_p1 >= 0) st_ap_write(ST_AP_OPT_P1, st_saved_p1);
    if (st_saved_p2 >= 0) st_ap_write(ST_AP_OPT_P2, st_saved_p2);
    if (st_saved_act >= 0) st_ap_write(ST_AP_OPT_ACTIVE, st_saved_act);
    st_match_p1 = st_match_p2 = -1; st_saved_p1 = st_saved_p2 = st_saved_act = -1;
}

/* Force P2 (rival) autoplay during SOUNDTRACKS TEST PLAY even if bag2jp.feature.autoplay is disabled. */
static int st_p2_ap_on(void) { return st_p2_ap_force && (int16_t)psx_mod_read_half(ST_MODE) == 2; }
static void st_p2_pad_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (!st_p2_ap_on()) return;
    cpu->gpr[18] = 0; cpu->gpr[6] = 0;
}
static void st_p2_setup_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (st_p2_ap_on() && (cpu->gpr[20] & 1u) == 1u) cpu->gpr[2] = cpu->gpr[17];
}
static void st_p2_human_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (st_p2_ap_on() && (cpu->gpr[20] & 1u) == 1u) cpu->gpr[2] = 0;
}
static void st_p2_judge_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (st_p2_ap_on() && (cpu->gpr[20] & 1u) == 1u && (int32_t)cpu->gpr[3] < (int32_t)cpu->gpr[2])
        cpu->gpr[3] = cpu->gpr[2];
}
static void st_p2_fumble_hook(struct CPUState* cpu, uint32_t address) {
    (void)address;
    if (st_p2_ap_on() && cpu->gpr[19] == 0x8005CF08u + 0x24u && (int32_t)cpu->gpr[3] <= 0)
        cpu->gpr[3] = 1;
}
static void st_vblank(uint32_t root) {
    if (st_fade_dir != 0) {
        int f = atomic_load(&st_fade) + st_fade_dir;
        if (st_fade_dir > 0 && f >= 15) {
            f = 15; st_fade_dir = 0; st_cmd = ST_CMD_TESTPLAY;
        } else if (st_fade_dir < 0 && f <= 0) {
            f = 0; st_fade_dir = 0;
        }
        atomic_store(&st_fade, f);
        atomic_store(&s_dirty, 1);
    }
    if (st_ret && (st_vs_dbg++ % 60) == 0 && st_vs_dbg < 3600)
        mm_log("soundtracks: vs dbg ret=%d root=0x%X state=%u sub=%u c1=%02X c2=%02X load=%u snd=%u call=%u ptr=%u drv=%u t10=%u p38=%08X idx=%08X d2=%u vab=%u vh=%u spu=%08X",
               st_ret, root, psx_mod_read_word(ST_VS_STATE), psx_mod_read_word(ST_VS_STATE + 4u),
               psx_mod_read_byte(ST_VS_CHR1), psx_mod_read_byte(ST_VS_CHR2),
               psx_mod_read_byte(ST_VS_LOAD), psx_mod_read_byte(ST_VS_SND),
               psx_mod_read_byte(0x80089214u), psx_mod_read_word(0x80089204u),
               psx_mod_read_byte(0x8005D3E0u),
               psx_mod_read_word(0x80089210u), psx_mod_read_word(0x80089238u),
               psx_mod_read_word(0x80089200u), psx_mod_read_byte(0x8005D2D4u), psx_mod_read_word(0x8006D9A0u), psx_mod_read_word(0x8006D9E8u), psx_mod_read_word(0x8007F178u));
    if (st_ret && root == ST_VS_ROOT) {
        /* The 1P VS screen loads only the human side (0xFF on the other) and then waits
         * for a voice of 0xFF forever in 2P mode. Give it both dancers and restart its
         * loader once it is past its init (sub-state 2). */
        const uint32_t c1 = psx_mod_read_byte(ST_VS_CHR1), c2 = psx_mod_read_byte(ST_VS_CHR2);
        if (psx_mod_read_word(ST_VS_STATE) == 0 && psx_mod_read_word(ST_VS_STATE + 4u) == 2 &&
            (c1 == 0xFFu || c2 == 0xFFu)) {
            psx_mod_write_byte(ST_VS_CHR1, (uint8_t)psx_mod_read_word(ST_P1_CHAR));
            psx_mod_write_byte(ST_VS_CHR2, (uint8_t)psx_mod_read_word(ST_P2_CHAR));
            psx_mod_write_byte(ST_VS_LOAD, 0);
            psx_mod_write_byte(ST_VS_SND, 0);
            mm_log("soundtracks: vs loader given both dancers (was %02X/%02X)", c1, c2);
        }
    }
    /* Native exits keep their own cleanup (CD/XA stop): skipping them left the OPTIONS
     * loader (root 0x14) waiting forever. Press the buttons instead of writing roots. */
    const uint32_t pulse = (st_ret_frames % 12u) < 4u;
    if (st_ret == 1) {
        /* Native VS screen (root 0x13, 005.dbi) shows NOW LOADING and runs the song. */
        atomic_store(&st_inject, 0);
        if (root == ST_VS_ROOT && !st_ret_seen) {
            atomic_store(&st_blackout, 0); atomic_store(&s_visible, 0);
            st_ret = 2; st_ret_frames = 0; mm_log("soundtracks: vs screen up");
        }
        else if (st_ret_seen && root == ST_MENU_ROOT) {       /* title prompt: START */
            ++st_ret_frames;
            atomic_store(&st_inject, pulse ? ST_PAD_START : 0u);
        } else if (st_ret_seen && root == ST_MAIN_MENU_ROOT) {
            /* Same as 002's own OPTIONS entry (0x80099E4C): root 0x14, once the menu is up. */
            if (++st_ret_frames >= 15) {
                psx_mod_write_word(ST_ROOT, ST_ENTER_OPTIONS);
                st_ret = 3; st_ret_frames = 0;
                mm_log("soundtracks: match over, entering options");
            }
        } else st_ret_frames = 0;
    } else if (st_ret == 2) {
        /* Root 0x13 runs the whole song; sub-state 2 is the post-song results. After a
         * short look, press START until 005 leaves by itself (0x8009D1A0). */
        if (root == ST_VS_ROOT) {
            st_timing_bar_set(st_beat_guide);
            if (psx_mod_read_word(ST_VS_STATE) == 2u) {
                if (!st_ret_seen) { st_ret_seen = 1; st_ret_frames = 0; mm_log("soundtracks: song over, results"); }
                if (++st_ret_frames >= ST_RESULTS_FRAMES) {
                    /* 005 0x8009DDF4: confirm with cursor 0 replays the song, 1 leaves */
                    psx_mod_write_byte(ST_RESULTS_CURSOR, 1);
                    atomic_store(&st_inject, pulse ? ST_PAD_START : 0u);
                }
            }
        } else {
            st_timing_bar_set(0);
            /* Match ended (results or Pause -> QUIT): 2P exit queues VS menu (slot 2,
             * root 0x10); redirect it to the title prompt so we return to SOUNDTRACKS. */
            if (root == ST_TRANSITION && psx_mod_read_byte(ST_NEXT_SLOT) == ST_VS_MENU_SLOT &&
                psx_mod_read_word(ST_NEXT_ROOT) == ST_VS_MENU_ROOT) {
                psx_mod_write_byte(ST_NEXT_SLOT, ST_TITLE_SLOT);
                psx_mod_write_word(ST_NEXT_ROOT, ST_MENU_ROOT);
            }
            atomic_store(&st_inject, 0);
            atomic_store(&st_blackout, 1); atomic_store(&s_visible, 1); atomic_store(&s_dirty, 1);
            st_ret_seen = 1; st_ret = 1; st_ret_frames = 0;
            mm_log("soundtracks: match left (root %u)", root);
        }
    } else if (st_ret == 3) {
        if (root == ST_OPTIONS_ROOT) {
            psx_mod_write_byte(ST_CURSOR, 3);
            if (++st_ret_frames >= 2) {
                atomic_store(&st_blackout, 0);
                atomic_store(&st_fade, 15);
                st_fade_dir = -1;
                st_restore_session();
                mm_open();
                st_open();
                st_ret = 0;
                mm_log("soundtracks: reopened after test play");
            }
        } else st_ret_frames = 0;
    }
}

/* Pad side (emulation thread): press = new presses, down = held buttons (active-high). */
static void st_pad(uint32_t press, uint32_t down) {
    if (!st_open_flag || st_cmd == ST_CMD_CLOSE) return;
    const int n = bag2jp_bag1_song_count();
    const int lr = (press & 0x0080u) ? -1 : (press & 0x0020u) ? 1 : 0;
    if (press & 0x0010u) { st_row = (st_row + ST_ROWS - 1) % ST_ROWS; st_rep.dir = st_rep.held = 0; atomic_fetch_or(&st_pending_sfx, 1u); }
    else if (press & 0x0040u) { st_row = (st_row + 1) % ST_ROWS; st_rep.dir = st_rep.held = 0; atomic_fetch_or(&st_pending_sfx, 1u); }
    else if (press & 0x4000u) { st_cmd = ST_CMD_CLOSE; atomic_fetch_or(&st_pending_sfx, 4u); mm_log("soundtracks: exit"); }
    else if (press & 0x1000u) { st_cmd = st_playing ? ST_CMD_STOP : ST_CMD_PLAY; }
    else if (st_row == 0 && lr && n > 0) {
        int next = st_song;
        for (int k = 0; k < n; ++k) {
            next = (next + n + lr) % n;
            if (st_song_has_stage(next)) { st_select_song(next); break; }
        }
    }
    else if (st_row == 1 && lr) {
        const int v = st_vol + lr;
        if (v >= 0 && v <= ST_VOL_STEPS) { st_vol = v; if (st_playing) st_cmd = ST_CMD_VOL; }
    } else if (st_row == 4 && (lr || (press & 0x2000u))) {
        st_beat_guide = !st_beat_guide;
        atomic_fetch_or(&st_pending_sfx, 2u);
    } else if (st_row == 5 && (press & 0x2000u) && st_fade_dir == 0) {
        atomic_fetch_or(&st_pending_sfx, 2u);
        st_fade_dir = 1; atomic_store(&st_fade, 1); atomic_store(&s_dirty, 1);
    }
    if (st_row == 2) {
        const int dir = (down & 0x0080u) ? -1 : (down & 0x0020u) ? 1 : 0;
        const int v = st_sync_step(&st_rep, dir, st_global_sync);
        if (v != st_global_sync) {
            st_global_sync = song_sync_set("start_offset_ms", v);
            atomic_store(&s_dirty, 1);
        }
    } else if (st_row == 3) {
        const int dir = (down & 0x0080u) ? -1 : (down & 0x0020u) ? 1 : 0;
        const int v = st_sync_step(&st_rep, dir, st_sync);
        if (v != st_sync) {
            st_sync = song_sync_set(st_name(st_song), v);
            atomic_store(&s_dirty, 1);
        }
    } else st_rep.dir = st_rep.held = 0;
    if (press) atomic_store(&s_dirty, 1);
}

/* ------------------------------------------------------------------ render thread */
static const MmImg* st_thumbnail(int i) {
    if (i < 0 || i >= 64) return NULL;
    if (!st_thumb_tried[i]) {
        st_thumb_tried[i] = 1;
        int xa = 0, bag1 = 0; char n[64];
        bag2jp_bag1_song_info(i, NULL, &xa, &bag1);
        if (bag1) snprintf(n, sizeof n, "stages/%s.png", st_name(i));
        else snprintf(n, sizeof n, "stages/stage_%02d.png", xa);
        mm_load_png(n, &st_thumb[i]);
    }
    return st_thumb[i].px ? &st_thumb[i] : NULL;
}
static void cv_image(const MmImg* im, double px, double py, double pw, double ph) {
    const int X = (int)(px * CV_SX), Y = (int)(py * CV_SY), W = (int)(pw * CV_SX), H = (int)(ph * CV_SY);
    for (int j = 0; j < H; ++j) {
        if (Y + j < 0 || Y + j >= CV_H) continue;
        const int sy = j * im->h / H;
        for (int i = 0; i < W; ++i) {
            if (X + i < 0 || X + i >= CV_W) continue;
            const unsigned char* s = im->px + ((size_t)sy * im->w + (size_t)(i * im->w / W)) * 4;
            if (s[3] < 8) continue;
            s_canvas[(Y + j) * CV_W + X + i] = 0xFF000000u | ((uint32_t)s[0] << 16) | ((uint32_t)s[1] << 8) | s[2];
        }
    }
}
static void st_tri(double cx, double cy, double sz, int dir, uint32_t col, uint32_t out) {
    const int x0 = (int)((cx - sz) * CV_SX), x1 = (int)((cx + sz) * CV_SX);
    const int y0 = (int)((cy - sz) * CV_SY), y1 = (int)((cy + sz) * CV_SY);
    const int h = y1 - y0, w = x1 - x0;
    if (h <= 0 || w <= 0) return;
    for (int j = 0; j < h; ++j) {
        const int py = y0 + j; if (py < 0 || py >= CV_H) continue;
        const double t = 1.0 - fabs((j + 0.5) / h * 2.0 - 1.0);
        const int span = (int)(t * w);
        const int a = dir > 0 ? x0 : x1 - span, b = dir > 0 ? x0 + span : x1;
        for (int px = a; px < b; ++px) {
            if (px < 0 || px >= CV_W) continue;
            const int edge = px == a || px == b - 1 || j == 0 || j == h - 1;
            s_canvas[py * CV_W + px] = edge ? out : col;
        }
    }
}
static void st_bar(double x0, double x1, double y, double frac, double mid, int sel) {
    const uint32_t track = 0xFF241242u, fill = sel ? 0xFF28E030u : 0xFF18A848u;
    const uint32_t knob = sel ? 0xFFF8E020u : 0xFFD0D8E0u;
    cv_fill((int)(x0 * CV_SX), (int)((y - 2.0) * CV_SY), (int)(x1 * CV_SX), (int)((y + 2.0) * CV_SY), track);
    const double a = mid >= 0 ? x0 + (x1 - x0) * mid : x0, b = x0 + (x1 - x0) * frac;
    const double l = a < b ? a : b, r = a < b ? b : a;
    cv_fill((int)(l * CV_SX), (int)((y - 2.0) * CV_SY), (int)(r * CV_SX + 1), (int)((y + 2.0) * CV_SY), fill);
    if (mid >= 0) cv_fill((int)(a * CV_SX), (int)((y - 4.5) * CV_SY), (int)(a * CV_SX + 3), (int)((y + 4.5) * CV_SY), 0xFF8878B0u);
    cv_dot(b, y, 8.5, 0xFFFFFFFFu);
    cv_dot(b, y, 6.5, knob);
}
static void st_compose(void) {
    /* Header band + bright cyan background matching the reference layout */
    cv_fill(0, 0, CV_W, (int)(30 * CV_SY), 0xFFAAD8FAu);
    cv_fill(0, (int)(30 * CV_SY), CV_W, CV_H, 0xFF28B4E8u);
    const double tw = cv_text_w("SOUNDTRACKS", 1.35);
    cv_text("SOUNDTRACKS", (512.0 - tw) * 0.5, 6, 0, 6, 1.35);

    /* Centered stage thumbnail with bright frame */
    const MmImg* im = st_thumbnail(st_song);
    cv_fill((int)(156 * CV_SX), (int)(33 * CV_SY), (int)(356 * CV_SX), (int)(97 * CV_SY), 0xFFD8F8E0u);
    if (im) cv_image(im, 158, 35, 196, 60);
    else cv_fill((int)(158 * CV_SX), (int)(35 * CV_SY), (int)(354 * CV_SX), (int)(95 * CV_SY), 0xFF202838u);

    /* Centered song name + left/right arrows below thumbnail */
    char name[48], v[48];
    st_label(st_song, name, sizeof name);
    const int song_sel = (st_row == 0);
    const double nw = cv_text_w(name, 0.92);
    cv_text(name, (512.0 - nw) * 0.5, 100, 0, song_sel ? 6 : 5, 0.92);
    st_tri(162, 105, 5.5, -1, song_sel ? 0xFFF8D020u : 0xFFC0A030u, 0xFF803008u);
    st_tri(350, 105, 5.5,  1, song_sel ? 0xFFF8D020u : 0xFFC0A030u, 0xFF803008u);

    /* Centered dark-purple rounded panel for controls (VOLUME, GLOBAL SYNC, SONG SYNC, BEAT GUIDE, TEST PLAY) */
    cv_round_rect(64, 114, 448, 216, 6, 0xFF3A1E68u);
    const double k = 0.68, top = 120, row_h = 19.0, lx = 88, vx = 434;
    static const char* const labels[ST_ROWS] = {"", "VOLUME", "GLOBAL SYNC", "SONG SYNC", "BEAT GUIDE", "TEST PLAY"};
    /* Bars start after the widest slider label so the label never overlaps the track. */
    const double bx = lx + cv_text_w("GLOBAL SYNC", k) + 10.0;
    for (int r = 1; r < ST_ROWS; ++r) {
        const int sel = (r == st_row), row = sel ? 6 : 5;
        const double y = top + (r - 1) * row_h, cy = y + s_glyph_h * k * 0.5;
        if (sel) cv_dot(76, cy, 8.5, 0xFFF8D020u);
        cv_text(labels[r], lx, y, 0, row, k);
        if (r == 1) {
            st_bar(bx, vx - 8, cy, (double)st_vol / ST_VOL_STEPS, -1, sel);
        } else if (r == 2) {
            snprintf(v, sizeof v, "%+d MS", st_global_sync);
            cv_text(v, vx - cv_text_w(v, k), y, 0, row, k);
            st_bar(bx, 346, cy, (double)(st_global_sync - ST_SYNC_MIN) / (ST_SYNC_MAX - ST_SYNC_MIN), 0.5, sel);
        } else if (r == 3) {
            snprintf(v, sizeof v, "%+d MS", st_sync);
            cv_text(v, vx - cv_text_w(v, k), y, 0, row, k);
            st_bar(bx, 346, cy, (double)(st_sync - ST_SYNC_MIN) / (ST_SYNC_MAX - ST_SYNC_MIN), 0.5, sel);
        } else if (r == 4) {
            const char* st_txt = st_beat_guide ? "ON" : "OFF";
            const double tw_led = cv_text_w(st_txt, k);
            const double led_x = vx - tw_led - 12.0;
            cv_dot(led_x, cy, 11.0, st_beat_guide ? 0xFF105820u : 0xFF681018u);
            cv_dot(led_x, cy, 8.5, st_beat_guide ? 0xFF20F048u : 0xFFF02838u);
            cv_dot(led_x - 1.5, cy - 1.5, 3.0, st_beat_guide ? 0xFFA8FFB8u : 0xFFFFA8B0u);
            cv_text(st_txt, vx - tw_led, y, 0, row, k);
        } else if (r == 5) {
            const char* hint = "{O} START";
            cv_hint(hint, vx - cv_hint_w(hint, 0.66), y + 0.5, row, 0.66);
        }
    }
    const char* ps = st_playing ? "{T} STOP" : "{T} PLAY";
    char foot[96];
    if (st_row == 2 || st_row == 3) snprintf(foot, sizeof foot, "{L}{R} HOLD FAST   %s   {X} EXIT", ps);
    else snprintf(foot, sizeof foot, "%s   {X} EXIT", ps);
    cv_hint(foot, (512.0 - cv_hint_w(foot, 0.66)) * 0.5, 221, 5, 0.66);
}
