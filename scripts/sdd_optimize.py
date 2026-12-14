#!/usr/bin/env python3
"""
OPTIMIZE phase (ai_autonomous_sdd): Karpathy's keep/discard loop, made safe.

The agent only proposes and edits; THIS SCRIPT runs the tests and the locked
benchmark and decides. One call = one experiment, so it fits agents that must
report a heartbeat between commands.

  sdd_optimize.py init NAME --metric M --direction lower|higher --bench "CMD"
                  --paths "src/a.py,src/b/" [--test-cmd "make test"] [--min-delta 0.02]
                  [--budget 20] [--timeout 240] [--goal "text"]
      Creates optimize/NAME/{config.json,program.md}. Commit them: they are the
      JUDGE and must not change afterwards (tdd_audit flags it, steps refuse).

  sdd_optimize.py baseline NAME [--force]
      Tests must pass; runs the benchmark on the current code and records it.

  sdd_optimize.py step NAME -m "hypothesis"
      Evaluates the agent's uncommitted edits:
        rejected : edits outside --paths              -> reverted (patch saved)
        crash    : tests fail / bench fails or times out -> reverted (patch saved)
        keep     : improves >= min_delta, confirmed by a 2nd run -> commit
                   "perf(NAME): [OPTIMIZE] <hypothesis> (metric a -> b)"
        simplify : same metric within min_delta and fewer lines -> commit
        discard  : otherwise -> reverted (patch saved in optimize/NAME/discarded/,
                   entry appended to experience_bank/dead_ends.md)

  sdd_optimize.py status NAME [--json]

The benchmark command must print the metric as `METRIC=<number>` (or
`<metric>=<number>`) on a line of its output. Commands come from config.json,
which is part of the committed judge.

Output lines for agents: OPT_STATUS=..., OPT_BEST=..., OPT_ITER=n/budget.
Exit codes: 0 ok, 1 usage/state error, 3 BUDGET_EXHAUSTED, 4 JUDGE_CHANGED, 5 JUDGE_TOO_NOISY
(the baseline runs the benchmark 3 times; if its spread exceeds min_delta, gains would be noise).
Nothing is ever lost: discarded edits are kept as patches. Standard library only.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
TSV_HEADER = "iter\tcommit\tmetric\tdelta_pct\tstatus\tlines_added\tlines_removed\tts_utc\tdescription\n"
STATUSES = ("keep", "simplify", "discard", "crash", "rejected")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(cmd, timeout=None, check=False):
    # Project root (and src/) first on the path: a bench.py inside optimize/<name>/ can import the project.
    paths = [str(ROOT), str(ROOT / "src")] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join(paths)}
    res = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=ROOT, capture_output=True, text=True,
                         timeout=timeout, env=env)
    if check and res.returncode != 0:
        raise RuntimeError(f"{cmd}: {res.stderr.strip()}")
    return res


def git(*args, check=True):
    return run(["git", *args], check=check).stdout.strip()


def odir(name):
    return ROOT / "optimize" / name


def load_config(name):
    p = odir(name) / "config.json"
    if not p.exists():
        raise SystemExit(f"❌ optimize/{name}/config.json not found. Run: sdd_optimize.py init {name} ...")
    return json.loads(p.read_text(encoding="utf-8"))


def judge_files(name):
    d = odir(name)
    return sorted(p for p in d.rglob("*") if p.is_file() and p.name != "results.tsv"
                  and "discarded" not in p.relative_to(d).parts)


def judge_hash(name):
    """Hash of the COMMITTED judge (HEAD content), so uncommitted edits also count as changes."""
    h = hashlib.sha256()
    for p in judge_files(name):
        rel = p.relative_to(ROOT).as_posix()
        committed = run(["git", "show", f"HEAD:./{rel}"])
        if committed.returncode != 0 or committed.stdout != p.read_text(encoding="utf-8", errors="ignore"):
            return None  # uncommitted or modified judge
        h.update(rel.encode())
        h.update(committed.stdout.encode())
    return h.hexdigest()


def read_results(name):
    p = odir(name) / "results.tsv"
    meta, rows = {}, []
    if not p.exists():
        return meta, rows
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            k, _, v = line[2:].partition("=")
            meta[k.strip()] = v.strip()
        elif line and not line.startswith("iter\t"):
            cols = line.split("\t")
            rows.append(dict(zip(TSV_HEADER.strip().split("\t"), cols)))
    return meta, rows


def write_results(name, meta, rows):
    lines = [f"# {k}={v}\n" for k, v in meta.items()] + [TSV_HEADER]
    for r in rows:
        lines.append("\t".join(str(r.get(c, "")) for c in TSV_HEADER.strip().split("\t")) + "\n")
    (odir(name) / "results.tsv").write_text("".join(lines), encoding="utf-8")


def best_of(meta, rows):
    best = float(meta["baseline"])
    for r in rows:
        if r["status"] == "keep":
            best = float(r["metric"])
    return best


def parse_metric(output, metric):
    found = None
    for line in output.splitlines():
        m = re.match(rf"\s*(?:METRIC|{re.escape(metric)})\s*[=:]\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*$", line)
        if m:
            found = float(m.group(1))
    return found


def bench(cfg):
    try:
        res = run(cfg["bench"], timeout=cfg["timeout"])
    except subprocess.TimeoutExpired:
        return None, f"benchmark timed out after {cfg['timeout']}s"
    if res.returncode != 0:
        return None, f"benchmark exit {res.returncode}: {(res.stderr or res.stdout).strip()[-400:]}"
    value = parse_metric(res.stdout, cfg["metric"])
    if value is None:
        return None, "benchmark printed no METRIC=<number> line"
    return value, ""


def tests_pass(cfg):
    try:
        res = run(cfg["test_cmd"], timeout=cfg["timeout"])
    except subprocess.TimeoutExpired:
        return False, "tests timed out"
    return res.returncode in (0, 5), (res.stdout + res.stderr).strip()[-400:]


def gain(cfg, best, value):
    if best == 0:
        return 0.0 if value == best else (1.0 if (value < best) == (cfg["direction"] == "lower") else -1.0)
    rel = (best - value) / abs(best) if cfg["direction"] == "lower" else (value - best) / abs(best)
    return rel


def in_paths(path, paths):
    return any(path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/") for p in paths)


def changed_files():
    # Only the project folder (monorepos); porcelain paths are relative to the git root.
    out = run(["git", "status", "--porcelain", "--untracked-files=all", "--", "."], check=True).stdout
    prefix = git("rev-parse", "--show-prefix")
    files = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip('"')
        if prefix and path.startswith(prefix):
            path = path[len(prefix):]
        if "__pycache__/" in path or path.startswith(".pytest_cache/") or "/.pytest_cache/" in path:
            continue
        files.append(path)
    return files


def bookkeeping(path, name):
    return (path.startswith(f"optimize/{name}/results.tsv") or path.startswith(f"optimize/{name}/discarded/")
            or path == "experience_bank/dead_ends.md" or path.startswith("logs/"))


def save_patch_and_revert(name, it, files):
    d = odir(name) / "discarded"
    d.mkdir(parents=True, exist_ok=True)
    git("add", "-A", "--", *files)
    patch = git("diff", "--cached", "--binary", "--", *files)
    (d / f"{it:04d}.patch").write_text(patch + "\n", encoding="utf-8")
    git("reset", "-q", "--", *files)
    tracked = [f for f in files if run(["git", "cat-file", "-e", f"HEAD:./{f}"]).returncode == 0]
    if tracked:
        git("checkout", "--", *tracked)
    for f in files:
        if f not in tracked and (ROOT / f).exists():
            (ROOT / f).unlink()
    return d / f"{it:04d}.patch"


def dead_end(name, it, hypothesis, why):
    p = ROOT / "experience_bank" / "dead_ends.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("# Dead ends\n\nApproaches already tried that did not work. Read before proposing.\n\n",
                     encoding="utf-8")
    with open(p, "a", encoding="utf-8") as f:
        f.write(f"- {now()} · optimize/{name} #{it} · {hypothesis} · {why} "
                f"(patch: optimize/{name}/discarded/{it:04d}.patch)\n")


def progress(name, it, budget, status, best):
    p = ROOT / "logs" / f"optimize_{name}.progreso"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(f"{now()} {it}/{budget} paso=optimize:{name} estado={status} mejor={best}\n")


def diffstat(files):
    added = removed = 0
    out = git("diff", "--cached", "--numstat", "--", *files)
    for line in out.splitlines():
        a, r, _ = line.split("\t", 2)
        added += int(a) if a.isdigit() else 0
        removed += int(r) if r.isdigit() else 0
    return added, removed


# --- commands ------------------------------------------------------------------

def cmd_init(a):
    d = odir(a.name)
    if (d / "config.json").exists():
        raise SystemExit(f"❌ optimize/{a.name} already exists (the judge must not change).")
    paths = [p.strip() for p in a.paths.split(",") if p.strip()]
    if not paths:
        raise SystemExit("❌ --paths is required (the only files the experiments may edit).")
    py = ".venv/bin/python" if (ROOT / ".venv" / "bin" / "python").exists() else "python3"
    cfg = {
        "metric": a.metric, "direction": a.direction, "bench": a.bench,
        "test_cmd": a.test_cmd or f"{py} -m pytest -q tests --ignore=tests/e2e",
        "paths": paths, "min_delta": a.min_delta, "budget": a.budget, "timeout": a.timeout,
    }
    d.mkdir(parents=True)
    (d / "config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    (d / "program.md").write_text(
        f"# Optimization: {a.name}\n\n**Goal:** {a.goal or '(describe the goal)'}\n\n"
        f"- Metric: `{a.metric}` ({a.direction} is better), minimum gain {a.min_delta:.0%}, confirmed twice\n"
        f"- Editable paths: {', '.join(f'`{p}`' for p in paths)}\n"
        f"- Budget: {a.budget} experiments, {a.timeout}s per run\n"
        "- Simplicity: all else equal, simpler wins; removing code at equal metric is a win.\n"
        "- Read `experience_bank/dead_ends.md` before proposing a hypothesis.\n",
        encoding="utf-8")
    print(f"✅ Judge created in optimize/{a.name}/. Commit it, then run: sdd_optimize.py baseline {a.name}")
    return 0


def cmd_baseline(a):
    cfg = load_config(a.name)
    jh = judge_hash(a.name)
    if jh is None:
        raise SystemExit(f"❌ Commit optimize/{a.name}/ (the judge) before the baseline.")
    meta, rows = read_results(a.name)
    if meta and not a.force:
        raise SystemExit("❌ Baseline already recorded (use --force only if the human approved a new judge).")
    pending = [f for f in changed_files() if not bookkeeping(f, a.name)]
    if pending:
        raise SystemExit(f"❌ Uncommitted changes: {', '.join(pending)}. Baseline needs a clean tree.")
    ok, log = tests_pass(cfg)
    if not ok:
        raise SystemExit(f"❌ Tests fail on the baseline; fix them first.\n{log}")
    values = []
    for _ in range(3):  # measure the judge's own noise
        v, err = bench(cfg)
        if v is None:
            raise SystemExit(f"❌ {err}")
        values.append(v)
    value = sorted(values)[1]
    noise = (max(values) - min(values)) / abs(value) if value else 0.0
    if noise > cfg["min_delta"] and not a.accept_noise:
        print(f"⛔ JUDGE_TOO_NOISY: 3 runs gave {values} (spread {noise:.1%}) > min_delta {cfg['min_delta']:.1%}. "
              "Judges never change: create a NEW one (e.g. `init {a.name}-v2`) with a longer/steadier benchmark "
              "(repeat the workload for >= 1 s and report time per call) or a larger min_delta. "
              "`--accept-noise` needs the human's approval.")
        return 5
    meta = {"name": a.name, "metric": cfg["metric"], "direction": cfg["direction"], "baseline": value,
            "baseline_commit": git("rev-parse", "--short", "HEAD"), "judge_sha256": jh, "noise_pct": round(noise * 100, 2), "created_utc": now()}
    write_results(a.name, meta, rows if not a.force else [])
    print(f"📏 Baseline {cfg['metric']} = {value} (3 runs, noise {noise:.1%})")
    print(f"OPT_BEST={value}")
    print(f"OPT_ITER=0/{cfg['budget']}")
    return 0


def cmd_step(a):
    cfg = load_config(a.name)
    meta, rows = read_results(a.name)
    if not meta:
        raise SystemExit(f"❌ No baseline. Run: sdd_optimize.py baseline {a.name}")
    it = len(rows) + 1
    if it > cfg["budget"]:
        print(f"⛔ BUDGET_EXHAUSTED: {len(rows)}/{cfg['budget']} experiments used. Report results; "
              "a larger budget needs the human's approval.")
        return 3
    if judge_hash(a.name) != meta.get("judge_sha256"):
        print(f"⛔ JUDGE_CHANGED: optimize/{a.name}/ differs from the judge used for the baseline. "
              "Restore it; a new judge needs the human's approval and `baseline --force`.")
        return 4
    best = best_of(meta, rows)
    files = [f for f in changed_files() if not bookkeeping(f, a.name)]
    if not files:
        raise SystemExit("❌ No edits to evaluate.")

    status, value, note = None, "", ""
    outside = [f for f in files if not in_paths(f, cfg["paths"])]
    git("add", "-A", "--", *files)
    added, removed = diffstat(files)
    git("reset", "-q", "--", *files)

    if outside:
        status, note = "rejected", f"edits outside allowed paths: {', '.join(outside)}"
    else:
        ok, log = tests_pass(cfg)
        if not ok:
            status, note = "crash", "tests fail"
        else:
            v1, err = bench(cfg)
            if v1 is None:
                status, note = "crash", err
            else:
                value = v1
                g1 = gain(cfg, best, v1)
                if g1 >= cfg["min_delta"]:
                    v2, err = bench(cfg)
                    g2 = gain(cfg, best, v2) if v2 is not None else -1
                    if v2 is not None and g2 >= cfg["min_delta"]:
                        value = max(v1, v2) if cfg["direction"] == "lower" else min(v1, v2)  # conservative
                        status = "keep"
                    else:
                        status, note = "discard", f"gain {g1:.1%} not confirmed by a 2nd run ({v2})"
                elif abs(g1) < cfg["min_delta"] and removed > added:
                    status = "simplify"
                else:
                    status, note = "discard", f"gain {g1:.1%} < min {cfg['min_delta']:.1%}"

    commit = ""
    if status in ("keep", "simplify"):
        label = (f"{a.message} ({cfg['metric']} {best} -> {value})" if status == "keep"
                 else f"simplify: {a.message} ({cfg['metric']} {value}, -{removed - added} lines)")
        git("add", "-A", "--", *files)
        # Commit ONLY these paths, even if someone else staged files elsewhere in the repo.
        git("commit", "-q", "-m", f"perf({a.name}): [OPTIMIZE] {label}", "--", *files)
        commit = git("rev-parse", "--short", "HEAD")
        if status == "keep":
            best = value
    else:
        patch = save_patch_and_revert(a.name, it, files)
        dead_end(a.name, it, a.message, f"{status}: {note}" + (f", {cfg['metric']}={value}" if value != "" else ""))
        note = f"{note}; patch: {patch.relative_to(ROOT).as_posix()}"

    delta = f"{gain(cfg, float(meta['baseline']), value):.4f}" if value != "" else ""
    rows.append({"iter": it, "commit": commit, "metric": value, "delta_pct": delta, "status": status,
                 "lines_added": added, "lines_removed": removed, "ts_utc": now(),
                 "description": a.message.replace("\t", " ")})
    write_results(a.name, meta, rows)
    progress(a.name, it, cfg["budget"], status, best)
    print(f"{'✅' if status in ('keep', 'simplify') else '↩️ '} {status}: {a.message}" + (f" — {note}" if note else ""))
    print(f"OPT_STATUS={status}")
    print(f"OPT_BEST={best}")
    print(f"OPT_ITER={it}/{cfg['budget']}")
    return 0


def summary(name):
    cfg = load_config(name)
    meta, rows = read_results(name)
    if not meta:
        return {"name": name, "baseline": None}
    best = best_of(meta, rows)
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
    return {
        "name": name, "metric": cfg["metric"], "direction": cfg["direction"],
        "baseline": float(meta["baseline"]), "best": best,
        "improvement_pct": round(gain(cfg, float(meta["baseline"]), best) * 100, 2),
        "iterations": len(rows), "budget": cfg["budget"], "counts": counts,
        "judge_ok": judge_hash(name) == meta.get("judge_sha256"),
        "kept_commits": [r["commit"] for r in rows if r["status"] in ("keep", "simplify")],
    }


def cmd_status(a):
    s = summary(a.name)
    if a.json:
        print(json.dumps(s, indent=2))
        return 0
    if s["baseline"] is None:
        print(f"optimize/{a.name}: no baseline yet")
        return 0
    print(f"📊 optimize/{a.name}: {s['metric']} {s['baseline']} -> {s['best']} "
          f"({s['improvement_pct']:+.2f}%), {s['iterations']}/{s['budget']} experiments, "
          f"{s['counts']}, judge {'OK' if s['judge_ok'] else 'CHANGED'}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Keep/discard optimization loop where the script decides.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("name")
    p.add_argument("--metric", required=True)
    p.add_argument("--direction", choices=("lower", "higher"), required=True)
    p.add_argument("--bench", required=True)
    p.add_argument("--paths", required=True)
    p.add_argument("--test-cmd")
    p.add_argument("--min-delta", type=float, default=0.02)
    p.add_argument("--budget", type=int, default=20)
    p.add_argument("--timeout", type=int, default=240)
    p.add_argument("--goal", default="")
    p = sub.add_parser("baseline")
    p.add_argument("name")
    p.add_argument("--force", action="store_true")
    p.add_argument("--accept-noise", action="store_true")
    p = sub.add_parser("step")
    p.add_argument("name")
    p.add_argument("-m", "--message", required=True)
    p = sub.add_parser("status")
    p.add_argument("name")
    p.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        return {"init": cmd_init, "baseline": cmd_baseline, "step": cmd_step, "status": cmd_status}[a.cmd](a)
    except RuntimeError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
