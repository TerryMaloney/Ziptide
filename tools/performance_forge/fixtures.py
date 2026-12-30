"""Original synthetic fixtures for the motion QA prototype. Deterministic: same code, same bytes.

Every fixture is built from scratch here (procedural walk, posted Dispatch clerk, hand-off to the
player, idle loop, hexapod tripod gait). Arms and legs are solved with an analytic two-bone IK so bone
lengths stay exact unless a fixture breaks them on purpose. Positive fixtures must pass; each negative
fixture introduces one realistic defect and lists the codes it must produce.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from . import vec as V

FPS = 30.0
DISPATCH_XF = {"pos": [2.0, 0.0, -1.0], "yawDeg": 90.0}
CONTRACTS_REL = "../../contracts"


# ------------------------------------------------------------- helpers ----
def smooth(s):
    s = max(0.0, min(1.0, s))
    return s * s * (3.0 - 2.0 * s)


def keyed(keys, f):
    """Smoothstep between (frame, value) keys; holds before the first and after the last."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            return V.lerp(a, b, smooth((f - f0) / (f1 - f0)) if f1 > f0 else 1.0)
    return keys[-1][1]


def norm(v):
    n = V.norm(v)
    return V.scale(v, 1.0 / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def ik2(s, t, a, b, pole):
    """Two-bone IK: shoulder/hip s, target t, bone lengths a, b. Returns (elbow, wrist). Clamps reach."""
    d_vec = V.sub(t, s)
    d = max(1e-6, min(V.norm(d_vec), a + b - 1e-6))
    u = norm(d_vec)
    cos_a = max(-1.0, min(1.0, (a * a + d * d - b * b) / (2 * a * d)))
    sin_a = math.sqrt(max(0.0, 1 - cos_a * cos_a))
    p = V.sub(pole, V.scale(u, V.dot(pole, u)))
    v = norm(p)
    elbow = V.add(s, V.add(V.scale(u, a * cos_a), V.scale(v, a * sin_a)))
    wrist = V.add(s, V.scale(u, d))
    return elbow, wrist


def r4(p):
    return [round(p[0], 4), round(p[1], 4), round(p[2], 4)]


def hinge_sign(tracks, a, b, c, axis):
    pa, pb, pc = tracks[a][0], tracks[b][0], tracks[c][0]
    n = V.cross(V.sub(pb, pa), V.sub(pc, pb))
    ax = V.sub(tracks[axis[1]][0], tracks[axis[0]][0])
    return 1 if V.dot(n, ax) > 0 else -1


def dump_clip(data: dict) -> str:
    """Stable, diff-friendly JSON: header keys pretty, one line per track."""
    head = {k: v for k, v in data.items() if k not in ("tracks", "props")}
    text = json.dumps(head, indent=1, sort_keys=False)
    parts = [text[:-2]]
    for key in ("tracks", "props"):
        if key not in data:
            continue
        rows = [f'  "{name}": {json.dumps(seq, separators=(",", ":"))}' for name, seq in data[key].items()]
        parts.append(f',\n "{key}": {{\n' + ",\n".join(rows) + "\n }")
    return "".join(parts) + "\n}\n"


def skeleton_entry(name, parent, role, offset=0.0):
    e = {"name": name, "parent": parent, "role": role}
    if offset:
        e["contactOffsetM"] = offset
    return e


def humanoid_joints(p=""):
    j = [skeleton_entry(f"{p}pelvis", None, "root"),
         skeleton_entry(f"{p}chest", f"{p}pelvis", "spine"),
         skeleton_entry(f"{p}head", f"{p}chest", "head")]
    for s in ("l", "r"):
        j += [skeleton_entry(f"{p}shoulder_{s}", f"{p}chest", f"shoulder_{s}"),
              skeleton_entry(f"{p}elbow_{s}", f"{p}shoulder_{s}", f"elbow_{s}"),
              skeleton_entry(f"{p}wrist_{s}", f"{p}elbow_{s}", f"hand_{s}"),
              skeleton_entry(f"{p}hip_{s}", f"{p}pelvis", f"hip_{s}"),
              skeleton_entry(f"{p}knee_{s}", f"{p}hip_{s}", f"knee_{s}"),
              skeleton_entry(f"{p}ankle_{s}", f"{p}knee_{s}", f"foot_{s}", 0.08),
              skeleton_entry(f"{p}toe_{s}", f"{p}ankle_{s}", f"toe_{s}", 0.02)]
    return j


def humanoid_hinges(tracks, p=""):
    hs = []
    for s in ("l", "r"):
        for hid, (a, b, c), axis in ((f"elbow_{s}", ("shoulder", "elbow", "wrist"), ("shoulder_l", "shoulder_r")),
                                     (f"knee_{s}", ("hip", "knee", "ankle"), ("hip_l", "hip_r"))):
            ja, jb, jc = f"{p}{a}_{s}", f"{p}{b}_{s}", f"{p}{c}_{s}"
            ax = [f"{p}{axis[0]}", f"{p}{axis[1]}"]
            hs.append({"id": f"{p}{hid}", "joints": [ja, jb, jc], "minDeg": 20.0, "maxDeg": 180.0,
                       "axisFrom": ax, "expectSign": hinge_sign(tracks, ja, jb, jc, ax)})
    return hs


# --------------------------------------------------------- posted clerk ----
R0, L0 = (0.25, 1.0, 0.25), (-0.25, 1.0, 0.25)
OFF = (0.0, 0.0, 0.02)          # prop centre sits 2 cm in front of the wrist joint while held
W_C = (0.35, 1.25, 0.40)
R_P = (0.12, 1.16, 0.30)
R_RACK = (0.45, 1.00, 0.30)
R_1 = (0.20, 1.05, 0.25)
R_DOCK = (0.30, 1.08, 0.38)
R_WIND = (0.05, 1.24, 0.38)
R_PRESS = (0.00, 1.10, 0.38)
R_LIFT = (0.10, 1.20, 0.35)
R_INS = (0.20, 1.15, 0.30)
R_SEND = (0.50, 1.22, 0.35)
CARRIER_HELD_AT_RP = V.add(R_P, OFF)
L_CAP = V.add(CARRIER_HELD_AT_RP, (0.0, 0.15, 0.0))
L_SLIP = V.sub(V.add(CARRIER_HELD_AT_RP, (0.0, 0.05, 0.0)), OFF)
L_OUT = (0.0, 1.30, 0.28)
L_INSP = (0.0, 1.18, 0.26)
L_INSP2 = (0.02, 1.20, 0.26)
L_PAD = (0.0, 1.00, 0.36)
L_HOLD = (0.0, 1.12, 0.30)
L_CAP2 = V.add(V.add(R_INS, OFF), (0.0, 0.15, 0.0))

R_KEYS = [(0, R0), (10, R0), (16, W_C), (22, W_C), (31, R_P), (42, R_P), (52, R_RACK), (54, R_RACK), (60, R_1),
          (81, R_1), (87, R_DOCK), (88, R_DOCK), (95, R_WIND), (98, R_PRESS), (99, R_PRESS), (104, R_LIFT),
          (109, R_DOCK), (111, R_DOCK), (121, R_RACK), (122, R_RACK), (128, R_INS), (130, R_INS), (136, R_SEND),
          (138, R_SEND), (148, R0), (150, R0)]
L_KEYS = [(0, L0), (25, L0), (37, L_CAP), (39, L_CAP), (41, L_SLIP), (46, L_OUT), (52, L_INSP), (63, L_INSP2),
          (75, L_INSP), (80, L_PAD), (82, L_PAD), (92, L0), (108, L0), (114, L_PAD), (115, L_PAD), (123, L_HOLD),
          (129, L_CAP2), (131, L_CAP2), (143, L0), (150, L0)]
PHASES = {"catch.receive": [17, 22], "catch.settle": [22, 28], "extract.present": [28, 34], "extract.open": [34, 40],
          "extract.pull": [41, 46], "extract.park": [47, 54], "inspect.raise": [47, 52], "inspect.read": [52, 75],
          "stamp.lay": [75, 83], "stamp.fetch": [87, 90], "stamp.press": [98, 99], "stamp.stow": [104, 111],
          "stamp.pick": [114, 117], "route.grab": [121, 124], "route.insert": [124, 131], "route.send": [134, 138]}


def body_frames(n, r_keys, l_keys, *, shoulder_y=1.42, arm=(0.31, 0.28), pole_fn=None, wrist_fn=None,
                jitter=None, retarget_scale=None, p="worker:"):
    """Posted worker: legs planted, breathing torso, arms solved by IK toward keyed wrist targets."""
    tr = {}
    for f in range(n):
        t = f / FPS
        b = 0.004 * math.sin(2 * math.pi * t / 2.0)
        k = shoulder_y / 1.42
        jit = (jitter(f), 0.0, 0.0) if jitter else (0.0, 0.0, 0.0)
        pts = {"pelvis": (0.0, 0.95 * k, 0.0), "chest": (0.0, 1.25 * k + b, 0.02), "head": (0.0, 1.62 * k + b, 0.06)}
        for s, sx in (("l", -1.0), ("r", 1.0)):
            sh = (sx * 0.19, shoulder_y + b, 0.05)
            target = keyed(r_keys if s == "r" else l_keys, f)
            if retarget_scale is not None:   # replay the adult pose on a smaller body: pose kept, contact lost
                adult_sh = (sx * 0.19, 1.42 + b, 0.05)
                target = V.add(sh, V.scale(V.sub(target, adult_sh), retarget_scale))
            pole = pole_fn(s, f) if pole_fn else (sx * 0.4, -1.0, -0.3)
            el, wr = ik2(sh, target, arm[0], arm[1], pole)
            if wrist_fn:
                wr = wrist_fn(s, f, el, wr)
            hip = (sx * 0.10, 0.90 * k, 0.0)
            ank = (sx * 0.12, 0.08, 0.02)
            kn, ank = ik2(hip, ank, 0.45 * k, 0.45 * k, (0.0, 0.0, 1.0))
            pts.update({f"shoulder_{s}": sh, f"elbow_{s}": el, f"wrist_{s}": wr, f"hip_{s}": hip, f"knee_{s}": kn,
                        f"ankle_{s}": ank, f"toe_{s}": V.add(ank, (0.0, -0.06, 0.14))})
        for name, pos in pts.items():
            tr.setdefault(p + name, []).append(V.add(pos, jit))
    return tr


def held(track, off=OFF):
    return [V.add(w, off) for w in track]


def dispatch_props(tr, n, *, stamp_slip=None, carrier_path=None, p="worker:"):
    R, L = tr[p + "wrist_r"], tr[p + "wrist_l"]
    carrier, slip, stamp = [], [], []
    top = (0.35, 1.55, 0.42)
    for f in range(n):
        # carrier
        if carrier_path is not None and f <= carrier_path["attach"] - 1:
            c = keyed(carrier_path["keys"], f)
        elif f < 8:
            c = top
        elif f < 17:
            c = V.lerp(top, V.add(R[17], OFF), smooth((f - 8) / 9.0))
        elif f <= 53:
            c = V.add(R[f], OFF)
        elif f < 121:
            c = V.add(R[53], OFF)
        elif f <= 137:
            c = V.add(R[f], OFF)
        else:
            c = V.add(V.add(R[137], OFF), (0.0, 0.5 * smooth((f - 137) / 7.0), 0.0))
        carrier.append(c)
    for f in range(n):
        if f <= 40:
            s = V.add(carrier[f], (0.0, 0.05, 0.0))
        elif f <= 81:
            s = V.add(L[f], OFF)
        elif f < 114:
            s = V.add(L[81], OFF)
        elif f <= 130:
            s = V.add(L[f], OFF)
        else:
            inside = V.add(carrier[f], (0.0, 0.05, 0.0))
            s = V.lerp(V.add(L[130], OFF), inside, smooth((f - 130) / 4.0))
        slip.append(s)
    dock = V.add(R_DOCK, OFF)
    for f in range(n):
        if f < 87:
            st = dock
        elif f <= 110:
            st = V.add(R[f], OFF)
            if stamp_slip:
                st = V.add(st, stamp_slip(f))
        else:
            st = V.add(R[110], OFF)
        stamp.append(st)
    return {"carrier": carrier, "slip": slip, "stamp": stamp}


def to_world_all(tracks):
    return {k: [r4(V.to_world(pt, tuple(DISPATCH_XF["pos"]), DISPATCH_XF["yawDeg"])) for pt in seq] for k, seq in tracks.items()}


def world_box(lo, hi):
    corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    w = [V.to_world(c, tuple(DISPATCH_XF["pos"]), DISPATCH_XF["yawDeg"]) for c in corners]
    return [r4(tuple(min(c[i] for c in w) for i in range(3))), r4(tuple(max(c[i] for c in w) for i in range(3)))]


def plants(n, p="worker:"):
    return [{"id": f"plant_{j}", "joint": f"{p}{j}", "kind": "plant", "frames": [0, n - 1], "target": {"floor": True}}
            for j in ("ankle_l", "ankle_r", "toe_l", "toe_r")]


def dispatch_clip(clip_id, *, note, extra_colliders=(), **kw):
    n = 151
    prop_kw = {k: kw.pop(k) for k in ("stamp_slip", "carrier_path") if k in kw}
    tr = body_frames(n, kw.pop("r_keys", R_KEYS), kw.pop("l_keys", L_KEYS), **kw)
    props = dispatch_props(tr, n, **prop_kw)
    carrier_free = [[8, 16]] if "carrier_path" not in prop_kw else [[8, prop_kw["carrier_path"]["attach"] - 1]]
    attach_carrier = 17 if "carrier_path" not in prop_kw else prop_kw["carrier_path"]["attach"]
    wtr, wprops = to_world_all(tr), to_world_all(props)
    colliders = [{"id": "dispatch_counter", "min": None, "max": None}]
    colliders[0]["min"], colliders[0]["max"] = world_box((-0.8, 0.0, 0.30), (0.8, 0.98, 0.70))
    for cid, lo, hi in extra_colliders:
        a, b = world_box(lo, hi)
        colliders.append({"id": cid, "min": a, "max": b})
    data = {
        "schema": "ziptide.motion_clip/1",
        "clipId": clip_id,
        "subject": "w001.dispatch.clerk",
        "note": note,
        "source": {"kind": "synthetic", "tool": "tools/performance_forge/fixtures.py"},
        "fps": FPS, "frameCount": n, "loop": False, "inPlace": True,
        "performer": "humanoid_adult",
        "skeleton": {"joints": humanoid_joints("worker:"), "hinges": humanoid_hinges(tr, "worker:")},
        "environment": {"floorY": 0.0, "colliders": colliders},
        "contacts": plants(n),
        "attachments": [
            {"prop": "carrier", "joint": "worker:wrist_r", "frames": [attach_carrier, 53]},
            {"prop": "slip", "joint": "worker:wrist_l", "frames": [41, 81]},
            {"prop": "stamp", "joint": "worker:wrist_r", "frames": [87, 110]},
            {"prop": "slip", "joint": "worker:wrist_l", "frames": [114, 130]},
            {"prop": "carrier", "joint": "worker:wrist_r", "frames": [121, 137]}],
        "freeProps": [{"prop": "carrier", "frames": carrier_free[0], "reason": "falling out of the tube"},
                      {"prop": "carrier", "frames": [138, n - 1], "reason": "sucked into the send tube"},
                      {"prop": "slip", "frames": [0, 40], "reason": "inside the carrier"},
                      {"prop": "slip", "frames": [131, n - 1], "reason": "inside the carrier"}],
        "intentWindows": [{"intent": "strike", "frames": [93, 99]}],
        "interaction": {
            "object": f"{CONTRACTS_REL}/dispatch_station.interaction.json",
            "library": f"{CONTRACTS_REL}/action_library.json",
            "objectId": "dispatch.tube_station", "slot": "clerk", "objectTransform": DISPATCH_XF,
            "effectorJoints": {"hand_dominant": "worker:wrist_r", "hand_support": "worker:wrist_l"},
            "reachFrom": {"hand_dominant": "worker:shoulder_r", "hand_support": "worker:shoulder_l"},
            "phaseMarkers": PHASES},
        "tracks": wtr,
        "props": wprops,
    }
    return data


# ---------------------------------------------------------------- walk ----
def walk_clip(clip_id, *, note, slide=None, lift=None, sink=None, allow=None, settle=None, n=61):
    v, T, stance = 1.2, 1.0, 0.6
    offsets = {"l": 0.0, "r": 0.5}

    def stance_shift(side, k, prog):
        dz = dy = 0.0
        if slide and slide[0] == side and slide[1] == k:
            dz += slide[2] * prog
        if settle and settle[0] == side and settle[1] == k:
            dz += settle[2] * prog
        if allow and allow[0] == side and allow[1] == k:
            dz += allow[2] * prog
        if lift and lift[0] == side and lift[1] == k:
            dy += lift[2]
        if sink and sink[0] == side and sink[1] == k:
            dy -= sink[2]
        return dz, dy

    def foot(side, t):
        o = offsets[side]
        ph = t / T + o
        k = math.floor(ph)
        phi = ph - k
        x = 0.11 if side == "r" else -0.11

        def plant(kk, prog):
            t_s = (kk - o) * T
            z0 = v * (t_s + 0.3 * T)
            dz, dy = stance_shift(side, kk, prog)
            return (x, 0.08 + dy, z0 + dz)
        if phi < stance:
            return plant(k, phi / stance), k, True
        s = (phi - stance) / (1 - stance)
        a, b = plant(k, 1.0), plant(k + 1, 0.0)
        pos = V.lerp(a, b, smooth(s))
        return (pos[0], pos[1] + 0.10 * math.sin(math.pi * s), pos[2]), k, False

    tr, contacts, allow_w = {}, [], []
    stance_frames = {"l": {}, "r": {}}
    for f in range(n):
        t = f / FPS
        pel = (0.0, 0.86 + 0.015 * math.cos(4 * math.pi * t), v * t)
        chest = V.add(pel, (0.0, 0.30, 0.02))
        pts = {"pelvis": pel, "chest": chest, "head": V.add(chest, (0.0, 0.37, 0.04))}
        for s, sx in (("l", -1.0), ("r", 1.0)):
            ank, k, planted = foot(s, t)
            if planted:
                stance_frames[s].setdefault(k, []).append(f)
            hip = V.add(pel, (sx * 0.10, -0.03, 0.0))
            kn, ank = ik2(hip, ank, 0.45, 0.45, (0.0, 0.0, 1.0))
            sh = V.add(chest, (sx * 0.19, 0.17, 0.03))
            th = 0.35 * math.sin(2 * math.pi * (t / T + offsets[s] + 0.5))
            el = V.add(sh, (0.0, -0.31 * math.cos(th), 0.31 * math.sin(th)))
            wr = V.add(el, (0.0, -0.28 * math.cos(th + 0.3), 0.28 * math.sin(th + 0.3)))
            pts.update({f"shoulder_{s}": sh, f"elbow_{s}": el, f"wrist_{s}": wr, f"hip_{s}": hip, f"knee_{s}": kn,
                        f"ankle_{s}": ank, f"toe_{s}": V.add(ank, (0.0, -0.06, 0.14))})
        for name, pos in pts.items():
            tr.setdefault(name, []).append(pos)
    for s in ("l", "r"):
        for k, fr in sorted(stance_frames[s].items()):
            if len(fr) < 2:
                continue
            for j in (f"ankle_{s}", f"toe_{s}"):
                contacts.append({"id": f"plant_{j}_{k}", "joint": j, "kind": "plant", "frames": [fr[0], fr[-1]],
                                 "target": {"floor": True}})
            if allow and allow[0] == s and allow[1] == k:
                allow_w += [{"joint": f"ankle_{s}", "frames": [fr[0], fr[-1]]}, {"joint": f"toe_{s}", "frames": [fr[0], fr[-1]]}]
    data = {
        "schema": "ziptide.motion_clip/1", "clipId": clip_id, "subject": "proto.walker", "note": note,
        "source": {"kind": "synthetic", "tool": "tools/performance_forge/fixtures.py"},
        "fps": FPS, "frameCount": n, "loop": False, "inPlace": False, "performer": "humanoid_adult",
        "skeleton": {"joints": humanoid_joints(), "hinges": humanoid_hinges(tr)},
        "environment": {"floorY": 0.0},
        "contacts": contacts,
        "tracks": {k: [r4(p) for p in seq] for k, seq in tr.items()},
    }
    if allow_w:
        data["allowSlide"] = allow_w
    return data


# ------------------------------------------------------------- hand-off ----
def handoff_clip(clip_id, *, note, short_m=0.0):
    n = 51
    l_keys = [(0, L_INSP), (5, L_INSP), (15, (0.05, 1.08, 0.46)), (30, (0.05, 1.08, 0.46)), (45, L0), (50, L0)]
    tr = body_frames(n, [(0, R0), (50, R0)], l_keys)
    L = tr["worker:wrist_l"]
    meet = V.add(V.add(L[24], OFF), OFF)
    stop = V.add(meet, (0.0, 0.05 * (short_m > 0), short_m))
    p_keys = [(0, (0.05, 1.15, 1.10)), (10, (0.05, 1.15, 1.10)), (22, stop), (25, stop), (40, (0.10, 1.20, 1.10)), (50, (0.10, 1.20, 1.10))]
    hand = [keyed(p_keys, f) for f in range(n)]
    slip = [V.add(L[f], OFF) if f < 24 else V.sub(hand[f], OFF) for f in range(n)]
    tr["player:hand_r"] = hand
    joints = humanoid_joints("worker:") + [skeleton_entry("player:hand_r", None, "hand_r")]
    wtr, wprops = to_world_all(tr), to_world_all({"slip": slip})
    return {
        "schema": "ziptide.motion_clip/1", "clipId": clip_id, "subject": "w001.dispatch.clerk", "note": note,
        "source": {"kind": "synthetic", "tool": "tools/performance_forge/fixtures.py"},
        "fps": FPS, "frameCount": n, "loop": False, "inPlace": True, "performer": "humanoid_adult",
        "skeleton": {"joints": joints, "hinges": humanoid_hinges(tr, "worker:")},
        "environment": {"floorY": 0.0},
        "contacts": plants(n) + [{"id": "offer_grip", "joint": "worker:wrist_l", "kind": "grip", "frames": [15, 23],
                                  "target": {"prop": "slip"}, "socket": "dispatch.exchange"}],
        "attachments": [{"prop": "slip", "joint": "worker:wrist_l", "frames": [0, 23]},
                        {"prop": "slip", "joint": "player:hand_r", "frames": [24, n - 1]}],
        "handoffs": [{"id": "slip_to_player", "prop": "slip", "from": "worker:wrist_l", "to": "player:hand_r", "frame": 24, "maxGapM": 0.08}],
        "tracks": wtr, "props": wprops,
    }


# ----------------------------------------------------------------- idle ----
def idle_clip(clip_id, *, note, miss=(0.0, 0.0, 0.0)):
    n = 61
    end = V.add(R0, miss)
    r_keys = [(0, R0), (8, R0), (30, (0.30, 1.10, 0.30)), (50, end), (60, end)]
    tr = body_frames(n, r_keys, [(0, L0), (60, L0)])
    return {
        "schema": "ziptide.motion_clip/1", "clipId": clip_id, "subject": "w001.dispatch.clerk", "note": note,
        "source": {"kind": "synthetic", "tool": "tools/performance_forge/fixtures.py"},
        "fps": FPS, "frameCount": n, "loop": True, "inPlace": True, "performer": "humanoid_adult",
        "skeleton": {"joints": humanoid_joints("worker:"), "hinges": humanoid_hinges(tr, "worker:")},
        "environment": {"floorY": 0.0},
        "contacts": plants(n),
        "tracks": {k: [r4(p) for p in seq] for k, seq in tr.items()},
    }


# -------------------------------------------------------------- hexapod ----
LEGS = {"fl": (-1, 0.25, 0.0), "ml": (-1, 0.0, 0.5), "bl": (-1, -0.25, 0.0),
        "fr": (1, 0.25, 0.5), "mr": (1, 0.0, 0.0), "br": (1, -0.25, 0.5)}


def hexapod_clip(clip_id, *, note, slide=None):
    n, v, T, stance = 73, 0.5, 0.8, 0.5
    tr = {}
    for f in range(n):
        t = f / FPS
        body = (0.0, 0.35 + 0.01 * math.sin(4 * math.pi * t / T), v * t)
        tr.setdefault("body", []).append(body)
        for leg, (sx, hz, o) in LEGS.items():
            hip = V.add(body, (sx * 0.2, 0.0, hz))
            ph = t / T + o
            k = math.floor(ph)
            phi = ph - k

            def plant(kk, prog):
                z = v * ((kk - o) * T + 0.5 * stance * T) + hz
                if slide and slide[0] == leg and slide[1] == kk:
                    z += slide[2] * prog
                return (sx * 0.45, 0.02, z)
            if phi < stance:
                foot = plant(k, phi / stance)
            else:
                s = (phi - stance) / (1 - stance)
                pos = V.lerp(plant(k, 1.0), plant(k + 1, 0.0), smooth(s))
                foot = (pos[0], pos[1] + 0.08 * math.sin(math.pi * s), pos[2])
            kn, foot = ik2(hip, foot, 0.25, 0.30, (sx * 0.5, 1.0, 0.0))
            for name, pos in ((f"hip_{leg}", hip), (f"knee_{leg}", kn), (f"foot_{leg}", foot)):
                tr.setdefault(name, []).append(pos)
    joints = [skeleton_entry("body", None, "root")]
    for leg in LEGS:
        joints += [skeleton_entry(f"hip_{leg}", "body", "hip"), skeleton_entry(f"knee_{leg}", f"hip_{leg}", "knee"),
                   skeleton_entry(f"foot_{leg}", f"knee_{leg}", f"foot_{leg}", 0.02)]
    return {
        "schema": "ziptide.motion_clip/1", "clipId": clip_id, "subject": "proto.hexapod_scuttler", "note": note,
        "source": {"kind": "synthetic", "tool": "tools/performance_forge/fixtures.py"},
        "fps": FPS, "frameCount": n, "loop": False, "inPlace": False, "performer": "creature.hexapod",
        "skeleton": {"joints": joints},
        "environment": {"floorY": 0.0},
        "tracks": {k: [r4(p) for p in seq] for k, seq in tr.items()},
    }


# -------------------------------------------------------------- catalog ----
def _hyper_pole(s, f):
    """Left elbow pole swings from down, out through the side, to up (bends the elbow the wrong way)."""
    if s != "l":
        return (0.4, -1.0, -0.3)
    w = smooth((f - 48) / 14.0) if f <= 63 else 1.0 - smooth((f - 64) / 14.0)
    a = math.pi * w
    return (-math.sin(a), -math.cos(a), -0.3 * math.cos(a))


def _stretch(s, f, el, wr):
    if s == "r" and 133 <= f <= 139:
        return V.add(el, V.scale(V.sub(wr, el), 1.12))
    return wr


def _pop_keys():
    keys = [k for k in R_KEYS if k[0] != 70] + [(69, R_1), (70, V.add(R_1, (0.15, 0.0, 0.0))), (71, R_1)]
    return sorted(keys, key=lambda k: k[0])


def _missed_cap_keys():
    off = V.add(L_CAP, (-0.10, 0.0, -0.05))
    return [(f, off if f in (37, 39) else p) for f, p in L_KEYS]


def cases():
    """name -> (clip dict, expected dict)."""
    out = {}

    def add(name, clip, verdict, codes, why):
        out[name] = (clip, {"verdict": verdict, "codes": sorted(codes), "why": why})

    add("01_walk_clean", walk_clip("walk_clean", note="procedural walk, 1.2 m/s, planted feet"), "pass", [],
        "positive control: feet stay planted through every stance")
    add("02_walk_foot_slide", walk_clip("walk_foot_slide", note="left foot skates 9 cm in its second stance",
                                        slide=("l", 1, 0.09)), "fail", ["foot_slide"], "planted foot drifts")
    add("03_walk_floating", walk_clip("walk_floating", note="right foot hovers 7 cm through a stance",
                                      lift=("r", 1, 0.07)), "fail", ["foot_float"], "authored plant but no ground contact")
    add("04_walk_floor_penetration", walk_clip("walk_floor_penetration", note="left foot sinks 5 cm into the floor",
                                               sink=("l", 1, 0.05)), "fail", ["floor_penetration"], "foot below the floor")
    add("05_walk_skid_allowed", walk_clip("walk_skid_allowed", note="authored skid stop (allowSlide) and a 1.5 cm settle",
                                          allow=("r", 1, 0.06), settle=("l", 1, 0.015)), "pass", [],
        "false-positive guard: declared skid and sub-threshold settle are not failures")
    add("06_dispatch_clean", dispatch_clip("dispatch_clean", note="posted clerk: catch, extract, inspect, stamp, route"),
        "pass", [], "positive control: every contact derived from the Dispatch contract is met")
    add("07_dispatch_retarget_without_ik", dispatch_clip(
        "dispatch_retarget_without_ik", note="adult clip replayed on a 1.55 m body with no socket IK",
        shoulder_y=1.26, arm=(0.26, 0.23), retarget_scale=0.83), "fail", ["discontinuity", "missed_contact"],
        "pose survives the retarget, fixed-socket contacts do not; the stamp snaps from its dock into the misplaced hand")
    add("08_dispatch_tube_out_of_reach", dispatch_clip(
        "dispatch_tube_out_of_reach", note="tube mouth placed 1.95 m up: the carrier passes out of reach",
        carrier_path={"attach": 22, "keys": [(8, (0.35, 2.25, 0.55)), (17, (0.35, 1.95, 0.55)), (21, V.add(W_C, OFF))]}),
        "fail", ["unreachable_grip"], "catch window starts with the carrier beyond arm reach")
    add("09_dispatch_detached_stamp", dispatch_clip(
        "dispatch_detached_stamp", note="stamp slides 6 cm in the hand while lifting",
        stamp_slip=lambda f: (0.0, -0.06 * (smooth((f - 99) / 4.0) - smooth((f - 104) / 4.0)), 0.0) if 99 <= f <= 108 else (0.0, 0.0, 0.0)),
        "fail", ["detached_tool"], "tool leaves the hand without a release")
    add("10_dispatch_missed_cap", dispatch_clip("dispatch_missed_cap", note="left hand opens the carrier 11 cm short of the cap",
                                                l_keys=_missed_cap_keys()), "fail", ["missed_contact"], "touch never lands")
    add("11_dispatch_elbow_reverse", dispatch_clip("dispatch_elbow_reverse", note="left elbow pole flips up while reading",
                                                   pole_fn=_hyper_pole), "fail", ["joint_limit"], "elbow bends the wrong way")
    add("12_dispatch_pop", dispatch_clip("dispatch_pop", note="one-frame 15 cm jump of the right hand", r_keys=_pop_keys()),
        "fail", ["discontinuity"], "single-frame pop")
    add("13_dispatch_jitter", dispatch_clip("dispatch_jitter", note="whole body shivers 2 cm per frame for half a second",
                                            jitter=lambda f: 0.02 * (1 if f % 2 else -1) if 60 <= f <= 75 else 0.0),
        "warn", ["accel_spike"], "jitter shows as acceleration spikes, not foot slide")
    add("14_dispatch_shelf_penetration", dispatch_clip(
        "dispatch_shelf_penetration", note="a pigeonhole shelf sits on the reach path to the stamp dock",
        extra_colliders=[("pigeonhole_shelf", (0.22, 1.02, 0.28), (0.40, 1.12, 0.34))]),
        "fail", ["collider_penetration"], "arm passes through set dressing")
    add("15_dispatch_forearm_stretch", dispatch_clip("dispatch_forearm_stretch", note="right forearm stretched 12% to reach the send tube",
                                                     wrist_fn=_stretch), "fail", ["bone_stretch"], "IK stretch instead of a lean")
    add("16_handoff_clean", handoff_clip("handoff_clean", note="clerk passes the slip into the player's hand"), "pass", [],
        "positive control: hands meet, ownership swaps at the hand-off frame")
    add("17_handoff_mismatch", handoff_clip("handoff_mismatch", note="player hand stops 25 cm short but the slip swaps anyway",
                                            short_m=0.25), "fail", ["handoff_gap", "handoff_prop_jump"], "prop teleports between hands")
    add("18_idle_loop_clean", idle_clip("idle_loop_clean", note="idle with a sleeve tug, closed loop"), "pass", [],
        "positive control: last frame repeats the first")
    add("19_idle_loop_seam", idle_clip("idle_loop_seam", note="sleeve tug ends 7 cm from where it began", miss=(0.07, 0.03, 0.0)),
        "fail", ["loop_seam"], "loop does not close")
    add("20_hexapod_clean", hexapod_clip("hexapod_clean", note="tripod gait, contacts found from foot height"), "pass", [],
        "positive control for a non-humanoid with no authored contacts")
    add("21_hexapod_slide", hexapod_clip("hexapod_slide", note="middle-right foot skates 7 cm", slide=("mr", 1, 0.07)),
        "fail", ["foot_slide"], "creature foot skate found without authored contacts")
    return out


def write_all(folder: Path) -> list:
    folder = Path(folder)
    names = []
    for name, (clip, expected) in cases().items():
        d = folder / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "clip.json").write_text(dump_clip(clip), encoding="utf-8")
        (d / "expected.json").write_text(json.dumps(expected, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        names.append(name)
    return names
