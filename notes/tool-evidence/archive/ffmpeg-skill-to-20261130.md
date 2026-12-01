---
id: tool-evidence-ffmpeg-skill
title: "Evidencias: ffmpeg-skill"
tags: ["tools", "evidence", "ffmpeg", "video", "audio"]
summary: "Historial de instalación y uso del skill FFmpeg local en BAG2JP; obligatorio cuando sea pertinente."
related: ["notes/assets.md", "AGENTS.md", "tools/ffmpeg-skill/SKILL.md"]
created: "2026-11-10"
updated: "2026-11-22"
doc_kind: evidence
---

# ffmpeg-skill — historial

## 2026-11-27 — BAG3 School Mates (HIPW) referencia visual de gameplay PS2
- Propósito: inspeccionar fotograma a fotograma el gameplay oficial de *Dance Summit 2001* (equipo School Mates / `HIPW`) para contrastar fidelidad 1:1 en el visor solo-host (sin alterar ningún juego instalado).
- Entrada: `C:\Users\israe\Videos\4K Video Downloader+\Dance Summit 2001 - School Mates Replay.mp4` (`1920x1080`, `60 fps`, `207.5 s`); video original sin modificar.
- Comandos ejecutados vía `.agents/skills/ffmpeg-skill/scripts/`: `probe.py` y `look.py` (generando hoja de contacto `_work/bag3/school_mates_video_sheet.png`).
- Hallazgo e independencia: las tomas de primer plano (`00:01:16.533`, `00:01:33.499`, `00:02:41.366`, `00:03:15.299`) confirmaron en conjunto con `SLPM_620.29` y los binarios `T_HIPW.DFS` la textura auxiliar 8bpp de Betty (pantalón arcoíris + pulseras `ring.act`), espejado horizontal `X`, iluminación Gouraud 3D multimaterial, gafas translúcidas, orden de nombres (`Banbi, Candy, Betty, Olive`) y costuras de rodilla/codo que requirieron `exports`/`imports` en `bag3_to_bag2.py`.
- Resultado: útil como referencia visual para el visor offline; no sustituye validación nativa en juego ni mide calidad subjetiva de audio. Tiempos/ahorros no medidos. Siguiente: validar en el visor interactivo con el propietario.

## 20261122 — gf11810 visible actors, unusable isolated pair context
- Recorder-aligned extraction `frames --tag viewer-companion-strike-11810-a --frame 11810 --span 4 --step 1` succeeded; nine images reduced into `_work/move-viewer/companion-game-11810-neighbors.jpg` and visually inspected, 40.159–40.296s. Both character pairs visible on Strike stage. Accepted manifest independently checked; original videos unchanged.
- This does not accept isolated paired playback: RAM updater flags[1,1], inactive Capoeira secondary, primary slot34 drawblend2048 require unavailable history. Comparison correctly rejected. Recording reports76 stalls; no unique-frame, fine-fidelity, calibrated latency or subjective audio claim. Existing recorder extraction adapter used instead of a redundant direct FFmpeg extraction. Manual time/savings unknown. Next: inspect individual source motion samples without inferring joint placement.

## 20261122 — Capoeira stable snapshot gf12500
- Recorder `frames --tag viewer-capoeira-strike-12500-b --frame 12500 --span 4 --step 1` succeeded: nine neighboring requested times47.777–47.909s. Input recording ACCEPTED, runtime b7d207cc, full hashes in manifest. Reduced sheet `_work/move-viewer/capoeira-game-12500-neighbors.jpg` inspected: both actors visible but scene very dark, insufficient for fine silhouette/texture acceptance. No video brightening or source changes; no new direct FFmpeg command required because aligned recorder extraction reused the established adapter.
- RAM and complete draw-state checks independently support the static pose diagnostic, not exact frame/pixel equality. Audio subjective quality and compositor latency not verified; repeated/dropped frames remain possible. Time/savings unknown. Next: verify refreshed static UI references and packaged candidate, retaining arbitrary-playback limitation.

## 20261122 — Capoeira visible on Strike, gf12440
- Accepted recording `viewer-capoeira-strike-12440-a`, runtime c55a0966f29efa282be49c27c51bca8af2d9e643983d3771574aa8d65e3475e6. `bag2_record.py frames --tag viewer-capoeira-strike-12440-a --frame 12440 --span 4 --step 1` succeeded. Inspected all nine neighboring positions46.144–46.278s in `_work/move-viewer/capoeira-game-12440-neighbors.jpg`: two Capoeira members unobstructed, Chichi/Sally also visible opposite.
- Original videos preserved. This confirms visibility/pair presence, not exact pose/lighting equivalence. Independent RAM comparison retains residual differences; display latency uncalibrated, subjective audio not judged, requested positions need not be unique captured game frames. Time/savings unknown.

## 20261122 — Strike companion frame 12430, visible pair
- `bag2_record.py frames --tag viewer-companion-strike-12430-a --frame 12430 --span 4 --step 1` exit0; nine stills50.296–50.431s, reduced sheet `_work/move-viewer/companion-game-12430-neighbors.jpg` inspected. Manifest accepted=true, runtime c55a0966; full hashes retained there. Original videos unchanged.
- Both Chichi/Sally members visible, pink foreground/blue background consistent with the captured native context. No exact camera/pose parity, unique-frame guarantee, subjective audio judgement or calibrated latency claim. Capoeira inactive companion excluded. Independent RAM matrix comparison and restored three configurations/150 saves support only the stated bounded result. Time/manual savings unknown.
## 20261122 — companion frame 12420, occluded reference
- `py -3.13 tools/test/bag2_record.py frames --tag viewer-companion-pose-12420-c --frame 12420 --span 4 --step 1` succeeded: nine requested positions, 89.043–89.179s. Accepted manifest retains video hashes and runtime c55a0966f29efa282be49c27c51bca8af2d9e643983d3771574aa8d65e3475e6. Originals preserved.
- Inspected `_work/move-viewer/companion-game-12420-neighbors.jpg`: overhead view and Heat-stage scaffolding again prevent silhouette acceptance. Captured Chichi/Sally matrix comparison is independent diagnostic evidence; inactive Capoeira updater excludes that side from paired-pose validation. No subjective audio or calibrated latency claim; time/savings unknown. Next trial changes to the already supported StrikeBAG2 stage rather than repeating the obstructed view.

## 20261122 — companion matrix diagnosis, frame 12004
- Input: accepted recording `viewer-companion-pose-12004-a`, JP executable SHA256 `94749bfc05780bd1e4e6e919084bf5c1f641cef4d255c95f9499c0bf6d0b313f`; full video hashes remain in its manifest. Skill `probe.py` inspected `review.mkv`; output retained in `_work/viewer-companion-pose-12004-a-probe.json`. Recorder command `frames --tag viewer-companion-pose-12004-a --frame 12004 --span 4 --step 1` succeeded and retained nine stills, 76.318–76.448s.
- Visually inspected reduced sheet `_work/move-viewer/companion-game-12004-neighbors.jpg`: overhead camera and stage scaffolding occlude the actors. This is not sufficient silhouette or animation-fidelity acceptance. Independent captured RAM/matrix comparison supplies the interpolation diagnosis, not a claim that these obscured pixels validate the viewer.
- Originals preserved; no new FFmpeg installation or video transformation. Subjective audio and display latency not verified; no guaranteed unique frame per requested position. Manual time and savings unknown. Next: acquire a visible paired-motion reference after runtime calibration; retain the occlusion limitation.

