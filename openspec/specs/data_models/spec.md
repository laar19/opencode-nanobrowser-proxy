# Data Models Specification

## Purpose

Living specification of the configuration, session and health data structures used by the
proxy. The project has no database; these models are persisted in `config.env` or held in
memory.

## Requirements

### Requirement: Settings fields

`Settings` SHALL contain `api_key`, `proxy_token`, `host`, `port`, `chat_endpoint`,
`models_endpoint`, `default_model`, `log_level`, `allowed_origins`, `allowed_hosts` and
`config_path`. Defaults SHALL be `127.0.0.1`, `8080`,
`https://opencode.ai/inference/go/openai/v1/chat/completions`,
`https://opencode.ai/inference/go/v1/models`, `deepseek-v4.1-flash` and `INFO`.

#### Scenario: Default settings
- **GIVEN** no configuration files or environment variables
- **WHEN** `load_settings()` runs
- **THEN** host/port/model and both upstream endpoints use the documented defaults

#### Scenario: Port parsing
- **GIVEN** `PROXY_PORT` is not an integer
- **WHEN** `load_settings()` runs
- **THEN** it raises `ValueError` with the invalid value in the message

### Requirement: Configuration file keys

The persisted configuration SHALL use the ordered keys `OPENCODE_API_KEY`, `PROXY_TOKEN`,
`PROXY_HOST`, `PROXY_PORT`, `DEFAULT_MODEL`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`,
`OPENCODE_CHAT_ENDPOINT`, `OPENCODE_MODELS_ENDPOINT` and `LOG_LEVEL`. Unknown keys present
in an existing file SHALL be preserved.

#### Scenario: Merge on write
- **GIVEN** an existing `config.env` with `DEFAULT_MODEL` and `LOG_LEVEL`
- **WHEN** the CLI writes a new API key
- **THEN** the other keys remain in the file and the order follows the documented list

#### Scenario: Empty values omitted
- **GIVEN** a configuration value is the empty string
- **WHEN** the file is written
- **THEN** that key is omitted from the serialized file

### Requirement: Configuration file permissions

On POSIX systems the configuration file SHALL be created with mode `0600`. On Windows the
permission bits are not enforced by the OS and the value is informational.

#### Scenario: New file
- **GIVEN** a fresh configuration directory
- **WHEN** the configuration is written
- **THEN** the file mode is `0o600` on POSIX

### Requirement: Configuration precedence

The effective configuration SHALL be built by merging, in increasing priority:
`config.env`, `.env` in the current working directory, and exported environment variables.

#### Scenario: Environment override
- **GIVEN** `config.env` contains one API key and the environment another
- **WHEN** settings are loaded
- **THEN** the exported environment value is effective

### Requirement: API key masking

`mask_key` SHALL return `<not set>` for empty keys, `***` for keys of 10 characters or
fewer, and the first six plus `...` plus the last four for longer keys. The full key SHALL
never be returned by health or configuration display commands.

#### Scenario: Long key
- **GIVEN** a key longer than 10 characters
- **WHEN** `mask_key` is called
- **THEN** the result contains only six leading and four trailing characters plus `...`

### Requirement: Session manager state

`SessionManager` SHALL keep an in-memory map from conversation anchor to an entry with
`session_id`, `last_seen` and `count`. The default TTL SHALL be 3600 seconds. Cleanup SHALL
remove entries whose `last_seen` is older than the TTL when a new session is created.

#### Scenario: Repeat anchor
- **GIVEN** an existing anchor
- **WHEN** another request carries the same first user message
- **THEN** the manager returns the same session ID and increments `count`

#### Scenario: Different conversation
- **GIVEN** a different first user message
- **WHEN** a session is requested
- **THEN** a different deterministic ID is produced

### Requirement: Session ID derivation

An explicit `x-opencode-session` or `x-session-id` SHALL be honored, adding the `ses_`
prefix when missing. Without an explicit header, the manager SHALL use the first `user`
message (string or multimodal text parts) as the anchor and derive
`ses_<sha256(anchor)[:24]>`. If no anchor exists it SHALL use a random
`ses_<uuid4hex[:24]>`.

#### Scenario: Stable multi-turn task
- **GIVEN** a first user message and later assistant/tool messages
- **WHEN** multiple turns are sent
- **THEN** all turns of the same task receive the same session ID

#### Scenario: Explicit header
- **GIVEN** a client sends `x-opencode-session: custom`
- **WHEN** the session is resolved
- **THEN** the result is `ses_custom`

### Requirement: Health payload

The health payload SHALL include the service name, version, whether an API key is
configured, the masked key, whether the local token is required, both upstream endpoint
URLs and the default model.

#### Scenario: Configured proxy
- **GIVEN** an API key and token are configured
- **WHEN** `/health` is requested
- **THEN** `api_key_configured` and `proxy_token_required` are both true and the key is masked

### Requirement: Check result

`CheckResult` SHALL be a dataclass with `ok: bool` and `message: str`, used by `setup`,
`doctor` and API key checks.

#### Scenario: Invalid key
- **GIVEN** OpenCode Go returns 401 or 403
- **WHEN** the check completes
- **THEN** `ok` is false and the message tells the user to review the key in the console

### Requirement: No database

The project SHALL NOT define database tables, migrations or ORM models. Persistence is
limited to the configuration file; sessions and counters are process-local.

#### Scenario: Fresh process
- **GIVEN** a new process
- **WHEN** it starts
- **THEN** no database connection is opened and no session history is loaded
