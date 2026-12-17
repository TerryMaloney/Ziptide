"""Adversarial tests for the Game Forge V2 integration contract
(hero_evidence/forge_report.py, the forge_route ingest adapter, the level
template and docs/project_art_plan/forge_level_evidence.json).

Game Forge V2 is GPT's local level framework on Terry's PC. It is not in this
repository, so every report below is synthetic: the category ids C01..C27 and
the W001 route card stand in for GPT's real ones until GPT confirms them.

Each test tries to make a level look better proven than it is: design intent
passed off as a measurement, a framework "pass" flag taken on trust, a number
that is both measured and incomplete, a report from another route card or an
older scene, a category that was never mapped. None of them may count.
"""

from __future__ import annotations

import copy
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
from hero_evidence import forge_report  # noqa: E402
from test_blender_export_report_gate import run_gate, sha  # noqa: E402

ART = REPO_ROOT / "docs/project_art_plan"
LIBRARY = ART / "forge_level_evidence.json"
ASSET = "w001_dry_cistern"
AREAS = ("navigation", "interaction_recovery", "encounter_variety", "material_production",
         "crafting", "optional_branches", "campaign_continuity", "replayability")


def library() -> dict[str, Any]:
    return json.loads(LIBRARY.read_text(encoding="utf-8"))


def passing_value(check: dict[str, Any]) -> Any:
    if "eq" in check:
        return check["eq"]
    if "range" in check:
        return check["range"][0]
    if "min" in check:
        return check["min"]
    if "max" in check:
        return check["max"]
    if "gt" in check:
        return check["gt"] + 1
    if "lt" in check:
        return check["lt"] - 1
    raise AssertionError(f"no passing value for {check}")


def category_map() -> dict[str, Any]:
    """27 categories like GPT's framework: one per area here, the rest marked
    not covered with a reason (synthetic ids until GPT confirms its own)."""
    cats: list[dict[str, Any]] = []
    for index, area in enumerate(AREAS, start=1):
        cats.append({"id": f"C{index:02d}", "name": area.replace("_", " ").title(), "areas": [area]})
    for index in range(len(AREAS) + 1, 28):
        cats.append({"id": f"C{index:02d}", "name": f"Category {index}", "notCovered": "art direction, judged in the headset"})
    return {"framework": "Game Forge V2", "count": len(cats), "categories": cats}


