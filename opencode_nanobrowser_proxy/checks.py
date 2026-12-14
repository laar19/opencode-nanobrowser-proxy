"""Comprobaciones usadas por `setup` y `doctor`."""

import socket
from dataclasses import dataclass
from typing import Optional

import httpx

from .app import SERVICE_NAME, UPSTREAM_USER_AGENT
from .config import Settings


@dataclass
class CheckResult:
    ok: bool
    message: str


def check_api_key(settings: Settings, api_key: Optional[str] = None, timeout: float = 30.0) -> CheckResult:
    """Prueba la clave con una petición mínima de chat (max_tokens=1).

    Se usa el endpoint de chat y no el de modelos porque es el que valida la
    clave de verdad. Consume una cantidad ínfima de cuota.
    """
    key = (api_key if api_key is not None else settings.api_key).strip()
    if not key:
        return CheckResult(False, "No hay API key configurada.")

    headers = {
        "Authorization": f"Bearer {key}",
        "x-opencode-session": "ses_ocnbproxy_setup_check",
        "User-Agent": UPSTREAM_USER_AGENT,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    body = {
        "model": settings.default_model,
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 1,
        "stream": False,
    }
    try:
        resp = httpx.post(settings.chat_endpoint, headers=headers, json=body, timeout=timeout)
    except httpx.RequestError as exc:
        return CheckResult(False, f"No se pudo conectar con OpenCode Go: {exc}")

    if resp.status_code == 200:
        return CheckResult(True, f"La clave funciona (modelo {settings.default_model}).")
    if resp.status_code in (401, 403):
        return CheckResult(False, f"OpenCode Go rechazó la clave (HTTP {resp.status_code}). Revísala en https://opencode.ai/console")
    detail = resp.text[:200].replace("\n", " ")
    return CheckResult(False, f"OpenCode Go respondió HTTP {resp.status_code}: {detail}")


def port_in_use(host: str, port: int) -> bool:
    connect_host = "127.0.0.1" if host in ("0.0.0.0", "") else host
    try:
        with socket.create_connection((connect_host, port), timeout=1.0):
            return True
    except OSError:
        return False


def probe_running_proxy(settings: Settings) -> CheckResult:
    """¿Hay algo escuchando en el puerto? ¿Es este proxy?"""
    host = "127.0.0.1" if settings.host in ("0.0.0.0", "") else settings.host
    if not port_in_use(host, settings.port):
        return CheckResult(False, f"No hay nada escuchando en {host}:{settings.port}. Arráncalo con `opencode-proxy run`.")
    url_host = f"[{host}]" if ":" in host else host
    try:
        resp = httpx.get(f"http://{url_host}:{settings.port}/health", timeout=3.0)
        data = resp.json()
    except Exception:
        return CheckResult(False, f"El puerto {settings.port} está ocupado por otro programa (no responde como el proxy).")
    if data.get("service") == SERVICE_NAME:
        version = data.get("version", "?")
        if not data.get("api_key_configured"):
            return CheckResult(False, f"El proxy {version} está corriendo, pero sin API key configurada.")
        return CheckResult(True, f"El proxy {version} está corriendo en http://{url_host}:{settings.port}/v1")
    return CheckResult(False, f"El puerto {settings.port} está ocupado por otro servicio.")
