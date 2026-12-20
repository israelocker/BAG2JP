#include "../src/autotune_rules.hpp"
#include "../src/config_store.hpp"
#include "../src/hardware_probe.hpp"
#include "../src/presets.hpp"

#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

using namespace bag2::config;

namespace {

int g_failures = 0;

#define CHECK(cond, msg)                                                                           \
    do {                                                                                           \
        if (!(cond)) {                                                                             \
            std::cerr << "[FAIL] " << __FILE__ << ":" << __LINE__ << " — " << (msg) << "\n";       \
            ++g_failures;                                                                          \
        } else {                                                                                   \
            std::cout << "[PASS] " << (msg) << "\n";                                               \
        }                                                                                          \
    } while (0)

std::string read_raw_bytes(const std::filesystem::path& p) {
    std::ifstream ifs(p, std::ios::binary);
    std::ostringstream oss;
    oss << ifs.rdbuf();
    return oss.str();
}

void test_autotune_profiles() {
    // 1. RTX 3090 24 GB -> Ultra + Vulkan
    {
        HardwareSnapshot hw{};
        hw.logical_threads = 24;
        hw.physical_cores = 12;
        hw.total_ram_mb = 32768;
        hw.avail_ram_mb = 18000;
        hw.gpu.name = "NVIDIA GeForce RTX 3090";
        hw.gpu.vendor_id = 0x10DE;
        hw.gpu.dedicated_vram_mb = 24576;
        classify_gpu_capabilities(hw.gpu);
        hw.vulkan.dll_found = true;
        hw.vulkan.hw_available = true;
        hw.vulkan.api_major = 1;
        hw.vulkan.api_minor = 3;
        hw.vulkan.device_name = hw.gpu.name;
        hw.monitor_refresh_hz = 144;

        auto rec = evaluate_autotune(hw);
        CHECK(rec.preset == QualityPreset::Ultra, "Profile 1 (RTX 3090): Ultra");
        CHECK(rec.renderer == "vulkan", "Profile 1 (RTX 3090): Vulkan");
        CHECK(!rec.monitor_hz_hint.empty(), "Profile 1 (144 Hz): monitor hint present");
        CHECK(rec.frame_gen_multiplier.empty(), "Profile 1 (144 Hz): frame-gen choice untouched");
    }

    // 2. GTX 1650 4 GB -> High + Vulkan
    {
        HardwareSnapshot hw{};
        hw.logical_threads = 8;
        hw.physical_cores = 4;
        hw.total_ram_mb = 16384;
        hw.avail_ram_mb = 9000;
        hw.gpu.name = "NVIDIA GeForce GTX 1650";
        hw.gpu.vendor_id = 0x10DE;
        hw.gpu.dedicated_vram_mb = 4096;
        classify_gpu_capabilities(hw.gpu);
        hw.vulkan.dll_found = true;
        hw.vulkan.hw_available = true;
        hw.vulkan.api_major = 1;
        hw.vulkan.api_minor = 3;
        hw.monitor_refresh_hz = 60;

        auto rec = evaluate_autotune(hw);
        CHECK(rec.preset == QualityPreset::High, "Profile 2 (GTX 1650 4GB): High");
        CHECK(rec.renderer == "vulkan", "Profile 2 (GTX 1650 4GB): Vulkan");
        CHECK(rec.monitor_hz_hint.empty(), "Profile 2 (60 Hz): no high-Hz hint");
        CHECK(rec.frame_gen_multiplier == "60", "Profile 2 (60 Hz): frame-gen defaults to 60");
    }

    // 3. Intel Iris Xe 16 GB -> Medium + Vulkan
    {
        HardwareSnapshot hw{};
        hw.logical_threads = 8;
        hw.physical_cores = 4;
        hw.total_ram_mb = 16384;
        hw.avail_ram_mb = 8000;
        hw.gpu.name = "Intel(R) Iris(R) Xe Graphics";
        hw.gpu.vendor_id = 0x8086;
        hw.gpu.dedicated_vram_mb = 128;
        classify_gpu_capabilities(hw.gpu);
        hw.vulkan.dll_found = true;
        hw.vulkan.hw_available = true;
        hw.vulkan.api_major = 1;
        hw.vulkan.api_minor = 3;

        auto rec = evaluate_autotune(hw);
        CHECK(rec.preset == QualityPreset::Medium, "Profile 3 (Iris Xe 16GB): Medium");
        CHECK(rec.renderer == "vulkan", "Profile 3 (Iris Xe 16GB): Vulkan");
    }

    // 4. Intel UHD 620 8 GB with low available RAM -> Low
    {
        HardwareSnapshot hw{};
        hw.logical_threads = 4;
        hw.physical_cores = 2;
        hw.total_ram_mb = 8192;
        hw.avail_ram_mb = 1200;
        hw.gpu.name = "Intel(R) UHD Graphics 620";
        hw.gpu.vendor_id = 0x8086;
        hw.gpu.dedicated_vram_mb = 128;
        classify_gpu_capabilities(hw.gpu);
        hw.vulkan.dll_found = true;
        hw.vulkan.hw_available = true;
        hw.vulkan.api_major = 1;
        hw.vulkan.api_minor = 2;

        auto rec = evaluate_autotune(hw);
        CHECK(rec.preset == QualityPreset::Low, "Profile 4 (UHD 620 low avail RAM): Low");
    }

    // 5. Dual-Core 4 GB without Vulkan -> Minimum + OpenGL
    {
        HardwareSnapshot hw{};
        hw.logical_threads = 2;
        hw.physical_cores = 2;
        hw.total_ram_mb = 4096;
        hw.avail_ram_mb = 1500;
        hw.gpu.name = "Intel(R) HD Graphics 4000";
        hw.gpu.vendor_id = 0x8086;
        hw.gpu.dedicated_vram_mb = 64;
        classify_gpu_capabilities(hw.gpu);
        hw.vulkan.dll_found = false;
        hw.vulkan.hw_available = false;

        auto rec = evaluate_autotune(hw);
        CHECK(rec.preset == QualityPreset::Minimum, "Profile 5 (Dual-Core 4GB no Vulkan): Minimum");
        CHECK(rec.renderer == "opengl", "Profile 5 (Dual-Core 4GB no Vulkan): OpenGL");
        CHECK(!rec.vulkan_warning.empty(), "Profile 5: Vulkan warning present");
    }

    // 6. RTX 3090 with broken Vulkan driver -> Ultra + OpenGL with warning
    {
        HardwareSnapshot hw{};
        hw.logical_threads = 16;
        hw.physical_cores = 8;
        hw.total_ram_mb = 32768;
        hw.avail_ram_mb = 20000;
        hw.gpu.name = "NVIDIA GeForce RTX 3090";
        hw.gpu.vendor_id = 0x10DE;
        hw.gpu.dedicated_vram_mb = 24576;
        classify_gpu_capabilities(hw.gpu);
        hw.vulkan.dll_found = true;
        hw.vulkan.hw_available = false;
        hw.vulkan.error_reason = "vkCreateInstance falló.";

        auto rec = evaluate_autotune(hw);
        CHECK(rec.preset == QualityPreset::Ultra, "Profile 6 (RTX 3090 broken Vulkan): Ultra");
        CHECK(rec.renderer == "opengl", "Profile 6 (RTX 3090 broken Vulkan): OpenGL");
        CHECK(!rec.vulkan_warning.empty(), "Profile 6 (RTX 3090 broken Vulkan): warning present");
    }
}

void test_config_roundtrip_real_files() {
    const std::filesystem::path src_dir = L"D:\\Games\\Bust A Groove 2 (Japan)\\BAG2JP-perf-next";
    const std::filesystem::path tmp_dir =
        L"D:\\Dev\\Recomp\\BAG2JP\\_work\\graphics-configurator\\phase-a-core\\test-sandbox";

    std::error_code ec;
    std::filesystem::remove_all(tmp_dir, ec);
    std::filesystem::create_directories(tmp_dir / "mods", ec);

    std::filesystem::copy_file(src_dir / "settings.toml", tmp_dir / "settings.toml",
        std::filesystem::copy_options::overwrite_existing);
    std::filesystem::copy_file(src_dir / "game.toml", tmp_dir / "game.toml",
        std::filesystem::copy_options::overwrite_existing);
    std::filesystem::copy_file(src_dir / "mods" / "state.toml", tmp_dir / "mods" / "state.toml",
        std::filesystem::copy_options::overwrite_existing);

    const QualityPreset presets[] = {
        QualityPreset::Ultra,
        QualityPreset::High,
        QualityPreset::Medium,
        QualityPreset::Low,
        QualityPreset::Minimum
    };

    for (size_t i = 0; i < 5; ++i) {
        QualityPreset p = presets[i];
        ConfigState st{};
        std::string err;
        CHECK(load_config(tmp_dir, st, err), "load_config before saving " + preset_to_key(p));

        st.effective_preset = p;
        st.renderer = (i % 2 == 0) ? "vulkan" : "opengl";
        st.external_frame_gen = (i % 2 == 1);

        std::vector<std::string> saved;
        CHECK(save_config(tmp_dir, st, 1920, 12, saved, err), "save_config " + preset_to_key(p));

        // Verify strict LF in mods/state.toml
        std::string state_bytes = read_raw_bytes(tmp_dir / "mods" / "state.toml");
        CHECK(state_bytes.find('\r') == std::string::npos,
            "mods/state.toml has 0 CR bytes after " + preset_to_key(p));

        // Verify 8 MB RAM invariant
        CHECK(state_bytes.find("bag2jp.experimental.expanded-ram") != std::string::npos &&
              state_bytes.find("id = \"expanded-ram\"\nenabled = true\n") != std::string::npos,
            "8 MB RAM expanded-ram enabled after " + preset_to_key(p));

        // Verify other user mods preserved (including select-popup in all 5 presets, even minimum)
        CHECK(state_bytes.find("bag2jp.feature.bag1-content") != std::string::npos &&
              state_bytes.find("id = \"select-popup\"\nenabled = true\n") != std::string::npos &&
              state_bytes.find("bag2jp.feature.netsync") != std::string::npos &&
              state_bytes.find("bag2jp.localization.regional") != std::string::npos,
            "User mods + select-popup preserved after " + preset_to_key(p));

        // Verify frame_generation = false untouched and LSFG mailbox pacing written in settings.toml
        std::string settings_bytes = read_raw_bytes(tmp_dir / "settings.toml");
        CHECK(settings_bytes.find("frame_generation = false") != std::string::npos,
            "Internal frame_generation = false untouched after " + preset_to_key(p));
        CHECK(settings_bytes.find("vsync = \"mailbox\"") != std::string::npos &&
              settings_bytes.find("external_frame_gen_override_present_mode = false") != std::string::npos &&
              settings_bytes.find("external_frame_gen_pacing_mode = \"mailbox\"") != std::string::npos,
            "LSFG mailbox pacing keys written after " + preset_to_key(p));
        const std::string want_mult = (st.external_frame_gen && st.frame_gen_multiplier == "120")
            ? "external_frame_gen_multiplier = 2"
            : "external_frame_gen_multiplier = 1";
        CHECK(settings_bytes.find(want_mult) != std::string::npos,
            "external_frame_gen_multiplier matches after " + preset_to_key(p));

        // Reload and verify exact match
        ConfigState reloaded{};
        CHECK(load_config(tmp_dir, reloaded, err), "reload after " + preset_to_key(p));
        CHECK(reloaded.effective_preset == p, "reloaded preset matches " + preset_to_key(p));
        CHECK(reloaded.renderer == st.renderer, "reloaded renderer matches " + st.renderer);
        CHECK(reloaded.external_frame_gen == st.external_frame_gen,
            "reloaded external_frame_gen matches");
        CHECK(!reloaded.internal_frame_generation, "internal_frame_generation remains false");
        CHECK(reloaded.expanded_ram_enabled, "reloaded expanded_ram_enabled is true");
    }

    // Default multiplier is 60: doubling only pays off above 60 Hz (owner 2026-12-20)
    {
        ConfigState fresh{};
        CHECK(fresh.frame_gen_multiplier == "60", "default frame-gen multiplier is 60");
    }

    // FRAME GEN multiplier round-trip (owner 2026-12-06)
    {
        std::filesystem::create_directories(
            tmp_dir / "mods" / "installed" / "bag2jp.enhancement.frame-gen", ec);
        ConfigState st{};
        std::string err;
        CHECK(load_config(tmp_dir, st, err), "load before frame-gen save");
        st.frame_gen_multiplier = "120";
        std::vector<std::string> saved;
        CHECK(save_config(tmp_dir, st, 1920, 12, saved, err), "save frame-gen 120");
        std::string state_bytes = read_raw_bytes(tmp_dir / "mods" / "state.toml");
        CHECK(state_bytes.find("package_id = \"bag2jp.enhancement.frame-gen\"") != std::string::npos &&
              state_bytes.find("multiplier = \"120\"") != std::string::npos,
            "frame-gen multiplier 120 persisted in state.toml");
        CHECK(state_bytes.find("id = \"expanded-ram\"\nenabled = true\n") != std::string::npos,
            "8 MB RAM still enabled after frame-gen save");
        ConfigState reloaded{};
        CHECK(load_config(tmp_dir, reloaded, err), "reload frame-gen");
        CHECK(reloaded.frame_gen_multiplier == "120", "frame-gen multiplier reloads as 120");
        st.frame_gen_multiplier = "144";
        CHECK(save_config(tmp_dir, st, 1920, 12, saved, err), "save legacy frame-gen 144");
        CHECK(load_config(tmp_dir, reloaded, err), "reload legacy frame-gen 144");
        CHECK(reloaded.frame_gen_multiplier == "120", "legacy 144 normalizes to 120");
    }

    // Verify Custom detection after manual edit of a mod
    {
        std::string state_bytes = read_raw_bytes(tmp_dir / "mods" / "state.toml");
        size_t pos = state_bytes.find("resolution = \"native\"");
        CHECK(pos != std::string::npos, "Found resolution = native to mutate");
        if (pos != std::string::npos) {
            state_bytes.replace(pos, std::string("resolution = \"native\"").size(), "resolution = \"4k\"");
            std::ofstream ofs(tmp_dir / "mods" / "state.toml", std::ios::binary | std::ios::trunc);
            ofs.write(state_bytes.data(), static_cast<std::streamsize>(state_bytes.size()));
        }
        ConfigState custom_st{};
        std::string err;
        CHECK(load_config(tmp_dir, custom_st, err), "load_config after manual mod edit");
        CHECK(custom_st.effective_preset == QualityPreset::Custom,
            "Manual mod mismatch detected as Custom");
    }
}

void test_live_hardware_probe() {
    HardwareSnapshot hw = probe_hardware();
    AutotuneRecommendation rec = evaluate_autotune(hw);
    std::cout << "[INFO] Live Hardware: CPU='" << hw.cpu_brand << "' (" << hw.physical_cores
              << "C/" << hw.logical_threads << "T, " << hw.cpu_usage_percent << "%), RAM="
              << hw.avail_ram_mb << "/" << hw.total_ram_mb << " MB, GPU='" << hw.gpu.name
              << "' (" << hw.gpu.dedicated_vram_mb << " MB VRAM), Monitor="
              << hw.monitor_width << "x" << hw.monitor_height << "@" << hw.monitor_refresh_hz
              << "Hz, Vulkan=" << (hw.vulkan.hw_available ? "YES" : "NO")
              << " " << hw.vulkan.api_major << "." << hw.vulkan.api_minor << "\n";
    std::cout << "[INFO] Live Recommendation: " << preset_to_label(rec.preset) << " + "
              << rec.renderer << " | " << rec.quality_reason << " | " << rec.engine_reason << "\n";

    CHECK(hw.logical_threads >= 4, "Live CPU logical threads >= 4");
    CHECK(hw.total_ram_mb >= 4096, "Live RAM >= 4 GB");
    CHECK(!hw.gpu.name.empty(), "Live GPU detected");
    CHECK(hw.vulkan.hw_available, "Live Vulkan hardware available on this PC");
    CHECK(rec.preset == QualityPreset::Ultra && rec.renderer == "vulkan",
        "Live recommendation on RTX 3090 PC is Ultra + Vulkan");
}

} // namespace

int main() {
    test_autotune_profiles();
    test_config_roundtrip_real_files();
    test_live_hardware_probe();

    if (g_failures > 0) {
        std::cerr << "\nTOTAL FAILURES: " << g_failures << "\n";
        return 1;
    }
    std::cout << "\nALL PHASE A CORE TESTS PASSED (0 failures).\n";
    return 0;
}
