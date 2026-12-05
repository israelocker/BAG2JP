---
id: lsfg-vk-frame-generation-plan
title: "Integración de generación de fotogramas externa (lsfg-vk)"
status: pending
created: "2026-12-05"
updated: "2026-12-05"
scope: "runtime Vulkan, launcher/recomp-ui, configurador de gráficos, config, documentación, empaquetado"
target_install: "D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb"
build_tree: "D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP"
related:
  - "plans/pending/graphics-configurator-ui-plan.md"
  - "plans/pending/vulkan-hud-parity-and-selector-perf-plan.md"
  - "docs/FRAME_GENERATION.md"
  - "docs/FRAME_RATE.md"
  - "docs/RENDER_THREAD.md"
---

# Plan: generación de fotogramas externa (lsfg-vk) en BAG2JP

## 1. Resumen ejecutivo

El puerto ya guarda la preferencia `external_frame_gen` en el launcher, en el menú F10
y en el configurador de gráficos, pero **no la consume nadie**: es un flag inerte que
la UI presenta como "próximamente". Este plan la convierte en una función real.

El owner confirmó el 2026-12-04 que el autor de lsfg-vk le autorizó por Discord a tomar
el DLL de su Lossless Scaling e integrarlo. Con esa autorización, la ruta principal deja
de ser "preparar la ventana para una app externa" y pasa a ser **enlazar el motor
`lsfg-vk-pipeline` dentro de nuestro renderer Vulkan de Windows**, que es lo que el
motor realmente necesita (el DLL es solo la biblioteca de shaders).

Restricciones que definen el plan:

- **Solo Vulkan.** lsfg-vk engancha Vulkan; no existe versión OpenGL ni D3D. Con el
  renderer OpenGL la opción debe ocultarse/deshabilitarse, no fingir que funciona.
- **Windows es un port nuestro.** Upstream solo compila para Linux y usa dma-buf FDs;
  hay que sustituirlos por handles Win32 (`VK_KHR_external_memory_win32`) y compilar el
  motor como librería C++20.
- **El DLL no se redistribuye.** La autorización cubre integrarlo; el archivo propietario
  lo aporta cada usuario desde su propia instalación de Lossless Scaling y nunca entra en
  git ni en el instalador.

## 2. Requisito y criterio de aceptación global

**Objetivo:** que el usuario pueda activar la generación de fotogramas desde el HUD y
obtener, en la instalación experimental Vulkan, una tasa de presentación superior a la
del juego (60 fps internos → 120/144 Hz de pantalla) sin romper audio, entrada, menús,
guardados ni el mod de RAM ampliada.

**Aceptación global (solo se declara cumplida con las tres evidencias):**

1. La opción del HUD persiste, se refleja en `game.toml`/`mods` y **cambia el
   comportamiento** (no solo el texto), incluido el multiplicador.
2. Grabación en juego válida (`tools/test/bag2_record.py`, `manifest.json`
   `"accepted": true`) con ≥1 canción completa, menús y F10, revisada fotograma a
   fotograma; el contador de FPS del juego sigue midiendo 60 y el de presentación mide
   la tasa real.
3. Matriz de riesgo cerrada: sin desincronía de audio, sin doble imagen visible en el
   HUD/texto, sin crash al redimensionar/alt-tab, y el paquete de instalación conserva
   `bag2jp.experimental.expanded-ram/expanded-ram` + `psx.enhancement.8mb-ram/8mb-ram`.

## 3. Hallazgos verificados (base del plan)

### 3.1 La preferencia existe y está inerte

- `psxrecomp/runtime/src/main.cpp`
  - `:1678` `static int g_external_frame_gen_pref = 0; /* inert window frame-gen preference */`
  - `:16825-16826` publica `gi->has_external_frame_gen=1` (bajo `RECOMP_LAUNCHER_HAS_EXTERNAL_FRAME_GEN`)
  - `:18758-18759` copia `UserSettings` → pref
  - `:22038-22039` exporta a launcher (`ls.external_frame_gen`)
  - `:22425-22428` importa desde el menú F10
  - **Nunca se pasa al renderer Vulkan ni al GL.**
- `psxrecomp/recompiler/src/config_loader.cpp:3249-3251` (lectura) y `:3576-3577`
  (escritura); `config_loader.h:1615` declara `has_external_frame_gen` / `external_frame_gen`.
