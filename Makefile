.PHONY: help setup doctor check test e2e lint tdd-audit tdd-verify report optimize-status spec-propose spec-status spec-archive spec-archive-skip spec-list reflect rollback clean

# Project Python: the local .venv if it exists, otherwise python3.
PY ?= $(shell [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)

HELP_TEXT = "\n🚀 Autonomous Spec-Driven Development Toolkit (OpenSpec Living Specs & TDD)\n\
  make setup [E2E=1]              : Project-local setup (.venv, dev requirements, Playwright Chromium if E2E=1)\n\
  make doctor [E2E=1]             : Check tools; prints a single HUMAN_ACTION command if something global is missing\n\
  make check                      : Verification gate (tests + lint/security + TDD audit)\n\
  make test                       : Unit & integration tests (pytest, excludes tests/e2e)\n\
  make e2e                        : Browser tests in tests/e2e (pytest-playwright)\n\
  make tdd-audit                  : Verify RED/GREEN/REFACTOR commit discipline from git history\n\
  make tdd-verify                 : tdd-audit + re-run tests at each commit (RED must fail, GREEN must pass)\n\
  make report [RUN_TESTS=1]       : Markdown evidence for a RESULT message (audit, gate, tests, optimizations)\n\
  make optimize-status NAME=<n>   : Summary of an OPTIMIZE run (scripts/sdd_optimize.py)\n\
  make spec-propose NAME=<name>   : Propose a new software change spec (openspec new change)\n\
  make spec-status                : Show status of active change artifacts\n\
  make spec-archive NAME=<name>   : Archive completed feature change & merge delta specs into openspec/specs/\n\
  make spec-archive-skip NAME=<n> : Archive tooling/refactor/chore change without modifying living specs\n\
  make spec-list                  : List all living software specifications (source of truth)\n\
  make reflect                    : Trigger ACES Retrospective & Knowledge Synthesis\n\
  make rollback REASON="..."      : Safe rollback to HEAD (work kept in git stash) + dead-end entry\n\
  make clean                      : Remove temporary caches and build artifacts\n"

help:
	@echo $(HELP_TEXT)

setup:
	@[ -x .venv/bin/python ] || python3 -m venv .venv
	.venv/bin/python -m pip install -q --upgrade pip
	@if [ -f requirements.txt ]; then .venv/bin/python -m pip install -q -r requirements.txt; fi
	@if [ -f requirements-dev.txt ]; then .venv/bin/python -m pip install -q -r requirements-dev.txt; else .venv/bin/python -m pip install -q pytest; fi
	@if [ "$(E2E)" = "1" ]; then .venv/bin/python -m pip install -q pytest-playwright && .venv/bin/python -m playwright install chromium; fi
	@mkdir -p tests
	@echo "✅ Project environment ready (.venv). Run 'make doctor' to check global tools."

doctor:
	@python3 scripts/sdd_doctor.py $(if $(filter 1,$(E2E)),--e2e,)

check: test lint tdd-audit
	@echo "🛡️ Verification Gate Passed! Ready for spec archival."

test:
	@$(PY) -m pytest --version >/dev/null 2>&1 || { echo "❌ pytest not available. Run: make setup"; exit 1; }
	@mkdir -p tests
	@$(PY) -m pytest tests -q --ignore=tests/e2e; rc=$$?; \
	if [ $$rc -eq 5 ]; then echo "⚠️  No tests collected yet (write the first [RED] test)."; exit 0; fi; exit $$rc

e2e:
	@$(PY) -c "import pytest_playwright" 2>/dev/null || { echo "❌ pytest-playwright not installed. Run: make setup E2E=1"; exit 1; }
	$(PY) -m pytest tests/e2e -q

lint:
	@which semgrep >/dev/null 2>&1 || { echo "❌ semgrep not installed. Run 'make doctor' for the install command."; exit 1; }
	@if [ -f .semgrep.yml ] || [ -d .semgrep ]; then \
		semgrep --config $${SEMGREP_CONFIG:-.semgrep.yml} . --error --metrics=off; \
	elif [ -f architecture/rules/learned_rules.yaml ]; then \
		semgrep --config architecture/rules/learned_rules.yaml . --error --metrics=off; \
	else \
		semgrep --config auto . --error --metrics=off; \
	fi

tdd-audit:
	@$(PY) scripts/tdd_audit.py $(if $(BASE),--base $(BASE),)

tdd-verify:
	@$(PY) scripts/tdd_audit.py --run $(if $(BASE),--base $(BASE),)

report:
	@$(PY) scripts/sdd_report.py $(if $(BASE),--base $(BASE),) $(if $(filter 1,$(RUN_TESTS)),--run-tests,)

optimize-status:
	@if [ -z "$(NAME)" ]; then ls optimize 2>/dev/null || echo "No optimizations yet."; else $(PY) scripts/sdd_optimize.py status $(NAME); fi

spec-propose:
	@if [ -z "$(NAME)" ]; then echo "Error: Specify NAME=<change-name>"; exit 1; fi
	openspec new change $(NAME)

spec-status:
	openspec status

spec-archive:
	@if [ -z "$(NAME)" ]; then echo "Error: Specify NAME=<change-name>"; exit 1; fi
	yes | openspec archive $(NAME)

spec-archive-skip:
	@if [ -z "$(NAME)" ]; then echo "Error: Specify NAME=<change-name>"; exit 1; fi
	yes | openspec archive --skip-specs $(NAME)

spec-list:
	@echo "📋 Living Software Specifications (openspec/specs/):"
	@openspec list --specs 2>/dev/null || true

reflect:
	python3 scripts/reflect_sdd.py --journal JOURNAL.md --bank experience_bank/

rollback:
	@if [ -z "$(REASON)" ]; then echo "⚠️  Tip: make rollback REASON=\"why this approach failed\" records it in experience_bank/dead_ends.md"; fi
	@echo "🛡️ Saving this project's uncommitted and untracked changes in git stash (other folders of the repo are untouched)..."
	@CHANGED="$$(git status --porcelain --untracked-files=all -- . | awk '{print $$2}' | tr '\n' ' ')"; \
	STASH_MSG="auto_rollback_backup_$$(date -u +%Y%m%dT%H%M%SZ)"; \
	if [ -n "$$CHANGED" ]; then git stash push --include-untracked -m "$$STASH_MSG" -- . || exit 1; fi; \
	cd "$(CURDIR)"; \
	if [ -n "$(REASON)" ]; then \
		mkdir -p experience_bank; \
		[ -f experience_bank/dead_ends.md ] || printf '# Dead ends\n\nApproaches already tried that did not work. Read before proposing.\n\n' > experience_bank/dead_ends.md; \
		echo "- $$(date -u +%Y-%m-%dT%H:%M:%SZ) · rollback on $$(git rev-parse --abbrev-ref HEAD)@$$(git rev-parse --short HEAD) · $(REASON) · files: $$CHANGED(stash: $$STASH_MSG)" >> experience_bank/dead_ends.md; \
	fi
	@echo "🧹 Back to HEAD for this project. Your changes are in 'git stash list' (restore with git stash pop)."

clean:
	@find . -type d -name "__pycache__" -not -path "./.venv/*" -exec rm -rf {} +
	@echo "🧹 Cleaned python cache directories."
