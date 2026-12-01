---
summary: Move viewer/editor (tools/move_viewer) state, motion reassignment and growth packages, evidence and limits.
updated: 2026-12-01
---
# Move viewer / editor

## 2026-12-01 — Pose final universal (candidato, sin aceptación)

- Plan autorizado: `plans/pending/universal-final-pose.md`. Regla común para ambos
  actores principales, sin seleccionar origen/personaje; conserva victoria/derrota.
- Se sustituye WAIT solo en los dos stores de cierre JP005, fase 1/4 y subfase <3,
  por una Pose válida con indicador de retención. Sin Pose válida se conserva WAIT.
- Pruebas host: 15/15 PASS. Cold review: dos lectores sin defectos confirmados;
  límites: fixture con actor compartido y ciclo completo pendiente de prueba real.
- Fuentes revisadas: `bag2jp_final_pose.h`, callback/registro en
  `bag2jp_bag1_versions.c` y dos sitios en `patches/BAG2JP-game.toml`.
  Compilación PASS (41,807 s), desplegado solo exe experimental `54d2bb9f` con
  copia previa y cinco archivos protegidos sin cambios; aún no validado en juego.
  Primera partida grabada nativa Heat/Strike en curso (`final-pose-native-01`). Dispatch de overlay
  por intérprete existente, no por emisión AOT del ejecutable principal.
- `final-pose-native-01`: captura aceptada; ambos ya entraban en Pose nativa,
  conservada. `final-pose-mixed-01`: captura aceptada; ambos callbacks sustituyen
  WAIT ->101 en gf16046 una vez por lado, Pose visible al anunciar ganador
  (gf16137/t266.259), después requests140/150 y retorno a selección. Restauración
  de ajustes y 150 saves verificada. Orden inverso `final-pose-reverse-01` también
  aceptado: ambas sustituciones gf15337, anuncio revisado gf15404/t253.934,
  resultado142/151 posterior y retorno correctos. Conformidad del owner pendiente;
  no es cobertura total de personajes, empates ni futuras importaciones.

## 2026-12-01 — Guardados Heat/Strike/Gas-O hacia el juego (en curso)

- Plan aprobado: `plans/pending/viewer-saved-game-sync.md`; autoridad: bancos reales
  del visor congelados y asignaciones guardadas, incluidos autoasignaciones y trims.
- Candidato offline: `_work/viewer-saved-game-sync/candidate/`, payload SHA256
  `c45beaff8cb5fac48209e2b5d9e0d79667feb8256e7d4214cce366eb75b6c336`.
  Auditoría: 144 movimientos coinciden con fuente/trim; 56 filas regionales ajenas
   permanecen idénticas. Desplegado por autorización explícita del owner en
   exp-8mb: ejecutable `861c7274`, payload `c45beaff`; copia previa y hashes en
   `_work/viewer-saved-game-sync/backup-deploy/report.json`. Manifiestos 4/4 PASS.
- Compatibilidad: `track-map-audit.json` ejecuta los inicializadores reales de cada
  pack para su lado y traje: **24/24** mapas coinciden con el visor. La divergencia
  exploratoria al ejecutar traje B sobre pack A no representa la combinación real.
  Es emulación offline, no lectura de actores vivos. Ghidra `FUN_80031d3c` confirma
  dispatch por personaje/lado y byte de traje actor+6; `FUN_8002e08c` es audio.
- Helpers: 10 pruebas host PASS; se rechaza retarget pendiente. La integración GUI
  antigua queda bloqueada para estos guardados antes de escribir: resolver explícito
  y reconstrucción todavía pendientes. No equivale a una integración terminada.
- Siguiente: completar integración, verificar capacidad expandida Heat/Strike,
   y tres partidas grabadas completas en exp-8mb. Heat `viewer-sync-heat-01`:
   captura aceptada, canción y retorno a selección verificados; anuncio de ganador
   con WAIT nativo, no Pose. Dump gf8000 confirma palabra 8 MB y base `80200000`,
   fin `80274ddc`. Strike `viewer-sync-strike-01`: recorrido/restauración PASS,
   captura **rechazada** por jitter p99 17,32 ms; no cuenta como aceptación.
   Dump confirma 8 MB, uso 516976 B y margen 531600 B en su región de 1 MB.
   Gas-O B `viewer-sync-gaso-01`: captura aceptada, recorrido/restauración PASS;
   dump confirma 8 MB, base `80200000`, fin `8027b6c4`, margen 543036 B.
   Cierre revisado gf15600: Gas-O en espera, Heat nativo Pose (req102/slot68
   en gf15420). Esta toma no ejercita el Pose guardado de Gas-O. Ajustes y
   150 saves restaurados en las tres tomas. Evidencia en `_work/recordings/`
   y `_work/viewer-saved-game-sync/`; cierre Gas-O `gaso-closing.png`.
   Revisión fría: dos lectores Terra, **SIN DEFECTOS CONFIRMADOS**, aceptación
   dinámica pendiente; dos intentos Sonnet no utilizables por cuota. No equivale
   a aprobación del owner ni sustituye pruebas. Sin aceptación en juego. Frida, home/depth y selección
  nativa Pose/WAIT quedan fuera de este plan.

## 2026-11-27 — Fidelidad 1:1 BAG3: Gouraud 3D multimaterial, skinning `exports`/`imports`, 8bpp aux, espejado X y nombres exactos (32 bailarines, solo visor)

- **Alcance:** exclusivamente `tools/move_viewer/{bag3_extract.py,bag3_codec.py,bag3_anim_encode.py,bag3_to_bag2.py,tests/test_bag3_pipeline.py}`, notas `notes/{move-viewer.md,tool-evidence/ffmpeg-skill.md,tool-evidence/ghidra-psx-psyq.md}` y paquetes offline `_work/move-viewer/bag3_characters/`. Sin cambios en `BAG2JP-exp-8mb`, `BAG2JP-win`, `mods-src/`, `patches/` ni `bag1_alt.bin`.
- **Evidencia visual y binaria (`SLPM_620.29` `FUN_00232030`, `T_*.DFS`, `BIN/PROFILE.BIN` y referencia de gameplay School Mates `Dance Summit 2001 - School Mates Replay.mp4` vía `ffmpeg-skill`):**
  - **Textura auxiliar 8bpp (`tex_aux.pom`) y selector GS:** `bag3_extract.py` omite POMs de FX `128×128` y adjunta el POM auxiliar de 8 bits (`cw==256`, CSM1 des-swizzled en `bag3_codec.py`) a su bailarín (`T_HIPW` `mem[48]` → `hipw/dancer_2` Betty: pantalón arcoíris + `ring.act`, devolviendo `mem[49]` `BM3_hipw_OLI_*` a `dancer_3` Olive). `_decode_textured_strips` lee `tex_id = cw & 0xFFFF` del bloque GS (`count == 0`, 0x40 B) y `bag3_to_bag2.py` emite páginas TIM de 8bpp (`flags=0x09`) ruteando `tex_id == 1`.
  - **Tabla de materiales, iluminación y normales PS2 VU0 (`offs[5..8]`, `2.644` chunks / `32` modelos con `0` errores de índice):** `bag3_codec.py` decodifica `offs5` (difusa float3), `mats[0..hdr[0x1e]-1]`, `g1`, `g2` (saltando el qword de parámetros especulares cuando `q[3] != 0`) y pares promediados `g3`, junto con normales rígidas por hueso (`s1[bi].w0`) y anillos subdivididos (`hdr[0x10..0x11]`). `_pack_mesh_bag2` emite **`GT3` (`0x2D`)** y **`G3` (`0x2E`)** con múltiples `NormalGroup` calibrados por material y doble cara.
  - **Skinning sin costuras entre huesos (`exports`/`imports`):** cada triángulo se asigna al hueso de mayor `submesh_rank` en `model_codec._walk()`; los vértices de huesos previos se publican en nodos *export-anchor* (`hdr[0x29]`) antes de los submeshes consumidores (`hdr[0x2A]`), eliminando huecos en rodillas, codos, cintura y hombros; `convert_bag3_model_to_bag2` autoaudita orden export→import en `parsed.walk()`.
  - **Espejado horizontal X y escala raíz:** reflexión consistente `S = diag(-1, 1, 1)` sobre vértices, normales evaluadas en mundo BAG3, traslaciones de huesos, traslación raíz y rotaciones conjugadas `S(Q_p R Q_i^T)S`, corrigiendo textos/logos (`Banbi`, `Candy`, `Betty`, `OLIVE`, `スズキ`) y simetría de coreografía.
  - **Nombres oficiales exactos (32/32):** alineados con `BIN/PROFILE.BIN` (`0x01ee0..0x020e0`), `SLPM_620.29` (`0x7a8a0..0x7a8f0`) y tablas `.act` de `POM` (corrigiendo orden de `afri`, `capo`, `disco`, `hipm`, `hipw`, `house`, `jazz`).
- **Revisión fría Goldfish (`_work/goldfish/spec-bag3-gouraud-skinning.md`, `_work/goldfish/bag3-gouraud-skinning-verdict.json`):**
  - 3 revisores lanzados: 1 `REVISIÓN NO UTILIZABLE` (cuota 429 de tercero, no contabilizado); 2 revisores útiles en frío (`fd7e3e79`: **`CON HALLAZGOS`**, 0 P0 / 3 P1 / 4 P2; `06254df7`: **`SIN HALLAZGOS BLOQUEANTES`**, 0 P0 / 0 P1 / 4 P2).
  - **Hallazgos confirmados y aplicados:** (P1) `pos_factor = world_scale / 16.0` en `bag3_anim_encode.py` para compensar el `>> 1` de `pose.sample_motion` y restaurar escala 1:1 de traslación raíz; (P1) cota `min(len(data), ...)` en `_decode_subdiv_ops` y `chunk_end` + recorte `[:w]` en `_decode_chunk_lighting_table`; (P2) guardas de rango en `_pack_mesh_bag2` y `pom_to_tim_pages`, `v_max` por página, `has_uv` con `tri_tex_ids` y pruebas sintéticas independientes de `_work/`. *Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.*
- **Re-verificación tras fixes Goldfish:** **32/32 bailarines reconstruidos**, `test_bag3_pipeline` + `test_bag1_roster` **13/13 PASS**, `app.py --smoke` OK, hojas visuales revisadas (`_work/bag3/hipw_all4_skinned.png` y `bag3_32_gouraud_skinned.png`) y visor interactivo relanzado.

## 2026-11-27 — Fidelidad 1:1 y esqueletos sincronizados de 49 huesos para los 32 personajes de BAG3 (solo visor)

- **Alcance:** exclusivamente `tools/move_viewer/{bag3_codec.py,bag3_anim_encode.py,bag3_to_bag2.py,app.py,tests/test_bag3_pipeline.py}` y paquetes offline `_work/move-viewer/bag3_characters/`. Sin cambios en `BAG2JP-exp-8mb`, `BAG2JP-win`, `mods-src/`, `patches/` ni `bag1_alt.bin`.
- **Evidencia Ghidra (`SLPM_620.29`, proyecto headless `_work/bag3/ghidra/BAG3.gpr`) y binarios `MDL\0` / `POM\0` / `ANM\0`:**
  - **Geometría real (`FUN_00232030`):** los strips Gouraud/flat reales residen en `offs[8]..offs[9]` (`*(base + 0x88)`), mientras `offs[10]..offs[11]` (`col=(40,40,40)`, huesos `75..91`) es el volumen de sombra/silueta; chunks mixtos emiten ambos (`FT3` + `F3`), con `color_base` único por submesh y doble cara (paridad con PS2 GS sin backface culling).
  - **Subdivisión Loop PS2 VU0 (`FUN_00232030` líneas 457–620 + tabla `0x0028f290..0x0028f3c0`):** implementados los 5 lazos exactos (4-vert `[3/8,3/8,1/8,1/8]`, 3-vert `[7/16,7/16,1/8]` y `[1/8,1/8,3/4]`, 2-vert `[1/2,1/2]` y 5.º lazo de longitud variable `N=2..17` con avance `((N*4+0x13) & ~0xF)`).
  - **Texturas `POM\0` y UVs PS2 GS:** cabecera `0x00..0x30` (`h` en `+0x04`, `w` en `+0x08` -> `256×768`), CLUTs RGBA32 desde `0x30` (`n_extra_cluts + 1`), píxeles inmediatamente después (`pix_off = 0x30 + clut_count * 64`) seguidos por la tabla de nombres `.act`, CLUT por triángulo (`w[3] >> 16`), transparencia TIM `0x0000` (`alpha < 16`) y escalado `v * tex_h_pow2` (`TH = 1024` para `768` px, `v_max = 0.7490`).
  - **Esqueletos y animaciones `ANM\0`:** rotaciones `<4H` centradas en `0x8000`, traslaciones `<4f` de 16 B, emparejamiento top-down `match_anm_to_mdl` de los ~49 huesos canónicos por personaje, conjugación de pose en reposo `M_i(t) = Q_p @ R_i(t) @ Q_i^T` con continuidad Euler `Rz @ Ry @ Rx`, propiedad de hueso por triángulo y `slot_map` generado sobre `parsed.walk()` (DFS).
  - **Nombres oficiales:** los 32 bailarines muestran sus nombres propios de *Dance Summit 2001* (`BAG3_DANCER_NAMES` en `bag3_to_bag2.py` y `BAG3_CHARACTERS` en `app.py`).
- **Verificación y Goldfish:** **32/32 bailarines regenerados**, `test_bag3_pipeline` + `test_bag1_roster` **10/10 PASS**, `app.py --smoke` y `-m tools.move_viewer.app --smoke` OK; capturas visuales verificadas en `_work/bag3/bag3_8teams_1to1.png`, `_work/bag3/sahara_suzuki_wait_anim.png` y `_work/bag3/bag3_8teams_wait_f20.png`. Checkpoints locales: `41c21d4`, `da4f33f`, `b5b4ca4`. Revisión fría Goldfish: **`SIN HALLAZGOS BLOQUEANTES`** (0 P0, 0 P1; solo 7 sugerencias P2 de endurecimiento ante binarios truncados/sintéticos). *Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.*

## 2026-11-27 — 32 personajes de BAG3 (*Dance Summit 2001*, PS2) convertidos a formato BAG2 solo en el visor (Fases 0–5)

- **Alcance:** exclusivamente `tools/move_viewer/`, `config/project.toml` (`paths.bag3_work`), `config/project.local.toml` (`inputs.bag3_disc`) y artefactos offline en `_work/bag3/` y `_work/move-viewer/bag3_characters/`. Sin cambios en `BAG2JP-exp-8mb`, `BAG2JP-win`, `mods-src/`, `patches/` ni `bag1_alt.bin`.
- **Implementación:**
  - `tools/move_viewer/bag3_extract.py`: extrae `SLPM_620.29` y los 8 equipos `DFS/T_*.DFS` (`afri`, `break`, `capo`, `disco`, `hipm`, `hipw`, `house`, `jazz` — 32 bailarines con 47 `.anm` cada uno) e inventaria SHA-256 en `_work/bag3/inventory.json`.
  - `tools/move_viewer/bag3_codec.py`: decodificadores `parse_pom` (4-bit lineal + CLUTs RGBA32) y `parse_mdl` (huesos 80 B TRS + chunks rígidos por hueso con tiras texturizadas `<4H2f` y tabla de longitudes `u32` en `offs[7]..offs[9]`, más tiras planas `0x42xx`).
  - `tools/move_viewer/bag3_to_bag2.py`: convierte los 32 bailarines a formato binario BAG2 (`model.bin` con sub-mallas `<= 250` vértices y `FT3`, 3 páginas `tex_0..2.tim` 4-bit 256×256, `motions_bag2.bin` y `meta.json` con `viewer_only: true`).
  - `tools/move_viewer/bank_source.py` + `app.py`: `bag3_viewer_source`, nodo superior **BAG3** (32 personajes), selector `Traje / Versión` y guard *fail-closed* estructural (`viewer_only=True` + bloqueo de `bag3_characters` en `generate_mod`).
- **Verificación y Goldfish:** `test_bag3_pipeline` + `test_bag1_roster` **10/10 PASS**, `app.py --smoke` OK, hojas de contacto renderizadas en `_work/move-viewer/bag3-tbreak-sheet.png`, `bag3-faseA-tbreak.png`, `bag3-faseB-tbreak.png`, `bag3-tbreak-anim-sheet.png` y `bag3-all-sheet.png`. Revisión fría Goldfish: **SIN HALLAZGOS BLOQUEANTES**; P2 menores endurecidos en Fase F (`[a-z0-9_]+` en `bag3_viewer_source`, validación de cotas en `parse_pom`/`parse_mdl`/`extract_team`, `struct.error` en `bag3_character_source` y `skipTest` en `test_bag3_pipeline.py`).
- **Fidelidad completada (Fases A–F):** decodificador multi-hueso VU0 (`0x00232030`) + vértices mezclados `<4I` (`0x0023250c`) + tiras texturizadas `<2f2I` (`0x00233c48`) + tiras sin textura `(*s1)&0x7F` (`0x002341d8`, separación `F3`/`FT3` evitando que el outline cel-shading tape las texturas), decodificador `parse_anm` (`ANM\x00`), codificador `bag3_anim_encode.py` (47 `.anm` → `motions_bag2.bin` de 101 slots mapeados a roles BAG2) y esqueleto articulado de 19 huesos reconstruido para los **32/32 bailarines**. Límite residual conocido: los bloques sin textura quedan en gris neutro mientras se localiza el parcheador de CLUTs `POM\x00` en VRAM.

## 2026-11-27 — 14 personajes de BAG1 (traje A y traje B) remapeados a formato BAG2 solo en el visor

- **Alcance:** exclusivamente `tools/move_viewer/` y preparación offline en `_work/move-viewer/bag1_characters/`. Sin cambios en `BAG2JP-exp-8mb`, `BAG2JP-win`, `mods-src/`, `patches/` ni `bag1_alt.bin` de runtime.
- **Implementación:**
  - `tools/move_viewer/bag1_roster.py`: inventario 14/14 (traje A `PLAYER1E`/`PLAYER2` y traje B `PLAYER3E`/`PLAYER4` desde `inputs.bag1_usa_extraction`) guardado en `_work/move-viewer/bag1-roster-inventory.json`.
  - `tools/move_viewer/slot_map.py`: `derive_bag1_slot_map` (emulación MIPS del escritor nativo BAG1 en `player + 0x36B4`), verificado 28/28 contra `heat`, `frida`, `strike` y `gas_o`.
  - `tools/move_viewer/bag1_prepare.py`: prepara los 28 paquetes en formato BAG2 (`model.bin`, `motions_bag2.bin` 101 slots, `choreography_a.bin` Fever 3 slots, `tex_*.tim`, `meta.json` con `viewer_only: true`).
  - `tools/move_viewer/bank_source.py`, `swap_mod.py`, `app.py`: carga genérica (`bag1_viewer_source`/`bag1_viewer_fever`), 28 entradas en `BAG1_CHARACTERS` (manteniendo `inputs.bag1_alt_payload` para Heat/Strike/Gas-O traje A) y guard *fail-closed* estructural (`viewer_only=True` + ruta `bag1_characters`) en `generate_mod`.
- **Revisión fría Goldfish:** detectó 4 P1 (`HIRO` con `char_id=3` en vez de `8`, `FEVER3+` sin comprobar límite de slots, fallback de coreografía para `gas_o:b`/`robo_z`, guard basado en texto en vez de `viewer_only` estructural) y P2 de validación en `parse_bag1_key`. Todos los P1 y los P2 clave fueron corregidos y cubiertos con regresiones. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- **Verificación:** `tools.move_viewer.tests.test_bag1_roster` **6/6 PASS**; `app.py --smoke` OK; hojas de contacto renderizadas y revisadas (`_work/move-viewer/bag1-all-a-sheet.png` y `bag1-all-b-sheet.png`, corrigiendo intercambio inicial de etiquetas `PET_`=`COLUMBO` / `SHOP`=`BURGER DOG`).

## 2026-11-25 — Toma grabada `viewer-e-online-precolour-n` ACEPTADA (`GTV1` + `PHV2`, 0 stalls)

- **Ejecución:** `take-precolour-n.ps1` lanzada vía `Invoke-Interactive.ps1` sobre `13BBE134...` (Capoeira A vs B en StrikeBAG2, ventana corta `--prehistory-frame 12460 --prehistory-count 4 --precolour`, WGC + process audio). Runner exit 0, recorder exit 0, restauración de `keybinds.ini`/`settings.toml`/`mods/state.toml` y 150 saves verificada; `BAG2JP-win` intacto.
- **Resultado `finalize` (único, sin rescate ni relajación de gates):** **ACCEPTED** (`manifest.json` `"accepted": true`) — `1517 heartbeats` (2 dropped), **`jitter p99 12.0 ms`**, **`59.942 fps`**, **`stalls 0`**, audio process `44100 Hz` / `15217 pairs` / `0 dropped` / `clock_error_ms 0.11735 ms`. Confirma que acotar la ventana `GTV1` a 4 frames elimina los stalls de I/O observados en `precolour-l`.
- **Evidencia nativa ligada a toma aceptada (`20261125T143942445484Z-viewer-e-online-precolour-n-vs`):**
  - `bag2jp_precolour_12460.v1.bin`: **194 registros `GTV1`** exactos (76.824 bytes, frames `12460..12463`, `BK=(2048,2048,2048)`, `FC=(0,0,0)`, `IR0=0`), validados con `tools/move_viewer/precolour.py`.
  - `bag2jp_prehistory_12460.v2.bin`: **4 registros `PHV2`** exactos (7.744 bytes, frames `12460..12463`, actores `0x8012e1b4`/`0x801a5450` alternando), validados con `tools/move_viewer/prehistory.py`.
- **Inspección visual (`E2`):** extraída y revisada hoja de 6 fotogramas `_work/move-viewer/audit/e2-stage/precolour-n-gf12460-sheet.png` (`gf 12471..12482`, `t 81.450..81.633s`): escenario Strike, ambas parejas Capoeira A (izquierda) y Capoeira B (derecha) visibles con sus companions, pose e iluminación coherentes. Límites declarados: sin precisión garantizada de ±2 fotogramas ni juicio subjetivo de audio; pendientes tomas específicas por personaje para `duo66`, `Tsutomu 96` y `B4` si el owner requiere cerrar también esos casos antes de Fase 4.

## 2026-11-25 — Toma grabada `viewer-e-online-precolour-l` (RECHAZADA por jitter; diagnóstico válido)

- **Ejecución:** `take-precolour-l.ps1` lanzada vía `Invoke-Interactive.ps1` sobre `13BBE134...` (Capoeira A vs B en StrikeBAG2, `--prehistory-frame 12452 --prehistory-count 240 --precolour`, WGC + process audio). Runner exit 0, recorder exit 0, restauración de `keybinds.ini`/`settings.toml`/saves verificada.
- **Resultado `finalize` (único, sin rescate ni relajación de gates):** **REJECTED** — `heartbeat jitter p99 25.5 ms > 1 frame`, 3 stalls, 1509 heartbeats (3 dropped), audio process 44100 Hz / 15221 pairs / 0 dropped / clock error `0.0992 ms`.
- **Evidencia diagnóstica (`20261125T140853444212Z-viewer-e-online-precolour-l-vs`):** `parse_precolour` validó **11.640 registros `GTV1`** exactos (4.609.440 bytes, frames `12452..12691`, `BK=(2928,2880,3072)`, `FC=(0,0,0)`, `IR0=0`) y `parse_prehistory` validó **240 registros `PHV2`** (`8012e1b4`/`801a5450`).
- **Diagnóstico del jitter:** `at_pre_colour` ejecuta `fopen`/`fwrite`/`fclose` por cada invocación de nodo (~48 veces/frame × 240 frames = 11.640 aperturas/cierres en Windows), induciendo los 3 stalls. Próxima toma grabada de aceptación: acotar `--prehistory-count` a una ventana corta (p. ej. 2–4 frames) o mantener el `FILE*` abierto en `at_pre_colour` (requiere build + Goldfish).

## 2026-11-25 — Fase 3: lector `GTV1` en host (`precolour.py`) + Goldfish

- **Implementación host:** añadidos `tools/move_viewer/precolour.py` y `tools/move_viewer/tests/test_precolour.py`.
  - `parse_precolour` exige `bytes` inmutables, múltiplos exactos de 396 bytes (`<99I`), magic `0x31565447` y `RA 0x8008E818`; preserva orden de llamada sin inferir identidad de actor/nodo ni procedencia.
  - `to_node_lighting` convierte un `PrecolourRecord` en `NodeLighting` (`LLM` `ctrl[8..12]`, `BK` `ctrl[13..15]`, `LCM` `ctrl[16..20]`, `FC` `ctrl[21..23]`, `IR0` `data[8]` guardado en `0..4096`) compatible con `gte_lighting.ncds`.
- **Revisión fría Goldfish:** `CON HALLAZGOS` — 0 hallazgos en producción (`precolour.py`); 1 P1 en `test_precolour.py:98-102` (ruta absoluta de máquina hardcodeada). Corregido derivando `Path(__file__).resolve().parents[3]`.
- **Verificación:** `tools/move_viewer/tests` **239/239 PASS** (`54.093s`); `test_precolour.py` **5/5 PASS** tras el fix Goldfish (incluyendo validación contra los primeros 60 registros reales de `precolour-k`). Veredicto de revisor: no es aprobación del propietario ni aceptación nativa.

## 2026-11-25 — Fase 3: ruta de companions en Ghidra y verificación del seam GTV1 (`precolour-k`)

- **Ghidra MCP (`SLPM_862.19`, `SHA256 ea5a1668...`):**
  - `FUN_8002c404` cubre tanto actores principales (`param_1[5] in {0,1}`) como companions (`{2,3}`), configura `SetColorMatrix(actor+0x157c)` / `SetBackColor(actor+0x159c..e)` y llama `FUN_8008ef3c` (`system/003.dbi`) o hooks de personaje (`0x801c..`/`0x801d..`). Su único caller en main es `0x8002d824` (fin de `FUN_8002d06c`).
  - `FUN_8001e0f4` inicializa los 4 controladores (`8005f820`, `8005f86c`, `8005f8b8`, `8005f904`, paso `0x4c`) vía `FUN_8002b5bc` → `FUN_8002d85c`, calculando los offsets nativos `±0xaa` para Capoeira (`0x0a`) y Chichi (`0x0e`).
  - En `0x8002ae60..0x8002ae80`, tras llamar a `0x8002d06c` para el actor principal, el dispatcher comprueba `char_id == 0x0a || 0x0e` para ramificar al companion.
  - Verificado `0x80027DC4` (`0x10C00046`, `BAG2_PRE_COLOUR_ADDR`) en Ghidra y cableado real en `SLPM_862.19_full_07.c:27001` (`psx_mod_instruction`), junto a `0x8002C404` en `SLPM_862.19_full_09.c:177`.
