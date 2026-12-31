import logging
import re
import unicodedata
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

import opencode_nanobrowser_proxy
from opencode_nanobrowser_proxy import checks, cli, service
from opencode_nanobrowser_proxy.app import create_app
from opencode_nanobrowser_proxy.checks import CheckResult
from opencode_nanobrowser_proxy.config import load_settings, write_config_file

CONTROL = re.compile(
    r"\b(?:configuración|clave|puerto|arrancar|comprobar|servicio|guardar|"
    r"guardado|no hay|error al|reinicia|token local|todo en orden|asistente|"
    r"ningún|también)\b",
    re.IGNORECASE,
)
ACCENTS = re.compile(r"[áéíóúñ¿¡]", re.IGNORECASE)


def assert_english(text):
    match = CONTROL.search(text)
    assert match is None, f"control word found: {match.group(0)!r}"
    match = ACCENTS.search(text)
    assert match is None, f"accented character found: {match.group(0)!r}"


def help_output(monkeypatch, capsys, argv):
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    with pytest.raises(SystemExit) as exc:
        cli.main(argv)
    assert exc.value.code == 0
    return capsys.readouterr().out


def test_main_help_is_english(monkeypatch, capsys):
    assert_english(help_output(monkeypatch, capsys, ["--help"]))


@pytest.mark.parametrize(
    "command",
    ["setup", "run", "ui", "install-service", "uninstall-service", "restart", "doctor", "config"],
)
def test_subcommand_help_is_english(monkeypatch, capsys, command):
    assert_english(help_output(monkeypatch, capsys, [command, "--help"]))


@pytest.mark.parametrize(
    "answer",
    ["y", "yes", "s", "si", "sí", "Y", "SÍ", "si\u0301"],
)
def test_ask_yes_no_accepts_english_and_spanish(monkeypatch, answer):
    calls = {"n": 0}

    def fake_input(prompt):
        calls["n"] += 1
        if calls["n"] > 1:
            return "n"
        return answer

    monkeypatch.setattr("builtins.input", fake_input)
    assert cli._ask_yes_no("Prompt") is True


@pytest.mark.parametrize("answer", ["n", "no", "N", "NO"])
def test_ask_yes_no_accepts_no(monkeypatch, answer):
    monkeypatch.setattr("builtins.input", lambda prompt: answer)
    assert cli._ask_yes_no("Prompt") is False


@pytest.mark.parametrize("default", [True, False])
def test_ask_yes_no_empty_returns_default(monkeypatch, default):
    prompts = []
    monkeypatch.setattr("builtins.input", lambda prompt: prompts.append(prompt) or "")
    assert cli._ask_yes_no("Prompt", default=default) is default
    assert ("Y/n" if default else "y/N") in prompts[0]


def test_ask_yes_no_invalid_retries(monkeypatch):
    answers = iter(["maybe", "y"])
    prompts = []
    monkeypatch.setattr(
        "builtins.input", lambda prompt: prompts.append(prompt) or next(answers)
    )
    assert cli._ask_yes_no("Prompt") is True
    assert len(prompts) == 2


def make_cli_config(tmp_path, monkeypatch, values=None):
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
    config_values = {
        "OPENCODE_API_KEY": "oc_sk_test_1234567890",
        "PROXY_TOKEN": "ocnb_test_token",
        "PROXY_PORT": "8080",
    }
    if values:
        config_values.update(values)
    path = cfg_dir / "config.env"
    write_config_file(path, config_values)
    return path


