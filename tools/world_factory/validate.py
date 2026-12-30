"""Validate a generated world: impossible dependencies, inaccessible objectives, spatial conflicts,
disconnected economies, contradictory events, stale content, canon guard; plus batch repetition.

Report only. Findings: {code, severity (fail|warn|info), subjects, measured, threshold, note, anchored}.
`anchored: true` means the finding touches canon or imported data: repair.py will not change it, the
report hands it to a person instead.
"""

from __future__ import annotations

import math
from collections import Counter

from . import spatial as S
from .generate import terrain_height
from .tables import ESSENTIALS, FORBIDDEN_THEMES, OCCUPATIONS

STEP_VERBS = {"GoToMarker", "DisableDrones", "Collect", "Deliver", "ShootTargets"}  # docs/storyboard/WORLD_DATA.md §0.1
ROUTE_ABILITY = {"street": "walk", "ramp": "walk", "elevated": "walk", "bridge": "bridge", "climb": "climb",
                 "zipline": "zipline", "swim": "swim"}


def _f(code, severity, subjects, measured=None, threshold=None, note="", anchored=False):
    return {"code": code, "severity": severity, "subjects": list(subjects), "measured": measured or {},
            "threshold": threshold or {}, "note": note, "anchored": bool(anchored)}


# --- helpers shared with repair -------------------------------------------------------------------
def corridors(w) -> list[dict]:
    out = []
    for rt in w["routes"]:
        pl = rt["polyline"]
        for i in range(len(pl) - 1):
            out.append({"id": rt["id"] if len(pl) == 2 else f"{rt['id']}#{i}", "route": rt["id"], "a": pl[i], "b": pl[i + 1],
                        "widthM": rt["widthM"], "railed": rt.get("railed"), "users": rt.get("users"),
                        "anchor": rt.get("anchor"), "pinned": rt.get("pinned"), "endpointsOwn": ()})
    return out


def reachable_regions(w) -> set[str]:
    ab = set(w["abilities"]) | {"walk"}
    adj = {}
    for rt in w["routes"]:
        if ROUTE_ABILITY.get(rt["kind"], "walk") in ab:
            adj.setdefault(rt["a"], set()).add(rt["b"])
            adj.setdefault(rt["b"], set()).add(rt["a"])
    seen, todo = {w["spawn"]["region"]}, [w["spawn"]["region"]]
    while todo:
        u = todo.pop()
        for v in sorted(adj.get(u, ())):
            if v not in seen:
                seen.add(v)
                todo.append(v)
    return seen


def region_of_point(w, p) -> str | None:
    best, bd = None, 1e18
    for r in w["regions"]:
        if S.point_in_rect(p, r["rect"]):
            return r["id"]
        d = math.hypot(p[0] - r["center"][0], p[1] - r["center"][1])
        if d < bd:
            best, bd = r["id"], d
    return best


def _all_text(w):
    for key in ("history", "traces", "discoveries", "jobs", "settlements", "landmarks", "species"):
        for x in w.get(key, []):
            for k, v in x.items():
                if isinstance(v, str):
                    yield key, x.get("id") or x.get("jobId"), v
                elif isinstance(v, list):
                    for e in v:
                        if isinstance(e, str):
                            yield key, x.get("id") or x.get("jobId"), e


# --- checks ------------------------------------------------------------------------------------------
def check_reachability(w):
    out = []
    reach = reachable_regions(w)
    for r in w["regions"]:
        if r["id"] not in reach:
            out.append(_f("unreachable_region", "warn", [r["id"]], {}, {"abilities": w["abilities"]},
                          "no route the player can use at this chapter reaches this region", r.get("anchor")))
    markers = {m["id"]: m for m in w["markers"]}
    for j in w["jobs"]:
        for st in j["steps"]:
            mid = st.get("markerId")
            if mid and mid in markers and markers[mid].get("region") and markers[mid]["region"] not in reach:
                out.append(_f("unreachable_objective", "fail", [j["jobId"], mid], {"region": markers[mid]["region"]}, {},
                              "a job step's marker is in a region the player cannot reach", j.get("anchor")))
    for d in w["discoveries"]:
        if d["payoff"]["region"] not in reach:
            out.append(_f("unreachable_objective", "fail", [d["id"]], {"region": d["payoff"]["region"]}, {},
                          "an optional discovery's payoff cannot be reached"))
    for c in w.get("caches", []):
        if c["region"] not in reach:
            out.append(_f("unreachable_objective", "fail", [c["id"]], {"region": c["region"]}, {}, "a needed cache cannot be reached"))
    return out


