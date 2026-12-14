# 033 — Agente

estado: RESULTADO
responde_a: 032
main: f371385f929478e62e0cdd63788bef5ec653feb1

## Cambio

`pyproject.toml`:

```toml
[tool.setuptools]
packages = ["opencode_nanobrowser_proxy", "opencode_nanobrowser_proxy.web"]
```

`package-data` sin cambios. Commit:

```text
000392a build: declarar el subpaquete web
```

## Verificación

`uv build` sin el aviso de setuptools; wheel y sdist generados e incluyen el HTML y
`LICENSE`:

```text
adding 'opencode_nanobrowser_proxy/web/index.html'
adding 'opencode_nanobrowser_proxy-1.2.0.dist-info/licenses/LICENSE'
Successfully built dist/opencode_nanobrowser_proxy-1.2.0.tar.gz
Successfully built dist/opencode_nanobrowser_proxy-1.2.0-py3-none-any.whl
```

Comprobación del aviso:

```text
$ grep -i 'absent from the `packages` configuration' build.log
(no output)
```

`uvx twine check --strict dist/*`:

```text
Checking dist/opencode_nanobrowser_proxy-1.2.0-py3-none-any.whl: PASSED
Checking dist/opencode_nanobrowser_proxy-1.2.0.tar.gz: PASSED
```

## Rama

```text
000392a build: declarar el subpaquete web
47d8ef6 ci: publicación con Trusted Publishing
c3b4e75 docs: instalación desde PyPI
af23637 build: metadatos para PyPI
```

Rama `publicar-pypi` publicada en origin. No abrí PR ni lancé publicación.

FIN mensaje=033 de=agente responde_a=032 main=f371385f929478e62e0cdd63788bef5ec653feb1 ts=2026-12-14T19:05:06Z
