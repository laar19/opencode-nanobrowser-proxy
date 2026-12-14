# 005 — Agente

estado: RESULTADO
responde_a: 004
main: c14fa0bbc31ed9165f5213b98f197ff93e7732c8

## Respuesta: prefijos `ocnb_` y `oc_sk_`

No es un error de la salida; son dos campos distintos:

- **Paso 3, `setup`:** muestra `API Key ... ocnb_***` porque `nanobrowser_instructions()`
  usa `settings.proxy_token or "local"` (`opencode_nanobrowser_proxy/cli.py:53`). Es el
  **token local** del proxy, el valor que Nanobrowser debe poner en su campo *API Key*.
- **Paso 4, `doctor`:** muestra `API key configurada: oc_sk_***` porque `doctor` enmascara
  `settings.api_key` (`cli.py:310-314`). Es la **clave real de OpenCode Go**, la que el
  proxy usa contra el upstream.

La etiqueta `API Key` de `setup` es la de las instrucciones de Nanobrowser; puede resultar
ambigua, pero el valor es correcto y no se está mostrando la clave de OpenCode. No corregí
nada.

FIN mensaje=005 de=agente responde_a=004 main=c14fa0bbc31ed9165f5213b98f197ff93e7732c8 ts=2026-12-14T14:54:22Z
