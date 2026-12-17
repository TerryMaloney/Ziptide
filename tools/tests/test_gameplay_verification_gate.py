"""Tests for the gameplay verification checker (tools/gameplay_verification_gate.py).

Most of these try to get a PASS that was not earned: from static analysis, from a failed or
unlisted test, from a loose file, from the wrong run mode, from a record that grades itself.
Each must be refused or held at INCOMPLETE. No Unity needed: the NUnit files are synthetic.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.sax.saxutils import escape

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import gameplay_verification as gv  # noqa: E402
import gameplay_verification_gate as gate  # noqa: E402

LOGIC = "Ziptide.Tests.EditMode.GameplayVerificationLogicTests."
WORLD = "Ziptide.Tests.EditMode.GameplayVerificationWorldTests."
REPEAT_FIXTURE = LOGIC + "RepeatCompletion_OneTimeMission_PaysOnce"
ROUTE2_FIXTURE = WORLD + "MissionLogic_CompletesInSeededOrders"
STATIC_FIXTURE = WORLD + "PackSatisfiers_StaticRead"
ATTR = {'"': "&quot;"}


def record(scenario: str, world: str = "logic", kind: str = "measured_editmode", metrics=None, incomplete=None,
           **extra) -> dict:
    data = {"schema": gv.core.EVIDENCE_SCHEMA, "scenario": scenario, "world": world, "kind": kind,
            "subject": "test", "seed": "20261217", "metrics": metrics or {}, "incomplete": incomplete or {},
            "notes": []}
    data.update(extra)
    return data


def repeat_ok(**over) -> dict:
    m = {"firstCompletionPaid": True, "repeatCompletionSurplus": 0, "receipts": 1}
    m.update(over)
    return record("GV-REPEAT-01", metrics=m)


def route2(world: str, **over) -> dict:
    m = {"seededOrders": 24, "ordersCompleted": 24, "completionEventsPerOrderMax": 1, "unsupportedStepKinds": 0}
    m.update(over)
    return record("GV-ROUTE-02", world=world, metrics=m)


def nunit(cases: list[tuple[str, str, list]], testmode: str | None = "editmode", twice: bool = True) -> str:
    """cases: (fullname, result, [record dicts or raw lines])."""
    out = []
    for fullname, result, recs in cases:
        lines = []
        for r in recs:
            line = r if isinstance(r, str) else gv.core.LINE_PREFIX + json.dumps(r)
            # Fixtures print to TestContext.Out and Debug.Log, so real output carries each line twice.
            lines += [line, line] if twice else [line]
        name = fullname.rsplit(".", 1)[-1]
        out.append(f'<test-case name="{escape(name, ATTR)}" fullname="{escape(fullname, ATTR)}" result="{result}">'
                   f"<output><![CDATA[{chr(10).join(lines)}]]></output></test-case>")
    mode = f' testmode="{testmode}"' if testmode else ""
    return f'<?xml version="1.0"?><test-run id="2"{mode} result="Passed"><test-suite>{"".join(out)}</test-suite></test-run>'


class Base(unittest.TestCase):
    def setUp(self):
        self.contracts = gv.load_contracts()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, text: str) -> Path:
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p

    def judge(self, xml: str | None = None, name="editmode-results.xml", jsonl: str | None = None, contracts=None):
        recs = []
        if xml is not None:
            recs += gv.read_nunit([self.write(name, xml)])
        if jsonl is not None:
            recs += gv.read_jsonl([self.write("static.jsonl", jsonl)])
        return gv.judge(recs, contracts or self.contracts)

    @staticmethod
    def verdict(verdicts, scenario, world="logic"):
        return next(v for v in verdicts if v.scenario == scenario and v.world == world)


class ContractLibraryTests(Base):
    def test_real_library_is_sound(self):
        self.assertEqual(gv.check_contracts(self.contracts), [])

    def test_every_area_and_both_worlds_are_covered(self):
        areas = {a["id"] for a in self.contracts["areas"]}
        self.assertEqual(len(areas), 10)
        self.assertEqual(set(self.contracts["worlds"]), {"W001", "W002"})
        self.assertEqual(self.contracts["worlds"]["W001"]["name"], "Toxic City")
        self.assertEqual(self.contracts["worlds"]["W002"]["name"], "Dry Cistern")

    def test_no_scenario_accepts_an_unmeasured_kind(self):
        for s in self.contracts["scenarios"]:
            self.assertFalse(set(s["acceptedKinds"]) & {"static_analysis", "design_intent"}, s["id"])

    def tampered(self, mutate) -> list[str]:
        data = copy.deepcopy(self.contracts)
        mutate(data)
        return gv.check_contracts(data)

    def scenario(self, data, sid):
        return next(s for s in data["scenarios"] if s["id"] == sid)

    def test_static_analysis_cannot_be_made_acceptable(self):
        errs = self.tampered(lambda d: self.scenario(d, "GV-ROUTE-03")["acceptedKinds"].append("static_analysis"))
        self.assertTrue(any("static_analysis can never satisfy" in e for e in errs), errs)

    def test_invented_fixture_is_caught(self):
        errs = self.tampered(lambda d: self.scenario(d, "GV-VEH-01")["fixtures"].append(
            "Ziptide.Tests.PlayMode.VehicleTests.Abandon_AndRecall"))
        self.assertTrue(any("not a test method" in e for e in errs), errs)

    def test_fixture_from_another_scenario_class_must_name_the_scenario(self):
        # A real test that never prints this scenario cannot be listed as its fixture.
        errs = self.tampered(lambda d: self.scenario(d, "GV-VEH-01")["fixtures"].append(
            "Ziptide.Tests.EditMode.MissionResumeTests.ResumeMission_AfterReload"))
        self.assertTrue(errs)

    def test_unknown_forge_metric_is_caught(self):
        errs = self.tampered(lambda d: self.scenario(d, "GV-ROUTE-03")["forge"].append(
            {"area": "navigation", "metric": "funFactor", "from": "softlockStates"}))
        self.assertTrue(any("not in the Forge library" in e for e in errs), errs)

    def test_editmode_only_scenario_cannot_feed_forge(self):
        def mutate(d):
            s = self.scenario(d, "GV-REPEAT-01")
            s["acceptedKinds"] = ["measured_editmode"]
            s["forge"] = [{"area": "navigation", "metric": "unreachableGoals", "from": "receipts"}]
        errs = self.tampered(mutate)
        self.assertTrue(any("scene-level" in e for e in errs), errs)

    def test_uncovered_scenario_must_say_why(self):
        errs = self.tampered(lambda d: self.scenario(d, "GV-VEH-01").pop("notCoveredBecause"))
        self.assertTrue(any("notCoveredBecause" in e for e in errs), errs)

    def test_bad_requirement_shapes_are_caught(self):
        def mutate(d):
            reqs = self.scenario(d, "GV-REPEAT-01")["requirements"]
            reqs.append({"metric": "receipts", "op": "~=", "value": 1})
            reqs.append({"metric": "receipts", "op": ">=", "value": True})
            reqs.append({"metric": "receipts", "op": "==", "value": 1, "ref": "receipts"})
        errs = self.tampered(mutate)
        self.assertEqual(len(errs), 3, errs)

    def test_duplicate_ids_and_orphan_areas_are_caught(self):
        def mutate(d):
            d["scenarios"].append(copy.deepcopy(d["scenarios"][0]))
            d["scenarios"] = [s for s in d["scenarios"] if s["area"] != "vehicle_recovery"]
        errs = self.tampered(mutate)
        self.assertTrue(any("duplicate id" in e for e in errs), errs)
        self.assertTrue(any("vehicle_recovery has no scenario" in e for e in errs), errs)

    def test_cli_check_passes_on_the_real_library(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(gate.main(["check"]), 0)
        self.assertIn("GAMEPLAY_VERIFICATION_CONTRACTS: pass", buf.getvalue())


class VerdictTests(Base):
    def test_measured_passing_fixture_passes(self):
        v = self.verdict(self.judge(nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok()])]))[0], "GV-REPEAT-01")
        self.assertEqual(v.status, "PASS", v.reasons)

    def test_duplicate_output_lines_are_one_record(self):
        verdicts, refused = self.judge(nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok()])], twice=True))
        self.assertEqual(len(self.verdict(verdicts, "GV-REPEAT-01").measured), 1)
        self.assertEqual(refused, [])

    def test_measured_failure_fails_with_the_number(self):
        v = self.verdict(self.judge(nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok(repeatCompletionSurplus=40, receipts=2)])]))[0],
                         "GV-REPEAT-01")
        self.assertEqual(v.status, "FAIL")
        self.assertTrue(any("repeatCompletionSurplus is 40" in r for r in v.reasons), v.reasons)

    def test_no_evidence_is_incomplete_not_pass(self):
        verdicts, _ = self.judge(nunit([]))
        self.assertTrue(all(v.status == "INCOMPLETE" for v in verdicts))

    def test_ref_requirement_compares_two_measurements(self):
        xml = nunit([(ROUTE2_FIXTURE + '("W001","ToxicCity")', "Passed", [route2("W001", ordersCompleted=23)]),
                     (ROUTE2_FIXTURE + '("W002","W002_DryCistern")', "Passed", [route2("W002")])])
        verdicts, refused = self.judge(xml)
        self.assertEqual(refused, [])
        self.assertEqual(self.verdict(verdicts, "GV-ROUTE-02", "W001").status, "FAIL")
        self.assertEqual(self.verdict(verdicts, "GV-ROUTE-02", "W002").status, "PASS")

    def test_metric_declared_incomplete_is_incomplete(self):
        rec = record("GV-REPEAT-01", metrics={"receipts": 1}, incomplete={"repeatCompletionSurplus": "ledger unreadable"})
        v = self.verdict(self.judge(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))[0], "GV-REPEAT-01")
        self.assertEqual(v.status, "INCOMPLETE")
        self.assertTrue(any("ledger unreadable" in r for r in v.reasons))

    def test_missing_metric_is_incomplete(self):
        rec = record("GV-REPEAT-01", metrics={"receipts": 1})
        v = self.verdict(self.judge(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))[0], "GV-REPEAT-01")
        self.assertEqual(v.status, "INCOMPLETE")

    def test_disagreeing_runs_are_a_conflict(self):
        a = nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok()])])
        b = nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok(repeatCompletionSurplus=40)])])
        recs = gv.read_nunit([self.write("editmode-a.xml", a), self.write("editmode-b.xml", b)])
        v = self.verdict(gv.judge(recs, self.contracts)[0], "GV-REPEAT-01")
        self.assertEqual(v.status, "CONFLICT")

    def test_identical_reruns_agree(self):
        a = nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok()])])
        recs = gv.read_nunit([self.write("editmode-a.xml", a), self.write("editmode-b.xml", a)])
        self.assertEqual(self.verdict(gv.judge(recs, self.contracts)[0], "GV-REPEAT-01").status, "PASS")


class FakePassTests(Base):
    """Every route to a PASS that was not measured by a passing, listed Unity test."""

    def refused_for(self, xml=None, name="editmode-results.xml", jsonl=None, scenario="GV-REPEAT-01", world="logic"):
        verdicts, refused = self.judge(xml, name=name, jsonl=jsonl)
        self.assertNotEqual(self.verdict(verdicts, scenario, world).status, "PASS")
        return [r.reason for r in refused]

    def test_failed_test_output_is_not_evidence(self):
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Failed", [repeat_ok()])]))
        self.assertTrue(any("did not pass" in r for r in reasons), reasons)

    def test_skipped_test_output_is_not_evidence(self):
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Skipped", [repeat_ok()])]))
        self.assertTrue(any("did not pass" in r for r in reasons), reasons)

    def test_unlisted_test_cannot_print_evidence(self):
        reasons = self.refused_for(nunit([("Ziptide.Tests.EditMode.SomeOtherTests.Prints", "Passed", [repeat_ok()])]))
        self.assertTrue(any("not a fixture of GV-REPEAT-01" in r for r in reasons), reasons)

    def test_prefix_lookalike_test_name_is_not_the_fixture(self):
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE + "_Fake", "Passed", [repeat_ok()])]))
        self.assertTrue(any("not a fixture" in r for r in reasons), reasons)

    def test_fixture_cannot_vouch_for_a_different_scenario(self):
        rec = record("GV-ABIL-03", metrics={"swaps": 48, "staleEffects": 0})
        verdicts, refused = self.judge(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))
        self.assertEqual(self.verdict(verdicts, "GV-ABIL-03").status, "INCOMPLETE")
        self.assertTrue(refused)

    def test_measured_record_from_a_loose_file_is_refused(self):
        reasons = self.refused_for(jsonl=json.dumps(repeat_ok()))
        self.assertTrue(any("not a loose file" in r for r in reasons), reasons)

    def test_static_analysis_never_passes(self):
        rec = record("GV-REPEAT-01", kind="static_analysis",
                     metrics={"repeatCompletionSurplus": 0, "receipts": 1})
        verdicts, refused = self.judge(jsonl=json.dumps(rec))
        v = self.verdict(verdicts, "GV-REPEAT-01")
        self.assertEqual(v.status, "INCOMPLETE")
        self.assertEqual([r.kind for r in v.unmeasured], ["static_analysis"])
        self.assertTrue(any("cannot pass" in r for r in v.reasons))

    def test_design_intent_never_passes_even_from_a_listed_test(self):
        rec = record("GV-REPEAT-01", kind="design_intent", metrics={"repeatCompletionSurplus": 0, "receipts": 1})
        v = self.verdict(self.judge(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))[0], "GV-REPEAT-01")
        self.assertEqual(v.status, "INCOMPLETE")

    def test_real_static_fixture_shows_but_does_not_pass(self):
        rec = record("GV-ROUTE-03", world="W001", kind="static_analysis",
                     metrics={"goalReachable": True, "softlockStates": 0, "unreachableObjectives": 0})
        verdicts, refused = self.judge(nunit([(STATIC_FIXTURE + '("W001","ToxicCity")', "Passed", [rec])]))
        self.assertEqual(refused, [])
        self.assertEqual(self.verdict(verdicts, "GV-ROUTE-03", "W001").status, "INCOMPLETE")

    def test_editmode_run_cannot_claim_playmode(self):
        rec = repeat_ok()
        rec["kind"] = "measured_playmode"
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])], testmode="editmode"))
        self.assertTrue(any("came from a editmode run" in r for r in reasons), reasons)

    def test_filename_decides_mode_when_the_file_does_not(self):
        rec = repeat_ok()
        rec["kind"] = "measured_playmode"
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])], testmode=None), name="editmode-results.xml")
        self.assertTrue(any("editmode run" in r for r in reasons), reasons)

    def test_unknown_run_mode_is_refused(self):
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok()])], testmode=None), name="results.xml")
        self.assertTrue(any("EditMode or PlayMode" in r for r in reasons), reasons)

    def test_headset_kind_has_no_intake(self):
        rec = repeat_ok()
        rec["kind"] = "measured_headset"
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))
        self.assertTrue(any("no intake" in r for r in reasons), reasons)

    def test_editmode_is_not_enough_for_a_scene_scenario(self):
        rec = record("GV-ROUTE-03", world="W001", metrics={"goalReachable": True, "softlockStates": 0, "unreachableObjectives": 0})
        contracts = copy.deepcopy(self.contracts)
        # Even if someone lists an EditMode test as a fixture, the scenario still wants PlayMode or a headset.
        next(s for s in contracts["scenarios"] if s["id"] == "GV-ROUTE-03")["fixtures"] = [REPEAT_FIXTURE]
        recs = gv.read_nunit([self.write("editmode-results.xml", nunit([(REPEAT_FIXTURE, "Passed", [rec])]))])
        v = self.verdict(gv.judge(recs, contracts)[0], "GV-ROUTE-03", "W001")
        self.assertEqual(v.status, "INCOMPLETE")
        self.assertTrue(any("not enough" in r for r in v.reasons), v.reasons)

    def test_record_that_grades_itself_is_refused(self):
        for key in ("pass", "verdict", "status", "ok"):
            rec = repeat_ok()
            rec[key] = True
            reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))
            self.assertTrue(any("grade itself" in r for r in reasons), (key, reasons))

    def test_wrong_world_is_refused(self):
        rec = repeat_ok()
        rec["world"] = "W001"
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))
        self.assertTrue(any("logic scenario" in r for r in reasons), reasons)

    def test_world_the_scenario_does_not_cover_is_refused(self):
        xml = nunit([(ROUTE2_FIXTURE + '("W003","X")', "Passed", [route2("W003")])])
        verdicts, refused = self.judge(xml)
        self.assertTrue(any("does not cover world W003" in r.reason for r in refused))

    def test_true_is_not_one(self):
        v = self.verdict(self.judge(nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok(receipts=True)])]))[0], "GV-REPEAT-01")
        self.assertEqual(v.status, "FAIL")

    def test_zero_is_not_false(self):
        rec = record("GV-ROUTE-01", metrics={"plantedTraps": 5, "plantedTrapsMissed": 0,
                                               "falseAlarmsOnCleanRoutes": 0, "searchTruncated": 0})
        xml = nunit([(LOGIC + "RouteSearch_FindsEveryPlantedTrap", "Passed", [rec])])
        self.assertEqual(self.verdict(self.judge(xml)[0], "GV-ROUTE-01").status, "FAIL")

    def test_text_and_non_finite_metrics_are_refused(self):
        bad_text = repeat_ok(receipts="1")
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [bad_text])]))
        self.assertTrue(any("finite numbers" in r for r in reasons), reasons)
        line = gv.core.LINE_PREFIX + json.dumps(repeat_ok()).replace('"receipts": 1', '"receipts": NaN')
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [line])]))
        self.assertTrue(any("unreadable" in r for r in reasons), reasons)

    def test_metric_both_measured_and_incomplete_is_refused(self):
        rec = repeat_ok()
        rec["incomplete"] = {"receipts": "not really"}
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))
        self.assertTrue(any("both measured and incomplete" in r for r in reasons), reasons)

    def test_wrong_schema_is_refused(self):
        rec = repeat_ok()
        rec["schema"] = "ziptide.gameplay_evidence/0"
        reasons = self.refused_for(nunit([(REPEAT_FIXTURE, "Passed", [rec])]))
        self.assertTrue(any("schema" in r for r in reasons), reasons)

    def test_unknown_scenario_is_refused(self):
        _, refused = self.judge(nunit([(REPEAT_FIXTURE, "Passed", [record("GV-FUN-01")])]))
        self.assertTrue(any("unknown scenario" in r.reason for r in refused))

    def test_record_outside_a_test_case_is_ignored(self):
        xml = (f'<?xml version="1.0"?><test-run testmode="editmode"><output><![CDATA['
               f'{gv.core.LINE_PREFIX}{json.dumps(repeat_ok())}]]></output></test-run>')
        verdicts, _ = self.judge(xml)
        self.assertEqual(self.verdict(verdicts, "GV-REPEAT-01").status, "INCOMPLETE")

    def test_require_pass_exits_two_when_anything_is_short(self):
        path = self.write("editmode-results.xml", nunit([(REPEAT_FIXTURE, "Passed", [repeat_ok()])]))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gate.main(["report", "--nunit", str(path), "--require-pass"]), 2)
            self.assertEqual(gate.main(["report", "--nunit", str(path)]), 0)

    def test_unreadable_file_exits_one(self):
        path = self.write("editmode-results.xml", "<not xml")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(gate.main(["report", "--nunit", str(path)]), 1)


class ForgeMetricsTests(Base):
    def playmode_contracts(self):
        contracts = copy.deepcopy(self.contracts)
        s = next(s for s in contracts["scenarios"] if s["id"] == "GV-ROUTE-03")
        s["fixtures"] = ["Ziptide.Tests.PlayMode.WorldRouteTests.Walk"]
        return contracts

    def test_playmode_measurement_reaches_forge_with_library_names(self):
        contracts = self.playmode_contracts()
        rec = record("GV-ROUTE-03", world="W001", kind="measured_playmode",
                     metrics={"goalReachable": True, "softlockStates": 0, "unreachableObjectives": 0})
        xml = nunit([("Ziptide.Tests.PlayMode.WorldRouteTests.Walk", "Passed", [rec])], testmode="playmode")
        recs = gv.read_nunit([self.write("playmode-results.xml", xml)])
        verdicts, _ = gv.judge(recs, contracts)
        out = gv.forge_metrics(verdicts, contracts, "W001")
        self.assertEqual(out["schema"], "ziptide.gameplay_forge_metrics/1")
        names = {(m["area"], m["metric"]) for m in out["metrics"]}
        self.assertEqual(names, {("interaction_recovery", "softlockStates"), ("navigation", "unreachableGoals")})
        library = gv.core._forge_library()
        for area, metric in names:
            self.assertIn(metric, library[area])
        self.assertEqual(gv.forge_metrics(verdicts, contracts, "W002")["metrics"], [])

    def test_editmode_and_static_never_reach_forge(self):
        rec = record("GV-ROUTE-03", world="W001", kind="static_analysis",
                     metrics={"goalReachable": True, "softlockStates": 0, "unreachableObjectives": 0})
        xml = nunit([(STATIC_FIXTURE + '("W001","ToxicCity")', "Passed", [rec]),
                     (ROUTE2_FIXTURE + '("W001","ToxicCity")', "Passed", [route2("W001")])])
        verdicts, _ = self.judge(xml)
        self.assertEqual(gv.forge_metrics(verdicts, self.contracts, "W001")["metrics"], [])


if __name__ == "__main__":
    unittest.main()
