"""Deliberately broken and deliberately clean fixtures for every Pilot 27 validator.

Each ``*_failing`` fixture is built so that each defect the validator is meant to catch appears at
least once; ``EXPECTED`` names the signatures it must raise. Each ``*_passing`` fixture is the same
place with the defects fixed and must raise no blocking finding. tools/tests runs both, so a
validator that stops detecting its defect fails CI.

All fixtures declare ``input_kind: fixture``: they are synthetic and can never be reported as an
exported scene.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _prov(name: str) -> Dict[str, Any]:
    return {"input_kind": "fixture", "fixture": name, "note": "synthetic geometry, not exported from Unity"}


def _box(name, center, size, kind="solid", yaw=0.0):
    return {"name": name, "center": list(center), "size": list(size), "kind": kind, "yaw": yaw}


# --------------------------------------------------------------------------------------- human scale


def _deck(corridor_half: float, beam: bool, stair_half: float, stair_soffit: bool, crest_ceiling: bool,
          locker: bool) -> List[Dict[str, Any]]:
    c = [_box("Deck_Floor", (4, -0.1, 6), (24, 0.2, 24), "walkable")]
    wall_x = corridor_half + 0.15
    c += [_box("Corridor_WallL", (-wall_x, 1.5, 5.25), (0.3, 3.0, 10.5)),
          _box("Corridor_WallR", (wall_x, 1.5, 5.25), (0.3, 3.0, 10.5)),
          _box("Corridor_Ceiling", (0, 3.1, 5.25), (2 * wall_x + 0.3, 0.2, 10.5))]
    if beam:
        c.append(_box("Corridor_PipeBeam", (0, 2.05, 6.0), (2 * wall_x, 0.2, 0.3)))
        # Conduit boxes at shoulder height: fine for an unequipped body, too tight with a suit.
        c += [_box("Corridor_ConduitL", (-corridor_half + 0.15, 1.6, 3.3), (0.3, 0.4, 0.6)),
              _box("Corridor_ConduitR", (corridor_half - 0.15, 1.6, 3.3), (0.3, 0.4, 0.6))]
    sx = stair_half + 0.15
    c += [_box("Stair_WallL", (3 - sx, 2.5, 2.0), (0.3, 5.0, 5.0)),
          _box("Stair_WallR", (3 + sx, 2.5, 2.0), (0.3, 5.0, 5.0))]
    if stair_soffit:
        c.append(_box("Stair_UpperDeckSoffit", (3, 4.1, 3.6), (2.0, 0.4, 1.0)))
    if crest_ceiling:
        c.append(_box("Crest_Overhang", (10, 4.0, 1.0), (2.0, 0.4, 2.0)))
    c.append(_box("Console_Hood", (0, 1.3, 11.9), (1.0, 0.3, 0.2)))
    if locker:
        c.append(_box("Locker_A", (-0.5, 1.0, 9.7), (0.3, 2.0, 0.3)))
    return c


def human_scale_failing() -> Dict[str, Any]:
    return {
        "schema": "ziptide.quality_export.v1",
        "provenance": _prov("human_scale_failing"),
        "colliders": _deck(0.7, True, 0.425, True, True, True),
        "human_scale": {
            "doors": [{"id": "MK2_CrewDoor", "center": [0, 0, 10.5], "yaw": 0, "clear_width": 0.9, "clear_height": 2.0}],
            "boarding_gates": [{"id": "Skiff_BoardingGate", "classification": "small_vehicle_gate",
                                "center": [6, 0, 8], "yaw": 0, "clear_width": 0.8, "clear_height": 1.9}],
            "corridors": [{"id": "MK2_SpineCorridor", "path": [[0, 0, 0.5], [0, 0, 9.8]]}],
            "stairs": [{"id": "MK2_DeckStair", "bottom": [3, 0, 0], "top": [3, 2.5, 4]}],
            "ramps": [{"id": "CargoRamp", "path": [[6, 0, 0], [6, 0, 0.5], [6, 1.0, 4.0], [6, 1.0, 4.3]]}],
            "controls": [{"id": "Helm_Throttle", "position": [0, 1.0, 12.4], "hands": "either",
                          "operator_points": [{"id": "helm_stand", "position": [0, 0, 11.3]}]}],
            "turning_spaces": [{"id": "CrewDoor_Approach", "position": [0, 0, 9.8]}],
            "moving_doors": [{"id": "MK2_CrewDoor_Leaf", "kind": "swing", "hinge": [-0.45, 0, 10.5],
                              "leaf_width": 0.9, "height": 2.0, "yaw_closed": 0, "open_angle": 100,
                              "frame_colliders": ["Corridor_WallL", "Corridor_WallR"],
                              "standing_zones": [_box("CrewDoor_UseSpot", (0, 1, 9.9), (0.8, 2, 0.6), "trigger")]}],
            "climb_crests": [{"id": "Shanty_Climb_03", "holds": [[10, 0.5, 0], [10, 1.2, 0], [10, 2.3, 0]],
                              "top_edge": [10, 3.0, 0.1], "approach": [0, 0, 1], "top_depth": 0.4}],
        },
    }


def human_scale_passing() -> Dict[str, Any]:
    doc = {
        "schema": "ziptide.quality_export.v1",
        "provenance": _prov("human_scale_passing"),
        "colliders": _deck(1.3, False, 0.6, False, False, False),
        "human_scale": {
            "doors": [{"id": "MK2_CrewDoor", "center": [0, 0, 10.5], "yaw": 0, "clear_width": 1.3, "clear_height": 2.3}],
            "boarding_gates": [{"id": "Skiff_BoardingGate", "classification": "small_vehicle_gate",
                                "center": [6, 0, 8], "yaw": 0, "clear_width": 1.0, "clear_height": 2.2}],
            "corridors": [{"id": "MK2_SpineCorridor", "path": [[0, 0, 0.5], [0, 0, 9.8]]}],
            "stairs": [{"id": "MK2_DeckStair", "bottom": [3, 0, 0], "top": [3, 2.5, 4]}],
            "ramps": [{"id": "CargoRamp", "path": [[6, 0, -1.5], [6, 0, 0], [6, 0.05, 0.5], [6, 0.9, 8.0],
                                                    [6, 0.95, 8.5], [6, 0.95, 10.0]]}],
            "controls": [{"id": "Helm_Throttle", "position": [0, 1.1, 11.75], "hands": "either",
                          "operator_points": [{"id": "helm_stand", "position": [0, 0, 11.3]}]}],
            "turning_spaces": [{"id": "CrewDoor_Approach", "position": [0, 0, 9.8]}],
            "moving_doors": [{"id": "MK2_CrewDoor_Leaf", "kind": "swing", "hinge": [-0.65, 0, 10.5],
                              "leaf_width": 1.3, "height": 2.3, "yaw_closed": 0, "open_angle": -100,
                              "frame_colliders": ["Corridor_WallL", "Corridor_WallR"],
                              "standing_zones": [_box("CrewDoor_UseSpot", (0, 1, 9.9), (0.8, 2, 0.6), "trigger")]}],
            "climb_crests": [{"id": "Shanty_Climb_03", "holds": [[10, 0.5, 0], [10, 1.0, 0], [10, 1.5, 0],
                                                                  [10, 2.0, 0], [10, 2.5, 0]],
                              "top_edge": [10, 3.0, 0.1], "approach": [0, 0, 1], "top_depth": 1.0}],
        },
    }
    # The hood still sits between eye and throttle in the failing fixture; here it is gone.
    doc["colliders"] = [c for c in doc["colliders"] if c["name"] != "Console_Hood"]
    return doc


# --------------------------------------------------------------------------------------------- skiff


def _canal() -> List[Dict[str, Any]]:
    """A straight canal with a road bridge, a side junction, a boom gate and a bollard on the east bank."""
    return [_box("Canal_Water", (0, -0.5, 20), (6, 1, 40), "water"),
            _box("SideCanal_Water", (8, -0.5, 28), (10, 1, 6), "water"),
            _box("Bank_West", (-5, 0.25, 20), (4, 2.5, 40), "walkable"),
            _box("Bank_East_South", (5, 0.25, 12.5), (4, 2.5, 25), "walkable"),
            _box("Bank_East_North", (5, 0.25, 35.5), (4, 2.5, 9), "walkable"),
            _box("SideBank_South", (8, 0.25, 23), (10, 2.5, 4), "walkable"),
            _box("SideBank_North", (8, 0.25, 33), (10, 2.5, 4), "walkable"),
            _box("Bridge_Deck", (0, 3.2, 12), (10, 0.4, 3), "walkable"),
            _box("Boom_Gate", (0, 0.5, 36), (6, 1.0, 0.2)),
            _box("Bollard_E", (3.25, 1.8, 6), (0.3, 0.6, 0.3))]


_DOCKS = [{"id": "Dock_A", "position": [-1.5, 0, 3], "marker": [-4, 1.5, 3]}]

# name, broken controller switches, start, yaw, script, frame times, dt group
_SKIFF_RUNS = [
    ("bridge_pass", {"height": "legacy_ray"}, (0, 0, 2), 0, [{"until": 5, "throttle": 1}], (1 / 36,), None),
    ("start_under_bridge", {"height": "legacy_ray"}, (0, 0, 12), 0, [{"until": 1.5, "throttle": 0.3}], (1 / 36,), None),
    ("bridge_with_safety_snap", {"height": "legacy_ray", "safety_snap": True}, (0, 0, 2), 0,
     [{"until": 5, "throttle": 1}], (1 / 36,), None),
    ("junction_turn", {"collision": "none"}, (0, 0, 18), 0,
     [{"until": 1.6, "toward": (0, 30), "throttle": 1}, {"until": 3.8, "toward": (10, 28), "throttle": 1},
      {"until": 4.9, "throttle": 0}], (1 / 36,), None),
    ("shore_ram", {"height": "legacy_ray", "collision": "none"}, (0, 0, 4), 0,
     [{"until": 3, "toward": (-6, 10), "throttle": 1}], (1 / 36,), None),
    ("reverse_off_bank", {"reverse_sign_bug": True}, (0, 0, 20), 0, [{"until": 2.5, "throttle": -1}], (1 / 36,), None),
    ("controller_loss", {"hold_input_on_loss": True}, (0, 0, 2), 0,
     [{"until": 1.5, "throttle": 1}, {"until": 4, "throttle": 1, "controller": False}], (1 / 36,), None),
    ("dismount_by_bollard", {"exit_policy": "legacy"}, (1.4, 0, 6), 0,
     [{"until": 0.5, "throttle": 0}, {"until": 1, "throttle": 0, "event": "dismount"}], (1 / 36,), None),
    ("mount", {"mount_lag_ticks": 6}, (0, 0, 20), 0, [{"until": 0.5, "throttle": 0}], (1 / 36,), None),
    ("dock_recovery", {"recover_to": "marker"}, (0, 0, 20), 0,
     [{"until": 0.5, "throttle": 0}, {"until": 1, "event": "recover"}], (1 / 36,), None),
    ("boom_frame_spike", {"collision": "discrete"}, (0, 0, 28), 0, [{"until": 3, "throttle": 1}],
     (1 / 36, 1 / 36, 1 / 36, 0.5), None),
    ("open_water_steady", {"accel_per_second": False}, (0, 0, 14), 0, [{"until": 3, "throttle": 0.6}], (1 / 72,), "open_water"),
    ("open_water_spiky", {"accel_per_second": False}, (0, 0, 14), 0, [{"until": 3, "throttle": 0.6}],
     (1 / 72, 1 / 72, 1 / 72, 1 / 72, 0.1), "open_water"),
]


def _skiff(name: str, broken: bool) -> Dict[str, Any]:
    from . import skiff
    import forge_spatial.vehicle as p26
    from .common import box_from_json
    colliders = _canal()
    course = skiff.Course("canal", [box_from_json(c) for c in colliders], p26.VehicleSpec("tide_skiff"), _DOCKS)
    runs = []
    for rname, switches, start, yaw, script, dts, group in _SKIFF_RUNS:
        ctl = skiff.Controller(**switches) if broken else skiff.Controller()
        ticks = skiff.simulate(course, ctl, start, yaw, script, dts)
        run = {"name": rname, "controller_model": switches if broken else "reference water authority", "ticks": ticks}
        if group:
            run["dt_group"] = group
        runs.append(run)
    return {"schema": "ziptide.quality_export.v1", "provenance": _prov(name),
            "skiff_runs": {"vehicle": {"vehicle_id": "tide_skiff", "hover_height": 0.5}, "colliders": colliders,
                           "docks": _DOCKS, "runs": runs}}


def skiff_failing() -> Dict[str, Any]:
    return _skiff("skiff_failing", True)


def skiff_passing() -> Dict[str, Any]:
    return _skiff("skiff_passing", False)


# ---------------------------------------------------------------------------------------------- ship

_SHIP_DT = 1 / 72


def _ship_def(broken: bool) -> Dict[str, Any]:
    interior = [_box("Deck", (0, -0.1, 0), (4, 0.2, 10), "walkable"),
                _box("Wall_Port", (-1.9, 1.5, 0), (0.2, 3, 10)), _box("Wall_Starboard", (1.9, 1.5, 0), (0.2, 3, 10)),
                _box("Ceiling", (0, 3.0, 0), (4, 0.2, 10)), _box("Bow_Bulkhead", (0, 1.5, 4.9), (4, 3, 0.2)),
                _box("Helm_Console", (0, 0.5, 3.6), (1.2, 1.0, 0.4)),
                _box("Nav_Duct", (1.2, 1.45, 1.2) if broken else (1.2, 2.7, 1.2), (0.8, 0.3, 0.8))]
    return {
        "id": "MK2_fixture",
        "hull": _box("Hull", (0, 1.5, 0), (4, 3, 10)),
        "interior_colliders": interior,
        "seats": [{"id": "pilot", "local": [0, 0, 2.9], "eye_local": [0, 1.22, 2.9]},
                  {"id": "navigator", "local": [1.2, 0, 1.2], "eye_local": [1.2, 1.22, 1.2]}],
        "controls": [{"id": "Helm_Throttle", "local": [0.3, 1.0, 3.3]}, {"id": "Helm_Yoke", "local": [-0.3, 1.0, 3.3]}],
        "equipment": [_box("Crate_A", (1.6, 0.4, -3) if broken else (0.4, 0.4, -3), (1, 0.8, 1))],
        "landed_pose": {"ship_pos": [0, 1.6 if broken else 0.927, 0], "ship_yaw": 0},
        "ramps": [{"id": "Stern_Ramp", "hinge": [0, 0, -5], "length": 3, "width": 2, "closed_angle": 90,
                   "open_angle": -18, "direction": -1,
                   "frame_colliders": ["Ceiling", "Deck"]}],
        "dock_approaches": [{"id": "Shipyard_Pad", "poses": [{"ship_pos": [0, 12, -20], "ship_yaw": 0},
                                                             {"ship_pos": [0, 6, 0], "ship_yaw": 0},
                                                             {"ship_pos": [0, 0.927, 0], "ship_yaw": 0}],
                             "allowed_contacts": ["Ground"]}],
        "cranes": [{"id": "Cargo_Crane", "load_size": [1, 1, 1],
                    "ship_pose": {"ship_pos": [0, 0.927, 0], "ship_yaw": 0},
                    "load_path": ([[6, 6, -3], [0, 6, -3], [0, 2, -3]] if broken else [[6, 6, -9], [0, 6, -9], [0, 1.5, -9]]),
                    "allowed_contacts": ["Ground"]}],
    }


def _ship_world(broken: bool) -> List[Dict[str, Any]]:
    leg = 2.2 if broken else 3.2
    w = [_box("Ground", (0, -0.5, 0), (60, 1, 60), "walkable"),
         _box("Gantry_Leg_L", (-leg, 4, 0), (0.6, 8, 0.6)), _box("Gantry_Leg_R", (leg, 4, 0), (0.6, 8, 0.6))]
    if broken:
        w.append(_box("Bollard_Aft", (0.8, 0.5, -7.2), (0.4, 1.0, 0.4)))
    return w


def _ship_tick(t, mode, pos, yaw=0.0, **extra) -> Dict[str, Any]:
    d = {"t": round(t, 4), "dt": round(_SHIP_DT, 5), "mode": mode, "ship_pos": [round(c, 4) for c in pos], "ship_yaw": yaw}
    d.update(extra)
    return d


def _ship_runs(ship: Dict[str, Any], broken: bool) -> List[Dict[str, Any]]:
    from .ship import to_world
    ctl = {c["id"]: c["local"] for c in ship["controls"]}
    seats = {s["id"]: s for s in ship["seats"]}

    def rnd(p):
        return [round(c, 4) for c in p]

    # A: landed -> flying, hands on the helm the whole time
    a = []
    landed = ship["landed_pose"]["ship_pos"]
    frozen = None
    prev_pose = None
    for n in range(int(4.0 / _SHIP_DT)):
        t = n * _SHIP_DT
        if t < 1.0:
            mode, pos = "landed", tuple(landed)
        else:
            ft = t - 1.0
            lift = 0.8 if broken else 0.0
            pos = (0.0, landed[1] + lift + 1.5 * ft, 5.0 * ft * ft)
            mode = "flying"
        pose = {"ship_pos": pos, "ship_yaw": 0.0}
        tk = _ship_tick(t, mode, pos)
        world_ctl = {cid: rnd(to_world(pose, loc)) for cid, loc in ctl.items()}
        if broken and mode == "flying":
            if frozen is None:
                frozen = dict(world_ctl)
            world_ctl["Helm_Throttle"] = frozen["Helm_Throttle"]  # control left in world space
        tk["controls"] = world_ctl
        held = not (broken and mode == "flying")
        tk["helm"] = {"control": "Helm_Throttle", "grip": True, "held": held}
        eye_pose = prev_pose if (broken and prev_pose) else pose
        tk["rider"] = {"seat": "pilot", "eye": rnd(to_world(eye_pose, seats["pilot"]["eye_local"]))}
        prev_pose = pose
        a.append(tk)

    # B: steady flight, release at 1 s, regrab at 2 s
    b = []
    for n in range(int(3.0 / _SHIP_DT)):
        t = n * _SHIP_DT
        pos = (0.0, 20.0, 8.0 * t)
        pose = {"ship_pos": pos, "ship_yaw": 0.0}
        ev = []
        if abs(t - 1.0) < _SHIP_DT / 2:
            ev.append("release")
        if abs(t - 2.0) < _SHIP_DT / 2:
            ev.append("regrab_attempt")
        grip = t < 1.0 or t >= 2.0
        if broken:
            held = t < 1.5  # release taken half a second late, then the regrab never takes
        else:
            held = grip
        tk = _ship_tick(t, "flying", pos, events=ev, helm={"control": "Helm_Yoke", "grip": grip, "held": held},
                        controls={cid: rnd(to_world(pose, loc)) for cid, loc in ctl.items()},
                        rider={"seat": "pilot", "eye": rnd(to_world(pose, seats["pilot"]["eye_local"]))})
        b.append(tk)

    # C: a passenger standing aft while the ship flies; the rider moves to the navigator seat at 1 s
    c = []
    p_local = (1.5, 0.0, -1.0) if broken else (0.8, 0.0, -1.0)
    p_world0 = None
    for n in range(int(2.0 / _SHIP_DT)):
        t = n * _SHIP_DT
        pos = (0.0, 20.0, 8.0 * t)
        pose = {"ship_pos": pos, "ship_yaw": 0.0}
        seat = "pilot" if t < 1.0 else "navigator"
        ev = ["seat_change"] if abs(t - 1.0) < _SHIP_DT / 2 else []
        eye_seat = "pilot" if (broken and t < 1.6) else seat
        pw = to_world(pose, p_local)
        if broken:
            p_world0 = p_world0 or pw
            pw = p_world0  # passenger not carried by the ship
        tk = _ship_tick(t, "flying", pos, events=ev,
                        rider={"seat": seat, "eye": rnd(to_world(pose, seats[eye_seat]["eye_local"]))},
                        passengers=[{"id": "Crew_Mara", "profile": "tall_adult_equipped", "pos": rnd(pw)}],
                        controls={cid: rnd(to_world(pose, loc)) for cid, loc in ctl.items()})
        c.append(tk)
    return [{"name": "landed_to_flying", "ticks": a}, {"name": "helm_release_regrab", "ticks": b},
            {"name": "crew_in_flight", "ticks": c}]


def _ship(name: str, broken: bool) -> Dict[str, Any]:
    ship = _ship_def(broken)
    return {"schema": "ziptide.quality_export.v1", "provenance": _prov(name),
            "ship_runs": {"ship": ship, "world_colliders": _ship_world(broken), "runs": _ship_runs(ship, broken)}}


def ship_failing() -> Dict[str, Any]:
    return _ship("ship_failing", True)


def ship_passing() -> Dict[str, Any]:
    return _ship("ship_passing", False)


EXPECTED: Dict[str, List[str]] = {
    "skiff_failing": [
        "SK_OVERHEAD_CAPTURE", "SK_WATERLINE_LOST", "SK_VERTICAL_JUMP", "SK_TUNNELLED", "SK_STATE_DESYNC",
        "SK_AUTHORITY_VIOLATION", "SK_HULL_PENETRATION", "SK_LEFT_WATER", "SK_REVERSE_WRONG_WAY",
        "SK_CONTROLLER_LOSS_RUNAWAY", "SK_INVALID_EXIT", "SK_RIDER_DETACHED", "SK_DOCK_RECOVERY_FAILED",
        "SK_DT_SENSITIVE"],
    "skiff_passing": [],
    "ship_failing": [
        "SH_SEAT_BLOCKED", "SH_EQUIPMENT_CLIP", "SH_RAMP_SWEEP_CLIP", "SH_RAMP_FOOT_UNSUPPORTED", "SH_DOCK_CLEARANCE",
        "SH_CRANE_SWEEP_CLIP", "SH_MODE_DISCONTINUITY", "SH_CONTROL_DRIFT", "SH_HELM_DROPPED", "SH_RIDER_NOT_FOLLOWING",
        "SH_RELEASE_IGNORED", "SH_REGRAB_FAILED", "SH_SEAT_TRANSITION_STALL", "SH_PASSENGER_CLIP",
        "SH_PASSENGER_LEFT_BEHIND"],
    "ship_passing": [],
    "human_scale_failing": [
        "HS_OPENING_NARROW", "HS_OPENING_LOW", "HS_BODY_BLOCKED", "HS_CORRIDOR_NARROW", "HS_HEADROOM_LOW",
        "HS_HEAD_STRIKE", "HS_EQUIPMENT_INTERFERENCE", "HS_STAIR_NARROW", "HS_RAMP_STEEP",
        "HS_RAMP_ABRUPT_TRANSITION", "HS_RAMP_NO_LANDING", "HS_CONTROL_UNREACHABLE", "HS_CONTROL_OCCLUDED",
        "HS_TURNING_TIGHT", "HS_TURNING_BLOCKED", "HS_DOOR_SWEEP_CLIP", "HS_DOOR_SWEEP_PLAYER", "HS_CLIMB_GAP",
        "HS_CLIMB_CREST_BLOCKED", "HS_CLIMB_CREST_LOW", "HS_CLIMB_TOPOUT_SHALLOW",
    ],
    "human_scale_passing": [],
}

from . import fixtures_interface as _fi  # noqa: E402
from . import fixtures_journey as _fj  # noqa: E402
from . import fixtures_performance as _fp  # noqa: E402

EXPECTED.update(_fj.EXPECTED)
EXPECTED.update(_fi.EXPECTED)
EXPECTED.update(_fp.EXPECTED)

ALL = {
    "human_scale_failing": human_scale_failing,
    "human_scale_passing": human_scale_passing,
    "skiff_failing": skiff_failing,
    "skiff_passing": skiff_passing,
    "ship_failing": ship_failing,
    "ship_passing": ship_passing,
}
ALL.update(_fj.ALL)
ALL.update(_fi.ALL)
ALL.update(_fp.ALL)