- **Evidencia diagnóstica `GTV1` ya capturada en `13BBE134...`:**
  - `20261125T133048268139Z-viewer-e-online-precolour-k-vs/bag2jp_precolour_12452.v1.bin` contiene **11.475 registros `GTV1` exactos** (4.544.100 bytes, resto 0) en los 240 frames `12452..12691`, 100 % magic `0x31565447` y `RA 0x8008E818`, con **43–54 nodos/frame**, `LLM` distinto por nodo, `BK=(2928,2880,3072)`, `LCM`, `FC=(0,0,0)`, `OF=(256,120)` y `H=384`.
  - **Límite:** `precolour-k` no tiene `manifest.json` (`accepted: true`) bajo `_work/recordings/viewer-e-online-precolour-k/` (solo `viewer-e-online-precolour-cal-record` está `accepted: true`), por lo que es **diagnóstico válido del seam**, no aceptación grabada.
- **Siguiente paso:** ejecutar toma grabada (`bag2_record.py`, `accepted: true`) con `GTV1`+`PHV2` para las referencias E1 restantes (dúo `motion 66`, `Tsutomu 96`, eventos `B4`), integrar el lector `GTV1` en `tools/move_viewer/` (tests + Goldfish) y generar la comparación fotograma a fotograma E2.

## 2026-11-25 — Auditoría de estado y alineación documental (Fase 1–2)

Auditoría de solo lectura (Fase 1) y alineación documental/estado (Fase 2), sin cambios
en código ejecutable ni despliegue:

- **Runtime/observer verificado:** `preflight` `passed` (`HEAD 8a35d0e`, 56 fuentes
  coincidentes, 0 divergentes, 0 drift de recursos, `deployed_exe_matches: true`).
  `mods-src/bag2jp.debug.anim-trace/bag2jp_anim_trace.c` coincide byte a byte con
  `BAG2JP-codex-build/BAG2JP/src/bag2jp_anim_trace.c` (`SHA256 49AAF31D...`).
  El ejecutable desplegado en `BAG2JP-exp-8mb/BAG2JP.exe` (igual al build tree) es
  `SHA256 13BBE1341FE9AC94CE558B2D6AF2660E7A5A06B6ADF92AD74F76AB5226A68B81` (más reciente
  que el `26E3...` citado en entradas previas); `BAG2JP-win` intacto.
- **Ghidra MCP:** verificado activo y conectado a `SLPM_862.19` (`SHA256 ea5a1668...`,
  1324 funciones).
- **Suites host:** `tools/move_viewer/tests` **234/234 PASS** (`59.092s`). Suite
  observer/sesión (`test_anim_trace_precolour`, `test_anim_trace_samples`,
  `test_versus_session_*`, `test_versus_stage_selection`, `test_viewer_config`)
  **61/62 PASS** (`15.587s`), con el único fallo preexistente en
  `test_versus_session_env.py:272` (`DECLARED_FIXTURE_ALLOWLIST` añade
  `BAG2JP_TEST_CAMPAIGN_RIVAL` y `BAG2JP_TEST_EPC_PROBE` en el árbol de trabajo;
  se preserva sin relajar el guard).
- **Alineación:** actualizados `_work/current-state.json` y los tres planes en
  `plans/pending/move-viewer-*.md` para eliminar referencias obsoletas (`317E`, «toma `i`
  en curso», `26E3` como último EXE). Goldfish omitido por ser cambio solo documental/estado.
- **Siguiente paso (Fase 3):** localizar en Ghidra la ruta/módulo de dibujo de companions
  y validar el seam GTE por nodo antes de lanzar nuevas capturas nativas de Fase E.

## 2026-11-24 — Pre-colour GTV1 observer: Goldfish P2 applied, host green

Two cold static Goldfish reviewers (`_work/goldfish/viewer-e-precolour/reviewer-1.md`,
`reviewer-2.md`) agreed on one P2: a GTV1 stream poisoned by a write/close failure
could be archived as fresh, and the trace was copied before process exit, so the
failure line could be missed. Applied: `archive_precolour` now requires whole 396-byte
GTV1 records (the producer appends one per matching node invocation; N records
allowed), magic `GTV1`, RA `0x8008E818` and every record's frame inside the
requested window; a fresh trace containing `precolour capture failed` marks the
retained file `invalid` instead of accepting it. `precolour_result`
(status/path/reason) reaches `result.json`, and `bag2jp_anim_trace.log` is copied
after `close()`. Three RED→GREEN regressions cover raw-bytes refusal, the
close-failure case and concatenated-record acceptance. Disposition, corrected
hashes and frozen copies: `_work/goldfish/viewer-e-precolour/disposition.md`;
`hashes.json` refreshed for the final sources. Directed suite 115 tests, 1
unrelated pre-existing allowlist failure (working tree declares CAMPAIGN_RIVAL/
EPC_PROBE; preserved). No native acceptance. Veredicto de revisor: no es aprobación
del propietario ni permiso de despliegue.

## 2026-11-24 — Take j accepted: alternating main actors, no companion capture

`viewer-e-online-window-j` finalized once ACCEPTED:1718 heartbeats,3 dropped,
jitter p99 10.9ms,one stall, process audio44100Hz/17252 pairs/none dropped,
clock error0.09695ms. Runner `20261124T143754103929Z-viewer-e-online-window-j-vs`
completed304.627s; three configuration files and150 saves restored and verified.
Runtime26E3/current online baseline, no RAM dump. Stable untouched.

The fresh PHV2 window contains240 complete records/464640bytes, frames12452..12691
without gaps or duplicate frame calls. Same-callback trace and PHV2 frame/actor
sequences agree exactly. Actor8012e1b4 appears120 times, actor801a5450 appears120
times, strictly alternating. Each matches respectively the F808/F810 value captured
in that callback. Four raw global values stay8012e1b4/80140c88/801a5450/801b7f24.
Each main actor has70 records of motion51 followed by50 of motion3. This is NOT
motion66; neither companion pointer appears as a PHV2 record. Single-frame actor
coverage was genuinely incomplete, not a reader dropping the other records. This
does not by itself establish why native scheduling alternates or where companions
are drawn. Evidence: `audit/e2-stage/phv2-window-j.json`, input SHA256
`ae35ca2b01d4b14967a3c86988538b0c0f7dbdc81d5b847393ee3e98202b0abf`.

Primary reviewed13 downscaled stills spanning the window at20-frame intervals,
`audit/e2-stage/window-j-review-sheet.png` (84.606..88.608s). Strike stage and both
Capoeira pairs are visible, with pose/lighting/camera changes; this is coverage
inspection, not equivalent-pose, native-colour or calibrated ±2-frame acceptance.
Next: locate the companion draw seam and capture actual per-node state, rather
than reinterpret main-actor history as companion or missing-track prior state.

## 2026-11-24 — Bounded PHV2 window, host verification before next take

The next observer candidate captures1..240 frames into one START-named PHV2 file;
each record retains its actual frame. Successful writes also log the same-callback
actor motion and raw globals F808/F80C/F810/F814, without inferring companion state.
Any IO failure poisons the whole file; no heavy RAM dump is implied. Harness count
is explicit, bounded and overflow-checked; inherited debug variables remain stripped.

Two cold Goldfish reviews under `_work/goldfish/viewer-e-phv2-window/` found a stale
stderr expectation and a real provenance bug: a refused launch could still archive
old PHV2 in main's finally. Fixed via owned/exited-process plus fresh-start archival,
including legacy-triggered PHV2. Main-finally and helper regressions preserve original
bytes and reject stale/no-process output. See disposition and RED/verification logs.
Final combined run:110tests109PASS,1 pre-existing fixture allowlist failure (not green),
8.612s (`audit/e2-stage/phv2-window-final-host-suite.log`); targeted config/C observer/
stage tests37PASS8.745s. No native acceptance.

Preflight20261124T143055318287Z passes; installed online EXE remains A81F. Build
output has independently advanced to E739DF9E (HEADda4439e online back/disconnect fix).
Preserve that newer online build as baseline/backup; only observer staging is planned,
not rollback. Build-tree observer still exactly matches the prior reviewed lightweight
source7838aea3. No game/build process was running at the check. Next: stage reviewed
window observer, build two jobs, verify hashes and experimental deployment, then fresh
calibration/recorded window capture. C1/C3/B4/whole-duo native gates remain pending.

Subsequent execution: newer online E739 executable and prior observer backed up in
`audit/e2-stage/window-stage/`; staged only the reviewed observer. Build
`viewer-e-online-phv2-window` passed38.041s with two jobs. Experimental-only deployment
SHA256 `26e3c36c7428c71deda7d1eb5a74e50a7456012fdd4422c9b89260511ed187d3`,
prior installed A81F backed up/hash-verified; `window-stage/deploy.json` records both.
Stable untouched. Fresh calibration `cal-window.ps1` now running, including a30-second
WGC/process-audio recording; its acceptance and current-runtime routing review are
still pending. Historical seeded edges must not be called freshly observed.

Calibration completed: run `20261124T143357071790Z-viewer-e-online-window-cal`;
30-second recording `viewer-e-online-window-cal-record` finalized once ACCEPTED:
289 heartbeats,3 dropped,jitter p99 9.9ms,0 stalls, process44100Hz/2929 pairs,
none dropped,clock error0.09855ms. Primary inspected downscaled current menu/selector
sheet (online menu, Heat/Comet selector). Reviewed catalog bound to exact26E3 runtime
and image hashes;54 edges are historical routing seeds, not fresh observations.
Prior catalog retained at `audit/e2-stage/catalog.before-window-review.json`.
Next recorded take `viewer-e-online-window-j` starts at PHV2 frame12452 for240 frames
with raw pointer watches and same-callback context. This is actor-coverage diagnosis;
motion66 is not assumed to occur. No RAM dump and no gate changes.

## 2026-11-24 — Take i accepted: corrected Strike stage, P2 PHV2 correlation

`viewer-e-online-a81f-i` finalized exactly once, accepted:true:1713 heartbeats,
jitter p99 11.4ms, one stall, process audio44100Hz/17197 pairs/none dropped,
clock error0.41405ms. Runner `20261124T140914345941Z-viewer-e-online-a81f-i-vs`
completed305.024s; three configurations and150 saves restored and verified.
Same online A81F executable, no RAM dump, no deployment or stable-install change.

Primary inspected downscaled stage-selected/gameplay images: STRIKE RAGE and its
stage geometry are now present. This verifies the corrected row4 selection in this
run, not every stage alias. Reviewed all13 extracted stills around gf12451
(83.493–83.896s), `audit/e2-stage/i-gf12451-review-sheet.png`: both Capoeira teams
visible, changing poses and stage flashes. No native pose/colour equivalence claim.

Fresh PHV2 is1936bytes/one record, actor801a5450, raw weight4096; local/history differ.
The exact-frame vblank watch reports P1pointer8012e1b4/P2pointer801a5450, supporting
P2 identity correlation, not instruction-exact pointer provenance. Latest state
change at gf12399 reports P1anim51/P2anim50; gf12451 songframe4496. This is NOT
the intended motion66 nor a full duo capture. Evidence:
`audit/e2-stage/phv2-a81f-i.json` and `phv2-a81f-i-correlation.json`.

Next: investigate draw/capture timing and companion state before changing the
observer; obtain the actual duo66 context, per-node C1 GTE state, Tsutomu96 prior
local state and B4 event references. Accepted recording alone does not complete E.

## 2026-11-24 — Accepted A81F take h: PHV2 works, stage claim corrected

`viewer-e-online-a81f-h` finalized once, accepted:true: 1965 heartbeats,
jitter p99 10.4ms, no stalls; process audio 44100Hz, 19740 pairs, none dropped.
Run `20261124T135804198610Z-viewer-e-online-a81f-h-vs` completed in334.872s;
three configs and150 saves restored. Recording acceptance is not pose acceptance.
Fresh `bag2jp_prehistory_12450.v2.bin` contains exactly one1936-byte record,
actor801a5450, raw weight4096, differing local/history blocks. Inspector result:
`audit/e2-stage/phv2-a81f-h.json`. This proves callback execution on current online
A81F, not actor identity, a complete duo, or motion66. Trace at12450 follows
P1anim65/P2anim0; actor pointer was not independently mapped.

Primary reviewed all13 extracted stills around gf12450 (79.751–80.151s), sheet
`audit/e2-stage/h-gf12450-review-sheet.png`: Capoeira A/B motion visible on
Comet/Sushi Planet. Correction to earlier stage/rival wording: Strike was the
requested STAGE, not the rival, and both take d and h actually ran Comet.
The harness incorrectly mapped StrikeBAG2/BAG1 to rows2/3. Authoritative current
`bag2jp_stage_select.inc` assigns rows4/5; two RED assertions reproduced2vs4/3vs5,
minimal map fix passes87 stage/navigation/config tests4.228s. This does not yet
prove the next live stage selection. No recorder gate relaxed or rejected take
rescued. C1, C3, B4, duo66 placement and final E comparison remain pending.

Cold bounded review of stage-map delta: PASS, no blocking findings,
`_work/goldfish/viewer-e-stage-rows/reviewer-1.md`; not owner/native acceptance.
Fresh take `viewer-e-online-a81f-i` now runs corrected Strike row4 with lightweight
PHV2 target12451 and watches8005F808/8005F810 for independent player-pointer
correlation. No RAM dump, no redeploy; same A81F online executable. Await results,
finalize once and review actual stage/trace/identity before any native claim.

## 2026-11-24 — Continue E on online A81F, without replacing concurrent deployment

Take-g refused before launch: accepted catalog still bound292B, while another build
had deployed A81F196137AACECAA041B19D03364063385BA5E40369A8C644804CB8388622B6.
Installed/build outputs match and the installed EXE contains the lightweight
`BAG2JP_PREHISTORY_FRAME` string (presence alone is not callback execution proof).
No foreign BAG2JP process at resumption. Preserve this online baseline; no rollback
or deployment performed. Preflight `viewer-e-a81f-resume` passed56 source matches,
no resource drift. Recalibration started with54 historical seed edges, explicitly
not newly observed edges. New-runtime images still require review before catalog
acceptance. Wrapper `audit/e2-stage/cal-a81f.ps1` includes a short WGC/process selector
recording; no acceptance claimed while commands run. Native E objective remains open.

Calibration completed183.655s, restoration3 configuration files/150 saves verified.
Fresh menu/selector sheet reviewed (online match visible, selector Heat/Comet).
Catalog reviewed with matching A81F runtime and fresh image hashes;54 edges remain
historical seeded routing evidence, not fresh probes. Actual match picks still
require live cursor/popup guards. Prior catalog backed up as
`audit/e2-stage/catalog.before-a81f-review.json`.
Short calibration recording finalized exactly once and REJECTED: heartbeat jitter
p9984.6ms. Offline diagnosis pins largest discrepancy to the first pair,6 frames in
15.483ms rather than100ms (`cal-a81f-jitter-diagnosis.json`); root cause of that initial
timestamp discrepancy not proven. No pairs removed, no re-finalization, no gate
relaxed. This take is diagnostic, not native acceptance. Fresh long take h uses the
previous successful stage-selected attach/song-end STOP lifecycle and no RAM dump;
running when this entry was written. Four reviewed task source hashes unchanged;
generated8002C404 instruction callback remains present in current build tree.

Historical accepted take-d (`viewer-e2-capo-9686-d`, NOT A81F) now inspected around
gf12450:13 extracted stills at75.666–76.072s, downscaled sheet
`audit/e2-stage/take-d-gf12450-sheet.png`. Pixels show Capoeira versus on Strike stage;
motion/effect brightness changes are visible. This is not a coordinate/colour parity
verdict and supplies no missing PHV2. `ffmpeg-skill/probe.py --json` reports198.617s,
1920×1080 H264/AAC stereo44100Hz, average23.077fps with VFR suspected despite60 nominal
rate. Preserve that limitation: accepted recording does not guarantee unique60fps
frames or ±2-frame display accuracy. Probe JSON retained beside the sheet. No
subjective audio judgement or new runtime acceptance inferred.

## 2026-11-23 — E continues on current online runtime, not an older EXE

Lightweight PHV2 review follow-up: both cold reviewers found stale-session append/
copy and unchecked Windows `strtol` overflow. Session.start now refuses pre-existing
PHV2 targets (explicit and legacy RAM trigger), preserving prior bytes before launch;
observer checks errno/ERANGE and INT32_MAX. RED failures and GREEN2tests1.772s are
under `audit/e2-stage/review-fixes-{red,green}.log`. Combined106tests has105PASS and
one unchanged fixture-allowlist expectation failure; do not report full green.
Frozen reviews/disposition: `_work/goldfish/viewer-e-lightweight-phv2/`.
Canonical observer staged with hash equality after backup; online lightweight build
PASS32.965s (two jobs). Experimental deploy verified292B69810117C892A4E46FC2991E7009186F78821EA5FEF5E0C2DCFB5BF46F06,
previous online9686 backup checked before copy; stable untouched. First fresh calibration
`20261124T000909750675Z-viewer-e-online-292b-cal` reached valid selector, then failed
freshness gate. Perf logged1vbl/s at t56 and dumps record frame3087 pause followed by
recovery; not evidence of callback failure or foreign session. Three configs/150saves
restored. No gate relaxed; one fresh calibration repeat cal-b running. Native PHV2
capture/acceptance still pending.

Owner: «No puedes trabajar sobre el ejecutable nuevo del online?» Yes: E remains
authorized, and current online sources/runtime are the baseline. No rollback or
permission gate for an already authorized experimental change. Installed and build
EXEs both hash `9686BC85EEC041345340A6B5B7FB033B98CE9812E0799E0A28436EE2D395E66D`.
Preflight `20261123T235406347717Z-viewer-e-online-observer` passes,56matching sources;
unrelated edits, including mods-menu, preserved. Stable install untouched.

New bounded diagnosis: current build `game.toml` lists `0x8002C404`, but generated
`SLPM_862.19_full_09.c` (Nov14) executes its prologue without `psx_mod_instruction`.
The same shard does emit that call for `0x8002D818`. Thus a compiled callback/string
does NOT establish instruction wiring; changing the capture-frame window alone
would not fix this generated-code omission. Ghidra MCP confirmed JP main SHA
`ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe` and bytes
`68 ff bd 27 88 00 b2 af` at8002C404, matching expected word27BDFF68.

Installed Windows emitter fails before main (Start-Process exit−1073741515/C0000135;
PE imports libgcc_s_seh-1.dll/libstdc++-6.dll, required DLLs not found together).
Direct --help/--config attempts produced no output; adding llvm-mingw libc++ path
does not resolve GCC DLL dependencies. No component installed/upgraded. Building
existing framework emitter source under WSL, CHD/tests OFF and two jobs, logs in
`audit/e2-stage/emitter-build.log`; next regenerate to scratch and compare before
replacing any generated source. Do not hand-edit generated C or drop online changes.

Emitter follow-up: WSL build completed. First scratch generation failed because
the working root lacked the BIOS profile; rerun with explicit framework
`--project-root` succeeded. Comparison of all candidate output files found exactly
one changed file: `SLPM_862.19_full_09.c`, with only the added instruction callback
`psx_mod_instruction(cpu, 0x8002C404u, 0x27BDFF68u);`. This confirms stale generated
wiring, rather than merely inferring it from missing capture output. Original shard
backed up/byte-verified as `audit/e2-stage/SLPM_862.19_full_09.before.c`; generated
candidate staged with SHA256
`4b3e26e7e1312ea235171b7a58cd5fed9c77b88350d24236472694b41211ebc6`.
Build `viewer-e-online-hook-wiring` started using the existing two-job workflow;
no deployment or new native acceptance yet. Scratch config/logs/comparison/diff are
under `audit/e2-stage/`. No generated C was edited by hand.

Prior evidence: take `viewer-e2-capo-9686-d` manifest accepted, visual review pending;
take e rejected (95stalls/jitter with8MiB dump), no PHV2. Neither is native acceptance.
Rejected takes remain rejected; separate PHV2 observation from heavyweight RAM IO
only after establishing the missing wiring and checking the actual new emitter.

## 2026-11-23 — E1 offline diagnosis of rejected calibration takes

Owner authorized E ("si culmina la fase E"). Offline only, no game launched yet.
Both rejected takes (`_work/recordings/viewer-d2-cal-{d506,317e}`, runs
`_work/versus-runs/20261123T141648248233Z-viewer-d2-cal-d506-vs`,
`20261123T150404190465Z-viewer-d2-cal-317e-vs`) end because the game process exited
silently mid-song: d506 at songframe 10228 (PID 55096, winshot.ps1), 317e at songframe
7131 (PID 44288, postkey.ps1). stdout/stderr show normal startup and no error; anim
trace tails are normal samples; no Application events, no CrashDumps; the only freeze
dump (12:58) is a frame-0 startup hard_freeze unrelated to these exits. Manifest
rejections (audio lifecycle, foreground guard) are consequences of the exit. Since
the pre-observer D506 EXE also exited, the PHV2 observer is not the sole cause. Root
cause unknown. Rejected takes stay rejected; no salvage. Next E capture must keep
freeze/exit diagnostics enabled and stop (not retry blindly) if the exit recurs.

## 2026-11-23 — D3 real Chichi duo66 host stress

Direct host render (not live UI) of real `chichi_sally` A/P1: primary slot 66 plus
`companion_slot` 113, both decoded `frames=264, step=3`, 88 keys 0..261. Synthetic
identity placements x −100/+100; native placement/history/lighting NOT verified.
`pose_scene`→`render_scene`→`prepare_frames` at 300×430: 34,056,000 bytes within the
132,798,728-byte RGB budget, owned/contiguous/non-aliased buffers, no blank frames,
11.52 s. Evidence: `_work/move-viewer/audit/duo66-host-stress/` (`result.json`, five
PNG samples, samples-only MP4) and `audit/duo66-host-stress.log`. Scratch-only change
in `_work/**/record_live.py` (`--synthetic-duo-stress`); Goldfish omitted because no
executable `tools/**`/`mods-src/**` changed. Not native or UI acceptance; verified duo
placement remains E.

## 2026-11-23 — Static snapshot state transport (host candidate)

`pose_snapshot_scene` and `AnimationView.show_native_snapshot` now accept the same
optional per-actor previous-local rotations and NodeLighting as `pose_scene`.
This is static only: omitted state retains old preview behavior, roots/scales remain
independently corrected, and no constant GTE state is imposed on animation playback.
No raw PHV2 block is automatically interpreted as missing-track prior destination.

Goldfish: two cold static reviews with exact replies and frozen inputs under
`_work/goldfish/viewer-static-state/`. Invalid node-light objects could escape as
AttributeError; confirmed by pre-decode regression RED, fixed with shared NodeLighting
type validation/ValueError before decoding. UI real-boundary regression verifies
failure clears image and signals clock invalidation. Snapshot tests now exercise
actual root/pose/GTE code with distinct scales128/256 and independently pinned
positions/colours, not just mocked forwarding. Numerical validation remains with its
authoritative pose/GTE consumer; outer actor mappings and light object types are
checked at the shared transport boundary. Disposition and corrected-input hashes
are saved; reviewer verdict is not owner approval or deployment permission.

Full234tests PASS61.349s (`audit/snapshot-state-reviewed-suite.log`); targeted46PASS.
Parser-only extra check roundtrips256 synthetic PHV2 records/495616bytes exactly,
rejects9 partial lengths (`audit/d2-reader-deterministic-roundtrip.json`), no provenance.
Fresh package `dist-host-state-20261123/MoveViewer/MoveViewer.exe`, SHA256
`E1B0C4EDFB5E1D31A17260719F3B830D7C5B015D9322C0731ADBE714EA45446F`,5868903bytes;
`--smoke` exit0, `audit/host-state-package-smoke.json`. Startup/tree evidence only,
not packaged animation or native acceptance.

Reused `audit/record_live.py --synthetic-static-state --indices 0,3,10,14`:
`audit/rec-static-state-candidate-b/` has four source-Qt static sequences, six samples
each,4fps MP4, primary-reviewed corrected full-viewport `review-sheet.png`.
Heat/Tsutomu and both Capoeira/Chichi models are visible. Synthetic parent offsets,
identity missing-track history and artificial GTE state deliberately show transport,
not captured placement/colour/native fidelity; status evidence caption explicitly
identifies the synthetic fixture. Playback timer/cache remain stopped/empty.
Earlier `rec-static-state-candidate/` is diagnostic: excessive synthetic separation
made duos tiny and the first crop cut characters. Inputs/crop were corrected in the
fresh take, not silently salvaged. No new game, audio acceptance or native capture.

Next: bounded direct-render/cache stress of actual Chichi duo66 with synthetic
placement, not bypassing normal fail-closed UI. Native placement/history/profile
acceptance remains E; source/package candidates do not close those requirements.

## 2026-11-23 — D2 reader and per-actor C1/C3 host integration

Owner renewed host/viewer work before E; the earlier whole-task stop was premature.
No new game was launched. `prehistory.parse_prehistory` now reads complete PHV2
streams, preserves both raw960-byte blocks/call order and rejects ambiguous exact
frame/actor selection. It establishes no session provenance or pointer validity.
`scene.pose_scene` transports explicit local rotations and per-node GTE lighting
separately for each actor; omitted whole subsystems retain the preview defaults,
but missing/None actor entries fail before decoding.

Goldfish: two cold static reviewers; frozen sources/hashes/spec and verbatim replies
in `_work/goldfish/viewer-host-state-reader/`. CON HALLAZGOS: mutable/aliasing buffer
inputs confirmed with three RED failures, fixed by requiring immutable `bytes`.
Ruling after review: the initial spec's4096 weight ceiling was an unjustified semantic
restriction. The observer reads an unsigned halfword, so the raw reader preserves
0..65535 (4097/65535 RED->GREEN), not a normalized blend guarantee. Frozen spec is
retained as reviewed; it predates that correction. No raw+3EC history is automatically
treated as prior missing-track local state or blended again into+2C.

Verification: full230tests OK51.130s, `audit/host-state-reader-reviewed-suite.log`.
Real scene pose/GTE/raster/cache integration retains88keys at exact pixel budget,
contains both actors' independently expected colours, and rejects one byte less;
synthetic static triangles, not native Chichi placement. Existing compiled-C observer
test output was passed through the actual reader: two distinct actors,960-byte blocks,
frame100 and weight1350 (`audit/d2-reader-producer-check.json`); guest memory/IO mocked.
The earlier incorrect test vertex field/unit fixtures and a negative test accidentally
passing on the malformed bank were corrected; RED/green attempts retained in audit/.
Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

Next from this checkpoint (subsequently implemented above): expose the same explicit
state in the **static snapshot** path, not constant lighting across inferred playback. Native captures/acceptance
remain E, including verified duo placement, complete C1 state and Tsutomu96 history.

## 2026-11-23 — B4 explicit leaf preview: reviewed host candidate

