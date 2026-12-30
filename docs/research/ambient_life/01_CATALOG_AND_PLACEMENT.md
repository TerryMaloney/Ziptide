# 01 · Catalog: alien ambient life and where it fits

Date: 2026-12-29, **revised the same day after Terry's answers**: no Earth birds or squirrels; every
world gets its own alien creatures; Toxic Venice is the pilot and each world is then matched to its
own character. This replaces the first version's Earth-animal list.

Worlds and beats come from `docs/storyboard/v2/story_world_catalog_v2.json` and
`docs/storyboard/STORY_BIBLE_V2.md` (canon since 2026-12-12); spots inside W001 use the built
districts in `docs/storyboard/W001_ToxicCity/README.md` §12 (Shipyard, Dispatch, Plaza, Market,
CanalRow, RelayVault).

**Names are working labels only.** Who names species is still open (decision A6 in `README.md`).
Every name below is a placeholder so the docs can refer to things, not canon.

**Columns.** *Tier*: **T0** touch 0–3 m, **T1** near 3–15 m, **T2** mid 15–60 m, **T3** far 60 m+
(the FORGE V LS-4 lanes), from `02_HOW_TO_BUILD_ON_QUEST.md` §2. *Build*: **path** (position is a
function of time), **lead+noise** (leader on a path, members on noise offsets), **boids** (real
flocking, Burst), **FSM** (small per-agent state machine), **shader** (vertex shader only), **card**
(impostor), **particles**. *Role*: which ecological job it plays, so the behaviour rules in `02` §8
apply (real escape behaviour still drives alien animals). *Cost* [I]: **$** almost free, **$$** one
instanced draw and light CPU, **$$$** worth profiling.

---

## 1. Rules for alien ambient life

### 1.1 Canon: every creature is forged

Story Bible v2 §2: "Every planet, moon, city and creature in the game was forged, and the Foundry
keeps re-forging them." So ambient life is **forged fauna**: each star system has its own blueprint
lineage, and each world grows its own variants of it. The **Bloom** (the Foundry repairing itself) can
make Bloom-touched variants near damaged places; the **Pattern** can make life that behaves wrongly in
the Loom. This gives every world different creatures without inventing a new animal from nothing each
time.

### 1.2 Look: alien, not Earth [I]

- No feathers, beaks, fur, bushy tails or four-legged mammal gaits. Use membranes and fins, radial or
  odd symmetry, odd limb counts, segmented shells, translucency and slow bioluminescence.
- Each system has a material family that matches its world art: Lantern = rust, canal green, lantern
  amber; Ember Reach = glass, salt, mirror; Verdance = bark, Bloom petals, tide blue; and so on (§3).
- Motion can be alien too: rippling sheets instead of flapping wings, rolling, pulsing, unfolding.

### 1.3 Friend, not foe (kids must tell at a glance) [I]

- No teeth, no lunges, no glowing "weak points", no red eyes, never approaches the player's face.
- Soft, slow and rounded, where enemies (feral drones, Wardens, the swarm) are sharp, fast and lit.
  Check every species against `CreatureBehaviorReadabilityCatalog` so it shares nothing with an enemy.
- **Can't be shot** (Terry's answer): ambient creatures slide out of the player's aim, so it looks
  impossible to hit them, and they have no colliders on damage layers, so it really is impossible
  (`02` §8.2). The Arc Caster and other blasts scatter them; they come back.

### 1.4 Different on every planet, without 69 times the work [I]

Each **system** gets one small body-plan library (about 3 to 4 base meshes, one per role: flyer,
swimmer or drifter, crawler, sessile). Each **world** then makes its own species from those bodies
with Forge recipe variation: palette, scale, proportions, surface pattern, glow, motion parameters,
sound, habitat and behaviour numbers. Ten systems × about 4 bodies is roughly 40 base meshes for the
whole game, and every world still looks and moves differently. This is the same recipe idea
`ForgeBodyLibrary` already uses.

### 1.5 One idea worth Terry's call: Earth life as the payoff

If no Earth animal appears for the whole game, then a real bird on a railing at the Earth Approach
(The Door, chapters 8–12) becomes a quiet shock: the first creature that was **not** forged.
Suggestion only.

