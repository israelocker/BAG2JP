---
id: tool-evidence-funcmatch
title: "Evidencias: funcmatch.py"
tags: ["tools", "evidence"]
summary: "Historial del matcher experimental de ejecutables principales; eficacia pendiente."
related: ["notes/assets.md", "notes/character-pipeline.md"]
created: "2026-11-06"
updated: "2026-11-10"
doc_kind: evidence
---

# funcmatch.py — historial

## 20261128-frida-phase5-sdk-followup — comparación completa

Reutilizados los inputs JP/BAG2 y hashes del ensayo anterior, sin repetir el
matcher. Capstone 5.0.7, decodificación palabra por palabra para no truncar
en GTE: inspeccionadas Euler `8001B84C→8001F004`, atan2
`800484BC→80046334` y normalización `8004662C→800434D4`, incluidos retornos,
delays y accesos a tablas. Comparaciones deterministas con Python 3.13:
tablas trigonométricas 10.240 bytes, atan2 1.025 halfwords y normalización
192 halfwords idénticas (`True` en las tres). Comandos, desensamblados y
criterios en `_work/frida/phase5/sdk-contract.md`, `sdk-compare.txt` y
`normal-tail.txt`. Resultado: candidatos respaldados por revisión estática
para integrar el perfil; no prueba ejecutada de extremos ni aceptación en
juego. Diferencias de registros/scheduling documentadas, sonido/sprites y
estructuras siguen sin resolver. Tiempo/retrabajo y ahorro no medidos.

## 20261128-frida-phase5-sqrt-followup — validación independiente del candidato

Complementa `20261128-frida-phase5-jp-main`, sin repetir el matcher. Python3.13/Capstone5.0.7, mismos JP/BAG2 y hashes de esa entrada: desensambladas completas JP `800464FC..8004657C` y BAG2 `800433A4..80043424`; algoritmos, ramas relativas y retornos coinciden. Diferencias: registro temporal para constante -2 y LUT reubicada. Comparación exacta de 384 bytes (192 halfwords) JP `80057BE0` frente a BAG2 `80058130`: True. Se confirma equivalencia SquareRoot0 más allá del prefijo de 24 bytes; no demuestra todavía aceptación del escenario. Tiempo/ahorro desconocidos; siguiente: resolver otras dependencias JP antes de generar perfil.

## 20261128-frida-phase5-jp-main — candidatos, no autoridad
- Propósito: contrastar ocho destinos JAL del overlay JP de Frida contra BAG2 JP, sin confundir direcciones USA/JP.
- Consulta: `py -3.13 -c` importó `funcmatch`, sustituyó en memoria `W1=words(SLPS_012.32[0x800:])` y llamó `find` para 8004704C/70DC/707C/4C758/48D3C/464FC/474CC/32064. No se modificó el script ni sus inputs registrados.
- Inputs: JP SLPS_012.32 SHA256 `9676a28c589e20829e5b43874c8534e49393337f4f5238610598b14257a778ff`, cabecera PS-X EXE/load80010000; BAG2 slpm.bin `143b4bf866bf6e47876f54c9667aa476e178b3aaa1ecf4d8a9f022c7583cc00b`; input BAG1 registrado USA scus.bin `46cf25699eccd91057c61fe3c68ccd708e2c2c6ea348593e6c7b3ce3171b61c9` no utilizado para estos offsets JP.
- Resultado: candidatos únicos 8004704C→800442A4 (12 palabras), 800470DC→80044334 (8), 8004707C→800442D4 (12), 800474CC→80044A04 (11). 80048D3C: múltiples coincidencias de cinco palabras, ambiguo. 8004C758/800464FC/80032064: sin coincidencia; no implica ausencia de equivalente.
- Validación independiente: cabecera/base/hashes comprobados; pendientes instrucciones, callers y función en Ghidra para cada candidato. No se incorporan a un perfil todavía.
- Dictamen: parcial, experimental; tiempo/ahorro/retrabajo no medidos. Siguiente: confirmar candidatos y resolver los ambiguos sin relajar el porter.
- Contraste MCP posterior: `decompile_function_by_address` identificó BAG2 SetRotMatrix800442A4, SetTransMatrix80044334, SetLightMatrix800442D4 y RotTransPers80044A04, coherentes con las operaciones GTE esperadas. La consulta inicial por nombre inferido FUN_800442a4 falló FUNCTION_NOT_FOUND; se corrigió usando dirección. Falta contraste de callers JP/funciones restantes antes de aceptar el contrato completo.
- Desambiguación independiente sin máscara: secuencia exacta de 20 bytes JP80048D3C coincide únicamente con BAG2 80049824 (Ghidra confirma setPolyFT4: bytes3=9/7=2C). Stub BIOS JP8004C758 de12 bytes coincide únicamente con BAG2 rand80049F24 (MCP confirma llamada vectorA0). El matcher con máscara confundía variantes setPoly y su corte por jr ra no trata stubs jr t2; límites observados, no corregidos fuera de alcance. JP800464FC empieza cálculo GTE leading-zero/tabla, no el símbolo `_patch_gte` que indicaba el informe previo errado.

