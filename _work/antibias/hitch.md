# Micro-tirones en partida (VS) - estado 2026-12-13

## Síntoma (owner)
"note en la partida unos micro tirones, incluso la musica se paraba unos milisegundos".

## Instrumentación TEMP (árbol de build, quitar antes de publicar)
- `psxrecomp/runtime/src/frame_pacing.c`: `PSX_PACER_LOG` escribe por fotograma `frame delta_us late_us`;
  `PSX_AUDIO_LOG` escribe cada 60 fotogramas `frame fill target underruns drops` usando `psx_audio_out_stats` (main.cpp:4616).
- Exe desplegado en exp-8mb: 25DCD090F972B494353A0E89BB6C82AEDE1229DF0B5DDED5F12E7A9739CC93F8.
  Respaldo `BAG2JP.exe.bak-pre-hitchlog` = FB63BAFB556AA9EF60836485F505015FC9E555BE47FF23E88410A1E57D6BECB4 (canónico).
  PENDIENTE: retirar la instrumentación, reconstruir y redesplegar el canónico.

## Corridas (port_vs_rt.py, Heat vs Comet, NOREC=1, 300 s)
| corrida | buffer_ms | underruns | fill | tirones de frame (pacer) |
|---|---|---|---|---|
| hitchC | 30 | 2142 a los 76 s | 16-30 ms | frames 2059/2158 (~26-27 ms) |
| hitchD | 90 | 429 al final | 72-79 ms | 8776-8831 (36→29 ms), 2090/2188 (~27 ms) |
| hitchE | 120 | 0 | 93-108 ms estable | 2206 (28.4), 2107 (24.0), 4012 (23.3) |

- Ritmo sano en las tres: mediana 16.715 ms = 59.827 fps (rate NTSC exacto).
- Los tirones que quedan (25-36 ms, 3-5 por 4,5 min, mayoría al empezar la canción, grupo ~2050-2200 en las tres) NO son de audio: persisten con underruns 0.
- hitchA/B sin instrumentar no mostraron dips; el log de 228 s con dips 57/53/55 era de caught3, que llevaba capturas PrintWindow.

## Descartado
- Saturación de CPU/GPU/RAM (perf log: GPU 17 %, RAM sobrada).
- Disco y codificador de vídeo (pruebas grabadas anteriores).
- Buffer de audio: resuelto subiéndolo. `buffer_ms` está en `game.toml` L103 [audio]; con 120 ms no hay underruns.
  Valor actual 120; respaldo `game.toml.bak-hitch-test` = 30 ms (decisión del owner si se queda 120).

## Hipótesis abiertas
1. Carga de assets al empezar la canción (texturas/texture pack, shaders) - encaja con el grupo ~2050-2200.
2. Lecturas de CD/XA al inicio o cambio de pista - encajaría con "la música se paraba" y con el cluster de hitchD a mitad de canción.
3. Backlog de presentación (vsync immediate + frame gen x2).
4. Planificación del SO / otros hilos.

## Próximo experimento (decidido)
Segunda partida en el mismo proceso: si los tirones de inicio desaparecen, es carga única (shader/textura);
si se repiten, es por canción (CD/XA o assets por canción). Requiere extender `port_vs_rt.py` para volver
de la selección a una segunda partida sin reiniciar el proceso.
Alternativa: re-instrumentar la ruta Vulkan por fotograma (hunks de `PSX_VK_PERF_LOG` embebidos en
`_work/antibias/vk_full.diff`, ~40 hunks de feature a filtrar) y mirar wait/acquire/present en los fotogramas del tirón.

## hitchF (2026-12-13): 2 partidas en un proceso (`port_vs_rt_multi.py`, ROUNDS=2, buffer 120)
- CORRECCIÓN: el grupo ~2050-2200 NO es inicio de canción. En C/D/E/F la partida empieza en el frame ~3600
  (anchor ~5200); 2041/2140 caen en menú/selector (root 7 en el frame 1446). Ronda 0 en partida: solo 3947 (25.6 ms).
- Confusión: la ronda 0 (y C/D/E) acaba en row 2 / st=0x20000 (15×Left no llega a row 1); la ronda 1 en row 1 / st=0,
  así que es OTRO escenario/canción. La ronda 1 no es una repetición limpia.
- Ronda 1 (partida en el frame 16704, anchor en 18168): paradas de 214 ms (18071), 115 ms (18566) y 209 ms (18665)
  más 33 ms en 18324, todas con ráfagas de underruns (3903→9181→11847, fill salta a ~225 ms). La transición
  resultados→selector (15707/15886, 75-91 ms) también llevó underruns (→3871).
- Lectura: las paradas grandes son por canción/carga (coinciden con underruns, compatible con CD/XA o carga de assets
  bloqueante) y no son carga única de shaders. Sin el confusor del escenario aún no queda discriminado.