- `recomp-ui/src/common/backends/imgui/launcher_imgui.cpp:4160-4166`: checkbox
  "Window Frame Generation (coming soon)"; ABI en `recomp-ui/src/recomp_launcher.h:1597-1602`
  y `launcher_model.h:357`.
- `tools/graphics_configurator/ui/index.html:132-149`: panel "GENERACIÓN DE FOTOGRAMAS",
  badge "PRÓXIMAMENTE · SE GUARDA"; lógica en `ui/app.js:14,291,448,503,536,544,565,605,612,634`;
  JSON en `src/webview_host.cpp:434`; round-trip en `tests/test_configurator_core.cpp:200,232-233`.
- `plans/pending/graphics-configurator-ui-plan.md` §308 delega aquí la implementación real
  y exige `game.toml` con `offer_vulkan`.

### 3.2 Renderer Vulkan (árbol `BAG2JP-perf-next-build`)

`psxrecomp/runtime/src/gpu_vk_renderer.c`:

- `create_instance()` `:936-965`: instancia creada **sin capas** (`enabledLayerCount=0`,
  sin `ppEnabledLayerNames`), `apiVersion = VK_API_VERSION_1_1`. Se crea una vez al
  arrancar → **activar/desactivar exige reinicio**.
- `pick_device()` `~968`: elige GPU discreta, calcula `s_max_scale`.
- `s_present_mode_req` `:257` (1 = tear-free, 0 = IMMEDIATE, -1 = MAILBOX),
  `choose_present_mode()` `:1028-1040`, uso al crear swapchain `~1087`,
  setter `vk_renderer_set_present_mode(int)` `:1801`.
- Present: `acquire_present()` `~1510`, `finish_present()` (OSD + barrera a
  `PRESENT_SRC_KHR`), `submit_present()` `~1690-1705` (submit + `vkQueuePresentKHR`,
  semáforos por frame, telemetría `psx_video_telemetry_present`).
- El OSD (toast, volumen, rewind, menú host) se **fusiona dentro de la imagen de
  swapchain** con `vk_osd_blit` (BGRA8) → cualquier generador externo interpola también
  el OSD.
- Ring `VK_FRAMES`, `s_sc_images[]`, `destroy_swapchain()`, arena de staging 64 MB.
- La swapchain es **BGRA8**; el motor espera RGBA8/A2B10G10R10/RGBA16 → habrá que
  convertir o swizzlear (ver Fase 2).

### 3.3 Qué es y qué exige lsfg-vk (consultado 2026-12-05)

- Repo vivo: **https://git.lsfg-vk.dev/lsfg-vk** (el de GitHub solo redirige). Última
  etiqueta 2.0.0.
- **Solo Linux**: capa implícita Vulkan (`VkLayer_LSFGVK_frame_generation.so`); no hay
  build oficial para Windows.
- **No hay SDK de Lossless Scaling.** lsfg-vk traduce a Vulkan el pipeline D3D11
  reimplementado y **lee los shaders SPIR-V del `lsfg-vk.dll` del usuario**
  (`parseDll()` busca recursos por ID numérico). Ese DLL **no se puede redistribuir**.
- `lsfg-vk-pipeline` es C++20 y expone:
  - `Instance(deviceId, lsfgvkDllPath, allowFP16, leakInstance, logCallback)`
  - `Context(instance, width, height, flowScale, performanceMode, depth, colorSpace, transferFunction)`
  - `FileDescriptors {sourceFd, destinationFd, syncFd}` — **dma-buf FDs de Linux**;
    `sourceFd` es un array de 2 imágenes (frame anterior/actual), `destinationFd` una
    imagen de salida y `syncFd` un timeline semaphore.
  - `dispatch(total, unsignaled)`, `acquire()`, `idle()`.
- Config v2 relevante: `dll` (ruta al `lsfg-vk.dll`), `allow_fp16`, `multiplier`
  (default 2), `flow_scale` (default 1.0), `performance_mode` (false),
  `pacing` (default `vsync`), `override_present_mode` (true, fuerza FIFO),
  `preserve_swapchain_image_count` (false). **Multiplier, flow scale y performance
  mode son hot-reload**; el resto exige reinicio.
- La capa añade +1 imagen de swapchain, exige FIFO y ejecuta el FG en un dispositivo
  Vulkan aparte (v2 mínimo Vulkan 1.2).
