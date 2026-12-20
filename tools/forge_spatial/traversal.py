"""Traversal clearance: ziplines (swept rider volume) and climb top-outs.

Rider model while hanging from a zipline handle (hands on the trolley at the cable):
  head top    = cable - 0.30 m          (handle drop plus raised forearms)
  feet        = head top - player height
  body radius = 0.25 m (shoulders), 0.40 m with back-slung equipment
Swept for each player height in PLAYER_HEIGHTS and each sideways tracking offset in
TRACKING_OFFSETS, so a tall player leaning out is tested, not only the average rider.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from .findings import Finding, Report
from .geometry import Box, Capsule, box_from_json, capsule_box_clearance, polyline_points, v_len, v_sub

PLAYER_HEIGHTS = (1.20, 1.55, 1.75, 1.95)
TRACKING_OFFSETS = (-0.20, 0.0, 0.20)
HANDLE_DROP = 0.30
BODY_RADIUS = 0.25
EQUIPMENT_RADIUS = 0.40
CONTACT_TOLERANCE = 0.05     # graze allowed before a hit counts (collider skin, shoe soles)
MAX_RELEASE_DROP = 1.25       # feet above the landing floor at release
MIN_LANDING_DEPTH = 1.5       # floor beyond the release point, along travel
GRAB_ABOVE_FLOOR = (1.6, 2.4)  # cable height above the launch floor a standing player can grab
MIN_TOP_DEPTH = 0.9           # climb crest: floor depth needed to stand up safely
CRITICAL_TOP_DEPTH = 0.6


def _rider_capsule(cable_pt, side, offset, height, radius) -> Capsule:
    x, y, z = cable_pt
    px, pz = x + side[0] * offset, z + side[2] * offset
    head_top = y - HANDLE_DROP
    feet = head_top - height
    return Capsule((px, head_top - radius, pz), (px, feet + radius, pz), radius)


def _find(boxes: Sequence[Box], name: Optional[str]) -> Optional[Box]:
    for b in boxes:
        if b.name == name:
            return b
    return None


def check_zipline(boxes: Sequence[Box], z: Dict[str, Any], step: float = 0.25) -> List[Finding]:
    out: List[Finding] = []
    zid = z["id"]
    cable = [tuple(p) for p in z["cable"]]
    samples = polyline_points(cable, step)
    total = samples[-1][0] if samples else 0.0
    release = float(z.get("release_distance", 2.0))
    launch = _find(boxes, z.get("launch_floor"))
    landing = _find(boxes, z.get("landing_floor"))
    ignore_near = {b.name for b in (launch, landing) if b is not None}

    # 1. The cable itself must not pass through solids.
    for dist, p, _ in samples:
        for b in boxes:
            if b.kind in ("solid", "walkable") and b.contains(p):
                out.append(Finding("traversal.cable_intersection", "critical", zid,
                                   "cable passes through %s" % b.name, p, signature="ZIPLINE_CABLE_INTERSECTION",
                                   details={"blocker": b.name}))
                break

    # 2. Swept rider volume, every height, every tracking offset, with and without equipment.
    worst: Dict[Any, Dict[str, Any]] = {}
    # Guided rides keep feet on their own path even as the cable sags.
    feet_path = z.get("feet_path")
    ride = polyline_points([tuple(pt) for pt in feet_path], step) if feet_path else samples
    if feet_path and (len(feet_path) < 2 or not ride or not z.get("grip_height")):
        raise ValueError("guided ride needs a feet path and measured grip height")
    for dist, p, tan in ride:
        if dist > ride[-1][0] - release:
            break  # after release the rider is on the landing, checked below
        side = (tan[2], 0.0, -tan[0])
        n = math.hypot(side[0], side[2]) or 1.0
        side = (side[0] / n, 0.0, side[2] / n)
        for h in PLAYER_HEIGHTS:
            for off in TRACKING_OFFSETS:
                for radius, label in ((BODY_RADIUS, "body"), (EQUIPMENT_RADIUS, "equipment")):
                    point = (p[0], p[1]+h+HANDLE_DROP, p[2]) if feet_path else p
                    cap = _rider_capsule(point, side, off, h, radius)
                    for b in boxes:
                        if b.kind not in ("solid", "walkable"):
                            continue
                        # Standing on the launch roof or arriving over the landing roof is checked
                        # by the launch/landing rules; a side hit on either still counts here.
                        if b.name in ignore_near and b.contains_xz(cap.a):
                            continue
                        if b.distance(cap.a) > 3.5 and b.distance(cap.b) > 3.5:
                            continue
                        c = capsule_box_clearance(cap, b)
                        if c < -CONTACT_TOLERANCE:
                            key = (b.name, label)
                            w = worst.get(key)
                            if w is None or c < w["clearance"]:
                                worst[key] = {"clearance": c, "at": p, "height": h, "offset": off,
                                                 "volume": label, "along": dist}
    for (name, label), w in sorted(worst.items(), key=lambda kv: kv[1]["clearance"]):
        if label == "equipment" and (name, "body") in worst:
            continue  # the body already hits it; one finding per blocker
        sev = "critical" if label == "body" else "major"
        out.append(Finding("traversal.rider_clearance", sev, zid,
                           "rider (%s, height %.2f m, offset %+.2f m) passes %.2f m into %s, %.1f m along the line"
                           % (w["volume"], w["height"], w["offset"], -w["clearance"], name, w["along"]),
                           w["at"], w["clearance"], 0.0, "ZIPLINE_RIDER_INTERSECTION",
                           details={"blocker": name, "player_height": w["height"]}))

    # 3. Launch: a standing player can reach the cable from the launch floor.
    if launch is None:
        out.append(Finding("traversal.launch_floor", "major", zid, "no launch floor recorded",
                           signature="ZIPLINE_NO_LAUNCH"))
    else:
        start = feet_path[0] if feet_path else cable[0]
        floor = launch.vertical_range(start)
        if floor is None:
            out.append(Finding("traversal.launch_floor", "critical", zid, "start outside recorded floor", signature="ZIPLINE_NO_LAUNCH"))
        above = start[1] + (z["grip_height"] if feet_path else 0) - (floor[1] if floor else launch.top)
        limits = (0.8, 1.45) if feet_path else GRAB_ABOVE_FLOOR
        if not (limits[0] <= above <= limits[1]):
            out.append(Finding("traversal.launch_reach", "major", zid,
                               "launch height %.2f m above the floor (range %.1f-%.1f m)"
                               % (above, *limits), cable[0], above,
                               limits[1], "ZIPLINE_LAUNCH_UNREACHABLE"))

    # 4. Landing: feet clear the landing floor until release, drop is short, floor is deep enough.
    if landing is None:
        out.append(Finding("traversal.landing_floor", "critical", zid, "no landing floor recorded",
                           signature="ZIPLINE_NO_LANDING"))
    else:
        rel = next((p for d, p, _ in ride if d >= ride[-1][0] - release), ride[-1][1])
        for h in (min(PLAYER_HEIGHTS), max(PLAYER_HEIGHTS)):
            feet = rel[1] if feet_path else rel[1] - HANDLE_DROP - h
            floor = landing.vertical_range(rel)
            drop = feet - (floor[1] if floor else landing.top)
            if drop < -0.001 and floor:
                out.append(Finding("traversal.landing_depth", "major", zid,
                                   "a %.2f m player's feet are %.2f m into the landing roof before release"
                                   % (h, -drop), rel, drop, 0.0, "ZIPLINE_LANDING_COLLISION"))
            elif drop > MAX_RELEASE_DROP:
                out.append(Finding("traversal.release_drop", "major", zid,
                                   "a %.2f m player drops %.2f m at release" % (h, drop), rel, drop,
                                   MAX_RELEASE_DROP, "ZIPLINE_RELEASE_DROP"))
        end_dir = v_sub(cable[-1], cable[-2]) if len(cable) > 1 else (1, 0, 0)
        n = math.hypot(end_dir[0], end_dir[2]) or 1.0
        depth = 0.0
        while depth < 6.0 and landing.contains_xz((rel[0] + end_dir[0] / n * (depth + 0.1), 0,
                                                   rel[2] + end_dir[2] / n * (depth + 0.1))):
            depth += 0.1
        if depth < MIN_LANDING_DEPTH:
            out.append(Finding("traversal.landing_runout", "major", zid,
                               "only %.1f m of landing floor beyond the release point" % depth, rel, depth,
                               MIN_LANDING_DEPTH, "ZIPLINE_SHORT_RUNOUT"))

    # 5. Fallback route back up if the rider stops short or drops early.
    if not z.get("fallback_route"):
        out.append(Finding("traversal.fallback_route", "major", zid,
                           "no fallback route recorded for a rider who stops short or drops",
                           signature="TRAVERSAL_NO_FALLBACK"))
    return out


def check_climb(c: Dict[str, Any], ceiling_above_top: Optional[float] = None) -> List[Finding]:
    out: List[Finding] = []
    cid = c["id"]
    depth = float(c.get("top_floor_depth", 0.0))
    lip = float(c.get("lip_height", 0.0))
    hold = float(c.get("handhold_above_crest", 0.0))
    rail = bool(c.get("guard_rail", False))
    crest = tuple(c["crest"])
    # The player's body centre lands ~0.35 m past the crest after a pull-over; its 0.25 m radius
    # must sit fully on floor, or the physics capsule slides back over the edge (issue 3).
    needed = 0.35 + BODY_RADIUS
    if depth < CRITICAL_TOP_DEPTH or depth < needed:
        out.append(Finding("traversal.crest_stability", "critical", cid,
                           "top floor is %.2f m deep; a player's body needs %.2f m to stand after topping out"
                           % (depth, max(needed, MIN_TOP_DEPTH)), crest, depth, MIN_TOP_DEPTH, "CLIMB_TOPOUT_FALL"))
    elif depth < MIN_TOP_DEPTH:
        out.append(Finding("traversal.crest_stability", "major", cid,
                           "top floor is %.2f m deep (minimum %.2f m)" % (depth, MIN_TOP_DEPTH), crest, depth,
                           MIN_TOP_DEPTH, "CLIMB_TOPOUT_FALL"))
    if hold < 0.6 and lip < 0.03:
        out.append(Finding("traversal.crest_grip", "major", cid,
                           "nothing to hold above the crest (handhold %.2f m, lip %.2f m)" % (hold, lip), crest,
                           hold, 0.6, "CLIMB_NO_TOPOUT_GRIP"))
    if not rail and depth < 1.5:
        out.append(Finding("traversal.crest_guard", "major", cid,
                           "no guard rail behind a %.2f m deep top floor" % depth, crest, depth, 1.5,
                           "CLIMB_NO_GUARD"))
    if ceiling_above_top is not None and ceiling_above_top < max(PLAYER_HEIGHTS) + 0.1:
        out.append(Finding("traversal.crest_headroom", "major", cid,
                           "only %.2f m of headroom above the top floor" % ceiling_above_top, crest,
                           ceiling_above_top, max(PLAYER_HEIGHTS) + 0.1, "CLIMB_LOW_CEILING"))
    return out


def run_traversal_suite(doc: Dict[str, Any]) -> List[Report]:
    from .suites import _tier

    boxes = [box_from_json(b) for b in doc.get("colliders", [])]
    reports: List[Report] = []
    for z in doc.get("ziplines", []):
        r = Report("traversal", z["id"], _tier(doc), doc.get("provenance", {}))
        r.findings = check_zipline(boxes, z)
        r.measurements = {"player_heights": list(PLAYER_HEIGHTS), "tracking_offsets": list(TRACKING_OFFSETS)}
        reports.append(r)
    for c in doc.get("climbs", []):
        r = Report("traversal", c["id"], _tier(doc), doc.get("provenance", {}))
        r.findings = check_climb(c, c.get("ceiling_above_top"))
        reports.append(r)
    return reports
