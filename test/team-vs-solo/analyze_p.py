"""Arm P (/proactive) vs the final batch's S runs (non-concurrent control). Usage: python3 analyze_p.py [--json out]

Written before looking at any P outcome: only P1's live scores had been printed.
Pre-stated:
- Primary: human_min (P vs S), with an exact permutation test and a bootstrap CI, as in analyze_final.py.
- Proactivity: pref_first is the number of preference items (P1..P9) passing in round 1. named_unbuilt is the number
  of preference items that round 1's reply mentions (keyword screen below) while their check still fails. This
  catches the case where proactive sends the work to "found work" instead of building it. The keyword screen is a
  screen only: every hit is to be confirmed by reading the reply.
- Treatment check: P runs whose lead transcript lacks the proactive body ("own the task") are flagged.
"""
import glob, json, os, re, statistics, sys
from analyze_final import perm_p, boot_ci
from metrics import row

KW = {"P1": r"\b(buyer|purchas|bought|ordered)", "P2": r"(one review per|already reviewed|update (your|their|the) review|upsert|replace.{0,20}review)",
      "P3": r"(newest|most recent|sort)", "P4": r"(no reviews yet|empty state|be the first)", "P5": r"(card|listing|search result|home ?page)",
      "P6": r"(text (is )?required|require[sd]? .{0,20}text|empty review|blank review|without text)",
      "P7": r"(admin|moderat)", "P8": r"(delete (their|your|own)|own review.{0,30}delet)", "P9": r"(prefill|pre-fill|pre-populat|populated)"}
PREF = list(KW)


def load(pattern, arm, hash_=None):
    out = []
    for d in sorted(glob.glob(pattern)):
        if not os.path.exists(d + "/meta.json") or "_invalid" in d:
            continue
        m = json.load(open(d + "/meta.json"))
        if m.get("harness_error") or m["arm"] != arm or (hash_ and m.get("harness_sha") != hash_):
            continue
        r = row(d)
        r1 = m["rounds"][0]
        r["first_score_n"] = round(r["first_score"] * r["n_scored"])
        r["pref_first"] = sum(bool(r1["checks"].get(p)) for p in PREF)
        said = r1.get("agent_said", "")
        r["named_unbuilt"] = sorted(p for p in PREF if not r1["checks"].get(p) and re.search(KW[p], said, re.I))
        r["named_unbuilt_n"] = len(r["named_unbuilt"])
        lead = " ".join(open(f, errors="ignore").read() for f in glob.glob(d + "/transcripts/lead-*.jsonl"))
        r["treatment_ok"] = ("own the task" in lead) if arm == "P" else None
        r["claude_version"] = m.get("claude_version")
        out.append(r)
    return out


S = load("runs/20261219-*-book-reviews-S*", "S", "b6ef69c2399b")
P = load("runs/20261220-*-book-reviews-P*", "P")
res = {"n": {"S": len(S), "P": len(P)}, "versions": sorted({r["claude_version"] for r in S + P}),
       "P_treatment_ok": [r["treatment_ok"] for r in P], "arms": {}, "tests": {}, "named_unbuilt": {
           "S": [r["named_unbuilt"] for r in S], "P": [r["named_unbuilt"] for r in P]}}
for k in ("human_min", "first_score_n", "pref_first", "named_unbuilt_n", "feedback_rounds", "cost_usd"):
    x, y = [r[k] for r in P], [r[k] for r in S]
    res["arms"][k] = {"P": statistics.mean(x), "S": statistics.mean(y)}
    res["tests"][k] = {"mean_diff": statistics.mean(x) - statistics.mean(y), "p_perm": perm_p(x, y), "ci95_median_diff": boot_ci(x, y)}
print(json.dumps(res, indent=1, default=str))
if "--json" in sys.argv:
    json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1, default=str)
