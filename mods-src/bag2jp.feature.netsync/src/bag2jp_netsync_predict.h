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
 * closed X, i.e. after it resolved X - 4. Applying them is safe only after this PC also
 * resolved that bar (the gate stores its snapshot before NS_FN_CLOSE) and before it
 * closes X. A prediction only exists after its gate resolved the bar, so a step that
 * arrives earlier is missed: the M_STEP resend is dropped by the ring slot. */
static inline int ns_correction_now(int predicted, int pred_bar, int resolved_bar,
                                    int incoming_bar, int target_closed) {
    if (!predicted || incoming_bar != pred_bar + 4 || target_closed) return 0;
    return resolved_bar >= pred_bar;
}

/* Whether to write a predicted step for one side: only when the real step is missing, the
 * bar actually has steps (a bar with none stays "nothing", result -1, on both PCs) and the
 * test switch is on. */
static inline int ns_should_predict(int have_real, int bar_has_steps, int mode_on) {
    return !have_real && bar_has_steps && mode_on;
}

#endif
