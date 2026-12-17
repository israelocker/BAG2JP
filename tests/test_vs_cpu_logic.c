/* Host unit tests for bag2jp_vs_cpu_logic.h */
#include "../mods-src/bag2jp.feature.vs-cpu/bag2jp_vs_cpu_logic.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static VsCpuInput base_in(void) {
    VsCpuInput in;
    memset(&in, 0, sizeof in);
    in.enabled = 1;
    in.mode = 2;
    in.screen = VSCPU_SCR_CHARSEL;
    in.cs_phase = 1;
    in.p1_state = 1;
    in.p2_state = 1;
    in.raw_p0 = 0xFFFFu;
    in.raw_p1 = 0xFFFFu;
    return in;
}

int main(void) {
    VsCpuCtx ctx;
    vscpu_init(&ctx, 1);

    /* 1. Inertness guards */
    {
        VsCpuInput in = base_in();
        in.netsync_linked = 1;
        VsCpuOutput o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_INACTIVE && o.want_vram_cpu == 0);

        in = base_in(); in.challenger_flag = 1;
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_INACTIVE);

        in = base_in(); in.mode = 1;
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_INACTIVE);

        /* Direct INACTIVE -> MATCH (Soundtracks TEST PLAY) stays INACTIVE */
        in = base_in(); in.screen = VSCPU_SCR_MATCH;
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_INACTIVE);
    }

    /* 2. Full happy path: P1 -> CPU -> COMMAND -> CPU LEVEL popup -> Stage -> Match -> Charsel */
    vscpu_init(&ctx, 1);
    {
        VsCpuInput in = base_in();
        VsCpuOutput o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_PICK_P1 && o.want_vram_cpu == 1);

        /* P1 confirms while holding Circle */
        in.p1_state = 3;
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CIRCLE);
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_PICK_RIVAL);
        assert(o.eff_p1 == 0xFFFFu); /* Circle swallowed! */

        /* Release Circle, then move CPU cursor right */
        in.raw_p0 = 0xFFFFu;
        vscpu_step(&ctx, &in);
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_RIGHT);
        o = vscpu_step(&ctx, &in);
        assert(o.eff_p0 == 0xFFFFu && o.eff_p1 == (uint16_t)(0xFFFFu & ~VSCPU_B_RIGHT));

        /* Native COMMAND open (p2_state == 2), P1 presses Circle -> opens CPU LEVEL popup */
        in.raw_p0 = 0xFFFFu;
        vscpu_step(&ctx, &in);
        in.p2_state = 2;
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CIRCLE);
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_LEVEL_POPUP && o.eff_p1 == 0xFFFFu);

        /* Release, move down to HARD (idx 2), confirm with Circle */
        in.raw_p0 = 0xFFFFu;
        vscpu_step(&ctx, &in);
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_DOWN);
        vscpu_step(&ctx, &in);
        assert(ctx.cpu_level_idx == 2 && vscpu_skill_for_level(ctx.cpu_level_idx) == 85);

        in.raw_p0 = 0xFFFFu;
        vscpu_step(&ctx, &in);
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CIRCLE);
        o = vscpu_step(&ctx, &in);
        assert(ctx.replay_t == 1);

        /* Replay 10 polls -> enters Stage Select */
        in.raw_p0 = 0xFFFFu;
        int saw_circle = 0;
        for (int t = 1; t <= 10; ++t) {
            o = vscpu_step(&ctx, &in);
            if (o.eff_p1 == (uint16_t)(0xFFFFu & ~VSCPU_B_CIRCLE)) ++saw_circle;
        }
        assert(saw_circle == 6 && ctx.state == VSCPU_STAGE);

        /* Match -> CPU victory dance skip via P1 Start */
        in.screen = VSCPU_SCR_MATCH;
        in.match_winner = 2;
        in.match_state = 6;
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_START);
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_MATCH && o.eff_p1 == (uint16_t)(0xFFFFu & ~VSCPU_B_START));

        /* Return to Charsel -> back to VSCPU_PICK_P1 */
        in.screen = VSCPU_SCR_CHARSEL;
        in.p1_state = 1; in.p2_state = 1; in.raw_p0 = 0xFFFFu;
        vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_PICK_P1);
    }

    /* 3. Critical Cross rules */
    vscpu_init(&ctx, 1);
    {
        VsCpuInput in = base_in();
        vscpu_step(&ctx, &in);
        in.p1_state = 3; vscpu_step(&ctx, &in); /* -> PICK_RIVAL */

        /* Cross with p2_state == 1 and popup closed -> MUST go to Port 0, NEVER Port 1 */
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CROSS);
        VsCpuOutput o = vscpu_step(&ctx, &in);
        assert(o.eff_p0 == (uint16_t)(0xFFFFu & ~VSCPU_B_CROSS));
        assert(o.eff_p1 == 0xFFFFu);
        /* Next poll before 007.dbi lowers p1_state: must STILL hold Cross on Port 0 */
        in.raw_p0 = 0xFFFFu;
        o = vscpu_step(&ctx, &in);
        assert(o.eff_p0 == (uint16_t)(0xFFFFu & ~VSCPU_B_CROSS) && o.eff_p1 == 0xFFFFu);
        /* Once 007.dbi lowers p1_state < 3, returns to VSCPU_PICK_P1 */
        in.p1_state = 1;
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_PICK_P1);

        /* Stage cancel fix */
        in.raw_p0 = 0xFFFFu; vscpu_step(&ctx, &in);
        in.cs_phase = 3;
        in.raw_p0 = (uint16_t)(0xFFFFu & ~VSCPU_B_CROSS);
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_STAGE && o.stage_cancel_fix == 1);
    }

    /* 4. P2 Start takeover, rematch persistence, Select hand-back, Main Menu reset */
    vscpu_init(&ctx, 1);
    {
        VsCpuInput in = base_in();
        vscpu_step(&ctx, &in);
        in.raw_p1 = (uint16_t)(0xFFFFu & ~VSCPU_B_START);
        VsCpuOutput o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_HUMAN_2P && o.want_vram_cpu == 0 && o.eff_p1 == 0xFFFFu);

        /* Match & return to Charsel -> remembers HUMAN_2P */
        in.raw_p1 = 0xFFFFu;
        in.screen = VSCPU_SCR_MATCH;
        vscpu_step(&ctx, &in);
        in.screen = VSCPU_SCR_CHARSEL;
        vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_HUMAN_2P);

        /* P2 Select hands back to CPU */
        in.raw_p1 = (uint16_t)(0xFFFFu & ~VSCPU_B_SELECT);
        o = vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_PICK_P1 && o.want_vram_cpu == 1);

        /* Main Menu resets to INACTIVE */
        in.raw_p1 = 0xFFFFu;
        in.screen = VSCPU_SCR_MAIN_MENU;
        vscpu_step(&ctx, &in);
        assert(ctx.state == VSCPU_INACTIVE);
    }

    printf("test_vs_cpu_logic: ALL PASSED\n");
    return 0;
}
