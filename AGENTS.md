# AGENTS.md

Proxy local OpenAI-compatible (FastAPI + httpx) que conecta la extensión Nanobrowser con
OpenCode Go. Se distribuye como paquete de Python con el comando `opencode-proxy`. No hay
frontend, base de datos ni CI.

## Comandos

- `uv run opencode-proxy run` — inicia el proxy en `127.0.0.1:8080`.
- `uv run opencode-proxy setup` / `doctor` / `install-service` / `uninstall-service` / `restart` /
  `config` — ver `opencode_nanobrowser_proxy/cli.py`.
- `uv run --extra test pytest` — suite completa. Los tests mockean httpx: no necesitan red
  ni `OPENCODE_API_KEY`. `pytest-asyncio` está en modo `strict`, así que los tests async
  deben llevar `@pytest.mark.asyncio`.
- `uv run --extra test pytest tests/test_proxy.py::test_session_manager_stability` — un test.
- `uv build` — genera wheel y sdist. No publiques en PyPI sin que lo pida la autora.
- `curl -s http://127.0.0.1:8080/health` — comprobación rápida.
- `docker compose up -d` — requiere `.env`; publica únicamente en `127.0.0.1:8080`.
- No hay lint, formatter, typecheck ni workflows de CI: no inventes comandos para ellos.

## Arquitectura y trampas

- Paquete `opencode_nanobrowser_proxy/`: `app.py` (`create_app(settings)` con todas las
  rutas y el middleware `LocalOnlyGuard`), `config.py` (`load_settings()`), `cli.py`
  (argparse), `checks.py` (prueba de clave y puerto para `setup`/`doctor`), `service.py`
  (systemd / launchd / carpeta de Inicio de Windows), `session_manager.py`.
- En Windows `stop_running()` verifica antes con PowerShell (`Get-CimInstance Win32_Process`
  con salida UTF-8) que el PID de `proxy.pid` es de verdad nuestro proxy; `restart` e
  `install-service` lanzan el lanzador y esperan a que aparezca un `proxy.pid` válido
  (constantes `WINDOWS_*` en `service.py`; los tests las acortan). El `.vbs` se escribe en
  UTF-16 con BOM (Windows Script Host no lee UTF-8 sin BOM). En `install-service` la parada va
  antes de tocar lanzador o registro; en `uninstall-service` el inicio automático se quita
  primero.
- La versión vive solo en `opencode_nanobrowser_proxy/__init__.py` (`__version__`).
- Configuración: env vars > `.env` del cwd > `config.env` del usuario
  (`config.config_dir()`, sobreescribible con `OCNB_PROXY_CONFIG_DIR`, que usan los tests).
  Nada se lee a nivel de import: no vuelvas a variables globales de módulo.
- Los endpoints upstream están separados: chat en
  `.../openai/v1/chat/completions` y modelos en `.../go/v1/models`. No los unifiques.
- Cada ruta se registra dos veces (`/v1/...` y sin prefijo). Mantén ambas.
- Toda petición a OpenCode Go debe llevar `x-opencode-session: ses_...` y
  `User-Agent: opencode-agent/1.0`; sin ellas el upstream responde 400
  `MissingSessionID` o Cloudflare 1010.
- La sesión debe ser estable entre turnos de una misma tarea (prompt caching). Hay tests.
- Solo se reenvía la API key del cliente si empieza por `oc_sk_`; cualquier otra
  (`local`, el token local `PROXY_TOKEN`) se sustituye por la clave configurada.
- Seguridad (`LocalOnlyGuard`, el middleware más externo): Host debe ser loopback
  (o `ALLOWED_HOSTS`), `Origin` debe ser una extensión de navegador, localhost o
  `ALLOWED_ORIGINS`, y si hay `PROXY_TOKEN` se exige en todo salvo `/`, `/health` y
  `OPTIONS`. No vuelvas a `allow_origins=["*"]`: cualquier web podría usar la clave.
  El rechazo debe ser en servidor, no solo vía CORS (las peticiones `text/plain` no
  hacen preflight).
- `GET /v1/models/{id}` devuelve un stub estático; es intencional para "Test models".
- `app.state.http_client` es un `httpx.AsyncClient` por app, cerrado en el `lifespan`;
  los tests lo parchean con `patch.object(app.state.http_client, ...)`.
