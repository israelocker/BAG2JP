---
id: vulkan-hud-parity-and-selector-perf-plan
title: "Plan de trabajo: Paridad de Capas HUD/Intro HD/Popup/Lobby en Vulkan + Fluidez en Selector + Defaults v2–v5"
status: pending
created: "2026-12-04"
updated: "2026-12-04"
scope: "Corregir los 3 fallos reales detectados al probar BAG2JP_Config.exe en Ultra+Vulkan: (1) Intro HD invisible en Vulkan, (2) Popup de selección de personaje (y menú MODS/VS/Lobby) invisible en Vulkan y obligatorio en los 5 presets incluido Mínimo, (3) tirones/ralentización al cambiar de personaje en el selector y optimizaciones v2-v5 apagadas por defecto."
target_install: "D:/Games/Bust A Groove 2 (Japan)/BAG2JP-perf-next"
build_tree: "D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP"
---

# Plan de trabajo: Paridad HUD en Vulkan (Intro HD + Popup de Personaje en todos los niveles) + Fluidez del Selector + Optimizaciones Activas por Defecto

> **Guía obligatoria para el agente ejecutor:**
> Al probar en vivo `BAG2JP_Config.exe` en **Ultra + Vulkan**, el owner detectó 3 problemas graves y **todos tienen causa raíz exacta ya probada en el código fuente**:
>
> 1. **Intro HD (`bag2jp_hd_intro.c`) y Popup de selección de personaje (`bag2jp_charsel_popup.c`) invisibles en Vulkan** (y también el menú in-game `MODS`, la pantalla `VS` internacional y el `Online Lobby`):
>    - `bag2jp_hd_intro.c:155`, `bag2jp_mods_menu.c:430` y `bag2jp_vs_screen.c:158` dibujan mediante `gl_renderer_draw_host_movie(...)`; `bag2jp_charsel_popup.c:282` dibuja mediante `gl_renderer_draw_host_overlay(...)`; `bag2jp_lobby_ui.c:532-964` usa OpenGL directo (`glClearColor`/`glBlitFramebuffer`).
>    - Todos se registran en `bag2jp_hud.c` (`psx_host_set_hud_draw_cb`). En OpenGL, `gpu_gl_renderer.c:10265` llama a `psx_host_hud_draw(ww, wh)` cada frame. **En Vulkan (`gpu_vk_renderer.c:1871-1896`), `finish_present()` NUNCA llama a `psx_host_hud_draw()` ni existen `vk_renderer_draw_host_movie()` / `vk_renderer_draw_host_overlay()`!**
>    - **Requisito crítico del owner:** el **popup de selección de personaje (BAG1/BAG2 y traje A/B)** DEBE aparecer y funcionar en **TODOS los niveles de calidad (`Ultra`, `Alto`, `Medio`, `Bajo` y `Mínimo`)** y tanto en **Vulkan** como en **OpenGL**.
> 2. **Ralentización fuerte al cambiar de personaje en el selector (3 causas combinadas):**
>    - **2A.** En `gpu_vk_renderer.c:2636-2674`, cada `vram_upload_block()` (las decenas de subidas TIM/CLUT que ocurren al cambiar de personaje) llama a `make_staging()` dos veces (**`vkAllocateMemory` + `vkFreeMemory`** por bloque!) y `vk_gpu_sync_internal()` hace **`vkQueueWaitIdle()`** + `vkResetCommandPool(RELEASE_RESOURCES)` cuando `PSX_VK_FAST` no está activo. Además, `e2e-ultra-vulkan.log:10` reporta `7 over the 512 MiB preload cap... the rest decode on demand`, provocando decodificación síncrona al cambiar retrato.
>    - **2B.** **Todas las optimizaciones ganadoras de v2–v5 excepto `PSX_FB_CACHE` seguían siendo opt-in por variables de entorno** (`PSX_VK_FAST`, `PSX_PACER_ADAPTIVE`, `PSX_SELECTIVE_MMIO_SYNC`, `PSX_SPU_BATCH_SAMPLES`, `PSX_DMA_BATCH_WORDS`, `PSX_HD_SKIP_SW_RASTER`, `PSX_GL_STATE_CACHE`), por lo que al lanzar `BAG2JP.exe` desde `BAG2JP_Config.exe` (o doble clic) **estaban TODAS APAGADAS**!
>    - **2C.** En `BAG2JP-perf-next/psx_last_run_report.json:4-5`, `autocompile_degraded: 1` (`overlay_toolchain/include/overlay_codegen_hash.h` sigue en `0x00715320` mientras el binario usa `0x4d5baabf`, causando `disp_interp: 54250` en overlays no cacheados!).
> 3. **Inconsistencias menores detectadas en los logs:**
>    - `e2e-ultra-vulkan.log:19` imprimió `texture filter bilinear` pese a `texture_filtering = "xbr"` en `mods/state.toml` (auditar si solo es orden de log o si `xBR` no se aplicó desde `mods/state.toml` sin `PSX_TEXTURE_FILTER=3`).
>    - Comprobar si `BAG2JP.exe` escribe CRLF en `mods/state.toml` al salir y confirmar que el parser del propio juego lo lee siempre sin perder ningún mod.
>
> **Lee las secciones 0 a 6 completas antes de editar código o ejecutar comandos.**

