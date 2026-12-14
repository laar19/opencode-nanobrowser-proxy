#!/usr/bin/env python3
"""
SDD environment doctor (ai_autonomous_sdd).

Checks the GLOBAL tools the methodology needs and, if something is missing,
prints ONE single shell command the human can paste:

    HUMAN_ACTION: sudo apt-get update && sudo apt-get install -y ... && ...

Agents must never run that command themselves (it may use sudo or change
global configuration). Project-local setup is `make setup`, which agents can
run.

Exit codes: 0 = everything present, 2 = human action required.
Standard library only.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

OPENSPEC_PKG = "@fission-ai/openspec@latest"
NODE_MIN = (22, 20)  # @fission-ai/openspec engines: node >= 22.20.0
NODESOURCE = "curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt-get install -y nodejs"
PLAYWRIGHT_LIBS = ("libnss3.so", "libatk-1.0.so.0", "libgbm.so.1")


def _run(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return res.returncode, res.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def _node_version():
    if not shutil.which("node"):
        return None
    rc, out = _run(["node", "--version"])
    m = re.match(r"v?(\d+)\.(\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if rc == 0 and m else None


def _npm_global_packages():
    if not shutil.which("npm"):
        return {}
    rc, out = _run(["npm", "ls", "-g", "--depth=0", "--json"])
    try:
        return json.loads(out).get("dependencies", {}) or {}
    except (json.JSONDecodeError, AttributeError):
        return {}


def _npm_prefix_writable():
    if not shutil.which("npm"):
        return False
    rc, prefix = _run(["npm", "config", "get", "prefix"])
    if rc != 0 or not prefix:
        return False
    target = os.path.join(prefix, "lib", "node_modules")
    return os.access(target if os.path.isdir(target) else prefix, os.W_OK)


def _python_venv_ok():
    rc, _ = _run(["python3", "-c", "import venv, ensurepip"])
    return rc == 0


def _git_identity_missing():
    if not shutil.which("git"):
        return True
    _, name = _run(["git", "config", "user.name"])
    _, email = _run(["git", "config", "user.email"])
    return not (name and email)


def _playwright_deps_missing():
    rc, out = _run(["ldconfig", "-p"])
    if rc != 0:
        return False  # cannot tell; Playwright will report it itself
    return any(lib not in out for lib in PLAYWRIGHT_LIBS)


def gather_status(e2e=False):
    missing_apt = []
    for cmd, pkg in (("git", "git"), ("make", "make"), ("python3", "python3")):
        if not shutil.which(cmd):
            missing_apt.append(pkg)
    if shutil.which("python3") and not _python_venv_ok():
        missing_apt.append("python3-venv")
    node = _node_version()
    npm_globals = _npm_global_packages()
    wrong_openspec = "openspec" in npm_globals  # unrelated npm package that also installs an `openspec` binary
    return {
        "apt": bool(shutil.which("apt-get")),
        "missing_apt": missing_apt,
        "node_ok": node is not None and node >= NODE_MIN and bool(shutil.which("npm")),
        "node_version": ".".join(map(str, node)) if node else None,
        "need_openspec": wrong_openspec or not shutil.which("openspec"),
        "wrong_openspec": wrong_openspec,
        "npm_prefix_writable": _npm_prefix_writable(),
        "need_semgrep": not shutil.which("semgrep"),
        "pipx": bool(shutil.which("pipx")),
        "need_git_identity": _git_identity_missing(),
        "need_playwright_deps": bool(e2e) and _playwright_deps_missing(),
    }


def build_human_action(status):
    """Compose ONE shell line with everything the human must run, or None."""
    parts = []
    apt_pkgs = list(status.get("missing_apt", []))
    if status.get("need_semgrep") and not status.get("pipx"):
        apt_pkgs.append("pipx")
    if apt_pkgs:
        if status.get("apt"):
            parts.append("sudo apt-get update && sudo apt-get install -y " + " ".join(apt_pkgs))
        else:
            parts.append("echo 'Install with your package manager: " + " ".join(apt_pkgs) + "'")
    if not status.get("node_ok") and (status.get("need_openspec") or status.get("wrong_openspec")):
        parts.append(NODESOURCE if status.get("apt") else "echo 'Install Node.js >= 22.20 (e.g. via nvm)'")
    sudo_npm = "" if status.get("npm_prefix_writable") else "sudo "
    if status.get("wrong_openspec"):
        parts.append(f"{sudo_npm}npm uninstall -g openspec")
    if status.get("need_openspec"):
        if status.get("npm_prefix_writable"):
            parts.append(f"npm install -g {OPENSPEC_PKG}")
        else:
            parts.append(f"npm config set prefix ~/.local && npm install -g {OPENSPEC_PKG}")
    if status.get("need_semgrep"):
        parts.append("pipx install semgrep && pipx ensurepath")
    if status.get("need_git_identity"):
        parts.append('git config --global user.name "TU NOMBRE" && git config --global user.email "tu@correo"')
    if status.get("need_playwright_deps"):
        parts.append("sudo .venv/bin/python -m playwright install-deps chromium")
    return " && ".join(parts) if parts else None


def warnings_for(status):
    w = []
    if not status.get("node_ok") and status.get("apt") and (status.get("need_openspec") or status.get("wrong_openspec")):
        w.append("The Node.js step pipes the NodeSource setup script into `sudo bash`: review it first if you prefer "
                 "(https://deb.nodesource.com/setup_22.x) or install Node >= 22.20 with nvm instead.")
    if status.get("wrong_openspec"):
        w.append("A global npm package named `openspec` (NOT the Fission-AI OpenSpec CLI) is installed and shadows "
                 "the real `openspec` command. It will be uninstalled.")
    if status.get("need_git_identity"):
        w.append('Replace "TU NOMBRE" and "tu@correo" with your real git identity before running the command.')
    if status.get("need_openspec") and not status.get("npm_prefix_writable"):
        w.append("npm global installs will go to ~/.local (no sudo). Make sure ~/.local/bin is in your PATH.")
    if status.get("need_semgrep"):
        w.append("After `pipx ensurepath`, open a new terminal so semgrep is on PATH.")
    return w


def main():
    ap = argparse.ArgumentParser(description="Check global tools needed by ai_autonomous_sdd.")
    ap.add_argument("--e2e", action="store_true", help="Also check system libraries for Playwright browsers")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    status = gather_status(args.e2e)
    action = build_human_action(status)
    if args.json:
        print(json.dumps({"status": status, "human_action": action, "warnings": warnings_for(status)}, indent=2))
        return 2 if action else 0

    checks = [
        ("git / make / python3 / venv", not status["missing_apt"]),
        (f"node >= {NODE_MIN[0]}.{NODE_MIN[1]} (found: {status['node_version'] or 'none'})", status["node_ok"]),
        ("openspec (@fission-ai/openspec)", not status["need_openspec"]),
        ("semgrep", not status["need_semgrep"]),
        ("git user.name / user.email", not status["need_git_identity"]),
    ]
    if args.e2e:
        checks.append(("Playwright system libraries", not status["need_playwright_deps"]))
    print("🔍 ai_autonomous_sdd doctor")
    for label, ok in checks:
        print(f"   {'🟢' if ok else '🔴'} {label}")
    if not action:
        print("✅ All global tools present. Project-local setup: make setup")
        return 0
    for w in warnings_for(status):
        print(f"   ⚠️  {w}")
    print("\nRun this single command (then re-run `make doctor`):")
    print(f"HUMAN_ACTION: {action}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
