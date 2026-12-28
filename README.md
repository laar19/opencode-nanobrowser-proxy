**English** · [Español](https://github.com/laar19/opencode-nanobrowser-proxy/blob/main/README.es.md)

# OpenCode Go Compatibility Proxy for Nanobrowser

A lightweight, robust and cross-platform local proxy (Windows, Linux and macOS), installable with `pipx`, designed to connect the **[Nanobrowser](https://github.com/nanobrowser/nanobrowser)** browser extension to your **[OpenCode Go](https://opencode.ai/docs/go/)** subscription, allowing you to use models such as `deepseek-v4.1-flash` for autonomous web browsing tasks.

---

## 1. Context: Why was this solution necessary?

When trying to connect Nanobrowser directly to OpenCode Go as a generic OpenAI provider, three architectural problems prevent direct operation:

### A. Mandatory `x-opencode-session` requirement (Error 400)
OpenCode Go is optimized for agent workflows and context cache reuse (*prompt caching*). It therefore requires every request to include the HTTP header:
```http
x-opencode-session: ses_<session_identifier>
```
If this header is not sent, OpenCode Go rejects the request immediately before processing the model or the tools:
```json
HTTP 400 Bad Request
{
  "type": "error",
  "error": {
    "type": "MissingSessionID",
    "message": "Request is missing x-opencode-session and cannot be routed efficiently. Please see https://opencode.ai/docs/go/#where-can-i-use-it"
  }
}
```
**Limitation in Nanobrowser:** Nanobrowser's OpenAI-compatible provider configuration UI only allows entering `Server address (Base URL)`, `API Key` and `Model Name`. It has no fields for configuring custom HTTP headers.

### B. Split routes (*Endpoint Path Mismatch* and Error 404)
The OpenAI SDK used by Nanobrowser (`@ai-sdk/openai`) assumes that all routes hang from a common prefix:
* Chat Completions: `${baseURL}/chat/completions`
* Model listing: `${baseURL}/models`
* Model metadata: `${baseURL}/models/${modelId}`

However, in OpenCode Go the documented official endpoints are decoupled:
* **Chat Completions:** `https://opencode.ai/inference/go/openai/v1/chat/completions`
* **Model listing:** `https://opencode.ai/inference/go/v1/models`

A standard client pointing to a single base URL will end up concatenating invalid paths and receiving `404 Not Found` errors.

### C. WAF / User-Agent blocking (Cloudflare 1010)
Cloudflare and OpenCode block generic User-Agents or default HTTP-library User-Agents (code 1010). A User-Agent that properly identifies the agent is required (for example, `opencode-agent/1.0`).

---

## 2. How does the proxy solve this?

This proxy acts as a transparent compatibility bridge:
1. **Endpoint unification:** It exposes a single compatible base URL (`http://127.0.0.1:8080/v1`) and routes:
   * `GET /v1/models` and `GET /v1/models/{model_id}` → `https://opencode.ai/inference/go/v1/models`
   * `POST /v1/chat/completions` → `https://opencode.ai/inference/go/openai/v1/chat/completions`
2. **Deterministic session management:** It analyzes the root message of the user's task and derives a stable session ID (`ses_<sha256>`). This way, a complex 20-step browsing task keeps the same session in OpenCode Go, optimizing cost and token cache.
3. **Full Streaming (SSE) and Tool Calling support:** It passes Nanobrowser's structured tool calls (`report_status`, clicks, forms) through intact and relays Server-Sent Events (`text/event-stream`) with low latency.
4. **Security:** It listens only on `127.0.0.1`, only accepts requests from browser extensions or localhost (optionally with a local token) and does not leak credentials in logs or responses. See section 5.

---

## 3. Quick installation (recommended)

Requirements: Python 3.9+ and [pipx](https://pipx.pypa.io/) (or `uv`). `pipx` installs the proxy in its own isolated environment and makes the `opencode-proxy` command available in your terminal.

```bash
# 1. Install from PyPI:
pipx install opencode-nanobrowser-proxy
# or with uv:
uv tool install opencode-nanobrowser-proxy

# Alternative (latest version from GitHub):
pipx install git+https://github.com/laar19/opencode-nanobrowser-proxy.git
# or with uv:
uv tool install git+https://github.com/laar19/opencode-nanobrowser-proxy.git

# 2. Guided setup: asks for your API key (hidden), tests it against OpenCode Go,
#    chooses the port, generates a local token and offers to install automatic startup.
opencode-proxy setup

# 3. If you did not install automatic startup, start it manually:
opencode-proxy run
```

When finished, `setup` shows exactly what to paste into Nanobrowser.

### Available commands

| Command | What it does |
| :--- | :--- |
| `opencode-proxy setup` | Guided setup: API key, connection test, port, local token and automatic startup. |
| `opencode-proxy run` | Starts the proxy in the foreground (`--port`, `--host`, `--log-level`, `--log-file`). |
| `opencode-proxy install-service` | Automatic startup at login: user systemd (Linux), LaunchAgent (macOS) or Startup folder (Windows). Starts it immediately. |
| `opencode-proxy uninstall-service` | Removes automatic startup and stops the proxy. |
| `opencode-proxy restart` | Restarts the installed service, for example to apply a new port or local token. |
| `opencode-proxy doctor` | Checks the configuration, that the key works with OpenCode Go and that the proxy is listening on the port. `--offline` skips the key test. |
| `opencode-proxy config` | Shows the current configuration with the key masked (`--show-token` to see the local token). |
| `opencode-proxy ui` | Opens the local web configuration interface (`--no-browser` only prints the URL). |

`python -m opencode_nanobrowser_proxy <command>` also works.

### Example output (English UI)

Since version 1.3.0, all program messages and the web interface are in English:

```text
$ opencode-proxy setup
[ok] Configuration saved to ~/.config/opencode-nanobrowser-proxy/config.env
The key works (model deepseek-v4.1-flash).

$ opencode-proxy config
File: ~/.config/opencode-nanobrowser-proxy/config.env

$ opencode-proxy doctor
Everything looks good.

$ opencode-proxy run
OpenCode proxy 1.4.0 at http://127.0.0.1:8080/v1 (local token: yes)

$ opencode-proxy install-service
systemd user service installed at ~/.config/systemd/user/opencode-proxy.service and started.

$ opencode-proxy restart
Proxy service restarted. Check it with: opencode-proxy doctor

$ opencode-proxy uninstall-service
systemd service removed.
```

Web interface states: `Loading configuration...`, `Saved.`, `Testing the key...`, `Connected. The model deepseek-v4.1-flash responded correctly.`, `Restart the proxy or service to apply the port/token.`

### Where the configuration is stored

`setup` saves the key in a `config.env` file with `600` permissions inside your user folder:

* Linux: `~/.config/opencode-nanobrowser-proxy/config.env`
* macOS: `~/Library/Application Support/opencode-nanobrowser-proxy/config.env`
* Windows: `%APPDATA%\opencode-nanobrowser-proxy\config.env`

Priority: environment variables > `.env` in the current directory > `config.env` > default values. This keeps old installations using `.env` and Docker working.

### Web interface

You can configure the OpenCode Go key, the local token and the port from the browser without editing files:

```bash
opencode-proxy ui
```

The command opens `http://127.0.0.1:8080/ui#token=<local token>`. The token travels in the URL fragment, which the browser does not send to the server; the page stores it in `sessionStorage` and removes the fragment. If you open `/ui` without a token, you can paste it manually.

- The `/ui` page is static and contains neither the key nor the token.
- The `/api/config` and `/api/test-key` APIs require the local token when enabled, accept JSON only and only allow writes from the proxy's own origin.
- The OpenCode Go key is never returned in full: only `oc_sk_***` and the last 4 characters.
- Changing the port or enabling/disabling the token **does not restart anything by itself**: the interface warns that you must restart the proxy or the service to apply it.
- The saved value is not applied if `OPENCODE_API_KEY`, `PROXY_PORT` or `PROXY_TOKEN` come from environment variables or the current directory's `.env`; the interface reports this with `overridden_by_env`.

> The local token is what you paste into Nanobrowser as **API Key**, not your OpenCode Go key.

---

## 4. Nanobrowser configuration

1. Open the **Nanobrowser** panel in your browser (Brave, Chrome or Edge).
2. Go to **Settings > Models / Providers**.
3. Add a new provider with the following data:

| Parameter | Exact value |
| :--- | :--- |
| **Provider Type** | `Custom (OpenAI-compatible)` |
| **Provider Name** | `OpenCode Go Proxy` |
| **Server address (Base URL)** | `http://127.0.0.1:8080/v1` |
| **API Key** | Your **local token** (`ocnb_...`) if you enabled it in `setup`; otherwise any text, e.g. `local`. After pasting it, press **Save key**. |
| **Model Name** | `deepseek-v4.1-flash` |

4. Press **Add**, save the token with **Save key** and then **Test models**. It will appear in **green**: `"Connected. The model called the test tool"`. If you do not press **Save key**, Nanobrowser will send requests without `Authorization` and you will see `401`.
5. In the agents section, assign `deepseek-v4.1-flash` to both **Planner** and **Navigator**.

> Your real OpenCode key is never written into Nanobrowser: the proxy adds it when forwarding. If you put an `oc_sk_...` key into Nanobrowser, the proxy will use it as is.

---

## 5. Security

The proxy adds your API key to everything it forwards, so it is protected so that only Nanobrowser (and programs on your machine) can use it:

* **Loopback only:** it listens on `127.0.0.1` and rejects requests whose `Host` header is not `127.0.0.1`, `localhost` or `::1` (*DNS rebinding* protection).
* **Restricted origins:** it rejects with `403` any request coming from a web page (`Origin: https://...`). Only browser extensions (`chrome-extension://`, `moz-extension://`) and `localhost` pages are accepted. Previously the proxy accepted any origin (`*`), so any website you visited could use your OpenCode key in the background.
* **Local token (optional, recommended):** with `PROXY_TOKEN` configured, routes that use the key require `Authorization: Bearer <token>`. This also blocks other extensions or local programs. `/health` remains public because it does not use the key.
* The key never appears in full in logs or in `/health`.

If you need to allow another specific web origin, add it to `ALLOWED_ORIGINS` (comma-separated) in `config.env`.

---

## 6. Other ways to run it

### A. From the source code (development)
```bash
git clone https://github.com/laar19/opencode-nanobrowser-proxy.git
cd opencode-nanobrowser-proxy
uv run opencode-proxy setup
uv run opencode-proxy run
```

### B. Docker / Docker Compose
Docker reads the configuration from a `.env` file in the repository folder:
```bash
cp .env.example .env   # and set your OPENCODE_API_KEY (and PROXY_TOKEN if you want)
docker compose up -d
docker compose logs -f
docker compose down
```
The port is only published on `127.0.0.1:8080` of the host.

### C. Managing the installed service

To restart it on any system: `opencode-proxy restart`.

* **Linux (systemd):** `systemctl --user status|restart|stop opencode-proxy` and logs with `journalctl --user -u opencode-proxy -f`. To start it without logging into a graphical session: `loginctl enable-linger $USER`.
* **macOS (launchd):** logs in `~/Library/Application Support/opencode-nanobrowser-proxy/proxy.log`.
* **Windows:** it runs hidden at login; logs in `%APPDATA%\opencode-nanobrowser-proxy\proxy.log`. To stop it and remove it: `opencode-proxy uninstall-service`.

### D. Migrating from the old scripts (`.bat`, `.vbs`, `.sh`)
The scripts `install_windows_autostart.bat`, `start_windows*.bat/.vbs`, `stop_windows.bat`, `start_linux.sh` and `install_linux_service.sh` have been replaced by the commands above. After installing with `pipx`:
```bash
opencode-proxy setup          # you can reuse your key from the old .env
opencode-proxy install-service
```
On Windows, `install-service` automatically removes the old registry entry (`OpenCodeProxy`) and the `opencode_proxy_startup.vbs` from the Startup folder. On Linux, it replaces the previous `opencode-proxy.service` unit. If the old proxy is still running and occupies the port, restart the session or stop that process.

---

## 7. Automated tests

```bash
uv run --extra test pytest
```
The tests simulate OpenCode Go (they do not need network or an API key).

---

## 8. Troubleshooting

Always start with:
```bash
opencode-proxy doctor
```
It will tell you whether the key is missing, whether OpenCode Go rejects it, whether the proxy is not running or whether another program occupies the port, and it will remind you of the values for Nanobrowser.

### Error: `Failed to fetch` / `Retry` in Nanobrowser
The extension cannot talk to `http://127.0.0.1:8080/v1`: the proxy is not running. Start it with `opencode-proxy run` (or `opencode-proxy install-service` so it starts automatically) and press **Retry**.

### Error `401 Invalid or missing proxy token`
You have the local token enabled and Nanobrowser is not sending it. Put the token (`opencode-proxy config --show-token`) in the provider's **API Key** field and press **Save key**; without that step the key is not saved and requests go out without `Authorization`.

### Error `403 Origin not allowed`
The request comes from a web page, not from the extension. If it is a legitimate use by you, add that origin to `ALLOWED_ORIGINS`.

---

## 9. Upstream Community Contribution (Nanobrowser)

We opened the official **Issue [#367](https://github.com/nanobrowser/nanobrowser/issues/367)** in the official Nanobrowser repository exposing the current limitation of the `openai-compatible` provider (lack of support for arbitrary HTTP headers such as `x-opencode-session`), proposing the exact changes in `src/llm/providers.ts` (`ModelSpec.headers` and passing headers to `@ai-sdk/openai`) and offering this proxy as an immediate functional solution for the community.

---

## 10. License

This project is distributed under the terms of the **GNU Affero General Public License v3.0 (AGPL-3.0)**. See the [LICENSE](https://github.com/laar19/opencode-nanobrowser-proxy/blob/main/LICENSE) file for more information.
