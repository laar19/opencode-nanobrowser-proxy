"""`opencode-proxy restart`: restarts the service created by `install-service`."""

import subprocess

import pytest

from opencode_nanobrowser_proxy import cli, service


@pytest.fixture
def commands(tmp_path, monkeypatch):
    """Isolated home and a record of every external command, in order."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(tmp_path / "cfg"))
    calls = []
    failing = {}

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        stderr = failing.get(cmd[1], failing.get(cmd[2], ""))
        return subprocess.CompletedProcess(cmd, 1 if stderr else 0, stdout="", stderr=stderr)

    monkeypatch.setattr(service.subprocess, "run", fake_run)
    monkeypatch.setattr(service.subprocess, "Popen", lambda cmd, **kwargs: calls.append(cmd))
    monkeypatch.setattr(service.shutil, "which", lambda name: f"/usr/bin/{name}")
    calls_and_failures = type("Commands", (), {"calls": calls, "failing": failing})
    return calls_and_failures


def use_platform(monkeypatch, name):
    monkeypatch.setattr(service.sys, "platform", name)


def write_launcher(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("launcher", encoding="utf-8")
    return path


def test_restart_linux_restarts_the_unit(commands, monkeypatch, capsys):
    use_platform(monkeypatch, "linux")
    unit = write_launcher(service._systemd_unit_path())

    assert cli.main(["restart"]) == 0

    assert commands.calls == [["systemctl", "--user", "restart", "opencode-proxy.service"]]
    assert unit.read_text(encoding="utf-8") == "launcher"
    assert "Proxy service restarted." in capsys.readouterr().out


def test_restart_linux_reports_systemctl_failure(commands, monkeypatch, capsys):
    use_platform(monkeypatch, "linux")
    write_launcher(service._systemd_unit_path())
    commands.failing["restart"] = "unit is masked"

    assert cli.main(["restart"]) == 1

    assert "unit is masked" in capsys.readouterr().out


@pytest.mark.parametrize("platform", ["linux", "darwin", "win32"])
def test_restart_without_service_changes_nothing(commands, monkeypatch, capsys, platform):
    use_platform(monkeypatch, platform)
    monkeypatch.setattr(service, "stop_running", lambda: commands.calls.append("stop"))

    assert cli.main(["restart"]) == 1

    out = capsys.readouterr().out
    assert "Automatic startup is not installed" in out
    assert "opencode-proxy install-service" in out
    assert commands.calls == []


def test_restart_macos_unloads_then_loads(commands, monkeypatch):
    use_platform(monkeypatch, "darwin")
    plist = write_launcher(service._launchd_plist_path())

    assert cli.main(["restart"]) == 0

    assert commands.calls == [
        ["launchctl", "unload", str(plist)],
        ["launchctl", "load", "-w", str(plist)],
    ]
    assert plist.read_text(encoding="utf-8") == "launcher"


def test_restart_macos_reports_load_failure(commands, monkeypatch, capsys):
    use_platform(monkeypatch, "darwin")
    write_launcher(service._launchd_plist_path())
    commands.failing["load"] = "bad plist"

    assert cli.main(["restart"]) == 1

    assert "launchctl load failed: bad plist" in capsys.readouterr().out


def test_restart_windows_stops_old_process_before_launching(commands, monkeypatch):
    use_platform(monkeypatch, "win32")
    vbs = write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)
    write_launcher(service.pid_file()).write_text("4321")
    monkeypatch.setattr(service.os, "kill", lambda pid, sig: commands.calls.append(["kill", pid]))

    assert cli.main(["restart"]) == 0

    assert commands.calls == [["kill", 4321], ["wscript.exe", str(vbs)]]


def test_restart_windows_starts_a_stopped_service(commands, monkeypatch):
    use_platform(monkeypatch, "win32")
    vbs = write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)

    assert cli.main(["restart"]) == 0

    assert commands.calls == [["wscript.exe", str(vbs)]]


def test_restart_windows_reports_launcher_failure(commands, monkeypatch, capsys):
    use_platform(monkeypatch, "win32")
    write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)

    def broken_popen(cmd, **kwargs):
        raise FileNotFoundError("wscript.exe not found")

    monkeypatch.setattr(service.subprocess, "Popen", broken_popen)

    assert cli.main(["restart"]) == 1

    assert "wscript.exe not found" in capsys.readouterr().out
