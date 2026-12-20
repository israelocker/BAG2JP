---
id: bag2jp-lsfg-vk
title: "lsfg-vk: autorización, origen del DLL y estado de la integración"
tags: ["framegen", "vulkan", "lsfg-vk", "lossless-scaling", "licencia"]
summary: "Autorización del autor por Discord (2026-12-04) y verificación del lsfg-vk.dll: no está en el repositorio de lsfg-vk; lo aporta la rama beta 'lsfg-vk' de Lossless Scaling en Steam, que sustituye la instalación por 3 archivos. DLL verificado: PE64, 101 recursos RCDATA con los RID esperados y 99 blobs SPIR-V."
related: ["plans/pending/lsfg-vk-frame-generation-plan.md", "notes/project.md", "notes/assets.md"]
created: "2026-12-05"
updated: "2026-12-06"
edited: "2026-12-06"
doc_kind: topic
---

# lsfg-vk en BAG2JP

## Autorización (2026-12-04)

El owner habló con el autor (PancakeTAS) por Discord y obtuvo permiso para tomar el
archivo DLL de su programa e integrarlo en el port. Fecha y canal según el owner;
texto exacto de la conversación y captura: pendientes de adjuntar.

Límites que siguen vigentes:

- La autorización cubre **integrar** el motor. No convierte `Lossless.dll` ni
  `lsfg-vk.dll` en redistribuibles: nunca entran en git, en el instalador ni en el
  snapshot. Cada usuario aporta los suyos.
- BAG2JP es un port gratuito no comercial, así que la cláusula NC de
  CC BY-NC-ND 4.0 no es el problema; la ND se cubre con este permiso explícito.

## De dónde sale `lsfg-vk.dll`

No está en el repositorio de lsfg-vk (`git.lsfg-vk.dev/lsfg-vk`, tag 2.0.0) ni en
`lsfg-vk-archive`: solo hay fuentes y binarios de Linux. El proyecto lo espera dentro de
la carpeta de Lossless Scaling (`lsfg-vk-config/src/config.cpp`, `findDll()`); la guía de
instalación pide cambiar Lossless Scaling a la rama beta **`lsfg-vk`** en Steam.

Verificado el 2026-12-05 con la rama seleccionada: Steam renombra la entrada a
«Lossless Scaling [lsfg-vk]» y **reemplaza la instalación por 3 archivos**:

| Archivo | Bytes | SHA-256 |
|---|---|---|
| `lsfg-vk.dll` | 2.143.232 | `D22B2D3F77B31FB7926A08DEC2A118C6E83BA6E772FE0F16476ABF986C865804` |
| `Lossless.dll` | 7.521.280 | `626B196D799606CD4250B7B29E04228692AB70CF56A5D1BBB56D748C8219F0EB` |
| `README.txt` | 20 | (solo `https://lsfg-vk.dev/`) |

Consecuencias:

- El programa Lossless Scaling **no arranca** en esa rama (`LosslessScaling.exe`
  eliminado). Es un paquete de «archivos requeridos», no una beta del programa.
- Al volver a la rama estable, Steam borra `lsfg-vk.dll`. Copia local de trabajo:
  `_work/lsfg-vk-dll/` (ignorado por git).

## Verificación del DLL (paso 1.1)

- PE32+ x86-64; `.text` 0xED8, `.rdata` 0xD8E y `.rsrc` 0x208AE8: es un contenedor de
  shaders, no una librería con lógica.
- 101 recursos RCDATA (tipo 10), IDs 1–98, 2147488584 y tipos 16/24
  (versión/manifiesto). Coincide con el esquema de `parseDll()`: RID 1 = generate,
  2147488584 = mipmaps (corregido: 0x80001348, no 0x80000208), 3–26 y variantes FP16.
- 99 firmas SPIR-V (`03 02 23 07`) dentro de los recursos: la v2 ya entrega SPIR-V, no
  DXBC, así que no hace falta la conversión DXBC→SPIR-V descrita en el blog de la v1.
  Verificado: `parseDll()` sin modificar lee el DLL del owner (99 recursos, 0 ausentes,
  96 shaders con magic SPIR-V).

