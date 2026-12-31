"""`run` writes proxy.pid only once uvicorn is listening (design D5, criterion 6)."""

import os
import signal
import socket
import subprocess
import sys
import time

import pytest


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _write_config(cfg_dir, port):
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.env").write_text(
        "OPENCODE_API_KEY=oc_sk_test_1234567890\n"
        "PROXY_PORT=%d\n"
        "PROXY_TOKEN=\n" % port,
        encoding="utf-8",
    )


def _child_env(cfg_dir):
    env = os.environ.copy()
    for name in (
        "OPENCODE_API_KEY",
        "PROXY_TOKEN",
        "PROXY_PORT",
        "PROXY_HOST",
        "DEFAULT_MODEL",
        "ALLOWED_ORIGINS",
        "ALLOWED_HOSTS",
        "OCNB_PROXY_CONFIG_DIR",
    ):
        env.pop(name, None)
    env["OCNB_PROXY_CONFIG_DIR"] = str(cfg_dir)
    return env


def _launcher(tmp_path):
    """A tiny script that records its own interpreter PID and then runs the CLI.

    On Windows the venv `python.exe` is a launcher that starts another process,
    so the PID of the interpreter is not the PID returned by Popen.
    """
    script = tmp_path / "launch_proxy.py"
    script.write_text(
        "import os\n"
        "import sys\n"
        "from pathlib import Path\n"
        "Path(sys.argv[1]).write_text(str(os.getpid()), encoding='utf-8')\n"
        "from opencode_nanobrowser_proxy.cli import main\n"
        "sys.exit(main(['run', '--host', '127.0.0.1', '--port', sys.argv[2], "
        "'--log-level', 'WARNING']))\n",
        encoding="utf-8",
    )
    return script, tmp_path / "expected.pid"


def _run_command(script, marker, port):
    return [
        sys.executable,
        str(script),
        str(marker),
        str(port),
    ]


def _port_is_in_use(port):
    """True if another socket already holds the port (listening or bound)."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        probe.close()


def _accepts_connections(port, timeout=2.0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def _occupying_socket():
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    return blocker


def test_failed_bind_leaves_existing_pid_file_byte_for_byte_identical(tmp_path):
    blocker = _occupying_socket()
    try:
        port = blocker.getsockname()[1]
        cfg_dir = tmp_path / "cfg"
        _write_config(cfg_dir, port)
        pid_path = cfg_dir / "proxy.pid"
        original = b"424242\n"
        pid_path.write_bytes(original)
        script, marker = _launcher(tmp_path)

        result = subprocess.run(
            _run_command(script, marker, port),
            cwd=str(tmp_path),
            env=_child_env(cfg_dir),
            capture_output=True,
            text=True,
            timeout=30,
        )
    finally:
        blocker.close()

    assert result.returncode != 0, (
        "run should fail when the port is occupied; stdout=%r stderr=%r"
        % (result.stdout, result.stderr)
    )
    assert pid_path.exists(), "proxy.pid was deleted by a run that could not bind"
    assert pid_path.read_bytes() == original


def test_failed_bind_never_creates_pid_file(tmp_path):
    blocker = _occupying_socket()
    try:
        port = blocker.getsockname()[1]
        cfg_dir = tmp_path / "cfg"
        _write_config(cfg_dir, port)
        pid_path = cfg_dir / "proxy.pid"
        assert not pid_path.exists()
        script, marker = _launcher(tmp_path)

        proc = subprocess.Popen(
            _run_command(script, marker, port),
            cwd=str(tmp_path),
            env=_child_env(cfg_dir),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        seen = False
        deadline = time.monotonic() + 30
        while proc.poll() is None and time.monotonic() < deadline:
            if pid_path.exists():
                seen = True
                break
        try:
            returncode = proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            pytest.fail("run did not finish when the port was occupied")
    finally:
        blocker.close()

    assert returncode != 0
    assert not seen, "proxy.pid was created during a run that could not bind"
    assert not pid_path.exists()


def _stop_gracefully(proc):
    if os.name == "nt":
        proc.send_signal(signal.CTRL_BREAK_EVENT)
    else:
        proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        pytest.fail("run did not stop after a shutdown signal")


def test_pid_file_exists_only_while_listening(tmp_path):
    port = _free_port()
    cfg_dir = tmp_path / "cfg"
    _write_config(cfg_dir, port)
    pid_path = cfg_dir / "proxy.pid"
    script, marker = _launcher(tmp_path)
    creationflags = (
        subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    )
    proc = subprocess.Popen(
        _run_command(script, marker, port),
        cwd=str(tmp_path),
        env=_child_env(cfg_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    finished = False
    try:
        deadline = time.monotonic() + 30
        saw_file = False
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                pytest.fail(
                    "run exited early with code %s" % proc.returncode
                )
            if pid_path.exists():
                saw_file = True
                if not _port_is_in_use(port):
                    pytest.fail(
                        "proxy.pid existed before the port accepted connections"
                    )
                break
            time.sleep(0.001)
        assert saw_file, "proxy.pid was never created"
        expected_pid = marker.read_text(encoding="utf-8").strip()
        assert expected_pid.isdigit()
        assert pid_path.read_text(encoding="utf-8").strip() == expected_pid
        assert _accepts_connections(port), "port is not accepting connections"
        _stop_gracefully(proc)
        finished = True
    finally:
        if not finished and proc.poll() is None:
            try:
                _stop_gracefully(proc)
            except BaseException:
                pass

    assert not pid_path.exists(), "proxy.pid was not removed on shutdown"
    assert not _port_is_in_use(port), "the port is still in use after shutdown"
