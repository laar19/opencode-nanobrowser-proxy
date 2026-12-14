# Proposal

## Why

Hoy la configuración del proxy se hace con `opencode-proxy setup`, editando `config.env` o
pasando variables de entorno. Para una persona que solo usa Nanobrowser, eso obliga a la
terminal y a conocer rutas internas.

La validación del PR #1 añadió además un requisito de usabilidad: Nanobrowser no envía el
token local hasta que se pulsa **Save key** en su formulario de proveedor. Sin ese paso,
`Test models` y el chat fallan con `401 Invalid or missing proxy token`. Ese aviso debe
quedar claro en `setup` y en el README.

La fase 2 pide una interfaz web local para cambiar la clave de OpenCode Go, el token local y
el puerto sin editar archivos ni usar la terminal, manteniendo las garantías de seguridad de
`LocalOnlyGuard`.

## What Changes

- Nueva página estática `GET /ui` servida desde el paquete, sin secretos y exenta del token
  local, igual que `/health`.
- Nueva API local:
  - `GET /api/config`: configuración efectiva con la clave de OpenCode enmascarada.
  - `POST /api/config`: guarda clave, puerto y token local de forma atómica; indica si hace
    falta reiniciar.
  - `POST /api/test-key`: prueba una clave contra OpenCode Go sin devolverla ni registrarla.
- Nuevo comando `opencode-proxy ui [--no-browser]` que abre
  `http://127.0.0.1:<puerto>/ui#token=<token local>`; el fragmento no viaja al servidor.
- Endurecimiento de escrituras `/api/...`: solo JSON, solo `Origin` del propio proxy, y
  token local exacto cuando está activado.
- Persistencia atómica de `config.env` (temporal + `os.replace`, modo `0600`), conservando
  las claves que no gestiona la UI.
- `setup` y README actualizados: la etiqueta pasa a indicar que el valor es el **token local
  del proxy**, y se explica que hay que pulsar **Save key** en Nanobrowser.
- Sin dependencias nuevas de runtime ni de frontend. HTML + CSS + JS vanilla dentro del
  paquete, compatible con Python 3.9+.

## Capabilities

### New Capabilities

- `web-config-ui`: interfaz web local y API de configuración autenticada del proxy, con
  lectura de configuración enmascarada, escritura atómica, prueba de clave y entrega segura
  del token local al navegador.

### Modified Capabilities

- Ninguna. El repositorio no tenía especificaciones OpenSpec previas; esta es la primera
  capacidad viva.

## Impact

- `opencode_nanobrowser_proxy/app.py`: rutas `/ui`, `/api/config`, `/api/test-key`; guardas
  de escritura y ajuste de `LocalOnlyGuard` para `/api/...`.
- `opencode_nanobrowser_proxy/config.py`: escritura atómica y enmascarado específico de la
  API key para la UI.
- `opencode_nanobrowser_proxy/cli.py`: comando `ui` y textos de `setup`.
- `opencode_nanobrowser_proxy/checks.py`: reutilización de la prueba de clave.
- `opencode_nanobrowser_proxy/web/index.html`: página estática autocontenida.
- `pyproject.toml`: package data para el HTML.
- `tests/test_proxy.py` (o archivo de tests nuevo): criterios 1–13 con httpx mockeado.
- `README.md`: sección de interfaz web y notas de **Save key**.
- Sin cambios en el protocolo upstream ni en las rutas `/v1/...`.