`mesh_selection.select_leaf_meshes(model, replacements)` replaces only mesh payloads
at primary leaf slots. Source pose, graph and draw order remain unchanged. Model,
node, link and root containers are detached; payloads are shared read-only by contract.
It neither selects native events nor rewires child links/pose maps, and is not enabled
automatically in the UI. Heat16->20/21,19->22/23 and Pander18->19 are covered.

Goldfish: two static cold reviewers, frozen inputs/hashes and raw replies under
`_work/goldfish/viewer-b4-leaf/`. Verdict CON HALLAZGOS. Root-chain cycles/mismatches
were confirmed with four RED failures and fixed; weak archived import comparisons
were replaced by a concrete synthetic triangle with independent expected coordinates.
Final full suite218tests OK56.982s (`audit/b4-leaf-reviewed-suite.log`), source
checkpoint755d028 (WIP native parity). Frozen tests
are audit copies, not relocated runnable suites; runs use original repo paths.
Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

Existing `audit/record_live.py --leaf-pair SOURCE:TARGET` was reused for source-launched
Qt recordings: `rec-b4-0-16-20`, `rec-b4-0-16-21`, `rec-b4-0-19-22`,
`rec-b4-0-19-23`, `rec-b4-6-18-19`. Ten solo/attack sequences,266 prepared samples,
all inspected in numbered strips. Heat's alternative hand silhouettes and Pander's
yellow/red hand accessory are visible with coherent poses and no visible geometry
explosions. Pander's asymmetric footwear and Heat's orange back patch remain; these
were not fixed by pretending secondary roots were missing body parts. Samples are
deterministically advanced and encoded20fps, not real-time or packaged-executable
acceptance. No game launched. Native event production and pose-map parity remain open.

Remaining evidence gates: no prehistory files exist under `_work/` (bounded glob);
D2 lacks same-draw history/weight, C1 lacks complete per-node/fog/projection state,
C3 lacks actual motion96 destination state. D3 primary slot66 is recorded, not the
verified duo. Do not fabricate those states or mark A–D complete; fresh native capture
requires the owner's E authorization. Documentary-only updates omit new Goldfish
because they are outside its executable trigger list; applicable code reviews above
are retained. The broadly modified `bag2-record.md` is not normalized or staged.

## 2026-11-23 — Owner boundary correction: A–D host/viewer only

The owner clarified that native game validation belongs exclusively to E. Earlier
D2 calibration runs crossed that boundary; they are rejected evidence and must not
be repeated under A–D. Latest `viewer-d2-cal-317e` failed after game PID44288
disappeared; recorder exit5 (window identity changed), runner exit1. Result verifies
restoration of three configuration files and150saves. No cause of process exit was
established from stdout/stderr or the bounded Application event query.
Experimental317E remains deployed with backed-upD506; stable was not touched.
Plan and active state now reserve all new native capture/comparison for E.
B4/C1/C3/D2 and real slot66 D3 evidence remain incomplete, not waived or accepted.

C1 host candidate: `tools/move_viewer/gte_lighting.py` provides
explicit-state group-A NCDS colour arithmetic (sf12,lm1), based on existing runtime
`gte.cpp` helpers121–189 and1677–1705. Integer MAC44/signed32, intermediate IR
saturation, BK/FC register units and explicit projection IR0; no default state is
invented. Flags/FIFO and stage profiles remain outside this candidate;
default preview lighting remains unchanged. Six vectors passed after missing
implementation RED; full viewer suite200tests OK50.349s in
`_work/move-viewer/audit/c1-arithmetic-suite.log`. This is host arithmetic evidence,
not native parity or C1 completion. Two cold reviewers are examining frozen inputs
under `_work/goldfish/viewer-c1-arithmetic/`. Both static reviews found no RGB
arithmetic mismatch with supplied runtime reference; confirmed coverage gaps for
depth-difference saturation and MAC wrapping. Added discriminating vectors and
verified both intentional mutants fail, originals restored. BK/FC units clarified.
Final suite201tests OK53.247s (`c1-arithmetic-reviewed-suite.log`). Review results
and frozen hashes retained; no full C1/native acceptance follows.

Group-B bounded MCP read at80027EE0 (same verified JP main SHA above) confirms
MVMVA `4A4A6412` (light matrix/V0/no translation,sf12,lm1), repeated SQR
`4AA80428` using group header top byte, then CDP `4B280414`; previous colour
multiply is NOT NCDS. Existing parser already preserves this count as
`NormalGroup.specular`. Independent Capstone output retained at
`_work/move-viewer/audit/c1-group-b-disasm.txt`; first pass stopped at GTE opcode,
second skipdata pass exposed the full bounded loop. No runtime capture was made.

Group B and explicit `NodeLighting` are now implemented: light transformation,
1–255 saturated SQR iterations, then CDP-equivalent colour/depth arithmetic.
`world_meshes(..., lighting=...)` requires explicit state for every drawn node;
normals are already in the light matrix's local coordinate system, not rotated twice.
Two static cold reviews in `_work/goldfish/viewer-c1-world/` found fractional/bool
normals silently truncated by the adapter. Both cases reproduced RED; validation
now admits integral NumPy/Python components without admitting floats/bools.
Corrected zero-counter documentation (2**32 iterations, not infinite).
Added nonidentity-pose, missing second-node, intermediate-SQR saturation and
nondiagonal colour/depth vectors. Final full suite206tests OK55.541s:
`_work/move-viewer/audit/c1-world-reviewed-suite.log`.
This is an opt-in host API, not a complete captured lighting profile or C1 acceptance.
Existing evidence still lacks the complete same-draw per-node/projection state;
do not substitute arbitrary IR0/fog values or activate it as the default renderer.

D3 real-source viewer trial: existing `record_live.py --primary-source-slot 66
--indices 14` uses `show_source`, explicitly labelled PRIMARY MODEL ONLY.
First attempt failed because tree captions include an ID; corrected the scratch
recorder to use the canonical table name. Successful take:
`_work/move-viewer/audit/rec-d3-slot66-primary-b/14_primary-source.mp4`,88 distinct
labels from frame0 to261, source duration264/step3. These are88 prepared keys,
not264; the earlier264-key synthetic allocation test is a separate stress case.
Primary reviewed all88 images in `strip-viewport.png`: model and textures visible,
coherent rotations, no visible geometry explosions. Original strip used stale crop
coordinates and showed empty UI; retained, corrected against the full screenshot.
88 RGB frames use34056000 bytes, plus1419000 conversion allowance. Not a measured
process-RSS bound, real-time playback test, paired-companion or native acceptance.
Normal character selection remains fail-closed for the unverified pair.

C3 host candidate: `pose_model(previous_local_rotations=...)` consumes explicit
unscaled local rotations keyed by model node for absent tracks, preserving the
destination instead of resetting to rest. Missing/nonfinite/non3x3 required state
fails closed; no-state standalone behavior remains approximate. This is NOT
the+3EC history blend and does not infer Tsutomu96 prior state. Two cold reviewers
of `_work/goldfish/viewer-c3-missing-track/` found an input/output array alias;
RED `c3-history-alias-red.log`, fixed by copying consumed state. Added bidirectional
mutation isolation and parent/child tests with traversal/slot/node IDs distinct.
Shape/finiteness are validated; semantic local/world identity belongs to the caller,
and native fixed rotations are not forced to perfect orthonormality.
Final full suite208tests OK54.248s (`c3-history-reviewed-suite.log`). Source-map
documentation corrected: invalid source preserves destination, not a rest reset.
Tsutomu's node12 yellow accessory geometry remains untouched; C3 native acceptance
and real motion96 history remain pending.

B4 bounded historical draw walk: Ghidra main8002C404 still dispatches ordinary
characters to8008EF3C with actor+28. Supplementary verified historical RAM
db917d57... at8008EE5C checks node+A0==1, draws mesh+8C and recurses+94/+98;
no unconditional extra-root draw was found. Artifacts `b4-historical-draw-walk.txt`
and `b4-{pander,heat}-callback*.txt` under audit/. Main callback table80051940
selects Pander801CF55C and Heat801CFB04; extracted P1 DBI base801CC084 matches
prologues (hashes c6a2fd51.../6715937f...). Heat callback is no-op; Pander calls
801CE0C0 event state/scaling, not a demonstrated root swap. Loaded character
overlays are not present in main Ghidra memory, so these remain supplemental
leads, not verified native selection semantics. B4 remains unresolved.

B4 follow-up: `_work/move-viewer/audit/b4-selector-investigation.md` identifies
Heat's extracted-DBI selector801CEFA4: cases1–3 replace node15's child with16/20/21,
cases4–6 node18's child with19/22/23 (stores+98); init populates these indices from
801CFC18. This is a concrete alternative-subtree mechanism, not all-root drawing.
Heat root24/Pander root20 have type4 nodes, not type1mesh drawables. Ghidra main
800319FC independently distinguishes roots and package preparation of only the
first two roots; loaded character instructions remain supplemental DBI evidence.
Initial-link/map+7EA/alternative-sibling handling and Pander selector are under
bounded investigation; no viewer topology or acceptance has yet been changed.

B4 second follow-up (same report): native main800323B0 disconnects the secondary
CHILD chain(+98), not siblings(+94). Heat init copies local state00..28 from
16→20/21 and19→22/23, selector0 restores cases1+4 and updates map+7EA.
Pander has its own selector801CF28C: ID4 preserves18 as child17; ID641 selects19.
Event producers/loader route remain unresolved. Implementation is therefore
limited to an explicit leaf-payload preview in source draw order, preserving
source pose and imports, not automatic native events, child-map emulation or
all-root drawing. No character IDs/constants are to be embedded in the engine;
the verified pairs belong in evidence/tests until event context is available.

D2 observer checkpoint verification:4tests PASS5.663s
(`d2-v2-checkpoint-tests.log`), current sourceSHA b9f1600d... matches the earlier
successful native syntax check. Second cold reviewer read the IO-fixed source;
snapshots/hashes in `_work/goldfish/viewer-d2-prehistory-v2/final-io-fixed/`,
raw response reviewer-2.md. No further blocker; original IO findings were
reproduced/fixed. Important limit: sticky failure only contains the current
process/frame; retained partial files are not repaired or validated across runs.
E must use fresh protected paths and reject partial/duplicate-session evidence.
The broader recorder59-test run still has6 fixture-font errors (not a green
suite); this source checkpoint does not claim recorder or native acceptance.
Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

Comet B source-Qt follow-up: reused `audit/record_live.py --indices2 --variant b_p1`
to `audit/rec-comet-b-candidate/`;21solo keys frame0..60 and25attack keys0..72,
all46 reviewed in `strip-full-viewport-02_{solo,attack}.png`. Black stocking/boot
silhouettes present and pose sequence coherent, no new visible mesh explosion.
This closes the previously missing B-costume viewer observation, NOT native
colour/ABR fidelity or packaged-EXE acceptance. Recording is deterministic20fps.
Initial sheet failed on changed1441x1100 geometry; proportional oldcrop still
cut the character. Reviewed window overview then corrected to full viewport;
do not use the old `strip-viewport-*` sheets as whole-character evidence.

## 2026-11-23 — D2 pre-draw v2 producer: experimental deployment, validation pending

The existing experimental observer now writes versioned1936-byte records:
`PHV2`, frame, actor, same-entry draw weight at+1546, followed by the960-byte
local+2C and history+3EC buffers. Output is `bag2jp_prehistory_FRAME.v2.bin`;
legacy pointer-only output must not be parsed as v2. No guest writes were added.
The source already contained the uncommitted entry hook; it remains preserved.

Goldfish frozen inputs and verbatim static review:
`_work/goldfish/viewer-d2-prehistory-v2/`. Verdict required corrections:
open/close failures were silent and a partial write could be followed by another
actor. Both reproduced RED, then fixed with diagnostic and sticky same-frame
failure suppression. The filename/append-mode assertion was also added.
An incomplete or failed capture is unusable, even if some records are complete;
failure suppression does not repair or delete the failed output.

- Four actual-C harness tests passed in3.739s:
  `_work/move-viewer/audit/d2-pre-draw-v2-io-green.log`.
- Full canonical Windows-target source syntax passed after those fixes:
  `_work/move-viewer/audit/d2-pre-draw-v2-io-compile/report.json`;
  source SHA256 `b9f1600d389c3222950a9050d1f5731b8a18753b8a157bf8e30e016e2d0427d5`.
- Broader recorder regression is NOT green:59tests,6errors, all FinalizeTest
  cases attempting to copy the absent fixture `host-config/fonts/consola.ttf`.
  Log: `_work/move-viewer/audit/d2-pre-draw-v2-recorder-regression.log`.
  Recorder, fixture and recorder tests are unchanged in Git; the fixture explicitly
  selects that nonexistent relative font. This is a separate host-fixture problem,
  not evidence that this C observer works in game. No unrelated fixture edits made.

Next required runtime seam: obtain an exclusive task-owned experimental session,
build/stage the observer without overwriting concurrent work, then record fresh
same-entry weight/history and independently compare paired placement. Existing
unrelated game sessions must not be closed. C1 lighting and C3 history-dependent
fallback likewise remain unaccepted; phase E has NOT been reached.

Follow-up: both unrelated games exited naturally (CIM returned no BAG2JP process).
Only the observer diff was staged over the verified build-source hash105EDD86;
source backup and stage hashes: `_work/move-viewer/audit/d2-v2-stage/`.
Build passed34.962s (`_work/workflow/20261123T150259549381Z-viewer-d2-v2/build.log`).
Experimental executable replaced under no-active-game guard, previousD506 backed
up as `d2-v2-stage/BAG2JP.before.exe`; new SHA256
`317e82ce7a29de152e1f551890233e73c1f0163bb954ef042ee8c760455cba76`,
matching build artifact. Stable install untouched. Fresh recorded selector calibration
`viewer-d2-cal-317e` is running; its inherited seed is routing-only, NOT acceptance.
Deployment/build do not establish hook execution or paired-placement correctness.

## 2026-11-23 — C1/C2/C3 investigation and candidate status

- C1: MCP reconfirmed JP SLPM_862.19 SHA256
  `ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe`.
  `0x80027DC4` is not a defined Ghidra function (name and containing-function
  decompilation both refused); bounded MCP memory read plus independent Capstone
  on the same executable show RGB loaded into GTE register6, three normals into
  registers0–5 and instruction `0x4AF80416` at80027DFC (NCDT, not just a
  scalar Lambert light). Existing historical Strike capture contains actor light
  direction +155C, colour +157C and ambient +159C, but is not a universal current
  stage/light state. Keep approximate Heat lighting unchanged until full GTE state
  including depth-cue inputs and setup path is verified; no speculative brightening.
  Follow-up located loaded caller8008E810 after projection8008E7F4 (historical RAM
  independently checked, not main-program MCP memory). Node+4C supplies transformed
  light matrix; actor+157C/+159C supply colour/background. Group A is NCDT/NCDS,
  group B MVMVA/SQR/CDP; mesh-final projection IR0 matters. Exact setter/capture
  provenance and failures are in `notes/tool-evidence/ghidra-psx-psyq.md`.
- C2 candidate: RGB8 abr equations and raw CLUT STP masking added to shared renderer;
  GPU source https://psx-spx.consoledev.net/graphicsprocessingunitgpu/ (GP0 E1 ABR,
  polygon bit25). No native ordering/RGB555/dither parity claimed. Goldfish two
  static reviewers, frozen spec/hashes/sources and responses under
  `_work/goldfish/viewer-c2-blending/`, CON HALLAZGOS. Confirmed invalid-mode
  validation, invalid texture-slot fallback and opaque-depth-tie regression:
  regression tests RED then corrected. Opaque fragments retain original order;
  translucent fragments get a separate mean-depth pass. Crossing transparent
  polygons and floating shared-edge coverage remain approximation limits.
  Full suite:194 tests OK in62.931s (`_work/move-viewer/audit/c2-review-fixed-tests.log`).
  Fresh visible source-launched Qt capture: `_work/move-viewer/audit/rec-c2-candidate/`,
  14 solo/attack sequences for Heat, Strike, Comet A, Tsutomu, Kitty, Hiro and Sushi.
  All prepared frames reviewed in numbered strips: coherent poses and present textures,
  no new visible geometry explosions. Existing Tsutomu yellow bars, Heat back patch
  and tiny Sushi shoe pixels persist. Deterministic advancement/20fps encoding is not
  real-time performance, packaged-EXE acceptance or native-game fidelity proof.
- C3 read-only delegated data investigation separates yellow bars from missing
  hand tracks: node12 (parent8, map255),20vertices/21primitives/no imports or
  exports; five yellow0x2D primitives2,5,11,13,17, colours473–479 `(247,247,0)`.
  Geometry is narrow and offset in the model, compatible with an accessory but
  identity is unverified. Motion96 lacks15/18 mapped to hand-chain nodes18/21,
  while40/80 include them. All four Tsutomu model hashes match
  `f8ed9e770c7ce57c68cf494e784157f0cd09ed0440355e4f0dd2445437c0f95d`.
   These are static findings, not new native validation. Do not remove geometry or
   invent missing tracks.

### C3 native missing-track semantics (bounded MCP read,2026-11-23)

Same JP main/hash as above. `FUN_800126f8` clears track pointers, then initializes
angles only for tracks actually present; it does not reset every absent angle.
`FUN_800128b4` advances only non-null track pointers. `FUN_80012b9c` writes the
`0x80000000` marker at local-matrix +0x14 for an unmapped/absent track instead of
constructing a rest rotation. `FUN_80012350` skips a source with this marker;
`FUN_80013780` likewise copies only valid matrices (earlier D1 evidence).
Consequently absent-track output can depend on the existing destination/history;
the viewer's standalone rest-angle fallback is an approximation, not a proved
native reset. `FUN_800133cc` composes child translations and existing local rotations.
Do not replace absent Tsutomu96 hand tracks with invented zeros or remove the
independent yellow geometry. Exact playback needs predecessor/local-history evidence;
recorded native comparison remains pending. Ghidra's custom matrix-helper decompile
has nonstandard tail-flow artefacts, so no full fixed-point parity is inferred.

Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

C2/D3 local experimental checkpoints: `f44a560` (RGB cache) and `d5d4ce4` (ABR/STP).
Candidate package `_work/move-viewer/dist-audit-c2-d3-20261123/MoveViewer/MoveViewer.exe`:
5856839 bytes, SHA2569A8BA68C97AA0C0B4DEAD70B7AD36AE5871973E1B5307A56E7F1E9965B310EDF,
`--smoke` exit0; `_work/move-viewer/audit/c2-d3-package-smoke.json`.
Packaging/startup only; no deployment, companion acceptance or phase completion implied.

## 2026-11-23 — D3 RGB cache: host verification, acceptance pending

The individual animation view retains RGB buffers instead of a second full QPixmap
cache; presentation converts only the displayed frame. Keys and timing are unchanged.
The 264-frame synthetic worker test allocates 102168000 RGB bytes at 300×430;
the RGB plus conversion estimate is 103587000 bytes, below the configured 128 MiB.
This is a per-view pixel-buffer allowance, **not** a process RSS or global-cache limit.
Comparison panels retain their existing half-budget; 264 frames do not fit that allowance.

Goldfish: two static reviewers, frozen inputs/hashes/spec under
`_work/goldfish/viewer-d3-rgb-cache/`, responses `reviewer-1.md` and `reviewer-2.md`.
Verdict CON HALLAZGOS: confirmed retained RGB on closing and uncaught conversion
allocation failures; both reproduced RED then fixed with regression tests.
Cross-view cache accumulation remains a declared global-budget limitation: the render
lock serializes rendering, not cache residency. ndarray/Qt metadata, destroyed-receiver
queued delivery and conversion throughput are not proven by the pixel estimate.
The synthetic full-resolution worker test supplements, but does not replace, actual
Chichi slot66 rendering/recording. No native-game or viewer-fidelity acceptance claimed.
Final host suite: 186 tests OK, 60.876s,
`_work/move-viewer/audit/d3-rgb-cache-tests-rerun.log`. Earlier failed log retained:
`d3-rgb-cache-tests-final.log` (test wait timeout, not accepted evidence).
Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

Next: continue C investigation offline while unrelated experimental game sessions
remain active; finish D2 exact pre-draw weight capture/placement and recorded D3
slot66 acceptance when exclusive experimental access is safe. Pause before phase E.

## D2 diagnostic follow-up (2026-11-23)
- `viewer-d2-cal-d506` failed: selector exit1, recorder exit5 (`capture window identity changed`); no accepted capture or companion placement claimed. Run `20261123T141648248233Z-viewer-d2-cal-d506-vs/result.json` reports215.824s and verified restoration of three configurations and150 saves. Game PID55096 disappeared during selector exploration; stdout/stderr show no explicit crash reason, and the bounded Application1000/1001 query returned no BAG2JP event. Preserve the rejected recording and observed edge images; diagnose rather than relaxing capture gates.
- Ghidra MCP reconfirmed `SLPM_862.19`, SHA256ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe; read48bytes at8002CBD8 confirms the history-copy call and following write to actor+1546. Existing pre-draw producer still omits that entry weight; no post-draw substitution is valid. Next: reuse fresh selector observations only as routing seeds with explicit provenance, complete same-runtime calibration/review, then capture exact per-actor entry context before accepting D2. D3/C remain pending; E is not authorized yet.

## Native matrix interpolation correction (2026-11-22)
- Updated candidate built and `Start-Process -Wait --smoke` exited0: `_work/move-viewer/dist-stable-reference-20261122/MoveViewer/MoveViewer.exe`,5853924 bytes,SHA25697130B4D314C5C2211DFE6717C152BF319323D2637BA4521A5E1713096E8D4BC; verification JSON retained. Previous candidate untouched. Static reference refresh files remain untracked as they were before this bounded edit; no indiscriminate checkpoint of their pre-existing contents. Matrix fix alone is protected by ea494bf. No runtime deployment or universal animation acceptance follows from packaging.
- Stable-reference refresh: Capoeira now uses accepted12500-b complete draw/shape4096; Chichi/Sally uses accepted12430-a complete4096. Asset digests unchanged, unknown/changed assets remain denied, A/P1/static-only boundary unchanged. Real Qt `stable-reference-ui.jpg` inspected: both pairs render; this does not enable selected-motion playback.12500 recording ACCEPTED; nine frames47.777–47.909s reviewed, visible but very dark, not exact silhouette acceptance.
- Goldfish refresh: two cold reviewers found no constant mismatch or functional blocker, both confirmed missing second-frame/blend/scale assertions and post-load digest-change coverage. Added all those assertions plus rejection test;178 tests pass9.419s (`stable-reference-tests-final.log`). Frozen inputs/hashes and verbatim responses retained under `_work/goldfish/stable-companion-references/`; neither reviewer ran tests or verified external RAM. Values draw/shape4096 independently checked by the diagnostic guard, not encoded in the review comparison JSON. New candidate packaging in progress; no deployment/phase completion claim. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Native12500-b finished339.245s, three configs/150 saves restored. RAM SHA256a32f0450d8f41dd18d3f35ba230c1352ddd9d5a5baac580b100547b4190ea130: Capoeira P1 slots66/113, complete draw/shape4096 pass the diagnostic guard. Frames67/68 blend2070 parent[-648,0,-193] and69/70 blend3588 parent[-780,0,-232], scale74 both. Preview/native RMS2.4991/1.6601, maximum8.8352/6.4532 world units; inspected `capoeira-pose-12500-comparison.png`, coherent paired poses. Finalize and recorded-neighbor review pending; no exact-parity or arbitrary-playback acceptance.
- b7d2-b calibrated in251.054s with all three configuration files and150 saves restored. Reviewed all54 target portraits in `20261122T221736605105Z-viewer-companion-calibration-b7d2-b/review-edges.jpg`; all match, P2 Comet unchanged.37 images copied from same-runtime a with provenance; acceptance command succeeded. Native Capoeira P1 / Chichi-Sally P2 on Strike, `viewer-capoeira-strike-12500-b`, now recording for a fresh stable-context check; results pending, not acceptance.
- Calibration b7d2-a ended after308.539s with selector attract-state162/unreachable nodes[6,11,12,13,17]; all three configuration files and150 saves restored. Retained37 observed edge screenshots as same-runtime seed, not accepted calibration. Follow-up b7d2-b is running with that seed; every final portrait still requires visual review before acceptance. This selector diagnostic is not animation evidence.
- Local checkpoint `ea494bf` saves only the matrix interpolation correction and seven regression tests; pre-existing native-root/context edits remain outside it. This is not completion or deployment acceptance. Follow-up12500 did not launch: executable independently changed again to SHA256b7d207cc21d3810c0105aae8a1673121a80cb7ea0d70f52c4ffa0d2f9adc9e50, invalidating c55a calibration. No recording/session accepted for12500. Fresh selector diagnostic `viewer-companion-calibration-b7d2-a` started; preserve runtime and sessions, review portraits/restoration before accepting. No source of the independent executable changes established; bridge session listing empty.
- Diagnostic guard verified: enriched RAM extraction now records draw/shape blend; comparison rejects12440 for incomplete draw-history context (expected ValueError), while12004 Capoeira and12430 Chichi/Sally still pass with their prior metrics. These checks do not enable arbitrary paired playback. Candidate smoke verification retained: SHA25662c5ea81017e3b17512ffc4f61bd7355eb859940f0901b148858c71497ba1e27,5853897bytes,exit0. Scoped diff whitespace check clean; unrelated pre-existing repository whitespace remains untouched.
- Capoeira P1 follow-up `viewer-capoeira-strike-12440-a` accepted;340.152s, three configurations/150 saves restored. Nine neighboring46.144–46.278s frames show both members unobstructed on Strike. RAM SHA2564b11c64b4485ec7a2b6ae539653fd0a12c2ace5594a632d5024b39fe13ba4a3c, slots66/113; preview/native RMS6.2738/10.5011, maximum25.7756/41.7924. Crucially, draw blend actor+1546 is3328/3072, not4096: Ghidra FUN_8002c404 passes this additional state into native pose composition. Local matrix residual0.0843/0.0802 is not established as rounding; this sample must not be accepted as a context-free isolated pose. Next: expose/reject incomplete native draw-blend context in diagnostic comparison before extending companion previews. One scratch one-line probe failed PowerShell/Python quoting before execution; corrected here-string probe succeeded, both logs retained.
- Strike follow-up completed: `viewer-companion-strike-12430-a`, harness335.626s, three configurations/150 saves restored, manifest accepted=true. Nine neighboring gf12430 frames50.296–50.431s reviewed in `_work/move-viewer/companion-game-12430-neighbors.jpg`: Chichi/Sally visible without Heat scaffolding, pink foreground/blue background agrees with captured context. RAM SHA2564f20455fee4d4b1784ac01244f6c2a7d8ea325437338e512aaf41431bf92c5c0; slots66/113, preview/native RMS2.6413/2.8124, maximum18.8922/17.8095 world units. Comparison image inspected; not exact pose/camera parity. Capoeira second actor inactive, excluded. Candidate `dist-matrix-blend-20261122/MoveViewer/MoveViewer.exe` built successfully; `--smoke` exited0 without console output. No stable deployment; arbitrary paired playback remains unverified.
- Current follow-up supersedes calibration-in-progress below: c55a-b calibration accepted after all54 selector portraits were reviewed, with same-runtime copied-image provenance. Failed12420-b retained: alternating heartbeat counters and missing audio invalidate it; no salvage. Fresh12420-c finalized ACCEPTED, harness289.159s, three configurations/150 saves restored. Chichi/Sally captured world comparison RMS2.2482/2.3396, max8.3300/10.4613; inspected paired upside-down poses. Capoeira updater inactive, so that side is excluded. Nine gf12420 neighbors89.043–89.179s remain obstructed by camera/scaffolding: not silhouette acceptance. Trial `viewer-companion-strike-12430-a` is running with supported StrikeBAG2 stage and unchanged c55a executable, seeking an unobstructed view; acceptance/result pending. Exact trials and failure details: `notes/tool-evidence/bag2-record.md`.
- Follow-up native pose12420 trial did not start: stale calibration after experimental executable independently changed to SHA256c55a0966f29efa282be49c27c51bca8af2d9e643983d3771574aa8d65e3475e6. No game process remained; no session/recording acceptance claimed. Fresh selector diagnostic `viewer-companion-calibration-c55a-a` is running, without reusing prior-runtime images as current evidence. This selector exploration is not recorded animation acceptance; no source/runtime deployment made by this task.
- Supersedes the in-progress capture status below: `viewer-companion-pose-12004-a` finalized ACCEPTED. Harness `20261122T210222756414Z-viewer-companion-pose-12004-a` completed in295.638s; three protected configurations and150 saves restored. Nine neighboring frames gf12004 at76.318–76.448s were inspected; scaffolding/camera occlusion prevents direct silhouette acceptance.
- Confirmed cause of large companion limb turns: interpolation of Euler representations rather than native rotation matrices. Ghidra FUN_80012350 blends Y/Z rows, reconstructs X and Z with cross products, then normalizes. Captured Capoeira slots65/112 match archive banks byte-for-byte; local matrix comparison improves from maximum error1.00024 to0.00172. This is a floating analogue, not bit-exact GTE emulation.
- `pose.py` now carries sampled rotation matrices, prioritizes them over legacy angles and rejects degenerate blends. Legacy two-argument MotionPose construction remains supported. Native captured world-vertex RMS improves from41.50/41.51 to2.61/1.84 (max8.90/6.41); residual quantization/context differences remain. Before/after images in `_work/move-viewer/capoeira-pose-12004-{comparison,matrix-blend}.png` inspected.
- Regression failed on the original Euler implementation for the expected matrix mismatch, then passed with the fix. Full host suite176 tests passed (`_work/move-viewer/matrix-blend-tests-final.log`). Two cold reviewers found no math blocker; requested legacy/precedence/degeneracy coverage was added. Neither reviewer ran the suite or independently validated RAM. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Live Qt rerun completed; inspected all three width-aware `visual-loading/live/moves/matrix-sheet{0,1,2}.jpg` boards (solo/attack/miss/down). Sixteen ordinary characters have recognizable sampled poses; the two companion cells remain blank behind their existing warning. Single instants/cropped limbs do not validate whole animations. Capoeira/Chichi warnings remain intentional until mapping AND placement are verified; this correction does not enable arbitrary joint playback. Next: retain review evidence, continue approved F1 context/placement verification and candidate packaging checks.
- Repository-wide `git diff --check` reports whitespace in pre-existing `anim_view.py` edits, outside this correction. Preserved those edits; do not interpret this as a clean repository-wide check.

