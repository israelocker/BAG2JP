# Goldfish — historial de revisiones

## 2026-11-30 — Frida Phase5 selector, independent cold seat
- OpenCode GPT-6.1 Sol; actual selector include/header/native-test diff and raw tests/compatibility consumers; HEAD e7157a2 dirty. Exact hashes/evidence: `_work/frida/phase5/selector-review.md`.
- CON HALLAZGOS: unchanged STG1 capability does not distinguish new positional semantics; legacy expanded-state recognition/restore migration missing. Proposed minimal fixes only, no source changes. No blanket settings migration warranted. Safe fresh offline experimental build/test with backups, no legacy-state/online compatibility claim.
- Independently reran9tests OK6.986s and native-word/MIPS trial PASS; preflight0.320s. Ghidra MCP confirmed JP binary ea5a1668 and chr2 entry199 via80055360/16. Useful bounded verification, no measured savings/review time. No game/build/deploy/commit; ending excluded. Lead consolidates seats and canonical topic record.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

## 2026-11-22 — revisión de referencia estática de compañero (r1 y r2)

- Revisores: ses_dfdf67027ffelHmziWekGEWsBQ → `_work/goldfish/companion-reference-r1.md`; ses_dfdf67026ffeZNmUERuKiSHRva → `_work/goldfish/companion-reference-r2.md`. Ambos: `CON HALLAZGOS`, ninguno bloqueante para referencia estática no desplegada.
- r1 hallazgos corregidos: digest case-insensitive sobre todos los archivos de `model_a_p1`/`pack_a_p1` (sufijo/caja), re-verificación post-`load_scene` (TOCTOU), docstring declara exclusiones (variantes, `003.bin`, `.png/.json/.sedt`, código), `show_scene` con placements exige `reference_matches`, `_start_motion` rechaza `frames==0` y para el timer.
- r2 hallazgos corregidos: `show_banks` fallo parcial limpia ambos paneles, señal `static_reference_shown` invalida el reloj compartido al pulsar el botón de referencia, `RENDER_ERRORS` incluye `TypeError`/`struct.error`/`FloatingPointError`, pruebas sin falsa confianza (digest ligado al árbol, mutación de `.bin`/`.dbi`, reloj compartido con frames reales, fallo parcial de comparación, etiqueta 'static reference').
- Suite final: `py -3.13 -m unittest discover -s tools/move_viewer/tests` = 143 tests OK (~4.6 s).
- Empaquetado: PyInstaller 6.22.3 desde `_work/move-viewer/MoveViewer.spec`, `MoveViewer.exe` 1.78 MB, SHA256 `ceafbedea69351bf1874a5b0fa454a5c5f48ba4b087bc8244a97cf55cd5c4414`, salida en `_work/move-viewer/dist/MoveViewer/`. `companion_reference.py` es import estático, sin `hiddenimports`.
- No se toca `BAG2JP-win`, no se publica, no se borra, no se activa F4. Reproducción arbitraria de movimientos de compañero sigue fail-closed.
- Tiempo/manual: rework de UI y tests aproximadamente una sesión; no se midió por separado.

## 2026-11-22 — revisión Goldfish del hook pre-draw (at_pre_draw en 0x8002C404)

- Espec: _work/goldfish/spec-viewer-pre-draw-hook.md
- Revisores: ses_dfa46822affe4nRNdOMPof32f9 (r1), ses_dfa46821fffeOhEO9lxPiMjPWI (r2), ses_dfa46821dffePDArUtg10nMySe (r3). Todos: `SIN HALLAZGOS BLOQUEANTES`.
- Hallazgos (ninguno bloqueante):
  * r1: registro correcto (0x8002C404 / 0x27BDFF68), observe-only, aritmética de 480 words correcta, s_trace_frame actualizado tras ++frame, no hay riesgos de corrupción/fuga/bloqueo para un frame. Consideración menor: append repetido por múltiples actores en el mismo frame es aceptable para diagnóstico.
  * r2: contrato PSXModInstructionCallback correcto, fopen/fclose seguro sin fuga, aritmética de offsets correcta, múltiples registros por frame aceptables y deseables, orden de registro en constructor irrelevante, game.toml consistente con mod_instruction_sites.
  * r3: hook en prologue correcto antes de FUN_80013780, ruta SDL_GetBasePath consistente con el resto del plugin, múltiples disparos por frame aceptables, mod_instruction_sites consistente, 480 words leídos sin riesgo para un frame.
