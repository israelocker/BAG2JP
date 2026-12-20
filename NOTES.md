---
id: bag2jp-notes-index
title: "BAG2JP notes index"
tags: ["index", "workflow", "project"]
summary: "Índice temático único. Leer solo el tema actual; histórico no operativo en archive y estado/evidencia del task en su nota."
related: ["AGENTS.md", "CHARACTER_IMPORT.md", "notes/character-pipeline.md", "_work/current-state.json"]
created: "2026-10-31"
updated: "2026-11-15"
edited: "2026-11-15"
doc_kind: index
---

# BAG2JP: índice

Seguir el inicio de AGENTS. Consultar `active_task` además del estado global.
No cargar índices alternativos, variantes ni todo archive. Las cifras antiguas
de contexto en AGENTS no son medición actual; medir con el checker documental.

| Tema | Fuente |
|---|---|
| **Retomar desde cero (handoff vigente)** | **[HANDOFF.md](HANDOFF.md)** |
| Build, staging y snapshot | [Proyecto](notes/project.md) |
| Rutas/configuración | [Rutas](docs/paths.md), [config](system_config.md), [diccionario](docs/data-dictionary.md) |
| Desarrollo/documentación | [Estándar](docs/coding-standards.md), [mantenimiento](MAINTENANCE_GUIDE.md) |
| Importar personaje | [Inicio mínimo](IMPORT_STANDARD.md) |
| DFS/payload | [Integración](notes/character-alternate-entries.md) |
| Prueba completa | [Harness](notes/character-import-testing.md) |
| Strike: evidencia y pendientes | [Ledger](notes/strike-recovery.md) |
| Gas-O: importación y pendientes regionales | [Ledger](notes/gaso-import.md) |
| Frida: importación, escenario y cierre | [Ledger](notes/frida-import.md) |
| Shorty: importación, canción, ending y pendientes | [Ledger](notes/shorty-import.md) |
| Heat, escenario/canción | [Personaje](notes/bag1-character.md), [stage](notes/bag1-stage-song.md) |
| Controles/UI/ending | [Controles](notes/game-controls.md), [UI](notes/ui-mods.md), [ending](notes/endings-view.md) |
| Regional/online | [Regional](notes/regional.md), [online](notes/online.md) |
| Latencia de audio percibida (host, no emulador) | [Diagnóstico](notes/audio-latency.md) |
| Generación de fotogramas externa (lsfg-vk) | [Plan](plans/pending/lsfg-vk-frame-generation-plan.md), [nota](notes/lsfg-vk.md) |
| **120 FPS estables y sin efecto fantasma (Vulkan + OpenGL)** | **[Plan maestro](plans/pending/120fps-smooth-no-ghosting-plan.md)** |
| Assets | [Inventario](notes/assets.md) |
| Herramientas: uso pertinente e historial de efectividad | [Criterios y logs individuales](notes/assets.md#historial-por-herramienta-y-pertinencia) |
| Auditoría documental | [Resultados](notes/documentation-audit.md) |
| Revisión en frío antes de cerrar (Goldfish) | [Procedimiento](notes/goldfish-review.md) |

`notes/archive/` y `docs/archive/` conservan originales no certificados como receta
actual. Abrirlos solo para una evidencia/decisión concreta. No generalizar Heat
ni declarar Strike aceptado: su fidelidad/matriz/fever siguen pendientes.
- [Move viewer / editor](notes/move-viewer.md)
