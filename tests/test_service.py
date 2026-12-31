"""`opencode-proxy restart`: restarts the service created by `install-service`."""

import json
import os
import signal
import subprocess
import sys
import time
import types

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


# ------------------------------------------------------------ Windows ----


def _ok_query(name, command_line):
    return subprocess.CompletedProcess(
        ["powershell"],
        0,
        stdout=json.dumps({"Name": name, "CommandLine": command_line}),
        stderr="",
    )


def _gone():
    return subprocess.CompletedProcess(["powershell"], 0, stdout="", stderr="")


def _sequence_runner(win, *responses):
    """Answer each PowerShell query with the next response (the last repeats)."""
    queue = list(responses)

    def handler(cmd, kwargs):
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, BaseException):
            raise item
        return item

    win.query_handler = handler


def _patch_popen(monkeypatch, pid_to_write=None, events=None):
    popens = []

    def fake_popen(cmd, **kwargs):
        popens.append(list(cmd))
        if events is not None:
            events.append(list(cmd))
        if pid_to_write is not None:
            path = service.pid_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(pid_to_write), encoding="utf-8")
        return types.SimpleNamespace(pid=999)

    monkeypatch.setattr(service.subprocess, "Popen", fake_popen)
    return popens


@pytest.fixture
def win(tmp_path, monkeypatch):
    """Windows platform, isolated folders and shortened wait constants."""
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    use_platform(monkeypatch, "win32")
    constants = {
        "WINDOWS_START_TIMEOUT": 0.05,
        "WINDOWS_STOP_TIMEOUT": 0.05,
        "WINDOWS_POLL_INTERVAL": 0.005,
        "WINDOWS_QUERY_TIMEOUT": 0.5,
    }
    for name, value in constants.items():
        monkeypatch.setattr(service, name, value, raising=False)
    state = types.SimpleNamespace(
        query_handler=None,
        query_calls=0,
        run_commands=[],
        run_kwargs=[],
    )

    def fake_run(cmd, *args, **kwargs):
        state.run_commands.append(list(cmd))
        state.run_kwargs.append(kwargs)
        name = str(cmd[0]).lower() if cmd else ""
        if name in ("powershell", "powershell.exe"):
            state.query_calls += 1
            if state.query_handler is not None:
                return state.query_handler(cmd, kwargs)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(service.subprocess, "run", fake_run)
    state.constants = constants
    return state


def _write_pid_file(text):
    path = service.pid_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _assert_query_command(win, index=0):
    cmd = win.run_commands[index]
    kwargs = win.run_kwargs[index]
    assert str(cmd[0]).lower() in ("powershell", "powershell.exe")
    assert "-NoProfile" in cmd
    assert "-NonInteractive" in cmd
    assert "-Command" in cmd
    assert "Get-CimInstance Win32_Process" in " ".join(cmd)
    assert kwargs.get("capture_output") is True
    assert kwargs.get("text") is True
    assert kwargs.get("encoding", "").lower().replace("_", "-") == "utf-8"
    assert kwargs.get("errors") == "replace"
    assert kwargs.get("timeout") == win.constants["WINDOWS_QUERY_TIMEOUT"]
    if os.name == "nt":
        assert kwargs.get("creationflags", 0) & subprocess.CREATE_NO_WINDOW
    script = " ".join(cmd)
    assert "[Console]::OutputEncoding" in script
    assert "UTF8" in script.upper()
    assert "ErrorActionPreference" in script
    assert "Stop" in script


