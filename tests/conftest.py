"""Shared test guards: tests never touch the real machine (design D10)."""

import os
import subprocess

import pytest

# Commands that would change real user state (Startup folder, registry, services).
BLOCKED_COMMANDS = {"wscript", "reg", "systemctl", "launchctl", "powershell"}


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "real_powershell: test may run the real powershell command (only PowerShell is allowed)",
    )


def _command_name(cmd):
    if isinstance(cmd, bytes):
        cmd = cmd.decode("utf-8", "replace")
    if isinstance(cmd, str):
        text = cmd.lstrip()
        if not text:
            return ""
        if text.startswith('"'):
            token = text[1:].split('"', 1)[0]
        else:
            token = text.split()[0]
    elif isinstance(cmd, (list, tuple)) and cmd:
        token = str(cmd[0])
    else:
        return ""
    base = os.path.basename(token.strip('"'))
    if base.lower().endswith(".exe"):
        base = base[:-4]
    return base.lower()


@pytest.fixture(autouse=True)
def _isolated_machine(tmp_path, monkeypatch, request):
    """Point every user folder to a temporary directory and block real commands."""
    home = tmp_path / "home"
    appdata = tmp_path / "appdata"
    xdg = tmp_path / "xdg"
    for folder in (home, appdata, xdg):
        folder.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    real_powershell_allowed = (
        request.node.get_closest_marker("real_powershell") is not None
    )

    real_popen = subprocess.Popen

    def guarded_popen(args, *call_args, **kwargs):
        name = _command_name(args)
        if name in BLOCKED_COMMANDS:
            if name == "powershell" and real_powershell_allowed:
                return real_popen(args, *call_args, **kwargs)
            # pytest.fail raises a BaseException, so production code cannot swallow it.
            pytest.fail(
                "Test tried to run a real external command (%s): %r"
                % (name, args),
                pytrace=False,
            )
        return real_popen(args, *call_args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", guarded_popen)
