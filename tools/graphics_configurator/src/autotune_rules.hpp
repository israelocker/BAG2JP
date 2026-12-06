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
};

AutotuneRecommendation evaluate_autotune(const HardwareSnapshot& hw);

} // namespace bag2::config
