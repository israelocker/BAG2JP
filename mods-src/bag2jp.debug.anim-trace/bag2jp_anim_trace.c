/* Animation trace (debug only, env BAG2JP_ANIM_TRACE=1): logs each dancer's current model anim index
 * (dancer + 0x154C), the last motion request code (0x8005CF22 + p*0x24) and the match phase
 * (0x8005D3D8/DC/E0, fever type 0x8005E6C0) to bag2jp_anim_trace.log whenever one changes.
 * Env BAG2JP_TEST_DANCE_VIEW_CHAR=0..13 temporarily enables that character in Dance View
 * (requires BAG2JP_ANIM_TRACE=1; use isolated test cards, never save test unlocks).
 * Env BAG2JP_RAM_DUMP=n writes main RAM (2 MB) at trace frame n.
 * BAG2JP_RAM_DUMP_SIZE=8mb includes extended RAM in experimental 8 MB builds.
 * Env BAG2JP_VRAM_DUMP=n[,n...] writes raw VRAM (1024x512x16 bit) at those trace frames.
 * Env BAG2JP_CPU_SKILL=n keeps the CPU skill byte at n (n >= 140: the CPU attacks whenever it can).
 * Env BAG2JP_SPU_CUE_DUMP=cue writes SPU RAM and voice states when sound slot 14 starts that cue.
 * Env BAG2JP_AUDIO_DUMP=1 records the final audio mix (44.1 kHz stereo, after XA/CD/SPU mixing and
 * the other PCM plugins) to bag2jp_audio.wav, plus bag2jp_audio_sync.log ("frame sample" per vblank,
 * same frame numbering as the trace / watch logs) so sounds can be located against game events.
 * With the trace on, bag2jp_frame.txt holds the current frame and phase (rewritten every 6 frames).
 * Audio dumping also writes bag2jp_clock_probe.csv every 6 vblanks: frame, samples,
 * SDL performance ticks and frequency. Diagnostic only; legacy sync stays unchanged.
 * Used to map BAG2 anim slots to game states for the BAG1 character import. */
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <SDL3/SDL.h>
#include "mod_plugins.h"
#include "bag2jp_score_fixture.h"
#include "bag2jp_vram_dump.h"
#include "cpu_state.h"
#include "spu.h"
#include "bag2jp_attack_fixture.h"
#include "bag2jp_system_error_probe.h"

static FILE* s_log;
static int s_on = -1;
static int s_skill = -1;
static long s_dump_at = -1;
static uint32_t s_trace_frame;  /* at_vblank trace frame, shared with at_pre_draw */
static uint32_t s_attack_frame;
static int s_attack_registered;

static void at_system_error(struct CPUState* cpu, uint32_t address) {
    bag2_system_error_probe_observe(cpu, address, s_log);
}

static uint32_t bag2_ram_dump_end(const char* size) {
    return size && strcmp(size, "8mb") == 0 ? 0x80800000u : 0x80200000u;
}

