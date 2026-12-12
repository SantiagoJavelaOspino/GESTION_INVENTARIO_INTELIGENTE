# Sprint 4 cerrado — Rutas por fachadas, observabilidad y cierre de sustentación

**Fecha de cierre:** 2026-12-12
**Estado:** cerrado. MVP con evidencia reproducible; Gate 4 queda `PARTIAL` (NFR-06 `FAIL`, despliegue diferido).

## Alcance completado

| Hito | Resultado | Evidencia |
|---|---|---|
| S4-1 / S4-2 / S4-3 (A, B, C) | Todos los routers consumen módulos solo vía fachadas públicas | Commits `533122f`, `76c8f1d`, `5ef924f`, `3aeef2e`, `7e160f6` |
| S4-4 | Contrato `import-linter` que prohíbe `app.routers → app.services/internal` | `1cca361`; `lint-imports` 8/8 |
| S4-5 | Métricas Prometheus, probes `/health/live` y `/health/ready`, `package` Docker y deploy solo por tag | `20360ed`; CI Run `#46940115549` |
| S4-6 T1 | Comparador OpenAPI; YAML ampliado (24 rutas, forma de `GET /productos`); diff vacío | `a88ab5f`; `docs/audits/evidence/2026-12-12-openapi-diff.json` |
| S4-6 T2 | Locust alineado a `/api/v1`; NFR-01 `PASS` (checkout p95 87 ms, 0 fallos) | `0d41fa2`; `docs/audits/evidence/2026-12-12-locust-results.md` |
| S4-6 T3 | Medición real de voz; NFR-06 `FAIL` (p95 88.4 s, proveedor) | `86a53d9`; `docs/audits/evidence/2026-12-12-stt-latency.md` |
| S4-6 T4 | Recorrido del tendero en 1280 px y 360 px autenticado; corregido `POST /productos/` | `67178c1`; `docs/audits/evidence/2026-12-12-demo-tendero/` |
| S4-6 T5 | Informe HTML, matriz de gobernanza, SDD reconciliado y compuertas finales | `docs/audits/INFORME_CIERRE_MVP_2026-12-02.html` |

## Compuertas finales (local, 2026-12-12)

`ruff check app` OK · `lint-imports` 8 kept / 0 broken · `alembic upgrade → downgrade -1 → upgrade` OK (`015`) ·
`pytest tests/` **186 passed, 0 skipped**, cobertura **84.29 %** · `app/pos_ventas` **97 %** · `docker build` OK ·
frontend build 2395 módulos · voz 4/4 · móvil 360 4/4 · tema 5/5 · recorrido 2/2 · OpenAPI 0 diferencias.

## Pendientes trasladados

- NFR-06: configurar `GROQ_API_KEY` y repetir `scripts/measure_stt_latency.py` (humano).
- S46-05: ejecutar llamadas al proveedor de voz fuera del bucle de eventos (`run_in_threadpool` + timeout).
- S46-06: ampliar frases de conteo del atajo determinista.
- Despliegue Render/Vercel, NFR-04 y NFR-08 (humano).
- Certificar estos commits en GitHub Actions tras el `push`.

## Plan original archivado (copia literal desde `PLAN_ACTIVO.md`)

