/* BAG2 JP combat overlay 005, FUN_80093de0: adjust only the current sprite.
 * Never patch shared descriptors: mixed BAG1/BAG2 sides use them too.
 * Native BAG2 glyph indices use the game's shared HUD CLUT, not body CLUTs.
 * Experimental until recorded mixed-side and regional acceptance passes. */
#ifndef BAG2JP_BAG1_HUD_H
#define BAG2JP_BAG1_HUD_H

#include <stdint.h>
#include "bag2jp_bag1_load_latch.h"

#define B1HUD_WIDTH 69u
#define B1HUD_HEIGHT 7u

typedef struct {
    uint32_t chr, pack, stock_u, stock_v[2], stock_width, u, v, width;
} B1HudLabel;

static const B1HudLabel b1hud_labels[] = {
    { 9u, 53u, 32u, {112u, 112u}, 45u, 0u, 0u, B1HUD_WIDTH },
    { 2u, 57u, 0u, {124u, 160u}, 79u, 128u, 244u, 67u },
};

int bag2jp_bag1_get_version(int chr, int side);

static int b1hud_ram(uint32_t address, uint32_t bytes) {
    return address >= 0x80010000u && address <= 0x80800000u - bytes;
}

static void b1hud_sprite_hook(struct CPUState* cpu, uint32_t address) {
    if (!cpu || address != 0x80093F6Cu) return;
    /* Registers are callee-preserved at the instruction after SetSprt's caller.
     * Fingerprint both the site and preceding JAL/delay store, since other
     * overlays reuse this address. The framework still executes original LUI. */
    if (psx_mod_read_word(address) != 0x3C0400FFu
        || psx_mod_read_word(address - 8u) != 0x0C012649u
        || psx_mod_read_word(address - 4u) != 0xA6220012u) return;
    const uint32_t side = cpu->gpr[20] - 0x8005E6CCu;
    if (side > 1u) return;
    const uint32_t dancer = psx_mod_read_word(0x8005F808u + side * 8u);
    if (!b1hud_ram(dancer, 8u)) return;
    const uint32_t chr = psx_mod_read_byte(dancer + 4u);
    const B1HudLabel* label = 0;
    for (unsigned i = 0; i < sizeof b1hud_labels / sizeof b1hud_labels[0]; ++i) {
        if (b1hud_labels[i].chr == chr) label = &b1hud_labels[i];
    }
    if (!label || bag2jp_bag1_get_version((int)chr, (int)side) != 1) return;
    const uint32_t costume = psx_mod_read_byte(dancer + 6u);
    /* The pack actually read, not the per-frame DF2_ table: see the load latch. */
    if (costume > 1u || !b1load_hud_loaded_alt(label->pack + side + costume * 72u)) return;
    const uint32_t descriptor = 0x8009E6A0u + chr * 6u + costume * 0x6Cu;
    const uint32_t stock_v = label->stock_v[costume];
    if (cpu->gpr[19] != descriptor
        || psx_mod_read_word(descriptor) != (label->stock_u | stock_v << 8 | label->stock_width << 16 | B1HUD_HEIGHT << 24)
        || psx_mod_read_half(descriptor + 4u) != 1u) return;
    const uint32_t sprite = cpu->gpr[17], texture = cpu->gpr[18];
    const uint32_t textures = psx_mod_read_word(0x80053544u + (side * 19u + chr) * 4u);
    if (!b1hud_ram(sprite, 20u) || !b1hud_ram(textures, 96u)
        || texture != textures + 48u
        || sprite + 20u != psx_mod_read_word(0x80051A88u)) return;
    const uint32_t u = psx_mod_read_byte(texture + 14u);
    const uint32_t v = psx_mod_read_byte(texture + 15u);
    const uint32_t label_u = u + label->u, label_v = v + label->v;
    if (label_u + label->width > 256u || label_v + B1HUD_HEIGHT > 256u
        || psx_mod_read_half(sprite + 16u) != label->stock_width
        || psx_mod_read_half(sprite + 18u) != B1HUD_HEIGHT
        || psx_mod_read_byte(sprite + 12u) != ((u + label->stock_u) & 255u)
        || psx_mod_read_byte(sprite + 13u) != ((v + stock_v) & 255u)) return;
    /* Right-side native X already subtracts stock width. Keep its right edge. */
    const int32_t x = (int16_t)psx_mod_read_half(sprite + 8u);
    psx_mod_write_half(sprite + 8u, (uint16_t)(x + ((int32_t)label->stock_width - (int32_t)label->width) * (int32_t)side));
    psx_mod_write_byte(sprite + 12u, (uint8_t)label_u);
    psx_mod_write_byte(sprite + 13u, (uint8_t)label_v);
    psx_mod_write_half(sprite + 16u, label->width);
    psx_mod_write_half(sprite + 18u, B1HUD_HEIGHT);
}

#endif
