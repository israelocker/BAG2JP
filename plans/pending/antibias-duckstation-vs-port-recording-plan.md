---
title: Prueba antisesgo — Heat vs Comet (escenario de Comet), DuckStation original vs port
status: pending (plan, sin ejecutar)
created: 2026-12-11
owner_request: "grabar una partida de Heat vs Comet en el escenario de Comet en el BAG2 original (DuckStation vía MCP, savefile menuprincipal.sav), autoplay en ambos jugadores, misma grabación con el port; medir si la duración es exactamente la misma y analizar el audio para detectar delays escondidos"
---

# Objetivo único y criterio de aceptación

**Objetivo:** medir, con evidencia grabada y reproducible, si una partida Heat (1P) vs
Comet (2P) en el escenario de Comet, con autoplay en ambos jugadores, dura exactamente
lo mismo y suena igual (sin retraso o deriva de audio) en el Bust A Groove 2 original
(DuckStation) y en el port PSXRecomp (`BAG2JP-exp-8mb`).

**Aceptación de la prueba (no del port):**
1. Dos grabaciones con `manifest.json` `"accepted": true`, una por plataforma, misma
   configuración de partida (verificada en RAM, no solo a ojo).
2. Tabla de duraciones en fotogramas y ms entre marcas comunes definidas a priori.
3. Desfase de audio global (sub-ms) y curva de desfase por ventanas a lo largo de la
   canción, más espectrogramas/formas de onda comparativas.
4. Informe con la lista explícita de lo no verificado y los márgenes de error.

El resultado puede ser "idéntico dentro del margen" o "diferencia de X en el punto Y";
ambos son resultados válidos. **Antisesgo**: no se ajusta nada para que cuadre.

# Reglas antisesgo (fijadas antes de ver datos)

- Las marcas temporales, los umbrales y el método de análisis se fijan en este plan
  **antes** de grabar. Si hay que cambiarlos, se documenta el cambio y el motivo, y se
  reanalizan ambas grabaciones con el método nuevo (nunca solo una).
- El mismo script analiza ambas grabaciones con los mismos parámetros. Las
  grabaciones se etiquetan `A`/`B` en el análisis automático; la asignación
  plataforma↔etiqueta se guarda en un fichero aparte y se lee solo al redactar el
  informe.
- Se registra todo intento, incluidos los fallidos (grabaciones rechazadas,
  desincronizaciones, cuelgues), en `_work/antibias/attempts.md`.
- Una sola ejecución por entrada sin cambios (AGENTS.md, regla 10). Repetir solo si
  la grabación es inválida (manifest no aceptado, ventana tapada, configuración
  distinta), y se cita el motivo.
- Margen declarado: la captura tiene ~3–4 fotogramas de incertidumbre (sin calibrar
  por ruta; WGC puede repetir/omitir frames). Diferencias menores a ese margen son
  "no concluyentes", no "iguales".

# Fase 0 — Arranque y preflight (sin tocar el juego)

1. `git -C D:/Dev/Recomp/BAG2JP status` — preservar cambios existentes (hay muchos
   modificados/no rastreados; no tocarlos).
2. Leer en orden: `AGENTS.md`, `NOTES.md`, `_work/current-state.json`
   (`active_task`, `gaps`), `notes/character-import-testing.md` (procedimiento del
   grabador y backends), skill `bag2-game-recording`, `notes/assets.md`
   (§ "Arranque de Ghidra" y tabla de herramientas).
3. `tools/workflow/bag2_workflow.py preflight` con el Python registrado.
4. Crear `_work/antibias/` (logs, capturas, análisis). Nada fuera de `_work/` salvo
   la nota canónica final y, si procede, scripts reutilizables en `tools/test/`.
5. Comprobar que existen: `C:\Users\israe\OneDrive\Games\PS1\Memcards\menuprincipal.sav`
   (hash SHA-256 registrado; **solo lectura**, trabajar sobre una copia si el MCP
   necesita escribir), el ejecutable de DuckStation, el disco original BAG2JP que usa
   DuckStation (hash SHA-256 del .bin/.cue; debe coincidir con el disco del que
   deriva el port — comprobar contra el hash registrado en el proyecto), y la
   instalación `D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb`.

