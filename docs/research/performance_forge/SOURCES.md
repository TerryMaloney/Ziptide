# Sources · Pilot 64 Performance Forge

**How to read this register.** *Page read* = the page was fetched and read in this pass (December 29 to
30, 2026). *Listing verified* = a search confirmed the page exists with that title, speaker or venue, but
its content was not re-read; claims drawn from it are the widely reported core idea, labelled
[DEV, listing verified]. Labels: [FACT-DOC] vendor documentation or licence text · [DEV] developer talk ·
[STUDY] academic · [MEAS-LOCAL] this PR's prototype. Repository sources are listed last.

## External

| ID | Source | Type | Status | Used for |
|---|---|---|---|---|
| PF1 | Simon Clavet, "Motion Matching and The Road to Next-Gen Animation", GDC 2016 · https://www.gdcvault.com/play/1022985/Motion-Matching-and-The-Road | DEV | listing verified | motion matching (rejected for now) |
| PF2 | David Bollo, "Inertialization: High-Performance Animation Transitions in 'Gears of War'", GDC 2018 · https://gdcvault.com/play/1025165/Inertialization-High-Performance-Animation-Transitions | DEV | listing verified | transitions |
| PF2b | Unreal Engine API, FAnimNode_Inertialization · https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FAnimNode_Inertialization | FACT-DOC | listing verified | inertialization exists as an engine node |
| PF3 | David Rosen, "Animation Bootcamp: An Indie Approach to Procedural Animation", GDC 2014 · https://gdcvault.com/play/1020049/Animation-Bootcamp-An-Indie-Approach | DEV | listing verified | procedural animation for small teams |
| PF4 | Alexander Bereznyak, "IK Rig: Procedural Pose Animation", GDC 2016 · https://gdcvault.com/play/1022984/IK-Rig-Procedural-Pose | DEV | listing verified | IK-driven poses |
| PF5 | "Fitting the World: A Biomechanical Approach to Foot IK", GDC · https://gdcvault.com/play/1023009/contactUs | DEV | listing verified (session page) | contact correction for feet |
| PF6 | Michal Mach, "Motion Matching in The Last of Us Part II", GDC 2021 · https://gdcvault.com/play/1027118/Motion-Matching-in-The-Last | DEV | listing verified | motion matching (rejected for now) |
| PF7 | Holden, Kanoun, Perepichka, Popa, "Learned Motion Matching", SIGGRAPH 2020 · https://www.theorangeduck.com/page/learned-motion-matching | STUDY | page read | motion matching memory "generally scales linearly with the amount of data" |
| PF8 | "Animating Rain World and its many squishy, stretchy creatures" (GDC video) · https://gamedeveloper.com/art/video-animating-i-rain-world-i-and-its-many-squishy-stretchy-creatures ; Unity blog "Exploring procedural design in Rain World: The Watcher" · https://unity.com/blog/exploring-procedural-design-rain-world | DEV | listing verified | procedural creatures |
| PF9 | Unreal Engine, "Smart Objects in Unreal Engine – Overview" · https://dev.epicgames.com/documentation/en-us/unreal-engine/smart-objects-in-unreal-engine---overview ; USmartObjectSubsystem API (MarkSlotAsOccupied, CanBeClaimed) | FACT-DOC | page read (description only: "a set of activities in the level that can be used through a reservation system"); API listing verified | smart object pattern |
| PF10 | Unreal Engine, "Motion Warping in Unreal Engine" · https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-warping-in-unreal-engine | FACT-DOC | page read | warp windows, warp targets, skew warp |
| PF11 | Unity Animation Rigging 1.3 manual and TwoBoneIKConstraint API · https://docs.unity3d.com/Packages/com.unity.animation.rigging@1.3/manual/index.html | FACT-DOC | listing verified (constraint list also in PR #134 notes B [25]) | runtime IK, aim, multi-parent |
| PF12 | Unity blog, "Advanced animation rigging: character and props interaction" · https://blog.unity.com/es/games/advanced-animation-rigging-character-and-props-interaction | DEV/FACT-DOC | page read (no author or date on the page) | prop attach with Multi-Parent, hand IK targets on props, keyed constraint weights |
| PF13 | Meta, "Hand Grab Interactions" (Interaction SDK) · https://developers.meta.com/horizon/documentation/unity/unity-isdk-hand-grab-interaction/ | FACT-DOC | page read | grab poses relative to the object, grab surfaces, slippiness, scoring (model for grip frames) |
| PF14 | Unity scripting API, PlayerSettings.meshDeformation · https://docs.unity.com/en-us/engine/6000.7/script-reference/unityeditor/playersettings/meshdeformation | FACT-DOC | page read | CPU, GPU, GPUBatched (default) |
| PF15 | Unity scripting API, AnimatorCullingMode · https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/animatorcullingmode | FACT-DOC | page read | culling modes |
| PF16 | Unity manual, "Modeling characters for optimal performance" · https://docs.unity.com/en-us/engine/6000.7/manual/assets-and-media/asset-types/models/creating-dccassets/modeling-optimized-characters | FACT-DOC | page read | one skinned mesh, bone cost, 4 influences, strip IK nodes |
| PF17 | Unity scripting API, MatchTargetWeightMask (Animator.MatchTarget) · https://docs.unity3d.com/ScriptReference/MatchTargetWeightMask.html | FACT-DOC | listing verified | target matching for approach and exit |
| PF18 | Unity manual, Retargeting of Humanoid animations (6000.2) · https://docs.unity3d.com/6000.2/Documentation/Manual/Retargeting.html | FACT-DOC | listing verified | Humanoid retargeting |
| PF19 | NVIDIA Kimodo benchmark metrics · https://research.nvidia.com/labs/sil/projects/kimodo/docs/benchmark/metrics.html | FACT-DOC | page read | foot-skate height 0.05 m, speed 0.2 m/s, ratio definition |
| PF20 | SMPL-X model licence · https://smpl-x.is.tue.mpg.de/modellicense.html | FACT-DOC (licence) | page read | non-commercial scientific research only; commercial products prohibited; commercial rights via Meshcapade |
| PF20b | SMPL FAQ · https://smpl.is.tue.mpg.de/faq.html ; SMPL licence page · https://smpl.is.tue.mpg.de/license.html | FACT-DOC | page read | commercial use via Meshcapade; SMPL-Body page names CC BY 4.0 and a separate SMPL-Model licence |
| PF21 | GVHMR LICENSE (Zhejiang University 3D Vision Group) · https://raw.githubusercontent.com/zju3dv/GVHMR/HEAD/LICENSE | FACT-DOC (licence) | page read | education, research, non-profit only |
| PF22 | WHAM repository · https://github.com/yohanshin/WHAM | FACT-DOC | page read | MIT code; requires SMPL registration |
| PF23 | MoMask repository · https://github.com/EricGuo5513/momask-codes | FACT-DOC | page read | MIT code; depends on SMPL, SMPL-X and licensed datasets; CPU demo |
| PF24 | Cascadeur plans and pricing · https://cascadeur.com/plans | FACT-DOC | page read | Free non-commercial; Indie under $100k revenue; prices; conflicting older line |
| PF25 | Meta Unity-Movement package · https://oculus-samples.github.io/Unity-Movement | FACT-DOC | page read | Oculus License |
| PF26 | Bailenson, Blascovich, Beall, Loomis (2003), "Interpersonal distance in immersive virtual environments" · https://vhil.stanford.edu/publications/avatars-and-agents/interpersonal-distance-immersive-virtual-environments | STUDY | page read (abstract; no numbers) | personal space and gaze in VR |
| PF27 | Forbus, "The Sims Under the Hood" lecture outline · https://users.cs.northwestern.edu/~forbus/c95-gd/lectures/The_Sims_Under_the_Hood_files/outline.htm | teaching notes | page read | "Advertised (Autonomous)" interactions |
| PF28 | Unity blog, "Animation Instancing for SkinnedMeshRenderer" · https://blog.unity.com/engine-platform/animation-instancing-for-skinnedmeshrenderer | DEV | listing verified (numbers via PR #132 P36) | baked crowds |
| PF29 | Blender manual, FBX import-export (4.x pages; dev manual "FBX (Legacy)") · https://docs.blender.org/manual/en/4.5/addons/import_export/scene_fbx.html | FACT-DOC | listing verified; the dev page refused automated reading | FBX options; option names confirmed by running Blender 5.3.1's exporter |

