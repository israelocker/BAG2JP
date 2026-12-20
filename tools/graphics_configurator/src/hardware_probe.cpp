#include "hardware_probe.hpp"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <dxgi.h>
#include <intrin.h>

#include <algorithm>
#include <cctype>
#include <cstring>
#include <vector>

namespace bag2::config {

namespace {

std::string to_lower_ascii(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) {
        return static_cast<char>(std::tolower(c));
    });
    return s;
}

std::string wide_to_utf8(const wchar_t* wstr) {
    if (!wstr || !*wstr) return {};
    int len = WideCharToMultiByte(CP_UTF8, 0, wstr, -1, nullptr, 0, nullptr, nullptr);
    if (len <= 1) return {};
    std::string out(static_cast<size_t>(len - 1), '\0');
    WideCharToMultiByte(CP_UTF8, 0, wstr, -1, out.data(), len, nullptr, nullptr);
    return out;
}

std::string trim_spaces(std::string s) {
    auto is_ws = [](unsigned char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; };
    while (!s.empty() && is_ws(static_cast<unsigned char>(s.front()))) s.erase(s.begin());
    while (!s.empty() && is_ws(static_cast<unsigned char>(s.back()))) s.pop_back();
    // Collapse multiple spaces
    std::string out;
    bool prev_space = false;
    for (char c : s) {
        if (c == ' ') {
            if (!prev_space) out.push_back(c);
            prev_space = true;
        } else {
            out.push_back(c);
            prev_space = false;
        }
    }
    return out;
}

std::string read_cpu_brand() {
    int info[4] = {};
    __cpuid(info, 0x80000000);
    unsigned int max_ext = static_cast<unsigned int>(info[0]);
    if (max_ext < 0x80000004u) {
        return "CPU desconocida";
    }
    char brand[49] = {};
    __cpuid(reinterpret_cast<int*>(brand), 0x80000002);
    __cpuid(reinterpret_cast<int*>(brand + 16), 0x80000003);
    __cpuid(reinterpret_cast<int*>(brand + 32), 0x80000004);
    brand[48] = '\0';
    return trim_spaces(brand);
}

int read_physical_cores() {
    DWORD len = 0;
    GetLogicalProcessorInformationEx(RelationProcessorCore, nullptr, &len);
    if (len == 0) return 0;
    std::vector<uint8_t> buf(len);
    if (!GetLogicalProcessorInformationEx(
            RelationProcessorCore,
            reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(buf.data()),
            &len)) {
        return 0;
    }
    int cores = 0;
    DWORD offset = 0;
    while (offset < len) {
        auto* rec = reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(buf.data() + offset);
        if (rec->Relationship == RelationProcessorCore) {
            ++cores;
        }
        if (rec->Size == 0) break;
        offset += rec->Size;
    }
    return cores;
}

uint64_t filetime_to_u64(const FILETIME& ft) {
    return (static_cast<uint64_t>(ft.dwHighDateTime) << 32) | ft.dwLowDateTime;
}

int sample_cpu_usage_percent() {
    FILETIME idle1{}, kern1{}, user1{};
    FILETIME idle2{}, kern2{}, user2{};
    if (!GetSystemTimes(&idle1, &kern1, &user1)) return 0;
    Sleep(150);
    if (!GetSystemTimes(&idle2, &kern2, &user2)) return 0;

    uint64_t idle = filetime_to_u64(idle2) - filetime_to_u64(idle1);
    uint64_t kern = filetime_to_u64(kern2) - filetime_to_u64(kern1);
    uint64_t user = filetime_to_u64(user2) - filetime_to_u64(user1);
    uint64_t total = kern + user;
    if (total == 0) return 0;
    if (idle >= total) return 0;
    int pct = static_cast<int>(((total - idle) * 100ULL) / total);
    if (pct < 0) pct = 0;
    if (pct > 100) pct = 100;
    return pct;
}

