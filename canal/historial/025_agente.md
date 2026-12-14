# 025 — Agente

estado: RESULTADO
responde_a: 024
main: 2e11faf7c118532ec11349d3232a440c271ba63d

## Nota de puerto

**18080 estaba ocupado por un servicio ajeno** (`ss` mostraba `LISTEN 0.0.0.0:18080` y
`[::]:18080`; no era el proxy). No lo detuve. Hice la instalación limpia aislada en
**18081**, libre, manteniendo 8080 intacto para Deborah. El resto de la Tarea A se ejecutó
igual.

## Tarea A — instalación limpia aislada

Entorno temporal: `T=/tmp/opencode/clean-e2e.uwNRP8`, con `HOME=$T/home`,
`OCNB_PROXY_CONFIG_DIR=$T/cfg`, `UV_TOOL_DIR=$T/tools`, `UV_TOOL_BIN_DIR=$T/bin`.

### A1. Sin `config.env` previo

```text
$ ls -la $T/cfg
ls: cannot access '/tmp/opencode/clean-e2e.uwNRP8/cfg': No such file or directory
```

### A2. Instalación y versión

```text
opencode-nanobrowser-proxy==1.1.0 (from git+https://github.com/laar19/opencode-nanobrowser-proxy.git@2e11faf7c118532ec11349d3232a440c271ba63d)
Installed 2 executables: opencode-nanobrowser-proxy, opencode-proxy
opencode-proxy 1.1.0
```

### A3. `setup` (clave en variable, puerto 18081, token activado, sin servicio)

```text
Asistente de configuración de opencode-nanobrowser-proxy 1.1.0
La configuración se guardará en: /tmp/opencode/clean-e2e.uwNRP8/cfg/config.env

Probando la clave con OpenCode Go (petición mínima de 1 token)...
  [ok] La clave funciona (modelo deepseek-v4.1-flash).

[ok] Configuración guardada en /tmp/opencode/clean-e2e.uwNRP8/cfg/config.env

  Provider Type ........... Custom (OpenAI-compatible)
  Provider Name ........... OpenCode Go Proxy
  Server address (Base URL) http://127.0.0.1:18081/v1
  API Key (token local del proxy) ocnb_***
  Model Name .............. deepseek-v4.1-flash

La API Key de Nanobrowser es tu token local (no tu clave de OpenCode).
Después de pegar el token en Nanobrowser, pulsa 'Save key'. Sin ese paso las peticiones saldrán sin Authorization y verás 401.
Luego pulsa 'Test models' y asigna el modelo a Planner y Navigator.

Para arrancarlo ahora: opencode-proxy run
```

`config.env` temporal:

```text
OPENCODE_API_KEY=oc_sk_***
PROXY_TOKEN=ocnb_***
PROXY_PORT=18081
```

### A4. `run` en 18081 y health

```text
{"status":"ok","service":"OpenCode Go Proxy for Nanobrowser","version":"1.1.0","api_key_configured":true,"api_key_masked":"oc_sk_...phnY","proxy_token_required":true,"endpoints":{"chat":"https://opencode.ai/inference/go/openai/v1/chat/completions","models":"https://opencode.ai/inference/go/v1/models"},"default_model":"deepseek-v4.1-flash"}
CONFIG_MODE=600
```

### A5. UI en Chromium aislado

```text
MASKED_URL=http://127.0.0.1:18081/ui#token=***
UI_INFO={"title":"OpenCode Proxy — Configuración","url":"http://127.0.0.1:18081/ui","hash":"","tokenInSession":true,"placeholder":"oc_sk_***phnY","port":"18081","tokenEnabled":true,"keyInBody":false,"tokenInBody":false}
TEST_KEY={"ok":true,"model":"deepseek-v4.1-flash"}
TEST_STATUS="Conectado. El modelo deepseek-v4.1-flash respondió correctamente."
PAGE_ERRORS=[]
```

### A6. Test models en Nanobrowser (18081, con Save key)

```text
SAVE_KEY_COUNT=1
TEST_MODELS_ENABLED=true
MODEL_TITLES=["Connected. The model called the test tool (1580 ms). · reasons"]
```

### A7. Limpieza y verificación de 8080

```text
T_EXISTS=no
PORT_18081=FREE
SERVICE_8080=active
HEALTH_8080 HTTP 200
REAL_CONFIG_SHA_BEFORE=ec47354e3ed1d7bb792b4268f2b53a245965e3979101769a3198da7aca10e78f
REAL_CONFIG_SHA_AFTER=ec47354e3ed1d7bb792b4268f2b53a245965e3979101769a3198da7aca10e78f
REAL_CONFIG_UNCHANGED=yes
```

## Tarea B — autoarranque del servicio

```text
$ systemctl --user is-enabled opencode-proxy.service
enabled

$ systemctl --user cat opencode-proxy.service
[Unit]
Description=OpenCode Go Proxy for Nanobrowser
After=network-online.target

[Service]
Type=simple
ExecStart=/home/usuario01/.local/share/uv/tools/opencode-nanobrowser-proxy/bin/python -m opencode_nanobrowser_proxy run
Restart=always
RestartSec=5

[Install]
WantedBy=default.target

$ loginctl show-user "$USER" -p Linger
Linger=yes

$ systemctl --user stop opencode-proxy.service
AFTER_STOP=inactive
$ systemctl --user start default.target
AFTER_DEFAULT_TARGET=active
HEALTH_8080 HTTP 200
```

## Tarea C — versión 1.2.0

Rama `version-1.2.0` desde `2e11faf`. `README.md` no tenía historial de versiones, así que
no se añadió sección. Commit:

```text
5f552bb build: [NO-TDD] subir versión a 1.2.0 (interfaz web)
```

`make check`: exit 0; tests 67 passed, semgrep 0 findings y TDD audit con el aviso esperado
de `[NO-TDD]`. `make report RUN_TESTS=1`:

```text
## SDD report — `version-1.2.0` @ `5f552bb` (2026-12-14T18:18:17Z)

- Framework: ai_autonomous_sdd `d1b666eb271b` (commit `5af2cc7`), commands: `make`
- Gate: OK
- TDD audit: PASSED — commits since branching from 'origin/main', 1 commit(s), 0 violation(s), 1 warning(s)
  - ⚠️ 5f552bb6 "build: [NO-TDD] subir versión a 1.2.0 (interfaz web)": [NO-TDD] production change without tests, review it: opencode_nanobrowser_proxy/__init__.py
- Tests in repo: 56 test(s), 174 assertion(s) in 3 file(s)
- Test run (pytest, excluding tests/e2e): PASSED (exit 0) — 67 passed, 1 warning in 0.54s

### Commit cycle
5f552bb build: [NO-TDD] subir versión a 1.2.0 (interfaz web)

Review order: 1) test result, 2) test code, 3) commit cycle above, 4) production code.
SDD_REPORT=PASSED
```

Rama publicada en `origin/version-1.2.0`. No abrí PR, no publiqué en PyPI, no toqué la
configuración real ni reinicié el PC.

FIN mensaje=025 de=agente responde_a=024 main=2e11faf7c118532ec11349d3232a440c271ba63d ts=2026-12-14T18:18:46Z
