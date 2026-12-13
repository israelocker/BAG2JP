---
id: graphics-configurator-audio-plan
title: "Plan de trabajo: Audio Auténtico de Bust A Groove 2 y Botón de Sonido en BAG2JP_Config.exe"
status: pending
continues: "plans/pending/graphics-configurator-ui-plan.md"
created: "2026-12-04"
updated: "2026-12-04"
scope: "Añadir botón de sonido (ON/MUTE) y audio auténtico extraído de Bust A Groove 2 (sonido/música de entrada al menú principal, SFX real de navegación de menú al pasar el mouse/teclado, y SFX real de carga de Memory Card al pulsar Autodetectar y Guardar) embebido en BAG2JP_Config.exe."
target_install: "D:/Games/Bust A Groove 2 (Japan)/BAG2JP-perf-next"
---

# Plan de trabajo: Audio Auténtico de *Bust A Groove 2* + Botón de Sonido en `BAG2JP_Config.exe`

> **Objetivo:** dar vida al configurador gráfico `BAG2JP_Config.exe` con los **sonidos reales originales de *Bust A Groove 2*** (NO tonos sintéticos genéricos):
> 1. **Botón de sonido (`ON` / `MUTE`)** en el encabezado con la estética pop-art *Bust A Groove 2* (atajo tecla `M`, preferencia recordada entre sesiones, activo por defecto).
> 2. **Audio al ingresar al menú principal del juego:** reproducción automática al abrir el configurador (música de fondo del menú principal en bucle limpio + efecto de entrada si aplica, con fade-in suave y pausa/fade-out al lanzar el juego o silenciar).
> 3. **Sonido real de navegación de opciones del menú:** suena al pasar el mouse (`pointerenter`) o mover el foco con teclado (`Tab` / flechas) sobre las tarjetas de calidad, selector de motor, switch y botones principales (con anti-spam / cooldown fino).
> 4. **Sonido real de cargar partida de Memory Card:** suena al pulsar **«Autodetectar equipo»**, **«Guardar»** y **«Guardar y Jugar»** (esperando lo justo para que se escuche completo antes de cerrar y lanzar `BAG2JP.exe`).
>
> **Lee las secciones 0 a 5 completas antes de tocar archivos o ejecutar comandos.**

---

## 0. Hallazgos previos ya verificados y reglas obligatorias

