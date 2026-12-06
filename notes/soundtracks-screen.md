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
