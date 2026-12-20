# Plan: pantalla nativa OPTIONS > SOUNDTRACKS (song_sync en vivo)

Estado: BORRADOR, pendiente de aprobación del owner (2026-12-06).
Referencia visual del owner: miniatura del escenario, nombre debajo con flechas ◀ ▶, panel inferior con controles.

## 1. Objetivo y aceptación

Nueva entrada **SOUNDTRACKS** dentro de OPTIONS del juego (junto a MODS). Pantalla:

```
            [ miniatura del escenario ]
        ◀        NOMBRE ESCENARIO        ▶
   VOLUME   [=========o-------]
   PLAY / STOP          (texto conmuta según estado real)
   SYNC     [----o----]  +2000 ms
   PROBAR
```

Aceptación (todo con grabación `bag2-game-recording`, `manifest.json accepted: true`):
1. ◀ ▶ recorren todas las canciones de baile (BAG2 16 + BAG1 importadas) con miniatura y nombre correctos.
2. PLAY reproduce la canción del escenario; el texto pasa a STOP; STOP la detiene y vuelve a PLAY. Cambiar de canción con ◀ ▶ detiene la reproducción.
3. VOLUME cambia el volumen audible en vivo.
4. SYNC: rango −5000..+5000 ms; mantener pulsado = paso lento los primeros 2 s y rápido después; al soltar vuelve a lento.
5. Al pulsar PLAY tras cambiar SYNC, el inicio respeta el valor sin reiniciar el juego: +2000 → música empieza 2 s tarde; −2000 → empieza 2 s adelantada (avanzada dentro de la canción).
6. Cada cambio de SYNC escribe inmediatamente la clave de esa canción en `settings.toml [song_sync]` (conservando comentarios y el resto del archivo).
7. Al arrancar, el juego lee `settings.toml` y la pantalla muestra exactamente esos valores. Editar el archivo con el juego abierto NO se aplica hasta el siguiente arranque (comportamiento deseado, sin vigilar el archivo).
8. PROBAR lanza una partida VS en el escenario de la canción seleccionada contra un rival aleatorio con autoplay solo en P2 (P1 juega el humano), aplicando el SYNC actual; al terminar vuelve a SOUNDTRACKS.
9. Se conserva el mod `expanded-ram` + `8mb-ram` activo, y el resto de OPTIONS/MODS funciona igual.

## 2. Contexto ya verificado (no repetir)

- `notes/song-start-sync.md`: offsets son SOLO audio. Positivo = línea de retardo (silencio primero); negativo = salto de sectores XA tras el far seek (avance real, exe CC01F312). El juego termina la canción por su reloj de frames (offsets grandes recortan cola/terminan antes).
- Nombre de canción: `b1n_song` en `mods-src/bag2jp.feature.bag1-content/bag2jp_bag1_stage.c` (índice XA *8 + canal; `bag1_*` según perfil). `b1n_in_dance()` devuelve NULL fuera del baile → **en el menú hoy el offset no se aplica** (punto clave a resolver).
- `cdrom.c` del framework (patch `patches/psxrecomp-song-start-offsets.patch`) lee `[song_sync]` al arranque. Rango actual en archivo: −10000..10000.
- Menú OPTIONS: overlay 002; cursor de MODS en `0x80191EBD`, manejador de abajo `0x80097a18`, límite parcheado 2→3 por el mod de menú. Entrada de P1 por teclado/mando aún sin verificar en ese menú.
- Claves existentes en `installer/settings.toml`: `start_offset_ms` global + 16 BAG2 + `bag1_heat/strike/frida/gaso`.

## 3. Decisiones del owner (2026-12-06)

- VOLUME: solo vista previa, NO persistido ni aplicado al juego.
- `start_offset_ms` global: no se muestra por ahora (integración futura, la decide el owner).
- PROBAR: rival dificultad normal, vuelve a SOUNDTRACKS.
- Velocidad SYNC: aprobada (10 ms por pulsación; tras 2 s, 100 ms por frame).
- Textos en inglés: `SOUNDTRACKS`, `VOLUME`, `PLAY`/`STOP`, `SYNC`, `TEST PLAY`.
- Rango: ±5000 también en el archivo. Al arrancar, un valor fuera de rango se satura a ±5000 y se corrige en `settings.toml` (juego y archivo siempre iguales). Actualizar comentario de `[song_sync]` del instalador a -5000..5000.