## 20261122 — viewer native Tsutomu/Kitty-N comparison
- Input: `_work/recordings/viewer-ref-tsutomu-kitty-d/owner.mp4`, recording manifest ACCEPTED; JP executable94749bfc, complete input hashes in manifest. Commands through `.agents/skills/ffmpeg-skill/scripts/`: `probe.py INPUT --json-brief`; `look.py INPUT --tiles 3x2 --dry-run --json`, then same with `--json-brief`. Both actual commands succeeded; probe160.067s,1920x1080,H.264/AAC stereo44100Hz, average29.531fps/VFR warning (nominal60fps).
- Inspected generated `owner_sheet.png` and recorder `frames --frame 10660 --span 3 --step 1`, neighboring65.658–65.763s. Camera cut is visible; repeated captured frames are possible. A first gf10620 crop missed Tsutomu and is retained as a limited view, not accepted as his close-up. Derived comparison images under `_work/move-viewer/`; source video unchanged.
- Independent validation: recorder lifecycle/audio gates and harness configuration/150-save restoration pass. Broad costume/face matching only; no claim of exact motion alignment, lighting equality, subjective audio quality or calibrated display latency. No newer FFmpeg installation/version change; exact executable command retained in tool output. Rework and savings unknown. Next: inspect Robo-Z Gold/Capoeira recording after acceptance.
- Follow-up: same probe/look dry-run/actual commands on `viewer-ref-robo-capoeira-a/owner.mp4` succeeded;163.100s,1920x1080,H.264/AAC44100Hz,average27.275fps/VFR. Inspected generated `owner_sheet.png` and gf9950 span3 step1 contact sheet39.609–39.711s. Both actors/paired Capoeira members visible; native lighting/effects and different poses prevent pixel-fidelity acceptance. Accepted manifest and verified150-save/config restoration independently confirm capture/protection, not viewer correctness. No subjective listening claim. Both requested pair references acquired; future companion placement verification remains separate.

## 20261122 — Chichi native snapshot review
- `py -3.13 tools/test/bag2_record.py frames --tag f1-chichi-native-context-20261122a --frame 12001 --span 12 --step 2` exit0;13 requested positions around59.153..59.552s. Original recording preserved; reduced contact sheet `_work/move-viewer/f1/chichi-native-frame12001-sheet.jpg` inspected.
- Both Chichi/Sally members visible on each side. This supports actor presence, not exact native pose equivalence or compositor latency calibration. Captured RAM root arithmetic independently tested; preview rotations remain approximate. Manual time/savings unknown. Next: acquire and review Capoeira context before usable shared UI integration.

## 20261122 — Bi-O dueto residual24
- `bag2_record.py frames --tag rt-bio-duet-residual24-20261122a --frame 19130 --span 240 --step 20` y `--frame 18932 --span 12 --step 1`, adaptador `look.py`, ambos exit0. Imágenes originales conservadas; montajes derivados RGB `bio-phase24-duet-sheet.jpg` y `bio-duet-dense-start.jpg`,25 posiciones cada uno, inspeccionados. Retorno reducido `bio-duet-return.jpg` inspeccionado.
- Manifest accepted=true, exe9FE29FA7 y hashes completos en manifest; trace confirma fixture y req184/185. Modelos Bi-O A/B íntegros y secuencia conjunta reconocible; no alineación cuantitativa con el original, garantía de frames únicos ni precisión de latencia. Calidad subjetiva del audio no juzgada. Tiempo manual/ahorro desconocidos; grabación lista para conformidad humana.

## 20261122 — selector reubicado, toma b
- `py -3.13 tools/test/bag2_record.py frames --tag rt-reloc-selector-newexe-20261122b --frame 9500 --span 12 --step 2` (adaptador `look.py`) exit0;13 posiciones revisadas en `reloc-newexe-b-sequence.jpg`, ambos Strike íntegros. `reloc-newexe-b-review.jpg` combina imágenes de gameplay y retorno; `song-end.png` ya es selector, no imagen del resultado.
- Originales sin modificar; manifest accepted=true y SHA runtime1518964FC6ED69C48DE03B5EEEBDC92DCBBF676182E4D8D816D5E7DEEF394264. Evidencia de integridad/flujo, no fidelidad exacta ni precisión visual garantizada. Tiempo manual y ahorro desconocidos.

## 20261122 — fixture corregido y contraste Bi-O
- `bag2_record.py frames` (adaptador del skill `look.py`): Heat `rt-heat-duet-phase23-20261122a`, gf18200±240 paso20 y gf18001±12 paso1; Bi-O `rt-bio-slot0-strike-p2-20261121a`, gf18431±24 paso1. Extracciones exit0; manifests/hashes conservados, sin alterar videos originales. Montajes derivados inspeccionados: `heat-phase23-duet-sheet.jpg`, `heat-duet-dense-start.jpg`, `bio-p2-fever-dense.jpg`.
- Heat: marcas score/RNG y peticiones184/185 contrastadas con ambos actores visibles; retorno al selector inspeccionado. Bi-O: distinguir primer plano Strike de posterior aparición del modelo azul. No prueba sincronía exacta ni calidad subjetiva audio. Un JPEG del retorno falló inicialmente por RGBA; conversión explícita RGB corrigió el derivado, no el original. Tiempos manuales y ahorro desconocidos.

## 20261122 — revisión fever Heat A/B, fixture no ejercitado
- Propósito: distinguir participación individual y dueto real en `rt-heat-duet-fixture-20261122a`, runtime SHA35266c386cabd9019d7441fb558c3ea72bf5b6182c7c09417833d5bb837268cd. `py -3.13 tools/test/bag2_record.py frames --tag rt-heat-duet-fixture-20261122a --frame 18000 --span 300 --step 30` usa el adaptador `look.py` del skill; exit0, 21 posiciones solicitadas. Manifest y hashes originales conservados en la grabación aceptada.
- Inspección: montaje reducido `_work/move-viewer/retarget/heat-fixture-fever-review.jpg` revisado; Heat A ganador, Heat B derrotado y gesto de fuego seguido de fever individual. Contraste independiente: no marcas score/RNG, fase de baile23 frente a guard3. Resultado útil para rechazar la afirmación de dueto, no aceptación coreográfica. No se alteró/re-finalizó la toma; calidad subjetiva de audio y latencia exacta no verificadas. Tiempo y ahorro desconocidos; siguiente paso: validar el fixture antes de otra toma diagnóstica.

## 20261121-retarget-slot0-review — atribución visual corregida

- Objetivo: inspección de los movimientos copiados en tomas Heat/Bi-O, no edición ni exportación. Skill local cargado; extracción mediante `py -3.13 tools/test/bag2_record.py frames --tag <tag> --frame <gf> --span 12 --step 2` y hojas reducidas Pillow. No se ejecutó un nuevo comando directo del skill FFmpeg en este tramo: se reutilizó el extractor del grabador con su reloj y backend ya verificados, necesario para localizar eventos por game frame.
- Inputs y hashes: manifests inmutables bajo `_work/recordings/rt-heat-slot0-strike-p1-20261121a/` y `rt-heat-slot0-strike-p2-20261121b/`; captura rechazada P2a retenida por separado. Runtime 35266C386CAB, región JP.
- Hallazgo: req106 es slot71, no slot0. Además, el actor negro con S en primer plano era Strike, no Heat. Hojas `heat-strike-slot0-sheet.jpg` y secuencia P2 gf11719 no acreditan la pose de Heat; corrección durable en notes/move-viewer.md. `heat-p2-both-idle.jpg` en gf8849 muestra Heat blanco/rojo a la derecha y Strike a la izquierda.
- Resultado: útil para refutar evidencia mal atribuida; fidelidad de slot0 y dueto todavía no demostrados. Referencia de joints sin cámara calibrada no permite comparación pixel a pixel. Latencia de pantalla sin calibrar; sin garantía ±2 frames ni juicio subjetivo de audio. Tiempo manual y ahorro desconocidos.

## 20261115-block4-process-review — captura nativa aceptada, inspección objetiva

- Input block4-recovery-process-a:208.867s/1920x1080; ownerSHA
  cc4645a6f6653e88252cc63aa86f84f1125334cefe6fd98ee71353ceb6aa3ac3.
  Skill instalado .agents/skills/ffmpeg-skill, bin D:/ffmpeg/bin/ffmpeg.exe
  version2024-09-19-git-0d5b68c27c-full_build-www.gyan.dev; captura WGC usa otro
  bin n8.1.3-35 ya fijado. No instalar/normalizar/reemplazar medios.
- `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py <raw|review|owner> --json-brief`:
  reviewpcm_f32le44100/2ch,ownerAAC,misma duración. `look.py raw --tiles 4x3
  --width 1280 -o .../overview.png` dry-run seguido de ejecución. `bag2_record.py
  frames --tag block4-recovery-process-a --frame <7938|8361|8779> --span 12 --step 1`
  y16378/16635/17945 span6step1
  usanlook para114slots; índices y fuentes individuales retenidos, hojas reducidas
  antes de verlas. También look.py raw con --at178/196.5/205/207.5/208.5,width960
  (argumentos separados; comandos exactos en end-selector-look.json y logs).
