# S4-6 Cierre MVP y paquete de sustentación gobernado Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** producir evidencia reproducible y documentación SDD coherente que permita sustentar el MVP sin inventar métricas ni mezclar trabajo futuro.

**Architecture:** el cierre parte de fuentes primarias (código, comandos locales y GitHub Actions), conserva estados `PASS`/`PARTIAL`/`FAIL`/`NO VERIFICADO`, y reparte cada evidencia en el capítulo SDD propietario. Las nuevas utilidades solo verifican o miden; no modifican negocio, migraciones, datos reales ni contratos sin revisión explícita.

**Tech Stack:** FastAPI/OpenAPI, pytest, PostgreSQL 16 de prueba, Locust, Playwright/Vite, Prometheus, GitHub Actions y documentación Markdown/HTML.

**Spec:** `docs/superpowers/specs/2026-12-02-s4-6-cierre-mvp-gobernanza-design.md`

## Global Constraints

- Usar únicamente PostgreSQL y cuentas/datos sintéticos de prueba; nunca producción ni tiendas reales.
- No leer, imprimir, registrar ni versionar archivos `.env`, tokens o claves de proveedor.
- Mantener Flutter/offline-first (`ADR-005`), `factory/`, despliegue real Render/Vercel y funcionalidades nuevas fuera de alcance.
- No marcar `PASS` sin log, artefacto, captura o comando reproducible fechado.
- Documentar ADR-001..004 y ADR-006 como aceptados; ADR-005 sigue fuera del MVP.
- Documentar migraciones `001`..`015`; no alterar migraciones existentes.
- NFR-06 usa p95 `<5 s` incluyendo red y proveedor; registrar el resultado real aunque no cumpla.

## Review Focus

- El comparador OpenAPI debe detectar rutas, métodos, códigos y respuestas faltantes sin sobrescribir el YAML. (Task 1)
- La carga Locust debe fallar temprano si el host no sirve `/api/v1` o el smoke sintético no crea registro, producto y venta. (Task 2)
- La medición STT debe usar audio sintético válido, no guardar audio ni secretos y distinguir error de proveedor de latencia. (Task 3)
- Las capturas móviles deben mostrar sesión autenticada y datos sintéticos, no solo pantallas públicas. (Task 4)
- El informe HTML debe enlazar evidencia primaria y conservar brechas como `PARTIAL`/`NO VERIFICADO`. (Task 5)

---

## File Structure

- `scripts/verify_openapi_contract.py` — produce un diff normalizado entre `app.openapi()` y el YAML sin escribir contratos.
- `tests/audit/test_s4_6_contract_evidence.py` — prueba el comparador OpenAPI, el estado de migraciones y los acuerdos de gobernanza que deben permanecer estables.
- `tests/stress/locustfile.py` — carga sintética alineada explícitamente con `/api/v1`.
- `scripts/run_s4_6_locust.ps1` — valida entorno de prueba y ejecuta smoke + Locust, guardando CSV/HTML fechado bajo `docs/audits/evidence/`.
- `scripts/measure_stt_latency.py` — mide p95 de STT/turno con audio sintético temporal y produce JSON/Markdown sin secretos.
- `docs/audits/evidence/` — resultados fechados de carga, voz, OpenAPI y demo; no contiene datos reales.
- `docs/audits/INFORME_CIERRE_MVP_2026-12-02.html` — informe visual para sustentación enlazado a artefactos fuente.
- Documentos SDD propietarios — `00-sdd-guide.md`, requisitos, API, calidad, operaciones, DevOps, matrices y guía demo.

### Task 1: Contrato OpenAPI, migraciones y deriva documental

**Files:**
- Create: `scripts/verify_openapi_contract.py`
- Create: `tests/audit/test_s4_6_contract_evidence.py`
- Modify: `00-sdd-guide.md`, `07-api/README.md`, `04-requirements/traceability-matrix.md`, `docs/audits/MATRIZ_EVIDENCIA_GOBERNANZA.md`

**Interfaces:**
- Produces: `python scripts/verify_openapi_contract.py --output docs/audits/evidence/<fecha>-openapi-diff.json`, exit `0` only when documented allowed differences are empty.
- Consumes: `app.main.app.openapi()` and `07-api/contracts/openapi/openapi-spec.yaml` as read-only sources.

- [ ] Write tests that normalize and compare paths, methods, response status codes and response schemas; assert the script never writes `openapi-spec.yaml`.
- [ ] Run the tests RED before the script exists.
- [ ] Implement the comparison script with deterministic JSON output containing `missing_in_yaml`, `missing_in_live`, `method_mismatch` and `response_mismatch`.
- [ ] Run the unit/audit test GREEN and execute the script against the live application schema.
- [ ] Reconcile only verified facts: fifteen migrations, accepted ADR set, Run `#46940115549`, coverage, package Docker, deploy-by-tag behavior and any OpenAPI differences.
- [ ] Verify: `pytest tests/audit/test_s4_6_contract_evidence.py -v`; `python scripts/verify_openapi_contract.py --output ...`; `git diff --check`.

### Task 2: Carga sintética Locust para NFR-01

**Files:**
- Modify: `tests/stress/locustfile.py`
- Create: `scripts/run_s4_6_locust.ps1`
- Create: `docs/audits/evidence/<fecha>-locust-results.md`
- Modify: `04-requirements/traceability-matrix.md`, `04-requirements/non-functional.md`, `11-quality/testing-strategy.md`

**Interfaces:**
- Consumes: backend local `http://localhost:8000`, PostgreSQL de prueba y rutas `/api/v1/*`.
- Produces: Locust CSV/HTML plus markdown including date, host, database class, users, spawn rate, duration, p95, request/error count and NFR-01 status.

