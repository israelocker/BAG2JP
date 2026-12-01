---
id: audio-probe-evidence
title: "Audio-probe: evidencia de uso"
tags: [audio, tools, evidence]
summary: "Ensayos objetivos de plantillas de audio; no sustituyen escucha humana."
related: [notes/bag1-stage-song.md, notes/assets.md]
created: "2026-11-30"
updated: "2026-11-30"
doc_kind: evidence
---

# Audio-probe

## 20261130-audio-probe-frida-jp-001
- Tipo: uso real; Python3.13, script instalado `D:/Dev/Tools/audio-probe/audio_probe.py find _work/recordings/frida-phase5-fresh-resume-f-japanese/review.mkv _work/frida/phase5/frida-jp-template.flac --from 180 --to 260 --thr 0.45`.
- Entradas: fuente JP FLAC SHA2568b927da91fefe571ecf2cf9f52c48b15b5e57564c2ec9bd56679b15b25a070d5, segmento30..40s extraído con ffmpeg-skill cut; EXE8c95c77b/payloadb07d842a, stage199 JP fresh-boot offline. Hashes de captura en su manifest accepted:true/audio_source=process.
- Resultado:14hits, máximoNCC0.84 a215.614s, varios matches rítmicos. Compatible con canción fuente, pero no identificación regional única ni juicio subjetivo. No sync.log usado, no asignación exacta de audio a guest frame.
- Evidencia: `_work/frida/phase5/resume-f-jp-audio-template.txt`, jp-template-{plan,cut}.json; vídeo intacto. Contraste: settings songs=japanese, fuentes verificadas y escena stage199; falta file-open log de esa toma.
- Dictamen: útil acotado/inconcluso para identidad exclusiva. Tiempo/retrabajo/ahorro no medidos. Siguiente: usar log de apertura de canción en la siguiente toma; escucha humana para calidad.
