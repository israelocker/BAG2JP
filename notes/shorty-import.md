---
id: shorty-import-ledger
title: "Shorty (BAG1 → Shorty / BAG2JP): estado, evidencia y avances"
tags: ["shorty", "bag1", "character-import", "stage", "song", "ending"]
summary: "Nota canónica de importación de Shorty (Fases 0–3 completas con Goldfish PASS y despliegue en BAG2JP-exp-8mb; Fases 4–6 en progreso)."
related: ["plans/pending/shorty-import-plan.md", "notes/frida-import.md", "notes/character-pipeline.md"]
created: "2026-12-10"
updated: "2026-12-10"
edited: "2026-12-10"
doc_kind: ledger
---

# Shorty (BAG1 → Shorty / BAG2JP)

Plan maestro: [plans/pending/shorty-import-plan.md](../plans/pending/shorty-import-plan.md).
Plantilla de referencia: [notes/frida-import.md](frida-import.md).

## Estado consolidado (2026-12-10)

| Fase | Alcance | Estado | Evidencia principal |
|---|---|---|---|
| Fase 0 | Inventario USA/JP, Ghidra (`SLPM_862.19` `0x8005510C/180/258/360`), `slot_map` DBI BAG1, auditoría de Colombo (`m2`), perfil `tools/bag1import/profiles/shorty.json` | **Completa** | `cid=5`, `packs_a=[71,72]`, `packs_b=[143,144]`, `models_a=[107,108]`, `models_b=[179,180]`, `stage=208`, `fever=[31,49]`; `model_bag1_to_bag2.py` 0 bytes sobrantes en 4 variantes + Colombo |
| Fase 1 | Texturas TIM (`m4/m5` 256×256 4 bpp) y hoja de 4 variantes (`A/B × USA/JP`) | **Completa** | `_work/character_import/shorty/shorty_phase1_sheet.png`, `_work/character_import/shorty/phase1_contract.json` |
| Fase 2 | Política y contrato semántico (`84` animaciones fuente → `99` slots activos, `298,392 B`), cues rebased a `0x6500` | **Completa** | `tools/bag1import/profiles/shorty-animation-policy.json`, `tools/bag1import/contracts/shorty-animation-contract.json`, `_work/character_import/shorty/001_remapped.bin` |
| Fase 3 | 9 DFS USA + 9 DFS JP (Colombo `m2/m3` preservado), DBI `init` (`0x258C`, 520 B), `shorty_p1/p2` en runtime + `manifest.toml`, anexado a `bag1_alt.bin`, build Windows + despliegue `BAG2JP-exp-8mb` | **Completa (Goldfish PASS)** | `bag1_alt.bin` `13,119,488 → 16,168,960 B` (`tag=0x2FC7BE43u`), `test_shorty_assets.py` 3/3 OK, `check_payload_manifest.py` 4/4 OK, `BAG2JP.exe` compilado en 40.9 s, `expanded-ram` preservado |
| Fase 4 | Validación en juego grabada (`BAG2JP-exp-8mb`) | **Pendiente** | Bloqueo temporal en `versus_session.py`: calibración obsoleta tras nuevo hash de `BAG2JP.exe`; requiere recalibrar o grabar directo con `bag2_record.py` |
| Fase 5 | Escenario (`ST_SYOW.DFS`), canción (JP+USA FLAC), ending (`SOTY_END.mpg`) y auditoría de movimientos | **Escenario + Canción + Ending + Miniatura + 5b completos en host** | `ST_SYOW.DFS` (`entry 208`, `355,052 B`, `unmapped_calls: []`, `jal: 133`, `pairs: 339`, SHA `a23a17f0...`) anexado a `bag1_alt.bin` (`16,525,312 B`, `tag=0x5E7289F6u`); `shorty_bag1.png` (`186×60`, SHA `5ac25572...`, `ST_SEL.BPE` USA miembro 28; 26=Ham, 27=Kelly); `SOTY_END.mpg` (`21.55 s`) + `{5, {107,179}, "SOTY_END.mpg"}`; `shorty_game_{japanese,international}.flac` (`149 s` con guarda `b1s_is_shorty_bag1()`); auditoría 5b `_work/shorty/motion-audit/slot-table.{json,md}` (`101` slots: `99` activos, `2` stubs); `test_shorty_assets` 5/5 + `test_shorty_stage_package` 2/2 + `test_stage_port` 7/7 OK |
| Fase 6 | Cierre de hito, commit local y snapshot | **Pendiente** | Tras completar Fases 4 y 5 |

