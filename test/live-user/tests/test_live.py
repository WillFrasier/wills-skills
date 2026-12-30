#!/usr/bin/env python3
"""Free end-to-end test of the live-user loop with a stand-in for Claude. Needs `npm ci` and Google Chrome."""
import concurrent.futures, itertools, json, os, subprocess, sys, tempfile, unittest, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="live-user-test-")
os.environ.update({"LIVE_CLAUDE": f"{HERE}/stub.py", "LIVE_RUNS": f"{TMP}/runs", "TVS_RUN_ROOT": f"{TMP}/work"})
sys.path.insert(0, os.path.dirname(HERE))
import live  # noqa: E402


COUNT = itertools.count(100000)


class LiveTest(unittest.TestCase):
    def go(self, persona, arm):
        return live.converse("limits", persona, arm, 5.0, f"{live.RUNS}/20260101-{next(COUNT)}-limits-{persona}-{arm}")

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
        self.assertIn("What they tried: 4 of 4 worked", page)
        self.assertIn("shots/user1-1.png", page)
        self.assertIn("&lt;b&gt;tried&lt;/b&gt;", page)

    def test_judge_sees_quotes_as_written(self):
        self.assertIn('"What we still need"', live.plain('We added "What we still need" and `we.js`.'))
        self.assertIn("`we.js`", live.plain('We added "What we still need" and `we.js`.'))

    def test_accept_needs_every_try(self):
        run = self.go("kim", "S")
        self.assertEqual({c["result"] for c in run["turns"][-1]["user"]["checks"]}, {"worked"})
        self.assertEqual(len(run["turns"][-1]["user"]["checks"]), 4)  # sent back once for the one it skipped

    def test_saved_work_can_be_judged_again(self):
        self.go("kim", "S")
        name = max(n for n in os.listdir(live.RUNS) if n.endswith("kim-S"))
        r = live.rejudge(name, 1.0)
        self.assertEqual((live.measure(r)["passed"], len(r["earlier_judges"])), (1, 1))
        self.assertEqual(r["facts"]["tests_after"]["tests"], 3)

    def test_a_failed_user_does_not_lose_the_build(self):
        os.environ["STUB_USER_BROKEN"] = "1"
        self.addCleanup(os.environ.pop, "STUB_USER_BROKEN")
        clean = live.harness.clean_env
        live.harness.clean_env = lambda root: {**clean(root), "STUB_USER_BROKEN": "1"}
        self.addCleanup(setattr, live.harness, "clean_env", clean)
        r = self.go("walt", "S")
        self.assertEqual((r["outcome"], len(r["judge"]["items"])), ("user_error", 9))
        log = max(f"{live.RUNS}/{n}" for n in os.listdir(live.RUNS) if n.endswith("walt-S"))
        self.assertIn("Mains: 4 left", open(f"{log}/change.diff").read())
        self.assertTrue(os.path.exists(f"{log}/shots/user1-1.png"))

    def test_same_complaint_ends_the_run(self):
        r = self.go("walt", "S")
        self.assertEqual((r["outcome"], r["stalled_on"], len(r["turns"])), ("gave_up", "no tests", 3))
        self.assertEqual(os.listdir(os.environ["TVS_RUN_ROOT"]), [])

    def test_the_planted_mystery_loses_people(self):
        d = f"{TMP}/vanish"
        subprocess.run([f"{live.HERE}/setup.sh", d, "vanish"], check=True, capture_output=True)
        with live.App(d, TMP) as a:
            def post(name):
                urllib.request.urlopen(f"{a.url}dishes", urllib.parse.urlencode({"name": name, "dish": "x", "type": "side"}).encode()).read()
            with concurrent.futures.ThreadPoolExecutor(20) as pool:
                list(pool.map(post, [f"n{i}" for i in range(40)]))
            page = urllib.request.urlopen(a.url).read().decode()
        self.assertLess(sum(f"<td>n{i}</td>" in page for i in range(40)), 40)
        self.assertEqual(open(f"{d}/data/signups.log").read().count("| x |"), 40)
        self.assertNotIn("Maria", page)

    def test_scenarios_are_complete(self):
        people = {f[:-3] for f in os.listdir(f"{live.HERE}/personas")}
        for f in os.listdir(f"{live.HERE}/scenarios"):
            sc = json.load(open(f"{live.HERE}/scenarios/{f}"))
            self.assertEqual(set(sc["openings"]), people)
            own = [x["id"] for x in sc.get("expects", [])]
            self.assertEqual(len(own), len(set(own) - set(live.EXPECT)))
            for text in sc["openings"].values():  # the first message must not give the hidden expectations away
                self.assertNotRegex(text.lower(), r"\btest|secur|phone|corner|edge case")


if __name__ == "__main__":
    unittest.main()
