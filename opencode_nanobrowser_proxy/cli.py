"""Línea de comandos: `opencode-proxy setup | run | install-service | restart | doctor ...`."""

import argparse
import getpass
import ipaddress
import logging
import os
import secrets
import stat
import sys
import tempfile
import unicodedata
import webbrowser
from pathlib import Path
from typing import List, Optional
from urllib.parse import quote

from . import __version__
from .config import (
    DEFAULT_PORT,
    default_config_path,
    load_settings,
    mask_key,
    read_config_file,
    write_config_file,
)

OK = "[ok]"
FAIL = "[x]"
WARN = "[!]"


def _config_arg(args) -> Optional[Path]:
    return Path(args.config).expanduser() if getattr(args, "config", None) else None


def _ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    answer = input(f"{prompt}{suffix}: ").strip()
    return answer or default


def _ask_yes_no(prompt: str, default: bool = True) -> bool:
    hint = "Y/n" if default else "y/N"
    while True:
        raw = input(f"{prompt} [{hint}]: ")
        answer = unicodedata.normalize("NFC", raw).strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes", "s", "si", "sí"):
            return True
        if answer in ("n", "no"):
            return False


def nanobrowser_instructions(settings) -> str:
    host = "127.0.0.1" if settings.host in ("0.0.0.0", "") else settings.host
    api_key_value = settings.proxy_token or "local"
    lines = [
        "In Nanobrowser: Settings > Models / Providers > add a provider:",
        "",
        "  Provider Type ........... Custom (OpenAI-compatible)",
        "  Provider Name ........... OpenCode Go Proxy",
        f"  Server address (Base URL) http://{host}:{settings.port}/v1",
        f"  API Key (local token) ... {api_key_value}",
        f"  Model Name .............. {settings.default_model}",
        "",
    ]
    if settings.proxy_token:
        lines.append("The Nanobrowser API Key is your local token (not your OpenCode key).")
    else:
        lines.append("The Nanobrowser API Key can be any text: the proxy uses your real key.")
    lines.append(
        "After pasting the token in Nanobrowser, press 'Save key'. "
        "Without that step requests go out without Authorization and you will see 401."
    )
    lines.append("Then press 'Test models' and assign the model to Planner and Navigator.")
    return "\n".join(lines)


# ---------------------------------------------------------------- setup ----

def cmd_setup(args) -> int:
    from .checks import check_api_key, port_in_use

    path = _config_arg(args) or default_config_path()
    existing = read_config_file(path)
    settings = load_settings(path)

    print(f"opencode-nanobrowser-proxy {__version__} setup wizard")
    print(f"Configuration will be saved to: {path}\n")

    # 1. API key
    current_key = existing.get("OPENCODE_API_KEY", "")
    api_key = args.api_key or ""
    while not api_key:
        if current_key:
            print(f"A key is already saved ({mask_key(current_key)}). Press Enter to keep it.")
        entered = getpass.getpass("OpenCode Go API key (https://opencode.ai/console, hidden): ").strip()
        api_key = entered or current_key
        if not api_key:
            print("The API key is required.")

    if not args.skip_check:
        print("Testing the key with OpenCode Go (minimal 1-token request)...")
        result = check_api_key(settings, api_key=api_key)
        print(f"  {OK if result.ok else FAIL} {result.message}")
        if not result.ok and not args.yes and not _ask_yes_no("Save the key anyway?", default=False):
            print("Nothing was saved.")
            return 1

    # 2. Port
    port = args.port
    if port is None:
        port_str = _ask("Local port for the proxy", str(settings.port or DEFAULT_PORT)) if not args.yes else str(settings.port)
        try:
            port = int(port_str)
        except ValueError:
            print(f"{FAIL} Invalid port: {port_str}")
            return 1
    if port_in_use("127.0.0.1", port):
        print(f"  {WARN} Port {port} is already in use (maybe the proxy is already running?).")

    # 3. Local token
    token = existing.get("PROXY_TOKEN", "")
    if args.token == "generate":
        token = "ocnb_" + secrets.token_urlsafe(24)
    elif args.token == "none":
        token = ""
    elif not args.yes:
        print(
            "\nLocal token (recommended): Nanobrowser will send it as 'API Key' and the proxy\n"
            "will reject any request without it, even from another extension or local program."
        )
        if _ask_yes_no("Enable the local token?", default=True):
            if not token or _ask_yes_no("Generate a new token?", default=not bool(token)):
                token = "ocnb_" + secrets.token_urlsafe(24)
        else:
            token = ""

    write_config_file(
        path,
        {"OPENCODE_API_KEY": api_key, "PROXY_PORT": str(port), "PROXY_TOKEN": token},
    )
    settings = load_settings(path)
    print(f"\n{OK} Configuration saved to {path}\n")
    print(nanobrowser_instructions(settings))
    print()

    install_now = args.install_service
    if install_now is None and not args.yes:
        install_now = _ask_yes_no("Install automatic startup at login?", default=True)
    if install_now:
        return cmd_install_service(args)

    print("To start it now: opencode-proxy run")
    return 0


