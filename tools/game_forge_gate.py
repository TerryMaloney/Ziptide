"""Game Forge V2: design coverage + opening-route contracts. No Unity asset writes."""
import argparse
import json
import re
from pathlib import Path
import yaml
try:
    from . import worldspec_contract_gate as contracts
except ImportError:
    import worldspec_contract_gate as contracts

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/production/game_forge"
GAME = ROOT / "Ziptide/Assets/Ziptide"
PACKS = GAME / "Content/Worlds/Packs"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def asset(path):
    return yaml.safe_load(read(path).split("MonoBehaviour:", 1)[1])


def check_route(card, available):
    """Main route cannot depend on an optional detour; returns guaranteed outputs only."""
    titles = [row[0] for row in card["route"]]
    if not titles or len(set(titles)) != len(titles):
        raise ValueError("empty or duplicate route")
    seen = set(titles)
    owned = set(available)
    for name, minutes, need, give, action, retry in card["route"]:
        missing = set(need) - owned
        if missing:
            raise ValueError(f"{name} needs {sorted(missing)} before it is available")
        if not action.strip() or not retry.strip() or minutes <= 0:
            raise ValueError(f"{name} missing action, recovery or pacing")
        owned.update(give)
    for name, start, end, minutes, action in card["extras"]:
        if name in seen or titles.index(start) >= titles.index(end) or minutes <= 0 or not action.strip():
            raise ValueError(f"{name} invalid branch or return")
        seen.add(name)
    if card["completion"] not in owned - set(available):
        raise ValueError("missing completion")
    return owned


def coverage(checks, card):
    missing = set(checks) - set(card["plan"])
    stale = (set(card["plan"]) | set(card["evidence"])) - set(checks)
    if missing or stale:
        raise ValueError(f"unanswered {sorted(missing)}, unknown {sorted(stale)}")
    for key, answer in card["plan"].items():
        if not answer.strip() or answer.strip().lower() in ("todo", "tbd"):
            raise ValueError(f"empty design: {key}")


def placements(source, expected):
    for block, rows in expected.items():
        for row in rows:
            matches = [x for x in source.get(block) or []
                       if all(x.get(k) == v for k, v in row.items() if k != "minimum")]
            if len(matches) < row.get("minimum", 1):
                raise ValueError(f"missing {block}: {row}")


def inspect(card, jobs, settings):
    scene = card["scene"]
    path = PACKS / (scene + "_WorldPack.asset")
    pack = asset(path)
    if (pack["sceneName"], pack["packId"]) != (scene, card["pack"]):
        raise ValueError("pack identity mismatch")
    if sorted(pack.get("flagsRequired") or []) != sorted(card["requires"]):
        raise ValueError("entry flags changed")
    if not (pack.get("audioProfile") or {}).get("guid"):
        raise ValueError("no audio profile reference")
    refs = contracts._block_guids(read(path), "jobs")
    job = next((jobs[r] for r in refs if asset(jobs[r])["jobId"] == card["job"]), None)
    if not job or asset(job)["completionFlag"] != card["completion"]:
        raise ValueError("job or completion flag mismatch")
    steps = [asset(jobs[r]) for r in contracts._block_guids(read(job), "steps")]
    if [s["stepId"] for s in steps] != card["steps"]:
        raise ValueError("job order changed")
    for step in steps:
        for key, value in card.get("bindings", {}).get(step["stepId"], {}).items():
            if step.get(key) != value:
                raise ValueError(f"{step['stepId']} expected {key}={value}")
    placements(pack, card["assets"])
    if "spec" in card:
        spec = json.loads(read(ROOT / "docs/worldspecs" / (card["spec"] + ".spec.json")))
        placements(spec, card["assets"])
    if "exit" in card and asset(PACKS / (scene + "Exit_WorldPack.asset"))["sceneName"] != card["exit"]:
        raise ValueError("wrong exit")
    for name, anchors in card["sceneFiles"].items():
        file = GAME / "Scenes" / (name + ".unity")
        text = read(file)
        if Path(name).name == scene:
            if "worldPack: {fileID: 11400000, guid: " + guid(path) not in text:
                raise ValueError(f"{scene} wrong scene pack")
            if "exit" in card and guid(PACKS / (scene+"Exit_WorldPack.asset")) not in text:
                raise ValueError(f"{scene} missing exit reference")
        if file.relative_to(GAME.parents[1]).as_posix() not in settings:
            raise ValueError(f"{name} missing from build list")
        for anchor in anchors:
            if name == "SpaceLane_Trial" and anchor == "DockPad" and "  orbitalHull: 1" in text:
                # In the QA vessel, D3 supports the spawn and pilot. The old slab crosses the stair.
                # Unity also requires a floor hit and head clearance at both anchors.
                for token in ("m_Name: COL_Floor_D3_", "m_Name: CockpitStandAnchor",
                              "physicalHelmEnabled: 1", "m_Name: ClawArm_Wrist"):
                    if token not in text:
                        raise ValueError(f"{name} missing orbital deck token {token}")
                continue
            if anchor not in text:
                raise ValueError(f"{name} missing scene token {anchor}")

    return pack["audioProfile"]["guid"]


