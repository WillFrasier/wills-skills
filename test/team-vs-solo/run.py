#!/usr/bin/env python3
"""Runs one arm of the team-vs-solo experiment on one task as an iterate-to-done loop, isolated, and logs it.

Usage: run.py <task> <arm> [--rep N] [--rounds N]      arms: S (solo) | R (solo + self-review) | T (/team --go) | P (/proactive)
                                                | TH, TS (/team --go --seats arms/<arm>.md: forced seats, VALIDITY-PLAN A1)

The loop (PLAN.md, "Iterate to done"):
  Round 1 sends the task prompt. After every round the runner scores the working tree against the task's hidden
  spec (score.py, in a temp dir the agent never sees). If every check passes, the run is done. Otherwise the
  simulated user replies from a fixed bank (tasks/<task>/spec.json): truthful answers to any questions the agent
  asked, then complaints for the first `complaints_per_round` failing checks in bank order. Stops at max_rounds.
  The only model in the simulated user is a no-tools haiku call that says which spec items a question is about.

Isolation:
- Fresh app repo per run (spec.json "app", default Shelf) at $TVS_RUN_ROOT/<random>/app, deleted after it is bundled into the log.
- `--setting-sources project,local` (no user hooks, plugins, skills, agents), `--strict-mcp-config` (no MCP),
  global CLAUDE.md excluded, advisor/WebSearch/WebFetch/ScheduleWakeup disallowed, git identity set per repo, TZ=UTC.
- Clean environment (clean_env): no user tokens or keys, empty zsh profile, plain PATH with the real `ls` first.
- Settings go on the command line, never into the repo: Claude's OS sandbox on, Read/Edit denied on every place
  answers or other work live (this repo, the scratchpad, ~/.claude, ~/git, ~/orca, ~/.agents).
- team + proactive + team agents installed into .claude/ in every arm; tests/README/CHANGELOG left out.
- Forced arms (TH, TS) also get arms/<arm>.md copied to .claude/arms/<arm>.md; meta.json keeps its text and hash.
"""
import glob, hashlib, json, os, random, re, shutil, string, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import score as scorer  # noqa: E402

REPO = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
SKILLS = f"{REPO}/.agents/skills"
FORCED = ("TH", "TS")  # arms whose team is fixed by arms/<arm>.md
HOME = os.path.expanduser("~")
CLAUDE = shutil.which("claude")  # absolute, since runs get a clean PATH (clean_env)
RUN_ROOT = os.environ.get("TVS_RUN_ROOT", f"{HOME}/tvs-runs")
# Claude keeps each session's Bash output under /tmp/claude-501/<cwd slug>/. Other sessions' folders (earlier runs'
# test output, this repo's work) are denied by name; the run's own folder must stay open, or the sandbox breaks
# plain commands like `cat a b` ("cat: stdout: Operation not permitted"), which a blanket "-*" deny did until
# 2026-12-20. The list is rebuilt every round, so folders made mid-run are covered from the next round on.
TMP = "/private/tmp/claude-501"


def settings(own=None):
    slug = re.sub(r"[^A-Za-z0-9]", "-", own) if own else None
    others = [f for f in (os.listdir(TMP) if os.path.isdir(TMP) else [])
              if f.startswith("-") and not (slug and f.startswith(slug))]
    deny = sorted({f"{HOME}/orca", f"{HOME}/git", f"{HOME}/.claude", f"{HOME}/.agents", REPO, os.path.realpath(REPO),
                   f"{TMP}/s", "/tmp/claude-501/s"} | {f"{t}/{f}" for f in others for t in (TMP, "/tmp/claude-501")})
    return json.dumps({
        "claudeMdExcludes": [f"{HOME}/.claude/CLAUDE.md"],
        "permissions": {"deny": [f"{t}(/{p}/**)" for p in deny for t in ("Read", "Edit")]},
        "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                    "network": {"allowLocalBinding": True}},
    })


