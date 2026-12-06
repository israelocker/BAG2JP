/* Host test for the SOUNDTRACKS SYNC acceleration helper.
 * cc -I mods-src/bag2jp.feature.mods-menu tools/test/test_soundtracks_sync.c -o t && ./t */
#include <stdio.h>
#include "bag2jp_soundtracks_sync.h"

static int fails;
static void check(int ok, const char *what) {
    printf("%s %s\n", ok ? "ok  " : "FAIL", what);
    if (!ok) fails++;
}

int main(void) {
    StSyncRepeat r = {0, 0};
    int v = 0, f;
    v = st_sync_step(&r, 1, v);
    check(v == 10, "press adds 10 ms");
    for (f = 1; f < ST_SYNC_DELAY; f++) v = st_sync_step(&r, 1, v);
    check(v == 10, "no repeat before delay");
    for (; f < ST_SYNC_FAST_AFTER; f++) v = st_sync_step(&r, 1, v);
    /* repeats at held 18,24,...,114 -> 17 */
    check(v == 10 + 17 * 10, "slow repeat during first 2 s");
    v = st_sync_step(&r, 1, v);
    check(v == 180 + 100, "fast 100 ms per frame after 2 s");
    v = st_sync_step(&r, 0, v);
    v = st_sync_step(&r, 1, v);
    check(v == 290, "release returns to slow");
    v = 4990;
    r.dir = 0;
    v = st_sync_step(&r, 1, v);
    v = st_sync_step(&r, 1, v);
    check(v == 5000, "clamp at +5000");
    r.dir = 0; r.held = 0;
    v = -4995;
    for (f = 0; f < 300; f++) v = st_sync_step(&r, -1, v);
    check(v == -5000, "clamp at -5000");
    printf(fails ? "FAILED %d\n" : "ALL PASS\n", fails);
    return fails != 0;
}
