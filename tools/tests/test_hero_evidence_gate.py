from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import hero_evidence as he  # noqa: E402
import hero_evidence_gate  # noqa: E402
import reference_plate  # noqa: E402

POLICY = REPO_ROOT / "docs/project_art_plan/hero_evidence_policy.json"
PILOT13 = TOOLS_DIR / "tests/fixtures/hero_evidence/spike_stalker_v01_pilot13.hero.json"
# v02 frozen: the older tests check the v02 contract (mesh_glb, anim_fbx, sockets, clip_set).
SPIKE = TOOLS_DIR / "tests/fixtures/hero_evidence/spike_stalker_v02.hero.json"
MORPHOLOGY = REPO_ROOT / "docs/project_art_plan/hero_morphology.json"
SPIKE_LIVE = REPO_ROOT / "docs/project_art_plan/hero_assets/spike_stalker.hero.json"


def fake_sha(text: str) -> str:
    """A realistic-looking hash for a file that does not exist in the test."""
    return hashlib.sha256(text.encode()).hexdigest()


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )


def make_png(width: int, height: int, shade: int = 0x40) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    row = b"\x00" + bytes([shade, 0x40, 0x60, 0xFF]) * width
    return (
        reference_plate.PNG_SIGNATURE
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(row * height))
        + _chunk(b"IEND", b"")
    )


def run_gate(*args: str) -> tuple[int, str]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = hero_evidence_gate.main(list(args))
    return code, buffer.getvalue()


