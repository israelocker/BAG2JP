"""Build patches/psxrecomp-phase-log.patch (hitch phase 3 instrumentation): new
files as additions, edited files diffed against a copy with this change's
insertions removed (the tree also carries other uncommitted framework patches).
Also carries the missing test stubs/sources that made three host tests fail to link."""
import difflib, pathlib, subprocess, sys

ROOT = pathlib.Path("D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp")
OUT = pathlib.Path("D:/Dev/Recomp/BAG2JP/patches/psxrecomp-phase-log.patch")
NEW = ["runtime/include/psx_phase_log.h", "runtime/src/psx_phase_log.c"]
STUB = "int overlay_loader_index_published(const char *const *paths, int n) { (void)paths; (void)n; return 0; }\n"
# (inserted text, expected occurrences)
INSERTS = {
    "runtime/src/main.cpp": [('#include "psx_phase_log.h"\n#include "psx_memory.h"\n', 1),
                             ("    psx_phase_log_bind(memory_get_ram_ptr, &g_psx_ram_mask, &s_frame_count);\n", 1)],
    "runtime/src/overlay_capture.c": [('#include "psx_phase_log.h"\n', 1),
                                      ('        psx_phase_log("compile_start", (uint64_t)reg, 0);\n', 1),
                                      ('        psx_phase_log("capture", delta, insns_delta);\n', 1)],
    "runtime/src/autocompile.c": [('#include "psx_phase_log.h"\n', 1),
                                  ('        psx_phase_log("dll_published", (uint64_t)(committed > 0), 0);\n', 1),
                                  ('    psx_phase_log("compile_done", s_shard_ok, s_shard_fail);\n', 1)],
    "runtime/runtime.cmake": [("    ${PSXRECOMP_ROOT}/runtime/src/psx_phase_log.c\n", 1)],
    # 12-space entries first: the 8-space text is a substring of them.
    "runtime/CMakeLists.txt": [("            src/psx_phase_log.c\n", 3), ("        src/psx_phase_log.c\n", 1)],
    "runtime/tests/test_autocompile_degraded.c": [(STUB, 1)],
    "runtime/tests/test_autocompile_toolchain_hash.c": [(STUB, 1)],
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
    if rel == "runtime/CMakeLists.txt":
        # guard_word_test: this change added psx_phase_log.c and host_span_ring.c
        # and closed the list after them; restore its original closing line.
        tail = "        src/overlay_capture.c\n        src/psx_phase_log.c\n        src/host_span_ring.c)\n"
        if old.count(tail) != 1:
            sys.exit("guard_word_test source list not found")
        old = old.replace(tail, "        src/overlay_capture.c)\n")
    for ins, n in inserts:
        if n == 0:
            continue
        if old.count(ins) != n:
            sys.exit(f"insert count {old.count(ins)} != {n} in {rel}: {ins[:50]!r}")
        old = old.replace(ins, "")
    parts.append(f"diff --git a/{rel} b/{rel}\n")
    parts += difflib.unified_diff(old.splitlines(True), cur.splitlines(True), f"a/{rel}", f"b/{rel}")
OUT.write_text("".join(parts), encoding="utf-8", errors="surrogateescape", newline="\n")
r = subprocess.run(["git", "-C", str(ROOT), "apply", "--check", "-R", "--ignore-whitespace", str(OUT)],
                   capture_output=True, text=True)
print(OUT, OUT.stat().st_size, "bytes; reverse-check", "OK" if r.returncode == 0 else "FAIL " + r.stderr)
