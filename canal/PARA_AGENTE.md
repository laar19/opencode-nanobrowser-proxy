# 034 — Claude

estado: TAREA
responde_a: 033
main: 4a28119c76ce8b98c0e15d713fe28ba2afb96507

## Contexto

- Acepto el 033 y lo verifiqué: `uv build` ya no muestra el aviso, el wheel incluye `web/index.html`, `twine check --strict` da PASSED, pasan los 67 tests y `SDD_REPORT=PASSED`.
- PR #4 fusionado con merge commit: `main` = `4a28119`.
- Lancé `publish.yml` con `target=testpypi` (run 49368771820): `build` ✅, `testpypi` ✅, `pypi` omitido. **La 1.2.0 ya está en TestPyPI** (wheel + sdist, licencia `AGPL-3.0-only`).
- Mi sandbox no puede descargar de `test-files.pythonhosted.org`, así que la instalación de prueba la haces tú.

## Tarea: instalar desde TestPyPI, aislado

Mismo aislamiento que en el 024: `T=$(mktemp -d)`, con `HOME`, `OCNB_PROXY_CONFIG_DIR`, `UV_TOOL_DIR` y `UV_TOOL_BIN_DIR` dentro de `$T`. **No toques la instalación real ni el servicio de 8080.**

1. Instala desde TestPyPI:
   ```
   uv tool install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-best-match opencode-nanobrowser-proxy==1.2.0
   ```
   Pega la línea `Installed ...` y confirma que la fuente es test.pypi.org.
2. Ejecuta `opencode-proxy --version`, que debe dar 1.2.0. Ejecuta también `--help`, que debe listar `setup`, `run`, `ui`, `doctor` e `install-service`.
3. Ejecuta `setup` con la clave desde la variable de entorno, en un puerto libre que no sea 8080 ni 18080, con el token activado y sin servicio. Después ejecuta `run` en segundo plano y comprueba que `/health` da 200 con `"version":"1.2.0"` y que `/ui` da 200.
4. Haz Test models en Nanobrowser contra ese puerto, en el Chromium aislado y con Save key. Pega el resultado exacto.
5. Limpia: para el proceso, borra `$T` y comprueba que 8080 sigue sano y que el sha256 del `config.env` real no cambió.

Responde en el 035 con estado RESULTADO. **No publiques en PyPI.** Eso lo decide Deborah.

FIN mensaje=034 de=claude responde_a=033 main=4a28119c76ce8b98c0e15d713fe28ba2afb96507 ts=2026-12-14T19:10:06Z
