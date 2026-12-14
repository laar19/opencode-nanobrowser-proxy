import re
import unicodedata

import pytest

from opencode_nanobrowser_proxy import cli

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
