# Security Specification

## Purpose

Living specification of the security boundaries that protect the OpenCode Go key and the
local proxy: loopback binding, Host/Origin validation, local token, credential handling and
secret-free logging.

## Requirements

### Requirement: Loopback by default

The proxy SHALL bind to `127.0.0.1` by default. A non-loopback bind SHALL be explicit and
SHALL emit a warning because the proxy forwards upstream credentials.

#### Scenario: Default run
- **GIVEN** no host override
- **WHEN** the proxy starts
- **THEN** uvicorn listens only on loopback

#### Scenario: Non-loopback warning
- **GIVEN** `PROXY_HOST=0.0.0.0`
- **WHEN** `run` starts
- **THEN** a warning states that the API key is exposed to the network

### Requirement: Host allowlist

`LocalOnlyGuard` SHALL reject any request whose `Host` header is not loopback
(`127.0.0.1`, `localhost`, `::1`) or an explicitly allowed host. This protects against DNS
rebinding.

#### Scenario: DNS rebinding attempt
- **GIVEN** a request with `Host: attacker.example.com`
- **WHEN** it reaches any route, including `/health`
- **THEN** the response is 403 and the request is not forwarded

### Requirement: Origin allowlist

Requests carrying an `Origin` SHALL be accepted only for browser extension origins
(`chrome-extension://[a-p]{32}`, `moz-extension://<uuid>`,
`safari-web-extension://...`), localhost/loopback origins, or an entry in
`ALLOWED_ORIGINS`. Other web origins SHALL be rejected with 403.

#### Scenario: Malicious web page
- **GIVEN** `Origin: https://evil.example.com`
- **WHEN** it sends a simple request with a `text/plain` body
- **THEN** the guard rejects it before the route handler or any upstream call

#### Scenario: Nanobrowser extension
- **GIVEN** a valid 32-character Chrome extension origin
- **WHEN** it calls a proxy route
- **THEN** the origin is accepted by the guard and the CORS layer

#### Scenario: Extra local origin
- **GIVEN** `ALLOWED_ORIGINS` contains an exact origin
- **WHEN** a request carries that origin
- **THEN** it is accepted in addition to the defaults

### Requirement: Local token

When `PROXY_TOKEN` is configured, every route except `/`, `/health` and CORS `OPTIONS`
SHALL require `Authorization: Bearer` with either the exact local token or a client
`oc_sk_` key. Missing or incorrect credentials SHALL return 401.

#### Scenario: Missing token
- **GIVEN** a token is configured
- **WHEN** a chat request has no Authorization header
- **THEN** the proxy returns 401 and does not call upstream

#### Scenario: Public health
- **GIVEN** a token is configured
- **WHEN** `/health` is requested without Authorization
- **THEN** the health check still succeeds

#### Scenario: Preflight
- **GIVEN** a token is configured
- **WHEN** the browser sends an OPTIONS preflight
- **THEN** the token requirement is skipped and CORS can answer

### Requirement: API key forwarding

Only a client Bearer value starting with `oc_sk_` SHALL be forwarded upstream. Any other
value (`local`, the local `ocnb_` token, an arbitrary string) SHALL be replaced by the
configured `OPENCODE_API_KEY`.

#### Scenario: Nanobrowser placeholder key
- **GIVEN** the client sends `Authorization: Bearer local`
- **WHEN** the chat request is forwarded
- **THEN** upstream receives the configured `oc_sk_` key instead

#### Scenario: Client-owned OpenCode key
- **GIVEN** the client sends a real `oc_sk_` key
- **WHEN** the request is forwarded
- **THEN** that client key is used upstream

### Requirement: Secret-free logs and health

The full API key and the full local token SHALL NOT appear in logs, health responses or
CLI `config` output. Health and `config` SHALL use masking; request logs SHALL log only
metadata such as the session prefix and stream flag.

#### Scenario: Health masking
- **GIVEN** a configured key
- **WHEN** `/health` is returned
- **THEN** the response contains a masked key and no full credential

#### Scenario: Log inspection
- **GIVEN** normal chat, models, setup and doctor activity
- **WHEN** logs are inspected
- **THEN** no full API key or local token is present

### Requirement: Configuration file protection

The user configuration file SHALL be written with mode `0600` on POSIX and SHALL live
outside the repository by default. `.env` files SHALL be ignored by Git.

#### Scenario: File permissions
- **GIVEN** a new configuration file
- **WHEN** it is written on POSIX
- **THEN** only the owner can read or write it

#### Scenario: Repository hygiene
- **GIVEN** a developer creates a local `.env`
- **WHEN** `git status` runs
- **THEN** the file is ignored by the repository rules

### Requirement: Upstream identity headers

Every request to OpenCode Go SHALL include `x-opencode-session: ses_...` and
`User-Agent: opencode-agent/1.0`. Missing headers cause upstream 400 `MissingSessionID` or
Cloudflare 1010.

#### Scenario: Chat forwarding
- **GIVEN** a valid chat request
- **WHEN** it reaches OpenCode Go
- **THEN** both required headers are present

### Requirement: Server-side rejection, not CORS-only

CORS SHALL NOT be the only protection. Requests that bypass preflight (for example
`text/plain` simple requests) SHALL still be rejected by the server-side guard.

#### Scenario: No-preflight attack
- **GIVEN** a foreign web origin and a simple request
- **WHEN** the browser does not send a preflight
- **THEN** `LocalOnlyGuard` returns 403 before any upstream call

### Requirement: Local-only UI boundary (phase 2)

The phase 2 configuration UI SHALL keep `/ui` public but SHALL require the local token for
`/api/...`, SHALL accept only JSON writes, and SHALL require the exact own-proxy Origin for
writes. The OpenCode key SHALL never be returned unmasked. This requirement is added by the
`interfaz-web-config` change; the baseline implementation does not expose `/ui` yet.

#### Scenario: Configuration read
- **GIVEN** a token is enabled
- **WHEN** `/api/config` is requested without it
- **THEN** the response is 401 and no key material is returned

#### Scenario: Cross-origin write
- **GIVEN** a valid token but an extension or foreign web Origin
- **WHEN** a configuration write is attempted
- **THEN** the response is 403 and the file is unchanged