## Active visual goal: references and move coverage (2026-11-22)
- Resume after owner «continua con el goal»: the four references above are delivered, but the two blocked companion characters remain an open visual-coverage gap. Continue the already approved F1 policy; no arbitrary joint placement or simulation is authorized. Preflight `20261122T210037711443Z-viewer-companion-goal-resume` passed. A fresh native Chichi/Sally versus Capoeira reference with RAM at gf12004 is running as `viewer-companion-pose-12004-a`, using the previously verified recorder shutdown adapter; no accepted result claimed yet. No production source/runtime changes in this slice.
- Owner conformity (2026-11-22): «si» to the delivered native references and stated review limits. This accepts the reference/audit delivery, not a claim that every viewer defect is fixed, arbitrary companion playback works, or subjective audio has been reviewed.
- Owner authorized references for Kitty-N, Robo-Z Gold, Tsutomu and Capoeira. Tsutomu's yellow lines match the backpack ruler seen edge-on (`visual-loading/live/cull/tsutomu_rot.png`), not proven broken geometry.
- Live Qt captures in `_work/move-viewer/visual-loading/live/moves/` cover solo/attack/miss/down. Sheets reviewed for 16 characters: recognizable models without obvious holes, but cropped limbs and single sampled instants prevent full animation acceptance. Capoeira and Chichi/Sally remain blocked by the companion warning. FEVER1 was empty due unavailable motion bank; it was replaced by MISS for this bounded check, not fixed.
- Reference attempts `ref-tsutomu-kitty`, `-b`, `-c` are NOT accepted evidence. The b harness completed with verified settings/save restoration, but recording outlived the game and failed lifecycle/audio gates. c never started (runtime changed; missing session.json); preserve rejected artifacts, do not relax gates.
- Selector calibration for executable `346219f5` was visually reviewed and accepted (run `20261122T195253239738Z-explore-20261122b-viewer`), then invalidated by an independently replaced executable. Current executable is `94749bfc05780bd1e4e6e919084bf5c1f641cef4d255c95f9499c0bf6d0b313f`; source of replacement is unknown. Fresh calibration `viewer-ref-calibration-94749` is in progress. No executable overwrite is authorized or needed here.
- Resume preflight `20261122T201457029813Z-viewer-references-resume` passed; existing edits preserved. Ghidra MCP confirmed JP main `SLPM_862.19` SHA ea5a1668 and bounded slot-table read at 0x80051DA4 (32 bytes); static bytes do not establish live texture bindings.
- Next: review fresh selector calibration, record the two character pairs with recorder shutdown before game shutdown, inspect accepted video frames and compare to viewer. Scratch wrapper `_work/move-viewer/record_reference.py` intercepts the owned Session.close for that ordering; not yet live-verified.
- Calibration follow-up: initial94749 run has16 fresh edge images; b failed a bare-array seed format (restored), c collected additional images before the selector attract timeout (310.14s; restored). Visual review of c rejects `probe-13-left-6.png`: it shows the title/credits screen, not Pander. Exclude that image from acceptance even though the filename/RAM-derived edge appears plausible. Do not accept a catalog solely from filename counts. Scratch wrapper shutdown tests2/2 pass; game-recording utility remains pending.
- Calibration completed: d freshly verified6-down15 (Michael Doi), e freshly verified13-left6 (Pander). Accepted catalog via `accept_versus_calibration.py --run _work/versus-runs/20261122T203024162505Z-viewer-ref-calibration-94749e`;53 copied stills carry same-runtime SHA/source provenance in `copied-image-provenance.json`. All54 edge images reviewed across these runs; invalid title image excluded. These unrecorded selector diagnostics are navigation evidence only, not accepted game/animation references. Reference `viewer-ref-tsutomu-kitty-d` is now running with the tested stop-before-close adapter; finalize/visual acceptance pending.
- Reference result: `viewer-ref-tsutomu-kitty-d` finalized ACCEPTED (160.067s; WGC/process audio; jitter p99 10.6ms, zero stalls). Harness `20261122T203351026629Z-viewer-ref-tsutomu-kitty-d` restored all three protected configuration files and150 saves. The adapter has now demonstrated a clean recording lifecycle; this does not validate arbitrary shutdown paths.
- Visual review: inspected `owner_sheet.png` across the160s and neighboring frames gf10660 at65.658–65.763s (camera cut included), plus run stills `gameplay`, `match-8/10/12`. Native Tsutomu blue suit/red bow/face and Kitty-N pink-white costume/green bow/boots agree in broad appearance with `visual-loading/viewer-reference-targets.jpg`; native stage lighting differs and no pixel-perfect motion/lighting equivalence is claimed. First gf10620 crop missed Tsutomu: retained as limited Kitty-N evidence, not the close-up. Audio is captured, but subjective listening and precise display latency are not validated. Probe flags VFR (average29.531fps despite60fps nominal); do not claim every game frame was captured.
- Next reference `viewer-ref-robo-capoeira-a` running with native BAG2 versions and pinned94749 executable. Companion playback remains fail-closed under the approved isolated-viewer policy; do not turn the16/18 sampled coverage into universal acceptance.
- Second reference completed: `viewer-ref-robo-capoeira-a` ACCEPTED,163.100s,WGC/process audio,p99 jitter12.7ms,zero stalls; harness `20261122T203901478700Z-viewer-ref-robo-capoeira-a` completed306.598s with configuration/150-save restoration verified. Inspected `owner_sheet.png`, run stills, and gf9950 neighboring39.609–39.711s. Robo-Z Gold golden body/cyan panels agree broadly with the viewer; native smoke/effects and stage lighting are not reproduced by isolated preview. Capoeira shows two native actors; arbitrary joint motion placement remains unverified.
- Companion control: `_work/move-viewer/grab_static_companions.py` opened the existing asset-bound reference button for Capoeira and Chichi/Sally, both returned true. Inspected `visual-loading/live/companions-static-review.jpg`. These are static captured roots with approximate rotations, NOT four successful moves. A claim that Capoeira lacked textures was not supported: deterministic inventory found002/003 TIMs,26 textured kind0x31 primitives; four-yaw control `capoeira-static-rotations.jpg` shows eye textures at other views. Its grey body/orientation cannot be judged against stage-lit green from a mismatched camera. First probe mistakenly wrapped render_scene's PIL Image with Image.fromarray and failed; rerun used its actual Image return. No production texture patch was made.
- Authorized audit outcome: four selected entries per18 characters reviewed;16 show sampled movement,2 (Capoeira/Chichi-Sally) fail closed with the documented joint-placement warning. This is an audit with two failures, not18-character playback acceptance. Native reference recordings for all four requested characters are now available with accepted manifests. Tsutomu ruler is retained, not deleted as a supposed visual bug. No production source changes, deployment or publication in this reference stage. Remaining companion-motion fidelity requires the existing context-verification workstream; it is not silently accepted by these references. Human subjective-audio judgement and overall conformity remain separate.

## Heat palette content and texture-order control (2026-11-22)
- Isolated `py -3.13 -m _work.move-viewer.visual-loading.probe_heat_palettes` produced `heat-palette-content.jpg`:21 decoded texture/palette combinations inspected independently of pose/UVs. Recognizable atlases support decoding plausibility, not proof of native table association.
- `py -3.13 -m _work.move-viewer.visual-loading.probe_heat_texture_order` swaps only the first two loaded textures in an isolated control. Inspected `heat-texture-order-control.png`: incorrect face/clothing and artifacts persist. A simple first-two texture reversal is unsupported; no production mapping changed.
- Heat texture cause and Sushi geometry cause remain unresolved. Existing asynchronous loading evidence is unchanged. Candidate PID69336, cursor/foreground and foreign work untouched; next investigate native texture association beyond a simple reversal or a new native pose comparison, not repeat this rejected control.

## Untextured control (2026-11-22)
- Isolated command `py -3.13 -m _work.move-viewer.visual-loading.probe_untextured` renders actual Heat/Sushi motion71 frame0 with the normal texture list and an empty list, without modifying production code or the running viewer. Artifacts: `_work/move-viewer/visual-loading/untextured-control/`; changed pixels28297/33788 respectively.
- Inspected both untextured controls: Sushi's separated sections persist; Heat's texture noise disappears while the silhouette remains. This separates texture contribution from geometry symptoms, not their precise causes. Empty textures also remove textured transparency, so silhouette differences cannot establish a geometry fix. Next contrast Heat texture/palette content and Sushi native pose context independently; no speculative correction or visual acceptance.

## Depth-direction hypothesis rejected (2026-11-22)
- Isolated probe `_work/move-viewer/visual-loading/probe_depth_direction.py` renders fixed motion71/frame0 for Heat and Sushi with normal and reversed depth comparison; production source and the visible viewer are unchanged. Outputs: `visual-loading/depth-direction/` (23920/31052 changed pixels).
- Inspected both reversed renders and Heat control. Reversing depth exposes Heat's rear clothing over the face rather than repairing the noisy texture regions; Sushi's detached geometry persists. A reversed depth convention is not supported as the visual correction. No native fidelity or visual-fix acceptance claimed; continue remaining geometry/texture-content diagnosis.

## Clean candidate fixed-motion switching (2026-11-22)
- Corrected background navigation collapses/reopens the Start role and asserts the selected accessible item is WAIT before proceeding. Trial on existing PID69336 switched Heat without awaiting preparation, then reached Sushi WAIT request106/slot71,52 frames; screenshot `visual-loading/rapid-selection-sushi_boy.png` inspected, progress100%, statusframe2/51. Foreground unchanged=true; no cursor/foreground API used.
- Earlier198-frame selection remains a rejected trial, not baseline evidence. This proves final selected-motion playback after switching, not that Heat was necessarily still rendering at the switch; source event-blocked regressions supply the causal overlap/cancellation proof. Heat/Sushi visual artifacts persist and remain unresolved.

## Clean candidate: static references and rapid navigation (2026-11-22)
- `visual-loading/validate_static_references.ps1` on existing clean candidate PID69336: distinct Capoeira gf12401 and Chichi/Sally gf12001 labels verified; foreground unchanged=true. It focuses the tree through posted viewport messages rather than an offscreen character rectangle. Earlier stale-selection trial is not acceptance evidence.
- `visual-loading/validate_rapid_selection.ps1`: Heat selected without waiting, then Sushi reached playback; observed status `frame 0/197 (step 2)`, foreground unchanged=false. This trial does NOT establish the intended fixed motion or foreground-preserving cancellation acceptance. Preserve its diagnostic screenshot; navigation/current-selection assertion needs correction before accepting the packaged rapid-switch check. Source cancellation regressions remain separate evidence. No physical cursor or foreground API was invoked by these adapters; the false foreground observation must not be silently attributed to an external cause.
- Heat/Sushi visual defects remain unresolved; asynchronous loading is not their repair.

## Clean async candidate: visible playback checked (2026-11-22)
- Clean candidate SHA256 `582EA4DF28A688B8D78495D31E95526EF6E45978DDC1F1D0DFAE7D39E85075B2` launched as PID69336 after PID4672 was found absent; no existing viewer was closed. Background posted navigation selected Heat/Sushi WAIT slot71. Both reached playback with progress100%; screenshots `visual-loading/clean-visible-heat.png` and `clean-visible-sushi_boy.png` inspected. Adapter reported `foreground_unchanged=True`; no cursor input used.
- This verifies clean packaged visible playback, not visual correctness or maximum GUI latency. Heat texture artifacts and Sushi disconnected sections remain visible. Diagnostic-hook measurements still show GUI gaps up to270ms/124ms; do not claim uniformly smooth loading. Initial adapter failed before UI input due a whitespace boundary lookup; corrected and successful second run retained.
- Next: reconcile approved plan acceptance against unresolved visual defects and measured conversion stalls; retain these limitations rather than claim the entire objective complete.

## Async packaged probe (2026-11-22): partial verification
- Diagnostic build `dist-async-probe` completed and ran offscreen with `BAG2_ASYNC_PROBE_REPORT`; exit0. Actual tree selections prepared Heat19 frames in5.274s and Sushi Boy26 frames in3.683s, with progress complete before playback. Report: `_work/move-viewer/visual-loading/frozen-async-report.json`. Maximum GUI heartbeat gaps270.0/124.3ms include selection/conversion overhead; this is not a guarantee of smooth visible cadence.
- Inspected diagnostic HEAT.png and SUSHI_BOY.png: pre-existing texture/geometry defects remain visible. Async preparation does not repair them. Diagnostic runtime-hook artifact is not identical to the clean candidate.
- Clean candidate `dist-async-lifetime-candidate/MoveViewer/MoveViewer.exe` SHA256582EA4DF28A688B8D78495D31E95526EF6E45978DDC1F1D0DFAE7D39E85075B2: offscreen `--smoke` exit0. This proves startup only, not visible loading/render acceptance. Owner viewer4672 preserved. Next: background visible validation of the clean candidate without cursor/foreground changes, then final plan/evidence review; unresolved visuals must remain explicit.

## Real-view destruction regression (2026-11-22, candidate)
- A subprocess using actual `AnimationView` reproduced the remaining cold-review defect: destroying its parent allowed successor rendering to overlap the orphan worker. The regression failed with `successor overlapped orphan render`; no owner window was involved.
- View destruction now cancels its worker; a process-wide CPU preparation lock prevents a successor view rendering before the prior CPU frame returns. The regression also checks that the destroyed view renders no remaining frames. Targeted lifecycle/worker/comparison33 tests and full viewer158 tests pass (8.649s). Cooperative cancellation still cannot interrupt an individual renderer call; application shutdown must wait for it.
- Cold follow-up is pending. This is source lifecycle evidence, not packaged acceptance or a fix for unresolved Heat/Sushi visual artifacts. Owner viewer4672 remains untouched.

## Async application lifetime regression (2026-11-22, candidate)
- Independent subprocess regressions now exercise parent deletion during rendering and application quit before CPU completion. Both previously aborted with Windows exit3221226505; both now exit0. `PreparationWorker` registers started jobs with an application-owned lifetime supervisor, independent of widget ownership. Normal widget close remains nonblocking; application shutdown explicitly cancels/joins before Qt teardown without relying on queued widget callbacks. Unstarted requests are not retained.
- Closed views reject new preparation (causal regression). Targeted lifetime/worker/comparison32 tests pass; full viewer157 tests pass in8.072s. These are source tests, not packaged acceptance. Cold follow-up and isolated packaging remain pending. Owner viewerPID4672 untouched; Heat/Sushi visual causes remain unresolved.

## Async cold-review corrections (2026-11-22, candidate)
- Queued RGB ownership now gates successor work until the prior finished signal is drained, not merely until `isRunning()` becomes false. The no-event-drain regression failed before this correction. Worker failures now report SystemExit, RuntimeError and MemoryError rather than leaving preparation pending.
- Cache admission includes retained RGB/pixmaps plus one conversion copy: `(frame_count * 7 + 3) * pixels`. Renderer geometry, depth buffers and allocator overhead are explicitly outside this cache allowance; it is not a total-process memory bound.
- Close now cancels cooperatively and defers final close until worker completion instead of blocking the GUI with `wait()`. The blocked-render regression measured2.013s before the correction and passes afterward. A source-model test was updated to provide its actual asynchronous CPU render dependency rather than passing bogus model strings into a live worker.
- Latest verification: comparison/worker30 tests pass; full viewer155 tests pass in7.237s. Lifecycle review follow-up and isolated packaged acceptance remain pending. Heat/Sushi visual defects remain unresolved; no claim that asynchronous loading repairs them. Owner viewerPID4672 unchanged.

## Visual/loading: asynchronous candidate, not visual repair
- Selected-motion preparation runs off the GUI thread with determinate progress, central memory budget, stale-result rejection and comparison-clock readiness. Cancelled running work finishes before its latest replacement starts; intermediate pending selections are discarded. A causal concurrency regression detected the previous overlap. Queued RGB lists are explicitly cleared on consumption or stale rejection before successor preparation.
- Source offscreen measurements in `_work/move-viewer/visual-loading/async-timings.json`: Heat19 frames prepared in4.099s, maximum GUI heartbeat gap22.856ms; Sushi26 frames in3.212s, maximum gap20.211ms. Cached dispatch57/78 advances cost0.0002257s/0.0013004s. These are not visible cadence or packaged acceptance measurements.
- Full viewer suite previously152 tests green; after explicit queued-buffer release, comparison/worker/core/config32 tests green (0.468s). Owner viewer4672 remains untouched. Heat/Sushi visual causes remain unresolved; Goldfish, final full tests and isolated packaged validation remain pending.

## Visual/loading plan: companion explanation verified
- The selected-motion rejection now explicitly explains that joint placement is unverified and that `Captured companion reference (A/P1)` is a separate static reference, not playback of that motion. The existing fail-closed policy is unchanged.
- Causal regression failed against the previous ambiguous message; after correcting an intermediate indentation error, `py -3.13 -m unittest tools.move_viewer.tests.test_comparison` passed21 tests. Active viewer4672 was not changed or restarted.
- Heat/Sushi visual causes remain unresolved. Preparation baseline is already measured (Heat189–190ms, Sushi104–113ms per sampled frame); next implement selected-motion background preparation, determinate progress and cancellation with a centrally configured memory bound, preserving the shared comparison clock.

## Packaged visible reference verification (2026-11-22)
- Owner authorized replacing only old viewer PID3724. Clean candidate PID4672 remains open: `dist-capstone-final/MoveViewer/MoveViewer.exe`, SHA256 `0C77E42B2C218B485D293387E2DB427B3F1B7A3FC086016E95BEC22603704770`; Capstone DLL included, diagnostic runtime hook removed. This supersedes earlier startup-only acceptance claims.
- Actual visible packaged UI verified through posted background tree keyboard messages and UIA button invocation, without moving the physical cursor or changing foreground (`foreground_unchanged=True`). Task script: `_work/move-viewer/f1/uia_verify_clean_references.ps1`. First attempt retained button focus and repeated Capoeira; corrected by targeting the tree before navigation. Earlier tab traversal probes timed out and were not acceptance evidence.
- Inspected actual PrintWindow images `uia/clean-reference-chichi_sally.png` and `uia/clean-reference-capoeira.png`: Chichi/Sally both textured; Capoeira both visible as dark silhouettes with explicit missing-body-texture warning. Both status labels identify their distinct captured frame and static reference with approximate rotations. Left window on Chichi/Sally. No arbitrary companion playback acceptance, game validation, stable-install change or publishing implied.

## Clean packaged candidate verified; visible session preserved
- Clean isolated build `dist-capstone-final/MoveViewer/MoveViewer.exe`: SHA256 `0C77E42B2C218B485D293387E2DB427B3F1B7A3FC086016E95BEC22603704770`; build completed in46.447s, Capstone DLL present, diagnostic runtime hook removed. Offscreen `--smoke` exit0 with empty stderr (`f1/clean-final-smoke.*.log`); this is startup evidence, not visible render acceptance.
- Existing visible PID3724/HWND460642 preserved. Prior diagnostic packaged reference probe verified rendering offscreen, but does not validate the old visible process. Replacing that session requires an owner decision under the explicit preservation constraint; no duplicate visible instance launched, no cursor/focus manipulation, no acceptance claimed.

## Packaged Capstone probe: render checked (2026-11-22)
- Isolated diagnostic executable exited0 with `QT_QPA_PLATFORM=offscreen` and opt-in task hook. Actual tree selection and reference-button clicks enabled both CAPOEIRA and CHICHI&SALLY references; report `_work/move-viewer/f1/frozen-probe-report.json` records300x430 pixmaps and explicit static/approximate-rotation labels. Both saved images inspected: Chichi/Sally textured, Capoeira dark as previously documented. This is packaged offscreen rendering, NOT acceptance of background interaction in the existing visible PID3724.
- Removed the temporary runtime hook from `MoveViewer.spec`. Clean isolated build now targets `dist-capstone-final`, log `f1/package-capstone-final.log`; result pending. Existing running installation/process remains untouched. Next verify clean artifact and resolve visible-session validation without duplicate windows or silently closing the owner session.

## Packaged Capstone candidate: startup checked, rendering pending
- Isolated `dist-capstone-candidate` build completed with PyInstaller6.22.3/Python3.13.14; its internal Capstone DLL is present. Offscreen packaged `--smoke` exited0, reported18 characters/WAIT request106, and stderr was empty. This does not assert an image or companion rendering.
- A separate `dist-capstone-probe` diagnostic build is in progress. The task-only runtime hook `f1/frozen_reference_probe.py` is opt-in via `BAG2_VIEWER_FROZEN_PROBE=1`; it will select both companion tree entries, click their reference buttons and save pixmaps/status or an explicit error. It must be removed from the final spec after diagnosis. Existing visible PID3724 remains untouched. No packaged rendering acceptance yet.

## Background packaged UI diagnosis (2026-11-22, pending)
- Existing PID3724 preserved. Posted keyboard messages navigate actual CAPOEIRA move rows without moving the cursor or changing foreground; details update but reference button remains disabled and render status stays `-`. This is not successful rendered UI acceptance.
- Packaged archive inventory (`_work/move-viewer/f1/packaged-module-inventory.txt`) contains no capstone. Source `show_move` calls `character_sources` before preview; its lazy slot-map import requires capstone. A controlled missing-module probe reproduces ModuleNotFoundError at that boundary, whereas the normal source probe returns one source. This identifies a packaging gap consistent with the live symptom, not a captured live exception.
- Spec now collects capstone submodules/native libraries following PyInstaller6.22.3 hooks documentation. Separate candidate build uses `dist-capstone-candidate`/`build-capstone-candidate`; running artifact is not overwritten or restarted. Build shell `sh_2036e225d0014XPTC4wHU0Q327` pending. Host suite143 tests OK (9.624s), not packaged render acceptance. Next inspect candidate contents and verify safely without closing the existing session or launching a duplicate visible viewer.

## Referencia estática de compañero: render real (2026-11-22, candidato)
- `tools/move_viewer/companion_reference.py` liga digest agregado de `model_a_p1/{000,001,002}.bin` + `pack_a_p1/*.tim|*.dbi` (nombre relativo + longitud + bytes) a contextos A/P1 capturados: Capoeira slots66/113 (gf12401) y Chichi/Sally slots26/26 (gf12001). Digest distinto o personaje desconocido falla antes de `load_scene`.
- Render real de ambas referencias (`reference-chichi_sally.png`, `reference-capoeira.png`): Chichi/Sally sale con sus dos trajes y texturas; Capoeira sale como silueta oscura sin texturas. El camino normal de un solo modelo para Capoeira produce la misma silueta, así que es una limitación de assets/render preexistente, no del camino de referencia.
- Consecuencia para la UI: el botón debe rotular el caso sin texturas en vez de aparentar fidelidad. No habilita reproducción arbitraria de movimientos de compañero, que sigue fail-closed.

