# Plan de trabajo: Modo VS CPU dentro de `2 player game` (`mode == 2`)

- **Estado:** `APPROVED — Ready for execution (Phase 0 -> Phase 4)`
- **Fecha:** 2026-12-16
- **Objetivo:** Implementar un modo **VS CPU** nativo dentro de la opción `2 player game` (`mode == 2`) en BAG2JP (`SLPM_862.19`, PSXRecomp) como plugin dedicado `bag2jp.feature.vs-cpu`.

---

## 1. Decisiones aprobadas por el owner (2026-12-16)

1. **Disparador de entrada del 2.º jugador ("presionar enter"):**
   - Botón PSX **`Start` en Puerto 2** (`PAD_START = 0x0008` en formato SIO active-low). Funciona tanto con el botón `Start` de cualquier segundo mando físico como con la tecla configurada en `[player2] start` de `keybinds.ini`.
2. **Dificultad de la CPU (`0x8005E661`) + popup `CPU LEVEL`:**
   - Se mantiene el popup nativo `COMMAND: EASY / NORMAL / MIX` para el repertorio de pasos de la CPU.
   - Justo después de confirmar `COMMAND`, se muestra un popup HUD propio **`CPU LEVEL`** (interceptando Círculo cuando `p2.state == 2` antes de que `007.dbi` pase a `p2.state == 3` / Stage Select), con 4 opciones:
     - `EASY` (`20`)
     - `NORMAL` (`50`, por defecto)
     - `HARD` (`85`)
     - `VERY HARD` (`110`)
   - Estilo visual consistente con `bag2jp_charsel_popup.c` (`cv_round_rect`, despliegue vertical en 8 frames + sacudida de impacto metálico, glifos nativos de fuente, punto rojo + flechas, pie `O OK  X BACK`).
   - `X` cierra `CPU LEVEL` y vuelve al popup nativo `COMMAND` (`p2.state == 2`).
   - `O` confirma `cpu_level` y reinyecta 1 frame de Círculo en Puerto 1 para que `007.dbi` avance `p2.state: 2 -> 3` → Stage Select.
   - Si P2 pulsa `Start` mientras `CPU LEVEL` está abierto, se cierra de inmediato, pasa a `HUMAN_2P`, restaura `"2p"` / `"2P"` en VRAM y entrega `COMMAND` (`p2.state == 2`) al P2.
   - También se expone el valor por defecto en el manifiesto y en el menú `MODS`.
3. **Persistencia entre revanchas y retorno a CPU:**
   - Se recuerda `HUMAN_2P` durante revanchas consecutivas dentro de `2 player game`.
   - Al salir al Menú Principal (`002.dbi`) y volver a entrar en `2 player game`, se reinicia siempre a **CPU**.
   - Opcionalmente, en Character Select (`phase == 1`, sin popups abiertos), P2 puede pulsar `Select` (`0x0001` SIO) para devolver el lado 2 a CPU (`HUMAN_2P -> CPU_*`, re-subiendo `"Cpu"`/`"CPU"` a VRAM).
4. **Pantalla de ganador y anunciador en VS CPU:**
   - Banner nativo **`"YOU WIN!"` / `"YOU LOSE!"`** (parcheando `005.dbi` `0x80093BEC` de `0x14820011` a `0x10000011` solo mientras `CPU_MATCH` está activo, con guardia de palabra y restauración al salir, asegurando `0x8005E6C8 = 0`).
   - Anunciador nativo `"<Personaje> WINS!"` (`0x80098C94` sin modificar).
5. **Estilo visual de `"Cpu"`:**
   - Fiel a la imagen de referencia del owner (`C:/Users/israe/.gemini/antigravity/brain/4df1d56b-22b0-43b7-bd8c-17d2604ee614/.user_uploaded/media_1797475999608_37aefbd6.png`): letras `"Cpu"` en amarillo estilo cómic con borde negro grueso y acento rojo/oscuro detrás en `002.tim` (96×28 4bpp dentro de la CLUT existente `(512, 481)` sin tocar `"1p"`).
   - Etiqueta pequeña `"CPU"` en el cursor del grid en `007.tim` (20×8 4bpp dentro de la CLUT existente `(528, 485)`).
   - Título `"CPU"` en el popup de versión/traje de `bag2jp_charsel_popup.c:246`.
