#!/usr/bin/env python3
"""Checks for scripts/tier.py: the seat tier, model and effort the lead must use.

Run: python3 tests/test_tier.py
"""
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import tier  # noqa: E402


def check(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")


cfg = tier.load()
# The live index parses fully: the script holds no values of its own.
check([t[0] for t in cfg["tiers"]] == ["light", "standard", "deep"], f"tiers lowest first: {cfg['tiers']}")
check(sorted(cfg["signals"]) == ["D1", "D2", "D3", "D4", "U1", "U2", "U3", "U4", "U5"], f"signals: {sorted(cfg['signals'])}")
check(all(cfg["signals"].values()), "every signal has text")
check(cfg["floors"] == {"code-reviewer": "standard", "security": "standard", "release-engineer": "standard",
                        "critic": "standard"}, f"floors: {cfg['floors']}")
personas = {p.stem for p in (SKILL / "references" / "personas").glob("*.md")}
labels = set(re.findall(r"^\| `([a-z-]+)` \|", "".join(p.read_text() for p in (SKILL / "references" / "playbooks").glob("*.md")), re.M))
check(set(cfg["floors"]) <= personas | labels, f"every floor names a real persona or seat label: {set(cfg['floors']) - personas - labels}")
names = {t[0] for t in cfg["tiers"]}
check(all(t in names for t in cfg["floors"].values()), "every floor is a real tier")

# Every Tier cell in every playbook Seats table is a known tier, so tier.py can take it as the base.
for pb in sorted((SKILL / "references" / "playbooks").glob("*.md")):
    header = None
    for line in pb.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else None
        if not cells:
            header = None
            continue
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if "tier" not in header or set("".join(cells)) <= set("-: "):
            continue
        cell = cells[header.index("tier")].strip("`* ")
        check(cell in names or cell.startswith("("), f"{pb.name}: seat {cells[0]} has tier {cell!r}")


def c(base, sigs, persona=None, seat=None):
    r = tier.compute(base, sigs, persona, cfg, seat)
    return r["tier"], r["model"], r["effort"]


check(c("standard", []) == ("standard", "sonnet", "medium"), "no signals: playbook default")
check(c("standard", ["D3"], "developer") == ("light", "haiku", "low"), "one down signal: one tier down")
check(c("standard", ["U1", "D2"]) == ("standard", "sonnet", "medium"), "an up and a down cancel")
check(c("light", ["U2"]) == ("standard", "sonnet", "medium"), "one up from light")
check(c("deep", ["U3"]) == ("deep", "sonnet", "xhigh"), "past the top: effort high -> xhigh")
check(c("light", ["U1", "U2", "U3", "U4", "U5"]) == ("deep", "sonnet", "xhigh"), "effort caps at xhigh")
check(c("light", ["D1", "D2"]) == ("light", "haiku", "low"), "never below the lowest tier")
check(c("deep", ["D1", "D2", "D4"], "code-reviewer") == ("standard", "sonnet", "medium"), "floor holds for code-reviewer")
check(c("deep", ["D1", "D2", "D4"], "developer") == ("light", "haiku", "low"), "no floor for developer")
check(c("deep", ["D1", "D2", "D4"], "ux-designer", "critic") == ("standard", "sonnet", "medium"), "critic seat floor, any persona")
check(c("deep", ["D1", "D2", "D4"], "Security (critic)") == ("standard", "sonnet", "medium"), "floor matches the leading persona name")
check(c("standard", ["D3", "D3"]) == ("light", "haiku", "low"), "a repeated signal counts once")
for bad in (("huge", []), ("standard", ["U9"])):
    try:
        tier.compute(*bad, cfg=cfg)
        check(False, f"{bad} should be refused")
    except ValueError:
        pass

# The table is the only source: retuning it changes the answer with no code change.
retuned = tier.INDEX.read_text().replace("| **light** | `haiku` | `low` |", "| **light** | `haiku` | `medium` |")
check(retuned != tier.INDEX.read_text(), "light row found in index.md")
check(tier.compute("light", [], cfg=tier.load(retuned))["effort"] == "medium", "values come from index.md")

# CLI
out = subprocess.run([sys.executable, str(SKILL / "scripts" / "tier.py"), "standard", "D3", "--persona", "developer"],
                     capture_output=True, text=True, check=True).stdout.strip()
check(out == "light haiku low", f"CLI prints tier model effort: {out!r}")
r = subprocess.run([sys.executable, str(SKILL / "scripts" / "tier.py"), "standard", "X1"], capture_output=True, text=True)
check(r.returncode != 0 and "unknown signal" in r.stderr, "CLI refuses an unknown signal")
print("ok")
