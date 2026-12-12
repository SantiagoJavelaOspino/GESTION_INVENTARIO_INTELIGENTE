# 11 — Testing Strategy

## Test pyramid

```mermaid
flowchart TB
    U["unit — Domain entities and pure logic<br/>Fastest, in-memory, no database"]
    M["module_integration — Facades against PostgreSQL<br/>Validates Table Ownership, locking and ACID"]
    E["end_to_end — Full HTTP user journeys<br/>FastAPI TestClient against all modules"]
    U --> M --> E
```

## Layers and coverage targets

| Layer | Marker | Scope | Coverage target |
|---|---|---|---|
| `unit` | `@pytest.mark.unit` | Pure domain entities, calculations, FSM rules; no I/O | >= 80% on changed files |
| `module_integration` | `@pytest.mark.module_integration` | Public facades (`VentasFacade`, `InventarioFacade`) with real DB | >= 90% on `pos_ventas` (**NFR-07**) |
| `end_to_end` | `@pytest.mark.end_to_end` | Complete HTTP endpoint flows (`POST /api/v1/ventas`) | All ⭐-priority stories |

## Specialized test suites

- **Concurrency & Race Conditions:** `tests/test_concurrencia_real.py` launches concurrent threads attempting to buy the last inventory item, verifying that exactly one sale succeeds and all others return HTTP 422 per **BR-01** and **BR-04**.
- **Tenant Isolation (OWASP):** `tests/test_owasp_security.py` asserts that Store A credentials receive 404/403 when requesting Store B data per **BR-03** and **NFR-02**.
- **Performance & Stress:** `tests/stress/locustfile.py` measures p95 checkout latency under 50 concurrent users per **NFR-01**. Run it only through `scripts/run_s4_6_locust.ps1`, which rejects non-local hosts and non-test databases and smoke-tests register → product → sale first. Result 2026-12-12: checkout p95 87 ms, 0 failures (`PASS`).
- **Contract & governance audit:** `tests/audit/` checks the OpenAPI comparator, the linear migration chain `001..015`, ADR status, the Locust routes and the STT benchmark helpers.
- **Tendero journey (UI):** `npm --prefix frontend run test:demo` drives registration → product → sale → stock → dashboard → logout at 1280 px and 360 px against local servers.

## Latest local gate run (S4-6, 2026-12-12)

| Gate | Result |
|---|---|
| `ruff check app` | All checks passed |
| `lint-imports` | 8 kept, 0 broken |
| `alembic upgrade head → downgrade -1 → upgrade head` (PostgreSQL 16) | OK, `015 (head)` |
| `pytest tests/ --cov=app --cov-fail-under=80` | **186 passed**, 0 skipped, **84.29%** |
| `coverage report --include="app/pos_ventas/*" --fail-under=90` | **97%** |
| `docker build` | OK |
| Frontend build / Voice FSM / mobile 360 / demo journey | 2395 modules / 4/4 / 4 passed / 2 passed |

## Naming convention

Test names must state behavior: `<subject>_<condition>_<expectedResult>`  
Example: `test_checkout_whenStockInsufficient_raises422()`

---

**Related:** [`./tdd-guide.md`](./tdd-guide.md) · [`../04-requirements/traceability-matrix.md`](../04-requirements/traceability-matrix.md)
