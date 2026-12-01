#pragma once
/* JP system/007.dbi. Sixteen nonrandom choices fit the existing order table.
 * RANDOM row 16 reads the existing inverse[Heat] byte (zero), the same Heat
 * sentinel previously stored at order[15]. Never write a seventeenth order byte.
 * Both tables are guarded/restored together; inverse[Heat] must remain zero. */
enum { CS_STAGE_TABLE_BYTES = 16, CS_STAGE_RANDOM_ROW = 16,
       CS_STAGE_STOCK_RANDOM_ROW = 12, CS_STAGE_FRIDA_BAG1_ROW = 15 };
typedef struct { uint32_t addr, stock, expanded; } CsStagePatch;
static const CsStagePatch cs_stage_patches[] = {
    {0x8009121Cu, 0x2412000Cu, 0x24120010u},
    {0x80091268u, 0x2842000Du, 0x28420011u},
    {0x800912D0u, 0x2842000Du, 0x28420011u},
    {0x80091368u, 0x2842000Du, 0x28420011u},
    {0x800913D0u, 0x2842000Du, 0x28420011u},
    {0x80091534u, 0x2842000Du, 0x28420011u},
    {0x80091554u, 0x2402000Cu, 0x24020010u},
    {0x80091594u, 0x2408000Cu, 0x24080010u},
    {0x800915ACu, 0x2842000Du, 0x28420011u},
    {0x80091658u, 0x2842000Du, 0x28420011u},
    {0x80091678u, 0x2402000Cu, 0x24020010u},
    {0x800916B8u, 0x2408000Cu, 0x24080010u},
    {0x800916D0u, 0x2842000Du, 0x28420011u},
    {0x80091744u, 0x2402000Cu, 0x24020010u},
    /* rand() is nonnegative: preserve the existing instruction footprint and
     * produce v0 & 15 before the registered random-row observation hook. */
    {0x8009177Cu, 0x3C032AAAu, 0x3042000Fu},
    {0x80091780u, 0x3463AAABu, 0x00000000u},
    {0x80091790u, 0x00092043u, 0x00000000u},
    {0x80091794u, 0x00832023u, 0x00000000u},
    {0x80091798u, 0x00041840u, 0x00000000u},
    {0x8009179Cu, 0x00641821u, 0x00000000u},
    {0x800917A0u, 0x00031880u, 0x00000000u},
    {0x800917E8u, 0x2403000Cu, 0x24030010u},
    {0x80091914u, 0x2402000Cu, 0x24020010u},
};
static const uint8_t cs_stage_order_stock[16] = {0,2,5,1,10,7,3,8,4,9,11,6,0,0,0,0};
static const uint8_t cs_stage_order_expanded[16] = {0,0,2,5,1,1,10,7,3,8,4,9,9,11,6,2};
static const uint8_t cs_stage_inverse_stock[16] = {0,3,1,6,8,2,11,5,7,9,4,10,12,0,0,0};
static const uint8_t cs_stage_inverse_expanded[16] = {0,4,2,8,10,3,14,7,9,11,6,13,16,0,0,0};
static const uint8_t cs_stage_stock_to_expanded[13] = {0,2,3,4,6,7,8,9,10,11,13,14,16};
static const uint8_t cs_stage_expanded_to_stock[17] = {0,0,1,2,3,3,4,5,6,7,8,9,9,10,11,1,12};