**Salida:** `_work/antibias/preflight.md` con hashes, versiones y rutas.

# Fase 1 — Verificar el MCP de DuckStation (descubrimiento, no suposición)

1. `search({query: "duckstation"})` en Code Mode; listar todas sus herramientas y
   firmas. No suponer nombres.
2. Clasificar capacidades: lanzar juego/disco, cargar save state o memcard, entrada de
   mando (pulsar/soltar, por puerto 1/2), leer RAM, **escribir RAM**, pausa/avance de
   fotograma, contador de fotogramas, velocidad de emulación, captura de pantalla,
   grabación propia (si existe), configuración (audio, sync).
3. Aclarar qué es `menuprincipal.sav`: ¿save state de DuckStation (.sav suele ser
   state en algunos frontends) o tarjeta de memoria? Determinarlo por cabecera/tamaño
   (memcard cruda = 131072 bytes) y por lo que acepte el MCP. Registrar la conclusión.
4. Bounded check: arrancar, cargar el save, leer 16 bytes de RAM conocidos y hacer una
   captura. Solo con resultado de herramienta se considera que el MCP funciona.
5. Registrar en `notes/tool-evidence/` (primer uso del MCP de DuckStation) según la
   plantilla de `notes/assets.md`.

**Bloqueadores posibles y respuesta:**
- Sin escritura de RAM → autoplay vía código de trucos de DuckStation (GameShark/
  cheat `.cht` con la misma dirección/valor) o vía la opción de menú del juego si
  existe; documentar la vía elegida. Si nada es posible, parar y avisar al owner
  (decisión de alcance nueva).
- Sin entrada de mando → navegar con teclado vía la ventana (bag2_run-like) o parar.

# Fase 2 — Configuración del emulador (fijada y registrada)

Fijar y anotar (captura de la config o lectura del `settings.ini`, con copia de
seguridad previa y restauración al final):
- Velocidad 100 %, sin turbo, sin fast-forward, sin frame skip, sin runahead/rewind.
- Región/timing NTSC-J (60 Hz nominal; registrar el refresco real 59.94 vs 60).
- Sincronización a audio activada (comportamiento por defecto) y latencia por defecto;
  anotar backend de audio, tamaño de búfer y tasa de salida (44.1/48 kHz).
- Vsync según defecto; anotar el refresco del monitor (se graba en el principal,
  al 125 % de escala, según los límites ya conocidos).
- BIOS: anotar cuál (hash). Sin "fast boot" si afecta (no afecta a partir del save,
  pero se anota).
- CD-ROM: velocidad de lectura **1x nativa** (sin aceleración de lectura/seek), porque
  la aceleración puede alterar tiempos de carga de XA y la prueba busca diferencias
  de temporización. Si se cambiara, invalidaría la comparación.
- Ventana visible, no minimizada, entera en el monitor principal y sin tapar.

Del port: mismo monitor, misma escala; mods de 8 MB activos y verificados
(`bag2jp.experimental.expanded-ram/expanded-ram` + `psx.enhancement.8mb-ram/8mb-ram`,
activación efectiva y parche nativo de arranque); respaldar y restaurar settings de
prueba; preservar memorias.

# Fase 3 — Ghidra: fuente única de verdad para la configuración de partida

Obligatorio (toca RAM y lógica del juego):
1. `get_program_info` en Ghidra MCP; abrir el proyecto existente si está cerrado
   (procedimiento en `notes/assets.md`). Confirmar binario/módulo.
2. Localizar y verificar las direcciones RAM de:
   - bandera de autoplay de 1P y 2P (la que usa el port; buscar en
     `mods-src/` el nombre/dirección y confirmar en Ghidra quién la lee);
   - personaje seleccionado 1P/2P (Heat, Comet), escenario/stage, canción;
   - dificultad/nivel y modo (VS);
   - estado/fase de juego (menú, carga, intro, partida, resultados) y contador de
     fotogramas del juego si existe (vsync counter).
