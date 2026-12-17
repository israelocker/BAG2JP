---
id: project-builds-folder
title: "Proyecto: entorno y build vigentes"
tags: ["project", "build", "saves"]
summary: "Entorno/build, conservación del snapshot e inventario de limpieza del 2026-11-13 sin borrado."
related: ["AGENTS.md", "docs/paths.md", "notes/character-alternate-entries.md"]
created: "2026-10-26"
updated: "2026-11-13"
edited: "2026-11-13"
doc_kind: reference
---

# Build y conservación

## Próximo release beta — decisión del owner, 2026-11-29

- Tarjeta obligatoria identificada: `saves/card1.mcd`, 131072 bytes,
  Regla duradera del owner: incluir esta tarjeta con desbloqueos en **todos los
  próximos releases**, no solo en 0.1.1; verificar su hash antes de empaquetar.
  SHA256 `2e30f005fa804ba2855f7b04ee36084a609a757bc55edbe775ca559abfcd319f`.
  Idéntica por bytes en release3, release4 y exp-8mb al comprobar; contiene
  partida `BISLPM-86219`, título `BUST A MOVE 2`. No eliminar ni sustituir por
  una tarjeta vacía. El owner exige conservar sus desbloqueos; el registro
  histórico `archive/online-before-audit.md:145–154` confirma esa finalidad.
  Inspección actual de estructura/hashes, no una nueva prueba de desbloqueos.
  `card2.mcd` y `card1.original-empty.mcd` son idénticas y sin bloques ocupados
  (SHA256 `7706c7d43edaf8cb7618e574f03457105153e3bdc196db803a600ad96a8f58e8`).
  De las 142 tarjetas, 139 están en subcarpetas de pruebas: no confundirlas
  con la tarjeta de distribución requerida. No se borró ni modificó ninguna.

- Nombre acordado: `BAG2-BETA_Installer_0.1.1.exe`; Frida funcional obligatoria.
- Versionado: primer componente para el hito estable; segundo para actualizaciones
  grandes (funcionalidades, personajes, escenarios); tercero para correcciones
  de errores, mods, configuración, imágenes y sonidos. No incrementar ahora por
  cuenta propia la versión elegida por el owner.
- Autorizada la validación de puntos 2–4: distribución limpia/portable, integridad
  de recursos y flujos grabados. Plan/evidencia: `_work/release-audit/beta-0.1.1/`.
- `release4` NO aceptado: auditoría confirma payload BAG1 `eced6d06` frente a
  `b14e0fe0` declarado y manifiesto anidado con payload ausente; 142 candidatos
  de archivos personales/debug requieren clasificación, no borrado automático.
- Desarrollo no equivale a release: ejecutable observado `5341d1305cda6d30`,
  partida activa PID 61472 al comprobar; preservar sesión. Ninguna prueba previa
  de release4 acredita ese runtime ni Frida. No se genera instalador en esta fase.
- Resultado puntos 2–4: **2 falla** (142 memory cards, ruta absoluta residual,
  valores latentes de autoplay); **3 parcial** (atlas/23 avatares iguales,
  25 PNG válidos, pero release4 carece de recursos Frida y falla hash BAG1);
  **4 bloqueado**, sin nueva aceptación grabada. Durante la auditoría el exe de
  desarrollo cambió a `ef8e85b9…` por trabajo externo a esta sesión: no certificar
  un conjunto móvil. Suite host: 21 casos correctos, error de compilación del
  arnés selector por falta de `psx_mod_write_word`, no fallo demostrado del juego.
- Siguiente: congelar un candidato coherente cuando termine la integración Frida,
  staging portable limpio, resolver/revalidar el arnés y ejecutar punto 4 grabado.
  Detalle, hashes y límites en el plan/evidencia citado; no retirar Frida ni usar
  el rollback diagnóstico como solución. Sin nuevos cambios ejecutables ni
  manifiestos en esta sesión: Goldfish no aplica a estas notas de auditoría.

Fuente: `tools/workflow/bag2_workflow.py`, contrastada con preflight durante
la auditoría. Rutas efectivas en [paths](../docs/paths.md), políticas en AGENTS.

```powershell
$PY='D:/Dev/Tools/ghidra-mcp-python/python.exe'
& $PY tools/workflow/bag2_workflow.py preflight --tag <task>
& $PY tools/workflow/bag2_workflow.py build --tag <task>
```

Build usa WSL Ubuntu y el script local llvm-mingw fijado con dos jobs. Conservar
el proceso y leer el resultado, no iniciar builds paralelos para compensar una
espera. Logs/métricas quedan en `_work/workflow/`.

