/* Closing Pose selection, independent of character origin. The native completion
 * test (8002CE28) distinguishes holding clips using raw motion byte 5. Choosing
 * a nonholding Pose here would eventually send the dancer back through WAIT. */
#ifndef BAG2JP_FINAL_POSE_H
#define BAG2JP_FINAL_POSE_H

#define FINAL_POSE_RAM_LOW       0x80010000u
#define FINAL_POSE_RAM_END       0x80800000u
#define FINAL_POSE_ACTOR_SIZE    0x155Cu
#define FINAL_POSE_FRAME_TABLE   0x828u /* Pointer to uint16 frame counts. */
#define FINAL_POSE_MOTION_TABLE  0x82Cu /* Pointer to raw motion pointers. */
#define FINAL_POSE_REQUEST_MAP   0x8005181Cu
#define FINAL_POSE_FIRST_REQUEST 101u
#define FINAL_POSE_LAST_REQUEST  102u
#define FINAL_POSE_HOLD_BYTE     5u
#define FINAL_POSE_HEADER_SIZE   12u
#define FINAL_POSE_P1_SITE       0x8009CA1Cu
#define FINAL_POSE_P2_SITE       0x8009CA58u
#define FINAL_POSE_P1_WORD       0xA4430018u /* sh v1,0x18(v0), JP overlay 005. */
#define FINAL_POSE_P2_WORD       0xA443003Cu /* sh v1,0x3c(v0). */
#define FINAL_POSE_WAIT_WORD     0x2403006Au
#define FINAL_POSE_WAIT_REQUEST  106u
#define FINAL_POSE_REQUEST_BASE  0x8005CF08u
#define FINAL_POSE_ROOT          0x8005D3D4u
#define FINAL_POSE_PHASE1        0x8005D3D8u
#define FINAL_POSE_PHASE2        0x8005D3DCu
#define FINAL_POSE_SUBPHASE      0x8005D3E0u
#define FINAL_POSE_PAUSED        0x8005D3E4u
#define FINAL_POSE_MODE          0x8005D2C4u
#define FINAL_POSE_ACTORS        0x8005F808u
#define FINAL_POSE_CTL           0x8005F820u
#define FINAL_POSE_CTL_STRIDE    0x4Cu

static int final_pose_span(uint32_t address, uint32_t size) {
    return address >= FINAL_POSE_RAM_LOW && size <= FINAL_POSE_RAM_END - FINAL_POSE_RAM_LOW &&
        address <= FINAL_POSE_RAM_END - size;
}

static uint32_t final_pose_request(uint32_t actor) {
    if ((actor & 3u) || !final_pose_span(actor, FINAL_POSE_ACTOR_SIZE)) return 0;
    const uint32_t frames = psx_mod_read_word(actor + FINAL_POSE_FRAME_TABLE);
    const uint32_t motions = psx_mod_read_word(actor + FINAL_POSE_MOTION_TABLE);
    if ((frames & 1u) || (motions & 3u)) return 0;
    for (uint32_t request = FINAL_POSE_FIRST_REQUEST; request <= FINAL_POSE_LAST_REQUEST; ++request) {
        const uint32_t map = FINAL_POSE_REQUEST_MAP + request;
        const uint32_t slot = (psx_mod_read_word(map & ~3u) >> ((map & 3u) * 8u)) & 0xFFu;
        if (slot == 0xFFu || !final_pose_span(frames, slot * 2u + 4u) ||
            !final_pose_span(motions, slot * 4u + 4u)) continue;
        const uint32_t frame_address = frames + slot * 2u;
        const uint32_t count = (psx_mod_read_word(frame_address & ~3u) >>
            ((frame_address & 2u) * 8u)) & 0xFFFFu;
        if (!count) continue;
        const uint32_t motion = psx_mod_read_word(motions + slot * 4u);
        if ((motion & 3u) || !final_pose_span(motion, FINAL_POSE_HEADER_SIZE)) continue;
        if ((psx_mod_read_word(motion + 4u) >> 8) & 0xFFu) return request;
    }
    return 0;
}

/* Only the native completed, nonholding-clip branch reaches these stores.
 * Holding Pose clips bypass that branch on following ticks, so no host latch
 * or animation restart is needed (also safe across guest savestate restores).
 * Subphase 3+ and later result requests are deliberately outside this seam. */
static uint32_t final_pose_closing_request(uint32_t site, uint32_t base, uint32_t request) {
    const uint32_t mode = psx_mod_read_word(FINAL_POSE_MODE);
    if (request != FINAL_POSE_WAIT_REQUEST || base != FINAL_POSE_REQUEST_BASE ||
        (mode != 1u && mode != 2u) || psx_mod_read_word(FINAL_POSE_PAUSED) ||
        psx_mod_read_word(FINAL_POSE_ROOT) != 19u ||
        psx_mod_read_word(FINAL_POSE_PHASE1) != 1u ||
        psx_mod_read_word(FINAL_POSE_PHASE2) != 4u ||
        psx_mod_read_word(FINAL_POSE_SUBPHASE) >= 3u) return request;
    uint32_t slot, word;
    if (site == FINAL_POSE_P1_SITE) { slot = 0; word = FINAL_POSE_P1_WORD; }
    else if (site == FINAL_POSE_P2_SITE) { slot = 2; word = FINAL_POSE_P2_WORD; }
    else return request;
    if (psx_mod_read_word(site) != word ||
        psx_mod_read_word(site - 4u) != FINAL_POSE_WAIT_WORD) return request;
    const uint32_t actor = psx_mod_read_word(FINAL_POSE_ACTORS + slot * 4u);
    if (!actor || psx_mod_read_word(FINAL_POSE_CTL + slot * FINAL_POSE_CTL_STRIDE) != actor)
        return request;
    const uint32_t pose = final_pose_request(actor);
    return pose ? pose : request;
}

#endif
