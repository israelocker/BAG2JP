# 20261130-ghidra-frida-cold-review-001

- Fecha UTC: 2026-11-30. Tipo: uso real, Ghidra MCP de solo lectura.
- Comandos exactos: `get_program_info()`; `read_memory(address="0x80055258",length=32)`.
- Entradas: SLPM_862.19 JP main, SHA256 `ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe`; consulta del ejecutable principal, no ST_FRIE overlay.
- Resultado: PSX LE32 confirmado; tabla empieza `5f006d005d006f00`, chr2=93. No prueba modelo165 ni apariencia de trajeB por sí sola.
- Contraste independiente: alt_index filas93/165 chr2 kind0 y patrón+72 de otros perfiles. Evidencia y límites: `_work/frida/phase5/cold-review.md`; hashes en `cold-review-evidence/inputs.json` y copias exactas en `inputs/`.
- Dictamen: útil / buenos resultados para identificar modelo normal, no aceptación de ending. Tiempo ejecución/preparación/revisión/retrabajo/referencia y ahorro no medidos.
- Siguiente: implementar corrección del defecto host de identidad reproducido en el harness; posterior verificación por el agente responsable.
- Incidencia de herramienta: intento posterior de shell para agrupar snapshot y append rechazado por portable shell scanner (`invalid-structure`), sin ejecución; snapshot realizado mediante llamada separada, registro conservado aquí sin alterar historial previo.

## 20261130-frida-host-bridge-regression-001
- Tipo: uso real host; Python3.13 unittest, local-vibes qwen3-coder:30b (serial, sin GPU competidora durante juego).
- Entradas: helper SHA256 fe269689be84567a86cbe88235b8914e535013468893f564c6045905938928c7; copias/hashes de7inputs `_work/goldfish/frida-host-bridge-inputs/hashes.json`. Región/módulo no aplica a la corrección host.
- Comandos: `py -3.13 -B -m unittest -v tools.test.test_historical_card_bridge`; `py -3.13 -B _work/gaso/test_capture_sign_gpu.py`; import caller run_clean_trace_session.
- Resultado: RED AttributeError GAME; segundo RED autospec TypeError timeout; finales4+9OK, caller import OK. Una prueba existente falló inicialmente por fixture sin settings y se corrigió explícitamente. No globals de compatibilidad/framework ni rutas nuevas. Registros bridge-*.log en `_work/frida/phase5/`.
- Review:2loops iniciales y1final. A útil sin bloqueo; B contraproducente, tres afirmaciones refutadas por código/tests; final útil sin hallazgo concreto, omitió disclaimer pedido (registrado, no aprobación). Triaje `_work/goldfish/frida-host-bridge-verdict.md`; respuestas crudas en transcript, resumen en disco.
- Contraste independiente: tests reales, autospec de API actual y defaults explícitos. Preflight20261130T043913019358Z passed/0.328s;56sources matching,0drift; no rebuild para host.
- Dictamen útil para desbloquear import y timeout; no aceptación in-game. Tiempo total/retrabajo/ahorro no medidos. Siguiente: ensayo fresh-boot con grabación y restauración; sin PST.
Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

### Seguimiento host bridge (2026-11-30 UTC)
- `bridge-timeout-global-red.log`: ejecución en memoria del helper original con solo GAME retirado reproduce AttributeError TIMEOUT, sin editar helper vivo.
- `py -3.13 -B -m unittest tools.test.test_versus_session_config tools.test.test_versus_session_env tools.test.test_versus_navigation`:110tests/6.499s,109OK/1fallo. Expectativa vieja de allowlist no contempla CAMPAIGN_RIVAL/EPC_PROBE del API actual; ni test/API fueron modificados en este task. No suite verde global, no arreglo fuera de alcance. Log `bridge-related-host-tests.log`.
- Capturas d/e ya accepted:true/process; errores de caller serialización/revisión resueltos usando APIs existentes.8capturas e revisadas visualmente y vinculadas a hashes/digest (`reviewed-calibration.json`). No bypass del guard ni cambio runtime.
