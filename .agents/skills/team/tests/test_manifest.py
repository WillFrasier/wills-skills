#!/usr/bin/env python3
"""Checks for `status.py --manifest`, the per-job manipulation check.

Run: python3 tests/test_manifest.py
Each case builds a throwaway repo with a forced-mode team (.team/x/ with a
`forced:` line in roster.md and a seats file) and fake Claude Code transcripts
under a temporary HOME, then checks manifest.json.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "status.py"
sys.dont_write_bytecode = True  # keep __pycache__ out of the installed skill
sys.path.insert(0, str(SCRIPT.parent))
import status  # noqa: E402

SEATS = """playbook: builder-critic

| label | persona | agent type | model | effort | purpose |
|---|---|---|---|---|---|
| dev | developer | team-builder | haiku | medium | builds the feature |
| user | end-user | team-reader | haiku | medium | lists unstated expectations, checks them |
| reviewer | code-reviewer | team-reader | sonnet | high | reviews the diff |
"""

ROSTER = """status: live
autonomy: high (config)
forced: .claude/arms/TH.md
playbook: builder-critic

| label | persona | agent type | model | effort | spec | agent id | worktree | status | jobs done |
|---|---|---|---|---|---|---|---|---|---|
| dev | developer | team-builder | haiku | medium | .team/x/seats/dev.md | a1 | | idle | 1 |
| user | end-user | team-reader | haiku | medium | .team/x/seats/user.md | a2 | | idle | 1 |
| reviewer | code-reviewer | team-reader | sonnet | high | .team/x/seats/reviewer.md | {rev_id} | | idle | 0 |
"""

LOG = """time | seat | event | job | note
2026-03-01T10:01:00Z | lead | plan | TASK 1 | reviews · playbook scoped-build · Q6 · size M
2026-03-01T10:01:05Z | dev | start | TASK 1 | build
2026-03-01T10:02:00Z | lead -> user | predicted: 5-star scale, not asking
2026-03-01T10:03:00Z | lead -> user | asking: should reviews be editable?
2026-03-01T10:09:00Z | dev | done | TASK 1 |
"""


def usage(inp, out):
    return {"input_tokens": inp, "output_tokens": out, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}


def assistant(t, model, content, mid, inp=1000, out=100):
    return {"type": "assistant", "timestamp": t,
            "message": {"id": mid, "model": model, "content": content, "usage": usage(inp, out)}}


def write_jsonl(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(i) + "\n" for i in items))


def build(tmp, read_input, spawns, rev_id="a3", seats_file=SEATS):
    home, repo = tmp / "home", tmp / "repo"
    team = repo / ".team" / "x"
    team.mkdir(parents=True)
    (repo / ".claude" / "arms").mkdir(parents=True)
    (repo / ".claude" / "arms" / "TH.md").write_text(seats_file)
    (team / "roster.md").write_text(ROSTER.format(rev_id=rev_id))
    (team / "log.md").write_text(LOG)
    project = home / ".claude" / "projects" / status.re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
    lead = [
        {"type": "user", "timestamp": "2026-03-01T10:00:00Z", "message": {"content": "/team --go --seats x do reviews"}},
        assistant("2026-03-01T10:00:10Z", "claude-sonnet-5-5",
                  [{"type": "tool_use", "name": read_input[0], "input": read_input[1]}], "m1"),
        {"type": "user", "timestamp": "2026-03-01T10:00:11Z",
         "message": {"content": [{"type": "tool_result", "content": "..."}]}},
        assistant("2026-03-01T10:08:00Z", "claude-sonnet-5-5", [{"type": "text", "text": "done"}], "m2"),
    ]
    write_jsonl(project / "s1.jsonl", lead)
    for i, (aid, atype, model, served, *label) in enumerate(spawns):
        sub = project / "s1" / "subagents" / f"agent-{aid}.jsonl"
        prompt = [{"type": "user", "timestamp": f"2026-03-01T10:0{2 + i}:00Z",
                   "message": {"content": f"Read .team/x/seats/{label[0]}.md. Your name: {label[0]}."}}] if label else []
        write_jsonl(sub, prompt + [assistant(f"2026-03-01T10:0{2 + i}:00Z", served, [{"type": "text", "text": "ok"}],
                                    f"s{aid}", inp=2000, out=300)])
        sub.with_name(f"agent-{aid}.meta.json").write_text(json.dumps(
            {"agentType": atype, "model": model, "effort": "medium", "description": f"seat {aid}"}))
    env = dict(os.environ, HOME=str(home))
    r = subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"],
                       capture_output=True, text=True, env=env)
    check(r.returncode == 0, f"status.py --manifest exits 0: {r.stderr}")
    return json.loads((team / "manifest.json").read_text()), r.stdout, team, env


def check(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")


FULL_READ = ("Read", {"file_path": "/r/.claude/skills/proactive/SKILL.md"})
ALL_SPAWNS = [("a1", "team-builder", "haiku", "claude-haiku-5-5"),
              ("a2", "team-reader", "haiku", "claude-haiku-5-5"),
              ("a3", "team-reader", "sonnet", "claude-sonnet-5-5")]

# Seats file parser.
with tempfile.TemporaryDirectory() as t:
    f = Path(t) / "TH.md"
    f.write_text(SEATS)
    spec = status.read_seats_file(f)
    check(spec["playbook"] == "builder-critic", "seats file playbook line is read")
    check([s["label"] for s in spec["seats"]] == ["dev", "user", "reviewer"], "one seat per table row")
    check(spec["seats"][2] == {"label": "reviewer", "persona": "code-reviewer", "agent_type": "team-reader",
                               "model": "sonnet", "effort": "high", "purpose": "reviews the diff"},
          "seat fields come from the header")

# Every seat spawned on its model, proactive read in full: treatment given.
with tempfile.TemporaryDirectory() as t:
    m, out, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    job = m["jobs"]["TASK 1"]
    check(m["latest"] == "TASK 1", "latest job recorded")
    check(job["forced"] is True and job["seats_file"] == ".claude/arms/TH.md", "forced comes from roster.md")
    check(job["playbook"] == "builder-critic", "playbook comes from roster.md")
    check(job["proactive_read"] == "full", "a Read with no offset or limit is a full read")
    check(job["forced_ok"] is True and job["missing_seats"] == [], "all forced seats spawned")
    check(all(s["spawned"] for s in job["seats"]), "every roster seat matched to a spawn")
    dev = next(s for s in job["seats"] if s["label"] == "dev")
    check(dev["actual"]["served_model"] == "claude-haiku-5-5", "served model comes from the seat's transcript")
    check(dev["tokens"]["input"] == 2000 and dev["tokens"]["output"] == 300, "per-seat tokens")
    check(dev["cost_usd"] > 0, "per-seat cost")
    check(job["lead_cost_usd"] > 0, "lead cost counted from the turn's first prompt")
    check(job["questions_to_user"] == 1, "one logged question; 'not asking' is not a question")
    check("forced ok=True" in out and "proactive full" in out, f"one summary line printed: {out}")
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    again = json.loads((team / "manifest.json").read_text())
    check(list(again["jobs"]) == ["TASK 1"], "a rerun replaces the job's entry")

# A missing seat and a partial proactive read.
with tempfile.TemporaryDirectory() as t:
    partial = ("Bash", {"command": "cd /r && sed -n '1,40p' .claude/skills/proactive/SKILL.md"})
    m, _, _, _ = build(Path(t), partial, ALL_SPAWNS[:2], rev_id="")
    job = m["jobs"]["TASK 1"]
    check(job["proactive_read"] == "partial", "sed of proactive is a partial read")
    check(job["forced_ok"] is False and job["missing_seats"] == ["reviewer"], "missing reviewer is caught")
    check(not next(s for s in job["seats"] if s["label"] == "reviewer")["spawned"], "unspawned seat marked")

# The reviewer ran on the wrong model, plus a scout no seat names.
with tempfile.TemporaryDirectory() as t:
    cat = ("Bash", {"command": "cat /r/.claude/skills/proactive/SKILL.md"})
    spawns = ALL_SPAWNS[:2] + [("a3", "team-reader", "sonnet", "claude-opus-5-5"),
                               ("a9", "team-reader", "opus", "claude-opus-5-5")]
    m, _, _, _ = build(Path(t), cat, spawns)
    job = m["jobs"]["TASK 1"]
    check(job["proactive_read"] == "full", "plain cat of proactive is a full read")
    check(job["missing_seats"] == ["reviewer"], "a seat served by another model family does not count")
    check(set(job["off_file_spawns"]) == {"a3", "a9"}, "spawns on a model the file never names are flagged")
    check([s["agent_id"] for s in job["extra_spawns"]] == ["a9"], "a spawn with no roster row is an extra")

# Labelled seats all match, but dev is respawned on sonnet, and an unlabelled sonnet builder appears.
with tempfile.TemporaryDirectory() as t:
    labelled = [sp + (lab,) for sp, lab in zip(ALL_SPAWNS, ["dev", "user", "reviewer"])]
    m, _, _, _ = build(Path(t), FULL_READ, labelled + [("a4", "team-builder", "sonnet", "claude-sonnet-5-5", "dev"),
                                                       ("a5", "team-builder", "sonnet", "claude-sonnet-5-5")])
    job = m["jobs"]["TASK 1"]
    check(job["missing_seats"] == [], "every labelled seat matched its row")
    check(set(job["off_file_spawns"]) == {"a4", "a5"} and job["forced_ok"] is False,
          f"a seat respawned off its row's model is caught, though the file names that model: {job['off_file_spawns']}")

# A forced line in backticks still finds the seats file.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    roster = team / "roster.md"
    roster.write_text(roster.read_text().replace("forced: .claude/arms/TH.md", "forced: `.claude/arms/TH.md`"))
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(job["forced_ok"] is True and "seats_file_error" not in job, "backticks around the forced path are ignored")

# No forced line: forced false, no seats-file fields.
with tempfile.TemporaryDirectory() as t:
    tmp = Path(t)
    no_read = ("Read", {"file_path": "/r/src/app.ts"})
    m, _, team, env = build(tmp, no_read, ALL_SPAWNS)
    roster = team / "roster.md"
    roster.write_text("\n".join(l for l in roster.read_text().splitlines() if not l.startswith("forced:")) + "\n")
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(job["forced"] is False and "forced_ok" not in job, "an unforced team has no forced check")
    check(job["proactive_read"] == "no", "no read of proactive")

# Expectations file: counts by decision and by check; missing file gives None.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    check(m["jobs"]["TASK 1"]["expectations"] is None, "no expectations file -> None")
    (team / "expectations").mkdir()
    (team / "expectations" / "task-1.md").write_text("""| id | expectation | source | decision | check |
