# Design

## Context

The package is published on PyPI with an English description, but user-facing program text
is currently Spanish: CLI help and output, `nanobrowser_instructions()`, the static
`web/index.html` page and its JavaScript status text, JSON `error` strings from `/api/*`,
and log messages. The README exists in English and Spanish (`README.md`,
`README.es.md`), and the Nanobrowser extension labels (`Save key`, `Test models`,
`API Key`) must stay in English as used by the extension.

The change is cross-cutting but does not change routes, JSON field names, HTTP status
codes, configuration keys, or the `ok`/`error`/`field` response schema. It must keep the 67
existing tests passing and add tests that prevent Spanish user-visible text from returning.

## Goals / Non-Goals

**Goals:**

- All user-visible program text in English: CLI help, setup, doctor, config, ui, run,
  install-service/uninstall-service, Nanobrowser instructions, web UI, API errors, logs.
- `web/index.html` uses `lang="en"`.
- Interactive yes/no prompts accept `y/yes/n/no` and also `s/si/sí` for compatibility.
- Keep JSON field names, HTTP codes, routes, config keys, and Nanobrowser labels intact.
- Update README files with English literal output examples and a note in `README.es.md`
  that the program interface is in English.
- Bump version to 1.3.0.
- Add tests using a Spanish control-word list and the CLI/UI/API scenarios below.

**Non-Goals:**

- No i18n framework, translation catalog, or runtime language switch.
- No translation of `README.es.md` prose (it remains Spanish), internal identifiers,
  docstrings/comments, or test names unless needed.
- No translation of the Nanobrowser extension labels.
- No changes to JSON field names, HTTP status codes, config keys, routes or behavior.
- No PyPI publication, PR or service restart in this change.

## Decisions

### 1. English-only program text, no i18n runtime

Translate string literals in place. A runtime translation layer would add unnecessary
complexity for a single-language program interface and could change response timing. Keep
internal identifiers and comments as they are; only strings shown to users or written to
logs are translated.

### 2. CLI

- `argparse` descriptions and option help in `cli.py` become English. Argparse's own errors
  are already English.
- `setup` wizard, prompts, results, `nanobrowser_instructions()`, `doctor` report labels,
  `config` labels and `ui` output become English.
- `cmd_ui` prints `Configuration UI: <url>` instead of only the URL, so the command output
  contains an explicit English phrase while still containing the URL as a substring.
- `run`, `install-service` and `uninstall-service` log/print messages become English,
  including `service.py` and `checks.py`.
- Exact key messages:
  - `No API key configured.`
  - `The key works (model {model}).`
  - `OpenCode Go rejected the key (HTTP {status}). Check it at https://opencode.ai/console`
  - `Nothing is listening on {host}:{port}. Start it with `opencode-proxy run`.`
  - `Port {port} is in use by another program (it does not respond as the proxy).`
  - `Port {port} is in use by another service.`
  - `The proxy {version} is running at http://{host}:{port}/v1`
  - `Could not save the configuration`
  - `Content-Type must be application/json`
  - `Origin not allowed for writes`
  - `Invalid JSON`
  - `The body must be a JSON object`
  - `Unknown field: {name}`
  - `The API key must be text`
  - `The API key must start with 'oc_sk_' and must not contain spaces, newlines, '=' or quotes`
  - `The port must be an integer between 1024 and 65535`
  - `token_enabled must be a boolean`
  - `The key does not have the expected format`
  - `Could not test the key`
- `nanobrowser_instructions()` keeps the labels **API Key**, **Save key** and **Test
  models**, and mentions the 401 caused by not pressing Save key.
- `_ask_yes_no()` accepts `("y", "yes", "s", "si", "sí")` for yes and `("n", "no")` for
  no, case-insensitive after `strip()`. The displayed hint is `Y/n` / `y/N`.

### 3. Web UI

- `web/index.html`: `lang="en"`, visible headings, labels, placeholders, button texts,
  helper paragraphs and JavaScript status/error messages in English.
- Keep `Save key`, `Test models`, `API Key` when referring to Nanobrowser.
- Keep all JSON field names and the page's existing behavior (fragment token,
  `sessionStorage`, save, test key, overrides). Only text and `lang` change.
