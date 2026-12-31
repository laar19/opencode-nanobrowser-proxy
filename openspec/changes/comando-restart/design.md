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
| Windows | `_windows_startup_dir() / WINDOWS_STARTUP_NAME` | `stop_running()` (PID file, identity checked), `wscript.exe <vbs>`, then wait until the new proxy is listening |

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
- D2c. On Linux/macOS a manual `run` holding the port makes the new service process fail to
  bind; `doctor` and the logs show it. Accepted (see D3).
- D3. On Linux and macOS success means that the service manager accepted the restart, not that
  the proxy answers. The port cannot be known reliably from the CLI (the service may use
  another `--config`), so the message points to `doctor` instead of probing. Windows has no
  service manager to accept anything: see D6.
- D4. On Linux, manual equivalents (`systemctl --user restart opencode-proxy`) keep working.

## Windows fixes found on a real PC (2026-12-31)

Running 1.4.0 on Windows showed two defects. Two `restart` in a row lost `proxy.pid`: the
second one ran before the first proxy had written it, so nothing was stopped; its own process
overwrote the file, could not bind the port, exited and deleted it. From then on `restart`
printed success without restarting and `uninstall-service` left the proxy running. Also,
`stop_running()` killed whatever process had the recorded number, even an unrelated one.

- D5. `run` writes `proxy.pid` only once uvicorn is listening on the port, on every platform.
  A process that cannot bind never creates, changes or deletes the file of another one. So, a
  PID file means "this proxy is accepting connections". Implementation: a `uvicorn.Server`
  subclass whose `startup()` calls the parent and then, if `self.started`, writes the file.
  The content stays a bare PID, written atomically (temporary file in the same folder and
  `os.replace`). On shutdown a process deletes the file only if it still holds its own PID;
  uvicorn also runs the lifespan shutdown after a failed bind, and that must not delete it.
- D6. On Windows `install-service` and `restart` both call `stop_running()` first and then share
  one helper: start the launcher and poll every 0.2 s until `proxy.pid` holds a valid number,
  for up to 20 s (module constants, so tests can shorten them). On timeout: `ServiceError`,
  exit 1. The launcher file stays installed and the launched process is not killed; it may
  still finish a slow start. In `install-service`, `stop_running()` runs before any launcher
  file or registry value is changed, so a failed check changes nothing.
  `install-service` must wait too, or a `restart` right after it would hit the same race.
- D7. `stop_running()` (used only on Windows) checks the identity of the process first. It asks
  Windows for its image name and command line, with
  `powershell -NoProfile -NonInteractive -Command` and `Get-CimInstance Win32_Process`, hidden
  window, 15 s timeout, no new dependency. It is our proxy when the image is `python*.exe` and the command
  line runs `-m opencode_nanobrowser_proxy run`, or a script whose file name is
  `opencode-proxy` or `opencode-nanobrowser-proxy` (optional `.exe` / `-script.py`) followed by
  `run`. Arguments may be quoted, as the VBS launcher does. A folder with that name is no match.
  - Our proxy: stop it, wait until it is gone (same query, up to 5 s), delete the PID file,
    return True. If it cannot be stopped or does not end: keep the PID file, `ServiceError`.
    Never probe with `os.kill(pid, 0)`: on Windows it is not a harmless check.
  - Process gone, or another program: do not touch it, delete the PID file, return False.
  - The query fails, times out, or finds a `python*.exe` with no readable command line: stop
    nothing, keep the PID file, raise `ServiceError`.
  - PID file empty or not a positive number: delete it, return False, without any query.
  - The answer is read as UTF-8 and PowerShell is told to write UTF-8
    (`[Console]::OutputEncoding`), with `$ErrorActionPreference = 'Stop'`. With the default
    code pages, a path such as `C:\Users\José Müller` made Python lose the whole answer and
    take the proxy for a finished process. Undecodable bytes never raise.
- D8. Order in `uninstall-service` on Windows: launcher files and registry value are removed
  first, then the proxy is stopped, so a failed check exits 1 with automatic startup removed.
- D9. Accepted limits. Two `restart` at the same time from two terminals: one may time out and
  exit 1, or see the other's PID file; the file stays correct, so the next `restart` works. A
  proxy left without PID file by an older version is not found: `restart` now exits 1 after
  the wait instead of claiming success. Two proxies on different ports with the same
  configuration folder share one PID file, and only the last one is found. The CLI and the
  service must see the same `OCNB_PROXY_CONFIG_DIR`.
- D10. Tests never touch the real machine: a `tests/conftest.py` autouse fixture points HOME,
  USERPROFILE, APPDATA and XDG_CONFIG_HOME to a temporary folder and makes any real call to
  `wscript.exe`, `reg`, `systemctl`, `launchctl` or `powershell` fail the test.
- D11. The VBS launcher is written in UTF-16 with BOM. Windows Script Host reads a file without
  BOM in the ANSI code page, so UTF-8 broke paths with accents.

Messages: `The proxy did not start within 20 seconds. The port may be in use by another program
or by an old proxy. Check the log: <log file>` and `Could not check process <pid>, so nothing
was stopped: <reason>` and `Could not stop process <pid>: <reason>`.

## Acceptance criteria

1. Linux with unit: exactly one systemctl call, `restart opencode-proxy.service`; exit 0. If
   systemctl fails: exit 1 with its error.
2. macOS with plist: unload then load, in that order; failed load gives exit 1.
3. Windows with vbs: the old process is stopped before the launcher starts; without a PID file
   the launcher still starts; a launcher that cannot start gives exit 1.
4. Every platform without launcher file: exit 1, "not installed" message, no process stopped
   or started.
5. `restart --help` and messages are in English; both READMEs list the command.
6. A `run` that cannot bind its port leaves an existing `proxy.pid` byte for byte as it was, and
   creates none if there was none, tested through the real uvicorn startup and shutdown with
   a really occupied port. A `run` that binds writes its own PID.
7. Windows: `restart` and `install-service` return 0 only after `proxy.pid` appears; if it never
   does, exit 1 with the timeout message and the log path.
8. Windows: a PID that belongs to another program is not killed, the launcher starts and exit
   is 0. If identity cannot be checked (query error, timeout, no command line) or the kill
   fails: exit 1, nothing started, PID file kept. An empty or corrupt PID file is discarded.
   Matching covers quoted and unquoted arguments, the console script with and without `.exe`,
   and rejects a folder named `opencode-nanobrowser-proxy` and `opencode.exe run`.
9. The whole suite passes on Windows and Linux without touching the real Startup folder,
   registry or user configuration. On Windows only two tests may be skipped: the POSIX file
   mode one, and the symlink one, only when Windows
   denies the privilege (WinError 1314).
   The real query also works when the command line has accents (tested on Windows with a real
   `powershell` and a harmless Python process; skipped elsewhere).
10. Real Windows: two `restart` in a row, then a third one: three exits 0, three different PIDs,
    /health answers, `proxy.pid` names the listening process; `uninstall-service` stops it.
    `install-service` over a running proxy replaces its process.
11. Real Windows: `install-service --config` with a folder that has spaces and accents starts the
    proxy, and `restart` and `uninstall-service` stop it.
