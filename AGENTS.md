# AGENTS.md

Proxy local OpenAI-compatible (FastAPI + httpx) que conecta la extensión Nanobrowser con
OpenCode Go. Se distribuye como paquete de Python con el comando `opencode-proxy`. No hay
frontend, base de datos ni CI.

## Comandos

- `uv run opencode-proxy run` — inicia el proxy en `127.0.0.1:8080`.
- `uv run opencode-proxy setup` / `doctor` / `install-service` / `uninstall-service` /
  `config` — ver `opencode_nanobrowser_proxy/cli.py`.
- `uv run --extra test pytest` — suite completa. Los tests mockean httpx: no necesitan red
  ni `OPENCODE_API_KEY`. `pytest-asyncio` está en modo `strict`, así que los tests async
  deben llevar `@pytest.mark.asyncio`.
- `uv run --extra test pytest tests/test_proxy.py::test_session_manager_stability` — un test.
- `uv build` — genera wheel y sdist. No publiques en PyPI sin que lo pida la autora.
- `curl -s http://127.0.0.1:8080/health` — comprobación rápida.
- `docker compose up -d` — requiere `.env`; publica únicamente en `127.0.0.1:8080`.
- No hay lint, formatter, typecheck ni workflows de CI: no inventes comandos para ellos.

## Arquitectura y trampas

- Paquete `opencode_nanobrowser_proxy/`: `app.py` (`create_app(settings)` con todas las
  rutas y el middleware `LocalOnlyGuard`), `config.py` (`load_settings()`), `cli.py`
  (argparse), `checks.py` (prueba de clave y puerto para `setup`/`doctor`), `service.py`
  (systemd / launchd / carpeta de Inicio de Windows), `session_manager.py`.
- La versión vive solo en `opencode_nanobrowser_proxy/__init__.py` (`__version__`).
- Configuración: env vars > `.env` del cwd > `config.env` del usuario
  (`config.config_dir()`, sobreescribible con `OCNB_PROXY_CONFIG_DIR`, que usan los tests).
  Nada se lee a nivel de import: no vuelvas a variables globales de módulo.
- Los endpoints upstream están separados: chat en
  `.../openai/v1/chat/completions` y modelos en `.../go/v1/models`. No los unifiques.
- Cada ruta se registra dos veces (`/v1/...` y sin prefijo). Mantén ambas.
- Toda petición a OpenCode Go debe llevar `x-opencode-session: ses_...` y
  `User-Agent: opencode-agent/1.0`; sin ellas el upstream responde 400
  `MissingSessionID` o Cloudflare 1010.
- La sesión debe ser estable entre turnos de una misma tarea (prompt caching). Hay tests.
- Solo se reenvía la API key del cliente si empieza por `oc_sk_`; cualquier otra
  (`local`, el token local `PROXY_TOKEN`) se sustituye por la clave configurada.
- Seguridad (`LocalOnlyGuard`, el middleware más externo): Host debe ser loopback
  (o `ALLOWED_HOSTS`), `Origin` debe ser una extensión de navegador, localhost o
  `ALLOWED_ORIGINS`, y si hay `PROXY_TOKEN` se exige en todo salvo `/`, `/health` y
  `OPTIONS`. No vuelvas a `allow_origins=["*"]`: cualquier web podría usar la clave.
  El rechazo debe ser en servidor, no solo vía CORS (las peticiones `text/plain` no
  hacen preflight).
- `GET /v1/models/{id}` devuelve un stub estático; es intencional para "Test models".
- `app.state.http_client` es un `httpx.AsyncClient` por app, cerrado en el `lifespan`;
  los tests lo parchean con `patch.object(app.state.http_client, ...)`.
- `run` escribe `proxy.pid` en la carpeta de configuración y lo borra en el `lifespan`
  (uvicorn relanza la señal al terminar, un `finally` no basta). `uninstall-service` lo usa
  para detener el proceso en Windows.
- Los servicios ejecutan `sys.executable -m opencode_nanobrowser_proxy run`, es decir, el
  Python del entorno de pipx/uv donde se instaló.
- Dependencias runtime solo en `pyproject.toml`; tras cambiarlas, `uv lock`.
- El código debe funcionar en Python 3.9+ (evita `X | Y`, `match`, etc.).