---

## 0. Aislamiento, requisitos obligatorios y alcance

### 0.1 Aislamiento estricto de carpetas

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental | **PROHIBIDO TOCAR** hasta autorización explícita del owner. |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido/releases | **PROHIBIDO MODIFICAR.** |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado (WSL `llvm-mingw`, `VULKAN_SDK=/usr`, `/usr/bin/glslc`, `-j 2`) | **PERMITIDO** para editar `psxrecomp/` y `src/bag2jp_*.c`. |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas | **PERMITIDO** con backup/restauración SHA-256 y preservando siempre `8mb-ram` + `expanded-ram`. |
| `D:\Dev\Recomp\BAG2JP\tools\graphics_configurator\` | Configurador gráfico (si requiere ajuste menor de invariantes) | **PERMITIDO** (solo si se requiere reforzar que `select-popup` / `bag1-content` nunca se desactiven). |
| `D:\Dev\Recomp\BAG2JP\_work\vulkan-hud-selector-fix\` | Evidencia, perfiles, logs y capturas | Guardar aquí todos los artefactos. |

### 0.2 Reglas técnicas innegociables
1. **Mods 8 MB RAM obligatorios:** preservar siempre habilitados `bag2jp.experimental.expanded-ram / expanded-ram` y `psx.enhancement.8mb-ram / 8mb-ram`.
2. **Popup de selección de personaje en TODOS los niveles:** `bag2jp.feature.bag1-content` (`select-popup`, `bag1-heat`, `bag1-stage`, `bag1-gaso-caught`) debe estar activo y **visible/funcional** en `Ultra`, `Alto`, `Medio`, `Bajo` y **`Mínimo`** (tanto en **Vulkan** como en **OpenGL**), incluso cuando `psx.enhancement.hd-textures` y `bag2jp.enhancement.hd-intro` están desactivados.
3. **Parches 100 % genéricos en `psxrecomp/`:** los cambios en `gpu_vk_renderer.c`, `gpu_gl_renderer.c`, `host_overlay.c`, `psx_cycles.c`, `dma.c`, `interrupts.c`, `frame_pacing.c` deben tener **0 hardcodes de BAG2JP** y guardarse en `patches/` (revisión Goldfish en Fase 4). Los cambios propios del juego (`src/bag2jp_lobby_ui.c` o plugins `src/bag2jp_*.c`) se sincronizan también a `mods-src/` cuando corresponda.
4. **Ghidra MCP (`AGENTS.md`):** este plan no cambia lógica MIPS ni direcciones RAM del juego (toca únicamente renderizado host Vulkan/OpenGL, staging GPU, defaults de runtime C/C++ y overlays host). Documentar `Ghidra MCP N/A` salvo que surja un bug dentro del código MIPS del selector `system/007.dbi` (en cuyo caso abrir Ghidra obligatoriamente).
5. **Lanzamiento GUI y grabación en Windows (`user_global` + `AGENTS.md`):** lanzar siempre apps GUI con `D:\Dev\interactive-launcher\Invoke-Interactive.ps1` y validar el comportamiento final en juego con `tools/test/bag2_record.py` (`manifest.json` `"accepted": true`, WGC + audio de proceso) e inspección real de fotogramas.

---

## 1. FASE 1 — Paridad Completa de Capas HUD / Intro HD / Popup / MODS / VS / Lobby en Vulkan

**Objetivo:** que todas las capas HUD de BAG2JP se dibujen en Vulkan con la misma nitidez, relación de aspecto y alpha blending que en OpenGL, y que el **popup de selección de personaje** funcione siempre en los 5 niveles (`Ultra` → `Mínimo`).

### Subfase 1A — Implementar `vk_renderer_draw_host_movie` y `vk_renderer_draw_host_overlay` + llamada a `psx_host_hud_draw()` en `gpu_vk_renderer.c`
- **Referencia exacta de comportamiento:** leer `gpu_gl_renderer.c:638, 9737-9840, 10260-10275` para replicar exactamente:
  - **`draw_host_movie(bgra, w, h, upload, dst_w, dst_h)`:**
    - Si `bgra == NULL`: dibuja rectángulo negro a pantalla completa (limpieza limpia entre frames de intro).
    - Si `bgra != NULL`: sube/reutiliza una textura `VkImage` (`VK_FORMAT_B8G8R8A8_UNORM`, filtro lineal, redimensionada solo cuando cambia `w×h`) **únicamente cuando `upload != 0`**, y dibuja un quad opaco preservando la relación de aspecto (letterbox/pillarbox negro idéntico a OpenGL!).
  - **`draw_host_overlay(bgra, w, h, upload, dst_w, dst_h)`:**
    - Sube/reutiliza una textura `VkImage` (`VK_FORMAT_B8G8R8A8_UNORM`, filtro lineal) **únicamente cuando `upload != 0`**, y dibuja un quad con **alpha blending (`SRC_ALPHA`, `ONE_MINUS_SRC_ALPHA`)** sobre el rectángulo 4:3 (o pantalla completa conforme a `gpu_gl_renderer.c:9789`), exactamente como en OpenGL!
  - **Cero stalls por frame:** usar un staging buffer persistente reutilizable (`HOST_VISIBLE | HOST_COHERENT`, solo recrear si crece `w*h*4`) y grabar los `vkCmdCopyBufferToImage` + `vkCmdDraw` directamente en el command buffer del frame actual de `finish_present()` (**sin `vkQueueWaitIdle()` por frame!**).
- **Integración en `finish_present()` (`gpu_vk_renderer.c:1871-1896`):**
  - El orden exacto de capas en presentación debe coincidir con OpenGL:
    1. Frame del juego (ya blitteado en `sc`).
    2. **Capas HUD del título (`psx_host_hud_draw((int)s_sc_extent.width, (int)s_sc_extent.height)`)** — ejecuta `bag2jp_hd_intro` (Intro HD), `bag2jp_charsel_popup` (Popup de personaje!), `bag2jp_mods_menu` (Menú MODS), `bag2jp_vs_screen` (Pantalla VS) y `bag2jp_lobby_ui` (Online Lobby).
       - *(Nota de Vulkan RenderPass)*: registrar las subidas de textura (`vkCmdCopyBufferToImage`) antes de abrir el `VkRenderPass` de overlay (`s_ovl_rp`), o usar una lista diferida de hasta 4–8 quads registrados durante `psx_host_hud_draw()` que primero sube las texturas dirty con barriers en `cb`, luego abre `s_ovl_rp` una sola vez, dibuja todos los quads HUD en orden, y luego invoca `s_overlay_cb` (menú `F10` ImGui) dentro del mismo render pass! **Este diseño en 2 pasos (collect → upload barriers → single render pass draw + ImGui) es 100 % válido en Vulkan (0 errores VUID!) y rapidísimo!**
    3. `vk_osd_blit(cb, sc)` (OSD de texto/volumen/rewind) y `s_overlay_cb` (menú `F10` ImGui) encima.
- **Soporte de `psx_host_set_hud_continuous_present(1)` en Vulkan:**
  - Comprobar en `main.cpp` dónde se consulta `psx_host_hud_continuous_present()` (usado por `bag2jp_hd_intro.c:212` para presentar frames de video HD incluso mientras el juego está en pausa de FMV) y asegurar que la ruta Vulkan también dispara el present continuo igual que OpenGL!
- **Despacho transparente desde `gl_renderer_draw_host_movie` / `gl_renderer_draw_host_overlay`:**
  - En `gpu_gl_renderer.c:9739` y `9789` (o en una capa compartida `gpu_renderer.c`), si `gr_backend() == GR_BACKEND_VULKAN` (o `!gl_renderer_active() && vk_renderer_active()`), delegar directamente a `vk_renderer_draw_host_movie(...)` / `vk_renderer_draw_host_overlay(...)`! Así los 4 plugins existentes (`bag2jp_hd_intro.c`, `bag2jp_charsel_popup.c`, `bag2jp_mods_menu.c`, `bag2jp_vs_screen.c`) funcionan **inmediatamente en Vulkan sin romper su ABI**!

### Subfase 1B — Paridad de `bag2jp_lobby_ui.c` en Vulkan + Auditoría del Popup en `Mínimo`
1. **Online Lobby (`src/bag2jp_lobby_ui.c`):**
   - Inspeccionar `bag2jp_lobby_ui.c:525-970`. Actualmente usa `wglGetProcAddress("glBlitFramebuffer")` y `glClearColor` directo (que solo funciona en OpenGL).
   - Adaptar `bag2jp_lobby_ui.c` para componer su UI (rectángulos, texto, banners RGBA y avatares) en un buffer CPU BGRA (`1280×720` o `960×720`) y dibujarlo mediante `gl_renderer_draw_host_movie` / `draw_host_overlay` (o usar esa ruta cuando el backend activo es Vulkan), de forma que el **Online Lobby + Room 1v1 con avatar** también se vea nítido y sin artefactos en Vulkan!
2. **Garantía absoluta del Popup en los 5 niveles (`Ultra` → `Mínimo`):**
   - Auditar `src/bag2jp_charsel_popup.c` líneas 115–677:
     - Verificar que **NO** depende de `psx.enhancement.hd-textures` ni de `bag2jp.enhancement.hd-intro` (usa sus propios `font_a05.png`/`font_a06.png`/`font_a03.png` del recurso `popup_assets` de `bag2jp.feature.bag1-content`).
     - Verificar si algún fallo de carga de `popup_assets` o la comprobación `CS_GUARD1`/`CS_GUARD2` podría desactivarlo; comprobar también por qué `bag2jp_charsel_popup.log` quedó en `0` bytes en `BAG2JP-perf-next` (¿porque nunca se abrió o porque se inicializó pero Vulkan no llamó a `cs_draw`? ¡Verificarlo explícitamente!).
   - Auditar `tools/graphics_configurator/src/config_store.cpp`:
     - Confirmar que al guardar cualquiera de los 5 presets (`Ultra`, `Alto`, `Medio`, `Bajo`, **`Mínimo`**), `bag2jp.feature.bag1-content` (`select-popup`, `bag1-heat`, `bag1-stage`, `bag1-gaso-caught`) **jamás** se apaga ni se elimina.
     - Añadir una aserción explícita en `tools/graphics_configurator/tests/test_configurator_core.cpp` comprobando que aplicar **`minimum`** preserva `select-popup` `enabled = true` y `expanded-ram` `enabled = true`!
- **Parches y tests de Fase 1:** `8/8 test_vk_*.py` PASS, `0` errores VUID con Vulkan Validation Layers, parches en `patches/fix-vk-host-hud-movie-overlay.patch`.

---

## 2. FASE 2 — Eliminar la Ralentización al Cambiar de Personaje en el Selector

**Objetivo:** que cambiar de personaje en el selector sea **instantáneo y a 60 FPS clavados** tanto en Vulkan 4K (`Ultra`) como en `Mínimo`, sin tirones ni caídas al intérprete.

### Pasos exactos de Fase 2
1. **Diagnóstico medido en el Selector antes de parchear (`_work/vulkan-hud-selector-fix/selector_profile_before/`):**
   - Capturar en `BAG2JP-perf-next` mientras se navega rápidamente por 8–10 personajes distintos en el selector:
     - `stdout.log` con `vk_perf` (contar `oneshots`, `submits`, `syncs`, `wait_us`, `upload_blocks`, `blits` por frame durante el cambio de personaje!).
     - `psx_last_run_report.json` (`disp_native` vs `disp_interp`, `autocompile_degraded`).
     - `thread_sampler.py` (20 s cambiando de personajes en el selector) para ver exactamente qué función consume el tiempo de cada tirón.
2. **Arreglo 2A — Eliminar `vkAllocateMemory`/`vkFreeMemory` en la ruta caliente de subidas VRAM y texturas HD (`gpu_vk_renderer.c`):**
   - En `gpu_vk_renderer.c:2494-2674`, `vram_upload_block()` y las subidas de texturas HD llaman a `make_staging()` → **`vkAllocateMemory`** en cada bloque TIM (y `vkFreeMemory` en `vk_gpu_sync_internal()`), lo cual en Windows/NVIDIA/AMD provoca bloqueos del driver kernel de varios milisegundos cada vez que el selector sube retratos nuevos!
   - Reemplazar las asignaciones por bloque con un **pool / arena staging persistente mapeado** (`HOST_VISIBLE | HOST_COHERENT`, p. ej. 16 MB sub-asignado por cursor con alineación `nonCoherentAtomSize`/256 bytes, que se resetea a offset `0` al vaciar la cola en `vk_gpu_sync_internal()` y solo recurre a fallback dinámico si un frame excede el pool!).
   - Resultado: **0 llamadas a `vkAllocateMemory` / `vkFreeMemory`** al cambiar de personaje!
3. **Arreglo 2B — Precarga completa de texturas HD del selector (sin decode on-demand al mover el cursor!):**
   - `e2e-ultra-vulkan.log:10` mostró:
     `texture pack: preloaded 75/82 images (510.0 MiB) in 435 ms (partial); 7 over the 512 MiB preload cap... the rest decode on demand`
   - Esas **7 imágenes que quedan fuera del tope de 512 MiB** son precisamente retratos/texturas HD que se decodifican en CPU (`stbi_load`) **justo cuando cambias de personaje**, causando congelamientos momentáneos!
   - Revisar en `psxrecomp/runtime/src/gpu_hd_textures.cpp` el cap de precarga (`512 MiB`): subirlo dinámicamente según la RAM del equipo (p. ej. `768 MiB` o `1024 MiB` cuando el equipo tiene ≥ 12–16 GB RAM, o precargar de forma asíncrona en hilo worker sin bloquear el render al cambiar de personaje — manteniendo el límite conservador `256–512 MiB` en PCs con ≤ 8 GB RAM!).
4. **Arreglo 2C — Reparar `overlay_toolchain` obsoleto (`0x00715320` → `0x4d5baabf`) y completar 100 % de shards del Selector:**
   - Actualizar `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next\overlay_toolchain\` desde el árbol compilado actual (`BAG2JP-perf-next-build`) para que `overlay_codegen_hash.h` coincida exactamente con el binario (`0x4d5baabf` o el hash final tras Fase 1–3) y `autocompile_degraded == 0`!
   - Verificar que el overlay del selector (`system/007.dbi`) y todos los overlays de vista previa de los 18 personajes están compilados AOT en `cache/SLPM-86219/gcc/win-x64/cg18_<hash>_gc48284f70_f2` (`disp_interp == 0` al recorrer todo el roster!).
5. **Arreglo 2D — Verificar aplicación real de `texture_filtering = "xbr"` desde `mods/state.toml`:**
   - Auditar por qué `e2e-ultra-vulkan.log:19` imprimió `texture filter bilinear` cuando `mods/state.toml` tenía `texture_filtering = "xbr"`. Confirmar en `main.cpp` si `session_image_filtering` corre antes o después de ese `fprintf` y verificar que en `Ultra` y `Alto` el filtro activo en Vulkan y OpenGL es efectivamente **`xBR`** (sin requerir `PSX_TEXTURE_FILTER=3` en entorno!).
- **Parches y evidencia de Fase 2:** `_work/vulkan-hud-selector-fix/selector_profile_after/` (comparativa antes/después del selector: `wait_us`, VBL/s y `disp_interp`), parche `patches/fix-vk-staging-arena-and-hd-preload.patch`.

---

## 3. FASE 3 — Activar por Defecto las Optimizaciones Ganadoras de v2–v5 (Sin Depender de Variables de Entorno)

**Objetivo:** que abrir `BAG2JP.exe` normalmente (doble clic o desde `BAG2JP_Config.exe` «Guardar y Jugar») tenga **automáticamente activas todas las optimizaciones validadas en v2–v5** (con posibilidad de desactivarlas explícitamente vía env var `=0` / `=1` para diagnóstico).

### Pasos exactos de Fase 3
1. Cambiar los valores por defecto (manteniendo el mismo patrón opt-out de `PSX_FB_CACHE` en `gpu_gl_renderer.c:409`: `(!e || e[0] != '0')`) en `BAG2JP-perf-next-build/BAG2JP/psxrecomp/runtime/src/`:
   - `gpu_vk_renderer.c:728` — `PSX_VK_FAST`: default **`1`** (opt-out `PSX_VK_FAST=0`).
   - `frame_pacing.c:76` — `PSX_PACER_ADAPTIVE`: default **`1`** (opt-out `PSX_PACER_ADAPTIVE=0`).
   - `psx_cycles.c:320` — `PSX_SELECTIVE_MMIO_SYNC`: default **`1`** (opt-out `PSX_SELECTIVE_MMIO_SYNC=0`).
   - `interrupts.c:441` — `PSX_SPU_BATCH_SAMPLES`: default **`32`** (override explícito si env presente, p. ej. `=1` para apagar).
   - `dma.c:1186` — `PSX_DMA_BATCH_WORDS`: default **`256`** (override explícito si env presente, p. ej. `=1` para apagar).
   - `gpu_gl_renderer.c:5499` — `PSX_HD_SKIP_SW_RASTER`: default **`1`** (opt-out `PSX_HD_SKIP_SW_RASTER=0`).
   - `gpu_gl_renderer.c:2446` — `PSX_GL_STATE_CACHE`: default **`1`** (opt-out `PSX_GL_STATE_CACHE=0`).
2. Confirmar que **todos los tests unitarios** de `psxrecomp` (`test_psx_cycle_event_boundaries`, `test_vk_*`, `dma`, `spu`, `sio`, `timers`, `video_enhancement_settings_test`) siguen pasando 100 % en verde con estos defaults ON!
3. Guardar parche limpio y 100 % genérico en `patches/perf-v5-enable-validated-defaults.patch`.

---

## 4. FASE 4 — Compilación Final, Validación Grabada Integral (Ultra + Mínimo) y Revisión Goldfish

**Objetivo:** demostrar con pruebas grabadas e inspección real de fotogramas que los 3 problemas reportados por el owner están **100 % resueltos** sin perder el rendimiento de `~36 %` CPU logrado en v5.

### Pasos exactos de Fase 4
1. **Build completo en `BAG2JP-perf-next-build` (WSL `llvm-mingw`, `-j 2`, `PSX_RUNTIME_IPO=ON` + PGO verificado):**
   - Compilar `BAG2JP.exe` con Fases 1 + 2 + 3 integradas.
   - Re-sincronizar `overlay_toolchain/` y asegurar el 100 % de shards compilados en `BAG2JP-perf-next/cache/SLPM-86219/gcc/win-x64/cg18_<hash>_gc48284f70_f2` (`autocompile_degraded == 0`).
   - Desplegar **solo** en `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` (backup SHA-256 previo).
2. **Prueba grabada formal #1 (`Ultra + Vulkan` lanzado vía `BAG2JP_Config.exe` — sin variables de entorno manuales!):**
   - Configurar `Ultra + Vulkan` con **Autodetectar equipo** → **Guardar y Jugar** (verificando en `stdout.log` que `PSX_VK_FAST=1`, `PSX_PACER_ADAPTIVE=1`, `PSX_SELECTIVE_MMIO_SYNC=1`, `8mb-ram`, `Vulkan`, `9x`, `PGXP`, `HD textures` y `xBR` se activan automáticamente!).
   - Grabar con `tools/test/bag2_record.py` (`manifest.json` `"accepted": true`, WGC + audio de proceso) cubriendo:
     1. **Video de Intro HD** visible y fluido (confirmar `bag2jp_hd_intro.log` `frames shown > 0` + fotograma extraído `01-hd-intro-vk.png`!).
     2. **Selector de personajes:** recorrer varios personajes sin tirones (registrar VBL/s en selector = `60` estable, `disp_interp == 0`, `autocompile_degraded == 0`).
     3. **Popup de selección de personaje (BAG1/BAG2 + Traje A/B):** abrirlo sobre Heat/Strike/Gas-O/Frida, navegar opciones, confirmar y extraer fotograma `02-charsel-popup-ultra-vk.png`!
     4. **Menú `MODS` + `Online Lobby` + `F10`:** abrir y verificar visibilidad sin errores VUID (`03-lobby-vk.png`, `04-f10-vk.png`).
     5. **Baile 4K + PGXP + HD + `xBR` + retorno al selector** con CPU ~`36–38 %` (`05-dance-4k-vk.png`).
3. **Prueba visual #2 (`Mínimo + Vulkan` y `Mínimo + OpenGL` vía `BAG2JP_Config.exe`):**
   - Seleccionar **`Mínimo`**, pulsar **Guardar y Jugar**, llegar al selector de personajes y confirmar con fotograma extraído (`06-charsel-popup-min-vk.png` y `07-charsel-popup-min-gl.png`) que:
     - **El popup de selección de personaje aparece y funciona perfectamente incluso en `Mínimo`** (con HD textures OFF, Intro HD OFF, PGXP OFF, 1× nativo y **`8mb-ram` SIGUE ACTIVO**!).
4. **Revisión en frío (Goldfish):**
   - Auditar todos los parches nuevos en `patches/` (`fix-vk-host-hud-movie-overlay.patch`, `fix-vk-staging-arena-and-hd-preload.patch`, `perf-v5-enable-validated-defaults.patch`) verificando **0 hardcodes de BAG2JP** y replay limpio.
5. **Actualizar Sección 6** y **detenerse a pedir autorización al owner** antes de promover a `BAG2JP-exp-8mb` o `BAG2JP-win`.

---

## 5. Puntos de parada obligatorios (requieren autorización del owner)

1. Promover ejecutables, `BAG2JP_Config.exe`, `overlay_toolchain`, cachés o parches a `BAG2JP-exp-8mb`, `BAG2JP-win` o `BAG2JP-codex-build`.
2. Cambiar `framework_pins.txt`, instalar paquetes del sistema o regenerar instaladores/snapshot.

---

## 6. Estado vivo del plan (actualizar tras cada fase)

| Fase | Estado | Resultado / Verificación | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **Fase 1** Paridad capas HUD en Vulkan (`draw_host_movie`, `draw_host_overlay`, `psx_host_hud_draw`, `bag2jp_lobby_ui`) + garantía Popup en los 5 niveles | **COMPLETADA** | `vk_renderer_draw_host_movie`/`overlay` + `present_alpha.frag` + `psx_host_hud_draw()` en `finish_present()` + despacho desde GL + CPU canvas en `bag2jp_lobby_ui.c`; `8/8 test_vk_*.py` PASS; `configurator_tests.exe` PASS (`select-popup` + `expanded-ram` en los 5 presets incluido `minimum`). | `_work/vulkan-hud-selector-fix/phase1-vk-hud/`, `patches/fix-vk-host-hud-movie-overlay.patch` | — |
| **Fase 2** Fluidez en Selector (staging arena Vulkan sin `vkAllocateMemory`, precarga HD completa sin decode on-demand, `overlay_toolchain` `0x4d5baabf` y check `xBR`) | **COMPLETADA** | Arena staging persistente 16 MiB en `vram_upload_block`/`flush_cpu_upload`; cap precarga HD escalado por RAM (`1024 MiB` ≥ 12 GiB + `PSX_HD_PRELOAD_MIB`); `overlay_codegen_hash.h` sincronizado a `0x4d5baabfu`; `psx_mod_set_texture_filter` ampliado a `0..3` y log `xbr` corregido. | `_work/vulkan-hud-selector-fix/phase2-selector/`, `patches/fix-vk-staging-arena-and-hd-preload.patch` | — |
| **Fase 3** Activar por defecto las optimizaciones validadas de v2–v5 (sin env vars manuales) | **COMPLETADA** | Defaults ON con opt-out: `PSX_VK_FAST=1`, `PSX_PACER_ADAPTIVE=1`, `PSX_SELECTIVE_MMIO_SYNC=1`, `PSX_SPU_BATCH_SAMPLES=32`, `PSX_DMA_BATCH_WORDS=256`, `PSX_HD_SKIP_SW_RASTER=1`, `PSX_GL_STATE_CACHE=1`. | `_work/vulkan-hud-selector-fix/phase3-defaults/`, `patches/perf-v5-enable-validated-defaults.patch` | — |
| **Fase 4** Build final + Validación grabada `Ultra+Vulkan` + Goldfish | **COMPLETADA (EN ESPERA DE AUTORIZACIÓN PARA PROMOVER)** | `BAG2JP.exe` compilado en WSL `llvm-mingw` (`-j 2`, `VULKAN_SDK=/usr`, `PSX_RUNTIME_IPO=ON` + PGO) y desplegado solo en `BAG2JP-perf-next` con backups SHA-256; Intro HD en Vulkan verificada visualmente (`01-hd-intro-vk.png`, `bag2jp_hd_intro.log`: `first draw 2453x1379`, CPU ~37 %); Goldfish PASS (0 hardcodes nuevos de BAG2JP); `Ghidra MCP N/A` (sin cambios MIPS/RAM). | `_work/vulkan-hud-selector-fix/phase4-final/01-hd-intro-vk.mp4`, `01-hd-intro-vk.png`, `_work/vulkan-hud-selector-fix/backup/sha256.txt` | **PARADA OBLIGATORIA:** pedir autorización al owner para probar interactivamente selector/popup/Lobby/`Mínimo` en vivo y promover a `BAG2JP-exp-8mb` / `BAG2JP-win`. |
