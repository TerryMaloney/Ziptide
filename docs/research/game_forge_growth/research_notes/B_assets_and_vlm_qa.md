> Research note for `docs/research/game_forge_growth/` (2026-12-29). Written by a cloud Claude research pass; read `../02_RESEARCH_REPORT.md` first. Tags: (M) measured or published, (T) testimony, (I) inference. Nothing here is measured on Ziptide.

# Topic B: Asset minting, rigging/animation, Blender cleanup, VLM visual QA, kitbash props

Research date: 29 Dec 2026. Target: Unity 6 URP, Quest 3/3S, one PC with an RTX 3060 12 GB, budget tight.

Tags: **(M)** measured or published data (paper, benchmark, official spec or file size). **(T)** developer or vendor testimony (a claim with no independent measurement). **(I)** my inference. Vendor spec sheets count as (T) unless they are published file sizes or benchmark tables. **[pre-2023]** marks sources older than 2023.

---

## 1. Image-to-3D options

| Tool | Output and topology | Rig / animation | Licence and cost | Runs on 12 GB? |
|---|---|---|---|---|
| **Tripo (P2.0, Rig v3.0)** | Quads 500 to 25k faces, tris 500 to 50k. FBX keeps the quads; GLB may triangulate them (T) [1] | Auto-rig types: biped, quadruped, hexapod, octopod, avian, serpentine, aquatic. Biped bone naming can be Mixamo or Unity (T) [2]. Presets: biped idle/walk/run/jump/slash/shoot/hurt/fall/turn; quadruped, hexapod and octopod get **walk only**; serpentine and aquatic get "march". `animate_in_place` flag (T) [3] | Free plan outputs are **not** licensed for commercial use (T) [1]. Rig via reseller API costs $0.25/model (T) [2] | Cloud only |
| **Meshy (meshy-7.x)** | Remesh, UV unwrap and retexture are separate API steps. PBR maps: base colour, normal, metallic, roughness, emission (T) [4][5] | Humanoid, "Quadruped Dog", and Smart Rig (beta) for creatures and robots. Smart Rig **cannot use the animation library** and exports GLB only. No tail or face bones (T) [6]. Claims 600+ animation presets; Unity 6/URP plugin needs Pro plan (T) [5] | API needs Pro plan. Credits: image-to-3D 20 to 35, remesh 5, rig 5, animation 3 per action, video-to-motion 5 per second (T) [4]. Free-plan assets are CC BY 4.0 (T) [5] | Cloud only |
| **Hyper3D Rodin Gen-2** | Quad presets 4k/8k/18k/50k; tri presets 2k to 500k (default 500k tris). `TAPose` flag for rig-friendly pose. PBR or baked shading (T) [7] | No rig in the fal.ai listing | $0.40 per generation on fal.ai; HighPack (4K textures) bills 3x (T) [7] | Cloud only |
| **Hunyuan3D 2.0 / 2mini** | Shape plus texture models; Blender add-on drives a local API server (T) [8] | None | Tencent community licence. **Territory excludes EU, UK and South Korea.** Licence needed above 1M MAU. Outputs may not be used to train other models (M, licence text) [9] | Vendor says 6 GB for shape, 16 GB for shape plus texture (T) [8]. `--low_vram_mode` flag exists but its savings are not documented (T) [8] |
| **Hunyuan3D 2.1** (Jun 2025) | Production PBR texturing (T) [10] | None | Same licence family, same territory exclusion (M, licence text) [11] | Shape about 10 GB, texture about 21 GB, both about 29 GB (T) [10]. **On 12 GB, shape only** (I) |
| **Hunyuan3D 3.6** (Nov 2026) | 1k to 2M faces, PBR, separate quad-retopo, auto-rig, part-split and UV APIs (T) [12] | Auto-rig API | Cloud only, **no open weights** (T) [12] | No |
| **TRELLIS.2-4B** (Microsoft) | O-Voxel representation, 512³ to 1536³; PBR including opacity. Raw meshes "may contain small holes" and need post-processing (T) [13] | None | MIT (M) [13] | Official: 24 GB or more, Linux, tested on A100/H100. H100 timings 3 s / 17 s / 60 s (M) [13]. A community Windows fork **claims** 8 GB fits, with no timings published (T) [14] |
| **Stable Fast 3D** (2024) | UV-unwrapped mesh, material parameters, de-lit albedo, optional quad or tri remesh (T) [15] | None | Stability Community Licence, free under $1M annual revenue (T) [15] | 7 GB, about 0.5 s per asset (T) [15]. **Fits** (I) |
| **SPAR3D** (2025) | Point-cloud editing stage; the official page failed to load in this run, so no figures | None | Gated Hugging Face model; terms not verified | Not verified |

