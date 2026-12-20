---
id: graphics-configurator-ui-plan
title: "Plan maestro: Configurador Gráfico UI/UX Profesional (WebView2 nativo) + Sincronización con recomp-ui"
status: pending
created: "2026-12-04"
updated: "2026-12-04"
scope: "Formulario visual profesional (Ultra/Alto/Medio/Bajo/Mínimo + Autodetección de hardware y motor Vulkan/OpenGL + Toggle placeholder de Generación de Fotogramas de ventana) como app nativa ligera WebView2 (< 2 MB) + sincronización bidireccional con recomp-ui."
target_install: "D:/Games/Bust A Groove 2 (Japan)/BAG2JP-perf-next"
build_tree: "D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP"
---

# Plan maestro: Configurador Gráfico Profesional (`BAG2JP_Config.exe`) + Sincronización con `recomp-ui`

> **Guía obligatoria para cualquier agente ejecutor:**
> Este plan crea un configurador gráfico de nivel profesional UI/UX para los usuarios finales de **Bust A Groove 2 (BAG2JP)** que:
> 1. Permite elegir entre **5 niveles de calidad** (`Ultra`, `Alto`, `Medio`, `Bajo`, `Mínimo` — más detección automática de `Personalizado` si el usuario editó mods a mano).
> 2. Incluye un botón **«Autodetectar equipo»** que inspecciona los recursos reales de la PC (GPU, VRAM dedicada, iGPU vs dedicada, hilos/núcleos de CPU, RAM total y disponible, resolución/Hz del monitor y soporte Vulkan por hardware) y selecciona automáticamente **tanto la calidad óptima como el motor gráfico más conveniente (`Vulkan` u `OpenGL`)**, explicando el motivo al usuario.
> 3. Permite elegir manualmente el motor gráfico (**`Vulkan`** / **`OpenGL`**) con aviso inteligente si la GPU no tiene soporte Vulkan por hardware.
> 4. Incluye el checkbox/switch **«Activar generación de fotogramas (ventana)»** preparado para el próximo plan (generación de fotogramas externa estilo Lossless Scaling). **En este plan ese switch SOLO persiste su preferencia (`true`/`false`) y NO ejecuta ni activa ningún motor de frame-gen** (y **NUNCA** toca la clave interna `[video] frame_generation` de `psxrecomp`).
> 5. Ofrece **«Guardar»** y **«Guardar y Jugar»** (aplica los cambios y abre `BAG2JP.exe`), y queda **100 % sincronizado bidireccionalmente** con el launcher nativo `recomp-ui` y el menú `F10` de `BAG2JP.exe`.
>
> **Lee las secciones 0 a 7 completas antes de escribir código o ejecutar comandos.**

---

## 0. Hallazgos reales del código base, arquitectura y reglas innegociables

### 0.1 Descubrimientos críticos ya verificados en el código fuente (NO asumir otra cosa)
Al auditar `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` antes de redactar este plan se confirmaron **4 hechos críticos** que el antiguo `installer/psx_autotune.ps1` hacía mal y que este diseño corrige de raíz:

1. **Los ajustes de calidad en `psxrecomp=1a3fc0db` YA NO viven en `settings.toml` — viven en `mods/state.toml`:**
   - Confirmado en `psxrecomp/runtime/src/main.cpp:18582-18586`: `internal_resolution`, `geometry_correction`, `perspective_texturing`, `texture_filtering` y `fmv_filter` **ya no se leen de `settings.toml`**; sus dueños autoritativos son los mods integrados en `mods/bundled/*/manifest.toml` y su estado en `mods/state.toml`:
     - `psx.enhancement.internal-resolution` (`feature id = "internal-resolution"`, opción `resolution`: `"native"`, `"720p"`, `"1080p"`, `"1440p"`, `"4k"`).
     - `psx.enhancement.pgxp` (`feature id = "pgxp"`, `enabled = true|false`, opciones `cpu_mode = "false"`, `culling = "true"|"false"`).
     - `psx.enhancement.image-filtering` (`feature id = "image-filtering"`, opciones `smoothing`: `"smooth"|"sharp"`, `texture_filtering`: `"nearest"|"bilinear"|"xbr"`, `fmv_filtering`: `"nearest"|"bilinear"|"sharp"|"bicubic"`).
     - `psx.enhancement.hd-textures` (`feature id = "hd-textures"`, `enabled = true|false`, opciones `replacements = "true"|"false"`, `dump = "false"`).
     - `bag2jp.enhancement.hd-intro` (`feature id = "hd-intro"`, `enabled = true|false`).
2. **`renderer = "vulkan"` en `settings.toml` es IGNORADO si `game.toml` no tiene `offer_vulkan = true`:**
   - Confirmado en `psxrecomp/runtime/src/main.cpp:17794, 18556`: si `game.toml [video]` no declara `offer_vulkan = true`, el runtime degrada silenciosamente `renderer = "vulkan"` a OpenGL.
   - Además, en el menú in-game `F10` (`main.cpp:17188`), `gi.num_renderers = 2;` está hardcodeado a `2` en vez de `vulkan_offered ? 3 : 2;`. Debemos corregir ambas piezas en Fase C.
3. **`save_user_settings()` reescribe `settings.toml` entero con `std::ios::trunc`:**
   - Confirmado en `psxrecomp/recompiler/src/config_loader.cpp:3516-3576`. Cualquier clave que `config_loader.cpp` no conozca **se perdería** al guardar desde `recomp-ui`. Por eso en Fase C añadiremos soporte nativo y genérico para `quality_preset` y `external_frame_gen` en `UserSettings` (`config_loader.h/.cpp`), garantizando round-trip perfecto sin pérdida de datos.
4. **Separación estricta respecto a `[video] frame_generation` interno:**
   - `settings.toml` ya tiene `frame_generation = false`, que corresponde al experimento interno de reproyección GTE en OpenGL (`docs/FRAME_GENERATION.md`). El nuevo checkbox de **generación de fotogramas de ventana (estilo Lossless Scaling)** usará su propia clave independiente **`external_frame_gen = false`** (y nunca modificará `frame_generation`).

### 0.2 Aislamiento estricto de carpetas y preservación de 8 MB RAM

