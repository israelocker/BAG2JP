#ifndef BAG2JP_GASO_SMOKE_TIM_H
#define BAG2JP_GASO_SMOKE_TIM_H
#include <stdint.h>

/* Authentic BAG1 Gas-O smoke uses the shared G_COMMON 16-frame animated smoke
 * sprite sheet at VRAM (512, 256) (4bpp tpage 0x0018, additive ABR=1 -> 0x0038)
 * and the 16-step warm-white smoke CLUT at VRAM (992, 75) (clut 0x12FE).
 * BAG2JP natively loads both in G_COMMON during every combat match (verified via
 * SLPM_862.19 FUN_8001ab8c/FUN_8002f0a4 and combat VRAM dumps), so no runtime
 * LoadImage upload is needed and no HUD/stage VRAM is touched. */
#define GASO_SMOKE_UV_ADDR       0x80054C52u /* u_base (low byte), v_base (high byte) */
#define GASO_SMOKE_TPAGE_ADDR    0x80054C5Au /* G_COMMON tpage (0x0018 in combat) */
#define GASO_SMOKE_TPAGE_FALLBACK 0x0018u
#define GASO_SMOKE_CLUT          0x12FEu     /* VRAM (992, 75) 16-step warm-white ramp */

typedef struct {
    uint8_t u;
    uint8_t v;
    uint8_t w;
    uint8_t h;
} GasoSmokeFrame;

/* Authentic 16-frame smoke UV/size table from BAG1 0x801D8200 (FUN_801d7e6c). */
static const GasoSmokeFrame s_gaso_smoke_frames[16] = {
    {   0u,  2u, 15u, 11u }, /*  0 */
    {  16u,  2u, 15u, 11u }, /*  1 */
    {  31u,  2u, 16u, 12u }, /*  2 */
    {  47u,  1u, 17u, 14u }, /*  3 */
    {  65u,  0u, 21u, 16u }, /*  4 */
    {  90u,  2u, 27u, 19u }, /*  5 */
    { 119u,  1u, 32u, 24u }, /*  6 */
    { 152u,  2u, 40u, 28u }, /*  7 */
    { 192u,  2u, 40u, 29u }, /*  8 */
    {   0u, 18u, 40u, 29u }, /*  9 */
    {  40u, 18u, 40u, 29u }, /* 10 */
    {  80u, 27u, 40u, 28u }, /* 11 */
    { 120u, 34u, 40u, 29u }, /* 12 */
    { 160u, 35u, 40u, 29u }, /* 13 */
    { 200u, 34u, 40u, 29u }, /* 14 */
    {   0u, 47u, 39u, 25u }  /* 15 */
};

#endif
