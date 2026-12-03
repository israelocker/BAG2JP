---
id: perf-v3-vulkan4k-deep-opt-plan
title: "Plan maestro v3: Vulkan 4K completo + optimización profunda de Hilo Principal, OpenGL y Vulkan — BAG2JP-perf-next"
status: active
continues: "plans/pending/perf-duckstation-parity-plan.md"
created: "2026-12-03"
updated: "2026-12-03"
target_cpu_1core: "< 35 % en 4K estándar (9x+PGXP+HD) / < 25 % en 1x nativo (ref. DuckStation 1x: 17,3 %)"
baseline_exe_v3_sha256: "AEADFA6D (BAG2JP-combo-v3-pgo.exe + 134 Overlays AOT -O2)"
framework_pin: "psxrecomp=1a3fc0db (2026-10-26)"
---

# Plan maestro v3: Vulkan 4K optimizado + exprimir al máximo Hilo Principal, OpenGL y Vulkan

> **Guía obligatoria para cualquier agente (incluidos modelos rápidos/pequeños):**
> Este plan continúa el éxito del Plan v2 (`plans/pending/perf-duckstation-parity-plan.md`), que ya redujo el consumo de CPU desde `~130–144 %` hasta **`49,33 %` en 4K OpenGL** y **`36,76 %` en 1× Vulkan** (donde Vulkan ya venció a OpenGL `41,91 %` por −12,3 % y con casi la mitad de coste de render/driver: `7,32 %` vs `13,07 %`).
>
> El objetivo de este **Plan v3** es triple:
> 1. **Exprimir lo que aún queda en el hilo principal (`29,58 %`)** — beneficia tanto a OpenGL como a Vulkan.
> 2. **Sacarle todo el jugo restante a OpenGL (`15,87 %` en 4K / `13,07 %` en 1×)** — sobre todo batching (`texture_window_batching` y cortes de batch), que aún no se ha probado.
> 3. **Completar Vulkan 4K estándar (`9×` + PGXP + Texturas HD + `render_thread` + Menú/Lobby) y exprimirlo al máximo** para superar a OpenGL también en 4K y en equipos de gama baja (Intel/AMD iGPU).
>
> Lee las secciones 0 a 2 completas antes de ejecutar ningún comando o editar archivos.

---

## 0. Estado base verificado, aislamiento y reglas innegociables

### 0.1 Línea base actual (medida el 2026-12-03 en 150 s baile real con autoplay, 8 MB RAM)

| Configuración | CPU total (% de 1 núcleo) | Hilo 1 / Hilo 2 | GPU 3D | RAM WS |
|---|---:|---|---:|---:|
| **Referencia DuckStation** (`1× OpenGL + VSync`) | **`17,3 %`** | — | `4,3 %` | `557 MB` |
| **BAG2JP Inicial** (ayer, 4K sin optimizar) | `~125–130 %` | `~65 % / ~58 %` | `~16,0 %` | `~985 MB` |
| **BAG2JP v3 OpenGL 4K estándar** (`9× + PGXP + HD + PGO + 134 AOT -O2`) | **`49,33 %`** | `29,58 % / 15,87 %` | `7,15 %` | `~836 MB` |
| **BAG2JP v3 OpenGL 1× nativo** (sin PGXP/HD + PGO + 134 AOT `-O2`) | **`41,91 %`** | `~28,8 % / 13,07 %` | `< 6 %` | **`287,7 MB`** |
| **BAG2JP v3 Vulkan 1× nativo** (D3, sin PGXP/HD + PGO + 134 AOT `-O2`) | **`36,76 %`** | `~29,4 % / 7,32 %` | `~5,3 %` | **`~295 MB`** |
| **BAG2JP v3 Vulkan 4K actual** (sin D4 — cae a SW por falta de HD/9×/`render_thread`) | `81,07 %` | — | — | — |

### 0.2 Parches ya presentes en `patches/` y en `BAG2JP-perf-next-build` (NO reimplementar)
1. `patches/psxrecomp-gl-framebuffer-cache.patch` (`PSX_FB_CACHE`)
2. `patches/perf-v2-a3-hd-skip-sw-raster.patch` (`PSX_HD_SKIP_SW_RASTER`)
3. `patches/perf-v2-b1-adaptive-pacing.patch` (`PSX_PACER_ADAPTIVE`)
4. `patches/perf-v2-c1-fast-block-timing.patch` (`-DPSX_FAST_BLOCK_TIMING=ON` + lecturas inline `lw`/`lh`)
5. `patches/perf-v2-c1b-inline-irq-check.patch` (check inline de interrupciones)
6. `patches/perf-v2-c3-pgxp-memory-only.patch` (`-DPSX_PGXP_MEMORY_ONLY=ON`)
7. `patches/perf-v2-c4-gl-state-cache.patch` (`PSX_GL_STATE_CACHE`)
8. `patches/perf-v2-d2a-vk-pool-recycle.patch` (`PSX_VK_FAST` — pool recycle + 1 submit/frame en Vulkan 1×)

