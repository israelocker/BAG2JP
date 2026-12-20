#include "config_store.hpp"

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>

#include <algorithm>
#include <cctype>
#include <fstream>
#include <map>
#include <sstream>
#include <unordered_map>

namespace bag2::config {

namespace {

std::string trim(std::string s) {
    auto is_ws = [](unsigned char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; };
    while (!s.empty() && is_ws(static_cast<unsigned char>(s.front()))) s.erase(s.begin());
    while (!s.empty() && is_ws(static_cast<unsigned char>(s.back()))) s.pop_back();
    return s;
}

std::string to_lower(std::string s) {
    std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) {
        return static_cast<char>(std::tolower(c));
    });
    return s;
}

// FRAME GEN choice: off | 60 | 120 (legacy "144" means double and normalizes to "120"; unknown falls back to "60").
std::string normalize_frame_gen_multiplier(const std::string& raw) {
    const std::string v = to_lower(trim(raw));
    if (v == "144") return "120";
    if (v == "off" || v == "60" || v == "120") return v;
    return "60";
}

std::string strip_inline_comment(const std::string& s) {
    bool in_quotes = false;
    for (size_t i = 0; i < s.size(); ++i) {
        if (s[i] == '"' && (i == 0 || s[i - 1] != '\\')) {
            in_quotes = !in_quotes;
        } else if (s[i] == '#' && !in_quotes) {
            return trim(s.substr(0, i));
        }
    }
    return trim(s);
}

std::string unquote(std::string s) {
    s = trim(s);
    if (s.size() >= 2 && s.front() == '"' && s.back() == '"') {
        return s.substr(1, s.size() - 2);
    }
    return s;
}

bool parse_bool_value(const std::string& val, bool fallback) {
    const std::string low = to_lower(unquote(val));
    if (low == "true" || low == "1") return true;
    if (low == "false" || low == "0") return false;
    return fallback;
}

bool parse_kv_line(const std::string& line, std::string& key, std::string& value) {
    std::string clean = strip_inline_comment(line);
    if (clean.empty() || clean[0] == '[') return false;
    size_t eq = clean.find('=');
    if (eq == std::string::npos) return false;
    key = trim(clean.substr(0, eq));
    value = trim(clean.substr(eq + 1));
    return !key.empty();
}

bool read_file_text(const std::filesystem::path& path, std::string& out, std::string& error) {
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs) {
        error = "No se pudo abrir para lectura: " + path.string();
        return false;
    }
    std::ostringstream oss;
    oss << ifs.rdbuf();
    out = oss.str();
    // Strip UTF-8 BOM if present
    if (out.size() >= 3 &&
        static_cast<unsigned char>(out[0]) == 0xEF &&
        static_cast<unsigned char>(out[1]) == 0xBB &&
        static_cast<unsigned char>(out[2]) == 0xBF) {
        out.erase(0, 3);
    }
    return true;
}

std::vector<std::string> split_lines_lf(const std::string& text) {
    std::vector<std::string> lines;
    std::string cur;
    for (size_t i = 0; i < text.size(); ++i) {
        char c = text[i];
        if (c == '\r') continue;
        if (c == '\n') {
            lines.push_back(cur);
            cur.clear();
        } else {
            cur.push_back(c);
        }
    }
    if (!cur.empty() || (!text.empty() && text.back() != '\n')) {
        lines.push_back(cur);
    }
    return lines;
}

