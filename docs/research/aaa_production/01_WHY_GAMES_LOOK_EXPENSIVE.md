# 01 · Why games look expensive

**Pilot 61, Research 1.** What makes a game read as an AAA production, studied across Half-Life: Alyx,
Red Matter 2, Batman: Arkham Shadow, Metro Awakening, Assassin's Creed Nexus, Asgard's Wrath 2, Lone
Echo, Alien: Isolation, Dishonored, BioShock, Prey (2017), Dead Space (2008 and 2023) and standout
Nintendo Switch work, then turned into a ranked list of 50 improvements for ZIPTIDE on standalone
Quest 3S (Unity 6000.2.9f1, URP 17.2).

**Labels.** [FACT-DOC] official documentation · [DEV] developer testimony · [STUDY] academic or
measured · [PRESS] journalism or analysis · [INF] inference by this research · [REC] recommendation.
Sources: `sources/SOURCES_V.md` (V-numbers). PR #131 sources are cited by their own IDs (G, E, O, N)
from `../living_world/SOURCES.md`.

**No ZIPTIDE frame was measured for this research.** Every figure below is quoted from its source.
Where a cost is given as Low/Med/High it is [INF], with the reason stated or grouped in §5.2, and
§5.3 says how to measure it on a Quest 3S.

**How this builds on PR #131.** `living_world/03` covered Quest configuration, the lighting toolkit,
water, fog, interior mapping, impostors and shader sketches; `living_world/04` covered environmental
storytelling and the Work Order framework. This document doesn't repeat those. It asks a different
question, *what makes the player believe a lot of money was spent?*, and answers it with art and
lighting rules, perception studies and per-game evidence. Where an item extends PR #131, the table
says which section.

---

## 1. The short answer

Players don't see budget. They see **care spent where their eyes and hands go**, and they see the
**absence of mistakes**. Across every game studied, the "expensive" look comes from five things, in
roughly this order of value per cost:

1. **Light that has a hierarchy.** One dominant key light per space, everything else supporting it,
   the path brighter than the rest, and real shadows or convincing contact darkening under every
   object. Naughty Dog: "The key light is master" [V37, DEV]. Valve bakes fill light and keeps a
   handful of indexed key lights [V4, FACT-DOC]. Metroid Prime Remastered's new lighting was the
   thing Digital Foundry singled out [V31, PRESS]. Lighting was also the biggest visible gap between
   Metro Awakening on Quest 3 and on PS VR2, while textures and geometry were close [V11, PRESS].
2. **Grounding and contact.** Objects that touch the world look heavy and real; objects that float
   look like a cheap game. In VR, cast shadows and reflections measurably raise presence and
   physiological response [V41, STUDY], and shadow style changes how well people judge ground contact
   [V40, STUDY]. Camouflaj spent "a decent amount of the CPU and the GPU" on shadows in Arkham Shadow
   because, in Ryan Payton's words, "We have to deliver on shadows" [G68, DEV].
3. **Edges and surfaces that catch light.** Bevelled edges, wear where hands and feet touch, and
   gradual transitions where two materials meet. A bevel is "basically what make[s] a 3D game world
   look expensive" [V34, practitioner essay]; Dead Space's ribbed suit existed to give light and
   shadow "a lot to do" [V25, DEV].
4. **A material hierarchy with calm areas.** A few rich hero surfaces against quiet ones. Arkane
   painted to "avoid noise", favoured medium-sized details, and made some parts "noisy" against
   others "very calm" [V18, DEV]. Arkham Shadow's art direction: emphasise what matters, simplify the
   rest [V10, PRESS summarising DEV].
5. **Credible places at a credible scale.** Spaces built for a function, at real human dimensions,
   with real-world reference behind the props, then layered over time. BioShock photographed real
   light fixtures [V20, DEV]; Alien: Isolation rebuilt its world from a 3 TB film archive [V17, DEV];
   Dishonored 2 capped a robot's height because its doors are two metres [V19, DEV]. In VR, wrong
   eye height alone shifts distance judgements by about a metre at 4–6 m [V44, STUDY].

**The ZIPTIDE-specific headline [INF, from a repo grep].** The scene patchers that build W001 and
W002 contain no lightmap bake, light probe groups or reflection probes. The one custom lighting-related
shader is interior mapping (`Visuals/Shaders/ZiptideInteriorMapping.shader`), and fog is set in
`CityBuilder.cs`. That puts the two cheapest, biggest wins, **baked light with probes** and
**grounding**, at the top of the ranked list (§5): they cost authoring time, not frame time, and
everything else in the list builds on them.

---

## 2. Game by game: what made each one look expensive

Each entry gives the evidence, then one line on what ZIPTIDE takes from it. Several games had less
first-party visual testimony online than expected; the gaps are stated, not filled.

### 2.1 Half-Life: Alyx (Valve, PC VR, 2020)
- **Baked fill, a few dynamic key lights, per-pixel only for the flashlight.** In Valve's own Source 2
  docs (used to build Alyx levels), the default is "Baked Light Indexing": baked lighting that still
  gives specular highlights, dynamic shadows from one light at a time and switchable lights, at about
  four indexed lights per surface. "Fully baked" direct light is "very cheap" but loses specular and
  shadows; per-pixel lights are "expensive" and reserved for cases like the player flashlight. The
  advice: indexed lights for key lights such as the sun, fully baked for fill and background
  [V4, FACT-DOC].
- **Reflections from box-projected cubemaps, one per mesh, probes near eye height.** Light probe
  volumes should sit "near typical eye height"; lightmap density is raised only where the player can
  reach [V4, FACT-DOC]. Valve's VR environment guide adds that baked-only metal looks "dull and crude"
  without specular, so one per-pixel light may be worth keeping in a shiny scene [V5, FACT-DOC].
- **Darkness as a design tool.** "It's really easy to make a scary game in VR … You turn off the
  lights" (Corey Peters) [V7, DEV]. Moving the flashlight to the hand made darkness part of play
  [V3, DEV].
- **Density of interaction, not only of art.** Greg Coomer: "the density of interactions is just
  enormously higher" than in Half-Life 2 [V3, DEV]. Liquids slosh and bubble in bottles, plants react
  to touch and explosions [V2, PRESS]. Key items carry subtle lights rather than yellow paint;
  magazine brightness tracks ammo, and empty magazines go dark [V1, PRESS].
