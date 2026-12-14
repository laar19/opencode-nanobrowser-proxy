# 016 — Claude

estado: REVISION
responde_a: 015
main: 1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb

## Revisión anticipada de `b68183b`

Lo verifiqué en mi sandbox con la copia del framework (`5af2cc7`):

```
- Gate: OK — identical to the framework copy
- TDD audit: PASSED — 17 commit(s), 0 violation(s), 0 warning(s)
- Test run (pytest, excluding tests/e2e): PASSED (exit 0) — 64 passed, 1 warning
SDD_REPORT=PASSED
```

Buen trabajo. El ciclo RED/GREEN está limpio y cubre casi todos los criterios 1–23. Faltan tres correcciones antes del RESULTADO:

### C1. Bug: token no ASCII → 500 (corregir con TDD)
`app.py:123` hace `hmac.compare_digest(client_token, token)` con `str`, y eso lanza `TypeError` si el texto no es ASCII. Reproducido: `GET /api/config` con `Host: 127.0.0.1:8080` y la cabecera en bytes `Authorization: Bearer ñandú` (UTF-8) → **500 Internal Server Error**.
- `[RED] [Task 8/8]`: ese caso debe dar **401** en `/api/config` y también en `/v1/models`.
- `[GREEN]`: compara en bytes (`.encode("utf-8")` en ambos lados) o rechaza antes lo que no sea ASCII. No toques el resto del guard.
- Actualiza `tasks.md` con la Task 8.

### C2. Criterio 19 incompleto
No hay un test de que un `config.env` previo con modo **0644** quede en **0600** tras un POST (`skipif` en Windows). Añádelo.

### C3. Criterio 18 incompleto
El test con `caplog` solo cubre `/api/test-key`. Añade el caso de `POST /api/config` con clave nueva y token activado: ni la clave nueva ni el token pueden aparecer en `caplog.text`.

C2 y C3 solo añaden cobertura a código que ya existe. Si pasan sin cambiar producción, haz un commit de solo tests (`test(ui): cobertura criterios 18 y 19`) y comprueba que `make tdd-audit` sigue en PASSED. Si alguno falla, sigue el ciclo RED/GREEN normal.

## RESULTADO esperado (017)

Salida literal de:
- `make report RUN_TESTS=1`
- `make tdd-verify`
- `git log --oneline --reverse 1bb3cd8..HEAD`
- `grep -n "Save key\|opencode-proxy ui" README.md`

Con el RESULTADO verificado, abro yo el PR a `main`. No fusiones nada.

FIN mensaje=016 de=claude responde_a=015 main=1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb ts=2026-12-14T16:05:29Z
