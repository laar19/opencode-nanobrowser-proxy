[English](https://github.com/laar19/opencode-nanobrowser-proxy/blob/main/README.md) · **Español**

# OpenCode Go Compatibility Proxy for Nanobrowser

Un proxy local ligero, robusto y multiplataforma (Windows, Linux y macOS), instalable con `pipx`, diseñado para conectar la extensión de navegación **[Nanobrowser](https://github.com/nanobrowser/nanobrowser)** con tu suscripción de **[OpenCode Go](https://opencode.ai/docs/go/)**, permitiendo utilizar modelos como `deepseek-v4.1-flash` para tareas de navegación autónoma web.

> Nota: desde la versión 1.3.0 los mensajes del programa y de la interfaz web están en inglés.

---

## 1. Contexto: ¿Por qué fue necesario desarrollar esta solución?

Al intentar conectar Nanobrowser directamente a OpenCode Go como un proveedor OpenAI genérico, surgen tres problemas arquitectónicos que impiden el funcionamiento directo:

### A. Requisito obligatorio de `x-opencode-session` (Error 400)
OpenCode Go está optimizado para flujos de agentes y reutilización de caché de contexto (*prompt caching*). Por ello, exige obligatoriamente que cada petición incluya la cabecera HTTP:
```http
x-opencode-session: ses_<identificador_de_sesion>
```
Si esta cabecera no se envía, OpenCode Go rechaza la solicitud de inmediato antes de procesar el modelo o las herramientas:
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
**Limitación en Nanobrowser:** La interfaz de configuración de proveedores OpenAI compatibles de Nanobrowser únicamente permite ingresar `Server address (Base URL)`, `API Key` y `Model Name`. No dispone de campos para configurar cabeceras HTTP personalizadas.

### B. Rutas divididas (*Endpoint Path Mismatch* y Error 404)
El SDK de OpenAI utilizado por Nanobrowser (`@ai-sdk/openai`) asume que todas las rutas cuelgan de un prefijo común:
* Chat Completions: `${baseURL}/chat/completions`
* Listado de modelos: `${baseURL}/models`
* Metadatos del modelo: `${baseURL}/models/${modelId}`

Sin embargo, en OpenCode Go los endpoints oficiales documentados están desacoplados:
* **Chat Completions:** `https://opencode.ai/inference/go/openai/v1/chat/completions`
* **Listado de Modelos:** `https://opencode.ai/inference/go/v1/models`

Un cliente estándar que apunte a una sola URL base terminará concatenando rutas inválidas y recibiendo errores `404 Not Found`.

### C. Bloqueo de WAF / User-Agent (Error Cloudflare 1010)
Cloudflare y OpenCode bloquean User-Agents genéricos o de librerías HTTP por defecto (código 1010). Se requiere un User-Agent que identifique adecuadamente al agente (por ejemplo, `opencode-agent/1.0`).

---

## 2. ¿Cómo soluciona esto el Proxy?

Este proxy actúa como un puente de compatibilidad transparente:
1. **Unificación de Endpoints:** Expone una única URL base compatible (`http://127.0.0.1:8080/v1`) y enruta:
   * `GET /v1/models` y `GET /v1/models/{model_id}` &rarr; `https://opencode.ai/inference/go/v1/models`
   * `POST /v1/chat/completions` &rarr; `https://opencode.ai/inference/go/openai/v1/chat/completions`
2. **Gestión Determinista de Sesiones:** Analiza el mensaje raíz de la tarea del usuario y deriva un ID de sesión estable (`ses_<sha256>`). Así, una tarea compleja de navegación de 20 pasos mantiene la misma sesión en OpenCode Go, optimizando el costo y la caché de tokens.
3. **Soporte Completo de Streaming (SSE) y Tool Calling:** Pasa íntegras las llamadas a herramientas estructuradas de Nanobrowser (`report_status`, clics, formularios) y retransmite eventos Server-Sent Events (`text/event-stream`) con baja latencia.
4. **Seguridad:** Escucha únicamente en `127.0.0.1`, solo acepta peticiones de extensiones de navegador o de localhost (opcionalmente con token local) y no filtra credenciales en logs ni respuestas. Ver la sección 5.

---

## 3. Instalación rápida (recomendada)

Requisitos: Python 3.9+ y [pipx](https://pipx.pypa.io/) (o `uv`). `pipx` instala el proxy en su propio entorno aislado y deja el comando `opencode-proxy` disponible en tu terminal.

```bash
# 1. Instalar desde PyPI:
pipx install opencode-nanobrowser-proxy
# o con uv:
uv tool install opencode-nanobrowser-proxy

# Alternativa (última versión desde GitHub):
pipx install git+https://github.com/laar19/opencode-nanobrowser-proxy.git
# o con uv:
uv tool install git+https://github.com/laar19/opencode-nanobrowser-proxy.git

# 2. Asistente guiado: pide tu API key (oculta), la prueba contra OpenCode Go,
#    elige el puerto, genera un token local y ofrece instalar el arranque automático.
opencode-proxy setup

# 3. Si no instalaste el arranque automático, arráncalo a mano:
opencode-proxy run
```

Al terminar, `setup` te muestra exactamente qué pegar en Nanobrowser.

### Comandos disponibles

| Comando | Qué hace |
| :--- | :--- |
| `opencode-proxy setup` | Asistente guiado: API key, prueba de conexión, puerto, token local y autoarranque. |
| `opencode-proxy run` | Arranca el proxy en primer plano (`--port`, `--host`, `--log-level`, `--log-file`). |
| `opencode-proxy install-service` | Arranque automático al iniciar sesión: systemd de usuario (Linux), LaunchAgent (macOS) o carpeta de Inicio (Windows). Lo arranca al momento. |
| `opencode-proxy uninstall-service` | Quita el arranque automático y detiene el proxy. |
| `opencode-proxy restart` | Reinicia el servicio instalado, por ejemplo para aplicar un puerto o token local nuevos. |
| `opencode-proxy doctor` | Comprueba la configuración, que la clave funcione con OpenCode Go y que el proxy esté escuchando en el puerto. `--offline` omite la prueba de la clave. |
| `opencode-proxy config` | Muestra la configuración actual con la clave enmascarada (`--show-token` para ver el token local). |
| `opencode-proxy ui` | Abre la interfaz web local de configuración (`--no-browser` solo imprime la URL). |

También funciona `python -m opencode_nanobrowser_proxy <comando>`.

### Salida de ejemplo (interfaz en inglés)

Desde la versión 1.3.0, todos los mensajes del programa y de la interfaz web están en inglés:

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

Estados de la interfaz web: `Loading configuration...`, `Saved.`, `Testing the key...`, `Connected. The model deepseek-v4.1-flash responded correctly.`, `Restart the proxy or service to apply the port/token.`

### Dónde se guarda la configuración

`setup` guarda la clave en un archivo `config.env` con permisos `600` dentro de tu carpeta de usuario:

* Linux: `~/.config/opencode-nanobrowser-proxy/config.env`
* macOS: `~/Library/Application Support/opencode-nanobrowser-proxy/config.env`
* Windows: `%APPDATA%\opencode-nanobrowser-proxy\config.env`

Prioridad: variables de entorno > `.env` del directorio actual > `config.env` > valores por defecto. Así siguen funcionando las instalaciones antiguas con `.env` y Docker.

### Interfaz web

Puedes configurar la clave de OpenCode Go, el token local y el puerto desde el navegador sin editar archivos:

```bash
opencode-proxy ui
```

El comando abre `http://127.0.0.1:8080/ui#token=<token local>`. El token viaja en el fragmento de la URL, que el navegador no envía al servidor; la página lo guarda en `sessionStorage` y borra el fragmento. Si abres `/ui` sin token, puedes pegarlo a mano.

- La página `/ui` es estática y no contiene la clave ni el token.
- La API `/api/config` y `/api/test-key` exige el token local cuando está activado, acepta solo JSON y solo permite escrituras desde el propio origen del proxy.
- La clave de OpenCode Go nunca se devuelve completa: solo `oc_sk_***` y los últimos 4 caracteres.
- Cambiar el puerto o activar/desactivar el token **no reinicia nada solo**: la interfaz avisa de que debes reiniciar el proxy o el servicio para aplicar.
- El valor guardado no se aplica si `OPENCODE_API_KEY`, `PROXY_PORT` o `PROXY_TOKEN` vienen de variables de entorno o del `.env` del directorio actual; la interfaz lo indica con `overridden_by_env`.

> El token local es el que se pega en Nanobrowser como **API Key**, no tu clave de OpenCode Go.

---

## 4. Configuración en Nanobrowser

1. Abre el panel de **Nanobrowser** en tu navegador (Brave, Chrome o Edge).
2. Ve a **Settings > Models / Providers**.
3. Añade un nuevo proveedor con los siguientes datos:

| Parámetro | Valor exacto |
| :--- | :--- |
| **Provider Type** | `Custom (OpenAI-compatible)` |
| **Provider Name** | `OpenCode Go Proxy` |
| **Server address (Base URL)** | `http://127.0.0.1:8080/v1` |
| **API Key** | Tu **token local** (`ocnb_...`) si lo activaste en `setup`; si no, cualquier texto, p. ej. `local`. Después de pegarlo, pulsa **Save key**. |
| **Model Name** | `deepseek-v4.1-flash` |

4. Pulsa **Add**, guarda el token con **Save key** y luego **Test models**. Aparecerá en **verde**: `"Connected. The model called the test tool"`. Si no pulsas **Save key**, Nanobrowser enviará las peticiones sin `Authorization` y verás `401`.
5. En la sección de agentes, asigna `deepseek-v4.1-flash` tanto a **Planner** como a **Navigator**.

> Tu clave real de OpenCode nunca se escribe en Nanobrowser: el proxy la añade al reenviar. Si en Nanobrowser pones una clave `oc_sk_...`, el proxy la usará tal cual.

---

## 5. Seguridad

El proxy añade tu API key a todo lo que reenvía, así que se protege para que solo Nanobrowser (y programas de tu máquina) puedan usarlo:

* **Solo loopback:** escucha en `127.0.0.1` y rechaza peticiones cuya cabecera `Host` no sea `127.0.0.1`, `localhost` o `::1` (protección contra *DNS rebinding*).
* **Orígenes restringidos:** rechaza con `403` cualquier petición que venga de una página web (`Origin: https://...`). Solo se aceptan extensiones de navegador (`chrome-extension://`, `moz-extension://`) y páginas de `localhost`. Antes el proxy aceptaba cualquier origen (`*`), por lo que cualquier web que visitaras podía usar tu clave de OpenCode en segundo plano.
* **Token local (opcional, recomendado):** con `PROXY_TOKEN` configurado, las rutas que usan la clave exigen `Authorization: Bearer <token>`. Esto bloquea también a otras extensiones o programas locales. `/health` sigue siendo público porque no usa la clave.
* La clave nunca aparece completa en logs ni en `/health`.

Si necesitas permitir otro origen web concreto, añádelo a `ALLOWED_ORIGINS` (separados por comas) en `config.env`.

---

## 6. Otras formas de ejecutarlo

### A. Desde el código fuente (desarrollo)
```bash
git clone https://github.com/laar19/opencode-nanobrowser-proxy.git
cd opencode-nanobrowser-proxy
uv run opencode-proxy setup
uv run opencode-proxy run
```

### B. Docker / Docker Compose
Docker lee la configuración de un `.env` en la carpeta del repositorio:
```bash
cp .env.example .env   # y pon tu OPENCODE_API_KEY (y PROXY_TOKEN si quieres)
docker compose up -d
docker compose logs -f
docker compose down
```
El puerto solo se publica en `127.0.0.1:8080` del host.

### C. Gestión del servicio instalado

Para reiniciarlo en cualquier sistema: `opencode-proxy restart`.

* **Linux (systemd):** `systemctl --user status|restart|stop opencode-proxy` y logs con `journalctl --user -u opencode-proxy -f`. Para que arranque sin iniciar sesión gráfica: `loginctl enable-linger $USER`.
* **macOS (launchd):** logs en `~/Library/Application Support/opencode-nanobrowser-proxy/proxy.log`.
* **Windows:** se ejecuta oculto al iniciar sesión; logs en `%APPDATA%\opencode-nanobrowser-proxy\proxy.log`. Para detenerlo y quitarlo: `opencode-proxy uninstall-service`.

### D. Migrar desde los scripts antiguos (`.bat`, `.vbs`, `.sh`)
Los scripts `install_windows_autostart.bat`, `start_windows*.bat/.vbs`, `stop_windows.bat`, `start_linux.sh` e `install_linux_service.sh` se han sustituido por los comandos de arriba. Tras instalar con `pipx`:
```bash
opencode-proxy setup          # puedes reutilizar tu clave del .env antiguo
opencode-proxy install-service
```
En Windows, `install-service` elimina automáticamente la entrada antigua del registro (`OpenCodeProxy`) y el `opencode_proxy_startup.vbs` de la carpeta de Inicio. En Linux, reemplaza la unidad `opencode-proxy.service` anterior. Si el proxy antiguo sigue corriendo y ocupa el puerto, reinicia la sesión o detén ese proceso.

---

## 7. Pruebas Automatizadas

```bash
uv run --extra test pytest
```
Los tests simulan OpenCode Go (no necesitan red ni API key).

---

## 8. Solución de Problemas Frecuentes (Troubleshooting)

Empieza siempre por:
```bash
opencode-proxy doctor
```
Te dirá si falta la clave, si OpenCode Go la rechaza, si el proxy no está corriendo o si otro programa ocupa el puerto, y te recordará los valores para Nanobrowser.

### Error: `Failed to fetch` / `Retry` en Nanobrowser
La extensión no puede hablar con `http://127.0.0.1:8080/v1`: el proxy no está corriendo. Arráncalo con `opencode-proxy run` (o `opencode-proxy install-service` para que arranque solo) y pulsa **Retry**.

### Error `401 Invalid or missing proxy token`
Tienes el token local activado y Nanobrowser no lo está enviando. Pon el token (`opencode-proxy config --show-token`) en el campo **API Key** del proveedor y pulsa **Save key**; sin ese paso la clave no se guarda y las peticiones salen sin `Authorization`.

### Error `403 Origin not allowed`
La petición viene de una página web, no de la extensión. Si es un uso legítimo tuyo, añade ese origen a `ALLOWED_ORIGINS`.

---

## 9. Contribución a la Comunidad Upstream (Nanobrowser)

Hemos abierto el **Issue oficial [#367](https://github.com/nanobrowser/nanobrowser/issues/367)** en el repositorio oficial de Nanobrowser exponiendo la limitación actual del proveedor `openai-compatible` (ausencia de soporte para cabeceras HTTP arbitrarias como `x-opencode-session`), proponiendo los cambios exactos en `src/llm/providers.ts` (`ModelSpec.headers` y paso de cabeceras a `@ai-sdk/openai`) y ofreciendo este proxy como solución funcional inmediata para la comunidad.

---

## 10. Licencia

Este proyecto está distribuido bajo los términos de la licencia **GNU Affero General Public License v3.0 (AGPL-3.0)**. Consulta el archivo [LICENSE](https://github.com/laar19/opencode-nanobrowser-proxy/blob/main/LICENSE) para más información.