### 0.1 Dónde viven los audios reales de *Bust A Groove 2* en el repositorio
Una auditoría de solo lectura ya ubicó las fuentes exactas dentro de `D:\Dev\Recomp\BAG2JP\`:
1. **Bancos SEDT/VAB del sistema y menú (PS1 SPU ADPCM):**
   - `D:\Dev\Recomp\BAG2JP\assets\archive\system\001\000.sedt` (`75 712` bytes: 25 programas, cues `0x0000..0x0018`, 14 muestras ADPCM).
   - `D:\Dev\Recomp\BAG2JP\assets\archive\system\012\000.sedt` (`30 440` bytes: 4 programas, cues `0x0200..0x0203`, `center=82`, tasa efectiva `~12 375 Hz` con `note=60` vía `SsPitchFromNote`):
     - Correlación inicial contra la grabación real `_work/recordings/fbc-final-versus/process_audio.f32` mostró impactos directos en los instantes del menú: `0x0200` (`t=30.90s`, menú principal), `0x0201` (`t=37.00s`, selección), `0x0203` (`t=26.93s`, entrada título→menú).
   - Decodificador PS-ADPCM y lector SEDT ya disponibles en Python: `tools/bag1import/preserve_announcer.py` (`banks`, `cue_records`) y `tools/bag1import/vab_budget.py` (`decode_adpcm`, fórmula `SsPitchFromNote`: `44100 * 2^((note - (center - shift/128)) / 12)`).
2. **Pistas de música de menú (XA decodificadas en `assets/music/`):**
   - `assets/music/bust2_02_ch4.wav` (correlación máxima con el **Menú Principal** en `fbc-final-versus` `t=28..37s`).
   - `assets/music/bust2_02_ch5.wav` (correlación `0.93` con **Character Select** `t=42..48s`).
   - `assets/music/bust2_02_ch6.wav`, `bust2_02_ch7.wav`, `assets/music/bust2_03_ch0.wav`, `assets/music/bust2_04_ch6.wav` (capas/pantallas complementarias de menú).
3. **Referencia de audio real grabado en vivo:**
   - `_work/recordings/fbc-final-versus/process_audio.f32` (`44.1 kHz`, stereo float32) contiene el arranque real → Título → Menú Principal (`t=26..37s`) → navegación → Selector (`t=40s+`).

### 0.2 Reglas innegociables
- **Ghidra MCP obligatorio en Fase 1 (`AGENTS.md`):** como vamos a confirmar qué **cue ID exacto** de `SEDT` llama el juego al (a) entrar al menú principal, (b) navegar por las opciones del menú y (c) cargar una partida de la Memory Card (`FUN_8002E2D0` en `SLPM_862.19` y módulo de menú `system/002.dbi`), **DEBE verificarse con Ghidra MCP** (llamando a `get_program_info`; si Ghidra está cerrado, arrancarlo según `notes/assets.md` § "Arranque de Ghidra" — nunca adivinar el cue ID de Memory Card sin confirmarlo en código/SPU!).
- **Aislamiento estricto:** trabajar únicamente en `D:\Dev\Recomp\BAG2JP\tools\graphics_configurator\`, evidencias en `_work/graphics-configurator/phase-e-audio/` y pruebas en `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next`. **PROHIBIDO tocar `BAG2JP-win`, `BAG2JP-exp-8mb`, `BAG2JP-codex-build` ni los archivos originales de `assets/`.**
- **100 % standalone y ligero:** todo el audio va embebido como recursos Win32 (`RCDATA`) dentro de `BAG2JP_Config.exe` (sin archivos sueltos obligatorios junto al `.exe`, sin internet, manteniendo el `.exe` total `< 3 MB`).
- **Lanzamiento GUI en Windows (`user_global`):** lanzar siempre `BAG2JP_Config.exe` y `BAG2JP.exe` con `D:\Dev\interactive-launcher\Invoke-Interactive.ps1`.
- **No romper nada existente:** preservar 100 % de los presets, autodetección, sincronización `recomp-ui`, `mods/state.toml` LF + invariante 8 MB RAM, `external_frame_gen` y la estética pop-art *Bust A Groove 2*.

---

## 1. FASE 1 — Identificación Exacta (Ghidra MCP + SPU) y Extracción Limpia de los Audios Reales

**Objetivo:** identificar con 100 % de certeza (cero suposiciones) los **3/4 audios exactos del juego** y exportarlos limpios y optimizados para `tools/graphics_configurator/assets/audio/`.

### Pasos exactos de Fase 1
1. **Verificación en Ghidra MCP (`SLPM_862.19` y/o `system/002.dbi`):**
   - Llamar a `get_program_info` (si Ghidra está cerrado, abrir `D:/Dev/Tools/ghidra_12.1.4_PUBLIC/ghidraRun.bat D:/Dev/Recomp/BAG2JP/ghidra/BAG2JP.gpr` con `Invoke-Interactive.ps1` y verificar MCP).
   - Inspeccionar las llamadas a `FUN_8002E2D0` (reproductor de cues SEDT, documentado en `tools/bag1import/rebase_cues.py:4`) en el flujo de:
     1. **Entrada al menú principal** (transición Title → Main Menu: verificar tanto el cue SEDT de entrada — p. ej. `0x0203` — como el canal XA exacto de BGM del menú principal `BUST2_02` `ch4`).
     2. **Navegación por las opciones del menú principal** (confirmar cue exacto de cursor arriba/abajo, p. ej. `0x0200` o el cue de `system/001/000.sedt`, y la nota MIDI exacta que se pasa a `SsPitchFromNote`).
     3. **Carga de partida de la Memory Card** (localizar la rutina de `MEMORY CARD` / `LOAD` y confirmar el cue ID exacto de `system/001/000.sedt` o `system/012/000.sedt` que dispara al cargar/completar carga de Memory Card!).
   - *(Contraste opcional adicional si hace falta)*: lanzar `BAG2JP.exe` en `BAG2JP-perf-next` con una grabación corta o traza de `FUN_8002E2D0` entrando a Options → Memory Card → Load para confirmar al 100 % la coincidencia de onda con el clip decodificado del SEDT!
2. **Script reproducible de extracción (`tools/graphics_configurator/scripts/extract_game_audio.py`):**
   - Leer las fuentes originales (solo lectura) en `assets/archive/system/` y `assets/music/`.
   - **Decodificar los SFX SEDT exactos** con `decode_adpcm()` a su pitch nativo exacto (`SsPitchFromNote`, 44.1 kHz mono 16-bit), recortar silencios de cola innecesarios (fade-out limpio de 5 ms sin clic) y normalizar picos a `-3 dBFS` con `ffmpeg-skill` / `D:\ffmpeg\bin\ffmpeg.exe`:
     - `sfx_menu_enter.ogg` (o `.wav`, `< 35 KB`): sonido al ingresar al menú principal (si existe un jingle/efecto aparte de la BGM).
     - `sfx_menu_nav.ogg` (o `.wav`, `< 25 KB`): sonido al moverse por las opciones del menú.
     - `sfx_memcard_load.ogg` (o `.wav`, `< 45 KB`): sonido real al cargar una partida de la Memory Card.
   - **Preparar la música de fondo del menú principal (`bgm_menu.ogg`):**
     - Extraer de `assets/music/bust2_02_ch4.wav` (verificado por correlación y escucha contra el menú principal real) un **bucle limpio sin salto (`seamless loop`)** en un múltiplo exacto de compases (p. ej. ~32–45 s, o la pista completa si cabe `< 900 KB` en OGG Opus/Vorbis `96 kbps` stereo) con nivelación suave (`-14 a -16 LUFS`, para que los SFX destaquen nítidos encima de la música!).
   - Guardar los 3–4 archivos compactos en `tools/graphics_configurator/ui/audio/` y registrar en `_work/graphics-configurator/phase-e-audio/audio_manifest.json` sus fuentes, cue IDs confirmados en Ghidra, sample rate, duración, pico dB y tamaño en bytes.
   - **Regla de verificación:** inspeccionar los audios extraídos con `ffprobe` / `ffmpeg-skill` (duración, clipping = 0, sin clics de bucle) y confirmar que la suma total de audios embebidos es **`< 1,0 MB`**.

---

## 2. FASE 2 — Integración Win32 / WebView2: Autoplay Inmediato y Recursos Embebidos

**Objetivo:** que WebView2 reproduzca el audio de entrada inmediatamente al abrir `BAG2JP_Config.exe` (sin bloqueo de autoplay del navegador) y sirva los audios 100 % desde recursos embebidos del `.exe`.

### Pasos exactos de Fase 2
1. **Habilitar autoplay sin gesto previo en `tools/graphics_configurator/src/webview_host.cpp`:**
   - Al crear el `CoreWebView2Environment` (`CreateCoreWebView2EnvironmentWithOptions`), construir `CoreWebView2EnvironmentOptions` (o interfaz COM equivalente compatible con `WebView2.h` sin ATL si no se usa WRL) pasando:
     `--autoplay-policy=no-user-gesture-required`
   - Verificar que `CreateCoreWebView2EnvironmentWithOptions` sigue retornando `S_OK` y que el audio puede arrancar en el instante en que termina `init` sin esperar un clic del usuario.
2. **Embeber los archivos de audio en `resources/resource.h` y `resources/app.rc`:**
   - Registrar los recursos `RCDATA`:
     - `IDR_AUDIO_BGM_MENU` (`ui/audio/bgm_menu.ogg`)
     - `IDR_AUDIO_MENU_ENTER` (`ui/audio/sfx_menu_enter.ogg` — si aplica aparte de la BGM)
     - `IDR_AUDIO_MENU_NAV` (`ui/audio/sfx_menu_nav.ogg`)
     - `IDR_AUDIO_MEMCARD_LOAD` (`ui/audio/sfx_memcard_load.ogg`)
   - Servirlos limpiamente desde el interceptor `WebResourceRequested` de `webview_host.cpp` (en el host virtual `https://bag2jp.local/audio/...` con `Content-Type: audio/ogg` o `audio/wav` según el formato elegido — igual que ya se sirven `index.html`, `styles.css` y `app.js`!).
