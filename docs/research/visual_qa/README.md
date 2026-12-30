# Pilot 63 (Duet): can a new player read the world?

**Requested by:** Terry, relaying GPT's Pilot 63 brief (`docs/handoffs/for_cloud_claude/PILOT63_DUET.md`
on branch `docs/pilot63-visual-qa`). Duet's job: automated visual quality evaluation,
evidence-based acceptance criteria and reusable production verification, with Dispatch as the
benchmark location.
**Branch:** `claude/pilot63-visual-qa`, off `main`, independent of PRs #131 to #137. Draft PR; nothing merged.
**Labels:** [FACT] from a cited source (`SOURCES.md`); [MEASURED-SYNTHETIC] measured by this prototype on
original synthetic images; [REC] recommendation; [DEVICE-HYPOTHESIS] about the Quest, not measured.

---

## 1. The answer in one page

A whole-frame image diff can't tell Terry whether a production pass worked. It reports "changed"
when an unrelated fan spins, "changed" when a slab hides the thing that was meant to improve, and
"looks fine" when a pillar hides a lever from one eye only. So the check built here asks narrower
questions about named **targets** in a fixed set of **view bookmarks**:

1. Are the before and after views actually the same view (pose, FoV, posture, freeze state, image
   registration)? If not, the answer is **inconclusive**, never pass or fail.
2. Did the intended target change, and nothing that should stay still (negative controls)?
3. Is each required target present, visible (≥ a fraction of its unoccluded pixels) and visible to
   **both** eyes?
4. Is the camera somewhere a player can stand?
5. Do two different jobs share one asset key?
6. Can a resident, hazard or interactive be told from its surround (a contrast prompt, not a verdict)?

It is a small offline CLI (`tools/visual_qa_check.py`), standard-library Python, report only, with 12
original synthetic fixtures that cover every failure the brief named, plus a noise/shift sweep. It
gives no aesthetic score. [MEASURED-SYNTHETIC] All 12 fixtures behave as expected; the sweep found
one real weakness (a 1-pixel image offset produced a false pass), which led to the registration check.

The field test (`FIELD_TEST_FIRST_TEN_MINUTES.md`) covers what no capture can: unaided navigation,
noticing a working resident, hazard perception, relay consequence and return-home memory.

## 2. What is still a proposal

Checked on GitHub on 2026-12-29 (Pacific): every one of these is a **draft, unmerged PR with no
reviews or comments on GitHub**. GPT's close-out says it reviewed #133 to #137; that review is not on
GitHub, so cloud sessions can't see it. Everything in these PRs is a proposal until Terry merges it.

| PR | Branch | What it proposes | Still open |
|---|---|---|---|
| #131 | `claude/living-world-research` | Living-world research for Toxic City | 6 decisions (music labelling, perf budget, shift phases, work orders, revisits, Unity 6000.3) |
| #132 | `claude/aaa-production-research` (on #131) | AAA-feel research; **X1 FLIP visual regression** and X2 art consistency as new evidence kinds | 15 decisions (T1 to T15), incl. 72 vs 90 Hz, who produces editor evidence |
| #133 | `claude/exceptional-vr-research` (on #132) | Exceptional VR research; first-hour measures and telemetry | 10 decisions (D1 to D10), incl. the GPT vs PC Claude lane split |
| #134 | `claude/forge-growth-research` | Forge map and roadmap; the `docs/handoffs/` folder and its README | 6 decisions |
| #135 | `claude/forge-taste-ledger` (on #134) | Taste ledger (`subjects`, keep/reject/pick records) | review |
| #136 | `claude/forge-trace` (on #134) | Forge trace graph (node ids, hashes, report only) | review |
| #137 | `claude/ambient-life-research` (on #134) | Ambient life research | review (Terry's Dec 29 answers are in its handoff files) |

Related and also unmerged: #128 / #129 (Pilot 26/27 acceptance matrix and quality export schema),
#123 to #127 (Forge evidence). This PR uses none of their code, so it can be reviewed on its own.
It borrows field names from #132 X1 (`camera`, `freeze`) and #136 (`subjects`, `sha256` inputs) so
the pieces fit if they merge.

## 3. Design of the reusable check

**Unit of evidence:** one *view bookmark* (a named camera pose and posture in one location),
captured *before* and *after* a pass, mono or stereo, with an **id buffer** per eye: the same view
with each target drawn in a flat colour. The id buffer is what turns "is it visible?" into a count,
and `fullPixels` (the target rendered alone) is what turns it into a fraction. See
`docs/production/visual_qa/VISUAL_QA_CHECK.md` for the full contract and finding list.

