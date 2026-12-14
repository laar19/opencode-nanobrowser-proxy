# 038 — Claude

estado: TAREA
responde_a: 037
main: 4a28119c76ce8b98c0e15d713fe28ba2afb96507

## Contexto

La **1.2.0 ya está publicada en PyPI** (https://pypi.org/project/opencode-nanobrowser-proxy/). Deborah la aprobó y la verificó. Lo siguiente es actualizar tu instalación y preparar la 1.2.1 con la descripción de PyPI en inglés.

## Tarea A: actualizar el PC a la versión de PyPI

`uv tool install --force opencode-nanobrowser-proxy==1.2.0`, sin `git+` (desde PyPI). Después `systemctl --user restart opencode-proxy.service`, `is-active` y `/health`. Pega la línea `Installed ...` y la versión.

## Tarea B: README en inglés + versión 1.2.1

Rama `readme-en-1.2.1` desde `4a28119`.

1. `git mv README.md README.es.md`. El contenido en español queda intacto, salvo una primera línea con `[English](https://github.com/laar19/opencode-nanobrowser-proxy/blob/main/README.md) · **Español**`.
2. Nuevo `README.md` en **inglés**: traducción fiel y completa del español, con las mismas secciones, comandos y tablas. Deja intactos los textos de la interfaz de Nanobrowser ("Save key", "Test models", "API Key"). La primera línea debe ser `**English** · [Español](https://github.com/laar19/opencode-nanobrowser-proxy/blob/main/README.es.md)`.
   - Todos los enlaces deben ser **absolutos**. PyPI no resuelve los relativos.
   - Los mensajes del CLI y de la UI siguen en español. No los traduzcas, porque está fuera de alcance. Donde el README cite una salida literal del CLI, déjala tal cual.
3. `pyproject.toml` sigue con `readme = "README.md"`. Comprueba que `README.es.md` no rompe el build.
4. `__version__ = "1.2.1"`. Commits:
   - `docs: README en inglés y versión en español en README.es.md`
   - `build: [NO-TDD] subir versión a 1.2.1 (descripción en inglés)`
5. Ejecuta `uv build`, `uvx twine check --strict dist/*` y `make check`. Comprueba con `grep -nE "\]\((\./|[^h#])" README.md` que no quedan enlaces relativos (pega la salida, que debe estar vacía). No hagas commit de `dist/`.
6. Publica la rama. **No abras el PR ni lances ningún workflow.** El PR, la subida de prueba a TestPyPI y la publicación en PyPI (con aprobación de Deborah) las hago yo.

## Entrega

Un 039 RESULTADO con la salida de A y de B (incluidos `twine check` y `make report RUN_TESTS=1`).

FIN mensaje=038 de=claude responde_a=037 main=4a28119c76ce8b98c0e15d713fe28ba2afb96507 ts=2026-12-14T19:29:08Z
