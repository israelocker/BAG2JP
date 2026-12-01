---
id: tool-evidence-bag2-record
title: "Evidencias: bag2_record.py (grabación de validaciones en juego)"
tags: ["tools", "evidence", "ffmpeg", "video", "audio", "testing"]
summary: "Historial del grabador de video + audio exacto del juego alineado a fotogramas; obligatorio en toda validación en juego."
related: ["AGENTS.md", "notes/assets.md", "tools/test/bag2_record.py", "notes/tool-evidence/ffmpeg-skill.md"]
created: "2026-11-12"
updated: "2026-11-22"
doc_kind: evidence
---

# bag2_record.py - historial

## 2026-11-23 — D2 rejected calibration and protected concurrent sessions
- Command: `_work/move-viewer/f1/capture_companion_context.ps1 -Tag viewer-d2-cal-d506 -Character Capoeira -Action explore -ExploreSeed _work/move-viewer/f1/d2-catalog-before-d506.json`, existing WGC/process-audio wrapper. Runtime SHA256 D506A472D53F2B16455BBBDF52FE2B838C766771C6F0CF00F297EC48124DEFA9; script hashes in run result.json.
- Failed: selector exit1 after PID55096 disappeared; recorder exit5 `capture window identity changed`. Run `20261123T141648248233Z-viewer-d2-cal-d506-vs` elapsed215.824s and independently reports verified restoration of3configurations/150saves. No accepted companion/gameplay evidence. Application1000/1001 query returned no BAG2JP event; cause unknown. Media retained without salvage or relaxed gates.
- Retry `viewer-d2-cal-d506-b` refused before launch because unrelated experimental PIDs57160/57472 existed. Preserved both; no new capture.22fresh routing images merged into30routing-only seed edges, not accepted calibration. Manual rework/savings unknown. Next: exclusive experimental session access, same-runtime selector review, then exact pre-draw capture.

## 20261122 — exit-context diagnosis without installing a debugger

- Context-f `_work/versus-runs/20261122T231250966012Z-viewer-companion-calibration-5169-context-f` succeeded167.650s, restored three configurations/150 saves. Fresh `probe-13-left-6.png` visibly shows Pander. First reduced JPEG failed RGBA conversion; explicit RGB fixed only the derived image. Copied53 already reviewed same-runtime stills with provenance; accepted full54 catalog via `accept_versus_calibration.py`, digest3528fb4c6afe3ce14609bd7616a724eb3845fb70782b281a018de32a47c513a6. Black d-image remains excluded/original preserved.
- Added ignored `guarded_record_reference.py` to reuse the tested recorder lifecycle with the diagnostic pre/post executable hash checks but WITHOUT debugger attachment during reference capture. Reused three runtime-guard tests against this wrapper: initial ad-hoc test execution ran0/exit1 (not a pass); corrected explicit module loader ran3/pass0.019s, asserting testsRun==3. Started fresh `viewer-companion-strike-11810-a`, native Capoeira/Chichi-Sally, StrikeBAG2, RAM11810/8mb, explicit5169 hash. Recording/restoration/pose acceptance pending actual output; no installed runtime changes.

- Context-e run `_work/versus-runs/20261122T230820244572Z-viewer-companion-calibration-5169-context-e` completed graph54 in250.167s; actual5169 runtime, three configurations/150 saves restored. All17 fresh selector portraits in `review-observed.jpg` visually match targets. PID37348 alive before cleanup, observed exit0 afterward (RCX=-1/RDX=0); again no0xFFFFFFFF reproduction. Derived53-edge visible seed excludes black d/13-left-6; context-f launched to obtain that one visible edge. Calibration acceptance remains pending that review, not inferred from graph completion.

- Reviewed context-d `review-observed.jpg`:36 selector portraits match their targets, but `probe-13-left-6.png` is BLACK, not visual evidence of Pander. Original retained; excluded explicitly from scratch evidence merger. Its filename/RAM observation alone cannot satisfy visual acceptance; require a fresh visible still for that edge before accepting calibration.

- Follow-up `viewer-companion-calibration-5169-context-d`: failed307.980s due selector timeout (`Explored nodes unreachable from162`), NOT unexpected process exit. Actual runtime5169875aba00fbb870b047608ad58dbb16960538eb5f03e4c9837b665f1dcddc matched guarded launch. Pre-cleanup PID72484 returncode null; observer EXIT_PROCESS code0, RCX=-1/RDX=0, after cleanup began. Three configurations/150 saves restored/verified. Evidence `_work/versus-runs/20261122T230247454936Z-viewer-companion-calibration-5169-context-d/result.json` and corresponding debug-events/process-exit files. This does not identify the earlier0xFFFFFFFF cause.
- Deterministic `seed_observed_edges.py` extracted37 same-runtime filename observations to `_work/versus-navigation/seed-5169-context-d.json`; no mixed-runtime evidence. Started context-e exploration with that seed and the same guarded observer. Selector diagnostics, not recorded animation acceptance; inspect images before accepting calibration. No installation or runtime modification. Manual savings unknown.

- Correction to runtime labels and the earlier41-edge claim: `8ccd-debug-b/result.json` actually records runtime6139e1f76fda02c889089c0ecd358feff4d5c2e563d0a4043d491d0343dd39e2, whereas trial8ccd-a records8ccd. The environment variable alone was not enforced by versus_session.py. New deterministic seed extractor rejected this mismatch; these observations must NOT be merged or accepted as one runtime. Historical labels are retained, superseded by this correction.
- Trial8ccd-context-c did not reproduce the unexplained termination: seed generation failed from PowerShell quoting, then the harness failed on the absent seed after49.495s and restored3configurations/150saves. Its actual runtime is5169875aba00fbb870b047608ad58dbb16960538eb5f03e4c9837b665f1dcddc. PID58848 was still alive before cleanup, then the observer recorded a normal owned shutdown: exit0, RIP0x7ffda9a16964 (local NtTerminateProcess+20), RCX=-1/RDX=0. This is a useful in-game-host control for read-only exit-context retrieval, NOT another unexplained0xFFFFFFFF event or animation evidence.
- Replaced quoting-heavy seed command with `_work/move-viewer/seed_observed_edges.py`, which verifies every source runtime and rejects mismatch without output. Scratch debug wrapper now verifies expected executable SHA256 before launch and again after launch; unlike the old environment convention these are actual checks. `test_debug_runtime_guard.py`:3 tests pass0.017s, covering missing/mismatched expectation and launch-time drift before attach. No production harness or installed executable changed. Current diagnostic `viewer-companion-calibration-5169-context-d` uses explicit checked5169 and no mixed-runtime seed. Await its native register evidence and restoration; no blind gameplay capture.

- Owner resumed: investigate with existing observer/logs, then complete3–4 motion reviews of Capoeira and Chichi/Sally. Installing another debugger is not established as necessary; the previous installation-permission next step is superseded.
- Owned disposable-child probe `_work/move-viewer/probe_exit_signatures.py` compares self `sys.exit(-1)` with external `TerminateProcess(child_handle,0xFFFFFFFF)`; no existing user/game process is terminated. Initial comparison raced the attach breakpoint, producing different event signatures; fixed by waiting for the observer's explicit post-ContinueDebugEvent handshake. `_work/move-viewer/exit-signatures-self-vs-external-resumed.json` proves both codes4294967295 and identical original event signatures. Existing game exit-only logs therefore cannot classify the mechanism.
- Microsoft Context7 documentation confirms debug-event thread handle lifetime and read-only GetThreadContext contract. Extended scratch observer with opt-in `--exit-context`, AMD64 CONTEXT aligned16 and control/integer flags; no SetThreadContext, SuspendThread, process/code/memory writes. It reads exit-thread context before ContinueDebugEvent, retaining API failures explicitly. Owned fixtures show it succeeds: `_work/move-viewer/exit-signatures-context-symbols.json`, self RIP=local NtTerminateProcess+20, RCX=-1/RDX=0xFFFFFFFF; external RIP=local NtReadFile+20, RCX/RDX=0. Local export comparisons are not yet proof of remote DLL identity or a universal classifier.
- Commands: `py -3.13 _work/move-viewer/probe_exit_signatures.py _work/move-viewer/exit-signatures-context-symbols.json`; `py -3.13 _work/move-viewer/test_watch_native_exit.py` — probe assertions pass and3 tests pass1.478s. New instrumented selector trial `viewer-companion-calibration-8ccd-context-c` enables exit context and seeds only observations from the same8ccd runtime. It is not a blind capture retry or animation acceptance. Await process-exit evidence/restoration before another gameplay recording. Manual rework/savings unknown.

## 20261122 — native selector termination, observed exit code

- Instrumented `viewer-companion-calibration-8ccd-a` failed after124.7s; PID68512 exit status4294967295 (`0xFFFFFFFF`) was retained before harness cleanup in `_work/viewer-companion-calibration-8ccd-a-process-exit.json`. No explanation follows from that code alone. Runtime8ccd8f8b1ce0293b9a188ad2d021e6721d0c4e8c95bcabe65b177004c74324dd. Three configurations and150 saves restored/verified. No gameplay capture.
- Security4689 query found no matching recent events. Native debugger commands cdb/windbg/gdb were unavailable on PATH; reverse-engineering `check_tools.py` also reported no debugger (its PATH-only Ghidra result is not evidence that project Ghidra is absent). Existing online-test processes were observed and preserved; reading their script showed PID-specific Stop-Process, not evidence that they terminated either failing process. No attribution made.
- Scratch `record_reference.py` retains the pre-cleanup native exit code: three host tests pass0.024s, including a literal exit-status test. Scratch `watch_native_exit.py` uses Windows debug events without memory/code writes; Microsoft DebugActiveProcess/ContinueDebugEvent/DebugActiveProcessStop documentation queried through Context7. Kill-on-debugger-exit is disabled; timeout detaches. Two owned-Python-child tests pass1.321s: exit7 retained and timeout preserves the target. Initial tests emitted unclosed-stdin ResourceWarning; fixed and rerun cleanly. No component installation or runtime replacement.
- New instrumented selector diagnostic `viewer-companion-calibration-8ccd-debug-b` uses the same-runtime observed-edge seed and logs exceptions/exit before cleanup. It is not recorded animation acceptance. Await result, validate graph and restoration, then resume paired-motion review. Manual rework and savings unknown.
- Observer follow-up: three tests now pass1.526s. The third verifies first-chance access violation forwarding to ctypes' existing handler, then exit17. An initial fixture incorrectly expected an unhandled native crash; it failed because ctypes translated the fault into OSError and the child exited1. The corrected fixture explicitly catches that native-handled OSError and asserts the first-chance event; no unhandled-crash coverage claimed. Test pipe cleanup was also corrected after failure-path ResourceWarnings. Production observer unchanged.
- Instrumented debug-b finished failed283.472s, PID41508, all3 configurations and150 saves restored. `_work/viewer-companion-calibration-8ccd-debug-b-debug-events.jsonl` contains only the expected initial attach breakpoint and EXIT_PROCESS4294967295; the independent pre-cleanup poll agrees. No game exception was observed. This does not distinguish a deliberate exit from external termination. The two same-runtime trials contain41 distinct edge images, not a complete54-edge accepted calibration. No animation acceptance or recorder finalization.
- Further bounded searches: runtime source exit/TerminateProcess searches found no identified causal path; cdb.exe absent under D:/Dev/Tools and Windows Kits, WinDbg Appx query empty, no matching debugger/Sysinternals tool directory. No installation performed. Next proposed step needs owner permission for an added Microsoft debugger component to inspect process-exit calls/caller stacks; do not substitute blind game retries or hand-written breakpoint patching for that decision.

## 20261122 — Capoeira stable draw context, gf12500
- Native BAG2 P1 Capoeira/P2 Chichi-Sally on StrikeBAG2, runtime b7d207cc21d3810c0105aae8a1673121a80cb7ea0d70f52c4ffa0d2f9adc9e50, tag `viewer-capoeira-strike-12500-b`; command through existing record_reference.py with --ram-dump-frame12500 (separate CLI argument) and --ram-dump-size8mb. Harness339.245s, all3configs/150 saves restored. Finalize ACCEPTED:1693 heartbeats,2 dropped,p99 jitter11.0ms,59.943fps,1stall; process audio44100Hz16979pairs/0dropped,clock0.1035ms,PCM SHA2563a5ee7959bc680869e413a74e50db5d8f725d785cfe57b0caa6e43cc844b5c23.
- Nine neighbors47.777–47.909s inspected in `capoeira-game-12500-neighbors.jpg`: actors visible but very dark; not precise silhouette/lighting acceptance. RAM SHA256a32f0450d8f41dd18d3f35ba230c1352ddd9d5a5baac580b100547b4190ea130 supplies complete4096 draw/shape state; independent pose contrast RMS2.4991/1.6601. No subjective audio or calibrated latency claim. Original recording retained; time/savings unknown. Next: asset-bound static reference refresh and UI/package verification, not arbitrary playback.

## 20261122 — Capoeira P1, Strike, gf12440
- Follow-up12500-a did not start: navigation rejected stale calibration before game launch after executable changed to b7d207cc21d3810c0105aae8a1673121a80cb7ea0d70f52c4ffa0d2f9adc9e50. No session/accepted recording and no finalize attempted. Fresh selector diagnostic b7d2-a launched separately; selector exploration is not recorded animation acceptance.
- Trial `viewer-capoeira-strike-12440-a`: native BAG2 Capoeira/Chichi-Sally, StrikeBAG2, experimental runtime c55a0966f29efa282be49c27c51bca8af2d9e643983d3771574aa8d65e3475e6. Existing scratch recorder adapter and guarded RAM dump used; exact invocation in trial log. Harness completed in 340.152s; three configuration files and 150 saves restored and verified.
- Finalize accepted=true: 1694 heartbeats, 3 dropped, p99 jitter12.8ms,59.940fps,1stall; process audio44100Hz,17001pairs,0dropped, clock error0.1281ms; PCM SHA2566c46e75518aff2a16afbc20424a43655b6a39d0385f8f6e7571c18e6ac0e4736. Original videos and manifest retained; capture acceptance is not viewer acceptance.
- RAM SHA2564b11c64b4485ec7a2b6ae539653fd0a12c2ace5594a632d5024b39fe13ba4a3c: Capoeira P1 actors active, slots66/113. Captured-world versus preview comparison RMS6.2738/10.5011 coordinate units, maximum vertex distances25.7756/41.7924; both coherent actors visually inspected in `capoeira-pose-12440-comparison.png`. Approximate math/lighting, not arbitrary-motion fidelity. Frame review follows separately; subjective audio and calibrated display latency not verified. Manual savings unknown.

## 20261122 — Strike companion reference 12430
- Command: `_work/move-viewer/record_reference.py --action run --tag viewer-companion-strike-12430-a --temporary-controls --p1-character Chichi-Sally --p2-character Capoeira --p1-version BAG2 --p2-version BAG2 --stage StrikeBAG2 --ram-dump-frame 12430 --ram-dump-size 8mb --finish`; pinned JP runtime c55a0966f29efa282be49c27c51bca8af2d9e643983d3771574aa8d65e3475e6. Harness335.626s, three configurations and150 saves restored. Recorder stopped before game close; finalize ACCEPTED:1694 heartbeats,2 dropped,p99jitter10.7ms,1 stall; process audio44100Hz16987pairs0dropped,PCM SHA83a989d1373f023d47cc8762ea164b64bbee5397ec4557494b374a9ae4da8eb3. Full logs `_work/viewer-companion-strike-12430-a*.log`.
- Manifest accepted independently checked true and owner.mp4 present. Nine neighboring frames show Chichi/Sally unobstructed; captured contexts66/113 broadly agree with preview. Capoeira second actor inactive, excluded. No exact parity or subjective audio acceptance. Derived matrix report/image retained; no source/runtime deployment, no savings claim. Next: finish candidate verification and retain fail-closed limits for unverified joint motions.
## 2026-11-22 — gf12420 blocked by conflicting clock observations
- Trial `viewer-companion-pose-12420-b`, JP experimental executable SHA256 `c55a0966f29efa282be49c27c51bca8af2d9e643983d3771574aa8d65e3475e6`. Harness result `_work/versus-runs/20261122T213953890248Z-viewer-companion-pose-12420-b/result.json`: failed after 134.714s, error `Watch and heartbeat no longer describe a current observation`; three configuration files and 150 saves restored and verified.
- Recorder stopped before owned-session shutdown, but `heartbeat.csv` alternates `1068,7296,1074,7302,1080,7308`. Finalize exit1 rejects non-increasing frame at row2 (`7296 -> 1074`). Process audio reports none. Raw artifacts retained unchanged; no accepted manifest, no validation and no rescue/re-finalization or relaxed gates.
- Two advancing counters suggest competing telemetry writers; their origin is not established. Post-run CIM scan found no BAG2/Bust/psxrecomp process; bridge session list was empty. Neither result establishes which writer caused the earlier conflict. Do not launch another reference until exclusive telemetry ownership is established. Manual investigation time/savings unknown.
- Follow-up: fresh trial `viewer-companion-pose-12420-c` launched only after an immediate process-absence guard, unchanged c55a executable hash and nonexistent target RAM dump were checked. It is a new bounded observation of clock ownership, not salvage of b; acceptance remains pending.
- Trial c harness completed after289.159s with verified three-file/150-save restoration. RAM12420 SHA256 `5a3c6d70c4d417ed7c87725a25335676d13366ebd610b933f5a868c41aa732b3`: Chichi/Sally active pair slots111/64, independently rendered native draw matrices versus sampled preview visually inspected (`_work/move-viewer/chichi-pose-12420-comparison.png`), RMS2.248/2.340 world units, max8.330/10.461; approximate, not arbitrary playback acceptance. Capoeira updater inactive: comparison correctly rejected with ValueError; do not count its actors as a verified paired context. Finalize c runs separately; no video acceptance claimed here.
- Finalize c succeeded ACCEPTED:1617 heartbeats,0 dropped,p99 jitter11.1ms,59.943fps,0 stalls; process audio44100Hz16227pairs,0 dropped,PCM SHA256 `f29ba0477a9a0edf875c440e91ccca6a9c39b6aacbb27e7d3ecdf5b5634a6f87`. Extracted gf12420±4 step1 successfully; reviewed nine stills89.043–89.179s (`companion-game-12420-neighbors.jpg`). Heat-stage scaffolding again occludes the models: capture accepted, exact silhouette fidelity not accepted. New bounded trial `viewer-companion-strike-12430-a` uses native `--stage StrikeBAG2` to address that demonstrated limitation, without changing runtime files.
- Preceding selector diagnostics: c55a-a failed after307.408s; c55a-b calibrated after262.781s, both verified restoration. Reviewed all54 selector portraits in c55a-b/review-edges.jpg;36 same-runtime images copied with provenance from a. Acceptance command succeeded. These unrecorded selector diagnostics are not animation validation.