3. **Notificar minimizado / foco de ventana (opcional recomendado):**
   - Si la ventana se minimiza o pierde visibilidad (`document.visibilityState === 'hidden'`), atenuar o pausar suavemente la música de fondo para no molestar en segundo plano, y reanudarla suavemente al volver si el sonido está activo.

---

## 3. FASE 3 — Motor de Audio en Frontend (`ui/audio_engine.js` / `ui/app.js`) y Botón de Sonido Pop-Art

**Objetivo:** ofrecer una experiencia sonora limpia, instantánea y fiel al juego, controlada desde un botón de sonido integrado a la perfección en el diseño *Bust A Groove 2*.

### Pasos exactos de Fase 3
1. **Botón de sonido en el encabezado (`ui/index.html` + `ui/styles.css`):**
   - Añadir en `.top-actions` (justo a la izquierda del botón «Autodetectar equipo», sin provocar wrap ni desbordamiento a `940×700` DIPs / `125 %` DPI):
     - `<button type="button" class="btn btn-sound" id="btnSoundToggle" aria-pressed="true" title="Silenciar sonido (M)">`
     - Icono SVG claro de **altavoz con ondas sonoras** cuando está activo (`Sonido ON`, acento verde lima `#9CE022` / celeste hielo con borde tinta negra `2.5px` y sombra dura `3px 3px 0 #141923`) y **altavoz tachado** cuando está silenciado (`Sonido OFF`, fondo blanco/gris suave con acento rojo sutil).
     - Mantener **cero scrollbars** y alineación perfecta con el resto de la barra superior!