Script de inspección: `%TEMP%/pe_rsrc.py` (parseo de recursos PE); repetible con
`py -3.13 pe_rsrc.py <dll>`.

## Resultado de la fase 1 (2026-12-05)

- Fuente vendorizada: `_work/lsfg-vk-src` (clone tag 2.0.0, ignorado por git).
  Compila en Windows con `x86_64-w64-mingw32-clang++ -std=c++20` (WSL/llvm-mingw).
- Puente Win32: `ExternalHandle = void*`, memoria/semáforo `OPAQUE_WIN32`, export vía
  `getMemoryWin32HandleKHR`/`getSemaphoreWin32HandleKHR`, import vía
  `importSemaphoreWin32HandleKHR`. Tipos de handle centralizados en
  `vkhelper::OPAQUE_MEMORY_HANDLE`/`OPAQUE_SEMAPHORE_HANDLE` (los usa también
  `pipeline.cpp`).
- Dos fallos de portabilidad encontrados y corregidos: heap BAR para buffers
  host-visibles (`VK_ERROR_OUT_OF_DEVICE_MEMORY`) y export con `OPAQUE_FD` en
  `pipeline.cpp`.
- Harness `_work/lsfg-vk-build/harness.cpp`: importa los handles exportados, sube dos
  frames, ejecuta `dispatch(1)`/`acquire()`/`idle()` y escribe `generated.ppm`.
  Resultado con el DLL real: `1280x720 layers=2 format=37` (A2B10G10R10),
  `nonBlack=921599/921600`, `OK`.
- **Implicación para la fase 2:** el motor entrega `A2B10G10R10` (format 37), no BGRA8;
  el renderer tendrá que pedir/hacer la conversión o elegir el color space que devuelva
  RGBA8. Los buffers host-visibles deben ir a memoria de sistema, no al heap BAR.

## Distribución a testers (decisión del owner, 2026-12-05)

Owner: "no te pido que lo subas a git, es para los tester, y ellos tienen tambien lossless
ademas ya tengo la autorización del autor para usarlo como esta documentado".

- `lsfg-vk.dll` se **incluye en el instalador de testers** (junto al exe), para que solo
  tengan que instalar, autoconfigurar en el HUD y jugar.
- Sigue **fuera de git** y de cualquier publicación pública; la copia de origen es
  `_work/lsfg-vk-dll/` (hashes arriba).
- Los testers también tienen Lossless Scaling; el runtime buscará primero el DLL junto
  al exe y, si falta, en la instalación de Steam.

## Siguiente paso

Fase 2 del plan (`plans/pending/lsfg-vk-frame-generation-plan.md`): integrar el motor en
`gpu_vk_renderer.c` (ciclo de vida, copia del swapchain, inserción de frames, FIFO +1
imagen, interacción con el pacer).

## Fase 5: validación en juego (2026-12-05)
- Cuelgue arreglado (semáforo timeline importado mal, falta de señal timeline, espera sin límite, segundo present sin recursos propios). Toma `lsfg5` aceptada sin cuelgue.
- Ritmo a la frecuencia del monitor: `lsfg_host_dispatch(total)` + `lsfg_host_acquire_next`; generados por fotograma real según slots de refresco (tope multiplicador-1). Exe 1E4910378FDAA015 en BAG2JP-exp-8mb, `external_frame_gen_multiplier = 3`.
- Toma `lsfg6` aceptada (389 latidos, 59.94 fps reales, Responding=True). Log runtime `lsfg_rate presents_per_s` estable 143.9-144.1 (84 generados/s) a 143 Hz. La grabación WGC está limitada a 60 fps: no prueba los 144 visualmente.
- Pendiente: conformidad visual del owner (artefactos de interpolación es juicio humano); el lanzador borra `external_frame_gen`/renderer al pulsar PLAY (se usa skip_launcher); game.toml necesita `offer_vulkan = true`. Backups `*.bak-lsfg-test` en G.
- Nota: el diseño de "Fase 5" de arriba (dispositivo separado + import OPAQUE_WIN32) quedó **sustituido** por el de la sección siguiente.
- Lanzador (2026-12-05): la semilla de primera ejecución se reconstruía desde globales y perdía `external_frame_gen*`; ahora se copian de settings.toml y el interruptor del lanzador se guarda. `offer_vulkan = true` añadido al game.toml del proyecto. Exe EC72C00716AE58BA desplegado, `skip_launcher = false`. Verificado: tras salir del lanzador settings.toml conserva vulkan/external_frame_gen/multiplicador 3. No verificado: pulsar PLAY (el escritorio estaba en uso por el owner). Revisión en frío pendiente.

