---
status: draft_pending_owner_review
character: shorty
target_character: shorty (BAG2 native slot, ID to verify in Ghidra)
profile: tools/bag1import/profiles/shorty.json
created: "2026-12-10"
template_source: "plans/pending/frida-import-plan.md"
---

# Plan de trabajo: Importación de Shorty (BAG1 → Shorty / BAG2JP)

> **Base de plantilla:** Sigue el flujo validado de [frida-import-plan.md](frida-import-plan.md) y [notes/frida-import.md](../../notes/frida-import.md). Toda la lógica pesada permanece en las herramientas compartidas (`tools/bag1import/**`, `tools/move_viewer/**`); Shorty aporta únicamente su perfil de datos (`tools/bag1import/profiles/shorty.json`, `tools/bag1import/profiles/stages/shorty.json`) y las filas mínimas de tabla en runtime.
>
> **Reglas obligatorias del proyecto:**
> - Conservar siempre `bag2jp.experimental.expanded-ram/expanded-ram` + `psx.enhancement.8mb-ram/8mb-ram` activos en despliegues experimentales e instaladores.
> - Validar lógica MIPS/RAM/tablas con **Ghidra MCP** (`SLPM_862.19`) antes de parchear.
> - Toda validación en juego se graba en `BAG2JP-exp-8mb` con `tools/test/bag2_record.py` (`manifest.json` `"accepted": true`, WGC + audio de proceso) y se revisa fotograma a fotograma antes de pedir conformidad. `BAG2JP-win` nunca se toca.

---

## Inventario preliminar verificado (2026-12-10)

### Archivos BAG1 fuente
- **USA (`_work/bag1_disc_full`):**
  - Packs: `PLAYER1E/P_SYOWA1.DFS` (`188,692 B`), `PLAYER1E/P_SYOWB1.DFS` (`191,392 B`), `PLAYER3E/P_SYOWA3.DFS` (`188,628 B`), `PLAYER3E/P_SYOWB3.DFS` (`191,328 B`)
  - Modelos/Animaciones: `PLAYER2/P_SYOWA2.DFS` (`339,152 B`), `P_SYOWB2.DFS` (`339,152 B`), `PLAYER4/P_SYOWA4.DFS` (`339,152 B`), `P_SYOWB4.DFS` (`339,152 B`)
  - Escenario: `STAGEE/ST_SYOW.DFS` (`292,568 B`)
  - Ending: `STR/SOTY_END.STR` (`7,568,640 B`)
- **JP (`_work/bag1jp_disc_full`):**
  - Packs: `PLAYER1/P_SYOWA1.DFS` (`188,280 B`), `PLAYER1/P_SYOWB1.DFS` (`188,328 B`), `PLAYER3/P_SYOWA3.DFS` (`188,280 B`), `PLAYER3/P_SYOWB3.DFS` (`188,328 B`)
  - Modelos/Animaciones: `PLAYER2/P_SYOWA2.DFS` (`339,080 B`), `P_SYOWB2.DFS` (`339,080 B`), `PLAYER4/P_SYOWA4.DFS` (`339,104 B`), `P_SYOWB4.DFS` (`339,104 B`)
  - Escenario: `STAGE/ST_SYOW.DFS` (`293,468 B`)
  - Ending: `STR/SOTY_END.STR` (`7,575,648 B`) — **difiere en tamaño respecto a USA (`7,568,640 B`)**, verificar contenido real antes de empaquetar.
- **BAG2 JP stock (`assets/archive/characters/shorty/`):**
  - Shorty ya es personaje nativo en BAG2 (como Heat y Strike): conserva nombre `SHORTY`, con `pack_{a,b}_p{1,2}`, `model_{a,b}_p{1,2}`, `choreography_{a,b}`.

### Riesgos y particularidades de Shorty a vigilar desde Fase 0
1. **Colombo (compañero/ratón):** verificar si Colombo vive como sub-nodos del esqueleto de Shorty, como modelo auxiliar en `002.bin`/`003.bin`, o como entidad del DBI (especialmente en ataques **CAUGHT** y poses de victoria/intro).
2. **Diferencias regionales USA vs. JP:** tanto `P_SYOWB1.DFS` como `SOTY_END.STR` difieren en tamaño; comparar miembro a miembro (TIMs, DBI, voz, ending) y no asumir identidad.
3. **Capacidad `DUMMY` en `bag1_alt.bin`:** medir espacio restante en bytes desde el disco BAG2 JP tras Heat + Strike + Gas-O + Frida antes de anexar los 9 DFS + stage de Shorty (sin mover ni corromper offsets previos).

