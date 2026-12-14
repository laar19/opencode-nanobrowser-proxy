# Design

## Context

The package is published on PyPI with an English description, but user-facing program text
is still Spanish: CLI help/output, `nanobrowser_instructions()`, the static `web/index.html`
page and its JavaScript messages, JSON `error` strings from `/api/*`, and log messages.
`README.md` is English and `README.es.md` is Spanish (with a language selector). Nanobrowser
labels (`Save key`, `Test models`, `API Key`) must remain unchanged.

The archived `interfaz-web-config` change updated the baseline specs; `web-config-ui` is now
a living spec. This change adds an `english-messages` capability and keeps all wire
contracts (routes, JSON field names, HTTP status codes, config keys) unchanged.

## Goals / Non-Goals

**Goals:**

- All user-visible program text in English: CLI help, `setup`, `doctor`, `config`, `ui`,
  `run`, `install-service`/`uninstall-service`, Nanobrowser instructions, web UI, API JSON
  errors, and logs.
- `web/index.html` uses `lang="en"` and contains no Spanish control words or accented
  characters in visible/accessible text.
- Interactive yes/no prompts accept `y/yes/n/no` and `s/si/sí` (NFC-normalized,
  case-insensitive).
- Keep JSON field names, HTTP codes, routes, config keys, and Nanobrowser labels.
- Update READMEs with the new English literal output phrases and add the required Spanish
  note; bump version to 1.3.0.
- Add tests using the expanded control list and exact English phrases; keep at least the
  67 existing tests.

**Non-Goals:**

- No i18n framework or runtime language switch.
- No translation of `README.es.md` prose (it remains Spanish), internal identifiers,
  comments or docstrings.
- No translation of Nanobrowser labels.
- No changes to JSON schema, HTTP codes, routes, config keys, or service behavior.
- No PyPI publication, PR, release or PC service restart in this change.

## Decisions

### 1. English-only program text, translated in place

Translate user-visible string literals directly. Internal identifiers, comments, docstrings
and test names may remain Spanish. No translation catalog is added.

### 2. Control list and accent rule (D6)

The test control list is a regex of full words, case-insensitive:

```text
configuración|clave|puerto|arrancar|comprobar|servicio|guardar|guardado|no hay|error al|reinicia|token local|todo en orden|asistente|ningún|también
```

Compile as `r"\b(?:...)\b"` with `re.IGNORECASE`. In addition, no character from
`[áéíóúñ¿¡]` may appear in CLI outputs, `/ui` (including `<title>`, `placeholder` and
`aria-*` attributes), or JSON `error` fields. No compatibility notice with accented text
is printed, so no exception is needed.

`--help` tests set `LC_ALL=C.UTF-8` (D12) so argparse output does not depend on the system
locale.

### 3. CLI exact behavior and key phrases (D5, D7)

- All `argparse` descriptions and option help are English.
- `ui --no-browser` prints only the URL (unchanged shape); no `Configuration UI:` prefix.
  Its English phrase is the `--help` description `Open the local web configuration
  interface`.
- `nanobrowser_instructions()` is English, retains **API Key**, **Save key**, **Test
  models**, and mentions the 401 caused by omitting Save key.
- `_ask_yes_no()` accepts `("y", "yes", "s", "si", "sí")` for yes and `("n", "no")` for
  no. Normalize input with `unicodedata.normalize("NFC", answer).strip().lower()`. Empty
  input returns the default; invalid input loops. The prompt hints are `Y/n` and `y/N`.
- Key English phrases (D7), checked by tests:

| Command / state | Exact phrase or line |
|---|---|
| `setup` | `[ok] Configuration saved to {path}` |
| `setup` / key check | `The key works (model {model}).` |
| `doctor` | `Everything looks good.` |
| `config` | `File: {path}` |
| `ui` (`--help`) | `Open the local web configuration interface` |
| `run` | `OpenCode proxy {version} at http://{host}:{port}/v1 (local token: {yes/no})` |
| `install-service` (Linux) | `systemd user service installed at {unit} and started.` |
| `uninstall-service` (Linux) | `systemd service removed.` |
| `_ask_yes_no` hint | `Y/n` or `y/N` |
| Web title | `OpenCode Proxy — Configuration` |
| Web token prompt | `Local token` |
| Web loading | `Loading configuration...` |
| Web saved | `Saved.` |
| Web testing | `Testing the key...` |
| Web success | `Connected. The model {model} responded correctly.` |
| Web restart warning | `Restart the proxy or service to apply the port/token.` |

