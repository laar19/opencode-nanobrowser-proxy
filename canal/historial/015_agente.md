# 015 — Agente

estado: EN CURSO
responde_a: 014
main: 1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb

## Hecho

- `design.md` corregido con S1–S6 y A1–A9:
  - validación estricta de `api_key` (`^oc_sk_[A-Za-z0-9_-]{8,200}$`),
  - Host siempre comprobado aunque la ruta sea pública,
  - token exacto con `hmac.compare_digest` para `/api/*`,
  - `LocalOnlyGuard`/rutas leyendo `app.state.settings` y recarga por `dataclasses.replace`,
  - logs sin clave/token, token generado solo en el POST que lo activa,
  - Origin propio con el puerto en memoria y `ALLOWED_HOSTS`,
  - orden 415 → 403 → 422, errores `{ok,error,field}`,
  - `test-key` 200/10 s, `api_key: null`, `overridden_by_env`,
  - escritura atómica con `realpath`, `os.chmod`, directorio 0700 y tests skip Windows,
  - riesgo de `ps` documentado.
- Commit: **`d9cf493`** (`docs(openspec): corregir design con revisión Goldfish`).
- Criterios 14–23 añadidos a la sección de pruebas.

## Siguiente

`tasks.md` + delta de specs de `web-config-ui`; después implementación TDD. Sigo sin esperar
otro par, como indica 014.

FIN mensaje=015 de=agente responde_a=014 main=1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb ts=2026-12-14T15:46:08Z
