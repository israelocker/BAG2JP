---
id: 120fps-smooth-no-ghosting-plan
title: "Plan maestro: 120 FPS estables, fluidos y sin efecto fantasma en 4K (Vulkan + OpenGL)"
status: active
created: "2026-12-16"
updated: "2026-12-16"
related:
  - "plans/pending/lsfg-vk-frame-generation-plan.md"
  - "notes/lsfg-vk.md"
  - "notes/audio-latency.md"
  - "psxrecomp/docs/FRAME_GENERATION.md"
doc_kind: plan
---

# Plan maestro: 120 FPS estables, fluidos y sin efecto fantasma en 4K (Vulkan + OpenGL)

> **Propósito de este documento:** Guía ejecutable de principio a fin para cualquier agente (de cualquier capacidad) sin necesidad de improvisar, adivinar ni pedir validaciones intermedias al owner. Cada fase tiene archivos exactos, líneas exactas, cambios exactos, comandos de compilación/prueba exactos y criterios numéricos de PASS/FAIL.

---

## 0. Objetivo, Criterios de Aceptación Cuantitativos y Regla de Autonomía

### 0.1 Objetivo
Lograr **120 FPS reales, estables y visualmente fluidos** en **4K (`internal_resolution = "4k"` + `xbr`)**, con **cero efecto fantasma / saltos hacia atrás**, **cero ralentizaciones del juego (`60 vbl/s`)** y **cero delay de audio** (`PSX_VBLANK_CYCLES_NTSC = 566128`, `comet = -220`), verificados de forma independiente mediante **grabaciones de vídeo a 120 FPS por GPU** en **partidas reales con movimiento** (**Modo 1P `root = 0x0F (15)`** y **Modo 2P VS Comet `root = 0x0F (15)`**).

### 0.2 Regla Antisesgos (Obligatoria)
- **Prohibido** dar por válidos los contadores internos del motor (`lsfg_rate`, `present_hz`, overlay de NVIDIA) por sí solos.
- **Prohibido** validar en modo Práctica (`root = 19`), Dance View o menús (`root = 3 / 7 / D`).
- Toda afirmación de "120 FPS estables" o "sin efecto fantasma" **debe** estar respaldada por:
  1. Grabación externa a **120 FPS** con `ddagrab` + `h264_nvenc` (sin saturar CPU ni competir con WGC).
  2. Análisis automático fotograma a fotograma del `.mp4`/`.mkv` grabado.
  3. Inspección visual directa mediante `read_file` de tiras de 4 fotogramas consecutivos con zoom (`0 ms`, `8.33 ms`, `16.67 ms`, `25.00 ms`) sobre el bailarín en giro rápido y sobre la barra 2D del HUD.

### 0.3 Regla de Autonomía (Acuerdo del owner 2026-12-16)
- Ejecutar las **Fases 0 a 6 de forma continua sin pausar ni pedir validación al owner**.
- Solo detenerse ante un bloqueador externo irrecuperable (ej. falta `lsfg-vk.dll` y no existe respaldo) o si se requiere tocar `BAG2JP-win` o cambiar el alcance del proyecto.

### 0.4 Los 6 Gates Cuantitativos de Aceptación (Todos obligatorios)

| Gate | Métrica | Umbral PASS | Fuente de verdad |
|---|---|---|---|
| **G1. Integridad de captura** | FPS capturados y peor hueco PTS | `captured_fps >= 118.0`, `max_pts_gap_ms <= 25.0 ms` | `ffprobe` sobre grabación `ddagrab + h264_nvenc` |
| **G2. Partida real en movimiento** | Estado del juego durante la ventana medida | `root == 0x0F (15)` durante `>= 25 s` continuos (nunca `19` ni `3/7/D`) | `bag2jp_perf.log` |
| **G3. FPS visuales únicos reales** | Frames/s con movimiento real (`luma MAD > 0.35` en ROI 3D) | `unique_visual_fps >= 110.0` | Script de análisis frame-a-frame |
| **G4. Orden temporal monótono (Anti-fantasma)** | Inversión de signo en vector de movimiento 8.33 ms y regularidad | `sign_reversal_rate < 5%`, `motion_step_cv < 0.35`, `max_static_run <= 1` | Correlación de desplazamiento entre frames consecutivos |
| **G5. Calidad visual / Cero doble borde** | Ratio de energía Laplaciana/gradiente (interpolado vs real) + inspección humana/agente | Ratio en `[0.80, 1.25]` en ROI bailarín y ROI HUD + **0 artefactos visibles** en tiras 4-frame vía `read_file` | Script + `read_file` sobre PNGs con zoom |
| **G6. Cero ralentizaciones y Audio Sync** | Estabilidad de emulación, CPU y deriva de audio | `0` s con `vbl/s < 58` en `root=15`, `proc_cpu%(1core) < 75%`, `PSX_PACER_LOG p99 <= 17.5 ms`, deriva Comet `< 15 ms` en 60 s vs `duck-A18/owner.mp4`, `expanded-ram` + `8mb-ram` activos, `BAG2JP-win` intacto | `bag2jp_perf.log`, `PSX_PACER_LOG`, comparación con `duck-A18` |