bool write_file_atomic_lf(const std::filesystem::path& path, const std::string& content, std::string& error) {
    // Enforce strict LF (zero CR bytes)
    if (content.find('\r') != std::string::npos) {
        error = "Validación fallida: se detectó CRLF al escribir " + path.string();
        return false;
    }

    std::error_code ec;
    if (path.has_parent_path()) {
        std::filesystem::create_directories(path.parent_path(), ec);
    }

    std::filesystem::path tmp_path = path;
    tmp_path += L".tmp";

    {
        std::ofstream ofs(tmp_path, std::ios::binary | std::ios::trunc);
        if (!ofs) {
            error = "No se pudo crear archivo temporal: " + tmp_path.string();
            return false;
        }
        ofs.write(content.data(), static_cast<std::streamsize>(content.size()));
        ofs.flush();
        if (!ofs) {
            error = "Error al escribir archivo temporal: " + tmp_path.string();
            return false;
        }
    }

    if (!MoveFileExW(tmp_path.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        DWORD err = GetLastError();
        std::filesystem::remove(tmp_path, ec);
        error = "Error al reemplazar atómicamente " + path.string() + " (Win32 " + std::to_string(err) + ")";
        return false;
    }
    return true;
}

void ensure_initial_backup(const std::filesystem::path& path) {
    std::error_code ec;
    if (!std::filesystem::exists(path, ec)) return;
    std::filesystem::path bak = path;
    bak += L".config-bak";
    if (!std::filesystem::exists(bak, ec)) {
        std::filesystem::copy_file(path, bak, std::filesystem::copy_options::none, ec);
    }
}

// --- mods/state.toml structured representation ---

struct StatePackage {
    std::string id;
    std::string version;
    std::vector<std::string> extra_lines;
};

struct StateFeature {
    std::string package_id;
    std::string id;
    bool enabled = false;
    std::map<std::string, std::string> values;
    std::vector<std::string> extra_lines;
};

struct ModStateDoc {
    int format_version = 2;
    std::vector<StatePackage> packages;
    std::vector<StateFeature> features;
};

ModStateDoc parse_mod_state(const std::string& text) {
    ModStateDoc doc{};
    enum class Block { None, Package, Feature, FeatureValues };
    Block cur = Block::None;

    for (const std::string& raw : split_lines_lf(text)) {
        std::string line = trim(raw);
        if (line.empty() || line[0] == '#') continue;

        if (line == "[[package]]") {
            doc.packages.emplace_back();
            cur = Block::Package;
            continue;
        }
        if (line == "[[feature]]") {
            doc.features.emplace_back();
            cur = Block::Feature;
            continue;
        }
        if (line == "[feature.values]") {
            if (!doc.features.empty()) cur = Block::FeatureValues;
            continue;
        }

        std::string k, v;
        if (!parse_kv_line(line, k, v)) continue;

        if (cur == Block::None) {
            if (k == "format_version") {
                try { doc.format_version = std::stoi(v); } catch (...) {}
            }
        } else if (cur == Block::Package && !doc.packages.empty()) {
            auto& pkg = doc.packages.back();
            if (k == "id") pkg.id = unquote(v);
            else if (k == "version") pkg.version = unquote(v);
            else pkg.extra_lines.push_back(line);
        } else if (cur == Block::Feature && !doc.features.empty()) {
            auto& feat = doc.features.back();
            if (k == "package_id") feat.package_id = unquote(v);
            else if (k == "id") feat.id = unquote(v);
            else if (k == "enabled") feat.enabled = parse_bool_value(v, false);
            else feat.extra_lines.push_back(line);
        } else if (cur == Block::FeatureValues && !doc.features.empty()) {
            doc.features.back().values[k] = unquote(v);
        }
    }
    return doc;
}

std::string serialize_mod_state(const ModStateDoc& doc) {
    std::ostringstream oss;
    oss << "format_version = " << doc.format_version << "\n";

    for (const auto& pkg : doc.packages) {
        if (pkg.id.empty()) continue;
        oss << "\n[[package]]\n";
        oss << "id = \"" << pkg.id << "\"\n";
        if (!pkg.version.empty()) {
            oss << "version = \"" << pkg.version << "\"\n";
        }
        for (const auto& extra : pkg.extra_lines) {
            oss << extra << "\n";
        }
    }

    for (const auto& feat : doc.features) {
        if (feat.package_id.empty() || feat.id.empty()) continue;
        oss << "\n[[feature]]\n";
        oss << "package_id = \"" << feat.package_id << "\"\n";
        oss << "id = \"" << feat.id << "\"\n";
        oss << "enabled = " << (feat.enabled ? "true" : "false") << "\n";
        for (const auto& extra : feat.extra_lines) {
            oss << extra << "\n";
        }
        if (!feat.values.empty()) {
            oss << "[feature.values]\n";
            for (const auto& [k, v] : feat.values) {
                oss << k << " = \"" << v << "\"\n";
            }
        }
    }

    return oss.str();
}

void ensure_package(ModStateDoc& doc, const std::string& pkg_id) {
    for (const auto& p : doc.packages) {
        if (p.id == pkg_id) return;
    }
    StatePackage p{};
    p.id = pkg_id;
    doc.packages.push_back(std::move(p));
}

StateFeature& upsert_feature(ModStateDoc& doc, const std::string& pkg_id, const std::string& feat_id) {
    ensure_package(doc, pkg_id);
    for (auto& f : doc.features) {
        if (f.package_id == pkg_id && f.id == feat_id) {
            return f;
        }
    }
    StateFeature f{};
    f.package_id = pkg_id;
    f.id = feat_id;
    doc.features.push_back(std::move(f));
    return doc.features.back();
}

const StateFeature* find_feature(const ModStateDoc& doc, const std::string& pkg_id, const std::string& feat_id) {
    for (const auto& f : doc.features) {
        if (f.package_id == pkg_id && f.id == feat_id) {
            return &f;
        }
    }
    return nullptr;
}

// Surgical TOML section updater (preserves comments and other sections).
std::string update_toml_section(
    const std::string& original_text,
    const std::string& section_name,
    const std::vector<std::pair<std::string, std::string>>& updates) {

    std::vector<std::string> lines = split_lines_lf(original_text);
    std::unordered_map<std::string, std::string> wanted;
    std::unordered_map<std::string, bool> written;
    for (const auto& [k, v] : updates) {
        wanted[k] = v;
        written[k] = false;
    }

    std::vector<std::string> out;
    bool in_target = false;
    bool found_section = false;

    auto flush_missing = [&]() {
        for (const auto& [k, v] : updates) {
            if (!written[k]) {
                out.push_back(k + " = " + v);
                written[k] = true;
            }
        }
    };

    for (const std::string& line : lines) {
        std::string trimmed = trim(line);
        if (!trimmed.empty() && trimmed.front() == '[' && trimmed.back() == ']') {
            if (in_target) {
                flush_missing();
                in_target = false;
            }
            std::string sec = trim(trimmed.substr(1, trimmed.size() - 2));
            if (sec == section_name) {
                in_target = true;
                found_section = true;
            }
            out.push_back(line);
            continue;
        }

        if (in_target) {
            std::string k, v;
            if (parse_kv_line(line, k, v)) {
                auto it = wanted.find(k);
                if (it != wanted.end()) {
                    out.push_back(k + " = " + it->second);
                    written[k] = true;
                    continue;
                }
            }
        }
        out.push_back(line);
    }

    if (in_target) {
        flush_missing();
    } else if (!found_section) {
        if (!out.empty() && !out.back().empty()) out.push_back("");
        out.push_back("[" + section_name + "]");
        flush_missing();
    }

    std::ostringstream oss;
    for (const auto& l : out) {
        oss << l << "\n";
    }
    return oss.str();
}

} // namespace