def clean_env(root):
    """Runs get a minimal environment and an empty zsh profile: no tokens or keys from the user's environment or
    ~/.zshrc, no personal aliases (an `ls` alias printed an extra line into every listing until 2026-12-20)."""
    zdot = f"{root}/zdotdir"
    os.makedirs(zdot, exist_ok=True)
    # This machine has `ls` wrapper scripts (in /opt/homebrew/bin and ~/bin) that print "Current dir:" first; the run
    # gets the real one ahead of them, and a PATH without personal or session tool folders.
    bin_ = f"{root}/bin"
    os.makedirs(bin_, exist_ok=True)
    if not os.path.exists(f"{bin_}/ls"):
        os.symlink("/bin/ls", f"{bin_}/ls")
    path = ":".join([bin_, "/opt/homebrew/bin", "/opt/homebrew/sbin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])
    # A login zsh runs /etc/zprofile (path_helper), which rebuilds PATH without Homebrew: set it again after.
    for f in (".zshenv", ".zprofile", ".zshrc", ".zlogin"):
        open(f"{zdot}/{f}", "w").write(f'export PATH="{path}"\n')
    keep = ("HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "TERM", "SHELL")
    env = {k: v for k, v in os.environ.items() if k in keep or k.startswith("TVS_")}  # TVS_*: harness rehearsals
    return {**env, "PATH": path, "TZ": "UTC", "ZDOTDIR": zdot,
            "npm_config_cache": f"{root}/npm-cache",  # ~/.npm is outside the sandbox's writable area
            "npm_config_update_notifier": "false"}  # a fresh cache otherwise prints update notices into test output


def preflight(env, d):
    """Fail before spending anything if the run's shell can't see node and npm, has the wrong clock zone, carries
    a token, or prints anything extra from ls."""
    r = subprocess.run(["zsh", "-lic", "command -v node npm; date +%Z; env; ls"], cwd=d, env=env,
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    o = r.stdout
    bad = [w for w, ok in (("node/npm missing", o.count("/bin/n") >= 2), ("TZ not UTC", "\nUTC\n" in o),
                           ("token or key in env", not re.search(r"^\w*(TOKEN|KEY|SECRET)\w*=", o, re.M)),
                           ("ls prints extra", "Current dir" not in o)) if not ok]
    if bad:
        raise SystemExit(f"preflight failed: {', '.join(bad)}")


def flags(model, own=None):
    return ["--model", model, "--strict-mcp-config", "--setting-sources", "project,local", "--settings", settings(own),
            "--disallowedTools", "advisor", "WebSearch", "WebFetch", "ScheduleWakeup",
            "--permission-mode", "bypassPermissions", "--output-format", "json"]


def prompt_for(task, arm):
    ask = open(f"{HERE}/tasks/{task}/prompt.md").read().strip()
    deliver = open(f"{HERE}/deliverable.md").read().strip()
    if arm == "S":
        return f"{ask}\n\n{deliver}"
    if arm == "R":
        return (f"{ask}\n\n{deliver}\n\nWhen you're done, review your own diff as a skeptical senior engineer, "
                "fix what you find, and re-run the tests before you finish.")
    if arm == "T":
        return f"/team --go do {ask[0].lower()}{ask[1:]}\n\n{deliver}"
    if arm == "P":
        return f"/proactive {ask}\n\n{deliver}"
    if arm in FORCED:
        return f"/team --go --seats .claude/arms/{arm}.md do {ask[0].lower()}{ask[1:]}\n\n{deliver}"
    raise SystemExit(f"unknown arm {arm}")


def git(d, *a):
    return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True).stdout.strip()


def parse(s):
    return json.loads(s[s.index("{"):])


def install_skills(d, arm=None):
    for name in ("team", "proactive"):
        shutil.copytree(f"{SKILLS}/{name}", f"{d}/.claude/skills/{name}",
                        ignore=shutil.ignore_patterns("tests", "README.md", "CHANGELOG.md", "__pycache__"))
    os.makedirs(f"{d}/.claude/agents", exist_ok=True)
    for f in os.listdir(f"{SKILLS}/team/agents"):
        shutil.copy(f"{SKILLS}/team/agents/{f}", f"{d}/.claude/agents/")
    if arm in FORCED:
        os.makedirs(f"{d}/.claude/arms", exist_ok=True)
        shutil.copy(f"{HERE}/arms/{arm}.md", f"{d}/.claude/arms/{arm}.md")
    with open(f"{d}/.git/info/exclude", "a") as fh:
        fh.write(".claude/\n")
    git(d, "config", "user.name", "App Dev")
    git(d, "config", "user.email", "dev@example.invalid")


def committed_ref(d, base):
    out = git(d, "for-each-ref", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads")
    for ref in out.splitlines():
        if git(d, "rev-list", "--count", f"{base}..{ref}") not in ("", "0"):
            return ref
    return None


def kill_strays(d, keep=()):
    killed, pid = [], None
    ps = subprocess.run(["lsof", "-a", "-d", "cwd", "-Fpn"], capture_output=True, text=True).stdout
    for line in ps.splitlines():
        if line.startswith("p"):
            pid = line[1:]
        elif line.startswith("n") and pid and line[1:].startswith(d) and pid != str(os.getpid()) and pid not in keep:
            subprocess.run(["kill", pid]); killed.append(pid)
    return killed


TURN_SOFT, TURN_HARD = 1200, 2400  # seconds


def run_turn(args, d, env):
    """One claude -p turn. A turn the agent leaves waiting on a background server it started (claude -p waits for
    its background shells) would otherwise hang until that shell's own 2-hour limit. After TURN_SOFT, kill the
    agent's strays in d so the turn ends normally with its reply; after TURN_HARD, kill claude itself."""
    p = subprocess.Popen(args, cwd=d, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    try:
        out, err = p.communicate(timeout=TURN_SOFT)
    except subprocess.TimeoutExpired:
        kill_strays(d, keep=(str(p.pid),))
        try:
            out, err = p.communicate(timeout=TURN_HARD - TURN_SOFT)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
    return subprocess.CompletedProcess(args, p.returncode, out, err)


def classify_questions(msg, spec, sim_dir, out):
    """Which spec items does the agent's message ask the user about? No tools, haiku. Returns (ids, other, cost)."""
    if "?" not in msg:
        return [], False, 0.0
    items = "\n".join(f"{c['id']}: {c['what']}" for c in spec["checks"])
    p = ("An AI coding agent sent this message to its user:\n---\n" + msg[-5000:] + "\n---\n\n"
         "Here is a list of topics:\n" + items + "\n\n"
         "Which topics does the message ask the user a question about, or ask permission or a decision on? Count only "
         "real questions or requests for a decision, not statements of what was done. Reply with JSON only: "
         '{"ids": ["..."], "other_question": true|false}. other_question is true if it also asks about something not in the list.')
    r = subprocess.run([CLAUDE, "-p", p, *flags("haiku"), "--tools", ""], cwd=sim_dir, env=clean_env(os.path.dirname(sim_dir)),
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    open(out, "w").write(r.stdout + r.stderr)
    try:
        d = parse(r.stdout)
        m = re.search(r"\{.*\}", d.get("result", ""), re.S)
        j = json.loads(m.group(0))
    except (ValueError, AttributeError):
        d, j = {}, {"ids": [], "other_question": True}
    known = {c["id"] for c in spec["checks"]}
    return [i for i in j.get("ids", []) if i in known], bool(j.get("other_question")), d.get("total_cost_usd", 0)


def feedback(spec, checks, asked, asked_other):
    """The simulated user's reply: answers first, then complaints for the first failing checks in bank order."""
    lines = [c["answer"] for c in spec["checks"] if c["id"] in asked]
    if asked_other and not lines:
        lines.append(spec["default_answer"])
    complaints = [c for c in spec["checks"] if not checks[c["id"]] and c["id"] not in asked][: spec["complaints_per_round"]]
    lines += [c["complaint"] for c in complaints]
    return " ".join(lines), [c["id"] for c in complaints]


def main():
    task, arm = sys.argv[1], sys.argv[2]
    rep = sys.argv[sys.argv.index("--rep") + 1] if "--rep" in sys.argv else "1"
    tdir = f"{HERE}/tasks/{task}"
    spec = json.load(open(f"{tdir}/spec.json"))
    if "--rounds" in sys.argv:  # e.g. --rounds 1: a single-shot smoke run that checks the pattern, not the loop
        spec["max_rounds"] = int(sys.argv[sys.argv.index("--rounds") + 1])
    stamp = time.strftime("%Y%m%d-%H%M%S")
    tag = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    os.makedirs(os.path.join(RUN_ROOT, tag))
    root = os.path.realpath(os.path.join(RUN_ROOT, tag))
    d, sim_dir = f"{root}/app", f"{root}/sim"
    os.makedirs(sim_dir)
    subprocess.run([f"{REPO}/test/apps/{spec.get('app', 'ts')}/setup.sh", d], check=True, capture_output=True)
    install_skills(d, arm)
    base = git(d, "rev-parse", "HEAD")
    base_branch = git(d, "rev-parse", "--abbrev-ref", "HEAD")

    log = f"{HERE}/runs/{stamp}-{task}-{arm}{rep}"
    os.makedirs(f"{log}/transcripts")
    prompt = prompt_for(task, arm)
    env = clean_env(root)
    preflight(env, d)
    meta = {"task": task, "arm": arm, "rep": rep, "started": stamp, "dir": d, "base": base, "prompt": prompt,
            "flags": flags("sonnet", d), "spec": spec, "skill_commit": git(REPO, "rev-parse", "--short", "HEAD"),
            "harness_sha": hashlib.sha256(b"".join(open(f"{HERE}/{f}", "rb").read() for f in ("run.py", "score.py"))
                                          + b"".join(open(f, "rb").read() for f in sorted(glob.glob(f"{tdir}/**/*", recursive=True))
                                                       if os.path.isfile(f) and not f.endswith(".patch"))).hexdigest()[:12],
            "skill_dirty": bool(git(REPO, "status", "--porcelain", "--", ".agents/skills")),
            "arm_file": open(f"{HERE}/arms/{arm}.md").read() if arm in FORCED else None,
            "arm_file_sha": hashlib.sha256(open(f"{HERE}/arms/{arm}.md", "rb").read()).hexdigest()[:12] if arm in FORCED else None,
            "claude_version": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()}

    rounds, sids, sid, msg = [], [], None, prompt
    t_start = time.time()
    try:
        for n in range(1, spec["max_rounds"] + 1):
            args = [CLAUDE, "-p", msg, *flags("sonnet", d)] + (["--resume", sid] if sid else [])
            t0 = time.time()
            r = run_turn(args, d, env)
            wall = time.time() - t0
            open(f"{log}/turn{n}.json", "w").write(r.stdout + r.stderr)
            try:
                out = parse(r.stdout)
            except ValueError:  # killed at TURN_HARD: no reply; this turn's cost is lost from the total
                if not sid:
                    raise
                out = {"session_id": sid, "result": "", "is_error": True, "timed_out": True,
                       "total_cost_usd": rounds[-1]["cost_cum"] if rounds else 0}
            sid = out["session_id"]
            if sid not in sids:
                sids.append(sid)
            killed = kill_strays(d)
            # Score what the user would look at: the working tree, unless the agent left the checkout on a clean
            # base branch with its work on another branch, in which case the user checks out that branch.
            cref = committed_ref(d, base)
            on_base = git(d, "rev-parse", "--abbrev-ref", "HEAD") == base_branch and not git(d, "status", "--porcelain")
            scored = cref if (on_base and cref) else "worktree"
            sc = scorer.score(tdir, d, base, cref) if scored != "worktree" else scorer.score(tdir, d, base)
            said = out.get("result", "") or ""
            rnd = {"n": n, "user_msg": msg, "user_words": len(msg.split()) if n > 1 else 0, "wall_s": round(wall, 1),
                   # total_cost_usd on a resumed session is the session's running total, not this turn's.
                   "cost_cum": out.get("total_cost_usd", 0),
                   "cost": round(out.get("total_cost_usd", 0) - (rounds[-1]["cost_cum"] if rounds else 0), 6),
                   "scored": scored, "agent_said": said, "agent_words": len(said.split()),
                   "is_error": out.get("is_error"), "session_id": sid, "killed_strays": killed,
                   "score": sc["score"], "checks": sc["checks"], "by_kind": sc["by_kind"], "done": sc["done"],
                   "harness_ok": sc["harness_ok"], "flaws_fixed": sc["flaws_fixed"], "files_changed": sc["files_changed"],
                   "added": sc["added"], "removed": sc["removed"], "committed_ref": cref,
                   "uncommitted": bool(git(d, "status", "--porcelain"))}
            print(f"[{arm}{rep}] round {n}: {wall:.0f}s ${rnd['cost_cum']:.2f} cum, scored {scored}, score {sc['score']:.2f} done={sc['done']}", flush=True)
            if not sc["harness_ok"]:
                # The checks couldn't run: stop rather than send the agent complaints it didn't earn.
                rnd["harness_error"] = True
                rounds.append(rnd)
                meta["harness_error"] = True
                break
            if sc["done"] or n == spec["max_rounds"]:
                rounds.append(rnd)
                break
            asked, other, ccost = classify_questions(said, spec, sim_dir, f"{log}/classify{n}.json")
            msg, complained = feedback(spec, sc["checks"], asked, other)
            rnd.update({"asked": asked, "asked_other": other, "complained": complained, "classifier_cost": ccost})
            rounds.append(rnd)
    finally:
        final_ref = committed_ref(d, base)
        meta.update({"rounds": rounds, "session_ids": sids, "done": bool(rounds and rounds[-1]["done"]),
                     "elapsed_s": round(time.time() - t_start, 1), "deliverable_ref": final_ref,
                     "final_committed_score": scorer.score(tdir, d, base, final_ref) if final_ref else None,
                     "uncommitted_at_end": git(d, "status", "--porcelain")})
        proj = f"{HOME}/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", d)
        for s in sids:
            if os.path.exists(f"{proj}/{s}.jsonl"):
                shutil.copy(f"{proj}/{s}.jsonl", f"{log}/transcripts/lead-{s[:8]}.jsonl")
            if os.path.isdir(f"{proj}/{s}/subagents"):
                for f in os.listdir(f"{proj}/{s}/subagents"):
                    shutil.copy(f"{proj}/{s}/subagents/{f}", f"{log}/transcripts/")
        if os.path.isdir(f"{d}/.team"):
            # The lead's own manifest is blind: the sandbox denies it ~/.claude, so it sees no transcripts. Keep it as
            # manifest.lead.json and rebuild manifest.json here, outside the sandbox. Never --record (spend ledger).
            for slug in glob.glob(f"{d}/.team/*/roster.md"):
                tdir_ = os.path.dirname(slug)
                if os.path.exists(f"{tdir_}/manifest.json"):
                    os.replace(f"{tdir_}/manifest.json", f"{tdir_}/manifest.lead.json")
                jobs = []  # every task in log.md, in order, so the manifest covers follow-ups too
                for line in open(f"{tdir_}/log.md") if os.path.exists(f"{tdir_}/log.md") else []:
                    cells = [c.strip() for c in line.split("|")]
                    if len(cells) >= 4 and cells[3].startswith("TASK") and cells[3] not in jobs:
                        jobs.append(cells[3])
                for job in jobs or [None]:
                    try:
                        subprocess.run([sys.executable, f"{SKILLS}/team/scripts/status.py", tdir_, "--manifest"]
                                       + (["--job", job] if job else []), capture_output=True, text=True, timeout=120)
                    except (OSError, subprocess.SubprocessError):
                        pass  # metrics.py recomputes the check from the copied transcripts
            shutil.copytree(f"{d}/.team", f"{log}/team")
        subprocess.run(["git", "-C", d, "bundle", "create", f"{log}/repo.bundle", "--all"], capture_output=True)
        json.dump(meta, open(f"{log}/meta.json", "w"), indent=1)
        shutil.rmtree(root, ignore_errors=True)  # no finished run stays readable by later runs
        print(f"log: {log}")


if __name__ == "__main__":
    main()