---

## 2. W001 Toxic Venice (pilot): full set

Tideborn canal city on the Moss, a moon of Lantern; sludge canals are no-stand hazards; rust and green
haze; lanterns everywhere; the Bloom is a hazard here, not a crop. Lantern's ring is always in the sky.

| # | Working name | Role | What it is and does | Where | Tier | Build | Cost |
|---|---|---|---|---|---|---|---|
| 1 | **Rust-kites** | perching flock (replaces rail birds) | Flat diamond-shaped drifters with two trailing tail-ribbons; they cling in rows to railings and crane cables, wings folded like rusty leaves. When the player comes close they peel off together in a rippling sheet, glide one loose spiral over the canal and resettle further along | CanalRow railings, Shipyard crane cables, Plaza roof edges | T0–T2 | FSM perch → lead+noise flight → land | $$ |
| 2 | **Sludge skimmers** | swimmer glimpses (replaces fish) | Long ray-like creatures seen only as a dorsal frill breaking the sludge and a ring spreading; at night their gills glow faintly under the surface | CanalRow, under bridges, Shipyard berth water | T1 | path under the surface + ripple shader | $ |
| 3 | **Lamp drifters** | light-drawn swarm (replaces moths) | Tiny jelly-like floaters orbiting lanterns, pulsing slowly in time with the lamp | Wayfinding lanterns (`CityWayfindingAuthor`), Market stalls | T0–T1 | orbit path per lamp, shader | $ |
| 4 | **Haze threads** | hovering cloud (replaces gnats) | Clouds of fine hair-like filaments hanging over the sludge, parting around the player and closing behind | Canal edges, the Dispatch outflow | T1 | shader-only point ball per anchor | $ |
| 5 | **Scuttle-cogs** | ground scavenger (replaces rats and squirrels) | Palm-sized round scavengers with many soft legs and dull, plated shells that eat rust; they freeze, then scatter into drains from light and footsteps. Organic legs, dull colours and no lights, so nobody mistakes them for the feral drones | Market alleys, CanalRow back lanes, RelayVault approach | T0–T1 | FSM, pooled | $$ |
| 6 | **Tide-fans** | sessile, reactive | Fan-shaped polyps on canal walls that snap shut when the player comes near and reopen a few seconds later; a wall of them closing in a wave as you walk past | Canal walls at walkway height, bridge piers | T0–T1 | shader driven by player distance | $ |
| 7 | **Ring-drifters** | far giants (replaces whales and big birds) | Huge slow gas-bag creatures high above the towers, silhouetted against Lantern's ring | Sky above the upper towers | T3 | path + card (LS-4 lane) | $ |
| 8 | Barges and skiffs | people, far | As FORGE V LS-4 | Far canals | T3 | path | $ |
| 9 | Window light-crawl | people, far | As LS-4 | Upper towers | T3 | emissive mask | $ |
| 10 | Banners, tarps, Tideborn laundry | wind | Shader sway driven by the shared wind | Market, Plaza | T1–T2 | shader | $ |
| 11 | Sludge burps and bubbles | air and water | Slow bubbles, occasional burp with a little haze | Canals | T1 | particles | $ |
| 12 | Moss and drips on canal walls | growth | Material masks + drips | CanalRow walls | T1–T2 | CP-3 masks + particles | $ |

**Feeding Easter egg for W001** (Terry: "maybe at like a spot or two"): one quiet canal nook, off
the critical path. Toss a piece of scrap into the water and sludge skimmers gather under it, frills
rising, glow-gills brightening, then drift off. No reward, no counter, no hint. Spec in `02` §8.3.

**W001 build order** (the first five prove every tier, the wind and the aim dodge on one world):
1. Shared wind + banners + existing flora sway (10).
2. Rust-kites (1) with the aim dodge.
3. Sludge skimmer glimpses + ripples (2).
4. Lamp drifters and haze threads (3, 4).
5. Ring-drifters, barges, window light-crawl (7, 8, 9) as the LS-4 pilot lane.
Then: tide-fans (6), scuttle-cogs (5), the feeding nook.

---

