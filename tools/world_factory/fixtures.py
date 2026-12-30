"""Intentionally broken fixtures: each injects one realistic defect into a clean baseline world, and says
which finding must appear and whether repair must clear it. Original and synthetic; no canon is edited
(F17 mutates an in-memory copy of the imported W001 reference, never the worldspec file).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from . import save as SV
from . import simulate as SIM
from .batch import allocate_identities, build, synthetic_specs
from .generate import finalize, generate
from .repair import repair
from .spatial import rect
from .spec import load_spec
from .validate import check_repetition, validate

BASE_SPEC = {"schema": "ziptide.world_spec/1", "worldId": "FX00", "name": "Fixture baseline", "canonStatus": "synthetic_test",
             "chapter": 2, "archetype": "toxic_marsh", "size": 9, "historyDepth": 3, "abilities": ["walk", "bridge"]}
BASE_SEED = 4242


def baseline():
    w, raw, final, log = build(BASE_SPEC, BASE_SEED)
    return w


def _first(seq, pred=lambda x: True):
    return next(x for x in sorted(seq, key=lambda x: x.get("id") or x.get("jobId")) if pred(x))


def m_overlap(w):
    bs = sorted([f for f in w["footprints"] if f["id"].startswith("bld:set:")], key=lambda f: f["id"])
    a, b = bs[0], bs[1]
    b["rect"] = rect(a["rect"]["cx"] + 1.0, a["rect"]["cz"] + 0.5, b["rect"]["sx"], b["rect"]["sz"])


def m_narrow(w):
    _first(w["routes"])["widthM"] = 0.8


def m_hazard(w):
    rt = _first(w["routes"], lambda r: r["kind"] == "street")
    a, b = rt["polyline"][0], rt["polyline"][-1]
    w["hazards"].append({"id": "fx:acid_spill", "kind": "toxic_water", "rect": rect((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 6, 6)})


def m_island(w):
    spawn = w["spawn"]["region"]
    target = sorted(r["id"] for r in w["regions"] if r["id"] != spawn)[-1]
    w["routes"] = [r for r in w["routes"] if target not in (r["a"], r["b"])]
    w["discoveries"][0]["payoff"]["region"] = target


def m_missing_parts(w):
    w["caches"] = []
    w["resources"] = [r for r in w["resources"] if r["resource"] != "fx_alloy"]
    w["jobs"].append({"jobId": "fx_job_collect", "title": "Collect alloy", "steps": [{"verb": "Collect", "itemId": "fx_alloy", "count": 3}],
                      "reward": [], "completionFlag": "FX_ALLOY"})


def m_missing_marker(w):
    w["jobs"].append({"jobId": "fx_job_goto", "title": "Report in", "steps": [{"verb": "GoToMarker", "markerId": "fx_missing_marker"}],
                      "reward": [], "completionFlag": "FX_GOTO"})


def m_cycle(w):
    kinds = {u["kind"]: u for u in w["utilities"]}
    for k, need in (("power", "water"), ("water", "power")):
        if k not in kinds:
            w["utilities"].append({"id": f"util:{k}", "kind": k, "source": "x", "region": w["regions"][1]["id"],
                                   "pos": list(w["regions"][1]["center"]), "status": "broken", "needs": [], "repairPart": "parts",
                                   "anchor": False, "footprint": None})
    for u in w["utilities"]:
        if u["kind"] == "power":
            u["needs"], u["status"] = ["water"], "broken"
            u.pop("bootstrap", None)
        if u["kind"] == "water":
            u["needs"], u["status"] = ["power"], "broken"
            u.pop("bootstrap", None)


def m_starve(w):
    s = sorted(w["settlements"], key=lambda s: s["id"])[0]
    s["occupations"] = [o for o in s["occupations"] if o["occupation"] not in ("pump_keeper", "condenser_hand", "ice_cutter")]
    w["trade"] = [t for t in w["trade"] if not (t["to"] == s["id"] and t["good"] == "water")]
    for other in w["settlements"]:
        if other["id"] != s["id"]:
            other["occupations"] = [o for o in other["occupations"] if o["occupation"] not in ("pump_keeper", "condenser_hand", "ice_cutter")]


def m_time_travel(w):
    h = sorted(w["history"], key=lambda e: e["year"])
    h[0]["causeIds"] = [h[-1]["id"]]


def m_empty_region(w):
    r0 = w["regions"][0]
    w["regions"].append({"id": "RFX", "name": "Empty Reach", "center": [r0["center"][0] + 40, r0["center"][1] + 40],
                         "rect": rect(r0["center"][0] + 40, r0["center"][1] + 40, 26, 26), "elevation": 0.5,
                         "biome": r0["biome"], "anchor": False, "onWater": False})
    w["routes"].append({"id": "rt:fx-empty", "a": r0["id"], "b": "RFX", "kind": "street", "widthM": 4.0, "tier": 0,
                        "railed": False, "polyline": [list(r0["center"]), [r0["center"][0] + 40, r0["center"][1] + 40]],
                        "lengthM": 56.57, "users": ["player", "npc"], "anchor": False})


def m_one_clue(w):
    w["discoveries"][0]["clues"] = w["discoveries"][0]["clues"][:1]


def m_hostile_spawn(w):
    w["zones"].append({"id": "fx:nest", "pos": list(w["spawn"]["pos"]), "radiusM": 4, "count": 4, "hostile": True, "anchor": False})


def m_npc_through(w):
    fp = sorted([f for f in w["footprints"] if f["id"].startswith("bld:set:")], key=lambda f: f["id"])[0]
    c = (fp["rect"]["cx"], fp["rect"]["cz"])
    w["agents"].append({"id": "npc:fx:walker", "class": "npc", "path": [[c[0] - 15, c[1]], [c[0] + 15, c[1]]],
                        "speedMps": 1.2, "startS": 0.0, "loop": False, "allowInside": []})


def m_head_on(w):
    rt = _first(w["routes"])
    a, b = rt["polyline"][0], rt["polyline"][-1]
    w["agents"].append({"id": "cart:fx:east", "class": "cart", "path": [list(a), list(b)], "speedMps": 1.5, "startS": 0.0, "loop": False})
    w["agents"].append({"id": "cart:fx:west", "class": "cart", "path": [list(b), list(a)], "speedMps": 1.5, "startS": 0.0, "loop": False})


def m_hidden_landmark(w):
    main = next(l for l in w["landmarks"] if l.get("main"))
    main["heightM"] = 1.0
    for f in w["footprints"]:
        if f["id"] == main["id"]:
            f["heightM"] = 1.0
    sp = w["spawn"]["pos"]
    far = max(w["regions"], key=lambda r: ((r["center"][0] - sp[0]) ** 2 + (r["center"][1] - sp[1]) ** 2, r["id"]))
    main["pos"] = list(far["center"])


def m_forbidden(w):
    w["traces"][0]["kind"] = "mural of the relay_true_nature"


FIXTURES = [
    ("F01_footprint_overlap", m_overlap, ["footprint_overlap"], [], "two workshop footprints share floor"),
    ("F02_route_too_narrow", m_narrow, ["route_clearance"], [], "a 0.8 m route a cart and a person must share"),
    ("F03_unrailed_hazard_crossing", m_hazard, ["route_crosses_hazard_unrailed"], [], "a street slab crosses a new acid spill"),
    ("F04_unreachable_discovery", m_island, ["unreachable_objective"], [], "every route to a discovery's region removed"),
    ("F05_missing_item_source", m_missing_parts, ["impossible_dependency"], [], "a job collects an item nothing provides"),
    ("F06_missing_marker", m_missing_marker, ["impossible_dependency"], [], "GoToMarker to a marker nobody plants (the repo's JOB_MARKER_MISSING class)"),
    ("F07_restoration_cycle", m_cycle, ["dependency_cycle"], [], "power needs water and water needs power, both broken"),
    ("F08_no_water_anywhere", m_starve, ["disconnected_economy"], [], "no settlement can get water"),
    ("F09_effect_before_cause", m_time_travel, ["contradictory_event"], [], "the founding event is caused by the last event"),
    ("F10_empty_region", m_empty_region, ["stale_region"], [], "a reachable region with nothing in it"),
    ("F11_one_clue", m_one_clue, ["clue_shortage"], [], "a curiosity with a single clue"),
    ("F12_nest_on_spawn", m_hostile_spawn, ["hostile_near_spawn"], [], "a hostile nest on the landing point"),
    ("F13_npc_walks_through_wall", m_npc_through, ["swept_collision"], [], "an NPC route straight through a building"),
    ("F14_carts_head_on", m_head_on, ["moving_conflict"], [], "two carts meet head-on on one slab at the same moment"),
    ("F15_hidden_landmark", m_hidden_landmark, ["landmark_not_visible"], [], "the main landmark is 1 m tall at the far edge"),
    ("F16_campaign_thread_leak", m_forbidden, ["canon_violation"], ["canon_violation"], "generated text names a campaign thread; repair must refuse"),
]


def run_fixture(fid):
    meta = next(f for f in FIXTURES if f[0] == fid)
    _, mut, expect_raw, expect_after, desc = meta
    w = baseline()
    w["_anchorSnapshot"] = {}
    mut(w)
    raw = validate(w, BASE_SPEC)
    log = repair(w, BASE_SPEC)
    final = validate(w, BASE_SPEC)
    raw_codes = {f["code"] for f in raw if f["severity"] != "info"}
    final_codes = {f["code"] for f in final if f["severity"] != "info"}
    ok = set(expect_raw) <= raw_codes and set(expect_after) <= final_codes and not (set(expect_raw) - set(expect_after)) & final_codes
    return {"id": fid, "description": desc, "expectRaw": expect_raw, "expectAfterRepair": expect_after,
            "rawCodes": sorted(raw_codes), "finalCodes": sorted(final_codes), "repairs": [r["repair"] for r in log], "ok": ok}


def run_canon_fixture(repo_root):
    """F17: move an imported, pinned W001 hero building in memory; the canon guard must report it and
    repair must leave it alone."""
    spec = load_spec(Path(repo_root) / "docs/production/world_factory/specs/W001_toxic_venice.reference.json")
    w = generate(spec, 65, repo_root)
    w["_anchorSnapshot"] = {f["id"]: dict(f["rect"]) for f in w["footprints"] if f.get("pinned")}
    hero = next(f for f in w["footprints"] if f["id"] == "hero:DispatchHall")
    hero["rect"] = dict(hero["rect"], cx=hero["rect"]["cx"] + 5)
    repair(w, spec)
    final = validate(w, spec)
    hit = [f for f in final if f["code"] == "canon_violation" and "hero:DispatchHall" in f["subjects"]]
    return {"id": "F17_pinned_canon_moved", "description": "an imported W001 hero building moved in memory",
            "expectAfterRepair": ["canon_violation"], "finalCodes": sorted({f["code"] for f in final if f["severity"] != "info"}),
            "stillMoved": next(f for f in w["footprints"] if f["id"] == "hero:DispatchHall")["rect"]["cx"] != w["_anchorSnapshot"]["hero:DispatchHall"]["cx"],
            "ok": bool(hit)}


def run_save_fixture():
    """F18: a v1 save written before a world change still loads; a delta for a vanished id is orphaned."""
    w = baseline()
    st = SIM.advance(w, SIM.init_state(w), 10)
    v1 = {"schema": "ziptide.world_save/1", "worldId": w["worldId"], "seed": w["seed"], "specHash": w["specHash"],
          "generatorVersion": "0.9.0", "day": st["day"],
          "playerDeltas": [{"id": w["settlements"][0]["id"], "field": "playerNote", "value": "fixed the pump"},
                           {"id": "set:R99_removed", "field": "playerNote", "value": "gone"}],
          "sim": json.loads(json.dumps(st))}
    for s in v1["sim"]["settlements"].values():
        s.pop("memory", None)
    loaded, sim, log = SV.load(v1, finalize(w))
    ok = (loaded["settlements"][0].get("playerNote") == "fixed the pump" and len(loaded["_orphans"]) == 1
          and any("migrated v1 -> v2" in l for l in log) and all("memory" in s for s in sim["settlements"].values()))
    return {"id": "F18_save_v1_with_orphan", "description": "a v1 save with one delta for a removed entity", "log": log, "ok": ok}


def run_repetition_fixture():
    """F19: two worlds with the same identity are flagged; the allocator separates them."""
    specs = [dict(BASE_SPEC, worldId="FXA"), dict(BASE_SPEC, worldId="FXB")]
    ws = [build(s, BASE_SEED)[0] for s in specs]
    before = check_repetition(ws)["pairsAtOrAboveThreshold"]
    alloc = allocate_identities(specs)
    ws2 = [build(s, BASE_SEED)[0] for s in alloc]
    after = check_repetition(ws2)["pairsAtOrAboveThreshold"]
    return {"id": "F19_twin_worlds", "description": "same spec and seed twice", "pairsBefore": before, "pairsAfter": after,
            "ok": before == 1 and after == 0}


def selftest(repo_root=None):
    out = [run_fixture(f[0]) for f in FIXTURES]
    if repo_root:
        out.append(run_canon_fixture(repo_root))
    out.append(run_save_fixture())
    out.append(run_repetition_fixture())
    return out
