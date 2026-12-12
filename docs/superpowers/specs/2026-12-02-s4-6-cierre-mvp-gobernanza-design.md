# Diseño S4-6 — Cierre MVP y paquete de sustentación gobernado

**Estado:** propuesta aprobada para planificación por el equipo humano el 2026-12-02.  
**Propósito:** cerrar el MVP con evidencia reproducible, honesta y ubicada en la sección SDD que le corresponde; no añadir funcionalidades de producto.

## Intención y criterio de éxito

El equipo necesita que la evaluación académica pueda recorrer una cadena verificable: requisito o criterio de gobernanza → comando o recorrido → resultado fechado → commit, artefacto o captura. El éxito no consiste en declarar que todo cumple: cualquier control sin evidencia queda `PARTIAL` o `NO VERIFICADO` con una explicación y siguiente acción concreta.

La salida de S4-6 es un paquete para sustentación que permite demostrar el estado final del MVP y distinguirlo de trabajo futuro (Flutter/offline-first, factory y despliegue real en proveedores).

## Alcance

### Incluido

1. Reconciliar documentación viva contra el repositorio y la CI certificada `#46940115549` (`20360ed`): calidad, cobertura, Docker, arquitectura modular, métricas y CI/CD.
2. Actualizar `00-sdd-guide.md`, `07-api/README.md`, `04-requirements/traceability-matrix.md`, `04-requirements/non-functional.md`, `13-operations/observability.md`, `docs/audits/MATRIZ_EVIDENCIA_GOBERNANZA.md` y documentos de calidad/operación que contengan estados o cifras obsoletas.
3. Comparar la especificación `07-api/contracts/openapi/openapi-spec.yaml` con `app.openapi()` mediante un diff reproducible de rutas, métodos, códigos y respuestas; cualquier diferencia se documenta o corrige de forma deliberada, nunca se sobrescribe automáticamente el contrato YAML.
4. Ejecutar y registrar evidencia fechada de rendimiento real: Locust para NFR-01 y, si hay proveedor/credenciales operables, una medición real de STT/voz para NFR-06. Nunca se inventarán percentiles.
5. Capturar evidencia humana con datos sintéticos del recorrido tendero, en escritorio y viewport móvil autenticado: registro → login → producto → venta → descuento de stock → dashboard/reporte → logout.
6. Consolidar los resultados en `docs/audits/`, incluida una versión HTML de informe de cierre para la sustentación, y registrar el uso de IA en `docs/IA_BITACORA.md`.
7. Al cerrar Sprint 4, archivar su bloque/evidencia en `docs/audits/planes-cerrados/` conforme a `AGENTS.md` y dejar `PLAN_ACTIVO.md` sin trabajo ya cerrado.

### Excluido

- Implementar Flutter/offline-first, activar `ADR-005`, factory o funcionalidades nuevas.
- Crear servicios, secretos, dominios, despliegues o tags de producción en Render/Vercel.
- Leer o publicar archivos `.env`, tokens, claves de proveedor, datos reales de tiendas o clientes.
- Convertir controles no medidos en `PASS`.

## Decisiones de diseño

| Tema | Decisión | Motivo |
|---|---|---|
| Fuente de verdad | Código actual, salida reproducible y CI `#46940115549`; no los informes históricos | Evita que números históricos contradigan el MVP certificado. |
| Estados de evidencia | Usar estrictamente `PASS`, `PARTIAL`, `FAIL`, `NO VERIFICADO` | Es la taxonomía de `MATRIZ_EVIDENCIA_GOBERNANZA.md`. |
| Rendimiento | Registrar p95, tasa de error, concurrencia, entorno y fecha; NFR-01 conserva su umbral documental hasta que el equipo lo cambie formalmente | Una métrica sin contexto no es defendible. |
| Voz/STT | Objetivo operativo vigente: p95 `< 5 s`, incluida red y proveedor; sin proveedor ejecutable permanece `NO VERIFICADO` | Recoge la decisión humana sin fabricar un benchmark. |
| ADRs | Documentar como aceptados ADR-001..004 y ADR-006; ADR-005 permanece fuera del MVP y no se presenta como aceptado mientras siga sin integrar | El archivo ADR-005 existente está fuera de alcance y sin publicar. |
| Migraciones | Documentar el estado real `001`..`015` y la evidencia existente de `upgrade → downgrade → upgrade` | El repositorio contiene quince versiones y las pruebas de migración ya ejercen reversibilidad; no se debe presentar como pendiente solo porque el job CI de migración muestre únicamente `upgrade head`. |
| Locust | Autorizado solo contra PostgreSQL y datos sintéticos de prueba | El equipo prohíbe cualquier carga contra una tienda real. |
| STT | Autorizada medición con audio sintético y proveedor ya configurado | Puede usar cuota existente; no se leerán ni registrarán secretos. |

