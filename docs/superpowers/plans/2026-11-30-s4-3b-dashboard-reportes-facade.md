# S4-3B Dashboard and Reports Facade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `ReportesFacade` the sole business entry point for dashboard, financial summary and sales Excel export routes, preserving their existing HTTP behavior.

**Architecture:** `dashboard.py` and `reportes.py` retain only routing, RBAC dependencies and conversion of an Excel byte DTO into `StreamingResponse`. `reportes_analytics/internal/service.py` owns ORM read projections and uses `VentasFacade` for historical sale records used in exports; all outward values are frozen DTOs.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic v2, OpenPyXL, frozen dataclasses, pytest, Ruff, import-linter.

**Spec:** `docs/superpowers/specs/2026-11-30-s4-3-router-facades-design.md`

## Global Constraints

- Preserve endpoint paths, current RBAC (`get_current_user_admin`), `403` message (`"Acceso no autorizado"`), response payloads and Excel content type/file name.
- `dashboard.py` and `reportes.py` may inject `db: Session = Depends(get_db)` only to pass it to `ReportesFacade`; they must not import `app.models`, `app.services`, `*.internal`, SQLAlchemy query utilities or OpenPyXL, or call any forbidden `db.*` ORM method.
- `ReportesFacade` returns frozen DTOs; Excel bytes travel in an explicit frozen export DTO. The router alone wraps those bytes in FastAPI `StreamingResponse`.
- Preserve existing projection semantics exactly: Colombia UTC-5 daily boundary for dashboard; top products based on active products; active-product inventory and low-stock thresholds; financial COGS calculated with the existing live `Producto.precio_costo` join; logical sale filters exactly as currently implemented.
- Sales export must use `VentasFacade`/sale snapshots, never `DetalleVenta.producto` or the legacy `app.services.venta_service` import.
- `GET /reportes/ventas/excel/{empresa_id}` accepts optional query parameters
  `periodo=dia|semana|mes|anio` and `fecha=YYYY-MM-DD`. Resolve the selected
  range in `America/Bogota` as `[inicio, fin)`; when `periodo` is omitted,
  preserve the legacy rolling 30-day export. Generate bytes on demand and do
  not persist temporary `.xlsx` files.
- Do not modify models, migrations, frontend, ADRs, `.importlinter`, `app/pos_ventas/*`, `app/inventario/*`, or unrelated services.

## Review Focus

- A user from another tenant receives `403` for dashboard, financial summary and Excel export — Task 2 test `test_reporting_endpoints_reject_foreign_tenant`.
- An inactive/deleted product does not erase historical exported sale names — Task 2 test `test_excel_export_uses_sale_snapshot_after_product_deactivation`.
- Dashboard retains a correct Colombia-day boundary at midnight — Task 3 test `test_dashboard_uses_colombia_business_day_boundary`.
- No sales or products produce zero numeric metrics and empty arrays, not `null` or server errors — Task 3 test `test_dashboard_and_financial_summary_are_empty_state_safe`.
- Excel output remains a valid workbook with the seven original headers and content-disposition filename — Task 2 test `test_excel_export_preserves_binary_http_contract`.
- Each day/week/month/year filter selects exactly the expected Colombia-time
  range, with no boundary duplication — Task 2 parametrized test
  `test_excel_export_filters_by_colombia_period`.

---

## File Structure

- Modify: `app/reportes_analytics/api/contracts.py` — frozen dashboard, financial and Excel export DTOs.
- Modify: `app/reportes_analytics/api/facade.py` — three public reporting projections.
- Modify: `app/reportes_analytics/api/__init__.py` — public DTO exports.
- Modify: `app/reportes_analytics/internal/service.py` — dashboard/financial ORM projections and snapshot-based Excel builder.
- Modify: `app/routers/dashboard.py` — HTTP-only call to `ReportesFacade.construir_dashboard`.
- Modify: `app/routers/reportes.py` — HTTP-only calls to financial and Excel facade methods.
- Create: `tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py` — AST guard and end-to-end reporting contract tests.
- Modify: `tests/unit/test_reportes_snapshot_export.py` — patch/report via `ReportesFacade`, not a legacy service import.
- Modify: `PLAN_ACTIVO.md` and `docs/IA_BITACORA.md` only after executed RED/GREEN evidence exists.

