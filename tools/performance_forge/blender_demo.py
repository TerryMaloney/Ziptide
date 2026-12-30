"""Contract to clip in Blender: generate a first-pass stamp clip from the Dispatch contract, export it.

Shows the automation the Pilot 64 pipeline proposes, end to end, in real Blender:
  1. read the station sockets and the stamp verb's phase timing from the contracts;
  2. build a small posted-worker rig (any body size) with an IK arm and a prop that attaches by
     constraint, key the IK target at the contract's sockets with the verb's timing scaled by a
     personality tempo;
  3. export FBX for Unity and a sampled ziptide.motion_clip/1 JSON with phase markers;
  4. the motion checker then derives the contract's contacts and checks them.

    blender -b -P tools/performance_forge/blender_demo.py -- --out DIR
    python3 tools/performance_forge/blender_demo.py --out DIR     # with the bpy module from PyPI

Synthetic rig, not a ZIPTIDE character. Tested with bpy 5.3.1 (Blender as a Python module).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import blender_export_clip as bec  # noqa: E402

CONTRACTS = HERE.parent.parent / "docs" / "production" / "performance_forge" / "contracts"
OFF_U = (0.0, 0.0, 0.02)
BODIES = {
    "humanoid_adult": {"shoulder": 1.42, "arm": (0.31, 0.28), "scale": 1.0},
    "humanoid_short": {"shoulder": 1.26, "arm": (0.27, 0.245), "scale": 1.26 / 1.42},
}


def b(u):
    """Unity-style object space (x right, y up, z forward) to Blender (character faces -Y)."""
    return Vector((-u[0], -u[2], u[1]))


def build_rig(body):
    k, sh = body["scale"], body["shoulder"]
    a1, a2 = body["arm"]
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = "Clerk"
    eb = arm.data.edit_bones
    eb.remove(eb[0])

    def bone(name, head, tail, parent=None, role=None, offset=None, end_role=None, end_offset=None):
        e = eb.new(name)
        e.head, e.tail = b(head), b(tail)
        if parent:
            e.parent = eb[parent]
        return name, role, offset, end_role, end_offset

    # a slight rest bend (elbow back and out, forearm forward) tells Blender's IK which way the elbow
    # goes; the pole-target route missed the target by 12 cm in Blender 5.3 in this setup (see 03 §4)
    shoulder = Vector((0.19, sh, 0.05))
    elbow = shoulder + Vector((0.03, -1.0, -0.12)).normalized() * a1
    wrist = elbow + Vector((0.0, -1.0, 0.25)).normalized() * a2
    tip = wrist + Vector((0.0, -0.3, 1.0)).normalized() * 0.08
    shoulder, elbow, wrist, tip = (tuple(v) for v in (shoulder, elbow, wrist, tip))
    spec = [
        bone("pelvis", (0, 0.95 * k, 0), (0, 1.25 * k, 0.02), role="root"),
        bone("chest", (0, 1.25 * k, 0.02), (0, sh, 0.04), "pelvis", role="spine"),
        bone("head", (0, sh, 0.04), (0, 1.62 * k, 0.06), "chest", role="head"),
        bone("upperarm_r", shoulder, elbow, "chest", role="shoulder_r"),
        bone("forearm_r", elbow, wrist, "upperarm_r", role="elbow_r"),
        bone("hand_r", wrist, tip, "forearm_r", role="hand_r"),
        bone("thigh_l", (-0.1, 0.90 * k, 0), (-0.11, 0.48 * k, 0.04), "pelvis", role="hip_l"),
        bone("shin_l", (-0.11, 0.48 * k, 0.04), (-0.12, 0.08, 0.02), "thigh_l", role="knee_l"),
        bone("foot_l", (-0.12, 0.08, 0.02), (-0.12, 0.02, 0.16), "shin_l", role="foot_l", offset=0.08, end_role="toe_l", end_offset=0.02),
        bone("thigh_r", (0.1, 0.90 * k, 0), (0.11, 0.48 * k, 0.04), "pelvis", role="hip_r"),
        bone("shin_r", (0.11, 0.48 * k, 0.04), (0.12, 0.08, 0.02), "thigh_r", role="knee_r"),
        bone("foot_r", (0.12, 0.08, 0.02), (0.12, 0.02, 0.16), "shin_r", role="foot_r", offset=0.08, end_role="toe_r", end_offset=0.02),
    ]
    bpy.ops.object.mode_set(mode="OBJECT")
    for name, role, offset, end_role, end_offset in spec:
        bd = arm.data.bones[name]
        if role:
            bd["zt_role"] = role
        if offset is not None:
            bd["zt_contact_offset"] = offset
        if end_role:
            bd["zt_end_role"] = end_role
        if end_offset is not None:
            bd["zt_end_contact_offset"] = end_offset
    return arm


def add_empty(name, loc):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    return ob


def key_loc(ob, frame, loc):
    ob.location = loc
    ob.keyframe_insert("location", frame=frame)


def generate(body_id, tempo, out_dir, label):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    lib = json.loads((CONTRACTS / "action_library.json").read_text())["actions"]
    station = json.loads((CONTRACTS / "dispatch_station.interaction.json").read_text())
    sock = {k: v["pos"] for k, v in station["sockets"].items()}
    phases = {p["id"]: p for p in lib["stamp"]["phases"]}

    def dur(pid):   # midpoint of the verb's range, scaled by personality tempo, in frames
        lo, hi = phases[pid]["durationS"]
        return max(2, round(30 * (lo + hi) / 2 / tempo))

    body = BODIES[body_id]
    arm = build_rig(body)
    target = add_empty("T_hand_r", (0, 0, 0))
    ik = arm.pose.bones["forearm_r"].constraints.new("IK")
    ik.target, ik.chain_count = target, 2

    rest = (0.25, 1.08, 0.18)
    dock_hand = (sock["stamp_dock"][0], sock["stamp_dock"][1] + 0.08, sock["stamp_dock"][2])
    wind = (0.05, sock["stamp_pad"][1] + 0.24, sock["stamp_pad"][2])
    press = (sock["stamp_pad"][0], sock["stamp_pad"][1] + 0.10, sock["stamp_pad"][2])
    lift = (0.10, 1.20, 0.35)
    f = 1
    keys, markers = [(f, rest)], {}
    f += 6
    keys.append((f, rest))
    f += dur("fetch")
    keys.append((f, dock_hand))
    attach = f
    keys.append((f + 2, dock_hand))
    markers["stamp.fetch"] = [f, f + 2]
    f += 2
    f_w = f + dur("windup")
    keys.append((f_w, wind))
    f_p = f_w + dur("press")
    keys.append((f_p, press))
    keys.append((f_p + 2, press))
    markers["stamp.press"] = [f_p, f_p + 2]
    f = f_p + 2 + dur("lift")
    keys.append((f, lift))
    f += dur("stow")
    keys.append((f, dock_hand))
    release = f + 1
    keys.append((f + 2, dock_hand))
    markers["stamp.stow"] = [f, f + 2]
    f += 2 + 12
    keys.append((f, rest))
    end = f + 4
    for frame, u in keys:
        key_loc(target, frame, b(u))
    scene.frame_start, scene.frame_end = 1, end

    # the stamp: a root that follows the hand bone by constraint while held, with the prop as its child
    root = add_empty("stamp_root", b(dock_hand))
    stamp = add_empty("PROP_stamp", b(OFF_U))
    stamp.parent = root
    cl = root.constraints.new("COPY_LOCATION")
    cl.target, cl.subtarget = arm, "hand_r"
    for frame, val in ((1, 0.0), (attach, 1.0), (release, 0.0)):
        cl.influence = val
        cl.keyframe_insert("influence", frame=frame)
    _constant_influence(root)

    xf = {"pos": [0.0, 0.0, 0.0], "yawDeg": 0.0}
    meta = {
        "subject": "w001.dispatch.clerk", "performer": body_id, "inPlace": True,
        "environment": {"floorY": 0.0, "colliders": [{"id": "dispatch_counter", "min": [-0.8, 0.0, 0.30], "max": [0.8, 0.98, 0.70]}]},
        "contacts": [{"id": f"plant_{j}", "joint": j, "kind": "plant", "frames": [1, end], "target": {"floor": True}}
                     for j in ("foot_l", "foot_r", "foot_l_end", "foot_r_end")],
        "attachments": [{"prop": "stamp", "joint": "hand_r", "frames": [attach, release - 1]}],
        "intentWindows": [{"intent": "strike", "frames": [f_w - 2, f_p + 2]}],
        "interaction": {"object": "../contracts/dispatch_station.interaction.json", "library": "../contracts/action_library.json",
                        "objectId": "dispatch.tube_station", "slot": "clerk", "objectTransform": xf,
                        "effectorJoints": {"hand_dominant": "hand_r"}, "reachFrom": {"hand_dominant": "upperarm_r"},
                        "phaseMarkers": markers},
    }
    arm["zt_clip"] = json.dumps(meta)
    out_dir.mkdir(parents=True, exist_ok=True)
    clip_path = out_dir / f"{label}.clip.json"
    bec.export_clip(arm, clip_path, clip_id=f"dispatch.clerk.stamp.{label}")
    bec.export_fbx_for_unity(out_dir / f"{label}.fbx")
    return clip_path


def _constant_influence(ob):
    """Make the attach switch instant on any Blender version (4.x fcurves or 5.x layered actions)."""
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    curves = []
    act = ad.action
    if hasattr(act, "fcurves"):
        curves = list(act.fcurves)
    if not curves and hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    curves += list(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    out = Path(args.out)
    for body_id, tempo, label in (("humanoid_adult", 1.25, "adult_brisk_veteran"), ("humanoid_short", 0.8, "short_careful_rookie")):
        p = generate(body_id, tempo, out, label)
        print(f"wrote {p} and {p.with_suffix('').with_suffix('.fbx').name}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(argv)