## 2026-11-22 — companion native matrix reference gf12004
- Trial: recorder adapter `record_reference.py`, action run, tag `viewer-companion-pose-12004-a`, temporary controls, native BAG2 Chichi-Sally versus Capoeira, RAM dump frame12004 (8MB). Exact invocation retained in the trial log; finalize via `tools/test/bag2_record.py finalize --tag viewer-companion-pose-12004-a`. Experimental executable94749bfc unchanged; JP main, no deployment.
- ACCEPTED:1613 heartbeats/2 dropped,p99 jitter11.6ms,zero stalls; process audio44100Hz,16202 pairs/zero dropped, clock error0.1353ms. PCM SHA91888853770b04a55297054933d2609fb53797923ecaf3e5f443c16230be36db. Harness295.638s,three configurations and150 saves restored. RAM SHA58c4a92b57cbec93ffc5f8c2deb8e129907bf95b5352b11b45f8e2174cd757f1 independently contrasted with archive banks/native matrices.
- `frames --tag viewer-companion-pose-12004-a --frame 12004 --span 4 --step 1`: nine neighboring frames76.318–76.448s inspected in `_work/move-viewer/companion-game-12004-neighbors.jpg`. Occluded/high camera limits silhouette comparison; useful native context, not complete joint-motion visual acceptance. Subjective audio/display latency unverified. No rejected-take salvage. Savings/manual rework unmeasured; next verify additional approved companion contexts.

## 20261122 — viewer Tsutomu/Kitty-N reference, accepted lifecycle
- Purpose/input: native BAG2 pair on JP experimental executable SHA25694749bfc05780bd1e4e6e919084bf5c1f641cef4d255c95f9499c0bf6d0b313f; no runtime deployment. Command `py -3.13 _work/move-viewer/record_reference.py --action run --tag viewer-ref-tsutomu-kitty-d --temporary-controls --p1-character Tsutomu --p2-character Kitty-N --p1-version BAG2 --p2-version BAG2 --finish`, then `py -3.13 tools/test/bag2_record.py finalize --tag viewer-ref-tsutomu-kitty-d`. Wrapper invokes installed recorder with WGC/process audio and stops/reaps before game close; two shutdown-order host tests pass.
- Evidence/outcome: manifest ACCEPTED,160.067s,1602 heartbeats/1 dropped,p99 jitter10.6ms,zero stalls; audio44100Hz,16060 pairs/zero dropped. PCM SHA25604261fe4a3021ea6659922598de7037d11b8856e242ec91e5c83be589bb2c256. Run20261122T203351026629Z-viewer-ref-tsutomu-kitty-d completed281.538s; independently verified configuration and150-save restoration. Exact recorder/tool inputs and hashes retained in session/manifest.
- Independent review: ffmpeg-skill probe and contact sheet inspected; frame extraction gf10660 span3 step1 reviewed65.658–65.763s, showing native close-up and camera cut. Broad costume/face comparison documented in notes/move-viewer.md; not exhaustive animation, lighting or subjective-audio acceptance. VFR probe means nominal60fps is not proof of one capture per game frame. No precision guarantee for display latency.
- Time/manual rework and savings unknown beyond harness elapsed time. Next: finish Robo-Z Gold/Capoeira reference and preserve fail-closed companion limitations; rejected earlier takes remain rejected.
- Follow-up completed with same pinned JP executable and adapter: `viewer-ref-robo-capoeira-a`, P1 robo-z/P2 Capoeira, native BAG2. Finalize ACCEPTED,163.100s,1631 heartbeats/zero dropped,p99 jitter12.7ms,zero stalls,16367 audio pairs/zero dropped; PCM SHA2564213ec39b1529ed60fff433c32fe0691b1be7a55d57a79dedb56d76951932e27. Harness20261122T203901478700Z-viewer-ref-robo-capoeira-a306.598s; three configs/150 saves restored. Owner video and lossless review remain in recording directory. Inspected overall sheet and gf9950 span3 step1 at39.609–39.711s: both requested characters visible, including native paired actors. Reference acquisition complete; joint-preview motion and subjective audio are not accepted by this capture.

## 20261122 — viewer native reference attempts, rejected/not started
- Purpose: native Tsutomu/Kitty-N visual reference for viewer comparison. Commands used `bag2_record.py record --capture-backend wgc --audio-backend process` and `finalize`, tags `ref-tsutomu-kitty`, `ref-tsutomu-kitty-b`, `ref-tsutomu-kitty-c`. Full logs `_work/rec-ref-tsutomu-kitty*.log`; recordings retained unchanged.
- First attempt aborted after stale navigation calibration. b ran on executable346219f5 (run `20261122T195727427956Z-ref-tsutomu-kitty-b`,291.583s, settings/150 saves restored), but recorder outlived game: finalize exit5, lifecycle/window/audio rejection. 2831 heartbeats,5 drops,p99 jitter11ms,1 stall do not establish acceptance. c never launched after executable changed to94749bfc; finalize failed missing session.json, not a recording.
- Outcome: no accepted native reference from these attempts; gates and rejected files preserved. Independent validation: harness restoration report and recorder manifest rejection. Manual rework/savings unknown. Next: recalibrate current executable and use explicit recorder-stop-before-Session.close ordering; scratch wrapper syntax checked, practical utility still unverified.

## 20261122 — Capoeira: snapshot sin compañero activo
- Toma `f1-capoeira-native-context-20261122a`, run `20261122T060452559422Z-f1-capoeira-native-context-20261122a-vs`: recorder/runner0, manifest accepted=true, ajustes y150 guardados restaurados. RAM8MB gf12002 SHA256 `78adf1e9b089a755916e861c744f76979169e75cacd7178b49d71c8f39f98ef4`.
- Contraste nativo: flags8005F7B8 de ambos lados=1; la rama de actualización omite compañeros. Sus matrices/frames residuales no son contexto válido y no se incorporan al visor. Captura válida no equivale a pose conjunta válida. Traza identifica slot65 P1 desde gf12364; siguiente toma acotada `f1-capoeira-paired-context-20261122a` solicita RAMgf12401, resultado pendiente. Sin duplicar tomas ni relajar gates; tiempo manual/ahorro desconocidos.

## 20261122 — companion navigation c, cierre coordinado
- Task adapter `capture_companion_context.ps1`, tag `f1-companion-navigation-20261122c`, seed de34 rutas observadas. Run `20261122T053336205343Z-f1-companion-navigation-20261122c-vs`: rec/runner0, accepted=true y rechazos vacíos; ajustes/150 guardados restaurados. Handshake recorder-reaped antes de Session.close corrige la carrera de cierre anterior, sin relajar gates ni rescatar tomas rechazadas.
-54 rutas inspeccionadas;34 imágenes de semilla conservan procedencia de toma rechazada y SHA en `seed-image-provenance.json`; no se atribuyen a frames de la captura c. Catálogo aceptado solo como navegación. Siguiente: captura Chichi/Sally con RAM8MB para contexto nativo. Tiempo de rework/ahorro desconocidos; no aceptación de animaciones ni audio subjetivo.

## 20261122 — companion navigation b, shutdown race
- Run `20261122T052620623256Z-f1-companion-navigation-20261122b-vs` completed exploration exit0, but recorder exit5 and accepted=false: process-audio lifecycle, bound-process shutdown, visibility/restoration gates. Rejected take retained, no re-finalization or gate relaxation. Harness result is calibrated_awaiting_visual_review, not accepted navigation evidence.
- Task adapter close handshake added: recorder reaped while game remains alive, acknowledgment before original Session.close. Syntax verified, runtime result pending take c. No claimed savings; no native placement/UI completion yet.

## 20261122 — companion navigation exploration rejected
- Task adapter `capture_companion_context.ps1`, tag `f1-companion-navigation-20261122a`, experimental runtime1518964F; run `20261122T051755271183Z-f1-companion-navigation-20261122a-vs`. Harness exit1 after314.33s (`Expected JP character-select overlay`), recorder exit5; finalize rejected changed window identity, incomplete bound-process audio lifecycle and visibility restoration. Heartbeats2617, dropped33, jitter p99 11.2ms are diagnostics, not acceptance.
- Settings and150 saves restoration verified.34 edge screenshots retained only as an exploration routing seed. No catalog/native placement accepted; no gate relaxed or recording rescued. Follow-up tag b uses existing `--explore-seed` support and no navigation-only RAM dump. New take in progress; outcome pending. Time/manual savings unknown.

## 20261122 — companion-context navigation, trial in progress
- Purpose: acquire observed selector routes for Chichi/Sally14 and Capoeira10 before collecting native placement. Task adapter `_work/move-viewer/f1/capture_companion_context.ps1` invokes the existing versus CLI and WGC/process recording; it never installs a mod or changes stable files. Initial `f1-chichi-context-20261122a` aborted before game startup because `Chichi` is unsupported; the verified CLI spelling is `Chichi-Sally`. No recording or gameplay acceptance is attributed to that failure.
- The active catalog references diagnostic9FE29FA7 whereas experimental runtime is1518964F; previous catalog backed up in `_work/move-viewer/f1/`. Started recorded `--action explore` tag `f1-companion-navigation-20261122a`, shell sh_201b07bcc001T725KRcdLITm49. Manifest, restoration, pixel review and catalog acceptance pending. No time savings claimed; next action follows the completion notification, not repeated polling.

## 20261122 — Bi-O A/B, residual24 ejercitado
- Comando `install_capture_diagnostic.ps1 -Tag rt-bio-duet-residual24-20261122a -Id bag2jp.test.move-assign-bi-o-from-bi-o-variante-bag1 -P1 Bi-O -P2 Bi-O -C1 A -C2 B -Stage StrikeBAG2`, opt-in `BAG2JP_TEST_P1_DUET=1`. Exe diagnóstico SHA9FE29FA74A1490E13B8F7E01518B73FB36920DDF1FDAEA3B0BAA095AC5537FA3. Run `20261122T012300491886Z-rt-bio-duet-residual24-20261122a-vs`, manifest/hashes en la grabación del mismo tag.
- Accepted=true, rechazos vacíos, game/rec/finalize0,346.201s; ajustes/150 saves/estado restaurados. Audio de proceso44100Hz, offset -0.3428511619567871s,19669 pares sin descarte, error reloj0.1055ms, PCM SHA f8b95e892bd91cc2f50ee2f8b630213419d323643862cfc51713a96af5ac2ec2.
- Validación independiente: marcas reales score y RNG; gf18932 req184/185 en ambos ch9. Revisadas25 muestras conjuntas y25 posiciones consecutivas solicitadas: actores íntegros y participación conjunta; retorno al selector visible. No prueba de juego natural, fidelidad exacta, frames físicos únicos ni audio subjetivo. Exe1518964F restaurado y hash verificado después; estable intacto. Tiempo de revisión/ahorro desconocidos; pendiente conformidad del owner.

## 20261122 — espejo Bi-O: captura aceptada, fixture no ejercitado
- `rt-bio-duet-fixture-20261122a`, exe73E14490, opt-in declarado; comandos y entradas en nota move-viewer. Rec/vs/finalize0; accepted=true, audio proceso44100Hz, clock_error0.10055ms, PCM SHA9b389d00aaccb94759c5316c07acddb5e73d2ada810c58dab34b9a40b8de9928. Harness347.844s, ajustes/150 guardados y estado exterior restaurados. Exe previo1518964F restaurado byte/hash exacto después.
- Sin marcas fixture score/RNG; 194 cambios mode2 dance1/3/24 contrastados con guard3/23. Resultado útil para diagnóstico de condición no ejercitada, no aceptación de dueto ni valoración subjetiva del audio. Grabación intacta, sin rescatar ni relajar gates; siguiente ensayo solo tras corrección acotada y verificada. Tiempo manual/ahorro desconocidos.

## 20261122 — selector phase23, P1 BAG2 reubicado
- Toma `rt-reloc-selector-newexe-20261122b`, paquete `bag2jp.test.strike-relocated-individual2`, Strike P1 BAG2/P2 BAG1, StrikeBAG2; runtime SHA1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264. Manifest accepted=true sin rechazos, game/rec/finalize0; harness333.409s, ajustes/150 guardados y estado exterior restaurados y verificados.
- Contraste independiente: manifest del paquete solo reubica109; log conserva109 BAG2 y sustituye110 BAG1. Gameplay,13 posiciones gf9500±12 paso2 y regreso al selector inspeccionados: actores íntegros. La toma a tenía109 en BAG1 y no probaba ejecutar su banco reubicado. Sin certificación de fidelidad exacta, latencia visual ni calidad subjetiva del audio. Evidencia en `_work/recordings/rt-reloc-selector-newexe-20261122b/` y run `20261122T004641000197Z-rt-reloc-selector-newexe-20261122b-vs`; tiempo manual y ahorro desconocidos.

## 20261122 — ensayo correctivo phase23 en curso
- Resultado posterior: `rt-heat-duet-phase23-20261122a` accepted=true, rechazos vacíos, game/rec/finalize exit0; harness330.678s y restauración de ajustes/150 guardados/estado verificada. Run `20261122T002838154106Z-rt-heat-duet-phase23-20261122a-vs`. Esta vez aparecen ambas marcas: puntuaciones500000/500100 y semilla RNG1; gf18001 solicita184/185 (anim130/131). Montaje `heat-phase23-duet-sheet.jpg`, 25 muestras gf18200±240 paso20, inspeccionado: ambos Heat A/B participan en la secuencia conjunta, sin ruptura visible. Es diagnóstico con puntuaciones/RNG intervenidos, no juego natural ni prueba de Gas-O. No se infiere fidelidad exacta ni calidad subjetiva de audio.
- Entrada: exe experimental SHA256 `1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264`; backup del exe anterior conservado. Calibración `20261122T002616187569Z-rt-score-phase23-calibration`: ocho bordes inspeccionados y aceptados con `accept_versus_calibration.py`; restauración de ajustes y 150 guardados verificada. El estado posterior al probe se preservó antes de restaurar los bytes del backup canónico.
- Toma `rt-heat-duet-phase23-20261122a`: mismo paquete Heat, espejo A/B, escenario StrikeBAG2, opt-in `BAG2JP_TEST_P1_DUET=1`. Resultado pendiente; no se declara activación del fixture, dueto ni aceptación de captura antes de manifest, marcas y revisión visual. Sin carga de procesamiento de imágenes concurrente; efecto causal sobre jitter todavía desconocido.

## 20261122 — Heat A/B, fixture no ejercitado
- Comando: `install_capture_diagnostic.ps1 -Tag rt-heat-duet-fixture-20261122a -Id bag2jp.test.move-assign-heat-from-heat-variante-bag1 -P1 Heat -P2 Heat -C1 A -C2 B -Stage StrikeBAG2`, entorno declarado `BAG2JP_TEST_P1_DUET=1`. Exe JP SHA35266c386cabd9019d7441fb558c3ea72bf5b6182c7c09417833d5bb837268cd; manifest y hashes en `_work/recordings/rt-heat-duet-fixture-20261122a/`.
- Rec/vs/finalize exit0, manifest accepted=true; proceso audio44100Hz, jitter p9913.22ms,8 muestras tardías descartadas. Harness333.206s; restauración de ajustes,150 guardados y hash exterior del estado verificados.
- Contraste: result.json declara fixture, pero no hay marcas de activación score/RNG; traza fase1/3/23 frente al guard1/3/3. Montaje de21 muestras gf18000±300 paso30 revisado: Heat A ejecuta fever individual con Heat B derrotado, modelos íntegros. No prueba dueto ni puntuación natural. No se altera ni rescata la toma; se investiga offline antes de repetir. Latencia visual no calibrada, calidad subjetiva audio no evaluada, ahorro desconocido.

## 20261121-retarget-dense-review — continuación del ensayo correctivo
- Bi-O P1/P2 `rt-bio-slot0-strike-p{1,2}-20261121a` finalizaron accepted=true; harness, grabador y finalize exit0. Restauración de configuración, estado y 150 saves verificada en logs; hashes de entradas/runtime en manifests. No nuevo juego en esta revisión.
- `frames --tag <tag> --frame <centro> --span 57 --step 1`: centros HeatP1 8981, HeatP2 8905, BiOP1 9522, BiOP2 9476. Script `review_dense_go.py` verificó 115 imágenes por toma y generó 12 páginas; todas inspeccionadas. Intervalos anim0 según trace: 8925..9037, 8849..8962, 9466..9578, 9420..9533 respectivamente.
- Validación independiente: contenido de paquetes contrastado con `copy_motions`; identificación visual Heat blanco/rojo y Bi-O azul, no el rival Strike. Modelos intactos y transición visible; no alineación cuantitativa con frames locales del original. WGC puede repetir/omitir frames y la latencia no está calibrada.
- Fever parcial: algunas cámaras siguen al ganador rival; no atribuir ese baile al importado. Fixture actual solo Heat espejo. Resultado útil para integridad visible, no aceptación completa de coreografía/dueto. Tiempo manual/ahorro desconocidos; siguiente paso comparación sobre modelo fuente y cobertura pendiente.

## 20261121-retarget-slot0 — revisión correctiva, aceptación parcial

- Objetivo: revisar el slot0 copiado de Heat y Bi-O/Gas-O en ambos lados; req106 corresponde al slot71 y no prueba la copia. Runtime experimental 35266C386CAB; sin cambios en instalación estable.
- Comando: `pwsh -NoProfile -File _work/move-viewer/f3/install_capture_diagnostic.ps1 -Tag <tag> -Id <package> -P1 <character> -P2 <character> -Stage StrikeBAG2`. Captura WGC y audio de proceso; versiones y hashes completos quedan en los manifests de cada toma.
- `rt-heat-slot0-strike-p1-20261121a`: accepted=true, jitter p99 13.01ms. `rt-heat-slot0-strike-p2-20261121a`: rejected, p99 20.15ms; conservada sin relajar gates ni refinalizar. Repetición `rt-heat-slot0-strike-p2-20261121b`: accepted=true, p99 13.21ms. Restauración de configuración y 150 saves verificada por harness.
- Hipótesis de carga paralela: repetición sin procesamiento pesado pasó; no demuestra causalidad. La toma Bi-O P1 sigue en curso al registrar esta entrada.
- Validación independiente: overlays instalados coinciden con el slot0 retargetado esperado mediante `_work/move-viewer/retarget/check_packaged_slot0.py`; no prueba la pose ejecutada. Inspección inicial confundió Strike negro con Heat blanco/rojo; conclusión retirada explícitamente en notes/move-viewer.md. GO P2 gf8849 permite identificar ambos; fidelidad y dueto siguen pendientes.
- Resultado: útil para detectar fallos de evidencia y captura, no aceptación completa de gameplay. Tiempos de revisión y ahorro desconocidos. No se modificó el grabador.

## 20261115-block4-process-game — primera toma nativa de proceso aceptada

- Objetivo: misma recuperación F7/CAUGHT con fuente host real, sin salvar formato
  nuevo ni cambiar runtime94922aba/guard0. Wrapper savestate fija process; shared
  scratch run_recorded_retire mantiene dump por defecto y transmite flag explícito.
  RED2assertions de comando, GREEN12tests0.036s. Lookup inicial de wrapper en
  block2 falló; ubicación correcta drift/end-center heredada del runner. No clones.
- Comando: py -3.13 _work/gaso/block2/run_recorded_savestate.py --action run
  --tag block4-recovery-process-a --audio-dump --temporary-controls --p1-character
  Gas-O --p1-version BAG1 --p1-costume A --p2-character Heat --p2-version BAG1
  --p2-costume A --stage GasOBAG1 --finish --finish-timeout 420, envSHA94922aba exacto.
  Preflight084549840841Z PASS0.350s; run084937699074Z complete314.223s, trialcomplete.
