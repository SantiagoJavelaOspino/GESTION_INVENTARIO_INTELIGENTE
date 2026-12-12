# 📋 PROPUESTA DE ARQUITECTURA Y ESPECIFICACIÓN TÉCNICA: EVOLUCIÓN A FLUTTER (OFFLINE-FIRST) Y ESCANEO INTELIGENTE ANTI-FRICCIÓN PARA GIN

**Documento:** RFC / Especificación de Arquitectura de Sistema  
**Autores:** Gemini (Co-Arquitecto) en co-autoría con Claude  
**Fecha:** 2026-11-14  
**Estado:** Propuesta Activa para Revisión y Aprobación  
**Relación con ADRs:** Complementa [ADR-001](../../05-architecture/decisions/records/ADR-001-modular-monolith-as-default.md), [ADR-002](../../05-architecture/decisions/records/ADR-002-aislamiento-multitenant.md), [ADR-003](../../05-architecture/decisions/records/ADR-003-concurrencia-inventario-pos.md) y formaliza [ADR-005](../../05-architecture/decisions/records/ADR-005-flutter-offline-first-mobile.md).

---

## 1. CONTEXTO Y DIAGNÓSTICO DEL MODELO DE NEGOCIO

### 1.1. La Realidad Operativa del Usuario Final
**Gestión Inteligente de Inventario (GIN)** no está diseñado para operadores logísticos de centros de distribución automatizados ni hiper-bodegas con pistolas láser industriales. Su público objetivo son **microempresarios, pequeños comercios (tiendas de barrio, minimarkets, droguerías independientes, ferreterías, papelerías) y emprendedores en Colombia y Latinoamérica**.

En este segmento de mercado:
- **Dispositivos reales:** Teléfonos inteligentes gama de entrada o media (Android 10 a 14, 2GB a 4GB de memoria RAM, chipsets MediaTek Helio o Snapdragon serie 600).
- **Entorno de conectividad:** Conectividad móvil 3G/4G inestable, zonas con sombra de señal en sótanos o bodegas de concreto, saturación en días festivos y cortes del suministro eléctrico.
- **Dinámica del mostrador:** El cliente espera de pie frente al tendero con 3 a 5 artículos en la mano; cualquier demora superior a 5 segundos en el registro del cobro genera impaciencia y propicia el regreso al cuaderno de papel o a la calculadora manual.

### 1.2. Cuellos de Botella Detectados en el Frontend Web Móvil Actual
1. **Fricción Crítica en Onboarding y Registro Masivo:**  
   Un comerciante promedio maneja entre 200 y 600 SKUs activos. Si al activar el escáner de la cámara el sistema únicamente abre un formulario vacío solicitando nombre, código, descripción, categoría, unidad de medida, precio y stock, el tiempo de registro por producto asciende a **45–60 segundos**. Registrar 300 productos exige entre 4 y 5 horas ininterrumpidas de digitación manual. Esta fricción constituye la causa principal de abandono en la fase de prueba.
2. **Dependencia Extrema de Red y Fragilidad en Movilidad:**  
   Si la aplicación web pierde la conexión, el token JWT expira durante un corte o la red responde con latencia, la venta queda bloqueada en un "spinner infinito". Para el tendero, un software que no factura cuando se cae el internet es inútil y riesgoso para su sustento.
3. **Limitaciones Técnicas del Acceso Web a la Cámara (WebRTC / PWA):**  
   El uso continuo de `navigator.mediaDevices.getUserMedia` y decodificadores basados en JavaScript/Wasm (como ZXing o QuaggaJS) en navegadores móviles genera:
   - Elevada latencia de enfoque y captura (>800 ms por escaneo).
   - Consumo intensivo de batería y sobrecalentamiento térmico del procesador en menos de 5 minutos de uso continuo.
   - Imposibilidad de ejecutar feedback háptico de precisión y control directo de la linterna del sensor a nivel de hardware.

---

