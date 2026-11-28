/* Run the real registered callbacks. Include the TU to observe the private
 * load latch without mocking it or running the unrelated HUD drawing path. */
#include <assert.h>
#include <stdlib.h>
#include "bag2jp_bag1_versions.c"

#define RAM_BASE 0x80000000u
#define TABLE 0x8005D418u
#define READ_SITE 0x8001F8A4u
#define READ_WORD 0x8C900008u
#define P1_ACTOR 0x80100000u
#define P2_ACTOR 0x80104000u
#define SOLO_FEVER 21u
#define DUET_FEVER 39u
#define COMET 2u

static uint8_t ram[2u * 1024u * 1024u];
static const char* model_region;
static PSXModActivationCallback activate, restore;
static PSXModVBlankCallback vblank;
static PSXModFunctionEntryCallback pack_read;

static uint8_t* span(uint32_t address, unsigned length) {
    assert(address >= RAM_BASE && address - RAM_BASE <= sizeof ram - length);
    return ram + (address - RAM_BASE);
}

uint8_t psx_mod_read_byte(uint32_t address) { return *span(address, 1); }
uint16_t psx_mod_read_half(uint32_t address) {
    const uint8_t* p = span(address, 2);
    assert(!(address & 1u));
    return (uint16_t)(p[0] | p[1] << 8);
}
uint32_t psx_mod_read_word(uint32_t address) {
    const uint8_t* p = span(address, 4);
    assert(!(address & 3u));
    return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
void psx_mod_write_byte(uint32_t address, uint8_t value) { *span(address, 1) = value; }
void psx_mod_write_half(uint32_t address, uint16_t value) {
    uint8_t* p = span(address, 2);
    assert(!(address & 1u));
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}
void psx_mod_write_word(uint32_t address, uint32_t value) {
    uint8_t* p = span(address, 4);
    assert(!(address & 3u));
    for (unsigned i = 0; i < 4; ++i) p[i] = (uint8_t)(value >> (i * 8));
}

const char* SDL_GetBasePath(void) { return "/dev/null/"; } /* No runtime log on disk. */

/* No CAUGHT events or renderer in this host fixture. */
uint32_t bag2jp_gaso_caught_hits(uint32_t side) { assert(side < 2); return 0; }
uint32_t bag2jp_gaso_caught_epoch(void) { return 0; }
uint32_t bag2jp_gaso_caught_epoch_hits(uint32_t side) { assert(side < 2); return 0; }
int bag2jp_gaso_caught_owns_slot1(uint32_t side, uint32_t actor) {
    (void)side; (void)actor; abort(); /* A Frida-only scenario must never enter this path. */
}
int psx_mod_display_pixel_aspect(uint32_t* numerator, uint32_t* denominator) {
    (void)numerator; (void)denominator; abort();
}

int psx_mod_current_option_value(const char* id, char* out, uint32_t size) {
    return snprintf(out, size, "%s", strcmp(id, "frida_p2") == 0 ? "bag1" : "bag2");
}
int psx_mod_option_value(const char* package, const char* feature, const char* id,
                         char* out, uint32_t size) {
    assert(strcmp(package, "bag2jp.content.bag1-visuals") == 0);
    assert(strcmp(feature, "regional") == 0);
    assert(strcmp(id, "models") == 0 || strcmp(id, "stages") == 0);
    /* Opposite model and stage settings detect a mix-up between the two options. */
    const char* stage_region = strcmp(model_region, "japanese") == 0 ? "international" : "japanese";
    return snprintf(out, size, "%s", strcmp(id, "models") == 0 ? model_region : stage_region);
}

static void check_plugin(const char* id) { assert(strcmp(id, "bag2jp.bag1_versions") == 0); }
int psx_mod_register_instruction_plugin(const char* id, uint32_t address,
                                        uint32_t expected, PSXModFunctionEntryCallback cb) {
    check_plugin(id);
    if (address == READ_SITE) {
        assert(expected == READ_WORD && !pack_read);
        pack_read = cb;
    }
    return 1;
}
int psx_mod_register_activation_plugin(const char* id, PSXModActivationCallback cb) {
    check_plugin(id); activate = cb; return 1;
}
int psx_mod_register_vblank_plugin(const char* id, PSXModVBlankCallback cb) {
    check_plugin(id); vblank = cb; return 1;
}
int psx_mod_register_savestate_plugin(const char* id, PSXModActivationCallback cb) {
    check_plugin(id); assert(!restore); restore = cb; return 1;
}
int psx_mod_register_session_reset_plugin(const char* id, PSXModActivationCallback cb) {
    check_plugin(id); assert(cb); return 1;
}
int psx_mod_register_option_changed_plugin(const char* id, PSXModOptionChangedCallback cb) {
    check_plugin(id); assert(cb); return 1;
}

static uint32_t df2(unsigned entry) { return TABLE + 8u + 8u * entry; }

static const B1AltEntry* indexed(unsigned entry, unsigned kind) {
    for (unsigned i = 0; i < sizeof b1_alt_entries / sizeof b1_alt_entries[0]; ++i) {
        const B1AltEntry* row = &b1_alt_entries[i];
        if (row->entry != entry) continue;
        assert(row->chr == COMET && row->kind == kind);
        assert(row->alt_size && row->jp_size);
        assert(row->off != row->alt_off && row->off != row->jp_off);
        return row;
    }
    fprintf(stderr, "Missing Frida entry %u\n", entry);
    abort();
}

enum Route { STOCK, USA, JP };

static void expect_route(const B1AltEntry* row, enum Route route) {
    uint32_t size = row->size, off = row->off;
    if (route == USA) { off = row->alt_off; size = row->alt_size; }
    if (route == JP) { off = row->jp_off; size = row->jp_size; }
    if (psx_mod_read_word(df2(row->entry)) != off || psx_mod_read_word(df2(row->entry) + 4u) != size) {
        fprintf(stderr, "DF2_ entry %u, route %d: got %08x/%u, expected %08x/%u\n",
                row->entry, route, psx_mod_read_word(df2(row->entry)),
                psx_mod_read_word(df2(row->entry) + 4u), off, size);
        abort();
    }
}

static void read_pack(unsigned entry) {
    struct CPUState cpu = {0};
    cpu.gpr[4] = df2(entry) - 8u; /* The native lw reads the offset at a0+8. */
    pack_read(&cpu, READ_SITE);
}

int main(int argc, char** argv) {
    (void)bag2jp_strike_shot_tick; /* Legacy helper included but not called by versions.c. */
    assert(argc == 2);
    model_region = argv[1];
    assert(strcmp(model_region, "international") == 0 || strcmp(model_region, "japanese") == 0);
    const enum Route regional = strcmp(model_region, "japanese") == 0 ? JP : USA;
    const unsigned p1[] = {57, 93, 129, 165}; /* Packs/models, costumes A/B. */
    const unsigned p2[] = {58, 94, 130, 166};
    const unsigned p1_packs[] = {57, 129};
    const unsigned p2_packs[] = {58, 130};
    const B1AltEntry* fever = indexed(SOLO_FEVER, 2);
    assert(activate && vblank && pack_read && restore);
    activate();
    assert(bag2jp_bag1_has_version(COMET));
    assert(!bag2jp_bag1_get_version(COMET, 0) && bag2jp_bag1_get_version(COMET, 1));

    psx_mod_write_word(0x8005D410u, TABLE);
    psx_mod_write_word(TABLE, 0x5F324644u);
    psx_mod_write_word(TABLE + 4u, 210u);
    for (unsigned i = 0; i < sizeof b1_alt_entries / sizeof b1_alt_entries[0]; ++i) {
        const B1AltEntry* row = &b1_alt_entries[i];
        psx_mod_write_word(df2(row->entry), row->off);
        psx_mod_write_word(df2(row->entry) + 4u, row->size);
    }
    /* Duet is not part of this import. Use a stock sentinel to detect any write. */
    psx_mod_write_word(df2(DUET_FEVER), 0x123400u);
    psx_mod_write_word(df2(DUET_FEVER) + 4u, 0x5678u);
    psx_mod_write_word(READ_SITE - 4u, 0x3C028006u);
    psx_mod_write_word(READ_SITE, READ_WORD);
    psx_mod_write_word(READ_SITE + 4u, 0x8C92000Cu);

    /* Mixed mirror: same stock character ID, but only P2 selected BAG1. */
    psx_mod_write_word(0x8005E6A0u, COMET);
    psx_mod_write_word(0x8005E6A4u, COMET);
    psx_mod_write_half(0x8005D2C4u, 2u);
    psx_mod_write_byte(0x80089250u, COMET);
    psx_mod_write_byte(0x80089251u, COMET);
    psx_mod_write_word(0x8005F808u, P1_ACTOR);
    psx_mod_write_word(0x8005F810u, P2_ACTOR);
    psx_mod_write_byte(P1_ACTOR + 4u, COMET);
    psx_mod_write_byte(P2_ACTOR + 4u, COMET);

    psx_mod_write_word(0x80089254u, P1_ACTOR);
    vblank();
    expect_route(fever, STOCK);
    psx_mod_write_word(0x80089254u, P2_ACTOR);
    vblank();
    expect_route(fever, regional);
    for (unsigned i = 0; i < sizeof p1 / sizeof p1[0]; ++i) {
        expect_route(indexed(p1[i], 0), STOCK);
        const B1AltEntry* row = indexed(p2[i], 1);
        assert(row->alt_off != row->jp_off); /* Distinct regional packs and models. */
        expect_route(row, regional);
    }

    /* DF2_ rewrites are not reads. Only the native pack hook sets the latch. */
    for (unsigned i = 0; i < sizeof p2_packs / sizeof p2_packs[0]; ++i) {
        assert(!b1load_hud_loaded_alt(p2_packs[i]));
        read_pack(p1_packs[i]);
        assert(!b1load_hud_loaded_alt(p1_packs[i]));
        read_pack(p2_packs[i]);
        assert(b1load_hud_loaded_alt(p2_packs[i]));
        assert(!b1load_hud_loaded_alt(p1_packs[i]));
    }
    psx_mod_write_word(0x80089254u, P1_ACTOR);
    vblank();
    expect_route(fever, STOCK); /* Restore original offset AND size after P2 Fever. */
    assert(psx_mod_read_word(df2(DUET_FEVER)) == 0x123400u);
    assert(psx_mod_read_word(df2(DUET_FEVER) + 4u) == 0x5678u);

    bag2jp_bag1_set_version(COMET, 1, 0);
    vblank();
    for (unsigned i = 0; i < sizeof p2_packs / sizeof p2_packs[0]; ++i) {
        expect_route(indexed(p2_packs[i], 1), STOCK);
        assert(b1load_hud_loaded_alt(p2_packs[i])); /* What was last loaded is unchanged. */
    }
    read_pack(p2_packs[0]);
    assert(!b1load_hud_loaded_alt(p2_packs[0]));
    assert(b1load_hud_loaded_alt(p2_packs[1]));
    restore();
    assert(!b1load_hud_loaded_alt(p2_packs[1]));
    puts("Frida packs/models, mixed-mirror solo Fever and registered load latch: OK");
    return 0;
}
