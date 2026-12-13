/* Clock agreement for online play (plan online-predict-correct, phase 1).
 *
 * Pure arithmetic, no game access: bag2jp_netsync.c feeds it the song clock
 * (0x800892EC, one unit per VSync) and the ping, and tools/test/netsync_clock_harness.c
 * exercises it on the host.
 *
 * The song clock counts frames, so every value here is in frames. A ping of rtt_ms
 * spans ns_clock_rtt_frames(rtt_ms) frames; one way is half of that.
 *
 * Owner rules that this file must keep testable:
 *   - no jumps: a correction is at most one frame (ns_clock_correction returns -1/0/1);
 *   - no wait while the clocks are agreed (ns_clock_wait_max returns 0 only when the
 *     skew is known and within NS_CLOCK_LIMIT frames).
 */
#ifndef BAG2JP_NETSYNC_CLOCK_H
#define BAG2JP_NETSYNC_CLOCK_H

#include <stdint.h>

#define NS_CLOCK_ALIGN 2   /* frames of skew still accepted (plan: correct when > 2) */
#define NS_CLOCK_LIMIT 8   /* beyond this skew the bar wait stays as a safety net */
#define NS_CLOCK_STALE 600 /* frames without an M_CLOCK report after which the skew is unknown */

/* Frames in a millisecond round trip (one frame per 16.67 ms, rounded up, no overflow). */
static inline int32_t ns_clock_rtt_frames(int32_t rtt_ms) {
    if (rtt_ms <= 0) return 0;
    return rtt_ms / 17 + (rtt_ms % 17 != 0);
}

/* Plan 1.2, start frame. The host announces: "the song starts at my vblank `start`,
 * counted when I sent this from vblank `host_vblank`". The guest receives it at its
 * own vblank `guest_vblank`; the host has advanced about half a round trip since it
 * sent, so the same instant is guest_vblank + (start - host_vblank - half). */
static inline int32_t ns_clock_start_frame(int32_t host_vblank, int32_t start,
                                           int32_t guest_vblank, int32_t rtt_ms) {
    const int32_t half = ns_clock_rtt_frames(rtt_ms) / 2;
    return guest_vblank + (start - (host_vblank + half));
}

/* Plan 1.3, skew in frames, positive when this PC is ahead of the other. Their clock
 * `their_clock` was read one way (`rtt/2`) before it arrived, so it is now about
 * their_clock + half. */
static inline int32_t ns_clock_skew(int32_t their_clock, int32_t my_clock, int32_t rtt_ms) {
    const int32_t half = ns_clock_rtt_frames(rtt_ms) / 2;
    return my_clock - (their_clock + half);
}

/* Short bar wait kept while the clock is agreed and prediction is on (plan 1.4 allows a
 * short safety wait): the real step arrives about half a round trip after our close, plus
 * any skew we are ahead, so both must fit before the bar closes. Never above the safety. */
static inline int ns_clock_short_wait(int32_t rtt_ms, int32_t skew, int safety) {
    int w = (int)(ns_clock_rtt_frames(rtt_ms) / 2) + (skew > 0 ? (int)skew : 0) + 2;
    if (w > safety) w = safety;
    if (w < 0) w = 0;
    return w;
}

/* Plan 1.3, one correction. Positive skew (ahead) holds the song clock one frame,
 * negative (behind) advances it one. Exactly at the threshold nothing changes. */
static inline int32_t ns_clock_correction(int32_t skew) {
    if (skew > NS_CLOCK_ALIGN) return -1;
    if (skew < -NS_CLOCK_ALIGN) return 1;
    return 0;
}

/* A clock report is only trusted while it is fresh: no report for `stale` frames
 * means the skew is unknown again and the safety wait returns. */
static inline int ns_clock_fresh(uint32_t now, uint32_t at, uint32_t stale) {
    return now - at < stale;
}

/* Plan 1.4, bar wait. With the clock agreed (known and within the limit) a bar never
 * waits; otherwise the existing safety wait stays. `sync_on` 0 keeps today's
 * behaviour untouched. */
static inline int32_t ns_clock_wait_max(int sync_on, int known, int32_t skew, int32_t safety) {
    if (!sync_on || !known) return safety;
    if (skew > NS_CLOCK_LIMIT || skew < -NS_CLOCK_LIMIT) return safety;
    return 0;
}

#endif
