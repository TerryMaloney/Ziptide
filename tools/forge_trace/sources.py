"""Adapters: each reads files that already exist in the repo and turns them into trace nodes.

Every adapter is read-only and optional: a file that isn't on this branch (GPT's route cards, the
hero manifests from PRs #123/#124) just yields no nodes and an INFO line. Nothing here writes
anywhere. Add a new adapter as a function ``(root, config, notes) -> list[Node]`` and list it in
``ADAPTERS``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .graph import External, Node

SCENE_WORLD_RE = re.compile(r"^(W\d{3})_")
DEFAULT_STAGES = ["contract", "concept", "geometry", "rig", "appearance", "animation", "gameplay",
                  "performance", "acceptance"]


def _json(path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def world_for_scene(scene: str, config: dict) -> str | None:
    alias = (config.get("sceneWorldAliases") or {}).get(scene)
    if alias:
        return alias
    m = SCENE_WORLD_RE.match(scene)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------------------------
def story_catalog(root: Path, config: dict, notes: list[str]) -> list[Node]:
    rel = config.get("storyCatalog", "docs/storyboard/v2/story_world_catalog_v2.json")
    data = _json(root / rel)
    if not isinstance(data, dict):
        notes.append(f"story catalog {rel} not found")
        return []
    producer = config.get("storyProducer", "tools/story/story_v2_catalog.py")
    nodes: list[Node] = []
    for kind, key in (("system", "systems"), ("people", "peoples")):
        for e in data.get(key) or []:
            if isinstance(e, dict) and e.get("id"):
                nodes.append(Node(f"story:{kind}:{e['id']}", f"story_{kind}", "story_catalog",
                                  entity=e, producer=producer))
    for w in data.get("worlds") or []:
        if not isinstance(w, dict) or not w.get("id"):
            continue
        inputs = []
        if w.get("systemId"):
            inputs.append(f"story:system:{w['systemId']}")
        if w.get("peopleId"):
            inputs.append(f"story:people:{w['peopleId']}")
        nodes.append(Node(f"story:world:{w['id']}", "story_world", "story_catalog", entity=w,
                          inputs=inputs, producer=producer, note=str(w.get("name", ""))))
    return nodes


def world_specs(root: Path, config: dict, notes: list[str]) -> list[Node]:
    folder = root / config.get("worldSpecDir", "docs/worldspecs")
    nodes: list[Node] = []
    for p in sorted(folder.glob("*.spec.json")):
        data = _json(p)
        scene = (data or {}).get("sceneName") if isinstance(data, dict) else None
        scene = scene or p.name[: -len(".spec.json")]
        wid = world_for_scene(scene, config)
        nodes.append(Node(f"spec:{scene}", "world_spec", "world_specs", paths=[_rel(root, p)],
                          inputs=[f"story:world:{wid}"] if wid else [],
                          note="" if wid else "no world id for this scene; add it to sceneWorldAliases"))
    return nodes


def unity_worlds(root: Path, config: dict, notes: list[str]) -> list[Node]:
    """World packs and generated city layouts. Built from the spec when a spec exists
    (WorldSpecCompiler), otherwise tied to the story world they belong to."""
    base = root / config.get("unityContentDir", "Ziptide/Assets/Ziptide/Content")
    specs = {p.name[: -len(".spec.json")] for p in (root / config.get("worldSpecDir", "docs/worldspecs")).glob("*.spec.json")}
    compiler = config.get("worldSpecCompiler", "Ziptide/Assets/Ziptide/Editor/Spec/WorldSpecCompiler.cs")
    nodes: list[Node] = []
    for folder, suffix, kind in ((base / "Worlds" / "Packs", "_WorldPack.asset", "pack"),
                                 (base / "City" / "Generated", "_Layout.asset", "layout")):
        for p in sorted(folder.glob(f"*{suffix}")):
            scene = p.name[: -len(suffix)]
            if scene.endswith("Exit"):
                continue  # travel stubs, not worlds
            wid = world_for_scene(scene, config)
            if scene in specs:
                inputs, producer = [f"spec:{scene}"], compiler
            else:
                inputs, producer = ([f"story:world:{wid}"] if wid else []), None
            nodes.append(Node(f"unity:{kind}:{scene}", f"unity_{kind}", "unity_worlds",
                              paths=[_rel(root, p)], inputs=inputs, producer=producer))
    return nodes


def concept_intake(root: Path, config: dict, notes: list[str]) -> list[Node]:
    rel = config.get("conceptManifest", "docs/project_art_plan/concept_intake_manifest.json")
    data = _json(root / rel)
    if not isinstance(data, dict):
        notes.append(f"concept manifest {rel} not found")
        return []
    nodes: list[Node] = []
    for a in data.get("assets") or []:
        if not isinstance(a, dict) or not a.get("id"):
            continue
        paths = list(a.get("conceptPaths") or [])
        nodes.append(Node(f"concept:{a['id']}", "concept", "concept_intake", paths=paths,
                          entity={k: a.get(k) for k in ("id", "tier", "status", "specPath")},
                          inputs=[], note=str(a.get("displayName", ""))))
        if a.get("specPath"):
            nodes[-1].paths.append(a["specPath"])
    return nodes


def keeper_sidecars(root: Path, config: dict, notes: list[str]) -> list[Node]:
    folder = root / config.get("keeperSidecarDir", "docs/project_art_plan/keeper_sidecars")
    nodes: list[Node] = []
    for p in sorted(folder.glob("*.json")):
        if p.name == "index.json":
            continue
        d = _json(p)
        if not isinstance(d, dict) or not d.get("asset_id_proposed"):
            continue
        ext = [External(r.get("path") or f"(unarchived image for {d['asset_id_proposed']})", r.get("hash_sha256"))
               for r in d.get("image_records") or [] if isinstance(r, dict)]
        paths = [_rel(root, p)] + [x for x in (d.get("measured_spec"),) if x]
        nodes.append(Node(f"keeper:{d['asset_id_proposed']}", "keeper", "keeper_sidecars", paths=paths,
                          external=ext, note=str(d.get("display_name_working", ""))))
    return nodes


def hero_manifests(root: Path, config: dict, notes: list[str]) -> list[Node]:
    """Hero asset manifests (PRs #123/#124): each declared source file becomes a node, chained by
    stage, so concept -> export -> prefab is one traceable line with hashes at every step."""
    folder = root / config.get("heroManifestDir", "docs/project_art_plan/hero_assets")
    files = sorted(folder.glob("*.hero.json"))
    if not files:
        notes.append("no hero manifests on this branch (they arrive with PRs #123/#124)")
        return []
    policy = _json(root / config.get("heroPolicy", "docs/project_art_plan/hero_evidence_policy.json"))
    stages = (policy or {}).get("stages") if isinstance(policy, dict) else None
    stages = stages if isinstance(stages, list) and stages else DEFAULT_STAGES
    nodes: list[Node] = []
    for p in files:
        d = _json(p)
        if not isinstance(d, dict) or not d.get("assetId"):
            continue
        aid = d["assetId"]
        by_stage: dict[int, list[str]] = {}
        for s in d.get("sources") or []:
            if not isinstance(s, dict) or not s.get("id"):
                continue
            st = s.get("stage")
            idx = stages.index(st) if st in stages else len(stages)
            nid = f"hero:{aid}/{s['id']}"
            node = Node(nid, f"hero_source_{st}", "hero_manifests")
            if s.get("location") == "repo" and s.get("path"):
                node.paths = [s["path"]]
            else:
                node.external = [External(str(s.get("path", "")), s.get("sha256"), bool(s.get("placeholder")))]
            node.note = str(st)
            nodes.append(node)
            by_stage.setdefault(idx, []).append(nid)
        order = sorted(by_stage)
        for prev, cur in zip(order, order[1:]):
            for nid in by_stage[cur]:
                n = next(x for x in nodes if x.id == nid)
                n.inputs = sorted(by_stage[prev])
        all_src = [nid for i in order for nid in by_stage[i]]
        concept = d.get("conceptId") or (config.get("heroConceptLinks") or {}).get(aid)
        nodes.append(Node(f"hero:{aid}", "hero_asset", "hero_manifests", paths=[_rel(root, p)],
                          inputs=sorted(all_src) + ([f"concept:{concept}"] if concept else []),
                          note=str(d.get("displayName", ""))))
    return nodes


def route_cards(root: Path, config: dict, notes: list[str]) -> list[Node]:
    """GPT's Game Forge V2 route cards (docs/production/game_forge/W001.json, ...). Read only."""
    folder = root / config.get("routeCardDir", "docs/production/game_forge")
    files = sorted(p for p in folder.glob("W[0-9][0-9][0-9].json"))
    if not files:
        notes.append("no Game Forge route cards on this branch (GPT keeps them locally)")
        return []
    aliases = {v: k for k, v in (config.get("sceneWorldAliases") or {}).items()}
    specs = {p.name[: -len(".spec.json")] for p in (root / config.get("worldSpecDir", "docs/worldspecs")).glob("*.spec.json")}
    nodes = []
    for p in files:
        wid = p.stem
        inputs = [f"story:world:{wid}"]
        scene = aliases.get(wid)
        if scene and scene in specs:
            inputs.append(f"spec:{scene}")
        nodes.append(Node(f"route:{wid}", "route_card", "route_cards", paths=[_rel(root, p)], inputs=inputs))
    return nodes


def declared_links(root: Path, config: dict, notes: list[str]) -> list[Node]:
    """Chains no manifest covers yet (a Hunyuan or Tripo run, a Blender cleanup, a prefab), written
    by hand in trace_links.json."""
    rel = config.get("declaredLinks", "docs/production/game_forge/trace/trace_links.json")
    data = _json(root / rel)
    if not isinstance(data, dict):
        notes.append(f"declared links {rel} not found")
        return []
    nodes = []
    for d in data.get("nodes") or []:
        if not isinstance(d, dict) or not d.get("id"):
            continue
        nodes.append(Node(
            str(d["id"]), str(d.get("kind", "declared")), "declared_links",
            paths=[str(x) for x in d.get("paths") or []],
            external=[External(str(e.get("path", "")), e.get("sha256"), bool(e.get("placeholder")))
                      for e in d.get("external") or [] if isinstance(e, dict)],
            inputs=[str(x) for x in d.get("inputs") or []],
            producer=d.get("producer"), note=str(d.get("note", ""))))
    return nodes


ADAPTERS = (story_catalog, world_specs, unity_worlds, concept_intake, keeper_sidecars, hero_manifests,
            route_cards, declared_links)


def collect(root: Path, config: dict) -> tuple[list[Node], list[str]]:
    notes: list[str] = []
    nodes: list[Node] = []
    for adapter in ADAPTERS:
        nodes.extend(adapter(root, config, notes))
    return nodes, notes
