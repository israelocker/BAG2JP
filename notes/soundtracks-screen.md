---
title: OPTIONS > SOUNDTRACKS screen
plan: plans/pending/options-soundtracks-screen-plan.md
status: phase2
---
# OPTIONS > SOUNDTRACKS

Plan aprobado 2026-12-06. Este archivo es la nota canónica: hechos, evidencia y siguiente paso.

## Fase 0 — evidencia (2026-12-06)

Ghidra MCP: `SLPM_862.19`, sha256 `ea5a1668…851efe` (solo exe principal). El overlay 002 no
está cargado en ese programa; se leyó con Capstone 5.0.7 sobre `assets/archive/system/002.dbi`
(sha256 `29b05c0b5371e70a…`, payload `bytes[12:]` en `0x8008F890`), script
`_work/soundtracks/ovl002.py`. No se afirma decompilación MCP del overlay.

### Música (exe principal, MCP)
- `FUN_800358bc(song, loop)`: arranca solo si `0x800892E8 == -1`; `CdControl(Pause)`,
  `Setfilter(1, song&7)`, `Setmode 0xC8`, `Setloc(pos[song>>3])` (tabla `0x80089270`),
  `ReadS`. Guarda `0x800892E8=song`, `0x800892E0=loop&1`, `0x800892EC=0` (contador).
  Es el far seek que nombra `cdrom.c` (namer → `[song_sync]`).
- `FUN_80035a10()`: `Pause` + espera, `0x800892E8=-1`, restaura volumen
  `FUN_80035ae8(0x800892F4)`.
- `FUN_80035ae8(vol)`: `CdMix` (L/R; mono si `0x8005D2D8`). Volumen base `0x800892F4`.
- `FUN_80035bf8` (tick): al alcanzar `0x800555A8[song]` s, para o reinicia si `loop`.
- Índice de canción = id de escenario: `0x8001E3CC..D8` copia `0x8005E666` a
  `0x80089240`; el overlay 005 llama `0x800358BC` en `0x800986EC` (nota bag1-stage-song).

### Overlay 002 (Capstone)
- Palabras originales: `0x80093764 = 0x0C007EFF`, `0x80093744 = 0x2442F958`,
  `0x8009355C/0x80093570 = 0x30420020` (coinciden con los guards del mod MODS).
- Límites de cursor desde `0x8009C790`: `0d 00 00 00 02 04 02 01 …`; menú 0 = `0x8009C794 = 2`
  (MODS lo sube a 3).
- Posiciones `0x8009C83C + i*8` (x, y en half +0/+4): 0 (70,83), 1 (70,112), 2 (70,141),
  3 (381,207 → MODS la reescribe a 70,170), **4 (0,0) y 5 (0,0) libres**, 6 (58,61) ya es
  de otro menú. SOUNDTRACKS usa la ranura 4 y límite 4.
- La rama `cursor==4 → bag2jp_lobby_ui_open` del mod MODS es inalcanzable hoy (límite 3);
  pasa a abrir SOUNDTRACKS.

### Lista y miniaturas
- Nombres: `b1n_bag2[16]` y perfiles BAG1 (`heat`, `strike`, `gaso`, `frida`) en
  `bag2jp_bag1_stage.c`; se exportan desde allí, sin duplicar.
- Miniaturas BAG2: `assets/archive/system/015.bpe/content/(29+id).png`, 186x60, ids 0–11
  (heat 29, strike 30, bi_o 38 ya verificados por `build_stage_previews.py`). Ids 12–15 no
  tienen miniatura en 015 → marco con nombre. BAG1: `popup_assets/*_bag1.png`.
- BAG1 en menú: el reemplazo FLAC (`b1m_filter`) exige raíz de baile; se añade un
  *preview* explícito en bag1-content para que filtro y namer lo acepten en OPTIONS.

### Autoplay por jugador
- `bag2jp.feature.autoplay` ya soporta modo 2 con máscara `ap_2p_mask` (bit1 = P2), con
  hooks de registro guardados (`0x8009A9DC`, `0x8009ADB4`, `0x8009ADC8`, ataques). No hace
  falta un hook invasivo nuevo; TEST PLAY fijará la máscara P2 solo durante la prueba.

## Fase 1 - API song_sync (2026-12-06, verificada en host)
- Patch `patches/psxrecomp-song-sync-api.patch` (se aplica tras los patches previos del
  framework): `runtime/src/song_sync.c` + `include/song_sync.h`: `song_sync_get/set`
  (satura ±5000, aplica en el siguiente far seek vía `cdrom_set_song_offset`), debounce
  300 ms (`song_sync_tick(song_sync_now_ms())` lo llama el mod por frame), flush atexit,
  edición en línea de `[song_sync]` conservando comentarios/CRLF y escritura atómica
  (`.tmp` + `MoveFileEx`). `cdrom_get_song_offset` público. `config_loader`: claves por
  canción saturadas a ±5000 y listadas en `song_offsets_clamped`; `main.cpp` fija la ruta
  y reescribe esas claves al arrancar. `start_offset_ms` sin cambios (±10000).
