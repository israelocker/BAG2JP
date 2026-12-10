---
id: frida-import-ledger
title: "Frida (BAG1 → Comet / BAG2JP): estado, evidencia y plantilla"
tags: ["frida", "bag1", "character-import", "stage", "song", "ending"]
summary: "Nota canónica de importación de Frida (Fases 0–6): inventario, contrato de eventos por puntaje de ST_FRIE, tests host, despliegue exp-8mb y límites abiertos."
related: ["plans/pending/frida-import-plan.md", "notes/bag1-stage-song.md", "notes/character-pipeline.md", "notes/gaso-import.md"]
created: "2026-12-10"
updated: "2026-12-10"
edited: "2026-12-10"
doc_kind: ledger
---

# Frida (BAG1 → Comet / BAG2JP)

Plan maestro y detalle por fase: [plans/pending/frida-import-plan.md](../plans/pending/frida-import-plan.md).
Checklist de escenario/canción: [notes/bag1-stage-song.md](bag1-stage-song.md).

## Estado consolidado (2026-12-10)

| Fase | Alcance | Estado | Evidencia principal |
|---|---|---|---|
| Fase 0 | Inventario USA/JP, Ghidra (`0x80055180/258/360`), perfil `tools/bag1import/profiles/frida.json` | **Completa** | DFS `[57,58,129,130]`, modelos `[93,94,165,166]`, stage `199` |
| Fase 1 | Texturas TIM (`m4/m5`), esqueleto (21 nodos primarios), 4 variantes (`A/B × USA/JP`) | **Completa** | `_work/character_import/frida/frida_phase1_sheet.png` |
| Fase 2 | Contrato semántico (`66/101` + visor externo `tools/move_viewer/app.py`) | **Completa** | `tools/bag1import/contracts/frida-animation-contract.json` |
| Fase 3 | 9 DFS/región, DBI Comet, voz/HUD, payload `bag1_alt.bin`, Goldfish | **Completa** | `check_payload_manifest.py` OK (`c45beaff...` en `BAG2JP-exp-8mb`) |
| Fase 4 | Validación en juego grabada (`P1/P2 × A/B`, USA/JP, CAUGHT ambos roles/lados) | **Aceptada (owner 2026-11-28)** | `_work/frida/phase4/evidence-package.md` |
| Fase 5 (UI/Escala) | Identidad HD forzada por lado (Frida/Comet y Gas-O/Bi-O), +4% escala (`4260`), `frida_bag1.png` (`A99FF68C...`), RAM expandida (`0.1.2`) | **Verificada** | `frida-p5-forced-frida-comet-20261201`, `frida-scale-4-01/02` (`accepted: true`) |
| Fase 5 (Escenario/Canción/Ending) | `ST_FRIE.DFS` (stage 199), eventos de puntaje 0..2, FLAC JP + USA (`frida_game_international.flac` desplegado 2026-12-10), `FRIE_END.mpg` (`{93,165}`) | **Host + capturas clave OK; pendiente conformidad final** | `ending-natural-rerun.json` (`accepted: true`), `stage-effects-rerun.json` (`capture_accepted: true`), `35/35` tests `test_frida_*` + `7/7` `test_stage_port` |
| Fase 5b | Auditoría de movimientos (`83/83` Dance View, `6` conflictos resueltos, Fever solo probado) | **Parcial** | `_work/frida/motion-audit/{slot-table,visual-check,conflict-slots-check}.md` |
| Fase 6 | Nota canónica, plantilla validada, cierre de hito | **En cierre** | Esta nota; falta commit local + snapshot tras conformidad del owner |

## Contrato de eventos por puntaje — `ST_FRIE.DFS` (verificado 2026-12-10)

Desensamblado little-endian de `ST_FRIE.DFS` miembro 0 (`0x801DCDF8`, `spimdisasm --endian little`, salida `_work/frida/phase5/regen/st_frie_m0_le/`). Las 9 lecturas de nivel (`0x8006F638` → shim `0x801E0108`) y nivel previo (`0x8006EACC` → shim `0x801E0109`) usan exclusivamente niveles **0, 1 y ≥2**:

| Dirección | Condición | Efecto en `ST_FRIE` |
|---|---|---|
| `0x801DD698` | `level == 1` | Invoca `func_801DD910(0)` ×3 (partículas nivel 1) |
| `0x801DD6CC` | `level >= 2` | Invoca `func_801DD910(1)` ×2 (partículas nivel 2) |
| `0x801DD778` | `level >= 2` | Habilita animación/efecto secundario (`D_801E1584 = 0`) |
| `0x801DE554` | `level > 0` | Incrementa contador de estado `0x0($s1)` |
| `0x801DEC64` | `level == 1` / `== 2` | En `update 0x801DEC24`: modulación por tabla seno `D_8004E114[frame]` |
| `0x801DF8D8 / E0` | `level != prev` | Transición de iluminación/paleta `D_8006EA80` (BAG2 `0x8005F220`) para nivel 1 y nivel ≥2 |
| `0x801DFE0C / 54` | `level == 1` / `>= 2` | Rampa de `D_801E043C` hasta `0x1000` (nivel 1) o `0x2000` (nivel 2) |

Conclusión: `b1s_vblank` en `bag2jp_bag1_stage.c` (que escribe niveles `0 → 1 → 2` en `B1S_SHIM + 8` y deja que el helper DBI actualice `+9`) cubre el contrato completo de `ST_FRIE` sin cambios de C.

## Verificación host y despliegue experimental (2026-12-10)

- `build_stage_package.py --profile frida`: **OK**, `449.428 B`, `unmapped_calls: []`, `relocations: {jal: 103, pairs: 286, data: 0, bone_stride: 3}`, SHA256 `b638aaa3a76520b551fbf51263b50367f8c999459fc17e00996db94a6dd0a403`.
- `tools.test.test_stage_port`: **7/7 OK**.
- Suites Frida (`test_frida_assets`, `test_frida_attack_policy`, `test_frida_ending_guards`, `test_frida_routing`, `test_frida_stage_package`, `test_frida_stage_runtime`, `test_frida_stage_selector`): **35/35 OK** (`38.002 s`).
- `check_payload_manifest.py` en `BAG2JP-exp-8mb`: **1/1 OK** (`c45beaff...`).
- Canción USA (`frida_game_international.flac`, `16.928.391 B`, `44100 Hz`, estéreo, `148.8 s`): copiada y verificada en `BAG2JP-exp-8mb/mods/bundled/bag2jp.feature.bag1-content/1.0.0/bag1_music/`.
- `frida_bag1.png` (`A99FF68C...`): confirmado distinto de `heat_bag2.png` (`1B646F4B...`).
- `bag2jp.experimental.expanded-ram/1.0.0/manifest.toml`: presente en `BAG2JP-exp-8mb`.

## Retrospectiva de plantilla (Fase 6)

- **100 % genérico (reutilizable por perfil):** `build_stage_package.py`, `port_bag1_stage.py`, `make_alt_entries_exact.py`, `check_payload_manifest.py`, `b1s_vblank` (niveles `0..2`), `bag2jp_bag1_endings.c` (fila de tabla), `bag2jp_bag1_stage.c` (fila `B1MusicProfile`), y la suite `test_frida_*` como patrón de regresión.
- **Excepciones específicas de Frida:** `+4%` escala (`4260` en `bag2jp_bag1_versions.c`), identidad HD forzada por lado en `bag2jp_charsel_popup.c` (compartida con Gas-O), y `slot_map` nativo del DBI BAG1 (`nodos 13,14 = 255`, `15..20 → 13..18`).

## Límites abiertos / pendientes para aceptación global

1. **Campaña:** `campaign-recapture-rerun.json` quedó con `capture_accepted: False` (jitter); falta recaptura limpia si se requiere aceptación formal de campaña.
2. **Fase 5b:** Fever dúo real (tipos `10/14`) sin prueba en ejecución; revisión visual pendiente en los slots `unresolved` (`30`) / `no_request` (`9`).
3. **Cierre de hito:** commit local + refresco de `BAG2JP-project-snapshot.tar.gz` tras conformidad del owner.
