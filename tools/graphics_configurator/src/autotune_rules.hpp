#pragma once

#include "hardware_probe.hpp"
#include "presets.hpp"

#include <string>

namespace bag2::config {

struct AutotuneRecommendation {
    QualityPreset preset = QualityPreset::Medium;
    std::string renderer = "opengl"; // "vulkan" or "opengl"
    bool vulkan_recommended = false;
    std::string quality_reason;
    std::string engine_reason;
    std::string monitor_hz_hint;
    std::string vulkan_warning;
    // Suggested frame-gen multiplier ("60"/"120"/"off"); empty = keep the
    // user's saved choice. Frame generation only pays off above 60 Hz.
    std::string frame_gen_multiplier;
};

AutotuneRecommendation evaluate_autotune(const HardwareSnapshot& hw);

} // namespace bag2::config
