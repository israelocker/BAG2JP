/* Prediction of the other side's step (phase 2.2 of plans/pending/online-predict-correct-plan.md).
 *
 * Owner rule: a predicted step NEVER triggers an attack. The hook NS_SITE runs after the game
 * has already assigned its own attack/dodge result (jp005 L5569/5573), so a prediction written
 * there cannot create one; on top of that, this code forces the attack bits to zero.
 *
 * Pure helpers only: included by bag2jp_netsync.c and exercised by
 * tools/test/netsync_predict_harness.c. */
#ifndef BAG2JP_NETSYNC_PREDICT_H
#define BAG2JP_NETSYNC_PREDICT_H

#include <stdint.h>

/* Attack and dodge results the game assigns to a judged step. */
#define NS_RESULT_ATTACK 0x6E
#define NS_RESULT_DODGE  0xAA

static inline int ns_result_is_attack(uint16_t r) {
    return r == NS_RESULT_ATTACK || r == NS_RESULT_DODGE;
}

/* Result written for one side: the real step's result when it arrived, otherwise a neutral
 * hit carrying the command of that side. A prediction is never an attack, even if the
 * command id collides with the attack values. */
static inline uint16_t ns_step_result(int have_real, uint16_t real, uint16_t command) {
    if (have_real) return real;
    return ns_result_is_attack(command) ? 0 : command;
}

/* Phase 2.3 safe window: the M_STEP of bar X carries the sender's totals taken when it
 * closed X, i.e. after it resolved X - 4. Applying them is safe once this PC also resolved
 * that bar (the gate stores its snapshot before NS_FN_CLOSE) and while this PC has not
 * moved past X: a step that arrives after X was released would revert later bars. The
 * normal case is that the step arrives during X's own close (the gate already snapped its
 * totals), so requiring X to still be open would reject every correction. */
static inline int ns_correction_now(int predicted, int pred_bar, int resolved_bar,
                                    int incoming_bar) {
    if (!predicted || incoming_bar != pred_bar + 4) return 0;
    return resolved_bar >= pred_bar && resolved_bar <= incoming_bar;
}

/* Whether to write a predicted step for one side: only when the real step is missing, the
 * bar actually has steps (a bar with none stays "nothing", result -1, on both PCs) and the
 * test switch is on. */
static inline int ns_should_predict(int have_real, int bar_has_steps, int mode_on) {
    return !have_real && bar_has_steps && mode_on;
}

/* Phase 3.2: the predicted hit of a bar arrived as a real miss, so the rival's failure pose
 * is forced for a short window to cut the predicted animation at the next safe point.
 * Arm only when the ring slot still holds the prediction of this bar (the slot is reused
 * every 64 bars) and the real step was judged a miss (result 0). Attack and dodge
 * (0x6E/0xAA) and "nothing" (-1: a bar without steps, or a step not judged) never arm it. */
static inline int ns_pose_arm_due(int pred_on, int pred_bar, int step_bar, int real_result) {
    return pred_on && pred_bar == step_bar && real_result == 0;
}

/* Whether the forced-pose window is still open. left is the remaining frames, counted down
 * by the caller; a plain countdown has no vblank wrap to get wrong. */
static inline int ns_pose_active(int left) {
    return left > 0;
}

#endif