Estado: APROBADO por el owner (2026-12-06). Siguiente: Fase 0 (Ghidra).

### Propuestas originales

1. **Rango**: el archivo admite ±10000 y la UI ±5000. Propuesta: la UI limita a ±5000; si el archivo trae un valor fuera, se muestra saturado en ±5000 pero NO se reescribe hasta que el usuario lo toque.
2. **VOLUME**: ¿volumen solo de la vista previa, o volumen de música global del juego (persistido en settings.toml)? Propuesta: global de música, clave nueva `[song_sync] music_volume` (0..100) aplicada también en partida.
3. **`start_offset_ms` global**: ¿se muestra en la pantalla? Propuesta: no; la UI edita solo la clave por canción y muestra el efectivo (global + canción) en pequeño si global ≠ 0.
4. **PROBAR**: dificultad del rival (propuesta: normal), rival aleatorio entre BAG2 nativos (incluir importados BAG1 solo si su escenario lo es), y ¿volver a SOUNDTRACKS o al menú principal? Propuesta: volver a SOUNDTRACKS.
5. **Velocidad SYNC**: propuesta 10 ms por pulsación / repetición lenta de 10 ms cada 4 frames durante 2 s, luego 100 ms por frame. (~2 s para cruzar 0→5000 en modo rápido.)
6. Nombre exacto en el menú: `SOUNDTRACKS` (tal cual) y texto `PLAY`/`STOP`/`PROBAR` (¿o `TEST`?) — la fuente del juego quizá no tenga todos los glifos.

## 4. Fases

### Fase 0 – Investigación Ghidra (sin autorización; obligatoria)
- `get_program_info`; confirmar overlay 002 cargado.
- Mapear en overlay 002: tabla de entradas de OPTIONS, dibujado de texto/sprites, cómo el mod MODS añadió su entrada (reutilizar ese mecanismo, no duplicarlo).
- Localizar: carga de miniaturas de escenario (pantalla de selección de escenario VS / Dance View) → TIM/VRAM y coordenadas; función que inicia XA de baile (far seek) y la de parada; control de volumen CD/SPU (`SpuSetCommonCDVolume` o equivalente); flujo de inicio de VS (selección personaje/escenario, flag CPU por jugador, demo/autoplay).
- Confirmar si existe flag de autoplay por jugador (demo usa ambos en CPU). Si no existe para uno solo, documentar hook necesario.
- Salida: `notes/soundtracks-screen.md` con direcciones, palabras originales y hashes de módulo. Registrar uso en `notes/tool-evidence/`.

### Fase 1 – API host song_sync mutable + persistencia (framework, `patches/`)
- En `cdrom.c`: tabla de offsets en memoria cargada al arranque (ya existe) → hacerla modificable vía API exportada a mods: `song_sync_get(name)`, `song_sync_set(name, ms)`.
- `song_sync_set` actualiza memoria al instante y persiste en `settings.toml`:
  - Edición de línea in-place (`clave = valor`) dentro de `[song_sync]`, preservando comentarios/orden; si la clave no existe, se añade al final de la sección.
  - Escritura atómica (temp + rename), con debounce ~300 ms tras el último cambio (y flush al salir de la pantalla/juego) para no escribir 60 veces por segundo al mantener pulsado.
  - Sin vigilancia del archivo: solo se lee al arranque (requisito 7).
- Forzar override para "canción de vista previa": `song_sync_preview(name)` hace que el próximo far seek se trate como baile con ese nombre (resuelve `b1n_in_dance()==NULL` en menú).
- Respetar la configuración central (`docs/data-dictionary.md`): registrar claves nuevas (`music_volume` si se aprueba).
- Tests host: parseo/escritura conservando comentarios, valor fuera de rango, clave ausente, archivo de solo lectura (fallo registrado, juego sigue), round-trip escribir→leer.

