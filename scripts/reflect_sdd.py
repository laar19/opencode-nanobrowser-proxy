#!/usr/bin/env python3
"""
Autonomous SDD Retrospective & Experiential Learning Script (ACES Protocol).
Parses execution ledgers and incident markers in JOURNAL.md and git history,
distills lessons learned, updates experience_bank/, and auto-synthesizes static
analysis Semgrep rules in architecture/rules/learned_rules.yaml and .semgrep/learned_rules.yaml.
"""

import re
import json
import os
import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

DEFAULT_LESSONS_FILE = "lessons_learned.json"
DEFAULT_ANTIPATTERNS_FILE = "antipatterns.md"
DEFAULT_RULES_FILE = "architecture/rules/learned_rules.yaml"


def load_lessons(bank_dir: Path) -> List[Dict[str, Any]]:
    path = bank_dir / DEFAULT_LESSONS_FILE
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception as e:
            print(f"⚠️ Warning: Could not read {path}: {e}")
    return []


def save_lessons(bank_dir: Path, lessons: List[Dict[str, Any]]) -> None:
    bank_dir.mkdir(parents=True, exist_ok=True)
    path = bank_dir / DEFAULT_LESSONS_FILE
    with open(path, "w", encoding="utf-8") as f:
        json.dump(lessons, f, indent=2)
    print(f"✅ Updated experiential lessons in: {path} ({len(lessons)} total entries)")


def parse_journal_incidents(journal_path: Path) -> List[Dict[str, str]]:
    """Scan JOURNAL.md for blocked/failed tasks [!] and explicit incident blocks."""
    incidents = []
    if not journal_path.exists():
        return incidents

    content = journal_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    for line in lines:
        # Match blocked or failed tasks
        m_blocked = re.search(r'-\s*\[\!\]\s*(.+)$', line)
        if m_blocked:
            incidents.append({
                "type": "blocked_task",
                "raw": m_blocked.group(1).strip()
            })

        # Match incident/root cause markers
        m_incident = re.search(r'(?:Incident|Bug|Root\s+Cause|Failure)[:\-]\s*(.+)$', line, re.IGNORECASE)
        if m_incident:
            incidents.append({
                "type": "incident_note",
                "raw": m_incident.group(1).strip()
            })

    return incidents


def scan_git_fixes() -> List[str]:
    """Scan recent git commits for fix/revert messages."""
    fixes = []
    try:
        res = subprocess.run(["git", "log", "-n", "30", "--oneline"], capture_output=True, text=True)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                if re.search(r'\b(fix|bug|revert|patch)\b', line, re.IGNORECASE):
                    fixes.append(line.strip())
    except Exception:
        pass
    return fixes


def categorize_pattern(text: str) -> Optional[str]:
    """Identify recurrence categories from text."""
    lower = text.lower()
    if "exit code" in lower or "swallow" in lower or "pytest" in lower or "gate" in lower:
        return "swallowed_exit_code_in_gate"
    if "hardcode" in lower or "absolute path" in lower or "/home/" in lower:
        return "hardcoded_path"
    if "stash" in lower or "clean -fd" in lower or "rollback" in lower or "lost" in lower:
        return "unsafe_hard_rollback"
    if "none" in lower or "nonetype" in lower or "null" in lower:
        return "unhandled_null_or_none"
    if "semgrep" in lower or "offline" in lower or "metrics" in lower:
        return "semgrep_network_dependency"
    if "import" in lower or "modulenotfound" in lower:
        return "missing_import_dependency"
    if "regex" in lower or "backtrack" in lower or "truncat" in lower:
        return "regex_backtracking_or_truncation"
    return None


def synthesize_semgrep_rule(pattern_key: str, count: int) -> Optional[Dict[str, Any]]:
    """Generate static Semgrep rule structure based on detected recurring failure pattern."""
    timestamp = datetime.now().strftime("%Y-%m-%d")

    if pattern_key == "swallowed_exit_code_in_gate":
        return {
            "id": "aces-swallowed-exit-code-in-shell",
            "message": f"ACES Auto-Rule ({timestamp}, {count} occurrences): Shell command chains with '|| echo' swallow non-zero exit codes. Propagate failure or exit explicitly.",
            "severity": "ERROR",
            "languages": ["bash", "generic"],
            "pattern": "$CMD || echo $MSG"
        }
    elif pattern_key == "hardcoded_path":
        return {
            "id": "aces-hardcoded-absolute-path",
            "message": f"ACES Auto-Rule ({timestamp}, {count} occurrences): Hardcoded user home directory path detected. Use relative paths or environment variables.",
            "severity": "WARNING",
            "languages": ["python", "bash", "generic"],
            "pattern-regex": r"/home/[a-zA-Z0-9_\-]+/"
        }
    elif pattern_key == "unsafe_hard_rollback":
        return {
            "id": "aces-unsafe-git-clean",
            "message": f"ACES Auto-Rule ({timestamp}, {count} occurrences): 'git clean -fd' permanently deletes untracked files without recovery. Use git stash push -u instead.",
            "severity": "ERROR",
            "languages": ["bash", "generic"],
            "pattern-regex": r"git\s+clean\s+-[a-zA-Z]*f"
        }
    return None


