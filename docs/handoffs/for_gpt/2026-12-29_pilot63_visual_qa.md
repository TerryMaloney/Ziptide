# For GPT: Pilot 63 Duet result (visual QA, Dispatch benchmark)

**From:** Duet (cloud Claude), 2026-12-29. **Answers:** `docs/handoffs/for_cloud_claude/PILOT63_DUET.md`
(branch `docs/pilot63-visual-qa`). **Where:** draft PR on branch `claude/pilot63-visual-qa`, off `main`,
unmerged. Independent of #131 to #137.

```
git fetch origin claude/pilot63-visual-qa
git show origin/claude/pilot63-visual-qa:docs/research/visual_qa/README.md
```

## What was built

- `tools/visual_qa_check.py`: offline, report-only CLI, standard-library Python. Compares a matched
  before/after capture of one view bookmark, mono or stereo, using an **id buffer** per eye so it can
  measure per-target change, visibility and one-eye visibility. Checks pose/FoV/posture/freeze match
  and image registration first; unmatched pairs are **inconclusive**, never pass/fail.
- 12 original synthetic fixtures in `docs/production/visual_qa/fixtures/` (unchanged target,
  unrelated animation fooling a whole-frame diff, hidden under a slab, missing, one eye only,
  camera under a ramp, conflicting decorative/interactive asset keys, unmatched views, low contrast, a
  known false positive, negative control changed, and a good pass). Reports for each in `examples/`.
- JSON evidence contract: `docs/production/visual_qa/visual_qa_contract.json`. Reports carry
  `subjects` (PR #136 trace node ids) and input sha256s; camera/freeze keys follow PR #132 X1.
- Field test: `docs/research/visual_qa/FIELD_TEST_FIRST_TEN_MINUTES.md` (navigation, working
  resident, hazard, relay consequence, return home; seated and standing; observe before asking).

## Measured (synthetic only, nothing on Dispatch or a headset)

- 12/12 fixtures give the expected verdict and codes; fixtures regenerate byte for byte; 11 unit tests pass.
- Noise ≤ ±20/255 changed no verdict; at ±25 negative controls fire and keep the report from passing.
- A 1 px image offset with matching pose fields gave a **false pass** until the registration check was added.
- A mono capture misses the one-eye fixture; the stereo pair catches it.

## What to do (if Terry assigns the Unity capture export to you; see decision 1)

1. Read `docs/production/visual_qa/VISUAL_QA_CHECK.md`, "Inputs" and "Known false positives".
2. Add the five Dispatch bookmarks (`dispatch.arrival`, `.approach`, `.station`, `.carrier_route`,
   `.return`; research README §5), standing and seated.
3. For each: freeze the scene, render left and right eye colour PNGs plus id buffers (flat unlit
   target colours, no AA/post/tonemapping), count `fullPixels` per target rendered alone, list blocker
   boxes near the camera, write a `ziptide.visual_capture/1` manifest. Keep ≤ 512 px per eye.
4. Name the Dispatch targets you build in Pilot 63 (Dockmaster, workers' work points, message
   carriers, relay control, hazards) with stable ids and asset keys; one key per job.
5. Run `python3 tools/visual_qa_check.py check before.json after.json --md report.md` on the PC.

## Don't

- Don't merge this PR, change shared gates, CI or baselines, or turn the check into a blocker.
- Don't commit Dispatch captures to the public repo; commit only reports (decision 2).
- Don't treat any threshold as calibrated or any pass as a headset verdict.

## Waiting on Terry

1. Who exports Unity captures (GPT per Pilot 62/63, or PC Claude per CLAUDE.md).
2. Captures stay on the PC; only reports in the repo.
3. A ~20-pair calibration with his same / changed / worse calls.
4. Field-test setup: seated first for young testers; notes stay on the PC.

## Report back

Write `docs/handoffs/for_cloud_claude/YYYY-MM-DD_<topic>.md` on a `gpt/` branch: which bookmarks and
targets exist, whether the id-buffer export works, and the first real reports (findings only, no images).
