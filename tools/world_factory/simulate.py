"""Bounded, hierarchical, deterministic simulation of settlements, trade, utilities and wildlife.

Distance tiers (only the last two run here; near is Unity's job):
  near     the player's region, real time, full agents (Unity, not this prototype)
  mid      other regions of the current world, aggregate per hour (Unity, same rules as below)
  far      other visited worlds, one aggregate tick per in-game day, only when the player arrives
  dormant  never-visited worlds: nothing runs; on first arrival the world is generated from its seed
           and caught up from day 0 (Sunshine-Hill and Badler's perceptual-simulation idea [LU14]:
           only produce what a player could check)

Determinism: every random roll is keyed by (seed, absolute day, subject), never by step count, so
daily stepping composes: advance(advance(s, a), b) == advance(s, a + b). Long absences use 7-day macro
steps then 14 daily steps; that path is deterministic but approximate, and the tests bound the error.

Bounds (lessons from Ultima Online's drained resource pool [LU7] and Oblivion's NPCs that broke
quests [LU8]): every resource regenerates, every species has a floor, every settlement has a
population floor, the simulation never writes campaign flags and never changes a locked entity.
"""

from __future__ import annotations

import copy
import math

from .rng import Stream
from .tables import CONSUMPTION_PER_100, ESSENTIALS, OCCUPATIONS

DAILY_LIMIT = 60
MACRO_DAYS = 7
TAIL_DAILY = 14
EVENT_RING = 64
MEMORY_RING = 8


def _served(world) -> dict:
    """Which settlements each utility reaches through the route graph (any route kind)."""
    adj = {}
    for rt in world["routes"]:
        adj.setdefault(rt["a"], set()).add(rt["b"])
        adj.setdefault(rt["b"], set()).add(rt["a"])
    out = {}
    for u in world["utilities"]:
        seen, todo = {u["region"]}, [u["region"]]
        while todo:
            x = todo.pop()
            for y in adj.get(x, ()):
                if y not in seen:
                    seen.add(y)
                    todo.append(y)
        out[u["id"]] = sorted(s["id"] for s in world["settlements"] if s["region"] in seen)
    return out


def _near_regions(world) -> dict:
    adj = {}
    for rt in world["routes"]:
        adj.setdefault(rt["a"], set()).add(rt["b"])
        adj.setdefault(rt["b"], set()).add(rt["a"])
    return {r["id"]: sorted({r["id"]} | adj.get(r["id"], set())) for r in world["regions"]}


def init_state(world) -> dict:
    st = {"schema": "ziptide.sim_state/1", "day": 0, "settlements": {}, "utilities": {}, "resources": {},
          "species": {}, "flags": [], "events": [], "eventCount": 0, "imports": {}, "ops": 0}
    for s in world["settlements"]:
        st["settlements"][s["id"]] = {"population": float(s["population"]), "prosperity": 0.5,
                                      "stock": {g: 6.0 for g in ESSENTIALS}, "lowDays": 0, "shortDays": 0,
                                      "memory": []}
    for u in world["utilities"]:
        st["utilities"][u["id"]] = u["status"]
    for r in world["resources"]:
        st["resources"][r["id"]] = float(r["capacity"]) * 0.6
    for sp in world.get("species", []):
        st["species"][sp["id"]] = 50.0
    return st


def _utility_ok(world, state, served, sid, kind) -> bool:
    for u in world["utilities"]:
        if u["kind"] == kind and state["utilities"].get(u["id"]) == "online" and sid in served[u["id"]]:
            return True
    return False


