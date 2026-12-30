"""Motion QA checks on one clip. Each returns a list of findings; nothing here blocks anything.

Codes (see docs/production/performance_forge/MOTION_QA_CHECK.md):
  foot_slide, foot_float, floor_penetration, collider_penetration, missed_contact, unreachable_grip,
  detached_tool, prop_moves_unowned, handoff_gap, handoff_owner_mismatch, handoff_prop_jump,
  bone_stretch, joint_limit, discontinuity, accel_spike, loop_seam, foot_skate_ratio (info)

Every threshold is a provisional starting value. Two come from a published benchmark (NVIDIA Kimodo
foot-skate metric: contact height 0.05 m, skate speed 0.2 m/s); the rest are this prototype's
inference and must be calibrated against Terry's calls on real exports.
"""

from __future__ import annotations

from . import vec as V

DEFAULT_THRESHOLDS = {
    "contactHeightM": 0.05,      # Kimodo foot_skate height_thresh [FACT-DOC]
    "slideSpeedMps": 0.20,       # Kimodo foot_skate vel_thresh [FACT-DOC]
    "slideDriftM": 0.03,         # [INF] drift of a planted foot that reads as skating at VR distance
    "floatHeightM": 0.03,        # [INF]
    "floatMinFrames": 3,
    "floorPenetrationM": 0.02,   # [INF]
    "colliderMarginM": 0.01,     # [INF]
    "reachSlack": 1.0,           # straight-arm reach multiplier [INF]
    "reachTolM": 0.02,
    "boneStretchRatio": 0.05,    # [INF] 5% length change = retarget or IK stretch
    "popStepM": 0.10,            # [INF] one-frame step above this AND popRatio x local median = a pop
    "popRatio": 4.0,
    "accelRootMps2": 40.0,       # [INF] all accel limits; strike windows multiply them
    "accelHeadMps2": 60.0,
    "accelHandMps2": 150.0,
    "accelFootMps2": 150.0,
    "accelOtherMps2": 120.0,
    "accelPropMps2": 200.0,
    "strikeAccelMultiplier": 3.0,
    "loopSeamM": 0.02,
    "propIdleSpeedMps": 0.05,
    "handoffJumpM": 0.05,
    "handoffWindowFrames": 2,
    "hingeStraightDeg": 170.0,
}


def _finding(clip, code, severity, *, joint=None, frames=None, worst=None, measured=None, threshold=None,
             confidence="high", note="", target=None):
    f = {"code": code, "severity": severity, "clipId": clip.clip_id, "subject": clip.subject,
         "measured": measured or {}, "threshold": threshold or {}, "confidence": confidence,
         "evidence": "offline_clip", "note": note}
    if joint is not None:
        f["joint"] = joint
    if target is not None:
        f["target"] = target
    if frames is not None:
        f["frames"] = [int(frames[0]), int(frames[1])]
        f["timeS"] = [round(frames[0] / clip.fps, 3), round(frames[1] / clip.fps, 3)]
    if worst is not None:
        f["worstFrame"] = int(worst)
    return f


def _r(x, nd=4):
    return round(float(x), nd)


def _runs(flags):
    """Indices where flags is True, grouped into (start, end) runs."""
    runs, start = [], None
    for i, on in enumerate(flags):
        if on and start is None:
            start = i
        elif not on and start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(flags) - 1))
    return runs


def _conf(measured, limit):
    return "high" if limit > 0 and measured >= 2 * limit else "medium"


def foot_joints(clip):
    return [n for n, j in clip.joints.items() if (j["role"] or "").startswith(("foot", "toe"))]


