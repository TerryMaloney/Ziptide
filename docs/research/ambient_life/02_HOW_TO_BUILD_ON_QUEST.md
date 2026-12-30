# 02 · How to build ambient life on Quest in Unity

Date: 2026-12-29 (revised the same day after Terry's answers: alien species only, aim dodge, feeding
Easter egg, Hz left to GPT and Claude; see §8.2, §8.3, §13). Target: standalone Quest 3/3S, Unity 6000.2.9f1, URP 17.2, OpenXR 1.15,
Android/IL2CPP/ARM64 (`CLAUDE.md`). Tags: **[M]** official doc or paper, **[T]** developer testimony,
**[I]** my inference or proposal, **[R]** read in this repo. Source numbers (S1 …) point to
`SOURCES.md`.

---

## 0. What the repo already has (read before building anything) [R]

| Piece | Where | What it gives ambient life |
|---|---|---|
| `ScatterField` | `Content/Runtime/City/ScatterField.cs` | Seeded Bridson Poisson-disk scatter, a 0..1 density channel (fed by `TerrainField` climate moisture "so vegetation follows water"), exclusion capsules for pads, routes and POIs, per-kind spacing. Pinned by `ScatterFieldTests`. This is the placement engine; forests and orchards are new *rules* on top of it, not a new system |
| `ForgeFlora` (LeafCard op) | Forge recipe library + `ForgeFloraTests` | Two crossed double-sided quads per leaf, alpha-clip leaf cut, "sway math stays bounded/deterministic/desynced" |
| `EcologyCore` + `EcologyDirector` | `Content/Runtime/Ecology/`, `Gameplay/Runtime/Enemies/` | Species table (carrying capacity, growth, pack size, prey, day and night activity, nests), a census on world load, real-UTC day/night "who is abroad" under a hard active budget, emerge/burrow presentation, deterministic order. Today its roster is combat creatures plus `light_grazer` |
| `AmbienceDirector` | `Gameplay/Runtime/Audio/` | Procedural wind, hum and rumble layers plus drips and chirps, 4 AudioSources total |
| `AmbientMoteAuthor` | `Editor/Patching/` | Up to three mote markers along the authored route; `AmbientMoteVolume` reserves one bounded VfxFactory system each |
| `SwarmerBehavior`, `TetherSwarmBehavior` | `Gameplay/Runtime/Enemies/` | Boid-style offsets around a shared centre (combat); proof the team already thinks in swarm offsets |
| FORGE V LS-4 "Ambient Society" (planned) | `docs/project_art_plan/FORGE_V_LIVING_STAGE.md` §5 | `AmbientLifeDefinition` per world: ≤4 lanes, P3/P4 band only, flock impostors (≤2 crossed cards, ≤12 agents per lane), barges, procession dots, window light-crawl; two update rates only, `far` 2 Hz and `veryfar` 0.5 Hz; position is a function of time; audit `AMBIENT_LANE_OVERBAND`; "a lane that can reach P1 distance is a creature and belongs to the ecology lane" |
| Fidelity bands P0 to P4 | `CINEMATIC_PRESENCE_CONSTITUTION.md` | Every object belongs to one band, which sets its LOD path, update rate and proof artifact. P4 requires "no invisible full-world simulation" |
| CP-7 Runtime Fidelity Director (planned) | `FORGE_IV_CINEMATIC_PRESENCE.md` | "May select LOD, shadow eligibility, animation update frequency, particle density, distant activity, impostors"; must not become a second gameplay or AI owner |
| Budgets | `QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md`; FORGE IV | 72 FPS sustained; draw calls target ≤120, cap 200; visible triangles ≤150k, cap 200k; particle systems ≤4 active, cap 8. FORGE IV: VFX ≤6 live systems, ≤64 particles each, transparent coverage ≤20% sustained |
| Packages | `Packages/packages-lock.json` | Burst, Collections and Mathematics are present (as dependencies). No VFX Graph, no Entities |

**So the gap is the near and middle layer** (3 to 60 m): harmless species that react to the player
and the wind, plus forest and orchard placement rules and one shared wind function.

---

## 1. The frame you are spending [M]

- Meta: interactive apps need at least 72 FPS. That is 13.9 ms per frame; 90 Hz is 11.1 ms. (S1)
- Meta's example ranges per frame, Quest 3/3S: **200 to 300 draw calls** for a busy simulation, 400
  to 600 medium, 700 to 1,000 light; **1.3 to 1.8 million triangles**. Quest 2: 80 to 200 draw calls
  busy, 750k to 1M triangles. Meta notes "animation, skinning, and networking can delay the render
  thread", reducing how many draw calls fit. (S1)