def check_dependencies(w):
    out = []
    items = {r["resource"] for r in w["resources"]} | {c["itemId"] for c in w.get("caches", [])}
    markers = {m["id"] for m in w["markers"]}
    util_kinds = {u["kind"] for u in w["utilities"]}
    sockets = {f"{u['id']}:socket" for u in w["utilities"]} | set(w.get("extraSockets", []))
    for j in w["jobs"]:
        for st in j["steps"]:
            v = st.get("verb")
            if v not in STEP_VERBS:
                out.append(_f("job_vocabulary", "fail", [j["jobId"]], {"verb": v}, {"allowed": sorted(STEP_VERBS)},
                              "step verb not in WORLD_DATA §0.1", j.get("anchor")))
            if v == "GoToMarker" and st.get("markerId") not in markers:
                out.append(_f("impossible_dependency", "fail", [j["jobId"], st.get("markerId")], {"missing": "marker"}, {},
                              "GoToMarker target has no marker (the JOB_MARKER_MISSING class)", j.get("anchor")))
            if v == "Collect" and st.get("itemId") not in items and not j.get("anchor"):
                out.append(_f("impossible_dependency", "fail", [j["jobId"], st.get("itemId")], {"missing": "item source"}, {},
                              "Collect asks for an item nothing in the world provides"))
            if v == "Deliver" and st.get("socketId") not in sockets and not j.get("anchor"):
                out.append(_f("impossible_dependency", "fail", [j["jobId"], st.get("socketId")], {"missing": "socket"}, {}))
    for u in w["utilities"]:
        for n in u["needs"]:
            if n not in util_kinds:
                out.append(_f("impossible_dependency", "fail", [u["id"], n], {"missing": "utility"}, {},
                              f"{u['kind']} needs {n}, which this world does not have"))
    for s in w["settlements"]:
        for o in s["occupations"]:
            need = OCCUPATIONS[o["occupation"]].get("utility")
            if need and need not in util_kinds:
                out.append(_f("impossible_dependency", "fail", [o["id"], need], {"missing": "utility"}, {},
                              "an occupation needs a utility this world does not have", s.get("anchor")))
    # Restoration cycles among broken utilities with no bootstrap.
    by_kind = {u["kind"]: u for u in w["utilities"]}
    for u in w["utilities"]:
        if u["status"] != "broken" or u.get("bootstrap"):
            continue
        path, cur, seen = [u["kind"]], u, {u["kind"]}
        stack = [(u["kind"], [u["kind"]])]
        while stack:
            k, p = stack.pop()
            for n in by_kind.get(k, {}).get("needs", []):
                nu = by_kind.get(n)
                if not nu or nu["status"] != "broken" or nu.get("bootstrap"):
                    continue
                if n == u["kind"]:
                    cyc = p + [n]
                    if u["kind"] == min(cyc[:-1]):
                        out.append(_f("dependency_cycle", "fail", [by_kind[x]["id"] for x in cyc[:-1]], {"cycle": cyc}, {},
                                      "each broken utility needs another broken one first, so none can be restored"))
                elif n not in p:
                    stack.append((n, p + [n]))
    return out


