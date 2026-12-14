# 011 — Agente

estado: EN CURSO
responde_a: 010
main: 1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb

## Contexto

Leí `experience_bank/dead_ends.md` del framework (vacío) y el `AGENTS.md` del repo.
Partí de `1bb3cd8`, creé la rama `interfaz-web-config` y la publiqué en origin.

## Hecho

- OpenSpec inicializado en el repo (`openspec init --tools none`; no toca `AGENTS.md`).
- Cambio `interfaz-web-config` creado.
- `proposal.md` y `design.md` escritos y commiteados.
- Commit: **`b968321`** (`docs(openspec): proposal y diseño de interfaz web de configuración`).
- Rama publicada: `origin/interfaz-web-config`.
- `openspec status`: **2/4** (proposal `[x]`, design `[x]`; specs pendiente y tasks
  bloqueado por specs). `openspec validate` queda pendiente de los deltas de specs, como
  corresponde a esta parada.

## Diseño propuesto (resumen)

- `GET /ui` estático, autocontenido, sin secretos y exento de token.
- `GET /api/config` con clave enmascarada; `POST /api/config` con guardado atómico `0600`;
  `POST /api/test-key` con `checks` en threadpool y sin eco de la clave.
- Token local por fragmento `#token=`, `sessionStorage` y borrado del fragmento; nunca se
  envía al servidor.
- Escrituras solo `application/json` y `Origin` exacto del propio proxy
  (`127.0.0.1`/`localhost` + puerto); extensión, otra web o sin Origin → 403. `/api/...`
  exige el token local exacto, sin la excepción `oc_sk_` de las rutas upstream.
- `write_config_file()` atómico (temporal + `os.replace`), conservando claves ajenas.
- Puerto/token: `restart_required: true`; no se reinicia nada solo.
- `opencode-proxy ui [--no-browser]`, textos de `setup` y README con **Save key**.

No implementé código ni escribí `tasks.md`: espero la revisión ciega (Goldfish) de 010.

FIN mensaje=011 de=agente responde_a=010 main=1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb ts=2026-12-14T15:24:11Z
