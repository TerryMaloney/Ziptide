# Visual QA check (Pilot 63): did the right thing change, and can the player see it?

**Status:** prototype in a draft PR. Report only: it never blocks a merge, writes no baseline, and
changes no shared gate or CI workflow. Standard-library Python, so it runs in the cloud and on
Terry's Windows checkout. Nothing has been run on a ZIPTIDE capture or on a headset yet; every
result below is from **original synthetic fixtures**.

Research, the Dispatch benchmark and the field test are in `docs/research/visual_qa/`.

## Why not a whole-frame diff

A whole-frame diff (or one FLIP/SSIM number for the frame) answers "did any pixels change?". For a
production pass the real questions are narrower, and a whole-frame number gets each one wrong in a
predictable way:

| Question | How a whole-frame diff gets it wrong | What this check does | Fixture |
|---|---|---|---|
| Did the target change? | An unrelated fan or cloud moves, so the frame "changed" | Measures change inside the target's own pixels | 02, 03 |
| Is the target still visible? | A slab hides it: the frame changed, so it "worked" | Visible pixels ÷ pixels the target would cover alone | 04 |
| Is the target there at all? | Removal is just another change | Required target with zero pixels even unoccluded | 05 |
| Can both eyes see it? | A mono capture looks fine | Visible fraction per eye; one passes, one doesn't | 06 |
| Is the camera somewhere a player can be? | Under a ramp, everything changed, so "big change" | Camera inside a blocker volume; flat-colour heuristic | 07 |
| Are these two things distinguishable? | Not a pixel question | Same asset key used for different jobs | 08 |
| Is the comparison fair at all? | Moved camera = huge diff | Pose, FoV, posture, IPD, freeze state, image registration | 09, robustness |
| Can it be told from its surround? | Not asked | Luminance contrast against a ring around it | 10, 12 |
| Is the diff trustworthy? | Exposure drift is "change" | Negative-control regions that must not change | 12 |

## Run it

```
python3 tools/visual_qa_check.py check BEFORE.json AFTER.json --json report.json --md report.md
python3 tools/visual_qa_check.py check BEFORE.json AFTER.json --acceptance docs/production/visual_qa/dispatch_acceptance.example.json
python3 tools/visual_qa_check.py selftest          # 12 fixture cases, expected verdict and codes
python3 tools/visual_qa_check.py verify-fixtures   # regenerate fixtures and compare byte for byte
python3 tools/visual_qa_check.py examples          # rewrite docs/production/visual_qa/examples/
python3 tools/visual_qa_check.py robustness        # noise and shift sweep (table below)
python3 -m unittest discover -s tools/visual_qa/tests -v
```

Exit code is 0 whatever the findings, unless `--exit-code` (1 when the verdict is not pass). Exit 2
means the inputs could not be read. These tests live in `tools/visual_qa/tests/`, outside the shared
`tools/tests` suite, so CI does not pick them up.

## Inputs (the evidence contract)

Full field list: `visual_qa_contract.json`. In short, one manifest per view per side
(`ziptide.visual_capture/1`) next to its PNGs:

- **eyes**: `mono`, or `left` + `right`. Each eye has a colour PNG and, ideally, an **id buffer**: the
  same view with every target drawn in its own flat `idColor` and everything else black (no AA, no
  post, no tonemapping, so colours stay exact).
- **targets**: `id`, `subject` (a PR #136 trace node id or PR #135 taste-ledger subject), `assetKey`,
  `role`, `required`, `expect` (`change` / `same` / `any`), `idColor`, and `fullPixels` per eye (the
  pixel count of that target rendered alone, which is what makes "hidden" measurable).
- **camera** and **freeze** use the same keys as PR #132's X1 proposal (`pos`, `yawDeg`, `pitchDeg`,
  `rollDeg`, `fovDeg`; `seed`, `timeOfDay`, `particles`, `npcs`, `taa`) plus `posture` and `resolution`.
- **controls** (must not change), **ignore** (declared ambient animation), **geometry.blockers**
  (collider boxes near the camera).

Local files only: image paths must be relative and inside the manifest's folder. URLs, absolute
paths and `..` are refused. Nothing is uploaded.

## Findings

| Code | Severity | Needs | Meaning |
|---|---|---|---|
| `views_not_matched` | fail → verdict inconclusive | mono | Pose, FoV, posture, IPD, resolution, eyes or freeze differ |
| `images_misregistered` | fail → verdict inconclusive | mono | Images line up better shifted, though the manifests claim the same pose |
| `scene_state_not_frozen` | warn | mono | No freeze block |
| `target_unchanged` / `target_changed_unexpectedly` | fail | mono | The intended change is missing / a "same" target changed |
| `control_changed` | fail | mono | A negative-control region changed: the diff is not trustworthy |
| `whole_frame_diff_misleading` | warn | mono | Frame "changed", but the change is outside every target and the targets failed |
| `change_outside_targets` | warn | mono | Most change is undeclared |
| `change_in_ignored_region` | info | mono | Declared ambient animation, left out |
| `target_missing` | fail | mono | Required target draws zero pixels even unoccluded |
| `target_occluded` | fail | mono or stereo | Below `minVisibleFraction` of its unoccluded pixels |
| `target_one_eye_only` | fail | **stereo** | Passes in one eye, below `oneEyeVisibleFraction` in the other |
| `low_contrast` | warn | **headset** to settle | Luminance contrast vs surround below 3:1 |
| `camera_inside_geometry` | fail | mono | Camera inside a blocker box |
| `view_possibly_blocked` | warn (low confidence alone) | mono | One flat colour fills most of the frame |
| `asset_key_role_conflict`, `duplicate_target_id`, `id_color_collision` | fail | none | Identity problems in the manifest |
| `visibility_unmeasured` | info | mono | No id buffer, so occlusion was not measured |

