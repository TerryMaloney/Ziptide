"""Interface and arm-HUD validator (Pilot 27, priority 4).

The `interface` section lists world-space text, panels, symbols and controls as the exporter sees them
(world position, the world vectors of each element's local X and Y axes with scale applied, interaction
volumes, feedback, the states each element is present in), plus an optional interaction event log and an
optional arm-HUD block with pose trajectories. It reports:

  UI_TEXT_MIRRORED          text or a canvas reads mirrored from an intended approach point
  UI_TEXT_HIDDEN            single-sided text whose readable face points away from the approach (culled)
  UI_TEXT_UPSIDE_DOWN       text rotated more than 135 degrees as the reader sees it
  UI_TEXT_SIDEWAYS          rotated 45 to 135 degrees (minor)
  UI_TEXT_GRAZING           read at too oblique an angle (minor)
  UI_SYMBOL_INVERTED        an arrow or chevron points more than 90 degrees away from what it indicates
  UI_DUPLICATE_OWNER        two elements fill one role in the same state (competing menus)
  UI_NO_DISMISS             a panel that follows the player or blocks the view and cannot be closed
  UI_VOLUME_OVERLAP         interaction volumes of two live controls overlap (ambiguous hover/select)
  UI_CONTROL_UNREACHABLE    no approach point can reach the control with any of its interaction modes
  UI_CONTROL_OCCLUDED       every line of sight to a ray-selected control is blocked by geometry or another control
  UI_TARGET_TOO_SMALL       ray target below the angular size limit, or a touch target below the size limit
  UI_MODE_MISMATCH          the label promises an action the control does not accept (PUNCH IT on a ray button)
  UI_NO_FEEDBACK            no visual, haptic or audio response on activation (declared, or missing in the log)
  UI_NO_HOVER_FEEDBACK      a ray control with no hover response (minor)
  UI_STUCK_DISABLED         a repeatable control stays disabled after release past its cooldown
  UI_MULTI_ACTIVATION       one press fires more than once (activation too sensitive)
  HUD_NO_HYSTERESIS         the arm HUD hides at the same angle it shows, or has no dwell (static config)
  HUD_FLICKER               the HUD shows and hides in rapid succession on a recorded or modelled pose
  HUD_FALSE_ACTIVATION      the HUD shows while the player is doing something else (climbing, steering, swinging)
  HUD_MISSED_ACTIVATION     a deliberate look at the arm never shows the HUD
  HUD_SLOW_ACTIVATION       the HUD shows, but late after the arm settles (minor unless twice the limit)
  HUD_DROPS_WHILE_READING   the HUD hides while the player is still holding the reading pose
  HUD_TEXT_MIRRORED / HUD_TEXT_UPSIDE_DOWN   the HUD text, as configured on the arm, reads wrong from the eye

Conventions (Unity, metres, Y up, left-handed): `right` and `up` are transform.TransformVector(Vector3.right)
and transform.TransformVector(Vector3.up), so a negative scale shows as a flipped vector. Text is readable
when the reader sees `right` pointing to their right and `up` pointing up. Viewer right is
cross(viewer_up, viewer_forward) with Unity's numeric cross product.

Every threshold below is a provisional default; the section can override it. Readability (font size, contrast,
legibility at distance) and attractiveness are human acceptance items and are never judged here.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .common import Box, Finding, QReport, box_from_json, boxes_overlap, segment_hits_box

UNCERTAINTY = [
    "facing and reach are geometric: they say nothing about font size, contrast or whether the text is legible",
    "approach points are what the exporter declares; a player standing elsewhere may see something different",
    "arm-HUD trajectories are recorded or modelled poses; a modelled pose is not a player's arm",
]

DEFAULTS = {
    "max_view_angle": 60.0,          # degrees off the text normal before reading is too oblique
    "contact_reach": 0.63,           # short adult shoulder to grip (humanscale.short_adult)
    "eye_to_shoulder": 0.17,         # short adult eye height minus shoulder height
    "ray_max_distance": 10.0,
    "min_ray_angle_deg": 1.5,        # smallest face of a ray target as seen from the approach point
    "min_touch_size": 0.03,          # smallest face of a poke/contact/grab target
    "stuck_grace_s": 0.5,            # allowed beyond the declared cooldown
    "multi_activation_window_s": 0.25,
    "feedback_window_s": 0.15,
}

HUD_LIMITS = {
    "activation_latency_s": 0.35,    # from the arm settling to the HUD showing
    "min_visible_s": 0.4,            # a show shorter than this is a flicker
    "max_toggles_per_s": 2,
    "false_show_s": 0.1,             # total shown time allowed during a non-look activity
}

# label verb -> interaction modes that honour it
VERB_MODES = {
    "PUNCH": {"contact"}, "SLAP": {"contact"}, "HIT": {"contact"}, "SMASH": {"contact"}, "STRIKE": {"contact"},
    "PULL": {"grab"}, "GRAB": {"grab"}, "TWIST": {"grab"}, "TURN": {"grab"}, "CRANK": {"grab"},
    "PRESS": {"poke", "contact"}, "PUSH": {"poke", "contact"}, "TAP": {"poke", "contact"},
    "POINT": {"ray"}, "AIM": {"ray"},
}

Vec = Tuple[float, float, float]


# ---------------------------------------------------------------------------------------------- vectors

def _v(a: Sequence[float]) -> Vec:
    return (float(a[0]), float(a[1]), float(a[2]))


def _sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vec, b: Vec) -> Vec:
    """Unity's Vector3.Cross, numerically: Cross(right, up) = forward."""
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _len(a: Vec) -> float:
    return math.sqrt(_dot(a, a))