## Dispositivo compartido y arreglos de estabilidad (2026-12-05, EXPERIMENTAL)

Estado: **experimental, sin conformidad del owner**. Exe en `BAG2JP-exp-8mb` desde
`BAG2JP-perf-next-build/.../build-win-perf-next/BAG2JP.exe`.

### Diseño
- El motor ya no crea un `VkDevice` propio: `lsfg_host_create_ex` (en `lsfg_host.cpp`)
  construye `lsfgvk::Instance`/`Context` sobre el `VkInstance/VkPhysicalDevice/VkDevice/
  VkQueue` del renderer (`s_dev`, `s_queue`). Las imágenes (`src` 2 capas, `dst`) y el
  semáforo timeline son `VkImage`/`VkSemaphore` del propio dispositivo: no hay export/import
  Win32, ni transferencia de propiedad de cola, ni `vkDeviceWaitIdle` por frame.
- Orden renderer↔motor solo por timeline: el host señala V al subir el frame; el generado i
  está listo en V+1+2i; `lsfg_present_generated` espera ese valor **dentro del submit**
  (espera GPU) y señala V+2(i+1) cuando termina de leerlo. Espera CPU únicamente en el
  camino de rescate (no se pudo presentar), con tope de 200 ms.
- Acquire/present de los frames generados con semáforos **binarios**: un `acq_sem` y un
  `rend_sem` por imagen del swapchain (creados/destruidos con él). El timeline del motor
  nunca se usa como semáforo de acquire/present.
- Swapchain FIFO con imagen extra cuando FG está activo; `create_swapchain` registra
  `swapchain present mode=FIFO images=4 (requested min 4) fg=1`.
- Fallo del motor en caliente: `lsfg_fail_disable()` sube el timeline por encima de todo
  valor pendiente, hace `vkDeviceWaitIdle`, destruye el host y desactiva FG (el teardown
  no se cuelga). Sin `VK_KHR_synchronization2` el motor no se crea (se registra el motivo).

### Causas encontradas (en orden)
1. **Motor no creado:** el swapchain se creaba antes de que el launcher activara FG y no
   había creación diferida.
2. **`dld->init(instance, device)` sin `dld->init()` previo:** desreferenciaba un
   `vkGetInstanceProcAddr` nulo.
3. **Crash `rip=0` en `Pipeline::Pipeline`:** `vkCmdPipelineBarrier2KHR` era NULL porque
   `s_dev` (Vulkan 1.2) no habilitaba `VK_KHR_synchronization2`. Arreglo: extensión +
   `VkPhysicalDeviceSynchronization2Features` en `create_device`, si el dispositivo la ofrece.
4. **Semáforos:** el timeline del motor se usaba como semáforo binario de acquire/present
   (inválido; el contador se quedaba en 4 y `vkWaitSemaphores` vencía). Además se señalaba
   el timeline con valor 0.
5. **Esperas serializadas:** `vkDeviceWaitIdle` del motor + `context->idle()` + espera CPU
   de 200 ms por frame generado limitaban a ~64 presents/s. Sustituidas por dependencias GPU.

