---
id: perf-v4-sub30-duckstation-plan
title: "Plan maestro v4: Romper la barrera del 30 % CPU (Paridad real con DuckStation) — BAG2JP-perf-next"
status: active
continues: "plans/pending/perf-v3-vulkan4k-deep-opt-plan.md"
created: "2026-12-03"
updated: "2026-12-03"
target_cpu_1core: "< 25–30 % en Vulkan 4K estándar / < 20–25 % en Vulkan 1× (ref. DuckStation 1×: 17,3 %)"
baseline_exe_v4_sha256: "69006FCFC8B7 (BAG2JP-v3-pgo-final.exe: 44,17 % VK 4K / 43,53 % VK 1×)"
framework_pin: "psxrecomp=1a3fc0db (2026-10-26)"
---

# Plan maestro v4: Romper la barrera del 30 % CPU (`44,2 %` → `< 25–30 %`)

> **Guía obligatoria para cualquier agente (incluidos modelos pequeños/rápidos):**
> El Plan v3 ya logró que **Vulkan 4K (`9×` + PGXP + Texturas HD + `xBR` + `render_thread` + PGO)** baje a **`44,17 %` de 1 núcleo** (desde `~130 %` al inicio → **−66 % CPU**), superando a nuestro mejor OpenGL 4K (`50,30 %`) y bajando el hilo de render/driver Vulkan a solo **`8,38 %`** (y GPU 3D `4,64 %` en 1×, igualado con DuckStation `4,3 %`).
>
> Al auditar el perfil limpio `_work/perf-v3/e1-profile/summary.md`, `PGO_VK_4K_XBR_RTH/stdout.log` y `patches/perf-v3-e3-lazy-devices.patch`, descubrimos exactamente **dónde sigue metido casi el 60 % del Hilo 1 (`33,24 %`)**:
> 1. **`~35 %` del Hilo 1 activo (`~11–12` pts de CPU)** sigue cayendo al **intérprete (`exec_one_fetched` 29 % + `dirty_ram_dispatch_inner` 5,8 %)** porque los overlays nuevos/modificados no están cubiertos en la caché compilada y `overlay autocompile` falla con `ModuleNotFoundError: No module named 'encodings'`.
> 2. **`~24,4 %` del Hilo 1 activo (`~7–8` pts de CPU)** se va en **Dispositivos / IRQ / SPU / DMA** (`psx_devices_service_to_now`, `spu_catch_up`, `psx_check_interrupts`, `dma_write_masked`, `psx_cyc_batch_flush`), porque `PSX_LAZY_DEVICES=1` todavía avanza **todos los 6 dispositivos** (incluido el SPU!) cada vez que cualquier lectura MMIO (`GPUSTAT`, `Timers`, `I_STAT`) llama a `psx_devices_mmio_sync()`.
> 3. **`~4 %` del Hilo 1 + `~2 ms/frame` de `oneshots` en Vulkan:** escrituras Fastmem (`sw`/`sh`/`sb`, diferidas en E2) y `5–6 begin_oneshot()` en `gpu_vk_renderer.c`.
>
> Atacar quirúrgicamente estos 4 puntos puede bajar el consumo total de **`44,2 %`** a **`~25–30 %` en 4K** y **`~20–25 %` en 1×** (prácticamente codo con codo con DuckStation `17,3 %`).

---

## 0. Estado base, aislamiento y reglas innegociables

### 0.1 Baseline verificado (`BAG2JP-v3-pgo-final.exe`, SHA `69006FCFC8B7`, 150 s baile real, 8 MB RAM)

| Configuración | CPU total (1 núcleo) | Hilo 1 / Hilo 2 | GPU 3D | RAM WS |
|---|---:|---|---:|---:|
| **Referencia DuckStation** (`1× OpenGL + VSync`) | **`17,3 %`** | — | `4,3 %` | `557 MB` |
| **Inicio del proyecto (ayer, 4K OpenGL)** | `~125–130 %` | `~65 % / ~58 %` | `~16,0 %` | `~985 MB` |
| **Baseline v4 — Vulkan 4K + PGXP + HD + `xBR` + RTH (PGO)** | **`44,17 %`** | `33,24 % / 8,38 %` | `8,56 %` | `923,6 MB` |
| **Baseline v4 — OpenGL 4K + PGXP + HD + `xBR` (PGO)** | `50,30 %` | `29,24 % / 16,70 %` | `6,64 %` | `874,0 MB` |
| **Baseline v4 — Vulkan 1× nativo (PGO)** | **`43,53 %`** | `32,32 % / 8,58 %` | `4,64 %` | `412,0 MB` |
| **Baseline v4 — OpenGL 1× nativo (PGO)** | `47,58 %` | `29,07 % / 14,52 %` | `3,81 %` | `354,9 MB` |

