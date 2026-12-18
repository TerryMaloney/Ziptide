"""Forge V2 spatial checks: each fixture fails for the reason its Pilot 25 defect names."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from forge_spatial import fixtures, suites  # noqa: E402
from forge_spatial import vehicle as v  # noqa: E402
from forge_spatial.geometry import Box  # noqa: E402


def _checks(reports, policy=None):
    out = set()
    for r in reports:
        for f in r.findings:
            if f.severity in ("critical", "major") and (policy is None or f.details.get("policy") == policy):
                out.add(f.check)
    return out


class VehicleLaunchTests(unittest.TestCase):
    def setUp(self):
        self.doc = fixtures.toxic_city_canal_edge()
        self.reports = suites.run_vehicle_suite(self.doc)

    def test_legacy_probe_ratchets_onto_roofs(self):
        m = self.reports[0].measurements["legacy_only"]
        self.assertGreater(m["max_state_y"], 10.0)
        self.assertIn("vehicle.vertical_step", _checks(self.reports, "legacy_only"))
        self.assertIn("vehicle.stranded_height", _checks(self.reports, "legacy_only"))

    def test_safety_snap_leaves_two_position_authorities(self):
        m = self.reports[0].measurements["main_legacy_plus_safety"]
        self.assertLess(m["max_transform_y"], 1.0)
        self.assertGreater(m["max_desync_m"], 5.0)
        self.assertGreater(m["recover_events"], 10)
        self.assertTrue({"vehicle.authority_desync", "vehicle.rider_detached"}
                        <= _checks(self.reports, "main_legacy_plus_safety"))

    def test_supported_probe_stays_on_water(self):
        m = self.reports[0].measurements["supported"]
        self.assertLess(m["max_state_y"], 0.5)
        self.assertEqual(_checks(self.reports, "supported"), set())

    def test_causeway_blocks_the_canal_loop(self):
        self.assertIn("vehicle.route_clearance", _checks(self.reports))

    def test_probe_window_rule_matches_unity_start_inside(self):
        roof = Box("roof", (0, 1.5, 0), (4, 3, 4))
        self.assertTrue(v.probe_legacy([roof], (0, 0.2, 0), 0.2).ok)          # origin 4.2 > top 3
        self.assertFalse(v.probe_legacy([Box("tall", (0, 3, 0), (4, 6, 4))], (0, 0.2, 0), 0.2).ok)


class GateCliTests(unittest.TestCase):
    def test_fixtures_write_and_check(self):
        with tempfile.TemporaryDirectory() as d:
            gate = str(ROOT / "tools" / "forge_spatial_gate.py")
            subprocess.run([sys.executable, gate, "fixtures", "--write", d], check=True, capture_output=True)
            out = Path(d) / "report.json"
            p = subprocess.run([sys.executable, gate, "check", str(Path(d) / "toxic_city_canal_edge.json"),
                                "--json-out", str(out), "--quiet"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            rep = json.loads(out.read_text())["reports"][0]
            self.assertEqual(rep["evidence_tier"], "simulated")
            self.assertIn("real_headset_evidence", rep["claims_not_covered"])

    def test_wrong_schema_rejected(self):
        with self.assertRaises(ValueError):
            suites.run_all({"schema": "something.else"})


if __name__ == "__main__":
    unittest.main()
