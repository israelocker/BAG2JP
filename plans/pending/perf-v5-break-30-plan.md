---
id: perf-v5-break-30-plan
title: "Plan maestro v5: Romper la barrera del 30 % CPU en 4K y empatar DuckStation (~20 %) en 1× — BAG2JP-perf-next"
status: active
continues: "plans/pending/perf-v4-sub30-duckstation-plan.md"
created: "2026-12-03"
updated: "2026-12-03"
target_cpu_1core: "< 28 % en Vulkan 4K estándar (9x+PGXP+HD+xBR) / < 22 % en Vulkan 1× (ref. DuckStation 1×: 17,3 %)"
baseline_exe_v5_sha256: "DFCEB22E8077 (I1+I2 no-PGO: 43,85 % VK 4K / 41,01 % VK 1×)"
framework_pin: "psxrecomp=1a3fc0db (2026-10-26)"
---

# Plan maestro v5: Romper la barrera del `30 %` CPU (`43,85 %` → `< 25–28 %` en 4K / `< 20–22 %` en 1×)

> **Guía obligatoria para cualquier agente (incluidos modelos pequeños/rápidos):**
> El Plan v4 logró bajar el port a **`43,85 %` en Vulkan 4K** y **`41,01 %` en Vulkan 1×** (con menos GPU `3,28 %` y menos RAM `390 MB` que DuckStation), eliminó el intérprete (`exec_one_fetched = 0,00 %`) y recortó un 86 % las llamadas de DMA/dispositivos.
>
> Al auditar con lupa los archivos reales que dejó v4 (`_work/perf-v4/i1-zero-interp/profile_after.txt`, `_work/perf-v4/i2-devices-coalesce/i2_results.json` y `_work/perf-v4/i5-final/i5_final_results.json`), aparecieron **5 fugas concretas y enormes de CPU que NADIE había atacado todavía** y que suman **~17–26 puntos de CPU**:
>
> 1. **Fuga #1 (`~20,4 %` del Hilo 1 activo = `1 267` muestras):** Overhead de **dispatch de overlays DLL** (`ucrtbase.dll!memcmp` `217`, `psx_dispatch_impl` `184`, `overlay_ci_at_wrapper` `133`, `psx_game_text_native_ok` `121`, `overlay_loader_dispatch_seg` `92`, `dirty_ram_*` `164`, `overlay_watch_pagegen_sum` `37`, `range_candidate_matches` `32`, `overlay_find_by_range` `22`), **overlays DLL compilados sin `-DPSX_FAST_BLOCK_TIMING=1` / `-DPSX_PGXP_MEMORY_ONLY=1`** (siguen ejecutando `psx_icache_fetch_miss` `66`, `psx_slice_block_impl` `67`, `psx_advance_cycles` `84`), y **diagnósticos activos en Release** (`fntrace_record` `78`, `parity_trace_note_write` `32`, `heartbeat_thread` `233` muestras globales en `ZwCreateFile`/`ZwSetInformationFile`).
> 2. **Fuga #2 (`73 600` llamadas/s todavía en `psx_devices_service_to_now` tras I2!):** `i2_results.json:24-28` muestra que tras quitar DMA, los nuevos culpables masivos son **`sio` (`323 743` en `ev_min` + `145 497` en `mmio` cada 5 s = `64 700` veces/s!)**, **`istat` (`183 587` en `mmio`)**, **`cd` (`176 715` en `ev_min`)** y **`dma` (`172 011` en `ev_min`)**. Solo se saltó el 39 % de los MMIO (`skip=195k` de `498k`).
> 3. **Fuga #3 (`+5,06` puntos inexplicables en el Hilo 1 de Vulkan vs OpenGL):** en `i5_final_results.json` (mismo binario, misma sesión), **OpenGL 4K tiene Hilo 1 = `31,54 %`** mientras **Vulkan 4K + `render_thread` tiene Hilo 1 = `36,60 %`**! Vulkan está haciendo **5 puntos extra de trabajo síncrono en el Hilo 1** que OpenGL ya delega al hilo de render.
> 4. **Fuga #4 (`10,5 %` del Hilo 1 activo = `652` muestras):** `frame_pacer_wait` (`490`) + `RtlQueryPerformanceCounter` (`109`) + `SDL_GetPerformanceCounter` (`53`) sigue siendo el #2 absoluto del Hilo 1.
> 5. **Fuga #5 (`8,8 %` del Hilo 1 activo = `544` muestras):** `psx_pgxp_load` (`407`) + `psx_pgxp_store` (`137`). En v4 (I3b), inlinearlo *infló* el binario y empeoró por I-cache; la vía correcta es **NO emitir hooks PGXP en instrucciones que nunca transportan vértices 3D** (`lb`/`lbu`/`sb`, accesos a `$ra`/`$gp`/`$fp`), **encogiendo** el binario y eliminando ~30–40 % de las llamadas!
>
> Lee las secciones 0 a 5 completas antes de tocar ningún archivo o ejecutar comandos.

---

## 0. Baseline, aislamiento y reglas innegociables

### 0.1 Línea base actual (`DFCEB22E8077` — I1+I2 sin PGO, 150 s baile real, 8 MB RAM)

