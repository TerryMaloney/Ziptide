# 05 · VR perception and performance

**Pilot 64, section 5.** Close-range perception, scale, hand contact, personal space, comfort, animation
LOD, scheduling, culling, GPU versus CPU, distant simulation. **Measured evidence is separated from
estimates.** Labels as in `01`.

**Builds on.** PR #132 `02_ADVANCED_QUEST_GRAPHICS.md` (Quest 3S: XR2 Gen 2, same chip as Quest 3, 8 GB,
1832×1920 per eye, about 20 PPD [Q16]) and `04_BELIEVABLE_CHARACTERS.md` §2.10 and §6 (Animator culling,
Unity character guidance, Animation Instancing numbers, budgets to measure). PR #137 (ambient life on
Quest). Not repeated here.

---

## 1. Perception at counter distance

| Fact | Source | Consequence |
|---|---|---|
| People keep more distance from a virtual human's front than its back, give more space to agents that hold mutual gaze, and move farthest when an agent invades their space | Bailenson et al. 2003, two studies [PF26, STUDY, abstract only, no numbers extracted] | Gaze and approach distance are social signals in VR. A worker who stares while leaning across the counter pushes the player away. |
| No creature ends a move inside 1.2 m of the headset | repo canon (Dredge-Bull) | adopted as a shared archetype limit |
| Freedom contract: nothing shoves, grabs or blocks the player | `FORGE_V_LIVING_STAGE.md` §0, `CITY_STREETSCAPE…` §4.4 | hand-offs wait for the player's grip (`hand_over.wait_grip`), never push into their hand |
| At 0.5 to 1.5 m the player sees hands, fingers and props in stereo | [INF] | contact accuracy (cm) matters most on the near tier; spend IK, finger poses and secondary motion there |
| A pose seen in one eye only, or a hand that clips into a prop, may pass a flat screenshot | PR #138 (one-eye visibility check) | motion QA bookmarks the worst frame of each finding so #138 can capture it per eye |
| Scale is judged against the player's own body and known objects (counter height, door, hand) | [INF] | keep counter at about 1.0 m and sockets at human working heights; the validator checks reach from real shoulder heights |

## 2. Comfort

NPC and creature animation does not move the player's camera, so it cannot cause vection by itself [INF].
The comfort risks are indirect: a creature filling the view at speed, a charger passing too close, large
moving surfaces near the face. Keep the 1.2 m rule, have swoops pass at 1.5 m or more, and never animate
anything attached to the player's head (repo rule: RILL never writes the player's head tracking).

## 3. Performance levers (documented)

| Lever | What the documentation says | Source |
|---|---|---|
| GPU skinning | `PlayerSettings.meshDeformation`: CPU, GPU (one compute dispatch per mesh and blendshape), **GPUBatched (default)**, which batches meshes and blendshapes | [PF14, FACT-DOC, page read] |
| Animator culling | `AlwaysAnimate`; `CullUpdateTransforms` disables retarget, IK and transform writes when renderers are not visible; `CullCompletely` stops animation | [PF15, FACT-DOC, page read] |
| Bones and meshes | one SkinnedMeshRenderer per character ("two… could roughly double the rendering time"); fewer bones ("15 additional bones on a rig that already has 30 bones takes Unity 50% more operations to solve in Generic mode"); ≤4 influences; strip IK nodes from the FBX | [PF16, FACT-DOC, page read] |
| Baked crowds | Animation Instancing: 900 characters at 30 FPS vs about 150 on an iPhone 6, no transitions or layers | PR #132 04 [P36] |
| Animation Rigging | constraints run as animation jobs | [PF11]; **no Quest cost found or measured** |

## 4. Proposed scheduling and LOD (estimates, not measurements)

| Tier | Distance (start values) | What runs | Update rate |
|---|---|---|---|
| Near | < 3 m, in view | full clip + contact IK + foot lock + gaze + secondary | every frame |
| Mid | 3 to 12 m | clip + gaze (head only); no IK, no secondary | every frame, or every other frame for background workers |
| Far | 12 to 40 m | baked clip, no layers | Animator culling `CullUpdateTransforms` |
| Statue | > 40 m | frozen pose or vertex-animation loop | none (canon V2 statue LOD) |

**Budget to plan around (estimate):** at most 2 to 3 characters on the near tier at once at Dispatch, about
6 mid-tier workers in a hall, everything else far or statue. These numbers are a planning guess [INF];
PR #132's frame budget work and a device measurement must replace them.

## 5. Measurements this needs (none taken yet)

| # | Measure | How | Who |
|---|---|---|---|
| M1 | Animator + Animation Rigging CPU cost per near-tier character | Unity Profiler on device, 1, 3, 6 characters with Two Bone IK × 2 and Multi-Aim | editor owner + Terry's headset |
| M2 | GPU skinning cost, CPU vs GPUBatched, 6 to 20 skinned characters | Profiler + OVR Metrics frame GPU time | same |
| M3 | Procedural hexapod (6 IK legs) cost | Profiler | same |
| M4 | Contact error after runtime IK at a real station | Unity editor bake → `motion_qa_check.py` | editor owner |
| M5 | Does a 2 to 3 cm hand gap read as a miss at the counter? | seated and standing, 10 calibration pairs, Terry's call | Terry (sets the real `tolM`) |
| M6 | 72 vs 90 Hz with the Dispatch hall populated | OVR Metrics | Terry |

## 6. 72 or 90 Hz

Terry left Hz to GPT and Claude. PR #137's recommendation stands: design to 72 Hz now and move to 90 Hz
only after M1, M2 and M6 show headroom. Nothing in this system needs 90 Hz; contact IK and gaze run per
frame at either rate.

## 7. Separating evidence

- **Measured in this PR (synthetic, offline):** the motion checker's behaviour on 21 fixtures and two
  Blender exports; run time for all 21 fixtures about half a second on the cloud container [MEAS-LOCAL].
- **Documented by vendors:** §3.
- **Estimated:** §4 tiers and budgets, every timing in the archetypes, the 1.5 s response budget.
- **Unknown until measured:** everything in §5.
