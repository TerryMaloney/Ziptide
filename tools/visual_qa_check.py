#!/usr/bin/env python3
"""Pilot 63 visual QA check: compare a matched before/after capture of one view. Report only.

    python3 tools/visual_qa_check.py check BEFORE.json AFTER.json [--acceptance FILE] [--json OUT] [--md OUT]
    python3 tools/visual_qa_check.py selftest            # run the committed synthetic fixtures
    python3 tools/visual_qa_check.py verify-fixtures     # regenerate fixtures and compare bytes
    python3 tools/visual_qa_check.py fixtures --out DIR  # write the synthetic fixtures somewhere
    python3 tools/visual_qa_check.py examples            # rewrite the example reports from the fixtures
    python3 tools/visual_qa_check.py robustness          # noise and shift sweep over four fixtures

Inputs are local files only: a capture manifest (ziptide.visual_capture/1) plus the PNGs it names,
exported next to it. Nothing is uploaded. Exit code is 0 whatever the findings (report only) unless
--exit-code is given; 2 means the inputs could not be read. See docs/production/visual_qa/VISUAL_QA_CHECK.md.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from visual_qa.capture import CaptureError  # noqa: E402
from visual_qa.fixtures import write_all  # noqa: E402
from visual_qa.png import PngError  # noqa: E402
from visual_qa.report import load_thresholds, run_pair, to_markdown  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
FIXTURES = REPO / "docs" / "production" / "visual_qa" / "fixtures"
EXAMPLES = REPO / "docs" / "production" / "visual_qa" / "examples"


def cmd_check(args) -> int:
    try:
        th = load_thresholds(Path(args.acceptance) if args.acceptance else None)
        report = run_pair(Path(args.before), Path(args.after), th)
    except (CaptureError, PngError, ValueError, OSError) as exc:
        print(f"visual_qa_check: {exc}", file=sys.stderr)
        return 2
    md = to_markdown(report)
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if args.md:
        Path(args.md).write_text(md, encoding="utf-8")
    print(md, end="")
    if args.exit_code and report["verdict"] != "pass":
        return 1
    return 0


def run_selftest(folder: Path) -> list:
    rows = []
    for case in sorted(p for p in folder.iterdir() if p.is_dir()):
        exp = json.loads((case / "expected.json").read_text(encoding="utf-8"))
        report = run_pair(case / "before.json", case / "after.json")
        got = sorted({f["code"] for f in report["findings"] if f["severity"] in ("fail", "warn")})
        ok = got == exp["codes"] and report["verdict"] == exp["verdict"]
        naive = ", ".join(f"{e}: {n['wouldSay']}" for e, n in sorted(report["naiveWholeFrameDiff"].items()))
        rows.append({"case": case.name, "ok": ok, "verdict": report["verdict"], "expectedVerdict": exp["verdict"],
                     "codes": got, "expectedCodes": exp["codes"], "naive": naive})
    return rows


def cmd_selftest(args) -> int:
    rows = run_selftest(Path(args.fixtures))
    for r in rows:
        mark = "ok  " if r["ok"] else "MISS"
        print(f"{mark} {r['case']:<32} verdict={r['verdict']:<12} naive diff [{r['naive']}] codes={','.join(r['codes']) or '-'}")
        if not r["ok"]:
            print(f"     expected verdict={r['expectedVerdict']} codes={','.join(r['expectedCodes']) or '-'}")
    bad = [r for r in rows if not r["ok"]]
    print(f"{len(rows) - len(bad)}/{len(rows)} fixture cases behave as expected")
    return 1 if bad or not rows else 0


def cmd_verify_fixtures(args) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        write_all(Path(tmp))
        cmp = filecmp.dircmp(tmp, args.fixtures)
        problems = []

        def walk(d, rel=""):
            problems.extend(f"only in fresh run: {rel}{n}" for n in d.left_only)
            problems.extend(f"only in committed: {rel}{n}" for n in d.right_only)
            _, mismatch, errors = filecmp.cmpfiles(d.left, d.right, d.common_files, shallow=False)
            problems.extend(f"differs: {rel}{n}" for n in mismatch + errors)
            for name, sub in d.subdirs.items():
                walk(sub, f"{rel}{name}/")

        walk(cmp)
    for p in problems:
        print(p)
    print("fixtures reproduce byte for byte" if not problems else f"{len(problems)} differences")
    return 1 if problems else 0


def cmd_examples(args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for case in sorted(p for p in Path(args.fixtures).iterdir() if p.is_dir()):
        report = run_pair(case / "before.json", case / "after.json")
        (out / f"{case.name}.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        (out / f"{case.name}.md").write_text(to_markdown(report), encoding="utf-8")
    print(f"wrote example reports to {out}")
    return 0


def cmd_robustness(args) -> int:
    from visual_qa.robustness import run, to_markdown as rob_md
    print(rob_md(run(Path(args.fixtures))), end="")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="compare one before/after pair")
    c.add_argument("before")
    c.add_argument("after")
    c.add_argument("--acceptance", help="ziptide.visual_acceptance/1 file with threshold overrides")
    c.add_argument("--json", help="write the JSON report here")
    c.add_argument("--md", help="write the Markdown report here")
    c.add_argument("--exit-code", action="store_true", help="exit 1 when the verdict is not pass (for local scripts)")
    s = sub.add_parser("selftest", help="run the committed synthetic fixtures")
    s.add_argument("--fixtures", default=str(FIXTURES))
    v = sub.add_parser("verify-fixtures", help="regenerate fixtures and compare with the committed ones")
    v.add_argument("--fixtures", default=str(FIXTURES))
    f = sub.add_parser("fixtures", help="write the synthetic fixtures")
    f.add_argument("--out", required=True)
    e = sub.add_parser("examples", help="rewrite the example reports from the fixtures")
    e.add_argument("--fixtures", default=str(FIXTURES))
    e.add_argument("--out", default=str(EXAMPLES))
    r = sub.add_parser("robustness", help="noise and shift sweep over four fixtures (synthetic)")
    r.add_argument("--fixtures", default=str(FIXTURES))
    args = ap.parse_args(argv)
    if args.cmd == "examples":
        return cmd_examples(args)
    if args.cmd == "robustness":
        return cmd_robustness(args)
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd == "selftest":
        return cmd_selftest(args)
    if args.cmd == "verify-fixtures":
        return cmd_verify_fixtures(args)
    names = write_all(Path(args.out))
    print(f"wrote {len(names)} cases to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
