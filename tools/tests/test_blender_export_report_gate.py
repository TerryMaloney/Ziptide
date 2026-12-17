"""Tests for the Blender export report (schema ziptide.blender_export_report/1).

Three layers:

- the pure contract in tools/hero_evidence/blender_report.py (no Blender needed, runs in CI);
- how `hero_evidence_gate.py local` reads a producer report, including properties the
  producer left incomplete (no Blender needed, runs in CI);
- the producer itself, tools/art_pipeline/blender_export_report.py, on a small synthetic
  creature. That needs Blender's Python (`import bpy`); CI has none, so it is skipped there
  and runs wherever bpy is importable (pip install bpy, or Blender's own Python).
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import hero_evidence as he  # noqa: E402
import hero_evidence_gate  # noqa: E402
from hero_evidence import blender_report as br  # noqa: E402
from hero_evidence import ingest  # noqa: E402

POLICY = REPO_ROOT / "docs/project_art_plan/hero_evidence_policy.json"
# v02 frozen: these tests feed the v02 contract (mesh_glb, anim_fbx, sockets, clip_set).
SPIKE = TOOLS_DIR / "tests/fixtures/hero_evidence/spike_stalker_v02.hero.json"
PRODUCER = TOOLS_DIR / "art_pipeline/blender_export_report.py"
FIXTURE_BUILDER = TOOLS_DIR / "tests/fixtures/blender_export_report/build_fixture_creature.py"

HAVE_BPY = importlib.util.find_spec("bpy") is not None


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def run_gate(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = hero_evidence_gate.main(list(args))
    return code, out.getvalue()


def full_builder() -> br.ReportBuilder:
    """A builder with every property measured, values like the fixture creature's."""
    b = br.ReportBuilder()
    values: dict[str, Any] = {
        "triangles": 36, "vertices": 24, "meshObjects": 3,
        "tris.lod0": 36, "lodGroups": {"lod0": ["Body_LOD0"]},
        "materials": 1, "materialNames": ["Hide"], "emptyMaterialSlots": 0,
        "textureMaxPx": 2048, "textures": [{"name": "hide.png", "px": [2048, 2048]}],
        "boundsMeters": {"min": [-0.3, -0.5, 0.0], "max": [0.3, 0.3, 0.9]}, "heightMeters": 0.9,
        "originAtFeet": True, "forwardAxisBlender": "-Y", "movingPartsSeparate": True,
        "armatures": 1, "bones": 3, "boneNames": ["root", "hips", "head"],
        "skinnedMeshRenderers": 1, "maxInfluences": 1, "verticesOverFourInfluences": 0, "unweightedVertices": 0,
        "skeleton": {"Rig": {"rootBone": "root"}},
        "fileAxes": {"up": "+Y", "front": "+Z", "coord": "+X", "unitScaleFactor": 100.0},
        "sockets": ["head"], "socketParents": {"head": "bone:head"},
        "clips": [{"name": "idle", "frames": 24, "loop": True}],
        "rootMotion": {"maxNetHorizontalMeters": 0.0, "clipsWithRootMotion": [], "clipsInPlace": ["idle"]},
        "clipping": {"framesSampled": 24, "maxGroundPenetrationMeters": 0.0, "framesBelowGround": 0},
    }
    for key, value in values.items():
        b.measured(key, value)
    b.missing("tris.lod1", "no object named *_LOD1 in the exported file")
    b.derive("forwardAxis", "+Z", br.UNITY_AXIS_RULE)
    return b


def build(b: br.ReportBuilder, path: str = "art_intake/creature/v01/creature.fbx", **producer: Any) -> dict[str, Any]:
    return b.build(
        tool="blender 5.3.1 blender_export_report.py v1",
        exported_at="2026-12-17T18:00:00Z",
        file={"path": path, "sha256": sha("export")},
        sources=[],
        producer={"name": br.PRODUCER_NAME, "version": br.PRODUCER_VERSION, "sha256": sha("script"), **producer},
        reimport={"format": "fbx"},
    )


