import re
import unicodedata

import pytest

from opencode_nanobrowser_proxy import checks, cli, service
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
    ["setup", "run", "ui", "install-service", "uninstall-service", "doctor", "config"],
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
