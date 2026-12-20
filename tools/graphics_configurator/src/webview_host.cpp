#include "webview_host.hpp"

#include "autotune_rules.hpp"
#include "config_store.hpp"
#include "hardware_probe.hpp"
#include "presets.hpp"
#include "../resources/resource.h"

#include <WebView2.h>
#include <shellapi.h>
#include <shlobj.h>
#include <shlwapi.h>

#include <atomic>
#include <filesystem>
#include <fstream>
#include <functional>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

namespace bag2::config {

namespace {

std::wstring utf8_to_wide(const std::string& s) {
    if (s.empty()) return {};
    int len = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), static_cast<int>(s.size()), nullptr, 0);
    if (len <= 0) return {};
    std::wstring out(static_cast<size_t>(len), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), static_cast<int>(s.size()), out.data(), len);
    return out;
}

std::string wide_to_utf8(const wchar_t* s) {
    if (!s || !*s) return {};
    int len = WideCharToMultiByte(CP_UTF8, 0, s, -1, nullptr, 0, nullptr, nullptr);
    if (len <= 1) return {};
    std::string out(static_cast<size_t>(len - 1), '\0');
    WideCharToMultiByte(CP_UTF8, 0, s, -1, out.data(), len, nullptr, nullptr);
    return out;
}

std::string json_escape(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (unsigned char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c < 0x20) {
                    char buf[8];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", c);
                    out += buf;
                } else {
                    out.push_back(static_cast<char>(c));
                }
        }
    }
    return out;
}

std::string json_str(const std::string& s) {
    return "\"" + json_escape(s) + "\"";
}

std::string json_bool(bool b) {
    return b ? "true" : "false";
}

// Lightweight JSON field extractor for simple flat objects from our own UI.
std::string extract_json_string(const std::string& json, const std::string& key) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = json.find(needle);
    if (pos == std::string::npos) return {};
    pos = json.find(':', pos + needle.size());
    if (pos == std::string::npos) return {};
    pos = json.find('"', pos + 1);
    if (pos == std::string::npos) return {};
    ++pos;
    std::string val;
    while (pos < json.size() && json[pos] != '"') {
        if (json[pos] == '\\' && pos + 1 < json.size()) {
            ++pos;
        }
        val.push_back(json[pos++]);
    }
    return val;
}

bool extract_json_bool(const std::string& json, const std::string& key, bool fallback = false) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = json.find(needle);
    if (pos == std::string::npos) return fallback;
    pos = json.find(':', pos + needle.size());
    if (pos == std::string::npos) return fallback;
    ++pos;
    while (pos < json.size() && (json[pos] == ' ' || json[pos] == '\t')) ++pos;
    if (json.compare(pos, 4, "true") == 0) return true;
    if (json.compare(pos, 5, "false") == 0) return false;
    return fallback;
}

std::string serialize_mods_json(const EffectiveModSettings& m) {
    std::ostringstream oss;
    oss << "{"
        << "\"internal_resolution\":" << json_str(m.internal_resolution) << ","
        << "\"pgxp_enabled\":" << json_bool(m.pgxp_enabled) << ","
        << "\"pgxp_culling\":" << json_bool(m.pgxp_culling) << ","
        << "\"pgxp_cpu_mode\":" << json_bool(m.pgxp_cpu_mode) << ","
        << "\"hd_textures_enabled\":" << json_bool(m.hd_textures_enabled) << ","
        << "\"hd_textures_replacements\":" << json_bool(m.hd_textures_replacements) << ","
        << "\"smoothing\":" << json_str(m.smoothing) << ","
        << "\"texture_filtering\":" << json_str(m.texture_filtering) << ","
        << "\"fmv_filtering\":" << json_str(m.fmv_filtering) << ","
        << "\"hd_intro_enabled\":" << json_bool(m.hd_intro_enabled)
        << "}";
    return oss.str();
}

