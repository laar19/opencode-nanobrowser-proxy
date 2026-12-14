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

Riesgo aceptado y documentado: la URL con el token puede verse en la lista de procesos
(`ps`) de un equipo multiusuario. El token es local, no la clave de OpenCode.

### 3. Contrato de la API

Todas las respuestas son JSON salvo `/ui`. Las respuestas de error de la guarda de
escritura y de validación usan:

```json
{ "ok": false, "error": "<mensaje en español>", "field": "<campo o null>" }
```

`LocalOnlyGuard` conserva su envoltura histórica
`{"error": {"message": "...", "type": "proxy_forbidden"}}` para Host/Origin/token.

#### `GET /api/config`

Requiere el token local si está activado. Devuelve la configuración efectiva sin la clave
completa:

```json
{
  "api_key": "oc_sk_***phnY",
  "token_enabled": true,
  "host": "127.0.0.1",
  "port": 8080,
  "default_model": "deepseek-v4.1-flash",
  "overridden_by_env": ["api_key"]
}
```

- `api_key` se genera con un enmascarado específico de UI: `oc_sk_***` + últimos 4
  caracteres. Si no hay clave, el valor es `null`.
- No se devuelve el token local, ni la clave completa, ni `config_path`.
- `overridden_by_env` enumera los campos gestionados por la UI cuyo valor efectivo viene de
  una variable de entorno o del `.env` del cwd (`api_key`, `port`, `token_enabled`). La UI
  avisa de que guardar esos campos no se aplicará mientras la precedencia externa exista.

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

- Cuerpo que no sea un objeto JSON, JSON mal formado o campo desconocido → `422`.
- `api_key` ausente: se conserva la actual. Presente: se aplica `strip()` y debe cumplir
  `^oc_sk_[A-Za-z0-9_-]{8,200}$`; si no, `422` con `field: "api_key"`. Esto rechaza saltos
  de línea, `=`, comillas, espacios internos y cualquier intento de inyectar otras claves
  en `config.env`.
- `port` ausente: se conserva. Presente: entero (no booleano) entre 1024 y 65535; si no,
  `422` con `field: "port"`.
- `token_enabled` ausente: se conserva. Presente: booleano; si no, `422` con
  `field: "token_enabled"`.
- Si `token_enabled` pasa a `true` y no había token, se genera
  `ocnb_` + `secrets.token_urlsafe(24)`. Si pasa a `false`, se borra.
- Se conservan las demás claves del archivo (endpoints, `ALLOWED_ORIGINS`,
  `ALLOWED_HOSTS`, `DEFAULT_MODEL`, `LOG_LEVEL`).
- La escritura es atómica y el archivo final queda en `0600`.
- `restart_required` es `true` solo si `port` o `token_enabled` cambian realmente respecto
  al valor en memoria. Un valor igual al actual no cuenta como cambio.
- Respuesta:

```json
{
  "ok": true,
  "restart_required": false,
  "config": { "...": "igual que GET /api/config" },
  "token": "ocnb_..."   // solo si se generó un token nuevo
}
```

`token` se devuelve únicamente en el POST que activa/genera el token. `GET /api/config`
nunca lo devuelve. Rotar un token existente queda fuera de alcance y se anota en
`JOURNAL.md`.

Cambiar solo `api_key` no requiere reinicio: se sustituye `app.state.settings` por
`dataclasses.replace(app.state.settings, api_key=nueva)`. Cambiar `port` o `token_enabled`
solo escribe el archivo; el proceso sigue con los valores en memoria hasta reiniciar.

#### `POST /api/test-key`

Cuerpo opcional:

```json
{ "api_key": "oc_sk_a_probar..." }
```

Si no se envía, prueba la clave guardada. La respuesta es siempre `200` para un cuerpo JSON
válido, con `ok` true o false. Timeout máximo de 10 s. Sin clave guardada:

```json
{ "ok": false, "error": "No hay clave configurada" }
```

Con clave:

```json
{ "ok": true, "model": "deepseek-v4.1-flash" }
```

o

```json
{ "ok": false, "error": "mensaje saneado, sin la clave" }
```

