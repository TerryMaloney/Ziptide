"""Interface and arm-HUD fixtures for Pilot 27 priority 4.

interface_failing   a small dock hub built to reproduce the July 14 device complaints in
                    docs/DEVICE_STABILIZATION_FORENSIC_PLAN.md (DS-02 competing warp menus, DS-03 mirrored board,
                    DS-09 hard-to-select match tiles, DS-11 PUNCH IT that cannot be punched, DS-14 mirrored door
                    text) plus the other defect classes, and three arm-HUD configurations that each fail differently.
interface_passing   the same hub fixed, and one HUD configuration that passes every modelled trajectory.

The scene and every HUD configuration are synthetic. Nothing here is the game's real HUD: no right-arm HUD exists in
the GitHub copy (searched Ziptide/Assets for wrist, forearm and arm-menu code; only the left-wrist Pulse scanner
exists). The poses are a parametric arm, not recorded play, so they prove the checks fire and give a starting range
for tuning; they do not say how the real HUD behaves.
"""

from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Sequence, Tuple

DS = "docs/DEVICE_STABILIZATION_FORENSIC_PLAN.md"
EYES = [[0.0, 1.63, 2.0], [0.6, 1.63, 2.5]]


def _prov(name: str) -> Dict[str, Any]:
    return {"input_kind": "fixture", "fixture": name, "note": "synthetic interface layout and parametric arm poses"}


def _vol(center, size, yaw=0.0):
    return {"center": list(center), "size": list(size), "yaw": yaw}


FEEDBACK = {"hover": ["outline"], "activate": ["visual", "haptic", "audio"]}


def _elements(broken: bool) -> List[Dict[str, Any]]:
    e: List[Dict[str, Any]] = []
    # DS-14: door label read from the approach side
    e.append({"id": "door_label_W002", "kind": "text", "label": "W002 DRY CISTERN", "owner": "WorldTravelStation",
              "position": [0, 2.3, 5], "right": [-1, 0, 0] if broken else [1, 0, 0], "up": [0, 1, 0],
              "source": DS + " DS-14"})
    # DS-02/DS-03: two developer warp menus, one mirrored and impossible to close
    e.append({"id": "dev_menu", "kind": "panel", "role": "dev_warp_menu", "owner": "DevMenu", "label": "DEV MENU",
              "position": [-1.2, 1.6, 3.5], "right": [0.8, 0, 0.6], "up": [0, 1, 0], "dismiss": "gesture",
              "follows_player": True, "active_in": ["development"], "source": DS + " DS-02"})
    if broken:
        e.append({"id": "dev_warp_board", "kind": "panel", "role": "dev_warp_menu", "owner": "DevWarpBoard",
                  "label": "TEST WARP", "position": [1.2, 1.6, 3.5], "right": [0.8, 0, -0.6], "up": [0, 1, 0],
                  "lossy_scale": [-1, 1, 1], "follows_player": True, "dismiss": "none", "active_in": ["development"],
                  "source": DS + " DS-02, DS-03"})
    # single-sided warning sign facing into the wall
    e.append({"id": "caution_sign", "kind": "text", "label": "CAUTION", "double_sided": False, "owner": "Signage",
              "position": [-0.8, 2.0, 5], "right": [-1, 0, 0] if broken else [1, 0, 0], "up": [0, 1, 0]})
    # locker label mounted upside down
    e.append({"id": "locker_label", "kind": "text", "label": "LOCKER", "owner": "Signage",
              "position": [0.8, 1.5, 5], "right": [-1, 0, 0] if broken else [1, 0, 0],
              "up": [0, -1, 0] if broken else [0, 1, 0]})
    # arrow to the dock on the right
    e.append({"id": "dock_arrow", "kind": "symbol", "label": "arrow", "indicates": "the dock to the right",
              "position": [1.5, 2.0, 5], "glyph_dir": [-1, 0, 0] if broken else [1, 0, 0], "points_to": [8, 1, 5]})
    # DS-09: match tiles
    tile = 0.04 if broken else 0.25
    gap = 0.03 if broken else 0.3
    for i, tid in enumerate(("tile_duel", "tile_ffa")):
        e.append({"id": tid, "kind": "control", "label": "MATCH", "owner": "ArenaLobbyBoard",
                  "position": [-0.2 + i * gap, 1.5, 6],
                  "interaction": {"modes": ["ray"], "volume": _vol([-0.2 + i * gap, 1.5, 6], [tile, tile, tile]),
                                  "feedback": FEEDBACK}, "source": DS + " DS-09"})
    # DS-11: PUNCH IT
    e.append({"id": "punch_it", "kind": "control", "label": "PUNCH IT", "owner": "ShipCastOffRuntime",
              "position": [0.3, 1.2, 2.45],
              "interaction": {"modes": ["ray"] if broken else ["contact", "ray"],
                              "volume": _vol([0.3, 1.2, 2.45], [0.12, 0.12, 0.12]), "feedback": FEEDBACK},
              "source": DS + " DS-11"})
    # valve hidden behind a crate stack
    e.append({"id": "pump_valve", "kind": "control", "label": "VALVE", "owner": "RepairableMachine",
              "position": [0, 1.4, 7] if broken else [2.2, 1.4, 6.5],
              "interaction": {"modes": ["ray"], "volume": _vol([0, 1.4, 7] if broken else [2.2, 1.4, 6.5], [0.3, 0.3, 0.3]),
                              "feedback": FEEDBACK}})
    # contact switch mounted out of reach
    pos = [0, 3.2, 3] if broken else [0.35, 1.3, 2.5]
    e.append({"id": "lights_switch", "kind": "control", "label": "LIGHTS", "owner": "Hub",
              "position": pos, "interaction": {"modes": ["poke"], "volume": _vol(pos, [0.08, 0.08, 0.04]),
                                               "feedback": FEEDBACK}})
    # a ray button with no response at all
    e.append({"id": "call_lift", "kind": "control", "label": "CALL LIFT", "owner": "Hub", "position": [-1.5, 1.4, 4.5],
              "interaction": {"modes": ["ray"], "volume": _vol([-1.5, 1.4, 4.5], [0.2, 0.2, 0.05]),
                              "feedback": {"hover": [], "activate": []} if broken else FEEDBACK}})
    # logged controls
    e.append({"id": "launch_lever", "kind": "control", "label": "LAUNCH", "owner": "ShipLaunch",
              "position": [0.45, 1.1, 2.6],
              "interaction": {"modes": ["grab"], "volume": _vol([0.45, 1.1, 2.6], [0.06, 0.2, 0.06]), "feedback": FEEDBACK,
                              "repeatable": True, "cooldown_s": 1.0}})
    e.append({"id": "door_button", "kind": "control", "label": "OPEN", "owner": "Hub", "position": [-0.2, 1.3, 2.4],
              "interaction": {"modes": ["poke"], "volume": _vol([-0.2, 1.3, 2.4], [0.06, 0.06, 0.03]), "feedback": FEEDBACK}})
    return e