class BlenderReportContractTests(unittest.TestCase):
    """What makes a report honest, checked without Blender."""

    def test_schema_matches_what_ingestion_reads(self) -> None:
        self.assertEqual("ziptide.blender_export_report/1", br.SCHEMA)
        self.assertEqual(br.SCHEMA, ingest.BLENDER_SCHEMA)

    def test_complete_report_validates(self) -> None:
        report = build(full_builder())
        self.assertEqual([], br.validate_report(report))
        measured, incomplete = br.coverage(report)
        self.assertEqual(sorted(br.PROPERTIES), sorted(measured))
        self.assertEqual([], incomplete)
        self.assertEqual({"tris.lod1": "no object named *_LOD1 in the exported file"}, report["incomplete"])
        self.assertTrue(report["thresholds"]["provisional"])

    def test_every_property_must_be_measured_or_marked_incomplete(self) -> None:
        b = full_builder()
        del b.measurements["textureMaxPx"]
        with self.assertRaisesRegex(br.ReportError, "textureMaxPx is neither measured nor marked incomplete"):
            build(b)
        b.missing("textureMaxPx", "no image texture is connected to the materials")
        report = build(b)
        self.assertEqual(["textureMaxPx"], br.coverage(report)[1])

    def test_placeholder_values_are_not_measurements(self) -> None:
        b = br.ReportBuilder()
        for value in (None, "unknown", "TBD", "", float("nan")):
            with self.assertRaises(br.ReportError):
                b.measured("materials", value)
        report = build(full_builder())
        report["measurements"]["tris"]["lod0"] = "tbd"
        self.assertIn("measurements.tris.lod0 holds a placeholder, not a measurement", br.validate_report(report))

    def test_incomplete_needs_a_reason_and_cannot_overlap_a_measurement(self) -> None:
        b = br.ReportBuilder()
        with self.assertRaises(br.ReportError):
            b.missing("materials", "  ")
        b.measured("materials", 2)
        with self.assertRaises(br.ReportError):
            b.missing("materials", "not read")
        report = build(full_builder())
        report["incomplete"]["materials"] = "said twice"
        self.assertIn("materials is both measured and incomplete", br.validate_report(report))

    def test_unknown_incomplete_property_is_refused(self) -> None:
        report = build(full_builder())
        report["incomplete"]["vibes"] = "not a property"
        self.assertIn("incomplete.vibes is not a known property", br.validate_report(report))

    def test_derived_values_must_be_in_measurements(self) -> None:
        report = build(full_builder())
        report["derived"]["handedness"] = "made up"
        self.assertIn("derived handedness is not in measurements", br.validate_report(report))
        report["derived"] = {"clips[].loop": br.LOOP_RULE}
        self.assertEqual([], br.validate_report(report))

    def test_file_must_be_relative_and_pinned(self) -> None:
        for bad in ("C:/Ziptide-gpt/art_intake/a.fbx", "C:\\Ziptide\\a.fbx", "/home/a.fbx", "../a.fbx", "art\\a.fbx"):
            report = build(full_builder())
            report["file"]["path"] = bad
            self.assertIn("file.path must be a forward-slash path under the asset root", br.validate_report(report), bad)
        report = build(full_builder())
        report["file"]["sha256"] = "abc"
        self.assertIn("file.sha256 is not a sha256", br.validate_report(report))
        report = build(full_builder())
        report["exportedAt"] = "2026-12-17"
        self.assertIn("exportedAt must be a full UTC time", br.validate_report(report))

    def test_producer_must_pin_its_own_script(self) -> None:
        report = build(full_builder())
        del report["producer"]["sha256"]
        self.assertIn("producer.sha256 is missing", br.validate_report(report))

    def test_hand_written_report_keeps_the_basic_rules_only(self) -> None:
        """Reports from other tools (or the examples in PR #123's tests) need no full coverage."""
        report = {"schema": br.SCHEMA, "tool": "blender", "exportedAt": "2026-12-17T18:00:00Z",
                  "file": {"path": "art/a.glb", "sha256": sha("a")}, "measurements": {"tris": {"lod0": 100}}}
        self.assertEqual([], br.validate_report(report))

    def test_write_refuses_a_broken_report(self) -> None:
        report = build(full_builder())
        report["measurements"]["bones"] = "?"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "r.json"
            with self.assertRaises(br.ReportError):
                br.write_report(target, report)
            self.assertFalse(target.exists())

    def test_strip_incomplete(self) -> None:
        measurements = {"tris": {"lod0": 10, "lod1": 5}, "materials": 2}
        removed = br.strip_incomplete(measurements, {"tris.lod1": "why", "textureMaxPx": "why"})
        self.assertEqual(["tris.lod1"], removed)
        self.assertEqual({"tris": {"lod0": 10}, "materials": 2}, measurements)

    def test_relative_posix_refuses_files_outside_the_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            (root / "a").mkdir(parents=True)
            self.assertEqual("a/b.fbx", br.relative_posix(root / "a/b.fbx", root))
            with self.assertRaises(br.ReportError):
                br.relative_posix(Path(tmp) / "elsewhere.fbx", root)


