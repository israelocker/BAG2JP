#include "autotune_rules.hpp"

#include <cstdio>

namespace bag2::config {

namespace {

std::string format_gb(uint64_t mb) {
    char buf[32];
    double gb = static_cast<double>(mb) / 1024.0;
    std::snprintf(buf, sizeof(buf), "%.1f GB", gb);
    return buf;
}

} // namespace

AutotuneRecommendation evaluate_autotune(const HardwareSnapshot& hw) {
    AutotuneRecommendation rec{};

    const double total_ram_gb = static_cast<double>(hw.total_ram_mb) / 1024.0;
    const double avail_ram_gb = static_cast<double>(hw.avail_ram_mb) / 1024.0;
    const double vram_gb = static_cast<double>(hw.gpu.dedicated_vram_mb) / 1024.0;

    // 1. Graphics engine selection (Vulkan vs OpenGL)
    const bool vk_ver_ok = hw.vulkan.hw_available &&
        (hw.vulkan.api_major > 1 || (hw.vulkan.api_major == 1 && hw.vulkan.api_minor >= 1));

    if (vk_ver_ok && !hw.gpu.is_legacy_igpu && !hw.gpu.is_software) {
        rec.renderer = "vulkan";
        rec.vulkan_recommended = true;
        char buf[256];
        const std::string dev = !hw.vulkan.device_name.empty() ? hw.vulkan.device_name : hw.gpu.name;
        std::snprintf(buf, sizeof(buf),
            "Vulkan %u.%u verificado en %s: menor uso de CPU y texturas HD nativas en GPU.",
            hw.vulkan.api_major, hw.vulkan.api_minor, dev.c_str());
        rec.engine_reason = buf;
    } else {
        rec.renderer = "opengl";
        rec.vulkan_recommended = false;
        if (hw.gpu.is_legacy_igpu) {
            rec.engine_reason = "OpenGL por compatibilidad: GPU integrada antigua con soporte Vulkan incompleto.";
            rec.vulkan_warning = "Tu GPU integrada antigua puede tener problemas con Vulkan; se recomienda OpenGL.";
        } else if (!hw.vulkan.dll_found) {
            rec.engine_reason = "OpenGL por compatibilidad: no se encontró driver Vulkan (vulkan-1.dll) en el sistema.";
            rec.vulkan_warning = "No se detectó soporte Vulkan en el sistema. Si eliges Vulkan, el juego podría fallar o volver a OpenGL.";
        } else if (!hw.vulkan.hw_available) {
            rec.engine_reason = "OpenGL por compatibilidad: no se detectó GPU con aceleración Vulkan por hardware.";
            rec.vulkan_warning = !hw.vulkan.error_reason.empty()
                ? hw.vulkan.error_reason
                : "No se detectó una GPU física compatible con Vulkan.";
        } else {
            rec.engine_reason = "OpenGL por compatibilidad: la versión de Vulkan detectada es inferior a 1.1.";
            rec.vulkan_warning = "Se requiere Vulkan 1.1 o superior por hardware para usar el motor Vulkan.";
        }
    }

    // 2. Quality preset selection (Minimum -> Ultra)
    const bool no_accel_or_legacy = hw.gpu.is_software || hw.gpu.is_legacy_igpu ||
        (hw.gpu.is_integrated && !hw.gpu.is_modern_igpu && hw.gpu.dedicated_vram_mb < 512 &&
         hw.gpu.vendor_id != 0x8086 && hw.gpu.vendor_id != 0x1002);

    if (hw.logical_threads < 4 || total_ram_gb < 5.5 || no_accel_or_legacy) {
        rec.preset = QualityPreset::Minimum;
        if (hw.logical_threads < 4) {
            rec.quality_reason = "Mínimo recomendado por CPU de menos de 4 hilos (" +
                std::to_string(hw.logical_threads) + " hilos).";
        } else if (total_ram_gb < 5.5) {
            rec.quality_reason = "Mínimo recomendado por memoria RAM total limitada (" +
                format_gb(hw.total_ram_mb) + ").";
        } else {
            rec.quality_reason = "Mínimo recomendado por GPU sin aceleración moderna o integrada antigua.";
        }
    } else if (!hw.gpu.is_integrated && vram_gb >= 6.0 && hw.logical_threads >= 6 &&
               total_ram_gb >= 7.5 && avail_ram_gb >= 2.0) {
        rec.preset = QualityPreset::Ultra;
        rec.quality_reason = "Ultra recomendado: GPU dedicada con " + format_gb(hw.gpu.dedicated_vram_mb) +
            " VRAM, " + std::to_string(hw.logical_threads) + " hilos y " +
            format_gb(hw.avail_ram_mb) + " de RAM disponible.";
    } else if ((!hw.gpu.is_integrated && vram_gb >= 4.0 && hw.logical_threads >= 4 && total_ram_gb >= 7.5 &&
                !(total_ram_gb <= 8.5 && avail_ram_gb < 1.8)) ||
               (hw.gpu.is_high_end_igpu && hw.logical_threads >= 4 && total_ram_gb >= 15.0)) {
        rec.preset = QualityPreset::High;
        if (hw.gpu.is_high_end_igpu) {
            rec.quality_reason = "Alto recomendado: iGPU de gama alta (" + hw.gpu.name + ") con " +
                format_gb(hw.total_ram_mb) + " de RAM.";
        } else {
            rec.quality_reason = "Alto recomendado: GPU dedicada con " + format_gb(hw.gpu.dedicated_vram_mb) +
                " VRAM y " + std::to_string(hw.logical_threads) + " hilos.";
        }
    } else if (((!hw.gpu.is_integrated && vram_gb >= 2.0) || hw.gpu.is_modern_igpu) &&
               hw.logical_threads >= 4 && total_ram_gb >= 7.5 &&
               !(total_ram_gb <= 8.5 && avail_ram_gb < 1.8)) {
        rec.preset = QualityPreset::Medium;
        if (hw.gpu.is_modern_igpu) {
            rec.quality_reason = "Medio recomendado: iGPU moderna (" + hw.gpu.name + ") con " +
                format_gb(hw.total_ram_mb) + " de RAM (1080p + PGXP + Texturas HD).";
        } else {
            rec.quality_reason = "Medio recomendado: GPU dedicada con " + format_gb(hw.gpu.dedicated_vram_mb) +
                " VRAM (1080p + PGXP + Texturas HD).";
        }
    } else {
        rec.preset = QualityPreset::Low;
        if (total_ram_gb <= 8.5 && avail_ram_gb < 1.8) {
            rec.quality_reason = "Bajo recomendado: RAM disponible ajustada (" + format_gb(hw.avail_ram_mb) +
                "); desactivar Texturas HD ahorra ~512 MB y evita paginación.";
        } else if (hw.gpu.is_integrated) {
            rec.quality_reason = "Bajo recomendado: GPU integrada estándar (" + hw.gpu.name +
                "); 720p + PGXP sin pack HD para fluidez estable.";
        } else {
            rec.quality_reason = "Bajo recomendado por VRAM/RAM moderada (" + format_gb(hw.gpu.dedicated_vram_mb) +
                " VRAM, " + format_gb(hw.total_ram_mb) + " RAM).";
        }
    }

    // 3. High refresh rate monitor hint
    if (hw.monitor_refresh_hz >= 100) {
        rec.monitor_hz_hint = "Tu monitor es de " + std::to_string(hw.monitor_refresh_hz) +
            " Hz (el juego corre a 60 FPS nativos; con FRAME GEN activado puedes aprovechar esos " +
            std::to_string(hw.monitor_refresh_hz) + " Hz).";
    }

    // 4. Frame-gen default by refresh rate: on a 60 Hz (or undetected) panel
    // extra generated frames only add latency, so autodetect defaults to 60.
    // Above 60 Hz leave the saved choice untouched.
    if (hw.monitor_refresh_hz <= 60) {
        rec.frame_gen_multiplier = "60";
    }

    return rec;
}

} // namespace bag2::config
