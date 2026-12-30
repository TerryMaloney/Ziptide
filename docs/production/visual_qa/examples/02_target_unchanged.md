# Visual QA: synthetic.02_target_unchanged

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **unchanged** (0.00% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `target_unchanged` | res.dockmaster | mono | {"targetChangedFraction": 0.0} | mono_capture |

**Notes**

- `target_unchanged` on res.dockmaster: The change this pass was meant to make did not show up on the target.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
