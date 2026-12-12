# S4-3C Agent IA Facade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Route text turns and mobile audio transcription through `AgenteIaFacade` without changing agent behavior, HTTP contracts, session safety or provider fallback.

**Architecture:** `app/routers/agente.py` owns only FastAPI parsing, entitlement dependency and HTTP translation. `app/agente_ia/api` exposes the public facade, immutable response contracts and module-level availability errors; `app/agente_ia/internal/service.py` adapts the legacy orchestrator, session-store and LLM provider exceptions, and owns transcription provider calls.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic v2, Groq SDK, Google Generative AI, Redis-backed session store, pytest, Ruff, import-linter.

**Spec:** `docs/superpowers/specs/2026-11-30-s4-3-router-facades-design.md`

## Global Constraints

- Preserve `/api/agente/mensaje` payload/response fields, FSM states, `tiempos`, idempotency, Pro entitlement, `503` details and all agent business behavior.
- Preserve `/api/agente/transcribir-audio`: empty or <100-byte audio returns `{ "texto": "" }`; provider order stays Groq Whisper → Gemini → empty string; no uploaded audio is persisted.
- `agente.py` may inject `db: Session` only to pass it to the facade. It must not import `app.models`, `app.services`, `*.internal`, provider SDKs or `os`, and cannot instantiate/use `AgentOrchestrator`.
- Keep `app/services/agente/*` as an internal legacy implementation detail; do not rewrite the orchestrator, intent parsing, session store, Redis configuration or provider selection logic.
- Do not change models, migrations, frontend, ADRs, `.importlinter`, other routers, or external credentials/configuration.

## Review Focus

- Redis/session-store outage remains HTTP `503` with the exact existing Spanish string — Task 2 test `test_router_maps_public_session_unavailable_error_to_503`.
- LLM infrastructure outage remains HTTP `503` with `LLM_PROVIDER_UNAVAILABLE`, message and provider — Task 2 test `test_router_maps_public_provider_unavailable_error_to_503`.
- Existing tests patch the internal adapter/orchestrator, never a router private global — Task 3 update to `test_llm_provider_smoke.py`.
- Audio <100 bytes, no keys, Groq success, Groq failure/Gemini success and both providers failing preserve current `{ "texto": ... }` behavior — Task 3 transcription contract tests.
- Agent responses preserve all optional fields (`clarification`, `command_id`, `preview`, `resultado`, `idempotente`, `tiempos`) rather than being truncated to the old minimal DTO — Task 2 response-shape test.

---

## File Structure

- Modify: `app/agente_ia/api/contracts.py` — complete immutable response DTOs, transcription DTO and public availability errors.
- Modify: `app/agente_ia/api/facade.py` — public `procesar_turno` and `transcribir_audio` entry points.
- Modify: `app/agente_ia/api/__init__.py` — exports all public agent contracts/errors.
- Modify: `app/agente_ia/internal/service.py` — adapter to legacy orchestrator, exception translation, latency decoration and provider transcription.
- Modify: `app/routers/agente.py` — HTTP-only facade delegation.
- Create: `tests/module_integration/test_s4_3c_agente_router_facade.py` — AST guard and facade/router contracts.
- Modify: `tests/test_llm_provider_smoke.py` — patch internal adapter target rather than router private state.
- Modify: `tests/module_integration/test_facades_integration.py` only if its facade expectation needs the complete public DTO contract.
- Modify: `PLAN_ACTIVO.md` and `docs/IA_BITACORA.md` only after actual execution evidence exists.

### Task 1: Establish S4-3C boundary and HTTP contracts (RED)

**Files:**
- Create: `tests/module_integration/test_s4_3c_agente_router_facade.py`

**Interfaces:**
- Consumes: current `app/routers/agente.py`, `AgenteIaFacade` and current agent HTTP contracts.
- Produces: executable S4-3C requirements for Tasks 2–3.

- [ ] **Step 1: Write the AST guard**

Assert `agente.py` imports only `AgenteIaFacade` and public agent contracts for
agent business operations; it has no `app.models`, `app.services`, `*.internal`,
provider SDK or `os` imports, no `AgentOrchestrator` construction and no direct
ORM call.

- [ ] **Step 2: Write response/error contract tests**

Use facade doubles to verify that all current turn response keys flow unchanged
through `/mensaje`, and public session/provider availability exceptions map to
the current HTTP `503` strings/dictionary.

- [ ] **Step 3: Run RED**

Run: `.\\.venv\\Scripts\\pytest.exe tests/module_integration/test_s4_3c_agente_router_facade.py -v`

Expected: FAIL because the router currently imports the legacy service,
constructs `_orchestrator`, catches legacy exceptions and owns transcription.

### Task 2: Create public agent facade and text-turn adapter

**Files:**
- Modify: `app/agente_ia/api/contracts.py`
- Modify: `app/agente_ia/api/facade.py`
- Modify: `app/agente_ia/api/__init__.py`
- Modify: `app/agente_ia/internal/service.py`
- Modify: `app/routers/agente.py`
- Test: `tests/module_integration/test_s4_3c_agente_router_facade.py`

**Interfaces:**
- Consumes: `mensaje: str`, opaque authenticated user object, `db: Session`,
  optional `conversation_id`.
