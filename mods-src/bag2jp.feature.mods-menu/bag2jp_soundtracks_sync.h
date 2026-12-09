/* SOUNDTRACKS SYNC bar acceleration (pure, host-tested by
 * tools/test/test_soundtracks_sync.c). One call per frame with the held
 * direction (-1 left, +1 right, 0 none); returns the new value.
 * Slow phase: 10 ms on press, then auto-repeat 10 ms every ST_SYNC_REPEAT
 * frames after ST_SYNC_DELAY frames. After ST_SYNC_FAST_AFTER frames held
 * (2 s at 60 Hz): 100 ms per frame. Releasing returns to the slow phase. */
#ifndef BAG2JP_SOUNDTRACKS_SYNC_H
#define BAG2JP_SOUNDTRACKS_SYNC_H

#define ST_SYNC_MIN (-5000)
#define ST_SYNC_MAX 5000
#define ST_SYNC_STEP 10
#define ST_SYNC_FAST_STEP 20
#define ST_SYNC_DELAY 18
#define ST_SYNC_REPEAT 4
#define ST_SYNC_MED_AFTER 60
#define ST_SYNC_FAST_AFTER 120
#define ST_SYNC_TURBO_AFTER 180

typedef struct { int dir, held; } StSyncRepeat;

static int st_sync_step(StSyncRepeat *r, int dir, int value) {
    int step = 0;
    if (dir != r->dir) { r->dir = dir; r->held = 0; }
    if (!dir) return value;
    if (r->held == 0) step = ST_SYNC_STEP;
    else if (r->held >= ST_SYNC_TURBO_AFTER) step = ST_SYNC_FAST_STEP;
    else if (r->held >= ST_SYNC_FAST_AFTER) step = ST_SYNC_STEP;
    else if (r->held >= ST_SYNC_MED_AFTER && (r->held - ST_SYNC_MED_AFTER) % 2 == 0)
        step = ST_SYNC_STEP;
    else if (r->held >= ST_SYNC_DELAY && (r->held - ST_SYNC_DELAY) % ST_SYNC_REPEAT == 0)
        step = ST_SYNC_STEP;
    r->held++;
    value += dir * step;
    return value < ST_SYNC_MIN ? ST_SYNC_MIN : (value > ST_SYNC_MAX ? ST_SYNC_MAX : value);
}

#endif