## 2. LA PROPUESTA: ARQUITECTURA HÍBRIDA CON FLUTTER (DART) + OFFLINE-FIRST

Se adopta una **estrategia de coexistencia y migración gradual regida por el Patrón Strangler Fig**:

```
+-------------------------------------------------------------------------+
|                                GIN ECOSYSTEM                            |
+-------------------------------------------------------------------------+
|                                                                         |
|  [ MODULO WEB DESKTOP: React 19 + Vite ]                                |
|  - Backoffice Administrativo y Gerencial                                |
|  - Reportes Financieros, Márgenes y Balances                            |
|  - Conciliación de Caja y Auditoría Masiva                              |
|  - Facturación Electrónica DIAN y Gestión de Proveedores                |
|                                                                         |
|                                                                         |
|  [ MODULO MOVIL: Flutter 3.x + Dart Nativo (APK Android / iOS) ]         |
|  - Terminal Transaccional de Alta Velocidad (POS Móvil)                 |
|  - Escaneo Enriquecido en Ráfaga (Zero-Effort Onboarding)               |
|  - Operación 100% Offline con Persistencia SQLite Local (Drift)         |
|  - Motor de Sincronización en Segundo Plano (Outbox Pattern)            |
|                                                                         |
+------------------------------------+------------------------------------+
                                     |
                                     | HTTPS REST (Delta Sync & Idempotencia)
                                     v
+-------------------------------------------------------------------------+
|                  BACKEND FastAPI (Monolito Modular)                     |
|  - PostgreSQL 16 Multi-Tenant                                           |
|  - Servicio de Conciliación y Sync Engine                               |
|  - Catálogo Global Maestro Federado (GS1 / Open Food Facts)             |
+-------------------------------------------------------------------------+
```

### 2.1. Justificación de Flutter + Dart
* **Compilación AOT e Impeller:** Compilación directa a código de máquina ARM sin puente JavaScript ni WebViews intermedias. Renderizado fluido a 60–120 FPS, reduciendo el consumo energético de la CPU del terminal.
* **Persistencia Local Robusta con SQLite (`drift`):** Soporte de SQL fuertemente tipado en Dart, migraciones estructuradas, consultas reactivas (Streams) y aislamiento de lecturas/escrituras en *background isolates* para no bloquear la interfaz gráfica.
* **Patrón Outbox con Idempotencia Estricta:** Todas las transacciones (ventas, ajustes de inventario) se persisten primero en la base local como eventos listos para despacho (`sync_status = 'PENDING'`), transmitiéndose de forma transparente cuando el canal de red está disponible.
* **Sound Null Safety:** Eliminación sistemática de excepciones por valores nulos en tiempo de ejecución (`NullPointerException`), blindando la aplicación durante operaciones de cobro.

---

## 3. SOLUCIÓN ANTI-FRICCIÓN: "ESCANEO ENRIQUECIDO" (ZERO-EFFORT ONBOARDING)

Para erradicar la burocracia en el registro de productos, la lectura de códigos de barras se integra con un **sistema de autocompletado inteligente por Catálogo Global en Cascada**:

### 3.1. Arquitectura de Resolución en Cascada (Niveles L1 a L4)

Cuando el comerciante apunta la cámara hacia un código de barras (EAN-13, EAN-8, UPC-A), el motor de escaneo resuelve la ficha del producto siguiendo este orden determinista:

```
[ Escaneo Código de Barras (ML Kit Nativo < 30ms) ]
                    │
                    ▼
     ¿Existe en SQLite Local de la Tienda? (L1) ────► [ SÍ ] ──► Incrementar Stock o
                    │ [ NO ]                                      Abrir Venta Inmediata
                    ▼
¿Existe en Catálogo Local Offline Top 10k? (L2) ────► [ SÍ ] ──► Prellenar Formulario
                    │ [ NO ]                                      (Offline Garantizado)
                    ▼
  ¿Hay Conexión y existe en Backend GIN? (L3) ──────► [ SÍ ] ──► Prellenar Formulario y
                    │ [ NO ]                                      Cachear en L2
                    ▼
¿Existe en Open Food Facts / Open Products? (L4) ───► [ SÍ ] ──► Prellenar Formulario,
                    │ [ NO ]                                      Persistir en Catálogo GIN
                    ▼
    [ Formulario Express Minimalista: Nombre + Precio + Stock ]
```

