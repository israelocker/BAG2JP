# Generación de fotogramas externa (lsfg-vk) en BAG2JP

**Estado:** Fase 4.1 completada. Fase 5 bloqueada (requiere autorización del owner para validación en juego).

## 1. Resumen

El puerto BAG2JP guarda la preferencia `external_frame_gen` en el launcher, el menú F10 y el
configurador de gráficos, pero históricamente no la consumía nadie. Este documento describe su
integración real en el renderer Vulkan de Windows mediante el motor `lsfg-vk-pipeline` (frame
generation nativa Win32), el wrapper `lsfg_host` y la CLI `--lsfg-status`.

**Despliegue:** solo `D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb`. Nunca `BAG2JP-win`.
`lsfg-vk.dll` nunca se redistribuye vía git o instalador público; va junto al exe en el tester
installer y su fuente está en `_work/lsfg-vk-dll/` (git-ignorado).

## 2. Componentes

| Componente | Ubicación | Descripción |
|---|---|---|
| Motor lsfg-vk | `psxrecomp/runtime/third_party/lsfg-vk/` | Vendorizado (23 archivos + thirdparty/vulkan + thirdparty/vk_video) |
| Wrapper C/C++ | `psxrecomp/runtime/src/lsfg_host.h`, `lsfg_host.cpp` | C++20 sobre `lsfgvk::Instance`/`Context`, API C para el renderer |
| Renderer FG | `psxrecomp/runtime/src/gpu_vk_renderer.c` | Integración en `create_swapchain()` / `submit_present()` / `destroy_swapchain()` |
| Cabecera renderer | `psxrecomp/runtime/include/gpu_vk_renderer.h` | Declaraciones + setters hot-reload |
| CMake | `psxrecomp/runtime/runtime.cmake` | Lib estática `lsfg-vk-pipeline` + link al runtime |
| Configuración | `psxrecomp/recompiler/src/config_loader.{h,c}` | Claves `external_frame_gen_*` (leer/escribir settings.toml) |
| Entrada UI | `psxrecomp/runtime/src/main.cpp` | Poblado desde `us.settings.toml`, llamado antes de `vk_renderer_init_context()` |

## 3. Protocolo de timeline (Fase 2)

V inicia en 1 e incrementa de 2 por frame:

1. Frame N blit de swapchain → capa fuente `N % src_layers`.
2. Señalar timeline V, presentar swapchain.
3. `lsfg_host_generate()`.
4. Esperar timeline V+1 (engine finalizó).
5. Adquirir segunda imagen de swapchain B.
6. Blit destino (frame interpolado) → B, presentar B.
7. `V += 2`.

Primer frame: se siembran ambas capas fuente 0 y 1 con el mismo frame.

## 4. Extensiones y features Vulkan

- `VK_KHR_EXTERNAL_MEMORY_WIN32_EXTENSION_NAME`
- `VK_KHR_EXTERNAL_SEMAPHORE_WIN32_EXTENSION_NAME`
- `VkPhysicalDeviceVulkan12Features{timelineSemaphore=VK_TRUE}`
- `apiVersion` de instancia: `VK_API_VERSION_1_2` → `1_1`
- Funciones Win32 (`p_vkGetMemoryWin32HandleKHR`, etc.) cargadas manualmente como
  `PFN_vkVoidFunction`, casteadas al call time.
- `VK_IMAGE_USAGE_TRANSFER_SRC_BIT` añadido al uso de imágenes del swapchain.
- `img_count = minImageCount + 1 + (s_lsfg_active ? 1 : 0)`.
- `FIFO` forzado cuando `s_lsfg_active` (override de MAILBOX).
- `destroy_swapchain()` llama `lsfg_host_destroy()`.

## 5. Opciones de configuración (settings.toml)

| Clave | Tipo | Default | Descripción |
|---|---|---|---|
| `external_frame_gen` | bool | false | Activar FG externa |
| `external_frame_gen_backend` | string | auto | Backend/DLL |
| `external_frame_gen_multiplier` | int | 2 | Multiplicador de FPS (1-4) |
| `external_frame_gen_flow_scale` | float | 1.0 | Escala de flujo del motor |
| `external_frame_gen_performance_mode` | bool | false | Modo rendimiento del motor |
| `external_frame_gen_pacing_mode` | string | vsync | Modo de pacing |
| `external_frame_gen_override_present_mode` | bool | true | Forzar FIFO cuando FG activo |
| `external_frame_gen_preserve_swapchain_image_count` | bool | false | Preservar count de imágenes |
| `external_frame_gen_suspend_in_menus` | bool | true | Suspender FG con menú host abierto |
| `external_frame_gen_dll_path` | string | (next to exe) | Ruta al DLL lsfg-vk.dll |

El renderer expone setters hot-reload para todas: `vk_renderer_set_external_frame_gen_*`.

## 6. CLI `--lsfg-status`

`BAG2JP.exe --lsfg-status` imprime la configuración FG (config por defecto y valores
user), detecta si `lsfg-vk.dll` está presente junto al exe (o en `external_frame_gen_dll_path`),
y sale sin iniciar el juego.

Ejemplo con DLL ausente:
```
psxrecomp: lsfg-vk status
  external_frame_gen      = (default false)
  external_frame_gen_multiplier = (default 2)
  lsfg-vk.dll at ...\BAG2JP-exp-8mb\lsfg-vk.dll = missing (FG disabled)
```

## 7. Fase 4.1 — Suspend-in-menus

Cuando `s_lsfg_suspend_in_menus` está activo (default true) y `psx_host_menu_overlay_image()`
devuelve 1 (menú host abierto), `submit_present()` omite toda la inserción FG (blit a capa fuente,
señal timeline, `lsfg_host_generate()`, segundo present). El juego presenta normalmente.

## 8. Always / Never

- **Siempre:** conservar expanded-RAM + 8mb-ram; validar en `BAG2JP-exp-8mb`; grabar toda
  validación en juego; ejecutar preflight antes de editar; mantener `BAG2JP-win` intacto;
  compilar con entorno verificado y dos jobs.
- **Nunca:** tocar `[video] frame_generation` (OpenGL); meter DLL propietario en git o
  instalador; afirmar ganancia sin grabación aceptada; cambiar present mode del usuario en
  silencio; declarar soporte OpenGL de este FG.

## 9. Pendiente

- Fase 4.2-4.4: casos límite (alt-tab, resize, cambio de monitor/Hz, VSync on/off, minimizar,
  guardado de estado, rewind, online), formato HDR, latencia.
- Fase 5: validación en juego grabada (`tools/test/bag2_record.py`, `manifest.json`
  `"accepted": true`) — REQUIERE autorización del owner.
- Fase 6: cierre, documentación, snapshot refresco, revisión en frío (`notes/goldfish-review.md`).
