# Sources

Fetched 2026-12-29/30 unless noted. Kinds: **[DOC]** official platform documentation, **[PAPER]**
peer-reviewed or conference paper, **[DEV]** developer testimony about their own shipped game,
**[PRESS]** journalism, **[REPO]** this repository. "Summary only" means the page body or slides could
not be read and only its summary was used; nothing beyond that summary is claimed.

## Platform and engine

**S1. Meta, "Unity performance" (Quest performance targets) [DOC]**
https://developers.meta.com/horizon/documentation/unity/unity-perf/
- Interactive apps: minimum 72 FPS.
- Draw calls per frame, Quest 3/3S: 200–300 busy simulation, 400–600 medium, 700–1000 light; Quest 2/Pro: 80–200, 200–300, 400–600. "May vary."
- Triangles per frame: Quest 3/3S 1.3M–1.8M; Quest 2/Pro 750k–1M.
- Animation, skinning and networking can delay the render thread. Share and instance meshes; texture arrays; few shaders, no variants; only POSITION at full precision.

**S2. Meta, "Art Direction for All-in-One VR Performance" [DOC/blog]**
https://developers.meta.com/horizon/blog/art-direction-for-all-in-one-vr-performance/
- Alpha-card trees "can create significant overdraw problems"; keep plants static and chunky; wall off dense foliage; reactive foliage adds dynamic vertices.
- Particles count against the same triangle budget.

**S3. Unity 6, "CullingGroup API" [DOC]**
https://docs.unity.com/en-us/engine/6000.0/manual/cameras/occlusion-culling/culling-group-api/api
- Bounding spheres only; one camera and one reference point per group; quantised distance bands; callbacks on band change; frustum + static occlusion only; sphere array referenced not copied; uses include crowds and switching AI/animation by distance, and "within 1 m of 10,000 marker points".

**S4. Epic, "Significance Manager in Unreal Engine" [DOC]**
https://dev.epicgames.com/documentation/en-us/unreal-engine/significance-manager-in-unreal-engine
- Central ranking of objects; objects scale back work (turn off emitters, run AI less often); "does not actually improve performance" on its own.

**S11. Unity 6000.3, `Graphics.RenderMeshInstanced` [DOC]**
https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/graphics/rendermeshinstanced
- ≤1023 instances per call, 511 with default two matrices; `assumeuniformscaling` raises it; whole batch culled as one entity; material needs `enableInstancing`; accepts `NativeArray<T>`; call each frame.

**S12. Unity, `Graphics.RenderMeshIndirect` [DOC]**
https://docs.unity3d.com/ScriptReference/Graphics.RenderMeshIndirect.html
- Listed as the GPU-driven variant; not used in the proposals (needs compute).

**S13. Unity blog, "Animation Instancing for SkinnedMeshRenderer" [DEV/DOC, experimental, old mobile GLES]**
https://blog.unity.com/engine-platform/animation-instancing-for-skinnedmeshrenderer
- Bakes animation to textures, skins on the GPU; iPhone 6: 300 characters ≈15 FPS before, 900 at 30 FPS after; ~1,100 draw calls for 250 characters vs ~50 for 800; ≈8·N·M bytes per clip; no transitions or layers.

**S14. Godot docs, "Animating thousands of fish with MultiMeshInstance" [DOC] (summary only)**
https://docs.godotengine.org/en/3.6/tutorials/performance/vertex_animation/animating_thousands_of_fish.html
- "rendering and animating thousands of fish using vertex animation and static mesh instancing". Body not retrieved.

**S15. Unity, Visual Effect Graph 17 system requirements [DOC]**
https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.0/manual/System-Requirements.html
- "isn't out of preview for URP", "isn't out of preview for mobile platforms", needs compute shaders, no OpenGL ES.

**S16. Unity 6000.3, "GPU Resident Drawer" [DOC]**
https://docs.unity.com/en-us/engine/6000.3/manual/analysis/graphics-performance-profiling/in-urp/reduce-draw-calls-urp/reduce-rendering-work-on-cpu/gpu-resident-drawer
- Requires Forward+, compute (not GLES), Mesh Renderers only, SRP Batcher, BatchRendererGroup variants kept (longer builds); mobile and XR not mentioned.

