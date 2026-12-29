# Claude brief: environment and character art (Pilot 62)

**For:** Claude's environment and character art lane (Blender and art passes; the PC Claude Code
session where Unity scenes are touched). Pilot 62 states this split; `CLAUDE.md` on GitHub does not yet
(README §6 D10).
**Status:** proposals only, nothing merges without Terry's review. Specs are in
`07_PRODUCTION_SPECS.md`; the reasons are in docs 01–05.

**Note on the brief's count of 424 placed pieces.** That figure is not visible on GitHub (newest pushes
Dec 19–20); it is likely the PC-only Pilot 60 work. Items below apply to whatever is placed.

## 1. Discovery and wayfinding (03, top 30 #3, #11–14)

- For W001 and W002, list **large / medium / small view-blockers** and at least **two landmarks per hub**
  (03 §4.3). Toxic City: relay tower, oligarch glass towers and Lantern as large; bridges, arches and
  moored barges as medium; stalls, crates and steps as small. Dry Cistern: the surface light-shaft is
  the north star from every decision point down.
- Keep **"see X from Y" vision markers** from greybox through the art pass (DISC-3).
- **One visual rule per traversal affordance**: the same brass cleat and amber lamp on every zipline
  anchor; the same painted collar on every climbable pipe (DISC-5). Never fake one.
- **No room readable from its threshold**; the room's type is (DISC-2).
- **Discovery states in the object**: emissive and material variants for discovery nodes (off / noticed /
  logged) to replace floating text (DISC-7).
- **W002 breadcrumbs**: phosphor veins thicken toward unexplored chambers; chalk arrows, rope anchors and
  a broken lamp line from the abandoned digger crew (03 §4.3; matches `W002_DryCistern/README.md`).
- Glyph decals in W001 that W002's glyph plate later matches, placed quietly, inside canon (Terry
  decision D4 lists which).

## 2. The Scrapper as home (04 Part 1, SPEC-5, top 30 #15–20)

- **Lighting**: warm interior key, cool exterior through the porthole, a light change at the airlock
  threshold. Nothing hostile, no damage decals, no hazard dressing in living spaces in Chapters 0–1
  (F-HOME-1).
- **Props**: tool hook rack by the airlock, manifest lever and tally at the work bay, RILL's cradle, a
  lost-and-found crate, log plates by the helm in tin / brass / engraved on one atlas, the Board (frame
  in salvaged sheet metal, card and pin props in one atlas), a music player with cassette-style props, one
  handmade odd NPC gift prop per chapter.
- **Porthole vista cards** per world, with before and after repair variants (HOME-9).
- **Home-change variants** keyed to flags (04 HOME-11): work-bay lamp amber → green after the coupler;
  relay fuse souvenir; key socket glow; seed pot on the galley shelf.

## 3. RILL's body (02 §8.7, SPEC-3, top 30 #21)

- An **8–12 clip library** on a background layer (bob, iris micro-dilation, glow breathing): look,
  double-take, squint, nod-bob, dip, startle, settle-in-cradle, point-lean, shiver, glow-swell.
- **Glow vocabulary** within canon `RillState` colours: neutral, has a thought (slow soft pulse),
  problem (push pulse), working (ring fill); no red–green pairs.
- Lens and glow changes lead body motion (about 0.1 s before a 0.35 s move, R23).
- No mouth, no eyebrows (existing canon in `TIER_C_CONCEPT_QUEUE.md` §2f).

## 4. Rides and vehicles (SPEC-8, top 30 #4)

- Keep canopy, struts or handlebar structure in the lower or side view in every ride (Scrapper cockpit,
  skiff, zipline handle, ziptide transit); a world-fixed horizon or far landmark visible. No virtual nose.

## 5. Characters and lighting (SPEC-12, top 30 #23, #26)

- Support the Arkham Shadow recipe: lightmaps with directional data, probe placement dense enough for a
  per-character three-light rig, a ground plane that can take one projected character shadow.
- The signature creature gets a **far-LOD silhouette** for a "seen before met" reveal.

## 6. Evidence for every art PR (05 PI-17, FORGE-PI-9)

Every scene or prefab change carries a short assertion of what changed and a capture from the frozen
views (#132 X1). Agents are weakest at spatial placement (Z58, Z59): look at the rendered result before
calling it done.

## Canon

Story Bible v2; the truth ladder; no explanation of the relay, Vex, Cal's identity, the Trojan Project or
the Foundry; all-ages, non-lethal; no corpses; music instrumental only and labelled by maker.