def test_setup_output_is_english(tmp_path, monkeypatch, capsys):
    make_cli_config(tmp_path, monkeypatch)
    code = cli.main(
        [
            "setup",
            "--api-key",
            "oc_sk_test_12345678",
            "--port",
            "8181",
            "--token",
            "generate",
            "--skip-check",
            "--yes",
            "--no-install-service",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "[ok] Configuration saved to" in out
    assert_english(out)


def test_doctor_output_is_english(tmp_path, monkeypatch, capsys):
    make_cli_config(tmp_path, monkeypatch)
    monkeypatch.setattr(
        checks,
        "check_api_key",
        lambda settings: CheckResult(
            True, "The key works (model deepseek-v4.1-flash)."
        ),
    )
    monkeypatch.setattr(
        checks,
        "probe_running_proxy",
        lambda settings: CheckResult(
            True, "The proxy 1.3.0 is running at http://127.0.0.1:8080/v1"
        ),
    )
    code = cli.main(["doctor"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Everything looks good." in out
    assert_english(out)


def test_config_output_is_english(tmp_path, monkeypatch, capsys):
    make_cli_config(tmp_path, monkeypatch)
    code = cli.main(["config"])
    assert code == 0
    out = capsys.readouterr().out
    assert out.startswith("File:")
    assert_english(out)


def test_ui_no_browser_output_is_url_only(tmp_path, monkeypatch, capsys):
    make_cli_config(tmp_path, monkeypatch)
    code = cli.main(["ui", "--no-browser"])
    assert code == 0
    out = capsys.readouterr().out
    assert out.strip().startswith("http://127.0.0.1:8080/ui")
    assert len(out.strip().splitlines()) == 1
    assert_english(out)


def test_nanobrowser_instructions_are_english(tmp_path, monkeypatch):
    path = make_cli_config(tmp_path, monkeypatch)
    text = cli.nanobrowser_instructions(load_settings(path))
    assert "API Key" in text
    assert "Save key" in text
    assert "Test models" in text
    assert "401" in text
    assert_english(text)


def test_service_messages_are_english(tmp_path, monkeypatch):
    monkeypatch.setattr(service.sys, "platform", "linux")
    unit = tmp_path / "opencode-proxy.service"
    monkeypatch.setattr(service, "_systemd_unit_path", lambda: unit)
    monkeypatch.setattr(service, "_systemctl", lambda *args: None)
    install_text = service.install()
    assert "systemd user service installed at" in install_text
    assert_english(install_text)

    monkeypatch.setattr(service.subprocess, "run", lambda *a, **k: None)
    uninstall_text = service.uninstall()
    assert "systemd service removed." in uninstall_text
    assert_english(uninstall_text)

    # Windows messages, with every external command simulated.
    class FakeCompleted:
        returncode = 0
        stdout = ""
        stderr = ""

    monkeypatch.setattr(service.sys, "platform", "win32")
    monkeypatch.setattr(service.subprocess, "run", lambda *a, **k: FakeCompleted())

    def fake_windows_popen(cmd, **kwargs):
        pid_path = service.pid_file()
        pid_path.parent.mkdir(parents=True, exist_ok=True)
        pid_path.write_text("12345", encoding="utf-8")

    monkeypatch.setattr(service.subprocess, "Popen", fake_windows_popen)

    win_install = service.install()
    assert "Automatic startup installed at" in win_install
    assert_english(win_install)

    restart_text = service.restart()
    assert restart_text.startswith("Proxy service restarted.")
    assert_english(restart_text)

    win_uninstall = service.uninstall()
    assert "Automatic startup removed." in win_uninstall
    assert_english(win_uninstall)


TOKEN = "ocnb_test_token"
KEY = "oc_sk_test_1234567890"


def make_ui_client(tmp_path, monkeypatch):
    cfg_dir = tmp_path / "cfg"
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(cfg_dir))
    monkeypatch.chdir(tmp_path)
    for name in (
        "OPENCODE_API_KEY",
        "PROXY_TOKEN",
        "PROXY_PORT",
        "PROXY_HOST",
        "DEFAULT_MODEL",
        "ALLOWED_ORIGINS",
        "ALLOWED_HOSTS",
    ):
        monkeypatch.delenv(name, raising=False)
    path = cfg_dir / "config.env"
    write_config_file(
        path,
        {"OPENCODE_API_KEY": KEY, "PROXY_TOKEN": TOKEN, "PROXY_PORT": "8080"},
    )
    settings = load_settings(path)
    app = create_app(settings)
    client = TestClient(app, base_url="http://127.0.0.1:8080")
    return app, client, path


def write_headers(origin="http://127.0.0.1:8080", content_type="application/json"):
    return {
        "Authorization": f"Bearer {TOKEN}",
        "Origin": origin,
        "Content-Type": content_type,
    }


def assert_config_error(response, status, message, field):
    assert response.status_code == status
    data = response.json()
    assert set(data) == {"ok", "error", "field"}
    assert data["ok"] is False
    assert data["error"] == message
    assert data["field"] == field
    assert_english(data["error"])


def test_api_config_errors_are_english(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)

    assert_config_error(
        client.post(
            "/api/config",
            headers=write_headers(content_type="text/plain"),
            content="{}",
        ),
        415,
        "Content-Type must be application/json.",
        "content_type",
    )
    response = client.post(
        "/api/config",
        headers=write_headers(origin="http://evil.example"),
        json={},
    )
    assert response.status_code == 403
    guard_data = response.json()
    assert guard_data == {
        "error": {"message": "Origin not allowed", "type": "proxy_forbidden"}
    }
    assert_english(guard_data["error"]["message"])
    assert_config_error(
        client.post(
            "/api/config",
            headers=write_headers(origin="https://localhost:8080"),
            json={},
        ),
        403,
        "Origin not allowed for writes.",
        "origin",
    )
    assert_config_error(
        client.post("/api/config", headers=write_headers(), content=b"{not json"),
        422,
        "Invalid JSON.",
        None,
    )
    assert_config_error(
        client.post("/api/config", headers=write_headers(), json=["x"]),
        422,
        "The body must be a JSON object.",
        None,
    )
    assert_config_error(
        client.post("/api/config", headers=write_headers(), json={"nope": 1}),
        422,
        "Unknown field: nope.",
        "nope",
    )
    assert_config_error(
        client.post("/api/config", headers=write_headers(), json={"api_key": 123}),
        422,
        "The API key must be text.",
        "api_key",
    )
    assert_config_error(
        client.post(
            "/api/config",
            headers=write_headers(),
            json={"api_key": "not a valid key"},
        ),
        422,
        "The API key must start with 'oc_sk_' and must not contain spaces, newlines, '=' or quotes.",
        "api_key",
    )
    assert_config_error(
        client.post("/api/config", headers=write_headers(), json={"port": 80}),
        422,
        "The port must be an integer between 1024 and 65535.",
        "port",
    )
    assert_config_error(
        client.post(
            "/api/config", headers=write_headers(), json={"token_enabled": "yes"}
        ),
        422,
        "token_enabled must be a boolean.",
        "token_enabled",
    )
    with patch(
        "opencode_nanobrowser_proxy.app.write_config_file",
        side_effect=OSError("disk full"),
    ):
        assert_config_error(
            client.post(
                "/api/config",
                headers=write_headers(),
                json={"port": 9090},
            ),
            500,
            "Could not save the configuration.",
            None,
        )


def test_api_test_key_errors_are_english(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)

    response = client.post(
        "/api/test-key",
        headers=write_headers(),
        json={"api_key": "bad key"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "ok": False,
        "error": "The key does not have the expected format.",
    }
    assert_english(response.json()["error"])

    with patch(
        "opencode_nanobrowser_proxy.app.check_api_key",
        side_effect=RuntimeError("boom"),
    ):
        response = client.post(
            "/api/test-key",
            headers=write_headers(),
            json={"api_key": KEY},
        )
    assert response.status_code == 200
    assert response.json() == {"ok": False, "error": "Could not test the key."}
    assert_english(response.json()["error"])


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code
        self.text = "upstream detail that must not leak"


@pytest.mark.parametrize(
    "status_code,expected",
    [
        (200, "The key works (model deepseek-v4.1-flash)."),
        (
            401,
            "OpenCode Go rejected the key (HTTP 401). Check it at https://opencode.ai/console",
        ),
        (
            403,
            "OpenCode Go rejected the key (HTTP 403). Check it at https://opencode.ai/console",
        ),
        (502, "OpenCode Go responded HTTP 502."),
    ],
)
def test_check_api_key_messages_are_english(monkeypatch, status_code, expected):
    settings = load_settings()
    settings.api_key = KEY
    monkeypatch.setattr(
        "opencode_nanobrowser_proxy.checks.httpx.post",
        lambda *a, **k: FakeResponse(status_code),
    )
    result = checks.check_api_key(settings, api_key=KEY)
    assert result.ok is (status_code == 200)
    assert result.message == expected
    assert_english(result.message)


def test_check_api_key_timeout_message_is_english(monkeypatch):
    settings = load_settings()
    settings.api_key = KEY

    def raise_timeout(*args, **kwargs):
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr("opencode_nanobrowser_proxy.checks.httpx.post", raise_timeout)
    result = checks.check_api_key(settings, api_key=KEY)
    assert result.ok is False
    assert result.message == "The request to OpenCode Go timed out."
    assert_english(result.message)


def test_logs_are_english_and_secret_free(tmp_path, monkeypatch, caplog):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    caplog.set_level(logging.DEBUG)

    response = client.post(
        "/api/config",
        headers=write_headers(origin="http://evil.example"),
        json={},
    )
    assert response.status_code == 403

    with patch(
        "opencode_nanobrowser_proxy.app.check_api_key",
        side_effect=RuntimeError("boom"),
    ):
        response = client.post(
            "/api/test-key",
            headers=write_headers(),
            json={"api_key": KEY},
        )
    assert response.status_code == 200

    text = "\n".join(record.getMessage() for record in caplog.records)
    assert "Request rejected: Origin not allowed" in text
    assert "Error testing the OpenCode Go key" in text
    assert_english(text)
    assert KEY not in text
    assert TOKEN not in text


def test_ui_page_is_english(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/ui")
    assert response.status_code == 200
    html = response.text

    assert re.search(r'<html[^>]*\blang="en"', html)
    assert_english(html)

    for phrase in (
        "OpenCode Proxy — Configuration",
        "Local token",
        "Loading configuration...",
        "Saved.",
        "Testing the key...",
        "Connected. The model ",
        "responded correctly.",
        "Restart the proxy or service to apply the port/token.",
        "New local token: ",
        "Paste the local token to continue.",
        "Enter the local token.",
        "Token missing or incorrect",
        "(no key)",
        "Save",
        "Test key",
        "Reload",
        "OpenCode Go API key",
        "Local port",
        "Require local token for Nanobrowser",
        "How to use it in Nanobrowser",
    ):
        assert phrase in html, phrase

    for label in ("API Key", "Save key"):
        assert label in html


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_readmes_have_english_outputs_and_spanish_note():
    english = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    spanish = (REPO_ROOT / "README.es.md").read_text(encoding="utf-8")
    phrases = [
        "[ok] Configuration saved to",
        "The key works (model deepseek-v4.1-flash).",
        "Everything looks good.",
        "File:",
        "OpenCode proxy 1.4.0 at http://127.0.0.1:8080/v1 (local token: yes)",
        "systemd user service installed at",
        "and started.",
        "systemd service removed.",
        "| `opencode-proxy restart` |",
        "Loading configuration...",
        "Saved.",
        "Testing the key...",
        "Connected. The model deepseek-v4.1-flash responded correctly.",
        "Restart the proxy or service to apply the port/token.",
    ]
    old_spanish = (
        "No hay OPENCODE_API_KEY",
        "Todo en orden",
        "Archivo:",
        "Configuración guardada",
    )
    for name, text in (("README.md", english), ("README.es.md", spanish)):
        for phrase in phrases:
            assert phrase in text, (name, phrase)
        for old in old_spanish:
            assert old not in text, (name, old)
        for label in ("API Key", "Save key", "Test models"):
            assert label in text, (name, label)

    assert (
        "> Nota: desde la versión 1.3.0 los mensajes del programa y de la interfaz web están en inglés."
        in spanish
    )


def test_version_is_1_4_0():
    assert opencode_nanobrowser_proxy.__version__ == "1.4.0"
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'dynamic = ["version"]' in pyproject


def test_invalid_port_error_is_english(tmp_path, monkeypatch):
    cfg_dir = tmp_path / "cfg"
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(cfg_dir))
    monkeypatch.chdir(tmp_path)
    for name in ("OPENCODE_API_KEY", "PROXY_TOKEN", "PROXY_PORT", "PROXY_HOST"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PROXY_PORT", "not-a-number")
    with pytest.raises(ValueError) as exc:
        load_settings()
    assert "PROXY_PORT" in str(exc.value)
    assert_english(str(exc.value))