- Imágenes vistas: save/menu/caught, load/recovered con P2Heat/tanque, retiro del
  hold/tanque, FREEZE/fin, 2PlayerWin y feverfinal, selector nombre/retrato correctos.
  No claim frameexacto del primer selector: seeking puede devolver próximo frame
  disponible; latencia display tampoco calibrada. Conservar los límites ±2estimados.
- `loudness.py review.mkv --measure-only`: -28.6LUFS,TP-13.9dBTP,LRA6.9LU.
  Análisis floatoriginal16ventanas10ms alrededor de load: sin clipping local;
 20970paquetes nativos/0drops/QPC0us/cota0.09915ms por manifest. No se aplicó gain
  ni pitch/resample ni se inventó silencio. Escucha subjetiva: pendiente del owner.
- Resultado útil, técnico (sin conformidad humana). Probes, instrucciones/logs,
 114stills/6hojas/overview y visual-audio-review.json bajo
  _work/gaso/block2/process-audio/game-trial-a y _work/recordings/tag/stills.
  Toma314.223s; tiempos de extracción/inspección/ahorro no medidos. No rerun de juego.

## 2026-11-14 — wider-home: revisión grabada del candidato effb8edd

- Entrada: `_work/recordings/wider-home-autoplay/raw.mkv` y owner.mp4, manifest aceptado;
  runtimeeffb8edd971992655aa06ce88d05b21e65dc83b73e742265f5ebc45597612216.
  FFmpeg local2024-09-19-git-0d5b68c27c-full_build-www.gyan.dev, sin cambiar capturaWGC8.1.
- `py -3.13 _work/gaso/drift/end-center/review_wider_home_evidence.py` llama al skill
  look.py con tiempos derivados de load_clock, --no-timecode --width480 --at<T> --json-brief.
  Primer ensayo falló al ordenar un sufijo temporal negativo (heartbeat anterior al inicio
  del video); corregido el inicio a t>=0.15s y ordenado por tiempo numérico. Segundo intento
  exit0,19.42s. Originales intactos; --overwrite solo en PNG de este ensayo propio.
- Vistas las cuatro hojas: overview,13 frames iniciales gf7123..7135,13 de cierre
  gf15360..15372 y13 de fase liberada gf15606..15618. Hoja compacta owner añade selector.
  Confirma separación mayor/retorno final suave, pero Heat empieza aún hacia dentro de la
  mitad de su barra: requisito visual parcial, no alineación exacta aprobada.
- `loudness.py _work/recordings/wider-home-autoplay/owner.mp4 --measure-only --json-brief`:
  exit0,5.39s,-15.3LUFS,-2.2dBTP,LRA7.1LU. Sin modificación ni juicio de calidad subjetiva.
  Contraste independiente: RAM homes±700/radio199/final±700,Z0; trace anim67/68,fever/selector.
  Precisión±2frames estimada por latencia no calibrada. Ahorro/manual no medidos.
  Siguiente:mostrar candidato y límite de alineación al owner; no nueva partida automática.

## 2026-11-14 — referencias de barras para posiciones iniciales más abiertas

- Propósito: contrastar petición del owner con captura existente, no grabar otra partida.
  FFmpeg `2024-09-19-git-0d5b68c27c-full_build-www.gyan.dev` en
  `D:/ffmpeg/bin/ffmpeg.exe` elegido por el skill (`-version` verificado); no se cambió el
  backend WGC ni su FFmpeg8.1. Comandos `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py
  _work/recordings/dance-center-autoplay2/raw.mkv --json-brief` y `look.py <mismo_input>
  --at 0.10 --at 1.546 --at 139.117 --no-timecode --width 960
  -o _work/gaso/drift/end-center/wider-home-reference.png --json-brief`.
- Probe:1920x1080,60fps,169.884s,H264,yuv444p; raw sin audio, como corresponde al video
  previo al mux. Audio de la evidencia aceptada anterior no se reanalizó ni retocó.
- Evidencia: tres PNG960x540 vistos; posición hacia el interior de las barras en
  t0.100 y139.117. `audit_wider_home.py` añade solo guías sobre copia de t0.100;
  `wider-home-score-guides.png` revisado visualmente. Centros aproximados del interior
  de barras x235/727, no calibración 3D ni simulación de nuevos bailarines.
- Independencia: `manifest.json` previo accepted=true; homes ±520 del muestreo previo
  y tabla nativa verificada por MCP/bytes. Hashes en `wider-home-audit.json`.
  Dictamen útil para evidenciar el problema; posición 3D nueva sigue pendiente.
  No se alteraron videos originales ni puertas. Tiempo/manual/ahorro no medidos.

## 2026-11-14 — dance-center-autoplay2: inspección visual y loudness bajo WGC

- Herramienta: `.agents/skills/ffmpeg-skill` (`look.py --tiles 4x3 --width 1280`, `loudness.py --measure-only`) + `bag2_record.py frames` + hoja comparativa Pillow (`_work/gaso/drift/end-center/dance-center-autoplay2-sheet.jpg`).
- Entradas: `_work/recordings/dance-center-autoplay2/review.mkv` y `owner.mp4` (exe `5258009e…`, `manifest.json` `accepted: true`).
- Evidencia: `loudness.py` midió `-15.2 LUFS`, `-2.0 dBTP`, `LRA 7.1 LU`. Las 12 miniaturas (`look.py --tiles 4x3`) y los fotogramas de `gf 7120, 11000, 15240, 15360, 15420, 16100` muestran ambos bailarines centrados cerca de sus columnas iniciales durante todo el baile y alineados simétricamente en `(±520, 0)` al `FREEZE!!` / `2 PLAYER WIN`, seguido por solo fever P2 y vuelta al selector.
- Límites: precisión ±2 fotogramas estimada; calidad subjetiva del audio queda al juicio humano. Tiempo/ahorro no medidos.

## 2026-11-13 — Revisión crítica de cámara95: NO supera aceptación

- Herramienta: skill local v3.6.0 (instalación registrada commit
  `641564b101f49789b45e22c83a34718a62f3f9fd`), scripts de `.agents/skills/ffmpeg-skill`;
  FFmpeg instalado `D:/ffmpeg/bin/ffmpeg.EXE`, sin actualización.
- Entrada: `_work/recordings/gaso-cam95-autoplay/review.mkv`, SHA256
  `8988a7013d2d8e6a044e0bc1ddd43ac6358913a993aedaf5336fcca3f0961d5f`.
  `probe.py <entrada> --json-brief`: 1920x1080/60fps, H264444, FLAC estéreo44100,
  191.834s. `look.py <entrada> --tiles 4x3 --width 1280`: overview inspeccionado.
- Contraste fino: `bag2_record.py frames --tag gaso-cam95-autoplay --frame 6590
  --span 35 --step 1`; 71 fotogramas consecutivos revisados en
  `intro-frame-sheet.jpg` (8.287–9.453s). A 8.536–8.8s siguen silueta exterior y
  vacío negro: FALLA encuadre inicial. No sustituir esa evidencia por simulación.
- Resultado: útil; detectó falso positivo de la predicción offline. Grabación aceptada
  por sincronía, no por calidad de cámara. No se certifica resto del flujo ni audio
  subjetivo; ±2 fotogramas es estimación, latencia de pantalla sin calibrar.
- Tiempo/ahorro/retrabajo: desconocidos. Siguiente: aislar cámara inicial antes de otra
  partida autorizada. No se editó ni volvió a finalizar la grabación.

## 2026-11-10 - ffmpeg-skill-001 - instalación e integración al proyecto