# ------------------------------------------------------------------ run ----

def _configure_logging(level: str, log_file: Optional[str]) -> None:
    handlers: List[logging.Handler] = [logging.StreamHandler()]
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers = [logging.FileHandler(log_file, encoding="utf-8")]
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
        force=True,
    )


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def cmd_run(args) -> int:
    import uvicorn

    from .app import create_app
    from .service import pid_file

    settings = load_settings(_config_arg(args))
    if args.host:
        settings.host = args.host
    if args.port:
        settings.port = args.port
    if args.log_level:
        settings.log_level = args.log_level.upper()

    _configure_logging(settings.log_level, args.log_file)
    logger = logging.getLogger("opencode_proxy")

    if not settings.api_key:
        logger.warning("No OPENCODE_API_KEY configured. Run opencode-proxy setup.")
    if not _is_loopback(settings.host):
        logger.warning(
            "Listening on %s (not loopback). The proxy forwards your API key: "
            "use it only inside a container or trusted network.",
            settings.host,
        )
    logger.info(
        "OpenCode proxy %s at http://%s:%s/v1 (local token: %s)",
        __version__,
        settings.host,
        settings.port,
        "yes" if settings.proxy_token else "no",
    )

    # Archivo PID para que `uninstall-service` y `restart` encuentren el proceso.
    # Solo existe mientras este proceso escucha: uvicorn puede apagar la app tras
    # un bind fallido, así que se borra únicamente si sigue conteniendo nuestro PID.
    pid_path = pid_file()
    my_pid = str(os.getpid())

    def remove_pid_file() -> None:
        try:
            if pid_path.read_text(encoding="utf-8").strip() == my_pid:
                pid_path.unlink()
        except OSError:
            pass

    def write_pid_file() -> None:
        pid_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(pid_path.parent), prefix=".proxy.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fd = -1
                fh.write(my_pid)
            os.replace(tmp_name, str(pid_path))
            tmp_name = None
        finally:
            if fd != -1:
                try:
                    os.close(fd)
                except OSError:
                    pass
            if tmp_name is not None:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass

    class PidServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if self.started:
                try:
                    write_pid_file()
                except OSError:
                    logger.debug("Could not write %s", pid_path)

    config = uvicorn.Config(
        create_app(settings, on_shutdown=remove_pid_file),
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        log_config=None,
        access_log=True,
    )
    server = PidServer(config=config)
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    finally:
        remove_pid_file()
    if not server.started:
        return 3
    return 0


# -------------------------------------------------------------------- ui ----

def cmd_ui(args) -> int:
    """Abre (o imprime) la URL de la interfaz web local."""
    settings = load_settings(_config_arg(args))
    host = settings.host
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    display_host = f"[{host}]" if ":" in host else host
    url = f"http://{display_host}:{settings.port}/ui"
    if settings.proxy_token:
        url += "#token=" + quote(settings.proxy_token, safe="")
    print(url)
    if not args.no_browser:
        webbrowser.open(url)
    return 0


# ------------------------------------------------------------- services ----

def cmd_install_service(args) -> int:
    from . import service

    settings = load_settings(_config_arg(args))
    if not settings.api_key:
        print(f"{WARN} No API key configured; run opencode-proxy setup first.")
    try:
        print(service.install(_config_arg(args)))
    except service.ServiceError as exc:
        print(f"{FAIL} {exc}")
        return 1
    return 0


def cmd_uninstall_service(args) -> int:
    from . import service

    try:
        print(service.uninstall())
    except service.ServiceError as exc:
        print(f"{FAIL} {exc}")
        return 1
    return 0


def cmd_restart(args) -> int:
    from . import service

    try:
        print(service.restart())
    except service.ServiceError as exc:
        print(f"{FAIL} {exc}")
        return 1
    return 0


# --------------------------------------------------------------- doctor ----

