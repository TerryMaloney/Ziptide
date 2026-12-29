#!/usr/bin/env python3
"""Taste ledger: Terry's calls on look, feel, sound, story and scope, as data.

Commands:

  check     every record is well formed (CI runs this through the unit tests; exit 2 on errors)
  similar   the past calls most like a piece of work, to show a model before it generates
  rank      Elo ranking of option ids from pick records (named variants, palettes)
  stats     counts by domain, kind and basis
  add       append one validated record (an agent logging a call Terry just made)

Ledger: docs/production/game_forge/taste/taste.jsonl. Contract: TASTE_LEDGER.md in that folder.
Standard library only. Never reads or writes GPT's lessons.json.

Examples:
  python3 tools/forge_taste_gate.py check
  python3 tools/forge_taste_gate.py similar --text "mechanical creature walk cycle" --domain creature
  python3 tools/forge_taste_gate.py similar --subject concept:spike_stalker --format prompt
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from forge_taste import core  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LEDGER = ROOT / "docs" / "production" / "game_forge" / "taste" / "taste.jsonl"


def _load(path: Path) -> tuple[list[core.Record], list[core.Finding]]:
    if not path.is_file():
        print(f"TASTE_LEDGER_NOT_FOUND: {path}")
        return [], []
    return core.load(path)


def cmd_check(args: argparse.Namespace) -> int:
    records, findings = _load(Path(args.ledger))
    findings += core.validate(records, _today(args))
    errors = [f for f in findings if f.level == core.ERROR]
    for f in findings:
        print(f"  {f}")
    s = core.stats(records)
    print(f"TASTE_CHECK records={len(records)} active={s['active']} errors={len(errors)} "
          f"warnings={len(findings) - len(errors)}")
    return 2 if errors else 0


def cmd_similar(args: argparse.Namespace) -> int:
    records, findings = _load(Path(args.ledger))
    bad = [f for f in findings if f.level == core.ERROR]
    if bad:
        for f in bad:
            print(f"  {f}", file=sys.stderr)
    hits = core.similar(records, text=args.text or "", domain=args.domain, subjects=args.subject or [], k=args.k)
    if args.format == "json":
        print(json.dumps([core.hit_json(h) for h in hits], indent=2, ensure_ascii=False))
    elif args.format == "prompt":
        print(prompt_block(hits))
    else:
        if not hits:
            print("TASTE_SIMILAR none")
        for h in hits:
            d = h.record.raw
            said = f' Terry: "{d["words"]}"' if d.get("words") else ""
            print(f"{h.score:7.3f}  {h.record.id}  {d.get('kind')}/{d.get('domain')}  {d.get('summary')}{said}")
    return 0


def prompt_block(hits: list[core.Hit]) -> str:
    """Text to paste into a generation prompt. States the basis so a model can't mistake an
    agent's note for Terry's words."""
    if not hits:
        return "No earlier calls by Terry match this work."
    lines = ["Earlier calls by Terry that look relevant (most relevant first). Follow them unless "
             "the current request says otherwise:"]
    for h in hits:
        d = h.record.raw
        basis = {
            "terry_words": "his words",
            "terry_supplied": "he supplied or chose it",
            "terry_reported": "he reported it",
            "agent_record": "an agent's note of his call",
        }.get(h.record.basis, h.record.basis)
        said = f' He said: "{d["words"]}".' if d.get("words") else ""
        lines.append(f"- {d.get('decidedOn')} {d.get('kind')} ({d.get('domain')}; {basis}): {d.get('summary')}.{said}"
                     f" [{h.record.id}]")
    return "\n".join(lines)


def cmd_rank(args: argparse.Namespace) -> int:
    records, _ = _load(Path(args.ledger))
    rows = core.elo(records, domain=args.domain)
    if not rows:
        print("TASTE_RANK no pick records" + (f" in {args.domain}" if args.domain else ""))
    for option, rating, n in rows:
        print(f"{rating:7.1f}  {option}  ({n} decision{'s' if n != 1 else ''})")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    records, _ = _load(Path(args.ledger))
    print(json.dumps(core.stats(records), indent=2))
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    path = Path(args.ledger)
    records, findings = core.load(path) if path.is_file() else ([], [])
    if any(f.level == core.ERROR for f in findings):
        print("TASTE_ADD refused: the ledger has errors; run check first")
        return 2
    try:
        rec = json.loads(args.json)
    except json.JSONDecodeError as exc:
        print(f"TASTE_ADD refused: {exc}")
        return 2
    today = _today(args)
    rec.setdefault("schema", core.SCHEMA)
    rec.setdefault("decidedBy", "terry")
    rec.setdefault("decidedOn", today.isoformat())
    decided = core._date(rec["decidedOn"]) or today
    rec.setdefault("id", core.next_id(records, decided))
    probe = records + [core.Record(rec, (records[-1].line + 1) if records else 1)]
    errors = [f for f in core.validate(probe, today) if f.level == core.ERROR and f.where.endswith(f"({rec['id']})")]
    if errors:
        for f in errors:
            print(f"  {f}")
        print("TASTE_ADD refused")
        return 2
    line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    if args.dry_run:
        print(line)
        return 0
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        if path.stat().st_size and not path.read_bytes().endswith(b"\n"):
            fh.write("\n")
        fh.write(line + "\n")
    print(f"TASTE_ADD {rec['id']}")
    return 0


def _today(args: argparse.Namespace) -> date:
    return date.fromisoformat(args.today) if getattr(args, "today", None) else date.today()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    p.add_argument("--today", help="override today's date (tests)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    s = sub.add_parser("similar")
    s.add_argument("--text", default="")
    s.add_argument("--domain", choices=core.DOMAINS)
    s.add_argument("--subject", action="append")
    s.add_argument("-k", type=int, default=8)
    s.add_argument("--format", choices=("table", "json", "prompt"), default="table")
    s.set_defaults(fn=cmd_similar)
    r = sub.add_parser("rank")
    r.add_argument("--domain", choices=core.DOMAINS)
    r.set_defaults(fn=cmd_rank)
    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    a = sub.add_parser("add")
    a.add_argument("--json", required=True, help="one record as JSON; id, schema, decidedBy, decidedOn default")
    a.add_argument("--dry-run", action="store_true")
    a.set_defaults(fn=cmd_add)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
