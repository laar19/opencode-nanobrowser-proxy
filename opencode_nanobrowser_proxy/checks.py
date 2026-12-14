"""Comprobaciones usadas por `setup` y `doctor`."""

import socket
from dataclasses import dataclass
from typing import Optional

import httpx

from . import SERVICE_NAME, UPSTREAM_USER_AGENT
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
        return CheckResult(False, "No API key configured.")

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
    except httpx.TimeoutException:
        return CheckResult(False, "The request to OpenCode Go timed out.")
    except httpx.RequestError as exc:
        return CheckResult(False, f"Could not connect to OpenCode Go: {exc}")

    if resp.status_code == 200:
        return CheckResult(True, f"The key works (model {settings.default_model}).")
    if resp.status_code in (401, 403):
        return CheckResult(False, f"OpenCode Go rejected the key (HTTP {resp.status_code}). Check it at https://opencode.ai/console")
    return CheckResult(False, f"OpenCode Go responded HTTP {resp.status_code}.")


def port_in_use(host: str, port: int) -> bool:
    connect_host = "127.0.0.1" if host in ("0.0.0.0", "") else host
    try:
        with socket.create_connection((connect_host, port), timeout=1.0):
            return True
    except OSError:
        return False


def probe_running_proxy(settings: Settings) -> CheckResult:
    """Is anything listening on the port? Is it this proxy?"""
    host = "127.0.0.1" if settings.host in ("0.0.0.0", "") else settings.host
    if not port_in_use(host, settings.port):
        return CheckResult(False, f"Nothing is listening on {host}:{settings.port}. Start it with `opencode-proxy run`.")
    url_host = f"[{host}]" if ":" in host else host
    try:
        resp = httpx.get(f"http://{url_host}:{settings.port}/health", timeout=3.0)
        data = resp.json()
    except Exception:
        return CheckResult(False, f"Port {settings.port} is in use by another program (it does not respond as the proxy).")
    if data.get("service") == SERVICE_NAME:
        version = data.get("version", "?")
        if not data.get("api_key_configured"):
            return CheckResult(False, f"The proxy {version} is running, but no API key is configured.")
        return CheckResult(True, f"The proxy {version} is running at http://{url_host}:{settings.port}/v1")
    return CheckResult(False, f"Port {settings.port} is in use by another service.")