|---|---|---|---|---|
| E1 | only members can post | product sense | build | met: test 'non-member gets 403' |
| E2 | newest first | repo | build | unmet: sorted oldest first |
| E3 | admin can remove | product sense | build | |
| E4 | photo uploads | product sense | skip: out of scope | |
| A1 | add a sort control | user | build | met: test sort.spec |
| E5 | moderation queue | user model | ask | |
""")
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    ex = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]["expectations"]
    check((ex["build"], ex["ask"], ex["skip"], ex["met"], ex["unmet"], ex["unchecked"]) == (4, 1, 1, 2, 1, 1) and ex["asks"] == 1,
          f"expectation counts: {ex}")

# Blank roster ids: seats still pair with their spawns. Unreadable transcripts: "unchecked", not zeros.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    roster = team / "roster.md"
    roster.write_text(roster.read_text().replace("| a1 |", "| |").replace("| a2 |", "| |").replace("| a3 |", "| |"))
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest", "--job", "TASK 1"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(all(r["spawned"] for r in job["seats"]) and job["extra_spawns"] == [],
          f"blank ids pair by type and model: {[(r['label'], r['spawned']) for r in job['seats']]}")
    empty = dict(env, HOME=str(Path(t) / "nohome"))
    out = subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, text=True, env=empty, check=True).stdout
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(job["transcripts_readable"] is False and "unchecked" in out, "unreadable transcripts are reported, not zeroed")

# The plan line's note records the lead's own choice of playbook, shape question and size.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    job = m["jobs"]["TASK 1"]
    check((job["shape_question"], job["size"]) == ("6", "M"), f"plan line choice recorded: {(job['shape_question'], job['size'])}")
    roster = team / "roster.md"
    roster.write_text("\n".join(l for l in roster.read_text().splitlines() if not l.startswith(("playbook:", "forced:"))) + "\n")
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(job["playbook"] == "scoped-build", f"unforced: playbook from the plan line: {job['playbook']}")

# A seat spawned twice (a fresh pm for Sign-off): both agents listed on the seat, nothing off-file.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS + [("a4", "team-reader", "haiku", "claude-haiku-5-5", "user")])
    job = m["jobs"]["TASK 1"]
    user = next(s for s in job["seats"] if s["label"] == "user")
    check([x["agent_id"] for x in user["spawns"]] == ["a2", "a4"], f"fresh respawn listed on its seat: {user['spawns']}")
    check(len(next(s for s in job["seats"] if s["label"] == "dev")["spawns"]) == 1, "other seats keep one spawn")
    check(job["missing_seats"] == [], "a respawn doesn't make a seat missing")

# An unforced 12-cell roster: base tier and signals are recorded, tier.py recomputes them, a mismatch is flagged.
TIER_ROSTER = """status: live
autonomy: high (config)

