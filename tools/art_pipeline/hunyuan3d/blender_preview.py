"""Render a 4-view contact sheet (front / left / back / 3-4) of a generated mesh, headless.

blender -b --factory-startup -P blender_preview.py -- <in.glb> <out.png>

Workbench engine (fast, no GPU needed), matcap-style solid shading so the SHAPE is what you judge.
Also prints triangle count and bounding-box proportions (length : beam : height).
"""
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)

lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
size = hi - lo; centre = (hi + lo) / 2
print(f"PREVIEW {src}: tris={tris} size x={size.x:.3f} y={size.y:.3f} z={size.z:.3f}")

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "SINGLE"
scene.display.shading.single_color = (0.55, 0.58, 0.62)
scene.display.shading.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 512, 512
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("w"); scene.world.color = (0.12, 0.13, 0.15)

cam_data = bpy.data.cameras.new("cam"); cam_data.type = "ORTHO"
cam_data.ortho_scale = max(size) * 1.25
cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam); scene.camera = cam

# glTF is +Y up in Blender after import (Z up). Views around the vertical axis.
views = [("front", 0), ("left", 90), ("back", 180), ("three_quarter", 225)]
tiles = []
for name, deg in views:
    a = math.radians(deg)
    dist = max(size) * 3
    elev = 0.35 if name == "three_quarter" else 0.0
    cam.location = centre + Vector((math.sin(a) * dist, -math.cos(a) * dist, elev * dist))
    direction = centre - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    path = out.replace(".png", f"_{name}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    tiles.append(path)
print("PREVIEW_TILES " + " ".join(tiles))
