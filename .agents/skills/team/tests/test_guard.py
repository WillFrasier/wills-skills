#!/usr/bin/env python3
"""guard.py blocks a team seat spawn that start.py did not set up, and lets everything else through.

Run: python3 tests/test_guard.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
GUARD = SKILL / "scripts" / "guard.py"
START = SKILL / "scripts" / "start.py"
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def hook(cwd, agent, prompt="Your name: dev."):
    p = {"tool_name": "Agent", "cwd": str(cwd), "tool_input": {"subagent_type": agent, "prompt": prompt}}
    return subprocess.run([sys.executable, str(GUARD)], input=json.dumps(p), capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / ".git" / "info").mkdir(parents=True)
    check(hook(root, "general-purpose").returncode == 0, "non-team agents pass")
    r = hook(root, "team-builder")
    check(r.returncode == 2 and "start.py" in r.stderr, f"no team: blocked: {r.stderr}")
    subprocess.run([sys.executable, str(START), "--slug", "t", "--task", "x", "--playbook", "solo", "--q", "8", "--size", "S",
                    "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-", "--root", str(root)],
                   capture_output=True, check=True)
    spec = (root / ".team/t/seats/dev.md").read_text()
    check(hook(root, "team-builder", spec).returncode == 0, "spawn from start.py's spec passes")
    r = hook(root, "team-reader", "Your name: ghost.")
    check(r.returncode == 2 and "roster" in r.stderr, f"unknown seat blocked: {r.stderr}")
    r = hook(root, "team-reader", "review this diff")
    check(r.returncode == 2, "a prompt naming no seat is blocked")
    (root / ".team/t/log.md").write_text("time | seat | event | job | note\n")
    check(hook(root, "team-builder", spec).returncode == 2, "no plan line: blocked")
    bad = subprocess.run([sys.executable, str(GUARD)], input="not json", capture_output=True, text=True)
    check(bad.returncode == 0, "a malformed payload never blocks")

# A second task on the live team, under another playbook: --next adds its seats and the guard lets them through.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / ".git" / "info").mkdir(parents=True)
    base = [sys.executable, str(START), "--slug", "t", "--root", str(root)]
    subprocess.run(base + ["--task", "one", "--playbook", "solo", "--q", "8", "--size", "S",
                           "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-"], capture_output=True, check=True)
    again = subprocess.run(base + ["--task", "two", "--playbook", "solo", "--q", "8", "--size", "S",
                                   "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-"], capture_output=True, text=True)
    check(again.returncode != 0 and "--next" in again.stderr, f"a second start without --next is refused: {again.stderr}")
    rows_before = (root / ".team/t/roster.md").read_text()
    two = subprocess.run(base + ["--next", "--task", "two", "--playbook", "builder-critic", "--q", "5", "--size", "S",
                                 "--persona", "critic=security",
                                 "--signals", "scout=-", "--signals", "dev=-", "--signals", "critic=-", "--signals", "reviewer=-"], capture_output=True, text=True)
    check(two.returncode == 0, f"--next on a live team works: {two.stderr}")
    roster = (root / ".team/t/roster.md").read_text()
    check(all(l in roster for l in rows_before.splitlines()), "--next keeps every existing roster line")
    check(roster.count("| scout |") == 1, "a seat already rostered is not duplicated")
    logt = (root / ".team/t/log.md").read_text()
    check("| TASK 2 |" in logt and "playbook builder-critic" in logt, "--next writes the TASK 2 plan line")
    new = [p.stem for p in (root / ".team/t/seats").glob("*.md")]
    for label in new:
        spec = (root / f".team/t/seats/{label}.md").read_text()
        check(hook(root, "team-reader", spec).returncode == 0, f"seat {label} from either task passes the guard")
    check("critic" in new and roster.count("| dev |") == 1, f"builder-critic's critic added, dev kept once: {new}")

# Forced seats (--seats arms) skip start.py: a hand-written roster, a log.py plan line and a protocol.md spec pass.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / ".git").mkdir()
    team = root / ".team/f"
    team.mkdir(parents=True)
    (team / "roster.md").write_text("status: live\nautonomy: med\nforced: seats.md\n\n"
        "| label | persona | agent type | base | signals | model | effort | spec | agent id | worktree | status | jobs done |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|\n"
        "| dev-a | developer | team-builder | forced | - | haiku | low | seats/dev-a.md |  |  | idle | 0 |\n")
    subprocess.run([sys.executable, str(SKILL / "scripts/log.py"), str(team), "lead", "plan", "TASK 1", "x · forced"], check=True, capture_output=True)
    template = next(l for l in (SKILL / "references/protocol.md").read_text().splitlines() if "Your name:" in l)
    spec = template.replace("<persona>", "developer").replace("<seat label>", "dev-a")
    check(hook(root, "team-builder", spec).returncode == 0, f"forced-seat spec from the protocol template passes: {spec}")

# The frontmatter command never blocks when guard.py is missing.
cmd = next(l.split("command: ", 1)[1].strip().strip("'") for l in (SKILL / "SKILL.md").read_text().splitlines() if "guard.py" in l and "command:" in l)
miss = subprocess.run(["bash", "-c", cmd], input="{}", capture_output=True, text=True, env={"CLAUDE_SKILL_DIR": "/nonexistent", "PATH": "/usr/bin:/bin"})
check(miss.returncode == 0, f"a missing guard.py exits 0, not 2: {miss.returncode}")
real = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, env={"CLAUDE_SKILL_DIR": str(SKILL), "PATH": "/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin"},
                      input=json.dumps({"tool_name": "Agent", "cwd": "/", "tool_input": {"subagent_type": "team-builder", "prompt": "x"}}))
check(real.returncode == 2, f"the frontmatter command passes guard's block through: {real.returncode}")

if fails:
    sys.exit("FAIL:\n" + "\n".join(fails))
print("ok")