# ---------------------------------------------------------------- feet ----
def check_feet(clip, th):
    out = []
    if clip.floor_y is None:
        return out
    planted = {}
    for c in clip.contacts:
        if c["kind"] == "plant":
            planted.setdefault(c["joint"], []).append(c["frames"])
    total_contact = total_skate = 0
    for j in foot_joints(clip):
        pts = clip.tracks[j]
        hs = [clip.height(j, t) for t in range(clip.n)]
        # contact frames: authored plant windows, or the Kimodo height rule (this and next frame low)
        auto = [t < clip.n - 1 and hs[t] <= th["contactHeightM"] and hs[t + 1] <= th["contactHeightM"]
                for t in range(clip.n)]
        runs = [(s, e, True) for s, e in planted.get(j, [])]
        if not planted.get(j):
            runs = [(s, e, False) for s, e in _runs(auto)]
        for s, e, authored in runs:
            lo, hi = (s, e) if authored else (s + 1, e - 1)   # auto runs drop edge frames (heel strike, toe off)
            if hi - lo < 1:
                continue
            frames = [t for t in range(lo, hi + 1) if not clip.in_windows(j, t, clip.allow_slide)]
            if len(frames) < 2:
                continue
            anchor = pts[frames[0]]
            drift, worst, max_speed, skate = 0.0, frames[0], 0.0, 0
            for t in frames[1:]:
                d = V.dist_xz(pts[t], anchor)
                speed = V.dist_xz(pts[t], pts[t - 1]) * clip.fps
                max_speed = max(max_speed, speed)
                skate += speed > th["slideSpeedMps"]
                if d > drift:
                    drift, worst = d, t
            total_contact += len(frames)
            total_skate += skate
            if drift > th["slideDriftM"]:
                out.append(_finding(clip, "foot_slide", "fail", joint=j, frames=(lo, hi), worst=worst,
                                    measured={"driftM": _r(drift), "maxSpeedMps": _r(max_speed),
                                              "skateFrames": skate, "contactFrames": len(frames)},
                                    threshold={"slideDriftM": th["slideDriftM"], "slideSpeedMps": th["slideSpeedMps"]},
                                    confidence=_conf(drift, th["slideDriftM"]),
                                    note="authored plant window" if authored else "contact found from foot height"))
        for s, e in planted.get(j, []):
            high = [hs[t] > th["floatHeightM"] for t in range(s, e + 1)]
            for a, b in _runs(high):
                if b - a + 1 >= th["floatMinFrames"]:
                    worst = max(range(s + a, s + b + 1), key=lambda t: hs[t])
                    out.append(_finding(clip, "foot_float", "fail", joint=j, frames=(s + a, s + b), worst=worst,
                                        measured={"maxHeightM": _r(hs[worst]), "frames": b - a + 1},
                                        threshold={"floatHeightM": th["floatHeightM"], "floatMinFrames": th["floatMinFrames"]},
                                        confidence=_conf(hs[worst], th["floatHeightM"])))
    if total_contact:
        out.append(_finding(clip, "foot_skate_ratio", "info",
                            measured={"ratio": _r(total_skate / total_contact), "contactFrames": total_contact},
                            threshold={"slideSpeedMps": th["slideSpeedMps"]},
                            note="Kimodo-style ratio, for calibration only"))
    return out


# --------------------------------------------------------- penetration ----
def check_penetration(clip, th):
    out = []
    if clip.floor_y is not None:
        for j in clip.joints:
            depth = [-(clip.height(j, t)) for t in range(clip.n)]
            for a, b in _runs([d > th["floorPenetrationM"] for d in depth]):
                worst = max(range(a, b + 1), key=lambda t: depth[t])
                out.append(_finding(clip, "floor_penetration", "fail", joint=j, frames=(a, b), worst=worst,
                                    measured={"depthM": _r(depth[worst])},
                                    threshold={"floorPenetrationM": th["floorPenetrationM"]},
                                    confidence=_conf(depth[worst], th["floorPenetrationM"])))
    bones = clip.bones()
    for col in clip.colliders:
        lo, hi, allow = col["min"], col["max"], col["allowJoints"]
        probes = [(j, None) for j in clip.joints if j not in allow]
        probes += [(p, c) for p, c in bones if p not in allow and c not in allow]
        for a_name, b_name in probes:
            def inside(t):
                if b_name is None:
                    return V.point_in_box(clip.tracks[a_name][t], lo, hi, th["colliderMarginM"])
                pa, pb = clip.tracks[a_name][t], clip.tracks[b_name][t]
                return any(V.point_in_box(V.lerp(pa, pb, k / 4), lo, hi, th["colliderMarginM"]) for k in (1, 2, 3))
            for a, b in _runs([inside(t) for t in range(clip.n)]):
                label = a_name if b_name is None else f"{a_name}->{b_name}"
                out.append(_finding(clip, "collider_penetration", "fail", joint=label, frames=(a, b), worst=a,
                                    target=col["id"], measured={"frames": b - a + 1},
                                    threshold={"colliderMarginM": th["colliderMarginM"]},
                                    note="joint inside collider" if b_name is None else "bone passes through collider"))
    return out