class BlenderReportMathTests(unittest.TestCase):
    """Axis, loop seam, root motion and clipping summaries."""

    def test_axis_mapping_matches_the_repo_fbx_convention(self) -> None:
        # Repo note: Blender -Y forward maps to Unity +Z.
        self.assertEqual("+Z", br.unity_axis("-Y"))
        self.assertEqual("+Y", br.unity_axis("+Z"))
        self.assertEqual("-X", br.unity_axis("+X"))
        self.assertIsNone(br.unity_axis(None))
        self.assertEqual("-Y", br.dominant_axis([0.05, -0.6, 0.3], horizontal_only=True))
        self.assertIsNone(br.dominant_axis([0.5, 0.4, 0.0]))  # diagonal: no clear forward
        self.assertEqual("+Y", br.fbx_axis_name(1, 1))
        self.assertIsNone(br.fbx_axis_name(3, 1))

    @staticmethod
    def pose(angle_deg: float, z: float = 1.0, x: float = 0.0) -> br.Pose:
        import math
        half = math.radians(angle_deg) / 2
        return {"root": ((x, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0)),
                "hips": ((x, 0.0, z), (math.cos(half), math.sin(half), 0.0, 0.0))}

    def test_loop_seam_detects_a_clean_and_a_broken_wrap(self) -> None:
        cycle = [self.pose(a) for a in (0, 5, 10, 5)]  # ends one step away from the start
        self.assertTrue(br.loop_seam(cycle, "root")["seamless"])
        broken = [self.pose(a) for a in (0, 5, 10, 15, 20, 25, 30)]  # never comes back
        seam = br.loop_seam(broken, "root")
        self.assertFalse(seam["seamless"])
        self.assertGreater(seam["wrapRotationDegrees"], 25)

    def test_loop_seam_ignores_forward_travel_of_the_root(self) -> None:
        walk = [self.pose(a, x=0.1 * i) for i, a in enumerate((0, 5, 10, 5))]
        self.assertTrue(br.loop_seam(walk, "root")["seamless"])
        with self.assertRaises(br.ReportError):
            br.loop_seam([self.pose(0)], "root")

    def test_root_motion(self) -> None:
        in_place = br.root_motion([(0, 0, 0), (0.005, 0, 0.02), (0, 0, 0)], fps=30)
        self.assertTrue(in_place["inPlace"])
        forward = br.root_motion([(0, -0.1 * i, 0) for i in range(11)], fps=10)
        self.assertFalse(forward["inPlace"])
        self.assertEqual([0.0, -1.0, 0.0], forward["deltaMeters"])
        self.assertAlmostEqual(1.0, forward["speedMetersPerSecond"])
        self.assertNotIn("speedMetersPerSecond", br.root_motion([(0, 0, 0), (0, 0, 0)], fps=0))

    def test_clipping_summary_counts_ground_and_new_self_intersections(self) -> None:
        frames = [
            {"frame": 1, "minZ": 0.0, "groundPenetrationMeters": 0.0, "selfIntersectingPairs": 4},
            {"frame": 2, "minZ": -0.05, "groundPenetrationMeters": 0.05, "selfIntersectingPairs": 7},
            {"frame": 3, "minZ": -0.005, "groundPenetrationMeters": 0.005, "selfIntersectingPairs": 4},
        ]
        s = br.clipping_summary(frames, rest_pairs=4)
        self.assertEqual(3, s["framesSampled"])
        self.assertEqual(0.05, s["maxGroundPenetrationMeters"])
        self.assertEqual(1, s["framesBelowGround"])  # 5 mm is inside the 1 cm tolerance
        self.assertEqual(3, s["maxNewSelfIntersectingPairs"])
        self.assertEqual(1, s["framesWithNewSelfIntersections"])
        unmeasured = br.clipping_summary([dict(f, selfIntersectingPairs=None) for f in frames], rest_pairs=None)
        self.assertNotIn("maxNewSelfIntersectingPairs", unmeasured)
        with self.assertRaises(br.ReportError):
            br.clipping_summary([], rest_pairs=0)
        merged = br.merge_clipping({"walk": s, "idle": s}, rest_pairs=4)
        self.assertEqual(6, merged["framesSampled"])
        self.assertEqual(4, merged["restSelfIntersectingPairs"])
        self.assertNotIn("restSelfIntersectingPairs", br.merge_clipping({"walk": unmeasured}, rest_pairs=None))