class ForgeHarness(unittest.TestCase):
    """A temp checkout with a level manifest made from the template, and a
    temp PC folder holding its route card, its scene and the evidence inbox."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        base = Path(self.temp_dir.name)
        self.repo = base / "repo"
        (self.repo / "docs/project_art_plan").mkdir(parents=True)
        for name in ("hero_evidence_policy.json", "hero_morphology.json", "forge_level_evidence.json"):
            shutil.copy(ART / name, self.repo / "docs/project_art_plan" / name)
        shutil.copytree(ART / "hero_templates", self.repo / "docs/project_art_plan/hero_templates")
        code, out = run_gate("new", "--root", str(self.repo), "--template", "level", "--asset-id", ASSET,
                             "--display-name", "W001 Dry Cistern")
        self.assertEqual(0, code, out)
        self.manifest = self.repo / f"docs/project_art_plan/hero_assets/{ASSET}.hero.json"
        self.pc = base / "pc"
        self.inbox = self.pc / f"Builds/HeroEvidence/{ASSET}"
        (self.inbox / "forge").mkdir(parents=True)
        self.paths = {s["id"]: s["path"] for s in self.data()["sources"]}
        self.write_source("route_card", '{"id": "W001", "beats": ["cistern", "pump", "exit"]}')
        self.write_source("scene", "%YAML 1.1\n--- !u!1 &1\nGameObject: {m_Name: DryCistern}\n")
        self.later = datetime.now(timezone.utc) + timedelta(minutes=5)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def data(self) -> dict[str, Any]:
        return json.loads(self.manifest.read_text(encoding="utf-8"))

    def write_source(self, sid: str, text: str) -> None:
        path = self.pc / self.paths[sid]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def source_sha(self, sid: str) -> str:
        return he.sha256_file(self.pc / self.paths[sid])

    def report(self, **changes: Any) -> dict[str, Any]:
        areas: dict[str, Any] = {}
        for area, spec in library()["areas"].items():
            areas[area] = {
                "method": "scripted_playtest",
                "categories": [c["id"] for c in category_map()["categories"] if area in c.get("areas", [])],
                "measurements": {c["metric"]: passing_value(c) for c in spec["checks"]},
            }
        data: dict[str, Any] = {
            "schema": forge_report.SCHEMA,
            "assetId": ASSET,
            "producer": {"name": "game_forge_v2", "version": "2.0.0", "sha256": sha("forge build")},
            "routeCard": {"id": "W001", "path": self.paths["route_card"], "sha256": self.source_sha("route_card")},
            "scene": {"path": self.paths["scene"], "sha256": self.source_sha("scene")},
            "run": {"method": "scripted_playtest", "device": "editor",
                    "startedAt": (self.later - timedelta(minutes=12)).isoformat(timespec="seconds"),
                    "endedAt": self.later.isoformat(timespec="seconds")},
            "categoryMap": category_map(),
            "areas": areas,
        }
        data.update(changes)
        return data

    def write(self, data: dict[str, Any], name: str = "w001_run.json") -> Path:
        path = self.inbox / "forge" / name
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return path

    def run_local(self) -> tuple[int, str]:
        return run_gate("local", ASSET, "--root", str(self.repo), "--asset-root", str(self.pc),
                        "--today", "2026-12-17", "--recorded-by", "gpt", "--pin")

    def ledger(self) -> list[dict[str, Any]]:
        path = self.inbox / "ledger.hero-evidence.json"
        return json.loads(path.read_text(encoding="utf-8"))["evidence"] if path.is_file() else []

    def evaluate(self, records: list[dict[str, Any]] | None = None) -> he.AssetResult:
        ctx = he.Context(root=self.repo, policy=he.load_policy(self.repo / "docs/project_art_plan/hero_evidence_policy.json"),
                         asset_root=self.pc, today=date(2026, 12, 17))
        manifest, findings = he.load_manifest(self.manifest, ctx, self.ledger() if records is None else records)
        assert manifest is not None
        return he.evaluate_manifest(manifest, findings, ctx)

    def outcome(self, rid: str, records: list[dict[str, Any]] | None = None) -> he.RequirementResult:
        return next(r for r in self.evaluate(records).requirements if r.id == rid)

    def req_for(self, area: str) -> str:
        return library()["areas"][area]["requirementId"]


class ContractTests(ForgeHarness):
    def test_a_complete_honest_report_satisfies_all_eight_areas_and_nothing_else(self) -> None:
        self.write(self.report())
        code, out = self.run_local()
        self.assertEqual(hero_evidence_gate.EXIT_INCOMPLETE, code, out)
        for area in AREAS:
            self.assertEqual(he.SATISFIED, self.outcome(self.req_for(area)).outcome, area)
        # A Game Forge run says nothing about looks, onboarding, frame timing
        # or how it feels in the headset.
        result = self.evaluate()
        self.assertEqual("incomplete", result.verdict)
        self.assertEqual("incomplete", result.tracks["visual"])
        for rid in ("gameplay.onboarding", "gameplay.accessibility", "performance.frame_timing_72",
                    "acceptance.layout_headset", "appearance.unity_captures"):
            self.assertNotEqual(he.SATISFIED, self.outcome(rid).outcome, rid)
        record = next(r for r in self.ledger() if r["requirement"] == "gameplay.crafting")
        self.assertEqual("forge_route_report", record["kind"])
        self.assertEqual("W001", record["routeCardId"])
        self.assertEqual(["C05"], record["forgeCategories"])

    def test_the_eight_area_numbers_live_only_in_the_library(self) -> None:
        template = json.loads((ART / "hero_templates/level.template.json").read_text(encoding="utf-8"))
        by_id = {r["id"]: r for r in template["requirements"]}
        for area, spec in library()["areas"].items():
            req = by_id[spec["requirementId"]]
            self.assertEqual({"from": {"path": "docs/project_art_plan/forge_level_evidence.json",
                                       "pointer": f"/areas/{area}/checks"}}, req["params"]["checks"], area)
            self.assertEqual(spec["stage"], req["stage"], area)
        self.assertEqual(sorted(AREAS), sorted(library()["areas"]))
        self.assertEqual(2, template["dependencyModel"])

    def test_the_checklist_names_every_library_metric(self) -> None:
        checklist = (ART / "LEVEL_QUALITY_CHECKLIST.md").read_text(encoding="utf-8")
        for area, spec in library()["areas"].items():
            for check in spec["checks"]:
                self.assertIn(f"`{check['metric']}`", checklist, f"{area}.{check['metric']}")
            self.assertIn(f"`{spec['requirementId']}`", checklist, area)

    def test_a_failing_number_rejects_the_level(self) -> None:
        data = self.report()
        data["areas"]["interaction_recovery"]["measurements"]["softlockStates"] = 2
        self.write(data)
        code, out = self.run_local()
        self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code, out)
        result = self.outcome("gameplay.recovery")
        self.assertEqual(he.FAILED, result.outcome)
        self.assertIn("softlockStates = 2", " ".join(result.detail))

    def test_one_is_not_true(self) -> None:
        data = self.report()
        data["areas"]["interaction_recovery"]["measurements"]["fallsRecovered"] = 1
        self.write(data)
        self.run_local()
        self.assertEqual(he.FAILED, self.outcome("gameplay.recovery").outcome)


class HonestyTests(ForgeHarness):
    def test_measured_and_incomplete_counts_as_not_measured(self) -> None:
        data = self.report()
        data["areas"]["navigation"]["incomplete"] = {"unreachableGoals": "navmesh bake failed on the upper deck"}
        self.write(data)
        _, out = self.run_local()
        self.assertIn("unreachableGoals is both measured and incomplete", out)
        result = self.outcome("geometry.navigation")
        self.assertEqual(he.INSUFFICIENT, result.outcome)
        self.assertIn("unreachableGoals was not measured", " ".join(result.detail))

    def test_a_framework_pass_flag_is_ignored(self) -> None:
        data = self.report()
        data["areas"]["crafting"] = {"method": "scripted_playtest", "categories": ["C05"],
                                     "pass": True, "verdict": "accepted", "score": 100, "measurements": {}}
        self.write(data)
        _, out = self.run_local()
        self.assertIn("areas.crafting.pass ignored", out)
        self.assertIn("areas.crafting.verdict ignored", out)
        self.assertEqual(he.INSUFFICIENT, self.outcome("gameplay.crafting").outcome)

    def test_design_intent_is_not_a_method(self) -> None:
        data = self.report()
        data["areas"]["optional_branches"]["method"] = "design_intent"
        self.write(data)
        _, out = self.run_local()
        self.assertIn("areas.optional_branches.method 'design_intent' cannot count", out)
        self.assertEqual(he.MISSING, self.outcome("gameplay.optional_branches").outcome)

    def test_a_hand_edited_record_cannot_claim_design_intent(self) -> None:
        self.write(self.report())
        self.run_local()
        records = copy.deepcopy(self.ledger())
        for record in records:
            if record["requirement"] == "gameplay.optional_branches":
                record["method"] = "design_intent"
        result = self.outcome("gameplay.optional_branches", records)
        self.assertNotEqual(he.SATISFIED, result.outcome)
        self.assertIn("design_intent", " ".join(result.detail))

    def test_campaign_continuity_needs_a_scripted_playtest(self) -> None:
        data = self.report()
        data["areas"]["campaign_continuity"]["method"] = "human_playtest"
        self.write(data)
        self.run_local()
        self.assertEqual(he.MISSING, self.outcome("gameplay.campaign_continuity").outcome)

    def test_an_unknown_metric_does_not_stand_in_for_a_missing_one(self) -> None:
        data = self.report()
        nav = data["areas"]["navigation"]["measurements"]
        nav.pop("maxGapMeters")
        nav["maxGapMetres"] = 1.0
        self.write(data)
        _, out = self.run_local()
        self.assertIn("maxGapMetres is not a metric of this area", out)
        self.assertEqual(he.INSUFFICIENT, self.outcome("geometry.navigation").outcome)

    def test_an_incomplete_reason_is_required(self) -> None:
        data = self.report()
        data["areas"]["replayability"]["incomplete"] = {"scoredObjectives": ""}
        self.write(data)
        self.run_local()
        self.assertEqual(he.INSUFFICIENT, self.outcome("gameplay.replay").outcome)


class CategoryMapTests(ForgeHarness):
    def test_an_area_must_be_measured_by_a_category_mapped_to_it(self) -> None:
        data = self.report()
        data["areas"]["material_production"]["categories"] = ["C09"]  # notCovered in the map
        self.write(data)
        _, out = self.run_local()
        self.assertIn("not mapped to material_production", out)
        self.assertEqual(he.MISSING, self.outcome("gameplay.material_production").outcome)

    def test_every_category_must_be_accounted_for(self) -> None:
        cmap = category_map()
        del cmap["categories"][-1]["notCovered"]
        self.write(self.report(categoryMap=cmap))
        _, out = self.run_local()
        self.assertIn("needs areas or a notCovered reason", out)
        for area in AREAS:
            self.assertEqual(he.MISSING, self.outcome(self.req_for(area)).outcome, area)

    def test_the_count_must_match_the_categories_listed(self) -> None:
        cmap = category_map()
        cmap["categories"] = cmap["categories"][:20]  # count still says 27
        self.write(self.report(categoryMap=cmap))
        _, out = self.run_local()
        self.assertIn("categoryMap.count must equal", out)
        self.assertEqual(he.MISSING, self.outcome("geometry.navigation").outcome)

    def test_a_category_cannot_be_mapped_to_an_area_that_does_not_exist(self) -> None:
        cmap = category_map()
        cmap["categories"][0]["areas"] = ["navigation", "vibes"]
        self.write(self.report(categoryMap=cmap))
        _, out = self.run_local()
        self.assertIn("names unknown areas: vibes", out)

    def test_coverage_shows_gaps(self) -> None:
        cmap = category_map()
        cmap["categories"][4] = {"id": "C05", "name": "Crafting", "notCovered": "not built yet"}
        cover = forge_report.coverage(cmap, library())
        self.assertEqual([], cover["crafting"])
        self.assertEqual(["C01"], cover["navigation"])


class TraceabilityTests(ForgeHarness):
    def test_another_levels_report_does_not_count_here(self) -> None:
        self.write(self.report(assetId="w002_sluice"))
        self.run_local()
        self.assertEqual(he.MISSING, self.outcome("geometry.navigation").outcome)

    def test_a_report_on_another_route_card_is_ignored(self) -> None:
        data = self.report()
        data["routeCard"] = {"id": "W002", "path": "GameForge/route_cards/w002_sluice.json", "sha256": sha("w002")}
        self.write(data)
        _, out = self.run_local()
        self.assertIn("not this level's route card and scene", out)
        self.assertEqual(he.MISSING, self.outcome("geometry.navigation").outcome)

    def test_a_route_card_edited_after_the_run_makes_the_evidence_stale(self) -> None:
        self.write(self.report())
        self.write_source("route_card", '{"id": "W001", "beats": ["cistern", "pump", "flooded exit"]}')
        _, out = self.run_local()
        self.assertIn("different route_card than the one pinned now", out)
        for area in AREAS:
            self.assertEqual(he.STALE, self.outcome(self.req_for(area)).outcome, area)

    def test_a_scene_rebuilt_after_the_run_makes_the_evidence_stale(self) -> None:
        self.write(self.report())
        self.write_source("scene", "%YAML 1.1\n--- !u!1 &1\nGameObject: {m_Name: DryCisternV2}\n")
        self.run_local()
        self.assertEqual(he.STALE, self.outcome("gameplay.crafting").outcome)

    def test_a_newer_run_that_could_not_measure_is_not_covered_by_an_older_one(self) -> None:
        older = self.report()
        older["run"]["endedAt"] = (self.later - timedelta(hours=1)).isoformat(timespec="seconds")
        self.write(older, "old.json")
        newer = self.report()
        newer["areas"].pop("crafting")
        self.write(newer, "new.json")
        _, out = self.run_local()
        self.assertIn("does not cover crafting", out)
        self.assertEqual(he.MISSING, self.outcome("gameplay.crafting").outcome)
        self.assertEqual(he.SATISFIED, self.outcome("gameplay.replay").outcome)

    def test_a_report_without_hashes_is_not_evidence(self) -> None:
        data = self.report()
        data["scene"].pop("sha256")
        data["producer"].pop("sha256")
        self.write(data)
        _, out = self.run_local()
        self.assertIn("scene needs path and sha256", out)
        self.assertIn("producer.sha256", out)
        self.assertEqual(he.MISSING, self.outcome("geometry.navigation").outcome)

    def test_raising_a_bar_in_the_library_restales_old_evidence(self) -> None:
        self.write(self.report())
        self.run_local()
        self.assertEqual(he.SATISFIED, self.outcome("gameplay.encounters").outcome)
        path = self.repo / "docs/project_art_plan/forge_level_evidence.json"
        lib = json.loads(path.read_text(encoding="utf-8"))
        for check in lib["areas"]["encounter_variety"]["checks"]:
            if check["metric"] == "encounterTypes":
                check["min"] = 4
        path.write_text(json.dumps(lib, indent=2), encoding="utf-8")
        self.assertEqual(he.STALE, self.outcome("gameplay.encounters").outcome)


class ForgeCheckCommandTests(ForgeHarness):
    def test_forge_check_reports_coverage_without_recording(self) -> None:
        cmap = category_map()
        cmap["categories"][4] = {"id": "C05", "name": "Crafting", "notCovered": "not built yet"}
        data = self.report(categoryMap=cmap)
        data["areas"].pop("crafting")
        path = self.write(data)
        code, out = run_gate("forge-check", str(path), "--root", str(self.repo))
        self.assertEqual(hero_evidence_gate.EXIT_OK, code, out)
        self.assertIn("usable=yes areas_counted=7/8", out)
        self.assertIn("crafting              not counted (no category)", out)
        self.assertFalse((self.inbox / "ledger.hero-evidence.json").exists())

    def test_forge_check_refuses_a_broken_report(self) -> None:
        path = self.write(self.report(schema="game_forge/route_card"))
        code, out = run_gate("forge-check", str(path), "--root", str(self.repo))
        self.assertEqual(hero_evidence_gate.EXIT_VALIDATION_FAILED, code, out)
        self.assertIn("usable=no", out)


if __name__ == "__main__":
    unittest.main()
