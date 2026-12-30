"""Blender side of the Performance Forge: sample a baked action into `ziptide.motion_clip/1` JSON.

Runs inside Blender (or with the `bpy` module from PyPI). Tested in this PR with bpy 5.3.1 through
tools/performance_forge/blender_demo.py; not yet run on a real ZIPTIDE character.

    import blender_export_clip as bec
    bec.export_clip(bpy.data.objects["Armature"], "out/clip.json", clip_id="dispatch.clerk.stamp")

What it writes, per frame from scene.frame_start to scene.frame_end:
  - every pose bone's head in world space (the joint), named by the bone; leaf bones also write their
    tail as '<bone>_end' (fingertip, toe tip);
  - every object whose name starts with 'PROP_' (evaluated world location), named without the prefix;
  - metadata from the armature's custom property 'zt_clip' (a JSON string): subject, performer,
    contacts, attachments, freeProps, handoffs, allowSlide, intentWindows, environment, interaction.
    Frame numbers in that JSON are Blender frames; they are shifted so frame_start becomes 0.
Bone custom properties: 'zt_role' (root, hand_r, foot_l, toe_l, ...), 'zt_contact_offset' (metres).

Axes: Blender is Z-up, right-handed; the clip is Unity-style Y-up, left-handed. With the default
Blender character facing -Y, Unity (x, y, z) = (-x, z, -y), which matches an FBX export with
axis_forward='-Z', axis_up='Y' as Unity imports it. Pass axes='blender' to keep raw Blender axes.
"""

from __future__ import annotations

import json

try:
    import bpy  # noqa: F401
except ImportError:  # pragma: no cover - only importable inside Blender
    bpy = None


def _to_unity(v):
    return (-v[0], v[2], -v[1])


def _r(v):
    return [round(float(v[0]), 4), round(float(v[1]), 4), round(float(v[2]), 4)]


def _shift(meta, start):
    """Shift every 'frames' pair and 'frame' value in the metadata so Blender frame_start becomes 0."""
    def walk(x):
        if isinstance(x, dict):
            out = {}
            for k, v in x.items():
                if k == "frames" and isinstance(v, list) and len(v) == 2:
                    out[k] = [int(v[0]) - start, int(v[1]) - start]
                elif k == "frame" and isinstance(v, (int, float)):
                    out[k] = int(v) - start
                elif k == "phaseMarkers" and isinstance(v, dict):
                    out[k] = {m: [int(a) - start, int(b) - start] for m, (a, b) in v.items()}
                else:
                    out[k] = walk(v)
            return out
        if isinstance(x, list):
            return [walk(i) for i in x]
        return x
    return walk(meta)


def export_clip(armature, out_path, *, clip_id, axes="unity", source_kind="blender_export"):
    scene = bpy.context.scene
    start, end = scene.frame_start, scene.frame_end
    fps = scene.render.fps / scene.render.fps_base
    conv = _to_unity if axes == "unity" else (lambda v: (v[0], v[1], v[2]))
    meta = json.loads(armature.get("zt_clip", "{}"))
    bones = armature.pose.bones
    joints, tracks = [], {}
    for pb in bones:
        b = pb.bone
        entry = {"name": pb.name, "parent": b.parent.name if b.parent else None, "role": b.get("zt_role")}
        if "zt_contact_offset" in b:
            entry["contactOffsetM"] = float(b["zt_contact_offset"])
        joints.append(entry)
        tracks[pb.name] = []
        if not b.children:
            end_entry = {"name": f"{pb.name}_end", "parent": pb.name, "role": b.get("zt_end_role")}
            if "zt_end_contact_offset" in b:
                end_entry["contactOffsetM"] = float(b["zt_end_contact_offset"])
            joints.append(end_entry)
            tracks[f"{pb.name}_end"] = []
    props = {o.name[5:]: [] for o in scene.objects if o.name.startswith("PROP_")}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for f in range(start, end + 1):
        scene.frame_set(f)
        arm_eval = armature.evaluated_get(depsgraph)
        mw = arm_eval.matrix_world
        for pb in arm_eval.pose.bones:
            tracks[pb.name].append(_r(conv(mw @ pb.head)))
            if f"{pb.name}_end" in tracks:
                tracks[f"{pb.name}_end"].append(_r(conv(mw @ pb.tail)))
        for name in props:
            ob = scene.objects["PROP_" + name].evaluated_get(depsgraph)
            props[name].append(_r(conv(ob.matrix_world.translation)))
    meta = _shift(meta, start)
    data = {
        "schema": "ziptide.motion_clip/1",
        "clipId": clip_id,
        "subject": meta.pop("subject", clip_id),
        "source": {"kind": source_kind, "tool": f"tools/performance_forge/blender_export_clip.py (Blender {bpy.app.version_string})"},
        "fps": fps,
        "frameCount": end - start + 1,
        "loop": bool(meta.pop("loop", False)),
        "inPlace": bool(meta.pop("inPlace", False)),
        "performer": meta.pop("performer", None),
        "skeleton": {"joints": joints, "hinges": meta.pop("hinges", [])},
        **meta,
        "tracks": tracks,
    }
    if props:
        data["props"] = props
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
        fh.write("\n")
    return data


def export_fbx_for_unity(path, *, deform_only=True):
    """FBX settings this pipeline assumes for Unity (see 03_PRODUCTION_PIPELINE.md §4)."""
    bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=False, object_types={"ARMATURE", "MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
        use_armature_deform_only=deform_only, bake_anim=True, bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
        bake_anim_step=1.0, bake_anim_simplify_factor=0.0)
