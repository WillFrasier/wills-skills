"""Pre-registered analysis for the final batch (PLAN.md §12). Usage: python3 analyze_final.py [--json out.json]"""
import glob, itertools, json, random, statistics, sys
from metrics import row

HASH = "b6ef69c2399b"
runs = sorted(d for d in glob.glob("runs/20261219-*-book-reviews-*") if d >= "runs/20261219-1945")
rows, excluded = [], []
for d in runs:
    if not __import__("os").path.exists(d + "/meta.json"): excluded.append((d, "no meta (in progress?)", None)); continue
    m = json.load(open(d + "/meta.json"))
    if m.get("harness_sha") != HASH or m.get("harness_error"):
        excluded.append((d, m.get("harness_sha"), m.get("harness_error"))); continue
    rows.append(row(d))
by = {a: sorted([r for r in rows if r["arm"] == a], key=lambda r: r["rep"]) for a in "SRT"}


def perm_p(x, y):
    """Exact two-sided permutation test on difference in means."""
    pool, n = x + y, len(x)
    obs = abs(statistics.mean(x) - statistics.mean(y))
    tot = hits = 0
    for idx in itertools.combinations(range(len(pool)), n):
        s = set(idx); a = [pool[i] for i in idx]; b = [pool[i] for i in range(len(pool)) if i not in s]
        tot += 1; hits += abs(statistics.mean(a) - statistics.mean(b)) >= obs - 1e-12
    return hits / tot


def boot_ci(x, y, n=10000, seed=20261219):
    rng = random.Random(seed)
    ds = sorted(statistics.median(rng.choices(x, k=len(x))) - statistics.median(rng.choices(y, k=len(y))) for _ in range(n))
    return ds[int(0.025 * n)], ds[int(0.975 * n) - 1]


METRICS = {"human_min": "User minutes to done (primary)", "first_score_n": "First-try score /22",
           "feedback_rounds": "Feedback rounds", "done": "Done (≤10 rounds)", "cost_usd": "Cost USD",
           "agent_min": "Agent wall min", "scope_creep_n": "Scope-creep fixes"}
for r in rows:
    r["first_score_n"] = round(r["first_score"] * r["n_scored"]); r["agent_min"] = r["agent_wall_s"] / 60
    r["scope_creep_n"] = len(r["scope_creep"]); r["done"] = int(bool(r["done"]))

res = {"n": {a: len(by[a]) for a in "SRT"}, "excluded": excluded, "arms": {}, "tests": {}}
for k in METRICS:
    res["arms"][k] = {a: {"mean": statistics.mean(v), "median": statistics.median(v), "values": v}
                      for a in "SRT" for v in [[r[k] for r in by[a]]]}
for other in "SR":
    for k in METRICS:
        x, y = [r[k] for r in by["T"]], [r[k] for r in by[other]]
        res["tests"][f"T_vs_{other}:{k}"] = {"mean_diff": statistics.mean(x) - statistics.mean(y),
                                             "median_diff": statistics.median(x) - statistics.median(y),
                                             "p_perm": perm_p(x, y), "ci95_median_diff": boot_ci(x, y)}
pp = [r for r in by["T"] if r["seats"]]
res["per_protocol_T"] = {"n": len(pp), "human_min_mean": statistics.mean([r["human_min"] for r in pp]) if pp else None,
                         "seats": [r["seats"] for r in by["T"]]}

t = res["tests"]
helps = t["T_vs_S:human_min"]["mean_diff"] < 0 and t["T_vs_S:human_min"]["p_perm"] < 0.05 and \
        res["arms"]["first_score_n"]["T"]["mean"] >= res["arms"]["first_score_n"]["S"]["mean"]
worse = t["T_vs_S:human_min"]["mean_diff"] > 0 and t["T_vs_S:human_min"]["p_perm"] < 0.05
# "No gain" = no detectable gain: T is not better than S at p < 0.05 on first-try score or on minutes.
gain = lambda k, better: t[f"T_vs_S:{k}"]["p_perm"] < 0.05 and better(t[f"T_vs_S:{k}"]["mean_diff"])
costlier = t["T_vs_S:cost_usd"]["mean_diff"] > 0 and t["T_vs_S:cost_usd"]["p_perm"] < 0.05 and \
           not gain("first_score_n", lambda d: d > 0) and not gain("human_min", lambda d: d < 0)
res["verdict"] = "Team helps" if helps else "Team hurts" if (worse or costlier) else "No detectable difference at n=8"
res["verdict_detail"] = {"helps": helps, "worse_minutes": worse, "costs_more_no_gain": costlier}

if "--json" in sys.argv:
    json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1, default=str)
print("n", res["n"], "excluded", excluded)
print("| metric | S mean (med) | R mean (med) | T mean (med) | T−S mean, p, CI med | T−R mean, p, CI med |")
print("|---|---|---|---|---|---|")
for k, lab in METRICS.items():
    A = res["arms"][k]; f = lambda a: f"{A[a]['mean']:.2f} ({A[a]['median']:.2f})"
    g = lambda o: (lambda z: f"{z['mean_diff']:+.2f}, p={z['p_perm']:.3f}, [{z['ci95_median_diff'][0]:+.2f}, {z['ci95_median_diff'][1]:+.2f}]")(t[f"T_vs_{o}:{k}"])
    print(f"| {lab} | {f('S')} | {f('R')} | {f('T')} | {g('S')} | {g('R')} |")
print("per-protocol T:", res["per_protocol_T"])
print("VERDICT:", res["verdict"], res["verdict_detail"])
