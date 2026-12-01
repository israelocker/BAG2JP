# Universal final Pose

Owner requirement and continuation approved 2026-12-01: both players finish in
their own valid Pose at the winner announcement, independent of character origin.
Includes native BAG2, BAG1 and future imports. Later win/lose clips stay unchanged.

## Steps
1. Locate the native end-of-song request decision in Ghidra and confirm the
   announcement boundary against existing traces. Identify safe timing, Pose
   variant selection and how to avoid restarting the clip every frame.
2. Add a shared, guarded rule and host regression tests: both sides, outcomes,
   pause/reset/re-entry, invalid actors and requests outside the closing window.
3. Build and deploy only exp-8mb with backups, expanded-RAM dependency and native
   8 MB startup retained. Cold review once for the runtime change.
4. Record and inspect mixed BAG1/BAG2 and native pairs, both sides and outcomes;
   confirm Pose request, animation progress/hold, later win/lose and selector return.
   Coverage remains explicitly incomplete for untested or future imports.

## Exclusions
No scale, home/depth, GUI integration, stable installation or publication changes.
Do not replace WAIT globally or assume every animation bank has a valid Pose.

## Investigation ledger
- Ghidra MCP confirmed SLPM_862.19 JP SHA256
  ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe.
- Function lookup FUN_8002d6d0 and containing lookup 8002d818 returned
  FUNCTION_NOT_FOUND; no Ghidra analysis changes made.
- Xrefs to phase 8005d3dc and decompile FUN_8001e0f4 confirmed initialization
  writes WAIT 0x6a to 8005cf20/8005cf44. This is initialization, NOT the closing
  decision; therefore a global request replacement would alter unrelated behavior.
- Next: locate closing overlay/request writer, reconcile with gf15420 req102 and
  gf15600 announcement in viewer-sync-gaso-01 before choosing a patch site.
- Isolated JP005 read in Ghidra (`-readOnly`, GUI main preserved):
  `_work/gaso/final-pose-read.txt`, function 80099e90, request store near
  8009bc04 selects `101 + RNG % character_pose_count` (table 800517d0).
  This is conditional on current motion/sequence state, not a universal closing
  command. The candidate is not yet a verified safe hook.
- Dispatch phase4 calls 800987f4, phase5 calls 80098e58. Bounded decompilation of
  these two routines is running; output `_work/gaso/final-pose-phase-read.txt`.
  Temporary disassembly/function creation is confined to headless read-only
  processing; no project analysis is saved and no runtime has changed.

## Progress
| Step | State |
| --- | --- |
| Native decision investigation | Closing stores and holding flag verified |
| Rule and regression tests | Candidate implemented; host integration in progress |
| Experimental deployment/review | Built/deployed 54d2bb9f; two cold readers, no confirmed defects |
| Recorded acceptance | Three accepted takes; owner conformity pending, broader coverage incomplete |

## Implementation ledger — 2026-12-01
- Native closing WAIT stores are JP005 `8009ca1c` / `8009ca58`, guarded by
  phase 1/4 and subphase <3. Exact preceding/store words verified from 005.dbi.
  Later result requests (subphase >5) are untouched. Headless phase reads finished;
  earlier investigation entries above describe historical intermediate status.
- Native `8002ce28` reads frame counts as **uint16** from actor+828 and raw
  pointers from actor+82c; raw byte5 distinguishes holding clips. Dump checks show
  Heat/Strike Pose67 byte5=0, Pose68=1; Gas-O both=1. Therefore blindly forcing
  request101 is incorrect: candidate selects the first valid holding Pose among
  requests101/102, otherwise leaves the native request unchanged.
- Added `bag2jp_final_pose.h`, shared callback (no character/version selection),
  and two instruction-site declarations. No deployment or generated-code staging.
  Host test `py -3.13 -m unittest tools.test.test_final_pose`: RED missing helper,
  GREEN; RED missing closing helper/registration, GREEN (2 tests before callback
  extraction refinement). Tests cover both stores, 255 non-sentinel character IDs,
  holding fallback, frame count, pointers, closing guards and register preservation.
- Expanded regression run (15 tests) was NOT green: 9 compiler errors in existing
  home/leash harnesses. Direct compiler evidence identifies pre-existing unused
  `b1center_ready_snap` under -Werror; callback extraction also exposed an added
  function boundary issue, corrected by placing the new callback before home.
  No unrelated Ready/home runtime behavior changed or warnings suppressed.
- Next: finish regression diagnostics, verify generated instruction dispatch at
  both stores using isolated codegen, cold-review candidate, build/deploy and
  record mixed/native full-match acceptance. Runtime remains 861c7274.
