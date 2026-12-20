---
id: bag1-stage-song-heat
title: "Escenarios y canciones BAG1: Heat y Strike"
tags: ["bag1", "heat", "stage", "song"]
summary: "Receta compartida Heat/Strike, fuentes JP, audio y evidencia delimitada; campaña y escucha pendientes."
related: ["notes/bag1-character.md", "notes/character-pipeline.md", "notes/character-import-testing.md"]
created: "2026-10-30"
updated: "2026-11-06"
edited: "2026-11-06"
doc_kind: reference
---

# Escenario y canción se verifican por separado del personaje

## Ruta reutilizable y estado de evidencia (auditoría 2026-11-06)

1. Identificar disco/región y hashes. `iso_extract.py <disc.bin> list` entrega
   extents ISO en **bytes**; extraer a un directorio nuevo con `extract <out> <glob>`.
   Su lector entrega 2048 bytes útiles/sector: no sirve para conservar XA/STR raw
   completos. No ejecutar scripts de `_work` que escriban discos como probes.
2. Inventariar DFS y callbacks nativos/stock; contrastar palabras originales,
   llamadas, globales, tamaños y chart. JP y USA no son intercambiables.
   Los perfiles `tools/bag1import/profiles/stages/{heat,strike}.json` son contratos
   concretos, no heurísticas de relocación. El porter debe rechazar llamadas desconocidas.
3. Crear candidato en ruta nueva, desde la raíz del proyecto:

   ```powershell
   py -3.13 tools/bag1import/build_stage_package.py --root D:/Dev/Recomp/BAG2JP --profile strike --output <new-output>/strike_209.dfs
   ```

   `build_from_project` lee los inputs de `profile.package`; escribe DFS y JSON,
   no despliega. Strike: tres TIM nativos + dos comunes retargeteados + cuatro
   rellenos = nueve slots; modelo 44 huesos escala 3/2, intro JP + baile stock,
   lista vacía experimental. Banco0 SFX nativo se combina con bancos1..3 stock.
   El reporte conserva `experimental=true`; su texto fijo «stock sound bank» es
   obsoleto cuando `native_sfx_bank0=true`: comprobar bytes, no ese texto.
4. Revisar referencias externas/CLUT/UV, cámara, efectos, luces y lista vacía.
   `test_stage_port.py` comprueba estructura, banco0 y preservación del DBI Heat;
   la prueba aritmética de sprites no demuestra fidelidad GTE/cámara en juego.
5. Integrar candidato como fila `kind=3` conservando filas aceptadas:
   [DFS/payload/staging](character-alternate-entries.md). Mantener conjunto coherente
   payload/índice/manifest/exe y backups; no copiar el build tree entero.
6. Música: extraer el canal XA real, registrar hash/frecuencia/duración y tabla
   nativa; convertir a FLAC estéreo 44100 Hz para el decoder. La receta Strike
   exacta está abajo. No aplicar el corte/fade Heat de `song_ending.py` a Strike:
   ese adaptador procesa game/CD, requiere NumPy/ffmpeg y sobreescribe outputs.
7. Probar selección independiente del personaje, carga, canción completa,
   efectos/SFX y retorno, regresiones Heat/BAG2 y restauración de tarjetas/settings.
   Escucha humana separada. Endings/campaña: [su receta](endings-view.md).

**Qué está respaldado:** evidencia histórica conservada de carrusel15filas,
Strike209, canción completa+retorno, SFX y regresiones HeatB1/StrikeB2 listada
abajo. El propietario confirmó la rejilla/fondo negro. **No** nueva ejecución en
esta auditoría, aceptación auditiva subjetiva ni campaña completa demostrada.
Los bloques siguientes conservan revisiones fechadas; no son estado simultáneo.

Fuentes existentes:
- `tools/bag1import/port_bag1_stage.py`: motor con perfiles Heat/Strike y adaptador
  Heat conservado; no relocador validado con todos los escenarios.
- `mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_stage.c`: shim/XA y duración
  configurada por perfiles Heat/Strike. Sus constantes no se copian para otro escenario.
- `tools/bag1import/build_heat_stage_test.sh`, `song_ending.py`: adaptadores,
  no comandos de build por defecto del workflow Windows actual.

El [registro original](archive/bag1-stage-song-before-audit.md) conserva tablas,
offsets, causas y pruebas fechadas de chart, escala, callbacks y audio. Sirve
para investigar; confirmar región/palabras originales y source hashes antes de un parche.
No se repitieron estos tests en esta auditoría. La afirmación histórica «2P autoplay
verificado» no acredita por sí sola voces, canción nueva, ending ni online.