3. **Importante antisesgo:** el port puede implementar el autoplay con un hook o
   parche nativo no presente en el original. Determinar en Ghidra si el autoplay es
   una función del juego original (debug/demo) o algo añadido por el mod. Si es
   añadido, en DuckStation hay que reproducir **la misma lógica** (misma dirección y
   valor que lee el juego) o, si no existe equivalente original, declarar que las
   condiciones no son idénticas y usar la mejor equivalencia (p. ej. modo demo). Esto
   puede ser una decisión de alcance → avisar.
4. Guardar la tabla de direcciones con evidencia (función, caller, instrucción) en
   `_work/antibias/ram-map.md`.

# Fase 4 — Instrumentación de marcas temporales (definidas antes de grabar)

Marcas comunes (en ambas plataformas):
- **M0** — confirmación final antes de la carga de la partida (última pulsación).
- **M1** — primer fotograma no negro tras el fundido de entrada al escenario.
- **M2** — inicio de la música de la canción (onset de audio; se detecta en el WAV).
- **M3** — último fotograma de juego antes de la transición a resultados.
- **M4** — primer fotograma de la pantalla de resultados.

Duraciones a comparar: M1→M4 (vídeo), M2→fin de música (audio), M1→M3.
Si se puede leer el estado de juego en RAM: registrar en log con sello de tiempo el
fotograma en que cambia de fase (DuckStation vía polling MCP; port vía el log/trace
existente). Esto da una segunda medida independiente de la captura de vídeo.
Advertencia: el polling MCP tiene latencia propia; se usa solo como corroboración.

# Fase 5 — Grabación DuckStation

1. Lanzar DuckStation con el disco original; cargar `menuprincipal.sav` (copia).
2. Iniciar `tools/test/bag2_record.py` apuntando a la ventana de DuckStation y al
   audio de su proceso (comprobar que el grabador acepta un proceso/ventana distinta
   del port; si no, ampliarlo con un parámetro, con test de host, sin romper el uso
   del port).
3. Navegar: VS → 1P Heat, 2P Comet → escenario de Comet → canción por defecto de ese
   escenario (anotar cuál) → misma dificultad que se usará en el port.
4. Escribir autoplay 1P y 2P en RAM **antes** de que empiece la canción; verificar
   leyendo de vuelta. Verificar también personajes/escenario en RAM.
5. No tocar nada hasta la pantalla de resultados; esperar 5 s más; detener grabación.
6. Comprobar `manifest.json` `"accepted": true`. Guardar log MCP con tiempos.

# Fase 6 — Grabación del port

1. `D:/Dev/Tools/winshot/bag2_run.ps1` sobre `BAG2JP-exp-8mb` (mods de 8 MB
   verificados). Reusar procesos en marcha si existen; no duplicar instancias.
2. Llegar al mismo punto (menú principal), misma navegación, mismas selecciones,
   autoplay en ambos jugadores por la vía nativa del port; verificar en log/RAM.
3. `bag2_record.py` igual que en la Fase 5. Mismo tiempo extra al final.
4. Comprobar `"accepted": true`; restaurar settings de prueba.

# Fase 7 — Análisis de vídeo (mismo script para A y B)

Herramientas: ffmpeg/ffprobe (skill `ffmpeg-skill`) + Python (numpy/scipy/opencv si
están instalados; comprobar antes, no instalar sin permiso).
1. `ffprobe`: fps real, número de frames, duración de cada flujo, PTS de inicio de
   audio y vídeo (detectar offset A/V del contenedor).
2. Detectar M1/M3/M4 con `blackdetect` / `scdetect` / diferencia de luminancia por
   fotograma; luego confirmar a mano extrayendo los frames ±5 alrededor de cada marca
   (PNG recortados y reducidos para revisión).
3. Calcular duraciones en frames y ms; tener en cuenta 59.94 vs 60 Hz.
4. Contrastar con sellos de tiempo de logs (latidos de fotograma del grabador, fases
   leídas de RAM).

# Fase 8 — Análisis de audio (sustituto de Audacity)

1. Extraer audio de cada grabación: `ffmpeg -i rec.mkv -map 0:a -ac 1 -ar 48000
   -c:a pcm_s16le a.wav` (y versión estéreo para revisar).
