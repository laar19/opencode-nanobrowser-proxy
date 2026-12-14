# API Specification

## Purpose

Living specification of the HTTP endpoints exposed by the proxy, their payloads, status
codes and forwarding rules to OpenCode Go.

## Requirements

### Requirement: Health and root endpoint

`GET /` and `GET /health` SHALL be public and SHALL return a JSON health payload containing
`status`, `service`, `version`, `api_key_configured`, `api_key_masked`,
`proxy_token_required`, `endpoints` (`chat`, `models`) and `default_model`.

#### Scenario: Health without token
- **GIVEN** `PROXY_TOKEN` is configured
- **WHEN** a client requests `/health` without Authorization
- **THEN** the response is 200 and the payload reports `proxy_token_required: true`

#### Scenario: No raw key
- **GIVEN** an API key is configured
- **WHEN** `/health` is returned
- **THEN** the full key does not appear in the JSON; only the masked form does

### Requirement: Models listing forwarding

`GET /v1/models` and `GET /models` SHALL forward to the configured models endpoint using
`Authorization`, `User-Agent: opencode-agent/1.0` and `x-opencode-session`. If the client
does not send a session header, the proxy SHALL use `ses_discovery`.

#### Scenario: Successful listing
- **GIVEN** a valid API key and an upstream 200 response
- **WHEN** the client requests `/v1/models`
- **THEN** the proxy returns the upstream status and JSON body

#### Scenario: Upstream connection error
- **GIVEN** the models endpoint is unreachable
- **WHEN** the client requests `/models`
- **THEN** the proxy returns 502 with a `proxy_error` JSON payload

### Requirement: Single-model stub

`GET /v1/models/{model_id:path}` and `GET /models/{model_id:path}` SHALL return a static
model object with `id`, `object: "model"`, a fixed `created` timestamp and
`owned_by: "opencode"` without contacting upstream.

#### Scenario: Nanobrowser test button
- **GIVEN** any model identifier
- **WHEN** the client requests its model path
- **THEN** the response is 200 and the JSON `id` equals the requested identifier

### Requirement: Non-streaming chat completions

`POST /v1/chat/completions` and `POST /chat/completions` SHALL parse a JSON object, derive
a session ID, and forward the body to the configured chat endpoint with `Authorization`,
`x-opencode-session`, `User-Agent: opencode-agent/1.0`, `Content-Type: application/json`
and `Accept: application/json`. The upstream status and body SHALL be returned, with the
session ID in the `x-opencode-session` response header.

#### Scenario: Successful completion
- **GIVEN** a valid request with `stream: false`
- **WHEN** upstream returns 200
- **THEN** the proxy returns 200 with the upstream JSON and the session header

#### Scenario: Upstream error status
- **GIVEN** upstream returns a non-200 status
- **WHEN** the proxy forwards the request
- **THEN** the proxy returns that status and body unchanged

#### Scenario: Connection failure
- **GIVEN** the chat endpoint is unreachable
- **WHEN** the client posts a completion
- **THEN** the proxy returns 502 with a `proxy_error` JSON payload

### Requirement: Streaming chat completions

When the JSON body has `stream: true`, the proxy SHALL use an httpx streaming send. A
non-200 upstream response SHALL be returned with its status and error body. A 200 response
SHALL be returned as `text/event-stream`, with `Cache-Control: no-cache`,
`Connection: keep-alive` and `x-opencode-session`; the upstream response SHALL be closed
when streaming ends or the generator is cancelled.

#### Scenario: SSE pass-through
- **GIVEN** a streaming request and an upstream 200 SSE response
- **WHEN** the client reads the response
- **THEN** the proxy relays the SSE chunks without buffering the full completion

#### Scenario: Streaming upstream error
- **GIVEN** a streaming request and an upstream 4xx/5xx response
- **WHEN** the proxy receives the status
- **THEN** it returns that status and body, closes the upstream response and does not start an SSE stream

### Requirement: Session header behavior

Every forwarded chat and models request SHALL include `x-opencode-session` beginning with
`ses_`. An explicit client `x-opencode-session` or `x-session-id` SHALL be honored after
normalizing a `ses_` prefix. Otherwise the session SHALL be derived from the conversation
anchor.

#### Scenario: Client-provided session
- **GIVEN** a request with `x-opencode-session: ses_custom`
- **WHEN** the proxy forwards it
- **THEN** upstream receives `x-opencode-session: ses_custom`

#### Scenario: Models discovery session
- **GIVEN** a models request without a session header
- **WHEN** the proxy forwards it
- **THEN** upstream receives `x-opencode-session: ses_discovery`

### Requirement: Duplicate route forms

Every public API route SHALL be registered both with and without the `/v1` prefix. Both
forms SHALL have identical behavior.

#### Scenario: Prefix equivalence
- **GIVEN** a request to `/models` and the same request to `/v1/models`
- **WHEN** both are valid
- **THEN** both reach the same handler and produce equivalent responses

### Requirement: Guard error envelope

Requests rejected by `LocalOnlyGuard` SHALL receive a JSON body shaped as
`{"error": {"message": "...", "type": "proxy_forbidden"}}`. Missing or invalid proxy token
SHALL be 401; disallowed Host or Origin SHALL be 403.

#### Scenario: Token rejection
- **GIVEN** `PROXY_TOKEN` is configured and the request has no valid token
- **WHEN** it targets a non-public route
- **THEN** the response is 401 with the guard envelope

#### Scenario: Origin rejection
- **GIVEN** a request with a web origin that is not localhost or an allowed extension
- **WHEN** it targets any route
- **THEN** the response is 403 and upstream is not called

### Requirement: CORS policy

The app SHALL expose CORS for browser extension origins and localhost origins, allow
`GET`, `POST` and `OPTIONS`, allow all request headers, disable credentials and expose
`x-opencode-session`. CORS SHALL complement, not replace, the server-side guard.

#### Scenario: Extension preflight
- **GIVEN** a Chrome extension origin
- **WHEN** the browser sends an OPTIONS preflight for a chat request
- **THEN** the response is 200 and `access-control-allow-origin` echoes the extension origin

#### Scenario: Simple request bypass attempt
- **GIVEN** a non-allowed web origin and a `text/plain` body
- **WHEN** the request is sent without preflight
- **THEN** the guard rejects it with 403 before the route handler runs
