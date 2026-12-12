"""Compara el contrato OpenAPI documentado con el esquema vivo de FastAPI (S4-6).

Uso:
    python scripts/verify_openapi_contract.py --output docs/audits/evidence/<fecha>-openapi-diff.json

Fuentes de solo lectura:
    - ``app.main.app.openapi()`` (contrato vivo)
    - ``07-api/contracts/openapi/openapi-spec.yaml`` (contrato documentado; servidor base ``/api/v1``)

Nunca escribe el YAML. Produce un JSON determinista con:
    missing_in_yaml, missing_in_live, method_mismatch, response_mismatch, allowed_differences

Reglas de normalización (deliberadas y documentadas en 07-api/README.md):
    * Las rutas del YAML se prefijan con la URL del primer ``servers``.
    * Todo código que declara la app viva debe estar en el YAML, salvo ``422``: FastAPI lo
      genera automáticamente para cualquier endpoint con validación de entrada.
    * Todo código de éxito (2xx) del YAML debe existir en la app viva. Los códigos de error
      adicionales del YAML (401, 403, 404, 409, 503...) se permiten porque los produce
      ``HTTPException`` y FastAPI no los declara en el esquema.
    * Para cada código compartido con cuerpo JSON se compara la *forma* del esquema
      (``object``, ``array<...>``, escalares), resolviendo ``$ref`` hacia sus componentes.
    * Las rutas operativas fuera de ``/api/v1`` se excluyen solo si están en
      ``allowed-differences.json`` con su justificación.

Código de salida: 0 si no hay diferencias no permitidas; 1 en caso contrario.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "07-api" / "contracts" / "openapi" / "openapi-spec.yaml"
ALLOWED_PATH = ROOT / "07-api" / "contracts" / "openapi" / "allowed-differences.json"
HTTP_METHODS = ("get", "post", "put", "patch", "delete")
FRAMEWORK_CODES = {"422"}


def _resolve(schema: dict | None, components: dict, depth: int = 0) -> dict | None:
    while schema and "$ref" in schema and depth < 20:
        name = schema["$ref"].rsplit("/", 1)[-1]
        schema = components.get(name, {})
        depth += 1
    return schema


def schema_shape(schema: dict | None, components: dict, depth: int = 0) -> str:
    """Devuelve una firma estructural estable del esquema (independiente de nombres)."""
    schema = _resolve(schema, components)
    if not schema or depth > 5:
        return "any"
    for key in ("anyOf", "oneOf"):
        if key in schema:
            shapes = sorted({schema_shape(s, components, depth + 1) for s in schema[key]} - {"null"})
            return shapes[0] if len(shapes) == 1 else "|".join(shapes)
    if "allOf" in schema and len(schema["allOf"]) == 1:
        return schema_shape(schema["allOf"][0], components, depth + 1)
    kind = schema.get("type")
    if isinstance(kind, list):
        kinds = sorted(set(kind) - {"null"})
        kind = kinds[0] if len(kinds) == 1 else "|".join(kinds)
    if kind == "array":
        return f"array<{schema_shape(schema.get('items'), components, depth + 1)}>"
    if kind is None and ("properties" in schema or "additionalProperties" in schema):
        return "object"
    if kind in ("integer", "number"):
        return "number"
    return kind or "any"


def _json_schema(response: dict) -> dict | None:
    content = (response or {}).get("content") or {}
    media = content.get("application/json")
    return media.get("schema") if media else None


def _operations(doc: dict, prefix: str = "") -> dict:
    ops = {}
    for path, item in (doc.get("paths") or {}).items():
        full = (prefix.rstrip("/") + path) if prefix else path
        ops[full] = {m: item[m] for m in HTTP_METHODS if m in item}
    return ops


def compare_specs(live: dict, spec: dict, allowed: dict | None = None) -> dict:
    allowed = allowed or {}
    base = ((spec.get("servers") or [{}])[0].get("url") or "")
    live_ops = _operations(live)
    spec_ops = _operations(spec, base)
    live_comp = (live.get("components") or {}).get("schemas") or {}
    spec_comp = (spec.get("components") or {}).get("schemas") or {}

    allowed_hits = [
        {"path": p, "reason": allowed[p]}
        for p in sorted(set(live_ops) ^ set(spec_ops))
        if p in allowed
    ]
    missing_in_yaml = sorted(p for p in set(live_ops) - set(spec_ops) if p not in allowed)
    missing_in_live = sorted(p for p in set(spec_ops) - set(live_ops) if p not in allowed)

    method_mismatch, response_mismatch = [], []
    for path in sorted(set(live_ops) & set(spec_ops)):
        lm, sm = set(live_ops[path]), set(spec_ops[path])
        if lm != sm:
            method_mismatch.append(
                {"path": path, "missing_in_yaml": sorted(lm - sm), "missing_in_live": sorted(sm - lm)}
            )
        for method in sorted(lm & sm):
            lres = live_ops[path][method].get("responses") or {}
            sres = spec_ops[path][method].get("responses") or {}
            live_codes = {str(c) for c in lres} - FRAMEWORK_CODES
            spec_codes = {str(c) for c in sres}
            missing_codes = sorted(live_codes - spec_codes)
            extra_success = sorted(c for c in spec_codes - {str(c) for c in lres} if c.startswith("2"))
            schema_mismatch = {}
            for code in sorted(live_codes & spec_codes):
                lsch, ssch = _json_schema(lres[code]), _json_schema(sres[code])
                if lsch is None or ssch is None:
                    continue
                lshape, sshape = schema_shape(lsch, live_comp), schema_shape(ssch, spec_comp)
                if "any" in (lshape, sshape):
                    continue
                if lshape != sshape:
                    schema_mismatch[code] = {"live": lshape, "yaml": sshape}
            if missing_codes or extra_success or schema_mismatch:
                response_mismatch.append(
                    {
                        "path": path,
                        "method": method,
                        "live_codes_missing_in_yaml": missing_codes,
                        "yaml_success_codes_missing_in_live": extra_success,
                        "schema_mismatch": schema_mismatch,
                    }
                )

    return {
        "missing_in_yaml": missing_in_yaml,
        "missing_in_live": missing_in_live,
        "method_mismatch": method_mismatch,
        "response_mismatch": response_mismatch,
        "allowed_differences": allowed_hits,
    }


def load_live_openapi() -> dict:
    # Base efímera solo para importar la app; no se ejecutan consultas.
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
    os.environ.setdefault("SECRET_KEY", "openapi-contract-check-only")
    sys.path.insert(0, str(ROOT))
    from app.main import app  # noqa: PLC0415

    return app.openapi()


def main(argv: list[str] | None = None) -> int:
    import yaml  # noqa: PLC0415

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True, help="Ruta del JSON de diferencias")
    args = parser.parse_args(argv)

    spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
    allowed = json.loads(ALLOWED_PATH.read_text(encoding="utf-8")) if ALLOWED_PATH.exists() else {}
    live = load_live_openapi()
    diff = compare_specs(live, spec, allowed.get("paths", {}))
    report = {
        "spec": SPEC_PATH.relative_to(ROOT).as_posix(),
        "live_openapi_version": live.get("openapi"),
        "spec_openapi_version": spec.get("openapi"),
        "live_operations": sum(len(v) for v in _operations(live).values()),
        **diff,
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

    problems = sum(len(diff[k]) for k in ("missing_in_yaml", "missing_in_live", "method_mismatch", "response_mismatch"))
    print(f"OpenAPI diff -> {out} | diferencias no permitidas: {problems} | permitidas: {len(diff['allowed_differences'])}")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
