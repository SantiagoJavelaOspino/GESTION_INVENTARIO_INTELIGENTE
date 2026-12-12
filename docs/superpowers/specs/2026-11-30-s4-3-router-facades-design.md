# Diseño S4-3 — Fachadas para los routers restantes

## Intención

Completar el cierre de arquitectura modular del MVP: los routers HTTP restantes
deben limitarse a autenticación, validación de entrada y traducción HTTP; la
lógica de negocio y las consultas ORM deben vivir detrás de la API pública de
su módulo. Los contratos HTTP existentes se conservan para no romper la web ni
las pruebas de regresión.

## Objetivos

- Eliminar de los routers `soporte`, `superadmin`, `agente`, `dashboard` y
  `reportes` las consultas ORM directas y los imports de `app.services` o de
  módulos `*.internal`.
- Devolver DTOs inmutables desde las fachadas; un router no recibe entidades
  ORM como contrato de negocio.
- Mantener los estados HTTP, RBAC, aislamiento de empresa, snapshots de ventas
  y comportamiento actual de los endpoints.
- Terminar con pruebas TDD RED → GREEN, regresiones dirigidas, suite completa,
  cobertura y CI verde.

## No objetivos

- No añadir funcionalidades de producto ni modificar el frontend.
- No cambiar los ADR aceptados, modelos, migraciones ni la política de tenancy.
- No retirar por adelantado `app/services/*`: cada servicio heredado se elimina
  o consolida solo cuando deje de tener consumidores legítimos.
- No cambiar proveedores externos de IA, STT, Redis ni las reglas de negocio
  del agente.

## Alternativas consideradas

1. **Un refactor único de los cinco routers.** Menos entregas, pero mezcla
   dominios y hace difícil localizar una regresión, especialmente en el agente.
2. **Tres bloques atómicos (elegida).** Aísla el CRM administrativo, las
   proyecciones de lectura y el agente de IA; cada bloque tiene pruebas y
   aceptación independiente.
3. **Prohibir imports sin mover la lógica.** Cumple superficialmente un lint,
   pero mantiene los routers como capa de negocio y no satisface ARC-03/ARC-08.

La opción 2 fue aprobada por el equipo el 2026-11-30.

## Diseño elegido

### S4-3A — Soporte y superadministración

- Extender `SoporteCrmFacade` y su servicio interno con creación, listado,
  detalle, respuesta de usuario, solicitud idempotente de upgrade, listado
  global y respuesta de superadmin. Los resultados se representan con DTOs
  inmutables; los routers los serializan al esquema HTTP vigente.
- Extender `AuthTenancyFacade` con las operaciones administrativas de empresa:
  listado con conteo de usuarios, actualización de trial, estado y plan, y
  desactivación lógica. Las validaciones de `PlanEmpresa` y los `404` se
  mantienen dentro del módulo de tenancy.
- `soporte.py` y `superadmin.py` conservan rutas, `response_model`, claves de
  superadministración y códigos HTTP actuales, pero no importan `models`,
  servicios ni internals, ni ejecutan consultas o mutaciones ORM directas. Como
  en S4-1/S4-2, pueden recibir `db: Session = Depends(get_db)` exclusivamente
  para entregarlo a la fachada.

### S4-3B — Dashboard y reportes

- Convertir `ReportesFacade` en la fuente real de proyecciones de dashboard,
  resumen financiero y exportación de ventas. El servicio interno usa los
  contratos públicos de inventario, ventas y tenancy cuando corresponda.
- Preservar snapshots de detalle de venta: ninguna proyección histórica lee
  `DetalleVenta.producto` ni presupone una relación ORM eliminada.
- La descarga de Excel admite filtros de ventas por `dia`, `semana`, `mes` y
  `anio`, con una fecha de referencia opcional interpretada en
  `America/Bogota`; sin filtro conserva el rango histórico de últimos 30 días.
  El archivo se genera bajo demanda y se transmite al navegador, sin
  persistir exportaciones temporales.
- `dashboard.py` y `reportes.py` se limitan a RBAC, verificación de que el
  `empresa_id` pertenece al usuario y conversión de DTOs a las respuestas
  actuales. La generación del libro Excel se trata como proyección del módulo
  de reportes, no como lógica del router.

### S4-3C — Agente IA

- Mover el puente al orquestador y los errores públicos necesarios a
  `agente_ia.internal`/`api`; `agente.py` invoca solamente
  `AgenteIaFacade` y conserva el contrato de mensajes, latencia y `503`.
- Mover también el fallback `POST /transcribir-audio` a la fachada: el router
  solo lee el archivo HTTP y delega bytes, nombre y MIME al módulo. Se conservan
  el orden Groq Whisper → Gemini → texto vacío, el contrato `{ "texto": ... }`
  y la ausencia de dependencias configuradas como respuesta vacía.
- El orquestador heredado, el proveedor LLM y el almacén de sesiones permanecen
  como detalles internos detrás de un adaptador de `agente_ia`; no se reescriben
  sus reglas conversacionales, idempotencia ni proveedores durante este bloque.
- Las pruebas que hoy parchean `app.routers.agente._orchestrator` se migran a
  parchear la fachada o una dependencia pública equivalente; no se conserva
  una importación prohibida solo para facilitar tests.
- El comportamiento de conversación, idempotencia, permisos Pro, sesión y
  proveedores LLM permanece sin cambios.

## Reglas transversales

- TDD: cada bloque empieza con una prueba arquitectónica RED que detecte
  imports prohibidos, acceso ORM en router y fuga de entidades ORM; solo luego
  se implementa la fachada.
- Las fachadas aceptan `Session` como dependencia técnica y devuelven DTOs. Los
  routers pueden recibir `db: Session = Depends(get_db)` exclusivamente para
  pasarlo a la fachada; nunca ejecutan `db.query`, `db.add`, `db.commit`,
  `db.delete`, `db.flush` ni `db.execute`.
- Los errores de dominio siguen siendo `HTTPException` mientras el contrato
  actual dependa de ellos; no se rediseña el API en este sprint.
- Tras cada bloque: Ruff, `lint-imports`, `compileall`, regresiones del dominio
  y `git diff --check`. Tras S4-3C: suite completa y cobertura >=80% global / >=90%
  en `app/pos_ventas/*`.

## Criterio de aceptación final de S4-3

Los cinco routers no contienen imports desde `app.services` ni `*.internal`,
no ejecutan consultas SQLAlchemy, conservan sus contratos HTTP, y la suite de
regresión más la CI completa están en verde. S4-4 podrá entonces convertir esta
regla en una prohibición automática de import-linter.