- `run` escribe `proxy.pid` en la carpeta de configuración solo cuando uvicorn ya escucha
  (escritura atómica: temporal en la misma carpeta y `os.replace`), y lo borra al apagarse
  solo si sigue conteniendo su propio PID. Un arranque que no puede usar el puerto no lo crea
  ni modifica el de otro proceso. `uninstall-service` y `restart` lo usan para detener el
  proceso en Windows. Los tests nunca tocan el equipo real: `tests/conftest.py` aísla
  HOME/USERPROFILE/APPDATA/XDG_CONFIG_HOME y hace fallar `wscript.exe`, `reg`, `systemctl`,
  `launchctl` y `powershell`.
- Los servicios ejecutan `sys.executable -m opencode_nanobrowser_proxy run`, es decir, el
  Python del entorno de pipx/uv donde se instaló.
- Dependencias runtime solo en `pyproject.toml`; tras cambiarlas, `uv lock`.
- El código debe funcionar en Python 3.9+ (evita `X | Y`, `match`, etc.).

<!-- ai_autonomous_sdd:begin (managed block: content inside is replaced on upgrade; write your own notes outside it) -->
# 🚀 AI Software Engineering System Operating Instructions
> **Mandatory Operating Protocol for Autonomous Software Engineering Assistants (Antigravity, OpenCode, Aider, Claude, Cursor, Windsurf, Copilot).**

You MUST act as an autonomous **Software Engineering Supervisor & Builder** following the Spec-Driven Development methodology defined in `ai_autonomous_sdd_guide.md`.

---

## 🎯 THE 8 UNIVERSAL USER INTERACTION MODES & OPERATING PROTOCOLS

You MUST handle any of the following 8 user requests seamlessly:

1. **Understand the Project ("Understand the project"):**  
   Read `HUMAN_LEARNING_GUIDE.md`, `openspec/specs/architecture/spec.md`, and `JOURNAL.md`. Explain project purpose, core architecture, Mermaid visual diagrams, key components, and quick-start instructions in plain English.

2. **Understand Project Status ("Understand the project's current status"):**  
   Audit `./JOURNAL.md`, `openspec/specs/`, and active OpenSpec changes (`openspec status`). Summarize baseline metrics, completed milestones `[x]`, active task `[/]`, and pending backlog `[ ]`.

3. **Ask Questions About Project ("Ask questions about the project"):**  
   Answer technical, architectural, or functional questions accurately in plain English. Query codebase ASTs, `openspec/specs/`, `HUMAN_LEARNING_GUIDE.md`, and `experience_bank/lessons_learned.json`, citing exact line numbers and symbols.

4. **Check Project Tasks ("Check project tasks"):**  
   List active tasks from `./JOURNAL.md` and OpenSpec `tasks.md`, categorized by status: `[x]` Completed, `[/]` IN_PROGRESS, `[ ]` PENDING, and `[!]` BLOCKED/FAILED.

5. **Continue Pending Tasks ("Continue with pending project tasks"):**  
   Identify the next logical pending task `[ ]` in `./JOURNAL.md` or active OpenSpec change spec. Execute implementation in an isolated Git branch/worktree, run verification gates (`make check`), update task status to `[x]`, and archive completed change specs (`make spec-archive` or `make spec-archive-skip`).

6. **Update Project Tasks ("Update project tasks"):**  
   Modify task statuses, add new feature/maintenance goals, resolve blockers `[!]`, or refine task breakdowns in `./JOURNAL.md` and `tasks.md`.

7. **Chat About Project ("Chat about the project"):**  
   Engage in flexible, conversational pair programming, architectural brainstorming, and design alignment. Do NOT force spec creation boilerplate when the user simply wants to chat or brainstorm ideas.

8. **Log User Insights ("Log insights gained from conversations with users"):**  
   Whenever user interaction reveals domain constraints, user preferences, design decisions, or feedback, immediately record them in `HUMAN_LEARNING_GUIDE.md` under **Human Learning & User Insights Log** and update `experience_bank/lessons_learned.json`.

---

## ⚡ Default Operating Protocol for Software Engineering Tasks