- finalize una sola vez: accepted=true,2090heartbeats/4late,p9911.0ms/59.941fps,
 1stall79ms(gf11952), audio20970paquetes/9247770frames/44100Hz/0drops/QPC0us,
  cota0.09915ms. CLOSED/helper0/FFmpeg0/guardpass. Vídeo208.867s,1920x1080;
  ownerSHA cc4645a6f6653e88252cc63aa86f84f1125334cefe6fd98ee71353ceb6aa3ac3.
- Evidencia independiente antes/después:150saves/5configs idénticos,94922aba,
  canonical0 y stable intactos. `.pst` y thumbnail solo cards aisladas. Archivo
  capture-boundary.json no existe en este wrapper; se usaron trial/events/trace,
  timestamps y media real, no un boundary supuesto ni otra partida.
- Revisión114slots críticos,6hojas +overview/end: save35s, recovered42.059s/gf8361,
  retiro49.049s/gf8779,fin175.818s,fever180.096s y selector205..208.5s correctos en
  muestras. Audio medido-28.6LUFS/TP-13.9dBTP,sin clipping local en load ni normalizar.
  No escucha subjetiva del agente; pantalla±2frames estimado y primer selector
  frame no fijado. No valida toda matriz de rivales/duetos ni Bloque5.
- Goldfish omitido para este paso_work/docs, recorder/helper5e206c4 sin cambios;
 58tests/8mutantes y2review previos reutilizados. Útil en juego, no conformidad humana.
  No otro run/finalize/build/deploy/snapshot. Ahorro/trabajo manual no medidos.
  Artefactos: _work/gaso/block2/process-audio/game-trial-a/visual-audio-review.json,
  protection-and-run-check.json, probes/hojas; _work/recordings/tag/owner.mp4 y logs.
  browser.preview(_work/recordings/block4-recovery-process-a/owner.mp4) devolvió
  la ruta y abrió el vídeo en Review; no se atribuye escucha al agente.

## 20261115-process-audio-backend — integración opt-in, host solamente

- Propósito: registrar pausas nativas sin reconstruir silencio del mixer dump.
  tools/test/process_audio_capture.py/.cs/.ps1, pwsh7.6.9/.NET10.0.14 ya instalados,
  Windows26200/SDK26100, INCLUDE del PID/ruta/creación sobre handles verificados.
  Docs Win32/ABI ya contrastadas reutilizadas; no repetir búsquedas sin cambios.
- Preflight20261115T081251086247Z-gaso-process-audio-adapter PASS0.367s; deriva
  guard1 experimental prevista, recursos iguales y EXE94922aba coincide instalado.
  Prueba inicial baseline mal nombrada AudioPlacementTest falló por clase ausente;
  ClockTest.test_audio_placement_uses_only_recorded_frames PASS. No confundir con RED.
- Señal previa persistente-a/b:60paquetes/26460frames,9silencios,QPC0us,
  exclusión -73.96/-60.32dB;signal-proof-a/b/c fallidos retenidos por saltos al
  recrear PlaySound. No compensar dichos huecos ni afirmar aceptación de juego.
- backend-native-a rechazado: Console.In.ReadLineAsync bloqueaba hilo nativo;
  evidencia diario0PCM/terminal ERROR. Task.Run elimina bloqueo; tests nativos
  actuales prueban READY/STOP, EOF, muerte del target y ruta incorrecta.
- Backend real backend-signal-a:2renderizadores propios hermanos,440/880Hz suaves,
  282paquetes/124362frames,4345frames de silencio real, exclusión -73.9579dB,
  QPC0us, cota QPC–UTC0.09445ms,4.197s. PCM f797eb22d51f; fuentes/hashes retenidos.
  Validator revisado reanaliza ese PCM PASS; resumen anterior no reescrito.
-6faults nativos(identity path/creation/PID0/parent,STOPwrong,deadline) rechazados
  correctamente; tiempos0.827..1.036s. Padre real terminado: helper sale170.79ms,
  terminal ERROR y target vivo. Solo PIDs propios; ningún juego/micro/systemmix.
- Goldfish2 detectó limpieza ante2ªcancelación/BrokenPipe y cobertura fraccional/
  deriva dentro del frame. Repros4tests/6fallos RED; corregidos y regresiones
  canónicas58PASS16.098s.8mutantes de copias del validador muertos por assertions,
  baseline8tests,6.829s. No inyección exhaustiva de fallos COM/disco.
- Resultado útil, host-only: --audio-backend process, dump predeterminado intacto;
  finalize compara float original/decodificado byte a byte, sin apad/resampling.
  Fuente guard0/runtime/instalación estable intactos. No se utilizó grabación de
  juego/FFmpeg frame review/bag2_run: todavía no hubo toma; solo FFmpeg sintético
  de regresión, evitada duplicación de media histórica. Próximo:1toma autorizada.
  Ahorro y trabajo manual no medidos. Ver notes/gaso-import.md para estado canónico.
- Chequeo documental global no verde:167errores/9warnings; plan carecía de
  frontmatter y se corrigió. Notas/digest/logs tocados sin issues propios. Primer
  resumen scratch falló por codificacióncp1252; usar read_text(encoding='utf-8')
  y JSONensure_ascii para consola, no atribuirlo al audio ni ocultar el check global.
  Tras frontmatter:166errores/9warnings globales fuera del cambio;5documentos
  tocados sin issues y digest/hash verificado (documentation-touched-reviewed.json).

## 2026-11-14 - Bloque 3: toma natural block3-stage-c

- Propósito: verificar en juego el escenario GasOBAG1 (ventilador, cámara intro, eventos de puntaje B1ST y rótulo HUD GAS-O) sobre la base ±870 (`ff800b28`, `bag1_alt.bin` `847058C4`).
- `run_recorded_block2.py` (sin `--fixture`, autoplay natural) + `finalize --tag block3-stage-c`: `accepted: true` bajo `wgc`, `2003` heartbeats (`1` dropped_late, `0` stalls, jitter p99 `10.97 ms`, `59.941 fps`), `11977` pares audio (`0` descartes, `44055 Hz`, residual p99 `17.29 ms`, ventana `9.52 ms`). `owner.mp4` SHA-256 `d5eee3454fd7048f…`. 150 saves y ajustes restaurados.
- Revisión: hojas `take-c-sheet-intro.png` y `take-c-sheet-song.png` + `bag2jp_watch.log` en `_work/gaso/block2/take-c-review.json`. Límites: latencia de pantalla ±2 fotogramas estimada; audio subjetivo requiere escucha humana; velocidad del ventilador juzgada solo por RAM. Resultado: útil; tiempo no medido.

## 2026-11-14 - Bloque 2: tomas block2-attack-a y block2-duet-b

- Propósito: ataque Gas-O (tanque/CAUGHT) y fever de dueto sobre la base ±870, runtime ff800b28.
- `run_recorded_block2.py --fixture …` + `finalize --tag block2-attack-a`: accepted=true,
  1998 heartbeats (1 perdido), 1 stall, jitter p99 11.1 ms, 59.938 fps; 11959 pares audio,
  1 descarte, residual p99 16.47 ms, ventana 8.11 ms.
- `finalize --tag block2-duet-b`: accepted=true, 2020 heartbeats, 1 stall, jitter p99 9.7 ms,
  59.940 fps; 12103 pares audio, 28 descartes, residual p99 16.07 ms, ventana 7.06 ms.
- Revisión: hojas ffmpeg (`_work/gaso/block2/take-*-sheet-*.png`) ubicadas por `events.json`
  y `frames`. 150 saves/configs restaurados en ambas. Resultado: útil; tiempo no medido.

## 2026-11-14 - go-plus2: medición, calibración y partida aceptadas técnicamente

- Propósito: referencia GO+2 s del propietario y validación del candidato ±870.
- `finalize --tag go-plus2-measure` (runtime 26c21150…): accepted=true, 323 heartbeats,
  0 stalls, jitter p99 10.7 ms, 59.948 fps; 1909 pares audio, 0 descartes. Sampler RAM 25 s.
- Runtime ff800b2857a43c8924473c03dc0c7df04c2658aaa9c3188bc19061b0de8900df:
  `finalize --tag go-plus2-cal`: accepted=true, 546 heartbeats (8 tardíos), 0 stalls, jitter
  p99 10.5 ms; 3271 pares audio, 0 descartes. 11 imágenes revisadas; catálogo d5340edb….
- `finalize --tag go-plus2-autoplay`: accepted=true, 1999 heartbeats (2 tardíos), 1 stall,
  jitter p99 10.7 ms, 59.940 fps; 11975 pares audio, 0 descartes, residual p99 17.2 ms,
  ventana 9.32 ms. owner.mp4 SHA eafd73e9ffb916180be1cf9ce9f5f376a77e4eb39ed93ef21a92a35267eb4cb4.
  150 saves/configs restaurados por el harness.
- Limitación: el sampler RAM no alcanzó GO+2 s exacto (+0.69 s y +0.88 s); la alineación
  en ese fotograma es estimación visual. Resultado: útil. Ahorro de tiempo no medido.
  Scripts en `_work/gaso/drift/end-center/` (`run_recorded_go_plus2.py`, `solve_go_plus2.py`,
  `review_go_plus2_match.py`).

## 2026-11-14 — initial-anchor: límite inicial, fallos conservados y calibración

- Runtimeeffb8edd: initial-alignment-measure y measure2 rechazadas por cierre/identidad de
  ventana tras errores del wrapper: screenshot gameplay duplicado y acceso self.args inexistente.
  La segunda conserva342 heartbeats,0 stalls,2047 pares audio/0 descartes; no es aceptación.
  Corrección scratch con test mock RED→GREEN: screenshot capture-start separado,
  `stop_recording()` sin argumentos antes del cierre; puertas del grabador intactas.
- `finalize --tag initial-alignment-measure3`:exit0,accepted=true,296 heartbeats,0 tardíos,
  0 stalls,jitter p9910.2ms,59.929fps;1771 pares audio/0 descartes,44041Hz,
  residual p9913.67ms,ventana4.99ms.150 saves/configs restaurados.
- Candidato26c211504ddaac90a0578dac7664117c682947723a5ab5dae10bef93bf7217fb:
  `finalize --tag initial-anchor-cal`:exit0,accepted=true,501 heartbeats,6 tardíos,
  0 stalls,jitter p9911.6ms,59.941fps;2975 pares audio/0 descartes,44056Hz,
  residual p9915.3ms,ventana2.49ms.150 saves/configs restaurados.
  Once imágenes revisadas y ocho bordes verificados; digest catálogo
  b5a9d3bdbf24eb2a9ef410d4bb17df7d46c062774edcd27ec08ef34d564e3153.
- Wrapper completo inicia antes del escenario y para al volver al selector, no en gameplay;
  test mock del límite PASS. Partida initial-anchor-autoplay en curso; no aceptación anticipada.
  Scripts/comandos en `_work/gaso/drift/end-center/`; ahorro no medido.

## 2026-11-14 — wider-home: medición, calibración y partida aceptadas técnicamente

- Baseline runtime5258009e, tag wider-home-camera-baseline:71 heartbeats,0 stalls,
  421 pares audio,0 descartes; ocho snapshots RAM de solo lectura junto a captura.
- Candidato effb8edd971992655aa06ce88d05b21e65dc83b73e742265f5ebc45597612216,
  wrapper `_work/gaso/drift/end-center/run_recorded_wider_home.py`, sin fixtures de ataque.
  `bag2_record.py finalize --tag wider-home-cal`:exit0,accepted=true,484 heartbeats,
  8 tardíos,jitter p9913.6ms,59.942fps,0 stalls;2883 pares audio,0 descartes,44056Hz,
  residual p9914.62ms,ventana1.87ms. No cambios en puertas ni video original.
- Selector y ocho bordes revisados en hojas compactas; catálogo digest e87fbe8a…,
  `wider-home-cal-accept.json`. Restauración150 saves/configs verificada por harness.
- `bag2_record.py finalize --tag wider-home-autoplay`:exit0,59.04s;accepted=true sin
  alterar puertas,1714 heartbeats,1 tardío,jitter p9911.27ms,59.942fps;una pausa63ms trasgf7992.
  Audio44057Hz,10279 pares,0 descartes,residual p9916.01ms,ventana6.97ms;WGC182 checks PASS.
  Runtimeeffb8edd…,owner.mp4 SHA79fc77962d192796f5cc106393f75ce9b1f0feda1746c03ebcb74cf8a0d84bfc.
  Run20261114T132537881098Z-wider-home-autoplay:150 saves/configs restaurados.
- Análisis determinista `inspect_wider_home_run.py`: primer intento falló por esperar
  columna dt_qpc_ms inexistente; corregido para CSV frame/samples/producer_ticks/producer_hz.
  La pausa del productor7992→7998 mide211.2175ms; no confundir ese intervalo de seis VBlanks
  con duración exacta del stall del heartbeat. Anclas±700/radio199/final/fever/selector observados.
  Alineación inicial con ambas barras solo parcial según revisión FFmpeg; aceptación técnica
  del recorder no equivale a conformidad visual. Precisión±2 frames estimada, audio subjetivo
  humano; ahorro no medido. Siguiente:presentar candidato y límite visual al propietario.

## 2026-11-14 — WGC dance-center-autoplay2 (aceptada) y rechazo previo dance-center-autoplay

- Intento 1 (`dance-center-autoplay`, exe `0665a9c3…`): finalizado y **RECHAZADO** (`accepted: false`, `1` stall de `0.27 s` tras `gf 16026`, `1065/10009` pares audio fuera de `100 ms`; `bag2jp_clock_probe.csv` registró pausa real del productor de `369.73 ms` en `f16026->f16032`). Conservado sin recortar.
- Intento 2 (`dance-center-autoplay2`, exe `5258009e…`): grabado bajo backend `wgc` (`require_uncovered: false`, `window_guard` `180` comprobaciones `passed: true`) y **ACEPTADO** (`manifest.json` `accepted: true`, `0` rechazos): `1696` heartbeats (`1` perdido, `jitter p99: 10.61 ms`, `59.942 fps`, `0` stalls), `10145` pares audio (`0` descartes, `44057 Hz`, `residual_p99_ms: 15.66`, `window_max_ms: 6.96`), `producer_clock_copied: true` (`bag2jp_clock_probe.csv` `max 205.134 ms`).
- Inspección FFmpeg (`.agents/skills/ffmpeg-skill` `look.py --tiles 4x3` y `loudness.py --measure-only` sobre `owner.mp4` `-15.2 LUFS` / `-2.0 dBTP`) + lámina `dance-center-autoplay2-sheet.jpg` confirmaron baile centrado y pose final simétrica en `(±520, 0)`. Límites: precisión ±2 fotogramas estimada; calidad subjetiva del audio queda al juicio humano.

## 2026-11-13 — gaso-cam95-autoplay: captura válida, criterios funcionales fallidos

- Finalización en segundo plano completada una vez; no se sondeó ni se relanzó.
  Exe `e68ba69e132cbec5e0a8271072c1788fe97d9b99cbdd415785d8e088a15b6a64`;
  `manifest.json accepted=true`, `_work/recordings/gaso-cam95-autoplay`.
- Captura 191.834s, 1914 latidos, 2 tardíos, jitter p99 13.3ms, 59.940fps y un stall;
  audio 11477 pares/0 descartes, rate44055Hz, offset−101.064115s, residual p99 17.84ms,
  window_max8.83ms. Restauración de settings/cards verificada en el run original.
- `frames --tag gaso-cam95-autoplay --frame 6590 --span 35 --step 1` y revisión
  FFmpeg: 71 frames. Cámara inicial FALLA (8.536–8.8s); no es aceptación visual.
- `events.csv` contradice «sin ataques»: tanque/cue6906 gf7592 y gf9436 (~25.59/56.36s),
  ambas restauraciones posteriores. No tener fixture no demuestra ausencia de ataques.
- Resultado: grabador útil como evidencia temporal, no certificador de gameplay. No
  se solicitó conformidad ni se lanzó otro juego; causa de ambos defectos pendiente.
  Precisión ±2 frames estimada, audio subjetivo no evaluado. Tiempo/ahorro desconocidos.

Skill: `bag2-game-recording` (`D:/Dev/Tools/agent-data/shared/agents/skills/bag2-game-recording/SKILL.md`).

## 20261112-bag2-record-001 — 2026-11-12 — crear y probar el grabador

- Tipo: uso real (creación con autorización del owner).
- Diseño: video = FFmpeg gdigrab de la región cliente de la ventana (H.264 qp 0); el primer fotograma lleva la hora de reloj (`start:` del banner, comprobado: 1794469436.698643 entre 436.574 y 437.760). Audio = volcado propio del juego (`BAG2JP_AUDIO_DUMP=1`, mezcla final 44.1 kHz + `bag2jp_audio_sync.log` fotograma→muestra), no micrófono ni loopback (dshow solo ofrece cámaras). Un sondeo cada 4 ms sella con hora de reloj cada actualización de `bag2jp_frame.txt` (cada 6 fotogramas) y cada línea nueva de `bag2jp_bag1_versions.log`; un ajuste robusto da el reloj fotograma↔segundo.
- Entradas: `tools/test/bag2_record.py` SHA-256 `6b07bc408e551200bd726236671eaade3befb15426e211439314b17cb49768a1` en el ensayo; exe exp-8mb `a9296ddbf5a9de268c297d52f19e7654d95f73c71dd6fed42d9fb58b203d4f57` (P2a, sin cambios).
- Pruebas de host: `py -3.13 -m unittest tools.test.test_bag2_record` → 8 OK, incluido un finalize sintético con un pitido en el fotograma 1120 que debe sonar a 2.002 s en `owner.mp4` y `review.mkv`. Mutación (filtro de audio anulado) → falla con 3.003 ≠ 2.002: la prueba detecta desalineación.
- Ensayo 1 (`rec-smoke-1`, 15 s): funcionó, pero residuo máximo 78 ms. Causa: `tasklist` cada segundo bloqueaba el sondeo hasta 708 ms (saltos de 30–42 fotogramas). Corregido con un handle de proceso no bloqueante y una pasada de descarte de valores atípicos.
- Ensayo 2 (`rec-smoke-2`, 20 s): 200 latidos (= 20 s × 10), residuo máximo 9.0 ms (< 1 fotograma), 59.940 fps, desfase de audio −249.0 s (el juego llevaba ~4 min abierto). La etiqueta `gf 15534` a t=10.000 s coincide con el ajuste (15534.71). Hoja de contacto: imagen real, no negra.
- Límites observados: `bag2_run.ps1 -Audio` agotó 170 s sin volver (el juego quedó en una pantalla de visor con ROUTE/SPEED/CAMERA, no en partida); el ensayo no tuvo eventos del plugin ni un sonido de referencia, así que la alineación audio↔imagen en juego real queda **pendiente** de la primera partida con evento audible. Precisión de etiqueta ±2 fotogramas; la ventana debe estar visible y sin tapar.
- Dictamen: útil para grabar y localizar fotogramas; alineación de audio validada solo en host (sintético).
- Medición: record 20 s + finalize ≈ 30 s de pared; ahorro no medido.
- Siguiente paso: usarlo en la prueba Gas-O CAUGHT y comprobar la alineación con un sonido identificable (cue del ataque) contra su fotograma en el trace.

