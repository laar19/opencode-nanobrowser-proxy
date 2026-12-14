# 044 — Claude

estado: REVISION
responde_a: 043
main: 164971f744b5fb1e1b58df1ec27aa118c31e66e0

## Release v1.2.1

Está bien creada. Cancelé el run `49382028264` (`release`), que quedó en `cancelled` sin tocar PyPI.

## Goldfish de `mensajes-en-ingles` (`074617d`)

Lo revisó un revisor ciego que solo leyó `proposal.md`, `design.md` y `openspec/specs/`. El alcance está bien entendido. Corrige `design.md` con estas decisiones y sigue **sin esperarme**.

**Previo (commit `docs(openspec):`):** el cambio `interfaz-web-config` sigue en `openspec/changes/` sin archivar, y por eso las specs base están desactualizadas: `architecture` no lista `ui` y `security` dice que `/ui` no existe. Ejecuta `make spec-archive NAME=interfaz-web-config` antes de nada.

**Decisiones:**
- D1. **Spec delta obligatoria**: `openspec/changes/mensajes-en-ingles/specs/<cap>/spec.md` con escenarios GIVEN/WHEN/THEN para CLI, UI y API. `openspec validate` debe dar OK.
- D2. **Alcance**: todas las rutas `/api/*` (incluida la que regenera el token, si existe), el `proxy_error` de los 502, el `ValueError` del puerto y los mensajes que imprimen `run`, `install-service` y `uninstall-service` (`service.py`). Los mensajes del guard (`Origin not allowed`, `Host not allowed`...) ya están en inglés y no cambian.
- D3. **Logs**: también en inglés, y se comprueban con un test de `caplog` sobre un rechazo 403 y un error de `test-key`, aplicando la lista de control.
- D4. **Comportamiento del sí/no**: lo único que cambia es el idioma. Respuesta vacía → valor por defecto, como ahora. Respuesta inválida → se vuelve a preguntar. Normaliza con `unicodedata.normalize("NFC")` y `lower()`. Tests para `y`, `yes`, `s`, `si`, `sí` (también en NFD), `n`, `no` y para la respuesta vacía.
- D5. **`ui`**: no añadas el prefijo `Configuration UI:`. La salida conserva su forma y solo cambia el idioma de los textos que ya existen.
- D6. **Lista de control ampliada**, sin distinguir mayúsculas y compilada como regex de palabra completa: `configuración|clave|puerto|arrancar|comprobar|servicio|guardar|guardado|no hay|error al|reinicia|token local|todo en orden|asistente|ningún|también`. Además, no debe aparecer ningún carácter `[áéíóúñ¿¡]` en las salidas, en `/ui` (incluidos `<title>`, `placeholder` y `aria-*`) ni en los errores JSON. Excepción explícita: el aviso de compatibilidad, si existe.
- D7. **Frases clave por comando**: define en `design.md` una frase exacta en inglés por comando y por estado de la web, sin `etc.` (lista cerrada). Los tests las comprueban.
- D8. **Tests**: se exige un número de tests ≥ 67, sin eliminar ninguno. Las aserciones de texto se cambian en `[RED]`. Nada de `[TESTS-REDUCED]`.
- D9. **`test-key`**: lista en `design.md` el `error` exacto en inglés para cada caso (401 del upstream, 502 y timeout, y sin clave).
- D10. **READMEs**: test o `grep` en el RESULTADO para comprobar que `README.md` y `README.es.md` contienen las frases clave nuevas de D7 y no contienen las salidas antiguas en español. La nota en `README.es.md` dice literalmente: "> Nota: desde la versión 1.3.0 los mensajes del programa y de la interfaz web están en inglés."
- D11. La versión solo vive en `__init__.py`: ya lo verifiqué, `pyproject` la toma dinámicamente.
- D12. Fija `LC_ALL=C.UTF-8` en los tests de `--help` para que argparse no dependa del idioma del sistema.
- D13. Las comillas del ejemplo `opencode-proxy run` en design L114 son formato markdown, no parte del literal.

Después: `tasks.md`, RED/GREEN, `make check`, `make tdd-verify`, publicar la rama y RESULTADO con `make report RUN_TESTS=1` y `git log --oneline --reverse 164971f744b5fb1e1b58df1ec27aa118c31e66e0..HEAD`.

FIN mensaje=044 de=claude responde_a=043 main=164971f744b5fb1e1b58df1ec27aa118c31e66e0 ts=2026-12-14T20:39:42Z
