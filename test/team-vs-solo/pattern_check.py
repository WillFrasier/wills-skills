#!/usr/bin/env python3
"""Pass/fail check that a plain /team run on an underspecified ask ran the scoped-build pattern.

Usage: pattern_check.py <runs/<run-dir>>

Reads only the run log (team folder, manifest, meta, transcripts). Checks, for TASK 1:
  P1 routing:  the plan line names playbook scoped-build, Q6, size M or L
  P2 define:   expectations/task-1.md has >=1 A row and 1-10 E rows, each decided build/ask/skip
  P3 order:    a pm agent spawned before the first dev agent
  P4 fresh:    a second, distinct pm agent spawned after the first dev agent (Sign-off)
  P5 checked:  every build row's check cell starts met: or unmet:
  P6 report:   the final reply has a "Signed off" line
  P7 hands-off: the lead made no Edit/Write outside .team/
  P8 models:   the lead ran start.py (or tier.py), every manifest seat has a base tier, tier_ok true, and spawned on its roster model
"""
import glob, json, os, re, sys

run = sys.argv[1]
team = next(iter(glob.glob(f"{run}/team/*/")), None)
meta = json.load(open(f"{run}/meta.json"))
res = {}

log = open(f"{team}log.md").read() if team else ""
plan = next((l for l in log.splitlines() if "| plan |" in l and "TASK 1" in l), "")
res["P1 routing"] = (bool(re.search(r"playbook\s+scoped-build", plan) and re.search(r"\bQ6\b", plan)
                          and re.search(r"size\s+[ML]\b", plan)), plan.split("|")[-1].strip())

rows = []
exp = f"{team}expectations/task-1.md" if team else ""
if exp and os.path.exists(exp):
    for line in open(exp):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 4 and re.fullmatch(r"[AE]\d+", c[0]):
            rows.append(c + [""] * (5 - len(c)))
a = [r for r in rows if r[0][0] == "A"]
e = [r for r in rows if r[0][0] == "E"]
decided = all(re.match(r"(build|ask|skip)", r[3].lower()) for r in rows)
res["P2 define"] = (bool(a) and 1 <= len(e) <= 10 and decided, f"{len(a)} A, {len(e)} E rows, decided={decided}")


def spawns():
    """(first timestamp, label or description, agent type) for every subagent transcript."""
    out = []
    for f in glob.glob(f"{run}/transcripts/agent-*.jsonl"):
        m = {}
        mp = f[:-6] + ".meta.json"
        if os.path.exists(mp):
            m = json.load(open(mp))
        first, text = None, ""
        for l in open(f):
            ev = json.loads(l)
            first = first or ev.get("timestamp")
            if ev.get("type") == "user" and not text:
                c = (ev.get("message") or {}).get("content")
                text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c or [] if isinstance(b, dict))
        lab = re.search(r"Your name: `?([\w-]+)|seats/([\w-]+)\.md|seat `([\w-]+)`|You are the ([\w-]+)", text)
        name = next((g for g in lab.groups() if g), "") if lab else ""
        out.append((first or "", name.rstrip(".") or (m.get("description") or ""), m.get("agentType")))
    return sorted(out)


sp = spawns()
pm = [s for s in sp if re.match(r"pm\b|pm-", s[1]) or "pm" == s[1]]
dev = [s for s in sp if s[1].startswith("dev")]
first_dev = dev[0][0] if dev else None
res["P3 order"] = (bool(pm and first_dev and pm[0][0] < first_dev), f"pm at {pm[0][0] if pm else '-'}, dev at {first_dev or '-'}")
res["P4 fresh"] = (bool(first_dev and len([p for p in pm if p[0] > first_dev]) >= 1 and len(pm) >= 2),
                   f"{len(pm)} pm spawns: {[p[0][11:19] for p in pm]}")

build = [r for r in rows if r[3].lower().startswith("build")]
checked = all(re.match(r"(met|unmet)\b", r[4].lower()) for r in build)
res["P5 checked"] = (bool(build) and checked, f"{sum(r[4].lower().startswith('met') for r in build)}/{len(build)} met")

said = meta["rounds"][-1]["agent_said"] if meta.get("rounds") else ""
res["P6 report"] = (bool(re.search(r"signed off", said, re.I)), next((l for l in said.splitlines() if re.search("signed off", l, re.I)), "")[:120])

edits = []
for f in glob.glob(f"{run}/transcripts/lead-*.jsonl"):
    for l in open(f):
        ev = json.loads(l)
        if ev.get("type") != "assistant":
            continue
        for b in ev["message"].get("content", []):
            if b.get("type") == "tool_use" and b["name"] in ("Edit", "Write") and "/.team/" not in b["input"].get("file_path", ""):
                edits.append(b["input"].get("file_path"))
res["P7 hands-off"] = (not edits, ", ".join(edits[:5]) or "no lead edits outside .team/")

ran_tier = False
for f in glob.glob(f"{run}/transcripts/lead-*.jsonl"):
    for l in open(f):
        ev = json.loads(l)
        for b in (ev.get("message", {}).get("content", []) if ev.get("type") == "assistant" else []):
            if b.get("type") == "tool_use" and b["name"] == "Bash" and re.search(r"\b(tier|start)\.py", b["input"].get("command", "")):
                ran_tier = True
man = json.load(open(f"{team}manifest.json")) if team and os.path.exists(f"{team}manifest.json") else {}
seats = man.get("jobs", {}).get("TASK 1", {}).get("seats", [])
bad = [s["label"] for s in seats if not s.get("base") or s.get("tier_ok") is not True
       or (s.get("actual") and (s["actual"].get("model") or "") != s["model"])]
res["P8 models"] = (ran_tier and bool(seats) and not bad,
                    f"tier.py ran={ran_tier}; " + ", ".join(f"{s['label']}:{s.get('base')}{'+' + ' '.join(s.get('signals') or []) if s.get('signals') else ''}->{s.get('tier')}" for s in seats)
                    + (f"; bad: {bad}" if bad else ""))

for k, (ok, why) in res.items():
    print(f"{'PASS' if ok else 'FAIL'}  {k:13} {why}")
print("spawns:", [(s[0][11:19], s[1], s[2]) for s in sp])
r = meta["rounds"][-1] if meta.get("rounds") else {}
print(f"cost ${r.get('cost_cum', 0):.2f} · {r.get('wall_s', 0):.0f}s · S5 {r.get('checks', {}).get('S5')}")
sys.exit(0 if all(ok for ok, _ in res.values()) else 1)
