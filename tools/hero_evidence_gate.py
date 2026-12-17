#!/usr/bin/env python3
"""Check hero asset evidence: is every requirement proven by current evidence?

Reads versioned hero asset manifests (docs/project_art_plan/hero_assets/*.hero.json),
compares each evidence record with the sources and requirement it was taken
against, and reports per requirement: SATISFIED, MISSING, PENDING, STALE,
INSUFFICIENT, FAILED or REJECTED. An asset is accepted only when every required
requirement is satisfied, including a named human's verdict on a headset.

Commands
  check        (default) validate manifests and print verdicts
  local        validate one asset on the PC that holds its files, in one command:
               reads Unity XML, Blender export reports, plates, captures, Quest
               frame timing and human decisions from the asset's evidence inbox,
               writes a local ledger and prints the verdict. Nothing is uploaded.
  roles        show how a creature's markers and clips match their semantic roles
               on one Blender export report (canonical, approved alias, naming
               mismatch or absent); reads only
  new          start a manifest from an acceptance template (ship, vehicle, ...)
  fingerprint  print the sourceFingerprint and requirementHash for one requirement
  stub         print a ready-to-fill evidence record for one requirement

Exit codes: 0 ok (local: accepted), 1 could not run, 2 validation failed
(structure errors, an example's expected verdict changed, --require-accepted
not met; local: rejected), 3 local only: incomplete.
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
from hero_evidence import ingest as he_ingest  # noqa: E402
from hero_evidence import templates as he_templates  # noqa: E402

EXIT_OK = 0
EXIT_OPERATIONAL_ERROR = 1
EXIT_VALIDATION_FAILED = 2
EXIT_INCOMPLETE = 3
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
    if result.tracks:
        lines.append("  tracks: " + " ".join(f"{k}={v}" for k, v in result.tracks.items()))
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
        if req.provisional:
            lines.append(f"      provisional numbers: {', '.join(req.provisional)}")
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
    extra: dict[str, list[dict]] = {}
    for ledger_path in args.ledger:
        asset_id, records = read_ledger(ledger_path)
        extra.setdefault(asset_id, []).extend(records)
    results = he.check_manifests(paths, ctx, extra)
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


def read_ledger(path: Path) -> tuple[str, list[dict]]:
    data = he.core.load_json(path)
    if not isinstance(data, dict) or data.get("schema") != he_ingest.LEDGER_SCHEMA:
        raise he.HeroEvidenceError(f"{path} is not a hero evidence ledger ({he_ingest.LEDGER_SCHEMA}).")
    records = data.get("evidence")
    if not isinstance(records, list):
        raise he.HeroEvidenceError(f"{path} has no evidence list.")
    return str(data.get("assetId", "")), records


def find_manifest(root: Path, name: str) -> Path:
    """An assetId or a manifest path."""
    candidate = Path(name)
    if candidate.suffix == ".json":
        return candidate if candidate.is_absolute() else root / candidate
    for path in discover(root, []):
        try:
            data = he.core.load_json(path)
        except he.HeroEvidenceError:
            continue
        if isinstance(data, dict) and data.get("assetId") == name:
            return path
    raise he.HeroEvidenceError(f"no manifest with assetId {name!r} in {DEFAULT_MANIFEST_DIR}.")


def cmd_local(args: argparse.Namespace) -> int:
    ctx = make_context(args)
    if ctx.asset_root is None:
        print("HERO_EVIDENCE_ERROR local needs --asset-root (the folder that holds the asset files, e.g. C:\\Ziptide)")
        return EXIT_OPERATIONAL_ERROR
    manifest_path = find_manifest(ctx.root, args.asset)
    inbox = args.inbox.resolve() if args.inbox else None
    source_paths: dict[str, str] = {}
    for item in args.source_path:
        sid, sep, value = item.partition("=")
        if not sep or not sid.strip() or not value.strip():
            print(f"HERO_EVIDENCE_ERROR --source-path takes ID=PATH, not {item!r}")
            return EXIT_OPERATIONAL_ERROR
        source_paths[sid.strip()] = value.strip()
    manifest, result, changed = he_ingest.ingest(
        manifest_path, ctx, inbox=inbox, pin=args.pin, recorded_by=args.recorded_by,
        source_paths=source_paths,
    )
    if changed:
        he_ingest.write_manifest(manifest_path, manifest.data)
        for sid, digest in sorted(result.pinned.items()):
            print(f"HERO_EVIDENCE_PINNED {sid} sha256={digest}")
        print(f"HERO_EVIDENCE_PINNED manifest updated: {manifest_path} (hashes only; commit it, never the files)")
    ledger_path = args.ledger.resolve() if args.ledger else result.inbox / he_ingest.LEDGER_NAME
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(result.ledger(manifest_path), indent=2) + "\n", encoding="utf-8")
    print(f"HERO_EVIDENCE_LOCAL inbox={result.inbox} inputs={len(result.inputs)} records={len(result.evidence)}")
    for note in result.notes:
        print(f"  NOTE {note}")
    print(f"HERO_EVIDENCE_LOCAL ledger={ledger_path}")
    loaded, findings = he.load_manifest(manifest_path, ctx, result.evidence)
    assert loaded is not None
    asset = he.evaluate_manifest(loaded, findings, ctx)
    for line in format_asset(asset):
        print(line)
    if args.json_report:
        report = args.json_report.resolve()
        report.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "tool": "hero_evidence_gate",
            "toolVersion": 1,
            "command": "local",
            "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
            "today": ctx.today.isoformat() if ctx.today else None,
            "ledger": str(ledger_path),
            "ingestNotes": result.notes,
            "assets": [asset.to_dict()],
        }
        report.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if asset.errors or asset.verdict == he.VERDICT_REJECTED:
        code = EXIT_VALIDATION_FAILED
    elif asset.verdict == he.VERDICT_INCOMPLETE:
        code = EXIT_INCOMPLETE
    else:
        code = EXIT_OK
    tracks = " ".join(f"{k}={v}" for k, v in asset.tracks.items())
    print(f"HERO_EVIDENCE_LOCAL_VERDICT {asset.asset_id}={asset.verdict.upper()} {tracks} exit={code}")
    return code


def cmd_roles(args: argparse.Namespace) -> int:
    """Show how each semantic role is matched on one export report, so a
    naming mismatch can be told from a missing marker or clip before approving
    an alias. Reads only; records nothing."""
    from hero_evidence import blender_report, semantics

    ctx = make_context(args)
    manifest_path = find_manifest(ctx.root, args.asset)
    manifest, findings = he.load_manifest(manifest_path, ctx)
    assert manifest is not None
    for finding in findings:
        if finding.code.startswith(("MORPHOLOGY", "ROLE", "ALIAS", "SEMANTIC")):
            print(f"  {finding.severity.upper()} {finding.code}: {finding.message}")
    report = he.core.load_json(args.report)
    if not isinstance(report, dict) or report.get("schema") != blender_report.SCHEMA:
        print(f"HERO_EVIDENCE_ERROR {args.report} is not a {blender_report.SCHEMA} report")
        return EXIT_OPERATIONAL_ERROR
    measured = json.loads(json.dumps(report.get("measurements") or {}))
    blender_report.strip_incomplete(measured, report.get("incomplete") or {})
    reqs = [r for r in manifest.requirements if r.get("kind") in semantics.SEMANTIC_KINDS]
    if args.requirement:
        reqs = [r for r in reqs if r.get("id") in args.requirement]
    if not reqs:
        print("HERO_EVIDENCE_ERROR no socket_roles or clip_roles requirement to explain")
        return EXIT_OPERATIONAL_ERROR
    print(f"HERO_EVIDENCE_ROLES asset={manifest.asset_id} morphology={'+'.join(semantics.morphology_of(manifest)) or '-'}")
    for req in reqs:
        problems = semantics.role_problems(req, manifest, measured, ctx.policy)
        outcome = "ok" if not problems else (
            "cannot prove yet" if all(isinstance(p, he.core.Insufficient) for p in problems) else "fails")
        print(f"  {req.get('id')} ({req.get('kind')}): {outcome}")
        for row in semantics.explain(req, manifest, measured, ctx.policy):
            need = "required" if row.required else "recommended"
            names = ", ".join(row.names) or "-"
            note = f"  {row.note}" if row.note else ""
            print(f"    {row.status:<9} {need:<11} {row.role:<16} {names}{note}")
    return EXIT_OK


def cmd_forge_check(args: argparse.Namespace) -> int:
    """Read Game Forge V2 route reports the way `local` will, and say what
    would count: report problems, category coverage of the eight areas, and
    each area's checks. Reads only; records nothing."""
    from hero_evidence import forge_report
    from hero_evidence.validators import check_metric

    root = args.root.resolve()
    library_path = root / forge_report.LIBRARY_PATH
    if not library_path.is_file():
        print(f"HERO_EVIDENCE_ERROR {forge_report.LIBRARY_PATH.as_posix()} not found under {root}")
        return EXIT_OPERATIONAL_ERROR
    library = he.core.load_json(library_path)
    areas = forge_report.library_areas(library)
    worst = EXIT_OK
    for path in args.report:
        try:
            data = he.core.load_json(path)
        except Exception as exc:  # noqa: BLE001 - report the file, keep going
            print(f"FORGE_REPORT {path} unreadable: {exc}")
            worst = max(worst, EXIT_OPERATIONAL_ERROR)
            continue
        problems = forge_report.validate_report(data, library)
        card = (data.get("routeCard") or {}).get("id") if isinstance(data, dict) and isinstance(data.get("routeCard"), dict) else None
        if problems:
            print(f"FORGE_REPORT {path} route={card or '-'} usable=no")
            for problem in problems:
                print(f"  PROBLEM {problem}")
            worst = max(worst, EXIT_VALIDATION_FAILED)
            continue
        cover = forge_report.coverage(data.get("categoryMap"), library)
        counted = 0
        lines = []
        for area, spec in areas.items():
            measured, gaps, notes = forge_report.read_area(data, area, library)
            cats = ", ".join(cover.get(area) or []) or "no category"
            if measured is None:
                lines.append(f"  {area:<21} not counted ({cats})")
            else:
                counted += 1
                results = []
                for check in spec.get("checks") or []:
                    if not isinstance(check, dict):
                        continue
                    problem = check_metric(check, measured)
                    state = "ok" if problem is None else ("not measured" if isinstance(problem, he.core.Insufficient) else "FAILS")
                    results.append(f"{check.get('metric')}={state}")
                lines.append(f"  {area:<21} counted ({cats}) by {spec.get('requirementId')}: {'; '.join(results)}")
                for key, reason in sorted(gaps.items()):
                    lines.append(f"      incomplete {key}: {reason}")
            for note in notes:
                lines.append(f"      note: {note}")
        print(f"FORGE_REPORT {path} route={card} usable=yes areas_counted={counted}/{len(areas)}")
        print("\n".join(lines))
    return worst


