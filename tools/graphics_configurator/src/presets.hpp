#pragma once

#include <string>
#include <vector>

namespace bag2::config {

enum class QualityPreset {
    Minimum = 0,
    Low = 1,
    Medium = 2,
    High = 3,
    Ultra = 4,
    Custom = 5
};

struct EffectiveModSettings {
    std::string internal_resolution = "4k";
    bool pgxp_enabled = true;
    bool pgxp_culling = true;
    bool pgxp_cpu_mode = false;
    bool hd_textures_enabled = true;
    bool hd_textures_replacements = true;
    std::string smoothing = "smooth";
    std::string texture_filtering = "xbr";
    std::string fmv_filtering = "bicubic";
    bool hd_intro_enabled = true;
};

struct PresetSpec {
    QualityPreset id;
    std::string key;
    std::string label;
    EffectiveModSettings mods;
    int base_window_width;
    bool default_render_thread;
    std::string res_badge;
    std::string features_badge;
    std::string filter_badge;
    std::string target_summary;
};

const std::vector<PresetSpec>& get_all_presets();
const PresetSpec* find_preset_by_id(QualityPreset id);
const PresetSpec* find_preset_by_key(const std::string& key);
std::string preset_to_key(QualityPreset id);
std::string preset_to_label(QualityPreset id);
QualityPreset preset_from_key(const std::string& key);

QualityPreset detect_matching_preset(const EffectiveModSettings& mods);
int compute_window_width(QualityPreset preset, int monitor_width);
bool compute_render_thread(QualityPreset preset, int logical_threads);
std::string format_technical_detail(const EffectiveModSettings& mods, bool render_thread);

} // namespace bag2::config