OUR_PROXIES = [
    (
        "pythonw.exe",
        '"C:\\Users\\me\\uv\\pythonw.exe"  "-m" "opencode_nanobrowser_proxy" "run" '
        '"--log-file" "C:\\Users\\me\\AppData\\Roaming\\opencode-nanobrowser-proxy\\proxy.log"',
    ),
    (
        "python.exe",
        "python.exe -m opencode_nanobrowser_proxy run --port 8090 --config C:\\cfg\\config.env",
    ),
    (
        "opencode-proxy.exe",
        '"C:\\Users\\me\\.local\\bin\\opencode-proxy.exe" "run" "--config" "C:\\cfg\\config.env"',
    ),
    (
        "opencode-nanobrowser-proxy.exe",
        "C:\\Users\\me\\.local\\bin\\opencode-nanobrowser-proxy.exe run --config C:\\cfg\\config.env",
    ),
    (
        "opencode-proxy",
        "opencode-proxy run --config C:\\cfg\\config.env",
    ),
    (
        "python.exe",
        'python.exe "C:\\proj\\opencode-nanobrowser-proxy-script.py" run',
    ),
]

NOT_OUR_PROXIES = [
    ("PING.EXE", "PING.EXE -n 600 127.0.0.1"),
    (
        "python.exe",
        "python.exe -m pytest C:\\work\\opencode-nanobrowser-proxy\\tests\\test_service.py",
    ),
    ("opencode.exe", '"C:\\bin\\opencode.exe" run'),
    ("python.exe", "python -m opencode_nanobrowser_proxy doctor"),
    (
        "python.exe",
        '"C:\\work\\opencode-nanobrowser-proxy\\python.exe" -m pytest',
    ),
]


@pytest.mark.parametrize("image,command_line", OUR_PROXIES)
def test_stop_running_recognises_our_proxy(win, monkeypatch, image, command_line):
    pid_path = _write_pid_file("4321")
    _sequence_runner(win, _ok_query(image, command_line), _gone())
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    assert service.stop_running() is True

    assert kills == [(4321, signal.SIGTERM)]
    assert not pid_path.exists()
    assert win.query_calls >= 2
    _assert_query_command(win)


@pytest.mark.parametrize("image,command_line", NOT_OUR_PROXIES)
def test_stop_running_leaves_other_programs_alone(win, monkeypatch, image, command_line):
    pid_path = _write_pid_file("4321")
    _sequence_runner(win, _ok_query(image, command_line))
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    assert service.stop_running() is False

    assert kills == []
    assert not pid_path.exists()
    assert win.query_calls == 1


def test_stop_running_discards_pid_file_when_process_is_gone(win, monkeypatch):
    pid_path = _write_pid_file("4321")
    _sequence_runner(win, _gone())
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    assert service.stop_running() is False
    assert kills == []
    assert not pid_path.exists()
    assert win.query_calls == 1


@pytest.mark.parametrize(
    "response,detail",
    [
        (
            subprocess.CompletedProcess(["powershell"], 1, stdout="", stderr="boom"),
            "boom",
        ),
        (subprocess.TimeoutExpired(["powershell"], 15), "timed out"),
        (OSError("powershell not found"), "powershell not found"),
        (
            subprocess.CompletedProcess(["powershell"], 0, stdout="not json", stderr=""),
            "invalid",
        ),
    ],
)
def test_stop_running_error_when_process_cannot_be_checked(
    win, monkeypatch, response, detail
):
    pid_path = _write_pid_file("4321")
    _sequence_runner(win, response)
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    with pytest.raises(service.ServiceError) as excinfo:
        service.stop_running()

    message = str(excinfo.value)
    assert message.startswith(
        "Could not check process 4321, so nothing was stopped: "
    )
    assert detail in message
    assert kills == []
    assert pid_path.read_text(encoding="utf-8") == "4321"
    assert win.query_calls == 1


@pytest.mark.parametrize("command_line", [None, "", "   "])
def test_stop_running_error_when_python_has_no_readable_command_line(
    win, monkeypatch, command_line
):
    pid_path = _write_pid_file("4321")
    _sequence_runner(win, _ok_query("pythonw.exe", command_line))
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    with pytest.raises(service.ServiceError) as excinfo:
        service.stop_running()

    assert str(excinfo.value).startswith(
        "Could not check process 4321, so nothing was stopped: "
    )
    assert kills == []
    assert pid_path.read_text(encoding="utf-8") == "4321"


