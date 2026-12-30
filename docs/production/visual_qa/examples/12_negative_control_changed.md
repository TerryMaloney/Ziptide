# Visual QA: synthetic.12_negative_control_changed

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (41.73% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| warn | `low_contrast` | int.relay_lever | mono | {"contrastRatio": 2.5, "surroundLuminance": 0.306, "targetLuminance": 0.84} | headset |
| fail | `control_changed` | ctrl.wall_upper_left | mono | {"controlChangedFraction": 1.0} | mono_capture |
| warn | `change_outside_targets` |  | mono | {"shareOfChangeOutsideTargets": 0.953} | mono_capture |

**Notes**

- `low_contrast` on int.relay_lever: Mean luminance contrast against a ring around the target is below the flat-screen 3:1 figure. Colour, motion and depth can still separate it; lenses and the Quest panel change contrast. Treat as a prompt to look, not a verdict.
- `control_changed` on ctrl.wall_upper_left: A region that should never change between these captures changed (unfrozen animation, exposure, lighting or nondeterminism). Every other diff in this pair is suspect until it is explained.
- `change_outside_targets`: Most changed pixels are outside the declared targets. Either declare what moved (target, control or ignore region) or find out why it changed.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
