"""Continuous skiff simulation and trajectory checks (Pilot 27, priority 2).

Two halves, kept apart on purpose:

``check_run``   Model-independent checks on a recorded trajectory: one tick per frame with the
                vehicle transform, its internal state, the rider's eye, and the name of the system
                that set the vehicle's height that frame (``authority``). The same checks read
                GPT's editor runs and Quest telemetry (see QUALITY_EXPORT_SCHEMA.md) and the
                reference simulations below.

``simulate``    Reference controllers used to build fixtures and to ask "what would this course do
                under policy X". ``legacy_ray`` reproduces ``VehicleRuntime.TryGroundYAt`` on
                GitHub main (ray from 4 m above, nearest hit); ``water`` keeps the hull on the
                water column and refuses moves into solids. A few deliberately broken switches
                (frame-rate dependent acceleration, held input after controller loss, reverse sign
                bug, endpoint-only collision) exist only to prove each check fires. They are
                fixture defects, not claims about the game.

The key distinction the brief asks for:

``SK_OVERHEAD_CAPTURE``      the legacy downward ray picked a non-water surface AND it was the
                             movement authority that frame. A real defect in that build.
``SK_LEGACY_PROBE_LATENT``   the legacy ray would pick a non-water surface here, but something
                             else (water lock) owned the height. Minor: a hazard only if the
                             legacy path runs again (fallback, re-enabled script, other vehicle).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .common import Box, Finding, QReport, box_from_json, segment_hits_box, vertical_clearance

import forge_spatial.vehicle as p26  # noqa: E402  (path set up by common)
from forge_spatial.geometry import raycast_down  # noqa: E402

UNCERTAINTY = [
    "authority labels come from the exporter or telemetry; a wrong label hides the difference between a live and a latent probe hazard",
    "hull is an upright box; a hull that pitches or rolls is not modelled",
    "the legacy probe model follows GitHub main; GPT's local VehicleRuntime may differ",
]

DEFAULT_LIMITS = {
    "waterline_tolerance": 0.15,   # m off (water top + hover) before the hull is not on the water
    "waterline_critical": 1.0,     # m off: the skiff is somewhere else entirely
    "max_vertical_speed": 2.5,     # m/s of height change while afloat
    "desync_tolerance": 0.05,      # m between transform and internal state
    "rider_tolerance": 0.15,       # m between rider eye and seat eye
    "runaway_seconds": 1.0,        # s of motion after controller loss before it is a runaway
    "runaway_speed": 0.5,          # m/s still counted as moving
    "dt_divergence": 0.5,          # m between runs of the same inputs at different frame times
    "exit_max_rise": 1.8,          # m above the waterline a dismount may place the feet
    "exit_max_drop": 1.0,          # m below the waterline (should never happen)
    "exit_headroom": 2.0,          # m of standing room at the exit point
    "exit_body_radius": 0.25,      # m of floor needed around the feet
    "recover_radius": 1.5,         # m from a dock point a recovery must land
}

MOUNTED_AUTHORITIES = {"water", "edge_block"}          # who may own height while afloat
KNOWN_AUTHORITIES = MOUNTED_AUTHORITIES | {"ground_ray", "safety_snap", "physics", "none", "recover"}


def _v(x) -> Tuple[float, float, float]:
    return (float(x[0]), float(x[1]), float(x[2]))


def water_top(boxes: Sequence[Box], x: float, z: float) -> Optional[float]:
    tops = [b.top for b in boxes if b.kind == "water" and b.contains_xz((x, 0.0, z))]
    return max(tops) if tops else None


def _fwd(yaw: float) -> Tuple[float, float, float]:
    r = math.radians(yaw)
    return (math.sin(r), 0.0, math.cos(r))


def _right(yaw: float) -> Tuple[float, float, float]:
    r = math.radians(yaw)
    return (math.cos(r), 0.0, -math.sin(r))


def seat_eye(spec: p26.VehicleSpec, pos, yaw: float) -> Tuple[float, float, float]:
    lx, ly, lz = spec.seat_local
    f, r = _fwd(yaw), _right(yaw)
    return (pos[0] + r[0] * lx + f[0] * lz, pos[1] + ly + spec.seated_eye_above_seat, pos[2] + r[2] * lx + f[2] * lz)


# ------------------------------------------------------------------------------------- exit points


def legacy_exit(boxes: Sequence[Box], pos, yaw: float, self_names: Sequence[str] = ()) -> Optional[Tuple[float, float, float]]:
    """Model of VehicleRuntime.TryFindSafeDismount on GitHub main (static source analysis).

    Four offsets (left/right 1.6 m, back/forward 1.8 m), a ray from 2 m above each, 8 m down,
    nearest hit that is not the vehicle, the rig or ToxicRiver water. Nothing checks headroom, the
    floor around the feet, or how far up the hit is.
    """
    f, r = _fwd(yaw), _right(yaw)
    for off in ((-r[0] * 1.6, -r[2] * 1.6), (r[0] * 1.6, r[2] * 1.6), (-f[0] * 1.8, -f[2] * 1.8), (f[0] * 1.8, f[2] * 1.8)):
        origin = (pos[0] + off[0], pos[1] + 2.0, pos[2] + off[1])
        for h in raycast_down(boxes, origin, 8.0, ignore=self_names):
            if h.box.kind == "water":
                continue
            return (origin[0], h.point_y + 0.10, origin[2])
    return None


def exit_problems(boxes: Sequence[Box], feet, waterline: float, limits: Dict[str, float]) -> List[str]:
    """Why a dismount point is not a place a player can stand. Empty list means it is fine."""
    out: List[str] = []
    x, y, z = feet
    support = [b for b in boxes if b.kind in ("solid", "walkable", "water") and b.contains_xz((x, 0.0, z))
               and y - 0.35 <= b.top <= y + 0.05]
    if not support:
        out.append("no_floor")
    elif max(support, key=lambda b: b.top).kind == "water":
        out.append("on_water")
    else:
        floor = max(b.top for b in support)
        rr = limits["exit_body_radius"]
        for k in range(8):
            a = k * math.pi / 4
            px, pz = x + rr * math.cos(a), z + rr * math.sin(a)
            ok = any(b.kind in ("solid", "walkable") and b.contains_xz((px, 0.0, pz)) and abs(b.top - floor) <= 0.1
                     for b in boxes)
            if not ok:
                out.append("perch")
                break
    body = Box("__exit_body", (x, y + 0.05 + 0.9, z), (0.4, 1.8, 0.4))
    for b in boxes:
        if b.kind in ("solid", "walkable") and b.top > body.bottom + 0.06 and b.bottom < body.top:
            if any(b.contains_xz((x + dx, 0.0, z + dz)) for dx in (-0.2, 0.0, 0.2) for dz in (-0.2, 0.0, 0.2)):
                out.append("inside_geometry")
                break
    if vertical_clearance([b for b in boxes if b.kind in ("solid", "walkable")], (x, y + 0.05, z)) + 0.05 < limits["exit_headroom"]:
        out.append("low_headroom")
    if y - waterline > limits["exit_max_rise"]:
        out.append("too_high")
    if waterline - y > limits["exit_max_drop"]:
        out.append("too_low")
    return out


def validated_exit(boxes: Sequence[Box], pos, yaw: float, waterline: float, limits: Dict[str, float],
                   self_names: Sequence[str] = ()) -> Optional[Tuple[float, float, float]]:
    """Reference fix: try a ring of candidates and accept only one that passes exit_problems."""
    for dist in (1.6, 2.2, 2.8):
        for k in range(12):
            a = math.radians(k * 30.0 + yaw)
            origin = (pos[0] + math.sin(a) * dist, waterline + limits["exit_max_rise"] + 0.05, pos[2] + math.cos(a) * dist)
            for h in raycast_down(boxes, origin, limits["exit_max_rise"] + 0.5, ignore=self_names):
                p = (origin[0], h.point_y, origin[2])
                if not exit_problems(boxes, p, waterline, limits):
                    return p
                break
    return None


# ------------------------------------------------------------------------------------ simulation


@dataclass
class Controller:
    height: str = "water"            # water | legacy_ray
    collision: str = "swept"         # swept | discrete | none
    exit_policy: str = "validated"   # validated | legacy
    accel_per_second: bool = True    # False = frame-rate dependent (broken)
    hold_input_on_loss: bool = False  # True = keeps the last stick input after the controller drops (broken)
    reverse_sign_bug: bool = False   # True = reverse throttle drives forward (broken)
    safety_snap: bool = False        # True = a second script snaps the transform but not the state (P26 desync)
    mount_lag_ticks: int = 0         # rider stays at the mount point this many ticks (broken)
    recover_to: str = "dock"         # dock | marker (marker = where the dock marker sits, even on land)
    brake_on_loss: bool = True       # reference fix: brake when the controller drops


@dataclass
class Course:
    name: str
    boxes: List[Box]
    spec: p26.VehicleSpec
    docks: List[Dict[str, Any]] = field(default_factory=list)


def _hull_blocked(course: Course, a, b, yaw: float, mode: str) -> bool:
    if mode == "none":
        return False
    if mode == "discrete":
        return bool(p26.hull_blockers(course.boxes, course.spec, b, yaw))
    dist = math.hypot(b[0] - a[0], b[2] - a[2])
    n = max(1, int(math.ceil(dist / 0.2)))
    for i in range(1, n + 1):
        t = i / n
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
        if p26.hull_blockers(course.boxes, course.spec, p, yaw):
            return True
    return False


def simulate(course: Course, ctl: Controller, start, yaw: float, script: Sequence[Dict[str, Any]],
             dt_pattern: Sequence[float] = (1 / 36,), max_speed: float = 6.0, steer_rate: float = 60.0,
             accel: float = 2.0) -> List[Dict[str, Any]]:
    """Run a script of timed inputs and return recorded ticks in the export format.

    script entries: {"until": t, "throttle": -1..1, "steer": -1..1 | "toward": [x,z], "controller": bool,
    "event": "dismount" | "recover" (fires once at the start of the entry)}
    """
    spec, boxes = course.spec, course.boxes
    wl = water_top(boxes, start[0], start[2])
    pos = (start[0], (wl if wl is not None else start[1]) + spec.hover_height, start[2])
    if ctl.height == "legacy_ray":
        pr = p26.probe_legacy(boxes, pos, pos[1] - spec.hover_height)
        if pr.ok:
            pos = (pos[0], pr.ground_y + spec.hover_height, pos[2])
    state = pos
    speed = 0.0
    t = 0.0
    ticks: List[Dict[str, Any]] = []
    last_input = (0.0, 0.0)
    i = 0
    mount_point = (pos[0] + 1.6, pos[1] + 1.0, pos[2])
    for entry_index, entry in enumerate(script):
        fired = False
        while t < entry["until"] - 1e-9:
            dt = dt_pattern[i % len(dt_pattern)]
            i += 1
            connected = entry.get("controller", True)
            if "toward" in entry:
                tx, tz = entry["toward"]
                want = math.degrees(math.atan2(tx - state[0], tz - state[2]))
                err = (want - yaw + 540.0) % 360.0 - 180.0
                steer = max(-1.0, min(1.0, err / 30.0))
            else:
                steer = float(entry.get("steer", 0.0))
            throttle = float(entry.get("throttle", 0.0))
            if connected:
                last_input = (throttle, steer)
            elif ctl.hold_input_on_loss:
                throttle, steer = last_input
            else:
                throttle, steer = 0.0, 0.0
            eff = abs(throttle) if ctl.reverse_sign_bug else throttle
            target = eff * (max_speed if eff >= 0 else max_speed * 0.4)
            a = accel * (3.0 if (not connected and ctl.brake_on_loss and not ctl.hold_input_on_loss) else 1.0)
            k = (1.0 - math.exp(-a * dt)) if ctl.accel_per_second else 0.06
            speed += (target - speed) * k
            new_yaw = (yaw + steer * steer_rate * dt) % 360.0
            if ctl.collision != "none" and p26.hull_blockers(boxes, spec, state, new_yaw) \
                    and not p26.hull_blockers(boxes, spec, state, yaw):
                new_yaw = yaw  # turning in place would swing the hull into a wall
            yaw = new_yaw
            f = _fwd(yaw)
            proposed = (state[0] + f[0] * speed * dt, state[1], state[2] + f[2] * speed * dt)
            authority = "water"
            if ctl.height == "legacy_ray":
                pr = p26.probe_legacy(boxes, proposed, state[1] - spec.hover_height)
                ok = pr.ok
                ny = pr.ground_y + spec.hover_height
                authority = "ground_ray"
            else:
                wt = water_top(boxes, proposed[0], proposed[2])
                ok = wt is not None
                ny = (wt or 0.0) + spec.hover_height
            if ok and not _hull_blocked(course, state, (proposed[0], ny, proposed[2]), yaw, ctl.collision):
                state = (proposed[0], ny, proposed[2])
            else:
                authority = "edge_block"
                speed = 0.0
            transform = state
            if ctl.safety_snap and abs(state[1] - pos[1]) > p26.SAFETY_MAX_GROUND_STEP:
                transform = pos
                authority = "safety_snap"
            pos = transform
            t += dt
            tick: Dict[str, Any] = {"t": round(t, 4), "dt": round(dt, 4), "pos": [round(c, 3) for c in pos],
                                    "yaw": round(yaw, 2), "state_pos": [round(c, 3) for c in state],
                                    "speed": round(speed, 3), "throttle": throttle if connected else 0.0,
                                    "controller": connected, "mounted": True, "authority": authority}
            eye = seat_eye(spec, pos, yaw)
            if ctl.mount_lag_ticks and i <= ctl.mount_lag_ticks:
                eye = mount_point
            tick["rider_eye"] = [round(c, 3) for c in eye]
            if not fired and entry.get("event"):
                fired = True
                ev = entry["event"]
                tick["event"] = ev
                wl_here = water_top(boxes, pos[0], pos[2])
                waterline = wl_here if wl_here is not None else pos[1] - spec.hover_height
                if ev == "dismount":
                    p = (legacy_exit(boxes, pos, yaw) if ctl.exit_policy == "legacy"
                         else validated_exit(boxes, pos, yaw, waterline, DEFAULT_LIMITS))
                    if p is None:
                        tick["event"] = "dismount_blocked"
                    else:
                        tick["exit_point"] = [round(c, 3) for c in p]
                        tick["mounted"] = False
                elif ev == "recover":
                    dock = course.docks[0]
                    target = _v(dock["marker"] if ctl.recover_to == "marker" else dock["position"])
                    wt = water_top(boxes, target[0], target[2])
                    y = (wt + spec.hover_height) if (wt is not None and ctl.recover_to == "dock") else target[1]
                    pos = state = (target[0], y, target[2])
                    speed = 0.0
                    tick["pos"] = [round(c, 3) for c in pos]
                    tick["state_pos"] = tick["pos"]
                    tick["rider_eye"] = [round(c, 3) for c in seat_eye(spec, pos, yaw)]
                    tick["authority"] = "recover"
                    tick["recover_to"] = dock["id"]
            ticks.append(tick)
            if not tick["mounted"]:
                return ticks
    return ticks


# ---------------------------------------------------------------------------------------- checks


def _f(check, sev, subject, msg, sig, at=None, metric=None, limit=None, **details) -> Finding:
    return Finding(check, sev, subject, msg, at=at, metric=metric, limit=limit, signature=sig, details=details)


def check_run(run: Dict[str, Any], boxes: Sequence[Box], spec: p26.VehicleSpec, limits: Dict[str, float],
              docks: Sequence[Dict[str, Any]]) -> QReport:
    name = run["name"]
    rep = QReport("forge_quality.skiff", name)
    ticks = run.get("ticks", [])
    if not ticks:
        rep.findings.append(_f("skiff.empty", "major", name, "run has no ticks", "SK_NO_TICKS"))
        return rep
    worst_wl = (0.0, None)
    first_capture = first_latent = first_jump = first_desync = first_rider = first_hull = None
    left_water = None
    unknown_auth = set()
    foreign_auth: Dict[str, int] = {}
    tunnelled: List[Tuple[str, float]] = []
    max_vspeed = (0.0, None)
    prev = None
    loss_since = None
    runaway = None
    reverse_since = None
    reverse_start_pos = None
    wrong_way = None
    for k, tk in enumerate(ticks):
        pos = _v(tk["pos"])
        yaw = float(tk.get("yaw", 0.0))
        auth = tk.get("authority", "none")
        mounted = tk.get("mounted", True)
        if auth not in KNOWN_AUTHORITIES:
            unknown_auth.add(auth)
        if mounted and auth != "recover":
            wt = water_top(boxes, pos[0], pos[2])
            if wt is None:
                left_water = left_water or (k, pos)
            else:
                err = abs(pos[1] - (wt + spec.hover_height))
                if err > worst_wl[0]:
                    worst_wl = (err, (k, pos, wt))
                pr = p26.probe_legacy(boxes, pos, wt)
                if pr.ok and pr.surface_kind != "water" and pr.ground_y > wt + 0.01:
                    if auth == "ground_ray":
                        first_capture = first_capture or (k, pos, pr.surface, pr.ground_y)
                    else:
                        first_latent = first_latent or (k, pos, pr.surface, pr.ground_y)
            if auth not in MOUNTED_AUTHORITIES and auth != "ground_ray" and auth in KNOWN_AUTHORITIES:
                foreign_auth[auth] = foreign_auth.get(auth, 0) + 1
            blockers = p26.hull_blockers(boxes, spec, pos, yaw)
            if blockers and first_hull is None:
                first_hull = (k, pos, blockers)
            if "state_pos" in tk:
                d = math.dist(pos, _v(tk["state_pos"]))
                if d > limits["desync_tolerance"] and first_desync is None:
                    first_desync = (k, pos, d)
            if "rider_eye" in tk:
                d = math.dist(_v(tk["rider_eye"]), seat_eye(spec, pos, yaw))
                if d > limits["rider_tolerance"] and first_rider is None:
                    first_rider = (k, pos, d)
        if prev is not None and mounted and auth != "recover" and prev.get("authority") != "recover":
            ppos = _v(prev["pos"])
            dt = float(tk.get("dt") or (float(tk["t"]) - float(prev["t"])) or 1e-3)
            vs = abs(pos[1] - ppos[1]) / max(dt, 1e-4)
            if vs > max_vspeed[0]:
                max_vspeed = (vs, (k, pos, pos[1] - ppos[1]))
            if vs > limits["max_vertical_speed"] and first_jump is None:
                first_jump = (k, pos, pos[1] - ppos[1], dt)
            # tunnelling: both ends clear of a solid, the straight path between them through it
            mid_a = (ppos[0], ppos[1] - spec.hover_height + 0.5, ppos[2])
            mid_b = (pos[0], pos[1] - spec.hover_height + 0.5, pos[2])
            ends = set(p26.hull_blockers(boxes, spec, ppos, yaw)) | set(p26.hull_blockers(boxes, spec, pos, yaw))
            for b in boxes:
                if b.kind in ("solid", "walkable") and b.name not in ends and segment_hits_box(b, mid_a, mid_b):
                    tunnelled.append((b.name, float(tk["t"])))
        # controller loss
        if not tk.get("controller", True) and mounted:
            loss_since = loss_since if loss_since is not None else float(tk["t"])
            if abs(float(tk.get("speed", 0.0))) > limits["runaway_speed"] and \
                    float(tk["t"]) - loss_since > limits["runaway_seconds"] and runaway is None:
                runaway = (k, pos, float(tk["t"]) - loss_since, float(tk.get("speed", 0.0)))
        else:
            loss_since = None
        # reverse
        if float(tk.get("throttle", 0.0)) < -0.1 and mounted:
            if reverse_since is None:
                reverse_since, reverse_start_pos = float(tk["t"]), (pos, yaw)
            elif float(tk["t"]) - reverse_since > 0.75 and wrong_way is None:
                (sp, syaw) = reverse_start_pos
                f = _fwd(syaw)
                along = (pos[0] - sp[0]) * f[0] + (pos[2] - sp[2]) * f[2]
                if along > 0.2:
                    wrong_way = (k, pos, along)
        else:
            reverse_since = None
        # events
        ev = tk.get("event")
        if ev == "dismount" and "exit_point" in tk:
            wt = water_top(boxes, pos[0], pos[2])
            waterline = wt if wt is not None else pos[1] - spec.hover_height
            probs = exit_problems(boxes, _v(tk["exit_point"]), waterline, limits)
            if probs:
                rep.findings.append(_f("skiff.exit", "critical", name,
                                       "dismount puts the player somewhere they cannot stand: " + ", ".join(probs),
                                       "SK_INVALID_EXIT", at=tk["exit_point"], problems=probs, t=tk["t"]))
        if ev == "recover":
            ok_dock = None
            for d in docks:
                if d.get("id") == tk.get("recover_to") or not tk.get("recover_to"):
                    if math.dist((pos[0], 0, pos[2]), (d["position"][0], 0, d["position"][2])) <= limits["recover_radius"]:
                        ok_dock = d
            wt = water_top(boxes, pos[0], pos[2])
            afloat = wt is not None and abs(pos[1] - (wt + spec.hover_height)) <= limits["waterline_tolerance"]
            clear = not p26.hull_blockers(boxes, spec, pos, yaw)
            if not (ok_dock and afloat and clear):
                why = [w for w, bad in (("not at a dock", not ok_dock), ("not afloat", not afloat),
                                        ("hull inside geometry", not clear)) if bad]
                rep.findings.append(_f("skiff.recover", "critical", name,
                                       "dock recovery left the skiff " + ", ".join(why), "SK_DOCK_RECOVERY_FAILED",
                                       at=list(pos), t=tk["t"]))
        prev = tk

    if first_capture:
        k, pos, surf, gy = first_capture
        where = " at spawn" if k == 0 else ""
        rep.findings.append(_f("skiff.authority", "critical", name,
                               "legacy downward ray took %s (top %.2f m) as ground%s and it owned the height that frame"
                               % (surf, gy, where), "SK_OVERHEAD_CAPTURE", at=list(pos), tick=k))
    if first_latent:
        k, pos, surf, gy = first_latent
        rep.findings.append(_f("skiff.authority", "minor", name,
                               "legacy downward ray would take %s (top %.2f m) as ground here; water owned the height, "
                               "so this matters only if the legacy path runs" % (surf, gy),
                               "SK_LEGACY_PROBE_LATENT", at=list(pos), tick=k))
    for auth, n in sorted(foreign_auth.items()):
        rep.findings.append(_f("skiff.authority", "major", name,
                               "%s moved the skiff on %d tick(s): a second system is writing the vehicle's height" % (auth, n),
                               "SK_AUTHORITY_VIOLATION", authority=auth, ticks=n))
    if unknown_auth:
        rep.findings.append(_f("skiff.authority", "minor", name, "unknown authority labels: " + ", ".join(sorted(unknown_auth)),
                               "SK_AUTHORITY_UNLABELLED"))
    if left_water:
        k, pos = left_water
        rep.findings.append(_f("skiff.water", "critical", name, "mounted skiff is over no water", "SK_LEFT_WATER",
                               at=list(pos), tick=k))
    if worst_wl[0] > limits["waterline_tolerance"] and worst_wl[1]:
        k, pos, wt = worst_wl[1]
        sev = "critical" if worst_wl[0] > limits["waterline_critical"] else "major"
        rep.findings.append(_f("skiff.water", sev, name,
                               "hull is %.2f m off the waterline (water top %.2f m)" % (worst_wl[0], wt),
                               "SK_WATERLINE_LOST", at=list(pos), metric=round(worst_wl[0], 3),
                               limit=limits["waterline_tolerance"], tick=k))
    if first_jump:
        k, pos, dy, dt = first_jump
        rep.findings.append(_f("skiff.vertical", "critical", name,
                               "height changed %.2f m in one %.0f ms frame" % (dy, dt * 1000), "SK_VERTICAL_JUMP",
                               at=list(pos), metric=round(max_vspeed[0], 2), limit=limits["max_vertical_speed"], tick=k))
    if first_desync:
        k, pos, d = first_desync
        rep.findings.append(_f("skiff.state", "critical", name,
                               "transform and internal state are %.2f m apart" % d, "SK_STATE_DESYNC",
                               at=list(pos), metric=round(d, 3), limit=limits["desync_tolerance"], tick=k))
    if first_rider:
        k, pos, d = first_rider
        rep.findings.append(_f("skiff.rider", "major", name, "rider eye is %.2f m from the seat" % d,
                               "SK_RIDER_DETACHED", at=list(pos), metric=round(d, 3), limit=limits["rider_tolerance"], tick=k))
    if first_hull:
        k, pos, bl = first_hull
        rep.findings.append(_f("skiff.collision", "major", name, "hull overlaps " + ", ".join(bl),
                               "SK_HULL_PENETRATION", at=list(pos), tick=k))
    if tunnelled:
        names = sorted({n for n, _ in tunnelled})
        rep.findings.append(_f("skiff.collision", "critical", name,
                               "skiff passed through %s between two frames (first at t=%.2f s)" % (", ".join(names), tunnelled[0][1]),
                               "SK_TUNNELLED", colliders=names))
    if runaway:
        k, pos, s, spd = runaway
        rep.findings.append(_f("skiff.control", "major", name,
                               "still moving at %.1f m/s %.1f s after the controller dropped" % (spd, s),
                               "SK_CONTROLLER_LOSS_RUNAWAY", at=list(pos), tick=k))
    if wrong_way:
        k, pos, along = wrong_way
        rep.findings.append(_f("skiff.control", "major", name,
                               "reverse throttle moved the skiff %.2f m forward" % along, "SK_REVERSE_WRONG_WAY",
                               at=list(pos), tick=k))
    rep.measurements = {"ticks": len(ticks), "duration_s": ticks[-1]["t"], "worst_waterline_error": round(worst_wl[0], 3),
                        "max_vertical_speed": round(max_vspeed[0], 3)}
    return rep


def check_dt_groups(runs: Sequence[Dict[str, Any]], limits: Dict[str, float]) -> List[Finding]:
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for r in runs:
        if r.get("dt_group"):
            groups.setdefault(r["dt_group"], []).append(r)
    out = []
    for g, rs in sorted(groups.items()):
        ends = [(r["name"], _v(r["ticks"][-1]["pos"])) for r in rs if r.get("ticks")]
        worst = 0.0
        pair = None
        for i in range(len(ends)):
            for j in range(i + 1, len(ends)):
                d = math.dist(ends[i][1], ends[j][1])
                if d > worst:
                    worst, pair = d, (ends[i][0], ends[j][0])
        if worst > limits["dt_divergence"] and pair:
            out.append(_f("skiff.timestep", "major", g,
                          "same inputs end %.2f m apart at different frame times (%s vs %s)" % (worst, pair[0], pair[1]),
                          "SK_DT_SENSITIVE", metric=round(worst, 3), limit=limits["dt_divergence"]))
    return out


def run(doc: Dict[str, Any]) -> List[QReport]:
    sec = doc["skiff_runs"]
    boxes = [box_from_json(c) for c in sec.get("colliders", doc.get("colliders", []))]
    spec = p26.VehicleSpec.from_json(sec.get("vehicle", {"vehicle_id": "tide_skiff"}))
    limits = dict(DEFAULT_LIMITS)
    limits.update(sec.get("limits", {}))
    docks = sec.get("docks", [])
    reports = [check_run(r, boxes, spec, limits, docks) for r in sec.get("runs", [])]
    dt = check_dt_groups(sec.get("runs", []), limits)
    if dt:
        rep = QReport("forge_quality.skiff", "frame-time comparison")
        rep.findings.extend(dt)
        reports.append(rep)
    return reports
