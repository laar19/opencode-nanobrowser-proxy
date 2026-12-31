import json
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from opencode_nanobrowser_proxy import cli, service
from opencode_nanobrowser_proxy.app import create_app
from opencode_nanobrowser_proxy.config import Settings, load_settings, write_config_file
from opencode_nanobrowser_proxy.session_manager import SessionManager

EXTENSION_ORIGIN = "chrome-extension://imbddededgmcgfhfpcjmijokokekbkal"
CHAT_URL = "https://opencode.ai/inference/go/openai/v1/chat/completions"
MODELS_URL = "https://opencode.ai/inference/go/v1/models"


def make_client(**overrides):
    settings = Settings(api_key="oc_sk_server_key_123456", **overrides)
    app = create_app(settings)
    # base_url con 127.0.0.1 para que la cabecera Host sea loopback.
    return app, TestClient(app, base_url="http://127.0.0.1:8080")


def mock_chat_ok(captured):
    async def mock_post(url, headers=None, json=None, **kwargs):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return httpx.Response(
            status_code=200,
            json={
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "model": "deepseek-v4.1-flash",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "Mock success response"},
                        "finish_reason": "stop",
                    }
                ],
            },
        )

    return mock_post


def test_health_check():
    _, client = make_client()
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "endpoints" in data
    assert data["api_key_configured"] is True
    # La clave nunca aparece completa
    assert "oc_sk_server_key_123456" not in json.dumps(data)


def test_session_manager_stability():
    sm = SessionManager()

    conv_turn_1 = {
        "model": "deepseek-v4.1-flash",
        "messages": [
            {"role": "system", "content": "You are a web assistant."},
            {"role": "user", "content": "Open python.org and read docs"},
        ],
    }
    session_1 = sm.get_or_create_session(body=conv_turn_1)
    assert session_1.startswith("ses_")

    conv_turn_2 = {
        "model": "deepseek-v4.1-flash",
        "messages": [
            {"role": "system", "content": "You are a web assistant."},
            {"role": "user", "content": "Open python.org and read docs"},
            {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "open_tab"}}]},
            {"role": "tool", "tool_call_id": "call_1", "content": "Tab opened"},
        ],
    }
    session_2 = sm.get_or_create_session(body=conv_turn_2)
    assert session_1 == session_2

    conv_different = {
        "model": "deepseek-v4.1-flash",
        "messages": [
            {"role": "system", "content": "You are a web assistant."},
            {"role": "user", "content": "Search for latest news on Mars rover"},
        ],
    }
    assert sm.get_or_create_session(body=conv_different) != session_1

    explicit_session = "ses_custom_nanobrowser_123"
    assert sm.get_or_create_session(explicit_header=explicit_session, body=conv_turn_1) == explicit_session


