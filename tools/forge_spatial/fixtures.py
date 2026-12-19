"""Hand-built failing (and passing) fixtures for the Forge V2 spatial checks.

Each fixture mirrors geometry that exists in main's builders, with the source named beside it, so a
check that fails here is failing for a reason a reviewer can trace into the code. They are written
out as JSON in the same schema the Unity exporter must produce (docs/pilot26/SPATIAL_EXPORT_SCHEMA.md),
so the checks never know whether they are reading a fixture or a real scene.

Regenerate with:  python3 tools/forge_spatial_gate.py fixtures --write
"""

from __future__ import annotations

from typing import Any, Dict, List

FIXTURE_PROVENANCE = {
    "producer": "tools/forge_spatial/fixtures.py",
    "evidence_tier": "simulated",
    "source_revision": "cceb56792a60a4fc821a3f876df326b3d688a27c",
    "note": "Hand-built from main's builders; not measured from a Unity scene.",
}


def _box(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
         kind: str = "solid", yaw: float = 0.0, tags=()) -> Dict[str, Any]:
    return {
        "name": name, "kind": kind, "yaw": yaw, "tags": list(tags),
        "center": [round((x0 + x1) / 2, 4), round((y0 + y1) / 2, 4), round((z0 + z1) / 2, 4)],
        "size": [round(x1 - x0, 4), round(y1 - y0, 4), round(z1 - z0, 4)],
    }


def toxic_city_canal_edge() -> Dict[str, Any]:
    """Ring canal beside an inner shanty stack (issue 1: boat launch).

    Sources on main: RingCityBuilder.BuildTidalFlat (mudflat box top y=-0.30), BuildCanalRing
    (canal slabs are visual only, no collider), BuildCauseways (deck top y=0.245 across the canal),
    ShantyWedgePlanner defaults (base storey 3.2-4.4 m, upper 2.7-3.3 m, up to 5 storeys on the
    inner rows, 0.7 m overhang), CityLayoutDefinition defaults (ring radius 62 m, width 9 m),
    ToxicCityVehicleBuilder (skiff at y=0.35), VehicleAuthor (tide_skiff hover 0.5 m).
    Content/City/ToxicCityLayout.asset (in git) sets canalRingRadius 74, canalWidth 9; the inner
    (canal-side) row gets the 5-storey maximum. The canal is straightened along Z near x=74 for
    readability: the layout is written at the planner-default radius 62 and shifted by RING_SHIFT.
    """
    colliders: List[Dict[str, Any]] = [
        _box("TidalFlat/Mudflat", 0, 140, -0.80, -0.30, -60, 60),
        # Proposed canal water surface on a Water layer; main has no water collider on the ring.
        _box("water/CanalRing_Water", 57.5, 66.5, -0.31, -0.25, -60, 60, kind="water"),
        _box("Causeways/Causeway_0", 55.75, 68.25, -0.005, 0.245, -14.25, -9.75),
        # Boarding jetty beside VehicleBay_tide_skiff (the bay's own walkable plate).
        _box("Quay/SkiffJetty", 58.4, 60.9, -0.05, 0.25, -7.0, -3.0, kind="walkable"),
    ]
    # Inner-row stack A (5 storeys, upper storeys cantilever 0.7 m toward the canal).
    heights = [3.6, 3.0, 3.0, 3.1, 3.2]
    y = 0.0
    for i, h in enumerate(heights):
        lean = 0.7 if i > 0 else 0.0
        colliders.append(_box("ShantyWedges/Wedge_0/Colliders/PlotA_S%d" % i, 68.3 - lean, 77.8 - lean, y, y + h, 0.0, 6.0))
        y += h
    # Neighbour stack B, three storeys, with a 1.1 m alley between.
    y = 0.0
    for i, h in enumerate([4.1, 2.9, 3.2]):
        colliders.append(_box("ShantyWedges/Wedge_0/Colliders/PlotB_S%d" % i, 68.3, 76.0, y, y + h, 7.1, 12.6))
        y += h
    doc = {
        "schema": "ziptide.spatial_export.v1",
        "scene": "W001_ToxicCity (fixture: canal edge)",
        "provenance": dict(FIXTURE_PROVENANCE),
        "street_level": 0.0,
        "colliders": colliders,
        "vehicles": [{
            "vehicle_id": "tide_skiff", "archetype": "Skiff", "hover_height": 0.5,
            "position": [62.0, 0.20, -5.0], "yaw": 0.0, "water_only": True,
            "mount_point": [61.2, 0.95, -5.0], "seat_local": [0.0, 0.55, -0.2],
            "controls": {"ControlBar": [62.0, 1.07, -4.7]},
            "standing_points": [[60.6, 0.25, -5.0]],
            "recovery_points": [],
            # Rider drifts to the outer bank (a plausible steering error), and the authored loop
            # that runs along the canal and through the causeway.
            "drift_waypoints": [[62.0, 0.2, 0.0], [70.0, 0.2, 3.0], [76.0, 0.2, 3.0]],
            "route": [[62.0, 0.2, 40.0], [62.0, 0.2, -40.0]],
        }],
    }
    return _shift_x(doc, RING_SHIFT)