def test_stop_running_keeps_pid_file_when_kill_fails(win, monkeypatch):
    pid_path = _write_pid_file("4321")
    _sequence_runner(
        win, _ok_query("python.exe", "python.exe -m opencode_nanobrowser_proxy run")
    )

    def failing_kill(pid, sig):
        raise OSError("access denied")

    monkeypatch.setattr(service.os, "kill", failing_kill)

    with pytest.raises(service.ServiceError) as excinfo:
        service.stop_running()

    message = str(excinfo.value)
    assert message.startswith("Could not stop process 4321: ")
    assert "access denied" in message
    assert pid_path.read_text(encoding="utf-8") == "4321"
    assert win.query_calls == 1


def test_stop_running_error_when_process_does_not_exit(win, monkeypatch):
    pid_path = _write_pid_file("4321")
    _sequence_runner(
        win, _ok_query("python.exe", "python.exe -m opencode_nanobrowser_proxy run")
    )
    monkeypatch.setattr(service.os, "kill", lambda pid, sig: None)

    with pytest.raises(service.ServiceError) as excinfo:
        service.stop_running()

    assert str(excinfo.value).startswith("Could not stop process 4321: ")
    assert pid_path.read_text(encoding="utf-8") == "4321"
    assert win.query_calls >= 2


def test_stop_running_waits_at_poll_interval_until_process_is_gone(win, monkeypatch):
    _write_pid_file("4321")
    _sequence_runner(
        win,
        _ok_query("python.exe", "python.exe -m opencode_nanobrowser_proxy run"),
        _ok_query("python.exe", "python.exe -m opencode_nanobrowser_proxy run"),
        _gone(),
    )
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda delay: sleeps.append(delay))
    monkeypatch.setattr(service.os, "kill", lambda pid, sig: None)

    assert service.stop_running() is True
    assert sleeps == [win.constants["WINDOWS_POLL_INTERVAL"], win.constants["WINDOWS_POLL_INTERVAL"]]
    assert win.query_calls == 3


@pytest.mark.parametrize("content", ["", "abc", "-5", "0", "12.5"])
def test_stop_running_discards_invalid_pid_file_without_query(win, monkeypatch, content):
    pid_path = _write_pid_file(content)
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    assert service.stop_running() is False
    assert not pid_path.exists()
    assert kills == []
    assert win.query_calls == 0


def test_stop_running_without_pid_file_does_nothing(win, monkeypatch):
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    assert service.stop_running() is False
    assert kills == []
    assert win.query_calls == 0


ACCENTED_ARG = r"C:\Users\José Müller\ñ Á"


