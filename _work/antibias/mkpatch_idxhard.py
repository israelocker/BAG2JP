"""Build patches/psxrecomp-index-publish-hardening.patch: index published shards
whose leaf is not this runtime's codegen namespace (still confined to the cache
root) instead of forcing a full cache rescan, and defer the Windows fallback
rescan to the next CD load.

The tree carries other uncommitted framework patches, so each edited file is
diffed against a copy with this change's text swapped back to the previous text.
"""
import difflib, pathlib, subprocess, sys

ROOT = pathlib.Path("D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp")
OUT = pathlib.Path("D:/Dev/Recomp/BAG2JP/patches/psxrecomp-index-publish-hardening.patch")

OLD_COMMENT = """/* Index the shards one compiler run announced, appending them exactly as the
 * directory walk would (same directory strings, tiers and scan order), so a
 * later full rescan finds them by path and skips them. Anything this cannot
 * place - a path outside the scanned tag directories, an unparsable name, a
 * full index or an overflowed lazy manifest index - returns 0 so the caller
 * falls back to the full rescan; nothing is half-applied in that case except
 * entries the full rescan would also add. */
"""
NEW_COMMENT = """/* Index the shards one compiler run announced, appending them exactly as the
 * directory walk would (same directory strings, tiers and scan order), so a
 * later full rescan finds them by path and skips them. Shards whose leaf does
 * not match this runtime's codegen namespace (a stale bundled toolchain, a
 * pin mismatch) are still indexed from their real directory: rejecting them
 * forced a full cache rescan on the emulation thread, an audible mid-song
 * hitch. Foreign entries are not revisited by later rescans (the walk only
 * visits this runtime's leaves), so they last for the process lifetime.
 * Anything else this cannot place - an unparsable name, a full index
 * or an overflowed lazy manifest index - returns 0 so the caller falls back
 * to the full rescan; nothing is half-applied in that case except entries the
 * full rescan would also add. */
"""

OLD_DIR = """        if (dir < 0) { s_pub_reason = 14; ok = 0; break; }
"""
NEW_DIR = """        if (dir < 0) {
            /* Not one of this runtime's scanned leaves: index it anyway from
             * its real directory so the published shard is usable without a
             * full rescan. Still confined to the cache root - the path text
             * comes from the compiler's stdout. */
            if (!published_root_canonical() ||
                !(cache_path_equal(pc, s_cache_root_canon) ||
                  cache_path_has_root(pc, s_cache_root_canon))) {
                s_pub_reason = 14;
                ok = 0;
                break;
            }
            int found = -1;
            for (int e = 0; e < extra_n; e++)
                if (cache_path_equal(pc, extra[e])) { found = e; break; }
            if (found < 0) {
                found = extra_n++;
                snprintf(extra[found], 768, "%s", pc);
            }
            dir = PUBLISHED_DIRS + found;
        }
"""

OLD_FULL = """        const int first_new = s_cache_idx_count;
        for (int i = 0; i < count; i++) {
            char full[768];
            snprintf(full, sizeof(full), "%s/%s", raw[items[i].dir],
                     items[i].name);
"""
NEW_FULL = """        const int first_new = s_cache_idx_count;
        int foreign_added = 0;
        const char *first_foreign = NULL;
        for (int i = 0; i < count; i++) {
            char full[768];
            int written = items[i].dir < PUBLISHED_DIRS
                ? snprintf(full, sizeof(full), "%s/%s", raw[items[i].dir],
                           items[i].name)
                : snprintf(full, sizeof(full), "%s/%s",
                           extra[items[i].dir - PUBLISHED_DIRS],
                           items[i].name);
            if (written < 0 || written >= (int)sizeof(full)) {
                s_pub_reason = 24;
                ok = 0;
                break;
            }
"""

OLD_TIER = "            e->tier = (uint8_t)tier_ids[items[i].dir / 3];\n"
NEW_TIER = """            const char *rel = full;
            size_t root_len = strlen(s_cache_root_canon);
            if (root_len && _strnicmp(full, s_cache_root_canon, root_len) == 0)
                rel = full + root_len;
            int path_tier = cache_tier_from_path(rel);
            e->tier = items[i].dir < PUBLISHED_DIRS
                ? (uint8_t)tier_ids[items[i].dir / 3]
                : (uint8_t)path_tier;
"""

OLD_FOREIGN = """            added++;
        }
"""
NEW_FOREIGN = """            added++;
            if (items[i].dir >= PUBLISHED_DIRS) {
                foreign_added++;
                if (!first_foreign)
                    first_foreign = extra[items[i].dir - PUBLISHED_DIRS];
            }
        }
        if (foreign_added)
            loader_log("indexed %d shard(s) outside scanned codegen namespace "
                       "(e.g. %s)", foreign_added, first_foreign);
"""