## 20261112-bag2-record-002 — 2026-11-12 — corrección tras revisión Goldfish y deriva del audio

- Tipo: corrección de bag2-record-001 (no reescribe su conclusión; la matiza).
- Revisión Goldfish (`_work/goldfish/spec-bag2-record.md`, dos revisores en frío): ambos «ok con correcciones». Hallazgos confirmados, ninguno refutado:
  - un ajuste de una sola recta con descarte de atípicos ocultaba pausas en los extremos (reproducido: error de 120 fotogramas con residuo de 2 ms);
  - el desfase de audio no medía la dispersión y podía salir de otra sesión;
  - el audio se copiaba en finalize, no al parar;
  - la cabecera WAV atrasada y `-shortest` recortaban hasta 1 s de video;
  - ffmpeg podía quedar huérfano;
  - faltaban `argtypes`, no se comprobaba la ruta del exe y había `Tail` en modo texto;
  - la documentación afirmaba de más («logs sellados», «±2 frames», «DPI handled»).
- Correcciones:
  - reloj por tramos (`HeartbeatClock`) con descarte de sellos tardíos y lista de pausas;
  - pares de audio limitados al rango grabado;
  - audio copiado al parar;
  - `-ignore_length 1`;
  - relleno finito `apad=whole_dur` + `atrim`, porque `apad` + `-shortest` no terminaba nunca dentro de `filter_complex`;
  - límite `-t`, `try/finally` y BrokenPipe;
  - `argtypes`, ruta del exe con `QueryFullProcessImageNameW` y comprobación de monitor principal;
  - `Tail` binario y latido con mtime;
  - etiquetas `gf` mediante subtítulos ASS (`labels.ass`);
  - `manifest.json` con `accepted`/`rejections`; finalize sale con 5 si se rechaza.
- Hallazgo en vivo (`rec-smoke-3`, 20 s, exe `a9296ddb…3d4f57`): la primera versión corregida rechazó la grabación porque el 2.9 % de los pares se desviaba más de un fotograma, sin ninguna pausa. Causa medida:
  - el volcado escribe trozos desiguales por vblank (693/777/936/534/1230/240), lo que da ±20 ms por par;
  - promedia exactamente 735 muestras por fotograma emulado, es decir unos 44056 Hz frente al reloj de pared a 59.94 fps, una deriva del 0.1 %: 17.5 ms en 20 s y unos 180 ms en 3 min.
- Corrección de la deriva:
  - recta (muestra → segundo de video) con un descarte de líneas rotas (> 100 ms);
  - tasa efectiva redondeada a entero, porque `asetrate` solo acepta enteros;
  - desfase por mediana a esa tasa;
  - el audio se reproduce con `asetrate=<tasa>,aresample=44100`, lo que desplaza el tono un 0.1 % (unos 2 cents).
  - Puertas:
    - tasa a menos de 1 % de 44100;
    - pares descartados ≤ 0.5 %;
    - mediana de residuo por ventana de 1 s ≤ 1 fotograma.
- Pruebas de host (`py -3.13 -m unittest tools.test.test_bag2_record`, test SHA-256 `4412cd12edeb3732e5a98a0b34fde2832ffb40adb7bbe5e6368c1c5df8e1a39c`, script `f07455fcb8076b6ef38d9f48c0dd6c0b11726c8daeb3e9890b86db2fc26a9d0d`): 12 OK. Cubren:
  - sello tardío, pausa cerca del final, latido viejo y audio de otra sesión;
  - volcado en trozos reales;
  - desfase positivo y negativo, y video completo pese a la cabecera atrasada;
  - toma de 20 s con deriva del 0.65 %: pitidos a 1.001 s y 19.019 s, medidos a 1.000998 s y 19.01907 s.
  - Mutaciones detectadas: desfase anulado (falla por 1.0 s) y tasa forzada a 44100 (falla por 129 ms).
- Re-finalize en vivo de `rec-smoke-3`: ACEPTADA.
  - Reloj: 200 latidos, 0 descartados, jitter p99 11.8 ms, 59.940 fps, 0 pausas.
  - Audio: tasa 44057 Hz, 1189 pares, 0 descartados, residuo p99 por par 16.1 ms, ventana máx. 1.4 ms.
  - `owner.mp4` SHA-256 `a931291a69bdc89cc7167a249bd49cbd9545782e4db75f8e7fa115347cdfd186`.
- Documentación corregida: `AGENTS.md` y el SKILL ahora dicen qué se sella realmente, exigen `accepted`, presentan ±2 fotogramas como estimación sin calibrar y limitan lo probado al monitor principal al 125 %.
- Sigue sin validar: la latencia de pantalla (imagen frente a etiqueta) y la alineación con un sonido real del juego, porque el ensayo no tuvo ningún evento audible.
- Dictamen: útil, con puertas que rechazan los fallos que antes pasaban sin aviso.
- Medición: no medido.
- Siguiente paso: calibrar la latencia en la partida Gas-O CAUGHT usando el cue del ataque y su fotograma en el trace.

## 2026-11-12 - CAUGHT retire: grabación completa rechazada

- Comandos: `py -3.13 tools/test/bag2_record.py record --tag gaso-retire-heat-bag1`
  y `finalize --tag gaso-retire-heat-bag1`; exe `EA0C7F16…99F86D`, exp-8mb,
  ventana1920x1080. Audio propio del juego, nunca micrófono/loopback.
- Resultado **rechazado**, manifest accepted=false: pausa244ms tras gf18018,
  567/18469 pares fuera del ajuste, ventana34,44ms. 3079 latidos/4 descartados,
  jitter11,43ms. Archivos originales conservados en `_work/recordings/gaso-retire-heat-bag1/`.
- Contraste: `_work/gaso/review_retire_audio.py` localiza el desfase final y
  ventana de navegación gf1621–1680; terminar antes de la pausa no basta.
  No relajadas las puertas ni cambiado el grabador. Tiempo finalize y ahorro
  no medidos. Uso útil para detectar evidencia no válida, no aceptación del ataque.
- Siguiente: captura explícita combate→primer selector, tag
  `gaso-active-reuse-heat-bag1`, usando `_work/gaso/run_recorded_retire.py`;
  resultado pendiente, no asumir que otra delimitación pasará los controles.

## 2026-11-12 - active-reuse: temporización pasa, contenido inválido por oclusión

- `record/finalize --tag gaso-active-reuse-heat-bag1`, exe `11102F81…25BF1D8`,
  wrapper `_work/gaso/run_recorded_retire.py`; captura gameplay→returned-selector.
  Finalize exit0/manifest accepted=true: 1716 latidos/5 tardíos, jitter12,45ms,
  sin pausas; audio44058Hz,10267 pares/0 descartes, ventana8,24ms.
- **No aceptación de juego:** inspección FFmpeg de ocho tiempos de vídeo muestra
  otra aplicación cubriendo BAG2JP. El grabador valida límites del monitor al
  empezar, no detecta oclusión durante el ensayo; sus puertas temporales no
  certifican contenido visual. Dictamen `_work/gaso/reuse-visual-review.json`.
- Contraste: trace dos golpes en anim1 y retorno13, pero eso no convierte el
  vídeo ajeno en evidencia de BAG2JP. Conservar captura y no entregar como prueba.
  Duración de ensayo301,425s; finalize/manual/ahorro no medidos.
- Siguiente bloqueado: repetir con BAG2JP descubierto sin interferir con la otra
  sesión, o demostrar una captura directa independiente antes de usarla.

## 2026-11-12 - foreground/topmost temporal autorizado para cualquier captura

- Owner: «A todas las ventanas que necesites grabar». Implementación compartida
  `tools/test/recording_window.py`, `RecordingWindow(hwnd,pid)`; no depende de
  título ni ejecutable. `bag2_record.py` lo usa alrededor de FFmpeg, no de toda
  la partida/navegación. No cambia PowerToys ni opciones globales ni simula teclas.
- Guarda identidad/estados originales (incluidos popups propios existentes),
  pide SetWindowPos TOPMOST y SetForegroundWindow. Si Windows deniega activación,
  aborta; no usa AttachThreadInput ni altera foreground lock. Comprueba cada1s
  identidad/foco/topmost/geometría/solapamiento conservador en Z-order; ante
  pérdida detiene captura, restaura y finalize la rechaza aunque pase audio.
  Al terminar restaura foco previo solo si el usuario no eligió otra ventana.
- Fuentes oficiales consultadas con Context7 Win32 API:
  https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos
  y `nf-winuser-setforegroundwindow`; las restricciones de Windows son reales,
  Always on Top no equivale a permiso ilimitado para robar foco.
- RED: stub sin efectos,8 tests/7 fallos de aserción (`window-focus-red.log`).
  Primera pasada verde24 tests (`window-focus-green.log`,4,564s); después se
  endureció la restauración, verificación final pendiente de revisión Goldfish.
- Prueba Win32 real sin juego: `_work/gaso/probe_recording_window.py`, dos ventanas
  Tk propias (verde objetivo/roja competidora). Intento1 falló antes de FFmpeg
  por hash de ejecutable ausente en carpeta de ensayo; intento2 por alias Store
  `sys.executable` no legible. En ambos salió del contexto y cerró solo ventanas
  propias. No borradas evidencias `window-focus-native/` y `-v2/`.
- Intento3 usó GetModuleFileNameW para identificar el ejecutable Python real:
  `_work/gaso/window-focus-native-v3/report.json`:5 checks,guard passed=true,
  topmost y foreground restaurados. Capturó3,184s/H.264/640x420/60fps;
  `visible.png` a1s inspeccionado: ventana verde correcta, no otro juego.
  Capture exit5 esperado (no heartbeat/audio de juego en este ensayo de ventana);
  NO es aceptación de BAG2JP ni un manifest temporal verde inventado.
- Medición: duración de vídeo3,184s; tiempo manual/retrabajo/ahorro no medidos.
  Siguiente: Goldfish del helper/integración, regresión final, luego repetir solo
  la partida pendiente con el mismo exe y calibración sin reconstruir runtime.
- Goldfish de ese checkpoint: **2 revisores, ambos CON HALLAZGOS**
  (`spec-recording-window-focus.md`), confirmados y corregidos:
  - Identidad HWND/PID insuficiente si se recicla HWND dentro del mismo proceso:
    cookie privada UUID con SetPropW/GetPropW, retirada al salir. Una ventana
    recreada no hereda esa cookie. Si UIPI impide marcar el foreground previo,
    no se restaura su foco con una identidad que no se puede demostrar.
  - Popups: restauración en orden propietario→descendiente; se restauran popups
    supervivientes por su identidad propia aunque el objetivo desaparezca.
  - Ventana final sin vigilancia/cancelación: comprobación al final y durante
    cierre de FFmpeg cada100ms; proceso desaparecido/Ctrl+C son captura inválida;
    se mata/espera al hijo antes de liberar el guard incluso con segundo Ctrl+C.
  - Carrera con finalize: session atómica y estados recording/restoring/closed;
    guard pending/passed=false hasta restauración terminada. Finalize rechaza
    estado pendiente y FFmpeg no cerrado limpiamente; ausencia de guard solo
    permanece compatible con grabaciones históricas, no con sesiones nuevas.
  Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Verificación final: `py -3.13 -m unittest tools.test.test_recording_window
  tools.test.test_bag2_record`31 tests/exit0/4,579s (`window-focus-final-verified.log`).
  Pruebas del bucle real con FFmpeg simulado, no solo un mock del bucle entero:
  muerte del proceso, interrupción y cancelación durante shutdown dejan error,
  estado restoring y no pueden aceptarse antes de terminar el guard.
- `_work/gaso/mutate_window_focus.py`:7/7 kills por fallos de aserción (copias
  aisladas, originales nunca sustituidos): sin pin, cookie ignorada,
  popup no restaurado al morir padre, cierre sin vigilancia, hijo abandonado,
  cancelación no invalidada, finalize ignorando guard. Logs `window-mutation-*`.
- Native v4/v5 tras el endurecimiento: Windows negó el foreground. v5 lo dejó
  documentado en `window-focus-native-v5/report.json`: capture_started=false,
  topmost_restored=true, window_cookie_removed=true. Ese rechazo es correcto;
  no se simulan teclas ni se cambia el bloqueo de foco para forzarlo. No afirmar
  éxito visual de esas tomas inexistentes; v3 anterior sigue siendo prueba de
  las llamadas Win32 básicas, no del hash final completo.
- Hashes finales: helper `e3014fbc7950964d…`, grabador `4568d18757d09cec…`,
  test helper `006bc045ce118333…`, test grabador `f31c7b85e17baea8…`.
  Caso de uso común para cualquier grabador: `with RecordingWindow(hwnd,pid)
  as window:` iniciar captura; `window.check()` durante captura/cierre;
  terminar y esperar FFmpeg antes de salir del contexto. No pin de todo el
  escritorio ni de toda una partida. El grabador BAG2 conserva búsqueda por
  ruta del ejecutable solicitado (`--game-dir` configurable, experimental
  predeterminado), no por títulos.
- Prueba de integración en curso: `gaso-pinned-reuse-heat-bag1`, mismo exe11102F81
  y calibración ya revisada; sin rebuild ni copia de runtime. No modelos GPU
  simultáneos. Herramientas locales usadas donde aportan prueba (Win32/FFmpeg),
  no modelos locales para decidir identidades/restauración de ventanas.
- Integración `20261112T172244916529Z-gaso-pinned-reuse-heat-bag1`: falló al
  arrancar la captura por «lost foreground», sin crear vídeo; no aceptada.
  Salió sin dejar proceso BAG2JP, ajustes B41A5FC8/EAAF722E/EE35AB92 restaurados,
  69 saves originales verificados por el harness. No era fallo del ataque.
- Refinamiento acorde a **Always on Top de PowerToys**: foco de teclado no es
  visibilidad. Windows puede negarlo mientras permite una ventana topmost
  descubierta. Se pide foco una sola vez y se registra `focus_acquired`; no se
  exige apropiarse continuamente del teclado. Identidad-cookie, topmost,
  geometría fija y ausencia de solapamientos siguen siendo obligatorios; no se
  tolera grabar una ventana cubierta. Esto sustituye la condición de foco estricto
  de los ensayos anteriores, sin bypass de bloqueo ni teclas simuladas.
- Prueba final Win32 `window-focus-native-v6/report.json`: focus_acquired=false,
 10 checks,guard passed=true,topmost_restored=true,previous_foreground_restored=true.
  Captura3,184s; `visible.png` a1s inspeccionado y muestra la ventana verde correcta.
  Código5 interno sigue siendo esperado por ausencia de reloj/audio de juego en
  este ensayo de herramienta. La aplicación ajena conserva el foco de teclado.
- Fuente final helper `42e6c1d9979731bc…`, grabador `7c783595b1fafbd8…`;
  test helper `d75816b501d09f68…`, test grabador `f31c7b85e17baea8…`.
  Tests31/31 exit0/4,630s (`window-topmost-verified.log`), mutaciones7/7 exit0
  (`window-topmost-mutations.log`). Triaje durable Goldfish en
  `_work/goldfish/recording-window-focus-verdict.json` (no nueva aceptación del owner).
  Ensayo real nuevo en curso: `gaso-topmost-reuse-heat-bag1`, mismo runtime/calibración.
- **Ensayo real `gaso-topmost-reuse-heat-bag1` completado y ACEPTADO**:
  `py -3.13 tools/test/bag2_record.py finalize --tag gaso-topmost-reuse-heat-bag1`
  → `ACCEPTED`, exit0 (`_work/gaso/topmost-finalize.log`). `window_guard`
  (`session.json`) `passed=true, checks=157, focus_acquired=false, pending=false,
  error=null, restore_error=null`, `recording_state=closed`,
  `capture_error` ausente. Es decir, el guard genérico funcionó de extremo a
  extremo **en una partida real**: mantuvo la ventana seleccionada al frente sin
  foco de teclado, no detectó oclusión/movimiento y restauró el estado.
- Owner solicitó (2026-11-12) que la protección sirva para «todas las ventanas
  que necesites grabar»; el helper es HWND/PID explícito y el grabador BAG2 lo
  usa alrededor de FFmpeg. Confirmado que no tocó ventanas no seleccionadas y que
  dejó `BAG2JP_processes=0` al terminar.
- Medición de esta sesión de grabación: `elapsed_seconds` del run 278,778 s
  (incluye navegación, calibración de menús y captura de la partida). Ahorro/tiempo
  manual no medido; no se afirma ninguna cifra no instrumentada.

## 2026-11-13 - caught-tank-liquid: tomas del interior translúcido

- Propósito: validar en partida el nuevo render del tanque (cristal, burbujas, color).
- Comandos: `_work/gaso/run_clean_trace_session.py --action probe --temporary-controls --tag gaso-liquid{2..6}-calibration`,
  `accept_versus_calibration.py`, `_work/gaso/run_recorded_retire.py --tag gaso-liquid{2,3,4,5,5b,6}-heat-bag1 ... --stage GasOBAG1`,
  `tools/test/bag2_record.py finalize --tag <tag>`.
- Resultados: liquid2, liquid3, liquid5b y liquid6 ACCEPTED; liquid4 REJECTED (jitter p99 29,6 ms, audio 43485 Hz,
  9099 pares fuera); liquid5 REJECTED (1 parón, 2158 pares >100 ms). Repetir la misma build (5b) bastó; causa
  probable carga externa, no medida. Toma final `gaso-liquid6-heat-bag1`: 1704 latidos, 0 parones, 0 pares
  descartados, jitter p99 12,8 ms, residual p99 16,9 ms.
- Validación independiente: revisión de fotogramas (ffmpeg-skill) y mediana de color frente a BAG1.
- Resultado: útil; el guard de rechazo evitó usar dos tomas defectuosas. Cada ciclo build+calibración+toma
  ~8-10 min medidos por los logs (calibración ~90 s, toma ~297 s). Ahorro no medido.

## 2026-11-13 - liquid7/7b/7c: tanque más alto y burbujas tenues

- Propósito: comparar escala24/26 y anillos68/0x3c3430/80% con BAG1.
  Runtime exp-8mb SHAca4a31c69dea1359b525a04bd40d70381bb8335897af53f607f514173915cfb6;
  región JP. Helper existente `run_recorded_retire.py` y `bag2_record.py` sin cambios.
- Comando: `py -3.13 _work/gaso/run_recorded_retire.py --action run --tag
  gaso-liquid7{,b,c}-heat-bag1 --audio-dump --temporary-controls --p1-character
  Gas-O --p1-version BAG1 --p1-costume A --p2-character Heat --p2-version BAG1
  --p2-costume A --stage GasOBAG1 --finish`; después `bag2_record.py finalize
  --tag <tag>`. Calibración previa20261113T033425778903Z revisada y aceptada.
- Resultados preservados:7 REJECTED (audio419 pares, ventana98ms,1 parón);
  7b REJECTED (invalid window Z order al cerrar y FFmpeg sin cierre limpio);
  7c ACCEPTED1707 latidos/0 descartados/0 parones, jitter p9912,1ms,
  audio residual p9915,94ms/ventana7,88ms. PowerShell falló al resumir7b con
  Substring sobre ErrorRecord; se leyó el manifest, no se reinterpretó como éxito.
