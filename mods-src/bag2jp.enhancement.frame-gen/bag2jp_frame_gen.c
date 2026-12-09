/* External frame generation from the in-game MODS menu (package
 * bag2jp.enhancement.frame-gen, feature "frame-gen").
 *
 * The Vulkan lsfg-vk engine interpolates between completed guest frames and
 * presents the results, so the output rate becomes N x the guest cadence
 * (59.94 Hz here): x2 ~120 Hz, x3 ~180 Hz capped by a 144 Hz panel's FIFO
 * swap chain. Guest timing, game logic and audio stay at 59.94 Hz.
 *
 * The option is host-only presentation state, persisted by the mod provider
 * (mods/state.toml). Activation applies the saved choice; the option-changed
 * callback applies a new one from the next generated frame, without a restart.
 */
#include "mod_plugins.h"
#include <string.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

#define FG_PACKAGE "bag2jp.enhancement.frame-gen"
#define FG_FEATURE "frame-gen"
#define FG_DEFAULT "120"

static int s_fg_desired = 0;
static int s_fg_applied = -1;

static int fg_window_focused(void) {
#ifdef _WIN32
    HWND fg = GetForegroundWindow();
    if (!fg) return 0;
    DWORD pid = 0;
    GetWindowThreadProcessId(fg, &pid);
    return pid == GetCurrentProcessId();
#else
    return 1;
#endif
}

static int fg_multiplier(const char* value) {
    if (!value) return 0;
    if (strcmp(value, "60") == 0) return 1;
    if (strcmp(value, "120") == 0 || strcmp(value, "144") == 0) return 2;
    return 0;                                    /* "off" */
}

static void fg_apply(const char* value) {
    s_fg_desired = fg_multiplier(value);
    const int target = (s_fg_desired > 0 && !fg_window_focused()) ? 0 : s_fg_desired;
    s_fg_applied = target;
    (void)psx_mod_set_external_frame_gen(target);
}

static void bag2jp_frame_gen_vblank(void) {
    if (s_fg_desired <= 0) return;
    const int target = fg_window_focused() ? s_fg_desired : 0;
    if (target != s_fg_applied) {
        s_fg_applied = target;
        (void)psx_mod_set_external_frame_gen(target);
    }
}

static void bag2jp_frame_gen_activate(void) {
    char value[16] = {0};
    if (psx_mod_option_value(FG_PACKAGE, FG_FEATURE, "multiplier",
                             value, sizeof value) > 0) {
        fg_apply(value);
    } else {
        fg_apply(FG_DEFAULT);
    }
}

static int bag2jp_frame_gen_option_changed(const char* option_id,
                                           const char* value) {
    (void)option_id;
    fg_apply(value);
    return 1;
}

PSX_MOD_CONSTRUCTOR(bag2jp_register_frame_gen) {
    (void)psx_mod_register_activation_plugin("bag2jp.frame-gen",
                                             bag2jp_frame_gen_activate);
    (void)psx_mod_register_option_changed_plugin(
        "bag2jp.frame-gen", bag2jp_frame_gen_option_changed);
    (void)psx_mod_register_vblank_plugin("bag2jp.frame-gen",
                                         bag2jp_frame_gen_vblank);
}
