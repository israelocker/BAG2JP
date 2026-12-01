# capstone tool evidence

Entradas hasta 2026-11-30: [archive/capstone-to-20261130.md](archive/capstone-to-20261130.md) (rotado por superar 20 KB).

## 20261201-capstone-001 — distinguir retratos de miniatura de escenario
- Tipo: uso real, suplemento de Ghidra MCP, no sustitución.
- Versión: Python3.13 / Capstone5.0.7, MIPS32 LE. Comando `py -3.13 _work/frida/phase5/prove_stage_portrait_destination.py`; evidencia guardada en `stage-portrait-destination-proof.txt` del mismo directorio, 284 líneas.
- Entrada: `assets/archive/system/007.dbi`, JP, SHA `e4de48f63850d9728bec04c02fa12519409c6c38773cf0e22b629119591fc9f2`, base verificada `8008F884`. No modifica código ni datos de entrada.
- Hallazgo: transición `80090644/8009064C` llama al loader `80092318`, que usa tabla `80096438`, origen por `chr*48+18` y destino por `side*48+20`. Loader `800923D0` usa `800967C8` por selector de escenario `+1D`, no por personaje. El cambio de tabla del plugin en fase>=2 confundía ambas responsabilidades.
- Contraste independiente: lecturas live ya mostraban CLUT de retrato240/248 y rectas de la otra tabla511/0; el monitor HD confirmó cambio Frida→Comet manteniendo versión[1,0]. Regresión nueva reproduce el fallo en VRAM por coordenadas (RED) y pasa tras conservar tabla de retratos (25 tests GREEN). Pruebas grabadas del candidato pendientes al registrar.
- Dictamen: **útil** para localizar la causa concreta; no demuestra por sí solo corrección visual ni eficacia general en overlays. MCP main confirmado y lectura acotada del helper realizada, con limitación de overlay no mapeado declarada.
- Medición: extracción/revisión y referencia no cronometradas; ahorro no medido. Siguiente: reutilizar bytes/prueba mientras SHA no cambie; validar visualmente los dos pares sin nueva búsqueda idéntica.

## 20261201-capstone-002 — límite del hallazgo anterior, no causa suficiente
- Tipo: contraste posterior de `20261201-capstone-001`, sin repetir desensamblado. Misma entrada/herramienta.
- Resultado: corregir el uso de tabla según esos loaders **no resolvió** los retratos en stage-select. Toma `frida-p5-stage-table-frida-comet-20261201` accepted:true, vídeo89,1s dos Comet,142,3s dos Frida al invertir; retorno a personajes correcto. Cinco copias VRAM y16muestras por punto confirman ambos marcadores iguales en escenario; versiones lógicas distintas.
- Evidencia independiente: `_work/frida/phase5/frida-p5-stage-table-frida-comet-20261201/{failure-review.json,failure-review.jpg,stage-check-summary.json}`, vídeo en `_work/recordings/` con el mismo tag; runtime8CA93699/fuente8F71A782, restauración verificada.
- Dictamen: útil para distinguir tablas y un defecto concreto, **insuficiente para explicar/corregir todo el fallo**; no llamar causa raíz cerrada. El arnés25PASS no representa toda la transferencia nativa que sigue ocurriendo en runtime. No se altera la entrada anterior ni se oculta la prueba adversa.
- Medición: ahorro no medido. Decisión: detener este ciclo como pidió el owner; no ejecutar la segunda pareja ni añadir otra corrección por inercia.