def sync_learned_rules_yaml(rules_file: Path, new_rules: List[Dict[str, Any]]) -> int:
    """Save synthesized rules in Semgrep-compatible YAML format."""
    rules_file.parent.mkdir(parents=True, exist_ok=True)
    existing_content = rules_file.read_text(encoding="utf-8") if rules_file.exists() else "rules:\n"

    added = 0
    append_block = ""
    for r in new_rules:
        rule_id = r["id"]
        if rule_id not in existing_content:
            added += 1
            append_block += f"\n  - id: {rule_id}\n"
            append_block += f"    message: \"{r['message']}\"\n"
            append_block += f"    severity: {r['severity']}\n"
            append_block += f"    languages:\n"
            for lang in r["languages"]:
                append_block += f"      - {lang}\n"
            if "pattern" in r:
                append_block += f"    pattern: \"{r['pattern']}\"\n"
            if "pattern-regex" in r:
                append_block += f"    pattern-regex: \"{r['pattern-regex']}\"\n"

    if added > 0:
        with open(rules_file, "a", encoding="utf-8") as f:
            f.write(append_block)
        print(f"🔒 Auto-synthesized {added} static rule(s) into: {rules_file}")
    return added


def sync_antipatterns_md(bank_dir: Path, pattern_key: str, occurrences: int) -> None:
    """Register repeating pattern in antipatterns.md if not present."""
    ap_file = bank_dir / DEFAULT_ANTIPATTERNS_FILE
    content = ap_file.read_text(encoding="utf-8") if ap_file.exists() else "# Anti-Pattern Registry\n\n"

    if pattern_key in content:
        return

    entry = f"\n### AP-AUTO-{pattern_key.upper()}: Recurrent Incident ({occurrences} occurrences)\n"
    entry += f"- **Pattern:** `{pattern_key}`\n"
    entry += f"- **Detected:** Automatically registered by ACES Retrospective reflection.\n"
    entry += f"- **Prevention:** Enforce pre-commit check and verified rule in learned_rules.yaml.\n"

    with open(ap_file, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"⚠️ Documented recurrent anti-pattern in: {ap_file}")


def main():
    parser = argparse.ArgumentParser(description="Autonomous SDD Reflection & Memory Consolidation (ACES Loop)")
    parser.add_argument("--journal", default="JOURNAL.md", help="Path to JOURNAL.md")
    parser.add_argument("--bank", "--eb", default="experience_bank", dest="bank", help="Path to experience bank folder")
    parser.add_argument("--add-lesson", help="Directly add a new lesson (JSON string)")
    parser.add_argument("--no-scan", action="store_true", help="Skip scanning journal and git for incidents")
    args = parser.parse_args()

    bank_dir = Path(args.bank)
    journal_path = Path(args.journal)
    lessons = load_lessons(bank_dir)

    print(f"🧠 ACES Protocol: Experiential Memory Active ({len(lessons)} lessons in {bank_dir})")

    # 1. Handle explicit lesson addition
    if args.add_lesson:
        try:
            new_entry = json.loads(args.add_lesson)
            new_entry["id"] = f"L-{len(lessons) + 1:03d}"
            new_entry["timestamp"] = datetime.now().isoformat()
            lessons.append(new_entry)
            save_lessons(bank_dir, lessons)
        except Exception as e:
            print(f"🔴 Error parsing lesson JSON: {e}")
            sys.exit(1)

    # 2. Automated incident retrospective & pattern analysis
    if not args.no_scan:
        incidents = parse_journal_incidents(journal_path)
        git_fixes = scan_git_fixes()
        print(f"🔍 Retrospective Scan: Found {len(incidents)} journal incident marker(s) and {len(git_fixes)} fix commit(s).")

        # Aggregate patterns
        pattern_counts: Dict[str, int] = {}
        for inc in incidents:
            cat = categorize_pattern(inc["raw"])
            if cat:
                pattern_counts[cat] = pattern_counts.get(cat, 0) + 1

        for fix in git_fixes:
            cat = categorize_pattern(fix)
            if cat:
                pattern_counts[cat] = pattern_counts.get(cat, 0) + 1

        # Auto-Rule Synthesis for repeating patterns (>= 2 occurrences)
        rules_to_add = []
        for pat, count in pattern_counts.items():
            if count >= 2:
                print(f"⚡ Recurrent Pattern Detected ({count}x): '{pat}' -> Triggering Auto-Rule Synthesis")
                rule = synthesize_semgrep_rule(pat, count)
                if rule:
                    rules_to_add.append(rule)
                sync_antipatterns_md(bank_dir, pat, count)

        if rules_to_add:
            # Sync to architecture/rules/learned_rules.yaml
            sync_learned_rules_yaml(Path("architecture/rules/learned_rules.yaml"), rules_to_add)
            # Also sync to .semgrep/learned_rules.yaml if .semgrep directory exists
            if Path(".semgrep").exists():
                sync_learned_rules_yaml(Path(".semgrep/learned_rules.yaml"), rules_to_add)
        else:
            print("✨ No new recurring failure patterns requiring automated rule synthesis.")


if __name__ == "__main__":
    main()
