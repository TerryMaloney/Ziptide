#!/usr/bin/env python3
"""Ziptide Forge provenance gate: which source and build did a result come from, and what tier is it.

Commands
  fingerprint       content fingerprint of the working tree (dirty or clean, pushed or not)
  manifest          the per-file lines behind the fingerprint, to diff two machines
  stamp RESULT      write RESULT.evidence.json: fingerprint, tier, claims, build hash, result hash
  verify RESULT...  is each stamped result from the current source (and build)?
  judge FILE        judge claims against stamped evidence (ziptide.claims.v1)
  matrix-check FILE validate an acceptance matrix (ziptide.acceptance_matrix.v1)
  tiers             print the evidence tier ladder

Exit codes: 0 ok, 1 a check failed, 2 usage or input error.
See docs/pilot26/PROVENANCE.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from forge_provenance import fingerprint as fpmod  # noqa: E402
from forge_provenance import matrix as mx  # noqa: E402
from forge_provenance.tiers import (BUILD_TIERS, MATCH, MATCH_LOCAL, TIERS, Evidence, Target,  # noqa: E402
                                    judge_claim, provenance, tier_rank)

EVIDENCE_SCHEMA = "ziptide.evidence_provenance.v1"
CLAIMS_SCHEMA = "ziptide.claims.v1"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _scope(args: argparse.Namespace) -> list[str]:
    return args.scope or list(fpmod.UNITY_SCOPE)


def _current_fp(args: argparse.Namespace) -> dict:
    if getattr(args, "fingerprint_file", None):
        return json.loads(Path(args.fingerprint_file).read_text(encoding="utf-8"))
    return fpmod.fingerprint(Path(args.repo), _scope(args), args.include_ignored or [])


def _build(args: argparse.Namespace) -> str:
    if getattr(args, "apk", None):
        return _sha256(Path(args.apk))
    return (getattr(args, "build_sha256", None) or "").lower()


def cmd_fingerprint(args: argparse.Namespace) -> int:
    fp = fpmod.fingerprint(Path(args.repo), _scope(args), args.include_ignored or [])
    text = json.dumps(fp, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text if not args.quiet else fp["content_fingerprint"])
    if fp["worktree_dirty"]:
        print(f"DIRTY: {len(fp['modified_files'])} modified, {len(fp['untracked_files'])} untracked in scope. "
              "Results from this tree are local until committed.", file=sys.stderr)
    return 0


def cmd_manifest(args: argparse.Namespace) -> int:
    for line in fpmod.manifest_lines(Path(args.repo), _scope(args)):
        print(line)
    return 0


def cmd_stamp(args: argparse.Namespace) -> int:
    result = Path(args.result)
    if not result.is_file():
        print(f"no such result file {result}", file=sys.stderr)
        return 2
    try:
        tier_rank(args.tier)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    build = _build(args)
    if args.tier in BUILD_TIERS and not build:
        print(f"{args.tier} evidence needs --apk or --build-sha256", file=sys.stderr)
        return 2
    fp = _current_fp(args)
    out = result.with_name(result.name + ".evidence.json")
    if out.exists() and not args.force:
        print(f"refusing to overwrite {out}; an earlier stamp is history", file=sys.stderr)
        return 2
    data = {
        "schema": EVIDENCE_SCHEMA,
        "result_file": result.name,
        "result_sha256": _sha256(result),
        "tier": args.tier,
        "claims": args.claim or [],
        "passed": not args.failed,
        "content_fingerprint": fp["content_fingerprint"],
        "worktree_dirty": fp["worktree_dirty"],
        "base_commit": fp["base_commit"],
        "branch": fp["branch"],
        "modified_files": sorted(fp["modified_files"]),
        "untracked_files": sorted(fp["untracked_files"]),
        "build_sha256": build,
        "scene": args.scene or "",
        "device": args.device or "",
        "unity": args.unity or "",
        "stamped_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"STAMPED {out.name}: {args.tier}, source {data['content_fingerprint'][:12]}"
          f"{' (DIRTY, local only)' if data['worktree_dirty'] else ''}"
          f"{', build ' + build[:12] if build else ''}")
    return 0


def _load_evidence(result: Path) -> tuple[dict | None, str]:
    side = result.with_name(result.name + ".evidence.json")
    if not side.is_file():
        return None, "no evidence stamp"
    data = json.loads(side.read_text(encoding="utf-8"))
    if data.get("schema") != EVIDENCE_SCHEMA:
        return None, f"stamp schema must be {EVIDENCE_SCHEMA}"
    if not result.is_file():
        return None, "result file missing"
    if _sha256(result) != data.get("result_sha256"):
        return None, "result file changed after it was stamped"
    return data, ""


def cmd_verify(args: argparse.Namespace) -> int:
    target = Target(_current_fp(args)["content_fingerprint"], _build(args))
    bad = 0
    for r in args.results:
        data, why = _load_evidence(Path(r))
        if data is None:
            print(f"UNVERIFIABLE {r}: {why}")
            bad += 1
            continue
        state, why = provenance(Evidence.from_json(data), target)
        label = {MATCH: "CURRENT", MATCH_LOCAL: "CURRENT-LOCAL"}.get(state, state.upper())
        print(f"{label:13} {r} [{data['tier']}]: {why}")
        if state not in (MATCH, MATCH_LOCAL) or (state == MATCH_LOCAL and args.strict):
            bad += 1
    return 1 if bad else 0


def cmd_judge(args: argparse.Namespace) -> int:
    spec = json.loads(Path(args.file).read_text(encoding="utf-8"))
    if spec.get("schema") != CLAIMS_SCHEMA:
        print(f"schema must be {CLAIMS_SCHEMA}", file=sys.stderr)
        return 2
    base = Path(args.file).parent
    evidence: list[Evidence] = []
    for r in spec.get("results", []):
        data, why = _load_evidence(base / r)
        if data is None:
            print(f"skipping {r}: {why}")
            continue
        evidence.append(Evidence.from_json({**data, "location": r}))
    target = Target(spec.get("target", {}).get("content_fingerprint", ""),
                    spec.get("target", {}).get("build_sha256", ""))
    if args.current:
        target.content_fingerprint = _current_fp(args)["content_fingerprint"]
    rows = [judge_claim(c["id"], c["required_tier"], evidence, target) for c in spec.get("claims", [])]
    for v in rows:
        print(f"{v.state:18} {v.claim} (needs {v.required_tier}{', best ' + v.best_tier if v.best_tier else ''})")
        for w in v.why:
            print(f"    {w}")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps([v.__dict__ for v in rows], indent=2) + "\n", encoding="utf-8")
    return 0 if all(v.state == "verified" or (v.state == "verified_local" and not args.strict) for v in rows) else 1


def cmd_matrix(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    current = {"content_fingerprint": args.fingerprint or "", "build_sha256": args.build_sha256 or ""}
    issues = mx.check_matrix(data, current if any(current.values()) else None)
    for i in issues:
        print(i)
    rows = data.get("rows", [])
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.get("status", "?")] = counts.get(r.get("status", "?"), 0) + 1
    print(f"{len(rows)} rows: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    errors = sum(1 for i in issues if i.level == "error")
    return 1 if errors else 0


def cmd_tiers(_: argparse.Namespace) -> int:
    for i, t in enumerate(TIERS):
        print(f"{i} {t}{'  (needs build hash)' if t in BUILD_TIERS else ''}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def src(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--repo", default=".")
        sp.add_argument("--scope", action="append", help="path in scope (repeatable); default Unity project folders")
        sp.add_argument("--include-ignored", action="append", help="ignored path that is still a build input")
        sp.add_argument("--fingerprint-file", help="use a saved fingerprint JSON instead of computing one")

    s = sub.add_parser("fingerprint"); src(s)
    s.add_argument("--json-out"); s.add_argument("--quiet", action="store_true")
    s.set_defaults(fn=cmd_fingerprint)
    s = sub.add_parser("manifest"); src(s); s.set_defaults(fn=cmd_manifest)
    s = sub.add_parser("stamp"); src(s)
    s.add_argument("result"); s.add_argument("--tier", required=True)
    s.add_argument("--claim", action="append"); s.add_argument("--failed", action="store_true")
    s.add_argument("--apk"); s.add_argument("--build-sha256"); s.add_argument("--scene")
    s.add_argument("--device"); s.add_argument("--unity"); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_stamp)
    s = sub.add_parser("verify"); src(s)
    s.add_argument("results", nargs="+"); s.add_argument("--apk"); s.add_argument("--build-sha256")
    s.add_argument("--strict", action="store_true", help="treat uncommitted (local) matches as failures")
    s.set_defaults(fn=cmd_verify)
    s = sub.add_parser("judge"); src(s)
    s.add_argument("file"); s.add_argument("--current", action="store_true")
    s.add_argument("--strict", action="store_true"); s.add_argument("--json-out")
    s.set_defaults(fn=cmd_judge)
    s = sub.add_parser("matrix-check")
    s.add_argument("file"); s.add_argument("--fingerprint"); s.add_argument("--build-sha256")
    s.set_defaults(fn=cmd_matrix)
    s = sub.add_parser("tiers"); s.set_defaults(fn=cmd_tiers)
    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except (RuntimeError, OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