- Veredicto global: SIN HALLAZGOS BLOQUEANTES. El cambio cumple el spec.
- Línea fija incluida por todos los revisores: "Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue."
- Siguiente: deploy a exp-8mb (exe SHA cambia de 5169875a…, requiere recalibración), captura guardada con --ram-dump-frame N --ram-dump-size 8mb, comparar prehistory con history-blend, actualizar notas y current-state.


## 2026-11-28 — revisión Goldfish del port 1:1 del humo de Gas-O (`gaso-smoke16`)
- Espec: `_work/goldfish/spec-gaso-smoke16.md`
- Archivos revisados (hashes): `mods-src/bag2jp.feature.bag1-content/bag2jp_gaso_smoke_tim.h` (`d4738e43d03c`), `mods-src/bag2jp.feature.bag1-content/bag2jp_gaso_tank.h` (`df9d8aaed137`, actualizado tras triaje a `8100cc76ca2d`).
- Revisores en frío (read-only): `d6691792-5d3b-4c41-883d-e3d6c8d46e0b` (r1, `CON HALLAZGOS`), `642d12dc-894f-4033-81a5-7d32edcd14e4` (r2, `CON HALLAZGOS`).
- Triaje y resultado:
  - **7 hallazgos confirmados y aplicados:** (1) wraparound `uint32_t` en `b8_mtx + 0x20u`, (2) overflow `int32_t` en `n2` + riesgo de bucle infinito en `strike_isqrt`, (3) restauración `DR_TPAGE(GASO_MODE_AVERAGE)` por partícula evitando fuga `ABR=1`, (4) clipping `sx/sy` y cota `hw/hh <= 255` (límites PSX 11-bit/1023×511), (5) pausa/`dt` en `WIN3` `win_cooldown` y reset `trig_indiv` si `anim_frame < 47`, (6) guarda wrap UV 8-bit y TPF 4bpp, (7) amortiguado/liberación multi-paso con `dt > 2`.
  - **1 hallazgo refutado:** sospecha de signo vertical `base_dy = -4096` (r2), refutada con `ram_smoke.bin` (`+Y = ARRIBA`) y comparativa visual 1:1 con BAG1 nativo.
- Re-verificación: `_work/gaso/smoke/smoke_host_test.c` PASS (`ALL 4 GOLDFISH + LIFECYCLE TESTS PASSED!`), build `5c294bff...` PASS, grabación aceptada `gaso-smoke16-accepted` (`manifest.json` `"accepted": true`).
- Veredicto global: `CON HALLAZGOS` (todos los confirmados corregidos y re-verificados).
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

- 2026-11-29 frida-phase5-host: 1 revisor en frío local (local_llm qwen3.8:27b, max_tokens 1500; sin herramienta de subagentes), spec _work/goldfish/spec-frida-phase5-host.md, crudo _work/goldfish/frida-phase5-host-verdict.json. Respuesta cortada en Q3 (parcial). CON HALLAZGOS: 1 límite confirmado, 1 refutado. 56 s. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