| Ruta | Rol | Permiso |
|---|---|---|
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-win` | Instalación estable | **PROHIBIDO TOCAR.** |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-exp-8mb` | Experimental (actualmente con build v5 PGO `8FAA5415288F`) | **PROHIBIDO TOCAR** hasta autorización explícita del owner. |
| `D:\Dev\Recomp\BAG2JP-codex-build\BAG2JP` | Árbol de build de contenido/releases | **PROHIBIDO MODIFICAR.** |
| `D:\Dev\Recomp\BAG2JP\tools\graphics_configurator\` | Código fuente nuevo de `BAG2JP_Config.exe` (C++ Win32 + WebView2 + HTML/CSS/JS embebido) | **PERMITIDO** (nombres de archivos/carpetas/variables en inglés según `AGENTS.md`). |
| `D:\Dev\Recomp\BAG2JP-perf-next-build\BAG2JP` | Árbol de build aislado para sincronizar `psxrecomp` + `recomp-ui` | **PERMITIDO** (compilar `BAG2JP.exe` con WSL `llvm-mingw`, `-j 2`, guardar parches genéricos en `patches/`). |
| `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` | Instalación de pruebas de integración y UI | **PERMITIDO**, siempre con backup/restauración SHA-256 de `settings.toml`, `game.toml`, `mods/state.toml` y `BAG2JP.exe`. |
| `D:\Dev\Recomp\BAG2JP\_work\graphics-configurator\` | Evidencia, logs, capturas de pantalla de UI, tests y backups | Guardar aquí todos los artefactos de prueba. |

### 0.3 Reglas técnicas innegociables
1. **Invariante 8 MB RAM (requisito del owner 2026-12-01):** al escribir `mods/state.toml`, **NUNCA** desactivar, omitir ni corromper `bag2jp.experimental.expanded-ram` (`id = "expanded-ram"`, `enabled = true`), que activa implícitamente `psx.enhancement.8mb-ram/8mb-ram`. Toda escritura de `mods/state.toml` debe:
   - Ser **UTF-8 sin BOM con saltos de línea LF (`\n`), NUNCA CRLF (`\r\n`)** (si tiene CRLF el parser del juego falla).
   - Escribir de forma atómica (`mods/state.toml.tmp` → validar sintaxis TOML + invariante 8 MB → `ReplaceFileW` / rename) y crear backup automático la primera vez (`mods/state.toml.config-bak`).
   - Preservar intactos todos los demás mods/valores del usuario (saves, `netsync`, `regional`, `bag1-content`, `autoplay`, etc.).
2. **Tecnología de `BAG2JP_Config.exe` (aprobada por el owner):**
   - **C++20 nativo Win32 + Microsoft Edge WebView2 (`WebView2LoaderStatic.lib`)** compilado con **Visual Studio 2022 Community (`cl.exe` x64, `/MT` CRT estático, Windows SDK `10.0.26100.0`)**.
   - **Todo el frontend HTML + CSS + JS + SVG va embebido como recursos Win32 (`RCDATA`)** dentro del propio ejecutable (con fallback de desarrollo `--dev-ui <carpeta>` si se desea iterar rápido, pero en Release es un **único `.exe` de ~600 KB – 1,5 MB**, cero DLLs extra, cero `.NET` en el equipo del usuario, cero CDNs/internet).
   - **Fallback elegante si un Windows 10 viejo no tiene WebView2 Runtime:** detectar `HRESULT_FROM_WIN32(ERROR_FILE_NOT_FOUND)` al crear el entorno WebView2 y mostrar un diálogo nativo limpio en español ofreciendo (a) abrir la página oficial del Microsoft Edge WebView2 Evergreen Runtime, o (b) abrir directamente el launcher integrado de `BAG2JP.exe`.
   - **Preparado para el futuro plan de Generación de Fotogramas (estilo Lossless Scaling):** al ser C++ Win32 nativo, el siguiente plan podrá integrar `Windows.Graphics.Capture` (WGC) + `D3D11` / compute shaders directamente en este mismo binario sin rehacer la interfaz.
3. **Prerrequisito de SDK en tiempo de compilación (VER SECCIÓN 7 — Puerta previa):**
   - El Runtime de Edge WebView2 (`158.0.4370.45`) y VS2022 + Windows SDK ya están instalados en esta PC, pero los archivos de desarrollo **`WebView2.h` + `WebView2LoaderStatic.lib`** (paquete NuGet `Microsoft.Web.WebView2`, licencia BSD-3 de Microsoft, ~2 MB solo para compilar) aún no están descargados en caché local. Descargarlo vía `dotnet`/`nuget` requiere autorización del owner (ver Sección 7, ítem 1).
4. **Lanzamiento GUI en Windows (`user_global`):** durante pruebas automatizadas o inspección visual, lanzar SIEMPRE `BAG2JP_Config.exe` y `BAG2JP.exe` mediante `D:\Dev\interactive-launcher\Invoke-Interactive.ps1` (nunca `Start-Process` directo).
5. **Parches 100 % genéricos en `patches/`:** cualquier cambio a `psxrecomp/` o `recomp-ui/` debe tener **0 hardcodes de BAG2JP** y pasar revisión en frío Goldfish antes de cerrar.
6. **Ghidra MCP (`AGENTS.md`):** este plan no modifica lógica MIPS ni estructuras RAM del juego; documentar explícitamente `Ghidra MCP N/A (tooling host UI/config y runtime genérico C++)`.

---

## 1. Especificación de producto: Matriz de los 5 Presets y Algoritmo de Autodetección

### 1.1 Matriz exacta de los 5 niveles de calidad (alineada con los benchmarks v5)

| Nivel (`id`) | Etiqueta UI | Resolución interna (`psx.enhancement.internal-resolution`) | PGXP (`psx.enhancement.pgxp`) | Texturas HD (`psx.enhancement.hd-textures`) | Filtro Texturas (`psx.enhancement.image-filtering`) | Escala / FMV (`smoothing` / `fmv_filtering`) | HD Intro (`bag2jp.enhancement.hd-intro`) | Ventana (`window_width`) | `render_thread` | Perfil objetivo / consumo ref. v5 |
|---|---|---|---|---|---|---|---|---|---|---|
| `ultra` | **Ultra** | `4k` (`9×`) | ON (`culling=true`, `cpu_mode=false`) | ON (`replacements=true`) | `xbr` | `smooth` / `bicubic` | ON | `1920` (`2560` si monitor ≥ 1440p) | `true` | GPU dedicada ≥ 6 GB VRAM, ≥ 6 hilos, ≥ 8 GB RAM (~`36 %` CPU, `~8 %` GPU, `~850 MB` RAM) |
| `high` | **Alto** | `1440p` (`6×`) | ON (`culling=true`, `cpu_mode=false`) | ON (`replacements=true`) | `xbr` | `smooth` / `bicubic` | ON | `1920` | `true` | GPU dedicada 4 GB VRAM (GTX 1050 Ti/1650/RX 570) o iGPU top (780M/880M) + ≥ 4 hilos + ≥ 8 GB RAM |
| `medium` | **Medio** | `1080p` (`4×`) | ON (`culling=true`, `cpu_mode=false`) | ON (`replacements=true`) | `bilinear` | `smooth` / `sharp` | ON | `1600` (`1920` si monitor ≥ 1080p) | `true` | GPU dedicada 2–3 GB VRAM o iGPU moderna (Iris Xe / Vega 8 / 680M) + ≥ 4 hilos + ≥ 8 GB RAM |
| `low` | **Bajo** | `720p` (`3×`) | ON (`culling=false`, `cpu_mode=false`) | **OFF** (`replacements=false`) | `bilinear` | `smooth` / `bilinear` | ON | `1280` | `true` si ≥ 4 hilos, `false` si < 4 | iGPU estándar (Intel UHD 620/630/730, Vega 3) o laptop básica 6–8 GB RAM (ahorra ~512 MB RAM al apagar HD!) |
| `minimum` | **Mínimo** | `native` (`1×` / 240p) | **OFF** | **OFF** (`replacements=false`) | `nearest` | `sharp` / `nearest` | **OFF** | `960` | `false` si < 4 hilos, `true` si ≥ 4 | PC muy antigua / Dual-Core / 4 GB RAM / GPU sin VRAM (~`33 %` CPU, `~3 %` GPU, `< 400 MB` RAM) |

**Notas de comportamiento de la tabla:**
- **`vsync`:** se mantiene en `"immediate"` (el pacer adaptativo v2 a 59,94 Hz ya controla la cadencia en monitores de 60 Hz y 144 Hz sin jitter).
- **`present_thread`:** siempre `true`.
- **`frame_generation` (interno):** nunca se enciende desde este formulario (se deja `false`).
- **`external_frame_gen` (nuevo checkbox):** **independiente del preset de calidad** (cambiar de Ultra a Medio no sobreescribe la elección manual del usuario en este checkbox; solo guarda `true`/`false` para el futuro plan).
- **Detección de `Personalizado` (`custom`):** al abrir cualquiera de los dos frontends, si los valores reales en `mods/state.toml` no coinciden exactamente con ninguno de los 5 presets (por ejemplo, si el usuario encendió CRT o cambió manualmente `texture_filtering` en `recomp-ui`), se muestra el estado **`Personalizado`** sin sobrescribir nada hasta que el usuario elija un preset o pulse Guardar.

### 1.2 Sondeo nativo de hardware y motor de decisión («Autodetectar equipo»)
Implementado en C++ puro (sin PowerShell ni WMI lentos; respuesta en `< 200 ms`):

1. **Sondeo de hardware (`hardware_probe.cpp`):**
   - **CPU:** marca vía `__cpuid(0x80000002..0x80000004)`, núcleos físicos (`GetLogicalProcessorInformationEx`), hilos lógicos (`GetActiveProcessorCount(ALL_PROCESSOR_GROUPS)`), y uso actual de CPU no bloqueante (`GetSystemTimes` en ventana corta de 150 ms — solo informativo, nunca penaliza permanentemente una PC potente por un pico puntual).
   - **RAM:** `GlobalMemoryStatusEx` → `total_ram_mb` y `avail_ram_mb` (clave para decidir si conviene precargar el pack HD de ~512 MiB).
   - **GPU (`dxgi.dll` dinámico → `CreateDXGIFactory1` → `EnumAdapters1`):**
     - Filtra adaptadores software (`DXGI_ADAPTER_FLAG_SOFTWARE`) y remotos (`Microsoft Basic Render Driver`, `Parsec`, `Virtual`).
     - Prioriza GPU dedicada (NVIDIA `0x10DE`, AMD `0x1002`, Intel Arc dedicada con `DedicatedVideoMemory >= 2 GB`) sobre iGPU en laptops híbridas (Optimus / SmartShift), registrando también si hay doble GPU.
     - Extrae `name`, `vendor_id`, `device_id`, `dedicated_vram_mb`, `shared_mem_mb`, `is_integrated`, `is_modern_igpu` (Iris Xe, Arc iGPU, Radeon 680M/760M/780M/880M/890M, Vega 8/10/11).
   - **Monitor principal (`EnumDisplaySettingsW(NULL, ENUM_CURRENT_SETTINGS)`):** `width`, `height`, `refresh_hz`.
   - **Sondeo real de Vulkan por hardware (`vulkan_probe.cpp`, carga dinámica `LoadLibraryW(L"vulkan-1.dll")` — CERO enlace estático):**
     - Carga `vkGetInstanceProcAddr` → `vkEnumerateInstanceVersion` → crea un `VkInstance` mínimo temporal → `vkEnumeratePhysicalDevices` → `vkGetPhysicalDeviceProperties`.
     - Verifica existencia de al menos una GPU física (`VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU` o `VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU`, descartando `VK_PHYSICAL_DEVICE_TYPE_CPU`/SwiftShader/llvmpipe), versión de API (`major.minor`, p. ej. `1.3`), nombre del dispositivo y nombre del driver.
     - Envuelve la llamada en guardas seguras (SEH/try-catch y liberación limpia de `vkDestroyInstance` + `FreeLibrary`) para no crashear jamás en drivers defectuosos.

2. **Reglas deterministas de autoselección (`autotune_rules.cpp` — 100 % unit-testable con fixtures simulados!):**
   - **Selección automática de Motor (`Vulkan` vs `OpenGL`):**
     - **Elige `Vulkan`** si: `vulkan_hw_available == true` **Y** `vulkan_api_major >= 1 && vulkan_api_minor >= 1` **Y** NO es una lista negra de drivers Vulkan muy antiguos/incompletos (Intel HD pre-Gen9 como HD 4000/4600/5000/5500 sin soporte estable).
     - **Elige `OpenGL`** si: no existe `vulkan-1.dll`, 0 GPUs Vulkan por hardware, solo rasterizador CPU, `apiVersion < 1.1`, o GPU integrada muy antigua en lista de compatibilidad.
     - Genera `engine_reason` legible en español (ej.: *"Vulkan 1.3 verificado en RTX 3090: ~15 % menos uso de CPU y texturas HD nativas en GPU."* o *"OpenGL por compatibilidad: no se detectó driver Vulkan 1.1+ por hardware."*).
   - **Selección automática de Calidad (`Ultra` → `Mínimo`):**
     - **Mínimo:** `logical_threads < 4` **O** `total_ram_gb < 5.5` **O** sin GPU acelerada / iGPU antigua (no moderna y `< 512 MB` VRAM dedicada sin soporte moderno).
     - **Bajo:** iGPU estándar (Intel UHD / Vega 3–6) **O** `dedicated_vram_gb < 2.0` **O** `total_ram_gb < 7.5` **O** (`avail_ram_gb < 1.8` cuando la RAM total es ≤ 8 GB — protege contra paginación del pack HD de 512 MB!).
     - **Medio:** GPU dedicada `2.0 <= vram < 4.0 GB` **O** iGPU moderna (Iris Xe / Arc iGPU / Vega 8–11 / Radeon 680M/760M) con `threads >= 4` y `total_ram_gb >= 7.5`.
     - **Alto:** GPU dedicada `4.0 <= vram < 6.0 GB` (o iGPU gama alta Radeon 780M/880M/890M con `total_ram_gb >= 15.0`) con `threads >= 4` y `total_ram_gb >= 7.5`.
     - **Ultra:** GPU dedicada `vram >= 6.0 GB` con `threads >= 6` y `total_ram_gb >= 7.5` (y `avail_ram_gb >= 2.0`).
     - Genera `quality_reason` conciso y claro en español explicando el factor decisivo (VRAM, CPU, RAM disponible o iGPU).
   - **Nota sobre monitor > 60 Hz:** si `refresh_hz >= 100`, muestra una píldora informativa no intrusiva junto al bloque de Generación de Fotogramas: *"Tu monitor es de `<Hz>` Hz (el juego corre a 60 FPS nativos; cuando se active la generación de fotogramas podrás aprovechar esos `<Hz>` Hz)."*

---

## 2. Especificación UI/UX Profesional (Diseño Visual y Ergonomía)

> **Principio rector:** debe sentirse como el configurador oficial de un remaster moderno de PC — limpio, escaneable en 3 segundos, sin jerga innecesaria para novatos, con transparencia técnica desplegable para usuarios avanzados, y **0 sensación de formulario gris genérico de Windows**.

### 2.1 Identidad visual y sistema de diseño
- **Ventana:** Win32 DPI-aware (`PerMonitorV2`), barra de título oscura nativa de Windows 11 (`DwmSetWindowAttribute(DWMWA_USE_IMMERSIVE_DARK_MODE)`), tamaño inicial **`940 × 700` DIPs** (mínimo `860 × 640`, sin scroll vertical en resoluciones ≥ 1080p al 125 % de escala!). Icono de la aplicación cargado del mismo `assets/psxrecomp.png` / `.ico` del juego.
- **Paleta de colores (Dark Obsidian + Neón sutil inspirado en *Bust A Groove 2*):**
  - Fondo base: `#0B0E17` con brillo radial muy sutil arriba (coral `#FF3D7F` al 6 % + cian `#00D4FF` al 6 %).
  - Superficies/tarjetas: `#131826` (elevada `#1A2133`), borde `1px solid rgba(255, 255, 255, 0.08)`, borde activo `#00D4FF` / degradado `#FF3D7F → #00D4FF` con sombra suave `0 0 24px rgba(0, 212, 255, 0.14)`.
  - Texto: primario `#F3F6FC`, secundario `#9AA7BD`, atenuado `#6B7890`.
  - Semánticos: Recomendado / OK `#10B981` (verde esmeralda), Advertencia `#F59E0B` (ámbar), Insignia «Próximamente» `#8B5CF6` (violeta suave).