bool contains_any(const std::string& haystack, std::initializer_list<const char*> needles) {
    for (const char* n : needles) {
        if (haystack.find(n) != std::string::npos) return true;
    }
    return false;
}

} // namespace

void classify_gpu_capabilities(GpuInfo& gpu) {
    const std::string low = to_lower_ascii(gpu.name);

    if (contains_any(low, {"microsoft basic render", "parsec", "virtual display", "virtual", "llvmpipe", "swiftshader"})) {
        gpu.is_software = true;
    }

    // Legacy Intel HD pre-Gen9 (unstable or incomplete Vulkan)
    if (gpu.vendor_id == 0x8086 && contains_any(low, {
            "hd graphics 2000", "hd graphics 2500", "hd graphics 3000",
            "hd graphics 4000", "hd graphics 4200", "hd graphics 4400", "hd graphics 4600",
            "hd graphics 5000", "hd graphics 5300", "hd graphics 5500", "hd graphics 5600",
            "iris graphics 5100", "iris pro graphics 5200"})) {
        gpu.is_integrated = true;
        gpu.is_legacy_igpu = true;
        return;
    }

    // High-end modern iGPUs (Radeon 780M / 880M / 890M)
    if (contains_any(low, {"780m", "880m", "890m"})) {
        gpu.is_integrated = true;
        gpu.is_modern_igpu = true;
        gpu.is_high_end_igpu = true;
        return;
    }

    // Modern iGPUs (Iris Xe, Arc iGPU, Radeon 680M/760M, Vega 8/10/11)
    if (contains_any(low, {"iris xe", "iris(r) xe", "680m", "760m", "vega 8", "vega 10", "vega 11"})) {
        gpu.is_integrated = true;
        gpu.is_modern_igpu = true;
        return;
    }

    // Intel Arc iGPU (integrated, < 2 GB dedicated VRAM) vs Arc discrete (>= 2 GB dedicated)
    if (gpu.vendor_id == 0x8086 && low.find("arc") != std::string::npos) {
        if (gpu.dedicated_vram_mb < 2048) {
            gpu.is_integrated = true;
            gpu.is_modern_igpu = true;
            return;
        }
        gpu.is_integrated = false;
        return;
    }

    // Standard Intel UHD / HD integrated
    if (gpu.vendor_id == 0x8086 && gpu.dedicated_vram_mb < 2048) {
        gpu.is_integrated = true;
        return;
    }

    // Generic AMD APU / Vega 3-11 / Radeon(TM) Graphics (UMA can be >= 2048 MB)
    if (gpu.vendor_id == 0x1002 &&
        contains_any(low, {"vega 3", "vega 6", "vega 8", "vega 10", "vega 11",
                           "radeon(tm) graphics", "radeon graphics", "apu"})) {
        gpu.is_integrated = true;
        return;
    }

    // Dedicated GPU heuristic: NVIDIA/AMD/Intel with >= 1.5 GB dedicated VRAM
    if (gpu.dedicated_vram_mb >= 1536) {
        gpu.is_integrated = false;
    } else if (gpu.vendor_id != 0x10DE && gpu.dedicated_vram_mb < 1024) {
        gpu.is_integrated = true;
    }
}