Aplicar [criterios y plantilla](../assets.md#clasificación-y-medición-obligatorias).

## 20261106-funcmatch-001 — antecedente de inspección, no ejecución
- Tipo: inspección histórica del script, transcrita el 2026-11-06.
- Fuente: `tools/bag1import/funcmatch.py`; no se fijó hash en este antecedente,
  por lo que no certifica una revisión futura ni resultados anteriores.
- Entradas/comando: ninguno. No se buscaban equivalentes de funciones en la
  auditoría documental; no corresponde ejecutar el matcher para llenar un log.
- Observado: utiliza rutas fijas y base `0x80010000`, enmascara instrucciones
  y presenta hasta cinco coincidencias. No es matcher genérico de overlays.
- Evidencia: sección Function matching aid en AGENTS y receta en
  `notes/character-pipeline.md`. No hay conjunto de aciertos/falsos positivos.
- Dictamen: **no ejecutado**; eficacia práctica desconocida, requiere validación
  profunda. Inspección de código no es evidencia de buen matching.
- Medición: tiempos y ahorro no medidos.
- Siguiente: cuando se busque un equivalente, registrar hashes de script/binarios,
  ejecutar desde la raíz verificada y contrastar candidatos/callers/rol en Ghidra.

## 20261110-funcmatch-002 — 2026-11-10 UTC — emisores nativos para el defecto GAS
- Tipo: uso real acotado; matcher experimental sin modificar, SHA-256
  `f296ea81ad74cf3d38aa61cf18ed24db7f986d57ef098e8e839231b06a914a2e`.
- Comando: `py -3.13 _work/gaso/compare_sign_emitters.py`, desde la raíz canónica.
  El wrapper verifica cabeceras PS-X EXE, carga `0x80010000`, payload desde
  `0x800` y correspondencia de ambos ficheros hard-coded antes de usar `find`.
- Entradas: BAG1 USA `_work/bag1/scus.bin`, 333824 bytes, SHA-256
  `46cf25699eccd91057c61fe3c68ccd708e2c2c6ea348593e6c7b3ce3171b61c9`;
  BAG2 JP `_work/mainexe/slpm.bin`, 315392 bytes, SHA-256
  `143b4bf866bf6e47876f54c9667aa476e178b3aaa1ecf4d8a9f022c7583cc00b`.
  No overlays. Regiones contrastadas con SCUS_942.63 / SLPM_862.19.
- Resultado: candidatos únicos BAG1→BAG2 `8002E74C→80027FC8` (56 palabras),
  `8002EECC→80028748` (63), `8002F360→80028BDC` (55); los tres tramos son además
  idénticos byte a byte. Evidencia `_work/gaso/sign-emitter-comparison.json`, SHA-256
  `3c234e3b4a1e17f26fdbd2a7dba5ccbea4631a3e61742991405cabe79f9bb379`.
- Contraste: MCP leyó los tramos BAG2 (ghidra-043); instrucciones/rol de emisor y
  layout FT4 concuerdan con paquetes del snapshot. Callers y ejecución exacta de
  ambos juegos **no** confirmados; no se cargó BAG1 en Ghidra ni se parcheó código.
- Dictamen: **útil** para reducir esta comparación a tres candidatos; **inconcluso**
  como validación general del matcher o causa de A. Identidad de estos tramos no
  implica identidad de todo el renderer/estado de cámara. Ahorro, ejecución y
  revisión/retrabajo no medidos. Siguiente: conservar candidatos, no repetir sin
  cambios de inputs; completar evidencia del frame con oclusión antes de un parche.

## 2026-11-11 — native-timing-contract: puente JP→US para reloj
- `py -3.13 _work/gaso/match_native_clock.py`, usa sin modificar tools/bag1import/funcmatch.py SHAf296ea81ad74cf3d38aa61cf18ed24db7f986d57ef098e8e839231b06a914a2e. Verifica hardcoded scus.bin/slpm.bin contra payload PS-X EXE/base80010000 antes de buscar. US46cf25699eccd91057c61fe3c68ccd708e2c2c6ea348593e6c7b3ce3171b61c9; BAG2raw143b4bf866bf6e47876f54c9667aa476e178b3aaa1ecf4d8a9f022c7583cc00b; JP9676a28c589e20829e5b43874c8534e49393337f4f5238610598b14257a778ff.
- NativeJP8001f32c→US usa body/mask; cero candidatos US, no se ejecutó find US→BAG2. body alcanzó tope200words y ends_at_jr_ra=false. `_work/gaso/native-clock-match.json`,0.069s; preparación/revisión manual desconocida, ahorro no medido.
- Resultado Inconcluso; ningún candidato para confirmar en MCP; cero no prueba inexistencia ni eficacia general. Se siguió el índice BAG2 ya conocido, no matches inventados ni escaneo de overlays con funcmatch. Siguiente: reutilizar este resultado mientras inputs no cambien; contrastar datos/consumidor005 en Ghidra.


## 2026-11-28 — Gas-O smoke: búsqueda de equivalente BAG2 para `0x800330dc`
- Propósito: comprobar si `tools/bag1import/funcmatch.py` encontraba el equivalente en `SLPM_862.19` del dibujante de billboards `0x800330dc` de BAG1 (`_work/bag1/scus.bin` → `_work/mainexe/slpm.bin`).
- Comando: `py -3.13 tools/bag1import/funcmatch.py 0x800330dc`.
- Evidencia: devolvió `NO MATCH`. Posteriormente, inspección directa en Ghidra MCP (`SLPM_862.19`) localizó el equivalente exacto en `FUN_8002f0a4` (mismos 13 parámetros y fórmulas con adición de escalado por `DAT_8006d98c`).
- Validación independiente: `decompile_function_by_address(0x8002f0a4)` en Ghidra confirmó que la función sí existe pero diverge en instrucciones por la división extra `iVar6 = (otz * 0x18000) / DAT_8006d98c`, explicando el falso negativo de `funcmatch.py`.
- Resultado: **inconcluso / falso negativo** (no halló un equivalente existente; no ahorró búsqueda manual). Tiempo no medido. Siguiente: seguir confirmando siempre en Ghidra MCP.
