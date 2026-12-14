<!-- ai_autonomous_sdd:begin (managed block: content inside is replaced on upgrade; write your own notes outside it) -->
# 🤖 Claude Operating Instructions (Spec-Driven AI System)

> **Mandatory Operating Protocol for Claude Code / Claude AI Assistant**

The full protocol is imported below and is mandatory:

@AGENTS.md

## Quick Summary of Operating Rules:
1. **Task Execution**: Follow [ai_autonomous_sdd_guide.md](ai_autonomous_sdd_guide.md).
2. **Spec-Driven Development**: Use `openspec new change <name>` for any non-trivial change, maintain [JOURNAL.md](JOURNAL.md), and enforce verification gates (`make check`).
3. **TDD Commit Protocol**: RED → VERIFY RED (commit `[RED]`) → GREEN → VERIFY GREEN (commit `[GREEN]`) → optional REFACTOR (commit `[REFACTOR]`). `make tdd-audit` / `make tdd-verify` prove it from git.
4. **Goldfish Review Gate**: Before writing `tasks.md`, verify `design.md` through an isolated, zero-context review pass (a subagent with no conversation history).
5. **Log Inspection**: Inspect full un-truncated error logs before diagnosing or modifying code.
6. **Human Action**: Never run `sudo` or global installs; hand the user the single `HUMAN_ACTION` command printed by `make doctor`.
7. **ACES Continuous Retrospective**: Run `make reflect` after completing tasks.
8. **Safe Rollback**: Use `make rollback REASON="..."` (keeps work in git stash, records the dead end) instead of destructive cleans.
9. **OPTIMIZE**: Tasks with a metric run `scripts/sdd_optimize.py` (the script decides keep/discard; judge and budget are locked).
10. **Evidence**: Report results with `make report RUN_TESTS=1`; never edit the gate (`tdd_audit`, `sdd_optimize`, `sdd_report`, `optimize/*`).
<!-- ai_autonomous_sdd:end -->