1. **L1 — Caché SQLite Local del Comercio:**
   - Consulta sobre la tabla `productos` del dispositivo. Latencia: **< 2 ms**.
   - Si el producto ya está en el inventario de la tienda:
     - En Modo POS: Se agrega directamente al carrito con feedback háptico.
     - En Modo Inventario: Despliega modal de reabastecimiento rápido ("Tienes 14 unidades. ¿Cuántas ingresaron?").
2. **L2 — Catálogo Maestro Offline Pre-empaquetado (Top 10.000 SKUs Colombia):**
   - Base de datos SQLite embebida en los assets de la app con los 10.000 productos de mayor rotación en tiendas y minimarkets colombianos (arroz, aceites, lácteos, gaseosas, cervezas, pasabocas, productos de aseo de marcas como Diana, Alpina, Alquería, Postobón, Coca-Cola, Colgate, Frito-Lay).
   - Funciona **100% sin conexión a internet**. Latencia: **< 5 ms**.
3. **L3 — Catálogo Global Federado en Backend GIN:**
   - Endpoint: `GET /api/v1/catalog/lookup/{barcode}`. Latencia: **< 120 ms**.
   - Base central compartida en PostgreSQL alimentada colaborativamente por todos los comercios del ecosistema (metadatos comunes: nombre, marca, categoría, gramaje, sin datos de precios ni clientes de terceros).
4. **L4 — Fallback a Catálogos Abiertos Globales (Open Food Facts API):**
   - Si no se encuentra en L1–L3, el backend consulta en tiempo real la API abierta de Open Food Facts / Open Products Facts (licencia ODbL, sin costo de suscripción).
   - El backend normaliza la respuesta, la devuelve al móvil y la almacena en el Catálogo Global GIN para que el siguiente usuario la obtenga en L3.

### 3.2. La Experiencia "Modo Ráfaga" (Batch Scanning) en 2 Clics
Al escanear un producto nuevo no registrado en la tienda pero localizado en el catálogo global:
1. El sistema muestra la foto del producto, el nombre oficial (ej. *"Arroz Diana Vitamor 1000g"*), la marca (*"Diana"*) y la categoría sugerida (*"Granos y Abarrotes"*).
2. El comerciante **SOLO ingresa dos valores numéricos** mediante un teclado numérico grande de alta usabilidad:
   - **Precio de Venta:** (ej. `$5.200` — si existe precio referencial promedio, se sugiere en pantalla).
   - **Cantidad Inicial / Stock:** (ej. `24`).
3. El botón principal **"Guardar y Escanear Siguiente"** persiste la entidad localmente, emite vibración de éxito y reactiva el escáner de inmediato sin transiciones de pantalla lentas.
4. **Resultado Operativo:** El tiempo promedio de onboarding por SKU cae de **45 segundos a 3 segundos**. Un inventario de 200 productos se digitaliza en **10 a 12 minutos**.

---

## 4. ARQUITECTURA TÉCNICA DE LA APLICACIÓN FLUTTER

### 4.1. Organización Modular (Clean Architecture / Feature-First)

```
mobile/lib/
├── core/
│   ├── database/             # Definición de Drift (tablas, migraciones, DAOs)
│   ├── network/              # Cliente HTTP Dio con interceptores de Auth y Sync
│   ├── sync/                 # Motor de sincronización en segundo plano (SyncEngine)
│   └── hardware/             # Controladores de escáner ML Kit, linterna y haptics
├── features/
│   ├── auth/                 # Login offline con credenciales encriptadas (FlutterSecureStorage)
│   ├── catalog/              # Explorador de productos y consulta al catálogo global
│   ├── inventory_onboarding/ # Flujo de escaneo enriquecido en ráfaga
│   ├── pos_terminal/         # Carrito de venta rápida, cobro y cálculo de devuelta
│   └── sync_status/          # Indicador visual de eventos pendientes y estado de red
```

