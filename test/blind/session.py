#!/usr/bin/env python3
"""One blind session: a fresh Studio repo, one arm, driven one user message at a time.

Isolation is run.py's (clean env, sandbox, denied paths, skills installed in both arms); this file adds the turn
loop for a live user. Everything that could name the arm stays under <study>/sealed/<code>/; what the grader sees
goes under <study>/public/<code>/, scrubbed.

BLIND_CLAUDE overrides the claude binary (stub_claude.py replays a stored run, so tests cost nothing).
"""
import glob, json, os, random, re, shutil, string, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
TVS = os.path.join(HERE, "..", "team-vs-solo")
sys.path.insert(0, TVS)
sys.path.insert(0, HERE)
import run as harness  # noqa: E402  (settings, clean_env, flags, install_skills, committed_ref, kill_strays, git)
import score as scorer  # noqa: E402
import metrics  # noqa: E402
from scrub import scrub  # noqa: E402

TASKS = os.path.join(TVS, "tasks")
FROZEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "FROZEN_SKILLS")  # tree hash of .agents/skills
HIDE = (".team", ".claude", ".agents", "node_modules")  # never shown: arm tells and harness files
MODEL = "sonnet"


def now():
    return time.time()


def load(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1)
    os.replace(tmp, p)


def claude():
    return os.environ.get("BLIND_CLAUDE") or harness.CLAUDE


def questions(text):
    """Sentences ending in '?' outside code: a count, not a judgement (the grader flags the needless ones)."""
    text = re.sub(r"```.*?```", "", text or "", flags=re.S)
    return len(re.findall(r"[^.!?\n]+\?(?=\s|$)", text))


