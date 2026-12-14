#!/bin/bash
# Configure the standalone psxrecomp runtime project (host tests) and build/run the given test targets.
export VULKAN_SDK=/usr
export PATH=/mnt/d/Dev/Tools/codex-integrations/linux/llvm-mingw-20261020-ucrt-ubuntu-22.04-x86_64/bin:/usr/bin:/bin
R=/mnt/d/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp
B=/mnt/d/Dev/Recomp/BAG2JP/_work/antibias/rt-tests
cmake -S "$R/runtime" -B "$B" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$R/cmake/toolchain-mingw-w64.cmake" -DCMAKE_BUILD_TYPE=Release -DPSX_RECOMP_UI=OFF > "$B.cfg.log" 2>&1 || { echo cfg_failed; tail -5 "$B.cfg.log"; exit 1; }
cd "$B" && ninja -j2 "$@" > "$B.build.log" 2>&1 || { echo build_failed; grep -E 'error|FAILED' "$B.build.log" | head; exit 1; }
echo build_ok