---

## 1. Diagnóstico Forense Verificado en Código (Los 6 Fallos Raíz Confirmados)

Estos 6 bugs fueron verificados directamente en el código fuente el 2026-12-16:

### BUG #1 (CRÍTICO) — Orden temporal invertido en Vulkan `submit_present`
- **Evidencia:**
  - `psxrecomp/runtime/third_party/lsfg-vk/lsfg-vk-pipeline/src/pipeline.cpp:868-871`: el motor `lsfg-vk` calcula `timestamp = (index + 1) / (total + 1)`. Es decir, los frames generados son instantes intermedios **estrictamente anteriores** a `Frame N` (`t = 0.25, 0.50, 0.75` entre `Frame N-1` y `Frame N`).
  - `psxrecomp/runtime/src/gpu_vk_renderer.c:3071-3188`: sin embargo, `submit_present()` copia `Frame N` a `s_lsfg_src_img`, envía el comando y llama a `p_vkQueuePresentKHR(s_queue, &pi)` en la **línea 3188** presentando `Frame N (t = 1.0)` **ANTES** de llamar a `lsfg_host_dispatch()` (**línea 3227**) y `lsfg_present_generated()` (**línea 3241**)!
- **Efecto:** Al monitor se envía la secuencia **`1.0 → 0.5 → 2.0 → 1.5`** (a ×2) o **`1.0 → 0.25 → 0.50 → 0.75 → 2.0`** (a ×4). El juego salta hacia adelante y luego retrocede en cada frame, generando **efecto fantasma severo y tirones rítmicos**.

### BUG #2 (CRÍTICO) — Desfase de paridad de capas (`s_lsfg_uploads % 2` vs `mapped->iteration % 2`)
- **Evidencia:**
  - `lsfgvk.cpp:273, 282`: `mapped->iteration` solo avanza dentro de `Context::dispatch()`.
  - `gpu_vk_renderer.c:3084-3086`: `s_lsfg_uploads` avanza en **cada** `lsfg_upload` incluso cuando `lsfg_gens == 0` (por ejemplo en el frame 0 por `dt == 0.0` en línea 2763, o tras cualquier tirón `dt > 0.1`).
- **Efecto:** Cualquier número impar de frames con `lsfg_gens == 0` invierte permanentemente cuál capa es "pasada" y cuál "presente", haciendo que `lsfg-vk` interpole hacia atrás (`t = 0.75 → 0.50 → 0.25`).

### BUG #3 (CRÍTICO) — Frames duplicados de 30 FPS alimentados a 60 Hz (`[A, A, B, B]`)
- **Evidencia:** `main.cpp:10124-10128` llama a `vk_renderer_present_wide/vram` en cada VBlank (`59.83 Hz`), pero BAG2JP en `root = 15` solo actualiza su framebuffer 3D cada 2 VBlanks (`29.91 Hz`).
- **Efecto:** Alimentar `[A, A, B, B]` a `lsfg-vk` produce `[A, A, A, A½B, B, B, B]`: frames congelados seguidos de un salto brusco.

### BUG #4 (CRÍTICO) — `choose_present_mode` fuerza `FIFO` ignorando `settings.toml` + loop síncrono sin pacing
- **Evidencia:**
  - `gpu_vk_renderer.c:1165-1166`: `if (s_lsfg_active) want = VK_PRESENT_MODE_FIFO_KHR;` ignora por completo `s_lsfg_override_present` y `s_lsfg_pacing_mode` (líneas 336–337).
  - `gpu_vk_renderer.c:3237-3256`: presenta `1 + lsfg_gens` frames en un bucle síncrono en el hilo de emulación. Con `FIFO`, bloquea el hilo de emulación (provocando las caídas medidas a `50–56 vbl/s` y el delay de audio); con `MAILBOX` sin temporizador inter-frame, dispara los 4 frames en `< 1 ms` sobrescribiéndose antes del scanout.

