#pragma once

#include "presets.hpp"

#include <filesystem>
#include <string>
#include <vector>

namespace bag2::config {

struct ConfigState {
    std::string renderer = "vulkan"; // "vulkan" or "opengl"
    int window_width = 1920;
    bool render_thread = true;
    bool present_thread = true;
    std::string vsync = "mailbox";

    std::string quality_preset_saved; // raw value from settings.toml if present
    QualityPreset effective_preset = QualityPreset::Ultra;
    bool external_frame_gen = false;
    // FRAME GEN mod option (bag2jp.enhancement.frame-gen / multiplier): off|60|120 (legacy 144 normalizes to 120).
    std::string frame_gen_multiplier = "120";
    bool internal_frame_generation = false; // read-only, never modified

    EffectiveModSettings mods;
    bool offer_vulkan_in_game_toml = false;
    bool expanded_ram_enabled = true;
};

bool load_config(const std::filesystem::path& game_dir, ConfigState& out, std::string& error);

bool save_config(
    const std::filesystem::path& game_dir,
    const ConfigState& state,
    int monitor_width,
    int logical_threads,
    std::vector<std::string>& saved_files,
    std::string& error);

} // namespace bag2::config
