#!/usr/bin/env python3
"""Reality map command line: what the shipped game uses, and what only looks finished. Read-only, offline, not in CI.

  python3 tools/reality_map_check.py selftest   run the unit tests
  python3 tools/reality_map_check.py run        rebuild the results file (a few seconds)
  python3 tools/reality_map_check.py verify     say what changed since the results file was written
  python3 tools/reality_map_check.py travel     list every scene a player can reach, and how
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reality_map import content, trace  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "docs/production/reality_map/results/reality_map.json"


def build():
    return {"code": trace.report(), "content": content.report()}


def flat(x, at=""):
    if isinstance(x, dict) and x:
        return {k: v for key, y in x.items() for k, v in flat(y, "%s/%s" % (at, key)).items()}
    return {at: x}


def main(args):
    what = args[0] if args else ""
    if what == "selftest":
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent / "reality_map/tests"))
        return not unittest.TextTestRunner().run(suite).wasSuccessful()
    if what == "run":
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_bytes((json.dumps(build(), indent=1, sort_keys=True) + "\n").encode())
        print("wrote", OUT.relative_to(OUT.parents[4]))
        return 0
    if what == "verify":
        old, new = flat(json.loads(OUT.read_text())), flat(json.loads(json.dumps(build())))
        changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
        for k in changed:
            print("changed", k, ":", old.get(k), "->", new.get(k))
        print("OK: nothing changed" if not changed else "%d differences" % len(changed))
        return bool(changed)
    if what == "travel":
        got = content.travel(content.Repo())
        for scene, how in got["reached"].items():
            print("%-22s %s" % (scene, how))
        for scene in got["missed"]:
            print("%-22s NO WAY IN" % scene)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
