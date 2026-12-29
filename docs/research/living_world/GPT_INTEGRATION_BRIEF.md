# GPT integration brief: the living world

For GPT working in its own worktree. Short version of `docs/research/living_world/`; the numbered
documents have the evidence and detail. Research only: nothing here changes the Unity project.

## Read first
`README.md` (summary and Terry's open decisions) → `08_PRODUCTION_PRIORITIZATION.md` §2 and §7 (what
to do, in order) → the document for the area you touch.

## Hard rules
1. **Frame rate first.** Every change must hold frame rate on a Quest 3S; measure with OVR Metrics. No
   intermediate textures: HDR, post-processing, depth texture, opaque texture and SSAO stay off.
2. **Freedom contract.** Nothing takes the camera, locomotion or input for drama
   (`FORGE_V_LIVING_STAGE.md` §0).
3. **Canon.** Do not explain the relay's wrong handshake, the relay's true nature, Vex Bootstrapper,
   Cal's identity, the Trojan Project or the Foundry in W001. The waker log and the Choir's notebook
   stay untranslated. No corpses; all-ages; non-lethal.
4. **Ownership.** Story lane owns flags; Forge V owns how change reads (world states, staged events,
   ambient lanes, acts, marks); `Visuals/**` belongs to the art lane. Claim before touching shared files.
5. **No runtime generative AI for NPCs.** AI may draft bark variants for Terry to edit.
6. **Music is Terry's lane.** You may add music, but label every track as agent-made (with the tool),
   never mixed up with Terry's own; any music you make is instrumental, no vocals.
7. **Do not build items waiting on Terry** (README §3): the choir question for his tracks, the budget
   update, shift phases, first-hour work-order choices, Toxic City return visits, the Unity 6000.3 move.

## The build order for Toxic City
1. Frame settings (03 §2) and a measured baseline on a Quest 3S.
2. Bake lighting and light probes; box-projected reflection probes; trim sheets; the opaque toxic
   water; material height fog (03 §3–5).
3. Machines on loops (crane, sweeper drone, skiff, lift cage); the zone sound map; the relay's goal
   sound with its missing beat (02 §6, 05 §3–4).
4. World states `relay_dark` / `relay_restored` and the 40-second cascade, as a Forge V staged event
   (06 §3–4, §7).
5. Bark table + facts; the Dockmaster with glance and memory; then 4–6 workers on stations and the
   event broadcast (02 §4–6).
6. The low-cost environmental storytelling items, then the eight M-cost ones (04 §4).
7. First-ten-minutes polish in W000, tested with people who have never played (07).

## Data contracts proposed (names are suggestions)
`NpcArchetypeDefinition`, `WorkStationDefinition`, `BarkRule`, `WorldEventBroadcast`, `NpcFacts`
(02 §4) and `RestorationCascadeDefinition` (06 §7). All are ScriptableObjects resolved by string ID;
world-scene content only, never in `_Boot`. Log tags in house style: `ZIPTIDE: NPC_STATION`,
`ZIPTIDE: NPC_EVENT`, `ZIPTIDE: BARK`, `ZIPTIDE: CASCADE`.

## Reconcile with your local work
Your relay restoration, tender, ferries and mystery call are not on GitHub, so this research could
not read them. Compare them with 06 (the before/after table and cascade) and 02 (NPC tiers), keep what
already works, and list any conflicts for Terry rather than replacing either side.

## Quick numbers (quoted, not measured for ZIPTIDE)
- Quest 3/3S per Meta: 90 Hz recommended; draw calls under 200 (one page) or 200–300 for a busy scene
  (another); triangles under 1.5M or 1.3M–1.8M [G1, G2]. Store floor: 60 fps sustained [G3, O59].
- Quest-shipped crowd anchor: 8–10 active characters (Saints & Sinners) [N44].
- Fixed foveation: up to 25% in pixel-heavy apps per Meta [G7].
