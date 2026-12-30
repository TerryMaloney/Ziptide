"""Saves store the seed, the spec hash, content versions and the player's deltas, never the generated
world. Loading regenerates the world and replays deltas by stable id. Migrations are a chain of pure
functions (v1 -> v2 -> v3). A delta whose target no longer exists is moved to `orphans` and reported,
never silently dropped.

v1  {schema: ziptide.world_save/1, worldId, seed, specHash, generatorVersion, day, playerDeltas, sim}
v2  renames playerDeltas -> deltas and adds `source` per delta; adds per-settlement memory to sim
v3  adds contentVersions (per subsystem) and orphans
"""

from __future__ import annotations

import copy

from . import GENERATOR_VERSION, SUBSYSTEM_VERSIONS

CURRENT = 3


def make_save(world: dict, state: dict, deltas: list[dict]) -> dict:
    return {"schema": "ziptide.world_save/3", "worldId": world["worldId"], "seed": world["seed"],
            "specHash": world["specHash"], "generatorVersion": GENERATOR_VERSION,
            "contentVersions": dict(world.get("contentVersions", SUBSYSTEM_VERSIONS)),
            "day": state["day"], "deltas": copy.deepcopy(deltas), "orphans": [], "sim": copy.deepcopy(state)}


def _v1_to_v2(s: dict) -> dict:
    s = copy.deepcopy(s)
    s["schema"] = "ziptide.world_save/2"
    s["deltas"] = [dict(d, source=d.get("source", "player")) for d in s.pop("playerDeltas", [])]
    for st in s.get("sim", {}).get("settlements", {}).values():
        st.setdefault("memory", [])
    return s


def _v2_to_v3(s: dict) -> dict:
    s = copy.deepcopy(s)
    s["schema"] = "ziptide.world_save/3"
    s.setdefault("contentVersions", {k: 1 for k in SUBSYSTEM_VERSIONS})
    s.setdefault("orphans", [])
    return s


MIGRATIONS = {1: _v1_to_v2, 2: _v2_to_v3}


def version_of(save: dict) -> int:
    return int(save["schema"].rsplit("/", 1)[1])


def migrate(save: dict) -> tuple[dict, list[str]]:
    log = []
    v = version_of(save)
    if v > CURRENT:
        raise ValueError(f"save version {v} is newer than this build ({CURRENT}); refusing to downgrade")
    while v < CURRENT:
        save = MIGRATIONS[v](save)
        log.append(f"migrated v{v} -> v{v + 1}")
        v += 1
    return save, log


def entity_index(world: dict) -> dict:
    idx = {}
    for key in ("regions", "routes", "resources", "utilities", "settlements", "markers", "discoveries",
                "landmarks", "encounters", "caches", "traces"):
        for x in world.get(key, []):
            idx[x.get("id") or x.get("jobId")] = (key, x)
    for j in world.get("jobs", []):
        idx[j["jobId"]] = ("jobs", j)
    return idx


def load(save: dict, world: dict) -> tuple[dict, dict, list[str]]:
    """Return (world_with_deltas, sim_state, log). The caller regenerated `world` from seed + spec."""
    save, log = migrate(save)
    if save["worldId"] != world["worldId"] or save["seed"] != world["seed"]:
        raise ValueError("save does not belong to this world/seed")
    if save["specHash"] != world["specHash"]:
        log.append("spec changed since this save: deltas replayed by stable id; check orphans")
    for k, v in save.get("contentVersions", {}).items():
        if world["contentVersions"].get(k) != v:
            log.append(f"subsystem {k} changed v{v} -> v{world['contentVersions'].get(k)}: its layer was regenerated")
    w = copy.deepcopy(world)
    idx = entity_index(w)
    orphans = list(save.get("orphans", []))
    for d in save.get("deltas", []):
        hit = idx.get(d["id"])
        if hit is None:
            orphans.append(d)
            log.append(f"orphaned delta for missing id {d['id']}")
            continue
        hit[1][d["field"]] = d["value"]
    sim = copy.deepcopy(save["sim"])
    # Sim entries for entities that vanished are dropped into orphans too; new entities start fresh.
    for key, coll in (("settlements", "settlements"), ("utilities", "utilities")):
        live = {x["id"] for x in w[coll]}
        for sid in sorted(set(sim.get(key, {})) - live):
            orphans.append({"id": sid, "field": f"sim.{key}", "value": sim[key].pop(sid)})
            log.append(f"orphaned sim state for missing {key[:-1]} {sid}")
    w["_orphans"] = orphans
    return w, sim, log
