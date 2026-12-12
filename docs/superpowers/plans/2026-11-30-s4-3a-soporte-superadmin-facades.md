# S4-3A Support and Superadmin Facades Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the support and superadmin HTTP routers behind `SoporteCrmFacade` and `AuthTenancyFacade` without changing their public API behavior.

**Architecture:** `soporte.py` and `superadmin.py` retain routing, authentication and response schemas, passing their injected SQLAlchemy session to public facades. Each facade delegates to its own `internal/service.py`, which owns ORM access and converts models to frozen DTOs. Superadmin company administration belongs to `auth_tenancy`; support ticket operations belong to `soporte_crm`.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic v2, frozen dataclasses, pytest, Ruff, import-linter.

**Spec:** `docs/superpowers/specs/2026-11-30-s4-3-router-facades-design.md`

## Global Constraints

- Preserve every existing endpoint path, `response_model`, status code, RBAC dependency and Spanish error detail unless a test documents an already accepted contract.
- Routers may inject `db: Session = Depends(get_db)` only to pass it to a facade; no router may import `app.models`, `app.services` or `*.internal`, or call `db.query`, `db.add`, `db.commit`, `db.delete`, `db.flush` or `db.execute`.
- All public facade return values are frozen DTOs or explicit primitive response DTOs, never ORM entities.
- Keep `AuthTenancyFacade.ensure_active_company()` semantics (uniform `404` for inactive/nonexistent tenant) for customer-facing support writes.
- Do not modify models, Alembic migrations, frontend, ADRs, `.importlinter`, external AI providers, or unrelated legacy services.
- Preserve soft deletion: superadmin `DELETE /superadmin/empresas/{empresa_id}` sets `is_active=False`; it must not delete records.

## Review Focus

- Duplicate upgrade request must return `409` and create no second active ticket — Task 2 test `test_upgrade_request_is_idempotent`.
- A tenant must not read or reply to another tenant's ticket — Task 2 test `test_ticket_detail_and_reply_reject_foreign_tenant`.
- An inactive/missing company must receive the same `404` before a support write — Task 2 test `test_support_writes_keep_uniform_active_company_404`.
- Superadmin must be able to list inactive companies and change their plan/trial without tenant-facing active-company filtering — Task 3 test `test_superadmin_administers_inactive_company`.
- Invalid plan input must remain `400` and leave the stored plan unchanged — Task 3 test `test_superadmin_invalid_plan_is_atomic`.

---

## File Structure

- Modify: `app/soporte_crm/api/contracts.py` — immutable ticket/message/acknowledgement DTOs.
- Modify: `app/soporte_crm/api/facade.py` — public support operations used by both routers.
- Modify: `app/soporte_crm/api/__init__.py` — exports all public support DTOs.
- Modify: `app/soporte_crm/internal/service.py` — ticket ORM operations and DTO mapping.
- Modify: `app/auth_tenancy/api/contracts.py` — administrative company DTO with user count.
- Modify: `app/auth_tenancy/api/facade.py` — superadmin company administration methods.
- Modify: `app/auth_tenancy/api/__init__.py` — exports the administrative company DTO.
- Modify: `app/auth_tenancy/internal/service.py` — company administration ORM operations and plan validation.
- Modify: `app/routers/soporte.py` — HTTP-only delegation to `SoporteCrmFacade`.
- Modify: `app/routers/superadmin.py` — HTTP-only delegation to `AuthTenancyFacade` and `SoporteCrmFacade`.
- Create: `tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py` — architecture guard and S4-3A regression tests.
- Modify: `PLAN_ACTIVO.md` and `docs/IA_BITACORA.md` only after RED/GREEN evidence exists.

### Task 1: Establish the S4-3A architectural contract (RED)

**Files:**
- Create: `tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py`

**Interfaces:**
- Consumes: current router source and public facade modules.
- Produces: the executable boundary contract required by Tasks 2 and 3.

- [ ] **Step 1: Write AST boundary tests for both routers**

Assert that `app/routers/soporte.py` imports `SoporteCrmFacade`,
`app/routers/superadmin.py` imports both `AuthTenancyFacade` and
`SoporteCrmFacade`, neither router imports `app.models`, `app.services` or
`*.internal`, and neither uses forbidden `db.*` ORM method calls.

