"""S4-6 — Evidencia de contrato: comparador OpenAPI, migraciones y gobernanza.

Estas pruebas protegen los acuerdos de cierre del MVP:
- el comparador detecta rutas, métodos, códigos y esquemas faltantes;
- el comparador nunca escribe el contrato YAML;
- el contrato vigente coincide con la aplicación viva (diff vacío);
- la cadena de migraciones es lineal 001..015;
- ADR-005 no se presenta como aceptado.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "07-api" / "contracts" / "openapi" / "openapi-spec.yaml"
SCRIPT = ROOT / "scripts" / "verify_openapi_contract.py"

sys.path.insert(0, str(ROOT / "scripts"))

from verify_openapi_contract import compare_specs  # noqa: E402


def _live(paths: dict) -> dict:
    return {"openapi": "3.1.0", "paths": paths, "components": {"schemas": {}}}


def _spec(paths: dict, base: str = "/api/v1") -> dict:
    return {"openapi": "3.1.0", "servers": [{"url": base}], "paths": paths, "components": {"schemas": {}}}


def _op(codes: dict) -> dict:
    return {"responses": codes}


JSON_OBJ = {"description": "ok", "content": {"application/json": {"schema": {"type": "object"}}}}
JSON_ARR = {"description": "ok", "content": {"application/json": {"schema": {"type": "array", "items": {"type": "object"}}}}}


def test_identical_contracts_produce_empty_diff():
    live = _live({"/api/v1/productos": {"get": _op({"200": JSON_ARR})}})
    spec = _spec({"/productos": {"get": _op({"200": JSON_ARR, "401": {"description": "x"}})}})
    diff = compare_specs(live, spec)
    assert diff["missing_in_yaml"] == []
    assert diff["missing_in_live"] == []
    assert diff["method_mismatch"] == []
    assert diff["response_mismatch"] == []


def test_detects_route_missing_in_yaml_and_in_live():
    live = _live({"/api/v1/a": {"get": _op({"200": JSON_OBJ})}})
    spec = _spec({"/b": {"get": _op({"200": JSON_OBJ})}})
    diff = compare_specs(live, spec)
    assert diff["missing_in_yaml"] == ["/api/v1/a"]
    assert diff["missing_in_live"] == ["/api/v1/b"]


def test_detects_method_mismatch():
    live = _live({"/api/v1/a": {"get": _op({"200": JSON_OBJ}), "post": _op({"201": JSON_OBJ})}})
    spec = _spec({"/a": {"get": _op({"200": JSON_OBJ})}})
    diff = compare_specs(live, spec)
    assert diff["method_mismatch"] == [
        {"path": "/api/v1/a", "missing_in_yaml": ["post"], "missing_in_live": []}
    ]


def test_detects_status_code_and_schema_shape_mismatch():
    live = _live({"/api/v1/a": {"get": _op({"200": JSON_ARR, "422": JSON_OBJ})}})
    spec = _spec({"/a": {"get": _op({"201": JSON_ARR})}})
    diff = compare_specs(live, spec)
    assert diff["response_mismatch"][0]["path"] == "/api/v1/a"
    assert "200" in diff["response_mismatch"][0]["live_codes_missing_in_yaml"]
    assert "201" in diff["response_mismatch"][0]["yaml_success_codes_missing_in_live"]

    live2 = _live({"/api/v1/a": {"get": _op({"200": JSON_ARR})}})
    spec2 = _spec({"/a": {"get": _op({"200": JSON_OBJ})}})
    diff2 = compare_specs(live2, spec2)
    assert diff2["response_mismatch"][0]["schema_mismatch"] == {
        "200": {"live": "array<object>", "yaml": "object"}
    }


def test_allowed_differences_are_reported_separately():
    live = _live({"/metrics": {"get": _op({"200": JSON_OBJ})}})
    spec = _spec({})
    diff = compare_specs(live, spec, allowed={"/metrics": "operativo"})
    assert diff["missing_in_yaml"] == []
    assert diff["allowed_differences"] == [{"path": "/metrics", "reason": "operativo"}]


def test_script_never_writes_yaml_and_live_contract_matches(tmp_path):
    before = hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest()
    out = tmp_path / "diff.json"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    after = hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest()
    assert before == after, "El comparador no debe modificar openapi-spec.yaml"
    report = json.loads(out.read_text(encoding="utf-8"))
    for key in ("missing_in_yaml", "missing_in_live", "method_mismatch", "response_mismatch"):
        assert report[key] == [], f"{key}: {report[key]}"
    assert result.returncode == 0, result.stdout + result.stderr


def test_migration_chain_is_linear_001_to_015():
    versions = ROOT / "alembic" / "versions"
    files = sorted(p for p in versions.glob("[0-9][0-9][0-9]_*.py"))
    numbers = [int(p.name[:3]) for p in files]
    assert numbers == list(range(1, 16))
    revisions = {}
    for path in files:
        text = path.read_text(encoding="utf-8")
        rev = re.search(r"^revision\s*(?::\s*str)?\s*=\s*['\"]([^'\"]+)['\"]", text, re.M).group(1)
        down = re.search(r"^down_revision\s*(?::[^=]+)?=\s*(None|['\"]([^'\"]+)['\"])", text, re.M)
        revisions[rev] = None if down.group(1) == "None" else down.group(2)
    heads = set(revisions) - {d for d in revisions.values() if d}
    assert len(heads) == 1, f"Debe existir una única cabeza Alembic: {heads}"


@pytest.mark.parametrize("adr", ["ADR-001", "ADR-002", "ADR-003", "ADR-004", "ADR-006"])
def test_mvp_adrs_are_accepted(adr):
    records = ROOT / "05-architecture" / "decisions" / "records"
    path = next(records.glob(f"{adr}-*.md"))
    text = path.read_text(encoding="utf-8").lower()
    assert re.search(r"(estado|status)[^\n]*(aceptad|accepted)", text), path.name


def test_adr_005_is_not_presented_as_accepted():
    path = next((ROOT / "05-architecture" / "decisions" / "records").glob("ADR-005-*.md"))
    status_line = next(line for line in path.read_text(encoding="utf-8").splitlines() if "| Estado |" in line)
    assert "acept" not in status_line.lower()