- [ ] Add a test/source assertion that every Locust request targets `/api/v1/*` and keep generated tenant/product data synthetic.
- [ ] Run RED against the current unprefixed workload.
- [ ] Prefix the workload paths with `/api/v1`; do not alter business APIs.
- [ ] Implement PowerShell preflight: reject non-local hosts, require explicit test `DATABASE_URL` supplied by the caller, smoke registration → product → sale before the 50-user run, and write results under `docs/audits/evidence/`.
- [ ] Start only the local test backend/PostgreSQL, run preflight, then run Locust at 50 users with a fixed documented duration; preserve raw CSV/HTML.
- [ ] Record the actual p95 against `<300 ms`; use `PASS`, `PARTIAL` or `FAIL` from the observed result, never a rounded claim.
- [ ] Verify: Locust smoke exit `0`, Locust run completes, evidence files exist, and no host outside localhost was used.

### Task 3: Medición STT/voz real para NFR-06

**Files:**
- Create: `scripts/measure_stt_latency.py`
- Create: `docs/audits/evidence/<fecha>-stt-latency.json`
- Modify: `04-requirements/non-functional.md`, `04-requirements/traceability-matrix.md`, `13-operations/observability.md`

**Interfaces:**
- Consumes: a temporary Spanish WAV generated locally, local authenticated test account and `POST /api/agente/transcribir-audio` followed by the documented agent turn when available.
- Produces: JSON with sample count, individual durations, p95, HTTP/provider outcome and redacted failure reason; temporary audio is deleted in `finally`.

- [ ] Write tests for percentile calculation, redaction and cleanup of temporary audio/provider exceptions.
- [ ] Run RED before adding the script.
- [ ] Implement the benchmark: generate a short synthetic Spanish sample in a temporary directory, create a synthetic tenant/session, execute a fixed small sample count, measure monotonic total duration and delete the audio on success or error.
- [ ] Run with the already configured provider only; do not inspect environment variables or print credentials. If unavailable/quota-limited, record `NO VERIFICADO` and the redacted provider state.
- [ ] Update NFR-06 from historical `<3.0 s` to approved p95 `<5 s` including network/provider, then record whether the measured p95 met it.
- [ ] Verify: unit tests; benchmark JSON validates; `rg -n "API_KEY|Bearer |token" docs/audits/evidence` reveals no secret; `git diff --check`.

### Task 4: Recorrido tendero y evidencia móvil autenticada

**Files:**
- Create: `docs/audits/evidence/<fecha>-demo-tendero/` (screenshots and `README.md`)
- Modify: `docs/audits/GUIA_DEMO_TENDERO_MVP.md`
- Modify: `docs/audits/MATRIZ_EVIDENCIA_GOBERNANZA.md`

**Interfaces:**
- Consumes: local backend/frontend, synthetic user and the existing demo sequence.
- Produces: dated evidence index covering desktop and authenticated `360 × 800` screenshots for registration, product, sale/stock, dashboard/report and logout.

- [ ] Start the system only on local test services and confirm `/health/ready` before UI interaction.
- [ ] Execute the documented synthetic scenario; verify stock `25 → 21`, total `18000`, dashboard values and client JWT cleanup/logout rejection.
- [ ] Run authenticated mobile Playwright at `360 × 800`; capture failure states as evidence rather than hiding them.
- [ ] Create the evidence index with file hashes/paths, timestamps and no access tokens, emails or production data.
- [ ] Update the guide/matrix to `PASS` only for steps evidenced by both command and capture; otherwise retain `PARTIAL`.
- [ ] Verify: mobile test command, visual manual review, evidence index and `git diff --check`.

### Task 5: Informe HTML, SDD reconciliation and Sprint 4 archival

**Files:**
- Create: `docs/audits/INFORME_CIERRE_MVP_2026-12-02.html`
- Modify: `00-sdd-guide.md`, `10-devops/ci-cd.md`, `11-quality/testing-strategy.md`, `13-operations/observability.md`
- Modify: `docs/audits/MATRIZ_EVIDENCIA_GOBERNANZA.md`, `docs/IA_BITACORA.md`, `PLAN_ACTIVO.md`
- Create: `docs/audits/planes-cerrados/2026-12-02-sprint-4-estabilizacion-mvp.md`

**Interfaces:**
- Consumes: evidence from Tasks 1–4 and CI Run `#46940115549`.
- Produces: self-contained HTML report with source links, status matrix, metrics and explicit gaps; archived Sprint 4 plan linked from the active plan.

- [ ] Build the report from source evidence only: executive summary, rubric/status matrix, architecture, quality/coverage, performance, demo, risks, manual provider/deploy setup and next phase Flutter.
- [ ] Ensure every `PASS` row links to a command result, GitHub Run/artifact or dated capture; label unmeasured controls `NO VERIFICADO`.
- [ ] Reconcile all SDD chapters with the same current facts; do not list ADR-005 as accepted or deployment as completed.
- [ ] Run complete gates: `ruff check app`; `lint-imports`; `pytest tests -q --cov=app --cov-fail-under=80`; `coverage report --include="app/pos_ventas/*" --fail-under=90`; OpenAPI comparator; Docker build; mobile suite; `git diff --check`.
- [ ] Archive the Sprint 4 section only after all evidence is stored, replace it in `PLAN_ACTIVO.md` with a reference, update IA traceability and commit the closure separately from unrelated files.

## Self-Review

- Spec coverage: Tasks 1–5 cover all included design sections; Flutter, factory, provider provisioning and production deployment remain excluded.
- Review focus: each of the five high-risk conditions is owned by a task with an explicit verification step.
- No interface conflict: audit scripts write only timestamped evidence; documentation consumes those paths; business code and migrations remain unchanged.
- Proportion: tasks contain decisions and verification, not implementation bodies.