@pytest.mark.real_powershell
@pytest.mark.skipif(sys.platform != "win32", reason="real PowerShell query is Windows-only")
def test_query_process_windows_keeps_accents_with_real_powershell(tmp_path):
    python = getattr(sys, "_base_executable", None) or sys.executable
    script = tmp_path / "sleep_with_accent.py"
    script.write_text(
        "import os, sys, time\n"
        "from pathlib import Path\n"
        "target = Path(sys.argv[1])\n"
        "tmp = target.with_suffix('.tmp')\n"
        "tmp.write_text(str(os.getpid()), encoding='utf-8')\n"
        "os.replace(str(tmp), str(target))\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    marker = tmp_path / "child.pid"
    proc = subprocess.Popen(
        [python, str(script), str(marker), ACCENTED_ARG],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 10
        pid = None
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                pytest.fail("helper process exited early")
            try:
                text = marker.read_text(encoding="utf-8").strip()
            except OSError:
                text = ""
            if text.isdigit() and int(text) > 0:
                pid = int(text)
                break
            time.sleep(0.01)
        assert pid is not None, "helper process did not start"
        info = service._query_process_windows(pid)
        assert info is not None
        image, command_line = info
        assert image.lower().startswith("python")
        assert ACCENTED_ARG in command_line
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        try:
            text = marker.read_text(encoding="utf-8").strip()
            if text.isdigit():
                os.kill(int(text), signal.SIGTERM)
        except (OSError, ValueError):
            pass


# ------------------------------------------------------- Windows CLI ----


def test_restart_windows_waits_until_pid_file_has_a_valid_number(win, monkeypatch, capsys):
    vbs = write_launcher(
        service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME
    )
    popens = _patch_popen(monkeypatch)
    sleeps = []

    def fake_sleep(delay):
        sleeps.append(delay)
        if len(sleeps) == 2:
            _write_pid_file("777")

    monkeypatch.setattr(time, "sleep", fake_sleep)

    assert cli.main(["restart"]) == 0

    assert popens == [["wscript.exe", str(vbs)]]
    assert sleeps == [
        win.constants["WINDOWS_POLL_INTERVAL"],
        win.constants["WINDOWS_POLL_INTERVAL"],
    ]
    assert "Proxy service restarted." in capsys.readouterr().out


def test_restart_windows_times_out_when_no_pid_appears(win, monkeypatch, capsys):
    vbs = write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)
    popens = _patch_popen(monkeypatch)
    monkeypatch.setattr(time, "sleep", lambda delay: None)

    assert cli.main(["restart"]) == 1

    out = capsys.readouterr().out
    assert "The proxy did not start within" in out
    assert str(service.log_file()) in out
    assert popens == [["wscript.exe", str(vbs)]]
    assert vbs.exists()


def test_restart_windows_times_out_when_pid_file_is_invalid(win, monkeypatch, capsys):
    write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)
    _patch_popen(monkeypatch, pid_to_write="not-a-pid")
    monkeypatch.setattr(time, "sleep", lambda delay: None)

    assert cli.main(["restart"]) == 1

    out = capsys.readouterr().out
    assert "The proxy did not start within" in out
    assert str(service.log_file()) in out


def test_restart_windows_does_not_launch_when_identity_check_fails(
    win, monkeypatch, capsys
):
    vbs = write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)
    pid_path = _write_pid_file("4321")
    _sequence_runner(
        win, subprocess.CompletedProcess(["powershell"], 1, stdout="", stderr="boom")
    )
    popens = _patch_popen(monkeypatch)
    monkeypatch.setattr(service.os, "kill", lambda pid, sig: None)

    assert cli.main(["restart"]) == 1

    out = capsys.readouterr().out
    assert "[x] Could not check process 4321, so nothing was stopped: " in out
    assert "boom" in out
    assert popens == []
    assert vbs.exists()
    assert pid_path.read_text(encoding="utf-8") == "4321"


def test_install_service_windows_writes_vbs_as_utf16_with_accented_path(
    win, monkeypatch, capsys, tmp_path
):
    accented_dir = tmp_path / "José Müller ñ Á"
    accented_dir.mkdir()
    monkeypatch.setenv("OCNB_PROXY_CONFIG_DIR", str(accented_dir))
    _patch_popen(monkeypatch, pid_to_write="888")

    assert cli.main(["install-service"]) == 0

    vbs = service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME
    raw = vbs.read_bytes()
    assert raw.startswith(b"\xff\xfe"), "VBS must start with the UTF-16 LE BOM"
    text = raw.decode("utf-16")
    assert str(accented_dir) in text


def test_install_service_windows_waits_for_pid_file(win, monkeypatch, capsys):
    popens = _patch_popen(monkeypatch, pid_to_write="888")

    assert cli.main(["install-service"]) == 0

    vbs = service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME
    assert vbs.exists()
    assert popens == [["wscript.exe", str(vbs)]]
    out = capsys.readouterr().out
    assert "Automatic startup installed at" in out
    assert str(vbs) in out