bool load_config(const std::filesystem::path& game_dir, ConfigState& out, std::string& error) {
    out = ConfigState{};

    // 1. Read settings.toml
    const auto settings_path = game_dir / "settings.toml";
    if (std::filesystem::exists(settings_path)) {
        std::string text;
        if (!read_file_text(settings_path, text, error)) return false;

        std::string section;
        for (const std::string& raw : split_lines_lf(text)) {
            std::string trimmed = trim(raw);
            if (!trimmed.empty() && trimmed.front() == '[' && trimmed.back() == ']') {
                section = trim(trimmed.substr(1, trimmed.size() - 2));
                continue;
            }
            if (section != "video") continue;
            std::string k, v;
            if (!parse_kv_line(trimmed, k, v)) continue;

            if (k == "renderer") {
                std::string r = to_lower(unquote(v));
                out.renderer = (r == "vulkan") ? "vulkan" : "opengl";
            } else if (k == "window_width") {
                try { out.window_width = std::stoi(unquote(v)); } catch (...) {}
            } else if (k == "render_thread") {
                out.render_thread = parse_bool_value(v, true);
            } else if (k == "present_thread") {
                out.present_thread = parse_bool_value(v, true);
            } else if (k == "vsync") {
                out.vsync = unquote(v);
            } else if (k == "quality_preset") {
                out.quality_preset_saved = to_lower(unquote(v));
            } else if (k == "external_frame_gen") {
                out.external_frame_gen = parse_bool_value(v, false);
            } else if (k == "frame_generation") {
                out.internal_frame_generation = parse_bool_value(v, false);
            }
        }
    }

    // 2. Read game.toml (check offer_vulkan)
    const auto game_toml_path = game_dir / "game.toml";
    if (std::filesystem::exists(game_toml_path)) {
        std::string text;
        if (read_file_text(game_toml_path, text, error)) {
            std::string section;
            for (const std::string& raw : split_lines_lf(text)) {
                std::string trimmed = trim(raw);
                if (!trimmed.empty() && trimmed.front() == '[' && trimmed.back() == ']') {
                    section = trim(trimmed.substr(1, trimmed.size() - 2));
                    continue;
                }
                if (section != "video") continue;
                std::string k, v;
                if (parse_kv_line(trimmed, k, v) && k == "offer_vulkan") {
                    out.offer_vulkan_in_game_toml = parse_bool_value(v, false);
                }
            }
        }
    }

    // 3. Read mods/state.toml
    const auto state_path = game_dir / "mods" / "state.toml";
    if (std::filesystem::exists(state_path)) {
        std::string text;
        if (!read_file_text(state_path, text, error)) return false;
        ModStateDoc doc = parse_mod_state(text);

        if (const auto* f = find_feature(doc, "psx.enhancement.internal-resolution", "internal-resolution")) {
            if (!f->enabled) {
                out.mods.internal_resolution = "native";
            } else if (auto it = f->values.find("resolution"); it != f->values.end()) {
                out.mods.internal_resolution = to_lower(it->second);
            }
        }
        if (const auto* f = find_feature(doc, "psx.enhancement.pgxp", "pgxp")) {
            out.mods.pgxp_enabled = f->enabled;
            if (auto it = f->values.find("culling"); it != f->values.end()) {
                out.mods.pgxp_culling = parse_bool_value(it->second, true);
            }
            if (auto it = f->values.find("cpu_mode"); it != f->values.end()) {
                out.mods.pgxp_cpu_mode = parse_bool_value(it->second, false);
            }
        }
        if (const auto* f = find_feature(doc, "psx.enhancement.image-filtering", "image-filtering")) {
            if (auto it = f->values.find("smoothing"); it != f->values.end()) {
                out.mods.smoothing = to_lower(it->second);
            }
            if (auto it = f->values.find("texture_filtering"); it != f->values.end()) {
                out.mods.texture_filtering = to_lower(it->second);
            }
            if (auto it = f->values.find("fmv_filtering"); it != f->values.end()) {
                out.mods.fmv_filtering = to_lower(it->second);
            }
        }
        if (const auto* f = find_feature(doc, "psx.enhancement.hd-textures", "hd-textures")) {
            out.mods.hd_textures_enabled = f->enabled;
            if (auto it = f->values.find("replacements"); it != f->values.end()) {
                out.mods.hd_textures_replacements = parse_bool_value(it->second, f->enabled);
            } else {
                out.mods.hd_textures_replacements = f->enabled;
            }
        }
        if (const auto* f = find_feature(doc, "bag2jp.enhancement.hd-intro", "hd-intro")) {
            out.mods.hd_intro_enabled = f->enabled;
        }
        if (const auto* f = find_feature(doc, "bag2jp.experimental.expanded-ram", "expanded-ram")) {
            out.expanded_ram_enabled = f->enabled;
        } else {
            out.expanded_ram_enabled = false;
        }
        if (const auto* f = find_feature(doc, "bag2jp.enhancement.frame-gen", "frame-gen")) {
            auto it = f->values.find("multiplier");
            if (it != f->values.end()) {
                out.frame_gen_multiplier = normalize_frame_gen_multiplier(it->second);
            }
        }
    }

    out.effective_preset = detect_matching_preset(out.mods);
    return true;
}