static void at_attack_input(struct CPUState* cpu, uint32_t address) {
    static int arrival_logged;
    if (s_log && !arrival_logged) {
        const char* ordered_value = getenv("BAG2JP_TEST_ORDERED_DUEL");
        fprintf(s_log, "attack callback reached: address=%08X frame=%u on=%d ordered=%s phase=%u/%u/%u side=%u input=%08X\n",
                address, s_attack_frame, s_on, ordered_value ? ordered_value : "unset",
                psx_mod_read_word(0x8005D3D8u), psx_mod_read_word(0x8005D3DCu),
                psx_mod_read_word(0x8005D3E0u), cpu->gpr[20], cpu->gpr[21]);
        fflush(s_log);
        arrival_logged = 1;
    }
    const char* strike_enabled = getenv("BAG2JP_TEST_STRIKE_ATTACK");
    const char* heat_enabled = getenv("BAG2JP_TEST_HEAT_ATTACK");
    const char* gaso_enabled = getenv("BAG2JP_TEST_GASO_ATTACK");
    const char* duel_enabled = getenv("BAG2JP_TEST_HEAT_STRIKE_DUEL");
    const char* ordered_enabled = getenv("BAG2JP_TEST_ORDERED_DUEL");
    const int ordered = ordered_enabled && ordered_enabled[0] == '1' && ordered_enabled[1] == '\0';
    const int duel = duel_enabled && duel_enabled[0] == '1' && duel_enabled[1] == '\0';
    const int strike = strike_enabled && strike_enabled[0] == '1' && strike_enabled[1] == '\0';
    const int heat = heat_enabled && heat_enabled[0] == '1' && heat_enabled[1] == '\0';
    const int gaso = gaso_enabled && (gaso_enabled[0] == '1' || gaso_enabled[0] == '2') && gaso_enabled[1] == '\0';
    const int gaso_any_stage = gaso_enabled && gaso_enabled[0] == '2' && gaso_enabled[1] == '\0';
    if (s_on != 1 || !s_log || address != BAG2_ATTACK_INPUT_SITE ||
        (!strike && !heat && !gaso && !duel && !ordered)) return;
    if (ordered) {
        static Bag2OrderedDuel sequence;
        static unsigned observed_boundaries;
        static int observed_ready_boundary;
        const uint32_t phase = psx_mod_read_word(0x8005D3E0u);
        const uint32_t ready_side = cpu->gpr[20];
        if (!observed_ready_boundary && ready_side < 2u &&
            !(psx_mod_read_word(0x8005E748u) & 0xFFFFu) &&
            !(psx_mod_read_word(0x8005E77Au) & 0xFFFFu)) {
            observed_ready_boundary = 1;
            fprintf(s_log, "ordered ready boundary: frame=%u side=%u input=%08X phase=%u/%u/%u root=%u pending=%02X/%02X under=%u\n",
                    s_attack_frame, ready_side, cpu->gpr[21],
                    psx_mod_read_word(0x8005D3D8u), psx_mod_read_word(0x8005D3DCu), phase,
                    psx_mod_read_word(0x8005D3D4u),
                    psx_mod_read_word(0x8005E754u) & 0xFFu,
                    psx_mod_read_word(0x8005E786u) & 0xFFu,
                    psx_mod_read_byte(cpu->gpr[29] + ready_side + 0x30u));
            fflush(s_log);
        }
        if (observed_boundaries < 16u) {
            ++observed_boundaries;
            fprintf(s_log, "ordered fixture boundary: frame=%u side=%u input=%08X phase=%u/%u/%u root=%u active=%08X/%08X pending=%08X/%08X\n",
                    s_attack_frame, cpu->gpr[20], cpu->gpr[21],
                    psx_mod_read_word(0x8005D3D8u), psx_mod_read_word(0x8005D3DCu), phase,
                    psx_mod_read_word(0x8005D3D4u),
                    psx_mod_read_word(0x8005E748u), psx_mod_read_word(0x8005E77Au),
                    psx_mod_read_word(0x8005E754u), psx_mod_read_word(0x8005E786u));
            fflush(s_log);
        }
        const uint32_t side = cpu->gpr[20];
        if (side < 2u && !psx_mod_read_byte(cpu->gpr[29] + side + 0x30u) &&
            bag2_ordered_duel_fixture_tick(1, side, cpu->gpr[21], s_attack_frame, &sequence)) {
            fprintf(s_log, "test fixture: ordered duel %u/4 P%u attack input 0x6E frame=%u; not natural play\n",
                    sequence.count, side + 1u, s_attack_frame);
            fflush(s_log);
        }
        return;
    }
    if (duel) {
        /* Owner-requested live demonstration: alternate input submissions between sides.
         * Both animations can still start in the same native measure.
         * Only CPU input is submitted; game logic still owns hits and animation events. */
        static uint32_t next_side;
        const uint32_t side = cpu->gpr[20];
        if (side < 2 && side == next_side &&
            psx_mod_read_word(0x8005E6A0u) == 0u && psx_mod_read_word(0x8005E6A4u) == 1u &&
            !psx_mod_read_byte(cpu->gpr[29] + side + 0x30u) &&
            bag2_side_attack_fixture_tick(1, side, cpu->gpr[21], side)) {
            fprintf(s_log, "test fixture: duel P%u attack input 0x6E; not natural play\n", side + 1u);
            fflush(s_log);
            next_side ^= 1u;
        }
        return;
    }
    static int observed;
    if (!observed) {
        fprintf(s_log, "attack fixture boundary: side=%u input=%08X active=%08X pending=%08X\n",
                cpu->gpr[20], cpu->gpr[21], psx_mod_read_word(0x8005E748u),
                psx_mod_read_word(0x8005E754u));
        fflush(s_log);
        observed = 1;
    }
    if (strike && bag2_attack_fixture_tick(1, cpu->gpr[20], cpu->gpr[21])) {
        if (s_log) { fputs("test fixture: P1 Strike attack input 0x6E; not natural play\n", s_log); fflush(s_log); }
    } else if (heat && bag2_heat_attack_fixture_tick(1, cpu->gpr[20], cpu->gpr[21])) {
        if (s_log) { fputs("test fixture: P1 Heat attack input 0x6E; not natural play\n", s_log); fflush(s_log); }
    } else if (gaso_any_stage && cpu->gpr[20] == 0u && cpu->gpr[21] == 0x8005CF08u &&
               psx_mod_read_word(0x8005D3D4u) == 19u && psx_mod_read_word(0x8005D2C4u) == 2u &&
               psx_mod_read_word(0x8005D3D8u) == 1u && psx_mod_read_word(0x8005D3DCu) == 3u &&
               psx_mod_read_word(0x8005E6A0u) == 9u &&
               (psx_mod_read_word(0x8005E754u) & 0xFFu) == 0u &&
               (psx_mod_read_word(0x8005E748u) & 0xFFFFu) == 0u) {
        static uint32_t s_gaso_any_count;
        if (s_gaso_any_count < 2u) {
            psx_mod_write_half(0x8005CF08u + 8u, 0u);
            psx_mod_write_half(0x8005CF08u + 12u, 0u);
            psx_mod_write_half(0x8005CF08u + 20u, 0x6Eu);
            ++s_gaso_any_count;
            if (s_log) { fprintf(s_log, "test fixture: P1 Gas-O any-stage attack %u/2 input 0x6E; not natural play\n", s_gaso_any_count); fflush(s_log); }
        }
    } else if (gaso && bag2_gaso_attack_fixture_tick(1, cpu->gpr[20], cpu->gpr[21])) {
        if (s_log) { fputs("test fixture: P1 Gas-O attack input 0x6E; not natural play\n", s_log); fflush(s_log); }
    } else if (heat && bag2_heat_defense_fixture_tick(1, cpu->gpr[20], cpu->gpr[21],
                   psx_mod_read_byte(cpu->gpr[29] + cpu->gpr[20] + 0x30u))) {
        /* 0x8009AF04 reads the under-attack flag at sp + side + 0x30. */
        if (s_log) { fputs("test fixture: P2 defense command cleared under Heat attack; not natural play\n", s_log); fflush(s_log); }
    } else if (gaso && bag2_gaso_defense_fixture_tick(1, cpu->gpr[20], cpu->gpr[21],
                   psx_mod_read_byte(cpu->gpr[29] + cpu->gpr[20] + 0x30u))) {
        if (s_log) { fputs("test fixture: P2 defense command cleared under Gas-O attack; not natural play\n", s_log); fflush(s_log); }
    }
}