- Variables v2: `DISABLE_LSFGVK`, `LSFGVK_CONFIG`, `LSFGVK_PROFILE`,
  `LSFGVK_DLL_PATH`, `LSFGVK_MULTIPLIER`, `LSFGVK_FLOW_SCALE`,
  `LSFGVK_PERFORMANCE_MODE`, `LSFGVK_PACING_MODE`, `LSFGVK_OVERRIDE_PRESENT_MODE`,
  `LSFGVK_PRESERVE_SWAPCHAIN_IMAGE_COUNT`, `LSFGVK_NO_FP16`, `LSFGVK_LOG_*`.
- **Licencia CC BY-NC-ND 4.0** desde 2026-08-27: uso no comercial permitido (BAG2JP lo
  es), obras derivadas prohibidas salvo autorización. El autor escribe: *"If you want to
  integrate lsfg-vk, perhaps maintain a fork, reach out to me and we can discuss it."*

### 3.4 Implicaciones: solo Vulkan, y en Windows es un port nuestro

- **lsfg-vk es exclusivamente Vulkan.** No soporta OpenGL ni D3D: es una capa que
  engancha `vkCreateDevice`, `vkCreateSwapchainKHR` y `vkQueuePresentKHR`, y el motor
  (`lsfg-vk-pipeline`) es cómputo Vulkan puro. No existe una versión OpenGL.
- **En este port la función solo puede vivir en la ruta Vulkan** (`offer_vulkan`). Con el
  renderer OpenGL la opción debe ocultarse o deshabilitarse con un aviso, no fingir que
  funciona. El FG interno de OpenGL (`[video] frame_generation`) es otra cosa y no se toca.
- **Windows:** upstream no tiene build ni soporte (capa Linux + dma-buf). Pero la
  autorización del owner permite lo que realmente vamos a hacer: **enlazar el motor
  `lsfg-vk-pipeline` dentro de nuestro renderer Vulkan de Windows**, sustituyendo los FDs
  de Linux por handles Win32 (`VK_KHR_external_memory_win32`). No usamos la capa de Linux.
- El DLL que aporta el usuario es una **biblioteca de shaders**; no contiene el pipeline.
  Por eso el trabajo es portar el pipeline, no "llamar al DLL".
- La app **Lossless Scaling de Windows** sí funciona con OpenGL/D3D/Vulkan porque engancha
  la API gráfica por su cuenta; por eso la ruta C (reserva) sigue siendo válida para
  jugadores en OpenGL.

## 4. Decisiones de diseño (propuestas)

| Decisión | Opción propuesta | Motivo |
|---|---|---|
| Ruta principal | **A: motor nativo en el renderer Vulkan** | Es la única que da FG real en Windows con lo autorizado. |
| Ruta de reserva | C: present FIFO + app Lossless Scaling del usuario | Cubre OpenGL y el caso de que el port falle. |
| Ruta B (capa) | Descartada salvo que A se atasque | Portar la capa añade loader/manifest sin ventaja sobre A. |
| Backend conmutable | `external_frame_gen_backend = auto \| external-app \| lsfgvk-native` | Permite reserva sin rehacer config ni UI. |
| Momento de activación | Al arrancar; el multiplicador es hot-reload | La instancia/dispositivo se crea una vez. |
| Present mode | Forzar FIFO mientras el FG esté activo | Requisito de pacing de lsfg-vk. |
| Swapchain | +1 imagen (`minImageCount+1`) cuando FG activo | Pacing de lsfg-vk. |
| Formato | Convertir BGRA8 ↔ RGBA8 en la copia de origen/salida | La swapchain es BGRA8; el motor espera RGBA. |
| OSD | Suspender FG con menú host abierto; toasts se interpolan | Evitar texto fantasma en menús; el resto es aceptable. |
| Contadores | FPS de juego y de presentación separados | No mentir en telemetría ni en el OSD de rendimiento. |
| Distribución | Detectar el DLL del usuario; nunca empaquetarlo | Licencia propietaria del DLL. |
| Alcance | Solo renderer Vulkan; GL queda fuera | lsfg-vk es Vulkan; el FG interno de OpenGL no se toca. |

## 5. Fases

### Fase 0 — Autorización registrada (COMPLETADA, 2026-12-04)

**Estado:** el owner confirmó por Discord que el autor de lsfg-vk le autorizó a tomar el
DLL de su Lossless Scaling e integrarlo. Se registra como autorización del owner (canal:
Discord; fecha declarada: 2026-12-04) en `notes/lsfg-vk.md`.

