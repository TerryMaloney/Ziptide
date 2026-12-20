"""Performance attribution fixtures for Pilot 27 priority 5.

performance_failing   a synthetic city built to land exactly on the totals reported for Toxic City on
                      2026-12-18 (202,718 static triangles, 114 materials, 1,736 renderers) and to carry one of
                      each cost the validator ranks. Its districts borrow root names from
                      docs/systems/TOXICCITY_BUDGET_PLAN.md so the report reads like the real one, but the split
                      between them is invented: GPT's real per-renderer inventory is not on GitHub.
performance_passing   a small town under every target with nothing to rank.

Neither fixture is the real scene. They prove that each check fires and that the ranking and the
"does the inventory explain the reported totals" check behave; they say nothing about where Toxic
City's real cost is.
"""

from __future__ import annotations

from typing import Any, Dict, List

REPORTED = {"source": "Toxic City totals as reported in the Pilot 27 assignment (GPT's local audit, 2026-12-18)",
            "tris": 202_718, "materials": 114, "renderers": 1_736}

LIT = "Universal Render Pipeline/Lit"
UNLIT = "Universal Render Pipeline/Unlit"
PARTICLES = "Universal Render Pipeline/Particles/Unlit"


def _prov(name: str) -> Dict[str, Any]:
    return {"input_kind": "fixture", "fixture": name,
            "note": "synthetic renderer inventory; reproduces reported totals, not the real scene's split"}


def _r(path, mesh, mats, static=True, **kw) -> Dict[str, Any]:
    d = {"path": path, "mesh": mesh, "materials": list(mats), "static": static}
    d.update(kw)
    return d