- Contraste: revisión visual de onset/cut mediante hojas FFmpeg: proporciones
  más próximas, corte limpio, burbujas aún ovaladas y borde más definido que
  BAG1. La aceptación del manifest certifica captura, no fidelidad ni owner.
- Resultado: útil para rechazar dos capturas y conservar una válida. Primera
  ejecución297,087s; tiempo total/retrabajo/ahorro no medidos. En la continuación
  de diagnóstico no se ejecutó partida nueva; próxima corrección primero host.

## 2026-11-13 - bubble-aspect: toma16:9 aceptada,4:3 rechazada

- Propósito: verificar burbujas y proporciones tras compensación dinámica,
  autorización del owner «continua» a pregunta explícita. JP/exp-8mb752e21f0…,
  vídeo/audio exactos del mismo proceso. Comando ya verificado:
  `py -3.13 _work/gaso/run_recorded_retire.py --action run --tag
  gaso-bubble-aspect-heat-bag1 --audio-dump --temporary-controls --p1-character
  Gas-O --p1-version BAG1 --p1-costume A --p2-character Heat --p2-version BAG1
  --p2-costume A --stage GasOBAG1 --finish`; luego finalize --tag. Guard0 fuente.
- 16:9 ACCEPTED1705latidos/1late/1stall68ms trasgf12012, audio0 descartados,
  residual16,31ms/ventana6,72ms. SHA review24efff99…/owner837e4190… en manifest.
  No falsear como captura sin pausas. Fuera de ataques, el parón no invalidó gates.
- Nativo4:3 wrapper `run_recorded_native43.py`, mismos args y tags
  gaso-bubble-aspect-native43{,b}-heat-bag1; deshabilita temporalmente feature
  widescreen dentro de IsolatedFiles, sin tocar permanentemente settings/cards.
  REJECTED:2557 pares/ventana102,66ms/parón322ms;1129 pares/parones337+43ms.
  Gates respetados, ambas tomas preservadas; causa de pausas desconocida.
- Revisión independiente: FFmpeg/frames, dos cortes limpios, selector en170s.
  Borde aún más nítido que BAG1; no hay aceptación4:3 ni conformidad humana.
  5 archivos protegidos iguales a predeploy y hashes de saves originales
  verificados por harness en3runs. Calibración nueva065139538691Z aceptada;
  064802635528Z fue del exe viejo tras deploy bloqueado, no aceptada/reutilizada.
- Resultado: útil, aceptación parcial16:9. Detalles/tiempos de ejecución en
  versus-runs/*gaso-bubble-aspect*/result.json; manual/ahorro no medidos.
  Próximo: conformidad visual16:9;4:3 requiere investigar captura, no relajar gates.

## 2026-11-13 - liquid-additive: dos tomas rechazadas por parón preexistente

- Propósito: validar el líquido aditivo (exe 7dfebd76) en exp-8mb con permiso
  del owner. Mismo comando `run_recorded_retire.py` (Gas-O/Heat BAG1 A,
  GasOBAG1, --finish), tags gaso-liquid-additive{,-b}-heat-bag1, y luego finalize.
- Resultado: REJECTED las dos. 989/1169 pares descartados; parones de 301ms
  (gf7992) y 253ms (gf16026). Gates sin relajar.
- Investigación: el heartbeat muestra un hueco en tiempo real con los fotogramas
  del trace continuos. Las capturas del arnés no coinciden con los parones.
  Manifests desde liquid4: parones ≥200ms en ~7968-7998 y ~12006-12012 con
  varios exes. Causa no confirmada; la hipótesis es el seek FLAC de b1m_filter.
- Resultado útil: descarta el cambio como causa y acota los puntos del parón.
  Tiempo y ahorro no medidos. Siguiente: diagnóstico del parón o una toma nueva,
  según decida el owner.

## 2026-11-13 rival hold: diagnóstico rechazado y candidato aceptado

- Exe23015cb8: `run_recorded_retire.py ... --tag gaso-slide-diag-heat-bag1
  --watch-extra <14 campos> --finish --audio-dump ...`, finalize5, RECHAZADO:
  jitter p99 24,4ms y ventana audio64ms. No cuenta como validación; watch RAM
  acota deriva f7593..8008. Error inicial de alineación songclock/global f
  corregido en `heat-table-f.txt`. No se relajan gates.
- Exe5ab1082e: misma ruta segura taggaso-caught-hold-heat-bag1, 16 extras/32
  watches, finalize0/manifest accepted=true. 1706 latidos,3 tardíos,p99 14ms,
  1 stall42ms, cero pares audio descartados. Eventos/fotogramas revisados: spawn
  f7244/7448, corte f7383 y salida f7664/7678. Selector170s/restauración145 saves.
- Resultado útil parcial: deriva acumulativa eliminada, raíz estabilizada en
  X503/505 tras entrada513. No inmovilidad exacta ni aprobación del owner.
  Evidencia `_work/gaso/slide/hold-runtime-summary.json` y cinco hojas de frames.
  Tiempo/ahorro no medidos; latencia visual aún sin calibrar.

## 2026-11-13 clamp sin pin: episodios de captura

- Wrapper seguro taggaso-clamp-last-heat-bag1,16extras/32watches,exe e165817c.
  Finalize0/accepted=true:1706latidos/1tardío/p99 13,4ms/0stalls/0pares audio
  descartados. Sin cambios a gates. Watch: raíz511/100 y luego507/103 tras
  re-hit; no oscilación periódica, sí salto entre golpes. Primer helper confundió
  entrada explícita y bucle; reporte separa episodios y conserva rangos completos.
- Cinco secuencias17frames revisadas, slot90/tanque fuera~10,006s/selector170s.
  Ajustes/149saves restaurados,5hashes iguales. Evidencia en `_work/gaso/slide/`
  y `_work/recordings/gaso-clamp-last-heat-bag1`. Útil parcial, no inmovilidad
  exacta ni conformidad. Tiempo/ahorro desconocidos, latencia sin calibrar.

## 2026-11-13 re-hit modo0 (tres corridas)

- `bag2_record.py record` lanzado al inicio de la corrida: (1) RECHAZADA, el
  harness cerró el juego antes del STOP (`capture window identity changed`);
  (2) RECHAZADA a ~94s por orden Z durante la navegación de menús.
- Corrección: `_work/gaso/slide/stop_on_selector.ps1` inicia el grabador 15s
  tras `stage-selected.png` y crea STOP al aparecer `returned-selector.png`.
  (3) `gaso-rehit-mode0-heat-bag1-r3` ACEPTADA: 1595 latidos, 0 parones, 0 pares
  descartados, p99 12,4ms. `frames --frame 7430/7645` útiles para la revisión.
- Resultado: útil; el procedimiento con watcher es reutilizable. Tiempo de
  las dos tomas fallidas ~10 min de partida perdidos. Próximo: considerar
  integrar el arranque/STOP en versus_session si se repite.
## 2026-11-13 - Toma combinada A-E/F (`gaso-combined-ae-f` y `f2`)

- Propósito: validar en juego el build combinado A-E (`exe 3519b5ad`, payload `c2129468`)
  con `GASO_CAUGHT_CLIP_PUBLISHED=1` experimental.
- Comandos: `_work/gaso/slide/stop_on_selector.ps1 -Tag <tag> -StartDelaySeconds 2 -TimeoutSeconds 600`
  + `versus_session.py --action run --tag <tag> --p1-character Gas-O --p1-version BAG1 --p1-costume A
  --p2-character Heat --p2-version BAG1 --p2-costume A --stage GasOBAG1 --temporary-controls
  --audio-dump --finish --finish-timeout 420 --watch-extra ...` con `BAG2JP_TEST_GASO_ATTACK='1'`,
  seguido de `py -3.13 tools/test/bag2_record.py finalize --tag <tag>` y `frames --tag <tag>`.
- Corrida 1 (`gaso-combined-ae-f`, 303.655 s): RECHAZADA por `finalize` (salida 1) debido a
  1 stall de 0.202 s en `gf=16008` que desplazó los pares posteriores (`residual_p99_ms=158.85`,
  `window_max_ms=158.68`, `rate_hz=44040`). Se conservó solo para diagnóstico.
- Corrida 2 (`gaso-combined-ae-f2`, 302.383 s, `restoration.verified: true`, 150 saves):
  **ACCEPTED** (salida 0): 1923 latidos (`gf=6150..17682`, 5 tardíos, jitter p99 14.72 ms,
  59.944 fps, 1 stall menor de 0.125 s tras `gf=16014`), `window_guard.passed: true` (202 checks),
  audio 44056 Hz / 11515 pares / 8 descartados / `residual_p99_ms=17.07 ms` / `window_max_ms=12.6 ms`.
- Contraste independiente: `bag2_report.py` (`cues phase 0: 0x6906x2 0x690ax3`, Fever 1, atexit),
  `bag2jp_watch.log` (B1ST, niveles 0->1->2, ventilador 0->0x80->0x200) y hojas `frames`.
- Resultado: útil; la puerta rechazó una corrida con deriva de 200 ms y aceptó la repetición
  sincronizada. Latencia de pantalla (±2 fotogramas estimados) sin calibrar y calidad subjetiva
  de audio pendiente del propietario. Tiempo manual/ahorro no medidos.

## 2026-11-13 - Toma scale32+HUD (`gaso-scale32-hud-autoplay`)

- Propósito: validar escala de mundo del escenario (stage197 `b663417f`), etiqueta GAS-O y
  partida autoplay sin ataques (exe `c391f357`, payload `847058c4`), sin fixture de ataque.
- Comandos: calibración `versus_session.py --action probe --temporary-controls --tag
  gaso-scale32-hud-calibration` + `accept_versus_calibration.py --run ...`; watcher
  `stop_on_selector.ps1 -Tag gaso-scale32-hud-autoplay -StartDelaySeconds 2 -TimeoutSeconds 1200`;
  `versus_session.py --action run ... --stage GasOBAG1 --temporary-controls --audio-dump --finish
  --finish-timeout 420`; `bag2_record.py finalize --tag gaso-scale32-hud-autoplay`.
- Resultado de captura: **ACCEPTED** (salida 0), 1954 latidos `gf=6366..18084`, 4 tardíos,
  jitter p99 14.84 ms, stalls 0.135 s tras gf11166 y 0.073 s tras gf15006; restauración
  verificada (150 saves).
- Revisión: sin ataques PASA (0 cues tanque, 0 `request 202`); intro PASA visualmente con
  reserva; etiqueta HUD FALLA (P1 sin etiqueta). La grabación permitió localizar un fallo
  que los tests host no veían (sitio de instrucción del exe principal no optado).
- Resultado: útil. Una primera ejecución falló antes de jugar por calibración caducada
  (catálogo ligado al hash del exe): hubo que recalibrar. Tiempo manual no medido.

## 2026-11-14 - Toma 4 aceptada (`gaso-latch-site-autoplay4`)
- Tomas 1-3 rechazadas (colocación de audio por pausas de host de 0.3 s y `invalid window Z order`);
  causa: el juego del propietario "Watcher of Realms" en primer plano (diagnóstico
  `_work/gaso/slide/zorder_log.py`). Tras cerrarlo, toma 4 aceptada: 1916 latidos, 0 pares
  descartados, residuo p99 17.97 ms.
- Revisión: etiqueta GAS-O PASA, sin ataques PASA, intro PASA con reserva; deriva lateral de
  bailarines BAG1 observada (`_work/gaso/drift/drift-sheet.jpg`).
- Resultado: útil; lección: revisar aplicaciones en primer plano antes de grabar.

## 20261114-bag2-record-leash-release-review — 2026-11-14 UTC — radio BAG1 y liberación nativa
- Tipo: uso real de captura previa/finalización; no nueva partida. Python3.13, herramienta canónica `tools/test/bag2_record.py`.
- Comando: `py -3.13 tools/test/bag2_record.py finalize --tag bag1-leash-autoplay`, exit1. Watcher terminó exit0; run300.244s, restauración verificada150 saves/configs.
- Entrada exe `167688927edddccc45749b46c9259b94e4601e092756307d9d7aa36d4c4594e5`; salida `_work/recordings/bag1-leash-autoplay/manifest.json` SHA-256 `9fbbd50ab5912e588de2871a45901c60da266ff31f5daad1a4019d8626246bce`.
- Resultado RECHAZADO: audio ventana1s desviada17.04ms (>1frame), 12pares descartados; pausa0.125s. Guardia de ventana válida, pero accepted=false prevalece. Sin bypass ni segunda finalización.
- Contraste: `_work/gaso/drift/leash-watch-summary.json` `25fef92d1a22c83441cdefe5386ed63cdb8226d9e6fa544790d54d06f440b49f` demuestra valores de RAM, NO raíz/posición visual. Manifest conserva hashes de raw/review/owner/events.
- Dictamen: útil para rechazar evidencia no admisible, no validación del ajuste. No nueva captura/`bag2_shots`: falta autorización para otra partida.
- Medición: run300.244s; finalización/preparación/revisión no medidas; ahorro no medido.
- Siguiente: nueva toma autorizada con candidato corregido; conservar rechazo y no pedir conformidad visual sin evidencia válida.

## 20261114-bag2-record-release-accepted — 2026-11-14 UTC — toma bag1-release-autoplay aceptada
- Tipo: uso real de captura y finalización; Python3.13, herramienta canónica `tools/test/bag2_record.py`, skill `bag2-game-recording`.
- Comandos: watcher `_work/gaso/slide/stop_on_selector.ps1 -Tag bag1-release-autoplay -StartDelaySeconds 2`;
  `finalize --tag bag1-release-autoplay` exit0; `frames --tag bag1-release-autoplay --frame 15681 --span 12 --step 2`
  y `--frame 6560 --span 10 --step 2`.
- Entrada: runtime `3b43cff82d073ce2c7a29ecc377520c886e3d5d84ad258e2967bfc7427d9c89f`; run
  `_work/versus-runs/20261114T060817268486Z-bag1-release-autoplay` (301.407 s, restauración 150 saves verificada).
- Salida: `_work/recordings/bag1-release-autoplay/manifest.json` SHA-256 `dbe17f12…`, `raw.mkv` SHA-256 `94204911…`.
- Resultado ACEPTADO: `accepted=true`, 0 rechazos, 1930 heartbeats (1 perdido), jitter p99 12.8 ms,
  59.939 fps, 0 stalls, audio residual p99 15.74 ms y ventana máxima 9.51 ms.
- Contraste: 24 PNG extraídos alrededor de gf15681 (liberación nativa) y gf6560 (intro) revisados
  visualmente; eventos `events.json` mapean gf6580 a 8.446 s. La aceptación del grabador no otorga
  aceptación visual por sí sola; la revisión de separación/liberación/fin/selector fue propia.
- Dictamen: útil y suficiente como puerta de evidencia; sin bypass, sin repetición para eludir gates.
- Medición: partida 301.407 s; finalización y extracción no medidas; ahorro no medido.
- Límites: ±2 fotogramas por latencia de pantalla sin calibrar; audio subjetivo requiere escucha humana.
- Siguiente: pedir solo conformidad del owner; no nueva toma sin autorización y no commit.

## 20261114-bag2-record-center-calibration — 2026-11-14 UTC — calibración del recentrado
- Tipo: uso real autorizado; Python3.13 y `tools/test/bag2_record.py`.
- Comandos: wrapper `_work/gaso/drift/end-center/run_recorded_candidate.py --action probe --tag bag1-center-calibration --temporary-controls --audio-dump`; `finalize --tag bag1-center-calibration`, exit0.
- Entrada: runtime `893833b178d9bf96183bfc398a35eb1ac7d429ab2046ef2fcebea8ff9e1cda19`, JP;
  run `_work/versus-runs/20261114T072555505757Z-bag1-center-calibration`.
- Resultado: manifest `accepted=true`, 597 heartbeats, nueve tardíos/perdidos, un stall60ms,
  jitter p99 11.6ms, 59.936fps, audio residual p99 15.25ms/ventana máxima2.34ms.
- Evidencia: `_work/recordings/bag1-center-calibration/manifest.json`; hashes de salidas en manifiesto.
- Contraste: video y diez capturas revisados; ocho transiciones del catálogo correctas y aceptadas;
  restauración de 150 saves verificada. No prueba recentrado en partida.
- Dictamen: útil para la puerta de calibración; sin bypass. Ejecución110.902s;
  finalización/revisión y ahorro no medidos. Precisión visual ±2frames estimada; audio subjetivo humano.
- Siguiente: esperar finalización de la única partida autorizada `bag1-center-autoplay`.

## 20261114-bag2-record-center-rejected — 2026-11-14 UTC — partida y audio discontinuo en reloj real
- Tipo: uso real autorizado; mismo runtime893833b1 JP; wrapper `run_recorded_candidate.py`
  `--action run --tag bag1-center-autoplay --temporary-controls --audio-dump` Gas-O/Heat BAG1A,
  GasOBAG1, `--finish --finish-timeout 420`, watches de homes/radios/controladores.
- Partida304.363s completada, configuraciones y150saves restaurados/verificados; run
  `_work/versus-runs/20261114T072915522621Z-bag1-center-autoplay`.
- Comando `py -3.13 tools/test/bag2_record.py finalize --tag bag1-center-autoplay` ejecutado una vez:
  exit1, `accepted=false`,4213/10245pares fuera100ms, ventana17.92ms;1710heartbeats,
  jitterp9915.42ms/59.943fps y stall0.408s trasgf16008. Ventana guardpassed/FFmpegexit0
  no compensan el rechazo de audio.
- Evidencia: manifiesto `_work/recordings/bag1-center-autoplay/manifest.json`, syncSHA
  `ab6ca73c0f12543fafc4c8c29661b8c77df5a0d2ed2f97a34fb43040cca7fadd`, rawSHA
  `6dee18d2b53c72113ac49570449409b34bd07a9e6d5db1ac551d80a355d9ac2a`.
- Contraste independiente: contador audio/frame continuo, offset wall/frame salta0.429s;
  reporte `_work/gaso/drift/end-center/rejected-capture-diagnostic.json`.
- Dictamen: útil como puerta de rechazo; causa del stall no establecida. No validación
  visual ni bypass/recorte/re-finalización. Diagnóstico/finalización/ahorro no medidos.
- Siguiente: pedir permiso de nueva toma; no repetir sin autorización, no commit/snapshot.

## 20261114-bag2-record-center-retry-rejected — 2026-11-14 UTC — repetición autorizada
- Tipo: uso real autorizado por «Si autorizo continua»; mismo runtime JP
  `893833b178d9bf96183bfc398a35eb1ac7d429ab2046ef2fcebea8ff9e1cda19`, sin ataques.
- Comando: `py -3.13 _work/gaso/drift/end-center/run_recorded_candidate.py --action run --tag bag1-center-autoplay-r2 --temporary-controls --audio-dump --p1-character Gas-O --p1-version BAG1 --p1-costume A --p2-character Heat --p2-version BAG1 --p2-costume A --stage GasOBAG1 --finish --finish-timeout 420 --watch-extra 8005F848:4,8005F858:4,8005F8E0:4,8005F8F0:4,8005F820:4,8005F8B8:4,8005F82C:4,8005F8C4:4`.
- Resultado: partida304.098s, restauración de150saves/configuraciones verificada; run
  `_work/versus-runs/20261114T075559301619Z-bag1-center-autoplay-r2`.
