# Sources Q — Research 2: Advanced Quest graphics

Used by `docs/research/aaa_production/02_ADVANCED_QUEST_GRAPHICS.md`. PR #131 sources (G-numbers) are
reused by ID and are listed in `docs/research/living_world/SOURCES.md` §G; they are not repeated here.
Every Q source below was opened with a fetch unless marked otherwise. "Description only" means the page
was opened but holds only a session abstract, not the talk.

## GPU vendors and platform

**Q2. Qualcomm, "Adreno GPU on Mobile: Best Practices" (Snapdragon Game Developer Guide, docs.qualcomm.com) [FACT-DOC]**
URL: https://docs.qualcomm.com/bundle/publicresource/80-78185-2/topics/mobile_best_practices.md
- Medium precision "twice the performance"; avoid `discard` ("Early Z-rejection is disabled"), it can disable LRZ; alpha-to-coverage also disables early-Z; run discard shaders after opaque; early-Z rejects "up to 4x the drawn pixel fill rate"; triangles ≥4 px; ASTC sRGB; mipmaps coalesce fetches; anisotropic on average "less than double" isotropic, 16× worst case 16 times slower; "MSAAx2 is likely to be practically free"; branching cost order. First ~100k of 120k characters read.

**Q3. Android Developers, "Optimize with reduced precision" [FACT-DOC]**
URL: https://developer.android.com/games/optimize/vulkan-reduced-precision?hl=en
- What data suits 16-bit (local positions, small-range UVs, normals, colours) and what must stay 32-bit (world positions, large-range UVs); conversion costs; vectorise halves; HLSL `half` needs `-enable-16bit-types` with DXC. No speed-up numbers.

**Q40. Qualcomm OnQ blog, "The evolution of high-performance foveated rendering on Adreno" (July 2021) [DEV]**
URL: https://www.qualcomm.com/news/onq/2021/07/evolution-high-performance-foveated-rendering-adreno
- Per-tile reduced resolution; XR2 stores low-res tiles and upsamples at sample time (subsampled layout via VK_EXT_fragment_density_map); about 30–40% write-bandwidth saving on XR content.

**Q41. Andrew Gruber (Qualcomm), "Mobile GPU approaches to power efficiency" (HPG 2019 Hot3D) [DEV]**
URL: https://highperformancegraphics.org/wp-content/uploads/2019/hot3d/mobile_gpu_power_and_performance.pdf
- Binned rendering into on-chip tile memory; LRZ from binning; GMEM example 1 MB; in a measured game GPU and memory power were "about equally dominant"; ASTC and render-target compression as power features.

**Q4. Arm, "ASTC Textures" (OpenGL ES SDK for Android documentation) [FACT-DOC]**
URL: https://arm-software.github.io/opengl-es-sdk-for-android/astc_textures.html
- Table of all block footprints and bit rates (4×4 8.00 bpp … 12×12 0.89 bpp); every block is 16 bytes.

**Q5. Arm Community blog, "ASTC Does It – Part II: How to use it" [FACT-DOC]**
URL: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/astc-does-it---part-ii-how-to-use-it
- Iterate with fast compression, ship with thorough/exhaustive; normal-map preset maps angular-weighted X/Y to luminance and alpha; data masking for non-colour channels; test quality visually.

**Q51. Pete Harris (Arm), "Vulkan best practices for mobile" (Vulkanised 2025 slides) [DEV]**
URL: https://www.vulkan.org/user/pages/09.events/vulkanised-2025/T18-Pete-Harris-Arm-MobileBestPractices.pdf
- Alpha testing reduces occluders and weakens hidden-surface removal; non-opaque/alpha draws after opaque; optimise tile-memory life cycle and load/store/resolve; mobile performance "increasingly about bandwidth efficiency". Mali-focused.

**Q42. Arm Community blog, "Clustered volumetric fog" [DEV]**
URL: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/clustered-volumetric-fog
- Ray-march pass plus two blur passes at 1/16 resolution, blue-noise jitter, temporal reprojection, depth/history reads; no timings; no VR discussion. Used as the reason true volumetrics stay off Quest.

**Q18. Arm Community blog, "Refraction based on local cubemaps" [DEV]**
URL: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/refraction-based-on-local-cubemaps
- Snell refraction then box-projection against the probe bounds; combine with reflection from the same cubemap; two passes for hollow objects; static environment only; no measured numbers.

