---
id: online-play-netsync
title: "Online: implementación y límites de evidencia"
tags: ["online", "netsync", "reference"]
summary: "Distingue código netsync, pruebas locales históricas y aceptación real entre máquinas todavía no acreditada."
related: ["notes/character-import-testing.md", "notes/project.md"]
created: "2026-10-29"
updated: "2026-12-12"
edited: "2026-12-12"
doc_kind: reference
---

# No equiparar versus local y online

Fuente propia: `mods-src/bag2jp.feature.netsync/src/bag2jp_netsync.c` y manifest
del paquete. Revisar código/pins del framework para mensajes/transporte: una
lista de servidores en una nota no demuestra disponibilidad ni seguridad actual.

Hay dos vías distintas: netplay del framework y sincronización de resultados
de pasos del título. No aplicar opciones/limitaciones de una a la otra.
Cambios de assets o timing requieren revisar identidad de contenido de ambos peers.
Dos selecciones que coinciden visualmente no prueban sincronización musical.
Inventariar qué cubre realmente la identidad/fingerprint de la implementación
activa y qué queda fuera: runtime, mods/opciones, payload/índice, región y timing
pertinentes. Un campo igual entre peers no prueba igualdad de inputs excluidos de
ese campo. Contrastar código/bytes antes de prescribir otro formato o afirmar un
bug; esta regla no cambia protocolo ni autoriza conexión o prueba online.

El [registro histórico](archive/online-before-audit.md) documenta experimentos de
dos procesos en una máquina (LAN, relay, direct IP), barreras, focus pause y audio.
No se revalidaron redes ni brokers durante la auditoría. Las pruebas entre dos
PC reales/redes distintas y rematch/resultados no quedan acreditadas por ese registro.
No presentar `test local` como Internet/NAT aceptado ni habilitar conexiones por
seguir un ejemplo histórico.

Para aceptar un cambio online: identidad igual, inputs de ambos peers,
avance/barriers, desconexión/focus, final/retorno, ajustes preservados y evidencia
de ambos extremos. Latencia subjetiva necesita escucha; `buffer_ms` no es medida
de latencia total ni un valor obligatorio para todos los equipos.
# Development configuration audit — 2026-11-29

Owner requested disabling experimental test mods and explaining server/path drift.
Evidence and original config backups: `_work/release-audit/dev-config-backup-20261129/`.

- Nine installed `bag2jp.test.*` manifests were already effectively disabled
  (Heat stage explicitly off, eight other manifests default off). Previous chat
  assertion that all nine were active was incorrect. All nine now have explicit
  `enabled = false` entries in exp-8mb `mods/state.toml`. Autoplay and anim-trace
  were enabled; both disabled, including autoplay's three activation values.
  Parsed TOML verification confirms other feature values/package selection unchanged.
- Installed server file had bare host:port lines, timestamp 2026-11-24 22:21:28.
  Current `bag2jp_lobby_client.c:463-490` requires `mqtt ` but falls back to three
  public brokers when none parse. `bag2jp_netsync.c:256-263` requires typed mqtt/stun
  lines. Thus claiming all online functionality broken was not justified.
  Restored mqtt prefixes, preserved four hosts and their order, added the two STUN
  entries from canonical source. Static verification: four MQTT/two STUN; no live
  connectivity or deployed-executable parser acceptance claimed. Tracked source
  at commit 89e5a7f already used typed lines; exact author/process that overwrote
  the untracked installed file is unknown, not established by its timestamp.
- exp-8mb settings.toml [disc].path and disc.cfg refer to the owner's local ISO.
  This is an intentional-use local path, not a portable release dependency.
  game.toml contains an obsolete /sessions/.../mnt VM path; settings.toml documents
  that it overrides game.toml. These paths were not modified by this audit.
  Their originating edit was not established; a portable installer must use its
  packaged relative disc path, not copy this local configuration blindly.
- No game session, save, payload or executable was changed. Changes take effect
  on next launch. No new game validation or recording was performed.
