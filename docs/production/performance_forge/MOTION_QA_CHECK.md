# Motion QA check (Pilot 64) · how to run it and what it says

Report-only, offline, standard-library Python. Reads exported `ziptide.motion_clip/1` JSON (local files
only), optionally an acceptance file, and writes `ziptide.motion_qa_report/1`. Never blocks a merge,
writes no baseline, changes no shared gate. Contract: `contracts/motion_qa_contract.json`.

```
python3 tools/motion_qa_check.py check CLIP.json [--acceptance FILE] [--json OUT] [--md OUT] [--exit-code]
python3 tools/motion_qa_check.py selftest               # 21 committed synthetic fixtures
python3 tools/motion_qa_check.py verify-fixtures        # regenerate, compare bytes
python3 tools/motion_qa_check.py validate-interaction   # Dispatch + 7 trade stations
python3 -m unittest discover -s tools/performance_forge/tests -v
```

## Codes

| Code | Severity | Question it answers | Measured | Threshold (provisional) | Source of threshold |
|---|---|---|---|---|---|
| `foot_slide` | fail | does a planted foot stay put? | drift from the first planted frame (m), max speed, skate frames | `slideDriftM` 0.03; speed 0.2 m/s reported | speed and contact height from NVIDIA Kimodo's foot-skate metric [PF19]; drift [INF] |
| `foot_float` | fail | is an authored plant on the ground? | height above floor minus contact offset | `floatHeightM` 0.03 for ≥3 frames | [INF] |
| `floor_penetration` | fail | is any joint under the floor? | depth | 0.02 m | [INF] |
| `collider_penetration` | fail | does a joint or bone pass through set dressing? | frames inside a box (joint or 3 samples per bone) | margin 0.01 m | [INF] |
| `missed_contact` | fail | does the hand reach the handle (grip: every frame; touch: at least once)? | gap (m) | contact `tolM` (default 0.03) | [INF]; calibrate with Terry (M5) |
| `unreachable_grip` | fail | could the arm reach the target at all? | required reach vs rest arm length | arm × 1.0 + 0.02 m | [INF]; suppresses `missed_contact` for that contact |
| `detached_tool` | fail | does a held prop stay in the hand? | drift of the hand-to-prop distance | attachment `tolM` 0.015 | [INF] |
| `prop_moves_unowned` | warn | does a prop move with no hand, tool or free-flight window? | frames | 0.05 m/s | [INF] |
| `handoff_gap` | fail | do the hands meet at a hand-off? | gap at the hand-off frame | `maxGapM` 0.08 | [INF] |
| `handoff_owner_mismatch` | fail | does one hand release as the other grips? | attachments around the frame | ±2 frames | [INF] |
| `handoff_prop_jump` | fail | does the prop teleport between hands? | step at the hand-off | 0.05 m | [INF] |
| `bone_stretch` | fail | does a bone change length (retarget scale, IK stretch)? | ratio vs frame 0 | 5% | [INF] |
| `joint_limit` | fail | does a hinge leave its range or bend the wrong way? | angle, bend sign vs `axisFrom` | per hinge | [INF] |
| `discontinuity` | fail | is there a one-frame pop? | step vs local median | > 0.10 m and > 4× median | [INF] |
| `accel_spike` | warn | is there jitter or an unmotivated snap? | acceleration / limit | root 40, head 60, hands and feet 150, other 120, props 200 m/s²; ×3 in `strike` windows | [INF] |
| `loop_seam` | fail | does a loop close? | last vs first pose | 0.02 m | [INF] |
| `foot_skate_ratio` | info | Kimodo-style ratio, for calibration only | ratio | — | [PF19] |

## What it cannot see

Rotations, twist and finger poses; mesh-level clipping and skin stretching; timing, weight, appeal and
readability of intent; comfort at real distance. Those need eyes in the headset. A pass on a synthetic
fixture proves the checker, not an asset.

## Connection to PR #138 (visual QA)

Same report shape (`verdict`, `evidenceTier`, `findings` with `measured`, `threshold`, `confidence`,
`subjects`, hashed `inputs`, provisional `thresholds`, `limits`) and the same subject ids (PR #136 trace
nodes). Each failing finding adds a `visualQaBookmarks` entry: the worst frame and the joint or prop to
look at. The editor owner freezes that frame and exports a matched before/after capture for
`tools/visual_qa_check.py`. Motion QA says *something physical is wrong at frame N*; visual QA says
*whether it shows*, including in one eye only.

## Fixtures (21, all original and synthetic)

Positive (must pass): `01_walk_clean`, `05_walk_skid_allowed` (false-positive guard: declared skid and a
1.5 cm settle), `06_dispatch_clean`, `16_handoff_clean`, `18_idle_loop_clean`, `20_hexapod_clean`.
Negative (one realistic defect each): `02` foot slide, `03` floating, `04` floor penetration, `07`
retarget without IK, `08` tube out of reach, `09` detached stamp, `10` missed cap touch, `11` elbow bends
the wrong way, `12` pop, `13` jitter (warn), `14` shelf penetration, `15` forearm stretch, `17` hand-off
mismatch, `19` loop seam, `21` hexapod slide. `expected.json` in each folder says why.

## Real exports

`blender_demo/` holds two clips exported from Blender 5.3.1 by `tools/performance_forge/blender_demo.py`
(contract-driven stamp clips for two bodies and personalities), their reports and FBX files.