def test_install_service_windows_aborts_before_any_change_when_check_fails(
    win, monkeypatch, capsys
):
    startup = service._windows_startup_dir()
    legacy = write_launcher(startup / service.LEGACY_WINDOWS_STARTUP_NAME)
    pid_path = _write_pid_file("4321")
    _sequence_runner(
        win,
        subprocess.CompletedProcess(["powershell"], 1, stdout="", stderr="denied"),
    )
    popens = _patch_popen(monkeypatch)
    kills = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: kills.append((pid, sig))
    )

    assert cli.main(["install-service"]) == 1

    out = capsys.readouterr().out
    assert "[x] Could not check process 4321, so nothing was stopped: " in out
    assert "denied" in out
    assert kills == []
    assert legacy.exists()
    assert not (startup / service.WINDOWS_STARTUP_NAME).exists()
    reg_calls = [cmd for cmd in win.run_commands if cmd and cmd[0] == "reg"]
    assert reg_calls == []
    assert popens == []
    assert pid_path.read_text(encoding="utf-8") == "4321"


def test_install_service_windows_timeout_keeps_launcher_and_reports_log(
    win, monkeypatch, capsys
):
    popens = _patch_popen(monkeypatch)
    monkeypatch.setattr(time, "sleep", lambda delay: None)

    assert cli.main(["install-service"]) == 1

    vbs = service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME
    out = capsys.readouterr().out
    assert "The proxy did not start within" in out
    assert str(service.log_file()) in out
    assert vbs.exists()
    assert popens == [["wscript.exe", str(vbs)]]


def test_uninstall_service_windows_keeps_startup_removed_when_check_fails(
    win, monkeypatch, capsys
):
    startup = service._windows_startup_dir()
    vbs = write_launcher(startup / service.WINDOWS_STARTUP_NAME)
    legacy = write_launcher(startup / service.LEGACY_WINDOWS_STARTUP_NAME)
    pid_path = _write_pid_file("4321")
    _sequence_runner(
        win,
        subprocess.CompletedProcess(["powershell"], 1, stdout="", stderr="query broke"),
    )
    monkeypatch.setattr(service.os, "kill", lambda pid, sig: None)

    assert cli.main(["uninstall-service"]) == 1

    out = capsys.readouterr().out
    assert "[x] Could not check process 4321, so nothing was stopped: " in out
    assert "query broke" in out
    assert not vbs.exists()
    assert not legacy.exists()
    reg_calls = [cmd for cmd in win.run_commands if cmd and cmd[0] == "reg"]
    assert len(reg_calls) == 1
    assert pid_path.read_text(encoding="utf-8") == "4321"


# ------------------------------------------------------------- Linux ----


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


# -------------------------------------------- Old Windows contract ----


def test_restart_windows_stops_old_process_before_launching(win, monkeypatch):
    vbs = write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)
    _write_pid_file("4321")
    _sequence_runner(
        win,
        _ok_query(
            "pythonw.exe",
            '"C:\\uv\\pythonw.exe" "-m" "opencode_nanobrowser_proxy" "run"',
        ),
        _gone(),
    )
    events = []
    monkeypatch.setattr(
        service.os, "kill", lambda pid, sig: events.append(["kill", pid])
    )

    def fake_popen(cmd, **kwargs):
        events.append(list(cmd))
        _write_pid_file("4322")

    monkeypatch.setattr(service.subprocess, "Popen", fake_popen)

    assert cli.main(["restart"]) == 0

    assert events == [["kill", 4321], ["wscript.exe", str(vbs)]]
    assert service.pid_file().read_text(encoding="utf-8") == "4322"


def test_restart_windows_starts_a_stopped_service(win, monkeypatch):
    vbs = write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)
    popens = _patch_popen(monkeypatch, pid_to_write="555")

    assert cli.main(["restart"]) == 0

    assert popens == [["wscript.exe", str(vbs)]]
    assert service.pid_file().read_text(encoding="utf-8").strip() == "555"


def test_restart_windows_reports_launcher_failure(win, monkeypatch, capsys):
    write_launcher(service._windows_startup_dir() / service.WINDOWS_STARTUP_NAME)

    def broken_popen(cmd, **kwargs):
        raise FileNotFoundError("wscript.exe not found")

    monkeypatch.setattr(service.subprocess, "Popen", broken_popen)

    assert cli.main(["restart"]) == 1

    assert "wscript.exe not found" in capsys.readouterr().out
