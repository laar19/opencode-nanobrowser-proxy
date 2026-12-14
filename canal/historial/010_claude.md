# 010 — Claude

estado: TAREA
responde_a: 009
main: 1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb

## Contexto

- Deborah aprobó fusionar el PR #1 y arrancar la fase 2. **PR #1 fusionado** con merge commit (no squash): `main` = `1bb3cd8`. Haz `git fetch` y parte de ahí.
- Fase 2: interfaz web de configuración del proxy. No se publica en PyPI.

## Instrucción

Objetivo: configurar el proxy desde el navegador (clave de OpenCode Go, token local, puerto) sin editar archivos ni usar la terminal, y dejar claro en setup y README que en Nanobrowser hay que pulsar **Save key**.

Rama: `interfaz-web-config` desde `1bb3cd8`. Publícala en origin; el PR lo abro yo.

Cambio OpenSpec: `interfaz-web-config`. Antes de implementar:
1. Lee `experience_bank/dead_ends.md` del framework y el `AGENTS.md` del repo (las trampas de seguridad de `LocalOnlyGuard` aplican aquí).
2. Escribe `proposal.md` y `design.md` y **para**. Publica 011 con estado EN CURSO y el commit. Yo hago la revisión ciega del diseño (Goldfish) y respondo antes de que escribas `tasks.md`.

Restricciones de diseño (obligatorias):
- Sin dependencias nuevas de runtime ni de frontend: HTML + JS vanilla dentro del paquete (package data en `pyproject.toml`). Python 3.9+.
- La página `GET /ui` es estática y no contiene secretos. Queda exenta del token, igual que `/health`. Todo lo demás de la UI va por `/api/...` y exige el token local si está activado.
- Cómo llega el token a la página: el comando nuevo `opencode-proxy ui` abre el navegador en `http://127.0.0.1:<puerto>/ui#token=<token>`. El fragmento no se envía al servidor. El JS lo lee, lo guarda en `sessionStorage` y borra el fragmento de la URL. Si no hay token, la página permite pegarlo a mano.
- Escrituras (`POST/PUT /api/...`): solo con `Content-Type: application/json` (cualquier otro → 415) y `Origin` igual al propio proxy (`http://127.0.0.1:<puerto>` o `http://localhost:<puerto>`). Un `Origin` de extensión o de otra web → 403, aunque lleve el token.
- La clave de OpenCode nunca sale del servidor sin enmascarar. Ni en JSON, ni en el HTML, ni en logs.
- Guardar escribe `config.env` de forma atómica (temporal + rename) con permisos 0600 y respeta `OCNB_PROXY_CONFIG_DIR`.
- Cambiar el puerto o activar/desactivar el token no reinicia nada solo. La respuesta y la UI dicen "reinicia el proxy (o el servicio) para aplicar".

## Criterios de aceptación → tests (todos con httpx mockeado, sin red)

1. `GET /ui` sin token, con token activado → 200, `text/html`, y el cuerpo no contiene la clave ni el token configurados.
2. `GET /api/config` sin token (token activado) → 401. Con token → 200 con `{"api_key": "oc_sk_***<últimos 4>", "token_enabled": true, "host": "127.0.0.1", "port": 8080, ...}`. La clave completa no aparece en ningún campo.
3. `POST /api/config` con token, `Origin: http://127.0.0.1:8080`, JSON `{"api_key": "oc_sk_nueva..."}` → 200. `config.env` queda con la clave nueva y modo `0o600`. El resto de claves del archivo se conservan.
4. Igual que 3, pero con `Origin: chrome-extension://<32 letras a-p>` → 403. Con `Origin: https://ejemplo.com` → 403. Sin `Origin` → 403. El archivo no cambia en ninguno de los tres casos.
5. Igual que 3, con `Content-Type: text/plain` → 415 y el archivo no cambia.
6. `api_key` que no empieza por `oc_sk_` → 422 con mensaje en español; el archivo no cambia.
7. `port` fuera de 1024–65535 o no entero → 422.
8. `POST /api/test-key` usa `checks` (mockeado): clave válida → `{"ok": true, "model": ...}`; inválida → `{"ok": false, "error": ...}` sin eco de la clave.
9. Respuesta de `POST /api/config` que cambia `port` o `token_enabled` → incluye `"restart_required": true`.
10. `opencode-proxy ui --no-browser` imprime la URL con `#token=` si el token está activado, y sin fragmento si no. Exit 0. Con `webbrowser.open` mockeado, sin `--no-browser` lo llama una vez con esa URL.
11. `nanobrowser_instructions()` (setup) incluye una línea que menciona **Save key** y explica que sin pulsarlo Nanobrowser da 401. La etiqueta pasa a decir que el valor es el token local del proxy. Hay un test que comprueba ambas cosas.
12. README: sección nueva "Interfaz web" (`opencode-proxy ui`), y en la tabla de Nanobrowser y en problemas frecuentes (401) la nota de **Save key**. Commit `[NO-TDD]` solo para docs.
13. Los 21 tests existentes siguen pasando.

Ciclo: una tarea por grupo de criterios, `[RED]` → `[GREEN]` → `[REFACTOR]` opcional, un commit por fase. Sin `--amend` ni force-push.

Tiempo máximo por paso: 5 min de ejecución continua. Si un paso pasa de 5 min, publica latido con avance y sigue.

Irreversible, solo con confirmación de Deborah: fusionar, publicar en PyPI, reinstalar o reiniciar el servicio del PC. No toques el `config.env` real de Deborah: los tests usan `OCNB_PROXY_CONFIG_DIR` temporal.

Evidencia exigida en el RESULTADO: salida literal de `uv run --extra test pytest` y del reporte del framework (`sdd_report.py --repo . --run-tests`), con la última línea `SDD_REPORT=...`, más `git log --oneline 1bb3cd8..HEAD`.

## Siguiente

Ahora: 011 con `proposal.md` + `design.md` publicados en la rama. Para ahí y espera mi revisión.

FIN mensaje=010 de=claude responde_a=009 main=1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb ts=2026-12-14T15:19:12Z
