#!/usr/bin/env python3
"""Pilot 65 world factory CLI. Offline, report-only, standard library. Never edits canon or Unity.

  python3 tools/world_factory_check.py generate SPEC.json [--seed N] [--json OUT] [--no-repair]
  python3 tools/world_factory_check.py batch [--count 100] [--allocate] [--json OUT] [--md OUT]
  python3 tools/world_factory_check.py named [--json OUT]          # W001, W002 references + HX01-HX03
  python3 tools/world_factory_check.py worldspec-scan [--json OUT]  # read-only spatial scan of docs/worldspecs
  python3 tools/world_factory_check.py universe-demo [--json OUT]  # W002 pumps -> W001 water, visits over time
  python3 tools/world_factory_check.py selftest                    # 19 broken fixtures
  python3 tools/world_factory_check.py golden-vectors [--json OUT] # RNG vectors for a C# port
  python3 -m unittest discover -s tools/world_factory/tests -v

Exit codes: 0 ok (report written) · 1 operational error · 2 selftest failed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from world_factory import simulate as SIM  # noqa: E402
from world_factory.batch import build, run_batch, run_world  # noqa: E402
from world_factory.fixtures import selftest  # noqa: E402
from world_factory.generate import finalize, generate  # noqa: E402
from world_factory.report import batch_md, named_md, scan_md  # noqa: E402
from world_factory.rng import Stream, fnv1a64, key_seed, splitmix64  # noqa: E402
from world_factory.spec import load_spec  # noqa: E402
from world_factory.validate import summarize, validate, check_spatial  # noqa: E402

SPECS = ROOT / "docs/production/world_factory/specs"


def _write(path, obj):
    if path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def cmd_generate(a):
    spec = load_spec(a.spec)
    if a.no_repair:
        w = generate(spec, a.seed, ROOT)
        findings = validate(w, spec)
        log = []
    else:
        w, _, findings, log = build(spec, a.seed, ROOT)
    out = {"world": finalize(w), "findings": findings, "summary": summarize(findings), "repairs": log}
    _write(a.json, out)
    print(json.dumps(out["summary"]))
    return 0


def cmd_batch(a):
    res = run_batch(a.count, a.master_seed, allocate=a.allocate)
    _write(a.json, res)
    _write(a.md, batch_md(res))
    print(json.dumps({k: res["summary"][k] for k in ("worlds", "worldsFailingRaw", "worldsFailingFinal",
                                                       "deterministicRegeneration", "saveRoundTrip")}))
    return 0


def cmd_named(a):
    recs = []
    for f in sorted(SPECS.glob("*.json")):
        spec = load_spec(f)
        r = run_world(spec, 65, ROOT)
        w = r.pop("_world")
        r.pop("_state")
        r["allFinalFindings"] = validate(w, spec)
        r["consequences"] = w["consequences"]
        r["jobs"] = w["jobs"]
        recs.append(r)
    _write(a.json, recs)
    _write(a.md, named_md(recs))
    for r in recs:
        print(r["worldId"], r["raw"]["verdict"], "->", r["final"]["verdict"], r["final"]["byCode"])
    return 0


def cmd_scan(a):
    """Read-only spatial scan of every docs/worldspecs/*.spec.json, through a minimal import spec."""
    out = []
    for f in sorted((ROOT / "docs/worldspecs").glob("*.spec.json")):
        spec = {"schema": "ziptide.world_spec/1", "worldId": f.stem.split(".")[0], "name": f.stem, "canonStatus": "canon_reference",
                "canonSources": [str(f.relative_to(ROOT))], "chapter": 1, "archetype": "flooded_city",
                "worldspecImport": str(f.relative_to(ROOT))}
        w = generate(spec, 0, ROOT)
        findings = [x for x in check_spatial(w) if x.get("anchored") or x["code"] == "item_off_walkable"]
        out.append({"worldspec": str(f.relative_to(ROOT)), "findings": findings, "summary": summarize(findings)})
    _write(a.json, out)
    _write(a.md, scan_md(out))
    for o in out:
        print(o["worldspec"], o["summary"])
    return 0


def cmd_universe(a):
    worlds = {}
    for wid, fname in (("W001", "W001_toxic_venice.reference.json"), ("W002", "W002_dry_cistern.reference.json")):
        spec = load_spec(SPECS / fname)
        worlds[wid], _, _, _ = build(spec, 65, ROOT)
    w1 = worlds["W001"]
    local = {j["restores"]: j["completionFlag"] for j in w1["jobs"] if j.get("restores")}
    scenarios = [
        ("S0 nothing restored", []),
        ("S1 relay re-seated (canon job flag)", ["toxiccity_complete"]),
        ("S2 S1 + Dry Cistern pumps restarted (cross-world import, proposal)", ["toxiccity_complete", "@W002_COMPLETE"]),
        ("S3 S2 + local power restored (proposal job)", ["toxiccity_complete", "@W002_COMPLETE", local.get("util:power")]),
        ("S4 S3 + local water restored (proposal job)", ["toxiccity_complete", "@W002_COMPLETE", local.get("util:power"), local.get("util:water")]),
    ]
    rows = []
    for name, flags in scenarios:
        u = SIM.Universe()
        u.add(w1)
        u.add(worlds["W002"])
        u.day = 3
        st = u.visit("W001")
        for f in [x for x in flags if x]:
            if f.startswith("@"):
                u.visit("W002")
                SIM.apply_flag(worlds["W002"], u.states["W002"], f[1:], u)
            else:
                SIM.apply_flag(w1, u.states["W001"], f, u)
        before = json.loads(json.dumps(u.states["W001"]))
        u.day = 60
        after = u.visit("W001")
        rows.append({"scenario": name, "flags": [x for x in flags if x], "day": 60, "settlements": _snap(w1, after),
                     "returnVisitDiff": SIM.visit_diff(w1, before, after)})
    u = SIM.Universe()
    u.add(worlds["W002"])
    u.day = 400
    st2 = u.visit("W002")
    dormant = {"event": "W002 never visited until day 400: generated, then caught up from day 0", "settlements": _snap(worlds["W002"], st2),
               "utilities": st2["utilities"], "eventsInRing": len(st2["events"]), "ruleEvaluations": st2["ops"]}
    _write(a.json, {"schema": "ziptide.universe_demo/1",
                    "label": "DEMONSTRATED (prototype run). Settlements and consequences in W001/W002 are PROPOSALS, not canon; "
                             "only the two completion flags and the pumps-feed-the-city premise come from the READMEs.",
                    "scenariosAtDay60": rows, "dormantCatchUp": dormant})
    for r in rows:
        print(r["scenario"], {k: v["band"] for k, v in r["settlements"].items()})
    return 0


def _snap(w, st):
    names = {s["id"]: s["name"] for s in w["settlements"]}
    return {names[k]: {"population": round(v["population"]), "prosperity": round(v["prosperity"], 2), "band": SIM.band(v["prosperity"])}
            for k, v in sorted(st["settlements"].items())}


def cmd_selftest(a):
    res = selftest(ROOT)
    bad = [r for r in res if not r["ok"]]
    for r in res:
        print(("ok  " if r["ok"] else "FAIL"), r["id"])
    _write(a.json, res)
    return 2 if bad else 0


def cmd_golden(a):
    vec = {"schema": "ziptide.rng_golden_vectors/1",
           "about": "Reproduce these in the C# port before trusting any regenerated world.",
           "fnv1a64": {t: format(fnv1a64(t), "016x") for t in ("", "a", "ziptide", "65|geography/seeds")},
           "key_seed(65,'settlements','R03')": format(key_seed(65, "settlements", "R03"), "016x"),
           "splitmix64(0) first 3 outputs": [], "Stream(65,'history','eras') first 5 u64": [],
           "Stream(65,'history','eras') randint(1,6) x5": []}
    s = 0
    for _ in range(3):
        s, o = splitmix64(s)
        vec["splitmix64(0) first 3 outputs"].append(format(o, "016x"))
    st = Stream(65, "history", "eras")
    vec["Stream(65,'history','eras') first 5 u64"] = [format(st.u64(), "016x") for _ in range(5)]
    st = Stream(65, "history", "eras")
    vec["Stream(65,'history','eras') randint(1,6) x5"] = [st.randint(1, 6) for _ in range(5)]
    _write(a.json, vec)
    print(json.dumps(vec, indent=1))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate"); g.add_argument("spec"); g.add_argument("--seed", type=int, default=65)
    g.add_argument("--json"); g.add_argument("--no-repair", action="store_true"); g.set_defaults(fn=cmd_generate)
    b = sub.add_parser("batch"); b.add_argument("--count", type=int, default=100); b.add_argument("--master-seed", type=int, default=65)
    b.add_argument("--allocate", action="store_true"); b.add_argument("--json"); b.add_argument("--md"); b.set_defaults(fn=cmd_batch)
    n = sub.add_parser("named"); n.add_argument("--json"); n.add_argument("--md"); n.set_defaults(fn=cmd_named)
    s = sub.add_parser("worldspec-scan"); s.add_argument("--json"); s.add_argument("--md"); s.set_defaults(fn=cmd_scan)
    u = sub.add_parser("universe-demo"); u.add_argument("--json"); u.set_defaults(fn=cmd_universe)
    t = sub.add_parser("selftest"); t.add_argument("--json"); t.set_defaults(fn=cmd_selftest)
    v = sub.add_parser("golden-vectors"); v.add_argument("--json"); v.set_defaults(fn=cmd_golden)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except Exception as e:  # operational error, report and exit 1
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    sys.exit(main())