- Siguiente: forzar el mismo escenario en las dos rondas (fijar el row por igualdad, no con Left×15) y repetir;
  instrumentar lecturas de CD/XA (hilo + duración) en los frames 18000-18700.

## hitchG (2026-12-13): 2 partidas, MISMO escenario (STAGE_ROW=2, st=0x20000 en ambas)
- Underruns 0 en toda la corrida. Picos: 2059/2157 (menú, mismos frames que C-F: evento determinista fuera
  de partida) y 8805 (36.8 ms; ronda 0, ~5200 frames tras empezar; coincide con hitchD 8776-8831).
- Ronda 1 (frame 16644-28146): CERO picos; en el frame equivalente a 8805 (~21843) no hay nada.
- CONCLUSIÓN: los tirones son cargas de primera vez que luego quedan cacheadas en el proceso
  (creación de pipelines/shaders o subida de texturas o texture pack por asset), no CD/XA por canción: repetir
  la canción no los reproduce. Un escenario nuevo (hitchF ronda 1) desencadena cargas grandes de primera vez
  (100-214 ms) que además vacían el audio.
- Siguiente: identificar qué se crea en esos frames (log por creación de pipeline Vulkan o subida de
  textura/texture pack con frame y duración) en ronda 0 de row 2 (8805) y row 1 (18071/18665);
  remedio probable: caché de pipelines persistente o precarga/compilación asíncrona.

## hitchH (2026-12-13): 1 partida, proceso nuevo; pretendía row 1 pero quedó en row 2 (Left desde row 0 no llega a 1)
- 0 underruns; en partida, ningún pico >1.5×. Solo el del menú, 2187 (26 ms). El pico de 8805 de G/D NO se repitió:
  no es determinista. Los tirones de row 2 en primera partida son esporádicos.
- hitchI: el mismo experimento con STAGE_KEY=Right para llegar a row 1 en la primera partida (¿se reproducen las paradas de 100-200 ms de F?).

## hitchI (2026-12-13): row 1 (st=0) en la primera partida, con STAGE_KEY=Right
- Se reproduce: 195 ms (7458) y 201 ms (7931) con ráfagas de underruns (→4294→6854). Sin relación fija con la canción.
## hitchJ: falló (PortMem "RAM base not unique"), el juego quedó en modo demo unos 15 min sin entrada
- Aun así, 12 paradas de 190-240 ms a partir de 402 s (24095, 24653, 34637...). Las paradas NO necesitan entrada ni VS.
  El fichero de pilas se perdió (lo borré antes de que terminara el muestreador).
## hitchK: modo demo, 7 min, con muestreador cada 10 ms
- Sin paradas grandes (solo 12796/12833, ~30 ms). Las paradas dependen de qué demo o escenario sale.
- hitchL: modo demo, 16 min, con muestreador (`stacksample.py` + `stackwin.py` + `exe.nm`).

## Herramientas y logs
- `stacksample.py <pid> <out.jsonl> [ms]` (muestreo de pilas por hilo), `stackwin.py <jsonl> exe.nm <frames...>`,
  `exe.nm` = llvm-nm del exe 25DCD090.
- `_work/antibias/port_vs_rt_multi.py <tag>` (ROUNDS=n, mismo proceso; la vuelta al selector se hace con Circle)
- `hitchF_pacer.log`, `hitchF_audio.log`, `hitchF.out`
- `_work/antibias/hitchscan.py <pacer> <audio>`
- `_work/antibias/hitchC/D/E_pacer.log`, `hitchC/D/E_audio.log`, `hitchC/D/E.out`

## hitchL (2026-12-13) - demo 16 min + sampler: CAUSA PROBABLE
- Pacer stalls 13-15x (~220-250 ms) at t=319.9, 341.9, 396.3, 409.9, 426.2, 435.7, 454.8, 517.8 s.
- stacksample frame field useless (bag2jp_frame.txt stale in demo); aligned by wall clock (pacer log created +3.36 s after sampler t0).
- Emulation thread (tid 61732) in stall windows: scan_one_cache_dir / scan_tier_cache_dirs / rebuild_lazy_manifest_index (overlay_loader.c:2146-2173) = overlay_loader_rescan() called from autocompile.c:1487 after every productive background compile run. 454.8 window: SDL_DINPUT_JoystickDetect (WIN_PumpEvents -> SDL_UpdateJoysticks), second candidate.
- exp-8mb cache = 39,741 files / 940 MB; new DLLs written during run at t=339-341, 386-396, 405, 425, 435, 515 s -> match the stalls 1:1 (within the compile->rescan delay).
- Conclusion: full cache directory rescan (~40k files) on the emulation thread after each autocompile batch blocks guest + audio ~200 ms. Not GPU waits. Explains: non-deterministic (depends on which overlays are new), row 1 vs row 2, attract mode without input.
- Fix candidates: (a) incremental rescan of only the newly published artifacts (paths already reported by the compiler result), (b) build the index on the watch/prepare thread and swap it at vblank. Testers with a warm cache see it less, but any new overlay triggers it.
- Evidence: hitchL_pacer.log, hitchL_stacks.jsonl (406 MB), hitchL_emu.txt.