### Evidencia
- Prueba de 60 s, `long_test.ps1`, sin crash (`psx_last_run_report.json` no actualizado):
  `lsfg_rate presents_per_s` sube de 64.1 a **141.5-142.2** estable (generated ≈ 81.5/s,
  ~60 fps reales, FIFO a 144 Hz, `external_frame_gen_multiplier = 3`).
- Probe opt-in (`BAG2JP_LSFG_PROBE=1`, píxel central del dst): valores `000000FF` → `AAAAAAFF`
  → `FFFFFFFF`; el motor genera contenido, no negro.
- Grabación WGC aceptada: `_work/recordings/lsfg-fg-20261205-233442` (`manifest.json`
  `"accepted": true`, 289 latidos, 59.929 fps, jitter p99 10.9 ms, 0 stalls). `blackframe`
  (amount=98, threshold=32): 218 de 1375 frames negros, en 6 bloques contiguos y **ninguno
  aislado** (0.00-0.33, 3.22-3.83, 5.77-6.65, 8.98-9.40, 12.27-13.05, 27.13-28.88 s). Se
  atribuyen a los fundidos ENIX/METRO y a la intro (identificación aportada por el owner;
  no comprobada fotograma a fotograma por el agente).

### Revisión en frío (2 rondas, runtime `gpu_vk_renderer.c`)
- Ronda 1: **DEFECTOS** (sync2 sin comprobar, `rend_sem` único, resultados de acquire/submit
  sin comprobar, barrera release obsoleta, caminos que desactivan FG sin destruir el host,
  present mode con creación diferida, comentarios/fence). Todos corregidos.
- Ronda 2: **APROBADO** con 2 arreglos recomendados (suelo del timeline en
  `lsfg_fail_disable`; `vkCreateSemaphore` de `rend_sem` y recreación del swapchain tras un
  acquire sin presentar), aplicados. Desviación: no se añadió `vkQueueWaitIdle` antes de
  señalar en `lsfg_fail_disable`, porque podría bloquear justo con un submit del motor
  esperando el valor que se va a señalar; el suelo `next_value + 2*3 + 16` basta.

### Deuda conocida
- Creación doble del motor si FG se activa tarde (se crea, se reconstruye el swapchain y se
  crea de nuevo). Funciona pero es redundante.
- Exige `VK_KHR_synchronization2` como extensión KHR (no usa el core 1.3 de Vulkan).
- El probe `BAG2JP_LSFG_PROBE` queda en el código, apagado por defecto.
- **No ejercitados:** los caminos de error (fallo de acquire/submit/present, `lsfg_fail_disable`,
  recreación por imagen varada, ausencia de sync2) y la activación de FG con el juego ya
  abierto.

### Patches (regenerados 2026-12-05)
`patches/lsfg-vk-gpu_vk_renderer.patch`, `lsfg-vk-host-cpp.patch`, `lsfg-vk-host-wrapper.patch`
(diff contra `HEAD` de `psxrecomp`), y nuevo `lsfg-vk-third-party-shared-device.patch`
(`runtime/third_party/lsfg-vk/{lsfg-vk-helper,lsfg-vk-pipeline}` frente a upstream 2.0.0).
`lsfg-vk-main-cpp.patch` no cambia; `lsfg-vk-runtime-cmake.patch` sin cambios funcionales.
Como `gpu_vk_renderer.c` y `main.cpp` ya llevaban otros cambios del árbol de rendimiento, los
patches contienen también esos cambios (igual que los anteriores).

### Opción en el menú MODS (2026-12-06)
Fila nueva `FRAME GEN` en el menú MODS en juego (paquete
`bag2jp.enhancement.frame-gen`, feature `frame-gen`, opción `multiplier`, valores
`off` / `60` / `120` / `144`, por defecto `144`). Es host-only y se aplica en caliente:
`psx_mod_set_external_frame_gen(multiplier)` (nueva API en `mod_plugins.h`, implementada en
`main.cpp`) fija el multiplicador de lsfg-vk y activa/desactiva el motor. `off` deja que mande
el ritmo configurado por el lanzador; `60` mantiene el motor activo con multiplicador 1 (0
frames generados) porque es la única ruta que presenta por un swapchain FIFO: 60 estables y sin
desgarro; `120` = x2; `144` = x3, que un panel de 144 Hz recorta por FIFO.
El plugin (`mods-src/bag2jp.enhancement.frame-gen/bag2jp_frame_gen.c`) aplica el valor guardado
en la activación y registra `psx_mod_register_option_changed_plugin` para el cambio en vivo;
la elección se persiste en `mods/state.toml`.

