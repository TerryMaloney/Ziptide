"""UV-unwrap the Quest Scrapper and bake normal + AO from the high-res generation, headless.

blender -b --factory-startup -P scrapper_bake.py -- <raw_high.glb> <low.glb> <out_dir> [size=2048]

The high-res mesh gets the SAME clean + scale as scrapper_cleanup.py (length 12.3 m, origin on the
ground at the footprint centre), so it overlaps the low mesh exactly. Cycles on the GPU (OptiX, else
CUDA, else CPU). Writes <out_dir>/scrapper_normal.png, scrapper_ao.png and scrapper_hull_14k_uv.fbx/.glb.
"""
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
high_path, low_path, out_dir = argv[0], argv[1], argv[2]
SIZE = int(argv[3]) if len(argv) > 3 else 2048
TARGET_LENGTH = 12.3

bpy.ops.wm.read_factory_settings(use_empty=True)


def import_joined(path, name):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in new:
        o.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    if len(new) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.name = name
    return obj


high = import_joined(high_path, "high")
coords = [v.co for v in high.data.vertices]
lo = Vector((min(c.x for c in coords), min(c.y for c in coords), min(c.z for c in coords)))
hi = Vector((max(c.x for c in coords), max(c.y for c in coords), max(c.z for c in coords)))
s = TARGET_LENGTH / (hi.y - lo.y)
centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
for v in high.data.vertices:
    v.co = (v.co - centre) * s
high.data.update()

if low_path.lower().endswith(".obj"):
    before = set(bpy.context.scene.objects)
    bpy.ops.wm.obj_import(filepath=low_path, forward_axis="NEGATIVE_Z", up_axis="Y")
    low = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"][0]
    low.name = "scrapper_hull_14k"
else:
    low = import_joined(low_path, "scrapper_hull_14k")

# UVs: smart project, a little margin so mip levels do not bleed between islands.
bpy.ops.object.select_all(action="DESELECT"); low.select_set(True); bpy.context.view_layer.objects.active = low
if not low.data.uv_layers:   # an xatlas OBJ arrives already unwrapped
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
print("UV layers=" + str(len(low.data.uv_layers)))

# Cycles on the best available device.
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
device = "CPU"
for kind in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            device = kind
            break
    except Exception:
        pass
scene.cycles.device = "GPU" if device != "CPU" else "CPU"
scene.cycles.samples = 64
print("BAKE device=" + device)

mat = bpy.data.materials.new("scrapper_bake")
mat.use_nodes = True
low.data.materials.clear(); low.data.materials.append(mat)
nodes = mat.node_tree.nodes


def bake(kind, filename, colorspace):
    img = bpy.data.images.new(filename, SIZE, SIZE, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    node = nodes.new("ShaderNodeTexImage"); node.image = img
    nodes.active = node
    bpy.ops.object.select_all(action="DESELECT")
    if kind == "NORMAL":
        high.select_set(True)
    low.select_set(True); bpy.context.view_layer.objects.active = low
    scene.render.bake.use_selected_to_active = kind == "NORMAL"
    scene.render.bake.cage_extrusion = 0.06
    scene.render.bake.max_ray_distance = 0.12
    scene.render.bake.margin = 8
    if kind == "NORMAL":
        scene.render.bake.normal_space = "TANGENT"
    bpy.ops.object.bake(type=kind)
    img.filepath_raw = f"{out_dir}/{filename}.png"; img.file_format = "PNG"; img.save()
    nodes.remove(node)
    print(f"BAKED {kind} -> {img.filepath_raw}")


bake("NORMAL", "scrapper_normal", "Non-Color")
# AO is self-occlusion of the low mesh: the overlapping high mesh must not shadow it.
high.hide_render = True
bake("AO", "scrapper_ao", "Non-Color")

bpy.ops.object.select_all(action="DESELECT"); low.select_set(True); bpy.context.view_layer.objects.active = low
low.data.materials.clear()
bpy.ops.export_scene.fbx(filepath=f"{out_dir}/scrapper_hull_14k_uv.fbx", use_selection=True, apply_unit_scale=True,
                         axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", add_leaf_bones=False)
bpy.ops.export_scene.gltf(filepath=f"{out_dir}/scrapper_hull_14k_uv.glb", use_selection=True, export_format="GLB")
print("EXPORT done")