### BUG #5 — `flowScale` y `performanceMode` hardcodeados + conflicto con mod `bag2jp_frame_gen.c`
- **Evidencia:**
  - `lsfg_host.cpp:141-145`: hardcodea `flowScale = 1.0F` y `performanceMode = false`, ignorando `s_lsfg_flow_scale` y `s_lsfg_perf_mode` (`gpu_vk_renderer.c:334-335`). En 4K (`2453×1379`), `flowScale = 1.0` amplifica el jitter de vértices PS1 y los bordes xBR.
  - `mods-src/bag2jp.enhancement.frame-gen/bag2jp_frame_gen.c:41-59`: envía `x0`/`x1`/`x2` al activar/enfocar ventana, chocando con `external_frame_gen_multiplier` de `settings.toml`.

### BUG #6 — OpenGL `reprojection` nunca activado realmente + grabador `bag2_record.py` a 60 Hz
- **Evidencia:**
  - `main.cpp:18225, 20830` y `config_loader.cpp:1138`: `frame_generation_method` se lee de `game.toml` o `PSX_FRAME_GEN_METHOD=reprojection` (NO de `settings.toml`). En pruebas previas corrió `redraw` (`gen_ms = 20.3 ms`, `"reproject": 0`), nunca `reprojection` (`~1 ms` GPU según `FRAME_GENERATION.md:20-25`).
  - `tools/test/bag2_record.py` usa WGC + CPU encode a `--fps 60` (`~49 fps` reales), incapaz de validar 120 FPS. Verificado en este host: `ffmpeg_wgc` soporta `ddagrab` (120 Hz) y `h264_nvenc` (RTX 3090, 0 % carga CPU).

---

## 2. Mapa del Entorno, Comandos Verificados y Trampas Prohibidas

### 2.1 Rutas y herramientas verificadas
| Recurso | Ruta exacta |
|---|---|
| Repo canónico | `D:/Dev/Recomp/BAG2JP` |
| Árbol de build | `D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP` |
| Carpeta de build | `D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/build-win-perf-next` |
| Instalación experimental (único destino de pruebas) | `D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb` |
| Instalación estable (**PROHIBIDO TOCAR**) | `D:/Games/Bust A Groove 2 (Japan)/BAG2JP-win` |
| DLL `lsfg-vk` (fuera de git) | `D:/Dev/Recomp/BAG2JP/_work/lsfg-vk-dll/lsfg-vk.dll` |
| Lanzador GUI obligatorio | `D:/Dev/interactive-launcher/Invoke-Interactive.ps1` |
| FFmpeg con `ddagrab` + `h264_nvenc` | `D:/Dev/Tools/ffmpeg-wgc/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe` |
| Scripts de partida real | `D:/Dev/Tools/winshot/bag2_run.ps1`, `bag2_2p_pick.ps1` |
| Referencia DuckStation Comet | `D:/Dev/Recomp/BAG2JP/_work/recordings/duck-A18/owner.mp4` |

### 2.2 Comando de compilación verificado (siempre 2 jobs)
```powershell
wsl bash -lc "cmake --build /mnt/d/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/build-win-perf-next -j 2"
```

### 2.3 Las 10 Trampas Prohibidas (No repetir)
1. **NO** usar `Start-Process` ni lanzar `.exe` GUI directo desde `run_command` (queda en `exebox` invisible); usar siempre `Invoke-Interactive.ps1`.
2. **NO** validar con `-Downs 3` (Práctica `root = 19`) ni Dance View; usar **`-Downs 0`** (1P `root = 15`) y **`-Downs 1`** (2P VS Comet `root = 15`).
3. **NO** confiar en `lsfg_rate` ni `present_hz` sin grabación externa a 120 FPS.
4. **NO** usar `bag2_record.py` WGC para validar 120 FPS (topa en ~49 fps).
5. **NO** asumir que `settings.toml` activa `frame_generation_method = "reprojection"` (va en `game.toml` o `PSX_FRAME_GEN_METHOD=reprojection`).
6. **NO** tocar `PSX_VBLANK_CYCLES_NTSC = 566128` ni `comet = -220`.
7. **NO** desactivar `expanded-ram` ni `8mb-ram`.
8. **NO** modificar `BAG2JP-win`.
9. **NO** añadir `lsfg-vk.dll` a git.
10. **NO** pedir validación al owner hasta que los **6 Gates** estén en **PASS**.

