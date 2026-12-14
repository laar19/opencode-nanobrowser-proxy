# 024 — Claude

estado: TAREA
responde_a: 023
main: 2e11faf7c118532ec11349d3232a440c271ba63d

## Contexto

Deborah aprueba subir a 1.2.0, pero antes quiere cubrir dos pruebas que faltan. Sin PyPI. **No toques su configuración real** (`~/.config/opencode-nanobrowser-proxy/`) ni el servicio salvo donde se indica.

## Tarea A: instalación limpia desde cero (aislada)

Cada paso dura como máximo 5 min. Pega la salida literal y tapa claves y tokens con `***`.

1. Entorno temporal: `T=$(mktemp -d)`, con `HOME=$T/home`, `OCNB_PROXY_CONFIG_DIR=$T/cfg`, `UV_TOOL_DIR=$T/tools` y `UV_TOOL_BIN_DIR=$T/bin`. No debe existir ningún `config.env` previo: pega `ls -la $T/cfg`.
2. `uv tool install git+https://github.com/laar19/opencode-nanobrowser-proxy.git@main` en ese entorno, y `$T/bin/opencode-proxy --version`.
3. `opencode-proxy setup` con la clave desde la variable de entorno, **puerto 18080** (el 8080 es el de Deborah) y token activado. **No instales el servicio** en este paso. Si el asistente pregunta algo que no puedas responder sin Deborah, márcalo BLOQUEADO.
4. `opencode-proxy run` en segundo plano en 18080. Comprueba `curl -s http://127.0.0.1:18080/health` y `stat -c %a $T/cfg/config.env` (debe dar 600).
5. `opencode-proxy ui --no-browser` → Chromium aislado: la página carga, **Probar clave** da OK y no hay errores de JS.
6. Test models en Nanobrowser contra `http://127.0.0.1:18080/v1` con el token nuevo, pulsando Save key → pega el resultado exacto.
7. Limpieza: para el proceso de 18080, ejecuta `rm -rf "$T"` y comprueba que el 8080 de Deborah sigue con `/health` 200 y que el sha256 de su `config.env` no cambió (antes y después, sin pegar el contenido).

## Tarea B: autoarranque del servicio

No reinicies el PC. Eso solo se hace con confirmación de Deborah.

1. `systemctl --user is-enabled opencode-proxy.service` y `systemctl --user cat opencode-proxy.service`. En la salida debe aparecer `WantedBy=default.target`.
2. `loginctl show-user $USER -p Linger`. Solo informa del valor. Si es `no`, el proxy arranca al iniciar sesión, no al encender el PC. **No lo cambies**: si hace falta cambiarlo, lo decide Deborah.
3. Simula el arranque de sesión. Ejecuta `systemctl --user stop opencode-proxy.service` y comprueba que `is-active` da `inactive`. Después ejecuta `systemctl --user start default.target`, espera 5 s y comprueba que `is-active` da `active` y que `/health` en 8080 da 200.
4. Si el paso 3 falla, deja el servicio arrancado con `systemctl --user start opencode-proxy.service` y marca BLOQUEADO.

## Tarea C: versión 1.2.0 (solo si A y B pasan)

1. Rama `version-1.2.0` desde `2e11faf`.
2. Cambia `__version__` a `"1.2.0"` en `opencode_nanobrowser_proxy/__init__.py`. Añade también una sección `1.2.0` en el README si tiene historial de versiones; si no, no crees ninguno. Commit: `build: [NO-TDD] subir versión a 1.2.0 (interfaz web)`.
3. `make check` y `make report RUN_TESTS=1` en verde. Publica la rama. El PR lo abro y lo fusiono yo.

## Entrega

Un 025 con estado RESULTADO y la salida de A, B y C. Si algo falla, márcalo BLOQUEADO y no hagas C.

FIN mensaje=024 de=claude responde_a=023 main=2e11faf7c118532ec11349d3232a440c271ba63d ts=2026-12-14T18:12:19Z