def step(world, state, days: int = 1, _cache=None) -> None:
    """One aggregate tick covering `days` days (1 = daily; 7 = macro). Mutates state."""
    cache = _cache or {"served": _served(world), "near": _near_regions(world),
                       "res_by_region": _res_by_region(world)}
    served, near = cache["served"], cache["near"]
    day = state["day"]
    seed = world["seed"]
    ops = 0
    # 1. resources regenerate (faucets everywhere)
    for r in world["resources"]:
        cur = state["resources"][r["id"]]
        state["resources"][r["id"]] = min(float(r["capacity"]), cur + r["regenPerDay"] * days)
        ops += 1
    # 2. production
    for s in sorted(world["settlements"], key=lambda s: s["id"]):
        ss = state["settlements"][s["id"]]
        scale = ss["population"] / max(1.0, s["population"])
        employed, total = 0.0, 0.0
        for o in s["occupations"]:
            spec = OCCUPATIONS[o["occupation"]]
            workers = o["workers"] * scale
            total += workers
            ops += 1
            if spec.get("utility") and not _utility_ok(world, state, served, s["id"], spec["utility"]):
                continue
            amount = workers / 10.0 * spec["rate"] * days
            if spec["kind"] == "extract":
                pool = [rid for reg in near[s["region"]] for rid in cache["res_by_region"].get((reg, spec["resource"]), [])]
                avail = sum(state["resources"][rid] for rid in pool)
                take = min(amount, avail)
                for rid in pool:
                    if take <= 0:
                        break
                    t = min(take, state["resources"][rid])
                    state["resources"][rid] -= t
                    take -= t
                amount = min(amount, avail)
            else:
                for g, per in spec.get("inputs", {}).items():
                    have = ss["stock"].get(g, 0.0)
                    amount = min(amount, have / per if per > 0 else amount)
                for g, per in spec.get("inputs", {}).items():
                    ss["stock"][g] = ss["stock"].get(g, 0.0) - amount * per
            if amount > 0:
                employed += workers
                out = spec["output"]
                ss["stock"][out] = min(500.0, ss["stock"].get(out, 0.0) + amount)
        ss["_employment"] = employed / total if total else 1.0
    # 3. imports from other worlds (universe ledger), shared by population
    pops = {x["id"]: state["settlements"][x["id"]]["population"] for x in world["settlements"]}
    tot = sum(pops.values()) or 1.0
    for good, rate in sorted(state["imports"].items()):
        for sid in sorted(pops):
            st0 = state["settlements"][sid]
            st0["stock"][good] = min(500.0, st0["stock"].get(good, 0.0) + rate * days * pops[sid] / tot)
    # 4. trade along links (surplus beyond a 3-day reserve to a 3-day target)
    for t in sorted(world["trade"], key=lambda t: t["id"]):
        a, b = state["settlements"][t["from"]], state["settlements"][t["to"]]
        need_a = _need(world, t["from"], t["good"], state) * 3
        need_b = _need(world, t["to"], t["good"], state) * 3
        surplus = a["stock"].get(t["good"], 0.0) - need_a
        deficit = need_b - b["stock"].get(t["good"], 0.0)
        q = max(0.0, min(t["capacityPerDay"] * days, surplus, deficit))
        if q > 0:
            a["stock"][t["good"]] -= q
            b["stock"][t["good"]] = b["stock"].get(t["good"], 0.0) + q
        ops += 1
    # 5. consumption, prosperity, migration
    for s in sorted(world["settlements"], key=lambda s: s["id"]):
        ss = state["settlements"][s["id"]]
        sat = 1.0
        for g in ESSENTIALS:
            need = ss["population"] / 100.0 * CONSUMPTION_PER_100[g] * days
            have = ss["stock"].get(g, 0.0)
            got = min(need, have)
            ss["stock"][g] = have - got
            sat = min(sat, got / need if need > 0 else 1.0)
        ss["shortDays"] = ss["shortDays"] + days if sat < 0.8 else 0
        emp = ss.pop("_employment", 1.0)
        ss["prosperity"] = max(0.0, min(1.0, ss["prosperity"] + days * (0.04 * (sat - 0.75) + 0.015 * (emp - 0.5))))
        ss["lowDays"] = ss["lowDays"] + days if ss["prosperity"] < 0.3 else 0
        floor = float(s["floorPopulation"])
        cap = float(s["population"]) * 2.0
        if ss["lowDays"] >= 5 and ss["population"] > floor:
            moved = min(ss["population"] - floor, ss["population"] * 0.03 * days)
            dest = _best_partner(world, state, s["id"])
            ss["population"] -= moved
            if dest:
                state["settlements"][dest]["population"] = min(
                    float(next(x for x in world["settlements"] if x["id"] == dest)["population"]) * 2.0,
                    state["settlements"][dest]["population"] + moved)
        elif ss["prosperity"] > 0.7:
            ss["population"] = min(cap, ss["population"] * (1 + 0.004 * days))
        ops += 2
    # 6. wildlife: logistic with a floor (never extinct)
    for sp in world.get("species", []):
        n = state["species"][sp["id"]]
        K = 100.0
        for _ in range(days):
            n = n + 0.08 * n * (1 - n / K)
        state["species"][sp["id"]] = max(20.0, min(K, n))
        ops += 1
    # 7. events keyed by absolute day (causal chains, bounded log)
    for s in sorted(world["settlements"], key=lambda s: s["id"]):
        ss = state["settlements"][s["id"]]
        r = Stream(seed, "sim_event", day, s["id"])
        ev = None
        if ss["shortDays"] >= 2 and r.chance(0.5):
            ev = ("rationing", [f"cond:shortage:{s['id']}"])
        elif ss["lowDays"] >= 5 and r.chance(0.4):
            prev = next((e["id"] for e in reversed(state["events"]) if e["settlement"] == s["id"] and e["kind"] == "rationing"), None)
            ev = ("families_leave", [prev] if prev else [f"cond:low_prosperity:{s['id']}"])
        elif ss["prosperity"] > 0.8 and r.chance(0.15):
            ev = ("market_day", [f"cond:prosperity:{s['id']}"])
        elif r.chance(0.02):
            ev = ("traveller_arrives", [])
        if ev:
            _log_event(state, day, ev[0], s["id"], ev[1])
        ops += 1
    # 8. wear: an online, unlocked utility can break down after long service (new reason to return)
    locks = set(world.get("locks", []))
    for u in sorted(world["utilities"], key=lambda u: u["id"]):
        if u["id"] in locks or u.get("anchor") or state["utilities"][u["id"]] != "online":
            continue
        r = Stream(seed, "sim_wear", day, u["id"])
        if r.chance(0.002 * days):
            state["utilities"][u["id"]] = "broken"
            _log_event(state, day, "breakdown", None, [f"cond:wear:{u['id']}"], subject=u["id"])
    state["day"] = day + days
    state["ops"] = state.get("ops", 0) + ops


