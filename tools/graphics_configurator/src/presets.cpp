#include "presets.hpp"

#include <algorithm>
#include <cctype>

namespace bag2::config {

namespace {

std::string to_lower_ascii(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) {
        return static_cast<char>(std::tolower(c));
    });
    return s;
}

} // namespace

const std::vector<PresetSpec>& get_all_presets() {
    static const std::vector<PresetSpec> kPresets = {
        {
            QualityPreset::Minimum,
            "minimum",
            "Mínimo",
            EffectiveModSettings{
                "native",   // internal_resolution
                false,      // pgxp_enabled
                false,      // pgxp_culling
                false,      // pgxp_cpu_mode
                false,      // hd_textures_enabled
                false,      // hd_textures_replacements
                "sharp",    // smoothing
                "nearest",  // texture_filtering
                "nearest",  // fmv_filtering
                true        // hd_intro_enabled
            },
            960,
            false,
            "1× (240p)",
            "HD (1×)",
            "Nearest",
            "PC antigua / Dual-Core / 4 GB RAM"
        },
        {
            QualityPreset::Low,
            "low",
            "Bajo",
            EffectiveModSettings{
                "720p",     // internal_resolution
                true,       // pgxp_enabled
                false,      // pgxp_culling
                false,      // pgxp_cpu_mode
                false,      // hd_textures_enabled
                false,      // hd_textures_replacements
                "smooth",   // smoothing
                "bilinear", // texture_filtering
                "bilinear", // fmv_filtering
                true        // hd_intro_enabled
            },
            1280,
            true,
            "720p (3×)",
            "PGXP + HD",
            "Bilinear",
            "iGPU estándar / 6–8 GB RAM"
        },
        {
            QualityPreset::Medium,
            "medium",
            "Medio",
            EffectiveModSettings{
                "1080p",    // internal_resolution
                true,       // pgxp_enabled
                true,       // pgxp_culling
                false,      // pgxp_cpu_mode
                true,       // hd_textures_enabled
                true,       // hd_textures_replacements
                "smooth",   // smoothing
                "bilinear", // texture_filtering
                "sharp",    // fmv_filtering
                true        // hd_intro_enabled
            },
            1600,
            true,
            "1080p (4×)",
            "PGXP + HD",
            "Bilinear",
            "GPU 2–3 GB / iGPU moderna"
        },
        {
            QualityPreset::High,
            "high",
            "Alto",
            EffectiveModSettings{
                "1440p",    // internal_resolution
                true,       // pgxp_enabled
                true,       // pgxp_culling
                false,      // pgxp_cpu_mode
                true,       // hd_textures_enabled
                true,       // hd_textures_replacements
                "smooth",   // smoothing
                "xbr",      // texture_filtering
                "bicubic",  // fmv_filtering
                true        // hd_intro_enabled
            },
            1920,
            true,
            "1440p (6×)",
            "PGXP + HD",
            "xBR",
            "GPU dedicada 4 GB / iGPU top"
        },
        {
            QualityPreset::Ultra,
            "ultra",
            "Ultra",
            EffectiveModSettings{
                "4k",       // internal_resolution
                true,       // pgxp_enabled
                true,       // pgxp_culling
                false,      // pgxp_cpu_mode
                true,       // hd_textures_enabled
                true,       // hd_textures_replacements
                "smooth",   // smoothing
                "xbr",      // texture_filtering
                "bicubic",  // fmv_filtering
                true        // hd_intro_enabled
            },
            1920,
            true,
            "4K (9×)",
            "PGXP + HD",
            "xBR",
            "GPU dedicada ≥ 6 GB VRAM"
        }
    };
    return kPresets;
}

const PresetSpec* find_preset_by_id(QualityPreset id) {
    for (const auto& p : get_all_presets()) {
        if (p.id == id) {
            return &p;
        }
    }
    return nullptr;
}

const PresetSpec* find_preset_by_key(const std::string& key) {
    const std::string lower = to_lower_ascii(key);
    for (const auto& p : get_all_presets()) {
        if (p.key == lower) {
            return &p;
        }
    }
    return nullptr;
}

std::string preset_to_key(QualityPreset id) {
    if (const auto* p = find_preset_by_id(id)) {
        return p->key;
    }
    return "custom";
}

