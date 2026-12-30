# Motion QA: dispatch_retarget_without_ik

Verdict **fail** · evidence tier `synthetic` · 151 frames at 30 fps · fails 6, warnings 0

| Severity | Code | Joint or target | Frames | Measured | Threshold |
|---|---|---|---|---|---|
| fail | `discontinuity` | stamp | 86-87 | stepM 0.1179, localMedianStepM 0.0 | popStepM 0.1, popRatio 4.0 |
| fail | `missed_contact` | worker:wrist_l / extract.open:container@cap | 34-40 | closestM 0.0695 | tolM 0.03 |
| fail | `missed_contact` | worker:wrist_r / extract.park:park | 47-54 | closestM 0.1081 | tolM 0.03 |
| fail | `missed_contact` | worker:wrist_l / stamp.lay:surface | 75-83 | closestM 0.1126 | tolM 0.03 |
| fail | `missed_contact` | worker:wrist_l / route.insert:container@cap | 124-131 | closestM 0.0695 | tolM 0.03 |
| fail | `missed_contact` | worker:wrist_r / route.send:to | 134-138 | closestM 0.1452 | tolM 0.1 |

Calibration only: foot_skate_ratio {'ratio': 0.0, 'contactFrames': 604}

Frames to capture for the visual check (PR #138):
- frame 87 (2.9 s): discontinuity at stamp
- frame 37 (1.233 s): missed_contact at worker:wrist_l
- frame 54 (1.8 s): missed_contact at worker:wrist_r
- frame 78 (2.6 s): missed_contact at worker:wrist_l
- frame 129 (4.3 s): missed_contact at worker:wrist_l
- frame 136 (4.533 s): missed_contact at worker:wrist_r

Limits: Report only: it never blocks a merge, writes no baseline and changes no shared gate. No quality score. It answers narrow physical questions (does the planted foot stay put, does the hand reach the handle, does the tool stay in the hand) and says what it measured. All thresholds are provisional. Two come from a published foot-skate metric; the rest are inference until calibrated against Terry's calls on real exports. Positions only: it cannot see twist, finger poses, mesh-level clipping or skin stretching. Timing, weight, appeal, readability of intent and comfort at real distance need eyes in the headset. A clean report on a synthetic fixture proves the checker, not any real asset.
