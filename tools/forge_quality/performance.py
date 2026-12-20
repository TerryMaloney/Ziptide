"""Scene performance attribution for Pilot 27 priority 5 (Toxic City budget).

Reads a ``performance_inventory`` section: one row per renderer, collider, light and effect, plus the
meshes, materials and textures they use. It reports:

* totals counted the way the editor audit counts them (Ziptide/Assets/Ziptide/Editor/Audit/
  PerfBudgetAuditRules.cs): active MeshFilter triangles including every LOD level, every active
  Renderer of any kind, unique non-null materials, every active Light whatever its lighting mode;
* whether the inventory explains the totals someone reported (``reported_totals``); attribution of
  an inventory that does not add up to the reported numbers is attribution of something else;
* where the cost sits, by district (top-level root and its first child, as the audit groups it);
* ranked optimisation opportunities, each with the evidence it rests on and an ESTIMATED saving.

Every saving here is an estimate from counts. None is a measured frame-time or headset gain, and
savings overlap (merging materials and combining renderers both touch the same renderers), so the
"if all applied" projection is computed in order and is still only a projection.
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .common import Finding, QReport

UNCERTAINTY = [
    "savings are estimates from counts in the inventory, never measured frame time or GPU cost",
    "static totals are a conservative proxy: the headset draws what survives culling, not the scene total",
    "an opportunity's risk (lost culling, shared colour changes, popping LODs) needs a look in the headset",
]

# Terry's Pilot 27 targets. The editor audit warns at 25 materials and blocks nothing; 60 is its cap.
DEFAULT_TARGETS = {"tris": 150_000, "materials": 60, "renderers": 900, "lights": 1, "texture_mb": 128.0}
AUDIT_LIMITS = {"tris": (150_000, 400_000), "materials": (25, 60), "renderers": (900, 2500), "lights": (1, 3)}

DEFAULTS = {
    "match_tolerance": 0.02,          # inventory vs reported total
    "fragment_max_tris": 500,         # a renderer this small is a combine candidate
    "fragment_min_group": 8,
    "combine_max_tris": 30_000,       # one combined mesh (keeps well under 65k vertices for boxes)
    "combine_cell_m": 25.0,           # combine within a cell so culling still has something to cull
    "repeated_mesh_min_uses": 20,
    "repeated_mesh_share": 0.10,      # a repeated static mesh worth simplifying holds this share of the tris target
    "simplify_ratio": 0.5,            # assumed simplification for a repeated heavy mesh
    "lod_min_tris": 2000,
    "lod_levels": (0.5, 0.25),        # LOD1, LOD2 as fractions of LOD0
    "variant_min_group": 5,
    "transparent_max_renderers": 40,
    "transparent_max_area_m2": 400.0,
    "effect_max_particles": 1000,
    "effects_per_district": 8,
    "texture_max_size": 2048,
    "mesh_collider_max_tris": 1500,
    "concentration_share": 0.5,
}

# bits per pixel of the formats the exporter is likely to report
BPP = {"RGBA32": 32, "ARGB32": 32, "BGRA32": 32, "RGB24": 24, "RGBAHalf": 64, "RGBAFloat": 128, "R8": 8,
       "Alpha8": 8, "R16": 16, "RGB565": 16, "RGBA4444": 16, "ASTC_4x4": 8, "ASTC_5x5": 5.12, "ASTC_6x6": 3.56,
       "ASTC_8x8": 2, "ASTC_10x10": 1.28, "ASTC_12x12": 0.89, "ETC2_RGBA8": 8, "ETC2_RGB": 4, "ETC_RGB4": 4,
       "DXT1": 4, "DXT5": 8, "BC7": 8}
UNCOMPRESSED = {"RGBA32", "ARGB32", "BGRA32", "RGB24", "RGBAHalf", "RGBAFloat", "R16", "RGB565", "RGBA4444"}

METRICS = ("tris", "materials", "renderers", "lights")


# ------------------------------------------------------------------------------------- helpers


def _active(row: Dict[str, Any]) -> bool:
    return row.get("active", True) and row.get("enabled", True)


def _district(row: Dict[str, Any]) -> str:
    if row.get("district"):
        return str(row["district"])
    path = str(row.get("path", "(none)")).strip("/").split("/")
    return path[0] if len(path) == 1 else path[0] + "/" + path[1]


def _mat_signature(mid: str, mat: Dict[str, Any]) -> str:
    """What makes two materials draw the same. An exporter may give ``signature`` directly."""
    if "signature" in mat:
        return json.dumps(mat["signature"], sort_keys=True)
    keep = {k: mat.get(k) for k in ("shader", "render_queue", "keywords", "properties", "textures", "colors",
                                     "transparent", "instancing", "double_sided")}
    if all(v is None for v in keep.values()):
        return "unknown:" + mid  # nothing to compare: never call it equivalent
    return json.dumps(keep, sort_keys=True)


def _variant_key(mat: Dict[str, Any]) -> Optional[str]:
    """Same shader, textures and non-colour properties: differs only in colour."""
    if "shader" not in mat:
        return None
    keep = {k: mat.get(k) for k in ("shader", "render_queue", "keywords", "properties", "textures", "transparent")}
    return json.dumps(keep, sort_keys=True)


def _tex_mb(tex: Dict[str, Any], fmt: Optional[str] = None) -> Optional[float]:
    fmt = fmt or tex.get("format")
    if "bytes" in tex and fmt is None:
        return tex["bytes"] / 1048576.0
    bpp = BPP.get(str(fmt))
    if bpp is None or not tex.get("width") or not tex.get("height"):
        return tex["bytes"] / 1048576.0 if "bytes" in tex else None
    mb = tex["width"] * tex["height"] * bpp / 8.0 / 1048576.0
    return mb * (4.0 / 3.0 if tex.get("mips", True) else 1.0)


def _n(count: int, one: str, many: Optional[str] = None) -> str:
    return "%d %s" % (count, one if count == 1 else (many or one + "s"))


def _face_area(size: Optional[Sequence[float]]) -> float:
    if not size:
        return 0.0
    dims = sorted(abs(float(x)) for x in size)
    return dims[1] * dims[2]


class _Inv:
    """The inventory with the lookups every check needs, counted the audit's way."""

    def __init__(self, sec: Dict[str, Any]):
        self.sec = sec
        self.meshes: Dict[str, Dict[str, Any]] = {str(k): v for k, v in (sec.get("meshes") or {}).items()}
        self.materials: Dict[str, Dict[str, Any]] = {str(k): v for k, v in (sec.get("materials") or {}).items()}
        self.textures: Dict[str, Dict[str, Any]] = {str(k): v for k, v in (sec.get("textures") or {}).items()}
        self.renderers = [r for r in sec.get("renderers", []) if _active(r)]
        self.colliders = [c for c in sec.get("colliders", []) if _active(c)]
        self.lights = [l for l in sec.get("lights", []) if _active(l)]
        self.effects = [e for e in sec.get("effects", []) if _active(e)]
        self.unknown_meshes = sorted({str(r["mesh"]) for r in self.renderers
                                      if r.get("mesh") is not None and self.tris_of(r) is None})

    def tris_of(self, r: Dict[str, Any]) -> Optional[int]:
        if "tris" in r:
            return int(r["tris"])
        m = r.get("mesh")
        if m is None:
            return 0  # particle, line or trail renderers have no MeshFilter: the audit adds no triangles
        t = (self.meshes.get(str(m)) or {}).get("tris")
        return None if t is None else int(t)

    def totals(self) -> Dict[str, Any]:
        tris = sum(self.tris_of(r) or 0 for r in self.renderers)
        mats = {str(m) for r in self.renderers for m in (r.get("materials") or []) if m is not None}
        tex = [(_tex_mb(t) or 0.0) for t in self.textures.values()]
        realtime = [l for l in self.lights if l.get("mode", "realtime") in ("realtime", "mixed")]
        return {"tris": tris, "materials": len(mats), "renderers": len(self.renderers), "lights": len(self.lights),
                "realtime_lights": len(realtime), "texture_mb": round(sum(tex), 1),
                "effects": len(self.effects), "colliders": len(self.colliders)}

    def by_district(self) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"renderers": 0, "tris": 0, "materials": set(),
                                                              "transparent": 0, "lights": 0, "effects": 0})
        for r in self.renderers:
            d = out[_district(r)]
            d["renderers"] += 1
            d["tris"] += self.tris_of(r) or 0
            d["materials"].update(str(m) for m in (r.get("materials") or []) if m is not None)
            if self.is_transparent(r):
                d["transparent"] += 1
        for l in self.lights:
            out[_district(l)]["lights"] += 1
        for e in self.effects:
            out[_district(e)]["effects"] += 1
        return {k: dict(v, materials=len(v["materials"])) for k, v in out.items()}

    def is_transparent(self, r: Dict[str, Any]) -> bool:
        if "transparent" in r:
            return bool(r["transparent"])
        for m in r.get("materials") or []:
            mat = self.materials.get(str(m)) or {}
            if mat.get("transparent") or (mat.get("render_queue") or 0) >= 2501:
                return True
        return False


