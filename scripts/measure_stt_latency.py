"""S4-6 / NFR-06: latencia real de voz (STT + turno del agente) con audio sintético.

Uso (backend LOCAL ya levantado con PostgreSQL de prueba):
    python scripts/measure_stt_latency.py --base-url http://127.0.0.1:8000 --samples 10 \
        --output docs/audits/evidence/<fecha>-stt-latency.json [--server-log <log de uvicorn>]

- Genera en un directorio temporal una frase en español con la voz SAPI instalada (Windows)
  y la borra en ``finally`` tras cada muestra; no guarda audio.
- Crea una tienda sintética (trial Pro) y mide, con reloj monótono, cada
  ``POST /api/v1/agente/transcribir-audio`` seguido de ``POST /api/v1/agente/mensaje`` con
  el texto transcrito (consulta de solo lectura, sin efectos sobre inventario).
- Usa el proveedor ya configurado en el backend; este script no lee variables de entorno
  ni archivos ``.env``. Cualquier texto de error se redacta antes de guardarse.
- Umbral vigente: p95 total < 5 s (incluye red y proveedor).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

THRESHOLD_SECONDS = 5.0
PHRASE = "Cuantos productos tengo en el inventario"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

_REDACTIONS = [
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]+"),
    re.compile(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+"),
    re.compile(r"gsk_[A-Za-z0-9]{8,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(api[_-]?key|token|secret)\s*[=:]\s*\S+", re.I),
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
]


def percentile(values: list[float], pct: float) -> float:
    """Percentil por rango más cercano (nearest-rank)."""
    if not values:
        raise ValueError("percentile() requiere al menos un valor")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def redact(text: str) -> str:
    for pattern in _REDACTIONS:
        text = pattern.sub("[REDACTED]", text)
    return text[:300]


def classify(ok_p95: float | None, ok_count: int, total: int, threshold: float = THRESHOLD_SECONDS) -> str:
    """Estado NFR-06: sin muestras completas -> NO VERIFICADO; p95 fuera de umbral -> FAIL;
    dentro de umbral pero con muestras fallidas -> PARTIAL; todo completo y en umbral -> PASS."""
    if not ok_count or ok_p95 is None:
        return "NO VERIFICADO"
    if ok_p95 >= threshold:
        return "FAIL"
    return "PASS" if ok_count == total else "PARTIAL"


def run_samples(
    make_audio: Callable[[Path], Path],
    transcribe: Callable[[Path], dict],
    n: int,
    workdir: Path | None = None,
) -> list[dict]:
    """Ejecuta ``n`` muestras; cada audio vive en su propio directorio temporal y se borra siempre."""
    samples = []
    for index in range(n):
        tmp = Path(tempfile.mkdtemp(prefix="gin-stt-", dir=workdir))
        try:
            audio = make_audio(tmp)
            start = time.monotonic()
            try:
                result = dict(transcribe(audio))
            except Exception as exc:  # proveedor/red: se registra redactado, no se propaga
                result = {"status": "error", "error": redact(f"{type(exc).__name__}: {exc}")}
            result["seconds"] = round(time.monotonic() - start, 4)
            result["sample"] = index + 1
            samples.append(result)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return samples


def make_spanish_wav(directory: Path) -> Path:
    path = directory / "muestra.wav"
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$v=$s.GetInstalledVoices()|Where-Object{$_.VoiceInfo.Culture.Name -like 'es-*'}|Select-Object -First 1;"
        "if(-not $v){throw 'Sin voz es-* instalada'};"
        "$s.SelectVoice($v.VoiceInfo.Name);"
        f"$s.SetOutputToWaveFile('{path}');$s.Speak('{PHRASE}');$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, capture_output=True, timeout=60)
    if not path.exists() or path.stat().st_size < 1000:
        raise RuntimeError("No se generó el audio sintético")
    return path


def _provider_markers(server_log: Path | None) -> dict:
    """Cuenta solo categorías de eventos STT del log del backend; nunca copia su texto."""
    if not server_log or not server_log.exists():
        return {"available": False}
    text = server_log.read_text(encoding="utf-8", errors="ignore")
    return {
        "available": True,
        "groq_whisper_ok": text.count("TRANSCRIPTION_RESULT (Groq Whisper)"),
        "gemini_ok": len(re.findall(r"TRANSCRIPTION_RESULT \(.*Gemini", text)),
        "groq_not_configured": text.count("Groq no configurado"),
        "provider_errors": len(re.findall(r"\[VOICE-STT\] ERROR", text)),
    }


def main(argv: list[str] | None = None) -> int:
    import httpx  # noqa: PLC0415

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--output", required=True)
    parser.add_argument("--server-log", type=Path)
    args = parser.parse_args(argv)

    if urlparse(args.base_url).hostname not in LOCAL_HOSTS:
        parser.error("Solo se permite un backend local")

    client = httpx.Client(base_url=args.base_url, timeout=60)
    uid = uuid.uuid4().hex[:10]
    reg = client.post(
        "/api/v1/auth/registro-completo",
        json={
            "nombre_comercial": f"Tienda Voz {uid}",
            "nit_o_cedula": f"voz-{uid}",
            "email": f"voz_{uid}@stress-tienda.com",
            "password": "VozPassword123!",
            "rol": "admin",
        },
    )
    reg.raise_for_status()
    client.headers["Authorization"] = f"Bearer {reg.json()['access_token']}"

    def voice_turn(audio: Path) -> dict:
        t0 = time.monotonic()
        with audio.open("rb") as fh:
            stt = client.post("/api/v1/agente/transcribir-audio", files={"audio": ("muestra.wav", fh, "audio/wav")})
        stt_s = time.monotonic() - t0
        out = {"stt_http": stt.status_code, "stt_seconds": round(stt_s, 4)}
        texto = stt.json().get("texto", "") if stt.status_code == 200 else ""
        out["transcript_chars"] = len(texto)
        out["transcript_matches"] = "producto" in texto.lower()
        if stt.status_code != 200 or not texto:
            out["status"] = "stt_empty" if stt.status_code == 200 else "stt_error"
            out["error"] = redact(stt.text) if stt.status_code != 200 else "Transcripción vacía (proveedor no disponible)"
            return out
        t1 = time.monotonic()
        turn = client.post("/api/v1/agente/mensaje", json={"mensaje": texto})
        out["turn_http"] = turn.status_code
        out["turn_seconds"] = round(time.monotonic() - t1, 4)
        out["status"] = "ok" if turn.status_code == 200 else "turn_error"
        if turn.status_code != 200:
            out["error"] = redact(turn.text)
        return out

    started = datetime.now()
    samples = run_samples(make_spanish_wav, voice_turn, args.samples)
    ok = [s for s in samples if s.get("status") == "ok"]
    stt_ok = [s["stt_seconds"] for s in samples if s.get("stt_http") == 200 and s.get("transcript_chars")]
    report = {
        "nfr": "NFR-06",
        "threshold_p95_seconds": THRESHOLD_SECONDS,
        "date": started.isoformat(timespec="seconds"),
        "base_url": args.base_url,
        "phrase": PHRASE,
        "samples_requested": args.samples,
        "outcomes": {k: sum(1 for s in samples if s.get("status") == k) for k in sorted({s.get("status") for s in samples})},
        "p95_stt_seconds": percentile(stt_ok, 95) if stt_ok else None,
        "p95_total_seconds": percentile([s["seconds"] for s in ok], 95) if ok else None,
        "max_total_seconds": max((s["seconds"] for s in ok), default=None),
        "provider_markers": _provider_markers(args.server_log),
        "samples": samples,
        "audio_retained": False,
    }
    report["status"] = classify(report["p95_total_seconds"], len(ok), len(samples))

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"NFR-06 {report['status']} | p95 total={report['p95_total_seconds']} s | "
        f"p95 STT={report['p95_stt_seconds']} s | resultados={report['outcomes']} -> {out}"
    )
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
