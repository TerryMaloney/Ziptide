"""Run the factory: one world, the 100-world batch, the identity allocator, and the named demos."""

from __future__ import annotations

import copy
import hashlib
import json
import statistics
import time
from pathlib import Path

from . import save as SV
from . import simulate as SIM
from .generate import finalize, generate
from .repair import repair
from .rng import Stream
from .spec import canonical_json, with_defaults
from .tables import ARCHETYPES, PALETTES, SIGNATURE_VERBS, SKIES, SOUND_BEDS
from .validate import IDENTITY_KEYS, check_repetition, identity_similarity, summarize, validate


def world_hash(w: dict) -> str:
    return hashlib.sha256(canonical_json(finalize(w)).encode("utf-8")).hexdigest()[:16]


def build(spec: dict, seed: int, repo_root=None, do_repair=True):
    w = generate(spec, seed, repo_root)
    w["_anchorSnapshot"] = {f["id"]: dict(f["rect"]) for f in w["footprints"] if f.get("pinned")}
    raw = validate(w, spec)
    log = repair(w, spec) if do_repair else []
    final = validate(w, spec)
    return w, raw, final, log


def run_world(spec: dict, seed: int, repo_root=None, sim_days=(30, 400), check_regen=True) -> dict:
    t0 = time.perf_counter()
    w, raw, final, log = build(spec, seed, repo_root)
    t_gen = time.perf_counter() - t0
    rec = {"worldId": w["worldId"], "archetype": w["archetype"], "chapter": w["chapter"], "seed": seed,
           "canonStatus": w["canonStatus"], "identity": w["identity"],
           "counts": {k: len(w.get(k, [])) for k in ("regions", "routes", "settlements", "utilities", "trade",
                                                       "history", "traces", "species", "encounters", "discoveries",
                                                       "jobs", "consequences", "footprints", "agents")},
           "raw": summarize(raw), "final": summarize(final), "repairs": len(log),
           "finalFindings": [f for f in final if f["severity"] in ("fail", "warn")][:40],
           "timingMs": {"generateValidateRepair": round(t_gen * 1000, 1)}}
    if check_regen:
        w2, _, _, _ = build(spec, seed, repo_root)
        rec["deterministic"] = world_hash(w) == world_hash(w2)
    rec["hash"] = world_hash(w)
    # Simulation: 30 visible days, apply every restore consequence, then a long absence.
    t1 = time.perf_counter()
    st0 = SIM.init_state(w)
    st1 = SIM.advance(w, st0, sim_days[0])
    vis = []
    for j in w["jobs"]:
        if j.get("restores"):
            vis += SIM.apply_flag(w, st1, j["completionFlag"])
    st2 = SIM.advance(w, st1, sim_days[1])
    rec["timingMs"]["simulate"] = round((time.perf_counter() - t1) * 1000, 1)
    rec["sim"] = {"opsPerDayDaily": round(st1["ops"] / max(1, sim_days[0]), 1),
                  "opsLongAbsence": st2["ops"] - st1["ops"],
                  "immediateVisibleChanges": vis[:6], "returnVisitDiff": SIM.visit_diff(w, st1, st2)[:8],
                  "eventsLogged": st2["eventCount"], "eventRing": len(st2["events"])}
    # Save round trip.
    sv = SV.make_save(w, st2, [{"id": w["settlements"][0]["id"], "field": "playerNote", "value": "helped"}] if w["settlements"] else [])
    w_re, _, _, _ = build(spec, seed, repo_root)
    loaded, sim_loaded, slog = SV.load(json.loads(json.dumps(sv)), finalize(w_re))
    rec["saveRoundTrip"] = (sim_loaded == json.loads(json.dumps(st2))) and not loaded["_orphans"]
    rec["_world"] = w
    rec["_state"] = st2
    return rec


# --- synthetic specs and the identity allocator ------------------------------------------------
def synthetic_specs(n: int = 100, master_seed: int = 65) -> list[tuple[dict, int]]:
    st = Stream(master_seed, "batch", "specs")
    arch = sorted(ARCHETYPES)
    out = []
    for i in range(n):
        ch = 1 + (i * 12) // n
        abil = ["walk", "bridge"] + (["climb"] if ch >= 3 else []) + (["zipline"] if ch >= 5 else [])
        spec = {"schema": "ziptide.world_spec/1", "worldId": f"T{i + 1:03d}", "name": f"Test world {i + 1}",
                "canonStatus": "synthetic_test", "chapter": ch, "archetype": arch[i % len(arch)] if i < len(arch) else st.choice(arch),
                "size": st.randint(8, 16), "historyDepth": st.randint(2, 5), "abilities": abil}
        out.append((spec, st.randint(1, 10_000_000)))
    return out


