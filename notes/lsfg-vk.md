---
id: bag2jp-lsfg-vk
title: "lsfg-vk: autorización, origen del DLL y estado de la integración"
tags: ["framegen", "vulkan", "lsfg-vk", "lossless-scaling", "licencia"]
summary: "Autorización del autor por Discord (2026-12-04) y verificación del lsfg-vk.dll: no está en el repositorio de lsfg-vk; lo aporta la rama beta 'lsfg-vk' de Lossless Scaling en Steam, que sustituye la instalación por 3 archivos. DLL verificado: PE64, 101 recursos RCDATA con los RID esperados y 99 blobs SPIR-V."
related: ["plans/pending/lsfg-vk-frame-generation-plan.md", "notes/project.md", "notes/assets.md"]
created: "2026-12-05"
updated: "2026-12-05"
edited: "2026-12-05"
doc_kind: topic
---

# lsfg-vk en BAG2JP

## Autorización (2026-12-04)

El owner habló con el autor (PancakeTAS) por Discord y obtuvo permiso para tomar el
archivo DLL de su programa e integrarlo en el port. Fecha y canal según el owner;
texto exacto de la conversación y captura: pendientes de adjuntar.

Límites que siguen vigentes:

- La autorización cubre **integrar** el motor. No convierte `Lossless.dll` ni
  `lsfg-vk.dll` en redistribuibles: nunca entran en git, en el instalador ni en el
  snapshot. Cada usuario aporta los suyos.
- BAG2JP es un port gratuito no comercial, así que la cláusula NC de
  CC BY-NC-ND 4.0 no es el problema; la ND se cubre con este permiso explícito.

## De dónde sale `lsfg-vk.dll`

No está en el repositorio de lsfg-vk (`git.lsfg-vk.dev/lsfg-vk`, tag 2.0.0) ni en
`lsfg-vk-archive`: solo hay fuentes y binarios de Linux. El proyecto lo espera dentro de
la carpeta de Lossless Scaling (`lsfg-vk-config/src/config.cpp`, `findDll()`); la guía de
instalación pide cambiar Lossless Scaling a la rama beta **`lsfg-vk`** en Steam.

Verificado el 2026-12-05 con la rama seleccionada: Steam renombra la entrada a
«Lossless Scaling [lsfg-vk]» y **reemplaza la instalación por 3 archivos**:

| Archivo | Bytes | SHA-256 |
|---|---|---|
| `lsfg-vk.dll` | 2.143.232 | `D22B2D3F77B31FB7926A08DEC2A118C6E83BA6E772FE0F16476ABF986C865804` |
| `Lossless.dll` | 7.521.280 | `626B196D799606CD4250B7B29E04228692AB70CF56A5D1BBB56D748C8219F0EB` |
| `README.txt` | 20 | (solo `https://lsfg-vk.dev/`) |

Consecuencias:

- El programa Lossless Scaling **no arranca** en esa rama (`LosslessScaling.exe`
  eliminado). Es un paquete de «archivos requeridos», no una beta del programa.
- Al volver a la rama estable, Steam borra `lsfg-vk.dll`. Copia local de trabajo:
  `_work/lsfg-vk-dll/` (ignorado por git).

## Verificación del DLL (paso 1.1)

- PE32+ x86-64; `.text` 0xED8, `.rdata` 0xD8E y `.rsrc` 0x208AE8: es un contenedor de
  shaders, no una librería con lógica.
- 101 recursos RCDATA (tipo 10), IDs 1–98, 2147488584 y tipos 16/24
  (versión/manifiesto). Coincide con el esquema de `parseDll()`: RID 1 = generate,
  2147488584 = mipmaps (corregido: 0x80001348, no 0x80000208), 3–26 y variantes FP16.
- 99 firmas SPIR-V (`03 02 23 07`) dentro de los recursos: la v2 ya entrega SPIR-V, no
  DXBC, así que no hace falta la conversión DXBC→SPIR-V descrita en el blog de la v1.
  Verificado: `parseDll()` sin modificar lee el DLL del owner (99 recursos, 0 ausentes,
  96 shaders con magic SPIR-V).

Script de inspección: `%TEMP%/pe_rsrc.py` (parseo de recursos PE); repetible con
`py -3.13 pe_rsrc.py <dll>`.