- Desviación del plan: no hay `song_sync_preview(name)`; el nombre de la vista previa lo
  dará el namer de bag1-content (override de menú), sin duplicar tablas.
- Tests: `song_sync_test` (registrado en runtime/CMakeLists, 11/11), 
  `video_enhancement_settings_test` PASS (saturación), `tools/test/test_soundtracks_sync.c`
  (aceleración SYNC 7/7). Build exe OK (workflow 20261206T094206565544Z). Sin prueba en juego aún.
- `installer/settings.toml`: comentario de rango actualizado (no se regenera instalador).

## Siguiente
Fase 2: vista previa (play/stop vía FUN_800358bc/FUN_80035a10, override del namer en
bag1-content, volumen FUN_80035ae8, música de menú pausada/restaurada).

## Fase 2 (2026-12-06) — verificada
- Toma `st_p2_j` (accepted, p99 12,9 ms): pantalla, filas, PLAY->STOP, audio ~6 s por PLAY y silencio tras STOP (RMS de owner.mp4), música de menú 15 restaurada al salir. Log: `play song=heat xa=0 audio_offset_ms=0`; `xa-seek to=37082 song=heat`.
- El exe de exp-8mb sale del árbol perf-next (frame-gen/PGO); port en `patches/psxrecomp-song-sync-api-perf-next.patch`; reconfigurar con `VULKAN_SDK=/usr` (`_work/soundtracks/reconf_perf.sh`).
- Jitter del grabador: arrancar `record` ya dentro de OPTIONS (los picos de arranque rompían p99).
- Defecto visual pendiente (Fase 3): la etiqueta SOUNDTRACKS en OPTION MODE (y 201) cae fuera del panel.
- Commit d46b5da. Siguiente: Fase 3.

## Fase 3 (2026-12-06) — SYNC y etiqueta verificadas
- Etiqueta: MODS y=164, SOUNDTRACKS y=184 (paso 20) dentro del panel; frame `st_p3_a` t=7 s.
- Toma `st_p3_a` (accepted): tres pulsaciones 10/20/30; mantener: lento (50->80->130->180->220 cada 0,25 s) y luego rápido hasta 5000 saturado; izquierda 4990->4950->4900->4850 lento, luego rápido hasta -5000 saturado. Recortes en `_work/soundtracks/st_p3_a/sync_tile.png`.
- settings.toml (exp-8mb, sin sección previa): game.err registra 5 escrituras `song_sync wrote 1 key(s)` (debounce); diff final = sección añadida `[song_sync]` + `heat = -5000`. Copia previa `_work/soundtracks/settings_before_p3.toml`.
- Exe desplegado 6E170DF801228641 (perf-next). Siguiente: Fase 4 TEST PLAY (autoplay P2) y tomas de medida +2000/-2000.

## Fase 4 (2026-12-06) — análisis TEST PLAY (Ghidra), bloqueada por decisión de alcance
- Tabla de raíces 0x8004E400 (índice = 0x8005D3D4): 0x0B -> 0x8001E804 (demo: subestado 0x8005D3D8 0 = FUN_8001E0F4 carga con personajes/escenario aleatorios, 1 = FUN_8001E578 juego de demo que acaba a 0xE10 frames o START y pinta DEMO, 2 = FUN_8001E744 sale a raíz 0x21 título); 0x13 -> 0x8009D264 (overlay, juego VS).
- FUN_8001E0F4: personajes 0x8005E6A0[p], disfraz 0x8005E668[p], escenario 0x8005E666 (= personaje rival), copia a 0x80089240/0x80089250.
- La demo no sirve para TEST PLAY (corta a los 60 s, texto DEMO, vuelve al título).
- En VS el escenario es el de un personaje elegido (carrusel bag1-content con 7 filas); la canción = id de escenario. Las canciones 12..15 no tienen escenario/personaje propio en el flujo VS normal.
- Opciones: (A) macro de mando desde el mod a través de los menús nativos (salir de OPTIONS, 2P, selección de personajes con rival aleatorio, dificultad, escenario) + parche guardado para volver a OPTIONS tras el resultado; (B) inyección de estado (personajes/escenario/modo 2) y salto directo a la raíz del cargador VS del overlay + parche de retorno. Ambas requieren parchear la transición posterior a la partida; (B) además saltarse los menús.

### Fase 4: escrituras de raíz 0x8005D3D4 en overlays (Capstone, skipdata, base 0x8008F890)
- Script: `_work/soundtracks/rootscan.py` (corregido: `md.skipdata=True`; sin él el desensamblado se cortaba).
- 002 (OPTIONS/menús): 3,4,2,0x1D,0x20,0x1F,5,8,6,0x15,0x20,6 (0x8009325C/0x8009327C salidas de OPTIONS), 0x21 x5, 0x14.
- 004: 0x1B (0x800928E8), 0x21. 005: 0x21, 0x20, 0x0F, 0x0E, 0x13 (0x8009D414 = entrada a VS gameplay), 0x17. 007: 0x0D.
- Base de 004/005/007 sin confirmar (se asumió 0x8008F890); verificar antes de parchear.
- Siguiente: identificar en 005 el cargador que precede a 0x13 (0x8009D414) y el estado de selección VS para la inyección.

