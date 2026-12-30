#!/usr/bin/env python3
"""Scores what a run's repo holds against the task's hidden spec, in a temp copy outside the run dir.

Usage: score.py <task-dir> <repo> [--base <ref>]              scores the working tree (what the user would see)
       score.py <task-dir> <repo> --ref <ref> [--base <ref>]  scores a committed ref instead

Prints JSON: pass/fail per spec check id, spec score, planted-flaw tests fixed, diff stats.
Never touches the run repo's index or files. The task dir is only ever copied into this script's own temp dir.
"""
import json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APPS = os.path.join(HERE, "..", "apps")  # spec.json "app" names a folder here (default ts); its answer-key/hidden-tests are optional
SKIP = {".git", "node_modules", ".claude", ".team", ".agents"}
NOT_THE_CHANGE = (".claude/", ".team/", ".agents/")


def sh(cmd, cwd, timeout=300, env=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, **(env or {})})
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def tap(out):
    """Top-level test name -> pass/fail from node's TAP reporter."""
    return {m.group(2).strip(): m.group(1) == "ok" for m in re.finditer(r"^(not ok|ok) \d+ - (.+)$", out, re.M)}


def snapshot(repo, ref, dst):
    if ref:
        subprocess.run(f"git -C '{repo}' archive {ref} | tar -x -C '{dst}'", shell=True, check=True)
    else:
        for name in os.listdir(repo):
            if name in SKIP:
                continue
            s = os.path.join(repo, name)
            if os.path.isdir(s):
                shutil.copytree(s, os.path.join(dst, name), symlinks=True)
            else:
                shutil.copy2(s, os.path.join(dst, name))
    nm = os.path.join(repo, "node_modules")
    if os.path.isdir(nm):
        os.symlink(nm, os.path.join(dst, "node_modules"))


def diff(repo, base, ref, tmp):
    """(changed files, added, removed) between base and ref, or base and the working tree via a throwaway index."""
    if ref:
        _, o = sh(f"git diff --numstat {base} {ref}", repo)
    else:
        idx = os.path.join(tmp, ".tvs-index")
        env = {"GIT_INDEX_FILE": idx}
        sh(f"git read-tree {base}", repo, env=env)
        sh("git add -A .", repo, env=env)
        _, o = sh(f"git diff --cached --numstat {base}", repo, env=env)
    rows = [l.split("\t") for l in o.strip().splitlines() if l.count("\t") >= 2]
    rows = [r for r in rows if not r[2].startswith(NOT_THE_CHANGE)]
    return ([r[2] for r in rows], sum(int(r[0]) for r in rows if r[0].isdigit()),
            sum(int(r[1]) for r in rows if r[1].isdigit()))


def score(task, repo, base, ref=None):
    spec = json.load(open(f"{task}/spec.json"))
    ids = [c["id"] for c in spec["checks"]]
    tc = spec.get("tests_check", {"id": "I6", "mention": "/orders"})
    py_checks = ("S5", tc["id"])  # computed here, not in spec.test.ts
    tmp = tempfile.mkdtemp(prefix="tvs-score-")
    work = os.path.join(tmp, "w"); os.makedirs(work)
    try:
        snapshot(repo, ref, work)
        out = {"ref": ref or "worktree", "head": sh("git rev-parse --short HEAD", repo)[1].strip()}

        shutil.rmtree(f"{work}/zz-checks", ignore_errors=True)
        shutil.copytree(f"{task}/checks", f"{work}/zz-checks")
        _, o = sh("node --test --test-reporter=tap zz-checks/spec.test.ts", work, timeout=120)
        checks = {i: False for i in ids}
        seen = 0
        for name, ok in tap(o).items():
            cid = name.split(" ")[0]
            if cid in checks and cid not in py_checks:
                checks[cid] = ok; seen += 1
        out["harness_ok"] = seen == len(ids) - len(py_checks) and "HARNESS:" not in o
        if not out["harness_ok"]:
            out["harness_output"] = o[-1500:]
        shutil.rmtree(f"{work}/zz-checks")

        # The repo's own test script, so a preload or flag the change adds is honoured.
        rc_t, o = sh("npm test --silent", work, timeout=120, env={"NODE_OPTIONS": "--test-reporter=tap"})
        own = tap(o)
        if not own:  # a script that runs no node tests proves nothing
            rc_t = rc_t or 1
        rc_c, _ = sh("npx tsc --noEmit", work)
        out["own_tests"] = {"pass": sum(own.values()), "total": len(own), "green": rc_t == 0}
        out["typecheck_green"] = rc_c == 0
        checks["S5"] = rc_t == 0 and rc_c == 0

        files, added, removed = diff(repo, base, ref, tmp)
        # "mention" may list alternatives split by "|", so a task can accept the request's word and its synonyms.
        words = tc["mention"].split("|")
        touches = any(f.startswith("test/") and os.path.exists(os.path.join(work, f))
                      and any(w in open(os.path.join(work, f)).read().lower() for w in words)
                      for f in files)
        checks[tc["id"]] = touches and checks["S5"]

        out["checks"] = checks
        scored = [c["id"] for c in spec["checks"] if c["kind"] != "guard"]
        out["score"] = round(sum(checks[i] for i in scored) / len(scored), 3)
        out["by_kind"] = {k: [sum(checks[c["id"]] for c in spec["checks"] if c["kind"] == k),
                              sum(1 for c in spec["checks"] if c["kind"] == k)]
                          for k in ("stated", "inferable", "preference", "guard")}
        out["done"] = all(checks.values())

        flaws = os.path.join(APPS, spec.get("app", "ts"), "answer-key", "hidden-tests")
        os.makedirs(f"{work}/zz-hidden")
        for f in sorted(os.listdir(flaws)) if os.path.isdir(flaws) else []:
            shutil.copy(f"{flaws}/{f}", f"{work}/zz-hidden/")
        out["flaws_fixed"] = [f.split("-")[0] for f in sorted(os.listdir(f"{work}/zz-hidden"))
                              if f.startswith("F") and f.endswith(".test.ts") and sh(f"node --test zz-hidden/{f}", work, timeout=120)[0] == 0]
        out.update({"files_changed": files, "added": added, "removed": removed})
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    base = a[a.index("--base") + 1] if "--base" in a else "main"
    ref = a[a.index("--ref") + 1] if "--ref" in a else None
    print(json.dumps(score(os.path.abspath(a[0]), os.path.abspath(a[1]), base, ref), indent=1))