Takeaways:
- (I) For the Quest budget (1M tris per frame, 250 draw calls, from channel memory), Tripo P2.0 quads at 5k to 15k faces, or Rodin's 8k/18k quad presets, are the right range for hero creatures.
- (I) Nothing local in this list gives game-ready rigged quads; local models give a high-poly blob plus textures.
- (I) The cheapest workable hybrid: Tripo or Rodin for hero creatures (paid, commercial-cleared). Local Hunyuan3D 2.0/2.1 **shape-only** or SF3D for background props, then Blender remesh, UV and bake.
- (I) Hunyuan's EU/UK exclusion is fine in Oregon. It matters if the game is ever sold in the EU, because the licence bars *displaying* outputs outside the Territory. **Get a legal read before shipping Hunyuan-made assets to EU stores.**

## 2. Auto-rigging and animation

**Why creatures slide.** In channel memory, the PR #122 review found no rig/animation intake and enemies moved by position.
- (T) Tripo gives non-bipeds a single "walk" preset [3]; Meshy's Smart Rig gets no library animations [6].
- (I) So a hexapod or mech from either service arrives with at most one locomotion clip. Attack, hurt and idle clips are missing, and the pipeline has to supply them.

**Cloud and free tools**
- **Mixamo** (M, official FAQ) [16]: free and royalty-free for games. The auto-rigger and library are "for bipedal humanoids only"; wings, tails and extra limbs may fail.
- **AccuRIG 2.0** (Jul 2025) (T) [17]:
  - Free, Windows only.
  - Body rig of 19 joints plus a finger rig, so effectively humanoid.
  - Export needs a free ActorCore account; about 32 motions are free.
  - Licence terms for games were not confirmed in the article.
- **Anything World "Animate Anything"** (2023, updated Apr 2024) (T) [18]:
  - Rigs quadrupeds, insects, fish and birds.
  - Meshes over 20k vertices are decimated first.
  - Free tier is about 4 models a month; Micro plan $50/month.
- **Rokoko Vision 3.0** video mocap (T) [19]:
  - Free tier: 30 s of processing per month, FBX only, **no custom-character retargeting**.
  - Basic plan, $10 to $12/month: 600 s, BVH export, retargeting.
  - Dual-camera and webcam capture have been removed.
- **FreeMoCap** (M, PyPI metadata) [20]: AGPLv3, version 1.8.2 (Apr 2026), alpha status. The project dates from 2021, so the project itself is [pre-2023]. Humans only.

**Local research models**
- **UniRig** (VAST, SIGGRAPH 2025) (M, README) [21]:
  - MIT licence; inference needs a GPU with **8 GB or more**, so it fits on a 3060.
  - Outputs skeleton plus skin weights as FBX.
  - Caveats: the full paper checkpoints are "not yet released"; skinning degrades if tail or wing bones are missing.
- **Puppeteer** (Seed3D, NeurIPS 2025 spotlight) (T) [22]:
  - Rigs, skins and animates from a **guide video** by differentiable optimisation; FBX export.
  - Checkpoints and 59.4k-rig dataset are released.
  - No licence or VRAM figure stated.
- **HY-Motion 1.0** (Tencent, Dec 2025) (T) [23]:
  - Text-to-motion, 1.0B parameters; Lite version 0.46B.
  - Output: SMPL-H 22-joint **human** skeleton. Licence and VRAM not stated in the source.
- **X-MoGen** (2025) (M, paper) [24]: one text-to-motion model for humans and 115 animal species on a 25-joint skeleton. No code release is mentioned.
- **Not verified in this run:** MDM (2022) [pre-2023], MotionGPT (2023), RigNet (2020) [pre-2023], Move.ai, Plask. All are humanoid or academic.

