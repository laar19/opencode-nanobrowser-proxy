# Design: `opencode-proxy restart`

## Behavior

`service.restart() -> str` dispatches by platform like `install()` / `uninstall()`; the CLI
prints the returned text and exits 0, or prints `[x] <error>` and exits 1 on `ServiceError`.

"Installed" means that the launcher file written by `install-service` exists. It is checked
before anything is stopped.

| Platform | Launcher file | Action |
| :--- | :--- | :--- |
| Linux | `_systemd_unit_path()` | `systemctl --user restart opencode-proxy.service` |
| macOS | `_launchd_plist_path()` | `launchctl unload <plist>` (result ignored: it may not be loaded), then `launchctl load -w <plist>`; a non-zero load is an error |
| Windows | `_windows_startup_dir() / WINDOWS_STARTUP_NAME` | `stop_running()` (PID file), then `wscript.exe <vbs>` |

A service that is installed but stopped is started, on every platform.

## Messages (English)

- Success: `Proxy service restarted. Check it with: opencode-proxy doctor`
- Not installed: `Automatic startup is not installed, so there is no service to restart. Run
  opencode-proxy install-service, or stop opencode-proxy run with Ctrl+C and start it again.`
- Failures: `systemctl --user restart opencode-proxy.service failed: <stderr>`,
  `launchctl load failed: <stderr>`, `Could not start <vbs>: <error>` (Windows). A missing
  systemctl and an unsupported platform reuse the existing `ServiceError` messages.

## Decisions

- D1. The launcher file is not rewritten: the service keeps the `--config` it was installed
  with. Therefore `restart` takes no `--config` option.
- D2. `restart` manages only the installed service. Without one, a proxy started by hand with
  `run` is not touched (its terminal, flags and environment cannot be reproduced) and the
  error tells the user what to do.
- D2a. Windows has no service manager, so the running proxy is the one named in `proxy.pid`,
  as in `uninstall-service`. If the service is installed and the user also started a proxy by
  hand, that one is stopped and replaced by the service. Accepted.
- D2b. On Windows a missing or stale PID file is not an error: the launcher is started anyway.
  `stop_running()` ends the process immediately there, so there is no extra wait.
- D2c. On Linux/macOS a manual `run` holding the port makes the new service process fail to
  bind; `doctor` and the logs show it. Accepted (see D3).
- D3. Success means that the service manager accepted the restart, not that the proxy answers.
  The port cannot be known reliably from the CLI (the service may use another `--config`), so
  the message points to `doctor` instead of probing.
- D4. On Linux, manual equivalents (`systemctl --user restart opencode-proxy`) keep working.

## Acceptance criteria

1. Linux with unit: exactly one systemctl call, `restart opencode-proxy.service`; exit 0. If
   systemctl fails: exit 1 with its error.
2. macOS with plist: unload then load, in that order; failed load gives exit 1.
3. Windows with vbs: the old process is stopped before the launcher starts; without a PID file
   the launcher still starts; a launcher that cannot start gives exit 1.
4. Every platform without launcher file: exit 1, "not installed" message, no process stopped
   or started.
5. `restart --help` and messages are in English; both READMEs list the command.
