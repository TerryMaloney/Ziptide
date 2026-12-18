"""Ship continuity, control ownership and swept-clearance checks (Pilot 27, priority 2).

Everything is measured in the ship's own frame, so it works whether the game moves the ship
through the world or, as ShipFlightRuntime does on GitHub main, holds the ship and rig still and
moves the world around them. A tick only has to say where the ship is in whatever frame the rig
lives in, where each control and the rider actually are in that frame, and what the hands are doing.

Static (no ticks needed):  seats blocked by interior geometry, equipment stowed inside walls, ramp
leaf swept volume, ramp foot support, docking approach clearance, crane load path.
Per run:                   landed/flying continuity, control drift away from the ship, helm lost
while gripped (including at a mode change), release ignored, regrab failed, rider not following a
moving parent, seat transitions that stall, passengers clipping or left behind.

GitHub main has no grabbable helm (the helm is TAKE THE HELM / DOCK tiles). The helm fields follow
what the Pilot 27 brief describes for GPT's local ship; GPT should confirm the names before
wiring the exporter. Nothing here is evidence about the local ship until it reads a local run.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .common import Box, Finding, QReport, box_from_json, boxes_overlap
from .humanscale import DEFAULT_PROFILES

UNCERTAINTY = [
    "ship pose is position plus yaw; pitch and roll in flight are not modelled, so drift caused only by roll is missed",
    "helm, seat and control names follow the Pilot 27 brief, not GitHub main, which has no grabbable helm",
    "swept volumes are sampled, so contact thinner than the sample step can be missed",
]

DEFAULT_LIMITS = {
    "continuity_speed": 25.0,       # m/s implied by one tick's position change at a mode change
    "continuity_yaw_deg": 15.0,     # deg in one tick at a mode change
    "control_drift": 0.03,          # m a control may sit away from where the ship says it is
    "rider_follow": 0.05,           # m between rider eye and seat eye while seated
    "release_seconds": 0.2,         # s for a release or regrab to take effect
    "seat_transition_seconds": 0.35,  # s to arrive at a new seat
    "passenger_jump": 0.3,          # m a standing passenger may slide in the ship's frame without walking
    "dock_margin": 0.5,             # m of clearance wanted around the hull on approach
    "ramp_foot_gap": 0.15,          # m between ramp foot and ground
    "sweep_step_deg": 5.0,
}


def _v(x) -> Tuple[float, float, float]:
    return (float(x[0]), float(x[1]), float(x[2]))


def to_world(pose: Dict[str, Any], local) -> Tuple[float, float, float]:
    p = _v(pose["ship_pos"])
    r = math.radians(float(pose.get("ship_yaw", 0.0)))
    c, s = math.cos(r), math.sin(r)
    lx, ly, lz = _v(local)
    return (p[0] + lx * c + lz * s, p[1] + ly, p[2] - lx * s + lz * c)


def to_local(pose: Dict[str, Any], world) -> Tuple[float, float, float]:
    p = _v(pose["ship_pos"])
    r = math.radians(float(pose.get("ship_yaw", 0.0)))
    c, s = math.cos(r), math.sin(r)
    dx, dy, dz = world[0] - p[0], world[1] - p[1], world[2] - p[2]
    return (dx * c - dz * s, dy, dx * s + dz * c)


def box_to_world(b: Box, pos, yaw: float, name: Optional[str] = None) -> Box:
    w = to_world({"ship_pos": pos, "ship_yaw": yaw}, b.center)
    return Box(name or b.name, w, b.size, (b.yaw + yaw) % 360.0, b.kind)


def _solid(bs: Sequence[Box], ignore: Sequence[str] = ()) -> List[Box]:
    ig = set(ignore)
    return [b for b in bs if b.kind in ("solid", "walkable") and b.name not in ig]


def _f(check, sev, subject, msg, sig, at=None, metric=None, limit=None, **details) -> Finding:
    return Finding(check, sev, subject, msg, at=at, metric=metric, limit=limit, signature=sig, details=details)


def _body_box(name: str, feet, profile: str, seated: bool = False) -> Box:
    p = DEFAULT_PROFILES[profile]
    h = (p.seated_eye_height + 0.15 + (p.helmet or 0.0)) if seated else p.head_top
    w = p.body_width
    d = p.total_depth
    return Box(name, (feet[0], feet[1] + 0.02 + h * 0.5, feet[2]), (w, h - 0.04, d))


# ----------------------------------------------------------------------------------------- static


def check_static(ship: Dict[str, Any], world: Sequence[Box], limits: Dict[str, float]) -> QReport:
    sid = ship.get("id", "ship")
    rep = QReport("forge_quality.ship", sid + " (static)")
    interior = [box_from_json(b) for b in ship.get("interior_colliders", [])]
    for seat in ship.get("seats", []):
        body = _body_box("__seat_" + seat["id"], _v(seat["local"]), seat.get("profile", "tall_adult_equipped"), seated=True)
        hits = [b.name for b in _solid(interior, seat.get("own_colliders", ())) if boxes_overlap(body, b) > 1e-4]
        if hits:
            rep.findings.append(_f("ship.seat", "major", seat["id"],
                                   "seated %s at %s overlaps %s" % (seat.get("profile", "tall_adult_equipped"), seat["id"], ", ".join(hits)),
                                   "SH_SEAT_BLOCKED", at=list(seat["local"])))
    for eq in ship.get("equipment", []):
        eb = box_from_json(eq)
        hits = [b.name for b in _solid(interior) if b.name != eb.name and boxes_overlap(eb, b) > 1e-4]
        if hits:
            rep.findings.append(_f("ship.equipment", "major", eb.name, "%s is stowed inside %s" % (eb.name, ", ".join(hits)),
                                   "SH_EQUIPMENT_CLIP", at=list(eb.center)))
    eq_boxes = [box_from_json(e) for e in ship.get("equipment", [])]

    for ramp in ship.get("ramps", []):
        rid = ramp["id"]
        landed = ramp.get("landed_pose", ship.get("landed_pose"))
        hinge = _v(ramp["hinge"])
        length, width, thick = float(ramp["length"]), float(ramp["width"]), float(ramp.get("thickness", 0.12))
        a0, a1 = float(ramp.get("closed_angle", 90.0)), float(ramp["open_angle"])
        direction = float(ramp.get("direction", -1.0))  # -1 = towards local -Z (stern)
        ignore = set(ramp.get("frame_colliders", ()))
        steps = max(2, int(abs(a1 - a0) / limits["sweep_step_deg"]) + 1)
        clip_int, clip_world = set(), set()
        world_solids = _solid(world, ignore)
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            for f in (0.25, 0.5, 0.75, 0.95):
                d = length * f
                local = (hinge[0], hinge[1] + math.sin(a) * d, hinge[2] + direction * math.cos(a) * d)
                piece = length * 0.25
                seg = Box("__ramp", local, (width, abs(math.sin(a)) * piece + abs(math.cos(a)) * thick,
                                            abs(math.cos(a)) * piece + abs(math.sin(a)) * thick), 0.0)
                for b in _solid(interior, ignore) + eq_boxes:
                    if b.name not in ignore and boxes_overlap(seg, b) > 1e-4:
                        clip_int.add(b.name)
                if landed:
                    ws = box_to_world(seg, _v(landed["ship_pos"]), float(landed.get("ship_yaw", 0.0)))
                    for b in world_solids:
                        # the ground under the foot is meant to be touched at full extension
                        if i == steps and f >= 0.95 and b.top <= ws.center[1] + 0.2:
                            continue
                        if boxes_overlap(ws, b) > 1e-4 and b.top > ws.bottom + 0.05:
                            clip_world.add(b.name)
        if clip_int or clip_world:
            rep.findings.append(_f("ship.ramp", "major", rid,
                                   "ramp leaf sweeps through %s while deploying" % ", ".join(sorted(clip_int | clip_world)),
                                   "SH_RAMP_SWEEP_CLIP", interior=sorted(clip_int), world=sorted(clip_world)))
        if landed:
            a = math.radians(a1)
            foot_local = (hinge[0], hinge[1] + math.sin(a) * length, hinge[2] + direction * math.cos(a) * length)
            foot = to_world(landed, foot_local)
            tops = [b.top for b in _solid(world) if b.contains_xz(foot) and b.top <= foot[1] + 0.5]
            gap = (foot[1] - max(tops)) if tops else None
            if gap is None or abs(gap) > limits["ramp_foot_gap"]:
                rep.findings.append(_f("ship.ramp", "major", rid,
                                       "deployed ramp foot is %s" % ("over nothing" if gap is None else
                                                                     "%.2f m %s the ground" % (abs(gap), "above" if gap > 0 else "inside")),
                                       "SH_RAMP_FOOT_UNSUPPORTED", at=list(foot), metric=None if gap is None else round(gap, 3),
                                       limit=limits["ramp_foot_gap"]))

    hull = box_from_json(ship["hull"]) if "hull" in ship else None
    for app in ship.get("dock_approaches", []):
        if hull is None:
            break
        poses = app["poses"]
        worst = (float("inf"), None, None)
        for i in range(len(poses) - 1):
            a, b = poses[i], poses[i + 1]
            n = max(1, int(math.dist(_v(a["ship_pos"]), _v(b["ship_pos"])) / 0.25))
            for k in range(n + 1):
                t = k / n
                pos = tuple(_v(a["ship_pos"])[j] + (_v(b["ship_pos"])[j] - _v(a["ship_pos"])[j]) * t for j in range(3))
                yaw = float(a.get("ship_yaw", 0)) + (float(b.get("ship_yaw", 0)) - float(a.get("ship_yaw", 0))) * t
                hb = box_to_world(hull, pos, yaw, "__hull")
                for wb in _solid(world, app.get("allowed_contacts", ())):
                    if boxes_overlap(hb, wb) > 1e-4:
                        worst = min(worst, (0.0, wb.name, pos), key=lambda x: x[0])
                    elif boxes_overlap(hb, wb, margin=limits["dock_margin"]) > 1e-4:
                        worst = min(worst, (limits["dock_margin"] * 0.5, wb.name, pos), key=lambda x: x[0])
        if worst[1]:
            sev = "critical" if worst[0] == 0.0 else "major"
            msg = ("hull hits %s on the docking approach" if worst[0] == 0.0
                   else "hull passes within %.1f m of %%s on the docking approach" % limits["dock_margin"]) % worst[1]
            rep.findings.append(_f("ship.dock", sev, app["id"], msg, "SH_DOCK_CLEARANCE", at=list(worst[2])))

    for crane in ship.get("cranes", []):
        path = [_v(p) for p in crane["load_path"]]
        size = _v(crane["load_size"])
        hits = set()
        targets = _solid(world, crane.get("allowed_contacts", ()))
        if hull is not None and crane.get("ship_pose"):
            targets.append(box_to_world(hull, _v(crane["ship_pose"]["ship_pos"]), float(crane["ship_pose"].get("ship_yaw", 0)), "ship_hull"))
        for i in range(len(path) - 1):
            n = max(1, int(math.dist(path[i], path[i + 1]) / 0.2))
            for k in range(n + 1):
                t = k / n
                p = tuple(path[i][j] + (path[i + 1][j] - path[i][j]) * t for j in range(3))
                lb = Box("__load", p, size)
                for b in targets:
                    if boxes_overlap(lb, b) > 1e-4:
                        hits.add(b.name)
        if hits:
            rep.findings.append(_f("ship.crane", "major", crane["id"],
                                   "crane load passes through %s" % ", ".join(sorted(hits)), "SH_CRANE_SWEEP_CLIP"))
    return rep


# --------------------------------------------------------------------------------------- per run


def check_run(run: Dict[str, Any], ship: Dict[str, Any], limits: Dict[str, float]) -> QReport:
    name = run["name"]
    rep = QReport("forge_quality.ship", name)
    ticks = run.get("ticks", [])
    controls = {c["id"]: c for c in ship.get("controls", [])}
    seats = {s["id"]: s for s in ship.get("seats", [])}
    interior = [box_from_json(b) for b in ship.get("interior_colliders", [])]
    drift: Dict[str, Tuple[float, str, float]] = {}
    follow = (0.0, None)
    dropped = None
    release_pending: Optional[Tuple[float, str]] = None
    release_ignored = None
    regrab_pending: Optional[Tuple[float, str]] = None
    regrab_failed = None
    seat_pending: Optional[Tuple[float, str]] = None
    seat_stall = None
    pass_clip: Dict[str, str] = {}
    pass_jump: Dict[str, float] = {}
    prev = None
    prev_pass: Dict[str, Tuple[float, float, float]] = {}
    for k, tk in enumerate(ticks):
        t = float(tk["t"])
        mode = tk.get("mode", "landed")
        events = tk.get("events", [])
        if isinstance(events, str):
            events = [events]
        # continuity at mode changes
        if prev is not None and prev.get("mode") != mode:
            dt = max(1e-4, float(tk.get("dt") or (t - float(prev["t"]))))
            step = math.dist(_v(tk["ship_pos"]), _v(prev["ship_pos"]))
            dyaw = abs((float(tk.get("ship_yaw", 0)) - float(prev.get("ship_yaw", 0)) + 540) % 360 - 180)
            if step / dt > limits["continuity_speed"] or dyaw > limits["continuity_yaw_deg"]:
                rep.findings.append(_f("ship.continuity", "critical", name,
                                       "ship jumps %.2f m and %.0f deg at %s to %s" % (step, dyaw, prev.get("mode"), mode),
                                       "SH_MODE_DISCONTINUITY", at=tk["ship_pos"], t=t))
            ph, h = prev.get("helm", {}), tk.get("helm", {})
            if ph.get("held") and not h.get("held") and h.get("grip"):
                dropped = dropped or (t, "the %s to %s change" % (prev.get("mode"), mode))
        # control drift
        for cid, wpos in (tk.get("controls") or {}).items():
            if cid not in controls:
                continue
            d = math.dist(_v(wpos), to_world(tk, controls[cid]["local"]))
            if d > drift.get(cid, (0.0, "", 0.0))[0]:
                drift[cid] = (d, mode, t)
        # helm ownership
        h = tk.get("helm")
        if h is not None and prev is not None:
            ph = prev.get("helm", {})
            if ph.get("held") and not h.get("held") and h.get("grip") and "release" not in events and dropped is None:
                dropped = (t, "flight")
            if "release" in events:
                release_pending = (t, h.get("control", ph.get("control", "helm")))
            if release_pending and not h.get("held"):
                release_pending = None
            if release_pending and t - release_pending[0] > limits["release_seconds"] and release_ignored is None:
                release_ignored = release_pending
            if "regrab_attempt" in events:
                regrab_pending = (t, h.get("control", "helm"))
            if regrab_pending and h.get("held"):
                regrab_pending = None
            if regrab_pending and t - regrab_pending[0] > limits["release_seconds"] and regrab_failed is None:
                regrab_failed = regrab_pending
        # rider follow and seat transitions
        rider = tk.get("rider")
        if rider and rider.get("seat") in seats and rider.get("eye") is not None:
            seat = seats[rider["seat"]]
            d = math.dist(_v(rider["eye"]), to_world(tk, seat["eye_local"]))
            if "seat_change" in events:
                seat_pending = (t, rider["seat"])
            if seat_pending:
                if d <= limits["rider_follow"]:
                    seat_pending = None
                elif t - seat_pending[0] > limits["seat_transition_seconds"] and seat_stall is None:
                    seat_stall = (seat_pending, d)
            elif d > follow[0]:
                follow = (d, (t, mode, rider["seat"]))
        # passengers
        for pz in tk.get("passengers", []):
            pid = pz["id"]
            local = _v(pz["local"]) if "local" in pz else to_local(tk, _v(pz["pos"]))
            body = _body_box("__p_" + pid, local, pz.get("profile", "average_adult"), seated=pz.get("seated", False))
            for b in _solid(interior):
                if boxes_overlap(body, b) > 1e-4 and pid not in pass_clip:
                    pass_clip[pid] = "%s (%s, t=%.2f s)" % (b.name, pz.get("profile", "average_adult"), t)
            if pz.get("moving"):
                prev_pass[pid] = local  # walking: re-anchor where they stop
            elif pid not in prev_pass:
                prev_pass[pid] = local
            else:
                drift_p = math.dist(local, prev_pass[pid])
                if drift_p > limits["passenger_jump"]:
                    pass_jump[pid] = max(pass_jump.get(pid, 0.0), drift_p)
        prev = tk

    for cid, (d, mode, t) in sorted(drift.items()):
        if d > limits["control_drift"]:
            rep.findings.append(_f("ship.controls", "critical", cid,
                                   "%s sits %.2f m from where the ship puts it (worst while %s)" % (cid, d, mode),
                                   "SH_CONTROL_DRIFT", metric=round(d, 3), limit=limits["control_drift"], t=t))
    if dropped:
        rep.findings.append(_f("ship.helm", "critical", name, "helm let go while the hand still gripped it, at %s" % dropped[1],
                               "SH_HELM_DROPPED", t=dropped[0]))
    if release_ignored:
        rep.findings.append(_f("ship.helm", "major", name, "%s stayed held after the grip was released" % release_ignored[1],
                               "SH_RELEASE_IGNORED", t=release_ignored[0]))
    if regrab_failed:
        rep.findings.append(_f("ship.helm", "critical", name, "regrabbing %s did not take hold" % regrab_failed[1],
                               "SH_REGRAB_FAILED", t=regrab_failed[0]))
    if follow[0] > limits["rider_follow"] and follow[1]:
        t, mode, seat = follow[1]
        rep.findings.append(_f("ship.rider", "major", name,
                               "seated rider's eye is %.2f m off seat %s while %s: the rig is not following the ship"
                               % (follow[0], seat, mode), "SH_RIDER_NOT_FOLLOWING", metric=round(follow[0], 3),
                               limit=limits["rider_follow"], t=t))
    if seat_stall:
        (t, seat), d = seat_stall
        rep.findings.append(_f("ship.seat", "major", name, "rider had not reached seat %s %.2f s after the change (%.2f m off)"
                               % (seat, limits["seat_transition_seconds"], d), "SH_SEAT_TRANSITION_STALL", t=t))
    for pid, what in sorted(pass_clip.items()):
        rep.findings.append(_f("ship.passenger", "major", pid, "passenger %s overlaps %s" % (pid, what), "SH_PASSENGER_CLIP"))
    for pid, j in sorted(pass_jump.items()):
        rep.findings.append(_f("ship.passenger", "critical", pid,
                               "standing passenger %s slid %.2f m through the ship without walking: the moving ship is not carrying them" % (pid, j),
                               "SH_PASSENGER_LEFT_BEHIND", metric=round(j, 3), limit=limits["passenger_jump"]))
    rep.measurements = {"ticks": len(ticks), "worst_control_drift": round(max((d for d, _, _ in drift.values()), default=0.0), 3),
                        "worst_rider_offset": round(follow[0], 3)}
    return rep


def run(doc: Dict[str, Any]) -> List[QReport]:
    sec = doc["ship_runs"]
    ship = sec["ship"]
    world = [box_from_json(c) for c in sec.get("world_colliders", doc.get("colliders", []))]
    limits = dict(DEFAULT_LIMITS)
    limits.update(sec.get("limits", {}))
    out = [check_static(ship, world, limits)]
    out += [check_run(r, ship, limits) for r in sec.get("runs", [])]
    return out
