#!/usr/bin/env python3
"""Work out a seat's tier, model and effort from its base tier and the signals that apply.

Usage: tier.py <base tier> [signal ids...] [--persona <name>] [--seat <label>] [--json]

  tier.py standard D3 --persona developer      ->  light haiku low
  tier.py standard U3 U5 --persona pm          ->  deep sonnet xhigh
  tier.py deep D2 --persona code-reviewer      ->  standard sonnet medium (floor)
  tier.py deep D1 D2 --persona ux-designer --seat critic  ->  standard sonnet medium (floor)

Everything comes from the "Model and effort" section of references/playbooks/index.md:
the tier table (tier, model, effort, lowest first), the numbered signals (U<n> up,
D<n> down) and the floors line. Edit that section to retune; this script holds no values.

Rule: net = number of U signals minus number of D signals. The seat moves that many tiers
from its base. Past the top tier it keeps the top model and raises effort one step per
extra signal, to xhigh at most. It never goes below the floor for its persona or its seat
label, or below the lowest tier. A signal id counts once however often it is given.
"""
import json
import re
import sys
from pathlib import Path

INDEX = Path(__file__).resolve().parent.parent / "references" / "playbooks" / "index.md"
EFFORTS = ["low", "medium", "high", "xhigh"]


def section(text=None):
    text = text if text is not None else INDEX.read_text()
    m = re.search(r"^## Model and effort\n(.*?)(?=^## )", text, re.S | re.M)
    return m.group(1) if m else ""


def load(text=None):
    """{"tiers": [(name, model, effort), ...] lowest first, "signals": {id: text}, "floors": {persona: tier}}"""
    sec = section(text)
    tiers = []
    for row in re.finditer(r"^\|\s*\*\*(\w+)\*\*\s*\|\s*`([\w.-]+)`\s*\|\s*`(\w+)`\s*\|", sec, re.M):
        tiers.append(row.groups())
    tiers.reverse()  # the table lists deep first
    signals = {m.group(1): m.group(2).strip() for m in re.finditer(r"^- \*\*([UD]\d+)\*\*[.:]?\s*(.*)$", sec, re.M)}
    floors = {}
    fl = re.search(r"^\*\*Floors\.\*\*(.*)$", sec, re.M)
    if fl:
        for tier, people in re.findall(r"`(\w+)` for ([^.;]+)", fl.group(1)):
            for p in re.split(r",\s*|\s+and\s+", people):
                if p.strip():
                    floors[p.strip()] = tier
    return {"tiers": tiers, "signals": signals, "floors": floors}


def key(name):
    """'Security (critic)' -> 'security': floors match on the leading name, case ignored."""
    m = re.match(r"\s*([a-z][a-z-]*)", (name or "").lower())
    return m.group(1) if m else ""


def compute(base, signal_ids, persona=None, cfg=None, seat=None):
    cfg = cfg or load()
    signal_ids = sorted(set(signal_ids))
    names = [t[0] for t in cfg["tiers"]]
    if base not in names:
        raise ValueError(f"unknown tier {base!r}; tiers are {', '.join(names)}")
    bad = [s for s in signal_ids if s not in cfg["signals"]]
    if bad:
        raise ValueError(f"unknown signal {', '.join(bad)}; signals are {', '.join(sorted(cfg['signals']))}")
    ups = sum(s.startswith("U") for s in signal_ids)
    downs = sum(s.startswith("D") for s in signal_ids)
    floors = [cfg["floors"][k] for k in (key(persona), key(seat)) if k in cfg["floors"]]
    floor = max(floors, key=names.index) if floors else names[0]
    target = names.index(base) + ups - downs
    target = max(target, names.index(floor), 0)
    extra = max(0, target - (len(names) - 1))
    tier, model, effort = cfg["tiers"][min(target, len(names) - 1)]
    if extra:
        effort = EFFORTS[min(EFFORTS.index(effort) + extra, len(EFFORTS) - 1)]
    return {"base": base, "signals": signal_ids, "persona": persona, "seat": seat, "floor": floor,
            "tier": tier, "model": model, "effort": effort}


def main(argv):
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    opts = {}
    for flag in ("--persona", "--seat"):
        if flag in argv:
            i = argv.index(flag)
            opts[flag] = argv[i + 1] if i + 1 < len(argv) else None
            argv = argv[:i] + argv[i + 2:]
    if not argv:
        sys.exit(__doc__)
    try:
        r = compute(argv[0], [a for a in argv[1:] if a not in ("-", "")], opts.get("--persona"), seat=opts.get("--seat"))
    except ValueError as e:
        sys.exit(str(e))
    print(json.dumps(r) if as_json else f"{r['tier']} {r['model']} {r['effort']}")


if __name__ == "__main__":
    main(sys.argv[1:])