## Hallazgos clave de Fase 0–3

- **Ghidra (`SLPM_862.19`):** Shorty es `target_character_id = 5`. Vectores DBI `init`: `0x801CE610` (P1) / `0x801D5D50` (P2), offset `0x258C`, longitud `520 B`.
- **`slot_map` nativo (`P_SYOWA1.DFS` m3):**
  - Shorty normal (`0..20`): `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 255, 255, 13, 14, 15, 16, 17, 18]` (nodos `13, 14` = coletas/cabello sin clave, igual que Frida; Shorty BAG2 tenía 3 nodos de cabello `13..15`).
  - Colombo normal (`0..15`): `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 255]`.
- **Colombo (compañero/ratón):** `P_SYOW{A,B}{2,4}.DFS` `m2` (`13,796 B`, 24 nodos, idéntico en A/B/USA/JP). En los DFS de modelo BAG2 (`107, 108, 179, 180`), `build_character_assets.py` preserva `stock_model[2:]` (`002.bin` + `003.bin` de Colombo) para mantener compatibilidad total con el DBI y ataques CAUGHT de Shorty BAG2.
- **Revisión fría Goldfish Fase 3 (2026-12-10):** **PASS** (0 defectos) sobre `bag2jp_bag1_versions.c`, `bag2jp_bag1_alt_index.h`, `manifest.toml` y `build_character_assets.py`.
- **Revisión fría Goldfish Fase 5 (2026-12-10):** `bag2jp_bag1_endings.c` **PASS**; `bag2jp_bag1_stage.c` detectó 2 defectos reales (`b1s_vblank` sin `B1S_SHORTY_STAGE_ID` y `b1n_bag1_name` cayendo a `"bag1_gaso"`), ambos corregidos y cubiertos por `test_shorty_assets.py` (4/4 OK).

## 2026-12-11 Colombo en pecho/salto + escenario 208
- Grabación aceptada _work/recordings/shorty-colombo-row7f (accepted=true). Log: 'shorty side 0 colombo on chest' -> 'on floor'; P1 anim46 en f008897 (fixture de prueba BAG2JP_TEST_P1_ROW7=1, no juego natural).
- Causa de que el gancho del pecho no corriera: 0x8002C6B8 faltaba en [recompiler] mod_instruction_sites (añadido en patches/BAG2JP-game.toml; regeneración aislada _work/shorty/codegen/generate_chest_site.py, solo full_09.c +1 línea).
- Goldfish H3 confirmado y corregido: los descriptores del escenario 208 ya no se ponen a cero en cada vblank (caramelos con textura e iluminación estable).
- Pendiente: conformidad del propietario; Colombo no vuelve al pecho tras el salto; disparo natural de la fila 7 sin probar.

## Cierre 2026-12-11: carrusel, miniatura y autoplay

- Etiqueta del carrusel: `cs_stage_heat_label_hook` (`bag2jp_stage_select.inc`) asumía un nombre nativo de 4 letras (`HEAT`); ahora busca el NUL real (hasta 32 B). Confirmado por el propietario (sin `SHORTY`+`BAG1` encimados).
- Miniatura: `shorty_bag1.png` 186x60 desde `ST_SEL.BPE` USA miembro 28 (`build_stage_previews.py`). Confirmada en juego.
- Autoplay con miss: causa = `game.toml` instalado con `mod_instruction_sites` viejo (solo ejecutable principal). Los fragmentos de overlay compilados en caché (gcc/tcc) solo llaman a ganchos listados, así que autoplay 2P, fumble y carrusel no se ejecutaban. `patches/BAG2JP-game.toml` lleva ahora la lista completa (incl. `0x8009ADF0` juicio por compás, `ap_judge_hook`) y `test_mod_instruction_sites` exige que todo sitio de overlay registrado esté listado. Tras cambiar la lista hay que borrar `cache/SLPM-86219/{gcc,tcc}`.
- Validación: `_work/recordings/shorty-both-colombo5` (accepted) y `-colombo6` (rechazo solo por jitter p99 21 ms): sin miss, Colombo de ambos Shorty salta (fixture `BAG2JP_TEST_P1_ROW7=2`, no juego natural), doble Fever. Propietario conforme.