def allocate_identities(specs: list[dict], seed: int = 65, candidates: int = 160) -> list[dict]:
    """Greedy max-min allocator: each world takes the candidate identity farthest from all earlier ones.
    Catalogue-level, deterministic; a world's spec can pin any axis and the allocator respects it."""
    chosen = []
    out = []
    for k, spec in enumerate(specs):
        s = with_defaults(spec)
        arch = ARCHETYPES[s["archetype"]]
        st = Stream(seed, "allocator", spec["worldId"])
        best, best_score = None, -1.0
        for c in range(candidates):
            cand = {"landmark": st.choice(arch["landmarks"]),
                    "sky": st.choice(SKIES if s["sky"] != "none" else ["cavern_glow", "starless_black"]),
                    "palette": st.choice(PALETTES), "soundBed": st.choice(SOUND_BEDS),
                    "signatureVerb": st.choice(SIGNATURE_VERBS)}
            cand.update(spec.get("identity", {}))
            if not chosen:
                score = 1.0
            else:
                score = min(sum(1 for key in IDENTITY_KEYS if cand[key] != o[key]) / len(IDENTITY_KEYS) for o in chosen)
            if score > best_score:
                best, best_score = cand, score
        chosen.append(best)
        sp = copy.deepcopy(spec)
        sp["identity"] = best
        out.append(sp)
    return out


def run_batch(n=100, master_seed=65, allocate=False, repo_root=None) -> dict:
    pairs = synthetic_specs(n, master_seed)
    specs = [p[0] for p in pairs]
    if allocate:
        specs = allocate_identities(specs, master_seed)
    recs = []
    for spec, (_, seed) in zip(specs, pairs):
        recs.append(run_world(spec, seed, repo_root))
    worlds = [r["_world"] for r in recs]
    raw_codes, final_codes = {}, {}
    for r in recs:
        for k, v in r["raw"]["byCode"].items():
            raw_codes[k] = raw_codes.get(k, 0) + v
        for k, v in r["final"]["byCode"].items():
            final_codes[k] = final_codes.get(k, 0) + v
    worlds_with = lambda key, code: sum(1 for r in recs if code in r[key]["byCode"])
    summary = {
        "schema": "ziptide.world_factory_batch/1",
        "worlds": len(recs), "masterSeed": master_seed, "identityAllocator": allocate,
        "rawFindingsByCode": dict(sorted(raw_codes.items())),
        "finalFindingsByCode": dict(sorted(final_codes.items())),
        "worldsWithCode": {c: {"raw": worlds_with("raw", c), "final": worlds_with("final", c)}
                           for c in sorted(set(raw_codes) | set(final_codes))},
        "worldsFailingRaw": sum(1 for r in recs if r["raw"]["verdict"] == "fail"),
        "worldsFailingFinal": sum(1 for r in recs if r["final"]["verdict"] == "fail"),
        "repairsTotal": sum(r["repairs"] for r in recs),
        "deterministicRegeneration": sum(1 for r in recs if r.get("deterministic")),
        "saveRoundTrip": sum(1 for r in recs if r["saveRoundTrip"]),
        "repetition": check_repetition(worlds),
        "timingMs": {"medianGenerateValidateRepair": statistics.median(r["timingMs"]["generateValidateRepair"] for r in recs),
                     "medianSimulate430Days": statistics.median(r["timingMs"]["simulate"] for r in recs),
                     "note": "CPython on a cloud container; not a Quest measurement"},
        "simOps": {"medianOpsPerDay": statistics.median(r["sim"]["opsPerDayDaily"] for r in recs),
                   "maxOpsPerDay": max(r["sim"]["opsPerDayDaily"] for r in recs),
                   "medianOpsLongAbsence400Days": statistics.median(r["sim"]["opsLongAbsence"] for r in recs)},
        "worldsWithVisibleReturnChange": sum(1 for r in recs if r["sim"]["returnVisitDiff"]),
        "entityMedians": {k: statistics.median(r["counts"][k] for r in recs) for k in recs[0]["counts"]},
    }
    for r in recs:
        r.pop("_world", None)
        r.pop("_state", None)
    return {"summary": summary, "worlds": recs}
