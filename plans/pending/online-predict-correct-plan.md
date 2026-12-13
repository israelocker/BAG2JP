---
title: Online predict/correct (rollback-lite) for BAG2JP netsync
status: pending-approval
created: 2026-12-13
owner_rules: prediction NEVER triggers an attack; attacks only from a confirmed peer step; fever is low priority
---

# Online predict/correct: plan de trabajo

## Objetivo
Que cada jugador juegue sin congelaciones y que el baile y el puntaje del rival
se corrijan cuando llega su paso real. El resultado final (score, COOL, combo)
tiene que ser idéntico en las dos PCs.

## Reglas duras del owner (2026-12-13)
1. **La predicción nunca lanza un ataque.** Un ataque solo se ejecuta cuando llegó
   el `M_STEP` real del rival y ese paso trae un ataque. Si el paso real llega tarde
   respecto a la ventana del ataque, el ataque se aplica en la siguiente ventana
   válida o se descarta, nunca se inventa.
2. Fever: prioridad baja. Solo se habilita desde datos confirmados. No hay fase propia
   salvo que la evidencia muestre que hace falta.
3. Se mantienen las reglas de AGENTS.md: Ghidra obligatorio para RAM/hooks,
   despliegue solo en `BAG2JP-exp-8mb` + `_work/netplay_peer2`, cold review para
   `mods-src/**`, validación grabada con `tools/test/bag2_record.py`.

## Estado de partida (evidencia)
- `mods-src/bag2jp.feature.netsync/src/bag2jp_netsync.c`: `NS_WAIT_MAX` estaba en 0
  desde el commit 41f9fcf. Con 0 el rival siempre puntúa como miss y los relojes se
  separan unos 238 vblanks (~4 s) al final de la canción (logs de la partida del owner,
  barra 380: P1 1260 vs 0). Ahora está desplegado de forma provisional con 36
  (build FB4E57A870AE). **Todavía no se validó en juego.**
- Flujo actual: `ns_gate_body` (~L1069-1111) cierra la barra, envía `M_STEP` y espera
  `s_theirs[(bar/4)&63]`. `ns_advance_body` (~L1114) retiene el beat. `ns_hook_body`
  (~L1128-1157) escribe la barra local desde `s_mine` y la rival desde `s_theirs`, o
  un miss (`state=-1`). `ns_check_scores` (~L866) detecta `OUT OF SYNC`.
- Sin desplegar ni probar: click de ratón en READY/START (en la misma build).

## Fase 0: preparación (sin tocar el juego)
- 0.1 `git status`, preservar el delta existente y correr `tools/workflow/bag2_workflow.py preflight`.
- 0.2 Validar la línea base `NS_WAIT_MAX=36` con una partida de 2 instancias grabada.
  Registrar en los logs el score final de ambos lados, las líneas `OUT OF SYNC` y el
  desfase en vblank por barra. Esta es la referencia contra la que se compara todo.
- 0.3 Crear `tools/test/netsync_log_diff.py` (host): parsea los dos `bag2jp_netsync.log`
  y reporta por barra: v-blank de cierre en cada PC, desfase, si el paso rival llegó
  a tiempo o tarde, el score de cada lado y la primera divergencia. Necesita test unitario.

## Fase 1: reloj común (elimina el desfase de ~4 s)
- 1.1 Ghidra: localizar el contador de posición de canción/beat que ya usa
  `ns_advance_body` y confirmar la dirección, el módulo y la región.
- 1.2 Protocolo: el host fija un frame de arranque acordado en `match_start`
  (con margen ≥ 2×RTT). Ambos arrancan la canción en ese frame local.
- 1.3 Cada N barras se envía `M_CLOCK {bar, vblank_offset}`. Si el desfase es mayor
  que 2 frames, se retiene el beat 1 frame (o se adelanta 1) y se repite hasta alinear.
  Nunca se hace un salto ni se congela más de 1 frame seguido.
