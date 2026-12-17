from __future__ import annotations

import contextlib
import io
import json
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from datetime import date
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
            "version": 1,
            "sources": [
                {"id": "concept", "stage": "concept", "path": "concepts/hero.png", "sha256": he.sha256_file(self.concept)},
                {"id": "anim_pack", "stage": "animation", "location": "external", "path": "pc/anim.fbx", "sha256": "a" * 64},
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

    def test_repository_gate_passes_with_expected_example_verdicts(self) -> None:
        code, out = run_gate("check", "--root", str(REPO_ROOT), "--today", "2026-12-17")
        self.assertEqual(0, code, out)
        self.assertIn("spike_stalker=rejected", out)
        self.assertIn("ship_mk2_architect_hero=incomplete", out)

    def test_spike_stalker_green_tests_never_prove_headset_likeness(self) -> None:
        ctx = he.Context(root=REPO_ROOT, policy=he.load_policy(POLICY), today=date(2026, 12, 17))
        path = REPO_ROOT / "docs/project_art_plan/hero_assets/spike_stalker.hero.json"
        manifest, findings = he.load_manifest(path, ctx)
        assert manifest is not None
        result = he.evaluate_manifest(manifest, findings, ctx)
        by_id = {r.id: r for r in result.requirements}
        self.assertEqual(he.VERDICT_REJECTED, result.verdict)
        self.assertEqual(he.SATISFIED, by_id["gameplay.editmode_suite"].outcome)
        self.assertEqual(he.REJECTED, by_id["acceptance.likeness_headset"].outcome)
        self.assertEqual(he.REJECTED, by_id["acceptance.movement_headset"].outcome)
        self.assertTrue(any("cannot prove this" in d for d in by_id["acceptance.likeness_headset"].detail))
        self.assertEqual(he.MISSING, by_id["gameplay.locomotion"].outcome)
        self.assertEqual(he.MISSING, by_id["animation.clip_set"].outcome)
        codes = {f.code for f in result.findings}
        self.assertIn("DOWNSTREAM_PASS_OVER_OPEN_UPSTREAM", codes)
        self.assertFalse(result.errors)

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
        self.assertEqual(he.SATISFIED, {r.id: r for r in result.requirements}["concept.views"].outcome)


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
        self.fx.data["sources"][1]["sha256"] = "b" * 64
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

    def test_metric_not_measured_fails(self) -> None:
        self.fx.add("geometry.budget", "dcc_measurement", tool="blender", measurements={"forwardAxis": "+Z"})
        self.assertIn("tris.lod0 was not measured", " ".join(self.fx.outcome("geometry.budget").detail))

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
        self.fx.data["sources"][1]["sha256"] = "c" * 64  # new animation pack, so a new fingerprint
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


if __name__ == "__main__":
    unittest.main()
