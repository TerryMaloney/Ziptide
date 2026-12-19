"""Regression tests for tools/level_invariants_gate.py (Pilot 27, priority 6).

The fixtures under tools/tests/fixtures/level_invariants/ are small Unity project trees:

  local_reconstruction  the two world packs exactly as ScenePatcherSpaceLane.EnsureWorldPack and
                        ScenePatcherCavern.EnsureWorldPackAsset write them (packId, displayName,
                        sceneName, one player marker, every other field at its C# default), with
                        each scene at the path its patcher saves to. The pre-Pilot-27 gate reports
                        five findings on it; the fixed gate reports four (the D3 was the validator's).
  contract_complete     the same scenes with complete contracts. Its audio reference and flag names
                        are FIXTURE-ONLY placeholders, not proposed content.
"""

from __future__ import annotations

import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

TOOLS = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))

try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:  # pragma: no cover
    HAVE_YAML = False

import level_invariants_gate as gate  # noqa: E402

FIXTURES = TOOLS / "tests" / "fixtures" / "level_invariants"
RECON = FIXTURES / "local_reconstruction"
COMPLETE = FIXTURES / "contract_complete"
UNDERCROFT = "Assets/Scenes/W011_Undercroft.unity"
BUILD = "ProjectSettings/EditorBuildSettings.asset"


def codes(findings):
    return sorted(f.split("]")[0].lstrip("[") + " " + f.split("]")[1].split(":")[0].strip()
                  for f in findings)


def run(project, **kw):
    findings, records = [], []
    gate.check_packs(findings, project=project, records=records, **kw)
    return findings, records


@unittest.skipUnless(HAVE_YAML, "PyYAML is required for the level invariants gate")
class LevelInvariantsSceneRootTests(unittest.TestCase):
    def copy(self, src):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="li_fixture_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        dst = tmp / "proj"
        shutil.copytree(src, dst)
        return dst

    def drop_from_build(self, project, rel):
        path = project / BUILD
        lines = path.read_text().splitlines(keepends=True)
        out, i = [], 0
        while i < len(lines):
            if lines[i].strip().startswith("- enabled:") and i + 1 < len(lines) \
                    and lines[i + 1].strip() == f"path: {rel}":
                i += 3
                continue
            out.append(lines[i])
            i += 1
        path.write_text("".join(out))

    def test_legacy_scene_root_reproduces_the_five_findings(self):
        # The old gate looked only under Assets/Ziptide/Scenes and ignored Build Settings.
        project = self.copy(RECON)
        (project / BUILD).unlink()
        findings, _ = run(project, scene_roots=("Assets/Ziptide/Scenes",))
        self.assertEqual(codes(findings), sorted([
            "A1 SpaceLane_Trial_WorldPack", "D2 SpaceLane_Trial_WorldPack",
            "A1 W011_Undercroft_WorldPack", "D2 W011_Undercroft_WorldPack",
            "D3 W011_Undercroft_WorldPack"]))
        d3 = [f for f in findings if f.startswith("[D3]")][0]
        self.assertIn("Found only at Assets/Scenes/W011_Undercroft.unity", d3)

    def test_fixed_scene_roots_clear_the_validator_defect_only(self):
        findings, records = run(RECON)
        self.assertEqual(codes(findings), sorted([
            "A1 SpaceLane_Trial_WorldPack", "D2 SpaceLane_Trial_WorldPack",
            "A1 W011_Undercroft_WorldPack", "D2 W011_Undercroft_WorldPack"]))
        self.assertEqual({r["code"] for r in records}, {"A1", "D2"})
        self.assertTrue(all(r["scene"] for r in records))

    def test_complete_contract_is_clean(self):
        findings, _ = run(COMPLETE)
        self.assertEqual(findings, [])
        findings, _ = run(COMPLETE, require_build_settings=True)
        self.assertEqual(findings, [])

    def test_vendor_demo_scene_never_satisfies_d3(self):
        project = self.copy(COMPLETE)
        dest = project / "Assets/Samples/Demo/W011_Undercroft.unity"
        dest.parent.mkdir(parents=True)
        (project / UNDERCROFT).rename(dest)
        self.drop_from_build(project, UNDERCROFT)
        findings, records = run(project)
        self.assertEqual(codes(findings), ["D3 W011_Undercroft_WorldPack"])
        self.assertIn("Assets/Samples/Demo/W011_Undercroft.unity", findings[0])
        self.assertEqual(records[0]["outside_roots"], ["Assets/Samples/Demo/W011_Undercroft.unity"])

    def test_enabled_build_settings_scene_outside_roots_counts(self):
        project = self.copy(COMPLETE)
        dest = project / "Assets/Levels/W011_Undercroft.unity"
        dest.parent.mkdir(parents=True)
        (project / UNDERCROFT).rename(dest)
        build = project / BUILD
        build.write_text(build.read_text().replace(UNDERCROFT, "Assets/Levels/W011_Undercroft.unity"))
        findings, _ = run(project)
        self.assertEqual(findings, [])

    def test_same_scene_name_in_two_roots_is_ambiguous(self):
        project = self.copy(COMPLETE)
        twin = project / "Assets/Ziptide/Scenes/Generated/W011_Undercroft.unity"
        twin.parent.mkdir(parents=True)
        shutil.copy(project / UNDERCROFT, twin)
        findings, _ = run(project)
        self.assertEqual(codes(findings), ["D3 W011_Undercroft_WorldPack"])
        self.assertIn("ambiguous", findings[0])

    def test_require_build_settings_fails_a_scene_the_build_hook_has_not_added(self):
        project = self.copy(COMPLETE)
        self.drop_from_build(project, UNDERCROFT)
        self.assertEqual(run(project)[0], [])
        findings, _ = run(project, require_build_settings=True)
        self.assertEqual(codes(findings), ["D3 W011_Undercroft_WorldPack"])
        self.assertIn("not an enabled Build Settings scene", findings[0])

    def test_d5_message_format_is_unchanged(self):
        project = self.copy(COMPLETE)
        packs = project / "Assets/Ziptide/Content/Worlds/Packs"
        text = (packs / "W011_Undercroft_WorldPack.asset").read_text()
        (packs / "Twin_WorldPack.asset").write_text(text.replace("m_Name: W011_Undercroft_WorldPack",
                                                                 "m_Name: Twin_WorldPack"))
        findings, _ = run(project)
        d5 = [f for f in findings if f.startswith("[D5]")]
        self.assertTrue(d5)
        self.assertRegex(d5[0], r"^\[D5\] \S+ and \S+ both claim scene 'W011_Undercroft'")

    def test_committed_project_stays_clean(self):
        findings, _ = run(gate.PROJECT)
        self.assertEqual(findings, [])
        findings, _ = run(gate.PROJECT, require_build_settings=True)
        self.assertEqual(findings, [])

    def test_cli_project_report(self):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="li_report_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        out = tmp / "report.json"
        with redirect_stdout(io.StringIO()) as buf:
            rc = gate.main(["--project", str(RECON), "--strict", "--json-report", str(out)])
        self.assertEqual(rc, 2)
        self.assertIn("4 finding(s)", buf.getvalue())
        report = json.loads(out.read_text())
        self.assertEqual(report["scene_roots"], list(gate.SCENE_ROOTS))
        self.assertEqual(len(report["records"]), 4)
        self.assertEqual(report["inventory"]["packs"], 2)
        self.assertEqual(report["inventory"]["scenes"], 2)
        self.assertNotIn("/home/", json.dumps(report))


if __name__ == "__main__":
    unittest.main()
