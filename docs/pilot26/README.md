# Pilot 26: independent quality engineering

Everything here was built from GitHub `main`. Pilot 25 ran from GPT's local checkout, so every
cause named here is a lead until the lines marked **Confirm locally** are checked there.

| File | What it is |
|---|---|
| `PILOT25_FAILURE_ANALYSIS.md` | The 15 Pilot 25 issues: producer, consumer, mechanism, evidence, fix, test, what needs the headset |
| `VEHICLE_LAUNCH_ANALYSIS.md` | P25-01 in depth: why the skiff climbs roofs, with simulation |
| `SPATIAL_EXPORT_SCHEMA.md` | What GPT's Unity editor exporter writes for the spatial checks |
| `PROVENANCE.md` | Content fingerprints, evidence tiers, stamping, and the PR #123 to #127 reconciliation |
| `PERFORMANCE_EVIDENCE.md` | What the in-game frame counter can and cannot show, and how to collect Quest frame times |
| `acceptance_matrix.json` | One row per Pilot 25 complaint, from report to Terry's acceptance |
| `fixtures/` | Synthetic exports that reproduce the Pilot 25 shapes (generated; do not hand-edit) |

Tools (Python 3, no dependencies):

```
python3 tools/forge_spatial_gate.py check docs/pilot26/fixtures/*.json
python3 tools/forge_provenance_gate.py fingerprint
python3 tools/forge_provenance_gate.py matrix-check docs/pilot26/acceptance_matrix.json
python3 -m unittest discover -s tools/tests -p 'test_forge_*_gate.py'
```

Proposed Forge lessons: `docs/production/game_forge/lessons_inbox/claude_20261218_pilot26_lessons.json`
(validated with `forge_lessons_gate.py contract-check` and `preview-batch` from PR #127).
