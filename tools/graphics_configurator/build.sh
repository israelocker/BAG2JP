#!/usr/bin/env bash
set -euo pipefail

TC="/mnt/d/Dev/Tools/codex-integrations/linux/llvm-mingw-20261020-ucrt-ubuntu-22.04-x86_64/bin"
CXX="$TC/x86_64-w64-mingw32-g++"
WINDRES="$TC/x86_64-w64-mingw32-windres"
OBJDUMP="$TC/x86_64-w64-mingw32-objdump"

ROOT="/mnt/d/Dev/Recomp/BAG2JP/tools/graphics_configurator"
BUILD="$ROOT/build"
mkdir -p "$BUILD"

MODE="${1:-tests}"

if [ "$MODE" = "tests" ]; then
    echo "[BUILD] Compiling configurator_tests.exe (llvm-mingw UCRT x64 -static)..."
    "$CXX" -std=c++20 -O2 -Wall -Wextra -Wno-unused-parameter -static \
        -DUNICODE -D_UNICODE -DNOMINMAX -DWIN32_LEAN_AND_MEAN \
        -I"$ROOT/src" \
        "$ROOT/src/presets.cpp" \
        "$ROOT/src/vulkan_probe.cpp" \
        "$ROOT/src/hardware_probe.cpp" \
        "$ROOT/src/autotune_rules.cpp" \
        "$ROOT/src/config_store.cpp" \
        "$ROOT/tests/test_configurator_core.cpp" \
        -o "$BUILD/configurator_tests.exe" \
        -luser32 -ladvapi32 -luuid
    echo "[OK] Built $BUILD/configurator_tests.exe"
elif [ "$MODE" = "app" ]; then
    echo "[BUILD] Compiling resources/app.rc..."
    "$WINDRES" -I"$ROOT/resources" -I"$ROOT/ui" "$ROOT/resources/app.rc" -O coff -o "$BUILD/app.res"
    echo "[BUILD] Compiling BAG2JP_Config.exe (llvm-mingw UCRT x64 -static -municode -mwindows)..."
    "$CXX" -std=c++20 -O2 -s -Wall -Wextra -Wno-unused-parameter -static -municode -mwindows \
        -DUNICODE -D_UNICODE -DNOMINMAX -DWIN32_LEAN_AND_MEAN \
        -I"$ROOT/src" -I"$ROOT/third_party/webview2/include" \
        "$ROOT/src/presets.cpp" \
        "$ROOT/src/vulkan_probe.cpp" \
        "$ROOT/src/hardware_probe.cpp" \
        "$ROOT/src/autotune_rules.cpp" \
        "$ROOT/src/config_store.cpp" \
        "$ROOT/src/webview_host.cpp" \
        "$ROOT/src/main_win32.cpp" \
        "$BUILD/app.res" \
        -o "$BUILD/BAG2JP_Config.exe" \
        -ldwmapi -lole32 -loleaut32 -lshell32 -lshlwapi -luser32 -lgdi32 -ladvapi32 -lversion -luuid
    echo "[OK] Built $BUILD/BAG2JP_Config.exe"
    ls -lh "$BUILD/BAG2JP_Config.exe"
    "$OBJDUMP" -p "$BUILD/BAG2JP_Config.exe" | grep "DLL Name:" || true
else
    echo "Usage: $0 [tests|app]"
    exit 1
fi