OLD_ROOTDECL = "static int s_pub_reason;\n"
NEW_ROOTDECL = """static int published_root_canonical(void);

static int s_pub_reason;
"""

OLD_AC_BLOCK = """        } else {
            fprintf(stderr, "psxrecomp: index fallback: seen=%d pub_n=%d ok=%d pub_ovf=%d parsefail=%d\\n",
                    (int)s_shard_result_seen, s_run_published_n, (int)s_shard_ok,
                    (int)s_run_published_overflow, s_publish_parse_fail_run);
            overlay_loader_rescan();
            s_index_fallback++;
        }
"""
NEW_AC_BLOCK = """        } else {
#ifdef _WIN32
            extern int cdrom_load_in_progress(void);
            fprintf(stderr, "psxrecomp: index fallback: seen=%d pub_n=%d ok=%d pub_ovf=%d parsefail=%d\\n",
                    (int)s_shard_result_seen, s_run_published_n, (int)s_shard_ok,
                    (int)s_run_published_overflow, s_publish_parse_fail_run);
            /* The full walk stalls the emulation thread (~200 ms on a mature
             * cache), an audible hitch mid-song. Run it only while the CD is
             * loading (loading screens may cost); otherwise defer it. */
            if (cdrom_load_in_progress()) {
                overlay_loader_rescan();
                s_rescan_pending = 0;
                s_index_fallback++;
            } else {
                if (!s_rescan_pending)
                    fprintf(stderr, "psxrecomp: index fallback deferred to next CD load\\n");
                s_rescan_pending = 1;
            }
#else
            overlay_loader_rescan();
            s_index_fallback++;
#endif
        }
"""

OLD_PENDING = """    /* A deferred index fallback waits for a CD load (see autocompile_poll_main
     * DONE handling): never walk the cache on the emulation thread mid-song. */
    if (s_rescan_pending && ac_state_load() != AC_RUNNING) {
        extern int cdrom_load_in_progress(void);
        if (cdrom_load_in_progress()) {
            overlay_loader_rescan();
            s_rescan_pending = 0;
            s_index_fallback++;
        }
    }
"""

OLD_STATIC = """#ifdef _WIN32
static int          s_rescan_pending = 0;
#endif
"""

# rel -> list of (current text, previous text)
SWAPS = {
    "runtime/src/overlay_loader.c": [
        (NEW_COMMENT, OLD_COMMENT),
        ("""    /* Foreign leaves (dir >= PUBLISHED_DIRS) keep their real canonical
     * directory here, deduplicated by path. */
    char (*extra)[768] = n > 0 ? (char (*)[768])calloc((size_t)n, 768) : NULL;
    if (n > 0 && !extra) { free(items); s_pub_reason = 3; return 0; }
    int extra_n = 0;
""", ""),
        (NEW_ROOTDECL, OLD_ROOTDECL),
        (NEW_DIR, OLD_DIR),
        (NEW_FULL, OLD_FULL),
        (NEW_TIER, OLD_TIER),
        (NEW_FOREIGN, OLD_FOREIGN),
        ("    free(extra);\n    free(items);", "    free(items);"),
    ],
    "runtime/src/autocompile.c": [
        (OLD_STATIC, ""),
        (OLD_PENDING, ""),
        (NEW_AC_BLOCK, OLD_AC_BLOCK),
    ],
    "runtime/tests/test_autocompile_degraded.c": [
        ("int cdrom_load_in_progress(void) { return 0; }\n", "")],
    "runtime/tests/test_autocompile_publication.c": [
        ("int cdrom_load_in_progress(void) { return 0; }\n", "")],
    "runtime/tests/test_autocompile_toolchain_hash.c": [
        ("int cdrom_load_in_progress(void) { return 0; }\n", "")],
}


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="surrogateescape").replace("\r\n", "\n")


parts = []
for rel, swaps in SWAPS.items():
    cur = read(rel)
    old = cur
    for new, prev in swaps:
        if old.count(new) != 1:
            sys.exit(f"swap count {old.count(new)} != 1 in {rel}: {new[:60]!r}")
        old = old.replace(new, prev)
    parts.append(f"diff --git a/{rel} b/{rel}\n")
    parts += difflib.unified_diff(old.splitlines(True), cur.splitlines(True), f"a/{rel}", f"b/{rel}")
OUT.write_text("".join(parts), encoding="utf-8", errors="surrogateescape", newline="\n")
r = subprocess.run(["git", "-C", str(ROOT), "apply", "--check", "-R", "--ignore-whitespace", str(OUT)],
                   capture_output=True, text=True)
print(OUT, OUT.stat().st_size, "bytes; reverse-check", "OK" if r.returncode == 0 else "FAIL " + r.stderr)