Evidencia (prueba de 60 s, `exp-8mb`): `mod selected external frame generation x3`,
`engine ready ... (shared device)` y `lsfg_rate presents_per_s=141.7`. Con la opción `60`
(probada fijando `multiplier = "60"` en `state.toml`): `mod selected stable 60 FPS synced to the
display (no interpolation)`, `swapchain present mode=FIFO ... fg=1` y
`lsfg_rate presents_per_s=59.9 generated_per_s=0.0`. El paquete entra en el plan de mods y el
menú arranca sin errores (`bag2jp_mods_menu.log`).
**No verificado:** navegación real del menú y el cambio en vivo desde la fila (el build de
rendimiento no expone el servidor de debug para inyectar pad); se ve al abrirlo el owner.
`lsfg-vk-main-cpp.patch` regenerado y nuevo `lsfg-vk-mod-plugins.patch`.

**Coste medido en baile real (2026-12-06, A/B/A 150 s, 4K + PGXP + HD, Vulkan, autoplay,**
`_work/lsfg-fg-bench/fg_aba_results.json`): control `off` **36,93 %** y **36,32 %** de un núcleo
(media 36,63; hilo 1 25,8/26,4, GPU 3D 7,24/6,62, RAM 932/1014 MB); con `144` **42,47 %**
(hilo 1 27,72, hilo 2 11,08, GPU 3D 9,18, RAM 926 MB) y `lsfg_rate presents_per_s=141,3`
(`generated_per_s=81,3`). Sobrecoste del generador: **+5,8 a +6,2 puntos de CPU de un núcleo**
(+16-17 %), **+2,3 puntos de GPU 3D**, RAM sin cambio. Medición de la intro para comparar
(no vinculante): `off` 2,1 % GPU / `144` 8,8 % GPU y +10 W. La subida es del mismo orden en
ambas escenas; el motor no escala con la carga gráfica.

### Aprobación y paquete para testers (2026-12-06)
El owner **aprobó la actualización** el 2026-12-06 y pidió un ejecutable para testers y el push
del repositorio. Alcance de la aprobación: el build de rendimiento v5 con la opción FRAME GEN y
el coste medido arriba; la navegación real del menú y el cambio en vivo siguen sin verificar por
el agente (el build no expone el servidor de debug), así que los confirma el tester.

Paquete de actualización `releases/v9-frame-gen-tester/` y
`releases/BAG2JP-FG-tester-20261206.zip` (14,3 MB, git-ignorado): `BAG2JP.exe`
(SHA-256 `117C52CF…6D19EC`, idéntico a la salida de build), `lsfg-vk.dll`
(`D22B2D3F…A49742A8`), los dos paquetes de mods (`bag2jp.enhancement.frame-gen` y
`bag2jp.feature.mods-menu` con `menu_assets`), `LEEME.txt` con instrucciones y
`SHA256SUMS.txt`. Es un delta sobre una instalación existente: no incluye datos del juego ni
instalador NSIS (no hay `makensis` disponible y no se instalaron paquetes sin permiso).

### Pendiente
Validación visual del owner en `BAG2JP-exp-8mb` (artefactos de interpolación y fluidez a
144 Hz son juicio humano), pulsar PLAY desde el lanzador y la cold review de lo que cambie
después.

### Instalador NSIS para testers (2026-12-06; corrige la línea anterior)
La comprobación previa no encontró `makensis` por la ruta: **NSIS 3.13 ya está instalado** en
`C:\Program Files (x86)\NSIS`. Instalador completo generado:

