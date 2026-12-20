/* Pure C99 state machine for bag2jp.feature.vs-cpu (host-testable, zero PSX/SDL deps). */
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* SIO wire active-low bit positions (1 = released, 0 = pressed). */
#define VSCPU_B_SELECT 0x0001u
#define VSCPU_B_START  0x0008u
#define VSCPU_B_UP     0x0010u
#define VSCPU_B_RIGHT  0x0020u
#define VSCPU_B_DOWN   0x0040u
#define VSCPU_B_LEFT   0x0080u
#define VSCPU_B_TRI    0x1000u
#define VSCPU_B_CIRCLE 0x2000u
#define VSCPU_B_CROSS  0x4000u
#define VSCPU_B_SQUARE 0x8000u

typedef enum {
    VSCPU_INACTIVE = 0,
    VSCPU_PICK_P1,
    VSCPU_PICK_RIVAL,
    VSCPU_LEVEL_POPUP,
    VSCPU_STAGE,
    VSCPU_MATCH,
    VSCPU_HUMAN_2P
} VsCpuState;

typedef enum {
    VSCPU_SCR_OTHER = 0,
    VSCPU_SCR_MAIN_MENU,
    VSCPU_SCR_CHARSEL,
    VSCPU_SCR_MATCH
} VsCpuScreen;

static inline uint8_t vscpu_skill_for_level(int level_idx) {
    static const uint8_t k_skills[4] = {20u, 50u, 85u, 110u};
    if (level_idx < 0) level_idx = 0;
    if (level_idx > 3) level_idx = 3;
    return k_skills[level_idx];
}

typedef struct {
    int enabled;
    int netsync_linked;
    int challenger_flag;
    int soundtrack_test;
    int mode;              /* 005/007 mode: 2 = 2 player game */
    VsCpuScreen screen;
    uint32_t cs_phase;     /* 007.dbi 0x80096F94 */
    int p1_state;          /* 007.dbi 0x800971D4 + 0x1E */
    int p2_state;          /* 007.dbi 0x800971F4 + 0x1E */
    int p2_popup_open;     /* bag2jp_charsel_popup_open(1) */
    int match_winner;      /* 005.dbi 0x8005E699 */
    int match_state;       /* 005.dbi 0x8005D3DC */
    uint16_t raw_p0;       /* active-low SIO */
    uint16_t raw_p1;       /* active-low SIO */
} VsCpuInput;

typedef struct {
    uint16_t eff_p0;       /* active-low SIO */
    uint16_t eff_p1;       /* active-low SIO */
    int want_vram_cpu;     /* 1 = "Cpu"/"CPU", 0 = "2p"/"2P" */
    int stage_cancel_fix;  /* 1 = set 0x80096FBA = 1 */
    uint32_t sfx_mask;     /* bit 0=0x200, bit 1=0x201, bit 2=0x202 */
} VsCpuOutput;

typedef struct {
    VsCpuState state;
    int cpu_level_idx;     /* 0..3 (default 1 = NORMAL 50) */
    int default_level_idx;
    int level_open_t;      /* 0..8 animation */
    uint32_t prev_p0_down;
    uint32_t prev_p1_down;
    uint32_t p0_swallow;
    uint32_t p1_swallow;
    int replay_t;          /* 0 = inactive, 1..10 = replaying Circle on Port 1 */
    int unconfirm_t;       /* 0 = inactive, 1..6 = holding Cross on Port 0 to unconfirm P1 */
} VsCpuCtx;

static inline void vscpu_init(VsCpuCtx* ctx, int default_level_idx) {
    ctx->state = VSCPU_INACTIVE;
    if (default_level_idx < 0 || default_level_idx > 3) default_level_idx = 1;
    ctx->default_level_idx = default_level_idx;
    ctx->cpu_level_idx = default_level_idx;
    ctx->level_open_t = 0;
    ctx->prev_p0_down = 0;
    ctx->prev_p1_down = 0;
    ctx->p0_swallow = 0;
    ctx->p1_swallow = 0;
    ctx->replay_t = 0;
    ctx->unconfirm_t = 0;
}

static inline int vscpu_is_side2_cpu_state(VsCpuState s) {
    return s == VSCPU_PICK_P1 || s == VSCPU_PICK_RIVAL ||
           s == VSCPU_LEVEL_POPUP || s == VSCPU_STAGE || s == VSCPU_MATCH;
}

