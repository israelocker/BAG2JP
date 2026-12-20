---
id: bag2jp-audio-latency
title: "Latencia de audio percibida: cadena del host y compensación de música"
tags: ["diagnostico", "audio", "host", "wasapi", "sonar", "sincronizacion"]
summary: "Medición y diagnóstico de latencia de audio. Caso 2026-12-01: ~0,5 s de retraso con vídeo instantáneo; la causa era SteelSeries Sonar y un reinicio la eliminó. Caso 2026-12-15: desfase música/juego en solos; modelo PS1 frente al port, desglose de la latencia A, tabla de opciones y compensación de la música por la latencia de salida (PSX_AUDIO_SYNC_COMP)."
related: ["notes/assets.md", "notes/online.md", "config/project.toml", "notes/character-import-testing.md"]
created: "2026-12-01"
updated: "2026-12-15"
edited: "2026-12-15"
doc_kind: topic
---

# Latencia de audio percibida

## Caso 2026-12-01 (cerrado)

Síntoma del owner: al interactuar con el menú, el **sonido** llegaba ~0,5 s tarde
mientras la **acción en pantalla era instantánea** ("antes no estaba así").
Esa separación vídeo/audio es el dato que decide el diagnóstico: si el cursor se
mueve al instante, el retraso no está en el pipeline de vídeo ni en el input.

Veredicto: **cadena de audio del host**. Tras reiniciar el PC el retraso
desapareció sin tocar BAG2JP. No se modificó ningún archivo del proyecto ni del
juego durante el diagnóstico.

## Qué se midió y qué descartó

| Comprobación | Resultado | Conclusión |
|---|---|---|
| `bag2jp_perf.log` (1107 muestras) | 60-61 vbl/s, frames 2-6 ms, CPU ~5 %, GPU 3D 5-19 %, peor hueco de muestreo 111 ms | no hay tirón ni frame perdido; descarta 0,5 s dentro del emulador |
| Búferes del runtime | `[audio] buffer_ms = 30` + 1024 muestras SDL (~23 ms); present thread 3 slots | peor caso interno ~120 ms |
| Endpoint del juego (Sonar Gaming) | 8ch / 96 kHz / 32 bit float, búfer 2112 frames = **22,0 ms**, periodo 10 ms (mín. 2 ms) | el lado Windows no aporta 500 ms |
| Endpoint físico (FIIO R7) | 2ch / 176,4 kHz / 32 bit float, búfer 3880 frames = **22,0 ms**, periodo 10 ms (mín. 3 ms) | idem |

Ruta del audio (leída, no supuesta): la asignación por aplicación en
`HKCU\Software\Microsoft\Internet Explorer\LowRegistry\Audio\PolicyConfig\PropertyStore`
apunta todas las copias de `BAG2JP.exe` a `game_topology_speaker`, que resuelve a
**"SteelSeries Sonar - Gaming"** (dispositivo virtual), y Sonar lo reenvía a la
**FIIO R7** (`DEVICE_OUT_PATH = HeadphoneOut`). La configuración de Sonar
(`C:\ProgramData\SteelSeries\GG\apps\sonar\db\database.db`) había cambiado el
2026-11-29 15:04 y el 30/11 por la noche, lo que encaja con "antes no estaba así".
El retraso real vive dentro del mezclador virtual: no aparece en ninguna consulta
de WASAPI (`GetStreamLatency` devuelve 0 y el endpoint no expone `IAudioClock`).

## Procedimiento para la próxima vez

1. Preguntar si el cursor/la acción en pantalla se mueve al instante. Si sí, el
   problema es de audio; no tocar el emulador.
2. Confirmar que el emulador va fino leyendo el final de `bag2jp_perf.log`
   (vbl/s y frames): un retraso de audio no debe producir caídas de frames.
3. Prueba rápida y reversible: cerrar el juego, **Salir** de SteelSeries GG desde
   la bandeja (no solo cerrar la ventana), reabrir el juego y escuchar. Si al
   cerrar Sonar el juego se queda sin sonido, la salida predeterminada de Windows
   también es Sonar: poner la FIIO R7 como predeterminada y repetir.
4. Si persiste, reiniciar Windows (prueba barata; Sonar arranca con la sesión, así
   que si vuelve al abrir GG queda confirmado el culpable).
5. Solo si el retraso persiste sin Sonar y tras reinicio, medir en serio con
   `sonar_roundtrip.py` (abajo).

## Herramientas locales (en `_work/latency/`, ignorado por Git)