# ------------------------------------------------------------ contacts ----
def target_point(clip, c, t):
    tgt = c["target"]
    if "point" in tgt:
        return tgt["point"]
    if "prop" in tgt:
        return V.add(clip.props[tgt["prop"]][t], tgt.get("offset", (0.0, 0.0, 0.0)))
    return None


def chain_length(clip, root, tip):
    """Rest length (frame 0) of the joint chain from root down to tip, or None if not an ancestor."""
    total, j = 0.0, tip
    while j is not None and j != root:
        parent = clip.joints[j]["parent"]
        if parent is None:
            return None
        total += V.dist(clip.tracks[j][0], clip.tracks[parent][0])
        j = parent
    return total if j == root else None


def check_contacts(clip, th):
    out = []
    for c in clip.contacts:
        if c["kind"] == "plant":
            continue
        s, e = c["frames"]
        frames = range(s, e + 1)
        targets = {t: target_point(clip, c, t) for t in frames}
        dists = {t: V.dist(clip.tracks[c["joint"]][t], targets[t]) for t in frames}
        if c["reachFrom"]:
            arm = chain_length(clip, c["reachFrom"], c["joint"])
            if arm:
                limit = arm * th["reachSlack"] + th["reachTolM"]
                need = {t: V.dist(clip.tracks[c["reachFrom"]][t], targets[t]) for t in frames}
                bad = [t for t in frames if need[t] > limit]
                unreachable = bad if c["kind"] == "grip" else (bad if len(bad) == len(frames) else [])
                if unreachable:
                    worst = max(unreachable, key=lambda t: need[t])
                    out.append(_finding(clip, "unreachable_grip", "fail", joint=c["joint"], frames=(s, e), worst=worst,
                                        target=c.get("socket") or c["id"],
                                        measured={"requiredReachM": _r(need[worst]), "armLengthM": _r(arm)},
                                        threshold={"reachSlack": th["reachSlack"], "reachTolM": th["reachTolM"]},
                                        note=f"from {c['reachFrom']}; missed_contact suppressed (explained)"))
                    continue
        if c["kind"] == "grip":
            bad = [t for t in frames if dists[t] > c["tolM"]]
            if bad:
                worst = max(bad, key=lambda t: dists[t])
                out.append(_finding(clip, "missed_contact", "fail", joint=c["joint"], frames=(s, e), worst=worst,
                                    target=c.get("socket") or c["id"],
                                    measured={"maxGapM": _r(dists[worst]), "framesOff": len(bad), "frames": len(frames)},
                                    threshold={"tolM": c["tolM"]}, confidence=_conf(dists[worst], c["tolM"]),
                                    note="grip must hold for the whole window"))
        else:
            best = min(frames, key=lambda t: dists[t])
            if dists[best] > c["tolM"]:
                out.append(_finding(clip, "missed_contact", "fail", joint=c["joint"], frames=(s, e), worst=best,
                                    target=c.get("socket") or c["id"], measured={"closestM": _r(dists[best])},
                                    threshold={"tolM": c["tolM"]}, confidence=_conf(dists[best], c["tolM"]),
                                    note="touch must reach the target at least once"))
    return out


# --------------------------------------------------------- props, tools ----
def _attached(clip, prop, t):
    return any(a["prop"] == prop and a["frames"][0] <= t <= a["frames"][1] for a in clip.attachments)


def _free(clip, prop, t):
    return any(f["prop"] == prop and f["frames"][0] <= t <= f["frames"][1] for f in clip.free_props)


