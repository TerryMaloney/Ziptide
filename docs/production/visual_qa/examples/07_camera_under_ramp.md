# Visual QA: synthetic.07_camera_under_ramp

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (68.49% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `camera_inside_geometry` |  |  | {"blocker": "ramp_01", "cameraPos": [0.0, 1.6, -4.0], "max": [2.0, 2.2, -3.0], "min": [-2.0, 0.0, -5.0]} | mono_capture |
| warn | `view_possibly_blocked` |  | mono | {"largestFlatColourFraction": 0.781} | mono_capture |
| fail | `target_occluded` | res.dockmaster |  | {"visibleFraction": {"mono": 0.0}} | mono_capture |
| fail | `target_occluded` | int.relay_lever |  | {"visibleFraction": {"mono": 0.0}} | mono_capture |
| fail | `control_changed` | ctrl.wall_upper_left | mono | {"controlChangedFraction": 1.0} | mono_capture |

**Notes**

- `camera_inside_geometry`: The capture camera is inside a solid volume (for example under a ramp). The view is not one a player can stand in.
- `view_possibly_blocked`: One flat colour fills most of the frame. True positive under ramps and inside walls; false positive when the view legitimately faces a plain wall, sky or fog.
- `target_occluded` on res.dockmaster: Target is in the frame but mostly covered (for example a surface under a slab).
- `target_occluded` on int.relay_lever: Target is in the frame but mostly covered (for example a surface under a slab).
- `control_changed` on ctrl.wall_upper_left: A region that should never change between these captures changed (unfrozen animation, exposure, lighting or nondeterminism). Every other diff in this pair is suspect until it is explained.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