- `wasapi_latency.py`: formato de mezcla, periodo de dispositivo, tamaño de búfer
  y `GetStreamLatency` de un endpoint, abriendo un stream compartido temporal sin
  reproducir. Requiere los índices de vtable absolutos (IUnknown ocupa 0-2) y
  `comtypes.CoTaskMemFree` no existe: usar `ole32!CoTaskMemFree`.
- `endpoints.py` / `endpoint_props.py`: listar endpoints de render (id, nombre,
  estado, formato) para localizar el dispositivo físico y su GUID.
- `viddiff.py`: diferencias por fotograma de una secuencia PNG + tiempo relativo a
  un instante de tecla, usando `numpy`/`Pillow`.
- `sonar_roundtrip.py`: medición de ida y vuelta (clic renderizado en el endpoint
  del juego y capturado por loopback en la FIIO). **Sin terminar**: el endpoint
  virtual no expone `IAudioClock` (E_NOINTERFACE 0x80004002), así que hay que
  calcular el instante de reproducción con `GetCurrentPadding` + QPC.
- `lat_test.ps1`, `vidtest.ps1`: captura con PrintWindow y con gdigrab.

Advertencia de método: PrintWindow devuelve fotogramas duplicados o parciales con
GL y no sirve para medir latencia; gdigrab captura el escritorio y puede grabar
otras ventanas del owner (ocurrió), así que no usarlo sin confirmar el foco.

## Caso 2026-12-15: desfase música/juego en los solos (compensación implementada, pendiente de aceptación)

Síntoma del owner: en los solos el juego parece ir **por delante** de la música y
el desfase sobrevive a reiniciar el combate. Requisito del owner: "el juego debe
respetar al audio como master", sin tirones mientras se baila.

### Modelo PS1 frente al port

En la PS1 la CPU y la SPU comparten un solo reloj (33,8688 MHz; 44,1 kHz =
768 ciclos por muestra) y el audio tenía un FIFO hardware mínimo: por diseño no
se podía acumular un desfase entre lo que suena y lo que el juego juzga. El port
tiene **dos relojes independientes** - el compás de frames (16,715 ms/frame,
59,83 Hz medidos) y la tarjeta de sonido (44,1 kHz o la frecuencia del host) -
unidos por búferes de software: anillo de audio (rab/DRC), búfer del dispositivo
SDL, motor WASAPI y mezclador virtual.

### Desglose de la latencia A (salida de audio)

| Componente | Valor | Fuente |
|---|---|---|
| Anillo DRC (`[audio] buffer_ms`) | 40 ms desplegado (45 ms árbol de compilación) | `game.toml` + `PSX_AUDIO_LOG` (fill ~40,0) |
| Dispositivo SDL | 256 frames = **5,8 ms** a 44100 Hz | línea de arranque del runtime |
| Motor WASAPI | periodo ~10 ms | medición 2026-12-01 |
| Mezclador virtual / DAC | no medible | Sonar no expone `IAudioClock`; `GetStreamLatency` = 0 |

Suma visible por software: **45 ms** (anillo 40 + dispositivo 5,8). La latencia de
vídeo V (~2 frames del present ring ≈ 33 ms + salida de pantalla) no la corrige el
compás: retrasar frames retrasa audio y vídeo por igual.

### Medición de extremo a extremo: no factible en este host

La captura por loopback WASAPI devuelve **silencio** en este entorno: tanto el
loopback del proceso del juego (los `process_audio.f32` de `_work/recordings` son
ruido denormal) como el loopback de un pitido de 1 s por `winsound` en el endpoint
por defecto (pico 5,8e-6). No se puede medir la cadena completa por software; lo
que queda medible son los contadores internos (anillo) y los números de
dispositivo, y el juicio final del desfase es del owner por oído.

### Opciones comparadas

| Opción | Latencia esperada | Estabilidad | Riesgo de tirón | Complejidad | Invasión del juego |
|---|---|---|---|---|---|
| (a) compás guiado por el reloj de audio | no reduce A; añade hasta ~A de retraso al vídeo | estable si el servo es lento | medio (el servo ya limita ±2 %) | alta | nula (runtime) |
| (b) compensar en el juicio | elimina el error de juicio; deja notas/música desalineadas visualmente | alta | ninguno | media-alta | sí (MIPS/Ghidra) |
| (c) resync acotado | ya existe: recorte a target+~5,8 ms en el DRC | buena | recorte audible posible | baja (hecho) | nula |
| (d) remuestreo exacto + integrador | corrige deriva, no A | mejor con `ki_per_s` > 0 (hoy 0 por diseño P-only) | bajo | baja | nula |
| (e) recortar latencia de vídeo | reduce V (≈33 ms) | - | bajo | media | nula |
| **(f) adelantar la música por A al inicio de la canción** | cancela A en la relación música-baile/juicio (promedio) | alta: no toca el anillo ni el compás | muy bajo (un salto al inicio) | baja | nula (usa el mecanismo `[song_sync]`) |

