"""Original synthetic fixtures (flat rectangles, no game art) for the Pilot 63 visual check.

`write_all(out_dir)` writes one folder per case with before.json / after.json, PNGs and
expected.json. The same code always writes the same bytes, so the committed fixtures can be checked
against a fresh run. The scene is loosely a work station like Dispatch: a back wall, a desk, a worker
(resident), a lever (interactive) and a floor arrow (wayfinding). It is not taken from the game.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from .png import Image, write_png

W, H = 96, 64
DISPARITY = 8  # pixels at depth 1; a layer at depth d shifts left by round(DISPARITY / d) in the right eye

SKY, WALL, FLOOR = (120, 150, 190), (150, 120, 90), (70, 70, 60)
DESK, WORKER, LEVER, ARROW = (100, 80, 60), (40, 30, 25), (250, 240, 120), (90, 200, 200)
ID_WORKER, ID_LEVER, ID_ARROW, ID_EXTRA, ID_EXTRA2 = (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)

BASE_CAMERA = {"pos": [0.0, 1.6, -4.0], "yawDeg": 0.0, "pitchDeg": 0.0, "rollDeg": 0.0, "fovDeg": 90.0,
               "resolution": [W, H], "posture": "standing", "eyeHeightM": 1.6}
BASE_FREEZE = {"seed": 63, "timeOfDay": 0.4, "particles": "paused", "npcs": "pose_snapshot", "taa": "off"}


def L(name, rect, colour, depth=None, target=None):
    return {"name": name, "rect": list(rect), "colour": colour, "depth": depth, "target": target}


def base_layers():
    return [
        L("sky", (0, 0, W, 12), SKY),
        L("wall", (0, 12, W, 44), WALL),
        L("floor", (0, 44, W, H), FLOOR),
        L("fan", (72, 2, 84, 10), (180, 180, 180)),
        L("fan_blade", (77, 2, 79, 10), (60, 60, 60)),
        L("worker", (40, 18, 50, 40), WORKER, 6.5, "res.dockmaster"),
        L("desk", (30, 30, 62, 44), DESK, 6.0),
        L("lever", (66, 30, 72, 40), LEVER, 5.0, "int.relay_lever"),
        L("arrow", (14, 50, 26, 56), ARROW, 3.0, "way.floor_arrow"),
    ]


BASE_TARGETS = [
    {"id": "res.dockmaster", "subject": "story:people:dockmaster", "assetKey": "npc.dockmaster",
     "role": "resident", "required": True, "idColor": list(ID_WORKER), "expect": "any"},
    {"id": "int.relay_lever", "subject": "unity:prop:relay_lever", "assetKey": "prop.relay_lever",
     "role": "interactive", "required": True, "idColor": list(ID_LEVER), "expect": "any"},
    {"id": "way.floor_arrow", "subject": "unity:decal:floor_arrow", "assetKey": "decal.floor_arrow",
     "role": "wayfinding", "required": True, "idColor": list(ID_ARROW), "expect": "any"},
]
BASE_CONTROLS = [{"id": "ctrl.wall_upper_left", "rect": [2, 14, 10, 24]},
                 {"id": "ctrl.floor_right", "rect": [80, 56, 92, 62]}]


def _shift(layer, eye):
    if eye != "right" or not layer["depth"]:
        return layer["rect"]
    d = round(DISPARITY / layer["depth"])
    x0, y0, x1, y1 = layer["rect"]
    return [x0 - d, y0, x1 - d, y1]


def render(layers, eye, id_colours):
    col = [(0, 0, 0)] * (W * H)
    ids = [(0, 0, 0)] * (W * H)
    full = {}
    for layer in layers:
        x0, y0, x1, y1 = _shift(layer, eye)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        idc = id_colours.get(layer["target"], (0, 0, 0)) if layer["target"] else (0, 0, 0)
        if layer["target"]:
            full[layer["target"]] = full.get(layer["target"], 0) + max(0, x1 - x0) * max(0, y1 - y0)
        for y in range(y0, y1):
            for x in range(x0, x1):
                col[y * W + x] = tuple(layer["colour"])
                ids[y * W + x] = idc
    return Image(W, H, col), Image(W, H, ids), full


def _case_base():
    return {
        "before": {"layers": base_layers(), "targets": copy.deepcopy(BASE_TARGETS), "camera": dict(BASE_CAMERA),
                   "freeze": dict(BASE_FREEZE), "controls": copy.deepcopy(BASE_CONTROLS), "ignore": [], "blockers": []},
        "after": {"layers": base_layers(), "targets": copy.deepcopy(BASE_TARGETS), "camera": dict(BASE_CAMERA),
                  "freeze": dict(BASE_FREEZE), "controls": copy.deepcopy(BASE_CONTROLS), "ignore": [], "blockers": []},
        "eyes": ["mono"],
    }


def _set_expect(side, target_id, expect):
    for t in side["targets"]:
        if t["id"] == target_id:
            t["expect"] = expect


def _recolour(side, name, colour):
    for layer in side["layers"]:
        if layer["name"] == name:
            layer["colour"] = colour


def case_01():
    c = _case_base()
    c["eyes"] = ["left", "right"]
    c["about"] = "Good pass, stereo: the dockmaster's outfit was retextured as intended; the fan spins but is declared ambient."
    for s in ("before", "after"):
        _set_expect(c[s], "res.dockmaster", "change")
        c[s]["ignore"] = [{"id": "ign.fan", "rect": [70, 0, 86, 12], "reason": "declared ambient animation"}]
    _recolour(c["after"], "worker", (245, 240, 225))
    _recolour(c["after"], "fan_blade", (180, 180, 180))
    c["after"]["layers"].insert(5, L("fan_blade2", (72, 5, 84, 7), (60, 60, 60)))
    return c, {"verdict": "pass", "codes": []}


def case_02():
    c = _case_base()
    c["about"] = "Unchanged target: the pass was meant to retexture the dockmaster, but the capture is identical."
    for s in ("before", "after"):
        _set_expect(c[s], "res.dockmaster", "change")
    return c, {"verdict": "fail", "codes": ["target_unchanged"]}


def case_03():
    c = _case_base()
    c["about"] = ("Unrelated animation fools a whole-frame diff: the dockmaster did not change, but an undeclared fan "
                  "and a drifting cloud did, so a plain diff says 'changed'.")
    for s in ("before", "after"):
        _set_expect(c[s], "res.dockmaster", "change")
    c["before"]["layers"].insert(1, L("cloud", (10, 2, 30, 8), (220, 225, 235)))
    c["after"]["layers"].insert(1, L("cloud", (16, 2, 36, 8), (220, 225, 235)))
    _recolour(c["after"], "fan_blade", (180, 180, 180))
    c["after"]["layers"].insert(6, L("fan_blade2", (72, 5, 84, 7), (60, 60, 60)))
    return c, {"verdict": "fail", "codes": ["target_unchanged", "whole_frame_diff_misleading"]}


def case_04():
    c = _case_base()
    c["about"] = "Synthetic control: the floor arrow is still placed, but a slab now covers it (hidden target)."
    c["after"]["layers"].append(L("slab", (10, 47, 30, 59), (110, 110, 105), 2.8, "str.slab"))
    c["after"]["targets"].append({"id": "str.slab", "role": "structure", "required": False,
                                  "idColor": list(ID_EXTRA), "expect": "change", "assetKey": "prop.slab"})
    return c, {"verdict": "fail", "codes": ["target_occluded"]}


def case_05():
    c = _case_base()
    c["about"] = "Missing target: the relay lever is still listed as required but was not spawned."
    c["after"]["layers"] = [x for x in c["after"]["layers"] if x["name"] != "lever"]
    return c, {"verdict": "fail", "codes": ["target_missing"]}


def case_06():
    c = _case_base()
    c["eyes"] = ["left", "right"]
    c["about"] = ("Visible in one eye only: a near pillar added beside the station hides the relay lever from the right "
                  "eye but not the left. A mono capture of the left eye looks fine.")
    c["after"]["layers"].append(L("pillar", (72, 14, 84, 50), (85, 85, 95), 0.8, "str.pillar"))
    c["after"]["targets"].append({"id": "str.pillar", "role": "structure", "required": False,
                                  "idColor": list(ID_EXTRA), "expect": "change", "assetKey": "prop.pillar"})
    return c, {"verdict": "fail", "codes": ["target_one_eye_only"]}


def case_07():
    c = _case_base()
    c["about"] = ("Synthetic control: a ramp added in this pass encloses the capture camera, so the 'after' view is "
                  "the underside of the ramp.")
    c["after"]["layers"].append(L("ramp_underside", (0, 0, W, 50), (60, 60, 64), 0.5, "str.ramp"))
    c["after"]["targets"].append({"id": "str.ramp", "role": "structure", "required": False,
                                  "idColor": list(ID_EXTRA), "expect": "change", "assetKey": "prop.ramp"})
    c["after"]["blockers"] = [{"id": "ramp_01", "min": [-2.0, 0.0, -5.0], "max": [2.0, 2.2, -3.0]}]
    return c, {"verdict": "fail", "codes": ["camera_inside_geometry", "view_possibly_blocked", "target_occluded", "control_changed"]}


def case_08():
    c = _case_base()
    c["about"] = ("Synthetic control: two valve wheels share one asset key, but one is decorative and one is "
                  "interactive. The player and the trace graph cannot tell them apart.")
    for s in ("before", "after"):
        c[s]["layers"] += [L("valve_a", (4, 32, 10, 38), (30, 30, 35), 4.0, "deco.valve_a"),
                           L("valve_b", (86, 32, 92, 38), (30, 30, 35), 4.0, "int.valve_b")]
        c[s]["targets"] += [
            {"id": "deco.valve_a", "assetKey": "prop.valve_wheel", "role": "decorative", "required": False,
             "idColor": list(ID_EXTRA), "expect": "any"},
            {"id": "int.valve_b", "assetKey": "prop.valve_wheel", "role": "interactive", "required": True,
             "idColor": list(ID_EXTRA2), "expect": "any"}]
    return c, {"verdict": "fail", "codes": ["asset_key_role_conflict"]}


def case_09():
    c = _case_base()
    c["about"] = ("Unmatched views: the after camera moved 0.3 m and the FoV went from 90 to 100 degrees, so no "
                  "pixel comparison is trustworthy. The verdict is inconclusive, not fail.")
    for s in ("before", "after"):
        _set_expect(c[s], "res.dockmaster", "change")
    c["after"]["camera"]["pos"] = [0.0, 1.6, -3.7]
    c["after"]["camera"]["fovDeg"] = 100.0
    for layer in c["after"]["layers"]:
        if layer["depth"]:
            x0, y0, x1, y1 = layer["rect"]
            layer["rect"] = [x0 - 2, y0 - 1, x1 + 2, y1 + 1]
    return c, {"verdict": "inconclusive", "codes": ["views_not_matched"]}


def case_10():
    c = _case_base()
    c["about"] = "Low contrast: the dockmaster's new outfit is almost the colour of the wall behind them."
    for s in ("before", "after"):
        _set_expect(c[s], "res.dockmaster", "change")
    _recolour(c["after"], "worker", (160, 128, 98))
    return c, {"verdict": "pass", "codes": ["low_contrast"]}


def case_11():
    c = _case_base()
    c["about"] = ("Known false positive: the view legitimately faces a plain wall with a door. The flat-colour "
                  "heuristic warns; the geometry check (camera not inside anything) clears it.")
    for s in ("before", "after"):
        c[s]["layers"] = [L("wall_close", (0, 0, W, H), WALL),
                          L("door", (40, 20, 56, 64), (40, 40, 45), 2.0, "int.door")]
        c[s]["targets"] = [{"id": "int.door", "assetKey": "prop.door", "role": "interactive", "required": True,
                            "idColor": list(ID_LEVER), "expect": "any"}]
        c[s]["controls"] = [{"id": "ctrl.wall_upper_left", "rect": [2, 2, 12, 12]}]
        c[s]["blockers"] = [{"id": "wall_01", "min": [-5.0, 0.0, -1.0], "max": [5.0, 4.0, -0.8]}]
    return c, {"verdict": "pass", "codes": ["view_possibly_blocked"]}


def case_12():
    c = _case_base()
    c["about"] = ("Negative control changed: the intended retexture is there, but the whole back wall got brighter "
                  "(exposure or lighting not frozen), so the diff cannot be trusted. The brighter wall also drops the "
                  "dockmaster's contrast below 3:1, which the check reports too.")
    for s in ("before", "after"):
        _set_expect(c[s], "res.dockmaster", "change")
    _recolour(c["after"], "worker", (245, 240, 225))
    _recolour(c["after"], "wall", (175, 145, 115))
    return c, {"verdict": "fail", "codes": ["control_changed", "change_outside_targets", "low_contrast"]}


CASES = {
    "01_good_retexture_stereo": case_01,
    "02_target_unchanged": case_02,
    "03_unrelated_animation": case_03,
    "04_hidden_under_slab": case_04,
    "05_missing_target": case_05,
    "06_visible_one_eye_only": case_06,
    "07_camera_under_ramp": case_07,
    "08_conflicting_asset_keys": case_08,
    "09_unmatched_views": case_09,
    "10_low_contrast": case_10,
    "11_false_positive_plain_wall": case_11,
    "12_negative_control_changed": case_12,
}


def _write_side(folder: Path, side_name: str, side: dict, eyes: list, view_id: str, about: str):
    id_colours = {t["id"]: tuple(t["idColor"]) for t in side["targets"] if t.get("idColor")}
    eyes_out = {}
    fulls = {}
    for eye in eyes:
        col, ids, full = render(side["layers"], eye, id_colours)
        cname, iname = f"{side_name}_{eye}.png", f"{side_name}_{eye}_ids.png"
        write_png(folder / cname, col)
        write_png(folder / iname, ids)
        eyes_out[eye] = {"color": cname, "ids": iname}
        fulls[eye] = full
    targets = []
    for t in side["targets"]:
        t = dict(t)
        t["fullPixels"] = {eye: fulls[eye].get(t["id"], 0) for eye in eyes}
        targets.append(t)
    manifest = {
        "schema": "ziptide.visual_capture/1",
        "viewId": view_id,
        "location": "synthetic_station",
        "side": side_name,
        "about": about,
        "source": {"kind": "synthetic", "producer": "tools/visual_qa/fixtures.py"},
        "camera": side["camera"],
        "freeze": side["freeze"],
        "eyes": eyes_out,
        "targets": targets,
        "controls": side["controls"],
        "ignore": side["ignore"],
        "geometry": {"blockers": side["blockers"]},
    }
    if len(eyes) == 2:
        manifest["stereo"] = {"ipdM": 0.063}
    (folder / f"{side_name}.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def write_all(out_dir: Path) -> list:
    out_dir = Path(out_dir)
    names = []
    for name, fn in CASES.items():
        case, expected = fn()
        folder = out_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        view_id = f"synthetic.{name}"
        for side in ("before", "after"):
            _write_side(folder, side, case[side], case["eyes"], view_id, case.get("about", ""))
        exp = {"case": name, "about": case.get("about", ""), "verdict": expected["verdict"],
               "codes": sorted(expected["codes"]), "note": "codes = every fail and warn code the check must report"}
        (folder / "expected.json").write_text(json.dumps(exp, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        names.append(name)
    return names