- [ ] **Step 2: Write facade-surface and DTO tests**

Assert these public methods exist and produce frozen DTOs:

```python
SoporteCrmFacade.crear_ticket(...)
SoporteCrmFacade.listar_tickets_empresa(...)
SoporteCrmFacade.obtener_ticket(...)
SoporteCrmFacade.solicitar_upgrade_pro(...)
SoporteCrmFacade.responder_ticket_usuario(...)
SoporteCrmFacade.listar_todos_tickets(...)
SoporteCrmFacade.responder_ticket_superadmin(...)
AuthTenancyFacade.listar_empresas_admin(...)
AuthTenancyFacade.actualizar_trial_admin(...)
AuthTenancyFacade.actualizar_estado_admin(...)
AuthTenancyFacade.actualizar_plan_admin(...)
AuthTenancyFacade.desactivar_empresa_admin(...)
```

- [ ] **Step 3: Run the RED contract**

Run: `.\\.venv\\Scripts\\pytest.exe tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py -v`

Expected: FAIL because the routers currently access ORM directly and the
facade operations/DTOs do not yet exist.

### Task 2: Move customer and superadmin ticket operations to `SoporteCrmFacade`

**Files:**
- Modify: `app/soporte_crm/api/contracts.py`
- Modify: `app/soporte_crm/api/facade.py`
- Modify: `app/soporte_crm/api/__init__.py`
- Modify: `app/soporte_crm/internal/service.py`
- Modify: `app/routers/soporte.py`
- Modify: `app/routers/superadmin.py`
- Test: `tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py`

**Interfaces:**
- Consumes: `TicketCrear`, `TicketResponder`, `Session`, tenant/user UUIDs and
  email strings.
- Produces: `TicketSummaryDTO`, `TicketDetailDTO`, `TicketMessageDTO`,
  `UpgradeRequestDTO` and `MessageAckDTO`; the router converts these to the
  existing Pydantic response schemas/dictionaries.

- [ ] **Step 1: Add customer support behavior tests**

Cover create → list → detail → customer reply, cross-tenant `404`, duplicate
upgrade `409`, and inactive/missing-company `404`. Include frozen-dataclass
checks for ticket and message DTOs.

- [ ] **Step 2: Implement public contracts and internal mappings**

Add frozen DTOs in `contracts.py`; use tuples for collections. In
`internal/service.py`, keep all ticket/message queries, writes, commits and
soft-delete filters. Convert model rows to DTOs only after required flush or
refresh work completes.

- [ ] **Step 3: Implement the facade methods and migrate `soporte.py`**

`SoporteCrmFacade` exposes the seven Task 1 operations. Its methods receive
the injected session and delegate only to the internal service. Replace every
direct ORM operation in `soporte.py` with facade calls while preserving
`TicketOut`, `TicketListOut`, `201`, `400`, `404` and `409` behavior.

- [ ] **Step 4: Migrate superadmin ticket endpoints**

Make `/superadmin/tickets` and `/superadmin/tickets/{ticket_id}/responder`
delegate to `SoporteCrmFacade`, preserving the key check, active-ticket filter,
`404` response and `RESPONDIDO` transition.

- [ ] **Step 5: Verify Task 2**

Run: `.\\.venv\\Scripts\\pytest.exe tests/test_soporte_crm.py tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py -v`

Expected: PASS, including idempotency, tenant isolation and uniform active
company validation.

### Task 3: Move company administration to `AuthTenancyFacade`

**Files:**
- Modify: `app/auth_tenancy/api/contracts.py`
- Modify: `app/auth_tenancy/api/facade.py`
- Modify: `app/auth_tenancy/api/__init__.py`
- Modify: `app/auth_tenancy/internal/service.py`
- Modify: `app/routers/superadmin.py`
- Test: `tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py`

**Interfaces:**
- Consumes: `empresa_id: UUID`, `trial_expires_at: datetime`, `is_active: bool`,
  `plan: str` and `db: Session`.
- Produces: `CompanyAdminDTO` for list/detail mutations and `None` for logical
  deactivation. `CompanyAdminDTO` fields: `id`, `nombre_comercial`,
  `nit_o_cedula`, `plan`, `is_active`, `trial_expires_at`, `total_usuarios`.

- [ ] **Step 1: Add superadmin behavior tests**

