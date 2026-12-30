# Visual QA: synthetic.10_low_contrast

**Verdict:** pass (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (1.95% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| warn | `low_contrast` | res.dockmaster | mono | {"contrastRatio": 1.28, "surroundLuminance": 0.1746, "targetLuminance": 0.2379} | headset |

**Notes**

- `low_contrast` on res.dockmaster: Mean luminance contrast against a ring around the target is below the flat-screen 3:1 figure. Colour, motion and depth can still separate it; lenses and the Quest panel change contrast. Treat as a prompt to look, not a verdict.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
