# Phase5 ending — bounded reviewer tool record

## 20261130-ending-review-001 — 2026-11-30 05:14 UTC — controller boundary
- Tipo: uso real (read-only); omisión justificada de media/preflight/build.
- Versión, entorno y comando/MCP/configuración exactos: Desktop Commander0.2.46, Windows/PowerShell; `get_config`; `start_process` using `Get-Date -Format o`, `git -C D:/Dev/Recomp/BAG2JP status --short`, `Get-CimInstance Win32_Process` filtered to PIDs57200,1552,61136,57616,68520,39928,66352,19508; `Get-ChildItem` trial/recording/backup JSON paths; `Get-Content` driver tail15, ending logs tail8 and watch tail2; `Get-FileHash` installed BAG2JP.exe SHA256; `Get-Content` ending deployed.json. Query shells66992/62652 are inspection commands, not game controllers.
- Entradas: ending run `_work/frida/phase5/frida-phase5-fresh-resume-ending-japanese`; capture same tag under `_work/recordings`; ending backup `fresh-boot-resume-install-backup-ending`; installed Japanese experimental EXE SHA2568c95c77b80c9e656f00eb3130990194056303f3a8f120ed2e7e45b65d6ae3022. Live logs/files mutable, no final hashes asserted.
- Resultado observado: original controller/game/capture identities present; movie→dance logs; gf15855 root1B; no final manifest/result/restored listed. Existing Git modifications preserved. No intervention or install/source/save writes.
- Evidencia: `_work/frida/phase5/ending-final-review.md` and `.json`, original session/request/deployed inventory and live logs. Review files describe observation, not immutable final artifacts.
- Contraste independiente: CIM creation times agree with prior ending-session-status; installed EXE hash agrees with deployed inventory. Final baseline/inventory comparison pending safe boundary.
- Dictamen: útil para evitar intervención sobre proceso vivo; inconcluso para aceptación audiovisual/restauración.
- Medición: two bounded inspection commands; elapsed execution/preparation/rework and reference unmeasured. Ahorro no medido.
- Decisión / siguiente paso: original controller owner receives completion, then final evidence review. Media skills/extraction deferred until finalized capture; no duplicate recording, preflight or build during controller ownership.

## 20261130-ending-review-002 — 2026-11-30 05:14 UTC — Ghidra identity/root scope
- Tipo: uso real acotado; no análisis de comportamiento nuevo.
- Versión, entorno y comando/MCP/configuración exactos: Ghidra MCP `get_program_info()`, then `read_memory({address:'0x8005D3D4',length:4})`; server version not returned.
- Entradas: SLPM_862.19 Japanese PSX main executable, image base80000000, SHA256ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe.
- Resultado observado: correct static binary selected; root storage bytes uninitialized (`?? ?? ?? ??`). Static read cannot certify live root or overlay behavior.
- Evidencia: MCP results and ending-final-review; no Ghidra modifications.
- Contraste independiente: live watch separately reports root1B; not represented as static Ghidra verification.
- Dictamen: útil para identidad/alcance; inconcluso para estado dinámico.
- Medición: tiempo/ahorro no medido; no referencia cronometrada.
- Decisión / siguiente paso: retain boundary; no launch/duplicate instance or further RE needed for this observation.

## 20261130-ending-review-003 — 2026-11-30 05:17–05:20 UTC — final outputs/restoration
- Tipo: uso real; correction of pending status in001 after lead supplied new process-exit evidence.
- Versión, entorno y comando/MCP/configuración exactos: DC0.2.46 PowerShell read-only Get-Content/Get-ChildItem of result, driver, finalize, manifest and restored.json; Python3.13 via `py -3.13 -B -`, hashlib SHA256 compares inventory `before` against all current targets and numbered backup files, compares baseline3 files, hashes final media/logs. Original inline attempt failed SyntaxError because backslash escaping reached Python incorrectly; no output or install write occurred. Corrected inline reader uses `chr(92)` path normalization. No retry of recorder/finalizer.
- Entradas: exact ending backup/inventory, isolation baseline, trial outputs and manifest, paths in ending-final-review. SHA256s in `ending-final-evidence-index.json` (19 artifacts) and per-file `ending-restoration-independent.json`.
- Resultado observado: result failed root27 timeout, finalize5/manifest rejected. Independently160/160 protected targets and backups,150/150 saves,3/3 baseline config match; current EXEef8e85b96be41058c9b1b588ad199ce7fb596f6241f32b8e1a7f0f3bd3f63a83. All3 media hashes match rejected manifest.
- Contraste independiente: newly computed file bytes agree with inventory authority and controller restoration report; media digests agree with manifest. Recordings not accepted merely because hashes match.
- Dictamen: útil para restauración/cierre seguro; prueba de juego fallida y captura rechazada se conservan sin rescate.
- Medición: final artifact hashing command5.76s per DC; total preparation/review/failed-command rework and reference unmeasured. Ahorro no medido.
- Decisión / siguiente paso: lead receives concrete failure/restoration; offline diagnostics only under current seat; no new game/source/install/thumbnail modifications.

## 20261130-ending-review-004 — 2026-11-30 05:18–05:20 UTC — rejected media diagnostic
- Tipo: uso real diagnóstico, not acceptance; bag2-game-recording and ffmpeg-skill loaded.
- Versión, entorno y comando/MCP/configuración exactos: ffmpeg-skill scripts via Python3.13; D:/ffmpeg/bin/ffmpeg.EXE (version not queried); `probe.py <recording>/owner.mp4 --json`; `look.py --help`; `look.py <owner.mp4> --tiles 5x4 --width 1500 -o <phase5>/ending-rejected-diagnostic-sheet.png --dry-run --json-brief`, then same without dry-run; `look.py <owner.mp4> --at 89 --at 92 --at 105 --at 258 --width 640 -o <phase5>/ending-diagnostic-boundary.png --json-brief`; `loudness.py <owner.mp4> --measure-only --json`.
- Entradas: owner.mp4 SHA25619818d3489bfed4efe68db0bba9ff7ac77fe52a6bb09ae63ee4a1357451d0ed5; Japanese ending candidate EXE8c95c77b80c9e656f00eb3130990194056303f3a8f120ed2e7e45b65d6ae3022; rejected manifest preserved unchanged.
- Resultado observado: probe259s/H2641920x1080/AAC stereo44100Hz/VFR suspected. Contact sheet1512×682 and four640×360 stills viewed: film89s, black92s, dance98.5s overview, credits105s, presented-by/dancing258s. No exit seen. Loudness−26.89LUFS/−13.29dBTP/LRA4.70LU; this is measurement-only, not normalized output or listening judgement.
- Evidencia: PNGs in phase5, retained owner.mp4/review.mkv/raw.mkv; SHA index above. No new recording, edit of originals or finalize.
- Contraste independiente: game ending log movie2/0→dance0/0 and trace root27 agree with bounded visual sequence. Rejection prevents claiming accepted frame-by-frame coverage or exact sync.
- Dictamen: útil para explicar timeout limitations, not gameplay acceptance; subjective audio/exit/campaign unverified.
- Medición: DC reports contact sheet7.52s, four stills2.51s, loudness7.17s; preparation/review/reference unmeasured. Ahorro no medido.
- Decisión / siguiente paso: keep failed take; lead assesses credit duration/timeout and jitter offline before authorizing any new take. No±2frame guarantee.