- Payload `releases/v10-installer/payload/BAG2JP-online` (1,29 GB, git-ignorado): base del
  instalador v8 + mods sincronizados de `BAG2JP-exp-8mb` (sin los `bag2jp.test.*` ni sus
  bloques en `state.toml`), `BAG2JP.exe` actual, `lsfg-vk.dll`, `BAG2JP_Config.exe`,
  `settings.toml` del instalador con `[song_sync]`, `game.toml` actual con
  `offer_vulkan = true` (sin la ruta de disco de esta máquina) y `mods/state.toml` con
  `expanded-ram` activo.
- `releases/v10-installer/BAG2-BETA_Installer_0.2.0.exe` (743,3 MB, recompilado
  2026-12-06 01:39 con el HUD que elige OFF/60/120/144).
- Flujo: el HUD `BAG2JP_Config.exe` se abre solo tras instalar si no había `settings.toml`
  previo (`Exec` en la sección; omitido en modo silencioso), queda instalado en la carpeta y
  con acceso directo "BAG2JP - Configuración" (antes apuntaba al lanzador). La página final
  ya no lanza el juego: el tester pulsa "Guardar y Jugar" en el HUD.
- El panel GENERACIÓN DE FOTOGRAMAS del HUD ya no es un placeholder: ofrece
  OFF / 60 / 120 / 144 y guarda el valor como opción del mod en `mods/state.toml`
  (misma fuente que la fila FRAME GEN del menú MODS).
- Verificado: instalación silenciosa en carpeta temporal (HUD, dll, `song_sync`, 8 MB RAM,
  exe `117C52CF…`), reinstalación conserva `settings.toml` y `state.toml` (SHA-256), el HUD
  arranca desde la carpeta instalada (`_work/graphics-configurator/installer-hud.png`) y el
  juego arranca desde esa instalación con `renderer = vulkan`, `lsfg: engine ready
  1920x1080 ... (shared device)` y `8mb-ram activated implicitly`. No automatizable: el clic
  siguiente→siguiente real y la apertura automática del HUD; los confirma el owner.

### Instalador NSIS para testers beta 0.2.1 (2026-12-06)

Corrige el payload de la 0.2.0, que **no** llevaba el disco completo: ahora el instalador
incluye `disc/Bust A Move 2 - Dance Tengoku Mix (Japan).bin` (559.035.120 bytes, MD5
`E66918A9A2E5102464C60EAB26E39169`, el `known_md5` de `game.toml`) y su `.cue`, como en
beta-0.1.2/0.1.3. Cambios versionados: `installer/settings.toml` con
`[disc] path = "disc/Bust A Move 2 - Dance Tengoku Mix (Japan).cue"`, `disc.cfg` en el payload
preservado en reinstalaciones (`release_payload.nsh`: excluido del `File /r` y escrito con
`SetOverwrite off`), versión por defecto `0.2.1` y texto de espacio necesario (1,9 GB).
El `mods/state.toml` del payload gana la feature `frame-gen` de exp-8mb
(`multiplier = "144"`); `expanded-ram` sigue activo y su dependencia
`psx.enhancement.8mb-ram/8mb-ram` se activa implícitamente (línea de log verificada).

El HUD se recompiló en WSL (incluye el arreglo de texto 9d3aca9, posterior al binario de la
0.2.0): `tools/graphics_configurator/build.sh app|tests`, tests `ALL PHASE A CORE TESTS
PASSED (0 failures)`, SHA-256 `9B93E8F3…0521`. `BAG2JP.exe` y `lsfg-vk.dll` del payload son
idénticos a exp-8mb (`117C52CF…D19EC` y `D22B2D3F…865804`); los mods comunes no difieren de
exp-8mb (solo faltan los `bag2jp.test.*`, backups y `disabled_mods/`, a propósito).