---

## 3. Fases Detalladas de Ejecución

### Fase 0 — Harness Antisesgos de Captura 120 FPS (`bag2_verify_120fps.py`) + Baseline Red Proof
- **Objetivo:** Crear la herramienta de medición objetiva a 120 FPS antes de tocar el renderizador.
- **Acciones:**
  1. Crear `D:/Dev/Recomp/BAG2JP/tools/test/bag2_verify_120fps.py` que:
     - Lance o enganche `BAG2JP.exe` en `BAG2JP-exp-8mb` en modo ventana (`fullscreen = 0`), obtenga su `RECT` de ventana vía `win32gui`/`ctypes` y lance `ffmpeg_wgc` con:
       `-f lavfi -i ddagrab=framerate=120:draw_mouse=0:offset_x=<X>:offset_y=<Y>:video_size=<W>x<H> -c:v h264_nvenc -preset p4 -rc constqp -qp 18`
     - Verifique en `bag2jp_perf.log` que `root == 15` (0x0F) durante al menos `25 s` continuos (aborte con FAIL si detecta `19`).
     - Ejecute `ffprobe` sobre el `.mp4` para calcular `captured_fps` y `max_pts_gap_ms` (Gate G1).
     - Decodifique frames con `ffmpeg` (`-f rawvideo -pix_fmt gray`) en una ROI central 3D (personajes/escenario) y una ROI inferior (barra 2D HUD) para calcular:
       - `unique_visual_fps` (`MAD > 0.35`, Gate G3)
       - Vector de desplazamiento 1D/2D por bloques entre frames consecutivos → `sign_reversal_rate` y `motion_step_cv` (Gate G4)
       - Ratio de energía Laplaciana entre frames generados y reales (Gate G5)
     - Exporte 2 tiras PNG con zoom (4 frames consecutivos `0, 8.33, 16.67, 25.0 ms`): una sobre el bailarín en movimiento y otra sobre la barra 2D del HUD, guardando `verdict.json` en `_work/recordings/<tag>/`.
  2. Ejecutar **Baseline Red Proof** sobre el estado actual (`vk-baseline-120`) en 1P (`-Downs 0`) y confirmar que el harness captura `>= 118 fps` y detecta la inversión temporal / artefactos de BUG #1–#4.
- **Criterio de paso:** `captured_fps >= 118.0`, `verdict.json` generado e inspeccionado.

### Fase 1 — Corregir Orden Temporal (BUG #1) y Paridad de Capas (BUG #2) en Vulkan
- **Archivos:** `D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp/runtime/src/gpu_vk_renderer.c`
- **Cambios exactos:**
  1. **BUG #1 (`submit_present`, líneas 3071–3260):**
     - Cuando `lsfg_gens > 0`:
       1. Copiar `Frame N` a `s_lsfg_src_img` (capa `s_lsfg_dispatch_idx % s_lsfg_src_layers`) y enviar ese submit señalando **solo** `s_lsfg_sync_sem = lsfg_signal_value` (sin llamar todavía a `p_vkQueuePresentKHR` para `Frame N`).
       2. Llamar a `lsfg_host_dispatch(s_lsfg_host, lsfg_gens)`.
       3. Presentar en orden cronológico **primero** los `lsfg_gens` frames interpolados (`t = 0.25, 0.50, 0.75` vía `lsfg_present_generated()`).
       4. Presentar **al final** el `Frame N` real (`t = 1.0`, esperando `s_sem_render[fr]` / `s_lsfg_sync_sem`).
     - Cuando `lsfg_gens == 0`: presentar `Frame N` directamente como antes.
  2. **BUG #2 (Paridad de capas):**
     - Reemplazar `s_lsfg_uploads % s_lsfg_src_layers` por un contador `s_lsfg_dispatch_idx` que **solo** se incremente cuando `lsfg_host_dispatch()` se ejecuta con éxito (`lsfg_gens > 0`), manteniendo sincronía exacta 1:1 con `mapped->iteration` en `lsfgvk.cpp`.
     - Resetear `s_lsfg_dispatch_idx = 0` y `s_lsfg_seeded = 0` cada vez que se recree o reinicie `s_lsfg_host`.