## 2026-12-13 Phase 1 (A) incremental overlay index - build/test/review
- Ghidra not required: host runtime code (overlay_loader.c/autocompile.c), no game logic/MIPS.
- Change: overlay_loader_index_published() indexes only PSX_SHARD_PUBLISHED DLLs at batch end; full overlay_loader_rescan() kept at init and as fallback (overflow, parse_fail, markers < shard_ok, path outside cache dirs, POSIX). Span HSPAN_LOADER_INDEX_PUBLISHED.
- Build: `ninja -j2` in build-win-perf-next -> BAG2JP.exe linked OK.
- Host test: autocompile_publication_test built directly with llvm-mingw (-DPSX_AUTOCOMPILE_TEST=1) -> PASS exit 0 (stub returns 0: covers fallback path only).
- Patch: patches/psxrecomp-fix-incremental-overlay-rescan.patch (generator _work/antibias/mkpatch_incr.sh; git apply --check -R OK; no mode changes).
- Cold review: APROBADO. Open nits: s_run_published (3 MB) never freed; manifest_ok=0 entries only retried on full rescan; n>=shard_ok could miss a DLL if extra markers coincide with an unannounced ok shard (degrades to interpreter until next full rescan; robust fix = published= counter in PSX_SHARD_RESULT); snprintf truncation unchecked.
- Pending: deploy to exp-8mb + 16-min demo run with stacksample/hitchscan (in-game run needs owner OK).

## 2026-12-14 - Phase 2 (C) start
- Context7 SDL Wiki: SDL_HINT_JOYSTICK_THREAD default is "1" (separate thread for device-change messages on Windows); SDL_HINT_JOYSTICK_DIRECTINPUT default "1". Runtime does not set JOYSTICK_THREAD; it sets HIDAPI=1, RAWINPUT=0, ALLOW_BACKGROUND_EVENTS=1 (main.cpp:21189-21204). Pump sites: main.cpp:7359, 9086 drain_host_events, 9452, 9856, 9867, 22044.
- Implication: device-change handling already has its own thread; the residual emu-thread cost is likely SDL_PumpEvents processing/opening devices (HIDAPI/DirectInput) when a pad is (dis)connected. No code change yet.

## 2026-12-14 Phase 2 (C) SDL joystick update off the emulation thread - build/test/review
- Ghidra not required: host runtime (SDL input), no game logic/MIPS.
- Cause (SDL 3.4.10 source): SDL_UpdateJoysticks holds SDL_LockJoysticks and runs WINDOWS_JoystickDetect -> SDL_DINPUT_JoystickDetect (full DirectInput enumeration) on any HID change, on the pumping thread.
- Change: runtime/src/psx_pad_thread.c + include/psx_pad_thread.h: thread psx_pad (AUTO_UPDATE_JOYSTICKS=0, SDL_UpdateJoysticks + gamepad snapshot every 1 ms); main.cpp SDL_GameController* calls remapped to snapshots; rumble queued; PSX_PAD_THREAD=0 disables. Hooks: main.cpp include + psx_pad_thread_start() before refresh_player_devices(); runtime.cmake; CMakeLists pad_thread_test.
- Build: first attempts failed (windres Permission denied: PATH; vulkan.h missing: VULKAN_SDK) 102/113 s; fixed cmd (VULKAN_SDK=/usr + llvm-mingw PATH) rc=0 200 s; rebuild after review fix rc=0 45 s.
- Host test test_pad_thread.exe (virtual gamepad, joystick lock held 200 ms): PASS worst read 0.001 ms; negative control PSX_PAD_THREAD=0 worst 190.357 ms FAILED rc=1. 1.2 s.
- Cold review 1: DEFECTS (high: thread held s_lock during SDL reads/rumble -> readers could still stall; refcount on repeated open). Fixed: s_io_lock -> s_lock order, SDL reads/rumble outside s_lock, slot refs. Cold review 2: OK (nits: first pass of a new slot falls back to SDL; stop must run on emu thread).
- Patch: patches/psxrecomp-fix-pad-thread.patch 17038 bytes (_work/antibias/mkpatch_padthread.py; reverse-check OK).
- Pending (needs owner OK): deploy + demo run plugging/unplugging a pad; both players detected; no input-related hitch.