/* Instruction callback changes only the input seed of this one native RNG call.
 * The native rand and modulo/dispatch instructions still execute normally. */
static void at_duet_rng(struct CPUState* cpu, uint32_t address) {
    (void)cpu;
    if (address != BAG2_FIXTURE_RNG_CALL_ADDR) return;
    const char* enabled = getenv("BAG2JP_TEST_P1_DUET");
    if (s_on != 1 || !s_log || !enabled || enabled[0] != '1' || enabled[1] != '\0') return;
    if (bag2_duet_rng_fixture_tick(1)) {
        fputs("test fixture: duet RNG seed1 at native call; not natural play\n", s_log);
        fflush(s_log);
    }
}
/* BAG2JP_WATCH=addr:size,... (hex addr, size 1/2/4): logs those RAM values to bag2jp_watch.log on change */
#define MAX_WATCH 32
static int s_nwatch = -1; static uint32_t s_wa[MAX_WATCH], s_ws[MAX_WATCH], s_wv[MAX_WATCH]; static FILE* s_wlog;  /* BAG2JP_RAM_DUMP=frame: write main RAM (2 MB) to bag2jp_ram_<frame>.bin */   /* BAG2JP_CPU_SKILL=n forces the CPU skill byte 0x8005E661 (test attacks) */

/* ---- audio recorder ---- */
static int s_audio = -1; static FILE* s_wav; static FILE* s_async;
static volatile uint64_t s_samples; static uint64_t s_hdr_at;
#define AUDIO_CLOCK_PROBE_STRIDE 6u
static FILE* s_clock_probe;
static uint64_t s_clock_frequency;
/* Counter epochs are opaque: compare deltas/frequency within this process, never
 * subtract these ticks directly from Python's counter. Stamp before any row I/O. */
static void audio_clock_probe(uint32_t frame) {
    if (!s_clock_probe || frame % AUDIO_CLOCK_PROBE_STRIDE) return;
    const uint64_t ticks = SDL_GetPerformanceCounter();
    const uint64_t samples = s_samples;
    fprintf(s_clock_probe, "%u,%llu,%llu,%llu\n", frame, (unsigned long long)samples,
            (unsigned long long)ticks, (unsigned long long)s_clock_frequency);
    fflush(s_clock_probe);
}
static void wav_header(FILE* f, uint64_t frames) {
    const uint32_t data = (uint32_t)(frames * 4u > 0xFFFFFFF0u ? 0xFFFFFFF0u : frames * 4u);
    uint8_t h[44] = {'R','I','F','F',0,0,0,0,'W','A','V','E','f','m','t',' ',16,0,0,0,1,0,2,0,
                     0x44,0xAC,0,0, 0x10,0xB1,2,0, 4,0,16,0,'d','a','t','a',0,0,0,0};
    const uint32_t riff = data + 36;
    for (int i = 0; i < 4; ++i) { h[4 + i] = (uint8_t)(riff >> (8 * i)); h[40 + i] = (uint8_t)(data >> (8 * i)); }
    long pos = ftell(f); fseek(f, 0, SEEK_SET); fwrite(h, 1, 44, f); fseek(f, pos, SEEK_SET);
}
static void at_pcm(int16_t* stereo, uint32_t frames) {
    if (!s_wav || !frames) return;
    fwrite(stereo, 4, frames, s_wav);
    s_samples += frames;
    if (s_samples - s_hdr_at >= 44100u) { wav_header(s_wav, s_samples); fflush(s_wav); s_hdr_at = s_samples; }
}
static void audio_vblank(void) {
    static uint32_t af;
    if (s_audio < 0) {
        const char* e = getenv("BAG2JP_AUDIO_DUMP"); s_audio = (e && *e == '1');
        if (s_audio) {
            const char* b = SDL_GetBasePath(); char p[1024];
            snprintf(p, sizeof p, "%sbag2jp_audio_sync.log", b ? b : ""); s_async = fopen(p, "w");
            snprintf(p, sizeof p, "%sbag2jp_audio.wav", b ? b : ""); s_wav = fopen(p, "wb");
            if (s_wav) wav_header(s_wav, 0); else s_audio = 0;
            if (s_wav) {
                s_clock_frequency = SDL_GetPerformanceFrequency();
                snprintf(p, sizeof p, "%sbag2jp_clock_probe.csv", b ? b : "");
                if (s_clock_frequency) s_clock_probe = fopen(p, "w");
                if (s_clock_probe)
                    fputs("frame,samples,producer_ticks,producer_hz\n", s_clock_probe);
                else fputs("audio clock probe unavailable\n", stderr);
            }
        }
    }
    ++af;
    audio_clock_probe(af);
    if (s_async) { fprintf(s_async, "%u %llu\n", af, (unsigned long long)s_samples); if ((af & 63) == 0) fflush(s_async); }
}

