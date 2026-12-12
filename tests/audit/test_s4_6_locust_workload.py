"""S4-6 — La carga Locust (NFR-01) debe ejercer rutas reales del contrato /api/v1.

Inspección estática del locustfile: cada llamada ``self.client.<método>(...)`` debe usar el
prefijo ``/api/v1`` y corresponder a una operación existente en ``app.openapi()``. Así la
prueba de carga no mide redirecciones ni 404 por rutas obsoletas.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from app.main import app

LOCUSTFILE = Path(__file__).resolve().parents[1] / "stress" / "locustfile.py"


def _requests() -> list[tuple[str, str]]:
    tree = ast.parse(LOCUSTFILE.read_text(encoding="utf-8"))
    prefix = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "API_PREFIX" for t in node.targets):
            prefix = ast.literal_eval(node.value)
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        owner = node.func.value
        if not (isinstance(owner, ast.Attribute) and owner.attr == "client"):
            continue
        if node.func.attr not in {"get", "post", "put", "patch", "delete"} or not node.args:
            continue
        arg = node.args[0]
        if isinstance(arg, ast.Constant):
            path = arg.value
        elif isinstance(arg, ast.JoinedStr):
            parts = []
            for value in arg.values:
                if isinstance(value, ast.Constant):
                    parts.append(value.value)
                elif getattr(value.value, "id", None) == "API_PREFIX":
                    parts.append(prefix or "{API_PREFIX}")
                else:
                    parts.append("{param}")
            path = "".join(parts)
        else:
            pytest.fail(f"Ruta no literal en línea {node.lineno}")
        found.append((node.func.attr, path.split("?", 1)[0]))
    return found


def test_locustfile_declares_api_v1_prefix_and_makes_requests():
    requests = _requests()
    assert requests, "El locustfile no hace peticiones"
    assert all(path.startswith("/api/v1/") for _, path in requests), requests


def test_every_locust_request_targets_a_live_operation():
    live = app.openapi()["paths"]
    patterns = {
        (method, re.compile("^" + re.sub(r"\{[^}]+\}", r"[^/]+", path) + "$"))
        for path, item in live.items()
        for method in item
    }
    for method, path in _requests():
        concrete = path.replace("{param}", "00000000-0000-0000-0000-000000000000")
        assert any(m == method and rx.match(concrete) for m, rx in patterns), f"{method.upper()} {path} no existe"


def test_workload_uses_synthetic_data_only():
    source = LOCUSTFILE.read_text(encoding="utf-8")
    assert "stress-tienda" in source
    assert "@gmail" not in source and "@hotmail" not in source