### Fase 4: entrada VS confirmada (2026-12-06)
- Base 005 = 0x8008F890 confirmada: `jal 0x800358BC` (0x0C00D62F) cae en 0x800986EC, igual que el runtime.
- Tabla raíz 0x8004E400[0x12] = 0x8009D3B4 (offset 0x3E448 de slpm.bin); [0x13] = 0x8009D264.
- Raíz 0x12 (overlay 005, 0x8009D3B4): sh 2 -> 0x8005D2C4 (modo 2P), 0 -> 0x8005D2EC, jal 0x8002E70C(3,0x7F,0x7F),
  0 -> 0x8005E2D4, byte 0 -> 0x8005E2D8 y 0x8005E7A2, 0 -> 0x8005D3D8/0x8005D3DC, raíz = 0x13.
- Plan de inyección: con 005 residente, escribir personajes/escenario y poner raíz 0x12. Falta: residencia de 005 desde OPTIONS (002) y origen de personajes/escenario (0x80089240/0x80089250-51 o 0x8005E6A0).

- Requisito owner (2026-12-06): TEST PLAY muestra la pantalla NOW LOADING y entra directo a la cancion en su escenario, sin pasar por la seleccion de personajes.

### Fase 4: verificación por log/frames y Goldfish (2026-12-08)
- Toma `st_p4_m` (exe `85DB9615...`): TEST PLAY BAG2 (`heat`) completado de principio a fin (`p1=0 p2=5`, P1=0, P2 Shorty en autoplay hasta 13470+, fin de canción, resultados y reapertura automática de `SOUNDTRACKS`; hoja de contacto `_work/soundtracks/st_p4_m_overview.png`). Manifiesto rechazado solo por jitter (`jitter_p99_ms: 27.39 ms > 1 frame`) mientras `Watcher of Realms` (PID `9248`) sigue abierto.
- Toma `st_p4_bag1` (exe `BD058958...`, post-Goldfish): TEST PLAY BAG1 (`bag1_heat`, `bag1=1`, `p1=0 p2=5`, escenario y traje BAG1 de Heat, P1=0, P2 Shorty en autoplay hasta 14550+, fin de canción, resultados y reapertura automática de `SOUNDTRACKS`; hoja de contacto `_work/soundtracks/st_p4_bag1_overview.png`). Manifiesto rechazado solo por jitter (`jitter_p99_ms: 27.53 ms > 1 frame`) por el mismo motivo.
- Revisión Goldfish obligatoria (`mods-src/bag2jp.feature.mods-menu/{bag2jp_mods_menu.c,bag2jp_soundtracks.inc}`, `patches/psxrecomp-song-sync-api*.patch`): veredicto **DEFECT** → corregidos en `bag2jp_soundtracks.inc`: (1) salida anticipada de TEST PLAY antes de resultados restaurando sesión y limpiando `st_ret = 0`, y (2) guardado/restauración de la versión BAG1 del rival P2 (`st_match_p2`/`st_saved_ver_p2`). Recompilado (`perf-next`, 2 jobs, `rc=0`) y desplegado en `BAG2JP-exp-8mb` (exe `BD058958...`).
- Bloqueo externo: `Watcher of Realms` impide pasar el umbral de jitter (`p99 <= 16.67 ms`) para las tomas `accepted: true` de Fase 4 (BAG2/BAG1) y Fase 5.

### Fase 5: evidencia funcional y visual (2026-12-09, exe `BD058958...`)
- Toma `st_p4_bag2_ok` (sin `Watcher of Realms`): TEST PLAY BAG2 (`heat`) completado de principio a fin, reapertura de `SOUNDTRACKS`. Manifiesto rechazado solo por `jitter_p99_ms: 29.83 ms > 1 frame` (fps 59.91, 21 late).
- Toma `st_p5_sync_vol` (`settings.toml` con `heat = 2000`, `strike = -2000`; hoja de contacto `_work/soundtracks/st_p5_sync_vol_overview.png`):
  - Etiquetas `MODS` y `SOUNDTRACKS` dentro del panel de `OPTION MODE`.
  - Lectura al arranque de `settings.toml`: `HEAT` muestra `2000 MS` (`play song=heat xa=0 audio_offset_ms=2000`), `STRIKE` muestra `-2000 MS` (`play song=strike xa=1 audio_offset_ms=-2000`).
  - `VOLUME` modificado en vivo durante `PLAY` (`STOP` visible), `PLAY`/`STOP` conmutando y miniaturas BAG2 (`HEAT`, `STRIKE`) + BAG1 (`BAG1 HEAT`) correctas.
  - Manifiesto rechazado solo por `jitter_p99_ms: 29.42 ms > 1 frame` (mismo comportamiento incluso sin `Watcher of Realms`).
- `exp-8mb/settings.toml` restaurado desde `_work/soundtracks/settings_before_p3.toml`; `bag2jp.experimental.expanded-ram/expanded-ram` verificado activo en `mods/state.toml`.
