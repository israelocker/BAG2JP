# Goldfish tool evidence

## 20261201-goldfish-forced-hd-001
- Propósito/entradas: revisión fría de identidad HD forzada por lado, spec `_work/goldfish/spec-frida-forced-portrait.md`, parche `patches/psxrecomp-hd-identity-override.patch` y selector; exe JP final `094D936385CEE09492921EBA3464ADB456659B8C8E6FBD7E6E8B4ED8B217400A`.
- Dos asientos `claude-agent/sonnet`, sesiones `ses_dd0df5fe9ffeNzM8E6UyEhEMK1` y `ses_dd0df5fe3ffemE93SbOIxvh2wN`: ambos fallaron por cuota de cinco horas (reset comunicado 2026-12-01T05:40Z), cero revisiones utilizables. No se reintentaron sin cambiar entradas. Dictamen íntegro `_work/goldfish/frida-forced-portrait-verdict.json`.
- Fallback declarado: auto-revisión del lead, sin defecto concreto detectado; no aprobación independiente. Se contrastaron guardas por fuente/localización, caché normal inmutable, identidad estable y lifecycle. Deduplicación/ambigüedad sin aserción específica de fixture. Verificación independiente de código/revisor no disponible; pruebas reales del matcher, 26 regresiones y ambas parejas UI grabadas/revisadas sí están registradas en el plan Frida.
- Resultado: revisión independiente bloqueada por cuota; tiempo total y ahorro manual desconocidos. Conservar este límite al entregar, no convertir la validación UI en aprobación Goldfish.
- Veredicto de revisor: no es aprobación del propietario ni permiso de despliegue.