## 2026-12-14 Phase 3 (step 1-2) Ghidra load path + compile-phase instrumentation
- Ghidra MCP (SLPM_862.19, sha256 ea5a1668...851efe, 1324 fn): only code load path main -> FUN_8002bb98 (module switch; next module DAT_8005f7cc, current DAT_8005d3d4) -> FUN_8002bac8 (table 0x80051934 archive idx; idx>=5 decompress FUN_8001f560) -> FUN_8001fa6c copies to overlay base 0x8008F890, zeroes BSS, DrawSync, FlushCache. FlushCache other callers are only BIOS patch libs. Overlay code changes only on module switch.
- Runtime: autocompile seeds only observed PCs (overlay_autocapture_tick -> autocompile_request); compile-on-load of a whole region needs tool support (open question for step 3).
- Change: runtime/src/psx_phase_log.c + include/psx_phase_log.h, opt-in env PSX_AC_PHASE_LOG=8005d3d4,8005f7cc prints "psxrecomp: acphase frame= ev=capture|compile_start|dll_published|compile_done a= b= <addr>=<word>" to stderr. Hooks overlay_capture.c (2), autocompile.c (2), main.cpp bind(memory_get_ram_ptr, &g_psx_ram_mask, &s_frame_count).
- Pre-existing host-test link failures fixed (from phase 1 rescan patch / host_span): overlay_loader_index_published stub in test_autocompile_degraded.c + test_autocompile_toolchain_hash.c; host_span_ring.c in overlay_capture_guard_word_test.
- Host tests: new script _work/antibias/rt_tests.sh (standalone runtime project, PSX_RECOMP_UI=OFF; run exes with llvm-mingw x86_64-w64-mingw32/bin on PATH for libc++.dll). overlay_capture_retry, overlay_capture_guard_word, autocompile_publication, autocompile_degraded, autocompile_toolchain_hash: all rc=0. Full build rc=0 (0 errors).
- Cold review 1: defect (medium: fixed 2 MB mask aliases addresses on 8 MB RAM) -> fixed with live g_psx_ram_mask. Cold review 2: OK.
- Patch: patches/psxrecomp-phase-log.patch 9976 bytes (_work/antibias/mkpatch_phaselog.py; reverse-check OK).
- Next: step 3 design (enqueue whole-overlay compile at module switch / block loading screen with timeout) - check whether compile_overlays.py can compile a region without seed PCs. Step 4 (cold-cache VS recorded run with PSX_AC_PHASE_LOG) needs owner OK.
- Step 3 finding (compile_overlays.py:7812): root enrichment (default on) derives image-local static roots from the captured image, so a capture taken right after the module switch (FUN_8001fa6c/FlushCache, base 0x8008F890) with few seed PCs may already cover most of the overlay. Next: measure coverage of an early capture offline (--only-region 0x8008F890 on an existing capture with seeds trimmed to the entry) before designing a runtime trigger.

## 2026-12-14 Phase 3 step 3 offline measurement (early capture coverage)
- Tool: _work/antibias/early_capture.py <ram.bin> <out.json> <load> <size> [seeds] -> synthetic v3 capture; compiled with compile_overlays.py --compiler tcc (exp-8mb overlay_toolchain tcc) --jobs 2 --force, out _work/antibias/early/.
- No seeds (ram_smoke.bin, 0x8008F000 size 0x20000): "no shared walk-root seeds", built 0, rc=0 1 s. Root enrichment needs at least one seed.
- Ghidra MCP (get_program_info SLPM_862.19): FUN_8002bb98/FUN_8001fa6c confirm loader (copy, zero BSS, DrawSync, FlushCache); RAM dump ram_8000_b.bin (8 MB, cur module 0x13) shows the module image at 0x8008F890 starts with a header word (5) + table of entry pointers (0x80090250, 0x8008fef8, ...): 20 in-region pointers = deterministic seeds available at load time.
- With those 20 seeds (size 0x30000): 125 functions, 1 shard built OK, failed 0, rc=0, 10 s (tcc). Ranges manifest 252 lines.
- Comparison: exp-8mb gameplay cache holds 113 .ranges files for region 0008F000, each 1-9 functions (fragments compiled one by one as PCs were observed = mid-song compiles/hitch sources).
- Conclusion: seeding a capture from the module entry table at module switch is feasible and covers far more in one shard. Next: runtime trigger (detect write of the overlay base after FlushCache / module switch, read the header table, request capture with those seeds, optionally hold the loading screen with timeout), host test, patch, cold review.

