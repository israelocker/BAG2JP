#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#ifndef WINVER
#define WINVER 0x0A00
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <dwmapi.h>
#include <shellapi.h>

#include "webview_host.hpp"
#include "autotune_rules.hpp"
#include "config_store.hpp"
#include "hardware_probe.hpp"
#include "../resources/resource.h"

#include <filesystem>
#include <memory>
#include <string>

namespace {

constexpr int kInitialDipWidth = 940;
constexpr int kInitialDipHeight = 700;
constexpr int kMinDipWidth = 860;
constexpr int kMinDipHeight = 640;

std::unique_ptr<bag2::config::WebViewHost> g_host;

void enable_dark_titlebar(HWND hwnd) {
    BOOL dark = TRUE;
    // DWMWA_USE_IMMERSIVE_DARK_MODE = 20
    DwmSetWindowAttribute(hwnd, 20, &dark, sizeof(dark));
    // DWMWA_CAPTION_COLOR = 35 (#141923 ink black frame for BAG2 pop-art aesthetic)
    COLORREF caption_col = RGB(20, 25, 35);
    DwmSetWindowAttribute(hwnd, 35, &caption_col, sizeof(caption_col));
    // DWMWA_TEXT_COLOR = 36 (crisp white title text)
    COLORREF text_col = RGB(248, 251, 255);
    DwmSetWindowAttribute(hwnd, 36, &text_col, sizeof(text_col));
}

int scale_dip(int dip, UINT dpi) {
    return MulDiv(dip, static_cast<int>(dpi), 96);
}

LRESULT CALLBACK wnd_proc(HWND hwnd, UINT msg, WPARAM wparam, LPARAM lparam) {
    switch (msg) {
        case WM_SIZE:
            if (g_host) g_host->resize();
            return 0;
        case WM_GETMINMAXINFO: {
            auto* mmi = reinterpret_cast<MINMAXINFO*>(lparam);
            UINT dpi = GetDpiForWindow(hwnd);
            if (dpi == 0) dpi = 96;
            mmi->ptMinTrackSize.x = scale_dip(kMinDipWidth, dpi);
            mmi->ptMinTrackSize.y = scale_dip(kMinDipHeight, dpi);
            return 0;
        }
        case bag2::config::WM_APP_AUTODETECT_DONE:
            if (g_host) g_host->on_worker_message(wparam, lparam);
            return 0;
        case WM_CLOSE:
            if (g_host) {
                g_host->request_close();
                return 0;
            }
            DestroyWindow(hwnd);
            return 0;
        case WM_DESTROY:
            g_host.reset();
            PostQuitMessage(0);
            return 0;
        default:
            return DefWindowProcW(hwnd, msg, wparam, lparam);
    }
}

std::filesystem::path get_exe_dir() {
    wchar_t buf[MAX_PATH] = {};
    GetModuleFileNameW(nullptr, buf, MAX_PATH);
    return std::filesystem::path(buf).parent_path();
}

// Headless first-run setup used by the installer: probe the hardware, apply the
// recommended preset/renderer (including mod values) and exit. 0 = saved.
int run_autoconfig(const std::filesystem::path& game_dir) {
    using namespace bag2::config;
    ConfigState state;
    std::string err;
    load_config(game_dir, state, err);
    const HardwareSnapshot hw = probe_hardware();
    const AutotuneRecommendation rec = evaluate_autotune(hw);
    state.effective_preset = rec.preset;
    state.renderer = rec.renderer;
    std::vector<std::string> saved_files;
    return save_config(game_dir, state, hw.monitor_width, hw.logical_threads,
                       saved_files, err) ? 0 : 2;
}

} // namespace

int WINAPI wWinMain(HINSTANCE hinst, HINSTANCE, PWSTR, int show_cmd) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);

    std::filesystem::path game_dir = get_exe_dir();
    std::filesystem::path dev_ui_dir;

    int argc = 0;
    LPWSTR* argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    bool autoconfig = false;
    if (argv) {
        for (int i = 1; i < argc; ++i) {
            std::wstring arg = argv[i];
            if (arg == L"--autoconfig") {
                autoconfig = true;
            } else if (i + 1 >= argc) {
                break;
            } else if (arg == L"--game-dir") {
                game_dir = argv[++i];
            } else if (arg == L"--dev-ui") {
                dev_ui_dir = argv[++i];
            }
        }
        LocalFree(argv);
    }
    if (autoconfig) {
        const int rc = run_autoconfig(game_dir);
        CoUninitialize();
        return rc;
    }

    const wchar_t* kClassName = L"BAG2JP_GraphicsConfigurator_Wnd";
    WNDCLASSEXW wc{};
    wc.cbSize = sizeof(wc);
    wc.lpfnWndProc = wnd_proc;
    wc.hInstance = hinst;
    wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    wc.hIcon = LoadIconW(hinst, MAKEINTRESOURCEW(IDI_APP_ICON));
    wc.hIconSm = static_cast<HICON>(LoadImageW(hinst, MAKEINTRESOURCEW(IDI_APP_ICON), IMAGE_ICON, GetSystemMetrics(SM_CXSMICON), GetSystemMetrics(SM_CYSMICON), 0));
    wc.hbrBackground = CreateSolidBrush(RGB(11, 14, 23));
    wc.lpszClassName = kClassName;
    RegisterClassExW(&wc);

    // Center window on primary monitor using system DPI
    UINT dpi = GetDpiForSystem();
    if (dpi == 0) dpi = 96;
    int win_w = scale_dip(kInitialDipWidth, dpi);
    int win_h = scale_dip(kInitialDipHeight, dpi);

    RECT work_area{};
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &work_area, 0);
    int pos_x = work_area.left + ((work_area.right - work_area.left) - win_w) / 2;
    int pos_y = work_area.top + ((work_area.bottom - work_area.top) - win_h) / 2;

    HWND hwnd = CreateWindowExW(
        0,
        kClassName,
        L"Bust A Groove 2 · Configuración Gráfica",
        WS_OVERLAPPEDWINDOW,
        pos_x, pos_y, win_w, win_h,
        nullptr, nullptr, hinst, nullptr);

    if (!hwnd) {
        CoUninitialize();
        return 1;
    }

    enable_dark_titlebar(hwnd);
    ShowWindow(hwnd, show_cmd);
    UpdateWindow(hwnd);

    g_host = std::make_unique<bag2::config::WebViewHost>(hwnd, game_dir, dev_ui_dir);
    g_host->initialize();

    MSG msg{};
    while (GetMessageW(&msg, nullptr, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }

    g_host.reset();
    CoUninitialize();
    return 0;
}
