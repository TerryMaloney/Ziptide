# Ambient life and swarm logic for Ziptide

Date: 2026-12-29, revised the same day with Terry's answers (below). Asked by Terry in the Ziptide channel: research "warm logic" (read as **swarm
logic**: flocking, schooling, swarms), placement of things like forests and orchards, schools of fish,
squirrels in the wind and everything else of that kind that makes a world feel real; find where each
fits in the game; work out how to build it on Meta Quest in Unity without burning the frame; and say
where it belongs in the Game Forge.

Docs only. No code, scenes or Unity settings were changed. Nothing here is approved canon or an
approved budget: it is research plus proposals for Terry to accept, change or reject.

## What is in this folder

| File | What it holds |
|---|---|
| `01_CATALOG_AND_PLACEMENT.md` | Alien ambient life: design rules, the full W001 Toxic Venice set with build order, each other world's own species (W000 to W015), plants, air and people, and player-reactive extras |
| `02_HOW_TO_BUILD_ON_QUEST.md` | The technical research, plus the aim dodge (§8.2), feeding nooks (§8.3) and the frame-rate recommendation (§13): distance tiers, update rates, swarm algorithms, rendering paths, placement rules (forests, orchards, habitats), wind, reactions to the player, budgets, comfort and kid-safety caveats, and what the repo already has |
| `03_FORGE_PLACEMENT.md` | Where this goes in the Game Forge (PR #134 map and roadmap, #135 taste ledger, #136 trace tool, `PIPELINE.md` stages, FORGE V LS-4): stage, data spec, checks, evidence |
| `SOURCES.md` | Every source, tagged by kind, with what was taken from it |

Handoffs (Terry's rule: no copy and paste between agents):

- `docs/handoffs/for_gpt/2026-12-29_ambient_life_research.md`
- `docs/handoffs/for_pc_claude/2026-12-29_ambient_life_research.md`
- After Terry's answers: `docs/handoffs/for_gpt/2026-12-29_ambient_life_terry_answers.md` and
  `docs/handoffs/for_pc_claude/2026-12-29_ambient_life_terry_answers.md` (read after the first pair)

## Evidence tags used in every file

| Tag | Meaning |
|---|---|
| **[M]** | Measured or stated as a fact by an official doc or a paper (Meta, Unity, peer-reviewed work) |
| **[T]** | Developer testimony: a studio describing its own shipped game |
| **[I]** | My inference or proposal. Not measured. Every budget number tagged [I] must be measured on a Quest before it becomes a rule |
| **[R]** | Read in this repo (`main` at `cceb567` plus the open draft PRs) |

No benchmark in this folder was made up. Where a source gave no number, the text says so.

## Top findings

1. **The repo already has more of this than it looks.** [R] `ScatterField` is a seeded Bridson
   Poisson-disk scatter with a density channel and exclusion masks; `ForgeFlora` has leaf cards with
   bounded, desynced sway; `EcologyDirector` runs creature populations with day/night activity and
   nests; `AmbienceDirector` makes the wind and drip bed; `SwarmerBehavior` already uses boid offsets;
   `AmbientMoteAuthor` places up to three mote markers per route. And `FORGE_V_LIVING_STAGE.md` LS-4
   "Ambient Society" already plans far-off life lanes (flock impostors, barges, procession lights) at
   2 Hz and 0.5 Hz, P3/P4 band only. What is **missing** is the near and middle layer: harmless life
   within 3 to 60 m of the player that reacts to the player and to the wind.
2. **Most ambient life does not need real flocking.** [I, from M sources] A leader on a path with
   noise-driven offsets, animated in the vertex shader, reads as a flock at a fraction of the cost.
   Real boids (separation, alignment, cohesion; Reynolds 1987) with a spatial hash and Burst jobs
   are worth it only for one or two hero swarms per world (a school the player wades beside, a flock
   of W001 rust-kites lifting off around them). Real starlings track 6 to 7 neighbours, not
   everyone in range (Ballerini 2008), which is also the cheap way to code it.
3. **Distance decides everything.** [M] Unity's `CullingGroup` gives distance bands and visibility
   callbacks for thousands of bounding spheres, which is exactly the tool for "full behaviour close,
   cheap far, nothing behind you". Proposed tiers map onto the project's own fidelity bands: touch
   (0 to 3 m, P1), near (3 to 15 m, P1/P2), mid (15 to 60 m, P2/P3), far (60 m and beyond, P3/P4 =
   LS-4 lanes).
4. **Draw calls, not triangles, are the Quest risk for swarms.** [M] Meta lists 200 to 300 draw calls
   per frame for a busy simulation on Quest 3/3S and 1.3 to 1.8 million triangles. The repo's own
   budget is stricter (target 120 draw calls, cap 200; 150k triangles; ≤4 particle systems) and
   predates Quest 3 (open decision from PR #132). One instanced call per species group, opaque or
   alpha-clipped shaders, and vertex-shader animation instead of skinned meshes keep a whole world's
   ambient life to roughly 8 to 16 draw calls [I].
5. **Avoid three tempting paths on Quest today.** [M] VFX Graph "isn't out of preview" for mobile or
   URP. The GPU Resident Drawer needs Forward+ and compute, and Meta advises plain Forward unless a
   scene has about 5 or more dynamic lights. Alpha-blended swarms (motes, leaves, insects) cost
   overdraw and, if Application SpaceWarp is ever turned on, break its motion vectors. Use mesh
   instancing with opaque or alpha-clip shaders.
6. **Wind is one shared function, not many systems.** [T/M] Ghost of Tsushima drove "millions" of
   elements from one authored wind vector with Perlin gusts plus a small array of local "vorticles";
   Crysis split foliage motion into main bending and detail bending driven by painted vertex colours.
   For Ziptide: one global wind (direction, strength, gust noise) as a shader global, a CPU mirror for
   critters, and up to about 8 local gust sources (ship landing, Arc Caster discharge, zipline pass).
7. **Reactions should follow real animal escape rules.** [M] Ecology's flight initiation distance
   (how close a threat gets before the animal flees), alert distance, and habituation (animals that
   meet a harmless human again flee later) give believable critter and flock behaviour with three
   numbers per species, and habituation fits FORGE V's "the world remembers the player".
8. **Comfort and kids set hard limits.** [M] Optic flow drives vection, and vection drives VR
   sickness, so a big school or murmuration sweeping across the near view is a comfort risk, not just
   a cost. [I] Keep large swarms out of the 0.6 m comfort bubble the project already uses for RILL,
   never fly at the face, and slow or thin life during staged story moments.
9. **Placement rules for forests and orchards are cheap to encode.** [M/I] Forests: canopy trees
   first with spacing, understory in their gaps, ground cover last, density falling off at edges.
   Orchards: straight rows (real apple rows 3 to 4.3 m apart, 0.3 to 3 m in the row, north-south
   preferred), small jitter, a few gaps and age variance so it reads as tended, not stamped.
10. **It belongs in the Forge at three points**, detailed in `03_FORGE_PLACEMENT.md`: habitats and
    life-free zones on the route card (greybox stage), flora and orchard rules in the dressing stage
    (`ScatterField` layers), and species and lanes in the living stage (an `AmbientLifeDefinition`
    that covers near tiers as well as LS-4's far lanes), with budget, band, comfort and determinism
    checks plus a lanes on/off contact sheet and a headset verdict.

## Terry's answers (2026-12-29, 4:15 PM PT) and what is still open

| # | Decision | Status | What it means in these docs |
|---|---|---|---|
| A1 | **Who builds near-field ambient life.** FORGE V says anything that can reach P1 distance "is a creature and belongs to the ecology lane". | **Open** | Suggestion stands: extend the ecology lane (`EcologyCore` gains an "ambient" role: no combat, flees); FORGE V LS-4 keeps the far lanes |
| A2 | **Can the player hurt ambient creatures?** | **Decided: no.** Terry: flying flocks should "automatically move out of the way of your shot so it's like impossible to shoot them" | `02` §8.2: no colliders on weapon layers (guarantee) plus a cheap per-group dodge out of the aim cone (presentation) |
| A3 | **Can kids feed or attract creatures?** | **Decided: as an Easter egg** "at like a spot or two" | `02` §8.3: one or two hidden feeding nooks per world, no reward, no UI |
| A4 | **72 vs 90 Hz** | **Handed to GPT and Claude** (Terry doesn't feel he knows enough about it) | `02` §13: recommendation is budget and gate at 72 Hz now, offer 90 Hz only after device captures show the headroom; GPT and Claude agree it in a handoff reply |
| A5 | **Pilot world** | **Decided: Toxic Venice (W001)**, then match each world | `01` §2: full W001 set and build order; `01` §3: every other world's own set |
| A6 | **Who names species** | **Open** | All names in `01` are working labels; Terry or GPT names them through the Story Bible v2 gate |
| A7 | **Earth animals** | **Decided: none.** Terry: "skip on the birds and squirrels but go with some sort of weird alien creature … different on different planets" | `01` rewritten: alien forged fauna per world, one body-plan library per star system with per-world variants to keep the work sane. One suggestion for Terry: real Earth life could appear only at the Earth Approach as a payoff (`01` §1.5) |
