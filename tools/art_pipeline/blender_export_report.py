"""Measure an exported creature/asset file in Blender and write its export report.

Writes schema ziptide.blender_export_report/1, read by
`tools/hero_evidence_gate.py local` (see docs/project_art_plan/BLENDER_EXPORT_REPORT.md).

    blender -b --factory-startup -P tools/art_pipeline/blender_export_report.py -- \
        --file <exported.fbx|.glb> --asset-root <folder> --out <report.json> [options]

What it does, in order:

1. Optionally exports first: --blend <scene.blend> --export-fbx <out.fbx> opens the scene and
   exports with the repo's Unity FBX settings (forward -Z, up Y, unit scale applied, no leaf
   bones, all actions baked as takes), then measures that new file.
2. Hashes the exported file and every source file named (--blend, --texture, --source).
3. Reads the axis system and unit scale the FBX file declares.
4. Reimports the exported file into an empty scene. Everything below is measured on that
   reimport, which is what Unity will read, not on the original .blend.
5. Rest pose: triangles and vertices (per LOD group), materials, textures, bounds, origin at the
   feet, forward axis from the forward socket, bones, skin influences, skeleton orientation,
   named sockets, moving parts.
6. Every animation take: frames, fps, tracks, animated bones, loop seam, root bone travel, and
   frame by frame the deepest point below the ground plane and the triangle pairs that pass
   through each other compared with the rest pose.
7. Writes the report. Anything it could not measure goes under "incomplete" with the reason; it
   never writes a default or a guess. With --manifest and --source-id it also checks that the
   file is the one that manifest source names, so `local` ingestion will pick the report up.

Exit codes: 0 report written, 1 could not run, 2 report written but the file does not match
the manifest source.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from hero_evidence import blender_report as br  # noqa: E402

import bpy  # noqa: E402

try:  # bundled with Blender's own Python; the script also works without it
    import numpy as np  # noqa: E402
except ImportError:  # pragma: no cover
    np = None

from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

FBX_EXPORT_SETTINGS = {
    "axis_forward": "-Z",
    "axis_up": "Y",
    "apply_unit_scale": True,
    "apply_scale_options": "FBX_SCALE_UNITS",
    "bake_space_transform": False,
    "mesh_smooth_type": "FACE",
    "add_leaf_bones": False,
    "use_mesh_modifiers": True,
    "bake_anim": True,
    "bake_anim_use_all_actions": True,
    "bake_anim_use_nla_strips": False,
    "object_types": {"ARMATURE", "MESH", "EMPTY"},
}
FBX_IMPORT_SETTINGS = {
    "use_anim": True,
    "use_custom_props": True,
    "ignore_leaf_bones": False,
    "automatic_bone_orientation": False,
    "use_manual_orientation": False,
    "global_scale": 1.0,
}
LOD_PATTERN = re.compile(r"_LOD(\d+)$", re.IGNORECASE)
FORWARD_SOCKETS = ("head", "gaze")
# Collision meshes (Unreal/Unity convention) are markers, not render geometry.
COLLIDER_PREFIXES: list[str] = ["COL_", "UCX_"]


def log(text: str) -> None:
    print(f"BLENDER_EXPORT_REPORT {text}", flush=True)


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="blender_export_report.py", description=__doc__.split("\n\n")[0])
    p.add_argument("--file", type=Path, help="Exported file to reimport and measure (.fbx, .glb, .gltf).")
    p.add_argument("--blend", type=Path, help="Scene to export first (needs --export-fbx). Hashed as a source either way.")
    p.add_argument("--export-fbx", type=Path, help="Where to write the FBX exported from --blend.")
    p.add_argument("--asset-root", type=Path, required=True, help="Folder the report's paths are relative to (e.g. C:\\Ziptide-gpt).")
    p.add_argument("--out", type=Path, help="Report path. Default: <asset-root>/Builds/HeroEvidence/<asset-id>/blender/<file stem>.json")
    p.add_argument("--asset-id", help="Asset id, for the default --out (e.g. spike_stalker).")
    p.add_argument("--manifest", type=Path, help="Hero manifest (*.hero.json) to check the file against.")
    p.add_argument("--source-id", help="Manifest source the file should be (e.g. anim_fbx).")
    p.add_argument("--texture", type=Path, action="append", default=[], help="Texture file to measure and hash (repeatable).")
    p.add_argument("--source", type=Path, action="append", default=[], help="Other source file to hash (repeatable).")
    p.add_argument("--socket-prefix", default="socket_", help="Prefix stripped from empty names to give socket names (default socket_).")
    p.add_argument("--bone-sockets", action="store_true", help="Also count bones named with the socket prefix as sockets (off: only empties).")
    p.add_argument("--forward-socket", action="append", default=[], help="Socket that marks the front (default head, then gaze).")
    p.add_argument("--collider-prefix", action="append", default=[],
                   help="Name prefix of collision meshes (default COL_ and UCX_). They are listed as markers with their "
                        "full names and left out of triangle, vertex, material and skinning counts.")
    p.add_argument("--moving-part", action="append", default=[], help="Object or bone that must be separate (repeatable).")
    p.add_argument("--clip-step", type=int, default=1, help="Measure every Nth frame for clipping (default 1: every frame).")
    p.add_argument("--no-self-intersection", action="store_true", help="Skip the self-intersection test (ground clipping is still measured).")
    p.add_argument("--ground-tolerance", type=float, help="Provisional ground tolerance in metres (default 0.01).")
    p.add_argument("--in-place-drift", type=float, help="Provisional in-place drift limit in metres (default 0.02).")
    p.add_argument("--recorded-by", default="", help="Who ran it (e.g. gpt), written into the report.")
    args = p.parse_args(argv)
    if args.clip_step < 1:
        p.error("--clip-step must be 1 or more")
    if args.export_fbx and not args.blend:
        p.error("--export-fbx needs --blend")
    if not args.file and not args.export_fbx:
        p.error("give --file (an exported file) or --blend with --export-fbx")
    if args.file and args.export_fbx:
        p.error("give --file or --export-fbx, not both")
    if not args.out and not args.asset_id:
        p.error("give --out or --asset-id")
    if bool(args.manifest) != bool(args.source_id):
        p.error("--manifest and --source-id go together")
    return args


def script_argv() -> list[str]:
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# export and reimport


def export_fbx(blend: Path, out: Path) -> dict:
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(out), use_selection=False, **FBX_EXPORT_SETTINGS)
    settings = {k: (sorted(v) if isinstance(v, set) else v) for k, v in FBX_EXPORT_SETTINGS.items()}
    return {"exporter": "io_scene_fbx", "settings": settings, "from": "--blend"}


def read_fbx_axes(path: Path) -> dict:
    from io_scene_fbx import parse_fbx  # bundled with Blender

    root, version = parse_fbx.parse(str(path))
    props = {}
    for elem in root.elems:
        if elem.id != b"GlobalSettings":
            continue
        for child in elem.elems:
            if child.id != b"Properties70":
                continue
            for prop in child.elems:
                if prop.props and len(prop.props) > 4:
                    props[prop.props[0].decode("utf-8", "replace")] = prop.props[4]
    if "UpAxis" not in props or "FrontAxis" not in props:
        raise RuntimeError("the FBX GlobalSettings block declares no axes")
    out = {
        "fbxVersion": int(version),
        "up": br.fbx_axis_name(props.get("UpAxis"), props.get("UpAxisSign")),
        "front": br.fbx_axis_name(props.get("FrontAxis"), props.get("FrontAxisSign")),
        "coord": br.fbx_axis_name(props.get("CoordAxis"), props.get("CoordAxisSign")),
        "unitScaleFactor": props.get("UnitScaleFactor"),
        "originalUnitScaleFactor": props.get("OriginalUnitScaleFactor"),
    }
    return {k: v for k, v in out.items() if v is not None}


def reimport(path: Path) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    suffix = path.suffix.lower()
    if suffix == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), **FBX_IMPORT_SETTINGS)
        info = {"importer": "io_scene_fbx", "settings": dict(FBX_IMPORT_SETTINGS)}
    elif suffix in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
        info = {"importer": "io_import_scene_gltf2", "settings": {}}
    else:
        raise RuntimeError(f"cannot reimport {suffix} files (fbx, glb, gltf)")
    info["bonesDisconnected"] = disconnect_bones()
    info["note"] = ("Blender's FBX importer may join a bone to its parent, and Blender then "
                    "ignores that bone's animated translation; Unity does not. Every bone is unjoined after "
                    "import (rest pose unchanged) so the clips evaluate the way Unity plays them.")
    return info


def disconnect_bones() -> int:
    count = 0
    for arm in armatures():
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        for bone in arm.data.edit_bones:
            if bone.use_connect:
                bone.use_connect = False
                count += 1
        bpy.ops.object.mode_set(mode="OBJECT")
    return count


# ---------------------------------------------------------------------------
# scene helpers


def is_collider(obj) -> bool:
    return obj.type == "MESH" and any(obj.name.upper().startswith(p.upper()) for p in COLLIDER_PREFIXES)


def meshes() -> list:
    """Render meshes only: collider meshes (COL_, UCX_) are left out of every count."""
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and not is_collider(o)]


def armatures() -> list:
    return [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]


def deforming_armature(obj):
    for mod in obj.modifiers:
        if mod.type == "ARMATURE" and mod.object is not None:
            return mod.object
    if obj.parent is not None and obj.parent.type == "ARMATURE" and obj.parent_type in ("ARMATURE", "OBJECT") and obj.vertex_groups:
        return obj.parent
    return None


def set_pose_mode(rest: bool) -> None:
    for arm in armatures():
        arm.data.pose_position = "REST" if rest else "POSE"
    bpy.context.view_layer.update()


def world_vertices(obj, depsgraph):
    """World positions of the evaluated (deformed) mesh, and its loop triangles."""
    ev = obj.evaluated_get(depsgraph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        mw = ev.matrix_world.copy()
        count = len(mesh.vertices)
        if np is not None:
            co = np.empty(count * 3, dtype=np.float64)
            mesh.vertices.foreach_get("co", co)
            co = co.reshape((-1, 3))
            m = np.array(mw)
            world = co @ m[:3, :3].T + m[:3, 3]
            verts = [tuple(v) for v in world.tolist()]
        else:
            verts = [tuple(mw @ v.co) for v in mesh.vertices]
        tris = [tuple(t.vertices) for t in mesh.loop_triangles]
    finally:
        ev.to_mesh_clear()
    return verts, tris


def sample_scene(objs, depsgraph):
    """All meshes as one vertex list and one triangle list (indices offset)."""
    all_verts, all_tris = [], []
    for obj in objs:
        verts, tris = world_vertices(obj, depsgraph)
        base = len(all_verts)
        all_verts += verts
        all_tris += [(a + base, b + base, c + base) for a, b, c in tris]
    return all_verts, all_tris


def weld_map(verts) -> list[int]:
    """Rest-pose vertices at the same position share one id, so triangles across a UV seam count as neighbours."""
    ids, out = {}, []
    for v in verts:
        key = (round(v[0], 6), round(v[1], 6), round(v[2], 6))
        out.append(ids.setdefault(key, len(ids)))
    return out


def self_intersections(verts, tris, welded_tris) -> int:
    if not tris:
        return 0
    tree = BVHTree.FromPolygons([Vector(v) for v in verts], tris, all_triangles=True)
    count = 0
    for i, j in tree.overlap(tree):
        if i >= j:
            continue
        if welded_tris[i] & welded_tris[j]:
            continue  # neighbours touch along an edge or a corner
        count += 1
    return count


def strip_prefix(name: str, prefix: str) -> str:
    return name[len(prefix):] if prefix and name.lower().startswith(prefix.lower()) else name


def root_bone(arm):
    roots = [b for b in arm.data.bones if b.parent is None]
    if not roots:
        return None
    for b in roots:
        if b.name.lower() in ("root", "armature_root"):
            return b
    return max(roots, key=lambda b: len(b.children_recursive))


def clip_name(take: str) -> str:
    return take.split("|")[-1]


def action_channelbag_fcurves(action):
    """F-curves of an action, for both the slotted (4.4+) and the older API."""
    if hasattr(action, "layers") and len(action.layers):
        curves = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    curves += list(bag.fcurves)
        return curves
    return list(getattr(action, "fcurves", []))


def bones_with_motion(fcurves) -> tuple[set[str], int]:
    moving = set()
    for fc in fcurves:
        m = re.match(r'pose\.bones\["(.+?)"\]', fc.data_path)
        if not m:
            continue
        values = [k.co[1] for k in fc.keyframe_points]
        if values and max(values) - min(values) > 1e-5:
            moving.add(m.group(1))
    return moving, len(fcurves)


def takes_by_object():
    """{take name: [(object, action)]} for actions the reimport created.

    The FBX importer names actions '<object>|<take>'; the take is what Unity calls the clip."""
    objs = {o.name: o for o in bpy.context.scene.objects}
    takes: dict[str, list] = {}
    for action in bpy.data.actions:
        name = action.name
        owner, _, take = name.partition("|")
        if not take or owner not in objs:
            owner_obj = armatures()[0] if armatures() else None
            take = name
        else:
            owner_obj = objs[owner]
        if owner_obj is None:
            continue
        takes.setdefault(take, []).append((owner_obj, action))
    return takes


def assign(obj, action) -> None:
    obj.animation_data_create()
    obj.animation_data.action = action
    slots = getattr(action, "slots", None)
    if slots and len(slots) and hasattr(obj.animation_data, "action_slot") and obj.animation_data.action_slot is None:
        obj.animation_data.action_slot = slots[0]


def clear_actions() -> None:
    for obj in bpy.context.scene.objects:
        if obj.animation_data:
            obj.animation_data.action = None


def pose_sample(arm) -> dict:
    mw = arm.matrix_world
    out = {}
    for pb in arm.pose.bones:
        m = mw @ pb.matrix
        q = m.to_quaternion()
        out[pb.name] = (tuple(m.translation), (q.w, q.x, q.y, q.z))
    return out


# ---------------------------------------------------------------------------
# measurements


def measure_rest(b: br.ReportBuilder, args, file_format: str) -> dict:
    set_pose_mode(rest=True)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    objs = meshes()
    state = {"objs": objs}
    if not objs:
        for key in ("triangles", "vertices", "tris", "lodGroups", "materials", "materialNames", "emptyMaterialSlots",
                    "boundsMeters", "heightMeters", "originAtFeet", "skinnedMeshRenderers", "maxInfluences",
                    "verticesOverFourInfluences", "unweightedVertices", "clipping"):
            b.missing(key, "the reimported file has no mesh objects")
        b.measured("meshObjects", 0)
        state["rest_pairs"] = None
        return state
    b.measured("meshObjects", len(objs))

    # Triangles per LOD group.
    groups: dict[int, list] = {}
    for obj in objs:
        m = LOD_PATTERN.search(obj.name)
        groups.setdefault(int(m.group(1)) if m else -1, []).append(obj)
    has_lods = any(k >= 0 for k in groups)
    tri_counts, total_verts, total_tris = {}, 0, 0
    for obj in objs:
        verts, tris = world_vertices(obj, depsgraph)
        tri_counts[obj.name] = len(tris)
        total_verts += len(verts)
        total_tris += len(tris)
    b.measured("triangles", total_tris)
    b.measured("vertices", total_verts)
    if has_lods:
        for level, members in sorted(groups.items()):
            if level < 0:
                b.warn(f"objects outside any LOD group: {', '.join(sorted(o.name for o in members))}")
                continue
            b.measured(f"tris.lod{level}", sum(tri_counts[o.name] for o in members))
        b.measured("lodGroups", {f"lod{k}": sorted(o.name for o in v) for k, v in sorted(groups.items()) if k >= 0})
    else:
        b.measured("tris.lod0", total_tris)
        b.measured("lodGroups", {"lod0": sorted(o.name for o in objs)})
    for level in (0, 1, 2):
        if f"lod{level}" not in b.measurements.get("tris", {}):
            b.missing(f"tris.lod{level}", f"the export has no objects named *_LOD{level}")
    lod0 = groups.get(0) or groups.get(-1) or objs
    state["lod0"] = lod0

    # Materials.
    names, empty = set(), 0
    for obj in objs:
        for slot in obj.material_slots:
            if slot.material is None:
                empty += 1
            else:
                names.add(slot.material.name)
    b.measured("materials", len(names))
    b.measured("materialNames", sorted(names))
    b.measured("emptyMaterialSlots", empty)

    # Bounds and origin, from the LOD0 meshes.
    verts, tris = sample_scene(lod0, depsgraph)
    xs, ys, zs = [v[0] for v in verts], [v[1] for v in verts], [v[2] for v in verts]
    lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
    b.measured("boundsMeters", {"min": [round(v, 5) for v in lo], "max": [round(v, 5) for v in hi]})
    b.measured("heightMeters", round(hi[2] - lo[2], 5))
    tol = float(b.thresholds["groundToleranceMeters"])
    on_ground = abs(lo[2]) <= tol
    inside = lo[0] <= 0.0 <= hi[0] and lo[1] <= 0.0 <= hi[1]
    b.measured("originAtFeet", bool(on_ground and inside))
    b.detail["origin"] = {"lowestPointZ": round(lo[2], 5), "originInsideFootprint": inside}
    state["center_xy"] = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)

    # Skinning.
    skinned = [o for o in objs if deforming_armature(o) is not None]
    b.measured("skinnedMeshRenderers", len([o for o in skinned if o in lod0]))
    if skinned:
        worst, over4, unweighted = 0, 0, 0
        for obj in skinned:
            arm = deforming_armature(obj)
            bone_names = {bone.name for bone in arm.data.bones}
            group_is_bone = {g.index: g.name in bone_names for g in obj.vertex_groups}
            for v in obj.data.vertices:
                n = sum(1 for g in v.groups if group_is_bone.get(g.group) and g.weight > 1e-6)
                worst = max(worst, n)
                over4 += n > 4
                unweighted += n == 0
        b.measured("maxInfluences", worst)
        b.measured("verticesOverFourInfluences", over4)
        b.measured("unweightedVertices", unweighted)
    else:
        for key in ("maxInfluences", "verticesOverFourInfluences", "unweightedVertices"):
            b.missing(key, "no mesh is deformed by an armature")

    # Rest-pose self-intersections, the baseline the clips are compared with.
    welded = weld_map(verts)
    state["welded_tris"] = [frozenset((welded[a], welded[b_], welded[c])) for a, b_, c in tris]
    if args.no_self_intersection:
        state["rest_pairs"] = None
    else:
        state["rest_pairs"] = self_intersections(verts, tris, state["welded_tris"])
        b.detail["restSelfIntersectingPairs"] = state["rest_pairs"]
    return state


def measure_textures(b: br.ReportBuilder, args, asset_root: Path) -> list[dict]:
    seen, rows, unreadable = set(), [], []
    images = []
    for mat in bpy.data.materials:
        if mat.node_tree is not None:
            images += [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None]
    for path in args.texture:
        images.append(bpy.data.images.load(str(path.resolve()), check_existing=True))
    for img in images:
        if img.name in seen:
            continue
        seen.add(img.name)
        w, h = img.size[0], img.size[1]
        if w <= 0 or h <= 0:
            unreadable.append(img.name)
            continue
        rows.append({"name": img.name, "widthPx": int(w), "heightPx": int(h)})
    if rows:
        b.measured("textures", rows)
        b.measured("textureMaxPx", max(max(r["widthPx"], r["heightPx"]) for r in rows))
        if unreadable:
            b.warn(f"textures referenced but not readable here: {', '.join(sorted(unreadable))}")
    else:
        reason = ("textures are referenced but none could be read: " + ", ".join(sorted(unreadable))) if unreadable \
            else "the export references no texture images; pass --texture <file> for the textures Unity will use"
        b.missing("textures", reason)
        b.missing("textureMaxPx", reason)
    return rows


def measure_rig(b: br.ReportBuilder, args, file_format: str, fbx_axes: dict | None) -> dict:
    arms = armatures()
    b.measured("armatures", len(arms))
    if fbx_axes:
        b.measured("fileAxes", fbx_axes)
    elif file_format == "fbx":
        b.missing("fileAxes", "could not read the FBX GlobalSettings block")
    else:
        b.missing("fileAxes", f"{file_format} files have a fixed axis system; nothing is declared to read")
    if not arms:
        for key in ("bones", "boneNames", "skeleton"):
            b.missing(key, "the reimported file has no armature")
        return {"arm": None, "root": None}
    b.measured("bones", sum(len(a.data.bones) for a in arms))
    b.measured("boneNames", sorted(bone.name for a in arms for bone in a.data.bones))
    skeleton = []
    for arm in arms:
        root = root_bone(arm)
        entry = {
            "armature": arm.name,
            "bones": len(arm.data.bones),
            "rootBones": sorted(bone.name for bone in arm.data.bones if bone.parent is None),
            "objectRotationDegrees": [round(math.degrees(a), 3) for a in arm.matrix_world.to_euler()],
            "objectScale": [round(s, 5) for s in arm.matrix_world.to_scale()],
        }
        if root is not None:
            head = arm.matrix_world @ root.head_local
            tail = arm.matrix_world @ root.tail_local
            entry["rootBone"] = root.name
            entry["rootBoneHeadMeters"] = [round(v, 5) for v in head]
            axis = br.dominant_axis(tuple(tail - head))
            if axis:
                entry["rootBoneDirectionBlender"] = axis
        skeleton.append(entry)
    b.measured("skeleton", skeleton)
    main = max(arms, key=lambda a: len(a.data.bones))
    return {"arm": main, "root": root_bone(main)}


def measure_sockets(b: br.ReportBuilder, args, rig: dict, state: dict, file_format: str) -> None:
    sockets, parents, worlds = [], {}, {}
    colliders = []
    for obj in bpy.context.scene.objects:
        if is_collider(obj):
            colliders.append(obj.name)
        elif obj.type != "EMPTY":
            continue
        name = obj.name if is_collider(obj) else strip_prefix(obj.name, args.socket_prefix)
        sockets.append(name)
        if obj.parent is None:
            parents[name] = "scene_root"
        elif obj.parent_type == "BONE" and obj.parent_bone:
            parents[name] = f"bone:{obj.parent_bone}"
        else:
            parents[name] = f"object:{obj.parent.name}"
        worlds[name] = tuple(obj.matrix_world.translation)
    if args.bone_sockets and rig["arm"] is not None:
        arm = rig["arm"]
        for bone in arm.data.bones:
            if not bone.name.lower().startswith(args.socket_prefix.lower()):
                continue
            name = strip_prefix(bone.name, args.socket_prefix)
            if name not in parents:
                sockets.append(name)
                parents[name] = f"bone:{bone.name}"
                worlds[name] = tuple(arm.matrix_world @ bone.head_local)
    b.detail["colliderMeshes"] = sorted(colliders)
    dupes = sorted({s for s in sockets if sockets.count(s) > 1})
    if dupes:
        b.warn(f"duplicate socket names: {', '.join(dupes)}")
    b.measured("sockets", sorted(set(sockets)))
    b.measured("socketParents", parents)

    # Forward axis from the forward socket.
    wanted = args.forward_socket or list(FORWARD_SOCKETS)
    socket = next((s for s in wanted if s in worlds), None)
    if socket is None or "center_xy" not in state:
        reason = f"no forward socket ({' or '.join(wanted)}) on the export" if socket is None else "no mesh to centre on"
        b.missing("forwardAxisBlender", reason)
        b.missing("forwardAxis", reason)
        return
    cx, cy = state["center_xy"]
    vec = (worlds[socket][0] - cx, worlds[socket][1] - cy)
    axis = br.dominant_axis(vec, float(b.thresholds["forwardAxisDominance"]), horizontal_only=True)
    if axis is None:
        reason = f"socket {socket} is not clearly in front along one axis ({vec[0]:.3f}, {vec[1]:.3f} m from the centre)"
        b.missing("forwardAxisBlender", reason)
        b.missing("forwardAxis", reason)
        return
    b.measured("forwardAxisBlender", axis)
    b.detail["forwardSocket"] = socket
    if file_format == "fbx":
        b.derive("forwardAxis", br.unity_axis(axis), br.UNITY_AXIS_RULE)
    else:
        b.missing("forwardAxis", f"Unity's axis mapping for {file_format} depends on the glTF importer package; measure it in the Unity import audit")


def measure_moving_parts(b: br.ReportBuilder, args, rig: dict) -> None:
    if not args.moving_part:
        b.missing("movingPartsSeparate", "no moving parts were named (--moving-part); the contract's part list is needed")
        return
    objects = {o.name for o in bpy.context.scene.objects}
    bones = {bone.name for a in armatures() for bone in a.data.bones}
    found = {}
    for part in args.moving_part:
        found[part] = "object" if part in objects else "bone" if part in bones else "absent"
    b.measured("movingPartsSeparate", all(v != "absent" for v in found.values()))
    b.detail["movingParts"] = found


def measure_animation(b: br.ReportBuilder, args, rig: dict, state: dict) -> None:
    takes = takes_by_object()
    if not takes:
        b.measured("clips", [])
        b.missing("rootMotion", "the file has no animation takes")
        b.missing("clipping", "the file has no animation takes")
        return
    set_pose_mode(rest=False)
    scene = bpy.context.scene
    fps = scene.render.fps / (scene.render.fps_base or 1.0)
    arm, root = rig["arm"], rig["root"]
    clips, motion, clipping_by_clip, frames_detail = [], {}, {}, {}
    lod0 = state.get("lod0") or []
    for take in sorted(takes):
        name = clip_name(take)
        clear_actions()
        fcurves, starts, ends, moving = [], [], [], set()
        for obj, action in takes[take]:
            assign(obj, action)
            curves = action_channelbag_fcurves(action)
            fcurves += curves
            start, end = action.frame_range
            starts.append(start)
            ends.append(end)
            moved, _ = bones_with_motion(curves)
            moving |= moved
        first, last = int(round(min(starts))), int(round(max(ends)))
        frame_list = list(range(first, last + 1))
        entry = {
            "name": name,
            "takeName": take,
            "frames": len(frame_list),
            "firstFrame": first,
            "lastFrame": last,
            "fps": round(fps, 3),
            "durationSeconds": round((len(frame_list) - 1) / fps, 4) if fps > 0 else 0,
            "tracks": len(fcurves),
            "animatedBones": sorted(moving),
        }
        poses, root_positions, samples = [], [], []
        for f in frame_list:
            scene.frame_set(f)
            if arm is not None:
                poses.append(pose_sample(arm))
                if root is not None:
                    root_positions.append(poses[-1][root.name][0])
            if (f - first) % args.clip_step == 0 or f == last:
                if lod0:
                    depsgraph = bpy.context.evaluated_depsgraph_get()
                    verts, tris = sample_scene(lod0, depsgraph)
                    min_z = min(v[2] for v in verts)
                    sample = {"frame": f, "minZ": round(min_z, 5), "groundPenetrationMeters": round(max(0.0, -min_z), 5)}
                    if state.get("rest_pairs") is not None and len(tris) == len(state["welded_tris"]):
                        sample["selfIntersectingPairs"] = self_intersections(verts, tris, state["welded_tris"])
                    samples.append(sample)
        if arm is not None and len(poses) >= 2 and moving:
            seam = br.loop_seam(poses, root.name if root else None, b.thresholds)
            entry["loopSeam"] = seam
            entry["loop"] = seam["seamless"]
            b.derived["clips[].loop"] = br.LOOP_RULE
        else:
            b.incomplete[f"clips.{name}.loop"] = "no bone moves in this take (or fewer than two frames), so there is no seam to measure"
        if len(root_positions) >= 2:
            motion[name] = br.root_motion(root_positions, fps, b.thresholds)
            entry["rootMotion"] = motion[name]
        if samples:
            summary = br.clipping_summary(samples, state.get("rest_pairs"), b.thresholds)
            clipping_by_clip[name] = summary
            entry["clipping"] = summary
            frames_detail[name] = samples
        clips.append(entry)
    clear_actions()
    b.measured("clips", clips)
    if motion:
        b.measured("rootMotion", br.merge_root_motion(motion))
    else:
        b.missing("rootMotion", "no root bone to follow (the file has no armature)")
    if clipping_by_clip:
        merged = br.merge_clipping(clipping_by_clip, state.get("rest_pairs"))
        b.measured("clipping", merged)
        if "maxNewSelfIntersectingPairs" not in merged:
            reason = ("--no-self-intersection was given" if args.no_self_intersection
                      else "the mesh topology changes during the clips, so frames cannot be compared with the rest pose")
            for key in ("restSelfIntersectingPairs", "maxNewSelfIntersectingPairs", "framesWithNewSelfIntersections"):
                b.missing(f"clipping.{key}", reason)
        b.detail["clippingFrames"] = frames_detail
    else:
        b.missing("clipping", "no mesh to sample")


# ---------------------------------------------------------------------------


def manifest_check(args, rel_path: str) -> tuple[bool, str]:
    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    sources = {str(s.get("id")): s for s in data.get("sources", []) if isinstance(s, dict)}
    src = sources.get(args.source_id)
    if src is None:
        return False, f"{args.manifest.name} has no source {args.source_id!r} (sources: {', '.join(sorted(sources))})"
    declared = str(src.get("path", "")).replace("\\", "/")
    if declared != rel_path:
        return False, (f"{args.manifest.name} source {args.source_id} is {declared}, but this file is {rel_path}; "
                       "hero_evidence_gate.py local will not use this report until the manifest names this file")
    return True, f"matches {args.manifest.name} source {args.source_id}"


def main() -> int:
    args = parse_args(script_argv())
    if args.collider_prefix:
        COLLIDER_PREFIXES[:] = list(args.collider_prefix)
    asset_root = args.asset_root.resolve()
    if not asset_root.is_dir():
        log(f"ERROR asset root {asset_root} is not a folder")
        return 1
    export_info = None
    if args.export_fbx:
        args.file = args.export_fbx
        export_info = export_fbx(args.blend.resolve(), args.export_fbx.resolve())
    path = args.file.resolve()
    if not path.is_file():
        log(f"ERROR {path} does not exist")
        return 1
    rel_path = br.relative_posix(path, asset_root)
    file_format = path.suffix.lower().lstrip(".").replace("gltf", "glb")

    sources = []
    for role, files in (("blend", [args.blend] if args.blend else []), ("texture", args.texture), ("source", args.source)):
        for src in files:
            src = src.resolve()
            if not src.is_file():
                log(f"ERROR source {src} does not exist")
                return 1
            sources.append({"role": role, "path": br.relative_posix(src, asset_root), "sha256": sha256_file(src)})

    thresholds = {}
    if args.ground_tolerance is not None:
        thresholds["groundToleranceMeters"] = args.ground_tolerance
    if args.in_place_drift is not None:
        thresholds["inPlaceDriftMeters"] = args.in_place_drift
    b = br.ReportBuilder(thresholds)

    fbx_axes = None
    if file_format == "fbx":
        try:
            fbx_axes = read_fbx_axes(path)
        except Exception as exc:  # noqa: BLE001 - recorded as incomplete, never guessed
            b.warn(f"FBX header not read: {exc}")
    reimport_info = reimport(path)

    state = measure_rest(b, args, file_format)
    measure_textures(b, args, asset_root)
    rig = measure_rig(b, args, file_format, fbx_axes)
    measure_sockets(b, args, rig, state, file_format)
    measure_moving_parts(b, args, rig)
    measure_animation(b, args, rig, state)

    script = Path(__file__).resolve()
    stat = path.stat()
    report = b.build(
        tool=f"blender {bpy.app.version_string} tools/art_pipeline/{br.PRODUCER_NAME}",
        exported_at=br.utc_now() if export_info else br.utc_from_timestamp(stat.st_mtime),
        file={"path": rel_path, "sha256": sha256_file(path), "bytes": stat.st_size, "format": file_format},
        sources=sources,
        producer={
            "name": br.PRODUCER_NAME,
            "version": br.PRODUCER_VERSION,
            "sha256": sha256_file(script),
            "blender": bpy.app.version_string,
            "recordedBy": args.recorded_by or "unspecified",
            "arguments": {k: (str(v) if isinstance(v, Path) else [str(x) for x in v] if isinstance(v, list) else v)
                          for k, v in vars(args).items() if k not in ("asset_root", "out", "manifest")},
            "export": export_info or {"exporter": "not run here", "note": "the file was exported before this run; its export settings are not known to this report"},
        },
        reimport=reimport_info,
    )
    out = args.out or (asset_root / "Builds" / "HeroEvidence" / args.asset_id / "blender" / f"{path.stem}.json")
    br.write_report(out.resolve(), report)
    for line in br.summary_lines(report):
        log(line)
    code = 0
    if args.manifest:
        ok, text = manifest_check(args, rel_path)
        log(("MANIFEST " if ok else "MANIFEST_MISMATCH ") + text)
        code = 0 if ok else 2
    measured, incomplete = br.coverage(report)
    log(f"WROTE {out.resolve()} measured={len(measured)} incomplete={len(report['incomplete'])} exit={code}")
    return code


if __name__ == "__main__":
    try:
        code = main()
    except br.ReportError as exc:
        log(f"ERROR {exc}")
        code = 1
    except Exception as exc:  # noqa: BLE001
        import traceback

        traceback.print_exc()
        log(f"ERROR {exc}")
        code = 1
    sys.stdout.flush()
    # Blender's -P keeps running after the script; exit with the code so callers see it.
    if bpy.app.background:
        import os

        os._exit(code)
    sys.exit(code)
