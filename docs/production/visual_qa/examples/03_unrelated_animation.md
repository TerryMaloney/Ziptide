# Visual QA: synthetic.03_unrelated_animation

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (1.69% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `target_unchanged` | res.dockmaster | mono | {"targetChangedFraction": 0.0} | mono_capture |
| warn | `whole_frame_diff_misleading` |  | mono | {"shareOfChangeOutsideTargets": 1.0, "wholeFrameChangedFraction": 0.0169} | mono_capture |

**Notes**

- `target_unchanged` on res.dockmaster: The change this pass was meant to make did not show up on the target.
- `whole_frame_diff_misleading`: A whole-frame diff would report this pair as changed, but most of the change is outside every target and the targets themselves failed. Something unrelated (animation, a moved prop) is doing the changing.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