## Resultado de la fase 1 (2026-12-05)

- Fuente vendorizada: `_work/lsfg-vk-src` (clone tag 2.0.0, ignorado por git).
  Compila en Windows con `x86_64-w64-mingw32-clang++ -std=c++20` (WSL/llvm-mingw).
- Puente Win32: `ExternalHandle = void*`, memoria/semáforo `OPAQUE_WIN32`, export vía
  `getMemoryWin32HandleKHR`/`getSemaphoreWin32HandleKHR`, import vía
  `importSemaphoreWin32HandleKHR`. Tipos de handle centralizados en
  `vkhelper::OPAQUE_MEMORY_HANDLE`/`OPAQUE_SEMAPHORE_HANDLE` (los usa también
  `pipeline.cpp`).
- Dos fallos de portabilidad encontrados y corregidos: heap BAR para buffers
  host-visibles (`VK_ERROR_OUT_OF_DEVICE_MEMORY`) y export con `OPAQUE_FD` en
  `pipeline.cpp`.
- Harness `_work/lsfg-vk-build/harness.cpp`: importa los handles exportados, sube dos
  frames, ejecuta `dispatch(1)`/`acquire()`/`idle()` y escribe `generated.ppm`.
  Resultado con el DLL real: `1280x720 layers=2 format=37` (A2B10G10R10),
  `nonBlack=921599/921600`, `OK`.
- **Implicación para la fase 2:** el motor entrega `A2B10G10R10` (format 37), no BGRA8;
  el renderer tendrá que pedir/hacer la conversión o elegir el color space que devuelva
  RGBA8. Los buffers host-visibles deben ir a memoria de sistema, no al heap BAR.

## Distribución a testers (decisión del owner, 2026-12-05)

Owner: "no te pido que lo subas a git, es para los tester, y ellos tienen tambien lossless
ademas ya tengo la autorización del autor para usarlo como esta documentado".

- `lsfg-vk.dll` se **incluye en el instalador de testers** (junto al exe), para que solo
  tengan que instalar, autoconfigurar en el HUD y jugar.
- Sigue **fuera de git** y de cualquier publicación pública; la copia de origen es
  `_work/lsfg-vk-dll/` (hashes arriba).
- Los testers también tienen Lossless Scaling; el runtime buscará primero el DLL junto
  al exe y, si falta, en la instalación de Steam.

## Siguiente paso

Fase 2 del plan (`plans/pending/lsfg-vk-frame-generation-plan.md`): integrar el motor en
`gpu_vk_renderer.c` (ciclo de vida, copia del swapchain, inserción de frames, FIFO +1
imagen, interacción con el pacer).

## Fase 5: validación en juego (2026-12-05)
- Cuelgue arreglado (semáforo timeline importado mal, falta de señal timeline, espera sin límite, segundo present sin recursos propios). Toma `lsfg5` aceptada sin cuelgue.
- Ritmo a la frecuencia del monitor: `lsfg_host_dispatch(total)` + `lsfg_host_acquire_next`; generados por fotograma real según slots de refresco (tope multiplicador-1). Exe 1E4910378FDAA015 en BAG2JP-exp-8mb, `external_frame_gen_multiplier = 3`.
- Toma `lsfg6` aceptada (389 latidos, 59.94 fps reales, Responding=True). Log runtime `lsfg_rate presents_per_s` estable 143.9-144.1 (84 generados/s) a 143 Hz. La grabación WGC está limitada a 60 fps: no prueba los 144 visualmente.
- Pendiente: conformidad visual del owner (artefactos de interpolación es juicio humano); el lanzador borra `external_frame_gen`/renderer al pulsar PLAY (se usa skip_launcher); game.toml necesita `offer_vulkan = true`. Backups `*.bak-lsfg-test` en G.
- Lanzador (2026-12-05): la semilla de primera ejecución se reconstruía desde globales y perdía `external_frame_gen*`; ahora se copian de settings.toml y el interruptor del lanzador se guarda. `offer_vulkan = true` añadido al game.toml del proyecto. Exe EC72C00716AE58BA desplegado, `skip_launcher = false`. Verificado: tras salir del lanzador settings.toml conserva vulkan/external_frame_gen/multiplicador 3. No verificado: pulsar PLAY (el escritorio estaba en uso por el owner). Revisión en frío pendiente.