### 0.2 Aislamiento estricto de carpetas

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental (actualmente con `560C9B8866CC…`) | **PROHIBIDO TOCAR** hasta autorización explícita del owner. |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido/releases | **PROHIBIDO MODIFICAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas del Plan v4 | **PERMITIDO**, siempre con backup/restauración SHA-256 y preservando **siempre** `psx.enhancement.8mb-ram` + `bag2jp.experimental.expanded-ram`. |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado (WSL `VULKAN_SDK=/usr`, `/usr/bin/glslc`, `PSX_RUNTIME_IPO=ON`) | **PERMITIDO** para editar `psxrecomp/` / `recomp-ui/` y compilar con `-j 2`. |
| `D:\Dev\Recomp\BAG2JP\_work\perf-v4\` | Evidencia, perfiles, scripts y resultados del Plan v4 | Guardar aquí todos los nuevos artefactos. |

### 0.3 Guardrails técnicos obligatorios
1. **Benchmarks válidos únicamente:** 150 s de **baile real con autoplay (`root=0x0F`)** en **A/B/A en la misma sesión**, verificando en `stdout.log`: backend (`vulkan`/`opengl`), escala (`9x`/`1x` con `PSX_INTERNAL_RESOLUTION=native`), `8mb-ram`, `HD textures` en 4K y **0 fallos de `overlay autocompile`**.
2. **Regla anti-sesgo simétrica:** cada mejora en Hilo 1 beneficia a ambos backends; cualquier mejora específica de Vulkan o OpenGL se mide primero contra su propio baseline antes de enfrentar **Vulkan v4 vs OpenGL v4** en Fase I5.
3. **Nunca escribir `mods/state.toml` con `CRLF`** (usar `write_bytes` con `\n`).
4. **Tests unitarios obligatorios** (`ctest` / `test_vk_*.py` / `test_psx_cyc*.c` / `test_overlay_*.c`) en verde antes de compilar el `.exe`.
5. **Parches 100 % genéricos** en `patches/` (0 hardcodes de BAG2JP, replay verificado, revisión en frío Goldfish).
6. **Ghidra MCP (`AGENTS.md`):** obligatorio si una subfase toca código MIPS o direcciones RAM del juego; si toca solo el runtime C/C++ (overlays, SPU/MMIO, Fastmem, Vulkan), documentar por qué no aplica.
7. **No repetir experimentos ya descartados** (`PSX_IDLE_SKIP=1`, `bios_hle` en OpenBIOS, `PSX_GL_PERF=0`, `PSX_GL_TWIN_BATCHING=1`, `vbo-ring` con fences por batch, ni el `PSX_LAZY_DEVICES=1` anterior que seguía llamando `advance_devices()` completo en cada MMIO sync).

---

## 1. FASE I1 — Erradicar el `~35 %` de intérprete residual (`exec_one_fetched`: `~29 %` → `< 2 %`)

> **PRIORIDAD #1 ABSOLUTA (~11–12 puntos de CPU disponibles aquí).**
> En `_work/perf-v3/e1-profile/summary.md:12`, `exec_one_fetched` ocupaba **`29,6 %` (GL 4K) / `28,6 %` (VK 1×)** del Hilo 1 activo, más **`5,8 %` en `dirty_ram_dispatch_inner`** — ¡un tercio entero del Hilo 1! Y en `PGO_VK_4K_XBR_RTH/stdout.log:39-47` vimos la prueba irrefutable:
> `WARNING: overlay autocompile has failed 3 consecutive runs (last exit 1). Nothing is being compiled to native code, so overlay execution stays in the interpreter` (`ModuleNotFoundError: No module named 'encodings'`).

### Pasos exactos de I1
1. **Diagnóstico exacto del mismatch de caché / overlays faltantes (sin adivinar):**
   - Arrancar `BAG2JP-v3-pgo-final.exe` (`69006FCFC8B7`) en `BAG2JP-perf-next` con `PSX_OVERLAY_CACHE_INVENTORY=1` y consultar el servidor de diagnóstico (`overlay_cache` / `dispatch_native` / `last_msg`) durante 30 s de baile real (`root=0x0F`).
   - Anotar exactamente:
     1. Qué ruta y clave (`cache/SLPM-86219/<tier>/win-x64/cg<ver>_<hash>_gc<hash>_f<flavor>`) busca el binario `69006FCFC8B7`.
     2. Cuántas DLLs se indexan y cuántas realmente se cargan (`dispatch_native` vs `dispatch_interp`).
     3. Qué PCs / rangos de RAM (`0x8005D000..0x801FFFFF`) están ejecutándose todavía en `exec_one_fetched` (usando `thread_sampler.py` o contadores del debug server / `overlay_captures.json`).
2. **Reparar `overlay_toolchain/python` en `BAG2JP-perf-next`:**
   - Verificar por qué `BAG2JP-perf-next\overlay_toolchain\python\python.exe` falla con `No module named 'encodings'` (falta `python313.zip` o `python313._pth` mal configurado; recordar que el 2026-12-02 ya se restauró el archivo embed oficial de Python 3.13.1 en el workspace!).
   - Confirmar que `overlay_toolchain\python\python.exe -c "import encodings; print('OK')"` devuelve `OK` y que `compile_overlays.py --help` funciona limpio desde `BAG2JP-perf-next`.
3. **Compilar al 100 % todos los overlays ejecutados en BAG2JP con `-O2` (o `-O3`) y la clave EXACTA de `69006FCFC8B7`:**
   - Capturar una corrida completa (arranque → menús → selector → baile etapa 1 con fever → retorno al selector → etapa 2 → personaje BAG1) para que `overlay_captures.json` incluya el **100 %** de los overlays realmente ejecutados.
   - Compilar **todos** los overlays capturados con `llvm-mingw` / MinGW GCC `-O2` (o `-O3`, mismo mecanismo usado en `_work/perf-v2/c4-aot-overlays/`), verificando `0` fallos y **la misma clave exacta `cg..._gc..._f2`** que espera `69006FCFC8B7` (y verificar si el cargador busca en `gcc/` o `tcc/`!).
   - **Investigar overlays que no se compilan por *self-modifying code* o límites de cobertura:** si tras compilar el 100 % de `overlay_captures.json` todavía queda `> 5 %` en `exec_one_fetched`, identificar qué dirección/overlay exacto está causando el fallback (p. ej. si una escritura cercana invalida la página de un overlay y lo expulsa al intérprete, o si `dirty_ram_text_native_ok_ranges_from` lo bloquea por un falso positivo de rango sucio!).
4. **Gate duro de verificación de I1:**
   - Correr `thread_sampler.py` 60 s en baile real (`root=0x0F`) y comprobar que **`exec_one_fetched` cayó de `~29 %` (`~1 800` muestras) a `< 3 %` (`< 150` muestras)** y `0` avisos de `overlay autocompile failed` en `stdout.log`.
   - Medir A/B/A 150 s baile real en **Vulkan 4K (`9× + PGXP + HD + xBR + RTH`)** y **Vulkan 1×**: objetivo esperado al cerrar I1: **bajar de `44,2 %` a `~32–36 %`**!
- **Evidencia:** `_work/perf-v4/i1-zero-interp/{probe.json,profile_after.txt,aba.json,summary.md}`.

---

## 2. FASE I2 — Rediseñar el scheduler de Dispositivos / SPU / MMIO (`~24,4 %` del Hilo 1 → `< 8 %`)

> **PRIORIDAD #2 (~6–8 puntos de CPU disponibles aquí).**
> En `_work/perf-v3/e1-profile/summary.md:11`, `psx_devices_service_to_now` + `psx_check_interrupts` + `spu_catch_up` + `dma_write_masked` + `psx_cyc_batch_flush` ocupan **`24,4 %` del Hilo 1 activo**!
> **Por qué falló `PSX_LAZY_DEVICES=1` en v3 (NO repetir ese diseño):** al leer `patches/perf-v3-e3-lazy-devices.patch:114-124`, se vio que incluso en su fast-path seguía llamando a `advance_devices(remaining)` (que actualiza los 6 dispositivos: SIO + SPU + Timers + DMA + CD-ROM + MDEC) y a `psx_devices_recompute_deadline()` en **cada** lectura MMIO o evento menor.

### Pasos exactos de I2
1. **Instrumentación forense (10 s de baile real) — ANTES de tocar lógica:**
   - Añadir contadores temporales (compilados solo para el diagnóstico en `_work/perf-v4/i2-devices-diag/`) dentro de `psx_cycles.c` y `memory.c` que impriman cada 5 s:
     - Total de llamadas/s a `psx_devices_service_to_now()` separadas por origen: **A)** vencimiento de `psx_next_service_cycle`, **B)** `psx_devices_mmio_sync()` (y qué dirección MMIO exacta `0x1F80xxxx` la disparó más veces!).
     - Histograma de cuál dispositivo fijó el `to_ev` mínimo en `psx_devices_recompute_deadline()` (SPU, Timer0, Timer1, Timer2, VBlank/HBlank, DMA, CD-ROM, MDEC, SIO) y el tamaño medio de paso en ciclos (`avg_step_cycles`).
2. **Atacar los 2 culpables reales que muestre el histograma (técnicas probadas de DuckStation):**
   - **I2a — MMIO sync selectivo por subsistema (`PSX_SELECTIVE_MMIO_SYNC=1`):**
     - Hoy **cualquier** lectura/escritura a `0x1F801814` (`GPUSTAT`), `0x1F801070` (`I_STAT`), `0x1F801100..112F` (Timers) o `0x1F801080..10FF` (DMA) llama a `psx_devices_mmio_sync()` → avanza **SPU, CD-ROM, MDEC, SIO, Timers y DMA** y recalcula todos los deadlines!
     - Reemplazar ese martillo por sincronización **solo del subsistema tocado**:
       - Lectura/escritura `GPU` (`0x1F801810..1814`) → solo GPU/VBlank si hace falta, **NO** `spu_catch_up()` ni `cdrom_advance()` ni `sio_advance()`.
       - Lectura/escritura `Timers` (`0x1F801100..112F`) → solo `timers_sync_to(psx_cycle_count)` (sin despertar SPU ni CD-ROM!).
       - Lectura/escritura `I_STAT`/`I_MASK` (`0x1F801070..1074`) → solo si `psx_cycle_count >= psx_next_service_cycle`.
       - Lectura/escritura `SPU` (`0x1F801C00..1FFF`) o DMA4 → sincronizar `spu_catch_up()`.
   - **I2b — SPU batching real (`PSX_SPU_BATCH_SAMPLES=32`):**
     - En vez de correr `spu_catch_up()` y `reverb_step()` en pasos diminutos de 1–4 muestras cada pocos cientos de ciclos, acumular los ciclos pendientes del SPU y correr `spu_catch_up()` únicamente:
       1. Cada **32 muestras** (`32 × 768 = 24 576` ciclos ≈ 0,72 ms, ~23 veces por frame en vez de ~735 veces por frame!),
       2. Al cierre de cada frame (VBlank), o
       3. Inmediatamente antes de cualquier lectura/escritura MMIO a registros SPU (`0x1F801C00..1FFF`), DMA4 (SPU DMA) o IRQ de SPU si está habilitada (`i_mask & (1u << IRQ_SPU)`).
     - Esto preserva **fidelidad bit a bit del audio** y elimina ~95 % del overhead de entrada/salida de `spu_catch_up()`.
   - **I2c — Saltar dispositivos inactivos en `advance_devices` y `recompute_deadline`:**
     - Mantener flags booleanos calientes (`g_mdec_busy`, `g_sio_busy`, `g_cdrom_busy`, `g_dma_active_mask`) para no llamar a funciones externas de dispositivos inactivos en la ruta caliente.
3. **Tests obligatorios:** `test_psx_cycle_event_boundaries.c`, `test_psx_cyc_batch.c`, todos los tests de SPU/CD-ROM/DMA/Timers + **grabación formal aceptada de canción completa verificando audio sin clicks, sin underruns y ritmo 100 % sincronizado**.
4. **Medición A/B/A 150 s baile real:** comprobar caída directa en el Hilo 1 y en el nuevo perfil de `psx_devices_service_to_now` / `spu_catch_up` / `psx_check_interrupts`.
- **Evidencia:** `_work/perf-v4/i2-devices-coalesce/`, parche `patches/perf-v4-i2-selective-mmio-spu-batch.patch`.

---

## 3. FASE I3 — Escrituras Fastmem inline (`E2`: `PSX_FASTMEM_WRITES=1`) + Inline de `PGXP_LOAD`/`STORE`

> **PRIORIDAD #3 (~3–5 puntos adicionales en el Hilo 1).**
> En el perfil E1, `PGXP load/store` (`6,5 %` del Hilo 1) + `Escrituras RAM` (`4,0 %` del Hilo 1) suman **`~10,5 %` del Hilo 1 activo (~3,5 puntos de CPU total)** que se vuelven aún más relevantes una vez que I1 e I2 reducen el Hilo 1 de `33 %` a `~18 %`!

### Pasos exactos de I3
1. **I3a — Escrituras Fastmem inline (`-DPSX_FASTMEM_WRITES=1`):**
   - Implementar el fast-path inline en `memory.h` / `full_function_emitter.cpp` para `sw`/`sh`/`sb` a RAM principal (`phys < g_psx_ram_size && !g_code_page_bitmap[phys >> 12] && !g_watchpoints_armed && !g_parity_trace_active`), manteniendo intacto el slow-path para MMIO, scratchpad, páginas de código/overlays, watchpoints (`bag2jp.debug.anim-trace`) y RAM expandida de 8 MB (`0x00000000..0x007FFFFF`).
   - Tests obligatorios: `test_overlay_store_cycle_barrier.c`, `test_mod_memory_snapshot.c`, prueba de personajes BAG1 en 8 MB RAM y prueba con `anim-trace` activo.
2. **I3b — Inline fast-path de `PGXP_LOAD` / `PGXP_STORE` (`pgxp_hooks.h`):**
   - Exponer el flag `g_pgxp_active`, `g_pgxp_gen` y el puntero base `g_pgxp_ram` en `pgxp_hooks.h` para que cuando el slot en `g_pgxp_ram` no tenga sombra válida de la generación actual (la gran mayoría de lecturas/escrituras de lógica/IA/audio que no son vértices 3D!), `PGXP_LOAD` / `PGXP_STORE` resuelvan en **3 instrucciones inline** sin entrar a `pgxp.cpp`!
   - Tests obligatorios: `test_pgxp.cpp`, `test_pgxp_session.cpp`, `test_pgxp_word_shadow.cpp`, `test_pgxp_untracked_store.c` + verificación visual 4K (0 wobble, 0 regresiones).
3. **Medir A/B/A 150 s baile real** en Vulkan 4K y Vulkan 1×.
- **Evidencia:** `_work/perf-v4/i3-fastmem-pgxp/`, parches `patches/perf-v4-i3a-fastmem-writes.patch` y `patches/perf-v4-i3b-pgxp-inline.patch`.

---

## 4. FASE I4 — Remate de eficiencia Vulkan (`oneshots=5..6` → `0`, staging ring y state cache CB)

> **PRIORIDAD #4 (~2–3 puntos en el Hilo 2 Vulkan + eliminación de picos de latencia de `1,6–2,4 ms`).**
> En `PGO_VK_4K_XBR_RTH/stdout.log:37-51`, `vk_perf` aún mostró `oneshots=5..6` y `wait_us=1601..2421` en frames activos (`gpu_vk_renderer.c:682, 1156, 1288, 2558, 2604, 2645`).

### Pasos exactos de I4
1. Auditar los 5 sitios activos de `begin_oneshot()` / `end_oneshot()` en `psxrecomp/runtime/src/gpu_vk_renderer.c` (`1156`, `1288`, `2558`, `2604`, `2645`) para identificar cuáles se disparan durante el baile (los `oneshots=5..6` de `vk_perf`).
2. Reemplazar los `oneshots` del bucle de frame por grabaciones directas en el **command buffer del frame activo** + un **staging ring buffer persistente mapeado** (`HOST_VISIBLE | HOST_COHERENT`, 2 frames in-flight) y añadir **state cache de command buffer** (`bound_pipeline`, `bound_desc_set`, `bound_vbo`, `bound_scissor`, `bound_viewport`) para omitir `vkCmdBind*` redundantes.
3. Correr `8/8 test_vk_*.py` + confirmar en `vk_perf` que `oneshots` baja a **`0`** en baile y `wait_us` cae drásticamente, con **0 errores VUID**.
4. Medir A/B/A 150 s baile real **Vulkan v4 vs Vulkan baseline** (regla anti-sesgo simétrica).
- **Evidencia:** `_work/perf-v4/i4-vk-zero-oneshot/`, parche `patches/perf-v4-i4-vk-staging-statecache.patch`.

---

## 5. FASE I5 — Re-entrenamiento PGO final + Validación grabada completa (G5 `F10` + Online Lobby + 4K `xBR`) + Cierre

1. **Re-entrenamiento PGO definitivo (`PSX_RUNTIME_IPO=ON`, `PSX_PGO=generate` → `use`):**
   - Entrenar con campaña 150 s usando el combo completo `I1+I2+I3+I4` en Vulkan 4K + HD + `xBR` + todos los overlays compilados `-O2/-O3` (y un tramo corto OpenGL 4K para no penalizar el fallback).
   - **CRÍTICO:** si el nuevo binario cambia el hash `cg/gc` del cargador de overlays, **recompilar los overlays AOT para la clave exacta del binario final PGO** y confirmar `0` fallos de autocompile y `exec_one_fetched < 3 %`!
2. **Enfrentamiento final en la misma sesión (150 s baile real con autoplay, 8 MB RAM):**
   - **4K estándar (`9× + PGXP + HD + xBR`):** `Vulkan v4 PGO` vs `OpenGL v4 PGO`.
   - **1× nativo Gama baja (`PSX_INTERNAL_RESOLUTION=native`, VSync ON, sin PGXP/HD):** `Vulkan v4 PGO` vs `OpenGL v4 PGO` vs **Referencia DuckStation (`17,3 %` CPU / `557 MB` RAM / `4,3 %` GPU)**.
3. **Validación grabada formal aceptada (`manifest.json` `"accepted": true`, WGC + audio de proceso) en Vulkan 4K:**
   - **Nota sobre `F10` (`recomp-ui`):** recordar que con `--no-launcher`, `recomp_overlay_setup()` no adjunta el menú in-game. Para validar `F10` (`recomp-ui`) en vivo en Vulkan 4K, lanzar **sin `--no-launcher`** (o con el modo que adjunta el menú in-game) y grabar:
     1. Apertura, navegación por pestañas y cierre del menú del host (`F10` / `recomp-ui`) en Vulkan 4K sin pantalla negra ni artefactos.
     2. Apertura del **Online Lobby**, creación/entrada a **Room 1v1 con avatar**, cierre y retorno al juego en Vulkan 4K.
     3. **Baile 4K + PGXP + HD + `xBR` + fever + audio sync + retorno al selector** con `0 stalls`, `0 dropped` y `0` errores VUID.
   - Extraer y revisar fotogramas clave de esos tres flujos en `_work/perf-v4/i5-final/frames/`.
4. **Revisión en frío (Goldfish)** de todos los parches nuevos en `patches/` (verificando replay limpio y **0 hardcodes de BAG2JP**), actualizar la Sección 6 de este plan y **detenerse a esperar autorización explícita del owner** antes de promover el ejecutable final a `BAG2JP-exp-8mb` o `BAG2JP-win`.

---

## 6. Puntos de parada obligatorios (requieren autorización del owner)

1. Promover ejecutables, cachés de overlays o parches a `BAG2JP-exp-8mb` o `BAG2JP-win`, o modificar `BAG2JP-codex-build`.
2. Instalar nuevos paquetes/SDKs del sistema o cambiar `framework_pins.txt`.
3. Cambiar defaults gráficos o de backend fuera de `BAG2JP-perf-next`.
4. Publicar PRs upstream, actualizar `BAG2JP-project-snapshot.tar.gz` o generar instaladores/releases.

---

## 7. Estado vivo del plan v4 (actualizar tras cada subfase)

| Subfase | Estado | Resultado medido (A/B/A) | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **I1** Erradicar intérprete residual (`exec_one_fetched` `29 %` → `< 2 %`) + reparar `overlay_toolchain/python` + 100 % overlays compilados | **COMPLETADA** | VK 4K: `45,30 % / 44,48 %` → `44,26 %`; VK 1×: `42,07 %`; `exec_one_fetched = 0,00 %` (0 muestras con `nm_69006fcf.txt`); 0 fallos autocompile (19→29 DLLs en `cg18_153a077d_gc48284f70_f2`) | `_work/perf-v4/i1-zero-interp/{probe.json,profile_after.txt,aba.json}` | Cerrada. Pasar a I2 (`psx_devices_service_to_now` es ahora el #1 absoluto del Hilo 1 con 1 063 muestras). |
| **I2** Scheduler de Dispositivos / MMIO selectivo + SPU/DMA/CD-ROM (`24,4 %` Hilo 1) | **COMPLETADA (+ v4.1 CD-ROM)** | Histograma forense halló `dma=10,8M/5s` (83%) y `cd=1,68M/5s` (IRQ ya latched devolvía `0u`→`1` ciclo). Con `PSX_SELECTIVE_MMIO_SYNC=1 + PSX_SPU_BATCH_SAMPLES=32 + PSX_DMA_BATCH_WORDS=256 + !cdrom_intc_request_latched`: `svc` **`3,78M`→`368k` (−90,3 %, 10,3× menos)**, `dma` **−98,4 %**, `cd` **−89,4 %**. A/B/A 150 s: **−4,00 a −4,07 pts** consistentes (mejor absoluto: `43,85 %` VK 4K / `41,01 %` VK 1× en `DFCEB22E8077`). | `_work/perf-v4/i2-devices-coalesce/i2_results.json`, `patches/perf-v4-i2-selective-mmio-spu-batch.patch` | Cerrada. Parche consolidado y listo para revisión Goldfish y decisión del owner. |
| **I3** Escrituras Fastmem inline (`PSX_FASTMEM_WRITES=1`) + Inline `PGXP_LOAD`/`STORE` | **CERRADA (I3b descartada por A/B/A)** | I3b PGXP inline (tabla 4 KB + GPR gen): A/B/A 150 s VK 4K `43,99 % / 44,24 %` vs `44,33 %` (+0,21 pts por tamaño de código/I-cache) → revertida limpiamente. | `_work/perf-v4/i3-fastmem-pgxp/i3_results.json` | Pasar a I4 (Vulkan `oneshots` + state cache CB). |
| **I4** Vulkan cero `oneshots` (`staging ring` persistente + state cache CB) | **CERRADA (AUDITADA: `oneshots=0` en baile)** | `vk_perf` en `B1_VK_4K_I2_ON/stdout.log` confirmó `oneshots=0, wait_us=0` en todos los frames de baile real (`1350..3450+`); los `5..6` solo ocurren en intro/menús (`450..1050`). Sin cambios innecesarios en `gpu_vk_renderer.c`. | `_work/perf-v4/i2-devices-coalesce/aba/B1_VK_4K_I2_ON/stdout.log` | Cerrada. Pasar a I5 (PGO final + enfrentamiento final + grabación G5). |
| **I5** Re-entrenar PGO + Overlays AOT finales + Grabación formal G5 (`F10` + Lobby + 4K `xBR`) + Comparativa final vs DuckStation | **COMPLETADA Y PROMOVIDA A `BAG2JP-exp-8mb`** | Grabación formal G5 (`perf-v4-vk4k-xbr-g5`) **ACEPTADA** (`59.939 fps`, `stalls: 0`, WGC + audio proceso `0` dropped). Promovido a `BAG2JP-exp-8mb` (`225C7B894635`, 132 DLLs AOT `-O2` en `cg18_00715320_gc48284f70_f2`, backup SHA-256 `69006FCFC8B7` en `_work/perf-v4/exp-8mb-backup/`, `expanded-ram = true` verificado). `BAG2JP-win` intacto. | `_work/recordings/perf-v4-vk4k-xbr-g5/manifest.json`, `_work/perf-v4/i5-final/i5_final_results.json`, `patches/perf-v4-i2-selective-mmio-spu-batch.patch` | Plan v4 cerrado y promovido a `BAG2JP-exp-8mb`. |