6. **Aviso HUD con efecto respiración:**
   - Mostrar un aviso compacto en HUD (p. ej. `"P2 PRESS START"`) mientras el lado 2 sea CPU en `007.dbi` (`CPU_PICK_P1`, `CPU_PICK_RIVAL`, `CPU_STAGE`).
   - Efecto sinusoidal suave de aparición/desaparición ("respiración") usando `SDL_GetTicksNS()` (periodo ~2.2 s, alpha ~0.20..1.00) renderizado vía `bag2jp_hud_add`, con estrategia ligera de canvas/refresco para no degradar el rendimiento 4K/120fps.
   - Se oculta inmediatamente al pasar a `HUMAN_2P` o salir de `007.dbi`.

---

## 2. Hechos técnicos verificados (Ghidra MCP + Overlays + Runtime)

- **`SLPM_862.19`** (`sha256: ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe`, base `0x80010000`):
  - `0x80020170`: inicialización 2P llamada desde `002.dbi`; **no** inicializa `0x8005E661` (habilidad CPU).
  - `FUN_80033C10`: fija `*(uint8_t*)(dancer_ptr + 7) = 1` para bailarines CPU; en `mode == 2` lo deja en `0`.
  - Variables clave: `0x8005D2C4` (`mode`, `2` = 2P), `0x8005D3D4` (`root`), `0x8005D3DC` (`match_state`, `>= 6` victoria), `0x8005E661` (`cpu_skill`), `0x8005E681` (`challenger_flag`), `0x8005E699` (`winner`: `1` P1, `2` P2/CPU, `3` empate), `0x8005E6C8` (`human_player`, `0` = P1), `0x8005E6CC` (`command_diff[2]`), `0x8005F20C` / `0x8005F20E` (estado de conexión P1/P2), `0x8005F810` / `0x8005F814` (punteros a bailarín P2 y compañero).
- **`system/002.dbi`** (Menú Principal):
  - `0x80098E10..0x80098E7C`: habilita `2 player game` (`0x801920A8 = 1`) solo si `0x8005F20C` y `0x8005F20E` están conectados.
  - `0x80099D94..0x80099DCC`: inicia 2P (`mode = 2`, carga `007.dbi`, root `0x10`).
- **`system/007.dbi`** (Character & Stage Select, base `0x8008F890`):
  - Guardias de residencia: `0x80091DB0 == 0x27BDFFC8`, `0x80093138 == 0x27BDFFB0`.
  - Fase: `*(uint32_t*)0x80096F94` (`0` init, `1` charsel, `2` transición a stage, `3` stage select, `4` cancelar stage, `5` confirmar salida, `6` challenger).
  - Bloques de jugador: `0x800971D4` (P1) y `0x800971F4` (P2), stride `0x20`: `+0x18` timer anim, `+0x19` índice pad, `+0x1A` cursor char, `+0x1C` traje, `+0x1E` estado (`1` grid, `2` popup nativo `COMMAND`, `3` confirmado), `+0x1F` dificultad de comandos.
  - `FUN_8008FB50` (`0x8008FB94..0x8008FBE0`): Cruz en P1 (`p1.state==1`) o Cruz en P2 (`p2.state==1`) sale al Menú Principal -> **nunca** enrutar Cruz de P1 a Puerto 1 cuando `p2.state == 1` y los popups estén cerrados; enrutar a Puerto 0 para desconfirmar a P1 (`3 -> 1`, recarga retrato `0x80092318`).
  - `0x8009039C..0x800903F4`: Cruz con `state == 2` cancela `COMMAND` (`2 -> 1`).
  - `FUN_800911B8`: Stage Select ya lee ambos mandos en `mode == 2`.
  - `0x800908D0..0x80090930` y Fase 4 (`0x80090BC8`): Cruz de P1 escribe `*(uint8_t*)0x80096FBA = 0` (dejando `p2.state == 3`). En `CPU_STAGE`, fijar `0x80096FBA = 1` al cancelar Stage para que Fase 4 resetee `p2.state = 1` y conserve `p1.state = 3`.
  - `psx_mod_psyq_load_image` (`mod_guest_services.c:194-214`): exige RAM principal alineada a 4 bytes (`< 2 MB`), rechaza Expansion 1.
