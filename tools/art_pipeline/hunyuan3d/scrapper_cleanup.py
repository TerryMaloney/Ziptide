"""Clean a generated Scrapper mesh for Quest, headless in Blender.

blender -b --factory-startup -P scrapper_cleanup.py -- <in.glb> <out_dir> <target_tris> [<target_tris> ...]

- Import, merge into one mesh, drop loose specks (< 0.5% of the largest island's vertices).
- Orient: the generator puts the nose at -Y (Blender), engine at +Y. Kept as-is; the FBX export
  axis settings map Blender -Y forward to Unity +Z forward.
- Scale uniformly so the length is 12.3 m, matching the primitive hull's measured bounds
  (8.7 x 6.3 x 12.3 m), so berth, ramp and approach geometry built around it still fit. Origin at the
  centre of the footprint, on the ground plane (lowest point at z = 0).
- Decimate (collapse) to each target triangle count, smooth-shade with auto-smooth by angle, export FBX
  (Unity) + GLB (review), and print stats.
"""
import math
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out_dir, targets = argv[0], argv[1], [int(t) for t in argv[2:]]
TARGET_LENGTH = 12.3

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ship = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Drop loose specks the generator leaves floating around the hull.
bm = bmesh.new(); bm.from_mesh(ship.data); bm.verts.ensure_lookup_table()
islands, seen = [], set()
for v in bm.verts:
    if v.index in seen:
        continue
    stack, isl = [v], []
    seen.add(v.index)
    while stack:
        cur = stack.pop(); isl.append(cur)
        for e in cur.link_edges:
            o = e.other_vert(cur)
            if o.index not in seen:
                seen.add(o.index); stack.append(o)
    islands.append(isl)
largest = max(len(i) for i in islands)
specks = [v for isl in islands if len(isl) < largest * 0.005 for v in isl]
bmesh.ops.delete(bm, geom=specks, context="VERTS")
bm.to_mesh(ship.data); bm.free()
print(f"CLEAN islands={len(islands)} removed_specks={len(specks)}")

# Scale to the hull length and put the origin on the ground at the footprint centre.
coords = [ship.matrix_world @ v.co for v in ship.data.vertices]
lo = Vector((min(c.x for c in coords), min(c.y for c in coords), min(c.z for c in coords)))
hi = Vector((max(c.x for c in coords), max(c.y for c in coords), max(c.z for c in coords)))
size = hi - lo
s = TARGET_LENGTH / size.y
centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
for v in ship.data.vertices:
    v.co = (v.co - centre) * s
ship.data.update()
print(f"SCALE factor={s:.3f} size m x={size.x * s:.2f} y(length)={size.y * s:.2f} z={size.z * s:.2f}")

src_tris = sum(len(p.vertices) - 2 for p in ship.data.polygons)
for target in targets:
    work = ship.copy(); work.data = ship.data.copy(); bpy.context.scene.collection.objects.link(work)
    bpy.ops.object.select_all(action="DESELECT"); work.select_set(True); bpy.context.view_layer.objects.active = work
    mod = work.modifiers.new("decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(0.001, min(1.0, target / src_tris))
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    tris = sum(len(p.vertices) - 2 for p in work.data.polygons)
    name = f"scrapper_hull_{target // 1000}k"
    work.name = work.data.name = name
    bpy.ops.export_scene.fbx(filepath=f"{out_dir}/{name}.fbx", use_selection=True, apply_unit_scale=True,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=f"{out_dir}/{name}.glb", use_selection=True, export_format="GLB")
    print(f"EXPORT {name}: tris={tris} (from {src_tris})")
    bpy.data.objects.remove(work)
