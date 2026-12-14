# Tasks

## 1. CLI help and yes/no compatibility

**Acceptance:** criteria 1, 6; D4, D5, D12.

- [x] 1.1 RED: set `LC_ALL=C.UTF-8` in help tests; assert no control words/accented chars in main and subcommand help; test `_ask_yes_no` with `y`, `yes`, `s`, `si`, `sí` (NFC/NFD), `n`, `no`, empty default and invalid retry.
- [x] 1.2 GREEN: translate argparse help and `_ask_yes_no` (NFC + `lower()`, accepted answers); keep `ui` output URL-only.
- [x] 1.3 Verify existing CLI tests and count >= 67.

## 2. CLI outputs, checks and service messages

**Acceptance:** criteria 2, 3; D2, D7, D9.

- [x] 2.1 RED: assert English key phrases for `setup`, `doctor`, `config`, `ui --help`; no control words/accented chars; translate text assertions in existing tests (`No hay OPENCODE_API_KEY`, etc.).
- [x] 2.2 GREEN: translate `cli.py` setup/doctor/config/run/service messages, `checks.py` messages and `service.py` messages; `nanobrowser_instructions()` English with `Save key` and `401`.
- [x] 2.3 GREEN: make `/api/test-key` error messages deterministic and exact (`No API key configured.`, 401, 502, timeout, format, unexpected).

## 3. API errors and logs

**Acceptance:** criterion 5; D2, D3, D9.

- [x] 3.1 RED: tests for 403/415/422 `/api/config` errors, `/api/test-key` error values, and `caplog` on 403 + test-key error with control list/accent rule.
- [x] 3.2 GREEN: translate `app.py` JSON errors, guard/forwarding/chat/error logs and `checks.py` messages; keep JSON keys and HTTP codes.
- [x] 3.3 Verify no secret values in logs and schemas unchanged.

## 4. Web UI English

**Acceptance:** criterion 4; D5, D6, D7.

- [x] 4.1 RED: assert `lang="en"`, no control words/accents in `/ui` (body, `<title>`, placeholders, `aria-*`), and exact English status phrases in the HTML/JS.
- [x] 4.2 GREEN: translate all visible/JS text in `web/index.html`, set `lang="en"`, keep Nanobrowser labels.
- [x] 4.3 Verify page behavior remains identical (fragment/sessionStorage/test/save).

## 5. READMEs and version 1.3.0

**Acceptance:** criteria 8, 9; D10, D11.

- [x] 5.1 RED: tests/grep for D7 key phrases in both READMEs, absence of old Spanish outputs, exact Spanish note in `README.es.md`.
- [x] 5.2 GREEN: add English literal output sections to both READMEs and the exact Spanish note; keep absolute links and Nanobrowser labels.
- [x] 5.3 GREEN: `__version__ = "1.3.0"` only in `__init__.py`; commit `build: [NO-TDD] subir versión a 1.3.0 (mensajes en inglés)`.

## 6. Final verification

**Acceptance:** criterion 7; process requirements.

- [x] 6.1 Run `make check`, `make tdd-verify`, `make report RUN_TESTS=1` and `git log --oneline --reverse 164971f..HEAD`; ensure >= 67 tests and `SDD_REPORT=PASSED`.
- [x] 6.2 Verify `openspec validate mensajes-en-ingles` passes.
- [x] 6.3 Publish branch and deliver final RESULT with literal outputs; no PR, PyPI or service restart.