> ### Sprint 4 — Rutas por fachadas y cierre de sustentación
> - [x] **S4-1 — Migración de routers `auth`, `empresas` y `usuarios` a `AuthTenancyFacade` (completado localmente):**
>   - **Objetivo:** Enrutar los endpoints de identidad/tenancy/RBAC exclusivamente por `AuthTenancyFacade` moviendo lógica interna a `app/auth_tenancy/internal/`.
>   - **Archivo / área afectada:** `app/auth_tenancy/api/contracts.py`, `app/auth_tenancy/api/__init__.py`, `app/auth_tenancy/api/facade.py`, `app/auth_tenancy/internal/service.py`, `app/routers/auth.py`, `app/routers/empresas.py`, `app/routers/usuarios.py`, `tests/module_integration/test_s4_1_auth_tenancy_routers_facade.py`.
>   - **Dependencia:** S3-5.
>   - **Riesgo:** Medio (regresión en registro, login, trial o límite de cajeros).
>   - **Comando exacto de verificación:** `.\.venv\Scripts\pytest.exe tests/test_auth.py tests/test_entitlements_trial.py tests/test_fase2_backend_rbac.py tests/test_owasp_security.py tests/module_integration/test_s4_1_auth_tenancy_routers_facade.py -v && .\.venv\Scripts\pytest.exe tests -q && .\.venv\Scripts\ruff.exe check app && .\.venv\Scripts\lint-imports.exe && .\.venv\Scripts\python.exe -m compileall -q app tests && git diff --check`
>   - **Criterio de salida medible:** 100% de tests pasan y 0 imports de `app.services`, `*.internal` ni queries ORM directas en los 3 routers.
>   - **Evidencia verificada (2026-11-28, local `.venv` Python `3.12.13` + PostgreSQL `gestion_neiva_test`):**
>     - **TDD RED (antes de migrar):** `2 failed, 3 passed` (`RED_EXIT=1`) — fallaron el guard AST de imports en `auth.py`/`empresas.py`/`usuarios.py` y la ausencia de métodos públicos/DTOs en `AuthTenancyFacade`.
>     - **TDD GREEN (nuevas `S4-1`):** `tests/module_integration/test_s4_1_auth_tenancy_routers_facade.py` → **`5 passed`** (`exit 0`, verificando 0 imports de `app.services`, 0 imports `*.internal`, 0 queries ORM directas, DTOs inmutables `AuthTokenDTO`/`CompanyDetailDTO`/`UserAccountDTO`, superadmin `POST /empresas/`, `/registro`, `/token`, `/me`, aislamiento `/empresas/{id}` y límite de 3 cajeros Plan Básico).
>     - **Regresión dirigida:** `test_auth.py` + `test_entitlements_trial.py` + `test_fase2_backend_rbac.py` + `test_owasp_security.py` → **`25 passed`** (`exit 0`).
>     - **Suite completa y cobertura:** `pytest tests -q -rs --cov=app --cov-fail-under=80` → **`124 passed, 0 failed, 0 skipped`** (`110.87s`), cobertura global **`81.76%`** (`>=80%`), `app/pos_ventas/*` **`100%`** (`>=90%`).
>     - **Controles estáticos e higiene:** `ruff check app` (`All checks passed!`), `lint-imports` (`Contracts: 7 kept, 0 broken.`, 84 archivos, 149 dependencias), `compileall` (`exit 0`), `git diff --check` (`exit 0`). `app/dependencies.py` y `app/services/*` permanecieron intactos sin ampliar alcance.
> - [x] **S4-2 — Migración de routers `productos` y `ventas` a `InventarioFacade` y `VentasFacade` (cerrado):**
>   - **Objetivo:** Eliminar bypass hacia `app/services/producto_service.py` y `venta_service.py` y quitar la delegación inversa desde `app/pos_ventas/internal/service.py`.
>   - **Archivo / área afectada:** `app/inventario/api/*`, `app/inventario/internal/service.py`, `app/pos_ventas/api/*`, `app/pos_ventas/internal/service.py`, `app/routers/productos.py`, `app/routers/ventas.py`, `tests/module_integration/test_s4_2_inventory_pos_routers_facade.py`.
>   - **Dependencia:** S4-1.
>   - **Riesgo:** Alto (núcleo transaccional POS y umbral de cobertura `>=90%`).
>   - **Comando exacto de verificación:** `.\.venv\Scripts\pytest.exe tests/module_integration/test_s4_2_inventory_pos_routers_facade.py -v && .\.venv\Scripts\pytest.exe tests -q --cov=app --cov-fail-under=80 && .\.venv\Scripts\coverage.exe report --include="app/pos_ventas/*" --fail-under=90 && .\.venv\Scripts\ruff.exe check app && .\.venv\Scripts\lint-imports.exe && .\.venv\Scripts\python.exe -m compileall -q app tests && git diff --check`
>   - **Criterio de salida medible:** 100% de tests pasan, cobertura global `>= 80%`, `app/pos_ventas >= 90%`, 0 imports de `app.services`/`*.internal` ni queries ORM directas en `productos.py` y `ventas.py`, y 0 delegación inversa desde `pos_ventas/internal`.
>   - **Evidencia verificada (2026-11-28, local `.venv` Python `3.12.13` + PostgreSQL `gestion_neiva_test`):**
>     - **TDD RED (antes de migrar):** `3 failed, 2 passed` (`RED_EXIT=1`) — fallaron el guard AST de `productos.py`/`ventas.py` y delegación inversa en `pos_ventas/internal`, la ausencia de contratos públicos/DTOs en ambas fachadas y la ausencia de `InventarioFacade.reabastecer_producto()`.
>     - **TDD GREEN (`S4-2`):** `tests/module_integration/test_s4_2_inventory_pos_routers_facade.py` → **`5 passed (2.55s)`** (`exit 0`, verificando AST sin `app.services`/`*.internal`/ORM ni delegación inversa, DTOs inmutables `ProductDTO`/`InventoryListDTO`/`SaleDetailDTO`/`SaleRecordDTO`, CRUD + reabastecimiento, checkout con orden determinista y `422` stock insuficiente, snapshots tras renombrar/desactivar y aislamiento multi-tenant).
>     - **Suite completa y cobertura:** `pytest tests -q -rs --cov=app --cov-fail-under=80` → **`129 passed, 0 failed, 0 skipped`** (`96.13s`), cobertura global **`80.94%`** (`>=80%`); `coverage report --include="app/pos_ventas/*" --fail-under=90` → **`97%`** (`119` stmts, `4` miss, `>=90%`).
>     - **Controles estáticos e higiene:** `ruff check app` (`All checks passed!`), `lint-imports` (`Contracts: 7 kept, 0 broken.`, 84 archivos, 150 dependencias), `compileall` (`exit 0`), `git diff --check` (`exit 0`). `app/services/producto_service.py` y `venta_service.py` permanecieron intactos fuera de alcance hasta `S4-3`/`S4-4`.
>     - **Certificación CI (2026-11-30):** [Run `#46487526755`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46487526755) sobre `76c8f1d` concluyó **`success`**. Pasaron ambos jobs: backend (PostgreSQL/Alembic, Ruff, compilación, límites modulares, suite con cobertura, artefacto XML y E2E) y frontend (Voice FSM, build, Playwright móvil 360 px, Lighthouse y artefacto de evidencia). **S4-2 cerrada.**
> - [x] **S4-3 — Migración de routers `soporte`, `superadmin`, `agente`, `dashboard` y `reportes` a sus fachadas (cerrado):**
>   - **Objetivo:** Implementar `ReportesFacade` real (reemplazando stub `_ = VentasFacade`) y enrutar los 5 routers restantes por `SoporteCrmFacade`, `AuthTenancyFacade`, `AgenteIaFacade` y `ReportesFacade`.
>   - **Archivo / área afectada:** `app/soporte_crm/*`, `app/agente_ia/*`, `app/reportes_analytics/*`, `app/routers/soporte.py`, `superadmin.py`, `agente.py`, `dashboard.py`, `reportes.py`.
>   - **Dependencia:** S4-2.
>   - **Riesgo:** Alto (`agente_ia` tiene 280 casos de benchmark y 13+ pruebas adversariales).
>   - **Comando exacto de verificación:** `.\.venv\Scripts\pytest.exe tests/test_soporte_crm.py tests/test_agente_produccion.py tests/test_agente_rbac_reabastecer.py tests/test_business_understanding_benchmark.py -v`
>   - **Criterio de salida medible:** 100% verde; 0 queries SQLAlchemy directas ni imports de `app.services` en `app/routers/`.
>   - [x] **S4-3A — Migración de routers `soporte` y `superadmin` a `SoporteCrmFacade` y `AuthTenancyFacade` (cerrado):**
>     - **Alcance:** `app/soporte_crm/{api,internal}/*`, `app/auth_tenancy/{api,internal}/*`, `app/routers/soporte.py`, `app/routers/superadmin.py`, `tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py` y sincronización de guards `S3-4`/`DAT-03` (`app/soporte_crm/internal/service.py`).
>     - **Evidencia verificada (2026-11-30, local `.venv` Python `3.12.13` + PostgreSQL `gestion_neiva_test`):**
>       - **TDD RED:** `3 failed, 5 passed` (`RED_EXIT=1`) — fallaron AST guard de `soporte.py`/`superadmin.py` y métodos/DTOs ausentes en fachadas.
>       - **TDD GREEN + regresión dirigida:** `test_soporte_crm.py` + `test_fase2_backend_rbac.py` + `test_adversarial_break_system.py` + `test_s4_3a_soporte_superadmin_routers_facade.py` → **`34 passed`** (`8 passed` en `S4-3A`, verificando 0 imports de `app.models`/`app.services`/`*.internal`, 0 llamadas `db.*`, DTOs inmutables, anti-enumeración `404` uniforme, administración superadmin de empresas inactivas y atomicidad `400` en plan inválido).
>       - **Suite completa y cobertura:** `pytest tests -q -rs --cov=app --cov-fail-under=80` → **`137 passed, 0 failed, 0 skipped`** (`137.46s`), cobertura global **`82.27%`** (`>=80%`); `app/pos_ventas/*` **`97%`** (`>=90%`).
>       - **Controles estáticos e higiene:** `ruff check` (`All checks passed!`), `lint-imports` (`Contracts: 7 kept, 0 broken.`, 84 archivos, 153 dependencias), `compileall` (`exit 0`), `git diff --check` (`exit 0`).
>       - **Certificación CI (2026-11-30):** [Run `#46518824589`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46518824589) sobre `5ef924f` concluyó **`completed / success`** en ambos jobs: backend (`job/142201689282`: Ruff, compilación, `import-linter`, migraciones PostgreSQL/Alembic, suite con cobertura, artefacto `coverage.xml` y E2E) y frontend (`job/142201688848`: Voice FSM, build SPA, Playwright móvil 360 px, Lighthouse `>=90` y artefacto de evidencia). **S4-3A cerrada**; quedan pendientes `S4-3B` (`dashboard`/`reportes`) y `S4-3C` (`agente`) para cerrar `S4-3`.
>   - [x] **S4-3B — Migración de routers `dashboard` y `reportes` a `ReportesFacade` real y Excel filtrable por periodo (cerrado):**
>     - **Alcance:** `app/reportes_analytics/{api,internal}/*`, `app/routers/dashboard.py`, `app/routers/reportes.py`, `tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py` y `tests/unit/test_reportes_snapshot_export.py`.
>     - **Evidencia verificada (2026-11-30, local `.venv` Python `3.12.13` + PostgreSQL `gestion_neiva_test`):**
>       - **TDD RED:** `7 failed, 3 passed` (`RED_EXIT=1`) — fallaron AST guard de `dashboard.py`/`reportes.py`, métodos/DTOs ausentes en `ReportesFacade`, filtrado por periodo/medianoche y prueba unitaria de snapshot vía fachada.
>       - **TDD GREEN + regresión dirigida:** `test_store_journey_e2e.py` + `test_fase2_backend_rbac.py` + `test_adversarial_break_system.py` + `test_reportes_snapshot_export.py` + `test_s4_3b_dashboard_reportes_routers_facade.py` → **`29 passed`** (`9 passed` en `S4-3B` + `1 passed` en unitaria de snapshot; verificando 0 imports de `app.models`/`app.services`/`*.internal`/`openpyxl`/utilidades SQLAlchemy, 0 llamadas `db.*`, DTOs congelados, aislamiento `403`, estados vacíos, rangos exactos `[inicio, fin)` en `America/Bogota` para `dia`/`semana`/`mes`/`anio`, frontera medianoche Colombia sin duplicación, `422` en parámetros inválidos, snapshot tras renombrar/desactivar, 0 `.xlsx` en disco y COGS vivo preservado).
>       - **Suite completa y cobertura:** `pytest tests -q -rs --cov=app --cov-fail-under=80` → **`146 passed, 0 failed, 0 skipped`** (`110.13s`), cobertura global **`82.82%`** (`3,946` stmts, `678` miss, `>=80%`); `app/pos_ventas/*` **`97%`** (`119` stmts, `4` miss, `>=90%`); `dashboard.py`/`reportes.py`/`reportes_analytics/api/*` **`100%`**, `reportes_analytics/internal/service.py` **`91%`**.
>       - **Controles estáticos e higiene:** `ruff check app` (`All checks passed!`), `lint-imports` (`Contracts: 7 kept, 0 broken.`, 84 archivos, 153 dependencias), `compileall` (`exit 0`), `git diff --check` (`exit 0`).
>       - **Certificación CI (2026-11-30):** [Run `#46558801102`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46558801102) sobre `3aeef2e` concluyó **`completed / success`**: backend con PostgreSQL/Alembic, Ruff, compilación, límites modulares, suite/cobertura, artefacto XML y E2E; frontend con Voice FSM, build, Playwright móvil 360 px, Lighthouse y evidencia. **S4-3B cerrada**; queda pendiente `S4-3C` (`agente`) para cerrar `S4-3`.
>   - [x] **S4-3C — Migración de router `agente` a `AgenteIaFacade` (cerrado):**
>     - **Alcance:** `app/agente_ia/{api,internal}/*`, `app/routers/agente.py`, `tests/module_integration/test_s4_3c_agente_router_facade.py`, `tests/test_llm_provider_smoke.py` y `tests/module_integration/test_facades_integration.py`.
>     - **Evidencia verificada (2026-11-30, local `.venv` Python `3.12.13` + PostgreSQL `gestion_neiva_test`, sin commit/push):**
>       - **TDD RED:** `.\.venv\Scripts\pytest.exe tests/module_integration/test_s4_3c_agente_router_facade.py -v` → **`6 failed, 4 passed`** (`RED_EXIT=1`) — fallaron AST guard de `agente.py`, ausencia de contratos/errores públicos y `AgenteIaFacade.transcribir_audio`.
>       - **TDD GREEN + regresiones dirigidas:** `test_llm_provider_smoke.py` + `test_agente_produccion.py` + `test_agente_rbac_reabastecer.py` + `test_s4_3c_agente_router_facade.py` → **`37 passed`** (`10 passed` en `S4-3C`, `16.47s`); `test_business_understanding_benchmark.py` + `test_concurrencia_postgres.py` → **`6 passed`** (`7.81s`).
>       - **Suite completa y cobertura:** `.\.venv\Scripts\pytest.exe tests -q -rs --cov=app --cov-fail-under=80` → **`156 passed, 0 failed, 0 skipped`** (`104.11s`), cobertura global **`83.87%`** (`3,987` stmts, `643` miss, `>=80%`); `app/pos_ventas/*` **`97%`** (`119` stmts, `4` miss, `>=90%`); `app/agente_ia/*` y `app/routers/agente.py` **`100%`**.
>       - **Controles estáticos e higiene:** `ruff check app tests/module_integration/test_s4_3c_agente_router_facade.py` (`All checks passed!`), `lint-imports` (`Contracts: 7 kept, 0 broken.`, 84 archivos, 152 dependencias), `compileall` (`exit 0`), `git diff --check` (`exit 0`).
>       - **Certificación CI (2026-11-30):** [Run `#46565958027`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46565958027) sobre `7e160f6` concluyó **`completed / success`**: backend (`job/142364823574`) aprobó Ruff, compilación, `import-linter`, PostgreSQL/Alembic, **`156 passed, 0 failed, 0 skipped`**, cobertura global **`83.80%`**, `app/pos_ventas/*` **`95%`**, artefacto `coverage.xml` (`15447733154`) y E2E; frontend (`job/142364823057`) aprobó Voice FSM, build SPA, Playwright móvil 360 px y Lighthouse. **S4-3C y S4-3 cerrados**; procede `S4-4`.
> - [x] **S4-4 — Blindaje de `.importlinter` y demo deliberada de violación (cerrado):**
>   - **Objetivo:** Prohibir en `.importlinter` que `app.routers` importe `app.*.internal` o `app.services`; probar fallo deliberado, revertir y archivar evidencia.
>   - **Archivo / área afectada:** `.importlinter`, `tests/module_integration/test_s4_4_router_import_boundaries.py`, `PLAN_ACTIVO.md`, `docs/IA_BITACORA.md`.
>   - **Dependencia:** S4-3.
>   - **Riesgo:** Bajo.
>   - **Comando exacto de verificación:** `.\.venv\Scripts\lint-imports.exe`
>   - **Criterio de salida medible:** 0 violaciones en estado final y log guardado de la infracción deliberada bloqueada.
>   - **Evidencia local verificada (2026-11-30, sin commit/push; pendiente certificación CI para cerrar `S4-4`):**
>     - **Contrato añadido en `.importlinter`:** `[importlinter:contract:routers-must-use-public-module-apis]` (`type = forbidden`, `allow_indirect_imports = True`, `source_modules = app.routers`, prohibiendo exactamente los 7 destinos `app.services`, `app.auth_tenancy.internal`, `app.inventario.internal`, `app.pos_ventas.internal`, `app.soporte_crm.internal`, `app.agente_ia.internal`, `app.reportes_analytics.internal`).
>     - **TDD RED (antes de editar `.importlinter`):** `.\.venv\Scripts\pytest.exe tests\module_integration\test_s4_4_router_import_boundaries.py -v` → **`2 failed, 1 warning in 1.23s`** (`RED_EXIT=1`, sección `[importlinter:contract:routers-must-use-public-module-apis]` inexistente).
>     - **TDD GREEN + demo deliberada reversible:** `.\.venv\Scripts\pytest.exe tests\module_integration\test_s4_4_router_import_boundaries.py -v` → **`2 passed, 1 warning in 5.95s`** — inyectó temporalmente `app/routers/_s4_4_deliberate_violation_probe.py` con imports prohibidos desde `app.services` y `app.agente_ia.internal`, verificó `returncode != 0` y contrato marcado `BROKEN` en `lint-imports`, eliminó el archivo en `finally` (`PROBE_EXISTS=False`) y confirmó recuperación a `Contracts: 8 kept, 0 broken.`.
>     - **Controles finales:** `.\.venv\Scripts\lint-imports.exe` (`Analyzed 84 files, 152 dependencies.`, **`Contracts: 8 kept, 0 broken.`**), `.\.venv\Scripts\ruff.exe check app tests\module_integration\test_s4_4_router_import_boundaries.py` (`All checks passed!`), `.\.venv\Scripts\python.exe -m compileall -q app tests` (`exit 0`), `git diff --check` (`exit 0`).
>     - **Certificación CI (2026-11-30):** [Run `#46572242408`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46572242408) sobre `1cca361` concluyó **`completed / success`**: backend (`job/142385953801`) verificó el contrato nuevo (**`8 kept, 0 broken`**), PostgreSQL/Alembic, **`158 passed, 0 failed, 0 skipped`**, cobertura global **`83.80%`**, `app/pos_ventas/*` **`95%`**, artefacto `coverage.xml` (`15450484330`) y E2E; frontend (`job/142385953480`) aprobó Voice FSM, build SPA, Playwright móvil 360 px y Lighthouse. **S4-4 cerrado**; procede `S4-5`.
> - [x] **S4-5 — Cierre de `OBS-02`/`OBS-03` y `DEV-01`/`DEV-03` (certificada y cerrada):**
>   - **Objetivo:** Alinear métricas mínimas y política `HEALTH_REQUIRE_REDIS` entre `app/main.py` y `13-operations/observability.md`, y alinear `.github/workflows/ci.yml` con `10-devops/ci-cd.md`.
>   - **Archivo / área afectada:** `app/platform/metrics.py`, `app/main.py`, `app/pos_ventas/internal/service.py`, `requirements.txt`, `Dockerfile`, `.env.example`, `render.yaml`, `.github/workflows/ci.yml`, `10-devops/ci-cd.md`, `10-devops/environments.md`, `13-operations/observability.md`, `tests/test_owasp_security.py`, `tests/module_integration/test_s4_5_observability_cicd.py`.
>   - **Dependencia:** S4-3 y decisión humana sobre observabilidad/Redis.
>   - **Riesgo:** Bajo.
>   - **Comando exacto de verificación:** `.\.venv\Scripts\pytest.exe tests/ -q --cov=app --cov-fail-under=80` + `docker build -t gestion-neiva-api:s4-5-local .` + revisión de corrida CI completa.
>   - **Criterio de salida medible:** Pipeline `lint → boundary-check → test (80%/90%) → package → deploy documentado` en verde y 0 discrepancias en `/health`/observabilidad.
>   - **Evidencia local verificada (2026-12-02, previa al commit `20360ed`):**
>     - **Métricas reales (`app/platform/metrics.py` + `GET /metrics`):** `http_requests_total` (`method`, `route`, `status_code`), `http_request_duration_seconds` (`method`, `route`, cubriendo también endpoints de Agente/STT para meta futura `p95 < 5 s`) y `sales_completed_total` (contador global incrementado solo tras `db.commit()` exitoso en `app/pos_ventas/internal/service.py`), sin labels PII/UUID/`empresa_id`.
>     - **Salud separada y política Redis:** `GET /health/live` (`200` sin tocar PostgreSQL ni Redis), `GET /health/ready` (+ alias `/health`, `/api/health`, `/api/v1/health`) con las 4 combinaciones exactas (`HEALTH_REQUIRE_REDIS=false` por defecto recomendado; `true` estricto opcional), preservando Redis obligatorio fail-closed (`503`) solo en el Agente IA bajo `ENVIRONMENT=production`.
>     - **CI/CD, Render y Dockerfile:** `Dockerfile` alineado a `FROM python:3.12-slim` y `CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port $PORT"]` (exec-form JSON con expansión de `$PORT` y `exec`, 0 warning `JSONArgsRecommended`); `render.yaml` alineado a Python `3.12.13` con `autoDeployTrigger: "off"` y secretos `sync: false`; `.env.example` con `HEALTH_REQUIRE_REDIS=false`, `METRICS_ENABLED=true`, `FRONTEND_URL` y `GEMINI_MODEL=gemini-2.5-flash`; `.github/workflows/ci.yml` con job `package` (`docker build`), trigger de tags `v*.*.*` y job `deploy` exclusivo de tags en environment `production` validando `RENDER_DEPLOY_HOOK_URL` (anexando `ref=${GITHUB_SHA}` con `?` o `&`) y `VERCEL_DEPLOY_HOOK_URL` (ambos no configurados aún).
>     - **TDD RED / GREEN (incluyendo todas las correcciones de review S4-5):** RED inicial `6 failed` → review `render.yaml`/`ci.yml` RED `2 failed, 4 passed` → review `autoDeployTrigger: "off"` RED `1 failed, 5 passed` → review `Dockerfile` RED `1 failed, 6 passed` (`RED_EXIT=1`) → GREEN final `tests\module_integration\test_s4_5_observability_cicd.py` + `tests\test_owasp_security.py` → **`12 passed`** (`4.57s`); suite completa `pytest tests -q -rs --cov=app --cov-fail-under=80` → **`164 passed, 0 failed, 0 skipped`** (`99.28s`), cobertura global **`84.16%`** (`4,028` stmts, `638` miss), `app/pos_ventas/*` **`97%`** (`121` stmts, `4` miss), `app/platform/metrics.py` **`100%`**.
>     - **Controles estáticos e higiene:** `ruff check app tests\test_owasp_security.py tests\module_integration\test_s4_5_observability_cicd.py` (`All checks passed!`; `ruff check app tests` reportó hallazgos preexistentes solo en tests heredados no tocados), `lint-imports` (`Analyzed 85 files, 154 dependencies.`, **`Contracts: 8 kept, 0 broken.`**), `compileall` (`exit 0`), `git diff --check` (`exit 0`).
>     - **Docker build local:** `docker build -t gestion-neiva-api:s4-5-local .` → **`exit 0`** sobre `docker.io/library/python:3.12-slim` (imagen `docker.io/library/gestion-neiva-api:s4-5-local` construida y exportada con `prometheus-client-0.26.0`, 0 advertencias `JSONArgsRecommended`).
>   - **Certificación CI (2026-12-02):** [Run `#46940115549`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46940115549) sobre `20360ed` concluyó **`completed / success`**. Backend (`job/143672076940`) aprobó PostgreSQL/Alembic, Ruff, compilación, **8/8** contratos, **165 passed** (`86.25 s`), cobertura global **83.99%** y `app/pos_ventas/*` **95%**, artefacto `backend-coverage-xml` (`15640036925`) y E2E. Frontend (`job/143672078080`) aprobó Voice FSM, build, móvil 360 px y Lighthouse; `package` (`job/143673796834`) construyó en Linux la imagen con `python:3.12-slim`. `deploy` fue **skipped** correctamente al ser un push a `main`, no un tag. **S4-5 cerrada; procede S4-6.**
> - [x] **S4-6 — Cierre documental (`DOC-12`) y paquete final de sustentación:**
>   - **Objetivo:** Actualizar `00-sdd-guide.md`, `07-api/README.md` (migraciones `001-014`, OpenAPI `3.1.0`, ADRs `001-006`) y consolidar evidencia reproducible (cobertura XML/HTML, logs CI, migraciones, captura móvil 360 px y Locust si aplica).
>   - **Archivo / área afectada:** `00-sdd-guide.md`, `07-api/README.md`, `docs/IA_BITACORA.md`.
>   - **Dependencia:** S4-4, S4-5.
>   - **Riesgo:** Bajo.
>   - **Comando exacto de verificación:** `.\.venv\Scripts\ruff.exe check app && .\.venv\Scripts\lint-imports.exe && .\.venv\Scripts\pytest.exe tests/ --cov=app --cov-fail-under=80 && .\.venv\Scripts\pytest.exe tests/ --cov=app/pos_ventas --cov-fail-under=90`
>   - **Criterio de salida medible:** 0 hallazgos críticos abiertos y 100% de las 9 métricas de salida verificadas con artefacto fechado.