def test_cors_preflight_from_extension():
    _, client = make_client()
    response = client.options(
        "/v1/chat/completions",
        headers={
            "Origin": EXTENSION_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == EXTENSION_ORIGIN


@pytest.mark.parametrize(
    "origin",
    ["https://evil.example.com", "http://192.168.1.10", "null", "http://localhost.evil.com"],
)
def test_foreign_web_origin_is_blocked(origin):
    app, client = make_client()
    captured = {}
    with patch.object(app.state.http_client, "post", side_effect=mock_chat_ok(captured)):
        # Petición "simple" (text/plain): el navegador no hace preflight,
        # así que el proxy debe rechazarla por sí mismo.
        response = client.post(
            "/v1/chat/completions",
            content=json.dumps({"messages": [{"role": "user", "content": "x"}]}),
            headers={"Origin": origin, "Content-Type": "text/plain"},
        )
    assert response.status_code == 403
    assert captured == {}  # nunca se llamó a OpenCode


def test_localhost_origin_allowed():
    _, client = make_client()
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_extra_allowed_origin():
    _, client = make_client(allowed_origins=["https://mi-app.local"])
    assert client.get("/health", headers={"Origin": "https://mi-app.local"}).status_code == 200


def test_non_loopback_host_header_blocked():
    # Protección contra DNS rebinding
    app = create_app(Settings(api_key="oc_sk_x"))
    client = TestClient(app, base_url="http://attacker.example.com")
    assert client.get("/health").status_code == 403


def test_proxy_token_required_when_configured():
    app, client = make_client(proxy_token="ocnb_secret")
    captured = {}
    payload = {"model": "deepseek-v4.1-flash", "messages": [{"role": "user", "content": "hola"}]}
    with patch.object(app.state.http_client, "post", side_effect=mock_chat_ok(captured)):
        assert client.post("/v1/chat/completions", json=payload).status_code == 401
        assert (
            client.post(
                "/v1/chat/completions", json=payload, headers={"Authorization": "Bearer local"}
            ).status_code
            == 401
        )
        assert captured == {}

        ok = client.post(
            "/v1/chat/completions", json=payload, headers={"Authorization": "Bearer ocnb_secret"}
        )
        assert ok.status_code == 200
        # El token local nunca se envía upstream: se sustituye por la clave real
        assert captured["headers"]["Authorization"] == "Bearer oc_sk_server_key_123456"

    # /health sigue accesible sin token (no usa la clave)
    assert client.get("/health").status_code == 200


@pytest.mark.asyncio
async def test_chat_completions_injection_and_forwarding():
    app, client = make_client()
    captured = {}
    with patch.object(app.state.http_client, "post", side_effect=mock_chat_ok(captured)):
        payload = {
            "model": "deepseek-v4.1-flash",
            "messages": [{"role": "user", "content": "Test prompt"}],
            "stream": False,
        }
        response = client.post(
            "/v1/chat/completions",
            json=payload,
            headers={"Origin": EXTENSION_ORIGIN, "Authorization": "Bearer local"},
        )
        assert response.status_code == 200
        assert response.json()["choices"][0]["message"]["content"] == "Mock success response"

        assert captured["url"] == CHAT_URL
        assert captured["headers"]["x-opencode-session"].startswith("ses_")
        assert captured["headers"]["User-Agent"] == "opencode-agent/1.0"
        assert captured["headers"]["Authorization"] == "Bearer oc_sk_server_key_123456"


@pytest.mark.asyncio
async def test_client_oc_sk_key_is_forwarded():
    app, client = make_client()
    captured = {}
    with patch.object(app.state.http_client, "post", side_effect=mock_chat_ok(captured)):
        client.post(
            "/chat/completions",
            json={"messages": [{"role": "user", "content": "x"}]},
            headers={"Authorization": "Bearer oc_sk_client_key"},
        )
    assert captured["headers"]["Authorization"] == "Bearer oc_sk_client_key"


@pytest.mark.asyncio
async def test_models_forwarding():
    app, client = make_client()
    captured = {}

    async def mock_get(url, headers=None, **kwargs):
        captured["url"] = url
        captured["headers"] = headers
        return httpx.Response(
            status_code=200,
            json={
                "object": "list",
                "data": [
                    {"id": "deepseek-v4.1-flash", "object": "model"},
                    {"id": "deepseek-v4-pro", "object": "model"},
                ],
            },
        )

    with patch.object(app.state.http_client, "get", side_effect=mock_get):
        response = client.get("/v1/models")
        assert response.status_code == 200
        assert len(response.json()["data"]) == 2
        assert captured["url"] == MODELS_URL
        assert captured["headers"]["x-opencode-session"] == "ses_discovery"
        assert captured["headers"]["User-Agent"] == "opencode-agent/1.0"


def test_single_model_stub():
    _, client = make_client()
    response = client.get("/v1/models/deepseek-v4.1-flash")
    assert response.status_code == 200
    assert response.json()["id"] == "deepseek-v4.1-flash"


# ----------------------------------------------------------- config/CLI ----

@pytest.fixture
def isolated_config(tmp_path, monkeypatch):
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.chdir(tmp_path)
    for key in ("OPENCODE_API_KEY", "PROXY_TOKEN", "PROXY_PORT", "PROXY_HOST"):
        monkeypatch.delenv(key, raising=False)
    return tmp_path / "cfg" / "config.env"


def test_config_file_roundtrip_and_permissions(isolated_config):
    write_config_file(isolated_config, {"OPENCODE_API_KEY": "oc_sk_abc", "PROXY_PORT": "9090"})
    settings = load_settings()
    assert settings.api_key == "oc_sk_abc"
    assert settings.port == 9090
    import os
    import stat

    if os.name == "posix":
        assert stat.S_IMODE(isolated_config.stat().st_mode) == 0o600


def test_env_overrides_config_file(isolated_config, monkeypatch):
    write_config_file(isolated_config, {"OPENCODE_API_KEY": "oc_sk_file"})
    monkeypatch.setenv("OPENCODE_API_KEY", "oc_sk_env")
    assert load_settings().api_key == "oc_sk_env"


def test_setup_non_interactive(isolated_config, capsys):
    code = cli.main(
        ["setup", "--api-key", "oc_sk_test_123456", "--port", "8181", "--token", "generate",
         "--skip-check", "--yes", "--no-install-service"]
    )
    assert code == 0
    settings = load_settings()
    assert settings.api_key == "oc_sk_test_123456"
    assert settings.port == 8181
    assert settings.proxy_token.startswith("ocnb_")
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8181/v1" in out
    assert settings.proxy_token in out  # se muestra para pegarlo en Nanobrowser


def test_doctor_offline_reports_missing_key(isolated_config, capsys):
    code = cli.main(["doctor", "--offline"])
    assert code == 1
    assert "No OPENCODE_API_KEY configured" in capsys.readouterr().out


def test_systemd_unit_uses_current_python(isolated_config):
    import sys

    unit = service.systemd_unit(None)
    exec_line = next(
        line for line in unit.splitlines() if line.startswith("ExecStart=")
    )
    command = exec_line[len("ExecStart="):]
    if command.startswith('"'):
        chars = []
        index = 1
        while index < len(command):
            ch = command[index]
            if ch == "\\" and index + 1 < len(command) and command[index + 1] in ('"', "\\"):
                chars.append(command[index + 1])
                index += 2
            elif ch == '"':
                break
            else:
                chars.append(ch)
                index += 1
        executable = "".join(chars)
        rest = command[index + 1:].strip()
    else:
        parts = command.split(None, 1)
        executable = parts[0]
        rest = parts[1].strip() if len(parts) > 1 else ""
    assert executable == sys.executable
    assert rest == "-m opencode_nanobrowser_proxy run"


def test_windows_vbs_escapes_paths():
    vbs = service.windows_vbs(None)
    assert 'WshShell.Run ""' in vbs
    assert "opencode_nanobrowser_proxy" in vbs
