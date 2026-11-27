---
id: bag1-all-characters-viewer
title: "Plan de Trabajo: Importar todos los personajes de BAG1 solo al visor"
status: pending_approval
created: "2026-11-27"
updated: "2026-11-27"
scope: "Solo visor (tools/move_viewer) y preparación offline en _work/; sin cambios en el juego ni despliegue."
---

# Plan de Trabajo: Importar todos los personajes de BAG1 solo al visor

## 1. Objetivo y alcance

Habilitar la visualización, inspección de movimientos, combos y simulación de **todos los personajes de Bust A Groove 1 (BAG1)** dentro del visor `tools/move_viewer/` (pestañas **Moves**, **Combos**, **Simulador** y render 3D offline), **sin modificar el juego**.

### Dentro del alcance
- Inventario completo y verificado del roster de BAG1 presente en `inputs.bag1_disc_files` (`_work/bag1_disc/`) y `inputs.bag1_main_exe` (`_work/bag1/scus.bin`).
- Extracción y adaptación offline (modelo, esqueleto, texturas TIM, `slot_map` nodo→pista, banco de animaciones y tablas de movimientos/roles/Fever/Duet cuando existan) bajo `_work/` mediante un flujo único dirigido por datos/perfiles.
- Cargador genérico en `tools/move_viewer/` que reemplace los casos ad-hoc (como el bloque específico de `frida` en `app.py`) y exponga todo el roster BAG1 de forma uniforme.
- Verificación en host: tests unitarios/regresión, `--smoke`, render offline (`render_offline.py`) de todos los personajes para inspección visual y revisión fría Goldfish.

### Fuera del alcance (no se toca en este plan)
- Ningún cambio en `BAG2JP-exp-8mb`, `BAG2JP-win`, `mods-src/`, `patches/`, `bag1_alt.bin` de runtime ni compilación de `BAG2JP.exe`.
- Ninguna partida grabada en juego, ni despliegue de mods, ni modificación de saves/settings.
- Ataques, cámaras de escenario, audio/canciones o aceptación in-game de personajes nuevos.

---

## 2. Estado actual verificado (línea base)

- **Visor actual (`tools/move_viewer/`):**
  - Soporta los personajes de BAG2 (`assets/archive/characters/`) y 3 variantes BAG1 desde `inputs.bag1_alt_payload` (`heat`, `strike`, `bi_o`/Gas-O) vía `bank_source.py`.
  - Tiene un soporte prototipo hardcodeado para `frida` en `app.py:329-346` (leyendo `_work/character_import/frida/` + `P_FRIEA1.DFS` con `slot_map` fijo).
  - Suite actual: `tools/move_viewer/tests` 239/239 PASS.
- **Fuentes BAG1 disponibles en disco (`_work/bag1_disc/PLAYER1E/`):**
  - 14 prefijos de personaje (`A1`/`B1`): `FRIE`, `GAS_`, `HAM_`, `HEAT`, `HIRO`, `KAPO`, `KERY`, `KITY`, `PET_`, `PINK`, `ROBO`, `SHOP`, `STRI`, `SYOW`.
  - Ejecutable principal BAG1 disponible en `_work/bag1/scus.bin` (`SCUS_942.63`).
  - `tools/bag1import/profiles/` ya cuenta con perfiles para `heat`, `strike`, `gaso` y `frida`.

---

## 3. Fases del plan

### Fase 1 — Inventario y contrato de datos BAG1 (solo lectura + Ghidra/binarios)
1. **Identificación exacta del roster (14 prefijos):** verificar en `SCUS_942.63` / `move_tables.py` y en `_work/bag1_disc/` (`PLAYER1E`, `PLAYER2`, `PLAYER3E`, `PLAYER4`, `DFS1`, `BIN1`) el ID numérico, nombre canónico, archivos DFS de modelo/pack/coreografía (traje A/B, P1/P2) y presencia de companions/accesorios (p. ej. `KAPO` Capoeira, `PET_` Burger Dog, `ROBO` Robo-Z, `SHOP`).
2. **Inspección de estructura por personaje:** para cada uno de los 14 personajes, registrar:
   - Miembros del contenedor `DFS_` (modelo, banco de animaciones, DBI, texturas `.tim` y CLUTs).
   - Conteo de nodos del esqueleto y derivación del `slot_map` (vía emulación del DBI de BAG1 o tabla verificada, sin valores adivinados).
   - Tablas de movimientos (requests, slots, frames, Fever/Duet si existen) en `move_tables.py` / `scus.bin`.
3. **Salida de Fase 1:** manifiesto de inventario en `_work/move-viewer/bag1-roster-inventory.json` con hashes SHA-256 de entrada y lista explícita de excepciones estructurales (p. ej. companions, nodos extra, texturas múltiples).
4. **Criterio de aceptación:** 14/14 personajes catalogados con archivos localizados, conteo de nodos/animaciones leído sin errores y excepciones documentadas.

