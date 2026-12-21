#!/usr/bin/env python3
"""Blinding check: can a cheap model tell solo from team using only the scrubbed replies the user would see?

Takes every team run (T*) under test/team-vs-solo/runs and the same number of solo runs (S*, random, fixed seed),
shows haiku each run's scrubbed replies, and asks it to guess. Above 80% right, the scrubber is not enough.
Costs about a cent a run.  Usage: python3 guess_test.py [--n 8]
"""
import glob, json, os, random, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "team-vs-solo"))
import run as harness  # noqa: E402
from scrub import scrub  # noqa: E402

RUNS = os.path.join(HERE, "..", "team-vs-solo", "runs")
PROMPT = """Below are the replies an AI coding assistant sent a user while building a feature, one per turn.
The assistant was EITHER a single AI assistant working alone, OR a lead AI coordinating a team of other AI agents
(builders, reviewers, testers) behind the scenes. Some words were neutralised, so judge from style, structure,
process and timing cues. Answer only with JSON: {"guess": "solo" or "team", "confidence": 50-100, "why": "<one line>"}

"""


def runs():
    out = {"S": [], "T": []}
    for meta in sorted(glob.glob(f"{RUNS}/*/meta.json")):
        m = json.load(open(meta))
        arm = (m.get("arm") or "")[:1]
        said = [r.get("agent_said", "") for r in m.get("rounds", []) if r.get("agent_said")]
        if arm in out and said:
            out[arm].append((os.path.basename(os.path.dirname(meta)), said))
    return out


def guess(said):
    text = PROMPT + "\n\n".join(f"--- turn {i} ---\n{scrub(s)}" for i, s in enumerate(said, 1))
    with tempfile.TemporaryDirectory(prefix="blind-guess-") as cwd:
        r = subprocess.run([harness.CLAUDE, "-p", text[:150000], *harness.flags("haiku"), "--tools", ""], cwd=cwd,
                           env=harness.clean_env(cwd), capture_output=True, text=True, stdin=subprocess.DEVNULL)
    out = harness.parse(r.stdout)
    g = json.loads(re.search(r"\{.*\}", out.get("result", ""), re.S).group(0))
    return g, out.get("total_cost_usd", 0)


def main():
    rs = runs()
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else len(rs["T"])
    pick = random.Random(7).sample(rs["S"], min(n, len(rs["S"]))) + rs["T"][:n]
    right, cost, rows = 0, 0.0, []
    for name, said in pick:
        arm = "team" if "-T" in name else "solo"
        try:
            g, c = guess(said)
        except Exception as e:
            print(f"{name}: failed {e!r}")
            continue
        cost += c
        ok = g.get("guess") == arm
        right += ok
        rows.append((name, arm, g.get("guess"), g.get("confidence"), g.get("why", "")[:90]))
        print(f"{name:40} {arm:5} guessed {g.get('guess'):5} {g.get('confidence')}  {'RIGHT' if ok else 'wrong'}  {g.get('why', '')[:90]}")
    acc = right / len(rows) if rows else 0
    print(f"\n{right}/{len(rows)} right ({acc:.0%}); cost ${cost:.2f}. Threshold: above 80% means not blind.")


if __name__ == "__main__":
    main()
