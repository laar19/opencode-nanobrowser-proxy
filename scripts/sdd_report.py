#!/usr/bin/env python3
"""
SDD evidence report (ai_autonomous_sdd).

Prints ONE Markdown block with verifiable evidence of the current work, ready to
paste into a RESULT message for a reviewer (human or coordinator AI) who cannot
run the code:

  * branch, HEAD, framework version, gate integrity
  * TDD audit verdict with violations/warnings and the commit cycle
  * test counts (and, with --run-tests, the real pytest result)
  * optimization runs (baseline -> best, keep/discard counts)
  * latest dead ends

The gate is checked by hash BEFORE any project code is loaded: if the project's
own copy of the gate was modified, its auditor is not executed and the report
is FAILED. A reviewer should run this script from the FRAMEWORK copy:

  python3 <framework>/ai_autonomous_sdd/templates/sdd_project_bootstrap/scripts/sdd_report.py --repo <project>

which also compares the project's gate with that trusted copy.

Only commit subjects, paths and counts are shown, never file contents, and every
line goes through a redaction filter (tokens, keys, e-mails, ID numbers).

  sdd_report.py [--repo .] [--base REF] [--run-tests] [--out FILE]

Last line: SDD_REPORT=PASSED|FAILED. Exit code 0 / 1 accordingly.
Standard library only.
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE_FILES = ("scripts/tdd_audit.py", "scripts/sdd_optimize.py", "scripts/sdd_report.py")

REDACTIONS = [
    re.compile(r"\b(?:glpat|ghp|gho|ghs|ghu|github_pat)[-_][A-Za-z0-9_\-]{10,}"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}"),
    re.compile(r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key)\s*[=:]\s*\S+"),
    re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+"),
    re.compile(r"(?i)\b(?:c[ée]dula|c\.?\s?i\.?)\s*:?\s*[VEJG]?-?\s*\d{6,9}\b"),
    re.compile(r"\b[VEJGvejg]-\d{6,9}\b"),
    re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def redact(text):
    for rx in REDACTIONS:
        text = rx.sub("[REDACTED]", text)
    return text


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(repo, *args):
    res = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return res.stdout.strip() if res.returncode == 0 else ""


def blob(repo, rel):
    res = subprocess.run(["git", "-C", repo, "show", f"HEAD:./{rel}"], capture_output=True)
    return res.stdout if res.returncode == 0 else None


def gate_status(repo, manifest):
    """Checked WITHOUT importing any project code (a tampered gate must not judge itself).

    Returns (problems, trusted_line). trusted_line compares the project's gate with the
    copy this report is running from, when that copy lives outside the project.
    """
    import hashlib
    problems, same, diff = [], [], []
    files = manifest.get("files", {}) or {}
    for rel in GATE_FILES:
        data = blob(repo, rel)
        if rel in files:
            if data is None:
                problems.append(f"{rel} removed")
            elif hashlib.sha256(data).hexdigest() != files[rel]:
                problems.append(f"{rel} modified outside sdd_adopt")
        trusted = HERE / Path(rel).name
        if data is not None and outside_repo(repo) and trusted.exists():
            (same if hashlib.sha256(data).digest() == hashlib.sha256(trusted.read_bytes()).digest() else diff).append(rel)
    line = None
    if outside_repo(repo):
        if diff:
            problems.append(f"{', '.join(diff)} differs from the framework copy at {HERE} "
                            "(tampered, or the project is outdated: upgrade it with sdd_adopt)")
        elif same:
            line = f"identical to the framework copy at {HERE}"
    return problems, line


def outside_repo(repo):
    try:
        HERE.relative_to(Path(repo).resolve())
        return False
    except ValueError:
        return True


def count_tests(repo):
    audit = load("tdd_audit")
    files = [f for f in git(repo, "ls-files").splitlines() if audit.classify(f) == "test"]
    return audit.test_strength(repo, "HEAD", files), len(files)


def run_tests(repo):
    py = os.path.join(repo, ".venv", "bin", "python")
    py = py if os.path.exists(py) else sys.executable
    res = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--ignore=tests/e2e"],
                         cwd=repo, capture_output=True, text=True, timeout=1800,
                         env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    lines = [l for l in (res.stdout + res.stderr).splitlines() if l.strip()]
    tail = lines[-1] if lines else "(no output)"
    return res.returncode in (0, 5), res.returncode, tail


def optimization_summaries(repo):
    out = []
    base = Path(repo) / "optimize"
    if not base.is_dir():
        return out
    opt = load("sdd_optimize")
    opt.ROOT = Path(repo)
    for cfg in sorted(base.glob("*/config.json")):
        name = cfg.parent.name
        try:
            out.append(opt.summary(name))
        except (SystemExit, Exception) as exc:  # a broken run must not break the report
            out.append({"name": name, "error": str(exc)})
    return out


def dead_ends(repo, n=5):
    p = Path(repo) / "experience_bank" / "dead_ends.md"
    if not p.exists():
        return []
    return [l for l in p.read_text(encoding="utf-8", errors="ignore").splitlines() if l.startswith("- ")][-n:]


def build(repo, base=None, with_tests=False):
    manifest = {}
    raw = git(repo, "show", "HEAD:./.sdd/framework.json")
    if raw:
        try:
            manifest = json.loads(raw)
        except json.JSONDecodeError:
            pass
    gate_problems, trusted_line = gate_status(repo, manifest)
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    head = git(repo, "rev-parse", "--short", "HEAD")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    header = [f"## SDD report — `{branch}` @ `{head}` ({ts})", "",
              f"- Framework: ai_autonomous_sdd `{manifest.get('framework_version', 'unknown')}` "
              f"(commit `{manifest.get('framework_commit') or '?'}`), commands: `{manifest.get('make_cmd', 'make')}`"]
    if gate_problems and not outside_repo(repo):
        # This report runs from the project's own (possibly tampered) gate: do not execute it.
        L = header + [f"- Gate: CHANGED — {'; '.join(gate_problems)}",
                      "- TDD audit: NOT RUN (the verification gate was modified; it cannot certify itself). "
                      "Restore it with sdd_adopt, or verify from the framework copy: "
                      "python3 <framework>/ai_autonomous_sdd/templates/sdd_project_bootstrap/scripts/sdd_report.py --repo <project>",
                      "SDD_REPORT=FAILED"]
        return False, "\n".join(redact(l) for l in L) + "\n"
    try:
        audit = load("tdd_audit")
    except Exception as exc:  # noqa: BLE001 - a broken auditor must yield a FAILED report, not a crash
        L = header + [f"- TDD audit: NOT RUN (could not load the auditor: {type(exc).__name__})", "SDD_REPORT=FAILED"]
        return False, "\n".join(redact(l) for l in L) + "\n"
    result = audit.audit(repo, base, run=False)
    start, _ = audit.detect_range_start(repo, base)
    cycle = [git(repo, "show", "-s", "--format=%h %s", sha) for sha in audit.commits_in_range(repo, start)]
    (n_tests, n_asserts), n_files = count_tests(repo)

    audit_ok = not result["violations"]
    ok = audit_ok and not gate_problems
    L = list(header)
    L.append(f"- Gate: {'OK' if not gate_problems else 'CHANGED'}"
             + (f" — {trusted_line}" if trusted_line and not gate_problems else "")
             + ("" if not gate_problems else " — " + "; ".join(gate_problems)))
    L.append(f"- TDD audit: {'PASSED' if audit_ok else 'FAILED'} — {result['scope']}, {result['commits_checked']} commit(s), "
             f"{len(result['violations'])} violation(s), {len(result['warnings'])} warning(s)")
    for v in result["violations"]:
        L.append(f"  - ❌ {v}")
    for w in result["warnings"]:
        L.append(f"  - ⚠️ {w}")
    L.append(f"- Tests in repo: {n_tests} test(s), {n_asserts} assertion(s) in {n_files} file(s)")
    if with_tests:
        t_ok, rc, tail = run_tests(repo)
        ok = ok and t_ok
        L.append(f"- Test run (pytest, excluding tests/e2e): {'PASSED' if t_ok else 'FAILED'} (exit {rc}) — {tail}")
    L.append("")
    L.append("### Commit cycle")
    L.append("```")
    L.extend(cycle or ["(no commits in range)"])
    L.append("```")
    opts = optimization_summaries(repo)
    if opts:
        L.append("")
        L.append("### Optimizations")
        for s in opts:
            if s.get("error"):
                L.append(f"- optimize/{s['name']}: error reading results ({s['error']})")
            elif s.get("baseline") is None:
                L.append(f"- optimize/{s['name']}: no baseline yet")
            else:
                c = s["counts"]
                L.append(f"- optimize/{s['name']}: {s['metric']} {s['baseline']} -> {s['best']} "
                         f"({s['improvement_pct']:+.2f}%), {s['iterations']}/{s['budget']} experiments "
                         f"(keep {c['keep']}, simplify {c['simplify']}, discard {c['discard']}, crash {c['crash']}, "
                         f"rejected {c['rejected']}), judge {'OK' if s['judge_ok'] else 'CHANGED'}")
    de = dead_ends(repo)
    if de:
        L.append("")
        L.append("### Latest dead ends")
        L.extend(de)
    L.append("")
    L.append("Review order: 1) test result, 2) test code, 3) commit cycle above, 4) production code.")
    L.append(f"SDD_REPORT={'PASSED' if ok else 'FAILED'}")
    return ok, "\n".join(redact(l) for l in L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Markdown evidence report for reviewers.")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default=os.environ.get("SDD_BASE"))
    ap.add_argument("--run-tests", action="store_true")
    ap.add_argument("--out", help="Also write the report to this file")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    if not git(repo, "rev-parse", "--verify", "-q", "HEAD"):
        print("❌ sdd_report: not a git repository with commits", file=sys.stderr)
        return 2
    ok, text = build(repo, a.base, a.run_tests)
    print(text, end="")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text, encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
