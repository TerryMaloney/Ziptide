# Visual QA: synthetic.05_missing_target

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **changed** (0.98% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `target_missing` | int.relay_lever |  | {"fullPixels": {"mono": 0}} | mono_capture |

**Notes**

- `target_missing` on int.relay_lever: Required target is not in the frame at all (not spawned, removed, or outside the view). Different from hidden: nothing would be drawn even with nothing in front.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