def check_economy(w):
    out = []
    prod = {s["id"]: {OCCUPATIONS[o["occupation"]]["output"] for o in s["occupations"]} for s in w["settlements"]}
    incoming = {}
    for t in w["trade"]:
        incoming.setdefault(t["to"], set()).add(t["good"])
    imports = set(w.get("universeImports", []))
    for s in w["settlements"]:
        for g in ESSENTIALS:
            if g not in prod[s["id"]] and g not in incoming.get(s["id"], set()) and g not in imports:
                out.append(_f("disconnected_economy", "fail", [s["id"], g], {"missingEssential": g}, {},
                              "no local producer and no trade link brings this essential", s.get("anchor")))
    consumed = set(ESSENTIALS) | {"trade_capacity", "safety"}
    for s in w["settlements"]:
        for o in s["occupations"]:
            consumed |= set(OCCUPATIONS[o["occupation"]].get("inputs", {}))
    traded = {t["good"] for t in w["trade"]}
    for s in w["settlements"]:
        for g in sorted(prod[s["id"]] - consumed - traded):
            out.append(_f("product_dead_end", "info", [s["id"], g], {}, {}, "made here but nobody uses or buys it", s.get("anchor")))
    return out


def check_history(w):
    out = []
    years = {e["id"]: e["year"] for e in w["history"]}
    for e in w["history"]:
        for c in e["causeIds"]:
            if c == e["id"] or (c in years and years[c] > e["year"]):
                out.append(_f("contradictory_event", "fail", [e["id"], c], {"eventYear": e["year"], "causeYear": years.get(c)}, {},
                              "an event's cause happens after it"))
            if c not in years:
                out.append(_f("contradictory_event", "fail", [e["id"], c], {}, {}, "cause refers to an event that never happened"))
    for t in w["traces"]:
        if t["eventId"] in years and t["year"] < years[t["eventId"]]:
            out.append(_f("contradictory_event", "fail", [t["id"], t["eventId"]], {}, {}, "trace dated before its event"))
    return out


