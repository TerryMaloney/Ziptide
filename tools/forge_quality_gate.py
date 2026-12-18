#!/usr/bin/env python3
"""Pilot 27 quality validators: human scale, skiff and ship runs, journeys and rooms, interface,
performance attribution. Every report is wrapped in an evidence envelope (forge_quality/evidence.py).

Commands:
  check FILE... [--json-out OUT] [--only SECTION] [--quiet]
                                                     run validators for every section present; exit 1 on
                                                     a critical or major finding (--quiet hides minor/info)
  telemetry LOG --geometry EXPORT --kind headset_log|editor_run --out DOC
                                                     turn ZIPTIDE: QTICK log lines into skiff/ship runs
  selftest                                           run every broken fixture and every clean fixture and
                                                     print the detection matrix; exit 1 if a validator
                                                     missed its defect or flagged a clean fixture
  fixtures --write DIR | --list                      write or list the fixtures
  profiles                                           print the default player body profiles
  envelope-check FILE                                check a report's envelope is complete and honest

A pass never covers rendered, packaged, headset or human acceptance unless the envelope's
verification_method says so, and only human acceptance closes a headset complaint.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from forge_quality import evidence, fixtures, runner  # noqa: E402

REPO = Path(__file__).resolve().parent.parent


def cmd_check(files, json_out, only, quiet) -> int:
    worst = 0
    results = []
    for f in files:
        doc = json.loads(Path(f).read_text(encoding="utf-8"))
        for res in runner.run_document(doc, source=Path(f), repo=REPO, only=only or ()):
            res["source_file"] = str(f)
            results.append(res)
            env = res["envelope"]
            print("%s  %-26s %s  method=%s" % (res["status"].upper(), env["validator"], Path(f).name,
                                                env["verification_method"]))
            for r in res["reports"]:
                for fd in r["findings"]:
                    if fd["severity"] in ("critical", "major") or not quiet:
                        print("   [%s] %s %s: %s" % (fd["severity"], r["subject"], fd["signature"], fd["message"]))
            if res["status"] == "fail":
                worst = 1
    if json_out:
        Path(json_out).write_text(json.dumps({"results": results}, indent=2) + "\n", encoding="utf-8")
    return worst


def selftest(verbose=True) -> int:
    bad = 0
    for name, fn in fixtures.ALL.items():
        got = set()
        for res in runner.run_document(fn()):
            got |= set(res["blocking_signatures"])
        exp = set(fixtures.EXPECTED[name])
        missed, extra = sorted(exp - got), sorted(got - exp)
        ok = not missed and not extra
        bad += 0 if ok else 1
        if verbose:
            print("%-4s %-34s expected=%-3d detected=%-3d%s%s" % (
                "OK" if ok else "FAIL", name, len(exp), len(got & exp),
                ("  MISSED " + ",".join(missed)) if missed else "", ("  UNEXPECTED " + ",".join(extra)) if extra else ""))
    return 1 if bad else 0


_LONG_LISTS = ("ticks", "samples")


def _walk_long_lists(node, visit):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in _LONG_LISTS and isinstance(v, list) and v and isinstance(v[0], dict):
                visit(node, k)
            else:
                _walk_long_lists(v, visit)
    elif isinstance(node, list):
        for v in node:
            _walk_long_lists(v, visit)


def _has_ticks(doc) -> bool:
    found = []
    _walk_long_lists(doc, lambda parent, key: found.append(key))
    return bool(found)


def _ticks_per_line(doc) -> str:
    """JSON with every tick or pose sample on its own line (valid JSON, about a third the size of indent=2)."""
    marker = "\u0000TICKS%d\u0000"
    stash = []
    clone = json.loads(json.dumps(doc))

    def visit(parent, key):
        stash.append(parent[key])
        parent[key] = marker % (len(stash) - 1)

    _walk_long_lists(clone, visit)
    text = json.dumps(clone, indent=2)
    for i, rows in enumerate(stash):
        body = "[\n" + ",\n".join("        " + json.dumps(t, separators=(",", ":")) for t in rows) + "\n      ]"
        text = text.replace(json.dumps(marker % i), body)
    return text


def cmd_hud_sweep(path: str, config_id: str, on: str, gaps: str, dwells: str) -> int:
    from forge_quality import interface
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    hud = doc["interface"]["hud"]
    cfgs = hud.get("configs") or [hud["config"]]
    base = next((c for c in cfgs if c.get("id") == config_id), cfgs[0]) if config_id else cfgs[0]
    nums = lambda s: [float(x) for x in s.split(",")]  # noqa: E731
    rows = interface.sweep_hud(hud, base, nums(on), nums(gaps), nums(dwells))
    print("base config %s; %d trajectories" % (base.get("id", "?"), len(hud.get("trajectories", []))))
    print("%6s %6s %6s  %s" % ("show", "hide", "dwell", "blocking"))
    for r in rows:
        print("%6.0f %6.0f %6.2f  %s" % (r["on_angle"], r["off_angle"], r["dwell_s"], ", ".join(r["blocking"]) or "pass"))
    passing = [r for r in rows if not r["blocking"]]
    print("%d of %d settings pass every trajectory (modelled poses: a tuning range, not a headset result)" % (len(passing), len(rows)))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("files", nargs="+")
    c.add_argument("--json-out")
    c.add_argument("--only", action="append")
    c.add_argument("--quiet", action="store_true")
    sub.add_parser("selftest")
    fx = sub.add_parser("fixtures")
    fx.add_argument("--write", metavar="DIR")
    fx.add_argument("--list", action="store_true")
    sub.add_parser("profiles")
    ec = sub.add_parser("envelope-check")
    ec.add_argument("file")
    tl = sub.add_parser("telemetry")
    tl.add_argument("log")
    tl.add_argument("--geometry", required=True)
    tl.add_argument("--kind", required=True, choices=("headset_log", "editor_run"))
    tl.add_argument("--out", required=True)
    hs = sub.add_parser("hud-sweep", help="grid of HUD show angle, hysteresis gap and dwell against the trajectories")
    hs.add_argument("file")
    hs.add_argument("--config", default="")
    hs.add_argument("--on", default="25,30,35,40,45,50")
    hs.add_argument("--gaps", default="0,10,15,20")
    hs.add_argument("--dwells", default="0,0.12,0.3")
    a = ap.parse_args(argv)
    if a.cmd == "hud-sweep":
        return cmd_hud_sweep(a.file, a.config, a.on, a.gaps, a.dwells)
    if a.cmd == "telemetry":
        from forge_quality import telemetry
        geo = json.loads(Path(a.geometry).read_text(encoding="utf-8"))
        doc = telemetry.build(Path(a.log).read_text(encoding="utf-8", errors="replace").splitlines(), geo, a.kind)
        doc["provenance"]["telemetry_sha256"] = evidence.sha256_file(Path(a.log))
        doc["provenance"]["geometry_sha256"] = evidence.sha256_file(Path(a.geometry))
        Path(a.out).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
        n = sum(len(doc.get(k, {}).get("runs", [])) for k in ("skiff_runs", "ship_runs"))
        print("wrote %s: %d run(s), %d line(s) skipped, method=%s" % (a.out, n, doc["provenance"]["telemetry_lines_skipped"],
                                                                      evidence.method_for_document(doc)))
        return 0
    if a.cmd == "check":
        return cmd_check(a.files, a.json_out, a.only, a.quiet)
    if a.cmd == "selftest":
        return selftest()
    if a.cmd == "fixtures":
        if a.list or not a.write:
            print("\n".join(fixtures.ALL))
            return 0
        d = Path(a.write)
        d.mkdir(parents=True, exist_ok=True)
        for name, fn in fixtures.ALL.items():
            doc = fn()
            # Tick-by-tick runs are long; write them one tick per line so diffs stay readable.
            text = json.dumps(doc, indent=2) if not _has_ticks(doc) else _ticks_per_line(doc)
            (d / (name + ".json")).write_text(text + "\n", encoding="utf-8")
        print("wrote %d fixtures to %s" % (len(fixtures.ALL), d))
        return 0
    if a.cmd == "profiles":
        from forge_quality.humanscale import DEFAULT_PROFILES, profile_table
        print(json.dumps(profile_table(list(DEFAULT_PROFILES.values())), indent=2))
        return 0
    data = json.loads(Path(a.file).read_text(encoding="utf-8"))
    errs = []
    for res in data.get("results", [data]):
        errs += evidence.validate_envelope(res.get("envelope", res))
    print("\n".join(errs) if errs else "envelope ok")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
