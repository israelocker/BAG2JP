# bag2-record tool evidence

Entradas hasta 2026-11-30: [archive/bag2-record-to-20261130.md](archive/bag2-record-to-20261130.md) (rotado por superar 20 KB).

## 20261201-bag2-record-forced-portrait-001
- Propósito/entrada: comprobar identidad HD por lado en selector→escenario→retorno, parejas Frida/Comet y Gas-O/Bi-O, ambos órdenes. Exe JP `094D936385CEE09492921EBA3464ADB456659B8C8E6FBD7E6E8B4ED8B217400A`; código del grabador sin cambios, WGC y audio de proceso explícitos.
- Comando: `py -3.13 _work/frida/phase5/run_stage_portrait_check.py <tag> frida-comet|gaso-bio`; tags válidos `frida-p5-forced-frida-comet-20261201` y `frida-p5-forced-gaso-bio-quiet-20261201`. Ambos manifests `accepted:true`, finalize0, ajustes y 150 saves restaurados. `prepare_forced_review.py` usa ffmpeg-skill probe/look (plan antes de ejecución); `bag2_record.py frames --span 12 --step 2` alrededor de gf4920/8712 y gf6120/9842.
- Fallo retenido: primera toma `frida-p5-forced-gaso-bio-20261201`, finalize5 por jitter heartbeat p99 24.17 ms > ~16.7 ms; audio pasó. No se alteraron puertas ni se refinalizó; causa del jitter no demostrada. Comparación offline en `_work/frida/phase5/gaso-recording-rejection.json`. Nueva toma sin trabajos paralelos pasó con mismo runtime; no demuestra causalidad del trabajo paralelo.
- Validación del lead: ocho checkpoints y 52 frames de transición vistos, retratos/nombres correctos en ambos órdenes y retornos. Verdicts `PASS` en `_work/frida/phase5/<tag>/forced-review.json`; vídeos `_work/recordings/<tag>/owner.mp4`. Captura válida y corrección UI no son aprobación del owner ni aceptación global P5.
- Resultado: útil para esta corrección UI; preparación, retrabajo, ahorro y tiempo manual no medidos. Latencia de pantalla sin calibrar, sin garantía ±2 frames; audio subjetivo no juzgado. Siguiente: conservar evidencia y empaquetar el runtime probado.

