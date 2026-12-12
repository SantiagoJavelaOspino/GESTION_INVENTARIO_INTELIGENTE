"""Carga sintética para NFR-01 (POS checkout p95 < 300 ms con 50 usuarios concurrentes).

Solo contra un backend local con PostgreSQL de prueba. Cada usuario virtual registra su
propia tienda sintética (dominio ``stress-tienda.com``), crea 3 productos y luego mezcla
consultas con ventas. Ejecutar con ``scripts/run_s4_6_locust.ps1``, que valida el entorno.

Las rutas con identificadores se agrupan con ``name=`` para que las estadísticas por
endpoint sean comparables (``POST /api/v1/ventas/[empresa_id]`` es el checkout de NFR-01).
"""
import random
import uuid

from locust import HttpUser, between, task

API_PREFIX = "/api/v1"
CHECKOUT_NAME = f"{API_PREFIX}/ventas/[empresa_id]"


class UsuarioPOS(HttpUser):
    # Pausa aleatoria entre acciones: ritmo de un cajero atendiendo el mostrador.
    wait_time = between(1, 3)

    def on_start(self):
        self.productos = []
        self.empresa_id = None
        unique_id = uuid.uuid4().hex[:10]
        payload_registro = {
            "nombre_comercial": f"Tienda Stress {unique_id}",
            "nit_o_cedula": f"nit-{unique_id}",
            "email": f"user_{unique_id}@stress-tienda.com",
            "password": "StressPassword123!",
            "rol": "admin",
        }
        with self.client.post(
            f"{API_PREFIX}/auth/registro-completo", json=payload_registro, catch_response=True
        ) as response:
            if response.status_code != 201:
                response.failure(f"Registro {response.status_code}: {response.text[:200]}")
                return
            data = response.json()
            self.empresa_id = data["usuario"]["empresa_id"]
            self.client.headers.update({"Authorization": f"Bearer {data['access_token']}"})

        for i in range(1, 4):
            payload_producto = {
                "nombre": f"Producto Stress {i} {unique_id}",
                "codigo_barras": f"bar-{i}-{unique_id}",
                "precio_costo": round(random.uniform(500, 3000), 2),
                "precio_venta": round(random.uniform(3500, 8000), 2),
                "cantidad_actual": 100000,
                "unidad_medida": "unidad",
            }
            with self.client.post(f"{API_PREFIX}/productos", json=payload_producto, catch_response=True) as res:
                if res.status_code == 201:
                    self.productos.append(res.json()["id"])
                else:
                    res.failure(f"Producto {res.status_code}: {res.text[:200]}")

    @task(3)
    def ver_dashboard(self):
        if self.empresa_id:
            self.client.get(f"{API_PREFIX}/dashboard/{self.empresa_id}", name=f"{API_PREFIX}/dashboard/[empresa_id]")

    @task(4)
    def ver_inventario(self):
        if self.empresa_id:
            self.client.get(f"{API_PREFIX}/productos?page=1&limit=50", name=f"{API_PREFIX}/productos")

    @task(2)
    def ver_reportes_financieros(self):
        if self.empresa_id:
            self.client.get(
                f"{API_PREFIX}/reportes/financieros/{self.empresa_id}",
                name=f"{API_PREFIX}/reportes/financieros/[empresa_id]",
            )

    @task(3)
    def registrar_venta(self):
        """Checkout: 1 o 2 productos del carrito, cantidades de 1 a 3."""
        if not (self.empresa_id and self.productos):
            return
        elegidos = random.sample(self.productos, k=random.randint(1, min(2, len(self.productos))))
        payload_venta = {"detalles": [{"producto_id": p, "cantidad": random.randint(1, 3)} for p in elegidos]}
        with self.client.post(
            f"{API_PREFIX}/ventas/{self.empresa_id}", json=payload_venta, name=CHECKOUT_NAME, catch_response=True
        ) as res:
            if res.status_code != 201:
                res.failure(f"Venta {res.status_code}: {res.text[:200]}")