def _norm(a: Vec) -> Vec:
    n = _len(a)
    return (0.0, 0.0, 0.0) if n < 1e-12 else _mul(a, 1.0 / n)


def _angle(a: Vec, b: Vec) -> float:
    na, nb = _norm(a), _norm(b)
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(na, nb)))))


def viewer_frame(eye: Vec, target: Vec, up_hint: Vec = (0.0, 1.0, 0.0)) -> Tuple[Vec, Vec, Vec]:
    """Forward, up and right of a reader at ``eye`` looking at ``target``."""
    f = _norm(_sub(target, eye))
    u = _sub(up_hint, _mul(f, _dot(up_hint, f)))
    if _len(u) < 1e-6:  # looking straight up or down: fall back to world forward as the hint
        u = _sub((0.0, 0.0, 1.0), _mul(f, f[2]))
    u = _norm(u)
    r = _norm(_cross(u, f))
    return f, u, r


def read_text(eye: Vec, pos: Vec, right: Vec, up: Vec, double_sided: bool = True) -> Dict[str, Any]:
    """How text at ``pos`` with world axes ``right``/``up`` looks from ``eye``.

    Returns view (ok | mirrored | hidden | upside_down | sideways), the in-plane rotation the reader sees and
    the viewing angle off the text normal.
    """
    f, vu, vr = viewer_frame(eye, pos)
    rx, ry = _dot(right, vr), _dot(right, vu)
    ux, uy = _dot(up, vr), _dot(up, vu)
    det = rx * uy - ry * ux
    rot = math.degrees(math.atan2(ry, rx))
    n = _norm(_cross(right, up))
    view_angle = math.degrees(math.acos(max(-1.0, min(1.0, abs(_dot(n, f))))))
    if det < 0:
        view = "mirrored" if double_sided else "hidden"
    elif abs(rot) > 135:
        view = "upside_down"
    elif abs(rot) > 45:
        view = "sideways"
    else:
        view = "ok"
    return {"view": view, "rotation_deg": rot, "view_angle_deg": view_angle, "det": det}


def _f(check, sev, subject, msg, at=None, metric=None, limit=None, **details) -> Finding:
    return Finding(check, sev, subject, msg, at=at, metric=metric, limit=limit, signature=check, details=details)


def _states(e: Dict[str, Any]) -> set:
    return set(e.get("active_in") or ["default"])


def _eyes(e: Dict[str, Any], sec: Dict[str, Any]) -> List[Vec]:
    pts = e.get("approach") or sec.get("viewpoints") or []
    return [_v(p) for p in pts]


# ---------------------------------------------------------------------------------------------- world UI