- Ghidra MCP confirmed SLPM_862.19 JP executable SHA256 ea5a1668...; bounded
  list_functions(filter=pad,limit=5) read confirmed PAD symbols. No PSX patch is
  involved in this host-config task. Goldfish executable/policy trigger not
  applicable to the installed state/server text changes and this note.
- This bounded owner request is complete. Installer release4 remains an
  unaccepted candidate: coherent latest-dev packaging and recorded validation
  remain pending; release2 rollback was only a diagnostic trial, not acceptance.

## Lobby UI: cierre espontaneo de la ventana corregido (2026-12-12)

Sintoma: con el lobby abierto, la ventana se cerraba sola a los 30-60 s
(observado en BAG2JP-exp-8mb y en la copia peer2), sin .dmp ni evento WER;
bag2jp_perf.log se cortaba sin error.

Evidencia: `BAG2JP_LOBBY_TRACE=1` + `SetUnhandledExceptionFilter` (opt-in,
escribe `bag2jp_lobby_crash.log` junto al exe). El informe de peer2 dio
0xC0000005 en `BAG2JP.exe+0x509D5D`, resuelto con `_work/symat.py` como
`drflac_read_pcm_frames_s16+0x32D`, llamado desde `bgm_decoder_thread+0x366`.

Causa: `bag2jp_lobby_ui_init` se ejecutaba dos veces por proceso (constructor
del mod y `ns_activate` en bag2jp_netsync.c:831/1170). Cada llamada creaba un
hilo `lobby_bgm` nuevo que compartia `s_dec`/`s_dec_fp`/`s_ring` con el anterior,
asi que dos hilos decodificaban el mismo `drflac*` y corrompian su estado.

Correccion: guard `s_init_done` en `bag2jp_lobby_ui_init` (mods-src/
bag2jp.feature.netsync/src/bag2jp_lobby_ui.c); la segunda llamada solo reintenta
`bgm_scan()` si la lista quedo vacia, no crea hilo ni registra hooks otra vez.
Los hooks duplicados (`bag2jp_hud_add`, `psx_host_set_input_sink`) desaparecen
con el mismo guard.

Verificacion (build 4733A0C2133F, exp-8mb + _work/netplay_peer2): una sola linea
`decoder: thread start`, `init: already initialised, scan=28`, lobby abierto por
la ruta nativa del menu (confirm de Online Match) y ambas instancias vivas mas de
2 min en mode=1 con `decoder: open src=-1` (FLAC real), mas del doble del punto
donde antes morian. Captura: _work/lc157.png. Grabacion aceptada:
`_work/recordings/lobby-fix-1212c` (manifest accepted, 799 heartbeats, 0
dropped, audio dump emparejado, jitter p99 10.9 ms), 80 s de lobby sin cierre;
stills `gf0009000_7.230s.png` y `gf0013200_77.469s.png`.

Diagnostico conservado, siempre opt-in y sin efecto si la variable no esta:
`BAG2JP_LOBBY_TRACE=1` (traza + informe de crash) y `BAG2JP_FORCE_ONLINE=1`
(injecta cursor Online Match + bits de confirm en el primer frame de menu de
bag2jp.feature.endings-view; ev_confirm). Cold review (subagente sin contexto):
sin defectos de correccion/concurrencia introducidos; su unico hallazgo real
(bgm_scan ya no se reintentaba) se corrigio antes de compilar.

Pendiente: validacion en juego grabada con `tools/test/bag2_record.py` y
conformidad del owner; la aceptacion no se deduce de esta nota.

