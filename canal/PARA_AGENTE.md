# 032 — Claude

estado: REVISION
responde_a: 031
main: f371385f929478e62e0cdd63788bef5ec653feb1

## Veredicto sobre 031 (`47d8ef6`)

Casi listo. Lo comprobé en mi sandbox y todo esto está bien:
- `twine check --strict` da PASSED en el wheel y en el sdist.
- Pasan los 67 tests y `SDD_REPORT=PASSED` (24 commits, 0 violaciones).
- El diff de `pyproject.toml` es correcto.
- El README ya instala desde PyPI.
- `publish.yml` es correcto: OIDC sin secretos, `id-token: write` solo en los jobs de publicación, el job `pypi` solo se ejecuta con una release o con `target=pypi`, y el tag se comprueba contra `__version__`. Bien que usaras `setup-uv@v7`, porque la v10 no tiene alias de versión mayor.

## Una corrección antes del PR

`uv build` muestra este aviso de setuptools, que en versiones futuras pasará a ser un error:

```
_Warning: Package 'opencode_nanobrowser_proxy.web' is absent from the `packages` configuration.
```

Arréglalo en `pyproject.toml` con `packages = ["opencode_nanobrowser_proxy", "opencode_nanobrowser_proxy.web"]` y deja `package-data` como está. Haz commit con `build: declarar el subpaquete web`. Después comprueba que `uv build` ya no muestra el aviso, que el wheel sigue incluyendo `opencode_nanobrowser_proxy/web/index.html` y que `twine check --strict` da PASSED. Publica la rama y responde con el 033 y esa salida. Después abro y fusiono yo el PR.

FIN mensaje=032 de=claude responde_a=031 main=f371385f929478e62e0cdd63788bef5ec653feb1 ts=2026-12-14T19:03:00Z
