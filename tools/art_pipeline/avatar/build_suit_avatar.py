"""
Builds the SALVAGE-SUIT player avatar parts (two looks) from Terry's Goliath concept sheets.

    blender -b --factory-startup -P build_suit_avatar.py -- <out.fbx> [<preview.png>]

Everything is modelled in UNITY coordinates (+Z forward, +Y up, +X right, metres) and converted to
Blender's frame on the way in, so the FBX imports into Unity with no rotation fix-ups (Unity's importer
must bake the axis conversion; SuitAvatarAuthor sets that). Each exported
object's origin is the joint it hangs from (see docs/systems/PLAYER_AVATAR.md):

    Helmet_*      eyes            +Z forward
    Torso_*       waist pivot     neck joint at (0, 0.46, 0)
    Pelvis        waist pivot     hips at (+-0.095, -0.07, 0)
    UpperArm_*    shoulder        bone along +Z (0.29 m), +Y = outward
    Forearm       elbow           bone along +Z (0.27 m), +Y = outward
    GloveR/GloveL controller grip +Z = pointing, +Y = back of the hand
    Thigh         hip             bone along +Z (0.47 m), +Y = forward
    Shin          knee            bone along +Z (0.46 m), +Y = forward
    Boot          ankle           +Z = toe, sole 0.08 m below

Material slots are ROLES (Fabric, Plate, Pouch, Leather, Glove, Accent, Visor, Screen, Rubber, Lace);
Unity maps each role to the look's material, so one mesh serves both looks where the shape is shared.
Look "goliath" = Mk IV field rig (bubble helmet, chest rig, O2 pack, orange hazard tape).
Look "apex"    = Apex-Goliath hybrid (angular helmet, armour plates, cyan light strips).
"""
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_FBX = ARGS[0] if ARGS else "suit_avatar.fbx"
OUT_PREVIEW = ARGS[1] if len(ARGS) > 1 else ""

# Unity (x, y, z) -> Blender (x, z, y): the inverse of what the FBX exporter (forward -Z, up Y,
# space transform baked) plus Unity's importer do. Improper (det -1): the handedness flip.
M = Matrix(((1, 0, 0), (0, 0, 1), (0, 1, 0)))


def U(x, y, z):
    return M @ Vector((x, y, z))


def unity_rot(ex, ey, ez):
    """Unity Quaternion.Euler(ex, ey, ez) as a Blender-frame 3x3 rotation."""
    ru = (Matrix.Rotation(math.radians(ey), 3, "Y") @ Matrix.Rotation(math.radians(ex), 3, "X")
          @ Matrix.Rotation(math.radians(ez), 3, "Z"))
    return M @ ru @ M.transposed()


def unity_basis(z_dir, up_hint):
    """Unity Quaternion.LookRotation(z_dir, up_hint) as a Blender-frame 3x3 rotation."""
    z = Vector(z_dir).normalized()
    x = Vector(up_hint).cross(z)
    if x.length < 1e-6:
        x = Vector((1, 0, 0)).cross(z)
    x.normalize()
    y = z.cross(x)
    ru = Matrix((x, y, z)).transposed()
    return M @ ru @ M.transposed()


# ── materials ────────────────────────────────────────────────────────────────────────────────────
ROLE_COLORS = {  # preview colours (goliath); Unity owns the real per-look materials
    "Fabric": (0.30, 0.33, 0.37, 1), "Plate": (0.20, 0.21, 0.22, 1), "Pouch": (0.30, 0.31, 0.20, 1),
    "Leather": (0.34, 0.20, 0.12, 1), "Glove": (0.22, 0.22, 0.23, 1), "Accent": (0.95, 0.52, 0.12, 1),
    "Visor": (0.10, 0.28, 0.20, 1), "Screen": (0.25, 0.85, 0.80, 1), "Rubber": (0.06, 0.06, 0.06, 1),
    "Lace": (0.65, 0.10, 0.08, 1),
}
APEX_PREVIEW = {"Fabric": (0.42, 0.47, 0.55, 1), "Plate": (0.13, 0.14, 0.16, 1),
                "Accent": (0.25, 0.90, 1.00, 1), "Visor": (0.20, 0.95, 0.75, 1)}
MATS = {}


def mat(role):
    if role not in MATS:
        m = bpy.data.materials.new(role)
        m.diffuse_color = ROLE_COLORS[role]
        MATS[role] = m
    return MATS[role]


# ── primitive helpers (all inputs in Unity space) ────────────────────────────────────────────────
PARTS = []