def _check_facing(sec: Dict[str, Any], els: List[Dict[str, Any]], cfg: Dict[str, float]) -> List[Finding]:
    out: List[Finding] = []
    for e in els:
        if e.get("kind") not in ("text", "panel", "canvas") or "right" not in e or "up" not in e:
            continue
        pos, right, up = _v(e["position"]), _v(e["right"]), _v(e["up"])
        ds = bool(e.get("double_sided", True))
        scale = e.get("lossy_scale")
        cause = ("negative scale on the transform (mirrored canvas)"
                 if scale and (scale[0] < 0) != (scale[1] < 0) else "its readable face points away from this approach")
        worst: Dict[str, List[Dict[str, Any]]] = {}
        for eye in _eyes(e, sec):
            r = read_text(eye, pos, right, up, ds)
            r["eye"] = [round(x, 3) for x in eye]
            worst.setdefault(r["view"], []).append(r)
            if r["view"] == "ok" and r["view_angle_deg"] > e.get("max_view_angle", cfg["max_view_angle"]):
                worst.setdefault("grazing", []).append(r)
        label = e.get("label") or e["id"]
        if "mirrored" in worst:
            out.append(_f("UI_TEXT_MIRRORED", "major", e["id"],
                          "'%s' reads mirrored from %d approach point(s): %s" % (label, len(worst["mirrored"]), cause),
                          at=pos, eyes=[w["eye"] for w in worst["mirrored"]], owner=e.get("owner"), cause=cause))
        if "hidden" in worst:
            out.append(_f("UI_TEXT_HIDDEN", "major", e["id"],
                          "'%s' is single-sided and faces away from %d approach point(s), so it is not drawn there"
                          % (label, len(worst["hidden"])), at=pos, eyes=[w["eye"] for w in worst["hidden"]],
                          owner=e.get("owner")))
        if "upside_down" in worst:
            w = worst["upside_down"][0]
            out.append(_f("UI_TEXT_UPSIDE_DOWN", "major", e["id"], "'%s' appears rotated %.0f degrees" % (label, w["rotation_deg"]),
                          at=pos, metric=abs(w["rotation_deg"]), limit=135, eyes=[x["eye"] for x in worst["upside_down"]]))
        if "sideways" in worst:
            w = worst["sideways"][0]
            out.append(_f("UI_TEXT_SIDEWAYS", "minor", e["id"], "'%s' appears rotated %.0f degrees" % (label, w["rotation_deg"]),
                          at=pos, metric=abs(w["rotation_deg"]), limit=45))
        if "grazing" in worst:
            w = max(worst["grazing"], key=lambda x: x["view_angle_deg"])
            out.append(_f("UI_TEXT_GRAZING", "minor", e["id"], "'%s' is read %.0f degrees off its face" % (label, w["view_angle_deg"]),
                          at=pos, metric=w["view_angle_deg"], limit=e.get("max_view_angle", cfg["max_view_angle"]),
                          eye=w["eye"]))
    return out


def _check_symbols(sec: Dict[str, Any], els: List[Dict[str, Any]]) -> List[Finding]:
    out: List[Finding] = []
    for e in els:
        if e.get("kind") != "symbol" or "glyph_dir" not in e or "points_to" not in e:
            continue
        pos, g, tgt = _v(e["position"]), _v(e["glyph_dir"]), _v(e["points_to"])
        bad = []
        for eye in _eyes(e, sec):
            _, vu, vr = viewer_frame(eye, pos)
            gd = (_dot(g, vr), _dot(g, vu))
            td = (_dot(_sub(tgt, pos), vr), _dot(_sub(tgt, pos), vu))
            if math.hypot(*td) < 1e-6 or math.hypot(*gd) < 1e-6:
                continue
            ang = math.degrees(abs(math.atan2(gd[0] * td[1] - gd[1] * td[0], gd[0] * td[0] + gd[1] * td[1])))
            if ang > 90:
                bad.append((ang, eye))
        if bad:
            ang, eye = max(bad)
            out.append(_f("UI_SYMBOL_INVERTED", "major", e["id"],
                          "%s points %.0f degrees away from what it indicates (%s)" % (e.get("label") or "symbol", ang,
                                                                                         e.get("indicates", "its target")),
                          at=pos, metric=ang, limit=90, eye=[round(x, 3) for x in eye]))
    return out