1. **MANDATORY LOG & TRACEBACK INSPECTION BEFORE BUGFIXES:**  
   When fixing code errors or failed tests, inspect full un-truncated runtime error tracebacks BEFORE modifying code.

2. **AUTOMATIC CODEBASE & EXPERIENCE EXPLORATION:**  
   Scan repository code, AST dependencies, `openspec/specs/`, `HUMAN_LEARNING_GUIDE.md`, existing tests, `JOURNAL.md`, and `experience_bank/lessons_learned.json` BEFORE writing proposals or specs.

3. **STRATEGIC ROADMAP MANAGEMENT (`JOURNAL.md`):**  
   Maintain a living strategic project ledger at `./JOURNAL.md`. Automatically create, prioritize, update, and adapt macro-goals (`[x]`, `[/]`, `[ ]`, `[!]`), including proactively injected refactoring/maintenance tasks derived from learned experience.

4. **LIVING SOFTWARE SPECIFICATIONS (`openspec/specs/` AS SOURCE OF TRUTH):**  
   Maintain `openspec/specs/` as the living ground truth of the software system across 4 core pillars:
   - `openspec/specs/architecture/spec.md`: Subsystem boundaries, layering rules, dependency contracts, design patterns.
   - `openspec/specs/api/spec.md`: Endpoints, payload contracts, envelope formats, HTTP/gRPC status codes.
   - `openspec/specs/data_models/spec.md`: Domain entities, database schemas, validation invariants.
   - `openspec/specs/security/spec.md`: AuthN/AuthZ, input sanitization, credential protection, compliance rules.
   - **Clean Archival Separation:**
     - Feature changes: `make spec-archive NAME=<name>` (`yes | openspec archive $(NAME)`) merges spec deltas into `openspec/specs/`.
     - Tooling / Refactor / Chore changes: `make spec-archive-skip NAME=<name>` (`yes | openspec archive --skip-specs $(NAME)`) archives change history without cluttering living specs.
     - Inspect specs: `make spec-list` (`openspec list --specs`).

5. **OPENSPEC EXECUTION & EXPERIENTIAL REFLECTION LOOP:**  
   - Create change spec: `make spec-propose NAME=<name>` (`openspec new change <name>`).
   - Query past experience: Scan `experience_bank/lessons_learned.json` and `experience_bank/antipatterns.md`.
   - Proactive Documentation / Web Search: If using third-party APIs or facing library deprecations, search official documentation using `search_web` and `read_url_content`.
   - **Goldfish Review Gate (Zero-Context Blind Review):** Before decomposing `design.md` into `tasks.md`, launch an isolated subagent or clean turn with zero conversational history. It reads ONLY `proposal.md`, `design.md`, and living specs in `openspec/specs/`, and explains back the architecture, interfaces, and state boundaries. If it identifies ambiguities, unstated assumptions, or missing acceptance criteria, the author agent MUST revise `design.md` before generating `tasks.md`.
   - Concurrency Isolation: Implement parallel feature tasks in isolated Git worktrees (`git worktree add -b feat-XXX ...`) or subagents (`invoke_subagent` with `Workspace: 'branch'`).
   - Implement every task with the **TDD Commit Protocol** (section 8 below) and run the verification gate (`make check`: `pytest` + `semgrep` + `tdd-audit`, with strictly propagated exit codes).
   - Safe Rollback: If an attempt fails, use `make rollback REASON="<why>"` (preserves uncommitted changes into git stash and records the dead end) instead of destructive `git clean -fd`.
   - Post-Task Reflection: Run `make reflect` to synthesize lessons into `experience_bank/lessons_learned.json`.
   - Auto-Rule Synthesis: Generate static Semgrep rules in `architecture/rules/learned_rules.yaml` if a bug pattern repeats $\ge 2$ times.

6. **DEPENDENCY GRAPH & BLOCKER RESOLUTION:**  
   Declare prerequisites in `tasks.md`. Downstream tasks MUST remain `[BLOCKED]` until prerequisite tasks are completed.