- Regression harness repairs are test-only: reference the existing Ready helper
  with an invalid companion guard and add missing Ready/native-home stubs to the
  center dispatch fixture. Re-run after those changed inputs: **15/15 PASS**
  (`test_final_pose`, `test_bag1_home`, `test_bag1_leash`, 11.102s). No compiler
  warnings disabled and no home/Ready runtime changes. Final-pose test compiles
  the production callback and verifies only gpr3 changes; inactive callback is inert.
- Isolated generator `_work/gaso/generate_final_pose_sites.py`: first launch
  stopped before generation because both disc/recompiler sections use out_dir;
  corrected to match only `out_dir = "generated"`. No build-tree writes occurred.
  Second launch is running in the background; do not duplicate it.
- Second isolated main generation finished with unchanged output and no overlay
  hooks: its assertion failed, retained report/log, no build writes. This emitter
  processes the main executable, not JP005. Existing runtime stdout explicitly
  reports overlay gaps -> interpreter; dirty_ram_interp.c dispatches instruction
  hooks before execution. No AOT hook is claimed from this failed check.
- Mandatory cold review launched read-only with spec
  `_work/goldfish/spec-universal-final-pose.md`: sessions
  `ses_dcd0a44f3ffe904cmIzjgIkI6R`, `ses_dcd0a333dffeo7DVcml7pfhJgq`.
  Await automatic results before deployment; review is not gameplay acceptance.
- Reviewer `ses_dcd0a44f3ffe904cmIzjgIkI6R` finished: no confirmed defects;
  favorable experimental candidate, not runtime acceptance. Independently checked
  register-only substitution, spans, closing gates and later win/lose separation.
  Pending live proof: both callbacks, native/native feature activation, existing
  holding Pose preserved, progression/hold/no restart, later results and return.
  Reviewer's MCP lookup of 8002CE28 also failed (main program identified only);
  holding completion semantics remain grounded in prior generated-code/overlay
  reads, not a successful direct MCP decompile of that function. Second reviewer
   was pending at that point; see completed verdict below.
- Second reviewer `ses_dcd0a333dffeo7DVcml7pfhJgq`: no confirmed defects;
  favorable experimental candidate. Limits: host fixture shares the actor between
  sides and does not simulate the entire request-consumption/holding cycle. Both
  cold readers require live verification; neither verdict is gameplay acceptance.
- Staged five source/config copies with backups in
  `_work/universal-final-pose/backup-stage/report.json`. No generated main C changed;
  overlay instruction dispatch uses the existing interpreter. Build launched once
  with `bag2_workflow.py build --tag universal-final-pose`, two jobs.
- Build PASS, 41.807s; metrics `_work/workflow/20261201T185721985990Z-universal-final-pose/metrics.json`.
  Exe-only experimental deployment `54d2bb9f36baccccd64a68906ac7ff609eabfd9514303296c5c0e47e16d4a335`;
  backup/report `_work/universal-final-pose/backup-deploy/`. Settings, keybinds,
  mod state, manifest and payload unchanged. Stable untouched.
- Launched full autoplay native Heat/Strike take `final-pose-native-01` using the
  restoring WGC/process-audio harness. Await completion; capture acceptance and
  gameplay/holding review remain separate and pending.
- Native take completed: manifest accepted, finalize0, settings and 150 saves
  restored. Trace phase1/4 starts gf14677 with Heat67/Strike68 already selected;
  no replacement log, so this take does NOT prove the new callback was exercised.
  Announcement still gf14841/t244.898 shows both Poses; native later requests
  141/151 at gf14948 and selector return passed. Required 8 MB dependency logged
  as implicitly activated. Mixed Gas-O BAG1/Heat BAG2 take `final-pose-mixed-01`
  launched next, specifically to exercise the missing-Pose path.
- Mixed take accepted (finalize0), restoration verified including 150 saves.
  At gf16046 both hook logs substitute WAIT ->101 exactly once per side. Trace
  consumes req101 at gf16048, holds anim67 through announcement phase1/4/5,
  then preserves result requests140/150 at gf16245 and selector return. Still
  gf16137/t266.259 visually shows Gas-O's handstand Pose and Heat's closing Pose.
  This proves both instruction callbacks execute with different actors. It does
  not establish every character/future bank or precise compositor latency.
  Reverse-order full take `final-pose-reverse-01` is running next.
- Reverse take accepted (finalize0); settings and 150 saves restored. Both stores
  replace WAIT ->101 once at gf15337; trace consumes at gf15339, retains anim67
  through announcement, then native requests142/151 at gf15511. Reviewed still
  gf15404/t253.934: Heat left, Gas-O right, both in their own Pose. Song end and
  selector return passed. Three captures are accepted, but untested characters,
  tie outcome, future imports and exact display latency remain outside this proof.

- 2026-12-01: owner conformity received; plan closed and archived.