Usa `checks.check_api_key(settings, api_key=..., timeout=10.0)` en un threadpool para no
bloquear el event loop. No escribe configuración y no devuelve ni registra la clave. Un
cuerpo mal formado, no-objeto o con campos desconocidos → `422` según A3; una clave con
formato inválido devuelve `ok: false` sin eco.

### 4. Autorización, CSRF y validación de escrituras

- `/ui` se añade a `PUBLIC_PATHS`; no requiere token y no contiene secretos. `PUBLIC_PATHS`
  solo exime del token: **nunca** exime de la comprobación de `Host`.
- `/api/...` **no** es público. Si `PROXY_TOKEN` está activado, `LocalOnlyGuard` exige que
  el Bearer sea **exactamente** el token local, comparado con `hmac.compare_digest`. La
  excepción que acepta cualquier `oc_sk_` se mantiene solo para las rutas upstream
  (`/v1/...`), no para `/api/...`. Un `Bearer oc_sk_...` en `/api/...` → `401`.
- `POST /api/config` y `POST /api/test-key` usan una guarda de escritura común, en este
  orden:
  1. `LocalOnlyGuard` sin cambios: Host → Origin global → token (`401`).
  2. `Content-Type` debe ser `application/json` (se admite `; charset=...`); si no o si
     falta → `415` con `field: "content_type"`.
  3. `Origin` debe ser exactamente el origen propio, usando el **puerto en el que escucha
     el proceso** (en memoria), no el del archivo: `http://127.0.0.1:<p>`,
     `http://localhost:<p>` y `http://<h>:<p>` para cada `h` de `ALLOWED_HOSTS`. Si falta o
     es otro → `403` con `field: "origin"`.
  4. Validación del cuerpo → `422` con `field` correspondiente o `null`.
- La comprobación de escritura es de servidor, no depende de CORS. El middleware CORS se
  mantiene para las rutas existentes.
- Si el token está desactivado, `/api/...` no exige Authorization, pero las escrituras
  siguen exigiendo JSON y Origin exacto. La UI lo advierte y recomienda activar token.
- Todas las respuestas de `/api/*` (éxito y error) llevan `Cache-Control: no-store`.
- `LocalOnlyGuard` y las rutas leen `app.state.settings` en cada petición. La recarga
  sustituye el objeto con `dataclasses.replace`; no se muta el objeto compartido. El guard
  recibe un `settings_getter` (por ejemplo `lambda: app.state.settings`) y recalcula hosts,
  token y orígenes extra por petición.
- Los logs no incluyen cuerpos, cabeceras `Authorization` ni valores de clave/token. Los
  errores de httpx se registran sin volcar cabeceras ni payloads.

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

1. Resolver el destino con `os.path.realpath` (si `config.env` es un symlink, se escribe en
   su destino).
2. Leer y fusionar el contenido actual.
3. `tempfile.mkstemp(dir=path.parent, prefix=".config.", suffix=".tmp")`.
4. `os.chmod(tmp, 0o600)` (compatible con Windows; `fchmod` no es portable).
5. Escribir, `flush`, `os.fsync`, cerrar.
6. `os.replace(tmp, path)`.
7. En error, borrar el temporal y no tocar el archivo original.

El directorio se crea con `0700` si falta. Se conserva el orden de `CONFIG_KEYS` y las
claves extra. El destino es `settings.config_path` (o `default_config_path()` si no
existe), por lo que `OCNB_PROXY_CONFIG_DIR` y `--config` siguen funcionando.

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

Cobertura por criterio (1–13 del mensaje 010 y 14–23 del mensaje 012):

1. `GET /ui`: 200, `text/html`, sin clave ni token en el cuerpo.
2. `GET /api/config`: 401 sin token; 200 con token; clave enmascarada, sin clave completa;
   sin clave → `api_key: null`.
3. `POST /api/config`: guarda clave, modo `0600`, conserva otras claves.
4. Escrituras con Origin de extensión, web, ausente o localhost con otro puerto: 403; el
   archivo no cambia.