## 20261130-goldfish-frida-host-001 — revisión completa independiente
- Tipo: uso real; corrección del registro anterior: respuesta truncada = REVISIÓN NO UTILIZABLE, no voto completo.
- Entorno: subagente OpenCode GPT-6.1 Sol; spec `_work/goldfish/spec-frida-phase5-host.md`, diff real y coherencia adicional solicitada. HEAD e7157a2 sucio; SHA256 de entradas en `_work/frida/phase5/cold-review-evidence/inputs.json`.
- Resultado: CON HALLAZGOS. P1 confirmado: identidad exige 80092b9c original que configure_dance modifica; fin de película deja update retenido. Harness copiado, WSL gcc C11 compila exit0; assertion de liberación falla chr0/1/2/9 exit134. P2: estático no prueba dataflow/contrato0..2.
- Evidencia y contraste: `_work/frida/phase5/cold-review.md`, `cold-review-evidence/completion.{c,json}`; suite de seis módulos de host-steps:16 OK/20.425s. `py -3.13 _work/frida/phase5/host/check_coherence.py D:/Dev/Recomp/BAG2JP _work/frida/phase5/host/stage-199.dfs`: fuente/exp coherentes, copias build obsoletas. Preflight20261130T040142982402Z passed.
- Dictamen: útil / buenos resultados para defecto reproducido en host; sin aceptación visual. Un asiento completo; lead consolida los2–3 y registro canónico. Sin source/plan/current-state/juego/deploy/commit. Patch inicial rechazado por cabecera ausente, sin cambios; corregido.
- Medición: suite20.425s; preparación/revisión/retrabajo/referencia y ahorro no medidos. FFmpeg/grabador omitidos por alcance sin media/juego; modelos locales innecesarios.
- Siguiente: implementador corrige identidad y agrega regresión de fin de película/cambio de módulo antes del cierre host.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

## 20261130-goldfish-ending-guard-review-001 — 2026-11-30 UTC
- Tipo: uso real, un asiento frío independiente OpenCode GPT-6.1 Sol. Encargo: revisar corrección de identidad post-película, guardas/restauración y RED; sin source/build/deploy/juego. Procedimiento: notes/goldfish-review.md; entradas cold-review.md, ending-guard-fix.md, diff C real y test completo no rastreado.
- Entradas: HEAD e7157a2 sucio. C SHA256 353db2efc444a27e8bc736e47b89649af4f71bfb08e7ef04b03e46b7041eeb3d; test ec783540ee5af38edeee85b8e1ac86e1f0c290712e0bb40db0734f896cc785cc. Copias/hashes adicionales y comandos exactos en `_work/frida/phase5/ending-guard-review-evidence/results.json`.
- Resultado: SIN HALLAZGOS BLOQUEANTES para arreglo host. Suite `py -3.13 -B -m unittest tools.test.test_frida_ending_guards tools.test.test_bag1_endings tools.test.test_ending_winner_routing`:7 OK/24.895s/sin skips. RED histórico recompilado:4 assertions exit134; suplemento journal completo/original alterado/restauración condicional:16/16 PASS. Fuentes sin cambios según SHA. Diff-check C/test exit0; preflight passed0.308s, ending no staged/build desfasado.
- Evidencia/contraste: `_work/frida/phase5/ending-guard-review.md`, evidencia adyacente `check.py`, `historical-red.c`, `extra-restoration.c`, `results.json`. C real extraído, gcc WSL C11 -Wall -Werror; RAM/película sintéticas, no juego. El RED histórico no certifica retrospectivamente ocho casos/lados.
- Dictamen: útil / buenos resultados para verificar corrección y detectar límites de cobertura. No aceptación ni permiso de despliegue. Un asiento; consolidación y registro canónico corresponden al lead. Restauración por igualdad conserva limitación previa ante coincidencia accidental de otro overlay.
- Medición: suite24.895s; preflight0.308s. Preparación/revisión/suplemento/retrabajo/referencia y ahorro no medidos. FFmpeg/grabador omitidos por alcance sin media/juego; modelo local innecesario para revisión pequeña.
- Decisión/siguiente: lead consolida revisión y continúa staging/build/validación grabada autorizada; no declarar juego corregido desde host.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

