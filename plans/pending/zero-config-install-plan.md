---
status: pending-owner-approval
created: 2026-12-18
owner_request: "que el usuario final solo se tenga que preocupar por la instalación; todo lo demás configurado (recursos, etc.)"
related: plans/pending/low-end-igpu-optimization-plan.md
---
# Zero-config install plan

## Goal
User runs the installer, clicks Next, plays. No configurator, no Windows warnings, no runtime compilation, no manual resources.

## Current state (facts, 2026-12-18)
- NSIS installer `installer/bag2jp_release.nsi` already bundles game disc, BIOS, mods; writes `settings.toml`, `mods/state.toml`, memory cards only if absent.
- On fresh install it opens `BAG2JP_Config.exe`; the user must pick quality and press "Guardar y Jugar" (`bag2jp_release.nsi:107-125`).
- No code signing anywhere. Smart App Control on the laptop blocked the new unsigned `BAG2JP.exe` ("Una directiva de Control de aplicaciones bloqueó este archivo").
- Static overlays are consulted first, but uncovered PCs/segments (`seg-kuseg`, `seg-kseg1`) fall through to runtime TCC/gcc DLLs when `overlay_toolchain/` exists (`main.cpp:19244-19348`, `dirty_ram_interp.c:3178-3191`).
- Payload is assembled by hand; no reproducible release script.

## Work items
1. **Silent hardware autoconfig at first game launch** (`main.cpp`): if `settings.toml` has no `configured=true` marker, run `probe_hardware()`+`evaluate_autotune()` (already in graphics_configurator, G5) and write preset+renderer; installer no longer opens the configurator (stays as optional shortcut).
2. **No runtime compilation**: extend static overlays to every captured segment (KSEG0/KUSEG/KSEG1); ship without `overlay_toolchain/`; leftover misses go to the interpreter. Acceptance: 0 files in `cache/*/tcc` after a full song on laptop + 3090.
3. **Prewarmed resources**: ship generated `datashards` (if deterministic per build) so first run does no generation.
4. **Required mods locked on**: `mods/state.toml` template with `expanded-ram` + `8mb-ram` enabled; runtime refuses to disable them.
5. **Code signing** of `BAG2JP.exe`, `BAG2JP_Config.exe`, every DLL and the installer (owner decision below). Only real way to pass Smart App Control/SmartScreen without user action.
6. **Reproducible release script** `tools/release/build_release.py`: stage payload, sign, run `makensis`, hash manifest.
7. **Acceptance**: fresh Windows user profile on laptop (SAC on) and 3090 PC: install → first launch → song + fever + return, recorded; no dialogs, no TCC DLLs, preset auto-chosen (Low on Vega 3, Ultra on 3090).

## Defender hardening results (2026-12-18, unaccepted WIP)
- No runtime compilation: exp-8mb (exe 2E49922F…, static overlays KSEG0) run without `overlay_toolchain/` and empty `cache/.../tcc` via `_work/remote-laptop/test_no_toolchain.py`: full autoplay song, root=B avg 60.02 vbl/s (min 59), **0 TCC files**. KUSEG/KSEG1 aliases go to the interpreter (no measurable cost on 3090; laptop untested, blocked by SAC). beta-0.3.1 payload had shipped `overlay_toolchain/` (29 MB, python+tcc) and 816 prebuilt unsigned DLLs.
- `installer/release_payload.nsh`: excludes `overlay_toolchain`, `tcc`, `*.bak*`; deletes old `overlay_toolchain` and `cache/SLPM-86219/tcc` on upgrade. Not yet built with makensis.
- VERSIONINFO: `assets/version.rc` (build tree, linked via CMakeLists `if(WIN32)`) and `tools/graphics_configurator/resources/app.rc`; both show "Bust A Groove 2 PC 0.3.2.0".
- Configurator dropper pattern removed: it extracted embedded `WebView2Loader.dll` to disk and loaded it. Now loads the Microsoft-signed `WebView2Loader.dll` from the exe folder (must be in payload). `WebView2LoaderStatic.lib` is MSVC-only, does not link with llvm-mingw. Verified: window opens, WebView2 starts. Config tests pass.
- Open: `lsfg-vk.dll` in payload is Lossless Scaling (THS) — third-party proprietary; owner to confirm redistribution right.
- Pending: item 1 (silent autoconfig at first launch), build installer, Defender scan of payload, owner submits release at Microsoft Defender developer portal.

