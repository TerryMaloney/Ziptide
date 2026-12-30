# Visual QA: synthetic.09_unmatched_views

**Verdict:** inconclusive (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (4.92% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `views_not_matched` |  |  | {"fovDeltaDeg": 10.0, "posDeltaM": 0.3} | mono_capture |

**Notes**

- `views_not_matched`: Before and after are not the same view, so change checks are not trustworthy. Fix the capture, then rerun. Change verdicts below are marked inconclusive.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
