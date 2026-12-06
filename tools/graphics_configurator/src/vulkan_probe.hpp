#pragma once

#include <cstdint>
#include <string>

namespace bag2::config {

struct VulkanProbeResult {
    bool dll_found = false;
    bool hw_available = false;
    uint32_t api_major = 0;
    uint32_t api_minor = 0;
    uint32_t api_patch = 0;
    std::string device_name;
    std::string device_type; // "discrete", "integrated", "virtual", "cpu", "other"
    std::string error_reason;
};

VulkanProbeResult probe_vulkan_hardware();

} // namespace bag2::config
