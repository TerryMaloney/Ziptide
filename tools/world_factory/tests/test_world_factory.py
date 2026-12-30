"""Tests for the Pilot 65 world factory. Run: python3 -m unittest discover -s tools/world_factory/tests -v"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))

from world_factory import save as SV  # noqa: E402
from world_factory import simulate as SIM  # noqa: E402
from world_factory import spatial as S  # noqa: E402
from world_factory.batch import build, synthetic_specs, world_hash  # noqa: E402
from world_factory.fixtures import BASE_SEED, BASE_SPEC, selftest  # noqa: E402
from world_factory.generate import finalize, generate  # noqa: E402
from world_factory.rng import Stream, fnv1a64, key_seed, splitmix64  # noqa: E402
from world_factory.spec import load_spec, validate_spec  # noqa: E402
from world_factory.validate import validate  # noqa: E402

SPECS = ROOT / "docs/production/world_factory/specs"


class RngTests(unittest.TestCase):
    def test_golden_vectors(self):
        vec = json.loads((ROOT / "docs/production/world_factory/contracts/rng_golden_vectors.json").read_text())
        for t, h in vec["fnv1a64"].items():
            self.assertEqual(format(fnv1a64(t), "016x"), h)
        st = Stream(65, "history", "eras")
        self.assertEqual([format(st.u64(), "016x") for _ in range(5)], vec["Stream(65,'history','eras') first 5 u64"])
        s, outs = 0, []
        for _ in range(3):
            s, o = splitmix64(s)
            outs.append(format(o, "016x"))
        self.assertEqual(outs, vec["splitmix64(0) first 3 outputs"])

    def test_streams_independent(self):
        a1 = Stream(1, "a").u64()
        b = Stream(1, "b")
        for _ in range(100):
            b.u64()
        self.assertEqual(Stream(1, "a").u64(), a1)


class GenerationTests(unittest.TestCase):
    def test_deterministic_and_seed_sensitive(self):
        spec, seed = synthetic_specs(3)[2]
        h1 = world_hash(build(spec, seed)[0])
        h2 = world_hash(build(spec, seed)[0])
        h3 = world_hash(build(spec, seed + 1)[0])
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)

    def test_optional_subsystem_does_not_shift_other_layers(self):
        spec = dict(BASE_SPEC, optionalSubsystems=["ambient_props"])
        with_props = finalize(generate(spec, BASE_SEED))
        without = finalize(generate(spec, BASE_SEED, disable=("ambient_props",)))
        self.assertIn("ambientProps", with_props)
        with_props.pop("ambientProps")
        self.assertEqual(with_props, without)

    def test_twenty_worlds_clean_after_repair(self):
        for spec, seed in synthetic_specs(20):
            w, raw, final, log = build(spec, seed)
            bad = [f for f in final if f["severity"] == "fail"]
            self.assertEqual(bad, [], f"{spec['worldId']} still fails: {bad[:3]}")

    def test_jobs_use_world_data_vocabulary(self):
        for spec, seed in synthetic_specs(10):
            w = build(spec, seed)[0]
            for j in w["jobs"]:
                for st in j["steps"]:
                    self.assertIn(st["verb"], {"GoToMarker", "DisableDrones", "Collect", "Deliver", "ShootTargets"})

    def test_no_earth_animals_and_ambient_dodges(self):
        for spec, seed in synthetic_specs(10):
            w = build(spec, seed)[0]
            for sp in w["species"]:
                self.assertFalse(sp["earthAnimal"])
                if sp["temperament"] == "ambient":
                    self.assertTrue(sp["dodgesAim"])


class FixtureTests(unittest.TestCase):
    def test_all_fixtures(self):
        res = selftest(ROOT)
        self.assertEqual(len(res), 19)
        for r in res:
            self.assertTrue(r["ok"], r)


class CanonTests(unittest.TestCase):
    def test_w001_import_is_read_only_and_labelled(self):
        src = ROOT / "docs/worldspecs/ToxicCity.spec.json"
        before = hashlib.sha256(src.read_bytes()).hexdigest()
        spec = load_spec(SPECS / "W001_toxic_venice.reference.json")
        w, raw, final, log = build(spec, 65, ROOT)
        self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(), before)
        for fid, rr in w["_anchorSnapshot"].items():
            f = next(x for x in w["footprints"] if x["id"] == fid)
            self.assertEqual(f["rect"], rr, fid)
        self.assertFalse([f for f in final if f["code"] == "canon_violation"])
        job = next(j for j in w["jobs"] if j["jobId"] == "ToxicCity_Contract")
        self.assertEqual({k: v for k, v in job.items() if k != "anchor"}, spec["anchors"]["jobs"][0])
        for key in ("settlements", "discoveries", "traces"):
            for x in w[key]:
                self.assertTrue(x.get("proposal"), (key, x.get("id")))

    def test_w002_and_hypotheticals_clean(self):
        for name in ("W002_dry_cistern.reference.json", "HX01_lantern_reef.hypothetical.json",
                     "HX02_cinder_orchard.hypothetical.json", "HX03_hollow_bell.hypothetical.json"):
            spec = load_spec(SPECS / name)
            w, raw, final, log = build(spec, 65, ROOT)
            self.assertEqual([f for f in final if f["severity"] == "fail"], [], name)

    def test_spec_rules(self):
        bad = dict(BASE_SPEC, canonStatus="hypothetical", worldId="W099")
        self.assertTrue(any("canon W### id" in e for e in validate_spec(bad)))
        bad2 = dict(BASE_SPEC, worldspecImport="/etc/passwd")
        self.assertTrue(validate_spec(bad2))


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.w = build(BASE_SPEC, BASE_SEED)[0]
        self.s0 = SIM.init_state(self.w)

    def test_daily_stepping_composes(self):
        a = SIM.advance(self.w, SIM.advance(self.w, self.s0, 10), 15)
        b = SIM.advance(self.w, self.s0, 25)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_macro_catch_up_close_to_daily(self):
        daily = copy.deepcopy(self.s0)
        cache = None
        for _ in range(300):
            SIM.step(self.w, daily, 1)
        macro = SIM.advance(self.w, self.s0, 300)
        self.assertEqual(daily["day"], macro["day"])
        for sid in daily["settlements"]:
            pd, pm = daily["settlements"][sid]["population"], macro["settlements"][sid]["population"]
            self.assertLess(abs(pd - pm) / max(pd, 1.0), 0.25, sid)
            self.assertEqual(SIM.band(daily["settlements"][sid]["prosperity"]), SIM.band(macro["settlements"][sid]["prosperity"]), sid)
        self.assertLess(macro["ops"], daily["ops"])

    def test_bounds_and_campaign_authority(self):
        w = copy.deepcopy(self.w)
        lock = w["utilities"][0]["id"]
        w["locks"] = [lock]
        start_status = self.s0["utilities"][lock]
        st = SIM.advance(w, self.s0, 1000)
        self.assertEqual(st["flags"], [])
        self.assertEqual(st["utilities"][lock], start_status)
        for r in w["resources"]:
            self.assertGreaterEqual(st["resources"][r["id"]], 0.0)
            self.assertLessEqual(st["resources"][r["id"]], r["capacity"] + 1e-9)
        for sp in w["species"]:
            self.assertGreaterEqual(st["species"][sp["id"]], 20.0)
        for s in w["settlements"]:
            self.assertGreaterEqual(st["settlements"][s["id"]]["population"], s["floorPopulation"] - 1e-6)
        self.assertLessEqual(len(st["events"]), SIM.EVENT_RING)

    def test_restore_changes_what_a_return_visit_shows(self):
        jobs = [j for j in self.w["jobs"] if j.get("restores")]
        self.assertTrue(jobs)
        base = SIM.advance(self.w, self.s0, 5)
        fixed = copy.deepcopy(base)
        for j in jobs:
            self.assertTrue(SIM.apply_flag(self.w, fixed, j["completionFlag"]))
            self.assertEqual(fixed["utilities"][j["restores"]], "online")
        later_fixed = SIM.advance(self.w, fixed, 40)
        later_not = SIM.advance(self.w, base, 40)
        self.assertNotEqual(json.dumps(later_fixed["settlements"], sort_keys=True),
                            json.dumps(later_not["settlements"], sort_keys=True))


class SaveTests(unittest.TestCase):
    def test_round_trip_and_newer_refused(self):
        w = build(BASE_SPEC, BASE_SEED)[0]
        st = SIM.advance(w, SIM.init_state(w), 12)
        sv = SV.make_save(w, st, [])
        loaded, sim, log = SV.load(json.loads(json.dumps(sv)), finalize(w))
        self.assertEqual(sim, json.loads(json.dumps(st)))
        future = dict(sv, schema="ziptide.world_save/9")
        with self.assertRaises(ValueError):
            SV.migrate(future)


class SpatialTests(unittest.TestCase):
    def test_motion_environment_matches_pr139_shape(self):
        fps = [{"id": "bld:a", "rect": S.rect(0, 0, 2, 4), "heightM": 3}]
        env = S.export_motion_environment(fps, allow={"bld:a": ["hand_r"]})
        self.assertEqual(set(env), {"floorY", "colliders"})
        c = env["colliders"][0]
        self.assertEqual(set(c), {"id", "min", "max", "allowJoints"})
        self.assertEqual(c["min"], [-1.0, 0.0, -2.0])
        self.assertEqual(c["max"], [1.0, 3.0, 2.0])

    def test_replan_avoids_box(self):
        fps = [{"id": "box", "rect": S.rect(0, 0, 4, 4)}]
        path = S.replan_path((-10, 0), (10, 0), fps, 0.3)
        self.assertIsNotNone(path)
        ag = {"id": "a", "class": "npc", "path": path, "speedMps": 1.0}
        self.assertFalse([f for f in S.check_moving([ag], fps) if f["code"] == "swept_collision"])


if __name__ == "__main__":
    unittest.main()
