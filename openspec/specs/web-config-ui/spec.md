# web-config-ui Specification

## Purpose
TBD - created by archiving change interfaz-web-config. Update Purpose after archive.

## Requirements

### Requirement: Static configuration page

The proxy SHALL serve a static `GET /ui` page from package data without requiring the
local token and without embedding any configured API key or token. `PUBLIC_PATHS` SHALL
exempt `/ui` only from the token check; Host validation SHALL still apply. The response
SHALL include `Content-Security-Policy`, `X-Content-Type-Options: nosniff` and
`Cache-Control: no-store`.

#### Scenario: Public page
- **GIVEN** `PROXY_TOKEN` is enabled and the request has no Authorization header
- **WHEN** a loopback client requests `GET /ui`
- **THEN** the response is 200 `text/html` and contains neither the configured API key nor the token

#### Scenario: Security headers
- **GIVEN** any valid `GET /ui` request
- **WHEN** the response is returned
- **THEN** it includes the CSP, `nosniff` and `no-store` headers

#### Scenario: DNS rebinding on a public path
- **GIVEN** a request with `Host: evil.example`
- **WHEN** it targets `/ui` or `/api/config`
- **THEN** the guard rejects it with 403

### Requirement: Configuration read API

`GET /api/config` SHALL require the exact local token when enabled and SHALL return the
effective configuration with the OpenCode key masked, `token_enabled`, `host`, `port`,
`default_model` and `overridden_by_env`. It SHALL NOT return the full API key, the local
token or `config_path`. A missing key SHALL be reported as `api_key: null`. All `/api/*`
responses SHALL include `Cache-Control: no-store`.

#### Scenario: Unauthorized read
- **GIVEN** a token is enabled
- **WHEN** `GET /api/config` is requested without the token
- **THEN** the response is 401 and no configuration is returned

#### Scenario: Masked read
- **GIVEN** a token is enabled and a valid request carries it
- **WHEN** `GET /api/config` is returned
- **THEN** `api_key` contains only the `oc_sk_***` mask plus the last four characters and the full key is absent

#### Scenario: No key configured
- **GIVEN** no OpenCode key is configured
- **WHEN** `GET /api/config` is returned
- **THEN** `api_key` is `null`

#### Scenario: Environment override reporting
- **GIVEN** `OPENCODE_API_KEY` or `PROXY_PORT` is set in the environment or the cwd `.env`
- **WHEN** `GET /api/config` is returned
- **THEN** `overridden_by_env` lists the corresponding logical field names

### Requirement: Configuration write API

`POST /api/config` SHALL accept only JSON objects with `api_key`, `port` and
`token_enabled`. It SHALL validate the API key against
`^oc_sk_[A-Za-z0-9_-]{8,200}$` after `strip()`, the port as an integer in 1024–65535, and
`token_enabled` as a boolean. Unknown fields, malformed JSON and non-object bodies SHALL
return 422. Writes SHALL be atomic, preserve unrelated configuration keys and leave the
file at mode `0600` (following symlink targets). The response SHALL report
`restart_required` only when `port` or `token_enabled` actually differs from memory, and
SHALL return a newly generated `ocnb_` token only once, in the activating POST.

#### Scenario: Save a new key
- **GIVEN** a valid token and a valid JSON body with a new `oc_sk_` key
- **WHEN** `POST /api/config` succeeds
- **THEN** the file contains the new key with mode `0600` and unrelated keys are preserved

#### Scenario: Injection attempt
- **GIVEN** an `api_key` containing a newline, `=`, a quote or an internal space
- **WHEN** it is submitted
- **THEN** the response is 422 with `ok: false` and the file is unchanged

#### Scenario: Invalid port
- **GIVEN** a port outside 1024–65535 or a non-integer port
- **WHEN** it is submitted
- **THEN** the response is 422 and the file is unchanged

#### Scenario: Restart flag
- **GIVEN** a write that changes the port or enables/disables the token
- **WHEN** the write succeeds
- **THEN** `restart_required` is true

#### Scenario: Token generated once
- **GIVEN** no local token exists
- **WHEN** a write enables the token
- **THEN** the response contains a `token` starting with `ocnb_` and a subsequent `GET /api/config` does not include it

#### Scenario: Atomic write failure
- **GIVEN** an existing `config.env` and a replace operation that raises
- **WHEN** the write fails
- **THEN** the original file is intact and no temporary file remains

### Requirement: Write request protection