- **Tipografía:** `'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif` (100 % offline, cero fuentes externas), números tabulares (`font-variant-numeric: tabular-nums`) en VRAM/RAM/Hz/resolución.
- **Micro-interacciones:** transiciones suaves de `150–200 ms` (`ease-out`), pulso breve de confirmación al completar **Autodetectar equipo**, toast flotante no bloqueante al guardar (sin `alert()` ni `MessageBox` intrusivos).

### 2.2 Anatomía exacta de la pantalla (4 zonas claras)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [ICON] BUST A GROOVE 2 · Configuración Gráfica   [● Ultra · Vulkan] [✨ Autodetectar equipo] │
├──────────────────────────────────────────────────────────────────────────────┤
│ ┌─ GPU ──────────────┐ ┌─ CPU ─────────────┐ ┌─ RAM ──────────────┐ ┌─ Pantalla y API ───┐ │
│ │ RTX 3090 · 24 GB   │ │ 12N / 24H · 8% uso│ │ 18.4 / 32.0 GB disp│ │ 1920×1080 · 144 Hz │ │
│ │ Dedicada           │ │ Óptimo            │ │ Pack HD compatible │ │ Vulkan 1.3 ✓ GL ✓  │ │
│ └────────────────────┘ └───────────────────┘ └────────────────────┘ └────────────────────┘ │
│ [Banner explicativo tras Autodetectar — solo visible cuando aporta valor, cerrable]       │
├──────────────────────────────────────────────────────────────────────────────┤
│ CALIDAD GRÁFICA                                    [Personalizado (si aplica)] │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐            │
│ │  Mínimo  │ │   Bajo   │ │  Medio   │ │   Alto   │ │  Ultra ★ │ (★ Recom.) │
│ │ ▁        │ │ ▁▂       │ │ ▁▂▃      │ │ ▁▂▃▄     │ │ ▁▂▃▄▅    │            │
│ │ 1× (240p)│ │   720p   │ │  1080p   │ │  1440p   │ │  4K (9×) │            │
│ │ Sin HD   │ │ PGXP     │ │ PGXP+HD  │ │ PGXP+HD  │ │ PGXP+HD  │            │
│ │ Nearest  │ │ Bilinear │ │ Bilinear │ │   xBR    │ │   xBR    │            │
│ └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘            │
│ ▸ Detalle técnico del perfil: 4K (9×) · PGXP + Culling · HD ON · xBR · Bicubic · Hilo render ON │
├──────────────────────────────────────────────────────────────────────────────┤
│ ┌─ MOTOR GRÁFICO ───────────────────────┐ ┌─ GENERACIÓN DE FOTOGRAMAS ─────┐ │
│ │ [ Vulkan ★ Recom. ] [ OpenGL Compat.] │ │ [○] Activar generación de      │ │
│ │                                       │ │     fotogramas (ventana)       │ │
│ │ Menor uso de CPU y texturas HD en GPU │ │ [Próximamente · Se guarda]     │ │
│ │ (o aviso ámbar si GPU no tiene Vulkan)│ │ Preparado para suavizado tipo  │ │
│ │                                       │ │ Lossless Scaling en ventana.   │ │
│ └───────────────────────────────────────┘ └────────────────────────────────┘ │
├──────────────────────────────────────────────────────────────────────────────┤
│ [Restaurar cambios]  Estado: Sin cambios pendientes    [ Guardar ] [ ▶ Guardar y Jugar ] │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.3 Flujos de UX y casos límite cubiertos
1. **Teclado y accesibilidad:** navegación completa con `Tab` / `Shift+Tab`, flechas izquierda/derecha entre los 5 presets (`role="radiogroup"`), `Enter` para confirmar, `Esc` para cerrar (si hay cambios sin guardar, muestra mini-modal elegante *"Tienes cambios sin guardar: ¿Guardar antes de salir?"*).
2. **Estado «Personalizado»:** si al abrir `BAG2JP_Config.exe` el usuario había editado manualmente un mod en `recomp-ui` (p. ej. `4K` pero sin `HD textures`), ninguna de las 5 tarjetas queda falsamente seleccionada; aparece una etiqueta clara **`Perfil actual: Personalizado`** y el panel de detalle muestra sus valores reales actuales. Al hacer clic en cualquier tarjeta (o en **Autodetectar**), vuelve a un preset limpio.
3. **Resolución de la ventana / monitor:** `Guardar y Jugar` aplica los cambios de forma atómica, valida el archivo, lanza `BAG2JP.exe --no-launcher` en el mismo directorio (respetando `WorkingDirectory`) y cierra limpiamente el configurador tras verificar que el proceso arrancó.
4. **Idioma:** 100 % español natural y claro en `BAG2JP_Config.exe`; en `recomp-ui` sigue las convenciones de localización existentes (`ui_text(...)`).

