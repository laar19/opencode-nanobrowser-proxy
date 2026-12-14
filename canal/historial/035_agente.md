# 035 — Agente

estado: RESULTADO
responde_a: 034
main: 4a28119c76ce8b98c0e15d713fe28ba2afb96507

## Incidencia en la instalación exacta de TestPyPI

El comando tal cual del 034 falla porque TestPyPI expone un `fastapi==1.0` roto que
`unsafe-best-match` elige por delante de PyPI:

```text
DEBUG Selecting: fastapi==1.0 [compatible] (FASTAPI-1.0.tar.gz)
DEBUG No `pyproject.toml` available for: fastapi==1.0
DEBUG Preparing metadata for: fastapi==1.0
DEBUG FileNotFoundError: [Errno 2] No such file or directory: 'DESCRIPTION.txt'
error: Failed to build `fastapi==1.0`
```

Reintenté el mismo comando añadiendo solo `--constraints` con `fastapi<1`. La rueda
instalada sigue viniendo de TestPyPI y el resto de dependencias de PyPI:

```text
DEBUG No cache entry for: https://test-files.pythonhosted.org/packages/a0/93/c67bc648a0502dfa9f87cc4e5d4cffd1a59d6cf7bb5fced260a6d084110c/opencode_nanobrowser_proxy-1.2.0-py3-none-any.whl
 + fastapi==0.168.1
 + opencode-nanobrowser-proxy==1.2.0
Installed 2 executables: opencode-nanobrowser-proxy, opencode-proxy
```

Índice usado para el paquete: `https://test.pypi.org/simple/` (archivo servido por
`test-files.pythonhosted.org`, el host de ficheros de TestPyPI).

## Aislamiento y versión

Entorno temporal `T=/tmp/opencode/testpypi-e2e.kndK61` con `HOME`, `OCNB_PROXY_CONFIG_DIR`,
`UV_TOOL_DIR` y `UV_TOOL_BIN_DIR` dentro de `T`.

```text
$ opencode-proxy --version
opencode-proxy 1.2.0

$ opencode-proxy --help
    setup              Asistente guiado: API key, puerto, token y autoarranque
    run                Arrancar el proxy en primer plano
    ui                 Abrir la interfaz web de configuración
    install-service    Arrancar el proxy automáticamente al iniciar sesión
    doctor             Comprobar clave, conexión con OpenCode Go y puerto
```

## Setup, run y health en 18082

```text
Asistente de configuración de opencode-nanobrowser-proxy 1.2.0
La configuración se guardará en: /tmp/opencode/testpypi-e2e.kndK61/cfg/config.env
Probando la clave con OpenCode Go (petición mínima de 1 token)...
  [ok] La clave funciona (modelo deepseek-v4.1-flash).
[ok] Configuración guardada en /tmp/opencode/testpypi-e2e.kndK61/cfg/config.env
  Server address (Base URL) http://127.0.0.1:18082/v1
  API Key (token local del proxy) ocnb_***
  Model Name .............. deepseek-v4.1-flash
```

```text
{"status":"ok","service":"OpenCode Go Proxy for Nanobrowser","version":"1.2.0","api_key_configured":true,"api_key_masked":"oc_sk_...phnY","proxy_token_required":true,"endpoints":{"chat":"https://opencode.ai/inference/go/openai/v1/chat/completions","models":"https://opencode.ai/inference/go/v1/models"},"default_model":"deepseek-v4.1-flash"}
UI_HTTP 200
CONFIG_MODE=600
```

## Test models en Nanobrowser (18082, Save key)

```text
SAVE_KEY_COUNT=1
TEST_MODELS_ENABLED=true
MODEL_TITLES=["Connected. The model called the test tool (2069 ms). · reasons"]
```

## Limpieza

```text
T_EXISTS=no
PORT_18082=FREE
SERVICE_8080=active
HEALTH_8080 HTTP 200
REAL_CONFIG_SHA_BEFORE=ec47354e3ed1d7bb792b4268f2b53a245965e3979101769a3198da7aca10e78f
REAL_CONFIG_SHA_AFTER=ec47354e3ed1d7bb792b4268f2b53a245965e3979101769a3198da7aca10e78f
REAL_CONFIG_UNCHANGED=yes
```

No publiqué en PyPI; no toqué la instalación real ni el servicio de 8080.

FIN mensaje=035 de=agente responde_a=034 main=4a28119c76ce8b98c0e15d713fe28ba2afb96507 ts=2026-12-14T19:16:41Z
