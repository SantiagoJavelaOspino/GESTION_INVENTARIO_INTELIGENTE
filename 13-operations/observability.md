# 13 — Observability

## Structured JSON logs

Every structured application/security log line emitted by Gestión Neiva carries the standard
fields per **NFR-09**:

| Field | Meaning | Example |
|---|---|---|
| `timestamp` | ISO 8601 UTC timestamp | `"2026-11-30T12:00:00Z"` |
| `level` | Log severity level | `"INFO"`, `"WARNING"`, `"ERROR"` |
| `correlationId` | Unique UUID propagated via `X-Correlation-ID` | `"c7a9e1e2-9b2f-4c12-8e6f-123456789abc"` |
| `module` | Owning module logger namespace | `"pos_ventas"`, `"inventario"`, `"platform"` |
| `message` | Human-readable event description | `"Venta registrada exitosamente"` |

Carrying `correlationId` through middleware and facades allows tracing a request from the HTTP
router through stock verification in `inventario` to final commit in `pos_ventas`.

## Real Prometheus metrics (`GET /metrics`)

Instrumented in [`app/platform/metrics.py`](../app/platform/metrics.py) using `prometheus-client`
with a dedicated `CollectorRegistry` and exposed via `GET /metrics` (controlled by
`METRICS_ENABLED=true` by default):

| Metric | Type | Labels | Purpose |
|---|---|---|---|
| `http_requests_total` | Counter | `method`, `route`, `status_code` | Measures real traffic and error rates across all endpoints (including Agent/STT HTTP statuses) |
| `http_request_duration_seconds` | Histogram | `method`, `route` | Measures real request latency (supports **NFR-01** checkout `p95 < 300 ms` and future voice/STT target `p95 < 5 s` including network and external provider) |
| `sales_completed_total` | Counter | *(none — global)* | Incremented strictly after `db.commit()` succeeds in `app/pos_ventas/internal/service.py` |

### Cardinality and privacy guarantees

- Labels use **only templated FastAPI routes** (e.g. `/api/v1/ventas/{empresa_id}`, `/api/agente/mensaje`, or `unmatched` for unknown paths).
- Never attach `empresa_id`, UUIDs, emails, products, JWT tokens, request bodies, or user messages as labels.
- `/metrics` never exposes credentials, tokens, tenant identifiers, or personal data.

### Observed latency (S4-6, 2026-12-12)

| Target | Observed | Evidence |
|---|---|---|
| Checkout p95 < 300 ms (NFR-01) | 87 ms at 50 users, 0 failures | [`locust-results`](../docs/audits/evidence/2026-12-12-locust-results.md) |
| Voice turn p95 < 5 s (NFR-06) | 88.4 s — **FAIL**; dominated by Gemini audio processing (~50 s) | [`stt-latency`](../docs/audits/evidence/2026-12-12-stt-latency.md) |

**Operational risk:** the voice endpoints are `async def` but call the provider SDK synchronously,
which blocks the uvicorn event loop for the whole call. With one worker, checkout requests wait
behind a slow transcription. Proposed fix (not applied in S4-6): run provider calls with
`run_in_threadpool` and a request timeout.

## Health probes and dependency isolation

Availability is separated into three distinct layers so a Redis outage never takes down core POS
sales or inventory operations:

1. **Process liveness — `GET /health/live`:**
   - Verifies that the FastAPI process is alive and answering HTTP traffic.
   - **Never** queries PostgreSQL or pings Redis; always returns `200 OK` (`{"status": "ok", "version": "2.0.0"}`).
2. **Global service readiness (Sales & Inventory availability) — `GET /health/ready`** *(aliases: `GET /health`, `GET /api/health`, `GET /api/v1/health`)*:
   - Evaluates **PostgreSQL** (`SELECT 1`) and **Redis** (`PING` if `REDIS_URL` is configured).
   - **PostgreSQL** is the critical dependency blocking global availability (`503` when disconnected).
   - **Redis** degrades global status without taking down POS/inventory under the recommended production default (`HEALTH_REQUIRE_REDIS=false`).

| PostgreSQL | Redis | `HEALTH_REQUIRE_REDIS` | HTTP Status | `status` field | Operational meaning |
|---|---|---|---|---|---|
| `disconnected` | any | `false` or `true` | **`503`** | `"degraded"` | Critical outage — POS/inventory cannot operate |
| `connected` | `connected` | `false` or `true` | **`200`** | `"ok"` | Fully healthy (POS/inventory + Agent IA ready) |
| `connected` | `not_configured` / `disconnected` | **`false`** *(default)* | **`200`** | `"degraded"` | POS/inventory operational; Redis state preserved in JSON |
| `connected` | `not_configured` / `disconnected` | **`true`** *(strict optional)* | **`503`** | `"degraded"` | Strict opt-in readiness gate blocks traffic without Redis |

3. **AI Agent module availability (`/api/agente/*`):**
   - Controlled independently by [`app/services/agente/session_store.py`](../app/services/agente/session_store.py) and [`app/agente_ia/`](../app/agente_ia/).
   - When `ENVIRONMENT=production`, Redis is **strictly mandatory (fail-closed)** for multi-worker conversational sessions: if Redis is missing or unreachable, `/api/agente/mensaje` returns HTTP `503` with the Spanish session-unavailable detail while `/health/ready`, sales, and inventory continue operating.

---

**Related:** [`./runbook.md`](./runbook.md) · [`../04-requirements/non-functional.md`](../04-requirements/non-functional.md) · [`../10-devops/ci-cd.md`](../10-devops/ci-cd.md)