- Status messages: `Loading configuration…`, `Testing the key…`, `Saved.`, `Restart the
  proxy or service to apply the port/token.`, `New local token: …`, `Connected. The model
  {model} responded correctly.`, token prompt errors, etc.

### 4. API errors and logs

- `/api/config` and `/api/test-key` keep HTTP codes and the `{"ok", "error", "field"}`
  schema. Error strings in English (list in Decision 2).
- `LocalOnlyGuard` and `checks.py` messages in English; the existing guard messages
  (`Host not allowed`, `Origin not allowed`, `Invalid or missing proxy token`) stay.
- Log messages in `app.py`, `cli.py` and `service.py` in English; no secret or token values
  added.
- `checks.py` messages are shared by `setup`, `doctor` and `/api/test-key`; translate them
  once there.

### 5. Compatibility

- Yes/no prompts accept both English and Spanish answers; no existing automation using
  `s`/`sí` breaks.
- JSON field names (`api_key`, `token_enabled`, `overridden_by_env`, `ok`, `error`, `field`)
  and HTTP codes remain unchanged.
- Nanobrowser labels remain `Save key`, `Test models`, `API Key`.
- No new dependencies; Python 3.9+.

### 6. Tests and control list

Add an `I18N_SPANISH_WORDS` control list in tests:
`configuración`, `clave`, `puerto`, `arrancar`, `comprobar`, `servicio`, `guardar`.
Tests assert case-insensitive absence in English user-facing outputs.

Test groups:

1. `--help` main and each subcommand (`setup`, `run`, `ui`, `install-service`,
   `uninstall-service`, `doctor`, `config`) contains no control word.
2. `setup`, `doctor`, `config` and `ui --no-browser` outputs (mocked) contain no control
   word and an English phrase (e.g. `Configuration saved`, `Configuration file`,
   `File:`, `Configuration UI:`); `ui --no-browser` still contains the URL.
3. `nanobrowser_instructions()` is English, mentions `Save key` and `401`.
4. `GET /ui` has `lang="en"` and no control words; key phrases are English.
5. `/api/config` 403/415/422 and `/api/test-key` errors are English; schemas and status
   codes unchanged.
6. `_ask_yes_no` accepts `y`, `yes`, `n`, `no`, `s`, `si`, `sí` (case-insensitive).
7. Existing 67 tests pass; update only assertions whose expected text changes
   (`No hay OPENCODE_API_KEY`, `No hay clave configurada`, `token local del proxy`,
   mocked error text if needed). No test reduction.
8. Docs: `README.md` and `README.es.md` show the new English literal outputs; README.es.md
   adds the note that the program interface is in English; docs commit `docs:`.
9. `__version__ = "1.3.0"` in a `build: [NO-TDD]` commit.

TDD groups for the implementation:

- Task 1: CLI help and `_ask_yes_no` compatibility.
- Task 2: CLI setup/doctor/config/ui outputs, checks and service messages.
- Task 3: Nanobrowser instructions and API error strings/logs.
- Task 4: web UI English text and `lang="en"`.
- Task 5: docs and version 1.3.0.
- Task 6: final verification (`make check`, `make tdd-verify`, `make report`).

## Risks / Trade-offs

- **Control-word tests can be brittle:** the list is intentionally small and specified by
  the coordinator; tests should check the required words, not every Spanish word.
- **Logs are harder to test exhaustively:** tests cover user-facing CLI/UI/API and the
  control list; log literals are translated and covered by the existing caplog no-secret
  tests.
- **`ui --no-browser` output format:** adding the `Configuration UI:` prefix changes the
  output from a bare URL; existing tests only require the URL substring. Any user script
  parsing the output can still find the URL.
- **Spanish answers compatibility:** accepting `s/si/sí` alongside `y/yes/n/no` preserves
  old workflows; the prompt hint becomes English (`Y/n`).
- **README.es.md:** remains Spanish; the added note explains that the program interface is
  in English. PyPI uses README.md, already English.

## Out of Scope

- Translating Nanobrowser UI labels or README.es.md prose.
- Localization files or runtime language switching.
- Changing routes, JSON schemas, HTTP status codes, config keys, or service behavior.
- Publishing to PyPI or restarting the PC service.