Requisitos de reutilización: inventario de callbacks/datos/chart, referencias
sin resolver explícitas, comprobación de duración y audio, efectos/cámara y
final+retorno con mods activos. No deducir canción de memoria ni del nombre
de la carpeta extraída; comparar evidencia del audio y tablas.

Las partidas Strike anteriores al port de escenario usaban **Heat BAG2** como
escenario/canción. No prueban Strike BAG1. Los candidatos visuales iniciales
conservaban audio/SFX BAG2; fueron sustituidos por las revisiones descritas abajo.

## Strike: audio profile candidate (2026-11-06)

- Implemented in `bag2jp_bag1_stage.c`: shared Heat/Strike music profiles, isolated
  XA channels, decoder switching, per-song duration override/restoration. Heat keeps
  its existing CD/game option; Strike uses the extracted game edit only.
- Native BAG2 evidence: main EXE `0x8001E3CC..1E3D8` copies stage id from
  `0x8005E666` to song byte `0x80089240`; match overlay `005.dbi`, base
  `0x8008F890`, calls `0x800358BC` at `0x800986EC` with that byte.
  Song start selects channel `index&7` and file `index>>3`; stage1 therefore uses
  `XA/BUST2_01.XA` channel1 and duration table `0x800555A8` u16 index1 (stock136s).
- JP BAG1 duration is **129s**, not the decoded file's132.053333s: native
  `0x80039A34..39A58` indexes the u32 table `0x800553F4`, entry1=129.
  Keep chart start920, frames6264, beats192; no extra fade or trim introduced.
- Source `_work/stage_import/strike/audio/dancexa1_s1.wav`: 37800Hz stereo,
  SHA256 `a05012d326579b76c53e1de96b88f2407cc4cd9ac3f2e3e2229674325903e42f`.
  `D:/ffmpeg/bin/ffmpeg.exe -hide_banner -loglevel error -n -i
  _work/stage_import/strike/audio/dancexa1_s1.wav -ar 44100 -ac 2 -c:a flac
  _work/stage_import/strike/audio/strike_game_44100.flac` produces the plugin's
  required44100Hz stereo. File14487342bytes, SHA256
  `880b02ef763284625fbfa91b7d9589f6bf2e07ea38cd0cfd535d549a47313d3d`.
  Staged as `1.0.0/bag1_music/strike_game.flac` in canonical/build/experimental
  packages; the earlier37800Hz FLAC is an unused intermediate, not deployed.
- Host regression `tools.test.test_bag1_stage_audio` failed before implementation
  and passes afterward: channel/slot isolation, Heat/Strike switching, seek, EOF,
  previous-filter chaining, stock duration restoration and external-write preservation.
- Build `20261105T235959660433Z-strike-song-profile` passed. Experimental exe
  `e29dce9774dddfd538af022dffd445b9292e621312a6cda0f924b5ae5201c7b7` deployed;
  old exe retained at `_work/stage_import/strike/audio/BAG2JP.before-song.exe`.
  Calibration `20261106T000120988911Z-strike-song-calib` reviewed,21saves verified.
  Estado de ese build: probe aún en curso entonces; resultado posterior en los
  runs 000303/002321 de abajo. No tratar este hash como ejecutable vigente.
- SFX y banco de sonido: el SEDT de Strike BAG1 tiene el banco 0 nativo (cues 4100–4102)
  fusionado con los bancos 1..3 de fever stock de BAG2 (cue 4000). Total 4 bancos, 103048 bytes.
  Empaquetado mediante `build_stage_package.py` con opción `native_sfx_bank0: true`.
  Test unitario `tools.test.test_stage_port` verifica la presencia exacta del banco 0 nativo.
- Selector de 15 filas: ampliado en `system/007.dbi` de 14 a 15 filas (Heat BAG2/1, Hiro, Kelly,
  Strike BAG2/1, Tsutomu, Capoeira, Bi-O, Shorty, Kitty-N, Gas-O, Comet, Robo-Z, Random).
  Aritmética MIPS de rand() modificada para división por 14 (`0x4924924A`, shift 2, resta de 14*q).
  Fila 5 muestra `< STRIKE BAG1 >` y miniatura `strike_bag1.png`. Fila 4 muestra `< STRIKE BAG2 >`.
  Tests `test_native_menu.py` y `test_stage_version.c` pasan al 100%.
  Run en vivo `20261106T004800028681Z-strike-15row-selector` recorrió el carrusel, seleccionó la
  fila 5 independientemente del personaje (Strike BAG2 elegido en character select), y verificó
  la carga de `entry 209 -> BAG1` y la música `strike_game.flac`. 21 tarjetas restauradas e intactas.