## Goldfish y empaquetado (2026-11-22, completo)
- Goldfish r1 y r2: `CON HALLAZGOS`. Hallazgos corregidos: digest case-insensitive sobre todos los archivos de `model_a_p1`/`pack_a_p1` (no solo .tim/.dbi), re-verificación post-`load_scene` (TOCTOU), `show_scene` con placements exige `reference_matches`, `show_banks` fallo parcial limpia ambos paneles, señal `static_reference_shown` invalida el reloj compartido al pulsar el botón de referencia, `RENDER_ERRORS` incluye `TypeError`/`struct.error`/`FloatingPointError`, `_start_motion` rechaza `frames==0` y para el timer. Tests añadidos: digest ligado al árbol extraído, mutación de `.bin`/`.dbi`, reloj compartido con frames reales, fallo parcial de comparación, etiqueta 'static reference'. Suite: 143 tests OK.
- Empaquetado: `MoveViewer.exe` construido desde `_work/move-viewer/MoveViewer.spec` con PyInstaller 6.22.3, un ejecutable sin consola, 1.78 MB, SHA256 `ceafbedea69351bf1874a5b0fa454a5c5f48ba4b087bc8244a97cf55cd5c4414`. Salida en `_work/move-viewer/dist/MoveViewer/`. `companion_reference.py` es import estático de `anim_view.py`, no requiere `hiddenimports`.
- No se toca `BAG2JP-win`, no se publica, no se borra, no se activa F4. La reproducción arbitraria de movimientos de compañero sigue fail-closed; solo las dos referencias estáticas A/P1 verificadas están disponibles.

## Capoeira: el snapshot12002 no contiene compañero activo
- Captura `f1-capoeira-native-context-20261122a` aceptada y restauración de150 guardados/configuración verificada; RAM SHA78adf1e9b089a755916e861c744f76979169e75cacd7178b49d71c8f39f98ef4. El contraste posterior descubre flags8005F7B8=[1,1]: el branch8002B090 omite actualizar al compañero para ese estado. Sus frames residuales y matrices no son autoridad de pose válida.
- MCP SLPM_862.19 confirmado; `FUN_80013780` copia30 matrices condicionales y `FUN_8002c404` distingue matrices actuales+2C de anteriores+3EC. Extracciones `capoeira-current-pose-matrices.json`/`capoeira-native-pose-matrices.json` son diagnóstico, no contextos habilitados. No se presenta como prueba de pose conjunta.
- La traza sí observa P1 slot65 entre gf12364 y12823; siguiente captura acotada apunta gf12401 para buscar compañero activo y verificarlo, sin inventar placement ni reutilizar el snapshot inválido. Visor normal todavía incompleto para estos compañeros; integración usable, Goldfish y empaquetado pendientes.

## Companion snapshot root seam (2026-11-22, candidate)
- `pose_snapshot_scene` uses explicit captured actor slots, sampling fields, scales and identity-parent translations. Captured Chichi roots match RAM; rotations remain the existing preview approximation, not native matrix blending. Normal companion selection still lacks a usable verified-context path: this is not feature completion.
- Placement regression verified by mutation: replacing the captured-root correction with zero offset fails the actor-output assertion (wrong coordinates, not an import failure). Correction restored; `py -3.13 -m unittest tools.move_viewer.tests.test_native_root` passes10 tests. No default floating-point preview behavior was replaced.
- Chichi recording:13 requested positions around gf12001 inspected in `chichi-native-frame12001-sheet.jpg`; both members visible on both sides. Exact full-pose equivalence remains unverified. Capoeira native-context capture `f1-capoeira-native-context-20261122a` started with fresh RAM frame12002; result pending. No stable install changes, deletions or publishing.

## Companion native context: matrix and scale contrast (2026-11-22)
- Contraste posterior resuelve la discrepancia de raíz sin ajustar offsets: `FUN_8002bc38` usa frames56/57 y peso1548=3458/4096, frame efectivo56.84423828125. Con step3 mezcla keys18/19 con peso entero3883. Las traslaciones tras s16>>1 son[-1364,620,-143]/[-1339,639,-173]; sumar los dos productos desplazados separadamente (`(a*(4096-w)>>12)+(b*w>>12)`) produce[-1341,637,-173]. Escalar con53/60 mediante >>7 y añadir las matrices padre reproduce EXACTAMENTE raíces RAM P1[-871,175,-231]/[-607,162,-241]. No prueba todavía rotaciones, otros frames ni integración UI.
- Accepted Chichi capture RAM12001 (SHA87be9612b8796cb2b9570869c4aea661a5ab14e4d7e4af135a05becd7f47af59): decoded packed PSX matrices saved in `_work/move-viewer/f1/chichi-native-matrices.json`. All four parent rotations are identity; parent translations match actor positions. Render matrices have identity rotation/zero translation. Effective uniform scales are53 for each primary and60 for each companion, using native three-factor fixed-point multiplication, not the viewer default128.
- Observed slot26/frame56 on all actors is not yet enabled as a reusable pairing. Primary P1 native root world[-871,175,-231] differs from the current viewer sample at56 plus parent translation (approximately[-872.88,173.96,-226.49]); state also contains next-frame57. Do not hide this difference with a fitted offset. Sampling/update order and integer interpolation require contrast before claiming snapshot equivalence. This does not invalidate capture acceptance, but normal companion UI remains incomplete/fail-closed.
- Read-only probes initially used the wrong decode export and omitted the required costume argument; corrected invocations used `pose.decode_motion` and `character_slot_map(pack,0)`. No product changes resulted from those failed probes. No new capture, deployment, cleanup or acceptance claim.

## Companion navigation: captura coordinada aceptada (2026-11-22)
- `f1-companion-navigation-20261122c`, run `20261122T053336205343Z-f1-companion-navigation-20261122c-vs`: grabador/runner0, manifest accepted=true sin rechazos; ajustes y150 guardados restaurados y verificados. El handshake task-only detuvo/recolectó el grabador antes de cerrar el juego, sin modificar gates.
- Revisadas54 rutas en `navigation-all-review.jpg`; catálogo aceptado mediante helper canónico.34 imágenes semilla proceden de la toma a rechazada: copias byte-exactas y SHA/procedencia explícita en `seed-image-provenance.json` del run c. Se usan solo como evidencia visual de navegación, no se convierte aquella grabación en aceptada ni en prueba de movimiento.
- Iniciada `f1-chichi-native-context-20261122a` con volcado8MB solicitado en gf12001 y grabación WGC/audio proceso; resultado pendiente. Contexto nativo utilizable, integración conjunta, Goldfish y empaquetado siguen pendientes; el bloqueo actual sin placement no constituye funcionalidad terminada.

## Companion navigation: close coordination (2026-11-22)
- Take `f1-companion-navigation-20261122b`: harness exit0, calibrated_awaiting_visual_review, but recorder exit5 and manifest accepted=false (audio lifecycle/identity, shutdown and visibility restoration). No catalog acceptance or native placement acceptance inferred; rejected originals retained.
- Cause identified in orchestration: exploration closes its game in Session.close before the outer recorder is reaped. Task-only adapter now signals close-ready, waits for recorder-reaped acknowledgment, then closes/restores the game; timeout120s closes safely and reports failure, never bypasses capture gates. Python syntax check passed; practical verification pending in take c. No product harness or stable installation modified.
- Take `f1-companion-navigation-20261122c` started with the same observed34-edge seed, not treated as accepted evidence. Normal companion preview still lacks usable verified placement; integration, Goldfish and packaging remain pending.

## Companion navigation take rejected (2026-11-22)
- `f1-companion-navigation-20261122a` failed after314.330s with `Expected JP character-select overlay`; recording rejected for changed window identity and incomplete process-audio shutdown. Settings and150 saves restoration verified. No catalog accepted and no native placement inferred.
- Exploration saved34 observed edge screenshots before failure; elapsed time is consistent with the selector timeout documented by `Session.explore`, not proof of a crash. Preserve rejected evidence. Next use the existing `--explore-seed` continuation mechanism to avoid rediscovering those edges; seed is routing-only, not capture acceptance. Task adapter now omits RAM dump during navigation-only exploration and rejects an existing dump path before future context runs. Normal companion UI still lacks usable verified placement;123 host tests do not close this objective.

## Companion context acquisition (2026-11-22, active)
- Continuation control returned `wait requires an armed continuation` when asked to wait for the running exploration. It was not rearmed to bypass the standing no-rearm rule. The background shell notification remains the resume source; current-state records the exact authorized next step.
- Normal companion selection now fails closed without explicit placement; this is not completion. Latest host suite:123 tests passed; native usable context, Goldfish and packaged executable remain pending under the approved shared Chichi/Sally and Capoeira plan.
- Task-owned capture adapter `_work/move-viewer/f1/capture_companion_context.ps1` uses the existing direct versus CLI with an8MB RAM dump at gf12000, WGC/process audio and verified harness restoration. Initial tag `f1-chichi-context-20261122a` failed before game startup: unsupported short name `Chichi`; canonical CLI name is `Chichi-Sally`.
- Current experimental runtime remains1518964F. Navigation catalog still referenced retired diagnostic9FE29FA7 and only8 edges, so no unsupported routes were invented. Previous catalog preserved as `_work/move-viewer/f1/catalog-before-companion-explore.json`; recorded native exploration `f1-companion-navigation-20261122a` started. Review its manifest, restoration and observed selector routes before accepting a replacement catalog or collecting companion poses. No stable deployment or further evidence deletion.

## F1 escena compartida: colocación explícita (2026-11-22, candidato)
- `scene.pose_scene` prepara los dos modelos con slots distintos del mismo banco y matrices de colocación explícitas por actor; rechaza escena conjunta sin contexto, matrices no afines/no finitas, cantidades inconsistentes y frames fuera de rango. No convierte una correspondencia de banco en una posición de partida supuesta. Personaje simple conserva origen identidad.
- Rojo causal: la prueba de ausencia de colocación falló porque no se rechazaba; tras el guard, diez pruebas de escena/render pasan (`py -3.13 -m unittest tools.move_viewer.tests.test_scene tools.move_viewer.tests.test_scene_render`). Pruebas adicionales fijan slots54/101, tiempos separados, transformaciones distintas y entrada inválida. UI, contexto nativo grabado, suite completa, Goldfish y empaquetado siguen pendientes; no se declara corrección visual terminada.

### Consulta del owner: Capoeira también afectado (2026-11-22)
- Confirmado, no solo inferido por similitud: pack_a_p2 identifica ID10; model_a_p2 contiene000 y002, ambos37nodos, banco001 de118motions. `load_character`/AnimationView actuales solo usan000: omiten el segundo integrante también aquí, no únicamente en P2.
- MCP SLPM_862.19 `FUN_80031d3c` confirma rama ID10 que crea el acompañante con800319fc y postinit8005369c, separada de ID14/800536ac. El actualizador nativo comparte varias reglas de remapeo10/14 pero contiene ramas propias para10; no reutilizar todas las reglas de Chichi a ciegas. La corrección de procedencia P2 de8db3098 no resuelve esta omisión. Incorporar Capoeira al plan requiere decisión de alcance del owner; pregunta actual no se toma como aprobación de implementación.

### F1: reglas del acompañante contrastadas (investigación, sin corrección aún)
- Procedencia P2 guardada en checkpoint8db3098; no termina F1. Descubierta decisión consecuente para la escena: el visor actual recibe un movimiento aislado, pero el juego usa estado/historial para algunas parejas y posiciones. Propuesta `plans/pending/move-viewer-chichi-companion.md`: escena conjunta únicamente en caminos verificados, aviso/bloqueo explícito en los dependientes de contexto, sin ampliar a simulador de partidas. Pendiente aprobación de esa política, no asumida a partir de «continúa»; implementación de escena aún no iniciada. Goldfish no aplica a este plan y nota Markdown; revisión del código del slice previo ya registrada.
- Goldfish del slice P2 completado: dos `openai/gpt-6.1-sol`, sesiones ses_dfe6a53fcffe3PRtkoEytHwENq y ses_dfe6a3d1cffedaF2EPsOoEbkaR, sin hallazgos bloqueantes. Sugieren prueba P1 simulada adicional (no bloqueante); prueba real Heat P1 sí ejecutada, no omitida. Veredictos/triage en `_work/goldfish/f1-p2-map/verdict.md`. Revisores no ejecutaron tests ni contrastaron el binario; no aceptación del owner ni corrección del acompañante.
- Slice de procedencia P2 corregido, no escena completa: `character_slot_map` propaga lado1/base801D37C4 al descubrimiento y emulación del init cuando el paquete termina en_p2; conserva lado0/baseP1 para los demás nombres. Prueba de cableado roja antes (llamada sin side/base) y verde después;108 tests completos exit0/7.087s. Cuatro paquetes reales Chichi A/B P1/P2 siguen dando el mismo mapa primario, por lo que no se afirma una mejora visual inexistente. Dos Goldfish GPT-6.1 Sol en curso, snapshots/spec/hashes `_work/goldfish/f1-p2-map/`. Falta integrar el acompañante, no F1 cerrado.
- Prueba local `_work/move-viewer/f1/probe_companion.py`: renderiza por separado000/slot54 y002/slot101 desde el mismo001, frames0/32, P2 costumeA. Montaje `companion-pair-probe.jpg` inspeccionado: ambos modelos reconocibles/texturizados y poses distintas, sin tomar003 como banco. No es escena conjunta ni validación de colocación. La primera sonda de slots excedió el banco (118 entradas) y abortó con IndexError; sonda acotada posterior confirmó54/101 tienen64frames,66/113 tienen264 y94/114 tienen75. Slots de fever superiores requieren el banco cargado correspondiente, no índices inventados en001.
- Main JP: MCP confirma bytes inicializados en `8002a090` (192 bytes) y previamente en `8002b12c`; esas funciones no están definidas en el análisis actual. Las consultas de decompilación/xrefs que devolvieron `FUNCTION_NOT_FOUND` no prueban ausencia de código. No se crearon funciones ni modificó el proyecto Ghidra. Desensamblado suplementario completo guardado en `_work/move-viewer/f1/companion-update-full.asm` (`8002a090..8002b5a0`).
- El actualizador toma el actor principal y su acompañante por separado. Para ID14 remapea slots54..66 sumando47,94..96 sumando20,118..121 sumando4; otros caminos incluyen requests especiales y estado persistente. No es correcto reproducir siempre el mismo slot en ambos modelos.
- La separación nominal es ±340 escalada por el contexto; no un desplazamiento constante universal. Además compara posiciones raíz y puede intercambiar slots/estado entre ambos actores (`8002ac78..8002ac94`). La colocación final depende de flags y posiciones del actor (`8002b16c..8002b1d4`). Por tanto una copia superpuesta o dos actores con offset fijo no resuelve F1.
- Próximo: delimitar una escena de visor con correspondencias comprobadas y tratamiento explícito de caminos dependientes de estado, antes de añadir el segundo modelo. P2 conserva su autoridad de inicialización propia aunque el mapa observado coincida con P1. No hay cambio de producto ni aceptación visual nueva.

## F1 Chichi/Sally P2: investigación activa (2026-11-22)
- Objetivo autorizado: resolver el actor ausente y contrastar mapas P2, sin F4, cambios de instalación estable ni más borrados. Preflight `20261122T043002730845Z-viewer-f1-chichi-p2` correcto; diferencia build diagnóstico/runtime restaurado esperada.
- Causa confirmada de la omisión: `load_character` solo lee modelo000/banco001. Los cuatro paquetes Chichi/Sally contienen modelo adicional002 (22 nodos, raíces0/14/15); P1/P2 son idénticos dentro de cada vestuario. Ghidra `FUN_80031d3c` y `FUN_800319fc` confirman que el compañero consume002 y comparte banco001;003 se carga después como efecto, no como banco del compañero.
- Mapas primarios derivados con tabla y base explícitas P1/P2 coinciden (char14). El consumidor actual usa por defecto P1 al abrir P2: limitación real de procedencia, no una diferencia visual demostrada en estos cuatro paquetes. `MAP2_OFF=0x7EA` declarado no demuestra que deba sustituir al mapa principal0x7CC.
- MCP confirma tabla post-init800536AC: compañeroP1=801CF3A0 y P2=801D6AE0. Disassembly local acotado del DBI P2 complementa, no sustituye MCP; post-init llama funciones de estado/efectos. El emulador omite llamadas, por tanto ejecutarlo aisladamente no prueba sus efectos transitivos. Falta determinar colocación y actualización de movimiento del compañero antes de implementar el render conjunto; no se han modificado fuentes ni validado una corrección.

## Cierre documental y conservación de evidencia (2026-11-22)
- El owner respondió «si supongo que esta bien» tras ver el fragmento fever Bi-O. Se registra conformidad limitada a ese fragmento, no fidelidad exacta ni aceptación universal del visor o de todos los movimientos. El cierre técnico sigue respaldado por18ff49c; F1 Chichi&Sally P2 y F4 no quedan resueltos por esa respuesta.
- Limpieza explícitamente autorizada y terminada:404 archivos .mkv/.wav/.f32 bajo `_work/recordings`,440848304142 bytes (410.57GiB), cero errores. Los5474 archivos preservados siguen presentes, incluidos MP4, manifests, eventos, logs e imágenes. Inventarios y resultado: `_work/evidence-cleanup-20261121-231737/`. Ya no se puede extraer desde los review.mkv eliminados; las evidencias históricas de revisión no equivalen a disponer hoy del máster. No se autoriza otro borrado.
- Se prepara snapshot del hito técnico conservando el anterior; no es publicación ni aceptación universal. Preflight `20261122T042329251791Z-viewer-milestone-close` pasó; la diferencia entre exe compilado diagnóstico y experimental restaurado es esperada y no requiere redeploy.
- Snapshot completado: `BAG2JP-project-snapshot.tar.gz`,435283366 bytes, SHA256 `60efdc24a83b23b944688a122e15f2dc2cc0b31087d93bbe6d268796d491eff6`;4304 archivos contrastados con el manifiesto SHA256 interno antes de reemplazar el archivo vigente. Anterior conservado como `BAG2JP-project-snapshot.previous-20261122T042441Z.tar.gz`. Parte del árbol de build con documentación/herramientas canónicas actualizadas; excluye compilaciones, Git y `_work`, por tanto no respalda las grabaciones. Resultado detallado `_work/snapshot-viewer-milestone-result.json`.
- Cierre de esta tarea: limpieza documentada y snapshot técnico verificado, sin otro borrado, publicación ni cambio de runtime. Goldfish omitido: cambios versionados exclusivamente documentales y script puntual de archivo en `_work`, sin herramienta ejecutable en `tools/**`, payload o manifiesto de mod. La conformidad limitada del fragmento no resuelve F1 Chichi&Sally P2 ni autoriza F4.

## Bi-O mirror: residual24 observado (2026-11-22, WIP)
- Resultado posterior `rt-bio-duet-residual24-20261122a`: manifest accepted=true sin rechazos; game/rec/finalize exit0,346.201s, restauración de ajustes/150 guardados y hash exterior de estado verificada. Trace sí registra score500000/500100 y semilla RNG1; gf18932 P1/P2 ch9 req184/185 anim130/131. Fixture diagnóstico ejercitado, no partida natural.
- Inspección: `bio-phase24-duet-sheet.jpg` (25 muestras de la secuencia conjunta) y `bio-duet-dense-start.jpg` (25 posiciones consecutivas solicitadas) revisadas; ambos Bi-O A/B participan íntegros. `bio-duet-return.jpg` confirma regreso al selector. No equivale a fidelidad coreográfica cuantitativa ni 25 frames físicos únicos; WGC puede repetir/omitir, latencia visual no calibrada y calidad subjetiva del audio pendiente de juicio humano.
- Exe diagnóstico9FE29FA7 retirado tras la toma: restaurado byte a byte el experimental1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264 desde backup, sin juego activo. No se amplió el allowlist del visor ni se tocó BAG2JP-win. Cierre técnico del candidato retarget: pruebas y revisión UI previas vigentes; evidencia P1/P2 y secuencias fever diagnósticas Heat/Bi-O revisadas. Conformidad del owner pendiente; no aceptación universal de personajes/rivales/variantes ni correspondencia exacta de beats.
- Calibración `20261122T012048238773Z-rt-bio-residual24-calibration` completada94.946s: ocho bordes inspeccionados (`probe-bio-residual24-sheet.jpg`) y aceptados, catálogo SHA3eae1e2bb86ba6fb65ccd6e46ac976f543ce3cc0ddb6d6a4ea0ebdd02077550f. Restauración verificada de ajustes/150 guardados; estado igual al backup antes de iniciar `rt-bio-duet-residual24-20261122a` (Bi-O A/B, opt-in explícito, StrikeBAG2). Resultado de esta nueva toma pendiente; no se afirma activación del fixture todavía.
- Build posterior completado: workflow `20261122T011941944922Z-retarget-bio-residual24`, build36.791s exit0, dos jobs. Exe diagnóstico `9FE29FA74A1490E13B8F7E01518B73FB36920DDF1FDAEA3B0BAA095AC5537FA3` desplegado solo en experimental tras verificar ausencia de juego y backup1518964F. Calibración nueva en curso `rt-bio-residual24-calibration`; no aceptación runtime nueva todavía.
- `rt-bio-duet-fixture-20261122a`, run `20261122T010746974463Z-rt-bio-duet-fixture-20261122a-vs`: grabador/juego/finalize exit0, accepted=true, 347.844s, restauración de ajustes/150 guardados y hash exterior verificada. No marcas score/RNG: no prueba dueto. Traza mode2 muestra 194 cambios de baile todos en fase1/3/24; watch confirma espejo9/9 y vestuario100. No se relajan gates del grabador.
- Exe anterior `1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264` restaurado con hash exacto tras esa toma. Candidato siguiente admite residual24 solo tras predicado espejo Bi-O; Heat24, mixtos y demás actores siguen rechazados, resto de guards y RNG sin cambios. Rojo causal caso26 Bi-O9/9; verde tres tests con 39 casos por seis parejas (234 ejecuciones score), guards negativos y opt-out para las tres rutas.
- Dos Goldfish `openai/gpt-6.1-sol` sin bloqueantes: `_work/goldfish/bio-residual24-20261122/`, sesiones/veredicto/límites allí. Preflight `20261122T011914102745Z-retarget-bio-residual24` correcto; drift exe esperado por restauración explícita, fuentes ajenas preservadas. Dos copias previas del header contrastadas con snapshot antes de staging. Build en curso `sh_200d669b20010snNDsMX0nPFUV`; todavía sin aceptación runtime de residual24. El siguiente diagnóstico volverá a restaurar el exe1518964F, sin añadir hashes diagnósticos a política del visor.

- Continuación Bi-O diagnóstico: calibración `20261122T010527958907Z-rt-bio-mirror-calibration` completada (95.940s), ocho bordes inspeccionados en `probe-bio-mirror-sheet.jpg` y aceptados para exe `73E14490…`; ajustes/150 guardados restaurados. Estado del probe preservado antes de restaurar los bytes canónicos cuando diferían. Iniciada toma `rt-bio-duet-fixture-20261122a`, Bi-O A/B sobre StrikeBAG2, paquete retarget existente y opt-in declarado; resultado pendiente. Tras revisarla se restaura el exe anterior `1518964F…`, no se habilita automáticamente el diagnóstico en el visor.

## Fever Bi-O/Gas-O: espejo diagnóstico en preparación (2026-11-22)
- Sigue abierta la cobertura fever de este perfil; no se extrapola el dueto Heat. Candidato acotado reutiliza el mismo fixture: espejo exacto Heat0/0 o Bi-O9/9, nunca rivales mezclados ni otros IDs. Guardas de región, fase, A/B, instrucciones nativas y BIOS conservadas; solo puntuaciones o semilla RNG, sin flags de ganador/fever ni parche MIPS. Aún sin build/despliegue ni prueba real de este candidato.
- Rojo causal compilado para Bi-O score casos0/13 con guardas Heat antiguas; un error previo de indentación C corregido no cuenta como rojo causal. Verde:3tests/24.670s,156 casos score (26x6 pares) y negativos RNG por guarda y pareja. Mutación que elimina Bi-O detectada por assert C RNG (abort134); bytes restaurados y verificados por `check_bio_fixture_mutation.py`.
- Goldfish dos `openai/gpt-6.1-sol` terminado sin bloqueadores concretos: sesiones ses_dff391027ffeH0tSYgEEpi3ybl y ses_dff38fd3effe1KmrnCJh0V2Zng. Snapshots, hashes y triage `_work/goldfish/bio-mirror-fixture-20261122/`; revisores no ejecutaron pruebas ni auditaron el adapter excluido. Hashes de fuentes probadas coinciden con snapshots; las dos copias del build se verificaron contra HEAD antes de sincronizar.
- Preflight `20261122T010331708114Z-retarget-bio-mirror-fixture` exit0/0.389s, deriva propia de header y netsync ajeno preservado. Build de dos jobs en curso, log `_work/move-viewer/retarget/build-bio-mirror-fixture.log`. Siguiente: verificar build, backup/deploy experimental, recalibración y toma grabada Bi-O A/B con marcas de fixture. Ningún resultado host autoriza afirmar dueto real ni aceptación del owner.
- Resultado posterior: build `20261122T010400149385Z-retarget-bio-mirror-fixture` exit0/36.809s. Sin juego activo, backup verificado `BAG2JP.exe.bak-pre-bio-mirror-fixture` (SHA1518964F...), candidato desplegado únicamente en exp-8mb SHA256 `73E1449031DD3105BEECB72A66C300F42A6E01C8036D5B75FAA7933DFCC781CD`. Recalibración `rt-bio-mirror-calibration` en curso. Es un ejecutable diagnóstico temporal: no registrar su hash automáticamente como autoridad del visor; restaurar el previo probado al terminar el ensayo para evitar ampliar el despliegue por una prueba.

## Selector del exe phase23: ejecución reubicada comprobada (2026-11-22)
- Ejecutable del visor reconstruido con el registro nuevo: PyInstaller exit0, `MoveViewer.exe --smoke` exit0 (18 personajes, WAIT/request106). Ruta `_work/move-viewer/dist/MoveViewer/MoveViewer.exe`, SHA256 `820711EF213AC24B0699952E6C70D003408995675EBA8A6C26CFCBE3265ACD52`; logs `pyinstaller-selector-phase23.log` y `frozen-selector-phase23-smoke.*` en `_work/move-viewer/retarget/`.
- Goldfish completado: dos `openai/gpt-6.1-sol`, sesiones `ses_dff3f6414ffeuFCfmGs4KMoLEC` y `ses_dff3f5259ffehcOwcCLbhATLqo`, sin defectos bloqueantes concretos. Registro exacto conserva el hash anterior y rechazo de desconocidos; fijar todo el conjunto sería cobertura adicional, no defecto demostrado. Veredictos/triage en `_work/goldfish/selector-phase23-20261122/verdict.md`. No es conformidad del propietario ni permiso de publicación.
- Toma correctiva `rt-reloc-selector-newexe-20261122b`, run `20261122T004641000197Z-rt-reloc-selector-newexe-20261122b-vs`: accepted=true sin rechazos; game/rec/finalize exit0, 333.409s, restauración de ajustes, 150 guardados y hash exterior del estado verificada.
- P1 Strike BAG2 usa la entrada109 reubicada; P2 Strike BAG1 usa110. El paquete solo modifica109 (payload user468828160 y campo DF2 367472). Log:109 BAG2 size338696 frente a stock336300;110->BAG1 JP, sin sustitución109->BAG1. No repetir la atribución errónea de la toma a, que no ejercitaba109 reubicada.
- Revisadas imágenes de gameplay y vuelta al selector (`reloc-newexe-b-review.jpg`) y13 posiciones gf9500±12 paso2 de la grabación (`reloc-newexe-b-sequence.jpg`): ambos actores íntegros y movimiento visible. `song-end.png` ya muestra selector; no se presenta como imagen del resultado. No prueba fidelidad exacta del movimiento copiado ni cobertura universal de personajes.
- Candidato: registrar exclusivamente SHA1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264 en la política del visor. Rojo causal por digest ausente, luego107 pruebas exit0/7.136s. Goldfish dos GPT-6.1 Sol en curso, snapshots/spec/hashes `_work/goldfish/selector-phase23-20261122/`; desconocidos siguen bloqueados. Ejecutable del visor aún pendiente de actualizar con este registro.

