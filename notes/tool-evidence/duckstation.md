# DuckStation — historial de ensayos acotados

## 20261129-duckstation-001 — 2026-11-29 UTC — Frida DODGE nativo
- Tipo: arranque y uso real de diagnóstico, sin aceptación del movimiento.
- Versión/entorno: portable instalado 0.1.12442; ejecutable en `C:/Users/israe/Documents/Codex/2026-10-30/ho/work/bag1-reference/emulator/duckstation-qt-x64-ReleaseLTCG.exe`. Scripts exactos conservados en `_work/frida/motion-audit/`: `start_native_dodge_probe.py`, `probe_native_actor.py`, `send_native_probe.py`, `native_probe_pad_server.py` y `native_probe_pad_slow.py`.
- Entradas: BAG1 JP `SLPS_012.32`; comparación de 32 bytes RAM `8002e224` contra el payload original desde archivo +0x800/base 80010000. Tarjetas originales aisladas mediante copias; hashes/restauración en `local-frame-alignment.md` del mismo directorio.
- Resultado: ayuda expiró sin salida; primer arranque falló por plataforma Qt. `QT_QPA_PLATFORM_PLUGIN_PATH=<emulator>/QtPlugins/platforms` en el proceso resolvió el arranque, sin instalar componentes. GDB2345 respondió y los bytes coincidieron. La navegación posterior no alcanzó Frida Dance View: muestras de Practice/Kelly y combate Pinky no son evidencia de Frida. Pulsos 35/100/150 ms, escritura atómica con confirmación y otra copia de tarjeta no resolvieron la navegación. No se identificó su causa; no afirmar bloqueo del menú por partida.
- Evidencia: capturas `native-*-small.png`, `native-live-check/`, `native-actor-probe.json` y scripts/logs en el directorio de tarea. La captura auxiliar sin audio/manifest es solo diagnóstico, no validación en juego.
- Contraste independiente: bytes originales JP comprobados; falta cadencia local nativa DODGE. El WATCH BAG2 sí tiene tomas aceptadas, pero no completa este contraste.
- Dictamen: inconcluso para cadencia; los reintentos de navegación fueron contraproducentes. Configuración portable restaurada SHA256 `a87dd9de3a26b9334a93fea59189ec7afa59e3feddf04f7020ace6807a2a83e5`; tarjetas originales sin cambios. Todos los procesos de la tarea cerrados.
- Medición: tiempo total/retrabajo y ahorro no medidos; no atribuir ahorro.
- Siguiente paso: contrastar autoridades de velocidad en código; no repetir navegación ciega ni las 66 grabaciones.
- Consulta documental auxiliar: Context7 `/stenzek/duckstation` devolvió información ImGui irrelevante para GDB. El fallback oficial `https://raw.githubusercontent.com/stenzek/duckstation/master/src/core/settings.cpp` confirmó `[Debug] EnableGDBServer` y `GDBServerPort`; upstream actual no prueba la versión instalada. La conexión efectiva fue la verificación práctica.

## 20261202-duckstation-002 — 2026-12-02 — medición de rendimiento con autoplay por cheat (BAG2)
- Tipo: primer uso práctico del servidor MCP (create_cheat, boot_game, press_button, read_memory, take_screenshot).
- Versión/entorno: `D:/Dev/Tools/ps1-community/duckstation-mcp-20261201/` (build no oficial), MCP 127.0.0.1:2347; cliente `tools/test/duckstation_mcp.py`.
- Entradas: SLPM-86219; cheat GameShark `tools/test/duckstation_autoplay.cht` (words de 005.dbi verificados con capstone sobre `_work/game/jp005.bin`).
- Resultado: autoplay de campaña funcional (captura Heat vs Comet con combos). `create_cheat` requiere `type="Gameshark"`; `toggle_cheat` requiere `gamesettings/SLPM-86219.ini`; el modal "Unofficial Build Warning" se acepta por UI Automation (Enter cierra la app). Navegación por RAM (`_work/perf-compare/duck_nav.py`) sí funcionó, a diferencia de 001.
- Evidencia: `_work/perf-compare/report.md` (150 s: default 13.9 % de 1 núcleo, igualada 17.3 %).
- Contraste: el cheat anula también los fallos de la CPU rival (el mod del port solo los del humano).
- Dictamen: útil. settings.ini restaurado (SHA256 6B25CDFE… verificado); archivos temporales eliminados.
- Medición: tiempo no medido.
- Siguiente paso: reutilizar cheat y duck_nav.py en comparaciones futuras.

## 20261211-duckstation-003 antibias campaign takes (Heat vs Comet)
- Purpose: antibias A/V parity DuckStation vs port (plans/pending/antibias-duckstation-vs-port-recording-plan.md).
- Tool: duckstation-mcp 1.1.0 over HTTP JSON-RPC 127.0.0.1:2347/mcp (single session; heartbeat shares it under lock); cheat needs gamesettings/SLPM-86219.ini [Cheats] before boot_game.
- Findings: menuprincipal.sav (DUCC) rejected by this build -> cold boot. Campaign rival is rand() (0x8005E6A4); takes abort at root15+3s unless ==2 (Comet). The 1P cheat also cancels CPU rival misses -> Heat loses in DuckStation, wins in port (post-song not comparable).
- Evidence: _work/recordings/duck-A18 (accepted, 3620 hb, 0 dropped) vs port-B4 (accepted); _work/antibias/report.md: song offset 17.24 s, local drift ~800-900 ppm with 60-80 ms jumps (not attributed), LUFS port +0.37 LU, 11-20 kHz -1 dB port.
- Outcome: useful. Time ~3 h including 17 failed/aborted takes. Next: owner conformity; 2P both-autoplay needs a DuckStation 2P cheat (not built).

## 20261213-duckstation-004 - 2026-12-13 - MCP server startup: Unofficial Build Warning
- Purpose: start the DuckStation MCP server myself (owner asked); record the startup gotcha.
- Tool: duckstation-mcp 1.1.0 build at D:/Dev/Tools/ps1-community/duckstation-mcp-20261201; settings.ini EnableMCPServer=true, MCPServerPort=2347 (the MCP server is built into duckstation-qt-x64-ReleaseLTCG.exe; no separate binary).
- Finding (owner instruction 2026-12-13): every launch of this unofficial build shows the modal "Unofficial Build Warning" ("Do you want to exit and open this page now?"). Its buttons stay disabled until the 10 s counter passes. When it appears again: wait out the 10 seconds, then click **No** (and tick "No mostrar de nuevo" if possible). Never send Return/Enter and never click Si/OK: that closes DuckStation. While the dialog is open, port 2347 does not listen.
- Result: after dismissing the dialog, MCP listens on 127.0.0.1:2347 (Test-NetConnection True); client tools/test/duckstation_mcp.py; boot_game of SLPM-86219 and read_memory 0x8005D3D0 (16 bytes) verified.
- Next: keep this dialog handling for every future DuckStation launch.