def _events(broken: bool) -> List[Dict[str, Any]]:
    ev = []
    if broken:
        ev += [{"t": 1.00, "control": "launch_lever", "kind": "select_enter"},
               {"t": 1.02, "control": "launch_lever", "kind": "activate"},
               {"t": 1.03, "control": "launch_lever", "kind": "feedback", "channel": "haptic"},
               {"t": 1.07, "control": "launch_lever", "kind": "activate"},
               {"t": 1.08, "control": "launch_lever", "kind": "feedback", "channel": "haptic"},
               {"t": 1.40, "control": "launch_lever", "kind": "select_exit"},
               {"t": 1.41, "control": "launch_lever", "kind": "disabled"},
               {"t": 4.00, "control": "launch_lever", "kind": "select_rejected"},
               {"t": 2.00, "control": "door_button", "kind": "select_enter"},
               {"t": 2.01, "control": "door_button", "kind": "activate"},
               {"t": 2.20, "control": "door_button", "kind": "select_exit"},
               {"t": 6.00, "control": "door_button", "kind": "hover_exit"}]
    else:
        ev += [{"t": 1.00, "control": "launch_lever", "kind": "select_enter"},
               {"t": 1.02, "control": "launch_lever", "kind": "activate"},
               {"t": 1.03, "control": "launch_lever", "kind": "feedback", "channel": "haptic"},
               {"t": 1.40, "control": "launch_lever", "kind": "select_exit"},
               {"t": 1.41, "control": "launch_lever", "kind": "disabled"},
               {"t": 2.41, "control": "launch_lever", "kind": "enabled"},
               {"t": 4.00, "control": "launch_lever", "kind": "select_enter"},
               {"t": 4.02, "control": "launch_lever", "kind": "activate"},
               {"t": 4.03, "control": "launch_lever", "kind": "feedback", "channel": "visual"},
               {"t": 4.30, "control": "launch_lever", "kind": "select_exit"},
               {"t": 2.00, "control": "door_button", "kind": "select_enter"},
               {"t": 2.01, "control": "door_button", "kind": "activate"},
               {"t": 2.05, "control": "door_button", "kind": "feedback", "channel": "audio"},
               {"t": 2.20, "control": "door_button", "kind": "select_exit"},
               {"t": 6.00, "control": "door_button", "kind": "hover_exit"}]
    return ev


