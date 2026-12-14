"""Línea de comandos: `opencode-proxy setup | run | install-service | doctor ...`."""

import argparse
import getpass
import ipaddress
import logging
import os
import secrets
import stat
import sys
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
    hint = "S/n" if default else "s/N"
    while True:
        answer = input(f"{prompt} [{hint}]: ").strip().lower()
        if not answer:
            return default
        if answer in ("s", "si", "sí", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False


def nanobrowser_instructions(settings) -> str:
    host = "127.0.0.1" if settings.host in ("0.0.0.0", "") else settings.host
    api_key_value = settings.proxy_token or "local"
    lines = [
        "En Nanobrowser: Settings > Models / Providers > añadir proveedor:",
        "",
        "  Provider Type ........... Custom (OpenAI-compatible)",
        "  Provider Name ........... OpenCode Go Proxy",
        f"  Server address (Base URL) http://{host}:{settings.port}/v1",
        f"  API Key (token local del proxy) {api_key_value}",
        f"  Model Name .............. {settings.default_model}",
        "",
    ]
    if settings.proxy_token:
        lines.append("La API Key de Nanobrowser es tu token local (no tu clave de OpenCode).")
    else:
        lines.append("La API Key de Nanobrowser puede ser cualquier texto: el proxy usa tu clave real.")
    lines.append(
        "Después de pegar el token en Nanobrowser, pulsa 'Save key'. "
        "Sin ese paso las peticiones saldrán sin Authorization y verás 401."
    )
    lines.append("Luego pulsa 'Test models' y asigna el modelo a Planner y Navigator.")
    return "\n".join(lines)


# ---------------------------------------------------------------- setup ----

def cmd_setup(args) -> int:
    from .checks import check_api_key, port_in_use

    path = _config_arg(args) or default_config_path()
    existing = read_config_file(path)
    settings = load_settings(path)

    print(f"Asistente de configuración de opencode-nanobrowser-proxy {__version__}")
    print(f"La configuración se guardará en: {path}\n")

    # 1. API key
    current_key = existing.get("OPENCODE_API_KEY", "")
    api_key = args.api_key or ""
    while not api_key:
        if current_key:
            print(f"Ya hay una clave guardada ({mask_key(current_key)}). Pulsa Enter para mantenerla.")
        entered = getpass.getpass("API key de OpenCode Go (https://opencode.ai/console, no se mostrará): ").strip()
        api_key = entered or current_key
        if not api_key:
            print("La clave es obligatoria.")

    if not args.skip_check:
        print("Probando la clave con OpenCode Go (petición mínima de 1 token)...")
        result = check_api_key(settings, api_key=api_key)
        print(f"  {OK if result.ok else FAIL} {result.message}")
        if not result.ok and not args.yes and not _ask_yes_no("¿Guardar la clave de todas formas?", default=False):
            print("No se guardó nada.")
            return 1

    # 2. Puerto
    port = args.port
    if port is None:
        port_str = _ask("Puerto local del proxy", str(settings.port or DEFAULT_PORT)) if not args.yes else str(settings.port)
        try:
            port = int(port_str)
        except ValueError:
            print(f"{FAIL} Puerto no válido: {port_str}")
            return 1
    if port_in_use("127.0.0.1", port):
        print(f"  {WARN} El puerto {port} ya está en uso (¿quizá el proxy ya está corriendo?).")

    # 3. Token local
    token = existing.get("PROXY_TOKEN", "")
    if args.token == "generate":
        token = "ocnb_" + secrets.token_urlsafe(24)
    elif args.token == "none":
        token = ""
    elif not args.yes:
        print(
            "\nToken local (recomendado): Nanobrowser lo enviará como 'API Key' y el proxy\n"
            "rechazará cualquier petición sin él, aunque venga de otra extensión o programa local."
        )
        if _ask_yes_no("¿Activar token local?", default=True):
            if not token or _ask_yes_no("¿Generar un token nuevo?", default=not bool(token)):
                token = "ocnb_" + secrets.token_urlsafe(24)
        else:
            token = ""

    write_config_file(
        path,
        {"OPENCODE_API_KEY": api_key, "PROXY_PORT": str(port), "PROXY_TOKEN": token},
    )
    settings = load_settings(path)
    print(f"\n{OK} Configuración guardada en {path}\n")
    print(nanobrowser_instructions(settings))
    print()

    install_now = args.install_service
    if install_now is None and not args.yes:
        install_now = _ask_yes_no("¿Instalar el arranque automático al iniciar sesión?", default=True)
    if install_now:
        return cmd_install_service(args)

    print("Para arrancarlo ahora: opencode-proxy run")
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
        logger.warning("No hay OPENCODE_API_KEY configurada. Ejecuta `opencode-proxy setup`.")
    if not _is_loopback(settings.host):
        logger.warning(
            "Escuchando en %s (no loopback). El proxy reenvía tu API key: "
            "úsalo solo dentro de un contenedor o red de confianza.",
            settings.host,
        )
    logger.info(
        "OpenCode proxy %s en http://%s:%s/v1 (token local: %s)",
        __version__,
        settings.host,
        settings.port,
        "sí" if settings.proxy_token else "no",
    )

    # Archivo PID para que `uninstall-service` pueda detener el proceso.
    # Se borra en el apagado de la app (uvicorn vuelve a lanzar la señal al
    # terminar, así que un `finally` aquí no llegaría a ejecutarse).
    pid_path = pid_file()
    my_pid = str(os.getpid())

    def remove_pid_file() -> None:
        try:
            if pid_path.read_text().strip() == my_pid:
                pid_path.unlink()
        except OSError:
            pass

    try:
        pid_path.parent.mkdir(parents=True, exist_ok=True)
        pid_path.write_text(my_pid)
    except OSError:
        logger.debug("No se pudo escribir %s", pid_path)

    try:
        uvicorn.run(
            create_app(settings, on_shutdown=remove_pid_file),
            host=settings.host,
            port=settings.port,
            log_level=settings.log_level.lower(),
            log_config=None,
            access_log=True,
        )
    finally:
        remove_pid_file()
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
        print(f"{WARN} No hay API key configurada; ejecuta antes `opencode-proxy setup`.")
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
        report(True, f"Archivo de configuración: {path}")
        if os.name == "posix":
            mode = stat.S_IMODE(path.stat().st_mode)
            report(
                not (mode & 0o077),
                f"Permisos del archivo de configuración: {oct(mode)}"
                + ("" if not (mode & 0o077) else f" (otros usuarios pueden leer tu clave: chmod 600 {path})"),
                warn=True,
            )
    else:
        report(False, f"No existe {path}. Ejecuta `opencode-proxy setup`.", warn=True)

    if (Path.cwd() / ".env").exists():
        report(False, f"Se está usando también {Path.cwd() / '.env'} (tiene prioridad sobre el archivo de configuración).", warn=True)

    try:
        settings = load_settings(path)
    except ValueError as exc:
        report(False, str(exc))
        return 1

    key = settings.api_key
    if not key:
        report(False, "No hay OPENCODE_API_KEY configurada.")
    else:
        report(True, f"API key configurada: {mask_key(key)}")
        if not key.startswith("oc_sk_"):
            report(False, "La clave no empieza por 'oc_sk_'; ¿es una clave de OpenCode Go?", warn=True)

    report(_is_loopback(settings.host), f"Escucha en {settings.host}:{settings.port}"
           + ("" if _is_loopback(settings.host) else " (no es loopback: la API key queda expuesta en la red)"))
    report(True if settings.proxy_token else False,
           "Token local activado" if settings.proxy_token else "Token local desactivado (recomendado: `opencode-proxy setup`)",
           warn=True)

    if key and not args.offline:
        result = check_api_key(settings)
        report(result.ok, result.message)

    running = probe_running_proxy(settings)
    report(running.ok, running.message, warn="ocupado" not in running.message)

    print()
    print(nanobrowser_instructions(settings))
    print()
    if problems:
        print(f"{problems} problema(s) encontrado(s).")
        return 1
    print("Todo en orden.")
    return 0


def cmd_config(args) -> int:
    path = _config_arg(args) or default_config_path()
    settings = load_settings(path)
    print(f"Archivo: {path}")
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
        description="Proxy local que conecta Nanobrowser con OpenCode Go.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMANDO")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", help=f"Archivo de configuración (por defecto {default_config_path()})")

    p = sub.add_parser("setup", parents=[common], help="Asistente guiado: API key, puerto, token y autoarranque")
    p.add_argument("--api-key", help="Clave de OpenCode Go (si no, se pide de forma oculta)")
    p.add_argument("--port", type=int, help="Puerto local (por defecto 8080)")
    p.add_argument("--token", choices=["generate", "none"], help="Generar token local o desactivarlo sin preguntar")
    p.add_argument("--skip-check", action="store_true", help="No probar la clave contra OpenCode Go")
    p.add_argument("-y", "--yes", action="store_true", help="No hacer preguntas; usar valores por defecto")
    svc = p.add_mutually_exclusive_group()
    svc.add_argument("--install-service", dest="install_service", action="store_true", default=None,
                     help="Instalar el arranque automático al terminar")
    svc.add_argument("--no-install-service", dest="install_service", action="store_false",
                     help="No instalar el arranque automático")
    p.set_defaults(func=cmd_setup)

    p = sub.add_parser("run", parents=[common], help="Arrancar el proxy en primer plano")
    p.add_argument("--host", help="Interfaz de escucha (por defecto 127.0.0.1)")
    p.add_argument("--port", type=int, help="Puerto (por defecto 8080)")
    p.add_argument("--log-level", help="DEBUG, INFO, WARNING o ERROR")
    p.add_argument("--log-file", help="Escribir logs en este archivo en vez de en la consola")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("ui", parents=[common], help="Abrir la interfaz web de configuración")
    p.add_argument("--no-browser", action="store_true", help="Solo imprimir la URL")
    p.set_defaults(func=cmd_ui)

    p = sub.add_parser("install-service", parents=[common],
                       help="Arrancar el proxy automáticamente al iniciar sesión (systemd, launchd o Windows)")
    p.set_defaults(func=cmd_install_service)

    p = sub.add_parser("uninstall-service", help="Quitar el arranque automático y detener el proxy")
    p.set_defaults(func=cmd_uninstall_service)

    p = sub.add_parser("doctor", parents=[common], help="Comprobar clave, conexión con OpenCode Go y puerto")
    p.add_argument("--offline", action="store_true", help="No probar la clave contra OpenCode Go")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("config", parents=[common], help="Mostrar la configuración actual (con la clave enmascarada)")
    p.add_argument("--show-token", action="store_true", help="Mostrar el token local completo")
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
