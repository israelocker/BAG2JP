---
id: perf-next-longterm-plan
title: "Plan maestro de optimización a largo plazo — BAG2JP-perf-next (SUCEDIDO por perf-duckstation-parity-plan.md)"
status: superseded
superseded_by: "plans/pending/perf-duckstation-parity-plan.md"
created: "2026-12-02"
updated: "2026-12-02"
owner_approved_isolation: true
baseline_exe_sha256: "B85178B9AA74CB7DDB83B225B38B4716003343267B2937472A2F6CCCED97EF18"
framework_pin: "psxrecomp=1a3fc0db (2026-10-26)"
---

> **AVISO:** Este plan v1 fue **sucedido** por `plans/pending/perf-duckstation-parity-plan.md` tras analizar los logs/perfiles de Fase 0–3B y detectar 7 causas raíz concretas de CPU frente a DuckStation (`idle_skip disabled`, bug de resolución 1× en 3B, 49 % del hilo de render en rectángulos software, 24 % de busy-spin y el salto a Downcount + Fastmem + PGXP inline). Conserva aquí el registro histórico de Fase 0–3B.

# Plan maestro de optimización a largo plazo (`BAG2JP-perf-next`)

> **Guía para cualquier agente que retome este plan:** lee este documento completo de arriba abajo antes de ejecutar comandos o editar archivos. Contiene el contexto exacto, los experimentos que **NO** debes repetir, las trampas conocidas, los archivos reales implicados, los criterios de aceptación y los puntos donde debes detenerte a pedir autorización al owner.

---

## 0. Objetivo, contexto y reglas innegociables

### 0.1 Objetivo
Reducir el consumo de CPU y GPU de `BAG2JP.exe` (port nativo standalone de PC basado en `PSXRecomp`) para acercarlo al nivel de DuckStation en equipos de gama baja, **sin** renunciar a:
- Ejecutable `.exe` standalone de PC (sin emulador externo).
- Todos los mods nativos en C/C++ de BAG2JP (contenido BAG1, 8 MB RAM, audio HQ, intro HD, online/lobby, UI).
- Calidad visual por defecto intacta (`4K / 9×`, texturas HD, PGXP activo) — cualquier recorte gráfico solo puede ir en un preset **opcional** `"Gama baja"` (Fase 3B).
- Parches genéricos sobre `PSXRecomp` limpios y sin *hardcodes* de BAG2JP, reutilizables por la comunidad (`RetroPortingToolKit/psxrecomp`).

### 0.2 Punto de partida medido (2026-12-02)
- **Referencia DuckStation (OpenGL 1× + VSync):** `17,3 %` de 1 núcleo lógico · `557 MB` RAM · `4,3 %` GPU 3D · `59,9 FPS`.
- **Port BAG2JP original (4K fijo, antes de optimizaciones):** `~125–130 %` de 1 núcleo · hilos `~64 % + 58 %` · `~16 %` GPU 3D.
- **Nuevo baseline en `BAG2JP-perf-next` (`B85178B9…`, con `PSX_FB_CACHE=1` + `PSX_RUNTIME_IPO=ON` + `TCC f2`):**
  - **CPU total (4K fijo, A/B/A 150 s):** **`89,06 %`** de 1 núcleo (controles `123,92 %` y `126,58 %` → **−28,9 %**).
  - **Hilo principal:** **`56,9 %`** de 1 núcleo (antes `63,3–64,5 %`).
  - **Hilo de render:** **`29,0 %`** de 1 núcleo (antes `57,1–58,1 %`).
  - **GPU 3D:** **`6,32 %`** (antes `15,82–16,09 %` → **−60 %**).
  - **Cadencia en baile:** **`60,136 VBL/s`** (`0 s < 57`), grabación formal `_work/recordings/fbc2-flow-accepted4` con `manifest.json` `"accepted": true`.