- `py -3.13 tools/test/bag2_record.py finalize --tag bag1-center-autoplay-r2` una vez:
  exit1/accepted=false;2719/10023pares audio fuera100ms, residualp9917.09ms,
  ventana7.74ms;1677heartbeats/6tardíos,59.945fps,jitterp9915.43ms,stall0.343s trasgf16014.
- Evidencia: `_work/recordings/bag1-center-autoplay-r2/manifest.json`, syncSHA
  `522a8179281bfc65f0e446bd260e8ec3925a248150470695fe7c86693b1db107`, rawSHA
  `72842f5e5abb5d06e7b668a3b33619fe9935f8f043406ba810e0d4f383a27884`.
- Contraste independiente: medianas wall/frame antes/después del stall difieren0.336s;
  sin saltos de muestras>2205 en frames consecutivos; hashes estable/experimental y
  restauración en `_work/gaso/drift/end-center/retry-rejected-diagnostic.json`.
- Dictamen: útil como puerta de rechazo; causa concreta sin establecer. Sin inspección
  visual para aceptación, bypass, reparación, recorte ni nueva finalización/partida.
  No se repitió FFmpeg visual sobre evidencia no aceptada. Finalización/revisión/ahorro no medidos.
- Siguiente: diagnosticar discontinuidad con ambas tomas antes de otra prueba autorizada.

## 20261114-bag2-record-clock-replay — 2026-11-14 UTC — detector y relojes
- Tipo: diagnóstico interno de solo lectura; no nueva captura ni finalización.
- Comando: `py -3.13 _work/gaso/drift/end-center/replay_capture_clock.py`.
  Usa `HeartbeatClock`, `parse_sync_log`, `audio_placement` y `MAX_AUDIO_DROPPED`
  del recorder actual; entradas calibración y ambas tomas JP893833b1 ya registradas arriba.
- Resultado: conteos exactos0/3553,4213/10245 y2719/10023; control sintético sin salto pasa,
  con0.343/0.408s de salto wall y muestras continuas falla la puerta original.
  Se conservan hashes sync, latidos, fases nativas y lecturas independientes en
  `_work/gaso/drift/end-center/capture-clock-replay.json`.
- Contraste: el productor `bag2jp_anim_trace.c` registra frame/muestras sin walltime;
  `HeartbeatClock` conserva el salto wall y el ajuste de audio es único/afín.
  r2 incluye otra lectura de proceso con el mismogf16014 dentro del hueco. Los saltos
  ocurren después de fase4, fuera de la elegibilidad del recentrado. No hay timestamp
  monotónico del productor que discrimine pausa real frente a salto del reloj compartido.
- Intento inicial: faltaba archivo de muestras en calibración; diagnóstico falló antes
  de producir reporte. Se hizo opcional solo ese input ajeno al detector; replay final pasa.
- Dictamen: útil para confirmar mecanismo de rechazo, inconcluso sobre origen del stall.
  No corrupción PCM demostrada, aceptación visual, reparación, bypass ni partida nueva.
  Tiempo de ejecución/retrabajo/ahorro no medido. Siguiente: contrato monotónico host.

## 20261114-bag2-record-clock-probe-host — 2026-11-14 UTC — diagnóstico monotónico adicional
- Tipo: implementación y ensayo host; no grabación, despliegue ni nueva finalización.
- Entradas: recorder SHA-256 `7df2fcf10bb50650ca222aac327180915bed8963f7829dcc7543ea45fbcf57a5`;
  productor C `7d336bb51dfe402719ec5f205b8408964a6e3ec8156a95277c017eb1bea98c34`.
  Contrato SDL3 `SDL_GetPerformanceCounter/Frequency`: deltas/frecuencia, épocas opacas.
  Docs oficiales consultadas por Context7: `https://wiki.libsdl.org/SDL3/SDL_GetPerformanceCounter`
  y `https://wiki.libsdl.org/SDL3/SDL_GetPerformanceFrequency`.
- Comando host: `py -3.13 -m unittest -v tools.test.test_audio_clock_probe tools.test.test_bag2_record tools.test.test_anim_trace_samples tools.test.test_recording_window`:
  39 tests PASS10.159s. Fixture real de callbacks C conserva PCM/sync de dos columnas y
  emite pares frame/muestras/counter/frequency; fixture del loop real conserva heartbeat
  y registra brackets monotónico/civil, incluyendo frame repetido y ausente.
- RED→GREEN: al inicio faltaban ambos CSV; luego la revisión confirmó que el filtro por
  mtime civil descartaba evidencia tras retroceso y que un fallo del CSV abortaba la captura.
  Pruebas reprodujeron ambos antes de corregir. Ahora open/header/write/flush/close/copy
  diagnósticos son opcionales con advertencia; el archivo ambiguo se retiene con identidad
  inicial/final, no se declara pertenencia a sesión por copiarlo. Fallos iniciales de mocks
  de reloj/logging se aislaron en el fixture; no se relajaron aserciones de compatibilidad.
- `py -3.13 _work/gaso/drift/end-center/check_clock_probe_mutations.py`: dos baselines PASS,
  seis mutantes KILLED_ASSERTION. Fuentes copiadas; reporte `clock-probe-mutations.json`
  conserva hashes, comandos, salidas y tiempos. No cuentan fallos de compilación como kill.
- `py -3.13 _work/gaso/drift/end-center/check_clock_probe_compile.py`: C completo con comando
  real Windows/SDL3 derivado de Ninja, syntax-only PASS2.568s; sin enlace ni staging.
- Dos revisores Goldfish CON HALLAZGOS; triaje y correcciones probadas en
  `_work/goldfish/capture-clock-probe-verdict.json` y nota canónica `notes/gaso-import.md`.
  Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Dictamen: útil para verificar contrato diagnóstico/compatibilidad y fallos host. No prueba
  coherencia concurrente del contador heredado, coste de flush, efecto vivo ni origen del stall.
  Las tomas rechazadas siguen rechazadas; puertas sin cambios. Preparación/retrabajo/ahorro
  no medidos. Siguiente: compile/link con staging respaldado; juego requiere autorización.

## 20261114-bag2-record-clock-probe-build — 2026-11-14 UTC — staging y enlace de instrumentación
- Tipo: staging con respaldo y compile/link en árbol de compilación; sin despliegue, sin partida, sin commit, sin snapshot.
- Entradas: productor C `7d336bb51dfe402719ec5f205b8408964a6e3ec8156a95277c017eb1bea98c34`; recorder host (sin compilación) `7df2fcf10bb50650ca222aac327180915bed8963f7829dcc7543ea45fbcf57a5`.
- Comando: `py -3.13 tools/workflow/bag2_workflow.py build --tag clock-probe-staging` (preflight + build, dos jobs implícitos).
- Respaldo previo: `_work/gaso/drift/end-center/staging-backup/20261114T084258Z/bag2jp_anim_trace.c` (sha previo `caf3e7fff5dfc01dce68b9aaf9ffb936220569700176c9a96996ce4404976a91`).
- Staging: `mods-src/bag2jp.debug.anim-trace/bag2jp_anim_trace.c` → build `src/bag2jp_anim_trace.c`, `match: true` (sha `7d336bb5…`). Informe `staging-report.json`.
- Resultado: preflight passed (sources matching 47; `sources.different` solo `bag2jp_gaso_caught.c`, ajeno); build `returncode 0`, `[5/5] Linking CXX executable BAG2JP.exe`, 33.144s; solo advertencia `-Wa,-mbig-obj` no usada. Log: `_work/workflow/20261114T084307508491Z-clock-probe-staging/build.log`.
- Dictamen: fuente vinculada en build tree (`linked=true`), no desplegado (`deployed=false`), no probado en juego (`live_validated=false`). Puertas de aceptación sin cambios; grabaciones previas siguen rechazadas. Despliegue y partida diagnóstica requieren autorización del owner.

## 20261114-bag2-record-clock-probe-autoplay — 2026-11-14 UTC — sonda viva en juego (gdigrab)
- Tipo: prueba grabada autorizada en experimental `2135d5eb6ef70755c2272c32057ad2c58bf3e2cf47c5aca45db142f8be59a780` (`_work/versus-runs/20261114T100637319588Z-clock-probe-autoplay`, 295.946 s); 150 saves/configs restaurados.
- Resultado: **RECHAZADA** (`accepted: false`): `1874/7595` pares de audio > 100 ms, ventana 1 s `119 ms`, y `capture: invalid window Z order` a ~127.5 s (`stalls: [{after_frame: 12006, wall: 1794650999.355674, seconds: 0.292}]`).
- Discriminación (`_work/gaso/drift/end-center/clock-probe-autoplay-analysis.json`): `clock_observations.csv` mostró `wall_minus_mono_rel_ms` dentro de `[-0.0015, +0.2891] ms` (sin salto del reloj civil), mientras `bag2jp_clock_probe.csv` midió una pausa real del productor de `393.01 ms` entre `gf 12006` y `12012` (`4409` muestras ≈ 100 ms) en `mode2 phase 1/3/3 fever0`. Queda descartado un salto del reloj del sistema y un efecto del recentrado/fever en ese hueco.

## 20261114-bag2-record-wgc-integration — 2026-11-14 UTC — integración WGC (gfxcapture) y Bloque 1 en juego
- Tipo: integración de backend `wgc` (`D:\Dev\Tools\ffmpeg-wgc\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe`), pruebas host, E2E sintético ocluso y partida grabada en juego (`wgc-center-autoplay`).
- Cambios: `tools/test/bag2_record.py` (`3f3f9ebc…`), `tools/test/recording_window.py` (`27fe3c09…`), `tools/test/test_bag2_record.py` (`7a991287…`), `tools/test/test_recording_window.py` (`3324eede…`). Puertas de alineación y `gdigrab` sin cambios.
- Host y Goldfish: `py -3.13 -m unittest -v tools.test.test_recording_window tools.test.test_bag2_record tools.test.test_audio_clock_probe tools.test.test_anim_trace_samples` → 45 tests PASS `7.162 s`; E2E sintético ocluso `accepted: true` (`_work/gaso/drift/end-center/wgc-e2e-smoke/`); dos revisores Goldfish `SIN HALLAZGOS BLOQUEANTES` (`_work/goldfish/wgc-capture-integration-verdict.json`). Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Partida real Bloque 1 (`_work/versus-runs/20261114T104433736313Z-wgc-center-autoplay`, 299.291 s, 150 saves/configs restaurados): `finalize --tag wgc-center-autoplay` **ACEPTADA** (exit 0, `accepted: true`, 0 rechazos): `1675` heartbeats (`0` perdidos), `jitter p99: 10.9 ms`, `59.942 fps`, `0` stalls, `10011` pares de audio (`0` descartes, `44057 Hz`, residual p99 `15.47 ms`, ventana `6.34 ms`), `window_guard` (`checks: 175`, `require_uncovered: false`, `passed: true`), `bag2jp_clock_probe.csv` max `112.127 ms` (sin pausas), `loudness.py` `-15.3 LUFS` / `-1.1 dBTP`.
- Dictamen: WGC + relojes verificados en juego real sobre `BAG2JP.exe`; centrado final, radio `318`, liberación `0x7FFFFFFF`, solo fever P2 y vuelta al selector revisados. Tiempo/ahorro no medidos. Siguiente: conformidad visual del owner y Bloque 2 (ataques/`CAUGHT`/dueto) con autorización.

## 20261114-bag2-record-clock-probe-live — 2026-11-14 UTC — captura real en exp y causa del stall
- Tipo: despliegue EXE-only autorizado («Continua») en `BAG2JP-exp-8mb`, calibración y una partida grabada sin ataques (`bag2_record.py` con `gdigrab`), más re-establecimiento de Ghidra MCP.
- Despliegue: `deploy_verified_exe.py --tag clock-probe --preserve-canonical-feature-manifest`: `893833b1…` → `2135d5eb6ef70755c2272c32057ad2c58bf3e2cf47c5aca45db142f8be59a780`, respaldo en `_work/gaso/deployment-backup-clock-probe/report.json`; estable `5612f03a…` intacto.
- Calibración `clock-probe-calibration` (`20261114T095200987521Z-clock-probe-calibration`, 106.143 s): 150 saves/configs restaurados; catálogo visualmente revisado y ligado (`reviewed_catalog_sha256: 790f91c6…`). El video de calibración fue **RECHAZADO** por `heartbeat jitter p99 22.7 ms > 1 frame` (audio pasó con 0 descartes).
- Partida `clock-probe-autoplay` (`20261114T100637319588Z-clock-probe-autoplay`, 295.946 s): 150 saves/configs restaurados; grabación **RECHAZADA** por `1874/7595` pares de audio >100 ms, ventana 1 s de `119 ms` y `capture: invalid window Z order` a los ~127.5 s (`stalls: [{after_frame: 12006, seconds: 0.292}]`).
- Análisis (`analyze_clock_probe_autoplay.py` → `_work/gaso/drift/end-center/clock-probe-autoplay-analysis.json`): `wall_minus_mono_rel_ms` en `clock_observations.csv` se mantuvo en `[-0.0015, +0.2891] ms` (24 686 muestras, sin salto del reloj civil), mientras `bag2jp_clock_probe.csv` midió una pausa real del productor/emulación de **393.01 ms** entre `gf 12006` y `gf 12012` (`ds = 4409` muestras ≈ 100 ms), en `mode2 phase 1/3/3 fever0` (antes de fever y del recentrado `phase 1/4 clip 68`). Causa raíz del fallo de audio probada: pausa real del productor, no salto del reloj del sistema.

## 20261114-bag2-record-wgc-integration — 2026-11-14 UTC — captura WGC tolerante a ventanas encima
- Tipo: descarga e integración de FFmpeg 8.1 (`n8.1.3-35-gf1acb0a266-20261113`) con filtro `gfxcapture` (`Windows.Graphics.Capture`) en `tools/test/bag2_record.py` y `tools/test/recording_window.py`; pruebas host + E2E con ventana ocluida + 2 revisiones Goldfish.
- Binario WGC instalado en `D:\Dev\Tools\ffmpeg-wgc\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe` (`D:\ffmpeg\bin\ffmpeg.exe` intacto). `--capture-backend {auto,wgc,gdigrab}` (default `auto` prefiere `wgc`, variable `BAG2JP_FFMPEG_WGC`).
- Comando WGC: `-use_wallclock_as_timestamps 1 -f lavfi -i gfxcapture=hwnd=<hwnd>:max_framerate=<fps>:capture_cursor=0 -vf hwdownload,format=bgra,crop=trunc(iw/2)*2:trunc(ih/2)*2:0:0 ...`; `parse_ffmpeg_start` acepta `gdigrab` y `lavfi` con reloj real (`>= 1.0e9`). `RecordingWindow(..., require_uncovered=False)` no fija topmost ni foco ni rechaza solapamiento o movimiento `(x, y)`, pero mantiene token `SetPropW`, dueño PID, visible, no minimizado y sin redimensionamiento.
- Pruebas host (`py -3.13 -m unittest -v tools.test.test_recording_window tools.test.test_bag2_record tools.test.test_audio_clock_probe tools.test.test_anim_trace_samples`): **45 PASS en 7.162 s** (incluidos casos RED→GREEN).
- Prueba E2E viva con ventana Win32 `320x240` totalmente tapada por `OCCLUDING_WINDOW` roja topmost (`_work/gaso/drift/end-center/wgc-e2e-smoke/`): `review_mid_wm_timer.png` mostró **`gf 253` == `E2E 253`** sin oclusión ni bordes; corrida con audio (`manifest-smoke.json`): `accepted: true`, `capture_backend: "wgc"`, `jitter_p99_ms: 4.5`, `59.923 fps`, `stalls: 0`, `audio dropped: 0`.
- Goldfish (`_work/goldfish/wgc-capture-integration-verdict.json`): dos revisores (`ses_e265f0a9effewK76LIUQpl6gqe`, `ses_e265f0a9cffepl5GdjBuDpqwK7`) **SIN HALLAZGOS BLOQUEANTES**; 3 ajustes menores aplicados y re-probados. Límite pendiente: prueba real con `BAG2JP.exe` SDL3/D3D11 bajo WGC (y la pausa periódica de ~293 ms del emulador sigue sin resolverse).

## 20261114-bag2-record-block4-selector — 2026-11-14 UTC — preview tras retorno

- Uso real autorizado; WGC y audio PCM exacto. Wrapper existente
  `run_recorded_block2.py --action probe --temporary-controls --audio-dump`
  con tags `block4-selector-cal` (23bbdabd) y `block4-consumer-cal` (e709c2f8).
  `bag2_record.py finalize --tag <tag>` una vez por captura; ambas accepted=true.
  Primera:552latidos/1stall,3293pares audio/0descartes,15.31msresiduo,2.08msventana;
  segunda:546latidos/0stalls,3247pares/0descartes,14.96msresiduo,2.53msventana.
  Nueve imágenes/bordes de cada catálogo revisadas y aceptadas por separado.
- `run_recorded_selector_return.py --action run --tag block4-selector-return
  --temporary-controls --audio-dump --p1-character gaso --p1-version BAG1
  --p2-character heat --p2-version BAG1 --stage GasOBAG1 --finish`:
  pin23bbdabd, sin fixtures,309.047s,150saves/configs restaurados. La cola de3s
  conserva retorno sin entrada de pad. Finalize accepted=true:2035latidos/4tardíos,
  1stall117ms,12163pares/8descartes,17.12msresiduo,8.95msventana.
- Dictamen: útil, **captura aceptada pero corrección funcional parcial**. FFmpeg
  detectó retrato Gas-O con nombre BI-O transitorio al retornar (gf17557), corregido
  más tarde. No ocultar esa evidencia ni tratar grabación aceptada como aprobación.
- Nuevo runtime e709c2f8 mueve hook antes del consumidor de nombre; la nueva toma
  `block4-consumer-return`:309.897s,150saves/configs restaurados; finalize una vez,
  accepted=true,sin rechazos,2033latidos/3tardíos,1stall99ms,12.06msjitter,
  59.94084Hz,12191pares audio/3descartes,16.39msresiduo,10.5msventana.
- Revisión FFmpeg: retrato y nombre GAS-O en primer selector muestreado gf17532,
  t193.400, Heat correcto y sin reabrir popup, hasta202s. `frames --frame17532
  --span18 --step1` y hoja `block4-consumer-first-name-frames.png`:37muestras sin BI-O;
  VFR puede repetir/saltar fotogramas, ±2frames estimado. Útil para el requisito;
  no valida matriz de rivales ni lifecycle CAUGHT.
- Versiones de grabador/backend conservadas de la instalación verificada. Tiempo
  de pared de cada run en result.json; ahorro y retrabajo manual no medidos.

## 20261115-bag2-record-recovery — calibración guard1 y toma save/load

- Runtime94922aba, PSXRecomp experimental JP; guard1 solo en build, canónico0.
  Grabador/backend WGC y gates sin cambios. Wrapper block2 probe con
  `--temporary-controls --audio-dump --tag block4-recovery-cal{,2}`.
- Primera calibración REJECTED:551latidos,8tardíos,jitter28.3ms>1frame,
  sin stalls, audio3301pares/0descartes/ventana1.53ms. Conservada íntegra;
  recovery-cal-clock-diagnosis.json muestra jitter también en productor.
  No atribuir causa únicamente al observador ni declarar corrección.
