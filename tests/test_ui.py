import json
import logging
import os
import stat
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from opencode_nanobrowser_proxy import cli
from opencode_nanobrowser_proxy.app import create_app
from opencode_nanobrowser_proxy.checks import CheckResult
from opencode_nanobrowser_proxy.config import load_settings, write_config_file

TOKEN = "ocnb_test_token"
KEY = "oc_sk_test_1234567890"


def make_ui_client(tmp_path, monkeypatch, config_values=None, env=None):
    cfg_dir = tmp_path / "cfg"
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(cfg_dir))
    monkeypatch.chdir(tmp_path)
    for key in (
        "OPENCODE_API_KEY",
        "PROXY_TOKEN",
        "PROXY_PORT",
        "PROXY_HOST",
        "DEFAULT_MODEL",
        "ALLOWED_ORIGINS",
        "ALLOWED_HOSTS",
    ):
        monkeypatch.delenv(key, raising=False)

    values = {
        "OPENCODE_API_KEY": KEY,
        "PROXY_TOKEN": TOKEN,
        "PROXY_PORT": "8080",
    }
    if config_values is not None:
        values.update(config_values)

    path = cfg_dir / "config.env"
    write_config_file(path, values)
    if env:
        for name, value in env.items():
            monkeypatch.setenv(name, value)

    settings = load_settings(path)
    app = create_app(settings)
    client = TestClient(app, base_url="http://127.0.0.1:8080")
    return app, client, path


def auth(token=TOKEN):
    return {"Authorization": f"Bearer {token}"}


def write_headers(origin="http://127.0.0.1:8080", content_type="application/json"):
    return {
        **auth(),
        "Origin": origin,
        "Content-Type": content_type,
    }


def test_api_config_requires_token(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/api/config")
    assert response.status_code == 401


def test_api_config_masks_key_and_reports_settings(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["api_key"] == "oc_sk_***7890"
    assert data["token_enabled"] is True
    assert data["host"] == "127.0.0.1"
    assert data["port"] == 8080
    assert data["default_model"] == "deepseek-v4.1-flash"
    assert data["overridden_by_env"] == []
    assert KEY not in response.text
    assert TOKEN not in response.text


def test_api_config_null_key(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"OPENCODE_API_KEY": ""},
    )
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 200
    assert response.json()["api_key"] is None


def test_api_config_reports_env_override(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(
        tmp_path,
        monkeypatch,
        env={"PROXY_PORT": "9090"},
    )
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 200
    data = response.json()
    assert data["port"] == 9090
    assert "port" in data["overridden_by_env"]


def test_post_config_saves_key_and_preserves_other_keys(tmp_path, monkeypatch):
    _, client, path = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"DEFAULT_MODEL": "deepseek-v4.1-flash", "LOG_LEVEL": "DEBUG"},
    )
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["ok"] is True
    assert data["restart_required"] is False
    assert data["config"]["api_key"] == "oc_sk_***7890"

    content = path.read_text()
    assert "OPENCODE_API_KEY=oc_sk_new_key_1234567890\n" in content
    assert "DEFAULT_MODEL=deepseek-v4.1-flash\n" in content
    assert "LOG_LEVEL=DEBUG\n" in content
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


@pytest.mark.parametrize(
    "bad_key",
    [
        "oc_sk_bad\nkey",
        "oc_sk_bad=key",
        'oc_sk_bad"key',
        "oc_sk_bad key",
    ],
)
def test_post_config_rejects_key_injection(tmp_path, monkeypatch, bad_key):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": bad_key},
    )
    assert response.status_code == 422, response.text
    assert response.json()["ok"] is False
    assert path.read_text() == before


@pytest.mark.parametrize("bad_port", [1023, 65536, "8080", True, 8080.5])
def test_post_config_rejects_invalid_port(tmp_path, monkeypatch, bad_port):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"port": bad_port},
    )
    assert response.status_code == 422, response.text
    assert response.json()["ok"] is False
    assert path.read_text() == before