bool save_config(
    const std::filesystem::path& game_dir,
    const ConfigState& state,
    int monitor_width,
    int logical_threads,
    std::vector<std::string>& saved_files,
    std::string& error) {

    saved_files.clear();

    const std::string renderer = (to_lower(state.renderer) == "vulkan") ? "vulkan" : "opengl";
    const QualityPreset preset = state.effective_preset;
    const int win_w = (preset != QualityPreset::Custom)
        ? compute_window_width(preset, monitor_width)
        : state.window_width;
    const bool rt = (preset != QualityPreset::Custom)
        ? compute_render_thread(preset, logical_threads)
        : state.render_thread;

    // 1. Update settings.toml surgically (NEVER touch frame_generation!)
    {
        const auto settings_path = game_dir / "settings.toml";
        std::string orig;
        if (std::filesystem::exists(settings_path)) {
            if (!read_file_text(settings_path, orig, error)) return false;
            ensure_initial_backup(settings_path);
        }

        const std::string fg_mult = normalize_frame_gen_multiplier(state.frame_gen_multiplier);
        const int fg_num = (state.external_frame_gen && fg_mult == "120") ? 2 : 1;

        std::vector<std::pair<std::string, std::string>> updates = {
            {"renderer", "\"" + renderer + "\""},
            {"window_width", std::to_string(win_w)},
            {"render_thread", rt ? "true" : "false"},
            {"present_thread", "true"},
            {"vsync", "\"mailbox\""},
            {"quality_preset", "\"" + preset_to_key(preset) + "\""},
            {"external_frame_gen", state.external_frame_gen ? "true" : "false"},
            {"external_frame_gen_multiplier", std::to_string(fg_num)},
            {"external_frame_gen_override_present_mode", "false"},
            {"external_frame_gen_pacing_mode", "\"mailbox\""}
        };

        std::string updated = update_toml_section(orig, "video", updates);
        if (!write_file_atomic_lf(settings_path, updated, error)) return false;
        saved_files.push_back("settings.toml");
    }

    // 2. Update mods/state.toml (strict LF, atomic, ALWAYS preserve 8 MB RAM expanded-ram!)
    {
        const auto state_path = game_dir / "mods" / "state.toml";
        ModStateDoc doc{};
        if (std::filesystem::exists(state_path)) {
            std::string orig;
            if (!read_file_text(state_path, orig, error)) return false;
            ensure_initial_backup(state_path);
            doc = parse_mod_state(orig);
        }

        if (const auto* spec = find_preset_by_id(preset)) {
            const auto& m = spec->mods;

            auto& ir = upsert_feature(doc, "psx.enhancement.internal-resolution", "internal-resolution");
            ir.enabled = true;
            ir.values["resolution"] = m.internal_resolution;

            auto& pgxp = upsert_feature(doc, "psx.enhancement.pgxp", "pgxp");
            pgxp.enabled = m.pgxp_enabled;
            pgxp.values["cpu_mode"] = m.pgxp_cpu_mode ? "true" : "false";
            pgxp.values["culling"] = m.pgxp_culling ? "true" : "false";

            auto& filt = upsert_feature(doc, "psx.enhancement.image-filtering", "image-filtering");
            filt.enabled = true;
            filt.values["fmv_filtering"] = m.fmv_filtering;
            filt.values["smoothing"] = m.smoothing;
            filt.values["texture_filtering"] = m.texture_filtering;

            auto& hd = upsert_feature(doc, "psx.enhancement.hd-textures", "hd-textures");
            hd.enabled = m.hd_textures_enabled;
            hd.values["dump"] = "false";
            hd.values["replacements"] = m.hd_textures_replacements ? "true" : "false";

            auto& intro = upsert_feature(doc, "bag2jp.enhancement.hd-intro", "hd-intro");
            intro.enabled = m.hd_intro_enabled;
        }

        // CRITICAL INVARIANT (owner 2026-12-01): NEVER disable or omit expanded-ram!
        auto& ram = upsert_feature(doc, "bag2jp.experimental.expanded-ram", "expanded-ram");
        ram.enabled = true;

        // FRAME GEN choice (owner 2026-12-06): persist the MODS-menu option so the
        // HUD and the in-game row share one value. Only when the package is known
        // to this install (state.toml entry or installed mod directory).
        bool has_frame_gen = std::filesystem::exists(
            game_dir / "mods" / "installed" / "bag2jp.enhancement.frame-gen");
        for (const auto& pkg : doc.packages) {
            if (pkg.id == "bag2jp.enhancement.frame-gen") has_frame_gen = true;
        }
        if (has_frame_gen) {
            auto& fg = upsert_feature(doc, "bag2jp.enhancement.frame-gen", "frame-gen");
            fg.enabled = true;
            fg.values["multiplier"] = normalize_frame_gen_multiplier(state.frame_gen_multiplier);
        }

        std::string serialized = serialize_mod_state(doc);
        // Double-check invariant before writing
        if (serialized.find("bag2jp.experimental.expanded-ram") == std::string::npos ||
            serialized.find("id = \"expanded-ram\"\nenabled = true\n") == std::string::npos) {
            error = "Error interno: falló la invariante de 8 MB RAM en mods/state.toml.";
            return false;
        }
        if (!write_file_atomic_lf(state_path, serialized, error)) return false;
        saved_files.push_back("mods/state.toml");
    }

    // 3. Ensure offer_vulkan = true in game.toml when saving Vulkan
    if (renderer == "vulkan") {
        const auto game_toml_path = game_dir / "game.toml";
        if (std::filesystem::exists(game_toml_path)) {
            std::string orig;
            if (!read_file_text(game_toml_path, orig, error)) return false;
            if (!state.offer_vulkan_in_game_toml) {
                ensure_initial_backup(game_toml_path);
                std::vector<std::pair<std::string, std::string>> updates = {
                    {"offer_vulkan", "true"}
                };
                std::string updated = update_toml_section(orig, "video", updates);
                if (!write_file_atomic_lf(game_toml_path, updated, error)) return false;
                saved_files.push_back("game.toml");
            }
        }
    }

    // 4. First-run marker (owner 2026-12-19): once any save succeeds, BAG2JP.exe
    // no longer runs the headless autoconfig on its first launch.
    if (!write_file_atomic_lf(game_dir / kAutoconfigMarker, "1\n", error)) return false;

    return true;
}

bool autoconfig_done(const std::filesystem::path& game_dir) {
    return std::filesystem::exists(game_dir / kAutoconfigMarker);
}

} // namespace bag2::config
