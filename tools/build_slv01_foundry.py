"""
Ziptide AAA 3D Asset & Rigging Foundry — SLV-01 "Scrapper" (Concept Silhouette Revision)
Faithfully matches docs/ConceptArt/SLV-01/1784573179889.png:
  - Chamfered octagonal armored hull suspended high off ground (Y=1.1m..5.2m+)
  - 4 splayed hydraulic A-frame strut legs with wide pontoon skids touching Y=0.0m
  - Massive ~3.6m diameter multi-ringed rear turbine nacelle pitched upward with 5 exhaust bells
  - Tapered front prow bumper + 2x2 vertical halogen headlights + safety-orange hazard cheeks
  - Distinct narrower stepped forward tug cab (~3.5m wide) perched high facing +Z
  - Recessed mid-flank radiator vents, external hydraulic pipe bundles, side floodlights, cyan core
  - Beefy front-left shoulder articulated hydraulic salvage claw arm
  - Complete walkable 2-deck interior & solid watertight 0.30m COL_* slabs enclosed inside hull

Run:
  blender -b --factory-startup -P Tools/build_slv01_foundry.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "Ziptide" / "Assets" / "Ziptide" / "Art" / "Generated" / "SLV01_Scrapper"
SPEC_PATH = OUT_DIR / "SLV01_Scrapper_spec.json"
FBX_PATH = OUT_DIR / "SLV01_Scrapper.fbx"
SHEET_PATH = OUT_DIR / "preview_sheet.png"
TMP_RENDERS_DIR = OUT_DIR / "_preview_panels"


def U(x: float, y_up: float, z_fwd: float) -> Vector:
    return Vector((x, z_fwd, y_up))


def U_size(sx: float, sy_up: float, sz_fwd: float) -> Tuple[float, float, float]:
    return (sx, sz_fwd, sy_up)


def load_spec() -> dict:
    if not SPEC_PATH.exists():
        raise FileNotFoundError(f"Blueprint spec missing: {SPEC_PATH}")
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Stage 2: Mathematical Zero-Intersection & Scale Assertion
# ---------------------------------------------------------------------------
def assert_spec_invariants(spec: dict) -> None:
    decks = spec["decks"]
    lower = decks["lower_deck"]
    upper = decks["upper_deck"]
    stair = decks["stairwell"]

    l_slab = lower["floor_slab_y"][1] - lower["floor_slab_y"][0]
    u_slab = upper["floor_slab_y"][1] - upper["floor_slab_y"][0]
    assert abs(l_slab - 0.30) < 1e-4, f"Lower floor slab {l_slab} != 0.30m"
    assert abs(u_slab - 0.30) < 1e-4, f"Upper floor slab {u_slab} != 0.30m"
    assert lower["interior_clearance_m"] >= 2.60 - 1e-4
    assert upper["interior_clearance_m"] >= 2.50 - 1e-4

    assert stair["width_m"] >= 1.40 - 1e-4
    incline_deg = math.degrees(math.atan2(stair["rise_m"], stair["run_m"]))
    assert incline_deg <= 35.0, f"Stair incline {incline_deg:.2f} deg > 35 deg"
    cut_z0, cut_z1 = stair["cutout_z_bounds"]
    ramp_z0, ramp_z1 = stair["ramp_z_start_bottom"], stair["ramp_z_end_top"]
    assert cut_z0 <= ramp_z0 and cut_z1 >= ramp_z1
    stair_y_at_cut0 = lower["walkable_floor_y"] + max(0.0, (cut_z0 - ramp_z0) / stair["run_m"]) * stair["rise_m"]
    assert (upper["floor_slab_y"][0] - stair_y_at_cut0) >= 2.40 - 1e-4

    bridge = upper["zones"]["forward_bridge"]
    assert bridge["facing"] == "+Z"
    seat_pos = Vector(bridge["anchors"]["ANCHOR_PilotSeat"])
    console_pos = Vector(bridge["anchors"]["ANCHOR_CockpitConsole"])
    assert console_pos.z > seat_pos.z
    shoulder = Vector(bridge["reach_check_from_seated_shoulder"]["reference_origin"])
    for ctrl in ("ANCHOR_FlightYoke", "ANCHOR_ThrottleLever", "ANCHOR_ArmControlLever", "ANCHOR_PortalSwitch"):
        p = Vector(bridge["anchors"][ctrl])
        dist = (p - shoulder).length
        assert 0.45 <= dist <= 0.65, f"{ctrl} reach {dist:.3f}m outside [0.45, 0.65]m"
        assert p.z > seat_pos.z

    hydro = upper["zones"]["hydroponics_bay"]
    hx0, hx1 = hydro["clear_x_bounds"]
    hz0, hz1 = hydro["clear_z_bounds"]
    beds = hydro["planter_beds"]
    min_clr = hydro["min_perimeter_clearance_m"]
    for b in beds:
        bx0, _, bz0 = b["box_min"]
        bx1, _, bz1 = b["box_max"]
        assert bx0 - hx0 >= min_clr - 1e-4, f"{b['name']} port clearance {bx0 - hx0:.2f}"
        assert hx1 - bx1 >= min_clr - 1e-4, f"{b['name']} stbd clearance {hx1 - bx1:.2f}"
        assert bz0 - hz0 >= min_clr - 1e-4, f"{b['name']} aft clearance {bz0 - hz0:.2f}"
        assert hz1 - bz1 >= min_clr - 1e-4, f"{b['name']} fore clearance {hz1 - bz1:.2f}"
        ax0, ax1 = hydro["central_aisle_x_bounds"]
        assert bx1 <= ax0 + 1e-4 or bx0 >= ax1 - 1e-4

    quarters = upper["zones"]["living_quarters_and_galley"]
    assert quarters["central_walkway_width_m"] >= 1.50 - 1e-4
    wx0, wx1 = quarters["central_walkway_x_bounds"]
    sx0, sx1 = stair["x_bounds"]
    assert sx1 <= wx0 + 1e-4
    bx0, bx1 = quarters["bunk_and_galley_x_bounds"]
    assert bx0 >= wx1 - 1e-4

    lwx0, lwx1 = lower["zones"]["cargo_hold"]["central_walkway_x_bounds"]
    for s in lower["zones"]["cargo_hold"]["cargo_sockets"]:
        cx, _, cz = s["pos"]
        fx, fz = s["footprint_m"]
        assert (cx + fx * 0.5 <= lwx0 + 1e-4) or (cx - fx * 0.5 >= lwx1 - 1e-4)
        if cx < 0:
            assert (cz + fz * 0.5 <= cut_z0 + 1e-4) or (cz - fz * 0.5 >= cut_z1 - 1e-4)

    print("[Foundry] Stage 2 Spatial & Zero-Intersection Assertions PASSED.")


# ---------------------------------------------------------------------------
# Procedural Bake Shaders (true linear RGB calibrated for Cycles OPTIX bake)
# ---------------------------------------------------------------------------
def build_procedural_bake_materials() -> Dict[str, bpy.types.Material]:
    mats: Dict[str, bpy.types.Material] = {}

    def make_mat(
        name: str,
        base_col: Tuple[float, float, float],
        edge_col: Tuple[float, float, float],
        metallic: float,
        roughness: float,
        noise_scale: float = 18.0,
        noise_amp: float = 0.025,
        bump_str: float = 0.25,
        bevel_radius: float = 0.018,
        stripe: bool = False,
        corrugated: bool = False,
        emit_col: Optional[Tuple[float, float, float]] = None,
        emit_str: float = 0.0,
    ) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        grime = nt.nodes.new("ShaderNodeTexNoise")
        grime.inputs["Scale"].default_value = 3.5
        grime.inputs["Detail"].default_value = 4.0
        nt.links.new(tex_coord.outputs["Object"], grime.inputs["Vector"])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        ramp_edge = nt.nodes.new("ShaderNodeValToRGB")
        ramp_edge.color_ramp.elements[0].position = 0.545
        ramp_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp_edge.color_ramp.elements[1].position = 0.635
        ramp_edge.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(geom.outputs["Pointiness"], ramp_edge.inputs["Fac"])

        def mix_rgba(fac_socket, col_a, col_b):
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            if isinstance(fac_socket, float):
                mx.inputs[0].default_value = fac_socket
            else:
                nt.links.new(fac_socket, mx.inputs[0])
            if isinstance(col_a, tuple):
                mx.inputs[6].default_value = col_a
            else:
                nt.links.new(col_a, mx.inputs[6])
            if isinstance(col_b, tuple):
                mx.inputs[7].default_value = col_b
            else:
                nt.links.new(col_b, mx.inputs[7])
            return mx.outputs[2]

        c_dark = (max(0.0, base_col[0] - noise_amp), max(0.0, base_col[1] - noise_amp), max(0.0, base_col[2] - noise_amp), 1.0)
        c_light = (min(1.0, base_col[0] + noise_amp * 0.7), min(1.0, base_col[1] + noise_amp * 0.7), min(1.0, base_col[2] + noise_amp * 0.7), 1.0)
        base_out = mix_rgba(noise.outputs["Fac"], c_dark, c_light)

        if stripe:
            wave = nt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "DIAGONAL"
            wave.inputs["Scale"].default_value = 3.8
            nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
            ramp_s = nt.nodes.new("ShaderNodeValToRGB")
            ramp_s.color_ramp.elements[0].position = 0.44
            ramp_s.color_ramp.elements[0].color = (0.014, 0.016, 0.020, 1.0)
            ramp_s.color_ramp.elements[1].position = 0.56
            ramp_s.color_ramp.elements[1].color = (base_col[0], base_col[1], base_col[2], 1.0)
            nt.links.new(wave.outputs["Fac"], ramp_s.inputs["Fac"])
            base_out = mix_rgba(0.92, base_out, ramp_s.outputs["Color"])

        final_col = mix_rgba(ramp_edge.outputs["Color"], base_out, (*edge_col, 1.0))
        nt.links.new(final_col, bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = metallic

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["From Min"].default_value = 0.0
        rough_map.inputs["From Max"].default_value = 1.0
        rough_map.inputs["To Min"].default_value = max(0.05, roughness - 0.14)
        rough_map.inputs["To Max"].default_value = min(0.98, roughness + 0.16)
        nt.links.new(grime.outputs["Fac"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

        bevel = nt.nodes.new("ShaderNodeBevel")
        bevel.samples = 4
        bevel.inputs["Radius"].default_value = bevel_radius
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.015
        if corrugated:
            wave_c = nt.nodes.new("ShaderNodeTexWave")
            wave_c.wave_type = "BANDS"
            wave_c.bands_direction = "X"
            wave_c.inputs["Scale"].default_value = 18.0
            nt.links.new(tex_coord.outputs["Object"], wave_c.inputs["Vector"])
            nt.links.new(wave_c.outputs["Fac"], bump.inputs["Height"])
        else:
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        if emit_col is not None and emit_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_str

        mats[name] = mat
        return mat

    # Exterior palette calibrated to 1784573179889.png
    make_mat("bake_steel_blue_grey", (0.048, 0.088, 0.138), (0.24, 0.27, 0.31), 0.62, 0.48, 16.0, 0.022, 0.28, 0.020)
    make_mat("bake_steel_cab_blue", (0.055, 0.115, 0.175), (0.26, 0.30, 0.34), 0.52, 0.46, 15.0, 0.020, 0.24, 0.018)
    make_mat("bake_steel_dark", (0.019, 0.024, 0.032), (0.18, 0.20, 0.24), 0.78, 0.44, 22.0, 0.012, 0.24, 0.016)
    make_mat("bake_hazard_orange", (0.720, 0.125, 0.006), (0.28, 0.22, 0.16), 0.24, 0.52, 18.0, 0.030, 0.25, 0.018, stripe=True)
    make_mat("bake_hazard_solid", (0.680, 0.120, 0.008), (0.30, 0.22, 0.14), 0.26, 0.50, 18.0, 0.028, 0.22, 0.016)
    make_mat("bake_oxidized_teal", (0.020, 0.115, 0.098), (0.20, 0.25, 0.24), 0.46, 0.56, 16.0, 0.018, 0.26, 0.018)
    make_mat("bake_gunmetal", (0.014, 0.016, 0.021), (0.22, 0.24, 0.28), 0.88, 0.34, 24.0, 0.008, 0.20, 0.015)
    make_mat("bake_copper", (0.360, 0.100, 0.028), (0.60, 0.28, 0.10), 0.88, 0.36, 22.0, 0.020, 0.18, 0.012)
    make_mat("bake_rust_ochre", (0.400, 0.075, 0.010), (0.24, 0.16, 0.10), 0.30, 0.66, 20.0, 0.035, 0.32, 0.018)

    # Interior palette
    make_mat("bake_interior_wall", (0.055, 0.068, 0.078), (0.20, 0.22, 0.24), 0.35, 0.58, 14.0, 0.018, 0.22, 0.016)
    make_mat("bake_deck_grate", (0.018, 0.021, 0.026), (0.18, 0.20, 0.22), 0.72, 0.48, 28.0, 0.010, 0.32, 0.014)
    make_mat("bake_leather", (0.130, 0.034, 0.009), (0.24, 0.09, 0.03), 0.04, 0.58, 26.0, 0.020, 0.24, 0.015)
    make_mat("bake_quilt", (0.045, 0.088, 0.068), (0.12, 0.16, 0.13), 0.02, 0.86, 16.0, 0.025, 0.22, 0.012)
    make_mat("bake_planter_corrug", (0.085, 0.105, 0.115), (0.26, 0.28, 0.30), 0.72, 0.44, 18.0, 0.018, 0.45, 0.014, corrugated=True)
    make_mat("bake_soil", (0.014, 0.009, 0.006), (0.03, 0.02, 0.01), 0.0, 0.94, 34.0, 0.008, 0.45, 0.010)
    make_mat("bake_foliage", (0.025, 0.225, 0.038), (0.08, 0.36, 0.09), 0.02, 0.64, 20.0, 0.025, 0.20, 0.010)
    make_mat("bake_console_emit", (0.016, 0.024, 0.030), (0.14, 0.18, 0.20), 0.40, 0.42, 22.0, 0.010, 0.15, 0.010, emit_col=(0.05, 0.48, 0.62), emit_str=0.8)

    return mats


# ---------------------------------------------------------------------------
# BMesh Collector + Sculpted Loft Builder
# ---------------------------------------------------------------------------
class MeshCollector:
    def __init__(self, name: str, mats: Dict[str, bpy.types.Material], collection: bpy.types.Collection):
        self.name = name
        self.mats = mats
        self.mat_index: Dict[str, int] = {}
        self.mat_list: List[bpy.types.Material] = []
        self.bm = bmesh.new()
        self.collection = collection

    def _slot(self, mat_key: str) -> int:
        if mat_key not in self.mat_index:
            self.mat_index[mat_key] = len(self.mat_list)
            self.mat_list.append(self.mats[mat_key])
        return self.mat_index[mat_key]

    def add_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        mat_key: str,
        rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        bevel: float = 0.0,
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
            return
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=U_size(sx, sy, sz), verts=tmp.verts)
        if bevel > 0.0:
            lim = min(bevel, min(sx, sy, sz) * 0.28)
            segs = 2 if bevel >= 0.025 else 1
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=lim, segments=segs, affect="EDGES", clamp_overlap=True)
        rx, ry, rz = [math.radians(a) for a in rot_deg]
        rot_mat = Euler((rx, rz, ry), "XYZ").to_matrix().to_4x4()
        trans_mat = Matrix.Translation(U(*center)) @ rot_mat
        self._merge_bm(tmp, trans_mat, self._slot(mat_key))

    def add_box_bounds(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat_key: str, bevel: float = 0.0) -> None:
        self.add_box(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), (x1 - x0, y1 - y0, z1 - z0), mat_key, bevel=bevel)

    def add_cylinder(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: Optional[float],
        segments: int,
        mat_key: str,
        cap_ends: bool = True,
    ) -> None:
        v0 = U(*p0)
        v1 = U(*p1)
        vec = v1 - v0
        length = vec.length
        if length <= 1e-5:
            return
        mid = (v0 + v1) * 0.5
        quat = vec.normalized().to_track_quat("Z", "Y")
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=cap_ends, cap_tris=False, segments=segments, radius1=r0, radius2=r0 if r1 is None else r1, depth=length)
        mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        self._merge_bm(tmp, mat, self._slot(mat_key))

    def add_lofted_sections(
        self,
        rings_u: List[List[Tuple[float, float, float]]],
        mat_key_per_segment: Optional[List[str]] = None,
        default_mat_key: str = "bake_steel_blue_grey",
        cap_start: bool = True,
        cap_end: bool = True,
        reverse_normals: bool = False,
    ) -> None:
        """Build a watertight lofted hull shell from ordered closed polygon loops."""
        n = len(rings_u[0])
        tmp = bmesh.new()
        v_rings = [[tmp.verts.new(U(*p)) for p in ring] for ring in rings_u]
        ring_faces = []
        for s_idx in range(len(v_rings) - 1):
            r0 = v_rings[s_idx]
            r1 = v_rings[s_idx + 1]
            mk = mat_key_per_segment[s_idx] if mat_key_per_segment else default_mat_key
            slot = self._slot(mk)
            for i in range(n):
                j = (i + 1) % n
                verts = [r0[i], r0[j], r1[j], r1[i]]
                if reverse_normals:
                    verts.reverse()
                try:
                    f = tmp.faces.new(verts)
                    ring_faces.append((f, slot))
                except ValueError:
                    pass
        if cap_start:
            verts = list(reversed(v_rings[0])) if not reverse_normals else list(v_rings[0])
            try:
                ring_faces.append((tmp.faces.new(verts), self._slot(default_mat_key)))
            except ValueError:
                pass
        if cap_end:
            verts = list(v_rings[-1]) if not reverse_normals else list(reversed(v_rings[-1]))
            try:
                ring_faces.append((tmp.faces.new(verts), self._slot(default_mat_key)))
            except ValueError:
                pass
        # Transfer explicitly preserving per-face slot and normals (without recalc flipping concave shells)
        vert_map = {v: self.bm.verts.new(v.co) for v in tmp.verts}
        for f, slot in ring_faces:
            try:
                nf = self.bm.faces.new([vert_map[v] for v in f.verts])
                nf.material_index = slot
                nf.smooth = False
            except ValueError:
                pass
        tmp.free()

    def _merge_bm(self, tmp: bmesh.types.BMesh, xform: Matrix, slot_idx: int) -> None:
        bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        vert_map = {v: self.bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([vert_map[v] for v in f.verts])
                nf.material_index = slot_idx
                nf.smooth = False
            except ValueError:
                pass
        tmp.free()

    def build_object(self, parent: Optional[bpy.types.Object] = None, location_u: Tuple[float, float, float] = (0, 0, 0)) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        for m in self.mat_list:
            obj.data.materials.append(m)
        if parent is not None:
            bpy.context.view_layer.update()
            obj.parent = parent
            obj.location = U(*location_u) - parent.matrix_world.translation
        else:
            obj.location = U(*location_u)
        self.collection.objects.link(obj)
        bpy.context.view_layer.update()
        return obj


def build_box_mesh_collider(
    name: str,
    x0: float, x1: float,
    y0: float, y1: float,
    z0: float, z1: float,
    parent: bpy.types.Object,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=U_size(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(U((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)), verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    collection.objects.link(obj)
    return obj


def build_ramp_collider(
    name: str,
    cx: float,
    width: float,
    y_bot: float,
    z_bot: float,
    y_top: float,
    z_top: float,
    thickness: float,
    parent: bpy.types.Object,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    dz = z_top - z_bot
    dy = y_top - y_bot
    length = math.hypot(dz, dy)
    angle = math.atan2(dy, dz)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=U_size(width, thickness, length), verts=bm.verts)
    n_y = math.cos(angle)
    n_z = -math.sin(angle)
    mid_y = (y_bot + y_top) * 0.5 - n_y * (thickness * 0.5)
    mid_z = (z_bot + z_top) * 0.5 - n_z * (thickness * 0.5)
    rot = Euler((angle, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(U(cx, mid_y, mid_z)) @ rot, verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    collection.objects.link(obj)
    return obj


def octagon_ring(z: float, x_bot: float, y_bot: float, x_mid: float, y_lo: float, y_hi: float, x_top: float, y_top: float) -> List[Tuple[float, float, float]]:
    # Counter-clockwise around +Z axis (looking from -Z toward +Z): right-bottom -> right-lo -> right-hi -> right-top -> left-top -> left-hi -> left-lo -> left-bottom
    return [
        (x_bot, y_bot, z),
        (x_mid, y_lo, z),
        (x_mid, y_hi, z),
        (x_top, y_top, z),
        (-x_top, y_top, z),
        (-x_mid, y_hi, z),
        (-x_mid, y_lo, z),
        (-x_bot, y_bot, z),
    ]


# ---------------------------------------------------------------------------
# Stage 3 & 4 Vessel Construction (Sculpted 1784573179889.png Silhouette)
# ---------------------------------------------------------------------------
def build_vessel(spec: dict, bake_mats: Dict[str, bpy.types.Material]):
    scene = bpy.context.scene
    col_main = bpy.data.collections.new("SLV01_Scrapper")
    scene.collection.children.link(col_main)

    root = bpy.data.objects.new("SLV01_Scrapper", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 1.0
    col_main.objects.link(root)

    glass_mats = {}
    for k, col, emit_c, emit_s, alpha in (
        ("trim_glass", (0.14, 0.28, 0.34), (0.05, 0.14, 0.18), 0.15, 0.42),
        ("trim_amber", (0.98, 0.72, 0.24), (1.00, 0.68, 0.20), 6.5, 1.0),
        ("trim_cyan", (0.18, 0.90, 0.98), (0.15, 0.92, 1.00), 7.5, 1.0),
        ("trim_warm_white", (1.00, 0.92, 0.78), (1.00, 0.90, 0.68), 5.0, 1.0),
    ):
        m = bpy.data.materials.new(k)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.12
        bsdf.inputs["Alpha"].default_value = alpha
        bsdf.inputs["Emission Color"].default_value = (*emit_c, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_s
        glass_mats[k] = m

    ext = MeshCollector("Exterior_Hull", bake_mats, col_main)
    intr = MeshCollector("Interior_Decks", bake_mats, col_main)
    trim = MeshCollector("GlassEmissive_Trim", glass_mats, col_main)

    # =========================================================================
    # 1. SCULPTED CHAMFERED OCTAGONAL ARMORED HULL BELLY (Suspended Y = 1.05..6.45)
    #    Built as a sleek multi-station octagonal loft matching 1784573179889.png!
    # =========================================================================
    outer_rings = [
        octagon_ring(-8.55, 1.60, 1.75, 2.45, 2.45, 3.65, 1.85, 4.30),   # Stern taper under giant turbine
        octagon_ring(-5.40, 2.15, 1.08, 3.20, 2.20, 4.35, 2.48, 6.15),   # Aft leg shoulder
        octagon_ring(-0.50, 2.15, 1.05, 3.20, 2.20, 4.45, 2.50, 6.45),   # Midship belly (hydro/quarters)
        octagon_ring(5.15,  2.15, 1.08, 3.15, 2.20, 4.30, 2.42, 6.00),   # Fore leg shoulder
        octagon_ring(7.60,  2.00, 1.40, 2.90, 2.35, 3.95, 2.05, 4.55),   # Nose slope down ahead of cab
        octagon_ring(9.40,  1.50, 1.95, 2.35, 2.50, 3.70, 1.75, 4.25),   # Tapered prow cheeks
    ]
    # Notice: stern face left closed around lower airlock frame visually or capped; let's build outer shell open at stern & bow detail
    ext.add_lofted_sections(
        outer_rings,
        mat_key_per_segment=["bake_steel_dark", "bake_steel_blue_grey", "bake_steel_blue_grey", "bake_steel_blue_grey", "bake_hazard_orange"],
        cap_start=False,
        cap_end=True,
    )

    # Forward Armored Radiator Bumper & Dual 2x2 Vertical Headlights (1784573179889.png exact prow!)
    ext.add_box((0.0, 2.85, 9.65), (1.95, 1.85, 0.62), "bake_steel_dark", bevel=0.05)
    ext.add_box((0.0, 2.85, 9.95), (1.35, 1.50, 0.14), "bake_gunmetal", bevel=0.02)
    for gx in (-0.45, -0.15, 0.15, 0.45):
        ext.add_box((gx, 2.85, 10.00), (0.09, 1.32, 0.08), "bake_steel_dark")
    # Tubular crash-bar frame around radiator nose
    for sx in (-1.05, 1.05):
        ext.add_cylinder((sx, 2.05, 9.92), (sx, 3.75, 9.78), 0.075, 0.075, 10, "bake_steel_blue_grey")
    ext.add_cylinder((-1.05, 3.75, 9.78), (1.05, 3.75, 9.78), 0.075, 0.075, 10, "bake_steel_blue_grey")
    ext.add_cylinder((-1.05, 2.05, 9.92), (1.05, 2.05, 9.92), 0.075, 0.075, 10, "bake_steel_blue_grey")
    # Dual vertical headlight pods flanking radiator bumper (2x2 halogen headlights)
    for hx in (-1.52, 1.52):
        ext.add_box((hx, 2.95, 9.62), (0.48, 1.32, 0.28), "bake_gunmetal", bevel=0.03)
        for hy in (2.56, 3.30):
            trim.add_box((hx, hy, 9.77), (0.34, 0.46, 0.06), "trim_amber")

    # Sculpted Bow & Flank Layered Armor Cladding + Diagonal Orange Hazard Plates
    for side in (-1, 1):
        # Sloped bow hazard cheek armor plates
        ext.add_box((side * 2.28, 2.90, 8.55), (0.42, 1.55, 1.45), "bake_hazard_orange", rot_deg=(0, side * -18, 0), bevel=0.04)
        # Angled lower leg fender flare sponsons (safety orange / ochre painted fenders over skids!)
        ext.add_box((side * 2.88, 2.05, 4.85), (0.72, 0.65, 2.15), "bake_hazard_orange", rot_deg=(0, 0, side * 26), bevel=0.04)
        ext.add_box((side * 2.92, 2.10, -5.05), (0.76, 0.68, 2.25), "bake_hazard_orange", rot_deg=(0, 0, side * 26), bevel=0.04)
        # Heavy angled hull armor ribs hugging the octagonal waist & upper shoulder
        for rz in (-5.2, -3.1, -1.0, 1.1, 3.2, 5.2):
            ext.add_box((side * 3.22, 3.32, rz), (0.20, 2.15, 0.30), "bake_oxidized_teal", bevel=0.025)
            ext.add_box((side * 2.82, 5.32, rz), (0.18, 1.85, 0.28), "bake_oxidized_teal", rot_deg=(0, 0, side * -22), bevel=0.02)
            # Rib gusset bolts (rivet detail for close-up silhouette & normal bake)
            for ry_b in (2.45, 3.32, 4.15):
                ext.add_cylinder((side * 3.30, ry_b, rz), (side * 3.36, ry_b, rz), 0.055, 0.045, 8, "bake_gunmetal")
            ext.add_cylinder((side * 2.88, 5.32, rz), (side * 2.95, 5.36, rz), 0.055, 0.045, 8, "bake_gunmetal")
        # Mid-flank recessed radiator vent pod & layered external hydraulic pipes
        ext.add_box((side * 3.24, 3.25, 1.45), (0.24, 1.35, 1.45), "bake_steel_dark", bevel=0.03)
        for vy in (2.80, 3.05, 3.30, 3.55, 3.80):
            ext.add_box((side * 3.37, vy, 1.45), (0.04, 0.10, 1.15), "bake_gunmetal")
        # Dual glowing white/warm side floodlight pods (upper rear shoulder of torso, matching 1784573179889.png!)
        ext.add_box((side * 2.96, 4.72, -2.55), (0.30, 0.52, 1.45), "bake_steel_dark", rot_deg=(0, 0, side * -22), bevel=0.02)
        for fz in (-2.90, -2.20):
            trim.add_box((side * 3.12, 4.76, fz), (0.06, 0.34, 0.52), "trim_warm_white", rot_deg=(0, 0, side * -22))
        # Thick layered external hydraulic conduits snaking along mid-flank and dorsal shoulder
        ext.add_cylinder((side * 3.26, 2.65, -4.6), (side * 3.26, 2.65, 6.2), 0.085, 0.085, 12, "bake_copper")
        ext.add_cylinder((side * 3.28, 2.90, -4.2), (side * 3.28, 2.90, 5.6), 0.070, 0.070, 12, "bake_gunmetal")
        ext.add_cylinder((side * 2.45, 6.25, -4.5), (side * 2.45, 5.15, 5.4), 0.11, 0.11, 12, "bake_gunmetal")
        # Circular upper deck hull portholes
        for pz in (2.2, -1.6, -3.8):
            ext.add_cylinder((side * 2.82, 5.20, pz), (side * 2.96, 5.28, pz), 0.40, 0.36, 18, "bake_oxidized_teal")
            trim.add_cylinder((side * 2.86, 5.22, pz), (side * 2.92, 5.26, pz), 0.27, 0.27, 14, "trim_glass")

    # Signature Glowing Cyan Side Power Core Housing + Pipe Manifold Cluster (Port & Starboard mid-flank)
    for side in (-1, 1):
        ext.add_box((side * 3.28, 2.65, -0.35), (0.28, 0.88, 1.05), "bake_gunmetal", bevel=0.03)
        trim.add_box((side * 3.43, 2.65, -0.35), (0.06, 0.44, 0.52), "trim_cyan")
        # Auxiliary pressure tank cylinders & gauge valves flanking cyan power core
        ext.add_cylinder((side * 3.28, 2.15, -1.25), (side * 3.28, 3.15, -1.25), 0.14, 0.14, 14, "bake_steel_dark")
        ext.add_cylinder((side * 3.28, 2.15, -1.58), (side * 3.28, 3.15, -1.58), 0.12, 0.12, 14, "bake_copper")
        ext.add_box((side * 3.30, 3.55, -0.35), (0.22, 0.42, 1.35), "bake_steel_dark", bevel=0.025)
        for gz_rib in (-0.75, -0.35, 0.05):
            ext.add_cylinder((side * 3.38, 3.55, gz_rib), (side * 3.44, 3.55, gz_rib), 0.10, 0.10, 12, "bake_oxidized_teal")
        # Horizontal armor seam weld straps along hull waist & upper bevels
        ext.add_box((side * 3.22, 2.30, 0.0), (0.09, 0.18, 10.60), "bake_steel_dark", bevel=0.015)
        ext.add_box((side * 2.86, 5.20, 0.0), (0.09, 0.16, 9.80), "bake_steel_dark", rot_deg=(0, 0, side * -22), bevel=0.015)

    # =========================================================================
    # 2. STEPPED NARROWER FORWARD TUG CAB (~3.5m wide, Z = +5.0..+9.0, Y = 4.30..6.95)
    # =========================================================================
    # Clearly narrower than the 6.4m hull beam, perched forward facing +Z!
    ext.add_box_bounds(-1.75, 1.75, 4.30, 5.25, 5.05, 9.05, "bake_steel_cab_blue", bevel=0.04)   # cab lower apron
    # Orange racing/safety waist stripe wrapping around the cab beltline
    ext.add_box_bounds(-1.78, 1.78, 4.92, 5.18, 5.05, 9.08, "bake_hazard_solid", bevel=0.01)
    # Narrow forward step marker lights under cab windshield
    for cx_l in (-1.30, 1.30):
        trim.add_box((cx_l, 4.72, 9.07), (0.34, 0.16, 0.06), "trim_amber")
    # Cab roof visor & overhead frame (Y = 6.62..6.95)
    ext.add_box_bounds(-1.78, 1.78, 6.62, 6.95, 5.00, 9.25, "bake_steel_cab_blue", bevel=0.04)
    ext.add_box_bounds(-1.45, 1.45, 6.95, 7.10, 5.25, 8.60, "bake_steel_dark", bevel=0.03)       # roof AC / sensor unit
    # Cab rear bulkhead & corner structural mullions
    ext.add_box_bounds(-1.75, 1.75, 5.25, 6.62, 4.95, 5.20, "bake_steel_cab_blue", bevel=0.02)
    for mx in (-1.68, 0.0, 1.68):
        ext.add_box((mx, 5.93, 9.00), (0.13, 1.38, 0.14), "bake_steel_dark", rot_deg=(-5, 0, 0))
    for side in (-1, 1):
        ext.add_box_bounds(min(side * 1.75, side * 1.55), max(side * 1.75, side * 1.55), 5.25, 6.62, 5.10, 6.55, "bake_steel_cab_blue", bevel=0.02)
        ext.add_box((side * 1.66, 5.93, 7.80), (0.12, 1.38, 0.14), "bake_steel_dark")
        # Side truck mirrors + whip antennas
        ext.add_cylinder((side * 1.75, 6.35, 8.75), (side * 2.15, 6.30, 8.92), 0.035, 0.035, 8, "bake_gunmetal")
        ext.add_cylinder((side * 1.75, 5.55, 8.75), (side * 2.15, 5.60, 8.92), 0.035, 0.035, 8, "bake_gunmetal")
        ext.add_box((side * 2.16, 5.95, 8.94), (0.09, 0.62, 0.22), "bake_gunmetal", bevel=0.02)
    ext.add_cylinder((-1.35, 7.05, 8.15), (-1.42, 7.95, 8.05), 0.02, 0.01, 6, "bake_gunmetal")
    ext.add_cylinder((1.35, 7.05, 6.20), (1.35, 7.75, 6.10), 0.02, 0.01, 6, "bake_gunmetal")
    # Wrap-around cab glass
    trim.add_box((0.0, 5.93, 8.98), (3.28, 1.32, 0.04), "trim_glass", rot_deg=(-5, 0, 0))
    for side in (-1, 1):
        trim.add_box((side * 1.64, 5.93, 7.80), (0.04, 1.30, 2.38), "trim_glass")

    # =========================================================================
    # 3. MASSIVE OVERSIZED MULTI-RINGED REAR TURBINE NACELLE (~3.6m Diameter!)
    #    Centered high in upper rear: Y = 5.45m, Z = -4.60m -> -10.15m, pitched +8 deg UP!
    # =========================================================================
    turb_pivot = Vector((0.0, 5.45, -7.20))
    turb_pitch_rad = math.radians(8.0)  # aft tilts UP toward +Y

    def T(lx: float, ly: float, lz: float) -> Tuple[float, float, float]:
        # Rotate local turbine coords around X by +8 deg, translate to turb_pivot
        cy = ly * math.cos(turb_pitch_rad) - lz * math.sin(turb_pitch_rad)
        cz = ly * math.sin(turb_pitch_rad) + lz * math.cos(turb_pitch_rad)
        return (turb_pivot.x + lx, turb_pivot.y + cy, turb_pivot.z + cz)

    # Massive 3.60m diameter armored turbine cowling barrel + segmented armor plates
    ext.add_cylinder(T(0.0, 0.0, 2.55), T(0.0, 0.0, 1.85), 1.72, 1.84, 36, "bake_steel_dark")     # Front intake shroud
    ext.add_cylinder(T(0.0, 0.0, 1.85), T(0.0, 0.0, 0.15), 1.86, 1.82, 36, "bake_steel_blue_grey") # Main 3.6m drum
    ext.add_cylinder(T(0.0, 0.0, 0.15), T(0.0, 0.0, -0.45), 1.92, 1.92, 36, "bake_oxidized_teal") # Heavy bolted collar band
    ext.add_cylinder(T(0.0, 0.0, -0.45), T(0.0, 0.0, -1.65), 1.76, 1.56, 36, "bake_steel_dark")   # Tapered rear housing
    # 16 Radial stator louver vanes inside front intake shroud + 16 radial bolt lugs on collar
    for st_i in range(16):
        ang = math.radians(st_i * 22.5)
        cx_s, cy_s = math.cos(ang), math.sin(ang)
        ext.add_cylinder(T(cx_s * 0.45, cy_s * 0.45, 2.25), T(cx_s * 1.65, cy_s * 1.65, 2.25), 0.06, 0.08, 8, "bake_gunmetal")
        ext.add_cylinder(T(cx_s * 1.86, cy_s * 1.86, -0.15), T(cx_s * 2.02, cy_s * 2.02, -0.15), 0.09, 0.07, 10, "bake_gunmetal")
    # Heavy under-slung cooling pipe loops wrapping beneath the turbine drum
    for ux in (-0.95, -0.45, 0.0, 0.45, 0.95):
        ext.add_cylinder(T(ux, -1.78, 1.85), T(ux, -1.78, -1.35), 0.10, 0.10, 12, "bake_copper")
        ext.add_cylinder(T(ux, -1.96, 1.45), T(ux, -1.96, -1.05), 0.08, 0.08, 12, "bake_gunmetal")
    # 8 Heavy segmented curved armor plates around drum exterior
    for seg_i in range(8):
        ang = math.radians(seg_i * 45.0 + 22.5)
        sx_p = math.cos(ang) * 1.86
        sy_p = math.sin(ang) * 1.86
        ext.add_box(T(sx_p, sy_p, 1.00), (0.68, 0.24, 1.75), "bake_steel_blue_grey", rot_deg=(-8, 0, math.degrees(ang) + 90), bevel=0.03)
    # 5 Heavy Exhaust Nozzle Bells bursting from rear of drum + inner cones + cyan glowing cores
    exhaust_offsets = [(0.0, 0.0, 0.64), (-0.92, 0.80, 0.46), (0.92, 0.80, 0.46), (-0.92, -0.80, 0.46), (0.92, -0.80, 0.46)]
    for ex, ey, er in exhaust_offsets:
        ext.add_cylinder(T(ex, ey, -1.55), T(ex, ey, -2.55), er * 0.88, er * 1.12, 32, "bake_gunmetal")
        ext.add_cylinder(T(ex, ey, -2.35), T(ex, ey, -2.75), er * 1.12, er * 1.16, 32, "bake_steel_dark")
        ext.add_cylinder(T(ex, ey, -2.00), T(ex, ey, -2.65), er * 0.34, er * 0.08, 16, "bake_gunmetal")
        trim.add_cylinder(T(ex, ey, -2.10), T(ex, ey, -2.25), er * 0.64, er * 0.64, 20, "trim_cyan")

    # Heavy Dorsal Pipe Bundles connecting Cab/Spine back into the 3.6m Turbine Intake
    for px in (-0.85, -0.42, 0.0, 0.42, 0.85):
        ext.add_cylinder((px, 6.45, -5.0), (px, 6.55, 5.15), 0.14 if abs(px) < 0.1 else 0.10, 0.10, 12, "bake_gunmetal")
    for pz_c in (-4.2, -1.8, 0.6, 3.0):
        ext.add_box((0.0, 6.48, pz_c), (2.15, 0.24, 0.26), "bake_steel_dark", bevel=0.025)

    # =========================================================================
    # 4. 4 SPLAYED HYDRAULIC A-FRAME STRUT LEGS + WIDE PONTOON SKIDS (Y = 0.00m)
    # =========================================================================
    for side in (-1, 1):
        for leg_z, splay_z in ((4.85, 0.85), (-5.05, -0.95)):
            foot_x = side * 3.15
            foot_z = leg_z + splay_z
            # Wide heavy pontoon skid touching Y = 0.00m (chamfered toe/heel)
            ext.add_box((foot_x, 0.14, foot_z), (0.72, 0.28, 2.35), "bake_gunmetal", bevel=0.04)
            ext.add_box((foot_x, 0.28, foot_z), (0.58, 0.12, 1.85), "bake_steel_dark", bevel=0.02)
            # Upper shoulder socket on angled belly fender (X = ±2.55, Y = 1.95, Z = leg_z)
            hip = (side * 2.45, 1.90, leg_z)
            # Twin angled hydraulic piston struts + central A-frame arm
            ext.add_cylinder(hip, (foot_x, 0.28, foot_z), 0.22, 0.17, 12, "bake_steel_blue_grey")
            ext.add_cylinder((hip[0], hip[1] - 0.15, leg_z + 0.35), (foot_x - side * 0.08, 0.28, foot_z + 0.55), 0.11, 0.09, 10, "bake_steel_dark")
            ext.add_cylinder((hip[0], hip[1] - 0.15, leg_z - 0.35), (foot_x - side * 0.08, 0.28, foot_z - 0.55), 0.11, 0.09, 10, "bake_hazard_solid")
            # Cross-brace knuckle
            ext.add_box(((hip[0] + foot_x) * 0.5, 1.08, (leg_z + foot_z) * 0.5), (0.34, 0.28, 1.25), "bake_gunmetal", bevel=0.02)

    # =========================================================================
    # 5. LOWER AFT STERN BULKHEAD + DEPLOYABLE BOARDING RAMP (Y=1.40 -> 0.00)
    # =========================================================================
    ext.add_box_bounds(-2.25, -0.90, 1.40, 4.05, -8.55, -8.25, "bake_steel_dark", bevel=0.03)
    ext.add_box_bounds(0.90, 2.25, 1.40, 4.05, -8.55, -8.25, "bake_steel_dark", bevel=0.03)
    ext.add_box_bounds(-0.90, 0.90, 3.55, 4.05, -8.55, -8.25, "bake_steel_dark", bevel=0.03)
    # Airlock frame & compact ramp from (0, 1.40, -8.30) down to (0, 0.00, -11.40) beneath turbine!
    ramp_len = math.hypot(3.10, 1.40)
    ramp_ang = math.degrees(math.atan2(1.40, 3.10))
    ext.add_box((0.0, 0.65, -9.85), (1.62, 0.12, ramp_len), "bake_deck_grate", rot_deg=(ramp_ang, 0, 0), bevel=0.02)
    for side in (-0.78, 0.78):
        ext.add_box((side, 1.08, -9.85), (0.07, 0.85, ramp_len), "bake_hazard_solid", rot_deg=(ramp_ang, 0, 0))

    # =========================================================================
    # 6. WALKABLE 2-DECK INTERIOR ENCLOSED CLEANLY INSIDE SCULPTED HULL
    # =========================================================================
    # Lower Deck walkable floor (Y = 1.10..1.40, X = ±2.05 midship, narrowed to ±1.55 at stern)
    intr.add_box_bounds(-2.05, 2.05, 1.10, 1.40, -5.80, 7.60, "bake_deck_grate")
    intr.add_box_bounds(-1.55, 1.55, 1.10, 1.40, -8.30, -5.80, "bake_deck_grate")
    # Inner armored hull liner walls for Lower Deck (enclosing floor cleanly inside outer octagonal skin)
    intr.add_box_bounds(-2.15, -2.05, 1.40, 4.00, -5.80, 7.60, "bake_interior_wall")
    intr.add_box_bounds(2.05, 2.15, 1.40, 4.00, -5.80, 7.60, "bake_interior_wall")
    intr.add_box_bounds(-2.05, 2.05, 1.40, 4.00, 7.60, 7.72, "bake_interior_wall")

    # Upper Deck floor slab (Y = 4.00..4.30) with Stairwell cutout X=[-2.05, -0.65], Z=[0.20, 5.00]
    intr.add_box_bounds(-2.25, 2.25, 4.00, 4.30, -5.20, 0.20, "bake_deck_grate")   # Hydroponics
    intr.add_box_bounds(-0.65, 2.15, 4.00, 4.30, 0.20, 5.00, "bake_deck_grate")    # Quarters walkway + bunks
    intr.add_box_bounds(-2.15, -2.05, 4.00, 4.30, 0.20, 5.00, "bake_deck_grate")   # Narrow rim beside stair
    intr.add_box_bounds(-1.55, 1.55, 4.00, 4.30, 5.00, 9.00, "bake_deck_grate")    # Narrower Stepped Bridge floor!
    # Join transition shoulder strip around Z=5.0..5.25 where stairwell ends
    intr.add_box_bounds(-2.15, -1.55, 4.00, 4.30, 5.00, 5.20, "bake_deck_grate")
    intr.add_box_bounds(1.55, 2.15, 4.00, 4.30, 5.00, 5.20, "bake_deck_grate")

    # Upper Deck interior side liners (strictly inside octagonal bevels)
    intr.add_box_bounds(-2.32, -2.25, 4.30, 5.85, -5.20, 5.15, "bake_interior_wall")
    intr.add_box_bounds(2.25, 2.32, 4.30, 5.85, -5.20, 5.15, "bake_interior_wall")

    # -- Stairwell (1.40m wide, 32.23 deg, Y=1.40 -> 4.30 over Z=0.40 -> 5.00) --
    for i in range(15):
        t0, t1 = i / 15.0, (i + 1) / 15.0
        sz0, sz1 = 0.40 + t0 * 4.60, 0.40 + t1 * 4.60
        sy_top = 1.40 + t1 * 2.90
        intr.add_box_bounds(-2.00, -0.70, sy_top - 0.16, sy_top, sz0, sz1 + 0.02, "bake_deck_grate", bevel=0.01)
    stair_len = math.hypot(4.60, 2.90)
    stair_ang = math.degrees(math.atan2(2.90, 4.60))
    for sx in (-2.02, -0.68):
        intr.add_box((sx, 2.82, 2.70), (0.06, 0.24, stair_len), "bake_hazard_solid", rot_deg=(stair_ang, 0, 0))
        intr.add_box((sx, 3.68, 2.70), (0.04, 0.05, stair_len), "bake_copper", rot_deg=(stair_ang, 0, 0))
    # Upper deck stairwell safety guardrail along X = -0.63 (leaving fore entry open)
    intr.add_cylinder((-0.63, 5.28, 0.18), (-0.63, 5.28, 4.15), 0.04, 0.04, 8, "bake_hazard_solid")
    for pz in (0.18, 1.50, 2.82, 4.15):
        intr.add_cylinder((-0.63, 4.30, pz), (-0.63, 5.32, pz), 0.04, 0.04, 8, "bake_hazard_solid")
    intr.add_cylinder((-2.05, 5.28, 0.18), (-0.63, 5.28, 0.18), 0.04, 0.04, 8, "bake_hazard_solid")

    # -- Zone A: Forward Stepped Bridge (Z = +5.20..+9.00, X = ±1.55, facing +Z) --
    # Captain seat at ANCHOR_PilotSeat (0.0, 4.30, 7.35)
    intr.add_cylinder((0.0, 4.30, 7.35), (0.0, 4.72, 7.35), 0.14, 0.11, 10, "bake_gunmetal")
    intr.add_box((0.0, 4.78, 7.35), (0.60, 0.16, 0.56), "bake_leather", bevel=0.03)
    intr.add_box((0.0, 5.28, 7.10), (0.56, 0.88, 0.16), "bake_leather", rot_deg=(-8, 0, 0), bevel=0.03)
    for ax in (-0.33, 0.33):
        intr.add_box((ax, 5.02, 7.35), (0.09, 0.08, 0.44), "bake_leather", bevel=0.015)
    # Cockpit console at ANCHOR_CockpitConsole (0.0, 4.30, 7.95)
    intr.add_box((0.0, 4.70, 8.25), (2.25, 0.80, 0.72), "bake_interior_wall", bevel=0.03)
    intr.add_box((0.0, 5.08, 8.08), (2.15, 0.16, 0.55), "bake_console_emit", rot_deg=(-18, 0, 0), bevel=0.02)
    for gx in (-0.40, -0.20, 0.0, 0.20, 0.40):
        intr.add_cylinder((gx, 5.22, 8.30), (gx, 5.25, 8.22), 0.055, 0.055, 14, "bake_gunmetal")
        trim.add_cylinder((gx, 5.24, 8.23), (gx, 5.25, 8.21), 0.038, 0.038, 12, "trim_cyan")
    for sw_i in range(10):
        sx_t = -0.95 + sw_i * 0.06
        intr.add_box((sx_t, 5.12, 8.08), (0.02, 0.05, 0.02), "bake_hazard_solid")
        intr.add_box((-sx_t, 5.12, 8.08), (0.02, 0.05, 0.02), "bake_hazard_solid")
    # Ergonomic VR controls (0.45-0.65m reach from seated pilot shoulder)
    intr.add_cylinder((0.0, 5.02, 7.90), (0.0, 5.18, 7.86), 0.04, 0.03, 8, "bake_gunmetal")
    intr.add_box((0.0, 5.20, 7.86), (0.28, 0.06, 0.08), "bake_leather", bevel=0.01)
    intr.add_box((-0.38, 5.05, 7.80), (0.14, 0.12, 0.22), "bake_gunmetal")
    intr.add_cylinder((-0.38, 5.08, 7.80), (-0.38, 5.22, 7.84), 0.022, 0.022, 8, "bake_hazard_solid")
    intr.add_box((0.38, 5.05, 7.80), (0.14, 0.12, 0.22), "bake_gunmetal")
    intr.add_cylinder((0.38, 5.08, 7.80), (0.38, 5.24, 7.82), 0.022, 0.022, 8, "bake_oxidized_teal")
    trim.add_cylinder((0.22, 5.16, 7.94), (0.22, 5.21, 7.94), 0.045, 0.045, 10, "trim_cyan")

    # -- Zone B: Living Quarters & Galley (Z = -0.50..+5.20, Starboard X = +1.05..+2.15) --
    intr.add_box_bounds(1.25, 2.15, 4.30, 6.20, 2.00, 4.95, "bake_interior_wall", bevel=0.02)
    for bz_c in (2.75, 4.25):
        for by_b in (4.50, 5.38):
            intr.add_box((1.68, by_b + 0.08, bz_c), (0.82, 0.14, 1.32), "bake_quilt", bevel=0.025)
            intr.add_box((1.68, by_b + 0.18, bz_c - 0.46), (0.58, 0.10, 0.26), "bake_leather", bevel=0.015)
            trim.add_box((1.26, by_b + 0.58, bz_c), (0.04, 0.04, 1.15), "trim_amber")
    # Compact crew lounge + holo table (X = +1.05..+2.12, Z = -0.25..+1.85)
    intr.add_box((1.84, 4.62, 0.85), (0.54, 0.48, 1.75), "bake_leather", bevel=0.04)
    intr.add_box((2.04, 5.10, 0.85), (0.18, 0.50, 1.75), "bake_leather", bevel=0.03)
    intr.add_box((1.25, 4.58, 0.85), (0.48, 0.36, 0.78), "bake_gunmetal", bevel=0.02)
    trim.add_cylinder((1.25, 4.76, 0.85), (1.25, 4.82, 0.85), 0.12, 0.12, 12, "trim_cyan")

    # -- Zone C: Hydroponics Growing Bay (Z = -5.20..-0.50, clear X = ±2.25) --
    # Fore bulkhead at Z=-0.50 (doorway 1.7m wide) & Aft sealed bulkhead at Z=-5.20 separating turbine!
    intr.add_box_bounds(-2.25, -0.85, 4.30, 6.25, -0.58, -0.42, "bake_interior_wall")
    intr.add_box_bounds(0.85, 2.25, 4.30, 6.25, -0.58, -0.42, "bake_interior_wall")
    intr.add_box_bounds(-0.85, 0.85, 5.95, 6.25, -0.58, -0.42, "bake_interior_wall")
    intr.add_box_bounds(-2.25, 2.25, 4.30, 6.10, -5.28, -5.12, "bake_interior_wall")   # Aft turbine firewall
    for pbed in spec["decks"]["upper_deck"]["zones"]["hydroponics_bay"]["planter_beds"]:
        bx0, by0, bz0 = pbed["box_min"]
        bx1, by1, bz1 = pbed["box_max"]
        cx, _, cz = pbed["center"]
        intr.add_box_bounds(bx0, bx1, by0, by1, bz0, bz1, "bake_planter_corrug", bevel=0.02)
        intr.add_box_bounds(bx0 + 0.05, bx1 - 0.05, by1 - 0.08, by1 + 0.01, bz0 + 0.05, bz1 - 0.05, "bake_soil")
        for ox, oz, h in ((-0.14, -0.22, 0.42), (0.14, 0.22, 0.36), (0.0, 0.0, 0.50)):
            intr.add_cylinder((cx + ox, by1, cz + oz), (cx + ox * 0.6, by1 + h, cz + oz * 0.6), 0.04, 0.12, 8, "bake_foliage")
        intr.add_box((cx, 5.85, cz), (0.48, 0.09, 0.78), "bake_oxidized_teal", bevel=0.015)
        trim.add_box((cx, 5.80, cz), (0.40, 0.04, 0.68), "trim_warm_white")

    # -- Zone D (Lower Deck): 6 Cargo Socket Pads + Radial Plasma Reactor Core --
    for idx_cs, cs in enumerate(spec["decks"]["lower_deck"]["zones"]["cargo_hold"]["cargo_sockets"]):
        cx, cy, cz = cs["pos"]
        fx, fz = cs["footprint_m"]
        intr.add_box((cx, cy + 0.05, cz), (fx, 0.10, fz), "bake_hazard_solid", bevel=0.01)
        intr.add_box((cx, cy + 0.11, cz), (fx * 0.86, 0.04, fz * 0.86), "bake_gunmetal")
        if idx_cs % 2 == 0:
            intr.add_box((cx, cy + 0.45, cz), (0.64, 0.62, 0.76), "bake_steel_blue_grey", bevel=0.025)
            intr.add_box((cx, cy + 0.45, cz), (0.68, 0.12, 0.80), "bake_hazard_solid", bevel=0.01)
        else:
            intr.add_cylinder((cx, cy + 0.13, cz - 0.20), (cx, cy + 0.84, cz - 0.20), 0.22, 0.22, 14, "bake_rust_ochre")
            intr.add_cylinder((cx, cy + 0.13, cz + 0.24), (cx, cy + 0.72, cz + 0.24), 0.20, 0.20, 14, "bake_oxidized_teal")

    rcx, rcy, rcz = spec["decks"]["lower_deck"]["zones"]["reactor_and_airlock"]["reactor_core_center"]
    intr.add_box((rcx, rcy, rcz - 0.35), (1.25, 1.35, 0.55), "bake_gunmetal", bevel=0.04)
    intr.add_cylinder((rcx, rcy, rcz - 0.10), (rcx, rcy, rcz + 0.08), 0.50, 0.50, 20, "bake_oxidized_teal")
    trim.add_box((rcx, rcy, rcz - 0.05), (0.62, 0.72, 0.10), "trim_cyan")
    for idx in range(8):
        ang = math.radians(idx * 45.0 + 22.5)
        px = rcx + math.cos(ang) * 1.35
        py = rcy + math.sin(ang) * 0.95
        intr.add_cylinder((rcx, rcy, rcz - 0.25), (px, py, rcz - 0.25), 0.12, 0.16, 12, "bake_steel_dark")
        trim.add_cylinder((rcx + math.cos(ang) * 0.32, rcy + math.sin(ang) * 0.26, rcz - 0.08),
                          (rcx + math.cos(ang) * 1.00, rcy + math.sin(ang) * 0.72, rcz - 0.08), 0.035, 0.035, 8, "trim_cyan")
    trim.add_cylinder((-0.14, 1.43, -7.10), (-0.14, 1.43, -4.40), 0.04, 0.04, 6, "trim_cyan")
    trim.add_cylinder((0.14, 1.43, -7.10), (0.14, 1.43, -4.40), 0.04, 0.04, 6, "trim_cyan")

    # =========================================================================
    # 7. FRONT-LEFT SHOULDER HYDRAULIC SALVAGE ARM (1784573179889.png exact placement!)
    #    RIG_GrabbingArm_Base -> Shoulder -> Elbow -> Wrist -> Claw_L / Claw_R
    # =========================================================================
    arm_cfg = spec["articulation"]["grabbing_arm"]
    p_base, p_shld, p_elbw, p_wrst, p_cl_l, p_cl_r = (
        arm_cfg["RIG_GrabbingArm_Base"],
        arm_cfg["Shoulder"],
        arm_cfg["Elbow"],
        arm_cfg["Wrist"],
        arm_cfg["Claw_L"],
        arm_cfg["Claw_R"],
    )

    rig_base = MeshCollector("RIG_GrabbingArm_Base", bake_mats, col_main)
    rig_base.add_box(p_base, (0.64, 0.56, 0.64), "bake_gunmetal", bevel=0.03)
    rig_base.add_cylinder((p_base[0], p_base[1] - 0.22, p_base[2]), (p_base[0], p_base[1] + 0.22, p_base[2]), 0.32, 0.28, 14, "bake_steel_dark")
    obj_arm_base = rig_base.build_object(parent=root, location_u=p_base)

    rig_shld = MeshCollector("Shoulder", bake_mats, col_main)
    rig_shld.add_cylinder((p_shld[0] - 0.24, p_shld[1], p_shld[2]), (p_shld[0] + 0.24, p_shld[1], p_shld[2]), 0.22, 0.22, 12, "bake_hazard_solid")
    rig_shld.add_cylinder(p_shld, p_elbw, 0.16, 0.14, 12, "bake_steel_blue_grey")
    rig_shld.add_cylinder((p_shld[0] + 0.16, p_shld[1] + 0.18, p_shld[2]), (p_elbw[0] + 0.16, p_elbw[1] + 0.16, p_elbw[2]), 0.065, 0.055, 8, "bake_copper")
    obj_shld = rig_shld.build_object(parent=obj_arm_base, location_u=p_shld)

    rig_elbw = MeshCollector("Elbow", bake_mats, col_main)
    rig_elbw.add_cylinder((p_elbw[0] - 0.22, p_elbw[1], p_elbw[2]), (p_elbw[0] + 0.22, p_elbw[1], p_elbw[2]), 0.20, 0.20, 12, "bake_gunmetal")
    rig_elbw.add_cylinder(p_elbw, p_wrst, 0.14, 0.12, 12, "bake_steel_dark")
    rig_elbw.add_cylinder((p_elbw[0] - 0.16, p_elbw[1] + 0.08, p_elbw[2] + 0.14), (p_wrst[0] - 0.16, p_wrst[1] + 0.10, p_wrst[2] + 0.14), 0.055, 0.055, 8, "bake_hazard_solid")
    obj_elbw = rig_elbw.build_object(parent=obj_shld, location_u=p_elbw)

    rig_wrst = MeshCollector("Wrist", bake_mats, col_main)
    rig_wrst.add_cylinder((p_wrst[0], p_wrst[1] + 0.12, p_wrst[2]), (p_wrst[0], p_wrst[1] - 0.28, p_wrst[2] + 0.08), 0.18, 0.22, 14, "bake_oxidized_teal")
    rig_wrst.add_box((p_wrst[0], p_wrst[1] - 0.28, p_wrst[2] + 0.12), (0.48, 0.16, 0.18), "bake_gunmetal", bevel=0.02)
    obj_wrst = rig_wrst.build_object(parent=obj_elbw, location_u=p_wrst)

    rig_cl_l = MeshCollector("Claw_L", bake_mats, col_main)
    rig_cl_l.add_box((p_cl_l[0] - 0.10, p_cl_l[1] - 0.18, p_cl_l[2]), (0.11, 0.42, 0.15), "bake_gunmetal", rot_deg=(0, 0, -24), bevel=0.025)
    rig_cl_l.add_box((p_cl_l[0] - 0.06, p_cl_l[1] - 0.48, p_cl_l[2] + 0.04), (0.09, 0.34, 0.12), "bake_hazard_solid", rot_deg=(0, 0, 26), bevel=0.02)
    rig_cl_l.add_cylinder((p_cl_l[0] - 0.16, p_cl_l[1] - 0.32, p_cl_l[2] - 0.08), (p_cl_l[0] - 0.16, p_cl_l[1] - 0.32, p_cl_l[2] + 0.08), 0.07, 0.07, 10, "bake_steel_dark")
    obj_cl_l = rig_cl_l.build_object(parent=obj_wrst, location_u=p_cl_l)

    rig_cl_r = MeshCollector("Claw_R", bake_mats, col_main)
    rig_cl_r.add_box((p_cl_r[0] + 0.10, p_cl_r[1] - 0.18, p_cl_r[2]), (0.11, 0.42, 0.15), "bake_gunmetal", rot_deg=(0, 0, 24), bevel=0.025)
    rig_cl_r.add_box((p_cl_r[0] + 0.06, p_cl_r[1] - 0.48, p_cl_r[2] + 0.04), (0.09, 0.34, 0.12), "bake_hazard_solid", rot_deg=(0, 0, -26), bevel=0.02)
    rig_cl_r.add_cylinder((p_cl_r[0] + 0.16, p_cl_r[1] - 0.32, p_cl_r[2] - 0.08), (p_cl_r[0] + 0.16, p_cl_r[1] - 0.32, p_cl_r[2] + 0.08), 0.07, 0.07, 10, "bake_steel_dark")
    obj_cl_r = rig_cl_r.build_object(parent=obj_wrst, location_u=p_cl_r)

    bpy.context.view_layer.update()
    for arm_obj, piv in ((obj_arm_base, p_base), (obj_shld, p_shld), (obj_elbw, p_elbw), (obj_wrst, p_wrst), (obj_cl_l, p_cl_l), (obj_cl_r, p_cl_r)):
        piv_vec = U(*piv)
        for v in arm_obj.data.vertices:
            v.co -= piv_vec
        arm_obj.data.update()

    obj_ext = ext.build_object(parent=root)
    obj_intr = intr.build_object(parent=root)
    obj_trim = trim.build_object(parent=root)

    exterior_objs = [obj_ext, obj_arm_base, obj_shld, obj_elbw, obj_wrst, obj_cl_l, obj_cl_r]
    interior_objs = [obj_intr]

    # =========================================================================
    # 8. COLLIDERS (COL_*) — 0.30m watertight floor slabs enclosed inside hull
    # =========================================================================
    col_objs: List[bpy.types.Object] = []
    # LowerDeck 0.30m slab (Y=1.10..1.40) tapered at stern so zero poke-through
    c_l1 = build_box_mesh_collider("COL_Floor_LowerDeck_Main", -2.05, 2.05, 1.10, 1.40, -5.80, 7.60, root, col_main)
    c_l2 = build_box_mesh_collider("COL_Floor_LowerDeck_Stern", -1.55, 1.55, 1.10, 1.40, -8.30, -5.80, root, col_main)
    bpy.ops.object.select_all(action="DESELECT")
    c_l1.select_set(True); c_l2.select_set(True)
    bpy.context.view_layer.objects.active = c_l1
    bpy.ops.object.join()
    c_l1.name = "COL_Floor_LowerDeck"
    col_objs.append(c_l1)

    # UpperDeck 0.30m slab (Y=4.00..4.30) with exact stairwell cutout & narrowed bridge slab
    c_u1 = build_box_mesh_collider("COL_U_Hydro", -2.25, 2.25, 4.00, 4.30, -5.20, 0.20, root, col_main)
    c_u2 = build_box_mesh_collider("COL_U_Quarters", -0.65, 2.15, 4.00, 4.30, 0.20, 5.00, root, col_main)
    c_u3 = build_box_mesh_collider("COL_U_Bridge", -1.55, 1.55, 4.00, 4.30, 5.00, 9.00, root, col_main)
    c_u4 = build_box_mesh_collider("COL_U_LedgeL", -2.15, -1.55, 4.00, 4.30, 5.00, 5.20, root, col_main)
    c_u5 = build_box_mesh_collider("COL_U_LedgeR", 1.55, 2.15, 4.00, 4.30, 5.00, 5.20, root, col_main)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in (c_u1, c_u2, c_u3, c_u4, c_u5):
        ob.select_set(True)
    bpy.context.view_layer.objects.active = c_u1
    bpy.ops.object.join()
    c_u1.name = "COL_Floor_UpperDeck"
    col_objs.append(c_u1)

    col_objs.append(build_ramp_collider("COL_StairRamp", -1.35, 1.40, 1.40, 0.40, 4.30, 5.00, 0.22, root, col_main))
    col_objs.append(build_ramp_collider("COL_BoardingRamp", 0.0, 1.60, 0.00, -11.40, 1.40, -8.30, 0.16, root, col_main))

    # Hull perimeter & bulkhead wall colliders strictly enclosed inside exterior armor
    col_objs.append(build_box_mesh_collider("COL_HullWalls_LowerPort", -2.25, -2.05, 1.40, 4.00, -5.80, 7.60, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_LowerStbd", 2.05, 2.25, 1.40, 4.00, -5.80, 7.60, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_UpperPort", -2.42, -2.25, 4.30, 5.85, -5.20, 5.15, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_UpperStbd", 2.25, 2.42, 4.30, 5.85, -5.20, 5.15, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_CabPort", -1.75, -1.55, 4.30, 6.80, 5.20, 9.00, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_CabStbd", 1.55, 1.75, 4.30, 6.80, 5.20, 9.00, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_CabFront", -1.55, 1.55, 4.30, 6.80, 8.90, 9.15, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_BowLower", -2.05, 2.05, 1.40, 4.00, 7.60, 7.80, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_Stern_L", -2.25, -0.90, 1.40, 4.00, -8.50, -8.25, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_Stern_R", 0.90, 2.25, 1.40, 4.00, -8.50, -8.25, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_HydroAft", -2.25, 2.25, 4.30, 6.10, -5.28, -5.12, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_HydroFore_L", -2.25, -0.85, 4.30, 6.10, -0.58, -0.42, root, col_main))
    col_objs.append(build_box_mesh_collider("COL_HullWalls_HydroFore_R", 0.85, 2.25, 4.30, 6.10, -0.58, -0.42, root, col_main))

    # =========================================================================
    # 9. ANCHOR_* AND SOCKET_* EMPTY MARKERS
    # =========================================================================
    anchor_objs: List[bpy.types.Object] = []

    def add_empty(name: str, pos: Tuple[float, float, float], size: float = 0.25) -> None:
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = size
        e.parent = root
        e.location = U(*pos)
        col_main.objects.link(e)
        anchor_objs.append(e)

    for k, pos in spec["decks"]["upper_deck"]["zones"]["forward_bridge"]["anchors"].items():
        add_empty(k, tuple(pos), 0.20)
    add_empty("ANCHOR_BoardingHatch", tuple(spec["decks"]["lower_deck"]["zones"]["reactor_and_airlock"]["ANCHOR_BoardingHatch"]), 0.35)
    for pbed in spec["decks"]["upper_deck"]["zones"]["hydroponics_bay"]["planter_beds"]:
        add_empty(pbed["name"], tuple(pbed["center"]), 0.25)
    for cs in spec["decks"]["lower_deck"]["zones"]["cargo_hold"]["cargo_sockets"]:
        add_empty(cs["name"], tuple(cs["pos"]), 0.28)

    return root, exterior_objs, interior_objs, obj_trim, col_objs, anchor_objs, glass_mats


# ---------------------------------------------------------------------------
# Stage 3: UV Pack + Cycles OPTIX GPU PBR Bake
# ---------------------------------------------------------------------------
def setup_cycles_gpu(scene: bpy.types.Scene) -> str:
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            devs = prefs.get_devices_for_type(kind)
            if devs:
                for d in devs:
                    d.use = (d.type == kind)
                scene.cycles.device = "GPU"
                print(f"[Foundry] Cycles device enabled: {kind}")
                return kind
        except Exception:
            pass
    scene.cycles.device = "CPU"
    return "CPU"


def unwrap_atlas_group(objs: List[bpy.types.Object], group_label: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.08, island_margin=0.004)
    bpy.ops.uv.pack_islands(margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"[Foundry] Smart UV packed {len(objs)} object(s) for {group_label}")


def bake_atlas_maps(objs: List[bpy.types.Object], other_vis_objs: List[bpy.types.Object], prefix: str, size: int, scene: bpy.types.Scene) -> Dict[str, Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hidden_prev = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in objs:
            hidden_prev.append((o, o.hide_render))
            o.hide_render = (o.name.startswith("COL_") or o in other_vis_objs)

    def make_target_img(suffix: str, colorspace: str) -> bpy.types.Image:
        img = bpy.data.images.new(f"{prefix}_{suffix}", size, size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        return img

    def set_active_bake_image(img: bpy.types.Image):
        created = []
        seen = set()
        for o in objs:
            for mat in o.data.materials:
                if mat and mat.name not in seen and mat.use_nodes:
                    seen.add(mat.name)
                    nt = mat.node_tree
                    node = nt.nodes.new("ShaderNodeTexImage")
                    node.image = img
                    nt.nodes.active = node
                    created.append((mat, node))
        return created

    def run_bake(bake_type: str, img: bpy.types.Image, samples: int = 16) -> None:
        scene.cycles.samples = samples
        scene.render.bake.margin = 8
        scene.render.bake.use_clear = True
        scene.render.bake.use_selected_to_active = False
        if bake_type == "DIFFUSE":
            scene.render.bake.use_pass_direct = False
            scene.render.bake.use_pass_indirect = False
            scene.render.bake.use_pass_color = True
        elif bake_type == "NORMAL":
            scene.render.bake.normal_space = "TANGENT"
            scene.render.bake.normal_r = "POS_X"
            scene.render.bake.normal_g = "POS_Y"
            scene.render.bake.normal_b = "POS_Z"
        created = set_active_bake_image(img)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.bake(type=bake_type)
        for mat, node in created:
            mat.node_tree.nodes.remove(node)

    saved_metals = []
    seen_m = set()
    for o in objs:
        for mat in o.data.materials:
            if mat and mat.name not in seen_m and mat.use_nodes:
                seen_m.add(mat.name)
                bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                saved_metals.append((bsdf, float(bsdf.inputs["Metallic"].default_value)))
                bsdf.inputs["Metallic"].default_value = 0.0
    img_base = make_target_img("BaseColor", "sRGB")
    run_bake("DIFFUSE", img_base, samples=8)
    for bsdf, mv in saved_metals:
        bsdf.inputs["Metallic"].default_value = mv
    base_path = OUT_DIR / f"{prefix}_BaseColor.png"
    img_base.filepath_raw = str(base_path); img_base.file_format = "PNG"; img_base.save()

    img_norm = make_target_img("Normal", "Non-Color")
    run_bake("NORMAL", img_norm, samples=16)
    norm_path = OUT_DIR / f"{prefix}_Normal.png"
    img_norm.filepath_raw = str(norm_path); img_norm.file_format = "PNG"; img_norm.save()

    img_ao = make_target_img("Occlusion", "Non-Color")
    run_bake("AO", img_ao, samples=24)
    ao_path = OUT_DIR / f"{prefix}_Occlusion.png"
    img_ao.filepath_raw = str(ao_path); img_ao.file_format = "PNG"; img_ao.save()

    img_rough = make_target_img("RoughTmp", "Non-Color")
    run_bake("ROUGHNESS", img_rough, samples=8)

    img_emit = make_target_img("Emission", "sRGB")
    run_bake("EMIT", img_emit, samples=8)
    emit_path = OUT_DIR / f"{prefix}_Emission.png"
    img_emit.filepath_raw = str(emit_path); img_emit.file_format = "PNG"; img_emit.save()

    saved_emit = []
    seen = set()
    for o in objs:
        for mat in o.data.materials:
            if mat and mat.name not in seen and mat.use_nodes:
                seen.add(mat.name)
                bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                m_val = float(bsdf.inputs["Metallic"].default_value)
                old_ec = tuple(bsdf.inputs["Emission Color"].default_value)
                old_es = float(bsdf.inputs["Emission Strength"].default_value)
                saved_emit.append((bsdf, m_val, old_ec, old_es))
                bsdf.inputs["Emission Color"].default_value = (m_val, m_val, m_val, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 1.0
    img_met = make_target_img("MetTmp", "Non-Color")
    run_bake("EMIT", img_met, samples=4)
    for bsdf, m_val, old_ec, old_es in saved_emit:
        bsdf.inputs["Emission Color"].default_value = old_ec
        bsdf.inputs["Emission Strength"].default_value = old_es

    met_px = np.empty(size * size * 4, dtype=np.float32); img_met.pixels.foreach_get(met_px)
    rgh_px = np.empty(size * size * 4, dtype=np.float32); img_rough.pixels.foreach_get(rgh_px)
    ms_px = np.empty(size * size * 4, dtype=np.float32)
    ms_px[0::4] = met_px[0::4]
    ms_px[1::4] = met_px[0::4]
    ms_px[2::4] = met_px[0::4]
    ms_px[3::4] = np.clip(1.0 - rgh_px[0::4], 0.0, 1.0)

    img_ms = bpy.data.images.new(f"{prefix}_MetallicSmoothness", size, size, alpha=True, float_buffer=False)
    img_ms.colorspace_settings.name = "Non-Color"
    img_ms.pixels.foreach_set(ms_px)
    ms_path = OUT_DIR / f"{prefix}_MetallicSmoothness.png"
    img_ms.filepath_raw = str(ms_path); img_ms.file_format = "PNG"; img_ms.save()

    for tmp_im in (img_rough, img_met):
        bpy.data.images.remove(tmp_im)
    for o, prev in hidden_prev:
        o.hide_render = prev

    return {"BaseColor": base_path, "Normal": norm_path, "MetallicSmoothness": ms_path, "Occlusion": ao_path, "Emission": emit_path}


def apply_final_shared_materials(
    exterior_objs: List[bpy.types.Object],
    interior_objs: List[bpy.types.Object],
    trim_obj: bpy.types.Object,
    ext_maps: Dict[str, Path],
    int_maps: Dict[str, Path],
) -> List[bpy.types.Material]:
    def make_baked_pbr_mat(mat_name: str, maps: Dict[str, Path]) -> bpy.types.Material:
        mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        def load_tex(key: str, cs: str):
            im = bpy.data.images.load(str(maps[key]), check_existing=True)
            im.colorspace_settings.name = cs
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = im
            return n

        tex_base = load_tex("BaseColor", "sRGB")
        tex_norm = load_tex("Normal", "Non-Color")
        tex_ms = load_tex("MetallicSmoothness", "Non-Color")
        tex_ao = load_tex("Occlusion", "Non-Color")
        tex_emit = load_tex("Emission", "sRGB")

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs[0].default_value = 0.45
        nt.links.new(tex_base.outputs["Color"], mix_ao.inputs[6])
        nt.links.new(tex_ao.outputs["Color"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

        nt.links.new(tex_ms.outputs["Color"], bsdf.inputs["Metallic"])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(tex_ms.outputs["Alpha"], inv.inputs[1])
        nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex_norm.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(tex_emit.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
        return mat

    mat_ext = make_baked_pbr_mat("MAT_SLV01_Exterior", ext_maps)
    mat_int = make_baked_pbr_mat("MAT_SLV01_Interior", int_maps)

    mat_glass = bpy.data.materials.new("MAT_SLV01_GlassEmissive")
    mat_glass.use_nodes = True
    nt = mat_glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mesh_t = trim_obj.data
    col_attr = mesh_t.color_attributes.new(name="TrimColor", type="BYTE_COLOR", domain="CORNER")
    slot_colors = {
        "trim_glass": (0.14, 0.28, 0.34, 0.45),
        "trim_amber": (1.00, 0.72, 0.22, 1.00),
        "trim_cyan": (0.18, 0.92, 1.00, 1.00),
        "trim_warm_white": (1.00, 0.90, 0.70, 1.00),
    }
    slot_lookup = [m.name if m else "trim_glass" for m in mesh_t.materials]
    for poly in mesh_t.polygons:
        c = slot_colors.get(slot_lookup[poly.material_index], (0.2, 0.5, 0.6, 1.0))
        for li in poly.loop_indices:
            col_attr.data[li].color = c

    attr_node = nt.nodes.new("ShaderNodeAttribute")
    attr_node.attribute_name = "TrimColor"
    nt.links.new(attr_node.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(attr_node.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Roughness"].default_value = 0.12
    nt.links.new(attr_node.outputs["Alpha"], bsdf.inputs["Alpha"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.75
    nt.links.new(attr_node.outputs["Alpha"], gt.inputs[0])
    mul_e = nt.nodes.new("ShaderNodeMath")
    mul_e.operation = "MULTIPLY"
    mul_e.inputs[1].default_value = 5.0
    nt.links.new(gt.outputs["Value"], mul_e.inputs[0])
    nt.links.new(mul_e.outputs["Value"], bsdf.inputs["Emission Strength"])

    trim_obj.data.materials.clear()
    trim_obj.data.materials.append(mat_glass)
    for o in exterior_objs:
        o.data.materials.clear()
        o.data.materials.append(mat_ext)
    for o in interior_objs:
        o.data.materials.clear()
        o.data.materials.append(mat_int)

    return [mat_ext, mat_int, mat_glass]


def export_fbx(root: bpy.types.Object) -> int:
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.objects:
        if o.type in ("MESH", "EMPTY"):
            o.select_set(True)
    bpy.context.view_layer.objects.active = root

    bpy.ops.export_scene.fbx(
        filepath=str(FBX_PATH),
        use_selection=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        object_types={"EMPTY", "MESH"},
        path_mode="AUTO",
    )

    total_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("COL_"))
    col_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("COL_"))
    print(f"[Foundry] Exported {FBX_PATH} -> visual_tris={total_tris}, collider_tris={col_tris}, combined={total_tris + col_tris}")
    assert 18000 <= total_tris <= 32000, f"Triangle count {total_tris} outside [18000, 32000]"
    return total_tris


# ---------------------------------------------------------------------------
# Stage 5: 6-View Verification Sheet
# ---------------------------------------------------------------------------
def build_human_silhouette(pos_u: Tuple[float, float, float], collection: bpy.types.Collection) -> bpy.types.Object:
    m = bpy.data.materials.new("ScaleHumanMat")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.95, 0.25, 0.25, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.95, 0.25, 0.25, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.85

    bm = bmesh.new()
    for loc, sz in (
        ((-0.11, 0.44, 0.0), (0.14, 0.88, 0.16)),
        ((0.11, 0.44, 0.0), (0.14, 0.88, 0.16)),
        ((0.0, 1.18, 0.0), (0.44, 0.60, 0.22)),
        ((-0.29, 1.15, 0.0), (0.11, 0.56, 0.12)),
        ((0.29, 1.15, 0.0), (0.11, 0.56, 0.12)),
        ((0.0, 1.65, 0.0), (0.22, 0.30, 0.24)),
    ):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=U_size(*sz), verts=tmp.verts)
        bmesh.ops.transform(tmp, matrix=Matrix.Translation(U(*loc)), verts=tmp.verts)
        vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            bm.faces.new([vmap[v] for v in f.verts])
        tmp.free()

    mesh = bpy.data.meshes.new("HumanScale1_8m_Mesh")
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("HumanScale_1_8m", mesh)
    obj.data.materials.append(m)
    obj.location = U(*pos_u)
    collection.objects.link(obj)
    return obj


def render_6view_sheet(exterior_objs, interior_objs, trim_obj, col_objs, anchor_objs) -> None:
    TMP_RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 576
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.075, 0.095, 0.125, 1.0)
        bg.inputs["Strength"].default_value = 1.15

    def add_sun(name: str, rot: Tuple[float, float, float], energy: float):
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")

    add_sun("KeySun", (50, 20, -38), 3.6)
    add_sun("FillSun", (42, -18, 138), 1.9)

    for lz in (-7.2, -2.8, 2.2, 7.2):
        for ly in (3.0, 5.8):
            pt = bpy.data.lights.new(f"IntPt_{lz}_{ly}", type="POINT")
            pt.energy = 160.0
            po = bpy.data.objects.new(f"IntPt_{lz}_{ly}", pt)
            po.location = U(0.0, ly, lz)
            scene.collection.objects.link(po)

    cam_data = bpy.data.cameras.new("SheetCam")
    cam_obj = bpy.data.objects.new("SheetCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    human_bow_l = build_human_silhouette((-4.5, 0.0, 6.2), scene.collection)
    human_side_r = build_human_silhouette((4.2, 0.0, 0.8), scene.collection)
    human_stern = build_human_silhouette((-2.2, 0.0, -12.0), scene.collection)

    bpy.ops.mesh.primitive_plane_add(size=46.0, location=(0, -1.0, -0.015))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("GroundMat")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.12, 0.14, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    ground.data.materials.append(gm)

    for c in col_objs:
        c.hide_render = True

    def snap(filename: str, pos_u: Tuple[float, float, float], tgt_u: Tuple[float, float, float], lens: float = 34.0, ortho_scale: Optional[float] = None) -> Path:
        p = TMP_RENDERS_DIR / filename
        cam_data.type = "ORTHO" if ortho_scale else "PERSP"
        if ortho_scale:
            cam_data.ortho_scale = ortho_scale
        else:
            cam_data.lens = lens
        cp = U(*pos_u)
        tp = U(*tgt_u)
        cam_obj.location = cp
        cam_obj.rotation_euler = (tp - cp).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        return p

    # View 1: Bow-Port 3/4 (+Z cab, 2x2 lights, shoulder claw, cyan core, splayed legs, 1.8m scale)
    p1 = snap("view1_front.png", (-11.2, 4.6, 17.2), (0.0, 3.2, 1.5), lens=31.0)
    # View 2: Side (+X ortho elevation showing elevated belly, 4 legs, narrower cab, huge turbine, 1.8m scale)
    p2 = snap("view2_side.png", (25.0, 3.6, -0.8), (0.0, 3.6, -0.8), ortho_scale=26.5)
    # View 3: Rear (-Z massive 3.6m turbine + 5 bells, ramp under stern, legs, 1.8m scale)
    p3 = snap("view3_rear.png", (10.5, 5.2, -19.5), (0.0, 3.3, -3.5), lens=31.0)

    def create_cutaway_copy(objs_to_slice: List[bpy.types.Object], max_y_up: float) -> List[bpy.types.Object]:
        copies = []
        for ob in objs_to_slice:
            cp = ob.copy()
            cp.data = ob.data.copy()
            cp.hide_render = False
            scene.collection.objects.link(cp)
            bm = bmesh.new()
            bm.from_mesh(cp.data)
            bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
            to_del = [f for f in bm.faces if f.calc_center_median().z > max_y_up]
            if to_del:
                bmesh.ops.delete(bm, geom=to_del, context="FACES")
            bm.to_mesh(cp.data); bm.free()
            cp.matrix_world = Matrix.Identity(4)
            copies.append(cp)
        return copies

    for o in exterior_objs + interior_objs + [trim_obj]:
        o.hide_render = True
    cut_upper = create_cutaway_copy(exterior_objs + interior_objs + [trim_obj], 5.95)
    p4 = snap("view4_upper_cutaway.png", (0.01, 25.0, -0.6), (0.0, 4.5, -0.6), ortho_scale=27.5)
    for o in cut_upper:
        bpy.data.objects.remove(o, do_unlink=True)

    cut_lower = create_cutaway_copy(exterior_objs + interior_objs + [trim_obj], 3.85)
    p5 = snap("view5_lower_cutaway.png", (-10.5, 17.5, 4.0), (0.0, 2.2, -0.8), lens=30.0)
    for o in cut_lower:
        bpy.data.objects.remove(o, do_unlink=True)

    for o in exterior_objs + interior_objs + [trim_obj]:
        o.hide_render = False

    mat_col_floor = bpy.data.materials.new("ColFloorVis")
    mat_col_floor.use_nodes = True
    bf = mat_col_floor.node_tree.nodes["Principled BSDF"]
    bf.inputs["Base Color"].default_value = (0.1, 0.95, 0.35, 1.0)
    bf.inputs["Emission Color"].default_value = (0.1, 0.95, 0.35, 1.0)
    bf.inputs["Emission Strength"].default_value = 1.6
    bf.inputs["Alpha"].default_value = 0.55

    mat_col_ramp = bpy.data.materials.new("ColRampVis")
    mat_col_ramp.use_nodes = True
    br = mat_col_ramp.node_tree.nodes["Principled BSDF"]
    br.inputs["Base Color"].default_value = (0.1, 0.85, 1.0, 1.0)
    br.inputs["Emission Color"].default_value = (0.1, 0.85, 1.0, 1.0)
    br.inputs["Emission Strength"].default_value = 2.0

    mat_wire = bpy.data.materials.new("WireVis")
    mat_wire.use_nodes = True
    nt_w = mat_wire.node_tree; nt_w.nodes.clear()
    out_w = nt_w.nodes.new("ShaderNodeOutputMaterial")
    mix_w = nt_w.nodes.new("ShaderNodeMixShader")
    trans_w = nt_w.nodes.new("ShaderNodeBsdfTransparent")
    em_w = nt_w.nodes.new("ShaderNodeEmission")
    em_w.inputs["Color"].default_value = (0.78, 0.48, 0.16, 1.0)
    em_w.inputs["Strength"].default_value = 1.15
    wf_node = nt_w.nodes.new("ShaderNodeWireframe")
    wf_node.use_pixel_size = True
    wf_node.inputs["Size"].default_value = 0.65
    nt_w.links.new(wf_node.outputs["Fac"], mix_w.inputs["Fac"])
    nt_w.links.new(trans_w.outputs["BSDF"], mix_w.inputs[1])
    nt_w.links.new(em_w.outputs["Emission"], mix_w.inputs[2])
    nt_w.links.new(mix_w.outputs["Shader"], out_w.inputs["Surface"])

    for o in exterior_objs + interior_objs + [trim_obj]:
        o.data.materials.clear()
        o.data.materials.append(mat_wire)

    for c in col_objs:
        if "HullWalls" in c.name:
            c.hide_render = True
        else:
            c.hide_render = False
            c.data.materials.clear()
            c.data.materials.append(mat_col_ramp if "Ramp" in c.name else mat_col_floor)

    mat_mk = bpy.data.materials.new("AnchorMkMat")
    mat_mk.use_nodes = True
    mat_mk.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1.0, 0.15, 0.85, 1.0)
    mat_mk.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.25, 0.90, 1.0)
    mat_mk.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5.0
    for anc in anchor_objs:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=anc.matrix_world.translation)
        bpy.context.active_object.data.materials.append(mat_mk)

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    p6 = snap("view6_colliders_wire.png", (-13.5, 11.2, 14.5), (0.0, 3.0, -0.5), lens=31.0)
    print("[Foundry] All 6 preview panels rendered.")


def main() -> None:
    spec = load_spec()
    assert_spec_invariants(spec)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bake_mats = build_procedural_bake_materials()
    root, ext_objs, int_objs, trim_obj, col_objs, anchor_objs, _ = build_vessel(spec, bake_mats)

    scene = bpy.context.scene
    setup_cycles_gpu(scene)

    atlas_res = int(spec["budget_and_materials"]["atlas_resolution"])
    unwrap_atlas_group(ext_objs, "SLV01_Exterior")
    ext_maps = bake_atlas_maps(ext_objs, int_objs + [trim_obj], "SLV01_Exterior", atlas_res, scene)

    unwrap_atlas_group(int_objs, "SLV01_Interior")
    int_maps = bake_atlas_maps(int_objs, ext_objs + [trim_obj], "SLV01_Interior", atlas_res, scene)

    final_mats = apply_final_shared_materials(ext_objs, int_objs, trim_obj, ext_maps, int_maps)
    print(f"[Foundry] Applied {len(final_mats)} final shared materials: {[m.name for m in final_mats]}")

    tris = export_fbx(root)
    print(f"[Foundry] Stage 4 COMPLETE -> {FBX_PATH} ({tris} visual tris)")

    render_6view_sheet(ext_objs, int_objs, trim_obj, col_objs, anchor_objs)


if __name__ == "__main__":
    main()
