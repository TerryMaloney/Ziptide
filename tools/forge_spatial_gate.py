#!/usr/bin/env python3
"""Forge V2 spatial validation: vehicles, traversal, interiors/scale, interaction persistence.

Reads one or more spatial export documents (schema ziptide.spatial_export.v1) and reports
findings. A document is either a Unity editor export (the adapter GPT adds; contract in
docs/pilot26/SPATIAL_EXPORT_SCHEMA.md) or one of the hand-built fixtures in tools/forge_spatial.

Commands:
  check FILE...            run every suite whose section is present; exit 1 on critical/major
  fixtures --write DIR     write the built-in fixtures as JSON (they fail on purpose)
  fixtures --list          list fixture names

A pass covers measured geometry at the document's evidence tier and nothing else: never rendered,
packaged, headset or human visual acceptance.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from forge_spatial import fixtures, suites  # noqa: E402


def cmd_check(paths, out_path, quiet) -> int:
    all_reports = []
    worst = 0
    for p in paths:
        doc = json.loads(Path(p).read_text(encoding="utf-8"))
        reports = suites.run_all(doc)
        for r in reports:
            j = r.to_json()
            j["source_file"] = str(p)
            all_reports.append(j)
            if not quiet:
                print("%s  %-11s %-28s tier=%s" % (j["status"].upper(), j["suite"], j["subject"], j["evidence_tier"]))
                for f in j["findings"]:
                    if f["severity"] in ("critical", "major") or not quiet:
                        pol = f.get("details", {}).get("policy")
                        print("   [%s] %s%s: %s" % (f["severity"], f["check"], " (%s)" % pol if pol else "", f["message"]))
            if j["status"] == "fail":
                worst = 1
    if out_path:
        Path(out_path).write_text(json.dumps({"reports": all_reports}, indent=2) + "\n", encoding="utf-8")
    return worst


def cmd_fixtures(write_dir, list_only) -> int:
    if list_only or not write_dir:
        for k in fixtures.ALL:
            print(k)
        return 0
    d = Path(write_dir)
    d.mkdir(parents=True, exist_ok=True)
    for name, fn in fixtures.ALL.items():
        (d / (name + ".json")).write_text(json.dumps(fn(), indent=2) + "\n", encoding="utf-8")
        print("wrote", d / (name + ".json"))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("files", nargs="+")
    c.add_argument("--json-out")
    c.add_argument("--quiet", action="store_true")
    f = sub.add_parser("fixtures")
    f.add_argument("--write", metavar="DIR")
    f.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return cmd_check(a.files, a.json_out, a.quiet)
    return cmd_fixtures(a.write, a.list)


if __name__ == "__main__":
    sys.exit(main())