class Fixture:
    """A throwaway repository with one tier-B+ asset and helpers to add evidence."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "docs/project_art_plan/hero_assets").mkdir(parents=True)
        shutil.copy(POLICY, root / "docs/project_art_plan/hero_evidence_policy.json")
        (root / "concepts").mkdir()
        (root / "captures").mkdir()
        self.concept = root / "concepts/hero.png"
        self.concept.write_bytes(make_png(800, 800))
        (root / "contracts").mkdir()
        (root / "contracts/sockets.json").write_text(
            json.dumps(
                {
                    "rooms": [
                        {"id": "cockpit", "requiredSockets": ["seat_pilot", "control_throttle"], "reach": {"min": 0.55, "max": 0.95}},
                        {"id": "airlock", "requiredSockets": ["boarding_entry"]},
                    ]
                }
            ),
            encoding="utf-8",
        )
        self.manifest_path = root / "docs/project_art_plan/hero_assets/test_ship.hero.json"
        self.data: dict[str, Any] = {
            "schemaVersion": 1,
            "assetId": "test_ship",
            "displayName": "Test ship",
            "tier": "B+",
            "motion": "static",
            "version": 1,
            "sources": [
                {"id": "concept", "stage": "concept", "path": "concepts/hero.png", "sha256": he.sha256_file(self.concept)},
                {"id": "anim_pack", "stage": "animation", "location": "external", "path": "pc/anim.fbx", "sha256": fake_sha("anim pack v1")},
            ],
            "requirements": [
                {"id": "concept.views", "stage": "concept", "kind": "artifact_set", "owner": "asset_production",
                 "title": "Concept", "accepts": ["concept_sheet"], "params": {"roles": ["hero"], "minShortSidePx": 512}},
                {"id": "geometry.budget", "stage": "geometry", "kind": "metrics", "owner": "asset_production",
                 "title": "Budget", "params": {"checks": [{"metric": "tris.lod0", "max": 1000}, {"metric": "forwardAxis", "eq": "+Z"}]}},
                {"id": "geometry.plate", "stage": "geometry", "kind": "reference_plate", "owner": "verification",
                 "title": "Plate", "params": {"conceptSource": "concept"}},
                {"id": "rig.helm", "stage": "rig", "kind": "sockets", "owner": "asset_production", "title": "Helm",
                 "params": {
                     "sockets": {"from": {"path": "contracts/sockets.json", "pointer": "/rooms", "where": {"id": "cockpit"}, "pluck": "requiredSockets"}},
                     "reachMeters": {"from": {"path": "contracts/sockets.json", "pointer": "/rooms/0/reach"}},
                     "reachSockets": ["control_throttle"]}},
                {"id": "appearance.captures", "stage": "appearance", "kind": "artifact_set", "owner": "verification",
                 "title": "Captures", "accepts": ["unity_capture"], "params": {"roles": ["front"]}},
                {"id": "gameplay.tests", "stage": "gameplay", "kind": "test_suite", "owner": "gameplay_integration",
                 "title": "Tests", "params": {"minTotal": 10}},
                {"id": "performance.quest", "stage": "performance", "kind": "metrics", "owner": "verification",
                 "title": "Perf", "accepts": ["device_perf_capture"], "params": {"checks": [{"metric": "fpsP5", "min": 72}]}},
                {"id": "acceptance.look", "stage": "acceptance", "kind": "human_acceptance", "owner": "acceptance",
                 "title": "Looks right in the headset", "params": {"aspect": "likeness", "device": True}},
            ],
            "evidence": [],
        }
        self.today = date(2026, 12, 17)
        self.save()

    # -- plumbing ---------------------------------------------------------
    def save(self) -> None:
        self.manifest_path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def context(self, today: date | None = None, asset_root: Path | None = None) -> he.Context:
        return he.Context(
            root=self.root,
            policy=he.load_policy(self.root / "docs/project_art_plan/hero_evidence_policy.json"),
            asset_root=asset_root,
            today=today or self.today,
        )

    def load(self, ctx: he.Context | None = None) -> tuple[he.Manifest, list[he.Finding]]:
        manifest, findings = he.load_manifest(self.manifest_path, ctx or self.context())
        assert manifest is not None
        return manifest, findings

    def evaluate(self, today: date | None = None, asset_root: Path | None = None) -> he.AssetResult:
        ctx = self.context(today, asset_root)
        manifest, findings = self.load(ctx)
        return he.evaluate_manifest(manifest, findings, ctx)

    def outcome(self, requirement: str, **kwargs: Any) -> he.RequirementResult:
        result = self.evaluate(**kwargs)
        return next(r for r in result.requirements if r.id == requirement)

    def add(self, requirement: str, kind: str, status: str = "pass", **fields: Any) -> dict[str, Any]:
        manifest, _ = self.load()
        stub = he.evidence_stub(manifest, requirement, self.context(), kind=kind,
                                recorded_by="claude-cloud", recorded_at=fields.pop("recordedAt", "2026-12-17"))
        stub["id"] = fields.pop("id", f"{requirement}.{len(self.data['evidence'])}")
        stub["status"] = status
        stub.update(fields)
        self.data["evidence"].append(stub)
        self.save()
        return stub

    def capture(self, name: str, shade: int = 0x40) -> dict[str, Any]:
        path = self.root / "captures" / name
        path.write_bytes(make_png(600, 600, shade))
        return {"role": name.split(".")[0], "path": f"captures/{name}", "location": "repo", "sha256": he.sha256_file(path)}

    def plate(self, concept: Path) -> list[dict[str, Any]]:
        render = self.root / "captures/render.png"
        render.write_bytes(make_png(400, 400, 0x90))
        reference_plate.write_plate(concept, render, self.root / "captures/plate.svg",
                                    metadata_path=self.root / "captures/plate.json")
        return [
            {"role": "plate", "path": "captures/plate.svg", "location": "repo", "sha256": he.sha256_file(self.root / "captures/plate.svg")},
            {"role": "plate_metadata", "path": "captures/plate.json", "location": "repo", "sha256": he.sha256_file(self.root / "captures/plate.json")},
        ]

    def complete(self) -> None:
        """Record passing, current evidence for every requirement."""
        self.add("concept.views", "concept_sheet",
                 artifacts=[{"role": "hero", "path": "concepts/hero.png", "location": "repo", "sha256": he.sha256_file(self.concept)}])
        self.add("geometry.budget", "dcc_measurement", tool="blender", measurements={"tris": {"lod0": 900}, "forwardAxis": "+Z"})
        self.add("geometry.plate", "reference_plate", artifacts=self.plate(self.concept))
        self.add("rig.helm", "unity_import_audit", tool="editor audit",
                 measurements={"sockets": ["seat_pilot", "control_throttle", "extra"], "reachMeters": {"control_throttle": 0.7}})
        self.add("appearance.captures", "unity_capture", artifacts=[self.capture("front.png")])
        self.add("gameplay.tests", "unity_editmode_tests", tool="unity", measurements={"total": 12, "passed": 12, "failed": 0})
        self.add("performance.quest", "device_perf_capture", device="quest3", build="1.0.0", measurements={"fpsP5": 80})
        self.add("acceptance.look", "human_verdict", reviewer="terry", aspect="likeness", device="quest3",
                 statement="That's the ship.")


class HeroEvidenceExampleTests(unittest.TestCase):
    """The examples checked into the repository keep the verdicts they document."""

    def context(self) -> he.Context:
        return he.Context(root=REPO_ROOT, policy=he.load_policy(POLICY), today=date(2026, 12, 17))

    def evaluate(self, path: Path) -> he.AssetResult:
        ctx = self.context()
        manifest, findings = he.load_manifest(path, ctx)
        assert manifest is not None
        return he.evaluate_manifest(manifest, findings, ctx)

    def test_repository_gate_passes_with_expected_example_verdicts(self) -> None:
        code, out = run_gate("check", "--root", str(REPO_ROOT), "--today", "2026-12-17")
        self.assertEqual(0, code, out)
        self.assertIn("spike_stalker=incomplete", out)
        self.assertIn("ship_mk2_architect_hero=incomplete", out)

    def test_spike_stalker_v02_is_incomplete_without_headset_acceptance(self) -> None:
        result = self.evaluate(SPIKE)
        by_id = {r.id: r for r in result.requirements}
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        self.assertEqual(2, result.version)
        self.assertFalse(result.errors)
        # Terry's report (import, movement and combat passed) has no counts yet.
        for rid in ("gameplay.import", "gameplay.movement_tests", "gameplay.combat_tests"):
            self.assertEqual(he.INSUFFICIENT, by_id[rid].outcome, rid)
        # v01's headset rejections were taken against v01 sources.
        self.assertEqual(he.STALE, by_id["acceptance.likeness_headset"].outcome)
        self.assertEqual(he.STALE, by_id["acceptance.movement_headset"].outcome)
        self.assertEqual(he.MISSING, by_id["animation.clip_set"].outcome)
        self.assertEqual(he.MISSING, by_id["performance.frame_timing_72"].outcome)
        self.assertFalse(by_id["performance.frame_timing_90"].required)
        budget = json.loads(SPIKE.read_text(encoding="utf-8"))["requirements"]
        tris = next(r for r in budget if r["id"] == "geometry.budget")["params"]["checks"][0]
        self.assertEqual({"metric": "tris.lod0", "max": 14500}, tris)
        self.assertNotIn("tris.lod0", by_id["geometry.budget"].provisional)
        self.assertIn("tris.lod1", by_id["geometry.budget"].provisional)

    def test_pilot13_regression_stays_rejected(self) -> None:
        """SpikeStalker v01: 1,720 green tests, rejected in the headset."""
        result = self.evaluate(PILOT13)
        by_id = {r.id: r for r in result.requirements}
        self.assertFalse(result.errors)
        self.assertEqual(he.VERDICT_REJECTED, result.verdict)
        self.assertEqual(he.REJECTED, by_id["acceptance.likeness_headset"].outcome)
        self.assertEqual(he.REJECTED, by_id["acceptance.movement_headset"].outcome)
        self.assertTrue(any("cannot prove this" in d for d in by_id["acceptance.likeness_headset"].detail))
        code, out = run_gate("check", "--root", str(REPO_ROOT), "--today", "2026-12-17", "--manifest", str(PILOT13))
        self.assertEqual(0, code, out)
        self.assertIn("spike_stalker=rejected", out)

    def test_pilot13_rejection_survives_requirement_and_policy_edits(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "docs/project_art_plan").mkdir(parents=True)
            policy = json.loads(POLICY.read_text(encoding="utf-8"))
            policy["evidenceKinds"]["human_verdict"]["maxAgeDays"] = 1
            (root / "docs/project_art_plan/hero_evidence_policy.json").write_text(json.dumps(policy), encoding="utf-8")
            data = json.loads(PILOT13.read_text(encoding="utf-8"))
            for req in data["requirements"]:
                if req["id"] == "acceptance.likeness_headset":
                    req["title"] = "Reworded to try to clear the rejection"
                    req["params"]["requiresArtifacts"] = True
            data["requirements"][0]["params"]["minShortSidePx"] = 512
            path = root / "pilot13.hero.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            ctx = he.Context(root=root, policy=he.load_policy(root / "docs/project_art_plan/hero_evidence_policy.json"),
                             today=date(2027, 6, 1))
            manifest, findings = he.load_manifest(path, ctx)
            assert manifest is not None
            result = he.evaluate_manifest(manifest, findings, ctx)
            outcomes = {r.id: r.outcome for r in result.requirements}
            self.assertEqual(he.REJECTED, outcomes["acceptance.likeness_headset"])
            self.assertEqual(he.REJECTED, outcomes["acceptance.movement_headset"])
            self.assertEqual(he.VERDICT_REJECTED, result.verdict)

    def test_pilot13_same_asset_repassed_stays_rejected(self) -> None:
        data = json.loads(PILOT13.read_text(encoding="utf-8"))
        rejection = next(e for e in data["evidence"] if e["id"] == "acceptance.likeness_headset.terry-2026-12-17")
        retry = dict(rejection, id="retry", status="pass", recordedAt="2026-12-18", device="quest3s",
                     statement="looks fine now")
        data["evidence"].append(retry)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pilot13.hero.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = self.evaluate(path)
        outcome = {r.id: r for r in result.requirements}["acceptance.likeness_headset"]
        self.assertEqual(he.REJECTED, outcome.outcome)
        self.assertIn("change the asset before asking again", " ".join(outcome.detail))

    def test_spacecraft_pulls_sockets_and_rooms_from_the_mk2_contract(self) -> None:
        ctx = he.Context(root=REPO_ROOT, policy=he.load_policy(POLICY), today=date(2026, 12, 17))
        path = REPO_ROOT / "docs/project_art_plan/hero_assets/ship_mk2_architect_hero.hero.json"
        manifest, findings = he.load_manifest(path, ctx)
        assert manifest is not None
        self.assertFalse([f for f in findings if f.severity == "error"])
        mk2 = json.loads((REPO_ROOT / "docs/project_art_plan/mk2_room_socket_manifest.json").read_text(encoding="utf-8"))
        helm = manifest.resolved_params["rig.helm"]
        self.assertEqual(mk2["rooms"][0]["requiredSockets"], helm["sockets"])
        self.assertIn("seat_pilot", helm["sockets"])
        traversal = manifest.resolved_params["gameplay.interior_traversal"]["checks"][0]["includes"]
        self.assertEqual([room["id"] for room in mk2["rooms"]], traversal)
        result = he.evaluate_manifest(manifest, findings, ctx)
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        by_id = {r.id: r for r in result.requirements}
        self.assertEqual(he.SATISFIED, by_id["concept.views"].outcome)
        self.assertEqual({"max": 1.15}, manifest.resolved_params["rig.helm"]["rayReachMeters"])
        self.assertEqual({"min": 0.55, "max": 0.95}, helm["reachMeters"])
        self.assertIn("animation.moving_parts", by_id)
        self.assertNotIn("fpsP5", json.dumps(manifest.resolved_params["performance.load"]))


class HeroEvidenceGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.temp_dir.name))

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_new_manifest_is_incomplete_with_everything_missing(self) -> None:
        result = self.fx.evaluate()
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        self.assertTrue(all(r.outcome == he.MISSING for r in result.requirements))
        self.assertFalse(result.errors)

    def test_complete_current_evidence_is_accepted(self) -> None:
        self.fx.complete()
        result = self.fx.evaluate()
        self.assertEqual(he.VERDICT_ACCEPTED, result.verdict, [r.to_dict() for r in result.requirements])
        code, out = run_gate("check", "--root", str(self.fx.root), "--today", "2026-12-17",
                             "--require-accepted", "test_ship")
        self.assertEqual(0, code, out)

    def test_require_accepted_fails_when_incomplete(self) -> None:
        code, out = run_gate("check", "--root", str(self.fx.root), "--require-accepted", "test_ship")
        self.assertEqual(2, code)
        self.assertIn("is incomplete, not accepted", out)

    def test_changed_concept_without_repin_is_a_structure_error(self) -> None:
        self.fx.concept.write_bytes(make_png(800, 800, shade=0x99))
        _, findings = self.fx.load()
        self.assertIn("SOURCE_CHANGED", {f.code for f in findings})
        code, _ = run_gate("check", "--root", str(self.fx.root))
        self.assertEqual(2, code)

    def test_repinned_concept_makes_every_later_stage_stale(self) -> None:
        self.fx.complete()
        self.fx.concept.write_bytes(make_png(800, 800, shade=0x99))
        self.fx.data["sources"][0]["sha256"] = he.sha256_file(self.fx.concept)
        self.fx.data["version"] = 2
        self.fx.save()
        result = self.fx.evaluate()
        outcomes = {r.id: r.outcome for r in result.requirements}
        self.assertEqual(he.STALE, outcomes["geometry.budget"])
        self.assertEqual(he.STALE, outcomes["acceptance.look"])
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)

    def test_animation_source_change_leaves_earlier_stages_current(self) -> None:
        self.fx.complete()
        self.fx.data["sources"][1]["sha256"] = fake_sha("anim pack v2")
        self.fx.save()
        outcomes = {r.id: r.outcome for r in self.fx.evaluate().requirements}
        self.assertEqual(he.SATISFIED, outcomes["geometry.budget"])
        self.assertEqual(he.SATISFIED, outcomes["rig.helm"])
        self.assertEqual(he.STALE, outcomes["gameplay.tests"])
        self.assertEqual(he.STALE, outcomes["acceptance.look"])

    def test_changed_requirement_makes_its_evidence_stale(self) -> None:
        self.fx.complete()
        self.fx.data["requirements"][1]["params"]["checks"][0]["max"] = 800
        self.fx.save()
        result = self.fx.outcome("geometry.budget")
        self.assertEqual(he.STALE, result.outcome)
        self.assertTrue(any("requirement changed" in d for d in result.detail))

    def test_referenced_contract_change_makes_evidence_stale(self) -> None:
        self.fx.complete()
        contract = self.fx.root / "contracts/sockets.json"
        data = json.loads(contract.read_text(encoding="utf-8"))
        data["rooms"][0]["requiredSockets"].append("control_boost")
        contract.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(he.STALE, self.fx.outcome("rig.helm").outcome)

    def test_changed_artifact_makes_evidence_stale(self) -> None:
        self.fx.complete()
        (self.fx.root / "captures/front.png").write_bytes(make_png(600, 600, shade=0x11))
        result = self.fx.outcome("appearance.captures")
        self.assertEqual(he.STALE, result.outcome)
        self.assertTrue(any("changed after it was recorded" in d for d in result.detail))

    def test_missing_artifact_makes_evidence_stale(self) -> None:
        self.fx.complete()
        (self.fx.root / "captures/front.png").unlink()
        self.assertEqual(he.STALE, self.fx.outcome("appearance.captures").outcome)

    def test_old_device_perf_capture_expires(self) -> None:
        self.fx.complete()
        self.assertEqual(he.SATISFIED, self.fx.outcome("performance.quest", today=date(2027, 1, 10)).outcome)
        self.assertEqual(he.STALE, self.fx.outcome("performance.quest", today=date(2027, 2, 1)).outcome)

    def test_pending_and_failed_evidence(self) -> None:
        self.fx.add("geometry.budget", "dcc_measurement", status="pending", tool="blender")
        self.assertEqual(he.PENDING, self.fx.outcome("geometry.budget").outcome)
        self.fx.add("geometry.budget", "dcc_measurement", status="fail", tool="blender", recordedAt="2026-12-18")
        self.assertEqual(he.FAILED, self.fx.outcome("geometry.budget").outcome)
        self.assertEqual(he.VERDICT_REJECTED, self.fx.evaluate().verdict)

    def test_claimed_pass_out_of_budget_fails(self) -> None:
        self.fx.add("geometry.budget", "dcc_measurement", tool="blender", measurements={"tris": {"lod0": 5000}, "forwardAxis": "+Y"})
        result = self.fx.outcome("geometry.budget")
        self.assertEqual(he.FAILED, result.outcome)
        joined = " ".join(result.detail)
        self.assertIn("tris.lod0 = 5000, limit 1000", joined)
        self.assertIn("forwardAxis", joined)

    def test_metric_not_measured_is_insufficient_not_a_pass(self) -> None:
        self.fx.add("geometry.budget", "dcc_measurement", tool="blender", measurements={"forwardAxis": "+Z"})
        result = self.fx.outcome("geometry.budget")
        self.assertEqual(he.INSUFFICIENT, result.outcome)
        self.assertIn("tris.lod0 was not measured", " ".join(result.detail))

    def test_missing_socket_and_reach_out_of_band_fail(self) -> None:
        self.fx.add("rig.helm", "unity_import_audit", tool="editor audit",
                    measurements={"sockets": ["control_throttle"], "reachMeters": {"control_throttle": 1.2}})
        result = self.fx.outcome("rig.helm")
        self.assertEqual(he.FAILED, result.outcome)
        joined = " ".join(result.detail)
        self.assertIn("missing sockets: seat_pilot", joined)
        self.assertIn("reach 1.2 m", joined)

    def test_reference_plate_of_an_older_concept_fails(self) -> None:
        old = self.fx.root / "concepts/old.png"
        old.write_bytes(make_png(800, 800, shade=0x22))
        self.fx.add("geometry.plate", "reference_plate", artifacts=self.fx.plate(old))
        result = self.fx.outcome("geometry.plate")
        self.assertEqual(he.FAILED, result.outcome)
        self.assertIn("older or different concept", " ".join(result.detail))

    def test_small_concept_image_fails_resolution_check(self) -> None:
        small = self.fx.root / "concepts/small.png"
        small.write_bytes(make_png(200, 300))
        self.fx.add("concept.views", "concept_sheet",
                    artifacts=[{"role": "hero", "path": "concepts/small.png", "location": "repo", "sha256": he.sha256_file(small)}])
        self.assertIn("needs 512px", " ".join(self.fx.outcome("concept.views").detail))

    def test_automated_evidence_cannot_satisfy_human_acceptance(self) -> None:
        self.fx.add("acceptance.look", "unity_editmode_tests", tool="unity", measurements={"total": 1720, "passed": 1720, "failed": 0})
        result = self.fx.outcome("acceptance.look")
        self.assertEqual(he.INSUFFICIENT, result.outcome)
        self.assertIn("accepts only human_verdict", " ".join(result.detail))

    def test_verdict_from_an_agent_does_not_count(self) -> None:
        self.fx.add("acceptance.look", "human_verdict", reviewer="gpt", aspect="likeness", device="quest3", statement="Looks fine")
        self.assertEqual(he.INSUFFICIENT, self.fx.outcome("acceptance.look").outcome)

    def test_verdict_off_headset_fails_a_device_requirement(self) -> None:
        self.fx.add("acceptance.look", "human_verdict", reviewer="terry", aspect="likeness", statement="Looks fine on the monitor")
        result = self.fx.outcome("acceptance.look")
        self.assertEqual(he.FAILED, result.outcome)
        self.assertIn("headset", " ".join(result.detail))

    def test_unchanged_asset_cannot_be_repassed_over_a_rejection(self) -> None:
        self.fx.add("acceptance.look", "human_verdict", status="rejected", reviewer="terry", aspect="likeness",
                    device="quest3", statement="Doesn't look like the concept", recordedAt="2026-12-16")
        self.assertEqual(he.REJECTED, self.fx.outcome("acceptance.look").outcome)
        self.fx.add("acceptance.look", "human_verdict", reviewer="terry", aspect="likeness", device="quest3",
                    statement="ok", recordedAt="2026-12-17")
        result = self.fx.outcome("acceptance.look")
        self.assertEqual(he.REJECTED, result.outcome)
        self.assertIn("change the asset before asking again", " ".join(result.detail))

    def test_new_sources_clear_a_rejection(self) -> None:
        self.fx.add("acceptance.look", "human_verdict", status="rejected", reviewer="terry", aspect="likeness",
                    device="quest3", statement="No", recordedAt="2026-12-16")
        self.fx.data["sources"][1]["sha256"] = fake_sha("anim pack v3")  # new animation pack, new fingerprint
        self.fx.save()
        self.fx.add("acceptance.look", "human_verdict", reviewer="terry", aspect="likeness", device="quest3",
                    statement="Now it moves right", recordedAt="2026-12-17")
        self.assertEqual(he.SATISFIED, self.fx.outcome("acceptance.look").outcome)

    def test_downstream_pass_over_open_upstream_warns(self) -> None:
        self.fx.add("gameplay.tests", "unity_editmode_tests", tool="unity", measurements={"total": 12, "passed": 12, "failed": 0})
        result = self.fx.evaluate()
        warning = [f for f in result.findings if f.code == "DOWNSTREAM_PASS_OVER_OPEN_UPSTREAM"]
        self.assertEqual(1, len(warning))
        self.assertIn("concept.views", warning[0].message)

    def test_structure_errors_are_reported(self) -> None:
        self.fx.data["sources"][0].pop("sha256")
        self.fx.data["evidence"].append({"id": "x", "requirement": "nope", "kind": "bogus", "status": "maybe"})
        self.fx.save()
        _, findings = self.fx.load()
        codes = {f.code for f in findings}
        for code in ("SOURCE_UNPINNED", "EVIDENCE_REQUIREMENT_UNKNOWN", "EVIDENCE_KIND_UNKNOWN",
                     "EVIDENCE_STATUS_INVALID", "EVIDENCE_UNFINGERPRINTED", "EVIDENCE_DATE_INVALID"):
            self.assertIn(code, codes)

    def test_hero_tier_must_declare_headset_acceptance(self) -> None:
        self.fx.data["requirements"] = [r for r in self.fx.data["requirements"] if r["kind"] != "human_acceptance"]
        self.fx.save()
        _, findings = self.fx.load()
        codes = {f.code for f in findings}
        self.assertIn("HUMAN_DEVICE_ACCEPTANCE_REQUIRED", codes)
        self.assertIn("TIER_STAGE_UNCOVERED", codes)

    def test_source_path_cannot_escape_repository(self) -> None:
        self.fx.data["sources"][0]["path"] = "../outside.png"
        self.fx.save()
        self.assertIn("SOURCE_PATH_INVALID", {f.code for f in self.fx.load()[1]})

    def test_external_sources_are_verified_under_asset_root(self) -> None:
        asset_root = self.fx.root / "pc"
        (asset_root / "pc").mkdir(parents=True)
        (asset_root / "pc/anim.fbx").write_bytes(b"not the pinned bytes")
        _, findings = self.fx.load(self.fx.context(asset_root=asset_root))
        self.assertIn("SOURCE_CHANGED", {f.code for f in findings})

    def test_expected_verdict_mismatch_fails_the_gate(self) -> None:
        self.fx.data["expectVerdict"] = "rejected"
        self.fx.save()
        code, out = run_gate("check", "--root", str(self.fx.root))
        self.assertEqual(2, code)
        self.assertIn("EXPECTED_VERDICT_MISMATCH", out)

    def test_evidence_ledger_file_is_merged(self) -> None:
        manifest, _ = self.fx.load()
        stub = he.evidence_stub(manifest, "gameplay.tests", self.fx.context(), kind="unity_editmode_tests",
                                recorded_by="gpt", recorded_at="2026-12-17")
        stub.update(status="pass", tool="unity", measurements={"total": 10, "passed": 10, "failed": 0})
        ledger = self.fx.root / "docs/project_art_plan/hero_assets/test_ship.evidence.json"
        ledger.write_text(json.dumps({"assetId": "test_ship", "evidence": [stub]}), encoding="utf-8")
        self.fx.data["evidenceLedger"] = "docs/project_art_plan/hero_assets/test_ship.evidence.json"
        self.fx.save()
        self.assertEqual(he.SATISFIED, self.fx.outcome("gameplay.tests").outcome)

    def test_stub_and_fingerprint_commands(self) -> None:
        code, out = run_gate("stub", "--root", str(self.fx.root), "--today", "2026-12-17",
                             str(self.fx.manifest_path), "acceptance.look", "--recorded-by", "claude-pc")
        self.assertEqual(0, code)
        stub = json.loads(out)
        self.assertEqual("human_verdict", stub["kind"])
        self.assertIn("reviewer", stub)
        code, out = run_gate("fingerprint", "--root", str(self.fx.root), str(self.fx.manifest_path), "geometry.budget")
        self.assertEqual(0, code)
        payload = json.loads(out)
        self.assertEqual(["concept"], payload["sources"])
        self.assertEqual(stub["sourceFingerprint"] != payload["sourceFingerprint"], True)

    def test_json_report_is_written(self) -> None:
        report = self.fx.root / "report.json"
        code, _ = run_gate("check", "--root", str(self.fx.root), "--json-report", str(report))
        self.assertEqual(0, code)
        payload = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual("incomplete", payload["assets"][0]["verdict"])
        self.assertEqual(8, len(payload["assets"][0]["requirements"]))

    def test_custom_requirement_kind_can_be_registered(self) -> None:
        @he.register_validator("always_ok_for_test")
        def _ok(req, ev, ctx, manifest):  # noqa: ANN001
            return []

        try:
            policy_path = self.fx.root / "docs/project_art_plan/hero_evidence_policy.json"
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            policy["requirementKinds"]["always_ok_for_test"] = {"defaultAccepts": ["dcc_measurement"]}
            policy_path.write_text(json.dumps(policy), encoding="utf-8")
            self.fx.data["requirements"].append({"id": "geometry.custom", "stage": "geometry", "kind": "always_ok_for_test",
                                                 "owner": "asset_production", "title": "Custom"})
            self.fx.save()
            self.fx.add("geometry.custom", "dcc_measurement", tool="blender")
            self.assertEqual(he.SATISFIED, self.fx.outcome("geometry.custom").outcome)
        finally:
            he.VALIDATORS.pop("always_ok_for_test", None)


class HeroEvidenceRuleTests(unittest.TestCase):
    """Placeholders, motion, frame timing and sticky rejections (2026-12-17 review)."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.temp_dir.name))

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # -- placeholders -------------------------------------------------------
    def test_obvious_fake_hashes_are_placeholders(self) -> None:
        for value in ("0" * 64, "a" * 64, "ab" * 32, "0123456789abcdef" * 4,
                      "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"):
            self.assertTrue(he.core.looks_like_placeholder_hash(value), value)
        self.assertFalse(he.core.looks_like_placeholder_hash(fake_sha("real file")))

    def test_placeholder_hash_blocks_acceptance(self) -> None:
        self.fx.data["sources"][1]["sha256"] = "0" * 64
        self.fx.save()
        self.fx.complete()
        result = self.fx.evaluate()
        outcomes = {r.id: r.outcome for r in result.requirements}
        self.assertEqual(he.INSUFFICIENT, outcomes["gameplay.tests"])
        self.assertEqual(he.SATISFIED, outcomes["geometry.budget"])  # does not rest on the animation pack
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        self.assertIn("SOURCE_PLACEHOLDER", {f.code for f in result.findings})

    def test_placeholder_flag_blocks_acceptance_even_with_a_real_looking_hash(self) -> None:
        self.fx.data["sources"][1]["placeholder"] = True
        self.fx.save()
        self.fx.complete()
        result = self.fx.evaluate()
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        self.assertIn("placeholder sources anim_pack", " ".join(
            d for r in result.requirements for d in r.detail))

    def test_placeholder_never_accepted_even_if_no_requirement_rests_on_it(self) -> None:
        self.fx.data["sources"].append({"id": "spare", "stage": "acceptance", "location": "external",
                                        "path": "pc/spare.bin", "sha256": "f" * 64})
        for req in self.fx.data["requirements"]:
            req["dependsOn"] = ["concept"]
        self.fx.save()
        self.fx.complete()
        result = self.fx.evaluate()
        self.assertTrue(all(r.outcome == he.SATISFIED for r in result.requirements), [r.to_dict() for r in result.requirements])
        self.assertEqual(he.VERDICT_INCOMPLETE, result.verdict)
        self.assertIn("PLACEHOLDER_BLOCKS_ACCEPTANCE", {f.code for f in result.findings})

    # -- motion -------------------------------------------------------------
    def test_moving_asset_needs_animation_and_movement_verdict(self) -> None:
        self.fx.data["motion"] = "animated"
        self.fx.save()
        codes = {f.code for f in self.fx.load()[1]}
        self.assertIn("MOTION_ANIMATION_REQUIRED", codes)
        self.assertIn("MOTION_ACCEPTANCE_REQUIRED", codes)
        self.fx.data["requirements"].append(
            {"id": "animation.clips", "stage": "animation", "kind": "clip_set", "owner": "asset_production",
             "title": "Clips", "params": {"clips": ["idle", "walk"], "looping": ["idle"]}})
        self.fx.data["requirements"].append(
            {"id": "acceptance.moves", "stage": "acceptance", "kind": "human_acceptance", "owner": "acceptance",
             "title": "Moves right in the headset", "params": {"aspect": "movement", "device": True}})
        self.fx.save()
        codes = {f.code for f in self.fx.load()[1] if f.severity == "error"}
        self.assertFalse(codes & {"MOTION_ANIMATION_REQUIRED", "MOTION_ACCEPTANCE_REQUIRED"})

    def test_hero_tier_must_declare_motion(self) -> None:
        self.fx.data.pop("motion")
        self.fx.save()
        self.assertIn("MOTION_REQUIRED", {f.code for f in self.fx.load()[1]})

    def test_clip_set_checks_clips_and_loops(self) -> None:
        self.fx.data["requirements"].append(
            {"id": "animation.clips", "stage": "animation", "kind": "clip_set", "owner": "asset_production",
             "title": "Clips", "params": {"clips": ["idle", "walk", "attack"], "looping": ["idle", "walk"], "minFrames": 8}})
        self.fx.save()
        self.fx.add("animation.clips", "blender_export_report", tool="blender",
                    measurements={"clips": [{"name": "idle", "loop": True, "frames": 30},
                                            {"name": "walk", "loop": False, "frames": 24},
                                            {"name": "attack", "loop": False, "frames": 4}]})
        result = self.fx.outcome("animation.clips")
        self.assertEqual(he.FAILED, result.outcome)
        joined = " ".join(result.detail)
        self.assertIn("walk must loop", joined)
        self.assertIn("attack is 4 frames", joined)
        self.fx.add("animation.clips", "blender_export_report", tool="blender", recordedAt="2026-12-18",
                    measurements={"clips": {"idle": {"loop": True, "frames": 30}, "walk": {"loop": True, "frames": 24},
                                            "attack": {"loop": False, "frames": 20}}})
        self.assertEqual(he.SATISFIED, self.fx.outcome("animation.clips").outcome)

    # -- frame timing -------------------------------------------------------
    def frame_timing_requirement(self, **params: Any) -> None:
        base = {"device": "quest3s", "targetHz": 72, "minDurationSeconds": 60}
        base.update(params)
        self.fx.data["requirements"].append(
            {"id": "performance.frames", "stage": "performance", "kind": "frame_timing", "owner": "verification",
             "title": "Frame timing", "params": base})
        self.fx.save()

    def capture(self, times: list[float], refresh: float = 72.0, name: str = "frames.csv") -> tuple[dict, dict]:
        path = self.fx.root / "captures" / name
        path.write_text("frame_time_ms\n" + "\n".join(str(t) for t in times) + "\n", encoding="utf-8")
        stats = he.frametiming.frame_stats(times, refresh)
        artifact = {"role": "frame_times", "path": f"captures/{name}", "location": "repo", "sha256": he.sha256_file(path)}
        return stats, artifact

    def test_fps_average_alone_never_satisfies_frame_timing(self) -> None:
        self.frame_timing_requirement()
        self.fx.add("performance.frames", "device_perf_capture", device="quest3s", build="1",
                    measurements={"fpsAverage": 72, "fpsP5": 71})
        result = self.fx.outcome("performance.frames")
        self.assertEqual(he.INSUFFICIENT, result.outcome)
        self.assertIn("only frame-rate averages", " ".join(result.detail))

    def test_fps_only_csv_is_refused(self) -> None:
        path = self.fx.root / "captures/fps.csv"
        path.write_text("time,fps\n0,72\n1,71\n", encoding="utf-8")
        with self.assertRaises(he.frametiming.FrameTimingError):
            he.frametiming.read_frame_times(path)

    def test_smooth_capture_satisfies_and_hitches_fail(self) -> None:
        self.frame_timing_requirement()
        stats, artifact = self.capture([13.8] * 4500)
        self.fx.add("performance.frames", "device_perf_capture", device="quest3s", build="1",
                    measurements={"frameTiming": stats}, artifacts=[artifact])
        self.assertEqual(he.SATISFIED, self.fx.outcome("performance.frames").outcome)
        hitchy = [13.8] * 4300 + [41.0] * 200  # each hitch misses two refreshes
        stats, artifact = self.capture(hitchy, name="hitchy.csv")
        self.assertGreater(stats["droppedFramePercent"], 1.0)
        self.fx.add("performance.frames", "device_perf_capture", device="quest3s", build="2", recordedAt="2026-12-18",
                    measurements={"frameTiming": stats}, artifacts=[artifact])
        result = self.fx.outcome("performance.frames")
        self.assertEqual(he.FAILED, result.outcome)
        self.assertIn("frames dropped", " ".join(result.detail))

    def test_frame_timing_summary_must_match_the_raw_file(self) -> None:
        self.frame_timing_requirement()
        stats, artifact = self.capture([13.8] * 4300 + [41.0] * 200)
        doctored = json.loads(json.dumps(stats))
        doctored["droppedFrames"] = 0
        doctored["droppedFramePercent"] = 0.0
        self.fx.add("performance.frames", "device_perf_capture", device="quest3s", build="1",
                    measurements={"frameTiming": doctored}, artifacts=[artifact])
        result = self.fx.outcome("performance.frames")
        self.assertEqual(he.FAILED, result.outcome)
        self.assertIn("does not match the raw file", " ".join(result.detail))

    def test_frame_timing_needs_the_named_device_and_refresh(self) -> None:
        self.frame_timing_requirement(targetHz=90)
        stats, artifact = self.capture([11.0] * 6000)  # fast enough, but captured at 72 Hz
        self.fx.add("performance.frames", "device_perf_capture", device="quest3", build="1",
                    measurements={"frameTiming": stats}, artifacts=[artifact])
        result = self.fx.outcome("performance.frames")
        self.assertEqual(he.INSUFFICIENT, result.outcome)
        joined = " ".join(result.detail)
        self.assertIn("needs quest3s", joined)
        self.assertIn("90 Hz", joined)

    def test_short_capture_is_insufficient(self) -> None:
        self.frame_timing_requirement()
        stats, artifact = self.capture([13.8] * 500)
        self.fx.add("performance.frames", "device_perf_capture", device="quest3s", build="1",
                    measurements={"frameTiming": stats}, artifacts=[artifact])
        self.assertEqual(he.INSUFFICIENT, self.fx.outcome("performance.frames").outcome)

    def test_hero_tier_needs_frame_timing(self) -> None:
        self.fx.data["tier"] = "C"
        self.fx.save()
        self.assertIn("FRAME_TIMING_REQUIRED", {f.code for f in self.fx.load()[1]})

    # -- sticky rejections --------------------------------------------------
    def test_rejection_is_not_cleared_by_rewording_the_requirement_or_waiting(self) -> None:
        self.fx.add("acceptance.look", "human_verdict", status="rejected", reviewer="terry", aspect="likeness",
                    device="quest3", statement="No", recordedAt="2026-12-16")
        self.fx.data["requirements"][-1]["title"] = "Reworded"
        self.fx.data["requirements"][-1]["params"]["requiresArtifacts"] = True
        self.fx.save()
        self.assertEqual(he.REJECTED, self.fx.outcome("acceptance.look", today=date(2028, 1, 1)).outcome)

    def test_ray_reach_limit(self) -> None:
        self.fx.data["requirements"][3]["params"]["rayReachMeters"] = {"max": 1.15}
        self.fx.data["requirements"][3]["params"]["raySockets"] = ["display_nav"]
        self.fx.save()
        self.fx.add("rig.helm", "unity_import_audit", tool="audit",
                    measurements={"sockets": ["seat_pilot", "control_throttle"], "reachMeters": {"control_throttle": 0.7},
                                  "rayReachMeters": {"display_nav": 1.3}})
        result = self.fx.outcome("rig.helm")
        self.assertEqual(he.FAILED, result.outcome)
        self.assertIn("display_nav ray reach 1.3 m, limit 1.15 m", " ".join(result.detail))