- **Detail where VR players look.** Nearly everyone inspected the vent and under the desk
  [E11, DEV] (PR #131).
- **Not verified:** the 147-node developer commentary covers art and rendering [V6, PRESS], but no
  readable transcript was reachable from this session. Digital Foundry's tech review could not be
  opened (site blocked).
- **ZIPTIDE takes:** the Valve lighting split (baked fill, one key, one per-pixel hero light);
  probes at head height; light as the way to mark what matters.

### 2.2 Red Matter 2 (Vertical Robot, Quest 2 / Quest 3)
- **Depth cues and reflections first.** Norman Schaar named parallax-corrected reflections as a key
  feature and said "any depth cue that you can add will help" [G59, DEV] (PR #131).
- **A heavily modified Unreal**; showcase features: reflections, particles, glass and liquids,
  several kinds of lighting and shadow [V8, DEV via PRESS].
- **Art and tech together.** Road to VR called good graphics "a synergy of both technical and
  artistic efforts" and praised the "great lighting composition", spaces that look architect-designed
  in a brutalist retro-futurist style [V9, PRESS].
- **Quest 3 upgrade = textures, dynamic shadows, filtering** [G57, G58] (PR #131).
- **ZIPTIDE takes:** a coherent architectural style plus probe reflections and composed lighting
  outperforms raw polygon or texture budget.

### 2.3 Batman: Arkham Shadow (Camouflaj, Quest 3 exclusive)
- **Shadows were a non-negotiable.** Real-time shadows from Batman, enemies and the environment; the
  game had none until 2022, and Payton called the result "Magical" [G68, DEV].
- **Spend detail where the player is close.** Small interiors got dense dressing; large exteriors
  "a more spartan approach to set dressing" [G67, DEV]. Lighting was reworked to "emphasize the
  important paths and highlight our combat arenas" [G67, DEV].
- **GDC 2025, "Design and Rendering Strategies for Blockbuster VR Games":** the art director's rule was
  to emphasise what matters and simplify the rest; anything that looks grabbable or climbable must be
  [V10, PRESS summarising DEV]. Only the design half of the talk was reported; the rendering half was
  not found.
- **Caution:** one secondary site claims all shadows were baked [G69], which contradicts the
  first-party statement. Treat it as unreliable.
- **ZIPTIDE takes:** one real-time shadow on the hero objects is worth its cost; interiors are where
  density goes.

### 2.4 Metro Awakening (Vertigo Games, Quest 3 / PS VR2 / PC)
- **Lighting is the first thing standalone loses.** Comparing Quest 3 with PS VR2, UploadVR found
  textures and geometry "very similar", but on PS VR2 metals and skin reflect light, ambient light
  interacts with smoke, and weapon fire lights nearby objects, none of which the Quest version has
  [V11, PRESS].
- **ZIPTIDE takes:** on Quest, perceived quality is decided by how cleverly the lighting is faked
  (probes, emissive, baked bounce), not by texture count. A muzzle flash that briefly lights nearby
  surfaces is a cheap win if done as a vertex-lit light or an emissive pulse [INF; G19 in PR #131
  supports per-vertex additional lights].
- **Not verified:** Epic's developer interview on Metro Awakening failed to load.

### 2.5 Assassin's Creed Nexus VR (Ubisoft Red Storm, Quest)
- **Explorable rooftops as the vista.** "If you can see it, you can climb it" (David Votypka); maps
  are open environments rather than one open world [V12, DEV]. Quest 3 adds draw distance and texture
  sharpness [G70, DEV].
- **Comfort grounding at height:** a "subliminal grid" under the feet at rooftop edges, and a
  vignette that only appears near objects [V12, DEV].
- **ZIPTIDE takes:** a vista the player can reach reads as more expensive than a painted one; the
  zipline and towers should obey the same promise. The subliminal grid is a comfort idea for the
  zipline platforms [REC].

### 2.6 Asgard's Wrath 2 (Sanzaru, Quest 2 / Quest 3)
- Zoned environments, optimised "from the ground up" [G65, PRESS]; about a year of iterating fidelity
  and object counts [G64, DEV]; the Quest 3 patch's specularity looks "less like cardboard" [G66,
  PRESS] (all PR #131).
- **Not found:** no primary technique detail. The GDC 2024 session page names only the presenter and
  topic [V47, FACT-DOC]; Meta Connect 2024's session page describes UE tips in general terms
  [V48, FACT-DOC].
- **ZIPTIDE takes:** specular response is what separates "real material" from "cardboard" on Quest.

### 2.7 Lone Echo (Ready At Dawn, Rift, 2017)
- **Scale as presence.** Art director Nathan Phail-Liff on the "awe-inspiring backdrop that allows
  for an immersive sense of presence" [V14, DEV]. Meta's retrospective singles out Saturn outside the
  station and says the game "does scale like few other VR games" [V13, PRESS].
- **Lived-in surfaces:** the station "feels lived in, scuffed and scratched", with toy dinosaurs and
  sticky notes, and machinery that "thunks into place" [V13, PRESS].
- **Fidelity under performance targets** was the subject of a GDC 2018 art talk [V15, G77]; the
  slides were not readable here.
- **ZIPTIDE takes:** for space travel, a huge body seen through a frame (window, hull opening) plus
  scuffed human objects close by is the cheapest form of awe.

### 2.8 Alien: Isolation (Creative Assembly, 2014)
- **Fidelity to a real production design.** The team deconstructed the 1979 film so that new content
  "would still look and feel as though it were from the film" (Al Hope) [V16, DEV], working from
  about three terabytes of blueprints, continuity Polaroids and set photos [V17, DEV].
- **Lo-fi physical technology.** Computers are deliberately "slow, clunky"; the motion tracker is a
  physical object, not "a magical device masquerading as standard video game radar"; footage was run
  through VHS to degrade it [V16, DEV].
- **ZIPTIDE takes:** Tideborn tech should look like working-class hardware with a consistent
  manufacturing logic, and the wrist scanner should be an object, not a HUD. This matches the art plan's
  "tool-built / field-repaired" pillar (`ART_DIRECTION_MASTER_PLAN.md`).

### 2.9 Dishonored and Dishonored 2 (Arkane)
- **Painterly materials to avoid noise.** Environment artist Yannick Gombart: "We work very hard to
  imbed a painterly look into the art to avoid noise"; tiling textures focus on medium-sized details,
  because small ones lose the look; "Some parts need to be noisy and contrast with other parts very
  calm"; wear goes where "someone using your asset" would damage it; grey diffuse plus mask plus
  engine colour gives variation [V18, DEV].
- **Real dimensions rule the fantasy.** Art director Sébastien Mitton: "We have doors that are two
  metres, we can't do it taller", which capped the Clockwork Soldier's height; Karnaca's rooftops were
  made flat and usable [V19, DEV].
- **ZIPTIDE takes:** calm-versus-busy hierarchy, wear by use, and a metric scale rule that every kit
  obeys.

### 2.10 BioShock (Irrational / 2K Boston, 2007)
- **Real-world reference.** Ken Levine photographed "every lighting fixture, door knob, and Diego
  Rivera mural" at Rockefeller Center (Jon Chey) [V20, DEV].
- **Function first:** every space began from its job in Rapture [E7, DEV] (PR #131). Irrational's lead
  artist on the later game: "the last thing we want is geometry for geometry's sake" [V22, DEV].
- **A signature effect with dedicated people.** Water had its own FX artist and graphics programmer
  [V21, PRESS].
- **ZIPTIDE takes:** one signature surface per world (W001 toxic water, W002 wet ancient stone) gets
  dedicated attention; everything else is reference-driven and functional.

### 2.11 Prey (Arkane Austin, 2017)
- **Eras layered in materials.** 1960s areas in boxy brushed aluminium, TranStar's "Neo Deco" in real
  wood and leather, the core in quilted insulation and gold foil; "layer this all together, it really
  starts to paint a picture of a world in contrast" (Jessie Boyer) [V24, DEV].
- **A small kit, used well.** "We only had a few wall sets to build the entire station": four
  modular sets (Executive, Lab, Industrial, Exterior). Lighting "gets blocked in pretty much
  immediately" [V23, DEV].
- **ZIPTIDE takes:** a few kits with era-specific material palettes (Architect stone, Tideborn
  retrofit, today's patches) give more history than many kits.

### 2.12 Dead Space (Visceral 2008; Motive remake 2023)
- **Geometry designed for light.** Art director Ian Milham on the ribbed suit: "a serrated texture
  like that gives a lot for the light to play around on" and "gave the shadows a lot to do" [V25, DEV].
- **Off-kilter lighting as identity.** Every space on the Ishimura "from the paneling to the lighting,
  is designed to be a little off, a little dangerous-looking" (Catherine Stewart); "busy, it's dark,
  shapes are everywhere" (Roy Tuazon) [V26, DEV].
- **The remake's investment went into lighting.** "Lighting is probably one of the big ones. We have
  a lot of local dynamic lights" plus higher-fidelity volumetrics (David Robillard) [V27, DEV]; the
  art pillars were Horror, Immersion and "A Lived in World", with updated light fixtures and
  volumetric fog [V28, DEV]. One seamless ship, no camera cuts [V26, V27].
- **ZIPTIDE takes:** ribs, clamps and panel seams give a baked scene something to do when a hand
  light passes over them (W002); fixtures should be modelled objects that justify where light comes from.

### 2.13 Nintendo Switch: art-led ports and originals
- **The Witcher 3 (Saber / CD Projekt Red):** kept "all the effects including the rendering effects";
  cut instead character draw distance (about 20%), shadow cascades and texture size, inside 3.5 GB
  [V29, DEV]. *Cut what is far and repeated; keep what defines the look.*
- **Doom / Wolfenstein II (Panic Button):** for one camera angle that was too heavy, they added a large
  building to block the view; loads hidden in elevators and narrow passages; shaders, lighting and
  particles improved after feature parity [V30, DEV]. *Layout is a rendering tool.*
- **Breath of the Wild (Nintendo):** art director Satoru Takizawa wanted "an information-dense, mature
  art style" that guarantees playability "including visibility" [V32, DEV via PRESS]; a
  "cell-drawn yet detailed look" balancing playability and realism [V33, PRESS]. *Stylisation that
  reads at low resolution.*
- **Metroid Prime Remastered (Retro):** new light sources and glowing natural features were the
  remaster's defining upgrade, at 900p docked and 60 fps [V31, PRESS].
- **Not covered:** Xenoblade Chronicles and Tears of the Kingdom had no primary art-tech source reached
  in this session.

---

## 3. The cross-cutting principles

### 3.1 Composition
- **Evidence.** Players control the camera, so compose with layout: limit the directions a player can
  approach from, then light for those views [V38, DEV]. Panic Button placed a building to block an
  expensive view [V30, DEV]. Arkham Shadow lit the path and arenas [G67]. Don Carson's theme-park
  rules (answer *where am I?* fast, best dressing at destinations) are in PR #131 [E4].
- **For ZIPTIDE [REC].** Every arrival point (berth, Dispatch plaza, the canal bend, the relay yard;
  the W002 shaft mouth, pump floor, nest cavern, control room) gets a **frame–subject–landmark**
  composition: a near frame (arch, crane leg, pipe run), a lit mid-ground subject (the job), and a far
  landmark (the leaning tower, the giant planet, the surface light-shaft). The frame doubles as an
  occluder. This never touches the camera: it is built into where the path enters a space, which
  respects the freedom contract (`FORGE_V_LIVING_STAGE.md` §0).

### 3.2 Material hierarchy
- **Evidence.** Calm versus noisy [V18]; emphasise what matters, simplify the rest [V10]; Prey's
  materials signal wealth and era [V24]; Asgard's Wrath 2 improved specularity, not just texture
  size [G66].
- **For ZIPTIDE [REC].** Three tiers per view:
  - **Hero (about 10% of a frame):** wet metal, brass, glass, emissive glyphs, the job object. Full
    probe specular, detail normals if within reach, the highest texel density.
  - **Working (about 30%):** worn concrete, painted steel, corrugated patch. Trim-sheet based, vertex
    weathering.
  - **Calm (the rest):** low-contrast, mostly rough, little specular, large flat value fields where the
    eye rests.
  The percentages are a starting heuristic [INF], to be tested with the squint test (§5.3).

### 3.3 Lighting
- **Evidence.** One key light ("Less is more", "The key light is master") [V37, DEV]; rank exits by
  importance and "Don't light everything the same" [V38, DEV]; Valve's baked fill plus indexed key
  [V4]; Quest's lighting gap [V11]; Metroid Prime Remastered [V31]. Bake on Quest [G18, G21–G23]
  (PR #131).
- **For ZIPTIDE [REC].** Per space: one named key (sun-from-haze, a lantern cluster, the relay
  strobe, the W002 light-shaft or the headlamp), fills baked at low intensity with flattened
  specular, and the path one step brighter than its surroundings. The W001 lantern route
  (`living_world/04` §5) becomes the lighting hierarchy, not only dressing.

### 3.4 Microdetail, and why Quest 3S changes the rule
- **Evidence.** The Quest 3S display is 1832×1920 per eye through Fresnel lenses at **about 20 pixels
  per degree** [V46, FACT-DOC]. Its default eye buffer is 1680×1760 [G4] (PR #131). Arkane found small
  details in tiling textures lost the look and focused on medium ones [V18].
- **Inference.** At ~20 PPD one pixel covers about 0.05°, which is roughly 0.9 mm at 1 m and 4.4 mm at
  5 m. Detail finer than a few pixels turns into shimmer or mush, not richness [INF from V46's PPD].
- **For ZIPTIDE [REC].** Put detail into **shape and value at the 2–20 cm scale** (bevels, panel
  seams, bolts big enough to read, chipped paint bands) rather than into fine noise. Fine detail only
  goes on things within arm's reach: hands, tools, controls, rails.

### 3.5 Contact shadows and grounding
- **Evidence.** Ray-traced shadows and reflections raised presence questionnaire scores and skin
  conductance in an immersive pit room [V41, STUDY]. Polygon count plus texture resolution at five
  times higher raised presence and fear responses [V42, STUDY]. Light (non-photorealistic) cast shadows
  helped ground-contact judgements more in AR than in VR (VR 83% vs 81%) [V40, STUDY]: in VR the
  shadow's presence matters more than its exact darkness [INF]. Locally darker means deeper ("dark is
  deep"), which is what ambient occlusion encodes [V45, STUDY].
- **For ZIPTIDE [REC].** Every placed object gets one of: a baked AO footprint in the lightmap, a
  vertex-AO darkening on its base, or a blob shadow if it moves. Characters and creatures get a blob
  plus the one real-time shadow where budget allows. A floating crate is a bug, and the level-quality
  checklist should say so.

### 3.6 Edge treatment
- **Evidence.** Bevels make worlds "look expensive", catch Fresnel and help players read contours
  [V34]. Insomniac's Ultimate Trim built standard trims, including edge strips, into one atlas to
  speed production, save memory and help performance [V35, DEV]. Dead Space's ribs [V25].
- **For ZIPTIDE [REC].** Three-tier edge rule:
  1. Within reach (rails, crates, consoles, the ship cockpit, tools): **real chamfers** of 0.5–2 cm
     with weighted or face-weighted normals so the flat faces stay flat and the edge carries the
     highlight.
  2. Mid-distance kit: **bevel strips from the trim sheet**, a normal-mapped highlight along the edge.
  3. Far: nothing; silhouette only.
  AI-generated meshes (Tripo and similar) should get an edge pass before import, because a generated
  mesh's edges are whatever the generator produced, not a deliberate chamfer [INF, not tested here].

### 3.7 Surface transitions
- **Evidence.** Naughty Dog's single wetness function (wetness and porosity masks, darkening toward a
  squared albedo, flat puddle normals above ~98% wetness) and vertex-colour driven morphs [V36, DEV].
  Doom's decals are applied in the forward pass from an atlas [V39, PRESS]. Repeated decals lose impact
  [E5, E16] (PR #131).
- **For ZIPTIDE [REC].** Every place two materials meet gets a transition, never a hard line: a grime
  band where wall meets floor (vertex colour green), a tide line on canal walls (blue), rust runs under
  every bolt line (a mesh decal), moss or mineral crust at W002 wall bases. `living_world/03` §8 has
  the vertex-colour shader; this adds the **seam rule**: no junction ships without a band.

### 3.8 Visual density
- **Evidence.** Dense interiors, spartan exteriors [G67]; lived-in personal objects [V13]; three time
  layers and the Work Order [`living_world/04` §2]; "density of interactions" [V3].
- **For ZIPTIDE [REC].** Density is measured per metre of path at hand height, not per square metre
  of level. The place the player is standing should hold more than the place they see.

### 3.9 Architectural credibility
- **Evidence.** Function first [E7, V22]; real door heights [V19]; real-world reference [V16, V17,
  V20]; era layering [V24]; Dead Space's ship as a character [V26].
- **For ZIPTIDE [REC].** Each kit gets a short "construction logic" note (what holds it up, where
  water drains, where cables run, how it was repaired). Functionless greebles are already a FAIL
  condition in `ART_DIRECTION_MASTER_PLAN.md`; the construction note is how an agent avoids them.

### 3.10 Scale
- **Evidence.** In VR, people judge distance partly from their eye height: moving virtual eye height
  by ±50 cm changed estimates of 4–6 m targets from 5.23 m to 3.17 m [V44, STUDY]. Lone Echo's Saturn
  [V13, V14]; objects at life size in VR land harder [V3]. Anything meant to read 100–500 m away must
  be geometry or an impostor [G25] (PR #131).
- **For ZIPTIDE [REC].** (a) Camera eye height must match the player's real height in standing and
  seated modes; never offset it for drama. (b) Put a known-size object (a door, a person, a crate, a
  lantern) beside every big thing. (c) Big things should be partly hidden (by haze, by a frame) so the
  mind completes them.

### 3.11 Atmosphere
- **Evidence.** In VR, grey fog made people **overestimate** egocentric distance, by up to about 25%
  at 35–45 m in one experiment, more with denser fog [V43, STUDY]. Fog in the material, not as a
  full-screen pass [G16] (PR #131).
- **For ZIPTIDE [REC].** Fog is a **scale amplifier**, not only a draw-distance hider: tune density so
  the leaning tower and the gate pillars sit in haze, and the W002 cavern's far wall dissolves. Never
  fog the near 10 m, where stereo depth already works.

### 3.12 Environmental motion
- **Evidence.** Vertex-colour wind morphs and distance-triggered morphs [V36, DEV]; plants and liquids
  react [V2]; machinery that "thunks into place" [V13]; shared-draw vertex morphs on Quest [G63]
  (PR #131).
- **For ZIPTIDE [REC].** The **three-depth motion rule**: every major view has something moving near
  (drip, steam, a swinging cable), mid (laundry, a crane, a drone) and far (cloud bands, the giant's
  slow rotation, blinking tower lights). Motion is vertex animation or UV scroll, never physics.

---

## 4. What reads as cheap: the tells

Each tell is something a player notices without knowing why. Most are cheap to fix. [INF] unless
cited.

| # | Tell | Why it reads cheap | Fix (rank in §5) |
|---|---|---|---|
| 1 | **Flat, even lighting**: every surface the same brightness, no dominant direction | No key light, so no mood and no path [V37, V38] | One key per space, baked fill (2, 1) |
| 2 | **Floating objects**: no contact darkening under crates, feet, drones | Breaks weight and contact [V40, V41, V45] | Baked AO footprint, blob shadow (3) |
| 3 | **Razor or lumpy edges**: perfectly sharp box edges, or AI-mesh mush | Real edges catch light [V34, V25] | Chamfers, weighted normals, trim bevels (7, 11) |
| 4 | **Hard material seams**: wall meets floor with a clean line | Real junctions collect dirt and water | Seam bands, decals (8, 17) |
| 5 | **Uniform roughness**: everything equally matte or equally shiny | No material identity ("cardboard") [G66] | Material tiers, probe specular (12, 4) |
| 6 | **Glowing crevices**: reflections inside corners that should be dark | Probe reflection ignores occlusion | Specular occlusion from baked AO (4) [V39] |
| 7 | **Visible tiling**: the same texture repeating in a grid | Repetition is noticed faster than variation [E5] | Vertex variation, decals, rotation (8, 17) [V18] |
| 8 | **Wrong scale**: doors too tall, rails too low, stairs steep | VR reads scale through the body [V44, V19] | Metric scale lint (14) |
| 9 | **Functionless greebles** | Says "decoration", not "machine" [V22] | Construction logic note (33) |
| 10 | **Sparkle and shimmer** on rust, grates and thin rails | Specular aliasing at ~20 PPD [V46, G55] | Specular AA, medium-scale detail (20, 19) |
| 11 | **Dead world**: nothing moves | No life [V2, V13] | Three-depth motion (16) |
| 12 | **Painted-on distance**: a skybox city with no parallax | Sky reads at infinity [G25] | Impostor bands, far mesh (28, 41) |
| 13 | **Everything clean or everything filthy** | No story, no contrast [V24] | Era-layered palettes, calm areas (31, 12) |
| 14 | **Pure black or pure white albedo** | Crushes or blows out under baked light | Albedo value lint (49) |
| 15 | **Overlit darkness**: the scary area isn't dark because the readability fix flattened it | Loses tension [V7] | Dark with a hero light (22) |
| 16 | **Detail that doesn't match the hand**: a high-detail world and a low-detail glove | The hand is the most-seen object [V10] | Hero hands and tools (21) |
| 17 | **Grabbable-looking things that aren't** | Breaks trust [V10] | Dressing rule (36) |
| 18 | **Pop-in** at LOD switches | Says "engine" | Hide in fog, freeze on rides (47) [G78] |

---

## 5. THE RANKED 50

### 5.1 How to read the table
- **Prerequisite (rank 0, not counted).** `living_world/03` §2's configuration (Vulkan, multiview,
  no intermediate textures, MSAA, foveation, mipmaps and anisotropic filtering, ASTC) comes first:
  it frees the frame time that this list spends. Those items are not repeated here.
- **Ranking** is perceived production value divided by combined development and runtime cost, judged
  per item [INF]. Value is weighted toward what a first-time player sees in the first ten minutes in
  W001 and the first descent in W002.
- **Dev cost** (people-time for Terry plus agents) and **runtime cost** (Quest 3S frame and memory) are
  L/M/H [INF], with reasons grouped in §5.2. No ZIPTIDE cost was measured; §5.3 says how.
- **Where:** W001 = Toxic City, W002 = Dry Cistern, Ship = the Scrapper and space travel, All = every
  world.
- **LW?** = whether PR #131 already covers it. "New" means not in `living_world/`.

| Rank | Improvement | What the player perceives | Evidence | Dev | Runtime | Where | Dependency | LW? |
|---|---|---|---|---|---|---|---|---|
| 1 | **Bake the lighting** in the W001/W002 scene patchers: lightmaps for static kit, Light Probe Groups along the route, Subtractive or Baked mode | Soft bounce, dark corners, light that "belongs"; the whole scene stops looking like a level editor | V4, V5, G18, G21–G23, G33 | M (patcher support, UV2, bake step) | **Lowers** cost vs real-time lights | All | Static flags and lightmap UVs on kits | Extends 03 §3 (repo has no bake yet) |
| 2 | **One key light per space**; fills baked low with flattened specular; remove competing lights | Mood, direction, a clear "this is the place" | V37, V38, V4 | L | L (fewer lights) | All | 1 | New |
| 3 | **Grounding everywhere**: baked AO footprints, vertex AO at bases, blob shadows on movers | Weight; nothing floats | V40, V41, V45, G16 | L | L | All | 1 | Extends 03 §5.2 |
| 4 | **Probe specular done right**: box-projected probes at head height, one per mesh, multiplied by baked AO (specular occlusion) | Wet steel, brass and glass read as real materials; no glowing crevices | V4, V5, V39, G59, G66 | L | L–M (probe memory, one sample) | All | 1 | Extends 03 §4 |
| 5 | **Fog as scale amplifier**: height + distance fog in material, tuned so landmarks sit in haze | The city feels huge; the cistern feels bottomless | V43, G16, G59 | L | L | W001, W002, Ship | 03 §8 fog function | Extends 03 §5.2 |
| 6 | **Light the path**: critical route one step brighter, exits ranked by importance, key objects with subtle light | Players know where to go without markers; feels authored | V38, G67, V1 | L | L | All | 2 | Extends 04 §5 (lantern route) |
| 7 | **Chamfer near-field edges** (0.5–2 cm) with weighted normals on everything within reach | Edges catch light; props look machined, not boxy | V34, V25 | M (kit rework, Tripo edge pass) | L (few extra verts) | All, Ship first | Kit audit | New |
| 8 | **Seam rule**: vertex-colour grime band at every wall/floor junction, tide lines, crust at W002 wall bases | Places look settled and old, not placed | V36, V18, E5 | L–M | L | All | 03 §8 vertex shader | Extends 03 §8 |
| 9 | **Wear by use**: polish on handrails, step nosings, door pulls, levers; chips on corners people hit | A history of hands; the world is used | V18 | L | L (texture or vertex mask) | All | 7, 8 | New |
| 10 | **Emissive practicals with hierarchy**: lanterns, screens and signs in 2–3 warmths; the relay strobe the only red | Night life, wayfinding and depth for almost nothing | G22, V31, `CITY_VISUAL_SPEC` §2–3 | L | L | W001, Ship | 2 | Extends 03 §5.4 |
| 11 | **Trim sheet per kit with bevel strips** (Ultimate Trim layout) | Consistent detail and texel density across a kit | V34, V35, G53 | M | **Lowers** (fewer materials, better batching) | All | Kit list | Extends 03 §4 |
| 12 | **Material tiers**: hero ~10%, working ~30%, calm rest; albedo, roughness and specular ranges per tier | The eye knows where to look; nothing is "cardboard" | V18, V10, V24, G66 | L (rules + lint) | L | All | 4 | New |
| 13 | **Frame–subject–landmark composition** at every arrival point; frames double as occluders | Postcard moments without taking the camera | V38, V30, V9, E4 | L | **Lowers** (occlusion) | All | Layout | New |
| 14 | **Metric scale lint**: doors 2.0–2.2 m, rails 1.0–1.1 m, steps ~17–18 cm, eye height from the player | The body believes the space | V19, V44, E7 | L (Editor check) | none | All | Patcher data | New |
| 15 | **Scale anchors**: a known-size object beside every big thing | Giant things read as giant | V44, V13, V3 | L | L | W001 tower, Ship, W002 shaft | 14 | New |
| 16 | **Three-depth motion rule**: near, mid, far movement in every major view | The world is alive | V36, V2, V13, G63 | L–M | L | All | Vertex-anim shader | Extends 03 §5.4 |
| 17 | **Mesh decals at seams and on repeated kit** (leaks, rust runs, chalk, stencils) | No tiling; each place is specific | V39, G38, E5, E16 | L–M | L (few overdraw layers) | All | 11 | Extends 03 §4 |
| 18 | **Wetness function** (porosity darkening, roughness drop, flat puddles) driven by vertex colour | Rain-slick quays, dripping cistern walls | V36 | L | L | W001, W002 | 8 | Extends 03 §8 |
| 19 | **Medium-scale detail rule** (2–20 cm features; fine detail only within reach) | Crisp, readable surfaces instead of mush | V46, V18 | L (art rule) | L | All | none | New |
| 20 | **Specular anti-aliasing** in the hero shader; roughness floor on thin geometry | No sparkle on grates, rails and rust | G55, V46 | L | L | All | 4 | In 03 §4 |
| 21 | **Hero hands and held tools**: Lit shader, top texel density, chamfers, wear | The most-seen objects feel premium | V10, G73, 03 §4 | M | L–M | All | 7, 9 | Extends 03 §4 |
| 22 | **W002 darkness with one hero light**: headlamp or hand light as a per-pixel spot with shadow; everything else baked dark | Real tension and wonder in the dark | V3, V4, V7, V25 | M | M (one shadowed light) | W002 | 1 | New |
| 23 | **One real-time shadow** from the key on hands, tools, characters and creatures (Subtractive) | Presence; "that drone is really there" | G68, V41, G33 | M | M–H (first thing to cut) | W001, Ship | 1 | Extends 03 §3 |
| 24 | **Diegetic light readouts**: charge and ammo as light on the Arc Caster, taser and scanner; spent items go dark | Tools feel designed; information without HUD | V1, V16 | L | L | All | none | New |
| 25 | **Interior mapping tied to world state**: lit-to-dark room ratio follows the relay | Windows tell the outage story; scale and life | G50, `ZiptideInteriorMapping.shader` | L | L | W001 | Existing shader | In 03 §5.3, **already in repo** |
| 26 | **Colour script**: warm interiors against cool canals; toxic green against rust and amber; saturation kept for depth | Depth and identity; not "muddy" | G73, `CITY_VISUAL_SPEC` §2 | L | none | All | 2 | Extends 03 §4 |
| 27 | **Lightmap density in reach zones**: high texels where the player walks, scaled down on roofs and far faces | Sharp shadows where you look, at no memory cost | V4, G42 | L | **Lowers** memory | All | 1 | Extends 03 §3 |
| 28 | **Layered skyline and impostor bands** | Vast city depth | G51, `CITY_VISUAL_SPEC` §2 | M | L | W001 | 5 | In 03 §5.3 |
| 29 | **Glass that reads as glass**: probe reflection, Fresnel, a grime mask and a modelled frame; opaque backing where possible | Tower lobbies, cockpit canopy and gauges look premium | V8, V5, G59 | L | M (transparency) | W001, Ship | 4 | New |
| 30 | **Rim separation**: a baked back-light or emissive Fresnel rim on drones, swarm and NPCs against dark backdrops | Readable silhouettes, especially at night and in W002 | V38 | L | L | W001, W002 | 2 | New |
| 31 | **Era-layered material palettes**: Architect stone (pale, glyph relief), Tideborn retrofit (riveted, painted), today (tarps, tape, rust) | Deep time without words | V24, 04 §2 | L | none | W001, W002 | 11 | Extends 04 §2 |
| 32 | **Surfaces that give light something to do**: ribs, clamps, louvres, panel seams where lights move | Moving light looks rich | V25 | L | L | Ship, W002, drones | 22 | New |
| 33 | **Construction logic note per kit**; reference photos; no functionless greebles | Machines look like they work | V20, V22, V16, V17 | L | none | All | Art plan rule | New |
| 34 | **Dense rooms, spartan vistas**: density budget per zone, highest in small interiors | Rich where it counts, fast everywhere | G67, G65 | L | **Lowers** | All | 13 | In 03 §5.3 |
| 35 | **Lived-in personal objects** in every working space | People live here | V13, V26, 04 §2 | L | L | All | 04 Work Order | In 04 §2 |
| 36 | **Grabbable means grabbable**: dressing that looks loose is loose or is clearly fixed | Trust in the world | V10, V3 | M | L–M (physics count) | All | Interaction lane | New |
| 37 | **W002 surface light-shaft** as an additive cone with dust and near fade | The cistern's landmark and its one sky | G57, G54, W002 README §4 | L | M (overdraw) | W002 | 5 | Extends 03 §5.4 |
| 38 | **Steam and vapour plumes**: a few soft cards, slow scroll, near fade | Machinery breathes | G57, G24 | L | M (overdraw) | W001, W002 | 16 | Extends 03 §5.4 |
| 39 | **Sparse motes** in shafts and lamp beams | Air you can see | G57 | L | M | W002, W001 interiors | 37 | Extends 03 §5.4 |
| 40 | **Scrapper cockpit as a hero interior**: dense, layered, readable controls, scuffed and personal | "My ship" feels expensive every trip | `CITY_VISUAL_SPEC` §6, V13, G67 | M | M | Ship | 7, 21 | New |
| 41 | **Space vistas as far meshes**: a giant body with a lit rim and parallax star layers, seen through a frame | Awe in transit | V13, V14, G25, G63 | M | L | Ship | 5 | Extends 03 §5.2 |
| 42 | **In-shader grade and tonemap** (no post) | A consistent filmic look | G16, 03 §8 | L | L | All | none | In 03 §8 |
| 43 | **Opaque toxic water shader** | W001's signature surface | 03 §5.1 | L | L | W001 | 4 | In 03 §5.1 |
| 44 | **Occluder-led layout**: S-bends, high walls, turns that cut sightlines | Intimate spaces; cheaper frames | V30, G40 | L | **Lowers** | W001 alleys, W002 tunnels | 13 | New |
| 45 | **Detail normals only within reach** | Close-up richness on rails and controls | 03 §4 | L | L | All | 19 | In 03 §4 |
| 46 | **Billboard halos** around lanterns and lamps (fake bloom) | Glow and atmosphere without post | G16 | L | L–M | W001, W002 | 10 | Mentioned in 03 (G16) |
| 47 | **Hide LOD switches** in fog; freeze LOD on zipline and skiff rides | No pop-in | G78, G51 | L | **Lowers** | W001 | 5, 28 | In 03 §5.3 |
| 48 | **Readable signage at hand height**: numbered doors, glyph stencils, posters | Specific places, worth reading | G67, `CITY_VISUAL_SPEC` §4 | L | L | W001 | 17 | In 04 |
| 49 | **Albedo and value lint**: no near-black or near-white albedo; values per material tier | Lighting behaves; nothing crushes or blows out | [INF] | L (Editor check) | none | All | 12 | New |
| 50 | **Higher render scale or dynamic resolution**, paid for by the savings from 1, 11, 13, 27, 34, 44 | Sharpness | G4, G5, G76 | L | H (paid from savings) | All | Profiling | In 03 §9 (#12) |

### 5.2 Why the costs are what they are [INF]
- **Baking (1, 27):** lightmaps cost memory and bake time, but replace real-time light work per pixel,
  so runtime cost drops [G18, G42]. Dev is M because the patchers rebuild scenes from data and need a
  bake step and lightmap UVs.
- **Shader-math items (4, 5, 8, 9, 18, 20, 24, 30):** one to three extra texture samples or a few ALU
  instructions in shaders that are already running. Quest GPU cost is dominated by per-pixel work
  [03 §6], so these are L but not zero.
- **Geometry items (7, 15, 32):** chamfers add a few vertices per edge; with ~1.0M visible triangle
  budgets [03 §6] this is small unless applied to far kit.
- **Overdraw items (29, 37, 38, 39, 46):** every transparent layer is paid per pixel; few, small and
  faded near the camera.
- **Shadow items (22, 23):** a shadow map pass re-draws casters [G16]; one light, one cascade, few
  casters.
- **Layout and rule items (2, 12, 13, 14, 19, 33, 34, 44, 49):** cost design time only, and several
  save frame time.

### 5.3 How to verify on a Quest 3S
Nothing above is measured for ZIPTIDE. To measure:
- **Frame cost:** OVR Metrics Tool overlay (GPU and CPU frame time, GPU level) on a fixed camera path
  through W001 (berth → plaza → canal → relay yard) and W002 (shaft → pump floor → nest → control),
  three runs per variant, toggling one item at a time (A/B scene toggles). Log as
  `ZIPTIDE: PERF item=<rank> variant=<on|off> gpu_ms=<..> cpu_ms=<..> route=<W001|W002>`.
- **Per-draw detail:** RenderDoc for Oculus or Meta Quest Developer Hub GPU profiling on one frame
  from each arrival point; check shader instruction counts for items 4, 8, 18.
- **Memory:** `adb shell dumpsys meminfo <package>` before and after baking (lightmaps, probes);
  the Quest 3S has 8 GB in total [V46].
- **Perception checks (no cost, high value):**
  - *Squint test:* screenshot each arrival point from the headset, blur it heavily; the key, the
    path and the landmark should still read. Fails = rank 2, 6, 13 not met.
  - *Grey-world test:* render with all albedo set to mid-grey; the space must still have a clear
    key light and contact darkening. Fails = 1, 2, 3.
  - *Float test:* walk the route looking at every base and foot; any object without darkening
    beneath it is logged as `ZIPTIDE: ART tell=floating object=<id>`.
  - *First-look test:* a player who has never seen the level says, within 15 seconds of arriving,
    where they are going (Carson's rule [E4]).
  These fit Game Forge V2's evidence split (engineering vs visual evidence) as visual evidence.

---

## 6. Before and after: the top 10 in words

Written as what a player would notice. "Before" describes a typical unbaked graybox-to-kit state
[INF from the repo grep in §1]; it is not a capture of the current build.

### 6.1 Toxic City (W001)

| Rank | Before | After |
|---|---|---|
| 1 Bake | The berth and quay are lit by one flat sun and ambient; crates, bollards and the dockmaster's shack all have the same brightness on every side. | Amber haze light rakes the quay; the shack's eaves throw soft shade; the underside of the footbridge is genuinely dark; bounced green from the canal tints the lower walls. |
| 2 One key | Lantern points, a sun, and spot lights all compete; the plaza looks evenly lit and empty. | The low amber horizon is the key; lanterns are the warm fill; the relay strobe is the one red. The plaza has a direction: light comes from the sea. |
| 3 Grounding | Crates, drones and the moored Scrapper look pasted on; the skiff seems to hover on the sludge. | Every crate sits in its own dark footprint; the bollards have contact rings; a soft dark blob moves under each drone; the Scrapper's hull darkens where it meets the water. |
| 4 Probe specular | Wet rust and steel look like painted cardboard; the dockmaster's window is a flat grey plane. | Quay stones and rails shine with the sky's amber; the window shows a soft reflected skyline; reflections fade out inside corners and under the shack. |
| 5 Fog as scale | The leaning tower is sharp and close; the gate pillars are clearly cut out against the sky. | The tower recedes into green haze above the rooftops and feels several times taller; the pillars are pale shapes on the horizon. |
| 6 Light the path | The player needs a marker to find Dispatch. | The lantern line steps up in brightness toward Dispatch; the job board has its own small light; side alleys stay a shade darker. |
| 7 Chamfers | The quay rail and crates have knife edges, or lumpy AI-mesh edges. | A thin highlight runs along every rail and crate edge as the player moves; the props look manufactured. |
| 8 Seam rule | Tenement walls meet the walkway on a clean line. | A dark wet band runs along every wall base; three tide lines mark the canal walls; rust runs streak down from each bolt row. |
| 9 Wear by use | The zipline post and the dockmaster's stamp handle look new. | The zipline grip is polished bright where hands go; the walkway step nosings are worn pale; the crane cab lever is shiny at the top. |
| 10 Practicals | Windows and lanterns are uniform yellow squares. | Lanterns in two or three warmths, screens a cold cyan, the relay red; up-tier windows lit, low-city windows mostly dark until the relay works. |

### 6.2 Dry Cistern (W002)

| Rank | Before | After |
|---|---|---|
| 1 Bake | The cavern is a uniform dark blue; walls, floor and pumps are the same murk. | The only baked light is the surface shaft and the phosphor veins; bounce from the shaft paints a pale pool on the shaft floor; everything else falls into true dark. |
| 2 One key | Point lights placed for visibility flatten the cave and kill the dread. | The surface light-shaft is the key on the descent; on the pump floor, the player's headlamp becomes the key; fills are baked faintly from the phosphor veins. |
| 3 Grounding | Ore nodes and swarm nests float on the floor. | Ore nodes sit in dark contact rings; nest mounds have AO hollows; swarm creatures carry small blob shadows that read in the headlamp. |
| 4 Probe specular | Wet stone looks dusty-matte. | Wet stone catches the headlamp and the shaft light; drips and puddles shine; Architect stone stays drier and paler than the Tideborn pipework. |
| 5 Fog as scale | The far side of the cavern is a visible wall. | The cavern's far side dissolves into near-black haze; the shaft's top disappears upward, so the descent feels deep. |
| 6 Light the path | Players get lost between the shaft and the pump floor. | Phosphor veins brighten along the walkable ledge; the pump-floor entrance has a faint, old work-lamp; dead ends stay unlit. |
| 7 Chamfers | Pumps, gantries and the ore-bucket conveyor are boxy. | Riveted edges catch the headlamp in moving highlights; the conveyor buckets read as heavy formed steel. |
| 8 Seam rule | Stone walls meet the floor with no transition. | Mineral crust and damp darken every wall base; the Tideborn concrete meets the older stonework along a visible, weeping seam. |
| 9 Wear by use | Gantry rails and ladders look unused. | Ladder rungs are polished where boots and hands land; the pump-control panel's switches are worn bright; the bore rig's controls are scuffed. |
| 10 Practicals | Machinery is dark until switched on, then floods the cave with light. | Restarting the pumps brings small emissive status lamps on, one by one, along the pipe run; the control room's screens glow cold; the glyph-plate shows faint emissive relief (look only, nothing explained). |

---

## 7. Open questions for Terry
1. **Bake pipeline (rank 1).** The scene patchers build scenes from data; baking needs a bake step,
   lightmap UVs and probe placement. Is that a PC-session lane task (Unity editor owner), and does it
   run as part of the patcher or after it?
2. **Real-time shadow (rank 23).** One Subtractive key shadow, or blob shadows only until the
   performance budget is updated (PR #131 open decision)?
3. **The giant planet's size in W001.** `W001_ToxicCity/README.md` §5 says a dim banded planet at
   about 12° that grows across Chapter 2; `CITY_VISUAL_SPEC.md` §2a's approved reference has the
   giant filling half the sky at "size class MAX". These disagree. Ranks 5, 15 and 41 depend on which
   one is canon.
4. **Edge pass for AI meshes (rank 7).** Add a chamfer and weighted-normal check to the Blender export
   report (PR #124 family)?

---

## 8. Not verified this session
- Half-Life: Alyx developer commentary text and Digital Foundry's Alyx review (site blocked).
- The rendering half of Camouflaj's GDC 2025 talk.
- Primary technique detail for Asgard's Wrath 2 and Metro Awakening on Quest.
- Lone Echo's GDC 2018 art slides.
- Xenoblade Chronicles and Tears of the Kingdom art-tech sources.
- Dead Space 2008's no-HUD design: widely described, but no primary source was opened here.
