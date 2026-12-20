# Tarea pendiente: suite de tests con línea base fiable (owner 2026-11-30)

- Objetivo: que verde/rojo vuelva a significar algo y no haya que justificar a mano
  fallos antiguos en cada ciclo.
- Aceptación: la suite completa termina en verde salvo excepciones listadas; un fallo
  nuevo la pone en rojo. Un fallo que sea bug real del juego va al owner, no a excepciones.

## Estado 2026-11-30

- (1) Hecho: `tools/test/stage_select/run.sh` compila y pasa. `test_stage_version.c` era
  anterior a la regla de espejo (`bag2jp_bag1_versions.c:163-167`); el stub ahora pone P2
  distinto. Código del mod sin cambios.
- (2) Hecho: `charsel_preview_harness.c` define `psx_mod_write_word`;
  `test_bag1_visual_regions.py` extrae solo el enrutado regional y sigue el offset BAG2
  reubicado (cambio del visor 2026-11-21). 21 tests OK.
- (3) Clasificado, no movido aún a excepciones. Suite actual
  (`py -3.13 -m unittest discover -s tools/test -p "test_*.py"`): 879 tests, 24 failures,
  33 errors. Log `_work/audit/full-suite-20261130.log`, causas `_work/audit/full-suite-causes.txt`.
  La lista de 32 del JSON antiguo está obsoleta.

| Grupo | Tests | Causa | Clase |
|---|---|---|---|
| test_gaso_tank (10) | cap 22 px más alto, geometría de burbuja | trabajo en curso de la rama `fix/gaso-tank-anchor` | WIP ajeno; esperar a esa sesión |
| test_strike_costume_assets (9), test_strike_texture_contract (4), test_strike_bag1_fx (2), test_heat_costume_assets (4), test_heat_announcer (4), test_heat_dbi_face_patch (4) | KeyError en entradas (59, 60, 109, 110, 131, 132, 146, 167, 181, 182…) | el payload/paquete actual no contiene esas entradas: datos regenerados o ausentes | entorno/datos; revisar con el generador de paquetes |
| test_bag2_record (6) | `tools.recording_font` no existe en la config temporal | fixture sin la fuente tras la migración a config central | test desfasado |
| test_attack_trace_callback (5), test_mod_instruction_sites (2) | trace desactivado aún emite; sitios de anim-trace sin opt-in | ediciones sin commit en `bag2jp.debug.anim-trace` | WIP ajeno (debug) |
| test_gaso_caught_runtime (4), test_caught_bank (1), test_caught_entry (1, setUpClass no compila) | aserciones de lookup/rechazo CAUGHT | código runtime CAUGHT modificado sin commit | posible bug real: revisar antes de excepcionar |
| test_versus_session_env (1) | allowlist con elementos extra | config de entorno cambiada | test o config desfasado |

- Siguiente: arreglar `test_bag2_record` (fixture de fuente) y decidir CAUGHT/payload
  cuando las sesiones dueñas cierren; después crear la lista de excepciones versionada.
