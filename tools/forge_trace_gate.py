#!/usr/bin/env python3
"""Forge trace: what was made from what, and what a change ripples into.

Builds one graph from files already in the repo (story catalog, world specs, Unity world packs and
layouts, concept intake, keeper sidecars, hero manifests, GPT's route cards when present, and
hand-declared chains in trace_links.json), hashes every node, and compares with an accepted baseline.

Commands:

  check            graph is well formed: no dangling inputs, no cycles, no duplicate ids (exit 2 on errors)
  status           new / changed / stale / affected since the accepted baseline (report only, exit 0)
  impact ID        everything downstream of a node: "if I change this, what else may change?"
  trace ID         everything upstream of a node: "what was this made from?"
  accept [--only ID ...]   record current hashes as the baseline (writes trace_baseline.json only)
  export           the whole graph as JSON
  verify-external --asset-root DIR   on the PC: hash external files and compare with declared hashes

Read only toward everything except its own baseline file. Standard library only.
See docs/production/game_forge/trace/FORGE_TRACE.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from forge_trace import graph as g  # noqa: E402
from forge_trace import sources  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TRACE_DIR = Path("docs/production/game_forge/trace")


def build(root: Path, config_path: Path | None = None) -> tuple[g.Graph, list[str]]:
    cfg_path = config_path or (root / TRACE_DIR / "trace_config.json")
    config = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    nodes, notes = sources.collect(root, config)
    graph = g.Graph(nodes)
    graph.compute(root)
    return graph, notes


def _print_findings(graph: g.Graph, warnings: bool) -> int:
    errors = 0
    for f in graph.findings:
        if f.level == g.ERROR:
            errors += 1
            print(f"  {f}")
        elif warnings:
            print(f"  {f}")
    return errors


def cmd_check(args: argparse.Namespace) -> int:
    graph, notes = build(Path(args.repo))
    for n in notes:
        print(f"  INFO {n}")
    errors = _print_findings(graph, args.warnings)
    warns = sum(1 for f in graph.findings if f.level == g.WARN)
    kinds: dict[str, int] = {}
    for n in graph.nodes.values():
        kinds[n.kind] = kinds.get(n.kind, 0) + 1
    print("FORGE_TRACE_CHECK nodes=%d errors=%d warnings=%d %s" % (
        len(graph.nodes), errors, warns, " ".join(f"{k}={v}" for k, v in sorted(kinds.items()))))
    if warns and not args.warnings:
        print("  (run with --warnings to list them)")
    return 2 if errors else 0


def cmd_status(args: argparse.Namespace) -> int:
    root = Path(args.repo)
    graph, _ = build(root)
    base = g.load_baseline(root / TRACE_DIR / "trace_baseline.json")
    if not base:
        print("FORGE_TRACE_STATUS no baseline yet; run accept once Terry is happy with the current state")
        return 0
    st = graph.status(base)
    if args.json:
        print(json.dumps(st, indent=1))
        return 0
    for key, label in (("changed", "CHANGED (its own content differs from the baseline)"),
                       ("stale", "STALE (made from inputs that changed; remake or review)"),
                       ("affected", "MAY BE AFFECTED once the stale ones are remade"),
                       ("new", "NEW"), ("removed", "REMOVED")):
        if st[key]:
            print(f"{label}:")
            for nid in st[key]:
                print(f"  {nid}")
    print("FORGE_TRACE_STATUS " + " ".join(f"{k}={len(v)}" for k, v in st.items()))
    return 0


def _need(graph: g.Graph, nid: str) -> bool:
    if nid not in graph.nodes:
        print(f"FORGE_TRACE unknown node {nid}")
        close = sorted(i for i in graph.nodes if nid.lower() in i.lower())[:10]
        if close:
            print("  did you mean: " + ", ".join(close))
        return False
    return True


def cmd_impact(args: argparse.Namespace) -> int:
    graph, _ = build(Path(args.repo))
    if not _need(graph, args.id):
        return 1
    down = graph.downstream(args.id)
    print(f"Changing {args.id} may affect {len(down)} node(s):")
    for nid in down:
        n = graph.nodes[nid]
        print(f"  {nid}  [{n.kind}]" + (f"  {n.note}" if n.note else ""))
    return 0


def cmd_trace(args: argparse.Namespace) -> int:
    graph, _ = build(Path(args.repo))
    if not _need(graph, args.id):
        return 1
    up = graph.upstream(args.id)
    n = graph.nodes[args.id]
    print(f"{args.id} [{n.kind}] is made from {len(up)} node(s)" + (f", producer {n.producer}" if n.producer else "") + ":")
    for nid in up:
        print(f"  {nid}  [{graph.nodes[nid].kind}]")
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    root = Path(args.repo)
    graph, _ = build(root)
    if any(f.level == g.ERROR for f in graph.findings):
        _print_findings(graph, False)
        print("FORGE_TRACE_ACCEPT refused: fix the errors first")
        return 2
    n = g.write_baseline(root / TRACE_DIR / "trace_baseline.json", graph, args.only)
    print(f"FORGE_TRACE_ACCEPT nodes={n}" + (f" updated={len(args.only)}" if args.only else ""))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    graph, notes = build(Path(args.repo))
    print(json.dumps({"schema": "ziptide.forge_trace/1", "notes": notes,
                      "findings": [f.__dict__ for f in graph.findings],
                      "nodes": [graph.nodes[i].as_json() for i in sorted(graph.nodes)]}, indent=1))
    return 0


def cmd_verify_external(args: argparse.Namespace) -> int:
    graph, _ = build(Path(args.repo))
    asset_root = Path(args.asset_root)
    bad = checked = 0
    for nid in sorted(graph.nodes):
        for e in graph.nodes[nid].external:
            p = asset_root / e.path
            if not e.sha256 or not p.is_file():
                print(f"  SKIP {nid} {e.path}: " + ("no declared hash" if not e.sha256 else "file not under asset root"))
                continue
            checked += 1
            actual = hashlib.sha256(p.read_bytes()).hexdigest()
            if actual != e.sha256:
                bad += 1
                print(f"  MISMATCH {nid} {e.path}: declared {e.sha256[:12]} actual {actual[:12]}")
    print(f"FORGE_TRACE_VERIFY_EXTERNAL checked={checked} mismatched={bad}")
    return 2 if bad else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repo", default=str(ROOT))
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--warnings", action="store_true")
    c.set_defaults(fn=cmd_check)
    s = sub.add_parser("status")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_status)
    for name, fn in (("impact", cmd_impact), ("trace", cmd_trace)):
        x = sub.add_parser(name)
        x.add_argument("id")
        x.set_defaults(fn=fn)
    a = sub.add_parser("accept")
    a.add_argument("--only", nargs="*")
    a.set_defaults(fn=cmd_accept)
    sub.add_parser("export").set_defaults(fn=cmd_export)
    v = sub.add_parser("verify-external")
    v.add_argument("--asset-root", required=True)
    v.set_defaults(fn=cmd_verify_external)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
