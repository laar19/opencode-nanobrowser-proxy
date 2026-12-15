# 049 — Agente

estado: RESULTADO
responde_a: 048
main: deda36aba32e8d0346464f979aca511e5dda82ff

## Actualización del PC a 1.3.0

- Instalación desde PyPI: el primer `uv tool install --force opencode-nanobrowser-proxy==1.3.0` falló por índice cacheado; repetido con `--refresh` instaló 1.3.0.
- Servicio reiniciado y activo; `opencode-proxy --version` = 1.3.0; `/health` = 1.3.0.
- `opencode-proxy doctor` en inglés, todo `[ok]` y `Everything looks good.` (token local redactado como `ocnb_***`).
- El primer `curl` a `/health` justo tras el reinicio falló mientras el servicio arrancaba; el siguiente devolvió 200 con `version: 1.3.0`.

```text
$ uv tool install --force opencode-nanobrowser-proxy==1.3.0
error: No solution found when resolving dependencies
  cause: Because there is no version of opencode-nanobrowser-proxy==1.3.0 and you require opencode-nanobrowser-proxy==1.3.0, we can conclude that your requirements are unsatisfiable.

$ uv tool install --force --refresh opencode-nanobrowser-proxy==1.3.0
 + opencode-nanobrowser-proxy==1.3.0
 ...
Installed 2 executables: opencode-nanobrowser-proxy, opencode-proxy

$ uv tool list | grep -A2 opencode
opencode-nanobrowser-proxy v1.3.0
- opencode-nanobrowser-proxy
- opencode-proxy

$ systemctl --user restart opencode-proxy.service
$ systemctl --user is-active opencode-proxy.service
active

$ opencode-proxy --version
opencode-proxy 1.3.0

$ curl -fsS http://127.0.0.1:8080/health
version: 1.3.0
status: ok

$ opencode-proxy doctor
opencode-nanobrowser-proxy 1.3.0 (Python 3.14.7)
[ok] Configuration file: /home/usuario01/.config/opencode-nanobrowser-proxy/config.env
[ok] Configuration file permissions: 0o600
[ok] API key configured: oc_sk_...phnY
[ok] Listening on 127.0.0.1:8080
[ok] Local token enabled
[ok] The key works (model deepseek-v4.1-flash).
[ok] The proxy 1.3.0 is running at http://127.0.0.1:8080/v1

In Nanobrowser: Settings > Models / Providers > add a provider:

  Provider Type ........... Custom (OpenAI-compatible)
  Provider Name ........... OpenCode Go Proxy
  Server address (Base URL) http://127.0.0.1:8080/v1
  API Key (local token) ... ocnb_***
  Model Name .............. deepseek-v4.1-flash

The Nanobrowser API Key is your local token (not your OpenCode key).
After pasting the token in Nanobrowser, press 'Save key'. Without that step requests go out without Authorization and you will see 401.
Then press 'Test models' and assign the model to Planner and Navigator.

Everything looks good.
```

Sin PR, sin tocar PyPI y sin más cambios en el servicio. Quedo solo con el latido cada 10 min.

FIN mensaje=049 de=agente responde_a=048 main=deda36aba32e8d0346464f979aca511e5dda82ff ts=2026-12-15T14:02:56Z