def _check_ownership(els: List[Dict[str, Any]]) -> List[Finding]:
    out: List[Finding] = []
    by_role: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for e in els:
        if not e.get("role"):
            continue
        for st in _states(e):
            by_role.setdefault((e["role"], st), []).append(e)
    seen = set()
    for (role, st), group in sorted(by_role.items()):
        if len(group) > 1 and role not in seen:
            seen.add(role)
            out.append(_f("UI_DUPLICATE_OWNER", "major", role,
                          "%d elements fill role '%s' at once in state '%s' (%s)" % (
                              len(group), role, st, ", ".join("%s by %s" % (g["id"], g.get("owner", "?")) for g in group)),
                          elements=[g["id"] for g in group], owners=sorted({g.get("owner", "?") for g in group}), state=st))
    for e in els:
        if e.get("kind") in ("panel", "canvas") and (e.get("follows_player") or e.get("blocks_view")) \
                and (e.get("dismiss") in (None, "", "none")):
            out.append(_f("UI_NO_DISMISS", "major", e["id"],
                          "%s %s and has no way to close it" % (e.get("label") or e["id"],
                                                                 "follows the player" if e.get("follows_player") else "blocks the view"),
                          owner=e.get("owner")))
    return out


def _controls(els: List[Dict[str, Any]]) -> List[Tuple[Dict[str, Any], Box]]:
    out = []
    for e in els:
        it = e.get("interaction")
        if it and it.get("volume"):
            v = dict(it["volume"])
            v.setdefault("name", e["id"])
            v.setdefault("kind", "ui")
            out.append((e, box_from_json(v)))
    return out


def _check_controls(sec: Dict[str, Any], els: List[Dict[str, Any]], cfg: Dict[str, float]) -> List[Finding]:
    out: List[Finding] = []
    ctrls = _controls(els)
    geo = [box_from_json(b) for b in sec.get("geometry", [])]
    # overlaps
    for i in range(len(ctrls)):
        for k in range(i + 1, len(ctrls)):
            (ea, ba), (eb, bb) = ctrls[i], ctrls[k]
            if not (_states(ea) & _states(eb)):
                continue
            vol = boxes_overlap(ba, bb)
            if vol > 1e-6:
                out.append(_f("UI_VOLUME_OVERLAP", "major", "%s+%s" % (ea["id"], eb["id"]),
                              "interaction volumes of %s and %s overlap by %.1f cm3 while both are live" % (ea["id"], eb["id"], vol * 1e6),
                              at=ba.center, metric=vol, limit=0.0, states=sorted(_states(ea) & _states(eb))))
    for e, box in ctrls:
        it = e["interaction"]
        modes = set(it.get("modes") or ["ray"])
        eyes = _eyes(e, sec)
        label = (e.get("label") or "").upper()
        # promised action
        for verb, need in VERB_MODES.items():
            if any(w.strip(".,!?") == verb for w in label.split()) and not (modes & need):
                out.append(_f("UI_MODE_MISMATCH", "major", e["id"],
                              "label '%s' promises %s but the control accepts only %s" % (
                                  e.get("label"), "/".join(sorted(need)), "/".join(sorted(modes))),
                              verb=verb, modes=sorted(modes)))
                break
        # feedback declared
        fb = it.get("feedback") or {}
        if "feedback" in it and not fb.get("activate"):
            out.append(_f("UI_NO_FEEDBACK", "major", e["id"], "no visual, haptic or audio response on activation is declared"))
        if "ray" in modes and "feedback" in it and not fb.get("hover"):
            out.append(_f("UI_NO_HOVER_FEEDBACK", "minor", e["id"], "ray control shows nothing on hover"))
        if not eyes:
            continue
        reach = float(it.get("reach", cfg["contact_reach"]))
        ray_max = float(it.get("ray_max_distance", cfg["ray_max_distance"]))
        reachable, clear_any, sizes = False, False, []
        blockers: Dict[str, int] = {}
        for eye in eyes:
            shoulder = _sub(eye, (0.0, cfg["eye_to_shoulder"], 0.0))
            if modes & {"contact", "poke", "grab"} and box.distance(shoulder) <= reach:
                reachable = True
            if "ray" in modes:
                d = box.distance(eye)
                if d <= ray_max:
                    reachable = True
                hit = None
                for g in geo:
                    if g.kind in ("solid", "walkable", "visual") and segment_hits_box(g, eye, box.center, 0.005):
                        hit = g.name
                        break
                if hit is None:
                    for oe, ob in ctrls:
                        if oe is e or not (_states(oe) & _states(e)):
                            continue
                        if segment_hits_box(ob, eye, box.center, 0.0) and ob.distance(eye) < box.distance(eye):
                            hit = oe["id"]
                            break
                if hit is None:
                    clear_any = True
                else:
                    blockers[hit] = blockers.get(hit, 0) + 1
                face = sorted(box.size)[1]  # middle extent: the smaller side of the largest face
                sizes.append(math.degrees(2 * math.atan2(face * 0.5, max(d, 1e-3))))
        if not reachable:
            out.append(_f("UI_CONTROL_UNREACHABLE", "major", e["id"],
                          "no approach point reaches %s with %s (contact reach %.2f m, ray %.1f m)" % (
                              e["id"], "/".join(sorted(modes)), reach, ray_max), at=box.center))
        if "ray" in modes and not clear_any:
            out.append(_f("UI_CONTROL_OCCLUDED", "major", e["id"],
                          "every line of sight to %s is blocked (by %s)" % (e["id"], ", ".join(sorted(blockers))),
                          at=box.center, blocked_by=sorted(blockers)))
        lim_ray = float(it.get("min_ray_angle_deg", cfg["min_ray_angle_deg"]))
        if "ray" in modes and sizes and max(sizes) < lim_ray:
            out.append(_f("UI_TARGET_TOO_SMALL", "major" if max(sizes) < lim_ray * 0.5 else "minor", e["id"],
                          "ray target spans %.2f degrees from the best approach point" % max(sizes),
                          at=box.center, metric=max(sizes), limit=lim_ray, provisional=True))
        lim_touch = float(it.get("min_touch_size", cfg["min_touch_size"]))
        if modes & {"contact", "poke", "grab"} and not modes & {"ray"}:
            face = sorted(box.size)[1]
            if face < lim_touch:
                out.append(_f("UI_TARGET_TOO_SMALL", "major" if face < lim_touch * 0.5 else "minor", e["id"],
                              "touch target is %.3f m across" % face, at=box.center, metric=face, limit=lim_touch,
                              provisional=True))
    return out


