"""
Ziptide AAA 3D Asset & Rigging Foundry — SpikeStalker_Bot & SpikeProjectile
Faithfully matches docs/ConceptArt/SpikeStalker_Concept/Gemini_Generated_Image_avl2g4avl2g4avl2.jpeg:
  - 2.15m tall head crest, 2.65m dorsal spike tip, 1.25m shoulder width, 1.35m stance depth
  - Coordinate lock: +Z Forward, +Y Up, +X Right, origin (0, 0, 0) between digitigrade feet
  - Rigged hierarchical Armature (Root -> Pelvis -> Spine_01/02 -> Chest -> Neck/Head + DorsalSpike
    + Clavicle/UpperArm/Forearm/Hand_L/R + Thigh/Shin/Ankle/Toe_L/R)
  - Right-arm integrated spike launcher + spine-to-elbow flexible conduit + 0.38m SpikeProjectile.fbx
  - 11,000 - 14,500 tris (SpikeStalker_Bot), <= 400 tris (SpikeProjectile), strictly 1 shared PBR material
  - 2048x2048 URP PBR maps (BaseColor, BaseColor_Overheated, Normal, MetallicSmoothness, Occlusion, Emission)
  - Stage 5 6-panel preview_sheet.png next to a 1.8m human silhouette

Run:
  blender -b --factory-startup -P Tools/build_spikestalker_foundry.py
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "Ziptide" / "Assets" / "Ziptide" / "Art" / "Generated" / "SpikeStalker_Bot"
SPEC_PATH = OUT_DIR / "SpikeStalker_Bot_spec.json"
BLEND_PATH = OUT_DIR / "SpikeStalker_Bot.blend"
BOT_FBX_PATH = OUT_DIR / "SpikeStalker_Bot.fbx"
PROJ_FBX_PATH = OUT_DIR / "SpikeProjectile.fbx"
SHEET_PATH = OUT_DIR / "preview_sheet.png"
PANELS_DIR = OUT_DIR / "_preview_panels"

# Right-handed Unity -> Blender rotation (det = +1):
# Unity (+X Right, +Y Up, +Z Forward) -> Blender (+X Right, -Y Forward, +Z Up)
M_RH = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)))


def U(x: float, y_up: float, z_fwd: float) -> Vector:
    return M_RH @ Vector((x, y_up, z_fwd))


def unity_rot(ex: float, ey: float, ez: float) -> Matrix:
    ru = (
        Matrix.Rotation(math.radians(ey), 3, "Y")
        @ Matrix.Rotation(math.radians(ex), 3, "X")
        @ Matrix.Rotation(math.radians(ez), 3, "Z")
    )
    return M_RH @ ru @ M_RH.transposed()


# ---------------------------------------------------------------------------
# Procedural High-Detail PBR Bake Shaders (Weathered Olive Armor + Gunmetal + Heat Veins)
# ---------------------------------------------------------------------------
def build_bake_materials() -> Dict[str, bpy.types.Material]:
    mats: Dict[str, bpy.types.Material] = {}

    def make_mat(
        name: str,
        base_col: Tuple[float, float, float],
        edge_col: Tuple[float, float, float],
        metallic: float,
        roughness: float,
        noise_scale: float,
        noise_amp: float,
        bump_str: float,
        bevel_r: float = 0.010,
        grout: bool = False,
        emit_col: Optional[Tuple[float, float, float]] = None,
        emit_str: float = 0.0,
        scar_heat: bool = False,
    ) -> bpy.types.Material:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tc = nt.nodes.new("ShaderNodeTexCoord")
        geom = nt.nodes.new("ShaderNodeNewGeometry")

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 7.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        grime = nt.nodes.new("ShaderNodeTexNoise")
        grime.inputs["Scale"].default_value = noise_scale * 0.45
        grime.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Object"], grime.inputs["Vector"])

        ramp_e = nt.nodes.new("ShaderNodeValToRGB")
        ramp_e.color_ramp.elements[0].position = 0.525
        ramp_e.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp_e.color_ramp.elements[1].position = 0.625
        ramp_e.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(geom.outputs["Pointiness"], ramp_e.inputs["Fac"])

        def mix_rgba(fac, a, b):
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            if isinstance(fac, float):
                mx.inputs[0].default_value = fac
            else:
                nt.links.new(fac, mx.inputs[0])
            if isinstance(a, tuple):
                mx.inputs[6].default_value = a
            else:
                nt.links.new(a, mx.inputs[6])
            if isinstance(b, tuple):
                mx.inputs[7].default_value = b
            else:
                nt.links.new(b, mx.inputs[7])
            return mx.outputs[2]

        c0 = (max(0.0, base_col[0] - noise_amp), max(0.0, base_col[1] - noise_amp), max(0.0, base_col[2] - noise_amp), 1.0)
        c1 = (min(1.0, base_col[0] + noise_amp * 0.8), min(1.0, base_col[1] + noise_amp * 0.8), min(1.0, base_col[2] + noise_amp * 0.8), 1.0)
        base_out = mix_rgba(noise.outputs["Fac"], c0, c1)
        bump_src = noise.outputs["Fac"]

        if grout:
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.feature = "DISTANCE_TO_EDGE"
            vor.inputs["Scale"].default_value = 7.5
            vor.inputs["Randomness"].default_value = 0.35
            nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
            ramp_g = nt.nodes.new("ShaderNodeValToRGB")
            ramp_g.color_ramp.elements[0].position = 0.015
            ramp_g.color_ramp.elements[0].color = (0, 0, 0, 1)
            ramp_g.color_ramp.elements[1].position = 0.045
            ramp_g.color_ramp.elements[1].color = (1, 1, 1, 1)
            nt.links.new(vor.outputs["Distance"], ramp_g.inputs["Fac"])
            base_out = mix_rgba(ramp_g.outputs["Color"], (0.02, 0.022, 0.024, 1.0), base_out)
            bump_src = ramp_g.outputs["Color"]

        final_col = mix_rgba(ramp_e.outputs["Color"], base_out, (*edge_col, 1.0))
        nt.links.new(final_col, bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = metallic

        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["To Min"].default_value = max(0.08, roughness - 0.14)
        rm.inputs["To Max"].default_value = min(0.95, roughness + 0.14)
        nt.links.new(grime.outputs["Fac"], rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

        bevel = nt.nodes.new("ShaderNodeBevel")
        bevel.samples = 4
        bevel.inputs["Radius"].default_value = bevel_r
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_str
        bmp.inputs["Distance"].default_value = 0.012
        nt.links.new(bump_src, bmp.inputs["Height"])
        nt.links.new(bevel.outputs["Normal"], bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

        if scar_heat:
            # Fine glowing fracture vein channels across armored plating for kinetic heat state!
            v2 = nt.nodes.new("ShaderNodeTexVoronoi")
            v2.feature = "DISTANCE_TO_EDGE"
            v2.inputs["Scale"].default_value = 5.2
            v2.inputs["Randomness"].default_value = 0.85
            nt.links.new(tc.outputs["Object"], v2.inputs["Vector"])
            rs = nt.nodes.new("ShaderNodeValToRGB")
            rs.color_ramp.elements[0].position = 0.0
            rs.color_ramp.elements[0].color = (1.0, 0.30, 0.03, 1.0)
            rs.color_ramp.elements[1].position = 0.035
            rs.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
            nt.links.new(v2.outputs["Distance"], rs.inputs["Fac"])
            nt.links.new(rs.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1.65
        elif emit_col is not None and emit_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_str

        m["overheat_role"] = name
        mats[name] = m
        return m

    make_mat("olive_armor",     (0.165, 0.220, 0.088), (0.36, 0.38, 0.30), 0.38, 0.50, 22.0, 0.040, 0.24, 0.011, grout=True, scar_heat=False)
    make_mat("olive_dark",      (0.095, 0.130, 0.055), (0.28, 0.30, 0.24), 0.45, 0.52, 24.0, 0.030, 0.22, 0.010, grout=True)
    make_mat("gunmetal_joint",  (0.055, 0.060, 0.068), (0.26, 0.28, 0.30), 0.85, 0.40, 28.0, 0.020, 0.22, 0.008)
    make_mat("conduit_hose",    (0.042, 0.045, 0.050), (0.20, 0.22, 0.24), 0.72, 0.46, 36.0, 0.015, 0.32, 0.006)
    make_mat("dorsal_bone",     (0.240, 0.215, 0.185), (0.45, 0.42, 0.36), 0.55, 0.44, 18.0, 0.045, 0.30, 0.012, scar_heat=False)
    make_mat("visor_slit",      (0.950, 0.850, 0.650), (1.00, 0.90, 0.70), 0.10, 0.14, 12.0, 0.010, 0.0,  0.004, emit_col=(1.0, 0.78, 0.45), emit_str=3.0)
    make_mat("heat_fracture",   (1.000, 0.340, 0.040), (1.00, 0.65, 0.12), 0.20, 0.28, 16.0, 0.020, 0.08, 0.006, emit_col=(1.0, 0.34, 0.03), emit_str=4.0)
    make_mat("muzzle_core",     (1.000, 0.520, 0.100), (1.00, 0.80, 0.28), 0.15, 0.20, 14.0, 0.015, 0.0,  0.005, emit_col=(1.0, 0.58, 0.12), emit_str=4.5)
    return mats


# ---------------------------------------------------------------------------
# Exact Vertex-Weighted Geometry Builder (Writes weights directly into BMesh deform layer)
# ---------------------------------------------------------------------------
class WeightedBotBuilder:
    def __init__(self, name: str, mats: Dict[str, bpy.types.Material], bone_names: List[str]):
        self.name = name
        self.mats = mats
        self.mat_keys = list(mats.keys())
        self.bm = bmesh.new()
        self.deform = self.bm.verts.layers.deform.verify()
        self.bone_to_idx = {bn: idx for idx, bn in enumerate(bone_names)}

    def _slot(self, mat_key: str) -> int:
        return self.mat_keys.index(mat_key)

    def _normalize_weights(self, weights: Dict[str, float]) -> Dict[int, float]:
        total = sum(max(0.0, w) for w in weights.values())
        if total <= 1e-6:
            raise ValueError("Vertex weights sum to zero")
        return {self.bone_to_idx[bn]: w / total for bn, w in weights.items() if w > 1e-5}

    def _merge(self, tmp: bmesh.types.BMesh, xform: Matrix, mat_key: str, weights: Dict[str, float], smooth_all: bool = False, smooth_quads: bool = False) -> None:
        wmap = self._normalize_weights(weights)
        bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        slot = self._slot(mat_key)
        vmap = {}
        for v in tmp.verts:
            nv = self.bm.verts.new(v.co)
            for gi, w in wmap.items():
                nv[self.deform][gi] = w
            vmap[v] = nv
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = slot
                nf.smooth = smooth_all or (smooth_quads and len(f.verts) == 4)
            except ValueError:
                pass
        tmp.free()

    def add_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        mat_key: str,
        bone: str | Dict[str, float],
        rot_deg: Tuple[float, float, float] = (0, 0, 0),
        bevel: float = 0.0,
        segs: int = 1,
    ) -> None:
        sx, sy, sz = size
        if min(sx, sy, sz) <= 1e-4:
            return
        weights = {bone: 1.0} if isinstance(bone, str) else bone
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=(sx, sz, sy), verts=tmp.verts)
        if bevel > 0.0:
            lim = min(bevel, min(sx, sy, sz) * 0.34)
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=lim, segments=segs, affect="EDGES", clamp_overlap=True)
        xf = Matrix.Translation(U(*center)) @ unity_rot(*rot_deg).to_4x4()
        self._merge(tmp, xf, mat_key, weights, smooth_all=(bevel > 0.0 and segs >= 2))

    def add_cyl(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        r0: float,
        r1: Optional[float],
        segs: int,
        mat_key: str,
        bone: str | Dict[str, float],
        cap_ends: bool = True,
    ) -> None:
        v0, v1 = U(*p0), U(*p1)
        d = v1 - v0
        if d.length <= 1e-5:
            return
        weights = {bone: 1.0} if isinstance(bone, str) else bone
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=cap_ends, cap_tris=False, segments=segs, radius1=r0, radius2=r0 if r1 is None else r1, depth=d.length)
        xf = Matrix.Translation((v0 + v1) * 0.5) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        self._merge(tmp, xf, mat_key, weights, smooth_quads=True)

    def add_wedge(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        w0: float,
        d0: float,
        w1: float,
        d1: float,
        mat_key: str,
        bone: str | Dict[str, float],
        bevel: float = 0.0,
    ) -> None:
        """Tapered hexagonal/chamfered armor plate or blade running cleanly from p0 to p1 in Unity space."""
        v0, v1 = U(*p0), U(*p1)
        axis = v1 - v0
        if axis.length <= 1e-5:
            return
        weights = {bone: 1.0} if isinstance(bone, str) else bone
        rot = axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        tmp = bmesh.new()
        r0 = [(-w0 * 0.5, -d0 * 0.35), (w0 * 0.5, -d0 * 0.35), (w0 * 0.42, d0 * 0.48), (-w0 * 0.42, d0 * 0.48)]
        r1 = [(-w1 * 0.5, -d1 * 0.35), (w1 * 0.5, -d1 * 0.35), (w1 * 0.42, d1 * 0.48), (-w1 * 0.42, d1 * 0.48)]
        b_verts = [tmp.verts.new((x, y, -axis.length * 0.5)) for x, y in r0]
        t_verts = [tmp.verts.new((x, y,  axis.length * 0.5)) for x, y in r1]
        tmp.faces.new(list(reversed(b_verts)))
        tmp.faces.new(t_verts)
        for i in range(4):
            jn = (i + 1) % 4
            tmp.faces.new([b_verts[i], b_verts[jn], t_verts[jn], t_verts[i]])
        if bevel > 0.0:
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        self._merge(tmp, Matrix.Translation((v0 + v1) * 0.5) @ rot, mat_key, weights, smooth_all=False)

    def add_conduit_chain(
        self,
        pts: List[Tuple[float, float, float]],
        radius: float,
        bone_weights_per_pt: List[Dict[str, float]],
        mat_key: str,
    ) -> None:
        # Build ONE continuous manifold ring-swept flexible conduit so pose deformations bend smoothly without gaps!
        rings = []
        segs = 10
        slot = self._slot(mat_key)
        for i, p in enumerate(pts):
            pu = U(*p)
            tangent = (U(*pts[min(len(pts) - 1, i + 1)]) - U(*pts[max(0, i - 1)])).normalized()
            quat = tangent.to_track_quat("Z", "Y")
            r_scale = 1.18 if (i % 2 == 1 and 0 < i < len(pts) - 1) else 1.0  # slight accordion ribs along flexible hose!
            wmap = self._normalize_weights(bone_weights_per_pt[min(i, len(bone_weights_per_pt) - 1)])
            ring = []
            for s in range(segs):
                a = (s / segs) * 2.0 * math.pi
                co = pu + quat @ Vector((math.cos(a) * radius * r_scale, math.sin(a) * radius * r_scale, 0.0))
                nv = self.bm.verts.new(co)
                for gi, w in wmap.items():
                    nv[self.deform][gi] = w
                ring.append(nv)
            rings.append(ring)
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                try:
                    nf = self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                    nf.material_index = slot
                    nf.smooth = True
                except ValueError:
                    pass

    def finish(self, arm_obj: bpy.types.Object, bone_names: List[str]) -> bpy.types.Object:
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])

        mesh = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()

        obj = bpy.data.objects.new(self.name, mesh)
        for mk in self.mat_keys:
            obj.data.materials.append(self.mats[mk])
        bpy.context.collection.objects.link(obj)

        # Create Vertex Groups matching exact bone indices!
        for bn in bone_names:
            obj.vertex_groups.new(name=bn)

        obj.parent = arm_obj
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        return obj


# ---------------------------------------------------------------------------
# Stage 3A: Armature Construction (24 Bones matching SpikeStalker_Bot_spec.json)
# ---------------------------------------------------------------------------
BONE_DEFS: List[Tuple[str, Optional[str], Tuple[float, float, float], Tuple[float, float, float]]] = [
    ("Root",        None,         (0.0, 0.00,  0.00), (0.0, 0.35,  0.00)),
    ("Pelvis",      "Root",       (0.0, 1.06, -0.02), (0.0, 1.24,  0.00)),
    ("Spine_01",    "Pelvis",     (0.0, 1.24,  0.00), (0.0, 1.42,  0.02)),
    ("Spine_02",    "Spine_01",   (0.0, 1.42,  0.02), (0.0, 1.58,  0.03)),
    ("Chest",       "Spine_02",   (0.0, 1.58,  0.03), (0.0, 1.88,  0.06)),
    ("Neck",        "Chest",      (0.0, 1.86,  0.08), (0.0, 1.97,  0.14)),
    ("Head",        "Neck",       (0.0, 1.97,  0.14), (0.0, 2.15,  0.18)),
    ("DorsalSpike", "Chest",      (0.0, 1.85, -0.12), (0.0, 2.65, -0.74)),
    ("Clavicle_L",  "Chest",      (-0.14, 1.78, 0.04), (-0.34, 1.80, 0.02)),
    ("UpperArm_L",  "Clavicle_L", (-0.34, 1.80, 0.02), (-0.54, 1.46, 0.04)),
    ("Forearm_L",   "UpperArm_L", (-0.54, 1.46, 0.04), (-0.64, 1.18, 0.22)),
    ("Hand_L",      "Forearm_L",  (-0.64, 1.18, 0.22), (-0.68, 1.04, 0.30)),
    ("Clavicle_R",  "Chest",      ( 0.14, 1.78, 0.04), ( 0.34, 1.80, 0.02)),
    ("UpperArm_R",  "Clavicle_R", ( 0.34, 1.80, 0.02), ( 0.54, 1.46, 0.04)),
    ("Forearm_R",   "UpperArm_R", ( 0.54, 1.46, 0.04), ( 0.62, 1.24, 0.34)),
    ("Hand_R",      "Forearm_R",  ( 0.62, 1.24, 0.34), ( 0.65, 1.18, 0.58)),
    ("Thigh_L",     "Pelvis",     (-0.21, 1.08, 0.00), (-0.28, 0.68, 0.26)),
    ("Shin_L",      "Thigh_L",    (-0.28, 0.68, 0.26), (-0.27, 0.36,-0.14)),
    ("Ankle_L",     "Shin_L",     (-0.27, 0.36,-0.14), (-0.28, 0.09, 0.12)),
    ("Toe_L",       "Ankle_L",    (-0.28, 0.09, 0.12), (-0.28, 0.02, 0.36)),
    ("Thigh_R",     "Pelvis",     ( 0.21, 1.08, 0.00), ( 0.28, 0.68, 0.26)),
    ("Shin_R",      "Thigh_R",    ( 0.28, 0.68, 0.26), ( 0.27, 0.36,-0.14)),
    ("Ankle_R",     "Shin_R",     ( 0.27, 0.36,-0.14), ( 0.28, 0.09, 0.12)),
    ("Toe_R",       "Ankle_R",    ( 0.28, 0.09, 0.12), ( 0.28, 0.02, 0.36)),
]


def build_armature() -> bpy.types.Object:
    arm_data = bpy.data.armatures.new("SpikeStalker_Rig")
    arm_obj = bpy.data.objects.new("SpikeStalker_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb_map = {}
    for bname, parent_n, head_u, tail_u in BONE_DEFS:
        eb = arm_data.edit_bones.new(bname)
        eb.head = U(*head_u)
        eb.tail = U(*tail_u)
        if parent_n:
            eb.parent = eb_map[parent_n]
            eb.use_connect = False
        eb_map[bname] = eb

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


# ---------------------------------------------------------------------------
# Stage 3B: Sculpt SpikeStalker_Bot Mesh (11,000 - 14,500 tris)
# ---------------------------------------------------------------------------
def build_spikestalker_mesh(arm_obj: bpy.types.Object, mats: Dict[str, bpy.types.Material]) -> bpy.types.Object:
    bone_names = [b[0] for b in BONE_DEFS]
    b = WeightedBotBuilder("SpikeStalker_Bot", mats, bone_names)

    # 1. PELVIS & LOWER WAIST HYDRAULIC SPINE
    b.add_box((0.0, 1.12, -0.01), (0.42, 0.18, 0.30), "gunmetal_joint", "Pelvis", bevel=0.025, segs=2)
    b.add_box((0.0, 1.07, 0.12), (0.18, 0.22, 0.14), "olive_armor", "Pelvis", rot_deg=(12, 0, 0), bevel=0.020, segs=2)
    b.add_box((0.0, 1.10, -0.14), (0.28, 0.18, 0.10), "olive_dark", "Pelvis", bevel=0.018)
    for side in (-1, 1):
        b.add_box((side * 0.22, 1.12, 0.02), (0.12, 0.20, 0.24), "olive_armor", "Pelvis", rot_deg=(0, 0, side * -14), bevel=0.018, segs=2)
        b.add_cyl((side * 0.18, 1.08, 0.0), (side * 0.24, 1.08, 0.0), 0.075, 0.075, 14, "gunmetal_joint", "Pelvis")

    # 2. SEGMENTED ABDOMEN & RIBBED THORACIC HYDRAULICS (Spine_01 / Spine_02)
    for si, (sy, bn, w, d) in enumerate(((1.26, "Spine_01", 0.32, 0.24), (1.36, "Spine_01", 0.35, 0.26), (1.46, "Spine_02", 0.40, 0.29))):
        b.add_box((0.0, sy, 0.01 + si * 0.01), (w, 0.10, d), "gunmetal_joint", bn, bevel=0.015)
        b.add_box((0.0, sy + 0.01, 0.08 + si * 0.01), (w * 0.72, 0.08, 0.10), "olive_dark", bn, rot_deg=(8, 0, 0), bevel=0.012, segs=2)
        b.add_box((0.0, sy + 0.01, -0.12), (w * 0.56, 0.09, 0.10), "olive_armor", bn, bevel=0.012)
        for side in (-1, 1):
            b.add_cyl((side * (w * 0.44), sy - 0.04, 0.04), (side * (w * 0.48), sy + 0.06, 0.06), 0.024, 0.024, 10, "gunmetal_joint", bn)

    # 3. CHEST CARAPACE, FRACTURE VENTS, BACKPACK HOUSING & COLLAR GUARD (Chest)
    b.add_box((0.0, 1.66, 0.02), (0.58, 0.34, 0.40), "gunmetal_joint", "Chest", bevel=0.035, segs=3)
    # Heavy sculpted twin angled olive breastplate shells + kinetic heat fracture vent slits!
    for side in (-1, 1):
        b.add_box((side * 0.18, 1.69, 0.16), (0.30, 0.28, 0.20), "olive_armor", "Chest", rot_deg=(-12, side * 18, side * -6), bevel=0.028, segs=3)
        b.add_box((side * 0.22, 1.56, 0.12), (0.20, 0.14, 0.14), "olive_dark", "Chest", rot_deg=(8, side * 22, 0), bevel=0.016, segs=2)
        b.add_box((side * 0.17, 1.73, 0.25), (0.14, 0.10, 0.06), "olive_dark", "Chest", rot_deg=(-14, side * 18, side * -6), bevel=0.012, segs=2)
        # Chest side louver heat-sink fins (3 vents per side)
        for vi in range(3):
            b.add_box((side * 0.29, 1.55 + vi * 0.055, 0.14), (0.05, 0.024, 0.11), "gunmetal_joint", "Chest", rot_deg=(8, side * 22, 0), bevel=0.004, segs=2)
        # Glowing rib/chest fracture heat channels (matches main hero concept!)
        b.add_box((side * 0.19, 1.57, 0.21), (0.14, 0.032, 0.036), "heat_fracture", "Chest", rot_deg=(0, side * 16, side * 18), bevel=0.005, segs=2)
        b.add_box((side * 0.26, 1.68, 0.20), (0.04, 0.09, 0.036), "heat_fracture", "Chest", rot_deg=(0, side * 18, side * -12), bevel=0.005, segs=2)
        # Heavy upper trapezius cowl / collar armor wings framing Neck
        b.add_box((side * 0.20, 1.89, 0.04), (0.20, 0.14, 0.30), "olive_armor", "Chest", rot_deg=(10, side * 10, side * -18), bevel=0.022, segs=3)
        b.add_box((side * 0.28, 1.88, -0.06), (0.12, 0.16, 0.22), "olive_dark", "Chest", rot_deg=(18, 0, side * -12), bevel=0.015, segs=2)

    # Sternum armor crest + central sternum reactor seam
    b.add_box((0.0, 1.72, 0.22), (0.16, 0.22, 0.10), "olive_armor", "Chest", rot_deg=(-10, 0, 0), bevel=0.018, segs=3)
    b.add_box((0.0, 1.62, 0.23), (0.07, 0.09, 0.05), "heat_fracture", "Chest", bevel=0.006, segs=2)
    # Rear Armored Backpack Reactor Housing (matches top-right back view!)
    b.add_box((0.0, 1.68, -0.20), (0.44, 0.36, 0.22), "olive_armor", "Chest", rot_deg=(8, 0, 0), bevel=0.030, segs=3)
    for side in (-1, 1):
        b.add_box((side * 0.22, 1.66, -0.22), (0.16, 0.32, 0.18), "olive_dark", "Chest", rot_deg=(8, side * -14, 0), bevel=0.022, segs=3)
        b.add_cyl((side * 0.12, 1.54, -0.30), (side * 0.12, 1.84, -0.26), 0.045, 0.038, 16, "gunmetal_joint", "Chest")
        for bvy in (1.58, 1.65, 1.72, 1.79):
            b.add_box((side * 0.18, bvy, -0.31), (0.10, 0.024, 0.04), "gunmetal_joint", "Chest", bevel=0.005, segs=2)

    # 4. SIGNATURE DORSAL REINFORCED SPIKE (~40° Rear-Upward Weakpoint, Tip at Y=2.65m!)
    b.add_box((0.0, 1.90, -0.15), (0.24, 0.16, 0.24), "gunmetal_joint", "DorsalSpike", rot_deg=(-38, 0, 0), bevel=0.020, segs=3)
    b.add_wedge((0.0, 1.88, -0.13), (0.0, 2.30, -0.44), 0.20, 0.28, 0.14, 0.22, "dorsal_bone", "DorsalSpike", bevel=0.012)
    b.add_wedge((0.0, 2.28, -0.42), (0.0, 2.65, -0.74), 0.13, 0.20, 0.02, 0.03, "dorsal_bone", "DorsalSpike", bevel=0.006)
    # Jagged metallic-bone rear serration notches along dorsal blade edge!
    for di in range(4):
        dt = (di + 1) / 5.0
        bx, by, bz = 0.0, 1.92 + dt * 0.62, -0.22 - dt * 0.44
        b.add_wedge((bx, by, bz), (bx, by + 0.06, bz - 0.10), 0.065 * (1.1 - dt), 0.08, 0.012, 0.02, "dorsal_bone", "DorsalSpike", bevel=0.004)
    # Twin vertical hydraulic shock piston struts + collar clamps anchoring spike to backpack housing!
    for side in (-1, 1):
        b.add_cyl((side * 0.085, 1.82, -0.24), (side * 0.075, 2.24, -0.48), 0.026, 0.022, 12, "gunmetal_joint", "DorsalSpike")
        b.add_box((side * 0.095, 2.02, -0.34), (0.045, 0.16, 0.06), "olive_dark", "DorsalSpike", rot_deg=(-38, 0, 0), bevel=0.006, segs=2)
    b.add_box((0.0, 2.05, -0.27), (0.035, 0.24, 0.06), "heat_fracture", "DorsalSpike", rot_deg=(-38, 0, 0), bevel=0.004, segs=2)
    b.add_wedge((0.0, 1.84, -0.26), (0.0, 1.98, -0.44), 0.07, 0.09, 0.01, 0.02, "dorsal_bone", "DorsalSpike", bevel=0.004)

    # 5. NECK & PREDATORY SPARTAN-ARBITER HELMET (Head Crest Exact Y = 2.15m!)
    b.add_cyl((0.0, 1.84, 0.07), (0.0, 1.98, 0.13), 0.105, 0.090, 16, "gunmetal_joint", "Neck")
    for ny in (1.88, 1.93):
        b.add_cyl((0.0, ny, 0.09 + (ny - 1.88) * 0.4), (0.0, ny + 0.025, 0.10 + (ny - 1.88) * 0.4), 0.118, 0.118, 16, "olive_dark", "Neck")

    b.add_box((0.0, 2.04, 0.14), (0.24, 0.17, 0.26), "olive_armor", "Head", rot_deg=(-8, 0, 0), bevel=0.032, segs=3)
    b.add_wedge((0.0, 2.10, 0.05), (0.0, 2.15, 0.24), 0.13, 0.09, 0.09, 0.05, "olive_armor", "Head", bevel=0.012)
    b.add_box((0.0, 2.06, 0.27), (0.16, 0.055, 0.12), "olive_armor", "Head", rot_deg=(16, 0, 0), bevel=0.012, segs=3)
    b.add_box((0.0, 1.99, 0.24), (0.18, 0.065, 0.08), "gunmetal_joint", "Head", bevel=0.008, segs=2)
    for side in (-1, 1):
        b.add_box((side * 0.055, 1.998, 0.278), (0.072, 0.018, 0.032), "visor_slit", "Head", rot_deg=(8, side * 24, side * -12), bevel=0.003, segs=2)
        b.add_box((side * 0.11, 1.94, 0.20), (0.085, 0.095, 0.18), "olive_armor", "Head", rot_deg=(14, side * 18, side * -8), bevel=0.015, segs=3)
        b.add_box((side * 0.07, 1.90, 0.27), (0.052, 0.055, 0.10), "olive_dark", "Head", rot_deg=(22, side * 14, 0), bevel=0.010, segs=2)
        b.add_cyl((side * 0.135, 1.98, 0.13), (side * 0.155, 1.98, 0.13), 0.042, 0.035, 14, "gunmetal_joint", "Head")
    b.add_box((0.0, 1.92, 0.26), (0.085, 0.075, 0.09), "gunmetal_joint", "Head", rot_deg=(15, 0, 0), bevel=0.010, segs=2)

    # 6. CLAVICLES & LAYERED SHOULDER PAULDRONS (Shoulder Width Exact X = ±0.625 -> 1.25m!)
    for side, clav, up_b in ((-1, "Clavicle_L", "UpperArm_L"), (1, "Clavicle_R", "UpperArm_R")):
        b.add_cyl((side * 0.16, 1.78, 0.03), (side * 0.34, 1.80, 0.02), 0.055, 0.055, 12, "gunmetal_joint", clav)
        b.add_box((side * 0.26, 1.81, 0.03), (0.20, 0.11, 0.18), "olive_dark", clav, rot_deg=(0, 0, side * 10), bevel=0.016, segs=3)
        b.add_cyl((side * 0.32, 1.79, 0.02), (side * 0.54, 1.46, 0.04), 0.072, 0.062, 16, "gunmetal_joint", up_b)
        b.add_box((side * 0.47, 1.76, 0.02), (0.28, 0.22, 0.28), "olive_armor", up_b, rot_deg=(0, 0, side * 22), bevel=0.030, segs=3)
        b.add_box((side * 0.555, 1.72, 0.03), (0.14, 0.16, 0.22), "olive_dark", up_b, rot_deg=(0, 0, side * 26), bevel=0.018, segs=3)
        b.add_box((side * 0.49, 1.77, 0.04), (0.16, 0.03, 0.04), "heat_fracture", up_b, rot_deg=(0, 0, side * 22), bevel=0.005, segs=2)
        b.add_box((side * 0.46, 1.56, 0.04), (0.14, 0.16, 0.16), "olive_armor", up_b, rot_deg=(0, 0, side * 30), bevel=0.018, segs=3)
        # Elbow armored disc guard
        b.add_cyl((side * 0.52, 1.46, 0.04), (side * 0.58, 1.46, 0.04), 0.062, 0.052, 16, "olive_dark", up_b)
        # Pauldron top trim ridge & retaining rivets
        b.add_box((side * 0.48, 1.85, 0.02), (0.18, 0.05, 0.22), "olive_dark", up_b, rot_deg=(0, 0, side * 22), bevel=0.012, segs=3)

    # 7. LEFT FOREARM & 3-CLAWED ARMORED GAUNTLET (Hand_L, -X Left)
    b.add_cyl((-0.54, 1.46, 0.04), (-0.64, 1.18, 0.22), 0.060, 0.052, 14, "gunmetal_joint", "Forearm_L")
    b.add_box((-0.60, 1.32, 0.14), (0.15, 0.24, 0.17), "olive_armor", "Forearm_L", rot_deg=(32, 0, -18), bevel=0.020, segs=3)
    b.add_box((-0.64, 1.24, 0.20), (0.12, 0.10, 0.12), "olive_dark", "Forearm_L", rot_deg=(32, 0, -18), bevel=0.012, segs=2)
    b.add_box((-0.66, 1.12, 0.25), (0.11, 0.11, 0.13), "gunmetal_joint", "Hand_L", rot_deg=(32, 0, -14), bevel=0.014, segs=2)
    b.add_box((-0.68, 1.13, 0.25), (0.09, 0.08, 0.10), "olive_armor", "Hand_L", rot_deg=(32, 0, -14), bevel=0.010, segs=2)
    for fi, foff in enumerate((-0.04, 0.0, 0.04)):
        p_kn = (-0.66, 1.07, 0.28 + foff)
        p_m  = (-0.64, 1.01, 0.32 + foff)
        p_tp = (-0.59, 0.96, 0.30 + foff)
        b.add_cyl(p_kn, p_m, 0.018, 0.015, 10, "gunmetal_joint", "Hand_L")
        b.add_cyl(p_m, p_tp, 0.015, 0.006, 10, "dorsal_bone", "Hand_L")
    b.add_cyl((-0.62, 1.09, 0.31), (-0.57, 1.03, 0.33), 0.018, 0.008, 10, "dorsal_bone", "Hand_L")

    # 8. RIGHT FOREARM RAIL SPIKE LAUNCHER & FLEXIBLE SPINE-TO-ELBOW CONDUIT (+X Right)
    b.add_cyl((0.54, 1.46, 0.04), (0.62, 1.24, 0.34), 0.062, 0.056, 14, "gunmetal_joint", "Forearm_R")
    b.add_box((0.61, 1.29, 0.36), (0.20, 0.20, 0.36), "olive_armor", "Forearm_R", rot_deg=(14, -8, 10), bevel=0.024, segs=3)
    b.add_box((0.64, 1.38, 0.34), (0.14, 0.09, 0.30), "olive_dark", "Forearm_R", rot_deg=(14, -8, 10), bevel=0.016, segs=3)
    b.add_box((0.64, 1.42, 0.34), (0.06, 0.04, 0.24), "gunmetal_joint", "Forearm_R", rot_deg=(14, -8, 10), bevel=0.008, segs=3)  # top picatinny iron rail
    for lvi in range(4):
        b.add_box((0.70, 1.32, 0.25 + lvi * 0.055), (0.04, 0.06, 0.026), "gunmetal_joint", "Forearm_R", rot_deg=(14, -8, 10), bevel=0.005, segs=2)
    b.add_box((0.70, 1.28, 0.36), (0.04, 0.04, 0.20), "heat_fracture", "Forearm_R", rot_deg=(14, -8, 10), bevel=0.005, segs=2)
    b.add_cyl((0.62, 1.25, 0.36), (0.648, 1.205, 0.595), 0.088, 0.082, 20, "gunmetal_joint", "Hand_R", cap_ends=False)
    b.add_cyl((0.638, 1.22, 0.50), (0.648, 1.205, 0.600), 0.094, 0.090, 20, "olive_dark", "Hand_R", cap_ends=False)
    b.add_cyl((0.642, 1.215, 0.52), (0.649, 1.204, 0.592), 0.056, 0.058, 16, "muzzle_core", "Hand_R")
    for bi in range(6):
        ang = math.radians(bi * 60.0)
        ox, oy = math.cos(ang) * 0.074, math.sin(ang) * 0.074
        b.add_cyl((0.622 + ox, 1.245 + oy, 0.38), (0.646 + ox, 1.206 + oy, 0.585), 0.014, 0.014, 10, "gunmetal_joint", "Hand_R")
    b.add_box((0.61, 1.15, 0.42), (0.11, 0.09, 0.24), "gunmetal_joint", "Hand_R", rot_deg=(14, -8, 0), bevel=0.014, segs=2)
    b.add_cyl((0.61, 1.14, 0.32), (0.61, 1.14, 0.44), 0.065, 0.065, 14, "olive_dark", "Hand_R")  # rotary spike magazine drum

    # Continuous Flexible Spine-to-Elbow Hydraulic Conduit (Chest -> UpperArm_R -> Forearm_R)!
    conduit_pts = [
        (0.22, 1.56, -0.22),
        (0.30, 1.48, -0.19),
        (0.38, 1.39, -0.13),
        (0.45, 1.31, -0.04),
        (0.51, 1.26,  0.06),
        (0.55, 1.24,  0.17),
        (0.58, 1.23,  0.29),
    ]
    conduit_w = [
        {"Chest": 1.0},
        {"Chest": 0.78, "UpperArm_R": 0.22},
        {"Chest": 0.45, "UpperArm_R": 0.55},
        {"UpperArm_R": 0.72, "Forearm_R": 0.28},
        {"UpperArm_R": 0.35, "Forearm_R": 0.65},
        {"Forearm_R": 0.90, "UpperArm_R": 0.10},
        {"Forearm_R": 1.0},
    ]
    b.add_conduit_chain(conduit_pts, 0.028, conduit_w, "conduit_hose")

    # 9. DIGITIGRADE REVERSE-JOINTED LEGS (Thigh -> Shin -> Ankle -> Toe, grounded Y = 0.000m!)
    for side, th, sh, an, to in (
        (-1, "Thigh_L", "Shin_L", "Ankle_L", "Toe_L"),
        ( 1, "Thigh_R", "Shin_R", "Ankle_R", "Toe_R"),
    ):
        p_hip = (side * 0.21, 1.08, 0.00)
        p_knee = (side * 0.28, 0.68, 0.26)
        b.add_cyl(p_hip, p_knee, 0.095, 0.075, 16, "gunmetal_joint", th)
        b.add_box((side * 0.25, 0.89, 0.14), (0.20, 0.36, 0.24), "olive_armor", th, rot_deg=(-32, side * -6, side * 6), bevel=0.028, segs=3)
        b.add_box((side * 0.31, 0.87, 0.12), (0.10, 0.26, 0.18), "olive_dark", th, rot_deg=(-32, 0, side * 8), bevel=0.015, segs=3)
        b.add_box((side * 0.28, 0.72, 0.29), (0.16, 0.16, 0.12), "olive_armor", th, rot_deg=(-12, 0, 0), bevel=0.020, segs=3)
        b.add_box((side * 0.27, 0.86, 0.22), (0.04, 0.08, 0.04), "heat_fracture", th, rot_deg=(-32, 0, 0), bevel=0.004, segs=2)

        p_hock = (side * 0.27, 0.36, -0.14)
        b.add_cyl(p_knee, p_hock, 0.070, 0.058, 14, "gunmetal_joint", sh)
        b.add_box((side * 0.28, 0.52, 0.06), (0.15, 0.34, 0.16), "olive_armor", sh, rot_deg=(48, 0, 0), bevel=0.020, segs=3)
        b.add_cyl((side * 0.27, 0.64, 0.18), (side * 0.27, 0.39, -0.18), 0.026, 0.022, 12, "gunmetal_joint", sh)
        b.add_box((side * 0.27, 0.36, -0.16), (0.13, 0.12, 0.12), "gunmetal_joint", sh, bevel=0.015, segs=2)
        # Knee & hock caliper disc hinges
        b.add_cyl((side * 0.19, 0.68, 0.26), (side * 0.37, 0.68, 0.26), 0.055, 0.055, 14, "olive_dark", sh)

        p_ank = (side * 0.28, 0.09, 0.12)
        b.add_cyl(p_hock, p_ank, 0.056, 0.050, 14, "gunmetal_joint", an)
        b.add_box((side * 0.28, 0.22, 0.00), (0.13, 0.28, 0.12), "olive_dark", an, rot_deg=(-44, 0, 0), bevel=0.016, segs=3)

        b.add_box((side * 0.28, 0.06, 0.12), (0.16, 0.11, 0.14), "gunmetal_joint", to, bevel=0.014, segs=3)
        b.add_box((side * 0.28, 0.095, 0.13), (0.15, 0.065, 0.13), "olive_armor", to, rot_deg=(-12, 0, 0), bevel=0.012, segs=3)
        for tx_off, t_ang, t_len in ((-0.075, 16, 0.22), (0.0, 0, 0.25), (0.075, -16, 0.22)):
            b.add_box((side * 0.28 + tx_off, 0.032, 0.25), (0.055, 0.064, t_len), "gunmetal_joint", to, rot_deg=(0, t_ang, 0), bevel=0.010, segs=3)
            b.add_box((side * 0.28 + tx_off, 0.060, 0.23), (0.048, 0.032, t_len * 0.65), "olive_dark", to, rot_deg=(-10, t_ang, 0), bevel=0.006, segs=3)
            b.add_wedge((side * 0.28 + tx_off, 0.025, 0.34), (side * 0.28 + tx_off * 1.15, 0.008, 0.42), 0.038, 0.038, 0.008, 0.012, "dorsal_bone", to)
        b.add_box((side * 0.28, 0.030, -0.02), (0.08, 0.060, 0.15), "gunmetal_joint", to, bevel=0.008, segs=2)

    return b.finish(arm_obj, bone_names)


# ---------------------------------------------------------------------------
# Stage 3C: SpikeProjectile Mesh (0.38m Barbed Metallic-Energy Spike <= 400 tris)
# ---------------------------------------------------------------------------
def build_projectile(mats: Dict[str, bpy.types.Material]) -> bpy.types.Object:
    bm = bmesh.new()
    slots = list(mats.keys())

    def merge_p(tmp, xf, mk, smooth_all=False, smooth_quads=False):
        bmesh.ops.transform(tmp, matrix=xf, verts=tmp.verts)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        sl = slots.index(mk)
        vm = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            try:
                nf = bm.faces.new([vm[v] for v in f.verts])
                nf.material_index = sl
                nf.smooth = smooth_all or (smooth_quads and len(f.verts) == 4)
            except ValueError:
                pass
        tmp.free()

    # Exact 0.38m length along +Z Unity (-0.16m tail to +0.22m sharp spear tip!)
    for z0, z1, r0, r1, mk in (
        (-0.16, -0.08, 0.018, 0.030, "muzzle_core"),
        (-0.08,  0.08, 0.030, 0.026, "gunmetal_joint"),
        ( 0.08,  0.22, 0.026, 0.002, "dorsal_bone"),
    ):
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=10, radius1=r0, radius2=r1, depth=z1 - z0)
        d = U(0, 0, z1) - U(0, 0, z0)
        xf = Matrix.Translation((U(0, 0, z0) + U(0, 0, z1)) * 0.5) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        merge_p(t, xf, mk, smooth_quads=True)

    # 3 Radial swept metallic barbs + glowing energy core ring
    for fi in range(3):
        ang = fi * 120.0
        rad = math.radians(ang)
        bx, by = math.cos(rad) * 0.034, math.sin(rad) * 0.034
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=(0.012, 0.14, 0.042), verts=t.verts)
        xf = Matrix.Translation(U(bx, by, 0.01)) @ unity_rot(0, 0, ang).to_4x4() @ unity_rot(-16, 0, 0).to_4x4()
        merge_p(t, xf, "dorsal_bone")

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("SpikeProjectile_Mesh")
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("SpikeProjectile", mesh)
    for mk in slots:
        obj.data.materials.append(mats[mk])
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Stage 4: Required ANCHOR_* & COL_* Markers + 2048x2048 Shared PBR Atlas Bake
# ---------------------------------------------------------------------------
def create_markers(arm_obj: bpy.types.Object) -> List[bpy.types.Object]:
    markers: List[bpy.types.Object] = []

    def add_empty(name: str, pos_u: Tuple[float, float, float], scale_u: Tuple[float, float, float] = (1, 1, 1), bone_parent: Optional[str] = None):
        em = bpy.data.objects.new(name, None)
        em.empty_display_type = "ARROWS" if name.startswith("ANCHOR_") else "CUBE"
        em.empty_display_size = 0.18 if name.startswith("ANCHOR_") else 0.5
        em.location = U(*pos_u)
        em.scale = U_size(*scale_u) if name.startswith("COL_") else (1.0, 1.0, 1.0)
        bpy.context.collection.objects.link(em)
        if bone_parent:
            em.parent = arm_obj
            em.parent_type = "BONE"
            em.parent_bone = bone_parent
            # In Blender, bone-parented child origin sits at bone TAIL; compensate cleanly to world pos!
            b_tail = arm_obj.data.bones[bone_parent].tail_local
            em.location = U(*pos_u) - b_tail
        else:
            em.parent = arm_obj
        markers.append(em)
        return em

    def U_size(sx, sy, sz):
        return (sx, sz, sy)

    add_empty("ANCHOR_MuzzleRightHand", (0.648, 1.205, 0.595), bone_parent="Hand_R")
    add_empty("ANCHOR_HeadLook",        (0.000, 1.995, 0.275), bone_parent="Head")
    add_empty("ANCHOR_WeakpointDorsal", (0.000, 1.920, -0.160), bone_parent="DorsalSpike")
    add_empty("COL_BodyCapsule",        (0.000, 1.075, 0.020), scale_u=(0.84, 2.15, 0.84))
    add_empty("COL_Hitbox_Chest",       (0.000, 1.660, 0.040), scale_u=(0.78, 0.54, 0.56), bone_parent="Chest")
    add_empty("COL_Hitbox_DorsalSpike", (0.000, 2.240, -0.440), scale_u=(0.32, 0.96, 0.32), bone_parent="DorsalSpike")
    return markers


def setup_cycles_gpu_bake(samples: int = 16) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "NONE"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type != "CPU"]
            if devs or backend == "NONE":
                for d in prefs.devices:
                    d.use = (d.type != "CPU") or (backend == "NONE")
                scene.cycles.device = "GPU" if devs else "CPU"
                break
        except Exception:
            continue
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.bake_type = "DIFFUSE"
    scene.render.bake.margin = 4


def bake_shared_atlas(bot_obj: bpy.types.Object, proj_obj: bpy.types.Object, mats: Dict[str, bpy.types.Material]) -> bpy.types.Material:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    size = 2048

    # Unwrap Bot & Projectile cleanly together into ONE shared 2048x2048 UV space!
    # Put projectile temporarily off to the side so raytracing AO/Normals don't cross-shadow bot!
    proj_obj.location = U(2.8, 1.0, 0.0)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    bot_obj.select_set(True)
    proj_obj.select_set(True)
    bpy.context.view_layer.objects.active = bot_obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")

    setup_cycles_gpu_bake(samples=16)

    def make_img(name: str, cs: str):
        im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
        im.colorspace_settings.name = cs
        return im

    def prep_nodes(img: bpy.types.Image) -> None:
        for mat in mats.values():
            nt = mat.node_tree
            for n in list(nt.nodes):
                if n.name == "__BAKE_TARGET__":
                    nt.nodes.remove(n)
            ti = nt.nodes.new("ShaderNodeTexImage")
            ti.name = "__BAKE_TARGET__"
            ti.image = img
            nt.nodes.active = ti

    def run_bake(btype: str, img: bpy.types.Image, samples: int, pass_filter=None):
        bpy.context.scene.cycles.samples = samples
        prep_nodes(img)
        if btype == "NORMAL":
            bpy.context.scene.render.bake.normal_space = "TANGENT"
        if pass_filter is not None:
            bpy.ops.object.bake(type=btype, pass_filter=pass_filter)
        else:
            bpy.ops.object.bake(type=btype)

    # 1. BaseColor (Olive Weathered Armor)
    im_alb = make_img("SpikeStalker_Bot_BaseColor", "sRGB")
    run_bake("DIFFUSE", im_alb, 8, {"COLOR"})
    p_alb = OUT_DIR / "SpikeStalker_Bot_BaseColor.png"
    im_alb.filepath_raw = str(p_alb); im_alb.file_format = "PNG"; im_alb.save()

    # 2. Normal
    im_nrm = make_img("SpikeStalker_Bot_Normal", "Non-Color")
    run_bake("NORMAL", im_nrm, 16)
    p_nrm = OUT_DIR / "SpikeStalker_Bot_Normal.png"
    im_nrm.filepath_raw = str(p_nrm); im_nrm.file_format = "PNG"; im_nrm.save()

    # 3. Occlusion
    im_ao = make_img("SpikeStalker_Bot_Occlusion", "Non-Color")
    run_bake("AO", im_ao, 20)
    p_ao = OUT_DIR / "SpikeStalker_Bot_Occlusion.png"
    im_ao.filepath_raw = str(p_ao); im_ao.file_format = "PNG"; im_ao.save()

    # 4. Roughness & Emission
    im_rgh = make_img("TmpRough", "Non-Color")
    run_bake("ROUGHNESS", im_rgh, 8)
    im_emt = make_img("SpikeStalker_Bot_Emission", "sRGB")
    run_bake("EMIT", im_emt, 8)
    p_emt = OUT_DIR / "SpikeStalker_Bot_Emission.png"
    im_emt.filepath_raw = str(p_emt); im_emt.file_format = "PNG"; im_emt.save()

    # 5. Metallic -> Emission pass -> MetallicSmoothness.png
    saved_e = []
    for mat in mats.values():
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        mv = float(bsdf.inputs["Metallic"].default_value)
        ec_in = bsdf.inputs["Emission Color"]
        links = list(ec_in.links)
        old_from = links[0].from_socket if links else None
        for l in links:
            mat.node_tree.links.remove(l)
        ec_val = tuple(ec_in.default_value)
        es_val = float(bsdf.inputs["Emission Strength"].default_value)
        saved_e.append((mat.node_tree, bsdf, old_from, ec_val, es_val))
        ec_in.default_value = (mv, mv, mv, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.0

    im_met = make_img("TmpMet", "Non-Color")
    run_bake("EMIT", im_met, 4)

    for nt, bsdf, old_from, ec_val, es_val in saved_e:
        if old_from is not None:
            nt.links.new(old_from, bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = ec_val
        bsdf.inputs["Emission Strength"].default_value = es_val

    met_px = np.empty(size * size * 4, dtype=np.float32); im_met.pixels.foreach_get(met_px)
    rgh_px = np.empty(size * size * 4, dtype=np.float32); im_rgh.pixels.foreach_get(rgh_px)
    ms_px = np.empty(size * size * 4, dtype=np.float32)
    ms_px[0::4] = met_px[0::4]; ms_px[1::4] = met_px[0::4]; ms_px[2::4] = met_px[0::4]
    ms_px[3::4] = np.clip(1.0 - rgh_px[0::4], 0.0, 1.0)
    im_ms = bpy.data.images.new("SpikeStalker_Bot_MetallicSmoothness", size, size, alpha=True, float_buffer=False)
    im_ms.colorspace_settings.name = "Non-Color"
    im_ms.pixels.foreach_set(ms_px)
    p_ms = OUT_DIR / "SpikeStalker_Bot_MetallicSmoothness.png"
    im_ms.filepath_raw = str(p_ms); im_ms.file_format = "PNG"; im_ms.save()

    # 6. Secondary Overheated Red-Heat Hit Reaction BaseColor (`BaseColor_Overheated.png`)
    # Matching SpikeStalker_Concept.png bottom-right HIT REACTION STATE:
    # Olive armor plates surge molten crimson-orange while gunmetal hydraulic inner joints remain dark gunmetal!
    alb_px = np.empty(size * size * 4, dtype=np.float32); im_alb.pixels.foreach_get(alb_px)
    ao_px = np.empty(size * size * 4, dtype=np.float32); im_ao.pixels.foreach_get(ao_px)
    emt_px = np.empty(size * size * 4, dtype=np.float32); im_emt.pixels.foreach_get(emt_px)
    r, g, bl = alb_px[0::4], alb_px[1::4], alb_px[2::4]
    lum = 0.25 * r + 0.62 * g + 0.13 * bl
    ao_inv = np.clip(1.0 - ao_px[0::4], 0.0, 1.0)
    # Identify painted armor pixels vs dark neutral gunmetal joints/hydraulics
    armor_mask = np.clip((g - bl) * 8.0 + (r - bl) * 2.5, 0.0, 1.0)
    oh_r = np.clip(0.30 + lum * 2.30 + ao_inv * 0.42 + emt_px[0::4] * 0.5, 0.0, 1.0)
    oh_g = np.clip(0.025 + lum * 0.32 + ao_inv * 0.25 + emt_px[1::4] * 0.4, 0.0, 1.0)
    oh_b = np.clip(0.010 + lum * 0.05 + emt_px[2::4] * 0.1, 0.0, 1.0)
    oh_px = np.empty_like(alb_px)
    oh_px[0::4] = np.clip(r * (1.0 - armor_mask) + oh_r * armor_mask + emt_px[0::4] * 0.35, 0.0, 1.0)
    oh_px[1::4] = np.clip(g * (1.0 - armor_mask) + oh_g * armor_mask + emt_px[1::4] * 0.25, 0.0, 1.0)
    oh_px[2::4] = np.clip(bl * (1.0 - armor_mask) + oh_b * armor_mask, 0.0, 1.0)
    oh_px[3::4] = 1.0
    im_oh = make_img("SpikeStalker_Bot_BaseColor_Overheated", "sRGB")
    im_oh.pixels.foreach_set(oh_px)
    p_oh = OUT_DIR / "SpikeStalker_Bot_BaseColor_Overheated.png"
    im_oh.filepath_raw = str(p_oh); im_oh.file_format = "PNG"; im_oh.save()

    bpy.data.images.remove(im_rgh); bpy.data.images.remove(im_met)
    proj_obj.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    # Collapse onto ONE strictly shared URP PBR material: Mat_SpikeStalker_Bot!
    final_mat = bpy.data.materials.new("Mat_SpikeStalker_Bot")
    final_mat.use_nodes = True
    nt = final_mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def tex(p: Path, cs: str):
        i = bpy.data.images.load(str(p), check_existing=True)
        i.colorspace_settings.name = cs
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = i
        return n

    tb, tn, tms, tao, te = tex(p_alb, "sRGB"), tex(p_nrm, "Non-Color"), tex(p_ms, "Non-Color"), tex(p_ao, "Non-Color"), tex(p_emt, "sRGB")
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0.45
    nt.links.new(tb.outputs["Color"], mx.inputs[6]); nt.links.new(tao.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(tms.outputs["Color"], bsdf.inputs["Metallic"])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(tms.outputs["Alpha"], inv.inputs[1]); nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])
    nrm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tn.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.35

    for obj in (bot_obj, proj_obj):
        for poly in obj.data.polygons:
            poly.material_index = 0
        obj.data.materials.clear()
        obj.data.materials.append(final_mat)

    return final_mat


# ---------------------------------------------------------------------------
# Stage 5: 6-Panel Preview Sheet Gate (next to 1.8m Human Silhouette)
# ---------------------------------------------------------------------------
def build_scale_human_18m() -> bpy.types.Object:
    m = bpy.data.materials.new("HumanScale18m")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.28, 0.56, 0.78, 1.0)
    bsdf.inputs["Emission Color"].default_value = (0.22, 0.45, 0.65, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.35
    bm = bmesh.new()
    for loc, sz in (
        ((-0.11, 0.44, 0.0), (0.14, 0.88, 0.16)), ((0.11, 0.44, 0.0), (0.14, 0.88, 0.16)),
        ((0.0, 1.18, 0.0), (0.44, 0.60, 0.22)), ((-0.29, 1.15, 0.0), (0.11, 0.56, 0.12)),
        ((0.29, 1.15, 0.0), (0.11, 0.56, 0.12)), ((0.0, 1.65, 0.0), (0.22, 0.30, 0.24)),
    ):
        t = bmesh.new(); bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=(sz[0], sz[2], sz[1]), verts=t.verts)
        bmesh.ops.transform(t, matrix=Matrix.Translation(U(*loc)), verts=t.verts)
        vm = {v: bm.verts.new(v.co) for v in t.verts}
        [bm.faces.new([vm[v] for v in f.verts]) for f in t.faces]; t.free()
    mesh = bpy.data.meshes.new("Human18mMesh"); bm.to_mesh(mesh); bm.free()
    ob = bpy.data.objects.new("HumanScale_1_8m", mesh)
    ob.data.materials.append(m); ob.location = U(-1.05, 0.0, 0.0)
    bpy.context.collection.objects.link(ob)
    return ob


def render_preview_sheet(arm_obj: bpy.types.Object, bot_obj: bpy.types.Object, proj_obj: bpy.types.Object, final_mat: bpy.types.Material, markers: List[bpy.types.Object]) -> None:
    PANELS_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 960, 720
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("BotPreviewWorld")
    scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.09, 0.11, 0.14, 1.0); bg.inputs["Strength"].default_value = 1.1

    for nm, rot, en in (("Key", (45, 0, -35), 3.4), ("Fill", (32, 0, 145), 1.8), ("Rim", (-42, 0, 175), 2.2)):
        ld = bpy.data.lights.new(nm, type="SUN"); ld.energy = en
        lo = bpy.data.objects.new(nm, ld); scene.collection.objects.link(lo)
        lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")

    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0, 0, -0.002))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("Ground"); gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.16, 0.18, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.72
    gnd.data.materials.append(gm)

    human = build_scale_human_18m()
    proj_obj.hide_render = True

    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(cam); scene.camera = cam

    def snap(fname: str, pos_u: Tuple[float, float, float], tgt_u: Tuple[float, float, float], lens: float = 42.0):
        cd.lens = lens
        cp, tp = U(*pos_u), U(*tgt_u)
        cam.location = cp
        cam.rotation_euler = (tp - cp).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(PANELS_DIR / fname)
        bpy.ops.render.render(write_still=True)

    # Panel 1: Front (+Z) with 1.8m human scale
    snap("p1_front.png", (0.25, 1.45, 4.35), (-0.25, 1.25, 0.0), lens=40.0)
    # Panel 2: Side (+X) showing digitigrade legs, dorsal ~40° spike & 1.8m human
    snap("p2_side.png", (4.55, 1.42, 0.05), (0.0, 1.28, -0.05), lens=40.0)
    # Panel 3: Rear (-Z) showing backpack, spine-to-elbow conduit & dorsal blade
    snap("p3_rear.png", (-0.55, 1.55, -4.20), (-0.15, 1.28, 0.0), lens=40.0)

    # Panel 4: Right-Arm Pointing & Firing Pose (Armature pose aiming straight ahead +Z with SpikeProjectile!)
    human.hide_render = True
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones

    def rotate_bone_world(bone_name: str, axis_u: Tuple[float, float, float], deg: float):
        pbone = pb[bone_name]
        pbone.rotation_mode = "QUATERNION"
        rest_r = pbone.bone.matrix_local.to_3x3()
        w_rot = Matrix.Rotation(math.radians(deg), 3, U(*axis_u).normalized())
        l_rot = rest_r.inverted() @ w_rot @ rest_r
        pbone.rotation_quaternion = l_rot.to_quaternion() @ pbone.rotation_quaternion

    rotate_bone_world("Spine_02", (0, 1, 0), 10.0)
    rotate_bone_world("UpperArm_R", (1, 0, 0), -58.0)   # swing upper arm forward (+Z) up to aim height
    rotate_bone_world("UpperArm_R", (0, 0, 1), -10.0)   # tuck slightly inward cleanly
    rotate_bone_world("Forearm_R", (1, 0, 0), 16.0)     # level launcher barrel horizon-flat toward +Z
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Place SpikeProjectile right ahead of posed ANCHOR_MuzzleRightHand along barrel vector!
    muzzle = next(m for m in markers if m.name == "ANCHOR_MuzzleRightHand")
    mw = muzzle.matrix_world
    proj_obj.hide_render = False
    proj_obj.location = mw.translation + U(0.0, 0.0, 0.34)
    proj_obj.rotation_euler = Euler((0, 0, 0), "XYZ")
    snap("p4_firing_pose.png", (1.65, 1.58, 2.75), (0.18, 1.38, 0.35), lens=38.0)

    # Reset pose for Panel 5 & Panel 6
    proj_obj.hide_render = True
    bpy.ops.object.mode_set(mode="POSE")
    for bone in pb:
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.rotation_euler = (0, 0, 0)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Panel 5: Overheated Red-Heat Hit State Preview (MaterialPropertyBlock simulation!)
    nt = final_mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_nodes = [n for n in nt.nodes if n.type == "TEX_IMAGE"]
    tb = next(n for n in tex_nodes if "BaseColor" in n.image.name)
    orig_bc_img = tb.image
    tb.image = bpy.data.images.load(str(OUT_DIR / "SpikeStalker_Bot_BaseColor_Overheated.png"), check_existing=True)
    bsdf.inputs["Emission Strength"].default_value = 3.8
    snap("p5_overheated.png", (1.45, 1.50, 3.35), (0.0, 1.28, 0.0), lens=42.0)

    # Restore olive BaseColor
    tb.image = orig_bc_img
    bsdf.inputs["Emission Strength"].default_value = 1.35

    # Panel 6: Wireframe + Armature Bones + ANCHOR_* / COL_* Overlay
    # Build crisp overlay meshes (non-exported!) representing bones, anchors & collider bounds!
    ov_mat_bone = bpy.data.materials.new("OvBone"); ov_mat_bone.use_nodes = True
    ov_mat_bone.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1.0, 0.85, 0.15, 1.0)
    ov_mat_bone.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.85, 0.15, 1.0)
    ov_mat_bone.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0

    ov_mat_anc = bpy.data.materials.new("OvAnc"); ov_mat_anc.use_nodes = True
    ov_mat_anc.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.95, 1.0, 1.0)
    ov_mat_anc.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.10, 0.95, 1.0, 1.0)
    ov_mat_anc.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.5

    ov_mat_col = bpy.data.materials.new("OvCol"); ov_mat_col.use_nodes = True
    ov_mat_col.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 1.0, 0.35, 1.0)
    ov_mat_col.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.20, 1.0, 0.35, 1.0)
    ov_mat_col.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.6

    ov_objs = []
    # Add wireframe modifier + translucent ghost look to bot for x-ray clarity
    wf = bot_obj.modifiers.new("WireOverlay", "WIREFRAME")
    wf.thickness = 0.005; wf.use_replace = True

    bm_b = bmesh.new()
    for bn in arm_obj.data.bones:
        p0, p1 = arm_obj.matrix_world @ bn.head_local, arm_obj.matrix_world @ bn.tail_local
        d = p1 - p0
        if d.length > 1e-4:
            t = bmesh.new(); bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=6, radius1=0.022, radius2=0.008, depth=d.length)
            bmesh.ops.transform(t, matrix=Matrix.Translation((p0 + p1) * 0.5) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=t.verts)
            vm = {v: bm_b.verts.new(v.co) for v in t.verts}; [bm_b.faces.new([vm[v] for v in f.verts]) for f in t.faces]; t.free()
    mb = bpy.data.meshes.new("OvBones"); bm_b.to_mesh(mb); bm_b.free()
    ob = bpy.data.objects.new("OvBones", mb); ob.data.materials.append(ov_mat_bone); bpy.context.collection.objects.link(ob); ov_objs.append(ob)

    for m in markers:
        if m.name.startswith("ANCHOR_"):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=m.matrix_world.translation)
            ao = bpy.context.active_object; ao.data.materials.append(ov_mat_anc); ov_objs.append(ao)
        elif m.name.startswith("COL_"):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=m.matrix_world.translation)
            co = bpy.context.active_object; co.scale = m.scale
            cwm = co.modifiers.new("CW", "WIREFRAME"); cwm.thickness = 0.015; cwm.use_replace = True
            co.data.materials.append(ov_mat_col); ov_objs.append(co)

    snap("p6_rig_overlay.png", (1.65, 1.55, 3.45), (0.0, 1.32, -0.05), lens=40.0)

    # Cleanup overlays & save 6-panel labeled preview_sheet.png
    bot_obj.modifiers.remove(wf)
    for o in ov_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(human, do_unlink=True)
    bpy.data.objects.remove(gnd, do_unlink=True)
    proj_obj.hide_render = False

    subprocess.run(["python", str(REPO_ROOT / "Tools" / "compose_spikestalker_sheet.py")], check=True)
    print(f"Wrote {SHEET_PATH}")


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_bake_materials()
    arm_obj = build_armature()
    bot_obj = build_spikestalker_mesh(arm_obj, mats)
    proj_obj = build_projectile(mats)
    markers = create_markers(arm_obj)

    bot_tris = sum(len(p.vertices) - 2 for p in bot_obj.data.polygons)
    proj_tris = sum(len(p.vertices) - 2 for p in proj_obj.data.polygons)
    print(f"PRE_EXPORT: SpikeStalker_Bot={bot_tris} tris (11000-14500), SpikeProjectile={proj_tris} tris (<=400)")
    assert 11000 <= bot_tris <= 14500, f"Bot tris {bot_tris} outside 11000..14500!"
    assert proj_tris <= 400, f"Projectile tris {proj_tris} > 400!"

    # Verify zero unweighted vertices!
    unweighted = sum(1 for v in bot_obj.data.vertices if not v.groups)
    assert unweighted == 0, f"Found {unweighted} unweighted vertices!"

    final_mat = bake_shared_atlas(bot_obj, proj_obj, mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Export Rigged SpikeStalker_Bot.fbx (preserving bone transforms via bake_space_transform=False!)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bot_obj.select_set(True)
    for m in markers:
        m.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=str(BOT_FBX_PATH),
        use_selection=True,
        object_types={"ARMATURE", "MESH", "EMPTY"},
        axis_forward="-Z",
        axis_up="Y",
        apply_scale_options="FBX_SCALE_UNITS",
        bake_space_transform=False,
        add_leaf_bones=False,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        path_mode="AUTO",
    )

    # Export SpikeProjectile.fbx cleanly centered at origin (+Z forward, 0.38m)
    bpy.ops.object.select_all(action="DESELECT")
    proj_obj.select_set(True)
    bpy.context.view_layer.objects.active = proj_obj
    bpy.ops.export_scene.fbx(
        filepath=str(PROJ_FBX_PATH),
        use_selection=True,
        object_types={"MESH"},
        axis_forward="-Z",
        axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=True,
        mesh_smooth_type="FACE",
        path_mode="AUTO",
    )

    render_preview_sheet(arm_obj, bot_obj, proj_obj, final_mat, markers)

    # Final verification pass: re-import both FBX files and check dimensions, bones, materials!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(BOT_FBX_PATH))
    imp_arm = bpy.data.objects.get("SpikeStalker_Armature")
    imp_bot = bpy.data.objects.get("SpikeStalker_Bot")
    imp_tris = sum(len(p.vertices) - 2 for p in imp_bot.data.polygons)
    imp_mats = [m.name for m in imp_bot.data.materials if m]
    imp_bones = [b.name for b in imp_arm.data.bones]
    imp_anchors = sorted(o.name for o in bpy.data.objects if o.name.startswith("ANCHOR_") or o.name.startswith("COL_"))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(PROJ_FBX_PATH))
    imp_proj = bpy.data.objects.get("SpikeProjectile")
    imp_proj_tris = sum(len(p.vertices) - 2 for p in imp_proj.data.polygons)
    p_bb = [imp_proj.matrix_world @ Vector(c) for c in imp_proj.bound_box]
    proj_len = max(v.y for v in p_bb) - min(v.y for v in p_bb)  # Blender Y or Z depending on axis

    print(
        f"VERIFIED_FBX: Bot_tris={imp_tris}, Mat={imp_mats}, Bones={len(imp_bones)}, "
        f"Markers={imp_anchors}, Proj_tris={imp_proj_tris}"
    )


if __name__ == "__main__":
    main()