**S17. Meta, "Forward+ rendering in Unity" [DOC]**
https://developers.meta.com/vr/documentation/unity/unity-forward-plus-rendering/
- 6000.0–6000.2 use a custom URP branch; 6000.3+ built-in URP has Quest optimisations; stay on Forward for few lights; Forward+ wins "at around 5 lights"; stock reflection probe atlas too expensive.

**S18. Unity 6000.4, "Particle System GPU instancing" [DOC]**
https://docs.unity3d.com/6000.4/Documentation/Manual/PartSysInstancing.html
- Mesh render mode; instancing-capable particle shader; custom shaders `#pragma target 4.5`; page covers the Built-in pipeline only, URP not confirmed.

**S19. Meta, "Application SpaceWarp" (Unity) [DOC]**
https://developers.meta.com/horizon/documentation/unity/unity-asw/
- "up to 70 percent additional compute"; unmodified materials produce artifacts; motion vectors cannot blend between objects, use alpha clip for transparency.

**S9. Unity blog, "Enhancing mobile performance with the Burst compiler" [DOC/blog]**
https://unity.com/blog/engine-platform/enhancing-mobile-performance-with-the-burst-compiler
- AArch64 output "including a core loop using the Neon instruction set"; no numeric speedup given.

## Swarm and behaviour science

**S5. Craig Reynolds, "Flocks, Herds, and Schools: A Distributed Behavioral Model", SIGGRAPH 1987 [PAPER]**
https://doi.org/10.1145/37401.37406 (PDF mirror: https://www.cs.toronto.edu/~dt/siggraph97-course/cwr87)
- Separation, alignment, cohesion with local perception.

**S6. Ballerini et al., "Interaction ruling animal collective behavior depends on topological rather than metric distance", PNAS 2008 [PAPER]**
https://pmc.ncbi.nlm.nih.gov/articles/PMC2234121
- "each bird interacts on average with a fixed number of neighbors (six to seven)"; depends on topological distance.

**S7. Couzin et al., "Collective Memory and Spatial Sorting in Animal Groups", J. Theor. Biol. 2002 [PAPER]**
https://www.cs.princeton.edu/courses/archive/fall24/cos597C/bib/couzinKJRF.pdf
- Zones of repulsion, orientation and attraction; swarm, torus and parallel group types from the same rules. (Content from the paper as known; PDF located, not re-read in full this session.)

**S26. Blumstein et al. 2016 (UCLA Blumstein lab), on flight initiation distance [PAPER]**
https://blumsteinlab.eeb.ucla.edu/wp-content/uploads/sites/104/2017/05/Blumstein_etal_2016_COBS.pdf
- FID: "the distance a threatening stimulus (often a human) can approach a prey before it begins to flee"; alert distance; habituation reduces FID.

## Placement

**S20. Robert Bridson, "Fast Poisson Disk Sampling in Arbitrary Dimensions", SIGGRAPH 2007 sketch [PAPER]**
https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph07-poissondisk.pdf
- The algorithm `ScatterField` already implements.

**S21. Deussen et al., "Realistic Modeling and Rendering of Plant Ecosystems", SIGGRAPH 1998 [PAPER]**
https://www.algorithmicbotany.org/papers/ecosys.sig98.html
- Distribution by hand, ecosystem simulation (self-thinning) or both; "approximate instancing" for huge counts.

**S22. Guerrilla Games, Jaap van Muijden, "GPU-Based Procedural Placement in Horizon Zero Dawn", GDC 2017 [DEV] (summary only)**
https://www.guerrilla-games.com/read/gpu-based-procedural-placement-in-horizon-zero-dawn
- World "dynamically created around the player"; artist rule graphs; covers "sounds, effects, wildlife, and gameplay elements". Slides PDF failed to fetch; no numbers claimed.

**S23. Ontario Ministry of Agriculture, "Planting New Apple Orchards: Orchard design" [DOC, agricultural extension]**
https://omafra.gov.on.ca/neworchard/english/apples/6design.html
- Rows 3–4.3 m, in-row 0.3–3 m; north-south rows preferred; headlands sized for machinery.

## Wind and foliage

