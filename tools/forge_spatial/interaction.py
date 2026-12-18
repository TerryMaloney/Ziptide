"""Interaction persistence and presentation (issues 5, 6, 11, 12).

Works on snapshots the Unity adapter takes of every XR interactable at labelled moments
(before_select, after_select, after_travel, after_mode_change, ...). A control that a player
used must still exist, be active and enabled, keep its interaction manager and stay attached to
its parent afterwards, unless the snapshot marks it consumed.

UI panels carry ``face_normal``: the direction the readable face looks toward (for a Unity
world-space Canvas this is -transform.forward). Text is mirrored when the reader stands behind it.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

from .findings import Finding, Report
from .geometry import Box, box_from_json, v_dot, v_norm, v_sub

DETACH_MARGIN = 0.25
MAX_VIEW_ANGLE = 60.0
MAX_GRIP_OFFSET = 0.05
MIN_HYSTERESIS = 0.05


def check_snapshots(snaps: List[Dict[str, Any]]) -> List[Finding]:
    out: List[Finding] = []
    if not snaps:
        return out
    base = {i["id"]: i for i in snaps[0]["interactables"]}
    for s in snaps[1:]:
        now = {i["id"]: i for i in s["interactables"]}
        for iid, b in base.items():
            if b.get("consumed"):
                continue
            n = now.get(iid)
            if n is None:
                out.append(Finding("interaction.lost_reference", "critical", iid,
                                   "%s is missing from the %s snapshot" % (iid, s["label"]), signature="INTERACTABLE_LOST",
                                   details={"snapshot": s["label"]}))
                continue
            if n.get("consumed"):
                continue
            if not n.get("active", True) or not n.get("enabled", True):
                out.append(Finding("interaction.control_disappears", "critical", iid,
                                   "%s is %s in the %s snapshot" % (iid, "inactive" if not n.get("active", True) else "disabled",
                                                          s["label"]), n.get("position"),
                                   signature="CONTROL_DISAPPEARS_AFTER_USE", details={"snapshot": s["label"]}))
            if b.get("interaction_manager", True) and not n.get("interaction_manager", True):
                out.append(Finding("interaction.manager_lost", "critical", iid,
                                   "%s has no XR interaction manager in the %s snapshot" % (iid, s["label"]),
                                   signature="INTERACTION_MANAGER_LOST", details={"snapshot": s["label"]}))
            pb = n.get("parent_bounds")
            p = n.get("position")
            if pb and p:
                x0, x1, y0, y1, z0, z1 = pb
                m = DETACH_MARGIN
                if not (x0 - m <= p[0] <= x1 + m and y0 - m <= p[1] <= y1 + m and z0 - m <= p[2] <= z1 + m):
                    out.append(Finding("interaction.detached", "critical", iid,
                                       "%s is outside %s in the %s snapshot" % (iid, n.get("parent", "its parent"), s["label"]),
                                       p, signature="INTERACTABLE_DETACHED", details={"snapshot": s["label"]}))
    return out


def check_ui_panel(pnl: Dict[str, Any]) -> List[Finding]:
    out: List[Finding] = []
    pid = pnl["id"]
    pos, eye = tuple(pnl["position"]), tuple(pnl["approach_from"])
    to_reader = v_norm(v_sub(eye, pos))
    normal = v_norm(tuple(pnl["face_normal"]))
    cosang = max(-1.0, min(1.0, v_dot(normal, to_reader)))
    ang = math.degrees(math.acos(cosang))
    if cosang < 0:
        out.append(Finding("interaction.ui_backward", "critical" if pnl.get("text", True) else "major", pid,
                           "%s faces away from its approach; text reads mirrored" % pid, pos, ang, 90.0,
                           "UI_BACKWARD_TEXT"))
    elif ang > MAX_VIEW_ANGLE:
        out.append(Finding("interaction.ui_angle", "major", pid,
                           "%s is %.0f° off the approach direction" % (pid, ang), pos, ang, MAX_VIEW_ANGLE,
                           "UI_POOR_ORIENTATION"))
    for o in pnl.get("occluders", []):
        b = box_from_json(o)
        steps = 40
        for k in range(1, steps):
            t = k / steps
            q = (eye[0] + (pos[0] - eye[0]) * t, eye[1] + (pos[1] - eye[1]) * t, eye[2] + (pos[2] - eye[2]) * t)
            if b.contains(q):
                out.append(Finding("interaction.ui_occluded", "major", pid,
                                   "%s blocks the line of sight to %s" % (b.name, pid), q,
                                   signature="UI_OCCLUDED", details={"occluder": b.name}))
                break
    return out


def _quat_from_unity_euler(e):
    # Unity applies Z, then X, then Y: q = qY * qX * qZ.
    def axis(ax, deg):
        h = math.radians(deg) / 2
        s = math.sin(h)
        return (math.cos(h), s * ax[0], s * ax[1], s * ax[2])

    def mul(a, b):
        w1, x1, y1, z1 = a
        w2, x2, y2, z2 = b
        return (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)

    return mul(mul(axis((0, 1, 0), e[1]), axis((1, 0, 0), e[0])), axis((0, 0, 1), e[2]))


def grip_angle(expected, actual) -> float:
    a, b = _quat_from_unity_euler(expected), _quat_from_unity_euler(actual)
    d = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2 * math.acos(min(1.0, d)))


def check_grip(g: Dict[str, Any]) -> List[Finding]:
    out: List[Finding] = []
    ang = grip_angle(g["expected_euler"], g["actual_euler"])
    tol = float(g.get("tolerance_deg", 12))
    if ang > tol:
        out.append(Finding("interaction.grip_orientation", "critical", g["id"],
                           "%s is held %.0f° away from its authored grip pose" % (g["id"], ang), metric=ang,
                           limit=tol, signature="WEAPON_GRIP_ROTATED"))
    off = math.sqrt(sum(x * x for x in g.get("attach_offset", (0, 0, 0))))
    if off > MAX_GRIP_OFFSET:
        out.append(Finding("interaction.grip_floating", "major", g["id"],
                           "%s attach point sits %.2f m off the hand" % (g["id"], off), metric=off,
                           limit=MAX_GRIP_OFFSET, signature="GRIP_FLOATING"))
    return out


def check_wrist_hud(w: Dict[str, Any]) -> List[Finding]:
    out: List[Finding] = []
    th, hy = float(w["threshold"]), float(w.get("hysteresis", 0.0))
    on, toggles = False, 0
    for s in w.get("samples", []):
        if not on and s >= th:
            on, toggles = True, toggles + 1
        elif on and s < th - hy:
            on, toggles = False, toggles + 1
    if hy < MIN_HYSTERESIS and float(w.get("dwell_s", 0.0)) <= 0.0:
        out.append(Finding("interaction.hud_activation", "major", w["id"],
                           "%s toggles at a single threshold (%.2f) with no hysteresis or dwell" % (w["id"], th),
                           metric=hy, limit=MIN_HYSTERESIS, signature="HUD_ACTIVATION_FLICKER",
                           details={"toggles_in_sample": toggles}))
    if toggles > 2:
        out.append(Finding("interaction.hud_flicker", "major", w["id"],
                           "%s switched %d times across %d hand samples" % (w["id"], toggles, len(w["samples"])),
                           metric=toggles, limit=2, signature="HUD_ACTIVATION_FLICKER"))
    return out


def run_interaction_suite(doc: Dict[str, Any]) -> List[Report]:
    from .suites import _tier

    tier, prov = _tier(doc), doc.get("provenance", {})
    reports: List[Report] = []
    if doc.get("snapshots"):
        r = Report("interaction", "persistence", tier, prov)
        r.findings = check_snapshots(doc["snapshots"])
        r.measurements = {"snapshots": [s["label"] for s in doc["snapshots"]]}
        reports.append(r)
    for p in doc.get("ui_panels", []):
        r = Report("interaction", p["id"], tier, prov)
        r.findings = check_ui_panel(p)
        reports.append(r)
    for g in doc.get("grips", []):
        r = Report("interaction", g["id"], tier, prov)
        r.findings = check_grip(g)
        r.measurements = {"grip_error_deg": round(grip_angle(g["expected_euler"], g["actual_euler"]), 1)}
        reports.append(r)
    for w in doc.get("wrist_hud", []):
        r = Report("interaction", w["id"], tier, prov)
        r.findings = check_wrist_hud(w)
        reports.append(r)
    return reports
