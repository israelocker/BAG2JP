import json, datetime
p = '_work/current-state.json'
d = json.load(open(p, encoding='utf-8'))
d['active_task']['next_action'] = ("Hitch plan: Phases 1-3 done (Phase 3 step 3 early-seed trigger; in-game measurement pending). "
  "Phase 4 step 1 done: cache inventory + dedupe analysis (exp-8mb cache 1.00 GB; 572 MB stale/leaked compiler dirs; "
  "region 0008F000 232 unique identities, 17 redundant fragments = 2.47 MB); tcc_inc leak fixed in compile_overlays.py "
  "(patches/psxrecomp-tcc-incdir-cleanup.patch). Next without owner: nothing left that does not need in-game runs. "
  "Needs owner OK: deploy perf-next BAG2JP.exe to BAG2JP-exp-8mb (keep expanded-ram mod), recorded 16-min demo + pad "
  "plug/unplug, cold-cache VS run with PSX_AC_EARLY_SEED=8008F890 PSX_AC_PHASE_LOG=8005d3d4,8005f7cc, and the Phase 4 "
  "coverage walk (all stages/characters/modes) that needs the game running.")
d['timestamp'] = datetime.datetime.now().isoformat(timespec='seconds')
json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(d['active_task']['next_action'][:80])
