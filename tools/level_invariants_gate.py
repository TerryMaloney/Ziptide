#!/usr/bin/env python3
"""Level invariants gate — the rules that must hold in EVERY world.

Reads committed layout and world-pack data only (about a second, no Unity), and checks the
invariants from docs/design/LEVEL_INVARIANTS.md that are decidable from data:

  PL1  a ground creature zone overlaps no building, facade row, prop cluster, canal or hazard
  PL2  a flying drone zone overlaps no hazard and no enclosed building (props are allowed)
  S1   depth order: playable ground -> outskirts -> distant skyline -> horizon anchors
  A1   every world pack has an AudioProfile
  D1   every world pack declares a `player` spawn marker
  D2   every content world grants at least one flag
  D3   every pack points at a real scene under a project scene root (Assets/Ziptide/Scenes or
       Assets/Scenes, plus any enabled Build Settings entry), and at only one
  D5   no world lists itself as a travel destination

Why data-only: anything that reads committed files runs here in a second. Anything that needs a
live scene belongs in the Unity world audit. That separation is not style -- putting a docs-only
check inside a Unity test cost this project a 27-hour red streak.

Usage:
    python3 tools/level_invariants_gate.py            # report, exit 0
    python3 tools/level_invariants_gate.py --strict   # exit 2 when findings exist
    python3 tools/level_invariants_gate.py --project C:/Ziptide-gpt/Ziptide --json-report out.json
        # read-only run against another Unity project folder (a local checkout); the JSON report
        # then records which packs and scenes git does not track (generated locally)

Scene roots (Pilot 27): ScenePatcherCavern saves its cave worlds to Assets/Scenes/ while every
other patcher uses Assets/Ziptide/Scenes/. D3 used to look only in the second, so a generated
W011_Undercroft was reported missing even though the build ships it.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
PROJECT = REPO / "Ziptide"
CONTENT = PROJECT / "Assets" / "Ziptide" / "Content"
LAYOUTS = [CONTENT / "City", CONTENT / "City" / "Generated"]
PACKS = CONTENT / "Worlds" / "Packs"
SCENES = PROJECT / "Assets" / "Ziptide" / "Scenes"

# Folders, relative to the Unity project, where this project's own scenes live. Vendor demo scenes
# (Photon, XR samples) sit elsewhere under Assets and must never satisfy D3.
SCENE_ROOTS = ("Assets/Ziptide/Scenes", "Assets/Scenes")
BUILD_SETTINGS = "ProjectSettings/EditorBuildSettings.asset"


def project_paths(project: pathlib.Path) -> dict:
    content = project / "Assets" / "Ziptide" / "Content"
    return {
        "layouts": [content / "City", content / "City" / "Generated"],
        "packs": content / "Worlds" / "Packs",
    }


def build_settings_scenes(project: pathlib.Path) -> dict:
    """Build Settings entries as {project-relative path: enabled}. Empty when the file is absent."""
    path = project / BUILD_SETTINGS
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    return {p: e == "1" for e, p in re.findall(r"enabled: (\d)\s+path: (\S+)", text)}


def discover_scenes(project: pathlib.Path, roots=SCENE_ROOTS) -> dict:
    """Scene name -> sorted project-relative paths, from every scene root and every enabled Build
    Settings entry that exists on disk."""
    found: dict = {}
    for root in roots:
        base = project / root
        if base.is_dir():
            for path in base.rglob("*.unity"):
                found.setdefault(path.stem, set()).add(path.relative_to(project).as_posix())
    for rel, enabled in build_settings_scenes(project).items():
        if enabled and (project / rel).is_file():
            found.setdefault(pathlib.PurePosixPath(rel).stem, set()).add(rel)
    return {stem: sorted(paths) for stem, paths in found.items()}


def scenes_outside_roots(project: pathlib.Path, stem: str, roots=SCENE_ROOTS) -> list:
    assets = project / "Assets"
    if not assets.is_dir():
        return []
    hits = []
    for path in assets.rglob(stem + ".unity"):
        rel = path.relative_to(project).as_posix()
        if not any(rel.startswith(r.rstrip("/") + "/") for r in roots):
            hits.append(rel)
    return sorted(hits)


def git_untracked(project: pathlib.Path, rels) -> set:
    """Project-relative paths git does not track. Empty set when git is unavailable or the project
    is not in a repository; the report says which (tracked_known)."""
    rels = sorted(set(rels))
    if not rels:
        return set()
    try:
        out = subprocess.run(["git", "-C", str(project), "ls-files", "--", *rels],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return set()
    if out.returncode != 0:
        return set()
    tracked = {line.strip() for line in out.stdout.splitlines() if line.strip()}
    top = subprocess.run(["git", "-C", str(project), "rev-parse", "--show-prefix"],
                         capture_output=True, text=True, timeout=30)
    prefix = top.stdout.strip() if top.returncode == 0 else ""
    tracked = {t[len(prefix):] if prefix and t.startswith(prefix) else t for t in tracked}
    return {r for r in rels if r not in tracked}


def git_available(project: pathlib.Path) -> bool:
    try:
        out = subprocess.run(["git", "-C", str(project), "rev-parse", "--is-inside-work-tree"],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return out.returncode == 0 and out.stdout.strip() == "true"


def load_asset(path: pathlib.Path) -> dict:
    """Parse a Unity ScriptableObject .asset into a plain dict.

    Object references are replaced with a marker before parsing: `{fileID: 0}` means "unset" and
    that distinction is the whole point of the AudioProfile check.
    """
    try:
        import yaml
    except ImportError:  # pragma: no cover - PyYAML ships with the runner image
        print("PyYAML is required for the level invariants gate.", file=sys.stderr)
        raise

    raw = path.read_text(encoding="utf-8", errors="replace")
    if "MonoBehaviour:" not in raw:
        return {}
    body = raw.split("MonoBehaviour:", 1)[1]
    body = re.sub(r"\{fileID: 0\}", "'__UNSET__'", body)
    body = re.sub(r"\{fileID: [^}]*\}", "'__REF__'", body)
    try:
        parsed = yaml.safe_load("root:\n" + "\n".join("  " + line for line in body.splitlines()))
    except Exception:
        return {}
    return (parsed or {}).get("root") or {}


def rect(cx: float, cz: float, sx: float, sz: float):
    return (cx - sx / 2.0, cx + sx / 2.0, cz - sz / 2.0, cz + sz / 2.0)


def overlaps(a, b) -> bool:
    return not (a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2])


def v(node, key, default=0.0) -> float:
    if not isinstance(node, dict):
        return default
    try:
        return float(node.get(key, default))
    except (TypeError, ValueError):
        return default


def collect_footprints(layout: dict):
    """Enclosed volumes (buildings, facade rows), low props, and hazards/canals."""
    enclosed, props, hazards = [], [], []

    for district in layout.get("districts") or []:
        if not isinstance(district, dict):
            continue
        anchor, bounds = district.get("anchor") or {}, district.get("bounds") or {}
        ax, az = v(anchor, "x"), v(anchor, "z")
        bx, bz = v(bounds, "x"), v(bounds, "y")
        if bx <= 0 or bz <= 0:
            continue
        did = district.get("id", "district")

        for hero in district.get("heroBuildings") or []:
            if not isinstance(hero, dict):
                continue
            local, foot = hero.get("localPos") or {}, hero.get("footprint") or {}
            enclosed.append((f"{did}/{hero.get('id', 'hero')}",
                             rect(ax + v(local, "x"), az + v(local, "z"),
                                  v(foot, "x"), v(foot, "y"))))

        # CityBuilder lines each district edge with facades inset 2 m, 3 m deep.
        for offset, along_x in ((bz / 2 - 2, True), (-(bz / 2 - 2), True),
                                (bx / 2 - 2, False), (-(bx / 2 - 2), False)):
            enclosed.append((f"{did}/facades",
                             rect(ax, az + offset, bx, 3.0) if along_x
                             else rect(ax + offset, az, 3.0, bz)))

        for prop in district.get("props") or []:
            if not isinstance(prop, dict):
                continue
            centre, size = prop.get("center") or {}, prop.get("size") or {}
            props.append((f"{did}/props",
                          rect(ax + v(centre, "x"), az + v(centre, "z"),
                               v(size, "x"), v(size, "y"))))

    for canal in layout.get("canals") or []:
        if not isinstance(canal, dict):
            continue
        centre, size = canal.get("center") or {}, canal.get("size") or {}
        hazards.append(("canal", rect(v(centre, "x"), v(centre, "z"),
                                      v(size, "x"), v(size, "y"))))

    for hazard in layout.get("hazards") or []:
        if not isinstance(hazard, dict):
            continue
        centre, size = hazard.get("center") or {}, hazard.get("size") or {}
        hazards.append((hazard.get("id", "hazard"),
                        rect(v(centre, "x"), v(centre, "z"), v(size, "x"), v(size, "z"))))

    return enclosed, props, hazards


def check_layout(path: pathlib.Path, findings: list) -> None:
    layout = load_asset(path)
    if not layout or not layout.get("districts"):
        return
    world = path.stem
    enclosed, props, hazards = collect_footprints(layout)

    def zone_rect(zone):
        centre = zone.get("center") or {}
        r = v(zone, "radius", 1.0)
        return rect(v(centre, "x"), v(centre, "z"), r * 2, r * 2)

    # PL1 — ground creatures must stand on clear, non-toxic ground.
    for zone in layout.get("creatureZones") or []:
        if not isinstance(zone, dict):
            continue
        zr = zone_rect(zone)
        hit = [n for n, r in enclosed + props + hazards if overlaps(zr, r)]
        if hit:
            findings.append(
                f"[PL1] {world}: creature zone '{zone.get('id')}' "
                f"({zone.get('creatureId')}) overlaps {sorted(set(hit))} — "
                f"creatures would spawn inside geometry or in a hazard.")

    # PL2 — flying drones may pass over low props, but never through a building or a hazard.
    for zone in layout.get("droneZones") or []:
        if not isinstance(zone, dict):
            continue
        zr = zone_rect(zone)
        hit = [n for n, r in enclosed + hazards if overlaps(zr, r)]
        if hit:
            findings.append(
                f"[PL2] {world}: drone zone '{zone.get('id')}' overlaps {sorted(set(hit))} — "
                f"the player would have to fight it inside geometry or standing in a hazard.")

    # S1 — the world must read outward. A fake distant skyline inside the scatter band puts
    # buildings in FRONT of the things they are meant to sit behind.
    rings = layout.get("rings") or {}
    if rings.get("enabled") in (1, True):
        skyline = v(layout, "skylineRingRadius")
        outskirts = v(rings, "outskirtsRadius")
        pillars = v(rings, "gatePillarDistance")
        seawall = v(rings, "seaWallRadius")
        order = [("sea wall", seawall), ("outskirts", outskirts),
                 ("skyline", skyline), ("horizon anchors", pillars)]
        present = [(name, value) for name, value in order if value > 0]
        for (an, av), (bn, bv) in zip(present, present[1:]):
            if av >= bv:
                findings.append(
                    f"[S1] {world}: {an} ({av:.0f} m) is not inside {bn} ({bv:.0f} m) — "
                    f"the world would render out of depth order.")


# Dev, sandbox and arena surfaces are not story worlds: they are deliberately reachable rooms with
# no contract and no progression, so the "grants nothing" and "no spawn marker" rules do not apply.
# They are NOT exempt from A1 -- a silent arena is still a silent arena.
NON_STORY_WORLDS = {
    "Sandbox_WorldPack", "TestRoom_WorldPack", "D0_WorldPack",
    "StarterWorld_WorldPack", "PvP_Arena01_WorldPack",
}


def has_transfer_route(name, scene, shipping, project, packs_dir):
    """Transfers have an onward station or a return trigger in place of a job reward."""
    if name != scene + "_WorldPack":
        return False
    if scene == "SpaceLane_Trial" and "ToxicCity" in shipping:
        level = project / "Assets/Ziptide/Scenes" / (scene + ".unity")
        target = packs_dir / "ToxicCity_WorldPack.asset"
        meta = target.with_suffix(".asset.meta")
        if not (level.is_file() and meta.is_file() and target.is_file()):
            return False
        guid = re.search(r"(?m)^guid: ([0-9a-f]{32})$", meta.read_text(encoding="utf8"))
        if not guid or (load_asset(target) or {}).get("sceneName") != "ToxicCity":
            return False
        return bool(re.search(r"destinationPacks:\s+- \{fileID: 11400000, guid: " + guid[1] + ",",
                              level.read_text(encoding="utf8")))
    if scene == "W011_Undercroft" and "W011_TheHum" in shipping:
        level = project / "Assets/Scenes" / (scene + ".unity")
        return level.is_file() and any(
            "ProximityTravelTrigger" in component and "m_Enabled: 1" in component and
            "destinationSceneName: W011_TheHum\n" in component and
            re.search(r"(?m)^  requiredFlag: *$", component)
            for component in level.read_text(encoding="utf8").split("--- !u!"))
    return False


def check_packs(findings: list, project: pathlib.Path | None = None, records: list | None = None,
                require_build_settings: bool = False, scene_roots=SCENE_ROOTS) -> None:
    """Pack contract checks. `records`, when given, receives one dict per finding (code, pack,
    scene, paths) for the JSON report; `findings` keeps the historical one-line strings."""
    project = project or PROJECT
    packs_dir = project_paths(project)["packs"]
    if not packs_dir.is_dir():
        return

    def add(code: str, name: str, message: str, sep: str = ": ", **extra) -> None:
        findings.append(f"[{code}] {name}{sep}{message}")
        if records is not None:
            records.append({"code": code, "pack": name, "message": message, **extra})

    scenes = discover_scenes(project, scene_roots)
    in_build = {pathlib.PurePosixPath(p).stem for p, on in build_settings_scenes(project).items() if on}
    packs = {}
    for path in sorted(packs_dir.glob("*.asset")):
        data = load_asset(path)
        if data:
            packs[path.stem] = data

    roots_text = " or ".join(scene_roots)
    for name, pack in packs.items():
        scene = pack.get("sceneName") or ""
        is_exit = "Exit" in name

        # D3 — an exit that points nowhere real is a door into a test scene.
        if not scene:
            add("D3", name, "has no sceneName.", scene="")
        elif scene not in scenes:
            elsewhere = scenes_outside_roots(project, scene, scene_roots)
            hint = (f" Found only at {', '.join(elsewhere)}, outside the scene roots."
                    if elsewhere else "")
            add("D3", name, f"sceneName '{scene}' is not a scene under {roots_text}.{hint}",
                scene=scene, outside_roots=elsewhere)
        elif len(scenes[scene]) > 1:
            add("D3", name,
                f"sceneName '{scene}' matches {len(scenes[scene])} scenes ({', '.join(scenes[scene])}) "
                f"— Unity loads scenes by name, so which one ships is ambiguous.",
                scene=scene, paths=scenes[scene])
        elif require_build_settings and scene not in in_build:
            add("D3", name,
                f"sceneName '{scene}' exists ({scenes[scene][0]}) but is not an enabled Build "
                f"Settings scene.", scene=scene, paths=scenes[scene])

        if is_exit:
            continue

        # D1 — you cannot arrive in a world with no arrival point.
        markers = pack.get("spawnMarkers") or []
        if name not in NON_STORY_WORLDS and not any(
                isinstance(m, dict) and m.get("markerId") == "player" for m in markers):
            add("D1", name, "no 'player' spawn marker.", scene=scene)

        # A1 — a world with no audio profile is a silent world. Quiet is allowed; FORGETTING is not,
        # and without an explicit declaration those two are indistinguishable from the data.
        if pack.get("audioProfile") == "__UNSET__" and not pack.get("deliberatelySilent"):
            add("A1", name, "no AudioProfile and not marked deliberatelySilent — "
                "cannot tell an authored-quiet world from a forgotten one.", scene=scene)

        # D2 — a world that grants nothing can never unlock what comes after it.
        job_flags = pack.get("jobs") or []
        if name not in NON_STORY_WORLDS and not (pack.get("flagsGranted") or job_flags or has_transfer_route(name, scene, scenes, project, packs_dir)):
            add("D2", name, "grants no flags and has no jobs — nothing gated behind this "
                "world could ever unlock.", scene=scene)

    # D5 — a world listing itself is a destination that goes nowhere. An EXIT pack legitimately
    # names another world's scene (that is what an exit is), so neither side may be an exit.
    for name, pack in packs.items():
        if "Exit" in name:
            continue
        scene = pack.get("sceneName") or ""
        for other, candidate in packs.items():
            if other == name or "Exit" in other:
                continue
            if candidate.get("sceneName") == scene and scene:
                add("D5", name, sep=" ", message=f"and {other} both claim scene '{scene}' — a ship helm would "
                    f"offer the world you are standing in.", scene=scene, other=other)
                break


def pack_inventory(project: pathlib.Path) -> dict:
    """Which packs and pack scenes exist, and which git does not track (generated locally)."""
    packs_dir = project_paths(project)["packs"]
    pack_rels = ([p.relative_to(project).as_posix() for p in sorted(packs_dir.glob("*.asset"))]
                 if packs_dir.is_dir() else [])
    scene_rels = sorted({p for paths in discover_scenes(project).values() for p in paths})
    known = git_available(project)
    untracked = git_untracked(project, pack_rels + scene_rels) if known else set()
    return {
        "tracked_known": known,
        "packs": len(pack_rels),
        "scenes": len(scene_rels),
        "untracked_packs": sorted(r for r in pack_rels if r in untracked),
        "untracked_scenes": sorted(r for r in scene_rels if r in untracked),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strict", action="store_true",
                        help="exit 2 when findings exist")
    parser.add_argument("--json-report", help="write findings as JSON")
    parser.add_argument("--project", help="Unity project folder to read (default: this repo's "
                        "Ziptide/). Read-only.")
    parser.add_argument("--require-build-settings", action="store_true",
                        help="D3 also fails a pack whose scene is not an enabled Build Settings "
                             "entry (run after the build hooks have added generated scenes)")
    args = parser.parse_args(argv)

    project = pathlib.Path(args.project).resolve() if args.project else PROJECT
    findings: list = []
    records: list = []
    seen = set()
    for folder in project_paths(project)["layouts"]:
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.asset")):
            if path in seen:
                continue
            seen.add(path)
            check_layout(path, findings)
    check_packs(findings, project=project, records=records,
                require_build_settings=args.require_build_settings)

    if findings:
        print(f"LEVEL INVARIANTS: {len(findings)} finding(s)\n")
        for finding in findings:
            print("  " + finding)
    else:
        print("LEVEL INVARIANTS: clean.")

    if args.json_report:
        out = pathlib.Path(args.json_report)
        out.parent.mkdir(parents=True, exist_ok=True)
        report = {
            "findings": findings,
            "records": records,
            "project": project.name if args.project else "Ziptide",
            "scene_roots": list(SCENE_ROOTS),
            "require_build_settings": args.require_build_settings,
            "inventory": pack_inventory(project),
        }
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return 2 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
