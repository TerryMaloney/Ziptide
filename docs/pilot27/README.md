# Pilot 27: independent quality engineering and simulation

Stacked on `claude/pilot26-quality` (draft PR 128). Nothing here merges or deploys.

## GitHub copy vs GPT's local checkout

Every Pilot 27 report was produced from the GitHub branch, not from `C:\Ziptide-gpt`. GPT has
taken reviewed parts of PR 128 into the local checkout with further changes, and generates scenes
locally (for example SpaceLane_Trial and W011_Undercroft) that are not in git. So:

- A validator here can show it **detects** a defect class (fixtures prove that).
- It cannot say a defect **is or isn't in the game** until it runs on an export from GPT's
  checkout, stamped with that checkout's commit and worktree fingerprint.
- No headset complaint is accepted by anything in this folder. Closing one needs Terry's
  human acceptance record.

## Evidence classes (kept separate in every report)

`tools/forge_quality/evidence.py` wraps every report in a `ziptide.quality_report.v1` envelope
with source commit, worktree fingerprint, input and scene hashes, build fingerprint (APK methods
only), verification method, coverage, exclusions, tested player configurations, remaining
uncertainty and the list of stronger methods it does **not** cover.

| Method | Tier | Meaning |
|---|---|---|
| static_source_analysis | static | read files in git, no Unity |
| synthetic_fixture | simulated | hand-built data that proves a check fires |
| exported_scene_analysis | editor_execution | geometry exported from a real scene by Unity |
| unity_execution | editor_execution | ran in the Unity editor or batch mode |
| packaged_apk | packaged_apk | checked against a built APK (hash required) |
| headset_telemetry | real_headset | logs from a Quest run |
| human_acceptance | human_visual | Terry's own judgment; the only thing that closes a complaint |

## Batches

| Batch | Priority | Status | Docs |
|---|---|---|---|
| 1 | Human-scale spatial validation + evidence envelope | done, fixtures only | `HUMAN_SCALE.md`, `QUALITY_EXPORT_SCHEMA.md` |
| 2 | Skiff and ship continuous simulation | done, fixtures only | `VEHICLE_SIMULATION.md` |
| 3 | Journey route graph and room purpose | done, fixtures + GitHub-copy model | `JOURNEY.md` |
| 4 | Interface and arm-HUD audit | done, fixtures only (no right-arm HUD on GitHub) | `INTERFACE.md` |
| 5 | Toxic City performance attribution | done, fixtures + committed-scene parse (reported totals not on GitHub) | `PERFORMANCE.md` |
| 6 | Five preflight findings | done: reconstructed from patcher source (GPT's output not on GitHub); gate scene-root fix tested | `PREFLIGHT_FINDINGS.md` |
| 7 | Evidence classes, ranked defects, lessons | done: envelope rules + broken envelopes, coverage map, ranked defects | `EVIDENCE.md` |

## Commands

```
python3 tools/forge_quality_gate.py selftest
python3 tools/forge_quality_gate.py check docs/pilot27/fixtures/human_scale_failing.json
python3 tools/forge_quality_gate.py fixtures --write docs/pilot27/fixtures
python3 tools/forge_quality_gate.py envelope-check report.json
python3 tools/forge_quality_gate.py hud-sweep docs/pilot27/fixtures/interface_passing.json
python3 tools/forge_quality_gate.py scene-inventory Ziptide/Assets/Ziptide/Scenes/ToxicCity.unity --out inv.json
python3 tools/forge_quality_gate.py perf-rank docs/pilot27/fixtures/performance_failing.json
python3 -m unittest tools/tests/test_forge_quality_gate.py
python3 tools/level_invariants_gate.py --project tools/tests/fixtures/level_invariants/local_reconstruction
python3 -m unittest tools/tests/test_level_invariants_gate.py
```

The test file matches CI's `test_*_gate.py` pattern, so it runs in the existing Python CI step.
Standard library only.