- Meta recommends sharing and instancing meshes, texture arrays and a minimal set of shaders without
  variants, and keeping only POSITION at full precision in vertex data. (S1)
- Meta art direction: alpha-card-heavy trees "can create significant overdraw problems"; keep plants
  static and chunky; limit reactive foliage because it adds dynamic vertices. (S2)
- The repo's budget (target 120 draw calls, 150k triangles) is far below Meta's Quest 3 ranges. That
  mismatch is already an open decision (PR #132 T-list: update the performance budget doc). Ambient
  life should be budgeted inside whatever Terry picks, not argue for a higher one.

---

## 2. Distance tiers and the "life bubble"

### 2.1 Tiers mapped to the project's bands [I]

| Tier | Distance from the head | Band | What runs | Update rate | Render |
|---|---|---|---|---|---|
| **T0 touch** | 0 to 3 m | P1 | Individual agents with a state machine; real reactions (flee, perch, hide) | every frame or 36 Hz | instanced mesh, vertex-animated, LOD0 |
| **T1 near** | 3 to 15 m | P1/P2 | Groups: boids or lead+noise; group-level reactions | 15 to 30 Hz, time-sliced | instanced, vertex-animated, LOD0/1 |
| **T2 mid** | 15 to 60 m | P2/P3 | Paths: position = f(time); no per-agent decisions | 5 to 10 Hz, or shader-only | instanced LOD1, simpler animation |
| **T3 far** | 60 m and beyond | P3/P4 | FORGE V LS-4 lanes | 2 Hz / 0.5 Hz (LS-4's law) | impostor cards, emissive masks |

The distances are starting proposals [I]. They should be set per species (a rust-kite flock reads at 40 m, a
haze-thread cloud not past 10 m) and confirmed in the headset.

### 2.2 Use `CullingGroup` for the switching [M]

Unity's `CullingGroup` takes an array of bounding spheres and reports visibility and a quantised
**distance band** per sphere against one reference point, with callbacks "when an object moves from
being in one band to being in another". Unity's own listed uses include crowds with full objects only
when visible, "switching characters between high-quality and cheap AI or animation by distance", and
"detecting when the player is within 1 m of 10,000 marker points". Bands past the last threshold are
treated as invisible, so set the last threshold to infinity when needed. Visibility uses frustum and
static occlusion only; results arrive during camera culling, so handle them through callbacks. The
sphere array is referenced, not copied, so a job can update positions in place. (S3)

One sphere per **group** (a flock, a school, a perch site, a lamp's drifters), not per agent, keeps the
array small [I].

### 2.3 Rules that stop popping and waste [I]

- **Hysteresis:** switch up a tier at the threshold, down only after 10 to 20% more distance, so a
  player standing on a boundary does not flicker a flock between behaviours.
- **Spawn out of view:** fill T0/T1 slots only where `CullingGroup` says the anchor is not visible,
  or fade in from far tier. Saints & Sinners spawns its walkers "always off-screen" and "almost never
  pops" (testimony relayed in PR #131 sources N44). (T)
- **Recycle behind the player:** pooled agents leave anchors that fall behind and refill anchors ahead.
- **Bubble, not world:** near-tier simulation exists only inside a radius around the head. Everything
  else is a function of time, so nothing simulates unseen. This is the P4 rule ("no invisible
  full-world simulation") applied to all tiers.

---

## 3. Update rates and time-slicing

- **Time-slice groups** [I]: with N near groups, update N/k each frame and integrate with the real
  elapsed time since that group's last update. A 30 Hz group on a 72 Hz frame updates on 5 frames of
  12, spread evenly.
- **Animation stays per-frame on the GPU** [I]: positions can update at 10 to 30 Hz while the vertex
  shader keeps wings and tails moving every frame, so low update rates do not look choppy. Interpolate
  position between the last two updates in the shader or on a cheap per-frame lerp.
- **One owner of rates.** CP-7's Fidelity Director is already planned to pick "animation update
  frequency … distant activity". Ambient life should ask it for a quality level (full, reduced, far
  only, off), not decide on its own, so the frame and thermal state govern everything in one place.
  Unreal's Significance Manager is the same pattern: a central ranking of objects, with each object
  "running complex AI code less frequently" or switching components off by its score; it "does not
  actually improve performance" on its own. (S4) [M]
- **Thermal:** the constitution already says the director "sheds quality gracefully before the OS
  does it crudely". Ambient life is the first thing to shed: it costs gameplay nothing. [R]

---

## 4. Swarm logic: what to use when

### 4.1 Boids (real flocking) [M]

Reynolds (1987) builds a flock from three steering rules per member, using only local neighbours:
**separation** (avoid crowding), **alignment** (match heading) and **cohesion** (move toward the
local centre). (S5) Two findings make it cheaper and more natural:

- **Topological neighbours.** Real starlings interact with "a fixed number of neighbors (six to
  seven)", not everyone within a fixed radius; the interaction depends "on the topological distance"
  (Ballerini et al. 2008). (S6) So cap each member's neighbour list at about 7; cost stays flat as a
  flock gets denser.
- **Zones produce the classic shapes.** Couzin et al. (2002) use zones of repulsion, orientation and
  attraction; changing the orientation zone moves the group between a loose swarm, a rotating
  **torus** (the fish "mill" or bait ball) and parallel travel. (S7) That gives one parameter per
  species for "loose haze threads", "milling bait ball" (W013 blueprint shoals) and "travelling
  school" (W010 tide-ribbons). The science is from Earth animals; the same rules drive alien ones.

Add two steering terms for games [I]: **goal seeking** (toward a habitat anchor, a perch or a path
point) and **avoidance** (player, walls, water surface), the latter as a few raycasts per group, not
per member.

### 4.2 Lead plus noise (fake flocking, the default) [I]

For most ambient groups: one leader point moves along a baked path (or orbit, helix, perch-to-perch
hop). Each member keeps a fixed offset that drifts with smooth noise seeded by its index. No
neighbour search at all. This is deterministic (good for the repo's determinism law, contact sheets
and EditMode tests), costs one path sample per group plus noise per member, and can run entirely in
the vertex shader for T2. `SwarmerBehavior` already works this way for combat. Use it for: rust-kites
in flight, lamp drifters, haze threads, lumen drifts, sludge-skimmer glimpses, gliders, all T2.

### 4.3 When to pay for real boids [I]

Only where the player is inside or right beside the group and the group must part around them and
re-form: a hero school (W013 blueprint shoals, W010 tide-ribbons) and a flock lifting off around the
player (W001 rust-kites at T0). Budget one or two such groups per world.

### 4.4 How to run boids cheaply [M/I]

- **Spatial hash grid:** bucket members by cell (cell size ≈ neighbour radius), search only the 27
  neighbouring cells (3D) or 9 (2D). Unity's Collections package has `NativeParallelMultiHashMap`;
  a published Unity ECS fish-boids project keys members by quantised position and "only calculates
  distances within those groups", running each rule as a job. (S8) [T]
- **Burst jobs:** Burst compiles `IJobParallelFor` code to ARM64 with NEON SIMD (Unity shows a core
  loop "using the Neon instruction set"). Unity gives no mobile speedup figure. (S9) [M] The repo
  already ships Burst, Collections and Mathematics; Entities (ECS) is **not** needed for this.
- **Fixed step:** run boids at 20 to 30 Hz with the shader interpolating; limit turn rate and speed so
  low rates cannot overshoot [I].
- **Size:** compute-shader flocking reaches "over 500k boids" on a desktop GTX 980 Ti (S10) [T]; that
  says nothing about Quest. On Quest, start with ≤150 members per hero group and measure [I].

---

## 5. Rendering paths

### 5.1 Default: one instanced draw per species group [M]

`Graphics.RenderMeshInstanced` draws many copies of one mesh in one call. Facts from Unity's 6000.3
reference (S11):

- Up to 1023 instances per call; by default each instance carries two matrices, so the practical
  limit is **511** unless the shader declares `#pragma instancing_options assumeuniformscaling`.
- It must be called every frame (it renders the current frame only).
- Culling and sorting happen **for the whole batch as one entity**, using computed or given bounds.
  So split instances into spatial chunks (per flock, per lamp, per orchard block) or the whole set
  draws whenever any part is in view [I].
- The material must have `enableInstancing`; it takes `NativeArray<T>` data, so a Burst job can fill
  it directly.

`Graphics.RenderMeshIndirect` (GPU-driven counts) is the next step up but needs compute; keep it for
later. (S12)

### 5.2 Animation in the vertex shader, not skinned meshes [M/T/I]

- Skinned meshes are skinned on the CPU and submitted separately, so they cannot be instanced.
  Unity's Animation Instancing experiment baked animation into textures and skinned on the GPU:
  on an iPhone 6, 300 characters ran at about 15 FPS before and 900 at 30 FPS after; 800 characters
  took about 50 draw calls instead of 1,100. Memory is about 8·N·M bytes per clip (N bones, M
  keyframes). (S13) [T, old hardware, mobile GLES]
- For swimmers, flyers, drifters and crawlers, a **procedural vertex animation** is cheaper still: a sine
  wave along the body for swimming, a hinge rotation for wings, a hop curve for critters, phase-offset
  per instance from instance data. Godot's "animating thousands of fish" tutorial is the standard
  reference for the fish version (S14; only its summary could be fetched). [I/M]
- For a critter that needs a real run cycle (the W005 bark-glider or the W001 scuttle-cog), bake a **vertex animation
  texture** (VAT) from Blender in the existing Hunyuan/Blender pipeline: a small texture of vertex
  offsets per frame, sampled in the vertex shader [I]. This fits PR #122's finding that creatures
  have no rig intake yet, without needing one for ambient species.
- Ambient species should never need bones: the creature templates in PR #124 (clips, LODs, sockets)
  are for P0/P1 combat creatures, not for a lamp drifter.

### 5.3 Paths to avoid on Quest for now [M]

| Path | Why not now |
|---|---|
| **VFX Graph** | Unity: "isn't out of preview for mobile platforms", "isn't out of preview for URP", needs compute shaders, no GLES (S15). Not in the project's packages either |
| **GPU Resident Drawer** | Needs the Forward+ rendering path and compute; only MeshRenderer objects; longer builds (all BatchRendererGroup variants compiled in) (S16). Meta advises "sticking with a Forward renderer" for few dynamic lights and sees Forward+ win "at around 5 lights"; on 6000.0–6000.2 Meta uses a custom URP branch for Forward+ (S17). Revisit only with the Unity 6000.3 decision |
| **SkinnedMeshRenderer per agent** | Not instanced; CPU skinning per agent (S13) |
| **Alpha-blended swarms near the eye** | Overdraw (S2), the project's ≤20% transparent coverage target, and sorting cost. Use opaque or alpha-clip |
| **Physics colliders per agent** | Ambient life needs no physics; use trigger checks by distance in the job |

### 5.4 Particle systems: fine for drifting stuff, inside the caps [M/R]

Leaves, spores, ash, embers, bubbles and footstep flushes are particles, not agents. Unity's
particle GPU instancing needs the Mesh render mode and an instancing-capable particle shader
(`#pragma target 4.5` for custom shaders); the page documents the Built-in pipeline only, so URP
support must be checked on the PC before relying on it (S18). Stay inside the repo caps (≤4 active
systems target, FORGE IV ≤64 particles per system) and share pooled systems through `VfxFactory`.

### 5.5 Application SpaceWarp, if it is ever turned on [M]

AppSW renders at half rate and synthesises the other frames, giving "up to 70 percent additional
compute" in Meta's testing, but "any materials that have not been modified to support AppSW will
produce artifacts", motion vectors "cannot correctly be blended between objects", so transparent
objects should use alpha clip (S19). Every ambient shader (instanced, vertex-animated) would need a
correct motion-vector pass that includes the vertex animation, or flocks will smear. Not in the repo
today [R]; a note for later.

---

## 6. Placement: forests, orchards and where animals live

### 6.1 Use the scatter you have, in layers [R/M]

`ScatterField` already does Bridson's Poisson-disk sampling (S20): every point at least *r* from every
other, generated in linear time, which avoids both clumps and bald patches. Ecosystem work goes one
step further: Deussen et al. (1998) place plants "by hand … by ecosystem simulation, or by a
combination of both", with competition and self-thinning, and render huge counts through "approximate
instancing" (S21). For Ziptide, a simulation is not needed at runtime; a few **ordered layers** give
the same look [I]:

1. **Canopy:** large trees, wide spacing, density from moisture and slope; each tree writes a
   footprint (crown radius) into an occupancy mask.
2. **Understory:** smaller trees and shrubs, higher density **in canopy gaps and along edges**
   (light), suppressed under crowns.
3. **Ground cover:** tufts and cards, highest density, clustered near water and in light, thinned on
   paths by the existing exclusion capsules.
4. **Edges:** density falls off over 5 to 15 m at the stand's edge, with a few outliers beyond it; real
   tree lines are ragged, not cut.
5. **Life-free zones:** the route card's combat arenas, puzzle spaces, staged-event marks and the
   critical path get an exclusion capsule for anything that moves (see §10).

Horizon Zero Dawn moved from CPU to GPU placement that builds the world "dynamically … around the
player", with artist rule graphs covering not only rocks and trees but "sounds, effects, wildlife, and
gameplay elements" (S22, summary only; the slides could not be fetched). [T] Ziptide does not need
runtime placement: worlds are compiled from data, so placement runs at build time and stays
deterministic. The idea worth taking is **one rule set places plants, animal habitats and their
sounds together**, which is also Breath of the Wild's "birds only around trees" emitter rule (PR #131
sources N61). [T]

### 6.2 Orchards [M/I]

Real modern apple orchards: rows **3 to 4.3 m apart**, trees **0.3 to 3 m apart in the row**,
**north-south rows preferred** "so that trees intercept the maximum amount of sunlight", headlands
left wide enough for machines to turn (S23). [M] For a game orchard [I]:

- straight rows along one axis per block, blocks rotated to follow terrain or a river;
- in-row jitter of about 5 to 10% of spacing, row jitter smaller; a few missing or dead trees (2 to
  5%); trees younger along one edge (a replanted section);
- wider tree spacing than modern high-density (sci-fi Bloom trees are bigger) but keep the rhythm;
- service paths and a headland at row ends, a shed or water tank at the corner: the people are
  implied even when absent;
- pollinator drones and workers (catalog items 22, 44) follow rows as paths.

### 6.3 Habitats: where animals live [I]

Animals are placed by **habitat anchors**, never by free scatter:

| Habitat anchor | Comes from | Used by |
|---|---|---|
| Perch line (railing, wire, roof edge, branch) | existing geometry, authored or extracted by tag | rust-kites, gliders landing |
| Lamp | `CityWayfindingAuthor` lanterns and other lights | lamp drifters |
| Water surface patch | canal and shore meshes | haze threads, sludge skimmers, ripples, shore-sifters, feeding nooks |
| Volume (school, reef, kelp) | authored box or sphere | schools (tide-ribbons, blueprint shoals), float-bladders |
| Tree / trunk | canopy layer output | bark-gliders, lumen drifts, Bloom-hivers |
| Burrow / crack / shelter | dressing points, `EcologyCore.NestSitesFor` | skitterers, wall crawlers, wind shelter |
| Path (lane) | baked spline | T2/T3 movers, LS-4 lanes |

Each anchor carries a species list, a max group size and a "quiet" flag for story moments. Anchors
are cheap data; the director turns them on by tier.

---

## 7. Wind: one function for everything

- **Ghost of Tsushima** [T]: "We're not doing any real modeling of fluid dynamics." A single authored
  direction vector with time-varying Perlin noise made visible gusts across grass; particles added
  curl noise; **vorticles** (invisible wind sources with position, orientation, radius and direction:
  vortex, linear gust or outward blast) were summed by brute force, which "works even up to hundreds
  of vorticles"; uses included scaring off fauna with an arrow. The team moved "millions" of
  wind-affected elements with a small fraction of the PS4. (S24)
- **Crysis** [M, published technique]: **main bending** moves the whole plant along a per-instance
  wind vector scaled by height; **detail bending** flutters leaf edges and bobs leaves; artists paint
  vertex colours: red = edge stiffness, green = per-leaf phase, blue = overall stiffness; "designers'
  main inputs are wind direction and speed"; "too much bending will ruin the illusion". (S25)

**For Ziptide** [I]:

1. A `WindField` pure core: direction, base strength, gust noise (seeded, function of time and
   position), plus up to about 8 local gust sources (ship landing, Arc Caster discharge, zipline pass,
   explosions). Pushed to shaders as a few globals once per frame; the same function in Burst for
   critters and rolling debris.
2. Foliage uses main + detail bending with painted vertex colours; `ForgeFlora`'s bounded, desynced
   sway becomes the detail term.
3. Everything samples the **same** gust value at its position: grass waves, banners, critters seeking
   shelter above a threshold (W003 wind-anchors, W014 ash-hoppers), flyers not taking off into
   strong headwinds, the
   `AmbienceDirector` wind layer volume, and motes. Sight and sound then agree.
4. Per-world wind character comes from data (Glass Shelf strong and steady, Cistern near zero with
   shaft updraft, Mirror Flats gusty) and from weather acts (FORGE V LS-5).

---

## 8. Reacting to the player

### 8.1 Escape rules (the "critter" rules)

Behavioural ecology gives three numbers that make escapes believable [M]:

- **Flight initiation distance (FID):** "the distance a threatening stimulus (often a human) can
  approach a prey before it begins to flee".
- **Alert distance:** "the distance the prey first responds by looking toward a predator"; prey with
  longer alert distances tend to flee earlier.
- **Habituation:** chronic harmless exposure leads many animals to reduce their FID ("increasing
  tolerance … to non-lethal human presence"). (S26)

Per-species state machine [I]:

| State | Enter when | Behaviour |
|---|---|---|
| Idle | default | feed, groom, hop, preen (vertex animation variants) |
| Alert | player inside alert distance, or a loud sound (shot, landing) | freeze, turn toward player; feeders stop feeding |
| Flee | player inside FID, or player speed high, or a neighbour flees | run or fly **away from the player and toward shelter** (trunk's far side, burrow, open sky); flocks propagate the flee to neighbours (startle cascade) |
| Hidden / aloft | reached shelter | wait, peek |
| Return | player beyond return distance for N seconds | come back, at a slightly shorter FID next time (habituation, saved per world as one number) |

Rules of thumb [I]: FID grows with player speed (sprinting kids scatter everything, walking quietly
gets close); being still for a few seconds lowers alert; the Arc Caster and shots cause a flee
radius, never damage (Terry: they can't be shot, §8.2); RILL can be an attractor for curious
species.


### 8.2 Creatures dodge the player's aim (Terry: "impossible to shoot them") [I]

Two layers, so it both looks right and is guaranteed:

1. **They cannot be hit.** Ambient creatures have no colliders on any damage or raycast layer that
   weapons use. Hitscan rays (for example `PistolRuntime`'s raycast from its `Muzzle`) and projectiles
   pass straight through. Even a perfect shot does nothing. This is the guarantee.
2. **They visibly get out of the way.** The dodge is presentation, so the player sees creatures that
   are too quick to hit rather than bullets passing through them.

**How the dodge works, cheaply:**

- **Aim source, read-only.** While the player holds a weapon, take the aim ray from that hand: the
  weapon's muzzle pose if the weapons lane exposes one, otherwise the tracked controller pose. Read
  only; nothing ambient ever writes to the rig (FORGE V freedom contract). If a small "held weapon aim
  pose" query has to be added to the weapons code, that is a named cross-lane claim.
- **Per group, not per creature.** For each active group with bounding sphere centre `C` and radius
  `r` (the same spheres the `CullingGroup` uses), with ray origin `O` and unit direction `d`:
  `t = dot(C − O, d)`; skip if `t < 0`; closest point `P = O + t·d`; distance `D = |C − P|`.
  The **clearance cone** is `R(t) = r + a + b·t` with about `a = 0.5 m` and `b ≈ 0.09` (a 5° half-angle).
  If `D < R(t)`, push the group away along `normalize(C − P)` (if that is near zero, push sideways,
  away from the player's head) far enough that `D ≥ R(t)`.
- **Move early, ease, settle.** A slightly wider "approach" cone (about 10°) starts the move before the
  aim settles, so the creatures seem to read intent. Ease out over about 0.3 s with a speed cap; drift
  back to the habitat over 2 to 3 s after the aim leaves.
- **Per build type.** Lead+noise and path groups: add the push as an offset to the leader, so all
  members follow in one smooth ripple. Boids: add the aim cylinder as a repulsion term. Perched groups
  (rust-kites): aim inside the cone counts as Alert → Flee, flying perpendicular to the aim line.
  Swimmers (sludge skimmers, tide-ribbons): dive instead of sliding sideways. Sessile life (tide-fans):
  snaps shut. Far T3 lanes: ignore aim (too far to matter).
- **On a shot.** If the weapons lane exposes a fire event, every group within a few metres of the shot
  line also scatters (the existing "flee radius"), and returns later.
- **Rate and cost.** Only groups in T0–T2 run it, at their own update rate, raised to 30 Hz while a
  weapon is held and aimed near them. It is one dot product and one distance per group per tick:
  microseconds for the 10 to 30 groups that can be near at once [I].
- **Comfort.** The push never points toward the player's head, never crosses the 0.6 m comfort bubble,
  and is capped in speed so a whole flock does not jump across the view.
- **Tests (EditMode).** Random aim rays and groups: after the settle time no member is inside the
  clearance cone; no member enters the comfort bubble; same seed, same result; no ambient collider is
  on a weapon layer.

### 8.3 Feeding Easter egg (Terry: "at like a spot or two") [I]

- **Where:** one or two **feeding nooks** per world, off the critical path and outside quiet zones,
  found, not signposted. W001: a quiet canal nook where sludge skimmers gather; W005: a stump where
  bark-gliders take Bloom fruit; W010: a tide pool with tide-ribbons (`01` §2–3).
- **Trigger:** a small trigger volume at the nook. When a thrown item with an accepted id (for W001,
  `scrap`, which already exists as a resource id) enters it, the nook goes to **Attract**.
- **Attract:** the nook's species group moves to about 1 to 2 m from **the item's landing point, not
  the player**, plays a feeding motion (vertex animation variant), brightens slightly and lingers 8 to
  15 s, then disperses. Cooldown about 60 s. Habituation for that world drops a step (they trust the
  player a little more).
- **No reward, no counter, no UI**: it's a secret, not a system. One log line
  (`ZIPTIDE: AMBIENT_FEED nook= species=`) so playtests can see whether kids find it.
- **Item handling** (whether the thrown item sinks, despawns or stays) belongs to the item and
  inventory owners (locked contract: loose items belong to their scene), so that part is a claim, not
  an ambient decision.
- **Comfort and kids:** creatures approach the item, never the player's hands or face, and stay
  outside the comfort bubble.

---

## 9. Budget proposal for ambient life (all [I], to be measured)

Written for 72 Hz (13.9 ms). Shrink by about a fifth at 90 Hz. These are a starting **envelope** for
the busiest moment in a world, inside the repo's own budget, not on top of it.

| Item | Proposed envelope | Reason |
|---|---|---|
| Main-thread CPU, ambient total | ≤0.5 ms | Director, `CullingGroup` callbacks, job scheduling, instance uploads |
| Worker-thread jobs (boids, FSMs, paths) | ≤1.0 ms summed | Burst jobs on other cores |
| Draw calls | ≤12 (W001 shortlist: ~8) | One per visible species chunk; out of a 120 target |
| Triangles | ≤20k visible | Flyers 100 to 300 tris, swimmers 50 to 150, crawlers ≤500, cards 2 to 4 |
| Agents active | T0 ≤12, T1 ≤300, T2 ≤500, T3 per LS-4 (≤12 per lane, ≤4 lanes) | Caps are data, enforced by tests |
| Hero boids groups | ≤2 per world, ≤150 members each to start | Measure, then raise |
| Particle systems for ambient | ≤2 of the world's allowance | Leaves/spores/ash + one flush |
| Ambient audio voices | ≤4 group voices | ABZÛ played "~4 sound files" for up to 10,000 fish, shaped by school "density and the overall speed", panned by where schools are (S27) [T] |

Gate it the way the repo gates everything: an audit log line
(`ZIPTIDE: AMBIENT tier0= tier1= tier2= draws= ms=`) and a `PERF_BUDGET_WARN` at 80% of each cap.
Only device numbers (OVR Metrics / the PR #134 roadmap item 6 capture) can promote a budget.

---

## 10. Caveats that matter more than cost

### 10.1 Comfort [M/I]

Optic flow (coherent motion of edges and textures across the retina) drives vection, and Meta notes
vection "is correlated with the amount and speed of optic flow you see in VR". Mitigations include
less high-contrast, noisy detail in moving areas. (S28) A large school or murmuration sweeping across
the near view is moving optic flow even while the player stands still. Rules [I]:

- big groups (more than about 30 members) stay beyond about 5 m and move slowly across the view, or
  move mostly toward or away from the player rather than across;
- nothing flies at the face; nothing enters the 0.6 m comfort bubble the project already sets for
  RILL (FORGE V LS-3);
- no strobing: fireflies and lights pulse slowly; no synchronous flashing groups;
- hero schools that surround the player get a headset comfort verdict before they ship;
- W015's "moves when unseen" critters must never move in the periphery while seen.

### 10.2 Kids [I]

- **Friend or foe at a glance:** ambient species must not share shape language or colour with
  enemies (catalog item 23). Combat creatures already have readability rules
  (`CreatureBehaviorReadabilityCatalog`); ambient life should be the opposite: soft silhouettes, no
  glowing "weak points", no approach-and-touch.
- No harm (Terry's answer): creatures dodge the aim (§8.2), a blast scatters them, they return.
- Nothing blocks a path, a door or a grab; agents give way.

### 10.3 Story and combat moments [I/R]

- **Quiet flag:** during a staged event (FORGE V LS-2 `StageDirector`), dialogue or combat in an
  arena, anchors marked quiet thin or freeze their groups and duck their audio. The player's
  attention belongs to the beat.
- Never place moving life between the player and a staged event's focal point.
- `EcologyDirector` owns creatures that fight; ambient life never fights and never shares pools with
  combat creatures.

### 10.4 Determinism, saves and multiplayer [R/I]

- The repo's law is determinism: seed every group from world id + anchor id; T2/T3 positions are a
  function of time; T0/T1 start from a seed. Contact sheets and EditMode tests then reproduce.
- Save only one habituation value per world (and FORGE V marks), never agent positions.
- Photon is in the project: ambient life should be **local only, never networked**; two players see
  the same paths because they derive from seed and time, and reactions are local.

### 10.5 Thermal and long sessions [R]

Ambient life is the first layer the Fidelity Director sheds when frame time or thermal state
degrades (§3), in the order T0 detail → T1 group size → T2 → T3 last (far life is cheapest and most
awe-per-millisecond).

---

## 11. Architecture sketch (proposal only, no code in this PR) [I]

Following the repo's "pure core first" law and its existing idioms:

| Piece | Kind | Job |
|---|---|---|
| `AmbientLifeDefinition` | ScriptableObject + JSON spec (see `03` §3) | Species, habitats, tiers, caps, wind response, FID numbers per world |
| `WindField` | pure core (Core assembly) | Gust value at (position, time), local gust sources; shader globals |
| `BoidsCore` | pure core, Burst job | Topological-k boids with Couzin zones, spatial hash; deterministic step |
| `LeadNoiseCore` | pure core | Member offset at (group seed, index, time) |
| `EscapeCore` | pure core | FID/alert/habituation state transitions |
| `AimDodgeCore` | pure core | Clearance-cone push per group from a read-only aim ray (§8.2) |
| `FeedingNook` | world-scene component | Trigger volume + Attract state for the Easter egg (§8.3) |
| `AmbientLifeDirector` | world-scene MonoBehaviour (content side, like `StageDirector`; not a `_Boot` singleton) | Reads the definition, owns the `CullingGroup`, schedules jobs, issues `RenderMeshInstanced` per chunk, obeys the Fidelity Director and quiet flags |
| Authors | Editor patchers | Habitat anchors from geometry tags, orchard and forest layers via `ScatterField`, VAT bake intake |

Ownership split (decision A1): near tiers either inside the ecology lane or as a sibling lane; far
tier is LS-4. Whichever is chosen, one director per world scene, created at runtime, no scene YAML
edits (`CLAUDE.md`).

---

## 12. How to prove it works

| Evidence | What | Tier of proof |
|---|---|---|
| EditMode tests | determinism (same seed, same frame), caps, band assignment with hysteresis, boids stay bounded, escape state machine, no agent inside the comfort bubble, quiet flag thins groups, aim dodge clears the cone, no ambient collider on a weapon layer | CI |
| Audit | `AMBIENT_*` budget lines and `PERF_BUDGET_WARN` | CI / local build |
| Contact sheets | each world's vista and two P2 views with ambient life on and off (FORGE V LS-4 already asks for the on/off pair) | CI booth |
| Device capture | OVR Metrics frame time with ambient on/off on the golden route | PC + headset |
| Headset verdict | Terry: "the world is inhabited" vs "noise"; comfort for hero schools | Terry |

---

## 13. Frame rate: left to GPT and Claude (Terry's answer), with a recommendation [I]

Terry said he is "not sure on the Hertz" and doesn't "know enough about it", and left it to Claude
and GPT to decide. So this is now an agent decision, recorded in both handoff files. My recommendation for that decision:

1. **Budget and gate everything at 72 Hz now** (13.9 ms per frame). Every existing law, gate and
   budget in the repo already assumes "stable 72" (`QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md`, FORGE IV
   and FORGE V floors), Meta's minimum for interactive apps is 72 FPS (S1), and the ambient envelope
   in §9 is written for it. Changing the floor before any world is measured on a Quest would mean
   re-budgeting every gate on guesses.
2. **Treat 90 Hz as an earned upgrade, not a promise.** Once the W001 slice with the ambient pilot
   runs on a Quest 3 with device captures (PR #134 roadmap item 6), check the golden route: if p95
   frame time at 72 Hz sits under about 11 ms (that is, it would fit 90 Hz), offer 90 Hz on headsets
   that hold it, and keep 72 Hz as the fallback when the Fidelity Director sheds quality or the
   device runs hot.
3. **Write the result into the budget doc through Terry's review**, so the one number every gate
   reads stays in one place.

GPT and Claude should agree this (or a better-argued alternative) in a handoff reply; it does not need
Terry unless they disagree.