- Purpose: instalar el skill local de FFmpeg y documentar su uso obligatorio cuando sea pertinente para evidencia de video/audio del proyecto.
- Instalación: `npx ffmpeg-skill --dir ./tools` desde la raíz del proyecto; copia en `tools/ffmpeg-skill` (v3.2.3).
- Verificación inicial: `python tools/ffmpeg-skill/scripts/_contract.py doctor`; resultado: 84 capacidades disponibles, 0 requeridas faltantes, 1 opcional faltante (parakeet). FFmpeg `2024-09-19-git-0d5b68c27c-full_build` con libass, vidstab, zimg, etc.
- Integración: añadido a `notes/assets.md` como herramienta obligatoria cuando sea pertinente; no sustituye las pruebas de juego ni demuestra fidelidad por sí solo.
- Uso previsto: recortes precisos, montajes, extracción/medición de audio, hojas de fotogramas, comparación visual, exportación y comprobación de archivos generados. No aplicar normalización, silencio removal ni cambios de velocidad a evidencia original sin autorización.
- Límite: revisada documentación y metadatos; no auditado todo el código ni probada compatibilidad con todos los flujos.
- Next: primer ensayo acotado sobre una comparación visual y una extracción de audio, registrando hashes y resultados.

## 20261112-ffmpeg-skill-002 — 2026-11-12 — completar la copia cargada como skill y usarla en evidencia de juego

- Tipo: uso real + corrección de ffmpeg-skill-001 (ubicación).
- Versión, entorno y comando: kajisho5/ffmpeg-skill v3.6.0, commit `641564b101f49789b45e22c83a34718a62f3f9fd`, clonado en `_work/downloads/ffmpeg-skill-20261112/repo` y copiado (robocopy sin sobrescribir) a `.agents/skills/ffmpeg-skill/` con autorización del owner; `py -3.13 .agents/skills/ffmpeg-skill/scripts/_contract.py doctor`.
- Hallazgo: la copia que el agente carga como skill (`.agents/skills/ffmpeg-skill`) tenía solo 72 archivos (SKILL.md, `_common/`, evals, brand) y ningún script ejecutable; esos 72 eran idénticos byte a byte a v3.6.0. La copia completa v3.2.3 de ffmpeg-skill-001 sigue en `tools/ffmpeg-skill` (46 scripts, sin seguimiento en Git). Hay dos copias; retirar una requiere decisión del owner.
- Resultado: doctor v3.6.0 «85 capabilities available, 0 required missing, 1 optional missing» (parakeet). `probe.py` y `look.py --tiles 3x2` sobre `_work/recordings/rec-smoke-2/owner.mp4` (SHA-256 `f6cfd79b322f20574f14b56b9e5a6a4dd586ce8743dd1293f2c03e8d94abf54d`): 19.99 s, H.264 1256x952; la hoja muestra imagen real del juego, no negra.
- Contraste independiente: fotograma extraído a t=10.000 s muestra `gf 15534`; el ajuste del reloj da 15534.71.
- Dictamen: útil para inspeccionar grabaciones (probe, hojas, fotogramas). No graba: la captura la hace `tools/test/bag2_record.py` (log `bag2-record.md`).
- Medición: no medido.
- Decisión: usar `.agents/skills/ffmpeg-skill` v3.6.0 en el flujo `bag2-game-recording`; pendiente decisión del owner sobre `tools/ffmpeg-skill`.

## 2026-11-12 - CAUGHT retire: inspección del vídeo rechazado

- v3.6.0, `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py
  _work/recordings/gaso-retire-heat-bag1/raw.mkv --json`: 309,5s,1920x1080,
  H.264 yuv444p,60fps, vídeo crudo sin audio. SHA `60076242…92243`.
- `look.py` (dry-run y ejecución) con `--at 131.7 --at 132.82 --at 133.2
  --at 134.5 --at 136.22 --at 137.0 --width 960 -o _work/gaso/retire-overview.png`.
  Inspeccionados 133,2s y136,22s: Heat dentro del tanque; no ventana superpuesta
  ni imagen negra en esos fotogramas. Trace gf8088 anim1 y gf8292 anim89
  confirma que la segunda toma no reutilizó CAUGHT; no inferido solo de la pose.
- Resultado útil como diagnóstico; NO validación aceptada (manifest rechazado
  por audio). Tiempo/retrabajo/ahorro no medidos. Próximo: inspeccionar captura
  nueva si pasa el manifiesto, y no reutilizar estos frames como aceptación.

## 2026-11-12 - active-reuse: detectar oclusión pese a manifiesto temporal verde

- v3.6.0 `probe.py` sobre `gaso-active-reuse-heat-bag1/raw.mkv`; `look.py` con
  dry-run y ejecución a0,5/1,9/2,94/3,4/6,35/10,1/167/170s, width640;
  JSON/logs `_work/gaso/reuse-{raw-probe,look,look-plan}.json`.
- Revisada `reuse-overview-grid.png`: en los ocho tiempos aparece otro juego,
  no BAG2JP. Resultado útil: invalida la evidencia visual aunque el manifiesto
  del grabador diga accepted=true por sincronización. No se entrega ese contenido
  ajeno como vídeo del ataque; dictamen `_work/gaso/reuse-visual-review.json`.
- Tiempo/manual/ahorro no medidos. Siguiente: repetir solo con captura visible
  válida; no más inspección de la aplicación ajena para este objetivo.

## 2026-11-12 - ventana temporal de prueba: verificar los píxeles de Always on Top

- v3.6.0 `probe.py _work/gaso/window-focus-native-v3/capture/raw.mkv --json`:
 3,184s,640x420,60fps,H.264. `look.py ... --at 1 --width 640 -o .../visible.png`
  (dry-run y ejecución). Evidencia JSON y comandos guardados en esa carpeta.
- Imagen inspeccionada: fondo verde y texto RECORDING WINDOW TEST, ventana
  seleccionada encima de una competidora roja propia. Primera apertura de PNG
  supuso sufijo `_1.000s`; con un único --at el nombre es `visible.png`, corregido
  leyendo la ruta del resultado, sin regenerar. Resultado útil para comprobar
  contenido real del ensayo Win32; no hay prueba del ataque/juego aquí.
- Tiempo/ahorro no medidos. Siguiente: repetir evidencia BAG2JP con el guard
  compartido tras la revisión y mantener inspección visual (API no prueba píxeles).
- Contraste final tras separar teclado de topmost: `window-focus-native-v6`,
  `probe.py`3,184s/640x420/60fps; `look.py --at 1 --width 640 -o visible.png`
  (dry-run y ejecución) muestra ventana verde propia correcta con teclado aún
  en otra ventana. Metadatos Win32 focus_acquired=false y guard passed=true;
  topmost/foco previo restaurados. No es vídeo ni aceptación de BAG2JP.
- Integración real nueva `gaso-topmost-reuse-heat-bag1`: inspección temprana una
  sola vez, mientras se graba, con `look.py raw.mkv --at 1 --width 640
  -o _work/gaso/topmost-early-check.png` (dry-run+ejecución). Imagen revisada:
  BAG2JP con Gas-O y Heat visibles en GasOBAG1, no la aplicación que tapaba el
  ensayo anterior. Demuestra ese instante de contenido, no aceptación temporal
  ni toda la partida; pendiente cierre/manifest e inspección de ataques.
- **Revisión visual de la partida aceptada, sin abrir 75 PNG sueltos**: los
  stills de `bag2_record.py frames` (25 por evento, `review.mkv`, etiquetados por
  tiempo) se combinaron en láminas de contacto con `_work/gaso/make_sheets.py`
  (Pillow): `_work/gaso/sheets/{first-catch,second-catch,retire}.png` y recortes
  `key-catches.png`/`key-rival.png` (mitad izquierda/rival) a mayor tamaño.
  Orden cronológico reparado: el nombre `NN.NNNs.png` ordena 10.x antes que 9.x,
  se corrigió ordenando por el valor numérico de segundos (no por nombre).
  Hallazgo útil con las láminas: el impacto y el agarre/lanzamiento del clip
  CAUGHT se leen claramente con 3-6 fotogramas por fila, sin saturar de imágenes
  la conversación. Límite: el montaje es una ayuda de revisión; los píxeles
  individuales siguen siendo la referencia.
- `loudness.py owner.mp4 --measure-only --json` → `input_i=-16.41 LUFS`,
  `input_tp=-2.06 dBTP`, `input_lra=4.30` (`_work/gaso/topmost-owner-loudness.json`).
  Medición objetiva de nivel del audio entregado; la calidad subjetiva es juicio
  humano, no lo decide la herramienta.

## 2026-11-13 - caught-tank-liquid: comparación de cerca con BAG1

