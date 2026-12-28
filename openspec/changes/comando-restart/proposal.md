# Proposal: `opencode-proxy restart`

## Why

Changing the port or the local token only takes effect after a restart. The CLI has no command
for it: users must know the service manager of their system (`systemctl --user restart
opencode-proxy`) or kill the process and start it again. Requested by the maintainer.

## What Changes

- New command `opencode-proxy restart`: restarts the service created by `install-service` on
  Linux (systemd), macOS (launchd) and Windows (Startup folder).
- Without an installed service it fails with a clear message and changes nothing.
- README.md / README.es.md document it. Version 1.4.0.

## Impact

- Affected specs: `architecture` (CLI and service separation).
- Affected code: `cli.py`, `service.py`, `__init__.py`. No new dependencies.