- **Verificación:** Compilar (`-j 2`), desplegar a `BAG2JP-exp-8mb`, grabar con `bag2_verify_120fps.py` (`vk-f1-order`) en `root = 15` (`-Downs 0`).
- **Gate F1:** `sign_reversal_rate < 5%` (Gate G4 en verde).

### Fase 2 — Filtrado de Duplicados 30→120 Hz (BUG #3) + Hilo Dedicado Present-Pacer `MAILBOX` (BUG #4)
- **Archivos:** `D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP/psxrecomp/runtime/src/gpu_vk_renderer.c`
- **Cambios exactos:**
  1. **BUG #3 (Detección real de flip único):**
     - Añadir un contador `s_vk_draw_seq` que se incremente en cada `flush_tex_batch()` / `flush_geometry()` con primitivas reales.
     - En `vk_renderer_present_vram` y `vk_renderer_present_wide`, cuando `s_lsfg_active`: comparar `(disp_x, disp_y, s_vk_draw_seq)` contra el último frame enviado a `lsfg-vk`. Si es idéntico (frame repetido del double-buffer de 30 Hz), **no** alimentar a `lsfg-vk` ni incrementar `s_lsfg_dispatch_idx` (en menús estáticos donde no cambia nada durante >4 VBlanks, permitir 1 refresh cada 4 VBlanks sin tocar `s_lsfg_dispatch_idx` de interpolación).
     - Adaptar `lsfg_frames_to_generate()` al intervalo real entre flips únicos (`30 Hz → 33.4 ms → 3 interpolados + 1 real = 120 FPS`; `60 Hz → 16.7 ms → 1 interpolado + 1 real = 120 FPS`).
  2. **BUG #4 (`choose_present_mode` + Hilo Present-Pacer):**
     - En `choose_present_mode()` (línea 1165): respetar `s_lsfg_override_present` y `s_lsfg_pacing_mode`: si `s_lsfg_pacing_mode` es `"mailbox"` (o `s_lsfg_override_present == 0`), elegir `VK_PRESENT_MODE_MAILBOX_KHR` (o `IMMEDIATE` si `s_present_mode_req == 0`).
     - Mover la entrega cronológica de los `lsfg_gens + 1` frames (`t = 0.25, 0.50, 0.75, 1.0`) a un **hilo dedicado `vk_present_pacer_thread`** con temporización QPC de **`8.333 ms`** entre cada `vkQueuePresentKHR`, protegiendo `s_queue` con un `SDL_Mutex` compartido entre el hilo de render y el de presentación. Así:
       - El hilo de emulación/audio **nunca** se bloquea (`60 vbl/s` clavados).
       - `MAILBOX` **nunca** sobrescribe los frames intermedios antes de tiempo.
- **Verificación:** Compilar (`-j 2`), desplegar, ejecutar `bag2_verify_120fps.py` en 1P (`-Downs 0`) y 2P VS Comet (`-Downs 1`).
- **Gate F2:** `unique_visual_fps >= 110.0` (G3), `motion_step_cv < 0.35` (G4), `0` s `< 58 vbl/s` (G6).

### Fase 3 — Calidad Visual y Eliminación Total de Ghosting (BUG #5)
- **Archivos:** `lsfg_host.h`, `lsfg_host.cpp`, `gpu_vk_renderer.c`
- **Cambios exactos:**
  1. Pasar `s_lsfg_flow_scale` y `s_lsfg_perf_mode` a `lsfg_host_create_ex(...)` para que `lsfgvk::Context` no ignore la configuración.
  2. Barrido A/B grabado con `bag2_verify_120fps.py` en `root = 15` (`2P VS Comet`) probando `flow_scale ∈ {1.0, 0.75, 0.50}` + inspección obligatoria vía `read_file` de las tiras PNG con zoom (bailarín + barra 2D HUD). Elegir el valor con menor doble borde.
  3. **Contingencia F3b (si la barra 2D del HUD sigue mostrando emborronamiento por flujo óptico):** capturar/componer los elementos 2D del HUD sobre la imagen interpolada usando la máscara/capa real del frame actual para que el HUD 2D sea 100 % nítido mientras el fondo 3D y personajes van a 120 FPS.
- **Gate F3:** Gate G5 en verde (ratio Laplaciano en `[0.80, 1.25]` + inspección visual limpia vía `read_file`).

