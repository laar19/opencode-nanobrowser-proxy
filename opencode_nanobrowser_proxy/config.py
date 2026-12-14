"""Configuración del proxy.

Orden de prioridad (de mayor a menor):

1. Variables de entorno ya exportadas (``OPENCODE_API_KEY``, ``PROXY_PORT``...).
2. Un ``.env`` en el directorio actual (compatibilidad con instalaciones antiguas).
3. El archivo de configuración del usuario que escribe ``setup``
   (ver :func:`default_config_path`).
4. Valores por defecto.
"""

import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import dotenv_values

APP_NAME = "opencode-nanobrowser-proxy"

DEFAULT_CHAT_ENDPOINT = "https://opencode.ai/inference/go/openai/v1/chat/completions"
DEFAULT_MODELS_ENDPOINT = "https://opencode.ai/inference/go/v1/models"
DEFAULT_MODEL = "deepseek-v4.1-flash"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080

# Claves que se guardan en el archivo de configuración, en este orden.
CONFIG_KEYS = (
    "OPENCODE_API_KEY",
    "PROXY_TOKEN",
    "PROXY_HOST",
    "PROXY_PORT",
    "DEFAULT_MODEL",
    "ALLOWED_ORIGINS",
    "ALLOWED_HOSTS",
    "OPENCODE_CHAT_ENDPOINT",
    "OPENCODE_MODELS_ENDPOINT",
    "LOG_LEVEL",
)


def config_dir() -> Path:
    """Carpeta de configuración por usuario, según el sistema operativo."""
    override = os.getenv("OCNB_PROXY_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    if sys.platform.startswith("win"):
        base = os.getenv("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    base = os.getenv("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP_NAME


def default_config_path() -> Path:
    return config_dir() / "config.env"


def _split_list(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass
class Settings:
    api_key: str = ""
    proxy_token: str = ""
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    chat_endpoint: str = DEFAULT_CHAT_ENDPOINT
    models_endpoint: str = DEFAULT_MODELS_ENDPOINT
    default_model: str = DEFAULT_MODEL
    log_level: str = "INFO"
    # Orígenes extra permitidos (exactos), además de extensiones y localhost.
    allowed_origins: List[str] = field(default_factory=list)
    # Hosts extra permitidos en la cabecera Host, además de loopback.
    allowed_hosts: List[str] = field(default_factory=list)
    config_path: Optional[Path] = None


def read_config_file(path: Path) -> Dict[str, str]:
    if not path.exists():
        return {}
    return {k: (v or "") for k, v in dotenv_values(path).items()}


def load_settings(config_path: Optional[Path] = None) -> Settings:
    path = Path(config_path) if config_path else default_config_path()

    values: Dict[str, str] = {}
    values.update(read_config_file(path))
    # Compatibilidad: un .env en el directorio de trabajo sigue funcionando.
    values.update(read_config_file(Path.cwd() / ".env"))
    for key in CONFIG_KEYS:
        env_value = os.getenv(key)
        if env_value is not None:
            values[key] = env_value

    def get(key: str, default: str = "") -> str:
        return (values.get(key) or default).strip()

    port_raw = get("PROXY_PORT", str(DEFAULT_PORT))
    try:
        port = int(port_raw)
    except ValueError:
        raise ValueError(f"PROXY_PORT no es un número válido: {port_raw!r}")

    return Settings(
        api_key=get("OPENCODE_API_KEY"),
        proxy_token=get("PROXY_TOKEN"),
        host=get("PROXY_HOST", DEFAULT_HOST),
        port=port,
        chat_endpoint=get("OPENCODE_CHAT_ENDPOINT", DEFAULT_CHAT_ENDPOINT),
        models_endpoint=get("OPENCODE_MODELS_ENDPOINT", DEFAULT_MODELS_ENDPOINT),
        default_model=get("DEFAULT_MODEL", DEFAULT_MODEL),
        log_level=get("LOG_LEVEL", "INFO").upper(),
        allowed_origins=_split_list(get("ALLOWED_ORIGINS")),
        allowed_hosts=_split_list(get("ALLOWED_HOSTS")),
        config_path=path,
    )


def write_config_file(path: Path, updates: Dict[str, str]) -> None:
    """Guarda (fusionando) claves de forma atómica, con permisos 600.

    Si ``path`` es un symlink se escribe en su destino. El temporal se crea en el
    mismo directorio para que ``os.replace`` sea atómico.
    """
    target = Path(os.path.realpath(str(path)))
    current = read_config_file(target)
    current.update({k: v for k, v in updates.items() if v is not None})
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)

    ordered = [k for k in CONFIG_KEYS if k in current] + [
        k for k in current if k not in CONFIG_KEYS
    ]
    lines = ["# Generado por `opencode-proxy setup`. Puedes editarlo a mano.\n"]
    for key in ordered:
        value = current[key]
        if value == "":
            continue
        lines.append(f"{key}={value}\n")

    fd = -1
    tmp_name = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            dir=str(target.parent), prefix=".config.", suffix=".tmp"
        )
        os.chmod(tmp_name, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fd = -1
            fh.writelines(lines)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
        tmp_name = None
        try:
            os.chmod(str(target), 0o600)
        except OSError:
            pass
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


def mask_key(key: str) -> str:
    """Enmascara una clave para logs: p. ej. oc_sk_...wxyz"""
    if not key:
        return "<not set>"
    if len(key) <= 10:
        return "***"
    return f"{key[:6]}...{key[-4:]}"


def mask_api_key_for_ui(key: str) -> Optional[str]:
    """Enmascara la clave para la API de configuración.

    No expone los primeros caracteres: solo el prefijo de proveedor y los últimos 4.
    """
    if not key:
        return None
    if len(key) <= 4:
        return "***"
    if key.startswith("oc_sk_"):
        return f"oc_sk_***{key[-4:]}"
    return f"***{key[-4:]}"


def overridden_fields() -> List[str]:
    """Campos de la UI cuyo valor efectivo viene del entorno o del .env del cwd.

    El archivo config.env no cuenta como override: es precisamente lo que la UI edita.
    """
    cwd_env = read_config_file(Path.cwd() / ".env")
    mapping = {
        "OPENCODE_API_KEY": "api_key",
        "PROXY_PORT": "port",
        "PROXY_TOKEN": "token_enabled",
    }
    result: List[str] = []
    for config_key, field_name in mapping.items():
        if os.getenv(config_key) is not None or config_key in cwd_env:
            result.append(field_name)
    return result
