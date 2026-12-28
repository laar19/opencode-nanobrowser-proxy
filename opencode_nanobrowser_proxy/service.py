"""Instalación del arranque automático en Linux (systemd), macOS (launchd) y Windows.

Sustituye a los antiguos scripts install_linux_service.sh,
install_windows_autostart.bat, etc. El servicio ejecuta siempre el mismo
intérprete de Python con el que se instaló el paquete (p. ej. el entorno de
pipx), así que no depende de rutas del repositorio.
"""

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

from .config import config_dir

SERVICE_ID = "opencode-proxy"
LAUNCHD_LABEL = "ai.opencode.nanobrowser-proxy"
WINDOWS_STARTUP_NAME = "opencode_nanobrowser_proxy.vbs"
# Restos de los scripts .bat antiguos, que se limpian al instalar/desinstalar.
LEGACY_WINDOWS_STARTUP_NAME = "opencode_proxy_startup.vbs"
LEGACY_WINDOWS_RUN_VALUE = "OpenCodeProxy"


class ServiceError(RuntimeError):
    pass


def pid_file() -> Path:
    return config_dir() / "proxy.pid"


def log_file() -> Path:
    return config_dir() / "proxy.log"


def run_command(config_path: Optional[Path], with_log_file: bool) -> List[str]:
    cmd = [sys.executable, "-m", "opencode_nanobrowser_proxy", "run"]
    if config_path:
        cmd += ["--config", str(Path(config_path).resolve())]
    if with_log_file:
        cmd += ["--log-file", str(log_file())]
    return cmd


def _platform() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    raise ServiceError(f"Unsupported platform for install-service: {sys.platform}")


def install(config_path: Optional[Path] = None) -> str:
    return {"linux": _install_systemd, "macos": _install_launchd, "windows": _install_windows}[
        _platform()
    ](config_path)


def uninstall() -> str:
    return {"linux": _uninstall_systemd, "macos": _uninstall_launchd, "windows": _uninstall_windows}[
        _platform()
    ]()


def restart() -> str:
    """Reinicia el servicio instalado sin reescribir su lanzador (conserva su --config)."""
    {"linux": _restart_systemd, "macos": _restart_launchd, "windows": _restart_windows}[
        _platform()
    ]()
    return "Proxy service restarted. Check it with: opencode-proxy doctor"


def _require_installed(launcher: Path) -> Path:
    if not launcher.exists():
        raise ServiceError(
            "Automatic startup is not installed, so there is no service to restart. "
            "Run opencode-proxy install-service, or stop opencode-proxy run with Ctrl+C and start it again."
        )
    return launcher


# ---------------------------------------------------------------- Linux ----

def _systemd_unit_path() -> Path:
    base = os.getenv("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "systemd" / "user" / f"{SERVICE_ID}.service"


def _quote_systemd(arg: str) -> str:
    if any(c in arg for c in ' "\\'):
        return '"' + arg.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return arg


def systemd_unit(config_path: Optional[Path]) -> str:
    exec_start = " ".join(_quote_systemd(a) for a in run_command(config_path, with_log_file=False))
    return (
        "[Unit]\n"
        "Description=OpenCode Go Proxy for Nanobrowser\n"
        "After=network-online.target\n"
        "\n"
        "[Service]\n"
        "Type=simple\n"
        f"ExecStart={exec_start}\n"
        "Restart=always\n"
        "RestartSec=5\n"
        "\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )


def _systemctl(*args: str) -> None:
    if not shutil.which("systemctl"):
        raise ServiceError("systemctl not found. Run opencode-proxy run manually or use your service manager.")
    result = subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise ServiceError(f"systemctl --user {' '.join(args)} failed: {result.stderr.strip()}")


def _install_systemd(config_path: Optional[Path]) -> str:
    unit = _systemd_unit_path()
    unit.parent.mkdir(parents=True, exist_ok=True)
    unit.write_text(systemd_unit(config_path), encoding="utf-8")
    _systemctl("daemon-reload")
    _systemctl("enable", f"{SERVICE_ID}.service")
    _systemctl("restart", f"{SERVICE_ID}.service")
    return (
        f"systemd user service installed at {unit} and started.\n"
        f"  Status: systemctl --user status {SERVICE_ID}\n"
        f"  Logs:   journalctl --user -u {SERVICE_ID} -f\n"
        "  To start it without logging in: loginctl enable-linger $USER"
    )


def _restart_systemd() -> None:
    _require_installed(_systemd_unit_path())
    _systemctl("restart", f"{SERVICE_ID}.service")


def _uninstall_systemd() -> str:
    unit = _systemd_unit_path()
    if shutil.which("systemctl"):
        subprocess.run(["systemctl", "--user", "disable", "--now", f"{SERVICE_ID}.service"], capture_output=True)
    if unit.exists():
        unit.unlink()
    if shutil.which("systemctl"):
        subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True)
    return "systemd service removed."


# ---------------------------------------------------------------- macOS ----

def _launchd_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LAUNCHD_LABEL}.plist"