## Fixture phase23: prueba real ejercitada (2026-11-22)
- Regresión `rt-reloc-selector-newexe-20261122a` accepted=true, harness332.725s, restauración verificada y ambos Strike íntegros/vuelta al selector inspeccionados. Límite descubierto al contrastar manifest: solo reubica109 (campo367472), no110. Elegir P1 BAG1 sustituye esa entrada: no prueba ejecución del banco reubicado, aunque log confirma109->BAG1 JP. No habilitar hash1518964F con esa toma; siguiente prueba invierte versiones (P1 BAG2/P2 BAG1).
- Bi-O P2: extracción densa de 49 posiciones alrededor de gf18431 de `rt-bio-slot0-strike-p2-20261121a`, montaje `bio-p2-fever-dense.jpg` inspeccionado. Primero la cámara muestra Strike; después ambos, con Bi-O azul reconocible e íntegro. No se atribuye el movimiento del rival a Bi-O ni se declara fidelidad de toda la coreografía.
- `rt-heat-duet-phase23-20261122a`, exe1518964F: manifest accepted=true, game/rec/finalize exit0, ajustes/150 guardados/estado restaurados y verificados. Run `20261122T002838154106Z-rt-heat-duet-phase23-20261122a-vs`.
- Log confirma score500000/500100 y RNGseed1; gf18001 req184/185, anim130/131. Revisados 25 fotogramas solicitados consecutivos alrededor de gf18001 y 25 muestras de la secuencia gf18200±240: ambos Heat A/B participan, modelos íntegros; vuelta al selector inspeccionada. Montajes `heat-duet-dense-start.jpg`, `heat-phase23-duet-sheet.jpg`, `heat-duet-return.jpg`. No garantiza frames físicos únicos ni sincronía exacta.
- Prueba diagnóstica intervenida, no juego natural ni cobertura de Gas-O. Se cierra la carencia de activación del fixture Heat, no toda la fase. El nuevo exe sigue fuera de la allowlist de reubicación hasta validar su flujo correspondiente. Próximo: completar evidencia fever de Bi-O/Gas-O reutilizando tomas aceptadas y guardar el checkpoint propio.

## Fixture de dueto no ejercitado (2026-11-22)
- Calibración nueva `20261122T002616187569Z-rt-score-phase23-calibration`: ocho aristas revisadas visualmente en `probe-score-phase23-sheet.jpg`, aceptadas con `accept_versus_calibration.py`; restauración verificada (150 guardados),95.421s. Captura posterior `rt-heat-duet-phase23-20261122a` iniciada con paquete Heat, mirror A/B, StrikeBAG2 y opt-in de dueto; resultado todavía pendiente. No se considera ejercitado el fixture hasta comprobar sus marcas y la grabación.
- El nuevo hash experimental no está en `selector_policy.RELOCATION_AWARE_SHA256`: la generación de reubicaciones BAG1 queda conservadoramente bloqueada para ese ejecutable. No se añade por equivalencia supuesta ni por compilación verde; necesita evidencia del recorrido correspondiente. El paquete Heat de esta prueba ya existe y no requiere regenerarlo.
- Resultado posterior: build `20261122T002449236618Z-retarget-score-phase23` exit0 (40.211s). Despliegue experimental verificado SHA-256 `1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264`, backup `BAG2JP.exe.bak-pre-score-phase23` verificado con hash anterior `35266C386CABD9019D7441FB558C3EA72BF5B6182C7C09417833D5BB837268CD`; no había partida activa. Recalibración `rt-score-phase23-calibration` en curso; sin prueba viva del fixture todavía. Instalación estable intacta.
- Corrección candidata del fixture, todavía sin aceptación en juego: residual permitido exclusivamente 3/23, manteniendo root/modo/baile1/3, región JP, Heat A/B, instrucción nativa y opt-in. Rojo causal del caso23 antes de corregir (abort134); suite posterior 3 tests exit0,26 casos score y regresiones callback/RNG. Dos Goldfish `openai/gpt-6.1-sol` sin bloqueantes; se reforzó que cada score se escribe exactamente una vez. Spec/hashes/respuestas resumidas en `_work/goldfish/score-residual-phase-20261122/`; veredicto no es aprobación del propietario ni permiso de despliegue. Preflight pasó; compilación de dos jobs iniciada, no despliegue todavía.
- Investigación suplementaria Ghidra headless del JP005 original: `FUN_800987f4` confirma umbral de canción para ambos jugadores y diferencia absoluta de puntuación <1000 para fever2; no basta alterar el gap. `FUN_80097444` corresponde a entrada Start/pausa y `FUN_800962a0` a preparación/carga: ninguna demuestra que fase23 sea equivalente a fase3. Exportaciones en `_work/move-viewer/retarget/ghidra-*.log`; no se cambia el guard ni el runtime. El MCP del ejecutable principal no contiene este overlay, límite ya registrado.
- `rt-heat-duet-fixture-20261122a`: grabación aceptada, rec/vs/finalize exit0; jitter p99 13.22 ms, audio del proceso. Restauración de ajustes, 150 guardados y hash exterior del estado verificada. Run `20261122T000259123960Z-rt-heat-duet-fixture-20261122a-vs`.
- El fixture fue solicitado y consta en `result.json`, pero no aparecen sus marcas de puntuación ni RNG. La traza de baile solo presenta fase `1/3/23`, no `1/3/3` exigida por el guard de puntuación. Esto explica una condición necesaria incumplida, no demuestra que fuese el único guard discrepante. Cabecera y C del fixture coinciden por SHA-256 en fuente y ambas copias de compilación.
- Revisado `_work/move-viewer/retarget/heat-fixture-fever-review.jpg` (21 muestras gf18000±300, paso30): Heat A ganador ejecuta fever con Heat B derrotado; modelos íntegros. Es evidencia de recorrido individual, NO dueto ni fixture ejercitado. No se relajan guards ni se repite una partida equivalente para buscar un resultado distinto.
- Checkpoint UI/modelo original `8f51a0c`; queda investigación acotada del guard nativo y cobertura fever Gas-O/Bi-O. La fase continúa abierta y no se infiere conformidad del owner.

## Comparación con modelo fuente original (2026-11-21, WIP)
- Validación diagnóstica Heat A/B en curso: `rt-heat-duet-fixture-20261122a`, paquete Heat retarget activo, escenario StrikeBAG2 y fixture existente `BAG2JP_TEST_P1_DUET=1`. Sus guards siguen limitados al mirror Heat A/B y sitio RNG nativo; no se modifican para otros personajes. Esperar manifest, logs y restauración antes de valorar. No es partida natural ni cobertura de Gas-O.
- Reconstrucción corregida PyInstaller terminada exit0; `_work/move-viewer/dist/MoveViewer/MoveViewer.exe --smoke` exit0: 18 personajes, WAIT/request106. Probe Qt fuente posterior a correcciones vuelve a renderizar modelos originales y destino. `check_packaged_slot0.py` confirma nuevamente slot0 exacto en ambos payloads instalados Heat/Bi-O (hashes ya registrados); no prueba por sí solo la pose runtime. Falta cobertura fever/dueto para cerrar la aceptación de fase.
- Goldfish terminado: dos `openai/gpt-6.1-sol`, sesiones y triage en `_work/goldfish/retarget-source-model-20261121/verdict.md`. Se corrigieron ciclos/índices/cobertura de modelos, límites DFS e informe, archivos truncados que escapaban de UI, temporizador principal al cerrar y panel residual tras fallo tardío. Suite posterior 106 pruebas exit0,4.276s. El ejecutable anterior a esas correcciones no se considera actualizado; reconstrucción corregida en curso.
- Checkpoint previo `8ddcf72`: comparación y cálculo de crecimiento unificados; evidencia corregida, no cierre de fase.
- La vista izquierda ahora carga modelo, texturas y mapa nativos del banco origen (Heat BAG1 y Gas-O), y la derecha usa el banco exacto producido por `copy_motions` sobre el modelo BAG2. Las dos vistas comparten reloj. Se permite padding exclusivamente cero mediante opt-in del parser; el comportamiento estricto por defecto se conserva.
- Suite completa: 102 pruebas, exit0, 7.659s. Probe Qt real `_work/move-viewer/retarget/check_comparison_ui.py`: ambas vistas renderizadas en Heat y Bi-O; capturas `heat-comparison-ui.png` y `bi_o-comparison-ui.png` revisadas, modelos origen/destino distintos y correctamente identificados. No demuestra sincronización exacta con el juego.
- Goldfish de esta ampliación en curso, dos `openai/gpt-6.1-sol`; snapshots/spec/hashes en `_work/goldfish/retarget-source-model-20261121/`. Pendientes ejecutable actualizado y cobertura fever/dueto; no conformidad del owner inferida.

## Retarget: revisión densa y comparación UI (2026-11-21, WIP)
- Goldfish: dos `openai/gpt-6.1-sol`, sesiones `ses_dff82f0a1ffem3aHcWR2gpbvsP` y `ses_dff82d880ffeP59dXkb7zToCFA`, CON HALLAZGOS. Copias/hashes/spec y triage en `_work/goldfish/retarget-comparison-ui-20261121/`. Confirmados y corregidos: cálculo previo sin retarget, contexto obsoleto, ventana huérfana al cerrar principal y arranque del reloj pese a error. Regresiones rojas causales antes de corregir; se añadió prueba de steps/duraciones/wrap y limpieza de imagen anterior.
- Verificación posterior: suite completa **99 tests, exit0, 6.415s**; repetición de ventanas Qt reales Heat/Bi-O renderiza ambas vistas en frame2/52. Fuente y resultado comparten ahora `_copy_body` para estimar/generar, incluyendo adaptación. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Revisadas las 12 páginas `*-dense-{1,2,3}.jpg` de `_work/move-viewer/retarget/`: 115 posiciones de fotograma por toma, Heat y Bi-O P1/P2, incluyendo salida de slot0. Modelos intactos y movimiento continuo sin rotura visible. WGC puede repetir/omitir imágenes; no son 460 fotogramas físicos únicos ni prueba de alineación exacta con los 53 frames del movimiento fuente.
- Corregido bloqueo de UI: `assignment_check` consultaba incompatibilidades brutas aunque el backend admitía perfiles revisados. Regresión real Heat/Bi-O roja antes del cambio y verde después.
- Comparación antes de generar, WIP: origen sin adaptar y resultado de `copy_motions`, ambos sobre **modelo destino**, con reloj compartido. No es la representación del modelo BAG1 original. Se probaron ventanas Qt reales para Heat/Bi-O; capturas `heat-comparison-ui.png` y `bi_o-comparison-ui.png` revisadas, ambas vistas renderizan y muestran frame2/52. Pendientes revisión Goldfish, suite completa y nueva distribución ejecutable.
- Fever sigue con cobertura parcial: la toma Bi-O P1 enfoca al rival ganador; el fixture existente es exclusivo Heat vs Heat. No se atribuye al importado lo que muestra Strike ni se declara aceptación de dueto.

### Toma correctiva en curso: slot0 en escenario Strike
- Revisión extendida: las cuatro hojas `{heat,bio}-p{1,2}-extended-go.jpg` fueron inspeccionadas, 41 muestras por hoja, actor correcto íntegro con balanceo/flexión y salida al movimiento siguiente. `check_go_trace.py` delimita slot0 Heat P1 gf8925–9037, P2 gf8849–8962, Bi-O P1 gf9466–9578 y P2 gf9420–9533; el extremo siguiente ya cambia de animación. Las hojas cubren también esa transición. No equivalen a igualdad cuantitativa de coreografía ni precisión de pantalla por frame.
- Límite comprobado del diagnóstico de dueto: `BAG2_DUET_RNG_GUARDS` en `mods-src/bag2jp.debug.anim-trace/bag2jp_score_fixture.h` exige Heat/Heat (ambos IDs 0); no sirve para Bi-O y no se alteraron sus guardas. El plano Bi-O P1 en gf18024/169.942s sigue centrado en el ganador Strike: no aceptarlo como prueba de fever de Bi-O.
- Bi-O P2 `rt-bio-slot0-strike-p2-20261121a`: manifest accepted=true, sin rechazos, juego/grabador/finalize exit0; run `20261121T231019117641Z-rt-bio-slot0-strike-p2-20261121a-vs`, 338.695s; restauración exterior y 150 saves verificados. Las cuatro tomas correctivas tienen captura válida.
- Revisión GO atribuida correctamente: Heat P1 gf8925, Heat P2 gf8849, Bi-O P1 gf9466, Bi-O P2 gf9420, con ventanas extraídas de ±60 (P2 Bi-O ±30) y paso3. Hoja reducida `_work/move-viewer/retarget/four-correct-actors-go.jpg`: Heat blanco/rojo y Bi-O azul íntegros en ambos lados, con variación de pose visible. Referencia `bi_o-slot0-reference.png` inspeccionada. Esto corrige la atribución al actor equivocado; aún no demuestra sincronía exacta ni fidelidad cuantitativa de la coreografía.
- Finalización posterior Bi-O P1: manifest `accepted=true`, sin rechazos, finalize exit0 y restauración exterior de state.toml verificada. Iniciada P2 `rt-bio-slot0-strike-p2-20261121a` (Strike vs Bi-O, StrikeBAG2). La aceptación técnica no demuestra fidelidad del slot0.
- Bi-O P1 `rt-bio-slot0-strike-p1-20261121a`: harness y grabador exit0; run `20261121T230300045584Z-rt-bio-slot0-strike-p1-20261121a-vs`, 338.299s, restauración de archivos y 150 saves verificada. Finalización de medios todavía pendiente al registrar este avance: no atribuir accepted=true ni validación visual antes del manifest.
- Corrección de atribución visual: el actor negro con camiseta S de los primeros planos gf12253 P1/gf11719 P2 es Strike, NO Heat. Las descripciones anteriores de esos planos no validan el movimiento Heat. Heat viste blanco/rojo. P2 b: ventana gf8849, ambos anim0/req0 al GO, sí muestra Heat completo; imagen `heat-p2-both-idle.jpg`, secuencias gf8849 y gf8861 extraídas para revisar al actor correcto.
- P2 b `rt-heat-slot0-strike-p2-20261121b` accepted=true, finalize0 y restauración verificada; jitter13.21ms. Compatible con hipótesis de carga concurrente, pero una repetición no demuestra causalidad. La toma a permanece rechazada e intacta.
- P2 `rt-heat-slot0-strike-p2-20261121a` RECHAZADA: finalize exit5, manifest accepted=false por jitter heartbeat p99 20.15 ms > un frame (~16.68 ms); 9 observaciones tardías y varias pausas, frente a P1 aceptada 13.01 ms/3 tardías. Audio process, recorder/versus exit0 y restauración verificada. Inspección offline de `HeartbeatClock` confirma gate vigente, sin cambios ni refinalización. Causa ambiental exacta no demostrada; hipótesis comprobable: procesamiento de imágenes/referencias concurrente añade latencia. Siguiente toma P2 b con idénticos parámetros y sin procesamiento paralelo; conservar a como diagnóstico, no aceptación.
- P1 Heat completada: `rt-heat-slot0-strike-p1-20261121a`, manifest accepted=true, recorder/versus/finalize exit0, restauración de controles/configuración/150 saves y state exterior verificada. Trace gf12253 `P1 ch0 anim0 req0`; secuencia extraída con `frames --span 24 --step 2`, hoja `_work/move-viewer/retarget/heat-strike-slot0-sheet.jpg`: Heat visible e íntegro, balanceo y flexión alterna de brazos/piernas. Referencia de articulaciones del movimiento retargetado de 53 frames en `heat-slot0-reference.png`, generada por `render_slot0_reference.py`, consistente cualitativamente con ese balanceo. No hay alineación de frame local/cámara ni prueba cuantitativa de igualdad de silueta; no afirmar fidelidad exacta.
- Toma P2 equivalente `rt-heat-slot0-strike-p2-20261121a` en curso. Bi-O/Gas-O y dueto continúan pendientes; no se cierra el objetivo por este resultado parcial.
- Fever P1 correctiva: trace gf17888 dispara req184/185 simultáneamente (anim130/131), no se deduce cobertura del simple `fever2`. Imágenes de gf17888 y gf18200 (`heat-fever-start.jpg`, `heat-fever-middle.jpg`) muestran «Fever time» y luego ambos personajes íntegros, enfrentados y gesticulando. Evidencia de participación conjunta; todavía sin comparación coreográfica completa o aceptación subjetiva del audio.
- Comprobación host independiente `_work/move-viewer/retarget/check_packaged_slot0.py`: los dos payloads instalados de cada personaje contienen exactamente el slot0 generado desde la variante BAG1 con el perfil y filtrado de cues actuales; hashes de overlays verificados. SHA movimiento Heat `beb84255ad121ed7c15267eb4958778f470d6c0fc317178625f3a72661aa6f75`, Bi-O `1b1ff5e80f9e48e4df6a9c2c54f0a83e822877802a9c54500b6c16990fd1671d`. Esto prueba contenido del paquete, no ejecución ni fidelidad visual.
- `rt-heat-slot0-strike-p1-20261121a`: captura autorizada Heat P1/Strike P2 en StrikeBAG2, sin cambios al ejecutable. El instalador diagnóstico ahora preserva paquetes existentes y exige coincidencia completa de nombres/hashes antes de reutilizarlos; no elimina el destino. Parámetro Stage transmitido explícitamente. Parser PowerShell sin errores; no había proceso BAG2JP activo al lanzar.
- Grabación/finalización y revisión visual pendientes: iniciar la toma no constituye aceptación. Las tomas anteriores siguen siendo evidencia parcial y la conformidad humana no se presupone.

## Revisión reabierta por el owner (2026-11-21)
- Corrección de evidencia: los paquetes retarget copian slot0<-0. `move_tables.json` resuelve req106 a slot71, no slot0. Las secuencias req106 no prueban el contenido copiado; el cierre previo no acredita esa aceptación en juego.
- Las cuatro capturas rt-heat/rt-bio P1/P2 mantienen accepted=true. Inventario de trace en `_work/move-viewer/retarget/review-coverage.json`; estados fever1/2 presentes, sin inferir dueto del número. La imagen Heat gf14314 muestra resultado de victoria P2, no demuestra dueto.
- Slot0 sí aparece en fase de partida en las cuatro tomas. Revisión correcta iniciada con Heat P1 gf12295 (stills alrededor de 124.5s); falta comparación de contenido con origen y revisión P2/Bi-O. Las imágenes de req106 quedan solo como comprobación del modelo íntegro. Sin nueva partida ni cambios de instalación en esta revisión.

## Candidato de reubicación no BAG1 (2026-11-21, solo host)
- Entradas fuera de la tabla del selector con presupuesto > holgura: Shorty 107/108 (presupuesto 1516 B, holgura 80 B). Copia slot0←74 crece 84 B (`_work/move-viewer/f3/find_shorty_pair.py`).
- Simulación del plan real con inventario y política del selector (`_work/move-viewer/f3/plan_shorty.py`, sin escrituras): 107→LBA 229086 y 108→LBA 229234, cada una de 301060 B, además de los dos campos de cabecera DF2 (367456 y 367464). No hay colisiones.
- Siguiente paso: generar el paquete, instalarlo en `BAG2JP-exp-8mb` con copia de seguridad y hacer una partida grabada con Shorty P1/P2 hasta el resultado y la vuelta al selector. Todavía no hay aceptación en juego.

## Selector: lector de autoridad en preparación (2026-11-21)
- `selector_policy.py` lee la tabla nativa completa y rechaza filas desconocidas, duplicados y tabla vacía. La autoridad actual contiene 30 entradas, no 32; ambas entradas de Strike están protegidas.
- Suite completa posterior: 86 pruebas, exit0, 6.273s. El lector todavía no se conecta a UI: el bloqueo global de reubicación sigue vigente hasta contrastar la autoridad con el plugin instalado.
- Un intento de comprobación por mutación mediante comando inline falló por quoting de PowerShell antes de ejecutar Python; no modificó archivos ni demuestra resistencia a mutación. Pendiente repetir mediante script sin quoting ambiguo.
- Autoridad contrastada: `_work/move-viewer/f3/check_installed_selector.py` empaqueta las 30 filas (840 bytes, `<HBB6I`) y las encuentra idénticas en `BAG2JP-exp-8mb/BAG2JP.exe`. `generate_mod` pasa ahora `relocation_blocked=blocked_entries(header)`: entradas del selector BAG1 nunca se reubican (pueden crecer in situ); el resto sí, con reservas. 86 tests + smoke OK. Goldfish GPT `ses_e0068f707ffeXzLdK9LYz2ON1R`: 3 hallazgos (tabla comentada, coma opcional, comprobador con extracción vacía), los tres corregidos con pruebas; 86 tests OK y binario instalado sigue coincidiendo. Detalle en `_work/goldfish/viewer-selector-policy-20261121/verdict.md`. Sin aceptación en juego nueva para reubicación de entradas no-BAG1.
- Resultado posterior: `_work/move-viewer/f3/check_selector_mutation.py` sustituyó el rechazo de fila desconocida por salida parcial; las aserciones detectaron la mutación. Restauración byte a byte verificada y las dos pruebas del lector volvieron a pasar (exit0). No cambia el bloqueo conservador de UI.

## Planificador de paquetes — WIP 2026-11-21
- Suite completa `py -3.13 -m unittest discover -s tools/move_viewer/tests`:84tests exit0,7.189s. Smoke `py -3.13 -m tools.move_viewer.app --smoke` completado: 18 personajes, primer movimiento WAIT/request106. No aceptación visual ni runtime implícita.
- Goldfish integración terminado: dos `openai/gpt-6.1-sol`, sin defectos bloqueantes demostrados; sesiones ses_e0084cd01ffej0ZzBEks39KoKa y ses_e0084bb1cffeTcuTYWI4WUd71v. Se aplicaron recomendaciones de cobertura: fallo de inventario impide plan/escritura y prueba con inventario+planificador reales rechaza cabecera de otro ID sin alterar manifest.41tests exit0; respuestas/triage y hashes en `_work/goldfish/viewer-ui-plan-20261121/`. Raíces de inventario ausentes bloquean deliberadamente; no se interpretan como vacías. Límites: faltan más bordes del planner, política selectiva BAG1 y aceptación visual de UI. Veredicto no es aprobación del propietario ni permiso de despliegue.
- Verificación posterior:39tests exit0, incluyendo preservación literal del manifest existente sin llamar al escritor y éxito en entrada pública con inventario de ambas raíces, paso de reservas/política por defecto y escritura solo de overlays planificados. Goldfish de integración en curso: dos `openai/gpt-6.1-sol`, copias/hashes/spec `_work/goldfish/viewer-ui-plan-20261121/`; aún sin veredicto. No hubo despliegue ni captura nueva.
- Integración WIP en `app.generate_mod`: inventario generado+instalado, planificación antes de escribir, no sobrescribir directorio existente y política conservadora que bloquea toda reubicación. Regresión de colisión en entrada pública roja por aserción antes del cambio; suite conjunta37tests exit0. No aceptación UI visual ni Goldfish de esta integración todavía; falta ampliar pruebas de éxito/preservación y revisar. No nueva partida ni despliegue.
- Protección por defecto: omitir `relocation_blocked` ahora prohíbe toda reubicación; un conjunto vacío exige opt-in explícito del llamador y no demuestra compatibilidad. Regresión causal (`ValueError not raised`) antes de corregir; suite conjunta35tests exit0 después. UI sigue sin conectarse hasta derivar política BAG1 y revisar el planificador.
- Colisión atribuida por lectura de manifests: `bag2jp.test.strike-relocated-individual2` reserva `[367472,367480)` y `bag2jp.test.move-assign-strike-from-strike-variante-bag1` reserva tamaños `[367476,367480)` / `[367484,367488)`, en generado e instalado. Se preservaron ambos. El error del planificador ahora incluye intervalos exactos;34tests exit0 tras ese cambio.
- Endurecimiento posterior: tres rojos causales para reservas inválidas antes de leer disco; corregido y suite conjunta34tests exit0. Prueba de solo lectura con inventario real y Strike109/110 rechazó `package overlay intersects reserved span`: la cabecera ya está reservada por paquetes existentes. No se escribió ni sustituyó paquete alguno; no excluir esos paquetes por ID para forzar éxito. Falta atribuir la colisión exacta y presentar el conflicto en UI sin habilitar una combinación incompatible.
- `package_plan.py` prepara overlays sin escribir: asigna cada entrada por separado, salta huecos reservados, comprueba también cabeceras y permite prohibir explícitamente reubicaciones incompatibles con BAG1/BAG2. Dos pruebas fallaron por aserción antes de implementar; suite conjunta33tests exit0 después.
- No conectado a UI ni aceptado: falta probar disco real, validación adversa de reservas/overlays, derivar la lista bloqueada desde la autoridad del plugin y Goldfish. El parámetro de bloqueo no constituye por sí solo una protección de UI. No hubo nueva partida ni cambio de instalación.
- Next: endurecer y verificar el planificador antes de conectarlo a `app.generate_mod`; preservar los paquetes existentes y el bloqueo BAG1. La captura P1 anterior sigue siendo evidencia histórica reutilizable, no aceptación de este código nuevo.