def test_post_config_restart_required_only_on_real_change(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.post("/api/config", headers=write_headers(), json={"port": 9090})
    assert response.status_code == 200
    assert response.json()["restart_required"] is True

    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.post("/api/config", headers=write_headers(), json={"port": 8080})
    assert response.status_code == 200
    assert response.json()["restart_required"] is False

    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.post("/api/config", headers=write_headers(), json={"token_enabled": False})
    assert response.status_code == 200
    assert response.json()["restart_required"] is True

    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.post("/api/config", headers=write_headers(), json={"token_enabled": True})
    assert response.status_code == 200
    assert response.json()["restart_required"] is False

    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": "oc_sk_other_key_1234567890"},
    )
    assert response.status_code == 200
    assert response.json()["restart_required"] is False


def test_post_config_generates_token_once(tmp_path, monkeypatch):
    _, client, path = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"PROXY_TOKEN": ""},
    )
    response = client.post(
        "/api/config",
        headers={"Origin": "http://127.0.0.1:8080", "Content-Type": "application/json"},
        json={"token_enabled": True},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    token = data.get("token")
    assert token is not None
    assert token.startswith("ocnb_")
    assert f"PROXY_TOKEN={token}\n" in path.read_text()

    later = client.get("/api/config")
    assert later.status_code in (200, 401)
    assert token not in later.text


def test_post_config_atomic_failure_preserves_original(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    original = path.read_text()

    def boom(*args, **kwargs):
        raise OSError("replace failed")

    monkeypatch.setattr("opencode_nanobrowser_proxy.config.os.replace", boom)
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 500, response.text
    assert path.read_text() == original
    assert not list(path.parent.glob(".config.*.tmp"))


def test_post_config_follows_symlink(tmp_path, monkeypatch):
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir()
    target = cfg_dir / "real.env"
    link = cfg_dir / "config.env"
    write_config_file(
        target,
        {"OPENCODE_API_KEY": KEY, "PROXY_TOKEN": TOKEN, "PROXY_PORT": "8080"},
    )
    try:
        link.symlink_to(target.name)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip(
                "Creating symlinks needs a Windows privilege this account lacks "
                "(WinError 1314)"
            )
        raise

    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(cfg_dir))
    monkeypatch.chdir(tmp_path)
    for key in ("OPENCODE_API_KEY", "PROXY_TOKEN", "PROXY_PORT", "PROXY_HOST"):
        monkeypatch.delenv(key, raising=False)

    settings = load_settings(link)
    app = create_app(settings)
    client = TestClient(app, base_url="http://127.0.0.1:8080")

    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": "oc_sk_symlink_key_1234567890"},
    )
    assert response.status_code == 200, response.text
    assert "OPENCODE_API_KEY=oc_sk_symlink_key_1234567890\n" in target.read_text()
    assert link.is_symlink()
    if os.name == "posix":
        assert stat.S_IMODE(target.stat().st_mode) == 0o600


