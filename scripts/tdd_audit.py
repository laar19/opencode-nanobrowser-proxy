#!/usr/bin/env python3
"""
TDD commit auditor (ai_autonomous_sdd).

Proves from git history that an agent followed RED -> GREEN -> REFACTOR:

  test(scope):     [RED] [Task 3/8] <what the test expects>      -> only test files
  feat(scope):     [GREEN] [Task 3/8] <minimal implementation>   -> no test files
  refactor(scope): [REFACTOR] [Task 3/8] <cleanup>               -> after a GREEN
  perf(scope):     [OPTIMIZE] <hypothesis> (metric a -> b)       -> made by sdd_optimize.py

Locked evaluator (always on):
  * Gate files (tdd_audit.py, sdd_optimize.py, sdd_report.py) must match the
    hashes recorded in .sdd/framework.json by sdd_adopt.
  * Outside [RED], no commit may reduce the number of tests or assertions
    unless its subject says [TESTS-REDUCED] <reason> (reported for review).
  * [OPTIMIZE] commits may not touch tests or optimize/ (the judge), and an
    optimization judge (optimize/<name>/) may not be modified after creation.
  * Framework adoption/upgrade commits (they change .sdd/framework.json) are
    exempt for the files listed in that manifest, and are reported.

Rules (structural mode, always on):
  * [RED] must touch at least one test file and no production code.
  * [GREEN] must not touch tests and must follow an open [RED] of the same task.
  * [REFACTOR] must follow a [GREEN] of the same task.
  * Untagged commits may only touch docs, specs, and build/config files.
    Escape hatch: put [NO-TDD] in the subject (generated code, hotfixes...);
    it is reported as a warning so a human can review it.

With --run it also checks out every RED/GREEN/REFACTOR commit in a temporary
git worktree and executes the tests:
  * RED: the tests it adds must FAIL (an import/collection error is accepted
    with a warning: the module may not exist yet).
  * GREEN / REFACTOR: the whole suite (excluding tests/e2e) must PASS.

Range audited: commits since the branch left the base branch (auto-detected:
origin/HEAD, desarrollo, develop, main, master; override with --base or
SDD_BASE). On the base branch itself: commits since the framework was adopted
(the commit that added .sdd/framework.json).

Exit code: 0 = no violations, 1 = violations, 2 = usage/git error.
Standard library only.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import PurePosixPath

PHASE_RE = re.compile(r"\[(RED|GREEN|REFACTOR|OPTIMIZE)\]", re.IGNORECASE)
TESTS_REDUCED_RE = re.compile(r"\[TESTS-REDUCED\]", re.IGNORECASE)
TEST_FN_RE = re.compile(r"^\s*(?:async\s+)?def\s+test_\w*|\b(?:it|test)\s*\(", re.MULTILINE)
ASSERT_RE = re.compile(r"\bassert\b|\bexpect\s*\(|self\.assert\w+\s*\(|pytest\.raises|\.should\b")
# The verification gate itself: may only change through sdd_adopt (hash recorded in the manifest).
GATE_FILES = ("scripts/tdd_audit.py", "scripts/sdd_optimize.py", "scripts/sdd_report.py")
MANIFEST = ".sdd/framework.json"
NO_TDD_RE = re.compile(r"\[NO-TDD\]", re.IGNORECASE)
TASK_RE = re.compile(r"\[(?:task|t)\s*#?\s*([\w.\-]+?)(?:\s*/\s*\d+)?\]", re.IGNORECASE)

TEST_NAME_RE = re.compile(r"^(test_.*\.py|.*_test\.py|conftest\.py|.*\.(test|spec)\.[cm]?[jt]sx?)$")
DOC_SUFFIXES = {".md", ".rst", ".adoc"}
DOC_DIRS = {"openspec", "docs", "experience_bank", ".sdd", "knowledge_base", "handoffs", "optimize", "logs"}
INFRA_NAMES = {
    "makefile", "dockerfile", ".gitignore", ".dockerignore", ".semgrepignore", "license",
    "setup.py", "manage.py", ".env.example", "procfile", ".editorconfig", ".python-version",
}
INFRA_SUFFIXES = {".mk", ".toml", ".cfg", ".ini", ".yml", ".yaml", ".lock", ".json", ".txt"}
INFRA_DIRS = {".github", ".gitlab", ".vscode", "migrations", "alembic"}


def classify(path):
    """Return 'test', 'neutral' (docs/specs/config) or 'prod'."""
    p = PurePosixPath(path)
    parts = [x.lower() for x in p.parts]
    name = p.name.lower()
    if "tests" in parts[:-1] or "test" in parts[:-1] or "__tests__" in parts[:-1] or TEST_NAME_RE.match(name):
        return "test"
    if p.suffix.lower() in DOC_SUFFIXES or (parts and parts[0] in DOC_DIRS):
        return "neutral"
    if name in INFRA_NAMES or p.suffix.lower() in INFRA_SUFFIXES or any(d in INFRA_DIRS for d in parts[:-1]):
        return "neutral"
    if name.startswith("requirements") or name.startswith("."):
        return "neutral"
    return "prod"


def git(repo, *args, check=True):
    res = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {res.stderr.strip()}")
    return res.stdout.strip()


def ref_exists(repo, ref):
    return subprocess.run(["git", "-C", repo, "rev-parse", "--verify", "-q", ref + "^{commit}"],
                          capture_output=True).returncode == 0


NOTHING = "__nothing__"


def adoption_commit(repo):
    out = git(repo, "log", "--diff-filter=A", "--format=%H", "--", ".sdd/framework.json", check=False)
    return out.splitlines()[-1] if out else None


def is_ancestor(repo, a, b):
    return subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", a, b],
                          capture_output=True).returncode == 0


def commits_in_range(repo, start):
    """Non-merge commits to audit, oldest first, touching the project folder only.

    From the adoption commit we use --ancestry-path: commits merged in from branches that
    started before the adoption are not under the methodology and are skipped, while any
    branch created after it is still audited when merged (unlike --first-parent).
    """
    if start == NOTHING:
        return []
    args = ["rev-list", "--reverse", "--no-merges"]
    if start:
        if start == adoption_commit(repo):
            args.append("--ancestry-path")
        args.append(f"{start}..HEAD")
    else:
        args.append("HEAD")
    return git(repo, *args, "--", ".", check=False).split()


def detect_range_start(repo, base):
    """Return (start_commit_or_None, description)."""
    current = git(repo, "rev-parse", "--abbrev-ref", "HEAD", check=False)
    adopted = adoption_commit(repo)
    candidates = []
    if base:
        candidates.append(base)
    else:
        origin_head = git(repo, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD", check=False)
        if origin_head:
            candidates.append(origin_head)
        candidates += ["desarrollo", "develop", "main", "master",
                       "origin/desarrollo", "origin/develop", "origin/main", "origin/master"]
    for cand in candidates:
        if not ref_exists(repo, cand):
            continue
        if cand == current or cand.split("/", 1)[-1] == current:
            continue
        mb = git(repo, "merge-base", "HEAD", cand, check=False)
        if mb:
            if adopted and is_ancestor(repo, adopted, "HEAD") and not is_ancestor(repo, adopted, mb):
                # The branch started before the adoption: only what descends from the adoption counts.
                return adopted, f"commits since ai_autonomous_sdd was adopted (branch from '{cand}')"
            return mb, f"commits since branching from '{cand}'"
    if adopted:
        return adopted, "commits since ai_autonomous_sdd was adopted"
    if os.path.exists(os.path.join(repo, ".sdd", "framework.json")):
        return NOTHING, "nothing yet: the adoption is not committed"
    return None, "whole history (no base branch or adoption commit found)"


def changed_files(repo, sha):
    # --relative: paths relative to the project folder, and only files inside it.
    out = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", "--relative", sha)
    return [f for f in out.splitlines() if f]


def show(repo, sha, path):
    # "./" makes the path relative to the project folder, not to the git root (monorepos).
    res = subprocess.run(["git", "-C", repo, "show", f"{sha}:./{path}"], capture_output=True)
    return res.stdout if res.returncode == 0 else None


def parent_of(repo, sha):
    out = git(repo, "rev-list", "--parents", "-n", "1", sha).split()
    return out[1] if len(out) > 1 else None


def test_strength(repo, sha, paths):
    """(number of tests, number of assertions) in `paths` at commit `sha` (None = before root)."""
    n_tests = n_asserts = 0
    if sha is None:
        return 0, 0
    for p in paths:
        data = show(repo, sha, p)
        if data is None:
            continue
        text = data.decode("utf-8", errors="ignore")
        n_tests += len(TEST_FN_RE.findall(text))
        n_asserts += len(ASSERT_RE.findall(text))
    return n_tests, n_asserts


def manifest_files_at(repo, sha):
    data = show(repo, sha, MANIFEST)
    if not data:
        return {}
    try:
        return json.loads(data.decode("utf-8")).get("files", {}) or {}
    except (json.JSONDecodeError, AttributeError):
        return {}


def check_gate(repo):
    """Violations if gate files at HEAD differ from the hashes in the manifest at HEAD."""
    out = []
    files = manifest_files_at(repo, "HEAD")
    for rel in GATE_FILES:
        if rel not in files:
            continue
        data = show(repo, "HEAD", rel)
        if data is None:
            out.append(f"gate file removed: {rel} (restore it with sdd_adopt)")
        elif hashlib.sha256(data).hexdigest() != files[rel]:
            out.append(f"gate file modified outside sdd_adopt: {rel} "
                       "(the verification gate must not be edited by the agent; restore it with sdd_adopt)")
    return out


def task_key(subject):
    m = TASK_RE.search(subject)
    return m.group(1).lower() if m else None


def run_pytest(repo, sha, python, targets):
    """Run pytest at `sha` in a temporary worktree. Returns (returncode, output)."""
    tmp = tempfile.mkdtemp(prefix="tdd_audit_")
    wt = os.path.join(tmp, "wt")
    try:
        git(repo, "worktree", "add", "-q", "--detach", wt, sha)
        proj = os.path.join(wt, git(repo, "rev-parse", "--show-prefix"))  # project subfolder inside the repo
        env = dict(os.environ)
        # Make the worktree's code win over an editable install of the main checkout.
        paths = [proj, os.path.join(proj, "src")]
        if env.get("PYTHONPATH"):
            paths.append(env["PYTHONPATH"])
        env["PYTHONPATH"] = os.pathsep.join(paths)
        cmd = [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--ignore=tests/e2e", *targets]
        res = subprocess.run(cmd, cwd=proj, capture_output=True, text=True, env=env, timeout=1800)
        return res.returncode, res.stdout + res.stderr
    finally:
        subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)


def audit(repo, base=None, run=False, python=None):
    python = python or sys.executable
    start, scope = detect_range_start(repo, base)
    violations, warnings, log = [], [], []
    if start == NOTHING:
        shas = []
        warnings.append("commit the adoption (.sdd/framework.json) so the audit has a starting point; "
                        "history before adopting ai_autonomous_sdd is not audited")
    else:
        shas = commits_in_range(repo, start)

    open_red = {}      # task key -> sha of RED without GREEN yet
    greened = set()    # task keys that reached GREEN
    last_green_key = None

    for sha in shas:
        subject = git(repo, "log", "-1", "--format=%s", sha)
        short = sha[:8]
        files = changed_files(repo, sha)
        where = f"{short} \"{subject}\""
        if MANIFEST in files:
            fw = set(manifest_files_at(repo, sha)) | {MANIFEST}
            fw_changed = [f for f in files if f in fw]
            gate_changed = [f for f in fw_changed if f in GATE_FILES]
            warnings.append(f"{where}: framework adoption/upgrade commit ({len(fw_changed)} framework file(s))"
                            + (f"; GATE CHANGED: {', '.join(gate_changed)} (verify it came from sdd_adopt)"
                               if gate_changed else ""))
            files = [f for f in files if f not in fw]
        parent = parent_of(repo, sha)
        judge = [f for f in files if f.startswith("optimize/") and not f.endswith("results.tsv")
                 and "/discarded/" not in f]
        judge_modified = [f for f in judge if parent and show(repo, parent, f) is not None]
        kinds = {f: classify(f) for f in files}
        tests = [f for f, k in kinds.items() if k == "test"]
        prod = [f for f, k in kinds.items() if k == "prod"]
        m = PHASE_RE.search(subject)
        phase = m.group(1).upper() if m else None
        key = task_key(subject)

        if tests and phase not in ("RED", "GREEN"):
            before = test_strength(repo, parent, tests)
            after = test_strength(repo, sha, tests)
            if after[0] < before[0] or after[1] < before[1]:
                detail = (f"tests {before[0]}->{after[0]}, assertions {before[1]}->{after[1]}")
                if TESTS_REDUCED_RE.search(subject):
                    warnings.append(f"{where}: [TESTS-REDUCED] review it: {detail}")
                else:
                    violations.append(f"{where}: commit weakens the tests ({detail}); "
                                      "only [RED] adds tests, and reductions need [TESTS-REDUCED] <reason>")
        if judge_modified and phase != "OPTIMIZE":
            violations.append(f"{where}: optimization judge modified after creation: {', '.join(judge_modified)}")

        if phase == "RED":
            if not tests:
                violations.append(f"{where}: [RED] commit adds no test files")
            if prod:
                violations.append(f"{where}: [RED] commit touches production code: {', '.join(prod)}")
            open_red[key or f"_anon_{sha}"] = sha
            if run and tests:
                py_tests = [t for t in tests if t.endswith(".py") and not t.startswith("tests/e2e/")
                            and os.path.basename(t) != "conftest.py"]
                if py_tests:
                    rc, out = run_pytest(repo, sha, python, py_tests)
                    if rc == 0:
                        violations.append(f"{where}: [RED] test already passes before the implementation, so it proves nothing")
                    elif rc == 1:
                        log.append(f"{short} RED fails as expected")
                    elif rc == 2 and re.search(r"ImportError|ModuleNotFoundError|errors? during collection", out):
                        warnings.append(f"{where}: [RED] fails with an import/collection error, not an assertion "
                                        "(acceptable only if the module/function does not exist yet)")
                    else:
                        violations.append(f"{where}: [RED] tests could not run correctly (pytest exit {rc})")

        elif phase == "GREEN":
            if tests:
                violations.append(f"{where}: [GREEN] commit modifies test files: {', '.join(tests)}")
            if not prod:
                warnings.append(f"{where}: [GREEN] commit changes no production code")
            if key and key in open_red:
                open_red.pop(key)
            elif not key and open_red:
                open_red.pop(next(reversed(list(open_red))))
            else:
                violations.append(f"{where}: [GREEN] without a preceding [RED] for task '{key or '?'}'")
            greened.add(key)
            last_green_key = key
            if run:
                rc, out = run_pytest(repo, sha, python, [])
                if rc == 0:
                    log.append(f"{short} GREEN passes")
                elif rc == 5:
                    warnings.append(f"{where}: [GREEN] no tests collected")
                else:
                    violations.append(f"{where}: [GREEN] test suite does not pass (pytest exit {rc})")

        elif phase == "OPTIMIZE":
            if tests:
                violations.append(f"{where}: [OPTIMIZE] commit modifies test files: {', '.join(tests)}")
            if judge:
                violations.append(f"{where}: [OPTIMIZE] commit modifies the optimization judge: {', '.join(judge)}")
            if run:
                rc, _ = run_pytest(repo, sha, python, [])
                if rc not in (0, 5):
                    violations.append(f"{where}: [OPTIMIZE] broke the test suite (pytest exit {rc})")

        elif phase == "REFACTOR":
            if (key and key not in greened) or (not key and last_green_key is None and not greened):
                violations.append(f"{where}: [REFACTOR] before any [GREEN] for task '{key or '?'}'")
            if run:
                rc, _ = run_pytest(repo, sha, python, [])
                if rc not in (0, 5):
                    violations.append(f"{where}: [REFACTOR] broke the test suite (pytest exit {rc})")

        else:
            if NO_TDD_RE.search(subject):
                if prod:
                    warnings.append(f"{where}: [NO-TDD] production change without tests, review it: {', '.join(prod)}")
            elif prod:
                violations.append(f"{where}: production code changed outside the TDD cycle "
                                  f"(tag it [RED]/[GREEN]/[REFACTOR] or [NO-TDD]): {', '.join(prod)}")
            elif tests:
                warnings.append(f"{where}: test files changed without a [RED]/[REFACTOR] tag")

    violations.extend(check_gate(repo))

    for k, sha in open_red.items():
        label = "?" if k.startswith("_anon_") else k
        warnings.append(f"{sha[:8]}: [RED] for task '{label}' has no [GREEN] yet (task in progress?)")

    return {
        "scope": scope,
        "commits_checked": len(shas),
        "violations": violations,
        "warnings": warnings,
        "log": log,
        "run_mode": run,
    }


def main():
    ap = argparse.ArgumentParser(description="Audit git history for RED -> GREEN -> REFACTOR discipline.")
    ap.add_argument("--repo", default=".", help="Repository to audit (default: current dir)")
    ap.add_argument("--base", default=os.environ.get("SDD_BASE"), help="Base branch/ref (default: auto-detect)")
    ap.add_argument("--run", action="store_true", help="Also re-run tests at each RED/GREEN/REFACTOR commit")
    ap.add_argument("--python", default=None, help="Python used to run pytest in --run mode (default: this one)")
    ap.add_argument("--json", action="store_true", help="Machine-readable output")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    try:
        git(repo, "rev-parse", "--git-dir")
        if not git(repo, "rev-parse", "--verify", "-q", "HEAD", check=False):
            raise RuntimeError("repository has no commits yet")
        report = audit(repo, args.base, args.run, args.python)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}))
        else:
            print(f"❌ tdd-audit: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        mode = " + test re-execution" if report["run_mode"] else ""
        print(f"🔍 TDD audit ({report['scope']}{mode}): {report['commits_checked']} commit(s)")
        for line in report["log"]:
            print(f"   ✓ {line}")
        for w in report["warnings"]:
            print(f"   ⚠️  {w}")
        for v in report["violations"]:
            print(f"   ❌ {v}")
        if report["violations"]:
            print(f"❌ TDD audit failed: {len(report['violations'])} violation(s).")
        else:
            print("✅ TDD audit passed.")
    return 1 if report["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
