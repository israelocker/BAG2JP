/* Host-only scaffolding. Production header and full callback are inserted by
 * test_ordered_attack_callback.py; never built into the game. */
#define _POSIX_C_SOURCE 200809L
/* The whole harness is assertions; never let a build flag turn it into a no-op. */
#ifdef NDEBUG
#error "ordered callback harness must not be built with NDEBUG"
#endif
#undef NDEBUG
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct CPUState { uint32_t gpr[32]; };
static FILE *s_log;
static int s_on = 1;
static uint32_t s_attack_frame = 100;
static unsigned writes, expected_side, under_attack;
static uint32_t bad_address, bad_value;
static const uint32_t guards[][2] = {
    {0x8004E2D8u, 0}, {0x8004E2DCu, 0}, {0x8005D3D4u, 18},
    {0x8005D2C4u, 1}, {0x8005D3D8u, 0}, {0x8005D3DCu, 2},
    {0x8009B084u, 0}, {0x8005E748u, 1}, {0x8005E77Au, 1},
    {0x8005E754u, 1}, {0x8005E786u, 1}
};

static uint32_t psx_mod_read_word(uint32_t address) {
    if (address == bad_address) return bad_value;
    switch (address) {
    case 0x8004E2D8u: return 0x54535542u;
    case 0x8004E2DCu: return 0x4D5F415Fu;
    case 0x8005D3D4u: return 19;
    case 0x8005D2C4u: return 2;
    case 0x8005D3D8u: return 1;
    case 0x8005D3DCu: return 3;
    case 0x8005D3E0u: return 25; /* Native accumulator is not ordered readiness. */
    case 0x8009B084u: return 0xAC510020u;
    case 0x8005E6A0u: return 0;
    case 0x8005E6A4u: return 1;
    case 0x8005E748u: case 0x8005E77Au:
    case 0x8005E754u: case 0x8005E786u: return 0;
    default: assert(!"unexpected guest word read"); return 0;
    }
}

static uint8_t psx_mod_read_byte(uint32_t address) {
    /* The callback must read the under-attack flag of its own side. Returning a
     * non-zero value for the other side turns a swapped read into a rejection. */
    return address == 0x80180030u + expected_side ? (uint8_t)under_attack : 0x7Fu;
}

static uint16_t psx_mod_read_half(uint32_t address) {
    (void)address;
    assert(!"ordered callback must not read defense input");
    return 0;
}

static void psx_mod_write_half(uint32_t address, uint16_t value) {
    const uint32_t offsets[] = {8, 12, 20};
    const uint16_t values[] = {0, 0, 0x6e};
    assert(address == 0x8005CF08u + expected_side * 0x24u + offsets[writes % 3]);
    assert(value == values[writes % 3]);
    ++writes;
}

/* PRODUCTION_HEADER */
/* PRODUCTION_CALLBACK */

static void invoke(struct CPUState *cpu, unsigned side, uint32_t frame) {
    expected_side = side;
    cpu->gpr[20] = side;
    cpu->gpr[21] = 0x8005CF08u + side * 0x24u;
    s_attack_frame = frame;
    at_attack_input(cpu, BAG2_ATTACK_INPUT_SITE);
}

int main(int argc, char **argv) {
    assert(argc == 2);
    const char *mode = argv[1];
    struct CPUState cpu = {{0}};
    cpu.gpr[20] = 0;
    cpu.gpr[21] = 0x8005CF08u;
    cpu.gpr[29] = 0x80180000u;
    FILE *log = tmpfile();
    assert(log);
    s_log = log;
    uint32_t address = BAG2_ATTACK_INPUT_SITE;
    if (!strcmp(mode, "address")) address += 4;
    else if (!strcmp(mode, "off")) s_on = 0;
    else if (!strcmp(mode, "no_log")) s_log = NULL;
    else if (!strcmp(mode, "under_attack")) under_attack = 1;
    else if (!strcmp(mode, "wrong_side")) {
        cpu.gpr[20] = 1; cpu.gpr[21] = 0x8005CF2Cu;
    } else if (!strcmp(mode, "invalid_side")) cpu.gpr[20] = 2;
    else if (!strcmp(mode, "wrong_input")) cpu.gpr[21] = 0x8005CF2Cu;
    else if (!strncmp(mode, "guard", 5)) {
        unsigned index = (unsigned)strtoul(mode + 5, NULL, 10);
        assert(index < sizeof guards / sizeof guards[0]);
        bad_address = guards[index][0]; bad_value = guards[index][1];
    } else assert(!strcmp(mode, "positive") || !strcmp(mode, "environment"));

    at_attack_input(&cpu, address);
    if (!strcmp(mode, "positive")) assert(writes == 3);
    else {
        assert(writes == 0);
        /* Repair only the rejected input. An immediate successful first event
         * proves the callback did not consume its count or its 480-frame delay. */
        s_on = 1; s_log = log; under_attack = 0; bad_address = 0;
        assert(setenv("BAG2JP_TEST_ORDERED_DUEL", "1", 1) == 0);
        invoke(&cpu, 0, 100);
        assert(writes == 3);
    }
    invoke(&cpu, 0, 579); assert(writes == 3);
    invoke(&cpu, 1, 580); assert(writes == 3);
    invoke(&cpu, 0, 580); assert(writes == 6);
    invoke(&cpu, 0, 1060); assert(writes == 6);
    invoke(&cpu, 1, 1059); assert(writes == 6);
    invoke(&cpu, 1, 1060); assert(writes == 9);
    invoke(&cpu, 1, 1539); assert(writes == 9);
    invoke(&cpu, 1, 1540); assert(writes == 12);
    invoke(&cpu, 1, 3000); assert(writes == 12);
    invoke(&cpu, 0, 3000); assert(writes == 12);
    /* Observe the private sequence through its existing log, not a test API. */
    rewind(log);
    char line[1024];
    unsigned count = 0;
    while (fgets(line, sizeof line, log)) {
        unsigned actual;
        if (sscanf(line, "test fixture: ordered duel %u/4", &actual) == 1)
            assert(actual == ++count);
    }
    assert(count == 4);
    assert(fclose(log) == 0);
    printf("PASS %s\n", mode);
    return 0;
}