2. **Motor de audio Web Audio API (`ui/audio_engine.js` integrado o en `ui/app.js`):**
   - Precargar y decodificar todos los buffers (`fetch('audio/...')` → `AudioContext.decodeAudioData`) al iniciar la app para garantizar **latencia cero** en cada hover y clic.
   - **Volúmenes equilibrados por canal (`GainNode` maestro + `GainNode` BGM + `GainNode` SFX):**
     - BGM del menú principal: volumen moderado y agradable (`~0.28–0.35`, loop sin cortes, fade-in de `350 ms` al arrancar).
     - SFX (`sfx_menu_enter`, `sfx_menu_nav`, `sfx_memcard_load`): volumen claro y presente (`~0.75–0.85`).
   - **Reglas exactas de disparo de eventos:**
     1. **Al ingresar al configurador:** si `soundEnabled === true`, reproducir el sonido de entrada al menú principal (`sfx_menu_enter` si aplica) + arrancar la música del menú principal (`bgm_menu`) en bucle suave.
     2. **Al pasar el mouse (`pointerenter`) o mover foco por teclado (`focus-visible` / flechas) sobre las opciones interactivas:**
        - Elementos cubiertos: las 5 tarjetas de calidad (`.preset-card`), los botones de motor (`#btnEngineVulkan`, `#btnEngineOpengl`), la fila del switch de Generación de Fotogramas (`.switch-row`), el desplegable de detalle técnico (`#btnToggleDetail`), y los botones de acción (`#btnAutodetect`, `#btnReset`, `#btnSave`, `#btnSaveAndPlay`, botones del modal).
        - Reproducir **`sfx_menu_nav`** (creando un nuevo `AudioBufferSourceNode` por disparo para que nunca se corte bruscamente si pasas el mouse rápido).
        - **Anti-spam:** aplicar un cooldown fino de `45–55 ms` y no re-disparar sobre el mismo elemento hasta salir y volver a entrar (`lastHoveredEl`), evitando doble sonido cuando coinciden hover y foco.
     3. **Al pulsar «Autodetectar equipo» (`#btnAutodetect`) y «Guardar» (`#btnSave`):**
        - Reproducir **`sfx_memcard_load`** (el sonido real de cargar partida de Memory Card!).
     4. **Al pulsar «Guardar y Jugar» (`#btnSaveAndPlay`):**
        - Reproducir **`sfx_memcard_load`** + hacer fade-out rápido (`200 ms`) de `bgm_menu` + esperar **`~400–550 ms`** (suficiente para escuchar el sonido característico de Memory Card sin que se sienta lento) antes de enviar el mensaje `save_and_play` que cierra el configurador y lanza `BAG2JP.exe` — garantizando que la música del configurador **nunca se encime** con la del juego!
     5. **Al pulsar el botón de sonido (`#btnSoundToggle` o tecla `M`):**
        - Alternar `soundEnabled` al instante (muteando suavemente el `masterGain` en `60 ms` y pausando `bgm_menu` si queda en OFF, o reanudando `bgm_menu` + un pequeño `sfx_menu_nav` de confirmación al reactivar ON).
        - Persistir `bag2jp_config_sound_enabled` en `localStorage` (default: `true`).

---

## 4. FASE 4 — Compilación, Pruebas Automatizadas y Validación Visual + Auditiva

**Objetivo:** verificar que todo compila limpio, pesa `< 3 MB`, se ve perfecto en pantalla y suena con los audios reales del juego sin regresiones.

### Pasos exactos de Fase 4
1. **Compilar `BAG2JP_Config.exe` (MSVC x64 Release `/O2 /MT`):**
   - Correr `configurator_tests.exe` (100 % PASS).
   - Comprobar con `dumpbin /dependents` que siguen siendo solo DLLs estándar de Windows (0 dependencias nuevas).
   - Verificar tamaño final de `BAG2JP_Config.exe` (`< 3 MB`).