HardwareSnapshot probe_hardware() {
    HardwareSnapshot snap{};

    // 1. CPU
    snap.cpu_brand = read_cpu_brand();
    snap.logical_threads = static_cast<int>(GetActiveProcessorCount(ALL_PROCESSOR_GROUPS));
    snap.physical_cores = read_physical_cores();
    if (snap.physical_cores <= 0) {
        snap.physical_cores = (snap.logical_threads > 1) ? (snap.logical_threads / 2) : 1;
    }
    snap.cpu_usage_percent = sample_cpu_usage_percent();

    // 2. RAM
    MEMORYSTATUSEX mem{};
    mem.dwLength = sizeof(mem);
    if (GlobalMemoryStatusEx(&mem)) {
        snap.total_ram_mb = mem.ullTotalPhys / (1024ULL * 1024ULL);
        snap.avail_ram_mb = mem.ullAvailPhys / (1024ULL * 1024ULL);
    }

    // 3. Monitor
    DEVMODEW dm{};
    dm.dmSize = sizeof(dm);
    if (EnumDisplaySettingsW(nullptr, ENUM_CURRENT_SETTINGS, &dm)) {
        if (dm.dmPelsWidth > 0) snap.monitor_width = static_cast<int>(dm.dmPelsWidth);
        if (dm.dmPelsHeight > 0) snap.monitor_height = static_cast<int>(dm.dmPelsHeight);
        if (dm.dmDisplayFrequency > 1) snap.monitor_refresh_hz = static_cast<int>(dm.dmDisplayFrequency);
    }

    // 4. GPU via dynamic dxgi.dll
    using PFN_CreateDXGIFactory1 = HRESULT(WINAPI*)(REFIID, void**);
    HMODULE dxgi = LoadLibraryW(L"dxgi.dll");
    if (dxgi) {
        auto pfn_create = reinterpret_cast<PFN_CreateDXGIFactory1>(
            GetProcAddress(dxgi, "CreateDXGIFactory1"));
        if (pfn_create) {
            IDXGIFactory1* factory = nullptr;
            if (SUCCEEDED(pfn_create(__uuidof(IDXGIFactory1), reinterpret_cast<void**>(&factory))) && factory) {
                std::vector<GpuInfo> candidates;
                for (UINT i = 0;; ++i) {
                    IDXGIAdapter1* adapter = nullptr;
                    if (factory->EnumAdapters1(i, &adapter) == DXGI_ERROR_NOT_FOUND) break;
                    if (!adapter) continue;

                    DXGI_ADAPTER_DESC1 desc{};
                    if (SUCCEEDED(adapter->GetDesc1(&desc))) {
                        if ((desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) == 0) {
                            GpuInfo g{};
                            g.name = trim_spaces(wide_to_utf8(desc.Description));
                            g.vendor_id = desc.VendorId;
                            g.device_id = desc.DeviceId;
                            g.dedicated_vram_mb = static_cast<uint64_t>(desc.DedicatedVideoMemory) / (1024ULL * 1024ULL);
                            g.shared_mem_mb = static_cast<uint64_t>(desc.SharedSystemMemory) / (1024ULL * 1024ULL);
                            classify_gpu_capabilities(g);
                            if (!g.is_software) {
                                candidates.push_back(g);
                            }
                        }
                    }
                    adapter->Release();
                }
                factory->Release();

                snap.gpu_count = static_cast<int>(candidates.size());
                snap.has_dual_gpu = candidates.size() >= 2;
                if (!candidates.empty()) {
                    // Prioritize dedicated GPU with highest VRAM, then modern iGPU, then any.
                    auto score_gpu = [](const GpuInfo& g) -> uint64_t {
                        uint64_t s = g.dedicated_vram_mb;
                        if (!g.is_integrated) s += 1000000ULL;
                        else if (g.is_high_end_igpu) s += 500000ULL;
                        else if (g.is_modern_igpu) s += 250000ULL;
                        return s;
                    };
                    auto best = std::max_element(candidates.begin(), candidates.end(),
                        [&](const GpuInfo& a, const GpuInfo& b) {
                            return score_gpu(a) < score_gpu(b);
                        });
                    snap.gpu = *best;
                }
            }
        }
        FreeLibrary(dxgi);
    }

    if (snap.gpu.name.empty()) {
        snap.gpu.name = "GPU no detectada";
        snap.gpu.is_software = true;
    }

    // 5. Vulkan dynamic hardware probe
    snap.vulkan = probe_vulkan_hardware();

    return snap;
}

} // namespace bag2::config
