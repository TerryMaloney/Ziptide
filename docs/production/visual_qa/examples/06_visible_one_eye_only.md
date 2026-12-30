# Visual QA: synthetic.06_visible_one_eye_only

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (left) would say **changed** (7.03% of pixels changed).
- A plain whole-frame diff (right) would say **changed** (7.03% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `target_one_eye_only` | int.relay_lever |  | {"visibleFraction": {"left": 1.0, "right": 0.0}} | stereo_capture |

**Notes**

- `target_one_eye_only` on int.relay_lever: Visible to one eye and hidden from the other (a near edge, pillar or frame cuts it). A mono capture cannot see this. Whether it is uncomfortable or just missed needs the headset.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