## Measured in this PR [MEAS-LOCAL]

| ID | What | Where |
|---|---|---|
| ML1 | 21 synthetic fixtures behave as expected (6 pass, 15 negative) | `motion_qa_check.py selftest` |
| ML2 | 8 interaction objects validate; the galley exchange was 1 cm out of the tall creature's reach | `validate-interaction` |
| ML3 | Retarget without IK: 5 of 17 contract contacts missed by 7 to 15 cm | fixture 07 |
| ML4 | Slow skate: 7.8 cm drift with 1 of 14 frames above 0.2 m/s | fixture 21 |
| ML5 | Blender 5.3.1: contract-driven stamp clips for two bodies pass; the checker first caught fingertips inside the counter (19 frames) and a 12 cm IK miss with a pole target | `blender_demo/` |
| ML6 | Millimetre rounding added a marginal collider finding to fixture 07 | development run, see `06` §3 |

## Repository sources

PR #122 `docs/project_art_plan/CREATURE_PIPELINE_HANDOFF.md` · PR #124 `hero_morphology.json`, Blender
export report and clip aliases · PR #131 `docs/research/living_world/` · PR #132
`docs/research/aaa_production/04_BELIEVABLE_CHARACTERS.md`, `02_ADVANCED_QUEST_GRAPHICS.md` · PR #133
`docs/research/exceptional_vr/` · PR #134 `docs/research/game_forge_growth/research_notes/B_assets_and_vlm_qa.md`
and `docs/handoffs/` · PR #136 trace node ids · PR #137 `docs/research/ambient_life/` · PR #138
`tools/visual_qa_check.py`, `docs/production/visual_qa/visual_qa_contract.json` · `main`:
`CLAUDE.md`, `docs/design/CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.4,
`docs/project_art_plan/BESTIARY_BODY_CONTRACTS.md`, `CREATURE_QUALITY_V2_LIFE_LEAP.md`,
`FORGE_V_LIVING_STAGE.md`, `Ziptide/Packages/manifest.json` (no Animation Rigging package).