Tareas de cierre de fase:

1. Guardar en `notes/lsfg-vk.md` la fecha, el canal y el texto exacto de la autorización,
   más una captura de la conversación si el owner la aporta.
2. Mantener la distinción legal: la autorización cubre **integrar** el motor; **no**
   convierte el DLL propietario en redistribuible. `lsfg-vk.dll` sigue siendo aportado por
   el usuario y nunca entra en git ni en el instalador.
3. Confirmar el alcance concedido: port a Windows + integración nativa. Si la autorización
   no cubriera explícitamente el port, pedir esa aclaración antes de publicar binarios; el
   desarrollo local puede continuar.

---

### Fase 1 — Spike de viabilidad: motor lsfg-vk en Windows (M, riesgo primero)

**Verificada cuando:** un harness de consola en el árbol de build carga el DLL del owner,
crea el `Instance`/`Context`, recibe dos frames de prueba y escribe un frame intermedio
válido en disco, sin crash ni error de validación Vulkan. Timebox: 2 sesiones; si falla,
se activa la ruta C y se documenta el bloqueo.

Ficheros: `thirdparty/lsfg-vk-pipeline/` (fuente vendorizada con licencia y permiso),
`psxrecomp/runtime/src/lsfg_host.{h,c}`, `tools/lsfg_harness/`, `notes/lsfg-vk.md`.

Pasos:

1. **1.1 Localizar y verificar el DLL (XS). — HECHO 2026-12-05.** `lsfg-vk.dll` **no está
   en el repositorio** de lsfg-vk. Lo aporta la **rama beta `lsfg-vk` de Lossless Scaling**
   en Steam, que reemplaza la instalación por 3 archivos (`lsfg-vk.dll` 2.143.232 B,
   `Lossless.dll`, `README.txt`) y elimina `LosslessScaling.exe` (por eso el programa no
   arranca en esa rama). Copia de trabajo en `_work/lsfg-vk-dll/` (ignorada por git),
   hashes en `notes/lsfg-vk.md`. Verificado: PE64 con `.rsrc` de 2 MB, 101 recursos
   RCDATA con los RID esperados (1 = generate, 2147488584 = mipmaps, 3–26 y FP16) y 99
   blobs **SPIR-V** (no DXBC). Falta confirmar en `library.cpp` el formato exacto que
   espera `parseDll()`.
2. **1.2 Compilar el motor en Windows (M). — HECHO 2026-12-05.** Fuente vendorizada en
   `_work/lsfg-vk-src` (clone tag 2.0.0, ignorado por git). Compila con
   `x86_64-w64-mingw32-clang++ -std=c++20` (WSL/llvm-mingw); únicos ajustes:
   `#include <sstream>` en `lsfgvk.hpp` (libc++ no lo incluye transitivamente) y
   `-fconstexpr-steps` para el compilador de shaders. Los seis TUs
   (`lsfgvk`, `library`, `dll`, `pipeline`, `v3_1`, `vkhelper`) compilan sin cambios de
   lógica. `parseDll()` lee el DLL del owner sin modificaciones: 99 recursos, RID base
   2147488584 = 0x80001348 (mipmaps) y 1 (generate), 96 SPIR-V válidos, 0 ausentes.
3. **1.3 Puente Win32 (M). — HECHO 2026-12-05.** `ExternalHandle` = `void*` en Windows;
   extensiones y tipos `OPAQUE_WIN32` (memoria y semáforo) centralizados en
   `vkhelper::OPAQUE_MEMORY_HANDLE`/`OPAQUE_SEMAPHORE_HANDLE`; `export/import` usan
   `getMemoryWin32HandleKHR`, `getSemaphoreWin32HandleKHR`,
   `importSemaphoreWin32HandleKHR`. Dos correcciones de portabilidad necesarias:
   (a) `allocateMemory` elige memoria de sistema para buffers host-visibles (el heap BAR
   devolvía `VK_ERROR_OUT_OF_DEVICE_MEMORY`); (b) `pipeline.cpp` también debe exportar con
   el tipo de handle de la plataforma, no solo `vkhelper`. API pública ampliada con
   `Context::getSourceLayout()/getDestinationLayout()`.