def launchd_plist(config_path: Optional[Path]) -> str:
    from xml.sax.saxutils import escape

    args = "".join(
        f"        <string>{escape(a)}</string>\n" for a in run_command(config_path, with_log_file=False)
    )
    log = escape(str(log_file()))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n<dict>\n'
        f"    <key>Label</key>\n    <string>{LAUNCHD_LABEL}</string>\n"
        f"    <key>ProgramArguments</key>\n    <array>\n{args}    </array>\n"
        "    <key>RunAtLoad</key>\n    <true/>\n"
        "    <key>KeepAlive</key>\n    <true/>\n"
        f"    <key>StandardOutPath</key>\n    <string>{log}</string>\n"
        f"    <key>StandardErrorPath</key>\n    <string>{log}</string>\n"
        "</dict>\n</plist>\n"
    )


def _launchctl_load(plist: Path) -> None:
    result = subprocess.run(["launchctl", "load", "-w", str(plist)], capture_output=True, text=True)
    if result.returncode != 0:
        raise ServiceError(f"launchctl load failed: {result.stderr.strip()}")


def _install_launchd(config_path: Optional[Path]) -> str:
    plist = _launchd_plist_path()
    plist.parent.mkdir(parents=True, exist_ok=True)
    config_dir().mkdir(parents=True, exist_ok=True)
    subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
    plist.write_text(launchd_plist(config_path), encoding="utf-8")
    _launchctl_load(plist)
    return f"LaunchAgent installed at {plist} and started.\n  Logs: {log_file()}"


def _restart_launchd() -> None:
    plist = _require_installed(_launchd_plist_path())
    # Falla si el servicio no estaba cargado; en ese caso basta con cargarlo.
    subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
    _launchctl_load(plist)


def _uninstall_launchd() -> str:
    plist = _launchd_plist_path()
    if plist.exists():
        subprocess.run(["launchctl", "unload", "-w", str(plist)], capture_output=True)
        plist.unlink()
    return "LaunchAgent removed."


# -------------------------------------------------------------- Windows ----

def _windows_startup_dir() -> Path:
    appdata = os.getenv("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _vbs_quote(arg: str) -> str:
    # En VBScript las comillas dobles se escapan duplicándolas; la línea de
    # comandos final lleva cada argumento entre comillas.
    return '""' + arg.replace('"', '""""') + '""'


def windows_vbs(config_path: Optional[Path]) -> str:
    cmd = run_command(config_path, with_log_file=True)
    # pythonw.exe evita que aparezca una ventana de consola.
    exe = Path(cmd[0])
    pythonw = exe.with_name("pythonw.exe")
    if pythonw.exists():
        cmd[0] = str(pythonw)
    command_line = " ".join(_vbs_quote(a) for a in cmd)
    return (
        "' Generated by `opencode-proxy install-service`.\n"
        'Set WshShell = CreateObject("WScript.Shell")\n'
        f'WshShell.Run "{command_line}", 0, False\n'
        "Set WshShell = Nothing\n"
    )


def _remove_legacy_windows() -> None:
    legacy = _windows_startup_dir() / LEGACY_WINDOWS_STARTUP_NAME
    if legacy.exists():
        legacy.unlink()
    subprocess.run(
        ["reg", "delete", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", LEGACY_WINDOWS_RUN_VALUE, "/f"],
        capture_output=True,
    )


def _install_windows(config_path: Optional[Path]) -> str:
    _remove_legacy_windows()
    stop_running()
    startup = _windows_startup_dir()
    startup.mkdir(parents=True, exist_ok=True)
    config_dir().mkdir(parents=True, exist_ok=True)
    vbs = startup / WINDOWS_STARTUP_NAME
    vbs.write_text(windows_vbs(config_path), encoding="utf-8")
    subprocess.Popen(["wscript.exe", str(vbs)], close_fds=True)
    return (
        f"Automatic startup installed at {vbs} and proxy started in the background.\n"
        f"  Logs: {log_file()}"
    )


def _restart_windows() -> None:
    vbs = _require_installed(_windows_startup_dir() / WINDOWS_STARTUP_NAME)
    stop_running()
    try:
        subprocess.Popen(["wscript.exe", str(vbs)], close_fds=True)
    except OSError as exc:
        raise ServiceError(f"Could not start {vbs}: {exc}") from exc


def _uninstall_windows() -> str:
    vbs = _windows_startup_dir() / WINDOWS_STARTUP_NAME
    if vbs.exists():
        vbs.unlink()
    _remove_legacy_windows()
    stopped = stop_running()
    return "Automatic startup removed." + (" Proxy stopped." if stopped else "")


# ------------------------------------------------------------- comunes ----

def stop_running() -> bool:
    """Detiene el proceso registrado en el archivo PID, si existe."""
    path = pid_file()
    if not path.exists():
        return False
    try:
        pid = int(path.read_text().strip())
    except ValueError:
        path.unlink()
        return False
    try:
        os.kill(pid, signal.SIGTERM)
        stopped = True
    except OSError:
        stopped = False
    try:
        path.unlink()
    except OSError:
        pass
    return stopped
