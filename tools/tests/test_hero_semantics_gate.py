"""Adversarial tests for morphology profiles, semantic roles and the
engineering/visual split (hero_evidence/semantics.py, core.py dependencyModel 2).

Each test tries to make the checker say more than the evidence shows: a
proposed alias counted as approved, a missing action passed off as a naming
difference, a likeness check relabelled as engineering, concept placeholders
quietly dropped from a visual verdict. None of them may succeed.

The SpikeStalker v03 names and counts below are the ones Terry reported from
GPT's run on 2026-12-17; here they are only test inputs, not evidence.
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
REPO_ROOT = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))
sys.path.insert(0, str(TESTS_DIR))

import hero_evidence as he  # noqa: E402
import hero_evidence_gate  # noqa: E402
from hero_evidence import blender_report as br  # noqa: E402
from hero_evidence import semantics  # noqa: E402
from hero_evidence.core import Manifest  # noqa: E402
from test_blender_export_report_gate import full_builder, run_gate, sha  # noqa: E402
from test_hero_evidence_gate import nunit  # noqa: E402

POLICY = REPO_ROOT / "docs/project_art_plan/hero_evidence_policy.json"
MORPHOLOGY = REPO_ROOT / "docs/project_art_plan/hero_morphology.json"
SPIKE_V03 = REPO_ROOT / "docs/project_art_plan/hero_assets/spike_stalker.hero.json"
SPIKE_V02 = TOOLS_DIR / "tests/fixtures/hero_evidence/spike_stalker_v02.hero.json"
# v03 as it stood before Terry approved the four clip aliases (2026-12-17):
# the alias tests need every alias still proposed.
SPIKE_V03_PROPOSED = TOOLS_DIR / "tests/fixtures/hero_evidence/spike_stalker_v03_proposed.hero.json"
TERRY_APPROVED_CLIPS = {"attack_windup": "AimAnticipation", "attack_strike": "Discharge",
                        "attack_recover": "Settle", "hit_react": "Hit"}
PILOT13 = TOOLS_DIR / "tests/fixtures/hero_evidence/spike_stalker_v01_pilot13.hero.json"
# The Pilot 13 file as it stood when this branch was cut; it must never change.
PILOT13_SHA256 = "09ad420e502b0e52a230d35c16d69cf022a3ccd7bca2e0c2a4858e9cc5476155"

REPORTED_CLIPS = [("Idle", 48, True), ("Walk", 32, True), ("Turn", 24, False), ("AimAnticipation", 20, False),
                  ("Discharge", 12, False), ("Settle", 24, False), ("Hit", 12, False)]
REPORTED_MARKERS = ["ANCHOR_HeadLook", "ANCHOR_MuzzleRightHand", "ANCHOR_WeakpointDorsal",
                    "COL_BodyCapsule", "COL_Hitbox_Chest", "COL_Hitbox_DorsalSpike"]
BONES_WITH_FEET = ["root", "pelvis", "spine", "head", "Foot_L", "Foot_R"]


def policy() -> he.Policy:
    return he.load_policy(POLICY)


class V03Harness(unittest.TestCase):
    """A temp checkout plus a temp PC folder, holding v03 with every alias
    still proposed (LiveV03Tests uses the live manifest)."""

    manifest_source = SPIKE_V03_PROPOSED

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        base = Path(self.temp_dir.name)
        self.repo = base / "repo"
        (self.repo / "docs/project_art_plan/hero_assets").mkdir(parents=True)
        shutil.copy(POLICY, self.repo / "docs/project_art_plan/hero_evidence_policy.json")
        shutil.copy(MORPHOLOGY, self.repo / "docs/project_art_plan/hero_morphology.json")
        self.manifest = self.repo / "docs/project_art_plan/hero_assets/spike_stalker.hero.json"
        shutil.copy(self.manifest_source, self.manifest)
        self.pc = base / "pc"
        self.inbox = self.pc / "Builds/HeroEvidence/spike_stalker"
        for folder in ("unity", "blender"):
            (self.inbox / folder).mkdir(parents=True)
        self.sources = {s["id"]: s["path"] for s in self.data()["sources"]}
        # Concept images are deliberately absent: their placeholders stay.
        for sid in ("export_fbx", "unity_prefab"):
            path = self.pc / self.sources[sid]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"{sid} v03 bytes".encode())
        self.later = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(timespec="seconds")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def data(self) -> dict[str, Any]:
        return json.loads(self.manifest.read_text(encoding="utf-8"))

    def save(self, data: dict[str, Any]) -> None:
        self.manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def edit_requirement(self, rid: str, **params: Any) -> None:
        data = self.data()
        req = next(r for r in data["requirements"] if r["id"] == rid)
        req["params"].update(params)
        self.save(data)

    def approve(self, what: str, role: str, names: list[str] | None = None, by: str = "terry") -> None:
        data = self.data()
        entry = data.setdefault("semanticMap", {}).setdefault(what, {}).setdefault(role, {})
        if names is not None:
            entry["names"] = names
        entry.update(status="approved", approvedBy=by, approvedAt="2026-12-17")
        self.save(data)

    def report(self, clips=REPORTED_CLIPS, markers=REPORTED_MARKERS, bones=BONES_WITH_FEET) -> None:
        b = full_builder()
        b.measurements.update(
            triangles=13448, vertices=7088, bones=24, materials=1, skinnedMeshRenderers=1, maxInfluences=2,
            unweightedVertices=0, sockets=list(markers), boneNames=list(bones),
            clips=[{"name": n, "frames": f, "loop": loop} for n, f, loop in clips],
            rootMotion={"maxNetHorizontalMeters": 0.0, "clipsWithRootMotion": [],
                        "clipsInPlace": [n for n, _, _ in clips]},
            clipping={"framesSampled": 192, "maxGroundPenetrationMeters": 0.0, "framesBelowGround": 0},
        )
        b.measurements["tris"] = {"lod0": 13448}
        rel = self.sources["export_fbx"]
        report = b.build(
            tool="blender 5.3.1 blender_export_report.py v1", exported_at=self.later,
            file={"path": rel, "sha256": he.sha256_file(self.pc / rel)}, sources=[],
            producer={"name": br.PRODUCER_NAME, "version": br.PRODUCER_VERSION,
                      "sha256": sha("script")},
            reimport={"format": "fbx"},
        )
        br.write_report(self.inbox / "blender/export_fbx.json", report)

    def unity(self, mode: str = "EditMode") -> None:
        (self.inbox / f"unity/{mode.lower()}-results.xml").write_text(nunit(mode, self.later, [
            ("ImportsWithoutErrors", "Passed", "SpikeStalker.Import", {}),
            ("WalksToTarget", "Passed", "SpikeStalker.Movement", {}),
            ("StrikesPlayer", "Passed", "SpikeStalker.Combat", {}),
        ]), encoding="utf-8")

    def run_local(self, *extra: str) -> tuple[int, str]:
        return run_gate("local", "spike_stalker", "--root", str(self.repo), "--asset-root", str(self.pc),
                        "--today", "2026-12-17", "--recorded-by", "gpt", "--pin", *extra)

    def evaluate(self) -> he.AssetResult:
        ledger = self.inbox / "ledger.hero-evidence.json"
        records = json.loads(ledger.read_text(encoding="utf-8"))["evidence"] if ledger.is_file() else []
        ctx = he.Context(root=self.repo, policy=he.load_policy(self.repo / "docs/project_art_plan/hero_evidence_policy.json"),
                         asset_root=self.pc, today=date(2026, 12, 17))
        manifest, findings = he.load_manifest(self.manifest, ctx, records)
        assert manifest is not None
        return he.evaluate_manifest(manifest, findings, ctx)

    def outcome(self, rid: str) -> he.RequirementResult:
        return next(r for r in self.evaluate().requirements if r.id == rid)

    def codes(self) -> set[str]:
        result = self.evaluate()
        return {f.code for f in result.findings}


class ReportedSpikeStalkerRunTests(V03Harness):
    """The run Terry reported, replayed against the v03 contract."""

    def test_reported_run_is_still_rejected_for_genuinely_absent_actions(self) -> None:
        self.report()
        code, out = self.run_local()
        self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code, out)
        sockets = self.outcome("rig.sockets")
        clips = self.outcome("animation.clip_set")
        self.assertEqual(he.FAILED, sockets.outcome)
        self.assertEqual(he.FAILED, clips.outcome)
        detail = " ".join(clips.detail)
        for role in ("alert", "run", "stun", "defeat"):
            self.assertIn(f"absent: {role}", detail)
        self.assertIn("naming mismatch", detail)
        self.assertIn("absent: audio_voice", " ".join(sockets.detail))

    def test_what_the_export_does_prove_still_counts(self) -> None:
        self.report()
        self.run_local()
        for rid in ("rig.skeleton", "animation.ground_contact", "animation.in_place"):
            self.assertEqual(he.SATISFIED, self.outcome(rid).outcome, rid)

    def test_mechanical_biped_needs_no_quadruped_feet_or_mouth(self) -> None:
        self.report()
        self.run_local()
        detail = " ".join(self.outcome("rig.sockets").detail)
        for role in ("foot_fl", "foot_fr", "foot_bl", "foot_br", "mouth"):
            self.assertNotIn(role, detail)

    def test_naming_mismatch_alone_is_insufficient_not_failed_and_not_satisfied(self) -> None:
        self.edit_requirement("animation.clip_set", required=["attack_windup", "attack_strike", "attack_recover", "hit_react"])
        self.report()
        self.run_local()
        result = self.outcome("animation.clip_set")
        self.assertEqual(he.INSUFFICIENT, result.outcome, result.detail)
        self.assertIn("ALIAS_PROPOSED", self.codes())

    def test_terrys_approved_aliases_satisfy_the_renamed_actions(self) -> None:
        self.edit_requirement("animation.clip_set", required=["attack_windup", "attack_strike", "attack_recover", "hit_react"])
        for role in ("attack_windup", "attack_strike", "attack_recover", "hit_react"):
            self.approve("clips", role)
        self.report()
        self.run_local()
        self.assertEqual(he.SATISFIED, self.outcome("animation.clip_set").outcome)

    def test_approving_an_alias_changes_the_requirement_so_old_evidence_goes_stale(self) -> None:
        self.edit_requirement("animation.clip_set", required=["attack_windup"])
        self.report()
        self.run_local()
        self.assertEqual(he.INSUFFICIENT, self.outcome("animation.clip_set").outcome)
        before = json.loads((self.inbox / "ledger.hero-evidence.json").read_text(encoding="utf-8"))
        self.approve("clips", "attack_windup")
        ctx = he.Context(root=self.repo, policy=he.load_policy(self.repo / "docs/project_art_plan/hero_evidence_policy.json"),
                         asset_root=self.pc, today=date(2026, 12, 17))
        manifest, findings = he.load_manifest(self.manifest, ctx, before["evidence"])
        result = he.evaluate_manifest(manifest, findings, ctx)
        self.assertEqual(he.STALE, next(r for r in result.requirements if r.id == "animation.clip_set").outcome)


class AliasAbuseTests(V03Harness):
    def setUp(self) -> None:
        super().setUp()
        self.edit_requirement("animation.clip_set", required=["attack_strike"])

    def test_alias_approved_by_a_non_reviewer_is_a_structure_error(self) -> None:
        self.approve("clips", "attack_strike", by="gpt")
        self.assertIn("ALIAS_APPROVAL_INVALID", self.codes())
        self.report()
        code, out = self.run_local()
        self.assertNotEqual(hero_evidence_gate.EXIT_OK, code, out)
        self.assertNotEqual(he.SATISFIED, self.outcome("animation.clip_set").outcome)

    def test_approved_alias_without_a_date_is_not_approval(self) -> None:
        data = self.data()
        data["semanticMap"]["clips"]["attack_strike"].update(status="approved", approvedBy="terry")
        data["semanticMap"]["clips"]["attack_strike"].pop("approvedAt", None)
        self.save(data)
        self.assertIn("ALIAS_APPROVAL_INVALID", self.codes())

    def test_approved_alias_to_a_name_the_export_lacks_is_absent_and_fails(self) -> None:
        self.approve("clips", "attack_strike", names=["Discharge2"])
        self.report(clips=[c for c in REPORTED_CLIPS if c[0] != "Discharge"])
        self.run_local()
        result = self.outcome("animation.clip_set")
        self.assertEqual(he.FAILED, result.outcome, result.detail)
        self.assertIn("absent: attack_strike", " ".join(result.detail))

    def test_one_clip_cannot_prove_two_roles(self) -> None:
        self.approve("clips", "attack_strike", names=["Discharge"])
        self.approve("clips", "hit_react", names=["Discharge"])
        self.assertIn("ALIAS_CONFLICT", self.codes())

    def test_alias_for_a_role_nobody_defined_is_refused(self) -> None:
        self.approve("clips", "moonwalk", names=["Settle"])
        self.assertIn("ALIAS_ROLE_UNKNOWN", self.codes())

    def test_synonym_alone_never_satisfies(self) -> None:
        # "Fire" is a listed synonym of attack_strike, but synonyms only point at a likely name.
        self.report(clips=[("Idle", 48, True), ("Walk", 32, True), ("Turn", 24, False), ("Fire", 12, False)])
        self.run_local()
        result = self.outcome("animation.clip_set")
        self.assertEqual(he.INSUFFICIENT, result.outcome, result.detail)
        self.assertIn("naming mismatch", " ".join(result.detail))

    def test_canonical_name_satisfies_without_any_alias(self) -> None:
        self.report(clips=[("Idle", 48, True), ("Walk", 32, True), ("Turn", 24, False), ("Attack_Strike", 12, False)])
        self.run_local()
        self.assertEqual(he.SATISFIED, self.outcome("animation.clip_set").outcome)

    def test_a_looping_role_must_loop_even_when_named_right(self) -> None:
        self.report(clips=[("Idle", 48, False), ("Walk", 32, True), ("Turn", 24, False), ("Attack_Strike", 12, False)])
        self.run_local()
        result = self.outcome("animation.clip_set")
        self.assertEqual(he.FAILED, result.outcome, result.detail)

    def test_a_two_frame_stub_is_not_an_action(self) -> None:
        self.report(clips=[("Idle", 48, True), ("Walk", 32, True), ("Turn", 24, False), ("Attack_Strike", 2, False)])
        self.run_local()
        self.assertEqual(he.FAILED, self.outcome("animation.clip_set").outcome)


class MarkerTests(V03Harness):
    def setUp(self) -> None:
        super().setUp()
        self.edit_requirement("rig.sockets", required=["weak_point"])

    def test_feet_may_be_bones(self) -> None:
        self.report()
        self.run_local()
        self.assertEqual(he.SATISFIED, self.outcome("rig.sockets").outcome, self.outcome("rig.sockets").detail)

    def test_foot_on_the_wrong_side_does_not_count(self) -> None:
        self.report(bones=["root", "pelvis", "Foot_L", "Foot_L_end"])
        self.run_local()
        result = self.outcome("rig.sockets")
        self.assertNotEqual(he.SATISFIED, result.outcome)
        self.assertIn("foot_r", " ".join(result.detail))

    def test_ankles_look_like_feet_but_are_a_naming_mismatch(self) -> None:
        self.report(bones=["root", "pelvis", "ankle_l", "ankle_r"])
        self.run_local()
        result = self.outcome("rig.sockets")
        self.assertEqual(he.INSUFFICIENT, result.outcome, result.detail)

    def test_a_marker_cannot_stand_in_for_a_collider(self) -> None:
        self.report(markers=["ANCHOR_HeadLook", "ANCHOR_WeakpointDorsal", "ANCHOR_BodyCapsule", "COL_Hitbox_Chest"])
        self.run_local()
        result = self.outcome("rig.sockets")
        self.assertNotEqual(he.SATISFIED, result.outcome)
        self.assertIn("body_collider", " ".join(result.detail))

    def test_bone_names_not_measured_cannot_prove_feet_absent(self) -> None:
        self.report()
        report_path = self.inbox / "blender/export_fbx.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["measurements"].pop("boneNames")
        report["incomplete"]["boneNames"] = "test: bone names not read"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        self.run_local()
        result = self.outcome("rig.sockets")
        self.assertEqual(he.INSUFFICIENT, result.outcome, result.detail)


class MorphologyStructureTests(V03Harness):
    def set_morphology(self, value: Any) -> None:
        data = self.data()
        data["morphology"] = value
        self.save(data)

    def test_two_body_plans_are_refused(self) -> None:
        self.set_morphology(["biped", "quadruped"])
        self.assertIn("MORPHOLOGY_BODY_PLAN", self.codes())

    def test_trait_alone_is_not_a_body(self) -> None:
        self.set_morphology(["mechanical"])
        self.assertIn("MORPHOLOGY_BODY_PLAN", self.codes())

    def test_unknown_profile_is_refused(self) -> None:
        self.set_morphology(["biped", "robotish"])
        self.assertIn("MORPHOLOGY_UNKNOWN", self.codes())

    def test_role_params_need_morphology(self) -> None:
        data = self.data()
        del data["morphology"]
        self.save(data)
        self.assertIn("MORPHOLOGY_REQUIRED", self.codes())

    def test_unknown_role_in_a_contract_is_refused(self) -> None:
        self.edit_requirement("animation.clip_set", required=["moonwalk"])
        self.assertIn("ROLE_UNKNOWN", self.codes())

    def test_a_contract_cannot_quietly_drop_a_body_marker(self) -> None:
        # A notApplicable list in params is not a waiver: the feet stay required.
        self.edit_requirement("rig.sockets", required=["weak_point"], notApplicable=["foot_l", "foot_r"])
        self.report(bones=["root", "pelvis", "spine", "head"])
        self.run_local()
        result = self.outcome("rig.sockets")
        self.assertEqual(he.FAILED, result.outcome, result.detail)
        self.assertIn("absent: foot_l", " ".join(result.detail))

    def test_proposed_waiver_keeps_the_role_required(self) -> None:
        data = self.data()
        data["semanticMap"]["sockets"]["foot_l"] = {"notApplicable": True, "status": "proposed", "reason": "hover legs"}
        self.save(data)
        self.assertIn("WAIVER_PROPOSED", self.codes())
        terms = semantics.contract(next(r for r in data["requirements"] if r["id"] == "rig.sockets"),
                                   Manifest(path=self.manifest, data=data, asset_id="spike_stalker", sources={},
                                            requirements=[], evidence=[]), policy())
        self.assertIn("foot_l", terms.required)

    def test_terry_approved_waiver_drops_the_role_and_shows_in_the_hash(self) -> None:
        data = self.data()
        req = next(r for r in data["requirements"] if r["id"] == "rig.sockets")
        man = Manifest(path=self.manifest, data=data, asset_id="spike_stalker", sources={}, requirements=[], evidence=[])
        before = semantics._hash_extra(req, man, policy())
        data["semanticMap"]["sockets"]["foot_l"] = {"notApplicable": True, "status": "approved", "reason": "test",
                                                     "approvedBy": "terry", "approvedAt": "2026-12-17"}
        after = semantics._hash_extra(req, man, policy())
        self.assertNotIn("foot_l", semantics.contract(req, man, policy()).required)
        self.assertNotEqual(before, after)

    def test_waiver_approved_by_an_agent_is_refused(self) -> None:
        data = self.data()
        data["semanticMap"]["sockets"]["foot_l"] = {"notApplicable": True, "status": "approved", "reason": "x",
                                                     "approvedBy": "claude", "approvedAt": "2026-12-17"}
        self.save(data)
        self.assertIn("ALIAS_APPROVAL_INVALID", self.codes())

    def test_profile_contracts(self) -> None:
        pol = policy()
        man = Manifest(path=SPIKE_V03, data={"morphology": ["biped", "mechanical"]}, asset_id="x", sources={},
                       requirements=[], evidence=[])
        c = semantics.contract({"kind": "socket_roles", "params": {}}, man, pol)
        self.assertEqual({"head_look", "foot_l", "foot_r", "body_collider", "hitbox"}, set(c.required))
        self.assertIn("mouth", c.not_applicable)
        man.data["morphology"] = ["quadruped"]
        c = semantics.contract({"kind": "socket_roles", "params": {}}, man, pol)
        self.assertTrue({"foot_fl", "foot_fr", "foot_bl", "foot_br"} <= set(c.required))
        man.data["morphology"] = ["flying"]
        c = semantics.contract({"kind": "clip_roles", "params": {}}, man, pol)
        self.assertNotIn("walk", c.required)


class EngineeringTrackTests(V03Harness):
    """Engineering evidence stands on its own; visual acceptance stays open."""

    def test_unity_tests_count_while_concept_hashes_are_placeholders(self) -> None:
        self.unity("EditMode")
        self.run_local()
        result = self.evaluate()
        by_id = {r.id: r.outcome for r in result.requirements}
        for rid in ("gameplay.import", "gameplay.movement_tests", "gameplay.combat_tests"):
            self.assertEqual(he.SATISFIED, by_id[rid], rid)
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        self.assertNotEqual(he.SATISFIED, by_id["concept.keeper"])
        self.assertIn(result.tracks["visual"], ("incomplete", "rejected"))
        self.assertTrue(any(s.get("placeholder") for s in self.data()["sources"] if s["stage"] == "concept"))

    def test_model_1_keeps_the_old_strict_dependency(self) -> None:
        data = self.data()
        data["dependencyModel"] = 1
        self.save(data)
        self.unity("EditMode")
        self.run_local()
        self.assertEqual(he.INSUFFICIENT, self.outcome("gameplay.import").outcome)

    def test_playmode_results_are_recorded_as_playmode(self) -> None:
        self.unity("PlayMode")
        self.run_local()
        ledger = json.loads((self.inbox / "ledger.hero-evidence.json").read_text(encoding="utf-8"))
        rec = next(e for e in ledger["evidence"] if e["requirement"] == "gameplay.movement_tests")
        self.assertEqual("unity_playmode_tests", rec["kind"])
        self.assertEqual(he.SATISFIED, self.outcome("gameplay.movement_tests").outcome)

    def test_visual_checks_still_need_the_concept(self) -> None:
        req = next(r for r in self.data()["requirements"] if r["id"] == "geometry.reference_plate")
        pol = policy()
        self.assertEqual("visual", pol.track(req))

    def test_a_likeness_check_cannot_be_relabelled_engineering(self) -> None:
        data = self.data()
        next(r for r in data["requirements"] if r["id"] == "acceptance.likeness_headset")["track"] = "engineering"
        self.save(data)
        self.assertIn("TRACK_OVERRIDE_INVALID", self.codes())

    def test_engineering_may_move_itself_to_the_stricter_visual_track(self) -> None:
        data = self.data()
        next(r for r in data["requirements"] if r["id"] == "rig.skeleton")["track"] = "visual"
        self.save(data)
        self.assertNotIn("TRACK_OVERRIDE_INVALID", self.codes())

    def test_placeholder_export_blocks_engineering_too(self) -> None:
        # The report describes a file, but the export itself is not on this PC,
        # so the source stays a placeholder and nothing resting on it passes.
        path = self.pc / self.sources["export_fbx"]
        self.report()
        path.unlink()
        self.run_local()
        self.assertNotEqual(he.SATISFIED, self.outcome("rig.skeleton").outcome)


class SourcePathTests(V03Harness):
    def test_relative_path_is_used_and_pinned(self) -> None:
        real = self.pc / "D_drive_copy/spike_stalker_v03_final.fbx"
        real.parent.mkdir(parents=True)
        real.write_bytes(b"the real export")
        code, out = self.run_local("--source-path", "export_fbx=D_drive_copy\\spike_stalker_v03_final.fbx")
        pinned = next(s for s in self.data()["sources"] if s["id"] == "export_fbx")
        self.assertEqual("D_drive_copy/spike_stalker_v03_final.fbx", pinned["path"], out)
        self.assertEqual(he.sha256_file(real), pinned["sha256"])

    def test_full_path_inside_the_asset_root_is_stored_relative(self) -> None:
        real = self.pc / "art/v03.fbx"
        real.parent.mkdir(parents=True)
        real.write_bytes(b"the real export")
        self.run_local("--source-path", f"export_fbx={real}")
        pinned = next(s for s in self.data()["sources"] if s["id"] == "export_fbx")
        self.assertEqual("art/v03.fbx", pinned["path"])

    def test_path_outside_the_asset_root_is_refused(self) -> None:
        outside = Path(self.temp_dir.name) / "elsewhere.fbx"
        outside.write_bytes(b"x")
        code, out = self.run_local("--source-path", f"export_fbx={outside}")
        self.assertEqual(hero_evidence_gate.EXIT_OPERATIONAL_ERROR, code, out)
        self.assertIn("outside the asset root", out)

    def test_parent_escape_and_unknown_source_are_refused(self) -> None:
        code, out = self.run_local("--source-path", "export_fbx=../x.fbx")
        self.assertEqual(hero_evidence_gate.EXIT_OPERATIONAL_ERROR, code, out)
        code, out = self.run_local("--source-path", "nope=x.fbx")
        self.assertEqual(hero_evidence_gate.EXIT_OPERATIONAL_ERROR, code, out)
        self.assertIn("no source nope", out)


class HistoryIsPreservedTests(unittest.TestCase):
    def test_pilot13_file_is_byte_identical(self) -> None:
        self.assertEqual(PILOT13_SHA256, hashlib.sha256(PILOT13.read_bytes()).hexdigest())

    def test_pilot13_stays_rejected_even_under_dependency_model_2(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pilot13.hero.json"
            data = json.loads(PILOT13.read_text(encoding="utf-8"))
            data["dependencyModel"] = 2
            path.write_text(json.dumps(data), encoding="utf-8")
            ctx = he.Context(root=REPO_ROOT, policy=policy(), asset_root=None, today=date(2026, 12, 17))
            manifest, findings = he.load_manifest(path, ctx)
            result = he.evaluate_manifest(manifest, findings, ctx)
            self.assertEqual(he.VERDICT_REJECTED, result.verdict)
            self.assertEqual("rejected", result.tracks["visual"])

    def test_v03_keeps_every_earlier_record_unchanged(self) -> None:
        v02 = json.loads(SPIKE_V02.read_text(encoding="utf-8"))["evidence"]
        v03 = json.loads(SPIKE_V03.read_text(encoding="utf-8"))["evidence"]
        self.assertEqual(v02, v03)
        rejected = [e for e in v03 if e.get("status") == "rejected"]
        self.assertEqual(2, len(rejected))

    def test_v03_provisional_limits_stay_marked(self) -> None:
        reqs = {r["id"]: r for r in json.loads(SPIKE_V03.read_text(encoding="utf-8"))["requirements"]}
        self.assertIn("required", reqs["rig.sockets"]["params"]["provisional"])
        self.assertIn("required", reqs["animation.clip_set"]["params"]["provisional"])
        budget = reqs["geometry.budget"]["params"]["checks"]
        self.assertEqual({"metric": "tris.lod0", "max": 14500}, budget[0])
        self.assertTrue(all(c.get("provisional") for c in budget if c["metric"] in ("tris.lod1", "tris.lod2", "materials")))

    def test_only_terrys_four_clip_aliases_are_approved_in_the_repo(self) -> None:
        sem = json.loads(SPIKE_V03.read_text(encoding="utf-8"))["semanticMap"]
        for role, entry in sem["clips"].items():
            self.assertIn(role, TERRY_APPROVED_CLIPS)
            self.assertEqual([TERRY_APPROVED_CLIPS[role]], entry["names"], role)
            self.assertEqual("approved", entry["status"], role)
            self.assertEqual("terry", entry["approvedBy"], role)
            self.assertEqual("2026-12-17", entry["approvedAt"], role)
            self.assertEqual("claude-cloud", entry["proposedBy"], role)
        self.assertEqual(set(TERRY_APPROVED_CLIPS), set(sem["clips"]))
        self.assertEqual("proposed", sem["sockets"]["vfx_windup"]["status"])
        self.assertNotIn("approvedBy", sem["sockets"]["vfx_windup"])

    def test_the_pre_approval_fixture_still_shows_every_alias_proposed(self) -> None:
        sem = json.loads(SPIKE_V03_PROPOSED.read_text(encoding="utf-8"))["semanticMap"]
        for what in ("sockets", "clips"):
            for role, entry in sem[what].items():
                self.assertEqual("proposed", entry["status"], role)
                self.assertNotIn("approvedBy", entry)

    def test_live_v03_differs_from_the_fixture_only_by_the_approvals(self) -> None:
        live = json.loads(SPIKE_V03.read_text(encoding="utf-8"))
        frozen = json.loads(SPIKE_V03_PROPOSED.read_text(encoding="utf-8"))
        for role in TERRY_APPROVED_CLIPS:
            entry = live["semanticMap"]["clips"][role]
            for key in ("status", "approvedBy", "approvedAt", "approvalNote"):
                entry.pop(key, None)
            frozen["semanticMap"]["clips"][role].pop("status")
        self.assertEqual(frozen, live)


class LiveV03Tests(V03Harness):
    """The live v03 manifest, with Terry's four approved clip aliases,
    against the run Terry reported."""

    manifest_source = SPIKE_V03

    def test_approved_aliases_match_and_only_absent_actions_remain(self) -> None:
        self.report()
        code, out = self.run_local()
        self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code, out)
        clips = self.outcome("animation.clip_set")
        self.assertEqual(he.FAILED, clips.outcome)
        detail = " ".join(clips.detail)
        for role in ("alert", "run", "stun", "defeat"):
            self.assertIn(f"absent: {role}", detail)
        for role in TERRY_APPROVED_CLIPS:
            self.assertNotIn(role, detail)
        self.assertNotIn("naming mismatch", detail)
        self.assertIn("absent: audio_voice", " ".join(self.outcome("rig.sockets").detail))


if __name__ == "__main__":
    unittest.main()