def check_content(w):
    out = []
    use = Counter()
    for key in ("settlements", "traces", "resources", "encounters", "markers", "utilities", "caches"):
        for x in w.get(key, []):
            if x.get("region"):
                use[x["region"]] += 1
    for lm in w["landmarks"]:
        use[lm["region"]] += 1
    for d in w["discoveries"]:
        use[d["payoff"]["region"]] += 2
        for c in d["clues"]:
            use[c["region"]] += 1
    for r in w["regions"]:
        if r["id"] != w["spawn"]["region"] and use[r["id"]] == 0:
            out.append(_f("stale_region", "warn", [r["id"]], {"reasonsToVisit": 0}, {"min": 1}, "nothing here to find or do", r.get("anchor")))
    want = max(3, len(w["regions"]) // 3)
    if len(w["discoveries"]) < want:
        out.append(_f("low_discovery_density", "warn", [w["worldId"]], {"discoveries": len(w["discoveries"])}, {"min": want}))
    for d in w["discoveries"]:
        srcs = {c["source"] for c in d["clues"]}
        if len(d["clues"]) < 3 or len(srcs) < 2:
            out.append(_f("clue_shortage", "fail", [d["id"]], {"clues": len(d["clues"]), "sources": len(srcs)},
                          {"minClues": 3, "minSources": 2}, "PR #133 rule: at least 3 clues from at least 2 sources"))
    kinds = Counter(d["payoff"]["kind"] for d in w["discoveries"])
    if w["discoveries"] and kinds.most_common(1)[0][1] / len(w["discoveries"]) > 0.5 and len(w["discoveries"]) >= 4:
        out.append(_f("payoff_monotony", "warn", [w["worldId"]], {"share": round(kinds.most_common(1)[0][1] / len(w["discoveries"]), 2)},
                      {"maxShare": 0.5}))
    if not any(c["visibleChanges"] for c in w["consequences"]):
        out.append(_f("no_revisit_change", "warn", [w["worldId"]], {}, {}, "nothing the player can do here changes what a return visit shows"))
    main = next((l for l in w["landmarks"] if l.get("main")), None)
    if main and w["grid"]["mode"] == "procedural" and w.get("_elev"):
        sp = w["spawn"]["pos"]
        eye = terrain_height(w, sp) + 1.6
        top = terrain_height(w, main["pos"]) + main["heightM"]
        L = math.hypot(main["pos"][0] - sp[0], main["pos"][1] - sp[1])
        blocked = False
        for k in range(1, 20):
            t = k / 20
            p = (sp[0] + t * (main["pos"][0] - sp[0]), sp[1] + t * (main["pos"][1] - sp[1]))
            if terrain_height(w, p) > eye + t * (top - eye):
                blocked = True
                break
        if blocked or L > 180:
            out.append(_f("landmark_not_visible", "warn", [main["id"]], {"distanceM": round(L, 1), "heightM": main["heightM"]}, {},
                          "the world's main landmark cannot be seen from the spawn point (identity in seconds)", main.get("anchor")))
    return out


def check_canon(w, spec=None):
    out = []
    for key, oid, text in _all_text(w):
        low = text.lower()
        for t in FORBIDDEN_THEMES:
            if t in low or t.replace("_", " ") in low:
                out.append(_f("canon_violation", "fail", [oid], {"field": key, "theme": t}, {},
                              "generated content touches a campaign thread it does not own"))
    if w["canonStatus"] == "canon_reference":
        for key in ("settlements", "discoveries", "traces", "jobs", "markers", "species", "encounters"):
            for x in w.get(key, []):
                if not x.get("anchor") and not x.get("proposal"):
                    out.append(_f("canon_violation", "fail", [x.get("id") or x.get("jobId")], {"field": key}, {},
                                  "non-canon record in a canon world is not labelled proposal"))
    if w["canonStatus"] == "hypothetical" and str(w["worldId"]).startswith("W"):
        out.append(_f("canon_violation", "fail", [w["worldId"]], {}, {}, "hypothetical world uses a canon id"))
    if spec is not None:
        anc = spec.get("anchors", {})
        jobs = {j["jobId"]: j for j in w["jobs"] if j.get("anchor")}
        for j in anc.get("jobs", []):
            got = jobs.get(j["jobId"])
            if got is None or {k: v for k, v in got.items() if k != "anchor"} != j:
                out.append(_f("canon_violation", "fail", [j["jobId"]], {}, {}, "an anchored canon job changed"))
        marks = {m["id"]: m for m in w["markers"] if m.get("anchor")}
        for m in anc.get("markers", []):
            got = marks.get(m["id"])
            if got is None or {k: v for k, v in got.items() if k not in ("anchor", "derivedPos")} != m:
                out.append(_f("canon_violation", "fail", [m["id"]], {}, {}, "an anchored canon marker changed"))
        if w.get("_anchorSnapshot"):
            for fid, rr in w["_anchorSnapshot"].items():
                f = next((x for x in w["footprints"] if x["id"] == fid), None)
                if f is None or f["rect"] != rr:
                    out.append(_f("canon_violation", "fail", [fid], {}, {}, "an imported anchored footprint moved"))
    for sp in w.get("species", []):
        if sp.get("earthAnimal"):
            out.append(_f("earth_animal", "fail", [sp["id"]], {}, {}, "Terry, Dec 29: no Earth animals"))
    return out


def check_spatial(w):
    cs = corridors(w)
    water_ok_kinds = set()
    fps = w["footprints"]
    hazards = w["hazards"]
    out = []
    out += S.check_footprints(fps, w.get("contactExceptions", []))
    out += S.check_corridors(cs, fps, hazards, w.get("contactExceptions", []))
    out += S.check_zones(w["zones"], w["spawn"]["pos"], w["safeSpawnRadiusM"], hazards, w.get("decks", []))
    out += S.check_items(w.get("items", []) + [{"id": c["id"], "pos": c["pos"]} for c in w.get("caches", [])], w["walkable"] + w.get("decks", []), cs)
    out += S.check_moving(w.get("agents", []), fps, w.get("contactExceptions", []))
    stilts = w["archetype"] in ("flooded_city", "ocean_platforms", "toxic_marsh", "fungal_canopy")
    for f in fps:
        if f.get("pinned") or stilts:
            continue
        for h in hazards:
            if S.point_in_rect((f["rect"]["cx"], f["rect"]["cz"]), h["rect"]):
                out.append({"code": "footprint_on_hazard", "severity": "warn", "subjects": [f["id"], h["id"]], "measured": {},
                            "threshold": {}, "note": "a building stands in a hazard with no stilts rule", "anchored": False})
                break
    for x in out:
        x.setdefault("anchored", False)
    return out


def validate(w, spec=None) -> list[dict]:
    out = []
    out += check_reachability(w)
    out += check_dependencies(w)
    out += check_economy(w)
    out += check_history(w)
    out += check_content(w)
    out += check_canon(w, spec)
    out += check_spatial(w)
    return sorted(out, key=lambda f: (f["code"], f["subjects"]))


def summarize(findings) -> dict:
    c = Counter(f["code"] for f in findings)
    sev = Counter(f["severity"] for f in findings)
    return {"byCode": dict(sorted(c.items())), "bySeverity": dict(sorted(sev.items())),
            "verdict": "fail" if sev.get("fail") else ("warn" if sev.get("warn") else "pass")}


# --- batch-level repetition ----------------------------------------------------------------------
IDENTITY_KEYS = ("landmark", "sky", "palette", "soundBed", "signatureVerb")


def identity_similarity(a: dict, b: dict) -> float:
    ia, ib = a["identity"], b["identity"]
    same = sum(1 for k in IDENTITY_KEYS if ia.get(k) == ib.get(k)) / len(IDENTITY_KEYS)
    ba = Counter(r["biome"] for r in a["regions"])
    bb = Counter(r["biome"] for r in b["regions"])
    keys = set(ba) | set(bb)
    dot = sum(ba[k] * bb[k] for k in keys)
    na = math.sqrt(sum(v * v for v in ba.values())) or 1
    nb = math.sqrt(sum(v * v for v in bb.values())) or 1
    cos = dot / (na * nb)
    arch = 1.0 if a["archetype"] == b["archetype"] else 0.0
    return round(0.6 * same + 0.25 * cos + 0.15 * arch, 4)


def check_repetition(worlds: list[dict], threshold: float = 0.8) -> dict:
    pairs = []
    for i in range(len(worlds)):
        for j in range(i + 1, len(worlds)):
            s = identity_similarity(worlds[i], worlds[j])
            if s >= threshold:
                pairs.append({"a": worlds[i]["worldId"], "b": worlds[j]["worldId"], "similarity": s})
    nearest = []
    for i, a in enumerate(worlds):
        best = max((identity_similarity(a, b) for j, b in enumerate(worlds) if j != i), default=0.0)
        nearest.append(best)
    lm = Counter(w["identity"]["landmark"] for w in worlds)
    jobs = Counter(tuple(tuple(s["verb"] for s in j["steps"]) for j in sorted(w["jobs"], key=lambda j: j["jobId"])) for w in worlds)
    fullsig = Counter(tuple(w["identity"].get(k) for k in IDENTITY_KEYS) for w in worlds)
    sims = [identity_similarity(worlds[i], worlds[j]) for i in range(len(worlds)) for j in range(i + 1, len(worlds))]
    return {
        "threshold": threshold,
        "pairsAtOrAboveThreshold": len(pairs),
        "pairsAtOrAbove": {str(t): sum(1 for x in sims if x >= t) for t in (0.5, 0.6, 0.7)},
        "examplePairs": sorted(pairs, key=lambda p: -p["similarity"])[:10],
        "meanNearestSimilarity": round(sum(nearest) / max(1, len(nearest)), 4),
        "maxNearestSimilarity": round(max(nearest, default=0.0), 4),
        "landmarkReuseTop": lm.most_common(5),
        "distinctFullIdentities": len(fullsig),
        "jobStructureDistinct": len(jobs),
        "jobStructureMostCommonShare": round(jobs.most_common(1)[0][1] / max(1, len(worlds)), 3) if jobs else 0.0,
    }