## Thresholds

Every threshold is a **starting value, not calibrated**. The plan for calibration is the one PR #132
X1 already proposes: record the numbers and Terry's same / changed / worse call on the first ~20
real pairs, then set each threshold at the value that never passes a pair Terry called worse.

| Key | Default | Where the number comes from |
|---|---|---|
| `pixelDelta` | 0.08 (about 20/255 on the largest channel) | Recommendation. Same idea as Unity GTF's per-pixel gamma threshold [VQ1]; value chosen to sit above the synthetic noise level that left verdicts unchanged (≤ 20/255, measured below) |
| `targetChangedFraction` | 0.10 | Recommendation, uncalibrated |
| `controlChangedFraction` | 0.01 | Recommendation, uncalibrated |
| `minVisibleFraction` | 0.50 | Recommendation, uncalibrated; Terry's call per role |
| `oneEyeVisibleFraction` | 0.10 | Recommendation, uncalibrated |
| `minContrastRatio` | 3.0 | WCAG 2.1 SC 1.4.11 non-text contrast, a flat-screen web rule [VQ4]. Used as a prompt to look, never as a verdict in VR |
| `maxPosDeltaM`, `maxRotDeltaDeg`, `maxFovDeltaDeg` | 5 mm, 0.2°, 0.01° | Recommendation for scripted editor bookmarks, which should reproduce exactly. Device captures cannot re-pose the head, so device pairs will usually be inconclusive (see research §4) |
| `blockedFrameFraction` | 0.60 | Recommendation; known false positive on plain walls (fixture 11) |
| `registrationSearchPx`, `registrationGain` | 3 px, 0.5 | Recommendation; chosen from the shift sweep below |

## Measured on synthetic fixtures (this prototype only)

**Selftest:** 12 of 12 cases give the expected verdict and exactly the expected fail/warn codes.
`verify-fixtures` regenerates them byte for byte.

**Noise and shift sweep** (`robustness`; seeded per-channel noise ±N/255 added to the *after*
images, or the after images shifted N pixels while the manifests still claim the same pose):

| Perturbation | 01 good pass (stereo) | 02 unchanged target | 04 hidden | 06 one eye |
|---|---|---|---|---|
| noise ±5 to ±20 | pass | fail: `target_unchanged` | fail: `target_occluded` | fail: `target_one_eye_only` |
| noise ±25, ±30 | fail: `control_changed`, `change_outside_targets` | fail: `control_changed`, `change_outside_targets` (true detection **lost**: `target_unchanged` no longer fires) | still detected, plus `control_changed` | still detected, plus `control_changed` |
| shift 1 or 2 px | inconclusive: `images_misregistered` | inconclusive | inconclusive (occlusion still reported) | inconclusive (one-eye still reported) |

What this shows, on these images:

1. **Noise up to ±20/255 changed no verdict.** Above that, the negative controls fire, which is their
   job: the diff becomes untrustworthy and the report says so instead of passing.
2. **At ±25 the unchanged-target detection is lost** (noise makes the target look changed). The
   verdict stays fail only because the controls caught the noise. Controls are what keep that case
   from turning into a false pass, so every real view needs them.
3. **Before the registration check was added, a 1-pixel shift turned case 02 into a false pass.**
   The pose fields matched, the flat wall controls did not notice the shift, and the small target's
   edges made it look "changed". The registration check (compare background pixels at shifts up to
   ±3 px) now marks those pairs inconclusive. Lesson for real captures: place at least one control
   over an edge or texture, not a flat wall.
4. Occlusion and one-eye findings come from the id buffer, so they survive colour noise and shifts.

**Runtime:** a 480×320 stereo pair (fixture 01 scaled ×5) took 2.0 s in the cloud container.
The tool is pure Python, so keep exported captures small (≤ 512 px per eye is the recommendation)
until it moves to NumPy.

## What needs stereo, and what needs the headset

| Question | Mono capture | Stereo capture | Headset |
|---|---|---|---|
| Target changed / unchanged / missing | settles it | | |
| Target hidden behind geometry | settles it for that eye | settles it | |
| Visible to one eye only | **cannot see it** (a test proves the left eye alone passes fixture 06) | settles that it happens | whether it is uncomfortable or just missed |
| Camera inside geometry | settles it (with blocker boxes) | | |
| Contrast below 3:1 | flags it | | settles it (lenses, panel, adaptation, motion and depth all separate figures) |
| Readable at real distance, shimmer, comfort, presence, "does it feel inhabited" | no | no | only here |

Editor stereo pairs are an approximation: Quest renders each eye with its own projection, and an
editor rig of two offset cameras is not that. A device "Both Eyes" screenshot from Meta's developer
hub is the real thing [VQ6]; it cannot be re-posed exactly, so use it to check one-eye problems on a
single capture, not for before/after diffs.

## Known false positives and limits

- `view_possibly_blocked` fires on legitimate plain walls, sky and fog (fixture 11). Alone it is a
  warning with low confidence; with `camera_inside_geometry` it is medium confidence.
- `low_contrast` uses mean luminance, so a target that is mostly the same value as its surround but
  has a bright edge or rim light can be flagged though it reads fine.
- Id buffers must be exact: anti-aliasing, MSAA resolve, tonemapping or sRGB conversion on the id
  pass will make targets look partly hidden.
- `fullPixels` counts the target rendered alone, so a target that is *supposed* to be partly behind
  a counter needs its own `minVisibleFraction` (per-target thresholds are not built yet).
- Ignore and control regions are rectangles in image space; they move if the camera moves.
- No aesthetic score anywhere, on purpose. It cannot tell whether Dispatch looks good.
