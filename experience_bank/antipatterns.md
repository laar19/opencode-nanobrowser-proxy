# ⚠️ Project Code Anti-Patterns & Repository Hazards

This file is a living registry of discovered anti-patterns, recurrent bugs, and prohibited coding habits learned through experience in this project.

## Anti-Pattern Registry

### AP-001: Unverified Code Generation (Skipping Tests)
- **Description:** Writing implementation logic before defining test specifications or without running the verification gate.
- **Why It Fails:** Leads to uncaught runtime regressions and broken builds.
- **Prevention:** Always practice TDD and verify with `pytest` / static analysis.

### AP-002: Hardcoded Offsets & Magic Multipliers
- **Description:** Embedding arbitrary static numbers for UI dimensions, timeouts, or batch sizes without deriving them from environment state.
- **Why It Fails:** Causes layout breakage or flaky tests across different environments.
- **Prevention:** Dynamically calculate bounds or read from environment configuration.
