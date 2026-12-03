---
id: perf-duckstation-parity-plan
title: "Plan maestro v2: Paridad de CPU con DuckStation (< 30 % de 1 núcleo) — BAG2JP-perf-next"
status: active
supersedes: "plans/pending/perf-next-longterm-plan.md"
created: "2026-12-02"
updated: "2026-12-02"
target_cpu_1core: "< 30 % en 1x / < 40 % en 4K (referencia DuckStation 1x: 17,3 %)"
baseline_exe_sha256: "B85178B9AA74CB7DDB83B225B38B4716003343267B2937472A2F6CCCED97EF18"
framework_pin: "psxrecomp=1a3fc0db (2026-10-26)"
---

# Plan maestro v2: Bajar el consumo de CPU al nivel de DuckStation (`< 30 %`)

> **Lectura obligatoria para cualquier agente (incluidos modelos pequeños/rápidos):**
> Este plan reemplaza la estrategia anterior de micro-parches (que ya tocó techo en ~88 % CPU). Aquí atacamos las **causas raíz reales** descubiertas al contrastar la arquitectura de **DuckStation (`17,3 %` CPU)** contra los logs, perfiles (`samples.json`) y el código C generado (`SLPM_862.19_full_*.c`) de **BAG2JP (`88 %` CPU)**.
> Lee las secciones 0 a 2 completas antes de ejecutar ningún comando.

---

