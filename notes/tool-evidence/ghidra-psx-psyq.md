# ghidra-psx-psyq tool evidence

## 20261201-ghidra-pose — tabla de requests y decompilación no disponible
- Propósito: Pose durante el anuncio del ganador, Gas-O BAG1 B/Heat BAG2.
- Entorno: sesión existente, main JP `SLPM_862.19`, SHA256
  `ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe`.
- MCP: `get_program_info`; `read_memory(8005181C,16)` y
  `read_memory(80051880,12)` válidas. Esta última devuelve
  `ff 43 44 48 49 ff 47 45 46 ff 4a ff`:101→67,102→68,106→71.
- Fallos: nombreFUN_8002D85C y direcciones8002D818/8002A090 devolvieron
  FUNCTION_NOT_FOUND; búsqueda de funciones con filtro2a0 vacía. Una repetición
  sin prefijo0x tampoco resolvió8002A090; no es una solución. Sin modificaciones
  a análisis, sesiones ni configuración. Overlay005 no analizado por MCP aquí.
- Contraste independiente: bytes del main extraído coinciden; trace de
  float-ready-snap-01 confirma requests101/106 y slots67/71.
- Dictamen: útil para tabla; inconcluso para la regla nativa de cierre. Tiempo,
  ahorro y rework no medidos. Siguiente: localizar análisis del overlay existente,
  no presentar las decompilaciones fallidas como prueba de su lógica.

Entradas hasta 2026-11-30: [archive/ghidra-psx-psyq-to-20261130.md](archive/ghidra-psx-psyq-to-20261130.md) (rotado por superar 20 KB).

## 20261201-ghidra-001 — selector Frida/Comet, tablas de retrato y escenario
- Tipo: uso real; consulta acotada del helper nativo, sin modificar el proyecto Ghidra.
- Entorno: Ghidra 12.1.4 instalado, MCP de la sesión existente. `get_program_info` confirmó `SLPM_862.19`, PSX LE32, SHA `ea5a1668…`; ejecutable principal JP, no overlay007.
- Consultas: `decompile_function_by_address` en `0x8003160C` devolvió `FUNCTION_NOT_FOUND`; no se repitió como si fuese una función definida. `read_memory` en `0x8003160C`, longitud96, sí devolvió bytes completos. La ausencia de definición en Ghidra no prueba ausencia del helper.
- Evidencia complementaria: `_work/frida/phase5/stage-portrait-destination-proof.txt`, overlay JP007 SHA `e4de48f63850d9728bec04c02fa12519409c6c38773cf0e22b629119591fc9f2`, base `8008F884`, desensamblado Capstone; este overlay no está mapeado en el programa abierto. No se presenta la lectura MCP del main como desensamblado Ghidra del overlay.
- Contraste: loader de retratos y llamadas de entrada stage contrastados en bytes del overlay; regresión por coordenadas VRAM RED/GREEN y 25 tests host. Validación grabada del cambio aún en curso al registrar esta entrada.
- Dictamen: **inconcluso para decompilar el helper**; útil para confirmar programa y leer su entrada sin inventar definición. El hallazgo causal de las tablas procede del overlay, no de esa decompilación fallida.
- Medición: tiempos de consultas/preparación/revisión no medidos; ahorro no medido. Siguiente: conservar sesión y evidencia; no redefinir funciones ni importar overlays solo para repetir este chequeo.
