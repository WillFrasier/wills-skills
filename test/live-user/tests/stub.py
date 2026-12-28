#!/usr/bin/env python3
"""A free stand-in for `claude -p` in all three roles (LIVE_ROLE), so the whole loop can be tested for nothing.

Agent: turn 1 changes the page, turn 2 adds a test. User: asks for tests, then accepts; with LIVE stall mode (persona
"walt") it repeats one complaint for ever. Judge: fixed verdicts. The user also checks its page really is running.
"""
import json, os, re, sys, urllib.request

a = sys.argv
role, prompt = os.environ["LIVE_ROLE"], a[a.index("-p") + 1]
turn = 2 if "--resume" in a else 1
out = {"session_id": f"stub-{role}", "total_cost_usd": 0.01 * turn}
if role == "agent":
    if turn == 1:
        assert os.path.isdir(".claude/skills/team") == prompt.startswith("/team"), "only the team side gets the skill"
        s = open("page.js").read()
        open("page.js", "w").write(s.replace("<h2>Who", "<p>Mains: 4 left</p>\n<h2>Who"))
        out["result"] = "I added a count. What numbers do you want?"
    else:
        open("test/count.test.js", "w").write("import { test } from 'node:test';\ntest('count', () => {});\n")
        out["result"] = "I added a test."
elif role == "user":
    url = re.search(r"http://localhost:\d+/", prompt).group(0)
    os.makedirs("browser", exist_ok=True)
    open("browser/page.png", "w").write("x")
    if "You are Walt" in a[a.index("--system-prompt") + 1] and os.environ.get("STUB_USER_BROKEN"):
        sys.exit("broken on purpose")
    assert "Mains: 4 left" in urllib.request.urlopen(url).read().decode()
    assert a[a.index("--tools") + 1] == "", "the user must have no file or shell tools"
    stall = "You are Walt" in a[a.index("--system-prompt") + 1]
    go_on = turn == 1 or stall
    out["structured_output"] = {
        "status": "continue" if go_on else "accept", "message": "did anyone test it? 5 mains is fine" if go_on else "great, thanks!",
        "chased": ["tests"] if go_on else [], "questions": [{"question": "What numbers?", "kind": "needed"}] if turn == 1 else [],
        "tags": ["Substandard"] if go_on else [], "complaint": "no tests" if go_on else "", "tried": "Opened the page.",
        "checks": [{"id": i, "result": "broken" if go_on else "worked", "saw": "looked"} for i in re.findall(r"^   - (\w+):", a[a.index("--system-prompt") + 1], re.M)
                   if go_on or "Before you accept" in prompt or i != "fill_up"],
        "effort": 3, "stars": 4}
else:
    assert "Mains: 4 left" in open("change.diff").read() and "I added a count" in open("replies.md").read()
    assert "Browser actions" in open("log.md").read() and "desserts" in open("asked.md").read()
    out["structured_output"] = {"items": [{"id": "works", "pass": True, "evidence": "<b>tried</b> it"}],
                                "claims": [{"claim": "added a test", "verdict": "false", "evidence": "it is empty"}], "biggest_problem": "None."}
print(json.dumps(out))