static inline VsCpuOutput vscpu_step(VsCpuCtx* ctx, const VsCpuInput* in) {
    VsCpuOutput out;
    out.eff_p0 = in->raw_p0;
    out.eff_p1 = in->raw_p1;
    out.want_vram_cpu = 0;
    out.stage_cancel_fix = 0;
    out.sfx_mask = 0;

    const uint32_t p0_raw_down = (~in->raw_p0) & 0xFFFFu;
    const uint32_t p1_raw_down = (~in->raw_p1) & 0xFFFFu;
    const uint32_t p1_raw_press = p1_raw_down & ~ctx->prev_p1_down;
    ctx->prev_p1_down = p1_raw_down;

    /* Release swallowed buttons as they are let go. */
    ctx->p0_swallow &= p0_raw_down;
    ctx->p1_swallow &= p1_raw_down;

    const uint32_t p0_down = p0_raw_down & ~ctx->p0_swallow;
    const uint32_t p0_press = p0_down & ~ctx->prev_p0_down;
    ctx->prev_p0_down = p0_down;

    /* 1. Inertness guards */
    if (!in->enabled || in->netsync_linked || in->challenger_flag ||
        in->soundtrack_test || in->mode != 2) {
        ctx->state = VSCPU_INACTIVE;
        ctx->replay_t = 0;
        ctx->unconfirm_t = 0;
        ctx->level_open_t = 0;
        return out;
    }

    /* 2. Screen transitions */
    if (in->screen == VSCPU_SCR_MAIN_MENU) {
        ctx->state = VSCPU_INACTIVE;
        ctx->replay_t = 0;
        ctx->unconfirm_t = 0;
        ctx->level_open_t = 0;
        return out;
    }

    if (in->screen == VSCPU_SCR_MATCH) {
        if (vscpu_is_side2_cpu_state(ctx->state)) {
            ctx->state = VSCPU_MATCH;
            out.eff_p1 = 0xFFFFu;
            /* Allow P1 Start to skip CPU victory dance. */
            if (in->match_winner == 2 && in->match_state >= 6 && (p0_down & VSCPU_B_START)) {
                out.eff_p1 = (uint16_t)(0xFFFFu & ~VSCPU_B_START);
            }
        }
        return out;
    }

    if (in->screen != VSCPU_SCR_CHARSEL) {
        return out;
    }

    /* Entered 007.dbi in mode 2 */
    if (ctx->state == VSCPU_INACTIVE || ctx->state == VSCPU_MATCH) {
        ctx->state = VSCPU_PICK_P1;
        ctx->cpu_level_idx = ctx->default_level_idx;
        ctx->replay_t = 0;
        ctx->level_open_t = 0;
    }

    /* 3. P2 Start takeover from any CPU selection state */
    if (vscpu_is_side2_cpu_state(ctx->state) && (p1_raw_press & VSCPU_B_START)) {
        ctx->state = VSCPU_HUMAN_2P;
        ctx->replay_t = 0;
        ctx->level_open_t = 0;
        ctx->p1_swallow |= VSCPU_B_START;
        out.want_vram_cpu = 0;
        out.sfx_mask |= (1u << 1); /* 0x201 */
        out.eff_p0 = (uint16_t)(0xFFFFu & ~p0_down);
        out.eff_p1 = 0xFFFFu;
        return out;
    }

    /* 4. Optional P2 Select hand-back to CPU */
    if (ctx->state == VSCPU_HUMAN_2P) {
        if (in->cs_phase == 1u && in->p2_state < 3 && !in->p2_popup_open &&
            (p1_raw_press & VSCPU_B_SELECT)) {
            ctx->state = (in->p1_state == 3) ? VSCPU_PICK_RIVAL : VSCPU_PICK_P1;
            ctx->p1_swallow |= VSCPU_B_SELECT;
            out.want_vram_cpu = 1;
            out.sfx_mask |= (1u << 2); /* 0x202 */
            out.eff_p1 = 0xFFFFu;
            return out;
        }
        out.want_vram_cpu = 0;
        out.eff_p1 = (uint16_t)(0xFFFFu & ~(p1_raw_down & ~ctx->p1_swallow));
        return out;
    }

    out.want_vram_cpu = 1;

    /* 5. Replaying Circle on Port 1 after CPU LEVEL confirm */
    if (ctx->replay_t > 0) {
        const int t = ctx->replay_t++;
        out.eff_p0 = 0xFFFFu;
        out.eff_p1 = (t >= 4 && t < 10) ? (uint16_t)(0xFFFFu & ~VSCPU_B_CIRCLE) : 0xFFFFu;
        if (ctx->replay_t > 10) {
            ctx->replay_t = 0;
            ctx->state = VSCPU_STAGE;
        }
        return out;
    }

    /* 5b. Holding Cross on Port 0 to unconfirm P1 until p1_state < 3 or 6 polls */
    if (ctx->unconfirm_t > 0) {
        if (in->p1_state < 3 || ctx->unconfirm_t >= 6) {
            ctx->unconfirm_t = 0;
            ctx->state = VSCPU_PICK_P1;
            out.eff_p0 = (uint16_t)(0xFFFFu & ~p0_down);
            out.eff_p1 = 0xFFFFu;
        } else {
            ++ctx->unconfirm_t;
            out.eff_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CROSS);
            out.eff_p1 = 0xFFFFu;
        }
        return out;
    }
    /* 6. Stage select */
    if (in->cs_phase >= 2u) {
        ctx->state = VSCPU_STAGE;
        out.eff_p0 = (uint16_t)(0xFFFFu & ~p0_down);
        out.eff_p1 = 0xFFFFu;
        if (in->cs_phase == 3u && (p0_press & VSCPU_B_CROSS)) {
            out.stage_cancel_fix = 1;
        }
        return out;
    }

    /* 7. CPU LEVEL popup */
    if (ctx->state == VSCPU_LEVEL_POPUP) {
        out.eff_p0 = 0xFFFFu;
        out.eff_p1 = 0xFFFFu;
        if (p0_press & (VSCPU_B_UP | VSCPU_B_LEFT)) {
            ctx->cpu_level_idx = (ctx->cpu_level_idx + 3) & 3;
            out.sfx_mask |= (1u << 0); /* 0x200 */
        } else if (p0_press & (VSCPU_B_DOWN | VSCPU_B_RIGHT)) {
            ctx->cpu_level_idx = (ctx->cpu_level_idx + 1) & 3;
            out.sfx_mask |= (1u << 0);
        } else if (p0_press & VSCPU_B_CROSS) {
            ctx->state = VSCPU_PICK_RIVAL;
            ctx->level_open_t = 0;
            ctx->p0_swallow |= VSCPU_B_CROSS;
            out.sfx_mask |= (1u << 2); /* 0x202 */
        } else if (p0_press & VSCPU_B_CIRCLE) {
            ctx->level_open_t = 0;
            ctx->p0_swallow |= VSCPU_B_CIRCLE;
            ctx->replay_t = 1;
            out.sfx_mask |= (1u << 1); /* 0x201 */
        }
        return out;
    }

    /* 8. Transition P1 <-> CPU cursor */
    if (in->p1_state < 3) {
        ctx->state = VSCPU_PICK_P1;
        out.eff_p0 = (uint16_t)(0xFFFFu & ~p0_down);
        out.eff_p1 = 0xFFFFu;
        return out;
    }

    if (ctx->state == VSCPU_PICK_P1 || ctx->state == VSCPU_STAGE) {
        ctx->state = VSCPU_PICK_RIVAL;
        ctx->p0_swallow |= p0_raw_down;
        out.eff_p0 = 0xFFFFu;
        out.eff_p1 = 0xFFFFu;
        return out;
    }

    ctx->state = VSCPU_PICK_RIVAL;

    /* Intercept Circle on native COMMAND (p2_state == 2) -> open CPU LEVEL popup */
    if (in->p2_state == 2 && !in->p2_popup_open && (p0_press & VSCPU_B_CIRCLE)) {
        ctx->state = VSCPU_LEVEL_POPUP;
        ctx->level_open_t = 0;
        ctx->p0_swallow |= VSCPU_B_CIRCLE;
        out.sfx_mask |= (1u << 1); /* 0x201 */
        out.eff_p0 = 0xFFFFu;
        out.eff_p1 = 0xFFFFu;
        return out;
    }

    /* Critical Cross routing: never send Cross to Port 1 when p2_state == 1 and popup closed */
    if ((p0_press & VSCPU_B_CROSS) && in->p2_state == 1 && !in->p2_popup_open) {
        out.eff_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CROSS);
        out.eff_p1 = 0xFFFFu;
        ctx->p0_swallow |= VSCPU_B_CROSS;
        ctx->unconfirm_t = 1;
        return out;
    }

    /* Normal CPU rival control: route P1 -> Port 1 */
    out.eff_p0 = 0xFFFFu;
    out.eff_p1 = (uint16_t)(0xFFFFu & ~p0_down);
    return out;
}

#ifdef __cplusplus
}
#endif