def _finish(obj, role, center, euler, scale):
    obj.data.materials.clear()
    obj.data.materials.append(mat(role))
    rs = unity_rot(*euler) @ Matrix.Diagonal((scale[0], scale[2], scale[1]))
    obj.matrix_world = Matrix.Translation(U(*center)) @ rs.to_4x4()
    PARTS.append(obj)
    return obj


def box(role, center, size, euler=(0, 0, 0), bevel=0.0, segs=2):
    if max(size) < 0.09:
        segs = 1  # small parts: a chamfer reads the same at arm's length, at half the triangles
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    _finish(obj, role, center, euler, size)
    if bevel > 0:
        bake_transform(obj)
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = "ANGLE"
        bake_modifiers(obj)
    return obj


def sphere(role, center, radii, euler=(0, 0, 0), segs=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1)
    return _finish(bpy.context.active_object, role, center, euler, radii)


def cyl(role, center, r1, depth, axis="y", r2=None, verts=16, euler=None):
    """Cylinder/cone along a Unity axis; r1 at the -axis end, r2 at the +axis end."""
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r1 if r2 is None else r2, depth=depth)
    rot = euler if euler is not None else {"y": (0, 0, 0), "z": (90, 0, 0), "x": (0, 0, -90)}[axis]
    return _finish(bpy.context.active_object, role, center, rot, (1, 1, 1))


def torus(role, center, major, minor, axis="y", scale=(1, 1, 1), segs=16, minor_segs=5):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=segs, minor_segments=minor_segs)
    rot = {"y": (0, 0, 0), "z": (90, 0, 0), "x": (0, 0, 90)}[axis]
    return _finish(bpy.context.active_object, role, center, rot, scale)


def bake_transform(obj):
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)