- Segunda calibración accepted=true:545latidos,7tardíos,jitter12.9ms,
  sin stalls,3259pares audio/0descartes/ventana1.69ms. Catálogo revisado con
  imágenes reducidas recovery-cal2-{sheet,probes}.png y helper canónico
  accept_versus_calibration.py; movimientos correctos en los ocho arcos.
  Restauración verificada en ambas:150saves y tres archivos de configuración.
- Partida block4-recovery-load iniciada con run_recorded_savestate.py
  (Gas-O/Heat BAG1 A,GasOBAG1,fixture GASO_ATTACK,fin420s). Vigila log y
  encola F7/Up/S para slot11, F7/L tras retiro; exige SAVED+fichero aislado,
  recuperación y nuevo retiro. PostMessage no es confirmación. Pendiente
  resultado/finalize/revisión; no aceptación del comportamiento todavía.
- Tiempo cal1 108.690s,cal2 103.559s según result.json; preparación/revisión
  y ahorro no medidos. Ver ledger Gas-O para resultado vivo actualizado.

### Resultado load1 y repetición load2

- load1 falló144.485s con heartbeat obsoleto: F7 pausado, trial saving, sin
  SAVED/.pst. Finalize REJECTED por shutdown inseguro/identidad de ventana al
  cerrar proceso antes del grabador; no es evidencia aceptada de recuperación.
  Reloj330latidos/0tardíos/jitter9ms/sin stalls;audio1975pares/0descartes,
  ventana4.67ms. Settings y150saves restaurados verificados por harness.
- Diagnóstico de fuente+imagen t38s: Up/S en lote inicial se descartan en
  drain_host_events, menú sigue slot01. Wrapper separa lotes con25ms y exige
  las mismas confirmaciones;3regresiones RED→GREEN(total7tests). load2 en curso,
  sin cambio EXE ni umbrales. Esperar resultado antes de aceptar comportamiento.

### load2: guardado sí realizado, acuse buffered; load3 en curso

- load2 falló146.364s por guardado no reconocido antes del retiro. Sí existe
  cards/openbios/state_80035D98_slot11.pst1958997B y .thumb49164B; stderr al
  cerrar confirma SAVED11@8008E8B4. No hubo petición load. Captura REJECTED
  por cierre/identidad de ventana; reloj456latidos/1tardío/jitter13.2ms,
  audio2731pares/0descartes/ventana5.54ms.150saves/configs restaurados.
- Fuente nativa: thumbnail PSTH128x96 se escribe solo tras boot_state_save
  exitoso. Wrapper reconoce .pst no vacío+.thumb completa con cabecera válida
  en cards inicialmente vacías, en vez de esperar stderr;10host tests OK
  después de1RED. Recorder se para antes del juego también en error.
- load3 iniciada, mismos runtime/gates/pareja/fixture. Pendiente resultado;
  no aceptación ni nueva repetición sin diagnóstico.

### load3: captura aceptada, protocolo de menú no fiable (bloqueo)

- Run147.625s falla con heartbeat obsoleto, sin SAVED/.pst. t38s muestra menú
  F7/slot01;25ms no garantiza cambio de event-drain a pause-loop. Sin load,
  recovered, nueva retirada ni fin/selector: NO aceptación del comportamiento.
- Finalize accepted=true:337latidos/1tardío,jitter11.3ms,sin stalls,
  1993pares audio/0descartes,ventana5.54ms; shutdown seguro al parar recorder
  primero. Es una captura diagnóstica aceptada, no recuperación aceptada.
-150saves/configs restaurados. Chequeo independiente final: cinco configs
  de deployment-backup iguales, sin .pst en saves originales, canónico guard0
  y EXE94922aba experimental sin cambios; no instancia activa.
- No más repetición ciega. Siguiente interno: señal verificable de menú listo,
  host regression y evaluación de alcance si exige framework. Sin ahorro medido.

## 20261115-bag2-record-native-menu-ready — ensayo de señal observable

- Owner aclaró que no quería otro sistema de guardado; se conserva el F7 nativo
  y confirmó continuar. Sin modificaciones del runtime, formatos ni grabador.
  EXE94922aba y calibracióncal2 se reutilizan sin cambios.
- Utilidades existentes: llvm-nm --defined-only del toolchain WSL registrado y
  inspect_host_symbols.read_symbols. COFF RVA+ImageBase coincide con nm para
  open141516238,slot1416566b0,paused15bdffcb0. Detalle en menu-readiness-symbols.txt
  y menu-readiness-coff-check.json; live usa módulo ASLR, no VA fija.
- main.cpp8787/freeze_heartbeat.c178: flag paused entra antes del pause-loop;
  exigir simultáneamente open excluye otras pausas. Handle existente de
  TaskRamCapture solo QUERY_INFORMATION|VM_READ, hash/PID/HWND fijados. Sin
  WriteProcessMemory. Espera condición open=paused1, luego ambos0 y slot11;
  timeout1s,poll1ms. Confirmación de guardado continúa por .pst+.thumb completa.
- Host5RED(7fallos con subcasos)→6OK0.012s; wrapper10OK0.030s. Cubren flags
  parciales/ajenos/corruptos, timeout y RVA duplicado/ausente/desalineado.
  Dictamen interno útil para eliminar sleep25ms, fiabilidad live aún no probada.
  Toma block4-recovery-ready iniciada, pendiente resultado/finalize/revisión;
  ninguna aceptación anticipada. Preparación/consulta/ahorro no medidos.

### Resultado: flujo completo, captura rechazada por paso de audio al load

- recovery-ready completó315.414s,150saves/configs restaurados; trial complete.
  Menúready tras7.480/8.075ms y closed19.437/19.017ms después(save/load).
  SAVED/LOADEDslot11, recovered side2gf8499/t43.533, retirada gf8919/t50.549,
  fin y selector root13. Es evidencia de trace, sin aceptación visual.
- Finalize REJECTED:2099latidos/7tardíos,jitter11.67ms,3stalls;
  audio12559pares/0descartes/rate44050/residuo29.86ms/ventana24.67ms>1frame.
  Los rechazos se conservan. No se hizo revisión de gameplay como aceptado.
- Replay read-only analyze_recovery_ready.py: exceso productor32.498ms y paso
  wall/audio30.704ms localizado a gf8496..8502(load); native poll23.1ms.
  Otros stalls no producen paso persistente comparable. Reloj global afín no
  representa esa carga; no resolver repitiendo igual o ampliando umbral.
- Plan propuesto pendiente plans/pending/savestate-recording-audio.md: demostrar
  offline marcadores/semántica de pausa y negativos antes de integrar soporte;
  sin inventar audio ni modificar runtime/guardados. Resultado de herramienta:
  útil para detectar límite real, no captura aceptada ni ahorro demostrado.

### Plan aprobado y viabilidad offline no demostrada aún

- Owner seleccionó Corregir grabador. Plan savestate-recording-audio.md fase1
  primero. Probe read-only con funciones reales audio_placement: ventanas
 6.63/6.82ms antes/después, pero5sync sin mapear dentro de gf8496..8502.
  Salto en la misma muestra6243834:34.228ms; interceptos solos no comparables
  cuando los rates difieren. No aceptación ni modificación de media/gates.
- El dump es previo a fade/volumen/cola/DRC; el load vacía output. No prueba
  contenido audible del hueco. Tap T3 del runtime no ejecutado: historial y
  dump WAV se compilan fuera en DEBUG_TOOLS=OFF. No build/instalación/partida.
- Viabilidad pendiente de procedencia/timing más preciso; no fases2/3 ni
  silencio inventado. Fuente y comandos en plan/ledger, JSON completo en
  _work/gaso/block2/explicit-pause-model-feasibility.json. Ahorro no medido.

## 20261115-bag2-record-process-audio-capability — host propio, no juego

- Objetivo: fuente nativa que capture pausas reales sin inventar PCM. OS verificado
  Win11Pro26200, SDK22621/26100, pwsh7.6.9/.NET10.0.14 existentes. Microsoft Learn:
  applicationloopbackaudio-sample, ActivateAudioInterfaceAsync y GetBuffer;
  muestra min20348/API20438, máquina supera ambos. Context7 sin Win32 pertinente;
  fallback a docs oficiales y ABI SDK. No instalación ni modificación de runtime.
- Prototipo scratch C#/PowerShell siempre SELF PID/INCLUDE_TARGET_PROCESS_TREE,
  sin argumentoPID ni selección de endpoint global, sin juego ni WAV. Comando
  pwsh -NoProfile -MTA -File _work/gaso/block2/probe_process_audio_activation.ps1
  -Tag <fresh> [-Packets|-FloatPackets]. Salidas separadas/source hashes por tag.
- self-activation-a721ms: layouts12/24/18B y activación/init S_OK;0paquetes.
  self-packets-a699ms: falla no cero, versión inicial no retenía metadata parcial;
  b606ms añade diagnóstico,441frames/flags0/pico1LSB/199samples no cero, Stop S_OK.
  Reportes y fuentes fallidos conservados; no ocultarlos ni declarar fuga ajena.
- self-float-packets-c624ms: mismo44100Hz, solo representaciónfloat32 cambia;
  5paquetes441frames/ceroexacto, QPC100ns avanza100000(10ms) cada paquete,
  sin TIMESTAMP_ERROR y Stop S_OK. DevicePosition0 siempre: no contador usable.
  Resultado compatible con dither de conversión PCM16; causa interna no probada.
  Fuente SHA611a2071eb1d, capability-summary.json y fuentes/versiones en process-audio/.
- Dictamen útil para disponibilidad/API/reloj/silencio propios. NO prueba señal
  no nula, exclusión real entre procesos, errores prolongados, captura de juego
  ni accepted=true. Aún sin backend integrado ni nueva partida. Refinamiento de
  alcance en plan: opt-in audio porPID, preservarfloat/QPC, host señales/pausas,
  Goldfish y una toma si todo pasa; no otro sistema de guardado.
- Tiempos incluyen compilación de cada probe; preparación/revisión/ahorro no medidos.

## 2026-11-19 — prioridad de ffmpeg en vivo y jitter en combate
- Propósito: tomas de combate rechazadas (p99 21,1 / 26,8 ms; tomas d, e).
- Evidencia: bag2jp_perf.log de exp-8mb: 16 s de combate bajo 57 vbl/s grabando y 3 sin grabar (perf-base); con PSX_RENDER_THREAD/PSX_PRESENT_THREAD=1, 1 s sin grabar.
- Cambio: tools/test/bag2_record.py lanza ffmpeg en vivo con BELOW_NORMAL_PRIORITY_CLASS.
- Validación: toma s0-heat-rec-20261119f (hilos activos + cambio) accepted=true, jitter_p99 12,16 ms, 0 s lentos; hoja de 12 fotogramas revisada sin fallos visibles.
- Tests: test_bag2_record 28 tests, 6 errores (consola.ttf), idénticos en HEAD sin el cambio.
- Resultado: útil. Tiempo: ~1 h con 3 partidas. Siguiente: corregir los 6 errores previos de los tests.
## 20261122 — gf11800 process disappeared before capture

- Trial `viewer-companion-strike-11800-a`: Capoeira P1/Chichi-Sally P2, native BAG2, StrikeBAG2, RAM target11800/8mb, pinned executable b7d207cc21d3810c0105aae8a1673121a80cb7ea0d70f52c4ffa0d2f9adc9e50. Failed after47.579s; PID37224 no longer existed. Three configuration files and150 saves restored/verified. Evidence: `_work/versus-runs/20261122T223503857962Z-viewer-companion-strike-11800-a/result.json`.
- Recorder never started; attempted recorder-log read failed because absent. No finalize or accepted recording. stdout/stderr show initialization without termination cause; Windows Application1000/1001 query for BAG2JP over20minutes found no match (exit1). Cause unknown; do not infer a crash or external interference. Next: diagnose process lifetime before another capture. Manual rework/savings unknown.

### Process-exit investigation continued (2026-11-22)
- Existing result places PID37224 disappearance after selector checkpoint, watch
  gf2659, before character picking/gameplay; no native exit code was retained.
  Root cause remains unknown, not an owner-dependent blocker.
- Scratch recorder adapter now records PID/returncode before cleanup; its two
  lifecycle host tests pass (0.017s). No production runtime changed by this work.
- Trial11800-b did not launch: stale calibration. Experimental executable is now
  SHA2568ccd8f8b1ce0293b9a188ad2d021e6721d0c4e8c95bcabe65b177004c74324dd,
  last-write UTC2026-11-22T22:34:54. Source of replacement unknown; bridge has no
  visible peer sessions. This does not establish causality for PID37224.
- Instrumented selector diagnostic viewer-companion-calibration-8ccd-a is running;
  it is not recorded gameplay acceptance. Continue fresh evidence review before
  another motion capture. Three-four companion motion reviews remain pending.


### Native gf11810: accepted capture, rejected paired context (2026-11-22)
Run viewer-companion-strike-11810-a completed348.235s; three configuration files and150 saves restored/verified. Finalize ACCEPTED:1702 heartbeats,5 dropped,p99jitter16.4ms,76 stalls,process audio44100Hz,17737 pairs/0 dropped. PCM SHA18dd558432d9cc5ebc661ed0d26d2c59f149a5c553c3553599893110e76ccf9f. These capture gates are not motion-fidelity acceptance; stalls require retaining the visible limitations. RAM SHA7d6bd0760261d92bbb034c6f10bc1832b8eb00e22e8eaaa023fb466c30eaf78b: companion_flags[1,1], Capoeira second actor inactive; both primaries slot34 with draw_blend2048. Chichi comparison correctly rejected inactive updater. No additional paired movement counted. Neighbor frames extraction pending. Ghidra JP SLPM_862.19 SHAea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe, bounded reread80013144 confirms root transform/history interpolation for param5 below4096; final snapshot alone does not supply previous world history. No Ghidra modifications or runtime changes.


## 2026-11-28 — Validación grabada del humo 1:1 de Gas-O (`gaso-smoke16-*`)
- Propósito: validar en partida real (`Gas-O BAG1 vs Heat BAG1` en `GasOBAG1`, `BAG2JP-exp-8mb`) el port 1:1 del humo de 16 frames (`BAG2JP.exe` `5c294bff...`, respaldo previo `f5738a99...`).
- Intentos previos rechazados (registrados sin omitir):
  - `gaso-smoke16-run` (pre-Goldfish `7bb517de`, `dump`): REJECTED (`jitter p99 16.8 ms`, audio `104 ms` por permanencia post-`anim 96` en Fever tras `f17886`). Útil como diagnóstico visual de `anim 73` y close-up `anim 96`.
  - `gaso-smoke16-final` (`5c294bff`, `dump`): REJECTED (`stalls 10`, `jitter p99 23.3 ms`, audio `104 ms`).
  - `gaso-smoke16-acc` (`5c294bff`, `dump` desde `root=D`): vídeo limpio (`jitter p99 13.2 ms`), REJECTED solo en audio (`window_max_ms 115 ms` por deriva 59.94 fps / pausa carga FLAC `f7872` en `dump`).
- Toma aceptada: `py -3.13 tools/test/bag2_record.py record --tag gaso-smoke16-accepted --capture-backend wgc --audio-backend process` (iniciado en `root=D`, detenido limpiamente vía `STOP` al salir de batalla `root=21`) + `finalize --tag gaso-smoke16-accepted`.
- Evidencia: **`ACCEPTED`** (`manifest.json` `"accepted": true`), `2575` heartbeats (`6` dropped), `jitter p99 14.1 ms`, `59.944 fps`, `1` stall, `window_guard passed: true`, audio `process` `44100 Hz` (`26043` pairs, `0` dropped, `clock_error_ms = 0.122 ms`, `pcm_sha256 06022e58...`), `restoration.verified = true` (150 saves intactos), `gaso_smoke f8034 side 0 anim 72 af 47 dt 2 s_b2 74 b8(-994,427,119) h 384 tp 0038 cl 12fe uv 0,0`.
- Validación independiente: inspección visual de `dance_only.mp4` (`173.600 s`) y `bag1_vs_bag2_smoke_compare.png` confirma 1:1 con BAG1 nativo y HUD `"GAS-O"` íntegro.
- Resultado: **útil** (`--audio-backend process` resolvió la deriva de `dump`). Tiempo total no medido; retrabajo: 3 tomas previas con `dump` antes de cambiar a `process`. Siguiente: conformidad del propietario.


## 2026-11-28 — Prueba rápida de selección (<10 s) Gas-O BAG1 vs Heat BAG1 (`gaso-fast-run2`)
- Propósito: repetir la validación completa en `GasOBAG1` con selección de personajes y escenario acelerada (< 10 s) vía `PostMessageW` en proceso (`_work/gaso/smoke/fast_gaso_vs_heat.py`, sin `powershell.exe` por tecla) manteniendo `IsolatedFiles`, verificación RAM/popup y grabación `wgc` + `process`.
- Intento previo fallido (registrado): `gaso-fast-run` eligió ambos personajes en `1.39 s` pero la 1.ª pulsación del carrusel cayó durante el fade de entrada (`select_phase == 2->3`, timeout); corregido esperando `select_phase == 3` + 0.35 s con reintento corto.
- Toma aceptada `gaso-fast-run2` (`20261128T152708701804Z-gaso-fast-run2`, `BAG2JP.exe` `5c294bff...`): selección de ambos personajes `1.368 s`, total personajes + escenario `GasOBAG1` (fila 12) **`2.575 s`**, retorno limpio al selector (`returned_selector: true`), `restoration.verified = true` (150 saves intactos).
- Finalize: **`ACCEPTED`** (`manifest.json` `"accepted": true`), `1835` heartbeats (`2` dropped), jitter p99 `12.8 ms`, `59.938 fps`, `1` stall, audio `process` `44100 Hz` (`18631` pairs, `0` dropped, `clock_error_ms = 0.102 ms`, `pcm_sha256 771dd26d...`), `gaso_smoke f2777 side 0 anim 72 af 47 dt 2 s_b2 74 b8(-994,427,119) h 384 tp 0038 cl 12fe uv 0,0`.
- Resultado: **útil** (~38× más rápido en selección frente a ~100 s de `versus_session.py`, manteniendo 100 % de verificación RAM/popup y `accepted: true`). Siguiente: conformidad del propietario.