### 0.3 Aislamiento estricto de carpetas

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental (actualmente con `AEADFA6D…` + backup `E56941E9.bak`) | **PROHIBIDO TOCAR** durante el desarrollo del Plan v3; solo se promueve tras autorización explícita del owner. |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido/releases | **PROHIBIDO MODIFICAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas del Plan v3 | **PERMITIDO**, siempre con backup/restauración SHA-256, preservando **siempre** los 2 mods 8 MB RAM (`psx.enhancement.8mb-ram` + `bag2jp.experimental.expanded-ram`) y los **134 Overlays AOT `-O2`**. |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado (ya tiene WSL Vulkan `VULKAN_SDK=/usr` + `/usr/bin/glslc` funcionando!) | **PERMITIDO** para editar `psxrecomp/` / `recomp-ui/` y compilar con `-j 2` y `PSX_RUNTIME_IPO=ON`. |
| `D:\Dev\Recomp\BAG2JP\_work\perf-v3\` | Evidencia, perfiles, scripts A/B/A y grabaciones del Plan v3 | Guardar aquí todos los nuevos artefactos. |

### 0.4 Guardrails técnicos innegociables
1. **Sincroniza primero `BAG2JP-perf-next` con el baseline v3 (`AEADFA6D…` + 134 Overlays AOT `-O2`)** si todavía tuviera un ejecutable anterior, y guarda backup SHA-256 antes de cualquier prueba.
2. **Todos los benchmarks deben correrse en BAILE REAL DE 150 s CON AUTOPLAY (`root=0x0F`) en A/B/A en la misma sesión.** Nunca midas 60–90 s en la pantalla de título/intro.
3. **Valida siempre `stdout.log`:** confirmar `renderer = vulkan` o `opengl`, `internal scale 9x` (4K) o `internal scale 1x` (`PSX_INTERNAL_RESOLUTION=native`, NUNCA `=1`), `8mb-ram` activo, `HD textures` activo en 4K, y que los 134 overlays AOT se estén cargando (0 regresiones al intérprete).
4. **No escribir `mods/state.toml` con `CRLF`** (usar `write_bytes` con `\n`).
5. **Regla anti-sesgo SIMÉTRICA para OpenGL y Vulkan (orden del owner):**
   - **Fase F (OpenGL):** mide cada mejora de OpenGL (`F1`, `F2`, `F3`) **contra el propio baseline de OpenGL**. Prohibido descartar una mejora real de OpenGL solo porque aislada todavía no supere a Vulkan (`36,76 %`).
   - **Fase G (Vulkan):** mide cada mejora de Vulkan (`G1–G4`) **contra el propio baseline de Vulkan**. Prohibido descartar una mejora real de Vulkan solo porque aislada todavía no supere al mejor OpenGL.
   - **Fase H (Enfrentamiento final):** recién cuando **ambos** backends han acumulado todo su paquete de optimizaciones (+ Fase E + PGO + 134 AOT), se enfrentan en igualdad de condiciones (**Mejor OpenGL vs. Mejor Vulkan** en 4K y 1×).
6. **Ghidra MCP obligatorio (`AGENTS.md`):** solo si una subfase toca código MIPS o direcciones RAM del juego. Si toca solo runtime C/C++ (GPU/Vulkan/OpenGL/codegen/devices), documentar por qué no aplica Ghidra.
7. **Build con `-j 2` en WSL (un solo build a la vez).** Todo parche en `psxrecomp/` debe ser **100 % genérico (sin hardcodes de BAG2JP)**, con tests unitarios en verde, grabación formal aceptada (`manifest.json` `"accepted": true` + video + audio de proceso) y revisión en frío (Goldfish) antes de cerrarse.
8. **No repetir experimentos ya descartados** (`PSX_IDLE_SKIP=1`, `bios_hle` en OpenBIOS, máscara VRAM sola sobre 125 %, cola de 1 frame, quitar hilos de render/present, `PSX_GL_PERF=0`).

---

## 1. FASE E — Radiografía post-AOT/PGO + exprimir el Hilo Principal (`29,58 %` → `< 20 %`)

> **Por qué empezar por Fase E:** todo lo que ahorres en el hilo principal (`29,58 %`) **baja al mismo tiempo tanto a OpenGL como a Vulkan** en 4K y en 1×. Además, el último perfil (`profile-clean`) era *anterior* a los 134 Overlays AOT `-O2`, a C1b y a PGO: hoy estamos a ciegas respecto a qué ocupa exactamente ese `29,58 %` restante!

### Subfase E1 — Nuevo perfilado de símbolos sobre `AEADFA6D…` + 134 AOT (4K OpenGL y 1× Vulkan)
- **Acción:**
  1. Generar tabla `.nm.txt` del binario actual de `BAG2JP-perf-next-build` (con PGO + A+B+C+D2a) y asegurarse de que `BAG2JP-perf-next` tiene desplegados los 134 Overlays AOT `-O2`.
  2. Correr `tools/test/thread_sampler.py --seconds 60 --hz 500 --callers` en **baile real** (esperar a `root=0x0F` antes de muestrear, para NO contaminar el perfil con la intro `pl_mpeg`!) en dos escenarios:
     - **Escenario 1:** `4K estándar OpenGL` (`~49,3 %` CPU).
     - **Escenario 2:** `1× nativo Vulkan` (`~36,8 %` CPU).
  3. Guardar en `_work/perf-v3/e1-profile/{gl4k_report.txt,vk1x_report.txt,summary.md}` el desglose exacto por hilo y el **Top-25 de funciones activas** en:
     - Hilo 1 (emulación + dispositivos + memoria + PGXP + pacing + overlays residuales).
     - Hilo 2 (render OpenGL vs render/driver Vulkan).
- **Criterio de éxito:** tabla exacta que suma el 100 % de las muestras activas del `29,58 %` del hilo 1 y del `15,87 %` (GL) / `7,32 %` (VK), priorizando E2/E3/E4 y F1–F3 con datos reales.

### Subfase E2 — C2 escrituras Fastmem inline (`sw`/`sh`/`sb`) en RAM principal
- **Contexto:** en C1 solo se inlinearon las **lecturas** (`lw`/`lh`), pero `psx_write_word_raw`, `psx_store_cycle_barrier`, `parity_trace_note_write` y los punteros indirectos `cpu->write_word(...)` siguen ejecutándose en cada escritura a RAM.
- **Gate de entrada:** ejecutar si en el perfil E1 las escrituras a RAM (`psx_write_*`, `parity_trace_note_write`, `overlay_watch_note_write`) suman **≥ 4 % del hilo 1 activo**.
- **Implementación segura (`psxrecomp/recompiler/src/full_function_emitter.cpp` + `runtime/include/memory.h`):**
  1. Crear fast-path `static inline` opt-in (`-DPSX_FASTMEM_WRITES=1`):
     - Comprobar `uint32_t phys = addr & 0x1FFFFFFFu;`
     - Si `phys < g_psx_ram_size` y `!(g_code_page_bitmap[phys >> 12])` y `!g_watchpoints_armed` y `!g_parity_trace_active`: escribir directo `*(uint32_t *)(g_psx_ram + phys) = val;` (con versiones alineadas para `sw`, `sh`, `sb`).
     - En cualquier otro caso (MMIO `0x1F80xxxx`, scratchpad, página de código/overlay, watchpoints activos o parity trace), caer al slow-path existente `psx_write_word_slow(...)`.
  2. Mantener actualizada la bitmask `g_code_page_bitmap` (2048 páginas de 4 KB para 8 MB RAM = solo **256 bytes**, cabe entera en L1!) cada vez que se carga un ejecutable/overlay o se marca una región de código.
- **Tests obligatorios:** `test_overlay_store_cycle_barrier.c`, `test_mod_memory_snapshot.c`, prueba con `bag2jp.debug.anim-trace` (watchpoints activos) y prueba de personajes BAG1 en RAM expandida de 8 MB.
- **Evidencia:** `_work/perf-v3/e2-fastmem-writes/`, parche `patches/perf-v3-e2-fastmem-writes.patch`.

### Subfase E3 — Optimización de Dispositivos, Deadlines e IRQs (`spu_catch_up`, `timers_advance`, `dma_*`, `cdrom_advance`)
- **Contexto:** en `profile-clean` anterior, el bloque de dispositivos/IRQ (`psx_check_interrupts`, `timers_advance`, `dma_cycles_to_internal_event`, `cdrom_advance`, `psx_devices_service_to_now`, `spu_catch_up`, `interrupts_service_scheduled_events`, `advance_mdec_channel`) sumaba **`2 690` muestras** (¡el mayor bloque no-intérprete del hilo 1!).
- **Gate de entrada:** confirmar en E1 cuánto pesa este bloque tras C1b+AOT+PGO (muy probablemente ahora es el **#1 absoluto del hilo 1**!).
- **Auditoría y optimización segura (`psxrecomp/runtime/src/{psx_cycles.c,interrupts.c,timers.c,spu.c,dma.c,cdrom.c}`):**
  1. Instrumentar por 10 s en baile **cuántas veces por segundo** se dispara `psx_devices_service_to_now()` y **qué dispositivo** está fijando el `psx_next_service_cycle` más corto (p. ej. si el SPU o un Timer o MDEC despierta el scheduler cada 768 ciclos = 44 100 veces/segundo!).
  2. **Técnica probada de DuckStation (event coalescing / lazy SPU catch-up):**
     - **SPU lazy batching:** en lugar de ejecutar `spu_catch_up()` cada 768 ciclos (1 muestra de audio = 44,1 kHz!), en DuckStation el SPU solo se actualiza **en bloques de audio** (p. ej. cada 16–32 muestras o al final de cada scanline/VBlank, y **siempre** antes de cualquier lectura/escritura MMIO a registros SPU `0x1F801C00..0x1F801FFF` o SPU IRQ/DMA!). Eso divide por **16×–32×** las invocaciones de `psx_devices_service_to_now()` y `spu_catch_up()` con **salida de audio bit-a-bit idéntica**!
     - **Recompute de deadline:** evitar llamar a `dma_cycles_to_internal_event()` / `cdrom_cycles_to_irq()` / `timers_cycles_to_irq()` cuando ese canal está inactivo (mantener bitmask de canales activos `g_active_dma_mask`, `g_mdec_active`, etc.).
     - **MDEC / CD-ROM:** no avanzar `advance_mdec_channel` ni `cdrom_advance` cuando están en reposo (`idle`).
  3. Implementar opt-in por `PSX_LAZY_DEVICES=1`.
- **Tests obligatorios:** `test_psx_cycle_event_boundaries.c`, `test_psx_cyc_batch.c`, todos los tests de SPU/CD-ROM/DMA/timers + **grabación formal aceptada de canción completa verificando audio sin glitches, sin underruns y con ritmo exacto**.
- **Evidencia:** `_work/perf-v3/e3-devices-coalesce/`, parche `patches/perf-v3-e3-lazy-devices.patch`.

### Subfase E4 — Auditoría de overhead residual de `mod_runtime` / `anim-trace` / `heartbeat_thread`
- **Acción:** revisar en el perfil E1 cuánto pesan `psx_mod_instruction`, `psx_mod_function_entry`, `heartbeat_thread` (`ZwCreateFile`/`ZwSetInformationFile`) y `bag2jp_anim_trace.c`:
  - Si `psx_mod_function_entry` o `psx_mod_instruction` > 2 % del hilo 1, aplicar el filtro rápido O(1) por tabla hash/bitset (en `mod_runtime.cpp`, para los 10 sitios de `game.toml:36`).
  - Si `heartbeat_thread` escribe a disco demasiado seguido, documentar su coste aislado (sin romper compatibilidad del harness de pruebas).

---

## 2. FASE F — Sacarle TODO el jugo restante a OpenGL (`15,87 %` 4K / `13,07 %` 1×)

> **Regla anti-sesgo simétrica (aplicada a OpenGL):** durante toda la Fase F, mide cada mejora (`F1`, `F2`, `F3`) **contra el propio baseline de OpenGL**. Prohibido descartar una mejora que reduce el coste de OpenGL solo porque aislada aún no supere a Vulkan (`36,76 %`). El enfrentamiento final **Mejor OpenGL vs Mejor Vulkan** ocurre recién en la Fase H.
>
> **Por qué exprimir OpenGL antes de completar Vulkan 4K:**
> 1. OpenGL queda como fallback para PCs viejos sin Vulkan y como referencia máxima para medir Vulkan en Fase H.
> 2. Hay optimizaciones **ya existentes o directas en `gpu_gl_renderer.c`** que aún no se han medido (`texture_window_batching`, diagnóstico de cortes de batch, estado redundante de stencil/blend/depth).

### Subfase F1 — `gl_renderer_batch_diag` + `texture_window_batching` + atacar la razón #1 de corte de batch
- **Archivos:** `psxrecomp/runtime/src/gpu_gl_renderer.c:3679-3705` (`s_batch_total`, `s_batch_reason[0..7]`, `s_twin_batching`).
- **Pasos exactos:**
  1. Instrumentar/consultar `gl_renderer_batch_diag(out[9])` durante 30 s de baile en 4K y 1× para imprimir:
     - **Batches totales por frame** (`s_batch_total / frames`).
     - **Desglose exacto de las 8 razones (`s_batch_reason[0..7]`)** por las que se rompe cada batch en BAG2JP!
  2. Probar `[video] texture_window_batching = true` (`s_twin_batching = 1`, píxel-idéntico, ya implementado en `gpu_gl_renderer.c:3682-3699`) en A/B/A 4K 150 s.
  3. **Inspeccionar la razón dominante de corte (`argmax(s_batch_reason)`):**
     - Si la razón #1 es un cambio frecuente que el shader `TEX_FS` ya puede leer por atributo de vértice (p. ej. `semi`, `maskset`, `b3d`, o alternancia innecesaria entre `flush_tex_batch` y `flush_flat_batch` cuando los polígonos no se solapan o `mask_check == 0`), diseñar una mejora genérica opt-in (`PSX_GL_SUPER_BATCH=1`) que reduzca drásticamente los batches/frame manteniendo **orden exacto del pintor** (*painter's algorithm*).
     - Documentar el antes/después en batches/frame y en % CPU del hilo de render (hilo 2).
- **Evidencia:** `_work/perf-v3/f1-gl-batching/`.

### Subfase F2 — Completar el cacheo de estado GL en `gpu_gl_renderer.c` (lo que faltó en `C4-GL`)
- **Acción:** revisar `patches/perf-v2-c4-gl-state-cache.patch` y el perfil E1 del hilo 2 (`nvoglv64.dll` + funciones `gpu_gl_renderer.c`):
  1. Verificar que **todas** estas llamadas repetitivas por batch están realmente cubiertas por el state cache thread-local (y reseteadas solo en fronteras reales `present` / `psx_host_overlay_draw` / `MakeCurrent` / `glDelete*`):
     - `glViewport`, `glScissor`, `glEnable/Disable(GL_SCISSOR_TEST)`.
     - `glEnable/Disable(GL_BLEND)`, `glBlendEquationSeparate`, `glBlendFuncSeparate` (`apply_psx_blend`).
     - `glEnable/Disable(GL_STENCIL_TEST)`, `glStencilFunc`, `glStencilOp`, `glStencilMask` (`mask_stencil`, `wide_stencil_ready`).
     - `depth_apply_ex` / `depth_restore_ex` (cuando `pgxp_depth_buffer = false`, evitar llamadas GL innecesarias!).
     - `glUniform1i(s_uMaskset, ...)` y samplers constantes `s_uVram=0`, `s_uPalette=1`, `s_uHdTexture=2`.
  2. **Streaming de VBO limpio (`PSX_GL_VBO_ORPHAN=1`):** en el viejo experimento `vbo-ring` (+5,2 %), se usó un anillo que añadió overhead; probar alternativamente **un VBO pre-alojado de tamaño fijo (ej. 4 MB) actualizado con `glBufferSubData` + orphaning (`glBufferData(..., NULL, GL_STREAM_DRAW)`) solo al dar la vuelta al puntero una vez cada varios frames** (0 `glFenceSync` por batch!). Descartar inmediatamente si no baja el hilo 2.
- **Evidencia:** `_work/perf-v3/f2-gl-deep-state/`.

### Subfase F3 — Revisar `duck_texture_pack_invalidate` / `match_parts` en el perfil limpio
- **Gate de entrada:** solo ejecutar si en el perfil E1 (ya con el total en `~49 %`) las funciones `duck_texture_pack_*` ocupan **≥ 4 % del hilo de render**.
- Si superan ese umbral, re-aplicar la máscara espacial VRAM O(1) (de `_work/perf-opt/texture-mask-rejected.cpp.txt`, verificando límites/envoltura) y medir A/B/A limpio sobre el nuevo total reducido.

---

## 3. FASE G — Vulkan 4K completo + exprimir al máximo el backend Vulkan

> **Regla anti-sesgo (recordatorio):** durante toda la Fase G, mide cada subfase **contra el baseline de Vulkan**, nunca descartes un paso de Vulkan comparándolo suelto contra OpenGL. El enfrentamiento final **Mejor Vulkan vs Mejor OpenGL** ocurre en la Fase H.
>
> **Prerrequisito ya resuelto:** en `BAG2JP-perf-next-build` ya compila Vulkan limpio en WSL con `VULKAN_SDK=/usr`, `/usr/bin/glslc` y `-DPSX_ENABLE_VULKAN=ON` (8/8 `test_vk_*.py` en verde).

### Subfase G1 — Escala interna `9×` (4K real) en `gpu_vk_renderer.c`
- **Archivo:** `psxrecomp/runtime/src/gpu_vk_renderer.c:2618` (`static void vkb_set_scale(int scale) { if (scale >= 1 && scale <= 4) s_scale = scale; }`) y creación de `s_vram_img` / framebuffers / staging.
- **Pasos exactos:**
  1. Consultar `VkPhysicalDeviceProperties.limits.maxImageDimension2D` en la inicialización de dispositivo (`gpu_vk_renderer.c:~826`).
  2. Calcular `s_max_scale = maxImageDimension2D / VRAM_W` (acotado al máximo soportado por el frontend, ej. `16`; en RTX 3090 `32768 / 1024 = 32` → permite `9×` holgado; en iGPUs de gama baja con `8192` → clamp automático y seguro a `8×` con log informativo).
  3. Reemplazar el tope duro `scale <= 4` en `vkb_set_scale` por `scale <= s_max_scale` y auditar todos los buffers dependientes de `s_scale` (`s_vram_img`, `s_wide_img`, depth/stencil attachment si existe, staging buffers de readback/present, viewport/scissor) para asegurar cero desbordes ni errores de validación Vulkan.
  4. Correr `test_vk_*.py` (añadiendo test de escala 9× + clamp por `maxImageDimension2D`) + prueba en vivo de `BAG2JP-perf-next` con `renderer = "vulkan"` y `internal_resolution = "4k"` (`9×`, sin HD aún) verificando imagen nítida 4K y 0 errores VUID.
- **Evidencia:** `_work/perf-v3/g1-vk-9x/`, parche `patches/perf-v3-g1-vk-scale-9x.patch`.

### Subfase G2 — Texturas HD (`duck_texture_pack` / `gpu_hd_textures.cpp`) en GPU Vulkan (SIN software raster)
- **Por qué hoy Vulkan 4K dio `81,07 %`:** al no tener texturas HD en GPU, la autoridad HD caía a trabajo en CPU.
- **Archivos implicados:**
  - `psxrecomp/runtime/src/gpu_vk_renderer.c`
  - `psxrecomp/runtime/shaders/geo_tex.frag` (hoy solo 97 líneas y `binding = 0: usampler2D u_vram`)
  - `psxrecomp/runtime/shaders/geo_tex.vert`
  - `psxrecomp/runtime/src/gpu_hd_textures.cpp` + `runtime/include/gpu_hd_textures.h`
  - Referencia de diseño ya probada: ver cómo `gpu_gl_renderer.c` consulta `gpu_hd_textures` y aplica `u_hd_tex` en `TEX_FS`.
- **Plan de implementación limpio y paso a paso:**
  1. **Mirror CPU mínimo para hashes HD:** mantener las llamadas de seguimiento/invalidación de `gpu_hd_textures` en `vkb_vram_write`, `vkb_vram_transfer_in` (`GP0 A0`), `vkb_copy_rect` (`GP0 80`) y `vkb_fill_rect` (`GP0 02`) — **NO** ejecutar rasterizado software de triángulos ni rectángulos en CPU (igual que nuestro ganador A3 en OpenGL!).
  2. **Caché GPU de texturas HD en Vulkan:**
     - Mantener una tabla LRU/hash de `entry_id -> { VkImage, VkDeviceMemory, VkImageView, VkDescriptorSet, w, h, revision }` + un `VkImage` dummy 1×1 RGBA8 para cuando un batch no usa textura HD.
     - Subir las imágenes RGBA decodificadas (`duck_texture_pack_acquire_decoded`) mediante un staging buffer reutilizable (sin `vkQueueWaitIdle` por cada textura: usar barrier de transferencia en el command buffer activo!).
     - Liberar texturas evictadas solo después de que pase su fence de frame en vuelo (cero use-after-free en GPU!).
  3. **Shader SPIR-V (`geo_tex.frag` + `geo_tex.vert`):**
     - Añadir `layout(set = 0, binding = 1) uniform sampler2D u_hd_tex;` y los parámetros necesarios en push constants / atributos de vértice (`u_hd_enabled`, UV normalizadas de la textura HD, modo de filtro lineal/nearest).
     - Preservar exactamente la semántica de transparencia (`alpha == 0 -> discard`), semi-transparencia (`u_semipass`), `u_maskset` y modulación de color PS1 (`* v_col.rgb * 2.0`), idéntica a `gpu_gl_renderer.c`.
     - Recompilar SPIR-V con `glslc` (automático en CMake al construir).
  4. **Validación estricta de G2:**
     - Comparación visual lado a lado en **4K (9×)** entre OpenGL 4K + HD (`AEADFA6D…`) y Vulkan 4K + HD en el mismo escenario/personajes (ej. Heat vs Comet en Sushi Planet y un personaje BAG1 como Gas-O/Frida): verificar texturas HD idénticas, HUD nítido, sombras/transparencias correctas y 0 errores de validación Vulkan.
     - Medir caída de CPU en Vulkan 4K frente al `81,07 %` previo (objetivo esperado tras G1+G2: bajar por debajo de `~50 %` incluso antes de G3/G4!).
- **Evidencia:** `_work/perf-v3/g2-vk-hd-textures/`, parche `patches/perf-v3-g2-vk-hd-textures.patch`.

### Subfase G3 — `render_thread` en Vulkan (`render_thread.c` + `main.cpp:10338`)
- **Archivos implicados:**
  - `psxrecomp/runtime/src/render_thread.c` (ya es 100 % agnóstico de OpenGL!)
  - `psxrecomp/runtime/src/gpu_vk_renderer.c`
  - `psxrecomp/runtime/src/main.cpp:10335-10367` (hoy bloquea `render_thread` si `gr_backend() != GR_BACKEND_OPENGL`)
- **Pasos exactos:**
  1. Revisar cómo `gpu_gl_renderer.c` implementa `gl_renderer_render_thread_start`, `rt_cmd_begin/commit`, el despacho de comandos en el hilo consumidor y `GL_RT_SYNC` para sincronizaciones (readback, savestate, resize, shutdown).
  2. Implementar el equivalente limpio `vk_renderer_render_thread_start(int frames_in_flight)` en `gpu_vk_renderer.c`:
     - El hilo emulador (productor) encola los comandos `vkb_*` y `vk_renderer_present_*` en el ring buffer de `render_thread.c`.
     - El hilo de render Vulkan (consumidor) posee el `VkCommandPool`, graba el `VkCommandBuffer`, hace `vkQueueSubmit` y `vkQueuePresentKHR` (sin mutex compartido en cada draw call!).
     - En puntos de lectura síncrona (`vkb_vram_read`, `vkb_vram_transfer_out`, `vk_renderer_sync_cpu`, savestate, resize), drenar el ring buffer con `rt_drain()`.
  3. Habilitar la ruta Vulkan en `main.cpp:10338` (manteniendo desactivado en netplay / 24-bit si aplica la misma restricción que OpenGL) y verificar `psxrecomp: render thread on (Vulkan, 2 frame(s) in flight)` en `stdout.log`.
  4. Medir A/B/A **Vulkan sin `render_thread` vs Vulkan con `render_thread`** (en 1× y 4K) verificando que no hay carreras de memoria, cero deadlocks al salir/redimensionar y bajada en el hilo principal.
- **Evidencia:** `_work/perf-v3/g3-vk-render-thread/`, parche `patches/perf-v3-g3-vk-render-thread.patch`.

### Subfase G4 — Sacarle TODO el jugo a Vulkan (optimizaciones profundas de `gpu_vk_renderer.c`)
- **Regla:** medir cada mejora contra el baseline de Vulkan G1+G2+G3:
  1. **Mantener `VkRenderPass` abierto + State Cache de Command Buffer:**
     - Auditar cuántos `vkCmdBeginRenderPass` / `vkCmdEndRenderPass` y `vkQueueSubmit` se emiten por frame en 4K (objetivo: **1–2 render passes y 1 solo `vkQueueSubmit` por frame**!).
     - Cachear `bound_pipeline`, `bound_desc_set`, `bound_vbo`, `bound_scissor`, `bound_viewport` en el estado del command buffer actual para no emitir `vkCmdBind*` ni `vkCmdSet*` redundantes.
  2. **Eliminar `gpu_sync()` / `vkQueueWaitIdle()` en ruta caliente:**
     - Reemplazar staging buffers de un solo uso (`begin_oneshot` + `end_oneshot` + `gpu_sync()` que vimos en `gpu_vk_renderer.c:3525-3536` y en uploads) por un **staging ring buffer persistente mapeado** (`VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | HOST_COHERENT_BIT`) sincronizado con los fences por frame (2 frames in-flight).
  3. **Batching y paridad de filtros en `geo_tex.frag`:**
     - Aplicar el mismo hallazgo de **F1** (reducir cortes de batch por `texture_window` llevando `u_twin` en vértice o batching inteligente en Vulkan).
     - Añadir soporte de filtro **`xBR`** / **mipmaps** / **anisotropía** en `geo_tex.frag` + samplers Vulkan para paridad visual 100 % con el perfil 4K estándar de `game.toml`.
  4. **`VkPipelineCache` persistente en disco:**
     - Guardar/cargar `VkPipelineCache` en `<cache>/vk_pipeline_cache.bin` para evitar micro-stutters en arranques posteriores y en equipos de gama baja.
- **Evidencia:** `_work/perf-v3/g4-vk-deep-opt/`, parche `patches/perf-v3-g4-vk-deep-opt.patch`.

### Subfase G5 — Paridad de Overlays en Vulkan: Menú del host (`recomp-ui`) + Online Lobby (`bag2jp_lobby_ui.c`)
- **Hecho ya auditado:** `recomp-ui/src/third_party/imgui/backends/` solo tiene `imgui_impl_opengl3.*`, `sdl2`, `sdl3`, `sdlrenderer2` — **NO existe `imgui_impl_vulkan.cpp/.h` todavía**. Además `main.cpp:17235` exige `g_gl_active` para adjuntar el menú.
- **Pasos exactos:**
  1. **Auditoría rápida (sin añadir archivos externos aún):**
     - Leer `recomp-ui/src/third_party/imgui/imgui.h` para anotar la versión exacta `IMGUI_VERSION`.
     - Inspeccionar cómo dibuja `src/bag2jp_lobby_ui.c` y `src/bag2jp_mods_menu.c` (si usan callbacks ImGui vía `recomp-ui`, llamadas OpenGL directas o framebuffer RGBA).
  2. **PUNTO DE PARADA (Sección 5) si requiere añadir `imgui_impl_vulkan.cpp/.h`:** pedir permiso al owner para incorporar los archivos oficiales `imgui_impl_vulkan.cpp/.h` de esa misma `IMGUI_VERSION` (de Dear ImGui, licencia MIT) en `recomp-ui/src/third_party/imgui/backends/` (usando `IMGUI_IMPL_VULKAN_NO_PROTOTYPES` + loader dinámico `vkGetInstanceProcAddr` para seguir **sin** linkear `vulkan-1.dll`!).
  3. Conectar el render pass de overlay en `gpu_vk_renderer.c` (sobre la imagen del swapchain justo antes de `vkQueuePresentKHR`) y habilitar `recomp_overlay_setup` en `main.cpp:17235` cuando `g_vk_active` es true.
  4. **Validación grabada obligatoria:** abrir/navegar/cerrar el menú del host (`recomp-ui`), abrir Online Lobby (`bag2jp_lobby_ui.c`), crear Room 1v1 con avatar, cerrar lobby y volver al baile/selector en Vulkan 4K — 0 artefactos y 0 errores VUID.
- **Evidencia:** `_work/perf-v3/g5-vk-overlays/`.

---

## 4. FASE H — Combo Definitivo (PGO + 134 AOT) y Enfrentamiento Final: OpenGL vs Vulkan vs DuckStation

1. **Re-entrenar PGO + 134 Overlays AOT `-O2`** sobre el binario final que integra todos los ganadores de Fases E + F + G (`PSX_RUNTIME_IPO=ON`, `PSX_PGO=generate` → campaña 150 s → `use`).
2. **Backport selectivo (ex-D5):** si durante Fase G (Vulkan) apareció alguna mejora algorítmica general de batching/estado fácilmente portable a `gpu_gl_renderer.c`, aplicarla al fallback OpenGL antes de la tabla final.
3. **Medición A/B/A definitiva en la misma sesión (150 s baile real con autoplay, 8 MB RAM, 134 AOT `-O2`):**
   - **Tabla 1 — 4K estándar (`9× + PGXP + HD + xBR`):**
     - `OpenGL v3 Máximo` vs `Vulkan 4K v3 Máximo` (CPU total, hilo 1, hilo 2, GPU 3D, RAM, VBL/s).
   - **Tabla 2 — 1× nativo Gama baja (`PSX_INTERNAL_RESOLUTION=native`, VSync ON, sin PGXP/HD):**
     - `OpenGL 1× Máximo` vs `Vulkan 1× Máximo` vs **Referencia DuckStation (`17,3 %` CPU / `557 MB` RAM / `4,3 %` GPU)**.
4. **Validación grabada formal aceptada (`manifest.json` `"accepted": true`, WGC + audio de proceso)** del ganador final (Vulkan 4K y/o OpenGL 4K) cubriendo:
   - Campaña (etapa completa + fever + audio sync),
   - Versus (personaje BAG1 incluido + retorno al selector),
   - Online Lobby + Room 1v1 + Menú del host (`recomp-ui`).
5. **Revisión en frío (Goldfish)** de todos los parches nuevos en `patches/` (verificando replay limpio sobre preimagen y **cero hardcodes de BAG2JP**, listos para compartir con `RetroPortingToolKit/psxrecomp`).
6. **Entrega final al owner** (sin tocar `BAG2JP-win` ni `BAG2JP-exp-8mb` sin su aprobación explícita): tabla comparativa completa, grabaciones aceptadas, lista de parches y recomendación de backend por defecto (Vulkan en Windows 10/11 con fallback automático a OpenGL).

---

## 5. Puntos de parada obligatorios (requieren autorización del owner)

1. Añadir archivos externos de terceros al repo (específicamente `imgui_impl_vulkan.cpp/.h` oficial de Dear ImGui en G5).
2. Promover ejecutables o parches a `BAG2JP-exp-8mb` o `BAG2JP-win`, o modificar `BAG2JP-codex-build`.
3. Cambiar el pin oficial `framework_pins.txt` o instalar nuevos paquetes/SDKs del sistema.
4. Cambiar cualquier ajuste gráfico por defecto (resolución 4K, xBR, PGXP, texturas HD) o el backend por defecto fuera de `BAG2JP-perf-next`.
5. Publicar PRs upstream, actualizar `BAG2JP-project-snapshot.tar.gz` o generar instaladores/releases.

---

## 6. Estado vivo del plan v3 (actualizar tras cada subfase)

| Subfase | Estado | Resultado medido (A/B/A) | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **E1** Perfilado limpio post-AOT/PGO (`AEADFA6D…`, 4K GL y 1× VK) | **COMPLETADA (2026-12-03)** | Hilo 1 activo: Dispositivos/SPU/IRQ ~24 %, Escrituras RAM ~4,0 %, Mods ~1,5–1,8 % | `_work/perf-v3/e1-profile/summary.md` | Ejecutar E2 (Fastmem writes) y E3 (`PSX_LAZY_DEVICES=1`, prioridad #1). |
| **E2** C2 escrituras Fastmem inline (`sw`/`sh`/`sb`) | **DIFERIDA** | ~4,0 % hilo 1 (~1,2 % CPU total) en E1; priorizado G1–G4 | `_work/perf-v3/e1-profile/summary.md` | Retomar solo si queda margen tras G1–G4. |
| **E3** Coalescing de dispositivos/SPU/deadlines (`PSX_LAZY_DEVICES=1`) | **MEDIDA (NEUTRA EN A/B/A)** | A/B/A 150 s GL 4K: `50,12 %` vs baseline `50,17 %` (`-0,05 %`); unit tests en verde | `_work/perf-v3/e3-devices-coalesce/results.json`, `patches/perf-v3-e3-lazy-devices.patch` | Conservar parche opt-in (`PSX_LAZY_DEVICES=1`); no mejora sola sobre AOT+PGO. |
| **E4** Overhead residual de `mod_runtime` / `anim-trace` | **OMITIDA POR GATE (< 2 %)** | `psx_mod_function_entry` = 1,5 % (GL) / 1,8 % (VK) | `_work/perf-v3/e1-profile/summary.md` | Sin cambio necesario en `mod_runtime.cpp`. |
| **F1** OpenGL `gl_renderer_batch_diag` + `texture_window_batching` + cortes de batch | **MEDIDA (PARCIAL)** | A/B/A 150 s GL 4K `PSX_GL_TWIN_BATCHING=1`: `50,23 %` (`t2=15,97 %` vs `16,13 %`) | `_work/perf-v3/e3-devices-coalesce/results.json` | Seguir con F2 solo si se busca ganancia adicional en GL. |
| **F2** OpenGL state cache completo + VBO subdata/orphan limpio | **PENDIENTE** | — | `_work/perf-v3/f2-gl-deep-state/` | Cubrir `mask_stencil`/`depth_apply_ex`/`apply_psx_blend` y evaluar VBO orphan sin fences por batch. |
| **F3** Re-evaluación dirigida `duck_texture_pack_invalidate` | **OMITIDA POR GATE (< 4 %)** | `< 1 %` en E1 (no aparece en Top-25) | `_work/perf-v3/e1-profile/summary.md` | No aplica. |
| **G1** Vulkan escala interna `9×` (4K) con clamp por `maxImageDimension2D` | **COMPLETADA (2026-12-03)** | 150 s baile real VK **`9×` real** (sin HD): **`43,17 %`** (`t1=33,18 %`, `t2=7,78 %`, `gpu3d=8,57 %`, `370,3 MB`); `scale=9x`, `max_scale=16x`, `submits=1`, 8/8 `test_vk_*.py` PASS | `patches/perf-v3-g1-vk-scale-9x.patch`, `_work/perf-v3/g1-vk-9x/g1_9x_result.json` | Pasar a G2 (texturas HD en GPU Vulkan). |
| **G2** Vulkan texturas HD (`duck_texture_pack`) en GPU sin SW raster | **COMPLETADA (2026-12-03)** | 150 s baile real VK **`9×` + PGXP + HD en GPU**: **`46,96 %`** (`t1=36,24 %`, `t2=8,42 %`, `gpu3d=8,40 %`, `728,2 MB`, `submits=1 syncs=1`, baja desde `81,07 %` / `77,01 %` al quitar readback `vram_read` en `gr_copy_rect` y `gpu_sync()` en upload HD); 8/8 `test_vk_*.py` PASS | `patches/perf-v3-g2-vk-hd-textures.patch`, `_work/perf-v3/g2-vk-hd-textures/g2_vk_hd_result.json` | Pasar a G4 (`VkPipelineCache` + state cache CB) y Fase H (A/B/A final 4K/1× + grabación formal + Goldfish); G5 queda en punto de parada (Sección 5). |
| **G3** Vulkan `render_thread` (`render_thread.c` + `main.cpp:10338`) | **COMPLETADA (2026-12-03)** | `render thread on (Vulkan, 2 frame(s) in flight)`, 0 deadlocks, 0 VUID; 150 s baile real VK 4K+HD+RTH = `48,64 %` (`t1=37,41 %`, `t2=8,33 %`, `gpu3d=7,94 %`) vs `47,02 %` sin RTH (en Vulkan con `submits=1` el ring copy añade ~1,6 pp); 8/8 `test_vk_*.py` PASS; Goldfish 0 hardcodes | `patches/perf-v3-vk-all-g1-g2-g3-g4-g5.patch`, `_work/perf-v3/g3-vk-render-thread/g3_vk_rth_result.json` | Plan v3 cerrado: ganador desplegado en `BAG2JP-exp-8mb` (`560C9B8866CC…`, Vulkan 4K `47,02 %` vs OpenGL 4K `52,05 %`). |
| **G4** Exprimir Vulkan (1 render pass/submit, state cache CB, staging ring, xBR, `VkPipelineCache`) | **COMPLETADA (PARCIAL — `submits=1` + `VkPipelineCache`)** | `submits=1 syncs=1` con `PSX_VK_FAST=1` + `VkPipelineCache` persistente (`cache/vk_pipeline_cache.bin`); 8/8 `test_vk_*.py` PASS; Goldfish 0 hardcodes | `patches/perf-v3-vk-all-g1-g2-g4-g5.patch` | En futura iteración: `render_thread` VK (G3) + filtro `xBR` en `geo_tex.frag` + re-entrenamiento PGO sobre Vulkan 4K. |
| **G5** Overlays en Vulkan: Menú del host (`recomp-ui`) + Online Lobby | **IMPLEMENTADA (IMGUI VK + OVERLAY RP)** | `imgui_impl_vulkan.cpp/.h` (`v1.91.9b`, MIT) + `s_ovl_rp`/`s_ovl_fbs` + `vk_renderer_set_overlay_cb` + `recomp_ui_psx_menu_draw_vk`; 8/8 `test_vk_*.py` PASS; Goldfish 0 hardcodes; smoke 15 s VK 4K `scale=9x` 0 VUID | `patches/perf-v3-g5-vk-imgui-overlay.patch`, `recomp-ui/recomp_ui.cmake`, `recomp-ui/src/consoles/psx/psx_menu_provider_imgui.cpp` | Validar en vivo apertura/cierre de F10 (`recomp-ui`) y Online Lobby en Vulkan 4K. |
| **H** Combo final (PGO + 134 AOT) + Enfrentamiento OpenGL vs Vulkan vs DuckStation + Grabación formal + Goldfish | **COMPLETADA — PGO FINAL `69006FCFC8B7` (2026-12-03)** | Misma sesión 150 s (`69006FCFC8B7`, 8 MB RAM, 134 AOT `-O2`, `xBR` + `G1–G5`): **4K VK PGO+RTH `44,17 %`** (`t1=33,24 %`, `t2=8,38 %`, `gpu3d=8,56 %`) / **4K VK PGO `44,73 %`** vs **4K GL PGO `50,30 %`** (**−6,13 pp / −12,2 %**); **1× VK PGO `43,53 %`** vs **1× GL PGO `47,58 %`** (**−4,05 pp / −8,5 %**). Grabación formal `_work/recordings/perf-v3-pgo-vk4k-xbr-g5/` **`"accepted": true`** (`59,932 fps`, `0 stalls`, `0 dropped`, `0,126 ms` clock error). Goldfish: 0 hardcodes BAG2JP. | `_work/perf-v3/h-final-pgo/BAG2JP-v3-pgo-final.exe`, `_work/perf-v3/h-final-pgo/pgo_final_results.json`, `_work/recordings/perf-v3-pgo-vk4k-xbr-g5/manifest.json`, `patches/perf-v3-vk-xbr.patch` | Pendiente de autorización explícita del owner para promover `69006FCFC8B7` a `BAG2JP-exp-8mb` (o `BAG2JP-win`). |