### Fase 2 – Reproducción de vista previa
- Desde el mod: iniciar la XA de la canción seleccionada usando la misma ruta de far seek del juego (para que offset positivo/negativo se aplique igual que en partida). BAG1: ruta FLAC del mod bag1-content con el mismo offset.
- PLAY/STOP: estado derivado de la reproducción real (si termina sola, el texto vuelve a PLAY).
- La música de menú (columbo/sushi_boy) se pausa al entrar y se restaura al salir; ojo: esas claves también son canciones de baile — la vista previa no debe afectar la música de menú.
- VOLUME: volumen CD/XA (y FLAC) en vivo.
- Test: logs `song=<name> audio_offset_ms=<v>` por PLAY; rms del inicio (`_work/sync/xcorr.py`, `endrms.py`) para +2000/−2000/0.

### Fase 3 – UI nativa en OPTIONS (mod `mods-src/`)
- Añadir entrada SOUNDTRACKS reutilizando el parche de límite de cursor del mod MODS (límite 3→4), con guardas de palabras originales y restauración.
- Pantalla: miniatura (TIM de escenario ya en disco o subido a VRAM libre), nombre, flechas, 4 filas con foco (Arriba/Abajo), Izq/Der por fila, Círculo/Cruz según convención del juego, Triángulo/atrás sale (STOP + flush de settings).
- Lista de canciones generada desde la misma tabla de nombres que `b1n_song` (una sola fuente; nada duplicado a mano).
- Aceleración SYNC según decisión 5; clamp ±5000; mostrar `+2000 ms`.
- Verificar entrada P1 por teclado y mando (pendiente histórico del menú MODS).

### Fase 4 – PROBAR
- Configurar VS: P1 humano, P2 CPU/autoplay, rival aleatorio, escenario = canción seleccionada; saltar selección y entrar directo a la partida; al terminar volver a SOUNDTRACKS.
- El offset ya está en memoria (Fase 1), sin reinicio.
- Cubrir BAG1 (escenario `bag1_*`) y BAG2.

### Fase 5 – Verificación y cierre
- Build WSL/llvm-mingw (2 jobs); deploy a `BAG2JP-exp-8mb` con copia de seguridad del exe y de `settings.toml`.
- Tomas grabadas (cada una una vez por entrada sin cambios):
  1. navegación ◀ ▶ todas las canciones + miniaturas;
  2. PLAY/STOP/conmutación de texto + volumen;
  3. SYNC lento→rápido (2 s) y clamp ±5000; `settings.toml` actualizado (diff);
  4. PLAY con +2000 y −2000 (rms/xcorr);
  5. reinicio del juego → valores leídos del archivo; edición externa durante ejecución no aplica hasta reiniciar;
  6. PROBAR BAG2 y BAG1, partida completa, vuelta a SOUNDTRACKS, P2 en autoplay y P1 sin autoplay;
  7. regresión: OPTIONS/MODS, partida VS normal con offset, 8 MB activo.
- Revisión fría (goldfish) obligatoria: `mods-src/**`, `patches/**`.
- Actualizar `notes/song-start-sync.md` y `notes/soundtracks-screen.md`; checkpoint Git local; `active_task.next_action`.
- Instalador: el comentario de `[song_sync]` y claves nuevas en `installer/settings.toml`; reinstalación conserva el archivo del usuario.

## 5. Riesgos
- Fuente del juego sin glifos para `SOUNDTRACKS`/`PROBAR`/números con signo → usar sprites propios.
- VRAM/RAM del overlay 002 limitada → usar zona expandida 8 MB (ya obligatoria).
- Offset negativo grande en PROBAR acaba la música ~N s antes del final del baile (conocido y esperado).
- Autoplay de un solo jugador puede no existir de forma nativa → hook nuevo (decisión de alcance si es invasivo).
- Escrituras concurrentes al archivo (HUD configurador `BAG2JP_Config.exe` abierto a la vez): el juego escribe solo su clave en línea; documentar que el HUD no debe estar guardando simultáneamente.