- Comandos: `ffmpeg -ss <t> -i review.mkv -vf crop=iw*0.34:ih*0.82:iw*0.50:ih*0.04,fps=5,scale,tile=6x2` (hojas a 5 fps),
  la misma sin `fps` y `tile=8x3` (fotogramas consecutivos de inicio y corte), `crop=360:760:900:60` sobre
  `raw.mkv` BAG1 en 31,0 s y `hstack` para el lado a lado; Pillow para percentiles de color.
- Evidencia: `_work/gaso/liquid-review/` (liquid2..6 hold sheets, liquid5b-onset-consecutive,
  liquid6-cut1-consecutive, liquid6-vs-bag1). Mediana del tanque BAG1 (47,90,44); BAG2 antes (31,109,50),
  final (54,91,56); blancos BAG1 (153,185,150) usados para despejar el color de la mezcla al 50 %.
- Resultado: útil y decisivo: detectó burbujas oscuras (mezcla promedio), burbujas tipo gema (relleno aditivo)
  y saturación verde, cada una corregida con una iteración. Límite: fondos distintos entre juegos; la mediana
  es orientativa; juicio visual final del propietario.

## 2026-11-13 - liquid7c: comparación de proporciones y anillos

- Misma instalación FFmpeg/Pillow; no actualización. Entradas: review.mkv de
  gaso-liquid7c-heat-bag1 (manifest accepted=true, runtimeca4a31c6 JP) y referencia
  BAG1 raw.mkv de20261112T163101 a31s; hashes de captura en sus manifests/sesiones.
- Comandos relevantes: `ffmpeg -ss 3.9 -i review.mkv -frames:v 1`;
  `crop=900:1080:900:0,scale=400:480`, `hstack=3` con comparación previa;
  onset `-ss 2.90 -t 0.40 -vf crop=700:1080:1000:0,scale=140:216,tile=12x2
  -frames:v 1`; cut `-ss 5.10 -t 0.60` con tile12x3. Zoom onset select n4..8.
- Evidencia: liquid-review/measure-l7.png, phone-3-proportions.jpg,
  phone-4-bubbles.jpg, l7-onset-sheet.png, l7-onset-zoom.png, l7-clear-sheet.png,
  l7-bubble-grid.png. Fallos conservados en el historial: extracción tile sin
  frames:v1 intentó múltiples salidas con un nombre; corregido. Recortes iniciales
  de rejilla omitían tanque; lecturas paralelas a creación de imágenes dieron
  file-not-found o imagen anterior; se releyeron después de finalizar. No usar
  esas primeras rejillas como medida. El comparativo ampliado no normaliza el
  tamaño de las burbujas entre juegos y no es una medición de radio relativo.
- Contraste independiente: eventos sitúan tanque1 en2,954s; host emite anillo
  ovalado18×22, consistente cualitativamente con el zoom. Una hoja pequeña
  parecía carecer de verde en onset; zoom confirma cristal presente. Corte limpio.
- Resultado: útil para detectar ovalado residual; no prueba redondez, coincidencia
  perfecta ni audio subjetivo. Precisión estimada±2frames, no calibrada. Tiempo
  manual/ahorro no medidos; en continuación se reutilizan imágenes, sin nueva
  ejecución FFmpeg/grabación hasta tener cambio verificable que inspeccionar.

## 2026-11-13 - bubble-aspect: inspección de captura aceptada16:9

- Mismo skill localv3.6.0/FFmpeg ya instalado. Entrada JP/exp-8mb752e21f0,
  review.mkv SHA24efff99c7914d8fd239c80f126d2f2b0ff54173b6a33aaa0234b07a6609ec25,
  taggaso-bubble-aspect-heat-bag1, manifest accepted=true; referencia BAG1
  full-bag1-31.0.png y liquid7c3.9s reutilizados, sin reextracción/hash pesado.
- `probe.py review.mkv --json-brief`:170,7s,1920×1080/H.264yuv444p,60fps,
  FLAC estéreo. `look.py ... --at 3.83 --width 1920 -o new-frame.png` (plan
  --dry-run --json seguido de ejecución --json). `look.py` repetido con --at
  para secuencias; frames exactos vía `bag2_record.py frames --frame7190/7329/
  7620 --span8/10 --step1`; final look --at160.5 --at170.0. Salidas aspect-review.
- Fallos/contraste: stills del grabador1280×720, primeras hojas usaron crop1920
  y omitieron actor; rehechas con dimensiones medidas. Orden léxico ponía10s
  antes de9s: rehecho numérico. Primer cálculo wall-start de events.csv no es
  video_time del fit; se usó events.json para alinear spawns2,884/2,813 y
  holds3,9/3,83 (~1,016s). Extra aligned-new3.76 no se usa para comparación.
- Look: onset/clear/release2-consecutive.jpg revisados frame a frame; ambos
  cortes limpios, caída90 persiste. phone-proportions.jpg y phone-bubbles.jpg
  muestran burbuja más redonda pero borde aún más definido que nativo. Celdas
  de zoom tienen mismo crop280×200 y resize1,5×, sin estirar formas; no igualan
  tamaño relativo por personaje. end-flow.jpg prueba selector de regreso.
- Límites: fronteras visibles~3-4 frames tras etiqueta del log, latencia no
  calibrada; ±2 era estimación, no garantía. Audio subjetivo requiere humano.
  4:3 rechazado no usado como evidencia visual válida. Herramienta útil para
  detectar diferencias residuales; tiempo/manual/ahorro no medidos.

## 2026-11-13 inspección del candidato hold

- Herramientas instaladas FFmpeg y scripts ffmpeg-skill (sin actualización).
  `probe.py .../gaso-caught-hold-heat-bag1/review.mkv --json-brief`;
  `look.py ... --at 3.1 --at 4.5 --at 5.25 --at 6.5 --at 8.5 --at 9.9
  --at 12 --at 170 --width 960 -o _work/gaso/slide/hold-look.png --json`;
  plan dry-run previo retenido. JPEG compacto `hold-contact.jpg` revisado.
- `cut.py .../owner.mp4 --start 1.5 --end 12.5 --accurate
  -o _work/gaso/slide/gaso-hold-attacks.mp4 --json-brief`, salida0; originales
  preservados. Pérdida de deriva contrastada con RAM, no solo posición en pantalla
  (la cámara se mueve). Pose/salida revisadas con frames del recorder.
- Útil; queda oscilación raíz2 unidades y transición inicial10. No certificado
  fijo perfecto. Audio subjetivo requiere humano; tiempo/ahorro desconocidos.

## 2026-11-13 inspección clamp e165817c

- Probe/look sobre toma aceptada `gaso-clamp-last-heat-bag1/review.mkv`:
  3,3/4,6/6,7/9,2/10,2/12/160,5/170s,width960,contacto `clamp-contact.jpg`.
  Frames del recorder confirman entradas/cortes/caída; cámara móvil, posición
  mundial contrastada en RAM. Cut owner.mp4 start1.5/end12.5/accurate:
  `_work/gaso/slide/gaso-clamp-attacks.mp4`, salida0, originales preservados.
  Sin publicación externa. Útil; re-hit(-4,+3) no resuelto, audio subjetivo
  pendiente. Tiempo/ahorro no medidos.

## 2026-11-13 revisión re-hit modo0 (ffmpeg directo, no scripts de la skill)

- ffmpeg/ffprobe directos: hoja de calibración (xstack; drawtext falló por
  fontconfig y se omitió), recortes de Heat en stills 1280x720, corte A/B
  `rehit-ab-native-vs-mode0.mp4` y corte de ataques. No se usó look.py/check.py
  porque bastaban recortes fijos; la comparación de audio se hizo con numpy
  sobre los dumps alineados por frame (`compare_rehit_audio.py`).
- Resultado: útil; detectó diferencia de audio objetiva en el re-hit.
## 2026-11-13 - gaso-combined-ae-f2: inspección de toma combinada A-E/F

- Herramienta: `.agents/skills/ffmpeg-skill` v3.6.0 (`probe.py`, `loudness.py --measure-only`)
  y `ffmpeg` para hojas de contacto (`_work/gaso/combined-ae/build_f2_sheets.py`) sobre
  `_work/recordings/gaso-combined-ae-f2/owner.mp4` (`165f2984...`, manifest `accepted: true`).