## Ubicación de cada evidencia

| Evidencia | Ubicación gobernada | Resultado esperado |
|---|---|---|
| Estado SDD, fases y Gate 4 | `00-sdd-guide.md` | Gate 4 con estado real y enlace a evidencia final. |
| HU/BR/NFR y sus controles | `04-requirements/traceability-matrix.md` y `04-requirements/non-functional.md` | Referencias actuales a CI, pruebas, métricas y brechas; umbral STT p95 `<5 s` formalizado. |
| Contrato HTTP | `07-api/README.md` y `07-api/contracts/openapi/` | Resultado reproducible de comparación OpenAPI viva/especificada. |
| Pruebas, cobertura, Locust y demo | `11-quality/` y `docs/audits/` | Comandos, salida, contexto y artefactos fechados. |
| Métricas, probes y latencia STT | `13-operations/observability.md` | Semántica de métricas y resultados observados, sin PII. |
| CI/CD, Docker y deploy diferido | `10-devops/` | Run CI, package verde y aclaración de deploy solo por tag. |
| Informe para profesor | `docs/audits/INFORME_CIERRE_MVP_2026-12-02.html` | Resumen visual enlazado a evidencia primaria. |
| Trazabilidad de IA | `docs/IA_BITACORA.md` | Intervención, revisión humana y validaciones exactas. |
| Plan vigente/cerrado | `PLAN_ACTIVO.md` y luego `docs/audits/planes-cerrados/` | Sprint 4 archivado, no ocultado. |

## Secuencia de trabajo propuesta

1. **Inventario y contratos:** detectar deriva documental, enumerar migraciones/ADRs reales y automatizar la comparación OpenAPI sin reescribir el contrato ante discrepancias.
2. **Evidencia medible:** antes de Locust, ejecutar un smoke de registro, producto y venta contra un host compatible con las rutas sin prefijo `/api/v1` usadas por `tests/stress/locustfile.py`; solo después ejecutar carga con PostgreSQL de prueba. Medir voz/STT solo si la configuración ya existe y es operable sin exponer secretos. Registrar fallo o ausencia de proveedor de forma explícita.
3. **Evidencia de experiencia:** levantar el sistema, ejecutar el recorrido tendero con datos sintéticos y capturar escritorio/móvil autenticado. La interacción visual humana complementa, no reemplaza, pruebas automatizadas.
4. **Consolidación:** actualizar las secciones SDD, matriz de evidencia e informe HTML; ejecutar compuertas finales; archivar Sprint 4 y certificar cierre con CI.

## Criterios de salida

- Ninguna cifra de cobertura, migración, ADR, router, health, Docker o CI contradice código o Run `#46940115549`.
- OpenAPI tiene una comparación reproducible con la aplicación viva y cada diferencia se resuelve o se declara.
- Locust/STT presentan métricas reales con entorno/fecha o quedan honestamente como no verificables.
- La demo tendero contiene datos sintéticos y evidencia móvil autenticada.
- El informe HTML enlaza a la evidencia primaria y no sustituye la bitácora de IA.
- Todas las compuertas de calidad vuelven a pasar antes de cerrar el sprint; ningún archivo fuera de alcance se incluye en commits.

## Riesgos y dependencias humanas

- Locust, demo y prueba de voz requieren que PostgreSQL, backend y frontend estén disponibles; el benchmark STT además depende de un proveedor ya configurado.
- La grabación/captura es evidencia humana: la IA puede guiar y validar rutas, pero no debe afirmar que se grabó algo que no existe.
- El despliegue real sigue diferido hasta que el equipo configure Render, Vercel, dominios y GitHub Environment `production`.