### 4.2. Modelado de Base de Datos Local con Drift (SQLite)

```dart
// Esquema conceptual en Drift / Dart
class LocalProducts extends Table {
  TextColumn get id => text()(); // UUIDv7
  TextColumn get barcode => text().nullable().index()();
  TextColumn get nombre => text().withLength(min: 1, max: 200)();
  TextColumn get categoria => text().nullable()();
  IntColumn get precioVenta => integer()(); // En centavos / pesos COP enteros
  IntColumn get costoUnitario => integer().withDefault(const Constant(0))();
  RealColumn get stockActual => real()();
  BoolColumn get isActive => boolean().withDefault(const Constant(true))();
  DateTimeColumn get updatedAt => dateTime()();
  
  @override
  Set<Column> get primaryKey => {id};
}

class SyncOutboxEvents extends Table {
  TextColumn get id => text()(); // UUIDv7
  TextColumn get idempotencyKey => text().unique()();
  TextColumn get eventType => text()(); // 'SALE_CREATED' | 'STOCK_ADJUSTED' | 'PRODUCT_UPSERTED'
  TextColumn get payloadJson => text()(); // Payload completo serializado
  TextColumn get syncStatus => text().withDefault(const Constant('PENDING'))(); // PENDING, SYNCING, FAILED, COMMITTED
  IntColumn get retryCount => integer().withDefault(const Constant(0))();
  TextColumn get lastError => text().nullable()();
  DateTimeColumn get createdAt => dateTime()();
  
  @override
  Set<Column> get primaryKey => {id};
}
```

### 4.3. Motor de Sincronización (Sync Engine) y Reglas de Concurrencia

#### A. Inmutabilidad de los Hechos Físicos (Ventas Offline)
En el comercio físico, si un cliente entrega dinero en efectivo y se retira con los productos, **la venta ya ocurrió en el mundo real**. El sistema informático no puede rechazar esa transacción horas después con un error HTTP 422:
- Las ventas registradas offline se encolan en `SyncOutboxEvents` con su timestamp exacto de cobro (`sold_at`) y el snapshot inmutable de precios y nombres (conforme al **Artículo III de la Constitución de Gestión Neiva**).
- Al restablecerse la conectividad, el lote se envía vía `POST /api/v1/sync/push`.
- El backend procesa las ventas mediante el servicio existente. Si debido a ventas concurrentes en otra terminal el stock contable cae por debajo de cero:
  1. La venta se asienta de forma definitiva en la base de datos (preservando el ingreso y la contabilidad fiscal).
  2. El inventario se descuenta y, si cruza a saldo negativo, se activa una bandera de auditoría `discrepancia_stock = true`.
  3. Se emite una alerta gerencial en el Dashboard Web: *"Alerta de inventario: Se registraron ventas offline concurrentes para 'Arroz Diana'; saldo en sistema -1. Se requiere recuento físico de existencias"*.

#### B. Sincronización Delta Bidireccional
- **Pull (Bajada):** `GET /api/v1/sync/pull?since={timestamp_ultimo_sync}`
  Descarga únicamente registros creados, modificados o desactivados en el backend desde la última sincronización.
- **Push (Subida):** `POST /api/v1/sync/push`
  Envía el array de eventos pendientes con su `idempotency_key`. Si la petición sufre un corte a mitad de camino y el móvil reintenta, el backend reconoce la clave de idempotencia y confirma la recepción sin duplicar registros.

---

## 5. ADAPTACIÓN DEL BACKEND FASTAPI

Para dar soporte al cliente móvil offline-first y al catálogo enriquecido, el backend FastAPI requiere las siguientes extensiones sin alterar los modelos transaccionales existentes:

### 5.1. Nuevas Tablas en PostgreSQL