- Resultados: `probe.py` confirma `1920x1080` H.264 46.032 avg fps / 60 r_frame_rate, AAC 44100 Hz
  estéreo, 192.867 s; `loudness.py --measure-only` mide `-15.23 LUFS`, `-0.58 dBTP`, `LRA 7.80 LU`
  sin modificar el archivo. Hojas `intro.jpg`, `tank1.jpg`, `tank2.jpg`, `lvl2.jpg`, `songend.jpg`
  verifican descenso de cámara intro, HUD `GAS-O`, dos capturas con tanque/líquido/burbujas,
  iluminación nivel 2 y regreso al selector.
- Límites: latencia de pantalla sin calibrar y calidad subjetiva del audio de tanque pendiente
  de escucha humana. Tiempo manual/ahorro no medidos.

## 20261114-ffmpeg-skill-leash-release-review — 2026-11-14 UTC — radio BAG1 y liberación nativa
- Tipo: uso real diagnóstico; skill local3.6.0, Python3.13; no reparación del rechazo.
- Comandos: `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py _work/recordings/bag1-leash-autoplay/raw.mkv --json-brief`; `look.py` mismo input `--at 16 --at 30 --at 50 --at 70 --at 90 --at 110 --at 130 --at 150 --at 170 --at 182 --width 640 -o _work/gaso/drift/leash-sample.png --json`, precedido del plan `--dry-run --json`.
- Entradas: raw.mkv SHA-2564ff430ee0473c282a0c8cebae67d31a80c2dd10b8e36459eb37095fb9fed31e2, exe16768892; JP005/partida Gas-O BAG1 vs Heat BAG1.
- Resultado: probe1920x1080,60fps,192.35s,H264444,sin audio en raw (esperado); extracción10PNG exit0, plan/result en `_work/gaso/drift/leash-sample-{plan,result}.json`, probe `leash-probe.json`.
- Contraste: manifest accepted=false por audio; PNG no inspeccionados como aceptación. La extracción precedió a conocerse el rechazo. No corrección de sync para eludir el grabador.
- Dictamen: útil para preparación de inspección, inconcluso para gameplay; no se afirma Look/PASS.
- Medición: ejecución/preparación/revisión/retrabajo no medidos; ahorro no medido.
- Siguiente: reutilizar técnica para nueva toma válida; no volver a analizar visualmente esta captura como prueba aceptable.

## 20261114-ffmpeg-skill-release-accepted — 2026-11-14 UTC — intro, muestras y cola de la toma aceptada
- Tipo: uso real de inspección; skill local 3.6.0, Python3.13; la grabación ya estaba aceptada por `bag2_record`.
- Comandos: `probe.py _work/recordings/bag1-release-autoplay/raw.mkv --json-brief`;
  `look.py` mismo input `--at 16 --at 30 --at 50 --at 70 --at 90 --at 110 --at 130 --at 150 --at 170 --at 182 --width 640 -o _work/gaso/drift/release-sample.png`
  (con plan `--dry-run --json`) y `--at 186 --at 189 --at 191 --at 193 -o _work/gaso/drift/release-tail.png`.
- Entrada: `raw.mkv` SHA-256 `94204911…`, runtime `3b43cff8…`, partida Gas-O BAG1 A vs Heat BAG1 A.
- Resultado: probe 1920x1080, 60 fps, 193.367 s, H264; 10 PNG de baile y 4 de cola, exit0.
  Hojas propias: `release-spacing-sheet.jpg` (`0798a33c…`), `release-tail-sheet.jpg` (`cfefc9cd…`),
  comparadas con `baseline-spacing-small.jpg`.
- Contraste: separación sostenida en 16–182 s, fin con `PLAYER 2 WIN` y regreso a Character Select
  en 189/191/193 s; la liberación se revisó además con 24 PNG de `bag2_record.py` en gf15681.
  Camera_speed 2.1 y hooks de cámara no se tocaron.
- Dictamen: útil; permite revisar video aceptado sin modificar el original. No mide píxeles ni
  demuestra sincronización por sí solo.
- Límites: ±2 fotogramas; audio subjetivo humano; PNG escalados a 640 px de ancho no sirven para
  medición fina de píxeles.
- Medición: ejecución/preparación/revisión no medidas; ahorro no medido.
- Siguiente: conformidad del owner; reutilizar el mismo flujo en la próxima toma autorizada.

## 20261114-ffmpeg-center-calibration — 2026-11-14 UTC — revisión del catálogo
- Tipo: uso real; skill local3.6.0/Python3.13. Runtime `893833b1…` JP.
- Comandos: `probe.py _work/recordings/bag1-center-calibration/review.mkv --json-brief`;
  `look.py` mismo input `--tiles 4x2 --width 1280 -o _work/gaso/drift/end-center/calibration-sheet.jpg`,
  primero `--dry-run --json`, después ejecución.
- Resultado: video59.85s/1920x1080/60fps/H264+FLACstereo; hoja1290x366 revisada,
  junto a `calibration-edges.jpg`1600x780 de las diez capturas requeridas.
- Evidencia/hash de input: manifiesto aceptado en `_work/recordings/bag1-center-calibration/manifest.json`.
- Contraste: ocho transiciones con retratos correctos y ventana sin cubrir; catálogo ligado al runtime.
- Dictamen: útil para revisión visual de navegación, no prueba de centrado. Preparación/ejecución/revisión
  y ahorro no medidos. No se modificó el original; precisión ±2frames estimada/audio subjetivo humano.
- Siguiente: inspeccionar la grabación de partida solo tras su aceptación técnica.

## 20261114-ffmpeg-block4-selector — 2026-11-14 UTC — primer nombre tras retorno

- Uso real del skill local: `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py
  _work/recordings/block4-selector-cal/owner.mp4 --json-brief` y mismo probe para
  `block4-selector-return/owner.mp4`; manifest de ambas capturas accepted=true.
- Entrada del primer retorno: runtime23bbdabd,203.433991s,1920x1080,media31.939fps
  (WGC VFR, no confundir con59.9408Hz del juego). No se conformó ni retocó el original.
  `look.py <owner.mp4> --at 27 --at 75 --at 130 --at 164.4 --at 168.7 --at 173.3
  --at 180 --at 188.9 --at 193 --at 196 --at 199 --at 202 --no-timecode --width480
  -o _work/gaso/block2/block4-selector-return-overview.png --json-brief`, precedido
  por dry-run. `--at` produce PNGs separados (no una hoja aunque se indique tiles);
  composición PIL ordenada numéricamente, sin alterar fotogramas.
- Hoja revisada: READY/baile/final, victoria Heat y dueto natural fever2; al retornar
  retrato Gas-O, pero nombre BI-O en gf17557 y GAS-O desde196s. Hallazgo útil que
  impide cerrar la corrección parcial y motivó localizar el consumidor nativo.
- FFmpeg resuelto por skill: D:/ffmpeg/bin/ffmpeg.exe, instalación2024-09-19-git-0d5b68c27c
  previamente verificada, distinta del backendWGC8.1. Tiempos por --at en VFR pueden
  saltar al siguiente fotograma disponible; se mantiene límite estimado±2frames.
  Audio subjetivo no evaluado. Ahorro no medido. Siguiente: revisar nueva toma e709c2f8.

### Resultado del nuevo consumidor (e709c2f8)

- Nueva captura `block4-consumer-return` accepted=true, owner.mp4 analizado con
  probe.py y look.py (`--at168/180/188/193/194/195/196/199/202 --no-timecode --width480`;
  dry-run y ejecución separados). Hoja `block4-consumer-review.png` revisada:
  primera muestra del selector gf17532/t193.400 ya GAS-O (retrato/nombre/fondo),
  Heat preservado; sin BI-O transitorio hasta202s.
- `bag2_record.py frames --tag block4-consumer-return --frame17532 --span18 --step1`
  reutiliza look.py sobre review.mkv.37muestras ordenadas por tiempo; recorte PIL
  de ambos nombres en `block4-consumer-first-name-frames.png`, todas GAS-O/Heat.
  No confundir muestras solicitadas con imágenes únicas: WGC VFR puede repetirlas.
- Dictamen: útil, permite aceptar técnicamente la corrección para esta pareja;
  conformidad del propietario/matriz de lados siguen aparte. Precisión±2frames
  estimada, audio subjetivo no juzgado; ahorro no medido.