- 1.4 `NS_WAIT_MAX` vuelve a 0 (sin esperas) cuando el reloj está alineado. Una espera
  corta solo queda como red de seguridad si el desfase supera un umbral.
- Aceptación: desfase máximo ≤ 3 frames durante toda la canción, en una partida
  grabada, sin cortes audibles.

Nota de implementación (2026-12-13): el acuerdo de arranque (1.2) **ancla** el reloj
común, no reinicia la canción: cuando empieza el baile la música ya corre, así que el
host fija un vblank de referencia y ambos cuentan desde él (anotado también en
`notes/online.md`). El mensaje es `M_CLOCK {bar, start, clock, vblank, match}`
con `bar = -1` para el arranque. El código vive detrás de `BAG2JP_NETSYNC_CLOCK=1`
(apagado por defecto) y aún no se validó en juego.

## Fase 2: predicción y corrección de puntaje/paso
- 2.1 Ghidra: mapear por lado los campos score, COOL, right/combo, el estado de la
  barra y los flags de ataque. Partir de lo que ya escribe `ns_hook_body`. Documentar
  las direcciones y las palabras originales en `notes/online.md`.
- 2.2 Si falta el paso rival al cerrar la barra, se escribe un paso **predicho**
  (acierto normal, timing neutro) con un flag interno `predicted=1`. **Con los bits
  de ataque a cero.** Es un guard explícito en código y en test.
- 2.3 Cuando llega el paso real de una barra predicha:
  - acierto real: se corrige timing/COOL si difiere;
  - fallo real: se revierte el delta de puntaje/combo que aplicó la predicción;
  - en ambos casos, el score/COOL/combo del rival se sobrescribe con lo que reporta
    su PC (cada PC es autoritativa para su propio jugador).
- 2.4 Ataques: solo se aplican desde pasos reales (`predicted=0`). Si el paso real con
  ataque llega después de su ventana, se aplica en la siguiente barra válida o se
  descarta según lo que soporte el juego (decidir con evidencia de Ghidra; dudas →
  owner).
- 2.5 `ns_check_scores` compara los valores después de la corrección. `OUT OF SYNC`
  debe desaparecer.
- Tests de host: tabla de casos (sin step / step a tiempo / tardío acierto / tardío fallo /
  tardío con ataque / step duplicado / barra fuera de anillo de 64).
- Aceptación: score final idéntico en ambas PCs. Cero ataques salidos de una predicción
  (verificado en el log con una línea `attack applied bar X source=real`).

## Fase 3: corrección visual del fallo
- 3.1 Ghidra: localizar cómo el juego elige la animación de fallo y si se puede forzar
  a mitad de barra sin romper la transición (aplicar `bag-animation-matching` a la
  transición predecesora).
- 3.2 Si el paso real es un fallo y la animación predicha (acierto) ya empezó, se corta
  hacia la animación de fallo en el siguiente punto seguro.
- Aceptación: grabación revisada fotograma a fotograma, sin poses rotas. Juicio visual
  del owner.

## Fase 4 (opcional): fever
Solo si las fases 2-3 muestran divergencia. El fever se activa desde scores confirmados.

## Validación por fase
- Partida de 2 instancias (`BAG2JP_FORCE_ONLINE=1`, `BAG2JP_ANIM_TRACE=1`,
  `BAG2JP_AUDIO_DUMP=1`), grabada con un `manifest.json` aceptado.
- `netsync_log_diff.py` sobre ambos logs. Se adjunta su resultado.
- Latencia simulada (si es posible, retardo artificial en el envío para forzar pasos
  tardíos).
- Cold review una ronda por cambio de runtime. Commit local por fase verificada.
  Actualizar `notes/online.md` y `_work/current-state.json`.

## Fuera de alcance
Rollback completo del emulador (RAM/GPU/SPU/CD) porque no es viable. El stutter
del BGM del lobby es una tarea aparte.
