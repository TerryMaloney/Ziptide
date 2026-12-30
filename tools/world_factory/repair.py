"""Deterministic procedural repair. Never touches anchored (canon or imported) records: those findings
are left in the report for a person. Every repair is logged so a reviewer can see what moved and why.
"""

from __future__ import annotations

import math

from . import spatial as S
from .generate import r3, terrain_height
from .tables import CLUE_SOURCES, OCCUPATIONS, UTILITIES
from .validate import ROUTE_ABILITY, corridors, reachable_regions, validate

REPAIRABLE = {
    "footprint_overlap", "route_through_footprint", "route_crosses_hazard_unrailed", "route_clearance",
    "hostile_near_spawn", "zone_center_in_hazard", "unreachable_region", "unreachable_objective",
    "impossible_dependency", "dependency_cycle", "disconnected_economy", "contradictory_event", "stale_region",
    "clue_shortage", "landmark_not_visible", "swept_collision", "moving_conflict", "footprint_on_hazard",
    "low_discovery_density", "payoff_monotony", "no_revisit_change",
}


def _blockers(w):
    rects = [h["rect"] for h in w["hazards"]]
    for c in corridors(w):
        L = S.seg_len(c["a"], c["b"])
        n = max(1, int(L / 2))
        for k in range(n + 1):
            t = k / n
            p = (c["a"][0] + t * (c["b"][0] - c["a"][0]), c["a"][1] + t * (c["b"][1] - c["a"][1]))
            rects.append(S.rect(p[0], p[1], c["widthM"] + 0.6, c["widthM"] + 0.6))
    return rects


def _move_fp(w, fid, log, reason):
    f = next((x for x in w["footprints"] if x["id"] == fid), None)
    if f is None or f.get("pinned"):
        return False
    others = [x for x in w["footprints"] if x["id"] != fid]
    stilts = w["archetype"] in ("flooded_city", "ocean_platforms", "toxic_marsh", "fungal_canopy")
    blockers = _blockers(w)
    if stilts:
        blockers = blockers[len(w["hazards"]):]
    cand = S.nudge_out(f, others, blockers)
    if cand is None:
        cand = S.nudge_out(f, others, blockers, step=1.5, max_steps=400)
    if cand is None:
        return False
    old = (f["rect"]["cx"], f["rect"]["cz"])
    f["rect"] = {k: r3(v) for k, v in cand.items()}
    # Keep dependants in step: a moved utility building moves its utility and marker.
    for u in w["utilities"]:
        if u.get("footprint") == fid:
            u["pos"] = [f["rect"]["cx"], f["rect"]["cz"]]
            for m in w["markers"]:
                if m["id"] == f"{u['id'].replace(':', '_')}_panel":
                    m["pos"] = list(u["pos"])
    for lm in w.get("landmarks", []):
        if lm["id"] == fid:
            lm["pos"] = [f["rect"]["cx"], f["rect"]["cz"]]
    for ag in w.get("agents", []):
        if fid in ag.get("allowInside", []):
            for i, p in enumerate(ag["path"]):
                if abs(p[0] - old[0]) < 1e-6 and abs(p[1] - old[1]) < 1e-6:
                    ag["path"][i] = [f["rect"]["cx"], f["rect"]["cz"]]
    log.append({"repair": "nudge_footprint", "subject": fid, "from": [r3(old[0]), r3(old[1])],
                "to": [f["rect"]["cx"], f["rect"]["cz"]], "reason": reason})
    return True


def _detour(path, a_idx, f_rect, half):
    a, b = path[a_idx], path[a_idx + 1]
    cx, cz = f_rect["cx"], f_rect["cz"]
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1
    nx, nz = -dz / L, dx / L
    side = 1 if ((cx - a[0]) * nx + (cz - a[1]) * nz) < 0 else -1
    off = max(f_rect["sx"], f_rect["sz"]) / 2 * 1.42 + half + 1.0
    t = max(0.0, min(1.0, ((cx - a[0]) * dx + (cz - a[1]) * dz) / (L * L)))
    px, pz = a[0] + t * dx, a[1] + t * dz
    wp = [r3(px + side * nx * off), r3(pz + side * nz * off)]
    return path[:a_idx + 1] + [wp] + path[a_idx + 1:]