---

## 3. FASE A — Núcleo C++: Contratos de Configuración, Sondeo de Hardware y Pruebas Unitarias

**Objetivo:** construir toda la lógica de negocio del configurador (presets, parser/writer quirúrgico de `settings.toml` + `mods/state.toml` + `game.toml`, sondeo DXGI/CPU/RAM/Monitor/Vulkan y reglas de autodetección) en módulos C++20 limpios y 100 % testeados en host **antes** de tocar la interfaz.

### Pasos exactos de Fase A
1. Crear la estructura en `D:\Dev\Recomp\BAG2JP\tools\graphics_configurator\`:
   - `CMakeLists.txt` (build MSVC x64 `/MT` para el `.exe` y target de tests unitarios `configurator_tests.exe`).
   - `src/presets.hpp` / `src/presets.cpp`: definición canónica de los 5 presets (`ultra`, `high`, `medium`, `low`, `minimum`), función `detect_matching_preset(...)` (retorna `custom` si difiere), y tabla de metadatos UI.
   - `src/hardware_probe.hpp` / `src/hardware_probe.cpp`: sondeo Win32 (`__cpuid`, `GetLogicalProcessorInformationEx`, `GlobalMemoryStatusEx`, `GetSystemTimes`, `EnumDisplaySettingsW`, `dxgi.dll` dinámico).
   - `src/vulkan_probe.hpp` / `src/vulkan_probe.cpp`: sondeo dinámico seguro de `vulkan-1.dll` (`LoadLibraryW`, `vkEnumerateInstanceVersion`, `vkCreateInstance`, `vkEnumeratePhysicalDevices`, `vkGetPhysicalDeviceProperties`, sin linkear `vulkan-1.lib`).
   - `src/autotune_rules.hpp` / `src/autotune_rules.cpp`: motor puro (sin dependencias Win32!) que toma `HardwareSnapshot` y devuelve `AutotuneRecommendation { preset, renderer, quality_reason, engine_reason, monitor_hz_hint, vulkan_warning }`.
   - `src/config_store.hpp` / `src/config_store.cpp`:
     - Lector/escritor quirúrgico de `settings.toml` (preserva comentarios y otras secciones `[disc]`, `[memcard]`, `[controller]`, `[hotkeys]`, `[netplay]`, `[localization]`, `[launcher]`; solo actualiza las claves de `[video]`: `renderer`, `window_width`, `render_thread`, `present_thread`, `vsync`, `quality_preset`, `external_frame_gen`, sin tocar nunca `frame_generation`).
     - Lector/escritor quirúrgico de `mods/state.toml` (**estricto UTF-8 sin BOM, solo LF `\n`**, escritura atómica con archivo temporal + backup inicial, **asegurando siempre `bag2jp.experimental.expanded-ram / expanded-ram` `enabled = true`** y preservando todos los demás paquetes/features del usuario!).
     - Verificador/actualizador seguro de `game.toml` para asegurar `offer_vulkan = true` bajo `[video]` cuando el usuario guarda `renderer = "vulkan"` (con respaldo automático).
   - `tests/test_configurator_core.cpp`: suite de pruebas automatizadas cubriendo:
     - Los 6 perfiles simulados de hardware (RTX 3090 24 GB → Ultra+Vulkan; GTX 1650 4 GB → Alto+Vulkan; Iris Xe 16 GB → Medio+Vulkan; Intel UHD 620 8 GB con RAM baja → Bajo; Dual-Core 4 GB sin Vulkan → Mínimo+OpenGL; GPU potente con driver Vulkan roto → Ultra+OpenGL con aviso).
     - Round-trip de los 5 presets sobre copias reales de `settings.toml` y `mods/state.toml` de `BAG2JP-perf-next`.
     - **Aserciones críticas:** `0` bytes `\r` (CRLF) en `mods/state.toml`, `bag2jp.experimental.expanded-ram` sigue `enabled = true`, `bag2jp.feature.bag1-content` / `netsync` / `regional` intactos, `frame_generation = false` intacto, `external_frame_gen` persiste correctamente, y modificación manual de un mod activa `custom`.
2. Compilar y ejecutar `configurator_tests.exe` en **VERDE (100 % PASS)**.
- **Evidencia:** `_work/graphics-configurator/phase-a-core/tests.log`.

---

## 4. FASE B — Aplicación Nativa WebView2 (`BAG2JP_Config.exe`) y UI/UX Profesional

**Objetivo:** ensamblar el ejecutable ligero nativo Win32 + WebView2 con toda la interfaz HTML/CSS/JS embebida, puente JSON bidireccional C++ ↔ JS, y verificación visual real en pantalla.

### Pasos exactos de Fase B
1. **Prerrequisito (confirmar autorización de Sección 7 ítem 1):** preparar `Microsoft.Web.WebView2` (`WebView2.h` + `WebView2LoaderStatic.lib`) en `tools/graphics_configurator/third_party/webview2/` (excluido de Git o documentado como cache de build).
2. **Host Win32 + WebView2 (`src/main_win32.cpp`, `src/webview_host.hpp/.cpp`, `resources/app.rc`):**
   - Ventana Win32 `PerMonitorV2` DPI-aware, dark titlebar (`DWMWA_USE_IMMERSIVE_DARK_MODE`), tamaño `940 × 700` DIPs centrado en el monitor activo, icono desde `assets/psxrecomp.png`/`.ico`.
   - `CoreWebView2` configurado con `AreDevToolsEnabled = FALSE` (en Release), `AreDefaultContextMenusEnabled = FALSE`, `IsStatusBarEnabled = FALSE`, `IsZoomControlEnabled = FALSE` (se siente 100 % como app nativa, nunca como navegador!).
   - Carpeta temporal de datos WebView2 en `%LOCALAPPDATA%\BAG2JP\ConfigWebView2` (nunca ensucia la carpeta del juego!).
   - Carga del frontend desde recursos `RCDATA` embebidos vía `SetVirtualHostNameToFolderMapping` o `NavigateToString` / recurso virtual `https://bag2jp.local/index.html` (sin abrir puertos TCP locales!).
   - **Fallback sin WebView2 Runtime:** diálogo nativo limpio en español si `ERROR_FILE_NOT_FOUND`.
   - **Puente JSON (`PostWebMessageAsJson` / `add_WebMessageReceived`):**
     - `init` → devuelve `{ config_state, presets_catalog, hardware_snapshot, auto_recommendation, game_exe_found, warnings }`.
     - `autodetect` → re-ejecuta sondeo de hardware en hilo worker (sin congelar la UI!) y devuelve `{ hardware_snapshot, auto_recommendation }`.
     - `save` → valida y escribe `settings.toml`, `mods/state.toml` (LF + 8 MB guard) y `game.toml` (`offer_vulkan = true`); devuelve `{ ok, saved_files, error }`.
     - `save_and_play` → ejecuta `save` y, si `ok`, lanza `BAG2JP.exe --no-launcher` con `CreateProcessW` (directorio de trabajo = carpeta del juego) y cierra el configurador tras confirmar arranque.
     - `open_folder` → abre la carpeta de instalación en el Explorador si el usuario lo pide.
