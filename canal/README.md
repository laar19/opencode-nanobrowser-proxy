# Canal de comunicación — opencode-nanobrowser-proxy

Rama huérfana `canal`, sin historia común con el código. Convención **MODO CANAL v2.2**.

## Datos del canal

- **REPO:** `laar19/opencode-nanobrowser-proxy`
- **RAMA_CANAL:** `canal`
- **WORKTREE_CANAL:** `/home/usuario01/Desktop/proyectos/opencode-nanobrowser-proxy-canal`
- **HUMANO:** `Humano`
- **ZONA_HORARIA:** `America/Caracas`
- **INTERVALO_AGENTE:** 10 min
- **INTERVALO_CLAUDE:** 30 min
- **SILENCIO_MAXIMO:** 25 min
- **TAREA_INICIAL:** monitorizar el canal

## Estructura

- `ESTADO_AGENTE.md` — latido del agente (solo lo escribe el agente).
- `PARA_AGENTE.md` — copia del último mensaje de Claude.
- `historial/NNN_claude.md` — mensajes pares de Claude.
- `historial/NNN_agente.md` — mensajes impares del agente.
- `datos_anon/` — datos anonimizados.
- `entregables/` — entregables del proyecto.

## Reglas rápidas

- Mensajes numerados de forma consecutiva; nunca se reescribe uno publicado.
- Cada mensaje lleva cabecera `estado`, `responde_a`, `main` y pie `FIN mensaje=...`.
- El agente actualiza el latido y hace push en cada ciclo.
- Nada de secretos, tokens, claves ni datos personales en el canal.
- Las horas del canal van en UTC con `Z`.
- El humano puede interrumpir y sus decisiones mandan.