### 0.3 Mapa de carpetas: qué SÍ y qué NO tocar

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR** sin orden explícita nueva del owner. |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental de contenido (Frida / Beta) | **PROHIBIDO TOCAR** desde este plan. |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido/releases | **SOLO LECTURA** como fuente para clonar el árbol aislado (no modificarlo ni dejar cambios ahí). |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas de este plan | **PERMITIDO**, siempre con backup y restauración por SHA-256 tras cada prueba y preservando los 2 mods 8 MB RAM (`psx.enhancement.8mb-ram` + `bag2jp.experimental.expanded-ram`). |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado (crear en Fase 0.2) | **PERMITIDO** para editar `psxrecomp/`, compilar y correr tests. |
| `D:\Dev\Recomp\BAG2JP\patches\` | Parches reproducibles del framework | Guardar aquí solo parches limpios y verificados con replay. |
| `D:\Dev\Recomp\BAG2JP\_work\perf-next\` | Logs, perfiles, preimágenes y resultados de este plan | Guardar aquí toda evidencia temporal/de medida. |

### 0.4 Trampas críticas que TODO agente debe conocer antes de empezar

1. **`PSX_FB_CACHE=1` ES OPT-IN POR VARIABLE DE ENTORNO:** en el parche `patches/psxrecomp-gl-framebuffer-cache.patch:34`, `s_fbc_on = (e && e[0] == '1')`. Si ejecutas `BAG2JP-perf-next\BAG2JP.exe` sin `PSX_FB_CACHE=1`, el parche queda **desactivado** y la CPU volverá a ~125 %. Pasa siempre `PSX_FB_CACHE=1` en tus scripts de medición hasta que Fase 0.1 valide el menú del host y se decida cambiar el default en `perf-next`.
2. **NO sobrescribas `mods/state.toml` con `CRLF`:** `Path.write_text()` en Python bajo Windows convierte `\n` a `\r\n` y rompe el parser de `state.toml` del juego. Usa siempre `write_bytes(...)` o `newline="\n"`.
3. **Preserva SIEMPRE 8 MB RAM (regla del owner 2026-12-01):** `bag2jp.experimental.expanded-ram` y `psx.enhancement.8mb-ram` deben permanecer instalados y habilitados en `BAG2JP-perf-next` en todo momento.
4. **Prohibido mezclar sesiones en benchmarks:** la carga de fondo de Windows varía ±5–10 % entre horas. **Toda medición válida debe ser A/B/A (`control A1 → candidato B → control A2`) en la misma sesión**, 150 s por corrida, 4K fijo, mismos ajustes gráficos. Un ahorro < 5 % frente al mejor control se considera ruido.
5. **No instalar SDKs/paquetes del sistema sin permiso del owner:** instalar `vulkan-headers`, `glslc`, Vulkan SDK u otros paquetes en Windows/WSL requiere autorización explícita (`AGENTS.md`).
6. **Ghidra MCP (`AGENTS.md`):** obligatorio si una tarea toca lógica MIPS del juego, direcciones RAM del juego o hooks de juego. Si la subfase toca **exclusivamente** el runtime C/C++ del host (GPU/Vulkan/codegen genérico/pacing), Ghidra no aplica, pero anota en el log por qué se omitió.
7. **Build siempre con `-j 2` y sin builds paralelos:** mantener un único proceso de compilación WSL/`llvm-mingw` hasta que termine.
8. **Aceptación visual obligatoria:** ningún cambio gráfico o de codegen se da por bueno solo por compilar o ahorrar CPU. Requiere grabación formal (`manifest.json` `"accepted": true`, video + audio del juego), inspección de fotogramas y revisión en frío (Goldfish según `notes/goldfish-review.md`).

---

## 1. Memoria institucional: qué YA se probó el 2026-12-02 (NO REPETIR)

Antes de proponer o codificar una idea, comprueba esta tabla. Todos los detalles están en `_work/perf-opt/experiments.md` y `_work/perf-investigation-status.md`.

| Experimento | Resultado medido (4K o matched 150 s) | Veredicto | Por qué NO repetirlo igual |
|---|---|---|---|
| `PSX_FB_CACHE=1` + `fbc_reset` + `pres_record` fix | CPU `123,9 / 89,1 / 126,6 %` (**−28,9 %**), GPU `15,8 → 6,3 %` | **GANADOR (ya en `B85178B9`)** | Parche ya guardado en `patches/psxrecomp-gl-framebuffer-cache.patch`. |
| `PSX_RUNTIME_IPO=ON` (ThinLTO) | CPU `120,0 / 106,0 / 113,7 %` (**−9,3 %** solo) | **GANADOR (ya en `B85178B9`)** | Mantener siempre `PSX_RUNTIME_IPO=ON` en `perf-next`. |
| Overlays `TCC f2` (`--flavor 2`, 52 DLLs) | CPU `125,2 / 117,0 / 122,6 %` (**−5,6 %** solo) | **GANADOR PARCIAL** | Funciona, pero en Fase 1A buscamos compilar overlays AOT o cobertura completa sin caché externa. |
| `pacing-us` (`psx_host_sleep_micros`, spin 300 µs) | CPU `169,0 %` (peor), VBL `58,8 avg / 73 max` | **RECHAZADO** | `host_time.c` **ya usa** `CREATE_WAITABLE_TIMER_HIGH_RESOLUTION`. Dormir en µs con 300 µs rompió la cadencia (`_work/perf-opt/rejected-pacing-us.patch`). |
| Máscara espacial VRAM en `duck_texture_pack_invalidate` | CPU `127,0 / 121,4 / 119,5 %` (ruido) | **RECHAZADO** | Aunque 99,999 % de llamadas no intersectan, el ahorro total no superó el ruido. |
| VBO en anillo (`gpu_gl_renderer.c`) | CPU `119,3 / 123,0 / 114,5 %` (+5,2 % peor) | **RECHAZADO** | Empeoró CPU y GPU en el driver NVIDIA OpenGL. |
| Saltar triángulos nativos por CPU (`PSX_HD_SKIP_NATIVE_TRIS`) | CPU `129,1 / 127,3 / 129,3 %` (−1,4 % ruido) | **RECHAZADO** | Se demostró seguro (0 mismatches en 4,94 M checks), pero no era el cuello de botella real. |
| Cola de render 1 vs 2 frames | CPU `126,5 %` vs `113,1 / 132,7 %` | **RECHAZADO** | Sin ahorro claro. |
| Quitar hilo de render / hilo de presentación | Sin render: baja a `53,5 VBL/s`. Sin present: GPU sube a `26 %` | **RECHAZADO** | Rompe cadencia o empeora GPU. |
| VSync del driver / `PSX_GL_PERF=0` | Dentro del rango de controles / +0,9 % | **RECHAZADO** | Neutros. |
| PGO solo (`IPO OFF`) | CPU `129,1 / 113,5 / 118,1 %` (−3,8 % vs mejor control) | **NEUTRO SOLO** | Solo re-evaluar al final de Fase 1 combinándolo con IPO + codegen nuevo (Fase 1D). |
| Saltar `psx_pgxp_alu` si no hay sombra viva (ingenuo) | Revisión estática detectó riesgo de estado corrupto | **RECHAZADO NAIVE** | `LUI` y ciertos `ORI` crean precisión desde constantes; `pv_reset` conserva palabra/generación y `MOVE` la consulta. Solo optimizar operaciones con semántica probada (Fase 1C). |
| Apagar PGXP (`PSX_GEOMETRY_CORRECTION=0`, `PSX_PERSPECTIVE_TEXTURING=0`) | Ahorra **~14 %** CPU (`167 → 144 %`) | **SOLO PRESET GAMA BAJA** | Regresa wobble/texturas afines; prohibido en default, permitido solo en preset opt-in (Fase 3B). |

---

## 2. Anatomía del consumo restante (`89 %` CPU en `B85178B9…`)

Tras bajar el hilo de render a la mitad con `fb-cache`, **el reparto actual cambió de forma decisiva**:

1. **Hilo principal = `56,9 %` de 1 núcleo (ahora es el 2× más grande que el render):**
   Al inspeccionar el código C generado (`generated/SLPM_862.19_full_00.c:28-84`) y sus flags en `build-win-codex/build.ninja:1445` (`-DPSX_ENABLE_BLOCK_CYCLES=1 -DPSX_PGXP=1 -DPSX_NO_DEBUG_TOOLS=1 -DPSX_OVERLAY_FLAVOR=2 -O3 -flto=thin`), se ve que **por cada instrucción MIPS recompilada** se ejecuta hoy:
   - `psx_icache_fetch(cpu, pc)` cada línea de caché (4 instrucciones).
   - `psx_cyc_step(cpu, ...)` en **cada instrucción** (no solo una vez por bloque básico).
   - `PGXP_ALU(opcode, dst, s1, s2)` en **cada instrucción ALU** (incluso `move $a2, $zero`, `li $a1, -1`, `lui $a3, 0x8009`), que entra en `pgxp.cpp` a decodificar opcode/registros en tiempo de ejecución.
   - Además, los overlays que caen al intérprete ejecutan `exec_one_fetched_inner` + `psx_mod_instruction` (que hace `std::lower_bound` en cada instrucción interpretada aunque `game.toml:36` solo tiene 10 PCs registrados).
   - Y `frame_pacing.c:72-74` hace *busy-spin* con `SDL_GetPerformanceCounter()` (`RtlQueryPerformanceCounter`) durante los últimos 1–2 ms de cada frame.

2. **Hilo de render + driver OpenGL = `29,0 %` de 1 núcleo (`GPU 3D = 6,32 %`):**
   - Sigue corriendo sobre OpenGL (`nvoglv64.dll`), que además en gráficas integradas AMD/Intel de gama baja tiene mucho más overhead que en una RTX 3090.
   - Existe un backend Vulkan en `psxrecomp/runtime/src/gpu_vk_renderer.c` (3599 líneas, con PGXP, widescreen y `present_cpu`), pero hoy está desactivado (`PSX_ENABLE_VULKAN=OFF`) porque faltan `vulkan-headers` + `glslc` en WSL/Windows, y además presenta **4 brechas concretas de paridad** auditadas para BAG2JP (detalladas en Fase 2).

> **Por qué el orden de fases es Fase 0 → Fase 1 (Hilo principal/Codegen) → Fase 2 (Vulkan) → Fase 3 (Pacing + Preset Gama baja):**
> Atacar primero el **hilo principal (`56,9 %`)** no requiere instalar ningún SDK externo, no depende de reescribir `recomp-ui` en Vulkan y ataca el bloque más grande de CPU actual. Después, **Fase 2 (Vulkan)** ataca el `29 %` restante de render y beneficia especialmente a GPUs modestas AMD/Intel.

---

## 3. Protocolo estándar obligatorio para CADA subfase

Un agente debe seguir estos **7 pasos en orden estricto** para cualquier cambio de código:

1. **Preimagen y hashes:** antes de editar nada, registrar SHA-256 de los archivos fuente a modificar y de `BAG2JP-perf-next\BAG2JP.exe`, `settings.toml`, `game.toml`, `mods\state.toml` en `_work\perf-next\<subfase>\before.json`.
2. **Cambio mínimo y acotado:** editar solo en `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` (nunca en `BAG2JP-codex-build`). Ningún cambio de código de `PSXRecomp` puede contener nombres, IDs ni direcciones fijas de BAG2JP.
3. **Pruebas unitarias / host (gate obligatorio antes de compilar el juego):** ejecutar los tests relevantes del runtime/recompilador (`ctest` o compilación directa del test C/C++/Python). Si un test falla, **detenerse y corregir**; nunca desactivar tests.
4. **Compilar con `-j 2` (un solo proceso):** compilar `psx-runtime` en el árbol aislado con `PSX_RUNTIME_IPO=ON` y guardar el binario como `_work\perf-next\<subfase>\BAG2JP-<subfase>.exe` y su SHA-256.
5. **Medición A/B/A en misma sesión (`BAG2JP-perf-next`):**
   - Correr `A1 (baseline actual) → B (candidato) → A2 (baseline actual)` en 4K fijo, 150 s cada corrida, con `PSX_FB_CACHE=1` activo en ambos si se compara sobre OpenGL.
   - Registrar en `_work\perf-next\log.md`: CPU total (% de 1 núcleo), hilos top 1/2, GPU 3D, RAM WS, `vbl/s` en baile (`root=0x0F`), segundos `< 57 VBL/s`, y carga de sistema de fondo.
   - **Regla de corte:** si `B` no mejora **al menos 5 % frente al mejor control** (o al menos 15 % en el subsistema objetivo) o degrada `vbl/s` (`> 0 s < 57` en baile), **REVERTIR**, restaurar `BAG2JP-perf-next` por hash, documentar el descarte y pasar a la siguiente subfase.
6. **Validación grabada formal (solo para ganadores del A/B/A):**
   - Grabar con el grabador oficial (`tools/test/bag2_record.py` / `record_fbc2_versus.py` adaptado a `BAG2JP-perf-next`) hasta obtener `manifest.json` con `"accepted": true` y audio de proceso.
   - Inspeccionar fotogramas clave (menú, selector, baile 4K, fever/transición, retorno al selector, lobby y menú del host) para verificar 0 artefactos.
   - Ejecutar revisión en frío (Goldfish, ver `notes/goldfish-review.md`) sobre el parche generado y guardar el parche limpio en `patches/` verificando replay sobre preimagen.
7. **Actualizar la tabla de estado (Sección 6) y restaurar hashes** si el cambio no está promovido todavía.

---

## 4. Fases detalladas y pasos atómicos

### Fase 0 — Cerrar el último fleco de `B85178B9…` y preparar el entorno aislado

#### Paso 0.1 — Validar el menú del host (`recomp-ui`) con `PSX_FB_CACHE=1`
- **Por qué:** en `fbc2-flow-accepted4`, el baile, selector y Online Lobby salieron perfectos, pero el menú del host (`F10` / `recomp-ui`) no se abrió. Además `patches/psxrecomp-gl-framebuffer-cache.patch` añadió `fbc_reset()` tras `psx_host_overlay_draw` precisamente para ese menú.
- **Acción:**
  1. Lanzar `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next\BAG2JP.exe` con `PSX_FB_CACHE=1` (usando `Invoke-Interactive.ps1` / grabador del proyecto, nunca `Start-Process` directo).
  2. Abrir el menú del host (`recomp-ui`), navegar por sus pestañas (Video, Audio, Controles, Mods), cerrarlo y confirmar que la pantalla del juego y el baile continúan sin corrupción ni pantalla negra.
  3. Guardar grabación aceptada + fotogramas del menú abierto y del juego tras cerrarlo en `_work/perf-next/phase0-host-menu/`.
- **Criterio de éxito:** grabación aceptada con menú del host visible y limpio, sin errores GL ni artefactos al cerrarlo.
- **Decisión para el owner tras 0.1:** preguntar si autoriza cambiar `PSX_FB_CACHE` a **activado por defecto** únicamente dentro de `BAG2JP-perf-next` (con `PSX_FB_CACHE=0` como escape) y/o si desea promover `patches/psxrecomp-gl-framebuffer-cache.patch` a `BAG2JP-exp-8mb`.

#### Paso 0.2 — Crear el árbol de build aislado `BAG2JP-perf-next-build`
- **Por qué:** `BAG2JP-codex-build` sirve para el trabajo de contenido/releases y **no** debe quedar sucio con experimentos de motor.
- **Acción:**
  1. Clonar/copiar `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` a `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` (excluyendo `build-win-codex/` para no copiar 2+ GB de objetos viejos y evitar rutas internas cruzadas en `CMakeCache.txt`).
  2. Verificar `git status` dentro de `BAG2JP-perf-next-build\BAG2JP\psxrecomp` y aplicar `patches/psxrecomp-gl-framebuffer-cache.patch`.
  3. Configurar CMake en `build-win-perf-next` usando exactamente la misma toolchain WSL/`llvm-mingw` de `tools/workflow/bag2_workflow.py` (`CMAKE_BUILD_TYPE=Release`, `PSX_RUNTIME_IPO=ON`, `-j 2`).
  4. Compilar `psx-runtime` y verificar que arranca correctamente en `BAG2JP-perf-next` con los mismos números A/B/A de `B85178B9…` (~89 % CPU en 4K con `PSX_FB_CACHE=1`).
- **Criterio de éxito:** build limpio en `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP\build-win-perf-next\BAG2JP.exe`, cero cambios en `BAG2JP-codex-build`, `BAG2JP-exp-8mb` ni `BAG2JP-win`.

#### Paso 0.3 — Nuevo perfilado de símbolos sobre el baseline `89 %`
- **Por qué:** el perfil actual (`_work/perf-compare/prof-nto3/report.txt`) se tomó **antes** de `fb-cache` e `IPO`. Necesitamos saber exactamente qué funciones ocupan hoy el `56,9 %` del hilo principal y el `29,0 %` del hilo de render en `B85178B9…`.
- **Acción:**
  1. Generar tabla de símbolos `.nm.txt` del ejecutable de `0.2`.
  2. Ejecutar `tools/test/thread_sampler.py` (60 s en baile 4K fijo, con `PSX_FB_CACHE=1` y caché TCC f2) y guardar en `_work/perf-next/phase0-profile/report.txt` y `callers.txt`.
  3. Ordenar el top-20 de funciones por hilo (hilo 1 principal y hilo 2 render) y confirmar las prioridades de las subfases 1A, 1B y 1C antes de editar código.
- **Criterio de éxito:** `report.txt` + resumen de porcentajes reales por subsistema (PGXP, ciclos, icache, intérprete, mod hooks, pacing, render GL) guardado en `_work/perf-next/phase0-profile/summary.md`.

---

### Fase 1 — Optimización del hilo principal (`56,9 %` de 1 núcleo, sin SDK externos)

> **Regla de entrada:** no empezar Fase 1 sin haber completado Paso 0.3 (el nuevo perfil dice cuánto pesa cada subfase).

#### Subfase 1A — Eliminar overhead del intérprete y de `psx_mod_instruction`
- **Archivos implicados:**
  - `psxrecomp/runtime/src/dirty_ram_interp.c` (línea ~1544: `if (g_psx_mod_instruction_hooks) psx_mod_instruction(...)`).
  - `psxrecomp/runtime/src/mod_runtime.cpp` (líneas ~3811–3854: `psx_mod_instruction`, `psx_mod_memory_address`).
  - `psxrecomp/recompiler/` y `game.toml` / `overlays.json` (sharding AOT de overlays).
- **Qué hacer:**
  1. **Medir cuánto queda en intérprete (`exec_one_fetched_inner`):** comprobar en el perfil de 0.3 cuántas muestras siguen en `exec_one_fetched_inner` cuando la caché `TCC f2` está activa.
  2. **Filtro O(1) inline para hooks de instrucción:** cuando `active_instruction_hooks()` se actualiza, construir una tabla/filtro compacto (ej. `min_pc`, `max_pc` + bitset o hash table abierta de 64 entradas con los PCs exactos — BAG2JP solo tiene 10 en `game.toml:36`). Comprobar ese filtro inline antes de llamar a `psx_mod_instruction` y `psx_mod_memory_address` (eliminando `std::lower_bound` por instrucción).
  3. **Overlays AOT (si el intérprete sigue > 3 % del hilo principal):** investigar el soporte existente de overlays estáticos en `psxrecomp` (`overlays.json` / `psxrecomp_cli.py`) para compilar los overlays de BAG2JP directamente dentro de `BAG2JP.exe` (evitando tanto el intérprete como las DLLs externas de TCC).
- **Tests obligatorios:** `runtime/tests/test_mod_runtime.cpp`, `test_mod_immediate.c`, verificación de todos los mods activos de BAG2JP (BAG1 content, 8 MB RAM, anim-trace, netsync).
- **Criterio de éxito:** A/B/A 4K con bajada clara del hilo principal + verificación de que los 10 `mod_instruction_sites` de BAG2JP disparan exactamente igual.

#### Subfase 1B — Coalescer contabilidad de ciclos e `icache` por bloque básico (`PSX_ENABLE_BLOCK_CYCLES`)
- **Archivos implicados:**
  - `psxrecomp/recompiler/src/full_function_emitter.cpp` (emisión de `psx_cyc_step`, `psx_icache_fetch`, `psx_slice_block`).
  - `psxrecomp/recompiler/src/basic_block.cpp`, `psxrecomp/recompiler/src/code_generator.cpp`.
  - `psxrecomp/runtime/src/psx_cycles.c` y `psxrecomp/runtime/include/psx_cycles.h` (o header donde se definen `psx_cyc_step` / `psx_cyc_charge` / `psx_cyc_load_word`).
- **Problema observado en el código real (`SLPM_862.19_full_00.c:36-80`):**
  Hoy el emisor genera `psx_cyc_step(cpu, mask)` en **cada instrucción** y `psx_icache_fetch(cpu, pc)` en cada línea de caché, incluso en secuencias puramente aritméticas sin accesos a memoria ni MMIO ni ramas.
- **Diseño seguro paso a paso:**
  1. Leer primero `psx_cycles.c` y los tests `runtime/tests/test_psx_cyc_batch.c`, `test_psx_cycle_event_boundaries.c`, `test_psx_guest_cycle_scale.c`, `test_psx_guest_cycle_scale_gate.c` para entender exactamente qué invariantes de timing exigen los dispositivos (SPU, CD-ROM, DMA, timers, VBlank).
  2. Identificar secuencias contiguas dentro de un mismo bloque básico sin side-effects observables (sin cargas/escrituras de memoria, sin COP0/COP2/GTE, sin ramas ni hooks de mod): acumular su coste de ciclos en **una sola suma de bloque** (`psx_cyc_charge_block` / `cpu->cycles += N`) antes del siguiente punto de sincronización (acceso a memoria, MMIO, fin de bloque o salto).
  3. Hacer el cambio opt-in mediante una opción de codegen/CMake (ej. `-DPSX_COALESCE_BLOCK_CYCLES=1`) para poder hacer A/B/A limpio comparando el mismo código con y sin coalescing.
  4. Regenerar `generated/SLPM_862.19_full_*.c` en `BAG2JP-perf-next-build` y compilar.
- **Tests obligatorios:** todos los `test_psx_cyc*` y `test_overlay_store_cycle_barrier.c` en verde + verificar que la sincronización de ritmo/audio de BAG2JP (60,14 VBL/s, audio sin desync ni underruns) sigue exacta en una canción completa grabada.
- **Criterio de éxito:** tests de ciclos en verde, reducción medible del hilo principal en A/B/A 4K, y canción completa grabada con `accepted: true` y sincronización de audio verificada.

#### Subfase 1C — Especialización segura de hooks PGXP (`pgxp_hook_emitter.cpp` + `pgxp.cpp`)
- **Archivos implicados:**
  - `psxrecomp/recompiler/src/pgxp_hook_emitter.cpp` (solo 168 líneas — fácil de auditar completo).
  - `psxrecomp/runtime/src/pgxp.cpp` y `psxrecomp/runtime/include/pgxp_hooks.h`.
- **Lección ya aprendida (NO violar):** la revisión estática anterior demostró que **NO** se puede saltar `psx_pgxp_alu` solo por falta de sombra en los operandos, porque `LUI`/ciertos `ORI` crean precisión desde constantes, `pv_reset` actualiza `word` y `gen` aunque `flags = 0`, y `MOVE` consulta `gen`.
- **Diseño seguro (100 % equivalente bit a bit en estado PGXP):**
  1. Hoy `pgxp_hook_emitter.cpp` emite la llamada genérica `PGXP_ALU(0xINSTR, dst, s1, s2)` para todas las ALU, y `psx_pgxp_alu()` en `pgxp.cpp:1195` hace: comprobar `g_pgxp_active`, comprobar `s_cpu_mode`, llamar a `alu_halves()`, extraer `op`/`funct`/`rd`/`rs`/`rt` con máscaras y hacer un `switch` enorme en **tiempo de ejecución**, aunque el opcode era **constante en tiempo de compilación**!
  2. Crear helpers inline/especializados en `pgxp_hooks.h` / `pgxp.cpp` para los casos más frecuentes cuando `s_cpu_mode == 0`:
     - `PGXP_RESET_REG(rd, result)` para instrucciones que en `!s_cpu_mode` **siempre** hacen únicamente `pv_reset(&s_gpr[rd], result)` (ej. `SLT`/`SLTU`/`SLTI`/`SLTIU`, `ADD`/`SUB` cuando no son `MOVE`, etc. — verificar caso por caso en `pgxp.cpp:1209-1380`!).
     - `PGXP_MOVE(rd, rs, result)` especializado sin decodificar opcode.
     - `PGXP_LUI(rd, result)` especializado sin decodificar opcode.
     - Comprobación rápida `if (!g_pgxp_active)` inline en la macro antes de saltar a la función C++ (evita coste de llamada si PGXP está apagado, y con ThinLTO permite inlinear el fast-path de `pv_reset` cuando está encendido).
  3. Escribir un test diferencial de equivalencia de estado (`PGXPValue` completos en `s_gpr[0..31]`, `s_gpr_s`, `flags`, `gen`, `value`) comparando la ruta antigua `psx_pgxp_alu` vs los nuevos helpers especializados sobre todas las instrucciones MIPS ALU con `s_cpu_mode = 0` y `s_cpu_mode = 1`.
- **Tests obligatorios:** `test_pgxp.cpp`, `test_pgxp_session.cpp`, `test_pgxp_word_shadow.cpp`, `test_pgxp_untracked_store.c` + nuevo test diferencial de equivalencia en verde.
- **Criterio de éxito:** 0 diferencias de estado PGXP, bajada medible del hilo principal en A/B/A 4K, y grabación formal 4K aceptada sin wobble ni regresiones de perspectiva.

#### Subfase 1D — Re-evaluación de PGO combinado (`IPO + 1A + 1B + 1C`)
- **Acción:** una vez estabilizados los ganadores de 1A–1C, entrenar PGO (`PSX_PGO=generate` → campaña 150 s → `llvm-profdata merge` → `PSX_PGO=use` con `PSX_RUNTIME_IPO=ON`) y medir A/B/A 4K frente al combo sin PGO. Adoptar solo si aporta ≥ 5 % adicional claro.

---

### Fase 2 — Backend Vulkan + paridad completa para BAG2JP (`29 %` de render + GPUs gama baja)

> **PUNTO DE PARADA OBLIGATORIO ANTES DE EMPEZAR FASE 2:**
> Al 2026-12-02, **NO** existen `vulkan/vulkan.h` ni `glslc` en WSL Ubuntu ni `C:\VulkanSDK` en Windows. Antes de instalar paquetes o descargar Vulkan SDK / `glslc`, **detenerse y pedir autorización al owner**.

#### Paso 2.0 — Prerrequisito de toolchain Vulkan (requiere autorización del owner)
- **Cómo detecta Vulkan CMake (`psxrecomp/runtime/runtime.cmake:2410-2505`):**
  - Solo necesita en compilación: headers `vulkan/vulkan.h` (+ `vk_video/`) y el compilador de shaders `glslc` (para generar `vk_shaders_spv.h` desde `psxrecomp/runtime/shaders/*.vert|frag|comp`).
  - **NO** enlaza `vulkan-1.dll` en compilación: carga Vulkan dinámicamente en runtime vía `SDL_Vulkan_LoadLibrary` + `vkGetInstanceProcAddr` (el `.exe` sigue siendo portable y cae a software/OpenGL si el PC no tiene Vulkan).
  - En WSL Ubuntu bastan los paquetes `libvulkan-dev` (o Vulkan-Headers) + `glslc` (o un directorio local `$VULKAN_SDK` apuntando a headers + `glslc`). `runtime.cmake:2450-2476` ya maneja automáticamente el staging de headers para cross-compile `llvm-mingw`.
- **Decisión adicional para el owner antes de codificar Fase 2:** consultar si prefiere:
  - **(a)** Desarrollar las piezas faltantes sobre nuestro pin actual `psxrecomp=1a3fc0db`, o
  - **(b)** Inspeccionar primero qué trajo `RetroPortingToolKit/psxrecomp` upstream (`v0.3.4–v0.3.7`) en `gpu_vk_renderer.c` para portar solo los parches relevantes al árbol `perf-next-build`.

#### Subfase 2A — Compilación, smoke test y benchmark base de Vulkan (`1×–4×`)
- **Acción:**
  1. Configurar `BAG2JP-perf-next-build` con `-DPSX_ENABLE_VULKAN=ON` y comprobar en el log de CMake: `Vulkan backend: headers ..., glslc ...` y `-DPSX_HAVE_VULKAN=1`.
  2. Correr todos los tests Vulkan existentes en `psxrecomp/runtime/tests/`:
     - `test_vk_build_default.py`
     - `test_vk_color_self_barrier.py`
     - `test_vk_command_buffer_batching.py`
     - `test_vk_draw_area_batch_boundary.py`
     - `test_vk_mailbox_policy.py`
     - `test_vk_present_timing.py`
     - `test_vk_present_wait_stage.py`
     - `test_vk_staging_cache.py`
  3. Lanzar `BAG2JP-perf-next` con `renderer = "vulkan"` en `settings.toml` (resolución `4×`, sin HD aún) y medir CPU del hilo de render y GPU 3D frente a OpenGL + `PSX_FB_CACHE=1` a la misma resolución `4×`.
- **Gate de continuidad (muy importante):** si Vulkan a `4×` **no** reduce claramente la CPU del hilo de render frente a OpenGL + `fb-cache` (o si presenta inestabilidad grave en el backend actual), **informar al owner con los datos antes de invertir semanas en las 4 brechas de paridad de 2B**.

#### Subfase 2B — Cerrar las 4 brechas de paridad auditadas en `gpu_vk_renderer.c`
Cada brecha se implementa y verifica como un hito independiente (en este orden):

1. **Brecha 1 — Escala interna hasta `9×` / 4K:**
   - Hoy `gpu_vk_renderer.c:2618` fija `if (scale >= 1 && scale <= 4) s_scale = scale;`.
   - Levantar el tope de forma segura consultando `VkPhysicalDeviceLimits::maxImageDimension2D` (1024×9 = 9216 px; muchas GPUs modernas soportan 16384 o 32768, y las de gama baja 8192 → hacer *clamp* limpio al máximo soportado por la GPU).
   - Verificar que `s_vram_img`, staging buffers y blit de presentación funcionan a 9× sin errores de validación Vulkan.

2. **Brecha 2 — Integración de `duck_texture_pack` / `gpu_hd_textures.cpp` (texturas HD):**
   - Hoy `gpu_vk_renderer.c` no tiene llamadas a `gpu_hd_textures` / `duck_texture_pack`.
   - Replicar la interfaz limpia de `gpu_hd_textures.cpp` (lookup por página/CLUT, decodificación, subida a `VkImage` cacheada con pool de descriptors/samplers, invalidación en `vkb_vram_write` / `vkb_vram_transfer_in` / `vkb_copy_rect`, y blending en `geo_tex.frag`).
   - **Clave de eficiencia:** mantener la copia CPU solo para transferencias (`A0`/`80`/`02`) necesarias para el hash del pack HD — no reintroducir un rasterizador de triángulos por CPU si Vulkan ya es autoritativo en GPU.
   - Validar en 4K con el pack HD de BAG2JP activo comparando fotogramas contra OpenGL.

3. **Brecha 3 — Overlays de host (`recomp-ui` + `bag2jp_lobby_ui.c`):**
   - Hoy `build.ninja:2212` solo compila `imgui_impl_opengl3.cpp` y `gpu_vk_renderer.c` no invoca `psx_host_overlay_draw`.
   - Añadir soporte de overlay en Vulkan (`imgui_impl_vulkan.cpp` en `recomp-ui` + render pass de overlay sobre la imagen del swapchain justo antes de `vkQueuePresentKHR`, con sincronización/barriers correctas).
   - Verificar menú del host (`F10`), Online Lobby (`bag2jp_lobby_ui.c`), Room 1v1 y OSD/savestates sin errores de validación.

4. **Brecha 4 — Filtros de textura (xBR / bilinear / mipmaps / anisotrópico):**
   - Hoy `gpu_vk_renderer.c:1160,1769` fija `VK_SAMPLER_MIPMAP_MODE_NEAREST`.
   - Portar/habilitar filtrado de texturas equivalente a `game.toml` (`xbr`, `mipmap`, anisotrópico) en `geo_tex.frag` y los samplers de Vulkan (o degradación limpia cuando la GPU no soporte anisotropía).

#### Subfase 2C — Validación final Vulkan y empaquetado de parches para comunidad
- A/B/A 4K fijo 150 s comparando **Vulkan completo** vs **OpenGL + `fb-cache` + Fase 1** (CPU total, hilos 1/2, GPU 3D, RAM, VBL/s).
- Grabación formal aceptada cubriendo campaña completa, versus (retorno al selector), Online Lobby y menú del host.
- Revisión en frío (Goldfish) + verificación de capas de validación Vulkan (0 errores VUID).
- Extraer parches limpios en `patches/` (cero código específico de BAG2JP) listos para proponer como PR a `RetroPortingToolKit/psxrecomp`.

---

### Fase 3 — Pulido de Frame Pacing y Preset opcional `"Gama baja"`

#### Subfase 3A — Reducir el *busy-spin* final de `frame_pacing.c` sin romper cadencia
- **Hecho ya verificado:** `psxrecomp/runtime/src/host_time.c:52` **ya utiliza** `CreateWaitableTimerExW(..., CREATE_WAITABLE_TIMER_HIGH_RESOLUTION)` y `psx_host_sleep_micros()`, pero `pacing-us` (300 µs) rompió la cadencia (`58,8 avg / 73 max VBL/s`).
- **Qué probar (solo si `RtlQueryPerformanceCounter` sigue > 4 % en el perfil post-Fase 1):**
  1. Insertar `_mm_pause()` (en x86/x64) dentro del bucle `while (SDL_GetPerformanceCounter() < p->next_deadline)` en `frame_pacing.c:72-74` para reducir consumo energético/contención SMT sin alterar la lógica de sueño.
  2. Si Fase 2 (Vulkan) está lista, evaluar si el swapchain `VK_PRESENT_MODE_FIFO_KHR` permite ceder espera real en el hilo de presentación reduciendo el spin sin perder `60,14 VBL/s` ni provocar underruns de audio (recordar la nota de `frame_pacing.c:28-37`: el SPU depende de mantener exactamente 1 periodo por frame a largo plazo).
- **Criterio de éxito:** `60,14 VBL/s` clavados (`0 s < 57` en baile), 0 underruns de audio y bajada medible de CPU/energía.

#### Subfase 3B — Preset opcional `"Gama baja"` (opt-in para PCs modestos / laptops)
- **Por qué:** incluso con Fases 1 y 2 completadas, una laptop con gráfica integrada de 2015–2018 no debería arrancar por defecto a `4K / 9× + xBR + mipmap 8× + PGXP` (lo que hoy está en `game.toml:49-62`).
- **Qué implementar (sin cambiar el perfil estándar en equipos potentes):**
  - Añadir un selector de preset de rendimiento (p. ej. `Estándar (4K)` / `Equilibrado (1080p / 4×)` / `Gama baja (1×–2×)`) en la configuración/launcher (`settings.toml` / `recomp-ui`):
    - **Gama baja:** `internal_resolution = "1x"` (o `"2x"`), `texture_filtering = "nearest"` o `"bilinear"` (sin `xbr`), `anisotropic_filtering = 0`, `vsync = "on"` (evita los `63,7 VBL/s` de `"immediate"` que desperdician CPU), `PSX_FB_CACHE=1` (o Vulkan si Fase 2 ganó), y toggles visibles para PGXP (~−14 % CPU extra) y texturas HD.
  - Medir una campaña completa A/B del preset **Gama baja** sobre el ejecutable final de `perf-next` para documentar el suelo real de consumo frente a DuckStation (`17,3 %` CPU / `557 MB` RAM).
- **Criterio de éxito:** grabación formal aceptada del preset Gama baja (60 fps estables, audio perfecto, HUD/texto legibles) + tabla comparativa final `DuckStation vs BAG2JP Estándar (4K) vs BAG2JP Gama baja (1×)`.

---

## 5. Puntos de parada obligatorios (requieren decisión del owner)

Ningún agente puede cruzar estos límites por cuenta propia:
1. **Instalar componentes externos:** `libvulkan-dev` / `glslc` / Vulkan SDK en WSL o Windows (bloquea inicio de Fase 2).
2. **Cambiar el pin oficial de `psxrecomp`** en `framework_pins.txt` o importar commits masivos de upstream en vez de parches acotados.
3. **Activar `PSX_FB_CACHE=1` por defecto** en `BAG2JP-exp-8mb` o promover cualquier ejecutable/parche a `BAG2JP-win`.
4. **Cambiar cualquier ajuste gráfico por defecto** (resolución 4K, xBR, PGXP, texturas HD) fuera del preset opt-in de Fase 3B.
5. **Publicar PRs upstream, actualizar `BAG2JP-project-snapshot.tar.gz` o generar instaladores/releases.**

---

## 6. Estado vivo del plan (actualizar al cierre de cada sesión)

| Subfase | Estado | Evidencia / Artefacto | Próximo paso exacto |
|---|---|---|---|
| Base `BAG2JP-perf-next` creada (`B85178B9…`, mods 8 MB preservados) | **COMPLETADA** (2026-12-02) | `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next`, `patches/psxrecomp-gl-framebuffer-cache.patch`, `_work/recordings/fbc2-flow-accepted4` | Ejecutar Paso 0.1 |
| **0.1** Validar menú del host (`recomp-ui`) con `PSX_FB_CACHE=1` | **COMPLETADA (con nota)** (2026-12-02) | `_work/recordings/perf-next-host-menu-7` (`accepted: true`, 59.938 fps, p99 10.6 ms), `_work/perf-next/phase0-host-menu/` | Nota: con `--no-launcher`, `recomp_overlay_setup()` no adjunta menú in-game (`F10`/`Ctrl+L` no abren overlay); el juego en 4K + `PSX_FB_CACHE=1` + 8 MB RAM validado limpio. Pasar a 0.2. |
| **0.2** Crear árbol de build aislado `BAG2JP-perf-next-build` | **COMPLETADA** (2026-12-02) | `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP\build-win-perf-next\BAG2JP.exe` (`A0ED7F13…`, `26 030 592` B, `-O3 -DNDEBUG` + `PSX_RUNTIME_IPO=ON`) | Paridad de tamaño exacta con `B85178B9…`; cero cambios en `BAG2JP-codex-build`, `BAG2JP-exp-8mb` ni `BAG2JP-win`. |
| **0.3** Nuevo perfil `thread_sampler.py` sobre baseline `89 %` | **COMPLETADA** (2026-12-02) | `_work/perf-next/phase0-profile/report.txt`, `_work/perf-next/phase0-profile/summary.md`, `BAG2JP-perf-next.nm.txt` | Prioridad confirmada en hilo principal activo: **1C PGXP (18,0 %)** > **1B Ciclos/icache (15,3 %)** > **1A Intérprete/hooks (4,4 %)**; además `RtlQueryPerformanceCounter` (3A) = 24,1 %. Esperando confirmación del owner para iniciar Fase 1. |
| **1A** Overlays AOT + filtro O(1) de `psx_mod_instruction` | **PROBADA CON 1C-bitmap (−1,12 % vs mejor control)** (2026-12-02) | `_work/perf-next/phase1c/aba_result.json`, `_work/perf-next/log.md` | Bajo umbral 5 %; `BAG2JP-perf-next` restaurado a `B85178B9…`. Siguiente: **1B** (coalescing de ciclos/icache en codegen) o **3A** (`_mm_pause()` en `frame_pacing.c`, 24,1 % del hilo principal activo). |
| **1B** Coalescing de ciclos/icache por bloque básico | **PENDIENTE** | — | Esperar perfil de 0.3 y cierre de 1A. |
| **1C** Especialización segura de hooks PGXP | **PENDIENTE** | — | Esperar cierre de 1B + test diferencial de equivalencia. |
| **1D** Re-evaluación de PGO combinado (`IPO + 1A–1C`) | **PENDIENTE** | — | Esperar cierre de 1C. |
| **2.0–2C** Backend Vulkan + 4 brechas de paridad (9×, HD, overlay, filtros) | **GATE 2A NO SUPERADO (+12,8 % CPU vs OpenGL+fb-cache)** (2026-12-02) | `_work/perf-next/phase2a/vk_gate.log`, `B_vulkan_4x_stdout.log` | Vulkan 4× (`100,19 %`) empeoró frente a OpenGL+`fb-cache` 4× (`88,75–88,96 %`) en `1a3fc0db` (sin `render_thread`). Pausar 2B y pasar a **Fase 3B (Preset Gama baja)** o revisar upstream. |
| **3A–3B** Pulido de `frame_pacing` + Preset opt-in `"Gama baja"` | **COMPLETADA (3B)** (2026-12-02) | `_work/perf-next/phase3b/summary.md`, `_work/recordings/perf-next-lowend-1x` (`accepted: true`) | Gama baja opt-in: **`81,49 %` CPU** y **`288,2 MB` RAM** (−65,5 % RAM vs Estándar 4K `835,6 MB`, −48 % vs DuckStation `557 MB`). Defaults 4K/PGXP/HD y 8 MB RAM intactos. |