## 3. Every other world: its own species (W002 to W015)

Same roles, new creatures. Each row is a proposal for GPT and Terry to shape through the Story Bible
v2 gate.

| World | System family (look) | Species (working names, role → what it does) | Key spots | Notes |
|---|---|---|---|---|
| **W000 The Drift In** | Lantern | Ring-drifters far off (§2 #7); hull-clingers: small limpet creatures on the dock outside the viewport | Dock windows | Mostly a ship; keep it calm |
| **W002 The Dry Cistern** | Lantern, underground | **Vein-crawlers** (crawler → flat glowing crawlers along phosphor veins that dim and slip into cracks when lit); **shaft-flutters** (flyer → paper-thin creatures riding the light-shaft updraft, flushing in a spiral at loud sounds); **drip-bells** (sessile → cups catching drips, ringing softly) | Phosphor veins, the surface light-shaft, pump galleries | Little wind; life is light- and sound-driven. Must stay distinct from the native combat swarm |
| **W003 Glass Shelf** | Ember Reach, glass | **Chime-skaters** (flying swarm → glassy sheets riding the wind that ring at the relay's frequency, a canon tie); **wind-anchors** (crawler → limpets that clamp flat to crystal in gusts and stand up and sail on fins in calm: the "critter in the wind" Terry asked for); **mesa rings** (far flyer → translucent rings circling over mesas on thermals) | Crystal mesas, wind-swept ledges, sky over the mesas | First open-sky awe world; first wind hazard. Must not resemble the native tendrils |
| **W004 The Broadcast Tomb** | Lantern ring station | **Signal-lice** (crawler → tiny crawlers walking cables in single file, pausing when the static changes) | Antenna cables, relay racks | The Choir worships the static; life that listens fits |
| **W005 Oxidized Canopy** (second pilot) | Verdance, rust and Bloom | **Bark-gliders** (tree crawler → flatten against rust-bark trunks, freeze, slip round the trunk away from you, glide tree to tree on side membranes); **Bloom-hivers** (pollinator swarm → small hive creatures tending Bloom flowers in the orchard rows: canon says Verdance has hives); **lumen drifts** (night swarm → slow lights over the rows); existing `light_grazer` in the fields; **stem-whips** (sessile → tall reeds that recoil when brushed) | Forest stands, Grower orchards, crop fields | Forest-and-orchard showcase; feeding nook: Bloom fruit left on a stump draws bark-gliders |
| **W006 The Mirror Flats** | Ember Reach, salt and mirror | **Salt-flocks** (flock → a murmuration of mirror-scaled flyers that flash sky-colour as they turn, doubled in the flats' reflection); **crust-poppers** (crawler → pop up from salt polygons and drop back); dust devils | Open flats at dusk, salt polygons | **Edit flicker**: where districts were edited out, flocks stutter and duplicate for a frame (story evidence) |
| **W007 Sable Station** | Ember Reach orbital | Far traffic; **window-grazers** crawling over the outside of viewports | Viewports | Orbital hub; little life |
| **W008 The Sealed Archive** | Ember Reach archive | **Archived echoes**: translucent replays of the erased districts' creatures, looping | Archive halls | Story: proof of the edit, shown through life |
| **W009 Chitinwall** | Verdance, carapace | **Wall-mites** in their calm state, crawling the living wall | Carapace wall | The same wall's swarm becomes the combat immune response; calm vs alarmed is the readable difference |
| **W010 Tidal Array** | Verdance, ocean | **Tide-ribbons** (school → long ribbon-like swimmers that flash in time with the arrays' power pulses; one hero school if there is wading or underwater play); **float-bladders** (drifters → vertical pulsing floaters); **shore-sifters** (crawler → follow the tide line as it moves, LS-5 tide acts); a **deep silhouette** far out | Shallows, beaches, the arrays, open sea | Feeding nook: a tide pool where scrap draws tide-ribbons |
| **W011 The Hum** | Ember Reach, resonant mine | **Hum-flies** (swarm → pulse and regroup on the Hum's beat); **vent-anemones** (sessile → open and close with the steam cycle) | Resonators, vents | Life synced to the Hum ties audio and visuals |
| **W012 Mara's Last Jump** | The Rim | None near; far traffic only | — | Flight beat: keep the view clean |
| **W013 Memory Reef** | The Deep | **Blueprint shoals** (school → swimmers whose edges are half-drawn, like unfinished wireframes; can mill in a torus bait ball); **memory runners** (replay old paths and leave faint trails); **reef lanterns** (drifters) | Reef, open water above it | Water showcase; RILL first accesses memory here |
| **W014 Ashfield Relay** | The Deep, volcanic | **Ember-rays** (far flyers riding vent thermals); **ash-hoppers** (crawler → shelter behind rocks in gusts, hop out after) | Vents, ash fields | Ash and embers as particles |
| **W015 The Soft Geometry** | The Deep / first Pattern zone | **Unseen-movers**: creatures that only move when you aren't looking at them | Pattern ground | Uses culling visibility as the mechanic; needs a comfort check (`02` §10.1) |

### 3.1 Later systems: one line each, to shape when those worlds are built

| System | Ambient life direction |
|---|---|
| The Rim | Seam-life: creatures that cling to the visible cage edges and flicker like the Shell |
| The Deep | Pressure and memory: slow, translucent, luminous |
| The Copper Belt | Half-forged life on half-forged worlds: unfinished shapes. Keep it strange, not gory, for kids |
| The Loom | Beautiful and wrong: symmetric flocks, life that moves against the wind |
| The Bastion | Almost none: the Wardens' worlds are sterile, and the absence is the design |
| The Old Core | Architect-era originals: the first blueprints, larger and older versions of earlier species |
| The Door | Optional payoff: Earth life, unforged (§1.5) |

---

## 4. Plants, growth, air and people (kept from the first version, alienised)

These were never Earth animals, so they stay, with alien looks matched to each system.

| Idea | Best fit | Tier | Build |
|---|---|---|---|
| Forest stands in layers (canopy, understory, ground cover, thinning edges) | W005 rust-bark forest | T1–T3 | `ScatterField` layers + shader sway |
| Bloom orchards in rows, tended by Growers | W005, W010 Grower plots | T1–T2 | row rule + jitter + sway (`02` §6.2) |
| Tree lines and reed belts following water | W005, W010 | T2–T3 | scatter density from moisture |
| Wind-bent growth showing the prevailing wind | W003 glass reeds | T1–T3 | shader lean + sway |
| Kelp-like forests in the current | W010, W013 | T1–T2 | shader |
| Reef growth from remembered blueprints | W013 | T1–T2 | scatter + emissive pulse |
| Phosphor pulse and hanging growth in the shaft | W002 | T1 | emissive mask, shader |
| Crop waves rolling across fields | W005, W010 | T2 | shader gust noise |
| Falling Bloom petals, spores, leaves | W005, W001 `blooming` state | T0–T1 | particles |
| Rolling wind debris | W003, W006, W014 | T1–T2 | FSM along the wind |
| Grower workers between rows, cranes and pumps cycling, procession lights (Kilnfolk) | W005, W010, W001, W002, W003 | T2–T3 | path |
| Dust devils, salt ribbons, ash and embers, breathing vents, light-shaft motes (built), cloud shadows | W006, W014, W001, W011, W002, W003 | T1–T3 | particles, shader |
| Wind sound following visible gusts | all exteriors | — | `AmbienceDirector` wind layer from the shared wind |

## 5. Player-reactive extras (all worlds)

| Idea | Build |
|---|---|
| Aim dodge: flocks and swimmers slide out of the line of the player's aim (Terry's answer) | `02` §8.2 |
| Footstep flushes: small things rise from reeds the player walks through | particles by distance |
| Gusts from the ship landing, zipline passes and Arc Caster discharge push growth and scatter creatures | local gust sources in the shared wind |
| Habituation: creatures you never startle let you closer next visit | one value per world in the save |
| Photo targets: species register with `PhotoSubjectDetector` | tag per species |
| Feeding nooks: one or two per world, off the critical path (Terry's answer) | `02` §8.3 |
| Curious species drift toward RILL, not Cal (RILL runtime stays with its owner) | attractor in the FSM |
