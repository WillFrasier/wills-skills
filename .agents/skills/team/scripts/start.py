#!/usr/bin/env python3
"""Turn a chosen playbook into a team: resolve its Seats table, write the team folder, print the gate.

Usage:
  start.py --slug <slug> --task "<task in a few words>" --playbook <name> --q <n> --size S|M|L
           [--autonomy low|med|high] [--source <where the level came from>]
           [--signals <label>=<ids>|-] ...   one per seated row: U/D ids from the playbooks index, or -
           [--set <label>=yes|no] ...        for a row whose count cell is `if <condition>`
           [--count <label>=<n>|<a,b,c>] ... for a row whose count cell is a range, or to name `<x>` seats
           [--persona <label>=<name>] ...    for a row whose persona cell is a choice `a / b`
           [--add <label>=<persona>:<tier>]  a seat a type modifier adds (playbooks index, Type modifiers)
           [--arm <file>] [--root <repo>] [--dry]

Everything comes from the references: the playbook's Seats table (schema in playbooks/index.md,
Seats table schema), the Enabled and Simpler columns of playbooks/index.md, the Enabled, Fallback
and Agent type columns of personas/index.md, and tier.py for model and effort. This script holds
no persona, seat or phase names: a change to who is seated goes in a playbook or persona file.

It refuses, and writes nothing, while any seated row is unresolved. On success it writes
.team/<slug>/ (roster.md, log.md with the plan line, brief.md, backlog.md, seats/), adds .team/ to
.git/info/exclude, and prints the gate's Plan and Team lines for the lead to paste.
"""
import argparse
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
REF = SKILL / "references"
PB = REF / "playbooks"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import log  # noqa: E402
import tier  # noqa: E402

HEADER = ["seat", "persona", "tier", "s", "m", "l", "phase", "spawn", "owns"]
SIZES = ("S", "M", "L")
DASH = ("–", "-", "")


def table(text, first):
    """Rows of the first markdown table whose first header cell is `first`, as dicts keyed by lowercase header."""
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            if header:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            if cells[0] == first:
                header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(dict(zip(header, cells)))
    return header, rows


def seats_table(name):
    """The playbook's Seats table as row dicts. ValueError when it breaks the schema."""
    f = PB / f"{name}.md"
    if not f.exists():
        raise ValueError(f"no playbook {name!r}")
    sec = re.search(r"^## Seats\n(.*?)(?=^## )", f.read_text(), re.S | re.M)
    if not sec:
        raise ValueError(f"{name}: no ## Seats section")
    header, rows = table(sec.group(1), "Seat")
    if header != HEADER:
        raise ValueError(f"{name}: Seats header is {header}, want {HEADER}")
    if not rows:
        raise ValueError(f"{name}: Seats table is empty")
    tiers = [t[0] for t in tier.load()["tiers"]]
    known = set(persona_rows())
    for r in rows:
        r["seat"] = r["seat"].strip("`")
        if not re.fullmatch(r"[a-z][a-z0-9-]*(<[a-z]+>)?", r["seat"]):
            raise ValueError(f"{name}: seat label {r['seat']!r} is not a plain label")
        if r["tier"] not in tiers:
            raise ValueError(f"{name}: {r['seat']}: tier {r['tier']!r} is not one of {tiers}")
        for p in choices(r["persona"]):
            if p not in known:
                raise ValueError(f"{name}: {r['seat']}: persona {p!r} is not in personas/index.md")
        for s in SIZES:
            kind(r[s.lower()], f"{name}: {r['seat']}: {s}")
        r.update({s: r.pop(s.lower()) for s in SIZES})
    return rows


def kind(cell, where="cell"):
    """('n', int) | ('range', lo, hi) | ('if', condition). ValueError for anything else."""
    c = cell.strip()
    if c in DASH:
        return ("n", 0)
    if c.isdigit():
        return ("n", int(c))
    m = re.fullmatch(r"(\d+)\s*[–-]\s*(\d+)", c)
    if m and int(m.group(1)) < int(m.group(2)):
        return ("range", int(m.group(1)), int(m.group(2)))
    if c.startswith("if "):
        return ("if", c[3:])
    raise ValueError(f"{where}: count {cell!r} is not a number, –, a range a–b, or `if <condition>`")


def may_seat(cell):
    """True when a count cell can seat anyone at that size."""
    k = kind(cell)
    return k[0] != "n" or k[1] > 0


def choices(cell):
    return [p.strip() for p in cell.split("/") if p.strip()]


def persona_rows():
    _, rows = table((REF / "personas" / "index.md").read_text(), "Persona")
    return {r["file"].strip("`").removesuffix(".md"): r for r in rows}


def playbook_rows():
    _, rows = table((PB / "index.md").read_text(), "Playbook")
    return {r["playbook"]: r for r in rows}


