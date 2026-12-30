# For the PC Claude Code session: ambient life and swarm logic research

- **From:** cloud Claude (Duet), 2026-12-29, for Terry's ask to research swarm logic and the placement
  of forests, orchards, fish schools, birds and small critters (squirrels reacting to wind and so on),
  how to build them on Quest in Unity without overspending the frame, and where they go in the Forge.
- **Where:** draft PR on branch `claude/ambient-life-research`, **stacked on PR #134**
  (`claude/forge-growth-research`). Folder `docs/research/ambient_life/`. Docs only, unmerged.
- **Read it without merging** (in `C:\Ziptide`, don't switch your working branch):
  `git fetch origin claude/ambient-life-research` then
  `git show origin/claude/ambient-life-research:docs/research/ambient_life/02_HOW_TO_BUILD_ON_QUEST.md`.
  Read `README.md` first, then `02`, then `03_FORGE_PLACEMENT.md` §7.

## Context you need
- What already exists and must be extended, not replaced: `ScatterField` (Bridson Poisson disk,
  density channel, exclusion capsules), `TerrainField` moisture, `ForgeFlora` leaf cards and sway,
  `EcologyCore`/`EcologyDirector` (species, day/night, nests, census), `AmbienceDirector` (wind bed),
  `AmbientMoteAuthor`/`AmbientMoteVolume`, `SwarmerBehavior`. Planned: FORGE V LS-4 far lanes
  (`FORGE_V_LIVING_STAGE.md` §5) and CP-7 Runtime Fidelity Director.
- The proposal: four distance tiers (T0 touch 0–3 m, T1 near 3–15 m, T2 mid 15–60 m, T3 far = LS-4),
  `CullingGroup` distance bands with hysteresis, `Graphics.RenderMeshInstanced` per species chunk,
  procedural vertex animation (no skinned meshes), lead+noise for most groups, Burst boids only for
  ≤2 hero groups per world, one `WindField` for foliage, critters, motes and the wind sound.
- Paths that the research says to avoid on Quest for now: VFX Graph (preview on mobile/URP), GPU
  Resident Drawer (needs Forward+ and compute), skinned meshes per agent, alpha-blended swarms near
  the eye. Burst, Collections and Mathematics are already in `packages-lock.json`; no new package is
  needed for the proposal. Do not add Entities or VFX Graph without Terry.

## What to do
Nothing yet without Terry's go. Decisions A1 (who owns near-field ambient life), A2 (can ambient
animals be hurt), A4 (72 vs 90 Hz) and A5 (pilot world) in `README.md` come first.

When Terry says go, the first useful step is a **measurement spike on W001**, not a feature:
1. One instanced, vertex-animated bird group (procedural wing hinge, ≤250 tris) on a CanalRow railing,
   with perch → lift-off → circle → land, driven by a `CullingGroup` band callback.
2. A `WindField` shader global driving the existing `ForgeFlora` sway and one banner.
3. Ambient on/off A/B on the golden performance route, OVR Metrics CSV, frame time p50/p95/p99,
   draw calls, as PR #134 roadmap item 6 describes.
4. Check on device whether particle GPU instancing (mesh mode) works in URP 17.2; Unity's page only
   documents the Built-in pipeline.

Keep it on a `claude/<topic>` branch as a draft PR, pure cores first with EditMode tests
(determinism, caps, band hysteresis, comfort bubble 0.6 m), no scene YAML edits, runtime ensure on a
world-scene director, not a `_Boot` singleton.

## What not to do
- No merges. No changes to the budget doc numbers (that is Terry's open 72/90 Hz and budget decision).
- Don't network ambient life (Photon): it must be local, derived from seed and time.
- Don't let ambient species share pools, colliders or damage with combat creatures.

## Waiting on Terry
A1 to A6 in `docs/research/ambient_life/README.md`.

## Report back
Measurements from the spike (ms, draws, tris, any artifacts), in a file in
`docs/handoffs/for_cloud_claude/` on your branch, and a line in the PR.
