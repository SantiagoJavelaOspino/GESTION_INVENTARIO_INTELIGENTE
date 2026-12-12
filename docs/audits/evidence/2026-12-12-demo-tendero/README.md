# Evidencia — Recorrido tendero por la interfaz (2026-12-12)

| Campo | Valor |
|---|---|
| Estado | **`PASS`** — `desktop-1280` y `mobile-360` (sesión iniciada) |
| Prueba | [`frontend/tests/demo/demo-tendero.spec.mjs`](../../../../frontend/tests/demo/demo-tendero.spec.mjs) · `npm --prefix frontend run test:demo` |
| Resultado | `2 passed (25.9s)`; además la suite móvil existente `tests/mobile` (pública + autenticada): `4 passed (14.1s)` |
| Entorno | Backend local `127.0.0.1:8000` con PostgreSQL 16 de prueba; Vite `127.0.0.1:5175` con proxy `/api` |
| Datos | Sintéticos: tienda «Minimercado El Huila Demo <tag>», correo `demo_<tag>@stress-tienda.com`; no se capturan tokens |

Verificaciones hechas por la prueba (no solo capturas):

| Paso | Comprobación |
|---|---|
| Registro | formulario `/registro` → redirección a `/dashboard`; se omite el onboarding de cuenta nueva |
| Producto | modal «Nuevo producto», stock 25 → la tarjeta muestra `25 uds` |
| Venta | carrito con 4 unidades = `$18.000`; mensaje «Venta registrada — Total: $18.000» |
| Stock | tras recargar, la tarjeta muestra `21 uds` |
| Dashboard | «Ventas hoy» = 1 · «Ingresos hoy» = `$18.000` |
| Logout | redirección a `/login`, `localStorage.access_token` = `null`, `GET /api/v1/me` sin token → `401` |

Defecto encontrado y corregido en esta corrida: crear producto desde la interfaz fallaba con
«Failed to fetch». `useProductos.crear()` llamaba a `POST /productos/` (barra final); el backend
respondía `307` hacia su propio origen, saltando el proxy, y el navegador bloqueaba la petición
por CORS. Se cambió la URL a `/productos` (ruta del contrato). La prueba falló antes del cambio
y pasa después.

| Proyecto | Captura | SHA-256 (16) | Bytes |
|---|---|---|---:|
| `desktop-1280` | [`01-registro.png`](./desktop-1280/01-registro.png) | `95ef17e8ba770049` | 35915 |
| `desktop-1280` | [`02-dashboard-inicial.png`](./desktop-1280/02-dashboard-inicial.png) | `bce2e304dc0d85e4` | 110305 |
| `desktop-1280` | [`02a-bienvenida.png`](./desktop-1280/02a-bienvenida.png) | `d33a133dea48626c` | 136058 |
| `desktop-1280` | [`03-producto-formulario.png`](./desktop-1280/03-producto-formulario.png) | `72cd6daa8c8976b2` | 67066 |
| `desktop-1280` | [`04-inventario-stock-25.png`](./desktop-1280/04-inventario-stock-25.png) | `1296c9459e0224d7` | 59940 |
| `desktop-1280` | [`05-carrito-4-unidades.png`](./desktop-1280/05-carrito-4-unidades.png) | `c90b46ac4eea27e7` | 63570 |
| `desktop-1280` | [`06-venta-registrada.png`](./desktop-1280/06-venta-registrada.png) | `3772c400ff8b27c2` | 58890 |
| `desktop-1280` | [`07-inventario-stock-21.png`](./desktop-1280/07-inventario-stock-21.png) | `d54e6df7348c4ed2` | 59842 |
| `desktop-1280` | [`08-dashboard-venta.png`](./desktop-1280/08-dashboard-venta.png) | `4d23d879e2e038fa` | 111489 |
| `desktop-1280` | [`09-logout-login.png`](./desktop-1280/09-logout-login.png) | `8b3388eee50b0953` | 27439 |
| `mobile-360` | [`01-registro.png`](./mobile-360/01-registro.png) | `50d5ffe924fa21f6` | 33240 |
| `mobile-360` | [`02-dashboard-inicial.png`](./mobile-360/02-dashboard-inicial.png) | `536e9534354306d3` | 50644 |
| `mobile-360` | [`02a-bienvenida.png`](./mobile-360/02a-bienvenida.png) | `78658a5ab03e2b47` | 50625 |
| `mobile-360` | [`03-producto-formulario.png`](./mobile-360/03-producto-formulario.png) | `663599fe8b6c30ae` | 30129 |
| `mobile-360` | [`04-inventario-stock-25.png`](./mobile-360/04-inventario-stock-25.png) | `9b2c7971478a9464` | 29599 |
| `mobile-360` | [`05-carrito-4-unidades.png`](./mobile-360/05-carrito-4-unidades.png) | `b1d172bc1370edfa` | 13543 |
| `mobile-360` | [`06-venta-registrada.png`](./mobile-360/06-venta-registrada.png) | `aaa79ac93bd1d486` | 9804 |
| `mobile-360` | [`07-inventario-stock-21.png`](./mobile-360/07-inventario-stock-21.png) | `feed7e1ca2ede879` | 29505 |
| `mobile-360` | [`08-dashboard-venta.png`](./mobile-360/08-dashboard-venta.png) | `52bddf25b0adb6c3` | 51353 |
| `mobile-360` | [`09-logout-login.png`](./mobile-360/09-logout-login.png) | `c2519100f3691084` | 23694 |