| label | persona | agent type | base | signals | model | effort | spec | agent id | worktree | status | jobs done |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | developer | team-builder | standard | D3 | haiku | low | .team/x/seats/dev.md | a1 | | idle | 1 |
| user | end-user | team-reader | standard | U5 | haiku | medium | .team/x/seats/user.md | a2 | | idle | 1 |
| reviewer | code-reviewer | team-reader | standard | D2 D4 | sonnet | medium | .team/x/seats/reviewer.md | a3 | | idle | 0 |
"""
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    (team / "roster.md").write_text(TIER_ROSTER)
    r = subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, text=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    seat = {s["label"]: s for s in job["seats"]}
    check(seat["dev"]["base"] == "standard" and seat["dev"]["signals"] == ["D3"], "base and signals recorded")
    check(seat["dev"]["tier"] == "light" and seat["dev"]["tier_ok"] is True, f"D3 moves standard to light: {seat['dev']}")
    check(seat["user"]["tier"] == "deep" and seat["user"]["tier_ok"] is False, "U5 gives deep; haiku row is a mismatch")
    check("warning: roster row 'user'" in r.stderr, "mismatch warned on stderr")
    check(seat["reviewer"]["tier"] == "standard" and seat["reviewer"]["tier_ok"] is True, "code-reviewer floor holds at standard")
    check(all(s["choice_source"] == "signals" for s in job["seats"]), "unforced rows with a base: choice_source signals")
    out = subprocess.run([sys.executable, str(SCRIPT), str(team), "--export-seats"], capture_output=True, text=True, env=env, check=True).stdout
    spec = status.parse_seats(out)
    check([(s["label"], s["model"], s["effort"]) for s in spec["seats"]] ==
          [("dev", "haiku", "low"), ("user", "haiku", "medium"), ("reviewer", "sonnet", "medium")],
          f"export-seats round-trips through parse_seats: {spec['seats']}")
    check(spec["seats"][0]["purpose"] == "standard D3", "export keeps base and signals as the purpose")

# Legacy 10-cell rows still parse, with no base tier: choice_source unrecorded.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    roster = team / "roster.md"
    roster.write_text("\n".join(l for l in roster.read_text().splitlines() if not l.startswith("forced:")) + "\n")
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(all(s["base"] is None and s["tier"] is None and s["choice_source"] == "unrecorded" for s in job["seats"]),
          "10-cell rows: no tier, choice_source unrecorded")

# An arm file: its disabled playbooks and personas, and the routed playbook from the plan line, are recorded.
with tempfile.TemporaryDirectory() as t:
    m, _, team, env = build(Path(t), FULL_READ, ALL_SPAWNS)
    repo = team.parent.parent
    (repo / ".claude" / "arms" / "no-pm.md").write_text("disable-playbooks: scoped-build\ndisable-personas: pm, `qa`\n")
    roster = team / "roster.md"
    roster.write_text("\n".join(l for l in roster.read_text().splitlines() if not l.startswith(("forced:", "playbook:")))
                      .replace("autonomy: high (config)", "autonomy: high (config)\narm: .claude/arms/no-pm.md") + "\n")
    log = team / "log.md"
    log.write_text(log.read_text().replace("playbook scoped-build · Q6", "playbook solo · routed scoped-build · Q6"))
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(job["playbook"] == "solo" and job["routed_playbook"] == "scoped-build", f"ran vs routed: {job['playbook']}, {job['routed_playbook']}")
    check(job["arm"] == {"file": ".claude/arms/no-pm.md", "disable_playbooks": ["scoped-build"], "disable_personas": ["pm", "qa"]},
          f"arm recorded: {job['arm']}")
    log.write_text(log.read_text().replace("playbook solo · routed scoped-build", "playbook scoped-build"))
    roster.write_text(roster.read_text().replace("arm: .claude/arms/no-pm.md\n", ""))
    subprocess.run([sys.executable, str(SCRIPT), str(team), "--manifest"], capture_output=True, env=env, check=True)
    job = json.loads((team / "manifest.json").read_text())["jobs"]["TASK 1"]
    check(job["arm"] is None and job["routed_playbook"] == "scoped-build", "no arm: arm None, routed = ran")

print("ok")
