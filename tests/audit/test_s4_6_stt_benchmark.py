"""S4-6 — Utilidades del benchmark STT (NFR-06): percentil, redacción y limpieza de audio."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from measure_stt_latency import classify, percentile, redact, run_samples  # noqa: E402


def test_classify_never_softens_a_threshold_breach():
    assert classify(88.4, 6, 10) == "FAIL"
    assert classify(5.0, 10, 10) == "FAIL"
    assert classify(1.2, 10, 10) == "PASS"
    assert classify(1.2, 7, 10) == "PARTIAL"
    assert classify(None, 0, 10) == "NO VERIFICADO"


def test_percentile_nearest_rank():
    values = [float(v) for v in range(1, 21)]  # 1..20
    assert percentile(values, 95) == 19.0
    assert percentile(values, 50) == 10.0
    assert percentile([4.2], 95) == 4.2
    with pytest.raises(ValueError):
        percentile([], 95)


def test_redact_removes_tokens_keys_and_emails():
    text = (
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def api_key=gsk_ABCDEF1234567890XYZ "
        "AIzaSyA1234567890abcdefghijklmnopqrstuv user smoke_1@stress-tienda.com"
    )
    out = redact(text)
    assert "eyJhbGci" not in out
    assert "gsk_ABCDEF" not in out
    assert "AIzaSy" not in out
    assert "stress-tienda.com" not in out
    assert "[REDACTED]" in out


def test_audio_is_deleted_after_success(tmp_path):
    created = []

    def make_audio(directory: Path) -> Path:
        path = directory / "sample.wav"
        path.write_bytes(b"RIFF" + b"\0" * 200)
        created.append(path)
        return path

    samples = run_samples(make_audio, lambda path: {"status": 200, "text": "dos gaseosas"}, n=3, workdir=tmp_path)
    assert len(samples) == 3
    assert all(s["status"] == 200 and s["seconds"] >= 0 for s in samples)
    assert created and not any(p.exists() for p in created)
    assert list(tmp_path.iterdir()) == []


def test_audio_is_deleted_and_error_redacted_on_provider_failure(tmp_path):
    def make_audio(directory: Path) -> Path:
        path = directory / "sample.wav"
        path.write_bytes(b"RIFF" + b"\0" * 200)
        return path

    def failing(path):
        raise RuntimeError("quota exceeded for key gsk_SECRET1234567890ABCDEF")

    samples = run_samples(make_audio, failing, n=2, workdir=tmp_path)
    assert [s["status"] for s in samples] == ["error", "error"]
    assert all("gsk_SECRET" not in s["error"] for s in samples)
    assert list(tmp_path.iterdir()) == []