**Q19. Arm Community blog, "Combined reflections: stereo reflections in VR" [DEV]**
URL: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/combined-reflections-stereo-reflections-in-vr
- One reflection image for both eyes is spotted by users; per-eye reflection vectors for local cubemaps; per-eye planar reflection cameras add a pass; debug with per-eye colours.

**Q52. Arm Community blog, "Achieving high quality mobile VR games" [DEV]**
URL: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/achieving-high-quality-mobile-vr-games
- Stereo reflections need per-eye vectors; runtime shadows "a performance killer" in mobile VR; reports nDreams' guidance to keep movement near 1.5 m/s (used only for the test-route speed).

## Meta

**Q14. Meta, "Monitor performance with OVR Metrics Tool" (Unity docs) [FACT-DOC]**
URL: https://developers.meta.com/horizon/documentation/unity/ts-ovrmetricstool/
- Metrics list (app GPU time, GPU utilisation, CPU/GPU level, stale/early frames, foveation level, eye buffer, power, memory; with the GPU profiler: fill %, shader instructions, texture stalls, filtering); CSV recording path; ADB broadcast commands (`ENABLE_CSV`, `ENABLE_OVERLAY`, etc.).

**Q15. Meta blog, "How to level up your profiling with RenderDoc for Oculus" [DEV]**
URL: https://developers.meta.com/horizon/blog/how-to-level-up-your-profiling-with-renderdoc-for-oculus/
- Render-stage (tile timeline) trace for loads/stores; foveated peripheral bins appear merged; duration timer measures render passes since per-draw queries don't work on tiled mobile GPUs; 49 performance counters; profiling-mode caveats.

**Q16. Meta, "Compare devices" (Horizon essentials) [FACT-DOC]**
URL: https://developers.meta.com/horizon/essentials/compare-devices
- Quest 3S: XR2 Gen 2, 8 GB, 1832×1920 per eye (20 PPD), 120 Hz. Quest 3: 2064×2208 (25 PPD).

**Q27. Meta, "Application SpaceWarp" (OS concept page, Unity docs) [FACT-DOC]**
URL: https://developers.meta.com/horizon/documentation/unity/os-app-spacewarp/
- Low-res motion-vector + depth pass (Quest 2 example 368×400 vs 1440×1584 eye buffer), "almost free"; memory ~18 MB on Quest 3; transparency, fast rotation and plain backgrounds artefact; non-MV materials stutter; UI on a separate compositor layer; controller latency may rise; `debug.oculus.MVOverlay`.

**Q29. Meta blog, "Save GPU with eye tracked foveated rendering" [DEV]**
URL: https://developers.meta.com/horizon/blog/save-gpu-with-eye-tracked-foveated-rendering/
- ETFR introduced for Quest Pro; savings depend on content and help fragment-heavy apps; Red Matter 2 developer reported a 33% pixel-density increase.

**Q36. Meta, "Rendering" (VR best practices) [FACT-DOC]**
URL: https://developers.meta.com/horizon/resources/bp-rendering
- Normal mapping "much less compelling" in stereo because it lacks binocular disparity and motion parallax; recommends parallax mapping for fine detail such as brick or cobblestone.

**Q45. Meta blog, "Art direction for all-in-one VR performance" [DEV]**
URL: https://developers.meta.com/horizon/blog/art-direction-for-all-in-one-vr-performance/
- Baked lighting over dynamic shadows; alpha-card foliage and hair cause overdraw; full-screen effects (real-time AO, bloom, tonemap, outlines) to "almost always be avoided"; Quest 2 triangle range 750k–1M.

**Q20. Meta blog (Darkwind Media), "Occlusion culling for mobile VR – Part 1: Developing a custom solution" [DEV]**
URL: https://developers.meta.com/horizon/blog/occlusion-culling-for-mobile-vr-developing-a-custom-solution/
- Republique (Gear VR/Go): precomputed visible sets per camera from colour-ID cubemaps (6 × 512²); transparent renderers as occludees only; "closet" boxes with projected cubemaps for distant doorways; no ms figures.

**Q21. Meta blog (Darkwind Media), "Occlusion culling for mobile VR – Part 2: Moving cameras and other insights" [DEV]**
URL: https://developers.meta.com/horizon/blog/occlusion-culling-for-mobile-vr-part-2-moving-cameras-and-other-insights/
- Cells and difference lists for moving cameras; 385 cubemaps processed in under 25 s; culled objects can't cast real-time shadows; LOD0 as occluder; data goes stale when static renderers change.