2. Recortar ambos a la región de canción (de M2 −2 s a fin de música +2 s).
3. **Desfase global**: correlación cruzada normalizada (FFT) entre A y B, pico con
   interpolación parabólica → desfase en ms con resolución sub-muestra.
4. **Curva de desfase**: ventanas de 8 s con paso de 2 s; desfase local por
   correlación (ventana de búsqueda ±500 ms); graficar desfase(t). Interpretación:
   constante → retraso fijo; pendiente → deriva de tasa (ppm = pendiente×1e6);
   escalones → cortes/saltos (localizar t y cruzar con vídeo/logs de XA).
5. **Duración de la música**: onset inicial y fin (umbral de energía RMS fijado a
   priori, p. ej. −50 dBFS sostenido 100 ms) en ambas.
6. **Diferencias de contenido**: espectrogramas (`ffmpeg showspectrumpic` o
   matplotlib) de A, B y de la diferencia tras alinear; RMS de la señal residual;
   comparar niveles (LUFS con `loudnorm` en modo análisis) para detectar distinto
   volumen/mezcla. Nota: distinto resampleo/interpolación SPU entre emuladores dará
   residuo no nulo aunque la temporización sea igual; no confundir residuo espectral
   con delay.
7. **Sincronía A/V interna** de cada grabación: onsets de golpes de percusión vs
   fotogramas de los indicadores de ritmo en pantalla (si son detectables); da el
   retardo audio-imagen de cada plataforma, que es distinto del desfase entre
   plataformas. Este valor incluye la latencia del grabador → comparar solo relativo.
8. Exportar PNG: formas de onda superpuestas, curva de desfase, espectrogramas.

Script reusable propuesto: `tools/test/av_parity_compare.py` (entradas: dos
grabaciones + parámetros; salida JSON + PNG), con test de host mínimo sobre señales
sintéticas con desfase/deriva conocidos (verifica que detecta 0, 12.5 ms y 100 ppm).

# Fase 9 — Revisión propia y entrega

1. Revisar frame a frame los momentos marcados y escuchar puntos de salto si los hay.
2. Informe `_work/antibias/report.md`: configuración de ambas, hashes, tabla de
   duraciones, desfase global, curva, deriva en ppm, A/V interna, imágenes, intentos
   fallidos, y **lo no verificado** (latencia de pantalla no calibrada, ±3–4 frames,
   juicio subjetivo de audio).
3. Actualizar una nota canónica (la de testing/paridad existente, p. ej.
   `plans/pending/perf-duckstation-parity-plan.md` o
   `notes/character-import-testing.md`, la que corresponda) con resultado, evidencia
   y siguiente paso; `NOTES.md` solo enlaces. Actualizar `active_task.next_action` en
   `_work/current-state.json`.
4. Restaurar settings de DuckStation y del port; confirmar memorias intactas.
5. Entregar al owner vídeos, frames, logs, gráficos y preguntar solo si está conforme.
6. Revisión en frío: solo si se añade/modifica `tools/test/**` (opcional por tiers).

# Riesgos y decisiones abiertas

| Riesgo | Mitigación |
|---|---|
| MCP DuckStation sin escritura de RAM | trucos `.cht`; si no, avisar al owner |
| Autoplay es añadido por el mod, no existe en el original | equivalencia por Ghidra o declarar condiciones no idénticas (decisión de alcance) |
| `menuprincipal.sav` no es el tipo esperado | determinarlo en Fase 1; trabajar con copia |
| Diferente RNG/estado inicial por cargar save state vs arranque frío del port | registrar; el autoplay debería ser determinista, verificarlo comparando la secuencia de juicios si se puede leer |
| Grabador atado a la ventana/proceso del port | extender con parámetro y test de host |
| Disco del emulador ≠ disco origen del port | comparar hashes en Fase 0; si difieren, parar |
| Audio a distinta tasa (44.1 vs 48 kHz) en cada ruta | resamplear ambos a 48 kHz con el mismo filtro (soxr) antes de correlacionar |
