# Tasks

## 1. `restart` on Linux and CLI command

**Acceptance:** criteria 1, 4 (Linux), 5 (help).

- [x] 1.1 RED: CLI tests with a recorded `systemctl`: success, failure, not installed; help in English.
- [x] 1.2 GREEN: `service.restart()` for systemd and `cmd_restart`.

## 2. macOS and Windows (depends on 1)

**Acceptance:** criteria 2, 3, 4.

- [x] 2.1 RED: launchctl order and failure; Windows stop-then-start, no PID file, launcher failure; not installed.
- [x] 2.2 GREEN: `_restart_launchd` and `_restart_windows`.

## 3. Documentation and version 1.4.0 (depends on 2)

**Acceptance:** criterion 5.

- [x] 3.1 RED: both READMEs list `opencode-proxy restart`; version is 1.4.0.
- [x] 3.2 GREEN: READMEs, AGENTS.md, learning guide, `__version__`.

## 4. PID file only while listening, and isolated tests (depends on 3)

**Acceptance:** criteria 6 and 9. Design D5, D10.

- [x] 4.1 RED: `conftest.py` guard, tests portable to Windows, failing tests for the PID file.
- [x] 4.2 GREEN: `run` writes `proxy.pid` once it is listening.

## 5. Safe stop and real wait on Windows (depends on 4)

**Acceptance:** criteria 3, 7 and 8. Design D6, D7, D8.

- [ ] 5.1 RED: identity check, failed check, timeout, and `install-service` waiting.
- [ ] 5.2 GREEN: `stop_running()` checks identity; `restart` and `install-service` wait.

## 6. Verification on real Windows (depends on 5)

**Acceptance:** criterion 10.

- [ ] 6.1 Install from the branch commit and run the real sequence.