## 2026-12-14 Phase 3 step 3 runtime trigger (compile-on-load seeding)
- Change: overlay_capture.c opt-in PSX_AC_EARLY_SEED=<hex base> (BAG2: 0x8008F890). Each autocapture tick reads the entry table after the header word (KSEG0 pointers into [base, base+1 MB), single zeros allowed, stops at double zero/non-pointer, max 64 words); when its signature is stable for 2 ticks and differs from the last seeded table, entries are injected as exec/dispatch/KSEG0 evidence and one capture is forced (bypasses interval, activity floor and cooldown; still waits for !cdrom_load_in_progress and provider idle). Seeds re-injected right before the write; failed write keeps force with autocap_write_retry_delay backoff. Phase log events early_seed (n, base) and capture_early. Env unset: one getenv, then one compare per tick.
- Host test runtime/tests/test_overlay_capture_early_seed.cpp (new target overlay_capture_early_seed_test): PASS (seeds emitted, unchanged table not recaptured, changed table recaptured). overlay_capture_retry_test and guard_word_test PASS. Command: wsl bash _work/antibias/rt_tests.sh <targets>, exes run with llvm-mingw x86_64-w64-mingw32/bin on PATH. Full build rc=0 (build_perf_next.sh), twice (before/after review fixes).
- Cold review 1: defects (medium: failed write retried every tick without backoff; low: evidence cleared by game stores before forced capture) -> fixed. Cold review 2: OK; residual low notes: while a failed forced write waits, a newer module's table is not polled (old entries re-injected = unused code compiled at worst); a permanent write failure keeps the force branch blocking periodic captures.
- Patch: patches/psxrecomp-early-seed.patch 13258 bytes (_work/antibias/mkpatch_earlyseed.py; reverse-check OK).
- Not done: in-game measurement (needs owner OK): cold-cache VS run with PSX_AC_EARLY_SEED=8008F890 PSX_AC_PHASE_LOG=8005d3d4,8005f7cc, compare first-DLL frame vs song start and mid-song compile count. No loading-screen hold implemented (decide after measurement).

## Phase 4 step 1 (2026-12-14)
- cache_inventory.py: exp-8mb cache 1.00 GB; stale gcc.old 498 MB + tcc.old 74 MB; 211 leaked tcc_inc_* (~185 MB); region 0008F000 66 tiny .ranges fragments.
- Fix: compile_overlays.py _bom_free_incdir registers atexit rmtree (patches/psxrecomp-tcc-incdir-cleanup.patch, both the tools/ and overlay_toolchain/ copies). Check: call + process exit -> dir removed (Test-Path False); import of both copies OK. Deployed overlay_toolchain copy in BAG2JP-exp-8mb still has the old version until redeployed (needs owner OK). Cold review optional (host tool), omitted.
- Dedupe analysis (cache_dedupe.py, read-only): region 0008F000 has 89 fragments with 633 identity entries but only 232 unique (entry, code_crc); 17 fragments are fully covered by others, so deleting them would reclaim 2.47 MB of DLLs and leave 72 fragments. Compared with the 572 MB of stale/leaked compiler dirs, dedupe is minor: the real cleanup for a shipped cache is dropping old codegen tags and tmp dirs.
- Next: Phase 4 step 2 (coverage walk) needs in-game runs (owner OK). No cache files deleted in this session.

## 2026-12-14 In-game runs with the perf-next build (owner said "procede")
- Deploy: copied build-win-perf-next/BAG2JP.exe (sha256 CB8BE4D8...) over D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb/BAG2JP.exe (previous netplay exe backed up as BAG2JP.exe.bak-20261214-1238-pre-hitch2). Expanded-ram mod state untouched (state.toml lists bag2jp.experimental.expanded-ram).
- Smoke (bag2_2p.ps1): game started, stdout shows "pad thread active (SDL joystick update off the emulation thread)". 20 s.
- Cold-cache VS run (bag2_run.ps1 -Tag hitch-p3-cold, Heat vs Heat, keyboard pads): moved all 0008F000_* files (339, 10.17 MB) out of the cache to a backup, ran with PSX_AC_EARLY_SEED=8008F890 PSX_AC_PHASE_LOG=8005d3d4,8005f7cc PSX_PACER_LOG/PSX_AUDIO_LOG, then killed the game and restored the cache (6 files already rebuilt identically in .ranges; 2 DLLs kept from the new build; backup deleted after hash check).
- Phase log result: early_seed fired in-game at frame 3205 with 33 entries (module 8005d3d4 changed to f), capture_early at 3421, first cold compile 3422-5055 (34 shards). After that 12 more capture/compile cycles; every one built 0 shards except one that built 1 shard (13729-14473). So compile-on-load works in the real game, but the module still needed one later shard.
- Pacer (first 14281 frames, hitchscan.py): median 16.715 ms (59.83 fps); 8 spikes >1.5x; worst deltas 252 ms (frame 3314) and 261 ms (frame 4949), both around startup/selection right after the module load; the rest <= 38 ms. Audio: underruns counter never grew (drops value constant).
- Cannot state exact per-song compile counts: no reliable song boundary in the logs (songframe resets constantly), so I did not claim "0 compiles during songs". The only shard built after the initial batch was 1, at frames 13729-14473.
- Not possible here: pad plug/unplug test (no physical pad under my control) and the 16-min demo sampler run; the pad thread is confirmed active but hotplug behavior is still unverified in-game.