def _geometry(broken: bool) -> List[Dict[str, Any]]:
    g = [{"name": "Floor", "center": [0, -0.05, 4], "size": [8, 0.1, 10], "kind": "walkable"}]
    if broken:
        g.append({"name": "Crate_Stack", "center": [0.2, 1.2, 6.4], "size": [1.6, 2.4, 0.6]})
    return g


# ------------------------------------------------------------------------------------------- arm poses

EYE = (0.0, 1.63, 0.0)
HZ = 30.0


def _n(v):
    m = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / m for x in v)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _tilt(d, theta_deg, spin_deg=0.0):
    """A unit vector theta degrees away from d, rotated spin degrees around it."""
    d = _n(d)
    ref = (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)
    p = _n(_cross(d, ref))
    q = _cross(d, p)
    s = math.radians(spin_deg)
    axis = tuple(math.cos(s) * a + math.sin(s) * b for a, b in zip(p, q))
    th = math.radians(theta_deg)
    return _n(tuple(math.cos(th) * a + math.sin(th) * b for a, b in zip(d, axis)))


def _pose(t, wrist, dorsal, fwd_hint, head_fwd):
    up = _n(dorsal)
    fwd = _n(_sub(fwd_hint, tuple(x * _dot(fwd_hint, up) for x in up)))
    right = _cross(up, fwd)
    r3 = lambda v: [round(x, 4) for x in v]  # noqa: E731
    return {"t": round(t, 4), "head": list(EYE), "head_fwd": r3(_n(head_fwd)), "wrist": r3(wrist),
            "wrist_right": r3(right), "wrist_up": r3(up)}


REST_W, REST_D, REST_F = (0.25, 0.85, 0.05), (1.0, 0.0, 0.0), (0.0, -1.0, 0.1)
LOOK_W, LOOK_F = (-0.05, 1.25, 0.32), (-1.0, 0.1, 0.2)
AHEAD = (0.0, -0.05, 1.0)


def _look(name: str, theta: float, tremor: float, freq: float) -> Dict[str, Any]:
    out, t = [], 0.0
    while t <= 4.0 + 1e-9:
        if t < 0.4 or t > 3.7:
            w, d, f, hf = REST_W, REST_D, REST_F, AHEAD
        else:
            k = 1.0 if 1.0 <= t <= 3.2 else ((t - 0.4) / 0.6 if t < 1.0 else 1.0 - (t - 3.2) / 0.5)
            w = _lerp(REST_W, LOOK_W, k)
            to_eye = _sub(EYE, w)
            th = theta + (tremor * math.sin(2 * math.pi * freq * t) if 1.0 <= t <= 3.2 else 0.0)
            target = _tilt(to_eye, th, 70.0)
            d = _n(_lerp(REST_D, target, k))
            f = _lerp(REST_F, LOOK_F, k)
            g = _tilt(_sub(w, EYE), 3.0 * math.sin(2 * math.pi * 0.7 * t), 20.0)
            hf = _n(_lerp(AHEAD, g, k))
        out.append(_pose(t, w, d, f, hf))
        t += 1.0 / HZ
    return {"name": name, "activity": "raising or lowering the arm around a look", "samples": out,
            "intent": [{"kind": "look", "from": 0.4, "settled": 1.0, "to": 3.2}]}


def _activity(name: str, activity: str, seconds: float, fn) -> Dict[str, Any]:
    out, t = [], 0.0
    while t <= seconds + 1e-9:
        w, d, f, hf = fn(t)
        out.append(_pose(t, w, d, f, hf))
        t += 1.0 / HZ
    return {"name": name, "activity": activity, "samples": out, "intent": []}


def _walking(t):
    w = (0.25, 0.9, 0.15 * math.sin(2 * math.pi * 0.9 * t))
    return w, (1.0, 0.0, 0.2 * math.sin(2 * math.pi * 0.9 * t)), (0.0, -1.0, 0.1), AHEAD


def _ladder(t):
    w = (0.15, 1.95 + 0.1 * math.sin(2 * math.pi * 0.8 * t), 0.35)
    d = _tilt(_sub(EYE, w), 15 + 8 * math.sin(2 * math.pi * 1.1 * t), 200.0)
    return w, d, (0.0, 1.0, 0.2), _tilt(_sub(w, EYE), 4.0, 0.0)