def _city() -> Dict[str, Any]:
    meshes = {"win_quad": {"name": "Win_Quad", "tris": 12}, "facade_panel": {"name": "FacadePanel", "tris": 12},
              "ring_tower": {"name": "RingTower", "tris": 400}, "skyline_tower": {"name": "SkylineTower", "tris": 2500},
              "river_surface": {"name": "RiverSurface", "tris": 200}, "prop_quad": {"name": "PropQuad", "tris": 2},
              "river_bed": {"name": "RiverBedCollision", "tris": 12000}, "hook_hull": {"name": "HookHull", "tris": 800}}
    mats: Dict[str, Dict[str, Any]] = {}
    for x in "ABC":  # three copies of one window material: equivalent
        mats["win_" + x] = {"name": "WinGlow_" + x, "shader": UNLIT, "colors": {"_BaseColor": [1, 0.8, 0.4, 1]},
                            "textures": {"_BaseMap": "tex_window"}}
    for i in range(40):  # colour-only variants of one shader: a builder minting a material per colour
        mats["facade_%02d" % i] = {"name": "FacadeMat_%06X" % (0x203040 + i * 0x010203), "shader": LIT,
                                   "colors": {"_BaseColor": [0.2 + i * 0.01, 0.3, 0.35, 1]}}
    mats["ring_concrete"] = {"name": "RingConcrete", "shader": LIT, "textures": {"_BaseMap": "tex_facade_atlas"},
                             "instancing": False}
    mats["ring_trim"] = {"name": "RingTrim", "shader": LIT, "textures": {"_BaseMap": "tex_trim"}, "instancing": False}
    for i in range(4):
        mats["skyline_%d" % i] = {"name": "Skyline_%d" % i, "shader": LIT,
                                  "textures": {"_BaseMap": "tex_skyline_%d" % i}}
    mats["river_water"] = {"name": "RiverWater", "shader": LIT, "transparent": True, "render_queue": 3000,
                           "textures": {"_BumpMap": "tex_river_normal"}}
    mats["flow_particle"] = {"name": "FlowParticle", "shader": PARTICLES, "transparent": True, "render_queue": 3000}

    rend: List[Dict[str, Any]] = []
    for i in range(600):
        rend.append(_r("__TOXIC_CITY_ROOT/Facades/Block_%02d/Win_%03d" % (i // 50, i), "win_quad",
                       ["win_" + "ABC"[i % 3]], position=[(i % 6) * 30 + 5, 8, 5]))
    for i in range(200):
        rend.append(_r("__TOXIC_CITY_ROOT/Facades/Block_%02d/Facade_%03d" % (i // 20, i), "facade_panel",
                       ["facade_%02d" % (i % 40)], position=[(i % 6) * 30 + 5, 6, 8]))
    for i in range(300):  # the ring turns, so it is not static, and nothing instances it
        rend.append(_r("__RING_CITY/Towers/Tower_%03d" % i, "ring_tower", ["ring_concrete", "ring_trim"][: 1 + i % 2],
                       static=False))
    for i in range(26):
        rend.append(_r("__TOXIC_CITY_ROOT/Skyline/Tower_%02d" % i, "skyline_tower", ["skyline_%d" % (i % 4)]))
    for i in range(30):
        rend.append(_r("__TOXIC_RIVERS/Surface/Reach_%02d" % i, "river_surface", ["river_water"],
                       bounds_size=[30, 0.1, 20], runtime=True))
    for i in range(12):  # each particle system's renderer counts in the audit; no MeshFilter, no triangles
        rend.append(_r("__TOXIC_RIVERS/Flow/Flow_%02d" % i, None, ["flow_particle"], static=False, kind="particles"))

    # filler in one more district to land exactly on the reported totals
    n_r = REPORTED["renderers"] - len(rend)
    tris_so_far = sum(meshes[r["mesh"]]["tris"] for r in rend if r["mesh"])
    n_m = REPORTED["materials"] - len(mats)
    left = REPORTED["tris"] - tris_so_far
    meshes["prop_last"] = {"name": "PropCrateStack", "tris": left - 2 * (n_r - 1)}
    for i in range(n_m):
        mats["prop_%02d" % i] = {"name": "Prop_%02d" % i, "shader": LIT, "textures": {"_BaseMap": "tex_prop_%02d" % i}}
    for i in range(n_r):
        rend.append(_r("__FLATS_EXPEDITION_SITE/Props/Prop_%03d" % i, "prop_last" if i == n_r - 1 else "prop_quad",
                       ["prop_%02d" % (i % n_m)], position=[300 + (i % 3), 0, 40]))

    textures = {"tex_facade_atlas": {"name": "FacadeAtlas", "width": 4096, "height": 4096, "format": "RGBA32"},
                "tex_window": {"name": "WindowEmit", "width": 512, "height": 512, "format": "RGBA32"},
                "tex_river_normal": {"name": "RiverNormal", "width": 1024, "height": 1024, "format": "ASTC_6x6"},
                "tex_trim": {"name": "RingTrim", "width": 1024, "height": 1024, "format": "ASTC_6x6"}}
    for i in range(4):
        textures["tex_skyline_%d" % i] = {"name": "Skyline_%d" % i, "width": 1024, "height": 1024, "format": "ASTC_6x6"}
    lights = [
        {"path": "__LIGHTING/Sun", "type": "directional", "mode": "realtime", "shadows": "soft"},
        {"path": "__TOXIC_CITY_ROOT/Relay/RelayStrobe", "type": "point", "mode": "realtime", "shadows": "hard", "range": 40},
        {"path": "__TOXIC_CITY_ROOT/Plaza/Lamp_A", "type": "point", "mode": "realtime", "range": 12},
        {"path": "__TOXIC_CITY_ROOT/Plaza/Lamp_B", "type": "point", "mode": "realtime", "range": 12},
    ] + [{"path": "__TOXIC_CITY_ROOT/Alley/Fill_%d" % i, "type": "point", "mode": "baked", "range": 8} for i in range(3)]
    effects = [{"path": "__TOXIC_RIVERS/Flow/Flow_%02d" % i, "kind": "particles", "culling": "always_simulate",
                "max_particles": 2000} for i in range(12)]
    colliders = [{"path": "__TOXIC_RIVERS/RiverBed", "type": "mesh", "mesh": "river_bed", "convex": False},
                 {"path": "__TOXIC_CITY_ROOT/Crane/HookRig", "type": "mesh", "mesh": "hook_hull", "convex": False,
                  "moving": True}] + \
                [{"path": "__TOXIC_CITY_ROOT/Facades/Block_%02d" % i, "type": "box"} for i in range(12)]
    return {"meshes": meshes, "materials": mats, "renderers": rend, "textures": textures, "lights": lights,
            "effects": effects, "colliders": colliders}


def _town() -> Dict[str, Any]:
    meshes = {"bld_%02d" % i: {"name": "Building_%02d" % i, "tris": 600} for i in range(20)}
    mats = {"town_%02d" % i: {"name": "Town_%02d" % i, "shader": LIT, "textures": {"_BaseMap": "tex_town_%02d" % i}}
            for i in range(12)}
    mats["glass"] = {"name": "Glass", "shader": LIT, "transparent": True, "render_queue": 3000}
    rend = [_r("__TOWN/Block_%02d/Bld_%03d" % (i // 20, i), "bld_%02d" % (i % 20), ["town_%02d" % (i % 12)])
            for i in range(200)]
    rend += [_r("__TOWN/Shopfront/Glass_%d" % i, "bld_00", ["glass"], bounds_size=[3, 2.5, 0.05]) for i in range(4)]
    textures = {"tex_town_%02d" % i: {"name": "Town_%02d" % i, "width": 1024, "height": 1024, "format": "ASTC_6x6"}
                for i in range(12)}
    return {"meshes": meshes, "materials": mats, "renderers": rend, "textures": textures,
            "lights": [{"path": "__LIGHTING/Sun", "type": "directional", "mode": "realtime", "shadows": "soft"}],
            "effects": [{"path": "__TOWN/Chimney_%d" % i, "kind": "particles", "culling": "pause", "max_particles": 200}
                        for i in range(2)],
            "colliders": [{"path": "__TOWN/Block_%02d" % i, "type": "box"} for i in range(10)]}


def performance_failing() -> Dict[str, Any]:
    inv = dict(_city(), id="ToxicCity_synthetic", scene="fixture_toxic_city", reported_totals=[REPORTED])
    return {"schema": "ziptide.quality_export.v1", "scene": "fixture_toxic_city",
            "provenance": _prov("performance_failing"), "performance_inventory": inv}


def performance_passing() -> Dict[str, Any]:
    inv = dict(_town(), id="Town_synthetic", scene="fixture_town",
               reported_totals=[{"source": "fixture", "tris": 122_400, "materials": 13, "renderers": 204}])
    return {"schema": "ziptide.quality_export.v1", "scene": "fixture_town", "provenance": _prov("performance_passing"),
            "performance_inventory": inv}


EXPECTED = {
    "performance_failing": sorted([
        "PF_OVER_TRIS", "PF_OVER_MATERIALS", "PF_OVER_RENDERERS", "PF_OVER_LIGHTS", "PF_EQUIVALENT_MATERIALS",
        "PF_MATERIAL_INSTANCES", "PF_RENDERER_FRAGMENTATION", "PF_REPEATED_MESH", "PF_REPEATED_MESH_NOT_INSTANCED",
        "PF_MISSING_LOD", "PF_TRANSPARENCY_OVERDRAW", "PF_EXPENSIVE_LIGHT", "PF_ACTIVE_EFFECT", "PF_TEXTURE_MEMORY",
        "PF_COLLIDER_COMPLEX", "PF_DISTRICT_CONCENTRATION"]),
    "performance_passing": [],
}

ALL = {"performance_failing": performance_failing, "performance_passing": performance_passing}