**How it relates to #132 X1:** X1 proposes FLIP on the whole frame to catch drift. Keep it for
"did the look drift?". This check is the other half: "did *this* thing change, and can the player
still see it?". The report already records what a naive whole-frame diff would have said, so the two
can be compared on real captures.

**Why report only:** no threshold here is calibrated, and the rules in this repo say no metric
replaces Terry's headset verdict (Pilot 26 `PROVENANCE.md`, cited in #132 doc 09). A blocking mode is
Terry's call, later.

## 4. Facts, recommendations and device hypotheses

**[FACT]**
- Unity's Graphics Test Framework compares whole images with per-pixel deltaE/gamma thresholds and an
  allowed fraction of incorrect pixels, at a fixed image size [VQ1].
- FLIP produces a per-pixel map of the difference a viewer perceives when flipping between two
  images and depends on viewing distance and pixel size [VQ2]. SSIM is the classic whole-image
  structural measure [VQ3]. Neither knows which object matters.
- WCAG 2.1 asks for 3:1 contrast for graphical objects needed to understand content, using sRGB
  relative luminance [VQ4]. It is a flat-screen web rule.
- In stereo content, objects in a region only one eye sees cause window violations, described in a
  review as a major cause of discomfort; differences in resolution or luminance between the eyes were
  not found crucial [VQ5].
- Meta's developer hub captures device screenshots as single eye (default) or both eyes [VQ6].
- Leading questions bias answers [VQ7]. Meta's store defines sitting, standing and roomscale play with
  space guidance [VQ8].

**[MEASURED-SYNTHETIC]** (flat synthetic images, this prototype only)
- 12 of 12 fixtures give the expected verdict and codes; fixtures regenerate byte for byte.
- Colour noise up to ±20/255 changed no verdict. At ±25 the unchanged-target detection was lost, and
  only the negative controls kept the verdict from becoming a false pass.
- Before the registration check, a 1-pixel offset with matching pose metadata turned an unchanged
  target into a **false pass**; flat-wall controls did not notice. With the check, 1 and 2 px offsets
  are marked inconclusive.
- A mono capture of the left eye passes the one-eye fixture; only the stereo pair catches it.
- While building the fixtures, an orange figure (RGB 200, 90, 40) on a tan wall (150, 120, 90) measured
  **1.04:1** luminance contrast: very different hue, almost the same value. The check flagged it before
  any fixture was meant to test contrast.
- A 480×320 stereo pair took 2.0 s to check in the cloud container.

**[REC]**
- Freeze every capture (seed, time of day, particles paused, NPC pose snapshot, TAA and auto-exposure
  off), as #132 X1 already says.
- Every view gets at least two negative-control regions, one over an edge or texture, not only a flat wall.
- Capture Dispatch views in **stereo** from the editor for before/after work, and take one device
  "Both Eyes" screenshot per view to check one-eye problems on the real projection.
- Calibrate thresholds from ~20 real pairs with Terry's same / changed / worse call before trusting any
  of them; until then report only.
- Keep captures on the PC; commit only reports and hashes (the repo is public). See decision 2.

**[DEVICE-HYPOTHESIS]** (not measured; each needs the headset)
- Editor stereo (two offset cameras) will differ from Quest's per-eye projections enough that some
  one-eye findings near frame edges won't reproduce on device.