def check_props(clip, th):
    out = []
    for a in clip.attachments:
        s, e = a["frames"]
        rest = V.dist(clip.props[a["prop"]][s], clip.tracks[a["joint"]][s])
        dev = {t: abs(V.dist(clip.props[a["prop"]][t], clip.tracks[a["joint"]][t]) - rest) for t in range(s, e + 1)}
        for x, y in _runs([dev[t] > a["tolM"] for t in range(s, e + 1)]):
            worst = max(range(s + x, s + y + 1), key=lambda t: dev[t])
            out.append(_finding(clip, "detached_tool", "fail", joint=a["joint"], frames=(s + x, s + y), worst=worst,
                                target=a["prop"], measured={"driftM": _r(dev[worst]), "restOffsetM": _r(rest)},
                                threshold={"tolM": a["tolM"]}, confidence=_conf(dev[worst], a["tolM"])))
    for pid, pts in clip.props.items():
        moving = [False] + [V.dist(pts[t], pts[t - 1]) * clip.fps > th["propIdleSpeedMps"]
                            and not (_attached(clip, pid, t) or _attached(clip, pid, t - 1) or _free(clip, pid, t))
                            for t in range(1, clip.n)]
        for x, y in _runs(moving):
            out.append(_finding(clip, "prop_moves_unowned", "warn", frames=(x, y), worst=x, target=pid,
                                measured={"frames": y - x + 1}, threshold={"propIdleSpeedMps": th["propIdleSpeedMps"]},
                                confidence="medium", note="prop moves with no hand, tool or free-flight window owning it"))
    w = int(th["handoffWindowFrames"])
    for h in clip.handoffs:
        f = h["frame"]
        gap = V.dist(clip.tracks[h["from"]][f], clip.tracks[h["to"]][f])
        if gap > h["maxGapM"]:
            out.append(_finding(clip, "handoff_gap", "fail", joint=f"{h['from']}->{h['to']}", frames=(f, f), worst=f,
                                target=h["prop"], measured={"gapM": _r(gap)}, threshold={"maxGapM": h["maxGapM"]},
                                confidence=_conf(gap, h["maxGapM"]), note=h["id"]))
        gives = any(a["prop"] == h["prop"] and a["joint"] == h["from"] and abs(a["frames"][1] - f) <= w for a in clip.attachments)
        takes = any(a["prop"] == h["prop"] and a["joint"] == h["to"] and abs(a["frames"][0] - f) <= w for a in clip.attachments)
        if not (gives and takes):
            out.append(_finding(clip, "handoff_owner_mismatch", "fail", joint=f"{h['from']}->{h['to']}", frames=(f, f), worst=f,
                                target=h["prop"], measured={"giverReleasesAtHandoff": gives, "takerGripsAtHandoff": takes},
                                threshold={"handoffWindowFrames": w}, note=h["id"]))
        pts = clip.props[h["prop"]]
        jump = max(V.dist(pts[f], pts[f - 1]), V.dist(pts[f + 1], pts[f]))
        if jump > th["handoffJumpM"]:
            out.append(_finding(clip, "handoff_prop_jump", "fail", frames=(f - 1, f + 1), worst=f, target=h["prop"],
                                measured={"stepM": _r(jump)}, threshold={"handoffJumpM": th["handoffJumpM"]},
                                confidence=_conf(jump, th["handoffJumpM"]), note=h["id"]))
    return out


# ----------------------------------------------------------- skeleton ----
def check_skeleton(clip, th):
    out = []
    for parent, child in clip.bones():
        l0 = V.dist(clip.tracks[child][0], clip.tracks[parent][0])
        if l0 < 1e-6:
            continue
        dev = [abs(V.dist(clip.tracks[child][t], clip.tracks[parent][t]) - l0) / l0 for t in range(clip.n)]
        for a, b in _runs([d > th["boneStretchRatio"] for d in dev]):
            worst = max(range(a, b + 1), key=lambda t: dev[t])
            out.append(_finding(clip, "bone_stretch", "fail", joint=f"{parent}->{child}", frames=(a, b), worst=worst,
                                measured={"ratio": _r(dev[worst]), "restLengthM": _r(l0)},
                                threshold={"boneStretchRatio": th["boneStretchRatio"]},
                                confidence=_conf(dev[worst], th["boneStretchRatio"]),
                                note="length change usually means a retarget scale error or IK stretching"))
    for h in clip.hinges:
        a, b, c = h["joints"]
        lo, hi = float(h.get("minDeg", 0.0)), float(h.get("maxDeg", 180.0))
        axis_from = h.get("axisFrom")
        expect = h.get("expectSign")
        bad, ang = [], []
        for t in range(clip.n):
            pa, pb, pc = clip.tracks[a][t], clip.tracks[b][t], clip.tracks[c][t]
            g = V.angle_deg(pa, pb, pc)
            ang.append(g)
            wrong = not (lo <= g <= hi)
            if not wrong and axis_from and expect and g < th["hingeStraightDeg"]:
                n = V.cross(V.sub(pb, pa), V.sub(pc, pb))
                ax = V.sub(clip.tracks[axis_from[1]][t], clip.tracks[axis_from[0]][t])
                s = V.dot(n, ax)
                wrong = (s > 0) != (expect > 0)
            bad.append(wrong)
        for x, y in _runs(bad):
            worst = min(range(x, y + 1), key=lambda t: ang[t])
            out.append(_finding(clip, "joint_limit", "fail", joint=b, frames=(x, y), worst=worst, target=h.get("id"),
                                measured={"angleDeg": _r(ang[worst], 2)}, threshold={"minDeg": lo, "maxDeg": hi},
                                note="outside the hinge range or bending the wrong way"))
    return out


