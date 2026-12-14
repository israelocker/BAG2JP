"""Build patches/psxrecomp-early-seed.patch (hitch phase 3 step 3: compile-on-load
seeding from the module entry table). Edited files are diffed against a copy with
this change's blocks removed (the tree carries other uncommitted framework patches)."""
import difflib, pathlib, subprocess, sys

ROOT = pathlib.Path("D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp")
OUT = pathlib.Path("D:/Dev/Recomp/BAG2JP/patches/psxrecomp-early-seed.patch")
NEW = ["runtime/tests/test_overlay_capture_early_seed.cpp"]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="surrogateescape").replace("\r\n", "\n")


def cut(text, start, end):
    """Remove text[start-marker .. end-marker) exactly once."""
    a = text.find(start)
    if a < 0 or text.find(start, a + 1) >= 0:
        sys.exit(f"marker not unique: {start[:40]!r}")
    b = text.find(end, a)
    if b < 0:
        sys.exit(f"end marker missing: {end[:40]!r}")
    return text[:a] + text[b:]


parts = []
for rel in NEW:
    parts.append(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n")
    parts += difflib.unified_diff([], read(rel).splitlines(True), "/dev/null", f"b/{rel}")

cap = "runtime/src/overlay_capture.c"
cur = read(cap)
old = cut(cur, "/* Compile-on-load seeding", "void overlay_autocapture_tick(void)\n{")
old = cut(old, "    early_seed_poll();\n", "    if (SDL_AtomicGet(&s_autocap_write_state) != 0) {\n        s_autocap_gate_hit = AUTOCAP_GATE_WRITE_BUSY;")
old = cut(old, "    if (s_early_seed_force) {\n", "    if (s_frame_count - s_autocap_last_check < AUTOCAP_CHECK_FRAMES")
parts.append(f"diff --git a/{cap} b/{cap}\n")
parts += difflib.unified_diff(old.splitlines(True), cur.splitlines(True), f"a/{cap}", f"b/{cap}")

cm = "runtime/CMakeLists.txt"
cur = read(cm)
old = cut(cur, "\n    add_executable(overlay_capture_early_seed_test\n",
          "COMMAND overlay_capture_early_seed_test)\n")
old = old.replace("COMMAND overlay_capture_early_seed_test)\n", "", 1)
parts.append(f"diff --git a/{cm} b/{cm}\n")
parts += difflib.unified_diff(old.splitlines(True), cur.splitlines(True), f"a/{cm}", f"b/{cm}")

OUT.write_text("".join(parts), encoding="utf-8", errors="surrogateescape", newline="\n")
r = subprocess.run(["git", "-C", str(ROOT), "apply", "--check", "-R", "--ignore-whitespace", str(OUT)],
                   capture_output=True, text=True)
print(OUT, OUT.stat().st_size, "bytes; reverse-check", "OK" if r.returncode == 0 else "FAIL " + r.stderr)