class BlenderReportIngestTests(unittest.TestCase):
    """`hero_evidence_gate.py local` reading producer reports for the SpikeStalker manifest."""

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
        (self.inbox / "blender").mkdir(parents=True)
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.sources = {s["id"]: s["path"] for s in data["sources"]}
        for sid, rel in self.sources.items():
            path = self.pc / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"{sid} bytes".encode())
        self.later = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(timespec="seconds")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_local(self) -> tuple[int, str]:
        return run_gate("local", "spike_stalker", "--root", str(self.repo), "--asset-root", str(self.pc),
                        "--today", "2026-12-17", "--recorded-by", "gpt", "--pin")

    def outcomes(self) -> tuple[dict[str, str], list[dict[str, Any]]]:
        records = json.loads((self.inbox / "ledger.hero-evidence.json").read_text(encoding="utf-8"))["evidence"]
        ctx = he.Context(root=self.repo, policy=he.load_policy(self.repo / "docs/project_art_plan/hero_evidence_policy.json"),
                         asset_root=self.pc, today=date(2026, 12, 17))
        manifest, findings = he.load_manifest(self.manifest, ctx, records)
        assert manifest is not None
        result = he.evaluate_manifest(manifest, findings, ctx)
        return {r.id: r.outcome for r in result.requirements}, records

    def producer_report(self, source_id: str, b: br.ReportBuilder) -> dict[str, Any]:
        rel = self.sources[source_id]
        report = b.build(
            tool="blender 5.3.1 blender_export_report.py v1", exported_at=self.later,
            file={"path": rel, "sha256": he.sha256_file(self.pc / rel)}, sources=[],
            producer={"name": br.PRODUCER_NAME, "version": br.PRODUCER_VERSION, "sha256": sha("script")},
            reimport={"format": "fbx"},
        )
        br.write_report(self.inbox / f"blender/{source_id}.json", report)
        return report

    def mesh_builder(self) -> br.ReportBuilder:
        b = full_builder()
        b.measurements["tris"] = {"lod0": 14200, "lod1": 6000, "lod2": 3000}
        del b.incomplete["tris.lod1"]
        b.measurements.update(materials=2, bones=24, maxInfluences=4,
                              sockets=["head", "gaze", "mouth", "weak_point", "foot_fl", "foot_fr", "foot_bl",
                                       "foot_br", "vfx_windup", "audio_voice"])
        return b

    def test_fully_measured_producer_report_satisfies_budget_and_sockets(self) -> None:
        self.producer_report("mesh_glb", self.mesh_builder())
        code, out = self.run_local()
        outcomes, _ = self.outcomes()
        for rid in ("geometry.budget", "rig.skeleton", "rig.sockets"):
            self.assertEqual(he.SATISFIED, outcomes[rid], (rid, out))

    def test_incomplete_property_is_insufficient_not_a_pass_or_a_fail(self) -> None:
        b = self.mesh_builder()
        del b.measurements["textureMaxPx"]
        b.missing("textureMaxPx", "no image texture is connected to the materials")
        self.producer_report("mesh_glb", b)
        _, out = self.run_local()
        outcomes, records = self.outcomes()
        self.assertEqual(he.INSUFFICIENT, outcomes["geometry.budget"], out)
        self.assertEqual(he.SATISFIED, outcomes["rig.skeleton"])
        self.assertIn("export report leaves textureMaxPx incomplete: no image texture", out)
        budget = next(r for r in records if r["requirement"] == "geometry.budget")
        self.assertEqual({"textureMaxPx": "no image texture is connected to the materials"}, budget["incomplete"])
        skeleton = next(r for r in records if r["requirement"] == "rig.skeleton")
        self.assertNotIn("incomplete", skeleton)  # only the gaps a requirement reads are attached to it

    def test_clip_whose_loop_was_not_measured_keeps_the_clip_set_open(self) -> None:
        names = ["idle", "alert", "walk", "run", "turn_in_place", "attack_windup", "attack_strike", "attack_recover",
                 "hit_light", "stun", "disabled"]
        b = br.ReportBuilder()
        clips = [{"name": n, "frames": 24, **({} if n == "walk" else {"loop": n in ("idle", "run")})} for n in names]
        for key in br.PROPERTIES:
            if key not in ("clips",):
                b.missing(key, "animation-only export; measured from the mesh report")
        b.measured("clips", clips)
        b.missing("clips.walk.loop", "walk has fewer than two sampled frames")
        self.producer_report("anim_fbx", b)
        _, out = self.run_local()
        outcomes, _ = self.outcomes()
        self.assertEqual(he.INSUFFICIENT, outcomes["animation.clip_set"], out)
        self.assertIn("export report leaves clips.walk.loop incomplete", out)

    def test_report_breaking_the_contract_is_ignored_with_a_reason(self) -> None:
        report = self.producer_report("mesh_glb", self.mesh_builder())
        report["measurements"]["materials"] = "unknown"
        (self.inbox / "blender/mesh_glb.json").write_text(json.dumps(report), encoding="utf-8")
        _, out = self.run_local()
        self.assertIn("ignored: measurements.materials holds a placeholder", out)
        outcomes, _ = self.outcomes()
        self.assertEqual(he.MISSING, outcomes["geometry.budget"])

    def test_measured_and_incomplete_at_once_counts_as_not_measured(self) -> None:
        """A hand-edited report cannot keep a number it also says was not measured."""
        report = {"schema": br.SCHEMA, "tool": "blender", "exportedAt": self.later,
                  "file": {"path": self.sources["mesh_glb"], "sha256": he.sha256_file(self.pc / self.sources["mesh_glb"])},
                  "measurements": {"tris": {"lod0": 14200, "lod1": 6000, "lod2": 3000}, "materials": 2,
                                   "textureMaxPx": 2048, "originAtFeet": True, "forwardAxis": "+Z",
                                   "movingPartsSeparate": True},
                  "incomplete": {"textureMaxPx": "guessed"}}
        (self.inbox / "blender/mesh.json").write_text(json.dumps(report), encoding="utf-8")
        _, out = self.run_local()
        self.assertIn("ignored: textureMaxPx is both measured and incomplete", out)