**Procedural animation in Unity (recommended for mechanical creatures)**
- **Animation Rigging package** (M, docs) [25]: 12 constraints, including Two Bone IK, Chain IK, Multi-Aim, Damped Transform and Twist Chain.
- **Spider reference project** (T) [26] shows the full recipe:
  - Sphere-cast foot targets.
  - Per-leg CCD IK.
  - A step manager with alternating-tetrapod gait.
  - Body height and tilt from leg heights.
  - That repo is Asset-Store licensed, so treat it as reference only.
- (I) For SpikeStalker (mechanical biped) and drones, procedural IK legs plus a small set of authored attack/stun/defeat clips probably fixes "sliding" faster than any AI animation service. Feet are planted by raycast, so they can't slide.
- (I) Cost on Quest: one constraint job per creature per frame. **Not measured; profile it on device.**

## 3. Headless Blender cleanup recipe

Operators below are from the Blender API docs (M) [27]: `remove_doubles(threshold)`, `normals_make_consistent()`, `dissolve_degenerate()`, `delete_loose()`, `fill_holes(sides=0)`, `tris_convert_to_quads()`. `quadriflow_remesh` exists but was not on the fetched page; its signature is unverified.

Suggested order (I unless cited):
1. **Import, then apply transforms.** Set the origin to the feet or base centre. Scale so the bounding-box height equals the Story Bible height. Forward axis -Y in Blender maps to +Z in Unity.
2. **Clean:** merge by distance, dissolve degenerate faces, delete loose geometry, fill holes, recalculate normals outward.
3. **Remesh**, if the source is a triangle soup:
   - Voxel remesh, then the Decimate modifier (collapse) to the target face count.
   - Or QRemeshify, a free add-on (QuadWild Bi-MDF solver, Blender 4.2+, recommended under 100k tris) (T) [28].
   - QuadriFlow is built in. Blender's tracker shows past failures on some models, so add a fallback.
4. **UV:** `uv.smart_project`, pack, then bake the high-poly to the low-poly (normal and base colour) in Cycles.
5. **LODs:** Decimate modifier at about 50% and 25% copies named `Name_LOD0/1/2`. Unity auto-builds a LOD Group from `_LODX` suffixes on FBX import (M, Unity manual) [29].
   - Alternative: Unity's Mesh LOD auto-generates LODs at import (M) [30].
   - Mesh LOD does **not** reduce skinning cost: skinned meshes always deform LOD0, and simplification ignores skin weights. So for creatures, keep Blender-made LODs (I).
6. **Sockets:** add empties named `SOCKET_<role>` (for example `SOCKET_muzzle`, `SOCKET_voice`) and `COL_` empties. This matches the existing COL_-as-empties decision in channel memory. FBX exports empties as nulls, and Unity imports them as child transforms (I).
7. **Export:** FBX with "Apply Transform", or glTF. Write a JSON export report; PR #124 already has the producer, per channel memory.
8. **Contact sheet:** run `blender -b file.blend -P render_sheet.py -- args`.
   - Six cameras (front, back, left, right, top, three-quarter) plus a turntable.
   - Two passes: shaded (EEVEE) and wireframe (a Wireframe modifier or Freestyle pass, or a matcap with overlay).
   - Tile the passes into one PNG with Pillow.
   - EEVEE in background mode works with a signed-in Windows desktop GPU session. It is not supported on *headless* Windows, and EGL on Linux works from Blender 3.4. Check the log for llvmpipe, which means software rendering (T, render-farm vendor citing Blender docs) [31].
   - Six RGB views is also what the 3D-DefectBench study found sufficient (M) [34].

## 4. Vision-language model QA

**Published reliability of VLM judges**
- **GPTEval3D** (CVPR 2024) (M) [32]:
  - Method: GPT-4V judged pairwise multi-view RGB plus normal renders.
  - Average Kendall τ with humans 0.710, versus CLIP-S 0.568. Pairwise agreement 0.789 versus CLIP 0.693.
  - Authors report position bias and hallucination.
