# Visual QA: synthetic.01_good_retexture_stereo

**Verdict:** pass (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (left) would say **changed** (2.47% of pixels changed).
- A plain whole-frame diff (right) would say **changed** (2.47% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| info | `change_in_ignored_region` |  | left | {"pixels": 32} | mono_capture |
| info | `change_in_ignored_region` |  | right | {"pixels": 32} | mono_capture |

**Notes**


**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
