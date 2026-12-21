#!/usr/bin/env python3
"""Free validity and stability checks for the eval tasks. Makes no model calls.

Usage: validate.py [--suite dev|held|all] [--tasks a,b] [--reps N] [--jobs K] [--runs DIR ...] [--out FILE]

Tasks come from tasks/*/spec.json; "suite" is dev, held or smoke (smoke tasks have no quality checks and are
skipped unless named with --tasks). "app" names the folder under test/apps that setup.sh builds.

For each task:
  base       scores a fresh Shelf N times. A stated, inferable or preference check that passes on base
             is invalid: it measures nothing.
  reference  applies tasks/<t>/reference.patch (and alt.patch, a second valid design) to base and scores it.
             Every check must pass on the reference, and every non-preference check on the alt (it is written blind to the user's tastes); a held task without alt.patch, or any such failure, fails the run. Without either, lists the checks no stored run ever passed.
  leaks      every check's what/complaint/answer text (20+ characters) and the task id, searched for in the
             skill tree, the app, and the other tasks' prompts. Any hit is a leak.
  stored     rescoring each stored run's deliverable_ref N times. A check that differs between reps
             is flaky. A check whose rescores agree with each other but not with the score recorded
             during the run is a run-time mismatch (load, timing, or a scorer change since).
--jobs runs scores in parallel. Use more than 1 to see whether load causes flips.
Writes JSON to --out (default results/validate.json) and prints a markdown summary.
"""
import glob, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from score import score  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
APPS = os.path.join(REPO, "test", "apps")


def arg(name, default):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def multi(name):
    a, out = sys.argv, []
    if name in a:
        for x in a[a.index(name) + 1:]:
            if x.startswith("--"):
                break
            out.append(x)
    return out