The write endpoints SHALL run `LocalOnlyGuard` first (Host, global Origin, token), then
require `Content-Type: application/json` (415 otherwise), then an `Origin` equal to the
proxy's own origin using the in-memory port (403 otherwise), then validate the body (422).
Missing Origin, a browser-extension Origin, a foreign web Origin or localhost on another
port SHALL be rejected with 403 and the file SHALL remain unchanged. A Bearer `oc_sk_...`
SHALL NOT authenticate `/api/*` when a local token is enabled.

#### Scenario: Missing token on write
- **GIVEN** a token is enabled
- **WHEN** `POST /api/config` is sent without Authorization
- **THEN** the response is 401 and the file is unchanged

#### Scenario: Extension Origin on write
- **GIVEN** a valid token and `Origin: chrome-extension://<32 a-p characters>`
- **WHEN** a write is attempted
- **THEN** the response is 403 and the file is unchanged

#### Scenario: JSON required
- **GIVEN** a valid token and own Origin
- **WHEN** the body is sent as `text/plain`
- **THEN** the response is 415 and the file is unchanged

#### Scenario: Client OpenCode key rejected as local token
- **GIVEN** a local token is enabled and the client sends `Bearer oc_sk_...`
- **WHEN** it calls `/api/config`
- **THEN** the response is 401

#### Scenario: Own Origin with allowed host
- **GIVEN** an `ALLOWED_HOSTS` entry and the configured in-memory port
- **WHEN** a write carries `Origin: http://<allowed-host>:<port>`
- **THEN** the Origin is accepted

### Requirement: Key test endpoint

`POST /api/test-key` SHALL run under the same token/JSON/Origin rules and SHALL return
HTTP 200 with `ok: true` or `ok: false` for syntactically valid requests. It SHALL use
`checks.check_api_key` with a 10-second timeout, SHALL NOT echo or log the key, and SHALL
return `{"ok": false, "error": "No hay clave configurada"}` when no key is available.
Malformed JSON, non-object bodies and unknown fields SHALL return 422.

#### Scenario: Valid key test
- **GIVEN** a mocked successful key check
- **WHEN** `POST /api/test-key` is called
- **THEN** the response is 200 with `ok: true` and the model name

#### Scenario: Provider error
- **GIVEN** a mocked httpx error during the key check
- **WHEN** the test runs
- **THEN** the response is 200 with `ok: false` and no key appears in the response or logs

#### Scenario: No saved key
- **GIVEN** no API key is configured and no key is sent
- **WHEN** `POST /api/test-key` is called
- **THEN** the response is 200 with `ok: false` and `"No hay clave configurada"`

### Requirement: Token handoff and UI command

The CLI SHALL provide `opencode-proxy ui [--no-browser]`. Without `--no-browser` it SHALL
call `webbrowser.open` once with `http://127.0.0.1:<port>/ui#token=<urlencoded token>`
when a token exists, or without the fragment when it does not. With `--no-browser` it
SHALL print the URL and return 0 without opening a browser. The UI JavaScript SHALL move
the fragment token to `sessionStorage` and remove the fragment with
`history.replaceState`; the token SHALL never be sent to the server in the URL.

#### Scenario: Open with token
- **GIVEN** a configured token
- **WHEN** `opencode-proxy ui` runs without `--no-browser` and with `webbrowser.open` mocked
- **THEN** the mock is called once with the URL containing the encoded token in the fragment

#### Scenario: No browser
- **GIVEN** a configured token
- **WHEN** `opencode-proxy ui --no-browser` runs
- **THEN** it prints the URL with the fragment and returns 0

#### Scenario: No token
- **GIVEN** token disabled
- **WHEN** `opencode-proxy ui --no-browser` runs
- **THEN** the printed URL has no `#token=` fragment

### Requirement: Save key documentation and setup

`nanobrowser_instructions()` SHALL label the Nanobrowser API key as the local proxy token
and SHALL include a line mentioning **Save key** and the 401 caused by omitting it. The
README SHALL include an "Interfaz web" section with `opencode-proxy ui`, and the Nanobrowser
table and 401 troubleshooting section SHALL mention **Save key**.

#### Scenario: Setup output
- **GIVEN** setup completes with a token
- **WHEN** the Nanobrowser instructions are printed
- **THEN** the output labels the local token and tells the user to press Save key

#### Scenario: README evidence
- **GIVEN** the repository README
- **WHEN** `grep -n "Save key\|opencode-proxy ui" README.md` runs
- **THEN** it returns at least three matching lines covering the web UI, the Nanobrowser table and 401 troubleshooting
