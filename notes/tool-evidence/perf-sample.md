# perf_sample.py — historial

## 20261202-perf-sample-001 — 2026-12-02 — primer uso
- Tipo: primer uso. Comando: `py -3.13 tools/test/perf_sample.py --name <n> --seconds 150 --out _work/perf-compare/<n>`.
- Mide CPU por proceso y top-3 hilos (psutil), working set y GPU 3D (typeperf).
- Resultado: 4 corridas válidas (DuckStation default/igualada, port default/igualado); ver `_work/perf-compare/report.md`.
- Límites: sin test host aún; sin PresentMon; CPU de sistema 17-26 % por otros programas.
- Siguiente paso: añadir test host antes de commitear la herramienta.