def read_arm(path):
    out = {"playbooks": set(), "personas": set()}
    if path:
        for line in Path(path).read_text().splitlines():
            m = re.match(r"^\s*disable-(playbooks|personas):\s*(.*)$", line)
            if m:
                out[m.group(1)] |= {x.strip("` ") for x in re.split(r"[,\s]+", m.group(2)) if x.strip("` ")}
    return out


def route_playbook(name, q, arm):
    """The playbook that runs: follow Simpler past any that is off. Question 0 never routes."""
    rows, seen = playbook_rows(), []
    cur = name
    while q != 0 and (rows[cur]["enabled"] != "yes" or cur in arm["playbooks"]):
        seen.append(cur)
        cur = rows[cur]["simpler"]
        if cur in DASH or cur in seen:
            raise ValueError(f"{name}: every simpler playbook is off")
    return cur


def route_persona(name, arm):
    """(persona that runs, [chain]) following Fallback past any that is off."""
    rows, chain = persona_rows(), [name]
    cur = name
    while rows[cur]["enabled"] != "yes" or cur in arm["personas"]:
        nxt = rows[cur]["fallback"]
        if nxt.startswith(DASH[:2]) or nxt in chain:
            raise ValueError(f"{name}: no enabled fallback")
        cur = nxt
        chain.append(cur)
    return cur, chain


def kv(pairs, flag):
    out = {}
    for p in pairs or []:
        if "=" not in p:
            raise ValueError(f"{flag} {p!r}: want <label>=<value>")
        k, v = p.split("=", 1)
        out[k.strip().strip("`")] = v.strip()
    return out


def resolve(a):
    """The seats to run: [{label, row label, persona, chain, base, signals, agent, tier...}], plus the routed playbook."""
    arm = read_arm(a.arm)
    ran = route_playbook(a.playbook, a.q, arm)
    rows = seats_table(ran)
    sets, counts, picks, sigs = kv(a.set, "--set"), kv(a.count, "--count"), kv(a.persona, "--persona"), kv(a.signals, "--signals")
    for extra in a.add or []:
        label, _, rest = extra.partition("=")
        persona, _, base = rest.partition(":")
        rows.append({"seat": label, "persona": persona, "tier": base or "standard", a.size: "1",
                     "phase": "added", "spawn": "type modifier", "owns": "nothing"})
    errors, seats = [], []
    cfg = tier.load()
    personas = persona_rows()
    for r in rows:
        label, cell = r["seat"], r.get(a.size, "–")
        k = kind(cell, f"{label}: {a.size}")
        names = None
        if k[0] == "n":
            n = k[1]
        elif k[0] == "range":
            v = counts.get(label)
            if v is None:
                errors.append(f"{label}: {a.size} is {cell}; give --count {label}=<n>")
                continue
            names = v.split(",") if not v.isdigit() else None
            n = len(names) if names else int(v)
            if not k[1] <= n <= k[2]:
                errors.append(f"{label}: --count {n} is outside {cell}")
                continue
        else:
            v = sets.get(label)
            if v not in ("yes", "no"):
                errors.append(f"{label}: {a.size} is `{cell}`; give --set {label}=yes|no")
                continue
            n = 1 if v == "yes" else 0
        if n == 0:
            continue
        opts = choices(r["persona"])
        persona = opts[0] if len(opts) == 1 else picks.get(label)
        if persona not in opts:
            errors.append(f"{label}: persona is a choice ({r['persona']}); give --persona {label}=<one of them>")
            continue
        if "<" in label and not names:
            v = counts.get(label, "")
            names = v.split(",") if v and not v.isdigit() else [str(i) for i in range(1, n + 1)]
        labels = [re.sub(r"<[a-z]+>", x, label) for x in names] if "<" in label else [label] * 1
        if len(labels) == 1 and n > 1:
            labels = [label if i == 0 else f"{label}-{i + 1}" for i in range(n)]
        ran_as, chain = route_persona(persona, arm)
        for lab in labels:
            sig = sigs.get(lab, sigs.get(label))
            if sig is None:
                errors.append(f"{lab}: give --signals {lab}=<ids> or {lab}=- (playbooks index, Model and effort)")
                continue
            ids = [] if sig in DASH else [x for x in re.split(r"[,\s]+", sig) if x]
            try:
                t = tier.compute(r["tier"], ids, ran_as, cfg, seat=lab)
            except ValueError as e:
                errors.append(f"{lab}: {e}")
                continue
            agent = personas[ran_as].get("agent type", "`team-reader`").strip("`")
            if "writes" in r["spawn"] and agent == "team-reader":
                agent = "team-builder"
            seats.append({"label": lab, "persona": ran_as, "chain": chain, "base": r["tier"], "signals": t["signals"],
                          "model": t["model"], "effort": t["effort"], "tier": t["tier"], "agent": agent,
                          "phase": r["phase"], "spawn": r["spawn"], "owns": r["owns"]})
    return ran, seats, errors


def why(s):
    if not s["signals"]:
        return "playbook default"
    return f"{s['base']} {' '.join(('+' if i[0] == 'U' else '−') + i for i in s['signals'])} → {s['tier']}, {s['effort']}"


