#!/usr/bin/env python3
"""Check hero asset evidence: is every requirement proven by current evidence?

Reads versioned hero asset manifests (docs/project_art_plan/hero_assets/*.hero.json),
compares each evidence record with the sources and requirement it was taken
against, and reports per requirement: SATISFIED, MISSING, PENDING, STALE,
INSUFFICIENT, FAILED or REJECTED. An asset is accepted only when every required
requirement is satisfied, including a named human's verdict on a headset.

Commands
  check        (default) validate manifests and print verdicts
  fingerprint  print the sourceFingerprint and requirementHash for one requirement
  stub         print a ready-to-fill evidence record for one requirement

Exit codes: 0 ok, 1 could not run, 2 validation failed (structure errors, an
example's expected verdict changed, or --require-accepted not met).
Standard library only; never opens Unity or calls a paid service.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Sequence

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import hero_evidence as he  # noqa: E402

EXIT_OK = 0
EXIT_OPERATIONAL_ERROR = 1
EXIT_VALIDATION_FAILED = 2
DEFAULT_POLICY = Path("docs/project_art_plan/hero_evidence_policy.json")
DEFAULT_MANIFEST_DIR = Path("docs/project_art_plan/hero_assets")
OUTCOME_ORDER = [he.REJECTED, he.FAILED, he.STALE, he.INSUFFICIENT, he.PENDING, he.MISSING, he.SATISFIED]


def discover(root: Path, manifests: list[Path]) -> list[Path]:
    if manifests:
        return [m if m.is_absolute() else root / m for m in manifests]
    folder = root / DEFAULT_MANIFEST_DIR
    return sorted(folder.glob("*.hero.json")) if folder.is_dir() else []


def make_context(args: argparse.Namespace) -> he.Context:
    root = args.root.resolve()
    policy_path = args.policy if args.policy.is_absolute() else root / args.policy
    today = date.fromisoformat(args.today) if args.today else datetime.now(timezone.utc).date()
    return he.Context(
        root=root,
        policy=he.load_policy(policy_path),
        asset_root=args.asset_root.resolve() if args.asset_root else None,
        today=today,
    )


def format_asset(result: he.AssetResult) -> list[str]:
    lines = [
        f"HERO_EVIDENCE {result.verdict.upper()} asset={result.asset_id} "
        f"version={result.version} tier={result.tier} name={result.display_name!r}"
    ]
    counts: dict[str, int] = {}
    for req in result.requirements:
        if req.required:
            counts[req.outcome] = counts.get(req.outcome, 0) + 1
    lines.append(
        "  required: "
        + ", ".join(f"{counts[o]} {o.lower()}" for o in OUTCOME_ORDER if o in counts)
    )
    for req in sorted(result.requirements, key=lambda r: OUTCOME_ORDER.index(r.outcome)):
        flag = "" if req.required else " (optional)"
        lines.append(f"  [{req.outcome:<12}] {req.stage:<11} {req.id}{flag} - {req.title} <{req.owner}>")
        for detail in req.detail:
            lines.append(f"      {detail}")
    for finding in result.findings:
        ref = f" [{finding.ref}]" if finding.ref else ""
        lines.append(f"  {finding.severity.upper()} {finding.code}: {finding.message}{ref}")
    nexts: dict[str, list[str]] = {}
    for req in result.requirements:
        if req.required and req.outcome != he.SATISFIED:
            nexts.setdefault(req.owner, []).append(req.id)
    for owner in sorted(nexts):
        lines.append(f"  next for {owner}: {', '.join(nexts[owner])}")
    return lines


def cmd_check(args: argparse.Namespace) -> int:
    ctx = make_context(args)
    paths = discover(ctx.root, args.manifest)
    if not paths:
        print("HERO_EVIDENCE_ERROR no manifests found")
        return EXIT_OPERATIONAL_ERROR
    results = he.check_manifests(paths, ctx)
    exit_code = EXIT_OK
    for result in results:
        for line in format_asset(result):
            print(line)
        if result.errors:
            exit_code = EXIT_VALIDATION_FAILED
    for asset_id in args.require_accepted:
        match = [r for r in results if r.asset_id == asset_id]
        if not match:
            print(f"HERO_EVIDENCE_FAIL --require-accepted {asset_id}: no such manifest")
            exit_code = EXIT_VALIDATION_FAILED
        elif match[0].verdict != he.VERDICT_ACCEPTED:
            print(f"HERO_EVIDENCE_FAIL {asset_id} is {match[0].verdict}, not accepted")
            exit_code = EXIT_VALIDATION_FAILED
    if args.json_report:
        report = args.json_report if args.json_report.is_absolute() else ctx.root / args.json_report
        report.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "tool": "hero_evidence_gate",
            "toolVersion": 1,
            "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
            "today": ctx.today.isoformat() if ctx.today else None,
            "status": "pass" if exit_code == EXIT_OK else "failure",
            "assets": [r.to_dict() for r in results],
        }
        report.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    summary = ", ".join(f"{r.asset_id}={r.verdict}" for r in results)
    status = "PASS" if exit_code == EXIT_OK else "FAIL"
    print(f"HERO_EVIDENCE_GATE_{status} manifests={len(results)} {summary}")
    return exit_code


def _one_manifest(args: argparse.Namespace) -> tuple[he.Context, he.Manifest]:
    ctx = make_context(args)
    path = args.manifest_path if args.manifest_path.is_absolute() else ctx.root / args.manifest_path
    manifest, findings = he.load_manifest(path, ctx)
    errors = [f for f in findings if f.severity == "error"]
    for finding in errors:
        print(f"HERO_EVIDENCE_WARN manifest has {finding.code}: {finding.message}", file=sys.stderr)
    assert manifest is not None
    return ctx, manifest


def cmd_fingerprint(args: argparse.Namespace) -> int:
    ctx, manifest = _one_manifest(args)
    req = manifest.requirement(args.requirement)
    if req is None:
        print(f"HERO_EVIDENCE_ERROR no requirement {args.requirement}")
        return EXIT_OPERATIONAL_ERROR
    print(
        json.dumps(
            {
                "assetId": manifest.asset_id,
                "requirement": args.requirement,
                "sources": he.core.requirement_sources(manifest, req, ctx.policy),
                "sourceFingerprint": he.source_fingerprint(manifest, req, ctx.policy),
                "requirementHash": he.requirement_hash(manifest, req, ctx.policy),
            },
            indent=2,
        )
    )
    return EXIT_OK


def cmd_stub(args: argparse.Namespace) -> int:
    ctx, manifest = _one_manifest(args)
    try:
        stub = he.evidence_stub(
            manifest,
            args.requirement,
            ctx,
            kind=args.kind,
            recorded_by=args.recorded_by,
            recorded_at=args.recorded_at or (ctx.today.isoformat() if ctx.today else ""),
        )
    except he.HeroEvidenceError as exc:
        print(f"HERO_EVIDENCE_ERROR {exc}")
        return EXIT_OPERATIONAL_ERROR
    print(json.dumps(stub, indent=2))
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", type=Path, default=TOOLS_DIR.parent, help="Repository root.")
    common.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    common.add_argument(
        "--asset-root",
        type=Path,
        help="Folder holding external sources/artifacts (e.g. C:\\Ziptide). Hashes are verified there.",
    )
    common.add_argument("--today", help="Override today's date (YYYY-MM-DD) for age checks.")

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command")

    check = sub.add_parser("check", parents=[common], help="Validate manifests (default).")
    check.add_argument("--manifest", type=Path, action="append", default=[])
    check.add_argument("--json-report", type=Path)
    check.add_argument("--require-accepted", action="append", default=[], metavar="ASSET_ID")
    check.set_defaults(func=cmd_check)

    for name, func, help_text in (
        ("fingerprint", cmd_fingerprint, "Print current fingerprints for a requirement."),
        ("stub", cmd_stub, "Print a ready-to-fill evidence record."),
    ):
        cmd = sub.add_parser(name, parents=[common], help=help_text)
        cmd.add_argument("manifest_path", type=Path)
        cmd.add_argument("requirement")
        if name == "stub":
            cmd.add_argument("--kind")
            cmd.add_argument("--recorded-by", default="")
            cmd.add_argument("--recorded-at", default="")
        cmd.set_defaults(func=func)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0].startswith("-"):
        argv = ["check", *argv]
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except he.HeroEvidenceError as exc:
        print(f"HERO_EVIDENCE_ERROR {exc}")
        return EXIT_OPERATIONAL_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
