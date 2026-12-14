import json

import pytest
from fastapi.testclient import TestClient

from opencode_nanobrowser_proxy.app import create_app
from opencode_nanobrowser_proxy.config import load_settings, write_config_file

TOKEN = "ocnb_test_token"
KEY = "oc_sk_test_1234567890"


def make_ui_client(tmp_path, monkeypatch, config_values=None, env=None):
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

    values = {
        "OPENCODE_API_KEY": KEY,
        "PROXY_TOKEN": TOKEN,
        "PROXY_PORT": "8080",
    }
    if config_values is not None:
        values.update(config_values)

    path = cfg_dir / "config.env"
    write_config_file(path, values)
    if env:
        for name, value in env.items():
            monkeypatch.setenv(name, value)

    settings = load_settings(path)
    app = create_app(settings)
    client = TestClient(app, base_url="http://127.0.0.1:8080")
    return app, client, path


def auth(token=TOKEN):
    return {"Authorization": f"Bearer {token}"}


def test_api_config_requires_token(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/api/config")
    assert response.status_code == 401


def test_api_config_masks_key_and_reports_settings(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(tmp_path, monkeypatch)
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["api_key"] == "oc_sk_***7890"
    assert data["token_enabled"] is True
    assert data["host"] == "127.0.0.1"
    assert data["port"] == 8080
    assert data["default_model"] == "deepseek-v4.1-flash"
    assert data["overridden_by_env"] == []
    assert KEY not in response.text
    assert TOKEN not in response.text


def test_api_config_null_key(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(
        tmp_path,
        monkeypatch,
        config_values={"OPENCODE_API_KEY": ""},
    )
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 200
    assert response.json()["api_key"] is None


def test_api_config_reports_env_override(tmp_path, monkeypatch):
    _, client, _ = make_ui_client(
        tmp_path,
        monkeypatch,
        env={"PROXY_PORT": "9090"},
    )
    response = client.get("/api/config", headers=auth())
    assert response.status_code == 200
    data = response.json()
    assert data["port"] == 9090
    assert "port" in data["overridden_by_env"]