## Predict/correct — Fase 0 (base, 2026-12-13)
- Partida 2 instancias (A exp-8mb host, B _work/netplay_peer2), NS_WAIT_MAX=36, FORCE_ONLINE+ANIM_TRACE+AUDIO_DUMP, sin autoplay (todas las barras 0xffff). Terminó con 'match finished'.
- `tools/test/netsync_log_diff.py` (+ test, 3 OK): 70 barras, offset máx 0, sin desync, score final 0/0 en ambos. A registró 70 'holding the next bar', B 0 (el host espera al invitado en cada barra).
- Grabaciones np-base-ns36-a7/b7: REJECTED por el validador (audio 100-131 ms fuera de ajuste; probable congelación por holding). Logs: _work/np_logs/base_ns36_{a,b}.log, diff base_ns36_diff.json.
- Arnés: en la versión JP **círculo (S) confirma, cruz (X) cancela**; la desconexión 'returned to main menu' anterior era X cancelando el charsel (guarda correcta, no falso positivo). Las ventanas pierden WS_VISIBLE en transiciones: rodeo _work/np_logs/unhide.ps1; dar foco con realclick.ps1 antes de sendkey.ps1.
- Pendiente: base con autoplay (BAG2JP_AUTOPLAY_2P) para ejercitar pasos/ataques; preflight falla por paths.build_root (build-win-codex vs build-win-perf-next); el validador del grabador no tolera pausas de netsync.

## Predict/correct — Fase 1.1 (Ghidra MCP, 2026-12-13)
- `0x8001ee14` (sin función definida; bytes vía read_memory) es el callback por VSync: llama `0x80022bec(0x8005f210)` y `0x80022cac()`, luego `++*(u32*)0x8005D3D0` y `++*(u32*)0x800892EC` sin condición.
- Se registra en `main` en `0x8001e994` (`jal 0x8003e014`, a0=0x8001ee14; probablemente VSyncCallback de libetc, sin confirmar).
- Consecuencia para 1.3: retener/adelantar 1 frame = ajustar `0x800892EC` (reloj que gobierna NS_BEAT vía tabla `0x8005E2F0`). Pendiente: confirmar `0x8003e014` y el efecto sobre el audio XA (el audio no sigue a ese contador).

## Predict/correct — Fase 1 clock agreement (WIP, 2026-12-13)
- Código (sin validar en juego): `bag2jp_netsync_clock.h` (lógica pura) + integración en `bag2jp_netsync.c`, detrás de `BAG2JP_NETSYNC_CLOCK=1` (apagado por defecto). Protocolo `M_CLOCK {bar, start, clock, vblank, match}`: el host fija el frame de arranque (margen 2×RTT+6), el invitado mide el skew al recibirlo; cada 4 compases ambos informan; desfase > 2 → ±1 fotograma sobre `0x800892EC`, nunca dos seguidos; alineado → espera de barra 0 (plan 1.4), si no `NS_WAIT_MAX`=36. El acuerdo de arranque es un ancla, no reinicia la canción (interpretación de 1.2 anotada en el plan).
- Tests host: `py -3.13 -m unittest test_netsync_clock test_netsync_log_diff -v` OK (gcc WSL, `-Wall -Wextra -Werror`). Sintaxis del plugin con el compilador, defines e includes reales del build: OK. Sin build completo ni partida grabada.
- Cold review (`notes/goldfish-review.md`): spec `_work/goldfish/spec-netsync-clock.md`, 3 revisores general en frío (sesiones `ses_d91e6284bffewLodPU7NI7gFi4`, `ses_d91e62845ffeZMUXcbusFYmgXT`, `ses_d91e62843ffejpffqq6926lA4X`), veredicto CON HALLAZGOS en los tres. Evidencia: `_work/goldfish/netsync-clock-verdict.json`.
- Hallazgos aplicados: signo de la actualización del skew (`+= c`), campos `NsClock` a int32 (el vblank de arranque se truncaba a los ~9 min), ancla sin mezclar contadores (skew medido al recibir), caducidad de `s_clock_known` (`NS_CLOCK_STALE` 600), descarte de `M_CLOCK` duplicado/viejo, sin espera bloqueante de 1 s, clamp del arranque tardío, `rtt` sin desbordamiento, más casos de test.
- Refutados: carrera/orden con el callback VSync (`gpu.c` llama `mod_runtime_on_vblank` antes de `psx_irq_raise(0,0)`, mismo hilo) y desfase del ancla por pausa.
- Límites/decisiones abiertos: con el reloj alineado y sin Fase 2 el paso rival llega RTT/2 tarde y puede puntuar miss con espera 0 (el plan 1.4 lo dice literalmente; switch apagado). Solo se corrige `0x800892EC`, no `0x8005D3D0` (`main` usa deltas de `0x8005D3D0`, `0x8001eb54-0x8001eb74`). Ambas PCs corrigen a la vez. `FUN_80035bf8` también lee `0x800892EC` (impacto sin verificar). La aceptación de Fase 1 (≤3 frames, sin cortes) sigue pendiente de partida grabada.