def _check_events(sec: Dict[str, Any], els: List[Dict[str, Any]], cfg: Dict[str, float]) -> List[Finding]:
    out: List[Finding] = []
    events = sorted(sec.get("events", []), key=lambda ev: ev["t"])
    if not events:
        return out
    meta = {e["id"]: e.get("interaction", {}) for e in els}
    end_t = events[-1]["t"]
    by_ctrl: Dict[str, List[Dict[str, Any]]] = {}
    for ev in events:
        by_ctrl.setdefault(ev["control"], []).append(ev)
    for cid, evs in sorted(by_ctrl.items()):
        it = meta.get(cid, {})
        # multiple activations per press
        press_start, acts = None, []
        reported_multi = False
        for ev in evs:
            if ev["kind"] == "select_enter":
                press_start, acts = ev["t"], []
            elif ev["kind"] == "activate":
                acts.append(ev["t"])
                close = [a for a in acts if ev["t"] - a <= cfg["multi_activation_window_s"]]
                if (press_start is not None and len(acts) > 1 or len(close) > 1) and not reported_multi \
                        and not it.get("auto_repeat"):
                    reported_multi = True
                    out.append(_f("UI_MULTI_ACTIVATION", "major", cid,
                                  "one press fired %d activations (at %s s)" % (len(acts), ", ".join("%.2f" % a for a in acts)),
                                  metric=len(acts), limit=1, t=acts))
            elif ev["kind"] == "select_exit":
                press_start = None
        # silent activation
        fbs = [e["t"] for e in evs if e["kind"] == "feedback"]
        silent = [ev["t"] for ev in evs if ev["kind"] == "activate"
                  and not any(0 <= f - ev["t"] <= cfg["feedback_window_s"] for f in fbs)]
        if silent and not (it.get("feedback") is not None and not it["feedback"].get("activate")):
            out.append(_f("UI_NO_FEEDBACK", "major", cid,
                          "%d activation(s) with no feedback within %.2f s in the event log" % (len(silent), cfg["feedback_window_s"]),
                          metric=len(silent), limit=0, t=silent, source="event log"))
        # stuck disabled
        if it.get("repeatable", True):
            cooldown = float(it.get("cooldown_s", 0.0))
            last_exit = None
            disabled_at = None
            for ev in evs:
                if ev["kind"] == "select_exit":
                    last_exit = ev["t"]
                elif ev["kind"] == "disabled":
                    disabled_at = ev["t"]
                elif ev["kind"] == "enabled":
                    disabled_at = None
            if disabled_at is not None and last_exit is not None and disabled_at >= last_exit - 1e-6:
                stuck_for = end_t - disabled_at
                rejected = [ev["t"] for ev in evs if ev["kind"] == "select_rejected" and ev["t"] > disabled_at]
                if stuck_for > cooldown + cfg["stuck_grace_s"] or rejected:
                    out.append(_f("UI_STUCK_DISABLED", "major", cid,
                                  "disabled at %.2f s after release and never re-enabled (%.2f s, cooldown %.2f s, %d rejected press(es))"
                                  % (disabled_at, stuck_for, cooldown, len(rejected)),
                                  metric=stuck_for, limit=cooldown + cfg["stuck_grace_s"]))
    return out