@unittest.skipUnless(shutil.which("git"), "needs git")
class InboxInsideCheckoutTests(unittest.TestCase):
    """GPT's folder is both the checkout and the asset root, so its inbox is under Builds/."""

    def test_inbox_in_a_git_ignored_folder_of_the_checkout_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "Ziptide-gpt"
            (repo / "docs/project_art_plan/hero_assets").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / ".gitignore").write_text("[Bb]uilds/\n", encoding="utf-8")
            shutil.copy(POLICY, repo / "docs/project_art_plan/hero_evidence_policy.json")
            shutil.copy(SPIKE, repo / "docs/project_art_plan/hero_assets/spike_stalker.hero.json")
            inbox = repo / "Builds/HeroEvidence/spike_stalker"
            inbox.mkdir(parents=True)
            code, out = run_gate("local", "spike_stalker", "--root", str(repo), "--asset-root", str(repo),
                                 "--today", "2026-12-17")
            self.assertEqual(hero_evidence_gate.EXIT_INCOMPLETE, code, out)
            self.assertTrue((inbox / "ledger.hero-evidence.json").is_file())
            tracked = repo / "evidence"
            tracked.mkdir()
            code, out = run_gate("local", "spike_stalker", "--root", str(repo), "--asset-root", str(repo),
                                 "--inbox", str(tracked))
            self.assertEqual(hero_evidence_gate.EXIT_OPERATIONAL_ERROR, code)
            self.assertIn("git does not ignore it", out)


