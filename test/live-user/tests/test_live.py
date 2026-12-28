#!/usr/bin/env python3
"""Free end-to-end test of the live-user loop with a stand-in for Claude. Needs `npm ci` and Google Chrome."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="live-user-test-")
os.environ.update({"LIVE_CLAUDE": f"{HERE}/stub.py", "LIVE_RUNS": f"{TMP}/runs", "TVS_RUN_ROOT": f"{TMP}/work"})
sys.path.insert(0, os.path.dirname(HERE))
import live  # noqa: E402


class LiveTest(unittest.TestCase):
    def go(self, persona, arm):
        return live.converse("limits", persona, arm, 5.0, f"{live.RUNS}/20260101-00000{arm}-limits-{persona}-{arm}")

    def test_both_sides_and_report(self):
        for arm in "ST":
            r = self.go("kim", arm)
            m = live.measure(r)
            self.assertEqual((r["outcome"], m["messages"], m["busywork"], m["chased"]), ("accepted", 2, 1, ["tests"]))
            self.assertEqual((m["questions"], m["bad_questions"], m["false_claims"], m["items"]), (1, 0, 1, 9))
            self.assertEqual(m["passed"], 1)  # items the judge skipped count as failed
            self.assertAlmostEqual(r["agent_cost"], 0.02)  # the CLI's cost is cumulative per session
            self.assertEqual((r["facts"]["tests_before"]["tests"], r["facts"]["tests_after"]["tests"]), (2, 3))
            self.assertGreater(r["facts"]["overflow"]["phone"], 0)  # the app ships broken on phones, on purpose
        texts = [json.load(open(f"{live.RUNS}/{n}/run.json"))["messages"][0]["text"] for n in os.listdir(live.RUNS) if n.endswith(("kim-S", "kim-T"))]
        self.assertEqual(len(set(texts)), 1)
        live.report()
        page = open(f"{live.RUNS}/report.html").read()
        self.assertIn("did anyone test it?", page)
        self.assertIn("&lt;b&gt;tried&lt;/b&gt;", page)

    def test_same_complaint_ends_the_run(self):
        r = self.go("walt", "S")
        self.assertEqual((r["outcome"], r["stalled_on"], len(r["turns"])), ("gave_up", "no tests", 3))
        self.assertEqual(os.listdir(os.environ["TVS_RUN_ROOT"]), [])

    def test_scenarios_are_complete(self):
        people = {f[:-3] for f in os.listdir(f"{live.HERE}/personas")}
        for f in os.listdir(f"{live.HERE}/scenarios"):
            sc = json.load(open(f"{live.HERE}/scenarios/{f}"))
            self.assertEqual(set(sc["openings"]), people)
            for text in sc["openings"].values():  # the first message must not give the hidden expectations away
                self.assertNotRegex(text.lower(), r"\btest|secur|phone|corner|edge case")


if __name__ == "__main__":
    unittest.main()
