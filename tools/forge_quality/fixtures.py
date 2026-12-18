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


EXPECTED: Dict[str, List[str]] = {
    "human_scale_failing": [
        "HS_OPENING_NARROW", "HS_OPENING_LOW", "HS_BODY_BLOCKED", "HS_CORRIDOR_NARROW", "HS_HEADROOM_LOW",
        "HS_HEAD_STRIKE", "HS_EQUIPMENT_INTERFERENCE", "HS_STAIR_NARROW", "HS_RAMP_STEEP",
        "HS_RAMP_ABRUPT_TRANSITION", "HS_RAMP_NO_LANDING", "HS_CONTROL_UNREACHABLE", "HS_CONTROL_OCCLUDED",
        "HS_TURNING_TIGHT", "HS_TURNING_BLOCKED", "HS_DOOR_SWEEP_CLIP", "HS_DOOR_SWEEP_PLAYER", "HS_CLIMB_GAP",
        "HS_CLIMB_CREST_BLOCKED", "HS_CLIMB_CREST_LOW", "HS_CLIMB_TOPOUT_SHALLOW",
    ],
    "human_scale_passing": [],
}

ALL = {
    "human_scale_failing": human_scale_failing,
    "human_scale_passing": human_scale_passing,
}
