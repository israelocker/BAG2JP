---
status: draft_pending_owner_review
character: frida
target_character: comet (id=2)
profile: tools/bag1import/profiles/frida.json
created: "2026-11-25"
template_role: "Plantilla reutilizable de importación BAG1 -> BAG2JP asistida por el visor externo"
---

# Plan de trabajo: Importación de Frida (BAG1 → Comet / BAG2JP)

> **Uso como plantilla:** Cada fase separa **datos del perfil** (`tools/bag1import/profiles/<char>.json`) de **herramientas compartidas** (`tools/bag1import/**` y `tools/move_viewer/**`). Para importar otro personaje BAG1, se clona únicamente la estructura de fases y el perfil de datos, sin duplicar scripts de conversión.

---

## Fase 0 — Inventario, Ghidra y Perfil (Completada para Frida)
- **Objetivo:** Verificar archivos reales en ambos discos (USA `_work/bag1_disc_full` y JP `_work/bag1jp_disc_full`), comparar miembro a miembro, identificar IDs/entradas DFS del personaje destino en `SLPM_862.19` (Ghidra MCP) y crear el perfil JSON.
- **Estado Frida:**
  - Perfil creado: `tools/bag1import/profiles/frida.json` (`target_character_id = 2`, Comet).
  - Entradas DFS verificadas en Ghidra (`0x80055180/258/360`): `packs_a [57, 58]`, `packs_b [129, 130]`, `models_a [93, 94]`, `models_b [165, 166]`, `stage 199`.
  - Diferencias USA vs JP medidas: banco de animaciones (`001.bin`, 84 animaciones) **idéntico**; modelo (`000.bin`, 42 nodos) difiere en 508 bytes; packs difieren en miembros `1..5` (DBI + TIMs regionales).
- **Aceptación:** Perfil válido, conversión `model_bag1_to_bag2.py` con 0 bytes sobrantes y `model_codec.parse_model` sin errores.

---