### Task 1: Establish the S4-3B architectural contract (RED)

**Files:**
- Create: `tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py`

**Interfaces:**
- Consumes: current `dashboard.py`, `reportes.py` and `ReportesFacade` source.
- Produces: executable boundary requirements for Tasks 2–3.

- [ ] **Step 1: Write the AST guard**

Assert both routers import `ReportesFacade`; neither imports `app.models`,
`app.services`, `*.internal`, SQLAlchemy query helpers or OpenPyXL; neither
calls `db.query`, `db.add`, `db.commit`, `db.delete`, `db.flush` or `db.execute`.

- [ ] **Step 2: Write public facade/DTO surface tests**

Assert the following methods exist and their returned values are frozen
dataclasses:

```python
ReportesFacade.construir_dashboard(empresa_id, current_empresa_id, db)
ReportesFacade.obtener_resumen_financiero(empresa_id, current_empresa_id, db)
ReportesFacade.exportar_ventas_excel(empresa_id, current_empresa_id, db)
```

- [ ] **Step 3: Run RED**

Run: `.\\.venv\\Scripts\\pytest.exe tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py -v`

Expected: FAIL because existing routers use ORM/services directly and the real
facade contract does not yet exist.

### Task 2: Move financial summary and Excel export to `ReportesFacade`

**Files:**
- Modify: `app/reportes_analytics/api/contracts.py`
- Modify: `app/reportes_analytics/api/facade.py`
- Modify: `app/reportes_analytics/api/__init__.py`
- Modify: `app/reportes_analytics/internal/service.py`
- Modify: `app/routers/reportes.py`
- Modify: `tests/unit/test_reportes_snapshot_export.py`
- Test: `tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py`

**Interfaces:**
- Consumes: `empresa_id: UUID`, `current_empresa_id: UUID`, `db: Session`,
  optional `periodo: str | None` and `fecha: date | None` for Excel export.
- Produces: frozen `FinancialSummaryDTO` with the six current financial fields,
  and `SalesExcelExportDTO` with `content: bytes`, `filename: str` and the
  XLSX media type.

- [ ] **Step 1: Add failing financial/export contract tests**

Assert exact financial keys and arithmetic from seeded data, `403` on a foreign
tenant, valid XLSX bytes, the existing seven header labels, filename
`ventas_{empresa_id}.xlsx`, and exported `producto_nombre_snapshot` after a
product has been renamed or deactivated. Parametrize `dia`, `semana`, `mes` and
`anio` around a fixed Colombia reference date; assert each generates only rows
inside `[inicio, fin)`, while omitted `periodo` retains the legacy 30-day range.

- [ ] **Step 2: Implement DTOs and facade methods**

Add frozen `FinancialSummaryDTO` and `SalesExcelExportDTO`; expose
`obtener_resumen_financiero` and
`exportar_ventas_excel(empresa_id, current_empresa_id, db, periodo=None, fecha=None)`.
Each method first enforces `current_empresa_id == empresa_id` with the existing
`403` detail. Invalid `periodo` or malformed `fecha` returns FastAPI `422`.

- [ ] **Step 3: Implement internal financial and export projections**

Move the current financial calculations unchanged into
`reportes_analytics/internal/service.py`. Add one pure period-range helper
that converts `dia`, `semana` (Monday through next Monday), `mes` and `anio`
from the reference date into Colombia-time `[inicio, fin)` datetimes. Generate
the workbook there using `VentasFacade.listar_ventas_empresa` with those
explicit dates and its `SaleRecordDTO`/snapshot fields; preserve styling,
widths, headers and binary content.

- [ ] **Step 4: Migrate `reportes.py`**

Remove legacy sale-service, model, SQLAlchemy and OpenPyXL imports. Add optional
FastAPI query validation for `periodo` and `fecha`, delegate both endpoints to
`ReportesFacade`, and create `StreamingResponse` only from
`SalesExcelExportDTO.content`, media type and filename.

- [ ] **Step 5: Verify Task 2**

Run: `.\\.venv\\Scripts\\pytest.exe tests/unit/test_reportes_snapshot_export.py tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py -v`

Expected: PASS, including tenant isolation and historical snapshot export.

### Task 3: Move dashboard projection to `ReportesFacade`