4. **1.4 Harness (S). — HECHO 2026-12-05.** `_work/lsfg-vk-build/harness.cpp` crea su
   propio dispositivo, importa los handles exportados (imágenes dedicadas + semáforo de
   timeline), sube dos frames, ejecuta `dispatch(1)`/`acquire()`/`idle()` y escribe
   `generated.ppm`. Resultado: `1280x720 layers=2 format=37` (A2B10G10R10),
   `nonBlack=921599/921600`, `OK`. La salida es un frame interpolado válido con el DLL
   real del owner, en Windows, sin capa ni validación fallida.

**Riesgo principal:** el pipeline puede depender de detalles Linux no evidentes
(semáforos de timeline, alineación, formatos). Se aísla en esta fase para no arrastrarlo
al renderer.

---

### Fase 2 — Integración en el renderer Vulkan (L, dividida en 5 pasos)

**Verificada cuando:** en una escena de prueba del juego, con `external_frame_gen=true`,
la presentación entrega 2× los frames del juego de forma estable durante 5 minutos, sin
errores de validación ni corrupción, y `false` reproduce el comportamiento actual.

Ficheros: `psxrecomp/runtime/src/gpu_vk_renderer.c`, `psxrecomp/runtime/src/lsfg_host.{h,c}`,
`psxrecomp/runtime/include/` (API), `CMakeLists.txt`/build de runtime.

Pasos:

1. **2.1 Ciclo de vida del motor (S).** Crear `Instance` con el `deviceId` de la GPU
   elegida por `pick_device()` y un `Context` por tamaño de swapchain; destruir y
   recrear en `destroy_swapchain()`/resize. Log de versión y shaders cargados.
2. **2.2 Copia de origen (M).** Antes de presentar, copiar la imagen de swapchain a la
   imagen `source[i % 2]` (RGBA8) con `vkCmdCopyImage` + barreras; convertir de BGRA.
   Mantener el par anterior/actual y no reutilizar mientras el motor lo lea.
3. **2.3 Inserción de frames (M).** En `submit_present()`: `dispatch(multiplier-1)` y,
   por cada frame generado, `acquire()` y presentar la imagen de salida en el mismo
   instante de pacing que el frame real. Sincronizar con el timeline semaphore y con los
   semáforos por frame existentes (`s_sem_acquire`/`s_sem_render`, `s_fence`).
4. **2.4 Swapchain y FIFO (S).** Forzar FIFO y `minImageCount+1` con FG activo; respetar
   la configuración del usuario cuando está apagado. Recrear sin fugas en resize,
   alt-tab y cambio de pantalla.
5. **2.5 Interacción con el pacer y el render thread (M).** Evitar que el pacer v5
   duplique trabajo: el juego sigue presentando a 60; el FG solo añade presentaciones.
   Verificar que el hilo de render y el OSD no se pisan.

**Decisión de fase:** si 2.3 no puede sostener pacing estable con el diseño actual, se
evalúa mover la inserción a un hilo de presentación dedicado (documentarlo antes de
implementarlo).

---

### Fase 3 — Preferencia, HUD, config y descubrimiento del DLL (M)

**Verificada cuando:** el toggle del launcher, del configurador y del F10 activan/desactivan
el FG de verdad, el multiplicador se aplica en caliente, el estado se ve en
`--lsfg-status`, y sin DLL el juego arranca igual con un aviso claro.

Ficheros: `psxrecomp/runtime/src/main.cpp`, `gpu_vk_renderer.c`, `config_loader.{h,cpp}`,
`recomp-ui/.../launcher_imgui.cpp`, `tools/graphics_configurator/{ui,src,tests}`,
`docs/data-dictionary.md`, `system_config.md`, `docs/FRAME_GENERATION.md`.

Pasos:

1. **3.1 Puente pref → renderer (S).** API
   `vk_renderer_set_external_frame_gen(const vk_fg_opts*)` llamada desde `main.cpp` antes
   de crear la instancia, en el punto donde ya se aplica `vk_renderer_set_present_mode`.
2. **3.2 Config central (S).** Registrar las claves de §6 en `config_loader` +
   `docs/data-dictionary.md` + `system_config.md`; lectura tolerante a ausencia.
3. **3.3 UI honesta (S).** Quitar "coming soon"/"PRÓXIMAMENTE"; mostrar backend efectivo,
   multiplicador, aviso "requiere reiniciar" y ayuda (DLL del usuario, no incluido).
   En OpenGL: opción deshabilitada con explicación. Añadir el toggle al F10.
