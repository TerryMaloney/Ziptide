# Visual QA: synthetic.08_conflicting_asset_keys

**Verdict:** fail (report only, thresholds provisional). Evidence tier: synthetic.

- A plain whole-frame diff (mono) would say **unchanged** (0.00% of pixels changed).

| Severity | Code | Target | Eye | Measured | Needs |
|---|---|---|---|---|---|
| fail | `asset_key_role_conflict` | deco.valve_a,int.valve_b |  | {"assetKey": "prop.valve_wheel", "roles": ["decorative", "interactive"]} | mono_capture |

**Notes**

- `asset_key_role_conflict` on deco.valve_a,int.valve_b: One asset key is used for objects with different jobs (for example one decorative and one interactive). The player cannot tell them apart and trace/taste records cannot either. Give each job its own key.

**Limits**

- Report only: it never blocks a merge, writes no baseline and changes no shared gate.
- No aesthetic score. It answers narrow questions (is the target there, visible to both eyes, changed, separable from its surround) and says when it cannot answer.
- All thresholds are provisional starting values. None is calibrated against Terry's calls yet.
- Visibility needs an id buffer exported from Unity; without one, occlusion is not measured.
- Contrast uses the WCAG flat-screen formula on captured pixels. The Quest panel and lenses differ.
- Comfort, presence, readability at real distance and anything about motion need the headset.