static void at_vblank(void) {
    static uint32_t frame, last[16];
    ++s_attack_frame;
    audio_vblank();
    if (s_on < 0) {
        const char* e = getenv("BAG2JP_ANIM_TRACE"); s_on = (e && *e == '1');
        if (s_on) {
            const char* b = SDL_GetBasePath(); char p[1024];
            snprintf(p, sizeof p, "%sbag2jp_anim_trace.log", b ? b : "");
            s_log = fopen(p, "w");
            if (!s_log) s_on = 0;
        }
    }
    static int attack_probe_logged;
    const char* ordered_probe = getenv("BAG2JP_TEST_ORDERED_DUEL");
    if (s_log && !attack_probe_logged && ordered_probe && strcmp(ordered_probe, "1") == 0 &&
        psx_mod_read_word(0x8005D3D4u) == 19u && psx_mod_read_word(0x8005D3DCu) == 3u) {
        fprintf(s_log, "attack registration probe: registered=%d word=%08X phase=%u/%u/%u on=%d ordered=%s\n",
                s_attack_registered, psx_mod_read_word(BAG2_ATTACK_INPUT_SITE),
                psx_mod_read_word(0x8005D3D8u), psx_mod_read_word(0x8005D3DCu),
                psx_mod_read_word(0x8005D3E0u), s_on, ordered_probe);
        fflush(s_log);
        attack_probe_logged = 1;
    }
    /* Test-only native viewer access; never active during a normal launch. */
    static int view_char = -2;
    if (view_char == -2) {
        const char* value = getenv("BAG2JP_TEST_DANCE_VIEW_CHAR"); char* end = NULL;
        long parsed = value && *value ? strtol(value, &end, 10) : -1;
        view_char = (value && *value && end && !*end && parsed >= 0 && parsed < 14) ? (int)parsed : -1;
    }
    if (s_on && view_char >= 0 && psx_mod_read_word(0x8004E2D8u) == 0x54535542u &&
        psx_mod_read_word(0x8004E2DCu) == 0x4D5F415Fu &&
        psx_mod_read_byte(0x8004E2F7u + (uint32_t)view_char) == 0)
        psx_mod_write_byte(0x8004E2F7u + (uint32_t)view_char, 1);
    if (s_skill == -1) { const char* k = getenv("BAG2JP_CPU_SKILL"); s_skill = (k && *k) ? atoi(k) : -2; }
    if (s_skill >= 0 && psx_mod_read_byte(0x8005E661u) != (uint32_t)s_skill) psx_mod_write_byte(0x8005E661u, (uint8_t)s_skill);
    /* Test-only BAG2JP_TEST_P1_ROW7=1: the slot comes from row+bar, not the request (row 6 bar 7 = 47,
     * row 7 bar 7 = 46, anim_remap.py B2_ROWS), so a P1 row-6 slot (27/37/39/41/47) at frame 0..1
     * becomes 46 (Colombo jump 0x5dc); autoplay rarely reaches bar 7 itself. */
    static int row7 = -1;
    /* Value 2 applies the same fixture to both players. */
    if (row7 < 0) { const char* e = getenv("BAG2JP_TEST_P1_ROW7"); row7 = (e && (e[0] == '1' || e[0] == '2') && !e[1]) ? e[0] - '0' : 0; }
    for (uint32_t p = 0; row7 && s_log && p < (uint32_t)row7; ++p) {
        const uint32_t d = psx_mod_read_word(0x8005F808u + p * 8u);
        const uint32_t slot = (d >= 0x80000000u && d < 0x80800000u) ? psx_mod_read_word(d + 0x154Cu) : 0u;
        if ((slot == 27u || slot == 37u || slot == 39u || slot == 41u || slot == 47u)
            && psx_mod_read_word(d + 0x1554u) <= 1u) {
            psx_mod_write_word(d + 0x154Cu, 46u);
            fprintf(s_log, "test fixture: P%u motion slot %u -> 46 (row 7); not natural play\n", p + 1u, slot);
            fflush(s_log);
        }
    }
    /* Test-only first campaign rival: jp005 FUN_800962a0 takes the rival (and the stage,
     * 0x8005E666) from 0x80051334[route * 0x11 + progress]; progress 0 is the first match.
     * Rewrites slot 0 of the four routes only while it still holds the stock opponent. */
    static int first_rival = -2;
    if (first_rival == -2) {
        const char* value = getenv("BAG2JP_TEST_CAMPAIGN_RIVAL"); char* end = NULL;
        long parsed = value && *value ? strtol(value, &end, 10) : -1;
        first_rival = (value && *value && end && !*end && parsed >= 0 && parsed < 12) ? (int)parsed : -1;
    }
    if (first_rival >= 0) {
        static const uint8_t stock[4] = {0x02, 0x07, 0x08, 0x01};
        for (uint32_t r = 0; r < 4; ++r) {
            const uint32_t a = 0x80051334u + r * 0x11u;
            if (psx_mod_read_byte(a) == stock[r]) psx_mod_write_byte(a, (uint8_t)first_rival);
        }
    }
    if (s_dump_at == -1) { const char* k = getenv("BAG2JP_RAM_DUMP"); s_dump_at = (k && *k) ? atol(k) : -2; }
    if (s_nwatch < 0) {
        s_nwatch = 0; const char* w = getenv("BAG2JP_WATCH");
        while (w && *w && s_nwatch < MAX_WATCH) {
            char* e; s_wa[s_nwatch] = (uint32_t)strtoul(w, &e, 16); s_ws[s_nwatch] = 4;
            if (*e == ':') s_ws[s_nwatch] = (uint32_t)strtoul(e + 1, &e, 10);
            s_wv[s_nwatch] = 0xDEADBEEFu; ++s_nwatch; w = (*e == ',') ? e + 1 : NULL;
        }
        if (s_nwatch) { const char* b = SDL_GetBasePath(); char p[1024]; snprintf(p, sizeof p, "%sbag2jp_watch.log", b ? b : ""); s_wlog = fopen(p, "w"); }
    }
    if (s_wlog) {
        static uint32_t wf; ++wf; int ch = 0; uint32_t v[MAX_WATCH];
        for (int i = 0; i < s_nwatch; ++i) {
            v[i] = s_ws[i] == 1 ? psx_mod_read_byte(s_wa[i]) : s_ws[i] == 2 ? psx_mod_read_half(s_wa[i]) : psx_mod_read_word(s_wa[i]);
            if (v[i] != s_wv[i]) ch = 1;
        }
        if (ch) {
            fprintf(s_wlog, "f%06u", wf);
            for (int i = 0; i < s_nwatch; ++i) { fprintf(s_wlog, " %08X=%X", s_wa[i], v[i]); s_wv[i] = v[i]; }
            fputc('\n', s_wlog); fflush(s_wlog);
        }
    }
    if (!s_on) return;
    bag2_system_error_probe_arm(s_on, s_log);
    /* Explicit artificial input for matched P1 duet-exit tests; isolated cards.
     * Trace is mandatory and all native guards live in the tested helper. */
    const char* duet_test = getenv("BAG2JP_TEST_P1_DUET");
    if (bag2_score_fixture_tick(duet_test && duet_test[0] == '1' && duet_test[1] == '\0')) {
        static int score_fixture_logged;
        if (!score_fixture_logged && s_log) {
            fputs("test fixture: P1 duet score input 500000/500100; not natural play\n", s_log);
            fflush(s_log);
            score_fixture_logged = 1;
        }
    }
    ++frame;
    s_trace_frame = frame;
    {   /* bag2jp_frame.txt: "frame phase a/b/c", every 6 frames, for scripted frame-exact screenshots */
        static FILE* ff;
        if (!ff) { const char* b = SDL_GetBasePath(); char p[1024]; snprintf(p, sizeof p, "%sbag2jp_frame.txt", b ? b : ""); ff = fopen(p, "w"); }
        if (ff && frame % 6 == 0) {
            rewind(ff);
            fprintf(ff, "%07u %u/%u/%u          \n", frame, psx_mod_read_word(0x8005D3D8u), psx_mod_read_word(0x8005D3DCu), psx_mod_read_word(0x8005D3E0u));
            fflush(ff);
        }
    }
    if (s_dump_at > 0 && frame == (uint32_t)s_dump_at) {
        const char* b = SDL_GetBasePath(); char p[1024];
        snprintf(p, sizeof p, "%sbag2jp_ram_%u.bin", b ? b : "", frame);
        FILE* f = fopen(p, "wb");
        if (f) {
            uint32_t end = bag2_ram_dump_end(getenv("BAG2JP_RAM_DUMP_SIZE"));
            for (uint32_t a = 0x80000000u; a < end; a += 4) { uint32_t w = psx_mod_read_word(a); fwrite(&w, 4, 1, f); }
            fclose(f);
        }
    }
    {   /* BAG2JP_SPU_CUE_DUMP=cue: when sound slot 14 (0x8006DA60) starts that cue, write SPU RAM
         * (bag2jp_spu_<frame>.bin) at that frame and 6 frames later, logging all 24 voice states. */
        static long spu_cue = -1; static uint32_t spu_hits[2]; static uint16_t spu_prev;
        if (spu_cue == -1) { const char* k = getenv("BAG2JP_SPU_CUE_DUMP"); spu_cue = (k && *k) ? strtol(k, NULL, 0) : -2; }
        if (spu_cue >= 0) {
            const uint16_t cue = (uint16_t)psx_mod_read_half(0x8006DA66u);
            if (cue == (uint16_t)spu_cue && spu_prev != cue) { spu_hits[0] = frame; spu_hits[1] = frame + 6u; }
            spu_prev = cue;
            if (spu_hits[0] && (frame == spu_hits[0] || frame == spu_hits[1])) {
                const char* b = SDL_GetBasePath(); char p[1024];
                snprintf(p, sizeof p, "%sbag2jp_spu_%u.bin", b ? b : "", frame);
                FILE* f = fopen(p, "wb");
                if (f) { fwrite(spu_get_ram(), 1, 512u * 1024u, f); fclose(f); }
                for (int v = 0; v < 24; ++v) {
                    SpuVoiceState s; spu_get_voice_state(v, &s);
                    fprintf(s_log, "spu f%06u v%02d act%d vol%04x/%04x pitch%04x start%05x loop%05x cur%05x env%04x ph%u\n",
                            frame, v, s.active, s.vol_ctrl_l, s.vol_ctrl_r, s.pitch, (uint32_t)s.start_lo << 3,
                            (uint32_t)s.loop_lo << 3, s.cur_addr, s.env_level, s.adsr_phase);
                }
                fflush(s_log);
            }
        }
    }
    {   /* BAG2JP_VRAM_DUMP=frame[,frame...]: raw VRAM at those trace frames. */
        static int vram_count = -1; static uint32_t vram_frames[BAG2_VRAM_DUMP_MAX];
        if (vram_count < 0) vram_count = bag2_vram_dump_parse(getenv("BAG2JP_VRAM_DUMP"), vram_frames);
        for (int i = 0; i < vram_count; ++i) {
            if (vram_frames[i] != frame) continue;
            const char* b = SDL_GetBasePath(); char p[1024];
            snprintf(p, sizeof p, "%sbag2jp_vram_%u.bin", b ? b : "", frame);
            FILE* f = fopen(p, "wb");
            const int ok = bag2_vram_dump_write(f);
            if (f) fclose(f);
            fprintf(s_log, "vram dump f%06u %s\n", frame, ok ? "ok" : "failed"); fflush(s_log);
        }
    }
    uint32_t cur[16] = {0};
    const uint32_t song_frame_address = 0x800892ECu;
    const uint32_t pending_request_address = 0x8005CF20u;
    const uint32_t request_side_stride = 0x24u;
    for (uint32_t p = 0; p < 2; ++p) {
        const uint32_t d = psx_mod_read_word(0x8005F808u + p * 8u);
        cur[p * 4 + 0] = d;
        if (d >= 0x80000000u && d < 0x80800000u) {
            cur[p * 4 + 1] = psx_mod_read_byte(d + 4u);
            cur[p * 4 + 2] = psx_mod_read_word(d + 0x154Cu);
        }
        cur[p * 4 + 3] = psx_mod_read_half(0x8005CF22u + p * 0x24u);
    }
    cur[8] = psx_mod_read_word(0x8005D3D8u); cur[9] = psx_mod_read_word(0x8005D3DCu);
    cur[10] = psx_mod_read_word(0x8005D3E0u); cur[11] = psx_mod_read_byte(0x8005E6C0u);
    cur[12] = psx_mod_read_word(0x8005D2C4u);
    /* BAG2 song-frame counter, not BAG1's unverified beat/bar flag address.
     * Vblank may miss a request consumed within the same game tick. */
    cur[13] = psx_mod_read_word(song_frame_address);
    cur[14] = psx_mod_read_half(pending_request_address);
    cur[15] = psx_mod_read_half(pending_request_address + request_side_stride);
    int changed = 0, event_changed = 0;
    for (int i = 0; i < 16; ++i) {
        if (cur[i] == last[i]) continue;
        changed = 1;
        if (i < 13) event_changed = 1;
    }
    if (!changed) return;
    /* Preserve legacy events: a clock-only sample is not another outcome. */
    if (event_changed) {
        fprintf(s_log, "f%06u mode%u phase %u/%u/%u fever%u | P1 ch%u anim%u req%u | P2 ch%u anim%u req%u\n",
                frame, cur[12], cur[8], cur[9], cur[10], cur[11],
                cur[1], cur[2], cur[3], cur[5], cur[6], cur[7]);
    }
    fprintf(s_log, "sample f%06u songframe%u pend%u/%u\n",
            frame, cur[13], cur[14], cur[15]);
    fflush(s_log);
    for (int i = 0; i < 16; ++i) last[i] = cur[i];
}

