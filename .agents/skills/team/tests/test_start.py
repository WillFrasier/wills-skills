#!/usr/bin/env python3
"""start.py resolves a playbook's Seats table into a team, refuses while anything is open, and writes the team folder.

Run: python3 tests/test_start.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
START = SKILL / "scripts" / "start.py"
sys.path.insert(0, str(SKILL / "scripts"))
import start  # noqa: E402

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def run(*args, root=None):
    cmd = [sys.executable, str(START), "--slug", "t", "--task", "a task", *args]
    if root:
        cmd += ["--root", str(root)]
    else:
        cmd += ["--dry"]
    return subprocess.run(cmd, capture_output=True, text=True)


def labels(rows):
    return [r for r in rows]


# Count cells
check(start.kind("–") == ("n", 0) and start.kind("2") == ("n", 2), "plain counts")
check(start.kind("2–3") == ("range", 2, 3), "en-dash range")
check(start.kind("if UI is involved")[0] == "if", "conditional count")
for bad in ("two", "3-2", "lead", "0–1 maybe"):
    try:
        start.kind(bad)
        check(False, f"{bad!r} should break the schema")
    except ValueError:
        pass
check(not start.may_seat("–") and start.may_seat("0–1") and start.may_seat("if x"), "may_seat")

# Every playbook parses
for p in sorted(x.stem for x in (SKILL / "references/playbooks").glob("*.md")):
    if p in ("index", "patterns"):
        continue
    try:
        start.seats_table(p)
    except ValueError as e:
        check(False, str(e))

# Refuses until every seated row is resolved, and names what is missing
r = run("--playbook", "feature-squad", "--q", "5", "--size", "L")
check(r.returncode != 0 and "--count dev-<stream>" in r.stderr and "--set pm=" not in r.stderr, f"feature-squad L asks for counts: {r.stderr}")
check("--set ux=" in r.stderr, "conditional rows need --set")
check("--signals" in r.stderr, "every seat needs signals")

# Fully resolved: names, choices, fallbacks
r = run("--playbook", "builder-critic", "--q", "7", "--size", "M",
        "--persona", "critic=security", "--set", "qa=no", "--set", "pm=no", "--set", "end-user=no",
        "--signals", "scout=-", "--signals", "dev=-", "--signals", "critic=U2", "--signals", "reviewer=-")
check(r.returncode == 0, f"builder-critic M resolves: {r.stderr}")
check("`critic` | security" in r.stdout and "`qa`" not in r.stdout, f"choice and --set no: {r.stdout}")
r = run("--playbook", "builder-critic", "--q", "7", "--size", "M", "--persona", "critic=pm",
        "--set", "qa=no", "--set", "pm=no", "--set", "end-user=no", "--signals", "scout=-", "--signals", "dev=-", "--signals", "critic=-", "--signals", "reviewer=-")
check(r.returncode != 0 and "choice" in r.stderr, "a persona outside the choice is refused")

# Work people use on screen can't skip the try-out by accident
solo = ["--playbook", "solo", "--q", "8", "--size", "M", "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-"]
r = run(*solo)
check(r.returncode != 0 and "--set end-user=" in r.stderr, f"solo M asks about the end user: {r.stderr}")
r = run(*solo, "--set", "end-user=yes", "--signals", "end-user=-")
check(r.returncode == 0 and "`end-user` | end-user" in r.stdout, f"solo M seats the end user: {r.stderr}{r.stdout}")

r = run("--playbook", "feature-squad", "--q", "5", "--size", "M", "--set", "pm=yes", "--set", "ux=no", "--set", "end-user=no",
        "--count", "dev-<stream>=api,ui", "--signals", "scout=-", "--signals", "pm=-", "--signals", "architect=-",
        "--signals", "dev-<stream>=-", "--signals", "qa=-", "--signals", "reviewer=-")
check(r.returncode == 0 and "`dev-api`" in r.stdout and "`dev-ui`" in r.stdout, f"named streams: {r.stderr}{r.stdout}")

# Arm: a disabled persona falls back down the index, never to the lead; a disabled playbook routes simpler
with tempfile.TemporaryDirectory() as d:
    arm = Path(d) / "arm.md"
    arm.write_text("disable-personas: code-reviewer\ndisable-playbooks: scoped-build\n")
    r = run("--playbook", "solo", "--q", "8", "--size", "S", "--arm", str(arm),
            "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-")
    check(r.returncode == 0 and "code-reviewer → developer" in r.stdout, f"fallback shown: {r.stdout}{r.stderr}")
    check("lead" not in r.stdout.split("**Plan**")[1].split("|", 1)[1].replace("Seat |", ""), "no seat falls back to the lead")
    r = run("--playbook", "scoped-build", "--q", "6", "--size", "S", "--arm", str(arm),
            "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-")
    check(r.returncode == 0 and "matched scoped-build" in r.stdout, f"routed to simpler: {r.stdout}{r.stderr}")

    # Writes the folder
    root = Path(d) / "repo"
    (root / ".git" / "info").mkdir(parents=True)
    r = run("--playbook", "solo", "--q", "8", "--size", "S", "--signals", "scout=-", "--signals", "dev=D3",
            "--signals", "reviewer=-", root=root)
    team = root / ".team" / "t"
    check(r.returncode == 0, f"write: {r.stderr}")
    roster = (team / "roster.md").read_text() if (team / "roster.md").exists() else ""
    check("status: live" in roster, "roster is live")
    rows = [l for l in roster.splitlines() if l.startswith("| ") and not l.startswith("| label")]
    check(len(rows) == 3 and all(l.count("|") == 13 for l in rows), f"12 cells per roster row: {rows}")
    check("· playbook solo · Q8 · size S" in (team / "log.md").read_text(), "plan line logged")
    check((team / "seats" / "dev.md").exists() and (team / "brief.md").exists() and (team / "backlog.md").exists(), "folder files")
    check(".team/" in (root / ".git/info/exclude").read_text(), ".team/ excluded")
    r = run("--playbook", "solo", "--q", "8", "--size", "S", "--signals", "scout=-", "--signals", "dev=-",
            "--signals", "reviewer=-", root=root)
    check(r.returncode != 0 and "exists" in r.stderr, "refuses to overwrite a live team")

if fails:
    sys.exit("FAIL:\n" + "\n".join(fails))
print("ok")
