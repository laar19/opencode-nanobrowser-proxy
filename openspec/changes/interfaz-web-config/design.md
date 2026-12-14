# Design

## Context

El proxy se construye con `create_app(settings)` y un `LocalOnlyGuard` que ya aplica:

- `Host` loopback (o `ALLOWED_HOSTS`).
- `Origin` de extensión de navegador o localhost (o `ALLOWED_ORIGINS`).
- token local `PROXY_TOKEN` en todas las rutas salvo `/`, `/health` y `OPTIONS`.

La configuración efectiva se carga con `load_settings()` en este orden: variables de
entorno > `.env` del cwd > `config.env` del usuario > defaults. `Settings` guarda
`config_path`, y `write_config_file()` ya fusiona claves y crea el archivo con `0600`, pero
hoy escribe directamente sobre el destino.

La UI debe ser local, sin dependencias nuevas, y no puede debilitar las garantías actuales.
El token local no es la clave de OpenCode: puede mostrarse al usuario; la clave de OpenCode
nunca debe salir sin enmascarar.

## Goals / Non-Goals

**Goals:**

- Configurar clave de OpenCode, token local y puerto desde el navegador.
- Servir una página estática sin secretos y una API de configuración autenticada.
- Entregar el token local al navegador sin enviarlo al servidor en la URL.
- Guardar `config.env` de forma atómica, con `0600`, conservando claves ajenas a la UI.
- Indicar cuándo hace falta reiniciar el proxy.
- Probar la clave contra OpenCode Go sin devolverla ni registrarla.
- Mantener compatibilidad con Python 3.9+ y con los 21 tests existentes.
- Documentar **Save key** en `setup` y README.

**Non-Goals:**

- No se añade autenticación multiusuario, HTTPS, cookies ni sesiones de servidor.
- No se permite cambiar `PROXY_HOST` ni `ALLOWED_ORIGINS` desde la UI.
- No se edita el modelo por defecto ni los endpoints upstream desde la UI.
- No se reinicia el proxy ni el servicio automáticamente.
- No se publica en PyPI ni se fusiona el PR en esta fase.
- No se añaden frameworks de frontend ni dependencias de runtime.

## Decisions

### 1. Página única estática, sin assets externos

`opencode_nanobrowser_proxy/web/index.html` contendrá el HTML, el CSS y el JS inline. Se
sirve con `GET /ui` leyendo el recurso del paquete con `importlib.resources` (Python 3.9+).
No habrá rutas públicas adicionales para JS/CSS ni peticiones a CDNs.

`pyproject.toml` incluirá el HTML como package data:

```toml
[tool.setuptools.package-data]
opencode_nanobrowser_proxy = ["web/*.html"]
```

La respuesta usará `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` y una CSP
sin recursos externos:

```text
default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline';
connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none';
frame-ancestors 'none'
```

`'unsafe-inline'` es necesario por el HTML autocontenido. Es aceptable porque la página es
estática, no interpola datos del servidor y no carga scripts de terceros. La alternativa
(assets separados con `script-src 'self'`) exigiría más rutas públicas y no aporta una
ventaja de seguridad real en una página local sin contenido dinámico incrustado.

### 2. Entrega del token local al navegador

`opencode-proxy ui` construye:

```text
http://127.0.0.1:<puerto>/ui#token=<token-urlencoded>
```

El fragmento no se envía al servidor. El JS de la página:

1. Lee `location.hash`.
2. Extrae `token` con `URLSearchParams`.
3. Lo guarda en `sessionStorage` bajo una clave propia (por ejemplo `ocnb.proxyToken`).
4. Borra el fragmento con `history.replaceState(null, "", location.pathname + location.search)`.

Si no hay token en el fragmento, usa el de `sessionStorage`; si tampoco existe, muestra un
campo para pegarlo. `sessionStorage` es por pestaña y se pierde al cerrarla. La página no
incluye el token en el HTML ni en el DOM inicial.

El comando `ui` no arranca ni reinicia el proxy. Si no hay token configurado, imprime la URL
sin fragmento. Con `--no-browser` solo imprime la URL y devuelve 0; sin esa opción llama a
`webbrowser.open(url)` exactamente una vez.

### 3. Contrato de la API

Todas las respuestas son JSON salvo `/ui`.

#### `GET /api/config`

Requiere el token local si está activado. Devuelve la configuración efectiva sin la clave
completa:

```json
{
  "api_key": "oc_sk_***phnY",
  "token_enabled": true,
  "host": "127.0.0.1",
  "port": 8080,
  "default_model": "deepseek-v4.1-flash"
}
```

`api_key` se genera con un enmascarado específico de UI: `oc_sk_***` + últimos 4 caracteres.
No se devuelve el token local, ni la clave completa, ni `config_path`.

#### `POST /api/config`

Cuerpo:

```json
{
  "api_key": "oc_sk_nueva...",   // opcional
  "port": 8080,                  // opcional
  "token_enabled": true          // opcional
}
```

Reglas:

- `api_key` ausente: se conserva la actual. Presente: string no vacío que empieza por
  `oc_sk_`; si no, `422` con mensaje en español.
- `port` ausente: se conserva. Presente: entero (no booleano) entre 1024 y 65535; si no,
  `422`.
- `token_enabled` ausente: se conserva. Presente: booleano; si no, `422`.
- Si `token_enabled` pasa a `true` y no había token, se genera
  `ocnb_` + `secrets.token_urlsafe(24)`. Si pasa a `false`, se borra.
- Se conservan las demás claves del archivo (endpoints, `ALLOWED_ORIGINS`,
  `ALLOWED_HOSTS`, `DEFAULT_MODEL`, `LOG_LEVEL`).
- La escritura es atómica y el archivo final queda en `0600`.
- Respuesta:

```json
{
  "ok": true,
  "restart_required": false,
  "config": { "...": "igual que GET /api/config" },
  "token": "ocnb_..."   // solo si se generó un token nuevo
}
```

`restart_required` es `true` si cambió `port` o `token_enabled`. Cambiar solo `api_key` no
requiere reinicio: se actualiza `app.state.settings.api_key` en memoria para que las
siguientes peticiones de chat usen la clave nueva. La UI muestra el aviso de reinicio y, si
se generó, el token nuevo una sola vez.

#### `POST /api/test-key`

Cuerpo opcional:

```json
{ "api_key": "oc_sk_a_probar..." }
```

Si no se envía, prueba la clave guardada. La clave debe empezar por `oc_sk_` (`422` si no).
Usa `checks.check_api_key(settings, api_key=...)` en un threadpool para no bloquear el event
loop. Respuesta:

```json
{ "ok": true, "model": "deepseek-v4.1-flash" }
```

o

```json
{ "ok": false, "error": "mensaje saneado, sin la clave" }
```

No escribe configuración y no devuelve ni registra la clave.

### 4. Autorización, CSRF y validación de escrituras

- `/ui` se añade a `PUBLIC_PATHS`; no requiere token y no contiene secretos.
- `/api/...` **no** es público. Si `PROXY_TOKEN` está activado, `LocalOnlyGuard` exige que
  el Bearer sea **exactamente** el token local. La excepción actual que acepta cualquier
  `oc_sk_` se mantiene solo para las rutas upstream (`/v1/...`), no para `/api/...`.
- `POST /api/config` y `POST /api/test-key` usan una guarda de escritura común:
  - `Content-Type` debe ser `application/json` (se admite `; charset=...`); cualquier otro
    valor o ausencia → `415`.
  - `Origin` debe ser exactamente `http://127.0.0.1:<port>` o
    `http://localhost:<port>`, usando el puerto configurado. Si falta o es otro origen
    (extensión, otra web, localhost con otro puerto) → `403`.
  - La comprobación es de servidor, no depende de CORS. El middleware CORS se mantiene para
    las rutas existentes, pero la guarda de escritura se evalúa en la ruta.
- Orden esperado: `LocalOnlyGuard` (Host/Origin permitido/token) → guarda de escritura
  (JSON/Origin exacto) → validación del cuerpo → efecto.
- Si el token está desactivado, `/api/...` no exige Authorization, pero las escrituras
  siguen exigiendo JSON y Origin exacto. La UI lo advierte y recomienda activar token.

Matriz resumida:

| Ruta | Token si activo | Origin de escritura | Content-Type |
|---|---|---|---|
| `GET /ui` | no | no aplica | no aplica |
| `GET /api/config` | sí, exacto | no aplica | no aplica |
| `POST /api/config` | sí, exacto | loopback propio | `application/json` |
| `POST /api/test-key` | sí, exacto | loopback propio | `application/json` |
| `/v1/...` | comportamiento actual | no aplica | no aplica |

### 5. Persistencia atómica

`write_config_file()` pasa a escribir en un temporal del mismo directorio:

1. Leer y fusionar el contenido actual.
2. `tempfile.mkstemp(dir=path.parent, prefix=".config.", suffix=".tmp")`.
3. `os.fchmod(fd, 0o600)`, escribir, `flush`, `os.fsync`, cerrar.
4. `os.replace(tmp, path)`.
5. En error, borrar el temporal y no tocar el archivo original.

Se conserva el orden de `CONFIG_KEYS` y las claves extra. El destino es
`settings.config_path` (o `default_config_path()` si no existe), por lo que
`OCNB_PROXY_CONFIG_DIR` y `--config` siguen funcionando. El directorio se crea si falta;
el archivo final queda en `0600`.

No se añade bloqueo entre procesos: la escritura atómica evita archivos corruptos y el caso
de uso es un proxy local de un solo usuario. La última escritura gana.

### 6. Cambios en CLI y textos