- **`assets/archive/system/015.bpe/content/`**:
  - `002.tim` (`tim[1]` en `0x80096B28`, 4bpp): VRAM `(534, 320, 24×56)` = 96×56 px, CLUT `(512, 481, 16×1)` (transparente 0, amarillos 10..13, negros 14..15, rojos 1,3,6,8, azules 4,9, grises 2,7). Mitad inferior `"2p"` = VRAM `(534, 348, 24, 28)` = 1344 bytes.
  - `007.tim` (`tim[6]` en `0x80096C18`, 4bpp): VRAM `(534, 376, 15×24)`, CLUT `(528, 485, 16×1)`. Etiqueta `"2P"` = VRAM `(544, 384, 5, 8)` = 80 bytes.
- **`system/005.dbi`** (Match, base `0x8008F890`):
  - `mod_instruction_sites` ya existentes en `game.toml`: `0x8009A9DC` (`0x3C038006`), `0x8009ADB4` (`0x145100B3`), `0x8009ADC8` (`0x128200AE`). No enganchar `0x80099CD0`, `0x8009ADF0`, `0x8009AFE0` para conservar IA CPU auténtica.
  - Múltiples plugins pueden enganchar la misma dirección (`mod_runtime.cpp:3824`).
  - `FUN_80097354` (Pausa) comprueba `0x8005F20C` y `0x8005F20E`.
  - `FUN_80093B4C` (`0x80093BEC`, `0x14820011` -> `0x10000011` en `CPU_MATCH`) muestra `"YOU WIN"` / `"YOU LOSE"`.
  - `FUN_8009D264` (`0x8009D350..0x8009D388`): reenviar `Start` de P1 (`0x0008` SIO) a Puerto 1 cuando `DAT_8005E699 == 2 && DAT_8005D3DC >= 6` para poder saltar la victoria de la CPU.
  - `FUN_8009D1A0`: fin de canción en `mode == 2` con `0x8005E681 == 0` vuelve nativamente a `007.dbi` root `0x10`.
- **PSXRecomp controller source** (`pad_external_input.c:77-87`): fuente neutra offline en Puerto 1 (`buttons = 0xFFFF`, `analog = 0`) satisface los checks de conexión de `002.dbi` y `005.dbi` preservando entradas físicas reales de P2 (`src & local`).
- **Guardias de no-interferencia (permanecer `INACTIVE`):**
  - `bag2jp_netsync_linked() != 0` (Online Match)
  - `*(uint8_t*)0x8005E681 != 0` (1P challenger)
  - Soundtracks TEST PLAY (`st_p2_ap_force`)
  - `mode != 2`
  - Mod desactivado o `BAG2JP_VS_CPU=0` / bypass del harness de pruebas.

---

## 3. Fases de ejecución

### Fase 0 — Estructura del plugin, contrato entre plugins y compatibilidad del harness
- Crear `mods-src/bag2jp.feature.vs-cpu/`:
  - `1.0.0/manifest.toml`
  - `bag2jp_vs_cpu.h` (`bag2jp_vs_cpu_is_side2_cpu()`, `bag2jp_vs_cpu_filter_pads(...)`, `bag2jp_vs_cpu_reattach()`)
  - `bag2jp_vs_cpu_logic.h` (máquina de estados pura en C sin dependencias PSX/SDL, testeable en host)
  - `bag2jp_vs_cpu_art.h` (arrays 4bpp generados + rects VRAM)
  - `bag2jp_vs_cpu.c` (hooks VBlank, `007.dbi`, `005.dbi`, controller source Puerto 1, pad transform, HUD respiración y popup `CPU LEVEL`)
- Integrar en:
  - `CMakeLists.txt` (repo canónico y `D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP`)
  - `mods-src/bag2jp.feature.bag1-content/bag2jp_charsel_popup.c` (encadenar `bag2jp_vs_cpu` antes de `cs_run`, cambiar `"PLAYER 2"` -> `"CPU"` en línea 246 cuando corresponda, exponer consulta de popup abierto)
  - `mods-src/bag2jp.feature.netsync/src/bag2jp_netsync.c` (llamar `bag2jp_vs_cpu_reattach()` al desconectar y desactivar fuente neutra Puerto 1 mientras `s_linked == 1`)
  - `mods-src/bag2jp.feature.mods-menu/bag2jp_mods_menu.c` (selector de dificultad por defecto y toggle del modo VS CPU)
  - `tools/test/versus_session.py` / `tools/test/bag2_versus.ps1` (compatibilidad mediante `BAG2JP_TEST_2P_HUMAN=1` en `DECLARED_FIXTURE_ALLOWLIST` o pulsación automática de `P2 Start` al entrar a Character Select).

