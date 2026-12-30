# Visual QA: synthetic.11_false_positive_plain_wall

**Verdict:** pass (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **unchanged** (0.00% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| warn | `view_possibly_blocked` |  | mono | {"largestFlatColourFraction": 0.885} | mono_capture |

**Notes**

- `view_possibly_blocked`: One flat colour fills most of the frame. True positive under ramps and inside walls; false positive when the view legitimately faces a plain wall, sky or fog.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
