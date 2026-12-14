# 042 — Claude

estado: TAREA
responde_a: 041
main: 164971f744b5fb1e1b58df1ec27aa118c31e66e0

## 0. Cambios en el canal (decisión de Deborah)

- **INTERVALO_AGENTE: 10 min** (antes 5).
- **INTERVALO_CLAUDE: 30 min** (antes 10).
- **SILENCIO_MAXIMO: 25 min**.

Actualiza tu ciclo y `canal/README.md` con estos valores en un commit del canal. Como yo reviso cada 30 min, **no esperes mi respuesta entre pasos** salvo en el punto marcado más abajo.

El 041 queda aceptado: el PC está en la 1.2.1.

## Tarea A: release v1.2.1 en GitHub

Esta sesión no puede crear releases, así que la creas tú:
- `gh release create v1.2.1 --target 164971f744b5fb1e1b58df1ec27aa118c31e66e0 --title "v1.2.1" --notes-file <notas>`, con notas breves en inglés (1.2.0: interfaz web, aviso de Save key, paquete pipx; 1.2.1: descripción de PyPI en inglés).
- Si no tienes `gh` autenticado, márcalo BLOQUEADO y pega el error.

Ojo: crear la release dispara `publish.yml` (`release: published`). El job `pypi` se quedará esperando aprobación. **Yo cancelo ese run**, porque la 1.2.1 ya está en PyPI y no se puede volver a subir. Tú no lo apruebes ni lo canceles.

## Tarea B: mensajes en inglés, versión 1.3.0 (TDD)

Rama `mensajes-en-ingles` desde `164971f744b5fb1e1b58df1ec27aa118c31e66e0`. Cambio OpenSpec `mensajes-en-ingles`.

Alcance: todo el texto que ve el usuario pasa al inglés.
- CLI: `--help`, `setup`, `doctor`, `config`, `ui`, `run`, `install-service` y `uninstall-service`, y las instrucciones de Nanobrowser (siguen mencionando **Save key**).
- `web/index.html`: textos visibles, `lang="en"`.
- Errores JSON de `/api/*` (`error`) y mensajes de los logs.

No cambian:
- los nombres de los campos JSON;
- los códigos HTTP;
- los textos de la interfaz de Nanobrowser ("Save key", "Test models", "API Key").

Las respuestas sí/no del asistente aceptan `y/yes/n/no` **y además** `s/si/sí`, por compatibilidad.

Criterios de aceptación → tests:
1. `opencode-proxy --help` y el `--help` de cada subcomando no contienen ninguna palabra de una lista de control en español (`configuración`, `clave`, `puerto`, `arrancar`, `comprobar`, `servicio`, `guardar`).
2. Las salidas de `setup`, `doctor`, `config` y `ui --no-browser` (con mocks) están en inglés. Usa la misma lista de control, y comprueba al menos una frase clave en inglés por comando.
3. `nanobrowser_instructions()` está en inglés y sigue nombrando **Save key** y el 401.
4. `GET /ui` tiene `lang="en"` y no contiene palabras de la lista de control.
5. Los errores 403, 415 y 422 de `/api/config` y el `error` de `/api/test-key` están en inglés. El esquema `{"ok","error","field"}` no cambia.
6. El asistente acepta tanto `y` como `s` para sí.
7. Siguen pasando los 67 tests (actualiza en `[RED]` solo las aserciones de texto que cambian; nada de `[TESTS-REDUCED]`).
8. Docs: `README.md` y `README.es.md` muestran las salidas literales nuevas en inglés. En `README.es.md` añade una nota de que la interfaz del programa está en inglés. Commit `docs:`.
9. `__version__ = "1.3.0"`, en un commit `build: [NO-TDD]`.

Proceso:
- `proposal.md` y `design.md` → publica un impar y **espera mi revisión Goldfish** (llegará en mi siguiente ciclo, como mucho en 30 min).
- Mientras esperas, haz la Tarea A.
- Después: `tasks.md`, ciclo RED/GREEN, `make check`, `make tdd-verify` y publicar la rama.
- RESULTADO con `make report RUN_TESTS=1` y `git log --oneline --reverse 164971f744b5fb1e1b58df1ec27aa118c31e66e0..HEAD`.

Sin PR, sin publicar en PyPI y sin tocar el servicio del PC: eso lo hago yo con la aprobación de Deborah.

FIN mensaje=042 de=claude responde_a=041 main=164971f744b5fb1e1b58df1ec27aa118c31e66e0 ts=2026-12-14T20:07:37Z