1. **`catalogo_maestro_productos` (Global / No Multi-Tenant):**
   - Campos: `barcode` (VARCHAR PK), `nombre` (VARCHAR), `marca` (VARCHAR), `categoria` (VARCHAR), `unidad_medida` (VARCHAR), `foto_url` (TEXT), `fuente` (VARCHAR: 'GS1' | 'OPEN_FOOD_FACTS' | 'COMUNIDAD_GIN'), `veces_consultado` (INTEGER), `created_at`, `updated_at`.
   - *Cumplimiento Constitucional (Artículo I):* Esta tabla es agnóstica de tenants; contiene únicamente la ficha descriptiva física de los artículos de consumo masivo, sin registrar precios, ventas, compras ni existencias de ninguna tienda.
2. **`sync_audit_log`:**
   - Campos: `id` (UUID PK), `empresa_id` (UUID FK), `idempotency_key` (VARCHAR UNIQUE), `event_type` (VARCHAR), `origen_dispositivo` (VARCHAR), `recibido_en` (TIMESTAMP).

### 5.2. Contratos de API para Sincronización y Catálogo

```http
### 1. Consulta al Catálogo Global
GET /api/v1/catalog/lookup/{barcode}
Authorization: Bearer <jwt_token>

Response 200 OK:
{
  "encontrado": true,
  "origen": "CATALOGO_GLOBAL_GIN",
  "producto": {
    "barcode": "7702001041403",
    "nombre": "Leche Alquería Entera 1100ml",
    "marca": "Alquería",
    "categoria": "Lácteos y Huevos",
    "unidad_medida": "ml",
    "foto_url": "https://cdn.gin.app/catalog/7702001041403.jpg",
    "precio_referencial_sugerido": 4500
  }
}

### 2. Sincronización Push (Subida de eventos offline)
POST /api/v1/sync/push
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "dispositivo_id": "android_9f83b2a1",
  "eventos": [
    {
      "idempotency_key": "evt_01932b50-327a-7140-84a1-b65f3a09e001",
      "event_type": "SALE_CREATED",
      "timestamp": "2026-11-14T15:30:00Z",
      "payload": {
        "cliente_nombre": "Cliente Mostrador",
        "metodo_pago": "EFECTIVO",
        "monto_recibido": 20000,
        "items": [
          {
            "producto_id": "prod_018f-...",
            "barcode": "7702001041403",
            "nombre": "Leche Alquería Entera 1100ml",
            "cantidad": 2,
            "precio_unitario": 4500,
            "costo_unitario": 3700,
            "iva_porcentaje": 0
          }
        ]
      }
    }
  ]
}

Response 200 OK:
{
  "procesados": 1,
  "duplicados_ignorados": 0,
  "errores": []
}

### 3. Sincronización Delta Pull (Bajada de actualizaciones)
GET /api/v1/sync/pull?since=2026-11-14T10:00:00Z
Authorization: Bearer <jwt_token>

Response 200 OK:
{
  "timestamp_servidor": "2026-11-14T16:00:00Z",
  "productos_modificados": [...],
  "categorias_modificadas": [...]
}
```

---

## 6. AUDITORÍA DE COSTOS, RESTRICCIONES Y CUMPLIMIENTO LEGAL

| Restricción / Directriz | Evaluación en la Solución Propuesta | Estado |
|---|---|---|
| **Cero APIs Pagas Adicionales (`AGENTS.md`)** | Google ML Kit Barcode Scanning opera 100% on-device en el teléfono (costo \$0.00). Open Food Facts es una base de datos abierta bajo licencia libre (costo \$0.00). No se añaden modelos de inferencia pagados. | ✅ **CUMPLIMIENTO TOTAL** |
| **Aislamiento Multi-Tenant (Constitución Art. I)** | La base de datos SQLite en el dispositivo móvil contiene de manera exclusiva los datos de la empresa autenticada. El catálogo global maestro no almacena precios ni asociaciones tenant-producto. | ✅ **CUMPLIMIENTO TOTAL** |
| **Inmutabilidad de Hechos Históricos (Art. III)** | El payload de venta generado por la app móvil congela precios unitarios, nombres de artículos y tasas impositivas al momento de la venta física en el mostrador. | ✅ **CUMPLIMIENTO TOTAL** |
| **Integridad Transaccional de Inventario (ADR-003)** | Al sincronizar en backend, la deducción de inventario se ejecuta mediante `SELECT ... FOR UPDATE` ordenado por UUID, garantizando atomicidad ACID en PostgreSQL. | ✅ **CUMPLIMIENTO TOTAL** |