## 2026-12-14 Index-fallback diagnosis attempts (why the full rescan follows a productive compile)
- Owner priority stated: no stalls while dancing is non-negotiable; cache cleanup comes after.
- Diagnostic 1 (exe sha256 16BCF21D...): autocompile.c fallback branch prints `index fallback: seen pub_n ok pub_ovf parsefail lazyovf` before overlay_loader_rescan(). Full build rc=0 (~45 s). Deployed over BAG2JP-exp-8mb (previous exe backed up as BAG2JP.exe.bak-20261214-1314-pre-idxdiag).
- Unproductive repro attempts (nothing compiled, so no line): bag2_2p.ps1 with early-seed env; bag2_run.ps1 -Tag idxdiag; bag2_run.ps1 -Tag idxdiag2 with 459 region-0008F000 cache files moved out (restored afterwards from cache-cold2-20261214, verified 0 missing/0 size diff); repro_fallback.ps1 (20 cache files moved out, standard Heat-vs-Heat pick, waited 423 s for compile_done, then killed and restored); boot repro with the main-exe base segment (seg-kuseg 00002000 dll+ranges) moved out for 152 s (restored). The games stayed in menus/BGM or booted without a productive compile; the harness 2P pick reached a match in the earlier hitch-p3-cold run, so this is flaky, not a regression.
- Diagnostic 2 (exe sha256 7141F67B...): overlay_loader_index_published now records a reason code (2 lazy overflow/args, 3 alloc, 11 canonicalize, 12 no slash, 13 name parse/immutable, 14 dir not published, 21 CACHE_IDX_CAP, 22 GetFileAttributesExA, 23 lazy_manifest_index_entry) exposed via overlay_loader_published_reason()/overlay_loader_cache_idx_count() and printed in the fallback line as reason=N idx=N. Build rc=0. Deployed (backup BAG2JP.exe.bak-20261214-idxdiag3). Attract-demo run started to catch the rescan that the 16-min demo reproduced 8 times.
- Note: the game writes psxrecomp diagnostics to stderr -> _work\np_logs\twop.err (stdout in twop.out).

## 2026-12-14 Index-fallback root cause (offline probe): codegen-hash namespace drift
- Probe: added a `probe <shard-path> <unused>` scenario to runtime/tests/overlay_pair_dedup_harness.c (prints published/reason/idx) plus _work/antibias/probe_stubs.c (g_psx_mod_function_entry_hooks, psx_mod_memory_address, psx_mod_immediate_select) and host_span_ring.c in the link. Built with WSL llvm-mingw (x86_64-w64-mingw32-clang, Windows path needed because overlay_loader_index_published is `#ifdef _WIN32`): probe_pub.exe.
- Result against the real exp-8mb cache with a real shard (SLPM-86219/tcc/win-x64/cg18_4d5baabf_gc4ceb1ca1_f2/00027000_190067C7.dll): `published=0 reason=14 idx=0` = the shard's canonical dir is not one of the six dirs the runtime derives from its compiled-in PSX_OVERLAY_CODEGEN_HASH.
- Why they differ: the runtime exe (built from the tree) carries overlay_codegen_hash.h = 0xfc141295 (psxrecomp/runtime/include, regenerated after changes to files listed in codegen_hash_sources.cmake, e.g. tools/compile_overlays.py). The bundled toolchain the child runs uses --runtime-include = <install>/overlay_toolchain/include, whose overlay_codegen_hash.h (2026-12-03) still says 0x4d5baabf. compile_overlays.py only reads that header for the cache tag, so the child writes every new shard under cg18_4d5baabf_gc4ceb1ca1_f2 while the runtime indexes cg18_fc141295_gc4ceb1ca1_f2.
- Consequence: overlay_loader_index_published returns 0 (reason 14) after every productive compile -> autocompile.c falls back to overlay_loader_rescan() on the emulation thread (full cache walk, 272-303 ms in the 16-min demo, exactly one per compile_done with ok>0).
- Side effect found: main.cpp refuses the bundled toolchain when <install>/overlay_toolchain/include/overlay_codegen_hash.h != the runtime hash (PSX_OVERLAY_ALLOW_STALE_TOOLCHAIN=1 overrides). Current exe run: "psxrecomp: tcc tier active but no bundled toolchain ... (overlay gaps -> interpreter)" -> no compiles at all now.
- Repro run in progress: 12 newest tcc shards (001CC000..001DF000, 36 files) moved to _work/antibias/force_compile_backup, bag2_2p.ps1 with PSX_OVERLAY_ALLOW_STALE_TOOLCHAIN=1 PSX_AC_PHASE_LOG=8005d3d4,8005f7cc PSX_PACER_LOG=_work/antibias/diag_pacer.log to catch the fallback line with reason=14 in-game, then restore.
- Candidate fixes (next): (a) index published paths regardless of leaf (derive tier/segment from the path) so a toolchain namespace drift cannot force a rescan; (b) keep the toolchain and runtime hashes in sync (or allow the stale toolchain deliberately); (c) longer-term, rescan off the emulation thread.

