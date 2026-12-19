"""
Headless Blender Python builder for the SLV-01 "Scrapper" modular hero ship.

Generates:
  1. Ziptide/Assets/Ziptide/Ship/Art/Scrapper/SLV01_Scrapper_Albedo.png
  2. Ziptide/Assets/Ziptide/Ship/Art/Scrapper/SLV01_Scrapper_Emission.png
  3. Ziptide/Assets/Ziptide/Ship/Art/Scrapper/SLV01_Scrapper.fbx
  4. Optional preview render when --preview <path.png> is passed.

Design faithfully follows docs/ConceptArt/SLV-01/*:
  - Asymmetrical 1970s used-future salvage tug (~12.6m long, +Z forward, +Y up, +X right)
  - Elevated wrap-around cockpit cab with panoramic front/side window frames & 3 floor observation panes
  - Cockpit console with yoke, left/right control lever quadrants, gauges, and holo launch pad
  - Sloped armored nose with 2x2 floodlights and ochre hazard-striped cheek plates
  - Exposed structural ribs, flank radiators, pipe runs, and signature left-flank cyan power port
  - Walkable interior deck: aft boarding hatch + deployable ramp, break room / 4-bunk quarters + lounge,
    and starboard hydroponics growing bay with 3 raised planter beds and overhead grow-light hoods
  - Signature quincunx aft engine drum (1 large central nozzle + 4 outer thrusters in heavy banded collar)
  - 4 splayed hydraulic landing legs with broad flat skids wider than the hull beam
  - Articulated 5-segment left-flank robotic salvage claw arm (shoulder, upper, fore, wrist, 3 fingers)

Uses only 3 shared material slots so Unity maps directly to 3 GPU-instanced URP materials:
  0: Scrapper_Hull_Primary
  1: Scrapper_Trim_Metal
  2: Scrapper_Emissive_Accent

Run:
  blender -b --factory-startup -P Tools/build_slv01_scrapper.py
"""

from __future__ import annotations

import math
import os
import struct
import sys
import zlib
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
ART_DIR = REPO_ROOT / "Ziptide" / "Assets" / "Ziptide" / "Ship" / "Art" / "Scrapper"
FBX_PATH = ART_DIR / "SLV01_Scrapper.fbx"
ALBEDO_PATH = ART_DIR / "SLV01_Scrapper_Albedo.png"
EMISSION_PATH = ART_DIR / "SLV01_Scrapper_Emission.png"

# Atlas UV regions (normalized 0..1 boxes on a 4x4 grid of swatches).
# Each swatch is 128x128 in a 512x512 atlas with 4px bleed inside the cell.
SWATCHES = {
    "steel_blue_grey": (0, 3),
    "steel_alt_dark": (1, 3),
    "hazard_stripes": (2, 3),
    "oxidized_teal": (3, 3),
    "gunmetal": (0, 2),
    "copper_brass": (1, 2),
    "leather_brown": (2, 2),
    "quilt_patchwork": (3, 2),
    "soil_dark": (0, 1),
    "foliage_green": (1, 1),
    "deck_grate": (2, 1),
    "rusted_orange": (3, 1),
    "emit_cyan": (0, 0),
    "emit_amber": (1, 0),
    "emit_warm_white": (2, 0),
    "emit_throat_glow": (3, 0),
}


