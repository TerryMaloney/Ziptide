"""Generate a world from a spec and a seed (ziptide.generated_world/1).

Pipeline, each layer on its own keyed random stream (rng.Stream(seed, layer, ...)):
  geography -> routes -> resources -> history -> utilities -> settlements (livelihoods, buildings)
  -> trade -> species -> encounters -> landmarks/identity -> discoveries -> jobs/markers
  -> consequences -> ambient agents.

The generator is deliberately cheap: it places things with one try and checks crossings at three
samples. validate.py measures what that leaves wrong; repair.py fixes it deterministically. The raw
and repaired defect rates are both reported (generate -> validate -> repair is the architecture).

Two geometry modes:
  procedural  a 24 x 24 grid of 10 m cells with value-noise elevation and moisture.
  import      read a real docs/worldspecs/*.spec.json (read-only): districts, connections, canals,
              hazards, hero buildings, landmarks, zones, machines, collectibles at their real
              coordinates. Everything the import provides is anchored and never moved.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from . import GENERATOR_VERSION, SUBSYSTEM_VERSIONS
from . import spatial as S
from .rng import Stream, value_noise
from .spec import spec_hash, with_defaults
from .tables import (ARCHETYPES, BIOMES, BODY_PLANS, CLUE_SOURCES, DISCOVERY_PAYOFFS, HISTORY_EVENTS,
                     OCCUPATIONS, PALETTES, RESOURCES_BY_GEOLOGY, SIGNATURE_VERBS, SKIES, SOUND_BEDS,
                     STEAM_POWER_NEEDS_WATER_CHANCE, SYLLABLES_A, SYLLABLES_B, UTILITIES)

GRID = 24
CELL_M = 10.0
CONNECTION_KINDS = {0: "street", 1: "elevated", 2: "bridge", 3: "ramp"}
BUILDING_SIZES = {"house": (6, 6), "stall": (3, 3), "furnace": (5, 5), "workbench": (4, 4), "kiln": (4, 4),
                  "loom": (4, 3), "grow_rack": (6, 4), "condenser": (3, 3), "pump": (5, 5), "crane": (4, 4),
                  "power_plant": (10, 8), "pump_station": (8, 8), "relay_mast": (4, 4)}


def r3(x: float) -> float:
    return round(float(x), 3)


def _name(stream: Stream) -> str:
    return (stream.choice(SYLLABLES_A) + stream.choice(SYLLABLES_B)).capitalize()


# ------------------------------------------------------------------------------------------------
def generate(spec_in: dict, seed: int, repo_root: str | Path | None = None, disable: tuple = ()) -> dict:
    spec = with_defaults(spec_in)
    w = {
        "schema": "ziptide.generated_world/1",
        "worldId": spec["worldId"],
        "name": spec["name"],
        "canonStatus": spec["canonStatus"],
        "chapter": spec["chapter"],
        "archetype": spec["archetype"],
        "seed": int(seed),
        "specHash": spec_hash(spec_in),
        "generatorVersion": GENERATOR_VERSION,
        "contentVersions": dict(SUBSYSTEM_VERSIONS),
        "abilities": list(spec["abilities"]),
        "safeSpawnRadiusM": spec["safeSpawnRadiusM"],
        "locks": list(spec["locks"]),
        "notes": [],
    }
    imp = spec.get("worldspecImport")
    if imp:
        if repo_root is None:
            raise ValueError("import mode needs repo_root")
        _geography_import(w, spec, Path(repo_root) / imp)
    else:
        _geography_procedural(w, spec, seed)
    _routes(w, spec, seed)
    _resources(w, spec, seed)
    _history(w, spec, seed)
    _utilities(w, spec, seed)
    _settlements(w, spec, seed)
    _trade(w, spec, seed)
    _species(w, spec, seed)
    _encounters(w, spec, seed)
    _identity(w, spec, seed)
    _discoveries(w, spec, seed)
    _jobs(w, spec, seed)
    w["_universeLinks"] = list(spec.get("universeLinks", []))
    _consequences(w, spec)
    if "agents" not in disable:
        _agents(w, spec, seed)
    else:
        w["agents"] = []
    for opt in spec.get("optionalSubsystems", []):
        if opt == "ambient_props" and "ambient_props" not in disable:
            _ambient_props(w, spec, seed)
    if spec["canonStatus"] == "canon_reference":
        _mark_proposals(w)
    return w


# --- Geography -----------------------------------------------------------------------------------
def _cell_center(i: int, j: int) -> tuple[float, float]:
    return ((i - GRID / 2 + 0.5) * CELL_M, (j - GRID / 2 + 0.5) * CELL_M)


def _water_level(spec) -> float:
    return {"canals": 0.34, "ocean": 0.46, "ice": 0.3, "underground": 0.28, "none": -1.0}[spec["water"]]


def _geography_procedural(w, spec, seed):
    elev, moist = {}, {}
    for i in range(GRID):
        for j in range(GRID):
            elev[(i, j)] = value_noise(seed, "elev", i, j, 8.0, 3)
            moist[(i, j)] = value_noise(seed, "moist", i, j, 6.0, 2)
    wl = _water_level(spec)
    water = sorted(c for c in elev if elev[c] < wl)
    w["grid"] = {"cells": GRID, "cellM": CELL_M, "mode": "procedural"}
    w["hazards"] = []
    # Merge water cells into row runs to keep the record small.
    for j in range(GRID):
        i = 0
        while i < GRID:
            if (i, j) in set(water):
                k = i
                while k + 1 < GRID and (k + 1, j) in set(water):
                    k += 1
                cx0, cz = _cell_center(i, j)
                cx1, _ = _cell_center(k, j)
                w["hazards"].append({"id": f"water_r{j:02d}_{i:02d}", "kind": "water" if spec["hazard"] != "toxic" else "toxic_water",
                                     "rect": S.rect(r3((cx0 + cx1) / 2), r3(cz), r3((k - i + 1) * CELL_M), CELL_M)})
                i = k + 1
            else:
                i += 1
    w["_elev"] = elev  # internal, dropped before output
    st = Stream(seed, "geography", "seeds")
    cand = st.shuffled(sorted(elev))
    anchors = spec["anchors"].get("regions", [])
    size = max(int(spec["size"]), len(anchors) + 2)
    picked = []
    # Spawn first: the land cell nearest the southern landing edge.
    land = sorted((c for c in elev if elev[c] >= wl), key=lambda c: (abs(c[0] - GRID // 2) + c[1], c))
    if land:
        picked.append(land[0])
    for c in cand:
        if len(picked) >= size:
            break
        if elev[c] < wl and spec["water"] != "ocean":
            continue
        if all(max(abs(c[0] - p[0]), abs(c[1] - p[1])) >= 3 for p in picked):
            picked.append(c)
    temp = spec["climate"]["temperature"]
    underground = spec["sky"] == "none"
    regions = []
    for idx, c in enumerate(picked):
        cx, cz = _cell_center(*c)
        e, m = elev[c], moist[c] * 0.5 + spec["climate"]["humidity"] * 0.5
        best = min((b for b in BIOMES if b[4] == underground),
                   key=lambda b: (b[1] - e) ** 2 + (b[2] - m) ** 2 + 1.5 * (b[3] - temp) ** 2)
        rid = f"R{idx:02d}"
        name = anchors[idx]["name"] if idx < len(anchors) else f"{_name(Stream(seed, 'geography', 'name', rid))} {best[0].split('_')[0].capitalize()}"
        regions.append({"id": anchors[idx]["id"] if idx < len(anchors) else rid, "name": name,
                        "center": [r3(cx), r3(cz)], "rect": S.rect(r3(cx), r3(cz), 26.0, 26.0), "cell": list(c),
                        "elevation": r3(e), "biome": best[0], "anchor": idx < len(anchors),
                        "onWater": e < wl})
    w["regions"] = regions
    w["spawn"] = {"region": regions[0]["id"], "pos": list(regions[0]["center"])}
    w["footprints"] = []
    w["zones"] = []
    w["items"] = []
    w["walkable"] = [{"id": r["id"], "rect": r["rect"]} for r in regions]
    w["decks"] = []
    if spec["water"] == "ocean":
        w["decks"] = [{"id": r["id"], "rect": r["rect"]} for r in regions if r["onWater"]]
        w["notes"].append("ocean world: regions on water are platforms (walkable decks)")


def _geography_import(w, spec, path: Path):
    ws = json.loads(path.read_text(encoding="utf-8"))
    w["grid"] = {"mode": "import", "source": spec["worldspecImport"], "worldRadiusM": ws.get("experience", {}).get("worldRadius")}
    regions, fps, zones, items, hazards = [], [], [], [], []
    for d in ws.get("districts", []):
        ax, az = d["anchor"]["x"], d["anchor"]["z"]
        regions.append({"id": d["id"], "name": d["id"], "center": [r3(ax), r3(az)],
                        "rect": S.rect(ax, az, d["bounds"]["x"], d["bounds"]["y"]), "elevation": 0.5,
                        "biome": spec.get("importBiome", "canal_flats"), "anchor": True, "pinned": True, "onWater": False})
        for h in d.get("heroBuildings", []):
            p = h["localPos"]
            fps.append({"id": f"hero:{h['id']}", "kind": "hero_building", "region": d["id"], "anchor": True, "pinned": True,
                        "rect": S.rect(ax + p["x"], az + p["z"], h["footprint"]["x"], h["footprint"]["y"]),
                        "heightM": h.get("height", 4), "marker": h.get("interiorMarkerId")})
        for lm in d.get("landmarks", []):
            p = lm["localPos"]
            fps.append({"id": f"landmark:{lm['name']}", "kind": "landmark", "region": d["id"], "anchor": True, "pinned": True,
                        "rect": S.rect(ax + p["x"], az + p["z"], lm["width"], lm["width"]), "heightM": lm["height"]})
    for k, c in enumerate(ws.get("canals", [])):
        hazards.append({"id": f"canal:{k}", "kind": "canal", "anchor": True, "pinned": True,
                        "rect": S.rect(c["center"]["x"], c["center"]["z"], c["size"]["x"], c["size"]["y"])})
    for h in ws.get("hazards", []):
        hazards.append({"id": f"hazard:{h['id']}", "kind": f"hazard_kind_{h['kind']}", "anchor": True, "pinned": True,
                        "rect": S.rect(h["center"]["x"], h["center"]["z"], h["size"]["x"], h["size"]["z"])})
    for z in ws.get("droneZones", []):
        zones.append({"id": f"drones:{z['id']}", "pos": [z["center"]["x"], z["center"]["z"]], "radiusM": z["radius"],
                      "count": z["count"], "hostile": bool(z.get("combat")), "anchor": True, "pinned": True, "kind": "drone"})
    for z in ws.get("creatureZones", []):
        zones.append({"id": f"creatures:{z['id']}", "pos": [z["center"]["x"], z["center"]["z"]], "radiusM": z["radius"],
                      "count": z["count"], "hostile": None, "anchor": True, "pinned": True, "kind": z.get("creatureId")})
    for m in ws.get("machines", []):
        items.append({"id": f"machine:{m['machineId']}", "pos": [m["localPosition"]["x"], m["localPosition"]["z"]], "anchor": True, "pinned": True})
        items.append({"id": f"part:{m['partItemId']}", "pos": [m["partLocalPosition"]["x"], m["partLocalPosition"]["z"]], "anchor": True, "pinned": True})
    for c in ws.get("collectibles", []):
        items.append({"id": f"collectible:{c['itemId']}", "pos": [c["localPosition"]["x"], c["localPosition"]["z"]], "anchor": True, "pinned": True})
    ws_routes = []
    for k, c in enumerate(ws.get("connections", [])):
        kind = CONNECTION_KINDS.get(c["kind"], "street")
        ws_routes.append({"a": c["fromDistrictId"], "b": c["toDistrictId"], "kind": kind, "widthM": float(c["width"]),
                          "tier": c.get("tier", 0), "railed": kind in ("elevated", "bridge") or c.get("tier", 0) > 0,
                          "anchor": True, "pinned": True, "id": f"conn:{c['fromDistrictId']}-{c['toDistrictId']}"})
    w["regions"] = regions
    w["hazards"] = hazards
    w["footprints"] = fps
    w["zones"] = zones
    w["items"] = items
    w["walkable"] = [{"id": r["id"], "rect": r["rect"]} for r in regions]
    if ws.get("shipyard", {}).get("enabled"):
        sy = ws["shipyard"]
        w["walkable"].append({"id": "shipyard_berth", "rect": S.rect(sy["berthCenter"]["x"], sy["berthCenter"]["z"],
                                                                     sy["berthSize"]["x"], sy["berthSize"]["y"])})
    spawn_d = next((r for r in regions if r["id"] == ws.get("spawnDistrictId")), regions[0])
    w["spawn"] = {"region": spawn_d["id"], "pos": list(spawn_d["center"])}
    w["_import_routes"] = ws_routes
    w["decks"] = []
    w["_elev"] = None
    w["notes"].append("import mode: geometry read from " + spec["worldspecImport"] + " (read-only); anchored entities are never moved")


# --- Routes ----------------------------------------------------------------------------------------
def _on_water(w, p) -> bool:
    return any(S.point_in_rect(p, h["rect"]) for h in w["hazards"])


def _routes(w, spec, seed):
    regs = w["regions"]
    by_id = {r["id"]: r for r in regs}
    routes = []
    if w.get("_import_routes") is not None:
        for rt in w.pop("_import_routes"):
            a, b = by_id[rt["a"]]["center"], by_id[rt["b"]]["center"]
            rt["polyline"] = [list(a), list(b)]
            rt["lengthM"] = r3(S.seg_len(a, b))
            rt["users"] = ["player", "npc"]
            routes.append(rt)
        w["routes"] = routes
        return
    st = Stream(seed, "routes", "main")
    ids = [r["id"] for r in regs]
    edges = set()
    for r in regs:
        near = sorted((o for o in regs if o["id"] != r["id"]),
                      key=lambda o: (S.seg_len(r["center"], o["center"]), o["id"]))[:3]
        for o in near:
            edges.add(tuple(sorted((r["id"], o["id"]))))
    # Kruskal MST over the k-nearest graph, then join components, then a few loops.
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def length(e):
        return S.seg_len(by_id[e[0]]["center"], by_id[e[1]]["center"])

    chosen = []
    for e in sorted(edges, key=lambda e: (length(e), e)):
        ra, rb = find(e[0]), find(e[1])
        if ra != rb:
            parent[ra] = rb
            chosen.append(e)
    comps = {}
    for i in ids:
        comps.setdefault(find(i), []).append(i)
    while len(comps) > 1:
        keys = sorted(comps)
        best = None
        for x in comps[keys[0]]:
            for k2 in keys[1:]:
                for y in comps[k2]:
                    e = tuple(sorted((x, y)))
                    if best is None or (length(e), e) < (length(best), best):
                        best = e
        chosen.append(best)
        parent[find(best[0])] = find(best[1])
        comps = {}
        for i in ids:
            comps.setdefault(find(i), []).append(i)
    for e in sorted(edges - set(chosen)):
        if st.chance(0.3):
            chosen.append(e)
    forced = [tuple(sorted(e)) for e in spec["anchors"].get("routes", [])]
    for e in forced:
        if e not in chosen and e[0] in by_id and e[1] in by_id:
            chosen.append(e)
    elev = w.get("_elev") or {}
    for e in sorted(set(chosen)):
        A, B = by_id[e[0]], by_id[e[1]]
        a, b = A["center"], B["center"]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        # Cheap generator check: three samples only. validate.py samples the whole slab.
        wet = any(_on_water(w, p) for p in (a, mid, b))
        de = abs(A["elevation"] - B["elevation"])
        if wet:
            kind = "bridge"
        elif de > 0.32 and "zipline" in spec["abilities"]:
            kind = "zipline"
        elif de > 0.22:
            kind = "climb"
        else:
            kind = "street"
        rs = Stream(seed, "routes", "width", e[0], e[1])
        width = r3(rs.uniform(2.2, 6.0)) if not rs.chance(0.07) else r3(rs.uniform(1.0, 1.4))
        routes.append({"id": f"rt:{e[0]}-{e[1]}", "a": e[0], "b": e[1], "kind": kind, "widthM": width, "tier": 0,
                       "railed": kind in ("bridge", "zipline"), "polyline": [list(a), list(b)],
                       "lengthM": r3(S.seg_len(a, b)), "users": ["player", "npc"], "anchor": e in forced})
    w["routes"] = routes


# --- Resources -------------------------------------------------------------------------------------
def _resources(w, spec, seed):
    table = RESOURCES_BY_GEOLOGY[spec["geology"]]
    extra = [(r, 1.0, 20) for r in spec.get("resources", []) if r not in [t[0] for t in table]]
    out = []
    for r in w["regions"]:
        st = Stream(seed, "resources", r["id"])
        for res, regen, cap in table + extra:
            if st.chance(0.55 if res in [t[0] for t in table] else 0.35):
                cx, cz = r["center"]
                out.append({"id": f"res:{r['id']}:{res}", "region": r["id"], "resource": res,
                            "pos": [r3(cx + st.uniform(-9, 9)), r3(cz + st.uniform(-9, 9))],
                            "regenPerDay": round(regen * 2.5, 3), "capacity": cap})
    w["resources"] = out


# --- History (events first, causes rationalised) ----------------------------------------------
def _history(w, spec, seed):
    st = Stream(seed, "history", "eras")
    tags, events, traces = set(), [], []
    setter = {}
    water_bias = 2.0 if spec["water"] in ("canals", "ocean", "underground") else 0.5
    weights = {"founding": 1.0, "boom": 1.0, "flood": water_bias, "outage": 1.2, "migration": 0.8, "feud": 0.7,
               "blight": 0.6 if spec["techLevel"] < 0.5 else 0.3, "expedition": 0.8, "reconcile": 1.5, "salvage_rush": 0.7}
    regs = w["regions"]
    n = 0
    for era in range(1, int(spec["historyDepth"]) + 1):
        count = 1 if era == 1 else st.randint(1, 3)
        for k in range(count):
            if era == 1 and k == 0:
                kind = "founding"
            else:
                kind = st.weighted(sorted(weights.items()))
            ev = HISTORY_EVENTS[kind]
            causes, rationalised = [], []
            for need in ev["requires"]:
                if need in setter:
                    causes.append(setter[need])
                else:
                    # Qud: the effect causes the cause. Record it, then set the tag.
                    rationalised.append(need)
                    tags.add(need)
            eid = f"ev{n:02d}"
            region = st.choice(regs)["id"]
            year = era * 100 + st.randint(0, 90)
            for t in ev["sets"]:
                tags.add(t)
                setter[t] = eid
            tr_ids = []
            for tk in ev["leaves"]:
                if st.chance(0.75):
                    tid = f"tr:{eid}:{tk}"
                    rr = next(r for r in regs if r["id"] == region)
                    traces.append({"id": tid, "kind": tk, "eventId": eid, "region": region, "year": year,
                                   "pos": [r3(rr["center"][0] + st.uniform(-10, 10)), r3(rr["center"][1] + st.uniform(-10, 10))]})
                    tr_ids.append(tid)
            events.append({"id": eid, "era": era, "year": year, "kind": kind, "domains": list(ev["domains"]),
                           "region": region, "causeIds": causes, "rationalised": rationalised, "traces": tr_ids,
                           "text": f"{kind.replace('_', ' ')} in {region} (era {era})"})
            n += 1
    events.sort(key=lambda e: (e["year"], e["id"]))
    w["history"] = events
    w["traces"] = traces
    w["historyTags"] = sorted(tags)


# --- Utilities ----------------------------------------------------------------------------------
def _utilities(w, spec, seed):
    st = Stream(seed, "utilities", "main")
    kinds = list(spec.get("utilities") or ["power", "water"])
    if spec["techLevel"] >= 0.55 and "signal" not in kinds:
        kinds.append("signal")
    steam = st.chance(STEAM_POWER_NEEDS_WATER_CHANCE)
    anchored = {u["kind"]: u for u in spec["anchors"].get("utilities", [])}
    broken_hint = "utility_broken" in w["historyTags"] or "flooded_once" in w["historyTags"]
    out = []
    for k in kinds:
        a = anchored.get(k)
        if a and a.get("region"):
            reg = next((r for r in w["regions"] if r["id"] == a["region"]), w["regions"][-1])
        else:
            reg = st.choice(w["regions"][1:] or w["regions"])
        needs = list(a["needs"]) if a and "needs" in a else list(UTILITIES[k]["needs"])
        if k == "power" and steam and "water" in kinds and not a:
            needs.append("water")
        status = a.get("status") if a else ("broken" if (broken_hint and st.chance(0.7)) or st.chance(0.25) else "online")
        cx, cz = reg["center"]
        uid = a.get("id") if a else f"util:{k}"
        sx, sz = BUILDING_SIZES[UTILITIES[k]["source"]]
        pos = [r3(cx + st.uniform(-6, 6)), r3(cz + st.uniform(-6, 6))]
        if a and a.get("footprint") is False:
            fp = None
        else:
            fp = {"id": f"bld:{uid}", "kind": UTILITIES[k]["source"], "region": reg["id"],
                  "rect": S.rect(pos[0], pos[1], sx, sz), "heightM": 8.0, "anchor": bool(a)}
            w["footprints"].append(fp)
        out.append({"id": uid, "kind": k, "source": UTILITIES[k]["source"], "region": reg["id"], "pos": pos,
                    "status": status, "needs": needs, "repairPart": UTILITIES[k]["repairPart"],
                    "anchor": bool(a), "footprint": fp["id"] if fp else None,
                    "restoredBy": a.get("restoredBy") if a else None})
    w["utilities"] = out


# --- Settlements and livelihoods ----------------------------------------------------------------
def _settlements(w, spec, seed):
    st = Stream(seed, "settlements", "sites")
    regs = w["regions"]
    res_by_region = {}
    for r in w["resources"]:
        res_by_region.setdefault(r["region"], set()).add(r["resource"])
    anchored = spec["anchors"].get("settlements", [])
    proposed = spec.get("sites", [])
    if anchored:
        sites = [next(r for r in regs if r["id"] == a["region"]) for a in anchored]
    elif proposed:
        sites = [next(r for r in regs if r["id"] == a["region"]) for a in proposed]
    else:
        count = max(1, min(5, round(len(regs) * (0.15 + 0.25 * spec["techLevel"]))))
        scored = sorted(regs, key=lambda r: (-(len(res_by_region.get(r["id"], ())) + (0.5 if not r["onWater"] else 0)
                                                + st.random() * 0.8), r["id"]))
        sites = []
        for r in scored:
            if len(sites) >= count:
                break
            if all(S.seg_len(r["center"], s["center"]) > 35 for s in sites):
                sites.append(r)
    util_kinds = {u["kind"] for u in w["utilities"]}
    all_res = set(x["resource"] for x in w["resources"])
    adj = {}
    for rt in w["routes"]:
        adj.setdefault(rt["a"], set()).add(rt["b"])
        adj.setdefault(rt["b"], set()).add(rt["a"])
    out = []
    for idx, reg in enumerate(sites):
        ss = Stream(seed, "settlements", reg["id"])
        a = anchored[idx] if idx < len(anchored) else {}
        p_site = proposed[idx] if (not anchored and idx < len(proposed)) else {}
        sid = a.get("id") or f"set:{reg['id']}"
        pop = int(a.get("population") or ss.randint(40, 220))
        near = set(res_by_region.get(reg["id"], ())) | set().union(*[res_by_region.get(n, set()) for n in adj.get(reg["id"], ())])
        occ = []
        for oid, o in sorted(OCCUPATIONS.items()):
            if o["kind"] == "extract" and o["resource"] in near:
                occ.append(oid)
        for oid, o in sorted(OCCUPATIONS.items()):
            if o["kind"] == "process":
                ins = set(o["inputs"])
                if ins and ins <= (all_res | {OCCUPATIONS[x]["output"] for x in occ}) and spec["techLevel"] >= 0.3 and ss.chance(0.6):
                    occ.append(oid)
        # Every settlement needs food and water from somewhere; add a producer if none is local.
        outputs = {OCCUPATIONS[x]["output"] for x in occ}
        if "water" not in outputs:
            if spec["water"] in ("canals", "underground", "ocean") and "water" in util_kinds:
                occ.append("pump_keeper")
            elif spec["water"] == "ice":
                occ.append("ice_cutter") if "ice_core" in near else occ.append("condenser_hand")
            else:
                occ.append("condenser_hand")
        if "food" not in {OCCUPATIONS[x]["output"] for x in occ} and ss.chance(0.7):
            occ.append("hydro_grower")
        if "signal" in util_kinds and idx == 0:
            occ.append("dock_hand")
        if "fuel" in outputs:
            occ.append("lamp_tender")
        occ = sorted(set(occ))
        workers = max(1, pop // (len(occ) + 1))
        occupations = [{"id": f"{sid}:{o}", "occupation": o, "workers": workers} for o in occ]
        # Buildings: one try per building around the site (validate + repair clean up overlaps).
        bld = []
        cx, cz = reg["center"]
        kinds = ["stall"] + [OCCUPATIONS[o]["machine"] for o in occ if OCCUPATIONS[o].get("machine")]
        kinds += ["house"] * max(1, pop // 60)
        for k, kind in enumerate(kinds):
            bx, bz = BUILDING_SIZES[kind]
            p = (cx + ss.uniform(-11, 11), cz + ss.uniform(-11, 11))
            fid = f"bld:{sid}:{kind}:{k}"
            fp = {"id": fid, "kind": kind, "region": reg["id"], "settlement": sid,
                  "rect": S.rect(r3(p[0]), r3(p[1]), bx, bz), "heightM": 4.0, "anchor": False}
            w["footprints"].append(fp)
            bld.append(fid)
        out.append({"id": sid, "name": a.get("name") or p_site.get("name") or f"{_name(ss)} {ss.choice(['Hold', 'Landing', 'Row', 'Reach', 'Works', 'Ward'])}",
                    "region": reg["id"], "pos": list(reg["center"]), "population": pop, "floorPopulation": max(10, pop // 4),
                    "occupations": occupations, "buildings": bld, "anchor": bool(a)})
    w["settlements"] = out


def _route_path(w, a: str, b: str):
    """Shortest route path between two regions (Dijkstra by length), as a list of route ids."""
    adj = {}
    for rt in w["routes"]:
        adj.setdefault(rt["a"], []).append((rt["b"], rt))
        adj.setdefault(rt["b"], []).append((rt["a"], rt))
    dist, prev = {a: 0.0}, {}
    todo = [(0.0, a)]
    import heapq
    while todo:
        d, u = heapq.heappop(todo)
        if u == b:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, rt in sorted(adj.get(u, []), key=lambda x: x[1]["id"]):
            nd = d + rt["lengthM"]
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = (u, rt["id"])
                heapq.heappush(todo, (nd, v))
    if b not in dist:
        return None
    path, cur = [], b
    while cur != a:
        u, rid = prev[cur]
        path.append(rid)
        cur = u
    return list(reversed(path))


def _trade(w, spec, seed):
    prod = {}
    for s in w["settlements"]:
        prod[s["id"]] = {OCCUPATIONS[o["occupation"]]["output"] for o in s["occupations"]}
    links = []
    st = Stream(seed, "settlements", "trade")
    ss = w["settlements"]
    for i, a in enumerate(ss):
        for b in ss[i + 1:]:
            for good in sorted((prod[a["id"]] - prod[b["id"]]) | (prod[b["id"]] - prod[a["id"]])):
                if good in ("trade_capacity", "safety"):
                    continue
                src, dst = (a, b) if good in prod[a["id"]] else (b, a)
                path = _route_path(w, src["region"], dst["region"])
                if path is None or not st.chance(0.8):
                    continue
                links.append({"id": f"trade:{src['id']}>{dst['id']}:{good}", "from": src["id"], "to": dst["id"],
                              "good": good, "capacityPerDay": r3(st.uniform(2, 8)), "routes": path})
    w["trade"] = links
    for rt in w["routes"]:
        if any(rt["id"] in t["routes"] for t in links):
            if "cart" not in rt["users"]:
                rt["users"].append("cart")


# --- Species and encounters --------------------------------------------------------------------
def _species(w, spec, seed):
    if spec.get("speciesPalette"):
        w["species"] = [dict(s, anchor=True) for s in spec["speciesPalette"]]
        return
    st = Stream(seed, "species", "palette")
    biomes = {r["biome"] for r in w["regions"]}
    plans = [p for p, d in sorted(BODY_PLANS.items()) if biomes & set(d["habitats"])] or sorted(BODY_PLANS)
    out = []
    for k in range(st.randint(2, 4)):
        plan = st.choice(plans)
        temper = st.weighted([("ambient", 3.0), ("territorial", 1.2), ("hostile", 0.4 + 0.15 * spec["chapter"])])
        out.append({"id": f"sp:{w['worldId']}:{k}", "name": _name(st) + " " + plan, "bodyPlan": plan,
                    "habitats": sorted(set(BODY_PLANS[plan]["habitats"]) & biomes) or BODY_PLANS[plan]["habitats"][:1],
                    "temperament": temper, "radiusM": BODY_PLANS[plan]["radius"],
                    "dodgesAim": temper == "ambient", "earthAnimal": False})
    w["species"] = out


def _encounters(w, spec, seed):
    out = []
    if w["grid"]["mode"] == "import":
        for z in w["zones"]:
            out.append({"id": z["id"], "species": z.get("kind"), "region": None, "pos": z["pos"], "radiusM": z["radiusM"],
                        "count": z["count"], "hostile": bool(z.get("hostile")), "ambient": False, "anchor": True})
        w["encounters"] = out
        return
    for sp in w["species"]:
        st = Stream(seed, "encounters", sp["id"])
        homes = [r for r in w["regions"] if r["biome"] in sp.get("habitats", [])] or w["regions"]
        for k in range(st.randint(1, 2)):
            r = st.choice(homes)
            out.append({"id": f"enc:{sp['id']}:{k}", "species": sp["id"], "region": r["id"],
                        "pos": [r3(r["center"][0] + st.uniform(-8, 8)), r3(r["center"][1] + st.uniform(-8, 8))],
                        "radiusM": r3(st.uniform(3, 7)), "count": st.randint(2, 6),
                        "hostile": sp.get("temperament") == "hostile", "ambient": sp.get("temperament") == "ambient"})
    w["encounters"] = out
    for e in out:
        w["zones"].append({"id": e["id"], "pos": e["pos"], "radiusM": e["radiusM"], "count": e["count"],
                           "hostile": e["hostile"], "anchor": False, "kind": e["species"]})


# --- Identity and landmarks ---------------------------------------------------------------------
def _identity(w, spec, seed):
    st = Stream(seed, "identity", "main")
    idn = dict(spec["identity"])
    arch = ARCHETYPES[spec["archetype"]]
    idn.setdefault("landmark", st.choice(arch["landmarks"]))
    idn.setdefault("sky", st.choice(SKIES if spec["sky"] != "none" else ["cavern_glow", "starless_black"]))
    idn.setdefault("palette", st.choice(PALETTES))
    idn.setdefault("soundBed", st.choice(SOUND_BEDS))
    idn.setdefault("signatureVerb", st.choice(SIGNATURE_VERBS))
    w["identity"] = idn
    lm_anchor = spec["anchors"].get("landmark")
    if w["grid"]["mode"] == "import":
        main = next((f for f in w["footprints"] if f["kind"] == "landmark"), None)
        w["landmarks"] = [{"id": f["id"], "kind": f["id"].split(":", 1)[1], "region": f["region"],
                           "pos": [f["rect"]["cx"], f["rect"]["cz"]], "heightM": f["heightM"], "anchor": True,
                           "main": f is main} for f in w["footprints"] if f["kind"] == "landmark"]
        return
    elev = w["_elev"]
    regs = sorted(w["regions"][1:] or w["regions"], key=lambda r: (-r["elevation"], r["id"]))
    target = next((r for r in w["regions"] if lm_anchor and r["id"] == lm_anchor.get("region")), None)
    if target is None:
        target = regs[0] if st.chance(0.8) else st.choice(regs)
    h = float(lm_anchor.get("heightM")) if lm_anchor and lm_anchor.get("heightM") else r3(st.uniform(18, 70))
    lms = [{"id": f"lm:{idn['landmark']}", "kind": idn["landmark"], "region": target["id"],
            "pos": list(target["center"]), "heightM": h, "anchor": bool(lm_anchor), "main": True}]
    for k in range(st.randint(1, 3)):
        r = st.choice(w["regions"])
        lms.append({"id": f"lm:minor{k}", "kind": st.choice(arch["landmarks"]), "region": r["id"],
                    "pos": [r3(r["center"][0] + st.uniform(-10, 10)), r3(r["center"][1] + st.uniform(-10, 10))],
                    "heightM": r3(st.uniform(6, 20)), "anchor": False, "main": False})
    for lm in lms:
        size = 6.0 if lm["main"] else 3.0
        w["footprints"].append({"id": lm["id"], "kind": "landmark", "region": lm["region"],
                                "rect": S.rect(lm["pos"][0], lm["pos"][1], size, size), "heightM": lm["heightM"],
                                "anchor": lm["anchor"]})
    w["landmarks"] = lms


def terrain_height(w, p) -> float:
    elev = w.get("_elev")
    if not elev:
        return 0.0
    i = int(min(GRID - 1, max(0, p[0] / CELL_M + GRID / 2)))
    j = int(min(GRID - 1, max(0, p[1] / CELL_M + GRID / 2)))
    return elev[(i, j)] * 40.0


# --- Discoveries --------------------------------------------------------------------------------
def _discoveries(w, spec, seed):
    st = Stream(seed, "discoveries", "main")
    regs = w["regions"]
    sources = [("trace", t) for t in w["traces"]] + [("landmark", l) for l in w["landmarks"] if not l["main"]]
    want = max(3, len(regs) // 2)
    out = []
    for k in range(want):
        ds = Stream(seed, "discoveries", k)
        if sources and ds.chance(0.7):
            kind, src = ds.choice(sources)
            region = src["region"]
            pos = list(src["pos"])
            origin = src["id"]
        else:
            r = ds.choice(regs)
            region, pos, origin = r["id"], [r3(r["center"][0] + ds.uniform(-11, 11)), r3(r["center"][1] + ds.uniform(-11, 11))], None
        thread = ds.choice(["water", "people", "industry", "ecology", "discovery", "settlement"])
        clues = []
        n_clues = ds.randint(2, 4)
        for c in range(n_clues):
            cr = ds.choice(regs)
            clues.append({"id": f"disc{k:02d}:clue{c}", "source": ds.choice(CLUE_SOURCES), "region": cr["id"],
                          "pos": [r3(cr["center"][0] + ds.uniform(-10, 10)), r3(cr["center"][1] + ds.uniform(-10, 10))]})
        out.append({"id": f"disc{k:02d}", "curiosity": f"why {thread} {DISCOVERY_PAYOFFS[k % len(DISCOVERY_PAYOFFS)].split('_')[0]}?",
                    "thread": thread, "origin": origin,
                    "payoff": {"region": region, "pos": pos, "kind": ds.choice(DISCOVERY_PAYOFFS), "changesObject": True},
                    "clues": clues, "earliestChapter": spec["chapter"]})
    w["discoveries"] = out


# --- Jobs, markers and consequences -------------------------------------------------------------
def _jobs(w, spec, seed):
    markers, jobs = [], []
    for m in spec["anchors"].get("markers", []):
        mm = dict(m, anchor=True)
        if "pos" not in mm:
            hero = next((f for f in w["footprints"] if f.get("marker") == m["id"]), None)
            reg = next((r for r in w["regions"] if r["id"] == m.get("region")), None)
            mm["derivedPos"] = [hero["rect"]["cx"], hero["rect"]["cz"]] if hero else (list(reg["center"]) if reg else None)
        markers.append(mm)
    for j in spec["anchors"].get("jobs", []):
        jobs.append(dict(j, anchor=True))
    have = {m["id"] for m in markers}
    st = Stream(seed, "jobs", "main")
    for u in w["utilities"]:
        if u["status"] != "broken" or u["anchor"]:
            continue
        mid = f"{u['id'].replace(':', '_')}_panel"
        if mid not in have:
            markers.append({"id": mid, "region": u["region"], "pos": list(u["pos"]), "anchor": False})
            have.add(mid)
        n = st.randint(2, 4)
        jobs.append({"jobId": f"job_restore_{u['kind']}", "title": f"Restore the {u['kind']} {u['source'].replace('_', ' ')}",
                     "steps": [{"verb": "GoToMarker", "markerId": mid},
                               {"verb": "Collect", "itemId": u["repairPart"], "count": n},
                               {"verb": "Deliver", "socketId": f"{u['id']}:socket", "itemId": u["repairPart"], "count": n}],
                     "reward": [{"resourceId": "credits", "amount": 40 + 20 * n}],
                     "completionFlag": f"{w['worldId']}_{u['kind'].upper()}_RESTORED", "restores": u["id"], "anchor": False})
    hostile = [e for e in w["encounters"] if e["hostile"]]
    if hostile and w["grid"]["mode"] != "import":
        e = hostile[0]
        jobs.append({"jobId": f"job_clear_{e['region']}", "title": f"Clear the nest in {e['region']}",
                     "steps": [{"verb": "DisableDrones", "count": min(5, e["count"])}],
                     "reward": [{"resourceId": "credits", "amount": 50}], "completionFlag": f"{w['worldId']}_NEST_CLEARED",
                     "anchor": False})
    # Parts caches: a restore job needs parts. Only placed where a parts source exists or by chance,
    # so some raw worlds genuinely lack them (impossible_dependency) until repair adds a cache.
    has_parts_source = any(r["resource"] == "parts" for r in w["resources"]) or any(
        o["occupation"] in ("fabricator", "parts_salvor") for s in w["settlements"] for o in s["occupations"])
    w["caches"] = []
    if any(j.get("restores") for j in jobs) and (has_parts_source or st.chance(0.6)):
        r = st.choice(w["regions"])
        w["caches"].append({"id": "cache:parts0", "itemId": "parts", "count": 6, "region": r["id"],
                            "pos": [r3(r["center"][0] + st.uniform(-8, 8)), r3(r["center"][1] + st.uniform(-8, 8))]})
    w["markers"] = markers
    w["jobs"] = jobs


def _consequences(w, spec):
    out = []
    for j in w["jobs"]:
        if not j.get("restores"):
            continue
        u = next(x for x in w["utilities"] if x["id"] == j["restores"])
        served = [s for s in w["settlements"]]
        vis = []
        for s in served:
            for o in s["occupations"]:
                if OCCUPATIONS[o["occupation"]].get("utility") == u["kind"]:
                    vis.append(f"{s['name']}: {o['occupation'].replace('_', ' ')} back at work")
        vis.append(f"{u['source'].replace('_', ' ')} lit and humming")
        out.append({"id": f"cq:{j['jobId']}", "trigger": {"flag": j["completionFlag"]},
                    "effects": [{"target": u["id"], "field": "status", "op": "set", "value": "online"}],
                    "visibleChanges": vis})
    for u in w["utilities"]:
        if not u.get("restoredBy"):
            continue
        vis = [f"{s['name']}: {o['occupation'].replace('_', ' ')} back at work" for s in w["settlements"] for o in s["occupations"]
               if OCCUPATIONS[o["occupation"]].get("utility") == u["kind"]]
        vis.append(f"{u['id']} online")
        out.append({"id": f"cq:{u['id']}:{u['restoredBy']}", "trigger": {"flag": u["restoredBy"]},
                    "effects": [{"target": u["id"], "field": "status", "op": "set", "value": "online"}],
                    "visibleChanges": vis, "anchor": False})
    for link in spec.get("universeLinks", []):
        out.append({"id": f"cq:link:{link['id']}", "trigger": {"flag": link["triggerFlag"]},
                    "effects": [{"target": f"universe:{link['toWorld']}", "field": f"import:{link['good']}",
                                 "op": "add", "value": link["ratePerDay"]}],
                    "visibleChanges": [link.get("visible", f"{link['good']} reaches {link['toWorld']}")]})
    w["consequences"] = out


def _agents(w, spec, seed):
    out = []
    by_route = {r["id"]: r for r in w["routes"]}
    for t in w["trade"]:
        st = Stream(seed, "agents", t["id"])
        pts = []
        cur = next(s for s in w["settlements"] if s["id"] == t["from"])["region"]
        for rid in t["routes"]:
            rt = by_route[rid]
            seq = rt["polyline"] if rt["a"] == cur else list(reversed(rt["polyline"]))
            pts.extend(seq if not pts else seq[1:])
            cur = rt["b"] if rt["a"] == cur else rt["a"]
        if len(pts) >= 2:
            out.append({"id": f"cart:{t['id']}", "class": "cart", "path": pts, "speedMps": 1.5,
                        "startS": r3(st.uniform(0, 30)), "loop": True})
    fp = {f["id"]: f for f in w["footprints"]}
    for s in w["settlements"]:
        st = Stream(seed, "agents", s["id"])
        houses = [b for b in s["buildings"] if ":house:" in b]
        works = [b for b in s["buildings"] if ":house:" not in b]
        for k in range(min(2, len(houses))):
            h, wk = fp[houses[k]], fp[st.choice(works)] if works else None
            if wk is None:
                continue
            out.append({"id": f"npc:{s['id']}:{k}", "class": "npc", "path": [[h["rect"]["cx"], h["rect"]["cz"]],
                                                                            [wk["rect"]["cx"], wk["rect"]["cz"]]],
                        "speedMps": 1.2, "startS": r3(st.uniform(0, 20)), "loop": False,
                        "allowInside": [h["id"], wk["id"]]})
    w["agents"] = out


def _ambient_props(w, spec, seed):
    """Optional subsystem used by the determinism test: must not shift any other layer."""
    out = []
    for r in w["regions"]:
        st = Stream(seed, "ambient_props", r["id"])
        out.append({"id": f"prop:{r['id']}", "region": r["id"], "kind": st.choice(["lamp", "bench", "planter"])})
    w["ambientProps"] = out


def _mark_proposals(w):
    for key in ("routes", "resources", "utilities", "settlements", "trade", "species", "encounters", "landmarks",
                "discoveries", "jobs", "markers", "consequences", "traces", "history", "agents", "caches"):
        for x in w.get(key, []):
            if not x.get("anchor"):
                x["proposal"] = True
    w["notes"].append("canon reference: every non-anchored record is a PROPOSAL, not canon")


def finalize(w: dict) -> dict:
    """Drop internal fields; return a JSON-safe copy."""
    out = {k: v for k, v in w.items() if not k.startswith("_")}
    return json.loads(json.dumps(out, sort_keys=True))