## 20261130-goldfish-frida-thumbnail-001 — 2026-11-30 UTC
- Tipo: uso real; asiento frío independiente OpenCode GPT-6.1 Sol. No se cuenta la auto-revisión del autor como independiente. Spec: encargo del lead y `_work/frida/phase5/thumbnail-fix.md`; alcance generador compartido, test enfocado, host_inputs test y PNG canónico; ending/fresh-validation excluidos.
- Entradas: HEAD e7157a2963e3a43e5d5e70cd968d93f98545c42a sucio; hashes exactos de fuentes/PNG/fixtures y baseline HEAD en `_work/frida/phase5/thumbnail-review.md`. Generador bbd9baffa1318bf0ed2fb96e939a2355e7ec83f610426fa6ffbfa5f545ca52c1; test fba181b33662fb309eca303c999decf48275ac79a832d156cc82e10a0d1a9a0e; PNG a99ff68ce5d924b9a133717b860683603ebac41f077995466d9d68de3d633202.
- Comandos/resultado: `py -3.13 -B -m unittest -v tools.test.test_stage_previews tools.test.test_bag1import_host_inputs`:11 PASS/1.884s, sin skips. Extracción directa decode/parse/slice confirmó USA24/257536 y JP21/173448,10400bytes/mismo TIM; PNG RGB186x60. Ejecución independiente de generador HEAD en Temp confirmó los4hashes legacy. `git diff --check -- tools/bag1import/build_stage_previews.py tools/test/test_stage_previews.py` exit0. Preflight tag frida-thumbnail-cold-review passed0.318s, metrics20261130T051820220040Z. Advertencia Pillow heredada, no fallo.
- MCP: `tools.ghidra.get_program_info()` confirmó SLPM_862.19 PSX LE32/main BAG2 JP SHAea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe; `tools.ghidra.list_strings({filter:'ST_SEL',limit:10})` 0resultados. Inconcluso para identidad BAG1: no confundir exe BAG2 con tabla BAG1. Registro agrupado en este log por propiedad de archivos del encargo; no se modificó log Ghidra compartido.
- Dictamen: útil / buenos resultados en seam host; SIN HALLAZGOS BLOQUEANTES. FYI consumidores nuevos faltan en diccionario; nit anotaciones/docstrings de métodos de test. Identidad nativa Frida sigue límite residual explícito y bloquea únicamente cualquier afirmación que la dé por probada. Un asiento no certifica solo el procedimiento2–3; lead consolida y actualiza nota canónica.
- Medición: tests1.884s, preflight0.318s; revisión/preparación/retrabajo/MCP/referencia y ahorro no medidos. Sin GPU/modelos locales por protección ending; FFmpeg/recorder/funcmatch no aplican al alcance. Sin cambios source/asset/install/juego/build/deploy/commit.
- Decisión/siguiente: integrar revisión host con límite de identidad; demostrar asociación BAG1 separadamente antes de atribuir identidad nativa confirmada.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

## 20261201-goldfish-forced-hd-001
- Propósito/entradas: revisión fría de identidad HD forzada por lado, spec `_work/goldfish/spec-frida-forced-portrait.md`, parche `patches/psxrecomp-hd-identity-override.patch` y selector; exe JP final `094D936385CEE09492921EBA3464ADB456659B8C8E6FBD7E6E8B4ED8B217400A`.
- Dos asientos `claude-agent/sonnet`, sesiones `ses_dd0df5fe9ffeNzM8E6UyEhEMK1` y `ses_dd0df5fe3ffemE93SbOIxvh2wN`: ambos fallaron por cuota de cinco horas (reset comunicado 2026-12-01T05:40Z), cero revisiones utilizables. No se reintentaron sin cambiar entradas. Dictamen íntegro `_work/goldfish/frida-forced-portrait-verdict.json`.
- Fallback declarado: auto-revisión del lead, sin defecto concreto detectado; no aprobación independiente. Se contrastaron guardas por fuente/localización, caché normal inmutable, identidad estable y lifecycle. Deduplicación/ambigüedad sin aserción específica de fixture. Verificación independiente de código/revisor no disponible; pruebas reales del matcher, 26 regresiones y ambas parejas UI grabadas/revisadas sí están registradas en el plan Frida.
- Resultado: revisión independiente bloqueada por cuota; tiempo total y ahorro manual desconocidos. Conservar este límite al entregar, no convertir la validación UI en aprobación Goldfish.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
