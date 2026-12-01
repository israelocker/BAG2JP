---
id: bag2jp-audio-latency
title: "Latencia de audio percibida: cadena del host, no el emulador"
tags: ["diagnostico", "audio", "host", "wasapi", "sonar"]
summary: "Procedimiento y números medidos para descartar el emulador cuando el sonido del menú llega tarde. Caso 2026-12-01: ~0,5 s de retraso de audio con vídeo instantáneo; la causa estaba en la cadena de audio de Windows (SteelSeries Sonar), no en BAG2JP, y un reinicio la eliminó."
related: ["notes/assets.md", "notes/online.md", "config/project.toml"]
created: "2026-12-01"
updated: "2026-12-01"
edited: "2026-12-01"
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
