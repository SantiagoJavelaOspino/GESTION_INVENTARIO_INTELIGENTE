# Matriz de Evidencia y Gobernanza — Cierre MVP Gestión Neiva (S4-6)

- **Fecha de corte:** 2026-12-12 (reemplaza el corte del 2026-11-27, conservado en el historial Git).
- **Repositorio:** `Tomasberserk/GESTION_INVENTARIO_INTELIGENTE`, rama `main`.
- **Fuentes de verdad:** código actual, comandos locales fechados (2026-12-12) y GitHub Actions Run [`#46940115549`](https://github.com/Tomasberserk/GESTION_INVENTARIO_INTELIGENTE/actions/runs/46940115549) (`20360ed`).
- **Preparación:** actualización asistida por IA (Claude) a partir de evidencia ejecutada en esta sesión; la revisión y la aprobación corresponden al equipo humano. Responsable documental original: Santiago Javela Ospino.

> **Regla de veracidad:** ningún control se declara `PASS` sin un comando reproducible, una corrida CI, un artefacto o una captura fechada. Lo no medido queda `PARTIAL`, `FAIL` o `NO VERIFICADO`, con su siguiente acción.

## 1. Convención de estados

| Estado | Criterio |
| :--- | :--- |
| **`PASS`** | Alineado con el código y respaldado por evidencia ejecutable o artefacto fechado. |
| **`PARTIAL`** | Implementado con brechas abiertas o evidencia solo parcial. |
| **`FAIL`** | Medido y fuera del umbral, o contradicción verificable con el código. |
| **`NO VERIFICADO`** | Sin evidencia ejecutable que confirme el resultado. |

## 2. Compuertas de calidad (S4-6, 2026-12-12)

| Control | Estado | Evidencia |
| :--- | :---: | :--- |
| Lint estático `ruff check app` | **`PASS`** | Local: `All checks passed!` · CI `#46940115549` |
| Fronteras modulares `lint-imports` (incluye regla `app.routers`) | **`PASS`** | Local: `Contracts: 8 kept, 0 broken.` · CI `#46940115549` |
| Migraciones `001`..`015`, cadena lineal y cabeza única | **`PASS`** | `tests/audit/test_s4_6_contract_evidence.py` |
| Rollback `upgrade head → downgrade -1 → upgrade head` (PostgreSQL 16) | **`PASS`** | Local 2026-12-12, termina en `015 (head)` |
| Suite pytest + concurrencia PostgreSQL | **`PASS`** | Local: **186 passed, 0 skipped** (160 s) · CI: 165 passed |
| Cobertura global ≥ 80 % | **`PASS`** | Local **84.29 %** ([`coverage.xml`](./evidence/2026-12-12-coverage.xml)) · CI 83.99 % |
| Cobertura `app/pos_ventas` ≥ 90 % | **`PASS`** | Local **97 %** · CI 95 % |
| Imagen Docker (`package`) | **`PASS`** | Local `docker build` OK · CI job `package` |
| Contrato OpenAPI vs `app.openapi()` | **`PASS`** | 0 diferencias no permitidas, 5 rutas operativas justificadas ([diff](./evidence/2026-12-12-openapi-diff.json)) |
| Frontend: build, FSM de voz, móvil 360 público y autenticado | **`PASS`** | Build 2395 módulos · Voice `4/4` · `tests/mobile` `4 passed` (local, autenticado) · CI público + Lighthouse `95/90/90` |
| Recorrido tendero por la interfaz (escritorio y móvil) | **`PASS`** | `npm --prefix frontend run test:demo` `2 passed`; 20 capturas ([índice](./evidence/2026-12-12-demo-tendero/README.md)) |
| NFR-01 carga Locust (checkout p95 < 300 ms, 50 usuarios) | **`PASS`** | p95 **87 ms**, 4456 peticiones, 0 fallos ([evidencia](./evidence/2026-12-12-locust-results.md)) |
| NFR-06 voz (STT + turno, p95 < 5 s) | **`FAIL`** | p95 **88.4 s**; Gemini ~50 s por audio, Groq Whisper sin configurar ([evidencia](./evidence/2026-12-12-stt-latency.md)) |
| Despliegue a producción (Render + Vercel por tag) | **`NO VERIFICADO`** | Pipeline listo; sin secretos ni tag `vX.Y.Z` (tarea humana) |
| NFR-04 uptime 99.5 % | **`NO VERIFICADO`** | Requiere despliegue y monitor externo |
| NFR-08 onboarding < 1 h por un tercero | **`NO VERIFICADO`** | Guía `10-devops/local-setup.md` sin cronometraje |

## 3. Estado por sección SDD

| Sección / Documento | Estado | Evidencia / observación |
| :--- | :---: | :--- |
| `00-sdd-guide.md` | **`PASS`** | Migraciones `001-015`, OpenAPI verificado, Gate 4 con estado real (`PARTIAL`). |
| `04-requirements/` | **`PASS`** *(trazabilidad)* / **`PARTIAL`** *(NFR)* | HU/BR/NFR mapeados; `BR-02/03/05` en `PASS` tras ADR-006; NFR-06 `FAIL`, NFR-04/08 `NO VERIFICADO`. |
| `05-architecture/` y ADRs | **`PASS`** | ADR-001..004 y ADR-006 `Accepted`; ADR-005 (Flutter) **propuesto, fuera del MVP**. Routers solo por fachadas (contrato `app.routers` KEPT). |
| `06-data/` | **`PASS`** | `DAT-03` cerrado en Sprint 3: 3 FKs internas, migraciones `014`/`015` reversibles. |
| `07-api/` | **`PASS`** | YAML ampliado con 19 rutas y forma corregida de `GET /productos`; comparador reproducible. |
| `10-devops/` | **`PASS`** *(CI/paquete)* / **`NO VERIFICADO`** *(deploy)* | CI `#46940115549`; deploy solo por tag, aún no ejecutado. |
| `11-quality/` | **`PASS`** | Estrategia con Locust, auditoría y recorrido UI; tabla de compuertas del 2026-12-12. |
| `13-operations/` | **`PASS`** *(métricas, probes)* / **`FAIL`** *(latencia voz)* | Métricas y probes `/health/live` y `/health/ready`; riesgo de bloqueo del bucle de eventos en voz documentado. |
| `docs/audits/GUIA_DEMO_TENDERO_MVP.md` | **`PASS`** | Estados actualizados con capturas fechadas. |
| `docs/audits/INFORME_CIERRE_MVP_2026-12-02.html` | **`PASS`** | Informe visual de sustentación enlazado a esta evidencia. |
| `docs/IA_BITACORA.md` | **`PASS`** | Intervención S4-6 registrada con comandos y resultados. |

## 4. Hallazgos de S4-6

| ID | Hallazgo | Acción |
| :--- | :--- | :--- |
| S46-01 | El YAML OpenAPI omitía 24 rutas y describía `GET /productos` como lista. | **Corregido** a mano; diff vacío. |
| S46-02 | Locust usaba rutas sin `/api/v1` y una ruta inexistente (`GET /productos/{empresa_id}`). | **Corregido**; prueba de auditoría impide regresión. |
| S46-03 | Crear producto desde la UI fallaba («Failed to fetch»): `POST /productos/` → `307` fuera del proxy → CORS. | **Corregido** en `useProductos.js`; cubierto por `test:demo`. |
| S46-04 | NFR-06 fuera de umbral: el proveedor tarda ~50 s en procesar audio. | **Abierto (humano):** configurar `GROQ_API_KEY` y repetir la medición. |
| S46-05 | Endpoints de voz `async` llaman al SDK de forma síncrona y bloquean el servidor durante la llamada. | **Abierto (propuesta):** `run_in_threadpool` + tiempo límite, con revisión humana. |
| S46-06 | El atajo determinista no reconoce «¿Cuántos productos tengo en el inventario?» (va al LLM). | **Abierto (propuesta):** ampliar frases de conteo con prueba unitaria. |

---

**Referencias cruzadas:** [`./INFORME_CIERRE_MVP_2026-12-02.html`](./INFORME_CIERRE_MVP_2026-12-02.html) · [`./GUIA_DEMO_TENDERO_MVP.md`](./GUIA_DEMO_TENDERO_MVP.md) · [`../IA_BITACORA.md`](../IA_BITACORA.md) · [`../../04-requirements/traceability-matrix.md`](../../04-requirements/traceability-matrix.md)
