# Motion QA: handoff_mismatch

Verdict **fail** · evidence tier `synthetic` · 51 frames at 30 fps · fails 2, warnings 0

| Severity | Code | Joint or target | Frames | Measured | Threshold |
|---|---|---|---|---|---|
| fail | `handoff_gap` | worker:wrist_l->player:hand_r / slip | 24-24 | gapM 0.2943 | maxGapM 0.08 |
| fail | `handoff_prop_jump` | slip | 23-25 | stepM 0.255 | handoffJumpM 0.05 |

Calibration only: foot_skate_ratio {'ratio': 0.0, 'contactFrames': 204}

Frames to capture for the visual check (PR #138):
- frame 24 (0.8 s): handoff_gap at worker:wrist_l->player:hand_r
- frame 24 (0.8 s): handoff_prop_jump at slip

Limits: Report only: it never blocks a merge, writes no baseline and changes no shared gate. No quality score. It answers narrow physical questions (does the planted foot stay put, does the hand reach the handle, does the tool stay in the hand) and says what it measured. All thresholds are provisional. Two come from a published foot-skate metric; the rest are inference until calibrated against Terry's calls on real exports. Positions only: it cannot see twist, finger poses, mesh-level clipping or skin stretching. Timing, weight, appeal, readability of intent and comfort at real distance need eyes in the headset. A clean report on a synthetic fixture proves the checker, not any real asset.