## 2026-11-28 — Prueba rápida con Double Fever Time natural (`gaso-duet-nat2`)
- Propósito: grabar en `BAG2JP-exp-8mb` (`BAG2JP.exe` `5c294bff...`) una partida **Gas-O BAG1 A vs Heat BAG1 A en `GasOBAG1`** con selección rápida (< 10 s) que alcance **Double Fever Time natural** (`fever=2`, `|score1 - score2| < 1000`), sin fixtures artificiales (`debug_fixtures: {}`) mediante `_work/gaso/smoke/fast_gaso_vs_heat_duet.py`.
- Intento 1 (`gaso-duet-nat1`, registrado sin omitir): selección `3.169 s` (`chars=1.870 s`, `GasOBAG1` fila 12), `Gas-O 38700` vs `Heat 39720` (`gap=1020`, a 20 pts del límite `< 1000` → `fever=1` Solo Fever en `138.82 s`). Detenido limpiamente al decidirse `fever=1` (`recorder_exit: 0`, `restoration.verified = true`, 150 saves intactos; media pesada eliminada).
- Intento 2 (`gaso-duet-nat2`, `20261128T154832244274Z-gaso-duet-nat2`): selección **`3.127 s`** (`chars=1.820 s`, `GasOBAG1` fila 12), **`fever=2` Double Fever Time natural** a `138.80 s` (`f011499`, `Gas-O 39300` vs `Heat 39750`, `gap=450`), coreografía doble desde `f012052` (`P1 Gas-O anim128 → 132 → 134`, `P2 Heat anim129`), `left_battle` en `164.81 s`, retorno limpio al selector en `167.40 s` (`returned_selector: true`, `restoration.verified = true`, 150 saves intactos).
- Finalize (`py -3.13 tools/test/bag2_record.py finalize --tag gaso-duet-nat2`): **`ACCEPTED`** (`manifest.json` `"accepted": true`, `0` rechazos), `1878` heartbeats (`5` dropped), jitter p99 `13.64 ms`, `59.941 fps`, `2` stalls (`0.038 s`), `window_guard passed: true`, audio `process` `44100 Hz` (`18860` pairs, `0` dropped, `clock_error_ms = 0.109 ms`, `pcm_sha256 62e6491e...`), `gaso_smoke f2823 side 0 anim 73 af 47 dt 2 s_b2 74 b8(-994,427,119) h 384 tp 0038 cl 12fe uv 0,0`.
- Validación independiente: inspección visual de `duet_fever_sheet.png` (16 tiles), frames de inicio/cierre y `dance_only.mp4` (`174.400 s`) / `duet_fever_only.mp4` (`27.500 s`) confirma humo de intro, coreografía doble sincronizada, pose final natural (Heat brazo en alto, Gas-O rodilla en tierra con leve solapamiento de manos contra cadera de Heat propio de la adaptación de dueto BAG2) y regreso limpio al selector con retrato/nombre `Gas-O` y `Heat`.
- Límites: latencia de pantalla sin calibrar (desfases observados ~3–4 fotogramas), WGC puede repetir/omitir frames; juicio subjetivo de audio y acabado visual queda al propietario.
- Resultado: **útil**. Tiempo/ahorro no medidos. Siguiente: conformidad del propietario.
## 20261129-bag2-record-frida-motion — 2026-11-29 UTC
- Tipo uso real; script local tools/test/bag2_record.py, `record --tag frida-rebuilt-dv-20261129 --capture-backend wgc --audio-backend process --max-seconds 650`.
- Entradas: exe5341D130, payload f8610e83, Frida BAG1 Dance View stage199; hashes completos y backups en plan fase5.
- Resultado rechazo: stop file, ffmpeg exit0,0 heartbeats; ERROR no frame clock: start game with BAG2JP_ANIM_TRACE=1. No accepted:true y no validación. Clips auxiliares70 sin audio solo diagnósticos, nombres revisados visualmente en rebuilt-names-reviewed/names.png.
- Contraste captura WGC muestra ventana Frida, no escritorio. Causa concreta de reloj: arranque solo AUDIO_DUMP=1. Preparada siguiente toma con ANIM_TRACE=1 explícito, tag frida-reviewed-dv-clock, exe EF8E85B9/payload b07d842a.
- Dictamen inconcluso para aceptación; útil para identificar precondición omitida. Tiempo/ahorro no medidos. No se rescata ni relaja toma rechazada.
### 2026-11-29 — Frida clock-enabled capture, root cause and restoration

- Follow-up to the two rejected Frida motion takes: explicit ANIM_TRACE env
  did not suffice while `bag2jp.debug.anim-trace/anim-trace` was disabled in
  experimental `mods/state.toml`. Enabled only that feature with exact backup;
  live heartbeat702→7926 verified before capture. No gate was relaxed.
- Command: `py -3.13 tools/test/bag2_record.py record --tag
  frida-reviewed-dv-enabled --capture-backend wgc --audio-backend process
  --max-seconds 700`. Correct reviewed exe EF8E85B9, payload b07d842a,
  Frida BAG1 beach, PID19120; full hashes in phase5 plan/current state.
- Recorder result: stop file, ffmpeg exit0,5032 heartbeats; process audio
  artifacts `bag2jp_audio.wav` and `bag2jp_audio_sync.log`. Follow-up finalizer:
  manifest accepted:true,5032heartbeats (5dropped),jitter p99 9.7ms,59.941fps,
  0stalls; process audio44100Hz,0dropped pairs. Accepted capture, not exhaustive
  gameplay/beat-timing acceptance. Four role-transition frame sequences inspected;
  phase5 topic ledger records exact frames/times and limits.
- Auxiliary90 clips3s window-only; menu never hidden with triangle. Trace
  preserved as `motion-audit/enabled-anim-trace.log`. Source-body identity
  and nominal-table evidence do not replace visual/timing validation.
- After recorder reaped, stopped only task PID19120 and restored exact settings:
  SHA256 `443c3371082e989636900ab7a1fbf3ad9fd40bc1fe7b8bf09cff51dba977afb6`.
  Proof `motion-audit/settings-restored.json`; no stable install or saves touched.
- Outcome: concrete clock failure diagnosed and corrected, capture produced;
  elapsed/manual savings unknown. Next: finalizer gates, name/temporal review.

## 2026-11-29 - Frida Dance View dispatch rerun (trace-polled selections)
- Purpose: re-run the 59 Dance View entries undispatched in `frida-coverage-targeted-game`
  (fixed ~40 gf Right cadence) with a wait until each selection dispatches.
- Command: `bag2_record.py record --tag frida-dispatch-rerun-20261129 --capture-backend wgc
  --audio-backend process --max-seconds 1200`, STOP file, then `finalize`; game PID 67920 launched by
  `_work/frida/motion-audit/start_dispatch_rerun.py` (anim-trace + watch), input by
  `dispatch_rerun_driver.py` (postkey Right, wait for P1 ch2 trace slot = target, timeout 654 gf).
- Evidence: manifest accepted:true, 3328 heartbeats (1 dropped), p99 8.1 ms, 59.942 fps, 1 stall,
  process audio 0 dropped pairs, exe SHA ef8e85b9... unchanged from prior take. Stills gf13700 (menu A)
  and gf27900 (menu FEVER2) show BAG2JP Dance View with Frida.
- Result: 59/59 previously undispatched entries dispatched; union 83/83; durations 66-960 gf.
  Selection is only read when the running animation ends. Failure: FEVER2 not re-dispatched (FEVER1
  ~960 gf exceeded the 654 gf timeout derived from the earlier 474 gf max); already covered by the prior take.
  P1 only: Dance View has no P2 actor (ch255). Navigation failures on the way: Escape does nothing
  (circle=S is OK, X is back on this keymap); winshot PNGs appeared to the next shell call only after a delay.
- Restore: state.toml restored; 152 backed-up files re-hashed, 0 mismatches (state 443C3371..., settings
  C16279F2..., card1 2E30F005..., card2 7706C7D4...). BAG2JP-win untouched.
- Outcome: useful; manual rework ~10 min of menu discovery. Summary `_work/frida/motion-audit/dispatch-rerun.md`.
  Next: raise the timeout above 960 gf for any fever re-check.

## 2026-11-29 - Frida solo FEVER runtime proof (frida-fever-cal1/p1a/p2b)
- Purpose: recorded VS takes for runtime proof of Frida's solo FEVER routing (slots 101/102 -> entry 21 member 0), both sides.
- Command: `_work/frida/motion-audit/fever-proof/trial.ps1` -> `record_trial.py` (phase-4 wrapper) -> `bag2_record.py record --capture-backend wgc --audio-backend process` + `finalize`; `frames --frame 15300/15100`.
- Inputs: exe EF8E85B9, payload b07d842a, stage HeatBAG2, rival Heat BAG2/A.
- Evidence: cal1 accepted (477 hb, p99 6.5 ms); p1a accepted (2332 hb, 1 dropped, p99 9.6 ms, 59.940 fps, 0 stalls); p2b accepted (2271 hb, 2 dropped, p99 9.5 ms). Process audio at 44.1 kHz. Stills show Frida dancing solo at gf15300 (P1) and gf15100 (P2).
- Failures: first p1a invocation rejected (watches >32 with --watch-cues, not launched); frida-fever-p2a refused before launch (prehistory_15600 left in install by p1a).
- Independent validation: trace slot + RAM-dump full-record SHA equality (`_work/frida/motion-audit/fever-runtime-proof.md`).
- Outcome: useful. Time: about 25 min wall, including 2 non-launched failures. Next: duet (types 10/14) session not exercised.

## 20261130-record-frida-fresh-boot-001 — 2026-11-30 UTC
- Tipo: omisión justificada / bloqueado antes del juego.
- Comando: `py -3.13 _work/frida/phase5/run_fresh_boot.py frida-phase5-fresh-jp japanese` (wrapper local que iba a invocar WGC + process audio explícitos).
- Resultado exit1: `capture_sign_gpu.py:28`, AttributeError `versus_session.GAME`; cero lanzamientos de juego/grabador y cero cargas PST. No accepted:true ni medio que FFmpeg pueda revisar. No se ajustó compatibilidad API/framework.
- Entrada/contraste: candidato EXE 8c95c77b80c9e656f00eb3130990194056303f3a8f120ed2e7e45b65d6ae3022; build dos jobs exit0/34.558s, host24OK/43.812s. Coherencia payload b07d842a y 160 hashes originales restaurados, no prueba de juego.
- Evidencia: `_work/frida/phase5/fresh-boot-validation.{md,json}`, staging/install backups y logs vinculados.
- Dictamen: no ejecutado/bloqueado; no fallo del backend de captura. Tiempo de preparación/ahorro no medido.
- Siguiente: lead resuelve wrapper antes de ensayo fresh-boot-only; legacy/mid-RANDOM permanece pendiente. Stable intacto.

## 20261130-record-frida-host-resume-002
- Tipo: uso real; fresh-boot-only EXE8c95c77b80c9e656f00eb3130990194056303f3a8f120ed2e7e45b65d6ae3022, payloadb07d842a. WGC + process audio explícitos, Python3.13 bag2_record.py.
- Ensayos: inicial resume TypeError powershell timeout, sin juego; b arranque real timeout sin grabador; c grabador prearmado antes de Session.start. No PST ni snapshots. Inventarios/backups fresh-boot-resume-install-backup[-b/-c],160 originales restaurados;150 saves verificados por aislamiento.
- c: raw.mkv36.884s1920x1080/60fps, cero heartbeats, finalize1 por only0heartbeats/need10; sin manifest aceptado ni pista de audio. No se relajaron gates ni se re-finalizó. No aceptación gameplay.
- Causa contrastada: feature anim-trace desactivada en mods/state.toml; las3telemetrías tenían mtime histórico03:38:12UTC aunque video muestra intro progresando. No defecto de juego inferido. Runner corrige orden y activa feature existente temporalmente bajo restauración, sin runtime API/rebuild.
- Evidencia: `_work/frida/phase5/host-bridge-correction.md`, fresh-resume-run*.log y `_work/recordings/frida-phase5-fresh-resume-c-japanese/` (se conserva rechazada).
- Dictamen: útil para aislar configuración host; captura no aceptable. Tiempo de vídeo36.884s medido por ffprobe; total/retrabajo/ahorro no medidos. Siguiente: ensayo d con trace habilitado, no repetir c.

## 20261130-record-frida-regional-f-003
- Tipo: uso real; fresh boot f JP+International, EXE8c95c77b/payloadb07d842a, WGC/process explícitos. Ambas finalize0/manifest accepted:true/audio_source=process. No snapshots/PST.
- JP: Frida BAG1 P1 A vs Heat BAG2 P2 A, stage199, fin141.2s/root13. International autoplay existente P1/P2 (input artificial explícito), FLAC internacional abierto en bag2jp_bag1_content.log, stop164->145s; fin167.0s, Team Fever/root13.
- Revisados25frames/endgf20137 y7returngf20288 JP; International25frames por edge15833/17867, Team Fever21201, end22211 y return22362, con sheets reducidos/orden numérico. Display latency no calibrada/no+/-2f; calidad subjetiva humana.
- Shim niveles0/1/2,previous1frame después. Watches adicionales de efectos eran direcciones fuente sin relocalizar; no inferir fallo runtime. Runner corregido según delta-1EE8 y globals del profile; evidencia anterior no demuestra valores correctos.
- Defecto real preview: FridaPNG idéntico HeatBAG2SHA1b646f4b; caso detenido sin reemplazar asset.17survey stills16rows únicos (native13skip), wrap0/16 visto. No cobertura completa17rows.
- Restauración: ambas150saves/settings verificadas; outer160deployment hashes restored. Evidencia _work/frida/phase5/fresh-boot-validation.md/json, offline-summary por toma y recordings/manifest.
- Dictamen útil para cobertura acotada, no aceptación Phase5, solo variantesA/ladosindicados. Tiempo full flow141.2/167.0s reportado por harness; ahorro/retrabajo/total no medidos. Siguiente ending-onlyfresh boot; solo/all rivals/campaign/effects completos pendientes.

## 20261130-record-frida-ending-004
- Tipo: uso real, Ending View Frida BAG1 A fresh boot EXE8c95c77b/payloadb07d842a. WGC/process; movie2/0 y dance alcanzados. Caller180s agotó conroot27/clock9568; fuente configure_dance programa10320ticks+película, deadline insuficiente, no freeze probado.
- Finalize5/accepted:false: jitterp9920.3ms>1frame; audio clockerror0.10975ms/0drops. Se conserva rechazo, sin rescate/gates relajados. Análisis FFmpeg concurrente anterior pudo contribuir, no causalidad demostrada.
- Retry endingb usa420s configurados/sin FFmpeg concurrente, pero NO lanzó: fuentePNG cambió externamente1b646f4b->a99ff68c/23279B, inventory guard abortó antes de deploy. Cambio ajeno preservado.
- Contraste/restauración: final-restoration-check.json160files/0mismatches/0games; todos isolates completos150saves/settings. Evidencias fresh-resume-ending*.log, recordings/frida-phase5-fresh-resume-ending-japanese/manifest.json, external-preview-change-blocker.json.
- Dictamen inconcluso ending; útil guard coherencia. Tiempo180s deadline, total/retrabajo/ahorro no medidos. Siguiente lead fija inventario nuevo antes de grabación exclusiva420s y campaña genuina; no aceptación Phase5.


## 2026-11-30 Frida natural Ending View rerun (bounded seat)
Purpose: fresh-boot movie/dance/credits/natural root33 to stable root7, no PST/skip.
Exact commands, input hashes, MCP queries, failures and independently verified
results: `_work/frida/phase5/ending-natural-rerun.md` and sibling JSON.
Evidence `_work/recordings/frida-phase5-ending-natural-20261130/`.
Original capture accepted:true;160target and backup hashes restored,150saves,
0games; media hashes independently verified. Invocation391.63s; no measured
savings. No campaign/whole Phase5 or subjective audio acceptance. Next: lead owner
conformity and separate remaining coverage. Ghidra overlay query uninitialized;
FFmpeg frames wrappers' stderr INFO surfaced as PowerShell exit1 despite all
25-frame sheets generated. Verifier ASCII-tag assumption corrected to LE bytes;
one long DC read timed out with same running process retained. Evidence-finalizer
one-line shell attempt had a SyntaxError before writes; this file replaced it.

## 20261130-frida-stage-gap — one focused JP take, partial closure

- Purpose: reuse stage-effects accepted take first; missing numeric score/slots/JP
  song-open require new instrumentation. Existing watch has24addresses, no scores
  or object headers, and no run RAM dump; no effects inferred from thresholds.
- Command: `py -3.13 -B _work/frida/phase5/stage_gap_capture.py`, delegating only
  existing reversible deployment/run_fresh_boot/record/finalize, fresh boot offline,
  no PST, FridaBAG1 P1/A vs HeatBAG2 P2/A, existing autoplayP1/P2.32watches exactly
  (16navigation+16verified extras). No survey or Ending View repeat, no GPU model.
- Current candidate source hashes checked: EXE8c95c77b..., payloadb07d842a...,
  manifest780e53e2..., corrected previewa99ff68c...; seven exact resources deployed
  only temporarily toexp-8mb. Backup stage-gap-install-backup; no source/build/stable
  or plan/current-state changes. Preflight passed, plus inherited wrapper's redundant
  second preflight (no additional utility claimed).
- Tagfrida-phase5-stage-jp-gap-20261130: original finalize0 / accepted:true,
  WGC/process audio, clock59.939902Hz, jitterp99=10.62ms,1late heartbeat by existing
  gates/no stalls; audio44100Hz/0drops/error0.1017ms. No rescue/refinalization.
- Independently observed score crosses9590/19490 (beats264), level edgesgf9849/
 11883 and prev next frame. Slot0/1/2 type0 births9850; slots0/2 type1 births11886.
  Six of64headers, not a full visible census. Actual JP FLAC open archived with
  SHA250cceb25b0d000f6921558ea647df9512785b65955d53270d99fe65bd85637a.
- Review182adjacent stills in6cropped sheets+2overviews spans full60frame effects
  both edges. White streaks and green particles visible; sway visually isolated and
  full color interpolation still unproved. L1 dimming visible, L2 heavily occluded
  and camera-cut inside interval. No engine/texture-loss defect diagnosed.
- Independent verifier first raced own FFmpeg extraction and stopped on that known
  review PID after checking160hashes; rerun after extraction passed160/160current
  and backup hashes,150saves, original EXEef8e85b9... restored, no game/recorder/GPU
  runner. No second game. All output/media SHA in stage-gap-closure.json; report
  stage-gap-closure.md and exact remaining checklist linked there. No Phase5,
  campaign, owner, subjective audio or online acceptance. Time/rework/savings not
   measured; one concrete verification sequencing mistake retained.


## 20261130 Frida campaign/variant replacements after external evidence loss

Commands: py -3.13 -B _work/frida/phase5/recapture_case.py campaign|variant; unchanged bag2_record record/finalize, WGC + exact process audio. Candidate8c95c77b/payloadb07d842a/manifest780e53e2/previewa99ff68c verified, fresh boot offline, synthetic existing autoplay; no PST/source/build/stable. Entire old recordings folder deleted externally by owner-authorized cleanup:12bounded referenced tags lost; no recovery, owner authorized2serial replacements. Campaign native root15 corrected only scratch predicate; route0/progress0,1,2,8,9 Comet/Strike/Hiro/Shorty/Kelly, then heartbeat freshness error. Original finalize5 accepted:false audio missing/overlapping packets; offline QPC gaps200ms/10ms. No rescue or repeat. Variant original finalize0 accepted:true process44100Hz/0drops/0.0934ms clock error,59.9405Hz/p9910.89ms/2late+46msstall. P1/BJP vs HeatBAG2/A fullflow, P2win and visible paired Fever, selector; NOT lost prior P1solo. Both complete archives copied without deletion to _work/frida/phase5/recordings/<new-tag>, all manifest files SHA verified independently. Campaign copy explicitlyREJECTED; variant manifest06de8d7b..., owner698921f3....160files+150saves per case restored and no active games/FFmpeg/GPU. Detailed outcomes, fullSHA, exact tags, errors and rework: campaign-variant-validation.md/json; evidence-loss.md. No Phase5 acceptance. Time/savings not measured. Next: lead scope heartbeat/audio and reproduced startupHUD failure; no blind campaign repeat.