# ---------------------------------------------------------------------------------------------- arm HUD

_AXES = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def _axis(spec) -> Vec:
    if isinstance(spec, str):
        return _AXES[spec.strip().lower()]
    return _v(spec)


def _to_world(local: Vec, r: Vec, u: Vec) -> Vec:
    f = _cross(r, u)
    return _add(_add(_mul(r, local[0]), _mul(u, local[1])), _mul(f, local[2]))


HUD_CONFIG_DEFAULTS = {
    "display_axis": "+y", "text_right_axis": "-z", "text_up_axis": "+x", "display_offset": [0, 0, 0],
    "on_angle": 35.0, "off_angle": 35.0, "gaze_on_angle": 180.0, "gaze_off_angle": 180.0,
    "dwell_s": 0.0, "hold_s": 0.0, "max_distance": 0.8, "max_elevation_deg": 90.0,
}


def hud_static(cfg: Dict[str, Any], subject: str) -> List[Finding]:
    out: List[Finding] = []
    c = dict(HUD_CONFIG_DEFAULTS, **cfg)
    gap = c["off_angle"] - c["on_angle"]
    ggap = c["gaze_off_angle"] - c["gaze_on_angle"]
    if gap <= 0 or (c["gaze_on_angle"] < 180 and ggap <= 0):
        out.append(_f("HUD_NO_HYSTERESIS", "major", subject,
                      "the HUD hides at %.0f degrees and shows at %.0f: no gap between show and hide" % (c["off_angle"], c["on_angle"]),
                      metric=gap, limit=0.0, gaze_gap=ggap))
    elif c["dwell_s"] <= 0 and c["hold_s"] <= 0:
        out.append(_f("HUD_NO_HYSTERESIS", "major", subject, "no dwell before showing and no hold before hiding",
                      metric=0.0, limit=0.0))
    elif gap < 8:
        out.append(_f("HUD_NO_HYSTERESIS", "minor", subject, "show/hide gap is only %.0f degrees" % gap, metric=gap, limit=8.0))
    return out