7. **DYNAMIC MULTI-MODEL DELEGATION & ESCALATION PROTOCOL:**  
   - **Model Tiering**: Assign model tiers based on task complexity to optimize token usage:
     - `REASONING_POWER` (`Model: 'pro'`): Use for Planning, OpenSpec generation (`proposal.md`, `spec.md`), Architecture alignment, and Root-Cause Debugging.
     - `BALANCED_WORKER` (`Model: 'flash'`): Use for Task Execution from `tasks.md`, Code Editing, Function Refactoring, and Unit Test writing.
     - `FAST_VERIFIER` (`Model: 'flash_lite'`): Use for Log Inspection, Formatting, Linting, and Checkbox status updates.
   - **Automated Failure Escalation**: If a worker task on `BALANCED_WORKER` fails verification twice ($N \ge 2$), escalate the retry attempt to `REASONING_POWER` with the complete failure stack trace.
   - **Future-Proof Re-Tiering**: Query or re-tier models via `python3 scripts/model_router.py` or `model_tier_registry.json` when new AI model generations emerge.

8. **TDD COMMIT PROTOCOL (EVIDENCE IN GIT, ONE TASK AT A TIME):**  
   Work on the task branch/worktree, never directly on the base branch. For each task in `tasks.md`:
   1. 🔴 **RED** – Write the smallest test(s) that express the next behavior. Touch ONLY test files (`tests/`, `test_*.py`, `*.spec.ts`...).
   2. 🔍 **VERIFY RED** – Run them and watch them fail **for the right reason**: an assertion failure (an import error is acceptable only if the module/function does not exist yet). Then commit:  
      `git commit -m "test(<scope>): [RED] [Task X/N] <expected behavior>"`
   3. 🟢 **GREEN** – Write the minimum production code to pass. Do NOT edit tests in this step.
   4. 🔍 **VERIFY GREEN** – Run the full suite (`make test`) and see it pass. Commit:  
      `git commit -m "feat(<scope>): [GREEN] [Task X/N] <what was implemented>"`
   5. 🔵 **REFACTOR (optional)** – Clean up with the suite green, re-run `make test`, commit:  
      `git commit -m "refactor(<scope>): [REFACTOR] [Task X/N] <cleanup>"`
   - Commits that change production code outside this cycle are rejected by `make tdd-audit`. Generated code, migrations-like artifacts or emergency hotfixes may use `[NO-TDD] <reason>` in the subject; they are flagged for human review.
   - Docs, specs, `JOURNAL.md` and build/config files need no tag (`docs:`, `chore:`, `build:`).
   - Browser/UI behavior: put Playwright tests under `tests/e2e/` (`pytest-playwright`) and run them with `make e2e`. They follow the same RED/GREEN cycle.
   - Before declaring a change done: `make check` (includes `tdd-audit`) and `make tdd-verify` (re-runs the tests at every RED/GREEN commit to prove RED failed and GREEN passed).
   - Merge task branches with a merge commit or rebase, **never squash**: squashing destroys the evidence.
   - Human review order to report at the end: 1) test output, 2) test code, 3) `git log --oneline --reverse` of the cycle, 4) production code.

