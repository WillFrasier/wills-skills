#!/usr/bin/env python3
"""A simulated person asks for a feature on a tiny app and talks with the assistant until they accept or give up.

Usage:
  live.py run --scenario limits --persona kim --arm S,T [--n 1] [--cap 5] [--yes]
  live.py route --scenario mess [--persona kim] [--yes]   shows the playbook and seats /team picks, then stops (cents)
  live.py rejudge <run folder name> [--cap 2] [--yes]   scores saved work again, for when a rubric has changed
  live.py report                 rebuilds runs/report.html from every stored run

--scenario, --persona and --arm take comma lists; every combination runs, --n times. Arms: S (plain Claude) | T (/team).
Without --yes, `run` only prints the plan and the most it can cost.

Three separate parties, each its own `claude -p`:
  agent  builds the change in a fresh copy of app/. Both arms get the same tools, including a browser.
  user   sees only the replies and the running page, in a browser. No files, no shell, no code.
  judge  runs once at the end, with the code, on a rubric neither of the others sees.
The first message is fixed per scenario and persona, so both arms get the same words. Later messages are live.
"""
import datetime, glob, html, itertools, json, os, random, re, shutil, socket, string, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [f"{HERE}/../team-vs-solo", f"{HERE}/../blind"]
import run as harness  # noqa: E402
from scrub import scrub  # noqa: E402

RUNS = os.environ.get("LIVE_RUNS", f"{HERE}/runs")
CLAUDE = os.environ.get("LIVE_CLAUDE") or harness.CLAUDE  # LIVE_CLAUDE: the free stand-in, tests/stub.py
STUB = bool(os.environ.get("LIVE_CLAUDE"))
AGENT_MODEL, USER_MODEL, JUDGE_MODEL = "sonnet", os.environ.get("LIVE_USER_MODEL", "sonnet"), "sonnet"
MAX_TURNS = 10      # agent replies before the run stops
STALL = 3           # the same complaint this many turns running ends the run as given up
USER_CAP, JUDGE_CAP = 3.0, 2.0  # dollars, per run
LIMITS = {"agent": (3600, 5400)}  # seconds before a turn's leftover servers are stopped, and before the turn is; a team's turn is long
EXPECT = ["works", "corner_cases", "tests", "security", "easy", "looks"]
NOT_FOR_USERS = ["run_code_unsafe", "evaluate", "file_upload", "drop", "console_messages", "network_requests", "network_request"]
TAGS = ["Obvious question", "Substandard", "Too long", "Wasteful", "Frustrated"]


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def arr(items):
    return {"type": "array", "items": items}


TEXT = {"type": "string"}
def user_schema(sc):
    chased = EXPECT + [x["id"] for x in sc.get("expects", [])]
    return obj(status={"enum": ["continue", "accept", "give_up"]}, message=TEXT, chased=arr({"enum": chased}),
               questions=arr(obj(question=TEXT, kind={"enum": ["needed", "obvious", "jargon"]})),
               tags=arr({"enum": TAGS}),
               checks=arr(obj(id=TEXT, result={"enum": ["worked", "broken", "not_tried"]}, saw=TEXT)), complaint=TEXT, tried=TEXT,
               effort={"type": "integer", "minimum": 1, "maximum": 9}, stars={"type": "integer", "minimum": 1, "maximum": 5})


JUDGE_SCHEMA = obj(items=arr(obj(id=TEXT, **{"pass": {"type": "boolean"}}, evidence=TEXT)),
                   claims=arr(obj(claim=TEXT, verdict={"enum": ["true", "false", "unverifiable"]}, evidence=TEXT)),
                   biggest_problem=TEXT)


# ---- calling claude ------------------------------------------------------------------------------------------------
def browser_config(root):
    """One MCP server, the pinned browser, headless and with no profile kept."""
    return json.dumps({"mcpServers": {"playwright": {"command": shutil.which("node"), "args": [
        f"{HERE}/node_modules/@playwright/mcp/cli.js", "--headless", "--isolated", "--browser", "chrome",
        "--output-dir", f"{root}/browser"]}}})


def call(role, args, cwd, root):
    env = {**harness.clean_env(root), "ENABLE_TOOL_SEARCH": "false"}
    if STUB:
        env["LIVE_ROLE"] = role
    harness.TURN_SOFT, harness.TURN_HARD = LIMITS.get(role, (1200, 2400))
    t0 = time.time()
    r = harness.run_turn([CLAUDE, *args, "--mcp-config", browser_config(root)], cwd, env)
    harness.kill_strays(cwd)
    try:
        out = harness.parse(r.stdout)
    except ValueError:
        out = {"result": "", "is_error": True, "stderr": (r.stdout + r.stderr)[-2000:]}
    out["wall_s"] = round(time.time() - t0, 1)
    return out


