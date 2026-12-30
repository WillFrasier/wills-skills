#!/usr/bin/env python3
"""A stand-in for `claude -p` that replays a stored run, so the relay and grading can be tested for free.

BLIND_STUB_RUN=<test/team-vs-solo/runs/...>: turn N of the session replays that run's turnN.json (last one repeats)
and writes a small file into the repo so there is a diff. A team run also leaves a .team/ folder, which must never
reach the grader. `--version` prints a version line.
"""
import json, os, sys, time

if "--version" in sys.argv:
    print("0.0.0 (stub)"); sys.exit(0)
if "--tools" in sys.argv:  # the decision extractor: no replay, fixed answer
    print(json.dumps({"result": json.dumps({"decisions": [{"title": "Stub decision", "files": []}]}),
                      "total_cost_usd": 0.0, "session_id": "stub-x"}))
    sys.exit(0)
arm_file = os.path.join(".git", "stub-arm")
if not os.path.exists(arm_file):  # the first prompt says which arm: only the team arm starts with /team
    open(arm_file, "w").write("T" if sys.argv[sys.argv.index("-p") + 1].startswith("/team") else "S")
run = os.environ.get(f"BLIND_STUB_RUN_{open(arm_file).read()}") or os.environ["BLIND_STUB_RUN"]
counter = os.path.join(".git", "stub-turns")
n = int(open(counter).read()) + 1 if os.path.exists(counter) else 1
open(counter, "w").write(str(n))
turns = sorted((int(f[4:-5]) for f in os.listdir(run) if f.startswith("turn") and f.endswith(".json")))
src = open(os.path.join(run, f"turn{min(n, turns[-1])}.json")).read()
out = json.loads(src[src.index("{"):])
os.makedirs("src/stub", exist_ok=True)
open(f"src/stub/turn{n}.ts", "w").write(f"export const turn{n} = {n};\n")
if json.load(open(os.path.join(run, "meta.json"))).get("arm", "").startswith("T"):
    os.makedirs(".team/stub", exist_ok=True)
    open(".team/stub/roster.md", "w").write("| seat | model |\n| critic | haiku |\n")
time.sleep(float(os.environ.get("BLIND_STUB_SLEEP", "0")))
print(json.dumps(out))
