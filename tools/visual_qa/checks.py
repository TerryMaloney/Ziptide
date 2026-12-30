"""The checks. Each returns findings; nothing here blocks anything or writes files.

Severity: "fail" means the pair does not meet the acceptance rule; "warn" means look at it, the
check is known to give false positives; "info" is context. Confidence says how much the check can
be trusted on this input. `evidence` says the cheapest evidence that can settle the question:
"mono_capture" (one flat image is enough), "stereo_capture" (needs both eyes), "headset" (a capture
cannot settle it; a person in the headset must look).
"""

from __future__ import annotations

import math

from .capture import Capture

# Starting values, all provisional and uncalibrated (see VISUAL_QA_CHECK.md, "Thresholds").
DEFAULT_THRESHOLDS = {
    "pixelDelta": 0.08,             # a pixel counts as changed when its largest channel moves > 8% (about 20/255)
    "naiveChangedRatio": 0.001,     # what a plain whole-frame diff calls "changed" (any visible change)
    "targetChangedFraction": 0.10,  # an expected change must touch >= 10% of the target's pixels
    "controlChangedFraction": 0.01, # a negative-control region may change on <= 1% of its pixels
    "minVisibleFraction": 0.50,     # a required target must show >= 50% of its unoccluded pixels
    "oneEyeVisibleFraction": 0.10,  # below this in one eye, while the other eye passes, is "one eye only"
    "minContrastRatio": 3.0,        # WCAG 1.4.11 non-text figure, a flat-screen proxy
    "maxPosDeltaM": 0.005,
    "maxRotDeltaDeg": 0.2,
    "maxFovDeltaDeg": 0.01,
    "blockedFrameFraction": 0.60,   # one flat colour over 60% of the frame suggests a blocked camera
    "flatColourTolerance": 6,       # 0-255 per channel, for the flat-colour heuristic
    "registrationSearchPx": 3,      # look for a whole-image shift up to this many pixels
    "registrationGain": 0.5,        # a shift that halves the background difference means the images are offset
}


def finding(code, severity, view, *, eye=None, subject=None, target=None, measured=None, threshold=None,
            confidence="high", evidence="mono_capture", note=""):
    return {
        "code": code, "severity": severity, "viewId": view, "eye": eye, "target": target,
        "subject": subject, "measured": measured or {}, "threshold": threshold or {},
        "confidence": confidence, "evidence": evidence, "note": note,
    }


# ---------------------------------------------------------------- geometry helpers

def _quat_from_unity_euler(pitch, yaw, roll):
    """Unity's Quaternion.Euler(x=pitch, y=yaw, z=roll): roll about Z, then pitch about X, then yaw about Y."""
    def axis(ax, deg):
        h = math.radians(deg) / 2
        s = math.sin(h)
        v = [0.0, 0.0, 0.0]
        v[ax] = s
        return (v[0], v[1], v[2], math.cos(h))

    def mul(a, b):
        ax, ay, az, aw = a
        bx, by, bz, bw = b
        return (aw * bx + ax * bw + ay * bz - az * by,
                aw * by - ax * bz + ay * bw + az * bx,
                aw * bz + ax * by - ay * bx + az * bw,
                aw * bw - ax * bx - ay * by - az * bz)

    return mul(mul(axis(1, yaw), axis(0, pitch)), axis(2, roll))


def rotation_delta_deg(cam_a: dict, cam_b: dict) -> float:
    qa = _quat_from_unity_euler(cam_a.get("pitchDeg", 0), cam_a.get("yawDeg", 0), cam_a.get("rollDeg", 0))
    qb = _quat_from_unity_euler(cam_b.get("pitchDeg", 0), cam_b.get("yawDeg", 0), cam_b.get("rollDeg", 0))
    dot = abs(sum(x * y for x, y in zip(qa, qb)))
    return math.degrees(2 * math.acos(min(1.0, dot)))


def _rect_pixels(rect, w, h):
    x0, y0, x1, y1 = rect
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    return {y * w + x for y in range(y0, y1) for x in range(x0, x1)}


def _visible(cap: Capture, eye: str, t):
    ids = cap.eyes[eye]["ids"]
    if ids is None or t.id_color is None:
        return None
    c = t.id_color
    return {i for i, p in enumerate(ids.px) if p == c}


