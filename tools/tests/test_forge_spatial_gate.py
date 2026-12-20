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
from forge_spatial.geometry import Box, box_from_json, raycast_down  # noqa: E402
from forge_spatial.traversal import check_zipline  # noqa: E402


class Pilot26GeometryTests(unittest.TestCase):
    def test_inclined_floor_uses_real_surface(self):
        k = .5 ** .5
        b = box_from_json(dict(name="incline", center=(0, 0, 0), size=(4, .2, 4),
                               basis=[[1, 0, 0], [0, k, -k], [0, k, k]]))
        self.assertFalse(b.contains((0, 1, -1)))
        self.assertTrue(b.contains((0, 1, 1)))
        self.assertAlmostEqual(raycast_down([b], (0, 4, 1), 5)[0].point_y, 1+.1/k)
        self.assertIsNone(b.vertical_range((0, 0, 3)))

    def test_guided_ride_measures_the_handle_and_feet(self):
        z = dict(id="shuttle", cable=[[0, 2.6, 0], [4, 2.6, 0]], feet_path=[[0,0,0],[4,0,0]],
                 grip_height=1.22, release_distance=0, launch_floor="deck", landing_floor="deck",
                 fallback_route="walk")
        deck = Box("deck", (2, -.1, 0), (12, .2, 4))
        self.assertEqual([], check_zipline([deck], z))
        self.assertTrue(check_zipline([deck, Box("obstruction", (2,.75,0), (.2,.3,.3))], z))
        z["grip_height"] = 2.6
        self.assertTrue(check_zipline([deck], z))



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


def _by_subject(reports):
    return {r.subject: r for r in reports}


class TraversalTests(unittest.TestCase):
    def setUp(self):
        self.r = _by_subject(suites.run_all(fixtures.toxic_city_zipline()))

    def test_sagging_cable_hits_midspan_shack_for_tall_rider(self):
        hits = [f for f in self.r["zip_bad"].findings if f.check == "traversal.rider_clearance"]
        self.assertTrue(any(f.details["blocker"] == "Shack_Midspan" and f.severity == "critical" for f in hits))
        self.assertTrue(any(f.check == "traversal.fallback_route" for f in self.r["zip_bad"].findings))

    def test_control_line_and_wall_pass(self):
        self.assertEqual(self.r["zip_ok"].status, "pass")
        self.assertEqual(self.r["wall_ok"].status, "pass")

    def test_shallow_topout_is_critical(self):
        f = [f for f in self.r["wall_bad"].findings if f.check == "traversal.crest_stability"]
        self.assertEqual(f[0].severity, "critical")


class InteriorTests(unittest.TestCase):
    def test_cockpit_fixture_reports_each_pilot25_symptom(self):
        rep = suites.run_all(fixtures.ship_interior())[0]
        checks = {f.check for f in rep.blocking}
        for c in ("interior.scale_vs_design", "interior.self_overlap", "interior.ramp_floor_intersection",
                  "interior.ramp_connectivity", "interior.corridor_width", "interior.seated_headroom",
                  "interior.door_clearance", "interior.collision_vs_visual"):
            self.assertIn(c, checks)

    def test_clean_room_passes(self):
        doc = {"schema": suites.SCHEMA, "interiors": [{
            "id": "clean", "design_dimensions": {"length": 6, "width": 4, "height": 2.6},
            "imported_dimensions": {"length": 6.1, "width": 4, "height": 2.6},
            "floors": [{"name": "Deck", "x0": 0, "x1": 6, "z0": 0, "z1": 4, "y": 0}],
            "ceilings": [{"name": "Ceil", "x0": 0, "x1": 6, "z0": 0, "z1": 4, "y": 2.6}],
            "furnishings": [{"name": "Table", "x0": 2.5, "x1": 3.5, "z0": 1.5, "z1": 2.5, "h": 0.8, "floor": "Deck"}],
            "stations": [{"name": "A", "floor": "Deck", "at": [0.5, 0, 0.5]},
                         {"name": "B", "floor": "Deck", "at": [5.5, 0, 3.5]}],
            "doors": [{"name": "Door", "width": 0.9, "height": 2.1}]}]}
        self.assertEqual(suites.run_all(doc)[0].status, "pass")


class InteractionTests(unittest.TestCase):
    def setUp(self):
        self.r = _by_subject(suites.run_all(fixtures.interactions()))

    def test_control_disappearing_after_use_is_caught(self):
        checks = {f.check for f in self.r["persistence"].findings}
        self.assertTrue({"interaction.control_disappears", "interaction.manager_lost",
                         "interaction.lost_reference", "interaction.detached"} <= checks)

    def test_backward_text_occlusion_grip_and_hud(self):
        self.assertEqual(self.r["WorldButton_Launch"].status, "pass")
        self.assertIn("interaction.ui_backward", {f.check for f in self.r["WorldButton_Back"].findings})
        self.assertEqual({f.check for f in self.r["Sign_Behind_Crate"].findings}, {"interaction.ui_occluded"})
        self.assertAlmostEqual(self.r["sword_blade"].measurements["grip_error_deg"], 180.0, places=0)
        self.assertEqual(self.r["arc_caster"].status, "pass")
        self.assertEqual(self.r["WristHUD"].status, "fail")


class CommittedFixturesTests(unittest.TestCase):
    def test_committed_json_matches_generator(self):
        d = ROOT / "docs" / "pilot26" / "fixtures"
        for name, fn in fixtures.ALL.items():
            self.assertEqual(json.loads((d / (name + ".json")).read_text()), json.loads(json.dumps(fn())), name)


if __name__ == "__main__":
    unittest.main()
