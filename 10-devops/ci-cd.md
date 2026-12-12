# 10 — CI/CD Pipeline

## One artifact, one pipeline

The repository enforces static governance, module boundaries, migrations, automated QA, and
container packaging before any production release. No deployment runs on pull requests, `dev`, or
`main`; production deployment is triggered exclusively by semantic release tags (`vX.Y.Z`).

```mermaid
flowchart LR
    A[lint] --> B[boundary-check] --> C[test + frontend QA] --> D[package docker] --> E[deploy tag vX.Y.Z]
```

## Stages (`.github/workflows/ci.yml`)

| Stage / Job | Command / Action | Purpose / Failure condition |
|---|---|---|
| `lint` (`backend-and-governance`) | `ruff check app && python -m compileall -q app tests` | Catches syntax errors and style violations |
| `boundary-check` (`backend-and-governance`) | `lint-imports` | Fails if any module or router violates the 8 architectural contracts in `.importlinter` |
| `migrations` (`backend-and-governance`) | `alembic upgrade head && alembic current` (PostgreSQL 16) | Verifies schema migrations apply cleanly from empty DB |
| `test` (`backend-and-governance`) | `pytest tests/ -q --cov=app --cov-fail-under=80` + `coverage report --include="app/pos_ventas/*" --fail-under=90` + `python run_e2e_simulation.py` | Fails if any test fails, global coverage < 80%, `pos_ventas` coverage < 90%, or E2E simulation fails |
| `frontend-verify` | `npm ci`, `npm run test:voice`, `npm run build`, Playwright `360x800`, Lighthouse `>= 90` | Validates Voice FSM, SPA production build, mobile viewport, and accessibility |
| `package` | `docker build -t "gestion-neiva-api:${GITHUB_SHA::7}" .` | Depends on `backend-and-governance` and `frontend-verify`; validates the real `Dockerfile` build |
| `deploy` | `curl --fail -X POST` against `RENDER_DEPLOY_HOOK_URL` (appending `ref=${GITHUB_SHA}` with `?` or `&`) and `VERCEL_DEPLOY_HOOK_URL` | Runs **only** on `push` of semantic tags `v*.*.*` inside GitHub Environment `production`; pins Render to the certified tag SHA (paired with `autoDeployTrigger: off` in `render.yaml`) and fails explicitly if either secret is missing |

## Execution matrix

| Trigger | Executed jobs | Target environment |
|---|---|---|
| Pull Request (`main` / `dev`) | `backend-and-governance` + `frontend-verify` → `package` | Validation & Docker build only (**no deploy**) |
| Push to `main` or `dev` | `backend-and-governance` + `frontend-verify` → `package` | Validation & Docker build only (**no deploy**) |
| Push semantic tag `vX.Y.Z` (`v*.*.*`) | `backend-and-governance` + `frontend-verify` → `package` → `deploy` | `production` (Render FastAPI API + Vercel React SPA) |

## Public URLs and post-provisioning wiring

No public production URLs, deploy hooks, or secrets are hardcoded in Git. Once the Render API
service and Vercel SPA project are provisioned, wire them through environment configuration:

- **Vercel (Frontend SPA):** configure `VITE_API_URL` with the public Render API URL obtained upon creating the backend service.
- **Render (Backend API):** configure `FRONTEND_URL` and `CORS_ORIGINS` with the public Vercel URL obtained upon creating the frontend project.
- **Certified runs:** CI Run `#46940115549` (`20360ed`) passed backend, frontend and `package`; `deploy` was skipped as designed (push to `main`, not a tag). Local S4-6 rebuild of the image on 2026-12-12: `docker build` OK.
- **Deployment status:** not performed. Render, Vercel, domains and the `production` environment secrets remain a human task; no `vX.Y.Z` tag has been cut.
- **GitHub Environment `production`:** store `RENDER_DEPLOY_HOOK_URL` and `VERCEL_DEPLOY_HOOK_URL` as GitHub Secrets before cutting the first `vX.Y.Z` release tag.

---

**Related:** [`./local-setup.md`](./local-setup.md) · [`./environments.md`](./environments.md) · [`../05-architecture/boundary-enforcement.md`](../05-architecture/boundary-enforcement.md)
