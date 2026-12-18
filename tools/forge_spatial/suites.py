"""Turns one spatial export document into Reports, one per section present.

A document is either a hand-built fixture (fixtures.py) or a Unity editor export written by the
adapter described in docs/pilot26/SPATIAL_EXPORT_SCHEMA.md. The suites never look at which.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .findings import Report
from .geometry import box_from_json

SCHEMA = "ziptide.spatial_export.v1"


def _tier(doc: Dict[str, Any]) -> str:
    tier = (doc.get("provenance") or {}).get("evidence_tier", "simulated")
    # Geometry measured in the editor can never be more than editor_execution, whatever it claims.
    return tier if tier in ("static", "simulated", "editor_execution") else "editor_execution"


def run_vehicle_suite(doc: Dict[str, Any]) -> List[Report]:
    from . import vehicle as v

    boxes = [box_from_json(c) for c in doc.get("colliders", [])]
    street = float(doc.get("street_level", 0.0))
    reports: List[Report] = []
    for vd in doc.get("vehicles", []):
        spec = v.VehicleSpec.from_json(vd)
        start = tuple(vd["position"])
        self_names = tuple(vd.get("self_colliders", ()))
        rep = Report("vehicle", spec.vehicle_id, _tier(doc), doc.get("provenance", {}))
        recorded = vd.get("recorded_ticks")
        drives = []
        if recorded:
            # A recorded drive from the editor or a headset log: same checks, no model.
            res = v.DriveResult("recorded")
            for t in recorded:
                res.ticks.append(v.Tick(t["t"], tuple(t["state"]), tuple(t.get("transform", t["state"])),
                                        tuple(t["rig"]), t.get("surface"), t.get("event", "")))
            drives.append(res)
        waypoints = [tuple(p) for p in vd.get("drift_waypoints", [])]
        if waypoints:
            drives.append(v.simulate_legacy_only(boxes, spec, start, waypoints, self_names=self_names))
            drives.append(v.simulate_main_desync(boxes, spec, start, waypoints, self_names=self_names))
            drives.append(v.simulate_supported(boxes, spec, start, waypoints, self_names=self_names))
        for res in drives:
            fs = v.check_drive(res, spec)
            for f in fs:
                f.details["policy"] = res.policy
            # The proposed policy is the yardstick, not the subject: report it as info only.
            if res.policy == "supported":
                for f in fs:
                    f.severity = "info"
            rep.findings.extend(fs)
            rep.measurements[res.policy] = {
                "max_state_y": round(res.max_state_y, 3),
                "max_transform_y": round(res.max_transform_y, 3),
                "max_desync_m": round(res.max_desync(), 3),
                "max_rig_offset_m": round(res.max_rig_offset(spec), 3),
                "recover_events": res.events("VEHICLE_VERTICAL_ESCAPE_RECOVER"),
                "edge_blocks": res.events("VEHICLE_EDGE_BLOCK"),
                "end_state": [round(x, 3) for x in res.ticks[-1].state] if res.ticks else None,
                "end_event": next((t.event for t in reversed(res.ticks) if t.event), ""),
            }
            if res.policy in ("legacy_only", "main_legacy_plus_safety", "recorded") and res.ticks:
                # TryFindSafeDismount reads transform.position, which the safety snap may hold back.
                end = res.ticks[-1].transform
                for f in v.check_stranded(boxes, spec, end, street,
                                          [tuple(p) for p in vd.get("recovery_points", [])], self_names):
                    f.details["policy"] = res.policy
                    rep.findings.append(f)
        route = [tuple(p) for p in vd.get("route", [])]
        if route:
            rep.findings.extend(v.check_overhead_clearance(boxes, spec, route, self_names=self_names))
        if "mount_point" in vd:
            rep.findings.extend(v.check_mount_and_controls(
                spec, start, tuple(vd["mount_point"]), [tuple(p) for p in vd.get("standing_points", [])],
                {k: tuple(p) for k, p in vd.get("controls", {}).items()}))
        reports.append(rep)
    return reports


def run_all(doc: Dict[str, Any]) -> List[Report]:
    if doc.get("schema") != SCHEMA:
        raise ValueError("expected schema %s, got %r" % (SCHEMA, doc.get("schema")))
    reports: List[Report] = []
    if doc.get("vehicles"):
        reports += run_vehicle_suite(doc)
    if doc.get("ziplines") or doc.get("climbs"):
        from .traversal import run_traversal_suite
        reports += run_traversal_suite(doc)
    if doc.get("interiors"):
        from .interior import run_interior_suite
        reports += run_interior_suite(doc)
    if doc.get("snapshots") or doc.get("ui_panels") or doc.get("grips") or doc.get("wrist_hud"):
        from .interaction import run_interaction_suite
        reports += run_interaction_suite(doc)
    return reports