NUNIT = """<?xml version="1.0" encoding="utf-8"?>
<test-run id="2" testcasecount="{count}" result="Passed" start-time="{start}" engine-version="3.5.0.0" testmode="{mode}">
  <test-suite type="Assembly" name="Ziptide.Tests" fullname="Ziptide.Tests">
{cases}
  </test-suite>
</test-run>
"""


def nunit(mode: str, start: str, cases: list[tuple[str, str, str, dict[str, Any]]]) -> str:
    rows = []
    for name, result, category, props in cases:
        prop_xml = f'<property name="Category" value="{category}" />' + "".join(
            f'<property name="hero.{k}" value="{json.dumps(v) if isinstance(v, (list, dict)) else v}" />'.replace('"[', "'[").replace(']"', "]'")
            for k, v in props.items())
        rows.append(f'    <test-case name="{name}" fullname="Ziptide.Tests.{name}" result="{result}">'
                    f"<properties>{prop_xml}</properties></test-case>")
    return NUNIT.format(count=len(cases), start=start, mode=mode, cases="\n".join(rows))


class HeroEvidenceLocalIngestTests(unittest.TestCase):
    """hero_evidence_gate.py local: one command on the PC, nothing uploaded."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        base = Path(self.temp_dir.name)
        self.repo = base / "repo"
        (self.repo / "docs/project_art_plan/hero_assets").mkdir(parents=True)
        shutil.copy(POLICY, self.repo / "docs/project_art_plan/hero_evidence_policy.json")
        self.manifest = self.repo / "docs/project_art_plan/hero_assets/spike_stalker.hero.json"
        shutil.copy(SPIKE, self.manifest)
        self.pc = base / "pc"
        self.inbox = self.pc / "Builds/HeroEvidence/spike_stalker"
        for folder in ("unity", "blender", "visual/captures", "quest", "decisions"):
            (self.inbox / folder).mkdir(parents=True)
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.sources = {s["id"]: s["path"] for s in data["sources"]}
        for sid, rel in self.sources.items():
            path = self.pc / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(make_png(800, 800, 0x30) if rel.endswith(".png") else f"{sid} v02 bytes".encode())
        self.later = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(timespec="seconds")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_local(self, *extra: str) -> tuple[int, str]:
        return run_gate("local", "spike_stalker", "--root", str(self.repo), "--asset-root", str(self.pc),
                        "--today", "2026-12-17", "--recorded-by", "gpt", *extra)

    def outcomes(self, ledger: Path | None = None) -> dict[str, str]:
        ledger = ledger or self.inbox / "ledger.hero-evidence.json"
        records = json.loads(ledger.read_text(encoding="utf-8"))["evidence"]
        ctx = he.Context(root=self.repo, policy=he.load_policy(self.repo / "docs/project_art_plan/hero_evidence_policy.json"),
                         asset_root=self.pc, today=date(2026, 12, 17))
        manifest, findings = he.load_manifest(self.manifest, ctx, records)
        assert manifest is not None
        result = he.evaluate_manifest(manifest, findings, ctx)
        self.result = result
        return {r.id: r.outcome for r in result.requirements}

    def write_unity_results(self) -> None:
        (self.inbox / "unity/editmode-results.xml").write_text(nunit("EditMode", self.later, [
            ("ImportsWithoutErrors", "Passed", "SpikeStalker.Import", {}),
            ("PrefabHasAnimator", "Passed", "SpikeStalker.Import", {}),
            ("SomethingElse", "Passed", "Core", {}),
        ]), encoding="utf-8")
        (self.inbox / "unity/playmode-results.xml").write_text(nunit("PlayMode", self.later, [
            ("WalksToTarget", "Passed", "SpikeStalker.Movement",
             {"footSlideMetersPerSecond": 0.02, "clipSpeedRatio": 1.0, "turnInPlace": "true",
              "movementDriver": "root_motion", "telegraphBeforeHitSeconds": 0.4}),
            ("TurnsInPlace", "Passed", "SpikeStalker.Movement", {}),
            ("StrikesPlayer", "Passed", "SpikeStalker.Combat", {}),
            ("TakesDamage", "Passed", "SpikeStalker.Combat", {}),
        ]), encoding="utf-8")

    def test_spike_stalker_v02_real_world_case_is_incomplete(self) -> None:
        """Imported, movement and combat tests pass, no headset or visual acceptance."""
        self.write_unity_results()
        code, out = self.run_local("--pin")
        self.assertEqual(hero_evidence_gate.EXIT_INCOMPLETE, code, out)
        self.assertIn("HERO_EVIDENCE_LOCAL_VERDICT spike_stalker=INCOMPLETE", out)
        outcomes = self.outcomes()
        for rid in ("gameplay.import", "gameplay.movement_tests", "gameplay.combat_tests",
                    "gameplay.editmode_suite", "gameplay.locomotion"):
            self.assertEqual(he.SATISFIED, outcomes[rid], (rid, out))
        self.assertNotEqual(he.SATISFIED, outcomes["acceptance.likeness_headset"])
        self.assertNotEqual(he.SATISFIED, outcomes["acceptance.movement_headset"])
        self.assertEqual(he.MISSING, outcomes["geometry.reference_plate"])
        pinned = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.assertFalse(any(s.get("placeholder") for s in pinned["sources"]))
        self.assertEqual(he.sha256_file(self.pc / self.sources["mesh_glb"]),
                         next(s for s in pinned["sources"] if s["id"] == "mesh_glb")["sha256"])
        self.assertEqual(2, pinned["version"])  # placeholders replaced, not a new asset version

    def test_without_pin_placeholder_sources_keep_it_incomplete(self) -> None:
        self.write_unity_results()
        code, out = self.run_local()
        self.assertEqual(hero_evidence_gate.EXIT_INCOMPLETE, code)
        self.assertIn("rerun with --pin", out)
        self.assertEqual(he.INSUFFICIENT, self.outcomes()["gameplay.import"])

    def test_ledger_holds_hashes_and_numbers_never_files(self) -> None:
        self.write_unity_results()
        self.run_local("--pin")
        ledger = json.loads((self.inbox / "ledger.hero-evidence.json").read_text(encoding="utf-8"))
        self.assertEqual("ziptide.hero_evidence_ledger/1", ledger["schema"])
        for record in ledger["evidence"]:
            for artifact in record["artifacts"]:
                self.assertEqual("external", artifact["location"])
                self.assertFalse(Path(artifact["path"]).is_absolute())
                self.assertEqual(64, len(artifact["sha256"]))
        self.assertEqual([], [p for p in self.repo.rglob("*") if p.suffix in (".glb", ".fbx", ".xml", ".csv")])

    def test_check_counts_a_ledger(self) -> None:
        self.write_unity_results()
        self.run_local("--pin")
        code, out = run_gate("check", "--root", str(self.repo), "--asset-root", str(self.pc), "--today", "2026-12-17",
                             "--ledger", str(self.inbox / "ledger.hero-evidence.json"))
        self.assertIn("[SATISFIED   ] gameplay    gameplay.import", out)

    def test_failed_test_case_fails_the_requirement(self) -> None:
        (self.inbox / "unity/playmode-results.xml").write_text(nunit("PlayMode", self.later, [
            ("StrikesPlayer", "Failed", "SpikeStalker.Combat", {}),
            ("TakesDamage", "Passed", "SpikeStalker.Combat", {}),
        ]), encoding="utf-8")
        code, _ = self.run_local("--pin")
        self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code)
        self.assertEqual(he.FAILED, self.outcomes()["gameplay.combat_tests"])

    def test_results_older_than_the_model_are_stale(self) -> None:
        earlier = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(timespec="seconds")
        (self.inbox / "unity/editmode-results.xml").write_text(nunit("EditMode", earlier, [
            ("ImportsWithoutErrors", "Passed", "SpikeStalker.Import", {})]), encoding="utf-8")
        self.run_local("--pin")
        self.assertEqual(he.STALE, self.outcomes()["gameplay.import"])

    def test_blender_report_feeds_budget_sockets_and_clips(self) -> None:
        mesh_sha = he.sha256_file(self.pc / self.sources["mesh_glb"])
        anim_sha = he.sha256_file(self.pc / self.sources["anim_fbx"])
        measurements = {"tris": {"lod0": 14200, "lod1": 6000, "lod2": 3000}, "materials": 2, "textureMaxPx": 2048,
                        "originAtFeet": True, "forwardAxis": "+Z", "movingPartsSeparate": True,
                        "skinnedMeshRenderers": 1, "maxInfluences": 4, "bones": 24,
                        "sockets": ["head", "gaze", "mouth", "weak_point", "foot_fl", "foot_fr", "foot_bl", "foot_br",
                                    "vfx_windup", "audio_voice"]}
        (self.inbox / "blender/mesh.json").write_text(json.dumps({
            "schema": "ziptide.blender_export_report/1", "tool": "blender 4.2 export_report.py",
            "exportedAt": self.later, "file": {"path": self.sources["mesh_glb"], "sha256": mesh_sha},
            "measurements": measurements}), encoding="utf-8")
        clips = [{"name": n, "loop": n in ("idle", "walk", "run"), "frames": 24} for n in
                 ["idle", "alert", "walk", "run", "turn_in_place", "attack_windup", "attack_strike", "attack_recover",
                  "hit_light", "stun", "disabled"]]
        (self.inbox / "blender/anim.json").write_text(json.dumps({
            "schema": "ziptide.blender_export_report/1", "tool": "blender 4.2 export_report.py",
            "exportedAt": self.later, "file": {"path": self.sources["anim_fbx"], "sha256": anim_sha},
            "measurements": {"clips": clips}}), encoding="utf-8")
        self.run_local("--pin")
        outcomes = self.outcomes()
        for rid in ("geometry.budget", "rig.skeleton", "rig.sockets", "animation.clip_set"):
            self.assertEqual(he.SATISFIED, outcomes[rid], rid)
        measurements["tris"]["lod0"] = 15000
        (self.inbox / "blender/mesh.json").write_text(json.dumps({
            "schema": "ziptide.blender_export_report/1", "tool": "blender", "exportedAt": self.later,
            "file": {"path": self.sources["mesh_glb"], "sha256": mesh_sha}, "measurements": measurements}), encoding="utf-8")
        self.run_local()
        self.assertEqual(he.FAILED, self.outcomes()["geometry.budget"])

    def test_blender_report_of_another_file_is_stale(self) -> None:
        (self.inbox / "blender/mesh.json").write_text(json.dumps({
            "schema": "ziptide.blender_export_report/1", "tool": "blender", "exportedAt": self.later,
            "file": {"path": self.sources["mesh_glb"], "sha256": fake_sha("an older export")},
            "measurements": {"tris": {"lod0": 100}}}), encoding="utf-8")
        _, out = self.run_local("--pin")
        self.assertIn("different mesh_glb", out)
        self.assertEqual(he.STALE, self.outcomes()["geometry.budget"])

    def write_capture(self, name: str, times: list[float], refresh: float, device: str = "quest3s") -> None:
        (self.inbox / f"quest/{name}.csv").write_text(
            "frame_time_ms\n" + "\n".join(str(t) for t in times) + "\n", encoding="utf-8")
        (self.inbox / f"quest/{name}.json").write_text(json.dumps({
            "capture": name, "device": device, "build": "0.9.2-dev", "refreshHz": refresh, "capturedAt": self.later,
            "measurements": {"simultaneousCount": 3, "skinnedRenderersVisible": 4}}), encoding="utf-8")

    def test_quest_frame_timing_is_computed_from_the_raw_file(self) -> None:
        self.write_capture("baseline_72", [13.8] * 4500, 72)
        self.write_capture("enhanced_90", [11.0] * 4000 + [33.0] * 200, 90)
        self.run_local("--pin")
        outcomes = self.outcomes()
        self.assertEqual(he.SATISFIED, outcomes["performance.frame_timing_72"])
        self.assertEqual(he.SATISFIED, outcomes["performance.load"])
        self.assertEqual(he.FAILED, outcomes["performance.frame_timing_90"])  # reported, optional
        self.assertNotEqual(he.VERDICT_REJECTED, self.result.verdict)

    def test_fps_only_quest_report_is_refused(self) -> None:
        (self.inbox / "quest/baseline_72.csv").write_text("second,fps\n1,72\n2,72\n", encoding="utf-8")
        (self.inbox / "quest/baseline_72.json").write_text(json.dumps({"device": "quest3s", "build": "1", "refreshHz": 72}),
                                                           encoding="utf-8")
        _, out = self.run_local("--pin")
        self.assertIn("only frame-rate averages", out)
        self.assertEqual(he.MISSING, self.outcomes()["performance.frame_timing_72"])

    def test_human_decisions_are_ingested(self) -> None:
        (self.inbox / "decisions/likeness.json").write_text(json.dumps({
            "schema": "ziptide.hero_decision/1", "aspect": "likeness", "verdict": "accept", "reviewer": "terry",
            "device": "quest3s", "build": "0.9.2-dev", "statement": "That's the concept.",
            "decidedAt": self.later}), encoding="utf-8")
        (self.inbox / "decisions/movement.json").write_text(json.dumps({
            "schema": "ziptide.hero_decision/1", "requirement": "acceptance.movement_headset", "verdict": "reject",
            "reviewer": "terry", "device": "quest3s", "build": "0.9.2-dev",
            "statement": "Still slides on turns.", "decidedAt": self.later}), encoding="utf-8")
        code, _ = self.run_local("--pin")
        outcomes = self.outcomes()
        self.assertEqual(he.SATISFIED, outcomes["acceptance.likeness_headset"])
        self.assertEqual(he.REJECTED, outcomes["acceptance.movement_headset"])
        self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code)

    def test_decision_by_an_agent_does_not_count(self) -> None:
        (self.inbox / "decisions/likeness.json").write_text(json.dumps({
            "schema": "ziptide.hero_decision/1", "aspect": "likeness", "verdict": "accept", "reviewer": "gpt",
            "device": "quest3s", "build": "1", "statement": "Looks fine", "decidedAt": self.later}), encoding="utf-8")
        self.run_local("--pin")
        self.assertNotEqual(he.SATISFIED, self.outcomes()["acceptance.likeness_headset"])
        detail = " ".join(next(r for r in self.result.requirements if r.id == "acceptance.likeness_headset").detail)
        self.assertIn("reviewer gpt is not a named human reviewer", detail)

    def test_reference_plate_and_captures_are_ingested(self) -> None:
        concept = self.pc / self.sources["concept_hero"]
        render = self.inbox / "visual/render.png"
        render.write_bytes(make_png(400, 400, 0x90))
        reference_plate.write_plate(concept, render, self.inbox / "visual/plate.svg",
                                    metadata_path=self.inbox / "visual/plate.json")
        for role in ("front", "side", "back", "three_quarter"):
            (self.inbox / f"visual/captures/{role}.png").write_bytes(make_png(600, 600))
        self.run_local("--pin")
        outcomes = self.outcomes()
        self.assertEqual(he.SATISFIED, outcomes["geometry.reference_plate"])
        self.assertEqual(he.SATISFIED, outcomes["appearance.unity_captures"])

    def test_inbox_inside_the_repository_is_refused(self) -> None:
        inside = self.repo / "inbox"
        inside.mkdir()
        code, out = run_gate("local", "spike_stalker", "--root", str(self.repo), "--asset-root", str(self.repo),
                             "--inbox", str(inside))
        self.assertEqual(hero_evidence_gate.EXIT_OPERATIONAL_ERROR, code)
        self.assertIn("inside the repository", out)

    def test_local_needs_an_asset_root(self) -> None:
        code, out = run_gate("local", "spike_stalker", "--root", str(self.repo))
        self.assertEqual(hero_evidence_gate.EXIT_OPERATIONAL_ERROR, code)
        self.assertIn("--asset-root", out)


class HeroAcceptanceTemplateTests(unittest.TestCase):
    CLASSES = ("ship", "vehicle", "weapon", "suit", "machinery", "creature", "companion", "level")

    def test_every_class_has_a_template(self) -> None:
        self.assertEqual(sorted(self.CLASSES), he.templates.list_templates(REPO_ROOT))

    def test_each_template_makes_a_valid_incomplete_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "docs/project_art_plan").mkdir(parents=True)
            shutil.copy(POLICY, root / "docs/project_art_plan/hero_evidence_policy.json")
            shutil.copy(MORPHOLOGY, root / "docs/project_art_plan/hero_morphology.json")
            shutil.copy(REPO_ROOT / "docs/project_art_plan/forge_level_evidence.json",
                        root / "docs/project_art_plan/forge_level_evidence.json")
            shutil.copytree(REPO_ROOT / "docs/project_art_plan/hero_templates", root / "docs/project_art_plan/hero_templates")
            code, out = run_gate("new", "--root", str(root), "--template", "creature", "--asset-id", "no_body")
            self.assertEqual(1, code, out)
            self.assertIn("needs --morphology", out)
            for cls in self.CLASSES:
                body = ["--morphology", "quadruped"] if cls == "creature" else []
                code, out = run_gate("new", "--root", str(root), "--template", cls, "--asset-id", f"test_{cls}",
                                     "--display-name", f"Test {cls}", *body)
                self.assertEqual(0, code, out)
            code, out = run_gate("check", "--root", str(root), "--today", "2026-12-17")
            self.assertEqual(0, code, out)
            for cls in self.CLASSES:
                self.assertIn(f"test_{cls}=incomplete", out)
                data = json.loads((root / f"docs/project_art_plan/hero_assets/test_{cls}.hero.json").read_text(encoding="utf-8"))
                self.assertNotIn("{{", json.dumps(data))
                self.assertTrue(all(s["placeholder"] for s in data["sources"]))
                kinds = {r["kind"] for r in data["requirements"] if r.get("required", True)}
                self.assertIn("frame_timing", kinds)
                self.assertIn("human_acceptance", kinds)
                if data.get("motion") != "static":
                    self.assertTrue(kinds & {"clip_set", "clip_roles"}, cls)
                if cls in ("creature", "companion"):
                    self.assertEqual(2, data["dependencyModel"])
                    self.assertIn("socket_roles", kinds)
            code, out = run_gate("new", "--root", str(root), "--template", "ship", "--asset-id", "test_ship")
            self.assertEqual(1, code)
            self.assertIn("already exists", out)

    def test_templates_use_terrys_decided_numbers(self) -> None:
        for cls in self.CLASSES:
            data = json.loads((REPO_ROOT / f"docs/project_art_plan/hero_templates/{cls}.template.json").read_text(encoding="utf-8"))
            timing = [r for r in data["requirements"] if r["kind"] == "frame_timing"]
            self.assertEqual({72: True, 90: False}, {r["params"]["targetHz"]: r.get("required", True) for r in timing})
            self.assertTrue(all(r["params"]["device"] == "quest3s" for r in timing))
            for req in data["requirements"]:
                params = req.get("params", {})
                if "reachMeters" in params:
                    self.assertEqual({"min": 0.55, "max": 0.95}, params["reachMeters"], cls)
                if "rayReachMeters" in params:
                    self.assertEqual({"max": 1.15}, params["rayReachMeters"], cls)

    def test_bad_asset_id_is_refused(self) -> None:
        with self.assertRaises(he.HeroEvidenceError):
            he.templates.instantiate({"template": {}, "sources": []}, "Bad Id", "x")


if __name__ == "__main__":
    unittest.main()