## Strike: candidato visual experimental (2026-11-05)

- El propietario autoriza avanzar hasta evidencia visual antes de consultarle.
  El plan sigue abierto; escucha humana y campaña real no están aceptadas.
- `build_stage_package.py --profile strike` genera209 desde datos JP: tres TIM nativos,
  atlas común reubicado, cuatro TIM de relleno, modelo44huesos escala3/2, intro JP
   y cámaras de baile BAG2. Lista de animaciones vacía experimental; banco SFX stock
   en esta revisión inicial (sustituido posteriormente).
- Tres pruebas WSL `tools.test.test_stage_port` verifican estructura, referencias de
  llamadas y Heat DBI idéntico al admitido. Payload `5acc109af8814ef86f710868bc9d1157c7164975f15af0c71f64c4350619465b`:
  19 entradas anteriores intactas, capacidad comprobada4270080≤27648000bytes.
  Fuentes y backups: `_work/stage_import/strike/candidate/`; detalle en el plan.
- Primer run `20261105T232648082595Z-strike-stage-candidate`:36s, `entry209 -> BAG1`,
  bailarines activos, suelo de rejilla, fondo negro; restauración21saves verificada.
- Corregido shim: ahora rellena niveles/flags para ids0/1, no otros; audio sigue
  limitado a Heat. Regresión C `py -3.13 -m unittest tools.test.test_bag1_stage_shim`
  falló antes y pasó después. Build `_work/workflow/20261105T233345251626Z-strike-stage-shim/`.
  Exe experimental `4624122f3435f5f3664050489f3d729957b100367391a8c2308f66d115f181ea`.
- Calibración revisada `20261105T233443293596Z-strike-stage-shim-calib`. Run posterior
  `20261105T233632011571Z-strike-stage-candidate`:12capturas de juego, separadas7s,
  muestran ataques, niebla y luces verde/rojo; entorno de rejilla sobre fondo negro.
  `stage-sheet.jpg` y logs conservados. **El wrapper agotó240s** después de capturar;
  no es una ejecución completa/aceptada. Ya no había proceso; `recover_timed_probe.py`
  restauró y verificó hashes de ajustes, controles y estado de mods. El hash previo
  de las21tarjetas quedó en memoria y no se pudo verificar tras la interrupción;
  la prueba solo configuró tarjetas copiadas. No declarar restauración total verificada.
- El propietario confirma «si corresponde» al revisar las capturas: el entorno mostrado,
  incluido el fondo negro, corresponde al escenario BAG1 esperado.
- Audio Strike completado: `strike_game.flac` (44.1 kHz, 129 s) y guard de root de juego
  `0x13` implementados y probados en vivo (`20261106T000303289538Z` y `20261106T002321415753Z`).
  Las 21 tarjetas originales verificadas intactas tras canción completa y retorno al selector.
- Selector de 15 filas completado: carrusel en `system/007.dbi` ampliado a 15 filas con
  módulo aleatorio `/14` por multiplicador recíproco `0x4924924A`, fila 5 para Strike BAG1
  (`< STRIKE BAG1 >`) y fila 4 para Strike BAG2. Verificado en vivo en `20261106T004800028681Z`.
- SFX de escenario integrados: Banco 0 nativo de `ST_STRI.DFS` (cues `0x4100-0x4102`)
  unido con bancos 1-3 de fever stock en `strike_209.dfs` (103.048 bytes). Verificado en vivo
  en `20261106T010056170156Z-strike-15row-selector`.
- Regresiones del carrusel de 15 filas verificadas en vivo: Heat BAG1 fila 1
  (`20261106T012500289564Z-heat-b1-regress`) y Strike BAG2 stock fila 4
  (`20261106T012746447672Z-strike-b2-regress`), ambas con 21 tarjetas intactas.
- Endings y campaña: `bag2jp_bag1_endings.c` actualizado para soportar modos 1 y 0 (campaña)
  además de modo 5 (Ending View); verificado con `test_bag1_endings.py`.
  Rutas de ending verificadas en vivo para Strike BAG1 A (`20261106T014236347408Z`),
  Strike BAG1 B (`20261106T014508143093Z`), Strike BAG2 stock (`20261106T014745480316Z`)
  y Heat BAG1 (`20261106T015016909315Z`), todas con 21 tarjetas verificadas.
- No se tocó la instalación estable ni se reactivó la iluminación de actor descartada.

## Strike: inventario histórico usado por el candidato (2026-11-05)

- Plan aprobado: `plans/strike-bag1-stage-song.md`; inventario histórico usado para
  el candidato experimental descrito arriba, no aceptación final.
