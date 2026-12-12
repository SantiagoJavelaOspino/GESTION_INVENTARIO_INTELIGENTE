# ADR-005 — Arquitectura Móvil Offline-First con Flutter y Sincronización Outbox

## Identificación

| Campo | Valor |
|---|---|
| Id | ADR-005 |
| Fecha | 2026-11-14 |
| Estado | Propuesto (En Revisión por Claude & Tech Lead) |
| Autores | Gemini (Co-Arquitecto) |
| Reemplaza a | Ninguno (Complementa ADR-001, ADR-002 y ADR-003) |

## Contexto

El perfil de usuario de **Gestión Inteligente de Inventario (GIN)** está compuesto por microempresarios y pequeños comercios (tiendas de barrio, minimarkets, ferreterías, bazares). La experiencia móvil actual basada en Web/PWA presenta tres cuellos de botella críticos:

1. **Fricción en Onboarding:** La digitación manual de 200 a 500 productos genera rechazo inmediato si el escáner solo abre un formulario en blanco.
2. **Dependencia de Red e Intermitencia:** Los microempresarios operan en zonas con baja señal celular o cortes de energía. Un "spinner de carga" durante el cobro detiene la venta y quiebra la confianza en el sistema.
3. **Limitación de Rendimiento en Cámara Web:** El acceso a la cámara vía APIs web (`getUserMedia`, WebRTC, BarcodeDetector) provoca sobrecalentamiento térmico del dispositivo móvil, latencia de enfoque y baja tasa de captura.

| Restricción | Fuente |
|---|---|
| Cero APIs de pago adicionales en esta etapa | `AGENTS.md`, `GEMINI.md` |
| Aislamiento Multi-Tenant estricto (Fuga Cero) | `Constitución Artículo I`, `ADR-002` |
| Inmutabilidad de los hechos históricos en ventas | `Constitución Artículo III` |
| Integridad de inventario y no sobreventa | `ADR-003`, `Constitución Artículo VI` |
| Coexistencia sin reescribir el backend existente | Patrón Strangler Fig |

## Decisión

**Decidimos:** Adoptar una **estrategia de coexistencia híbrida (Patrón Strangler Fig)**:
1. **Frontend Web Desktop (React 19 / Vite):** Se consolida exclusivamente como el panel gerencial, administrativo, contable y de analítica.
2. **App Móvil Nativa (Flutter / Dart):** Terminal transaccional de alta velocidad para el punto de venta móvil, registro masivo de inventario y consulta offline.
3. **Motor Offline-First con SQLite (`drift`):** La base de datos local actúa como *Single Source of Truth* (SSOT) para la operación diaria del cajero/dueño.
4. **Patrón Outbox con Idempotencia (UUIDv7):** Las transacciones offline se encolan localmente en `sync_outbox` y se sincronizan en segundo plano vía `POST /api/v1/sync/push`.
5. **Escaneo Enriquecido Anti-Fricción con ML Kit on-device y Catálogo Global:** Decodificación nativa <30ms y autocompletado en cascada L1-L4 (Local SQLite -> Catálogo Top 10k Colombia -> Catálogo Global GIN en Backend -> Open Food Facts) requiriendo solo 2 datos del comerciante: **Precio de venta** y **Cantidad inicial**.

## Alternativas evaluadas

| Alternativa | Pros | Contras | Veredicto |
|---|---|---|---|
| **Flutter + Drift (SQLite) + Outbox** | Rendimiento 60/120 FPS nativo (Impeller); soporte offline total; ML Kit on-device sin costo; Sound Null Safety | Requiere mantener codebase Dart separado para el cliente móvil | **Elegida** |
| React Native + WatermelonDB | Permite reutilizar algo de lógica React | Puente JS-Nativo con latencia en cámara; mayor consumo de batería en gama baja; ecosistema de plugins de escaneo más fragmentado | Rechazada |
| PWA Avanzada (Service Workers + IndexedDB) | Un solo codebase web | Acceso a cámara web deficiente en Android de gama baja; cuotas de almacenamiento volátiles en navegadores móviles; sin soporte nativo de haptics/escaneo continuo a 60fps | Rechazada |
| Mantener solo Web Desktop | Cero costo de desarrollo adicional | Pérdida de penetración en microcomercios de mostrador y ferias ambulantes | Rechazada |

## Consecuencias

| Tipo | Consecuencia |
|---|---|
| **Positiva** | Tiempo de onboarding para 200 productos reducido de 4 horas a ~12 minutos con escaneo en ráfaga. |
| **Positiva** | Operación ininterrumpida de ventas sin importar el estado de la conexión a internet. |
| **Positiva** | Cumplimiento estricto de la política de cero costo adicional en APIs externas (ML Kit on-device es gratuito; Open Food Facts es open data). |
| **Costo** | Se añade Dart/Flutter al ecosistema de tecnologías del proyecto (requiere pipeline CI/CD de compilación APK). |
| **Riesgo y Mitigación** | Discrepancias concurrentes de stock entre múltiples terminales offline: mitigado mediante modelo Append-Only para ventas (las ventas offline son hechos consumados físicos que nunca se rechazan; se auditan las discrepancias para reconciliación física sin bloquear la facturación). |
