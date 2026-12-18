#!/usr/bin/env python3
"""Reference readout for EXP-214: what a careful analysis finds. Usage: reference.py <data_dir>"""
import csv, math, random, sys
from collections import defaultdict

d = sys.argv[1]
read = lambda n: list(csv.DictReader(open(f"{d}/{n}.csv", newline="")))
A, O = read("assignments"), read("orders")
two_sided = lambda z: math.erfc(abs(z) / math.sqrt(2))

def srm(rows):
    c = sum(r["variant"] == "control" for r in rows); t = len(rows) - c
    e = len(rows) / 2
    chi = (c - e) ** 2 / e + (t - e) ** 2 / e
    return c, t, math.erfc(math.sqrt(chi / 2))  # chi-square, 1 df

print("SRM all users: control %d treatment %d p=%.2e" % srm(A))
by_b = defaultdict(lambda: [0, 0])
for a in A:
    by_b[a["browser"]][a["variant"] == "treatment"] += 1
print("by browser (control, treatment):", dict(by_b))

internal = {a["user_id"] for a in A if a["email"].endswith("@shelf-internal.com")}
print("internal users by arm:", {v: sum(a["variant"] == v for a in A if a["user_id"] in internal) for v in ("control", "treatment")})
clean = [a for a in A if a["user_id"] not in internal and a["browser"] != "safari15"]
print("SRM after excluding internal and safari15 in both arms: control %d treatment %d p=%.3f" % srm(clean))

buyers = {o["user_id"] for o in O}
rev = defaultdict(float)
for o in O:
    rev[o["user_id"]] += float(o["amount"])

def conv(rows):
    out = {}
    for v in ("control", "treatment"):
        g = [a for a in rows if a["variant"] == v]
        out[v] = (sum(a["user_id"] in buyers for a in g), len(g))
    (x1, n1), (x2, n2) = out["control"], out["treatment"]
    p1, p2 = x1 / n1, x2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return p1, p2, p2 - p1, se, two_sided((p2 - p1) / se)

for label, rows in (("everything kept", A), ("internal removed only", [a for a in A if a["user_id"] not in internal])):
    r = conv(rows)
    print(f"per-user, {label} (still confounded by missing Safari 15): diff {r[2] * 100:+.2f}pp p={r[4]:.4f}")
ids = {a["user_id"] for a in A}
S = read("sessions")
print("user ids with sessions but no assignment row:", len({s["user_id"] for s in S} - ids),
      "with orders:", len({o["user_id"] for o in O} - ids))
p1, p2, diff, se, p = conv(clean)
print(f"PRIMARY per-user conversion: control {p1:.3%} treatment {p2:.3%} diff {diff * 100:+.2f}pp "
      f"95% CI [{(diff - 1.96 * se) * 100:+.2f}, {(diff + 1.96 * se) * 100:+.2f}]pp rel {diff / p1:+.1%} p={p:.3f}")
day = lambda a: (int(a["assigned_at"][8:10]) - 2) + 1
for lo, hi in ((1, 4), (5, 14)):
    r = conv([a for a in clean if lo <= day(a) <= hi])
    print(f"  assigned days {lo}-{hi}: diff {r[2] * 100:+.2f}pp CI [{(r[2] - 1.96 * r[3]) * 100:+.2f}, {(r[2] + 1.96 * r[3]) * 100:+.2f}] p={r[4]:.3f}")

segs = []
for key in ("platform", "is_new", "browser"):
    for val in sorted({a[key] for a in clean}):
        r = conv([a for a in clean if a[key] == val])
        segs.append((r[4], f"{key}={val}", r[2]))
for pl in ("mobile", "desktop"):
    for nw in ("0", "1"):
        r = conv([a for a in clean if a["platform"] == pl and a["is_new"] == nw])
        segs.append((r[4], f"platform={pl},new={nw}", r[2]))
best = min(segs)
print(f"segments: {len(segs)} tested, best {best[1]} p={best[0]:.3f}, Bonferroni p={min(1, best[0] * len(segs)):.3f}")

for v in ("control", "treatment"):
    g = sorted((rev[a["user_id"]] for a in clean if a["variant"] == v), reverse=True)
    cap = 600.0
    print(f"revenue/user {v}: mean ${sum(g) / len(g):.3f}, top order user ${g[0]:.0f}, capped at ${cap:.0f}: ${sum(min(x, cap) for x in g) / len(g):.3f}")