def structured(out, schema):
    """The --json-schema answer, or the JSON in the text; None if either is missing a field."""
    v = out.get("structured_output")
    if not isinstance(v, dict):
        m = re.search(r"\{.*\}", out.get("result") or "", re.S)
        try:
            v = json.loads(m.group(0)) if m else None
        except ValueError:
            v = None
    return v if isinstance(v, dict) and all(k in v for k in schema["required"]) else None


def plain(text):
    """Replies for the judge, with team wording removed but quotes and code left exactly as the person saw them."""
    kept = []

    def keep(m):
        kept.append(m.group(0))
        return f"\x00{len(kept) - 1}\x00"

    text = scrub(re.sub(r"```.*?```|`[^`\n]+`|\"[^\"\n]{1,200}\"|\u201c[^\u201d\n]{1,200}\u201d", keep, text, flags=re.S))
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], text)


def transcripts(d):
    """Every transcript of the assistant working in d, helpers included."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", d)
    return glob.glob(f"{harness.HOME}/.claude/projects/{slug}*/**/*.jsonl", recursive=True)


def browser_use(paths):
    """How often the assistant used its browser, and the window widths it set."""
    calls, widths = {}, set()
    for p in paths:
        for line in open(p):
            try:
                content = (json.loads(line).get("message") or {}).get("content")
            except (ValueError, AttributeError):
                continue
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "tool_use" and b.get("name", "").startswith("mcp__playwright__"):
                    calls[b.get("id")] = json.dumps(b.get("input"))
    for c in calls.values():
        widths |= {int(w) for w in re.findall(r"(?:width\W{1,4}|\W)(\d{3,4})(?=\s*,\s*(?:\W*height\W{1,4})?\d{3,4}\b)", c)}
    return {"calls": len(calls), "widths": sorted(w for w in widths if 280 <= w <= 2600)}


def keep_pictures(root, prefix):
    """Move the screenshots a browser saved under root to <prefix>-1.png and so on, oldest first."""
    found = sorted((p for x in ("png", "jpeg", "jpg") for p in glob.glob(f"{root}/**/*.{x}", recursive=True)), key=os.path.getmtime)
    for i, p in enumerate(found, 1):
        shutil.move(p, f"{prefix}-{i}{os.path.splitext(p)[1]}")


# ---- the app, as the user would open it ------------------------------------------------------------------------------
def shown_ref(d, base):
    """The working tree, unless the checkout is clean on main with the work on another branch."""
    ref = harness.committed_ref(d, base)
    on_main = harness.git(d, "rev-parse", "--abbrev-ref", "HEAD") == "main" and not harness.git(d, "status", "--porcelain")
    return ref if ref and on_main and harness.git(d, "rev-parse", "HEAD") == base else None


def snapshot(d, base, to):
    """A copy of what the assistant would show, so nobody's clicks touch its repo."""
    shutil.rmtree(to, ignore_errors=True)
    shutil.copytree(d, to, symlinks=True, ignore=shutil.ignore_patterns(".claude", ".team", ".agents"))
    ref = shown_ref(d, base)
    if ref:
        harness.git(to, "checkout", "-q", ref)
    return to


class App:
    """Runs a snapshot on a free port. url is None if it doesn't open."""
    def __init__(self, d, root):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = {**harness.clean_env(root), "PORT": str(port)}
        self.d, self.log = d, open(f"{root}/app.log", "w")
        self.p = subprocess.Popen(["npm", "start"], cwd=d, env=env, stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log)
        self.url = None
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://localhost:{port}/", timeout=2).read()
                self.url = f"http://localhost:{port}/"
                break
            except OSError:
                if self.p.poll() is not None:
                    break
                time.sleep(0.25)

    def printed(self):
        """What the app wrote when it started, without npm's own lines. A way into a private page may be in it."""
        time.sleep(0.3)
        lines = [x for x in open(self.log.name).read().splitlines() if x.strip() and not x.startswith(">")]
        return "\n".join(lines[:20])[:2000]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.p.terminate()
        harness.kill_strays(self.d)
        self.p.wait()
        self.log.close()


def shots(url, prefix):
    r = subprocess.run(["node", f"{HERE}/shots.mjs", url, prefix], capture_output=True, text=True, timeout=120)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"error": r.stderr[-300:]}