## Fase 1 — Texturas (TIM), Esqueleto y Validación Visual en el Visor (Completada 2026-11-25)
- **Contrato TIM verificado:** los packs `P_FRIEA1/3.DFS` traen `m4` y `m5` como las dos texturas corporales `256×256` (4 bpp) usadas en los slots `0` y `1` del modelo (`m0..m2` son retratos/HUD/VS).
- **4 variantes convertidas y validadas visualmente (`A_USA`, `A_JP`, `B_USA`, `B_JP`):** hoja [`_work/character_import/frida/frida_phase1_sheet.png`](file:///d:/Dev/Recomp/BAG2JP/_work/character_import/frida/frida_phase1_sheet.png) y contrato [`phase1_contract.json`](file:///d:/Dev/Recomp/BAG2JP/_work/character_import/frida/phase1_contract.json). Hallazgo regional verificado: en **Traje B**, JP tiene el **cabello negro** frente al **cabello azul** de USA; 0 artefactos de UV o transparencia en las 4 variantes.
- **Esqueleto:** Frida (`42` nodos, raíces `[0, 21, 26]`) y Comet (`41` nodos, raíces `[0, 21, 27]`) comparten exactamente el mismo esqueleto corporal primario de **21 nodos (`0..20`)**.

---

## Fase 2 — Contrato Semántico y Remapeo de Animaciones (Completada 2026-11-25)
- **Inventario del banco BAG1:** `001.bin` de Frida contiene **84 animaciones** (84/84 con datos, 0 vacías).
- **Contrato semántico generado:** [`tools/bag1import/contracts/frida-animation-contract.json`](file:///d:/Dev/Recomp/BAG2JP/tools/bag1import/contracts/frida-animation-contract.json) — **66/101** slots de Comet mapeados directamente vía `reqmap.py` + `bag1-usa-bag2jp.roles.json`; los 35 slots sin equivalente directo quedan como stubs vacíos de 4 bytes (fail-closed, sin inventar movimientos).
- **Banco remapeado y validado visualmente:** [`_work/character_import/frida/001_remapped.bin`](file:///d:/Dev/Recomp/BAG2JP/_work/character_import/frida/001_remapped.bin) (`205.884 B`, 101 entradas) y hoja de 6 poses animadas [`frida_phase2_poses.png`](file:///d:/Dev/Recomp/BAG2JP/_work/character_import/frida/frida_phase2_poses.png) (slots `0, 6, 50, 54, 74, 94`: coherencia anatómica y texturas al 100 %, 0 artefactos).
- **Integración en el visor externo:** añadida `2 FRIDA` a la sección **BAG1** de [`tools/move_viewer/app.py`](file:///d:/Dev/Recomp/BAG2JP/tools/move_viewer/app.py) (`test_app` 3/3 PASS, `--smoke` OK), incluyendo sus `INDIVIDUAL1/2` (`slot 62`, 240f) y sus `FEVER1/2` reales de BAG1 (`slots 82/83`, `choreography_a_000.bin`).
- **Lecciones aprendidas (reglas obligatorias para próximas importaciones en Fase 1–2):**
  1. **Derivar el `slot_map` nativo del DBI BAG1 desde el inicio:** nunca asumir identidad (`list(range(N))`). Desensamblar el init de `P_*A1.DFS` miembro 3 (escrituras `sb` a `$a0 + 0x36b4` en BAG1) para obtener el mapa exacto nodo→pista (en Frida: nodos `13, 14` = `255`, `15..20` → `13..18`).
  2. **Filtrar solo TIMs corporales (`m4, m5`) al previsualizar:** en packs BAG1, `m0..m2` son retrato VS, nombre HUD y texto VS; solo `m4` y `m5` (`256×256`, 4 bpp) son texturas del modelo.
  3. **Formato exacto de `001_remapped.bin`:** cada entrada es `[u32 len(body)][body]` (sin `+4`), stub vacío = `[u32 4][4 bytes cero]`, terminador final `[u32 0]`.
  4. **Cruzar `bag1-usa-bag2jp.roles.json` ANTES de asignar adaptaciones por duración:** en BAG1, `req 105 = INDIVIDUAL` (slot `62`) corresponde a `INDIVIDUAL1/2` (BAG2 slots `72/73`), mientras que `req 160/161 = FEVER1/2` (slots `82/83`) van al banco `choreography_a` (BAG2 `101/102`), no a `INDIVIDUAL`.
  5. **Validar visualmente en el visor externo antes de Fase 3:** detecta en segundos errores de TIM, `slot_map`, slots sin enlazar y roles cruzados sin compilar ni abrir el juego.

---

## Fase 3 — Packs DFS, DBI, Audio/Voz, HUD y Payload Regional
- **Objetivo:** Construir los 8 contenedores DFS de Frida (`pack_a/b_p1/p2`, `model_a/b_p1/p2`) para USA y JP (reutilizando bytes idénticos sin duplicar payload) e integrarlos en `bag1_alt.bin`.
- **Tareas:**
  1. Adaptar el DBI de Frida para Comet (`id=2`) verificando en Ghidra las palabras originales y ganchos por personaje de Comet (sin copiar parches de Heat/Gas-O por analogía).
  2. Preparar banco de voz / anunciador (respetando límite de memoria SPU y añadiendo llamadas de nombre de Frida) y etiqueta de nombre en HUD (`FRIDA`, usando fuente nativa BAG2 como en Gas-O).
  3. Empaquetar en `bag1_alt.bin` verificando capacidad `DUMMY` en bytes y `check_payload_manifest.py`.
  4. Cablear el selector BAG1/BAG2 para Comet/Frida y las opciones regionales USA/JP existentes (sin crear un selector nuevo).
- **Aceptación:** Tests de host + `check_payload_manifest.py` + revisión fría **Goldfish** sobre todo código/payload modificable.

### Evidencia del candidato — 2026-11-28
- 9 DFS por región (8 del personaje + Fever solo, entrada 21). DBI de Comet adaptado con guardas de hash/palabras y cotejado con los cuatro prototipos MIPS. El DBI nativo JP de Frida no se verificó; las dos variantes usan el mismo DBI adaptado de Comet.
- Comet sigue por defecto. El selector existente ofrece la alternativa BAG1; el HUD exige que el hook haya registrado la lectura del pack alternativo. Pruebas de host de assets, HUD y enrutado: **19 OK** (`py -3.13 -B -m unittest tools.test.test_frida_routing tools.test.test_gaso_hud_runtime tools.test.test_frida_assets`). Compilación Windows del candidato: **passed** (`_work/frida/phase3/build-append.log`, 38,28 s).
- `bag1_alt.bin`: **12.613.632 / 27.648.000 bytes** de DUMMY. Verificados offset y ambos SHA del manifiesto contra el payload y el disco; los 10.004.480 bytes del prefijo y las 30 filas previas, incluidos todos sus offsets, permanecen intactos. Las 18 variantes nuevas coinciden con los DFS. Índice de 39 filas, tag `6635FB37`. Informe: `_work/frida/phase3/t4/append/out/alt_report.json`; comprobación y verificador: `_work/frida/phase3/append-verify.log`.
- Sin despliegue ni validación en partida. La F del HUD deriva de una E nativa; quedan por confirmar en partida su aspecto, las llamadas de nombre, escala, comportamiento regional y CAUGHT. Fever dúo (39) no se importa en este candidato.

### Goldfish — 2026-11-28
- Dos revisiones útiles, **CON HALLAZGOS** sobre el candidato `840772E3` (spec y hashes: `_work/goldfish/{spec-frida-phase3.md,frida-phase3-sha256.txt}`); el intento anterior con Opus agotó cuota y no cuenta como revisión.
- Confirmada la colisión entre el offset anterior del Fever de Heat y el Fever de Frida en el primer candidato. Corrección: anexar Frida sin mover ni reutilizar los bytes del payload anterior. La verificación comprueba el prefijo exacto y las 30 filas idénticas; no implica compatibilidad general de savestates de otros builds.
- Capacidad/ubicación: aclarado con la lectura independiente del disco y `check_payload_manifest.py` (4/4 coinciden con su propio manifiesto; experimental conserva el payload anterior). El arnés de enrutado ejecuta el plugin y el índice reales con RAM simulada: P1 Comet/P2 Frida, packs y modelos USA/JP, Fever solo según el puntero ganador válido, Fever dúo intacto y latch activado por lectura, no por reescritura de DF2_. El origen UV, la residencia real en VRAM y el momento de inicialización del puntero ganador se validarán en partida.
- Cierre de Fase 3: **candidato WIP verificado en host**. El diagnóstico de regresión conservó dos errores de compilación de arneses ya presentes antes del cambio (regiones/preview); `test-stage-select` sigue sin compilar por `cpu_state.h` ausente. No se declara verde la suite completa.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

---

## Fase 4 — Validación en Juego Grabada del Personaje (`BAG2JP-exp-8mb`)
- **Objetivo:** Validar a Frida dentro del juego real con grabaciones `manifest.json` `"accepted": true` (WGC + process audio), sin tocar `BAG2JP-win`.
- **Tareas:**
  1. Compilar (WSL/llvm-mingw, 2 jobs) y desplegar solo en `BAG2JP-exp-8mb` (con respaldo verificable).
  2. Grabar y revisar fotograma a fotograma los 4 casos obligatorios (**P1/A, P1/B, P2/A, P2/B**), incluyendo selección, canción completa, Fever, fin de canción y retorno al selector.
  3. Validar variante regional **USA vs. JP** y **CAUGHT** (tanto atacando como siendo atrapada, ambos lados).
  4. Entregar video, fotogramas, logs y límites para conformidad del owner.
- **Aceptación:** Grabaciones `accepted: true`, restauración de configs y 150 saves verificada, conformidad del owner.

---

## Fase 5 — Escenario (`ST_FRIE.DFS`), Canción (XA) y Ending (`FRIE_END.STR`)
- **Objetivo:** Importar el escenario completo de Frida (`stage 199`), su canción y su video ending.
- **Tareas:**
  1. **Escenario (`ST_FRIE.DFS` USA + JP):** geometría, texturas, escala de mundo BAG2, cámaras por fase (intro/baile/fever/fin) y **eventos/interacciones dinámicas que avanzan con el puntaje** (directiva obligatoria 2026-11-06).
  2. **Canción XA:** extracción, integración regional y sincronización de inicio.
  3. **Ending (`FRIE_END.STR`):** cableado al visor de endings y campaña.
  4. Validación grabada en `BAG2JP-exp-8mb` (escenario + canción + eventos de puntaje + ending).
- **Aceptación:** Checklist de `notes/bag1-stage-song.md` completo, grabaciones `accepted: true` y conformidad del owner.

### Seguimiento del selector — 2026-11-30 / 2026-12-01 (ABIERTO)
- **Requisito del owner:** retrato Frida con fondo naranja y nombre propio; popup FRIDA/COMET; miniatura de su escenario; conservar HUD, READY/GO y texto de ganador nativos BAG2. La etiqueta del escenario de Bi-O queda `BI-O`. Gas-O conserva su retrato estirado aprobado.
- **Instalación experimental:** exe `325B01ABFC03931C4C527FB90CEF838E72A0341077CAF181BA46217904233D8A`, respaldo `_work/frida/phase5/exe-deploy-backup/BAG2JP.2F30201F.exe`; fuente canónica y copias del build iguales (`E14C8597…`). `BAG2JP-win` intacto. Build `frida-same-char` OK y 24 tests de selector/sites OK; no equivalen a aceptación visual.
- **Nombres VS corregidos, confirmados por el owner:** sustitución del puntero por lado en `80034A50/80034AE0`, sin reescribir la cadena global BI-O. **Retratos aún FALLAN** al elegir el mismo personaje con distintas versiones: Gas-O vs Bi-O muestra dos Bi-O, aunque nombres/fondos son distintos. La corrección continua de CLUT en conflicto no bastó; no declarar corregido.
- **Causa anterior demostrada:** `psx_mod_alloc_guest_memory` devuelve Expansion-1, que `psx_mod_psyq_load_image` rechaza; el arnés antiguo devolvía RAM principal y ocultaba el fallo. Con origen en RAM principal, la traza `frida-p5-charsel-mainram-20261130` sí registra las subidas de CLUT y el owner confirmó Gas-O vs Frida. Eso no cubre versiones opuestas del mismo slot.
- **Cableado AOT:** `bag2_workflow.py build` solo compila, no regenera C desde `game.toml`. Regeneración aislada `_work/frida/phase5/codegen/generate_sites.py`; diff acotado a hooks en `full_11/full_12`, incluido el loader existente `800342DC` antes declarado pero no emitido. Diags temporales eliminados. Conservar sites en `patches/BAG2JP-game.toml`.
- **Pruebas fallidas de retratos:** `frida-p5-same-gaso-bio-fixed-20261130` y `frida-p5-same-frida-comet-trace-20261201`, restauración de configs y 150 saves verificada; grabaciones **rechazadas** por jitter p99 17,0 / 19,3 ms (>1 frame). Solo diagnóstico, no validación aceptada. El owner confirma nombres VS correctos y retratos incorrectos en ambos pares.
- **Límite exacto confirmado por el owner y vídeo:** selección de personajes correcta; el fallo aparece al confirmar ambos y pasar al **selector de escenarios**. `frida-p5-same-palette-probe-20261201` y `frida-p5-stage-boundary-probe-20261201` tienen captura `accepted:true`, restauración verificada. En la primera, vídeo 74 s muestra Frida/Comet correctas y 81/94 s dos Comet. La segunda mide antes `[7FFE,7FFF]` y después `[7FFF,7FFF]` en entrada235 de CLUT `(512,240)/(512,248)` de todas las copias VRAM; versiones y caché lógica siguen `[1,0]`. Capturas aceptadas **del fallo**, no de una corrección.
- **Pista pendiente de demostrar:** las rectas obtenidas de la tabla de escenario por `side*48` son `(512,511,256,1)` y `(0,0,256,1)`, distintas de los CLUT usados por los retratos. No corregirlas aún por suposición. La traza anterior mostraba destinos/subidas diferentes pero sin payload; la lectura directa sitúa el error antes de seleccionar el PNG HD, no demuestra una colisión de caché.
- **Monitor de ID solicitado por el owner, completado:** `frida-p5-portrait-id-monitor-20261201`, captura `accepted:true`, detenido en stage-select (root13, fase3), sin partida ni cambios de runtime; configuraciones y 150 saves restaurados/verificados. El ID HD de P1 cambia de **21 (Frida, paleta `8F9ED1396FFD8B12`)** a **18/20 (Comet)**. P2 mantiene 18/20. Esas dos entradas Comet apuntan a PNG de idéntico SHA `6F408116…` (variantes P0-235/P0-255), no son alternancias temporales; las versiones lógicas siguen `[1,0]`. IDs válidos para este catálogo, no constantes universales del personaje.
- **Evidencia del monitor:** `_work/frida/phase5/frida-p5-portrait-id-monitor-20261201/{portrait-id-samples.jsonl,portrait-id-summary.json,postcheck.json,replacement-ids.jpg,transition-frames.jpg}`; vídeo `_work/recordings/frida-p5-portrait-id-monitor-20261201/owner.mp4`. Muestras: último ID21 observado 85,537 s; primer conjunto18/20 de P1 en fase3 a89,542 s. Entrada235 cambia a7FFF al entrar en fase2 a86,211 s. Revisión visual: Frida aún a86,216 s y Comet a86,249 s (captura mostrada t86,267); no equivale a precisión de frame del hook. Origen del cambio situado en la transición, no en perder la elección BAG1.
- **Límites:** lectura externa de `DuckTextureMatch.entry_id/replacement_path` y paletas; ABI medido con compilador Windows en `_work/frida/phase5/id-monitor-layout/`. Caché muestreada, no hook por draw ni lectura atómica: 106 muestras descartadas por cambio concurrente de caché y una identidad transitoria inválida; no se inventan IDs en intervalos sin resultado. Seis guards host OK, incluido `--stage-only`. Revisión de vídeo y comparación de SHA de PNG independientes del lector. Exe/fuente mantienen hashes de arriba; no se aplicó corrección.
- **Goldfish:** ronda de dos revisores Sonnet no utilizable por cuota del proveedor; sin hallazgos recibidos y sin aprobación. Spec y hashes: `_work/goldfish/spec-frida-same-char.md`, `frida-same-char-input-hashes.json`. Pendiente auto-revisión declarada tras diagnóstico; no repetir el mismo diff por inercia. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- **Siguiente:** resolver la discrepancia GPU demostrada, regresión host que reproduzca su causa y grabación aceptada/revisada Gas-O/Bi-O y Frida/Comet. Después retomar tamaño de Frida solicitado por el owner y pendientes P5 (HUD final/READY-GO, canción completa/ending/eventos); no reabrir la Fase 4 ya aceptada.

#### Corrección acotada autorizada — 2026-12-01 (FALLÓ; ciclo cerrado)
- El owner autorizó **una sola hipótesis menos invasiva**, sin otra cadena de parches si falla. No se fuerza un ID HD. Prueba nativa `_work/frida/phase5/stage-portrait-destination-proof.txt`: la transición `80090644/8009064C` llama al loader de retratos `80092318`, tabla `80096438` (origen `chr*48+18`, destino `side*48+20`). El loader `800923D0` y tabla `800967C8` pertenecen a la **imagen del escenario**, no al retrato. El cambio previo de tabla al entrar en fase2 era incorrecto.
- Delta: `CS_PORTRAIT_TABLE=80096438` para origen y destino en todas las fases; sin cambios de tiempos, renderer ni payload. Fuente `8F71A782…`, diff `_work/frida/phase5/stage-portrait-runtime.diff`. Regresión con VRAM por coordenadas reales y tabla de escenario señuelo: RED observado antes del cambio, GREEN **25/25** selector/sites (`stage-clut-destination-{red,green}.log`). Comprueba ambos slots, ambos órdenes, fases1/2/3 y vuelta.
- Build `frida-stage-portrait-table` OK; exe experimental `8CA936996563D610CFD937B1130BCDAE7A71867D21B304CA3666BF6D109C0727`, respaldo `exe-deploy-backup/BAG2JP.325B01AB.exe`. El helper genérico rechazó, antes de escribir, diferencias entre payload del build e instalado; despliegue **solo exe**, hash verificado y cinco archivos protegidos intactos (`stage-portrait-deploy.json`). No se sustituyó el payload revisado ni se tocó `BAG2JP-win`.
- Verificación real: `frida-p5-stage-table-frida-comet-20261201`, captura **accepted:true**, recorrido normal e inverso completado y retorno a selección, sin partida. Configs y **150 saves restaurados/verificados**. Vídeo revisado: **89,1 s dos Comet** en escenario (esperado Frida/Comet); **142,3 s dos Frida** al invertir (esperado Comet/Frida). Al volver a personajes, 100,8/154,1 s sí distingue cada versión. Las 16 muestras por punto y cinco copias VRAM coinciden: escenario normal `[7FFF,7FFF]`, inverso `[7FFE,7FFE]`; retornos `[7FFE,7FFF]` y `[7FFF,7FFE]`, versiones lógicas correctas. La tabla corregida **no basta para resolver el defecto**; tests host verdes no contradicen este fallo real.
- Evidencia del ciclo: `_work/frida/phase5/frida-p5-stage-table-frida-comet-20261201/{stage-check-summary.json,failure-review.json,failure-review.jpg,round-trip.json,transition-normal.jpg,transition-reverse.jpg}`; vídeo `_work/recordings/frida-p5-stage-table-frida-comet-20261201/owner.mp4`. Watch sitúa entrada a fase2/3 en gf4840/4857 y gf8345/8362. **26 fotogramas extraídos y revisados**: normal conserva Frida/Comet a78,210s y duplica Comet a78,243s; inverso conserva Comet/Frida a136,689s y duplica Frida a136,721s. No se garantiza correspondencia exacta entre frame reportado y pantalla.
- **Decisión de cierre:** hipótesis insuficiente/fallida. No se lanzó Gas-O/Bi-O con este candidato: la primera pareja ya refutó el resultado esperado y el owner limitó el intento. No más parches, temporizadores, forzado de IDs ni partidas en este ciclo. `8CA93699` queda experimental **no aceptado** (fuente `8F71A782`), con respaldo anterior disponible; no se declara corrección ni hito. La estrategia de identidad/retrato forzado por jugador queda **sin implementar**, pendiente de una nueva decisión de alcance del owner.
- Goldfish de este delta: dos revisores Sonnet no utilizables por cuota; **cero revisiones útiles**. Auto-revisión del lead declarada, no aprobación independiente; spec y registro `_work/goldfish/{spec-frida-stage-portrait-table.md,frida-stage-portrait-table-verdict.json}`. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

#### Identidad HD forzada por lado — 2026-12-01 (UI VERIFICADA)
- Orden nueva del owner: «Okay ahora vamos por mi solucion propuesta, el forzarlo». Alcance: fijar la imagen final Frida/Comet y Gas-O/Bi-O por jugador, no seguir corrigiendo temporizadores ni repetir el ciclo fallido.
- Diseño acotado sobre el matcher existente: regla por página/CLUT de cada lado y hash de textura original; sustituir la identidad HD por su clave estable de paleta, resolviendo el ID del catálogo actual. No guardar IDs numéricos 18/20/21 ni escribir imágenes por encima del juego. Mantener geometría, animación, recorte y orden de dibujo nativos. La regla se actualiza desde la elección lógica y se elimina al cambiar de personaje, salir o reiniciar/desactivar el mod; otros dibujos y packs desactivados conservan su ruta.
- Paso 1 (sin bloqueos): regresión del remapeo final con la paleta nativa deliberadamente incorrecta, ambos lados y stock/alternativo; comprobar que claves ajenas, destino ausente y limpieza no fuerzan otra imagen. Archivos: matcher Duck, adaptador HD y tests del framework; guardar delta reproducible en `patches/` sin cambiar pins.
- Paso 2 (bloqueado por 1): conectar publicación por lado desde el selector y su limpieza, probar lifecycle y ambos slots; fuentes `bag2jp_charsel_popup.c` y arnés de selector. Verificación: `py -3.13 -m unittest tools.test.test_charsel_preview tools.test.test_mod_instruction_sites`, más prueba del remapeo real.
- Paso 3 (bloqueado por 2): build verificado, respaldo y despliegue exclusivamente experimental. Dos capturas aceptadas/revisadas Frida/Comet y Gas-O/Bi-O: normal, lados invertidos, entrada a escenarios y regreso. Medir imagen/identidad forzada, no exigir que cambie la paleta nativa que se está ignorando.
- Implementado: remapeo final por clave estable, reglas de ambos lados desde vblank y limpieza al salir/reset. Regresiones RED→GREEN del matcher y selector/sites **26 PASS**, logs `_work/frida/phase5/{forced-matcher-green/run.log,forced-selector-green.log}`. Parche reproducible `patches/psxrecomp-hd-identity-override.patch`: replay con `core.autocrlf=false`, ocho archivos idénticos byte a byte; los intentos iniciales con conversión de finales de línea no verificaban identidad.
- Build `frida-forced-portrait` correcto (173.206 s). Exe experimental `094D936385CEE09492921EBA3464ADB456659B8C8E6FBD7E6E8B4ED8B217400A`, backup `exe-deploy-backup/BAG2JP.8CA93699.exe`; cinco archivos protegidos intactos, reporte `_work/frida/phase5/forced-portrait-deploy.json`.
- **PASS visual de ambas parejas:** grabaciones `frida-p5-forced-frida-comet-20261201` y `frida-p5-forced-gaso-bio-quiet-20261201`, ambas `accepted:true`, con restauración verificada de ajustes y los 150 saves. Inspeccionados escenario normal/inverso y ambos regresos: Frida/Comet 91.555/104.805/148.957/160.926 s; Gas-O/Bi-O 110.499/122.825/167.009/178.903 s. Revisados además 52 fotogramas de transición (13 por entrada y orden): Frida 79.390–79.791 y 142.890–143.289 s; Gas-O 99.032–99.424 y 161.126–161.528 s. Retratos y nombres correctos por lado. Evidencia en `_work/frida/phase5/<tag>/{forced-review.json,portrait-review.jpg,transition-normal.jpg,transition-reverse.jpg}` y `_work/recordings/<tag>/owner.mp4`.
- La primera toma Gas-O `frida-p5-forced-gaso-bio-20261201` se conserva **rechazada**: jitter p99 24.17 ms supera un frame (~16.7 ms); audio válido, causa del jitter no demostrada. Se repitió una toma sin trabajo paralelo, mismo exe y mismas puertas; no se recortó, refinalizó ni relajó la toma rechazada. No se garantiza precisión ±2 frames ni calidad subjetiva del audio.
- Goldfish: dos revisores Sonnet no utilizables por cuota, cero revisiones útiles; auto-revisión del lead declarada sin defecto concreto detectado, **no aprobación independiente**. Registro `_work/goldfish/frida-forced-portrait-verdict.json`; deduplicación/ambigüedad sin aserción específica en fixture. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Orden posterior del owner: «prueba lo mismo con gas-o y con bi-o, si funciona entonces comitealo y crea un instalador versionado con las reglas ya establecidas». Condición UI cumplida. Instalador `0.1.1` creado y verificado: 455 archivos idénticos al freeze, versión correcta, cards/ajustes existentes preservados en regresión de la macro y autotune bloqueado si hay settings previos. Archivo, hash y límites en `notes/project.md`, sección Beta 0.1.1. Checkpoint local del alcance UI/instalador; sin publicación ni modificación de la instalación estable.
- Fuera de alcance: estable, cambios de payload/modelos/movimientos, nuevos retratos, audio subjetivo, publicación y aceptación global P5. La corrección de este defecto UI está verificada; otros pendientes P5 no quedan aceptados por estas pruebas.

---

## Fase 6 — Cierre de Hito y Plantilla Validada
- **Objetivo:** Consolidar el trabajo y confirmar qué partes del flujo quedan listas como plantilla estándar para el siguiente personaje BAG1.
- **Tareas:**
  1. Revisión fría **Goldfish** final, tests de regresión host, actualización de notas (`notes/frida-import.md` y `_work/current-state.json`).
  2. Commit local del hito y refresco verificado de `BAG2JP-project-snapshot.tar.gz`.
  3. Retrospectiva corta: registrar qué fue 100 % genérico vs. qué excepción específica de Frida apareció.
- **Actualización 2026-12-10:** Nota canónica creada en `notes/frida-import.md` y enlazada en `NOTES.md`. Verificados en host: `build_stage_package.py --profile frida` (`unmapped_calls: []`, `449.428 B`), contrato de eventos de puntaje `ST_FRIE` (9 lecturas, niveles `0..2`, cubierto por `b1s_vblank`), `test_stage_port` (**7/7 OK**), 7 suites `test_frida_*` (**35/35 OK**), `check_payload_manifest.py` (**1/1 OK** en `BAG2JP-exp-8mb`), `frida_bag1.png` distinto de `heat_bag2.png`, `expanded-ram` presente, y canción USA `frida_game_international.flac` (`16.928.391 B`, 44.1 kHz estéreo, 148.8 s) desplegada en `BAG2JP-exp-8mb`. Pendiente: conformidad del owner para commit local y snapshot.
