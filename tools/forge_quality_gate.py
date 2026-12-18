#!/usr/bin/env python3
"""Pilot 27 quality validators: human scale, skiff and ship runs, journeys and rooms, interface,
performance attribution. Every report is wrapped in an evidence envelope (forge_quality/evidence.py).

Commands:
  check FILE... [--json-out OUT] [--only SECTION]   run validators for every section present; exit 1 on
                                                     a critical or major finding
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
    a = ap.parse_args(argv)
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
            (d / (name + ".json")).write_text(json.dumps(fn(), indent=2) + "\n", encoding="utf-8")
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
