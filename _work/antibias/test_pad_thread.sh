#!/bin/bash
# Build and run runtime/tests/test_pad_thread.c against the perf-next static SDL3.
export PATH=/mnt/d/Dev/Tools/codex-integrations/linux/llvm-mingw-20261020-ucrt-ubuntu-22.04-x86_64/bin:$PATH
R=/mnt/d/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP
B=$R/build-win-perf-next
O=/mnt/d/Dev/Recomp/BAG2JP/_work/antibias/test_pad_thread.exe
x86_64-w64-mingw32-clang -O1 -DPSX_SDL3=1 -I$R/psxrecomp/runtime/include -I$B/_deps/sdl3-src/include \
  $R/psxrecomp/runtime/tests/test_pad_thread.c $R/psxrecomp/runtime/src/psx_pad_thread.c \
  $B/_deps/sdl3-build/libSDL3.a -o $O -static \
  -lsetupapi -lwinmm -limm32 -lversion -lole32 -loleaut32 -luuid -lgdi32 -luser32 -lshell32 -ladvapi32 -lcfgmgr32 \
  || exit 2
echo built