- Preflight pasó: `_work/workflow/20261105T214104047068Z-strike-stage-inventory/`.
- `source_comparison.json` en `_work/stage_import/strike/`: extracción directa del disco
  JP `STAGE/ST_STRI.DFS` (LBA16850, 228288bytes). Su DBI **no coincide** con el anterior
   `STAGEE/ST_STRI.DFS`; las otras seis entradas sí. Base JP verificada `0x801DCDF8`;
  no reutilizar ciegamente las direcciones US ni asumir un desplazamiento uniforme.
- `inventory.json`: listados Capstone y candidatos de llamadas/referencias (incluyen
  datos embebidos; no son todavía límites de funciones ni reglas de relocación).
  Callbacks BAG2 id1 leídos del ejecutable: `0x801E33D0/33D8/3400/3420` en las tablas
  `0x80051B88/1BBC/1BF0`, `0x80054C10`, índice1. Decomp histórico disponible en
  `_work/stagedbi/bag2_209_decomp.txt`; wrappers33D8 y3400 llaman a db680 y dbb1c.
- Modelo:44huesos, conversión seca16196bytes, sin cola. Tres TIM **4bpp**; tamaños de
  bloques comprobados. No confundir el flag CLUT `8` con 8bpp. Primeros tres slots
  verificados más abajo; los seis restantes siguen pendientes.
- Reproducción: `py -3.13 -I _work/stage_import/strike/scripts/verify_stage_sources.py`;
  después `wsl.exe -d Ubuntu --exec python3 /mnt/d/Dev/Recomp/BAG2JP/_work/stage_import/strike/scripts/inventory_stage_code.py /mnt/d/Dev/Recomp/BAG2JP`.
- `jp_base_evidence.json`: destino leído de `0x80010D30` por el cargador `0x80037228`;
  `0x8001C024` copia payload+12 y borra BSS. Callbacks JP update `0x801DDC60` y setup
  `0x801DDED8`, tablas `0x80052AA8`/`0x80054CDC`, indexadas por byte0 del escenario.
- `call_matches.json`: nueve destinos externos; cinco cuerpos binariamente idénticos
  en BAG2: `4704C→442A4`, `470DC→44334`, `4707C→442D4`, `48D3C→49824`,
  `4C758→49F24` (todos con prefijo `0x800`). Los últimos son SetPolyFT4 y el stub BIOS
  rand. Las coincidencias enmascaradas confunden stubs/inicializadores: no aprobarlas solas.
   Contraste semántico posterior: MoveImage `49ADC→46C7C`, setup de luces del escenario
   `28284→23724` y update `277F8→22FF4` conservan su interfaz; no son cuerpos idénticos.
   No confundir estas luces del escenario con la iluminación de actor descartada.
- Reproducción de llamadas: `py -3.13 -I _work/stage_import/strike/scripts/match_stage_calls.py`.
- Sprite JP `0x80032BDC`: 13 argumentos. El drawer rotado BAG2 `0x8002F824` añade un
  argumento y **no sirve** como reemplazo directo. `0x8002EE10` conserva interfaz y setup
  de cámara, pero cambia la escala mediante `0x8006D98C`; solo coincide algebraicamente
  con JP si ese valor es384. No es una constante garantizada: `0x80014330` lo escribe
   desde los12bits bajos del halfword de un parámetro. Equivalencia visual aún abierta.
   `sprite_animation_checks.json`: modelo aritmético de576 combinaciones positivas
   (no ejecución MIPS). Con perspectiva384, cero diferencias; con256/512 aparecen
   476/501 diferencias. No prueba cámara/proyección ni todos los rangos/overflow.
    No aprobar el mapeo directo: evaluar un helper local que conserve la aritmética JP,
    sin modificar la perspectiva global del juego.
    Prototipo aislado posterior: `sprite_local_prototype.bin`,660bytes, copia del drawer
    BAG2 con nueve palabras originales verificadas antes de cambiar el denominador y
    los dos desplazamientos. Conserva cámara, cinco llamadas externas y tres saltos
    relativos internos; elimina la lectura de perspectiva global. No está desplegado
    ni tiene aún ubicación en el overlay. `sprite_local_prototype.json` registra hashes.
    `py -3.13 -I _work/stage_import/strike/scripts/prototype_local_sprite.py D:/Dev/Recomp/BAG2JP`
    compara los bloques aritméticos JP y adaptados mediante un intérprete limitado de
    sus instrucciones enteras:10600casos, cero diferencias (incluye negativos y
    overflow de32bits). No ejecuta GTE, cámara, asignación de primitivas ni el flujo
    completo; la equivalencia visual y la integración siguen pendientes.
