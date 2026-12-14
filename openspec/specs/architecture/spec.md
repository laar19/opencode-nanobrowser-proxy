# Architecture Specification

## Purpose

Living specification of the local OpenAI-compatible proxy that connects the Nanobrowser
extension with OpenCode Go. It records the package boundaries, runtime composition and
configuration contracts that the code must preserve.

## Requirements

### Requirement: Package boundaries

The project SHALL be a Python package named `opencode_nanobrowser_proxy` with top-level
modules for the FastAPI application, CLI, configuration, checks, service installation and
session management. It SHALL expose the console scripts `opencode-proxy` and
`opencode-nanobrowser-proxy`, both mapped to `opencode_nanobrowser_proxy.cli:main`.

#### Scenario: Importable package
- **GIVEN** an installed wheel or an editable checkout with the package on `sys.path`
- **WHEN** a caller imports `opencode_nanobrowser_proxy`
- **THEN** `__version__` is available and no configuration or network side effect occurs at import time

#### Scenario: CLI entry points
- **GIVEN** the package is installed
- **WHEN** the user runs `opencode-proxy` or `opencode-nanobrowser-proxy`
- **THEN** the same argparse CLI in `cli.py` is executed

### Requirement: Application composition

The HTTP surface SHALL be created by `create_app(settings)`. Each app instance SHALL own
`app.state.settings`, `app.state.http_client` (an `httpx.AsyncClient`) and
`app.state.session_manager`. The `lifespan` SHALL close the HTTP client on shutdown and
call the optional `on_shutdown` callback.

#### Scenario: One client per app
- **GIVEN** two apps created with different settings
- **WHEN** each app handles a request
- **THEN** each uses its own `app.state.http_client`, not a module-level singleton

#### Scenario: Client cleanup
- **GIVEN** an app that has started
- **WHEN** the app shuts down
- **THEN** the owned HTTP client is closed exactly once

### Requirement: Upstream endpoint separation

The proxy SHALL keep the OpenCode Go chat and models endpoints as independent settings.
It SHALL NOT derive both from a single base URL.

#### Scenario: Forwarding targets
- **GIVEN** the default configuration
- **WHEN** a chat request and a models request are forwarded
- **THEN** chat goes to `.../openai/v1/chat/completions` and models to `.../go/v1/models`

### Requirement: Configuration precedence

Configuration SHALL be resolved at call time, not at import time, using this precedence:
exported environment variables, then `.env` in the current working directory, then the
per-user `config.env`, then defaults. `OCNB_PROXY_CONFIG_DIR` SHALL override the user
configuration directory.

#### Scenario: Environment wins
- **GIVEN** a value in `config.env` and a different value exported in the environment
- **WHEN** `load_settings()` is called
- **THEN** the exported environment value is used

#### Scenario: No import-time reads
- **GIVEN** the package is imported with no configuration files
- **WHEN** no CLI or app function has run
- **THEN** no configuration file is read and no secret is loaded

### Requirement: CLI and service separation

The CLI SHALL provide `setup`, `run`, `install-service`, `uninstall-service`, `doctor` and
`config`. Service installation SHALL execute the interpreted module
`sys.executable -m opencode_nanobrowser_proxy run`, so the service is independent of the
repository path. `run` SHALL write `proxy.pid` in the user configuration directory and
remove it on shutdown.

#### Scenario: Service uses the installed interpreter
- **GIVEN** the package was installed with pipx, uv tool or a venv
- **WHEN** `install-service` writes the systemd/launchd/Windows launcher
- **THEN** the command points to that interpreter and the package module

#### Scenario: PID cleanup
- **GIVEN** a running proxy with a PID file
- **WHEN** the app shuts down normally
- **THEN** the PID file is removed

### Requirement: Persistence boundaries

The application SHALL have no database and no server-side session store. The only
persistent application state SHALL be the configuration file. Session IDs SHALL be held in
memory by `SessionManager` and MAY be recomputed after a restart from the conversation
anchor.

#### Scenario: Restart
- **GIVEN** a running proxy with in-memory sessions
- **WHEN** the process restarts
- **THEN** no session map is restored and deterministic anchors produce the same derived ID again

### Requirement: Runtime dependency policy

Runtime dependencies SHALL be declared only in `pyproject.toml`: FastAPI, uvicorn with
standard extras, httpx and python-dotenv. Test dependencies SHALL be optional and SHALL
not be required at runtime. The code SHALL remain compatible with Python 3.9+.

#### Scenario: Minimal runtime
- **GIVEN** a production installation with only runtime dependencies
- **WHEN** the proxy runs
- **THEN** it does not import pytest or test-only helpers

### Requirement: Local-only operation

The default bind address SHALL be loopback (`127.0.0.1`). Docker MAY bind `0.0.0.0`
inside the container, but the published port SHALL remain on `127.0.0.1` of the host.

#### Scenario: Default host
- **GIVEN** no host configuration
- **WHEN** `run` starts uvicorn
- **THEN** it listens on `127.0.0.1`

### Requirement: Development and verification tooling

The repository SHALL use `pytest` with `asyncio_mode = strict`. HTTP tests SHALL mock
httpx and SHALL NOT require network access or an OpenCode API key. The adopted SDD tooling
(`Makefile`, `scripts/`, `openspec/`) SHALL be treated as project tooling, not as runtime
code.

#### Scenario: Offline test suite
- **GIVEN** no network and no API key
- **WHEN** `make test` or `uv run --extra test pytest` runs
- **THEN** the unit tests pass using mocked HTTP responses