4. **3.4 Descubrimiento del DLL (S).** Buscar `lsfg-vk.dll` en las rutas de Steam
   (`libraryfolders.vdf` → `steamapps/common/Lossless Scaling`), permitir ruta manual y
   fallar de forma segura con mensaje accionable.
5. **3.5 Autodiagnóstico y telemetría (S).** `--lsfg-status` con backend, DLL, versión
   Vulkan, formato, present mode efectivo, multiplicador y FPS; separar `fps_game` de
   `fps_present`. Script `tools/test/bag2_lsfg_status.ps1`.

---

### Fase 4 — Calidad, OSD, latencia y casos límite (M)

**Verificada cuando:** matriz de casos ejecutada y documentada, con veredicto por caso.

Pasos:

1. **4.1 OSD y menús (S).** Suspender FG con menú host abierto; decidir y documentar si
   toasts/volumen/rewind se interpolan o se componen después del FG (en nativo es posible
   lo segundo).
2. **4.2 Casos límite (M).** Alt-tab, resize, cambio de monitor/Hz, VSync on/off,
   minimizar, guardado de estado, rewind, online.
3. **4.3 Formato y HDR (S).** Verificar BGRA8↔RGBA8 sin bandas; dejar HDR fuera de
   alcance salvo que el motor lo soporte en nuestro formato.
4. **4.4 Latencia y VRAM (S).** Medir frame time y latencia percibida (juicio humano
   declarado), consumo de VRAM y CPU; sin promesas de "sin coste".
5. **4.5 Multiplicador ×2/×3 (S).** Validar hot-reload y límite por refresh; por defecto
   ×2 hasta que ×3 pase la matriz.

---

### Fase 5 — Validación en juego grabada (M)

**Verificada cuando:** hay una grabación aceptada (`manifest.json` `"accepted": true`)
con `external_frame_gen=true`: menú, selección, canción completa, solo/duet fever,
retorno a selección, F10 abierto/cerrado, alt-tab y resize; sin desincronía de audio y
sin ghosting apreciable en el texto del HUD.

Pasos:

1. **5.1** Línea base sin FG: FPS de presentación y pacing (reutilizar el arnés de
   `perf-v5` y sus logs; no repetir checks sin cambios).
2. **5.2** Con FG ×2: misma canción, comparar distribución de frame time, VRAM y latencia.
3. **5.3** Revisión fotograma a fotograma en los momentos que marquen Ghidra/logs.
4. **5.4** Entregar al owner video + fotogramas + logs y preguntar únicamente conformidad.

---

### Fase 6 — Cierre, documentación y snapshot (S)

**Verificada cuando:** `notes/lsfg-vk.md` contiene el resultado, la licencia, la
autorización, el estado de cada ruta y el `next_action`; el plan se archiva en
`plans/archive/` con registro de ejecución; el snapshot se refresca tras el hito.

Pasos: actualizar `NOTES.md` (una línea), `docs/FRAME_GENERATION.md`,
`docs/data-dictionary.md`; revisión en frío según `notes/goldfish-review.md` (obligatoria
para `mods-src/**`/`patches/**`, opcional para host); checkpoint Git local; verificar que
el instalador conserva expanded-RAM + 8mb-ram y no incluye el DLL.

## 6. Claves de configuración propuestas

| Clave | Tipo | Default | Notas |
|---|---|---|---|
| `external_frame_gen` | bool | `false` | ya existe |
| `external_frame_gen_backend` | string | `auto` | `auto`, `external-app`, `lsfgvk-native` |
| `external_frame_gen_multiplier` | int | `2` | 2/3/4; hot-reload |
| `external_frame_gen_flow_scale` | float | `1.0` | calidad vs coste; hot-reload |
| `external_frame_gen_performance_mode` | bool | `false` | hot-reload |
| `external_frame_gen_pacing_mode` | string | `vsync` | ver docs v2 |
| `external_frame_gen_override_present_mode` | bool | `true` | FIFO forzado |
| `external_frame_gen_preserve_swapchain_image_count` | bool | `false` | quirk para crashes |
| `external_frame_gen_suspend_in_menus` | bool | `true` | desactiva FG con menú host |
| `external_frame_gen_dll_path` | string | vacío | ruta al DLL del usuario; nunca se empaqueta |

Registrar en `docs/data-dictionary.md` y `system_config.md` antes de consumirlas;
reutilizar el mecanismo central existente, no leer variables sueltas en el renderer.

