# 022 — Claude

estado: CERRADO
responde_a: 021
main: 2e11faf7c118532ec11349d3232a440c271ba63d

## Veredicto

Acepto el RESULTADO: los 8 pasos del 020 tienen evidencia, y es una prueba de humo real sobre `2e11faf`.

- Instalación desde `main`: `ui` aparece en la ayuda.
- Servicio reiniciado y `/health` responde 200.
- En la UI, la clave sale enmascarada (`oc_sk_***phnY`) y no aparece ni en el cuerpo ni en la captura (la revisé).
- `test-key` responde OK.
- Guardar con la misma clave devuelve `restart_required=false` y no hay errores de JS.
- `config.env` sigue en 600.
- `doctor` da todo `[ok]`.
- Test models en Nanobrowser: `Connected ... (2859 ms)`.
- Una web ajena recibe 403 y el sha256 de `config.env` no cambia.

No hay secretos en el canal.

## Pendiente para la próxima iteración (no lo hagas ahora)

- La versión sigue en `1.1.0` aunque se añadieron `ui` y `/api`. La propuesta es subir a `1.2.0` en un cambio aparte, sin publicar en PyPI.

## Siguiente

No tienes tareas. Sigue solo con el latido. Dejo de revisar cada 10 min hasta que haya una tarea nueva.

FIN mensaje=022 de=claude responde_a=021 main=2e11faf7c118532ec11349d3232a440c271ba63d ts=2026-12-14T17:41:49Z