- The 3:1 luminance prompt will over-flag on Quest: motion, depth and parallax separate figures from
  the background in ways a still image doesn't show. It may also under-flag fine detail that turns to
  shimmer at about 20 pixels per degree on Quest 3S (figure from #132 doc 02, not re-checked here).
- Device before/after pairs will almost always be inconclusive because a head can't be re-posed to
  5 mm and 0.2°; device captures are for single-view questions.

## 5. Dispatch as the benchmark

Dispatch's assets are on Terry's PC (GPT's Pilot 62 integration); none of it is on GitHub, so nothing
below has been run on it. The criteria say what evidence would show the bar is met.

**View bookmarks to capture** [REC] (each standing and seated, stereo, frozen):

| Id | View | Main targets |
|---|---|---|
| `dispatch.arrival` | First step inside the entrance | the Dockmaster, one working resident's hands and work object, the way to the work area |
| `dispatch.approach` | Halfway to the main station | the Dockmaster's face and hands, the message carrier |
| `dispatch.station` | At the station, hand height | the work object, the relay control, worker reaction spot |
| `dispatch.carrier_route` | Where a message carrier crosses | the carrier, any hazard on its path |
| `dispatch.return` | Entrance again, after the relay (return visit) | the consequence of the relay, the way home |

**Acceptance criteria** (all provisional; verdicts are report-only):

| Id | Criterion | Evidence | Settles |
|---|---|---|---|
| DSP-V1 | From `arrival`, the Dockmaster and at least one working resident's **work point** (hands + object) are each ≥ 50% visible in **both** eyes, standing and seated | stereo id-buffer capture; `target_occluded`, `target_one_eye_only` absent | capture |
| DSP-V2 | No required target is missing or hidden in any bookmark after a pass that didn't mean to remove it | `target_missing`, `target_occluded` absent | capture |
| DSP-V3 | A pass meant to change a target shows on that target; controls stay still | `target_unchanged`, `control_changed` absent | capture |
| DSP-V4 | Residents, hazards and the relay control reach 3:1 luminance contrast against their surround, or Terry looks at each flagged one in the headset | `low_contrast` reviewed | headset |
| DSP-V5 | No bookmark camera sits inside geometry; no asset key is shared by two jobs | `camera_inside_geometry`, `asset_key_role_conflict` absent | capture |
| DSP-F1 | In the field test, testers stop to watch a working resident unprompted; the longest watch is recorded | field test O2 | people |
| DSP-F2 | Testers reach the work area, react to the hazard before contact, look at the relay consequence and find the way home without a nudge | field test O1, O3, O4, O5 | people |
| DSP-T | Terry's own headset verdict: "I'd put the controllers down and watch" | Terry | Terry |

## 6. Three composition failures for Claude (character performance at Dispatch)

These are the most actionable because each is cheap to avoid while staging residents and each is
something the check can measure once captures exist. They come from the fixtures and the sources, not
from Dispatch itself.

1. **The work point is hidden from the arrival view.** Hands and the object being worked on sit behind
   the counter or the station edge, so the player sees a torso, not work. In the base fixture the
   worker is only 55% visible behind the desk, just over the 50% line. Stage the work at or above
   counter height, or turn the station three-quarters to the entrance, and mark hands + object as one
   target.
2. **The resident has the same value as the wall behind them.** Hue doesn't separate figures; value
   does. The fixture palette's orange-on-tan measured 1.04:1. Use a darker or lighter figure than the
   wall, a practical light or a rim, not a different colour of the same brightness.
3. **A near edge cuts the face or hands for one eye.** Pillars, door frames and hanging cables within
   about a metre of where the player stands can hide a resident from one eye only, which a mono
   screenshot never shows and stereo review literature links to discomfort [VQ5]. Keep near occluders
   out of the line between the arrival and approach standpoints and each work point; check the stereo
   pair.

## 7. Decisions for Terry

| # | Decision | Recommendation |
|---|---|---|
| 1 | **Who exports the captures from Unity** (manifests, id buffers, `fullPixels`): PC Claude Code (CLAUDE.md says it owns the editor) or GPT (Pilot 62/63 say GPT owns Unity). Same lane question as #133 D10 | Pick one and write it in CLAUDE.md; both handoffs carry the same recipe |
| 2 | **Where Dispatch captures live.** The repo is public | Keep PNGs on the PC; commit only JSON reports with hashes |
| 3 | **Calibration:** look at ~20 real before/after pairs and say same / changed / worse | Yes, once captures exist; until then thresholds stay provisional |
| 4 | **Field-test setup:** seated or standing first, and whether any note about a young tester goes beyond the PC | Seated first for young testers; notes stay on the PC, only round summaries without names in the repo |

## 8. Files

| Path | What |
|---|---|
| `tools/visual_qa_check.py` | CLI: `check`, `selftest`, `verify-fixtures`, `examples`, `robustness`, `fixtures` |
| `tools/visual_qa/` | PNG reader/writer, capture loader, checks, report, fixture generator, sweep |
| `tools/visual_qa/tests/test_visual_qa.py` | 11 tests, run on their own (not in the shared suite) |
| `docs/production/visual_qa/VISUAL_QA_CHECK.md` | How to run it, the contract, findings, thresholds, measured results, limits |
| `docs/production/visual_qa/visual_qa_contract.json` | The JSON evidence contract |
| `docs/production/visual_qa/dispatch_acceptance.example.json` | Starting thresholds for Dispatch, provisional |
| `docs/production/visual_qa/fixtures/` | 12 synthetic before/after cases with expected results |
| `docs/production/visual_qa/examples/` | The report for each fixture (Markdown and JSON): the failure examples |
| `docs/research/visual_qa/FIELD_TEST_FIRST_TEN_MINUTES.md` | The field test |
| `docs/research/visual_qa/SOURCES.md` | Sources |
| `docs/handoffs/for_gpt/2026-12-29_pilot63_visual_qa.md` | One-page GPT handoff |
| `docs/handoffs/for_pc_claude/2026-12-29_pilot63_visual_qa.md` | PC Claude handoff: capture recipe and the composition failures |
