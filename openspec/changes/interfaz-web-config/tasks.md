# Tasks

## 1. Config read API and masking

**Prerequisites:** none. **Acceptance:** criteria 2, 17 (API no-store), A6, A7.

- [x] 1.1 RED: add `tests/test_ui.py` cases for `GET /api/config` (401 without token, 200 with token, masked key, `api_key: null`, `overridden_by_env`, `Cache-Control: no-store`).
- [x] 1.2 GREEN: add the masking/override helpers and `GET /api/config`; make the route read `app.state.settings` per request.
- [x] 1.3 Verify `make test` still passes the existing 21 tests.

## 2. Config write, atomic persistence and validation

**Prerequisites:** task 1. **Acceptance:** criteria 3, 5, 6, 7, 9, 19, 21, 22, S1, A3, A8.

- [x] 2.1 RED: add tests for valid key save, mode `0600`, preserved keys, symlink target, failed replace leaving the original intact, injection characters, invalid port, `restart_required`, and token generated once.
- [x] 2.2 GREEN: make `write_config_file()` atomic (`realpath`, temp, `os.chmod`, `os.replace`, cleanup) and implement `POST /api/config` validation and response.
- [x] 2.3 GREEN: support `token_enabled` generation/clearing and `ocnb_` in the POST response only.
- [x] 2.4 Verify the existing config/CLI tests still pass.

## 3. Write protection and `/api/*` authentication

**Prerequisites:** task 2. **Acceptance:** criteria 4, 14, 15, 16, S2, S3, A1, A2, A4.

- [x] 3.1 RED: add tests for missing token (401), client `oc_sk_` rejected on `/api/*`, `Host: evil.example` on `/ui` and `/api/config`, extension/foreign/missing Origin (403), own Origin with `ALLOWED_HOSTS`, `Content-Type: text/plain` (415), and unknown/malformed JSON (422); assert the file is unchanged.
- [x] 3.2 GREEN: add the write guard with order 415 → 403 → 422, exact token comparison with `hmac.compare_digest`, and the per-request `app.state.settings` guard.

## 4. Hot reload, test-key and secret-free logs

**Prerequisites:** tasks 1–3. **Acceptance:** criteria 8, 18, 20, A5, S4, S5.

- [x] 4.1 RED: add tests that a new key is used by the next mocked `/v1/chat/completions`, `POST /api/test-key` returns 200/`ok` for success and httpx error, no saved key message, 10 s timeout, and `caplog` contains neither key nor token.
- [x] 4.2 GREEN: replace `app.state.settings` with `dataclasses.replace` for key-only changes, run `check_api_key` in a threadpool, and sanitize logging.

## 5. Static UI page and headers

**Prerequisites:** tasks 1–4. **Acceptance:** criteria 1, 17, 21 (UI not exposing token), S2.

- [x] 5.1 RED: add tests for `GET /ui` 200 `text/html`, no key/token in the body, CSP/nosniff/no-store, and `Cache-Control: no-store` on `/api/*`.
- [x] 5.2 GREEN: add `web/index.html` with the vanilla form, fragment → `sessionStorage` handoff, `history.replaceState`, token prompt and save/test flows; add package data and the `/ui` route.

## 6. CLI `ui`, setup text and README

**Prerequisites:** tasks 1–5. **Acceptance:** criteria 10, 11, 12, 23, A9.

- [x] 6.1 RED: add CLI tests for `ui --no-browser` (with and without token) and `webbrowser.open` called once; add a test for **Save key** and the local-token label in `nanobrowser_instructions()`.
- [x] 6.2 GREEN: implement `opencode-proxy ui`, update `nanobrowser_instructions()`, and add the README "Interfaz web" section, Nanobrowser **Save key** note and 401 troubleshooting.
- [x] 6.3 Verify `grep -n "Save key\|opencode-proxy ui" README.md` returns at least 3 lines.

## 7. Final verification and evidence

**Prerequisites:** tasks 1–6. **Acceptance:** criterion 13, final RESULT requirements.

- [x] 7.1 Run `uv run --extra test pytest` and `make test`; all tests pass.
- [x] 7.2 Run `make report RUN_TESTS=1` (or `$SDD_MAKE report RUN_TESTS=1`), `make tdd-verify`, and `git log --oneline --reverse 1bb3cd8..HEAD`.
- [x] 7.3 Publish the final RESULT with the literal report output, TDD verification, commit list and README grep.

## 8. Revisión C1: token no ASCII

**Prerequisites:** tasks 1–7. **Acceptance:** C1–C3 de 016.

- [x] 8.1 RED: token no ASCII en `/api/config` y `/v1/models` → 401, no 500.
- [x] 8.2 GREEN: comparar el token como bytes UTF-8 en `hmac.compare_digest`.
- [x] 8.3 Cobertura C2/C3: `config.env` previo 0644 → 0600; `caplog` de `POST /api/config` sin clave ni token.