def _region(w, rid):
    return next(r for r in w["regions"] if r["id"] == rid)


def _far_region(w, avoid_pos, prefer=None):
    regs = [r for r in w["regions"] if r["id"] in reachable_regions(w)] or w["regions"]
    if prefer:
        pr = [r for r in regs if r["biome"] in prefer]
        regs = pr or regs
    return max(regs, key=lambda r: (math.hypot(r["center"][0] - avoid_pos[0], r["center"][1] - avoid_pos[1]), r["id"]))


def repair_once(w, findings, log):
    changed = 0
    for f in findings:
        code, subj = f["code"], f["subjects"]
        if f.get("anchored") or code not in REPAIRABLE:
            continue
        if code in ("footprint_overlap", "footprint_on_hazard"):
            # Move the later id so repairs are order-stable.
            target = sorted(s for s in subj if s.startswith(("bld:", "lm:")))
            target = [t for t in reversed(sorted(subj)) if any(x["id"] == t and not x.get("pinned") for x in w["footprints"])]
            if target and _move_fp(w, target[0], log, code):
                changed += 1
        elif code == "route_through_footprint":
            cid, fid = subj
            fobj = next((x for x in w["footprints"] if x["id"] == fid), None)
            if fobj and not fobj.get("pinned") and _move_fp(w, fid, log, code):
                changed += 1
            else:
                rid = cid.split("#")[0]
                rt = next((r for r in w["routes"] if r["id"] == rid), None)
                if rt and not rt.get("pinned") and fobj and len(rt["polyline"]) < 6:
                    idx = int(cid.split("#")[1]) if "#" in cid else 0
                    rt["polyline"] = _detour(rt["polyline"], idx, fobj["rect"], rt["widthM"] / 2)
                    rt["lengthM"] = r3(S.path_length(rt["polyline"]))
                    log.append({"repair": "route_detour", "subject": rid, "around": fid})
                    changed += 1
        elif code in ("route_crosses_hazard_unrailed", "route_clearance"):
            rid = subj[0].split("#")[0]
            rt = next((r for r in w["routes"] if r["id"] == rid), None)
            if rt is None or rt.get("pinned"):
                continue
            if code == "route_crosses_hazard_unrailed":
                rt["kind"], rt["railed"] = "bridge", True
                log.append({"repair": "make_bridge", "subject": rid})
            else:
                need = f["threshold"]["minWidthM"]
                log.append({"repair": "widen_route", "subject": rid, "from": rt["widthM"], "to": need})
                rt["widthM"] = need
            changed += 1
        elif code in ("hostile_near_spawn", "zone_center_in_hazard"):
            z = next((x for x in w["zones"] if x["id"] == subj[0]), None)
            if z is None or z.get("pinned"):
                continue
            enc = next((e for e in w["encounters"] if e["id"] == z["id"]), None)
            sp = next((s for s in w["species"] if enc and s["id"] == enc["species"]), None)
            r = _far_region(w, w["spawn"]["pos"], sp.get("habitats") if sp else None)
            z["pos"] = list(r["center"])
            if enc:
                enc["pos"], enc["region"] = list(r["center"]), r["id"]
            log.append({"repair": "move_zone", "subject": z["id"], "to": r["id"], "reason": code})
            changed += 1
        elif code in ("unreachable_region", "unreachable_objective"):
            reach = reachable_regions(w)
            target = f["measured"].get("region") or (subj[0] if code == "unreachable_region" else None)
            if not target or target in reach:
                continue
            tr = _region(w, target)
            src = min((r for r in w["regions"] if r["id"] in reach),
                      key=lambda r: (S.seg_len(r["center"], tr["center"]), r["id"]))
            kind = "bridge" if "bridge" in w["abilities"] else "street"
            rid = f"rt:{min(src['id'], target)}-{max(src['id'], target)}:repair"
            if any(r["id"] == rid for r in w["routes"]):
                for r in w["routes"]:
                    if r["id"] == rid:
                        r["kind"] = kind
                continue
            w["routes"].append({"id": rid, "a": src["id"], "b": target, "kind": kind, "widthM": 3.0, "tier": 0,
                                "railed": True, "polyline": [list(src["center"]), list(tr["center"])],
                                "lengthM": r3(S.seg_len(src["center"], tr["center"])), "users": ["player", "npc"],
                                "anchor": False, "addedByRepair": True})
            log.append({"repair": "add_route", "subject": rid, "reason": code})
            changed += 1
        elif code == "impossible_dependency":
            miss = f["measured"].get("missing")
            if miss == "item source":
                item = subj[1]
                reach = sorted(reachable_regions(w))
                r = _region(w, reach[len(reach) // 2])
                cid = f"cache:{item}:repair{len(w['caches'])}"
                w["caches"].append({"id": cid, "itemId": item, "count": 6, "region": r["id"],
                                    "pos": [r3(r["center"][0] + 4), r3(r["center"][1] - 4)], "addedByRepair": True})
                log.append({"repair": "add_cache", "subject": cid, "item": item})
                changed += 1
            elif miss == "utility":
                kind = subj[1]
                r = _region(w, sorted(reachable_regions(w))[-1])
                uid = f"util:{kind}"
                if any(u["id"] == uid for u in w["utilities"]):
                    continue
                w["utilities"].append({"id": uid, "kind": kind, "source": UTILITIES[kind]["source"], "region": r["id"],
                                       "pos": [r3(r["center"][0] - 6), r3(r["center"][1] + 6)], "status": "online",
                                       "needs": [], "repairPart": "parts", "anchor": False, "footprint": None,
                                       "addedByRepair": True})
                log.append({"repair": "add_utility", "subject": uid})
                changed += 1
            elif miss == "marker":
                mid = subj[1]
                r = _region(w, w["spawn"]["region"])
                w["markers"].append({"id": mid, "region": r["id"], "pos": list(r["center"]), "anchor": False, "addedByRepair": True})
                log.append({"repair": "add_marker", "subject": mid})
                changed += 1
            elif miss == "socket":
                w.setdefault("extraSockets", []).append(subj[1])
                log.append({"repair": "add_socket", "subject": subj[1]})
                changed += 1
        elif code == "dependency_cycle":
            u = next(x for x in w["utilities"] if x["id"] == sorted(subj)[0])
            if u.get("anchor"):
                continue
            u["bootstrap"] = "hand_crank"
            log.append({"repair": "add_bootstrap", "subject": u["id"],
                        "note": "a hand-cranked starter lets this utility be restored first"})
            changed += 1
        elif code == "disconnected_economy":
            sid, good = subj
            s = next(x for x in w["settlements"] if x["id"] == sid)
            if s.get("anchor"):
                continue
            from .generate import _route_path
            producers = [x for x in w["settlements"] if x["id"] != sid and
                         good in {OCCUPATIONS[o["occupation"]]["output"] for o in x["occupations"]}]
            linked = False
            for p in sorted(producers, key=lambda x: x["id"]):
                path = _route_path(w, p["region"], s["region"])
                if path:
                    w["trade"].append({"id": f"trade:{p['id']}>{sid}:{good}:repair", "from": p["id"], "to": sid, "good": good,
                                       "capacityPerDay": 4.0, "routes": path, "addedByRepair": True})
                    log.append({"repair": "add_trade_link", "subject": sid, "good": good, "from": p["id"]})
                    linked = True
                    break
            if not linked:
                occ = {"water": "condenser_hand", "food": "hydro_grower"}[good]
                s["occupations"].append({"id": f"{sid}:{occ}", "occupation": occ, "workers": 5})
                log.append({"repair": "add_local_producer", "subject": sid, "occupation": occ})
            changed += 1
        elif code == "contradictory_event":
            ev = {e["id"]: e for e in w["history"]}
            e = ev.get(subj[0])
            if e:
                # Drop causes that cannot have come first and record the event as rationalised
                # (Qud's events-first method: an effect may stand without a simulated cause).
                bad = [c for c in e["causeIds"] if c == e["id"] or c not in ev or ev[c]["year"] > e["year"]]
                e["causeIds"] = [c for c in e["causeIds"] if c not in bad]
                e["rationalised"] = sorted(set(e.get("rationalised", [])) | {f"dropped:{c}" for c in bad})
                log.append({"repair": "drop_impossible_cause", "subject": e["id"], "dropped": bad})
                changed += 1
            else:
                t = next((x for x in w["traces"] if x["id"] == subj[0]), None)
                if t and t["eventId"] in ev:
                    t["year"] = ev[t["eventId"]]["year"]
                    log.append({"repair": "redate_trace", "subject": t["id"]})
                    changed += 1
        elif code in ("stale_region", "low_discovery_density"):
            rid = subj[0] if code == "stale_region" else sorted(reachable_regions(w))[0]
            r = _region(w, rid)
            k = len(w["discoveries"])
            others = [x for x in w["regions"] if x["id"] != rid]
            clues = []
            for c in range(3):
                cr = others[(k + c) % len(others)] if others else r
                clues.append({"id": f"disc{k:02d}:clue{c}", "source": CLUE_SOURCES[c % len(CLUE_SOURCES)], "region": cr["id"],
                              "pos": [r3(cr["center"][0] + 3 * c), r3(cr["center"][1])]})
            w["discoveries"].append({"id": f"disc{k:02d}", "curiosity": "what was kept here?", "thread": "discovery",
                                     "origin": None, "payoff": {"region": rid, "pos": list(r["center"]), "kind": "keepsake",
                                                                "changesObject": True},
                                     "clues": clues, "earliestChapter": w["chapter"], "addedByRepair": True})
            log.append({"repair": "add_discovery", "subject": f"disc{k:02d}", "region": rid, "reason": code})
            changed += 1
        elif code == "clue_shortage":
            d = next(x for x in w["discoveries"] if x["id"] == subj[0])
            used = {c["source"] for c in d["clues"]}
            i = len(d["clues"])
            while len(d["clues"]) < 3 or len({c["source"] for c in d["clues"]}) < 2:
                src = next((s for s in CLUE_SOURCES if s not in used), CLUE_SOURCES[i % len(CLUE_SOURCES)])
                used.add(src)
                r = w["regions"][(i * 3) % len(w["regions"])]
                d["clues"].append({"id": f"{d['id']}:clue{i}", "source": src, "region": r["id"],
                                   "pos": [r3(r["center"][0] - 2), r3(r["center"][1] + 2)], "addedByRepair": True})
                i += 1
            log.append({"repair": "add_clues", "subject": d["id"], "clues": len(d["clues"])})
            changed += 1
        elif code == "payoff_monotony":
            from .tables import DISCOVERY_PAYOFFS
            for k, d in enumerate(w["discoveries"]):
                if k % 2 == 1:
                    d["payoff"]["kind"] = DISCOVERY_PAYOFFS[(k * 3) % len(DISCOVERY_PAYOFFS)]
            log.append({"repair": "vary_payoffs", "subject": w["worldId"]})
            changed += 1
        elif code == "landmark_not_visible":
            lm = next(x for x in w["landmarks"] if x["id"] == subj[0])
            if lm.get("pinned"):
                continue
            sp = w["spawn"]["pos"]
            if f["measured"].get("distanceM", 0) > 180:
                mid = [(sp[0] + lm["pos"][0]) / 2, (sp[1] + lm["pos"][1]) / 2]
                lm["pos"] = [r3(mid[0]), r3(mid[1])]
                fp = next(x for x in w["footprints"] if x["id"] == lm["id"])
                fp["rect"]["cx"], fp["rect"]["cz"] = lm["pos"]
            need = 0.0
            for k in range(1, 20):
                t = k / 20
                p = (sp[0] + t * (lm["pos"][0] - sp[0]), sp[1] + t * (lm["pos"][1] - sp[1]))
                need = max(need, (terrain_height(w, p) - terrain_height(w, sp) - 1.6) / t)
            newh = r3(max(lm["heightM"], need + 10 - (terrain_height(w, lm["pos"]) - terrain_height(w, sp))))
            log.append({"repair": "raise_landmark", "subject": lm["id"], "from": lm["heightM"], "to": newh})
            lm["heightM"] = newh
            for fp in w["footprints"]:
                if fp["id"] == lm["id"]:
                    fp["heightM"] = newh
            changed += 1
        elif code == "swept_collision":
            ag = next((a for a in w.get("agents", []) if a["id"] == subj[0]), None)
            if ag is None:
                continue
            from .tables import AGENT_CLASSES
            path = S.replan_path(ag["path"][0], ag["path"][-1], w["footprints"], AGENT_CLASSES.get(ag["class"], 0.3),
                                 allow=ag.get("allowInside", ()))
            if path and path != ag["path"]:
                ag["path"] = path
                log.append({"repair": "agent_replan", "subject": ag["id"], "waypoints": len(path)})
                changed += 1
            elif path is None:
                ag["disabledByRepair"] = True
                w["agents"] = [a for a in w["agents"] if a["id"] != ag["id"]]
                log.append({"repair": "agent_removed_no_path", "subject": ag["id"]})
                changed += 1
        elif code == "moving_conflict":
            later = sorted(subj)[1]
            ag = next((a for a in w.get("agents", []) if a["id"] == later), None)
            other = next((a for a in w.get("agents", []) if a["id"] == sorted(subj)[0]), None)
            if ag and other:
                for k in range(1, 41):
                    ag["startS"] = r3(ag.get("startS", 0) + 3.0)
                    if not S.check_moving([dict(other), dict(ag)], [], ()):
                        break
                log.append({"repair": "retime_agent", "subject": later, "startS": ag["startS"]})
                changed += 1
        elif code == "no_revisit_change":
            cand = [u for u in w["utilities"] if not u.get("anchor") and u["id"] not in w.get("locks", [])]
            if not cand:
                continue
            u = sorted(cand, key=lambda u: u["id"])[0]
            u["status"] = "broken"
            from .generate import _consequences
            mid = f"{u['id'].replace(':', '_')}_panel"
            if not any(m["id"] == mid for m in w["markers"]):
                w["markers"].append({"id": mid, "region": u["region"], "pos": list(u["pos"]), "anchor": False})
            w["jobs"].append({"jobId": f"job_restore_{u['kind']}", "title": f"Restore the {u['kind']} {u['source'].replace('_', ' ')}",
                              "steps": [{"verb": "GoToMarker", "markerId": mid},
                                        {"verb": "Collect", "itemId": u["repairPart"], "count": 3},
                                        {"verb": "Deliver", "socketId": f"{u['id']}:socket", "itemId": u["repairPart"], "count": 3}],
                              "reward": [{"resourceId": "credits", "amount": 100}],
                              "completionFlag": f"{w['worldId']}_{u['kind'].upper()}_RESTORED", "restores": u["id"],
                              "anchor": False, "addedByRepair": True})
            _consequences(w, {"universeLinks": w.get("_universeLinks", [])})
            log.append({"repair": "add_restore_lever", "subject": u["id"]})
            changed += 1
    return changed


def repair(w, spec=None, max_passes: int = 6):
    log = []
    for p in range(max_passes):
        findings = validate(w, spec)
        todo = [f for f in findings if f["code"] in REPAIRABLE and not f.get("anchored") and f["severity"] in ("fail", "warn")]
        if not todo:
            break
        if repair_once(w, todo, log) == 0:
            break
    return log