**S24. Game Developer, "Using vorticles to simulate wind in Ghost of Tsushima" (GDC 2021 talk by Sucker Punch) [DEV via PRESS]**
https://gamedeveloper.com/design/using-vorticles-to-simulate-wind-in-i-ghost-of-tsushima-i-
- Heuristic wind, Perlin gusts on an authored vector, vorticles summed brute force ("hundreds"), scaring fauna with an arrow, "millions" of elements for a small fraction of PS4.

**S25. Tiago Sousa (Crytek), "Vegetation Procedural Animation and Shading in Crysis", GPU Gems 3 ch. 16 [PAPER/book]**
https://developer.nvidia.com/gpugems/GPUGems3/gpugems3_ch16.html
- Main bending + detail bending; vertex colours R edge stiffness, G phase, B overall stiffness; designers set direction and speed.

## Shipped games

**S27. Audiokinetic blog, "ABZÛ: The 10,000 fish game audio challenge" [DEV]**
https://www.audiokinetic.com/fr/blog/abzu_game_audio
- Up to 10,000 fish on screen, ~100 schools in some areas; per-fish and per-school sources rejected as too CPU-heavy; ~4 sound files shaped by density and speed, panned by school position.

**S8. Jettelly on Megapop Games' *Life Below*, "Simulating thousands of fish using boids in Unity ECS" [DEV via PRESS]**
https://d34kmbgkaszffl.cloudfront.net/blog/simulating-thousands-of-fish-using-boids-in-unity-ecs
- Spatial grouping with `NativeParallelMultiHashMap`, rules as independent jobs; no platform or numbers.

**S10. CristianQiu, "Unity-Flocking-CPU-GPU" (GitHub) [DEV, hobby project]**
https://www.github.com/CristianQiu/Unity-Flocking-CPU-GPU
- CPU single/multi-thread and compute versions; "over 500k boids" in compute on a desktop GTX 980 Ti. Not a Quest number.

**From PR #131 `docs/research/living_world/SOURCES.md` (reused, not re-fetched)**
- N44 Saints & Sinners Ch. 2 (Skydance): spawning always off-screen, significance system. [DEV]
- N45 Meta "Best on Quest 3": Espire 2 used Quest 3 headroom for "hundreds of these atmospheric particles" and ambient cockroaches and birds. [DEV]
- N46 Lone Echo walla groups. [PRESS]
- N61 Breath of the Wild: ambient sound emitters placed by rule, birds only around trees. [PRESS translation of DEV talk]

## Comfort

**S28. Meta, "Locomotion design: reduce optic flow" [DOC]**
https://developers.meta.com/horizon/resources/locomotion-design-reduce-optic-flow/
- Optic flow defined; vection "is correlated with the amount and speed of optic flow"; mitigations include vignettes, occlusion, less noisy texture detail.

**S29. Meta, "Comfort" design page [DOC]**
https://developers.meta.com/horizon/design/comfort/
- Mismatch between what is seen and how one moves causes sickness; avoid sudden acceleration and unnatural camera motion.

## Repository [REPO]

`main` at `cceb567`: `ScatterField.cs`, `TerrainField.cs`, `ForgeFloraTests.cs`, `EcologyCore.cs`,
`EcologyDirector.cs`, `AmbienceDirector.cs`, `AmbientMoteAuthor.cs`, `SwarmerBehavior.cs`,
`TetherSwarmBehavior.cs`, `CreatureBehaviorReadabilityCatalog.cs`, `PhotoSubjectDetector.cs`,
`Packages/packages-lock.json`, `docs/project_art_plan/FORGE_V_LIVING_STAGE.md`,
`CINEMATIC_PRESENCE_CONSTITUTION.md`, `FORGE_IV_CINEMATIC_PRESENCE.md`,
`QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md`, `docs/storyboard/STORY_BIBLE_V2.md`,
`docs/storyboard/v2/story_world_catalog_v2.json`, `docs/storyboard/W001..W003/*`, `docs/PIPELINE.md`.
Open draft PRs: #131 (living world), #132/#133 (72 vs 90 Hz decision), #134 (Forge map and roadmap),
#135 (taste ledger), #136 (forge trace).

## Looked for and not found

- Measured Quest numbers for any boids or ambient-life system in a shipped Quest game. None found;
  every Quest budget in this folder is therefore tagged [I].
- The text of ABZÛ's art talk and Horizon Zero Dawn's placement slides (fetch failed or video only).