Publicado en `installers-tester/beta-0.2.1/` (`verified/`, `payload/`,
`extracted-verification/`, `verification.json`):
`BAG2-BETA_Installer_0.2.1.exe`, 1.010.888.878 bytes, SHA-256
`871C27B3818EF8E6521C4AE9344D1949FB25D431716C73550FE399A6754C41E9`.

Verificado el 2026-12-06: instalación silenciosa en carpeta nueva (HUD, DLL, `[song_sync]`,
`expanded-ram` activo, exe con el SHA-256 esperado, disco dentro); reinstalación encima
conserva `settings.toml`, `mods/state.toml` y `disc.cfg` (probado con marcadores propios,
SHA-256 intactos) y el `disc/`; el HUD arranca desde la carpeta instalada (ventana
«Bust A Groove 2 — Configuración Gráfica», responde y cierra limpio); el juego arranca desde
esa instalación **sin ruta de ISO de esta PC** (solo el disco del instalador) con
`renderer = vulkan`, `lsfg: engine ready 1920x1080 … (shared device)`,
`8mb-ram activated implicitly`, `mod selected external frame generation x3` y
`lsfg_rate presents_per_s=141.1` (logs en `extracted-verification/boot_stdout.log` y
`boot_stderr.log`). Sigue sin verificar el owner: el clic siguiente→siguiente real, la
apertura automática del HUD tras instalar (en silencioso no abre, por diseño) y la conformidad
visual de FRAME GEN.

### Corrección de input P1/P2 compartido — beta 0.2.2 (2026-12-06)

El owner detectó navegando el menú que P1 y P2 se movían con el mismo input. Causa en la
instalación de la 0.2.1 (verificada en `Downloads\Bust A Groove 2`): el `keybinds.ini` del
payload tenía las cinco secciones de jugador idénticas (flechas + X/S/Z/A) y el runtime
**fusiona siempre** el teclado de cada slot (`pad_sources_for`: `keybinds` siempre activo en
`psxrecomp/runtime/src/main.cpp`), así que una flecha movía ambos cursores; además la
plantilla traía `p2_device = "gamepad"` genérico, el mismo alias que P1. En exp-8mb y
beta-0.1.3 la sección `[player2]` es distinta (arriba/abajo/izquierda/derecha = I/K/J/L,
cross = N, circle = M, triangle = V, start = P); el payload v10 la había perdido.

Arreglo: `[player2]` del payload con esos valores, `p2_device = "keyboard"` en
`installer/settings.toml` (P1 sigue `gamepad`; el teclado también maneja P1 por la fusión de
keybinds) y la misma corrección aplicada a la instalación viva de Downloads (con backups
`*.bak-pre-p2fix`; surte efecto al reiniciar el juego). Publicado como beta 0.2.2:
`BAG2-BETA_Installer_0.2.2.exe`, 1.010.888.939 bytes, SHA-256
`E37C921680C784130339370C449AE8E5B16F350CF85DF072C5C2B33887D25628`. Verificado: instalación
silenciosa y reinstalación del instalador (secciones P1/P2 distintas; se conservan
settings/state/disc.cfg/keybinds). El arranque en juego no se re-ejecutó porque el owner
tenía su sesión en curso; exe/dll/disco son idénticos a la beta 0.2.1 verificada y solo
cambia la configuración de input: la confirmación P1/P2 separados queda en su siguiente
sesión tras reiniciar.