## Predict/correct — Fase 2.1 mapeo por lado (Ghidra, 2026-12-13)
- Juez: base `NS_JUDGE` `0x8005CF08` (P2 `0x8005CF2C`, +0x24). Campos: +0x08 state, +0x0C timing, +0x0E cool, +0x12 pressed, +0x14 result (lo escribe `ns_write`; el juego lo lee en L5587), +0x16 resultado juzgado (0xFFFF = miss; si no, result), +0x18 marcador (0 / 0xFFFF / 0x7B / 0xAB), +0x10/+0x11 bytes de antigüedad de input.
- Jugador: base `NS_PLAYER` `0x8005E728` (P2 `0x8005E75A`, +0x32). Campos: +0x02 command, +0x1E/+0x24 temporizadores, +0x20, +0x22 (entrada), +0x26 flags/contador de combo (el ataque calcula `(n-1)*0x28+200`), +0x2C byte de golpe, +0x2D/+0x2E flags.
- Score por lado: `NS_SCORE` `0x8005E6F8` w[2] (COOL `0x8005E798`, GOOD `0x8005E7A8`). El ataque transfiere puntos de un lado al otro (L5698-5723), así que el score cambia también de forma asíncrona por ataques del rival.
- Ataques: el juego asigna result 0x6E (ataque) / 0xAA (esquiva) (L5569/5573, solo si `DAT_8005e65a != 3`); al resolver limpia result/+0x16 y pone +0x18=0x7B (L5651). La predicción debe escribir un acierto normal con timing neutro y **nunca** 0x6E/0xAA (bits de ataque a cero; regla del owner).
- Cierre y autoplay: `func_0x800120f8(player, command)` cierra la barra (`NS_FN_CLOSE`), `func_0x80011e38` procesa el lado humano y `FUN_80099c0c` el lado no humano (autoplay).
- Sin xrefs directos en el programa principal a las bases de juez/jugador; la lógica vive en el overlay jp005 (export `_work/game/jp005_decomp.txt`, bucle L5418-5685).