Test listing companies with aggregate user counts, updates to trial/status/plan,
logical deletion, inactive-company administration, invalid plan `400` without
mutation, and frozen DTO behavior. Keep invalid/missing superadmin key tests
from `tests/test_soporte_crm.py` green.

- [ ] **Step 2: Implement admin company DTO and internal service methods**

Define `CompanyAdminDTO` as frozen. In `auth_tenancy/internal/service.py`, add
methods for aggregate list and each mutation. Query companies without the
tenant-facing active-only filter; on missing company raise the existing `404`
detail. Convert `plan: str` to `models.PlanEmpresa` before mutating so invalid
values raise the existing Spanish `400` detail and commit never occurs.

- [ ] **Step 3: Expose `AuthTenancyFacade` administrative methods**

Add `listar_empresas_admin`, `actualizar_trial_admin`,
`actualizar_estado_admin`, `actualizar_plan_admin` and
`desactivar_empresa_admin` with the Task 3 signatures. Export the DTO from
`api/__init__.py`.

- [ ] **Step 4: Migrate superadmin company endpoints**

Replace all direct company/user ORM access in `superadmin.py`; retain
`_check_superadmin`, endpoint paths, current response dictionaries,
`EmpresaAdminOut`, `204` on logical delete and all existing status codes.

- [ ] **Step 5: Verify Task 3 and boundaries**

Run: `.\\.venv\\Scripts\\pytest.exe tests/test_soporte_crm.py tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py -v; .\\.venv\\Scripts\\ruff.exe check app tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py; .\\.venv\\Scripts\\lint-imports.exe; .\\.venv\\Scripts\\python.exe -m compileall -q app tests; git diff --check`

Expected: all commands exit `0`; AST guard confirms zero ORM calls and zero
forbidden imports in both migrated routers.

### Task 4: Regressions, coverage and documented handoff

**Files:**
- Modify: `PLAN_ACTIVO.md`
- Modify: `docs/IA_BITACORA.md`

**Interfaces:**
- Consumes: green evidence from Tasks 1–3.
- Produces: an auditable S4-3A entry; no production interface.

- [ ] **Step 1: Run domain regression and full quality gates**

Run: `.\\.venv\\Scripts\\pytest.exe tests/test_soporte_crm.py tests/test_fase2_backend_rbac.py tests/test_adversarial_break_system.py tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py -q; .\\.venv\\Scripts\\pytest.exe tests -q --cov=app --cov-fail-under=80; .\\.venv\\Scripts\\coverage.exe report --include="app/pos_ventas/*" --fail-under=90`

Expected: no failures or skips; global coverage >=80% and POS coverage >=90%.

- [ ] **Step 2: Update working-plan evidence and IA bitácora**

Record only commands actually run, RED→GREEN counts, coverage, boundary checks,
commit SHA and CI run after it completes. Mark S4-3A, not the whole S4-3, as
complete.

- [ ] **Step 3: Commit the atomic implementation**

```bash
git add app/soporte_crm app/auth_tenancy app/routers/soporte.py app/routers/superadmin.py tests/module_integration/test_s4_3a_soporte_superadmin_routers_facade.py PLAN_ACTIVO.md docs/IA_BITACORA.md
git commit -m "refactor(crm): route support and superadmin through facades"
```

- [ ] **Step 4: Push and certify in CI**

Run: `git push origin main`, then inspect the triggered workflow.

Expected: backend and frontend jobs conclude `success`; only then append the CI
evidence and create the separate documentation commit if required.

## Self-Review

- **Spec coverage:** Task 2 covers all support operations, frozen DTOs,
  soft-delete visibility, tenancy and upgrade idempotency. Task 3 covers all
  company administration endpoints, including superadmin access to inactive
  records. Task 4 covers regressions, coverage, documentation and CI.
- **Type consistency:** all router dependencies use the existing Pydantic
  request schemas; only facades cross the router-to-domain boundary. DTO names
  and facade method names are defined once in Tasks 2–3 and reused by the
  router steps.
- **Review focus:** every listed failure mode is assigned to Task 2 or Task 3
  tests. Agent, dashboard and report behavior is intentionally deferred to
  S4-3B/C.
- **Proportion:** the plan specifies interfaces and checks, not method bodies;
  implementation decisions remain localized to their bounded contexts.