## 2026-12-14 Index-fallback in-game reason captured (pub_n=0: stale toolchain does not print the publish marker)
- Run: bag2_2p.ps1 with PSX_OVERLAY_ALLOW_STALE_TOOLCHAIN=1 PSX_AC_PHASE_LOG=8005d3d4,8005f7cc PSX_PACER_LOG, current diag exe 7141F67B; 12 newest tcc shards moved out beforehand and restored afterwards (36 files, force_compile_backup).
- Captured in twop.err: `psxrecomp: index fallback: seen=1 pub_n=0 ok=3 pub_ovf=0 parsefail=0 lazyovf=0 reason=0 idx=0`. So 3 shards were built but ZERO publish paths reached the parser, the incremental index was never attempted (pub_n < ok) and the runtime rescanned the whole cache on the emulation thread.
- Cause: the bundled overlay_toolchain/compile_overlays.py in BAG2JP-exp-8mb (2026-12-03) does not print `PSX_SHARD_PUBLISHED <path>`; the current psxrecomp/tools/compile_overlays.py does (grep: install 0 hits, repo 1). The runtime parser expects the marker.
- Secondary drift in the same toolchain: include/overlay_codegen_hash.h said 0x4d5baabf while the runtime expects 0xfc141295 (main.cpp then refuses the bundled toolchain unless PSX_OVERLAY_ALLOW_STALE_TOOLCHAIN=1; the probe earlier confirmed that foreign-leaf paths would also fail index with reason=14).
- Fix applied to the experimental install (backup _work/antibias/toolchain_backup_20261214): copied psxrecomp/tools/compile_overlays.py and the generated runtime/include/overlay_codegen_hash.h into BAG2JP-exp-8mb/overlay_toolchain (+include). Old shards under cg18_4d5baabf_* are now unused (dead namespace, ~1 GB) - Phase 4 cleanup candidate.
- Verification run in progress: bag2_2p.ps1 with phase+pacer logs, no stale-toolchain override; expect "tcc tier using bundled toolchain", compiles under cg18_fc141295_* and NO index-fallback lines.

## 2026-12-14 Index-fallback verified fixed in-game (zero stalls around compiles)
- First verification run failed: the child refused with "psxrecomp-game.exe was built from emitter sources hashing 4d5baabf, but the runtime tree stamps cache tag hash fc141295 ... Rebuild the recompiler first" (install exe was dated Dec 4). Rebuilt psxrecomp-game in D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp/recompiler/build-win-aot (WSL, llvm-mingw on PATH, plus a windres shim in _work/antibin because the toolchain ships only prefixed windres names) and copied it into BAG2JP-exp-8mb/overlay_toolchain (old exe overwritten; it was the stale one).
- Verification run: bag2_2p.ps1 2P idle demo, PSX_AC_PHASE_LOG=8005d3d4,8005f7cc, PSX_PACER_LOG=_work/antibias/diag3_pacer.log, exe 7141F67B (diag). 57,900 pacer frames (~16 min), 36 productive compile_done events (a>0).
- Result: `index fallback` lines in twop.err = 0 (whole run). Pacer median 16.715 ms; worst after startup 61 ms at frame 3175 (match start / module load); worst around every mid-song compile_done window (e.g. 37125, 47301, 57360, 37758, 47939) = 16.8-17.0 ms. The previous 272-303 ms rescan stalls are gone.
- Shards now land in cache/SLPM-86219/tcc/win-x64/cg18_fc141295_gc4ceb1ca1_f2 (291 files after the run).
- Residual: a few ~32-33 ms frames at frames ~8000-8400 (not tied to compile windows) - not investigated yet.
- Durable hardening still pending (decision): (a) index published paths regardless of leaf, (c) move the fallback rescan off the emulation thread.

## 2026-12-14 Hardening: index foreign-leaf shards, defer fallback rescan
- Change (psxrecomp runtime): overlay_loader_index_published() no longer rejects a published path whose leaf is not one of this runtime's codegen-namespace dirs. It indexes the shard from its real canonical directory (dedup by path), derives the tier from the path relative to the cache root, keeps the cache-root confinement (otherwise reason 14 + fallback), guards path truncation (reason 24), and logs one loader_log line per call. autocompile.c (Windows) defers the fallback full rescan to the next CD load while the CD is idle (s_rescan_pending, executed in poll_main only when not AC_RUNNING); POSIX keeps the immediate rescan.
- Evidence: offline probe (overlay_pair_dedup_harness `probe` scenario, WSL llvm-mingw, _work/antibias/probe_pub2.exe): old-namespace shard cg18_4d5baabf.../00027000_190067C7.dll -> published=1 idx=1 (before the change: reason=14); a shard-named copy outside the cache root -> published=0 reason=14. Host tests 6/6 pass (overlay_capture_early_seed/guard_word/retry, autocompile_publication/degraded/toolchain_hash). Full build rc=0.
- Patch: patches/psxrecomp-index-publish-hardening.patch (10158 bytes; reverse-check OK), generated by _work/antibias/mkpatch_idxhard.py.
- Cold review round 1 (real defects, fixed): pending flag never consumed on POSIX; tier from a "/tcc/" substring never matched canonical backslash paths; no cache-root confinement on foreign paths; repeated log lines; unchecked path truncation. Round 2 (after fixes): no high/medium. Lows: pending not cleared after an immediate rescan (fixed); pending could run while a compile run was active (fixed: only when not AC_RUNNING); tier heuristic scanned the whole absolute path (fixed: relative to root); foreign entries are never revisited by later rescans (documented in the code); stderr vs loader_log (fixed); root-equality edge (fixed).
- Accepted limits: the deferred rescan may never fire if no CD load happens afterwards (those shards stay unindexed until restart), and a rescan that is a no-op (loads frozen) still clears the flag.