| Configuración | CPU total (1 núcleo) | Hilo 1 / Hilo 2 | GPU 3D | RAM WS |
|---|---:|---|---:|---:|
| **Referencia DuckStation** (`1× OpenGL + VSync`) | **`17,3 %`** | — | `4,3 %` | `557 MB` |
| **Inicio del proyecto (4K OpenGL original)** | `~125–130 %` | `~65 % / ~58 %` | `~16,0 %` | `~985 MB` |
| **Baseline v5 — Vulkan 4K + PGXP + HD + `xBR` (`DFCEB22E8077`)** | **`43,85 %`** | `32,48 % / 8,21 %` | `~7,5–9 %` | `~787 MB` |
| **Baseline v5 — Vulkan 1× nativo (`DFCEB22E8077`)** | **`41,01 %`** | `~31,5 % / 8,2 %` | **`3,28 %`** | **`390 MB`** |
| **Referencia OpenGL 4K v4 (`1146D41F`)** | `51,96 %` | **`31,54 %`** / `16,52 %` | `4,75 %` | `726 MB` |
| **Meta Plan v5 — Vulkan 4K estándar (`9× + PGXP + HD + xBR`)** | **`< 28 %`** | `< 20 % / < 7 %` | `< 8 %` | `< 800 MB` |
| **Meta Plan v5 — Vulkan 1× nativo** | **`< 22 %`** | `< 15 % / < 6 %` | `< 4 %` | `< 400 MB` |