def _luminance(p):
    def lin(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(p[0]) + 0.7152 * lin(p[1]) + 0.0722 * lin(p[2])


# ---------------------------------------------------------------- 1. are the two views comparable?

def check_match(before: Capture, after: Capture, th: dict) -> list:
    view = after.view_id
    out = []
    problems = {}
    if before.view_id != after.view_id:
        problems["viewId"] = [before.view_id, after.view_id]
    if set(before.eyes) != set(after.eyes):
        problems["eyes"] = [sorted(before.eyes), sorted(after.eyes)]
    sb = next(iter(before.eyes.values()))["color"]
    sa = next(iter(after.eyes.values()))["color"]
    if (sb.width, sb.height) != (sa.width, sa.height):
        problems["resolution"] = [[sb.width, sb.height], [sa.width, sa.height]]
    cb, ca = before.camera, after.camera
    if not cb or not ca:
        problems["camera"] = "missing camera pose in one capture"
    else:
        pa, pb = ca.get("pos", [0, 0, 0]), cb.get("pos", [0, 0, 0])
        dpos = math.dist(pa, pb)
        drot = rotation_delta_deg(cb, ca)
        dfov = abs(ca.get("fovDeg", 0) - cb.get("fovDeg", 0))
        if dpos > th["maxPosDeltaM"]:
            problems["posDeltaM"] = round(dpos, 4)
        if drot > th["maxRotDeltaDeg"]:
            problems["rotDeltaDeg"] = round(drot, 3)
        if dfov > th["maxFovDeltaDeg"]:
            problems["fovDeltaDeg"] = round(dfov, 3)
        if cb.get("posture") != ca.get("posture"):
            problems["posture"] = [cb.get("posture"), ca.get("posture")]
        ipd_b = (before.data.get("stereo") or {}).get("ipdM")
        ipd_a = (after.data.get("stereo") or {}).get("ipdM")
        if ipd_a != ipd_b:
            problems["ipdM"] = [ipd_b, ipd_a]
    if before.freeze != after.freeze:
        keys = sorted(set(before.freeze) | set(after.freeze))
        problems["freeze"] = {k: [before.freeze.get(k), after.freeze.get(k)] for k in keys
                              if before.freeze.get(k) != after.freeze.get(k)}
    if not after.freeze:
        out.append(finding("scene_state_not_frozen", "warn", view, confidence="medium",
                           note="No freeze block (seed, time of day, particles, NPC poses, TAA). Diffs may be noise."))
    if problems:
        out.append(finding("views_not_matched", "fail", view, measured=problems,
                           threshold={k: th[k] for k in ("maxPosDeltaM", "maxRotDeltaDeg", "maxFovDeltaDeg")},
                           note="Before and after are not the same view, so change checks are not trustworthy. "
                                "Fix the capture, then rerun. Change verdicts below are marked inconclusive."))
    return out


def _dilate(mask: bytearray, w: int, h: int, r: int) -> bytearray:
    """Grow a 0/1 mask by r pixels (square window), separable passes."""
    tmp = bytearray(len(mask))
    for y in range(h):
        row = y * w
        for x in range(w):
            if mask[row + x]:
                for xx in range(max(0, x - r), min(w, x + r + 1)):
                    tmp[row + xx] = 1
    out = bytearray(len(mask))
    for y in range(h):
        row = y * w
        for x in range(w):
            if tmp[row + x]:
                for yy in range(max(0, y - r), min(h, y + r + 1)):
                    out[yy * w + x] = 1
    return out


def check_registration(before: Capture, after: Capture, th: dict) -> list:
    """Catch images that are offset even though the manifests claim the same pose.

    Compares background pixels (outside targets and ignore regions, grown by the search radius so
    a changed target's edge does not count) at small whole-image shifts. If some shift fits much
    better than no shift, the two images are not registered. Samples full rows and full columns
    on a grid so both vertical and horizontal edges are seen on large captures.
    """
    view = after.view_id
    out = []
    if set(before.eyes) != set(after.eyes):
        return out
    r = th["registrationSearchPx"]
    for eye in sorted(after.eyes):
        bi, ai = before.eyes[eye]["color"], after.eyes[eye]["color"]
        if (bi.width, bi.height) != (ai.width, ai.height):
            return out
        w, h = ai.width, ai.height
        mask = bytearray(w * h)
        for cap in (before, after):
            for t in cap.targets:
                v = _visible(cap, eye, t)
                if v is None and eye in t.bounds:
                    v = _rect_pixels(t.bounds[eye], w, h)
                for i in v or ():
                    mask[i] = 1
            for g in cap.ignore:
                if not g["eye"] or g["eye"] == eye:
                    for i in _rect_pixels(g["rect"], w, h):
                        mask[i] = 1
        mask = _dilate(mask, w, h, r)
        lb = [_luminance(p) for p in bi.px]
        la = [_luminance(p) for p in ai.px]
        k = max(1, -(-max(w, h) // 128))
        samples = set()
        for y in range(r, h - r, k):
            samples.update(y * w + x for x in range(r, w - r))
        for x in range(r, w - r, k):
            samples.update(y * w + x for y in range(r, h - r))
        samples = [i for i in sorted(samples) if not mask[i]]
        if not samples:
            continue

        def cost(dx, dy):
            off = dy * w + dx
            return sum(abs(la[i] - lb[i - off]) for i in samples) / len(samples)

        base = cost(0, 0)
        if base == 0:
            continue
        best = min(((cost(dx, dy), dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1)),
                   key=lambda c: (c[0], abs(c[1]) + abs(c[2])))
        if (best[1], best[2]) != (0, 0) and best[0] <= th["registrationGain"] * base:
            out.append(finding("images_misregistered", "fail", view, eye=eye,
                               measured={"bestShiftPx": [best[1], best[2]], "backgroundDiffAtZero": round(base, 5),
                                         "backgroundDiffAtBest": round(best[0], 5)},
                               threshold={"registrationGain": th["registrationGain"],
                                          "registrationSearchPx": r},
                               note="The after image lines up better with the before image when shifted, so the "
                                    "camera was not re-posed exactly (or the capture was cropped differently) even "
                                    "though the manifests give the same pose. Change checks are inconclusive."))
    return out


# ---------------------------------------------------------------- 2. asset identities

def check_identities(cap: Capture) -> list:
    view = cap.view_id
    out = []
    seen = {}
    for t in cap.targets:
        if t.id in seen:
            out.append(finding("duplicate_target_id", "fail", view, target=t.id, subject=t.subject,
                               note=f"Target id '{t.id}' appears more than once in {cap.path.name}."))
        seen[t.id] = t
    by_key = {}
    for t in cap.targets:
        if t.asset_key:
            by_key.setdefault(t.asset_key, []).append(t)
    for key, ts in sorted(by_key.items()):
        roles = sorted({t.role for t in ts})
        if len(roles) > 1:
            out.append(finding("asset_key_role_conflict", "fail", view, target=",".join(t.id for t in ts),
                               measured={"assetKey": key, "roles": roles},
                               note="One asset key is used for objects with different jobs (for example one decorative "
                                    "and one interactive). The player cannot tell them apart and trace/taste records "
                                    "cannot either. Give each job its own key."))
    by_colour = {}
    for t in cap.targets:
        if t.id_color is not None:
            by_colour.setdefault(t.id_color, []).append(t.id)
    for colour, ids in by_colour.items():
        if len(ids) > 1:
            out.append(finding("id_color_collision", "fail", view, target=",".join(ids), measured={"idColor": list(colour)},
                               note="Two targets share an id colour, so their pixels cannot be separated."))
    return out


# ---------------------------------------------------------------- 3. can the player see the target?

def check_visibility(cap: Capture, th: dict) -> list:
    view = cap.view_id
    out = []
    stereo = "left" in cap.eyes and "right" in cap.eyes
    for t in cap.targets:
        if not t.required:
            continue
        fracs = {}
        for eye in cap.eyes:
            full = t.full_pixels.get(eye, 0)
            vis = _visible(cap, eye, t)
            if vis is None:
                out.append(finding("visibility_unmeasured", "info", view, eye=eye, target=t.id, subject=t.subject,
                                   confidence="low", note="No id buffer or idColor for this target, so occlusion cannot be measured."))
                continue
            if full <= 0:
                fracs[eye] = None
                continue
            fracs[eye] = min(1.0, len(vis) / full)
        if not fracs:
            continue
        if all(f is None for f in fracs.values()):
            out.append(finding("target_missing", "fail", view, target=t.id, subject=t.subject,
                               measured={"fullPixels": t.full_pixels},
                               note="Required target is not in the frame at all (not spawned, removed, or outside the "
                                    "view). Different from hidden: nothing would be drawn even with nothing in front."))
            continue
        measured = {e: (None if f is None else round(f, 3)) for e, f in fracs.items()}
        good = {e: f for e, f in fracs.items() if f is not None and f >= th["minVisibleFraction"]}
        bad = {e: f for e, f in fracs.items() if f is None or f < th["oneEyeVisibleFraction"]}
        if stereo and good and bad and len(good) == 1:
            out.append(finding("target_one_eye_only", "fail", view, target=t.id, subject=t.subject,
                               measured={"visibleFraction": measured},
                               threshold={"minVisibleFraction": th["minVisibleFraction"],
                                          "oneEyeVisibleFraction": th["oneEyeVisibleFraction"]},
                               evidence="stereo_capture",
                               note="Visible to one eye and hidden from the other (a near edge, pillar or frame cuts it). "
                                    "A mono capture cannot see this. Whether it is uncomfortable or just missed needs the headset."))
            continue
        worst = min((f for f in fracs.values() if f is not None), default=0.0)
        if worst < th["minVisibleFraction"]:
            out.append(finding("target_occluded", "fail", view, target=t.id, subject=t.subject,
                               measured={"visibleFraction": measured},
                               threshold={"minVisibleFraction": th["minVisibleFraction"]},
                               evidence="stereo_capture" if stereo else "mono_capture",
                               note="Target is in the frame but mostly covered (for example a surface under a slab)."))
    return out


def check_contrast(cap: Capture, th: dict) -> list:
    """Figure/ground contrast for residents, hazards, wayfinding and interactive targets."""
    view = cap.view_id
    out = []
    for t in cap.targets:
        if not t.required or t.role in ("decorative", "structure"):
            continue
        eye = "mono" if "mono" in cap.eyes else "left"
        if eye not in cap.eyes:
            continue
        vis = _visible(cap, eye, t)
        if not vis:
            continue
        img = cap.eyes[eye]["color"]
        w, h = img.width, img.height
        xs = [i % w for i in vis]
        ys = [i // w for i in vis]
        x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
        pad = max(2, round(0.15 * max(x1 - x0, y1 - y0)))
        others = set()
        for o in cap.targets:
            if o is not t:
                others |= (_visible(cap, eye, o) or set())
        ring = _rect_pixels((x0 - pad, y0 - pad, x1 + pad, y1 + pad), w, h) - vis - others
        if not ring:
            continue
        lt = sum(_luminance(img.px[i]) for i in vis) / len(vis)
        lr = sum(_luminance(img.px[i]) for i in ring) / len(ring)
        ratio = (max(lt, lr) + 0.05) / (min(lt, lr) + 0.05)
        if ratio < th["minContrastRatio"]:
            out.append(finding("low_contrast", "warn", view, eye=eye, target=t.id, subject=t.subject,
                               measured={"contrastRatio": round(ratio, 2), "targetLuminance": round(lt, 4),
                                         "surroundLuminance": round(lr, 4)},
                               threshold={"minContrastRatio": th["minContrastRatio"]},
                               confidence="medium", evidence="headset",
                               note="Mean luminance contrast against a ring around the target is below the flat-screen "
                                    "3:1 figure. Colour, motion and depth can still separate it; lenses and the Quest "
                                    "panel change contrast. Treat as a prompt to look, not a verdict."))
    return out


def check_camera(cap: Capture, th: dict) -> list:
    view = cap.view_id
    out = []
    pos = cap.camera.get("pos")
    if pos:
        for b in cap.blockers:
            if all(b["min"][k] < pos[k] < b["max"][k] for k in range(3)):
                out.append(finding("camera_inside_geometry", "fail", view,
                                   measured={"cameraPos": pos, "blocker": b["id"], "min": b["min"], "max": b["max"]},
                                   note="The capture camera is inside a solid volume (for example under a ramp). "
                                        "The view is not one a player can stand in."))
    for eye, files in cap.eyes.items():
        img = files["color"]
        tol = th["flatColourTolerance"]
        buckets = {}
        for p in img.px:
            key = (p[0] // (tol + 1), p[1] // (tol + 1), p[2] // (tol + 1))
            buckets[key] = buckets.get(key, 0) + 1
        frac = max(buckets.values()) / len(img.px)
        if frac > th["blockedFrameFraction"]:
            inside = any(f["code"] == "camera_inside_geometry" for f in out)
            out.append(finding("view_possibly_blocked", "warn", view, eye=eye,
                               measured={"largestFlatColourFraction": round(frac, 3)},
                               threshold={"blockedFrameFraction": th["blockedFrameFraction"]},
                               confidence="medium" if inside else "low",
                               note="One flat colour fills most of the frame. True positive under ramps and inside walls; "
                                    "false positive when the view legitimately faces a plain wall, sky or fog."))
            break
    return out


# ---------------------------------------------------------------- 4. did the right thing change?

def _changed(before_img, after_img, th):
    lim = th["pixelDelta"] * 255
    return [max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2])) > lim
            for a, b in zip(before_img.px, after_img.px)]


def check_change(before: Capture, after: Capture, th: dict, matched: bool) -> tuple:
    view = after.view_id
    out = []
    naive = {}
    if set(before.eyes) != set(after.eyes):
        return out, naive
    b_targets = {t.id: t for t in before.targets}
    for eye in after.eyes:
        bi, ai = before.eyes[eye]["color"], after.eyes[eye]["color"]
        if (bi.width, bi.height) != (ai.width, ai.height):
            return out, naive
        w, h = ai.width, ai.height
        changed = _changed(bi, ai, th)
        n_changed = sum(changed)
        whole = n_changed / len(changed)
        naive[eye] = {"changedFraction": round(whole, 4),
                      "wouldSay": "changed" if whole > th["naiveChangedRatio"] else "unchanged"}
        covered = set()
        target_verdicts = []
        for t in after.targets:
            bt = b_targets.get(t.id)
            region = set()
            for cap, tt in ((after, t), (before, bt)):
                if tt is None:
                    continue
                v = _visible(cap, eye, tt)
                if v is None and eye in tt.bounds:
                    v = _rect_pixels(tt.bounds[eye], w, h)
                region |= (v or set())
            covered |= region
            if t.expect == "any" or not region:
                continue
            frac = sum(1 for i in region if changed[i]) / len(region)
            ok = frac >= th["targetChangedFraction"] if t.expect == "change" else frac < th["targetChangedFraction"]
            target_verdicts.append(ok)
            if not ok:
                code = "target_unchanged" if t.expect == "change" else "target_changed_unexpectedly"
                out.append(finding(code, "fail" if matched else "info", view, eye=eye, target=t.id, subject=t.subject,
                                   measured={"targetChangedFraction": round(frac, 3)},
                                   threshold={"targetChangedFraction": th["targetChangedFraction"]},
                                   confidence="high" if matched else "low",
                                   note=("The change this pass was meant to make did not show up on the target."
                                         if t.expect == "change" else "A target expected to stay the same changed.")
                                   + ("" if matched else " Views are not matched, so this is not trustworthy.")))
        for c in after.controls:
            if c["eye"] and c["eye"] != eye:
                continue
            px = _rect_pixels(c["rect"], w, h)
            frac = sum(1 for i in px if changed[i]) / len(px)
            if frac > th["controlChangedFraction"]:
                out.append(finding("control_changed", "fail" if matched else "info", view, eye=eye, target=c["id"],
                                   measured={"controlChangedFraction": round(frac, 3)},
                                   threshold={"controlChangedFraction": th["controlChangedFraction"]},
                                   note="A region that should never change between these captures changed (unfrozen "
                                        "animation, exposure, lighting or nondeterminism). Every other diff in this pair "
                                        "is suspect until it is explained."))
        ignored = set()
        for g in after.ignore:
            if g["eye"] and g["eye"] != eye:
                continue
            ignored |= _rect_pixels(g["rect"], w, h)
        outside = sum(1 for i, ch in enumerate(changed) if ch and i not in covered and i not in ignored)
        if n_changed and ignored:
            inside_ignored = sum(1 for i in ignored if changed[i])
            if inside_ignored:
                out.append(finding("change_in_ignored_region", "info", view, eye=eye,
                                   measured={"pixels": inside_ignored},
                                   note="Changes inside declared ignore regions (ambient animation) were left out."))
        if n_changed and target_verdicts and outside / n_changed > 0.5 and not all(target_verdicts):
            out.append(finding("whole_frame_diff_misleading", "warn" if matched else "info", view, eye=eye,
                               measured={"wholeFrameChangedFraction": round(whole, 4),
                                         "shareOfChangeOutsideTargets": round(outside / n_changed, 3)},
                               note="A whole-frame diff would report this pair as changed, but most of the change is "
                                    "outside every target and the targets themselves failed. Something unrelated "
                                    "(animation, a moved prop) is doing the changing."))
        elif n_changed and outside / n_changed > 0.5 and outside > th["naiveChangedRatio"] * len(changed):
            out.append(finding("change_outside_targets", "warn" if matched else "info", view, eye=eye,
                               measured={"shareOfChangeOutsideTargets": round(outside / n_changed, 3)},
                               confidence="medium",
                               note="Most changed pixels are outside the declared targets. Either declare what moved "
                                    "(target, control or ignore region) or find out why it changed."))
    return out, naive