RING_SHIFT = 74.0 - 62.0  # ToxicCityLayout.asset canalRingRadius minus the planner default


def _shift_x(doc: Dict[str, Any], dx: float) -> Dict[str, Any]:
    def sh(p):
        return [round(p[0] + dx, 4)] + list(p[1:])
    for c in doc.get("colliders", []):
        c["center"] = sh(c["center"])
    for v in doc.get("vehicles", []):
        for k in ("position", "mount_point"):
            v[k] = sh(v[k])
        for k in ("standing_points", "recovery_points", "drift_waypoints", "route"):
            v[k] = [sh(p) for p in v.get(k, [])]
        v["controls"] = {n: sh(p) for n, p in v.get("controls", {}).items()}
    return doc


def toxic_city_zipline() -> Dict[str, Any]:
    """A zipline whose cable sags through a shanty roof edge, and a clean control line (issue 2)."""
    return {
        "schema": "ziptide.spatial_export.v1",
        "scene": "W001_ToxicCity (fixture: ziplines)",
        "provenance": dict(FIXTURE_PROVENANCE),
        "street_level": 0.0,
        "colliders": [
            _box("Roof_Launch", -2, 2, 0, 9.0, -2, 2, kind="walkable"),
            _box("Roof_Landing", 36, 42, 0, 5.0, -3, 3, kind="walkable"),
            _box("Shack_Midspan", 16, 22, 0, 7.4, -2.5, 0.6),
            _box("Tank_Overhang", 27.0, 28.4, 5.6, 6.6, -0.4, 0.9),
            _box("Roof_CtrlLaunch", -2, 2, 0, 8.8, 20, 24, kind="walkable"),
            _box("Roof_CtrlLanding", 36, 42, 0, 5.0, 19, 25, kind="walkable"),
        ],
        "ziplines": [
            {"id": "zip_bad", "cable": [[0, 11.2, 0], [19, 8.6, 0], [39, 6.9, 0]],
             "launch_floor": "Roof_Launch", "landing_floor": "Roof_Landing",
             "release_distance": 2.0, "fallback_route": None},
            {"id": "zip_ok", "cable": [[0, 11.2, 22], [19, 9.9, 22], [39, 7.4, 22]],
             "launch_floor": "Roof_CtrlLaunch", "landing_floor": "Roof_CtrlLanding",
             "release_distance": 2.0, "fallback_route": "stairs_ctrl"},
        ],
        "climbs": [
            {"id": "wall_bad", "crest": [0.0, 4.0, 10.0], "outward": [0, 0, 1],
             "top_floor_depth": 0.45, "lip_height": 0.0, "handhold_above_crest": 0.0,
             "guard_rail": False},
            {"id": "wall_ok", "crest": [10.0, 4.0, 10.0], "outward": [0, 0, 1],
             "top_floor_depth": 1.4, "lip_height": 0.05, "handhold_above_crest": 0.9,
             "guard_rail": True},
        ],
    }


def ship_interior() -> Dict[str, Any]:
    """A cockpit deck with a ramp that dips into the floor, a pinch corridor, low headroom (7, 8, 9)."""
    return {
        "schema": "ziptide.spatial_export.v1",
        "scene": "Ship_MK2 interior (fixture)",
        "provenance": dict(FIXTURE_PROVENANCE),
        "interiors": [{
            "id": "mk2_upper_cockpit",
            "design_dimensions": {"length": 6.0, "width": 3.2, "height": 2.4},
            "imported_dimensions": {"length": 4.1, "width": 2.2, "height": 1.7},
            "floors": [
                {"name": "LowerDeck", "x0": 0, "x1": 6, "z0": 0, "z1": 3.2, "y": 0.0},
                {"name": "UpperCockpit", "x0": 0, "x1": 2.6, "z0": 0.5, "z1": 2.7, "y": 1.6},
            ],
            "ceilings": [
                {"name": "LowerCeiling", "x0": 0, "x1": 6, "z0": 0, "z1": 3.2, "y": 2.3},
                {"name": "UpperCanopy", "x0": 0, "x1": 2.6, "z0": 0.5, "z1": 2.7, "y": 2.9},
            ],
            "furnishings": [
                {"name": "PilotSeat", "x0": 0.6, "x1": 1.4, "z0": 1.1, "z1": 2.1, "h": 1.1, "floor": "UpperCockpit"},
                {"name": "Console", "x0": 0.0, "x1": 0.6, "z0": 0.5, "z1": 2.7, "h": 1.0, "floor": "UpperCockpit"},
                {"name": "CargoRack", "x0": 3.2, "x1": 4.4, "z0": 0.0, "z1": 2.55, "h": 1.8, "floor": "LowerDeck"},
            ],
            "ramps": [
                {"name": "CockpitRamp", "from_floor": "LowerDeck", "to_floor": "UpperCockpit",
                 "bottom": [3.4, -0.12, 2.9], "top": [2.6, 1.6, 2.9], "width": 0.9},
            ],
            "doors": [{"name": "CockpitHatch", "width": 0.62, "height": 1.55}],
            "stations": [
                {"name": "Airlock", "floor": "LowerDeck", "at": [5.6, 0.0, 1.6]},
                {"name": "Helm", "floor": "UpperCockpit", "at": [1.0, 1.6, 1.6]},
            ],
            "controls": [
                {"name": "FlightStick", "at": [1.0, 2.25, 2.25], "seated_shoulder": [1.0, 2.55, 1.5]},
                {"name": "Throttle", "at": [1.65, 2.0, 1.4], "seated_shoulder": [1.0, 2.55, 1.5]},
            ],
            "collision_vs_visual": [
                {"name": "HullShell", "visual": [0, 6, 0, 3.2, 0, 2.4], "collision": [0, 6, 0, 3.2, 0, 2.4]},
                {"name": "InteriorTrim", "visual": [0.2, 5.8, 0.2, 3.0, 0.0, 2.2],
                 "collision": [-0.3, 6.3, -0.3, 3.5, -0.2, 2.6]},
            ],
            "self_overlaps": [["UpperCockpit", "LowerCeiling"]],
        }],
    }


