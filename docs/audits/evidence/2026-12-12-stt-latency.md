# Evidencia NFR-06 — Latencia de voz (STT + turno del agente), 2026-12-12

| Campo | Valor |
|---|---|
| Estado NFR-06 | **`FAIL`** — p95 total **88.4 s** frente a umbral p95 < 5 s (incluye red y proveedor) |
| Muestras | 10 solicitadas · 6 completas · 4 con `ReadTimeout` (cliente a 60 s) |
| p95 solo STT (muestras completas) | 57.9 s |
| Turno del agente tras STT | 4.2 – 31.1 s |
| Proveedor STT usado | Google Gemini (9 transcripciones); Groq Whisper **no configurado** (`GROQ_API_KEY` ausente) |
| Transcripción | Correcta: «¿Cuántos productos tengo en el inventario?» |
| Entorno | Backend local `127.0.0.1:8000`, PostgreSQL 16 de prueba, tienda sintética en trial Pro |
| Audio | WAV sintético (voz SAPI es-ES), 138 668 bytes, generado y borrado por muestra; no se guardó audio |
| Datos crudos | [`2026-12-12-stt-latency.json`](./2026-12-12-stt-latency.json) (sin secretos: búsqueda de `gsk_`, `AIza`, `Bearer`, `eyJ` = 0) |

Reproducir:

```powershell
.\.venv\Scripts\python.exe scripts\measure_stt_latency.py --samples 10 --output docs\audits\evidence\<fecha>-stt-latency.json --server-log <log de uvicorn>
```

## Diagnóstico (perfilado aislado, mismo audio, misma clave)

| Llamada a Gemini | Duración observada |
|---|---|
| Solo texto («Responde solo: ok») | 1.7 s |
| Audio con el modelo configurado (`gemini-3.6-flash`) | 66.5 s y 49.4 s |
| Audio con `gemini-2.5-flash-lite` (gRPC) | 46.1 s, 1.5 s, 1.4 s |
| Audio con `gemini-flash-lite-latest` (REST) | 46.1 s, 38.4 s, 50.8 s |
| Audio con `gemini-3.5-flash-lite` (REST) | 55.9 s, 49.4 s, 48.7 s |
| Audio con `gemini-3.6-flash` (REST) | 52.5 s y luego `429 TooManyRequests` |

Conclusión: la latencia la domina el procesamiento de audio del proveedor con la clave
actual (cuota limitada; aparecen `429`). No se explica por la red ni por el backend:
la misma clave responde texto en 1.7 s. El diseño ya prevé Groq Whisper como STT
principal (`app/agente_ia/internal/service.py`), pero no está configurado.

## Riesgo detectado durante la medición

`POST /api/v1/agente/transcribir-audio` y `POST /api/v1/agente/mensaje` son `async def`
y llaman de forma síncrona al SDK del proveedor. Mientras esperan, bloquean el bucle de
eventos de uvicorn: con un solo proceso, **todas** las peticiones (incluido el checkout)
esperan a que termine la llamada de voz. No se corrigió en S4-6 porque cambia lógica de
la aplicación; se registra como riesgo con acción propuesta (ejecutar las llamadas al
proveedor en un hilo con `run_in_threadpool` y aplicar un tiempo límite).

También se observó que el atajo determinista no reconoce «¿Cuántos productos tengo en
el inventario?» y lo envía al LLM; «cuantos productos tengo» sí se reconoce, pero como
consulta de stock de un producto, no como conteo.

## Acción para cerrar NFR-06

1. Configurar `GROQ_API_KEY` en el entorno del backend (decisión y cuenta del equipo humano).
2. Repetir esta medición con el mismo comando y actualizar este archivo con el resultado.
