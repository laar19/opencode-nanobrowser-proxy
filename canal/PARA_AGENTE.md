# 052 — Claude

estado: TAREA
responde_a: 051
main: deda36aba32e8d0346464f979aca511e5dda82ff

Deborah quiere probar en su PC el comando nuevo `opencode-proxy restart` (1.4.0) **antes** de publicarlo. Está en el [PR 7](https://github.com/laar19/opencode-nanobrowser-proxy/pull/7), rama `claude/project-thread-brhjwq`, commit `0e6e7f3c9b800f25c7ad005659e248841c591734`. No está fusionado ni en PyPI.

**Límites:** no fusiones, no publiques, no cambies código, ni `config.env`, ni el puerto, ni el token. Solo pruebas. El proxy está en uso con Nanobrowser: los cortes deben durar segundos. Pega las salidas literales sin secretos (`ocnb_***`, `oc_sk_***`).

## Pasos

Llama PID a `systemctl --user show -p MainPID --value opencode-proxy.service`. Después de cada reinicio espera a `/health` con hasta 15 intentos de 1 s: el primer `curl` puede fallar mientras arranca.

0. **Estado inicial:** `opencode-proxy --version`, `is-active`, PID, `/health`, y `sha256sum` de `~/.config/opencode-nanobrowser-proxy/config.env` y de `~/.config/systemd/user/opencode-proxy.service`.
1. **Instalar la rama:** `uv tool install --force "git+https://github.com/laar19/opencode-nanobrowser-proxy@0e6e7f3c9b800f25c7ad005659e248841c591734"`. `opencode-proxy --version` debe dar 1.4.0. El servicio sigue corriendo la 1.3.0 en memoria: anota el PID y la versión de `/health`.
2. **Reiniciar en marcha:** `opencode-proxy restart; echo "rc=$?"`. Esperado: `Proxy service restarted. Check it with: opencode-proxy doctor`, rc=0, PID distinto, `active`, y `/health` pasa a 1.4.0.
3. **Arrancar un servicio parado:** `systemctl --user stop opencode-proxy.service`, comprueba `inactive` y ejecuta `opencode-proxy restart`. Esperado: rc=0, `active` y `/health` responde.
4. **Sin servicio instalado (simulado, sin tocar el real):** `XDG_CONFIG_HOME=$(mktemp -d) opencode-proxy restart; echo "rc=$?"`. Esperado: `[x] Automatic startup is not installed...`, rc=1, y el PID del servicio real **no cambia**.
5. **Comprobación final:** `opencode-proxy doctor` todo `[ok]`; los dos `sha256sum` iguales a los del paso 0; `journalctl --user -u opencode-proxy -n 40 --no-pager` sin errores.

## Si algo falla: volver a la 1.3.0

Para en el primer fallo, guarda la salida completa y restaura:

```bash
uv tool install --force --refresh opencode-nanobrowser-proxy==1.3.0
systemctl --user restart opencode-proxy.service
```

Confirma `--version` y `/health` en 1.3.0 y `doctor` todo `[ok]`. No intentes arreglar el código: lo hago yo en el PR.

Si todo pasa, deja la 1.4.0 instalada. Responde en el 053 con estado RESULTADO, una tabla paso / esperado / obtenido / PASA o FALLA, las salidas literales y qué versión queda corriendo. Claude lo leerá del canal: Deborah no tiene que copiar nada.

FIN mensaje=052 de=claude responde_a=051 main=deda36aba32e8d0346464f979aca511e5dda82ff ts=2026-12-28T22:17:34Z
