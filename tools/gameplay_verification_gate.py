#!/usr/bin/env python3
"""Gameplay verification for the first two worlds: contracts, evidence and verdicts.

Reads the measurement contracts (docs/production/gameplay_verification/
gameplay_verification_contracts.json) and Unity NUnit result files. Each EditMode or PlayMode
fixture prints one "ZIPTIDE_GV {...}" record per scenario into its test output; this tool
admits a record only when the test that printed it passed, is listed as that scenario's
fixture, and ran in the mode its kind claims. Static analysis and design intent are shown but
never pass. Verdicts per scenario and world: PASS, FAIL, INCOMPLETE or CONFLICT.

Commands
  check          (default) validate the contract library: every fixture is a real test,
                 every Forge metric exists, no unmeasured kind can pass. CI runs this.
  report         judge evidence:  report --nunit editmode-results.xml [--nunit playmode-results.xml]
                 [--static notes.jsonl] [--world W001] [--json out.json] [--require-pass]
  forge-metrics  scene-level measured numbers for one world in Game Forge metric names, for
                 game_forge_report.py to import: forge-metrics --nunit playmode-results.xml --world W001

Exit codes: 0 ok, 1 could not run, 2 contracts invalid (check) or, with --require-pass, a
scenario that is not PASS (report). Standard library only; never opens Unity.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gameplay_verification import (  # noqa: E402
    CONTRACTS_PATH,
    GameplayVerificationError,
    check_contracts,
    forge_metrics,
    judge,
    load_contracts,
    read_jsonl,
    read_nunit,
)


def _records(args: argparse.Namespace):
    records = read_nunit(Path(p) for p in (args.nunit or []))
    records += read_jsonl(Path(p) for p in (args.static or []))
    return records


def cmd_check(args: argparse.Namespace) -> int:
    contracts = load_contracts(Path(args.contracts))
    errors = check_contracts(contracts)
    for e in errors:
        print(f"ERROR {e}")
    n = len(contracts.get("scenarios", []))
    built = sum(1 for s in contracts.get("scenarios", []) if s.get("fixtures"))
    if errors:
        print(f"GAMEPLAY_VERIFICATION_CONTRACTS: FAIL ({len(errors)} errors)")
        return 2
    print(f"GAMEPLAY_VERIFICATION_CONTRACTS: pass ({n} scenarios, {built} with fixtures, {n - built} waiting on PlayMode or a live session)")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    contracts = load_contracts(Path(args.contracts))
    verdicts, refused = judge(_records(args), contracts)
    if args.world:
        verdicts = [v for v in verdicts if v.world in (args.world, "logic")]
    areas = {a["id"]: a["title"] for a in contracts["areas"]}
    names = {k: f"{k} {w['name']}" for k, w in contracts["worlds"].items()}
    names["logic"] = "engine logic (both worlds)"
    for area_id, title in areas.items():
        rows = [v for v in verdicts if v.area == area_id]
        if not rows:
            continue
        print(f"\n== {title}")
        for v in rows:
            kinds = ", ".join(sorted({r.kind for r in v.measured})) or "no measurement"
            print(f"  {v.status:<10} {v.scenario:<13} {names.get(v.world, v.world):<28} [{kinds}]")
            for reason in v.reasons:
                print(f"             - {reason}")
    if refused:
        print("\n== Refused records")
        for r in refused:
            print(f"  {r.scenario or '?'} {r.world or '?'} {r.kind or '?'} from {r.fixture or r.source}: {r.reason}")
    totals = {s: sum(1 for v in verdicts if v.status == s) for s in ("PASS", "FAIL", "INCOMPLETE", "CONFLICT")}
    print("\nGAMEPLAY_VERIFICATION: " + ", ".join(f"{k} {n}" for k, n in totals.items()) + f", refused {len(refused)}")
    if args.json:
        Path(args.json).write_text(json.dumps({"verdicts": [v.as_dict() for v in verdicts],
                                               "refused": [{"scenario": r.scenario, "world": r.world, "kind": r.kind,
                                                            "fixture": r.fixture, "source": r.source, "reason": r.reason}
                                                           for r in refused]}, indent=2) + "\n", encoding="utf-8")
    if args.require_pass and any(v.status != "PASS" for v in verdicts):
        return 2
    return 0


def cmd_forge(args: argparse.Namespace) -> int:
    contracts = load_contracts(Path(args.contracts))
    if args.world not in contracts["worlds"]:
        raise GameplayVerificationError(f"unknown world {args.world}")
    verdicts, _ = judge(_records(args), contracts)
    out = forge_metrics(verdicts, contracts, args.world)
    text = json.dumps(out, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--contracts", default=str(CONTRACTS_PATH))
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("check")
    for name in ("report", "forge-metrics"):
        p = sub.add_parser(name)
        p.add_argument("--nunit", action="append", help="Unity NUnit result XML (repeatable)")
        p.add_argument("--static", action="append", help="JSONL of static_analysis/design_intent records (repeatable)")
        if name == "report":
            p.add_argument("--world", help="W001 or W002 (logic scenarios are always shown)")
            p.add_argument("--json", help="also write the verdicts as JSON")
            p.add_argument("--require-pass", action="store_true")
        else:
            p.add_argument("--world", required=True)
            p.add_argument("--out", help="write here instead of stdout")
    args = parser.parse_args(argv)
    try:
        if args.command == "report":
            return cmd_report(args)
        if args.command == "forge-metrics":
            return cmd_forge(args)
        return cmd_check(args)
    except GameplayVerificationError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
