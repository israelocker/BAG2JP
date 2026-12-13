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
    /* 2.3 one-step delay: the M_STEP of bar X carries totals taken after X - 4 resolved */
    assert(ns_delayed_correction_due(1, 12, 12, 16) == 1);
    assert(ns_delayed_correction_due(1, 12, 8, 16) == 0);    /* this PC has not resolved 12 yet */
    assert(ns_delayed_correction_due(1, 12, 12, 12) == 0);   /* same-bar snapshot is pre-resolve */
    assert(ns_delayed_correction_due(0, 12, 12, 16) == 0);   /* never predicted */
    assert(ns_delayed_correction_due(1, 268, 268, 272) == 1); /* ring index reused: bars still match */
    /* the classifier matches the game's attack and dodge ids */
    assert(ns_result_is_attack(NS_RESULT_ATTACK) && ns_result_is_attack(NS_RESULT_DODGE));
    assert(!ns_result_is_attack(0) && !ns_result_is_attack(0x10));
    /* the decision table: predict only without a real step, on a bar with steps, when on */
    assert(ns_should_predict(0, 1, 1));      /* no step in time */
    assert(!ns_should_predict(1, 1, 1));     /* step on time */
    assert(!ns_should_predict(0, 0, 1));     /* bar without steps: both PCs stay "nothing" */
    assert(!ns_should_predict(0, 1, 0));     /* switch off */
    return 0;
}
