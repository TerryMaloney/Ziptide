"""Build a tiny synthetic creature .blend for the export-report tests (run inside Blender or with bpy).

    blender -b --factory-startup -P build_fixture_creature.py -- <out.blend>

The creature: a box body and a box head (separate mesh objects named Body_LOD0 and Head_LOD0),
one armature (root -> hips -> head), sockets as empties, and five actions:
idle (loops), walk_in_place (loops, in place), attack_strike (does not loop),
dip_through_floor (drops the body 0.1 m below the ground plane at its middle frame) and
walk_forward (the root travels 0.5 m: root motion).
Nothing here is a real asset; it only exercises the measurements.
"""

import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1:][0] if "--" in sys.argv else sys.argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30

# Armature: root at the feet, hips, head.
bpy.ops.object.armature_add(location=(0, 0, 0))
arm = bpy.context.object
arm.name = "Rig"
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
root = eb[0]
root.name = "root"
root.head, root.tail = (0, 0, 0), (0, 0, 0.2)
hips = eb.new("hips")
hips.head, hips.tail, hips.parent = (0, 0, 0.4), (0, 0, 0.7), root
head = eb.new("head")
head.head, head.tail, head.parent = (0, -0.3, 0.8), (0, -0.5, 0.8), hips
bpy.ops.object.mode_set(mode="OBJECT")


def box(name, size, location, bone):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    group = obj.vertex_groups.new(name=bone)
    group.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    obj.parent = arm
    mat = bpy.data.materials.new(f"{name}_mat")
    obj.data.materials.append(mat)
    return obj


box("Body_LOD0", (0.4, 0.6, 0.4), (0, 0, 0.4), "hips")   # spans z 0.2 to 0.6
box("Head_LOD0", (0.2, 0.2, 0.2), (0, -0.4, 0.8), "head")
# A leg reaching the ground, so the rest pose stands on z = 0.
leg = box("Legs_LOD0", (0.1, 0.1, 0.2), (0, 0, 0.1), "root")


def socket(name, location, bone):
    empty = bpy.data.objects.new(f"socket_{name}", None)
    scene.collection.objects.link(empty)
    empty.parent = arm
    empty.parent_type = "BONE"
    empty.parent_bone = bone
    bpy.context.view_layer.update()
    empty.matrix_world.translation = location
    return empty


socket("head", (0, -0.5, 0.8), "head")
socket("gaze", (0, -0.55, 0.85), "head")
socket("weak_point", (0, 0.3, 0.5), "hips")

# A collision mesh (COL_ prefix): a marker, never part of the render counts.
bpy.ops.mesh.primitive_cube_add(size=0.3, location=(0, 0, 0.4))
collider = bpy.context.object
collider.name = "COL_BodyCapsule"
collider.parent = arm
collider.parent_type = "BONE"
collider.parent_bone = "hips"
collider.matrix_world.translation = (0, 0, 0.4)

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
arm.animation_data_create()


def action(name, keys):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    for frame, values in keys:
        for bone, channel, value in values:
            setattr(pb[bone], channel, value)
            pb[bone].keyframe_insert(channel, frame=frame)
    return act


rest = (1, 0, 0, 0)
tilt = (0.9962, 0.0872, 0, 0)  # 10 degrees about X
action("idle", [(1, [("hips", "rotation_quaternion", rest)]),
                (16, [("hips", "rotation_quaternion", tilt)]),
                (31, [("hips", "rotation_quaternion", rest)])])
action("walk_in_place", [(1, [("hips", "location", (0, 0, 0))]),
                         (8, [("hips", "location", (0, 0.05, 0))]),
                         (16, [("hips", "location", (0, 0, 0))])])
action("attack_strike", [(1, [("head", "rotation_quaternion", rest)]),
                         (12, [("head", "rotation_quaternion", (0.7071, 0.7071, 0, 0))])])
# Root drops 0.1 m in the middle of the clip: the legs go through the floor.
action("dip_through_floor", [(1, [("root", "location", (0, 0, 0))]),
                             (10, [("root", "location", (0, -0.1, 0))]),
                             (20, [("root", "location", (0, 0, 0))])])
# Root travels 0.5 m over the clip: root motion, not in place.
action("walk_forward", [(1, [("root", "location", (0, 0, 0))]),
                        (25, [("root", "location", (0, 0, 0.5))])])
arm.animation_data.action = None
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("FIXTURE written", out)