# --------------------------------------------------- continuity, accel ----
def _accel_limit(clip, name, th):
    role = (clip.joints[name]["role"] or "") if name in clip.joints else "prop"
    if role == "prop":
        return th["accelPropMps2"]
    if role.startswith("root"):
        return th["accelRootMps2"]
    if role.startswith("head"):
        return th["accelHeadMps2"]
    if role.startswith("hand"):
        return th["accelHandMps2"]
    if role.startswith(("foot", "toe")):
        return th["accelFootMps2"]
    return th["accelOtherMps2"]


def check_continuity(clip, th):
    out = []
    series = [(n, clip.tracks[n], False) for n in clip.joints] + [(p, pts, True) for p, pts in clip.props.items()]
    for name, pts, is_prop in series:
        steps = [0.0] + [V.dist(pts[t], pts[t - 1]) for t in range(1, clip.n)]
        pops = set()
        for t in range(1, clip.n):
            if is_prop and (_free(clip, name, t) or any(h["prop"] == name and abs(h["frame"] - t) <= 1 for h in clip.handoffs)):
                continue
            neigh = [steps[k] for k in range(max(1, t - 5), min(clip.n, t + 6)) if k != t]
            med = V.median(neigh)
            if steps[t] > th["popStepM"] and steps[t] > th["popRatio"] * max(med, 1e-4):
                pops.add(t)
                out.append(_finding(clip, "discontinuity", "fail", joint=None if is_prop else name,
                                    target=name if is_prop else None, frames=(t - 1, t), worst=t,
                                    measured={"stepM": _r(steps[t]), "localMedianStepM": _r(med)},
                                    threshold={"popStepM": th["popStepM"], "popRatio": th["popRatio"]}))
        limit = _accel_limit(clip, name, th) if not is_prop else th["accelPropMps2"]
        acc = [0.0] * clip.n
        for t in range(1, clip.n - 1):
            a = V.norm(V.add(V.sub(pts[t + 1], pts[t]), V.sub(pts[t - 1], pts[t]))) * clip.fps ** 2
            near_pop = any(abs(t - p) <= 1 for p in pops)
            free = is_prop and (_free(clip, name, t) or any(h["prop"] == name and abs(h["frame"] - t) <= 2 for h in clip.handoffs))
            if near_pop or free:
                continue
            lim = limit * (th["strikeAccelMultiplier"] if "strike" in clip.intent_at(t) else 1.0)
            acc[t] = a / lim
        for x, y in _runs([r > 1.0 for r in acc]):
            worst = max(range(x, y + 1), key=lambda t: acc[t])
            out.append(_finding(clip, "accel_spike", "warn", joint=None if is_prop else name,
                                target=name if is_prop else None, frames=(x, y), worst=worst,
                                measured={"peakOverLimit": _r(acc[worst], 2), "frames": y - x + 1},
                                threshold={"limitMps2": limit}, confidence="medium",
                                note="jitter or an unmotivated snap; strike windows raise the limit"))
    if clip.loop:
        root = clip.role_joints("root")
        off_first = clip.tracks[root[0]][0] if (root and clip.in_place is False) else None
        worst_j, worst_d = None, 0.0
        for n in clip.joints:
            a, b = clip.tracks[n][0], clip.tracks[n][-1]
            if off_first is not None:   # a moving loop: compare poses relative to the root
                a = V.sub(a, clip.tracks[root[0]][0])
                b = V.sub(b, clip.tracks[root[0]][-1])
            d = V.dist(a, b)
            if d > worst_d:
                worst_j, worst_d = n, d
        if worst_d > th["loopSeamM"]:
            out.append(_finding(clip, "loop_seam", "fail", joint=worst_j, frames=(clip.n - 1, 0), worst=clip.n - 1,
                                measured={"seamM": _r(worst_d)}, threshold={"loopSeamM": th["loopSeamM"]},
                                confidence=_conf(worst_d, th["loopSeamM"])))
    return out


ALL_CHECKS = (check_feet, check_penetration, check_contacts, check_props, check_skeleton, check_continuity)