std::string serialize_presets_catalog_json() {
    std::ostringstream oss;
    oss << "[";
    const auto& all = get_all_presets();
    for (size_t i = 0; i < all.size(); ++i) {
        if (i > 0) oss << ",";
        const auto& p = all[i];
        oss << "{"
            << "\"key\":" << json_str(p.key) << ","
            << "\"label\":" << json_str(p.label) << ","
            << "\"res_badge\":" << json_str(p.res_badge) << ","
            << "\"features_badge\":" << json_str(p.features_badge) << ","
            << "\"filter_badge\":" << json_str(p.filter_badge) << ","
            << "\"target_summary\":" << json_str(p.target_summary) << ","
            << "\"mods\":" << serialize_mods_json(p.mods)
            << "}";
    }
    oss << "]";
    return oss.str();
}

std::string serialize_hardware_json(const HardwareSnapshot& hw) {
    std::ostringstream oss;
    oss << "{"
        << "\"cpu_brand\":" << json_str(hw.cpu_brand) << ","
        << "\"physical_cores\":" << hw.physical_cores << ","
        << "\"logical_threads\":" << hw.logical_threads << ","
        << "\"cpu_usage_percent\":" << hw.cpu_usage_percent << ","
        << "\"total_ram_mb\":" << hw.total_ram_mb << ","
        << "\"avail_ram_mb\":" << hw.avail_ram_mb << ","
        << "\"monitor_width\":" << hw.monitor_width << ","
        << "\"monitor_height\":" << hw.monitor_height << ","
        << "\"monitor_refresh_hz\":" << hw.monitor_refresh_hz << ","
        << "\"gpu\":{"
        << "\"name\":" << json_str(hw.gpu.name) << ","
        << "\"dedicated_vram_mb\":" << hw.gpu.dedicated_vram_mb << ","
        << "\"shared_mem_mb\":" << hw.gpu.shared_mem_mb << ","
        << "\"is_integrated\":" << json_bool(hw.gpu.is_integrated)
        << "},"
        << "\"vulkan\":{"
        << "\"dll_found\":" << json_bool(hw.vulkan.dll_found) << ","
        << "\"hw_available\":" << json_bool(hw.vulkan.hw_available) << ","
        << "\"api_major\":" << hw.vulkan.api_major << ","
        << "\"api_minor\":" << hw.vulkan.api_minor << ","
        << "\"device_name\":" << json_str(hw.vulkan.device_name) << ","
        << "\"error_reason\":" << json_str(hw.vulkan.error_reason)
        << "}"
        << "}";
    return oss.str();
}

std::string serialize_recommendation_json(const AutotuneRecommendation& rec) {
    std::ostringstream oss;
    oss << "{"
        << "\"preset\":" << json_str(preset_to_key(rec.preset)) << ","
        << "\"renderer\":" << json_str(rec.renderer) << ","
        << "\"vulkan_recommended\":" << json_bool(rec.vulkan_recommended) << ","
        << "\"quality_reason\":" << json_str(rec.quality_reason) << ","
        << "\"engine_reason\":" << json_str(rec.engine_reason) << ","
        << "\"monitor_hz_hint\":" << json_str(rec.monitor_hz_hint) << ","
        << "\"vulkan_warning\":" << json_str(rec.vulkan_warning) << ","
        << "\"frame_gen_multiplier\":" << json_str(rec.frame_gen_multiplier)
        << "}";
    return oss.str();
}

std::string load_rcdata_string(int resource_id) {
    HMODULE hmod = GetModuleHandleW(nullptr);
    HRSRC res = FindResourceW(hmod, MAKEINTRESOURCEW(resource_id), RT_RCDATA);
    if (!res) return {};
    HGLOBAL glob = LoadResource(hmod, res);
    if (!glob) return {};
    DWORD sz = SizeofResource(hmod, res);
    const char* ptr = static_cast<const char*>(LockResource(glob));
    if (!ptr || sz == 0) return {};
    return std::string(ptr, sz);
}

std::string read_text_file(const std::filesystem::path& p) {
    std::ifstream ifs(p, std::ios::binary);
    if (!ifs) return {};
    std::ostringstream oss;
    oss << ifs.rdbuf();
    return oss.str();
}