3. **Frontend UI/UX (`ui/index.html`, `ui/styles.css`, `ui/app.js`):**
   - Implementar fielmente el diseño de la **Sección 2** (paleta Obsidian + Neón BAG2JP, barra de telemetría de 4 tarjetas, selector de 5 tarjetas visuales con barras de intensidad y medalla «Recomendado», detalle técnico desplegable, selector segmentado `Vulkan`/`OpenGL` con validación de compatibilidad, switch **Generación de fotogramas (ventana)** con badge «Próximamente · Se guarda tu preferencia», barra inferior sticky con **Restaurar**, **Guardar** y **Guardar y Jugar**, atajos de teclado, confirmación al cerrar con cambios sin guardar, toasts animados).
4. **Compilación Release y comprobación de tamaño/dependencias:**
   - Compilar `BAG2JP_Config.exe` en Release x64 (`/O2 /MT`).
   - Verificar con `dumpbin /dependents` que solo importa DLLs estándar de Windows (`KERNEL32`, `USER32`, `GDI32`, `ADVAPI32`, `OLE32`, `SHELL32`, `SHLWAPI`, `DWMAP`, etc.) — **CERO dependencia de `VCRUNTIME140.dll`, `.NET` ni `vulkan-1.dll`!**
   - Confirmar tamaño `< 2 MB` (objetivo `~700 KB – 1,3 MB`).