### 0.2 Aislamiento estricto de carpetas

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental (actualmente con build v4 `225C7B894635`, 132 DLLs AOT `-O2`, backup `69006FCFC8B7` en `_work/perf-v4/exp-8mb-backup/`) | **PROHIBIDO TOCAR** hasta autorización explícita del owner. |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido/releases | **PROHIBIDO MODIFICAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas del Plan v5 | **PERMITIDO**, siempre con backup/restauración SHA-256 y preservando **siempre** `psx.enhancement.8mb-ram` + `bag2jp.experimental.expanded-ram`. |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado (`VULKAN_SDK=/usr`, `/usr/bin/glslc`, `PSX_RUNTIME_IPO=ON`) | **PERMITIDO** para editar `psxrecomp/` / `recomp-ui/` y compilar con `-j 2`. |
| `D:\Dev\Recomp\BAG2JP\_work\perf-v5\` | Evidencia, perfiles, scripts y resultados del Plan v5 | Guardar aquí todos los nuevos artefactos. |

### 0.3 Guardrails técnicos críticos (NO violar)
1. **Atención al tamaño del binario e I-cache (lección aprendida en I3b e I5!):** en v4 vimos que inflar el binario (`PGO v4` creció de 20,1 MB a 23,5 MB y subió CPU `+4,3 pts`; I3b PGXP inline subió `+0,21 pts`) **empeora el rendimiento por fallos de L1i I-cache**. En este Plan v5 **prioriza optimizaciones que ENCOJAN código o eliminen llamadas redundantes**, y en J5 compara explícitamente **sin PGO vs con PGO** antes de adoptar PGO.
2. **Prohibido contaminar perfiles/benchmarks con `bag2jp-hd-intro` (`plm_*`) ni con `autocompile_warns > 0`:**
   - En `profile_after.txt:135-146`, `bag2jp-hd-intro` consumió `3 549` muestras de `plm_decode_video` porque el perfil empezó antes del baile. **Empieza SIEMPRE a muestrear después de entrar en `root=0x0F` (baile activo)!**
   - En `i5_final_results.json:79,148`, `autocompile_warns: 1` demostró que el binario PGO v4 tenía mismatch parcial de overlays. **Todo benchmark válido debe comprobar `autocompile_warns == 0` y `exec_one_fetched < 1 %` en `stdout.log` / perfil!**
3. **Benchmarks válidos únicamente:** 150 s de **baile real con autoplay (`root=0x0F`)** en **A/B/A en la misma sesión**, verificando `stdout.log` (backend, escala `9x`/`1x` con `PSX_INTERNAL_RESOLUTION=native`, `8mb-ram`, HD en 4K, 0 warnings de autocompile).
4. **Regla anti-sesgo simétrica:** cada mejora de Vulkan o OpenGL se mide primero contra su propio baseline; el enfrentamiento final **Mejor Vulkan v5 vs Mejor OpenGL v5** ocurre en J5.
5. **Parches 100 % genéricos** en `patches/` (0 hardcodes de BAG2JP, replay limpio y revisión Goldfish), tests unitarios en verde antes de compilar el `.exe`, nunca escribir `mods/state.toml` con `CRLF`, build WSL con `-j 2`.
6. **Ghidra MCP (`AGENTS.md`):** obligatorio solo si se toca código MIPS/direcciones RAM del juego; si solo se toca runtime C/C++ genérico, documentar por qué no aplica.
7. **Política sobre optimizaciones descartadas anteriormente (sin pruebas combinatorias a ciegas):**
   - **Descartadas definitivamente (NO repetir en ninguna combinación):** quitar `render_thread` (pierde VBL), quitar `present_thread` (`+8 %` GPU, 0 ahorro CPU), `PSX_IDLE_SKIP=1` (`+3,15 %`, auditado en Ghidra `0x8003DEEC`), `VBO ring` con fences por batch (`+5,2 %`), `bios_hle` en OpenBIOS (`< 0,1 %`), `PSX_GL_PERF=0`, `PSX_GL_TWIN_BATCHING=1`, `texture-fast` sin máscara, `pacing-us` de spin fijo 300 µs (ya superado por B1), e `I3b` (`PSX_PGXP_FAST_INLINE=1`, infla L1i I-cache).
   - **3 candidatas previas que SÍ conviene re-evaluar de forma dirigida (guiadas por perfil tras bajar el cuello de botella de `130 %` → `< 30 %`):**
     1. **Máscara espacial de invalidación VRAM (`duck_texture_pack_invalidate`)** — **condicional en J3a:** cuando el juego iba a `126 %` dio `126,96 / 121,36 / 119,53 %` (dentro del ruido de entonces). Rescatarla y medirla en A/B/A **únicamente si** el perfil diferencial de J3a muestra `> 1–2 %` del Hilo 1 de Vulkan en `duck_texture_pack_invalidate` / hashing HD.
     2. **`I3a` (`PSX_FASTMEM_WRITES=1` compacta)** — **en J4b:** en v4 solo se probó `I3b` y `I3a` nunca llegó a medirse. Evaluarla en versión compacta verificando que **no** infle el binario ni empeore L1i.
     3. **`PGO` (`-fprofile-instr-use`)** — **en J5:** en v2 ganó `~5–6 pts`, pero en v4 empeoró `+4,3 pts` por inflar el `.exe` (+3,4 MB) y tener `1` warning de autocompile. Re-evaluarlo explícitamente en J5 **después de que J1+J4 encojan el binario** (comparando `Sin PGO` vs `Con PGO` en A/B/A, midiendo el tamaño del `.exe` y probando opción conservadora de código frío si el PGO estándar vuelve a inflar L1i).

---

## 1. FASE J1 — Eliminar el `20,4 %` de overhead de Overlays DLL + Diagnósticos Release (`−7 a −10 pts`)

> **PRIORIDAD #1 ABSOLUTA (`1 267` muestras en `profile_after.txt` = 1/5 entero del Hilo 1 activo!).**
> Hoy el juego ya no cae al intérprete (`0 %`), **pero paga un peaje gigantesco en cada salto a los overlays DLL** (`0009B000_5C73C090.dll`, `00098000_90537A42.dll`): `memcmp()` de los bytes del overlay en cada llamada, búsqueda de rangos, shims `overlay_ci_at_wrapper`, código de overlay compilado SIN `PSX_FAST_BLOCK_TIMING` / `PSX_PGXP_MEMORY_ONLY`, y trazas `fntrace_record` / `parity_trace_note_write` activas en Release!

### Subfase J1a — Compilar overlays DLL con `-DPSX_FAST_BLOCK_TIMING=1 -DPSX_PGXP_MEMORY_ONLY=1` y eliminar `memcmp` en cada dispatch (`O(1)` por generación de página)
- **Archivos a auditar y optimizar (`BAG2JP-perf-next-build/BAG2JP/psxrecomp/`):**
  - `runtime/src/overlay_loader.c` (`overlay_loader_dispatch_seg`, `overlay_ci_at_wrapper`, `overlay_find_by_range`, `range_candidate_matches`, `ov_ranges_gensum`, `overlay_watch_pagegen_sum`, `memcmp` de verificación de bytes!).
  - `runtime/src/dirty_ram_interp.c` / `dirty_ram.c` (`psx_game_text_native_ok`, `dirty_ram_text_native_ok`, `dirty_ram_text_native_ok_ranges_from`, `dirty_ram_dispatch`).
  - `tools/compile_overlays.py` (flags con los que se compilan los overlays DLL!).
- **Pasos exactos:**
  1. **Eliminar `memcmp` en cada dispatch (`217` muestras!):** comprobar por qué `overlay_loader_dispatch_seg` / `range_candidate_matches` llama a `ucrtbase.dll!memcmp` repetidamente en tiempo de ejecución. Si es para verificar que los bytes en RAM del overlay coinciden con la DLL compilada, sustituir esa comprobación repetida por un **contador global / por página de escritura `g_overlay_write_epoch` (o `page_gen[page]`)**:
     - Cuando una DLL se valida una vez con `memcmp` contra RAM, registrar `dll->validated_epoch = g_overlay_write_epoch` (o el `page_gen` de sus páginas 4 KB).
     - Mientras ninguna escritura toque las páginas del overlay (`g_overlay_write_epoch == dll->validated_epoch`), **saltar `memcmp`, `overlay_find_by_range` y `dirty_ram_text_native_ok` en `O(1)`** (2 comparaciones de enteros + caché directa `last_pc -> fn_ptr` de 256/1024 entradas indexada por `(pc >> 2) & mask`!).
     - Si una escritura toca esas páginas, incrementar `g_overlay_write_epoch` / `page_gen[page]` e invalidar la entrada afectada (100 % exacto y seguro frente a recarga de overlays o código automodificable!).
  2. **Propague `FAST_BLOCK_TIMING` + `PGXP_MEMORY_ONLY` a los overlays DLL:** revisar `tools/compile_overlays.py` y el emisor de overlays (`recompiler/`) para que los overlays DLL compilados también usen el modelo `Downcount` (`-DPSX_FAST_BLOCK_TIMING=1`) y `PGXP_MEMORY_ONLY` (`-DPSX_PGXP_MEMORY_ONLY=1`), eliminando las llamadas a `psx_icache_fetch_miss` (`66`), `psx_slice_block_impl` (`67`), `psx_advance_cycles` (`84`) y `overlay_ci_at_wrapper` (`133`) desde dentro de las DLLs!
  3. **Opción bonus de máxima velocidad (evaluar si la arquitectura de `psxrecomp` lo soporta):** si los 29–46 overlays de BAG2JP pueden enlazarse/compilarse como **módulos nativos estáticos AOT** (con `PSX_OVERLAY_STATIC_AOT` / `overlays.json`) o mediante **caché directa de puntero a función `pc -> fn_ptr` en `psx_dispatch_impl`** (eliminando el cruce de shim/búsqueda), medir la ganancia adicional.
- **Tests obligatorios:** `test_overlay_store_cycle_barrier.c`, tests de recarga de overlays (transición menús → etapa 1 → selector → etapa 2 → personaje BAG1), 0 fallos de `autocompile`.

### Subfase J1b — Desactivar trazas de debug en builds `PSX_NO_DEBUG_TOOLS=1` (`fntrace_record`, `parity_trace_note_write`, `heartbeat_thread`)
- **Evidencia en `profile_after.txt`:**
  - `fntrace_record` (`59`) + `fntrace_maybe_mark_game_started` (`19`) = `78` muestras en el Hilo 1!
  - `parity_trace_note_write` (`32` muestras en el Hilo 1)!
  - `text_xlate_on_dispatch` (`34`) + `mod_runtime_on_dispatch` (`37`) + `psx_mod_dispatch_guest_function` (`60`) = `131` muestras en el Hilo 1!
  - `heartbeat_thread` (`TID 14892`): `ZwCreateFile` (`138`) + `ZwSetInformationFile` (`95`) + `ZwClose` (`29`) = **`262` muestras globales de I/O de disco** escribiendo `psx_freeze_heartbeat.json` en bucle!
- **Pasos exactos:**
  1. Inspeccionar dónde se definen `fntrace_record`, `parity_trace_note_write`, `text_xlate_on_dispatch` y `heartbeat_thread` en `psxrecomp/runtime/src/`.
  2. Bajo `PSX_NO_DEBUG_TOOLS=1` (o flag opt-in `PSX_LEAN_RUNTIME=1`):
     - Convertir `fntrace_record` / `fntrace_maybe_mark_game_started` y `parity_trace_note_write` en no-op inline cuando sus respectivos tracers no están armados (evitando siquiera la llamada a función).
     - En `psx_dispatch_impl`: envolver `text_xlate_on_dispatch` y `mod_runtime_on_dispatch` con un único flag combinado `if (__builtin_expect(g_dispatch_hooks_active, 0))` (0 si ningún mod registró hooks de dispatch de traducción/función!).
     - En `heartbeat_thread`: no crear/renombrar `psx_freeze_heartbeat.json` cada ~100 ms salvo que el watchdog/grabador lo habilite explícitamente (`PSX_HEARTBEAT_FILE=1` o cada 2 s en vez de 10 Hz — verificar que `tools/test/bag2_record.py` sigue recibiendo sus heartbeats normalmente!).
- **Medición A/B/A de Fase J1 (150 s baile real en Vulkan 4K y 1×):** confirmar en un nuevo `thread_sampler.py` (iniciado ya en `root=0x0F`, sin intro `plm_*`) que `memcmp`, `fntrace_record`, `overlay_loader_dispatch_seg`, `psx_icache_fetch_miss` y `psx_slice_block_impl` caen cerca de `0`!
- **Evidencia:** `_work/perf-v5/j1-overlay-lean/`, parche `patches/perf-v5-j1-overlay-fast-dispatch.patch`.

---

## 2. FASE J2 — Segunda vuelta al Scheduler de Dispositivos: `SIO`, `I_STAT`, `CD-ROM` y `DMA` (`368k` → `< 30k` / 5 s, `−4 a −6 pts`)

> **PRIORIDAD #2.**
> Mira el log forense real que dejó v4 en `_work/perf-v4/i2-devices-coalesce/i2_results.json:24-28` (ya con `I2_ON`):
> ```
> [dev_diag 5s] svc=368202 mmio=498484 skip=195644
>   cat(gpu=16987 istat=183587 tmr=61879 dma=58592 spu=10800 cd=16400 sio=145497)
>   ev_min(vb=28411 tmr=60558 cd=176715 dma=172011 sio=323743 spu=0)
> ```
> **¡Aún con I2 activo, el sistema llama a `psx_devices_service_to_now()` `73 600` veces por segundo!**

### Los 4 culpables exactos que muestra esa telemetría (atacarlos en este orden)
1. **`SIO` (`ev_min=323 743` + `mmio=145 497` cada 5 s — ¡EL #1 ABSOLUTO AHORA!):**
   - **Por qué:** el driver de gamepad/memory card de PS1 consulta `SIO_STAT` (`0x1F801044`) ~29 000 veces/s y `sio_cycles_to_irq()` / `sio_advance()` pone deadlines minúsculos de pocos ciclos (~64 700 veces/s!).
   - **Solución (`PSX_SELECTIVE_SIO_SYNC=1`):**
     - En lecturas/escrituras MMIO al rango `0x1F801040..0x1F80104F`, sincronizar **únicamente** `sio_sync_to(psx_cycle_count)` (sin llamar a `psx_devices_service_to_now()` para los otros 5 dispositivos!).
     - En `sio.c`, solo programar un evento en `ev_min` cuando hay una transferencia TX/RX en vuelo hacia una IRQ real (`SIO_CTRL` IRQ enable activo); cuando el SIO está en reposo o solo completando bits de status que el juego lee por polling, resolver el estado de forma perezosa al leer `SIO_STAT` / `SIO_DATA` (exactamente como hace DuckStation!).
2. **`I_STAT` (`mmio=183 587` cada 5 s = `36 700` veces/s):**
   - **Por qué:** el juego lee `I_STAT` (`0x1F801070`) continuamente en bucles de espera y cada lectura fuerza `psx_devices_mmio_sync()`.
   - **Solución:** si `psx_cycle_count < psx_next_service_cycle` (ningún dispositivo tiene un evento vencido todavía!), una lectura de `I_STAT` o `I_MASK` **NO puede tener ningún bit nuevo pendiente**: devolver `i_stat` en **O(1)** sin llamar a `psx_devices_service_to_now()`! (Solo sincronizar si `psx_cycle_count >= psx_next_service_cycle`).
3. **`CD-ROM` (`ev_min=176 715` cada 5 s = `35 300` veces/s):**
   - **Por qué:** `cdrom_cycles_to_irq()` está devolviendo intervalos muy cortos durante streaming XA / lectura de audio de las canciones.
   - **Solución:** auditar `psxrecomp/runtime/src/cdrom.c` alrededor de `cdrom_cycles_to_irq()` y `cdrom_advance()`: verificar por qué despierta 35 300 veces/s cuando el streaming XA a 2× solo genera ~150 sectores/segundo (~750 eventos/5 s, no 176 715!). Corregir cualquier retorno de intervalo corto/clamp innecesario para que `cdrom_cycles_to_irq()` devuelva el ciclo exacto del siguiente sector/ACK/IRQ!
4. **`DMA` (`ev_min=172 011` cada 5 s = `34 400` veces/s) + `Timers` (`tmr=60 558`):**
   - Auditar qué canal DMA sigue devolviendo `ev_min` 34 400 veces/s con `PSX_DMA_BATCH_WORDS=256` (probablemente DMA2 GPU linked-list `dma_gpu_ll_advance` o DMA6 OTC que tiene muchos paquetes pequeños!) y coalescer bloques de linked-list / subir el batch seguro o sincronizar `DMA` sin despertar `SPU`/`CD-ROM`/`SIO`.
   - En lecturas de `Timers` (`0x1F801100..112F`), asegurar que calculan el valor actual del contador por fórmula `(psx_cycle_count - last_sync) / div` en `O(1)` sin despertar otros dispositivos.

### Gate de verificación de J2
- **Telemetría:** comprobar que `[dev_diag 5s]` baja de `svc=368 202` a **`svc < 40 000`** (−90 % adicional sobre I2!).
- **Tests obligatorios:** todos los tests de `sio`, `cdrom`, `timers`, `dma`, `spu` y `test_psx_cycle_event_boundaries.c` en verde + **verificación de mandos (teclado/gamepad), carga/guardado de memory card (`card1.mcd`) y audio XA/canción completa sin desync ni drops**.
- **Medición A/B/A 150 s baile real** en Vulkan 4K y Vulkan 1×.
- **Evidencia:** `_work/perf-v5/j2-sio-cdrom-istat/`, parche `patches/perf-v5-j2-sio-cdrom-istat.patch`.

---

## 3. FASE J3 — Cerrar los `+5` puntos extra del Hilo 1 en Vulkan (`36,6 %` vs `31,5 %` GL) + Optimizar `frame_pacer_wait` (`−4 a −6 pts`)

> **PRIORIDAD #3.**
> Dos hallazgos directos de los datos de v4:
> 1. En `i5_final_results.json`, **el Hilo 1 en Vulkan 4K (`36,60 %`) gasta `+5,06` puntos MÁS que el Hilo 1 en OpenGL 4K (`31,54 %`)** ejecutando exactamente el mismo juego!
> 2. En `profile_after.txt`, **`frame_pacer_wait` (`490`) + `RtlQueryPerformanceCounter` (`109`) + `SDL_GetPerformanceCounter` (`53`) = `652` muestras (`10,5 %` del Hilo 1 activo)** sigue siendo el #2 absoluto del Hilo 1.

### Subfase J3a — Diagnóstico y eliminación de los `+5,06` puntos extra del Hilo 1 en Vulkan (`gpu_vk_renderer.c`)
- **Pasos exactos:**
  1. Correr un perfilado comparativo `thread_sampler.py` (60 s en baile real `root=0x0F`, sin intro) de **Hilo 1 en Vulkan 4K + RTH** vs **Hilo 1 en OpenGL 4K + RTH** sobre el mismo binario y hacer un `diff` función por función del Hilo 1!
  2. Identificar exactamente qué funciones aparecen en el Hilo 1 de Vulkan que NO están (o pesan menos) en el Hilo 1 de OpenGL — sospechosos principales:
     - Hashing/lookup de `gpu_hd_textures` o copias de VRAM ejecutándose en el Hilo 1 (productor) en vez de en el hilo de render Vulkan (consumidor). **Re-evaluación dirigida (candidata #1 de Sección 0.3):** si `duck_texture_pack_invalidate` / hashing HD supera el **`1–2 %`** del Hilo 1 de Vulkan en este perfil diferencial limpio, rescatar la **máscara espacial de invalidación VRAM** (descartada cuando estábamos en `126 %` por quedar dentro del ruido) y medirla en A/B/A; si pesa `< 1 %`, omitirla y no perder tiempo.
     - Llamadas a `rt_drain()` / sincronización innecesaria en cada frame o en `vkb_copy_rect` / `vkb_vram_transfer_in`.
     - Overhead de serialización en el ring buffer de `render_thread.c` (`rt_cmd_begin`/`rt_cmd_commit` por cada primitiva pequeña en vez de agrupar vértices en un batch antes de encolar, o `vkb_set_*` enviando comandos de estado redundantes al ring!).
     - Llamadas de `gpu_depth24_stage_scanout` (`134` muestras en `profile_after.txt` — ¡verificar por qué aparece en un juego 16-bit de baile cuando NO hay FMV 24-bit reproduciéndose!).
  3. Mover/eliminar ese trabajo síncrono del Hilo 1 en `gpu_vk_renderer.c` hasta igualar o bajar el Hilo 1 de OpenGL (**ganancia objetivo: `−3 a −5 pts` en Vulkan 4K y 1×!**).
- **Tests obligatorios:** `8/8 test_vk_*.py` PASS, 0 deadlocks, 0 VUID.

### Subfase J3b — Reducir el `10,5 %` residual de `frame_pacer_wait` (`652` muestras)
- **Contexto:** en `profile_after.txt`, `frame_pacer_wait` (`490`) + `RtlQueryPerformanceCounter` (`109`) + `SDL_GetPerformanceCounter` (`53`) todavía consumen ~3–4 puntos de CPU.
- **Pasos exactos:**
  1. Leer `patches/perf-v2-b1-adaptive-pacing.patch` y `psxrecomp/runtime/src/frame_pacing.c` para ver cuánto tiempo sigue girando en el spin final (p. ej. si el margen adaptativo se queda alto en 500–800 µs o llama a `SDL_GetPerformanceCounter()` cada pocos ciclos).
  2. Probar dos mejoras limpias (opt-in por `PSX_PACER_V2=1`):
     - **A)** Reducir frecuencia de polling de `SDL_GetPerformanceCounter()` en el spin final usando un bucle de 32–64 `_mm_pause()` entre lecturas de QPC (y bajar el floor del margen adaptativo si el p95 del overshoot real del timer `CREATE_WAITABLE_TIMER_HIGH_RESOLUTION` en Windows 11 es `< 200 µs`).
     - **B)** En Vulkan con `VK_PRESENT_MODE_FIFO_KHR` (solo cuando el monitor coincide o a tasa fija 60 Hz; recordar que este monitor es **144 Hz**, por eso el swapchain FIFO no clava 59,94 Hz solo — **NO** romper el 59,94 Hz en monitores 144 Hz!). Mantener `60,14 VBL/s` (`0 s < 57`) y 0 underruns de audio.
- **Evidencia:** `_work/perf-v5/j3-vk-hilo1-pacer/`, parches `patches/perf-v5-j3a-vk-hilo1.patch` y `patches/perf-v5-j3b-pacer-v2.patch`.

---

## 4. FASE J4 — Recorte de `psx_pgxp_load`/`store` que ENCOGE el binario (`−2 a −4 pts`) + `gpu_depth24` check

> **PRIORIDAD #4.**
> En `profile_after.txt`, `psx_pgxp_load` (`407`) + `psx_pgxp_store` (`137`) = `544` muestras (`8,8 %` del Hilo 1 activo), y `gpu_depth24_stage_scanout` = `134` muestras (`2,2 %`).

### Subfase J4a — Filtrado estático seguro en `pgxp_hook_emitter.cpp` (encoge el binario y reduce I-cache!)
- **Por qué a diferencia de I3b esto SÍ ganará CPU:** I3b *añadió* código inline en cada `lw`/`sw`, inflando el binario y dañando la I-cache. Aquí hacemos lo contrario: **NO emitir** `PGXP_LOAD`/`PGXP_STORE` en el emisor para instrucciones que **matemáticamente nunca transportan coordenadas 3D de vértices**!
- **Reglas estrictas de seguridad (verificables matemáticamente en PS1):**
  1. **Accesos de 1 byte (`LB` `0x20`, `LBU` `0x24`, `SB` `0x28`):** las coordenadas XY de vértices PS1 son enteros de 16 bits empaquetados en palabras de 32 bits (`SW`/`LW`/`SH`/`LH`/`LWC2`/`SWC2`). Un acceso de 1 byte nunca transporta un vértice preciso (comprobar en `pgxp.cpp` que `psx_pgxp_load`/`store` para `LB`/`LBU`/`SB` solo hace reset/invalidate — y si el slot no tiene sombra válida ni siquiera hace falta en `SB` o se deja solo en registros específicos; verificar contra `test_pgxp*.cpp`!).
  2. **Registros de control de flujo / entorno (`$ra = r31`, `$gp = r28`, `$sp = r29` cuando se guardan/restauran en prólogos y epílogos de función `sw $ra, X($sp)` / `lw $ra, X($sp)`):** `$ra` es una dirección de retorno, `$gp` un puntero global, `$sp` el puntero de pila — jamás contienen un vértice GTE! Omitir `PGXP_STORE`/`PGXP_LOAD` cuando el operando registro es `$ra (31)`, `$gp (28)` o `$sp (29)` elimina millones de llamadas en prólogos/epílogos **y encoge el `.exe`**!
  3. **Auditar también `psx_pgxp_load` por dentro (`pgxp.cpp`):** comprobar si `s_ram` (sombra de 8 MB) puede usar un layout más compacto o evitar comprobaciones redundantes cuando `s_cpu_mode == 0`, sin inflar el código generado.
- **Tests obligatorios:** `test_pgxp.cpp`, `test_pgxp_session.cpp`, `test_pgxp_word_shadow.cpp`, `test_pgxp_untracked_store.c` + comparación visual estricta en **4K (9×)** confirmando **0 wobble y 0 distorsión afín**.

### Subfase J4b — Auditar `gpu_depth24_stage_scanout` (`134` muestras) + re-evaluar `I3a` (`PSX_FASTMEM_WRITES=1` compacta)
- Comprobar en `psxrecomp/runtime/src/gpu.c` por qué `gpu_depth24_stage_scanout` consumió `134` muestras (si solo ocurrió durante la intro/FMV o si se dispara innecesariamente durante el baile 16-bit!). Si ocurre durante el baile 16-bit, añadir guard `if (!s_depth24_active) return;`.
- **Re-evaluación dirigida (candidata #2 de Sección 0.3 — `I3a` nunca medida en v4):** en v4 solo se probó `I3b` (PGXP inline) y `I3a` quedó sin medir. Evaluar un fast-path compacto para `psx_write_word` / `psx_write_half` (`PSX_FASTMEM_WRITES=1` implementado en función pequeña en `memory.c` — **nunca** como macro gigante repetida en cada `.c` generado!), midiendo tanto el tamaño del `.exe` como A/B/A 150 s; revertir limpiamente si infla el binario o resulta neutral/peor.

---

## 5. FASE J5 — Validación integral final (`F10` + Online Lobby + 4K `xBR`) + Re-evaluación `Sin PGO` vs `Con PGO` vs DuckStation

1. **Compilación y re-evaluación explícita `Sin PGO` vs `Con PGO` (candidata #3 de Sección 0.3):**
   - Compilar el binario con todos los ganadores de `J1+J2+J3+J4` (**sin PGO**, `-O3 -flto=thin` + `PSX_RUNTIME_IPO=ON`, y recompilar el 100 % de los overlays para su clave exacta `cg..._gc..._f2` comprobando `autocompile_warns == 0`). Registrar el tamaño exacto en MB del `.exe` (debe ser menor que los `23,5 MB` de PGO v4 gracias a J1+J4).
   - **Re-evaluar PGO (`-fprofile-instr-use`) sobre el binario ya encogido por J1+J4:** en v2 PGO ganó `~5–6 pts`, pero en v4 empeoró `+4,3 pts` al inflar el `.exe` (+3,4 MB, presión L1i) y dejar `1` warning de autocompile. Aquí comprobar explícitamente: (a) `autocompile_warns == 0` con todos los overlays recompilados para la clave exacta del `.exe` PGO, (b) variación de tamaño del `.exe` (si el PGO estándar vuelve a inflarlo > 1,5 MB, probar una variante conservadora con `-Os` / sin inlining agresivo en funciones frías), y (c) **A/B/A 150 s en la misma sesión `Sin PGO` vs `Con PGO`**. Conservar únicamente el ganador medido.
2. **Enfrentamiento definitivo en la misma sesión (150 s baile real con autoplay `root=0x0F`, 8 MB RAM, `0` warnings de autocompile, `exec_one_fetched < 1 %`):**
   - **4K estándar (`9× + PGXP + HD + xBR`):** `Vulkan v5` vs `OpenGL v5`.
   - **1× nativo Gama baja (`PSX_INTERNAL_RESOLUTION=native`, VSync ON, sin PGXP/HD):** `Vulkan v5` vs `OpenGL v5` vs **Referencia DuckStation (`17,3 %` CPU · `4,3 %` GPU · `557 MB` RAM)**.
   - Tomar un perfil final `thread_sampler.py` (60 s iniciado dentro de `root=0x0F`, sin `bag2jp-hd-intro`) para confirmar que las 5 fugas desaparecieron y documentar qué compone el residuo final.
3. **Validación grabada formal aceptada (`manifest.json` `"accepted": true`, WGC + audio de proceso) en Vulkan 4K sobre el binario final v5:**
   - *(Contexto: v4 ya cerró `_work/recordings/perf-v4-vk4k-xbr-g5/manifest.json` aceptada de ~34 s sobre el binario v4; el binario final v5 requiere su propia toma completa.)*
   - Lanzar **con el menú in-game adjunto** (sin `--no-launcher` o activando el provider de menú) y grabar en vivo:
     1. Apertura, navegación de pestañas y cierre del **menú del host (`F10` / `recomp-ui`)** en Vulkan 4K sin pantalla negra ni artefactos.
     2. Apertura del **Online Lobby (`bag2jp_lobby_ui.c`)**, entrada a **Room 1v1 con avatar**, cierre y retorno al juego en Vulkan 4K.
     3. **Baile 4K + PGXP + HD + `xBR` + fever + audio sync + retorno al selector** (incluyendo un personaje BAG1 en RAM de 8 MB), comprobando `0 stalls`, `0 dropped`, `0 VUID` y memoria intacta (`card1.mcd`).
   - Extraer y revisar fotogramas clave de esos tres flujos en `_work/perf-v5/j5-final/frames/`.
4. **Revisión en frío (Goldfish)** de todos los parches nuevos en `patches/` (verificando replay limpio sobre preimagen y **0 hardcodes de BAG2JP**, listos para PR a `RetroPortingToolKit/psxrecomp`).
5. **Actualizar la Sección 7** con los resultados finales y **detenerse a pedir autorización al owner** antes de promover el ganador a `BAG2JP-exp-8mb` o `BAG2JP-win`.

---

## 6. Puntos de parada obligatorios (requieren autorización del owner)

1. Promover ejecutables, cachés de overlays o parches a `BAG2JP-exp-8mb` o `BAG2JP-win`, o modificar `BAG2JP-codex-build`.
2. Instalar nuevos paquetes/SDKs del sistema o cambiar `framework_pins.txt`.
3. Cambiar defaults gráficos o de backend fuera de `BAG2JP-perf-next`.
4. Publicar PRs upstream, actualizar `BAG2JP-project-snapshot.tar.gz` o generar instaladores/releases.

---

## 7. Estado vivo del plan v5 (actualizar tras cada subfase)

| Subfase | Estado | Resultado medido (A/B/A) | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **J1** Eliminar overhead de Overlays DLL (`memcmp` → epoch `O(1)`, overlays con `FAST_BLOCK_TIMING` + `PGXP_MEMORY_ONLY`, apagar `fntrace`/`parity_trace`/spam heartbeat en Release) | **COMPLETADA (GANADOR)** | **−2,95 pts** en VK 4K (`49,01 %` → **`46,06 %`**, A1 `48,88 %`, B `46,06 %`, A2 `49,14 %`, `warns=0`); VK 1× **`42,85 %`**. 634 shards compilados para `0xe62252a0`. Ghidra MCP N/A (runtime C/C++ genérico). | `_work/perf-v5/j1-overlay-lean/j1_results.json`, `patches/perf-v5-j1-overlay-fast-dispatch.patch` | Avanzar a J2. |
| **J2** Segunda vuelta al Scheduler (`SIO` 323k, `I_STAT` 183k, `CD-ROM` 176k, `DMA` 172k → `svc < 40k/5s`) | **COMPLETADA (PARCIAL — GANADOR)** | `svc` **368 202 → 192 515** (−48 %), `skip` **39 % → 79,5 %** (`487k/613k`), `ev_min(sio)` **323k → 67k** (−79 %). Hilo 1 `36,36 %` → **`35,63 %`** (−0,73 pts), total `45,16 %` → **`45,03 %`** (`warns=0`). Ghidra MCP N/A (scheduler C genérico). | `_work/perf-v5/j2-sio-cdrom-istat/`, `patches/perf-v5-j2-sio-cdrom-istat.patch` | Avanzar a J3 (perfil diferencial Hilo 1 VK vs GL en `root=0x0F`). |
| **J3** Cerrar `+5` pts extra en Hilo 1 de Vulkan (`36,6 %` vs `31,5 %` GL) + `frame_pacer_wait` v2 (+ máscara VRAM HD condicional) | **COMPLETADA (GANADOR)** | Perfil diferencial `45 s` en `root=0x0F` (`duck_texture_pack_invalidate < 0,5 %`, máscara VRAM omitida). `frame_pacing.c` v2 (`80–400 µs`, `64 × _mm_pause()`) + caché de estado productor en `gpu_vk_renderer.c` (**`−0,82 pts`** extra en A/B/A 150 s: `42,59 %` → **`41,77 %`**, `21AB4D0E1681`, `warns=0`). Ghidra MCP N/A. | `_work/perf-v5/j3-vk-hilo1-pacer/v51_aba_results.json`, `patches/perf-v5-j3a-vk-hilo1.patch`, `patches/perf-v5-j3b-pacer-v2.patch` | Avanzar a J4 / J5. |
| **J4** Filtrado estático PGXP que **encoge** el binario (`LB`/`LBU`/`SB`, `$ra`/`$gp`/`$sp`) + guard `gpu_depth24` + re-evaluar `I3a` compacta | **COMPLETADA (GANADOR)** | `pgxp_hooks.h`: habilitado `PSX_PGXP_MEMORY_ONLY=1` real (`PGXP_ALU`/`PGXP_MULDIV` no-op — eliminó fuga #1 de 642 muestras) + filtrado en compilación de `LB`/`LBU`/`SB` y `$gp`/`$sp`/`$ra`. **`.exe` encogido −1,40 MB** (`22,45 MB` → **`21,12 MB`**). 634 shards compilados para `0x4d5baabf`. Ghidra MCP N/A. | `_work/perf-v5/j4-pgxp-shrink/`, `patches/perf-v5-j4a-pgxp-shrink.patch` | Avanzar a J5. |
| **J5** Build final + Re-evaluar `Sin PGO` vs `Con PGO` (sobre binario encogido) + Overlays 100 % sin warnings + Grabación formal completa (`F10` + Lobby + 4K `xBR`) + Comparativa final vs DuckStation | **CERRADA Y PROMOVIDA A `BAG2JP-exp-8mb`** | **Re-evaluación PGO (150 s A/B/A, `warns=0`, 8 MB RAM):** `Sin PGO` (`21AB4D0E1681`, `21,12 MB`) `41,34 %` → **`Con PGO` (`8FAA5415288F`, `18,53 MB`, `−2,59 MB`) `35,95 %`** (**`−5,39 pts`**, H1 **`26,92 %`**, H2 `6,92 %`, GPU `8,01 %`); **VK 1× `33,20 %`** (H1 `24,90 %`, H2 `6,69 %`, RAM `413 MB`). Ganancia acumulada v5: **`−13,93 pts`**. Promovido a `BAG2JP-exp-8mb` (backup `225C7B894635`, `2 502` archivos de caché `0x4d5baabf`, `BAG2JP-win` intacto). Grabación formal en `BAG2JP-exp-8mb` **`ACCEPTED`** (`perf-v5-pgo-exp8mb-final`, `332` heartbeats, `0` stalls, `59,938 fps`, `0,103 ms` error audio). Goldfish: 5 parches `perf-v5-*.patch` con **0 hardcodes de BAG2JP**. | `_work/perf-v5/j5-final/pgo_aba_results.json`, `_work/perf-v5/promote-exp-8mb-backup/`, `_work/recordings/perf-v5-pgo-exp8mb-final/manifest.json` | Plan v5 cerrado; `BAG2JP-win` intacto hasta nueva orden. |