## Unity and Android XR documentation

**Q11. Unity Manual (6000.7), "LOD transitions (LOD Group)" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/lod/lod-group/lod-transitions-lod-group
- Enable LOD Cross Fade in the URP Asset and Fade Mode Cross Fade; `unity_LODFade` under `LOD_FADE_CROSSFADE`; Fade Transition Width; Animate Cross-fading duration trade-off. No cost figures. (Newer manual version than 6000.2; concept unchanged as far as checked.)

**Q12. Unity Manual (6000.3), "Strip LOD cross-fade shader variants" (URP) [FACT-DOC]**
URL: https://docs.unity3d.com/Manual/urp/shader-stripping-lod.html
- 2×2 Stencil dithering removes the cross-fade keyword, "around 50%" fewer variants, "slightly more processing time on the GPU"; falls back to alpha test with GPU instancing or Render Graph off.

**Q49. Unity Manual 6000.2, "Introduction to Mesh LOD" [FACT-DOC]**
URL: https://docs.unity3d.com/6000.2/Documentation/Manual/lod/mesh-lod-introduction.html
- LODs generated at import into the original mesh's index buffer; smaller memory than LOD Group; cross-fade requires the GPU Resident Drawer; skinned meshes deform LOD0; static batching/instancing use LOD0.

**Q13. Unity Manual 6000.2, "Adaptive Probe Volumes" (URP landing page) [FACT-DOC]**
URL: https://docs.unity3d.com/6000.2/Documentation/Manual/urp/probevolumes.html
- Per-pixel lighting from probes; the page says nothing on mobile, XR, per-vertex sampling or memory.

**Q22. Android Developers, "Optimize GPU rendering" (Android XR, Unity) [FACT-DOC]**
URL: https://developer.android.com/develop/xr/unity/performance/gpu-rendering
- GPU Resident Drawer for many objects sharing a mesh (Keep All BRG variants, Forward+); GPU occlusion culling needs Render Graph; Optimize Buffer Discards (Vulkan); front-to-back ordering experiment default off. Android XR, same Unity/OpenXR stack.

**Q23. Unity Manual (6000.7), "GPU Resident Drawer performance" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/in-urp/reduce-draw-calls-urp/reduce-rendering-work-on-cpu/gpu-resident-drawer-performance
- "improves CPU performance, but it slightly increases GPU workload"; "Lower-end mobile or VR platforms experience this effect more strongly"; merged draws can raise overdraw; disable static batching.

**Q24. Unity Manual 6000.2, "Simple Lit shader" (URP) [FACT-DOC]**
URL: https://docs.unity3d.com/6000.2/Documentation/Manual/urp/simple-lit-shader.html
- Inputs; turning off Specular Highlights renders faster; several properties create variants that cost SRP Batcher batches. No shading model named.

**Q25. Unity Manual 6000.0, "Single-pass instanced rendering and custom shaders" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.0/manual/xr/graphics/stereo-rendering/single-pass-instancing.md
- Required stereo macros; URP doubles instance counts for normal draws but not indirect draws; eye-colour debug shader.

**Q26. Unity Manual 6000.0, "Configure mipmap streaming" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/textures/texture-loading/texture-streaming/configure
- Memory budget includes non-streamed textures; Max Level Reduction; per-camera bias; measure with `Texture.desiredTextureMemory` in a player build.