std::string preset_to_label(QualityPreset id) {
    if (const auto* p = find_preset_by_id(id)) {
        return p->label;
    }
    return "Personalizado";
}

QualityPreset preset_from_key(const std::string& key) {
    if (const auto* p = find_preset_by_key(key)) {
        return p->id;
    }
    return QualityPreset::Custom;
}

QualityPreset detect_matching_preset(const EffectiveModSettings& mods) {
    const std::string res = to_lower_ascii(mods.internal_resolution);
    const std::string smooth = to_lower_ascii(mods.smoothing);
    const std::string tex = to_lower_ascii(mods.texture_filtering);
    const std::string fmv = to_lower_ascii(mods.fmv_filtering);

    for (const auto& p : get_all_presets()) {
        const auto& m = p.mods;
        if (res != m.internal_resolution) continue;
        if (mods.pgxp_enabled != m.pgxp_enabled) continue;
        if (mods.pgxp_enabled) {
            if (mods.pgxp_culling != m.pgxp_culling) continue;
            if (mods.pgxp_cpu_mode != m.pgxp_cpu_mode) continue;
        }
        if (mods.hd_textures_enabled != m.hd_textures_enabled) continue;
        if (mods.hd_textures_enabled && mods.hd_textures_replacements != m.hd_textures_replacements) continue;
        if (smooth != m.smoothing) continue;
        if (tex != m.texture_filtering) continue;
        if (fmv != m.fmv_filtering) continue;
        if (mods.hd_intro_enabled != m.hd_intro_enabled) continue;
        return p.id;
    }
    return QualityPreset::Custom;
}

int compute_window_width(QualityPreset preset, int monitor_width) {
    if (preset == QualityPreset::Ultra) {
        return (monitor_width >= 2560) ? 2560 : 1920;
    }
    if (preset == QualityPreset::Medium) {
        return (monitor_width >= 1920) ? 1920 : 1600;
    }
    if (const auto* spec = find_preset_by_id(preset)) {
        return spec->base_window_width;
    }
    return 1920;
}

bool compute_render_thread(QualityPreset preset, int logical_threads) {
    switch (preset) {
        case QualityPreset::Ultra:
        case QualityPreset::High:
        case QualityPreset::Medium:
            return true;
        case QualityPreset::Low:
        case QualityPreset::Minimum:
            return logical_threads >= 4;
        default:
            return true;
    }
}

std::string format_technical_detail(const EffectiveModSettings& mods, bool render_thread) {
    std::string res_label = mods.internal_resolution;
    const std::string r = to_lower_ascii(mods.internal_resolution);
    if (r == "4k") res_label = "4K (9×)";
    else if (r == "1440p") res_label = "1440p (6×)";
    else if (r == "1080p") res_label = "1080p (4×)";
    else if (r == "720p") res_label = "720p (3×)";
    else if (r == "native") res_label = "Nativa 240p (1×)";

    std::string pgxp_label = mods.pgxp_enabled
        ? (mods.pgxp_culling ? "PGXP + Culling" : "PGXP")
        : "PGXP OFF";

    std::string hd_label = (mods.hd_textures_enabled && mods.hd_textures_replacements)
        ? "Texturas HD ON"
        : "Texturas HD OFF";

    std::string tex_label = mods.texture_filtering;
    if (to_lower_ascii(tex_label) == "xbr") tex_label = "xBR";
    else if (to_lower_ascii(tex_label) == "bilinear") tex_label = "Bilinear";
    else if (to_lower_ascii(tex_label) == "nearest") tex_label = "Nearest";

    std::string fmv_label = mods.fmv_filtering;
    if (to_lower_ascii(fmv_label) == "bicubic") fmv_label = "Bicubic";
    else if (to_lower_ascii(fmv_label) == "sharp") fmv_label = "Sharp";
    else if (to_lower_ascii(fmv_label) == "bilinear") fmv_label = "Bilinear";
    else if (to_lower_ascii(fmv_label) == "nearest") fmv_label = "Nearest";

    std::string intro_label = mods.hd_intro_enabled ? "Intro HD ON" : "Intro HD OFF";
    std::string rt_label = render_thread ? "Hilo render ON" : "Hilo render OFF";

    return res_label + " · " + pgxp_label + " · " + hd_label + " · " +
           tex_label + " · FMV " + fmv_label + " · " + intro_label + " · " + rt_label;
}

} // namespace bag2::config