## Inventario de reservas — avance 2026-11-21
- Goldfish terminado: dos GPT reales `openai/gpt-6.1-sol`, ambos CON HALLAZGOS. Colecciones TOML vacías mal tipadas aceptaban inventario vacío: confirmado por cuatro rojos de aserción; corregido exigiendo listas de tablas para target/overlay/patch, con nueve variantes de regresión. Suite conjunta31tests exit0 e inventario real148 intervalos tras corregir. Copias/hashes/veredicto en `_work/goldfish/reservation-inventory-20261121/`, sesiones ses_e009801c5ffeVvkzYBtIAOjCvQ y ses_e0097f091ffeHKJI9ebRgGQb0a. Tests adicionales sugeridos siguen siendo límites de cobertura; no aceptación UI/runtime ni bloqueo concurrente. Siguiente cambio: conectar inventario/asignador a generación con pruebas de integración y protección explícita del switch BAG1.
- Nuevo `tools/move_viewer/reservations.py`: lectura de todos los paquetes declarados, incluidos deshabilitados; valida destino JP, ruta contenida, hash/tamaño y offsets. Proyecta `disc_raw` conservadoramente a sectores de usuario completos; formatos de overlay/parche desconocidos bloquean la operación. No modifica archivos ni excluye paquetes por ID.
- Rojo de aserción observado en cinco pruebas; después, 24 pruebas conjuntas (`test_reservations` + `test_swap_mod`) pasan. Inventario real mediante raíces del resolutor central: 148 intervalos únicos verificados. Todavía no es una reserva concurrente ni está conectado a la UI; faltan pruebas adversas adicionales, revisión Goldfish y asignación que salte reservas antes de habilitarlo.
- Siguiente: validar payload fuera de paquete, destino/offset inválidos y bordes raw; integrar selección de LBA libre sin ignorar colisiones de cabecera ni el límite del switch BAG1. Reutilizar captura P1 ya válida.
- Avance posterior: esas validaciones adicionales pasan y `allocate()` elige primer hueco alineado, salta reservas desalineadas y rechaza agotamiento; rojo causal de dos pruebas antes de implementar. Suite conjunta30tests exit0. Inventario real148 intervalos: un payload de166sectores se sitúa en229086, sin reutilizar228920 ocupado. No se ha conectado todavía a `generate`/UI. Dos revisiones Goldfish en curso sobre copias y hashes de `_work/goldfish/reservation-inventory-20261121/`; veredicto pendiente, no cerrar como aceptado.

## 2026-11-21 — continuación y reubicación experimental
- OpenCode: `_work/autocontinue/log.jsonl` confirma `loaded:true`, flag activo e inyecciones de contexto a las 16:02:23, 16:02:31 y 16:03:35 UTC. Esto verifica carga/inyección del plugin v2, no autoenvío de mensajes ni garantía de continuidad del modelo.
- Reubicación host WIP: commits `13460a4` / `92e4c72`; Strike entrada 109, casilla 73 desde variante BAG1, payload 338696 B en disc_user 468828160 y parche DF2 de 8 B en 367472. Paquete experimental `bag2jp.test.strike-relocated-individual2`.
- Preflight `20261121T160417888493Z-move-viewer-relocation-20261121` pasado; drift de netsync ajeno preservado. Ghidra MCP confirma main JP y loader `FUN_8001f874`: suma `offset >> 11` a la base de archivo y lee el tamaño redondeado a sectores; no impone aquí el tamaño ISO de BUST2.BIN.
- Toma `f3-relocated-strike-20261121a`: harness terminado, song-end/returned-selector presentes, restauración de ajustes/cards verificada y hash externo de state.toml restaurado. **Grabación rechazada**: manifest accepted=false, jitter heartbeat p99 25.78 ms; finalize exit5. No cuenta como validación ni se re-finaliza para rescatarla. Trace: P1 req104→anim73 no ocurrió (0 hits); no demuestra el movimiento objetivo.
- Diagnóstico offline en `_work/recordings/f3-relocated-strike-20261121a/offline-diagnostic.json`: 1912 beats, 4 descartados por el algoritmo vigente; gaps del observador p99 12.46/max74.59 ms, lectura p99 7.15/max41.83 ms. **Corrección posterior:** el anterior valor de productor 8.81 ms era una comparación inválida con CSV antiguo: identidad inicial/final idéntica, 870 filas hasta gf5220 y ticks de otro proceso. Se retira esa inferencia; no se altera la captura ni su rechazo. El reloj monotónico del observador reproduce 25.78 ms, mientras wall-minus-monotonic solo varía 0.95 ms: no explica el fallo un salto de hora civil. Brackets conservadores entre lecturas dejan 19 intervalos con desviación inevitable mayor de un frame (máximo gf7962, mínimo 289.09 ms extra); por tanto, no basta atribuir todo al retraso del poller. Perf histórico: 20 s por debajo de57vbl/s, mínimo34 en t134; CPU global100% en t131..139 con juego ~8..10% de máquina. Hay contención del host compatible con el fallo, pero no se identificó el proceso responsable ni causalidad del encoder. FFmpeg probe: raw1920x1080/60fps/194.75s/4.34GB, audio process separado por diseño. Script diagnóstico tuvo fallo inicial de raíz relativa y comparación de productor obsoleta, ambos corregidos en el informe.
- Backend `generate(..., relocate_lba=...)` opt-in: asigna sectores separados para P1/P2, rechaza overlays solapados antes de escribir. Strike109/110 genera 338696B en 468828160/469168128 y cabeceras en367472/367480; agotamiento no crea paquete parcial. **UI sigue sin activarlo** hasta reservar frente a otros paquetes; el backend solo coordina entradas del mismo paquete. BAG1 switch sigue fuera de cobertura al reubicar.
- Goldfish: 2 revisores GPT reales `openai/gpt-6.1-sol`, CON HALLAZGOS; spec/copias/hashes/veredicto en `_work/goldfish/viewer-relocation-20261121/`. Aplicados: rechazo de lectura corta (rojo de aserción observado), pruebas padding y unittest.main al final. Suite de módulo: 15 tests, exit0. Deuda preexistente no resuelta: índices negativos y atomicidad/controles TOML de write_package; cobertura de mezcla/exact-edge/overlap incompleta. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Investigación del disparo: exportación Ghidra acotada terminada exit0/13.03s. Candidatos80092b18/8009395c son gráficos, no animación; la exportación8009c6a8 empezó dentro de un bloque y creó una función artificial: no usarla como límite real. PayloadJP005 coincide exactamente con `assets/archive/system/005.dbi[12:]` (SHA payload c180916e0f9fd6cc0cb9bb88b41e61c6feae197f1215a6bb17d80996004e00d9). Segundo pase headless **readOnly**, `_work/move-viewer/f3/intro-ghidra-readonly.txt`, confirma función existente80099e90 y rama de estado8009c574→8009c594; bucle8009c5a0 llama80049f24, que MCP identifica como `rand()`. Palabra8009c5ac=30420001 (`andi v0,v0,1`), consumidor suma103 en8009c670. Candidato de fixture34020001 (`ori v0,zero,1`) todavía **no aplicado**: caller externo/dispatch y costura de ejecución pendientes. No confundir ausencia de referencias directas con ausencia de llamadas indirectas.
- Toma **diagnóstica** `f3-relocated-strike-clock-20261121b` lanzada mediante `pwsh -NoProfile -File _work/move-viewer/f3/run_capture_diagnostic.ps1`: wrappers nuevos derivados sin editar los originales, `-AudioDump` explícito para obtener probe fresco, audio process/WGC/gates intactos y telemetría CPU por proceso cada segundo (solo lectura). Sin juego activo al iniciar; CPU global26% en el chequeo previo. Estado externo protegido por hash y restauración del wrapper. Resultado/captura/restauración todavía pendientes de notificación; no es ensayo determinista del movimiento ni aceptación.
- Lead de callers: barrido Capstone por palabra encuentra `jal 80099e90` en80096664/8009d2e4/8009e20c. La búsqueda inicial vacía usaba por error el prólogo de pila80099e98 como destino, no la entrada80099e90: no era evidencia de llamada indirecta. Preparado pase Ghidra readOnly `intro-ghidra-callers.txt`, **todavía no ejecutado** para no añadir Java/compilación durante la captura diagnóstica. Sin fixture nuevo.
- Resultado posterior de `f3-relocated-strike-clock-20261121b`: **captura accepted=true**, finalize/recorder/harness exit0; jitter observador12.42ms, productor fresco7.58ms (1892 frames coincidentes, identidad inicial/final distinta). Informe derivado `fresh-clock-comparison.json`; ninguna relajación de gates. Una toma buena no demuestra que AudioDump corrija el jitter anterior ni identifica su causa. Telemetría solo observada, sin detener procesos ajenos.
- **Comprobación técnica acotada P1**: trace Strike ch1 req104→anim73 en gf5443 y5998; casilla73 sigue activa hasta transición gf6453. Revisión visual del inicio alrededor de gf5998 a paso1, secuencia17.57..25.58s muestreada a paso24 y resultado gf14567 a paso1: personaje íntegro y animado, partida llega a `1 Player Win`, selector visible al final. Evidencia en `_work/recordings/f3-relocated-strike-clock-20261121b/{intro-start-sheet.jpg,intro-sequence-sheet.jpg,result-onset-sheet.jpg,result-selector-sheet.jpg,owner.mp4,manifest.json}` y run `_work/versus-runs/20261121T172715949854Z-f3-relocated-strike-clock-20261121b-vs`. `song-end.png` ya muestra el selector: el resultado se demuestra con el vídeo/trace, no con el nombre de esa captura. Restauración de ajustes y150 saves verificada; state externo también por hash.
- Límites: no comparación visual exhaustiva con BAG1, ni inspección de cada frame de toda la canción; audio process validado objetivamente por el manifest, calidad subjetiva sin escuchar. No cubre P2 reubicado, cambio BAG1/BAG2, LOSE3 reubicado ni otros personajes. Latencia pantalla sin calibrar y WGC puede repetir/omitir frames; no garantía±2frames. **Conformidad del owner pendiente**, no aceptación general del visor.
- Selector: no se aplica fixture ni se ejecuta el pase adicional de callers, porque el disparo natural sí ejercitó104→73 en la captura válida. Se conserva la investigación como lead, no como parche verificado. Evita ampliar código nativo sin necesidad.
- Guarda host posterior: `generate(..., reserved_spans=...)` recibe rangos absolutos disc_user semiabiertos `[inicio, fin)`; valida límites enteros (sin bool), no negativos/no vacíos antes de build, y rechaza intersecciones de cualquier overlay, incluida cabecera DF2, antes de escribir. Default vacío preserva llamadas previas, **no implica inventario automático ni bloqueo concurrente**. Rojo causal observado para colisiones y reservas inválidas (fixture inválido inicial corregido antes del rojo de aserción); suite19tests exit0. Mutación que solo revisa el primer intervalo detectada por la prueba de segunda cabecera; restauración byte a byte. Evidencia reproducible: `_work/move-viewer/f3/check_reservation_mutation.py`.
- Inventario offline solo lectura: `_work/move-viewer/f3/inventory_reservations.py` consume rutas centrales `paths.move_viewer_work` y `paths.experimental_install`; informe `reservation-inventory-20261121.json` enumera137overlays/20manifiestos con hash verificado y0errores. Cuenta todo paquete declarado, incluso desactivado; no interpreta estado activo ni protege contra cambios simultáneos. En la zona libre DUMMY solo aparece el paquete Strike experimental duplicado entre generado/instalado, ambos bytes `[468828160,469166856)`: no reutilizar ese rango para otro paquete. Inventario derivado/evidencia, todavía no consumidor de producción.
- Goldfish de la guarda: 2 revisores reales `openai/gpt-6.1-sol`, ambos SIN HALLAZGOS BLOQUEANTES; copias/spec/hashes/respuestas referenciadas en `_work/goldfish/viewer-reservations-20261121/`. Único hallazgo leve compartido: faltaba prueba exclusiva de segundo overlay DF2; aplicado y sensible a mutación después de revisión, sin cambiar fuente productiva revisada. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Investigación posterior del inventario: inspección de24manifiestos generados/instalados encuentra137overlays `disc_user`,35 `disc_raw` y1patch `main_exe`; ningún patch `disc_user` presente. Hay targets JP con SHA exacto y otros solo con game_id. El inventario preliminar solo contaba manifiestos con overlays user (20), no todos (24). **No es todavía un inventario completo de escrituras de disco**: se deben proyectar también rangos raw a sectores afectados de user, o bloquear conservadoramente su presencia; no ignorarlos. Ejemplo real regional: raw offset151097184, payload4816896bytes. Observación de esquemas, no aceptación del futuro parser ni prueba de ausencia de otras formas.
- **Siguiente**: integrar un inventario conservador de paquetes (generados e instalados, incluyendo duplicados/versiones y overlays raw), elegir sectores no reservados y bloquear conflictos de cabecera antes de conectar `relocate_lba` a `app.generate_mod`. No basta omitir el paquete por id: puede existir una copia instalada diferente. Resolver o bloquear explícitamente el cambio BAG1/BAG2 de entradas reubicadas. Reutilizar captura P1 mientras no cambien inputs/runtime; conformidad visual del owner pendiente, sin impedir investigación host autorizada. Sin instalación estable, publicación ni snapshot de release.

Plan and progress: `_work/move-viewer/gantt.md`. App: `py -3.13 tools/move_viewer/app.py`.

## F2 reassignment (WIP, not owner-accepted except copy take)
- Copy semantics: slot <- copy of an original motion (`swap_mod.py --copy`); take f2-copy-20261119a accepted, owner "si esta bien".
- Growth: the bank lives in place at the player base; struct follows align4(base+size).
  Measured budget Heat costume A: 912 B on P1 (entry 95, RAM dump heat-ramdump-20261119) and
  P2 (entry 96, heat-p2-ramdump-20261120; Strike P1 free 4388 B). Ghidra: DAT_80089230 block
  at the P2 region tail (FUN_800337b8) is consumed during P2 load (FUN_80033f14), so it does not
  reduce the budget. Costume 4 (167/168) keeps the stock bank when growing. P2 in-game take:
  f2-grow-p2-20261120c ACCEPTED (Strike P1, Heat P2, slots 72<-0x3A, 73<-0x54, +596 B):
  P2 plays req104 -> anim73 at f6084; stills `_work/move-viewer/f2/p2c_sheet.png` show the floor
  spin / handstand / stand-up of render `f2/render84/heat_m084_sheet.png`. Takes a/b were valid
  but did not show the patched slot on screen (WAIT off-camera; CPU picked 73 not 72).
- A grown entry patches its 4-byte DF2 size field (disc_user 366592 + 8 + 8*entry + 4).
- Regional localization now owns only header bytes 366692..366693 (see
  `mods-src/bag2jp.localization.regional/1.0.0/PAYLOAD_README.txt`); both compose.
- Evidence: take f2-grow-20261119d (capture accepted, p99 12.7 ms; regional + grow enabled):
  WAIT req106 period 128 fr (stock 108) = grown 0x06. f2-grow-20261119c rejected (jitter 21.2 ms), kept.
  f2-grow-20261119b (regional off) stills `_work/move-viewer/f2/grow_sheet.png`.
- Not verified: frames of take d, translated logos visible with boot_logos=international, other characters' budgets.

## Goldfish 2026-11-19 (requested gpt-6.1-sol, answered DeepSeek V4.1 Flash Free): OK con cambios
Applied: removed `--header-sector` (unsafe: collided or leaked regional bytes); UI notes state P1 costume A only;
host test for the 4-byte size overlay; regional sparse script versioned (`tools/move_viewer/regional_sparse179.py`).
Pending: `--max-growth` not tied to GROWTH_BUDGET in CLI; `.bak` manifests inside version dirs; visual review of take d.

- 2026-11-20 budgets (RAM dumps, P1=P2): Heat 912, Strike 4388, Comet 15568, Shorty 1516, Bi-O 672 B; GROWTH_BUDGET updated. Goldfish (asked gpt-6.1-sol, answered DeepSeek V4.1 Flash Free) on 045a867: OK con cambios; applied ValueError + argparse error, --max-growth only with --copy, tests moved to test_swap_mod. Not done: per-entry budgets (P1/P2 measured equal).
- 2026-11-20 full roster: harness `versus_session.py --action explore [--explore-seed]` mapped the select grid (18 ids, mask 3FFFF, 56 edges; runs roster-explore-20261120b/c, 54 stills reviewed, calibration accepted; `accept_versus_calibration.py` now requires one still per edge). Budgets (one side measured each, applied to both costume-A entries): Tsutomu 8268, Kelly 68, Pander 6132, Kitty-N 5424, Hiro 41052 (matches earlier Ghidra estimate), Capoeira 0, Robo-Z 11316, Columbo 94708, Sushi Boy 33756, Chichi&Sally 37684, Michael Doi 43108, McLoad 12280, Hustle Kong 1192 B; Heat P2 re-measured 912. Kelly/Capoeira effectively no growth. Not verified: second side for these 13; costume 4 entries.


- 2026-11-20 BAG1 regrid 'escalado' (tools/bag1import/anim_remap.py B1_LEVEL; L4 row = BAG1 level-0 combo): Heat/Strike payload 3A9D9D70 deployed to exp-8mb only. Take regrid-heat-20261120a ACCEPTED (Heat BAG1 vs Strike BAG1): row-4 requests 23-27 -> slots 2,7,13,23,30 at f12998-14636; stills _work/move-roles/regrid/l4_sheet.png show both dancing distinct moves, no glitches. Calibration re-accepted after rebuild (seeded explore roster-recal-20261120; edge stills reused from run c, exe change = mod payload only). Pending: Goldfish review, Gas-O regrid, visual per-move identity vs BAG1 (C/F/J) not checked frame-by-frame.
- 2026-11-20 row-0 clap: anim_remap b1_path row 0 cell 0 = BAG1 (0,0) A (request 1 = slot 6). Payload B80770CE deployed exp-8mb only. Take regrid-clap-20261120a ACCEPTED (owner watched owner.mp4: "si esta bien"): request 1 -> BAG2 slot 6 (= BAG1 anim 1, cell A) at f6962/f7592; stills _work/move-roles/regrid2/clap_sheet.png show upright arms-out then hands together at chest, matching BAG1 clap_heat.png. test_strike_import_safety slot 6 expectation 21 -> 1 per owner requirement. Gas-O not regridded.
- 2026-11-20 Goldfish (requested gpt-6.1-sol, answered DeepSeek V4.1 Flash Free) on 3c9df3a/388eb9b: OK con cambios, no ALTA. Applied: ScaledGridTests (row levels, valid transitions, 34/35 anims; reverting B1_LEVEL now fails), B1_LEVEL domain check, b1_path docstring/types, corrected comments. Clap identity of A is inferred from stills (trace proves req1 -> anim 1 only). Accepted limit: BAG2 level-ups across row 4 (e.g. alt slot 44) have no BAG1 level-up variant and replay the normal anim (L4 is level 0); documented in anim_remap.py. Accepted payload B80770CE lives in uncommitted mods-src manifest/index together with pre-existing Gas-O tank edits; commit pending separation.

- 2026-11-20 Gas-O regrid (escalado + aplauso): payload C8C0B4F1 en exp-8mb; toma regrid-gaso-20261120a aceptada; P1 Gas-O req1 -> anim6 f7057, req2/7/8/9/10 -> 11/20/26/36/52. Fotogramas _work/move-roles/regrid3/gaso_clap_sheet.png: pose erguida con brazos al pecho; aplauso no concluyente a esta resolución. Fila 4 de Gas-O sin comprobar.
- 2026-11-20 Goldfish sobre b2011ed + rebuild_regrid.py (pedido DeepSeek, respondió Beam Free): OK. Tercer miembro Gas-O intacto, índice/manifest coinciden con regrid3, Heat/Strike sin cambios. BAJA: rebuild_regrid sale con 1 en éxito parcial; regrid3 en _work no versionado. El exe instalado incluye ediciones no guardadas de bag2jp_gaso_tank.h.
- 2026-11-20 Pestaña Combos (b790f04). Goldfish (pedido DeepSeek, respondió Beam Free): OK con cambios. Aplicado: anotación showEvent. Pendiente BAJA: acceso tables['characters'] sin .get, load_remap cachea fallo y muta sys.path, KeyError si cambia LEVEL_LENGTHS; la MEDIA 'sin test de app' es errónea (tools/move_viewer/test_app.py existe) aunque no cubre la pestaña Combos. Previsualización desde Combos sin probar.

### 2026-11-20 — eventos de sonido al copiar desde la variante BAG1 (F3.1)
- Ghidra MCP (SLPM_862.19): `FUN_8002e2d0` recorre la tabla global de cues `0x8007F180` y toca la primera con el id pedido; si no existe, no suena.
- Las variantes BAG1 usan ids propios `0x6000 + char*0x100` (`tools/bag1import/rebase_cues.py`), que un banco BAG2 original solo tiene cargados si el rival es esa variante.
- Regla en `swap_mod.mute_variant_cues`: al copiar desde otro banco, eventos tipo 2/3 con id 0x6000-0x7FFF pasan a 0x1FFF (silencio, como el pipeline). Tipos 1 y 16 ya usan códigos BAG2 (`anim_remap.fix_events`) y se conservan; ids bajos (0x1-0x22, relativos al banco) se conservan y sonarán con el banco BAG2 del personaje (sin verificar de oído).
- Strike variante: 105 eventos silenciados (ids 0x6100-0x610B). Sin prueba en partida.

- 2026-11-20 F3.1 en partida: toma f3-cross-strike-20261120a ACEPTADA (Strike BAG2 P1 vs Heat; WAIT 71 <- WAIT 71 de la variante BAG1, +420 B, entradas 109/110, cues de variante silenciados). Traza: req106 -> anim71 cada 88 fotogramas desde f5624; fotogramas gf6530-6650 (_work/move-viewer/f3/cross_sheet.png) muestran a Strike de pie sin deformaciones. No verificado: diferencia visual frente al WAIT stock (duraciones 46/45 claves casi iguales), otros movimientos, P2 con el mod. state.toml restaurado (hash verificado).

## 2026-11-21 Cuelgue LOSE3 con bancos crecidos (causa raíz)
- Síntoma: con un mod que hace crecer el banco de Strike (+420 B), el resultado se cuelga cuando sale LOSE3 (anim 100); 3/3 casos. Sin mod no ocurre.
- Evidencia (volcados `_work/move-viewer/f3/hang/`): el banco en RAM sí crece (member1 0x427ac→0x42950), pero la estructura del jugador sigue en 0x8012fcc4 y la TOC DF2_ en RAM conserva el tamaño stock (0x521ac). La estructura pisa la cola del banco (anim 100).
- Causa: `bag2jp_bag1_versions.c:206-217` reescribe cada fotograma los tamaños DF2_ de Heat/Strike/Gas-O (`b1_alt_entries`) con valores compilados.
- Arreglo `f537f4d`: GROWTH_BUDGET 0 para heat/strike/bi_o. Las tomas F2 de Heat crecido tenían el fallo latente (no tocaron la cola).
- Pendiente: validar en juego mod sin crecimiento + LOSE3 (bucle `f3-nogrow-lose3-20261121`); opción futura: que el plugin respete el tamaño del disco.

- Validación en partida (2026-11-21): mod de prueba `bag2jp.test.force-lose3` (`_work/move-viewer/f3/force_lose3_mod.py`; jp005+0x91d0 `addiu v0,v0,0x96`→`addiu v0,zero,0x98`, disc_user 864732) + Strike sin crecimiento (72<-71). Toma `f3-forced-lose3-20261121-1` aceptada: Heat P2 LOSE3 req152 anim100 en f014398, sale a fase 2/9 en f015787 sin cuelgue; state.toml restaurado (hash verificado). Antes: 3/3 cuelgues con banco crecido. Las 6 rondas sin forzar (`f3-nogrow-lose3-20261121-1..6`) no sacaron LOSE3.


## 2026-11-21 bag1-content respeta el tamaño del disco
- `bag2jp_bag1_versions.c` guarda por entrada el tamaño BAG2 que reporta la tabla DF2_ (si un mod lo creció) y lo restaura en vez del tamaño compilado. Exe exp-8mb BB95C688 (backup `_work/move-viewer/f3/BAG2JP.exe.bak-20261121-presize`).
- Toma f3-sizefix-lose3-20261121-1 aceptada: mod Strike WAIT +420 B + force-lose3, Heat P2 LOSE3 f014397 -> phase 2/9 f015786 (antes colgaba). state.toml restaurado.
- GROWTH_BUDGET Heat/Strike/Bi-O restaurado (912/4388/672). Sin probar: Strike como perdedor con banco crecido, Bi-O.
- Goldfish (pedido DeepSeek, respondió Opus 5.5): OK con cambios. Aplicado MEDIA: b1v_reset borra los tamaños guardados. Pendiente BAJA: tamaño 0 como centinela, sin cota de cordura, sin test de host, presupuestos no comprueban hash de runtime; savestate con BAG1 activo usa tamaño compilado (limite declarado).

- 2026-11-21: toma aceptada f3-sizefix3-lose3-20261121-1 (exe 0D3BC951, Heat P1, Strike P2 con banco crecido +420 B y LOSE3 forzado): Strike P2 LOSE3 req152 anim100 en f014387 y salida a fase 2/9 en f015967, sin cuelgue. Restauracion de state.toml verificada (CFD4F8CA). Sin probar: crecimiento de Bi-O y cambio BAG1/BAG2 con una entrada crecida.

- 2026-11-21: Bi-O/Gas-O no puede crecer: sus entradas tienen 3 miembros y el banco no es el ultimo (grow_entry lo rechaza). GROWTH_BUDGET bi_o = 0; los 672 B medidos quedan sin uso hasta implementar el desplazamiento del tercer miembro.

- 2026-11-21: grow_entry desplaza los miembros posteriores al banco (el juego los localiza por la cabecera DFS, FUN_8001fb58). Bi-O vuelve a tener presupuesto 672 B. Toma aceptada f3-bio-grow-lose3-20261121-1 (Heat P1, Bi-O P2 con WAIT 71<-0x00, +524 B, LOSE3 forzado): Bi-O LOSE3 req152 anim100 en f014713 y fase 2/9 en f016051, sin cuelgue; state.toml restaurado (CFD4F8CA). No comprobado fotograma a fotograma que WAIT muestre el movimiento nuevo (periodo req106 = 104 fr).

## 2026-11-21 Cambio BAG1→BAG2 en la misma sesión con banco crecido
- Toma `f3-switch-20261121-1` aceptada (`_work/move-viewer/f3/switch_take.ps1`; nueva opción `versus_session.py --second-versions`). Partida 1: Strike BAG1 (entrada 109 -> BAG1 en f3736). Partida 2: Strike BAG2 con WAIT crecido +420 B (109 -> BAG2 en f17672). Strike P1 LOSE3 req152 anim100 en f028639 -> phase 2/9 en f030055: sin cuelgue. state.toml restaurado. No revisado fotograma a fotograma; `--second-versions` sin test de host.


- 2026-11-21: repetida la toma de cambio BAG1->BAG2 con el arnés corregido (2b5c3e4): f3-switch-20261121-2 aceptada; confirmaciones nuevas BAG1 y luego BAG2 para Strike; entrada 109 -> BAG2 en f17597; segunda partida Strike LOSE3 req152 en f028604 -> fase 2/9 en f030106, sin cuelgue; state.toml restaurado (hash OK). No revisada fotograma a fotograma.

## 2026-11-21 Cota de crecimiento en bag1-content
- `B1V_MAX_GROWTH 4388u`: el tamaño BAG2 leído en RAM solo se acepta entre stock y stock+4388; si no, stock. Registra una línea al cambiar.
- exe 808F2752 en exp-8mb; calibración roster-recal-bound-20261121 (aristas/capturas reutilizadas).
- Toma f3-bound-lose3-20261121-1 aceptada (Heat P1, Strike P2 con WAIT crecido +420, force-lose3): log 'entry 109/110 BAG2 size 336720 (disc 336720, stock 336300)'; Heat P1 LOSE3 req152 f014483 -> phase 2/9 sin cuelgue; state.toml restaurado CFD4F8CA.
- Sin verificar: Strike como perdedor con este exe; rechazo fuera de cota en juego (solo por código).

