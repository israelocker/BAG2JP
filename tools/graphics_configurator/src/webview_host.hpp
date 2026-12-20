#pragma once

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

#include <filesystem>
#include <string>

namespace bag2::config {

class WebViewHost {
public:
    WebViewHost(HWND hwnd, std::filesystem::path game_dir, std::filesystem::path dev_ui_dir = {});
    ~WebViewHost();

    bool initialize();
    void resize();
    void request_close();
    void on_worker_message(WPARAM wparam, LPARAM lparam);

private:
    struct Impl;
    Impl* impl_ = nullptr;
};

constexpr UINT WM_APP_AUTODETECT_DONE = WM_APP + 10;

} // namespace bag2::config
