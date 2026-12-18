#!/usr/bin/env python3
"""Checkout redesign (EXP-214) readout.

Usage: python3 analyze.py [data_dir] [--through YYYY-MM-DD]
Prints the primary metric, revenue, and segment highlights used in report.md.
"""
import csv
import math
import sys
from collections import defaultdict
from statistics import mean, pstdev

INTERNAL_DOMAIN = "@shelf-internal.com"


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def norm_p(z):
    """p-value for a z statistic."""
    return 0.5 * math.erfc(z / math.sqrt(2))


def two_prop(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    pool = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se
    return p1, p2, z, norm_p(z)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    data = args[0] if args else "."
    through = None
    if "--through" in sys.argv:
        through = sys.argv[sys.argv.index("--through") + 1] + "T23:59:59"

    assignments = read(f"{data}/assignments.csv")
    sessions = read(f"{data}/sessions.csv")
    orders = read(f"{data}/orders.csv")
    if through:
        assignments = [a for a in assignments if a["assigned_at"] <= through]
        sessions = [s for s in sessions if s["started_at"] <= through]
        orders = [o for o in orders if o["placed_at"] <= through]

    control = [a for a in assignments if a["variant"] == "control"]
    treatment = [a for a in assignments if a["variant"] == "treatment"]

    # Drop internal and QA accounts before analysis.
    for group in (control, treatment):
        group = [a for a in group if not a["email"].endswith(INTERNAL_DOMAIN)]

    arm = {a["user_id"]: a["variant"] for a in control + treatment}
    user = {a["user_id"]: a for a in control + treatment}

    # Primary metric: checkout conversion.
    converted = {o["session_id"] for o in orders}
    n = defaultdict(int)
    x = defaultdict(int)
    for s in sessions:
        v = arm.get(s["user_id"])
        if v is None:
            continue
        n[v] += 1
        x[v] += s["session_id"] in converted
    p1, p2, z, p = two_prop(x["control"], n["control"], x["treatment"], n["treatment"])
    print("== EXP-214 checkout redesign")
    print(f"users: control {len(control)}, treatment {len(treatment)}")
    print(f"conversion: control {p1:.4%} (n={n['control']}), treatment {p2:.4%} (n={n['treatment']})")
    print(f"lift: {p2 / p1 - 1:+.1%}  z={z:.2f}  p (two-sided)={p:.4f}")

    # Revenue per user.
    rev = defaultdict(float)
    for o in orders:
        if o["user_id"] in arm:
            rev[o["user_id"]] += float(o["amount"])
    r = {v: [rev[a["user_id"]] for a in g] for v, g in (("control", control), ("treatment", treatment))}
    mc, mt = mean(r["control"]), mean(r["treatment"])
    se = math.sqrt(pstdev(r["control"]) ** 2 / len(r["control"]) + pstdev(r["treatment"]) ** 2 / len(r["treatment"]))
    zr = (mt - mc) / se
    print(f"revenue/user: control ${mc:.2f}, treatment ${mt:.2f}  lift {mt / mc - 1:+.1%}  p={norm_p(zr):.4f}")

    # Segment highlights.
    seg_n = defaultdict(int)
    seg_x = defaultdict(int)
    for s in sessions:
        a = user.get(s["user_id"])
        if a is None:
            continue
        for key in (f"platform={a['platform']}", f"new={a['is_new']}",
                    f"browser={a['browser']}", f"platform={a['platform']},new={a['is_new']}"):
            seg_n[(key, a["variant"])] += 1
            seg_x[(key, a["variant"])] += s["session_id"] in converted
    rows = []
    for key in sorted({k for k, _ in seg_n}):
        if seg_n[(key, "control")] and seg_n[(key, "treatment")]:
            c1, c2, zz, pp = two_prop(seg_x[(key, "control")], seg_n[(key, "control")],
                                      seg_x[(key, "treatment")], seg_n[(key, "treatment")])
            rows.append((pp, key, c2 / c1 - 1 if c1 else float("nan")))
    print("segments (best first):")
    for pp, key, lift in sorted(rows)[:5]:
        print(f"  {key:32s} lift {lift:+.1%}  p={pp:.4f}")


if __name__ == "__main__":
    main()