## 20261115-ffmpeg-recovery-calibration — inspección del guard1

- Herramienta existente v3.6.0: `scripts/probe.py
  _work/recordings/block4-recovery-cal2/owner.mp4 --json-brief`;
  salida `_work/gaso/block2/recovery-cal2-probe.json`.
- Video54.384s,1920x1080,H.264; grabador aceptó reloj/audio sin alterar
  gates. Imágenes de navegación contrastadas aparte en hoja PIL reducida.
  Útil para verificar formato, no demuestra recuperación ni audio subjetivo.
  Tiempo/ahorro no medidos; siguiente: inspección de la toma save/load.

### Diagnóstico de la primera toma save/load (rechazada)

- probe.py owner.mp4:43.05s. look.py raw.mkv --at38 --width960, dry-run
  y ejecución, salida recovery-load-menu.png. Inspección: menú SAVE STATES
  abierto en slot01 vacío, no CAUGHT avanzando. Coincide con ausencia SAVED/.pst
  y heartbeat congelado. Fuente framework distingue event-drain y pause-loop;
  corrección limitada al wrapper. Útil para diagnóstico de entrada, **no**
  validación de juego porque manifest accepted=false. Tiempo/ahorro no medidos.

### Tercera toma: evidencia diagnóstica aceptada, no recuperación

- probe.py owner.mp4 y look.py raw.mkv --at38 --width960 (dry-run+ejecución)
  en block4-recovery-load3. Still recovery-load3-menu.png inspeccionado: F7,
  slot01 vacío, no se guardó. Coincide con log sin SAVED/.pst y trial saving.
  Manifest accepted=true pero flujo pedido no realizado; no confundir ambos.
- Útil para refutar la fiabilidad del margen25ms y detener repeticiones sin
  señal de disponibilidad. Sin juicio de audio subjetivo ni aceptación CAUGHT.
  Tiempo/ahorro no medidos. Próximo paso interno de sincronización del menú.


## 2026-11-28 — Análisis comparativo y recorte `dance_only.mp4` del humo de Gas-O
- Propósito: analizar el humo nativo en `Bust a Move Dance & Rhythm Action - Gas-O vs Heat.mp4` frente a `center-no-finish-gaso-heat2/dance_only.mp4`, validar fotograma a fotograma la nueva toma aceptada `gaso-smoke16-accepted` y entregar `dance_only.mp4`.
- Comandos: `probe.py` sobre ambos vídeos base y `gaso-smoke16-accepted/owner.mp4`; `look.py --at ... --width 640 --overwrite` sobre intro BAG1 (`3.6..5.6 s`), intro anterior BAG2 (`6.0..8.0 s`), intro/WIN3 `gaso-smoke16-run`, `gaso-smoke16-final` y `gaso-smoke16-accepted/dance_only.mp4` (`0.5, 4.1..5.1 s`); `cut.py "D:\Dev\Recomp\BAG2JP\_work\recordings\gaso-smoke16-accepted\owner.mp4" -o "...\dance_only.mp4" --start 83.5 --end 257.1 --accurate --preset veryfast --overwrite --json-brief`.
- Evidencia: `look.py` reveló en `grid_bag2_6to8.png` tanto el oscurecimiento por `ABR=0` como el borrado de `"GA"` en el HUD `"GAS-O"` al escribir `(768, 256)`; en `gaso-smoke16-accepted/bag1_vs_bag2_smoke_compare.png` y `grid_accepted_dance.png` confirmó visualmente el humo aditivo 1:1 de 16 frames y HUD íntegro. `cut.py` verificó `output_duration = 173.600 s`, `duration_error_ms = 0.0`, `av_start_skew_seconds = 0.0`.
- Validación independiente: respaldado por `gaso-smoke16-accepted/manifest.json` `"accepted": true` y telemetría `gaso_smoke f8034`.
- Resultado: **útil**. Tiempo/ahorro no medidos; un error menor de CLI inicial (`--cols` en lugar de `--tiles` / `--at` repetible) corregido con `look.py -h`. Siguiente: entrega al propietario.


## 2026-11-28 — Inspección y recorte `dance_only.mp4` de `gaso-fast-run2`
- Comandos: `probe.py` y `look.py` sobre `_work/recordings/gaso-fast-run2/owner.mp4` (`0.5, 1.5, 2.6, 13.775, 14.175, 14.575 s`); `cut.py "...\gaso-fast-run2\owner.mp4" -o "...\dance_only.mp4" --start 9.5 --end 183.1 --accurate --preset veryfast --overwrite --json-brief`.
- Evidencia: `grid_fast2_check.png` confirma Stage Select Gas-O vs Heat a `0.5 s`, transición confirmada a `1.5 s`, humo aditivo 16-frame íntegro en `13.775..14.575 s` y HUD `"GAS-O"` sin corrupción. Respaldado por `manifest.json` `"accepted": true`.
- Resultado: **útil**. Tiempo/ahorro no medidos.


## 2026-11-28 — Inspección y recortes de Double Fever Time natural (`gaso-duet-nat2`)
- Propósito: verificar fotograma a fotograma la grabación aceptada `gaso-duet-nat2` (inicio del escenario, humo 16-frame, secuencia completa de Double Fever Time, pose final y regreso al selector) y entregar `dance_only.mp4` + `duet_fever_only.mp4`.
- Comandos: `probe.py _work/recordings/gaso-duet-nat2/owner.mp4 --json`; `look.py` en `9.5, 10.2, 10.8, 14.4 s` y `181.5, 183.0, 184.4, 185.5, 186.8 s`; `cut.py` de preview `157..187.95 s` + `look.py --tiles 4x4 --width 1440` (`duet_fever_sheet.png`); `cut.py` exactos (`--accurate`) para `dance_only.mp4` (`10.6..185.0 s`, `174.400 s`, `duration_error_ms = 0.0`, `av_start_skew_seconds = 0.0`) y `duet_fever_only.mp4` (`157.5..185.0 s`, `27.500 s`, `duration_error_ms = 0.0`, `av_start_skew_seconds = 0.0`), más verificación de borde en `dance_only.mp4` (`0.2 s` y `173.7 s`).
- Evidencia: `_work/recordings/gaso-duet-nat2/duet_fever_sheet.png`, `dance_only.mp4`, `duet_fever_only.mp4`, respaldados por `manifest.json` `"accepted": true` y `bag2jp_anim_trace.log` (`fever2` `f011499`, `anim128/132/134` P1, `anim129` P2).
- Resultado: **útil**. Tiempo/ahorro no medidos. Siguiente: conformidad del propietario.
### 2026-11-29 — Frida native/rebuilt motion comparisons

- Purpose: inspect window-only BAG1 Frida references against rebuilt BAG2 DV,
  avoiding stock Comet as a substitute. Installed skill `scripts/look.py` used
  with `--at 1 --width 480 --no-timecode` for name sheets and `--compare`
  `--at 2 --width 960` for34letter and12role pairings. Commands/scripts retained
  under `_work/frida/motion-audit/`; source videos preserved.
- Inputs: `clips/b1_*`, `clips-rebuilt`, `clips-reviewed`; reviewed bank SHA256
  `97e5586e33db267ed1f4fe34ca4ae24c14d8914d94a4c7ac56964f9764cdc4e8`.
  Motion hashes unchanged across attack-event-only revision, independently
  checked in `reviewed-motion-preservation.json`.
- Evidence: name sheets and all overview sheets inspected. Original normalized
  name crop hit letterbox/skull instead of text; corrected extraction with PIL
  from skill-generated full frames, retaining original crops. Correct TIRED
  pairing uses BAG2slot78/native69, not gameplay request-name assumptions.
- Outcome: useful name/provenance and diagnostic pose evidence, not synchronized
  timing proof. Different local phases preclude declaring visual equivalence
  from equal video seconds. Earlier official takes rejected for missing clock;
  these comparisons do not turn them into accepted recordings.
- Measured elapsed/manual savings unknown. Next: inspect accepted clocked take
  with event/frame mapping; no ±2-frame precision or subjective audio claim.