## Laptop slowness root cause (2026-12-19, measured)

- Vega 3 laptop ran root=B at 18-30 vbl/s. Cause: `mods/state.toml` had `psx.enhancement.internal-resolution` = `4k` (log: `scale=9x`, VRAM 9216x4608) plus `texture_filtering = "xbr"`; settings.toml `quality_preset = "low"` / `internal_resolution = "native"` do not override the mod.
- Refuted on the way: interpreter/TCC (0 kuseg/kseg1 captures), render-pass breaks (instrumented exe `1A4967DE…`: only 5-6 begins, 1-2 breaks per frame).
- With mod `native` + filtering `default`: root=B ~48 vbl/s (was 18-30), GPU 3D 17 % (was 65 %), WS 225 MB (was 450). Remaining limit is CPU: one emulation core 90-100 % on Ryzen 3 3200U.
- Shipped payload `game.toml` defaults to `internal_resolution = "4k"`, `texture_filtering = "xbr"`; payload state.toml has no resolution value. So every install renders 4K unless the configurator is saved. First-launch autoconfig must write the mod values (config_store.cpp already does this on save).
- Laptop test state: `mods/state.toml.bak-res`, `settings.toml.bak-g3`, `BAG2JP.exe.bak-prerp` hold the previous files.

## Owner decisions (2026-12-18)
- Signing: Azure Trusted Signing (now "Artifact Signing", Basic ~USD 9.99/month). Constraint found: Microsoft quickstart limits individual developers to USA/Canada; organizations to USA, Canada, EU, UK (+ a few others). Owner confirmed 2026-12-18: individual (persona natural) in USA → eligible. Owner must create the Azure subscription, Artifact Signing account and identity validation in the Azure portal (cannot be delegated).
- Configurator: kept as an optional shortcut; not opened by the installer.
- 2026-12-18 FINAL: owner has no budget for signing → ship UNSIGNED. Item 5 dropped. Smart App Control machines will block (documented limitation; download page explains SmartScreen "More info → Run anyway").
- Do the free Defender-hardening items: no runtime DLL generation (no `overlay_toolchain/`), no exe packers, fewer loose .exe/.bat/.ps1 in payload, full VERSIONINFO on exes, submit each release to Microsoft Defender developer portal before publishing (owner action).