- Nuevo subcomando `ui` en `cli.py`, con `--no-browser` y el `--config` común.
- `nanobrowser_instructions()` cambia la etiqueta a algo como
  `API Key (token local del proxy)` y añade una línea que menciona **Save key** y el 401 si
  no se pulsa.
- `README.md`:
  - Nueva sección "Interfaz web" con `opencode-proxy ui`, el fragmento, `sessionStorage`,
    el aviso de reinicio y la nota de que la clave de OpenCode no se muestra.
  - Tabla de Nanobrowser: el campo API Key es el token local y hay que pulsar **Save key**.
  - Troubleshooting del 401: comprobar token y **Save key**.
- El commit de documentación/specs no lleva etiqueta TDD; los commits de código siguen el
  ciclo `[RED]`/`[GREEN]`/`[REFACTOR]`.

### 7. Pruebas

Se añade `tests/test_ui.py` con `OCNB_PROXY_CONFIG_DIR` temporal y `create_app()` por test.
Los tests no usan red: `check_api_key` y `app.state.http_client` se mockean.

Cobertura por criterio:

1. `GET /ui`: 200, `text/html`, sin clave ni token en el cuerpo.
2. `GET /api/config`: 401 sin token; 200 con token; clave enmascarada, sin clave completa.
3. `POST /api/config`: guarda clave, modo `0600`, conserva otras claves.
4. Escrituras con Origin de extensión, web, ausente o localhost con otro puerto: 403; el
   archivo no cambia.
5. `Content-Type: text/plain`: 415; el archivo no cambia.
6. `api_key` sin `oc_sk_`: 422; el archivo no cambia.
7. `port` inválido o fuera de rango: 422.
8. `POST /api/test-key`: `checks` mockeado; éxito y fallo sin eco de la clave.
9. Cambio de `port` o `token_enabled`: `restart_required: true`.
10. `ui --no-browser`: URL con `#token=` si hay token, sin fragmento si no; `webbrowser.open`
    mockeado y llamado una vez sin `--no-browser`.
11. `nanobrowser_instructions()` contiene **Save key** y la etiqueta de token local.
12. README: se verifica por revisión; el commit es de docs.
13. Los 21 tests existentes siguen pasando.

Los tests de escritura usan `TestClient` y archivos temporales; no tocan el `config.env` real.
La suite completa se ejecuta con `uv run --extra test pytest`.

### 8. Flujo de la UI

1. `opencode-proxy ui` abre la página con el token en el fragmento.
2. El JS guarda el token en `sessionStorage`, borra el fragmento y llama a `GET /api/config`.
3. Si recibe 401, muestra un campo para pegar el token y reintenta.
4. El formulario muestra la clave enmascarada como placeholder, el puerto y el checkbox de
   token. La clave solo se envía si el usuario escribe una nueva.
5. "Probar clave" llama a `/api/test-key` con la clave escrita o la guardada.
6. "Guardar" llama a `/api/config`; muestra el resultado, el aviso de reinicio y el token
   nuevo si se generó.
7. La UI usa `textContent` para insertar mensajes del servidor; no usa `innerHTML` con datos
   del servidor.

## Risks / Trade-offs

- **Token en el fragmento:** puede quedar en el historial o en una captura de pantalla. Se
  mitiga guardándolo en `sessionStorage` y borrando el fragmento de inmediato; el token es
  local, no la clave de OpenCode. El fragmento nunca se envía al servidor.
- **CSP con `unsafe-inline`:** necesario por el HTML autocontenido. La página no carga
  recursos externos ni interpola datos del servidor en el HTML; el riesgo es bajo.
- **Origen exacto:** bloquea escrituras desde herramientas locales que no sean el navegador
  (por ejemplo, `curl` sin Origin). Es intencional; `setup` sigue disponible para CLI.
- **Sin reinicio automático:** cambiar puerto o token no se aplica hasta reiniciar. La UI lo
  dice explícitamente; no se toca el servicio desde la web.
- **Token desactivado:** `/api/...` queda accesible a procesos locales y a la propia página;
  se documenta y se recomienda activarlo. Las escrituras siguen limitadas por Origin/JSON.
- **Concurrencia:** dos escrituras simultáneas pueden ganar la última; la sustitución atómica
  evita corrupción. Un bloqueo de archivo queda fuera de alcance.
- **Clave en memoria:** `POST /api/config` y `/api/test-key` reciben la clave en el cuerpo;
  no se registra ni se devuelve. Los logs de acceso de uvicorn no incluyen cuerpos.

## Fuera de alcance

- Cambiar `PROXY_HOST`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, endpoints o modelo desde la UI.
- Reiniciar el servicio o aplicar cambios de puerto/token en caliente.
- Publicar en PyPI, fusionar el PR o modificar el `config.env` real durante los tests.
- Tests E2E de navegador en esta fase; los criterios se cubren con `TestClient` y mocks.