### Fase 2 — Pipeline genérico de preparación offline para el visor
1. **Unificar resolución de fuentes:** evitar clonar la lógica de `frida` o `heat`. Crear un extractor/preparador compartido (p. ej. `tools/move_viewer/bag1_extract.py` o módulo bajo `tools/bag1import/` reutilizable por el visor) que lea desde `config/project.toml` (`inputs.bag1_disc_files`, `inputs.bag1_main_exe`) y genere/cachee bajo `_work/move-viewer/bag1_characters/<slug>/` los artefactos listos para el visor (modelo, banco de animaciones, texturas, `slot_map`, metadatos y hashes de procedencia).
2. **Derivación automática de `slot_map` para BAG1:** extender `slot_map.py` (o añadir soporte BAG1 dedicado con pruebas) para emular los DBI de BAG1 y extraer el mapa nodo→pista real de cada personaje, validando contra los ya conocidos (`heat`, `strike`, `gaso`, `frida`).
3. **Resolución de excepciones detectadas en Fase 1:** tratar de forma explícita y dirigida por datos los casos especiales (p. ej. dúo `KAPO`, proporciones/nodos especiales de `PET_`/`ROBO`/`HAM_`, texturas adicionales) sin introducir hacks por nombre en la UI.
4. **Criterio de aceptación:** ejecución limpia del preparador sobre los 14 personajes; validación estructural (skeleton, pistas, texturas TIM decodificables) 14/14 PASS.

### Fase 3 — Integración genérica en `tools/move_viewer/`
1. **Fuente de datos unificada:** extender `bank_source.py` (y `app.py`) para resolver cualquier personaje BAG1 desde el catálogo preparado en Fase 2 (con prioridad clara respecto a `bag1_alt_payload` cuando ambos existan) y eliminar el bloque hardcodeado de `frida` en `app.py`.
2. **Árbol de movimientos, Combos y Simulador:**
   - Asegurar que `move_tables.py` exponga los 14 personajes bajo el nodo **BAG1** en la pestaña **Moves**, con sus roles/requests/slots/frames correctos.
   - Conectar `ComboView` y `SimView` al resolvedor genérico para que todos los personajes BAG1 puedan previsualizarse y simularse sin rutas fijas.
   - Mantener deshabilitada o claramente acotada cualquier acción de "generar mod / integrar al juego" para personajes BAG1 que no estén habilitados para el juego (fail-closed: el visor no debe generar paquetes de juego accidentales para estos personajes).
3. **Criterio de aceptación:** el visor abre todos los personajes BAG1 en Moves/Combos/Simulador sin excepciones ni regresiones en los personajes BAG2.

### Fase 4 — Verificación automatizada, inspección visual y cierre
1. **Tests de host (`tools/move_viewer/tests/`):**
   - Tests unitarios para el inventario, derivación de `slot_map` BAG1, carga genérica en `bank_source.py`, `move_tables.py` y guard fail-closed de generación de mods.
   - Ejecutar toda la suite `tools/move_viewer/tests/` (objetivo: 100 % PASS sin regresiones sobre los 239 tests actuales).
2. **Smoke y render offline:**
   - Ejecutar `py -3.13 tools/move_viewer/app.py --smoke` verificando conteo completo de personajes BAG1 y BAG2.
   - Usar `render_offline.py` para renderizar una pose representativa (y una animación clave) de cada uno de los 14 personajes BAG1 en una hoja de contacto (`_work/move-viewer/bag1-all-sheet.png`) e inspeccionar visualmente geometría, texturas/CLUT y proporciones.
3. **Revisión fría Goldfish:** ejecutar Goldfish sobre todos los archivos ejecutables modificados/añadidos en `tools/move_viewer/` y `tools/bag1import/` antes de cerrar.
4. **Documentación y checkpoint:** actualizar `notes/move-viewer.md` y `_work/current-state.json` con la evidencia, hashes y límites conocidos, y guardar checkpoint local en Git.

---

## 4. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| `slot_map` de algunos DBI de BAG1 usa patrones MIPS distintos a BAG2 | Validar primero contra los 4 personajes ya conocidos (`heat`, `strike`, `gaso`, `frida`) y añadir pruebas específicas por patrón antes de generalizar. |
| Personajes con companion o geometría atípica (`KAPO`, `PET_`, `ROBO`, `HAM_`) | Detectarlos en Fase 1 y soportarlos mediante metadatos explícitos en el inventario; si un companion requiere soporte separado en el renderer, documentarlo y acotarlo en lugar de bloquear a los otros 13. |
| Divergencia de tablas de movimientos entre BAG1 USA (`SCUS_942.63`) y BAG2 JP | Extraer las tablas BAG1 directamente de `inputs.bag1_main_exe` con validación de rangos y declarar claramente cualquier slot sin etiqueta conocida. |
| Escritura accidental sobre archivos del juego | Guard fail-closed en `generate_mod` / `integrate_game.py` + verificación de `git status` y hashes de `BAG2JP-exp-8mb` / `BAG2JP-win` intactos. |

---

## 5. Decisiones previas / aprobación

Este plan no modifica el juego ni despliega binarios. Queda listo para iniciar **Fase 1** en cuanto el owner confirme el alcance (por ejemplo, si desea incluir solo traje A o también traje B en el visor desde esta primera iteración).
