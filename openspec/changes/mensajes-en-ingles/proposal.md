# Proposal

## Why

The package is already published on PyPI with an English description, but the CLI, the web
configuration interface, the JSON errors from `/api/*` and the log messages are still in
Spanish. Users who install from PyPI without reading Spanish see a mixed-language product,
and the tests and READMEs must keep the two language surfaces consistent.

This change makes the program interface English-first while keeping the Spanish README as a
localized document and preserving the Nanobrowser extension labels (`Save key`,
`Test models`, `API Key`).

## What Changes

- Translate every user-visible program message to English:
  - CLI `--help` and subcommand help; `setup`, `doctor`, `config`, `ui`, `run`,
    `install-service` and `uninstall-service` output.
  - Nanobrowser instructions printed by `setup`/`doctor`, keeping **Save key** and the
    401 explanation.
  - `web/index.html` visible text, JavaScript status/error text and `lang="en"`.
  - JSON `error` strings from `/api/config` and `/api/test-key`.
  - Log messages from the proxy, CLI, checks and service helpers.
- Keep unchanged: JSON field names, HTTP status codes, `ok`/`error`/`field` schema,
  `Save key`/`Test models`/`API Key`, command names and config keys.
- Make interactive yes/no prompts accept `y/yes/n/no` **and** `s/si/sí` for compatibility.
- Update the test suite to assert English output with a control list of Spanish words, and
  keep the existing 67 tests passing.
- Update `README.md` and `README.es.md` with the new English literal outputs; add a note in
  `README.es.md` that the program interface is in English.
- Bump `__version__` to `1.3.0`.

## Capabilities

### New Capabilities

- `english-messages`: all user-visible program text (CLI, web UI, API errors, logs) is in
  English, with compatibility for Spanish yes/no answers and unchanged wire contracts.

### Modified Capabilities

- None at the requirement level: the baseline API, architecture, data model and security
  contracts (field names, routes, status codes, validation) remain unchanged. Only the
  human-readable language of the messages changes.

## Impact

- `opencode_nanobrowser_proxy/cli.py`, `checks.py`, `service.py`, `app.py`.
- `opencode_nanobrowser_proxy/web/index.html`.
- `tests/test_proxy.py`, `tests/test_ui.py` and new i18n tests.
- `README.md`, `README.es.md`.
- `opencode_nanobrowser_proxy/__init__.py` (version 1.3.0).
- No new dependencies, no route or schema changes, no PyPI publication in this change.