- Goldfish 31bae3e (pedido deepseek-flash: ECONNREFUSED; respondió Sonnet 5.5): OK con cambios, sin ALTA. Límite conocido (MEDIA): savestate cargado con variante BAG1 activa deja el tamaño BAG2 sin observar -> al volver a BAG2 se usa stock; con banco crecido puede reaparecer el cuelgue LOSE3. Evitar savestates en BAG1 con mods del visor que crecen. BAJA pendientes: sin log en vuelta a stock/fallback; test lista heat/strike/bi_o a mano; cota duplicada a mano (cubierta por test).


## 2026-11-21 Cota de tamaño: test C de host y log de rechazos
- Goldfish GPT (gpt-6.1-sol) sobre 31bae3e/16626aa: OK con cambios. MEDIA aplicada: la cota vive en `mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_size.h` (`b1v_accept_size`), probada compilando el C real con gcc de WSL (`tools/move_viewer/tests/test_bag1_size.py`: stock-1, stock, +4388, +4389, 0, 0xFFFFFFFF; la mutación de la cota la pone en rojo). BAJA aplicada: se registra cada valor nuevo de la tabla, incluidos la vuelta a stock y los rechazos.
- Exe F462EAE4 en exp-8mb (copia `_work/move-viewer/f3/BAG2JP.exe.bak-20261121-log`). Calibración roster-recal-log-20261121 aceptada (aristas y capturas reutilizadas).
- Tomas aceptadas f3-log-strikeloser-20261121-1 y f3-log-strikep2-20261121-1 (Strike crecido +420 y force-lose3): log 'entry 109/110 BAG2 size 336720 (disc 336720, stock 336300)'; Heat perdió con LOSE3 en las dos (f014463 y f014481) y se pasó a la fase 2/9 sin cuelgue; state.toml CFD4F8CA.
- Sin verificar en este exe: Strike como perdedor (sí lo está en f3-sizefix3 con la misma lógica de tamaño) y los savestates con BAG1 activo (límite conocido).

## 2026-11-21 Strike perdedor con banco crecido (exe F462EAE4)
- Mod de prueba `bag2jp.test.force-winner` (`_work/move-viewer/f3/force_winner_mod.py`): anula `bnez` en jp005 0x80098940 (FUN_800987f4) → gana P2 salvo empate. Intentos previos (store 0x800990b8 = inicialización; tabla 0x8009E8A4 = cuelgue) descartados.
- Toma f3-forcewin3-strike-20261121-1 aceptada: Strike P1 (WAIT +420 desde variante BAG1) LOSE3 req152 anim100 f014652 → phase 2/9 f016207, sin cuelgue; log tamaño 109/110 336720; state.toml CFD4F8CA.

- Toma P1 `f3-relocated-shorty-20261121a` (Shorty P1 vs Heat, paquete reubicado 107->LBA229086/108->229234): manifest accepted=true, harness exit0, resultado y selector presentes, restauración de ajustes/150 saves y state.toml verificada; plan de mods aplicado. Shorty íntegro en gameplay (review-sheet). Límite: el trace solo muestra índice de casilla (req106->anim71), no demuestra por sí solo el contenido copiado slot0<-74; falta comparación visual del movimiento. Run `_work/versus-runs/20261121T193536677563Z-f3-relocated-shorty-20261121a-vs`.
- Toma P2 `f3-relocated-shorty-p2-20261121a` (Heat P1 vs Shorty P2): manifest accepted=true, harness/finalize exit0, restauración verificada; trace P2 ch5 req106 desde f005547; Shorty íntegro en gameplay. Mismo límite: falta comparación visual del contenido copiado y conformidad del owner. Run `_work/versus-runs/20261121T194243952827Z-f3-relocated-shorty-p2-20261121a-vs`.

- Comparación visual Shorty (2026-11-21): montaje _work/move-viewer/f3/shorty-compare2.png (arriba referencia sin paquete gf6500..11500 paso1000; abajo reubicada P1 +125). En gf6500/6625 la referencia muestra la espera nativa y la reubicada otra pose (brazo alzado), coherente con slot0<-74; resto: Shorty íntegro, sin corrupción. Desfase de cámara/ritmo entre tomas; no es comparación fotograma exacto. Pendiente conformidad del owner.

## F3 reubicación BAG1 — 2026-11-21
- Plugin bag1-content: `b1v_apply_entry` guarda el offset BAG2 real (`b1v_bag2_off`) si la tabla apunta a un offset reubicado por un mod disc_user; restaura BAG2 a ese offset. Exe 35266C386CAB desplegado en exp-8mb (backup `BAG2JP.exe.bak-f3-pre-bag1reloc`).
- Calibración versus recaptada (probe f3-probe-35266c, 8 aristas revisadas, aceptada).
- Toma `f3-bag1reloc-strike-20261121c` accepted=true, restauración verificada: paquete strike-relocated-individual2, P1 Strike BAG1 (log: entry 109 -> BAG1 JP), P2 Strike BAG2 con entrada 110 reubicada (sin reescritura). Gameplay con ambos modelos íntegros, fin de canción y vuelta al selector (review-sheet/returned-selector).
- Visor: `selector_policy.exe_follows_relocation` desbloquea la reubicación de entradas BAG1 solo si el exe instalado está en `RELOCATION_AWARE_SHA256`; con un exe desconocido se mantiene el bloqueo. 87 tests OK.
- No probado: volver BAG1->BAG2 en la misma sesión con entrada reubicada; fever duet; otros personajes BAG1.


## F3 empaquetado .exe (2026-11-21)
- PyInstaller 6.22.3 instalado con permiso del owner. `py -3.13 -m PyInstaller --noconfirm --onedir --windowed --name MoveViewer --paths . --distpath _work/move-viewer/dist --workpath _work/move-viewer/pyi-build --specpath _work/move-viewer tools/move_viewer/app.py`. El .exe busca la raíz del checkout (config/project.toml) sobre su ubicación. Smoke del .exe: 18 personajes; 87 pruebas OK; commit 9968339. Sin aceptación visual de la UI empaquetada.
- Copia entre esqueletos: plan pendiente de aprobación en plans/pending/move-viewer-retarget.md.

## Retarget Heat BAG1->BAG2: validación grabada (2026-11-21)
- Archivado bag2jp.test.bag1-heat-model en _work/move-viewer/archived-pkgs/installed (bloques retirados de state.toml y .bak-20261119-moveassign; originales *.bak-pre-heat-archive). Paquete bag2jp.test.move-assign-heat-from-heat-variante-bag1 (95/96, slot0<-0 variante BAG1 retargetada).
- Tomas aceptadas (manifest accepted=true, restauración verificada, 150 saves): rt-heat-p1-20261121a (Heat P1 vs Strike) y rt-heat-p2-20261121a (Strike vs Heat P2). Heat íntegro en partida y vuelta al selector en ambas. Falta: comprobación fotograma a fotograma del movimiento copiado y conformidad del owner. Siguiente: Bi-O (41 vs 42 nodos).

## Retarget Bi-O (2026-11-21)
- slot_map acepta escritor de mapa BAG1 con `sb` directo; perfil `bi_o` identidad 19 pistas, escala raíz 26401/25942. Commit c5c1084; 90 tests OK. Comparación objetiva (_work/move-viewer/retarget/compare_bi_o.py): 1872 poses, diferencia máx. de rotación mundial 0.0°, ratio raíz mediana 1.0177 (esperado 1.0177).
- Paquete bag2jp.test.move-assign-bi-o-from-bi-o-variante-bag1 (entradas 89/90, slot0<-mov.0 BAG1). Paquete de prueba anterior move-assign-bi-o archivado en _work/move-viewer/archived-pkgs (no estaba en state.toml).
- Tomas aceptadas y restauración verificada: rt-bio-p1-20261121a (Bi-O vs Strike) y rt-bio-p2-20261121a (Strike vs Bi-O). Bi-O íntegro en el juego. Pendiente: revisión fotograma a fotograma del movimiento copiado y conformidad del owner.

## 2026-11-22: Sushi Boy gaps fixed (primitive kinds 0x30/0x31/0x33)
- Cause: Sushi node0 used undecoded kinds 0x30 x8, 0x31 x12 and nodes 5/7 kind 0x33 x5; those faces were dropped (cone detached from head).
- Layouts inferred from the raw Sushi records (`_work/move-viewer/visual-loading/probe_kinds.py`), not yet from the emitters: 0x30 = FT with direct RGB word (uv 8/A/C/E, slot 0x10 quad; slot 0xE tri); 0x31 = same layout as GT 0x2D; 0x33 = two-word flat like 0x2B.`model_codec.py` + `render_offline.py` (`Primitive.rgb`); tests 160 OK.
- Offline evidence: `_work/move-viewer/visual-loading/two-roots/sushi_boy-one.png` shows a closed cone, blue/white band and face. Pending: owner visual check in the live viewer; Goldfish cold review not yet run; per-slot UV offsets (+0xE/+0xF, FUN_800201B0) remain an unverified Heat factor.
- 2026-11-22 (cont.): all-character scan found 0x32 (Comet x36) and 0x38 (Strike x116, Pander x39); decoded from raw records (0x32 = 0x30 layout with colour indices; 0x38 = GT with per-vertex direct RGB, `Primitive.vertex_rgb`). Commit 6622ceb; 161 tests OK. All 18 characters now report no unsupported kinds.
- Visual validation in the real Qt viewer (`_work/move-viewer/visual-loading/grab_viewer*.py`, widget grab, no input injection): `live/sushi.png`, `live/heat.png`, `live/sheet4.png` (Strike, Comet, Pander, Sushi) show closed meshes.
- New, pre-existing finding: Comet's face/hair render cyan from untextured Gouraud 0x2E colour indices (removing 0x2E removes it; CLUT rows and 0x32 colour mode have no effect: `live/comet_*.png`). Not caused by this change; next diagnosis target. Semi-transparency is still not emulated.

- 2026-11-22: Goldfish findings applied: 7 tests added (0x30/0x38 tri, 0x38 quad colour order, 0x32, 0x33, 0x31 quad, triangles() colour precedence); suite 168 OK; commit f211774 (only the colour-precedence hunk of render_offline.py; render_scene remains uncommitted prior work). Next: diagnose Comet 0x2E colours, then confirm layouts in Ghidra.

- 2026-11-22 (phase close): Comet cyan face fixed: renderer lacked back-face culling; inner hair (cyan group 685-798, untextured 0x2E) drew over the face. render_offline now drops back faces (NCLIP-like, screen area >= 0), commit 5965197; test test_back_facing_triangle_is_culled lives in untracked test_scene_render.py (depends on uncommitted render_scene). Visual check: offline sheet of all 18 characters with the viewer's renderer, front view (_work/move-viewer/visual-loading/live/cull/offline_sheet.png): closed meshes, Comet face shows skin. Live Qt grab of all 18 in live/cull/*.png (layout differs per character; Capoeira/Chichi frames were still loading). Ghidra FUN_800220b8 (SLPM_862.19) confirms record sizes per (tri,quad) count pair 0xAC..0xEA: 0x2B 2/2, 0x2C 4/4, 0x2D 5/6, 0x2E 3/3, 0x2F 6/8, 0x30 4/5, 0x31 5/6, 0x32 4/5, 0x33 2/2, 0x34 2/2, 0x35 3/4, 0x36 2/2, 0x37 4/5, 0x38 6/8, 0x39 6/8 = PRIMITIVE_LAYOUT. Field offsets inside 0x30-0x38 remain inferred from data (consistent with strides). Remaining: face texture slightly dark (semi-transparency/lighting not emulated).
- Goldfish (5965197): OK; quad split keeps winding, degenerates still skipped. Open caveat: no Ghidra check yet whether some primitive kinds skip NCLIP (double-sided); 18-character sheet showed no missing faces.

### 2026-11-22 — 0x2F base layer (Heat chest/face)
- Cause: kind 0x2F packs a Gouraud layer (w1/w2) under the GT layer; the viewer dropped it, so transparent texels showed the back hair. Transparent texels now use the base colour (commit e16997a, 169 tests OK).
- Validated against the accepted in-game recording heat-ref-20261122a: chest logo and face now match (`_work/move-viewer/visual-loading/live/cull/heat_base.png`). Base-colour word order is inferred from 0x2E, not yet confirmed in Ghidra.
- Remaining: viewer lighting darker than the game (grey suit vs white); semi-transparency not emulated.

### 2026-11-22 — lighting matched to in-game Heat
- LIGHT_DIRECTION z flipped to +0.75 (front is +z; the back was lit) and AMBIENT 0.45 -> 0.7, tuned by eye against heat-ref-20261122a (commit b96d4e8). Still an approximation: GTE light matrices (0x80027DC4) unread.
- All 18 characters re-rendered front/back (`live/cull/fb_0..2.png`): no holes, no see-through patches. Only Heat has an in-game reference; the other 17 were checked by eye only. Open: Tsutomu thin yellow lines beside the body; semi-transparency not emulated.
### gf11800 follow-up blocked before capture (2026-11-22)

Run `viewer-companion-strike-11800-a` failed after 47.579s: PID37224 disappeared before recording started. Three configuration files and 150 saves were restored and verified. Evidence: `_work/versus-runs/20261122T223503857962Z-viewer-companion-strike-11800-a/result.json`. No recorder log exists; no recording acceptance claimed. Windows Application1000/1001 query over the preceding 20 minutes found no BAG2JP event; termination cause unknown. Next: diagnose process lifetime before another capture, not a blind retry. The static-reference candidate and 178-test/smoke evidence remain unchanged; arbitrary paired playback is not accepted.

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
### Native exit observation result (2026-11-22)

- Context-f completed167.650s with restoration verified; fresh missing edge visually confirms Pander. Reviewed54-edge same-runtime catalog accepted (digest3528fb4c6afe3ce14609bd7616a724eb3845fb70782b281a018de32a47c513a6). Resumed native companion reference capture `viewer-companion-strike-11810-a` using a tested SHA-guarded wrapper WITHOUT debugger attachment. This resumes the motion goal, not closure from static references; require accepted recording and verified native context before comparison.

- Latest context-d trial on guarded5169875a completed diagnostic observation without unexpected termination: selector timeout after307.980s, PID72484 still alive before cleanup, observed normal exit0 afterward; three configs/150 saves restored. Earlier0xFFFFFFFF origin remains unresolved, not demonstrated external termination. Context-e is now completing calibration from37 same-runtime observations; inspect and accept evidence before returning to companion-motion capture. Static references do not complete the motion-review goal.

Runtime correction: the older claim of41 same-runtime edges was false: debug-b actually used6139, not8ccd; the new seed extractor rejected merging them. Trialcontext-c used5169 and failed from a missing seed after shell quoting failed, not from unexplained process termination. It nevertheless gives a valid shutdown control: PID58848 exit0 at local NtTerminateProcess+20, RCX=-1/RDX=0 after harness cleanup. New scratch pre/post-launch SHA guards pass3 tests and current `viewer-companion-calibration-5169-context-d` collects read-only exit registers with an explicitly checked runtime. No installation required; paired-motion review remains the goal, not calibration itself.

Follow-up superseding the installation proposal: owned-process fixtures demonstrate that self-exit and external termination have identical old debug-event signatures. The existing observer can, however, read the exiting thread's registers with GetThreadContext (read-only): self fixture is at local NtTerminateProcess+20 with RCX=-1/RDX=0xFFFFFFFF, external fixture at local NtReadFile+20. Evidence `_work/move-viewer/exit-signatures-context-symbols.json`;3 observer tests pass1.478s. Remote-module identity and game mechanism are not yet established. Trial `viewer-companion-calibration-8ccd-context-c` now collects these registers; no installation needed for this next step. Original3–4 motion review for both pairs remains pending, not replaced by static references.

Instrumented selector trial `viewer-companion-calibration-8ccd-debug-b` failed after283.472s; restoration of3 configurations and150 saves verified. Native debug events show only the attach breakpoint and process exit `0xFFFFFFFF`, matching the pre-cleanup process status. No game exception was observed; deliberate exit versus external termination remains unresolved. Evidence `_work/viewer-companion-calibration-8ccd-debug-b-debug-events.jsonl`. The custom non-killing observer passes3 host tests, including native-handler forwarding and safe detach; these are diagnostic tests, not viewer acceptance. Only41 distinct same-runtime selector edges were acquired, so calibration is not accepted. Next proposed step: request permission to add Microsoft debugging tools for exit-call/caller-stack diagnosis; none installed, and no blind retry authorized by this result. Static companion candidate/178-test evidence remains unchanged; original goal is not complete.


### Native gf11810: accepted capture, rejected paired context (2026-11-22)
Run viewer-companion-strike-11810-a completed348.235s; three configuration files and150 saves restored/verified. Finalize ACCEPTED:1702 heartbeats,5 dropped,p99jitter16.4ms,76 stalls,process audio44100Hz,17737 pairs/0 dropped. PCM SHA18dd558432d9cc5ebc661ed0d26d2c59f149a5c553c3553599893110e76ccf9f. These capture gates are not motion-fidelity acceptance; stalls require retaining the visible limitations. RAM SHA7d6bd0760261d92bbb034c6f10bc1832b8eb00e22e8eaaa023fb466c30eaf78b: companion_flags[1,1], Capoeira second actor inactive; both primaries slot34 with draw_blend2048. Chichi comparison correctly rejected inactive updater. No additional paired movement counted. Neighbor frames extraction pending. Ghidra JP SLPM_862.19 SHAea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe, bounded reread80013144 confirms root transform/history interpolation for param5 below4096; final snapshot alone does not supply previous world history. No Ghidra modifications or runtime changes.


### Source-only individual motion review (2026-11-22)
Existing Qt AnimationView.show_source API: Capoeira slots54/55/56/66 and Chichi slots54/55/56/57, five samples per motion (40 primary samples). Results and individually captured widget PNGs: `_work/move-viewer/source-motion-review/results.json`; reduced `review-sheet.jpg` visually inspected. Both models recognizable, no obvious mesh gaps in the sampled instants. This is individual source preview, not joint placement, native temporal fidelity or complete animation acceptance. Normal selected-motion paired preview still refuses unknown placement.
Initial script prepared seven movements, then Chichi slot66 correctly refused preparation cache budget; exit1 retained in `_work/move-viewer/source-motion-review.log`. Resumed only unfinished fourth Chichi movement with slot57, preserving existing samples, exit0. Do not claim slot66 playback fixed or silently raise memory limits. Secondary-model source inspection is in progress using model002, shared native slot map/bank and verified companion_slot mapping; no guessed joint transform. No product code or installed runtime changed; prior178-test/smoke evidence unchanged, not newly rerun.


### Secondary source review and retained-history diagnosis (2026-11-22)
The existing source-only Qt path also rendered four secondary motions per character: Capoeira101/102/103/113; Sally101/102/103/104. Five samples each, 40 secondary plus40 primary images. `_work/move-viewer/source-motion-review-secondary/results.json` and `review-sheet.jpg` inspected: actors recognizable without obvious mesh gaps in these samples. This completes individual-source inspection, not the normal paired playback criterion or whole-animation/native temporal fidelity. No normal UI placement guard was relaxed.
New bounded Ghidra reads: FUN80013144 and FUN8002bc38, JP SLPM_862.19 SHAea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe. IMPORTANT clarification: draw blend1546 applies not only to the world root (13144), but ALSO to all30 local matrices against actor+3ec in2bc38, lines104–106. The prior root-only explanation was incomplete. Captured-root alignment alone leaves RMS4.91/5.73, max31.96/31.49 world units; image `capoeira-root-supplied-12440.png` visually reviewed, not accepted as fidelity.
RAM12440 SHA4b11c64b4485ec7a2b6ae539653fd0a12c2ace5594a632d5024b39fe13ba4a3c: retained-history control `_work/move-viewer/history-blend-12440.json` reduces primary slot66 local matrix error0.084322 to0.003089 using draw weight3328 and captured previous matrices. Secondary slot113 error0.080239 only drops to0.060184: its19 active previous matrices already equal current matrices, so missing pre-draw history cannot be inferred from that buffer. This does not justify inventing a frame offset: a tested offset grid improved fits differently for the two actors (`frame-context-12440.json`), not a universal correction.
Next: inspect the native cache/history lifecycle and obtain a bounded explicit pre-draw context for any further history-dependent snapshot support. Do not enable arbitrary paired playback or repeat game captures without that concrete capture seam. Existing178-test packaged candidate remains unchanged; new work is ignored diagnostic scripts and documentation only. A primitive inventory probe first used nonexistent `uv`, failed AttributeError, then corrected to `uvs`: Capoeira textured primitives kind31 all have semi-transparency0; no unverified transparency patch applied.

## Auditoría completa del visor (2026-11-23)
Script: `_work/move-viewer/audit/audit_all.py` (+ `motion_sheet.py`); resultados `audit.json`, `rest_sheet.png`, `motion_sheet.png`. Solo host/offline; sin referencia del juego salvo Heat.
- 18 personajes × 4 variantes = 72 modelos cargan; UV, slot de textura y fila CLUT dentro de rango en todos; 0 primitivas con índice de vértice fuera de rango; reposo y WAIT/40 visualmente coherentes.
- **Comet B (b_p1/b_p2): 154 primitivas 0x35 sin decodificar** (no se dibujan). Corrige la afirmación previa "ningún personaje tiene kinds no soportados" (solo cierta para la variante A).
- Movimientos: 101–118 por banco; 1–6 entradas por personaje son stubs vacíos de 4 bytes (`00000000`) del juego original (p. ej. 1 y 97); `decode_motion` lanza excepción con ellas. Ninguna explosión de pose (extensión >2,5× reposo) en 5 fotogramas por movimiento.
- Tsutomu motion 96: el slot map usa pistas 15 y 18 que el movimiento no trae (quedan en reposo); sin verificar contra el juego.
- Todos los modelos tienen 3 raíces; el visor solo dibuja la raíz 0. Las raíces 1–2 (1–7 nodos con malla por personaje) nunca se muestran; función sin identificar (hipótesis: accesorios/manos alternativas).
- Semitransparencia sin emular: Sushi Boy 202, Hiro 117, Comet A 69, Strike 47, Kitty 42, Comet B 18, Chichi 7 primitivas.
- Next: plan `plans/pending/move-viewer-audit-2026-11-23.md` (borrador, pendiente de aprobación).

### Revisión visual detallada (2026-11-23)
Hojas: `_work/move-viewer/audit/visual/<char>.png` (`visual_review.py`). Las 18 se revisaron a mano.
- Correctos (geometría, texturas, accesorios): Bi-O, Capoeira, Chichi (sin el acompañante, ya conocido), Columbo, Comet A, Hiro, Hustle Kong, Kelly, Kitty N, McLoad, Michael Doi, Robo-Z Gold, Shorty, Strike, Sushi Boy.
- Comet B: piernas totalmente negras y planas; probablemente faltan las prims 0x35 sin decodificar.
- Heat A: en la espalda aparece un parche hexagonal naranja entre los hombros; hay que compararlo con el juego.
- Pander: un solo pie tiene calcetín y zapato y la otra pierna termina en negro. Puede ser asimetría de diseño o malla de las raíces 1-2 sin dibujar; hay que confirmarlo.
- Tsutomu: hay barras amarillas finas (¿regla o lápiz de la mochila?) que aparecen separadas del cuerpo, cerca de los pies o del hombro en m40/m80. Corresponde a las "líneas amarillas" ya conocidas.
- En general, las espaldas quedan muy oscuras en todos los personajes porque la luz es solo frontal y la ambiental es baja. Depende de leer la luz GTE (0x80027DC4).

### Validación en el visor ejecutable (2026-11-23)
Se abrió `MoveViewer` real (`_work/move-viewer/audit/grab_live.py`, capturas `audit/live/NN_k.png`, hojas `crop0-2.png`), con 18 personajes x Solo4/Attack/Miss/Down.
- 16 personajes se dibujan y coinciden con el render offline (geometría, texturas, accesorios). Se ve lo mismo en Pander (una pierna sin zapato), en Comet y en las espaldas.
- **Capoeira y Chichi&Sally no muestran nada en el visor**: aparece "scene unavailable: selected motion has no verified joint placement". Es el cierre de seguridad de los personajes con acompañante, que la revisión offline no detectaba. Hoy esos dos personajes no se pueden ver en el visor.
- No se probaron variantes B/P2, cámara, controles ni rendimiento.

## B2-B3 (2026-11-23)
- B1: kind 0x35 decoded as G3/G4 colour indices + trailing mode word (always 1 in Comet B, inferred from data; emitter not located: the draw region after 0x80022F40 is undefined in Ghidra). Commit 7107f59; audit 72/72 green; Comet B legs render (black stockings, opaque until C2).
- B2: 0x34/0x36/0x37/0x39 unused by shipped models; test_unsupported_kinds_fail_closed (commit 4b4dfe4).
- B3 (data, offline render `_work/move-viewer/audit/roots/*.png`): root 1 holds swap-in parts, not missing geometry: Heat 4 meshes (67/70 prims, alternate hands), Comet 6 (hands + 2 larger parts), Pander 1 (103 prims, arm with yellow stick). Alone they render as spikes because their imported vertices come from root 0. Root 2 is a 14-node skeleton without meshes. Drawing roots 1-2 always is wrong; the swap seam is not yet read in Ghidra.
- B4 reformulated: Pander's single sock and Heat A's orange back patch (likely hair seen from behind) are NOT explained by roots 1-2; they need the in-game reference (phase E).
- D1 (2026-11-23, Ghidra MCP SLPM_862.19): pre-draw history seam located. FUN_8002c404 (per-actor update/draw, caller 0x8002d824) draws first (0x8002cb9c jal 0x8008f64c with actor+0x14c4, sets 0x8008f88c=actor+0x155c; or FUN_8002c13c), then at 0x8002cbc8-0x8002cbdc: `if (DAT_8005d3e4 == 0) FUN_80013780(actor+0x2C, actor+0x3EC)` copies the 30 current 0x20-byte matrices (those whose word +0x14 != 0x80000000, via FUN_8001f1d4) into the previous-frame buffer; then sets actor+0x1546 if actor[3]==0. FUN_8002bc38 (caller FUN_8002c060 at 0x8002c078) does the same copy at 0x8002bd78 into actor+0xD14 after FUN_800128b4/FUN_80012b9c. Consequence: any end-of-frame RAM snapshot has +0x3EC == +0x2C for the copied matrices, which explains the secondary slot113 result. A valid history capture must read actor+0x3EC (30*0x20 bytes) and actor+0x1546 at entry of FUN_8002c404 (or any point before 0x8002cbd8) in the same frame. Implementing that hook is runtime work (D2).