def cmd_new(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    if args.list:
        for name in he_templates.list_templates(root):
            print(name)
        return EXIT_OK
    if not args.template or not args.asset_id:
        print("HERO_EVIDENCE_ERROR new needs --template and --asset-id (or --list)")
        return EXIT_OPERATIONAL_ERROR
    data = he_templates.instantiate(
        he_templates.load_template(root, args.template), args.asset_id, args.display_name or args.asset_id,
        [m.strip() for m in args.morphology.split(",") if m.strip()] if args.morphology else None,
    )
    out = args.out or (DEFAULT_MANIFEST_DIR / f"{args.asset_id}.hero.json")
    out = out if out.is_absolute() else root / out
    if out.exists():
        print(f"HERO_EVIDENCE_ERROR {out} already exists; not overwriting")
        return EXIT_OPERATIONAL_ERROR
    out.parent.mkdir(parents=True, exist_ok=True)
    he_ingest.write_manifest(out, data)
    print(f"HERO_EVIDENCE_NEW {out} from template {args.template} (sources are placeholders until pinned)")
    return EXIT_OK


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
    check.add_argument("--ledger", type=Path, action="append", default=[],
                       help="Also count evidence from a local ledger written by the local command.")
    check.set_defaults(func=cmd_check)

    local = sub.add_parser("local", parents=[common], help="Ingest local evidence for one asset and print its verdict.")
    local.add_argument("asset", help="assetId (e.g. spike_stalker) or a manifest path.")
    local.add_argument("--inbox", type=Path,
                       help="Evidence inbox (default <asset-root>/Builds/HeroEvidence/<assetId>).")
    local.add_argument("--ledger", type=Path, help="Where to write the ledger (default inside the inbox).")
    local.add_argument("--pin", action="store_true",
                       help="Record the real sha256 of sources found on this PC in the manifest.")
    local.add_argument("--recorded-by", default="local-ingest", help="Who ran it (e.g. gpt).")
    local.add_argument("--json-report", type=Path)
    local.add_argument("--source-path", action="append", default=[], metavar="ID=PATH",
                       help="Use this file (relative to --asset-root) for source ID in this run; "
                            "written to the manifest only with --pin. Repeatable.")
    local.set_defaults(func=cmd_local)

    roles = sub.add_parser("roles", parents=[common],
                           help="Show how sockets and clips match their roles on one export report.")
    roles.add_argument("asset", help="assetId or a manifest path.")
    roles.add_argument("--report", type=Path, required=True, help="A ziptide.blender_export_report/1 JSON file.")
    roles.add_argument("--requirement", action="append", default=[], help="Only this requirement id (repeatable).")
    roles.set_defaults(func=cmd_roles)

    forge = sub.add_parser("forge-check",
                           help="Show what a Game Forge V2 route report would count as level evidence (reads only).")
    forge.add_argument("report", type=Path, nargs="+", help="ziptide.forge_route_report/1 JSON files.")
    forge.add_argument("--root", type=Path, default=TOOLS_DIR.parent, help="Repository root.")
    forge.set_defaults(func=cmd_forge_check)

    new = sub.add_parser("new", help="Start a manifest from an acceptance template.")
    new.add_argument("--root", type=Path, default=TOOLS_DIR.parent, help="Repository root.")
    new.add_argument("--template", help="Template class (see --list).")
    new.add_argument("--asset-id")
    new.add_argument("--display-name")
    new.add_argument("--out", type=Path)
    new.add_argument("--morphology", help="Body plan for creatures and companions, e.g. biped,mechanical "
                     "(profiles are in docs/project_art_plan/hero_morphology.json).")
    new.add_argument("--list", action="store_true", help="List the templates.")
    new.set_defaults(func=cmd_new)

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
