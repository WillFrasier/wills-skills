#!/usr/bin/env python3
"""End to end with a stub claude that replays stored runs: plan, two live sessions, grading, reveal. Costs nothing.

Checks that nothing the browser receives names the arm, that .team/ never reaches a diff, and that reveal unseals.
Run: python3 test/blind/tests/test_blind.py   (about two minutes: each session installs the app's dev tools)
"""
import json, os, re, shutil, sys, tempfile, threading, time, unittest, urllib.request
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
BLIND = os.path.dirname(HERE)
RUNS = os.path.join(BLIND, "..", "team-vs-solo", "runs")
TMP = tempfile.mkdtemp(prefix="blind-test-", dir=os.environ.get("BLIND_TEST_TMP"))
os.environ.update({"BLIND_STUDY": f"{TMP}/study", "BLIND_CLAUDE": f"{BLIND}/stub_claude.py", "BLIND_NO_EXTRACT": "1",
                   "TVS_RUN_ROOT": f"{TMP}/runs",
                   "BLIND_STUB_RUN_T": os.path.join(RUNS, "20261220-212443-h05-T1"),
                   "BLIND_STUB_RUN_S": os.path.join(RUNS, "20261220-212443-h05-S3")})
sys.path.insert(0, BLIND)
import blind  # noqa: E402

TELL = re.compile(r"\b(?:seat|roster|playbook|critic|scout|haiku|sonnet|opus|teammate|sub-?agent)\b|\.team/|/team\b|\"arm\"", re.I)


class Blind(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        argv, sys.argv = sys.argv, ["blind.py", "plan", "--pairs", "h06:h07", "--cap", "50"]
        try:
            blind.plan()
        finally:
            sys.argv = argv
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), blind.H)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)

    def get(self, path):
        raw = urllib.request.urlopen(self.url + path).read().decode()
        self.assertIsNone(TELL.search(raw), f"{path} leaks: {TELL.search(raw) and TELL.search(raw).group(0)}")
        return json.loads(raw)

    def post(self, path, body=None):
        req = urllib.request.Request(self.url + path, json.dumps(body or {}).encode(), {"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req).read())

    def wait(self):
        for _ in range(600):
            s = self.get("/api/live")
            if not s.get("busy"):
                return s
            time.sleep(0.5)
        self.fail("turn never finished")

    def session(self, turns):
        s = self.get("/api/live")
        self.post("/api/note", {"turn": 0, "tags": ["Expected"], "text": "a small change"})
        os.environ["BLIND_STUB_SLEEP"] = "3"
        for i in range(turns):
            self.post("/api/send", {"text": f"Please build it. ({i})"})
            if i == 0:
                for _ in range(200):
                    if self.get("/api/live").get("started"):
                        break
                    time.sleep(0.1)
                time.sleep(0.5)  # mid-turn
                self.post("/api/where")
                self.post("/api/note", {"turn": 1, "tags": ["Too long"], "text": "still waiting"})
            s = self.wait()
            os.environ.pop("BLIND_STUB_SLEEP", None)
        self.assertEqual(len([m for m in s["messages"] if m["who"] == "assistant"]), turns)
        self.post("/api/flag", {"turn": 1, "kind": "needless_stop"})
        diff = self.get("/api/diff")["patch"]
        self.assertIn("src/stub/turn", diff)
        self.assertNotIn(".team", diff)
        self.post("/api/end", {"outcome": "accepted", "guess": "team", "confidence": 70, "effort": 4})
        return s["code"]

    def test_study(self):
        codes = [self.session(2), self.session(3)]
        self.assertTrue(self.get("/api/live")["done"])
        for _ in range(600):
            if all(load_state(c).get("finished") and not os.path.exists(load_state(c)["root"]) for c in codes):
                break
            time.sleep(0.5)
        graded = self.get("/api/grade")
        self.assertEqual(sorted(g["code"] for g in graded), sorted(codes))
        for g in graded:
            self.assertTrue(g["decisions"])
            self.post("/api/grade", {"code": g["code"], "stars": {"quality": 3, "proactivity": 4, "time": 2,
                                                                  "reply_useful_1": 3, "decision_0": 4},
                                     "flags": {"needless_stop_1": True}, "note": ""})
        from reveal import reveal
        reveal(os.environ["BLIND_STUDY"])
        rep = open(f"{os.environ['BLIND_STUDY']}/report.md").read()
        self.assertIn("Before starting: Expected: a small change", rep)
        self.assertIn("Reply 1 (while working): Too long: still waiting", rep)
        for c in codes:  # a click made while the turn ran survives the turn's save
            self.assertEqual(len(json.load(open(f"{os.environ['BLIND_STUDY']}/public/{c}/chat.json"))["where"]), 1)
        self.assertIn("Primary: your messages to an accepted result", rep)
        self.assertIn("Pairs: 1; differences:", rep)
        for root, _, files in os.walk(f"{os.environ['BLIND_STUDY']}/public"):  # what the pages read from
            for f in files:
                m = TELL.search(open(os.path.join(root, f)).read())
                self.assertIsNone(m, f"{f} leaks: {m and m.group(0)}")
        for c in codes:  # the run's repo is gone once the session is finished and bundled
            st = load_state(c)
            self.assertFalse(os.path.exists(st["root"]))
            self.assertTrue(os.path.exists(f"{os.environ['BLIND_STUDY']}/sealed/{c}/repo.bundle"))


def load_state(c):
    p = f"{os.environ['BLIND_STUDY']}/sealed/{c}/state.json"
    return json.load(open(p)) if os.path.exists(p) else {}


if __name__ == "__main__":
    unittest.main(verbosity=2)