- Texturas: tablas principales JP `0x80054CAC[1]→0x80053E0C` y BAG2
  `0x80054BDC[1]→0x800538EC` verificadas. **No usar `0x800538BC`** (hipótesis anterior).
  `texture_loading_audit.json` verifica tres descriptores JP (`strist1/2/3.tim`) y
  terminador, frente a nueve BAG2 y terminador; stride `0x30`. Ambos callers arrancan
  en DFS2; loaders `0x80034FD4`/`0x80031268` avanzan un archivo por descriptor.
  Por tanto, TIM JP2/3/4 corresponden a los primeros tres slots BAG2 `002/003/004`.
  Los overrides XY son−1: se conservan coordenadas de los TIM. El cargador escribe
  CLUT/tpage en descriptor+`0x14/0x16`, rectángulo imagen en+`0x28`.
  El MoveImage del DBI usa JP descriptor1+`0x28/0x2A`: destino equivalente BAG2
  `0x80053944/0x80053946`, no las referencias del DBI stock a otros descriptores.
   `texture_overwrites.json`: conservar los TIM stock005..010 cambia45palabras de las
   paletas JP (15 desde006 y30 desde007). Simulación de uploads por cabeceras TIM,
   sin runtime. Rellenar esos seis slots con copias del TIM JP4 mantiene los nueve
   archivos esperados por el cargador y cambia cero palabras nativas en la simulación;
   es candidato, no aceptación de materiales/modelo/animación. Reproducir con
   `py -3.13 -I _work/stage_import/strike/scripts/check_texture_overwrites.py D:/Dev/Recomp/BAG2JP`.
   No está terminada la construcción del archivo209.
- Referencias globales: `global_candidates.json` registra búsquedas regionales, no reglas
  automáticas de relocación. Tabla trigonométrica completa:8192bytes JP`0x8004E114`
  idénticos y únicos en US`0x80051B74` y BAG2`0x8004E488`; SHA256
  `e1a5c352df03529eeaf6bfcb3ccae70163a6303976191b27e503ee860298a006`.
  Por tanto JP`0x8004E914/0x8004EE14` corresponden a BAG2`0x8004EC88/0x8004F188`,
  conservando sus offsets, no ambos al inicio de la tabla. Reproducir con
  `py -3.13 -I _work/stage_import/strike/scripts/match_stage_globals.py D:/Dev/Recomp/BAG2JP`.
  Update JP`0x801DDC60` y US`0x801E25DC` aplican la misma selección de fase de tres
  estados a su acumulador (`JP0x8006F63C`, US`0x800774DC`); no etiquetar el primero
  como flags de beat. Los bytes comparados después (`JP0x8006F638/0x8006EACC`)
  corresponden al nivel actual/anterior US, no dos flags de beat.
  Luces: JP`0x8006EA80` contiene configs destino de72bytes, no matrices; se copia a
  `0x80075D30` al terminar la transición (`0x80027C00..`), como BAG2
  `0x8005F220→0x8005F308` (`0x80023314..`). Las matrices destino son JP`0x8006EAE0`.
  Además hay referencias indexadas omitidas por el escáner léxico: JPstage
  `0x801DDE08/0x801DDE14` escribe arrays `0x80075ED0/0x8006EBB8`; auditar también
  esas rutas, no declarar completo el inventario LUI por sus candidatos iniciales.
  Nueva dependencia del atlas común: el sprite JP lee CLUT desde descriptor
  `0x80054D9C+0x14` (`kyotu12.tim`, suma CLUT`0x2C0`) y tpage desde
  `0x80054D0C+0x16` (`kyotu00.tim`). No son los TIM propios de ST_STRI. Esos nombres
   no aparecen en el exe BAG2. Auditoría posterior `common_atlas_audit.json`: extraído
   `DFS1/G_COMMON.DFS` del disco JP. Caller `0x80036E78..88` pasa tabla `0x80054D0C`
   al cargador `0x8003532C` con cursor DFS1; cinco descriptores corresponden a entradas1..5.
   Comprobadas tres palabras originales del caller. `kyotu00.tim` es entrada1: imagen
   VRAM en palabras `(512,256,64,256)`; `kyotu12.tim` es entrada4, solo paletas.
   Su CLUT base `(992,64)` más `0x2C0` selecciona exactamente `(992,75,16,1)`,
   id `0x12FE`; SHA256 de esos32bytes
   `bac689549b18946f2622fb1c0c7f0ede945a527e36a1641d383fc3478dd4d2d2`.
   Ninguna imagen no vacía coincide por bytes con los671TIM extraídos de BAG2
   examinados; esto no cubre recursos comprimidos/no extraídos ni prueba ausencia
   de un equivalente visual. Se excluyen coincidencias triviales de imagen vacía.
   Falta decidir ubicación segura en VRAM BAG2 y enlazar atlas/paleta al helper;
   no copiar el atlas global sobre recursos activos sin comprobar ocupación.
   Reproducir: `py -3.13 -I _work/stage_import/strike/scripts/audit_common_atlas.py D:/Dev/Recomp/BAG2JP`.
   Referencias del caller: `common_loader_ref_80036e78.txt`, generado con WSL por
   `scripts/find_common_loader.py` bajo `_work/stage_import/strike/`.