/* FUN_8002c404 (SLPM_862.19) draws the actor in $a0, then copies its local matrices
 * (+0x2c) over the previous ones (+0x3ec). At entry, in the requested frame window, append
 * same-entry draw weight + both matrix buffers. Versioned output never mixes with
 * older pointer-only records. Observe-only; native live validation is pending. */
/* JP main colour entry, after the system/003.dbi caller's projection. Raw state
 * only: no actor/node identity is inferred from the saved registers. RGB for
 * each normal group is loaded later by the native function. GTV1 is 99 LE words:
 * magic, actual frame, return address, gpr[32], gte_data[32], gte_ctrl[32]. */
#define BAG2_PRE_COLOUR_ADDR 0x80027DC4u
#define BAG2_PRE_COLOUR_WORD 0x10C00046u
static uint32_t s_pre_colour_failed;
static void at_pre_colour(struct CPUState* cpu, uint32_t address) {
    (void)address;
    const char* enabled = getenv("BAG2JP_PRECOLOUR");
    const char* frame = getenv("BAG2JP_PREHISTORY_FRAME");
    if (!enabled || strcmp(enabled, "1") || !frame || !*frame || s_pre_colour_failed) return;
    char* end = NULL;
    errno = 0;
    long target = strtol(frame, &end, 10);
    if (errno == ERANGE || !end || *end || target < 1 || target > INT32_MAX) return;
    long count = 1;
    const char* count_text = getenv("BAG2JP_PREHISTORY_COUNT");
    if (count_text && *count_text) {
        errno = 0;
        count = strtol(count_text, &end, 10);
        if (errno == ERANGE || !end || *end || count < 1 || count > 240) return;
    }
    if (target > INT32_MAX - (count - 1) || s_trace_frame < (uint32_t)target ||
            s_trace_frame - (uint32_t)target >= (uint32_t)count) return;
    /* This exact caller has projected vertices and installed the node matrices.
     * An RA alone is not an overlay guard: check its code too. */
    if (cpu->gpr[31] != 0x8008E818u ||
            psx_mod_read_word(0x8008E780u) != 0x27BDF7C0u ||
            psx_mod_read_word(0x8008E810u) != 0x0C009F71u ||
            psx_mod_read_word(0x8008E814u) != 0x02852821u) return;
    const char* base = SDL_GetBasePath();
    char path[1024];
    snprintf(path, sizeof path, "%sbag2jp_precolour_%u.v1.bin", base ? base : "", (uint32_t)target);
    FILE* file = fopen(path, "ab");
    if (!file) {
        s_pre_colour_failed = 1;
        if (s_log) fprintf(s_log, "precolour capture failed f%06u open\n", s_trace_frame);
        return;
    }
    uint32_t record[99];
    record[0] = 0x31565447u;
    record[1] = s_trace_frame;
    record[2] = cpu->gpr[31];
    for (unsigned i = 0; i < 32; ++i) {
        record[3 + i] = cpu->gpr[i];
        record[35 + i] = cpu->gte_data[i];
        record[67 + i] = cpu->gte_ctrl[i];
    }
    int failed = fwrite(record, sizeof record, 1, file) != 1;
    if (fclose(file) != 0) failed = 1;
    if (failed) {
        s_pre_colour_failed = 1;
        if (s_log) fprintf(s_log, "precolour capture failed f%06u write/close\n", s_trace_frame);
    }
}