---

## Fase 0 — Inventario exacto, Ghidra y Perfil
- **Objetivo:** Verificar todos los IDs nativos de Shorty en `SLPM_862.19` (Ghidra MCP), comparar USA vs. JP miembro a miembro, derivar el `slot_map` nativo del DBI BAG1 y crear `tools/bag1import/profiles/shorty.json`.
- **Tareas:**
  1. En Ghidra MCP (`SLPM_862.19`): leer tablas `0x80055180` / `0x80055258` / `0x80055360` / `0x800553F4` para confirmar `target_character_id` de Shorty, sus entradas DFS (`packs_a`, `packs_b`, `models_a`, `models_b`, `choreography_a/b`, `stage`) y la duración nativa de su canción.
  2. Comparar miembro a miembro `P_SYOW{A,B}{1..4}.DFS` entre USA y JP (hashes de `000.bin` modelo, `001.bin` animaciones, TIMs, DBI y bancos de voz).
  3. Desensamblar el init del DBI BAG1 (`P_SYOWA1.DFS` miembro 3, escrituras `sb` a `$a0 + 0x36b4`) para derivar el `slot_map` exacto nodo→pista **desde el inicio** (regla obligatoria aprendida en Frida).
  4. Inspeccionar jerarquía de nodos de Shorty BAG1 vs. Shorty BAG2 (verificar nodos corporales `0..20` y nodos extra de cabello/Colombo).
  5. Crear `tools/bag1import/profiles/shorty.json`.
- **Aceptación:** Perfil válido; `model_bag1_to_bag2.py` convierte `000.bin` con `0` bytes sobrantes y `model_codec.parse_model` sin errores; diferencias USA/JP documentadas con SHA-256.

---

## Fase 1 — Texturas (TIM), Esqueleto y Validación Visual en el Visor Externo
- **Objetivo:** Convertir y verificar visualmente las 4 variantes (`A_USA`, `A_JP`, `B_USA`, `B_JP`) en el visor externo antes de compilar o tocar el juego.
- **Tareas:**
  1. Filtrar exclusivamente TIMs corporales (`m4, m5`, `256×256` 4 bpp) y verificar si existen TIMs adicionales para Colombo/accesorios.
  2. Generar contrato de texturas y hoja de inspección `_work/character_import/shorty/shorty_phase1_sheet.png` para las 4 variantes (`A/B × USA/JP`).
  3. Validar 0 artefactos de UV, transparencia/STP o CLUT en las 4 variantes.
  4. Documentar equivalencia de esqueleto Shorty BAG1 vs. Shorty BAG2.
- **Aceptación:** Hoja visual de 4 variantes revisada con 0 artefactos + `phase1_contract.json`.

---

## Fase 2 — Contrato Semántico, Remapeo de Animaciones e Integración en el Visor
- **Objetivo:** Construir el banco de animaciones remapeado (`001_remapped.bin`) y validar poses/transiciones en `tools/move_viewer/app.py`.
- **Tareas:**
  1. Inventariar todas las animaciones de `001.bin` de Shorty BAG1 (total, vacías, duraciones, eventos/cues).
  2. Generar `tools/bag1import/contracts/shorty-animation-contract.json` cruzando `reqmap.py` + `bag1-usa-bag2jp.roles.json` (regla Frida: separar `INDIVIDUAL1/2` de `FEVER1/2` en `choreography_a`).
  3. Generar `_work/character_import/shorty/001_remapped.bin` en formato exacto `[u32 len(body)][body]`, stubs vacíos fail-closed de 4 bytes, terminador `[u32 0]`.
  4. Integrar a Shorty en la sección **BAG1** de `tools/move_viewer/app.py`, pasar `test_app` y `--smoke`.
  5. Generar hoja de poses animadas (`shorty_phase2_poses.png`) verificando coherencia anatómica, `slot_map`, `INDIVIDUAL1/2` y `FEVER1/2`.