def fresh_shelf(root, app="ts"):
    d = os.path.join(root, "app")
    subprocess.run([f"{APPS}/{app}/setup.sh", d], check=True, capture_output=True)
    return d, subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def leaks(t, spec, specs, repo):
    """Places outside the task that quote its hidden checks: the skill tree, the app, other tasks' prompts."""
    needles = {t} | {c[k].strip().lower() for c in spec["checks"] for k in ("what", "complaint", "answer")
                     if len(c.get(k, "").strip()) >= 20}
    # What a run can read: the skills as run.py copies them (no tests, README, CHANGELOG), the app, other prompts.
    skip = ("/tests/", "/README.md", "/CHANGELOG.md", "__pycache__")
    hay = [f for f in glob.glob(f"{REPO}/.agents/skills/**/*", recursive=True) if not any(x in f for x in skip)]
    hay += glob.glob(f"{repo}/**/*", recursive=True) + glob.glob(f"{repo}/.agents/**/*", recursive=True)  # what setup.sh gives a run
    hay += [f"{HERE}/tasks/{o}/prompt.md" for o in specs if o != t]
    hits = []
    for f in hay:
        if not os.path.isfile(f) or "node_modules" in f or "/.git/" in f:
            continue
        try:
            body = open(f, errors="ignore").read().lower()
        except OSError:
            continue
        for n in needles:
            if (n == t and re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", body)) or (n != t and n in body):
                # Held tasks: name the file only, so reading this report does not reveal the hidden check.
                hits.append((os.path.relpath(f, repo) if f.startswith(repo) else os.path.relpath(f, REPO)) + ("" if spec.get("suite") == "held" else f": {n[:50]}"))
    return sorted(set(hits))


def flips(scores):
    """Check ids whose result differs across reps."""
    ids = scores[0]["checks"].keys()
    return sorted(i for i in ids if len({s["checks"][i] for s in scores}) > 1)


def main():
    reps, jobs = int(arg("--reps", 3)), int(arg("--jobs", 1))
    tasks_dir = os.path.join(HERE, "tasks")
    want = arg("--tasks", "")
    suite = arg("--suite", "all")
    specs = {t: json.load(open(f"{tasks_dir}/{t}/spec.json")) for t in os.listdir(tasks_dir)
             if os.path.exists(f"{tasks_dir}/{t}/spec.json")}
    tasks = sorted(want.split(",") if want else [t for t, sp in specs.items() if sp.get("suite") != "smoke"
                                                  and suite in ("all", sp.get("suite"))])
    run_dirs = multi("--runs") or [os.path.join(HERE, "runs")]
    out_path = arg("--out", os.path.join(HERE, "results", "validate.json"))
    pool = ThreadPoolExecutor(max_workers=jobs)
    tmp = tempfile.mkdtemp(prefix="tvs-validate-", dir=os.environ.get("TMPDIR"))
    report = {"reps": reps, "jobs": jobs, "tasks": {}}

    for t in tasks:
        tdir = os.path.join(tasks_dir, t)
        spec = json.load(open(f"{tdir}/spec.json"))
        kinds = {c["id"]: c["kind"] for c in spec["checks"]}
        shelf, base = fresh_shelf(os.path.join(tmp, t), spec.get("app", "ts"))
        r = {"suite": spec.get("suite"), "app": spec.get("app", "ts"), "base": {}, "reference": None, "stored": {},
             "leaks": leaks(t, spec, specs, shelf)}

        base_scores = list(pool.map(lambda _: score(tdir, shelf, base), range(reps)))
        passing = sorted(i for i, ok in base_scores[0]["checks"].items() if ok and kinds[i] != "guard")
        r["base"] = {"harness_ok": all(s["harness_ok"] for s in base_scores), "flaky": flips(base_scores),
                     "non_guard_passing": passing}

        for name in ("reference", "alt"):
            patch = f"{tdir}/{name}.patch"
            if not os.path.exists(patch):
                continue
            subprocess.run(["git", "-C", shelf, "apply", "--whitespace=nowarn", patch], check=True)
            ref_scores = list(pool.map(lambda _: score(tdir, shelf, base), range(reps)))
            r[name] = {"failing": sorted(i for i, ok in ref_scores[0]["checks"].items() if not ok),
                       "kinds": {i: kinds[i] for i in kinds},
                       "audited": sorted(json.load(open(f"{tdir}/alt_audit.json")).get("real_misses", {}))
                                  if os.path.exists(f"{tdir}/alt_audit.json") else [],
                       "flaky": flips(ref_scores)}
            subprocess.run(["git", "-C", shelf, "checkout", "--", "."], check=True)
            subprocess.run(["git", "-C", shelf, "clean", "-fdq", "-e", "node_modules"], check=True)

        runs = sorted(d for rd in run_dirs for d in glob.glob(f"{rd}/*-{t}-*") if os.path.exists(f"{d}/repo.bundle")
                      and json.load(open(f"{d}/meta.json")).get("task") == t)
        ever = set()
        for d in runs:
            meta = json.load(open(f"{d}/meta.json"))
            ref = meta.get("deliverable_ref")
            if not ref:
                r["stored"][os.path.basename(d)] = {"skipped": "no deliverable_ref"}
                continue
            clone = os.path.join(tmp, t, os.path.basename(d))
            subprocess.run(["git", "clone", "-q", f"{d}/repo.bundle", clone], capture_output=True)
            subprocess.run(["git", "-C", clone, "fetch", "-q", f"{d}/repo.bundle", "+refs/*:refs/remotes/b/*"], capture_output=True)
            os.symlink(os.path.join(shelf, "node_modules"), os.path.join(clone, "node_modules"))
            rev = next((c for c in (ref, f"origin/{ref}", f"b/heads/{ref}") if subprocess.run(
                ["git", "-C", clone, "rev-parse", "--verify", "-q", c], capture_output=True).returncode == 0), None)
            if not rev:
                r["stored"][os.path.basename(d)] = {"skipped": f"ref {ref} not in bundle"}
                continue
            sc = list(pool.map(lambda _: score(tdir, clone, meta["base"], rev), range(reps)))
            recorded = (meta.get("final_committed_score") or {}).get("checks") or {}
            agree = {i for i in sc[0]["checks"] if len({s["checks"][i] for s in sc}) == 1}
            mismatch = sorted(i for i in agree if i in recorded and recorded[i] != sc[0]["checks"][i])
            ever |= {i for i, ok in sc[0]["checks"].items() if ok}
            r["stored"][os.path.basename(d)] = {"harness_ok": all(s["harness_ok"] for s in sc), "flaky": flips(sc),
                                                "recorded_mismatch": mismatch,
                                                "passed": sum(sc[0]["checks"].values()), "of": len(sc[0]["checks"])}
        if r["reference"] is None:
            r["never_passed"] = sorted(set(kinds) - ever) if runs else None
        report["tasks"][t] = r
        print(f"done {t}", file=sys.stderr, flush=True)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(report, open(out_path, "w"), indent=1)

    print(f"# Validate: {reps} reps, {jobs} jobs\n")
    print("| task | suite | base harness | base flaky | passes on base (invalid) | reference | alt | stored runs | flaky | recorded mismatch | never passed | leaks |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for t, r in report["tasks"].items():
        st = [v for v in r["stored"].values() if "flaky" in v]
        fl = sorted({i for v in st for i in v["flaky"]})
        mm = sorted({i for v in st for i in v["recorded_mismatch"]})
        pf = lambda x: "none" if not x else (f"fails {x['failing']}" if x["failing"] else "all pass") + (f", flaky {x['flaky']}" if x["flaky"] else "")
        print(f"| {t} | {r['suite']} | {'ok' if r['base']['harness_ok'] else 'BROKEN'} | {r['base']['flaky'] or '-'} | {r['base']['non_guard_passing'] or '-'} "
              f"| {pf(r['reference'])} | {pf(r.get('alt'))} | {len(st)} | {fl or '-'} | {mm or '-'} | {r.get('never_passed') or '-'} | {len(r['leaks']) or '-'} |")
    for t, r in report["tasks"].items():
        for h in r["leaks"]:
            print(f"LEAK {t}: {h}")
    problems = gate_problems(report)
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        sys.exit(1)


def gate_problems(report):
    """A held task needs reference.patch passing every check and a blind alt.patch passing every check
    except preferences and the misses an auditor confirmed real in alt_audit.json (a new miss needs an audit)."""
    out = []
    for t, r in report["tasks"].items():
        if r["suite"] in ("held", "manual") and not r.get("alt"):
            out.append(f"{t}: held task has no alt.patch (a second, blind design)")
        for name in ("reference", "alt"):
            if not r.get(name):
                continue
            kinds = r[name].get("kinds", {})
            # The alt is written blind to the user's tastes, so a preference miss is expected there.
            # A non-preference miss an auditor confirmed real (alt_audit.json) is recorded, not a suite fault.
            ok = set(r[name].get("audited", [])) if name == "alt" else set()
            bad = [i for i in r[name]["failing"]
                   if i not in ok and not (name == "alt" and kinds.get(i) == "preference")]
            if bad:
                out.append(f"{t}: {name}.patch fails {', '.join(bad)}")
    return out


if __name__ == "__main__":
    main()