def test_api_config_rejects_client_oc_sk_token(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get(
        "/api/config",
        headers={"Authorization": "Bearer oc_sk_client_key_1234567890"},
    )
    assert response.status_code == 401


def test_post_config_requires_token(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers={
            "Origin": "http://127.0.0.1:8080",
            "Content-Type": "application/json",
        },
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 401
    assert path.read_text() == before


def test_post_config_rejects_missing_origin(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers={**auth(), "Content-Type": "application/json"},
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 403
    assert response.json()["field"] == "origin"
    assert path.read_text() == before


def test_post_config_rejects_extension_origin(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(
            origin="chrome-extension://imbddededgmcgfhfpcjmijokokekbkal"
        ),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 403
    assert path.read_text() == before


def test_post_config_rejects_foreign_origin(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(origin="https://evil.example"),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 403
    assert path.read_text() == before


def test_post_config_rejects_other_localhost_port(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(origin="http://localhost:9999"),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 403
    assert path.read_text() == before


def test_post_config_allows_allowed_host_origin(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"ALLOWED_HOSTS": "mi-host.local"},
    )
    response = client.post(
        "/api/config",
        headers=write_headers(origin="http://mi-host.local:8080"),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 200, response.text


def test_post_config_requires_json_content_type(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(content_type="text/plain"),
        content=json.dumps({"api_key": "oc_sk_new_key_1234567890"}),
    )
    assert response.status_code == 415
    assert response.json()["field"] == "content_type"
    assert path.read_text() == before


@pytest.mark.parametrize(
    "body",
    [
        {"unknown": "value"},
        ["not", "an", "object"],
    ],
)
def test_post_config_rejects_invalid_body_shape(tmp_path, monkeypatch, body):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post("/api/config", headers=write_headers(), json=body)
    assert response.status_code == 422
    assert path.read_text() == before


def test_post_config_rejects_malformed_json(tmp_path, monkeypatch):
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    before = path.read_text()
    response = client.post(
        "/api/config",
        headers=write_headers(),
        content="{not json",
    )
    assert response.status_code == 422
    assert path.read_text() == before


def test_api_config_rejects_disallowed_host(tmp_path, monkeypatch):
    app, _, _ = make_ui_client(tmp_path, monkeypatch)
    client = TestClient(app, base_url="http://evil.example")
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 403


def test_new_key_is_used_by_next_chat_request(tmp_path, monkeypatch):
    app, client, _ = make_ui_client(tmp_path, monkeypatch)
    captured = {}

    async def mock_post(url, headers=None, json=None, **kwargs):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return httpx.Response(
            status_code=200,
            json={
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "ok"},
                        "finish_reason": "stop",
                    }
                ],
            },
        )

    with patch.object(app.state.http_client, "post", side_effect=mock_post):
        response = client.post(
            "/api/config",
            headers=write_headers(),
            json={"api_key": "oc_sk_new_key_1234567890"},
        )
        assert response.status_code == 200, response.text
        chat = client.post(
            "/v1/chat/completions",
            headers=auth(),
            json={
                "model": "deepseek-v4.1-flash",
                "messages": [{"role": "user", "content": "hola"}],
                "stream": False,
            },
        )
        assert chat.status_code == 200, chat.text

    assert captured["headers"]["Authorization"] == "Bearer oc_sk_new_key_1234567890"


def test_api_test_key_success(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    with patch(
        "opencode_nanobrowser_proxy.app.check_api_key",
        return_value=CheckResult(True, "ok"),
    ) as mocked:
        response = client.post(
            "/api/test-key",
            headers=write_headers(),
            json={"api_key": "oc_sk_test_key_1234567890"},
        )
    assert response.status_code == 200, response.text
    assert response.json() == {
        "ok": True,
        "model": "deepseek-v4.1-flash",
    }
    assert mocked.call_args.args[2] == 10.0


def test_api_test_key_failure_does_not_echo_key(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    key = "oc_sk_failing_key_1234567890"
    with patch(
        "opencode_nanobrowser_proxy.app.check_api_key",
        return_value=CheckResult(False, "The key does not work"),
    ):
        response = client.post(
            "/api/test-key",
            headers=write_headers(),
            json={"api_key": key},
        )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["ok"] is False
    assert data["error"] == "The key does not work"
    assert key not in response.text


def test_api_test_key_without_saved_key(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"OPENCODE_API_KEY": ""},
    )
    with patch("opencode_nanobrowser_proxy.app.check_api_key") as mocked:
        response = client.post(
            "/api/test-key",
            headers=write_headers(),
            json={},
        )
    assert response.status_code == 200
    assert response.json() == {
        "ok": False,
        "error": "No API key configured.",
    }
    mocked.assert_not_called()


def test_api_test_key_does_not_log_secrets(tmp_path, monkeypatch, caplog):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    key = "oc_sk_secret_key_1234567890"
    caplog.set_level(logging.DEBUG)

    with patch(
        "opencode_nanobrowser_proxy.app.check_api_key",
        side_effect=httpx.ConnectError("boom"),
    ):
        response = client.post(
            "/api/test-key",
            headers=write_headers(),
            json={"api_key": key},
        )

    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert key not in caplog.text
    assert TOKEN not in caplog.text


def test_api_test_key_rejects_unknown_field(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.post(
        "/api/test-key",
        headers=write_headers(),
        json={"unknown": "x"},
    )
    assert response.status_code == 422


def test_ui_page_is_public_with_security_headers(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/ui")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" in response.headers
    assert KEY not in response.text
    assert TOKEN not in response.text
    assert "sessionStorage" in response.text
    assert "history.replaceState" in response.text


def test_ui_page_rejects_disallowed_host(tmp_path, monkeypatch):
    app, _, _ = make_ui_client(tmp_path, monkeypatch)
    client = TestClient(app, base_url="http://evil.example")
    response = client.get("/ui")
    assert response.status_code == 403


def test_api_errors_have_no_store(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/api/config")
    assert response.status_code == 401
    assert response.headers["cache-control"] == "no-store"


def test_cli_ui_no_browser_with_token(tmp_path, monkeypatch, capsys):
    _, _, path = make_ui_client(tmp_path, monkeypatch)
    code = cli.main(["ui", "--no-browser", "--config", str(path)])
    assert code == 0
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8080/ui#token=" in out
    assert TOKEN in out


def test_cli_ui_no_browser_without_token(tmp_path, monkeypatch, capsys):
    _, _, path = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"PROXY_TOKEN": ""},
    )
    code = cli.main(["ui", "--no-browser", "--config", str(path)])
    assert code == 0
    out = capsys.readouterr().out
    assert "http://127.0.0.1:8080/ui" in out
    assert "#token=" not in out


def test_cli_ui_opens_browser_once(tmp_path, monkeypatch):
    _, _, path = make_ui_client(tmp_path, monkeypatch)
    with patch("opencode_nanobrowser_proxy.cli.webbrowser.open") as opened:
        code = cli.main(["ui", "--config", str(path)])
    assert code == 0
    opened.assert_called_once()
    url = opened.call_args.args[0]
    assert url.startswith("http://127.0.0.1:8080/ui#token=")
    assert TOKEN in url


def test_nanobrowser_instructions_mentions_save_key(tmp_path, monkeypatch):
    _, _, path = make_ui_client(tmp_path, monkeypatch)
    text = cli.nanobrowser_instructions(load_settings(path))
    assert "Save key" in text
    assert "local token" in text


def test_non_ascii_token_is_rejected_without_500(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    for path in ("/api/config", "/v1/models"):
        response = client.get(
            path,
            headers={"Authorization": b"Bearer \xc3\xb1and\xc3\xba"},
        )
        assert response.status_code == 401, (path, response.status_code, response.text)


def test_post_config_repairs_previous_file_mode(tmp_path, monkeypatch):
    if os.name != "posix":
        pytest.skip("Los bits de modo POSIX no aplican en Windows")
    _, client, path = make_ui_client(tmp_path, monkeypatch)
    os.chmod(path, 0o644)
    assert stat.S_IMODE(path.stat().st_mode) == 0o644
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": "oc_sk_new_key_1234567890"},
    )
    assert response.status_code == 200, response.text
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_post_config_does_not_log_key_or_token(tmp_path, monkeypatch, caplog):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    key = "oc_sk_new_secret_1234567890"
    caplog.set_level(logging.DEBUG)
    response = client.post(
        "/api/config",
        headers=write_headers(),
        json={"api_key": key},
    )
    assert response.status_code == 200, response.text
    assert key not in caplog.text
    assert TOKEN not in caplog.text
