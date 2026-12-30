# Motion QA: hexapod_slide

Verdict **fail** · evidence tier `synthetic` · 73 frames at 30 fps · fails 1, warnings 0

| Severity | Code | Joint or target | Frames | Measured | Threshold |
|---|---|---|---|---|---|
| fail | `foot_slide` | foot_mr | 23-36 | driftM 0.0779, maxSpeedMps 0.237, skateFrames 1, contactFrames 14 | slideDriftM 0.03, slideSpeedMps 0.2 |

Calibration only: foot_skate_ratio {'ratio': 0.0583, 'contactFrames': 240}

Frames to capture for the visual check (PR #138):
- frame 36 (1.2 s): foot_slide at foot_mr

Limits: Report only: it never blocks a merge, writes no baseline and changes no shared gate. No quality score. It answers narrow physical questions (does the planted foot stay put, does the hand reach the handle, does the tool stay in the hand) and says what it measured. All thresholds are provisional. Two come from a published foot-skate metric; the rest are inference until calibrated against Terry's calls on real exports. Positions only: it cannot see twist, finger poses, mesh-level clipping or skin stretching. Timing, weight, appeal, readability of intent and comfort at real distance need eyes in the headset. A clean report on a synthetic fixture proves the checker, not any real asset.