- Produces: `AgentTurnResponseDTO` containing every current `/mensaje` response
  field, and public `AgentSessionUnavailableError` /
  `AgentProviderUnavailableError` suitable for router-to-HTTP translation.

- [ ] **Step 1: Add complete frozen public turn contract**

Expand the DTO to retain `conversation_id`, `estado`, `respuesta`, `datos`,
`clarification`, `command_id`, `preview`, `resultado`, `idempotente` and
`tiempos`. Use copied mappings where needed so the facade does not leak the
legacy result object.

- [ ] **Step 2: Implement internal adaptation and exception translation**

Keep one reusable internal orchestrator instance. Catch legacy
`SessionStoreUnavailableError` and `LLMProviderUnavailableError` inside the
internal adapter and raise the public module errors carrying the exact existing
message/provider information. Measure and attach `tiempos.total_ms` as today.

- [ ] **Step 3: Expose and consume the facade**

`AgenteIaFacade.procesar_turno(...)` delegates to the adapter and returns the
complete DTO. `agente.py` calls it, serializes the DTO to the existing Pydantic
response model and maps only public agent errors to the existing HTTP `503`
responses.

- [ ] **Step 4: Verify text turns**

Run: `.\\.venv\\Scripts\\pytest.exe tests/test_llm_provider_smoke.py tests/test_agente_produccion.py tests/test_agente_rbac_reabastecer.py tests/module_integration/test_s4_3c_agente_router_facade.py -v`

Expected: PASS, including existing conversation, RBAC, 503 and response-shape
behavior.

### Task 3: Move mobile transcription to the facade

**Files:**
- Modify: `app/agente_ia/api/contracts.py`
- Modify: `app/agente_ia/api/facade.py`
- Modify: `app/agente_ia/internal/service.py`
- Modify: `app/routers/agente.py`
- Modify: `tests/test_llm_provider_smoke.py`
- Test: `tests/module_integration/test_s4_3c_agente_router_facade.py`

**Interfaces:**
- Consumes: `audio_bytes: bytes`, `filename: str | None`, `content_type: str | None`.
- Produces: frozen `AgentTranscriptionDTO(texto: str)`.

- [ ] **Step 1: Add transcription contract tests**

Test sub-100-byte audio, absent keys, Groq success, Groq failure followed by
Gemini success, both failures, and that no filesystem artifact is created.

- [ ] **Step 2: Implement `AgenteIaFacade.transcribir_audio(...)`**

Move provider configuration, calls, fallback ordering and safe error logging to
the internal service. The facade accepts primitives, returns
`AgentTranscriptionDTO`, and never persists bytes.

- [ ] **Step 3: Make the router HTTP-only**

The router reads the uploaded bytes once and passes bytes/name/MIME to the
facade, returning exactly `{ "texto": dto.texto }`. Remove direct environment,
Groq and Gemini handling from the router.

- [ ] **Step 4: Update patch targets and run focused tests**

Replace `app.routers.agente._orchestrator` patch paths with the internal
adapter's stable orchestrator location. Run the Task 2 command plus the new
transcription tests.

### Task 4: Regression, certification and handoff

**Files:**
- Modify: `PLAN_ACTIVO.md`
- Modify: `docs/IA_BITACORA.md`

- [ ] **Step 1: Run all agent and project gates**

Run: `.\\.venv\\Scripts\\pytest.exe tests/test_agente_produccion.py tests/test_agente_rbac_reabastecer.py tests/test_business_understanding_benchmark.py tests/test_llm_provider_smoke.py tests/integration/postgres/test_concurrencia_postgres.py tests/module_integration/test_s4_3c_agente_router_facade.py -v; .\\.venv\\Scripts\\pytest.exe tests -q --cov=app --cov-fail-under=80; .\\.venv\\Scripts\\coverage.exe report --include="app/pos_ventas/*" --fail-under=90; .\\.venv\\Scripts\\ruff.exe check app; .\\.venv\\Scripts\\lint-imports.exe; .\\.venv\\Scripts\\python.exe -m compileall -q app tests; git diff --check`

Expected: all commands exit `0`, no skips, coverage >=80% globally and >=90%
for POS.

- [ ] **Step 2: Record executed evidence and close S4-3**

Record actual RED/GREEN counts, benchmark result, coverage, SHA and CI run in
the active plan and IA bitácora. Mark S4-3C and its parent S4-3 only after CI
is green.

- [ ] **Step 3: Commit and certify**

```bash
git add app/agente_ia app/routers/agente.py tests/test_llm_provider_smoke.py tests/module_integration/test_facades_integration.py tests/module_integration/test_s4_3c_agente_router_facade.py PLAN_ACTIVO.md docs/IA_BITACORA.md
git commit -m "refactor(agent): route agent endpoints through facade"
git push origin main
```

Inspect GitHub Actions and make a separate documentation certification commit
only after both jobs succeed.

## Self-Review

- **Spec coverage:** Tasks 1–2 migrate text turns and failure semantics; Task 3
  moves voice fallback; Task 4 covers the high-risk regression/CI evidence.
- **Type consistency:** routers use only facade DTOs/public errors; provider,
  session and orchestration dependencies remain behind the internal adapter.
- **Review focus:** each risky external or response-shape condition has a named
  owning test.
- **Proportion:** the plan preserves existing agent logic rather than describing
  or rewriting it.