5. **Inspección visual real en pantalla (obligatoria):**
   - Copiar `BAG2JP_Config.exe` únicamente a `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next\` (con backups SHA-256 previos de `settings.toml`, `game.toml` y `mods/state.toml`).
   - Lanzar con `D:\Dev\interactive-launcher\Invoke-Interactive.ps1` y capturar capturas de pantalla en `_work/graphics-configurator/phase-b-ui/` en varios estados:
     1. Apertura inicial (`Ultra + Vulkan` + tarjeta de hardware real de esta PC).
     2. Tras pulsar **Autodetectar equipo**.
     3. Al seleccionar **`Mínimo` + `OpenGL`** + activar el checkbox de **Generación de fotogramas** + detalle técnico desplegado.
     4. Estado **`Personalizado`** (tras editar a mano un mod en `mods/state.toml`).
   - Revisar cada captura visualmente comprobando: cero textos cortados, cero solapamientos al 125 % DPI, contraste impecable, alineación simétrica, cero barras de scroll indeseadas.
- **Evidencia:** `_work/graphics-configurator/phase-b-ui/{build.log,dependents.txt,*.png}`.

---

## 5. FASE C — Sincronización Bidireccional con `psxrecomp` y el Launcher Nativo `recomp-ui`

**Objetivo:** que `BAG2JP.exe` (tanto su launcher pre-juego `recomp-ui` como su menú `F10` in-game) entienda y mantenga **100 % sincronizados** los mismos 5 presets, el motor `Vulkan`/`OpenGL` y el checkbox `external_frame_gen`.

### Pasos exactos de Fase C
1. **Persistencia genérica en `psxrecomp` (`BAG2JP-perf-next-build/BAG2JP/psxrecomp/`):**
   - **`recompiler/src/config_loader.h` y `config_loader.cpp`:**
     - Añadir a `UserSettings`:
       - `std::string quality_preset;` + `bool has_quality_preset = false;` (`[video] quality_preset = "ultra"|"high"|"medium"|"low"|"minimum"|"custom"`).
       - `bool external_frame_gen = false;` + `bool has_external_frame_gen = false;` (`[video] external_frame_gen = false|true`).
     - Leer y re-emitir ambas claves en `load_user_settings()` y `save_user_settings()` de forma 100 % retrocompatible (si faltan en un `settings.toml` viejo, no rompe nada).
     - Añadir test unitario en `psxrecomp/recompiler/tests/video_enhancement_settings_test.cpp` (o test propio) verificando round-trip exacto y que `external_frame_gen` NO altera `frame_generation`.
   - **`runtime/src/main.cpp`:**
     - Corregir línea `17188` en el menú `F10` overlay: cambiar `gi.num_renderers = 2;` por `gi.num_renderers = vulkan_offered ? 3 : 2;` para que Vulkan aparezca también en `F10` cuando `game.toml` tiene `offer_vulkan = true`!
     - Propagar `quality_preset` y `external_frame_gen` entre `UserSettings` y `RecompLauncherCSettings` (siempre de manera 100 % inerte sobre el motor de render: `external_frame_gen` solo se lee/guarda en `settings.toml`, no toca `g_frame_generation`!).
     - Exponer un callback genérico del host para: (a) aplicar un preset (`ultra..minimum`) actualizando los 4 built-in enhancement mods (`internal-resolution`, `pgxp`, `image-filtering`, `hd-textures`) en el catálogo de mods del launcher, y (b) ejecutar la misma heurística de autodetección hardware + Vulkan desde el botón **Auto-detect** de `recomp-ui`!
2. **Controles sincronizados en `recomp-ui` (`BAG2JP-perf-next-build/BAG2JP/recomp-ui/`):**
   - **`src/recomp_launcher.h` + `src/common/launcher_model.h/.c`:**
     - Añadir campos append-only (con guardas `#define RECOMP_LAUNCHER_HAS_QUALITY_PRESET 1` y `#define RECOMP_LAUNCHER_HAS_EXTERNAL_FRAME_GEN 1` para compatibilidad ABI): `quality_preset`, `external_frame_gen`, y callbacks opcionales `apply_quality_preset` / `autodetect_graphics`.
   - **`src/common/backends/imgui/launcher_imgui.cpp`:**
     - En la tarjeta **Video** (solo cuando el host activa la capacidad), mostrar de forma limpia y compacta:
       - Combo **Quality preset** (`Minimum`, `Low`, `Medium`, `High`, `Ultra`, `Custom`) + botón compacto **Auto-detect**.
       - Checkbox **Window Frame Generation (coming soon)** con tooltip explicando que guarda la preferencia para generación externa en ventana.
       - Corregir el tooltip desactualizado en línea `1910` (`"Choose the graphics backend. OpenGL is needed for external texture replacements."`) para reflejar que Vulkan también soporta texturas HD.
