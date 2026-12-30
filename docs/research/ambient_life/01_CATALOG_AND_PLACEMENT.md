# 01 · Catalog: ambient life and where each piece fits

Date: 2026-12-29. Worlds and beats come from `docs/storyboard/v2/story_world_catalog_v2.json`
(Story Bible v2, canon since 2026-12-12) and the per-world READMEs in `docs/storyboard/W00x_*`. Spots
inside W001 use the built districts in `docs/storyboard/W001_ToxicCity/README.md` §12 (Shipyard,
Dispatch, Plaza, Market, CanalRow, RelayVault). Species are described, not named: naming is decision
A6 in `README.md`.

**Columns.** *Tier* is the distance tier from `02_HOW_TO_BUILD_ON_QUEST.md` §2: **T0** touch (0 to 3
m), **T1** near (3 to 15 m), **T2** mid (15 to 60 m), **T3** far (60 m and beyond, the FORGE V LS-4
lanes). *Build* is the cheapest method that reads right (§4 to §6 of `02`): **path** = position is a
function of time along a baked path, **lead+noise** = a leader on a path with noise offsets per
member, **boids** = real flocking in a Burst job, **FSM** = a small per-agent state machine,
**shader** = vertex shader only, **card** = impostor quad, **particles** = a pooled particle system.
*Cost* is a rough guess [I]: **$** almost free, **$$** one instanced draw and light CPU, **$$$** a
real system worth profiling.

## 1. Plants, groves and growth (placement and wind, mostly static)

