#include "vulkan_probe.hpp"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

#include <cstdint>
#include <cstring>
#include <vector>

namespace bag2::config {

namespace {

using VkResult = int32_t;
using VkFlags = uint32_t;
using VkInstance = void*;
using VkPhysicalDevice = void*;
using PFN_vkVoidFunction = void(__stdcall*)();

constexpr VkResult VK_SUCCESS_VAL = 0;
constexpr uint32_t VK_STRUCTURE_TYPE_APPLICATION_INFO_VAL = 0;
constexpr uint32_t VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO_VAL = 1;

constexpr uint32_t VK_PHYSICAL_DEVICE_TYPE_OTHER_VAL = 0;
constexpr uint32_t VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU_VAL = 1;
constexpr uint32_t VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU_VAL = 2;
constexpr uint32_t VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU_VAL = 3;
constexpr uint32_t VK_PHYSICAL_DEVICE_TYPE_CPU_VAL = 4;

inline uint32_t vk_make_version(uint32_t major, uint32_t minor, uint32_t patch) {
    return (major << 22) | (minor << 12) | patch;
}

inline uint32_t vk_version_major(uint32_t v) { return (v >> 22) & 0x7Fu; }
inline uint32_t vk_version_minor(uint32_t v) { return (v >> 12) & 0x3FFu; }
inline uint32_t vk_version_patch(uint32_t v) { return v & 0xFFFu; }

struct VkApplicationInfoMin {
    uint32_t sType;
    const void* pNext;
    const char* pApplicationName;
    uint32_t applicationVersion;
    const char* pEngineName;
    uint32_t engineVersion;
    uint32_t apiVersion;
};

struct VkInstanceCreateInfoMin {
    uint32_t sType;
    const void* pNext;
    VkFlags flags;
    const VkApplicationInfoMin* pApplicationInfo;
    uint32_t enabledLayerCount;
    const char* const* ppEnabledLayerNames;
    uint32_t enabledExtensionCount;
    const char* const* ppEnabledExtensionNames;
};

// Matches Vulkan 1.0+ VkPhysicalDeviceProperties layout (824 bytes on x64).
struct VkPhysicalDevicePropertiesMin {
    uint32_t apiVersion;
    uint32_t driverVersion;
    uint32_t vendorID;
    uint32_t deviceID;
    uint32_t deviceType;
    char deviceName[256];
    uint8_t pipelineCacheUUID[16];
    uint8_t tail_padding[1024]; // Generous buffer for limits + sparseProperties
};

using PFN_vkGetInstanceProcAddr = PFN_vkVoidFunction(__stdcall*)(VkInstance, const char*);
using PFN_vkEnumerateInstanceVersion = VkResult(__stdcall*)(uint32_t*);
using PFN_vkCreateInstance = VkResult(__stdcall*)(const VkInstanceCreateInfoMin*, const void*, VkInstance*);
using PFN_vkDestroyInstance = void(__stdcall*)(VkInstance, const void*);
using PFN_vkEnumeratePhysicalDevices = VkResult(__stdcall*)(VkInstance, uint32_t*, VkPhysicalDevice*);
using PFN_vkGetPhysicalDeviceProperties = void(__stdcall*)(VkPhysicalDevice, VkPhysicalDevicePropertiesMin*);

struct RawVulkanProbe {
    bool dll_found = false;
    bool hw_available = false;
    uint32_t api_version = 0;
    uint32_t device_type = VK_PHYSICAL_DEVICE_TYPE_OTHER_VAL;
    char device_name[256] = {};
    const char* error_code = nullptr;
};

// Pure C-style SEH-safe function (no C++ objects with destructors).
void probe_vulkan_seh(RawVulkanProbe* out) {
    HMODULE mod = LoadLibraryW(L"vulkan-1.dll");
    if (!mod) {
        out->dll_found = false;
        out->error_code = "No se encontró vulkan-1.dll en el sistema.";
        return;
    }
    out->dll_found = true;

    VkInstance instance = nullptr;
    PFN_vkDestroyInstance pfn_destroy = nullptr;

#ifdef _MSC_VER
    __try {
#endif
        auto pfn_get_proc = reinterpret_cast<PFN_vkGetInstanceProcAddr>(
            GetProcAddress(mod, "vkGetInstanceProcAddr"));
        if (!pfn_get_proc) {
            out->error_code = "vulkan-1.dll no exporta vkGetInstanceProcAddr.";
            FreeLibrary(mod);
            return;
        }

        uint32_t loader_version = vk_make_version(1, 0, 0);
        auto pfn_enum_ver = reinterpret_cast<PFN_vkEnumerateInstanceVersion>(
            pfn_get_proc(nullptr, "vkEnumerateInstanceVersion"));
        if (pfn_enum_ver) {
            uint32_t v = 0;
            if (pfn_enum_ver(&v) == VK_SUCCESS_VAL && v != 0) {
                loader_version = v;
            }
        }

        auto pfn_create = reinterpret_cast<PFN_vkCreateInstance>(
            pfn_get_proc(nullptr, "vkCreateInstance"));
        if (!pfn_create) {
            out->error_code = "No se pudo resolver vkCreateInstance.";
            FreeLibrary(mod);
            return;
        }

        VkApplicationInfoMin app_info{};
        app_info.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO_VAL;
        app_info.pApplicationName = "BAG2JP_Config";
        app_info.applicationVersion = 1;
        app_info.pEngineName = "BAG2JP";
        app_info.engineVersion = 1;
        app_info.apiVersion = vk_make_version(1, 0, 0);

        VkInstanceCreateInfoMin create_info{};
        create_info.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO_VAL;
        create_info.pApplicationInfo = &app_info;

        VkResult res = pfn_create(&create_info, nullptr, &instance);
        if (res != VK_SUCCESS_VAL || !instance) {
            out->error_code = "vkCreateInstance falló al inicializar el driver Vulkan.";
            FreeLibrary(mod);
            return;
        }

        pfn_destroy = reinterpret_cast<PFN_vkDestroyInstance>(
            pfn_get_proc(instance, "vkDestroyInstance"));
        auto pfn_enum_devs = reinterpret_cast<PFN_vkEnumeratePhysicalDevices>(
            pfn_get_proc(instance, "vkEnumeratePhysicalDevices"));
        auto pfn_get_props = reinterpret_cast<PFN_vkGetPhysicalDeviceProperties>(
            pfn_get_proc(instance, "vkGetPhysicalDeviceProperties"));

        if (!pfn_enum_devs || !pfn_get_props) {
            out->error_code = "No se pudieron resolver funciones de dispositivos Vulkan.";
            if (pfn_destroy) pfn_destroy(instance, nullptr);
            FreeLibrary(mod);
            return;
        }

        uint32_t dev_count = 0;
        res = pfn_enum_devs(instance, &dev_count, nullptr);
        if (res != VK_SUCCESS_VAL || dev_count == 0) {
            out->error_code = "No se detectó ninguna GPU física compatible con Vulkan.";
            if (pfn_destroy) pfn_destroy(instance, nullptr);
            FreeLibrary(mod);
            return;
        }

        if (dev_count > 16) dev_count = 16;
        VkPhysicalDevice devices[16] = {};
        res = pfn_enum_devs(instance, &dev_count, devices);
        if (res != VK_SUCCESS_VAL || dev_count == 0) {
            out->error_code = "Error al enumerar dispositivos Vulkan.";
            if (pfn_destroy) pfn_destroy(instance, nullptr);
            FreeLibrary(mod);
            return;
        }

        // Prefer discrete GPU over integrated GPU; ignore CPU rasterizers.
        int best_score = -1;
        VkPhysicalDevicePropertiesMin best_props{};
        for (uint32_t i = 0; i < dev_count; ++i) {
            VkPhysicalDevicePropertiesMin props{};
            pfn_get_props(devices[i], &props);
            int score = -1;
            if (props.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU_VAL) {
                score = 30;
            } else if (props.deviceType == VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU_VAL) {
                score = 20;
            } else if (props.deviceType == VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU_VAL) {
                score = 10;
            } else {
                // Skip CPU (SwiftShader / llvmpipe) and unknown.
                continue;
            }
            if (score > best_score) {
                best_score = score;
                best_props = props;
            }
        }

        if (best_score < 0) {
            out->error_code = "Solo se detectó un rasterizador Vulkan por CPU (sin GPU por hardware).";
        } else {
            out->hw_available = true;
            // Effective API version is min(loader, device) when loader >= 1.1, or device version.
            uint32_t eff_ver = best_props.apiVersion;
            if (loader_version < eff_ver) eff_ver = loader_version;
            out->api_version = eff_ver;
            out->device_type = best_props.deviceType;
            std::memcpy(out->device_name, best_props.deviceName, sizeof(out->device_name) - 1);
            out->device_name[sizeof(out->device_name) - 1] = '\0';
        }

        if (pfn_destroy) pfn_destroy(instance, nullptr);
#ifdef _MSC_VER
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        out->hw_available = false;
        out->error_code = "El driver Vulkan lanzó una excepción durante el sondeo.";
    }
#endif

    FreeLibrary(mod);
}

} // namespace

VulkanProbeResult probe_vulkan_hardware() {
    RawVulkanProbe raw{};
    probe_vulkan_seh(&raw);

    VulkanProbeResult result{};
    result.dll_found = raw.dll_found;
    result.hw_available = raw.hw_available;
    if (raw.hw_available) {
        result.api_major = vk_version_major(raw.api_version);
        result.api_minor = vk_version_minor(raw.api_version);
        result.api_patch = vk_version_patch(raw.api_version);
        result.device_name = raw.device_name;
        switch (raw.device_type) {
            case VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU_VAL: result.device_type = "discrete"; break;
            case VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU_VAL: result.device_type = "integrated"; break;
            case VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU_VAL: result.device_type = "virtual"; break;
            case VK_PHYSICAL_DEVICE_TYPE_CPU_VAL: result.device_type = "cpu"; break;
            default: result.device_type = "other"; break;
        }
    }
    if (raw.error_code) {
        result.error_reason = raw.error_code;
    }
    return result;
}

} // namespace bag2::config