## Predict/correct — Fase 2.2 predicción (WIP, 2026-12-13)
- `bag2jp_netsync_predict.h` (lógica pura) + rama en `ns_hook_body` tras `BAG2JP_NETSYNC_PREDICT=1` (apagado por defecto): si no llegó el `M_STEP` real, escribe un acierto neutro (state/timing/cool = 0) con el command del lado y `result = ns_step_result(...)`, que nunca es 0x6E/0xAA; `s_pred`/`s_pred_on[64]` se guardan para la corrección 2.3.
- No se predice en barras sin pasos (`s_mine.result == -1`): ambos PCs deben escribir «nada» o el score diverge. `ns_write(p, s, predicted)` no remapea un paso predicho.
- Tests host: `py -3.13 -m unittest test_netsync_predict test_netsync_clock test_netsync_log_diff -v` 5 OK. Sintaxis del plugin con el compilador real: OK.
- Cold review 2.2: spec `_work/goldfish/spec-netsync-predict.md`, 2 revisores (`ses_d91cabfe1ffeEV5oNV3CPmqZyX`, `ses_d91cabfdfffemZp0aEyERd0wwX`), CON HALLAZGOS. Aplicados: no predecir en barras sin pasos; `ns_write` con flag predicted; `predicted` fuera de `NsStep` (no cambia el layout del protocolo M_STEP); `s_pred_on` y limpieza al llegar el paso real; helper `ns_should_predict` con tests. No se repitió ronda (los defectos corregidos están cubiertos por tests de host). Límites: state/timing/cool neutros y el post-proceso de ataque sin verificar en juego; 2.3 debe comprobar `s_pred[slot].bar`.
- **Hallazgo que condiciona 2.2**: el propio juego convierte un acierto normal en ataque/esquiva por RNG. En el bucle (L5546-5576), tras copiar el command del jugador al result, decide al azar (`func_0x80049f24`) y escribe result = 0xAA (L5569) o 0x6E (L5573), condicionado por `DAT_8005e65a`, `DAT_8005e661`, `local_60[uVar13]` y la barra. Por tanto escribir un acierto predicho con result = command NO garantiza "la predicción nunca lanza un ataque": hace falta un mecanismo que impida esa asignación (p. ej. forzar el camino neutral) o corregirlo antes del bucle de efectos. Pendiente: analizar `bVar4` (L5540: result = 0) y `local_60` antes de implementar 2.2.
- **Posición de NS_SITE respecto al RNG**: `NS_SITE` `0x8009B084` está 12 bytes después de `LAB_8009B078` (L5572), el destino del salto de L5564; la asignación 0xAA/0x6E (L5569/5573) ocurre ANTES del hook y la lectura del result para puntaje (L5587) y el post-proceso de ataque (L5651) DESPUÉS. Consecuencia: un paso predicho escrito en el hook (result = command, nunca 0x6E/0xAA) no puede crear un ataque; el ataque ya se decidió antes. Cuidado: el hook puede sobrescribir un 0x6E/0xAA ya asignado por el juego a ese lado antes de L5651 (es el comportamiento actual con M_STEP también).
- Análisis L5418-5562 (mismo día): `bVar4/bVar5` (L5419-5430) = lado humano: con `NS_MODE` (0x8005D2C4) == 2 ambos lados son humanos, así que el juego procesa con `func_0x80011e38` también el lado del rival. `bVar4` dentro del bucle (L5535) = antigüedad de input del jugador (`judge+0x10` < `player+0x11-1`), con un forzado extra (`pcVar23[4]==6 && *pcVar23==0 && 0x37 < 0x8005E6EA`, L5537); si es cierto → result = 0 (miss por tiempo). `local_60[p]` (L5488-5497) se calcula del OTRO jugador: 1 si su +0x2C != 0 y combo (`+0x26 & 1`) impar; 2 si su +0x2C != 0 y combo par; 0 si no. Con `local_60 == 0` el juego entra en la rama L5560-5565 y si no, en la L5566-5576 que asigna ataque/esquiva. No hay forma evidente de impedir esa asignación desde los campos que escribe el mod.

