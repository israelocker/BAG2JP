/* Host harness for bag2jp_netsync_clock.h: start frame, skew, one-frame correction
 * and the bar wait. Pure arithmetic, no game bytes needed. */
#undef NDEBUG
#include <assert.h>
#include <stdio.h>

#include "bag2jp_netsync_clock.h"

int main(void) {
    /* Round trip to frames: none, one frame per started 17 ms. */
    assert(ns_clock_rtt_frames(-5) == 0);
    assert(ns_clock_rtt_frames(0) == 0);
    assert(ns_clock_rtt_frames(1) == 1);
    assert(ns_clock_rtt_frames(17) == 1);
    assert(ns_clock_rtt_frames(18) == 2);
    assert(ns_clock_rtt_frames(34) == 2);
    /* No signed overflow on a hostile ping value. */
    assert(ns_clock_rtt_frames(0x7fffffff) == 0x7fffffff / 17 + 1);

    /* Start frame: host sends at vblank 1000 for start 1030; guest receives at 500
     * with a 34 ms ping (half = 1 frame): 500 + (1030 - 1001) = 529. */
    assert(ns_clock_start_frame(1000, 1030, 500, 34) == 529);
    /* No ping known: no one-way correction. */
    assert(ns_clock_start_frame(1000, 1030, 500, -1) == 530);
    /* Negative margin: the agreed start is already behind the host's send point. */
    assert(ns_clock_start_frame(1000, 990, 500, 0) == 490);
    /* Odd frame count: the half round trip floors (3 frames -> 1). */
    assert(ns_clock_rtt_frames(51) == 3);
    assert(ns_clock_start_frame(1000, 1030, 500, 51) == 529);

    /* Skew: their clock 100 one frame ago reads as 101 here; ours 104 -> 3 ahead. */
    assert(ns_clock_skew(100, 104, 34) == 3);
    /* Exactly one frame apart: aligned, no correction. */
    assert(ns_clock_skew(100, 102, 34) == 1);
    /* Behind the other PC. */
    assert(ns_clock_skew(100, 96, 34) == -5);
    /* Unknown ping: no one-way correction, still signed correctly. */
    assert(ns_clock_skew(100, 96, -1) == -4);

    /* A report is only fresh for the configured window (wrap-safe subtraction). */
    assert(ns_clock_fresh(700, 101, 600) == 1);
    assert(ns_clock_fresh(700, 100, 600) == 0);
    assert(ns_clock_fresh(5, 0xfffffffc, 10) == 1);

    /* One-frame corrections only, threshold exactly 2 accepted. */
    assert(ns_clock_correction(0) == 0);
    assert(ns_clock_correction(2) == 0);
    assert(ns_clock_correction(3) == -1);
    assert(ns_clock_correction(-2) == 0);
    assert(ns_clock_correction(-3) == 1);
    assert(ns_clock_correction(1000) == -1);
    assert(ns_clock_correction(-1000) == 1);

    /* Bar wait: option off or skew unknown keeps the safety wait. */
    assert(ns_clock_wait_max(0, 1, 0, 36) == 36);
    assert(ns_clock_wait_max(1, 0, 0, 36) == 36);
    /* Agreed clock: no wait, up to the limit on both sides. */
    assert(ns_clock_wait_max(1, 1, 0, 36) == 0);
    assert(ns_clock_wait_max(1, 1, 8, 36) == 0);
    assert(ns_clock_wait_max(1, 1, -8, 36) == 0);
    /* Beyond the limit: safety wait again. */
    assert(ns_clock_wait_max(1, 1, 9, 36) == 36);
    assert(ns_clock_wait_max(1, 1, -9, 36) == 36);
    /* Safety value is not hard-coded. */
    assert(ns_clock_wait_max(1, 1, 9, 12) == 12);

    /* Short wait kept with prediction on: half RTT + skew ahead + 2, capped, never negative. */
    assert(ns_clock_short_wait(-1, 0, 36) == 2);   /* unknown RTT */
    assert(ns_clock_short_wait(0, 0, 36) == 2);
    assert(ns_clock_short_wait(34, 0, 36) == 3);   /* 2 frames RTT -> 1 + 2 */
    assert(ns_clock_short_wait(100, 0, 36) == 5);  /* 6 frames RTT -> 3 + 2 */
    assert(ns_clock_short_wait(34, 2, 36) == 5);   /* we are ahead: their step arrives later */
    assert(ns_clock_short_wait(34, -3, 36) == 3);  /* behind: no extra wait */
    assert(ns_clock_short_wait(100000, 8, 36) == 36);
    assert(ns_clock_short_wait(34, 0, 0) == 0);

    puts("netsync clock: rtt, start frame, skew, freshness, 1-frame correction, wait gate");
    return 0;
}
