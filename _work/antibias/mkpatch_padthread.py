"""Build patches/psxrecomp-fix-pad-thread.patch: new files as additions, edited
files diffed against a copy with this change's insertions removed (the tree
also carries other uncommitted framework patches)."""
import difflib, pathlib, subprocess, sys

ROOT = pathlib.Path("D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp")
OUT = pathlib.Path("D:/Dev/Recomp/BAG2JP/patches/psxrecomp-fix-pad-thread.patch")
NEW = ["runtime/include/psx_pad_thread.h", "runtime/src/psx_pad_thread.c",
       "runtime/tests/test_pad_thread.c"]
INSERTS = {
    "runtime/src/main.cpp": [
        '#include "psx_pad_thread.h"\n',
        "    /* Before the handles open, so every player pad is read from the thread's\n"
        "     * snapshot (device enumeration off the emulation thread). */\n"
        "    psx_pad_thread_start();\n",
    ],
    "runtime/runtime.cmake": ["    ${PSXRECOMP_ROOT}/runtime/src/psx_pad_thread.c\n"],
    "runtime/CMakeLists.txt": [
        "    # Gamepad update thread: snapshot reads must not wait for the joystick\n"
        "    # lock (device enumeration). SDL3 only.\n"
        "    if(PSX_SDL3)\n"
        "        add_executable(pad_thread_test tests/test_pad_thread.c src/psx_pad_thread.c)\n"
        "        target_include_directories(pad_thread_test PRIVATE include)\n"
        "        target_link_libraries(pad_thread_test PRIVATE ${PSX_SDL_LIBRARIES})\n"
        "        target_compile_definitions(pad_thread_test PRIVATE PSX_SDL3=1)\n"
        "        add_test(NAME pad_thread_test COMMAND pad_thread_test)\n"
        "    endif()\n",
    ],
}


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="surrogateescape").replace("\r\n", "\n")


parts = []
for rel in NEW:
    new = read(rel).splitlines(keepends=True)
    parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n")
    parts += difflib.unified_diff([], new, "/dev/null", f"b/{rel}")
for rel, inserts in INSERTS.items():
    cur = read(rel)
    old = cur
    for ins in inserts:
        if old.count(ins) != 1:
            sys.exit(f"insert not unique in {rel}: {ins[:40]!r}")
        old = old.replace(ins, "")
    parts.append(f"diff --git a/{rel} b/{rel}\n")
    parts += difflib.unified_diff(old.splitlines(True), cur.splitlines(True), f"a/{rel}", f"b/{rel}")
OUT.write_text("".join(parts), encoding="utf-8", errors="surrogateescape", newline="\n")
r = subprocess.run(["git", "-C", str(ROOT), "apply", "--check", "-R", "--ignore-whitespace", str(OUT)],
                   capture_output=True, text=True)
print(OUT, OUT.stat().st_size, "bytes; reverse-check", "OK" if r.returncode == 0 else "FAIL " + r.stderr)