def bake_modifiers(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear()
    old = obj.data
    obj.data = mesh
    bpy.data.meshes.remove(old)


def boolean(target, cutter, op):
    bake_transform(target)
    bake_transform(cutter)
    mod = target.modifiers.new("bool", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cutter
    bake_modifiers(target)
    PARTS.remove(cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return target


def smooth(obj, angle=38):
    for p in obj.data.polygons:
        p.use_smooth = True
    try:
        with bpy.context.temp_override(object=obj, active_object=obj, selected_editable_objects=[obj]):
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    except Exception:
        pass


def finish_part(name, mirror_x=False, smooth_angle=38):
    """Join everything built since the last finish_part into one object named <name>."""
    objs = list(PARTS)
    PARTS.clear()
    for o in objs:
        bake_transform(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, object=objs[0]):
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name
    if mirror_x:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.scale(bm, vec=(-1, 1, 1), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(obj.data)
    bm.free()
    smooth(obj, smooth_angle)
    return obj


def clean_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


# ── parts ────────────────────────────────────────────────────────────────────────────────────────
def helmet_goliath():
    sphere("Plate", (0, 0.03, -0.035), (0.158, 0.165, 0.170), segs=24, rings=12)
    visor = sphere("Visor", (0, 0.02, -0.025), (0.163, 0.163, 0.163), segs=24, rings=12)
    cap = box("Visor", (0, -0.005, 0.11), (0.27, 0.165, 0.2))
    boolean(visor, cap, "INTERSECT")
    rim = sphere("Plate", (0, 0.02, -0.025), (0.167, 0.167, 0.167), segs=24, rings=12)
    boolean(rim, box("Plate", (0, -0.005, 0.11), (0.29, 0.185, 0.2)), "INTERSECT")
    boolean(rim, box("Plate", (0, -0.005, 0.15), (0.255, 0.15, 0.3)), "DIFFERENCE")
    for s in (-1, 1):
        cyl("Plate", (s * 0.158, 0.0, -0.02), 0.05, 0.05, axis="x", verts=18)
        cyl("Plate", (s * 0.185, 0.0, -0.02), 0.032, 0.012, axis="x", verts=14)
        sphere("Accent", (s * 0.165, 0.055, 0.035), (0.012, 0.012, 0.012), segs=8, rings=5)
        sphere("Accent", (s * 0.165, -0.035, 0.04), (0.010, 0.010, 0.010), segs=8, rings=5)
        cyl("Accent", (s * 0.05, 0.19, 0.02), 0.013, 0.02, axis="y", verts=10)
    box("Plate", (0.15, 0.045, -0.10), (0.055, 0.10, 0.12), bevel=0.012)
    box("Plate", (0, -0.085, -0.165), (0.20, 0.08, 0.05), bevel=0.015)
    torus("Plate", (0, -0.135, -0.04), 0.118, 0.022, axis="y", segs=20)
    return finish_part("Helmet_goliath")


def helmet_apex():
    sphere("Plate", (0, 0.03, -0.03), (0.158, 0.168, 0.182), segs=10, rings=7)
    box("Plate", (0, 0.19, -0.05), (0.045, 0.045, 0.28), bevel=0.012)
    box("Plate", (0, 0.055, 0.135), (0.25, 0.028, 0.07), euler=(-12, 0, 0), bevel=0.01)
    box("Visor", (0, 0.012, 0.142), (0.235, 0.05, 0.05), bevel=0.008)
    box("Plate", (0, -0.085, 0.112), (0.20, 0.075, 0.07), euler=(-22, 0, 0), bevel=0.015)
    for s in (-1, 1):
        box("Accent", (s * 0.075, 0.074, 0.16), (0.09, 0.01, 0.018), euler=(0, 0, s * 14))
        box("Plate", (s * 0.152, -0.03, 0.04), (0.04, 0.09, 0.11), bevel=0.012)
        box("Accent", (s * 0.173, -0.03, 0.04), (0.006, 0.055, 0.012))
    box("Plate", (0, 0.10, -0.20), (0.03, 0.12, 0.08), bevel=0.01)
    torus("Plate", (0, -0.135, -0.04), 0.118, 0.022, axis="y", segs=20)
    return finish_part("Helmet_apex", smooth_angle=28)


def torso_base():
    sphere("Fabric", (0, 0.13, 0.0), (0.18, 0.17, 0.13))
    sphere("Fabric", (0, 0.30, 0.0), (0.225, 0.175, 0.145), segs=20, rings=10)
    sphere("Fabric", (0, 0.39, -0.01), (0.245, 0.08, 0.13))
    cyl("Plate", (0, 0.455, -0.005), 0.078, 0.06, axis="y", verts=18)


def torso_goliath():
    torso_base()
    box("Pouch", (0, 0.35, 0.138), (0.31, 0.11, 0.04), bevel=0.012)
    for s in (-1, 1):
        box("Pouch", (s * 0.10, 0.37, 0.0), (0.045, 0.012, 0.29), bevel=0.004)  # strap over the shoulder
        box("Accent", (s * 0.11, 0.395, 0.16), (0.05, 0.016, 0.008))
    for x in (-0.085, 0.0, 0.085):
        box("Pouch", (x, 0.235, 0.155), (0.078, 0.09, 0.048), bevel=0.012)
        box("Pouch", (x, 0.275, 0.162), (0.082, 0.027, 0.052), bevel=0.008)
    box("Leather", (0.145, 0.19, 0.14), (0.105, 0.09, 0.058), bevel=0.012)
    box("Plate", (0, 0.28, -0.18), (0.28, 0.31, 0.10), bevel=0.02)
    for s in (-1, 1):
        cyl("Plate", (s * 0.078, 0.28, -0.245), 0.047, 0.30, axis="y", verts=16)
        sphere("Plate", (s * 0.078, 0.43, -0.245), (0.047, 0.03, 0.047), segs=16, rings=6)
        torus("Accent", (s * 0.078, 0.34, -0.245), 0.049, 0.006, axis="y", segs=16, minor_segs=4)
    return finish_part("Torso_goliath")


def torso_apex():
    torso_base()
    box("Plate", (0, 0.34, 0.14), (0.34, 0.15, 0.05), euler=(-8, 0, 0), bevel=0.025, segs=3)
    box("Plate", (0, 0.20, 0.132), (0.21, 0.07, 0.04), bevel=0.015)
    box("Plate", (0, 0.12, 0.128), (0.19, 0.06, 0.035), bevel=0.012)
    for s in (-1, 1):
        box("Accent", (s * 0.183, 0.22, 0.092), (0.012, 0.30, 0.012))
        box("Plate", (s * 0.17, 0.37, 0.065), (0.075, 0.09, 0.10), bevel=0.015)
    box("Accent", (0, 0.425, 0.13), (0.14, 0.01, 0.01))
    box("Leather", (0.13, 0.09, 0.14), (0.10, 0.08, 0.05), bevel=0.012)
    box("Plate", (0, 0.29, -0.155), (0.24, 0.28, 0.07), bevel=0.03)
    box("Accent", (0, 0.29, -0.192), (0.012, 0.22, 0.01))
    return finish_part("Torso_apex")


def pelvis():
    sphere("Fabric", (0, -0.07, 0.0), (0.18, 0.105, 0.135))
    torus("Leather", (0, -0.01, 0.0), 0.17, 0.026, axis="y", scale=(1.03, 1, 0.82), segs=24)
    box("Plate", (0, -0.01, 0.145), (0.06, 0.045, 0.02), bevel=0.006)
    for s in (-1, 1):
        box("Pouch", (s * 0.185, -0.05, 0.0), (0.05, 0.07, 0.08), bevel=0.01)
    return finish_part("Pelvis")


def arm_core():
    cyl("Fabric", (0, 0, 0.145), 0.064, 0.29, axis="z", r2=0.054)
    sphere("Fabric", (0, 0, 0), (0.07, 0.07, 0.07), segs=12, rings=6)
    torus("Fabric", (0, 0, 0.275), 0.055, 0.012, axis="z", segs=12, minor_segs=4)


def upper_arm_goliath():
    arm_core()
    sphere("Plate", (0, 0.04, 0.045), (0.10, 0.06, 0.12), segs=14, rings=7)
    box("Accent", (0, 0.097, 0.06), (0.07, 0.008, 0.055))
    return finish_part("UpperArm_goliath")


def upper_arm_apex():
    arm_core()
    box("Plate", (0, 0.045, 0.04), (0.135, 0.065, 0.14), bevel=0.025, segs=3)
    box("Plate", (0, 0.06, 0.12), (0.11, 0.05, 0.09), bevel=0.02)
    box("Accent", (0, 0.056, 0.205), (0.012, 0.012, 0.15))
    return finish_part("UpperArm_apex")


def forearm():
    cyl("Fabric", (0, 0, 0.135), 0.056, 0.27, axis="z", r2=0.046)
    sphere("Plate", (0, 0, 0), (0.06, 0.06, 0.06), segs=12, rings=6)
    cyl("Plate", (0, 0, 0.18), 0.061, 0.12, axis="z", verts=12)
    box("Screen", (0, 0.063, 0.17), (0.05, 0.012, 0.065), bevel=0.004)
    torus("Accent", (0, 0, 0.243), 0.054, 0.007, axis="z", segs=12, minor_segs=3)
    return finish_part("Forearm")


def glove(name, mirror):
    box("Glove", (0, 0.0, -0.015), (0.085, 0.045, 0.095), bevel=0.015)
    box("Plate", (0, 0.03, 0.02), (0.09, 0.02, 0.045), bevel=0.008)
    box("Glove", (0, -0.005, 0.055), (0.082, 0.032, 0.045), euler=(35, 0, 0), bevel=0.012)
    box("Glove", (0, -0.045, 0.07), (0.078, 0.03, 0.04), euler=(95, 0, 0), bevel=0.012)
    cyl("Glove", (-0.04, 0.02, 0.025), 0.013, 0.055, axis="z", euler=(90, -25, 0), verts=10)
    sphere("Glove", (-0.052, 0.02, 0.05), (0.014, 0.014, 0.016), segs=10, rings=6)
    cyl("Plate", (0, 0.005, -0.085), 0.046, 0.06, axis="z", verts=14)
    torus("Accent", (0, 0.005, -0.058), 0.047, 0.006, axis="z", segs=16, minor_segs=4)
    return finish_part(name, mirror_x=mirror)


def thigh():
    cyl("Fabric", (0, 0, 0.235), 0.098, 0.47, axis="z", r2=0.074)
    sphere("Fabric", (0, 0, 0), (0.096, 0.096, 0.096), segs=12, rings=6)
    torus("Accent", (0, 0, 0.32), 0.085, 0.009, axis="z", segs=14, minor_segs=3)
    box("Fabric", (0, 0, 0.22), (0.21, 0.05, 0.12), bevel=0.02)  # cargo pockets, both sides
    return finish_part("Thigh")


def shin():
    cyl("Fabric", (0, 0, 0.23), 0.074, 0.46, axis="z", r2=0.058)
    sphere("Fabric", (0, 0, 0), (0.078, 0.078, 0.078), segs=12, rings=6)
    sphere("Plate", (0, 0.06, 0.03), (0.082, 0.05, 0.092), segs=14, rings=7)
    torus("Accent", (0, 0.068, 0.03), 0.072, 0.008, axis="y", scale=(1, 1, 1.15), segs=14, minor_segs=3)
    return finish_part("Shin")


def boot():
    cyl("Leather", (0, 0.03, 0.0), 0.076, 0.21, axis="y", r2=0.08, verts=16)
    torus("Leather", (0, 0.135, 0.0), 0.079, 0.017, axis="y", segs=16, minor_segs=4)
    box("Leather", (0, -0.05, 0.06), (0.112, 0.075, 0.23), bevel=0.03, segs=2)
    box("Plate", (0, -0.055, 0.155), (0.107, 0.055, 0.07), bevel=0.025)
    box("Rubber", (0, -0.0925, 0.055), (0.122, 0.025, 0.26), bevel=0.008)
    for i, z in enumerate((0.03, 0.065, 0.10)):
        box("Lace", (0, -0.012 - i * 0.008, z), (0.06, 0.006, 0.008))
    return finish_part("Boot")


# ── preview (not exported) ───────────────────────────────────────────────────────────────────────
def two_bone(root, end, a, b, pole):
    d = end - root
    length = d.length
    direction = d / length
    c = min(max(length, abs(a - b) + 1e-4), a + b - 1e-4)
    along = (a * a - b * b + c * c) / (2 * c)
    height = math.sqrt(max(0.0, a * a - along * along))
    bend = pole - direction * pole.dot(direction)
    return root + direction * along + bend.normalized() * height


def place(src, pos_u, rot_b, look=None, offset_x=0.0):
    o = src.copy()
    bpy.context.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(U(pos_u[0] + offset_x, pos_u[1], pos_u[2])) @ rot_b.to_4x4()
    if look == "apex":
        for slot in o.material_slots:
            if slot.material and slot.material.name in APEX_PREVIEW:
                variant = bpy.data.materials.get(slot.material.name + "_apex_preview")
                if variant is None:
                    variant = bpy.data.materials.new(slot.material.name + "_apex_preview")
                    variant.diffuse_color = APEX_PREVIEW[slot.material.name]
                slot.link = "OBJECT"
                slot.material = variant
    return o


def preview(parts, path):
    V = Vector
    for look, ox in (("goliath", -0.45), ("apex", 0.45)):
        eyes = V((0, 1.65, 0))
        neck = eyes + V((0, -0.13, -0.08))
        waist = neck - V((0, 0.46, 0))
        ident = Matrix.Identity(3)
        place(parts["Helmet_" + look], eyes, ident, look, ox)
        place(parts["Torso_" + look], waist, ident, look, ox)
        place(parts["Pelvis"], waist, ident, look, ox)
        for s in (-1, 1):
            sh = neck + V((s * 0.19, -0.06, 0))
            wrist = sh + V((s * 0.07, -0.52, 0.10))
            elbow = two_bone(sh, wrist, 0.29, 0.27, V((s * 0.5, -1, -0.6)))
            out = V((s, 0, 0))
            place(parts["UpperArm_" + look], sh, unity_basis(elbow - sh, out), look, ox)
            place(parts["Forearm"], elbow, unity_basis(wrist - elbow, out), look, ox)
            hand_rot = unity_rot(75, 0, 0)
            grip = wrist - (M.transposed() @ (hand_rot @ (M @ V((0, 0.01, -0.075)))))
            place(parts["GloveR" if s > 0 else "GloveL"], grip, hand_rot, look, ox)
            hip = waist + V((s * 0.095, -0.07, 0))
            ankle = V((hip.x + s * 0.02, 0.08, hip.z + 0.03))
            knee = two_bone(hip, ankle, 0.47, 0.46, V((0, 0, 1)))
            place(parts["Thigh"], hip, unity_basis(knee - hip, V((0, 0, 1))), look, ox)
            place(parts["Shin"], knee, unity_basis(ankle - knee, V((0, 0, 1))), look, ox)
            place(parts["Boot"], ankle, Matrix.Identity(3), look, ox)
    for p in parts.values():
        p.hide_render = True

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.film_transparent = False
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    target = U(0, 0.95, 0)
    cam.location = U(1.6, 1.45, 3.4)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ── main ─────────────────────────────────────────────────────────────────────────────────────────
def main():
    clean_scene()
    builders = [helmet_goliath, helmet_apex, torso_goliath, torso_apex, pelvis, upper_arm_goliath,
                upper_arm_apex, forearm, lambda: glove("GloveR", False), lambda: glove("GloveL", True),
                thigh, shin, boot]
    parts = {}
    for build in builders:
        obj = build()
        parts[obj.name] = obj

    total = 0
    for name, obj in parts.items():
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        total += tris
        roles = [s.material.name for s in obj.material_slots if s.material]
        print("PART %-18s tris=%5d roles=%s" % (name, tris, ",".join(roles)))
    print("PARTS_TOTAL tris=%d" % total)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts.values():
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, object_types={"MESH"},
                             axis_forward="-Z", axis_up="Y", apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, use_mesh_modifiers=True)
    print("EXPORTED", OUT_FBX)
    if OUT_PREVIEW:
        preview(parts, OUT_PREVIEW)
        print("PREVIEW", OUT_PREVIEW)


main()