## 2026-12-19: installer 0.3.2 candidate (WIP, unaccepted)
- bag2jp_release.nsi: fresh install runs `BAG2JP_Config.exe --autoconfig` (ExecWait, also in silent) instead of opening the configurator.
- Defaults: payload game.toml and patches/BAG2JP-game.toml now internal_resolution=720p, texture_filtering=bilinear (were 4k/xbr).
- Payload: installers-tester/beta-0.3.2/payload (copy of 0.3.1 without overlay_toolchain/*.bak*, + BAG2JP.exe 2E49922F, Config with --autoconfig, WebView2Loader.dll). Expanded-ram enabled in mods/state.toml.
- Output BAG2-BETA_Installer_0.3.2.exe, 1,905,952,897 B, SHA256 6076CAE3...7CCA.
- Laptop silent install (/S /D=D:\Games\BAG2JP-inst032): rc 0, no toolchain, preset low/vulkan/720p/bilinear, scale=3x, 0 cache DLLs, 60 vbl in menus/root 9 at 90 s, 711 MB private.
- Not yet: interactive install UI, 3090 PC install, recorded in-game validation, WDSI submission.

## 2026-12-19 (rev): owner rule for first run
Owner: the HUD must open after first install and do the autoconfig; if it is closed and the game is opened directly, the autoconfig runs only that first time.
- Config: save_config writes `autoconfig.done` (config_store.cpp); HUD init preselects recommendation when marker missing (webview_host.cpp). Tests pass.
- Installer: first install opens HUD again (not in /S); on update writes autoconfig.done so existing settings are kept.
- Runtime (build tree main.cpp, after arg parsing, _WIN32, not headless): if marker missing and BAG2JP_Config.exe exists, `_wspawnl(_P_WAIT, ..., --autoconfig)`. Exe 0D9B8B85... (also carries vk_perf rp counters). Framework patch still to export under patches/.
- Installer 0.3.2 rebuilt SHA256 35F68A78...0926. Laptop /S install -> no marker -> first game launch created marker, preset low, 720p, scale=3x, 60 vbl in menus.
- Pending: interactive install with HUD (owner), 3090 PC, recorded in-game validation.

## Partial submit (2026-12-19, WIP)
Build tree gpu_vk_renderer.c: fenceless partial submit every 24 ops (PSX_VK_PARTIAL_SUBMIT=0 disables). Exe F913E3F7... on laptop BAG2JP-test Low preset autoplay: root=B 60-61 vbl/s sustained t144-173 (before 47-49), one-core CPU 80-95%, GPU 43-50%. Pending: owner visual check, 3090 regression, patch export, rebuild installer 0.3.2.

## HD on low tiers (2026-12-19)
Laptop test card1.mcd was blank formatted (installed copy fine); replaced with shipped card (bak card1.mcd.bak-blank). HD textures+intro on Minimum/Low: root=B avg 53.5 vbl (min 38, 53/74 s <58), WS 827 MB -> HD textures reverted for Minimum/Low; hd_intro_enabled=true kept (presets.cpp). Rebuilt Config blocked on laptop by Smart App Control (Device Guard); not applied there yet.

- 2026-12-19: duck_texture_pack_invalidate occupancy bitmap (32x32 blocks, lazy rebuild) -> exe 3740E415; Shorty root=B avg 56.9 (21/70 <58), invalidate 4.0%->2.8%. Remaining top: interpreter exec_one_fetched 10.6%, PGXP ~14% total, spu_catch_up 3.3%. WIP, unaccepted, framework patch export pending.

- 2026-12-19 VS Shorty laptop: HD uploads (8 textures 3-4.5 ms each) happen only in menus t23-30, not in song; per-frame upload spreading gave no gain (reverted). Remaining in-song dips coincide with external CPU spikes (sihost/backgroundTaskHost, own powershell/WindowsTerminal tooling, Taskmgr 6-14%) per _work/remote-laptop/procmon.ps1. Scientific calculator open: avg 60.4/60.3 min 56 vs 60.4 baseline -> no gain.

- 2026-12-19 static overlays regenerated with fresh 2P VS capture (_work/perf-v5/merged_captures_vs2p.json, generated.vs2p/, exe 6C010885 in _ab/): 0 ovmiss, interpreter almost idle. Laptop 2P Shorty VS x3: 60.3 min53 lt58=1 / 60.5 min60 / 60.5 min59; core 72%->61%. WIP, unaccepted; temp diags still to remove; framework changes still to export to patches/.

- 2026-12-19 ROOT CAUSE of sporadic 110-140 ms frame stalls: the runtime streams sectors of the disc image (.bin) synchronously on the main thread during gameplay; when the sector isn't in the Windows file cache, the cached read triggers a physical DiskRead (ETW DiskIo/FileIo+CPU capture: 94.2 ms DiskRead while main thread waits in WrPageIn). Fix (WIP): ISOReader preloads each image segment into RAM at Open() (iso_reader.h BinSegment::data, iso_reader.cpp), serving ReadSector/ReadRawSector from memory; opt-out env PSX_ISO_NO_RAM_CACHE. Cost: +533 MB working set (ws ~0.89->1.42 GB), ~6 loads per session; log 'psxrecomp: iso ram-cache 237685 sectors (533.1 MB)'. Exe ED85A269 saved _ab/BAG2JP-isoram-ED85A269.exe. Standard 2P Shorty laptop measurements x6 consecutive: 60.5/min60, 60.4/min60, 60.4/min60, 60.5/min60, 60.5/min60, 60.4/min60 (all lt58=0, core 57-60%, gpu 61-65%, 0 rd_kb in frame during song); remaining >35 ms hitches occur only at t>128 after the 60 s window (end-of-song transition). Pending: remove TEMP diags, export framework fixes to patches/, verify full song-end flow, restore laptop mods state.

## PGXP: líneas finas en el rostro (observación del owner, 2026-12-19)

- Síntoma: líneas finas del color del fondo (azul/violeta) cruzando el rostro de Shorty (p. ej. frente/mejillas/mentón) durante el baile.
- Causa: corrección PGXP (`geometry_correction` + `perspective_texturing`) en el mod `psx.enhancement.pgxp`. Al corregir los vértices quedan costuras de menos de un píxel entre triángulos y se ve el fondo a través de ellas.
- Evidencia A/B en el portátil, misma ruta 2P Shorty vs Heat, capturas cada 250 ms en canción: con PGXP activo (`state_orig.toml`, log `geometry correction on, perspective texturing on (PGXP mod)`) aparecen líneas azules en el rostro; con PGXP desactivado (`state_nopgxp.toml` pgxp enabled=false + game.toml geometry/perspective=false, log sin línea PGXP) el rostro queda limpio. Recortes comparativos: `_work/remote-laptop/pgxp_vs_no_pgxp_shorty.png`, `pg_face_zoom.png` (PGXP on) y `ng_face_zoom.png` (PGXP off).
- No lo causan las texturas HD: el pack solo contiene reemplazos de UI, no de personajes 3D.
- Mitigación: desactivar el feature `pgxp` (y `geometry_correction`/`perspective_texturing` en `game.toml`) manteniendo 720p, filtro bilineal, texturas HD y cache RAM del ISO.
- 2026-12-19 (corregido): en Vulkan se portó la expansión de costuras que ya tenía OpenGL (`s_pgxp_seam` en `gpu_vk_renderer.c`). Verificado A/B con savestate congelado: con `pgxp_seam` fine las grietas del borde desaparecen (zoom 10x), sin desactivar PGXP. Se activa con `[video] pgxp_seam = "fine"` en game.toml o `PSX_PGXP_SEAM`. La mitigación de desactivar PGXP ya no es necesaria.

## Driver gráfico en el instalador (2026-12-20)

- El driver de AMD no se puede redistribuir (EULA) y es específico de hardware; en vez de empaquetarlo por defecto, `installer/psx_autotune.ps1` detecta GPU AMD con driver anterior a 2022 y, una vez por máquina (`autotune_state.json`), pregunta si descargar y ejecutar el instalador oficial de AMD (minimal setup 26.12.1) con UAC. La descarga necesita `-UserAgent` de navegador y `Referer https://www.amd.com/en/support/download/drivers.html` (el CDN de AMD responde Download-Incomplete sin ellos).
- `bag2jp_release.nsi` llama a `psx_autotune.ps1 -SoloDriver` tras copiar el payload (no toca `[video]`).
- Release de testers: casilla opcional en la página de carpeta que embebe el instalador web de AMD (`-DAMDDRIVER=<ruta>`, por defecto `_work\amd-driver\amd-26.12.1-web.exe`, 48 MB), lo extrae a `$INSTDIR\driver\` y lo lanza con UAC; autotune usa ese archivo en vez de descargar. Los releases normales no lo incluyen.
- Verificado: compilación makensis del `.nsi` con payload falso y driver real embebido -> instalador de prueba 47,481,793 B, solo los 2 warnings esperados.

## Frame-gen por refresco de pantalla (2026-12-20)

- Regla del owner: al autodetectar la calidad gráfica, si la pantalla no supera 60 Hz el multiplicador de frame-gen por defecto debe ser 60 (no 120); el usuario puede cambiarlo voluntariamente a 120 en el configurador.
- Implementado: `AutotuneRecommendation.frame_gen_multiplier` (`autotune_rules.hpp`), sección 4 en `evaluate_autotune` (`autotune_rules.cpp`: `monitor_refresh_hz <= 60` -> "60", por encima no se toca), serializado en `webview_host.cpp` (`serialize_recommendation_json`) y preseleccionado en primer arranque (`!autoconfig_done`); `ui/app.js` lo aplica en `autodetect_result` (el usuario puede seguir cambiándolo con los botones fg).
- Tests: en 144 Hz la recomendación no toca la elección guardada; en 60 Hz recomienda "60" (`test_configurator_core.cpp`, perfiles 1 y 2).
- Verificado: `build.sh tests` en WSL (llvm-mingw) -> ALL PHASE A CORE TESTS PASSED; `build.sh app` -> BAG2JP_Config.exe compilado; `node --check ui/app.js` OK.
- Además (owner 2026-12-19): el default absoluto también es 60 (`ConfigState::frame_gen_multiplier` = "60"; valores desconocidos normalizan a 60), no solo la recomendación de autodetección.
