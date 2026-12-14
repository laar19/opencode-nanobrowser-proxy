# 🚀 Autonomous Spec-Driven Development (SDD) Guide
## The "Human Proxy" Supervisor Pattern with Git Isolation & Auto-Rollback

> [!NOTE]
> **Definitive Blueprint for Autonomous AI Software Engineering.**  
> This methodology eliminates "vibe coding", context loss, broken code, and git conflicts by combining **Spec-Driven Development (OpenSpec)**, an **AI Supervisor ("Human Proxy")**, **Git Worktree Isolation**, and **Automated Verification Gates**.

---

### 1. The Core Architecture (The 4 Pillars)

```
                       ┌─────────────────────────────────────────┐
                       │   👤 Developer High-Level Goal Prompt    │
                       └────────────────────┬────────────────────┘
                                            │
                                            ▼
                       ┌─────────────────────────────────────────┐
                       │   🤖 Pillar 1: Human Proxy Supervisor   │
                       │   (Explores repo -> Updates JOURNAL.md) │
                       └────────────────────┬────────────────────┘
                                            │
                                            ▼
                       ┌─────────────────────────────────────────┐
                       │   📓 Pillar 2: Living JOURNAL.md        │
                       │   (Strategic Macro-Plan & Prioritization)│
                       └────────────────────┬────────────────────┘
                                            │
               ┌────────────────────────────┼────────────────────────────┐
               ▼                            ▼                            ▼
   ┌───────────────────────┐    ┌───────────────────────┐    ┌───────────────────────┐
   │ Pillar 3: OpenSpec    │    │ Pillar 3: OpenSpec    │    │ Pillar 3: OpenSpec    │
   │ Sub-Goal 1 Spec       │    │ Sub-Goal 2 Spec       │    │ Sub-Goal 3 Spec       │
   └───────────┬───────────┘    └───────────┬───────────┘    └───────────┬───────────┘
               │                            │                            │
               ▼                            ▼                            ▼
   ┌───────────────────────┐    ┌───────────────────────┐    ┌───────────────────────┐
   │ Pillar 4: Worker 1    │    │ Pillar 4: Worker 2    │    │ Pillar 4: Worker 3    │
   │ (Git Worktree / Branch)│   │ (Git Worktree / Branch)│   │ (Git Worktree / Branch)│
   └───────────┬───────────┘    └───────────┬───────────┘    └───────────┬───────────┘
               │                            │                            │
               └────────────────────────────┼────────────────────────────┘
                                            │
                                            ▼
                       ┌─────────────────────────────────────────┐
                       │   🛡️ Verification & Auto-Rollback Gate  │
                       │   (Tests + Semgrep + Trivy + Rollback)  │
                       └────────────────────┬────────────────────┘
                                            │
                                            ▼
                       ┌─────────────────────────────────────────┐
                       │  📦 Commit, Archive & Update JOURNAL.md │
                       └─────────────────────────────────────────┘
```

---

## 2. Solving Critical AI Coding Problems

| Problem | Root Cause | Architectural Solution |
| :--- | :--- | :--- |
| **1. Strategic Prioritization Loss** | AI jumps into coding without understanding macro-dependencies. | **Living `JOURNAL.md` Backlog:** On-disk strategic roadmap at project root (`./JOURNAL.md`) prioritizing core objectives before secondary polish. |
| **2. Context Loss / AI Forgetting** | Conversation history exceeds LLM context window limits. | **Disk Persistence & 1-Subgoal Contexts:** Save delta sub-goals on disk (`tasks.md`). Each sub-goal runs in a fresh, isolated worker context. |
| **3. Code Conflicts & Overwriting** | Multiple tasks/agents editing the same files concurrently. | **Git Worktree Isolation & File Boundaries:** Run every sub-goal in an isolated Git branch (`git worktree`). Enforce strict file boundaries in `design.md`. |
| **4. Architectural Drift & Regressions** | AI violates layer boundaries or introduces broken code. | **`architecture/` Folder & Auto-Rollback:** Store Semgrep rules and ADR docs in `architecture/`. Automatically run tests and execute `git reset --hard` on failure. |

---

## 3. Tool Responsibilities Matrix

| Layer | Tool | Role & Responsibility |
| :--- | :--- | :--- |
| 🧠 **Supervisor ("Human Proxy")** | **Antigravity / OpenCode** | Explores codebase, creates/adapts `JOURNAL.md` strategic plan, generates specs, and manages worker execution. |
| 📓 **Strategic Macro-Plan** | **`JOURNAL.md`** | Living, persistent single source of truth at project root for macro-objectives, priorities, and status tracking. |
| 📋 **Specification & Delta Specs** | **OpenSpec** | Generates durable `proposal.md`, `design.md`, and `tasks.md` on disk. Defines file ownership boundaries per delta. |
| 🏛️ **System Architecture & Docs** | **`architecture/`** | Houses executable rules (`architecture/rules/`), decision records (`architecture/docs/`), and diagrams (`architecture/diagrams/`). |
| 🔌 **Infrastructure & Routing** | **LiteLLM** | Universal proxy routing model calls (Claude, OpenAI, Ollama) across all tools through one config. |
| ⚡ **Isolated Code Builders** | **OpenCode / Aider** | Executes code changes inside isolated Git worktrees/branches. Aider provides auto-commit and auto-rollback capabilities. |
| 🔍 **Architectural Enforcement** | **Semgrep** | Validates worker agents against rules in `architecture/rules/` (e.g., "no raw SQL in UI components"). |
| 🛡️ **Security Scanning** | **Trivy / gitleaks** | Automatically scans for vulnerable dependencies, container risks, and committed API keys. |
| 🤖 **Pull Request Auditor** | **PR-Agent** | Self-hostable AI PR reviewer that audits changes against OpenSpec guidelines before final merge. |

