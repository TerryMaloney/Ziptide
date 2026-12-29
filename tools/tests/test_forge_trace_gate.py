"""Tests for the forge trace (tools/forge_trace, tools/forge_trace_gate.py)."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import forge_trace_gate as gate  # noqa: E402
from forge_trace import graph as g  # noqa: E402


def write(root: Path, rel: str, text: str | bytes) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        p.write_bytes(text)
    else:
        p.write_text(text, encoding="utf-8")


class Fixture:
    """A tiny repo: two worlds, one spec, packs, and a declared art chain."""

    def __init__(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.catalog = {
            "systems": [{"id": "lantern", "name": "Lantern"}],
            "peoples": [{"id": "tideborn", "name": "Tideborn"}],
            "worlds": [
                {"id": "W001", "name": "Toxic Venice", "systemId": "lantern", "peopleId": "tideborn"},
                {"id": "W002", "name": "Dry Cistern", "systemId": "lantern"},
            ],
        }
        self.save_catalog()
        write(self.root, "tools/story/story_v2_catalog.py", "# producer\n")
        write(self.root, "docs/worldspecs/ToxicCity.spec.json", json.dumps({"sceneName": "ToxicCity", "seed": 1}, indent=1) + "\n")
        write(self.root, "Ziptide/Assets/Ziptide/Editor/Spec/WorldSpecCompiler.cs", "// compiler\n")
        write(self.root, "Ziptide/Assets/Ziptide/Content/Worlds/Packs/ToxicCity_WorldPack.asset", "pack: toxic\n")
        write(self.root, "Ziptide/Assets/Ziptide/Content/Worlds/Packs/ToxicCityExit_WorldPack.asset", "exit\n")
        write(self.root, "Ziptide/Assets/Ziptide/Content/City/Generated/W002_DryCistern_Layout.asset", "layout\n")
        write(self.root, "art/mesh.fbx", b"\x00mesh-v1")
        write(self.root, "tools/bake.py", "# bake v1\n")
        write(self.root, "art/hull.prefab", "prefab\n")
        self.links = {"nodes": [
            {"id": "art:hull/concept", "kind": "concept_external",
             "external": [{"path": "sheets/hull.png", "sha256": hashlib.sha256(b"sheet").hexdigest()}]},
            {"id": "art:hull/mesh", "kind": "generated_mesh", "paths": ["art/mesh.fbx"],
             "inputs": ["art:hull/concept"], "producer": "tools/bake.py"},
            {"id": "unity:prefab:hull", "kind": "unity_prefab", "paths": ["art/hull.prefab"],
             "inputs": ["art:hull/mesh"]},
        ]}
        self.save_links()
        write(self.root, "docs/production/game_forge/trace/trace_config.json",
              json.dumps({"sceneWorldAliases": {"ToxicCity": "W001"}}))

    def save_catalog(self) -> None:
        write(self.root, "docs/storyboard/v2/story_world_catalog_v2.json", json.dumps(self.catalog))

    def save_links(self) -> None:
        write(self.root, "docs/production/game_forge/trace/trace_links.json", json.dumps(self.links))

    def run(self, *argv: str) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = gate.main(["--repo", str(self.root), *argv])
        return code, buf.getvalue()

    def graph(self) -> g.Graph:
        return gate.build(self.root)[0]

    def close(self) -> None:
        self.tmp.cleanup()


class TraceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def test_graph_shape(self):
        graph = self.fx.graph()
        self.assertEqual([f for f in graph.findings if f.level == g.ERROR], [])
        self.assertIn("spec:ToxicCity", graph.nodes)
        self.assertEqual(graph.nodes["spec:ToxicCity"].inputs, ["story:world:W001"])
        self.assertEqual(graph.nodes["unity:pack:ToxicCity"].inputs, ["spec:ToxicCity"])
        self.assertEqual(graph.nodes["unity:layout:W002_DryCistern"].inputs, ["story:world:W002"])
        self.assertNotIn("unity:pack:ToxicCityExit", graph.nodes)

    def test_impact_and_trace(self):
        code, out = self.fx.run("impact", "story:people:tideborn")
        self.assertEqual(code, 0)
        for nid in ("story:world:W001", "spec:ToxicCity", "unity:pack:ToxicCity"):
            self.assertIn(nid, out)
        self.assertNotIn("W002", out)
        code, out = self.fx.run("trace", "unity:prefab:hull")
        self.assertIn("art:hull/concept", out)

    def test_dangling_input_and_cycle_fail_check(self):
        self.fx.links["nodes"].append({"id": "x", "inputs": ["nope"]})
        self.fx.links["nodes"].append({"id": "a", "inputs": ["b"]})
        self.fx.links["nodes"].append({"id": "b", "inputs": ["a"]})
        self.fx.save_links()
        code, out = self.fx.run("check")
        self.assertEqual(code, 2)
        self.assertIn("DANGLING_INPUT", out)
        self.assertIn("CYCLE", out)

    def test_duplicate_id(self):
        self.fx.links["nodes"].append({"id": "spec:ToxicCity"})
        self.fx.save_links()
        self.assertIn("DUPLICATE_ID", self.fx.run("check")[1])

    def test_editing_one_world_leaves_the_other_alone(self):
        self.assertEqual(self.fx.run("accept")[0], 0)
        self.fx.catalog["worlds"][1]["name"] = "The Dry Cistern"
        self.fx.save_catalog()
        st = self.fx.graph().status(g.load_baseline(self.fx.root / gate.TRACE_DIR / "trace_baseline.json"))
        self.assertEqual(st["changed"], ["story:world:W002"])
        self.assertEqual(st["stale"], ["unity:layout:W002_DryCistern"])
        self.assertNotIn("story:world:W001", st["changed"] + st["stale"])

    def test_stale_then_early_cutoff(self):
        self.fx.run("accept")
        write(self.fx.root, "tools/bake.py", "# bake v2\n")          # producer changed
        st = self.fx.graph().status(g.load_baseline(self.fx.root / gate.TRACE_DIR / "trace_baseline.json"))
        self.assertEqual(st["stale"], ["art:hull/mesh"])
        self.assertEqual(st["affected"], ["unity:prefab:hull"])
        # Remake gives a byte-identical mesh: accept the mesh only; the prefab is not stale.
        self.fx.run("accept", "--only", "art:hull/mesh")
        st = self.fx.graph().status(g.load_baseline(self.fx.root / gate.TRACE_DIR / "trace_baseline.json"))
        self.assertEqual(st["stale"] + st["changed"] + st["affected"], [])
        # Remake gives a different mesh: the prefab becomes stale.
        write(self.fx.root, "art/mesh.fbx", b"\x00mesh-v2")
        self.fx.run("accept", "--only", "art:hull/mesh")
        st = self.fx.graph().status(g.load_baseline(self.fx.root / gate.TRACE_DIR / "trace_baseline.json"))
        self.assertEqual(st["stale"], ["unity:prefab:hull"])

    def test_external_hash_change_and_verify(self):
        self.fx.run("accept")
        assets = self.fx.root / "pc"
        write(assets, "sheets/hull.png", b"sheet")
        code, out = self.fx.run("verify-external", "--asset-root", str(assets))
        self.assertEqual(code, 0, out)
        write(assets, "sheets/hull.png", b"edited sheet")
        code, out = self.fx.run("verify-external", "--asset-root", str(assets))
        self.assertEqual(code, 2)
        self.assertIn("MISMATCH", out)

    def test_crlf_checkout_hashes_like_lf(self):
        before = self.fx.graph().nodes["spec:ToxicCity"].out
        p = self.fx.root / "docs/worldspecs/ToxicCity.spec.json"
        self.assertIn(b"\n", p.read_bytes())
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.fx.graph().nodes["spec:ToxicCity"].out, before)

    def test_accept_refused_with_errors(self):
        self.fx.links["nodes"].append({"id": "x", "inputs": ["nope"]})
        self.fx.save_links()
        self.assertEqual(self.fx.run("accept")[0], 2)

    def test_missing_route_cards_and_heroes_are_info_only(self):
        code, out = self.fx.run("check")
        self.assertEqual(code, 0, out)
        self.assertIn("route cards", out)


class RepoTests(unittest.TestCase):
    def test_repo_graph_has_no_errors(self):
        graph, _ = gate.build(gate.ROOT)
        errors = [str(f) for f in graph.findings if f.level == g.ERROR]
        self.assertEqual(errors, [])
        self.assertIn("story:world:W001", graph.nodes)
        self.assertIn("spec:ToxicCity", graph.nodes)


if __name__ == "__main__":
    unittest.main()
