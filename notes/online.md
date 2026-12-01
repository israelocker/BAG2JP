---
id: online-play-netsync
title: "Online: implementación y límites de evidencia"
tags: ["online", "netsync", "reference"]
summary: "Distingue código netsync, pruebas locales históricas y aceptación real entre máquinas todavía no acreditada."
related: ["notes/character-import-testing.md", "notes/project.md"]
created: "2026-10-29"
updated: "2026-11-15"
edited: "2026-11-15"
doc_kind: reference
---

# No equiparar versus local y online

Fuente propia: `mods-src/bag2jp.feature.netsync/src/bag2jp_netsync.c` y manifest
del paquete. Revisar código/pins del framework para mensajes/transporte: una
lista de servidores en una nota no demuestra disponibilidad ni seguridad actual.

Hay dos vías distintas: netplay del framework y sincronización de resultados
de pasos del título. No aplicar opciones/limitaciones de una a la otra.
Cambios de assets o timing requieren revisar identidad de contenido de ambos peers.
Dos selecciones que coinciden visualmente no prueban sincronización musical.
Inventariar qué cubre realmente la identidad/fingerprint de la implementación
activa y qué queda fuera: runtime, mods/opciones, payload/índice, región y timing
pertinentes. Un campo igual entre peers no prueba igualdad de inputs excluidos de
ese campo. Contrastar código/bytes antes de prescribir otro formato o afirmar un
bug; esta regla no cambia protocolo ni autoriza conexión o prueba online.

El [registro histórico](archive/online-before-audit.md) documenta experimentos de
dos procesos en una máquina (LAN, relay, direct IP), barreras, focus pause y audio.
No se revalidaron redes ni brokers durante la auditoría. Las pruebas entre dos
PC reales/redes distintas y rematch/resultados no quedan acreditadas por ese registro.
No presentar `test local` como Internet/NAT aceptado ni habilitar conexiones por
seguir un ejemplo histórico.

Para aceptar un cambio online: identidad igual, inputs de ambos peers,
avance/barriers, desconexión/focus, final/retorno, ajustes preservados y evidencia
de ambos extremos. Latencia subjetiva necesita escucha; `buffer_ms` no es medida
de latencia total ni un valor obligatorio para todos los equipos.
# Development configuration audit — 2026-11-29

Owner requested disabling experimental test mods and explaining server/path drift.
Evidence and original config backups: `_work/release-audit/dev-config-backup-20261129/`.

- Nine installed `bag2jp.test.*` manifests were already effectively disabled
  (Heat stage explicitly off, eight other manifests default off). Previous chat
  assertion that all nine were active was incorrect. All nine now have explicit
  `enabled = false` entries in exp-8mb `mods/state.toml`. Autoplay and anim-trace
  were enabled; both disabled, including autoplay's three activation values.
  Parsed TOML verification confirms other feature values/package selection unchanged.
- Installed server file had bare host:port lines, timestamp 2026-11-24 22:21:28.
  Current `bag2jp_lobby_client.c:463-490` requires `mqtt ` but falls back to three
  public brokers when none parse. `bag2jp_netsync.c:256-263` requires typed mqtt/stun
  lines. Thus claiming all online functionality broken was not justified.
  Restored mqtt prefixes, preserved four hosts and their order, added the two STUN
  entries from canonical source. Static verification: four MQTT/two STUN; no live
  connectivity or deployed-executable parser acceptance claimed. Tracked source
  at commit 89e5a7f already used typed lines; exact author/process that overwrote
  the untracked installed file is unknown, not established by its timestamp.
- exp-8mb settings.toml [disc].path and disc.cfg refer to the owner's local ISO.
  This is an intentional-use local path, not a portable release dependency.
  game.toml contains an obsolete /sessions/.../mnt VM path; settings.toml documents
  that it overrides game.toml. These paths were not modified by this audit.
  Their originating edit was not established; a portable installer must use its
  packaged relative disc path, not copy this local configuration blindly.
- No game session, save, payload or executable was changed. Changes take effect
  on next launch. No new game validation or recording was performed.
- Ghidra MCP confirmed SLPM_862.19 JP executable SHA256 ea5a1668...; bounded
  list_functions(filter=pad,limit=5) read confirmed PAD symbols. No PSX patch is
  involved in this host-config task. Goldfish executable/policy trigger not
  applicable to the installed state/server text changes and this note.
- This bounded owner request is complete. Installer release4 remains an
  unaccepted candidate: coherent latest-dev packaging and recorded validation
  remain pending; release2 rollback was only a diagnostic trial, not acceptance.
