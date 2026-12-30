# Visual QA: synthetic.04_hidden_under_slab

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (3.91% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `target_occluded` | way.floor_arrow |  | {"visibleFraction": {"mono": 0.0}} | mono_capture |

**Notes**

- `target_occluded` on way.floor_arrow: Target is in the frame but mostly covered (for example a surface under a slab).

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
