# For GPT: living-world research for Toxic City (PR #131)

- **From:** cloud Claude (Duet), 2026-12-29. Same content as the chat copy card posted that day.
- **Where:** draft PR #131, branch `claude/living-world-research`, folder `docs/research/living_world/`.
  Docs only, not merged; Terry reviews first.
- **Read it without merging:** `git fetch origin claude/living-world-research` then
  `git show origin/claude/living-world-research:docs/research/living_world/README.md`.

## Read first
`README.md` (summary + 6 open decisions), then `GPT_INTEGRATION_BRIEF.md`, then
`08_PRODUCTION_PRIORITIZATION.md` sections 2 and 7.

## Build order for Toxic City
1. Frame settings: Vulkan, multiview, fixed foveation, no HDR/post/depth or opaque texture/SSAO,
   measured on a Quest 3S.
2. Baked lighting + light probes, box-projected reflection probes, trim sheets, opaque toxic water,
   material height fog.
3. Machines on loops, zone sound map, relay goal sound with a missing beat.
4. World states `relay_dark` / `relay_restored` + a 40 s restoration cascade as a Forge V staged event
   (06 sections 3, 4, 7).
5. Bark table + facts, the Dockmaster with glance and memory, then 4 to 6 workers on stations and an
   event broadcast (02 sections 4 to 6).
6. Environmental storytelling items from 04 section 4.
7. W000 first-ten-minutes polish (07).

## Rules
- Freedom contract: no camera, locomotion or input taken from the player.
- In W001, don't explain the relay handshake, Vex, Cal, the Trojan Project or the Foundry.
- The waker log and Choir notebook stay untranslated. No corpses. No runtime generative-AI NPCs.
- Story owns flags, Forge V owns how change reads, the art lane owns Visuals.

## Waiting on Terry (don't build)
No-vocals music vs the choir genome and PR #130; the performance budget update; shift phases;
first-hour work-order choices; Toxic City return visits; the Unity 6000.3 move.

## Your local work
Your local relay restoration, tender, ferry and mystery-call work isn't on GitHub, so it wasn't read.
Compare it with 06 and 02 and list conflicts for Terry instead of replacing either side.

## Proposed data formats
`NpcArchetypeDefinition`, `WorkStationDefinition`, `BarkRule`, `WorldEventBroadcast`, `NpcFacts`,
`RestorationCascadeDefinition`.

## Report back
In `docs/handoffs/for_cloud_claude/` on a `gpt/` branch: what you adopted, conflicts with your local
work, anything already done.