- **3DGen-Bench** (2025) (M) [33]:
  - About 68k human pairwise votes.
  - Image-to-3D agreement: a CLIP-based 3DGen-Score 0.767; the MLLM 3DGen-Eval 0.731; GPTEval3D 0.670; plain CLIP similarity **0.531**, near chance.
  - Normal-map renders help judge geometry.
- **3D-DefectBench** (Jul/Oct 2026) (M) [34]:
  - 12 VLMs, 9 binary defects, 84 pipeline designs.
  - Model choice dominates. Six-view RGB is as good as denser views or depth/normal inputs.
  - Best VLM still trails trained humans. Texture defects are hardest. Binary judges catch most *severe* defects.
- **Cross-model VLM-judge protocol** (Jun 2026) (M) [35]:
  - 24-view render rig; each pair judged in both orders, keeping only order-consistent verdicts.
  - Two judge families agree at Cohen's κ = 0.66.
  - Render-space CLIP similarity was **at chance**; geometry-validity stats only work when the defect is visually obvious.
  - No human-agreement figure is in the abstract.
- **VLM shape recognition** (2025) (M) [36]: models are well below humans on shape, worse on abstract or rotated shapes. Raw CLIP and DINOv2 are poor on hard cases (DINOv2 about 0.35 to 0.40 on textured shapes).

**What fits on 12 GB**
- Qwen3-VL-8B-Instruct GGUF, Apache-2.0 (M, file sizes) [37]: Q4_K_M is 5.03 GB, Q8_0 is 8.71 GB; vision projector is 0.75 to 1.16 GB.
- llama.cpp supports Qwen3-VL GGUFs since 30 Oct 2025 (T) [38].
- (I) Q4_K_M plus projector is about 6 GB of weights, which leaves room for a short context on 12 GB. It **cannot** share the GPU with Hunyuan shape generation (about 10 GB), so serialize the jobs.
- Not verified here: Qwen2.5-VL, InternVL, LLaVA, Florence-2, Moondream, Gemma 3 VRAM and licences.

**Recommended QA gate design (I, built from the evidence above)**
1. **Deterministic checks first** (free, exact): tri count, bone count, required clips, sockets, non-manifold edges, bounding-box height, UV overlap. These extend the PR #124 checker.
2. **Silhouette IoU**:
   - Mask the concept art with BiRefNet through rembg. Cloudflare's test: BiRefNet IoU 0.87 / Dice 0.92, the best all-rounder of those tested (M) [39].
   - Render a flat-black front orthographic silhouette from Blender at the same framing, then compute IoU.
   - Use it to catch gross failures (missing limbs, wrong proportions), not taste. The pass threshold must be calibrated on about 20 hand-labelled assets; **no published number exists for this use**.
3. **Local VLM binary checklist**:
   - Qwen3-VL-8B gets the six-view sheet plus the concept image.
   - Ask yes/no defect questions: floating parts, missing limb, texture smear, wrong colour family, "does view N match concept".
   - Run each comparison in both orders and keep consistent answers only [35].
   - Auto-retry generation on severe flags.
4. **Do not use CLIP similarity as a pass/fail score.** It measured at or near chance in two of the studies above [33][35].
5. Log every human override as a labelled example, to calibrate the judge against Terry's own taste [34].

## 5. Kitbash and shader-parameter styling for background props

- **Blender Studio "Dogwalk"** (Mar 2025) (T) [40]:
  - World assembled in Blender from prefixed collections (LI library, SL set layers, SE sets) exported as glTF.
  - Geometry Nodes generated paths and water from curves.
  - Export largely automated; rocks and trees still hand-placed.
  - (I) The prefix-plus-collection convention maps directly onto Story Bible IDs.
- **Per-object variation in URP**:
  - A `MaterialPropertyBlock` makes a renderer **SRP-Batcher-incompatible** (M, Unity manual) [41].
  - Unity 6.3 adds **Renderer Shader User Value**: one 32-bit uint per renderer, read in Shader Graph via `unity_RendererUserValue` in a Custom Function node.
  - It works with SRP Batcher and the GPU Resident Drawer. Unity's own benchmark showed it about 5x faster than per-renderer materials (T, Unity staff post) [42].
  - (I) Pack the variation into that uint: tint index into a palette texture, roughness, emissive and weathering levels. The Story Bible palette becomes a 1-row LUT texture. **Needs a move to Unity 6000.3.** That move is already an open decision in channel memory; the repo is on 6000.2.9f1.