2. **Prueba visual en `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next`:**
   - Copiar `BAG2JP_Config.exe` a `BAG2JP-perf-next` (sin tocar `BAG2JP-win` ni `BAG2JP-exp-8mb`).
   - Lanzar visiblemente con `D:\Dev\interactive-launcher\Invoke-Interactive.ps1` y capturar capturas en `_work/graphics-configurator/phase-e-audio/`:
     - `01-sound-on.png`: botón de sonido activo en el encabezado (verificar que no rompe la alineación ni añade scrollbars al 125 % DPI).
     - `02-sound-muted.png`: botón de sonido silenciado (`OFF`).
3. **Verificación real de audio (con `process_audio_capture` / grabación breve o medición de salida):**
   - Comprobar en ejecución real que:
     - Al abrir la app con sonido ON hay salida de audio real sin requerir clic previo (`--autoplay-policy=no-user-gesture-required` verificado!).
     - Al pulsar el botón de sonido (o tecla `M`), la salida cae a silencio limpio (`0` clipping, sin pops).
     - Al hacer hover sobre las tarjetas, dispara `sfx_menu_nav`.
     - Al pulsar «Autodetectar equipo» y «Guardar», dispara `sfx_memcard_load`.
     - Al pulsar «Guardar y Jugar», suena `sfx_memcard_load`, se detiene la música del configurador y `BAG2JP.exe` arranca sin solapamiento de audio y preservando `8mb-ram`.
   - Recordar la regla de `AGENTS.md`: la calidad subjetiva final del audio y confirmar que cada clip es exactamente el que el owner recuerda del juego requiere **escucha humana del owner**; entregar también las rutas directas de los 3–4 clips extraídos en `_work/graphics-configurator/phase-e-audio/preview/` para que el owner pueda escucharlos o probar el `.exe` directamente.
4. **Actualizar la Sección 5** y detenerse antes de promover fuera de `BAG2JP-perf-next`.

---

## 5. Estado vivo del plan (actualizar tras cada fase)

| Fase | Estado | Resultado / Verificación | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **Fase 1** Identificar cues exactos en Ghidra MCP (`SLPM_862.19` / `system/002.dbi`) y extraer audios reales de `assets/archive/system/` + `assets/music/` | **COMPLETADA** | Verificado en Ghidra MCP (`SLPM_862.19`, `FUN_8002e2d0` / `FUN_8002e478` / `FUN_80026d80`): `0x0203` entrada menú, `0x0200` navegación cursor (`0x80026F34`/`0x80026FA4`), `0x0201` carga Memory Card (`0x80024B80`/`0x80025C58`/`0x800260FC`/`0x80026BA8`) + `assets/music/bust2_02_ch4.wav`. Extraídos con `extract_game_audio.py`: **421.5 KB** totales (`< 1 MB`). | `_work/graphics-configurator/phase-e-audio/{audio_manifest.json,preview/*}` | Completada. |
| **Fase 2** Autoplay WebView2 (`--autoplay-policy=no-user-gesture-required`) + recursos `RCDATA` embebidos | **COMPLETADA** | `AutoplayEnvOptions` (`--autoplay-policy=no-user-gesture-required`) + host virtual `https://bag2jp.local/*` sirviendo HTML y `audio/*.ogg` directamente desde `RCDATA` vía `SHCreateMemStream`. | `tools/graphics_configurator/src/webview_host.cpp`, `resources/{resource.h,app.rc}` | Completada. |
| **Fase 3** Botón de sonido pop-art BAG2 (`M`) + motor Web Audio API (BGM menú + hover cursor + Memory Card en Autodetectar/Guardar) | **COMPLETADA** | Añadido `#btnSoundToggle` pop-art (`ON`/`OFF`, tecla `M`, `localStorage`), BGM en loop con fade-in/out y atenuación al minimizar, `sfx_menu_nav` en hover/foco (debounce `50 ms`) y `sfx_memcard_load` en Autodetectar, Guardar y Guardar y Jugar (`480 ms` antes de lanzar `BAG2JP.exe`). | `tools/graphics_configurator/ui/{index.html,styles.css,app.js}` | Completada. |
| **Fase 4** Build Release (`< 3 MB`) + validación visual (125 % DPI) y de salida de audio en `BAG2JP-perf-next` | **COMPLETADA** | `BAG2JP_Config.exe` **`1.7 MB`** (`< 3 MB`, cero DLLs externas), `configurator_tests.exe` 100 % PASS, `01-sound-on.png` verificado visualmente al 125 % DPI y app abierta en vivo para escucha humana del owner. | `_work/graphics-configurator/phase-e-audio/{build.log,01-sound-on.png,preview/*}` | **ESPERANDO ESCUCHA HUMANA DEL OWNER** y autorización para promover fuera de `BAG2JP-perf-next`. |