def interactions() -> Dict[str, Any]:
    """Before/after snapshots for interaction persistence (issues 5, 6, 11, 12)."""
    return {
        "schema": "ziptide.spatial_export.v1",
        "scene": "Ship_MK2 cockpit + arena (fixture)",
        "provenance": dict(FIXTURE_PROVENANCE),
        "player": {"standing_eye": 1.55, "reach": 0.75},
        "snapshots": [
            {"label": "before_select", "interactables": [
                {"id": "FlightStick", "active": True, "enabled": True, "position": [1.0, 2.25, 2.25],
                 "parent": "Cockpit", "parent_bounds": [0.0, 2.6, 1.6, 3.0, 0.5, 2.7], "interaction_manager": True},
                {"id": "Throttle", "active": True, "enabled": True, "position": [1.65, 2.0, 1.4],
                 "parent": "Cockpit", "parent_bounds": [0.0, 2.6, 1.6, 3.0, 0.5, 2.7], "interaction_manager": True},
            ]},
            {"label": "after_select", "interactables": [
                {"id": "FlightStick", "active": False, "enabled": True, "position": [1.0, 2.25, 2.25],
                 "parent": "Cockpit", "parent_bounds": [0.0, 2.6, 1.6, 3.0, 0.5, 2.7], "interaction_manager": True},
                {"id": "Throttle", "active": True, "enabled": True, "position": [1.65, 2.0, 1.4],
                 "parent": "Cockpit", "parent_bounds": [0.0, 2.6, 1.6, 3.0, 0.5, 2.7], "interaction_manager": False},
            ]},
            {"label": "after_travel", "interactables": [
                {"id": "Throttle", "active": True, "enabled": True, "position": [9.0, 0.3, 1.4],
                 "parent": "Cockpit", "parent_bounds": [0.0, 2.6, 1.6, 3.0, 0.5, 2.7], "interaction_manager": True},
            ]},
        ],
        "ui_panels": [
            {"id": "WorldButton_Launch", "position": [0.0, 1.4, 2.0], "face_normal": [0, 0, -1],
             "approach_from": [0.0, 1.55, 0.0], "text": True, "occluders": []},
            {"id": "WorldButton_Back", "position": [2.0, 1.4, 2.0], "face_normal": [0, 0, 1],
             "approach_from": [2.0, 1.55, 0.0], "text": True, "occluders": []},
            {"id": "Sign_Behind_Crate", "position": [4.0, 1.4, 2.0], "face_normal": [0, 0, -1],
             "approach_from": [4.0, 1.55, 0.0], "text": True, "occluders": [
                 {"name": "Crate", "center": [4.0, 1.4, 1.0], "size": [1.0, 1.0, 0.6], "yaw": 0}]},
        ],
        "grips": [
            {"id": "sword_blade", "expected_euler": [0, 0, 0], "actual_euler": [0, 180, 90],
             "tolerance_deg": 12, "attach_offset": [0.0, 0.0, 0.02]},
            {"id": "arc_caster", "expected_euler": [0, 0, 0], "actual_euler": [3, -4, 0],
             "tolerance_deg": 12, "attach_offset": [0.0, 0.0, 0.01]},
        ],
        "wrist_hud": [
            {"id": "WristHUD", "activation": "palm_up_dot", "threshold": 0.92, "hysteresis": 0.0,
             "dwell_s": 0.0, "samples": [0.95, 0.91, 0.93, 0.90, 0.94, 0.89, 0.93]},
        ],
    }


ALL = {
    "toxic_city_canal_edge": toxic_city_canal_edge,
    "toxic_city_zipline": toxic_city_zipline,
    "ship_interior": ship_interior,
    "interactions": interactions,
}