- **Aceptación:** Contrato semántico auditado, 0 artefactos en poses del visor, `test_app` en verde.

---

## Fase 3 — Packs DFS, DBI, Audio/Voz, Selector, Payload Regional y Goldfish
- **Objetivo:** Construir los 9 contenedores DFS por región (8 del personaje + Fever solo), adaptar el DBI de Shorty en BAG2, cablear selector/voz/retrato y anexar a `bag1_alt.bin` sin romper filas previas.
- **Tareas:**
  1. **DBI de Shorty:** verificar en Ghidra las palabras originales y ganchos por personaje de Shorty en BAG2 (`SLPM_862.19` + `pack_*` DBI). Adaptar con guardas de hash/palabras (`shorty-dbi-patch-spec.json`); verificar manejo de ataques **CAUGHT** y de Colombo si aplica.
  2. **Voz / anunciador:** preparar banco de voz respetando límites de memoria SPU (USA y JP).
  3. **Selector BAG1/BAG2 y retratos:** cablear opción `shorty_p1` / `shorty_p2` en `bag2jp_bag1_versions.c` y `bag2jp_charsel_popup.c` (reutilizando la infraestructura de identidad HD forzada por lado si Shorty BAG1 cambia retrato/color respecto a Shorty BAG2).
  4. **Payload `bag1_alt.bin`:** anexar las variantes de Shorty **al final** sin alterar offsets de Heat/Strike/Gas-O/Frida; verificar capacidad `DUMMY` en bytes desde el disco, `check_payload_manifest.py` y coincidencia de prefijo/filas previas.
  5. **Tests host:** crear `tools/test/test_shorty_assets.py`, `test_shorty_routing.py` y `test_shorty_attack_policy.py` (siguiendo el patrón `test_frida_*`).
  6. **Revisión fría Goldfish:** sobre `mods-src/**`, `patches/**` y manifiesto/payload antes de desplegar.
- **Aceptación:** Compilación Windows (WSL/llvm-mingw, 2 jobs) OK, tests host en verde, `check_payload_manifest.py` OK, revisión Goldfish completada.

---

## Fase 4 — Validación en Juego Grabada del Personaje (`BAG2JP-exp-8mb`)
- **Objetivo:** Validar a Shorty dentro del juego real con grabaciones `manifest.json` `"accepted": true` (WGC + audio de proceso) y `expanded-ram` activo.
- **Tareas:**
  1. Respaldar y desplegar en `BAG2JP-exp-8mb` (exe + payload + índice + manifiesto coherentes; 150 saves y settings protegidos).
  2. Grabar y revisar fotograma a fotograma los 4 casos obligatorios: **P1/A, P1/B, P2/A, P2/B** (selección, canción completa, Fever solo, fin de canción y retorno al selector).
  3. Validar variante regional **USA vs. JP** y **Shorty BAG1 vs. Shorty BAG2** en el mismo combate (retratos/nombres/modelos por lado).
  4. Validar **CAUGHT** en ambos roles (atacando y siendo atrapada) y ambos lados (P1/P2), revisando comportamiento de Colombo/compañero si aplica.
  5. Restaurar ajustes/saves verificadamente y entregar paquete de evidencia (`_work/shorty/phase4/evidence-package.md`) para conformidad del owner.
- **Aceptación:** Todas las grabaciones `accepted: true`, restauración verificada, conformidad del owner.

---