Other exact CLI messages:

- `opencode-nanobrowser-proxy {version} setup wizard`
- `Configuration will be saved to: {path}`
- `Testing the key with OpenCode Go (minimal 1-token request)...`
- `[!] Port {port} is already in use (maybe the proxy is already running?).`
- `To start it now: opencode-proxy run`
- `[ok] Configuration file: {path}`
- `[ok] Configuration file permissions: {mode}`; warning suffix ` (other users can read your key: chmod 600 {path})`
- `[!] Also using {path} (it takes precedence over the configuration file).`
- `[ok] API key configured: {mask}`
- `[x] No OPENCODE_API_KEY configured.`
- `[!] The API key does not start with 'oc_sk_'; is it an OpenCode Go key?`
- `[ok] Listening on {host}:{port}`
- `[x] Listening on {host}:{port} (not loopback: the API key is exposed to the network)`
- `[ok] Local token enabled`
- `[!] Local token disabled (recommended: opencode-proxy setup)`
- `{n} problem(s) found.`
- `No OPENCODE_API_KEY configured. Run opencode-proxy setup.` (run warning)
- `No API key configured; run opencode-proxy setup first.` (install-service)
- `No API key configured.` (checks/doctor/test-key)
- `Could not write {path}` (run PID warning)
- `systemctl not found. Run opencode-proxy run manually or use your service manager.` (service)

### 4. Yes/no compatibility (D4)

Only the language changes. Empty input returns the default. Invalid input re-prompts.
Normalize with `unicodedata.normalize("NFC", ...).strip().lower()`. Accept:

- Yes: `y`, `yes`, `s`, `si`, `sí` (including NFD `s` + combining acute).
- No: `n`, `no`.

Tests cover `y`, `yes`, `s`, `si`, `sí` in NFC and NFD, `n`, `no`, empty input and an
invalid answer followed by `y`.

### 5. Web UI (D5, D7)

`web/index.html` uses `lang="en"` and all visible/accessible text and JavaScript status
messages are English. Names, routes, JSON fields and behavior are unchanged. Keep
Nabrowser labels `Save key`, `Test models`, `API Key`. Use ASCII `...` in status strings
(`Loading configuration...`, `Testing the key...`) and no accented characters.

Web messages:

- `OpenCode Proxy — Configuration` (title; em dash is allowed, not in the accent class)
- `Local proxy configuration for Nanobrowser. Nothing here leaves your device except requests to OpenCode Go.`
- `Local token`; `The proxy requires a local token. Paste the local token (ocnb_...) to configure it.`; `Use token`
- `OpenCode Go`; `OpenCode Go API key`; placeholder `(no key)`; `Leave empty to keep the current key. Only the masked value is shown.`
- `Local port`; `Require local token for Nanobrowser`; `If you enable it, save the token shown and restart the proxy. Nanobrowser must use that token as API Key and press Save key.`
- `Save`; `Test key`; `Reload`
- `How to use it in Nanobrowser`; `Provider Type: Custom (OpenAI-compatible)`; `Server address: http://127.0.0.1:8080/v1`; `Model: deepseek-v4.1-flash`; `After pasting the API Key, press Save key. Without that step Nanobrowser sends requests without Authorization and you will see 401.`
- JS status/errors: `Token missing or incorrect`; `Loading configuration...`; `Paste the local token to continue.`; `Saved.`; `Restart the proxy or service to apply the port/token.`; `New local token: {token}`; `Testing the key...`; `Connected. The model {model} responded correctly.`; `Enter the local token.`; `Paste the local token to continue.`; generic API errors from the server.

### 6. API JSON errors and logs (D2, D3, D9)

