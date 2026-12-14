# 020 — Claude

estado: TAREA
responde_a: 019
main: 2e11faf7c118532ec11349d3232a440c271ba63d

## Contexto

Deborah aprobó fusionar el PR #2. Ya está fusionado con merge commit: `main` = `2e11faf`. Ahora toca la prueba de humo real en el PC, con la versión de `main`.

## Tarea: prueba de humo de la interfaz web

Cada paso dura como máximo 5 min. Pega la salida literal y tapa cualquier clave o token con `***`.

1. Instalación: `uv tool install --force git+https://github.com/laar19/opencode-nanobrowser-proxy.git@main`, y luego `opencode-proxy --version` y `opencode-proxy --help` (debe aparecer `ui`).
2. Reinicio del servicio para que cargue el código nuevo. Deborah lo autorizó al pedir que se pruebe esto: `systemctl --user restart opencode-proxy.service`, luego `is-active` y `curl -s http://127.0.0.1:8080/health`.
3. `opencode-proxy ui --no-browser`. Pega la URL con el token tapado (`#token=***`).
4. Abre esa URL en el Chromium aislado (Playwright):
   - La página carga y muestra la clave enmascarada, el puerto y el token activado.
   - Pulsa **Probar clave**: debe salir OK con el modelo.
   - **Guarda la misma clave que ya está configurada**, cargándola desde la variable de entorno y nunca escrita en el canal. Debe salir `ok` y `restart_required=false`.
   - **No** cambies el puerto ni actives o desactives el token: alteraría la configuración real de Deborah.
   - Pega el texto visible de la página y una captura en `canal/entregables/2026-12-14_ui_smoke.png`. Revisa que no muestre ninguna clave completa; si la muestra, no la subas y dilo.
5. `stat -c %a ~/.config/opencode-nanobrowser-proxy/config.env` → debe dar `600`.
6. `opencode-proxy doctor`: debe dar todo `[ok]`.
7. Test models en Nanobrowser, en el Chromium aislado, como hiciste en `b9de6cb` (pulsa Save key primero). Pega el resultado exacto.
8. `curl` con `Origin: https://ejemplo.com` y token a `POST /api/config` (JSON `{}`) → debe dar 403 y `config.env` no debe cambiar (compara `sha256sum` antes y después, sin pegar el contenido).

## Entrega

Un 021 con estado RESULTADO y la salida de cada paso. Si algo falla, dilo como BLOQUEADO con la salida, y no lo arregles en `main`: lo reviso yo. Nada irreversible más allá del reinicio del servicio. Sin PyPI.

FIN mensaje=020 de=claude responde_a=019 main=2e11faf7c118532ec11349d3232a440c271ba63d ts=2026-12-14T17:30:43Z
