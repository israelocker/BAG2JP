# Move viewer: visual defects, companion messaging and loading

Status: superseded_by_audit_plan (2026-11-25; tracking vigente en `plans/pending/move-viewer-audit-2026-11-23.md` y `notes/move-viewer.md`)

## Objective
Address the three owner-reported problems separately. Do not mistake startup,
host tests or a loading indicator for visual correctness.

## Steps
1. **Visual diagnosis (M).** Reproduce Heat and Sushi Boy defects with fixed
   motion/frame/assets; compare against native evidence. Inspect texture/CLUT,
   transparency, face order and pose before choosing a correction. Files likely:
   `model_codec.py`, `render_offline.py`, `pose.py`, their viewer tests, under
   `tools/move_viewer/`. Use Ghidra for native format/render authority.
   Acceptance: isolated cause, a failing regression and matching before/after
   evidence for each corrected defect. Unresolved cases stay documented.
   Blocked by: none.
2. **Companion availability (S).** Replace the ambiguous scene-unavailable message
   with an explanation that the selected motion lacks verified joint placement;
   distinguish the captured static reference button from motion playback.
   Files: `tools/move_viewer/anim_view.py`, `tests/test_comparison.py`.
   Acceptance: unsupported motions remain blocked, the reason is understandable,
   and the separate captured reference remains usable. No invented placement or
   promise to implement arbitrary companion playback in this step.
   Blocked by: none.
3. **Prepared playback (M).** Measure first-pass render time. Prepare the selected
   motion's frames off the UI thread, show determinate progress and start playback
   only when all required frames are ready. Create GUI pixmaps on the GUI thread;
   cancel/discard obsolete work when selection changes and bound cache memory.
   Files: `tools/move_viewer/anim_view.py` and focused loading/lifecycle tests;
   a small worker module only if needed. Follow central host configuration for
   tunable limits. Preserve comparison-clock behavior.
   Acceptance: responsive UI during loading, progress reaches100% before playback,
   no stale frames after rapid selection, measured cached playback cadence.
   Blocked by: step1 baseline; invalidate prepared frames after renderer changes.
4. **Packaged acceptance (S).** Run
   `py -3.13 -m unittest discover -s tools/move_viewer/tests`, applicable Goldfish,
   then build a separate candidate using `_work/move-viewer/MoveViewer.spec`.
   Verify actual packaged character selection, visuals, loading/cancellation and
   static references; save screenshots, timings and remaining limitations.
   Preserve the running viewer; ask before replacing an owner session if needed.
   Blocked by: steps1–3, or explicitly recorded unresolved visual limitations.

## Decisions and limits
- Prefer a progress bar to a spinner because the frame count is known.
- Preload only the selected motion, not all character banks.
- Native evidence, not a fitted offset or extra waiting, decides visual fixes.
- No F4, stable-install changes, publication, arbitrary companion simulation,
  unrelated refactor, dependency installation or deletion of existing evidence.
- Implementation waits for approval; diagnosis may change the exact visual fix.
- Record results in `notes/move-viewer.md`; do not create another status ledger.

## Progress
| Step | Status |
| --- | --- |
|1 Visual diagnosis|In progress; owner approved «okay continua»|
|2 Companion messaging|Verified: causal message regression; comparison suite21 tests OK|
|3 Prepared playback|Candidate verified at source:158 tests, causal lifetime/cancellation/budget regressions and cold follow-up without new blockers. Packaged diagnostic verifies progress before playback; observed GUI gaps270ms/124ms mean uniform smoothness is not established|
|4 Packaged acceptance|Clean candidate Heat/Sushi playback and both static references checked. Rapid navigation preserves foreground on corrected trial but selected Sushi198-frame motion rather than fixed52-frame baseline; fixed-motion cancellation acceptance remains pending. Visual defects remain unresolved|