- `/api/config` and `/api/test-key` keep status codes and `{"ok", "error", "field"}`.
- Guard messages already English: `Host not allowed`, `Origin not allowed`,
  `Invalid or missing proxy token`.
- Exact config errors:
  - `Invalid JSON.`
  - `The body must be a JSON object.`
  - `Unknown field: {name}.`
  - `The API key must be text.`
  - `The API key must start with 'oc_sk_' and must not contain spaces, newlines, '=' or quotes.`
  - `The port must be an integer between 1024 and 65535.`
  - `token_enabled must be a boolean.`
  - `Could not save the configuration.`
  - `Content-Type must be application/json.`
  - `Origin not allowed for writes.`
- Exact `/api/test-key` errors (D9):
  - No key: `No API key configured.`
  - Upstream 401: `OpenCode Go rejected the key (HTTP 401). Check it at https://opencode.ai/console`
  - Upstream 403: `OpenCode Go rejected the key (HTTP 403). Check it at https://opencode.ai/console`
  - Upstream 502 (or other non-200): `OpenCode Go responded HTTP 502.` (status substituted)
  - Timeout: `The request to OpenCode Go timed out.`
  - Invalid key format: `The key does not have the expected format.`
  - Unexpected failure: `Could not test the key.`
- `checks.py` uses these exact messages for setup/doctor too.
- All logger messages in `app.py`, `cli.py` and `service.py` are English, including guard
  rejection logs (`Request rejected: Host not allowed (...)`,
  `Request rejected: Origin not allowed (...)`,
  `Request rejected: missing or incorrect local token`), forwarding/chat/error logs and
  config errors. No secret values are logged.
- A `caplog` test covers a 403 rejection and a `test-key` error with the control list and
  accent check.

### 7. READMEs (D10)

- `README.md` and `README.es.md` contain the new English key phrases from D7 and no old
  Spanish program outputs (`No hay OPENCODE_API_KEY`, `Todo en orden`, `Archivo:`,
  `Configuración guardada`, etc.).
- Add a literal English output section with the exact phrases: `[ok] Configuration saved
  to ...`, `The key works (model deepseek-v4.1-flash).`, `Everything looks good.`,
  `File: ...`, `OpenCode proxy 1.3.0 at http://127.0.0.1:8080/v1 (local token: yes)`,
  `systemd user service installed at ... and started.`, `systemd service removed.`, plus the
  web states.
- `README.es.md` adds exactly:

  `> Nota: desde la versión 1.3.0 los mensajes del programa y de la interfaz web están en inglés.`

- Both READMEs keep the Nanobrowser labels and all absolute links.

### 8. Version and tests (D1, D8, D11)

- `__version__ = "1.3.0"` only in `opencode_nanobrowser_proxy/__init__.py` (pyproject reads it
  dynamically); commit `build: [NO-TDD]`.
- At least 67 tests remain; text assertions change only in `[RED]`; no test deletion and no
  `[TESTS-REDUCED]`.
- Add `openspec/changes/mensajes-en-ingles/specs/english-messages/spec.md` with ADDED
  requirements and GIVEN/WHEN/THEN scenarios for CLI, UI, API, logs and yes/no compatibility;
  `openspec validate` must pass.
- Implementation TDD groups:
  1. CLI help and `_ask_yes_no`.
  2. CLI outputs + checks/service messages.
  3. Nanobrowser instructions, API errors and logs.
  4. Web UI `lang="en"` and English text.
  5. READMEs + version 1.3.0.
  6. Final verification (`make check`, `make tdd-verify`, `make report`).

## Risks / Trade-offs

- The expanded control list and accent regex may catch a legitimate English word or an
  accessible attribute; tests should inspect actual output and fix strings rather than
  weaken the list.
- `checks.py` messages are shared by `setup`, `doctor` and `/api/test-key`; changing them
  updates all three consistently.
- Dropping upstream error detail from non-200 responses makes `/api/test-key` deterministic
  for D9; status code and outcome remain visible.
- `--help` locale is pinned with `LC_ALL=C.UTF-8` in tests only; no runtime behavior change.
- READMEs remain bilingual; the exact Spanish note is required in `README.es.md`.
