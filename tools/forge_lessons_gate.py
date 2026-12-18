#!/usr/bin/env python3
"""Validate and reconcile GPT's Game Forge lessons; track campaign verification gaps.

Never writes lessons.json. Commands:

  check            capture, evidence, search, contradictions, obsolete, promotion (exit 1 on errors)
  applicable       lessons that apply to a piece of work (the matching rule; search stays in
                   GPT's tools/project_context.py)
  promote          recurring defects that need an automated check
  effectiveness    did consulting a lesson stop its defect coming back
  history          compare two versions of lessons.json: nothing deleted or rewritten
  preview-batch    what adding an inbox batch would do, without writing
  stamp            write <result>.provenance.json beside a Unity result or report file
  verify-stamp     is a stamped result from the current commit, branch and build
  gaps             campaign verification gaps, closable only by current measured PASSes
  contract-check   the contract, the gaps file and every inbox batch are well formed (CI)

See docs/production/game_forge/LESSON_VERIFICATION_CONTRACT.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from forge_lessons import core  # noqa: E402
from forge_lessons.core import ERROR, WARN, Finding, GitOracle, LessonError  # noqa: E402


def _print(findings: list[Finding], quiet_warn: bool = False) -> None:
    for f in findings:
        if f.level == ERROR or not quiet_warn:
            print(f"  {f}")


def _scope(args: argparse.Namespace) -> dict[str, list[str]]:
    return {"categories": args.category or [], "worlds": args.world or [], "assetClasses": args.asset_class or [],
            "paths": args.path or [], "areas": args.area or []}


def _current(args: argparse.Namespace, oracle: GitOracle) -> dict[str, object]:
    cur: dict[str, object] = {"commit": oracle.head(), "branch": oracle.branch(), "build": getattr(args, "build", None) or ""}
    if getattr(args, "assets", None):
        cur["assets"] = core.load_json(Path(args.assets))
    return cur


def _lessons(args: argparse.Namespace, contract: dict) -> tuple[list[core.Lesson], list[core.Attempt]] | None:
    path = Path(args.lessons)
    if not path.is_file():
        print(f"LESSONS_NOT_FOUND: {path} is not on this branch (GPT keeps it locally). Nothing to check.")
        return None
    return core.load_lessons(path, contract)


def cmd_check(args: argparse.Namespace) -> int:
    contract = core.load_contract(Path(args.contract))
    loaded = _lessons(args, contract)
    if loaded is None:
        return 0
    lessons, attempts = loaded
    root = Path(args.repo).resolve()
    oracle = GitOracle(root)
    current = _current(args, oracle)
    kinds = contract["evidenceKinds"]

    def state(ev: dict) -> str:
        return core.provenance_state(ev.get("provenance"), current, oracle,
                                     kinds.get(str(ev.get("kind")), {}).get("buildSensitive", False))[0]

    cats = None
    if args.categories:
        data = core.load_json(Path(args.categories))
        items = data if isinstance(data, list) else data.get("categories", [])
        cats = {str(c.get("id") if isinstance(c, dict) else c) for c in items}
    today = date.fromisoformat(args.today) if args.today else date.today()
    sections = [
        ("Capture and evidence", core.check_lessons(lessons, attempts, contract)),
        ("Search", core.search_gaps(lessons, attempts)),
        ("Contradictions", core.contradictions(lessons)),
        ("Obsolete or stale", core.obsolete(lessons, today, root, cats, state, contract)),
        ("Promotion", core.promotion(lessons, attempts, contract, root)[0]),
    ]
    total = {ERROR: 0, WARN: 0}
    for title, found in sections:
        print(f"\n== {title}: {len(found)}")
        _print(found)
        for f in found:
            total[f.level] += 1
    unknown = sorted({u for les in lessons for u in les.unknown_fields})
    if unknown:
        print(f"\nFields not in the contract (kept, not judged): {', '.join(unknown)}")
    measured = sum(1 for les in lessons if core.is_measured(les, contract))
    print(f"\nFORGE_LESSONS: lessons {len(lessons)} (measured {measured}, unmeasured {len(lessons) - measured}), "
          f"attempts {len(attempts)}, errors {total[ERROR]}, warnings {total[WARN]}")
    return 1 if total[ERROR] or (args.strict and total[WARN]) else 0


def cmd_applicable(args: argparse.Namespace) -> int:
    contract = core.load_contract(Path(args.contract))
    loaded = _lessons(args, contract)
    if loaded is None:
        return 0
    lessons, _ = loaded
    scope = _scope(args)
    rows = core.applicable(lessons, scope)
    out = []
    for les in rows:
        hits = core.exception_hits(les, scope)
        out.append({"id": les.id, "status": les.status, "confidence": les.confidence,
                    "measured": core.is_measured(les, contract), "statement": les.statement, "exceptionApplies": hits})
        tag = "measured" if out[-1]["measured"] else "UNMEASURED"
        flag = f"  (exception: {'; '.join(hits)})" if hits else ""
        print(f"  {les.id:<20} {les.status:<9} {les.confidence or '?':<7} {tag:<10} {les.statement}{flag}")
    print(f"\nAPPLICABLE: {len(rows)}")
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    contract = core.load_contract(Path(args.contract))
    loaded = _lessons(args, contract)
    if loaded is None:
        return 0
    found, candidates = core.promotion(*loaded, contract, Path(args.repo).resolve())
    _print(found)
    print(f"\nPROMOTION: candidates {len(candidates)}, broken checks {sum(1 for f in found if f.code == 'CHECK_MISSING')}")
    if args.json:
        Path(args.json).write_text(json.dumps(candidates, indent=2) + "\n", encoding="utf-8")
    return 1 if any(f.level == ERROR for f in found) else 0


def cmd_effectiveness(args: argparse.Namespace) -> int:
    contract = core.load_contract(Path(args.contract))
    loaded = _lessons(args, contract)
    if loaded is None:
        return 0
    rows = core.effectiveness(*loaded, contract)
    for r in rows:
        print(f"  {r['verdict']:<10} {r['lesson']:<20} consulted {r['consulted']} (recurred {r['recurredWhenConsulted']}), "
              f"not consulted {r['notConsulted']} (recurred {r['recurredWhenNotConsulted']})" + (f"  - {r['why']}" if r.get("why") else ""))
    counts = {k: sum(1 for r in rows if r["verdict"] == k) for k in (core.PREVENTS, core.NO_EFFECT, core.INCOMPLETE)}
    print("\nEFFECTIVENESS: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    contract = core.load_contract(Path(args.contract))
    before, _ = core.load_lessons(Path(args.before), contract)
    after, _ = core.load_lessons(Path(args.after), contract)
    found = core.history(before, after)
    _print(found)
    print(f"\nHISTORY: {len(before)} -> {len(after)} lessons, errors {sum(1 for f in found if f.level == ERROR)}")
    return 1 if any(f.level == ERROR for f in found) else 0


def cmd_preview(args: argparse.Namespace) -> int:
    contract = core.load_contract(Path(args.contract))
    batch, batch_attempts = core.load_lessons(Path(args.batch), contract)
    base, base_attempts = ([], [])
    if Path(args.lessons).is_file():
        base, base_attempts = core.load_lessons(Path(args.lessons), contract)
    else:
        print(f"note: {args.lessons} not on this branch; previewing the batch alone")
    merged, merged_attempts = base + batch, base_attempts + batch_attempts
    found = (core.merge_preview(base, batch) + core.check_lessons(batch, batch_attempts, contract)
             + core.contradictions(merged))
    _print(found)
    print(f"\nBATCH: {len(batch)} lessons, {len(batch_attempts)} attempts, errors {sum(1 for f in found if f.level == ERROR)}"
          f" (against {len(base)} existing). Nothing was written.")
    _ = merged_attempts
    return 1 if any(f.level == ERROR for f in found) else 0


def cmd_stamp(args: argparse.Namespace) -> int:
    result = Path(args.result)
    data = core.stamp(result, GitOracle(Path(args.repo).resolve()), args.build, args.unity, args.path)
    out = result.with_name(result.name + ".provenance.json")
    if out.exists() and not args.force:
        print(f"refusing to overwrite {out}; an earlier stamp is history (use --force only for a re-run you just made)")
        return 1
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"STAMPED {out.name}: commit {data['commit'][:12]} branch {data['branch']} dirty {data['dirty']}")
    if data["dirty"]:
        print("warning: the checkout has uncommitted changes, so this result can never count as current")
    return 0


def _sidecar_state(result: Path, current: dict, oracle: GitOracle, build_sensitive: bool) -> tuple[str, str]:
    side = result.with_name(result.name + ".provenance.json")
    if not side.is_file():
        return core.UNVERIFIABLE, f"no {side.name}"
    return core.verify_stamp(result, core.load_json(side), current, oracle, build_sensitive)


def cmd_verify(args: argparse.Namespace) -> int:
    oracle = GitOracle(Path(args.repo).resolve())
    state, why = _sidecar_state(Path(args.result), _current(args, oracle), oracle, not args.not_build_sensitive)
    print(f"{state}: {why}")
    return 0 if state == core.CURRENT else 1


def cmd_gaps(args: argparse.Namespace) -> int:
    root = Path(args.repo).resolve()
    oracle = GitOracle(root)
    current = _current(args, oracle)
    files = []
    for v in args.verdicts or []:
        data = core.load_json(Path(v))
        data["_provenance"] = _sidecar_state(Path(v), current, oracle, True)
        print(f"verdicts {v}: {data['_provenance'][0]} ({data['_provenance'][1]})")
        files.append(data)
    found, rows = core.check_gaps(core.load_json(Path(args.gaps)), files, root)
    for r in rows:
        print(f"  {r['status'].upper():<7} {r['gap']:<20} {r['world']:<5} {r['scenario']:<13} {r['title']}"
              + ("  [current measured PASS available]" if r["currentPass"] else ""))
    _print(found)
    open_n = sum(1 for r in rows if r["status"] != "closed")
    print(f"\nCAMPAIGN_GAPS: open {open_n}, closed {len(rows) - open_n}, errors {sum(1 for f in found if f.level == ERROR)}")
    return 1 if any(f.level == ERROR for f in found) else 0


def contract_errors(root: Path) -> list[str]:
    errors = []
    try:
        contract = core.load_contract(root / "docs/production/game_forge/lesson_contract.json")
    except LessonError as exc:
        return [str(exc)]
    for kind, spec in contract["evidenceKinds"].items():
        if spec.get("confidenceCeiling") not in contract["confidenceLevels"]:
            errors.append(f"evidence kind {kind}: bad confidenceCeiling")
        if not spec.get("measured") and spec.get("confidenceCeiling") == "high":
            errors.append(f"evidence kind {kind}: unmeasured evidence cannot support high confidence")
    lo, hi = contract["lessonsPerAttempt"]["min"], contract["lessonsPerAttempt"]["max"]
    if not (1 <= lo <= hi <= 5):
        errors.append("lessonsPerAttempt must sit within 1..5")
    gaps = core.load_json(root / contract["gapsPath"])
    found, _ = core.check_gaps(gaps, [], root)
    errors += [str(f) for f in found if f.level == ERROR]
    inbox = root / contract["inboxPath"]
    for batch in sorted(inbox.glob("*.json")) if inbox.is_dir() else []:
        lessons, attempts = core.load_lessons(batch, contract)
        if not lessons:
            errors.append(f"{batch.name}: no lessons")
        errors += [f"{batch.name}: {f}" for f in core.check_lessons(lessons, attempts, contract) if f.level == ERROR]
    return errors


def cmd_contract(args: argparse.Namespace) -> int:
    errors = contract_errors(Path(args.repo).resolve())
    for e in errors:
        print(f"  {e}")
    print(f"LESSON_CONTRACT: {'ok' if not errors else f'{len(errors)} errors'}")
    return 1 if errors else 0


def main(argv: Sequence[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--contract", default=str(root / "docs/production/game_forge/lesson_contract.json"))
    p.add_argument("--lessons", default=str(root / "docs/production/game_forge/lessons.json"))
    p.add_argument("--repo", default=str(root))
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check")
    c.add_argument("--strict", action="store_true", help="warnings fail too")
    c.add_argument("--today")
    c.add_argument("--build", help="current APK id or sha256, for build-sensitive evidence")
    c.add_argument("--assets", help="JSON {path: sha256} of current asset files")
    c.add_argument("--categories", help="JSON list of current Game Forge category ids")
    c.set_defaults(fn=cmd_check)

    a = sub.add_parser("applicable")
    for flag in ("--category", "--world", "--asset-class", "--path", "--area"):
        a.add_argument(flag, action="append")
    a.add_argument("--json")
    a.set_defaults(fn=cmd_applicable)

    pr = sub.add_parser("promote")
    pr.add_argument("--json")
    pr.set_defaults(fn=cmd_promote)

    e = sub.add_parser("effectiveness")
    e.add_argument("--json")
    e.set_defaults(fn=cmd_effectiveness)

    h = sub.add_parser("history")
    h.add_argument("--before", required=True)
    h.add_argument("--after", required=True)
    h.set_defaults(fn=cmd_history)

    b = sub.add_parser("preview-batch")
    b.add_argument("batch")
    b.set_defaults(fn=cmd_preview)

    s = sub.add_parser("stamp")
    s.add_argument("result")
    s.add_argument("--build")
    s.add_argument("--unity")
    s.add_argument("--path", action="append", help="repo paths the result covers (repeatable)")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_stamp)

    v = sub.add_parser("verify-stamp")
    v.add_argument("result")
    v.add_argument("--build")
    v.add_argument("--not-build-sensitive", action="store_true")
    v.set_defaults(fn=cmd_verify)

    g = sub.add_parser("gaps")
    g.add_argument("--gaps", default=str(root / "docs/production/game_forge/campaign_verification_gaps.json"))
    g.add_argument("--verdicts", action="append", help="gameplay_verification_gate.py report --json output (repeatable)")
    g.add_argument("--build")
    g.set_defaults(fn=cmd_gaps)

    k = sub.add_parser("contract-check")
    k.set_defaults(fn=cmd_contract)

    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except LessonError as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