5. `Content-Type: text/plain`: 415; el archivo no cambia.
6. `api_key` sin `oc_sk_`: 422; el archivo no cambia.
7. `port` inválido o fuera de rango: 422; el archivo no cambia.
8. `POST /api/test-key`: `checks` mockeado; éxito y fallo sin eco de la clave.
9. Cambio de `port` o `token_enabled`: `restart_required: true`.
10. `ui --no-browser`: URL con `#token=` si hay token, sin fragmento si no; `webbrowser.open`
    mockeado y llamado una vez sin `--no-browser`.
11. `nanobrowser_instructions()` contiene **Save key** y la etiqueta de token local.
12. README: se verifica con `grep -n "Save key\|opencode-proxy ui" README.md` (≥ 3 líneas).
13. Los 21 tests existentes siguen pasando.
14. `Host: evil.example` → rechazo en `GET /ui` y en `GET /api/config`.
15. `POST /api/config` sin token, con token activado → 401 y archivo sin cambios.
16. `api_key` con `\n`, `=`, `"` o espacio interno → 422 y archivo sin cambios
    (parametrizado, un caso por carácter).
17. `/ui` incluye `Content-Security-Policy`, `X-Content-Type-Options: nosniff` y
    `Cache-Control: no-store`; todas las respuestas de `/api/*` llevan `Cache-Control:
    no-store`.
18. Con `caplog`, tras un POST con clave nueva y un `test-key` con httpx lanzando error,
    ningún registro contiene la clave ni el token.
19. Un `config.env` previo con modo 0644 queda en 0600 tras guardar. Si el rename simulado
    lanza, el original queda intacto y no queda ningún temporal.
20. Tras un POST con clave nueva, la siguiente petición a `/v1/chat/completions` (httpx
    mockeado) lleva la clave nueva hacia upstream.
21. Activar el token devuelve `token` con prefijo `ocnb_` una vez; el `GET` posterior no lo
    incluye.
22. El criterio 7 (puerto inválido) también comprueba que el archivo no cambia.
23. README actualizado con la nota de **Save key** y `opencode-proxy ui`; se reporta el grep
    en el RESULTADO final.

Los tests de escritura usan `TestClient` y archivos temporales; no tocan el `config.env`
real. Los tests de modo se saltan en Windows (`os.name == "nt"`). La suite completa se
ejecuta con `uv run --extra test pytest` y `make test`.

### 8. Flujo de la UI

1. `opencode-proxy ui` abre la página con el token en el fragmento.
2. El JS guarda el token en `sessionStorage`, borra el fragmento y llama a `GET /api/config`.
3. Si recibe 401, muestra un campo para pegar el token y reintenta.
4. El formulario muestra la clave enmascarada como placeholder, el puerto y el checkbox de
   token. La clave solo se envía si el usuario escribe una nueva.
5. "Probar clave" llama a `/api/test-key` con la clave escrita o la guardada.
6. "Guardar" llama a `/api/config`; muestra el resultado, el aviso de reinicio, el token
   nuevo si se generó y los campos marcados en `overridden_by_env`.
7. La UI usa `textContent` para insertar mensajes del servidor; no usa `innerHTML` con datos
   del servidor.

## Risks / Trade-offs

- **Token en el fragmento:** puede quedar en el historial, una captura o la lista de
  procesos. Se mitiga guardándolo en `sessionStorage` y borrando el fragmento de inmediato;
  el token es local, no la clave de OpenCode. El fragmento nunca se envía al servidor.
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
- **Precedencia externa:** si `OPENCODE_API_KEY`, `PROXY_PORT` o `PROXY_TOKEN` vienen del
  entorno o del `.env` del cwd, guardar desde la UI no cambia el valor efectivo; la UI lo
  muestra con `overridden_by_env`.

## Fuera de alcance

- Cambiar `PROXY_HOST`, `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, endpoints o modelo desde la UI.
- Reiniciar el servicio o aplicar cambios de puerto/token en caliente.
- Rotar un token local existente desde la UI; queda en el backlog de `JOURNAL.md`.
- Publicar en PyPI, fusionar el PR o modificar el `config.env` real durante los tests.
- Tests E2E de navegador en esta fase; los criterios se cubren con `TestClient` y mocks.