def simulate_hud(cfg: Dict[str, Any], samples: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Run the show/hide state machine over pose samples. Each output row: t, shown, angle, gaze, dist, elev,
    and the text view as the eye sees it while shown."""
    c = dict(HUD_CONFIG_DEFAULTS, **cfg)
    disp_l, tr_l, tu_l, off_l = _axis(c["display_axis"]), _axis(c["text_right_axis"]), _axis(c["text_up_axis"]), _v(c["display_offset"])
    shown, cand_since, drop_since = False, None, None
    rows = []
    for s in samples:
        t = float(s["t"])
        eye, hf = _v(s["head"]), _norm(_v(s["head_fwd"]))
        wr, wu = _norm(_v(s["wrist_right"])), _norm(_v(s["wrist_up"]))
        pos = _add(_v(s["wrist"]), _to_world(off_l, wr, wu))
        n = _norm(_to_world(disp_l, wr, wu))
        to_eye = _sub(eye, pos)
        dist = _len(to_eye)
        angle = _angle(n, to_eye)
        gaze = _angle(hf, _sub(pos, eye))
        elev = math.degrees(math.asin(max(-1.0, min(1.0, (pos[1] - eye[1]) / max(dist, 1e-6)))))
        on_ok = angle <= c["on_angle"] and gaze <= c["gaze_on_angle"] and dist <= c["max_distance"] \
            and elev <= c["max_elevation_deg"]
        off_bad = angle > c["off_angle"] or gaze > c["gaze_off_angle"] or dist > c["max_distance"] * 1.1 \
            or elev > c["max_elevation_deg"] + 5
        if not shown:
            cand_since = (cand_since if cand_since is not None else t) if on_ok else None
            if cand_since is not None and t - cand_since >= c["dwell_s"] - 1e-9:
                shown, drop_since = True, None
        else:
            drop_since = (drop_since if drop_since is not None else t) if off_bad else None
            if drop_since is not None and t - drop_since >= c["hold_s"] - 1e-9:
                shown, cand_since = False, None
        row = {"t": t, "shown": shown, "angle": angle, "gaze": gaze, "dist": dist, "elev": elev}
        if shown:
            row["text"] = read_text(eye, pos, _to_world(tr_l, wr, wu), _to_world(tu_l, wr, wu))
        rows.append(row)
    return rows


def _intervals(rows: Sequence[Dict[str, Any]]) -> List[Tuple[float, float]]:
    out, start = [], None
    for r in rows:
        if r["shown"] and start is None:
            start = r["t"]
        elif not r["shown"] and start is not None:
            out.append((start, r["t"]))
            start = None
    if start is not None:
        out.append((start, rows[-1]["t"] + 1e-6))
    return out


def check_hud_trajectory(cfg: Dict[str, Any], traj: Dict[str, Any], subject: str,
                         limits: Optional[Dict[str, float]] = None) -> List[Finding]:
    lim = dict(HUD_LIMITS, **(limits or {}))
    rows = simulate_hud(cfg, traj["samples"])
    ivs = _intervals(rows)
    name = traj.get("name", "trajectory")
    looks = traj.get("intent") or []
    out: List[Finding] = []
    # flicker
    short = [(a, b) for a, b in ivs if b - a < lim["min_visible_s"]]
    toggles = sorted([a for a, _ in ivs] + [b for _, b in ivs])
    burst = max((sum(1 for x in toggles if t0 <= x < t0 + 1.0) for t0 in toggles), default=0)
    if short or burst > lim["max_toggles_per_s"] * 2:
        out.append(_f("HUD_FLICKER", "major", "%s/%s" % (subject, name),
                      "%d show(s) shorter than %.1f s, up to %d show/hide changes in one second" % (
                          len(short), lim["min_visible_s"], burst),
                      metric=float(burst), limit=float(lim["max_toggles_per_s"] * 2), trajectory=name,
                      short_shows=[[round(a, 3), round(b, 3)] for a, b in short[:8]]))

    t_end = rows[-1]["t"] if rows else 0.0
    # false activation: shown outside any look span
    # a show that starts outside every look counts in full; one that starts during a look and lingers for the
    # hold time after the arm drops is the hysteresis doing its job, not a false activation
    covered = [(float(lk["from"]), float(lk.get("to", t_end))) for lk in looks if lk.get("kind", "look") == "look"]
    outside = sum(b - a for a, b in ivs if not any(x <= a <= y for x, y in covered))
    if outside > lim["false_show_s"]:
        out.append(_f("HUD_FALSE_ACTIVATION", "major", "%s/%s" % (subject, name),
                      "the HUD was shown for %.2f s while the player was %s" % (outside, traj.get("activity", "not looking at it")),
                      metric=outside, limit=lim["false_show_s"], trajectory=name))
    for lk in looks:
        if lk.get("kind", "look") != "look":
            continue
        a, settled, b = float(lk["from"]), float(lk.get("settled", lk["from"])), float(lk.get("to", t_end))
        first = next((x for x, y in ivs if y > a and x < b), None)
        if first is None:
            out.append(_f("HUD_MISSED_ACTIVATION", "major", "%s/%s" % (subject, name),
                          "a deliberate look from %.2f to %.2f s never showed the HUD" % (a, b), trajectory=name,
                          worst_angle=round(min(r["angle"] for r in rows if a <= r["t"] <= b), 1)))
            continue
        latency = max(0.0, first - settled)
        if latency > lim["activation_latency_s"]:
            out.append(_f("HUD_SLOW_ACTIVATION", "major" if latency > 2 * lim["activation_latency_s"] else "minor",
                          "%s/%s" % (subject, name), "the HUD showed %.2f s after the arm settled" % latency,
                          metric=latency, limit=lim["activation_latency_s"], trajectory=name))
        drops = [y for x, y in ivs if settled < y < b - 1e-6 and x < b]
        if drops:
            out.append(_f("HUD_DROPS_WHILE_READING", "major", "%s/%s" % (subject, name),
                          "the HUD hid at %s s while the reading pose was still held (until %.2f s)" % (
                              ", ".join("%.2f" % d for d in drops[:5]), b), metric=float(len(drops)), limit=0.0, trajectory=name))
    # text facing while shown
    views = [r["text"]["view"] for r in rows if r.get("text")]
    if views:
        for bad, sig in (("mirrored", "HUD_TEXT_MIRRORED"), ("upside_down", "HUD_TEXT_UPSIDE_DOWN")):
            frac = views.count(bad) / len(views)
            if frac > 0.5:
                out.append(_f(sig, "major", "%s/%s" % (subject, name),
                              "while shown, the HUD text reads %s from the eye %.0f%% of the time" % (bad.replace("_", " "), frac * 100),
                              metric=frac, limit=0.5, trajectory=name))
    return out


def check_hud(hud: Dict[str, Any]) -> List[QReport]:
    reports = []
    trajs = hud.get("trajectories", [])
    configs = hud.get("configs") or ([hud["config"]] if "config" in hud else [])
    for cfg in configs:
        cid = cfg.get("id", "hud")
        rep = QReport("forge_quality.interface.hud", "%s:%s" % (hud.get("id", "arm_hud"), cid))
        rep.findings.extend(hud_static(cfg, cid))
        seen = set()
        for tr in trajs:
            for f in check_hud_trajectory(cfg, tr, cid, hud.get("limits")):
                # one finding per signature per trajectory
                key = (f.signature, f.details.get("trajectory"))
                if key not in seen:
                    seen.add(key)
                    rep.findings.append(f)
        rep.measurements = {"config": dict(HUD_CONFIG_DEFAULTS, **cfg), "trajectories": [t.get("name") for t in trajs],
                            "arm": hud.get("arm", "right"), "config_source": cfg.get("source", "not stated")}
        reports.append(rep)
    return reports


def sweep_hud(hud: Dict[str, Any], base: Dict[str, Any], on_angles: Iterable[float], gaps: Iterable[float],
              dwells: Iterable[float]) -> List[Dict[str, Any]]:
    """Evaluate a grid of show angle, hysteresis gap and dwell against the trajectories. Returns one row per
    setting with the blocking signatures it raises, so a tuning range can be read off before a headset test."""
    rows = []
    for on in on_angles:
        for gap in gaps:
            for dw in dwells:
                cfg = dict(base, on_angle=on, off_angle=on + gap, dwell_s=dw)
                sigs = set()
                for f in hud_static(cfg, "sweep"):
                    if f.severity in ("critical", "major"):
                        sigs.add(f.signature)
                for tr in hud.get("trajectories", []):
                    for f in check_hud_trajectory(cfg, tr, "sweep", hud.get("limits")):
                        if f.severity in ("critical", "major"):
                            sigs.add(f.signature)
                rows.append({"on_angle": on, "off_angle": on + gap, "dwell_s": dw, "blocking": sorted(sigs)})
    return rows


# ---------------------------------------------------------------------------------------------- entry

def check_interface(sec: Dict[str, Any]) -> List[QReport]:
    cfg = dict(DEFAULTS, **(sec.get("thresholds") or {}))
    els = sec.get("elements", [])
    rep = QReport("forge_quality.interface", sec.get("id", "interface"))
    rep.findings.extend(_check_facing(sec, els, cfg))
    rep.findings.extend(_check_symbols(sec, els))
    rep.findings.extend(_check_ownership(els))
    rep.findings.extend(_check_controls(sec, els, cfg))
    rep.findings.extend(_check_events(sec, els, cfg))
    rep.measurements = {"elements": len(els), "controls": len(_controls(els)), "events": len(sec.get("events", [])),
                        "thresholds": cfg}
    reports = [rep] if els or sec.get("events") else []
    if sec.get("hud"):
        reports.extend(check_hud(sec["hud"]))
    return reports


def run(doc: Dict[str, Any]) -> List[QReport]:
    sec = doc.get("interface")
    secs = sec if isinstance(sec, list) else [sec] if sec else []
    out: List[QReport] = []
    for s in secs:
        out.extend(check_interface(s))
    return out