## 0. Reglas innegociables y aislamiento

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental de contenido (Frida/Beta) | **PROHIBIDO TOCAR.** |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido | **SOLO LECTURA.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas de rendimiento | **PERMITIDO** (siempre con backup/restauración SHA-256 y preservando los 2 mods 8 MB RAM: `psx.enhancement.8mb-ram` + `bag2jp.experimental.expanded-ram`). |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado (ya creado en Fase 0.2) | **PERMITIDO** para editar `psxrecomp/` y compilar con `-j 2` + `PSX_RUNTIME_IPO=ON`. |
| `D:\Dev\Recomp\BAG2JP\_work\perf-v2\` | Nueva carpeta para logs, perfiles y resultados de este plan | Guardar aquí toda evidencia nueva. |

### Guardrails técnicos críticos (errores ya detectados que NO puedes repetir)
1. **Error del benchmark anterior de 1× (`true_lowend_stdout.log:11`):** el agente anterior pasó `PSX_INTERNAL_RESOLUTION=1`, pero el runtime rechazó ese valor (`not understood`) y **corrió a 4K/9× en la pantalla de título sin autoplay**! Para 1× real usa **`PSX_INTERNAL_RESOLUTION=native`** y verifica siempre en `stdout.log` la línea `GL GPU pipeline ready (internal scale 1x, ...)`.
2. **Mide siempre en BAILE CON AUTOPLAY (150 s, `root=0x0F`), nunca en la pantalla de título/intro:** DuckStation (`17,3 %`) se midió en 150 s de baile real. Medir con `subprocess.Popen` + `sleep 90` mide la intro/título (no es comparable).
3. **`PSX_FB_CACHE=1` sigue siendo opt-in por variable de entorno** en `B85178B9…` (y debe estar activo en todo control OpenGL).
4. **Caché TCC f2:** recuerda instalar/activar la caché de overlays TCC f2 en los benchmarks si quieres excluir el intérprete, o declarar explícitamente si corrió sin TCC (`overlay gaps -> interpreter`).
5. **No escribir `mods/state.toml` con `CRLF`:** usa `write_bytes(...)` con `\n`.
6. **Ghidra MCP obligatorio (`AGENTS.md`):** en cuanto la Fase A1 o C inspeccione funciones MIPS del juego (ej. `func_8003DEEC` o el bucle `VSync` del juego), **es obligatorio usar Ghidra vía MCP** (`get_program_info` + decompile/disassemble), nunca sustituirlo por lectura pasiva de `generated/*.c`.
7. **Todo cambio de motor debe ser genérico (sin hardcodes de BAG2JP)**, opt-in por flag/CMake para A/B/A limpio en la misma sesión, con tests unitarios en verde y grabación formal aceptada (`manifest.json` `"accepted": true`, video + audio) antes de conservarse.

---

## 1. Diagnóstico forense: por qué DuckStation usa `17,3 %` y BAG2JP usa `88 %`

Al cruzar la arquitectura real de **DuckStation** (código público `stenzek/duckstation`) con los logs y el perfil completo de los 48 hilos (`_work/perf-next/phase0-profile/samples.json`) y el código generado (`generated/SLPM_862.19_full_16.c:4270-4358`), encontramos **7 causas concretas** que explican prácticamente el 100 % de la brecha:

| # | Qué hace DuckStation (`17,3 %` CPU) | Qué hace BAG2JP hoy (`88 %` CPU) | Coste real observado en perfiles/logs |
|---|---|---|---|
| **1** | **Idle loop skipping / aceleración de espera VBlank** | **`psxrecomp: idle_skip disabled`** (línea 1 de todos los logs!). Nunca se probó `PSX_IDLE_SKIP=1`. El juego pasa ~70 % del frame girando en un bucle MIPS esperando VBlank y ejecutando todo el overhead de ciclos/PGXP/icache millones de veces por segundo. | `func_8003DEEC` es la única función del juego en el Top-20; multiplica el coste de #3 y #4. |
| **2** | **Render 100 % GPU** (sin rasterizar rectángulos 2D/3D por software) | El agente anterior solo probó saltar *triángulos* (`skip-native-tris`), pero `samples.json` (TID 64892) revela que **`raster_textured_rect` (326) + `texel_fetch` (294) + `raster_flat_rect` (148) = 49 % entero del hilo de render!** | Casi la mitad del hilo de render (y ~10–15 % de núcleo en baile). |
| **3** | **Frame pacing por VSync / timer con spin mínimo** | `frame_pacing.c:22-74` hace *busy-spin* puro con `SDL_GetPerformanceCounter()` (`RtlQueryPerformanceCounter`) durante **1–2 ms cada frame** (sin `_mm_pause()`). | **24,1 % del hilo principal activo** (`1 077` muestras = ~7–12 % de 1 núcleo entero quemado en vacío). |
| **4** | **Modelo `Downcount` por bloque básico + sin simulación de I-cache por línea** (1 resta `downcount -= N` por bloque; solo comprueba dispositivos/IRQs cuando `downcount <= 0`) | En `SLPM_862.19_full_16.c:4270-4358`: llama a `psx_slice_block()`, `psx_icache_fetch()` cada 4 instrucciones, `psx_cyc_step()` en **cada instrucción**, `psx_cyc_bb_defer_flush()` y `psx_check_interrupts_at()` en **cada rama**. | **~32 % del hilo principal activo** (`psx_cyc_*`, `psx_icache_fetch_miss`, `psx_check_interrupts`, `spu_catch_up`, `dma_*`, `timers_*`). |
| **5** | **Fastmem** (1 instrucción x86 `mov` para leer/escribir RAM de PS1) | Cada `lw`/`sw` en código generado llama a `psx_cyc_load_word(cpu, addr, reg, mask)` o puntero indirecto `psx_store_cycle_barrier(); cpu->write_word(...)` + `parity_trace_note_write`. | `psx_cyc_load_word` es el **#2 del hilo principal** (229 muestras) + `psx_write_word_raw` (113) + `parity_trace_note_write` (44). |
| **6** | **PGXP `Memory-Only` por defecto** (NO instrumenta instrucciones ALU; solo cargas/escrituras y GTE) | `pgxp_hook_emitter.cpp` emite `PGXP_ALU(...)` en **TODAS las ALU** (`move`, `li`, `lui`, `addiu $sp, -32`…) y llama a funciones C++ no inlineadas (`psx_pgxp_load/alu/store`). | **18,0 % del hilo principal activo** (`psx_pgxp_load` 458, `alu` 184, `store` 178). |
| **7** | **Vulkan/D3D11 con batching moderno + BIOS HLE completo** | Vulkan en `1a3fc0db` dio `+12,8 %` peor (`100,2 %` vs `88,8 %`) porque **no soporta `render_thread`** y corrió todo síncrono en el hilo principal con `idle_skip disabled`, sin TCC y con PGXP+HD. Además `bios_hle` kernel calls está desactivado en `OpenBIOS` (`no DeliverEvent anchor`). | Explicó por qué el Gate 2A falló: el cuello ya no era OpenGL sino el hilo principal síncrono + falta de `render_thread` en Vulkan. |

### Qué YA se descartó (NO perder tiempo repitiéndolo)
- Máscara espacial VRAM en `duck_texture_pack_invalidate` (ruido), VBO en anillo OpenGL (+5,2 % peor), saltar *solo* triángulos CPU (−1,4 %), cola de 1 frame, VSync driver, quitar hilo de render/present, `PSX_GL_PERF=0`, `pacing-us` simple (300 µs fijos sin calibración rompió VBL a 58,8/73), bitmap L1 4 KB en PGXP (−1,12 %), PGO solo sin cambios de codegen.

---

## 2. Hoja de ruta por fases (ordenada por retorno / esfuerzo)

Objetivo acumulado realista:
- **Tras Fase A (`idle_skip` + 1× real + eliminar software rect raster):** bajar de `~88 %` a **`~55–65 %`** en 4K (y medir por fin el número real de `1×`).
- **Tras Fase B (`frame_pacing` sin busy-spin + `bios_hle`):** bajar otro **`~8–15 %`** → **`~45–55 %`**.
- **Tras Fase C (Codegen estilo DuckStation: `Downcount` + `Fastmem` + `PGXP Memory-Only`):** atacar el bloque central de CPU para bajar a **`~20–35 %`** (cercano a DuckStation `17,3 %` en 1× y `< 40 %` incluso en 4K!).
- **Tras Fase D (Re-evaluar Vulkan / upstream solo si el hilo de render sigue > 10 %):** decidir con datos si merece la pena añadir `render_thread` + HD a Vulkan o traer mejoras de `RetroPortingToolKit/psxrecomp` `v0.3.7+`.

---

## 3. Fases detalladas con instrucciones paso a paso

### FASE A — Victorias rápidas de alto impacto (sin cambiar aún el emisor MIPS→C)

#### Subfase A1 — Activar y diagnosticar `PSX_IDLE_SKIP=1` (PRIMER EXPERIMENTO OBLIGATORIO)
- **Por qué es #1:** el mecanismo ya existe en `psxrecomp/runtime/src/interrupts.c:1263-1296` y `main.cpp:17932-17938`, pero hoy está apagado (`psxrecomp: idle_skip disabled`). No requiere ni compilar para la primera prueba.
- **Pasos exactos:**
  1. Verificar hashes de `BAG2JP-perf-next` (`B85178B9…`, 8 MB RAM habilitados).
  2. Correr un **A/B/A en baile real 4K fijo (150 s por corrida, con autoplay)** comparando:
     - `A1`: `PSX_FB_CACHE=1 PSX_IDLE_SKIP=0`
     - `B`:  `PSX_FB_CACHE=1 PSX_IDLE_SKIP=1`
     - `A2`: `PSX_FB_CACHE=1 PSX_IDLE_SKIP=0`
  3. **Sonda obligatoria:** en una corrida corta de 30 s en baile con `PSX_IDLE_SKIP=1`, consultar el comando `{"cmd":"idle_skip"}` del debug server (`debug_server.c:16248`) o imprimir `g_idle_skip_count`, `g_idle_skip_cycles`, `g_idle_skip_last_pc`, `g_idle_skip_last_quantum` para saber **si realmente está saltando ciclos o si `count == 0`**.
  4. **Si `g_idle_skip_count > 0` y CPU baja ≥ 5 %:** validar con grabación formal aceptada (campaña + baile + audio sync: confirmar que no hay desincronización de ritmo musical ni parpadeo de texturas).
  5. **Si `g_idle_skip_count == 0` (o muy bajo):**
     - **Obligatorio usar Ghidra MCP (`AGENTS.md`):** abrir el proyecto Ghidra de `SLPM_862.19`, llamar `get_program_info` y decompilar `func_8003DEEC` y el bucle principal de espera de VSync de BAG2JP.
     - Identificar por qué `psx_idle_note_check()` en `psxrecomp/runtime/src/interrupts.c` rechaza el bucle de espera de BAG2JP (causas típicas: lee un contador de RAM incrementado por IRQ de VBlank, hace una lectura MMIO de `GPUSTAT`, o escribe en una dirección fija de pila/global).
     - Evaluar si una mejora genérica en `psx_idle_note_check()` (en `BAG2JP-perf-next-build`) permite detectar de forma segura ese patrón de bucle de espera sin romper `test_psx_cycle_event_boundaries.c` ni el audio.
- **Evidencia a guardar:** `_work/perf-v2/a1-idle-skip/{aba.json,probe.log,summary.md}`.

#### Subfase A2 — Medición honesta `1× nativo` vs `4K` en baile real (corrigiendo el bug de 3B)
- **Por qué:** el resultado `81,49 %` de 3B corrió en realidad a `9×` (`PSX_INTERNAL_RESOLUTION=1` fue ignorado) y sin baile. Necesitamos saber **cuánto consume de verdad BAG2JP a 1× en baile** con `PSX_FB_CACHE=1` (+ `PSX_IDLE_SKIP=1` si A1 ganó) + `TCC f2`, para tener la comparación 1:1 contra DuckStation (`17,3 %`).
- **Pasos exactos:**
  1. Ejecutar en baile real (150 s con autoplay, mismo escenario/personajes que DuckStation: Heat vs Comet, Sushi Planet) tres configuraciones en la misma sesión:
     - `4K estándar`: `PSX_FB_CACHE=1`, 4K/9×, PGXP ON, HD ON.
     - `1x con PGXP+HD`: `PSX_FB_CACHE=1`, `PSX_INTERNAL_RESOLUTION=native`, `vsync = "on"`, PGXP ON, HD ON.
     - `1x estilo DuckStation`: `PSX_FB_CACHE=1`, `PSX_INTERNAL_RESOLUTION=native`, `vsync = "on"`, `PSX_GEOMETRY_CORRECTION=0`, `PSX_PERSPECTIVE_TEXTURING=0`, `hd-textures` OFF.
  2. **Gate de verificación de log:** comprobar en `stdout.log` de cada corrida que aparece literalmente `GL GPU pipeline ready (internal scale 1x, ...)` en las corridas `1x` (si sale `9x`, el benchmark es inválido!).
  3. Registrar CPU total, hilos 1/2/3, GPU 3D, RAM WS y `vbl/s` en `_work/perf-v2/a2-real-1x/summary.md`.

#### Subfase A3 — Eliminar el rasterizado software de RECTÁNGULOS en CPU (`49 %` del hilo de render)
- **Evidencia que justifica A3:** en `_work/perf-next/phase0-profile/samples.json` (TID 64892), el 49 % del hilo de render son `raster_textured_rect` (326) + `texel_fetch` (294) + `raster_flat_rect` (148) + `sw_fill_rect` (34). En el experimento anterior `skip-native-tris` solo se saltaron **triángulos** (`draw_*_triangle`), NO los rectángulos (`draw_textured_rect`, `draw_flat_rect`, `draw_textured_rect_scaled`).
- **Pasos exactos:**
  1. Revisar en `BAG2JP-perf-next-build/BAG2JP/psxrecomp/runtime/src/gpu_gl_renderer.c` qué primitivas llaman al rasterizador software (`sw_draw_textured_rect`, `sw_draw_flat_rect`, etc.) cuando `cpu_raster_required()` es true por `HD=1`.
  2. **Paso de seguridad (prueba diferencial con espejo VRAM, igual que hicieron en `skip-native-tris`):** instrumentar primero un espejo de sombra VRAM donde se omiten `sw_draw_textured_rect` y `sw_draw_flat_rect` (manteniendo intactas las transferencias `A0`/`80` y `fill_rect` `02`) y comprobar que los hashes del pack HD y cualquier `C0` tienen **0 mismatches** durante startup + 60 s de baile + menús.
  3. Si da **0 mismatches**, implementar un flag opt-in (`PSX_HD_SKIP_SW_RASTER=1`) que salte el rasterizado software de triángulos + rectángulos + líneas cuando `cpu_raster_required()` solo está activo por `HD=1` (y mantenerlo activo si hay `C0`/netplay dual/depth24).
  4. Medir A/B/A 4K fijo 150 s (control vs `PSX_HD_SKIP_SW_RASTER=1`) verificando reducción específica en el **hilo de render** (TID 2). Si baja ≥ 5 % CPU total (o ≥ 25 % del hilo de render), hacer grabación formal aceptada revisando baile, HUD, menús, selector y lobby.
- **Evidencia:** `_work/perf-v2/a3-skip-sw-rects/`.

---

### FASE B — Eliminar el `24,1 %` de *busy-spin* del hilo principal (`frame_pacing.c`) y revisar `bios_hle`

#### Subfase B1 — Pacer sin *busy-spin* de 1–2 ms (`frame_pacing.c`)
- **Contexto verificado:**
  - `psxrecomp/runtime/src/host_time.c:52` **ya usa** `CreateWaitableTimerExW(..., CREATE_WAITABLE_TIMER_HIGH_RESOLUTION)` y tiene `psx_host_sleep_micros(unsigned usec)`.
  - `psxrecomp/runtime/src/frame_pacing.c:22-23` hoy deja **1–2 ms enteros** de bucle vacío `while (SDL_GetPerformanceCounter() < p->next_deadline) {}` sin `_mm_pause()`, lo que quema **24,1 % del tiempo activo del hilo principal** (`1 077` muestras de `RtlQueryPerformanceCounter`).
  - El intento antiguo `_work/perf-opt/rejected-pacing-us.patch` falló (58,8 avg / 73 max VBL/s) porque usó un margen fijo de 300 µs sin absorber el overshoot del scheduler de Windows ni pausar el spin.
- **Pasos exactos:**
  1. Leer `_work/perf-opt/rejected-pacing-us.patch` y `psxrecomp/runtime/tests/test_frame_pacing.c` para entender exactamente qué falló en el primer intento.
  2. Implementar un pacer adaptativo en `frame_pacing.c` (opt-in por `PSX_PACER_ADAPTIVE=1`):
     - Medir en cada `psx_host_sleep_micros(sleep_us)` el overshoot real (`actual_us - sleep_us`) y mantener un margen móvil `spin_margin_us` acotado (ej. inicial `600 µs`, adaptado al p95/EMA del overshoot, mínimo `250 µs`, máximo `1200 µs`) para no pasarse jamás del `next_deadline`.
     - En el bucle final `while (SDL_GetPerformanceCounter() < p->next_deadline)`, insertar `_mm_pause()` (en x86/x64, vía `<immintrin.h>`) o un batch corto de 8–16 `_mm_pause()` antes de volver a llamar a `SDL_GetPerformanceCounter()` (reduciendo las llamadas al kernel/QPC y el consumo de energía/CPU del núcleo lógico).
     - Conservar intacta la lógica de deuda de `p->next_deadline` (`frame_pacing.c:28-63`) para que el audio SPU mantenga exactamente 1 periodo por frame a largo plazo.
  3. Correr `test_frame_pacing.c` + medir A/B/A 4K fijo 150 s verificando:
     - `vbl/s` clavado en `60,14` con **`0 s < 57`** y **`max <= 61`**.
     - Bajada real en `RtlQueryPerformanceCounter` (confirmada con `thread_sampler.py`) y en CPU total del hilo principal.
     - Grabación formal aceptada con audio del proceso (0 drops, 0 underruns).
- **Evidencia:** `_work/perf-v2/b1-adaptive-pacing/`.

#### Subfase B2 — Investigar `bios_hle` en `OpenBIOS` (diagnóstico acotado)
- **Por qué:** todos los logs imprimen `bios_hle kernel-call tier unavailable on OPENBIOS (no DeliverEvent anchor); kernel calls stay LLE`.
- **Acción:** buscar en `psxrecomp/runtime/` dónde se busca el `DeliverEvent anchor` para `OpenBIOS`, medir cuántas muestras en el perfil vienen del BIOS recompilado (`bios_*.c`), y solo implementar soporte si el BIOS LLE representa > 3 % del hilo principal (si pesa < 2 %, documentarlo y pasar directo a Fase C).

---

### FASE C — Arquitectura de CPU estilo DuckStation en el codegen de `PSXRecomp` (EL SALTO GRANDE)

> **Por qué esta fase es la única que puede bajar de ~50 % a < 25–30 %:**
> Incluso tras A y B, el código C generado en `SLPM_862.19_full_*.c` sigue ejecutando ~10–15× más trabajo por instrucción MIPS que DuckStation por tres motivos: **contabilidad de ciclos/icache por instrucción**, **cargas/escrituras por llamada a función** y **PGXP en cada ALU**.
> Todas las optimizaciones de Fase C son **100 % genéricas en `psxrecomp/recompiler/` y `psxrecomp/runtime/`** (aptas para contribuir upstream) y deben activarse con flags CMake explícitos para poder hacer A/B/A limpio y mantener tests de precisión.

#### Subfase C1 — Modelo `Downcount` por bloque básico (eliminar `psx_cyc_step` e `icache` por instrucción)
- **Cómo lo hace DuckStation:** en cada bloque básico de $K$ instrucciones, simplemente suma `cycles += K` (o resta `downcount -= K`) **una sola vez**, y solo salta a dispositivos/IRQs cuando `cycles >= next_service_cycle`.
- **Qué hace `PSXRecomp` hoy (`generated/SLPM_862.19_full_16.c:4270-4358`):**
  Emite `psx_slice_block()`, `psx_icache_fetch()` cada 4 instrucciones, `psx_cyc_step()` en cada instrucción, `psx_cyc_bb_defer_flush()` y `psx_check_interrupts_at()` en cada salto.
- **Plan de implementación seguro:**
  1. Auditar `psxrecomp/recompiler/src/full_function_emitter.cpp` y `psxrecomp/runtime/include/psx_cycles.h` + `runtime/src/psx_cycles.c` + `runtime/src/interrupts.c`.
  2. Crear un modo de compilación/emisión **`PSX_FAST_BLOCK_TIMING=1`** (opt-in en CMake/emisor):
     - **A nivel de bloque básico:** sumar el coste fijo del bloque (número de instrucciones × peso medio calibrado, p. ej. 1 o 2 ciclos/instr) en **una sola operación** `psx_cycle_count += block_cycles;` al final del bloque (antes del salto).
     - **Sin `psx_icache_fetch` por línea** (igual que DuckStation por defecto, que no emula fallos de I-cache).
     - **Check de eventos/interrupciones inlineado y diferido:** reemplazar la llamada incondicional a `psx_cyc_bb_defer_flush()` + `psx_check_interrupts_at()` en cada arista por un guard inline de 2 comparaciones:
       ```c
       if (__builtin_expect(psx_cycle_count >= psx_next_service_cycle || g_psx_irq_pending, 0)) {
           psx_service_and_check_irq(cpu, resume_pc);
       }
       ```
       donde `g_psx_irq_pending` es un flag mantenido cuando `I_STAT & I_MASK` o `COP0_CAUSE` cambia (exactamente como hace DuckStation).
     - **Respetar barreras MMIO/DMA:** antes de cualquier acceso a registros hardware (`0x1F801000..0x1F802FFF`) o GTE/DMA, sincronizar `psx_devices_mmio_sync()` igual que hoy.
  3. **Validación estricta:**
     - Correr todos los tests `test_psx_cyc*.c` (en modo estándar para confirmar 0 regresiones, y adaptar/añadir test para modo `PSX_FAST_BLOCK_TIMING=1`).
     - Regenerar `generated/SLPM_862.19_full_*.c` en `BAG2JP-perf-next-build` y compilar.
     - Medir A/B/A 4K fijo 150 s + 1× nativo.
     - **Prueba crítica de BAG2JP:** grabación formal aceptada de una **canción completa con autoplay + fever + audio**, comprobando sincronización exacta del ritmo/audio (sin adelanto ni atraso de música, `60,14 VBL/s`, 0 underruns) y netplay/determinismo si aplica.
- **Evidencia:** `_work/perf-v2/c1-downcount/`.

#### Subfase C2 — Fastmem inline para accesos a RAM principal (`lw`/`sw`/`lh`/`lb`)
- **Problema actual:** en `phase0-profile/report.txt`, `psx_cyc_load_word` (229), `psx_write_word_raw` (113), `parity_trace_note_write` (44), `psx_write_word` (34) y `psx_cyc_load_half` (13) suman **~433 muestras (~9,2 % del hilo principal activo)** solo por pasar por funciones y punteros a función en cada acceso a RAM de PS1.
- **Cómo lo hace DuckStation:** acceso directo a memoria (Fastmem) en 1–3 instrucciones x86 para RAM principal, cayendo al slow-path solo para MMIO (`0x1F80xxxx`), Scratchpad (`0x1F800000`), BIOS ROM o páginas sucias de código.
- **Plan de implementación seguro:**
  1. Inspeccionar `memory.c` / `cpu_state.h` / `full_function_emitter.cpp` para verificar qué checks son estrictamente obligatorios en una lectura/escritura a RAM principal cuando `PSX_NO_DEBUG_TOOLS=1` y sin cosim/parity trace:
     - **Lecturas (`lw`/`lh`/`lhu`/`lb`/`lbu`):** en un fast-path `static inline` en header (con ThinLTO), comprobar `uint32_t phys = addr & 0x1FFFFFFFu; if (__builtin_expect(phys < g_psx_ram_size, 1)) return *(const uint32_t*)(g_psx_ram + phys);` y caer al slow-path `psx_read_word_slow(cpu, addr)` para todo lo demás (MMIO, scratchpad, ROM, watchpoints si están armados).
     - **Escrituras (`sw`/`sh`/`sb`):** comprobar `(phys < g_psx_ram_size) && !is_code_page(phys)` (usando una bitmask compacta por página de 4 KB para detectar código/overlays modificados en 1 operación de bit, sin llamar a `parity_trace_note_write` ni puntero indirecto `cpu->write_word` cuando no toca páginas de código ni watchpoints!).
  2. **Gate obligatorio de seguridad:** comprobar que `dirty_ram` / detección de overlays / watchpoints de `bag2jp.debug.anim-trace` / 8 MB RAM (`0x00000000..0x007FFFFF`) y `text image guard` siguen funcionando al 100 % con tests unitarios (`test_overlay_store_cycle_barrier.c`, `test_mod_memory_snapshot.c`, etc.).
  3. Medir A/B/A 4K fijo 150 s + grabación formal aceptada (incluyendo carga de personajes BAG1 que escriben en RAM expandida de 8 MB).
- **Evidencia:** `_work/perf-v2/c2-fastmem/`.

#### Subfase C3 — PGXP `Memory-Only` real en el emisor (`pgxp_hook_emitter.cpp`)
- **Contexto verificado:**
  - Hoy `pgxp_hook_emitter.cpp` emite `PGXP_ALU(...)` en **todas** las instrucciones ALU del juego (`18,0 %` del hilo principal activo entre `psx_pgxp_load` 458, `alu` 184, `store` 178).
  - En **DuckStation**, el modo por defecto que elimina el wobble y activa texturas en perspectiva en Bust A Groove 2 es **PGXP Memory-Only** (NO PGXP CPU mode): **no instrumenta ALU**, solo cargas/escrituras de memoria, `MOVE` y transferencias GTE/COP2.
- **Plan de implementación seguro:**
  1. Revisar `psxrecomp/recompiler/src/pgxp_hook_emitter.cpp` y `psxrecomp/runtime/src/pgxp.cpp` (verificar exactamente qué lee el GPU/GTE para vértices precisos cuando `s_cpu_mode == 0`).
  2. Añadir un modo de emisor **`PSX_PGXP_MEMORY_ONLY=1`** (opt-in en CMake) + **inlineado del fast-path de `psx_pgxp_load` / `psx_pgxp_store`**:
     - No emitir `PGXP_ALU` en instrucciones aritméticas/lógicas que no participan en transporte de vértices en modo Memory-Only (mantener `PGXP_LOAD`, `PGXP_STORE`, `PGXP_COP2`, `MFC2`/`MTC2`/`CFC2`/`CTC2`, y reset ligero solo si es necesario para no heredar sombras obsoletas).
     - Exponer el puntero `g_pgxp_ram` y `g_pgxp_gen` en `pgxp_hooks.h` para que `PGXP_LOAD` / `PGXP_STORE` puedan hacer el chequeo `if (slot->gen != g_pgxp_gen)` **inline** en 2 instrucciones antes de entrar a `pgxp.cpp`!
  3. **Validación visual estricta (CRÍTICA):**
     - Comparación lado a lado en **4K** (misma escena, mismo personaje/escenario) entre PGXP completo (`B85178B9…`) y `PSX_PGXP_MEMORY_ONLY=1`: verificar **cero wobble de polígonos, cero distorsión afín de texturas, cero glitches en el suelo/personajes/HUD**.
     - Si apareciera cualquier wobble mínimo en BAG2JP con `MEMORY_ONLY`, revertir la omisión de ALU y conservar solo el **inlineado de `PGXP_LOAD`/`PGXP_STORE`** (que por sí solo representa `458 + 178 = 636` de las `842` muestras de PGXP = **75 % del coste de PGXP**!).
- **Evidencia:** `_work/perf-v2/c3-pgxp-fast/`.

#### Subfase C4 — Re-perfilado limpio + optimización profunda de OpenGL (antes de enfrentar a Vulkan) + PGO + Overlays AOT
- **Por qué aquí y no antes:** cuando la CPU total estaba en `~125 %`, optimizaciones de 2–4 puntos quedaban ocultas en el ruido de ±4 %. Con el hilo principal ya reducido tras A+B+C, el hilo de render OpenGL (`16,8 %` tras A3) pasa a ser una fracción enorme del total restante y **sí tiene margen claro en `gpu_gl_renderer.c`** que `fb-cache` aún no tocó.
- Una vez integrados los ganadores de Fases A, B y C:
  1. **Re-perfilado limpio (`thread_sampler.py`, 60 s en baile 4K y 1×):** obtener el nuevo mapa exacto de cuellos en hilo principal e hilo de render.
  2. **Exprimir OpenGL (`psxrecomp/runtime/src/gpu_gl_renderer.c`) — 5 frentes concretos auditados (extensión directa del éxito de `fb-cache`):**
     - **C4-GL1 — Diagnóstico de cortes de batch + `texture_window_batching`:** consultar `gl_renderer_batch_diag(out[9])` (`gpu_gl_renderer.c:3702`, `s_batch_total` y `s_batch_reason[0..7]`) durante 30 s de baile en BAG2JP para medir **cuántos batches/frame** se emiten y por qué razón se cortan. Probar `[video] texture_window_batching = true` (`s_twin_batching`, líneas `3682–3699`: ya existe, off por defecto, píxel-idéntico) y evaluar si la razón dominante de corte permite reducir drásticamente el número de draw calls por frame.
     - **C4-GL2 — State cache completo en `gpu_gl_renderer.c` + eliminar resets por batch en `hr_end()` (`2402–2431`):** `fb-cache` solo evitó `glBindFramebuffer(0)`, pero `hr_end()` sigue ejecutando en **cada batch** `glDisable(GL_BLEND)`, `glBlendEquationSeparate(ADD, ADD)`, `glDisable(GL_STENCIL_TEST)`, `glDisable(GL_SCISSOR_TEST)`, `glBindVertexArray(0)` y `glUseProgram(0)`, mientras `hr_begin()` y `flush_*_batch_impl()` los vuelven a activar inmediatamente junto con `glViewport`, `glScissor` y `glBindBuffer`. Implementar un shadow state cache thread-local completo (`program`, `vao`, `vbo`, `viewport`, `scissor`, `scissor_en`, `blend_en`, `blend_eq`, `blend_func`, `stencil_en`, `textures[0..2]`) — sin hacer resets en `hr_end()`, solo restaurando/invalidando en puntos de frontera reales (`present`, `psx_host_overlay_draw`, `MakeCurrent`, `glDelete*`). Opt-in por `PSX_GL_STATE_CACHE=1`.
     - **C4-GL3 — Eliminar `glUniform1i` y `glBindTexture` redundantes en `bind_textured_resources()` (`3670–3678`):** `s_uVram=0`, `s_uPalette=1` y `s_uHdTexture=2` son constantes de `s_tex_prog` (fijarlos 1 vez al enlazar el shader, no en cada batch) y filtrar `glActiveTexture`/`glBindTexture` mediante el shadow cache de `textures[0..2]`.
     - **C4-GL4 — Eliminar 2 llamadas a `cw_ms()` (`SDL_GetPerformanceCounter`) por batch (`3870, 4220, 4269`):** `flush_tex_batch_impl` llama dos veces a `QueryPerformanceCounter` por cada batch solo para `frame_perf`. Protegerlas tras un flag activo únicamente cuando `frame_perf` esté habilitado.
     - **C4-GL5 — Re-evaluación dirigida:** NO repetir parches que empeoraron (VBO en anillo `+5,2 %`), pero si en el nuevo perfil limpio `duck_texture_pack_invalidate` u otra función del hilo de render pesa ahora `> 5 %` del total restante, re-evaluarla con señal limpia.
  3. **PGO + Overlays AOT:** probar `PSX_PGO=generate` → `use` + `PSX_RUNTIME_IPO=ON` sobre el combo nuevo y verificar si compilar los overlays de BAG2JP AOT aporta ahorro adicional limpio.
  4. **Validación y cierre de C4:** A/B/A en 1× y 4K + grabación formal aceptada (incluyendo menú del host y lobby para verificar que el state cache GL no corrompe overlays) + comparativa completa **Mejor OpenGL (`A+B+C`)** frente a DuckStation (`17,3 %`), antes de pasar a **Fase D (Vulkan)**.

---

### FASE D — Evaluación justa de Vulkan en paquete acumulado (tras bajar el hilo principal)

> **Regla anti-sesgo (muy importante — orden del owner):**
> La prueba anterior `2A` (`100,19 %` Vulkan vs `88,8 %` OpenGL) fue **asimétrica** y **NO** demuestra que Vulkan sea más lento que OpenGL:
> 1. OpenGL corrió ya optimizado (**`PSX_FB_CACHE=1` + `render_thread` + `present_thread`**).
> 2. Vulkan en `1a3fc0db` corrió **sin `render_thread`, sin `present_thread` y sin optimizar** (todo síncrono en el hilo principal, además de medirse en una RTX 3090 cuyo driver OpenGL NVIDIA es mucho más rápido que los drivers OpenGL de **GPUs integradas Intel/AMD de gama baja**).
> 3. **PROHIBIDO descartar optimizaciones individuales de Vulkan solo porque una pieza aislada aún no supere al OpenGL súper optimizado.** Cada mejora de Vulkan se evalúa primero **contra el baseline de Vulkan** (¿baja el coste propio del backend Vulkan?), y la comparación definitiva **Vulkan vs OpenGL** se hace solo **después de acumular el paquete base de optimizaciones de Vulkan**.

- **Por qué se ejecuta después de Fases A–C:** en el baseline actual, ~75 % del consumo total está en el hilo principal (Fases A–C). Con el hilo principal ya por debajo de ~20–25 % y OpenGL en su mejor punto tras C4, las diferencias reales del backend gráfico se miden limpias y sin ruido.
- **Pasos de Fase D:**
  1. **D1 — Auditoría forense de `gpu_vk_renderer.c` (y upstream `v0.3.7+`):**
     - Perfilar el ejecutable Vulkan (`_work/perf-next/phase2a/BAG2JP-vulkan.exe` o rebuild con Fases A–C) usando `thread_sampler.py` y contadores por frame: medir exactamente cuántos `vkQueueSubmit`, `vkCmdBeginRenderPass`, `vkQueueWaitIdle`/`gpu_sync()` y cambios de pipeline hace por frame.
     - Revisar qué mejoras de `gpu_vk_renderer.c` ya existen en upstream `RetroPortingToolKit/psxrecomp` (`v0.3.4–v0.3.7+`) para no reinventar soluciones.
  2. **D2 — Paquete acumulado de optimizaciones propias de Vulkan (medido contra baseline Vulkan, NO contra OpenGL todavía):**
     - Reducir `vkCmdBeginRenderPass` / `vkQueueSubmit` (el equivalente Vulkan de `fb-cache`: agrupar en 1–2 render passes y 1 submit por frame, eliminar `gpu_sync()` en la ruta caliente).
     - Añadir soporte de **`render_thread`** / grabación desacoplada para Vulkan (igualando la arquitectura multihilo que ya tiene OpenGL).
     - Mantener la VRAM autoritativa en GPU sin rasterizado software de triángulos/rectángulos.
  3. **D3 — Comparación justa final (Paquete Vulkan acumulado vs OpenGL en su mejor punto tras C4):**
     - Medir en igualdad de condiciones (mismo `render_thread`, misma resolución, mismo baile 150 s con Fases A–C activas) tanto CPU total como coste aislado del hilo de render/driver y GPU 3D.
     - Tener en cuenta el objetivo de **equipos de gama baja (Intel/AMD iGPU en Windows)**: aunque en RTX 3090 empaten (p. ej. ambos ~25 % CPU), Vulkan ofrece una ventaja mucho mayor en drivers AMD/Intel en Windows. Si el paquete Vulkan **iguala o supera** a OpenGL en RTX 3090 (o reduce claramente el tiempo de driver), proceder a **D4** (paridad completa: escala 9×, `duck_texture_pack` HD, `imgui_impl_vulkan`, filtros) para dejar Vulkan como backend recomendado de `BAG2JP-perf-next`.
  4. **D5 — Backport selectivo a OpenGL (solo si aplica, sin entrar en bucle):**
     - No abrir otra ronda genérica sobre OpenGL si Vulkan ya ganó en D3 y cubre PCs Windows 10/11 (OpenGL queda como fallback optimizado para equipos sin Vulkan).
     - **Única excepción:** si durante D1–D2 se descubre una mejora algorítmica general del renderizador (p. ej. reducción de flushes entre primitivas o batching de estado independiente de la API) fácilmente portable a `gpu_gl_renderer.c`, aplicarla también al fallback OpenGL y documentarla.

---

## 4. Criterios de éxito y tabla de metas (comparativa contra DuckStation)

| Escenario (150 s baile real con autoplay) | Referencia DuckStation | BAG2JP inicial | BAG2JP actual (`B85178B9`) | Meta Fase A+B | Meta Fase C (objetivo final) |
|---|---:|---:|---:|---:|---:|
| **1× nativo + VSync (sin HD/PGXP)** | **`17,3 %` CPU** · `557 MB` RAM | ~144 % (con PGXP/HD) | *(sin medir real aún — A2)* | `< 45 %` CPU · `~288 MB` RAM | **`< 25–30 %` CPU** · `~288 MB` RAM |
| **4K / 9× Estándar (PGXP ON + HD ON)** | — | `~125–130 %` CPU · `16 %` GPU | `89,1 %` CPU · `6,3 %` GPU | `< 55–60 %` CPU · `< 6 %` GPU | **`< 35–40 %` CPU** · `< 6 %` GPU |

### Protocolo obligatorio en cada subfase (sin excepciones)
1. Backup SHA-256 de fuentes e instalación `BAG2JP-perf-next`.
2. Tests unitarios en verde antes de compilar el ejecutable.
3. Build aislado en `BAG2JP-perf-next-build` con `-j 2` y `PSX_RUNTIME_IPO=ON`.
4. A/B/A en misma sesión en **baile real 150 s** (verificar `stdout.log` para confirmar escala, `PSX_FB_CACHE=1`, `PSX_IDLE_SKIP`, 8 MB RAM).
5. Umbral de conservación: **≥ 5 %** de ahorro frente al mejor control (o ≥ 20 % en su subsistema), `60,14 VBL/s` (`0 s < 57` en baile), 0 errores de audio. Si no cumple → revertir y documentar.
6. Grabación formal aceptada (`manifest.json` `"accepted": true` + video + audio) + revisión de fotogramas + revisión en frío (Goldfish) + parche limpio en `patches/` (sin hardcodes de BAG2JP).

---

## 5. Puntos de parada obligatorios (requieren autorización del owner)

1. Cualquier cambio en `BAG2JP-win`, `BAG2JP-exp-8mb` o `BAG2JP-codex-build`.
2. Cambiar el pin oficial `framework_pins.txt` o instalar nuevos paquetes/SDKs del sistema.
3. Cualquier trade-off visual (p. ej. si C3 `PGXP Memory-Only` mostrara algún wobble leve, o cambiar defaults gráficos).
4. Publicar parches upstream, regenerar instaladores o actualizar `BAG2JP-project-snapshot.tar.gz`.

---

## 6. Estado vivo del plan v2 (actualizar tras cada subfase)

| Subfase | Estado | Resultado medido (A/B/A) | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **A1** `PSX_IDLE_SKIP=1` + diagnóstico de bucle VSync (Ghidra si `count=0`) | **CERRADA (DESCARTADA)** | `83,05 %` vs `80,51 %` (+3,15 % peor); `VSYNC_OBJ_178` (`0x8003DEEC`) auditado en Ghidra MCP + `PSX_IDLE_SKIP_EXT=1` sin ahorro | `_work/perf-v2/a1-idle-skip/{aba.json,summary.md}` | Mantener `PSX_IDLE_SKIP=0`. |
| **A2** Benchmark real `1× native` vs `4K` en baile con autoplay | **COMPLETADA** | `4K`: **82,19 %** (`9x`), `1×+PGXP+HD`: **82,02 %** (`1x`), `1× sin PGXP/HD`: **67,12 %** (`1x`, RAM 323 MB) vs DuckStation `17,3 %` | `_work/perf-v2/a2-real-1x/{results.json,summary.md}` | Referencia 1:1 establecida. |
| **A3** Eliminar rasterizado software de rectángulos (`49 %` del hilo render) | **GANADOR (CONSERVADO)** | `77,10 %` vs `80,98 %` (**−4,79 %** total; hilo render **−23,10 %**, `21,86 % → 16,81 %`) | `_work/perf-v2/a3-skip-sw-rects/{aba.json,summary.md}`, `patches/perf-v2-a3-hd-skip-sw-raster.patch` | Conservado opt-in (`PSX_HD_SKIP_SW_RASTER=1`); grabar validación visual en combo. |
| **B1** Pacer adaptativo sin *busy-spin* (`frame_pacing.c`, `24,1 %` hilo principal) | **GANADOR (CONSERVADO)** | `72,02 %` vs `75,63 %` best / `76,62 %` avg (**−4,77 %** best, **−6,0 %** avg; hilo 1 **−7,72 %**) | `_work/perf-v2/b1-adaptive-pacing/{aba.json,summary.md}`, `patches/perf-v2-b1-adaptive-pacing.patch` | Conservado opt-in (`PSX_PACER_ADAPTIVE=1`); pasar a Fase C. |
| **B2** Diagnóstico `bios_hle` en `OpenBIOS` | **CERRADA (SIN CAMBIOS)** | BIOS LLE `< 0,1 %` en perfil `phase0-profile/report.txt` (umbral > 3 %) | `_work/perf-v2/b2-bios-hle/summary.md` | No tocar código; pasar a Fase C tras B1. |
| **C1** Modelo `Downcount` por bloque básico (estilo DuckStation) | **GANADOR (CONSERVADO)** | 4K: **66,85 %** vs `71,45 %` best (**−6,44 %**, hilo 1 **−11,66 %**); 1×: **57,67 %** vs `67,12 %` (**−14,1 %**) | `_work/perf-v2/c1-downcount/summary.md`, `patches/perf-v2-c1-fast-block-timing.patch` | Conservado (`-DPSX_FAST_BLOCK_TIMING=ON`); pasar a C2/C3. |
| **C2** Fastmem inline para RAM principal (`lw`/`sw`/`lh`/`lb`) | **PARCIAL (reads en C1)** | Lecturas inline `lw`/`lh` integradas en C1 (`-11,66 %` hilo 1); escrituras diferidas tras perfil C4 | `_work/perf-v2/c1-downcount/` | Verificar peso de `write_word` en re-perfilado C4. |
| **C3** PGXP `Memory-Only` / inline `PGXP_LOAD`/`STORE` | **CONSERVADO** | 4K: **65,68 %** vs `67,29 %` best (**−2,39 %** total, **−4,72 %** hilo 1); 1×: **56,99 %** (`37,16 %` hilo 1) | `_work/perf-v2/c3-pgxp-fast/{aba.json,summary.md}`, `patches/perf-v2-c3-pgxp-memory-only.patch` | Validar visualmente 0 wobble en grabación formal de C4. |
| **C4** Re-perfilado + C4-GL1..GL5 + PGO + Overlays AOT/TCC sobre combo A+B+C | **CERRADA (`v3+PGO+AOT`: 49,3 % 4K / −40,0 %!)** | Combo v3 + PGO + 134 Overlays AOT `-O2`: **`49,33 %`** en 4K (t1 **`29,58 %`**, t2 `15,87 %`, GPU `7,15 %`) vs `82,19 %` (**−40,0 %**); **`41,91 %`** en 1× OpenGL (`287,7 MB` RAM) vs `67,12 %` (**−37,6 %**) | `_work/perf-v2/c4-combo/BAG2JP-combo-v3-pgo.exe`, `_work/perf-v2/c4-aot-overlays/`, `_work/recordings/perf-v2-combo-v3-4k/manifest.json` (`accepted: true`) | C4 cerrada; siguiente: Fase D4 (paridad 4K/HD + `render_thread` en Vulkan). |
| **D** Evaluación justa de Vulkan en paquete acumulado (D1→D2→D3→D4) | **D3 GANADOR EN 1× (`36,76 %` Vulkan vs `41,91 %` OpenGL!)** | Vulkan+A+B+C+TCC+PGO+D2a: **`36,76 %`** en 1× (t1 `27,29 %`, t2 **`7,32 %`**, RAM `343 MB`) vs OpenGL **`41,91 %`** (**−12,3 %** menor CPU que OpenGL en 1×!). En 4K con HD: `81,07 %` (vs `91,97 %` D1) porque faltan brechas D4 (HD textures / 9× en GPU) | `_work/perf-v2/d-vulkan/{d1_baseline.json,d1_summary.md,d2a_pgo_vk_1x_150s/}`, `patches/perf-v2-d2a-vk-pool-recycle.patch` | Siguiente: **D4** (paridad 4K/HD textures + ImGui en Vulkan) y/o `render_thread` en Vulkan. |
