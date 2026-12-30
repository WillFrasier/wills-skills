#!/usr/bin/env python3
"""Guardrails for the skill's own design rule: who works, in which phase, and how they check their work
lives in the playbooks and personas, never in SKILL.md core, the scripts, the agents or the protocol.

Each check names what broke, so a later edit that drifts from the pattern fails here, not in a paid run.

Run: python3 tests/test_guardrails.py
"""
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
REF = SKILL / "references"
PB = REF / "playbooks"
sys.path.insert(0, str(SKILL / "scripts"))

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def personas():
    return sorted(p.stem for p in (REF / "personas").glob("*.md") if p.stem != "index")


def playbooks():
    return sorted(p.stem for p in PB.glob("*.md") if p.stem not in ("index", "patterns"))


# 1. Core allowlist: core files name no persona, phase or playbook as a role rule.
# Words that, in core, mean core is allocating seats or phases. Persona names come from the personas folder.
ROLE_WORDS = [p.replace("-", "[ -]") for p in personas()] + [
    "pm", "scout", "critic", "reviewer", "judge", "Define", "Sign-off", "Signed off", "Solo", "release risk"]
CORE = [SKILL / "SKILL.md", REF / "protocol.md", *sorted((SKILL / "agents").glob("*.md")),
        *[SKILL / "scripts" / f for f in ("start.py", "guard.py", "route.py", "log.py")]]
# (file name, substring of the line) pairs that may name a role word, each for a stated reason.
ALLOW = [
    ("SKILL.md", "name: team"),                      # frontmatter
    ("SKILL.md", "description:"),                     # the trigger surface lists the playbook names
    ("SKILL.md", "| `dev-api` |"),                    # gate example rows, illustrative only
    ("SKILL.md", "| `security` |"),
    ("team-end-user.md", ""),                         # the agent type itself is the end-user seat's
    ("protocol.md", "(the developer asks"),           # consult example
    ("start.py", "personas/index.md"),                # reads the index, holds no roles
]


def allowed(f, line):
    return any(f.name == name and sub in line for name, sub in ALLOW)


for f in CORE:
    if f.exists() and re.search(r"consult is required|Consult first when", f.read_text()):
        fails.append(f"core-allowlist: {f.relative_to(SKILL)} makes a consult mandatory: risk seats belong to the playbook")
    if not f.exists():
        check(f.name not in ("start.py", "guard.py"), f"core file missing: {f.name}")
        if f.name in ("start.py", "guard.py"):
            fails.append(f"core-allowlist: scripts/{f.name} does not exist yet")
        continue
    for n, line in enumerate(f.read_text().splitlines(), 1):
        if allowed(f, line):
            continue
        for w in ROLE_WORDS:
            if re.search(rf"(?<![\w/.-]){w}(?![\w-])", line, re.I if w[0].islower() else 0):
                fails.append(f"core-allowlist: {f.relative_to(SKILL)}:{n} names `{w}`: move the rule to a playbook or persona")
                break

# 2. Every playbook's Seats table parses under the strict schema.
try:
    import start  # noqa: E402
    for name in playbooks():
        try:
            rows = start.seats_table(name)
            check(rows, f"schema: {name}.md has no Seats rows")
        except ValueError as e:
            fails.append(f"schema: {name}.md: {e}")
except ImportError:
    fails.append("schema: scripts/start.py does not exist yet")
    start = None

# 3. Conventions first, conformance before hand-off, at every size the playbook runs.
if start:
    for name in playbooks():
        try:
            rows = start.seats_table(name)
        except ValueError:
            continue
        for size in "SML":
            seated = [r for r in rows if start.may_seat(r[size])]
            if not seated:
                continue
            conv = [r for r in seated if "conventions" in r["phase"]]
            conf = [r for r in seated if "conformance" in r["phase"]]
            check(conv, f"conventions: {name}.md seats no conventions row at size {size}")
            check(conf, f"conformance: {name}.md seats no conformance row at size {size}")
            for r in conf:
                check("fresh" in r["spawn"] or "never" in r["spawn"],
                      f"conformance: {name}.md `{r['seat']}` must spawn fresh (not the author)")
for name in playbooks():
    text = (PB / f"{name}.md").read_text()
    check("Conventions" in text and "patterns.md" in text, f"conventions: {name}.md does not name the Conventions pattern")
    check(re.search(r"^\*\*Domains\*\*:", text, re.M), f"scenario: {name}.md has no **Domains**: line")

# 4. Builder briefs carry conventions.md.
proto = (REF / "protocol.md").read_text()
task_msg = proto.split("## Task message", 1)[-1].split("## ", 1)[0]
check("conventions.md" in task_msg, "brief-carries: protocol.md's task message does not carry conventions.md")
pat = (PB / "patterns.md").read_text()
check("## Conventions" in pat, "conventions: patterns.md has no Conventions pattern")
check("## Conformance" in pat, "conformance: patterns.md has no Conformance pattern")

# 5. No lead as judge, reviewer or worker: the lead routes, a seat judges.
pe = (REF / "personas" / "index.md").read_text()
for line in pe.splitlines():
    cells = [c.strip() for c in line.strip("|").split("|")]
    if len(cells) == 6 and cells[1].startswith("`"):
        check(cells[5] != "lead", f"no-lead-judge: persona {cells[0]} falls back to the lead")
LEAD_WORK = re.compile(r"the lead (does the review|investigates|researches|writes both|verifies the top|proves the recipe|handles the skipped)|\(the lead\)", re.I)
for name in playbooks():
    for n, line in enumerate((PB / f"{name}.md").read_text().splitlines(), 1):
        check(not LEAD_WORK.search(line), f"no-lead-judge: {name}.md:{n} gives seat work to the lead")
check(not re.search(r"fix it yourself|small review fixes", (SKILL / "SKILL.md").read_text()),
      "no-lead-judge: SKILL.md lets the lead fix findings itself")

# 6. Every persona states what it conforms to.
for p in personas():
    t = (REF / "personas" / f"{p}.md").read_text()
    check(re.search(r"^- \*\*Conformance\*\*:", t, re.M), f"persona: {p}.md has no Conformance field")

# 7. No rule stated twice: a sentence of 12+ words in two files drifts when one copy is edited.
sent = {}
files = [SKILL / "SKILL.md", REF / "protocol.md", *PB.glob("*.md"), *(REF / "personas").glob("*.md")]
for f in files:
    for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", f.read_text())):
        s = s.strip()
        if len(s.split()) >= 12 and not s.startswith("|"):
            sent.setdefault(s, set()).add(f.name)
for s, where in sent.items():
    check(len(where) == 1, f"no-dup-rule: same sentence in {sorted(where)}: {s[:70]}…")

# Report coverage gaps (domains no build-capable playbook serves) without failing: they need new playbooks.
dom = set()
for name in playbooks():
    m = re.search(r"^\*\*Domains\*\*:(.*)$", (PB / f"{name}.md").read_text(), re.M)
    if m:
        dom |= {d.strip() for d in m.group(1).split(",")}
gaps = {"code", "research", "ops", "copy", "marketing", "image"} - dom
if gaps:
    print(f"note: no playbook serves domains: {', '.join(sorted(gaps))}")

if fails:
    print("\n".join(f"FAIL {m}" for m in fails))
    sys.exit(f"{len(fails)} guardrail failures")
print("ok")
