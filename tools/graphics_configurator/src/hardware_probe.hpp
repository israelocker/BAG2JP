#pragma once

#include "vulkan_probe.hpp"

#include <cstdint>
#include <string>

namespace bag2::config {

struct GpuInfo {
    std::string name;
    uint32_t vendor_id = 0;
    uint32_t device_id = 0;
    uint64_t dedicated_vram_mb = 0;
    uint64_t shared_mem_mb = 0;
    bool is_integrated = false;
    bool is_modern_igpu = false;
    bool is_high_end_igpu = false;
    bool is_legacy_igpu = false;
    bool is_software = false;
};

struct HardwareSnapshot {
    std::string cpu_brand;
    int physical_cores = 0;
    int logical_threads = 0;
    int cpu_usage_percent = 0;

    uint64_t total_ram_mb = 0;
    uint64_t avail_ram_mb = 0;

    GpuInfo gpu;
    bool has_dual_gpu = false;
    int gpu_count = 0;

    int monitor_width = 1920;
    int monitor_height = 1080;
    int monitor_refresh_hz = 60;

    VulkanProbeResult vulkan;
};

HardwareSnapshot probe_hardware();

// Exposed for unit testing GPU name classification.
void classify_gpu_capabilities(GpuInfo& gpu);

} // namespace bag2::config
