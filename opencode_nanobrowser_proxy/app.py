import hmac
import logging
import re
import secrets
from contextlib import asynccontextmanager
from dataclasses import replace
from importlib.resources import files
from typing import AsyncGenerator, Callable, Optional
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import MutableHeaders

from . import SERVICE_NAME, UPSTREAM_USER_AGENT, __version__
from .checks import check_api_key
from .config import (
    Settings,
    default_config_path,
    load_settings,
    mask_api_key_for_ui,
    mask_key,
    overridden_fields,
    write_config_file,
)
from .session_manager import SessionManager

logger = logging.getLogger("opencode_proxy")

# Orígenes permitidos por defecto: extensiones de navegador (Nanobrowser corre
# como extensión) y páginas servidas desde la propia máquina. Cualquier web
# pública (https://lo-que-sea.com) queda bloqueada, así que una página
# maliciosa no puede usar tu API key a través del proxy.
EXTENSION_ORIGIN_REGEX = (
    r"chrome-extension://[a-p]{32}"
    r"|moz-extension://[0-9a-fA-F-]{36}"
    r"|safari-web-extension://[0-9A-Za-z-]+"
)
LOCAL_ORIGIN_REGEX = r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?"
DEFAULT_ORIGIN_REGEX = f"^({EXTENSION_ORIGIN_REGEX}|{LOCAL_ORIGIN_REGEX})$"

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

# Rutas que no consumen la API key y pueden consultarse sin token local.
PUBLIC_PATHS = {"/", "/health", "/ui"}


def _host_from_header(host_header: str) -> str:
    """Extrae el nombre de host (sin puerto) de una cabecera Host."""
    if not host_header:
        return ""
    try:
        return (urlsplit(f"//{host_header}").hostname or "").lower()
    except ValueError:
        return ""


def _bearer(request_headers) -> str:
    auth = request_headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return ""


class LocalOnlyGuard:
    """Middleware ASGI que protege la API key.

    * Rechaza cabeceras Host que no sean loopback (evita DNS rebinding).
    * Rechaza peticiones con un ``Origin`` que no sea una extensión o localhost.
      Esto cubre también las peticiones "simples" (sin preflight) que CORS no
      bloquea por sí solo.
    * Si hay ``PROXY_TOKEN`` configurado, exige ``Authorization: Bearer <token>``
      (o una clave ``oc_sk_`` propia) en las rutas que usan la API key.
    """

    def __init__(self, app, settings_getter):
        self.app = app
        self.settings_getter = settings_getter
        self.origin_regex = re.compile(DEFAULT_ORIGIN_REGEX)

    def origin_allowed(self, origin: str, settings: Settings) -> bool:
        origin = origin.rstrip("/")
        extra_origins = {o.rstrip("/") for o in settings.allowed_origins}
        if bool(self.origin_regex.match(origin)) or origin in extra_origins:
            return True
        for host in settings.allowed_hosts:
            host = host.lower()
            if origin in (
                f"http://{host}:{settings.port}",
                f"https://{host}:{settings.port}",
            ):
                return True
        return False

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        settings = self.settings_getter()
        allowed_hosts = LOOPBACK_HOSTS | {h.lower() for h in settings.allowed_hosts}

        host = _host_from_header(headers.get("host", ""))
        if host not in allowed_hosts:
            logger.warning("Petición rechazada: Host no permitido (%r)", headers.get("host"))
            return await self._deny(scope, receive, send, "Host not allowed")

        origin = headers.get("origin")
        if origin is not None and not self.origin_allowed(origin, settings):
            logger.warning("Petición rechazada: Origin no permitido (%r)", origin)
            return await self._deny(scope, receive, send, "Origin not allowed")

        token = settings.proxy_token
        if (
            token
            and scope.get("method") != "OPTIONS"
            and scope.get("path", "") not in PUBLIC_PATHS
        ):
            client_token = _bearer(headers)
            token_ok = hmac.compare_digest(
                client_token.encode("utf-8"), token.encode("utf-8")
            )
            path = scope.get("path", "")
            if path.startswith("/api/"):
                allowed = token_ok
            else:
                allowed = token_ok or client_token.startswith("oc_sk_")
            if not allowed:
                logger.warning("Petición rechazada: token local ausente o incorrecto")
                return await self._deny(
                    scope, receive, send, "Invalid or missing proxy token", status=401
                )

        return await self.app(scope, receive, send)

    @staticmethod
    async def _deny(scope, receive, send, message: str, status: int = 403):
        response = JSONResponse(
            status_code=status,
            content={"error": {"message": message, "type": "proxy_forbidden"}},
        )
        await response(scope, receive, send)


