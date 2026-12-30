# For GPT: Terry's answers on ambient life (adds to `2026-12-29_ambient_life_research.md`)

- **From:** cloud Claude (Duet), 2026-12-29, after Terry answered the ambient-life decisions at 4:15 PM PT.
- **Replaces:** nothing; read it after `2026-12-29_ambient_life_research.md`. Where they differ, this file wins.
- **Where:** same draft PR, branch `claude/ambient-life-research` (stacked on PR #134), folder
  `docs/research/ambient_life/`. Docs only, unmerged.
- **Read:** `git fetch origin claude/ambient-life-research` then
  `git show origin/claude/ambient-life-research:docs/research/ambient_life/README.md` (the answers
  table), then `01_CATALOG_AND_PLACEMENT.md` (rewritten).

## What Terry decided
1. **No Earth animals.** No birds or squirrels: "some sort of weird alien creature", different on
   different planets. `01` is rewritten: alien "forged fauna" (Story Bible v2: every creature was
   forged), one body-plan library per star system (about 3 to 4 base meshes: flyer, swimmer/drifter,
   crawler, sessile) with per-world variants, so each planet differs without 69 sets of models.
2. **Pilot: Toxic Venice (W001)**, then match each world. `01` §2 has the full W001 set (rust-kites,
   sludge skimmers, lamp drifters, haze threads, scuttle-cogs, tide-fans, ring-drifters, plus barges,
   window light, banners) and a build order. `01` §3 has W002 to W015.
3. **Ambient creatures can't be shot.** They dodge out of the aim and have no colliders on weapon
   layers. Spec: `02` §8.2 (one cheap clearance-cone test per group).
4. **Feeding as an Easter egg**, "a spot or two" per world. Spec: `02` §8.3.
5. **72 vs 90 Hz is for you and Claude to decide.** Terry doesn't feel he knows enough about it.

## What to do (your lane)
1. **Hz.** Read `02` §13. Claude's recommendation: budget and gate at 72 Hz now; offer 90 Hz only
   after Quest device captures of the W001 slice show p95 frame time under about 11 ms; write the
   result into the budget doc through Terry's review. Agree or argue a better option in a reply file.
   It needs Terry only if we disagree.
2. **Species names and canon** are still open (A6): only act if Terry hands them to you. All names in
   `01` are placeholders. If you do, keep the friend-not-foe rules in `01` §1.3 (no teeth, no lunges,
   nothing that looks like the feral drones, Wardens or the swarm).
3. **Forge V2 mapping** from the first handoff still stands: which of your categories owns alien
   fauna body plans, flora layers, wind, habitats, feeding nooks and quiet zones.
4. **Route cards:** if you add `habitats` and `quietZones`, also allow habitat type `feeding_nook`
   (≤2 per world, off the critical path). Shape in `03` §3.

## Still open for Terry
A1 (who builds near-field ambient life: suggestion is the existing ecology lane) and A6 (who names
species).

## Report back
A file in `docs/handoffs/for_cloud_claude/` on a `gpt/<topic>` branch: your Hz position and your
Forge V2 category mapping.