### Fase 1 — Arte nativo `"Cpu"` / `"CPU"` en 4bpp e intercambio dinámico en VRAM
- Crear `tools/build_vs_cpu_art.py`:
  - Verificar SHA-256 de `002.tim` y `007.tim`.
  - Generar `"Cpu"` 96×28 4bpp fiel a la imagen de referencia dentro de la CLUT `(512, 481)` y `"CPU"` 20×8 4bpp dentro de la CLUT `(528, 485)`.
  - Exportar `bag2jp_vs_cpu_art.h` (incluyendo bytes stock de `"2p"` y `"2P"` para restauración exacta) y previsualizaciones PNG en `_work/vs-cpu/`.
- Implementar carga y restauración segura en VRAM vía `psx_mod_psyq_load_image` usando buffer scratch temporal en RAM principal (guardando y restaurando su contenido en la misma llamada).

### Fase 2 — Puerto 2 virtual, enrutamiento de mandos, popup `CPU LEVEL` y HUD respiración
- Registrar `psx_mod_set_controller_source(1, ...)` neutro (`0xFFFF`) cuando esté offline y activo.
- Cadena de transform determinista: `mods_menu -> vs_cpu -> charsel_popup`.
- Máquina de estados completa (`INACTIVE`, `CPU_PICK_P1`, `CPU_PICK_RIVAL`, `CPU_LEVEL_POPUP`, `CPU_STAGE`, `CPU_MATCH`, `HUMAN_2P`) con anti-rebote al soltar botones entre transiciones.
- Reglas de Cruz, cancelación de Stage Select (`0x80096FBA = 1`), popup `CPU LEVEL` (`EASY 20`, `NORMAL 50`, `HARD 85`, `VERY HARD 110`), toma de control de P2 con `Start` (y cesión opcional con `Select`) y aviso HUD `"P2 PRESS START"` con efecto respiración (`SDL_GetTicksNS()`, ~2.2 s, `bag2jp_hud_add`).

### Fase 3 — Partida VS CPU auténtica en `005.dbi` y cierre de ciclo
- Hooks en `0x8009A9DC`, `0x8009ADB4`, `0x8009ADC8` (sin bloqueadores de fumble/miss/attack).
- Escritura explícita de `0x8005E661` al iniciar partida y en Retry.
- `*(dancer+7) = 1` en `0x8005F810` (y `0x8005F814` si aplica).
- Parche reversible de `0x80093BEC` (`"YOU WIN!"` / `"YOU LOSE!"`), salto de victoria con `Start` de P1 cuando gana CPU (`DAT_8005E699 == 2 && DAT_8005D3DC >= 6`), Pausa/Retry/Quit y retorno limpio a `007.dbi` / `002.dbi`.

### Fase 4 — Tests de host, compilación, despliegue, Goldfish Review y validación grabada
- Tests unitarios en host (`tests/test_vs_cpu_logic.c`, WSL `gcc -Wall -Wextra -Werror`).
- `D:/Dev/Tools/ghidra-mcp-python/python.exe tools/workflow/bag2_workflow.py preflight`.
- Compilación Windows vía WSL/llvm-mingw (2 jobs) en `D:/Dev/Recomp/BAG2JP-perf-next-build/BAG2JP` (`build-win-perf-next`).
- Despliegue en `D:/Games/Bust A Groove 2 (Japan)/BAG2JP-exp-8mb` (preservando `bag2jp.experimental.expanded-ram/expanded-ram` + `psx.enhancement.8mb-ram/8mb-ram` y `card1.mcd`; nunca tocar `BAG2JP-win`).
- Cold Review obligatorio (Goldfish, `notes/goldfish-review.md`) sobre `mods-src/**`.
- Validación grabada obligatoria (`tools/test/bag2_record.py` + `ffmpeg-skill` frame a frame, `manifest.json` `"accepted": true`) cubriendo:
  - Caso A: Flujo completo VS CPU + popup `CPU LEVEL` + aviso HUD respiración + partida real hasta fin de canción y retorno.
  - Caso B: Retroceso completo (Stage -> `CPU LEVEL` / CPU -> P1 -> Menú Principal).
  - Caso C: Entrada en vivo de P2 con `Start` (`"Cpu"` -> `"2p"`) y cesión opcional con `Select`.
  - Caso D: No-regresión (1P, Online, Soundtracks TEST PLAY, `bag2_versus.ps1`).
- Actualización de `notes/ui-mods.md`, `_work/current-state.json` y checkpoint Git local preservando cambios previos.