### Fase 4 — Track B: OpenGL `reprojection` en 4K + Comparativa Antisesgos
- **Objetivo:** Verificar si OpenGL con `frame_generation_method = "reprojection"` logra 120 FPS estables en 4K + xBR sin parpadeos ni saturar 1 núcleo.
- **Acciones:**
  1. Activar `PSX_FRAME_GEN_METHOD=reprojection` (o `frame_generation_method = "reprojection"` en `game.toml`) con `renderer = "opengl"`, `frame_generation = true`, `internal_resolution = "4k"`, `xbr`.
  2. Grabar `root = 15` (`-Downs 0` y `-Downs 1`) con `bag2_verify_120fps.py` y revisar `gl_renderer_frame_gen_json` (`gen_ms`, `reprojected`, `reproject_fallback`, `trips`) + tiras PNG vía `read_file`.
  3. Si `reprojection` logra `>= 110` FPS únicos sin parpadeo, exponerlo limpiamente en `settings.toml`; si las reglas de objetos R4 producen parpadeo/rechazos en BAG2JP, documentar el límite medido con precisión sin degradar 4K.

### Fase 5 — Limpieza de Mod, Settings, Parches y Tests de Host
- Unificar `mods-src/bag2jp.enhancement.frame-gen/bag2jp_frame_gen.c` y `main.cpp:2091` para que el menú HUD (`Off / 60 / 120`) y `settings.toml` no se pisen mutuamente.
- Asegurar que `PSX_PRESENT_LOG`, `PSX_PACER_LOG` y `BAG2JP_LSFG_PROBE` estén apagados por defecto (solo *opt-in* por variable de entorno).
- Guardar parches reproducibles en `patches/` y ejecutar tests de host (`test_psx_video_timing`, `test_cdrom_sector_fifo`).

### Fase 6 — Validación Final Integral, Revisión Goldfish y Entrega
- Grabar partida completa **1P** y partida completa **2P VS Comet** (hasta fin de canción y vuelta al selector) con `bag2_verify_120fps.py` + `PSX_PACER_LOG`.
- Verificar deriva de audio `< 15 ms` en 60 s contra `duck-A18/owner.mp4`.
- Pasar revisión en frío **Goldfish Tier 1** (`notes/goldfish-review.md`) sobre `gpu_vk_renderer.c`, `lsfg_host.*`, `main.cpp` y `bag2jp_frame_gen.c`.
- Actualizar `notes/lsfg-vk.md`, `notes/audio-latency.md` y `_work/current-state.json`.
- Entregar al owner el paquete de evidencia completo (`verdict.json`, tiras PNG, logs `bag2jp_perf.log` y comparativa de audio).

---

## 4. Matriz de Decisión / Escalado

| Situación | Acción |
|---|---|
| `lsfg-vk` en `MAILBOX` + orden cronológico + filtro de duplicados pasa G1–G6 | Mantener Vulkan como ruta principal 120 FPS 4K |
| HUD 2D sigue con artefactos en `lsfg-vk` tras ajustar `flow_scale` | Ejecutar Contingencia F3b (composición HUD nítida) |
| OpenGL `reprojection` pasa G1–G6 sin parpadeo | Soportar 120 FPS 4K en ambos backends |
| OpenGL `reprojection` parpadea por heurísticas R4 | Documentar límite medido en `notes/lsfg-vk.md` y no degradar 4K |

---

## 5. Checklist Vivo de Estado

- [x] **Fase 0:** `tools/test/bag2_verify_120fps.py` + Baseline Red Proof (`ddagrab` + `h264_nvenc`)
- [ ] **Fase 1:** Fix BUG #1 (orden cronológico) + BUG #2 (paridad de capas) + Gate F1
- [ ] **Fase 2:** Fix BUG #3 (filtro duplicados) + BUG #4 (`MAILBOX` + hilo Present-Pacer) + Gate F2
- [ ] **Fase 3:** Fix BUG #5 (`flow_scale` + inspección tiras PNG + Contingencia F3b si aplica) + Gate F3
- [ ] **Fase 4:** Benchmark OpenGL `reprojection` 4K en `root = 15`
- [ ] **Fase 5:** Unificación mod `bag2jp.enhancement.frame-gen` + parches + tests de host
- [ ] **Fase 6:** Validación final completa (1P + 2P VS Comet) + Audio + Goldfish Tier 1 + Docs