## Predict/correct — Fase 2.3 corrección (WIP, sin cablear)
- Estado: `ns_delayed_correction_due(predicted, pred_bar, my_score_bar, incoming_bar)` en `bag2jp_netsync_predict.h` con asserts en el harness (incluye reuso del anillo y el caso same-bar rechazado). No está conectada al runtime: la corrección en `M_STEP` se implementó, revisó y revirtió dos veces.
- Ronda 1 (corrección en la misma barra): 2 revisores CON HALLAZGOS. La principal: el snapshot de `M_STEP` se toma en `ns_gate_body` antes de `NS_FN_CLOSE`, así que sobrescribir los totales en la barra recién resuelta borra el delta local y no aplica el real → una barra de desfase igual.
- Ronda 2 (corrección retrasada un paso, con los totales de `M_STEP(X)` que ya incluyen X-4): 2 revisores CON HALLAZGOS. P1: si el paquete llega antes de cerrar X-4 o después de resolver X, el guard falla y la corrección se pierde (no hay reintento) o se escriben totales obsoletos; `s_my_score_bar[j] == pred_bar` prueba el cierre, no la resolución; `NS_SCORE` está documentado como valor animado de presentación (L85); no se corrigen timing/COOL del juez ni combo; en pausa el poll corre en el hilo del timer.
- Conclusión: la corrección exacta necesita una ventana segura de aplicación (no garantizada por la llegada de M_STEP) o un mensaje nuevo del peer con sus totales post-resolve. Es la decisión pendiente que se elevó al owner ((a) mensaje nuevo, recomendada; (b) con retraso de una barra; (c) otra regla).
- Variante (a) implementada (`M_SCORES=13` con totales post-resolve, aplicación al inicio del cierre siguiente) y revisada: 2 revisores CON HALLAZGOS. Defecto principal: al cerrar Y se aplicaban los totales que el peer tomó al cerrar Y-4, retrocediendo hasta 3 barras ya resueltas en esta PC y provocando OUT OF SYNC; además `M_SCORES` se envía una vez sin reenvío y con el switch apagado añade tráfico. Rechazada y revertida a 45bfe37 (estado de la ronda 3): tests 5 OK y sintaxis OK. Idea refinada para la próxima sesión: aplicar `M_SCORES(Y)` en cuanto llega, solo si Y ya se resolvió aquí y Y+4 no se ha cerrado, con pendiente si llega antes del cierre de Y.
- Refinamiento elegido finalmente (en vez de M_SCORES): con el reloj acordado y predicción activa, `ns_wait_max` mantiene una espera corta `ns_clock_short_wait(rtt, skew, NS_WAIT_MAX)` = rtt/2 + max(skew,0) + 2, acotada a 36 (el plan 1.4 permite una espera corta como red de seguridad). Así el `M_STEP` real llega antes del cierre y la corrección NOW conserva su ventana. Cold review (2 revisores): CON HALLAZGOS uno, SIN HALLAZGOS BLOQUEANTES el otro; aplicados el margen de skew, el helper puro con asserts de host, `s_clock_at` al aceptar el acuerdo de arranque y el log. Límites: `s_rtt_ms` sin caducidad, la liberación del beat retenido depende de `BAR_DONE` (sin validar en partida) y el primer `M_STEP` perdido llega fuera de la espera corta (reenvío cada 6 frames).
- Ronda 3 (ventana segura, commit 45bfe37): 2 revisores CON HALLAZGOS. Aplicado: DEFER inalcanzable (la predicción solo existe después del gate, que ya fijó s_resolved_bar) → se eliminó el diferido y quedó `ns_correction_now` (solo NOW o descartar); reset de estado. Límites abiertos: con el reloj alineado (espera 0) la ventana dura una barra y la corrección puede perderse de forma sistemática; `OUT OF SYNC` falso positivo en la barra corregida (snapshot previo); un ataque real tardío no se aplica nunca (plan 2.4); `NS_SCORE` es valor animado.

