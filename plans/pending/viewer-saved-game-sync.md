# Synchronize saved viewer motions with the experimental game

## Objective and authority

Owner request, 2026-12-01: saved viewer movements are authoritative for BAG1
Heat, Strike and Gas-O. Apply those assignments and trims to the game.
Status: owner approved (2026-12-01); execution in progress.

## Evidence

- Saved data: `_work/move_viewer_saved_sequences.json`.
- `app.bag1_character_source` currently resolves prepared BAG1 USA A banks,
  not the installed payload: Heat bank SHA prefix `42e3671ea9bbc43c`,
  Strike `d3a4fbc58b71df9a`, Gas-O `59441a9b8c5b9340`.
- `integrate_game._patch_bag1_entries` instead resolves sources from an installed
   or historical backup bank rather than the viewer's resolved bank.
  Existing integration is therefore not a proven viewer-to-game equivalence path.
- Gas-O saved L0 destinations resolve to 6/11/21/53; L4 destinations to
  2/7/13/23/30/39/45/49. These are not conflicting destination assignments.

## Steps

### 1. Freeze sources and prove the integration seam (Size: M)
- Acceptance: preserve saved JSON and source hashes; verify model/track
  compatibility for supported costumes and sides; refuse unresolved cases.
- Files: `tools/move_viewer/integrate_game.py`, focused tests under
  `tools/move_viewer/tests/`; task evidence under `_work/`.
- Verification: focused unittest module added for saved-source integration;
  run `py -3.13 -m unittest tools.move_viewer.tests.test_saved_game_sync`.
- Test seams: saved assignments, request-slot resolution, actual source bank,
  trims, immutable source snapshot, regional destinations and failure atomicity.
- Blocked by: none.

### 2. Generate and audit a candidate payload (Size: M)
- Acceptance: all saved movements of the three characters match expected bytes;
  unchanged entries including Frida remain unchanged; index and payload agree.
- Files: existing exact-entry generator output, canonical payload/index/manifest
  only after candidate checks. Preserve predecessors before staging.
- Verification: deterministic per-entry/per-slot SHA report, DFS bounds,
  payload hash and size checks; use `make_alt_entries_exact.py` if growth requires
  reallocation, never overwrite the next entry or merely enlarge index sizes.
- Test seams: both regions, supported costumes/sides, index-to-payload correspondence.
- Blocked by: step 1.

### 3. Experimental verification (Size: M)
- Acceptance: reviewed candidate deployed only to exp-8mb; recorded relevant flows
  with accepted capture manifests; report requested versus actually played slots.
- Files: experimental install with backup; canonical topic note and current state.
- Verification: workflow build if offsets change; recorded harness derived from
  `_work/frida/scale-fix/run_float_capture.py`, covering all three characters,
  song end and selection return. Cold review per `notes/goldfish-review.md`.
- Test seams: actual loading, motions, closing poses when requested by native logic,
  expanded-RAM dependency activation and native 8 MB startup patch.
- Blocked by: step 2.

## Decisions and limits

- Authority: viewer saved assignments and actual resolved source bytes, not a
  similarly numbered installed motion.
- Apply Gas-O L0/L4 and Pose, Heat Pose, Strike Pose; preserve all other movements.
- Never: alter native Pose/WAIT selection rules, stable install, Frida scale,
  homes/depth, or publish/install a new release as part of this task.
- Compatibility or capacity failures are blockers, not permission to drop edits
  or weaken memory/capture guards.

## Progress

| Step | Status |
| --- | --- |
| Source investigation | Complete; integration divergence found |
| 1 | In progress |
| 2 | Pending step 1 |
| 3 | Pending step 2 |

## Execution ledger

- Preflight passed: `_work/workflow/20261201T174119444087Z-workflow/metrics.json`.
- Ruling: `_find_alt_rows` already expands and deduplicates both regional offsets;
  the proposal's claim that Japanese ranges were ignored was incorrect. Preserve
  that behavior and test it rather than introducing a second regional patch path.
- Ruling: preserve the project's canonical sequential local Git arrangement and
  all prior edits; no generic worktree/rebase/push workflow.
- Source snapshots frozen by `_work/viewer-saved-game-sync/freeze_sources.py`:
  `frozen/report.json` records saved JSON, main-executable and viewer-bank hashes.
- Pure bank/container synchronization: 9 tests pass (`py -3.13 -m unittest
  tools.move_viewer.tests.test_saved_game_sync`); new container tests observed
  missing-helper RED then GREEN. Model, accessory, opaque bank tail and untouched
  motions are preserved. Integration now refuses unsupported implicit sources
  before any installation write; explicit resolver/rebuild wiring is pending.
- Capacity evidence: existing `bag2jp_ram_7164.bin` has native startup word
  `0x00800000`, Gas-O base `0x80200000`, allocated end `0x8027B248`
  (504392 bytes used, 544184 bytes remaining in its 1 MB region). This proves
  headroom for that recorded Gas-O load, not all characters/costumes/fever flows.
  Keep the old native 2 MB budgets separate; do not apply them to expanded BAG1
  allocations or claim that every flow has been measured.
- Candidate generated (not staged/deployed): `_work/viewer-saved-game-sync/candidate/`,
  payload SHA256 `c45beaff8cb5fac48209e2b5d9e0d79667feb8256e7d4214cce366eb75b6c336`.
  All 80 regional rows audited: 24 changed aliases, 56 byte-identical rows;
  `_work/viewer-saved-game-sync/saved-byte-audit.json` independently checks
  144 destination motions against frozen viewer bytes and the existing trim codec.
  This proves bytes, not runtime track-map compatibility or allocation capacity.
- Synchronization rejects unresolved source retargeting instead of copying raw
  unretargeted bytes. Regression observed RED then GREEN; focused suite now
  10 PASS (0.259 s). No installation writes or new game recordings in this slice.
- Bounded Ghidra follow-up: `FUN_8002e08c`/`FUN_8002de5c` are sound-bank loading,
  not motion track-map selection. Do not use that call's index zero as evidence
  of the active model track map. Track-map authority remains unresolved.
- Follow-up resolved offline track-map compatibility: `audit_track_maps.py`
  executes each actual A/B pack initializer with its matching costume and side,
  both regions: **24/24** match the frozen viewer map (`track-map-audit.json`).
  Testing costume B against pack A was not the real runtime combination.
  Native `FUN_80031d3c` confirms initializer dispatch by side/character and actor+6
  costume storage. Live-memory confirmation remains part of recorded validation.