def write(a, ran, seats, root):
    team = root / ".team" / a.slug
    roster = team / "roster.md"
    if roster.exists() and not getattr(a, "next", False):
        raise ValueError(f"{roster} exists: for a later task on this team pass --next, or disband it first")
    if getattr(a, "next", False) and not (roster.exists() and re.search(r"^status: live\s*$", roster.read_text(), re.M)):
        raise ValueError(f"--next needs a live team at {team}: run without --next to assemble one")
    (team / "seats").mkdir(parents=True, exist_ok=True)
    if getattr(a, "next", False):
        lines = roster.read_text().rstrip("\n").split("\n")
        have = {l.split("|")[1].strip() for l in lines if l.startswith("|") and l.count("|") >= 13}
        table_rows = []
    else:
        head = [f"status: live", f"autonomy: {a.autonomy}"] + ([f"arm: {a.arm}"] if a.arm else [])
        lines = head + ["", "| label | persona | agent type | base | signals | model | effort | spec | agent id | worktree | status | jobs done |",
                        "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        have = set()
        table_rows = []
    for s in seats:
        if s["label"] in have:
            s["kept"] = True
            continue
        table_rows.append(f"| {s['label']} | {s['persona']} | {s['agent']} | {s['base']} | {' '.join(s['signals']) or '-'} | "
                          f"{s['model']} | {s['effort']} | seats/{s['label']}.md |  |  | idle | 0 |")
        spec = team / "seats" / f"{s['label']}.md"
        if not spec.exists():
            spec.write_text(f"# Seat {s['label']}\n\nYou are {s['persona']} on a standing team. Your name: {s['label']}.\n\n"
                            f"- persona: {REF / 'personas' / (s['persona'] + '.md')}\n"
                            f"- phase: {s['phase']}\n- spawn: {s['spawn']}\n- owns: {s['owns']}\n"
                            f"- conventions: {team / 'conventions.md'}\n\n"
                            f"Fill in the rest from protocol.md, Seat spec.\n")
    roster.write_text("\n".join(lines + table_rows) + "\n")
    for name, body in (("brief.md", f"# {a.task}\n\n## Decisions\n"), ("backlog.md", "# Backlog\n")):
        if not (team / name).exists():
            (team / name).write_text(body)
    routed = f" · routed {a.playbook}" if ran != a.playbook else ""
    logf = team / "log.md"
    n = 1 + (len(re.findall(r"\| plan \|", logf.read_text())) if logf.exists() else 0)
    log.append(team, "lead", "plan", f"TASK {n}", f"{a.task} · playbook {ran} · Q{a.q} · size {a.size}{routed}")
    exclude = root / ".git" / "info" / "exclude"
    if exclude.parent.exists():
        text = exclude.read_text() if exclude.exists() else ""
        if ".team/" not in text.split():
            exclude.write_text(text + ("" if text.endswith("\n") or not text else "\n") + ".team/\n")
    return team


def gate(a, ran, seats):
    routed = f" (matched {a.playbook}, which is off)" if ran != a.playbook else ""
    out = [f"**Plan**: `{ran}.md`{routed}, question {a.q}, size {a.size}, autonomy: {a.autonomy} ({a.source})", "",
           "| Seat | Persona → agent type | Model | Effort | Phase | Why this tier |", "|---|---|---|---|---|---|"]
    for s in seats:
        fell = f" ({' → '.join(s['chain'])})" if len(s["chain"]) > 1 else ""
        kept = " (already seated: roster row kept)" if s.get("kept") else ""
        out.append(f"| `{s['label']}`{kept} | {s['persona']}{fell} → `{s['agent']}` | {s['model']} | {s['effort']} | {s['phase']} | {why(s)} |")
    return "\n".join(out)


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--slug", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--playbook", required=True)
    p.add_argument("--q", type=int, required=True)
    p.add_argument("--size", choices=SIZES, required=True)
    p.add_argument("--autonomy", default="med")
    p.add_argument("--source", default="config")
    for flag in ("signals", "set", "count", "persona", "add"):
        p.add_argument(f"--{flag}", action="append")
    p.add_argument("--arm")
    p.add_argument("--root", default=".")
    p.add_argument("--dry", action="store_true")
    p.add_argument("--next", action="store_true", help="a later task on the live team: add missing seats, keep existing rows")
    a = p.parse_args(argv)
    try:
        ran, seats, errors = resolve(a)
    except ValueError as e:
        sys.exit(f"start.py: {e}")
    if errors:
        sys.exit("start.py: unresolved, nothing written:\n  " + "\n  ".join(errors))
    if not a.dry:
        try:
            team = write(a, ran, seats, Path(a.root).resolve())
        except ValueError as e:
            sys.exit(f"start.py: {e}")
        print(f"team folder: {team}")
    print(gate(a, ran, seats))


if __name__ == "__main__":
    main(sys.argv[1:])
