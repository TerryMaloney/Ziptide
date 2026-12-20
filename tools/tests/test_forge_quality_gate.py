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

from forge_quality import evidence, fixtures, fixtures_evidence, runner  # noqa: E402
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
        prov = {"build": {"apk_sha256": "b" * 64, "build_id": "1"},
                "scene_hashes": {"Assets/Ziptide/Scenes/ToxicCity.unity": "c" * 64},
                "acceptance": {"accepted_by": "Terry", "accepted_at": "2026-12-19T18:00:00Z",
                               "complaints": ["skiff-wall-clip"], "build_id": "1"}}
        for m in evidence.METHODS:
            env = evidence.envelope("x", m, remaining_uncertainty=["u"], doc={"provenance": prov},
                                    input_kind=evidence.KIND_FOR_METHOD[m],
                                    fingerprint={"content_fingerprint": "f" * 64, "base_commit": "a" * 40})
            self.assertEqual(evidence.validate_envelope(env), [], m)
            self.assertEqual(evidence.can_close_headset_complaint(env), m == "human_acceptance", m)
            self.assertEqual(evidence.can_close_headset_complaint(env, "skiff-wall-clip"),
                             m == "human_acceptance", m)
            self.assertFalse(evidence.can_close_headset_complaint(env, "hud-false-open"), m)