## 2026-12-14 Phase 4: cache cleanup of the experimental install (owner: "continua con la limpieza")
- Before: cache 1.12 GB. Moved out of D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb/cache (backup _work/antibias/cache-cleanup-20261214, 1006 MB / 44547 files): SLPM-86219/gcc.old_20261211_0949 (475 MB), SLPM-86219/tcc.old_20261211_0949 (71 MB), tcc/win-x64/cg18_4d5baabf_gc4ceb1ca1_f2 (265 MB, old codegen namespace, unreachable since the toolchain sync), tmp/ (229 leaked tcc_inc_* dirs ~190 MB + 5 tmp* compile working dirs).
- Verification (bag2_2p.ps1 idle, ~2.5 min, then stopped): game boots, "pad thread active", no errors; 42 new shards compiled into cg18_fc141295_gc4ceb1ca1_f2 (573 -> 615 files); cache/tmp empty afterwards (the atexit tcc_inc fix works in-game); twop.err without index-fallback lines.
- After verification the backup was deleted. Cache now 123 MB / 616 files.
- Not done: dedupe of .ranges fragments fully covered by others (small, a few MB; read-only tool _work/antibias/cache_dedupe.py remains for it).

## 2026-12-14 Despliegue y validación del exe con el blindaje (owner: "ookay continua con la validación y el despliegue")
- Desplegado build-win-perf-next/BAG2JP.exe sha256 D799375B6EA50FC2D81754619434DC472C30CBF78223D0388AB05F01122DE772 sobre BAG2JP-exp-8mb/BAG2JP.exe (anterior 7141F67B... guardado como BAG2JP.exe.bak-20261214-1650-pre-hardened). Incluye el parche de blindaje del índice.
- Run 1 (`bag2_run.ps1 -Tag hitch-hardened`, -Downs 3 por defecto = modo práctica), grabado con bag2_record.py (wgc, audio process, 300 s): finalize ACEPTADO (1210 latidos, 59.827 fps, 0 parones, audio process offset_s -0.766). Pacer: 13.441 frames, mediana 16.715 ms, CERO frames >100 ms, solo 2 >50 ms (arranque), 3 compilaciones productivas (frames 2543/3462/3706) con máximo de ventana 16.8-17.1 ms, cero líneas index-fallback. Peor frame a mitad de partida: 41 ms en el frame 13114 (sin relación con compilaciones).
  - El owner señaló (captura del menú de entrenamiento: SPEED 30, ROUTE NO.0, CAMERA NO.0, MOVE CAMERA, DISPLAY ON/OFF) que era el modo práctica, no 2P: correcto, `-Downs 3` cae en práctica; `bag2_2p_pick.ps1` documenta que `-Downs 1` es la partida 2P (P2 elige y confirma su popup y dificultad con M).
- Run 2 (`bag2_run.ps1 -Tag hitch-2p -Downs 1`), grabado: finalize ACEPTADO (2981 latidos, 59.825 fps, 0 parones, 10 eventos, audio process offset_s -0.335, pcm_sha256 b945d655...). Pacer: 27.181 frames, mediana 16.715 ms, CERO frames >100 ms, 1 frame >50 ms tras el arranque (53 ms en el frame 1695 = inicio de combate/carga de módulo), 11 compilaciones productivas (frames 3320, 4088, 4367, 5127, 5467, 5796, 6178, 6550, 6861, 7266, 7637) con máximo de ventana 16.8-17.1 ms, cero index-fallback. Modo confirmado 2P real por bag2jp_charsel_popup.log: "confirm: side 0 char 0 version BAG2 costume A" y "confirm: side 1 char 0 version BAG2 costume A", además de "stage carousel: 18 rows".
- Logs retenidos: _work/antibias/practice_pacer.log, practice_twop.err/out, 2p_pacer.log, 2p_twop.err; grabaciones en _work/recordings/hitch-hardened y _work/recordings/hitch-2p.
- Resultado: con el exe blindado no hay parones durante el baile en práctica ni en 2P (criterio innegociable del owner); no aparecen reescaneos completos.