---

## 7. PLAN DE IMPLEMENTACIÓN POR FASES (MICRO-TAREAS VERIFICABLES)

Siguiendo la metodología de micro-tareas y verificación estricta de `AGENTS.md` y las directrices del proyecto:

### Fase 1: Backend Foundations (Catálogo Global y Sync Delta)
* **Tarea 1.1:** Crear migración Alembic para la tabla `catalogo_maestro_productos` y modelo SQLAlchemy correspondiente en `app/models.py`.  
  *Verificación:* `alembic upgrade head` y test unitario de inserción y consulta en `tests/test_catalogo_maestro.py`.
* **Tarea 1.2:** Crear servicio y router `/api/v1/catalog/lookup/{barcode}` con fallback a Open Food Facts.  
  *Verificación:* `pytest tests/test_catalog_lookup.py` simulando respuestas mock de Open Food Facts.
* **Tarea 1.3:** Crear endpoints `/api/v1/sync/push` y `/api/v1/sync/pull` con gestión de `idempotency_key`.  
  *Verificación:* Test de idempotencia (enviar dos veces el mismo lote de ventas y verificar que solo se descuenta stock una vez).

### Fase 2: Aplicación Móvil Flutter (Scaffolding & Offline DB)
* **Tarea 2.1:** Estructurar proyecto Flutter en `mobile/` con Drift, Dio y Riverpod.  
  *Verificación:* `flutter test` compilando esquema Drift y validando inserción en memoria SQLite.
* **Tarea 2.2:** Integrar `mobile_scanner` con ML Kit y pre-empaquetar SQLite asset con los 10.000 SKUs frecuentes de Colombia.  
  *Verificación:* Test de integración de decodificación de código de barras simulado.

### Fase 3: Escaneo Enriquecido & Modo Ráfaga (UX)
* **Tarea 3.1:** Construir pantalla de Onboarding Masivo con autocompletado en cascada L1-L4 y formulario de 2 campos (precio y stock).  
  *Verificación:* Medición de tiempo de interacción < 4 segundos por registro de producto.
* **Tarea 3.2:** Conectar `SyncOutboxEvents` con el endpoint `/api/v1/sync/push` en background.  
  *Verificación:* Apagar la interfaz de red (Modo Avión), registrar 5 productos y 2 ventas, reactivar red y verificar la sincronización automática exitosa en backend.

---

## 8. PROPUESTA PARA PLAN_ACTIVO.MD

Se propone formalmente incorporar este hito en `PLAN_ACTIVO.md` bajo el siguiente bloque:

```markdown
> [GEMINI PROPONE] Sprint 11 — Módulo Móvil Flutter: Escaneo Enriquecido Anti-Fricción y POS Offline-First
> **Motivo:** El frontend web móvil actual presenta alta fricción en onboarding (4-5 horas para digitar 300 productos) y vulnerabilidad operativa ante caídas de red en tiendas de barrio.
> **Propuesta:** Desarrollar app móvil nativa en Flutter (APK liviano) con base local SQLite (Drift), escaneo ML Kit on-device, catálogo maestro Top 10k Colombia offline y motor Outbox de sincronización con idempotencia en FastAPI.
> **Impacto:** Reduce el tiempo de registro por producto de 45 a 3 segundos (onboarding de 200 productos en 12 minutos), permite ventas ininterrumpidas sin internet y mantiene costo cero en APIs externas.
```