class EvidenceFixtureTests(unittest.TestCase):
    """Forge V2 evidence: every broken envelope is rejected for its own reason."""

    def test_each_broken_envelope_is_rejected_and_each_valid_one_accepted(self):
        for name in fixtures_evidence.ALL:
            self.assertEqual(fixtures_evidence.check(name), [], name)
        broken = [n for n, want in fixtures_evidence.EXPECTED.items() if want]
        self.assertGreaterEqual(len(broken), 10)

    def test_committed_evidence_fixtures_match_the_generator(self):
        d = ROOT / "docs" / "pilot27" / "fixtures" / "evidence"
        for name, fn in fixtures_evidence.ALL.items():
            self.assertEqual(json.loads((d / (name + ".json")).read_text()), fn(), name)
        self.assertEqual(json.loads((d / "EXPECTED.json").read_text()), fixtures_evidence.EXPECTED)

    def test_acceptance_closes_only_the_complaints_it_names(self):
        env = fixtures_evidence.valid_acceptance()
        self.assertTrue(evidence.can_close_headset_complaint(env, "FIXTURE-COMPLAINT"))
        self.assertFalse(evidence.can_close_headset_complaint(env, "another-complaint"))
        for name in fixtures_evidence.ALL:
            if name != "evidence_valid_acceptance":
                self.assertFalse(evidence.can_close_headset_complaint(fixtures_evidence.ALL[name]()), name)

    def test_every_fixture_report_envelope_is_valid_and_capped_at_its_kind(self):
        for name, fn in fixtures.ALL.items():
            doc = fn()
            kind = doc["provenance"]["input_kind"]
            # The GitHub-copy journey model is static source analysis: it must name a commit, which
            # the CLI takes from the repository it runs in.
            for res in runner.run_document(doc, repo=ROOT):
                env = res["envelope"]
                self.assertEqual(evidence.validate_envelope(env), [], name)
                self.assertEqual(env["input_kind"], kind, name)
                self.assertEqual(env["verification_method"], evidence.INPUT_KIND_CEILING[kind], name)
            if kind == "source":
                env = runner.run_document(doc)[0]["envelope"]
                self.assertTrue(any("source commit" in e for e in evidence.validate_envelope(env)), name)

    def test_envelope_check_cli_rejects_a_relabelled_fixture(self):
        d = ROOT / "docs" / "pilot27" / "fixtures" / "evidence"
        bad = subprocess.run([sys.executable, str(ROOT / "tools" / "forge_quality_gate.py"), "envelope-check",
                              str(d / "evidence_fixture_claims_headset.json")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("overstates its input", bad.stdout)
        ok = subprocess.run([sys.executable, str(ROOT / "tools" / "forge_quality_gate.py"), "envelope-check",
                             str(d / "evidence_valid_export.json")], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)


class CoverageMapTests(unittest.TestCase):
    """docs/pilot27/coverage_map.json: Pilot 25 complaints against Pilot 27 detection."""

    def setUp(self):
        self.cov = json.loads((ROOT / "docs" / "pilot27" / "coverage_map.json").read_text())
        self.matrix = json.loads((ROOT / "docs" / "pilot26" / "acceptance_matrix.json").read_text())

    def test_every_matrix_complaint_is_mapped_once(self):
        ids = [r["defect_id"] for r in self.cov["rows"]]
        self.assertEqual(sorted(ids), sorted(r["defect_id"] for r in self.matrix["rows"]))
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_mapped_signature_is_caught_by_a_failing_fixture(self):
        caught = {s for sigs in fixtures.EXPECTED.values() for s in sigs}
        for r in self.cov["rows"]:
            for sig in r["pilot27_signatures"]:
                self.assertIn(sig, caught, r["defect_id"])

    def test_nothing_is_closed_or_overstated(self):
        for r in self.cov["rows"]:
            self.assertFalse(r["closes_complaint"], r["defect_id"])
            self.assertIn(r["highest_evidence_reached"], ("none", "synthetic_fixture", "static_source_analysis"),
                          r["defect_id"])
        for row in self.matrix["rows"]:
            self.assertNotIn(row["status"], ("passed_local", "passed", "accepted"), row["defect_id"])


class Pilot27LessonsTests(unittest.TestCase):
    """The Pilot 27 lesson inbox batch: well formed, no repeats of Pilot 26, checks that exist."""

    INBOX = ROOT / "docs" / "production" / "game_forge" / "lessons_inbox"

    def test_lessons_are_new_and_point_at_real_checks(self):
        batch = json.loads((self.INBOX / "claude_20261218_pilot27_lessons.json").read_text())
        earlier = json.loads((self.INBOX / "claude_20261218_pilot26_lessons.json").read_text())
        self.assertEqual(batch["schema"], earlier["schema"])
        lessons = batch["lessons"]
        self.assertTrue(1 <= len(lessons) <= 5)
        old_sigs = {l["defectSignature"] for l in earlier["lessons"]}
        old_ids = {l["id"] for l in earlier["lessons"]}
        for l in lessons:
            self.assertNotIn(l["defectSignature"], old_sigs)
            self.assertNotIn(l["id"], old_ids)
            self.assertEqual(l["status"], "proposed")
            path, _, name = l["automatedCheck"]["ref"].partition("::")
            cls, _, meth = name.partition(".")
            src = (ROOT / path).read_text()
            self.assertIn("class %s(" % cls, src, l["id"])
            self.assertIn("def %s(" % meth, src, l["id"])
        self.assertEqual(sorted(batch["attempts"][0]["defects"]), sorted(l["defectSignature"] for l in lessons))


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


class SkiffTests(unittest.TestCase):
    def setUp(self):
        from forge_quality import skiff
        import forge_spatial.vehicle as p26
        from forge_quality.common import box_from_json
        self.sk = skiff
        self.course = skiff.Course("canal", [box_from_json(c) for c in fixtures._canal()],
                                   p26.VehicleSpec("tide_skiff", hover_height=0.5), fixtures._DOCKS)

    def _check(self, ctl, start, script, dts=(1 / 36,)):
        ticks = self.sk.simulate(self.course, ctl, start, 0, script, dts)
        return self.sk.check_run({"name": "t", "ticks": ticks}, self.course.boxes, self.course.spec,
                                 self.sk.DEFAULT_LIMITS, self.course.docks)

    def test_legacy_authority_is_a_live_defect_water_authority_only_latent(self):
        script = [{"until": 1.0, "throttle": 0.2}]
        live = self._check(self.sk.Controller(height="legacy_ray"), (0, 0, 12), script)
        self.assertIn("SK_OVERHEAD_CAPTURE", live.signatures())
        latent = self._check(self.sk.Controller(), (0, 0, 12), script)
        self.assertEqual(latent.status, "pass")
        self.assertIn("SK_LEGACY_PROBE_LATENT", latent.signatures(blocking_only=False))
        self.assertNotIn("SK_OVERHEAD_CAPTURE", latent.signatures(blocking_only=False))

    def test_github_dismount_model_lands_on_the_bank_edge(self):
        import math
        p = self.sk.legacy_exit(self.course.boxes, (1.4, 0.5, 6.0), 0.0)
        self.assertIsNotNone(p)
        probs = self.sk.exit_problems(self.course.boxes, p, 0.0, self.sk.DEFAULT_LIMITS)
        self.assertIn("perch", probs)
        q = self.sk.validated_exit(self.course.boxes, (1.4, 0.5, 6.0), 0.0, 0.0, self.sk.DEFAULT_LIMITS)
        self.assertEqual(self.sk.exit_problems(self.course.boxes, q, 0.0, self.sk.DEFAULT_LIMITS), [])

    def test_unlabelled_authority_is_reported(self):
        doc = fixtures.skiff_passing()
        doc["skiff_runs"]["runs"] = doc["skiff_runs"]["runs"][:1]
        doc["skiff_runs"]["runs"][0]["ticks"][3]["authority"] = "mystery"
        rep = self.sk.run(doc)[0]
        self.assertIn("SK_AUTHORITY_UNLABELLED", rep.signatures(blocking_only=False))

    def test_frame_time_groups_compare_end_points(self):
        ctl = self.sk.Controller()
        runs = []
        for name, dts in (("a", (1 / 72,)), ("b", (1 / 72, 1 / 72, 1 / 72, 1 / 72, 0.1))):
            runs.append({"name": name, "dt_group": "g",
                         "ticks": self.sk.simulate(self.course, ctl, (0, 0, 14), 0, [{"until": 3, "throttle": 0.6}], dts)})
        self.assertEqual(self.sk.check_dt_groups(runs, self.sk.DEFAULT_LIMITS), [])


class ShipTests(unittest.TestCase):
    def setUp(self):
        from forge_quality import ship
        self.sh = ship

    def test_world_moving_flight_has_no_drift(self):
        """ShipFlightRuntime holds the ship still and moves the world; controls stay with the ship."""
        doc = fixtures.ship_passing()
        for run in doc["ship_runs"]["runs"]:
            for tk in run["ticks"]:
                offset = tk["ship_pos"]
                tk["ship_pos"] = [0.0, 0.0, 0.0]
                for cid in list(tk.get("controls", {})):
                    tk["controls"][cid] = [a - b for a, b in zip(tk["controls"][cid], offset)]
                if tk.get("rider"):
                    tk["rider"]["eye"] = [a - b for a, b in zip(tk["rider"]["eye"], offset)]
                for p in tk.get("passengers", []):
                    p["pos"] = [a - b for a, b in zip(p["pos"], offset)]
        sigs = {s for r in self.sh.run(doc) for s in r.signatures()}
        self.assertEqual(sigs, set())

    def test_dock_margin_is_major_and_contact_is_critical(self):
        doc = fixtures.ship_passing()
        world = doc["ship_runs"]["world_colliders"]
        for b in world:
            if b["name"].startswith("Gantry_Leg"):
                b["center"][0] = 2.6 if b["center"][0] > 0 else -2.6
        rep = self.sh.run(doc)[0]
        f = [f for f in rep.findings if f.signature == "SH_DOCK_CLEARANCE"][0]
        self.assertEqual(f.severity, "major")
        rep = self.sh.run(fixtures.ship_failing())[0]
        f = [f for f in rep.findings if f.signature == "SH_DOCK_CLEARANCE"][0]
        self.assertEqual(f.severity, "critical")

    def test_release_at_mode_change_is_a_drop(self):
        doc = fixtures.ship_passing()
        run = doc["ship_runs"]["runs"][0]
        for tk in run["ticks"]:
            if tk["mode"] == "flying":
                tk["helm"]["held"] = False
        rep = [r for r in self.sh.run(doc) if r.subject == "landed_to_flying"][0]
        f = [f for f in rep.findings if f.signature == "SH_HELM_DROPPED"][0]
        self.assertIn("landed to flying", f.message)


class TelemetryTests(unittest.TestCase):
    def test_log_lines_round_trip_to_the_same_findings(self):
        from forge_quality import skiff, telemetry
        doc = fixtures.skiff_failing()
        lines = []
        for r in doc["skiff_runs"]["runs"]:
            lines += ["12-18 10:00:00.000 I Unity: " + telemetry.skiff_line(r["name"], t) for t in r["ticks"]]
        lines.append("12-18 10:00:00.000 I Unity: ZIPTIDE: QTICK v=9 kind=skiff run=x t=0 pos=0,0,0")
        geometry = {k: v for k, v in doc.items() if k != "skiff_runs"}
        geometry["skiff_runs"] = {k: v for k, v in doc["skiff_runs"].items() if k != "runs"}
        geometry["provenance"] = {"input_kind": "scene_export", "source_commit": "abc"}
        out = telemetry.build(lines, geometry, "headset_log")
        self.assertEqual(out["provenance"]["telemetry_lines_skipped"], 1)
        self.assertEqual(evidence.method_for_document(out), "headset_telemetry")
        # dt groups live on the run, not in the log, so compare per-run signatures only
        want = {r.subject: r.signatures() for r in skiff.run(doc)}
        got = {r.subject: r.signatures() for r in skiff.run(out)}
        for name, sigs in got.items():
            self.assertEqual(sigs, want[name], name)

    def test_fixture_geometry_caps_telemetry(self):
        from forge_quality import telemetry
        doc = fixtures.skiff_passing()
        geometry = {"provenance": doc["provenance"], "skiff_runs": {"colliders": doc["skiff_runs"]["colliders"]}}
        line = telemetry.skiff_line("r", doc["skiff_runs"]["runs"][0]["ticks"][0])
        out = telemetry.build([line], geometry, "headset_log")
        self.assertEqual(evidence.method_for_document(out), "synthetic_fixture")


class JourneyTests(unittest.TestCase):
    def setUp(self):
        from forge_quality import fixtures_journey as fj
        from forge_quality import journey as jr
        self.fj, self.jr = fj, jr

    def _variant(self, name):
        return next(j for j in self.fj.journey_failing()["journey"] if j["id"] == "first_hour:" + name)

    def test_each_broken_copy_raises_its_own_defect(self):
        for j in self.fj.journey_failing()["journey"]:
            name = j["id"].split(":")[1]
            got = self.jr.check_journey(j).signatures()
            for sig in self.fj.VARIANT_EXPECTED[name]:
                self.assertIn(sig, got, name)

    def test_clean_route_only_has_recoverable_notes(self):
        rep = self.jr.check_journey(self.fj.journey_passing()["journey"][0])
        self.assertEqual(rep.blocking, [])
        self.assertTrue(all(f.signature == "JR_SAVE_INCONSISTENT" for f in rep.findings if f.severity == "minor"))

    def test_witness_path_names_the_step_that_caused_the_soft_lock(self):
        rep = self.jr.check_journey(self._variant("soft_lock"))
        lock = next(f for f in rep.findings if f.signature == "JR_SOFT_LOCK")
        self.assertEqual(lock.subject, "sell_paperweight")
        self.assertEqual(lock.details["path"][0], "new_game")
        self.assertIn("sell_paperweight", lock.details["path"])

    def test_autosave_after_an_accident_is_reported_as_item_loss(self):
        rep = self.jr.check_journey(self._variant("lost_in_canal"))
        loss = [f for f in rep.findings if f.signature == "JR_LOST_CRITICAL_ITEM"]
        self.assertEqual(len(loss), 1)
        self.assertEqual(loss[0].subject, "drop_key_in_canal")
        self.assertNotIn("JR_SOFT_LOCK", rep.signatures())

    def test_reward_replay_through_reload_is_separate_from_missing_latch(self):
        rep = self.jr.check_journey(self._variant("duplicate_reward"))
        hows = {f.subject: f.details["how"] for f in rep.findings if f.signature == "JR_DUPLICATE_REWARD"}
        self.assertEqual(hows, {"step restart_pumps": "no_latch", "step finish_contract": "reload_replay"})

    def test_items_kept_in_the_save_remove_the_reload_soft_lock(self):
        j = self._variant("reload_loses_items")
        self.assertIn("JR_RELOAD_SOFT_LOCK", self.jr.check_journey(j).signatures())
        j["persistence"]["items_on_reload"] = "all"
        self.assertNotIn("JR_RELOAD_SOFT_LOCK", self.jr.check_journey(j).signatures())

    def test_state_limit_is_reported_not_hidden(self):
        j = self.fj.journey_passing()["journey"][0]
        j["max_states"] = 5
        rep = self.jr.check_journey(j)
        self.assertTrue(rep.measurements["truncated"])
        self.assertIn("JR_STATE_LIMIT", rep.signatures(blocking_only=False))

    def test_one_way_room_is_a_trap(self):
        sec = {"entry": "A", "rooms": [{"id": "A", "purpose": "x"}, {"id": "B", "purpose": "y", "payoff": "z"}],
               "connections": [{"from": "A", "to": "B", "two_way": False}]}
        self.assertIn("RM_NO_RETURN", self.jr.check_rooms(sec).signatures())

    def test_github_model_is_static_source_analysis_only(self):
        doc = self.fj.journey_github_model()
        self.assertEqual(evidence.method_for_document(doc), "static_source_analysis")
        res = runner.run_document(doc)
        self.assertEqual(res[0]["envelope"]["verification_method"], "static_source_analysis")
        self.assertFalse(evidence.can_close_headset_complaint(res[0]["envelope"]))


class InterfaceTests(unittest.TestCase):
    from forge_quality import fixtures_interface as fi  # noqa: E402
    from forge_quality import interface as ui  # noqa: E402

    def _broken_one(self, element_id, **changes):
        doc = self.fi.interface_passing()
        for e in doc["interface"]["elements"]:
            if e["id"] == element_id:
                e.update(changes)
        return {s for r in self.ui.run(doc) for s in r.signatures()}

    def test_text_facing_follows_unity_axes(self):
        eye, pos = (0.0, 1.6, 0.0), (0.0, 1.6, 2.0)
        self.assertEqual(self.ui.read_text(eye, pos, (1, 0, 0), (0, 1, 0))["view"], "ok")
        self.assertEqual(self.ui.read_text(eye, pos, (-1, 0, 0), (0, 1, 0))["view"], "mirrored")
        self.assertEqual(self.ui.read_text(eye, pos, (-1, 0, 0), (0, 1, 0), double_sided=False)["view"], "hidden")
        self.assertEqual(self.ui.read_text(eye, pos, (-1, 0, 0), (0, -1, 0))["view"], "upside_down")
        # the same text read from the other side: a mirror of a mirror reads correctly
        self.assertEqual(self.ui.read_text((0.0, 1.6, 4.0), pos, (-1, 0, 0), (0, 1, 0))["view"], "ok")

    def test_each_world_defect_is_isolated(self):
        self.assertEqual(self._broken_one("door_label_W002", right=[-1, 0, 0]), {"UI_TEXT_MIRRORED"})
        self.assertEqual(self._broken_one("dock_arrow", glyph_dir=[-1, 0, 0]), {"UI_SYMBOL_INVERTED"})
        self.assertEqual(self._broken_one("dev_menu", dismiss="none"), {"UI_NO_DISMISS"})
        self.assertEqual(self._broken_one("punch_it", interaction={
            "modes": ["ray"], "volume": {"center": [0.3, 1.2, 2.45], "size": [0.12, 0.12, 0.12]},
            "feedback": self.fi.FEEDBACK}), {"UI_MODE_MISMATCH"})

    def test_press_label_accepts_a_poke(self):
        self.assertEqual(self._broken_one("lights_switch", label="PRESS FOR LIGHTS"), set())

    def test_naive_threshold_flickers_where_hysteresis_holds(self):
        hud = self.fi.interface_passing()["interface"]["hud"]
        glance = next(t for t in hud["trajectories"] if t["name"] == "relaxed_glance")
        naive = {f.signature for f in self.ui.check_hud_trajectory(self.fi.NAIVE, glance, "n")}
        tuned = {f.signature for f in self.ui.check_hud_trajectory(self.fi.TUNED, glance, "t")}
        self.assertIn("HUD_FLICKER", naive)
        self.assertIn("HUD_DROPS_WHILE_READING", naive)
        self.assertEqual(tuned, set())

    def test_orientation_gates_block_climbing_and_steering(self):
        hud = self.fi.interface_passing()["interface"]["hud"]
        traj = {t["name"]: t for t in hud["trajectories"]}
        no_elev = dict(self.fi.TUNED, max_elevation_deg=90.0)
        no_gaze = dict(self.fi.TUNED, gaze_on_angle=180.0, gaze_off_angle=180.0)
        sig = lambda cfg, name: {f.signature for f in self.ui.check_hud_trajectory(cfg, traj[name], "x")}  # noqa: E731
        self.assertIn("HUD_FALSE_ACTIVATION", sig(no_elev, "ladder_climb"))
        self.assertEqual(sig(self.fi.TUNED, "ladder_climb"), set())
        self.assertIn("HUD_FALSE_ACTIVATION", sig(no_gaze, "helm_steering"))
        self.assertEqual(sig(self.fi.TUNED, "helm_steering"), set())

    def test_flipped_text_axis_reads_mirrored_on_the_arm(self):
        hud = self.fi.interface_passing()["interface"]["hud"]
        look = hud["trajectories"][0]
        self.assertIn("HUD_TEXT_MIRRORED", {f.signature for f in self.ui.check_hud_trajectory(self.fi.MIRRORED, look, "m")})

    def test_equal_show_and_hide_angles_are_flagged_statically(self):
        self.assertEqual({f.signature for f in self.ui.hud_static(self.fi.NAIVE, "n")}, {"HUD_NO_HYSTERESIS"})
        self.assertEqual(self.ui.hud_static(self.fi.TUNED, "t"), [])

    def test_sweep_finds_a_range_and_none_without_dwell(self):
        hud = self.fi.interface_passing()["interface"]["hud"]
        rows = self.ui.sweep_hud(hud, self.fi.TUNED, [30, 40, 50], [0, 15], [0.0, 0.12])
        passing = [r for r in rows if not r["blocking"]]
        self.assertTrue(passing)
        self.assertFalse([r for r in passing if r["dwell_s"] == 0.0])

    def test_logged_events_catch_double_fire_and_stuck_control(self):
        doc = self.fi.interface_failing()
        sigs = {f.signature: f for r in self.ui.run(doc) for f in r.findings}
        self.assertEqual(sigs["UI_MULTI_ACTIVATION"].subject, "launch_lever")
        self.assertEqual(sigs["UI_STUCK_DISABLED"].subject, "launch_lever")

    def test_fixture_cannot_close_a_headset_complaint(self):
        res = runner.run_document(self.fi.interface_failing())
        self.assertEqual(res[0]["envelope"]["verification_method"], "synthetic_fixture")
        self.assertFalse(evidence.can_close_headset_complaint(res[0]["envelope"]))

    def test_hud_sweep_command_runs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "i.json"
            p.write_text(json.dumps(self.fi.interface_passing()), encoding="utf-8")
            out = subprocess.run([sys.executable, str(GATE), "hud-sweep", str(p), "--on", "40", "--gaps", "15",
                                  "--dwells", "0.12"], capture_output=True, text=True, check=True).stdout
            self.assertIn("1 of 1 settings pass", out)


if __name__ == "__main__":
    unittest.main()


class PerformanceTests(unittest.TestCase):
    from forge_quality import fixtures_performance as fp  # noqa: E402
    from forge_quality import performance as pf  # noqa: E402

    def _rep(self, doc):
        return self.pf.run(doc)[0]

    def test_failing_fixture_lands_on_the_reported_totals(self):
        t = self._rep(self.fp.performance_failing()).measurements["totals"]
        self.assertEqual((t["tris"], t["materials"], t["renderers"]), (202_718, 114, 1_736))

    def test_totals_are_counted_the_way_the_audit_counts(self):
        doc = self.fp.performance_passing()
        inv = doc["performance_inventory"]
        inv["reported_totals"] = []
        base = self._rep(doc).measurements["totals"]
        inv["renderers"].append({"path": "__TOWN/Off", "mesh": "bld_00", "materials": ["town_00"], "active": False})
        inv["renderers"].append({"path": "__TOWN/Lod1", "mesh": "bld_01", "materials": ["town_00"], "lod_group": "g",
                                 "lod_level": 1})
        inv["renderers"].append({"path": "__TOWN/Smoke", "mesh": None, "materials": ["glass"], "kind": "particles"})
        inv["lights"].append({"path": "__TOWN/Fill", "type": "point", "mode": "baked"})
        t = self._rep(doc).measurements["totals"]
        self.assertEqual(t["renderers"], base["renderers"] + 2)   # inactive left out, particle renderer counted
        self.assertEqual(t["tris"], base["tris"] + 600)           # every LOD level's MeshFilter counts
        self.assertEqual((t["lights"], t["realtime_lights"]), (2, 1))  # baked lights count too

    def test_inventory_that_does_not_add_up_is_reported(self):
        doc = self.fp.performance_passing()
        doc["performance_inventory"]["reported_totals"] = [{"source": "x", "renderers": 260}]
        self.assertEqual(self._rep(doc).signatures(), {"PF_INVENTORY_MISMATCH"})

    def test_equivalent_materials_are_found_under_target(self):
        doc = self.fp.performance_passing()
        inv = doc["performance_inventory"]
        inv["materials"]["town_00_copy"] = dict(inv["materials"]["town_00"], name="Town_00 (copy)")
        inv["renderers"][1]["materials"] = ["town_00_copy"]
        inv["reported_totals"] = []
        rep = self._rep(doc)
        self.assertEqual(rep.signatures(), set())  # under every target: a minor finding, not a blocker
        self.assertIn("PF_EQUIVALENT_MATERIALS", rep.signatures(blocking_only=False))

    def test_lod_saving_is_never_claimed_against_the_static_total(self):
        rep = self._rep(self.fp.performance_failing())
        lod = next(f for f in rep.findings if f.signature == "PF_MISSING_LOD")
        self.assertNotIn("tris", lod.details["estimated_saving"])
        self.assertGreater(lod.details["evidence"]["audit_static_increase"], 0)
        self.assertEqual(lod.details["kind"], "estimate")

    def test_runtime_renderers_are_never_combined(self):
        doc = self.fp.performance_failing()
        for r in doc["performance_inventory"]["renderers"]:
            if "Win_" in r["path"] or "Prop_" in r["path"]:
                r["runtime"] = True
        self.assertNotIn("PF_RENDERER_FRAGMENTATION", self._rep(doc).signatures(blocking_only=False))

    def test_every_saving_is_labelled_an_estimate(self):
        m = self._rep(self.fp.performance_failing()).measurements
        self.assertTrue(m["opportunities"])
        self.assertIn("not a measurement", m["estimate_note"])
        ranks = [o["rank"] for o in m["opportunities"]]
        self.assertEqual(ranks, sorted(ranks))
        scores = [o["score"] for o in m["opportunities"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_committed_toxic_city_is_static_analysis_and_falls_short_of_the_reported_totals(self):
        from forge_quality import unity_inventory
        scene = ROOT / "Ziptide" / "Assets" / "Ziptide" / "Scenes" / "ToxicCity.unity"
        if not scene.exists():
            self.skipTest("ToxicCity.unity not in this checkout")
        doc = unity_inventory.quality_document(scene, ROOT, [self.fp.REPORTED])
        self.assertEqual(evidence.method_for_document(doc), "static_source_analysis")
        n = scene.read_text(encoding="utf-8", errors="replace").count("--- !u!23 ")
        self.assertEqual(len(doc["performance_inventory"]["renderers"]), n)
        self.assertIn("PF_INVENTORY_MISMATCH", self._rep(doc).signatures())

    def test_scene_inventory_command(self):
        scene = ROOT / "Ziptide" / "Assets" / "Ziptide" / "Scenes" / "ToxicCity.unity"
        if not scene.exists():
            self.skipTest("ToxicCity.unity not in this checkout")
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "inv.json"
            r = subprocess.run([sys.executable, str(GATE), "scene-inventory", str(scene), "--out", str(out)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            doc = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(doc["provenance"]["input_kind"], "source")
            self.assertNotIn(str(ROOT), json.dumps(doc["performance_inventory"]["scene"]))
            r = subprocess.run([sys.executable, str(GATE), "perf-rank", str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("static_source_analysis", r.stdout)
