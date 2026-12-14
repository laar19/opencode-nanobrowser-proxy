# Test models en Nanobrowser — 2026-12-14

- Petición directa del humano.
- Entorno: Chromium aislado (Playwright) con Nanobrowser 0.3.0 y su `options.html`.
- Proveedor: **OpenAI-compatible**.
- Base URL: `http://127.0.0.1:8080/v1`
- Modelo: `deepseek-v4.1-flash`
- Token local: configurado en el campo API key y guardado con **Save key** (no se copia aquí).
- Resultado exacto: `Connected. The model called the test tool (3823 ms). · reasons`
- Peticiones observadas en el proxy: `GET /v1/models` → 200 y `POST /v1/chat/completions` → 200.
- Hallazgo: si no se pulsa **Save key**, Test models envía las peticiones sin `Authorization` y el proxy devuelve `401 Invalid or missing proxy token`.