std::string build_embedded_html(const std::filesystem::path& dev_ui_dir) {
    std::string html, css, js;
    if (!dev_ui_dir.empty() && std::filesystem::exists(dev_ui_dir / "index.html")) {
        html = read_text_file(dev_ui_dir / "index.html");
        css = read_text_file(dev_ui_dir / "styles.css");
        js = read_text_file(dev_ui_dir / "app.js");
    } else {
        html = load_rcdata_string(IDR_UI_HTML);
        css = load_rcdata_string(IDR_UI_CSS);
        js = load_rcdata_string(IDR_UI_JS);
    }

    const std::string css_tag = "<link rel=\"stylesheet\" href=\"styles.css\">";
    if (size_t pos = html.find(css_tag); pos != std::string::npos) {
        html.replace(pos, css_tag.size(), "<style>\n" + css + "\n</style>");
    }
    const std::string js_tag = "<script src=\"app.js\"></script>";
    if (size_t pos = html.find(js_tag); pos != std::string::npos) {
        html.replace(pos, js_tag.size(), "<script>\n" + js + "\n</script>");
    }
    return html;
}

std::filesystem::path get_webview_user_data_dir() {
    PWSTR local_app_data = nullptr;
    std::filesystem::path base;
    if (SUCCEEDED(SHGetKnownFolderPath(FOLDERID_LocalAppData, 0, nullptr, &local_app_data)) && local_app_data) {
        base = local_app_data;
        CoTaskMemFree(local_app_data);
    } else {
        base = std::filesystem::temp_directory_path();
    }
    return base / L"BAG2JP" / L"ConfigWebView2";
}

bool launch_game_exe(const std::filesystem::path& game_dir, const std::wstring& extra_args) {
    const auto exe_path = game_dir / L"BAG2JP.exe";
    if (!std::filesystem::exists(exe_path)) return false;

    std::wstring cmd = L"\"" + exe_path.wstring() + L"\"";
    if (!extra_args.empty()) {
        cmd += L" " + extra_args;
    }

    STARTUPINFOW si{};
    si.cb = sizeof(si);
    PROCESS_INFORMATION pi{};
    std::vector<wchar_t> cmd_buf(cmd.begin(), cmd.end());
    cmd_buf.push_back(L'\0');

    BOOL ok = CreateProcessW(
        exe_path.c_str(),
        cmd_buf.data(),
        nullptr,
        nullptr,
        FALSE,
        0,
        nullptr,
        game_dir.c_str(),
        &si,
        &pi);
    if (!ok) return false;

    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return true;
}

void show_webview2_missing_fallback(HWND hwnd, const std::filesystem::path& game_dir) {
    const wchar_t* msg =
        L"No se encontró Microsoft Edge WebView2 Runtime en este equipo.\n\n"
        L"• Pulsa SÍ para abrir la página oficial de descarga de Microsoft Edge WebView2.\n"
        L"• Pulsa NO para abrir directamente el launcher integrado de Bust A Groove 2.";
    int res = MessageBoxW(hwnd, msg, L"Bust A Groove 2 · Configuración Gráfica",
                          MB_YESNOCANCEL | MB_ICONINFORMATION);
    if (res == IDYES) {
        ShellExecuteW(nullptr, L"open",
            L"https://developer.microsoft.com/en-us/microsoft-edge/webview2/",
            nullptr, nullptr, SW_SHOWNORMAL);
    } else if (res == IDNO) {
        launch_game_exe(game_dir, L"");
    }
    PostMessageW(hwnd, WM_DESTROY, 0, 0);
}

// Simple non-WRL COM callback template with explicit Invoke signature
template <typename Interface, typename Arg1, typename Arg2>
class ComHandler final : public Interface {
public:
    using Callback = std::function<HRESULT(Arg1, Arg2)>;
    explicit ComHandler(Callback cb) : ref_(1), cb_(std::move(cb)) {}

    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) return E_POINTER;
        if (riid == IID_IUnknown) {
            *ppv = static_cast<IUnknown*>(this);
            AddRef();
            return S_OK;
        }
        *ppv = nullptr;
        return E_NOINTERFACE;
    }

    ULONG STDMETHODCALLTYPE AddRef() override { return ++ref_; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG r = --ref_;
        if (r == 0) delete this;
        return r;
    }

    HRESULT STDMETHODCALLTYPE Invoke(Arg1 a1, Arg2 a2) override {
        return cb_(a1, a2);
    }

