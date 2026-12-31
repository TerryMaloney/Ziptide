#!/usr/bin/env python3
"""Pilot 66 Replay Forge command line. Offline, standard library only, no real saves, not in CI.

  python3 tools/replay_forge_check.py selftest          run the unit tests
  python3 tools/replay_forge_check.py run [section...]  rebuild results (about a minute on 4 cores)
  python3 tools/replay_forge_check.py verify            recompute a sample and compare with committed results
  python3 tools/replay_forge_check.py seed cone walls 7 show one pull trial, step by step

Sections: saves pull route vault layout walk vectors first_hour flats comfort hints
"""
import csv
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_forge import comfort, first_hour, flats, hints, layout, pull, route, saves, scene, vault, vectors, walk  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "docs/production/replay_forge/results"
SECTIONS = ("saves", "pull", "route", "vault", "layout", "walk", "vectors", "first_hour", "flats", "comfort", "hints")


def _put(name, text):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_bytes(text.encode("utf-8"))
    print("wrote", (OUT / name).relative_to(OUT.parents[3]))


def _json(doc):
    return json.dumps(doc, indent=1, sort_keys=True) + "\n"


def _csv(columns, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(columns)
    w.writerows([[int(v) if isinstance(v, bool) else ("" if v is None else v) for v in r] for r in rows])
    return f.getvalue()


def run(sections):
    for s in sections or SECTIONS:
        if s == "layout":
            doc = layout.export()
            _put("layout_candidates.json", _json(doc))
            _put("LAYOUT_CANDIDATES.md", layout.markdown(doc))
        elif s == "walk":
            doc = walk.report()
            doc["zipline"] = {"as_built": walk.zipline(), "level_line_no_sag_on_handle": walk.zipline(0.0, 2.2, 2.2)}
            doc["acid"] = walk.acid()
            doc["olderBake"] = scene.boxes(r"RelayVault_(Floor|Wall_.*)|ElevatedWalkway_.*|Bridge_.*|Railing_[LR]|Marker_relay_node")
            _put("walk.json", _json(doc))
        elif s == "vectors":
            _put("pull_vectors.json", _json(vectors.export()))
        elif s == "first_hour":
            _put("first_hour.json", _json(first_hour.report(OUT.parents[3])))
        elif s == "hints":
            _put("hints.json", _json(hints.report(OUT.parents[3])))
        elif s == "flats":
            _put("flats.json", _json(flats.report(OUT.parents[3])))
        elif s == "comfort":
            _put("comfort.json", _json(comfort.report(OUT.parents[3])))
        elif s == "saves":
            _put("saves.json", _json(saves.report()))
        elif s == "pull":
            doc = pull.report()
            _put("pull_seeds.csv", _csv(pull.SEED_COLUMNS, doc.pop("seedRows")))
            _put("pull.json", _json(doc))
        elif s in ("route", "vault"):
            doc = {"route": route, "vault": vault}[s].report()
            rows = doc.pop("rows")
            _put(s + "_seeds.csv", _csv(list(rows[0]), [[json.dumps(v) if isinstance(v, list) else v for v in r.values()] for r in rows]))
            _put(s + ".json", _json(doc))
        else:
            sys.exit("unknown section: %s" % s)


def verify():
    bad = []
    if (OUT / "layout_candidates.json").read_text(encoding="utf-8") != _json(layout.export()):
        bad.append("layout_candidates.json differs (did the worldspec change?)")
    if (OUT / "pull_vectors.json").read_text(encoding="utf-8") != _json(vectors.export()):
        bad.append("pull_vectors.json differs")
    if (OUT / "first_hour.json").read_text(encoding="utf-8") != _json(first_hour.report(OUT.parents[3])):
        bad.append("first_hour.json differs (did the beat list change?)")
    if (OUT / "comfort.json").read_text(encoding="utf-8") != _json(comfort.report(OUT.parents[3])):
        bad.append("comfort.json differs (did the turn code or presets change?)")
    if (OUT / "hints.json").read_text(encoding="utf-8") != _json(hints.report(OUT.parents[3])):
        bad.append("hints.json differs (did a RILL line or a first-hour position change?)")
    committed = json.loads((OUT / "vault.json").read_text(encoding="utf-8"))
    if committed["machine"] != vault.explore():
        bad.append("vault.json state machine differs")
    old = json.loads((OUT / "saves.json").read_text(encoding="utf-8"))["scenarios"]
    for name, fn in saves.SCENARIOS.items():
        for k in saves.GAMES:
            if old[name][k] != json.loads(json.dumps(fn(k))):
                bad.append("saves.json %s/%s differs" % (name, k))
    rows = (OUT / "pull_seeds.csv").read_text(encoding="utf-8").splitlines()[1::97]
    jobs = [(r.split(",")[0], r.split(",")[1], int(r.split(",")[2])) for r in rows]
    for want, got in zip(rows, pull.run_many(jobs)):
        if _csv([], [[got[c] for c in pull.SEED_COLUMNS]]).strip() != want:
            bad.append("pull seed differs: " + want)
    print("\n".join(bad) or "OK: %d pull seeds, saves, vault and layout match the committed results" % len(rows))
    return 1 if bad else 0


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "selftest":
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent / "replay_forge/tests"))
        return 0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1
    if cmd == "run":
        run(argv[1:])
        return 0
    if cmd == "verify":
        return verify()
    if cmd == "seed" and len(argv) == 4:
        print(json.dumps(pull.trial(argv[1], argv[2], int(argv[3]), trace=True), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
