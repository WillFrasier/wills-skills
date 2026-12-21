#!/usr/bin/env python3
"""Headroom report (rule pre-registered in results/suite.md): per held task, the share of scored checks solo's
first hand-off passes, and whether the task's median sits in the 40-90% band. Prints check ids only, never text.

Usage: headroom.py <run dir>...        (rehearsal runs, whose claude_version is "stub", are refused)
"""
import json, statistics, sys

LOOSE = {"h03": {"S1"}, "h04": {"I2"}, "h05": {"P1", "P3"}, "h06": {"P2"}, "h07": {"I6"}}  # results/suite.md
LO, HI = 0.40, 0.90
by, bad = {}, []
for d in sys.argv[1:]:
    m = json.load(open(f"{d.rstrip('/')}/meta.json"))
    if m.get("claude_version") == "stub":
        raise SystemExit(f"{d}: rehearsal run, not data")
    r1 = m["rounds"][0] if m["rounds"] else None
    problem = ("no round" if not r1 else "harness error" if not r1["harness_ok"] else "agent error" if r1.get("is_error")
               else "arm not S" if m["arm"] != "S" else None)
    if problem:
        bad.append(f"{d}: {problem}"); continue
    kind = {c["id"]: c["kind"] for c in m["spec"]["checks"]}
    scored = [i for i in kind if kind[i] != "guard"]
    tight = [i for i in scored if i not in LOOSE.get(m["task"], set())]
    share = lambda ids: sum(r1["checks"][i] for i in ids) / len(ids)
    by.setdefault(m["task"], []).append({"all": share(scored), "tight": share(tight), "rep": m["rep"],
                                         "guards_broken": [i for i in kind if kind[i] == "guard" and not r1["checks"][i]],
                                         "failing": [i for i in scored if not r1["checks"][i]], "cost": r1.get("cost", 0)})
print("| task | runs | first hand-off, each run | median | median without loose checks | verdict | guards broken | failing ids |")
print("|---|---|---|---|---|---|---|---|")
for t in sorted(by):
    rs = by[t]
    med, medt = statistics.median(r["all"] for r in rs), statistics.median(r["tight"] for r in rs)
    verdict = "in band" if LO <= med <= HI else ("too hard: drop/replace" if med < LO else "too easy: drop/replace")
    print(f"| {t} | {len(rs)} | {', '.join(f'{r['all']:.0%}' for r in rs)} | **{med:.0%}** | {medt:.0%} | {verdict} | "
          f"{'; '.join(','.join(r['guards_broken']) or '-' for r in rs)} | {'; '.join(','.join(r['failing']) or '-' for r in rs)} |")
print(f"\nCost: ${sum(r['cost'] for rs in by.values() for r in rs):.2f} over {sum(map(len, by.values()))} runs.")
for b in bad:
    print("EXCLUDED", b)