private:
    std::atomic<ULONG> ref_;
    Callback cb_;
};

// Minimal non-WRL ICoreWebView2EnvironmentOptions to enable immediate audio autoplay.
class AutoplayEnvOptions final : public ICoreWebView2EnvironmentOptions {
public:
    AutoplayEnvOptions() : ref_(1) {}

    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) return E_POINTER;
        if (riid == IID_IUnknown || riid == IID_ICoreWebView2EnvironmentOptions) {
            *ppv = static_cast<ICoreWebView2EnvironmentOptions*>(this);
            AddRef();
            return S_OK;
        }
        *ppv = nullptr;
        return E_NOINTERFACE;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++ref_; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG r = --ref_;
        if (r == 0) delete this;
        return r;
    }

    HRESULT STDMETHODCALLTYPE get_AdditionalBrowserArguments(LPWSTR* value) override {
        if (!value) return E_POINTER;
        const wchar_t* args = L"--autoplay-policy=no-user-gesture-required";
        size_t bytes = (wcslen(args) + 1) * sizeof(wchar_t);
        *value = static_cast<LPWSTR>(CoTaskMemAlloc(bytes));
        if (!*value) return E_OUTOFMEMORY;
        memcpy(*value, args, bytes);
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE put_AdditionalBrowserArguments(LPCWSTR) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE get_Language(LPWSTR* value) override {
        if (value) *value = nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE put_Language(LPCWSTR) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE get_TargetCompatibleBrowserVersion(LPWSTR* value) override {
        if (value) *value = nullptr;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE put_TargetCompatibleBrowserVersion(LPCWSTR) override { return S_OK; }
    HRESULT STDMETHODCALLTYPE get_AllowSingleSignOnUsingOSPrimaryAccount(BOOL* value) override {
        if (value) *value = FALSE;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE put_AllowSingleSignOnUsingOSPrimaryAccount(BOOL) override { return S_OK; }

private:
    std::atomic<ULONG> ref_;
};

struct AutodetectPayload {
    HardwareSnapshot hw;
    AutotuneRecommendation rec;
};

} // namespace

struct WebViewHost::Impl {
    HWND hwnd = nullptr;
    std::filesystem::path game_dir;
    std::filesystem::path dev_ui_dir;

    ICoreWebView2Environment* env = nullptr;
    ICoreWebView2Controller* controller = nullptr;
    ICoreWebView2* webview = nullptr;
    EventRegistrationToken msg_token{};
    EventRegistrationToken res_token{};

    ConfigState config_state{};
    HardwareSnapshot hw_snapshot{};
    AutotuneRecommendation recommendation{};
    bool hw_probed = false;

    void post_json(const std::string& json) {
        if (!webview) return;
        std::wstring w = utf8_to_wide(json);
        webview->PostWebMessageAsJson(w.c_str());
    }

    void handle_web_message(const std::string& json) {
        const std::string action = extract_json_string(json, "action");

        if (action == "init") {
            std::string err;
            load_config(game_dir, config_state, err);
            if (!hw_probed) {
                hw_snapshot = probe_hardware();
                recommendation = evaluate_autotune(hw_snapshot);
                hw_probed = true;
            }
            // First run: preselect the hardware recommendation; saving applies it.
            if (!autoconfig_done(game_dir)) {
                config_state.effective_preset = recommendation.preset;
                config_state.renderer = recommendation.renderer;
                if (!recommendation.frame_gen_multiplier.empty())
                    config_state.frame_gen_multiplier = recommendation.frame_gen_multiplier;
            }
            const bool game_exe_found = std::filesystem::exists(game_dir / L"BAG2JP.exe");

            std::ostringstream oss;
            oss << "{"
                << "\"type\":\"init_result\","
                << "\"game_exe_found\":" << json_bool(game_exe_found) << ","
                << "\"presets_catalog\":" << serialize_presets_catalog_json() << ","
                << "\"hardware_snapshot\":" << serialize_hardware_json(hw_snapshot) << ","
                << "\"auto_recommendation\":" << serialize_recommendation_json(recommendation) << ","
                << "\"config_state\":{"
                << "\"effective_preset\":" << json_str(preset_to_key(config_state.effective_preset)) << ","
                << "\"renderer\":" << json_str(config_state.renderer) << ","
                << "\"external_frame_gen\":" << json_bool(config_state.external_frame_gen) << ","
      << "\"frame_gen_multiplier\":" << json_str(config_state.frame_gen_multiplier) << ","
                << "\"render_thread\":" << json_bool(config_state.render_thread) << ","
                << "\"mods\":" << serialize_mods_json(config_state.mods)
                << "}"
                << "}";
            post_json(oss.str());
        } else if (action == "autodetect") {
            HWND target = hwnd;
            std::thread([target]() {
                auto* payload = new AutodetectPayload();
                payload->hw = probe_hardware();
                payload->rec = evaluate_autotune(payload->hw);
                if (!PostMessageW(target, WM_APP_AUTODETECT_DONE, 0, reinterpret_cast<LPARAM>(payload))) {
                    delete payload;
                }
            }).detach();
        } else if (action == "save" || action == "save_and_play" || action == "save_and_close") {
            config_state.effective_preset = preset_from_key(extract_json_string(json, "preset"));
            config_state.renderer = extract_json_string(json, "renderer");
            config_state.external_frame_gen = extract_json_bool(json, "external_frame_gen", false);
    config_state.frame_gen_multiplier = extract_json_string(json, "frame_gen_multiplier");

            std::vector<std::string> saved_files;
            std::string err;
            bool ok = save_config(
                game_dir,
                config_state,
                hw_snapshot.monitor_width,
                hw_snapshot.logical_threads,
                saved_files,
                err);

            if (ok && action == "save_and_play") {
                if (launch_game_exe(game_dir, L"--no-launcher")) {
                    PostMessageW(hwnd, WM_DESTROY, 0, 0);
                    return;
                } else {
                    ok = false;
                    err = "Se guardó la configuración, pero no se pudo iniciar BAG2JP.exe.";
                }
            } else if (ok && action == "save_and_close") {
                PostMessageW(hwnd, WM_DESTROY, 0, 0);
                return;
            }

            std::ostringstream oss;
            oss << "{\"type\":\"save_result\",\"ok\":" << json_bool(ok)
                << ",\"error\":" << json_str(err) << "}";
            post_json(oss.str());
        } else if (action == "close_window") {
            PostMessageW(hwnd, WM_DESTROY, 0, 0);
        }
    }
};

WebViewHost::WebViewHost(HWND hwnd, std::filesystem::path game_dir, std::filesystem::path dev_ui_dir) {
    impl_ = new Impl();
    impl_->hwnd = hwnd;
    impl_->game_dir = std::move(game_dir);
    impl_->dev_ui_dir = std::move(dev_ui_dir);
}

WebViewHost::~WebViewHost() {
    if (impl_) {
        if (impl_->webview) {
            impl_->webview->remove_WebMessageReceived(impl_->msg_token);
            impl_->webview->remove_WebResourceRequested(impl_->res_token);
            impl_->webview->Release();
        }
        if (impl_->controller) {
            impl_->controller->Close();
            impl_->controller->Release();
        }
        if (impl_->env) {
            impl_->env->Release();
        }
        delete impl_;
        impl_ = nullptr;
    }
}

bool WebViewHost::initialize() {
    const auto user_data_dir = get_webview_user_data_dir();
    std::error_code ec;
    std::filesystem::create_directories(user_data_dir, ec);

    Impl* self = impl_;
    auto* env_handler = new ComHandler<
        ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler,
        HRESULT, ICoreWebView2Environment*>(
        [self](HRESULT res, ICoreWebView2Environment* env) -> HRESULT {
            if (FAILED(res) || !env) {
                show_webview2_missing_fallback(self->hwnd, self->game_dir);
                return S_OK;
            }
            self->env = env;
            self->env->AddRef();

            auto* ctrl_handler = new ComHandler<
                ICoreWebView2CreateCoreWebView2ControllerCompletedHandler,
                HRESULT, ICoreWebView2Controller*>(
                [self](HRESULT cres, ICoreWebView2Controller* controller) -> HRESULT {
                    if (FAILED(cres) || !controller) return S_OK;
                    self->controller = controller;
                    self->controller->AddRef();
                    self->controller->get_CoreWebView2(&self->webview);

                    RECT bounds{};
                    GetClientRect(self->hwnd, &bounds);
                    self->controller->put_Bounds(bounds);

                    if (self->webview) {
                        ICoreWebView2Settings* settings = nullptr;
                        if (SUCCEEDED(self->webview->get_Settings(&settings)) && settings) {
                            settings->put_AreDefaultContextMenusEnabled(FALSE);
                            settings->put_AreDevToolsEnabled(FALSE);
                            settings->put_IsStatusBarEnabled(FALSE);
                            settings->put_IsZoomControlEnabled(FALSE);
                            settings->Release();
                        }

                        auto* msg_handler = new ComHandler<
                            ICoreWebView2WebMessageReceivedEventHandler,
                            ICoreWebView2*, ICoreWebView2WebMessageReceivedEventArgs*>(
                            [self](ICoreWebView2*, ICoreWebView2WebMessageReceivedEventArgs* args) -> HRESULT {
                                LPWSTR raw = nullptr;
                                if (SUCCEEDED(args->get_WebMessageAsJson(&raw)) && raw) {
                                    std::string json = wide_to_utf8(raw);
                                    CoTaskMemFree(raw);
                                    self->handle_web_message(json);
                                }
                                return S_OK;
                            });
                        self->webview->add_WebMessageReceived(msg_handler, &self->msg_token);
                        msg_handler->Release();

                        // Serve embedded HTML and RCDATA audio from https://bag2jp.local/*
                        self->webview->AddWebResourceRequestedFilter(
                            L"https://bag2jp.local/*", COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL);

                        auto* res_handler = new ComHandler<
                            ICoreWebView2WebResourceRequestedEventHandler,
                            ICoreWebView2*, ICoreWebView2WebResourceRequestedEventArgs*>(
                            [self](ICoreWebView2*, ICoreWebView2WebResourceRequestedEventArgs* args) -> HRESULT {
                                ICoreWebView2WebResourceRequest* req = nullptr;
                                if (FAILED(args->get_Request(&req)) || !req) return S_OK;
                                LPWSTR uri_w = nullptr;
                                req->get_Uri(&uri_w);
                                req->Release();
                                if (!uri_w) return S_OK;
                                std::string uri = wide_to_utf8(uri_w);
                                CoTaskMemFree(uri_w);

                                std::string body;
                                const wchar_t* headers = L"Content-Type: application/octet-stream\r\nCache-Control: no-cache";
                                if (uri == "https://bag2jp.local/" || uri == "https://bag2jp.local/index.html") {
                                    body = build_embedded_html(self->dev_ui_dir);
                                    headers = L"Content-Type: text/html; charset=utf-8\r\nCache-Control: no-cache";
                                } else if (uri == "https://bag2jp.local/audio/bgm_menu.ogg") {
                                    body = load_rcdata_string(IDR_AUDIO_BGM_MENU);
                                    headers = L"Content-Type: audio/ogg\r\nCache-Control: max-age=3600";
                                } else if (uri == "https://bag2jp.local/audio/sfx_menu_enter.ogg") {
                                    body = load_rcdata_string(IDR_AUDIO_MENU_ENTER);
                                    headers = L"Content-Type: audio/ogg\r\nCache-Control: max-age=3600";
                                } else if (uri == "https://bag2jp.local/audio/sfx_menu_nav.ogg") {
                                    body = load_rcdata_string(IDR_AUDIO_MENU_NAV);
                                    headers = L"Content-Type: audio/ogg\r\nCache-Control: max-age=3600";
                                } else if (uri == "https://bag2jp.local/audio/sfx_memcard_load.ogg") {
                                    body = load_rcdata_string(IDR_AUDIO_MEMCARD_LOAD);
                                    headers = L"Content-Type: audio/ogg\r\nCache-Control: max-age=3600";
                                } else if (uri == "https://bag2jp.local/audio/sfx_menu_accept.ogg") {
                                    body = load_rcdata_string(IDR_AUDIO_MENU_ACCEPT);
                                    headers = L"Content-Type: audio/ogg\r\nCache-Control: max-age=3600";
                                }

                                if (!body.empty() && self->env) {
                                    IStream* stream = SHCreateMemStream(
                                        reinterpret_cast<const BYTE*>(body.data()),
                                        static_cast<UINT>(body.size()));
                                    if (stream) {
                                        ICoreWebView2WebResourceResponse* resp = nullptr;
                                        if (SUCCEEDED(self->env->CreateWebResourceResponse(
                                                stream, 200, L"OK", headers, &resp)) && resp) {
                                            args->put_Response(resp);
                                            resp->Release();
                                        }
                                        stream->Release();
                                    }
                                }
                                return S_OK;
                            });
                        self->webview->add_WebResourceRequested(res_handler, &self->res_token);
                        res_handler->Release();

                        self->webview->Navigate(L"https://bag2jp.local/index.html");
                    }
                    return S_OK;
                });

            env->CreateCoreWebView2Controller(self->hwnd, ctrl_handler);
            ctrl_handler->Release();
            return S_OK;
        });

    using PFN_CreateCoreWebView2EnvironmentWithOptions = HRESULT(STDAPICALLTYPE*)(
        PCWSTR, PCWSTR, ICoreWebView2EnvironmentOptions*,
        ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler*);

    // Load the Microsoft-signed WebView2Loader.dll installed next to the exe.
    // Writing an embedded DLL to disk and loading it looks like a dropper to
    // antivirus heuristics, so the loader is never extracted at runtime.
    PFN_CreateCoreWebView2EnvironmentWithOptions pfn_create_env = nullptr;
    {
        wchar_t exe_path[MAX_PATH] = {};
        GetModuleFileNameW(nullptr, exe_path, MAX_PATH);
        const auto dll_path =
            std::filesystem::path(exe_path).parent_path() / L"WebView2Loader.dll";
        HMODULE loader = LoadLibraryExW(dll_path.c_str(), nullptr,
                                        LOAD_WITH_ALTERED_SEARCH_PATH);
        if (loader) {
            pfn_create_env = reinterpret_cast<PFN_CreateCoreWebView2EnvironmentWithOptions>(
                GetProcAddress(loader, "CreateCoreWebView2EnvironmentWithOptions"));
        }
    }

    HRESULT hr = E_FAIL;
    if (pfn_create_env) {
        SetEnvironmentVariableW(
            L"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS",
            L"--autoplay-policy=no-user-gesture-required");
        hr = pfn_create_env(nullptr, user_data_dir.c_str(), nullptr, env_handler);
    }
    env_handler->Release();

    if (FAILED(hr)) {
        show_webview2_missing_fallback(impl_->hwnd, impl_->game_dir);
        return false;
    }
    return true;
}

void WebViewHost::resize() {
    if (impl_ && impl_->controller) {
        RECT bounds{};
        GetClientRect(impl_->hwnd, &bounds);
        impl_->controller->put_Bounds(bounds);
    }
}

void WebViewHost::request_close() {
    if (impl_ && impl_->webview) {
        impl_->post_json("{\"type\":\"request_close\"}");
    } else if (impl_) {
        PostMessageW(impl_->hwnd, WM_DESTROY, 0, 0);
    }
}

void WebViewHost::on_worker_message(WPARAM, LPARAM lparam) {
    auto* payload = reinterpret_cast<AutodetectPayload*>(lparam);
    if (!payload) return;
    if (impl_) {
        impl_->hw_snapshot = payload->hw;
        impl_->recommendation = payload->rec;
        impl_->hw_probed = true;

        std::ostringstream oss;
        oss << "{"
            << "\"type\":\"autodetect_result\","
            << "\"hardware_snapshot\":" << serialize_hardware_json(impl_->hw_snapshot) << ","
            << "\"auto_recommendation\":" << serialize_recommendation_json(impl_->recommendation)
            << "}";
        impl_->post_json(oss.str());
    }
    delete payload;
}

} // namespace bag2::config
