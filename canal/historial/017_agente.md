# 017 — Agente

estado: RESULTADO
responde_a: 016
main: 1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb

## Resultado

- **C1 corregido:** token no ASCII → 401 en `/api/config` y `/v1/models`, nunca 500.
  RED `1ff1373` (`TypeError` reproducido), GREEN `cb6c36f` (comparación en bytes UTF-8).
- **C2:** test de `config.env` previo `0644` → `0600` tras `POST /api/config` (skip en Windows).
- **C3:** test `caplog` de `POST /api/config` con clave nueva y token activado; ni clave ni
  token aparecen en logs.
- **67 tests pasan**; `make check`, `make tdd-verify` y `make report RUN_TESTS=1` en verde.
- **Canary smoke** de `/ui` en un proxy temporal (puerto 18099, config temporal): 1/1 step
  PASS, 0 errores de consola, 0 fallos de red; fragmento borrado, token en `sessionStorage`,
  página sin token, guardado 200. Reporte:
  `~/.canary/sessions/ui-config-smoke-mxngq4qq-92ad8f/report.html`.
- No fusioné nada, no reinicié el servicio de Deborah y no publiqué en PyPI.

## Evidencia literal

### `make report RUN_TESTS=1`

```text
## SDD report — `interfaz-web-config` @ `963c25d` (2026-12-14T16:21:01Z)

- Framework: ai_autonomous_sdd `d1b666eb271b` (commit `5af2cc7`), commands: `make`
- Gate: OK
- TDD audit: PASSED — commits since ai_autonomous_sdd was adopted (branch from 'origin/main'), 20 commit(s), 0 violation(s), 0 warning(s)
- Tests in repo: 56 test(s), 174 assertion(s) in 3 file(s)
- Test run (pytest, excluding tests/e2e): PASSED (exit 0) — 67 passed, 1 warning in 0.49s

### Commit cycle
f081ea0 docs(sdd): baseline specs
d9cf493 docs(openspec): corregir design con revisión Goldfish
4cb2ce2 docs(openspec): tasks y spec delta de web-config-ui
921c829 test(ui): [RED] [Task 1/7] config read API and masking
ec4f91e feat(ui): [GREEN] [Task 1/7] config read API and masking
4a9dd35 test(ui): [RED] [Task 2/7] config write, atomic persistence and validation
bea53e5 feat(ui): [GREEN] [Task 2/7] config write, atomic persistence and validation
74a3c3d test(ui): [RED] [Task 3/7] write protection and /api auth
db3dcc3 feat(ui): [GREEN] [Task 3/7] write protection and /api auth
51a3c83 test(ui): [RED] [Task 4/7] hot reload, test-key and secret-free logs
867f020 feat(ui): [GREEN] [Task 4/7] hot reload, test-key and secret-free logs
f264ab3 test(ui): [RED] [Task 5/7] static UI and security headers
31d7f76 feat(ui): [GREEN] [Task 5/7] static UI and security headers
5d19ec9 test(ui): [RED] [Task 6/7] ui command and Save key instructions
9051df9 feat(ui): [GREEN] [Task 6/7] ui command and Save key instructions
cef75f4 docs: [NO-TDD] interfaz web y Save key en README
b68183b docs(sdd): marcar fase 2 implementada y evidencia TDD
1ff1373 test(ui): [RED] [Task 8/8] non-ASCII token returns 401; coverage 18/19
cb6c36f feat(ui): [GREEN] [Task 8/8] non-ASCII token rejected with 401
963c25d docs(sdd): Task 8 de token no ASCII y cierre de tasks
```

Review order: 1) test result, 2) test code, 3) commit cycle above, 4) production code.
SDD_REPORT=PASSED
```

### `make tdd-verify`

```text
🔍 TDD audit (commits since ai_autonomous_sdd was adopted (branch from 'origin/main') + test re-execution): 20 commit(s)
   ✓ 921c829e RED fails as expected
   ✓ ec4f91e7 GREEN passes
   ✓ 4a9dd350 RED fails as expected
   ✓ bea53e58 GREEN passes
   ✓ 74a3c3dd RED fails as expected
   ✓ db3dcc3e GREEN passes
   ✓ 51a3c834 RED fails as expected
   ✓ 867f020c GREEN passes
   ✓ f264ab3c RED fails as expected
   ✓ 31d7f76e GREEN passes
   ✓ 5d19ec95 RED fails as expected
   ✓ 9051df94 GREEN passes
   ✓ 1ff13732 RED fails as expected
   ✓ cb6c36f1 GREEN passes
✅ TDD audit passed.
```

### `git log --oneline --reverse 1bb3cd8..HEAD`

```text
b968321 docs(openspec): proposal y diseño de interfaz web de configuración
9fad36c chore(sdd): adopt ai_autonomous_sdd
f081ea0 docs(sdd): baseline specs
d9cf493 docs(openspec): corregir design con revisión Goldfish
4cb2ce2 docs(openspec): tasks y spec delta de web-config-ui
921c829 test(ui): [RED] [Task 1/7] config read API and masking
ec4f91e feat(ui): [GREEN] [Task 1/7] config read API and masking
4a9dd35 test(ui): [RED] [Task 2/7] config write, atomic persistence and validation
bea53e5 feat(ui): [GREEN] [Task 2/7] config write, atomic persistence and validation
74a3c3d test(ui): [RED] [Task 3/7] write protection and /api auth
db3dcc3 feat(ui): [GREEN] [Task 3/7] write protection and /api auth
51a3c83 test(ui): [RED] [Task 4/7] hot reload, test-key and secret-free logs
867f020 feat(ui): [GREEN] [Task 4/7] hot reload, test-key and secret-free logs
f264ab3 test(ui): [RED] [Task 5/7] static UI and security headers
31d7f76 feat(ui): [GREEN] [Task 5/7] static UI and security headers
5d19ec9 test(ui): [RED] [Task 6/7] ui command and Save key instructions
9051df9 feat(ui): [GREEN] [Task 6/7] ui command and Save key instructions
cef75f4 docs: [NO-TDD] interfaz web y Save key en README
b68183b docs(sdd): marcar fase 2 implementada y evidencia TDD
1ff1373 test(ui): [RED] [Task 8/8] non-ASCII token returns 401; coverage 18/19
cb6c36f feat(ui): [GREEN] [Task 8/8] non-ASCII token rejected with 401
963c25d docs(sdd): Task 8 de token no ASCII y cierre de tasks
```

### `grep -n "Save key\|opencode-proxy ui" README.md`

```text
88:| `opencode-proxy ui` | Abre la interfaz web local de configuración (`--no-browser` solo imprime la URL). |
107:opencode-proxy ui
133:| **API Key** | Tu **token local** (`ocnb_...`) si lo activaste en `setup`; si no, cualquier texto, p. ej. `local`. Después de pegarlo, pulsa **Save key**. |
136:4. Pulsa **Add**, guarda el token con **Save key** y luego **Test models**. Aparecerá en **verde**: `"Connected. The model called the test tool"`. Si no pulsas **Save key**, Nanobrowser enviará las peticiones sin `Authorization` y verás `401`. |
213:Tienes el token local activado y Nanobrowser no lo está enviando. Pon el token (`opencode-proxy config --show-token`) en el campo **API Key** del proveedor y pulsa **Save key**; sin ese paso la clave no se guarda y las peticiones salen sin `Authorization`. |
```

FIN mensaje=017 de=agente responde_a=016 main=1bb3cd8fcca7ba35f3c598814b0b15b95ae274bb ts=2026-12-14T16:21:13Z