- **Trim sheets and decals:** no primary source checked in this run. (I) Standard practice: one trim-sheet material per biome, so kitbash parts UV'd onto it share one material and batch well. That suits the 250-draw-call budget.

## Gaps and cautions
- No independent measurement of Tripo or Meshy topology quality or rig-success rate was found. The DigitalProduction reviewer says so explicitly [1].
- 12 GB feasibility of the TRELLIS.2 fork, Hunyuan texture low-VRAM mode, SPAR3D and Puppeteer is unmeasured.
- The Quest runtime cost of procedural IK per creature is unmeasured.

## Sources
1. https://digitalproduction.com/2026/09/29/tripo-p2-0-put-quad-mesh-generation-to-the-test/
2. https://wavespeed.ai/docs/docs-api/tripo3d/rig
3. https://developers.tripo3d.com/en/docs/animations-retarget
4. https://docs.meshy.ai/api/pricing
5. https://www.meshy.ai/blog/ai-3d-models-for-unity-official-meshy-plugin-2026
6. https://docs.meshy.ai/en/webapp/guides/3d-model/rigging
7. https://fal.ai/models/fal-ai/hyper3d/rodin/v2/llms.txt
8. https://github.com/Tencent/Hunyuan3D-2
9. https://huggingface.co/tencent/Hunyuan3D-2/blob/main/LICENSE
10. https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-2.1/main/README.md
11. https://gitserver.onethingai.com/ai-models/Hunyuan3D-2.1/raw/branch/main/LICENSE
12. https://www.i-scoop.eu/tencent-hy3d-3-6/
13. https://huggingface.co/microsoft/TRELLIS.2-4B/blob/main/README.md
14. https://github.com/IgorAherne/TRELLIS.2-stableprojectorz
15. https://stability.ai/news/introducing-stable-fast-3d
16. https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html
17. https://www.cgchannel.com/2025/07/rig-and-animate-3d-characters-for-free-with-accurig-2-0/
18. https://www.cgchannel.com/?p=150924
19. https://rokoko.com/products/video
20. https://pypi.org/project/freemocap
21. https://github.com/VAST-AI-Research/UniRig
22. https://raw.githubusercontent.com/Seed3D/Puppeteer/main/README.md
23. https://www.marktechpost.com/2025/12/31/tencent-released-tencent-hy-motion-1-0-a-billion-parameter-text-to-motion-model-built-on-the-diffusion-transformer-dit-architecture-and-flow-matching/
24. https://arxiv.org/html/2508.05162v2
25. https://docs.unity3d.com/Packages/com.unity.animation.rigging@1.2/manual/ConstraintComponents.html
26. https://www.github.com/PhilS94/Unity-Procedural-IK-Wall-Walking-Spider
27. https://docs.blender.org/api/4.4/bpy.ops.mesh.html
28. https://80.lv/articles/this-free-blender-tool-converts-tris-to-quads
29. https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/lod/lod-group/lod-group-configure
30. https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/lod/mesh-lod/mesh-lod-introduction
31. https://irendering.net/eevee-next-headless-dilemma-cloud-render-farm-guide/
32. https://arxiv.org/html/2401.04092v2
33. https://arxiv.org/html/2503.21745v2
34. https://arxiv.org/abs/2607.10826
35. https://arxiv.org/abs/2606.18451
36. https://arxiv.org/pdf/2503.23062
37. https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct-GGUF/tree/main
38. https://unsloth.ai/docs/models/qwen3-vl-run-and-fine-tune
39. https://blog.cloudflare.com/background-removal/
40. https://studio.blender.org/blog/dogwalk-assembling-the-world/
41. https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/in-urp/reduce-draw-calls-urp/srpbatcher/srpbatcher-incompatible
42. https://discussions.unity.com/t/renderer-shader-user-value-customize-your-visual-per-renderer/1682526
