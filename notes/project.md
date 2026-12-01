---
id: project-builds-folder
title: "Proyecto: entorno y build vigentes"
tags: ["project", "build", "saves"]
summary: "Comandos del helper verificados y límites del staging; historial de releases separado."
related: ["AGENTS.md", "docs/paths.md", "notes/character-alternate-entries.md"]
created: "2026-10-26"
updated: "2026-11-02"
edited: "2026-11-02"
doc_kind: reference
---

# Build y conservación

Fuente: `tools/workflow/bag2_workflow.py`, contrastada con preflight durante
la auditoría. Rutas efectivas en [paths](../docs/paths.md), políticas en AGENTS.

```powershell
$PY='D:/Dev/Tools/ghidra-mcp-python/python.exe'
& $PY tools/workflow/bag2_workflow.py preflight --tag <task>
& $PY tools/workflow/bag2_workflow.py build --tag <task>
```

Build usa WSL Ubuntu y el script local llvm-mingw fijado con dos jobs. Conservar
el proceso y leer el resultado, no iniciar builds paralelos para compensar una
espera. Logs/métricas quedan en `_work/workflow/`.

El helper compara fuentes, recursos, pins y exe desplegado; **no sincroniza**.
Antes de compilar usar el staging explícito de
[integración](character-alternate-entries.md). No copiar drift ajeno.
Un test solo se acredita con su resultado y alcance: build verde ≠ gameplay.

Saves/config son del usuario. No usar plantillas como estado vivo ni modificar
la instalación estable. Runner externo: `D:/Dev/Tools/winshot/bag2_run.ps1`;
reporter: `tools/test/bag2_report.py`. Para la navegación soportada usar el
harness con [gates observados](character-import-testing.md).

## Beta 0.1.1 — paquete local verificado, 2026-12-01

- El owner autorizó commit local e instalador tras comprobar Gas-O/Bi-O como Frida/Comet. Ambas parejas pasan escenario, lados invertidos y retorno; evidencia y límites en [plan Frida](../plans/pending/frida-import-plan.md#identidad-hd-forzada-por-lado--2026-12-01-ui-verificada). No equivale a aceptación global P5 ni a prueba nueva de canción completa/online.
- Se congela la instalación experimental realmente probada, no el payload divergente del build: exe `094D936385CEE09492921EBA3464ADB456659B8C8E6FBD7E6E8B4ED8B217400A`; payload BAG1 `cf748373d26c8579df45e918e76bed79a9a2b965d6e0aa53d44e305616069f64`, coherente con su manifest. Freeze: `D:/Games/Bust A Groove 2 (Japan)/installers-tester/beta-0.1.1/freeze.json`, 455 archivos / 1,407,907,863 bytes / 20 paquetes.
- Staging limpio: dos memory cards, `card1.mcd` desbloqueada (131072 bytes, SHA256 `2e30f005fa804ba2855f7b04ee36084a609a757bc55edbe775ca559abfcd319f`); sin logs, volcados ni tarjetas de pruebas. Rutas de disco relativas y recursos Frida incluidos; autoplay desactivado y sus tres opciones falsas; prioridad MQTT `34.26.30.28:1883`. Conserva el conjunto probado, sin cambiar archivos del experimental ni del estable.
- Instalador fuente `installer/bag2jp_release.nsi`, copia compartida `installer/release_payload.nsh`, compilador Windows NSIS **3.13**. Nombre acordado `BAG2-BETA_Installer_0.1.1.exe`. Las actualizaciones no sobrescriben cards/configs; una configuración existente también evita autotune aunque no tenga marcador. Regresión aislada: 9 archivos iniciales correctos, 8 existentes preservados, exe actualizado; RED→GREEN del guard de autotune. Evidencia `_work/release-audit/beta-0.1.1/{autotune-red.log,nsis-payload-test.json}`. No se ejecutaron accesos directos, registro ni el juego en esa prueba.
- Entrega local: `D:/Games/Bust A Groove 2 (Japan)/installers-tester/beta-0.1.1/verified/BAG2-BETA_Installer_0.1.1.exe`, 954,479,009 bytes, SHA256 `1ffa1ef9a44b58d14b2e41cb35149f0a113053602b2775a4c1daaf1e73f34ac7`. Compilación final 56.746 s; extracción/comparación 10.228 s: los 455 archivos coinciden con el freeze, sin faltantes ni discrepancias; ProductVersion/FileVersion `0.1.1`. Reportes `_work/release-audit/beta-0.1.1/{installer-final-build.json,installer-verification.json}`.
- Límite: se extrajo el instalador real y se probó por separado su macro de copia/actualización; no se ejecutó su interfaz completa, registro ni accesos directos. No es una validación nueva de partida completa/online. El primer candidato sin guard de autotune queda retenido y no es la entrega. No se publicó ni se modificó la instalación estable.

## Snapshot

`BAG2JP-project-snapshot.tar.gz` se conserva fuera de Git y se obtiene del árbol
de build sin directorios de compilación. Incluir docs/herramientas canónicas
actualizadas; verificar hashes internos antes de reemplazar el snapshot y
conservar el anterior. El snapshot no garantiza todos los assets/evidencias de
`_work/`: comprobarlos por separado. No extraerlo sobre un árbol con cambios.

[Historial anterior](archive/project-before-audit.md): versiones, paths VM y
configuraciones de octubre no describen automáticamente la instalación actual.