#define BAG2_PRE_DRAW_ADDR 0x8002C404u
#define BAG2_PRE_DRAW_WORD 0x27BDFF68u
#define BAG2_PRE_DRAW_MAGIC 0x32564850u /* PHV2, little-endian host record */
#define BAG2_PRE_DRAW_HEADER_WORDS 4u
#define BAG2_PRE_DRAW_MATRIX_BYTES (30u * 32u)
#define BAG2_PRE_DRAW_LOCAL_OFFSET 0x2Cu
#define BAG2_PRE_DRAW_HISTORY_OFFSET 0x3ECu
#define BAG2_PRE_DRAW_WEIGHT_OFFSET 0x1546u
static uint32_t s_pre_draw_failed_frame;
static void at_pre_draw(struct CPUState* cpu, uint32_t address) {
    (void)address;
    /* Independent lightweight capture; the legacy RAM-dump trigger still works. */
    const char* capture_frame = getenv("BAG2JP_PREHISTORY_FRAME");
    long target_frame = s_dump_at;
    if (capture_frame && *capture_frame) {
        char* end = NULL;
        errno = 0;
        long requested = strtol(capture_frame, &end, 10);
        if (errno == ERANGE || !end || *end || requested <= 0 || requested > INT32_MAX) return;
        target_frame = requested;
    }
    long frame_count = 1;
    const char* capture_count = getenv("BAG2JP_PREHISTORY_COUNT");
    if (capture_count && *capture_count) {
        char* end = NULL;
        errno = 0;
        frame_count = strtol(capture_count, &end, 10);
        if (errno == ERANGE || !end || *end || frame_count < 1 || frame_count > 240) return;
    }
    if (target_frame <= 0 || target_frame > INT32_MAX - (frame_count - 1) ||
            s_trace_frame < (uint32_t)target_frame ||
            s_trace_frame - (uint32_t)target_frame >= (uint32_t)frame_count) return;
    /* A partial record poisons this entire file, including subsequent frames. */
    if (s_pre_draw_failed_frame) return;
    const char* b = SDL_GetBasePath(); char p[1024];
    snprintf(p, sizeof p, "%sbag2jp_prehistory_%u.v2.bin", b ? b : "", (uint32_t)target_frame);
    FILE* f = fopen(p, "ab");
    if (!f) {
        s_pre_draw_failed_frame = s_trace_frame;
        if (s_log) fprintf(s_log, "prehistory capture failed f%06u open\n", s_trace_frame);
        return;
    }
    uint32_t actor = cpu->gpr[4];
    uint32_t record[BAG2_PRE_DRAW_HEADER_WORDS + 2u * BAG2_PRE_DRAW_MATRIX_BYTES / sizeof(uint32_t)];
    record[0] = BAG2_PRE_DRAW_MAGIC;
    record[1] = s_trace_frame;
    record[2] = actor;
    record[3] = psx_mod_read_half(actor + BAG2_PRE_DRAW_WEIGHT_OFFSET);
    for (uint32_t o = 0; o < 2u * BAG2_PRE_DRAW_MATRIX_BYTES; o += sizeof(uint32_t)) {
        uint32_t base = o < BAG2_PRE_DRAW_MATRIX_BYTES ? BAG2_PRE_DRAW_LOCAL_OFFSET :
                        BAG2_PRE_DRAW_HISTORY_OFFSET - BAG2_PRE_DRAW_MATRIX_BYTES;
        record[BAG2_PRE_DRAW_HEADER_WORDS + o / sizeof(uint32_t)] = psx_mod_read_word(actor + base + o);
    }
    int failed = fwrite(record, sizeof(record), 1, f) != 1;
    if (fclose(f) != 0) failed = 1;
    if (failed) {
        /* Never append another actor behind a potentially partial record. */
        s_pre_draw_failed_frame = s_trace_frame;
        if (s_log) fprintf(s_log, "prehistory capture failed f%06u actor%08x write/close\n",
                            s_trace_frame, actor);
    } else if (s_log) {
        /* Synchronous raw identity/motion observations, not inferred actor roles.
         * Global slots include companion pointers; no companion matrices are
         * implied unless their own draw entry is actually observed. */
        fprintf(s_log, "prehistory context f%06u actor%08x motion=%u globals=%08x,%08x,%08x,%08x\n",
                s_trace_frame, actor, psx_mod_read_word(actor + 0x154Cu),
                psx_mod_read_word(0x8005F808u), psx_mod_read_word(0x8005F80Cu),
                psx_mod_read_word(0x8005F810u), psx_mod_read_word(0x8005F814u));
        fflush(s_log);
    }
}