**Files:**
- Modify: `app/reportes_analytics/api/contracts.py`
- Modify: `app/reportes_analytics/api/facade.py`
- Modify: `app/reportes_analytics/api/__init__.py`
- Modify: `app/reportes_analytics/internal/service.py`
- Modify: `app/routers/dashboard.py`
- Test: `tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py`

**Interfaces:**
- Consumes: `empresa_id: UUID`, `current_empresa_id: UUID`, `db: Session`.
- Produces: frozen `DashboardDTO`, `StockLowDTO`, `TopProductDTO` and
  `ExpiryAlertDTO`, matching all `DashboardRespuesta` fields.

- [ ] **Step 1: Add failing dashboard contract tests**

Seed a tenant with a sale, stock-low product and expiry alert; assert the
current dashboard response values, foreign-tenant `403`, Colombia-day boundary,
and empty-state values of `0`, `[]` and `None` as appropriate.

- [ ] **Step 2: Implement DTOs and the internal dashboard projection**

Move the router's current queries into the reporting internal service without
changing filters or aggregation. Use an explicit UTC-5 Colombia timezone and
convert all ORM rows to frozen nested DTOs. Compute trial days with the existing
naive-UTC compatibility behavior.

- [ ] **Step 3: Expose and consume `construir_dashboard`**

Add the facade method and replace all dashboard ORM logic with one call. Keep
`DashboardRespuesta` as the route response model and return the DTO through
Pydantic validation.

- [ ] **Step 4: Verify Task 3 and boundaries**

Run: `.\\.venv\\Scripts\\pytest.exe tests/end_to_end/test_store_journey_e2e.py tests/test_fase2_backend_rbac.py tests/test_adversarial_break_system.py tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py -v; .\\.venv\\Scripts\\ruff.exe check app tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py; .\\.venv\\Scripts\\lint-imports.exe; .\\.venv\\Scripts\\python.exe -m compileall -q app tests; git diff --check`

Expected: all commands exit `0`, and the AST guard finds no forbidden imports
or ORM calls in either router.

### Task 4: Regression, coverage and evidence handoff

**Files:**
- Modify: `PLAN_ACTIVO.md`
- Modify: `docs/IA_BITACORA.md`

**Interfaces:**
- Consumes: GREEN evidence from Tasks 1–3.
- Produces: an auditable S4-3B completion record; no production interface.

- [ ] **Step 1: Run full quality gates**

Run: `.\\.venv\\Scripts\\pytest.exe tests -q --cov=app --cov-fail-under=80; .\\.venv\\Scripts\\coverage.exe report --include="app/pos_ventas/*" --fail-under=90; .\\.venv\\Scripts\\ruff.exe check app; .\\.venv\\Scripts\\lint-imports.exe; .\\.venv\\Scripts\\python.exe -m compileall -q app tests; git diff --check`

Expected: no failures/skips, global coverage >=80%, POS coverage >=90% and all
static checks pass.

- [ ] **Step 2: Record only executed evidence**

Update `PLAN_ACTIVO.md` and `docs/IA_BITACORA.md` with the actual RED/GREEN
counts, coverage, commit SHA and later CI run. Mark S4-3B complete but leave
S4-3 open for S4-3C.

- [ ] **Step 3: Commit and certify**

```bash
git add app/reportes_analytics app/routers/dashboard.py app/routers/reportes.py tests/unit/test_reportes_snapshot_export.py tests/module_integration/test_s4_3b_dashboard_reportes_routers_facade.py PLAN_ACTIVO.md docs/IA_BITACORA.md
git commit -m "refactor(reportes): route dashboard and reports through facade"
git push origin main
```

Inspect GitHub Actions; append CI certification only after both jobs succeed.

## Self-Review

- **Spec coverage:** Tasks 2–3 implement precisely the S4-3B projections from
  the approved design; Task 1 blocks boundary regressions and Task 4 certifies
  the result.
- **Type consistency:** all route calls use `(empresa_id, current_empresa_id,
  db)` and return the DTOs defined in Tasks 2–3. Excel transport is explicit
  bytes rather than leaking OpenPyXL objects.
- **Review focus:** each operational risk is assigned a named test in Task 2 or
  Task 3. The existing live-cost COGS calculation is intentionally preserved,
  not redesigned.
- **Proportion:** no implementation body is prescribed beyond existing
  compatibility requirements; report-specific queries stay in its internal
  service.
