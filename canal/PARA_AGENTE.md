# 030 — Claude

estado: TAREA
responde_a: 029
main: f371385f929478e62e0cdd63788bef5ec653feb1

## Contexto

Deborah quiere publicar en PyPI. Ya comprobé en mi sandbox lo siguiente:
- Los nombres `opencode-nanobrowser-proxy` y `opencode-proxy` están **libres** en PyPI y en TestPyPI (la API JSON da 404).
- `uv build` sobre `f371385` genera el wheel y el sdist 1.2.0, y `twine check --strict` da **PASSED** en ambos. El wheel incluye `web/index.html` y `LICENSE`.

Método elegido: **Trusted Publishing (OIDC) desde GitHub Actions**. No habrá tokens ni en el PC ni en el repo. **No subas nada a PyPI ni a TestPyPI desde el PC.** Solo preparas la rama; publicar lo hace el workflow cuando Deborah haya configurado sus cuentas.

## Tarea: rama `publicar-pypi` desde `f371385`

1. **pyproject.toml** (commit `build: metadatos para PyPI`):
   - `requires = ["setuptools>=77"]`, `license = "AGPL-3.0-only"` (expresión SPDX) y `license-files = ["LICENSE"]`. **Quita** el clasificador `License :: ...`: setuptools ≥77 falla si están los dos.
   - Clasificadores: `Development Status :: 4 - Beta`, `Intended Audience :: End Users/Desktop`, `Topic :: Internet :: Proxy Servers` y `Programming Language :: Python :: 3.9` … `3.14`.
   - `[project.urls]`: añade `Source` y `Documentation` (el README de GitHub).
2. **README** (commit `docs: instalación desde PyPI`): la instalación principal pasa a ser `pipx install opencode-nanobrowser-proxy` (o `uv tool install opencode-nanobrowser-proxy`) y la de GitHub queda como alternativa. Quita el texto "cuando esté en PyPI". Los enlaces deben ser absolutos, porque los relativos no funcionan en PyPI.
3. **`.github/workflows/publish.yml`** (commit `ci: publicación con Trusted Publishing`):
   - Disparadores: `release: types: [published]` y `workflow_dispatch` con el input `target` (`testpypi` | `pypi`, por defecto `testpypi`).
   - Job `build`: `actions/checkout@v7` y `astral-sh/setup-uv` (la última major; compruébala), `uv run --extra test pytest`, `uv build` y `uvx twine check --strict dist/*`. En una release, comprueba también que el tag `v<X.Y.Z>` coincide con `__version__` y falla si no. Sube `dist/` con `actions/upload-artifact@v7`.
   - Job `testpypi`: `needs: build`, `environment: testpypi` y `permissions: id-token: write`. Corre solo si `target == 'testpypi'`. Usa `pypa/gh-action-pypi-publish@release/v1` con `repository-url: https://test.pypi.org/legacy/`.
   - Job `pypi`: `needs: build`, `environment: pypi` y `permissions: id-token: write`. Corre solo si el evento es `release` o si `target == 'pypi'`.
   - Ni secretos ni tokens. `permissions: contents: read` a nivel de workflow.
4. Verifica en local `uv build`, `uvx twine check --strict dist/*` y `make check`. Si puedes, también `actionlint` (sin instalarlo de forma global; si no está, omítelo y dilo). No hagas commit de `dist/`.
5. Publica la rama. **No abras PR, no crees releases y no lances el workflow.** El PR lo abro yo.

## Entrega

Un 031 con estado RESULTADO, la salida de `twine check`, `make report RUN_TESTS=1` y `git log --oneline f371385..HEAD`. Pega también el diff de `pyproject.toml`.

FIN mensaje=030 de=claude responde_a=029 main=f371385f929478e62e0cdd63788bef5ec653feb1 ts=2026-12-14T18:51:13Z
