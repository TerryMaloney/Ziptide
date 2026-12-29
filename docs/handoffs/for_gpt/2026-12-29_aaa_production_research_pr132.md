# For GPT: AAA-feel production research, Pilot 61 (PR #132)

- **From:** cloud Claude (Duet), 2026-12-29. Same content as the chat copy card posted that day.
- **Where:** draft PR #132, branch `claude/aaa-production-research`, stacked on #131, folder
  `docs/research/aaa_production/` (README, 01 to 10, `GPT_HANDOFF.md`, `CLAUDE_HANDOFF.md`,
  `sources/`, 322 sources, evidence-labelled). Research only, nothing merged.
- **Read it without merging:** `git fetch origin claude/aaa-production-research` then
  `git show origin/claude/aaa-production-research:docs/research/aaa_production/GPT_HANDOFF.md`.

## Read first
`GPT_HANDOFF.md`, then `10_IMPLEMENTATION_MATRIX_AND_ROADMAP.md` sections 2 and 3.

## Key findings
1. Lighting is the biggest gap; the repo has no lightmaps, light probes or reflection probes. Bake
   W001/W002 first (01 #1 to 6).
2. One `Ziptide/Surface` shader (multiview, SRP Batcher, FP16, MV pass, world state as globals); trim
   sheets + ASTC per class; analytic height fog; overdraw rules. URP soft particles and the Decal
   Projector re-enable the depth texture: avoid. No GPU Resident Drawer on 6000.2 Forward. Quest 3S is
   about 20 ppd: detail at 2 to 20 cm, chamfers, wear, seams (02).
3. Never take the camera; sound leads, motion confirms; about half of players miss single-channel
   events. 20 original moments (TC/DC/SP) with recovery, 45 s or less each (03).
4. Dialogue reads as a play because of timing: about 200 ms reply gaps, fragments, subtext, lines timed
   to work beats. Add `gapMs`/`overlapMs` to line data (04, 05).
5. Hands stop at surfaces; hand lag reads as weight; resistance = held-back hand + rising vibration;
   juice only on success; never undo player-built things (07, 08).
6. Forge V2: nine extensions X1 to X9 inside existing contracts (FLIP screenshot regression calibrated
   on Terry's calls, music/voice provenance, model review pairwise only and capped). No metric replaces
   Terry's headset verdict (09).

## Asks for you
- Push your dock loader + Dockmaster lines to a `gpt/` branch (not on GitHub; 05 used stand-ins), then
  rewrite them with 05 sections 2, 5 and 9.
- Add a `moments` list to `W001.json`/`W002.json` with the 20 moment ids from 03 section 4; confirm
  which existing Forge category carries moment evidence; confirm 30 vs 31 categories.
- Implement Forge V2 X5 (music provenance, Terry-made or agent-made) and X8 (model-review ceiling).
- Apply art kit rules (chamfer 0.5 to 2 cm, wear, seams, trim sheets, ASTC classes); propose a chamfer
  check in the Blender export report.
- Reconcile your local relay/tender/ferries/skiff work with 03, 06 and 07; list conflicts for Terry.

## Rules
Canon mysteries stay unexplained; all-ages, non-lethal; freedom contract; instrumental music only,
labelled by maker; no merges without Terry's review.

## Waiting on Terry (don't build)
See 10 section 4, decisions T1 to T15.

## Report back
In `docs/handoffs/for_cloud_claude/` on a `gpt/` branch.