PSX_MOD_CONSTRUCTOR(bag2jp_register_anim_trace) {
    (void)psx_mod_register_instruction_plugin("bag2jp.anim_trace", BAG2_PRE_COLOUR_ADDR,
                                              BAG2_PRE_COLOUR_WORD, at_pre_colour);
    (void)psx_mod_register_instruction_plugin("bag2jp.anim_trace", BAG2_PRE_DRAW_ADDR,
                                              BAG2_PRE_DRAW_WORD, at_pre_draw);
    (void)psx_mod_register_instruction_plugin("bag2jp.anim_trace", BAG2_SYSTEM_ERROR_PC,
                                            BAG2_SYSTEM_ERROR_OBSERVED, at_system_error);
    s_attack_registered = psx_mod_register_instruction_plugin("bag2jp.anim_trace", BAG2_ATTACK_INPUT_SITE,
                                            BAG2_ATTACK_INPUT_WORD, at_attack_input);
    (void)psx_mod_register_instruction_plugin("bag2jp.anim_trace", BAG2_FIXTURE_RNG_CALL_ADDR,
                                            BAG2_FIXTURE_RNG_CALL_WORD, at_duet_rng);
    (void)psx_mod_register_vblank_plugin("bag2jp.anim_trace", at_vblank);
    (void)psx_mod_register_pcm_plugin("bag2jp.anim_trace", at_pcm);
}
