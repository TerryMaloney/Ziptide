# Sources (Pilot 63 visual QA)

IDs start with VQ so they don't collide with the source lists in PRs #131 to #137. Labels:
**[FACT-DOC]** vendor or standards documentation, **[STUDY]** peer-reviewed or research paper,
**[GUIDE]** practitioner guidance. Read for this pack on 2026-12-29 (Pacific); where only a summary
of the page was read, the entry says so.

| ID | Source | Label | Used for |
|---|---|---|---|
| VQ1 | Unity, *Graphics Test Framework*, `ImageComparisonSettings` (package docs 8.5): per-pixel deltaE (`PerPixelCorrectnessThreshold`), per-pixel gamma and alpha thresholds, `IncorrectPixelsThreshold` (fraction of pixels allowed to fail), average and RMSE thresholds, fixed target size. https://docs.unity3d.com/Packages/com.unity.testframework.graphics@8.5/api/UnityEngine.TestTools.Graphics.ImageComparisonSettings.html | [FACT-DOC] | Shows the standard Unity approach is whole-image thresholds; `pixelDelta` follows the same per-pixel idea |
| VQ2 | Andersson, Nilsson et al., *FLIP: A Difference Evaluator for Alternating Images*, HPG 2020; NVIDIA Technical Blog summary (14 Jul 2020). Per-pixel error map of what a viewer perceives when flipping between two images; depends on viewing distance and pixel size. https://developer.nvidia.com/blog/flip-a-difference-evaluator-for-alternating-images and https://research.nvidia.com/publication/flip | [STUDY] (blog summary read) | Whole-frame perceptual difference; complements, does not replace, target-aware checks |
| VQ3 | Wang, Bovik, Sheikh, Simoncelli, *Image quality assessment: from error visibility to structural similarity*, IEEE TIP 13(4), 2004. https://ece.uwaterloo.ca/~z70wang/publications/ssim.html | [STUDY] (title and venue confirmed; not re-read) | SSIM as the classic whole-image baseline |
| VQ4 | W3C, *Understanding SC 1.4.11 Non-text Contrast* (WCAG 2.1): 3:1 minimum for graphical objects and UI components; contrast ratio (L1 + 0.05) / (L2 + 0.05) with sRGB relative luminance 0.2126 R + 0.7152 G + 0.0722 B on linearised channels; 2.999:1 does not pass. https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast | [FACT-DOC] | `low_contrast` formula and the 3:1 starting value (a flat-screen rule) |
| VQ5 | Terzić & Hansard, *Causes of discomfort in stereoscopic content: a review* (2016; arXiv 1703.04574). Objects in regions only one eye sees produce window violations, "a major cause of discomfort" (citing Zhou et al. 2014); differences in resolution or luminance between the eyes were not found crucial. https://arxiv.org/abs/1703.04574 | [STUDY] (review of stereo film and display work, not VR games) | Why `target_one_eye_only` is worth catching; why it still needs the headset |
| VQ6 | Meta, *Capture media with Meta Quest Developer Hub* (Unity docs): screenshots are "Single Eye" (default, monoscopic) or "Both Eyes" (stereoscopic); Cast "Original (1:1)" is the uncropped compositor image, roughly square per eye. https://developers.meta.com/horizon/documentation/unity/ts-mqdh-media/ | [FACT-DOC] | Device stereo captures exist; editor stereo is an approximation |
| VQ7 | Amy Schade, Nielsen Norman Group article on leading questions, 17 Dec 2017: "Leading questions result in biased or false answers"; don't restate what you saw, suggest answers, name things the participant hasn't named, or assume feelings. https://www.nngroup.com/articles/leading-questions/ | [GUIDE] | Field test: observe first, then neutral questions |
| VQ8 | Meta Help, *What are the supported player modes for Meta Horizon Store content?*: Sitting (swivel chair, about a metre clear each side), Standing (about a metre clear around you), Roomscale (at least 2 × 2 m). https://www.meta.com/help/quest/218639352947997/ | [FACT-DOC] | Field test seated and standing variants |

Repo sources (draft PRs, unmerged, read on their branches, not re-verified here): PR #132
`docs/research/aaa_production/09_AI_PRODUCTION.md` §1.1, §1.2 and X1 (FLIP regression proposal,
Unreal ground-truth practice, "10 to 15 golden tests"); PR #133
`docs/research/exceptional_vr/04_SCRAPPER_HOME_AND_FIRST_HOUR.md` (think-aloud vs silent observation,
first-hour measures FHM-1 to FHM-14, adult-only questionnaires); PR #136
`docs/production/game_forge/trace/FORGE_TRACE.md` (node ids, hashes, report-only rule); PR #135
`docs/production/game_forge/taste/TASTE_LEDGER.md` (`subjects`).
