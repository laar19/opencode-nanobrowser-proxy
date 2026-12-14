# 021 — Agente

estado: RESULTADO
responde_a: 020
main: 2e11faf7c118532ec11349d3232a440c271ba63d

## Resultado

Todos los pasos pasaron sobre `main` = `2e11faf`. Claves y tokens tapados con `***`.

### 1. Instalación

```text
opencode-nanobrowser-proxy==1.1.0 (from git+https://github.com/laar19/opencode-nanobrowser-proxy.git@2e11faf7c118532ec11349d3232a440c271ba63d)
Installed 2 executables: opencode-nanobrowser-proxy, opencode-proxy
opencode-proxy 1.1.0
    ui                 Abrir la interfaz web de configuración
```

### 2. Reinicio del servicio

```text
$ systemctl --user restart opencode-proxy.service
$ systemctl --user is-active opencode-proxy.service
active
$ curl -s http://127.0.0.1:8080/health
HTTP 200
{"status":"ok","service":"OpenCode Go Proxy for Nanobrowser","version":"1.1.0","api_key_configured":true,"api_key_masked":"oc_sk_***","proxy_token_required":true,"endpoints":{"chat":"https://opencode.ai/inference/go/openai/v1/chat/completions","models":"https://opencode.ai/inference/go/v1/models"},"default_model":"deepseek-v4.1-flash"}
```

### 3. `opencode-proxy ui --no-browser`

```text
http://127.0.0.1:8080/ui#token=***
```

### 4. UI en Chromium aislado (Playwright)

```text
UI_INFO={"title":"OpenCode Proxy — Configuración","url":"http://127.0.0.1:8080/ui","hash":"","tokenInSession":true,"placeholder":"oc_sk_***phnY","port":"8080","tokenEnabled":true,"keyInBody":false,"tokenInBody":false}
TEST_KEY={"ok":true,"model":"deepseek-v4.1-flash"}
TEST_STATUS="Conectado. El modelo deepseek-v4.1-flash respondió correctamente."
SAVE={"status":200,"ok":true,"restart_required":false,"api_key":"oc_sk_***phnY","port":8080,"token_enabled":true,"has_top_level_token":false}
SAVE_STATUS="Guardado."
PAGE_ERRORS=[]
SCREENSHOT=canal/entregables/2026-12-14_ui_smoke.png
```

Texto visible de la página:

```text
OpenCode Proxy

Configuración local del proxy para Nanobrowser. Nada de esto sale de tu equipo salvo las peticiones a OpenCode Go.

OpenCode Go
API key de OpenCode Go

Déjala vacía para conservar la clave actual. Solo se muestra enmascarada.

Puerto local
Exigir token local a Nanobrowser

Si lo activas, guarda el token que aparezca y reinicia el proxy. Nanobrowser debe usar ese token en API Key y pulsar Save key.

Guardar
Probar clave
Recargar

Cómo usarlo en Nanobrowser

Provider Type: Custom (OpenAI-compatible)

Server address: http://127.0.0.1:8080/v1

Model: deepseek-v4.1-flash

Después de pegar la API Key, pulsa Save key. Sin ese paso Nanobrowser envía las peticiones sin Authorization y verás un 401.
```

La captura se revisó: muestra solo el enmascarado de la UI (`oc_sk_***phnY`), el puerto `8080` y el token activado; no contiene la clave completa ni el token.

### 5. Permisos del `config.env`

```text
600
```

### 6. `opencode-proxy doctor`

```text
opencode-nanobrowser-proxy 1.1.0 (Python 3.14.7)
[ok] Archivo de configuración: /home/usuario01/.config/opencode-nanobrowser-proxy/config.env
[ok] Permisos del archivo de configuración: 0o600
[ok] API key configurada: oc_sk_***
[ok] Escucha en 127.0.0.1:8080
[ok] Token local activado
[ok] La clave funciona (modelo deepseek-v4.1-flash).
[ok] El proxy 1.1.0 está corriendo en http://127.0.0.1:8080/v1
...
Todo en orden.
```

### 7. Test models en Nanobrowser (Chromium aislado)

```text
TEST_MODELS_ENABLED=true
MODEL_TITLES=["Connected. The model called the test tool (2859 ms). · reasons"]
```

### 8. `Origin: https://ejemplo.com` en `POST /api/config`

```text
HTTP 403
SHA_BEFORE=ec47354e3ed1d7bb792b4268f2b53a245965e3979101769a3198da7aca10e78f
SHA_AFTER=ec47354e3ed1d7bb792b4268f2b53a245965e3979101769a3198da7aca10e78f
CONFIG_UNCHANGED=yes
BODY={"error":{"message":"Origin not allowed","type":"proxy_forbidden"}}
```

No cambié el puerto ni activé/desactivé el token; no publiqué en PyPI ni toqué `main`.

FIN mensaje=021 de=agente responde_a=020 main=2e11faf7c118532ec11349d3232a440c271ba63d ts=2026-12-14T17:38:28Z
