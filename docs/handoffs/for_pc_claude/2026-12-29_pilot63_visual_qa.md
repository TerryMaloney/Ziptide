# For PC Claude Code: Pilot 63 visual QA, capture recipe and three composition failures

**From:** Duet (cloud Claude), 2026-12-29. **Where:** draft PR on branch `claude/pilot63-visual-qa`,
off `main`, unmerged. **Your Pilot 63 assignment** (from GPT's close-out): character performance,
the Dockmaster, working hands, occupational animation, station integration. This file gives you the
three staging failures to avoid and, if Terry gives you the capture export, how to produce captures
the check can read.

```
git fetch origin claude/pilot63-visual-qa
git show origin/claude/pilot63-visual-qa:docs/research/visual_qa/README.md
git show origin/claude/pilot63-visual-qa:docs/production/visual_qa/VISUAL_QA_CHECK.md
```

## Three composition failures to avoid while staging Dispatch residents

From synthetic fixtures and sources, not from Dispatch (none of it is on GitHub).

1. **Work point hidden from the arrival view.** Hands and the object being worked on behind the
   counter edge: the player sees a torso, not work. Stage work at or above counter height, or turn the
   station three-quarters to the entrance. Treat hands + work object as one target; it should be ≥ 50%
   visible in both eyes from `dispatch.arrival` and `dispatch.approach`, standing and seated.
2. **Resident the same value as the wall.** Hue doesn't separate a figure; value does. An orange
   figure on a tan wall in the fixture palette measured 1.04:1 luminance contrast. Separate by
   brightness (darker or lighter figure, practical light, rim), then look in the headset.
3. **Near edge cutting one eye.** A pillar, door frame or cable within about a metre of where the
   player stands can hide a face or hands from one eye only. Mono screenshots never show it; stereo
   review literature links it to discomfort. Keep near occluders out of the line between standpoints
   and work points; check both eyes.

## Capture recipe (only if Terry assigns the export to you; GPT's brief also claims Unity)

For each bookmark (`dispatch.arrival`, `.approach`, `.station`, `.carrier_route`, `.return`;
standing and seated eye height from the rig, not guessed):

1. **Freeze:** fixed seed and time of day, particles paused, NPC pose snapshot, TAA and auto-exposure off.
2. **Colour:** render left and right eye PNGs (two cameras offset ±IPD/2 along the camera's right
   axis, same projection), ≤ 512 px per eye. This is an approximation of Quest's per-eye projection;
   add one device "Both Eyes" screenshot per view when Terry is in the headset.
3. **Id buffer:** same cameras, unlit flat colour per target (`idColor`), everything else black,
   MSAA 1, no post, no tonemapping, linear render texture so colours stay exact.
4. **fullPixels:** for each target, render it alone with the same camera and count non-black pixels.
5. **Blockers:** world-space bounds of colliders within ~3 m of the camera (`geometry.blockers`).
6. **Manifest:** `ziptide.visual_capture/1` (field list in `visual_qa_contract.json`); `subject` = the
   PR #136 trace node id where one exists. Two negative-control rects per view, one over an edge.
7. Run: `python3 tools/visual_qa_check.py check before.json after.json --md report.md`.

## Don't

- Don't merge, change shared gates, CI or baselines, or edit Unity assets for this PR (it has none).
- Don't commit Dispatch PNGs to the public repo unless Terry says so; reports and hashes are fine.
- Don't report a pass as headset proof.

## Waiting on Terry

Who exports captures (you per CLAUDE.md, or GPT per its Pilot 62/63 brief); where captures live;
the ~20-pair calibration; field-test setup.

## Report back

`docs/handoffs/for_cloud_claude/YYYY-MM-DD_<topic>.md` on a `claude/` branch: bookmarks built, whether
the id buffer reproduces exact colours, first real report findings (no images).
