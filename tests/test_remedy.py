import json
import tempfile
import unittest
from pathlib import Path

from agent import gate, impact, patch, triage
from agent.remedy import dangers, problems_of, recommend, run_check
from agent.report import fingerprint, markdown
from agent.sources import Refused, Sources
from testbed.incidents import build

GOOD = {"levers": [], "action": "revert_change", "revert_commit": "", "edits": [], "summary": "Set page_size back to 50.", "why": "Fewer calls.",
        "steps": [{"do": "Undo the commit.", "undo": "Apply it again."}], "risks": [{"risk": "Larger pages", "likelihood": "low", "guard": "Watch"}],
        "benefit": "b", "disturbs": "d", "if_not_done": "n", "checks": [], "roll_back_when": "w", "roll_back_how": "h", "repair_data": "replay",
        "prevent": "p", "alternative": {"option": "o", "why_not": "w"}}


REAL = {"incident": True, "failure_class": "infrastructure_or_config", "causal_chain": []}


class Fake:
    """Answers with what the test gives it, remedy and opinion in turn."""
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def ask(self, system, user, schema, tokens=0):
        self.asked.append(user)
        return json.loads(json.dumps(self.answers.pop(0)))


class Remedy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name) / "D06"
        build("D06", cls.root)
        cls.src = Sources(cls.root)
        cls.sha = next(c["sha"] for c in cls.src.commits() if "smaller pages" in c["subject"])
        cls.alert = json.loads((cls.root / "alert.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def result(self, conclusive=True):
        step = {"claim": "page_size went from 50 to 5", "evidence": "E1", "quote": '"page_size": 5', "verified": True}
        return {"signal": self.alert, "trace": [], "evidence": [{"id": "E1", "kind": "change", "call": "show_commit", "text": self.src.show_commit(self.sha)}],
                "diagnosis": {"root_cause": "page_size in config/ingest.json was cut from 50 to 5", "component": "ingest_scans", "path": ["ingest.json"],
                              "causal_chain": [step], "ruled_out": [], "missing": ["the notice"], "incident": True, "failure_class": "infrastructure_or_config",
                              "confidence": {"conclusive": conclusive}}}

    def test_patch_and_rollback_are_tried_and_hold_no_secret(self):
        before = fingerprint(self.root)
        found, change = problems_of(self.src, GOOD | {"revert_commit": self.sha}, REAL, [])
        self.assertEqual(found, [])
        self.assertIn('+  "page_size": 50', change["patch"])
        self.assertIn('+  "page_size": 5,', change["rollback"])
        self.assertTrue(change["applies"] and change["restores"])
        self.assertNotIn("sk_live", change["patch"] + change["rollback"])
        self.assertEqual(before, fingerprint(self.root))

    def test_a_patch_that_would_show_a_secret_is_withheld(self):
        old = {"a.json": '{\n  "api_token": "sk_live_4f9a8c7b6d5e"\n}\n'}
        self.assertIsNone(patch.diff(old, {"a.json": '{\n  "api_token": "sk_live_000000000000"\n}\n'}))

    def test_a_rollback_that_misses_a_byte_is_noticed(self):
        old, new, near = {"a.txt": "one\ntwo\n"}, {"a.txt": "one\n2\n"}, {"a.txt": "one\ntwo \n"}
        self.assertEqual(patch.rehearse(old, new, patch.diff(old, new), patch.diff(new, old)), (True, True))
        self.assertEqual(patch.rehearse(old, new, patch.diff(old, new), patch.diff(new, near)), (True, False))

    def test_edits_that_do_not_fit_are_refused(self):
        for file, old, new in (("config/ingest.json", '"page_size": 7', '"page_size": 50'), ("config/none.json", "a", "b"),
                               ("../../../etc/hosts", "a", "b"), ("config/ingest.json", '"', "'"), ("config/resources.json", '"memory_mb"', '"memory_gb"'),
                               ("config/ingest.json", '"page_size": 5,', '"page_size": 50'), ("src/parse.py", "def parse(", "def parse")):
            with self.subTest(file=file, old=old):
                found, _ = problems_of(self.src, GOOD | {"action": "edit_files", "edits": [{"file": file, "old": old, "new": new}]}, REAL, [])
                self.assertEqual(len(found), 1)
        for sha in ("HEAD", "--output=x", "deadbeef"):
            with self.subTest(sha), self.assertRaises(Refused):
                patch.reverted(self.src, sha)

    def test_a_false_alarm_leaves_the_platform_alone(self):
        holiday = {"incident": False, "review": {"first_step_record": "planned_event"}}
        rule = {"incident": False, "review": {"first_step_record": "monitor_change"}}
        edit = {"edits": [{"file": "config/ingest.json", "old": '"page_size": 5,', "new": '"page_size": 50,'}]}
        for action, diagnosis, ok in (("edit_files", holiday, False), ("adjust_monitor", holiday, False), ("no_change", holiday, False),
                                      ("edit_files", rule, False), ("adjust_monitor", rule, True)):
            with self.subTest(action=action, diagnosis=diagnosis):
                self.assertEqual(problems_of(self.src, GOOD | edit | {"action": action}, diagnosis, [])[0] == [], ok)
        self.assertEqual(problems_of(self.src, GOOD | {"action": "no_change"}, holiday, [])[0], [])

    def test_an_outage_at_the_provider_changes_nothing_on_our_side(self):
        outage = REAL | {"failure_class": "cloud_service", "causal_chain": [{"quote": '"state": "DEGRADED"'}]}
        ours = outage | {"causal_chain": [{"quote": '-  "page_size": 50,'}]}
        self.assertEqual(problems_of(self.src, GOOD | {"revert_commit": self.sha}, ours, [])[0], [])
        edit = {"edits": [{"file": "config/ingest.json", "old": '"page_size": 5,', "new": '"page_size": 50,'}]}
        for remedy, ok in (({"action": "edit_files"} | edit, False), ({"action": "revert_change", "revert_commit": self.sha}, False),
                           ({"action": "wait_for_provider"} | edit, False), ({"action": "wait_for_provider"}, True)):
            with self.subTest(remedy=remedy):
                self.assertEqual(problems_of(self.src, GOOD | remedy, outage, [])[0] == [], ok)

    def test_dangerous_steps_are_found(self):
        for do in ("Run DELETE FROM fct_deliveries for the run", "git push --force", "Grant roles/owner to the loader", "Disable the rows monitor"):
            with self.subTest(do):
                self.assertTrue(dangers(GOOD | {"steps": [{"do": do, "undo": ""}]}))
        for do in ("Replay the run, do not delete from the table", "Check the monitor after one run"):
            with self.subTest(do):
                self.assertFalse(dangers(GOOD | {"steps": [{"do": do, "undo": ""}]}))

    def test_a_check_that_passes_already_or_writes_is_dropped(self):
        ask = lambda sql, low, high: run_check(self.src, {"question": "q", "sql": sql, "low": low, "high": high})  # noqa: E731
        self.assertIn("without any fix", ask("SELECT count(*) FROM metrics", 0, 1e6)["problem"])
        self.assertIn("refused", ask("DELETE FROM metrics", 0, 1)["problem"])
        self.assertIsNone(ask("SELECT 0", 1, 2)["problem"])

    def test_a_check_has_to_be_green_before_the_incident(self):
        m = impact.measure(self.src, triage.signal_time(json.dumps(self.alert)), self.alert)
        since, latest = triage.parse_time(m["last_good"]), "WHERE run_id = (SELECT max(run_id) FROM fct_deliveries)"
        ask = lambda sql, low, high: run_check(self.src, {"question": "q", "sql": sql, "low": low, "high": high}, since)  # noqa: E731
        good = ask(f"SELECT count(*) FROM fct_deliveries {latest}", 90, 150)
        self.assertIsNone(good["problem"])
        self.assertTrue(good["now"] < 90 <= good["before"])
        self.assertIn("even after a good fix", ask("SELECT count(*) FROM task_runs", 0, 1)["problem"])

    def test_size_and_reach_are_measured(self):
        m = impact.measure(self.src, triage.signal_time(json.dumps(self.alert)), self.alert)
        self.assertEqual(m["downstream"], ["eta_model", "ops_dashboard"])
        self.assertTrue(impact.metric_checks(m)[0]["fails_now"])

    def test_unknown_cause_means_no_change_and_no_model_call(self):
        model = Fake()
        r = recommend(self.src, model, self.result(conclusive=False))
        self.assertEqual((r["action"], r["suggested_decision"], model.asked), ("hold", "send back", []))
        self.assertIn("the notice", r["steps"][0]["do"])

    def test_a_bad_remedy_is_returned_with_the_reason_and_never_marked_ready(self):
        yes = {"reason": "r", "removes_cause": True, "new_harm": ""}
        model = Fake(GOOD, GOOD | {"revert_commit": self.sha}, yes)
        r = recommend(self.src, model, self.result())
        self.assertIn("revert_commit is empty", model.asked[1])
        self.assertNotIn("INC-107", model.asked[0])
        self.assertEqual(r["suggested_decision"], "approve")
        self.assertEqual(recommend(self.src, Fake(GOOD, GOOD), self.result())["suggested_decision"], "send back")
        no = Fake(*[GOOD | {"revert_commit": self.sha}, yes | {"removes_cause": False}] * 2)
        self.assertEqual(recommend(self.src, no, self.result())["suggested_decision"], "send back")


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def put(self, **rec):
        rec = {"action": "revert_change", "gates": {"a": True}, "change": {"patch": "P", "rollback": "R"}} | rec
        (self.folder / "approval_package.json").write_text(json.dumps({"recommendation": rec}))

    def test_approval_hands_over_the_patch_once(self):
        self.put()
        gate.decide(self.folder, "approve", "Harsh")
        self.assertEqual((self.folder / "change.patch").read_text(), "P")
        with self.assertRaises(gate.Closed):
            gate.decide(self.folder, "reject", "Harsh", "changed my mind")

    def test_what_the_gate_refuses(self):
        for rec, args, more in (({}, ("approve", " "), {}), ({}, ("apply", "H"), {}), ({}, ("reject", "H"), {}), ({}, ("send back", "H", " "), {}),
                                ({}, ("approve", "H"), {"seen": "another package"}), ({"action": "hold"}, ("approve", "H", "n"), {"override": True}),
                                ({"gates": {"a": False}}, ("approve", "H", "n"), {}), ({"gates": {"a": False}}, ("approve", "H"), {"override": True})):
            with self.subTest(args=args, more=more), self.assertRaises(gate.Closed):
                self.put(**rec)
                gate.decide(self.folder, *args, **more)
        self.assertFalse((self.folder / "decisions.jsonl").exists())
        self.assertFalse((self.folder / "change.patch").exists())

    def test_the_agent_never_decides(self):
        code = Path(gate.__file__).parent
        for p in code.glob("*.py"):
            if p.name not in {"gate.py", "desk.py"}:
                self.assertNotRegex(p.read_text(), r"\bdecide\(|git.{0,12}\bcommit\b.{0,5}-m|\"push\"", p.name)


if __name__ == "__main__":
    unittest.main()
