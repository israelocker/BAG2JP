"""Read-only inventory of an overlay code cache: counts/bytes per extension and
per region directory, plus .ranges fragment sizes (function count = non-empty lines).
Usage: cache_inventory.py <cache dir> [region substring]"""
import collections, pathlib, sys

root = pathlib.Path(sys.argv[1])
focus = sys.argv[2] if len(sys.argv) > 2 else None
by_ext = collections.Counter(); by_ext_b = collections.Counter()
by_dir = collections.Counter(); frag = collections.Counter()
for p in root.rglob("*"):
    if not p.is_file():
        continue
    ext = p.suffix.lower() or "<none>"
    by_ext[ext] += 1; by_ext_b[ext] += p.stat().st_size
    by_dir[str(p.parent.relative_to(root))] += 1
    if ext == ".ranges" and (not focus or focus in str(p)):
        n = sum(1 for l in p.read_text(errors="replace").splitlines() if l.strip() and not l.startswith("#"))
        frag[n] += 1
print("files", sum(by_ext.values()), "bytes", sum(by_ext_b.values()))
for e, n in by_ext.most_common():
    print(f"  {e:10} {n:7} {by_ext_b[e]:>13}")
print("top dirs:")
for d, n in by_dir.most_common(8):
    print(f"  {n:6} {d}")
print("ranges fragments (lines->count):", dict(sorted(frag.items())))