def _res_by_region(world):
    out = {}
    for r in world["resources"]:
        out.setdefault((r["region"], r["resource"]), []).append(r["id"])
    return out


def _need(world, sid, good, state):
    if good in ESSENTIALS:
        return state["settlements"][sid]["population"] / 100.0 * CONSUMPTION_PER_100[good]
    for s in world["settlements"]:
        if s["id"] == sid:
            return sum(OCCUPATIONS[o["occupation"]].get("inputs", {}).get(good, 0.0) * o["workers"] / 10.0 for o in s["occupations"])
    return 0.0


def _best_partner(world, state, sid):
    partners = {t["to"] for t in world["trade"] if t["from"] == sid} | {t["from"] for t in world["trade"] if t["to"] == sid}
    if not partners:
        return None
    return max(sorted(partners), key=lambda p: state["settlements"][p]["prosperity"])


def _log_event(state, day, kind, settlement, causes, subject=None):
    eid = f"e{state['eventCount']:05d}"
    state["eventCount"] += 1
    state["events"].append({"id": eid, "day": day, "kind": kind, "settlement": settlement,
                            "subject": subject or settlement, "causes": [c for c in causes if c]})
    if len(state["events"]) > EVENT_RING:
        del state["events"][: len(state["events"]) - EVENT_RING]