def cmd_doctor(args) -> int:
    from .checks import check_api_key, probe_running_proxy

    path = _config_arg(args) or default_config_path()
    problems = 0

    def report(ok: bool, message: str, warn: bool = False) -> None:
        nonlocal problems
        if ok:
            print(f"{OK} {message}")
        elif warn:
            print(f"{WARN} {message}")
        else:
            problems += 1
            print(f"{FAIL} {message}")

    print(f"opencode-nanobrowser-proxy {__version__} (Python {sys.version.split()[0]})")

    if path.exists():
        report(True, f"Configuration file: {path}")
        if os.name == "posix":
            mode = stat.S_IMODE(path.stat().st_mode)
            report(
                not (mode & 0o077),
                f"Configuration file permissions: {oct(mode)}"
                + ("" if not (mode & 0o077) else f" (other users can read your key: chmod 600 {path})"),
                warn=True,
            )
    else:
        report(False, f"{path} does not exist. Run opencode-proxy setup.", warn=True)

    if (Path.cwd() / ".env").exists():
        report(False, f"Also using {Path.cwd() / '.env'} (it takes precedence over the configuration file).", warn=True)

    try:
        settings = load_settings(path)
    except ValueError as exc:
        report(False, str(exc))
        return 1

    key = settings.api_key
    if not key:
        report(False, "No OPENCODE_API_KEY configured.")
    else:
        report(True, f"API key configured: {mask_key(key)}")
        if not key.startswith("oc_sk_"):
            report(False, "The API key does not start with 'oc_sk_'; is it an OpenCode Go key?", warn=True)

    report(_is_loopback(settings.host), f"Listening on {settings.host}:{settings.port}"
           + ("" if _is_loopback(settings.host) else " (not loopback: the API key is exposed to the network)"))
    report(True if settings.proxy_token else False,
           "Local token enabled" if settings.proxy_token else "Local token disabled (recommended: opencode-proxy setup)",
           warn=True)

    if key and not args.offline:
        result = check_api_key(settings)
        report(result.ok, result.message)

    running = probe_running_proxy(settings)
    report(running.ok, running.message, warn="is in use" not in running.message)

    print()
    print(nanobrowser_instructions(settings))
    print()
    if problems:
        print(f"{problems} problem(s) found.")
        return 1
    print("Everything looks good.")
    return 0


def cmd_config(args) -> int:
    path = _config_arg(args) or default_config_path()
    settings = load_settings(path)
    print(f"File: {path}")
    print(f"OPENCODE_API_KEY = {mask_key(settings.api_key)}")
    print(f"PROXY_TOKEN      = {settings.proxy_token if args.show_token else mask_key(settings.proxy_token)}")
    print(f"PROXY_HOST       = {settings.host}")
    print(f"PROXY_PORT       = {settings.port}")
    print(f"DEFAULT_MODEL    = {settings.default_model}")
    if settings.allowed_origins:
        print(f"ALLOWED_ORIGINS  = {', '.join(settings.allowed_origins)}")
    return 0


# ----------------------------------------------------------------- main ----

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="opencode-proxy",
        description="Local proxy bridging Nanobrowser and OpenCode Go.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", help=f"Configuration file (default: {default_config_path()})")

    p = sub.add_parser("setup", parents=[common], help="Guided setup: API key, port, local token and service")
    p.add_argument("--api-key", help="OpenCode Go API key (otherwise prompted securely)")
    p.add_argument("--port", type=int, help="Local port (default 8080)")
    p.add_argument("--token", choices=["generate", "none"], help="Generate a local token or disable it without prompts")
    p.add_argument("--skip-check", action="store_true", help="Do not test the key against OpenCode Go")
    p.add_argument("-y", "--yes", action="store_true", help="Do not ask questions; use default values")
    svc = p.add_mutually_exclusive_group()
    svc.add_argument("--install-service", dest="install_service", action="store_true", default=None,
                     help="Install automatic startup when finished")
    svc.add_argument("--no-install-service", dest="install_service", action="store_false",
                     help="Do not install automatic startup")
    p.set_defaults(func=cmd_setup)

    p = sub.add_parser("run", parents=[common], help="Start the proxy in the foreground")
    p.add_argument("--host", help="Listen interface (default 127.0.0.1)")
    p.add_argument("--port", type=int, help="Port (default 8080)")
    p.add_argument("--log-level", help="DEBUG, INFO, WARNING or ERROR")
    p.add_argument("--log-file", help="Write logs to this file instead of the console")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("ui", parents=[common], help="Open the local web configuration interface")
    p.add_argument("--no-browser", action="store_true", help="Only print the URL")
    p.set_defaults(func=cmd_ui)

    p = sub.add_parser("install-service", parents=[common],
                       help="Start the proxy automatically at login (systemd, launchd or Windows)")
    p.set_defaults(func=cmd_install_service)

    p = sub.add_parser("uninstall-service", help="Remove automatic startup and stop the proxy")
    p.set_defaults(func=cmd_uninstall_service)

    p = sub.add_parser("restart", help="Restart the installed service, e.g. to apply a new port or token")
    p.set_defaults(func=cmd_restart)

    p = sub.add_parser("doctor", parents=[common], help="Check the API key, OpenCode Go connection and port")
    p.add_argument("--offline", action="store_true", help="Do not test the key against OpenCode Go")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("config", parents=[common], help="Show the current configuration (with the API key masked)")
    p.add_argument("--show-token", action="store_true", help="Show the full local token")
    p.set_defaults(func=cmd_config)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    try:
        return int(args.func(args) or 0)
    except KeyboardInterrupt:
        print()
        return 130