@unittest.skipUnless(HAVE_BPY, "needs Blender's Python (import bpy); CI has none, the PC and `pip install bpy` do")
class BlenderProducerTests(unittest.TestCase):
    """Runs the real producer on a synthetic creature: export, reimport, measure."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp_dir.name) / "pc"
        cls.blend = cls.root / "art_intake/fixture/creature.blend"
        cls.fbx = cls.root / "art_intake/fixture/creature.fbx"
        cls.out = cls.root / "Builds/HeroEvidence/fixture/blender/creature.json"
        cls.blend.parent.mkdir(parents=True)
        subprocess.run([sys.executable, str(FIXTURE_BUILDER), str(cls.blend)], check=True, capture_output=True, timeout=300)
        cls.proc = subprocess.run(
            [sys.executable, str(PRODUCER), "--", "--blend", str(cls.blend), "--export-fbx", str(cls.fbx),
             "--asset-root", str(cls.root), "--out", str(cls.out),
             "--moving-part", "head", "--recorded-by", "test"],
            capture_output=True, text=True, timeout=600)
        cls.report = json.loads(cls.out.read_text(encoding="utf-8")) if cls.out.exists() else {}

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp_dir.cleanup()

    def clip(self, name: str) -> dict[str, Any]:
        return next(c for c in self.report["measurements"]["clips"] if c["name"] == name)

    def test_report_is_written_and_honours_the_contract(self) -> None:
        self.assertEqual(0, self.proc.returncode, self.proc.stdout + self.proc.stderr)
        self.assertEqual([], br.validate_report(self.report))
        self.assertEqual("art_intake/fixture/creature.fbx", self.report["file"]["path"])
        self.assertEqual(he.sha256_file(self.fbx), self.report["file"]["sha256"])
        self.assertIn("BLENDER_EXPORT_REPORT WROTE", self.proc.stdout)

    def test_unmeasurable_properties_are_explicitly_incomplete(self) -> None:
        gaps = self.report["incomplete"]
        for key in ("textureMaxPx", "textures", "tris.lod1", "tris.lod2"):
            self.assertIn(key, gaps)
            self.assertTrue(gaps[key].strip())
        self.assertNotIn("textureMaxPx", self.report["measurements"])

    def test_geometry_rig_and_sockets(self) -> None:
        m = self.report["measurements"]
        self.assertEqual(36, m["tris"]["lod0"])
        self.assertEqual(3, m["materials"])
        self.assertTrue(m["originAtFeet"])
        self.assertEqual("-Y", m["forwardAxisBlender"])
        self.assertEqual("+Z", m["forwardAxis"])
        self.assertIn("forwardAxis", self.report["derived"])
        self.assertEqual(3, m["bones"])
        self.assertEqual(1, m["maxInfluences"])
        self.assertEqual(["COL_BodyCapsule", "gaze", "head", "weak_point"], sorted(m["sockets"]))
        self.assertEqual(["COL_BodyCapsule"], self.report["detail"]["colliderMeshes"])
        self.assertEqual("+Y", m["fileAxes"]["up"])
        self.assertTrue(m["movingPartsSeparate"])

    def test_clips_loops_root_motion_and_clipping(self) -> None:
        self.assertFalse(self.clip("attack_strike")["loop"])
        self.assertTrue(self.clip("idle")["loop"])
        self.assertGreater(self.clip("walk_in_place")["loopSeam"]["maxStepPositionMeters"], 0.005)  # translation survives reimport
        walk = self.clip("walk_forward")["rootMotion"]
        self.assertFalse(walk["inPlace"])
        self.assertAlmostEqual(0.5, walk["netHorizontalMeters"], places=2)
        self.assertTrue(self.clip("idle")["rootMotion"]["inPlace"])
        dip = self.report["measurements"]["clipping"]["perClip"]["dip_through_floor"]
        self.assertAlmostEqual(0.1, dip["maxGroundPenetrationMeters"], places=2)
        self.assertGreater(dip["framesBelowGround"], 0)
        self.assertEqual(0, self.report["measurements"]["clipping"]["perClip"]["idle"]["framesBelowGround"])
        frames = self.report["detail"]["clippingFrames"]["dip_through_floor"]
        self.assertEqual(self.clip("dip_through_floor")["frames"], len(frames))  # every frame, not a sample

    def test_creature_template_reads_the_producer_reports_end_to_end(self) -> None:
        """New creature manifest, real exports measured by the producer, then `local`."""
        with tempfile.TemporaryDirectory() as temp:
            repo, pc = Path(temp) / "repo", Path(temp) / "pc"
            (repo / "docs/project_art_plan").mkdir(parents=True)
            shutil.copy(POLICY, repo / "docs/project_art_plan/hero_evidence_policy.json")
            shutil.copy(REPO_ROOT / "docs/project_art_plan/hero_morphology.json", repo / "docs/project_art_plan/hero_morphology.json")
            shutil.copytree(REPO_ROOT / "docs/project_art_plan/hero_templates", repo / "docs/project_art_plan/hero_templates")
            code, out = run_gate("new", "--root", str(repo), "--template", "creature", "--asset-id", "fixture_creature",
                                 "--display-name", "Fixture creature", "--morphology", "biped")
            self.assertEqual(0, code, out)
            manifest = repo / "docs/project_art_plan/hero_assets/fixture_creature.hero.json"
            sources = {s["id"]: s["path"] for s in json.loads(manifest.read_text(encoding="utf-8"))["sources"]}
            for sid in ("mesh", "anim"):
                target = pc / sources[sid]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(self.fbx, target)
                proc = subprocess.run(
                    [sys.executable, str(PRODUCER), "--", "--file", str(target), "--asset-root", str(pc),
                     "--asset-id", "fixture_creature", "--manifest", str(manifest), "--source-id", sid],
                    capture_output=True, text=True, timeout=600)
                self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
            code, out = run_gate("local", "fixture_creature", "--root", str(repo), "--asset-root", str(pc),
                                 "--today", "2026-12-17", "--recorded-by", "test", "--pin")
            self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code, out)
            records = json.loads((pc / "Builds/HeroEvidence/fixture_creature/ledger.hero-evidence.json")
                                 .read_text(encoding="utf-8"))["evidence"]
            ctx = he.Context(root=repo, policy=he.load_policy(repo / "docs/project_art_plan/hero_evidence_policy.json"),
                             asset_root=pc, today=date(2026, 12, 17))
            loaded, findings = he.load_manifest(manifest, ctx, records)
            assert loaded is not None
            outcomes = {r.id: r.outcome for r in he.evaluate_manifest(loaded, findings, ctx).requirements}
            self.assertEqual(he.FAILED, outcomes["geometry.budget"])  # three materials; textures and LOD1/2 unmeasured
            self.assertEqual(he.FAILED, outcomes["rig.skeleton"])  # three skinned meshes, too few bones
            self.assertEqual(he.FAILED, outcomes["animation.ground_contact"])  # dip_through_floor sinks 0.1 m
            self.assertEqual(he.FAILED, outcomes["animation.in_place"])  # walk_forward carries root motion
            self.assertIn("export report leaves textureMaxPx incomplete", out)
            # The fixture has no feet, so the biped markers are genuinely absent; its clips use
            # other names (walk_in_place, dip_through_floor), so most actions are absent too.
            self.assertEqual(he.FAILED, outcomes["rig.sockets"])
            self.assertEqual(he.FAILED, outcomes["animation.clip_set"])

    def test_manifest_mismatch_exits_2(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(PRODUCER), "--", "--file", str(self.fbx), "--asset-root", str(self.root),
             "--out", str(self.out.with_name("mismatch.json")), "--manifest", str(SPIKE), "--source-id", "anim_fbx"],
            capture_output=True, text=True, timeout=600)
        self.assertEqual(2, proc.returncode, proc.stdout + proc.stderr)
        self.assertIn("MANIFEST_MISMATCH", proc.stdout)


if __name__ == "__main__":
    unittest.main()