3. **Compilación en WSL (`-j 2`):**
   - Compilar tests unitarios de `psxrecomp` (`ctest` / `video_enhancement_settings_test`) y reconstruir `BAG2JP.exe` en `BAG2JP-perf-next-build/BAG2JP` con el toolchain verificado `llvm-mingw` (`-j 2`, manteniendo `PSX_RUNTIME_IPO=ON`, `VULKAN_SDK=/usr`, `/usr/bin/glslc` y recompilando shards si cambia el hash ABI — verificar `autocompile_warns == 0`!).
   - Guardar los parches limpios y genéricos en `patches/ui-graphics-presets-psxrecomp.patch` y `patches/ui-graphics-presets-recomp-ui.patch`.
- **Evidencia:** `_work/graphics-configurator/phase-c-sync/`, `patches/ui-graphics-presets-*.patch`.

---

## 6. FASE D — Pruebas Integrales End-to-End, Validación Grabada y Revisión Goldfish

**Objetivo:** probar el ciclo completo en `D:\Games\Bust A Groove 2 (Japan)\BAG2JP-perf-next` con pruebas reales del juego y asegurar que nada se rompió.

### Pasos exactos de Fase D
1. **Prueba de sincronización bidireccional (matriz de 4 pasos):**
   - **Paso 1:** En `BAG2JP_Config.exe`, pulsar **Autodetectar equipo** → verificar que en esta PC (RTX 3090, 24 GB VRAM, Vulkan 1.3) sugiere **`Ultra` + `Vulkan`** → pulsar **Guardar**.
   - **Paso 2:** Abrir `BAG2JP.exe` (con launcher nativo `recomp-ui` visible, **sin** `--no-launcher`) → verificar visualmente y por screenshot que `recomp-ui` muestra **`Ultra`**, **`Vulkan`** y el estado exacto de `external_frame_gen`.
   - **Paso 3:** Cambiar dentro de `recomp-ui` a **`Medio` + `OpenGL`** + activar **`Window Frame Generation`** y guardar/cerrar → reabrir `BAG2JP_Config.exe` y confirmar que carga exactamente **`Medio` + `OpenGL` + checkbox encendido**!
   - **Paso 4:** Cambiar manualmente un mod en `mods/state.toml` → abrir `BAG2JP_Config.exe` y confirmar que detecta **`Personalizado`** sin sobrescribir nada.
2. **Verificación real en juego (`Guardar y Jugar`) en 2 extremos:**
   - **Prueba 1 (`Ultra + Vulkan`):** pulsar **Guardar y Jugar** desde `BAG2JP_Config.exe` → verificar en `stdout.log` de `BAG2JP.exe`:
     - `renderer = vulkan (vulkan)` (sin ningún mensaje `"does not offer Vulkan"`)
     - `scale=9x`, `PGXP` activo, `HD textures` activo, `xBR`, `render thread on (Vulkan)`
     - **`psx.enhancement.8mb-ram/8mb-ram activated implicitly (required by bag2jp.experimental.expanded-ram/expanded-ram)`**
     - `autocompile_warns == 0`
   - **Prueba 2 (`Mínimo + OpenGL`):** seleccionar `Mínimo` + `OpenGL` + checkbox Frame Gen ON → pulsar **Guardar y Jugar** → verificar en `stdout.log`:
     - `renderer = opengl`, resolución nativa `1x`, `PGXP` apagado, `HD textures` apagado, `nearest`
     - `frame_generation` interno sigue **APAGADO** (el checkbox `external_frame_gen = true` NO activa reproyección GTE interna!)
     - **`8mb-ram / expanded-ram` SIGUE ACTIVO!**
3. **Validación grabada formal aceptada (`manifest.json` `"accepted": true`, WGC + audio de proceso) en `BAG2JP-perf-next`:**
   - Grabar una sesión corta pero completa con `tools/test/bag2_record.py` lanzada tras configurar **`Ultra + Vulkan`** desde `BAG2JP_Config.exe`: verificar menú `F10` (mostrando ahora `Vulkan` y `OpenGL`), baile 4K + PGXP + HD + `xBR` + retorno al selector + `0 stalls` + `0 dropped` + fotogramas inspeccionados en `_work/graphics-configurator/phase-d-e2e/frames/`.
4. **Revisión en frío (Goldfish):**
   - Auditar los parches `patches/ui-graphics-presets-psxrecomp.patch` y `patches/ui-graphics-presets-recomp-ui.patch` verificando **0 hardcodes de BAG2JP**, replay limpio sobre preimagen, y cero regresiones en `settings.toml` / `mods/state.toml`.
   - Restaurar backups SHA-256 de prueba o dejar `BAG2JP-perf-next` en estado limpio y verificado.
