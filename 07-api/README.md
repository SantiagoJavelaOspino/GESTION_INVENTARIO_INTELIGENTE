# 07 — API

## Purpose

This section specifies the single public HTTP API exposed by Gestión Neiva to its
clients (React SPA frontend and authorized API consumers). It establishes URL routing,
error payload structures, authentication tokens, and the formal OpenAPI specification.

## Documents

| Document | Answers | Priority |
|---|---|---|
| [rest-conventions.md](./rest-conventions.md) | What conventions govern URL paths, error shapes, and status codes? | ⭐ |
| [contracts/openapi/openapi-spec.yaml](./contracts/openapi/openapi-spec.yaml) | Consolidated OpenAPI 3.1.0 specification for all 6 modules | ⭐ |

## Out of scope

Per-module HTTP APIs, API gateways, and external service proxies. All endpoints are
served by the single FastAPI application under the unified `/api/v1` prefix.

## Ready when

- [x] Base path `/api/v1` is adopted across all routes
- [x] Standard error format with `error`, `message`, and `details` is defined
- [x] OpenAPI 3.1.0 specification is documented and validated against live FastAPI routes (`PASS` — S4-6, 2026-12-12)

## Contract verification (S4-6)

The documented contract is compared with the live schema by a read-only script that
never rewrites the YAML:

```powershell
.\.venv\Scripts\python.exe scripts\verify_openapi_contract.py --output docs\audits\evidence\2026-12-12-openapi-diff.json
.\.venv\Scripts\pytest.exe tests\audit\test_s4_6_contract_evidence.py -v
```

| Result (2026-12-12) | Value |
|---|---|
| Live operations under `/api/v1` and operational routes | 43 |
| `missing_in_yaml` / `missing_in_live` / `method_mismatch` / `response_mismatch` | 0 / 0 / 0 / 0 |
| Allowed differences | 5 operational routes outside `/api/v1` (`/`, `/health`, `/health/live`, `/health/ready`, `/metrics`), justified in [`allowed-differences.json`](./contracts/openapi/allowed-differences.json) |
| Evidence | [`docs/audits/evidence/2026-12-12-openapi-diff.json`](../docs/audits/evidence/2026-12-12-openapi-diff.json) |

Before S4-6 the first run found 24 undocumented routes and one wrong response shape
(`GET /productos` returns a paginated object `{tienda, total_items, inventario}`, not a
list). Each was documented by hand in the YAML; the script did not write the contract.

Normalization rules: YAML paths are prefixed with `servers[0].url` (`/api/v1`); every
status code the live app declares must appear in the YAML except `422` (FastAPI
validation, generated for every endpoint); every 2xx code in the YAML must exist live;
extra error codes in the YAML (401/403/404/409/503) are allowed because they come from
`HTTPException` and are not declared in the generated schema; for shared JSON
responses the structural shape (`object`, `array<…>`, scalars) must match.

## Migrations

Alembic holds 15 versions, `001_initial_schema` to
`015_snapshots_detalles_venta_y_unicidad_activa_productos`, in one linear chain with a
single head (asserted by `tests/audit/test_s4_6_contract_evidence.py`).

---

**Related:** [`../05-architecture/modular-monolith.md`](../05-architecture/modular-monolith.md) · [`../06-data/models.md`](../06-data/models.md)