| # | Idea | Best fit (world, spot) | Tier | Build | Cost | Why it adds realism |
|---|---|---|---|---|---|---|
| 1 | Forest stands with layered canopy, understory, ground cover and thinning edges | W005 Oxidized Canopy (rusted forest, whole world) | T1–T3 | scatter layers + shader sway | $$ | Real forests are layered and thin out at edges; one-size uniform scatter reads as fake |
| 2 | Bloom orchards in rows, tended by Grower clans | W005 (Grower farm terraces), W010 Tidal Array (the Growers' season the arrays power) | T1–T2 | row rule + jitter + shader sway | $$ | Rows say "people live and work here"; story v2 fix #3 is "worlds need people" |
| 3 | Tree lines and reed belts that follow water and ridges | W005 rivers, W010 shore | T2–T3 | scatter density from `TerrainField` moisture | $ | Vegetation following water is what eyes expect |
| 4 | Wind-bent growth showing the prevailing wind | W003 Glass Shelf (wind world: glass reeds, crystal "grass" leaning one way) | T1–T3 | shader, fixed lean + sway | $ | Teaches the wind hazard before it bites |
| 5 | Creeping moss and drips on canal walls | W001 (the moon is called the Moss): CanalRow walls, under bridges | T1–T2 | material masks (CP-3) + drip particles | $ | Wet, old, lived-in |
| 6 | Sludge-tolerant reeds and floating mats | W001 canals, CanalRow edges | T1 | cards + shader bob | $ | Gives the toxic water a surface life |
| 7 | Kelp or weed forests swaying with current | W010 shallows, W013 Memory Reef | T1–T2 | shader, current instead of wind | $$ | Water that moves its plants reads as water |
| 8 | Reef growth from "remembered blueprints" (shapes that look half-built) | W013 Memory Reef | T1–T2 | scatter + emissive pulse | $$ | Canon hook: the reef grows from memory |
| 9 | Phosphor veins and glow fungus that pulse slowly | W002 Dry Cistern (phosphor veins in rock, README §5) | T1–T2 | emissive mask animation | $ | The only "sky" underground is what glows |
| 10 | Vines hanging in the surface light-shaft | W002 (the distant light-shaft, README §5) | T1 | shader sway in a draft | $ | Shows air movement in a still place |
| 11 | Grain or crop fields with wind waves rolling across | W005 fields, W010 Grower plots | T2 | shader, travelling gust noise | $ | The single most recognisable "wind" image there is |
| 12 | Falling leaves, petals or Bloom spores drifting down | W005 (leaves), W001 `blooming` state (spores, FORGE V LS-1) | T0–T1 | particles, ≤64 per system | $ | Motion near the eyes at very low cost |
| 13 | Rolling wind debris (dry growth, scrap tumbling) | W003, W006 Mirror Flats, W014 Ashfield | T1–T2 | FSM rolling along wind, pooled | $ | Moving objects carry the wind across open ground |

## 2. Swarms in the air (flocks, insects)

| # | Idea | Best fit | Tier | Build | Cost | Why |
|---|---|---|---|---|---|---|
| 14 | Perching birds on railings and wires that lift off as one when the player comes close, circle, and resettle | W001 CanalRow railings, Shipyard cranes, Plaza roofs; W005 orchard edges | T0–T1 | FSM perch → lead+noise flight → land | $$ | The classic "the world noticed me" moment |
| 15 | A dusk murmuration over open ground, doubled by the reflection | W006 Mirror Flats (salt flats that mirror the sky) | T3 | path, ~12 agents per lane as impostors (LS-4 cap), or a shader sheet | $ | Awe beat; mirror doubles it for free |
| 16 | Thermal gliders riding updrafts in slow circles | W003 Glass Shelf mesas, W014 Ashfield vents | T2–T3 | path (helix) | $ | Shows heat and wind without effects |
| 17 | Firefly-like light swarms at night | W005 orchard rows, W001 canals at night (EcologyDirector already runs real-time day/night) | T1–T2 | lead+noise, emissive, opaque | $$ | Night becomes a different place |
| 18 | Gnat clouds hovering over water | W001 canals, W010 shallows | T1 | shader-only ball of points around an anchor | $ | Cheap, instantly reads as "real outdoors" |
| 19 | Moths circling lamps | W001 wayfinding lanterns (`CityWayfindingAuthor`), Market stalls | T0–T1 | orbit path per lamp, shader | $ | Uses lights that already exist |
| 20 | Cave flyers that flush from the shaft when the player is loud | W002 shaft and galleries | T1–T2 | FSM roost → boids burst → roost | $$$ | Underground surprise that isn't a threat |
| 21 | Glass-chime insects that ring in the wind | W003 Glass Shelf (crystals ring at the relay's frequency: canon tie) | T1 | lead+noise + audio | $$ | Sound and life tie the world's mystery to its fauna |
| 22 | Pollinator micro-drones tending orchard trees | W005, W010 Grower plots | T1 | path per row | $$ | Sci-fi version of bees; Grower people's tech |
| 23 | Harmless maintenance micro-drones drifting in pairs | W001 Dispatch, Shipyard | T1–T2 | path | $ | Caution: must not look like the feral combat drones (kids must tell friend from foe at a glance) |

## 3. Life in water

| # | Idea | Best fit | Tier | Build | Cost | Why |
|---|---|---|---|---|---|---|
| 24 | Canal fish glimpses: a dark shape turns under the surface, a ring spreads | W001 CanalRow, under bridges | T1 | path + ripple decal or shader | $ | The canals stop being a texture |
| 25 | Rising bubbles and slow sludge burps | W001 canals | T1 | particles | $ | Says "toxic" without words |
| 26 | Hero fish school that parts around the player and re-forms | W010 Tidal Array (if wading or underwater segments exist), W013 Memory Reef | T0–T1 | boids (Burst) | $$$ | The ABZÛ moment; worth a real system in one or two places |
| 27 | Bait ball (fish milling in a torus) with a predator pass | W013 | T1–T2 | boids with Couzin-style zones | $$$ | A torus emerges from simple rules; spectacular |
| 28 | Large slow shapes far out (whale-scale silhouettes) | W010 open sea | T3 | path + card | $ | Scale reference; LS-4 lane |
| 29 | Jellyfish drifting vertically, pulsing | W013, W010 | T1–T2 | shader bob + pulse | $ | Gentle near motion that is easy on comfort |
| 30 | Shore birds following the tide line | W010 beaches | T1–T2 | FSM tied to tide value (LS-5 tide acts) | $$ | Life that answers the tide system |
| 31 | Ripples from rain and rising fish | any wet world | T1 | shader on water | $ | Water that receives the world |

## 4. Ground critters (the "squirrels")

| # | Idea | Best fit | Tier | Build | Cost | Why |
|---|---|---|---|---|---|---|
| 32 | Tree-climbing critters that freeze, flick, then dart round the trunk away from the player | W005 forest and orchards | T0–T1 | FSM + vertex animation | $$ | The squirrel behaviour Terry named; real escape rules (`02` §8) |
| 33 | Critters that run for shelter in strong gusts and come out after | W003, W005, W014 | T0–T1 | FSM reading the global wind | $$ | "Squirrels from the wind": life reacting to weather |
| 34 | Skitterers in alleys that scatter from light and footsteps | W001 Market, CanalRow alleys; W002 tunnels | T0–T1 | FSM, pooled, flee from lamp and player | $$ | Espire 2 shipped ambient cockroaches on Quest 3 for this reason |
| 35 | Wall crawlers on cistern rock, dropping into cracks when lit | W002 | T0–T1 | FSM on surface points | $$ | Cave life that uses the player's light |
| 36 | Grazers in the middle distance (the existing `light_grazer`) | W005 fields, W006 flats | T2 | already in `EcologyCore` | $$ | Already authored; place it on habitat anchors |
| 37 | Carapace mites crawling on the living wall in its calm state | W009 Chitinwall (the swarm is the city's immune response) | T1–T2 | shader along wall UVs | $ | Calm state before the immune swarm wakes; same species, two moods |
| 38 | Curious critters that approach RILL, not Cal | any world with RILL | T1 | FSM with RILL as attractor | $$ | Makes the companion feel present (RILL runtime stays with its owner) |

## 5. People and machines in the distance (FORGE V LS-4 lanes)

| # | Idea | Best fit | Tier | Build | Cost | Why |
|---|---|---|---|---|---|---|
| 39 | Barges and skiffs on far canals | W001 (named in LS-4) | T3 | path | $ | Inhabited city |
| 40 | Sky and ship traffic lanes | W000 The Drift In, W004 Broadcast Tomb (ring station), W007 Sable Station | T3 | path + emissive cards | $ | Busy space, no AI |
| 41 | Procession lights on ridge roads | W003 (Kilnfolk ring the mesas) | T3 | path | $ | Culture seen from afar |
| 42 | Window lights switching on and off across towers | W001 upper towers | T3 | emissive mask animation, zero geometry | $ | Named in LS-4 |
| 43 | Banners, laundry and tarps flapping | W001 Market, Plaza | T1–T2 | shader (cloth-like sway, no physics) | $ | Wind made visible in a city |
| 44 | Grower workers moving between rows | W005, W010 | T2–T3 | path + simple silhouettes | $ | The orchard has owners |
| 45 | Cranes and pumps on slow cycles | W001 Shipyard, W010 arrays, W002 pumps once restarted | T2–T3 | animated transform at 2 Hz | $ | Machines breathe; W002's pumps restarting is a change the player caused (FORGE V LS-6 mark) |
| 46 | Market walla and silhouettes that resolve into voices when close | W001 Market | T1–T3 | audio groups + few silhouettes | $$ | Lone Echo's walla approach (PR #131 sources N46) |

## 6. Air, weather and light

| # | Idea | Best fit | Tier | Build | Cost | Why |
|---|---|---|---|---|---|---|
| 47 | Dust devils wandering across flats | W006, W014 | T2 | path + 1 particle system | $ | Moving landmark |
| 48 | Salt and sand ribbons skating along the ground in gusts | W006 | T1–T2 | shader on ground cards | $ | Shows wind at foot level |
| 49 | Ash fall and drifting embers | W014 Ashfield (volcanic moon) | T0–T1 | particles | $ | Mood with almost no cost |
| 50 | Steam vents that breathe on a cycle | W001, W011 The Hum (resonant mine) | T1 | particles on a timer | $ | Machinery and ground both alive |
| 51 | Motes in light shafts | W002 shaft (`AmbientMoteAuthor` exists) | T0–T1 | existing VfxFactory motes | $ | Already built |
| 52 | Cloud shadows sweeping across terrain | W003, W006, W005 | T2–T3 | projected scrolling texture | $ | Huge realism gain for open worlds |
| 53 | Wind sounds that follow the visible gusts | all exterior worlds (`AmbienceDirector` wind layer exists) | — | audio parameter from the wind function | $ | Sound and sight agree |

## 7. Foundry and player-reactive life (Ziptide's own twist)

| # | Idea | Best fit | Tier | Build | Cost | Why |
|---|---|---|---|---|---|---|
| 54 | "Edit flicker": when an outside edit happens nearby, a flock stutters, duplicates for a frame, then carries on | W006 Mirror Flats (districts edited out overnight), W008 Sealed Archive | T2 | same lanes with a time jump | $ | Turns ambient life into story evidence without a word |
| 55 | Critters that only move when you aren't looking | W015 The Soft Geometry (ground that rearranges when you are not looking) | T1–T2 | visibility from `CullingGroup` | $ | Uses the culling system itself as the mechanic; needs a comfort check |
| 56 | Memory fish that replay old paths, leaving faint trails | W013 Memory Reef | T1–T2 | recorded paths played back | $$ | Canon: RILL accesses memory first here |
| 57 | Footstep flushes: insects rise from reeds the player walks through | W005, W010, W001 reed edges | T0 | particles triggered by distance | $ | The player's body has an effect |
| 58 | Gusts from the ship landing, zipline passes and Arc Caster discharge push grass, scatter birds | all exterior worlds | T0–T2 | local gust sources (vorticles) | $ | Player actions ripple outward |
| 59 | Habituation: birds and critters you never harm flee later next visit | any world with T0/T1 life | T0–T1 | per-world memory value in the save | $ | Fits FORGE V LS-6 "the world remembers" |
| 60 | Photo targets: species register with the existing photo subject detector | any world | — | tag species for `PhotoSubjectDetector` | $ | Gives kids a reason to look closely |

## World by world: what each one should get first

| World | First ambient set (in build order) | Notes |
|---|---|---|
| W000 The Drift In | 40 traffic lanes | Mostly a ship interior; little ambient life needed |
| **W001 Toxic Venice** (pilot) | 14 rail birds, 24 canal fish glimpses + 31 ripples, 19 moths at lamps, 18 gnats, 34 alley skitterers, 39 barges, 42 window lights, 43 banners | Lots of cheap wins on existing lamps, railings and canals. Keep life out of the Market combat patrol area during fights (see `02` §10) |
| W002 The Dry Cistern | 9 phosphor pulse, 51 motes (built), 35 wall crawlers, 20 cave flyers, 45 pumps after restart | Underground: little wind, so life is light-driven |
| W003 Glass Shelf | 4 wind-bent glass reeds, 21 chime insects, 16 thermal gliders, 41 procession lights, 52 cloud shadows, 33 shelter-seeking critters | First open-sky awe world; wind world |
| W004 Broadcast Tomb | 40 traffic lanes | Station; ambient life mostly far |
| **W005 Oxidized Canopy** (second pilot) | 1 forest layers, 2 orchards, 11 crop waves, 32 tree critters, 22 pollinator drones, 17 fireflies, 36 grazers, 44 Grower workers, 12 leaves | The forest-and-orchard showcase |
| W006 The Mirror Flats | 15 reflected murmuration, 47 dust devils, 48 salt ribbons, 54 edit flicker | Few things, big sky |
| W007 Sable Station | 40 traffic | |
| W008 The Sealed Archive | 54 edit flicker (as an archived memory of birds) | Interior |
| W009 Chitinwall | 37 calm carapace mites | The immune swarm itself is combat (ecology lane) |
| W010 Tidal Array | 7 kelp, 28 far silhouettes, 30 shore birds on tide, 26 hero school (if water segments), 2 Grower plots | Ocean world |
| W011 The Hum | 50 vents, cable sway in the resonance | Life that pulses with the Hum's beat is a cheap audio-visual tie |
| W012 Mara's Last Jump | none near; 40 far traffic | Flight beat: keep the view clean |
| W013 Memory Reef | 8 reef growth, 26 hero school, 27 bait ball, 29 jellyfish, 56 memory fish | The water-life showcase |
| W014 Ashfield Relay | 49 ash and embers, 16 gliders on vents, 47 dust devils | |
| W015 The Soft Geometry | 55 move-when-unseen critters | Comfort check required |

## Shortlist to build first (all W001, all cheap)

1. **Global wind** (one function, shader global + CPU mirror) and wiring the existing `ForgeFlora`
   sway, banners and the `AmbienceDirector` wind layer to it.
2. **Rail birds** (14): perch, lift off together when the player comes within the flight distance,
   circle, land back. One instanced draw, vertex-animated wings.
3. **Canal glimpses and ripples** (24, 31): fish shapes on short paths under the surface, ripple rings.
4. **Moths at lamps** (19) and **gnats over water** (18): shader-only, anchored to things that exist.
5. **Far barges and window lights** (39, 42): FORGE V LS-4's own W001 pilot lane.

These five prove every tier (touch, near, mid, far), the wind function, the band switching and the
budget audit on one world before any hero boids are written.
