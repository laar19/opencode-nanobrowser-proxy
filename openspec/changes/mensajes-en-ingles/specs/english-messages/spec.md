## ADDED Requirements

### Requirement: English CLI messages

All user-visible CLI text (help, `setup`, `doctor`, `config`, `ui`, `run`,
`install-service`, `uninstall-service`, `nanobrowser_instructions`) SHALL be in English.
`--help` output SHALL contain none of the control words
(`configuración`, `clave`, `puerto`, `arrancar`, `comprobar`, `servicio`, `guardar`,
`guardado`, `no hay`, `error al`, `reinicia`, `token local`, `todo en orden`, `asistente`,
`ningún`, `también`) and no accented characters from `[áéíóúñ¿¡]`.

#### Scenario: Main help is English
- **GIVEN** `LC_ALL=C.UTF-8`
- **WHEN** `opencode-proxy --help` is run
- **THEN** its output contains no control word and no accented forbidden character

#### Scenario: Subcommand help is English
- **GIVEN** `LC_ALL=C.UTF-8`
- **WHEN** `--help` is requested for `setup`, `run`, `ui`, `install-service`, `uninstall-service`, `doctor` and `config`
- **THEN** each output contains no control word and no accented forbidden character

#### Scenario: Setup output is English
- **GIVEN** a temporary configuration and a mocked key check
- **WHEN** `opencode-proxy setup --yes --no-install-service` runs
- **THEN** the output contains `[ok] Configuration saved to` and `The key works (model`

#### Scenario: Doctor output is English
- **GIVEN** a configured proxy and a mocked running proxy
- **WHEN** `opencode-proxy doctor` runs
- **THEN** the output contains `Everything looks good.` and no control word

#### Scenario: Config output is English
- **GIVEN** a configuration file
- **WHEN** `opencode-proxy config` runs
- **THEN** the output starts with `File:` and contains no control word

#### Scenario: Nanobrowser instructions are English
- **GIVEN** a configured local token
- **WHEN** `nanobrowser_instructions()` is called
- **THEN** it contains `API Key`, `Save key`, `Test models` and `401`, and no control word

### Requirement: Yes/no compatibility

The interactive yes/no prompt SHALL accept English and Spanish answers after NFC
normalization and case folding: `y`, `yes`, `n`, `no`, `s`, `si`, `sí` (including NFD
`si` + combining acute). Empty input SHALL return the default. Invalid input SHALL ask
again.

#### Scenario: English answer
- **GIVEN** the prompt default is True
- **WHEN** the user answers `y` or `yes`
- **THEN** the prompt returns True

#### Scenario: Spanish answer
- **GIVEN** the prompt default is False
- **WHEN** the user answers `s`, `si` or `sí` in NFC or NFD
- **THEN** the prompt returns True

#### Scenario: No answer and empty input
- **GIVEN** the prompt default is True
- **WHEN** the user answers `n`, `no` or an empty string
- **THEN** the prompt returns False for `n`/`no` and True for empty input

#### Scenario: Invalid answer retries
- **GIVEN** the prompt default is True
- **WHEN** the user first answers `maybe` and then `y`
- **THEN** the prompt asks again and returns True

### Requirement: English web interface

`GET /ui` SHALL have `lang="en"`, SHALL contain no control word or accented character
from `[áéíóúñ¿¡]` in visible text, `<title>`, `placeholder` or `aria-*` attributes, and
SHALL keep the Nanobrowser labels `Save key`, `Test models` and `API Key`.

#### Scenario: Page language
- **GIVEN** a valid `GET /ui`
- **WHEN** the HTML is inspected
- **THEN** the `html` element has `lang="en"`

#### Scenario: English web states
- **GIVEN** the static page and its JavaScript
- **WHEN** the user loads, saves, tests the key or sees an error
- **THEN** the visible/JS messages use the English phrases `OpenCode Proxy — Configuration`,
  `Local token`, `Loading configuration...`, `Saved.`, `Testing the key...`,
  `Connected. The model {model} responded correctly.` and
  `Restart the proxy or service to apply the port/token.`

### Requirement: English API errors and logs

All `/api/config` and `/api/test-key` JSON `error` values and all log messages SHALL be in
English. JSON field names, HTTP status codes and the `{"ok", "error", "field"}` schema
SHALL NOT change. The guard messages `Host not allowed`, `Origin not allowed` and `Invalid
or missing proxy token` stay English.

#### Scenario: Config errors are English
- **GIVEN** invalid writes and bodies
- **WHEN** `/api/config` returns 403, 415 or 422
- **THEN** `error` is one of the English strings defined in design (for example
  `Origin not allowed for writes.`, `Content-Type must be application/json.`,
  `The port must be an integer between 1024 and 65535.`)

#### Scenario: Test-key errors are English
- **GIVEN** a missing key, an upstream 401, an upstream 502 and a timeout
- **WHEN** `/api/test-key` returns its result
- **THEN** the `error` values are exactly `No API key configured.`,
  `OpenCode Go rejected the key (HTTP 401). Check it at https://opencode.ai/console`,
  `OpenCode Go responded HTTP 502.` and `The request to OpenCode Go timed out.`

#### Scenario: Logs are English and secret-free
- **GIVEN** a 403 rejection and a `test-key` error
- **WHEN** logs are captured with `caplog`
- **THEN** the setup of the test contains no control word, no accented forbidden character
  and no API key or local token

### Requirement: English documentation and version

`README.md` and `README.es.md` SHALL contain the English key phrases from design and SHALL
NOT contain the old Spanish program outputs. `README.es.md` SHALL include the exact note:

`> Nota: desde la versión 1.3.0 los mensajes del programa y de la interfaz web están en inglés.`

The package version SHALL be `1.3.0` only in `opencode_nanobrowser_proxy/__init__.py`.

#### Scenario: README key phrases
- **GIVEN** both README files
- **WHEN** they are searched for the design key phrases
- **THEN** each contains `[ok] Configuration saved to`, `The key works (model`,
  `Everything looks good.`, `File:`, `OpenCode proxy 1.3.0 at` and the service phrases

#### Scenario: Spanish note
- **GIVEN** `README.es.md`
- **WHEN** its content is searched
- **THEN** it contains the exact Spanish note with version 1.3.0 and has no old Spanish
  output phrases (`No hay OPENCODE_API_KEY`, `Todo en orden`, `Archivo:`)

#### Scenario: Version
- **GIVEN** the package metadata and `__init__.py`
- **WHEN** the version is read
- **THEN** it is `1.3.0` and `pyproject.toml` still uses the dynamic version