- `review_stage_model_load_bag2.txt`: `0x80032A40` recibe el cursor devuelto por el
  cargador de texturas (11 con nueve TIM), copia modelo y cámara consecutivos y,
  **solo para ids1/2**, lee además el archivo siguiente de animaciones (`0x80032B00..3C`).
  Por eso209 usa slots011/012/013. Acortar la tabla a tres TIM desplazaría también esas
  lecturas; no basta sustituir tres imágenes. Se debe conservar coherencia entre tabla,
   archivos y animaciones; las animaciones stock de31huesos no están validadas con44huesos BAG1.
   Auditoría adicional:013.bin tiene dos registros de3616/1220bytes, cada uno precedido
   por su longitud, y terminador u32=0 (4848bytes exactos). No interpretar sus campos
   de cabecera como índices de hueso sin revisar el consumidor.
   `0x800125FC` construye la lista y devuelve el contador; `0x800329EC` y
   `0x800126A4` omiten sus bucles si ese contador es0. Un archivo de cuatro ceros
   representa una lista vacía en ese lector, pero **no acredita** que los demás
   consumidores ni el movimiento BAG1 funcionen con ella. Aún no sustituir013.bin.
   Evidencia: `review_stage_animation_{list,bind,init}_bag2.txt` y
   `sprite_animation_checks.json`; reproducción:
   `py -3.13 -I _work/stage_import/strike/scripts/check_sprite_and_animation.py D:/Dev/Recomp/BAG2JP`.
- Luces: destinos de matrices JP `0x8006EAE0` (0x60bytes)→BAG2 `0x8005F268`;
  countdown `0x8006EBD8`→`0x8005F2D8`; progreso `0x80075EE8`→`0x8005F3C0`;
   matrices actuales `0x80075E68`→`0x8005F350`. Restan otras globales del DBI.
- Corrección del supuesto «modo0xB»: en BAG2, el loader `0x80032A40` guarda su
  argumento stage-id en byte0 del objeto (`0x80032B44/4C`) y publica ese objeto en
  `0x80089200` (`0x80032EE4/EC`); caller `0x80033B1C/24` pasa el destino y el id.
  Por tanto, el guard del renderer compara **id de escenario11**, no un modo
  independiente. Strike usa id1: ese guard no debería excluir su escenario.
  Nueve palabras del ejecutable verificadas por `check_sprite_and_animation.py`;
  sigue pendiente probar los disparos en el escenario importado, no quitar la guarda.
- Reproducción adicional (WSL python3, rutas absolutas como arriba):
  `scripts/review_stage_equivalents.py` y `scripts/audit_texture_loading.py` bajo
  `_work/stage_import/strike/`; salidas `review_*.txt`, `texture_caller_*.txt`,
  `texture_loading_audit.json`, `perspective_ref_*.txt`. Evidencia estática, no aceptación visual.
- Siguiente de aquella fase (histórico): resolver escala/globales y consumo de
  miembros antes del candidato. La identificación anterior de 0xB como **stage-id11**
  invalida la antigua frase «modo sin identificar». El estado posterior está al
  principio; escucha humana, fidelidad restante y campaña real siguen separadas.