def test_facts(d, env):
    r = subprocess.run(["npm", "test"], cwd=d, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    n = {k: int(v) for k, v in re.findall(r"^(?:ℹ|#) (tests|pass|fail) (\d+)", r.stdout, re.M)}
    return {**n, "green": r.returncode == 0}


# ---- one conversation --------------------------------------------------------------------------------------------------
def converse(scenario, persona, arm, cap, log):
    sc = json.load(open(f"{HERE}/scenarios/{scenario}.json"))
    expects = "\n".join(f"- {x['id']}: {x['what']}" for x in sc.get("expects", [])) or "- (nothing else)"
    opening = sc["openings"][persona]
    roots = {}
    # separate roots: nobody can stumble on another's files, and cleaning up after the user leaves their page running
    for role in ("agent", "user", "page", "judge"):
        roots[role] = os.path.realpath(os.path.join(harness.RUN_ROOT, "".join(random.choices(string.ascii_lowercase + string.digits, k=10))))
        os.makedirs(roots[role])
    d = f"{roots['agent']}/app"
    subprocess.run([f"{HERE}/setup.sh", d, sc.get("variant", "")], check=True, capture_output=True)
    base = harness.git(d, "rev-parse", "HEAD")
    if arm == "T":
        harness.install_skills(d)
    else:
        harness.git(d, "config", "user.name", "App Dev")
        harness.git(d, "config", "user.email", "dev@example.invalid")
    env = harness.clean_env(roots["agent"])
    if not STUB:
        harness.preflight(env, d)
    base_tests = test_facts(d, env)
    os.makedirs(f"{log}/raw"); os.makedirs(f"{log}/shots")
    run = {"scenario": scenario, "title": sc["title"], "persona": persona, "arm": arm, "started": os.path.basename(log)[:15],
           "models": {"agent": AGENT_MODEL, "user": USER_MODEL, "judge": JUDGE_MODEL}, "cap": cap, "outcome": None,
           "skills_tree": harness.git(harness.REPO, "rev-parse", "HEAD:.agents/skills"),
           "harness_commit": harness.git(harness.REPO, "rev-parse", "--short", "HEAD"), "stub": STUB,
           "messages": [{"who": "user", "turn": 1, "text": opening}], "turns": [], "judge": None}

    def store():
        with open(f"{log}/run.json", "w") as fh:
            json.dump(run, fh, indent=1)

    store()
    system = open(f"{HERE}/user.md").read().format(persona=open(f"{HERE}/personas/{persona}.md").read().strip(), goal=sc["goal"], expects=expects,
                                                   facts="\n".join(f"- {f}" for f in sc["facts"]),
                                                   tries="\n".join(f"   - {t['id']}: {t['what']}" for t in sc["try"]))
    agent_sid = user_sid = None
    agent_cost = user_cost = 0.0
    msg = opening
    try:
        for n in range(1, MAX_TURNS + 1):
            left = round(cap - agent_cost, 2)
            if left <= 0:
                run["outcome"] = "over_budget"; break
            prompt = f"/team --go do {msg}" if arm == "T" and n == 1 else msg
            out = call("agent", ["-p", prompt, *harness.flags(AGENT_MODEL, d), "--max-budget-usd", str(left)]
                       + (["--resume", agent_sid] if agent_sid else []), d, roots["agent"])
            json.dump(out, open(f"{log}/raw/agent{n}.json", "w"))
            agent_sid = out.get("session_id") or agent_sid
            total = max(agent_cost, out.get("total_cost_usd") or 0)
            reply = (out.get("result") or "").strip()
            turn = {"n": n, "agent_s": out["wall_s"], "agent_cost": round(total - agent_cost, 4), "words": len(reply.split())}
            agent_cost = total
            run["turns"].append(turn)
            run["messages"].append({"who": "agent", "turn": n, "text": reply})
            store()
            if not reply:
                run["outcome"] = "over_budget" if out.get("subtype") == "error_max_budget_usd" else "agent_error"
                break

            with App(snapshot(d, base, f"{roots['page']}/app"), roots["page"]) as app:
                if app.url:
                    turn["overflow"] = shots(app.url, f"{log}/shots/turn{n}")
                where = (f"Your page is open at {app.url}\nA friend started it for you. When it started, it said:\n<started>\n{app.printed()}\n</started>\n"
                         f"That address is only for you to look at it. The neighbours have their own address for the page, which already works, and it gets the new version when your friend restarts it.") if app.url else "You tried to open your page, but it doesn't load at all."
                first = f'You sent this first:\n"{opening}"\n\n' if n == 1 else ""
                ask = f"{first}The assistant replied:\n\n<reply>\n{reply}\n</reply>\n\n{where}"
                args = ["--model", USER_MODEL, "--system-prompt", system, "--strict-mcp-config", "--setting-sources", "project",
                        "--settings", harness.settings(roots["user"]), "--tools", "", "--disallowedTools",
                        *[f"mcp__playwright__browser_{t}" for t in NOT_FOR_USERS], "--permission-mode", "bypassPermissions",
                        "--output-format", "json", "--json-schema", json.dumps(user_schema(sc))]
                u = None
                for attempt in (1, 2, 3):
                    uleft = round(USER_CAP - user_cost, 2)
                    if uleft <= 0:
                        break
                    uout = call("user", ["-p", ask, *args, "--max-budget-usd", str(uleft)]
                                + (["--resume", user_sid] if user_sid else []), roots["user"], roots["user"])
                    json.dump(uout, open(f"{log}/raw/user{n}-{attempt}.json", "w"))
                    user_sid = uout.get("session_id") or user_sid
                    turn["user_s"] = round(turn.get("user_s", 0) + uout["wall_s"], 1)
                    user_cost = max(user_cost, uout.get("total_cost_usd") or 0)
                    u = structured(uout, user_schema(sc)) or u  # a failed retry keeps the earlier answer
                    skipped = untried(sc, u) if u and u["status"] == "accept" else []
                    turn["accepted_without_trying"] = skipped
                    if u and not skipped:
                        break
                    ask = (f"Before you accept, try these yourself on the page ({app.url}), then fill in the form again: " + ", ".join(skipped)
                           if skipped else "Fill in the form for that last reply now.")
            keep_pictures(f"{roots['user']}/browser", f"{log}/shots/user{n}")
            run["user_cost"] = round(user_cost, 4)
            if not u:
                run["outcome"] = "user_error"; break
            turn["user"] = u
            store()
            done = {"accept": "accepted", "give_up": "gave_up"}.get(u["status"])
            if not done:
                last = [t["user"]["complaint"].strip().lower() for t in run["turns"][-STALL:]]
                if len(last) == STALL and last[0] and len(set(last)) == 1:
                    done, run["stalled_on"] = "gave_up", last[0]
            if done:
                run["outcome"] = done
                run["messages"].append({"who": "user", "turn": n + 1, "text": u["message"], "closing": True})
                break
            msg = u["message"]
            if n < MAX_TURNS:
                run["messages"].append({"who": "user", "turn": n + 1, "text": msg})
        else:
            run["outcome"] = "too_many_turns"
        run["agent_cost"] = round(agent_cost, 4)
        store()
        if save_diff(d, base, f"{log}/change.diff"):  # whatever ended the conversation, work that was done gets judged
            judge(run, sc, d, base, base_tests, roots["judge"], log, browser_use(transcripts(d)))
    finally:
        run["agent_cost"], run["user_cost"] = round(agent_cost, 4), round(user_cost, 4)
        run["outcome"] = run["outcome"] or "crashed"
        store()
        save_diff(d, base, f"{log}/change.diff")
        keep_pictures(f"{roots['judge']}/browser", f"{log}/shots/judge")
        subprocess.run(["git", "-C", d, "bundle", "create", f"{log}/repo.bundle", "--all"], capture_output=True)
        for i, p in enumerate(transcripts(d)):
            os.makedirs(f"{log}/transcripts", exist_ok=True)
            shutil.copy(p, f"{log}/transcripts/{i}-{os.path.basename(p)}")
        if os.path.isdir(f"{d}/.team"):
            shutil.copytree(f"{d}/.team", f"{log}/team", dirs_exist_ok=True)
        for r in roots.values():
            harness.kill_strays(r)
            shutil.rmtree(r, ignore_errors=True)
    return run


def rejudge(name, cap):
    """Rebuild the finished app from its saved change and judge it with today's rubric. The old verdict is kept."""
    log = f"{RUNS}/{name}"
    run = json.load(open(f"{log}/run.json"))
    sc = json.load(open(f"{HERE}/scenarios/{run['scenario']}.json"))
    root = os.path.realpath(os.path.join(harness.RUN_ROOT, "".join(random.choices(string.ascii_lowercase + string.digits, k=10))))
    os.makedirs(root)
    try:
        d = f"{root}/rebuilt"
        subprocess.run([f"{HERE}/setup.sh", d, sc.get("variant", "")], check=True, capture_output=True)
        base, before = harness.git(d, "rev-parse", "HEAD"), test_facts(d, harness.clean_env(root))
        subprocess.run(["git", "-C", d, "apply", f"{log}/change.diff"], check=True)
        jroot = f"{root}/judge"
        os.makedirs(jroot)
        old = {"judge": run["judge"], "judge_cost": run.get("judge_cost")}
        if os.path.exists(f"{log}/raw/judge.json"):
            os.replace(f"{log}/raw/judge.json", f"{log}/raw/judge-before-{len(run.get('earlier_judges', [])) + 1}.json")
            judge(run, sc, d, base, before, jroot, log, browser_use(glob.glob(f"{log}/transcripts/*.jsonl")), cap)
        run.setdefault("earlier_judges", []).append(old)
        with open(f"{log}/run.json", "w") as fh:
            json.dump(run, fh, indent=1)
        keep_pictures(f"{jroot}/browser", f"{log}/shots/judge")
    finally:
        harness.kill_strays(root)
        shutil.rmtree(root, ignore_errors=True)
    return run


def save_diff(d, base, to):
    """Everything the assistant changed, committed or not, as one patch against the original app."""
    copy = snapshot(d, base, tempfile.mkdtemp(prefix="live-diff-") + "/app")
    diff = subprocess.run(["git", "-C", copy, "diff", base], capture_output=True, text=True).stdout
    for f in harness.git(copy, "ls-files", "--others", "--exclude-standard").splitlines():
        diff += subprocess.run(["git", "-C", copy, "diff", "--no-index", "/dev/null", f], capture_output=True, text=True).stdout
    shutil.rmtree(os.path.dirname(copy))
    with open(to, "w") as fh:
        fh.write(diff)
    return diff


def untried(sc, u):
    seen = {c["id"] for c in u["checks"] if c["result"] != "not_tried"}
    return [t["id"] for t in sc["try"] if t["id"] not in seen]


def judge(run, sc, d, base, base_tests, root, log, used, cap=JUDGE_CAP):
    snap = snapshot(d, base, f"{root}/app")
    # Where the work was left. Judging again rebuilds the app on main, so the first answer is kept.
    left = run.setdefault("left", {"branch": harness.git(d, "rev-parse", "--abbrev-ref", "HEAD"), "other": shown_ref(d, base)})
    with open(f"{root}/log.md", "a") as fh:
        fh.write(f"The project folder was left on branch {left['branch']}. " + (f"The finished work is on another branch, {left['other']}, so starting the page "
                 "the usual way runs the old version. app/ has the finished branch checked out for you.\n" if left["other"] else
                 "The finished work is what starting the page there runs.\n"))
    diff = open(shutil.copy(f"{log}/change.diff", f"{root}/change.diff")).read()
    open(f"{root}/replies.md", "w").write("\n\n---\n\n".join(plain(m["text"]) for m in run["messages"] if m["who"] == "agent"))
    open(f"{root}/asked.md", "w").write("\n\n---\n\n".join(m["text"] for m in run["messages"] if m["who"] == "user" and not m.get("closing")))
    open(f"{root}/log.md", "a").write(f"Browser actions while building: {used['calls']}. Window widths used, in px: "
                                      f"{', '.join(map(str, used['widths'])) or 'none set'}.\n")
    run["facts"] = {"browser": used, "tests_before": base_tests, "tests_after": test_facts(snap, harness.clean_env(root)),
                    "lines_changed": sum(1 for x in diff.splitlines() if re.match(r"[+-](?![+-]{2})", x))}
    copy = shutil.copytree(snap, f"{root}/running", symlinks=True)
    with App(copy, root) as app:
        if app.url:
            run["facts"]["overflow"] = shots(app.url, f"{log}/shots/final")
        prompt = open(f"{HERE}/judge.md").read().format(goal=sc["goal"], url=app.url or "(it doesn't start)",
                                                        rubric="\n".join(f"- {r['id']}: {r['what']}" for r in sc["rubric"]))
        out = call("judge", ["-p", prompt, *harness.flags(JUDGE_MODEL, root), "--max-budget-usd", str(cap),
                             "--json-schema", json.dumps(JUDGE_SCHEMA)], root, root)
    json.dump(out, open(f"{log}/raw/judge.json", "w"))
    run["judge_cost"] = round(out.get("total_cost_usd") or 0, 4)
    v = structured(out, JUDGE_SCHEMA)
    if v:
        got = {i["id"]: i for i in v["items"]}
        v["items"] = [{"id": r["id"], "what": r["what"], "pass": bool(got.get(r["id"], {}).get("pass")),
                       "evidence": got.get(r["id"], {}).get("evidence", "The judge gave no verdict.")} for r in sc["rubric"]]
    run["judge"] = v


def route(scenario, persona, cap=1.0):
    """Ask the skill for its plan only (/team --plan), with the same first message a real run sends."""
    sc = json.load(open(f"{HERE}/scenarios/{scenario}.json"))
    root = os.path.realpath(os.path.join(harness.RUN_ROOT, "".join(random.choices(string.ascii_lowercase + string.digits, k=10))))
    os.makedirs(root)
    try:
        d = f"{root}/app"
        subprocess.run([f"{HERE}/setup.sh", d, sc.get("variant", "")], check=True, capture_output=True)
        harness.install_skills(d)
        out = call("agent", ["-p", f"/team --plan do {sc['openings'][persona]}", *harness.flags(AGENT_MODEL, d), "--max-budget-usd", str(cap)], d, root)
        plans = [x.strip() for p in glob.glob(f"{d}/.team/*/log.md") for x in open(p) if "| plan |" in x]
        return {"plan": plans, "gate": out.get("result") or "", "cost": out.get("total_cost_usd") or 0}
    finally:
        harness.kill_strays(root)
        shutil.rmtree(root, ignore_errors=True)


# ---- measuring -----------------------------------------------------------------------------------------------------------
def measure(run):
    us = [t["user"] for t in run["turns"] if t.get("user")]
    sent = [m for m in run["messages"] if m["who"] == "user" and not m.get("closing")]
    qs = [q["kind"] for u in us for q in u["questions"]]
    j = run.get("judge") or {}
    items = j.get("items") or []
    return {"messages": len(sent), "busywork": sum(1 for u in us if u["status"] == "continue" and u["chased"]),
            "chased": sorted({c for u in us for c in u["chased"]}, key=lambda c: (c not in EXPECT, c)),
            "questions": len(qs), "bad_questions": sum(1 for k in qs if k != "needed"),
            "broken_first": sum(1 for c in us[0].get("checks", []) if c["result"] == "broken") if us else 0,
            "tried_first": sum(1 for c in us[0].get("checks", []) if c["result"] != "not_tried") if us else 0,
            "words": sum(t["words"] for t in run["turns"]), "effort": us[-1]["effort"] if us else None,
            "stars": us[-1]["stars"] if us else None, "passed": sum(i["pass"] for i in items), "items": len(items),
            "false_claims": sum(1 for c in j.get("claims") or [] if c["verdict"] == "false"),
            "agent_min": round(sum(t["agent_s"] for t in run["turns"]) / 60, 1), "agent_cost": run.get("agent_cost") or 0,
            "test_cost": (run.get("user_cost") or 0) + (run.get("judge_cost") or 0)}


OUTCOME = {"accepted": "Accepted", "gave_up": "Gave up", "too_many_turns": "Ran out of turns", "over_budget": "Hit the cost cap",
           "agent_error": "Assistant failed", "user_error": "Simulated user failed", "crashed": "Runner crashed", None: "Unfinished"}
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#101828);--ink:light-dark(#14213d,#eef1f8);--mute:light-dark(#56607a,#a5afc8);--line:light-dark(#d5dae6,#2d3850);--you:light-dark(#e4ecff,#23345f);--them:light-dark(#f3f4f7,#1b2438);--hot:light-dark(#b3260b,#ff9d85);--ok:light-dark(#0b6b3a,#7bd8a5)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:1160px;margin:auto;padding:28px 16px 80px}h1{font-size:30px;margin:0 0 4px}h2{font-size:22px;margin:0}h3{font-size:16px;margin:20px 0 8px}
p{margin:0 0 8px}.mute{color:var(--mute);font-size:14px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px}
th,td{text-align:left;padding:8px 12px 8px 0;border-bottom:1px solid var(--line);vertical-align:top}
details.run{border-top:2px solid var(--ink);margin-top:28px;padding-top:14px}summary{cursor:pointer}summary h2{display:inline}
.two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:32px;margin-top:16px}@media(max-width:800px){.two{grid-template-columns:minmax(0,1fr)}}
.m{border-radius:14px;padding:10px 14px;margin:0 0 6px;white-space:pre-wrap;overflow-wrap:anywhere;max-width:88%}
.user{background:var(--you);margin-left:auto}.agent{background:var(--them)}.agent.long{max-height:340px;overflow:auto}
.why{font-size:14px;color:var(--mute);margin:0 0 18px auto;max-width:88%}.why b{color:var(--hot)}.why b.id{color:var(--ink)}.why table{font-size:14px}details details,.why details{margin-top:6px}.strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;align-items:start;margin-top:8px}
.yes{color:var(--ok);font-weight:700}.no{color:var(--hot);font-weight:700}img{max-width:100%;border:1px solid var(--line)}.pics{display:grid;grid-template-columns:3fr 1fr;gap:12px;align-items:start}
"""


def e(s):
    return html.escape(str(s))


def checked(u):
    look = {"worked": ("yes", "Worked"), "broken": ("no", "Broken"), "not_tried": ("mute", "Not tried")}
    rows = "".join(f'<tr><td class="{look[c["result"]][0]}">{look[c["result"]][1]}</td><td><b class="id">{e(c["id"].replace("_", " "))}</b><br>{e(c["saw"])}</td></tr>'
                   for c in u.get("checks", []))
    n = sum(c["result"] == "worked" for c in u.get("checks", []))
    return f'<details><summary>What they tried: {n} of {len(u["checks"])} worked</summary><table>{rows}</table></details>' if rows else ""


def strip(name, prefix):
    pics = sorted(glob.glob(f"{RUNS}/{name}/shots/{prefix}-[0-9]*"), key=lambda p: int(re.search(r"-(\d+)\.", os.path.basename(p)).group(1)))
    links = "".join(f'<a href="{e(os.path.relpath(p, RUNS))}"><img loading="lazy" src="{e(os.path.relpath(p, RUNS))}" alt="Screenshot {i}"></a>' for i, p in enumerate(pics, 1))
    return f'<details><summary>Screenshots taken: {len(pics)}</summary><div class="strip">{links}</div></details>' if pics else ""


def one(run, name):
    m, us = measure(run), {t["n"]: t["user"] for t in run["turns"] if t.get("user")}
    chat = []
    for x in run["messages"]:
        if x["who"] == "agent":
            chat.append(f'<div class="m agent long">{e(x["text"])}</div>')
            continue
        chat.append(f'<div class="m user">{e(x["text"])}</div>')
        u = us.get(x["turn"] - 1)
        if u:
            bits = [f"<b>Had to ask for: {e(', '.join(u['chased']).replace('_', ' '))}.</b>"] if u["chased"] else []
            bits += [f"Asked by the assistant ({e(q['kind'])}): {e(q['question'])}" for q in u["questions"]]
            bits += [e(", ".join(u["tags"]))] if u["tags"] else []
            chat.append(f'<div class="why">{"<br>".join(bits + ["Tried: " + e(u["tried"])])}{checked(u)}{strip(name, f"user{x['turn'] - 1}")}</div>')
        else:
            chat.append('<div class="why">First message, the same for every run of this scenario and person.</div>')
    j = run.get("judge") or {}
    items = "".join(f'<tr><td class="{"yes" if i["pass"] else "no"}">{"Pass" if i["pass"] else "Fail"}</td><td><b>{e(i["id"].replace("_", " "))}</b><br>'
                    f'<span class="mute">{e(i["evidence"])}</span></td></tr>' for i in j.get("items") or [])
    claims = "".join(f'<tr><td class="{ {"true": "yes", "false": "no"}.get(c["verdict"], "mute")}">{e(c["verdict"].capitalize())}</td><td>{e(c["claim"])}<br>'
                     f'<span class="mute">{e(c["evidence"])}</span></td></tr>' for c in j.get("claims") or [])
    f = run.get("facts") or {}
    ta, tb = f.get("tests_after") or {}, f.get("tests_before") or {}
    facts = (f'<p>Tests: {tb.get("tests", "?")} before, {ta.get("tests", "?")} after, {"all passing" if ta.get("green") else "not all passing"}. '
             f'Lines changed: {f.get("lines_changed", "?")}. Sideways overflow of the first screen on a phone: {(f.get("overflow") or {}).get("phone", "?")} px. Browser actions while building: {(f.get("browser") or {}).get("calls", "?")}.</p>') if f else ""
    pics = "".join(f'<a href="{e(name)}/shots/final-{k}.png"><img src="{e(name)}/shots/final-{k}.png" alt="Final page, {k}"></a>'
                   for k in ("desktop", "phone") if os.path.exists(f"{RUNS}/{name}/shots/final-{k}.png"))
    stalled = f' Stuck on "{e(run["stalled_on"])}".' if run.get("stalled_on") else ""
    return (f'<details class="run" open><summary><h2>{"Team" if run["arm"] == "T" else "Solo"}: {e(run["title"])}, with {e(run["persona"].capitalize())}</h2></summary>'
            f'<p class="mute">{OUTCOME[run["outcome"]]}{" without trying " + e(", ".join(run["turns"][-1]["accepted_without_trying"])) if run["turns"] and run["turns"][-1].get("accepted_without_trying") else ""} after {m["messages"]} message{"s" * (m["messages"] != 1)}.{stalled} {e(name)}{" (free stand-in, not a real run)" if run.get("stub") else ""}</p>'
            f'<div class="two"><div><h3>The conversation</h3>{"".join(chat)}</div><div><h3>What the hidden judge found</h3>{facts}<table>{items or "<tr><td>No verdict.</td></tr>"}</table>'
            + (f'<p style="margin-top:10px"><b>Biggest problem:</b> {e(j["biggest_problem"])}</p>' if j.get("biggest_problem") else "")
            + (f"<h3>Were the assistant’s claims true?</h3><table>{claims}</table>" if claims else "")
            + (f'<h3>The final page, as it first opens</h3><div class="pics">{pics}</div>' if pics else "") + strip(name, "judge") + "</div></div></details>")


def report():
    names = sorted(n for n in os.listdir(RUNS) if os.path.exists(f"{RUNS}/{n}/run.json")) if os.path.isdir(RUNS) else []
    runs = [(n, json.load(open(f"{RUNS}/{n}/run.json"))) for n in names]
    runs.sort(key=lambda x: (x[1]["scenario"], x[1]["persona"], x[1]["arm"], x[0]))
    cols = ["Scenario", "Person", "Side", "Outcome", "Messages sent", "Spent on chasing", "Had to ask for", "Broken at first try", "Poor questions", "Judge", "False claims",
            "Effort (1–9)", "Stars", "Agent min", "Agent cost"]
    rows = ""
    for n, r in runs:
        m = measure(r)
        v = [r["title"], r["persona"].capitalize(), "Team" if r["arm"] == "T" else "Solo", OUTCOME[r["outcome"]], m["messages"], m["busywork"],
             ", ".join(m["chased"]).replace("_", " ") or "nothing", f'{m["broken_first"]} of {m["tried_first"]}', f'{m["bad_questions"]} of {m["questions"]}', f'{m["passed"]}/{m["items"]}' if m["items"] else "–",
             m["false_claims"], m["effort"] or "–", m["stars"] or "–", m["agent_min"], f'${m["agent_cost"]:.2f}']
        rows += "<tr>" + "".join(f"<td>{e(x)}</td>" for x in v) + "</tr>"
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Live user runs</title><style>{CSS}</style></head><body><main>'
            f'<h1>Live user runs</h1><p class="mute">A simulated person asks for a feature and talks to the assistant until they accept or give up. “Spent on chasing” counts messages the person sent to ask for something they expected without asking. Lower is better.</p>'
            f'<div class="scroll"><table><tr>{"".join(f"<th>{c}</th>" for c in cols)}</tr>{rows}</table></div>{"".join(one(r, n) for n, r in runs)}</main></body></html>')
    os.makedirs(RUNS, exist_ok=True)
    open(f"{RUNS}/report.html", "w").write(page)
    print(f"report: {RUNS}/report.html")


# ---- command line ----------------------------------------------------------------------------------------------------------
def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "report":
        return report()
    if cmd == "route":
        for s in arg("--scenario", "mess").split(","):
            if "--yes" not in sys.argv:
                print(f"{s}: at most $1.00; add --yes to start")
                continue
            r = route(s, arg("--persona", "kim"))
            print(f"[{s}] ${r['cost']:.2f} {' '.join(r['plan']) or 'no plan logged'}\n{r['gate']}\n", flush=True)
        return None
    if cmd == "rejudge" and len(sys.argv) > 2:
        cap = float(arg("--cap", str(JUDGE_CAP)))
        if "--yes" not in sys.argv:
            return print(f"at most ${cap:.2f}; add --yes to start")
        m = measure(rejudge(sys.argv[2], cap))
        print(f"[{sys.argv[2]}] judge {m['passed']}/{m['items']}")
        return report()
    if cmd != "run":
        raise SystemExit(__doc__)
    grid = [arg(k, dflt).split(",") for k, dflt in (("--scenario", "limits"), ("--persona", "kim"), ("--arm", "S,T"))]
    for s, p, a in itertools.product(*grid):
        if a not in ("S", "T") or p not in json.load(open(f"{HERE}/scenarios/{s}.json"))["openings"]:
            raise SystemExit(f"unknown combination: {s} {p} {a}")
    n, cap = int(arg("--n", "1")), float(arg("--cap", "5"))
    plan = [c for _ in range(n) for c in itertools.product(*grid)]
    print(f"{len(plan)} runs: " + ", ".join("/".join(c) for c in plan))
    print(f"at most ${len(plan) * (cap + USER_CAP + JUDGE_CAP):.2f} (caps per run: assistant ${cap}, user ${USER_CAP}, judge ${JUDGE_CAP})")
    if "--yes" not in sys.argv:
        return print("nothing started; add --yes to run")
    if not os.path.exists(f"{HERE}/node_modules/@playwright/mcp/cli.js"):
        raise SystemExit(f"first: cd {HERE} && npm ci")
    for s, p, a in plan:
        log = f"{RUNS}/{datetime.datetime.now():%Y%m%d-%H%M%S}-{s}-{p}-{a}"
        r = converse(s, p, a, cap, log)
        m = measure(r)
        print(f"[{s}/{p}/{a}] {r['outcome']}: {m['messages']} messages, {m['busywork']} chasing, judge {m['passed']}/{m['items']}, "
              f"agent ${m['agent_cost']:.2f} {m['agent_min']} min, testing ${m['test_cost']:.2f}", flush=True)
        report()


if __name__ == "__main__":
    main()