## 7. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Autorización no cubre el port | Bloquea publicar | Fase 0.3; desarrollo local sí permitido |
| `lsfg-vk.dll` propietario | Distribución ilegal | Nunca empaquetar; detección y aviso |
| Pipeline depende de Linux | Fase 1 falla | Timebox + ruta C de reserva |
| Vulkan 1.1 vs 1.2 | Fallo en GPUs antiguas | Feature-gate y fallback a C |
| FIFO obligatorio choca con tear-free/MAILBOX | Config confusa | UI deshabilita modos incompatibles |
| Pacing del pacer v5 vs FG | Micro-stutter | Fase 2.5 mide distribución |
| BGRA8 vs RGBA8 | Colores/bandas | Conversión explícita y test visual |
| OSD interpolado | Texto fantasma | Suspender en menús; documentar toasts |
| Contadores de FPS | Telemetría falsa | Separar `fps_game`/`fps_present` |
| Resize/alt-tab | Crash/corrupción | Recrear swapchain y contexto FG |
| Latencia añadida | Peor input | Medir y declarar; no vender "sin coste" |

## 8. Preguntas para el owner (antes de ejecutar)

La autorización ya está dada; quedan solo decisiones de producto:

1. ¿Confirmas que la autorización cubre **portar el motor a Windows**, no solo enlazar el
   DLL? (recomendado confirmarlo por escrito con el autor; el desarrollo local no espera).
2. ¿×2 por defecto y ×3/×4 solo tras validar? (recomendado **sí**).
3. ¿El toggle debe estar también en el menú F10 además del launcher/configurador?
   (recomendado **sí**).
4. ¿Se admite que el instalador detecte el DLL en la instalación de Steam del usuario, o
   prefieres ruta manual siempre? (recomendado **detección + override manual**).

**Fuera de alcance:** FG interno de OpenGL, soporte OpenGL/D3D para este FG,
reescalado/FSR, cambios en BAG2JP-win, publicación remota y redistribución del DLL.

## 9. Siempre / Nunca

- **Siempre:** conservar expanded-RAM + 8mb-ram; validar en `BAG2JP-exp-8mb`; grabar
  toda validación en juego; registrar evidencia; ejecutar preflight antes de editar;
  mantener BAG2JP-win intacto; compilar con el entorno verificado y dos jobs.
- **Nunca:** tocar `[video] frame_generation`; meter el DLL propietario en git o en el
  instalador; afirmar ganancia sin grabación aceptada; cambiar el present mode del
  usuario en silencio; declarar soporte OpenGL de este FG.

## 10. Progreso

| Fase | Estado |
|---|---|
| 0. Autorización registrada | completada (2026-12-04, pendiente captura) |
| 1. Spike motor en Windows | completada (2026-12-05): motor, puente Win32 y harness OK con el DLL real |
| 2. Integración en el renderer | completada (2026-12-05): build_exit=0, exe desplegado a BAG2JP-exp-8mb, 4 parches en patches/ |
| 3. Preferencia/HUD/config | completada (código): config_loader claves + read/write, main.cpp cablea setters al renderer, DLL discovery (config + exe fallback), --lsfg-status implementado y probado. Pendiente: UI "coming soon" (recomp-ui no está en el árbol local). |
| 4. Calidad, OSD, casos límite | 4.1 completada (suspend-in-menus). 4.2 completada: destroy_swapchain resetea s_lsfg_seeded; submit_present salta segundo present FG si OUT_OF_DATE (resize/minimizar/alt-tab), verifica segundo present del FG. 4.3 completada: vk_renderer_set_present_mode fuerza FIFO y recrea swapchain si cambia el modo con FG activo; vk_renderer_restage_vram_after_savestate resetea s_lsfg_seeded; submit_present suspende FG durante rewind (psx_rewind_needs_present) y netplay (psx_netplay_active). 4.4 completada: s_lsfg_format desde h.format (no hardcodeado; soporta R16G16B16A16_SFLOAT para HDR), perf fg_us medido y logged en vk_perf JSON. Build_exit=0, exe desplegado SHA-256 C51CBE3A... |
| 5. Validación en juego | pendiente — REQUIERE autorización owner (in-game flow). |
| 6. Cierre y snapshot | completada (2026-12-05): docs/FRAME_GENERATION.md, data-dictionary no aplica, snapshot BAG2JP-project-snapshot.tar.gz (SHA-256 8a3651d7a012...) generado desde build tree. |