El helper compara fuentes, recursos, pins y exe desplegado; **no sincroniza**.
Antes de compilar usar el staging explícito de
[integración](character-alternate-entries.md). No copiar drift ajeno.
Un test solo se acredita con su resultado y alcance: build verde ≠ gameplay.

Saves/config son del usuario. No usar plantillas como estado vivo ni modificar
la instalación estable. Runner externo: `D:/Dev/Tools/winshot/bag2_run.ps1`;
reporter: `tools/test/bag2_report.py`. Para la navegación soportada usar el
harness con [gates observados](character-import-testing.md).

## Beta 0.1.1 — paquete local verificado, 2026-12-01

- El owner autorizó commit local e instalador tras comprobar Gas-O/Bi-O como Frida/Comet. Ambas parejas pasan escenario, lados invertidos y retorno; evidencia y límites en [plan Frida](../plans/pending/frida-import-plan.md#identidad-hd-forzada-por-lado--2026-12-01-ui-verificada). No equivale a aceptación global P5 ni a prueba nueva de canción completa/online.
- Se congela la instalación experimental realmente probada, no el payload divergente del build: exe `094D936385CEE09492921EBA3464ADB456659B8C8E6FBD7E6E8B4ED8B217400A`; payload BAG1 `cf748373d26c8579df45e918e76bed79a9a2b965d6e0aa53d44e305616069f64`, coherente con su manifest. Freeze: `D:/Games/Bust A Groove 2 (Japan)/installers-tester/beta-0.1.1/freeze.json`, 455 archivos / 1,407,907,863 bytes / 20 paquetes.
- Staging limpio: dos memory cards, `card1.mcd` desbloqueada (131072 bytes, SHA256 `2e30f005fa804ba2855f7b04ee36084a609a757bc55edbe775ca559abfcd319f`); sin logs, volcados ni tarjetas de pruebas. Rutas de disco relativas y recursos Frida incluidos; autoplay desactivado y sus tres opciones falsas; prioridad MQTT `34.26.30.28:1883`. Conserva el conjunto probado, sin cambiar archivos del experimental ni del estable.
- Beta 0.2.4 (2026-12-11): `installers-tester/beta-0.2.4/verified/BAG2-BETA_Installer_0.2.4.exe`, 1,053,941,077 B, SHA256 `68F5AF78…E6F7`. Payload = 0.2.3 + exe `A00A4917…`, HUD `1C18FA5D…`, mods/bundled de exp-8mb sin `*.bak*` y **`game.toml` con la lista completa de `mod_instruction_sites` (36, incluye overlay)**: sin ella los hooks de overlay no corren en fragmentos compilados en runtime. Verificado: instalación silenciosa 673/673 idénticos y arranque `--no-launcher` (vulkan, lsfg, 8mb-ram). Detalle en `verification.json`.
- Beta 0.2.5 (2026-12-13): `installers-tester/beta-0.2.5/verified/BAG2-BETA_Installer_0.2.5.exe`, 1,053,975,313 B, SHA256 `AD5E8F47…19F8`. Payload = 0.2.4 + exe `8BE2EE55…` (cadencia NTSC 59,826 Hz y fence de Vulkan, parches `fix-ntsc-vblank-rate`/`fix-vk-work-fence`), `bag2jp_online.txt` = BAG2, servidores = 4 MQTT (34.26.30.28 primero) + 2 STUN, LEEME con el disco incluido. Textos del instalador: `.nsi` guardado como UTF-8 con BOM y compilado con `/INPUTCHARSET UTF8` (antes los acentos salían mal); comprobado con un fixture NSIS que el script se parsea como UTF-8. Verificado: extracción del archivo e instalación silenciosa 673/673 idénticos al payload y arranque `--no-launcher` (vulkan, frame gen x2, 8mb-ram implícito, disco del instalador NTSC-J SLPM-86219, sin errores en stderr). Detalle en `verification.json`.
- Beta 0.2.6 (2026-12-14): `installers-tester/beta-0.2.6/verified/BAG2-BETA_Installer_0.2.6.exe`, 1,053,982,501 B, SHA256 `C0B8CA07…68DC`. Payload = 0.2.5 + exe `633D44B0…` (efectos BAG1 en campaña, commit 4dff5e2). Verificado: instalación silenciosa 673/673 y arranque `--no-launcher` 25 s sin errores. Sin probar en juego: regresión versus, práctica, demo, Dance View; campaña solo observada por el owner sin grabación.
  - Nota (2026-12-14): ese exe se compiló en `BAG2JP-perf-next-build` e incluye también, sin declararlo entonces, el índice incremental de overlays de la Fase 1 del plan de tirones (`patches/psxrecomp-fix-incremental-overlay-rescan.patch`; cadena `loader_index_published` presente). Revisión en frío APROBADA a posteriori; **sin validar en juego**. Evidencia: `_work/antibias/hitch.md`.
- Beta 0.2.7 (2026-12-14): `installers-tester/beta-0.2.7/verified/BAG2-BETA_Installer_0.2.7.exe`, 1,904,854,823 B (cerca del límite de 2 GB de NSIS), SHA256 `D35DBDA7…00F3`. Payload = 0.2.6 + `music_cd/` (28 FLAC, 838,522,560 B) + `bag2jp_lobby_bgm.flac`, copiados de `_work/netplay_peer2`; el lobby online los lee junto al exe (`bag2jp_lobby_ui.c`) y faltaban en 0.2.6. Exe sin cambios (`633D44B0…`). Verificado: instalación silenciosa 702/702 y arranque `--no-launcher` 25 s sin errores. Sin probar: reproducción de canciones en lobby/partida online.
- Beta 0.2.8 (2026-12-14): `installers-tester/beta-0.2.8/verified/BAG2-BETA_Installer_0.2.8.exe`, 1,904,854,858 B, SHA256 `CF29F306…8497`. Payload = 0.2.7 + exe `720AB31F…` con el arreglo de la primera apertura de ONLINE MATCH: `bag2jp_lobby_ui_open(1)` lee el mando una vez para absorber el ○/B aún pulsado, que antes contaba como pulsación nueva y cerraba el lobby (`bag2jp_lobby_ui.c`). Owner lo probó con mando en exp-8mb navegando el menú: abre a la primera. Grabación abortada ("capture window identity changed"), no aceptada; revisión en frío pendiente. Verificado: instalación silenciosa (exe idéntico) y arranque `--no-launcher` 25 s.
- Beta 0.2.9 (2026-12-14): `beta-0.2.9/verified/BAG2-BETA_Installer_0.2.9.exe`, 1,904,855,420 B, SHA256 `6A7C4889…7371`. Exe `F87C0AB9`: el sink SDL del lobby descarta pulsaciones con timestamp anterior a la apertura (`s_open_ns`); el ○ de confirmar (EAST→Escape) llegaba tras `ui_open` y cerraba el lobby con DualSense. Script NSIS reescrito con BOM UTF-8 (sin BOM los acentos salían mal). Verificado: instalación silenciosa 702/702, arranque 25 s; log del lobby del owner sin cierre. Revisión en frío pendiente.
- Beta 0.2.10 (2026-12-14): `beta-0.2.10/verified/BAG2-BETA_Installer_0.2.10.exe`, 1,933,398,165 B, SHA256 `7E278643…2DA5`. Hallazgo: los instaladores ≤0.2.9 no llevaban `overlay_toolchain/` ni caché, así que en los PCs de testers todo overlay quedaba interpretado (causa probable de tirones). Payload = 0.2.9 + `overlay_toolchain/` (29 MB) + `cache/SLPM-86219/tcc/win-x64/cg18_4d5baabf_gc4ceb1ca1_f2` desde exp-8mb (816 DLL + .ranges/.ok, 56 MB). Tag igual al que genera el exe instalado. Verificado: instalación silenciosa 2650/2650, arranque 40 s sin recompilar ni rechazar DLLs (816→816). Cobertura = lo jugado en exp-8mb; lo que falte lo compila el toolchain en segundo plano. Sin prueba de canción todavía.
- Beta 0.2.11 (2026-12-16): `installers-tester/beta-0.2.11/verified/BAG2-BETA_Installer_0.2.11.exe`. Incluye: 120 FPS Vulkan + LSFG-VK sin ghosting ni slowdowns (`patches/psxrecomp-120fps-lsfg-timing.patch`), temporización NTSC `566128` (`0.000 ms` deriva), `start_offset_ms = -200` por defecto en `[song_sync]`, corrección `GetlocL` en `Retry` (`patches/psxrecomp-getlocl-seek-sync.patch`), miniatura `bag1_shorty.png` en SOUNDTRACKS, restauración del humo de Gas-O en hueso 8 y `CAUGHT` habilitado para los 18 rivales (`0..17`).
- Instalador fuente `installer/bag2jp_release.nsi`, copia compartida `installer/release_payload.nsh`, compilador Windows NSIS **3.13**. Nombre acordado `BAG2-BETA_Installer_0.1.1.exe`. Las actualizaciones no sobrescriben cards/configs; una configuración existente también evita autotune aunque no tenga marcador. Regresión aislada: 9 archivos iniciales correctos, 8 existentes preservados, exe actualizado; RED→GREEN del guard de autotune. Evidencia `_work/release-audit/beta-0.1.1/{autotune-red.log,nsis-payload-test.json}`. No se ejecutaron accesos directos, registro ni el juego en esa prueba.
- Entrega local: `D:/Games/Bust A Groove 2 (Japan)/installers-tester/beta-0.1.1/verified/BAG2-BETA_Installer_0.1.1.exe`, 954,479,009 bytes, SHA256 `1ffa1ef9a44b58d14b2e41cb35149f0a113053602b2775a4c1daaf1e73f34ac7`. Compilación final 56.746 s; extracción/comparación 10.228 s: los 455 archivos coinciden con el freeze, sin faltantes ni discrepancias; ProductVersion/FileVersion `0.1.1`. Reportes `_work/release-audit/beta-0.1.1/{installer-final-build.json,installer-verification.json}`.
- Límite: se extrajo el instalador real y se probó por separado su macro de copia/actualización; no se ejecutó su interfaz completa, registro ni accesos directos. No es una validación nueva de partida completa/online. El primer candidato sin guard de autotune queda retenido y no es la entrega. No se publicó ni se modificó la instalación estable.

## Snapshot

`BAG2JP-project-snapshot.tar.gz` se conserva fuera de Git y se obtiene del árbol
de build sin directorios de compilación. Incluir docs/herramientas canónicas
actualizadas; verificar hashes internos antes de reemplazar el snapshot y
conservar el anterior. El snapshot no garantiza todos los assets/evidencias de
`_work/`: comprobarlos por separado. No extraerlo sobre un árbol con cambios.

[Historial anterior](archive/project-before-audit.md): versiones, paths VM y
configuraciones de octubre no describen automáticamente la instalación actual.

## Inventario de limpieza — 2026-11-13 (sin borrado)

Alcance: solo `D:/Dev/Recomp/BAG2JP`, no todo `D:/Dev` ni el árbol de build.
Inventario de metadatos: 47 709 archivos, 189,575 GB decimales lógicos;
8,205 s, sin errores de recorrido ni enlaces/junctions omitidos. No mide espacio
físico recuperable. Evidencia en `_work/cleanup-audit-20261113/`:
`files.json` SHA-256 `b05e2226e433d11849e858ff4ee284fe93950374ebab21dae501675eb177380a`,
`summary.json` SHA-256 `8a166439559d17ef83d25c657037a408b1f29ec7a1a41dbc53508b5fd752c11f`.

| Grupo | Tamaño observado | Interpretación / propuesta, no autorización |
| --- | --- | --- |
| `_work/_to_delete/hq_preview_comet_magic_tower.mp3.f32` | 59,666 MB | Candidato temporal; nombre no demuestra por sí solo que no tenga consumidores |
| `__pycache__` en el árbol | 3,007 MB / 205 archivos | Caché regenerable; no incluye `CMakeFiles` |
| `debug00.log`, `debug10.log`, `debug20.log`, `debug30.log`, `index.log`, `save.log` en raíz | 9560 bytes | Logs sueltos; revisar referencias antes de retirar |
| `tools/ffmpeg-skill` | 2,960 MB | Copia antigua v3.2.3, sustituida operativamente por `.agents/skills/ffmpeg-skill` v3.6.0; decisión pendiente en `notes/assets.md`, no son copias idénticas |
| `_work/recordings/*/review.mkv` | 72,564 GB / 34 archivos | Derivados de `raw.mkv` + WAV/logs; generación en `tools/test/bag2_record.py:726-779`; no borrarlos sin comprobar reconstrucción y referencias de manifests |
| `_work/recordings` completo | 151,873 GB / 35 carpetas | 17 manifests aceptados técnicamente (80,047 GB), 15 rechazados (71,456 GB), 3 sin aceptación (0,371 GB); rechazado no significa inútil |
| `_work/versus-runs` | 13,646 GB | Evidencia, RAM, capturas y copias protegidas; no es caché descartable en bloque |
| `_work/portable_test`, `_work/portable_test_v8`, `_work/netplay_peer2` | 1,756 GB en conjunto | Instalaciones de ensayo: revisar sesiones, saves y referencias antes de archivar |
| `releases` | 3,235 GB | Historial de entregas, no basura automática |
| Ocho `BAG2JP-project-snapshot.previous-*` en raíz | 658,955 MB | Respaldos históricos, no duplicados verificados; conservar snapshot vigente y anterior según AGENTS |

Los siete insumos de reconstrucción comprobados existen para los 34 reviews:
raw, WAV, audio-sync, session, ffmpeg.log, heartbeat y events.csv. Solo se comprobó
existencia, no integridad ni reproducción; no se ejecutó FFmpeg ni se reescribió
ningún manifest. No sumar potenciales ahorros de reviews y carpetas rechazadas:
se solapan. Proteger íntegra la toma activa `gaso-combined-ae-f2` y los originales.

Preflight `20261113T193334391870Z-cleanup-inventory` pasó en 0,342 s; conserva drift
previo de `bag2jp_gaso_caught.c` (42 fuentes coincidentes, una distinta y una sin
mapeo); build/deploy coinciden. Ninguna sincronización, juego, commit ni limpieza.
Se usaron scripts deterministas para tamaños y clasificación por manifest, no un
LLM local; grabación, RE adicional y recodificación no aportan a este inventario.
El primer script falló por escape de rutas JS; repetición con `/` correcta. Una
impresión posterior falló por cp1252 después de guardar ambos informes; la lectura
de la cola del log se repitió con JSON ASCII, sin regenerar informes ni evidencia.
Siguiente: el owner elige alcance; preparar lista exacta y comprobaciones antes de
cualquier eliminación. `active_task` de Gas-O no cambia por esta auditoría.

El owner respondió «okay procede» a preparar la lista conservadora. Se generaron
`_work/cleanup-audit-20261113/conservative-list.json` y `conservative-paths.txt`,
sin borrar nada: 205 archivos `.pyc` en `__pycache__` (3 007 488 bytes) y el temporal
de audio nombrado arriba (59 665 536 bytes), total lógico 62 673 024 bytes.
La lista JSON registra rutas exactas, tamaños, mtime y SHA-256; su SHA-256 es
`1fc2cdfcc5164da037dacce8c2de5787b52c21b932aacb7b23dcfdb0ffce8e7d`.
No contiene archivos versionados ni enlaces; una caché había cambiado desde el
inventario y se fijó su estado actual. No incluye logs, fuentes de la skill antigua,
grabaciones, respaldos, releases ni instalaciones de ensayo. Se verificó lectura
de retorno del JSON. Python determinista evita clasificación aproximada con LLM;
FFmpeg y juego siguen sin aportar a esta selección de metadatos.
Preflight `20261113T194115605466Z-cleanup-conservative-list` pasó en 0,393 s;
conserva el drift fuente anterior, pero ahora `deployed_exe_matches=false`:
no se intervino en build/deploy ni en sesiones activas para investigarlo.
Siguiente: confirmar eliminación de esta lista exacta, no limpieza recursiva;
revalidar hashes, seguimiento Git y enlaces antes de actuar. Ahorro real no medido.

El owner confirmó «si, autorizo» y se ejecutó únicamente esa lista con
`py -3.13 D:/Dev/Recomp/BAG2JP/_work/cleanup-audit-20261113/execute-conservative-cleanup.py`.
Comprobación previa: 206 archivos actuales válidos y cuatro guardas negativas
rechazan hash/mtime/ruta alterados y archivo versionado; sin borrados en esa prueba.
Resultado `deletion-result.json`: `completed`, 206 archivos eliminados,
62 673 024 bytes lógicos, cero restantes, 0,581 s. No se eliminaron directorios.
`deletion-journal.jsonl` registra cada eliminación; Git status y hashes del estado
activo y del manifest `gaso-combined-ae-f2` permanecieron iguales durante la limpieza.
No se midió espacio físico reclamado. Las cachés podrán regenerarse al usar Python.
Siguiente: no hay más limpieza autorizada; revisar derivados de video o respaldos
solo si el owner elige una nueva fase. `active_task` de Gas-O permanece intacto.
- **2026-12-16 — Release 0.3.0:** `BAG2-BETA_Installer_0.3.0.exe` generado con `GLOBAL SYNC -220 ms`, `BEAT GUIDE`, SFX y reparación de cursor en `MODS/SOUNDTRACKS`, y `BAG2JP_Config.exe` sincronizado con pacing `mailbox` LSFG-VK en todos los presets.
