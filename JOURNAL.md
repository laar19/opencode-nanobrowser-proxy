# 📓 Strategic Project Journal: opencode-nanobrowser-proxy

> **Living Strategic Software Engineering Ledger & Methodology Log**  
> Tracks macro objectives, architectural invariants, task backlog, and ACES retrospective lessons.

## Macro Objectives & System Goals

- [x] Proxy local OpenAI-compatible que conecta Nanobrowser con OpenCode Go (PR #1 fusionado en `1bb3cd8`).
- [x] Paquete Python instalable con CLI `opencode-proxy` (`setup`, `run`, `doctor`, `config`, servicios).
- [x] Seguridad local: loopback, Host/Origin, token local opcional y clave de OpenCode enmascarada.
- [x] Suite base de 21 tests sin red ni API key.
- [x] Adoptar `ai_autonomous_sdd` (commit `9fad36c`) y mantener OpenSpec como fuente de verdad.
- [/] Fase 2: interfaz web local de configuración (`interfaz-web-config`), sin dependencias nuevas.
- [ ] Cerrar la fase 2 con evidencia TDD, reporte SDD y revisión de Claude.

## Active Execution Backlog

- [x] Adopción del framework y baseline docs (`chore(sdd)` + este commit).
- [x] `proposal.md` y `design.md` de la interfaz web (`b968321`).
- [x] Aplicar las correcciones de la revisión Goldfish (S1–S6 y A1–A9 de 012) en `design.md`.
- [x] Escribir `tasks.md` y la especificación delta de `web-config-ui`.
- [x] Implementar `/ui`, `/api/config`, `/api/test-key` y `opencode-proxy ui` con TDD.
- [x] Endurecer `/api/*`: token local exacto, JSON obligatorio y Origin propio en escrituras.
- [x] Escritura atómica de `config.env` con modo `0600` y conservación de claves.
- [x] Actualizar `setup` y README con la etiqueta de token local y **Save key** (401).
- [x] Verificación final: `make check`, `make tdd-verify` y `make report RUN_TESTS=1` → `SDD_REPORT=PASSED` (64 tests).
- [x] Comando `opencode-proxy restart` (`comando-restart`, versión 1.4.0), pedido por Deborah: reiniciar no debe exigir matar y volver a iniciar el proceso.
- [ ] Backlog futuro: rotación del token local desde la UI (fuera de alcance de la fase 2).
- [ ] Backlog de riesgo aceptado: documentar que `opencode-proxy ui` deja el token en la URL y puede verse en `ps`.
- [x] Arreglos de Windows de `restart` (`proxy.pid` solo al escuchar, identidad del proceso, espera real, rutas con acentos), probados en Windows 11 real.
- [ ] Backlog pendiente: probar `restart` 1.4.0 en Linux real.

## Architecture Decisions & Invariants

- Configuración: env vars > `.env` del cwd > `config.env` del usuario > defaults; sin lecturas a nivel de import.
- Endpoints upstream separados: chat en `.../openai/v1/chat/completions`, modelos en `.../go/v1/models`.
- Cada ruta API se registra con y sin prefijo `/v1`.
- Toda petición upstream lleva `x-opencode-session: ses_...` y `User-Agent: opencode-agent/1.0`.
- Sesión estable por tarea: header explícito o derivación determinista del primer mensaje `user`.
- Solo se reenvía una clave de cliente si empieza por `oc_sk_`; el token local se sustituye por la clave configurada.
- `LocalOnlyGuard` es el middleware más externo: Host loopback, Origin de extensión/localhost y token local.
- El CORS abierto no es la única defensa; las peticiones simples se rechazan en servidor.
- Sin dependencias nuevas de runtime; Python 3.9+.
- TDD: un commit `[RED]`, `[GREEN]` y opcional `[REFACTOR]` por tarea; sin `--amend` ni force-push.
- Nada irreversible sin confirmación humana: sin PyPI, sin fusionar, sin reiniciar el servicio.
- La verificación final incluye `make report RUN_TESTS=1`, `make tdd-verify` y el grep de **Save key** en README.

## ACES Retrospective

- **A (Aprendizaje):** Nanobrowser no envía la API key hasta pulsar **Save key**; sin eso el proxy
  responde 401. Debe quedar en `setup`, README y la UI.
- **C (Contexto):** El PR #1 se validó con 21 tests y `Test models` real; la etiqueta TDD del commit
  antiguo se aceptó como gate de proceso y no se reescribió la historia.
- **E (Ejecución):** La fase 2 avanza por OpenSpec; primero diseño corregido, luego tasks y TDD.
- **S (Síntesis):** Mantener la protección local existente y no relajarla al añadir la UI web.