def recipe(actual, expected):
    totals = {}
    for row in actual["costs"]:
        key = row["resourceId"]
        if not row["amount"] > 0:
            raise ValueError("invalid ingredient")
        totals[key] = totals.get(key, 0) + row["amount"]
    if totals != expected["costs"] or any(actual[k] != v for k, v in expected.items() if k != "costs"):
        raise ValueError("economy contract drift")

def scaffold(world):
    """Print a draft from the current baseline, never overwrite a live card."""
    if not re.fullmatch(r"W[0-9]{3}", world):
        raise ValueError("expected W followed by three digits")
    baseline = json.loads(read(DATA / "baseline.json"))
    if world in baseline["worlds"] or (DATA / (world+".json")).exists():
        raise ValueError("already registered")
    print(json.dumps(dict(id=world, version=baseline["version"], scene="", pack="", job="",
                          completion="", steps=[], bindings={}, requires=[], assets={},
                          sceneFiles={}, route=[], extras=[], evidence={},
                          plan=dict.fromkeys(baseline["checks"], "TODO")), indent=2))


def validate_chain(card):
    if not card["steps"] or set(card["steps"]) != set(card["bindings"]):
        raise ValueError("every job step needs a binding")
    if not any(Path(name).name == card["scene"] for name in card["sceneFiles"]):
        raise ValueError("missing main scene")
    if not all(card["sceneFiles"].values()):
        raise ValueError("empty scene checks")
    for key in card["evidence"]:
        if not isinstance(card["evidence"][key], str) or not card["evidence"][key].strip():
            raise ValueError(f"blank evidence: {key}")


def guid(path):
    return yaml.safe_load(read(Path(str(path)+".meta")))["guid"]


def validate_script(script):
    glyphs = script["glyphs"]
    expected = [(root, form) for form in script["forms"] for root in script["roots"]]
    if len(set(expected)) != 224 or len(glyphs) != 224:
        raise ValueError("Foundry atlas must have 224 unique entries")
    for index, (root, form) in enumerate(expected):
        row = glyphs[index]
        if (row["id"], row["root"], row["form"]) != (f"F{index:03}", root, form):
            raise ValueError(f"wrong glyph in slot {index}")
    ids = {g["id"] for g in glyphs}
    for name, sequence in script["phrases"].items():
        if not sequence or not set(sequence) <= ids:
            raise ValueError(f"invalid inscription {name}")


def run(detail=False, design=False):
    validate_script(json.loads(read(DATA / "foundry_script.json")))
    baseline = json.loads(read(DATA / "baseline.json"))
    jobs = {} if design else contracts._guid_index(GAME / "Content/Jobs")
    settings = set() if design else set(re.findall(r"- enabled: 1\s+path: (\S+)", read(
        ROOT / "Ziptide/ProjectSettings/EditorBuildSettings.asset")))
    have = set()
    profiles = {}
    if not baseline["checks"] or not baseline["worlds"]:
        raise ValueError("empty campaign")
    total = 0
    for world in baseline["worlds"]:
        card = json.loads(read(DATA / (world + ".json")))
        if card["id"] != world or card["version"] != baseline["version"]:
            raise ValueError(f"{world} identity/version mismatch")
        coverage(baseline["checks"], card)
        if not set(card["requires"]) <= have:
            raise ValueError(f"{world} unmet entry condition")
        have = check_route(card, have)
        validate_chain(card)
        audio = None if design else inspect(card, jobs, settings)
        if audio and audio in profiles:
            print(f"REVIEW: {world} shares ambient profile with {profiles[audio]}")
        profiles[audio] = world
        minutes = sum(r[1] for r in card["route"])
        total += minutes
        print(f"{world} {card['scene']}: {minutes} min target; {len(card['steps'])} steps; "
              f"{len(card['plan'])} design checks; {len(card['evidence'])} evidence references (unverified)")
        if detail:
            for name, duration, _, _, action, retry in card["route"]:
                print(f"  {name} ({duration}m): {action}. Recovery: {retry}")
            for name, start, end, duration, action in card["extras"]:
                print(f"  + {name} ({duration}m) {start} -> {end}: {action}")
            for key, prompt in baseline["checks"].items():
                print(f"  [{key}] {prompt} {card['plan'][key]}")
    if design:
        print("Design only. Run without --design after scene generation.")
        return
    for name, expected in baseline["recipes"].items():
        recipe(asset(GAME / "Resources/Recipes" / (name + ".asset")), expected)
    print(f"{total} min main target. Static checks only. No runtime, reachability or Quest approval.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--new", metavar="WNNN", help="print an unregistered draft to stdout")
    parser.add_argument("--design", action="store_true", help="check plans without generated scenes")
    args = parser.parse_args()
    try:
        if args.new:
            scaffold(args.new)
        else:
            run(args.review, args.design)
    except (ValueError, OSError, KeyError, TypeError, IndexError, yaml.YAMLError) as error:
        raise SystemExit(f"Game Forge V2: {error}")
