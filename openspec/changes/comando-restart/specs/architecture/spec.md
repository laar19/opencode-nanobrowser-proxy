## MODIFIED Requirements

### Requirement: CLI and service separation

The CLI SHALL provide `setup`, `run`, `install-service`, `uninstall-service`, `restart`,
`doctor` and `config`. Service installation SHALL execute the interpreted module
`sys.executable -m opencode_nanobrowser_proxy run`, so the service is independent of the
repository path. `run` SHALL write `proxy.pid` in the user configuration directory once it is
listening on its port, and remove it on shutdown.

#### Scenario: Service uses the installed interpreter
- **GIVEN** the package was installed with pipx, uv tool or a venv
- **WHEN** `install-service` writes the systemd/launchd/Windows launcher
- **THEN** the command points to that interpreter and the package module

#### Scenario: PID cleanup
- **GIVEN** a running proxy with a PID file
- **WHEN** the app shuts down normally
- **THEN** the PID file is removed

#### Scenario: Port already in use
- **GIVEN** a running proxy with a PID file
- **WHEN** a second `run` cannot bind the same port and exits
- **THEN** the PID file still names the first proxy

## ADDED Requirements

### Requirement: Service restart

`restart` SHALL restart the service created by `install-service` without rewriting its
launcher file, and SHALL fail without stopping or starting any process when that service is
not installed.

#### Scenario: Restart an installed service
- **GIVEN** a service installed with `install-service`, running or stopped
- **WHEN** `opencode-proxy restart` runs
- **THEN** the previous service process is stopped, a new start is requested from the platform and the command exits 0; on Windows, only after the new proxy is listening

#### Scenario: Restart without an installed service
- **GIVEN** no launcher file from `install-service`
- **WHEN** `opencode-proxy restart` runs
- **THEN** it exits 1, explains how to install the service, and no process is stopped or started

#### Scenario: Consecutive restarts on Windows
- **GIVEN** a service installed on Windows
- **WHEN** `opencode-proxy restart` runs several times in a row
- **THEN** each run returns after the new proxy is listening, and each one replaces the previous process

#### Scenario: The proxy does not start on Windows
- **GIVEN** a service installed on Windows whose port is taken by another program
- **WHEN** `opencode-proxy restart` runs
- **THEN** it exits 1 and names the log file

#### Scenario: Reused process number on Windows
- **GIVEN** a `proxy.pid` whose number now belongs to another program
- **WHEN** `restart`, `install-service` or `uninstall-service` runs
- **THEN** that program is not stopped

#### Scenario: Process identity cannot be checked on Windows
- **GIVEN** a `proxy.pid` whose process cannot be identified
- **WHEN** `restart` or `install-service` runs
- **THEN** it exits 1, no process is stopped or started, and the PID file is kept