class NoStoreAPI:
    """Añade Cache-Control: no-store a todas las respuestas de /api/*."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope.get("path", "").startswith("/api/"):
            return await self.app(scope, receive, send)

        async def send_with_no_store(message):
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Cache-Control"] = "no-store"
            await send(message)

        return await self.app(scope, receive, send_with_no_store)


def create_app(
    settings: Optional[Settings] = None,
    on_shutdown: Optional[Callable[[], None]] = None,
) -> FastAPI:
    settings = settings or load_settings()

    http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(connect=15.0, read=120.0, write=30.0, pool=30.0),
        verify=True,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        await app.state.http_client.aclose()
        if on_shutdown is not None:
            on_shutdown()

    app = FastAPI(
        title=SERVICE_NAME,
        description="Local compatibility proxy bridging Nanobrowser and OpenCode Go",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.http_client = http_client
    app.state.session_manager = SessionManager()

    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=DEFAULT_ORIGIN_REGEX,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["x-opencode-session"],
    )
    # Añadido el último => es el más externo: se ejecuta antes que CORS.
    app.add_middleware(LocalOnlyGuard, settings_getter=lambda: app.state.settings)
    # NoStoreAPI es el más externo para cubrir también los rechazos de la guarda.
    app.add_middleware(NoStoreAPI)

    def config_payload(current: Settings):
        return {
            "api_key": mask_api_key_for_ui(current.api_key),
            "token_enabled": bool(current.proxy_token),
            "host": current.host,
            "port": current.port,
            "default_model": current.default_model,
            "overridden_by_env": overridden_fields(),
        }

    def config_error(status: int, message: str, field=None):
        return JSONResponse(
            status_code=status,
            content={"ok": False, "error": message, "field": field},
            headers={"Cache-Control": "no-store"},
        )

    def write_origin_allowed(request: Request) -> bool:
        origin = (request.headers.get("origin") or "").rstrip("/")
        current = app.state.settings
        allowed = {
            f"http://127.0.0.1:{current.port}",
            f"http://localhost:{current.port}",
        }
        for host in current.allowed_hosts:
            allowed.add(f"http://{host.lower()}:{current.port}")
        return origin in allowed

    def write_guard_error(request: Request):
        media_type = (
            (request.headers.get("content-type") or "")
            .split(";", 1)[0]
            .strip()
            .lower()
        )
        if media_type != "application/json":
            return config_error(
                415, "Content-Type debe ser application/json", "content_type"
            )
        if not write_origin_allowed(request):
            return config_error(
                403, "Origin no permitido para escrituras", "origin"
            )
        return None

    def get_auth_token(request: Request) -> str:
        """Devuelve la API key a usar upstream.

        Solo se reenvía la clave del cliente si es una clave real ``oc_sk_``;
        cualquier otro valor (``local``, el token local, etc.) se sustituye por
        la ``OPENCODE_API_KEY`` configurada.
        """
        client_token = _bearer(request.headers)
        if client_token.startswith("oc_sk_"):
            logger.info("Usando la clave oc_sk_ enviada por el cliente")
            return client_token
        return app.state.settings.api_key

    @app.get("/")
    @app.get("/health")
    async def health_check():
        current = app.state.settings
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "version": __version__,
            "api_key_configured": bool(current.api_key),
            "api_key_masked": mask_key(current.api_key),
            "proxy_token_required": bool(current.proxy_token),
            "endpoints": {
                "chat": current.chat_endpoint,
                "models": current.models_endpoint,
            },
            "default_model": current.default_model,
        }

    @app.get("/ui")
    async def ui_page():
        html = files("opencode_nanobrowser_proxy").joinpath(
            "web", "index.html"
        ).read_text(encoding="utf-8")
        return HTMLResponse(
            content=html,
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": (
                    "default-src 'none'; script-src 'unsafe-inline'; "
                    "style-src 'unsafe-inline'; connect-src 'self'; "
                    "img-src 'self' data:; base-uri 'none'; "
                    "form-action 'none'; frame-ancestors 'none'"
                ),
            },
        )

    @app.get("/api/config")
    async def get_api_config():
        return JSONResponse(
            content=config_payload(app.state.settings),
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/api/config")
    async def update_api_config(request: Request):
        guard_error = write_guard_error(request)
        if guard_error is not None:
            return guard_error
        try:
            body = await request.json()
        except Exception:
            return config_error(422, "JSON inválido", None)
        if not isinstance(body, dict):
            return config_error(422, "El cuerpo debe ser un objeto JSON", None)

        allowed = {"api_key", "port", "token_enabled"}
        unknown = sorted(set(body) - allowed)
        if unknown:
            return config_error(
                422, f"Campo desconocido: {unknown[0]}", unknown[0]
            )

        current = app.state.settings
        updates = {}
        restart_required = False
        new_token = None

        if "api_key" in body:
            value = body["api_key"]
            if not isinstance(value, str):
                return config_error(422, "La API key debe ser texto", "api_key")
            value = value.strip()
            if not re.fullmatch(r"oc_sk_[A-Za-z0-9_-]{8,200}", value):
                return config_error(
                    422,
                    "La API key debe empezar por 'oc_sk_' y no contener espacios, "
                    "saltos de línea, '=' ni comillas",
                    "api_key",
                )
            updates["OPENCODE_API_KEY"] = value

        if "port" in body:
            value = body["port"]
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 1024 <= value <= 65535
            ):
                return config_error(
                    422,
                    "El puerto debe ser un entero entre 1024 y 65535",
                    "port",
                )
            if value != current.port:
                restart_required = True
            updates["PROXY_PORT"] = str(value)

        if "token_enabled" in body:
            value = body["token_enabled"]
            if not isinstance(value, bool):
                return config_error(
                    422, "token_enabled debe ser booleano", "token_enabled"
                )
            if value != bool(current.proxy_token):
                restart_required = True
            if value and not current.proxy_token:
                new_token = "ocnb_" + secrets.token_urlsafe(24)
                updates["PROXY_TOKEN"] = new_token
            elif not value and current.proxy_token:
                updates["PROXY_TOKEN"] = ""

        path = current.config_path or default_config_path()
        try:
            write_config_file(path, updates)
        except OSError:
            logger.error("No se pudo guardar la configuración")
            return config_error(500, "No se pudo guardar la configuración", None)

        new_settings = load_settings(path)
        if "api_key" in body:
            app.state.settings = replace(
                app.state.settings, api_key=new_settings.api_key
            )
        payload = {
            "ok": True,
            "restart_required": restart_required,
            "config": config_payload(new_settings),
        }
        if new_token is not None:
            payload["token"] = new_token
        return JSONResponse(content=payload, headers={"Cache-Control": "no-store"})

    @app.post("/api/test-key")
    async def test_api_key(request: Request):
        guard_error = write_guard_error(request)
        if guard_error is not None:
            return guard_error
        try:
            body = await request.json()
        except Exception:
            return config_error(422, "JSON inválido", None)
        if not isinstance(body, dict):
            return config_error(422, "El cuerpo debe ser un objeto JSON", None)
        unknown = sorted(set(body) - {"api_key"})
        if unknown:
            return config_error(
                422, f"Campo desconocido: {unknown[0]}", unknown[0]
            )

        current = app.state.settings
        key = body.get("api_key", current.api_key)
        if not isinstance(key, str):
            return config_error(422, "La API key debe ser texto", "api_key")
        key = key.strip()
        if not key:
            return JSONResponse(
                status_code=200,
                content={"ok": False, "error": "No hay clave configurada"},
                headers={"Cache-Control": "no-store"},
            )
        if not key.startswith("oc_sk_"):
            return JSONResponse(
                status_code=200,
                content={
                    "ok": False,
                    "error": "La clave no tiene el formato esperado",
                },
                headers={"Cache-Control": "no-store"},
            )

        try:
            result = await run_in_threadpool(check_api_key, current, key, 10.0)
        except Exception:
            logger.warning("Error probando la clave de OpenCode Go")
            return JSONResponse(
                status_code=200,
                content={"ok": False, "error": "No se pudo probar la clave"},
                headers={"Cache-Control": "no-store"},
            )
        if result.ok:
            content = {"ok": True, "model": current.default_model}
        else:
            content = {"ok": False, "error": result.message}
        return JSONResponse(
            status_code=200,
            content=content,
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/v1/models")
    @app.get("/models")
    async def list_models(request: Request):
        """Reenvía el listado de modelos al endpoint de modelos de OpenCode Go."""
        current = app.state.settings
        token = get_auth_token(request)
        session_id = request.headers.get("x-opencode-session") or "ses_discovery"

        headers = {
            "Authorization": f"Bearer {token}",
            "x-opencode-session": session_id,
            "User-Agent": UPSTREAM_USER_AGENT,
            "Accept": "application/json",
        }

        logger.info("Forwarding GET /models to %s", current.models_endpoint)
        try:
            upstream_resp = await app.state.http_client.get(
                current.models_endpoint, headers=headers
            )
            logger.info("Models response from upstream: HTTP %s", upstream_resp.status_code)
            return Response(
                content=upstream_resp.content,
                status_code=upstream_resp.status_code,
                media_type="application/json",
            )
        except httpx.RequestError as exc:
            logger.error("Error connecting to models upstream: %s", exc)
            return JSONResponse(
                status_code=502,
                content={"error": {"message": f"Proxy connection error: {exc}", "type": "proxy_error"}},
            )

    @app.get("/v1/models/{model_id:path}")
    @app.get("/models/{model_id:path}")
    async def get_single_model(model_id: str):
        """Stub estático para el botón "Test models" de Nanobrowser."""
        return JSONResponse(
            content={
                "id": model_id,
                "object": "model",
                "created": 1792349000,
                "owned_by": "opencode",
            },
        )

    @app.post("/v1/chat/completions")
    @app.post("/chat/completions")
    async def chat_completions(request: Request):
        """Reenvía chat completions (streaming SSE o JSON) inyectando x-opencode-session."""
        current = app.state.settings
        token = get_auth_token(request)
        try:
            body = await request.json()
        except Exception:
            body = {}
        if not isinstance(body, dict):
            body = {}

        explicit_session = request.headers.get("x-opencode-session") or request.headers.get(
            "x-session-id"
        )
        session_id = app.state.session_manager.get_or_create_session(explicit_session, body)

        model_requested = body.get("model", current.default_model)
        is_stream = bool(body.get("stream", False))

        logger.info(
            "Chat request: model=%s, stream=%s, session=%s...",
            model_requested,
            is_stream,
            session_id[:16],
        )

        upstream_headers = {
            "Authorization": f"Bearer {token}",
            "x-opencode-session": session_id,
            "User-Agent": UPSTREAM_USER_AGENT,
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if is_stream else "application/json",
        }
        client = app.state.http_client

        if is_stream:
            try:
                req = client.build_request(
                    "POST",
                    current.chat_endpoint,
                    headers=upstream_headers,
                    json=body,
                    timeout=httpx.Timeout(connect=15.0, read=120.0, write=30.0, pool=30.0),
                )
                upstream_resp = await client.send(req, stream=True)

                if upstream_resp.status_code != 200:
                    err_content = await upstream_resp.aread()
                    await upstream_resp.aclose()
                    logger.warning(
                        "Upstream returned HTTP %s on stream request: %s",
                        upstream_resp.status_code,
                        err_content.decode("utf-8", errors="replace")[:200],
                    )
                    return Response(
                        content=err_content,
                        status_code=upstream_resp.status_code,
                        media_type="application/json",
                        headers={"x-opencode-session": session_id},
                    )

                async def stream_generator() -> AsyncGenerator[bytes, None]:
                    try:
                        async for chunk in upstream_resp.aiter_bytes():
                            if chunk:
                                yield chunk
                    finally:
                        await upstream_resp.aclose()

                return StreamingResponse(
                    stream_generator(),
                    media_type="text/event-stream",
                    headers={
                        "Cache-Control": "no-cache",
                        "Connection": "keep-alive",
                        "x-opencode-session": session_id,
                    },
                )
            except httpx.RequestError as exc:
                logger.error("Streaming error: %s", exc)
                return JSONResponse(
                    status_code=502,
                    content={"error": {"message": f"Proxy streaming error: {exc}", "type": "proxy_error"}},
                )

        try:
            upstream_resp = await client.post(
                current.chat_endpoint,
                headers=upstream_headers,
                json=body,
            )
            return Response(
                content=upstream_resp.content,
                status_code=upstream_resp.status_code,
                media_type="application/json",
                headers={"x-opencode-session": session_id},
            )
        except httpx.RequestError as exc:
            logger.error("Error connecting to chat upstream: %s", exc)
            return JSONResponse(
                status_code=502,
                content={"error": {"message": f"Proxy connection error: {exc}", "type": "proxy_error"}},
            )

    return app