# ------------------------------------------------------------------------------------- opportunities


def _opp(category: str, signature: str, summary: str, saving: Dict[str, float], confidence: str, risk: str,
         evidence: Dict[str, Any], fix: str, hard: bool = False) -> Dict[str, Any]:
    return {"category": category, "signature": signature, "summary": summary,
            "estimated_saving": {k: (round(v, 1) if isinstance(v, float) else v) for k, v in saving.items() if v},
            "confidence": confidence, "risk": risk, "evidence": evidence, "fix": fix, "hard_defect": hard,
            "kind": "estimate"}


def _materials(inv: _Inv, lim: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """Equivalent materials and colour-only variants. Returns opportunities and an id -> merged-id map."""
    used = Counter(str(m) for r in inv.renderers for m in (r.get("materials") or []) if m is not None)
    by_sig: Dict[str, List[str]] = defaultdict(list)
    for mid in used:
        by_sig[_mat_signature(mid, inv.materials.get(mid) or {})].append(mid)
    merged: Dict[str, str] = {}
    groups = [sorted(g) for s, g in by_sig.items() if len(g) > 1 and not s.startswith("unknown:")]
    out: List[Dict[str, Any]] = []
    if groups:
        for g in groups:
            for m in g:
                merged[m] = g[0]
        groups.sort(key=lambda g: -len(g))
        n = sum(len(g) - 1 for g in groups)
        out.append(_opp(
            "equivalent materials", "PF_EQUIVALENT_MATERIALS",
            "%s draw identically to another material and can be one asset (%s)" % (_n(n, "material"), _n(len(groups), "group")),
            {"materials": n}, "high",
            "a script that changes one of them at runtime (renderer.material colour, emission pulse) would change "
            "every renderer sharing it; check for runtime writes first",
            {"groups": [{"keep": g[0], "merge": g[1:], "renderers": sum(used[m] for m in g),
                         "names": [(inv.materials.get(m) or {}).get("name", m) for m in g[:6]]} for g in groups[:8]]},
            "point every renderer in a group at one shared material asset (a shared cache in the builder, as "
            "TOXICCITY_BUDGET_PLAN T0.1 does for PatchMaterials)"))
    # colour-only variants of one shader, after the merge above
    canon = {m: merged.get(m, m) for m in used}
    by_var: Dict[str, List[str]] = defaultdict(list)
    for m in sorted(set(canon.values())):
        k = _variant_key(inv.materials.get(m) or {})
        if k:
            by_var[k].append(m)
    var_groups = [g for g in by_var.values() if len(g) >= lim["variant_min_group"]]
    explicit = defaultdict(list)
    for m in set(canon.values()):
        base = (inv.materials.get(m) or {}).get("instance_of")
        if base is not None:
            explicit[str(base)].append(m)
    explicit_groups = [g for g in explicit.values() if len(g) >= 2]
    vg = sorted(var_groups + [g for g in explicit_groups if not any(set(g) <= set(v) for v in var_groups)],
                key=lambda g: -len(g))
    if vg:
        n = sum(len(g) - 1 for g in vg)
        out.append(_opp(
            "repeated material instances", "PF_MATERIAL_INSTANCES",
            "%s are colour variants of one shader with the same textures (%s)" % (_n(n, "material"), _n(len(vg), "family", "families")),
            {"materials": n}, "medium",
            "needs the colour to move somewhere else: a palette texture with UVs, or vertex colours in a shader that "
            "reads them (URP Lit does not). A MaterialPropertyBlock keeps the material count down but breaks the "
            "SRP Batcher, so it trades one cost for another",
            {"families": [{"size": len(g), "names": [(inv.materials.get(m) or {}).get("name", m) for m in g[:6]],
                           "shader": (inv.materials.get(g[0]) or {}).get("shader")} for g in vg[:6]]},
            "fold each family into one material and carry the colour in a palette texture or vertex colour; a GPT "
            "decision because it changes how the builder colours objects"))
    return out, merged


def _fragmentation(inv: _Inv, lim: Dict[str, Any], merged: Dict[str, str]) -> List[Dict[str, Any]]:
    cell = float(lim["combine_cell_m"])
    groups: Dict[Tuple, List[Dict[str, Any]]] = defaultdict(list)
    excluded = 0
    for r in inv.renderers:
        t = inv.tris_of(r)
        if r.get("mesh") is None or t is None or t > lim["fragment_max_tris"]:
            continue
        if not r.get("static", False) or r.get("runtime") or r.get("skinned"):
            excluded += 1
            continue
        mats = tuple(merged.get(str(m), str(m)) for m in (r.get("materials") or []))
        pos = r.get("position")
        c = (math.floor(pos[0] / cell), math.floor(pos[2] / cell)) if pos else None
        groups[(_district(r), mats, c)].append(r)
    total_saved, rows = 0, []
    for (dist, mats, c), rs in groups.items():
        if len(rs) < lim["fragment_min_group"]:
            continue
        tris = sum(inv.tris_of(r) or 0 for r in rs)
        after = max(1, math.ceil(tris / float(lim["combine_max_tris"])))
        saved = len(rs) - after
        if saved > 0:
            total_saved += saved
            rows.append({"district": dist, "cell": c, "materials": list(mats), "renderers": len(rs), "after": after,
                         "examples": [r.get("path") for r in rs[:3]]})
    if not total_saved:
        return []
    rows.sort(key=lambda x: -x["renderers"])
    by_d = Counter()
    for x in rows:
        by_d[x["district"]] += x["renderers"] - x["after"]
    return [_opp(
        "renderer fragmentation", "PF_RENDERER_FRAGMENTATION",
        "%d small static renderers can be combined into %d meshes per district, material and %g m cell"
        % (sum(x["renderers"] for x in rows), sum(x["after"] for x in rows), cell),
        {"renderers": total_saved}, "medium",
        "a combined mesh is culled as one piece, and anything that moves, flickers or is toggled at runtime must stay "
        "out (the T0.2 exclusions: hooks, loose crates, river Flow_/Bubble_, relay strobe, door labels). Static "
        "batching (T0.2) cuts draw calls but not the audit's renderer count; combining cuts both",
        {"groups": rows[:8], "by_district": dict(by_d.most_common()), "excluded_dynamic": excluded},
        "combine at bake time per district, material and cell; keep colliders as they are")]


def _repeated_meshes(inv: _Inv, lim: Dict[str, Any]) -> List[Dict[str, Any]]:
    uses: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in inv.renderers:
        if r.get("mesh") is not None:
            uses[str(r["mesh"])].append(r)
    dyn, heavy = [], []
    for mid, rs in uses.items():
        t = inv.tris_of(rs[0])
        if t is None or len(rs) < lim["repeated_mesh_min_uses"]:
            continue
        mats = {str(m) for r in rs for m in (r.get("materials") or [])}
        instanced = mats and all((inv.materials.get(m) or {}).get("instancing") for m in mats)
        moving = [r for r in rs if not r.get("static", False)]
        if moving and not instanced and t >= 100:
            dyn.append((mid, len(moving), t))
        if len(rs) * t >= lim["repeated_mesh_share"] * DEFAULT_TARGETS["tris"]:
            heavy.append((mid, len(rs), t))
    out: List[Dict[str, Any]] = []
    if heavy:
        heavy.sort(key=lambda x: -x[1] * x[2])
        saved = sum(int(n * t * lim["simplify_ratio"]) for _, n, t in heavy)
        out.append(_opp(
            "repeated meshes", "PF_REPEATED_MESH",
            "%s repeated enough to hold %d%%+ of the triangle target each; simplifying them by %d%% saves "
            "about %d triangles" % (_n(len(heavy), "mesh is", "meshes are"), int(lim["repeated_mesh_share"] * 100), int(lim["simplify_ratio"] * 100),
                                    saved),
            {"tris": saved}, "medium",
            "the %d%% simplification is assumed; silhouettes the player walks past need a look in the headset"
            % int(lim["simplify_ratio"] * 100),
            {"meshes": [{"mesh": (inv.meshes.get(m) or {}).get("name", m), "uses": n, "tris_each": t,
                         "tris_total": n * t} for m, n, t in heavy[:8]]},
            "author a lighter version of each repeated mesh, or use a LOD group whose LOD0 is lighter"))
    if dyn:
        dyn.sort(key=lambda x: -x[1])
        calls = sum(n - max(1, math.ceil(n / 500.0)) for _, n, _ in dyn)
        out.append(_opp(
            "repeated meshes", "PF_REPEATED_MESH_NOT_INSTANCED",
            "%s drawn one by one: not static and their materials have GPU instancing off"
            % _n(len(dyn), "repeated mesh is", "repeated meshes are"), {"draw_calls": calls}, "medium",
            "instancing helps only when the SRP Batcher is not already batching them; measure draw calls before and "
            "after with the frame debugger. The audit's renderer count does not change",
            {"meshes": [{"mesh": (inv.meshes.get(m) or {}).get("name", m), "moving_uses": n, "tris_each": t}
                        for m, n, t in dyn[:8]]},
            "mark them static if they never move, otherwise enable GPU instancing on their material"))
    return out


def _lods(inv: _Inv, lim: Dict[str, Any]) -> List[Dict[str, Any]]:
    seen: Dict[str, Tuple[int, int]] = {}
    for r in inv.renderers:
        t = inv.tris_of(r)
        if r.get("mesh") is None or t is None or t < lim["lod_min_tris"] or r.get("lod_group"):
            continue
        n, _ = seen.get(str(r["mesh"]), (0, t))
        seen[str(r["mesh"])] = (n + 1, t)
    if not seen:
        return []
    lod0 = sum(n * t for n, t in seen.values())
    extra = int(lod0 * sum(lim["lod_levels"]))
    distant = int(lod0 * (1.0 - lim["lod_levels"][-1]))
    rows = sorted(seen.items(), key=lambda kv: -kv[1][0] * kv[1][1])
    return [_opp(
        "missing LODs", "PF_MISSING_LOD",
        "%s (%s, %d triangles) without a LOD group" % (_n(len(seen), "heavy mesh", "heavy meshes"),
                                                     _n(sum(n for n, _ in seen.values()), "renderer"), lod0),
        {"rendered_tris_at_distance": distant}, "medium",
        "adding LODs RAISES the audit's static total by about %d triangles, because the audit counts every LOD "
        "level's MeshFilter; the saving is in what is drawn at distance, which only a headset or frame capture "
        "measures" % extra,
        {"meshes": [{"mesh": (inv.meshes.get(m) or {}).get("name", m), "renderers": n, "tris_each": t}
                    for m, (n, t) in rows[:8]], "audit_static_increase": extra},
        "add LOD groups to the heaviest repeated meshes, and decide with Terry whether the audit should count LOD0 "
        "only (a validator change, not a content change)")]


def _transparency(inv: _Inv, lim: Dict[str, Any]) -> List[Dict[str, Any]]:
    per: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in inv.renderers:
        if inv.is_transparent(r):
            per[_district(r)].append(r)
    rows = []
    for d, rs in per.items():
        area = sum(_face_area(r.get("bounds_size")) for r in rs)
        if len(rs) > lim["transparent_max_renderers"] or area > lim["transparent_max_area_m2"]:
            rows.append({"district": d, "renderers": len(rs), "largest_face_area_m2": round(area, 1),
                         "examples": [r.get("path") for r in sorted(rs, key=lambda r: -_face_area(r.get("bounds_size")))[:3]]})
    if not rows:
        return []
    rows.sort(key=lambda x: -x["largest_face_area_m2"])
    return [_opp(
        "transparency", "PF_TRANSPARENCY_OVERDRAW",
        "%s large transparent surfaces or many transparent renderers (overdraw on a tile GPU)"
        % _n(len(rows), "district carries", "districts carry"), {"transparent_area_m2": sum(x["largest_face_area_m2"] for x in rows)}, "low",
        "the area is bounding-box area, not screen coverage; overdraw is only measured on the headset",
        {"districts": rows}, "use opaque or alpha-clipped materials where the look allows, and keep large transparent "
        "planes few and non-overlapping")]


def _lights(inv: _Inv, lim: Dict[str, Any], target: int) -> List[Dict[str, Any]]:
    rt = [l for l in inv.lights if l.get("mode", "realtime") in ("realtime", "mixed")]
    baked = [l for l in inv.lights if l.get("mode") == "baked"]

    def cost(l):
        return ((l.get("shadows", "none") != "none") * 2 + (l.get("type") in ("point", "spot")) +
                float(l.get("range", 0)) / 50.0)
    rt.sort(key=lambda l: (l.get("type") != "directional", -cost(l)))
    keep = rt[:target]
    extra = rt[target:]
    shadowed = [l for l in extra if l.get("shadows", "none") != "none"]
    out: List[Dict[str, Any]] = []
    if extra:
        out.append(_opp(
            "expensive lights", "PF_EXPENSIVE_LIGHT",
            "%s beyond the %d the budget allows (%d with shadows)" % (_n(len(extra), "real-time light"), target, len(shadowed)),
            {"lights": len(extra)}, "high" if shadowed else "medium",
            "baking removes runtime changes (a strobe or a light that follows something must stay real-time or become "
            "an emissive material)",
            {"kept": [l.get("path") for l in keep], "extra": [{"path": l.get("path"), "type": l.get("type"),
                                                                "shadows": l.get("shadows", "none"),
                                                                "range": l.get("range")} for l in extra[:8]]},
            "bake the static ones, replace decorative ones with emissive materials, and turn shadows off on anything "
            "that is not the main light", hard=bool(shadowed)))
    if baked:
        out.append(_opp(
            "audit counting", "PF_AUDIT_COUNTS_BAKED_LIGHTS",
            "the audit counts %s as real-time: it counts every active Light component" % _n(len(baked), "baked light"),
            {}, "high", "none to the game; the audit's light number overstates real-time cost",
            {"baked": [l.get("path") for l in baked[:8]]},
            "count only LightmapBakeType.Realtime and Mixed in PerfBudgetAuditRules (validator fix, GPT's code)"))
    return out


def _effects(inv: _Inv, lim: Dict[str, Any]) -> List[Dict[str, Any]]:
    bad = [e for e in inv.effects if e.get("culling") == "always_simulate"
           or (e.get("max_particles") or 0) > lim["effect_max_particles"]]
    per = Counter(_district(e) for e in inv.effects)
    crowded = {d: n for d, n in per.items() if n > lim["effects_per_district"]}
    if not bad and not crowded:
        return []
    return [_opp(
        "active effects", "PF_ACTIVE_EFFECT",
        "%s simulate when nobody can see them or allow over %d particles; %s more than %d at once"
        % (_n(len(bad), "effect"), lim["effect_max_particles"], _n(len(crowded), "district runs", "districts run"),
           lim["effects_per_district"]),
        {"renderers": len(bad), "draw_calls": len(bad)}, "medium",
        "an effect that must stay in step (a river flow loop) may need a restart when it comes back into view",
        {"effects": [{"path": e.get("path"), "culling": e.get("culling"), "max_particles": e.get("max_particles")}
                     for e in bad[:8]], "per_district": dict(per.most_common())},
        "set culling to pause when off-screen, cap max particles, and enable effects by distance; each particle "
        "system's renderer also counts in the audit's renderer total")]


def _textures(inv: _Inv, lim: Dict[str, Any], target_mb: float) -> List[Dict[str, Any]]:
    rows, saved = [], 0.0
    for tid, t in inv.textures.items():
        mb = _tex_mb(t)
        if mb is None:
            continue
        fixes, after = [], mb
        if str(t.get("format")) in UNCOMPRESSED:
            after = _tex_mb(t, "ASTC_6x6") or after
            fixes.append("compress to ASTC 6x6")
        if max(t.get("width", 0), t.get("height", 0)) > lim["texture_max_size"]:
            after *= 0.25
            fixes.append("halve to %d" % lim["texture_max_size"])
        if fixes:
            saved += mb - after
            rows.append({"texture": t.get("name", tid), "format": t.get("format"), "size": [t.get("width"), t.get("height")],
                         "mb": round(mb, 1), "after_mb": round(after, 1), "fixes": fixes})
    total = sum((_tex_mb(t) or 0.0) for t in inv.textures.values())
    if not rows and total <= target_mb:
        return []
    rows.sort(key=lambda x: -(x["mb"] - x["after_mb"]))
    return [_opp(
        "texture memory", "PF_TEXTURE_MEMORY",
        "textures hold about %.0f MB (target %.0f MB); %s uncompressed or oversized" % (
            total, target_mb, _n(len(rows), "texture is", "textures are")),
        {"texture_mb": saved}, "high" if rows else "low",
        "memory is estimated from format and size; ASTC block size trades quality for memory and needs a look",
        {"textures": rows[:8], "total_mb": round(total, 1)},
        "set the Android override to ASTC and cap world textures at %d" % lim["texture_max_size"],
        hard=any("compress" in " ".join(r["fixes"]) for r in rows))]


def _colliders(inv: _Inv, lim: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows, saved, hard = [], 0, False
    for c in inv.colliders:
        if c.get("type") != "mesh":
            continue
        t = c.get("tris")
        if t is None and c.get("mesh") is not None:
            t = (inv.meshes.get(str(c["mesh"])) or {}).get("tris")
        t = int(t or 0)
        moving_concave = bool(c.get("moving")) and not c.get("convex", False)
        if t > lim["mesh_collider_max_tris"] or moving_concave:
            hard = hard or moving_concave
            saved += max(0, t - 12)
            rows.append({"path": c.get("path"), "tris": t, "convex": c.get("convex", False),
                         "moving": bool(c.get("moving")), "issue": "concave mesh collider on a moving body"
                         if moving_concave else "heavy mesh collider"})
    if not rows:
        return []
    rows.sort(key=lambda x: (not x["moving"], -x["tris"]))
    return [_opp(
        "collider complexity", "PF_COLLIDER_COMPLEX",
        "%s heavy or concave on a moving body" % _n(len(rows), "mesh collider is", "mesh colliders are"), {"collider_tris": saved}, "high",
        "a simpler collider changes where the player and skiff collide; rerun the human-scale and skiff checks after",
        {"colliders": rows[:8]},
        "replace with boxes or a few convex pieces; a moving body needs convex colliders", hard=hard)]


def _concentration(inv: _Inv, lim: Dict[str, Any], totals: Dict[str, Any], targets: Dict[str, Any],
                   districts: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = []
    for metric in ("renderers", "tris"):
        if totals[metric] <= targets[metric] or not totals[metric]:
            continue
        d, v = max(((k, x[metric]) for k, x in districts.items()), key=lambda kv: kv[1])
        share = v / float(totals[metric])
        if share >= lim["concentration_share"]:
            rows.append({"metric": metric, "district": d, "share": round(share, 3), "value": v,
                         "over_by": totals[metric] - targets[metric]})
    if not rows:
        return []
    return [_opp(
        "district concentration", "PF_DISTRICT_CONCENTRATION",
        "; ".join("%s holds %d%% of the %s" % (r["district"], int(r["share"] * 100), r["metric"]) for r in rows),
        {}, "high", "none: it says where to look first, not what to cut",
        {"districts": rows}, "start the opportunities above in this district")]


# ------------------------------------------------------------------------------------- scoring


def _score(opp: Dict[str, Any], totals: Dict[str, Any], targets: Dict[str, Any]) -> float:
    """A ranking heuristic, not a cost model.

    Each budget metric that is over target scores the share of its overage the opportunity would close
    (0 to 1); a metric under target scores a quarter of the saving as a share of the target. Costs the
    budget does not count (draw calls, texture memory, distant triangles, collider triangles,
    transparent area) score at most 0.5 each. A hard defect adds 0.1.
    """
    sv = opp["estimated_saving"]
    s = 0.0
    for m in METRICS:
        v = sv.get(m, 0)
        if not v:
            continue
        over = totals[m] - targets[m]
        s += (min(v, over) / float(over) + 0.1 * min(1.0, v / float(targets[m]))) if over > 0 \
            else 0.25 * v / float(targets[m])
    other = (sv.get("draw_calls", 0) / float(targets["renderers"]),
             sv.get("texture_mb", 0) / float(targets["texture_mb"]),
             0.5 * sv.get("rendered_tris_at_distance", 0) / float(targets["tris"]),
             sv.get("collider_tris", 0) / 100_000.0,
             sv.get("transparent_area_m2", 0) / 40_000.0)
    s += sum(min(0.5, x) for x in other)
    if opp["hard_defect"]:
        s += 0.1
    return round(s, 3)


def _project(totals: Dict[str, Any], opps: List[Dict[str, Any]]) -> Dict[str, Any]:
    out = {m: totals[m] for m in METRICS}
    for o in opps:
        for m in METRICS:
            out[m] = max(0, out[m] - int(o["estimated_saving"].get(m, 0)))
    return out


# ------------------------------------------------------------------------------------- entry points


def check_inventory(sec: Dict[str, Any]) -> QReport:
    lim = dict(DEFAULTS, **(sec.get("limits") or {}))
    targets = dict(DEFAULT_TARGETS, **(sec.get("targets") or {}))
    inv = _Inv(sec)
    subject = str(sec.get("id") or sec.get("scene") or "scene")
    rep = QReport("performance", subject)
    totals = inv.totals()
    districts = inv.by_district()
    F = rep.findings

    for m in METRICS:
        if totals[m] > targets[m]:
            F.append(Finding("PF_OVER_" + m.upper(), "major", subject,
                             "%s = %d over the target %d (audit target %d, cap %d)" % (m, totals[m], targets[m],
                                                                                    *AUDIT_LIMITS[m]),
                             metric=totals[m], limit=targets[m], signature="PF_OVER_" + m.upper()))

    for rt in sec.get("reported_totals") or []:
        diffs = {}
        for m in METRICS:
            if m in rt and rt[m]:
                rel = abs(totals[m] - rt[m]) / float(rt[m])
                if rel > lim["match_tolerance"]:
                    diffs[m] = {"inventory": totals[m], "reported": rt[m], "explained": round(totals[m] / float(rt[m]), 3)}
        if diffs:
            F.append(Finding(
                "PF_INVENTORY_MISMATCH", "major", subject,
                "the inventory does not add up to the totals reported by %s: %s. Attribution covers the inventory, not "
                "those numbers" % (rt.get("source", "an unnamed source"),
                                   ", ".join("%s %d of %d" % (k, v["inventory"], v["reported"]) for k, v in diffs.items())),
                signature="PF_INVENTORY_MISMATCH", details={"source": rt.get("source"), "diffs": diffs}))

    if inv.unknown_meshes:
        F.append(Finding("PF_INVENTORY_INCOMPLETE", "minor", subject,
                         "%s no triangle count, so the triangle total is a floor" % _n(len(inv.unknown_meshes), "mesh has", "meshes have"),
                         signature="PF_INVENTORY_INCOMPLETE", details={"meshes": inv.unknown_meshes[:10]}))

    mat_opps, merged = _materials(inv, lim)
    opps = mat_opps + _fragmentation(inv, lim, merged) + _repeated_meshes(inv, lim) + _lods(inv, lim) + \
        _transparency(inv, lim) + _lights(inv, lim, int(targets["lights"])) + _effects(inv, lim) + \
        _textures(inv, lim, float(targets["texture_mb"])) + _colliders(inv, lim) + \
        _concentration(inv, lim, totals, targets, districts)
    for o in opps:
        o["score"] = _score(o, totals, targets)
    opps.sort(key=lambda o: -o["score"])
    for i, o in enumerate(opps, 1):
        o["rank"] = i
        addresses_over = any(o["estimated_saving"].get(m) and totals[m] > targets[m] for m in METRICS)
        informational = o["signature"] in ("PF_AUDIT_COUNTS_BAKED_LIGHTS",)
        if informational:
            sev = "minor"
        elif o["signature"] == "PF_DISTRICT_CONCENTRATION":
            sev = "major"
        elif o["hard_defect"] or (addresses_over and o["score"] >= 0.02):
            sev = "major"
        elif o["score"] >= 0.05:
            sev = "major"
        else:
            sev = "minor"
        F.append(Finding(o["signature"], sev, subject, "#%d %s: %s" % (i, o["category"], o["summary"]),
                         metric=o["score"], signature=o["signature"],
                         details={k: o[k] for k in ("estimated_saving", "confidence", "risk", "evidence", "fix", "kind")}))

    rep.measurements = {
        "counting": "audit-equivalent: active objects only; triangles of every active MeshFilter (all LOD levels); "
                    "every active Renderer of any kind; unique materials; every active Light whatever its mode",
        "totals": totals, "targets": targets,
        "districts": dict(sorted(districts.items(), key=lambda kv: -kv[1]["renderers"])),
        "opportunities": [{k: o[k] for k in ("rank", "category", "signature", "summary", "estimated_saving",
                                              "confidence", "risk", "fix", "score")} for o in opps],
        "projected_if_all_applied": _project(totals, opps),
        "estimate_note": "estimated from counts; savings overlap and are applied in rank order; not a measurement",
    }
    return rep


def run(doc: Dict[str, Any]) -> List[QReport]:
    sec = doc.get("performance_inventory")
    secs = sec if isinstance(sec, list) else [sec] if sec else []
    return [check_inventory(s) for s in secs]