## Actualización 2026-12-16 — 120 FPS Vulkan + LSFG-VK sin ghosting ni slowdowns
- **Correcciones en `gpu_vk_renderer.c` + `lsfg_host.cpp`**:
  - Orden de presentación corregido: frames generados primero (`lsfg_present_generated`), frame real `N` al final.
  - Índice de capa `s_lsfg_dispatch_idx` incrementado únicamente tras `lsfg_host_dispatch` exitoso.
  - Detección de flips 3D únicos (30 Hz) mediante `s_vk_tri_count` / `s_vk_tri_hash` + fallback 2D por `disp_x, disp_y`, generando `3` frames por flip 30 Hz (`119.7 presents/s`, `89.9 generated/s`, `skips=150/5s`).
  - `VK_PRESENT_MODE_MAILBOX_KHR` + hilo dedicado `vk_present_pacer_thread` con temporizador waitable de alta resolución (`8358 us` = `119.65 Hz`), `s_vk_queue_mutex`, `vk_pacer_drain()` en `acquire_present()` / `set_present_mode()` / `set_external_frame_gen()`, y `vk_pacer_shutdown()` en `vk_renderer_shutdown()`.
  - Variables de entorno `PSX_LSFG_FLOW_SCALE` (default `1.0`), `PSX_LSFG_PERF_MODE` (default `false`) y `BAG2JP_LSFG_LOG`.
- **Evidencia medida en `root = 15` (`BAG2JP-exp-8mb`, 4K + xBR)**:
  - Vulkan (`vk-f2-pacer` / `vk-final-1p`): `captured_fps = 120.0`, `max_pts_gap_ms = 8.33 ms`, `unique_visual_fps = 106.31–108.48` (`dxcam` `got_new = 3821–3850 / 4200`), `sign_reversal_rate_pct = 0.0%`, `motion_step_cv = 0.0–0.213`, `lap_ratio = 0.999–1.007`, `0` vbl drops, `p99_ms = 16.857 ms`, `gt33_count = 0`. Tiras `strips/dancer_strip.png` y `strips/hud_strip.png` inspeccionadas: 4 frames distintos, nítidos y sin ghosting.
  - OpenGL (`gl-reproj-test`, `settings.toml` restaurado a `vulkan` después): `unique_visual_fps = 30.21`, `mean_cpu_1core = 90.09%`, `max_cpu_1core = 126.6%` (inviable para 120 FPS en 4K+xBR).
- **Revisión en frío Goldfish Tier 1**: `gpu_gl_renderer.c` PASS; en `gpu_vk_renderer.c` se corrigieron `s_frame_idx++`, `s_lsfg_pacer_failed` diferido a `acquire_present()`, `vk_pacer_drain()` y `s_vk_queue_mutex`. Parche guardado en `patches/psxrecomp-120fps-lsfg-timing.patch`.

## Actualización 2026-12-16 — Configurator HUD e instalador 0.3.0
- `BAG2JP_Config.exe` (`tools/graphics_configurator`) e `installer/settings.toml` sincronizados con el pacing 120 FPS LSFG: escriben `vsync = "mailbox"`, `external_frame_gen_override_present_mode = false`, `external_frame_gen_pacing_mode = "mailbox"`, `external_frame_gen_multiplier` (`2` para `120`, `1` para `60`/`off`), y normalizan `"144"` legado -> `"120"` en todos los presets gráficos.
- Pruebas unitarias (`configurator_tests.exe`): PASS (0 fallos).

## Actualizacion 2026-12-20 - Portatil de prueba: driver AMD 26.12.1 y decision a 60 Hz
- El portatil de prueba (Vega 3) paso de 27.20.1028.1 (2020) a Adrenalin 26.12.1 (`Win32_VideoController.DriverVersion` 31.0.21927.6001). Tras reiniciar, `vulkaninfo` confirma `apiVersion = 1.3.260` y `VK_KHR_synchronization2`; LSFG ya arranca donde antes decia "engine unavailable".
- Con panel de 60 Hz el frame-gen x2 presenta ~120 frames/s pero el panel solo muestra 60: el contador sube, la fluidez visible no mejora y se suma ~1 frame de latencia (notado por el owner al jugar). Regla adoptada: con pantalla <=60 Hz el multiplicador por defecto es 60 (configurador y runtime); el usuario puede elegir 120 a mano.
- El instalador (NSIS) detecta GPU AMD con driver antiguo (<2022) y ofrece el instalador oficial; para testers se puede marcar una casilla que empaqueta el set-up de AMD (48 MB, `-DAMDDRIVER`) y lo lanza con UAC. El driver no se redistribuye en releases normales.
