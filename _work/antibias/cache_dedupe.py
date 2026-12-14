"""Read-only redundancy analysis of overlay cache .ranges fragments for one region.

The loader content-matches per (entry, code_crc) identity across ALL DLLs that
share a region_start, so a fragment is redundant when every identity it lists
is also listed by some other fragment. Greedily computes a maximum removable
set (a fragment is only removed when still covered by the fragments kept) and
reports the DLL bytes that could be reclaimed by deleting it.

Usage: cache_dedupe.py <cache dir> <region hex e.g. 0008F000>
Nothing is deleted; this only prints the analysis.
"""
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
region = sys.argv[2].upper()

frags = {}
for p in root.rglob(f"{region}_*.ranges"):
    ids = set()
    for line in p.read_text(errors="replace").splitlines():
        s = line.split()
        if len(s) == 3 and s[0] == "F":
            ids.add((s[1].upper(), s[2].upper()))
    dll = p.with_suffix(".dll")
    frags[p.name] = (ids, dll.stat().st_size if dll.is_file() else 0)

total = set().union(*(ids for ids, _ in frags.values()))
sum_ids = sum(len(ids) for ids, _ in frags.values())
print(f"fragments {len(frags)}  identities (sum) {sum_ids}  unique {len(total)}")

removable = []
kept = dict(frags)
changed = True
while changed:
    changed = False
    for name, (ids, size) in list(kept.items()):
        rest = set().union(*(o for n, (o, _) in kept.items() if n != name))
        if ids <= rest:
            removable.append((name, len(ids), size))
            del kept[name]
            changed = True
            break

print(f"redundant fragments {len(removable)}  reclaimable DLL bytes "
      f"{sum(s for _, _, s in removable)}")
for name, n, size in sorted(removable, key=lambda r: r[2], reverse=True)[:20]:
    print(f"  {name}  ids={n}  dll={size}")
print(f"kept fragments {len(kept)}  kept DLL bytes "
      f"{sum(s for _, s in kept.values())}")