## Fase 5 — Escenario (`ST_SYOW.DFS`), Canción (XA) y Ending (`SOTY_END.STR`)
- **Objetivo:** Importar el escenario completo de Shorty, su canción (JP + USA) y su ending (`SOTY_END.STR`).
- **Tareas:**
  1. **Escenario (`ST_SYOW.DFS`):**
     - Crear `tools/bag1import/profiles/stages/shorty.json` y generar el paquete con `build_stage_package.py --profile shorty` (`unmapped_calls: []`).
     - Desensamblar `ST_SYOW.DFS` `m0` (`spimdisasm --endian little`) + contrastar tablas en Ghidra para documentar el **contrato exacto de eventos por puntaje** (ramas en `level` / `prev`, efectos visuales esperados por nivel `0/1/2`).
     - Inventariar cámaras (intro/baile/fever/fin), texturas/atlas y props; fidelidad a BAG1 por defecto.
  2. **Canción (XA):**
     - Extraer FLAC JP (`shorty_game_japanese.flac`) y FLAC USA (`shorty_game_international.flac`) a `44100 Hz` estéreo; verificar tiempo de parada nativo en `0x800553F4`.
     - Añadir fila en `b1m_profiles[]` de `bag2jp_bag1_stage.c` con guarda estricta para no afectar el escenario nativo de Shorty BAG2.
  3. **Carrusel de escenarios:**
     - Crear miniatura dedicada `shorty_bag1.png` (verificar SHA distinto a las existentes) y añadir fila en `bag2jp_stage_select.inc`.
  4. **Ending (`SOTY_END.STR`):**
     - Comparar USA vs. JP (`7,568,640 B` vs. `7,575,648 B`), convertir a `SOTY_END.mpg`, cablear fila en `bag2jp_bag1_endings.c` con model IDs verificados (Ending View + campaña).
  5. **Tests host + Validación grabada (`BAG2JP-exp-8mb`):**
     - Añadir `test_shorty_stage_package.py`, `test_shorty_stage_runtime.py`, `test_shorty_stage_selector.py`, `test_shorty_ending_guards.py`.
     - Grabar y revisar VS en escenario de Shorty (JP + USA, transiciones de puntaje `0→1→2`, Fever, fin + retorno), regresión del escenario stock de Shorty BAG2, y Ending View.
- **Aceptación:** Checklist de `notes/bag1-stage-song.md` completo, grabaciones `accepted: true`, Goldfish sobre cambios runtime, conformidad del owner.

---

## Fase 5b — Auditoría de Equivalencia de Movimientos
- **Objetivo:** Verificar cobertura de comandos en Dance View, resolver conflictos de slots con la regla compartida `ROLES` de `anim_remap.py`, probar Fever solo/dúo y documentar `visual_check` por slot.
- **Tareas:**
  1. Generar tabla slot a slot (`_work/shorty/motion-audit/slot-table.{json,md}`).
  2. Resolver conflictos con `ROLES` compartido y verificar duraciones + DODGE.
  3. Disparar cobertura completa de Dance View y validar enrutado de Fever en tiempo de ejecución.
- **Aceptación:** Informe en `_work/shorty/motion-audit/` con estado explícito de cada slot (`mapped`, `conflict`, `unresolved`, `no_request`).

---

## Fase 6 — Cierre de Hito y Consolidación
- **Objetivo:** Cerrar Shorty con trazabilidad completa y actualizar el estado del proyecto.
- **Tareas:**
  1. Crear nota canónica `notes/shorty-import.md` y enlazarla en `NOTES.md`.
  2. Actualizar `_work/current-state.json` y `notes/bag1-stage-song.md`.
  3. Revisión fría Goldfish final + suite completa `test_shorty_*` + `test_stage_port`.
  4. Commit local del hito y refresco verificado de `BAG2JP-project-snapshot.tar.gz` (conservando respaldo previo).
  5. Retrospectiva corta: qué fue 100 % genérico vs. qué excepción específica de Shorty apareció.

---

## Decisiones de alcance a confirmar antes de arrancar (Puerta única)
1. **Escenario regional (Fase 5):** ¿Usamos `ST_SYOW.DFS` **JP para ambas regiones** (igual que Frida) o quieres construir también el contrato separado de `STAGEE/ST_SYOW.DFS` (USA)? *(Recomendado: JP para ambas regiones, salvo que el inventario de Fase 0 muestre diferencias visuales importantes).*
2. **Canción regional (Fase 5):** ¿Incluimos **JP + USA** (`shorty_game_japanese.flac` y `shorty_game_international.flac`) vía la opción regional existente, igual que Frida? *(Recomendado: Sí).*
3. **Ending (`SOTY_END.STR`, Fase 5):** ¿Cableamos Ending View + campaña, igual que Frida? *(Recomendado: Sí).*
