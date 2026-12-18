"""Human-scale spatial validation (Pilot 27, priority 1).

Two separate questions are asked of every door, corridor, stair, ramp, gate, control, turning
space, moving door and climb crest:

1. Does it meet the Forge comfort rule for its classification? (profile-independent)
2. Does each configured body fit and reach, in its posture and with its equipment?

The comfort rules are the current Forge numbers (doors 1.2 x 2.2 m, corridors 2.5 m, stairs 1.0 m at
hand height, route headroom 2.10 m). Small vehicle gates and outdoor spaces have their own rule
sets, configured separately; their defaults are marked provisional until Terry or GPT sets them.

Body profiles are configurable. The defaults below are round planning numbers for a child, short,
average and tall adult, not measurements of any person; override them per document with
``player_profiles``. Geometry is measured from the document's colliders where a value is not
given directly, so an editor export can be checked without anyone typing widths.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .common import (Box, Finding, QReport, box_from_json, lateral_clearance, ray_box_distance, segment_hits_box,
                     solids, vertical_clearance)

# --------------------------------------------------------------------------------------- profiles


@dataclass
class Profile:
    id: str
    stature: float
    eye_height: float
    shoulder_height: float
    shoulder_width: float
    body_depth: float
    arm_reach: float              # shoulder joint to grip centre
    posture: str = "standing"     # standing | seated | leaning
    seated_eye_height: float = 0.0
    seated_shoulder_height: float = 0.0
    lean_offset: float = 0.0      # lateral shoulder shift available when leaning
    helmet: float = 0.0           # added to stature
    backpack_depth: float = 0.0
    backpack_top: float = 0.0     # how far a pack rises above the shoulders (0 = below)
    suit_width: float = 0.0       # added to shoulder width (suit, pads, holstered gear)
    provisional: bool = True

    @property
    def body_width(self) -> float:
        return self.shoulder_width + self.suit_width

    @property
    def total_depth(self) -> float:
        return self.body_depth + self.backpack_depth

    @property
    def head_top(self) -> float:
        if self.posture == "seated":
            return self.seated_eye_height + (self.stature - self.eye_height) + self.helmet
        return max(self.stature + self.helmet, self.shoulder_height + self.backpack_top)

    @property
    def shoulder_y(self) -> float:
        return self.seated_shoulder_height if self.posture == "seated" else self.shoulder_height

    @property
    def eye_y(self) -> float:
        return self.seated_eye_height if self.posture == "seated" else self.eye_height

    @property
    def turning_radius(self) -> float:
        """Radius of the circle the body sweeps when turning in place, pack included."""
        return math.hypot(self.body_width * 0.5, self.body_depth * 0.5 + self.backpack_depth)

    @staticmethod
    def from_json(d: Dict[str, Any]) -> "Profile":
        return Profile(**{k: d[k] for k in Profile.__dataclass_fields__ if k in d})


def _p(**kw) -> Profile:
    return Profile(**kw)


DEFAULT_PROFILES: Dict[str, Profile] = {
    "child": _p(id="child", stature=1.25, eye_height=1.14, shoulder_height=1.00, shoulder_width=0.32,
                body_depth=0.20, arm_reach=0.52, seated_eye_height=0.98, seated_shoulder_height=0.83),
    "short_adult": _p(id="short_adult", stature=1.52, eye_height=1.41, shoulder_height=1.24, shoulder_width=0.40,
                      body_depth=0.25, arm_reach=0.63, seated_eye_height=1.13, seated_shoulder_height=0.96),
    "average_adult": _p(id="average_adult", stature=1.75, eye_height=1.63, shoulder_height=1.44,
                        shoulder_width=0.48, body_depth=0.28, arm_reach=0.72, seated_eye_height=1.22,
                        seated_shoulder_height=1.03),
    "tall_adult": _p(id="tall_adult", stature=1.95, eye_height=1.82, shoulder_height=1.61, shoulder_width=0.53,
                     body_depth=0.31, arm_reach=0.80, seated_eye_height=1.31, seated_shoulder_height=1.11),
    "tall_adult_equipped": _p(id="tall_adult_equipped", stature=1.95, eye_height=1.82, shoulder_height=1.61,
                              shoulder_width=0.53, body_depth=0.31, arm_reach=0.80, seated_eye_height=1.31,
                              seated_shoulder_height=1.11, helmet=0.06, backpack_depth=0.30, backpack_top=0.40,
                              suit_width=0.12),
    "seated_player": _p(id="seated_player", stature=1.75, eye_height=1.63, shoulder_height=1.44,
                        shoulder_width=0.48, body_depth=0.28, arm_reach=0.72, posture="seated",
                        seated_eye_height=1.22, seated_shoulder_height=1.03),
    "standing_player": _p(id="standing_player", stature=1.75, eye_height=1.63, shoulder_height=1.44,
                          shoulder_width=0.48, body_depth=0.28, arm_reach=0.72),
    "leaning_player": _p(id="leaning_player", stature=1.75, eye_height=1.63, shoulder_height=1.44,
                         shoulder_width=0.48, body_depth=0.28, arm_reach=0.72, posture="leaning", lean_offset=0.30),
}
WALKING_PROFILES = ("child", "short_adult", "average_adult", "tall_adult", "tall_adult_equipped", "standing_player",
                    "leaning_player")

# --------------------------------------------------------------------------------------- rules

FORGE_RULES: Dict[str, Dict[str, Any]] = {
    # Current Forge comfort rules (Pilot 27 brief). Not provisional.
    "interior": {"door_width": 1.2, "door_height": 2.2, "corridor_width": 2.5, "stair_width_hand": 1.0,
                 "route_headroom": 2.10, "turning_diameter": 1.5, "ramp_max_deg": 10.0,
                 "ramp_transition_max_deg": 6.0, "landing_min": 1.2, "provisional": False},
    # Separate rule sets; defaults are placeholders until Terry or GPT sets them.
    "small_vehicle_gate": {"door_width": 0.9, "door_height": 2.0, "corridor_width": 1.2, "stair_width_hand": 0.8,
                           "route_headroom": 2.0, "turning_diameter": 1.2, "ramp_max_deg": 12.0,
                           "ramp_transition_max_deg": 8.0, "landing_min": 1.0, "provisional": True},
    "outdoor": {"door_width": 1.5, "door_height": 2.5, "corridor_width": 3.0, "stair_width_hand": 1.2,
                "route_headroom": 2.5, "turning_diameter": 2.0, "ramp_max_deg": 12.0,
                "ramp_transition_max_deg": 6.0, "landing_min": 1.5, "provisional": True},
}
UNCERTAINTY = [
    "body profiles are planning defaults, not measurements of Terry, his kids or any player",
    "players crouch, duck and lean further than the profiles assume; a pass is the comfortable case",
    "colliders stand in for visible geometry; a mesh that sticks out past its collider is not seen here",
]
BODY_MARGIN = 0.10          # sway each side while walking in VR
HEAD_MARGIN = 0.10          # head bob above the stature
CONTROL_MIN_HEIGHT = 0.40   # below this a standing player has to kneel


def _rules(doc_rules: Dict[str, Any], classification: str) -> Dict[str, Any]:
    base = copy.deepcopy(FORGE_RULES.get(classification) or FORGE_RULES["interior"])
    base.update((doc_rules or {}).get(classification, {}))
    return base


def _v(x) -> Tuple[float, float, float]:
    return (float(x[0]), float(x[1]), float(x[2]))


def _fwd(yaw: float) -> Tuple[float, float, float]:
    r = math.radians(yaw)
    return (math.sin(r), 0.0, math.cos(r))


# --------------------------------------------------------------------------------------- checks


def _measured_width(boxes: Sequence[Box], point, forward, heights: Sequence[float]) -> Tuple[float, float]:
    """Narrowest left+right free width over the given heights above ``point``; and that height."""
    best, at = math.inf, 0.0
    for h in heights:
        p = (point[0], point[1] + h, point[2])
        left, right = lateral_clearance(boxes, p, forward)
        if left + right < best:
            best, at = left + right, h
    return best, at


def _body_heights(profiles: Sequence[Profile]) -> List[float]:
    hs = {0.3, 1.0}
    for p in profiles:
        hs.add(round(min(p.shoulder_y, p.head_top - 0.15), 2))
        hs.add(round(p.head_top - 0.05, 2))
    return sorted(hs)


def check_opening(o: Dict[str, Any], kind: str, boxes, rules_cfg, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    """Doors and boarding gates: clear width and height against the rule and every body."""
    fs: List[Finding] = []
    cls = o.get("classification", "interior" if kind == "door" else "small_vehicle_gate")
    rule = _rules(rules_cfg, cls)
    centre = _v(o["center"])
    fwd = _fwd(float(o.get("yaw", 0.0)))
    if "clear_width" in o:
        width, src_w = float(o["clear_width"]), "measured"
    else:
        width, _ = _measured_width(boxes, centre, fwd, _body_heights(profiles))
        src_w = "from colliders"
    if "clear_height" in o:
        height, src_h = float(o["clear_height"]), "measured"
    else:
        height = vertical_clearance(boxes, (centre[0], centre[1] + 0.05, centre[2])) + 0.05
        src_h = "from colliders"
    m = {"classification": cls, "clear_width": round(width, 3), "clear_height": round(height, 3),
         "width_source": src_w, "height_source": src_h, "rule_provisional": bool(rule.get("provisional"))}
    sev = "minor" if rule.get("provisional") else "major"
    if width + 1e-6 < rule["door_width"]:
        fs.append(Finding("hs.%s_width" % kind, sev, o["id"],
                          "%s clear width %.2f m is under the %s rule %.2f m%s" % (
                              kind, width, cls, rule["door_width"], " (provisional rule)" if rule.get("provisional") else ""),
                          at=centre, metric=width, limit=rule["door_width"], signature="HS_OPENING_NARROW"))
    if height + 1e-6 < rule["door_height"]:
        fs.append(Finding("hs.%s_height" % kind, sev, o["id"],
                          "%s clear height %.2f m is under the %s rule %.2f m" % (kind, height, cls, rule["door_height"]),
                          at=centre, metric=height, limit=rule["door_height"], signature="HS_OPENING_LOW"))
    for p in profiles:
        if p.posture == "seated":
            continue
        need_w = p.body_width + 2 * BODY_MARGIN * 0.5   # passing a door, sway is smaller than in a corridor
        need_h = p.head_top + HEAD_MARGIN * 0.5
        if width < need_w or height < need_h:
            fs.append(Finding("hs.body_fit_opening", "critical", o["id"],
                              "%s does not fit through %s: needs %.2f x %.2f m, has %.2f x %.2f m" % (
                                  p.id, kind, need_w, need_h, width, height),
                              at=centre, metric=min(width - need_w, height - need_h), limit=0.0,
                              signature="HS_BODY_BLOCKED", details={"profile": p.id}))
    return fs, m


def check_corridor(c: Dict[str, Any], boxes, rules_cfg, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    fs: List[Finding] = []
    cls = c.get("classification", "interior")
    rule = _rules(rules_cfg, cls)
    pts = [_v(p) for p in c["path"]]
    step = float(c.get("sample_step", 0.5))
    heights = _body_heights(profiles)
    narrowest, low = (math.inf, None, 0.0), (math.inf, None)
    worst_equipment = (math.inf, None, None)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        length = math.sqrt(sum(x * x for x in seg)) or 1e-9
        fwd = (seg[0] / length, 0.0, seg[2] / length)
        n = max(1, int(math.ceil(length / step)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / n
            p = (a[0] + seg[0] * t, a[1] + seg[1] * t, a[2] + seg[2] * t)
            head = vertical_clearance(boxes, (p[0], p[1] + 0.05, p[2])) + 0.05
            if head < low[0]:
                low = (head, p)
            # Width is measured only below the local ceiling: a beam is a headroom defect, not a
            # zero-width corridor.
            w, h_at = _measured_width(boxes, p, fwd, [h for h in heights if h < head - 0.02] or [0.3])
            if w < narrowest[0]:
                narrowest = (w, p, h_at)
            for prof in profiles:
                if prof.posture == "seated":
                    continue
                # Equipment interference: the widened, packed body against the walls at its own heights.
                band = [h for h in (round(prof.shoulder_y, 2), round(max(0.3, prof.shoulder_y - 0.4), 2)) if h < head - 0.02]
                if not band:
                    continue
                wb, _ = _measured_width(boxes, p, fwd, band)
                slack = wb - (prof.body_width + 2 * BODY_MARGIN)
                if slack < worst_equipment[0]:
                    worst_equipment = (slack, prof, p)
    width, at, h_at = narrowest
    m = {"classification": cls, "min_clear_width": round(width, 3), "min_width_at_height": h_at,
         "min_headroom": round(low[0], 3), "rule_provisional": bool(rule.get("provisional"))}
    sev = "minor" if rule.get("provisional") else "major"
    if width + 1e-6 < rule["corridor_width"]:
        fs.append(Finding("hs.corridor_width", sev, c["id"],
                          "corridor narrows to %.2f m (at %.2f m above the floor); %s rule is %.2f m" % (
                              width, h_at, cls, rule["corridor_width"]),
                          at=at, metric=width, limit=rule["corridor_width"], signature="HS_CORRIDOR_NARROW"))
    if low[0] + 1e-6 < rule["route_headroom"]:
        fs.append(Finding("hs.route_headroom", sev, c["id"],
                          "headroom drops to %.2f m; %s rule is %.2f m" % (low[0], cls, rule["route_headroom"]),
                          at=low[1], metric=low[0], limit=rule["route_headroom"], signature="HS_HEADROOM_LOW"))
    for prof in profiles:
        if prof.posture != "seated" and low[0] < prof.head_top + HEAD_MARGIN:
            fs.append(Finding("hs.head_strike", "critical", c["id"],
                              "%s head (%.2f m with helmet/pack) strikes at %.2f m headroom" % (
                                  prof.id, prof.head_top, low[0]),
                              at=low[1], metric=low[0] - prof.head_top, limit=HEAD_MARGIN,
                              signature="HS_HEAD_STRIKE", details={"profile": prof.id}))
    slack, prof, p = worst_equipment
    if prof is not None and slack < 0:
        fs.append(Finding("hs.equipment_interference", "critical" if slack < -BODY_MARGIN else "major", c["id"],
                          "%s (width %.2f m with suit) has %.2f m less than walking room at shoulder height" % (
                              prof.id, prof.body_width, -slack),
                          at=p, metric=slack, limit=0.0, signature="HS_EQUIPMENT_INTERFERENCE",
                          details={"profile": prof.id}))
    m["worst_body_slack"] = round(slack, 3) if prof else None
    return fs, m


def check_stairs(s: Dict[str, Any], boxes, rules_cfg, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    fs: List[Finding] = []
    cls = s.get("classification", "interior")
    rule = _rules(rules_cfg, cls)
    bot, top = _v(s["bottom"]), _v(s["top"])
    hand = float(s.get("hand_height", 0.9))
    run = math.hypot(top[0] - bot[0], top[2] - bot[2]) or 1e-9
    fwd = ((top[0] - bot[0]) / run, 0.0, (top[2] - bot[2]) / run)
    pitch = math.degrees(math.atan2(top[1] - bot[1], run))
    min_w, min_w_at, min_head, min_head_at = math.inf, None, math.inf, None
    n = max(2, int(math.ceil(run / 0.25)))
    for k in range(n + 1):
        t = k / n
        p = (bot[0] + (top[0] - bot[0]) * t, bot[1] + (top[1] - bot[1]) * t, bot[2] + (top[2] - bot[2]) * t)
        if "width_at_hand" in s:
            w = float(s["width_at_hand"])
        else:
            w, _ = _measured_width(boxes, p, fwd, [hand])
        if w < min_w:
            min_w, min_w_at = w, p
        head = vertical_clearance(boxes, (p[0], p[1] + 0.05, p[2])) + 0.05
        if head < min_head:
            min_head, min_head_at = head, p
    m = {"pitch_deg": round(pitch, 1), "min_width_at_hand": round(min_w, 3), "min_head_clearance": round(min_head, 3)}
    sev = "minor" if rule.get("provisional") else "major"
    if min_w + 1e-6 < rule["stair_width_hand"]:
        fs.append(Finding("hs.stair_width", sev, s["id"],
                          "stair is %.2f m wide at hand height %.2f m; rule %.2f m" % (min_w, hand, rule["stair_width_hand"]),
                          at=min_w_at, metric=min_w, limit=rule["stair_width_hand"], signature="HS_STAIR_NARROW"))
    if min_head + 1e-6 < rule["route_headroom"]:
        fs.append(Finding("hs.stair_headroom", sev, s["id"],
                          "head clearance above the nosing line drops to %.2f m; rule %.2f m" % (min_head, rule["route_headroom"]),
                          at=min_head_at, metric=min_head, limit=rule["route_headroom"], signature="HS_HEADROOM_LOW"))
    for prof in profiles:
        if prof.posture != "seated" and min_head < prof.head_top + HEAD_MARGIN:
            fs.append(Finding("hs.head_strike", "critical", s["id"],
                              "%s strikes the soffit on the stair (%.2f m clearance)" % (prof.id, min_head),
                              at=min_head_at, metric=min_head - prof.head_top, limit=HEAD_MARGIN,
                              signature="HS_HEAD_STRIKE", details={"profile": prof.id}))
    return fs, m


def check_ramp(r: Dict[str, Any], boxes, rules_cfg, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    fs: List[Finding] = []
    cls = r.get("classification", "interior")
    rule = _rules(rules_cfg, cls)
    pts = [_v(p) for p in r["path"]]
    slopes, lengths = [], []
    for a, b in zip(pts, pts[1:]):
        run = math.hypot(b[0] - a[0], b[2] - a[2])
        lengths.append(math.hypot(run, b[1] - a[1]))
        slopes.append(math.degrees(math.atan2(b[1] - a[1], run or 1e-9)))
    steepest = max((abs(x) for x in slopes), default=0.0)
    m = {"segment_slopes_deg": [round(x, 1) for x in slopes], "segment_lengths": [round(x, 2) for x in lengths]}
    sev = "minor" if rule.get("provisional") else "major"
    if steepest > rule["ramp_max_deg"] + 1e-6:
        i = max(range(len(slopes)), key=lambda j: abs(slopes[j]))
        fs.append(Finding("hs.ramp_slope", sev, r["id"], "ramp segment %d is %.1f deg; rule %.1f deg" % (
            i, steepest, rule["ramp_max_deg"]), at=pts[i], metric=steepest, limit=rule["ramp_max_deg"],
            signature="HS_RAMP_STEEP"))
    for i in range(1, len(slopes)):
        change = abs(slopes[i] - slopes[i - 1])
        if change > rule["ramp_transition_max_deg"] + 1e-6:
            fs.append(Finding("hs.ramp_transition", sev, r["id"],
                              "slope changes by %.1f deg at vertex %d without a transition (rule %.1f deg)" % (
                                  change, i, rule["ramp_transition_max_deg"]),
                              at=pts[i], metric=change, limit=rule["ramp_transition_max_deg"],
                              signature="HS_RAMP_ABRUPT_TRANSITION"))
    for end, idx in (("bottom", 0), ("top", len(slopes) - 1)):
        if not slopes:
            break
        flat = abs(slopes[idx]) <= 2.0
        if not flat or lengths[idx] + 1e-6 < rule["landing_min"]:
            fs.append(Finding("hs.ramp_landing", sev, r["id"],
                              "no %.1f m level landing at the %s of the ramp" % (rule["landing_min"], end),
                              at=pts[0] if idx == 0 else pts[-1], metric=lengths[idx] if flat else 0.0,
                              limit=rule["landing_min"], signature="HS_RAMP_NO_LANDING"))
    min_head = math.inf
    at = None
    for p in pts:
        head = vertical_clearance(boxes, (p[0], p[1] + 0.05, p[2])) + 0.05
        if head < min_head:
            min_head, at = head, p
    m["min_headroom"] = round(min_head, 3)
    if min_head + 1e-6 < rule["route_headroom"]:
        fs.append(Finding("hs.ramp_headroom", sev, r["id"], "headroom over the ramp drops to %.2f m" % min_head,
                          at=at, metric=min_head, limit=rule["route_headroom"], signature="HS_HEADROOM_LOW"))
    return fs, m


def _shoulders(prof: Profile, stand: Tuple[float, float, float], facing: Tuple[float, float, float]):
    right = (facing[2], 0.0, -facing[0])
    y = stand[1] + prof.shoulder_y
    half = prof.shoulder_width * 0.5
    return {"left": (stand[0] - right[0] * half, y, stand[2] - right[2] * half),
            "right": (stand[0] + right[0] * half, y, stand[2] + right[2] * half)}


def _dist(a, b) -> float:
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def check_control(ctl: Dict[str, Any], boxes, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    """Reach with each hand, lean needed, and whether geometry hides or blocks the control."""
    fs: List[Finding] = []
    pos = _v(ctl["position"])
    hands_needed = ctl.get("hands", "either")
    max_lean = float(ctl.get("max_lean", 0.30))
    ignore = tuple(ctl.get("own_colliders", ()))
    blockers = [b for b in solids(boxes, ignore)]
    m: Dict[str, Any] = {}
    for op in ctl.get("operator_points", []):
        stand = _v(op["position"])
        facing_raw = (pos[0] - stand[0], 0.0, pos[2] - stand[2])
        n = math.hypot(facing_raw[0], facing_raw[2]) or 1.0
        facing = (facing_raw[0] / n, 0.0, facing_raw[2] / n)
        posture = op.get("posture", "standing")
        for prof in profiles:
            if (posture == "seated") != (prof.posture == "seated"):
                continue
            sh = _shoulders(prof, stand, facing)
            d = {h: _dist(sh[h], pos) for h in sh}
            reach = prof.arm_reach
            lean = prof.lean_offset if prof.posture == "leaning" else max_lean
            usable = {h: d[h] <= reach for h in d}
            usable_lean = {h: d[h] <= reach + lean for h in d}
            key = "%s@%s" % (prof.id, op.get("id", "op"))
            m[key] = {h: round(d[h] - reach, 3) for h in d}
            need = ["left", "right"] if hands_needed == "both" else (
                [hands_needed] if hands_needed in ("left", "right") else None)
            ok = all(usable[h] for h in need) if need else any(usable.values())
            ok_lean = all(usable_lean[h] for h in need) if need else any(usable_lean.values())
            if not ok_lean:
                fs.append(Finding("hs.control_unreachable", "critical" if prof.id != "child" else "major", ctl["id"],
                                  "%s cannot reach %s from %s (%s hand short by %.2f m even leaning %.2f m)" % (
                                      prof.id, ctl["id"], op.get("id", "operator point"),
                                      min(d, key=d.get), min(d.values()) - reach - lean, lean),
                                  at=pos, metric=min(d.values()) - reach, limit=lean,
                                  signature="HS_CONTROL_UNREACHABLE", details={"profile": prof.id}))
            elif not ok:
                fs.append(Finding("hs.control_needs_lean", "minor", ctl["id"],
                                  "%s must lean to reach %s" % (prof.id, ctl["id"]), at=pos,
                                  metric=min(d.values()) - reach, limit=0.0, signature="HS_CONTROL_LEAN",
                                  details={"profile": prof.id}))
            if need and len(need) == 2 and not all(usable_lean.values()):
                pass  # already reported above
            if hands_needed == "either" and sum(usable.values()) == 1 and prof.posture != "leaning":
                only = [h for h in usable if usable[h]][0]
                fs.append(Finding("hs.control_one_hand", "info", ctl["id"],
                                  "%s reaches %s only with the %s hand" % (prof.id, ctl["id"], only), at=pos,
                                  signature="HS_CONTROL_ONE_HAND", details={"profile": prof.id}))
            if posture != "seated" and pos[1] - stand[1] < CONTROL_MIN_HEIGHT:
                fs.append(Finding("hs.control_low", "minor", ctl["id"], "control is %.2f m above the floor" % (pos[1] - stand[1]),
                                  at=pos, signature="HS_CONTROL_LOW"))
            # Occlusion: the eye must see it and the hand path must not pass through geometry.
            eye = (stand[0], stand[1] + prof.eye_y, stand[2])
            if any(segment_hits_box(b, eye, pos, shrink=0.01) for b in blockers):
                fs.append(Finding("hs.control_occluded", "major", ctl["id"],
                                  "%s cannot see %s from %s: geometry is in the line of sight" % (
                                      prof.id, ctl["id"], op.get("id", "operator point")),
                                  at=pos, signature="HS_CONTROL_OCCLUDED", details={"profile": prof.id}))
            nearest = min(sh, key=lambda h: d[h])
            if any(segment_hits_box(b, sh[nearest], pos, shrink=0.01) for b in blockers):
                fs.append(Finding("hs.control_hand_path", "major", ctl["id"],
                                  "%s hand path to %s passes through geometry" % (prof.id, ctl["id"]),
                                  at=pos, signature="HS_CONTROL_OCCLUDED", details={"profile": prof.id}))
    return _dedupe(fs), m


def check_turning(t: Dict[str, Any], boxes, rules_cfg, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    fs: List[Finding] = []
    rule = _rules(rules_cfg, t.get("classification", "interior"))
    p = _v(t["position"])
    free = math.inf
    for h in _body_heights(profiles):
        q = (p[0], p[1] + h, p[2])
        for k in range(16):
            a = 2 * math.pi * k / 16
            d = (math.cos(a), 0.0, math.sin(a))
            for b in solids(boxes):
                dd = ray_box_distance(b, q, d, 5.0)
                if dd is not None:
                    free = min(free, dd)
    m = {"free_radius": round(free, 3)}
    if free * 2 + 1e-6 < rule["turning_diameter"]:
        fs.append(Finding("hs.turning_space", "minor" if rule.get("provisional") else "major", t["id"],
                          "turning circle %.2f m; rule %.2f m" % (free * 2, rule["turning_diameter"]), at=p,
                          metric=free * 2, limit=rule["turning_diameter"], signature="HS_TURNING_TIGHT"))
    for prof in profiles:
        if prof.posture != "seated" and free < prof.turning_radius:
            fs.append(Finding("hs.turning_body", "critical", t["id"],
                              "%s cannot turn around here: sweeps %.2f m radius, %.2f m free" % (
                                  prof.id, prof.turning_radius, free), at=p, metric=free,
                              limit=prof.turning_radius, signature="HS_TURNING_BLOCKED", details={"profile": prof.id}))
    return fs, m


def _door_leaf_samples(md: Dict[str, Any], steps: int = 12) -> List[Tuple[float, float, float]]:
    pts = []
    h = float(md.get("height", 2.2))
    base_y = _v(md["hinge"])[1]
    if md.get("kind", "swing") == "swing":
        hx, _, hz = _v(md["hinge"])
        w = float(md["leaf_width"])
        y0 = float(md.get("yaw_closed", 0.0))
        span = float(md["open_angle"])
        for k in range(steps + 1):
            yaw = y0 + span * k / steps
            # leaf extends along local +X of the door's yaw
            dx, dz = math.cos(math.radians(yaw)), -math.sin(math.radians(yaw))
            for f in (0.25, 0.5, 0.75, 1.0):
                for y in (0.1, h * 0.5, h - 0.1):
                    pts.append((hx + dx * w * f, base_y + y, hz + dz * w * f))
    else:
        a = _v(md["closed_center"])
        sv = _v(md["slide_vector"])
        for k in range(steps + 1):
            t = k / steps
            for y in (0.1, h * 0.5, h - 0.1):
                pts.append((a[0] + sv[0] * t, base_y + y, a[2] + sv[2] * t))
    return pts


def check_moving_door(md: Dict[str, Any], boxes) -> Tuple[List[Finding], Dict[str, Any]]:
    """Swept volume of a swinging or sliding door against walls and where players stand."""
    fs: List[Finding] = []
    frame = set(md.get("frame_colliders", ()))
    pts = _door_leaf_samples(md)
    zones = [box_from_json(z) for z in md.get("standing_zones", [])]
    wall_hits = set()
    for b in solids(boxes, tuple(frame)):
        if any(b.contains(p, -0.02) for p in pts):
            wall_hits.add(b.name)
    zone_hits = set()
    for z in zones:
        if any(z.contains(p) for p in pts):
            zone_hits.add(z.name)
    for name in sorted(wall_hits):
        fs.append(Finding("hs.door_sweep_clips", "major", md["id"],
                          "door leaf sweeps through %s while opening" % name,
                          signature="HS_DOOR_SWEEP_CLIP", details={"collider": name}))
    for name in sorted(zone_hits):
        fs.append(Finding("hs.door_sweep_player", "major", md["id"],
                          "door leaf sweeps through %s, where a player stands to use it" % name,
                          signature="HS_DOOR_SWEEP_PLAYER", details={"zone": name}))
    return fs, {"samples": len(pts), "clips": sorted(wall_hits), "player_zones_hit": sorted(zone_hits)}


def check_crest(cr: Dict[str, Any], boxes, profiles) -> Tuple[List[Finding], Dict[str, Any]]:
    """Climb top-out: hold spacing per body, headroom over the lip, and depth to stand up."""
    fs: List[Finding] = []
    holds = [_v(h) for h in cr.get("holds", [])]
    edge = _v(cr["top_edge"])
    approach = _v(cr.get("approach", (0.0, 0.0, 1.0)))
    n = math.hypot(approach[0], approach[2]) or 1.0
    ap = (approach[0] / n, 0.0, approach[2] / n)
    chain = holds + [edge]
    gaps = [_dist(a, b) for a, b in zip(chain, chain[1:])]
    worst_gap = max(gaps) if gaps else 0.0
    # Headroom where the body ends up kneeling then standing beyond the lip.
    kneel = (edge[0] + ap[0] * 0.4, edge[1] + 0.05, edge[2] + ap[2] * 0.4)
    stand = (edge[0] + ap[0] * 0.8, edge[1] + 0.05, edge[2] + ap[2] * 0.8)
    head_kneel = vertical_clearance(solids(boxes), kneel) + 0.05
    head_stand = vertical_clearance(solids(boxes), stand) + 0.05
    depth = float(cr["top_depth"]) if "top_depth" in cr else None
    m = {"max_hold_gap": round(worst_gap, 3), "headroom_kneel": round(head_kneel, 3),
         "headroom_stand": round(head_stand, 3), "top_depth": depth}
    for prof in profiles:
        if prof.posture == "seated":
            continue
        # Between holds a climber moves one hand at a time: the gap must be within arm reach plus a
        # little body travel (0.35 of the reach), measured hand to hand.
        span = prof.arm_reach * 1.35
        if worst_gap > span:
            fs.append(Finding("hs.crest_hold_gap", "major" if prof.id != "child" else "minor", cr["id"],
                              "%s cannot span a %.2f m hold gap (span %.2f m)" % (prof.id, worst_gap, span),
                              metric=worst_gap, limit=span, signature="HS_CLIMB_GAP", details={"profile": prof.id}))
        kneel_need = prof.head_top * 0.62
        if head_kneel < kneel_need:
            fs.append(Finding("hs.crest_headroom", "critical", cr["id"],
                              "%s cannot get over the lip: %.2f m above it, kneeling needs %.2f m" % (
                                  prof.id, head_kneel, kneel_need), at=kneel, metric=head_kneel,
                              limit=kneel_need, signature="HS_CLIMB_CREST_BLOCKED", details={"profile": prof.id}))
        elif head_stand < prof.head_top + HEAD_MARGIN:
            fs.append(Finding("hs.crest_stand", "major", cr["id"],
                              "%s can crawl over the lip but cannot stand up (%.2f m)" % (prof.id, head_stand),
                              at=stand, metric=head_stand, limit=prof.head_top + HEAD_MARGIN,
                              signature="HS_CLIMB_CREST_LOW", details={"profile": prof.id}))
        if depth is not None and depth < prof.total_depth + 0.30:
            fs.append(Finding("hs.crest_depth", "major", cr["id"],
                              "%s has %.2f m to stand on at the top; needs %.2f m" % (
                                  prof.id, depth, prof.total_depth + 0.30), at=edge, metric=depth,
                              limit=prof.total_depth + 0.30, signature="HS_CLIMB_TOPOUT_SHALLOW",
                              details={"profile": prof.id}))
    return _dedupe(fs), m


def _dedupe(fs: List[Finding]) -> List[Finding]:
    seen, out = set(), []
    for f in fs:
        key = (f.check, f.subject, f.details.get("profile"), f.message)
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


# --------------------------------------------------------------------------------------- suite


def resolve_profiles(doc: Dict[str, Any]) -> List[Profile]:
    hs = doc.get("human_scale") or {}
    overrides = {p["id"]: p for p in doc.get("player_profiles", [])}
    names = hs.get("profiles") or list(DEFAULT_PROFILES)
    out = []
    for n in names:
        base = copy.deepcopy(DEFAULT_PROFILES.get(n)) if n in DEFAULT_PROFILES else None
        if n in overrides:
            d = dict(base.__dict__) if base else {}
            d.update(overrides[n])
            d["provisional"] = bool(overrides[n].get("provisional", False))
            out.append(Profile.from_json(d))
        elif base:
            out.append(base)
        else:
            raise ValueError("unknown player profile %r and no override given" % n)
    return out


def run(doc: Dict[str, Any]) -> List[QReport]:
    hs = doc.get("human_scale") or {}
    boxes = [box_from_json(c) for c in doc.get("colliders", [])]
    walls = solids(boxes)
    rules_cfg = doc.get("rules") or {}
    profiles = resolve_profiles(doc)
    reports: List[QReport] = []

    def add(kind, item, fn):
        rep = QReport("human_scale." + kind, item["id"])
        fs, m = fn(item)
        rep.findings.extend(fs)
        rep.measurements = m
        reports.append(rep)

    for d in hs.get("doors", []):
        add("door", d, lambda o: check_opening(o, "door", walls, rules_cfg, profiles))
    for g in hs.get("boarding_gates", []):
        add("boarding_gate", g, lambda o: check_opening(o, "gate", walls, rules_cfg, profiles))
    for c in hs.get("corridors", []):
        add("corridor", c, lambda o: check_corridor(o, walls, rules_cfg, profiles))
    for s in hs.get("stairs", []):
        add("stairs", s, lambda o: check_stairs(o, walls, rules_cfg, profiles))
    for r in hs.get("ramps", []):
        add("ramp", r, lambda o: check_ramp(o, walls, rules_cfg, profiles))
    for ctl in hs.get("controls", []):
        add("control", ctl, lambda o: check_control(o, boxes, profiles))
    for t in hs.get("turning_spaces", []):
        add("turning", t, lambda o: check_turning(o, walls, rules_cfg, profiles))
    for md in hs.get("moving_doors", []):
        add("moving_door", md, lambda o: check_moving_door(o, boxes))
    for cr in hs.get("climb_crests", []):
        add("climb_crest", cr, lambda o: check_crest(o, boxes, profiles))
    return reports


def profile_table(profiles: Sequence[Profile]) -> List[Dict[str, Any]]:
    return [{"id": p.id, "posture": p.posture, "head_top": round(p.head_top, 3), "body_width": round(p.body_width, 3),
             "total_depth": round(p.total_depth, 3), "arm_reach": p.arm_reach, "turning_radius": round(p.turning_radius, 3),
             "provisional": p.provisional} for p in profiles]
