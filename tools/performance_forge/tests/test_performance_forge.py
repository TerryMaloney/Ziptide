"""Tests for the Pilot 64 Performance Forge prototype. Isolated: not part of the shared CI gate set.

    python3 -m unittest discover -s tools/performance_forge/tests -v
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))

import motion_qa_check  # noqa: E402
from performance_forge import vec as V  # noqa: E402
from performance_forge.clip import Clip, ClipError  # noqa: E402
from performance_forge.interaction import (ContractError, load_library, load_objects, load_profiles,  # noqa: E402
                                           safe_rel, validate_object)
from performance_forge.report import load_thresholds, run_clip  # noqa: E402

BASE = TOOLS.parent / "docs" / "production" / "performance_forge"
FIX = BASE / "fixtures"
CON = BASE / "contracts"


def codes(findings, severities=("fail", "warn")):
    return sorted({f["code"] for f in findings if f["severity"] in severities})


class FixtureTests(unittest.TestCase):
    def test_every_fixture_behaves_as_expected(self):
        rows = motion_qa_check.run_selftest(FIX)
        self.assertGreaterEqual(len(rows), 21)
        bad = [r for r in rows if not r["ok"]]
        self.assertEqual(bad, [], "fixtures that changed behaviour")

    def test_positive_and_negative_fixtures_both_exist(self):
        verdicts = [json.loads((d / "expected.json").read_text())["verdict"] for d in FIX.iterdir() if d.is_dir()]
        self.assertGreaterEqual(verdicts.count("pass"), 6)
        self.assertGreaterEqual(verdicts.count("fail"), 12)

    def test_fixtures_are_reproducible(self):
        self.assertEqual(motion_qa_check.main(["verify-fixtures"]), 0)

    def test_dispatch_contacts_come_from_the_contract(self):
        report = run_clip(FIX / "06_dispatch_clean" / "clip.json")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["derivedContacts"], 17)
        roles = {i["role"] for i in report["inputs"]}
        self.assertEqual(roles, {"clip", "interaction_object", "action_library"})
        self.assertTrue(all(len(i["sha256"]) == 64 for i in report["inputs"]))

    def test_report_matches_the_visual_qa_shape(self):
        report = run_clip(FIX / "17_handoff_mismatch" / "clip.json")
        for key in ("verdict", "evidenceTier", "findings", "subjects", "inputs", "thresholds", "limits"):
            self.assertIn(key, report)
        self.assertEqual(report["evidenceTier"], "synthetic")
        self.assertTrue(report["thresholds"]["provisional"])
        self.assertTrue(report["visualQaBookmarks"], "failures should name frames for the visual check")
        self.assertEqual(report["subjects"], ["w001.dispatch.clerk"])

    def test_retarget_failure_is_a_contact_problem_not_a_reach_problem(self):
        report = run_clip(FIX / "07_dispatch_retarget_without_ik" / "clip.json")
        self.assertIn("missed_contact", codes(report["findings"]))
        self.assertNotIn("unreachable_grip", codes(report["findings"]))

    def test_jitter_is_acceleration_not_foot_slide(self):
        report = run_clip(FIX / "13_dispatch_jitter" / "clip.json")
        self.assertEqual(report["verdict"], "warn")
        self.assertNotIn("foot_slide", codes(report["findings"]))


class ThresholdTests(unittest.TestCase):
    def test_unknown_acceptance_key_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "acc.json"
            p.write_text(json.dumps({"schema": "ziptide.motion_acceptance/1", "thresholds": {"looksGood": 1}}))
            with self.assertRaises(ValueError):
                load_thresholds(p)

    def test_loosening_a_threshold_changes_the_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "acc.json"
            p.write_text(json.dumps({"schema": "ziptide.motion_acceptance/1", "thresholds": {"slideDriftM": 0.2}}))
            report = run_clip(FIX / "02_walk_foot_slide" / "clip.json", load_thresholds(p))
        self.assertEqual(report["verdict"], "pass")


class ClipValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((FIX / "01_walk_clean" / "clip.json").read_text())

    def test_missing_track_is_refused(self):
        d = copy.deepcopy(self.data)
        del d["tracks"]["head"]
        with self.assertRaises(ClipError):
            Clip(d)

    def test_contact_window_outside_clip_is_refused(self):
        d = copy.deepcopy(self.data)
        d["contacts"][0]["frames"] = [0, 999]
        with self.assertRaises(ClipError):
            Clip(d)

    def test_absolute_and_url_paths_are_refused(self):
        for bad in ("/etc/passwd", "C:\\x.json", "https://example.com/a.json"):
            with self.assertRaises(ContractError):
                safe_rel(FIX / "06_dispatch_clean" / "clip.json", bad)


class InteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = load_library(CON / "action_library.json")
        cls.prof = load_profiles(CON / "performer_profiles.json")
        cls.dispatch = load_objects(CON / "dispatch_station.interaction.json")[0]
        cls.trades = load_objects(CON / "trades.interactions.json")

    def check(self, obj, lib=None, prof=None):
        return codes(validate_object(obj, lib or self.lib, prof or self.prof), ("fail",))

    def test_all_examples_are_consistent(self):
        for obj in [self.dispatch] + self.trades:
            self.assertEqual(self.check(obj), [], obj["id"])

    def test_seven_trades_reuse_the_dispatch_verbs(self):
        used = {s["action"] for o in self.trades for s in o["routine"]["steps"]}
        self.assertEqual(len(self.trades), 7)
        self.assertTrue(used <= set(self.lib))

    def test_left_handed_short_clerk_needs_a_mirrored_station(self):
        prof = copy.deepcopy(self.prof)
        prof["humanoid_short"]["dominant"] = "hand_l"
        self.assertIn("unreachable_socket", self.check(self.dispatch, prof=prof))

    def test_one_armed_drone_cannot_load_crates(self):
        obj = copy.deepcopy(next(o for o in self.trades if o["id"] == "dock.crate_stack"))
        obj["slots"]["loader"]["profiles"].append("service_drone_one_arm")
        self.assertIn("missing_effector", self.check(obj))

    def test_powered_socket_needs_a_power_fail_branch(self):
        obj = copy.deepcopy(self.dispatch)
        del obj["events"]["power_fail"]
        self.assertIn("missing_power_fail_branch", self.check(obj))

    def test_taking_a_held_item_again_is_an_ownership_conflict(self):
        obj = copy.deepcopy(self.dispatch)
        obj["routine"]["steps"].insert(1, copy.deepcopy(obj["routine"]["steps"][0]))
        self.assertIn("ownership_conflict", self.check(obj))

    def test_long_uninterruptible_phase_breaks_the_response_budget(self):
        lib = copy.deepcopy(self.lib)
        next(p for p in lib["stamp"]["phases"] if p["id"] == "press")["durationS"] = [1.0, 2.0]
        self.assertIn("slow_interrupt_response", self.check(self.dispatch, lib=lib))

    def test_tool_without_dock_cannot_be_stowed_on_leave(self):
        obj = copy.deepcopy(self.dispatch)
        obj["tools"]["stamp"]["dock"] = "nowhere"
        self.assertIn("tool_without_dock", self.check(obj))

    def test_using_a_tool_nobody_fetched(self):
        obj = copy.deepcopy(next(o for o in self.trades if o["id"] == "repair.junction_panel"))
        obj["routine"]["steps"] = [s for s in obj["routine"]["steps"] if s["action"] != "fetch_tool"]
        found = self.check(obj)
        self.assertIn("tool_not_held", found)

    def test_unknown_verb(self):
        obj = copy.deepcopy(self.dispatch)
        obj["routine"]["steps"][0]["action"] = "juggle"
        self.assertIn("unknown_action", self.check(obj))

    def test_crouch_only_for_bodies_that_can(self):
        obj = copy.deepcopy(next(o for o in self.trades if o["id"] == "salvage.scrap_heap"))
        obj["slots"]["scrapper"]["profiles"].append("service_drone_one_arm")
        found = self.check(obj)
        self.assertTrue({"posture_unsupported", "missing_effector"} & set(found))


class VecTests(unittest.TestCase):
    def test_yaw_follows_unity_convention(self):
        p = V.rot_y((0.0, 0.0, 1.0), 90.0)
        self.assertAlmostEqual(p[0], 1.0)
        self.assertAlmostEqual(p[2], 0.0)


if __name__ == "__main__":
    unittest.main()