def advance(world, state, days: int) -> dict:
    """Return a NEW state advanced by `days` (the catch-up a returning player triggers)."""
    s = copy.deepcopy(state)
    cache = {"served": _served(world), "near": _near_regions(world), "res_by_region": _res_by_region(world)}
    if days <= DAILY_LIMIT:
        for _ in range(days):
            step(world, s, 1, cache)
        return s
    bulk = days - TAIL_DAILY
    while bulk >= MACRO_DAYS:
        step(world, s, MACRO_DAYS, cache)
        bulk -= MACRO_DAYS
    for _ in range(bulk + TAIL_DAILY):
        step(world, s, 1, cache)
    return s


def apply_flag(world, state, flag: str, universe=None) -> list[str]:
    """The campaign (not the simulation) sets a flag; consequences fire. Returns visible changes."""
    if flag not in state["flags"]:
        state["flags"].append(flag)
    vis = []
    for c in world["consequences"]:
        if c["trigger"].get("flag") != flag:
            continue
        for e in c["effects"]:
            if e["target"].startswith("universe:"):
                if universe is not None:
                    universe.send(e["target"].split(":", 1)[1], e["field"].split(":", 1)[1], e["value"])
            elif e["field"] == "status":
                state["utilities"][e["target"]] = e["value"]
        vis += c["visibleChanges"]
        _log_event(state, state["day"], "consequence", None, [f"flag:{flag}"], subject=c["id"])
    return vis


def remember(state, sid: str, act: str, ref: str | None = None) -> None:
    mem = state["settlements"][sid]["memory"]
    mem.append({"day": state["day"], "act": act, "ref": ref})
    if len(mem) > MEMORY_RING:
        del mem[: len(mem) - MEMORY_RING]


def band(p: float) -> str:
    return "struggling" if p < 0.35 else ("steady" if p < 0.7 else "thriving")


def visit_diff(world, before, after) -> list[str]:
    """What a returning player would SEE change (each line is an object change, not a text popup)."""
    out = []
    names = {s["id"]: s["name"] for s in world["settlements"]}
    for sid in sorted(after["settlements"]):
        a, b = before["settlements"][sid], after["settlements"][sid]
        if band(a["prosperity"]) != band(b["prosperity"]):
            look = {"struggling": "shutters down, fewer lamps lit", "steady": "stalls open, lamps lit",
                    "thriving": "extra stalls, music, crowd at the market"}[band(b["prosperity"])]
            out.append(f"{names[sid]}: {band(a['prosperity'])} -> {band(b['prosperity'])} ({look})")
        dp = (b["population"] - a["population"]) / max(1.0, a["population"])
        if abs(dp) >= 0.1:
            out.append(f"{names[sid]}: {'more' if dp > 0 else 'fewer'} people ({a['population']:.0f} -> {b['population']:.0f})")
    for uid in sorted(after["utilities"]):
        if before["utilities"].get(uid) != after["utilities"][uid]:
            out.append(f"{uid}: {before['utilities'].get(uid)} -> {after['utilities'][uid]}")
    seen = {e["id"] for e in before["events"]}
    new = [e for e in after["events"] if e["id"] not in seen and e["kind"] != "consequence"]
    for e in new[-3:]:
        out.append(f"news: {e['kind'].replace('_', ' ')} at {names.get(e['settlement'], e['subject'])} (day {e['day']})")
    return out


class Universe:
    """Worlds advance only when visited; cross-world effects wait in a ledger (dormant-safe)."""

    def __init__(self):
        self.worlds, self.states, self.last_seen, self.ledger = {}, {}, {}, {}
        self.day = 0

    def add(self, world):
        self.worlds[world["worldId"]] = world

    def send(self, world_id, good, rate):
        self.ledger.setdefault(world_id, {}).setdefault(good, 0.0)
        self.ledger[world_id][good] += rate

    def visit(self, world_id):
        w = self.worlds[world_id]
        if world_id not in self.states:
            self.states[world_id] = init_state(w)
            self.last_seen[world_id] = 0
        st = self.states[world_id]
        for good, rate in self.ledger.pop(world_id, {}).items():
            st["imports"][good] = st["imports"].get(good, 0.0) + rate
        st = advance(w, st, self.day - self.last_seen[world_id])
        self.states[world_id] = st
        self.last_seen[world_id] = self.day
        return st
