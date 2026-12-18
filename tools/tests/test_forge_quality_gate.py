"""Pilot 27 quality validators: every broken fixture is detected, every clean fixture passes, and
no report claims more evidence than its input supports."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from forge_quality import evidence, fixtures, runner  # noqa: E402
from forge_quality import humanscale as hs  # noqa: E402

GATE = ROOT / "tools" / "forge_quality_gate.py"


def _signatures(doc):
    got = set()
    for res in runner.run_document(doc):
        got |= set(res["blocking_signatures"])
    return got


class DetectionMatrixTests(unittest.TestCase):
    """The proof that each validator detects what it is for."""

    def test_every_fixture_matches_its_expected_signatures(self):
        for name, fn in fixtures.ALL.items():
            with self.subTest(fixture=name):
                self.assertEqual(_signatures(fn()), set(fixtures.EXPECTED[name]))

    def test_every_failing_fixture_has_a_passing_twin(self):
        for name in fixtures.ALL:
            if name.endswith("_failing"):
                self.assertIn(name.replace("_failing", "_passing"), fixtures.ALL)

    def test_selftest_command(self):
        r = subprocess.run([sys.executable, str(GATE), "selftest"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class EvidenceEnvelopeTests(unittest.TestCase):
    def test_fixture_cannot_claim_exported_scene(self):
        doc = fixtures.human_scale_failing()
        doc["provenance"]["verification_method"] = "exported_scene_analysis"
        self.assertEqual(evidence.method_for_document(doc), "synthetic_fixture")

    def test_scene_export_can_claim_less_never_more(self):
        doc = {"provenance": {"input_kind": "scene_export", "verification_method": "headset_telemetry"}}
        self.assertEqual(evidence.method_for_document(doc), "exported_scene_analysis")
        doc["provenance"]["verification_method"] = "static_source_analysis"
        self.assertEqual(evidence.method_for_document(doc), "static_source_analysis")

    def test_envelope_lists_everything_it_does_not_cover(self):
        res = runner.run_document(fixtures.human_scale_passing())[0]
        env = res["envelope"]
        self.assertEqual(env["verification_method"], "synthetic_fixture")
        self.assertIn("headset_telemetry", env["claims_not_covered"])
        self.assertIn("human_acceptance", env["claims_not_covered"])
        self.assertEqual(evidence.validate_envelope(env), [])
        self.assertFalse(evidence.can_close_headset_complaint(env))
        self.assertIn("tall_adult_equipped", env["player_configurations"])

    def test_build_methods_need_an_apk_hash(self):
        env = evidence.envelope("x", "headset_telemetry", remaining_uncertainty=["u"],
                                fingerprint={"content_fingerprint": "f" * 64, "base_commit": "a" * 40})
        self.assertTrue(any("APK sha256" in e for e in evidence.validate_envelope(env)))

    def test_tampered_claims_rejected(self):
        env = evidence.envelope("x", "unity_execution", remaining_uncertainty=["u"],
                                fingerprint={"content_fingerprint": "f" * 64, "base_commit": "a" * 40})
        env["claims_not_covered"] = []
        self.assertTrue(evidence.validate_envelope(env))
        env = evidence.envelope("x", "unity_execution", remaining_uncertainty=[])
        errs = evidence.validate_envelope(env)
        self.assertTrue(any("source commit" in e for e in errs))
        self.assertTrue(any("remaining_uncertainty" in e for e in errs))

    def test_only_human_acceptance_closes_a_headset_complaint(self):
        for m in evidence.METHODS:
            env = evidence.envelope("x", m, remaining_uncertainty=["u"],
                                    doc={"provenance": {"build": {"apk_sha256": "b" * 64, "build_id": "1"}}},
                                    fingerprint={"content_fingerprint": "f" * 64, "base_commit": "a" * 40})
            self.assertEqual(evidence.can_close_headset_complaint(env), m == "human_acceptance", m)


class HumanScaleTests(unittest.TestCase):
    def test_provisional_gate_rule_is_minor_but_body_fit_is_critical(self):
        reps = [r for r in hs.run(fixtures.human_scale_failing()) if r.subject == "Skiff_BoardingGate"]
        sev = {(f.signature, f.severity) for f in reps[0].findings}
        self.assertIn(("HS_OPENING_NARROW", "minor"), sev)
        self.assertIn(("HS_BODY_BLOCKED", "critical"), sev)

    def test_gate_rule_is_independently_configurable(self):
        doc = fixtures.human_scale_failing()
        doc["rules"] = {"small_vehicle_gate": {"door_width": 0.7, "door_height": 1.8, "provisional": False}}
        reps = [r for r in hs.run(doc) if r.subject == "Skiff_BoardingGate"]
        sigs = {f.signature for f in reps[0].findings}
        self.assertNotIn("HS_OPENING_NARROW", sigs)
        # the interior door still uses the Forge rule
        door = [r for r in hs.run(doc) if r.subject == "MK2_CrewDoor"][0]
        self.assertIn("HS_OPENING_NARROW", door.signatures())

    def test_width_is_measured_from_colliders_when_not_given(self):
        doc = fixtures.human_scale_passing()
        del doc["human_scale"]["doors"][0]["clear_width"]
        rep = [r for r in hs.run(doc) if r.subject == "MK2_CrewDoor"][0]
        self.assertAlmostEqual(rep.measurements["clear_width"], 2.6, places=2)
        self.assertEqual(rep.measurements["width_source"], "from colliders")

    def test_profile_override_changes_the_result(self):
        doc = fixtures.human_scale_passing()
        doc["human_scale"]["profiles"] = ["average_adult"]
        doc["player_profiles"] = [{"id": "average_adult", "arm_reach": 0.30}]
        rep = [r for r in hs.run(doc) if r.subject == "Helm_Throttle"][0]
        self.assertIn("HS_CONTROL_UNREACHABLE", rep.signatures())

    def test_equipment_only_failure(self):
        rep = [r for r in hs.run(fixtures.human_scale_failing()) if r.subject == "MK2_SpineCorridor"][0]
        f = [f for f in rep.findings if f.signature == "HS_EQUIPMENT_INTERFERENCE"][0]
        self.assertEqual(f.details["profile"], "tall_adult_equipped")

    def test_check_command_writes_envelope(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "hs.json"
            src.write_text(json.dumps(fixtures.human_scale_failing()))
            out = Path(d) / "out.json"
            r = subprocess.run([sys.executable, str(GATE), "check", str(src), "--json-out", str(out), "--quiet"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            data = json.loads(out.read_text())
            env = data["results"][0]["envelope"]
            self.assertIn(str(src), env["input_hashes"])
            r2 = subprocess.run([sys.executable, str(GATE), "envelope-check", str(out)], capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, r2.stdout)


if __name__ == "__main__":
    unittest.main()