9. **ENVIRONMENT & HUMAN-ACTION RULE:**  
   - Run `make doctor` at the start of a session or when a tool is missing. Project-local setup (`make setup`: `.venv`, pip packages, Playwright browsers) you may run yourself.
   - NEVER run `sudo`, global package installs, or change global git config yourself. When `make doctor` prints `HUMAN_ACTION: <command>`, give the user exactly that single command in one code block, explain in one line what it installs, and wait for confirmation before re-running `make doctor`. Meanwhile continue with work that does not need the missing tool (reading code, drafting specs).
   - Never commit secrets: keep `.env` and credentials out of git (`.gitignore` is managed by the framework). Stage files explicitly instead of `git add .` when untracked files you did not create are present.

   - **Locked evaluator:** never edit `scripts/tdd_audit.py`, `scripts/sdd_optimize.py`, `scripts/sdd_report.py`, `optimize/<name>/` (judges) or the `check`/`test` targets to make something pass. Outside `[RED]`, never reduce the number of tests or assertions; if a reduction is truly needed (e.g. merging into a parametrized test), the subject must say `[TESTS-REDUCED] <reason>` and it is reported for review. `make tdd-audit` enforces all of this.

   **OPTIMIZE phase (only when a task declares a metric, after its GREEN):** e.g. `Metric: p95_ms, lower, min_delta=5%, paths=src/search.py, budget=15`.
   1. Create the judge once: `python3 scripts/sdd_optimize.py init <name> --metric <m> --direction lower|higher --bench "<command printing METRIC=<number>>" --paths "<editable paths>" --min-delta 0.05 --budget 15 --timeout 240`, commit `optimize/<name>/` as `docs(optimize): judge <name>`, then `python3 scripts/sdd_optimize.py baseline <name>`.
   2. Loop, ONE experiment per call: read `experience_bank/dead_ends.md` and `optimize/<name>/results.tsv`, edit only the allowed paths, then run `python3 scripts/sdd_optimize.py step <name> -m "<hypothesis>"`. The SCRIPT runs the tests and the benchmark and decides `keep` / `simplify` (it commits `[OPTIMIZE]`) or `discard` / `crash` / `rejected` (it reverts your edit and saves it as a patch). Do not argue with or re-run around its verdict.
   3. Stop at `BUDGET_EXHAUSTED` (exit 3). On `JUDGE_CHANGED` (exit 4) restore the judge. On `JUDGE_TOO_NOISY` (exit 5) the benchmark is not steady enough to tell gains from noise: create a NEW judge (`init <name>-v2`) with a steadier benchmark or a larger `--min-delta` (judges are never edited). A new judge or a larger budget needs the human's approval (`baseline --force`).
   - Timing benchmarks must stay above the noise even after big gains: repeat the workload until a minimum time has elapsed and report the time per call, e.g. `n=0; t0=perf_counter(); while perf_counter()-t0 < 0.5: work(); n+=1` → `print(f"METRIC={(perf_counter()-t0)/n*1000:.4f}")`.
   4. Commit the bookkeeping as `docs(optimize): results <name>` (`results.tsv`, `discarded/`, `dead_ends.md`) and report `make optimize-status NAME=<name>`.
   - Prefer simpler code: at equal metric, removing code is a win (`simplify`).

10. **FRAMEWORK UPGRADES:**  
   The framework version is recorded in `.sdd/framework.json`. To upgrade, re-run the framework's `scripts/sdd_adopt.py <project>`; it is idempotent and never overwrites `JOURNAL.md`, specs, experience banks or files you edited outside the managed blocks.

11. **DEAD ENDS (DON'T REPEAT FAILED APPROACHES):**  
   Read `experience_bank/dead_ends.md` before writing a proposal, a design or an optimization hypothesis. When you abandon an attempt, use `make rollback REASON="<why it failed>"` (your work is kept in `git stash` and the reason is recorded). Discarded optimization experiments are recorded automatically.

12. **WORKING UNDER A COORDINATOR (executor ↔ reviewer channel):**  
   If the human runs you as the executor and another AI as coordinator/reviewer (e.g. messages exchanged through a git branch), these rules are added to the channel's own protocol:
   - Evidence, not claims: every RESULT message includes the verbatim output of `make report RUN_TESTS=1` (or write it with `python3 scripts/sdd_report.py --run-tests --out <channel>/entregables/<task>_report.md`). The last line `SDD_REPORT=PASSED|FAILED` is the verdict; never summarize it differently.
   - Global tools missing: post a message waiting for the human with exactly the `HUMAN_ACTION:` line from `make doctor`; keep working on what does not need it.
   - Long work: one `sdd_optimize.py step` (or one task phase) per cycle, every command bounded by `--timeout`; progress goes to `logs/*.progreso` (one line per experiment, UTC). Never use cron, timers or background watchers.
   - Nothing irreversible: the framework keeps abandoned work in `git stash` and discarded experiments as patches. Never `git reset` to older commits, `git clean`, force-push, rewrite published history or delete branches without the human's approval.
   - Judges, budgets and acceptance criteria come from the coordinator's messages or the human; you never relax them yourself.
   - For the coordinator/reviewer: the project's own copy of the gate is under the executor's control, so it cannot certify itself. Verify independently from the FRAMEWORK copy (e.g. in your own sandbox clone): `python3 <framework>/ai_autonomous_sdd/templates/sdd_project_bootstrap/scripts/sdd_report.py --repo <project clone>` — it also compares the project's gate with that trusted copy. Add `--run-tests` only in an isolated environment (it executes project code).

---
*Never bypass this protocol during software engineering tasks.*
<!-- ai_autonomous_sdd:end -->
