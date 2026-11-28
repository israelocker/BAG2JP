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

---

## Fase 6 — Cierre de Hito y Plantilla Validada
- **Objetivo:** Consolidar el trabajo y confirmar qué partes del flujo quedan listas como plantilla estándar para el siguiente personaje BAG1.
- **Tareas:**
  1. Revisión fría **Goldfish** final, tests de regresión host, actualización de notas (`notes/frida-import.md` y `_work/current-state.json`).
  2. Commit local del hito y refresco verificado de `BAG2JP-project-snapshot.tar.gz`.
  3. Retrospectiva corta: registrar qué fue 100 % genérico vs. qué excepción específica de Frida apareció.