def _helm(t):
    w = (0.2, 1.1 + 0.02 * math.sin(2 * math.pi * 0.5 * t), 0.45)
    d = _tilt(_sub(EYE, w), 30 + 8 * math.sin(2 * math.pi * 2.2 * t), 150.0)
    return w, d, (-0.3, 0.2, 1.0), (0.0, -0.1, 1.0)


def _hammer(t):
    w = (0.3, 1.2 - 0.1 * (t - 1.0), 0.5)
    d = _tilt(_sub(EYE, w), min(170.0, 8 + 600 * abs(t - 1.0)), 90.0)
    return w, d, (0.0, 0.3, 1.0), _n(_sub((0.3, 0.9, 0.8), EYE))


def _trajectories() -> List[Dict[str, Any]]:
    return [_look("deliberate_look", 12.0, 5.0, 1.3), _look("relaxed_glance", 33.0, 6.0, 1.7),
            _activity("walking", "walking with the arm swinging", 4.0, _walking),
            _activity("ladder_climb", "climbing a ladder with the hand overhead", 3.0, _ladder),
            _activity("helm_steering", "steering the ship with eyes on the horizon", 3.0, _helm),
            _activity("hammer_swing", "swinging a hammer", 2.0, _hammer)]


AXES = {"display_axis": "+y", "text_right_axis": "-z", "text_up_axis": "+x", "display_offset": [0, 0, 0]}
TUNED = dict(AXES, id="reference_tuned", on_angle=40.0, off_angle=55.0, gaze_on_angle=20.0, gaze_off_angle=35.0,
             dwell_s=0.12, hold_s=0.25, max_distance=0.75, max_elevation_deg=10.0,
             source="synthetic reference configuration, not the game's")
NAIVE = dict(AXES, id="naive_threshold", on_angle=35.0, off_angle=35.0, dwell_s=0.0, hold_s=0.0, max_distance=0.8,
             source="synthetic: one angle threshold, no gaze, no dwell")
MIRRORED = dict(TUNED, id="mirrored_text_axis", text_right_axis="+z", source="synthetic: tuned with the text axis flipped")
STRICT = dict(TUNED, id="too_strict", on_angle=20.0, off_angle=30.0, dwell_s=1.0,
              source="synthetic: narrow angle and long dwell")


def interface_failing() -> Dict[str, Any]:
    return {"schema": "ziptide.quality_export.v1", "scene": "fixture_dock_hub", "provenance": _prov("interface_failing"),
            "interface": {"id": "dock_hub", "viewpoints": EYES, "elements": _elements(True), "geometry": _geometry(True),
                          "events": _events(True),
                          "hud": {"id": "right_arm_hud", "arm": "right", "trajectories": _trajectories(),
                                  "configs": [NAIVE, MIRRORED, STRICT]}}}


def interface_passing() -> Dict[str, Any]:
    return {"schema": "ziptide.quality_export.v1", "scene": "fixture_dock_hub", "provenance": _prov("interface_passing"),
            "interface": {"id": "dock_hub", "viewpoints": EYES, "elements": _elements(False), "geometry": _geometry(False),
                          "events": _events(False),
                          "hud": {"id": "right_arm_hud", "arm": "right", "trajectories": _trajectories(),
                                  "configs": [TUNED]}}}


EXPECTED = {
    "interface_failing": sorted([
        "UI_TEXT_MIRRORED", "UI_TEXT_HIDDEN", "UI_TEXT_UPSIDE_DOWN", "UI_SYMBOL_INVERTED", "UI_DUPLICATE_OWNER",
        "UI_NO_DISMISS", "UI_VOLUME_OVERLAP", "UI_CONTROL_UNREACHABLE", "UI_CONTROL_OCCLUDED", "UI_TARGET_TOO_SMALL",
        "UI_MODE_MISMATCH", "UI_NO_FEEDBACK", "UI_STUCK_DISABLED", "UI_MULTI_ACTIVATION",
        "HUD_NO_HYSTERESIS", "HUD_FLICKER", "HUD_FALSE_ACTIVATION", "HUD_MISSED_ACTIVATION", "HUD_SLOW_ACTIVATION",
        "HUD_DROPS_WHILE_READING", "HUD_TEXT_MIRRORED"]),
    "interface_passing": [],
}

ALL = {"interface_failing": interface_failing, "interface_passing": interface_passing}
