"""Export static Forge bindings to the level inbox. Never promote a plan to a measurement."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import game_forge_gate as gate

GROUPS = {
    "navigation": "route architecture traversal light",
    "interaction_recovery": "feedback persistence comfort exit wearables",
    "encounter_variety": "encounter creature weapons abilities",
    "material_production": "seeds growth machines belts",
    "crafting": "craft",
    "optional_branches": "exploration traversal vehicle flight abilities",
    "campaign_continuity": "identity progression exit inscriptions",
    "replayability": "replay",
}
REVIEW = set("art sound music performance social".split())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(path):
    return {"path": path.relative_to(gate.ROOT).as_posix(), "sha256": sha(path)}


def export(library):
    started = datetime.now(timezone.utc).isoformat()
    baseline = gate.DATA / "baseline.json"
    script = gate.DATA / "foundry_script.json"
    data = json.loads(gate.read(baseline))
    specs = json.loads(gate.read(library))["areas"]
    if set(specs) != set(GROUPS):
        raise ValueError("evidence areas changed")
    cats = []
    for key in data["checks"]:
        areas = [a for a, ids in GROUPS.items() if key in ids.split()]
        row = dict(id=key, name=key.replace("_", " ").title())
        if areas:
            row["areas"] = areas
        elif key in REVIEW:
            row["notCovered"] = "Separate visual, audio, device or multiplayer review"
        else:
            raise ValueError("unmapped Forge category: " + key)
        cats.append(row)
    inputs = [Path(__file__).resolve(), Path(gate.__file__), Path(gate.contracts.__file__), baseline, script]
    hashes = {source(p)["path"]: sha(p) for p in inputs}
    hashes[library.name] = sha(library)
    digest = hashlib.sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    gate.run()
    for world in data["worlds"]:
        path = gate.DATA / (world + ".json")
        card = json.loads(gate.read(path))
        name = next(k for k in card["sceneFiles"] if Path(k).name == card["scene"])
        scene = gate.GAME / "Scenes" / (name + ".unity")
        asset = world.lower() + "_" + card["pack"]
        report = dict(schema="ziptide.forge_route_report/1", assetId=asset,
            producer=dict(name="game_forge_v2", version="2.1.0", sha256=digest),
            routeCard=dict(id=world, **source(path)), scene=source(scene),
            run=dict(method="scene_analysis", device="editor", startedAt=started,
                     endedAt=datetime.now(timezone.utc).isoformat()),
            categoryMap=dict(framework="Game Forge V2", count=len(cats), categories=cats), areas={})
        for area, spec in specs.items():
            if "scene_analysis" not in spec["methods"]:
                continue
            report["areas"][area] = dict(method="scene_analysis", measurements={},
                categories=GROUPS[area].split(),
                incomplete={c["metric"]: "Only serialized scene bindings inspected; no physical measurement"
                            for c in spec["checks"]})
        out = gate.ROOT / "Builds/HeroEvidence" / asset / "forge"
        out.mkdir(parents=True, exist_ok=True)
        target = out / "bindings.json"
        target.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    export(parser.parse_args().library)
