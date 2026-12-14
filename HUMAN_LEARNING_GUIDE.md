# 📘 Project Human-Friendly Guide & Learning Hub

> **Welcome!** If dense technical specs, complex code, and raw logs make your head spin, **this guide is for you.**  
> Here, everything is explained in **plain English**, using real-world analogies, visual diagrams, step-by-step instructions, and a log of human insights gained from conversations with users.

---

## 💡 1. The Big Picture: What is this project?

Provide a high-level, plain-English summary of what this software project does, who it is for, and the core problem it solves.

```mermaid
flowchart LR
    User["👤 User / Client"] --> Interface["🖥️ User Interface / API Layer"]
    Interface --> Core["🧠 Core Application Logic"]
    Core --> Database["💾 Database / Storage Engine"]
    Core --> External["🌐 External Services / Integrations"]
```

### Core Value Proposition:
1. **Feature 1:** Plain-English explanation of core capability #1.
2. **Feature 2:** Plain-English explanation of core capability #2.
3. **Feature 3:** Plain-English explanation of core capability #3.

---

## 🏗️ 2. System Architecture & Components Made Simple

Explain the main modules and building blocks of the codebase in simple terms:

| Component | Analogy / Plain English Function | Location in Codebase |
| :--- | :--- | :--- |
| **API Server / UI** | The Front Desk & Menu — receives requests and sends responses. | `src/api/` or `src/ui/` |
| **Business Logic** | The Kitchen — processes commands, executes workflows, and handles logic. | `src/services/` or `src/core/` |
| **Data Models** | The Recipe Book — defines structures for users, tasks, and data objects. | `src/models/` |
| **Database / Cache** | The Storage Locker — persists application data safely. | `src/db/` |

---

## 🧠 3. Conceptual Mental Models & Operational Workflows

Explain key workflows using state diagrams or sequence diagrams so non-technical stakeholders and AI assistants share a clear mental model.

```mermaid
stateDiagram-v2
    [*] --> DRAFT: Task Created
    DRAFT --> IN_PROGRESS: Work Started
    IN_PROGRESS --> VERIFYING: Running Tests & Gates
    VERIFYING --> COMPLETED: All Checks Pass
    VERIFYING --> IN_PROGRESS: Fix Required
    COMPLETED --> [*]
```

---

## 🚀 4. Simple Quick-Start Guide (How to Run & Test)

You don't need complex terminal commands to test and interact with this project! Just run these standard commands:

### Step 1: Check System Dependencies
```bash
./check_environment.sh
```

### Step 2: Run Application / Dev Server
```bash
make run  # or npm start / python main.py
```

### Step 3: Run Verification & Unit Tests
```bash
make check  # or pytest / npm test
```

---

## 📖 5. Plain-English Glossary & Cheat Sheet

| Technical Term | What it means in plain English |
| :--- | :--- |
| **SDD (Spec-Driven Dev)** | Writing a clear blueprint (spec) BEFORE writing actual code so nothing gets broken. |
| **ACES Protocol** | The system's memory engine that remembers past bugs so it never repeats them. |
| **TDD (Test-Driven Dev)** | Writing automated tests first to prove feature functionality before shipping. |
| **Semgrep Gate** | Automatic code checker that catches structural mistakes before code is saved. |
| **Multi-Model Tiering** | Using smart models for planning & cheaper models for code building to save 60-85% token costs. |
| **Model Router (`model_router.py`)** | A helper that maps model roles (`pro`, `flash`) and updates models as new ones come out. |

---

## 💬 6. Human Learning & User Insights Log

> **Living Record of Insights Gained from Conversations with Users.**  
> Automatically updated whenever conversations yield user preferences, domain knowledge, design choices, or operational constraints.

| Date | Source / Conversation | User Insight / Preference / Constraint | Action Taken / System Impact |
| :--- | :--- | :--- | :--- |
| *2026-09-24* | *System Setup* | *Users need intuitive ways to understand, status-check, query, chat, and update project tasks.* | *Added 8 Universal Interaction Modes and HUMAN_LEARNING_GUIDE standard across framework.* |
| *2026-09-24* | *Multi-Model Optimization* | *User proposed multi-model/mode delegation (power models for Planning/Spec, weaker/cheaper models for Execution/Tasks) to optimize token usage.* | *Evaluated feasibility & postmortem; mapped OpenSpec & Antigravity subagent model tiering (`pro` vs `flash`).* |


---
*Keep this guide updated whenever major features are added or key user insights are learned!*
