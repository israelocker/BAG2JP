---
id: ui-hd-fonts-mods
title: "UI/mods: fuentes y experimentos"
tags: ["ui", "mods", "reference"]
summary: "Separa implementación del menú, pruebas históricas y pack visual rechazado sin asumir estado instalado."
related: ["notes/game-controls.md", "notes/regional.md", "notes/endings-view.md"]
created: "2026-10-27"
updated: "2026-11-02"
edited: "2026-11-02"
doc_kind: reference
---

# UI y mods

Fuente del menú: `mods-src/bag2jp.feature.mods-menu/bag2jp_mods_menu.c`.
Endings tiene [fuente propia](endings-view.md); opciones regionales en
[regional](regional.md). No inferir controles reales de comentarios: consultar
`keybinds.ini`, settings y logs de la instalación. Para harness aislado ver
[controles](game-controls.md).

[Registro técnico anterior](archive/ui-mods-before-audit.md): tablas glyph,
patch sites, edición de teclas y aceptación visual fechada. No equivale a una
nueva ejecución del código actual. El pack UI ESRGAN fue apartado por criterio
del propietario; no reactivarlo porque exista en disco o tenga validación numérica.
Similitud RGB no reemplaza juicio visual ni escucha para audio.

## VS CPU en `2 player game` (`bag2jp.feature.vs-cpu`, 2026-12-16)
- **Estado:** Implementado, compilado con Vulkan en `BAG2JP-perf-next-build/BAG2JP` y desplegado en `BAG2JP-exp-8mb` (con `expanded-ram` + `8mb-ram` activos y backup en `_work/vs-cpu/backup-exp-8mb/`).
- **Archivos:** `mods-src/bag2jp.feature.vs-cpu/{1.0.0/manifest.toml, bag2jp_vs_cpu.h, bag2jp_vs_cpu_logic.h, bag2jp_vs_cpu_art.h, bag2jp_vs_cpu.c}`, `tools/build_vs_cpu_art.py`, `tests/test_vs_cpu_logic.c`, integración en `bag2jp_charsel_popup.c`, `bag2jp_mods_menu.c`, `bag2jp_netsync.c`, `tools/test/versus_session.py`.
- **Verificado:** `tests/test_vs_cpu_logic.c` (`ALL PASSED`, `-Wall -Wextra -Werror`), `preflight` OK, build WSL `BAG2JP.exe` OK.
- **Goldfish Cold Review:** `CON HALLAZGOS` inicialmente; corregidos los 5 hallazgos HIGH/MEDIUM (`unconfirm_t` multi-sondeo, `s_enabled` en `reset`, guardias en `vscpu_cs_entry_hook`, `s_side2_cpu` atómico, `cs_read_glyphs()` en `cs_vblank`) y re-verificado con tests de host + build incremental.
- **Pendiente:** Validación grabada en juego con foco en ventana (`manifest.json` `"accepted": true`) cubriendo flujo completo VS CPU, popup `CPU LEVEL`, HUD respiración, retroceso y entrada P2 con `Start`.
