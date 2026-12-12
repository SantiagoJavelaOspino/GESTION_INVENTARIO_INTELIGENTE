# Evidencia NFR-01 — Carga Locust (2026-12-12)

| Campo | Valor |
|---|---|
| Estado NFR-01 | **`PASS`** (checkout p95 **87 ms** frente a umbral < 300 ms; fallos checkout: 0) |
| Fecha / ventana | 2026-12-12 08:40:06 → 08:43:07 (hora local) |
| Commit | `a88ab5f` |
| Host | `http://127.0.0.1:8000` (uvicorn, 1 proceso, local) |
| Base de datos | PostgreSQL 16 local de prueba (`gin_s4_6_locust_test`), migrada con `alembic upgrade head` |
| Carga | 50 usuarios, spawn 10/s, duración 3m, pausa 1–3 s por usuario |
| Peticiones totales / fallos | 4456 / 0 |
| Smoke previo | registro → producto (stock 25) → venta de 4 → stock 21, total 18000: OK |
| Herramientas | Python 3.12.13; locust 2.24.1 from C:\Users\merid\Documents\GESTION_INVENTARIO_INTELIGENTE\.venv\Lib\site-packages\locust (python 3.12.13) |
| Datos | sintéticos (`@stress-tienda.com`), una tienda por usuario virtual |

| Endpoint | Peticiones | Fallos | p50 ms | p95 ms | p99 ms | Máx ms | req/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| `POST /api/v1/auth/registro-completo` | 50 | 0 | 980 | 1800 | 1900 | 1946 | 0.28 |
| `GET /api/v1/dashboard/[empresa_id]` | 1049 | 0 | 31 | 57 | 450 | 1388 | 5.84 |
| `GET /api/v1/productos` | 1428 | 0 | 17 | 34 | 140 | 1850 | 7.96 |
| `POST /api/v1/productos` | 150 | 0 | 550 | 1400 | 1800 | 2562 | 0.84 |
| `GET /api/v1/reportes/financieros/[empresa_id]` | 701 | 0 | 22 | 45 | 300 | 839 | 3.91 |
| `POST /api/v1/ventas/[empresa_id]` | 1078 | 0 | 36 | 87 | 540 | 2002 | 6.01 |
| `Aggregated` | 4456 | 0 | 28 | 290 | 1100 | 2562 | 24.83 |

Artefactos: [`2026-12-12-locust/locust_stats.csv`](./2026-12-12-locust/locust_stats.csv),
[`locust_stats_history.csv`](./2026-12-12-locust/locust_stats_history.csv),
[`locust_failures.csv`](./2026-12-12-locust/locust_failures.csv),
[`locust-report.html`](./2026-12-12-locust/locust-report.html).

Reproducir: `.\scripts\run_s4_6_locust.ps1 -DatabaseUrl <postgres local de prueba> -Users 50 -SpawnRate 10 -RunTime 3m`.
Limitación: medición en una sola máquina de desarrollo (cliente y servidor comparten CPU); no
representa la latencia de red ni el hardware de producción.
