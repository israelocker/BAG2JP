/* Host checks for the netsync step prediction (bag2jp_netsync_predict.h). */
#include <assert.h>
#include <stdint.h>

#include "bag2jp_netsync_predict.h"

int main(void) {
    /* a prediction carries the command id as a neutral hit */
    assert(ns_step_result(0, 0, 0x10) == 0x10);
    /* a prediction is never an attack, even when the command id collides with the attack ids */
    assert(ns_step_result(0, 0, NS_RESULT_ATTACK) == 0);
    assert(ns_step_result(0, 0, NS_RESULT_DODGE) == 0);
    /* the real step keeps its result, attacks included: attacks only come from real steps */
    assert(ns_step_result(1, NS_RESULT_ATTACK, 0x10) == NS_RESULT_ATTACK);
    assert(ns_step_result(1, NS_RESULT_DODGE, 0x10) == NS_RESULT_DODGE);
    assert(ns_step_result(1, 0x20, 0x10) == 0x20);
    /* exhaustive: no predicted result is ever an attack */
    for (uint32_t c = 0; c <= 0xFFFF; c++)
        assert(!ns_result_is_attack(ns_step_result(0, 0, (uint16_t)c)));
    /* 2.3 safe window: correct bar X - 4 with the totals of M_STEP(X) only after this PC
     * resolved X - 4 and while it has not moved past X */
    assert(ns_correction_now(1, 12, 12, 16) == 1);    /* resolved 12, step for 16 arrives */
    assert(ns_correction_now(1, 12, 16, 16) == 1);    /* 16 already closing: normal case */
    assert(ns_correction_now(1, 12, 8, 16) == 0);     /* 12 not resolved yet */
    assert(ns_correction_now(1, 12, 20, 16) == 0);    /* past 16: would revert later bars */
    assert(ns_correction_now(0, 12, 16, 16) == 0);    /* never predicted */
    assert(ns_correction_now(1, 12, 16, 20) == 0);    /* not the next step */
    assert(ns_correction_now(1, 268, 268, 272) == 1); /* ring index reused: bars still match */
    /* the classifier matches the game's attack and dodge ids */
    assert(ns_result_is_attack(NS_RESULT_ATTACK) && ns_result_is_attack(NS_RESULT_DODGE));
    assert(!ns_result_is_attack(0) && !ns_result_is_attack(0x10));
    /* the decision table: predict only without a real step, on a bar with steps, when on */
    assert(ns_should_predict(0, 1, 1));      /* no step in time */
    assert(!ns_should_predict(1, 1, 1));     /* step on time */
    assert(!ns_should_predict(0, 0, 1));     /* bar without steps: both PCs stay "nothing" */
    assert(!ns_should_predict(0, 1, 0));     /* switch off */
    /* 3.2 pose: arm only when the ring slot still holds this bar's prediction and the real
     * step was judged a miss (result 0) */
    assert(ns_pose_arm_due(1, 12, 12, 0));            /* predicted hit -> real miss */
    assert(!ns_pose_arm_due(1, 8, 12, 0));            /* stale ring slot: prediction of another bar */
    assert(!ns_pose_arm_due(0, 12, 12, 0));           /* no prediction */
    assert(!ns_pose_arm_due(1, 12, 12, -1));          /* "nothing": bar without steps / not judged */
    assert(!ns_pose_arm_due(1, 12, 12, NS_RESULT_ATTACK));  /* real attack */
    assert(!ns_pose_arm_due(1, 12, 12, NS_RESULT_DODGE));   /* real dodge */
    assert(!ns_pose_arm_due(1, 12, 12, 0x10));        /* other judged result */
    /* 3.2 pose window: a plain countdown, active while frames remain */
    assert(ns_pose_active(30));
    assert(ns_pose_active(1));
    assert(!ns_pose_active(0));              /* no window armed */
    assert(!ns_pose_active(-1));             /* never wraps positive */
    return 0;
}