## Campaign mirror stage rule (2026-11-16, WIP, not tested in game)
- Bug report: campaign Gas-O BAG1 vs Bi-O CPU loaded Gas-O's stage with Bi-O's music and the song never ended. Cause: without stage picker, `b1v_wanted` kind 3 took the version of the first side playing chr 9 (P1).
- Change (current): `bag2jp_bag1_versions.c` kind 3, no picker choice, both sides same chr -> in human-vs-CPU modes 1/3/4 (FUN_80033c10 groups them by 0x8005E6C8) the stage takes the CPU side's version (`human ^ 1`); other modes: BAG1 only if both sides BAG1. VS picker (rows 0/1, 4/5, 11/12) unchanged. Build passed (`_work/workflow/20261116T230310679109Z-workflow`); not deployed.
- Campaign rival source (jp005 `FUN_800962a0`, `_work/game/jp005_decomp.txt`): rival = `0x80051334[route 0x8005E660 * 0x11 + progress 0x8005E78C]`, written to the CPU side char 0x8005E6A0 and to stage id 0x8005E666 (stage = rival). Slot 0 stock: route0 02, route1 07, route2 08, route3 01. `FUN_80096a60` advances progress after a win. Rematch slots (0x8005E688>1) use 0x8009E7F4.
- Test-only forcing: `BAG2JP_TEST_CAMPAIGN_RIVAL=<chr 0..11>` (anim-trace plugin vblank) rewrites slot 0 of all four routes while it still holds the stock byte, so the first campaign match faces that chr on its stage. Examples: 9 (Bi-O, player Gas-O BAG1), 0 (Heat, player Heat). Unset = no effect. Not run in game.
- Open: song-end with Gas-O stage untested (VS and campaign); CAUGHT logged active in a non-Gas-O match (Heat vs Heat hang suspect); VS stage choice is not cleared when leaving the select screen without reset (possible stale choice in campaign).

- 2026-11-16 (WIP, built, not deployed/tested): `b1v_vblank` clears the VS stage pick (`b1v_stage_choice_*`, `b1v_stage_version`) when root `0x8005D3D4` == 7 (title/main menu; value from archived live evidence, not re-verified), so story mode does not inherit a stale VS pick. Build `_work/workflow/20261116T231128622170Z-workflow` passed.
## VS + BAG1 stage freeze is common to Heat and Strike (2026-11-16, evidence)
- Symptom: in VS (mode 2) selecting a BAG1 stage (row 1 = entry 200 Heat, row 5 = entry 209 Strike) leaves the "HEAT VS COMET / NOW LOADING" screen frozen. `bag2jp_bag1_versions.log` logs `entry 200 -> BAG1 JP` / `entry 209 -> BAG1 JP`; root stays 0x13.
- Not a hang: `bag2jp_anim_trace.log` keeps emitting `songframe` (song running) and the EPC probe shows the main loop in the same VSync wait as at the menu (VSYNC_OBJ_178 8003DEEC, ra 8003DE50, identical stack). Only the presented image stays frozen, so the failure is in the stage draw/present path, not a blocked loop.
- Not caused by the campaign changes: the older exe 94922ABA freezes identically (`_work/recordings/old-exe-heat200`, ACCEPTED).
- Recordings (all ACCEPTED): `stale-pick`, `stale-pick-2`, `old-exe-heat200`, `epc-heat200`, `epc-heat200b`, `epc-heat200c`, `strike209b`. Last one: `_work/recordings/strike209b` (t=1:15 and t=1:50 identical NOW LOADING frame while the clock trace advances 9453 -> 11551).
- Contrast: BAG1 stages DO load and play in campaign (Bi-O stage, `camp-gaso-vs-bio-1c`), so the failure needs VS mode. Hypothesis (unverified): VS stage-select shows/loads a stage preview before the match, so the BAG1 stage DBI is already resident/consumed when the match loader requests it; campaign has no preview.
- Test-only probe leftovers in the build tree (must be reverted before any commit): `game.toml` `mod_function_entry_funcs` = 0x8002D06C/0x8001EE14/0x8003DEEC, hand-added dispatch lines in `generated/SLPM_862.19_full_04.c` and `_16.c` (backups `*.bak-epc`), `at_vsync_epc`/`at_vsync_wait` in `bag2jp_anim_trace.c`, deployed exp exe F629EBDF.
- Visual: `_work/s1.png` (frozen frame), `_work/row5s.png` (STRIKE BAG1 row).
- Live RAM comparison (2026-11-17, recorded runs ACCEPTED, watches 80089215/80089234/80089200/801E0100):
  - Stock stage (`vs-stock-heat0`, row 0 HEAT BAG2): loader state `0x80089215` reaches `0x0C`, announcer step `0x80089234` = 4, stage pointer `0x80089200` = 800B358C, match draws. `_work/vs-stock-heat0-watch.log`, `_work/vs-stock-heat0-content.log`.
  - BAG1 stage (`vs-heat1-bag1`, row 1 HEAT BAG1): state never passes 5; it oscillates 4->5 every 100 frames (f007143 onward: 4 at fN, 5 at fN+1, again 4 at fN+100), step = 1, stage pointer = 0, 'B1ST' at 0x801E0100 = 0. `_work/vs-heat1-bag1-watch.log`, `_work/vs-heat1-bag1-content.log`, visual `_work/heat1-freeze-s.png`.
  - Ghidra: `FUN_800342dc` is the VS loader state machine. Case 4 calls `FUN_8001f874(id, dest)` (id = stage file entry from table 0x80055360 indexed by stage id 0x80089240; table = 200 Heat, 209 Strike, 199 Gas-O...), which seeks and issues `CdRead(size>>11)` from the DF2_ entry. Case 5 does `FUN_8001f928()` = `CdReadSync(1,...)`: busy keeps state 5, error or a failed `FUN_8001faf8()` magic check (`*dest == 0x5F534644`, 'DFS_') sends it back to case 4. The 100-frame cycle is one completed CD read followed by a rejected magic, i.e. the swapped BAG1 stage file is read but not accepted by the VS loader, so it retries forever and never reaches state 6..0x0C (stage load). Campaign never uses this check, which is why the same entry loads there.
  - Next offline step: confirm the magic of the BAG1 payload served for entry 200 (`bag1_alt.bin` sector 4495 = 9 205 760, all zeros in the first 16 bytes, so the mapping or the payload layout needs rechecking) and decide whether the alt entry can carry a VS-accepted 'DFS_' header; otherwise the VS loader needs a scoped patch to accept the BAG1 stage header.

