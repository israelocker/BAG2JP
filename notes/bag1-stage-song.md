---
id: bag1-stage-song-heat
title: "Escenarios y canciones BAG1: contrato compartido y evidencia"
tags: ["bag1", "heat", "stage", "song"]
summary: "Checklist por fases: cámaras, recursos, eventos por puntaje, props, render y audio; evidencia Heat/Strike/Gas-O sin aceptación universal."
related: ["notes/bag1-character.md", "notes/character-pipeline.md", "notes/character-import-testing.md"]
created: "2026-10-30"
updated: "2026-11-15"
edited: "2026-11-15"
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
   Completar el [contrato por fases](#contrato-y-checklist-de-aceptación-por-escenario)
   antes de declarar importación completa; los valores del ejemplo Strike no son
   parámetros universales ni una autorización de usar cámaras BAG2 en otro mapa.
   **Requisito obligatorio:** identificar e importar las interacciones y eventos
   del escenario que avanzan con el puntaje (`level` vs `prev_level`); no basta
   con la geometría estática ni la pista de audio.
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

## Contrato y checklist de aceptación por escenario

Detalle incorporado el15-11 al contrastar casos Heat/Strike/Gas-O. Es requisito
documental de cada importación, no afirmación de cobertura ni un nuevo conversor.
Guardar esta ficha en la nota/perfil **existente** del escenario, sin crear otra
guía paralela. Cada fila debe declarar **aplica / no aplica con evidencia /
desconocido** y distinguir requisito, implementación, evidencia nativa, test host,
prueba en juego y conformidad del owner, con hashes/revisión y límites. Un caso
aceptado no rellena celdas de otro escenario/región/modo.

### Identidad, formato y geometría

- Identificar juego, región/disco, ID, módulo/base, hashes, callbacks y acceso
  nativo campaña/VS por variante. Layout normal, especial o jefe no son sinónimos.
  Robo-Z gigante/helicóptero y disponibilidad VS siguen preguntas del owner por
  verificar en Gas-O; no inventar acceso, desbloquear mapas ni certificar campaña
  por una prueba VS/Ending View.
- Mapear miembros, orden/cursor del loader, tipos de nodos, instancias/referencias,
  transforms, colas, chart, bancos de cámara y lista de animaciones. No truncar cola
  ni vaciar animaciones porque el mapa estático ya aparezca. Justificar conservación
  stock/lista vacía y cualquier recurso no interpretado; son límites, no equivalencia.
- Registrar unidades y escala efectiva de escenario/props/actores frente a cámara.
  Contrastar transformaciones y render nativo; ×1.5, flattening y nodos de un ejemplo
  no se aplican por analogía. Si dos notas discrepan, identificar revisiones/inputs
  antes de diagnosticar un defecto del candidato actual.

### Cámaras: posición, trayectoria y transiciones son comprobaciones distintas

| Fase aplicable | Qué debe quedar inventariado y revisado |
|---|---|
| Presentación → READY → GO | Banco, disparador, trayectoria completa, encuadre y enlace al combate |
| Baile/combate | Bancos/controlador, movimientos y cambios de plano con actores y entorno activos |
| Entrada/solo/fever/salida | Selección real de pistas, duración/ritmo y continuidad al entrar y volver |
| Final y retorno | Cámara durante poses/resultados y salida sin heredar estado indebido |

Por fila registrar formato/consumidor, claves, ojo/objetivo cuando corresponda,
tiempo nativo, ritmo, duración, interpolación y condiciones de cambio. No asumir
que los últimos tres componentes son ángulos: en el banco Gas-O comprobado son
objetivo xyz. Antes de transformar, verificar tamaño, rangos y preservación de
datos que no deben cambiar. Al adaptar distancia, hacerlo respecto al objetivo
con la convención demostrada, no escalando seis valores a ciegas.

Comparar recorrido completo y enlaces con instantes/cámara equivalentes; un buen
fotograma o una fórmula host no prueban fidelidad de movimiento/GTE. Registrar
distancia/velocidad/tramos estáticos como adaptaciones **solo donde fueron
aprobadas**; conservar la adaptación Gas-O ya aceptada sin convertirla en regla
universal ni revocarla para imponer exactitud temporal nueva. Otros desacuerdos
de fidelidad quedan pendientes de decisión, no se resuelven copiando cam95.
Alcance concreto Gas-O: [Bloque3 aceptado](gaso-import.md#bloque-3-escenario-hud-y-audio-re-hit-de-heat-2026-11-14-aceptado-por-el-propietario),
toma `block3-stage-c`; allí constan payload/runtime, recorrido del intro y límites
de temporización/ventilador. Esa aceptación acotada no certifica todas las pistas.

### Texturas, recursos dinámicos y render

- Trazar miembro→descriptor→imagen/CLUT/tpage/UV, incluidos atlas comunes y sprites;
  un TIM local no necesariamente contiene todas las dependencias. Verificar bpp,
  flags reales, coordenadas, ocupación VRAM y consumidores/MoveImage antes de retarget.
- Revisar uploads/copias y paletas animadas durante las fases relevantes, con ambos
  actores y mods aplicables. Separar simulación estática de VRAM observada; una
  imagen rara no demuestra descarga/corrupción de texturas. Un negativo solo cubre
  los recursos/rangos inspeccionados, no los comprimidos o indirectos omitidos.
- Distinguir culling de pantalla, profundidad/GTE, clipping, ordenación OT y VRAM.
  Comparar cámara/fase/tiempo equivalentes y revisar todo el trayecto, incluidas
  caras tardías. Para una corrección respaldada, conservar materiales/transforms
  y superficies ajenas; regenerar el inventario del **candidato**. No subdividir
  todas las caras ni introducir bias global por el arreglo local del cartel GAS.
  Mantener la mejora de estructuras Strike aplazada; este estándar no la reactiva.
- Separar luces de escenario y actor; documentar estado/objetivo, interpolación,
  reloj y accesos indexados. No reponer el override facial Strike rechazado.
  Para partículas/sprites: emisor, trigger, lifetime, recursos/mezcla, ABI y proyección
  deben estar identificados; revisar aparición, evolución y retirada. Tests
  aritméticos aislados no prueban render integrado ni autorizan forzar efectos.

### Entorno por puntuación y props

Aplicar el contrato de la sección siguiente, ya obligatorio: para cada estado o
efecto anotar fuente de puntuación/actor(es), umbrales nativos, adaptación BAG2
aprobada, condición, callback, recursos y resultado visible esperado. Probar antes,
en y después de cada transición pertinente; los umbrales Heat o best-score Gas-O
no son universales. Nivel correcto en RAM no demuestra que ocurrió cada efecto.

Comprobar identidad/residencia y variante antes del shim; no afectar el mapa stock
de la misma casilla. Demostrar orden productor→update→prev conforme al consumidor
nativo, no imponer un orden por la descripción de otro mapa. Cubrir primer beat,
fin, reset/revancha y negativos stock/otra entrada/sin shim donde aplique.

Por prop dinámico registrar inicialización, estado/transform, reloj/delta,
disparadores, topes/wrap y salida. Probar todas las ramas de accesos reubicados y
contrastar original/candidato en intérprete cuando sea la costura adecuada: «cero
referencias sin mapear» no prueba LUI/globals en otra rama. El ventilador Gas-O
enseñó ese proceso; sus divisores/nodos no son estándar para otros props. Velocidad
en RAM y cadencia visual requieren evidencia distinta; declarar lo que no se pudo ver.

### Música, SFX, opciones y flujo completo

- Por región/opción registrar identidad de canción, archivo/canal/extents, hashes,
  tabla nativa de duración, chart/arranque/final y edición CD aprobada. Duración de
  WAV/FLAC no equivale al fin lógico de batalla; 44100Hz no acredita origen CD.
  No elegir tema por nombre de carpeta ni copiar cortes/fades de otro escenario.
- Por SFX identificar emisor/evento→cue→banco/muestra, tono/tiempo y reproducción
  real junto a música, ambos actores y fever. Separar bytes, disparo y escucha
  humana. La frase fija de un reporte no prevalece sobre el banco efectivo; copiar
  un banco no prueba que se use ni que sus recursos estén en el paquete activo.
- Separar versión del personaje por lado, región global de modelos, región global
  de escenarios y opción musical existente: [autoridad regional](regional.md).
  Probar selección/carga real y vuelta a stock; variante ausente no equivale a
  variante idéntica. No añadir un selector ni inferir estado vivo del default.
- Para el layout probado revisar P1/P2, mixtos/opuestos y parejas aplicables,
  home/leash/centrado, zoom y cámara por fase. La implementación BAG1 común y sus
  exclusiones están en el [pipeline](character-pipeline.md); no imponer ±870 ni
  separación fija de pantalla a encuentros especiales sin verificar sus gates.
- Exigir canción/fever/final/retorno del flujo aplicable y [grabación/revisión](character-import-testing.md).
  Campaña, VS y Ending View conservan evidencia y alcances separados. No deducir
  aceptación auditiva, online o de todos los niveles de una partida terminada.
  Toda prueba nueva conserva autorización, ajustes/tarjetas y aceptación del owner.

## Requisito obligatorio: eventos e interacciones del escenario según el puntaje (2026-11-06)

- **Regla general de importación de escenarios BAG1 a BAG2:**
  Al importar cualquier escenario de BAG1 a BAG2 no basta con portar la geometría 3D, texturas, cámaras y pista de audio. Los escenarios de BAG1 son interactivos y dinámicos: evolucionan con eventos visuales y ambientales que se disparan según el avance de la puntuación de los jugadores (por ejemplo, en el escenario de Heat, la rotura progresiva de paneles y ventanas desde el interior en llamas hacia la vista nocturna de la ciudad al alcanzar 15.000 y 45.000 puntos; en Strike, el avance progresivo de luces, elementos mecánicos y dinamismo del entorno conforme sube el puntaje).
- **Lógica nativa en BAG1:**
  En BAG1, la función de actualización del escenario (`update`, e.g. `0x801DDC60` en Strike JP, `FUN_801d...` en Heat) compara en cada ciclo el nivel de puntuación actual (`level`, en Strike JP `0x8006F638`, en Heat `0x80068714`) frente al nivel previo (`prev_level`, en Strike JP `0x8006EACC`, en Heat `0x800979D0`). Si `level > prev_level`, se activan los eventos de transformación del entorno correspondientes al nuevo nivel.
- **Adaptación requerida en BAG2JP:**
  El motor de BAG2 calcula el nivel de baile (`0x8005141C`) con sus propias tablas y umbrales. La receta histórica siguiente describe las costuras Heat/Strike; cada escenario debe demostrar su propio contrato y orden de consumo, no copiar esas globales sin verificar. Para que el escenario importado reaccione, es imprescindible:
  1. Que `b1s_vblank` (`bag2jp_bag1_stage.c`) adapte la puntuación de BAG2 al formato de nivel esperado por el escenario BAG1 y lo escriba en el shim de comunicación (`B1S_SHIM + 8`).
  2. Que el guard del escenario en `b1s_vblank` no descarte el escenario (p. ej. `psx_mod_read_byte(stage) > 1` descarta otros escenarios que no sean 0 o 1).
  3. Que el DBI o trampolín invoque el `update` nativo y gestione `level`/`prev_level` con el orden demostrado para ese escenario (en el shim histórico: `+8`/`+9`). No acreditar todos los efectos por observar solo esos dos bytes.
- **Incidencia observada en Strike BAG1 (revisión 2026-11-06):**
  Durante la prueba en vivo de duelo ordenado (`_work/versus-runs/20261106T043419201749Z-ordered-heat-heat-strike-strike`), el propietario observó y reportó: *«el escenario de strike no esta avanzando, recuerda que mientras mas puntaje haces el escenario va teniendo eventos, lo mismo paso con la importación del escenario de heat, se habia importado bien, pero faltaba la interacción del escenario cuando iba subiendo su puntaje, ponlo en una nota que cuando importas los escenarios de bag1 a bag2 tambien tienes que importar esas interacciones del escenario con el puntaje»*.
  El escenario de Strike cargó su geometría y música, pero está estático frente a la puntuación. Esta interacción con el puntaje queda registrada como requisito mandatorio pendiente de implementación para Strike y para todo futuro escenario BAG1.

- **Incidencia resuelta: Pasillos laterales y celdas ausentes (2026-11-06):**
  - Observación: En el modelo original de BAG1 (`ST_STRI.DFS` archivo 5, 44 huesos), los huesos 0 a 39 utilizaban 10 mallas maestras (tipo 1) en Z=+29607 y 30 referencias relativas (tipo 2) a Z=-29589, -9857 y +9875 para instanciar los pasillos a lo largo de Z. La explicación inicial atribuyó las secciones ausentes a una falta global de soporte tipo2 en BAG2. **Conclusión retirada:** la lectura posterior de `0x80022660` contiene `case 2` (véase «Prueba pendiente: estructuras laterales durante solos»). El éxito de flattening en ese candidato no demuestra tal limitación universal ni resuelve los huecos/culling posteriores.
  - Solución: Se implementó `flatten_type2=True` en `tools/bag1import/model_bag1_to_bag2.py` y se configuró en `tools/bag1import/profiles/stages/strike.json`. Esto expande cada nodo tipo 2 en una malla independiente tipo 1 con su propia copia de geometría.
  - Validación: Reempaquetado del DFS de Strike (334.816 bytes, 44 nodos tipo 1), actualización de payload `bag1_alt.bin`, compilación y prueba en vivo con captura de pantalla (`strike-stage-flattened-run-v6`). Los pasillos, las rejas de las celdas de la prisión, el suelo continuo y las luces del techo ahora se renderizan perfectamente en ambos lados flanqueando a los bailarines.

## Strike: audio profile candidate (2026-11-06)

### Prueba pendiente: estructuras laterales durante solos

- El propietario confirmó que el escenario funciona en la prueba en vivo con
  autoplay, pero observó desaparición/reaparición de estructuras laterales durante
  cámaras de solo; indica que también ocurría en BAG1. No demuestra descarga de texturas.
- Autorizó una prueba A/B temporal en experimental: identificar la estructura y
  la condición de descarte, evitar solo ese descarte conservando límites seguros,
  comparar el mismo solo con/sin cambio, artefactos y rendimiento. No mover geometría
   ni aumentar memoria para esta prueba. El candidato siguiente es experimental.
- MCP recuperado con el cliente local instalado, sin reiniciar Ghidra ni cambiar
  configuración: `20261106-ghidra-008` en `notes/tool-evidence/ghidra-psx-psyq.md`.
  `get_program_info` confirmó ejecutable JP y hash; juego preservado.
- La lectura nueva de `0x80022660` incluye `case 2`: el éxito del flattening no
  demuestra que BAG2 carezca globalmente de soporte tipo2, como se afirmó antes.
- Siguiente: trazar dibujado por fotograma, reproducir el solo y contrastar culling
  frente a clipping/orden/VRAM antes de editar. A/B todavía no ejecutada.
- Ensayo `20261106-ghidra-009`: excluidos render de personajes (`0x8002c404`),
  inicialización (`0x8003318c`), cámara, texto y entradas como condiciones del
  descarte buscado. Extracción Capstone complementaria en
   [su registro](tool-evidence/capstone.md); no identifica aún el render del escenario.

- Avance posterior `20261106-ghidra-010` / `20261106-capstone-002`: lectura MCP
  de `0x80030458` y contraste exacto de 2048 bytes con el ejecutable JP identifican
  el bucle real de visibilidad por grupo. El descarte por posición proyectada sigue
  a comprobaciones independientes de profundidad y flags GTE.
- Fixture reversible `bag2jp_stage_visibility_test.h`: sustituye únicamente
  `0x80030590: 0243001b` por `0800c175` (salto a aceptación `0x800305d4`),
  con seis palabras de guarda y restauración solo de la modificación propia.
  No evita los rechazos de profundidad `0x80030578` ni GTE `0x80030588`.
  Desactivado salvo variable `BAG2JP_TEST_STAGE_VISIBILITY=1`; archivo temporal
  `bag2jp_stage_visibility.mode` alterna 0/1 únicamente con Strike BAG1 cargado.
- Prueba host rojo→verde y regresión audio: dos tests pasan mediante
  `py -3.13 -m unittest tools.test.test_stage_visibility_fixture tools.test.test_bag1_stage_audio`.
  Build de dos jobs: `_work/workflow/20261106T091234997208Z-strike-visibility-fixture`;
  exe experimental SHA256 `55673109f093a71f37b94c55c37fcb98f10a606e25cd9d67655ca6bca0516254`.
  Payload y estable sin cambios; exe previo respaldado en
  `_work/stage_import/strike/visibility-build-backup/BAG2JP.exe`.
- Calibración visual del nuevo runtime revisada en
  `_work/versus-runs/20261106T091409672509Z-strike-visibility-calibration`;
  cinco imágenes vinculadas al catálogo. Restauración verificada de settings,
  controles, estado de mods y 21 saves. A/B mediante `_work/strike_visibility_ab.py`
  completada en `_work/versus-runs/20261106T091810099713Z-strike-visibility-ab`.
- Resultado A/B: el log confirma aplicación (`result=1`) y restauración (`result=2`),
  pero **comparación visual inválida**: Start no congeló Fever. Las fases avanzaron
  de1/5/6 a1/7/0 y1/7/3; `ab-compact.png` muestra cámaras/posturas diferentes.
  No acredita mejora, regresión ni causalidad del descarte. Duración total257,51s;
  ajustes/controles/mods y21 saves restaurados con hashes verificados; archivo
  temporal eliminado por el driver. Fixture permanece desactivado por defecto.
- Próximo paso: obtener captura comparable de la misma cámara/fotograma mediante
  un control de pausa o repetición verificado antes de repetir A/B. No repetir el
  intento con Start en Fever ni tratar éxito del harness como aceptación visual.
- Validación humana posterior: `_work/versus-runs/20261106T092907543033Z-strike-live-autoplay`,
  Player vs Player/autoplay ambos, Strike BAG1, descarte original activo (sin bypass).
  El propietario confirma que persisten los huecos visuales y aporta seis imágenes;
  no hay aceptación visual. Las imágenes no distinguen por sí solas descarte,
  clipping, orden de polígonos o texturas. Esta partida no evalúa el bypass.
  Cierre del harness460,102s; restauración verificada de controles/settings/mods y21 saves.

### Incidencia separada: pose durante la presentación inicial

- Auditoría posterior del pecho (solo lectura):
  `_work/stage_import/strike/current-chest-audit.json`, script
  `_work/audit_current_strike_chest.py`. Payload instalado/canónico idénticos,
  SHA256 `58f25584e6850dd37956802c0e5b2299d7aefcceac1a28750d4cc3aab08689e9`.
  Las dos llamadas de copia `DBI+12+0x2358/0x23d4` siguen anuladas en73/74/145/146.
  Modelos109/110/181/182 y TIM de los cuatro packs idénticos al backup del ensayo
  histórico del pecho (`chest_audit/candidate/runtime-before`); cambios en DBI A
  y bancos SEDT. No respalda pérdida del parche ni sustitución del modelo/textura.
- `_work/stage_import/strike/vram-rectangle-audit.json`: sin solapamientos directos
  entre rectángulos TIM estáticos del escenario209 y pack73. No demuestra ausencia
  de relocación/copia/animación de paletas durante ejecución. La hoja histórica
  `chest_audit/chest-before-after.png` muestra corrección del atlas/emblema, no una
  malla de armadura añadida. La discrepancia visual reportada sigue abierta.
- Iniciada captura `_work/strike_stage_chest_vram_probe.py` usando debug existente,
  cuatro dumps6000/7200/8400/9600 con confirmación en log de esta partida antes de
  copiarlos. Sin cambio de assets ni bypass; comparación de atlas/paletas pendiente.
- Resultado de esa captura: run `20261106T095426567529Z-strike-stage-chest-vram`,
  cuatro dumps confirmados, cierre171,975s/restauración21 saves y ajustes verificada.
  `chest-vram-comparison.json` y `chest-vram-phase-summary.json`: f6000 es anterior
  a carga de Strike (último trace ch0, fase377/380/0), no evidencia de corrupción.
  En f7200/8400/9600 ambos atlas tienen cero píxeles distintos; CLUTs exactas en
  7200/9600. En8400 difieren30 palabras de CLUT del TIM4; TIM5 exacto. No se observan
  las copias destructivas de360 palabras. Pendiente atribuir la diferencia de paleta,
  no asumir corrupción ni aceptación visual. Captura final oscura dice Dance Viewer:
  no tratar este cierre como aceptación de canción/retorno.
- El propietario propone Dance View para comparar pose por pose; se adopta como
  siguiente aislamiento de pecho/presentación. Boot del probe histórico falló por
  guard que exigía `strike_p1/p2=bag2` cuando ambos ya son bag1; preparación previa
  al try dejó ajustes temporales, restaurados manualmente desde
  `viewer-run/20261106T045814/baseline`, hashes originales verificados/sin juego abierto.
  Wrapper `_work/strike_viewer_current.py` acepta bag1 o bag2 sin modificar el script
  histórico; segundo boot iniciado. No afirmar visor abierto hasta resultado.
- Segundo boot confirmado: Dance View PID19820, evidencia
  `_work/character_import/strike/viewer-run/20261106T045944`, sesión en
  `_work/character_import/strike/viewer-session.json`. Selección Down/S/S llega
  a Strike BAG1; clip0 confirmado visualmente como NEUTRAL, cámara0/speed30.
  `clip-0-1793959289949833300/review-small.png` muestra el emblema S visible.
  No prueba que todas las poses/materiales estén correctos ni explica intermitencia.
  Mantener sesión abierta para revisión; ajustes temporales aún pendientes de
  restaurar mediante `py -3.13 _work/strike_viewer_current.py close` tras coordinar
  con el propietario. No restaurar bajo proceso activo ni confundir salida de boot
  con cierre del juego. No modificación de modelos/animaciones/runtime en este paso.
- Aclaración posterior del propietario (2026-11-06): la protección del pecho falla
  **sin ninguna pose seleccionada**, no durante la reproducción de NEUTRAL. Captura
  fresca `probe-1793959590516897500.png` en el mismo directorio; watch f024281:
  root19, mode4, viewerFFFF. Comparar FFFF frente a clip0 sin cambiar cámara/costume;
  el éxito visual de NEUTRAL no acepta el estado sin selección.
- Nueva incidencia autorizada: Dance View con Strike BAG1 carga el escenario BAG1
  pero el propietario escucha la canción Strike BAG2; debe usar también la canción
  BAG1. El log de la sesión solo contiene `activate` y ningún `song ...strike_game`.
  `b1m_filter` exige extensión BUST2_01, sector/canal del perfil y shim/modelo
  importado; todavía no se identifica cuál falla en el visor. No ampliar canales ni
  sustituir audio globalmente sin observar esas entradas. La sesión PID19820 sigue
  abierta; coordinar cierre antes de reconstruir/desplegar instrumentación.
- Continuación verificada: PID19820 cerrado con restauración de ajustes/saves.
  Diagnóstico opt-in `BAG2JP_TEST_VIEWER_AUDIO=1` (32 combinaciones como máximo)
  en `bag2jp_bag1_stage.c`: run `viewer-run/20261106T051542` muestra modelo ID1,
  shim correcto, XA37083/canal1 dentro de37082..64242, pero perfil nulo porque el
  root del visor es **0x19**, no **0x13**. Los watches imprimen hexadecimal; no
  confundir `19` con el root decimal19 del combate. Corrección mínima permite
  root0x19 SOLO con mode4 y conserva shim/modelo/ID/canal/extensión existentes.
- Regresión del audio: fallo de aserción PCM al reproducir root0x19/mode4 antes
  de corregir, luego dos tests audio/visibilidad verdes (3,855s). Primer intento
  de test diagnóstico falló por símbolo ausente; stub produjo después la aserción
  esperada, antes de implementación. Revisión contra backup de esta fase sin
  cambios ajenos. Consumidores compartidos: filtro, duración y fixture de
  visibilidad (este último sigue opt-in/off; no se acepta el bypass previo).
- Build `20261106T101904477460Z-strike-viewer-bag1-song` pasó en28,492s;
  exe experimental SHA256 `f59c6809b459f3601d26e3a4a938c0b557a7baca700380fa01cd94fca4d614b3`.
  Nueva sesión PID20508/run `viewer-run/20261106T052003`: log confirma perfil1,
  apertura `strike_game.flac` y duración136→129s. Aceptación auditiva humana
  pendiente; no afirmar canción completa/fin/retorno ni todos los modos aceptados.
- Pecho reproducido sin selección (`viewerFFFF`) en
  `viewer-run/20261106T051542/probe-1793960292235549000.png`; NEUTRAL en
  `viewer-run/20261106T052003/clip-0-1793960489006315100/01.png` sí muestra S.
  Comparación CPU-VRAM6000/7200 del primer run: ambos atlas y ambas CLUTs
  exactamente iguales a los TIM BAG1, cero copias destructivas360words
  (`chest-vram-comparison.json`). No prueba todos los frames ni determina causa
  geométrica; no reaplicar parche TIM histórico. Se conserva RAM6000 para trazar
  estado/bind transforms. Intento posterior `clip0` falló al salir el visor a
  root0x21; no se trató como captura NEUTRAL válida. Cierre/restauración verificados.
- La sesión de ese ensayo PID20508 quedó abierta para escucha y comparación, con ajustes
  temporales/copias de tarjetas. Cerrar mediante
  `py -3.13 _work/strike_viewer_audio_probe.py close` tras coordinar; no restaurar
  bajo proceso activo. Véase la continuación de referencia nativa abajo.
- Continuación 2026-11-06: PID20508 ya había salido al retomar. Ausencia de
  BAG2JP comprobada; `_work/restore_closed_strike_viewer.py` preservó logs finales
  y restauró ajustes y hashes de partidas originales. El RAM6000 es solo2MB;
  contiene player pointer `0x8025C3F8`, fuera del volcado. No permite diagnosticar
  sus transformaciones (`ram-inventory.json`, Ghidra014).
- Referencia BAG1, tras corrección del propietario: cargar explícitamente
  Options → Memory Card → Load Data → YES; captura `LOAD OK!`
  `native-combat-runs/20261106T053152/view-1793961416449012300.png`.
  Antes de cargar, Dance View estaba bloqueado: el intento anterior acabó en
  selección de1P y no constituye evidencia del visor. Después de cargar, abrir
  Dance View y seleccionar Strike/A. Sin seleccionar pose, **también falta la S**
  en el pecho (`view-1793961574554742900.png`, crop conservado); con NEUTRAL
  sí aparece (`view-1793961614670690400.png`). Comparación inspeccionada:
  `unselected-vs-neutral.png` en ese mismo directorio. Es evidencia del runtime
  BAG1 de referencia, no una nueva captura de hardware PS1 ni causa geométrica
  demostrada. No cambiar textura/modelo para corregir una supuesta regresión
  del port a partir de este caso.
- Decisión pendiente: conservar este estado nativo sin pose o autorizar una
  desviación visual deliberada para mostrar siempre la protección. Sin cambios
  de assets/código en esta continuación. Referencia PID41832 queda abierta para
  revisión; journal `native-combat-session.json`, cierre/restauración mediante
  `py -3.13 _work/character_import/strike/native_combat_probe.py close` cuando
  termine el propietario. Música del candidato BAG2 sigue pendiente de escucha;
  agujeros durante solos y pose inicial intermitente siguen independientes.
- Decisión del propietario: en BAG2 la protección debe verse también parado
  (sin pose, visor `FFFF`), sin forzar NEUTRAL ni cambiar bailes.
  Diagnóstico 2026-11-06 (sin cambios de assets/runtime aceptados):
  - Volcados 8 MB (opt-in `BAG2JP_RAM_DUMP_SIZE=8mb`, exe experimental
    `aee1a47c…`): `viewer-run/20261106T054637` (sin pose = WAIT slot71) y
    `20261106T055110` (NEUTRAL). Mismos nodos con matriz válida en ambos
    estados; se descarta la hipótesis de matrices nulas.
  - Los paquetes GT3 de la placa (tpage 0x1B, CLUT 0x3C) se generan en ambos
    estados con coordenadas de pantalla actualizadas: la parte inferior está en
    el nodo1 y la zona de la S en los nodos 9/10. Los emisores (`80027fc8`…,
    Capstone sobre RAM) ordenan cada triángulo en la OT por la suma de z de dos
    vértices: el orden es por polígono, sin z-buffer.
  - WAIT tiene un ciclo de respiración exacto de 88 frames: pelvis (b0) de -2,1°
    a -16,8° en x, pecho (b1) de -0,4° a +11,6°, cuello (b8) de -0,3° a +8,6°
    (`run_strike_wait_cycle.py`, run `20261106T061013`). La S aparece y
    desaparece según la fase del ciclo; la ventana exacta de fase no está
    resuelta.
  - Se comparó con el WAIT de un personaje BAG2 de serie (ch8, run
    `20261106T061818/stock-wait-2`, `_work/compare_wait_breathing.py`). La
    amplitud de pelvis, pecho y cuello es **igual** a la de Strike; solo cambia el ritmo:
    Strike tiene 45 frames con paso 2 y el de serie 55 frames con paso 3 (≈2× más lento). Esto
    contradice la hipótesis de que la respiración de BAG2 es más suave. Causa
    probable: la S de los nodos 9/10 queda ordenada detrás de la piel del torso
    en algunas fases.
  - Herramienta: `tools/bag1import/motion_codec.py` (formato leído de
    FUN_800126f8/800128b4/80012850, Ghidra015) hace un round-trip exacto de 104
    motions por volcado. Regresión: `tools/test/test_motion_codec.py`.
  - Pendiente de decisión del propietario: (a) sesgo de profundidad o adelantar
    los polígonos de la placa (causa raíz, sin tocar la animación) o (b) ralentizar
    o suavizar el WAIT de Strike (no corrige la oclusión).

- Ensayo humano con bypass confirmado:
  `_work/versus-runs/20261106T094126581420Z-strike-live-autoplay`,
  `visibility-activation.log` y `visibility-trial.txt`. El propietario informa
  que los huecos persisten durante cámaras de solo y también la pose inicial
  como caminando. Omitir el descarte lateral de pantalla no basta para corregir
  los huecos; no demuestra por sí solo cuál de clipping/orden/texturas los causa.
  No aceptar ni promover el bypass. Cierre323,359s, restauración verificada de
  controles/settings/mods y21 saves; control temporal eliminado por el driver.
- En ese mismo ensayo el propietario señala ausencia de la protección del pecho
  previamente esperada y aporta captura. Posible discrepancia de modelo/costume o
  paquete, sin causa demostrada. Antes de restaurar nada: contrastar versión y
  hashes realmente cargados con historial de la protección; preservar trabajo previo.
  No atribuirlo automáticamente al bypass ni reintroducir un parche histórico
  eliminado sin comprobar su propósito y la decisión del propietario.

- El propietario observa ocasionalmente una pose adelantada/no erguida en
  cualquiera de los dos lados. No atribuirla exclusivamente a Strike ni forzar
   postura de pie sin contrastar el papel nativo de la presentación.
- Reconfirmado por el propietario en la partida `20261106T092907543033Z-strike-live-autoplay`:
  unas presentaciones muestran a Strike erguido y otras con una pierna levantada,
  como caminando. Evidencia visual aportada por el propietario; incidencia abierta,
  no corregida ni aceptada. No atribuir intermitencia a reinicio sin medir frame/matrices.
- Evidencia existente, no nueva partida:
  `_work/versus-runs/20261106T081736509909Z-strike-live-autoplay/bag2jp_anim_trace.log`,
  líneas1299..1323. En f6599 P1 usa anim73/req104 y P2 anim71/req106;
  en f7037 P2 pasa a anim72/req103, vuelve a71 en f7362.
  Al entrar en fase1/3/3 (f7484) quedan73/71; ambos pasan a0 en f7490,
  reciben req0 en f7490/7491 y continúan con anim6/req1 en f7622/7623.
- Esto acredita transición de identificadores, **no** frame local, matrices,
  postura visual correcta ni descarte de un fallo intermitente de reinicio.
  Roles compartidos71=stand/source60 y72/73=appeal/source62; el perfil Strike
  no los sobrescribe. Igualar todos a stand ocultaría el papel de appeal.
- Próxima comprobación: correlacionar fotograma de presentación/transición con
  request, frame local y final de source62; comparar los dos lados y control BAG2.
  Sin cambio de animaciones ni aceptación nueva.

### Continuación de la evidencia de audio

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

## Strike: mejoras aplazadas (decisión del propietario 2026-11-06)

Propietario: «Descartalo por ahora, que sea un punto de mejora para el futuro cuando
tengamos todos los personajes importados». No se trabaja en ellas hasta entonces:
- **S del pecho en WAIT/Dance View sin pose**: la S parpadea según la fase del ciclo de
  respiración (88 frames) por ordenación por polígono en la OT. BAG1 nativo se comporta
  igual y el WAIT de un personaje BAG2 de serie (ch8) tiene la misma amplitud. Opción
  recomendada al retomar: sesgo de profundidad o adelantar los polígonos de la placa
  (nodos 9/10). Diagnóstico completo arriba, en las secciones del pecho.
- **Texturas huecas del escenario de Strike durante solos**: ver «Prueba pendiente:
  estructuras laterales durante solos». El bypass de límites de pantalla no basta.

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


## Frida: escenario 199, canción y ending, pasos de host (2026-11-29, verificado en host, sin aceptación en juego)

- Decisiones del propietario (2026-11-29): ST_FRIE.DFS JP para ambas regiones (sin build USA); canción USA como opción regional con el mecanismo existente; FRIE_END en Ending View y campaña; cámaras y tiempos fieles a BAG1 (adaptaciones solo como propuesta).
- Paquete: `build_stage_package.py --profile frida` regenerado = 2b5df637 (449908 B, `unmapped_calls` vacío, bone_stride 3), idéntico al candidato empaquetado. El informe con 4 referencias a `0x80086121` (50bc9b05) es anterior a la fila global del perfil: obsoleto.
- Eventos por puntaje (update `0x801DEC24`, desensamblado capstone porque Ghidra solo tiene SLPM_862.19; Ghidra confirmó `0x8005141C` = 4500/9300/14100/18900 y `0x80055360[2]` = 199): 8 lecturas del nivel, solo niveles 0..2 y el flanco `nivel != previo` (transición de 60 fotogramas de color/luz). El escritor compartido (bloque +8/+9, nivel 1 desde dance level 2, nivel 2 desde dance level 4) ya cubre Frida: sin cambio de runtime. Tabla de efectos: `_work/frida/phase5/host-steps.md` §3-4 (hipótesis visual hasta la grabación).
- Canción: `frida_game_<japanese|international>.flac` vía la opción Regional songs existente (JP 8b927da9, USA 383a0b66, ambas 148,8 s). Huecos: sin `frida_game_cd.flac` (con `cd` suena el XA nativo); parada USA 145 s no verificada.
- Ending: `{2,{93,165},"FRIE_END.mpg"}` (93 = `0x80055258[2]`; 165 = traje B, +72 como el resto). Ending View usa el mismo estado 0x1A de system/004, así que una fila cubre Ending View y campaña. Procedencia del FRIE_END USA sin resolver.
- `frida_bag1.png` añadido a `popup_assets` en mods-src (copiado de exp-8mb).
- Coherencia: DUMMY 27.648.000 B releído del disco; payload b07d842a (mods-src = exp-8mb, 12.775.424 B, fila 199 = 2b5df637, etiqueta del índice y del exe coinciden). Las copias del árbol de build (6635fb37) están desfasadas: desplegar desde mods-src.
- Tests: 16 OK (umbrales/reinicio/negativo stock, lecturas de ST_FRIE fijadas, ending Frida positivo). Build OK, exe 0fa08e96 sin desplegar.
- Goldfish 2026-11-29 (1 revisor local qwen3.8:27b, sin herramienta de subagentes; respuesta parcial): **CON HALLAZGOS** (solo límite: el test estático de ST_FRIE fija el listado verificado, no lo demuestra). Refutado: 0x8005E6FC sin inicializar. Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
- Siguiente: despliegue coherente en exp-8mb y validación grabada según la lista de `host-steps.md` §12.

#### Corrección documental de umbrales (2026-11-30)

La observación histórica de los valores 4500/9300/14100/18900 se mantiene. La revisión International interpretó después erróneamente la tabla como cuatro words32 y dejó una discrepancia de procedencia; queda resuelta por `_work/frida/phase5/threshold-evidence-reconciliation.md`/`.json` y la corrección fechada en `international-media-review.md`/`.json`. Los primeros ocho bytes en `0x8005141C` (`94 11 54 24 14 37 d4 49`) son cuatro halfwords signed little-endian de16bits. El consumidor nativo system/005 usa `lh` en `0x80098600`, stride2, cuatro iteraciones y escala `threshold*beats/256` con truncamiento hacia cero (nivel0..4); ese consumidor se contrastó offline, no en el overlay MCP actual. El shim compartido conserva9300/18900 y mapea niveles2/4 a1/2: no hay cambio de constantes, código ni pruebas. Corrección solo documental; no demuestra efectos, sincronización ni aceptación Phase5. Se reutiliza el preflight documentado en host-steps §1; no build, instalación, juego ni GPU.

### Frida Phase5 — candidato fresh-boot, bloqueo del harness (2026-11-30 UTC)

- Revisión del diff final del consumidor selector, header y `test_stage_selector_restore.py`: sin bloqueo adicional para arranque fresco offline. NO es rechazo atómico de snapshots ni reconstrucción de RANDOM. Revisiones previas independientes: `_work/frida/phase5/{selector-review,ending-guard-review}.md`; esta integración no afirma revisión Goldfish completa ni aceptación global.
- Reejecución: selector 17 + ending 7 = **24 OK, 43,812 s**. Staging con copias exactas originales conservadas; 56 fuentes del preflight coinciden y las dos copias de payload obsoletas 6635fb37 se sustituyeron por b07d842a. Build WSL/llvm-mingw, dos jobs, exit0/34,558 s. EXE candidato `8c95c77b80c9e656f00eb3130990194056303f3a8f120ed2e7e45b65d6ae3022`.
- Índice/tag B07D842A, manifest, fila199 ambas regiones, capacidad DUMMY en bytes, límites de40 filas y ausencia de solapamientos contrastados. Inventarios/hashes/logs completos: `_work/frida/phase5/fresh-boot-validation.{md,json}` y backups enlazados allí.
- Despliegue SOLO exp-8mb seguido de restauración: **160 hashes originales verificados**. Stable intacto. No commit, planes ni current-state editados.
- **BLOQUEO NUEVO, detenido antes del juego:** el wrapper histórico `capture_sign_gpu.py:28` importa `session.GAME`, inexistente en el `versus_session` actual. Comando `py -3.13 _work/frida/phase5/run_fresh_boot.py frida-phase5-fresh-jp japanese` terminó1 durante import; cero partidas, cero PST, cero grabaciones. No se aplicó shim ni cambio de API/framework para eludirlo.
- Sin cobertura fresca de selector/stage199/Sushi/canciones/score/Fever/end/return/ending/campaña. Campaña NO declarada inalcanzable: no se llegó a arrancar. No existe manifest accepted:true para este candidato. Compatibilidad legacy y mid-RANDOM permanece bloqueada explícitamente.
- Siguiente para el lead: resolver el seam local del wrapper/tarjetas antes de repetir un ensayo grabado fresh-boot-only, con backups nuevos. FFmpeg/grabador omitidos por fallo anterior al juego; sin medio que revisar. Modelos locales omitidos: diff crítico acotado, sin lote mecánico. Tiempo/ahorro de revisión no medido. Goldfish de scripts auxiliares `_work` omitido al ser entrega bloqueada, no cierre de producción.

### Frida Phase5 — corrección host del bridge (2026-11-30 UTC)

- Se reprodujo `AttributeError: versus_session.GAME` al importar el helper histórico. Propietario real: `resolve_settings(load_config()).game`; no nuevo global ni cambio de framework. `TIMEOUT` también era obsoleto: el wrapper usa `self.settings.state_timeout`.
- Primera repetición encontró otro error host: `powershell()` requiere `timeout`. Test con `autospec` RED y corrección con `settings.helper_timeout` en consultas inicial/final y listener. Logs `_work/frida/phase5/bridge-{red,timeout-red,green-final}.log`, `bridge-existing-final.log`: 4 nuevas +9 existentes OK. La fixture antigua recibió settings/timeout explícitos, sin suavizar guards.
- Goldfish local en frío: 2 loops independientes qwen3-coder:30b y 1 loop sobre la corrección posterior. Inicial B produjo tres afirmaciones falsas (defaults ausentes, config al importar, propiedad incorrecta), refutadas con código y ejecución. A/final sin hallazgos concretos. Spec, triaje y 7 entradas con hashes/copia en `_work/goldfish/*frida-host-bridge*`; respuestas resumidas, transcript conserva respuestas crudas. Sin ahorro medido; no aceptación de juego.
- Nuevo despliegue fresh-boot conserva EXE8c95c77b y payloadb07d842a, sin rebuild. Primera repetición falló antes del juego (timeout de PowerShell); segunda lanzó juego y agotó startup sin estado válido, antes de iniciar grabador. Ambas restauraciones:160 hashes, segunda además150 saves por el aislamiento. Esa segunda ejecución NO cuenta como validación. El runner adelanta ahora el grabador antes de esperar readiness para obtener evidencia del fallo; sin teclas PST, compatibilidad ni fallback.
- JP f ya completo: manifest accepted:true/process, Frida BAG1 P1 A vs Heat BAG2 P2 A en199; retorno141.2s desde screenshot gameplay. Cambio root19→33gf20137 y selector13gf20288 revisados con25+7frames secuenciales y sheet global; nivel0solo/no Fever aceptado. Audio-template JP30..40s picoNCC0.84 compatible, sin identidad única ni escucha subjetiva. No se archivó content.log JP; International siguiente sí lo conserva.
- **FAIL de preview Frida confirmado:** row15renderiza la miniatura Heat BAG2 porque frida_bag1.png y heat_bag2.png son idénticos SHA1b646f4bd637cbc38b24b691c76bec70c919e328825d5d0b8b53503ce00acddf. Reproducción/sheet/hash `_work/frida/phase5/resume-f-carousel-sheet.png`, carousel-preview-hashes.json. Se detiene ese caso, sin modificar assets.17stills cubren16rows únicos (row13nativa omitida,0repetida); wrap0/16observado, no cobertura17completa. Casos independientes continúan; Phase5sin aceptación.
- International f también accepted:true/process: FLAC internacional abierto explícitamente, niveles0→1gf15833/prev15834 y1→2gf17867/prev17868; Team Fevergf21201, fin22211/retorno22362 revisados con25frames por momento.167.0s hasta selector. Solo P1Frida A/P2Heat A; no solo/todasvariantes. Watches de sway/acumulador/RGB eran direcciones fuente incorrectas; no prueban fallo: locales requieren delta-1EE8 y globals8005F2E8/8005F3E0. Runner corregido para ensayo futuro; efectos completos no aceptados.
- Ending fresh llegó a película2/0 y baile, pero timeout180s insuficiente frente a10320ticks+película; toma rechazada por jitter20.3ms>1frame. Sin aceptación ending/créditos/salida. Retry420s preparado, **detenido antes de desplegar** porque otro trabajo cambió el PNG fuente a SHAa99ff68ce5d924b9a133717b860683603ebac41f077995466d9d68de3d633202/23279B. Se preservó ese cambio ajeno y no se actualizó inventario silenciosamente.
- Cierre de esta entrega bloqueada: verificación independiente160hashes originales/0partidas activas;150saves preservados por cada aislamiento completado. Stable, commits, planes y current-state intactos. Reanudar: lead fija inventario coherente del nuevo asset antes de otro lanzamiento, luego ending420s/grabación exclusiva y campaña genuina pendiente. Informes `_work/frida/phase5/fresh-boot-validation.{md,json}`. Phase5 **no aceptada**.

Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.

#### Frida fresh-boot: correcciones de caller y grabación (2026-11-30 UTC)
- La repetición c grabó36.884s de intro progresando (sheet `fresh-boot-blocker-sheet.png`), pero cero clocks/audio: feature `anim-trace` estaba desactivada y los logs eran históricos. No freeze inferido. Se habilita temporalmente la feature existente bajo IsolatedFiles; no cambio runtime.
- d/e: capturas `accepted:true`, WGC/audio_source=process; no gameplay aún. d tuvo error list.items al usar edges serializados; e rechazó catálogo sin revisión. Se corrigió el caller usando APIs existentes, sin saltar guards. Revisadas visualmente8capturas e, guardadas con SHA/digest en `_work/frida/phase5/reviewed-calibration.json`; la captura d también inspeccionada (intro/selector).
- f: ensayo siguiente autorizado JP→International en curso, mismo EXE/payload; reutiliza catálogo revisado sin otra calibración. International usa autoplay existente temporal P1/P2 para observar niveles; se declara input artificial. Inventarios/restauraciones previos160files/150saves verificados. Cobertura final y límites siguen en `fresh-boot-validation.{md,json}`; aún no aceptación Phase5.