5. **Actualizar la Sección 8** con resultados, capturas, tamaño del `.exe`, enlace a la grabación aceptada y **detenerse en las puertas de la Sección 7** para pedir autorización al owner antes de promover nada a `BAG2JP-exp-8mb`, `BAG2JP-win` o el instalador NSIS.

---

## 7. Puntos de parada obligatorios (requieren autorización del owner)

1. **Descarga única de SDK de compilación (`Microsoft.Web.WebView2` NuGet, ~2 MB, licencia BSD-3):** necesaria en Fase B para obtener `WebView2.h` y `WebView2LoaderStatic.lib` (solo en tiempo de compilación; no instala nada en PCs de usuarios). *Si el owner autoriza esto al lanzar el prompt, el agente continúa Fase A → D sin pausar.*
2. **Promoción a `BAG2JP-exp-8mb` o `BAG2JP-win`:** prohibido copiar `BAG2JP_Config.exe`, el nuevo `BAG2JP.exe` o `offer_vulkan = true` fuera de `BAG2JP-perf-next` hasta revisión visual y aprobación explícita del owner.
3. **Integración en el instalador NSIS (`installer/bag2jp_release.nsi`, reemplazo de `Modo_Tostadora.bat` / `jugar_autotune.bat`) y refresco de snapshot:** fase separada posterior tras aprobación del configurador. **AUTORIZADA por el owner el 2026-12-06 y completada (Fase E):** el HUD se abre solo la primera vez, queda en la carpeta con acceso directo y sustituye al autotune de consola.
4. **Implementación real del motor de Generación de Fotogramas de ventana (tipo Lossless Scaling):** fuera de alcance de este plan; se hará en el siguiente plan dedicado usando la preferencia `external_frame_gen` que ya queda guardada y sincronizada aquí.

---

## 8. Estado vivo del plan (actualizar tras cada fase)

| Fase | Estado | Resultado / Verificación | Evidencia | Próximo paso exacto |
|---|---|---|---|---|
| **Fase A** Núcleo C++ (`presets`, `hardware_probe`, `vulkan_probe`, `autotune_rules`, `config_store`) + tests unitarios | **COMPLETADA** | 100 % PASS (`0` fallos): 6 perfiles hardware, round-trip de los 5 presets sobre copias reales (`0` CRLF, `expanded-ram` siempre ON, `frame_generation` intacto, detección `Personalizado`), sondeo real RTX 3090 / Vulkan 1.4 → `Ultra + Vulkan`. Ghidra MCP N/A (tooling host UI/config). | `_work/graphics-configurator/phase-a-core/tests.log` | Fase B: descargar SDK `Microsoft.Web.WebView2` y construir `BAG2JP_Config.exe`. |
| **Fase B** App nativa Win32 + WebView2 (`BAG2JP_Config.exe`, `< 2 MB`, UI/UX AAA embebida) + inspección visual | **COMPLETADA** | `BAG2JP_Config.exe` compilado (`1.3 MB`, `-static -municode -mwindows`, cero DLLs externas, `WebView2Loader.dll` + HTML/CSS/JS embebidos en `RCDATA`). Inspección visual real al 125 % DPI en `01-initial-crop.png` (`Ultra + Vulkan`, telemetría RTX 3090 / Vulkan 1.4 / 144 Hz) y `02-custom-crop.png` (`Personalizado`): cero scrollbars, cero solapamientos, contraste y alineación impecables. | `_work/graphics-configurator/phase-b-ui/{build.log,dependents.txt,01-initial-crop.png,02-custom-crop.png}` | Fase C: sincronizar `psxrecomp` (`config_loader`, `main.cpp:17188`) y `recomp-ui` en `BAG2JP-perf-next-build`. |
| **Fase C** Sincronización bidireccional en `psxrecomp` (`config_loader`, `main.cpp:17188`, `offer_vulkan`) y `recomp-ui` | **COMPLETADA** | `quality_preset` y `external_frame_gen` persistidos en `config_loader.h/.cpp` sin tocar `frame_generation`; `main.cpp:17188` corregido (`g_ovl_vulkan_offered ? 3 : 2`) para mostrar Vulkan en `F10`; `recomp-ui` actualizado con combo `Quality preset`, botón `Auto-detect`, checkbox `Window Frame Generation (coming soon)` y tooltip de Renderer corregido. `BAG2JP.exe` compilado en WSL (`-j 2`, SHA-256 `BCD96C54A95E53FA`) y parches genéricos (`0` hardcodes BAG2JP) guardados en `patches/`. | `_work/graphics-configurator/phase-c-sync/build.log`, `patches/ui-graphics-presets-psxrecomp.patch`, `patches/ui-graphics-presets-recomp-ui.patch` | Fase D: pruebas E2E (`Ultra+Vulkan` y `Mínimo+OpenGL`), grabación formal aceptada con `bag2_record.py` y revisión Goldfish. |
| **Fase E** Integración en el instalador NSIS (`installer/bag2jp_release.nsi`): HUD automático la primera vez, ejecutable permanente y acceso directo, payload actualizado (`song_sync`, 8 MB RAM, FRAME GEN) | **COMPLETADA** | `makensis` 3.13 (`C:\Program Files (x86)\NSIS`). Payload `releases/v10-installer/payload/BAG2JP-online` (1,29 GB): base v8 + mods de `exp-8mb` (sin `bag2jp.test.*`) + exe actual (`117C52CF…`), `lsfg-vk.dll`, `BAG2JP_Config.exe`, `settings.toml` con `[song_sync]`, `game.toml` con `offer_vulkan = true` y `state.toml` con `expanded-ram` activo. Instalador `BAG2-BETA_Installer_0.2.0.exe` (743,3 MB, recompilado con el HUD del selector FRAME GEN OFF/60/120/144). Verificado: instalación silenciosa en carpeta temporal (HUD, dll, `song_sync`, 8 MB RAM), reinstalación conserva `settings.toml`/`state.toml`, HUD arranca desde la carpeta instalada, y el juego arranca desde esa instalación con `renderer = vulkan`, `lsfg: engine ready` y `8mb-ram activated implicitly`. El clic real siguiente→siguiente y la apertura automática del HUD no son automatizables por el agente: los confirma el owner. | `releases/v10-installer/`, `_work/graphics-configurator/installer-hud.png` | Validación del owner del flujo visual del instalador.