## Predict/correct — Fase 3.1 (Ghidra, inicio)
- El resultado juzgado por jugador vive en `0x8005CF1E + p*0x24` (+0x16 del juez): el bucle jp005 lo escribe (0xFFFF miss, result o 0) en L5590/5599/5618/5653 y lo exporta al llamador en L5628 (`*puVar25 = ...`). La elección de animación no está en el bucle: ocurre en el llamador, que consume esa salida. Siguiente paso en sesión fresca: identificar la función llamadora y cómo `puVar25` selecciona la animación de fallo (aplicar `bag-animation-matching` a la transición).
- Avance: `puVar25 = local_78` (uint[4], pares resultado+flag por jugador; L5508/5579/5730-5771). Tras el bucle, L5837+ recorre los jugadores con `uVar17 = local_78[p]` y clasifica el resultado por la escalera 0x2a/0x28/0x24/0x1e/0x16/0x10/10/4/0x81, llamando a `func_0x8002e478(0xf,...)`; el 0xFFFF (miss) cae en la rama contraria. Siguiente: leer la rama del miss tras L5862 y decidir si se puede forzar a mitad de barra.
- Ronda 3 (ventana segura con diferido): 2 revisores CON HALLAZGOS. El DEFER era inalcanzable (la predicción solo existe después de que el gate fijara `s_resolved_bar = pred_bar`), el pendiente podía perderse o aplicarse a otra partida, faltaban resets en `ns_link`, con el reloj alineado (espera 0) la corrección se pierde en el borde, y un ataque real tardío nunca se aplica. Se simplificó a `ns_correction_now(predicted, pred_bar, resolved_bar, incoming_bar, target_closed)` sin diferido; la rama NOW queda cableada y probada (5 tests OK, sintaxis OK). Límites abiertos: pérdida sistemática con espera 0, falso OUT OF SYNC en el log de la barra corregida, y el ataque real tardío (Fase 2.4).
- L5862-5877 (Fase 3.1): para las clases de resultado 0x28/0x24/0x1e y 0x16/0x10/10 se elige animación al azar de las tablas `0x8009E920`/`0x8009E928`/`0x8009E918` y se guarda en `0x8005E2D2` (L5879).
- Corrección: `0x8005E2D2` no es animación sino una orden de sonido; su único consumidor es `FUN_80097a28` (L3787) y solo suena si `(0x8005E2D0 & 3) == 2` (`SsUtKeyOnV` vía `FUN_8002e2d0`). Las poses van por `DAT_8005cf20` (enviada en L6408-6417 con `func_0x8002a090` si `*psVar26 < 0`) y por la secuencia `DAT_8005e73e` (consumida en `FUN_800912ac`, gate en L710-715). La rama del miss no elige animación: resetea `DAT_8005e73e = 0`, `DAT_8005e740 = 0`, `DAT_8005e742 = 0` (L6007, L6034-6037) y escribe el offset temporal en `DAT_8005cf24` (L6057-6059).
- Forzar el fallo a mitad de barra es factible por la vía de la pose (`DAT_8005cf20 = 0x7b` + offset y reinicio de `DAT_8005e73e`), no solo con `0x8005E2D2`; copiar el estado completo 0x7c..0x81 (incluido `DAT_8005e740`) rompería la transición combo→nota esperada. Falta confirmarlo con `FUN_800912ac`/`FUN_800915fc` y definiendo `0x8002a090`/`0x80019d70` como funciones.
- Gate de `FUN_800912ac` (L710-715): reinicia con `FUN_800915fc` solo si `DAT_8005e6d8 != 0` y (`param_2 > 2` o (`-0x7ffa18af != 0` y hold `DAT_8005e756 == 0`)) y (último seq `-0x7ff612ec != param_2` o (último flag == 0 y `-0x7ffa18af != 0`)); después siempre guarda último seq y flag.
- Escribir `cf20=0x7b` + `cf24` y `e73e=0` a mitad de barra desde vblank: la lógica principal recalcula ambos cada frame (L5859, L5931-6007), así que duran 0-1 frame; no toca `e740/e742` (combo y predecesora intactos), pero sí puede reiniciar la animación vía `FUN_800915fc`. Pendiente: argumentos del `jal` en L716, quién escribe `DAT_8005cf24`, orden vblank→lógica→render, y cargar jp005 en Ghidra (en el programa MCP el CODE termina en 0x8005cfff).
- Confirmado en el export: el `jal` de L716 es `FUN_800915fc(iVar4)` con un solo argumento (`iVar4 = (char&0xff)*0x226 + 0x8009EAF0`, slot de animación por personaje). `DAT_8005cf24` (offset temporal de la pose, contiguo a `cf20`; `cf22` guarda la pose anterior) lo escriben el bucle de resolución (L6057, L6323/6335/6361) y otros caminos (L3085, L4927, L6225/6256/6306/6561 con 0xf8000000), y se consume al enviar la pose en L6414 y en la consolidación de L6904.
- Orden confirmado en el runtime: `gpu_vblank_tick` (gpu.c:4560-4578) ejecuta `mod_runtime_on_vblank()` (plugins, mismo hilo de emulación) → `psx_irq_raise(0,0)` (IRQ VBLANK; el callback del juego `0x8001ee14` se atiende al servicio de la IRQ) → presentación (`vblank_callback`). Una escritura de pose desde el plugin es visible para la lógica del juego que corre tras el punto del vblank (como mucho, el frame siguiente).
- Miss→pose (desensamblado `_work/game/dis_9ae00.txt`): `0x8009B180` (`a6a20016`) pone juez+0x16 = 0xFFFF; `0x8009B1B4` lo convierte en `0x8005E740+1` (cadena 0x7C..0x81) con sonido 0x108; `0x8009B208` (`ae020000`) lo exporta a local_78; `0x8009B29C` (`a6a20018`) escribe juez+0x18 = local_78 (un miss puro queda 0xFFFF, no 0x7B). Las únicas escrituras de 0x7B en la pose son `0x8009B288` (L5647) y `0x8009B2D8` (L5654, para 0x6E/0xAA).
- Segundo punto de hook posible para 3.2: `0x8009B29C` (palabra original `a6a20018`, `sh $v0,0x18($s5)`), forzando 0x7B en 0x18($s5) solo si `lh 0x16($s5)` está en 0x7C..0x81 y hay paso real tardío; no tocar 0x16 (rompería la transición de L5993-6033). Riesgos: la pose solo se envía si `DAT_8005e728 < 0` (canal libre) y con hold activo no se pasa por ahí. Falta la continuación del desensamblado desde `0x8009B400`.
- Detalle de `_work/game/dis_9ae00.txt` (cubre 0x8009AC00-0x8009B3FC): la cadena del miss nace en `0x8009B188-0x8009B1B4` (si 0x16 == -1 y 0x18 ∈ [0x7C,0x81] → 0x16 = 0x7C..0x81 cíclico; sonido 0x108 en `0x8009B1E4`); `0x8009B208` exporta y `0x8009B29C` escribe la pose si `0x20($s3) <= 0`; la única reescritura posterior de 0x18($s5) es `0x8009B2D8` (0x6E/0xAA con `DAT_8005e65a != 3`). La rama hold (L5647) deja 0x16 != -1 y salta a `0x8009B1E8`. El hold se distingue por `0x14($s5) != 0`; la distinción fina entre miss real tardío y otros 0x7C..0x81 necesita `0x8009B400+`, que no está en el archivo.
- Intento 3.2 (revertido): un hook en `0x8009B29C` forzando `$v0 = 0x7B` se implementó y verificó (5 tests OK, sintaxis OK), pero se descartó: `s_pred_on` se limpia en `NS_SITE` al aplicar el paso real y la pose de la barra X ya se envió en el resolve de X, así que el hook no puede corregirla retroactivamente. Vías viables: escritura sostenida de `DAT_8005cf20` desde vblank (0-1 frame por escritura) o parchear la condición del juego; ambas necesitan más análisis y partida.
- Pose sostenida (3.2, WIP, guard `BAG2JP_NETSYNC_POSE`): al llegar un `M_STEP` real de fallo (result 0) de una barra predicha (con `s_pred[slot].bar` coincidente) se arma una ventana de 30 frames; `ns_pose_tick` escribe `juez rival +0x18 = 0x7B` solo mientras `NS_BAR == s_pose_bar`, sin tocar `+0x1C` ni `DAT_8005e73e`. Cold review (2 revisores, CON HALLAZGOS): corregidos el armado con anillo rancio, `result == -1` tratado como fallo, la ventana sin comprobar barra, el `+0x1C = 0` sin evidencia, el wrap de la ventana (ahora cuenta atrás, pausa-aware) y los resets. Segunda ronda omitida por límite de contexto. Sin validación en juego: no consta que 0x7B sea la pose de fallo ni que la escritura sobreviva un frame.
- Continuación `0x8009B400` (generada con `analyzeHeadless` read-only sobre el proyecto headless `score-gate-jp005`/`005.dbi`, en `_work/game/pose_from_9b400.txt`): con pose (juez+0x18) != 0 se entra en `0x8009B408`; si `DAT_8005E658 < 4` → `0x8009B444`: `li v0,0x7B`, `sh zero,0x16(s5)` y `sh v0,0x18(s5)` (pose de fallo nativa; además resetea `+0x26` combo y `+0x2C` del jugador); si >= 4 → `0x8009B454`: pose 0xAC, combo+1, offsets temporales en `+0x1E` y `+0x1726(a0)` desde la tabla `0x8005E2F0`, sonido 0x15. El camino `0x8009B758` (pose 0xAB) transfiere puntos entre lados según el combo (`(n-1)*0x28+0xC8` o `+0x3E8`). `0x8005E2D2` recibe ids de sonido 0x107/0x10A (RNG). Implicación: la pose de fallo ya existe de forma nativa cuando `DAT_8005E658 < 4`; el forzado solo aportaría con umbral alto o cuando la pose ya se consumió.