---

## 4. Step-by-Step Autonomous Lifecycle

### Step 0: Automated Codebase Exploration (`openspec explore`)
Before creating any plans or specs, the Supervisor Agent scans the codebase:
```bash
openspec explore
```
It indexes existing framework patterns, folder structures, database schemas, AST dependencies, and style rules.

---

### Step 1: Strategic Planning & Journal Creation (`JOURNAL.md`)
The Supervisor Agent creates or updates `./JOURNAL.md` at the project root as the **single source of truth** for high-level macro-objectives.

#### Example `./JOURNAL.md` Format:
```markdown
# 📓 Project Strategic Journal: Multi-Agent Robotic Swarm Shape Formation (GNNs)

## Macro Objectives & Prioritization
- Core Objective 1: Mathematical specifications & GNN message passing
- Core Objective 2: Digital twin simulation & Gymnasium environment
- Core Objective 3: Reinforcement learning MDP training loop
- Secondary Objective 4: Metrics collection & analysis report

## Active Execution Backlog
- [x] Task 1: Define mathematical specifications for GNN message-passing and reward functions (Completed at 10:05:12)
- [/] Task 2: Configure digital twin simulation constraints and Gymnasium environment parameters (IN_PROGRESS - Sub-Agent #1)
- [ ] Task 3: Develop the reinforcement learning training loop and Markov Decision Process (MDP) scripts (PENDING)
- [!] Task 4: Execute the simulation and aggregate performance metrics (FAILED - Retrying attempt 1/3)
- [ ] Task 5: Generate the final analysis report and validate research data (PENDING)
```

The AI autonomously updates and adapts `JOURNAL.md` as work progresses or requirements evolve.

---

### Step 2: System Architecture Documentation (`architecture/`)
The Supervisor Agent establishes the `architecture/` directory to house executable rules and documentation:

```text
architecture/
├── rules/             # Executable Semgrep & fitness rules (e.g., no-direct-db-bypass.yaml)
├── docs/              # Architectural Decision Records (ADRs) (e.g., ADR-001-gnn-message-passing.md)
└── diagrams/          # System design diagrams (Mermaid flowcharts & sequence diagrams)
```

---

### Step 3: Automated Spec, Semgrep Rule & Test Suite Generation
The Supervisor Agent takes the next prioritized task from `JOURNAL.md` and generates disk-backed OpenSpec files (`openspec propose`):
- `openspec/changes/<change-id>/proposal.md`
- `openspec/changes/<change-id>/design.md`
- `openspec/changes/<change-id>/tasks.md`

**Automated Rule & Test Generation:**
1. 🔍 **Auto-Generated Semgrep Rules:** Constraints from `design.md` are translated into executable Semgrep rules in `architecture/rules/`.
2. 🧪 **Auto-Generated Test Suite (TDD):** Unit and integration tests are written under `tests/` BEFORE implementation code.
3. 🛡️ **Auto-Generated Security Configs:** Creates/updates `.trivyignore` and Trivy scan configs.
4. 👤 **Human Customization:** Human developers can inspect, tweak, or add custom rules to `architecture/rules/custom.yaml` or custom tests in `tests/`.

---

### Step 4: Isolated Branch Execution (TDD Cycle)
For each task:
1. A fresh worker agent is launched in an isolated **Git Worktree / Branch** (`git worktree add -b feature/task-1`).
2. The worker receives **only** the spec for Task 1 and its designated file ownership rules.
3. The worker executes the **TDD Commit Protocol** (see `AGENTS.md` §8), one commit per phase:
   - 🔴 `[RED]` failing test only → 🔍 verify it fails for the right reason → commit
   - 🟢 `[GREEN]` minimum production code → 🔍 full suite passes → commit
   - 🔵 `[REFACTOR]` optional cleanup → suite still passes → commit
4. `make tdd-audit` (structure) and `make tdd-verify` (re-runs the tests at each commit) prove the cycle from git history.

---

### Step 5: Verification, Atomic Git Commit & Auto-Rollback Gate
Before merging Task 1 into `main`:
1. **Unit & Integration Tests:** Run `pytest` / `npm test`.
2. **Architecture Rules:** Run `semgrep --config ./architecture/rules/`.
3. **Security Scan:** Run `trivy fs . --severity HIGH,CRITICAL`.

* **If Verification Passes:** 
  * The task is already committed phase by phase (`[RED]` / `[GREEN]` / `[REFACTOR]`, see Step 4).
    Run `make check` (includes `tdd-audit`) and `make tdd-verify`. Stage files explicitly; never commit `.env` or credentials.
  * Merge with a merge commit or rebase, **never squash** (squashing erases the TDD evidence).
  * Update `tasks.md` and mark `[x] Completed` in `JOURNAL.md`.
* **If Verification Fails:** Execute `git reset --hard` (auto-rollback), feed error log back to worker, or mark `[!] FAILED` in `JOURNAL.md`.

---

### Step 6: OpenSpec Archiving (`openspec archive` / `/opsx:archive`)
Once all tasks in the current change are complete:
```bash
yes | openspec archive <change-id>
```
Moves `openspec/changes/<change-id>/` to `openspec/archive/` and updates living specifications in `openspec/specs/`.


---

## 5. Copy-Paste Automation Blueprints

### A. Local One-Command Automation (`Makefile`)

Create this `Makefile` in your project root to run checks, builds, and rollbacks easily:

```makefile
.PHONY: check build clean rollback archive

# Run full architectural & security verification gate
check:
	@echo "🔍 Running Semgrep architectural checks..."
	semgrep --config ./architecture/rules/ .
	@echo "🛡️ Running Trivy security scan..."
	trivy fs . --severity HIGH,CRITICAL
	@echo "🧪 Running Unit & Integration Tests..."
	pytest tests/ -v

# Emergency rollback if a sub-agent breaks local code
rollback:
	@echo "⚠️ Rolling back uncommitted changes..."
	git reset --hard HEAD
	git clean -fd

# Run OpenCode build mode on current tasks
build:
	opencode --mode build --context openspec/changes/current/tasks.md

# Archive completed feature spec
archive:
	openspec archive
```

---

### B. Pre-Commit Protection (`.pre-commit-config.yaml`)

Automates checks on `git commit` to stop broken or insecure code before it hits the repository:

```yaml
repos:
  - repo: https://github.com/semgrep/semgrep
    rev: 'v1.60.0'
    hooks:
      - id: semgrep
        args: ['--config=./architecture/rules/']

  - repo: https://github.com/gitleaks/gitleaks
    rev: 'v8.18.0'
    hooks:
      - id: gitleaks
```

---

### C. LiteLLM Proxy Gateway (`litellm_config.yaml`)

Centralizes all AI models (Claude, OpenAI, Ollama) for all tools:

```yaml
model_list:
  # High-reasoning model for Supervisor & Architecture planning
  - model_name: "architect"
    litellm_params:
      model: anthropic/claude-sonnet-4-20250514
      api_key: os.environ/ANTHROPIC_API_KEY

  # Fast model for quick edits and autocomplete
  - model_name: "fast"
    litellm_params:
      model: openai/gpt-4o-mini
      api_key: os.environ/OPENAI_API_KEY

  # Local private model for offline / sensitive code
  - model_name: "local-private"
    litellm_params:
      model: ollama/deepseek-coder-v2
      api_base: http://localhost:11434
```

Start the proxy:
```bash
litellm --config litellm_config.yaml --port 4000
```

---

### D. Automated CI/CD Pipeline (`.github/workflows/autonomous_sdd.yml`)

Runs automated verification and PR review on every `git push`:

```yaml
name: Autonomous SDD Pipeline
on: [pull_request]

jobs:
  verify-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Run Tests
        run: |
          pip install pytest
          pytest tests/

      - name: Semgrep Architectural Check
        uses: semgrep/semgrep-action@v1
        with:
          config: ./architecture/rules/

      - name: Trivy Security Scan
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          severity: 'HIGH,CRITICAL'

  ai-review:
    needs: verify-gate
    runs-on: ubuntu-latest
    steps:
      - uses: Codium-ai/pr-agent@main
        env:
          OPENAI_KEY: ${{ secrets.LITELLM_KEY }}
          OPENAI_API_BASE: ${{ secrets.LITELLM_URL }}
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        with:
          command: review
          args: >
            --review.extra_instructions="Verify against architectural specs in openspec/."
```

---

## 6. Handling Errors, Goal Changes & Project Pivots

### A. How Execution Errors are Handled (Self-Healing Loop)

When a worker agent generates code that fails tests or violates static rules, the methodology uses a **3-Strike Self-Healing Feedback Loop**:

```
 ┌─────────────────────────────────────────────────────────────┐
 │ 1. Automated Verification Gate Fails (Tests / Semgrep)       │
 └──────────────────────────────┬──────────────────────────────┘
                                │
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │ 2. Exact Error Traceback Fed Back to Worker Agent Context   │
 └──────────────────────────────┬──────────────────────────────┘
                                │
       ┌────────────────────────┴────────────────────────┐
       ▼                                                 ▼
[Attempt 1-3: Self-Fix Succeeds]             [Attempt 3 Fails: Auto-Rollback]
       │                                                 │
       ▼                                                 ▼
Merge to main & proceed                       git reset --hard HEAD
                                              Mark task [FAILED] in tasks.md
                                              Notify Supervisor for review
```

1. **Error Injection:** The raw terminal output/stack trace is passed directly to the worker agent.
2. **Targeted Repair:** The worker fixes only the failing lines without touching unrelated logic.
3. **Auto-Rollback Safety Gate:** If the agent fails to fix the error after 3 attempts, `git reset --hard` wipes the bad code clean so main branch integrity is never compromised.

---

### B. How Goal Changes & Pivots are Handled (Delta Specs)

In traditional AI coding, changing a feature mid-project creates mass confusion because old instructions clash with new ones. OpenSpec handles goal changes deterministically using **Delta Specs (`delta.md`)**:

Scenario: *User decides to switch from Password Auth to Google OAuth2 halfway through the project.*

```bash
# 1. Issue a new change proposal for the pivot
openspec propose "Pivot authentication from Password login to Google OAuth2"
```

1. **Delta Specification (`delta.md`):** OpenSpec generates explicit diff instructions:
   * **`ADDED`**: `src/auth/oauth2.py`
   * **`REMOVED`**: `src/auth/password_hasher.py` (obsolete code marked for safe removal)
   * **`MODIFIED`**: `src/db/models/user.py`
2. **Spec Superseding:** The previous specification (`openspec/specs/auth.md`) is archived and tagged as `Superseded by change-004-oauth2`.
3. **Atomic Refactoring:** The Supervisor delegates the removal of obsolete code to **Aider** or **OpenRewrite**, ensuring zero dead code is left behind.

---

### C. How Architectural Roadblocks are Handled (Re-Planning)

If Sub-Goal 3 discovers that Sub-Goal 1 missed a necessary database column or API interface:

1. **Block Discovery:** The worker agent reports a dependency block back to the Supervisor.
2. **Task Injection:** The Supervisor updates `tasks.md` on disk to insert a fix task (e.g., `Task 2.5: Migration for missing column`).
3. **Sequential Execution:** Task 2.5 is executed, verified, and merged before Task 3 resumes.

---

## 7. Working with Existing Codebases (Brownfield Projects)

OpenSpec and the Human Proxy Supervisor are **specifically designed for existing (brownfield) codebases**. You do **not** need to document or rewrite your legacy codebase.

```
Existing Legacy Repo
       │
       ▼
1. 🔍 Supervisor Explores Codebase (Repo Map / AST Indexing)
       │
       ▼
2. 📋 Generate Delta Spec (Delta-Only Changes, Not Full Rewrite)
       │
       ▼
3. ⚡ Surgical Edits (Aider / OpenCode Edit Target Files Only)
       │
       ▼
4. 🛡️ Existing Test Suite + New Spec Tests Verification
```

### Step-by-Step Brownfield Workflow:

1. **Codebase Exploration (`openspec explore`):**
   Before proposing changes, the Supervisor Agent scans your existing codebase using repository mapping (e.g. Aider's Tree-Sitter Repo Map or ripgrep). It indexes your existing framework patterns, folder structures, database models, and style rules.

2. **Delta Specifications (`delta.md`):**
   Instead of trying to specify your entire existing app, OpenSpec creates a **Delta Spec** describing **only the incremental change**:
   * What existing files to **modify** (e.g., `src/models/user.py`)
   * What new files to **create** (e.g., `src/services/stripe_payment.py`)
   * What legacy patterns to **preserve**

3. **Surgical Edits with Aider:**
   Worker agents (like Aider) use AST-based repository maps to edit **only the relevant lines** of existing files. Surrounding legacy functions, imports, and comments remain untouched.

4. **Regression Protection Gate:**
   The verification gate runs your **existing test suite** (`pytest`, `npm test`) alongside new feature tests. If a new change breaks a 3-year-old legacy feature, the automated gate triggers an immediate **auto-rollback (`git reset --hard`)**.

---

## 8. Bootstrapping in Fresh Chats & OpenCode (Zero Context Overhead)

When starting a **brand new chat session** or launching **OpenCode/Aider** from scratch, you do **not** need to re-explain the methodology. Use one of these 3 priming methods:

### Method 1: Automatic Repository Instruction File (`AGENTS.md`)
Modern AI tools (OpenCode, Cursor, Aider, Antigravity) automatically read instruction files in your project root upon startup.

Create an `AGENTS.md` file in your repository root:
```markdown
# Repository AI System Prompt
You MUST act as the Human Proxy Supervisor following the methodology defined in:
ai_autonomous_sdd_guide.md
```
Whenever any AI agent opens this repository, it automatically reads `AGENTS.md`, adopts the Supervisor role, and follows the methodology.

---

### Method 2: The 1-Line Bootstrap Copy-Paste Prompt
If starting a fresh chat window in any LLM interface (ChatGPT, Claude, OpenCode, Aider), copy-paste this single prompt:

> 📋 **Bootstrap Prompt:**  
> *"You are my Human Proxy Supervisor. Act according to the methodology defined in `ai_autonomous_sdd_guide.md`. My high-level goal is: **[INSERT YOUR GOAL HERE]**. Start by exploring the codebase, generating OpenSpec proposal/design/tasks on disk, and executing sub-tasks step-by-step with verification gates."*

---

### Method 3: One-Command Terminal Launch (`make autonomous`)
Add this shortcut to your `Makefile`:
```makefile
autonomous:
	opencode --context ai_autonomous_sdd_guide.md
```

Launch OpenCode pre-loaded with the methodology from your terminal:
```bash
make autonomous
```

---

## 9. Developer Logging & AI Progress Visibility

To give human developers complete visibility into **what stage the project is in** and **what the AI is currently doing**, the methodology uses **3 complementary logging channels**:

```
                         ┌──────────────────────────────────────────┐
                         │   🤖 Supervisor Agent Execution Loop    │
                         └────────────────────┬─────────────────────┘
                                              │
         ┌────────────────────────────────────┼────────────────────────────────────┐
         ▼                                    ▼                                    ▼
┌──────────────────────────┐        ┌──────────────────────────┐        ┌──────────────────────────┐
│ Channel 1:               │        │ Channel 2:               │        │ Channel 3:               │
│ Real-Time Task Ledger    │        │ AI Activity Log          │        │ Git Audit Trail          │
│ (tasks.md)               │        │ (.ai/AI_ACTIVITY_LOG.md) │        │ (Semantic Git Commits)   │
└──────────────────────────┘        └──────────────────────────┘        └──────────────────────────┘
```

---

### Channel 1: Real-Time Task Status (`tasks.md`)
Developers can view high-level task progress by opening `openspec/changes/current/tasks.md` or running `cat tasks.md`.

Tasks use 4 explicit status states:
```markdown
# Current Feature: Add User Authentication

- [x] Task 1: Database schema & User model migration  (Completed at 14:10:05)
- [/] Task 2: REST API OAuth2 routes                  (IN_PROGRESS - Sub-Agent #2)
- [ ] Task 3: Login Button UI Component               (PENDING)
- [!] Task 4: Email Verification Service              (FAILED - Retrying attempt 2/3)
```

---

### Channel 2: Detailed AI Activity Log (`.ai/AI_ACTIVITY_LOG.md`)
The Supervisor Agent automatically appends structured Markdown logs directly to `.ai/AI_ACTIVITY_LOG.md` in the `.ai/` directory after every action.

Example contents of `.ai/AI_ACTIVITY_LOG.md`:
```markdown
# 🪵 AI Activity & Execution Log

### [2026-09-14 14:22:15] STAGE: ⚡ EXECUTION (Task 2/4)
- **Sub-Agent:** Worker-Auth-API (Branch: `feature/oauth2-routes`)
- **Action:** Created `src/api/routes/auth.py` and updated `src/app.py`.
- **Files Modified:**
  - `src/api/routes/auth.py` (+45 lines)
  - `src/app.py` (+3 lines)
- **Verification Gate Result:** 
  - `pytest tests/test_auth.py` -> 🟢 PASSED (5 tests passed)
  - `semgrep --config rules` -> 🟢 PASSED (0 violations)
- **Status:** Merged to `main` via commit `a7b9c3d`.

---

### [2026-09-14 14:25:30] STAGE: 🛡️ VERIFICATION FAIL & AUTO-ROLLBACK (Task 4/4)
- **Sub-Agent:** Worker-Email-Service (Branch: `feature/email-verify`)
- **Action:** Created `src/services/email.py`.
- **Verification Gate Result:**
  - `pytest tests/test_email.py` -> 🔴 FAILED (ConnectionError: SMTP server unreachable)
- **Action Taken:** Triggered `git reset --hard HEAD` (Auto-Rollback). Bad code discarded.
- **Next Step:** Re-trying with mock SMTP transport.
```

---

### Channel 3: Git Commit Audit Trail
Every completed sub-goal is committed to Git with a structured, readable commit message referencing the OpenSpec task:

```bash
git log --oneline
```
Output:
```text
a7b9c3d feat(auth): [OpenSpec Task 2/4] Build OAuth2 REST API routes
f4e1d2a feat(db): [OpenSpec Task 1/4] Add User database migration
c8a3b11 docs(spec): [OpenSpec Proposal] Add user authentication proposal
```

Developers can inspect the exact diff of any AI step at any time using:
```bash
git show HEAD
```

### Channel 4: Terminal Response File Summary Directive (Mandatory AI Output)
Upon completing any run or task, the AI Agent MUST explicitly output a formatted summary with **clickable file links** to all generated artifacts:

```text
🎉 Feature Generation Complete!

📋 OpenSpec Artifacts:
- Proposal: openspec/changes/devpulse-app/proposal.md
- Design:   openspec/changes/devpulse-app/design.md
- Tasks:    openspec/changes/devpulse-app/tasks.md

🔍 Architecture & Verification:
- Semgrep Rules: architecture/rules/architecture_rules.yaml
- Test Suite:     tests/ (12/12 tests passing)

🪵 Execution Log:
- Activity Log:   ./AI_ACTIVITY_LOG.md
```

---

## 10. Methodology Compliance & Agent Auditability


To ensure the AI Agent **does not skip steps, hallucinate tests, or bypass rules**, the methodology includes **5 non-bypassable audit gates**:

```
                         ┌─────────────────────────────────────────┐
                         │    🤖 AI Agent Proposes & Builds        │
                         └────────────────────┬────────────────────┘
                                              │
         ┌────────────────────────────────────┼────────────────────────────────────┐
         ▼                                    ▼                                    ▼
┌──────────────────────────┐        ┌──────────────────────────┐        ┌──────────────────────────┐
│ Gate 1: Artifact Audit   │        │ Gate 2: One-Command      │        │ Gate 3: Non-Bypassable   │
│ (openspec verify)        │        │ Compliance (make audit)  │        │ Pre-Commit & CI          │
└──────────────────────────┘        └──────────────────────────┘        └──────────────────────────┘
```

---

### Gate 1: Artifact Existence Check (`openspec verify`)
The OpenSpec CLI contains a built-in verification command that audits physical disk artifacts before code generation is allowed:

```bash
openspec verify
```

It validates that:
* `proposal.md`, `design.md`, and `tasks.md` exist on disk.
* Semgrep rules have been generated under `./architecture/rules/`.
* Test files exist under `tests/`.

If the AI skipped writing specs or rules, `openspec verify` outputs a `NON_COMPLIANT` status and halts the pipeline.

---

### Gate 2: The One-Command Developer Compliance Auditor (`make audit`)
Add this `audit` target to your project's `Makefile`:

```makefile
audit:
	@echo "🔍 Auditing Methodology Compliance..."
	@openspec verify || (echo "❌ Spec files missing!" && exit 1)
	@test -d architecture/rules || (echo "❌ Missing Semgrep rules directory!" && exit 1)
	@test -d tests || (echo "❌ Missing tests directory!" && exit 1)
	@semgrep --config ./architecture/rules/ . || (echo "❌ Semgrep rules violated!" && exit 1)
	@pytest || (echo "❌ Tests failing!" && exit 1)
	@echo "🟢 ALL METHODOLOGY CHECKS PASSED PERFECTLY!"
```

Running `make audit` instantly verifies if the AI followed every step of the methodology.

---

### Gate 3: Machine-Enforced CI Gates (No AI Cheating)
Even if an AI agent tries to "forget" running tests or Semgrep, it **cannot bypass Git or GitHub Actions**.

* **Git Pre-Commit Hook:** Intercepts `git commit`. If the AI did not write tests or if Semgrep fails, the commit is rejected locally.
* **GitHub Actions CI:** Runs on an isolated cloud runner. Merging is blocked if tests or security checks fail.

---

### Gate 4: Activity Log Stage Checklist (`.ai/AI_ACTIVITY_LOG.md`)
Developers can inspect `.ai/AI_ACTIVITY_LOG.md` to verify that all 5 lifecycle stages were executed chronologically:
- `[STAGE: SPECIFY]` ✅
- `[STAGE: RULE_GEN]` ✅
- `[STAGE: TDD_TEST_WRITE]` ✅
- `[STAGE: BUILD]` ✅
- `[STAGE: VERIFY]` ✅

---

### Gate 5: PR-Agent Automated Spec Guardrail
In GitHub Pull Requests, **PR-Agent** audits code changes against the specs. If the AI added code without corresponding test coverage or Semgrep rules, PR-Agent leaves an automated block on the PR:
> ⚠️ **Spec Violation Detected:** Code changes were detected in `src/auth.py`, but no matching unit tests were found in `tests/` and no Semgrep rules were found in `architecture/rules/`.

---

## 11. Environment Pre-Check & Tool Doctor (`make doctor`)

Before the AI Agent or developer executes the methodology, run the **Environment Pre-Check Script** to verify that all required CLI binaries and configuration dependencies are installed and accessible on your system.

### One-Command Doctor Check (`make doctor` / `check_environment.sh`)

Add this `doctor` target to your `Makefile`:

```makefile
doctor:
	@chmod +x ./check_environment.sh
	@./check_environment.sh
```

Run the doctor script:
```bash
make doctor
```

### Pre-Check Output Example:
```text
=== 🔍 Pre-Checking Autonomous SDD Requirements ===

--- 🧠 AI & Spec Tools ---
🟢 FOUND [AI/Spec] openspec (1.2.0)
🟢 FOUND [AI Engine] opencode (1.18.30)
🟢 FOUND [Refactor] aider (0.86.2)
🟢 FOUND [Proxy] litellm (installed)

--- 🛡️ Security & Enforcement Tools ---
🟢 FOUND [SAST] semgrep (installed)
🟢 FOUND [Scanner] trivy (0.69.3)
🔴 MISSING [Secrets] gitleaks
   └─> Fix command: sudo wget https://github.com/gitleaks/gitleaks/releases/download/v8.18.2/gitleaks_8.18.2_linux_x64.tar.gz && tar -zxvf gitleaks_8.18.2_linux_x64.tar.gz && sudo mv gitleaks /usr/local/bin/

--- 🛠️ Core Utilities ---
🟢 FOUND [VCS] git (2.43.0)
🟢 FOUND [Runtime] python3 (3.12.4)
🟢 FOUND [Testing] pytest (8.3.4)
🟢 FOUND [Automation] make (4.3)

--------------------------------------------------
⚠️ WARNING: 1 requirement(s) missing. Please run the fix commands above.
```

---

## 12. Non-Interactive Terminal Automation (Handling CLI Prompts & `[y/N]`)

When running autonomously in background mode, tools like `opencode`, `aider`, `git`, or package managers may prompt the terminal for confirmation (e.g. `Do you want to apply changes? [y/n]`, `Confirm [Y/n]`).

To prevent the pipeline from hanging or freezing, the methodology uses **3 non-interactive automation layers**:

### Layer 1: Dedicated Non-Interactive Flags

Pass official non-interactive auto-approve flags to each CLI tool:

| Tool | Interactive Prompt Cause | Non-Interactive Auto-Approve Flag |
| :--- | :--- | :--- |
| **OpenCode** | Asks for file write / shell command approvals | `opencode --mode build --yolo` (or `--auto-approve`) |
| **Aider** | Asks for git commit or model confirmation | `aider --yes-always --auto-commits` |
| **Trivy** | Progress bars & confirmation prompts | `trivy fs --no-progress --exit-code 0` |
| **Semgrep** | Non-strict warning prompts | `semgrep --non-strict` |
| **NPM / PIP** | Package install confirmation | `npm install --yes` / `pip install --no-input` |

---

### Layer 2: Environment Variables & Standard Input Piping (`yes` Pipe)

Set non-interactive environment variables in your terminal session or Makefile to auto-approve standard prompts:

```bash
# Export global non-interactive flags
export CI=true
export NONINTERACTIVE=1
export DEBIAN_FRONTEND=noninteractive

# Pipe 'y' automatically into commands that don't have a --yes flag
yes | opencode --mode build --context openspec/changes/current/tasks.md
```

---

### Layer 3: Programmatic Terminal Wrappers (`expect` / `pexpect`)

For stubborn tools that require specific menu option selections (e.g., selecting `Option 1` from a CLI prompt):

Create an `expect` script wrapper (`./scripts/auto_confirm.sh`):

```bash
#!/usr/bin/expect -f
set timeout 300
spawn opencode --mode build
expect {
    "Do you want to proceed? [y/n]" { send "y\r"; exp_continue }
    "Select model provider:"        { send "1\r"; exp_continue }
    eof
}
```

---

### Layer 4: Antigravity CLI / IDE Permission Modals (Handling UI Approvals)

In **Antigravity CLI / IDE**, permission modals appear for security when shell commands run or files are created:

1. **Command Execution Modal (`quetion_1.png`):**  
   * When prompted: `"Requesting permission for python3 / bash..."`  
   * **Recommended Option:** Select **`3. Yes, and always allow for commands that start with... (Persist to settings.json)`** or **`2. Yes, and always allow in this conversation`**.  
   * This saves the permission so Antigravity won't stop to ask you again for similar commands.

2. **File Creation Modal (`quetion_2.png`):**  
   * When prompted: `"Allow creation of this file? openspec/changes/.../proposal.md"`  
   * Select **`1. Yes, allow creation`**.

3. **Global Headless Mode (Zero Prompts):**  
   To run Antigravity in 100% headless mode without any permission popups, pass `--dangerously-skip-permissions`:
   ```bash
   agy --dangerously-skip-permissions
   ```
   Or for interactive prompts with initial prompt:
   ```bash
   agy --dangerously-skip-permissions -i "Build project per ai_autonomous_sdd_guide.md"
   ```

---

## 13. Concurrency Limits ($\le 4$ Workers) & Task Dependency Graphs

To prevent LLM token oversaturation, API rate limiting (429 errors), and high resource consumption, the methodology enforces a **Strict Concurrency Cap** and a **Dependency Resolution Engine**.

```
                   ┌────────────────────────────────────────┐
                   │  📓 Living JOURNAL.md Task Backlog     │
                   └───────────────────┬────────────────────┘
                                       │
         ┌─────────────────────────────┴─────────────────────────────┐
         ▼                                                           ▼
┌─────────────────────────────────┐                         ┌─────────────────────────────────┐
│ Independent Tasks (Parallel)    │                         │ Dependent Tasks (Sequential)    │
│ Max 4 Active Sub-Agent Workers  │                         │ Blocked until Prerequisite [x]  │
└─────────────────────────────────┘                         └─────────────────────────────────┘
```

---

### A. Strict Concurrency Cap ($\le 4$ Parallel Sub-Agents)

1. **Max Active Workers:** The Supervisor Agent MUST NEVER launch more than **4 sub-agents / worker git worktrees in parallel** at any given moment (`max_concurrency = 4`).
2. **Worker Queueing:** If a project has 10 sub-goals, the Supervisor splits them into an active pool of 4 and a queued backlog of 6 in `JOURNAL.md`.
3. **Slot Recycling:** As soon as Worker Task 1 completes, verifies, and archives, worker slot 1 frees up, and Task 5 automatically transitions from `[ ] PENDING` to `[/] IN_PROGRESS`.

---

### B. Task Dependency Graphs & Blocker Management (`Depends On`)

When one technical task requires another task to be completed first (e.g., *Database Schema* must complete before *REST API*), the methodology manages the dependency DAG (Directed Acyclic Graph):

#### 1. Explicit Dependency Declaration in `JOURNAL.md`:
```markdown
# Strategic Roadmap Backlog

- [x] Task 1: Core SQLite Schema & Models (Completed at 10:00:00) [Depends On: NONE]
- [x] Task 2: AES-256 Encryption Module (Completed at 10:02:00) [Depends On: NONE]
- [/] Task 3: REST API Endpoints (IN_PROGRESS - Sub-Agent #3)    [Depends On: Task 1, Task 2]
- [ ] Task 4: UI Login Component (BLOCKED)                      [Depends On: Task 3]
```

#### 2. What Happens When Dependencies Exist:
* **Prerequisite Gating:** Before spawning a worker for Task 4, the Supervisor checks its `Depends On` field. Because Task 3 is still `[/] IN_PROGRESS`, Task 4 is placed in `[BLOCKED]` state and will **NOT** consume LLM tokens or worker slots.
* **Prerequisite Failure Propagation (`[!] FAILED`):**  
  If Task 1 (Prerequisite) fails verification 3 times and rolls back (`[!] FAILED`):
  1. All downstream dependent tasks (Task 3 and Task 4) are marked **`[BLOCKED - Prerequisite Failed]`**.
  2. The Supervisor Agent pauses downstream launches, logs the failure in `JOURNAL.md`, and focuses 100% of execution resources on repairing Task 1 first.
  3. Once Task 1 passes verification and reaches `[x] Completed`, the downstream tasks are unblocked automatically.

---

## 14. Automated Project `README.md` & Documentation Allocation

For **ANY project** built or modified using this methodology, the Supervisor Agent is **required** to generate and maintain user-facing project documentation.

```
                  ┌───────────────────────────────────────────────┐
                  │ 🤖 Supervisor Agent Final Completion Step     │
                  └───────────────────────┬───────────────────────┘
                                          │
         ┌────────────────────────────────┴────────────────────────────────┐
         ▼                                                                 ▼
┌─────────────────────────────────┐                       ┌─────────────────────────────────┐
│ Root README.md (Mandatory)      │                       │ Allocated Documentation Folder │
│ Overview, Install, Usage, Tests │                       │ docs/ & architecture/docs/      │
└─────────────────────────────────┘                       └─────────────────────────────────┘
```

---

### A. Root `README.md` Requirements

The AI Agent MUST generate or update a comprehensive `README.md` in the project root containing:

1. **App Overview & Description:** What the application does and its core value proposition.
2. **Feature Inventory:** List of all completed capabilities delivered across OpenSpec changes.
3. **Installation & Setup:** Prerequisites and exact shell commands to install dependencies (`pip install -e .` or `npm install`).
4. **Usage Instructions:**
   * For CLI apps: Terminal command examples with flags (`cloudvault store`, `devpulse log`).
   * For REST APIs: Endpoint table (`POST /api/upload`, `GET /api/download`) with request/response examples.
5. **Testing & Verification Commands:** Commands to run unit tests (`pytest -v`) and architecture scans (`semgrep`).

---

### B. Dynamic Documentation Allocation Based on Complexity

The AI Agent dynamically determines where to allocate extended documentation based on project scale:

* **Simple / Medium Projects:** Documentation is housed directly in the root `README.md`.
* **Complex Multi-Module / Microservice Systems:** The AI allocates dedicated documentation sub-folders:
  * `docs/` — User guides, API references, deployment guides, and integration tutorials.
  * `architecture/docs/` — Architectural Decision Records (ADRs), data flow schemas, and Mermaid sequence diagrams.

---

## 15. Frontend & UI Verification Gates (When Applicable)

For projects containing frontend web or mobile interfaces, traditional code unit tests are insufficient because they cannot detect CSS overflow, overlapping elements, or broken responsive layouts.

The Supervisor Agent MUST enforce a **Dual-Gate Frontend Verification Strategy**:

```
                       ┌──────────────────────────────────────────┐
                       │    ⚡ AI Generates Frontend Component   │
                       └────────────────────┬─────────────────────┘
                                            │
         ┌──────────────────────────────────┴──────────────────────────────────┐
         ▼                                                                     ▼
┌─────────────────────────────────┐                           ┌─────────────────────────────────┐
│ Gate A: Deterministic Testing   │                           │ Gate B: Multi-Modal Visual Gate │
│ (Vitest + Playwright + axe-core)│                           │ (Headless Screenshot + VLM)     │
└────────────────┬────────────────┘                           └────────────────┬────────────────┘
                 │                                                             │
                 └────────────────────────────────┬────────────────────────────┘
                                                  │
                                                  ▼
                                ┌──────────────────────────────────┐
                                │ Pass: Merge | Fail: Auto-Rollback│
                                └──────────────────────────────────┘
```

---

### A. Component & E2E User Flow Testing (Vitest & Playwright)
* **Component Unit Tests (Vitest + React/Vue Testing Library):** Tests props, hooks, event handlers, and state logic in isolation under `src/__tests__/`.
* **Playwright E2E User Journeys (`tests/e2e/*.spec.ts`):** Mocks backend responses (`page.route()`), simulates user clicks, form submissions, navigation, and modal behavior.

---

### B. Multi-Modal Vision (VLM) Visual Screenshot Auditing
To verify layout integrity and visual design polish:
1. **Headless Screenshot Capture:** Playwright runs in headless Chromium and captures screenshots (`screenshot.png`).
2. **VLM Inspection Gate:** The screenshot is passed to a Vision LLM (e.g. Gemini Vision) alongside `design.md` visual rules:
   > *"Inspect this rendered UI screenshot. Verify: 1. Text clipping/overflow, 2. Element overlap, 3. Contrast, 4. Broken layout alignment."*
3. **Automated Rejection:** If `visual_pass: false`, the visual flaws are fed back to the worker agent for self-healing.

---

### C. Deterministic Accessibility (`@axe-core/playwright`) & Performance
* **Accessibility Gate (a11y):** Runs `@axe-core/playwright` on rendered UI pages to enforce WCAG 2.1 compliance (color contrast, keyboard focus, ARIA labels).
* **Responsive Viewport Matrix:** Playwright tests rendered pages across 3 viewport configurations:
  * 📱 **Mobile:** `375 x 667`
  * 💻 **Tablet:** `768 x 1024`
  * 🖥️ **Desktop:** `1920 x 1080`

---

---

## 16. Log-First Bug Diagnostics & Archiving Verification

To prevent multi-attempt trial-and-error bugfixing and unarchived spec leftovers, the methodology enforces 2 strict operational rules:

### A. Empirical Log Inspection Before Bug Fixing (No Guesswork)
* **Rule:** The AI Agent is **strictly prohibited** from editing code or proposing fixes for a bug until it has fetched and read the full, un-truncated error log, stack trace, or container log (`docker logs`, `app_logs/`, `my_session.log`).
* **No Trial-and-Error Code Mutation:** Every bugfix code edit must be justified by an explicit error line from the log. Guessing fixes or patching superficial symptoms without log evidence is prohibited.

---

### B. Mandatory Non-Interactive Archiving (`yes | openspec archive <change-id>`)
* **Rule:** Upon completing all tasks in a change and passing verification, the AI Agent **must automatically execute**:
  ```bash
  yes | openspec archive <change-id>
  ```
* **Audit Check:** The `make audit` command checks that `openspec/changes/` contains **zero unarchived active change folders**. If an active change remains unarchived after a run, `make audit` fails with an `UNARCHIVED_SPEC_LEFTOVER` error.

---

## 17. Summary: The Winning Formula

$$\text{Log Inspection} + \text{Doctor Check} + \text{Concurrency Cap (\le 4)} + \text{Dependency DAG} + \text{JOURNAL.md} + \text{README.md} + \text{OpenSpec Archive} + \text{Auto-Rollback} = \text{Flawless Code}$$

* **Empirical Log Inspection** requires AI agents to read error logs before attempting bug fixes, eliminating multi-attempt trial-and-error edits.
* **Mandatory Archiving (`yes | openspec archive`)** ensures no active spec proposals are left unarchived in `openspec/changes/`.
* **Frontend & UI Verification (VLM + Playwright + axe-core)** tests rendered interfaces for visual polish, responsiveness, accessibility, and user flows.
* **Automated `README.md` & `docs/`** ensures every generated project is fully documented.
* **Concurrency Cap ($\le 4$ Workers)** prevents API rate limits and token oversaturation.
* **Dependency DAG (`Depends On`)** ensures blocked downstream tasks wait until prerequisites pass verification.
* **Environment Pre-Check (`make doctor`)** verifies all CLI binaries are installed.
* **Non-Interactive Flags (`--dangerously-skip-permissions`, `--yes-always`)** handle terminal prompts automatically.
* **OpenSpec** defines *what* to build, *where*, and tracks changes via *delta specs*.
* **Supervisor ("Human Proxy")** explores existing code, plans tasks, and logs progress.
* **Activity Logs (`.ai/AI_ACTIVITY_LOG.md`)** stored in `.ai/` for 100% execution visibility.
* **Compliance Auditor (`openspec verify` / `make audit`)** guarantees the AI never skips a step.
* **Git Worktrees** prevent *conflicts*.
* **Self-Healing Loops** auto-fix *runtime errors*.
* **Regression Gates & Auto-Rollback** guarantee *zero broken code in main*.












