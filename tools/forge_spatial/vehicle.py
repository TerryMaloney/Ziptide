"""Vehicle ground-probe simulation and vehicle spatial checks (Forge V2 category B).

Two ground policies are modelled:

``legacy``   A line-for-line model of ``VehicleRuntime.TryGroundYAt`` on main (cceb5679): a ray
             from 4 m ABOVE the vehicle, 34 m long, all layers, nearest hit wins, no step limit.
             Any collider top within 4 m over the vehicle is taken as ground, and because the
             ray origin rises with the vehicle, stacked geometry can be climbed frame by frame.

``supported`` The proposed replacement: the probe starts at the current support plus a small
             step-up allowance, rejects any surface above that allowance, rejects drops larger than
             the step-down allowance, keeps a skiff on water surfaces, and refuses a move whose hull
             volume would overlap solid geometry. One authority owns the result, so nothing else
             has to snap the transform behind its back.

``simulate_main_desync`` additionally models main's ``VehicleSafetyRuntime`` (LateUpdate, order
10000), which uses the same overhead ray, snaps the TRANSFORM back on an implausible step, but never
writes ``VehicleRuntime._state``. The rider follows ``_state`` in Update and only has its height
repaired afterwards, so the vehicle, its internal state and the rider can end up in three places.

All of this is SIMULATED evidence. It shows a mechanism is possible in code as written on GitHub;
it does not show that is what happened on the Quest. That needs the logcat tags listed in
docs/pilot26/VEHICLE_LAUNCH_ANALYSIS.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .findings import Finding
from .geometry import Box, Vec3, raycast_down, v_len, v_sub

LEGACY_RAY_UP = 4.0       # VehicleRuntime.GroundRayUp
LEGACY_RAY_DOWN = 30.0    # VehicleRuntime.GroundRayDown
SAFETY_MAX_GROUND_STEP = 1.50   # VehicleSafetyRuntime.MaximumGroundStep
SAFETY_MAX_ESCAPE = 2.50        # VehicleSafetyRuntime.MaximumVerticalEscape
SAFETY_MIN_EYE = 0.65
SAFETY_MAX_EYE = 1.95
SAFETY_RECOVERY_EYE = 1.35


@dataclass(frozen=True)
class VehicleSpec:
    vehicle_id: str
    archetype: str = "Skiff"            # Skiff | Hoverbike | DrillCrawler | Utility
    hover_height: float = 0.5           # VehicleAuthor tide_skiff Hover
    hull_size: Vec3 = (1.25, 0.9, 2.62)  # width, height, length of the ride volume (skiff)
    seat_local: Vec3 = (0.0, 0.55, -0.2)
    seated_eye_above_seat: float = 0.75
    max_step_up: float = 0.45
    max_step_down: float = 0.9
    water_only: bool = True
    air_draft: float = 0.0  # waterline to highest fitting, when supplied

    @staticmethod
    def from_json(d: dict) -> "VehicleSpec":
        return VehicleSpec(
            vehicle_id=d["vehicle_id"],
            air_draft=float(d.get("air_draft", 0.0)),
            archetype=d.get("archetype", "Skiff"),
            hover_height=float(d.get("hover_height", 0.6)),
            hull_size=tuple(d.get("hull_size", (1.25, 0.9, 2.62))),  # type: ignore[arg-type]
            seat_local=tuple(d.get("seat_local", (0.0, 0.55, -0.2))),  # type: ignore[arg-type]
            seated_eye_above_seat=float(d.get("seated_eye_above_seat", 0.75)),
            max_step_up=float(d.get("max_step_up", 0.45)),
            max_step_down=float(d.get("max_step_down", 0.9)),
            water_only=bool(d.get("water_only", d.get("archetype", "Skiff") == "Skiff")),
        )


@dataclass
class ProbeResult:
    ok: bool
    ground_y: float
    surface: Optional[str]
    surface_kind: Optional[str]
    reason: str = ""


def probe_legacy(boxes: Sequence[Box], pos: Vec3, rest_y: float, self_names: Sequence[str] = ()) -> ProbeResult:
    origin = (pos[0], pos[1] + LEGACY_RAY_UP, pos[2])
    hits = raycast_down(boxes, origin, LEGACY_RAY_UP + LEGACY_RAY_DOWN, ignore=self_names)
    for h in hits:
        return ProbeResult(True, h.point_y, h.box.name, h.box.kind)
    return ProbeResult(False, rest_y, None, None, "no_hit")


def probe_supported(boxes: Sequence[Box], spec: VehicleSpec, pos: Vec3, support_y: float,
                    self_names: Sequence[str] = ()) -> ProbeResult:
    """Proposed policy: never select a surface above support + max_step_up."""
    origin = (pos[0], support_y + spec.max_step_up + 0.01, pos[2])
    hits = raycast_down(boxes, origin, spec.max_step_up + spec.max_step_down + 0.02, ignore=self_names)
    for h in hits:
        if spec.water_only and h.box.kind != "water":
            return ProbeResult(False, support_y, h.box.name, h.box.kind, "not_water")
        return ProbeResult(True, h.point_y, h.box.name, h.box.kind)
    return ProbeResult(False, support_y, None, None, "no_support_within_step")


def hull_box(spec: VehicleSpec, pos: Vec3, yaw: float) -> Box:
    bottom = pos[1] - spec.hover_height + spec.max_step_up
    height = spec.hull_size[1] + spec.seated_eye_above_seat + 0.25
    if spec.water_only and spec.air_draft > 0:
        bottom = pos[1] - spec.hover_height + 0.03
        mast = pos[1] - spec.hover_height + spec.air_draft
        rider = pos[1] + spec.seat_local[1] + spec.seated_eye_above_seat + 0.25
        height = max(mast, rider) - bottom
    return Box("__hull", (pos[0], bottom + height * 0.5, pos[2]),
               (spec.hull_size[0], height, spec.hull_size[2]), yaw)


def hull_blockers(boxes: Sequence[Box], spec: VehicleSpec, pos: Vec3, yaw: float,
                  self_names: Sequence[str] = ()) -> List[str]:
    """Solid boxes overlapping the ride volume (hull plus seated rider), above the step band."""
    hb = hull_box(spec, pos, yaw)
    out = []
    for b in boxes:
        if b.name in self_names or b.kind not in ("solid", "walkable"):
            continue
        if b.top <= hb.bottom or b.bottom >= hb.top:
            continue
        # sample the hull footprint against the box footprint
        hx, hz = hb.size[0] * 0.5, hb.size[2] * 0.5
        r = math.radians(yaw)
        hit = False
        for fx in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for fz in (-1.0, -0.5, 0.0, 0.5, 1.0):
                lx, lz = fx * hx, fz * hz
                wx = pos[0] + lx * math.cos(r) + lz * math.sin(r)
                wz = pos[2] - lx * math.sin(r) + lz * math.cos(r)
                if b.contains_xz((wx, 0.0, wz)):
                    hit = True
                    break
            if hit:
                break
        if hit:
            out.append(b.name)
    return out


@dataclass
class Tick:
    t: float
    state: Vec3
    transform: Vec3
    rig: Vec3
    surface: Optional[str]
    event: str = ""


@dataclass
class DriveResult:
    policy: str
    ticks: List[Tick] = field(default_factory=list)

    @property
    def max_state_y(self) -> float:
        return max(t.state[1] for t in self.ticks)

    @property
    def max_transform_y(self) -> float:
        return max(t.transform[1] for t in self.ticks)

    def max_desync(self) -> float:
        return max(v_len(v_sub(t.state, t.transform)) for t in self.ticks)

    def max_rig_offset(self, spec: VehicleSpec) -> float:
        worst = 0.0
        for t in self.ticks:
            seat = (t.transform[0] + spec.seat_local[0], t.transform[1] + spec.seat_local[1],
                    t.transform[2] + spec.seat_local[2])
            worst = max(worst, math.hypot(t.rig[0] - seat[0], t.rig[2] - seat[2]))
        return worst

    def events(self, name: str) -> int:
        return sum(1 for t in self.ticks if t.event == name)


def _seat(spec: VehicleSpec, p: Vec3) -> Vec3:
    # Yaw is ignored: the fixtures drive mostly along +Z and the check measures metres, not cm.
    return (p[0] + spec.seat_local[0], p[1] + spec.seat_local[1], p[2] + spec.seat_local[2])


def _advance(p: Vec3, target: Vec3, step: float) -> Tuple[Vec3, float]:
    dx, dz = target[0] - p[0], target[2] - p[2]
    d = math.hypot(dx, dz)
    yaw = math.degrees(math.atan2(dx, dz)) if d > 1e-6 else 0.0
    if d <= step:
        return (target[0], p[1], target[2]), yaw
    return (p[0] + dx / d * step, p[1], p[2] + dz / d * step), yaw


def simulate_main_desync(boxes: Sequence[Box], spec: VehicleSpec, start: Vec3,
                         waypoints: Sequence[Vec3], speed: float = 6.0, dt: float = 1 / 72,
                         seconds: float = 12.0, self_names: Sequence[str] = ()) -> DriveResult:
    """VehicleRuntime (legacy probe, owns _state) + VehicleSafetyRuntime (snaps transform only)."""
    res = DriveResult("main_legacy_plus_safety")
    state = start
    transform = start
    rest_y = start[1]
    first = probe_legacy(boxes, transform, rest_y, self_names)
    last_safe = transform
    last_safe_ground = first.ground_y if first.ok else rest_y
    wp = 0
    t = 0.0
    rig = _seat(spec, start)
    while t < seconds and wp < len(waypoints):
        # --- VehicleRuntime.Update ---
        proposed, _ = _advance(state, waypoints[wp], speed * dt)
        if math.hypot(proposed[0] - waypoints[wp][0], proposed[2] - waypoints[wp][2]) < 1e-3:
            wp += 1
        g = probe_legacy(boxes, proposed, rest_y, self_names)
        event = ""
        if g.ok:
            state = (proposed[0], g.ground_y + spec.hover_height, proposed[2])
        else:
            state = transform  # _state.position = transform.position
            event = "VEHICLE_EDGE_BLOCK"
        transform = state
        rig = _seat(spec, transform)
        # --- VehicleSafetyRuntime.LateUpdate ---
        s = probe_legacy(boxes, transform, rest_y, self_names)
        if s.ok:
            clearance = transform[1] - s.ground_y
            plausible = (-0.25 <= clearance <= SAFETY_MAX_ESCAPE
                         and abs(s.ground_y - last_safe_ground) <= SAFETY_MAX_GROUND_STEP
                         and abs(transform[1] - last_safe[1]) <= SAFETY_MAX_ESCAPE)
            if plausible:
                last_safe, last_safe_ground = transform, s.ground_y
            else:
                transform = last_safe
                event = "VEHICLE_VERTICAL_ESCAPE_RECOVER"
        # RepairMountedEyeHeight: only the rig's Y, measured against the (possibly snapped) transform
        eye = rig[1] + spec.seated_eye_above_seat - transform[1]
        if not (SAFETY_MIN_EYE <= eye <= SAFETY_MAX_EYE):
            rig = (rig[0], rig[1] + (SAFETY_RECOVERY_EYE - eye), rig[2])
        res.ticks.append(Tick(t, state, transform, rig, g.surface, event))
        t += dt
    return res


def simulate_legacy_only(boxes: Sequence[Box], spec: VehicleSpec, start: Vec3,
                         waypoints: Sequence[Vec3], speed: float = 6.0, dt: float = 1 / 72,
                         seconds: float = 12.0, self_names: Sequence[str] = ()) -> DriveResult:
    """VehicleRuntime alone, as when the safety component is missing or disabled."""
    res = DriveResult("legacy_only")
    state = start
    rest_y = start[1]
    wp = 0
    t = 0.0
    while t < seconds and wp < len(waypoints):
        proposed, _ = _advance(state, waypoints[wp], speed * dt)
        if math.hypot(proposed[0] - waypoints[wp][0], proposed[2] - waypoints[wp][2]) < 1e-3:
            wp += 1
        g = probe_legacy(boxes, proposed, rest_y, self_names)
        event = ""
        if g.ok:
            state = (proposed[0], g.ground_y + spec.hover_height, proposed[2])
        else:
            event = "VEHICLE_EDGE_BLOCK"
        rig = _seat(spec, state)
        res.ticks.append(Tick(t, state, state, rig, g.surface, event))
        t += dt
    return res


def simulate_supported(boxes: Sequence[Box], spec: VehicleSpec, start: Vec3,
                       waypoints: Sequence[Vec3], speed: float = 6.0, dt: float = 1 / 72,
                       seconds: float = 12.0, self_names: Sequence[str] = ()) -> DriveResult:
    res = DriveResult("supported")
    first = probe_supported(boxes, spec, start, start[1] - spec.hover_height, self_names)
    support = first.ground_y if first.ok else start[1] - spec.hover_height
    state = start
    wp = 0
    t = 0.0
    while t < seconds and wp < len(waypoints):
        proposed, yaw = _advance(state, waypoints[wp], speed * dt)
        if math.hypot(proposed[0] - waypoints[wp][0], proposed[2] - waypoints[wp][2]) < 1e-3:
            wp += 1
        event = ""
        g = probe_supported(boxes, spec, proposed, support, self_names)
        blockers = hull_blockers(boxes, spec, (proposed[0], support + spec.hover_height, proposed[2]), yaw, self_names)
        if g.ok and not blockers:
            support = g.ground_y
            state = (proposed[0], support + spec.hover_height, proposed[2])
        else:
            event = "VEHICLE_BLOCKED_" + (g.reason.upper() if not g.ok else "HULL")
        rig = _seat(spec, state)
        res.ticks.append(Tick(t, state, state, rig, g.surface, event))
        t += dt
    return res


# ── Checks ──────────────────────────────────────────────────────────────────────────────────────

def check_drive(result: DriveResult, spec: VehicleSpec, dt: float = 1 / 72,
                max_rig_jump: float = 0.5) -> List[Finding]:
    """Findings for one simulated or recorded drive (recorded drives use the same tick schema)."""
    out: List[Finding] = []
    prev: Optional[Tick] = None
    worst_jump, worst_at = 0.0, None
    worst_cam, cam_at = 0.0, None
    for tk in result.ticks:
        if prev is not None:
            dy = abs(tk.state[1] - prev.state[1])
            if dy > worst_jump:
                worst_jump, worst_at = dy, tk.state
            cam = v_len(v_sub(tk.rig, prev.rig))
            if cam > worst_cam:
                worst_cam, cam_at = cam, tk.rig
        prev = tk
    if worst_jump > spec.max_step_up + 1e-6:
        out.append(Finding("vehicle.vertical_step", "critical", spec.vehicle_id,
                           "vehicle height changed by %.2f m in one tick (allowed %.2f)" % (worst_jump, spec.max_step_up),
                           worst_at, worst_jump, spec.max_step_up, "VEHICLE_OVERHEAD_GROUND_RATCHET"))
    if worst_cam > max_rig_jump:
        out.append(Finding("vehicle.camera_displacement", "critical", spec.vehicle_id,
                           "rider camera moved %.2f m in one tick" % worst_cam, cam_at, worst_cam, max_rig_jump,
                           "VEHICLE_CAMERA_TELEPORT"))
    start_y = result.ticks[0].state[1] if result.ticks else 0.0
    climb = result.max_state_y - start_y if result.ticks else 0.0
    if climb > 2.0:
        out.append(Finding("vehicle.cumulative_climb", "critical", spec.vehicle_id,
                           "vehicle state climbed %.1f m above its start" % climb, None, climb, 2.0,
                           "VEHICLE_OVERHEAD_GROUND_RATCHET"))
    if spec.water_only:
        dry = [tk for tk in result.ticks if tk.surface is not None and not tk.surface.startswith("water")
               and "Canal" not in tk.surface and "River" not in tk.surface and tk.event == ""]
        if dry:
            out.append(Finding("vehicle.surface_selection", "major", spec.vehicle_id,
                               "water-only vehicle took ground from %d non-water surface(s), e.g. %s"
                               % (len({d.surface for d in dry}), dry[0].surface), dry[0].state,
                               signature="VEHICLE_WATER_LOCK_BYPASSED",
                               details={"surfaces": sorted({str(d.surface) for d in dry})[:12]}))
    desync = result.max_desync()
    if desync > 0.25:
        out.append(Finding("vehicle.authority_desync", "critical", spec.vehicle_id,
                           "vehicle internal state and transform diverged by %.1f m; two components own position"
                           % desync, None, desync, 0.25, "VEHICLE_DUAL_POSITION_AUTHORITY"))
    rig_off = result.max_rig_offset(spec)
    if rig_off > 0.5:
        out.append(Finding("vehicle.rider_detached", "critical", spec.vehicle_id,
                           "rider was %.1f m (horizontal) from the seat of the vehicle shown" % rig_off,
                           None, rig_off, 0.5, "VEHICLE_RIDER_DETACHED"))
    return out


def check_overhead_clearance(boxes: Sequence[Box], spec: VehicleSpec, route: Sequence[Vec3],
                             step: float = 0.5, self_names: Sequence[str] = ()) -> List[Finding]:
    """Bridge/canal clearance: no solid may sit over the ride volume along an authored route."""
    out: List[Finding] = []
    seen = set()
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[2] - a[2]) / step)))
        yaw = math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))
        for k in range(n + 1):
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
            for name in hull_blockers(boxes, spec, p, yaw, self_names):
                if name in seen:
                    continue
                seen.add(name)
                out.append(Finding("vehicle.route_clearance", "major", spec.vehicle_id,
                                   "%s intrudes on the ride volume along the authored route" % name, p,
                                   signature="VEHICLE_ROUTE_OBSTRUCTED", details={"blocker": name}))
    # Overhead ground hazard: any collider top in (hull top, hull top + legacy window] over the route.
    for i in range(len(route)):
        p = route[i]
        lo, hi = p[1] - spec.hover_height + spec.max_step_up, p[1] + LEGACY_RAY_UP
        for bx in boxes:
            if bx.kind not in ("solid", "walkable") or bx.name in self_names or bx.name in seen:
                continue
            if bx.contains_xz(p) and lo < bx.top <= hi:
                seen.add(bx.name)
                out.append(Finding("vehicle.overhead_ground_hazard", "major", spec.vehicle_id,
                                   "%s top (%.2f m) sits inside the legacy 4 m probe window above the route; "
                                   "the legacy probe would take it as ground" % (bx.name, bx.top), p,
                                   bx.top - p[1], 0.0, "VEHICLE_OVERHEAD_GROUND_RATCHET"))
    return out


def find_dismount(boxes: Sequence[Box], pos: Vec3, yaw: float, self_names: Sequence[str] = ()) -> Optional[Vec3]:
    """Model of VehicleRuntime.TryFindSafeDismount (±1.6 m sideways, ±1.8 m fore/aft, 2 m up, 8 m down)."""
    r = math.radians(yaw)
    right = (math.cos(r), 0.0, -math.sin(r))
    fwd = (math.sin(r), 0.0, math.cos(r))
    for off in ((-right[0] * 1.6, -right[2] * 1.6), (right[0] * 1.6, right[2] * 1.6),
                (-fwd[0] * 1.8, -fwd[2] * 1.8), (fwd[0] * 1.8, fwd[2] * 1.8)):
        o = (pos[0] + off[0], pos[1] + 2.0, pos[2] + off[1])
        for h in raycast_down(boxes, o, 8.0, ignore=self_names):
            if h.box.kind == "water":
                continue
            return (o[0], h.point_y + 0.1, o[2])
    return None


def check_stranded(boxes: Sequence[Box], spec: VehicleSpec, pos: Vec3, ground_level: float,
                   recovery_points: Sequence[Vec3] = (), self_names: Sequence[str] = ()) -> List[Finding]:
    """A rider is stranded when they cannot step off, or can only step off onto unreachable height."""
    out: List[Finding] = []
    d = find_dismount(boxes, pos, 0.0, self_names)
    if d is None:
        out.append(Finding("vehicle.dismount_ground", "critical", spec.vehicle_id,
                           "no safe dismount ground around the vehicle", pos, signature="VEHICLE_STRANDED"))
    elif d[1] - ground_level > 2.5 and not recovery_points:
        out.append(Finding("vehicle.stranded_height", "critical", spec.vehicle_id,
                           "dismount lands %.1f m above the street with no recovery route authored" % (d[1] - ground_level),
                           d, d[1] - ground_level, 2.5, "VEHICLE_STRANDED"))
    if not recovery_points:
        out.append(Finding("vehicle.recovery_route", "major", spec.vehicle_id,
                           "scene export declares no vehicle recovery point (call-back/reset anchor)",
                           signature="VEHICLE_NO_RECOVERY"))
    return out


def check_mount_and_controls(spec: VehicleSpec, vehicle_pos: Vec3, mount_point: Vec3,
                             standing_points: Sequence[Vec3], controls: Dict[str, Vec3],
                             standing_reach: float = 0.85, seated_reach: float = 0.70) -> List[Finding]:
    out: List[Finding] = []
    if standing_points:
        best = min(math.hypot(mount_point[0] - s[0], mount_point[2] - s[2]) for s in standing_points)
        heights_ok = any(0.5 <= mount_point[1] - s[1] <= 1.6 for s in standing_points)
        if best > standing_reach or not heights_ok:
            out.append(Finding("vehicle.mount_access", "major", spec.vehicle_id,
                               "mount grip is %.2f m from the nearest standing spot" % best, mount_point,
                               best, standing_reach, "VEHICLE_MOUNT_UNREACHABLE"))
    else:
        out.append(Finding("vehicle.mount_access", "major", spec.vehicle_id,
                           "no walkable standing spot recorded beside the mount grip", mount_point,
                           signature="VEHICLE_MOUNT_UNREACHABLE"))
    seat = (vehicle_pos[0] + spec.seat_local[0], vehicle_pos[1] + spec.seat_local[1], vehicle_pos[2] + spec.seat_local[2])
    shoulder = (seat[0], seat[1] + spec.seated_eye_above_seat - 0.2, seat[2])
    for name, p in controls.items():
        d = v_len(v_sub(p, shoulder))
        if d > seated_reach:
            out.append(Finding("vehicle.control_reach", "major", spec.vehicle_id,
                               "%s is %.2f m from the seated shoulder" % (name, d), p, d, seated_reach,
                               "SEAT_CONTROL_MISALIGNED"))
    return out