## 2026-11-29 - Dance View dispatch rerun stills
- Used `D:/ffmpeg/bin/ffmpeg.exe` only to downscale winshot navigation PNGs (480 px) and hstack two
  `bag2_record.py frames` stills (gf13700, gf27900) of `frida-dispatch-rerun-20261129`. Pixels confirmed
  BAG2JP Dance View, Frida and menu labels A/FEVER2. No audio/loudness check (not needed for dispatch).
- Outcome: useful, trivial; no rework.

## 2026-11-29 - Frida per-slot visual check (host-only, reused recordings)
- Purpose: fill a visual verdict for BAG2 slots 0-100. No new recording or game run.
- Command: `ffmpeg -ss <t> -i <src> -frames:v 1 -vf crop=...,scale=-2:150` via
  `_work/frida/motion-audit/make_visual_check_sheets.py` (5+5 frames/slot, 14 sheets) and
  `make_visual_check_dense.py` (10 BAG2 vs 14 BAG1 frames, 17 ambiguous slots). Inputs: accepted
  `frida-dispatch-rerun-20261129/owner.mp4` (gf->time from `heartbeat.csv`, overlay gf matched: 13655
  at dispatch 13654) and BAG1 `clips/b1_*.mkv` chosen by `full-dv-coverage.json` native_references.
- Result (`visual-check.json/.md`): match 75, mismatch 6 (slots 8, 22, 56, 59, 61, 99), not_observed 20;
  FEVER1 (101) no_reference. Dense pass reversed sparse doubts for DODGE/GUARD/SOLO 8 B/D/F.
- Limits: not beat/phase aligned; match = same pose vocabulary. A mismatch may be a wrong BAG1 reference
  clip rather than a wrong bank slot. No independent second reviewer; owner judges motion quality.
- Outcome: useful triage. Elapsed ~25 min incl. review; savings unknown. Next: phase-aligned recheck of
  the 6 mismatches against the BAG1 animation index (bytes) before changing any mapping.

## 20261130-ffmpeg-frida-fresh-boot-002
- Tipo: uso real; scripts skill `probe.py .../raw.mkv --json-brief`; `look.py .../raw.mkv --tiles 3x2 --width 960 -o _work/frida/phase5/fresh-boot-blocker-sheet.png --dry-run --json`, luego sin dry-run. FFmpeg review instalado D:/ffmpeg/bin; no re-encode del original.
- Entrada: `_work/recordings/frida-phase5-fresh-resume-c-japanese/raw.mkv`, candidatoEXE8c95c77b/payloadb07d842a; JP fresh-boot sin input/snapshots.
- Resultado:36.884s,1920x1080/60fps H264yuv444p,0audio; sheet968x366. Inspección visual3x2: intro ENIX/FrameGraphics/baile progresa5.150..35.367s; no evidencia de freeze. Esto NO es revisión gameplay fotograma a fotograma ni audio exacto aceptado.
- Contraste: grabador0heartbeats/finalize1, feature trace=false y logs históricos. Dictamen útil diagnóstico, no aceptación. Ahorro/retrabajo/tiempo total no medidos. Siguiente: conservar rechazo y usar grabación con trace habilitado para cobertura real.

## 20261130-ffmpeg-frida-jp-review-003
- Tipo: uso real; skill probe/look/cut, D:/ffmpeg/bin/ffmpeg.exe, JP f accepted:true/process. Review.mkv se conserva intacto.
- Probe y4x3sheet revisados; bag2_record frames gf20137 span12 step1(25frames) y gf20288 span6 step2(7frames), reducidos/orden numérico y revisión visual secuencial: fin de baile→negro→selector. No ±2frames garantizados; no Fever observado. Evidencias resume-f-jp-*.png/json/log en _work/frida/phase5.
- cut FLAC30..40s: stream-copy produjo duración incorrecta y skill hizo fallback automático a FLAC lossless sample-accurate10s; plan/result conservados. No original sobrescrito. Audio-probe evidencia separada.
- d loudness measure-only: -27.6LUFS/-15.5dBTP/LRA3.8, no normalización; no aceptación subjetiva. Dictamen útil para imágenes/medición, ahorro/tiempo total no medidos. Fuente/hashes jp-audio-probe-hashes.json y manifest del recorder.


## 2026-11-30 Frida natural Ending View rerun (bounded seat)
Purpose: fresh-boot movie/dance/credits/natural root33 to stable root7, no PST/skip.
Exact commands, input hashes, MCP queries, failures and independently verified
results: `_work/frida/phase5/ending-natural-rerun.md` and sibling JSON.
Evidence `_work/recordings/frida-phase5-ending-natural-20261130/`.
Original capture accepted:true;160target and backup hashes restored,150saves,
0games; media hashes independently verified. Invocation391.63s; no measured
savings. No campaign/whole Phase5 or subjective audio acceptance. Next: lead owner
conformity and separate remaining coverage. Ghidra overlay query uninitialized;
FFmpeg frames wrappers' stderr INFO surfaced as PowerShell exit1 despite all
25-frame sheets generated. Verifier ASCII-tag assumption corrected to LE bytes;
one long DC read timed out with same running process retained. Evidence-finalizer
one-line shell attempt had a SyntaxError before writes; this file replaced it.

## 20261130-frida-stage-gap — whole effect intervals, cropped adjacent review

- Input: accepted original `frida-phase5-stage-jp-gap-20261130/review.mkv`,
  SHA5902abbbd5b26916be93590524764aa1c71d07c33540a95a8c126bd478143bb5.
  owner.mp4 SHAb8421f7b08e867574e5748e39d2405c02f58c5f5e19d85790e0de033ef81dd28.
  Existing installed reviewFFmpeg atD:/ffmpeg/bin; no install/upgrade/raw invocation.
- `stage_gap_review_frames.py` calls `bag2_record.py frames --tag <tag> --frame
  9879|11913 --span45 --step1`, which uses skill look.py. Both commands0;
  91stills each (182total), time161.613–163.117 and195.548–197.051, normalized fixed
  crop[.07,.16,.93,.94], six sheets+two overviews individually inspected. Covers
  complete60frame windows, not60unique displayed images promised. Original stills
  retained. Frame/source/sheet hashes in stage-gap-frame-index.json.
- Skill probe command `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py
  _work/recordings/frida-phase5-stage-jp-gap-20261130/owner.mp4 --json-brief`:
  exit0,277.517007s,1920x1080,H264/AAC stereo44100, VFR suspected/avg33.925fps.
- Result: white-line streaks plus later green leaf-like particles visible; exact
  3/2simultaneous count not proved by pixels. L1 gradual dimming visible in near
  stable view; L2 low angle/occlusions and cut~196.214s inside transition prevent
  complete RGB attribution. Sway isolated remains unproved. Camera unchanged;
  gray/white regions observed, no proved lost-texture/GTE diagnosis/native comparison.
- Main stage/watch authorities checked with MCP and original/ported bytes; input
  timer is notRGB. No meanRGB global statistic promoted to PASS. No ±2frame guarantee
  or subjective listening/sync claim. Capture process audio accepted separately.
- One restoration verifier ran concurrently with this own frame extractor and
  correctly rejected its ffmpeg PID; verified again after extraction, no new game.
  No modelGPU/game concurrent with extraction/probe. Total time/savings unknown.
  Full outcome/restoration/remaining: `_work/frida/phase5/stage-gap-closure.md/json`.


## 20261130 Frida replacement review, after serial recording shutdown

Existing FFmpeg skill probe/look --dry-run --json then real look; bag2_record frames span6 step2 anchors7254,15800,16693,17024. Command wrapper py -3.13 -B _work/frida/phase5/review_replacement_variant.py. Original accepted manifest and media preserved;28adjacent stills+9overview views reviewed. New P1/BJP replacement startup117.729..117.930s displays numeric atlas-like fragments instead of legible READY/GO; same issue seen in deleted take, cause unproven. Visible paired Fever260.293..260.494s, final pose275.191..275.394s, selector280.713..280.912s. No solo/sync/sway/color/census/camera-fidelity inference. New media hash and all archived files/stills independently verified; sources never deleted. Scratch broad tag replacement initially altered tag, failed before extraction; fixed exact string, no rerun recording. No GPU model/game concurrent with media extraction. Evidence campaign-variant-validation.md/json, variant-recapture-overview and4event sheets. Extraction duplicates not unique frames guaranteed; display latency uncalibrated; human subjective audio pending. Total savings unknown.