class Session:
    def __init__(self, study, code):
        self.study, self.code = study, code
        self.sealed = f"{study}/sealed/{code}"
        self.public = f"{study}/public/{code}"
        self.state = load(f"{self.sealed}/state.json")
        self.chat = load(f"{self.public}/chat.json")

    # ---- setup -------------------------------------------------------------------------------------------------
    @classmethod
    def create(cls, study, code, task, arm, cap_usd):
        spec = json.load(open(f"{TASKS}/{task}/spec.json"))
        tag = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
        os.makedirs(os.path.join(harness.RUN_ROOT, tag))
        root = os.path.realpath(os.path.join(harness.RUN_ROOT, tag))
        d = f"{root}/app"
        subprocess.run([f"{harness.REPO}/test/apps/{spec.get('app', 'studio')}/setup.sh", d], check=True,
                       capture_output=True)
        harness.install_skills(d)
        env = harness.clean_env(root)
        tree = harness.git(harness.REPO, "rev-parse", "HEAD:.agents/skills")
        dirty = bool(harness.git(harness.REPO, "status", "--porcelain", "--", ".agents/skills"))
        frozen = open(FROZEN).read().split()[0]
        if not os.environ.get("BLIND_CLAUDE"):
            if tree != frozen or dirty:  # every session must run the same skill (PREREG.md, "Fixed settings")
                raise RuntimeError(f"skills differ from the frozen version {frozen[:10]} (now {tree[:10]}, dirty={dirty})")
            harness.preflight(env, d)
        state = {"code": code, "task": task, "arm": arm, "root": root, "dir": d, "cap_usd": cap_usd,
                 "base": harness.git(d, "rev-parse", "HEAD"),
                 "base_branch": harness.git(d, "rev-parse", "--abbrev-ref", "HEAD"),
                 "skill_commit": harness.git(harness.REPO, "rev-parse", "--short", "HEAD"),
                 "skill_dirty": dirty, "skills_tree": tree,
                 "claude_version": subprocess.run([claude(), "--version"], capture_output=True, text=True).stdout.strip(),
                 "sid": None, "session_ids": [], "turns": [], "cost_cum": 0.0, "started": now(), "status": "live"}
        brief = open(f"{TASKS}/{task}/prompt.md").read().strip()
        chat = {"code": code, "brief": brief, "messages": [], "where": [], "flags": [], "status": "live",
                "debrief": None, "cost_capped": False}
        save(f"{study}/sealed/{code}/state.json", state)
        save(f"{study}/public/{code}/chat.json", chat)
        return cls(study, code)

    def _save(self):
        save(f"{self.sealed}/state.json", self.state)
        save(f"{self.public}/chat.json", self.chat)

    # ---- one turn ----------------------------------------------------------------------------------------------
    def prompt(self, msg):
        if self.state["arm"] == "T" and not self.state["turns"]:
            return f"/team --go do {msg[0].lower()}{msg[1:]}"
        return msg

    def remaining(self):
        return round(self.state["cap_usd"] - self.state["cost_cum"], 2)

    def turn(self, msg):
        """Sends one user message, waits for the reply, records it. Returns the scrubbed reply."""
        st, d = self.state, self.state["dir"]
        n = len(st["turns"]) + 1
        self.chat["messages"].append({"who": "you", "turn": n, "text": msg})
        self._save()
        if self.remaining() <= 0:
            return self._capped(n)
        env = harness.clean_env(st["root"])
        env.update({k: v for k, v in os.environ.items() if k.startswith("BLIND_STUB")})  # the free test's stand-in
        args = [claude(), "-p", self.prompt(msg), *harness.flags(MODEL, d), "--max-budget-usd", str(self.remaining())]
        if st["sid"]:
            args += ["--resume", st["sid"]]
        t0 = now()
        r = harness.run_turn(args, d, env)
        wall = now() - t0
        os.makedirs(f"{self.sealed}/turns", exist_ok=True)
        open(f"{self.sealed}/turns/turn{n}.json", "w").write(r.stdout + r.stderr)
        try:
            out = harness.parse(r.stdout)
        except ValueError:
            out = {"result": "(The assistant stopped without a reply. Send another message to continue.)",
                   "is_error": True}
        if out.get("session_id"):
            st["sid"] = out["session_id"]
            if st["sid"] not in st["session_ids"]:
                st["session_ids"].append(st["sid"])
        killed = harness.kill_strays(d)
        self.chat = load(f"{self.public}/chat.json")  # keep what was clicked while this turn ran
        said = out.get("result", "") or ""
        cum = out.get("total_cost_usd", st["cost_cum"]) or st["cost_cum"]
        patch = self.diff()
        open(f"{self.sealed}/turns/turn{n}.patch", "w").write(patch)
        st["turns"].append({"n": n, "user_msg": msg, "prompt_sent": self.prompt(msg) if n == 1 else msg,
                            "wall_s": round(wall, 1), "cost_cum": cum, "cost": round(cum - st["cost_cum"], 6),
                            "agent_said": said, "questions": questions(said), "is_error": out.get("is_error"),
                            "subtype": out.get("subtype"), "killed_strays": killed,
                            "committed_ref": harness.committed_ref(d, st["base"])})
        st["cost_cum"] = cum
        self.chat["messages"].append({"who": "assistant", "turn": n, "text": scrub(said)})
        open(f"{self.public}/turn{n}.patch", "w").write(patch)
        if self.remaining() <= 0:
            self.chat["cost_capped"] = True
        self._save()
        return scrub(said)

    def _capped(self, n):
        text = "(This session reached its spending cap. Accept or give up to finish it.)"
        self.chat["messages"].append({"who": "assistant", "turn": n, "text": text, "system": True})
        self.chat["cost_capped"] = True
        self._save()
        return text

    # ---- what the user sees of the code ------------------------------------------------------------------------
    def shown_ref(self):
        """The working tree, unless the checkout sits clean on the base branch with the work on another branch
        (then the user would check that branch out), as run.py scores it."""
        st, d = self.state, self.state["dir"]
        cref = harness.committed_ref(d, st["base"])
        clean_on_base = (harness.git(d, "rev-parse", "--abbrev-ref", "HEAD") == st["base_branch"]
                         and not harness.git(d, "status", "--porcelain"))
        return cref if (clean_on_base and cref) else None

    def diff(self):
        st, d = self.state, self.state["dir"]
        excl = [f":(exclude){p}" for p in HIDE]
        ref = self.shown_ref()
        if ref:
            return subprocess.run(["git", "-C", d, "diff", st["base"], ref, "--", ".", *excl],
                                  capture_output=True, text=True).stdout
        idx = f"{st['root']}/.blind-index"
        env = {**os.environ, "GIT_INDEX_FILE": idx}
        subprocess.run(["git", "-C", d, "read-tree", st["base"]], env=env, capture_output=True)
        subprocess.run(["git", "-C", d, "add", "-A", "--", ".", *excl], env=env, capture_output=True)
        return subprocess.run(["git", "-C", d, "diff", "--cached", st["base"], "--", ".", *excl], env=env,
                              capture_output=True, text=True).stdout

    # ---- live-only signals -------------------------------------------------------------------------------------
    def where(self):
        self.chat["where"].append({"after_turn": len(self.state["turns"]), "busy": True})
        save(f"{self.public}/chat.json", self.chat)  # chat only: a running turn owns state.json

    def flag(self, turn, kind):
        self.chat["flags"].append({"turn": turn, "kind": kind})
        save(f"{self.public}/chat.json", self.chat)

    # ---- end ---------------------------------------------------------------------------------------------------
    def end(self, outcome, debrief):
        """outcome: accepted | gave_up. debrief: {guess, confidence, effort, note}."""
        self.chat.update({"status": outcome, "debrief": debrief})
        self.state.update({"status": outcome, "ended": now()})
        self._save()

    def finish(self, extract=True):
        """Scores the hidden checks, collects transcripts and tokens, bundles the repo, removes the run dir."""
        st, d = self.state, self.state["dir"]
        if st.get("finished"):
            return
        ref = self.shown_ref()
        tdir = f"{TASKS}/{st['task']}"
        try:
            st["hidden"] = scorer.score(tdir, d, st["base"], ref)
        except Exception as e:  # a broken tree still gets graded by the user; record why the checks didn't run
            st["hidden"] = {"error": repr(e)}
        os.makedirs(f"{self.sealed}/transcripts", exist_ok=True)
        proj = f"{harness.HOME}/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", d)
        for s in st["session_ids"]:
            if os.path.exists(f"{proj}/{s}.jsonl"):
                shutil.copy(f"{proj}/{s}.jsonl", f"{self.sealed}/transcripts/lead-{s[:8]}.jsonl")
            for f in glob.glob(f"{proj}/{s}/subagents/*"):
                shutil.copy(f, f"{self.sealed}/transcripts/")
        st["tokens"] = metrics.tokens(sorted(glob.glob(f"{self.sealed}/transcripts/*.jsonl")))
        final = self.diff()
        open(f"{self.sealed}/final.patch", "w").write(final)
        open(f"{self.public}/final.patch", "w").write(final)
        from decisions import extract as extract_decisions
        self.chat["decisions"] = extract_decisions(final, use_model=extract)
        if os.path.isdir(f"{d}/.team"):
            shutil.copytree(f"{d}/.team", f"{self.sealed}/team", dirs_exist_ok=True)
        subprocess.run(["git", "-C", d, "bundle", "create", f"{self.sealed}/repo.bundle", "--all"], capture_output=True)
        st["finished"] = now()
        self._save()
        shutil.rmtree(st["root"], ignore_errors=True)