def write_png_rgba(path: Path, width: int, height: int, pixels: bytearray) -> None:
    """Write an RGBA8 PNG using stdlib zlib (zero external dependencies inside Blender)."""
    raw_rows = bytearray()
    stride = width * 4
    # PNG is top-to-bottom; flip Y so (0,0) UV bottom-left matches Blender/Unity.
    for y in range(height - 1, -1, -1):
        raw_rows.append(0)
        start = y * stride
        raw_rows.extend(pixels[start : start + stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def hash01(x: int, y: int, seed: int) -> float:
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0x7FFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def clamp_byte(v: float) -> int:
    return max(0, min(255, int(round(v * 255.0))))


def generate_atlas_textures() -> None:
    size = 512
    cell = 128
    albedo = bytearray(size * size * 4)
    emission = bytearray(size * size * 4)

    def set_px(buf: bytearray, x: int, y: int, r: float, g: float, b: float, a: float = 1.0) -> None:
        idx = (y * size + x) * 4
        buf[idx] = clamp_byte(r)
        buf[idx + 1] = clamp_byte(g)
        buf[idx + 2] = clamp_byte(b)
        buf[idx + 3] = clamp_byte(a)

    for cy in range(4):
        for cx in range(4):
            for ly in range(cell):
                for lx in range(cell):
                    x = cx * cell + lx
                    y = cy * cell + ly
                    u = lx / float(cell - 1)
                    v = ly / float(cell - 1)
                    grit = (hash01(lx // 2, ly // 2, cx * 17 + cy * 31) - 0.5) * 0.08
                    seam = (lx < 4 or lx >= cell - 4 or ly < 4 or ly >= cell - 4)
                    r, g, b = 0.4, 0.44, 0.48
                    er, eg, eb = 0.0, 0.0, 0.0

                    if (cx, cy) == SWATCHES["steel_blue_grey"]:
                        r, g, b = 0.36 + grit, 0.43 + grit, 0.49 + grit
                        if seam:
                            r *= 0.72
                            g *= 0.72
                            b *= 0.72
                        elif hash01(lx // 8, ly // 8, 5) > 0.88:
                            # subtle weathered rust speckle
                            r += 0.14
                            g += 0.03
                            b -= 0.05
                    elif (cx, cy) == SWATCHES["steel_alt_dark"]:
                        r, g, b = 0.23 + grit, 0.28 + grit, 0.33 + grit
                        if seam:
                            r *= 0.7
                            g *= 0.7
                            b *= 0.7
                    elif (cx, cy) == SWATCHES["hazard_stripes"]:
                        stripe = ((lx + ly) // 22) % 2 == 0
                        if stripe:
                            r, g, b = 0.86 + grit * 0.6, 0.49 + grit * 0.5, 0.11
                        else:
                            r, g, b = 0.16 + grit * 0.4, 0.18 + grit * 0.4, 0.20
                        if hash01(lx // 3, ly // 3, 99) > 0.86:
                            r, g, b = 0.34, 0.38, 0.42  # chipped paint
                    elif (cx, cy) == SWATCHES["oxidized_teal"]:
                        r, g, b = 0.18 + grit, 0.38 + grit, 0.36 + grit
                        if seam:
                            r += 0.08
                            g -= 0.06
                            b -= 0.08
                    elif (cx, cy) == SWATCHES["gunmetal"]:
                        r, g, b = 0.17 + grit * 0.6, 0.19 + grit * 0.6, 0.21 + grit * 0.6
                    elif (cx, cy) == SWATCHES["copper_brass"]:
                        r, g, b = 0.62 + grit * 0.7, 0.42 + grit * 0.5, 0.21 + grit * 0.4
                    elif (cx, cy) == SWATCHES["leather_brown"]:
                        crease = math.sin(u * 12.0) * 0.03 + grit * 0.7
                        r, g, b = 0.38 + crease, 0.23 + crease * 0.7, 0.14 + crease * 0.5
                    elif (cx, cy) == SWATCHES["quilt_patchwork"]:
                        px = lx // 32
                        py = ly // 32
                        palette = [
                            (0.24, 0.36, 0.42),
                            (0.42, 0.33, 0.22),
                            (0.28, 0.38, 0.29),
                            (0.48, 0.29, 0.19),
                        ]
                        pr, pg, pb = palette[(px + py * 2) % len(palette)]
                        r, g, b = pr + grit * 0.5, pg + grit * 0.5, pb + grit * 0.5
                    elif (cx, cy) == SWATCHES["soil_dark"]:
                        r, g, b = 0.18 + grit, 0.13 + grit * 0.8, 0.09 + grit * 0.6
                    elif (cx, cy) == SWATCHES["foliage_green"]:
                        r, g, b = 0.18 + grit, 0.52 + grit, 0.24 + grit
                    elif (cx, cy) == SWATCHES["deck_grate"]:
                        grate = (lx % 16 < 4) or (ly % 16 < 4)
                        base = 0.26 if grate else 0.14
                        r, g, b = base + grit * 0.5, base + 0.02 + grit * 0.5, base + 0.04 + grit * 0.5
                    elif (cx, cy) == SWATCHES["rusted_orange"]:
                        r, g, b = 0.78 + grit * 0.6, 0.38 + grit * 0.4, 0.12
                    elif (cx, cy) == SWATCHES["emit_cyan"]:
                        r, g, b = 0.18, 0.92, 0.96
                        er, eg, eb = 0.18, 0.95, 1.00
                    elif (cx, cy) == SWATCHES["emit_amber"]:
                        r, g, b = 0.98, 0.72, 0.28
                        er, eg, eb = 1.00, 0.72, 0.26
                    elif (cx, cy) == SWATCHES["emit_warm_white"]:
                        r, g, b = 1.00, 0.94, 0.80
                        er, eg, eb = 1.00, 0.93, 0.78
                    elif (cx, cy) == SWATCHES["emit_throat_glow"]:
                        glow = 0.35 + 0.65 * (1.0 - v)
                        r, g, b = 0.92 * glow, 0.48 * glow, 0.14 * glow
                        er, eg, eb = r, g, b

                    set_px(albedo, x, y, max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)))
                    set_px(emission, x, y, er, eg, eb)

    write_png_rgba(ALBEDO_PATH, size, size, albedo)
    write_png_rgba(EMISSION_PATH, size, size, emission)


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def create_materials():
    albedo_img = bpy.data.images.load(str(ALBEDO_PATH))
    emission_img = bpy.data.images.load(str(EMISSION_PATH))

    def make_mat(name: str, metallic: float, roughness: float, emissive_strength: float = 0.0):
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = albedo_img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emissive_strength > 0.0:
            etex = nt.nodes.new("ShaderNodeTexImage")
            etex.image = emission_img
            nt.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emissive_strength
        return mat

    mat_hull = make_mat("Scrapper_Hull_Primary", metallic=0.22, roughness=0.62)
    mat_metal = make_mat("Scrapper_Trim_Metal", metallic=0.78, roughness=0.38)
    mat_emit = make_mat("Scrapper_Emissive_Accent", metallic=0.05, roughness=0.20, emissive_strength=2.2)
    return [mat_hull, mat_metal, mat_emit]


def assign_swatch_uv(bm: bmesh.types.BMesh, faces, swatch: str) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    cx, cy = SWATCHES[swatch]
    # Keep UV inside a safe 10% inset inside the 128x128 cell to eliminate atlas bleeding.
    u0 = (cx + 0.10) * 0.25
    u1 = (cx + 0.90) * 0.25
    v0 = (cy + 0.10) * 0.25
    v1 = (cy + 0.90) * 0.25
    for f in faces:
        n = len(f.loops)
        for i, loop in enumerate(f.loops):
            if n == 4:
                uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)][i]
            else:
                a = 2.0 * math.pi * i / max(1, n)
                uv = (0.5 * (u0 + u1) + 0.4 * (u1 - u0) * math.cos(a),
                      0.5 * (v0 + v1) + 0.4 * (v1 - v0) * math.sin(a))
            loop[uv_layer].uv = uv


def add_box(bm: bmesh.types.BMesh, center, size, mat_idx: int, swatch: str, rot_deg=(0.0, 0.0, 0.0)) -> None:
    sx, sy, sz = size
    rot = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ").to_matrix().to_4x4()
    xform = Matrix.Translation(Vector(center)) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=xform)
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    assign_swatch_uv(bm, faces, swatch)


def add_bevel_box(bm: bmesh.types.BMesh, center, size, mat_idx: int, swatch: str, bevel_amt: float = 0.05, rot_deg=(0.0, 0.0, 0.0)) -> None:
    sx, sy, sz = size
    rot = Euler((math.radians(rot_deg[0]), math.radians(rot_deg[1]), math.radians(rot_deg[2])), "XYZ").to_matrix().to_4x4()
    xform = Matrix.Translation(Vector(center)) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=xform)
    verts = set(res["verts"])
    edges = [e for e in bm.edges if all(v in verts for v in e.verts)]
    b_res = bmesh.ops.bevel(bm, geom=edges, offset=bevel_amt, segments=1, affect="EDGES")
    all_verts = verts | set(b_res.get("verts", []))
    faces = [f for f in bm.faces if all(v in all_verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    assign_swatch_uv(bm, faces, swatch)


def add_cyl_between(bm: bmesh.types.BMesh, a, b, r1: float, r2: float, segs: int, mat_idx: int, swatch: str) -> None:
    va = Vector(a)
    vb = Vector(b)
    delta = vb - va
    length = delta.length
    if length < 1e-4:
        return
    mid = (va + vb) * 0.5
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(delta / length)
    mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r1,
        radius2=r2,
        depth=length,
        matrix=mat,
    )
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    assign_swatch_uv(bm, faces, swatch)


def add_sphere(bm: bmesh.types.BMesh, center, radius: float, segs: int, rings: int, mat_idx: int, swatch: str) -> None:
    mat = Matrix.Translation(Vector(center))
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius, matrix=mat)
    verts = set(res["verts"])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    assign_swatch_uv(bm, faces, swatch)


def finish_mesh_object(name: str, bm: bmesh.types.BMesh, materials, parent=None, location=(0.0, 0.0, 0.0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name: str, parent=None, location=(0.0, 0.0, 0.0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.25
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(location)
    if parent is not None:
        obj.parent = parent
    return obj


# Blender coordinate mapping vs Unity FBX export:
# Blender uses Z-up, -Y forward (or +Y forward depending on FBX exporter settings).
# Using Blender's FBX exporter with axis_forward='-Z', axis_up='Y' maps:
#   Blender +X -> Unity -X? Wait: verify!
# Actually, let's check standard Unity FBX import with bakeAxisConversion=0:
# In Blender: right-handed (+X right, +Y forward, +Z up).
# FBX export with axis_forward='Z', axis_up='Y' maps Blender (X, Y, Z) -> Unity (-X, Z, Y) or similar.
# To eliminate ANY mirror ambiguity (especially port-only claw on -X!), we verify with Blender's
# axis_forward='-Z', axis_up='Y' OR build directly in Blender (+X right, +Y forward, +Z up) and
# export with global_scale=1.0, axis_forward='-Z', axis_up='Y', apply_unit_scale=True, use_space_transform=True.
# Note: in Unity, +Z forward, +Y up, +X right.
# In Blender default export (axis_forward='-Z', axis_up='Y'):
#   Blender +X -> Unity +X
#   Blender +Y -> Unity +Z (forward!)
#   Blender +Z -> Unity +Y (up!)
# Let's define a helper P(x, y_up, z_fwd) -> Blender (x, z_fwd, y_up) so ALL authoring code
# thinks in Unity space (+X right, +Y up, +Z forward), and check the claw ends up on -X (PORT)!


def U(x: float, y_up: float, z_fwd: float):
    return (x, z_fwd, y_up)


def U_size(sx: float, sy_up: float, sz_fwd: float):
    return (sx, sz_fwd, sy_up)


def U_rot(rx_pitch: float, ry_yaw: float, rz_roll: float):
    # Approximate Euler mapping for Blender (X=right, Y=fwd, Z=up)
    return (rx_pitch, rz_roll, ry_yaw)


def build_scrapper(mats):
    root = make_empty("SLV01_Scrapper_Model")

    # ── 1. EXTERIOR & STRUCTURAL HULL (walkable hollow main cabin + nose + engine cluster + legs) ──
    # Ship dimensions (Unity coordinates):
    #   Length Z: -6.2 (nozzle tips) .. +6.0 (nose tip) = 12.2 m
    #   Beam X:   -2.4 .. +2.4 (hull body 4.8m wide; legs splay to +/- 3.6m)
    #   Main interior deck Y: 0.0 (walkable floor top at Y=0.05; ground/skid bottoms at Y=-1.65)
    #   Main hull ceiling Y: 2.35; Cab floor Y=2.45 .. Cab roof Y=4.35
    bm_hull = bmesh.new()

    # Main floor slab (aft hatch z=-2.6 to bow wall z=+4.6)
    add_box(bm_hull, U(0.0, -0.05, 1.0), U_size(4.5, 0.18, 7.2), 0, "deck_grate")
    # Belly cargo pod & keel armor under floor
    add_bevel_box(bm_hull, U(0.0, -0.58, 0.4), U_size(3.7, 0.90, 6.2), 0, "steel_alt_dark", 0.10)
    # Hazard keel patches
    for side in (-1.0, 1.0):
        add_box(bm_hull, U(side * 2.15, -0.35, -0.8), U_size(0.24, 0.45, 1.8), 0, "hazard_stripes")
        add_box(bm_hull, U(side * 2.25, 0.95, 0.3), U_size(0.18, 0.85, 1.6), 1, "gunmetal")  # radiator panels
        for p in range(3):
            py = 0.20 + p * 0.34
            add_cyl_between(bm_hull, U(side * 2.22, py, -1.6), U(side * 2.22, py, 2.8), 0.06, 0.06, 8, 1, "gunmetal")

    # Port & Starboard structural walls (with window cutouts & door recess)
    # Starboard wall (+X) - solid lower + upper ribs + 2 warm cabin windows
    add_box(bm_hull, U(2.22, 0.55, 0.9), U_size(0.16, 1.25, 7.0), 0, "steel_blue_grey")
    add_box(bm_hull, U(2.22, 2.00, 0.9), U_size(0.16, 0.65, 7.0), 0, "steel_blue_grey")
    add_box(bm_hull, U(2.22, 1.45, 2.7), U_size(0.16, 0.70, 3.4), 0, "steel_blue_grey")
    add_box(bm_hull, U(2.22, 1.45, -1.6), U_size(0.16, 0.70, 2.0), 0, "steel_blue_grey")
    # Starboard 2x glowing upper side windows (matches side-view concept art)
    for wz in (-0.25, 0.45):
        add_box(bm_hull, U(2.24, 1.48, wz), U_size(0.08, 0.36, 0.48), 2, "emit_warm_white")

    # Port wall (-X) - leaves aft boarding doorway gap at z = -2.2 .. -1.0?
    # Actually we put the main boarding hatch at AFT (-Z) bulkhead AND a recessed port side service port + CyanPort!
    add_box(bm_hull, U(-2.22, 0.55, 0.9), U_size(0.16, 1.25, 7.0), 0, "steel_blue_grey")
    add_box(bm_hull, U(-2.22, 2.00, 0.9), U_size(0.16, 0.65, 7.0), 0, "steel_blue_grey")
    add_box(bm_hull, U(-2.22, 1.45, 2.7), U_size(0.16, 0.70, 3.4), 0, "steel_blue_grey")
    add_box(bm_hull, U(-2.22, 1.45, -1.6), U_size(0.16, 0.70, 2.0), 0, "steel_blue_grey")
    for wz in (-0.25, 0.45):
        add_box(bm_hull, U(-2.24, 1.48, wz), U_size(0.08, 0.36, 0.48), 2, "emit_warm_white")

    # Signature left-flank CYAN POWER PORT (coupler socket)
    add_box(bm_hull, U(-2.30, 0.60, 1.25), U_size(0.16, 0.64, 0.64), 1, "gunmetal")
    add_cyl_between(bm_hull, U(-2.34, 0.60, 1.25), U(-2.43, 0.60, 1.25), 0.18, 0.18, 12, 2, "emit_cyan")

    # Exposed interior & roof structural ribs (1970s industrial I-beam look)
    for rz in (-1.8, -0.6, 0.6, 1.8, 3.0):
        add_box(bm_hull, U(-2.06, 1.15, rz), U_size(0.16, 2.25, 0.16), 0, "oxidized_teal")
        add_box(bm_hull, U(2.06, 1.15, rz), U_size(0.16, 2.25, 0.16), 0, "oxidized_teal")
        add_box(bm_hull, U(0.0, 2.24, rz), U_size(4.28, 0.16, 0.18), 0, "oxidized_teal")

    # Roof deck (leaves cockpit stair opening at x = -0.7..+0.7, z = +1.3..+2.5 and floor glass viewports!)
    add_box(bm_hull, U(0.0, 2.38, -0.65), U_size(4.5, 0.16, 3.9), 0, "steel_blue_grey")
    add_box(bm_hull, U(-1.45, 2.38, 1.90), U_size(1.6, 0.16, 1.3), 0, "steel_blue_grey")
    add_box(bm_hull, U(1.45, 2.38, 1.90), U_size(1.6, 0.16, 1.3), 0, "steel_blue_grey")
    # Forward hull shoulder cheeks + armored bow bulkhead closing the hull cleanly under the cab (z = +2.45 .. +4.65)
    for side in (-1.0, 1.0):
        add_box(bm_hull, U(side * 1.82, 1.98, 3.55), U_size(0.76, 0.85, 2.25), 0, "steel_alt_dark")
    add_box(bm_hull, U(0.0, 1.25, 4.48), U_size(4.40, 2.35, 0.24), 0, "steel_blue_grey")
    add_bevel_box(bm_hull, U(0.0, 2.28, 3.55), U_size(2.90, 0.24, 2.15), 0, "steel_alt_dark", 0.04)
    # Roof machinery blocks & dorsal spine
    for i, mz in enumerate((-1.2, -0.3, 0.6)):
        add_bevel_box(bm_hull, U((i - 1) * 0.95, 2.66, mz), U_size(1.05, 0.42, 0.72), 1 if i == 1 else 0, "gunmetal" if i == 1 else "steel_alt_dark", 0.05)

    # Sloped Nose Block (z = +4.4 .. +5.9) with 2x2 floodlights & hazard cheeks
    add_bevel_box(bm_hull, U(0.0, 0.85, 5.15), U_size(3.8, 1.75, 1.45), 0, "steel_blue_grey", 0.12, rot_deg=(-8.0, 0.0, 0.0))
    add_bevel_box(bm_hull, U(0.0, 0.25, 5.75), U_size(2.9, 0.95, 0.75), 0, "steel_alt_dark", 0.08, rot_deg=(-18.0, 0.0, 0.0))
    for side in (-1.0, 1.0):
        add_box(bm_hull, U(side * 1.72, 0.62, 5.20), U_size(0.45, 1.05, 1.05), 0, "hazard_stripes", rot_deg=(-8.0, 0.0, 0.0))
        # 2x2 vertical headlight/floodlight stacks
        for ly in (0.62, 1.02):
            add_box(bm_hull, U(side * 1.05, ly, 5.88), U_size(0.42, 0.26, 0.10), 2, "emit_warm_white")

    # Aft Bulkhead surrounding the walkable boarding doorway (door opening: x=-0.75..+0.75, y=0.0..2.05 at z=-2.6)
    add_box(bm_hull, U(-1.50, 1.15, -2.60), U_size(1.50, 2.35, 0.22), 0, "steel_alt_dark")
    add_box(bm_hull, U(1.50, 1.15, -2.60), U_size(1.50, 2.35, 0.22), 0, "steel_alt_dark")
    add_box(bm_hull, U(0.0, 2.18, -2.60), U_size(1.60, 0.36, 0.22), 0, "steel_alt_dark")

    # Signature AFT QUINCUNX ENGINE CLUSTER (z = -2.65 .. -6.10, elevated slightly like concept art!)
    eng_y = 1.65
    add_cyl_between(bm_hull, U(0.0, eng_y, -2.50), U(0.0, eng_y, -4.85), 1.85, 1.95, 18, 1, "gunmetal")
    # Heavy banded armor ribs around drum
    for bz in (-3.00, -3.75, -4.55):
        add_cyl_between(bm_hull, U(0.0, eng_y, bz + 0.14), U(0.0, eng_y, bz - 0.14), 2.02, 2.02, 18, 0, "steel_alt_dark")
    # Engine collar & hazard accent band
    add_cyl_between(bm_hull, U(0.0, eng_y, -4.75), U(0.0, eng_y, -5.15), 2.06, 1.96, 18, 0, "hazard_stripes")
    # Central turbine nozzle + inner throat glow
    add_cyl_between(bm_hull, U(0.0, eng_y, -4.90), U(0.0, eng_y, -5.95), 0.78, 0.92, 16, 1, "gunmetal")
    add_cyl_between(bm_hull, U(0.0, eng_y, -5.05), U(0.0, eng_y, -5.85), 0.56, 0.64, 14, 2, "emit_throat_glow")
    # Four outer quincunx nozzles (TL, TR, BL, BR)
    for qx in (-0.98, 0.98):
        for qy in (-0.92, 0.92):
            add_cyl_between(bm_hull, U(qx, eng_y + qy, -4.90), U(qx, eng_y + qy, -5.85), 0.44, 0.54, 12, 1, "gunmetal")
            add_cyl_between(bm_hull, U(qx, eng_y + qy, -5.05), U(qx, eng_y + qy, -5.75), 0.30, 0.36, 10, 2, "emit_throat_glow")
    # Lower auxiliary thruster/exhaust under engine drum (visible in Back View!)
    add_cyl_between(bm_hull, U(0.0, 0.10, -2.75), U(0.0, 0.10, -3.45), 0.46, 0.56, 12, 1, "gunmetal")
    add_cyl_between(bm_hull, U(0.0, 0.10, -3.10), U(0.0, 0.10, -3.40), 0.28, 0.32, 10, 2, "emit_throat_glow")

    # 4 Splayed Hydraulic Landing Legs (wider than hull, daylight between leg and hull!)
    for leg_z in (2.35, -1.65):
        for side in (-1.0, 1.0):
            hip = U(side * 1.95, -0.35, leg_z)
            knee = U(side * 3.05, -0.95, leg_z)
            foot = U(side * 3.35, -1.55, leg_z)
            add_cyl_between(bm_hull, hip, knee, 0.20, 0.18, 10, 0, "steel_alt_dark")
            add_cyl_between(bm_hull, knee, foot, 0.13, 0.13, 10, 1, "copper_brass")
            # Secondary hydraulic piston anchored from lower hull bracket to skid ankle
            add_cyl_between(bm_hull, U(side * 1.78, -0.62, leg_z + 0.18), U(side * 3.12, -1.48, leg_z + 0.12), 0.075, 0.075, 8, 1, "gunmetal")
            # Broad flat skid
            add_bevel_box(bm_hull, U(side * 3.35, -1.62, leg_z), U_size(0.85, 0.16, 1.55), 0, "steel_alt_dark", 0.04)
            # Hazard stripe collar on leg strut
            mid_leg = ((hip[0] + knee[0]) * 0.5, (hip[1] + knee[1]) * 0.5, (hip[2] + knee[2]) * 0.5)
            add_cyl_between(bm_hull, mid_leg, (mid_leg[0] + side * 0.18, mid_leg[1] + 0.18, mid_leg[2] - 0.12), 0.23, 0.23, 8, 0, "hazard_stripes")

    finish_mesh_object("Hull_Shell", bm_hull, mats, parent=root)

    # ── 2. COCKPIT CAB & WRAP-AROUND PANORAMIC MULTI-PANE WINDOWS ──
    # Cab sits on top at z = +2.45 .. +4.75, floor at y = 2.42 (with 3 glass observation panes looking down!),
    # ceiling at y = 4.30. Open framed windows for crystal-clear VR sightlines!
    bm_cab = bmesh.new()
    cab_y = 2.42
    # Side floor rails + center pilot seat platform (leaving 3 open floor-window bays at z=+3.9..+4.65!)
    add_box(bm_cab, U(0.0, cab_y, 3.15), U_size(3.0, 0.12, 1.35), 0, "deck_grate")
    add_box(bm_cab, U(-1.35, cab_y, 4.25), U_size(0.35, 0.12, 0.90), 0, "steel_alt_dark")
    add_box(bm_cab, U(1.35, cab_y, 4.25), U_size(0.35, 0.12, 0.90), 0, "steel_alt_dark")
    # 3 floor window mullion dividers (match 1784590296105.png)
    for mx in (-0.42, 0.42):
        add_box(bm_cab, U(mx, cab_y, 4.25), U_size(0.08, 0.10, 0.90), 1, "gunmetal")
    add_box(bm_cab, U(0.0, cab_y, 4.70), U_size(3.05, 0.14, 0.16), 0, "steel_blue_grey")
    # Cab lower nose lip + twin cab headlights
    add_box(bm_cab, U(0.0, cab_y + 0.26, 4.72), U_size(2.96, 0.56, 0.20), 0, "steel_blue_grey")
    for side in (-1.0, 1.0):
        add_box(bm_cab, U(side * 1.05, cab_y + 0.18, 4.82), U_size(0.42, 0.16, 0.08), 2, "emit_warm_white")

    # Cab roof & overhead instrument brow
    add_bevel_box(bm_cab, U(0.0, 4.32, 3.60), U_size(3.12, 0.18, 2.48), 0, "steel_blue_grey", 0.06)
    add_box(bm_cab, U(0.0, 4.10, 4.55), U_size(2.86, 0.24, 0.36), 1, "gunmetal")
    add_box(bm_cab, U(0.0, 4.10, 4.38), U_size(0.42, 0.14, 0.08), 2, "emit_cyan")  # overhead CRT
    # Short antenna mast (keeps bounding box compact)
    add_cyl_between(bm_cab, U(1.15, 4.40, 2.85), U(1.18, 4.88, 2.80), 0.025, 0.015, 6, 1, "gunmetal")

    # Panoramic window mullions (front pillars + port/starboard roll-cage pipes + rear cab bulkhead)
    for side in (-1.0, 1.0):
        # Front A-pillars
        add_cyl_between(bm_cab, U(side * 1.44, cab_y + 0.52, 4.72), U(side * 1.40, 4.24, 4.62), 0.075, 0.075, 8, 0, "steel_blue_grey")
        # Side B-pillars & rear cab wall
        add_box(bm_cab, U(side * 1.46, cab_y + 0.94, 3.00), U_size(0.14, 1.88, 1.10), 0, "steel_blue_grey")
        add_box(bm_cab, U(side * 1.46, cab_y + 0.40, 4.12), U_size(0.14, 0.80, 1.20), 0, "steel_blue_grey")
        # Worn hazard-striped interior roll-cage frame around side windows
        add_cyl_between(bm_cab, U(side * 1.38, cab_y + 0.84, 3.55), U(side * 1.38, cab_y + 0.84, 4.62), 0.045, 0.045, 8, 0, "hazard_stripes")
        add_cyl_between(bm_cab, U(side * 1.38, cab_y + 1.28, 3.55), U(side * 1.38, cab_y + 1.28, 4.62), 0.045, 0.045, 8, 0, "hazard_stripes")
        # Exterior side mirrors (visible in 1784590296105.png!)
        add_cyl_between(bm_cab, U(side * 1.52, cab_y + 1.15, 4.55), U(side * 1.82, cab_y + 1.15, 4.65), 0.025, 0.025, 6, 1, "gunmetal")
        add_box(bm_cab, U(side * 1.82, cab_y + 1.12, 4.66), U_size(0.08, 0.42, 0.20), 1, "gunmetal")
        # Side cab orange hazard stripe outside
        add_box(bm_cab, U(side * 1.54, cab_y + 0.45, 3.40), U_size(0.04, 0.16, 1.65), 0, "rusted_orange")
    # Rear cab bulkhead with stairway opening down into mid-hull
    add_box(bm_cab, U(-1.05, cab_y + 0.94, 2.44), U_size(0.90, 1.88, 0.16), 0, "steel_blue_grey")
    add_box(bm_cab, U(1.05, cab_y + 0.94, 2.44), U_size(0.90, 1.88, 0.16), 0, "steel_blue_grey")

    # Pilot seat (cracked brown leather) & wrap-around dashboard desk
    add_bevel_box(bm_cab, U(0.0, cab_y + 0.36, 3.22), U_size(0.68, 0.18, 0.62), 0, "leather_brown", 0.04)
    add_bevel_box(bm_cab, U(0.0, cab_y + 0.84, 2.94), U_size(0.64, 0.86, 0.16), 0, "leather_brown", 0.04, rot_deg=(-8.0, 0.0, 0.0))
    # Dashboard & side consoles
    add_bevel_box(bm_cab, U(0.0, cab_y + 0.62, 4.46), U_size(2.40, 0.42, 0.54), 1, "gunmetal", 0.03, rot_deg=(-12.0, 0.0, 0.0))
    add_bevel_box(bm_cab, U(-1.05, cab_y + 0.56, 3.85), U_size(0.56, 0.48, 0.95), 1, "gunmetal", 0.03)
    add_bevel_box(bm_cab, U(1.05, cab_y + 0.56, 3.85), U_size(0.56, 0.48, 0.95), 1, "gunmetal", 0.03)
    # Analog gauge cluster & right radar screen
    for gx in (-0.28, -0.10, 0.08, 0.26):
        add_cyl_between(bm_cab, U(gx, cab_y + 0.80, 4.24), U(gx, cab_y + 0.80, 4.18), 0.055, 0.055, 10, 2, "emit_cyan")
    add_cyl_between(bm_cab, U(1.05, cab_y + 0.82, 4.10), U(1.05, cab_y + 0.88, 4.10), 0.12, 0.12, 12, 2, "emit_cyan")
    # Warm goose-neck cockpit desk lamp on starboard pillar
    add_cyl_between(bm_cab, U(1.36, cab_y + 1.38, 3.92), U(1.16, cab_y + 1.46, 3.96), 0.02, 0.02, 6, 1, "copper_brass")
    add_cyl_between(bm_cab, U(1.16, cab_y + 1.46, 3.96), U(1.12, cab_y + 1.36, 3.96), 0.04, 0.09, 10, 2, "emit_amber")
    # Stairs connecting main deck (y=0.05, z=1.15) up to cockpit (y=2.42, z=2.50)
    for st in range(6):
        t = (st + 0.5) / 6.0
        sy = 0.25 + t * 2.05
        sz = 1.25 + t * 1.25
        add_box(bm_cab, U(0.0, sy, sz), U_size(1.10, 0.10, 0.34), 0, "deck_grate")

    finish_mesh_object("Cockpit_Shell", bm_cab, mats, parent=root)

    # Interactive Cockpit Sub-meshes (separate objects so XRI levers/yoke pivot cleanly!)
    def build_lever_mesh(name: str, pivot_u, handle_color: str):
        bm = bmesh.new()
        add_cyl_between(bm, (0.0, 0.0, 0.0), (0.0, 0.0, 0.26), 0.024, 0.024, 8, 1, "gunmetal")
        add_bevel_box(bm, (0.0, 0.0, 0.28), (0.12, 0.05, 0.06), 0, handle_color, 0.01)
        return finish_mesh_object(name, bm, mats, parent=root, location=U(*pivot_u))

    build_lever_mesh("FlightYoke_Pivot", (0.0, cab_y + 0.72, 4.12), "rusted_orange")
    build_lever_mesh("ThrottleLever_Pivot", (-0.98, cab_y + 0.80, 3.72), "rusted_orange")
    build_lever_mesh("ArmSwingLever_Pivot", (-1.12, cab_y + 0.80, 3.96), "hazard_stripes")
    build_lever_mesh("ArmExtendLever_Pivot", (0.98, cab_y + 0.80, 3.72), "hazard_stripes")

    # ── 3. BREAK ROOM, BUNK QUARTERS & HYDROPONICS GROWING BAY ──
    bm_int = bmesh.new()
    # Port side: 2x2 bunk alcoves (x = -1.65, z = -1.4 .. +1.2)
    add_bevel_box(bm_int, U(-1.62, 1.05, -0.10), U_size(0.95, 2.00, 2.50), 0, "steel_alt_dark", 0.05)
    for row in (0, 1):
        for col in (0, 1):
            by = 0.42 + row * 0.96
            bz = -0.68 + col * 1.18
            # Patchwork quilt mattress + pillow + warm fairy string strip
            add_bevel_box(bm_int, U(-1.54, by, bz), U_size(0.76, 0.16, 1.02), 0, "quilt_patchwork", 0.03)
            add_bevel_box(bm_int, U(-1.54, by + 0.12, bz - 0.34), U_size(0.56, 0.10, 0.26), 0, "quilt_patchwork", 0.02)
            add_box(bm_int, U(-1.14, by + 0.56, bz), U_size(0.03, 0.04, 0.92), 2, "emit_amber")
    # Tall locker + porthole frame near aft port corner
    add_bevel_box(bm_int, U(-1.65, 1.00, -1.95), U_size(0.65, 1.85, 0.65), 0, "steel_blue_grey", 0.03)
    add_cyl_between(bm_int, U(-2.14, 1.35, -1.85), U(-2.06, 1.35, -1.85), 0.36, 0.36, 14, 1, "copper_brass")
    add_cyl_between(bm_int, U(-2.12, 1.35, -1.85), U(-2.04, 1.35, -1.85), 0.28, 0.28, 14, 2, "emit_cyan")

    # Center-forward lounge booth & holo table (x = -0.55..+0.45, z = +0.55)
    add_bevel_box(bm_int, U(-0.55, 0.34, 0.25), U_size(0.56, 0.44, 1.25), 0, "leather_brown", 0.04)
    add_bevel_box(bm_int, U(0.05, 0.42, 0.25), U_size(0.54, 0.10, 0.85), 1, "gunmetal", 0.02)
    add_cyl_between(bm_int, U(0.05, 0.47, 0.25), U(0.05, 0.53, 0.25), 0.16, 0.14, 10, 2, "emit_cyan")

    # Starboard side: Hydroponics Growing Bay (x = +1.45, z = -1.6 .. +1.2)
    # 3 corrugated raised planter beds + soil + glowing/green plants + overhead grow-light hoods
    for i, pz in enumerate((-1.25, -0.15, 0.95)):
        add_bevel_box(bm_int, U(1.48, 0.36, pz), U_size(0.95, 0.56, 0.82), 0, "steel_alt_dark", 0.03)
        add_box(bm_int, U(1.48, 0.63, pz), U_size(0.84, 0.06, 0.72), 0, "soil_dark")
        # Stylized foliage cluster + glowing fuel gourd on front bed
        if i == 2:
            add_sphere(bm_int, U(1.48, 0.84, pz), 0.20, 10, 8, 2, "emit_amber")
            add_box(bm_int, U(1.48, 1.04, pz), U_size(0.24, 0.14, 0.24), 0, "foliage_green")
        else:
            for k in range(3):
                add_cyl_between(bm_int, U(1.28 + k * 0.20, 0.65, pz), U(1.26 + k * 0.20, 0.98 + (k % 2) * 0.12, pz), 0.06, 0.02, 6, 0, "foliage_green")
        # Overhead grow-light hood
        add_bevel_box(bm_int, U(1.48, 1.98, pz), U_size(0.68, 0.10, 0.32), 0, "oxidized_teal", 0.02)
        add_box(bm_int, U(1.48, 1.92, pz), U_size(0.58, 0.03, 0.22), 2, "emit_amber")

    # Hydroponics overhead water pipe & tool pegboard on starboard post
    add_cyl_between(bm_int, U(1.88, 1.60, -1.6), U(1.88, 1.60, 1.3), 0.04, 0.04, 8, 1, "copper_brass")
    add_box(bm_int, U(1.98, 1.25, 1.75), U_size(0.06, 0.52, 0.44), 1, "gunmetal")

    finish_mesh_object("Interior_Quarters_Hydroponics", bm_int, mats, parent=root)

    # ── 4. AFT BOARDING HATCH & DEPLOYABLE RAMP (at z = -2.60 .. -5.10) ──
    bm_hatch = bmesh.new()
    # Heavy rounded bulkhead door panel (pivots on left hinge at x=-0.75, y=0.05, z=-2.60)
    add_bevel_box(bm_hatch, U(0.75, 0.98, 0.0), U_size(1.42, 1.94, 0.14), 0, "steel_blue_grey", 0.05)
    add_cyl_between(bm_hatch, U(0.95, 1.02, -0.09), U(0.95, 1.02, -0.16), 0.24, 0.24, 12, 1, "copper_brass")
    add_cyl_between(bm_hatch, U(0.95, 1.48, -0.08), U(0.95, 1.48, -0.12), 0.16, 0.16, 12, 2, "emit_cyan")
    finish_mesh_object("BoardingHatch_Door", bm_hatch, mats, parent=root, location=U(-0.75, 0.05, -2.60))

    bm_ramp = bmesh.new()
    # Deployable ramp extending aft from z=-2.65 down to berth ground
    add_bevel_box(bm_ramp, U(0.0, 0.0, -1.25), U_size(1.60, 0.12, 2.50), 0, "deck_grate", 0.03)
    for side in (-1.0, 1.0):
        add_box(bm_ramp, U(side * 0.78, 0.12, -1.25), U_size(0.06, 0.24, 2.45), 0, "hazard_stripes")
    finish_mesh_object("BoardingRamp_Pivot", bm_ramp, mats, parent=root, location=U(0.0, 0.02, -2.65))

    # ── 5. ARTICULATED LEFT-FLANK ROBOTIC SALVAGE CLAW ARM (5 articulated pivots) ──
    # Port-flank shoulder at x = -2.28, y = 0.85, z = +3.65 (high crane elbow visible in beauty & cab floor views!)
    shoulder = make_empty("ClawArm_Shoulder", parent=root, location=U(-2.28, 0.85, 3.65))
    bm_sh = bmesh.new()
    add_bevel_box(bm_sh, U(-0.22, 0.0, 0.0), U_size(0.55, 0.48, 0.56), 1, "gunmetal", 0.05)
    finish_mesh_object("ClawArm_Shoulder_Mesh", bm_sh, mats, parent=shoulder)

    upper = make_empty("ClawArm_Upper", parent=shoulder, location=U(-0.42, 0.0, 0.0))
    bm_up = bmesh.new()
    add_cyl_between(bm_up, U(0.0, 0.0, 0.0), U(-0.52, 0.48, 0.88), 0.16, 0.14, 10, 0, "steel_alt_dark")
    add_cyl_between(bm_up, U(0.0, 0.22, 0.06), U(-0.44, 0.56, 0.78), 0.065, 0.065, 8, 1, "copper_brass")
    add_box(bm_up, U(-0.26, 0.24, 0.44), U_size(0.24, 0.24, 0.30), 0, "hazard_stripes")
    finish_mesh_object("ClawArm_Upper_Mesh", bm_up, mats, parent=upper)

    fore = make_empty("ClawArm_Fore", parent=upper, location=U(-0.52, 0.48, 0.88))
    bm_fo = bmesh.new()
    add_cyl_between(bm_fo, U(0.0, 0.0, 0.0), U(0.18, -1.25, 0.72), 0.13, 0.11, 10, 0, "steel_blue_grey")
    add_cyl_between(bm_fo, U(0.0, 0.14, 0.0), U(0.16, -1.05, 0.64), 0.055, 0.055, 8, 1, "gunmetal")
    finish_mesh_object("ClawArm_Fore_Mesh", bm_fo, mats, parent=fore)

    wrist = make_empty("ClawArm_Wrist", parent=fore, location=U(0.18, -1.25, 0.72))
    bm_wr = bmesh.new()
    add_cyl_between(bm_wr, U(0.0, 0.0, 0.0), U(0.0, -0.14, 0.22), 0.18, 0.20, 12, 1, "gunmetal")
    add_sphere(bm_wr, U(0.0, -0.10, 0.18), 0.10, 10, 8, 2, "emit_cyan")  # salvage tractor ring emitter
    finish_mesh_object("ClawArm_Wrist_Mesh", bm_wr, mats, parent=wrist)

    for f_idx, ang_deg in enumerate((-120.0, 0.0, 120.0)):
        rad = math.radians(ang_deg)
        fx = math.sin(rad) * 0.16
        fy = math.cos(rad) * 0.16
        finger = make_empty(f"ClawFinger_{f_idx}", parent=wrist, location=U(fx, -0.12 + fy * 0.4, 0.22))
        bm_fi = bmesh.new()
        add_cyl_between(bm_fi, U(0.0, 0.0, 0.0), U(fx * 1.1, fy * 0.6, 0.34), 0.055, 0.04, 8, 1, "gunmetal")
        add_cyl_between(bm_fi, U(fx * 1.1, fy * 0.6, 0.34), U(-fx * 0.35, -fy * 0.2, 0.56), 0.04, 0.02, 8, 0, "rusted_orange")
        finish_mesh_object(f"ClawFinger_{f_idx}_Mesh", bm_fi, mats, parent=finger)

    return root


def export_fbx() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.fbx(
        filepath=str(FBX_PATH),
        use_selection=False,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        object_types={"EMPTY", "MESH"},
        path_mode="AUTO",
    )


def render_preview(preview_path: Path) -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(preview_path)

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.07, 0.10, 0.14, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    light_data = bpy.data.lights.new("Sun", type="SUN")
    light_data.energy = 3.2
    light_obj = bpy.data.objects.new("Sun", light_data)
    scene.collection.objects.link(light_obj)
    light_obj.rotation_euler = Euler((math.radians(52), math.radians(15), math.radians(-38)), "XYZ")

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 35.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # 3/4 bow-port beauty angle showing cab, claw arm, cyan port, splayed legs, and engine drum
    cam_pos = Vector(U(-11.5, 5.2, 10.5))
    target = Vector(U(0.0, 1.2, 0.4))
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    preview_path = Path(argv[0]) if argv else None

    generate_atlas_textures()
    reset_scene()
    mats = create_materials()
    build_scrapper(mats)
    export_fbx()

    total_tris = sum(
        sum(len(p.vertices) - 2 for p in obj.data.polygons)
        for obj in bpy.data.objects
        if obj.type == "MESH"
    )
    print(f"[SLV-01 Builder] Exported {FBX_PATH} (tris={total_tris}, materials={len(mats)})")

    if preview_path is not None:
        render_preview(preview_path)
        print(f"[SLV-01 Builder] Rendered preview to {preview_path}")


if __name__ == "__main__":
    main()