- 2026-11-16 Goldfish review (2 cold reviewers, uncommitted tree on 51598a7): CON HALLAZGOS. Applied: misplaced B1V_GAME_MODE comment. Refuted: rival table 0x80051334 lies inside main exe (ends 0x8005D000), static. Unverified (to check in recorded test): root 0x8005D3D4 word == 7 at menu; root never 7 between VS pick confirm and match load; demo mirror now follows 2P rule. Spec `_work/goldfish/spec-campaign-stage.md`. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

- 2026-11-17 regression after payload fix (exe A7A4A0D9, payload b14e0fe0): campaign Gas-O BAG1 vs Bi-O CPU (rival 9) loads Bi-O ship stage and draws (_work/camp-inmatch-s.png), song ends and campaign advances to match 2 vs Strike (_work/camp-after-s.png). Recording _work/recordings/fix-camp-bio ACCEPTED (59.938 fps, stalls 5). Pending: scenario 3 (VS BAG1 pick -> campaign, no leak).

- 2026-11-17 ROOT CAUSE FIXED (supersedes the "Next offline step" above; the index was correct and the root `bag1_alt.bin` read earlier is a stale unused copy). The preserved 200/209 stage files used by specs combined-ae / combined-scale32-hud had 32 KB of garbage before 'DFS_' (209 also truncated). Rebuilt payload with good copies `_work/stage_import/gaso/preserved_payload_entries/entry_200_chr0_kind3.dfs` / `entry_209_chr1_kind3.dfs` via `make_alt_entries_exact.py` (spec `_work/stage-fix-200-209/spec.json`): payload sha b14e0fe0..., 4891 sectors, index tag 0xB14E0FE0; manifests updated, check_payload_manifest 4/4. Probes reverted. Exe A7A4A0D9 (includes the `%15` stage-select fix, not specifically tested).
- Recorded validation, all ACCEPTED: `fix-vs-heat1` (VS HEAT BAG1 loads, draws, 'B1ST' resident, song heat_2bad, returns to select), `fix-vs-strike5` (same for STRIKE BAG1), `fix-camp-bio` (above), `fix-stale3` (scenario 3: VS HEAT BAG1 played to end, back to menu root 7, campaign Heat vs Comet loads Comet's stock stage: no new `entry 200 -> BAG1` line, 0x801E0100 != 'B1ST', stage ptr 800B467C vs 800AA88C in VS; `_work/stale3-row1-s.png`, `_work/stale3-camp-s.png`, `_work/fix-stale3-*.log`). Pending: owner conformity.

## Practice mode BAG1 stage music (2026-11-17)

- Cause: with the fixed payload practice (mode 3, root 0x17) already loaded the Heat BAG1 stage (entry 200, B1ST resident; recording practice-diag ACCEPTED), but b1m_stage_profile only accepted root 0x13 / 0x19 mode 4, so the BAG2 song played.
- Fix: bag2jp_bag1_stage.c also accepts root 0x17 with mode 3 (music only; b1s_vblank stage beat/score windows still gameplay root 0x13 only).
- Evidence: exe 7A950CEC, recording _work/recordings/practice-fix ACCEPTED; content log song heat_2bad + heat_2bad_japanese.flac (_work/practice-fix-content.log); frame _work/pf-inmatch-s.png. Song end in practice not observed.
- Release2 installer predates this fix; rebuild needed.