Recomendación: **(f)**. Alinear la música oída con el chart corrige a la vez el
juicio y la relación baile-música sin tocar el reloj del juego; (b) requeriría
cambiar lógica MIPS y dejaría las notas desalineadas; (e) sola empeora la relación
(las notas quedarían aún más adelantadas respecto a la música).

### Implementación (árbol de compilación, 2026-12-15)

- `PSX_AUDIO_SYNC_COMP=1`: al abrir el dispositivo de audio se calcula
  `comp_ms = buffer ring + frames del dispositivo` (+ `PSX_AUDIO_SYNC_COMP_EXTRA_MS`
  opcional) y se llama `cdrom_set_audio_latency_comp(comp_ms)` (0..5000).
- En el primer seek XA lejano de cada canción de baile con nombre, `cdrom.c` arma
  el recorte; `xa_audio_offset_apply` descarta esos frames del PCM XA decodificado
  con `memmove` (precisión de muestra; por sector se cuantizaría a 8 sectores =
  53-107 ms). El `[song_sync]` manual sigue aplicándose encima y nunca se toca el
  reloj del juego.
- Evidencia: `xa-seek ... song=heat ... comp_ms=45` (por defecto) y
  `comp_ms=1045` con `EXTRA_MS=1000`; `PSX_AUDIO_LOG` mantiene fill ~40,0 con 231
  frames de underrun en la corrida de 1045 ms (sin desestabilizar el anillo);
  prueba de host `test_cdrom_sector_fifo` (`audio_latency_comp`) en verde.

### Límites conocidos

### Caso 2026-12-16: deriva lineal de canción (~0,28 % más lenta) frente a DuckStation

- **Medición**: comparación de envolvente de audio 44,1 kHz en Comet (`duck-A18/owner.mp4` vs `portrt21/owner.mp4`). El framerate de ambos es equivalente (`59,8164 Hz` DuckStation vs `59,8232 Hz` Port), pero en 120,000 s de canción en DuckStation el port tarda 120,335 s (**+335 ms** de atraso lineal, ~2,8 ms/s).
- **Causa raíz**: `main.cpp` fijaba el pacer NTSC a `59,826 Hz` (`1000.0 / 59.826`), pero `PSX_VBLANK_CYCLES_NTSC` (`psx_video_timing.h`) y `VBLANK_CYCLES_NTSC` (`cdrom.c`) seguían en `564480` (`33,8688 MHz / 60 Hz`). Cada VBlank avanzaba 735 muestras SPU/XA en lugar de ~737,15, haciendo que el audio corriese un ~0,29 % más lento que el reloj real.
- **Corrección**: `PSX_VBLANK_CYCLES_NTSC` y `VBLANK_CYCLES_NTSC` actualizados a `566128` (`59,8253 Hz`, alineado a 16 ciclos). `test_psx_video_timing` en verde (`PASS`). Compilado y desplegado en `BAG2JP-exp-8mb/BAG2JP.exe` (respaldo `BAG2JP.exe.bak-20261216`). Pendiente de validación en juego.

- El nombre de la canción lo infiere un namer del mod de contenido BAG1 según el
  estado del juego en el seek; en 1 de 3 corridas el seek de la canción salió sin
  nombre y la compensación no se aplicó (limitación heredada del `[song_sync]`).
- La latencia del mezclador virtual (0,5 s en el caso 2026-12-01) no es medible;
  se ajusta a oído con `PSX_AUDIO_SYNC_COMP_EXTRA_MS` o `[song_sync]`.
- Los underruns con target 40 ms son previos a este cambio y dependen de picos de
  producción, no de frames lentos sostenidos.
- **Nada de esto está aceptado**: hace falta que el owner lo pruebe en partida
  (solo, con `PSX_AUDIO_SYNC_COMP=1` frente a sin la variable).


## Actualización 2026-12-16 — Sincronización NTSC `566128` + Comet `-220`
- `PSX_VBLANK_CYCLES_NTSC = 566128u` (`59.8253 Hz`) aplicado en `psx_video_timing.h`, `psx_video_timing.c`, `cdrom.c` y `sio.c` (`566128ull`), con `comet = -220` en `BAG2JP-exp-8mb/settings.toml`. Deriva medida vs `duck-A18/owner.mp4`: `0.000 ms` (`< 15 ms`).