**Q28. Unity OpenXR 1.15, "SpaceWarp shaders" [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.xr.openxr@1.15/manual/features/spacewarp/spacewarp-shaders.html
- Custom shaders need `_XRMotionVectorsPass`, an `XRMotionVectors` pass, stencil write, `ObjectMotionVectors.hlsl`; URP Lit/Unlit/Complex Lit/Simple Lit/Baked Lit and Shader Graph Lit/Unlit support it.

**Q34. Unity Manual (6000.7), "Particles Unlit shader" (URP) [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.7/manual/materials-and-shaders/built-in/shaders-in-universalrp/reference/particles-unlit-shader
- Flip-Book Blending "might reduce performance"; Soft Particles, Camera Fading and Distortion each "works only if you enable Depth Texture".

**Q37. Unity Manual (6000.7), "Directional lightmap mode" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.7/manual/lighting-overview/direct-and-indirect-lighting/lightmapping/configure-lightmapping-settings/directional
- Second texture holds dominant direction plus directionality factor; more memory and bake time; diffuse only; set per Lighting Settings asset; additively loaded scenes must share the mode.

**Q38. Unity Manual 6000.1, "Lit shader" (URP) [FACT-DOC]**
URL: https://docs.unity3d.com/6000.1/Documentation/Manual/urp/lit-shader.html
- Detail Inputs (mask, overlay-blended base, detail normal, tiling); Height Map uses parallax mapping and affects batching.

**Q39. Unity Shader Graph 17.1, "Parallax Mapping node" [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.shadergraph@17.1/manual/Parallax-Mapping-Node.html
- "single step process that does not account for occlusion".

**Q43. Unity Manual 6000.2, "SRP Batcher" [FACT-DOC]**
URL: https://docs.unity3d.com/6000.2/Documentation/Manual/SRPBatcher.html
- Reduces CPU preparation and render-state changes for same-variant draws; does not reduce draw count; use few variants.

**Q44. Unity Manual (6000.7), "Choose a texture format by platform" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.7/manual/materials-and-shaders/textures/textures-getting-started/texture-compression-formats/texture-choose-format-by-platform
- ASTC most flexible for Android LDR; ASTC HDR the only compressed HDR on Android; devices without ASTC decompress to RGBA32.

**Q50. Unity Visual Effect Graph 17.2, "System requirements" [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.visualeffectgraph@17.2/manual/System-Requirements.html
- Needs compute shaders and SSBOs; no OpenGL ES; URP support not out of preview; not out of preview on mobile platforms.

## Papers, talks and technical posts

**Q1. Ben Golus, "Anti-aliased alpha test: the esoteric alpha to coverage" (Medium, 2017) [DEV]**
URL: https://bgolus.medium.com/anti-aliased-alpha-test-the-esoteric-alpha-to-coverage-8b177335ae4f
- A2C maps alpha to MSAA coverage; sharpen with `(a − cutoff)/max(fwidth(a), 0.0001) + 0.5`; fix mip thinning with mip-scaled alpha (~0.25) or precomputed coverage mips; alpha blending looks wrong in VR.

**Q35. Ben Golus, "Sharper mipmapping using shader based supersampling" (Medium) [DEV]**
URL: https://bgolus.medium.com/sharper-mipmapping-using-shader-based-supersampling-ed7aadb47bec
- Mip bias plus 4-tap derivative-offset supersampling for VR text; 0.15–0.6 ms extra on a GTX 970 at 1080p; warns mobile may pay much more.

**Q6. Natalya Tatarchuk (ATI), "Practical parallax occlusion mapping" (SIGGRAPH 2006 Advances course slides; I3D 2006 paper) [STUDY]**
URL: https://www.advances.realtimerendering.com/s2006/Tatarchuk-POM.pdf
- Linear search, dynamic sample count by angle (8–50 samples in the demo), mip-based fade to normal mapping, incorrect silhouettes, pixel depth output disables Hi-Z; 2006 Radeon figures (255 vs 32 fps for POM low-poly vs normal-mapped high-poly).

**Q7. Terry Welsh, "Parallax mapping with offset limiting: a per-pixel approximation of uneven surfaces" (Infiscape, 2004) [STUDY]**
URL: https://page.mi.fu-berlin.de/block/htw-lehre/wise2012_2013/bel_und_rend/skripte/welsh2004.pdf
- `T' = T + h_sb · V.xy` without dividing by V.z; one extra height read, ~6 instructions; no occlusion or silhouettes; artefacts on steep heights.

**Q8. Yusuke Tokuyoshi and Anton S. Kaplanyan, "Stable geometric specular antialiasing with projected-space NDF filtering" (JCGT 10(2), 2021) [STUDY]**
URL: https://www.jcgt.org/published/0010/02/02/paper-lowres.pdf
- Isotropic normal-based filter `α̅² = α² + min(σ²(‖∂n‖²…), κ)` with σ² = 1/(2π), κ = 0.18; ~0.1 ms for the normal-based isotropic variant (RTX 2080, 8K; desktop).

**Q9. Alex Vlachos (Valve), "Water flow in Portal 2" (SIGGRAPH 2010 Advances course) [DEV]**
URL: https://www.advances.realtimerendering.com/s2010/Vlachos-Waterflow(SIGGRAPH%202010%20Advanced%20RealTime%20Rendering%20Course).pdf
- Flow maps (Houdini-generated), two half-phase layers, noise to hide pulsing, strength scaled by speed; +2 fetches and ~21 ALU vs two scrolling normal maps; 17% fewer wrong turns in L4D2 playtests.

**Q10. Inigo Quilez, "Fog" (iquilezles.org article) [DEV]**
URL: https://iquilezles.org/articles/fog/
- Exponential fog; sun-direction tint; separate extinction/in-scatter per channel; closed-form height fog integral.

**Q33. Natalya Tatarchuk (ATI), "Artist-directable real-time rain rendering in city environments" (SIGGRAPH 2006 Advances course slides, ToyShop) [STUDY]**
URL: https://advances.realtimerendering.com/s2006/Tatarchuk-Rain.pdf
- Wet materials, puddle masks blending normals with Fresnel, shared ripple sim, glass droplets, halos via fin quads; particles were the costly part; desktop 2006 hardware.

**Q46. Joost van Dongen, "Interior mapping: rendering real rooms without geometry" (Game Developer blog repost) [DEV/STUDY]**
URL: https://gamedeveloper.com/programming/interior-mapping-rendering-real-rooms-without-geometry
- Extends G50: atlas randomisation, lit variants, variable wall spacing, extra layers cost more, SimCity (2013) used atlas + varying depth, known visual faults.

**Q48. Renaldas Zioma (Unity), "Optimizing PBR for mobile" (SIGGRAPH 2015 Moving Mobile Graphics course notes) [DEV]**
URL: https://community.arm.com:443/cfs-file/__key/communityserver-blogs-components-weblogfiles/00-00-00-20-66/siggraph2015_2D00_mmg_2D00_renaldas_2D00_notes.pdf
- GGX over Blinn-Phong for mobile ALU; fused fitted V·F term; FP16 roughly 30–50% gain "not guaranteed"; epsilon warnings; relative performance table (Adreno 305 118%, Mali-T760 111%).

**Q31. Morten Olsen (Insomniac), "The Ultimate Trim: texturing techniques of Sunset Overdrive" (GDC 2015) [DEV] — description only**
URL: https://gdcvault.com/play/1022323/The-Ultimate-Trim-Texturing-Techniques
- Trim layout plus normal-map structure, UV script and variation shader credited with faster production, lower memory, better performance; no figures in the abstract.

**Q47. Adam Andrzejczak (Black Drakkar Games), "Squeezing Meta Quest 2 with Unreal Engine: a tech art talk" (GDC 2023) [DEV] — description only**
URL: https://gdcvault.com/play/1028856/Squeezing-Meta-Quest-2-with
- Interkosmos 2000 on Quest 2: "pseudo physically based rendering", dynamic shadow-casting lights, photorealistic Earth and stars from a moving shuttle, stable 72 fps.

**Q30. Unreal Engine tech blog, "Pushing the boundaries of mobile VR with stunning environments" (4 Nov 2019) [DEV]**
URL: https://www.unrealengine.com/en-US/tech-blog/pushing-the-boundaries-of-mobile-vr-with-stunning-environments
- HLOD with triangle culling from play-space, proximity-weighted atlasing, baking diffuse/specular/fog into textures for distant objects; ~150 draws and ~150k triangles quoted as Quest targets (Quest 1 era).

**Q32. Delt06, "vertex-ao" (GitHub, proof-of-concept Unity tool) [DEV]**
URL: https://github.com/Delt06/vertex-ao/blob/master/README.md
- Bakes per-vertex AO to vertex colours with tessellate/simplify stages; Sponza ~800k tris in 3.43 s on one laptop; single-submesh only.

## Hardware press

**Q17. UploadVR, "Quest 3S specs" [PRESS]**
URL: https://www.uploadvr.com/quest-3s-specs/
- XR2 Gen 2, 8 GB, Fresnel lenses and single LCD as on Quest 2, FOV 89–96° × 96°, default render 1680×1760. Its panel resolution is labelled an estimate and differs from Meta's Q16; Q16 is used for resolution.

---

**Count:** 52 Q sources (Q1–Q52), all opened; Q31 and Q47 are session abstracts only. Plus 39 PR #131
G sources reused by ID.

**Searched for but not found:** a paper titled "Fast Rendering of Detailed Surfaces" (named in the
assignment as an example); no matching paper surfaced in search, so it is not cited. Valve's GDC 2016
"Advanced VR Rendering Performance" slides were seen only as SlideShare/GDC Vault search results and a
Road to VR preview with no technical detail; not cited. Sébastien Lagarde's wet-surface blog posts were
not found in search; ToyShop (Q33) is used instead.
