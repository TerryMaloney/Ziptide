# 02 · Advanced Quest graphics: technique-by-technique for Quest 3S (Unity 6000.2 URP)

**Research 2 of the Pilot 61 AAA production pack.** For each technique: what it is, how to build it
in Unity 6000.2.9f1 / URP 17.2 / OpenXR on a standalone Quest 3S, short shader pseudocode, cost,
stereo behaviour, limitations, and an exact on-device check.

**Read first:** `docs/research/living_world/03_STANDALONE_VR_GRAPHICS.md` (PR #131). It already settles
configuration (Vulkan, multiview, no intermediate textures, MSAA start point, FFR, Forward on 6000.2),
base lighting choices, the first sketches for material fog, opaque toxic water, interior mapping, light
shaft cards and vertex-colour weathering, and the budget conflict. This document does not repeat those;
it cites them as `living_world/03 §n` and goes one level deeper.

**Labels.** [FACT-DOC] official documentation · [DEV] developer testimony · [STUDY] academic or measured
· [PRESS] journalism · [INF] this research's inference · [REC] this research's recommendation. Sources:
`sources/SOURCES_Q.md` (Q-numbers) and PR #131's `SOURCES.md` (G-numbers).

**No ZIPTIDE frame was measured for this research.** Every millisecond, percentage or byte count below
is either quoted from its source (and is not a Quest 3S or ZIPTIDE result unless the source says so) or
is plain arithmetic from a cited format size, marked [INF]. Where no source gives a cost, the entry says
"no published figure" and names the §32 measurement that would produce one.

---

## 0. What this adds to living_world/03

| Area | living_world/03 had | This document adds |
|---|---|---|
| Shading model | Shader tiers (Unlit < Baked Lit < Simple Lit < Lit) | A specific cheap BRDF (Zioma's mobile GGX), FP16 rules, one-übershader variant plan (§1–§2, §27) |
| Lightmaps | Directional vs non-directional "measure it" | What directional data is for, the per-Lighting-Settings constraint, how to use it with normal maps (§3) |
| Probes | "APV not yet" | What 6000.2's APV docs do and do not say; probe density rules (§4) |
| Surface detail | Detail normals within 2 m (one line) | Vertex AO, cavity, detail normals, trim sheets, bump-offset vs POM with costs from the papers (§5–§9) |
| Windows | Sketch of interior mapping | The repo already has `ZiptideInteriorMapping.shader`; upgrade path (§10) |
| Fog | Material fog sketch | Analytic height fog, split extinction/in-scatter, why volumetric fog stays out (§11) |
| Water | Opaque two-normal-map water | Flow maps with Valve's published cost, shoreline without a depth texture, tide (§15) |
| New | — | Steam, wet surfaces, glass, decal cost, LOD cross-fade cost on tilers, Mesh LOD, occlusion (PVS), ASTC memory maths, overdraw/alpha rules on Adreno, texture bandwidth, SpaceWarp shader contract (§12–§31) |
| Method | "Verify on a Quest 3S" list | One repeatable A/B protocol every technique uses (§32) |

---

## 1. Platform facts that shape every technique

| Fact | Source | Consequence for ZIPTIDE |
|---|---|---|
| Quest 3S: Snapdragon XR2 Gen 2 (same chip as Quest 3), 8 GB RAM, panel 1832×1920 per eye at **20 PPD** (Quest 3: 2064×2208, 25 PPD) | [Q16 FACT-DOC] | Same GPU as Quest 3, fewer display pixels. Texture detail that only shows above ~20 PPD is wasted on 3S [INF]. |
| Quest 3S uses Fresnel lenses and the Quest 2 panel design; FOV 89–96° × 96° | [Q17 PRESS] | Fresnel lenses add glare on high-contrast edges [INF; general Fresnel-lens behaviour, not measured here]. Bright emissive on black (Dry Cistern) needs a 3S headset check, not a Quest 3 one. |
| Default eye buffer at render scale 1.0: 1680×1760 per eye on Quest 3 and 3S | [G4 FACT-DOC] | ~2.96 M pixels per eye, ~5.9 M per frame before MSAA [INF arithmetic]. Per-pixel cost dominates. |
| Tile memory (GMEM) about 2 MB on XR2 Gen 2 | [G13 FACT-DOC] | Anything that forces a tile to leave GMEM (resolve, copy, depth read) costs bandwidth. |
| Adreno: medium precision runs at "twice the performance" and is more power-efficient | [Q2 FACT-DOC] | FP16 by default in every ZIPTIDE shader (§27). |
| Adreno: `discard` disables early-Z and can disable LRZ; alpha-to-coverage also disables early-Z | [Q2 FACT-DOC], [G45] | Alpha test is not free on this GPU (§28). |
| On a measured mobile game, memory power was about as large as GPU power | [Q41 DEV, Qualcomm] | Bandwidth (textures, resolves) is a battery and thermal cost, not only a frame-time cost. |
| Foveated rendering on Adreno lowers resolution per tile; the subsampled layout typically saves 30–40% write bandwidth on XR content | [Q40 DEV, Qualcomm] | FFR is a bandwidth tool as well as a shading tool (§25). |

---

## Part A · Shading foundations

### 1. Lightweight PBR

**What.** A physically-motivated but cheaper shading model than URP Lit. Three options in rising cost:
(a) baked diffuse × albedo, plus a reflection-probe term for shine; (b) (a) plus one analytic highlight
from a single "key" direction; (c) URP Simple Lit or Lit.

**Evidence.**
- URP Lit is "the most computationally heavy shading model in URP"; Simple Lit is for "when performance
  is more important than photorealism" [G39 FACT-DOC]. Simple Lit's own page names no shading model, but
  says disabling Specular Highlights "can make the shader render faster" and that several toggles create
  variants that cost SRP Batcher batches [Q24 FACT-DOC].
- Unity's mobile BRDF talk (Zioma, SIGGRAPH 2015): GGX replaces normalised Blinn-Phong because it needs
  only simple ops and one reciprocal (no EXP/LOG); visibility and Fresnel are fused into one fitted
  function of L·H and roughness, accurate for dielectrics, less so for metals; FP16 is recommended,
  quoted at roughly 30–50% gain "not guaranteed". Relative performance vs a Blinn-Phong+Smith baseline:
  Adreno 305 118%, Mali-T760 111% [Q48 DEV]. These are 2015 phones, not XR2.
- Shipped Quest evidence for "pseudo PBR": Interkosmos 2000's GDC 2023 talk lists "pseudo physically
  based rendering" and dynamic shadow-casting lights at a stable 72 fps on Quest 2 [Q47 DEV,
  session description only]. Showdown cut lightmap directionality and used "Fully Rough" to cut
  instructions [G24 DEV].

**Unity 6 URP implementation [REC].** One hand-written HLSL shader, `Ziptide/Surface`, with three tiers
selected by `shader_feature_local`: `_TIER_BAKED` (option a), `_TIER_KEY` (option b), and hero props use
stock URP Lit. Static city and cistern geometry use `_TIER_BAKED`; anything within arm's reach that the
player studies (relay panel, skiff controls, held tools) uses `_TIER_KEY` or Lit.

```hlsl
// Ziptide/Surface, _TIER_KEY. FP16 throughout except positions.
half3  N   = NormalTS_to_WS(normalTS, TBN);
half3  V   = normalize(half3(_WorldSpaceCameraPos - posWS));      // per eye under multiview
half3  diff= SampleLightmap(uvLM, N) * albedo;                     // baked diffuse (§3)
half   r   = max(perceptualRough * perceptualRough, 0.002h);       // FP16-safe floor (Zioma: 1e-5 is too small)
half3  env = GlossyEnvironmentReflection(reflect(-V, N), posWS, perceptualRough, occl);
half3  F   = specColor + (1 - specColor) * pow(1 - saturate(dot(N, V)), 5); // Schlick, env only
half3  col = diff + env * F * _EnvStrength;
#ifdef _TIER_KEY
half3  H   = normalize(_KeyDir + V);
half   nh  = saturate(dot(N, H)), lh = saturate(dot(_KeyDir, H));
half   d   = nh * nh * (r*r - 1) + 1;
half   spec= (r*r) / (4 * d * d * max(lh*lh, 0.1h) * (r + 0.5h));  // mobile GGX-style fit (Zioma form)
col += spec * specColor * _KeyColor * saturate(dot(N, _KeyDir)) * keyShadowMask;
#endif
```

`_KeyDir`/`_KeyColor` are globals set once per world from the vista's sun (Lantern at dusk in W001) and
from the cistern's work lamps in W002. `keyShadowMask` comes from the lightmap's baked shadow (Subtractive
or Shadowmask, living_world/03 §3) so the highlight does not appear in shadow.

**Cost.** No published Quest figure for any option. Relative ranking [INF]: (a) costs a lightmap fetch,
a cubemap fetch and a few ALU; (b) adds roughly ten FP16 ALU ops (counted from the sketch, not from compiled code); Lit adds real-time light loops and more
samples. Measure with §32 variant set `shading_tier`.

**Stereo.** The specular and environment terms use the per-eye view vector, so highlights land at
slightly different places in each eye, which is what makes a surface read as glossy in stereo [INF from
Q19, which makes the same argument for reflections]. Never compute V from a single "centre eye".

**Limitations.** One key light only; metals look less accurate with the fused V·F fit [Q48]; specular
aliasing appears on normal-mapped surfaces (§24).

**Verify.** §32 A/B: `Ziptide/Surface _TIER_BAKED` vs `_TIER_KEY` vs URP Lit on the same 40 m canal
walkway. Pass: `_TIER_KEY` within 0.3 ms GPU of `_TIER_BAKED` at the route's worst frame, and a blind
in-headset pick (§32.6) prefers it.

### 2. Custom shader architecture (one übershader, not many)

**What.** A single ZIPTIDE shader family with a small, fixed set of local keywords, written once to be
SRP-Batcher-compatible, multiview-correct, FP16, SpaceWarp-ready and fog-aware.

**Evidence.**
- SRP Batcher cuts "the CPU time Unity requires to prepare and dispatch draw calls" for materials that
  share a shader variant; it does not reduce the draw count; "use as few shader variants as possible"
  [Q43 FACT-DOC]. All material properties in `UnityPerMaterial` [G32].
- Multiview needs `UNITY_VERTEX_INPUT_INSTANCE_ID`, `UNITY_VERTEX_OUTPUT_STEREO`, and in `vert`:
  `UNITY_SETUP_INSTANCE_ID`, `UNITY_INITIALIZE_OUTPUT`, `UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO`. URP
  doubles instance counts automatically for normal draws but **not for indirect draws**, which must
  double their own count [Q25 FACT-DOC].
- SpaceWarp-ready shaders need an `XRMotionVectors` pass (`LightMode = "XRMotionVectors"`), a hidden
  `_XRMotionVectorsPass` property, `ObjectMotionVectors.hlsl`, and a stencil write [Q28 FACT-DOC].
- Adreno branching cost, best to worst: specialisation constants, compile-time constants, uniforms,
  shader-modified values ("probably" both sides execute) [Q2 FACT-DOC].
- The repo's first custom shader, `Ziptide/Assets/Ziptide/Visuals/Shaders/ZiptideInteriorMapping.shader`,
  already follows the stereo and `UnityPerMaterial` rules (read for this research).

**Implementation [REC].** Keyword budget for `Ziptide/Surface`: `_TIER_BAKED/_TIER_KEY` ·
`_DETAIL` · `_PARALLAX` · `_WET` · `_EMISSIVE_SCROLL` · `LIGHTMAP_ON` (Unity) · `_FOG_HEIGHT`. Use
`shader_feature_local` (stripped when unused), never `multi_compile` for art toggles. Per-world effects
(fog colour, wetness, key light, tide height) are **global uniforms**, not keywords, so a world-state
change (LS-1) never changes variants. Add the `XRMotionVectors` pass now, even with SpaceWarp off, so
§26 is a switch, not a rewrite. Log variant count at build:
`ZIPTIDE: SHADER_VARIANTS shader=Ziptide/Surface count=… stripped=…`.

**Cost.** CPU: SRP Batcher saving is per draw; no Quest figure published. Build time and memory grow
with variant count [G41]. Measure: Frame Debugger "SRP Batch" count plus §32 CPU render-thread time.

**Stereo.** Use the eye-colour debug shader from [Q25] (green left, red right) on every new material
in a test scene; a material that is green in both eyes is broken.

**Limitations.** `MaterialPropertyBlock` per-renderer overrides break SRP batching [INF; G32 summary
flagged this as general knowledge, not page text]; use per-instance data via vertex colour or UV2
instead (§5, §8).

**Verify.** Build report variant count ≤ an agreed ceiling; Frame Debugger on device (development
build) shows consecutive city draws in one SRP batch; the eye-colour shader passes.

---

## Part B · Baked light that still reads as light

### 3. Directional lightmaps, used properly

**What.** Unity's Directional mode bakes a second texture holding "the dominant light direction, along
with a factor describing how much of the total light received comes from that dominant direction"
[Q37 FACT-DOC]. Its job is to let **normal maps** respond to baked light: without it, a normal-mapped
wall under a baked lamp looks flat.

**Evidence.** Two textures, so "the additional texture increases video memory requirements";
non-directional is "faster to decode" but quality drops; lightmaps are "used exclusively for diffuse
lighting", so no baked specular [Q37]. **The mode is set per Lighting Settings asset, and scenes loaded
additively must all use the same mode** [Q37]. Showdown turned directionality off to save instructions
[G24 DEV]; Meta's legacy Quest guide recommends non-directional [G18].

**Implementation [REC].**
- ZIPTIDE loads worlds with `LoadSceneMode.Single` today (`WorldTravelStation.cs`, read for this
  research), so per-world choice is possible: **Directional for W002 Dry Cistern** (wet stone, carved
  relief, few light sources: the dominant direction is meaningful), **non-directional for W001's far
  districts**. If streaming ever goes additive, the whole world must agree.
- Spend the direction texture on what normal maps need: use it to bend the baked diffuse, and to give the
  `_TIER_KEY` highlight a direction in rooms with no sun.

```hlsl
half4 dirTex = SAMPLE_TEXTURE2D(unity_LightmapInd, samplerunity_Lightmap, uvLM);
half3 dirWS  = dirTex.xyz * 2 - 1;                    // dominant direction, length = directionality
half  halfL  = dot(N, dirTex.xyz - 0.5h) + 0.5h;      // shape of URP's DecodeDirectionalLightmap (check source)
half3 diff   = bakedColor * halfL / max(1e-4h, dirTex.w);
// cheap baked "highlight" in a windowless cistern: reuse the dominant direction
half3 Hb = normalize(normalize(dirWS) + V);  half sb = pow(saturate(dot(N, Hb)), _BakedSpecPow) * length(dirWS);
```

**Cost.** Memory: one extra lightmap-sized texture per atlas [Q37]; with the same format and resolution
that roughly doubles lightmap memory [INF]. GPU: one extra fetch plus a few ALU [INF]. No Quest figure.
Measure: §32 `lightmap_mode` pair on W002 (rebake both), `dumpsys meminfo` graphics line delta.

**Stereo.** Baked diffuse is view-independent, so both eyes match. The baked-highlight trick is
view-dependent and therefore stereo-correct [INF].

**Limitations.** Directionality smears where two lights of similar strength meet (one dominant direction
cannot hold both) [INF from the definition in Q37]. Rebakes double in time [Q37: "an impact on baking
performance"].

**Verify.** §32 pair; visual pass if relief carvings in W002 read as raised in-headset at 1.5 m under
both a single work lamp and the RILL light. Memory delta logged as
`ZIPTIDE: PERF_AB technique=lightmap_dir mem_mb_delta=…`.

### 4. Light probes and Adaptive Probe Volumes

**What.** Probes store baked light at points so moving objects (players' hands, the skiff, workers,
creatures) sit in the same light as the lightmapped world.

**Evidence.** APV samples "per-pixel not per-object" [Q13 FACT-DOC]; Unity's 6000.2 APV pages say
nothing about mobile, XR, per-vertex sampling or memory [Q13]. The per-vertex APV quality option exists
on Unity's roadmap as released for mobile, with the warning that lower-end performance "may still require
further optimizations" [G36]. Classic Light Probe Groups are proven on Quest [G18, G23, G42].

**Implementation [REC].** Keep Light Probe Groups (living_world/03 §3). Go further on **placement**:
- Probes at **both sides of every light boundary** the player crosses (lamp pool edge, doorway, canal
  shadow line), 0.5–1 m apart there, sparse in uniform areas [INF: an object interpolates between its
  nearest probes, so a missing boundary probe smears light across the edge].
- Probes at **hand height and at skiff-deck height**, not only at floor level: held items are the most
  inspected lit objects in VR [INF].
- Large movers (the skiff, a crane arm): this research assumes URP has no Light Probe Proxy Volume
  support [INF: unconfirmed, see §34]; set an **Anchor Override** at the object's
  centre so it does not flicker as its pivot crosses a probe cell.

**Cost.** Classic probes: per-object SH, effectively free per pixel [INF]. APV: per-pixel sampling plus
data in memory; no published Quest figure. Measure: §32 `probe_mode` on a W002 scene baked both ways.

**Stereo.** None for SH probes (view-independent).

**Limitations.** Per-object probes light a long object with one colour; split long props.

**Verify.** Walk the job route holding the taser; in-headset check that the hand and tool never flash
bright-dark crossing a lamp edge (`ZIPTIDE: PROBE_POP pos=…` logged by a debug script that compares
SH luminance frame to frame above a threshold).

### 5. Vertex ambient occlusion

**What.** AO baked into a vertex-colour channel instead of a texture: contact darkening where walls
meet floors, under pipes, inside crates.

**Evidence.** Unity-side tooling exists (a proof-of-concept baker writes per-vertex AO to vertex colours,
tessellating first and simplifying after; Sponza ~800k tris baked in 3.43 s on one laptop) [Q32 DEV].
UE's mobile-VR HLOD pipeline bakes diffuse, specular and even fog into textures for distant objects [Q30
DEV]. Meta's art-direction guide calls real-time AO a full-screen cost to "almost always" avoid [Q45 DEV].

**Implementation [REC].** Bake in Blender (Cycles AO bake to a Color Attribute) at export, into the
**alpha** of the vertex colour, so living_world/03 §8's RGB weathering masks stay free. Mesh density
rule: a vertex every 0.25–0.5 m on large flat surfaces near the player, or AO blurs across the face
[INF: vertex AO is interpolated linearly between vertices]. Multiply only the **indirect/baked** term,
not the probe reflection.

```hlsl
half ao   = lerp(1, IN.color.a, _VertexAOStrength);
half3 col = diff * ao + env * F * lerp(1, ao, 0.5h);   // soften, don't kill, reflections in corners
```

**Cost.** One interpolator and one multiply [INF]. Memory: vertex colours are 4 bytes per vertex if
stored as UNorm8 [INF]. No published Quest figure; measure §32 `vertex_ao` (expect noise-level GPU delta).

**Stereo.** View-independent, both eyes match. It adds no depth cue beyond darkening; it does make
**contact** read, which Red Matter's developer ranks among depth cues worth adding [G59 DEV].

**Limitations.** Needs vertices where the shadow should be; on lightmapped static geometry it
double-counts AO that the lightmapper already baked. Use it on **dynamic and instanced props** (crates,
barrels, debris rafts, NPC carts), which get probes, not lightmaps.

**Verify.** In-headset at 1 m: a crate on the dock without vs with vertex AO; screenshot pair through
§32.6. GPU delta within noise.

### 6. Cavity maps

**What.** A small-scale occlusion mask (cracks, panel seams, rivet edges) used to darken grime into
crevices and to **lower specular** there, so seams don't glint.

**Evidence.** No Quest-specific source found. ASTC encoders treat non-colour data better when told to
("data masking" encodes each channel separately) [Q5 FACT-DOC].

**Implementation [REC].** Pack cavity into a channel of the trim sheet's mask texture (§8):
R = metal, G = cavity, B = detail-mask, A = smoothness. One texture fetch already happening.

```hlsl
half cav = mask.g;
albedo  *= lerp(_CavityDark, 1, cav);
smooth  *= cav;                       // seams go rough
F       *= cav;                       // and stop reflecting the probe
```

**Cost.** Zero extra fetches if packed [INF]. Encode the mask with an ASTC data/mask preset, not sRGB
colour [Q5, Q44: Unity sRGB vs linear import].

**Stereo.** Cavity-killed specular removes the brightest sub-pixel sparkles, which reduces shimmer [INF].

**Verify.** §32.6 side-by-side on the relay panel; pass if seams read without sparkle at 0.5–1 m.

### 7. Detail normals

**What.** A tiling, high-frequency normal map (scratches, pitting, concrete grain) layered over the
trim's broad normal, so surfaces hold up at arm's length.

**Evidence.** URP Lit's Detail Inputs: a mask (alpha), a detail base map blended in overlay mode, a
detail normal with strength, and its own tiling [Q38 FACT-DOC]. Meta's VR rendering guide: normal
mapping is "much less compelling when viewed in stereoscopic 3D" because it "does not account for
binocular disparity or motion parallax" [Q36 FACT-DOC].

**Implementation [REC].** In `Ziptide/Surface` `_DETAIL`: one 256² or 512² detail normal per material
family (metal, concrete, wood), whiteout blend, faded out by distance so it never shimmers far away.

```hlsl
half  fade = saturate((_DetailFadeEnd - dist) / (_DetailFadeEnd - _DetailFadeStart));  // e.g. 1.5 -> 3 m
half3 nD   = UnpackNormal(SAMPLE_TEXTURE2D(_DetailN, sampler_DetailN, uv0 * _DetailTile));
nD.xy     *= _DetailStrength * fade * mask.b;
half3 nT   = normalize(half3(nBase.xy + nD.xy, nBase.z * nD.z));   // whiteout blend
```

**Cost.** One extra fetch per pixel when on [INF]; with the fade, the fetch still happens unless the
whole draw is beyond the fade (branch on a uniform per draw, not per pixel [Q2]). Measure §32 `detail`.

**Stereo.** Per [Q36], detail normals add lighting cues but no depth; their value is in specular glints
moving with the head, which needs §1's per-eye V and §24's anti-aliasing.

**Limitations.** Adds shimmer at distance if not faded; worthless where there's no light variation
(fully baked, no specular) [INF].

**Verify.** §32 pair at the relay panel. Pass if the panel reads as metal at 0.5 m and no sparkle is
visible at 3 m (§32.6 sparkle check).

### 8. Trim sheets (and what to pack into them)

**What.** One texture set holding horizontal strips (beams, pipes, panel edges, rubber seals, rust
edges) that many meshes map onto. living_world/03 §4 recommends one per kit; this section adds the
production rules.

**Evidence.** Insomniac's GDC 2015 talk "The Ultimate Trim" credits a trim layout plus a specific
normal-map structure, a UV mapping script and a variation shader with faster production, lower memory
and better performance for a small art team [Q31 DEV; session description only, no figures]. Atlasing
cut Moss/IEYTD from 400–500 to 130 draws [G74]; Owlchemy atlases ~100 objects per texture [G63].

**Implementation [REC].**
- **Texel density lock:** one density for the whole kit (e.g. 512 px/m for walkway kit within reach,
  256 px/m for façades), set in Blender with a script and checked in the export report (PR #124's
  checker pattern) as `ZIPTIDE: TRIM_DENSITY asset=… px_per_m=… target=…`.
- **Pack masks:** metal / cavity / detail-mask / smoothness (§6) so one trim = albedo + normal + mask.
- **Variation without new textures:** vertex colour RGB = rust/grime/wet (living_world/03 §8), vertex
  alpha = AO (§5), UV2 = lightmap. UV3.x = a per-instance random value baked at export, used to hue-shift
  and offset grime so repeated modules differ.
- **Edge wear on the strip, not the mesh:** model 45° bevels and map them onto the trim's "worn edge"
  strip. Bevelled geometry also catches the probe highlight, which flat edges cannot [INF].

**Cost.** Fewer unique textures and materials = fewer SRP batches and less memory [Q31, G74]. No Quest
figure for ZIPTIDE; measure texture memory before/after with `Texture.desiredTextureMemory` [Q26] and
§32 CPU render time.

**Stereo.** None special.

**Limitations.** Trim-only surfaces look modular; break with mesh decals (§16) and unique hero pieces.

**Verify.** Export report density check passes; Frame Debugger shows a kit section in one SRP batch;
§32.6 blind review of a trimmed corridor vs the current one.

### 9. Parallax: bump offset vs parallax occlusion mapping

**What.** Shift texture coordinates by a height map along the view direction so surfaces appear to have
relief. *Bump offset* (offset limiting) does one shift; *POM* marches a ray through the height field.

**Evidence.**
- Meta's VR guide recommends parallax mapping over plain normal mapping for fine detail like brick or
  cobblestone that doesn't affect collision [Q36 FACT-DOC].
- Offset limiting (Welsh 2004): `T' = T + h·s+b · V.xy` with no divide by V.z, about six fragment
  instructions and one extra height read; no occlusion, silhouettes or self-shadowing; artefacts on steep
  height changes [Q7 STUDY].
- POM (Tatarchuk 2006): linear search with 8–50 samples per pixel in the demo; dynamic sample count by
  view angle; fades to normal mapping by mip level with no visible transition; silhouettes "not computed
  correctly"; correct depth needs pixel-shader Z, which disables Hi-Z [Q6 STUDY].
- URP Lit's Height Map and Shader Graph's Parallax Mapping node use the single-step method that "does
  not account for occlusion" [Q38, Q39 FACT-DOC].

**Implementation [REC].**
- **Bump offset** in `Ziptide/Surface _PARALLAX` for: cistern masonry, canal-wall bricks, decking
  planks, grates. Height in the trim's normal-map alpha or the mask's spare channel. Amplitude ≤ 2 cm.
- **POM: only on small, close hero quads** where depth is the point and the quad is small on screen
  (a carved Choir glyph panel in W002, a rivet plate on the relay). Cap 8–12 steps; fade to bump offset
  beyond 1.5 m; never on large walls.

```hlsl
// bump offset (Welsh), tangent-space view dir per eye
half  h   = SAMPLE_TEXTURE2D(_Height, sampler_Height, uv).r * _PScale + _PBias;
uv       += h * normalize(viewTS).xy;               // no /V.z: limits swim at grazing angles
// POM-lite for small hero quads only
half  steps = lerp(12, 6, saturate(dot(nGeomTS, viewTS)));   // more steps at grazing angles
// linear march, early-out; NO depth write (keeps LRZ/early-Z working)
```

**Cost.** Bump offset: one dependent fetch, ~6 ALU [Q7]. POM: up to `steps` dependent fetches; the 2006
demo needed 8–50 [Q6]. Dependent texture reads are latency on a mobile GPU [INF]. No Quest figure for
either. Measure §32 `parallax` (bump offset across the whole cistern) and `pom` (one panel filling a
third of the view, worst case).

**Stereo.** This is where parallax beats normal maps: each eye's tangent-space view vector differs, so
each eye samples a different shift, which produces real binocular disparity and motion parallax [Q36;
INF on the mechanism]. Risk: with large amplitude the two eyes' shifts disagree enough on steep
features to cause a "swimming" mismatch; keep amplitude small [INF from Q7's artefact note].

**Limitations.** Flat silhouettes; edges of walls show the trick; no depth write so intersecting props
don't sink in. POM's step count grows exactly where the camera grazes, which in VR is the floor at your
feet: never POM the floor.

**Verify.** §32 pairs above. Visual pass: in-headset, close one eye then the other at 1 m from the
cistern wall; bricks should shift relative to mortar. Comfort pass: walk past at 1.5 m/s; no swimming.

---

## Part C · Signature surfaces

### 10. Interior mapping (upgrade the shader that already exists)

**What.** Fake rooms behind windows by intersecting the view ray with virtual room planes in the shader.
living_world/03 §5.3 recommended it [G50]; **the repo already ships `Ziptide/InteriorMapping`**:
textureless, procedural room tints, one plane pick, a dark-room chance, full stereo macros (read for this
research).

**Evidence.** Ray-plane intersection is "only a few steps"; furniture is flat; atlas randomisation,
lit/dark variants and variable wall spacing are covered by van Dongen's paper; SimCity (2013) used an
atlas with varying room depths; known faults (a door where a window should be, rooms changing with
angle, walls past building corners) rarely matter at backdrop distance [Q46 DEV/STUDY, G50].

**Upgrade path [REC].**
1. **Atlas rooms:** one 1024² atlas of 8 painted rooms (back wall + side + floor in a strip), picked by a
   hash of the window cell. Moves the city from "tinted boxes" to "lived-in".
2. **Mid-plane layer:** one extra plane at 30% depth with alpha (curtain, figure silhouette, shelf). The
   paper notes extra layers cost more [Q46]; one is the ceiling.
3. **World-state hook:** `_LitRatio` and `_RoomTintShift` as **globals** driven by LS-1 states
   (`FORGE_V_LIVING_STAGE.md` §2), so after the relay comes up wrong the tower windows go dark in a
   pattern; no material swap, no variant change.
4. **Distance:** beyond ~150 m, switch the façade to an impostor (living_world/03 §5.3) with windows
   baked in.

**Cost.** "Little performance" [G50] for the base form; no Quest figure. The atlas adds one fetch, the
mid-plane one more [INF]. Measure §32 `interior` with the tower façade filling the view at the canal
mouth.

**Stereo.** Per-eye view rays give correct disparity for the room depth, which is the effect's whole
value in VR [INF]. The room must not be deeper than the building or the two eyes will disagree with the
building's silhouette [INF].

**Limitations.** Flat furniture; the effect breaks if the player can reach the glass. Keep it on
buildings the player can't touch; use real geometry for reachable interiors.

**Verify.** §32 pair; in-headset parallax check at 5, 20 and 60 m; log
`ZIPTIDE: INTERIOR rooms_lit=… state=…` when LS-1 changes the ratio.

### 11. Height fog and atmospheric perspective

**What.** Fog computed in every material (living_world/03 §5.2), made physically shaped: density that
falls with height, and separate absorption and in-scatter so distance changes **hue**, not just
contrast.

**Evidence.** Quilez's analytic height fog: density `d(y) = a·e^(−b·y)` integrated along the ray gives
`f = (a/b)·e^(−o_y·b)·(1 − e^(−T·k_y·b)) / k_y`, "one division" more than constant fog; split extinction
`e^(−t·b_e)` from in-scatter `(1 − e^(−t·b_i))` with per-channel coefficients; tint toward the sun with
`dot(rd, sunDir)^8` [Q10 DEV]. Arm's clustered volumetric fog for mobile needs a ray-march pass plus two
blur passes at 1/16 resolution, temporal reprojection and depth reads [Q42 DEV]: every one of those
breaks living_world/03 §2's no-intermediate-texture rule, so true volumetrics stay out.

**Implementation [REC].** Replace the living_world/03 sketch with:

```hlsl
// ZiptideCommon.hlsl  (float for positions, half for colour)
half3 ZipFog(half3 col, float3 posWS)
{
    float3 ro = _WorldSpaceCameraPos;  float3 rd = posWS - ro;  float T = length(rd);  rd /= T;
    float  ky = (abs(rd.y) < 1e-3) ? 1e-3 : rd.y;
    float  a = _FogDensity, b = _FogFalloff, oy = ro.y - _FogBaseY;
    float  optical = (a / b) * exp(-oy * b) * (1 - exp(-T * ky * b)) / ky;  // Quilez
    half3  ext  = exp(-optical * _Extinction.rgb);      // per-channel: reds die first over toxic water
    half   sun  = pow(saturate(dot(rd, _KeyDir)), 8);
    half3  insc = lerp(_FogColor, _FogSunColor, sun) * (1 - exp(-optical * _Inscatter));
    return col * ext + insc;
}
```

Compute `optical` **per vertex** for distant/low-density meshes (skyline layers, impostors), per pixel
for near geometry and the water (where vertex spacing is coarse) [INF]. Fog parameters are globals
derived from the vista (LS-5 acts change them in 30–120 s fades, `FORGE_V_LIVING_STAGE.md` §6).
W002: a low `_FogBaseY` at the flooded floor and high density gives the "pitch-black but with depth"
look; W001: green `_Extinction` biased so distant towers go olive, not grey.

**Cost.** No published Quest figure; two `exp` and one divide per evaluation [INF]. Measure §32 `fog`
(per-pixel vs per-vertex on the skyline).

**Stereo.** Fog distance is per eye; at range the difference is sub-pixel [INF].

**Limitations.** Transparent effects must apply the same fog or they glow through it. Horizontal rays
need the `ky` clamp.

**Verify.** §32 pair; visual: a skyline layer at 300 m should shift hue toward the fog colour and the
gate pillars should read behind the tower in-headset (depth-order check).

### 12. Volumetric illusions: cards, gradient cones and ray meshes

**What.** Light shafts, lamp halos and dust columns faked with additive geometry. living_world/03 §5.4
gives a card shader; this section adds geometry choices and overdraw rules.

**Evidence.** Additive cards are overdraw; foliage-style alpha cards cause "significant overdraw" [G21,
Q45]. ToyShop's rain used fin quads at silhouettes for halos and glow around lights [Q33 STUDY, desktop
2006]. A practitioner found true volumetric god rays on Quest "way too expensive" and proposed a cone
mesh [G54].

**Implementation [REC].**
- **Cone/frustum meshes, not camera-facing billboards.** A billboard rotates to face each eye
  differently, which reads as wrong in stereo [INF]; a fixed cone has real depth. 12–16 sides, open
  ends, normals out.
- **Fade by geometry, not by depth texture:** edge fade from `|N·V|` (living_world/03), a near fade by
  distance to the camera, and an **intersection fade baked into vertex colour** where the cone meets the
  floor (Blender: vertex colour from distance to the ground mesh). No soft particles, no depth read.
- **Ray meshes for window light:** an extruded window outline as a tapered prism, UV.y along the ray;
  `col *= (1 − uv.y)²`.
- **Draw order and count:** render after opaque, ≤ 6 shafts on screen, each ≤ 1/8 of the view at the
  usual viewing distance [INF budget; confirm with §32].

**Cost.** Per pixel: one noise fetch, a few ALU, one blend; cost scales with covered area × layers
[INF]. No published Quest figure. Measure §32 `shafts` with shafts filling the view (worst case) and at
normal framing.

**Stereo.** Cones read correctly. Thin planes seen edge-on vanish in one eye before the other; the
`|N·V|` fade hides it [INF].

**Limitations.** Shafts don't occlude or get occluded by fog volumes correctly; transparent under
SpaceWarp (§26) [G8]; FFR lowers their resolution at the edge of view, which is usually fine for soft
gradients [INF].

**Verify.** §32 pair plus overdraw view in RenderDoc Meta fork (fragment count per pixel in the shaft
region) [Q15].

### 13. Steam

**What.** Rising, curling steam from vents, pipes and the toxic canals' warm outflows; mist in W002.

**Evidence.** URP Particles Unlit: Flip-Book Blending "might reduce performance"; **Soft Particles,
Camera Fading and Distortion all require the Depth Texture** [Q34 FACT-DOC]. VFX Graph needs compute and
SSBOs, does not support GLES, and is not out of preview on mobile platforms [Q50 FACT-DOC]. Showdown cut
particle textures to 256² [G24]. SpaceWarp does not warp particles [G10].

**Implementation [REC].**
- Shuriken (Particle System), not VFX Graph, until Unity lists VFX Graph as supported on Quest.
- A **custom particle shader** (not URP Particles Unlit) so camera fade and ground fade don't turn on the
  depth texture: camera fade from per-vertex distance; ground fade from particle age (born at the vent,
  fade in over the first 10% of life).
- 4×4 or 8×4 flipbook at 512² total; **frame blending off**, use more frames instead; lit by sampling
  ambient SH once per particle in the vertex shader (so steam picks up the toxic green near the canal).
- **Mesh particles** for big plumes: a few slowly rotating, scrolling-UV cylinders instead of many
  quads; less overdraw per covered pixel [INF].
- Respect the LS-5 particle caps (64 particles / 6 systems, `FORGE_V_LIVING_STAGE.md` §6).

```hlsl
// custom steam: no depth texture
half camFade = saturate((distToCam - _NearFade) / _NearFadeLen);     // vertex
half ageFade = saturate(age01 * 10) * saturate((1 - age01) * 3);
half a       = flip.a * camFade * ageFade * _Opacity;
half3 lit    = SampleSH(half3(0,1,0)) * _SteamTint;                   // vertex, once per particle
```

**Cost.** No published Quest figure. Overdraw dominates [INF]. Measure §32 `steam` with the vent
directly in front at 1 m (worst case: the player puts their face in it).

**Stereo.** Billboards facing each eye separately look slightly different per eye; use **view-aligned to
the centre-eye** or world-axis billboarding [INF; check Unity's Particle System render alignment
options on device].

**Limitations.** Hard intersection lines where quads cross walls (no soft particles); hide with
placement and the age fade.

**Verify.** §32 pair; RenderDoc check that no depth-copy pass appears in the frame [G26, Q15].

### 14. Wet surfaces

**What.** Surfaces that read as wet: darker albedo, higher smoothness, flattened normals in puddles,
streaks and drips. Needed for W001 canal edges and rain acts, W002 wet stone.

**Evidence.** ToyShop rain: wet-material shaders, puddles with a depth mask that blends object normals
toward water normals with Fresnel, a shared ripple simulation, and halos around lights; the costly parts
were particles, not the surface shading [Q33 STUDY, 2006 desktop]. LS-5 already defines a global
`wetness` mask weight that rises at ≤0.15/min (`FORGE_V_LIVING_STAGE.md` §6). living_world/03 §8 sketches
the vertex-colour wet mask (blue channel).

**Implementation [REC].** Extend that sketch to a full wet model inside `Ziptide/Surface _WET`:

```hlsl
half wet     = saturate(IN.color.b * _GlobalWetness + _WetBias);        // where × how much
half puddle  = smoothstep(_PuddleLo, _PuddleHi, wet * (1 - heightTex)); // low spots fill first
albedo      *= lerp(1, _WetDarken, wet * (1 - metal));                   // porous darkens, metal doesn't
smooth       = lerp(smooth, 0.95h, max(wet * 0.6h, puddle));
nTS          = normalize(lerp(nTS, half3(0,0,1), puddle));               // puddles are flat...
nTS.xy      += puddle * rippleNormal.xy * _RainAmount;                   // ...except for rain ripples
// streaks on walls: one scrolling streak texture, masked by wet and by world-up of the normal
half streak  = SAMPLE_TEXTURE2D(_Streak, sampler_Streak, float2(uvW.x, uvW.y + _Time.y*_StreakSpeed)).r
             * wet * saturate(1 - abs(nWS.y));
```

`rippleNormal` is a precomputed 8×8 flipbook of ring normals (no simulation). Reflection comes from the
box-projected probe (living_world/03 §4), so wetness costs no new reflection system.

**Cost.** With `_WET` on: +1–2 fetches (ripple, streak) and roughly fifteen ALU ops counted from the sketch, not from compiled
code [INF]. No published Quest figure.
Measure §32 `wet` at the canal edge during the rain act.

**Stereo.** Wet specular comes from the probe with per-eye reflection vectors, so it reads as gloss in
stereo [INF from Q19].

**Limitations.** Puddles reflect the probe, not the player or moving objects; per-eye planar reflections
are an extra pass per eye and out of budget [Q19, G16].

**Verify.** §32 pair; visual: LS-5 rain act fades wetness in over minutes without a visible "switch"
moment; clamp test from LS-5 holds.

### 15. Water: beyond the two-normal-map shader

**What.** living_world/03 §5.1 specifies opaque toxic water. This adds flow, shoreline and the tide.

**Evidence.** Valve's flow maps (Portal 2, Left 4 Dead 2): a 2D flow texture offsets normal-map UVs
along the flow; two layers half a phase apart hide the reset; a noise texture breaks the pulse; normal
strength scales with flow speed. Cost over scrolling two normal maps: two extra fetches (flow, noise)
and about 21 extra pixel-shader ALU instructions; flow maps were generated in Houdini rather than
painted; playtests found 17% fewer wrong turns after adding visible flow [Q9 DEV].

**Implementation [REC].**
- **Flow map per canal segment** (128² is enough for a canal: flow is low frequency [INF]), generated in
  Blender from the canal spline (a Geometry Nodes or Python script writes the spline tangent into vertex
  colour or a small texture). Canal flow then points toward the harbour, which also guides the player
  (Valve's 17% result is a navigation result, not a graphics one).
- **Shoreline without a depth texture:** bake "distance to wall" into the water mesh's vertex colour R at
  export; foam = `smoothstep` of that × a scrolling foam texture (already in living_world/03's sketch).
- **Tide (LS-5):** water Y moves; the baked shore distance stays valid because walls are vertical
  [INF]. Grime line is a decal (§16) at the high-water mark.
- **Debris:** opaque floating meshes moved on the CPU by the same flow vector sampled at their position
  (a `ZiptideWater` helper), so props and surface agree.

```hlsl
float2 flow  = (SAMPLE_TEXTURE2D(_Flow, sampler_Flow, uvW).rg * 2 - 1) * _FlowSpeed;
half   noise = SAMPLE_TEXTURE2D(_Noise, sampler_Noise, uvW * 0.3).r;
float  t     = _Time.y * _FlowRate + noise;
float  p0 = frac(t), p1 = frac(t + 0.5);
half   w  = abs(p0 - 0.5h) * 2;                                // weight of layer 1
half3  n0 = UnpackNormal(SAMPLE_TEXTURE2D(_N, sampler_N, uvW * _S - flow * p0));
half3  n1 = UnpackNormal(SAMPLE_TEXTURE2D(_N, sampler_N, uvW * _S - flow * p1));
half3  nT = normalize(lerp(n0, n1, w) * half3(length(flow) * _Str, length(flow) * _Str, 1));
```

**Cost.** Valve's figure: +2 fetches, ~+21 ALU vs two scrolling normal maps [Q9, Xbox 360/PC era].
No Quest figure. Measure §32 `water_flow` with the canal filling the lower half of the view (the
skiff ride).

**Stereo.** Probe reflection with per-eye vectors (living_world/03); never a single shared reflection
image [Q19].

**Limitations.** Flow distortion only convinces for a short travel distance per phase [Q9]; very slow
canals look like they "breathe" if the phase rate is too fast.

**Verify.** §32 pair; visual: the canal's flow direction is readable from the skiff in a blind test
(testers point downstream).

### 16. Decals: mesh decals vs the URP Decal Projector

**What.** Grime, signage, stains, cracks and the tide line laid over modular surfaces.

**Evidence.** URP's Decal Renderer Feature: DBuffer needs a DepthNormal prepass, "less efficient on GPUs
that implement tile-based rendering"; Screen Space is "recommended for mobile platforms that use
tile-based rendering" but reconstructs normals from the depth texture (1, 3 or 5 depth samples by
quality) [G38 FACT-DOC]. That depth texture is exactly what living_world/03 §2 turns off.

**Implementation [REC].** Mesh decals only (living_world/03 §4). Production rules:
- Author in Blender as **shrink-wrapped quads** offset 2–5 mm along the normal; export in the same mesh
  as the module they decorate so they cost **no extra draw** if they share the module's material via the
  trim/decal atlas [INF].
- Where the decal needs blending (soft grime), put decals in a separate **decal atlas material** with
  `Blend DstColor Zero` (multiply) so draw order doesn't matter between overlapping decals [INF].
- **Depth fighting in stereo:** fix with geometry offset, not `Offset` state only; polygon offset varies
  with depth slope and can flicker differently per eye at grazing angles [INF; verify on device].
- Lightmapped: static decals bake with their host (UV2 inherited).

**Cost.** Projector path: the depth texture plus a per-decal pass [G38]; no Quest figure. Mesh decals:
extra triangles and their fragment cost only where they cover [INF]. Measure §32 `decals` (projector
vs mesh on a 10 m alley with 20 decals).

**Stereo.** Mesh decals sit at real depth; projectors project correctly too, but their cost is the
issue on tilers, not stereo [INF].

**Limitations.** Mesh decals don't wrap dynamic objects; they need authoring per placement (a Blender
tool or a Unity editor script that raycasts and builds the quad).

**Verify.** RenderDoc Meta fork: confirm no depth copy/resolve stage in the frame [Q15]; §32 pair.

### 17. Glass

**What.** The oligarch glass towers (W001), cockpit canopy and ship windows (space travel), instrument
covers and specimen jars.

**Evidence.** Arm's local-cubemap refraction: refract with Snell's law, then box-project the refracted
ray against the probe's bounds exactly like a reflection; blend reflection and refraction from the same
cubemap; hollow objects use two passes (back faces then front faces, depth writes off); no measured
numbers; static environment only [Q18 DEV]. Window reflections were dropped from Showdown as too
expensive [G24]. SpaceWarp "can cause artifacts when applied to transparent objects" [G10].

**Implementation [REC], by distance.**
- **Far glass (towers beyond ~30 m):** opaque. Interior mapping (§10) behind a Fresnel-blended probe
  reflection; no transparency at all.
- **Near flat glass (windows, canopy):** one transparent pass, `Blend One OneMinusSrcAlpha`
  (premultiplied), reflection from the box-projected probe, a smudge/dirt texture that raises opacity
  and roughness locally. Dirt is what makes glass read as present in VR [INF].
- **Small thick objects (jars, lenses):** Arm's refraction + reflection from the same local cubemap, one
  pass (front faces) unless the back must show.
- **Cockpit canopy:** dirt and scratch layer world-locked to the canopy so it parallaxes against the
  stars; keep it subtle (it sits in front of the player's view all flight) [INF].

```hlsl
half3 R  = reflect(-V, N);                      half3 T = refract(-V, N, 1.0h/_IOR);
half3 cR = SampleProbeBoxProjected(R, posWS);   half3 cT = SampleProbeBoxProjected(T, posWS);
half  f  = _F0 + (1 - _F0) * pow(1 - saturate(dot(N, V)), 5);
half  dirt = SAMPLE_TEXTURE2D(_Dirt, sampler_Dirt, uv).r;
half  a  = saturate(f + dirt * _DirtOpacity);   half3 c = lerp(cT * _Tint, cR, f) + dirt * _DirtColor;
return half4(c * a, a);                          // premultiplied
```

**Cost.** Transparent pass: overdraw over whatever is behind; two probe fetches [INF]. No Quest figure.
Measure §32 `glass` with the canopy filling the view (it does, for the whole flight).

**Stereo.** Reflection and refraction vectors are per eye; Arm stresses that a single image for both eyes
breaks immersion [Q19 DEV].

**Limitations.** Refraction shows the probe's capture, not live geometry; moving objects behind thick
glass don't refract. Canopy transparency + SpaceWarp may smear stars; test before enabling §26 in flight.

**Verify.** §32 pair; SpaceWarp-on check at cruise speed in the cab (watch the canopy edge and stars).

### 18. Particles (general rules)

**What.** Sparks from the Arc Caster, taser discharge, toxic bubbles, dust motes, ship thrusters.

**Evidence.** Particle textures 256² [G24]; author mobile effects separately [G71]; Espire 2 shipped
"hundreds" of atmospheric particles on Quest 3 [G57]; particles not warped by SpaceWarp [G10];
Flip-Book Blending may reduce performance; Soft Particles/Camera Fading need the depth texture [Q34].
Adreno: keep triangles at least 4 pixels; early-Z rejects up to 4× fill [Q2].

**Implementation [REC].**
- **Additive or premultiplied, never alpha-tested** (§28).
- **Tight particle meshes:** for big sprites, use a mesh shape that hugs the opaque part of the texture
  (Unity's Particle System can render a custom mesh) to cut transparent pixels [INF].
- **Bright, small, short:** sparks as stretched billboards with emissive-only shading; their value is
  motion, not texture.
- **Procedural normals** on quads for lit particles, as Owlchemy did [G63], instead of normal maps.
- Budget by covered screen area, not by count [INF]: 200 tiny motes cost less than one quad at the face.

**Cost.** No published Quest figure. Measure §32 `fx_arc_caster` (fire the gun at a wall at 1 m: the
worst case the player creates) and record GPU time and the OVR Metrics "fill" stat when the GPU
profiler is available [Q14].

**Stereo.** Stretched billboards along velocity look right per eye; camera-facing quads near the face
look like stickers [INF]: kill particles within 0.3 m of the head.

**Verify.** §32 worst-case pairs; no stale frames during a 10 s sustained fire test.

---

## Part D · Geometry throughput

### 19. Batching: SRP Batcher, static batching, instancing, GPU Resident Drawer

**Evidence.**
- SRP Batcher: CPU-side, same-variant draws; not fewer draws [Q43].
- GPU Resident Drawer requires **Forward+** [G30]; "improves CPU performance, but it slightly increases
  GPU workload", "Lower-end mobile or VR platforms experience this effect more strongly", merging can
  raise overdraw; disable static batching with it [Q23 FACT-DOC]. Android XR guidance: GRD for "many
  objects that share the same mesh"; GPU occlusion culling needs Render Graph [Q22 FACT-DOC]. No Meta or
  Unity page confirms GRD on Quest.
- Unity's own 6.7 table recommends GRD on, material instancing checkbox off, static batching off [G31].

**Implementation [REC] for 6000.2 + Forward.** GRD is not available on the Forward path, so:
1. **SRP Batcher on** (default) and every ZIPTIDE shader compatible (§2).
2. **Static batching on** for lightmapped city and cistern modules that share a material (they can't
   move anyway). Watch memory: static batching copies combined vertex data [INF: Unity behaviour, verify
   size with `dumpsys meminfo`].
3. **GPU instancing** only for repeated **non-lightmapped** props with identical mesh and material
   (debris, crates, rivets, crowd props), with per-instance colour/variation through instanced
   properties or vertex data.
4. Re-evaluate GRD only after the 6000.3 move (living_world/03 §2) and only with §32 data, because the
   GPU-side cost is the side Quest is short of.

**Cost.** No Quest figures. Measure §32 `batching` on the densest W001 view: CPU render-thread ms
(Unity Profiler over ADB), GPU ms, draw count (Frame Debugger).

**Stereo.** Multiview draws both eyes in one draw, so draw counts are per frame, not per eye [G19].

**Verify.** Frame Debugger shows static batches and SRP batches; render-thread time below the CPU
budget at the worst view.

### 20. LOD and cross-fade on a tiler

**Evidence.**
- Cross-fade needs **LOD Cross Fade** on in the URP Asset and Fade Mode = Cross Fade; Unity passes the
  blend factor in `unity_LODFade` under the `LOD_FADE_CROSSFADE` keyword; Animate Cross-fading uses a
  fixed duration, which "can reduce the number of transitioning LODs" [Q11 FACT-DOC].
- URP's **2×2 Stencil** dithering type removes the alpha-test keyword, cutting variants "by around 50%",
  at the cost of "slightly more processing time on the GPU"; it falls back to alpha test with GPU
  instancing or Render Graph off [Q12 FACT-DOC].
- Alpha-test dithering is `discard`, which disables early-Z and can disable LRZ on Adreno [Q2, G45].
- **Unity 6.2 Mesh LOD** generates LODs at import into the original mesh's index buffer, with a smaller
  memory footprint than LOD Group; **its cross-fade requires the GPU Resident Drawer** (so: not on
  ZIPTIDE's Forward path); skinned meshes still deform LOD0 [Q49 FACT-DOC].
- Across the Valley froze LODs at fixed action points to avoid pops and saved 30% [G78 DEV].

**Implementation [REC].** **No cross-fade** on static city geometry. Hide switches with fog (§11),
distance (switch where the LOD is ≤ ~1 px different) and LOD freezing on rails (zipline, skiff route:
force the LOD for the whole ride, G78). Use cross-fade only on a handful of hero silhouettes where a
pop is unavoidable, with the 2×2 stencil mode. Use **Mesh LOD** for static props with one material, and
LOD Group where a far LOD swaps material (e.g. to Unlit/impostor).

**Cost.** Cross-fade renders transitioning objects with dithered discard [Q11, Q12]; no Quest figure.
Measure §32 `lod_xfade` on the zipline ride (many transitions per second).

**Stereo.** Screen-space dither patterns are per eye; at low resolution the dither can shimmer
differently in each eye [INF; check in-headset].

**Verify.** §32 pair; count pops per minute on the zipline (a tester calls them out; log
`ZIPTIDE: LOD_POP obj=… lod=…` from a debug component that watches `LODGroup` changes).

### 21. Occlusion culling

**Evidence.** Unity's occlusion culling helps most when GPU-bound on overdraw and in compartmentalised
scenes; its runtime CPU cost "can offset the CPU time that it saves"; dynamic objects can be occluded
but cannot occlude [G40]. Republique's Gear VR team replaced runtime culling with **precomputed
visibility per camera cell** (colour-ID cubemaps, 512² faces); 385 cubemaps processed in under 25 s;
difference lists per cell; culled objects can't cast real-time shadows; LOD0 as occluder [Q20, Q21
DEV]. GPU occlusion culling needs GRD/Render Graph [Q22, G30].

**Implementation [REC].**
- **W002 Dry Cistern:** compartmentalised by design; bake Unity occlusion with chambers as occluders;
  expect a win (G40's best case).
- **W001 Toxic City:** open canals and long sightlines; rely on **zones** (living_world/03 §5.3),
  district-level enable/disable at canal gates and walkway corners, and portal-style "closets" for
  far doorways (Republique used extruded boxes with a projected cubemap for distant doorways [Q20]).
- **Rails:** for the zipline and skiff route, a PVS per route segment in the Republique style: the
  route is a 1D camera path, which is the easiest case [Q21].

**Cost.** Unity occlusion: runtime CPU per frame [G40], data size per scene; no Quest figure. Measure
§32 `occlusion` with CPU and GPU times in a cistern junction and on a canal.

**Stereo.** Cull with the combined (both-eye) frustum, which Unity's XR path does [INF; confirm in
Frame Debugger that nothing pops in one eye only].

**Verify.** §32 pair; visibility check: walk the route with a debug overlay that colours culled bounds;
no object visible in-headset may be culled.

### 22. ASTC texture compression

**Evidence.** Every ASTC block is 16 bytes; bit rate by block: 4×4 8.00 bpp · 5×5 5.12 · 6×6 3.56 · 8×6
2.67 · 8×8 2.00 · 10×10 1.28 · 12×12 0.89 [Q4 FACT-DOC]. Iterate with fast compression and ship with
thorough/exhaustive; the normal-map preset puts X and Y into luminance and alpha with angular weighting;
data masking encodes unrelated channels separately [Q5 FACT-DOC]. Adreno: use ASTC "in the sRGB format"
for colour [Q2]. Arm's start point 5×5 or 6×6, larger blocks for small-on-screen assets [G20]. Unity:
ASTC HDR is the only compressed HDR format on Android; non-ASTC devices decompress to RGBA32 [Q44].

**Memory arithmetic [INF from Q4].** Base level bytes = ceil(w/bw)·ceil(h/bh)·16; a full mip chain adds
about one third.

| Texture | 4×4 | 6×6 | 8×8 |
|---|---|---|---|
| 2048² | 4.0 MiB (+mips ≈ 5.3) | ≈1.78 MiB (≈2.4) | 1.0 MiB (≈1.3) |
| 1024² | 1.0 MiB (≈1.3) | ≈0.45 MiB (≈0.6) | 0.25 MiB (≈0.33) |

**Implementation [REC].** Per texture class:

| Class | Block | Why |
|---|---|---|
| Hero props within reach (tools, gun, relay panel) albedo | 4×4 or 5×5 | studied at 0.3–0.5 m |
| Trim sheets albedo | 6×6 | tiled, near |
| Trim normal maps | 5×5 or 6×6, normal preset (XY in LA) | normals show block artefacts in specular first [INF] |
| Mask (metal/cavity/detail/smooth) | 6×6, linear, data-mask | four unrelated channels |
| Lightmaps | 6×6 (test 5×5 in W002 dark areas) | smooth gradients band in the dark [INF] |
| Far façades, impostors, skyline | 8×8 | small on screen [G20] |
| UI and text | 4×4 + mip bias / supersample (§24) | legibility |

Encode with exhaustive quality in CI release builds only. Add to the export/import report:
`ZIPTIDE: TEX_FORMAT tex=… block=6x6 mib=… class=trim`.

**Cost.** Memory as above; bandwidth falls with bpp [INF]. Measure total with `Texture.desiredTextureMemory`
in a player build [Q26] and `adb shell dumpsys meminfo <package>`.

**Stereo.** None.

**Verify.** §32 `astc` pair for each class change: in-headset blind check at the class's normal viewing
distance; memory delta logged.

---

## Part E · Stereo, anti-aliasing and the frame pipeline

### 23. Stereo rendering rules (multiview)

Collected rules, each from a section above [REC]:
1. Every custom shader: the five stereo macros (§2) [Q25]. Indirect draws double their own instance
   count [Q25].
2. Every view-dependent term (specular, Fresnel, reflection, parallax, interior mapping, fog distance)
   uses the **per-eye** camera position. That is what makes gloss and depth read in stereo [Q19, Q36].
3. No screen-space effect that reads another pixel (bloom, blur, SSR, distortion) on 6000.2 [G16, G26,
   G12].
4. No camera-facing billboard larger than ~0.5 m within 3 m of the player; use real geometry [INF].
5. The **cubemap sky reads at infinity**; anything meant to be at a finite distance must be geometry
   (living_world/03 §5.2, G25).
6. Debug: eye-colour shader [Q25]; per-eye debug colours for anything with eye-specific data [Q19].

### 24. Specular aliasing, MSAA and alpha-to-coverage

**Evidence.**
- Geometric specular AA (Tokuyoshi & Kaplanyan 2021): `α̅² = α² + min(σ²(‖∂n/∂x‖² + ‖∂n/∂y‖²), κ)` with
  `σ² = 1/(2π)` and `κ = 0.18`; the normal-based isotropic version costs "about 0.1 ms" at 8K on an RTX
  2080 (desktop) [Q8 STUDY]. Valve's GDC 2015 approach is the same family [G55].
- Alpha-to-coverage with Golus' sharpening: `a = (a − cutoff)/max(fwidth(a), 1e-4) + 0.5`; scale alpha
  by mip level (`_MipScale` ≈ 0.25) or bake "Mip Maps Preserve Coverage" so cards don't thin out at
  distance [Q1 DEV].
- Adreno: "MSAAx2 is likely to be practically free"; A2C disables early-Z [Q2]. Meta says 4× and
  never above [G14]; Unity's Vulkan MSAA resolve issue is open [G46].
- Mip bias sharpens text but adds aliasing; Golus' 4-tap derivative supersampling cost 0.15–0.6 ms on a
  GTX 970 at 1080p and "may" cost much more on mobile [Q35 DEV].

**Implementation [REC].**
```hlsl
// geometric specular AA, FP16-friendly: apply to perceptualRough before squaring
float3 dndx = ddx(nWS), dndy = ddy(nWS);
half   var  = min(0.159h * (dot(dndx,dndx) + dot(dndy,dndy)), 0.18h);   // σ²=1/2π, κ=0.18
half   a2   = saturate(rough*rough*rough*rough + var);                    // α = rough², α² = rough⁴
rough       = sqrt(sqrt(a2));
```
Apply in `_TIER_KEY` and Lit-tier hero shaders only. Fences, grates, wire mesh and foliage: A2C with the
sharpened alpha, drawn **after** all opaque geometry (§28). Signage and in-world text: mip bias −0.5 to
−0.7 (G15) and only on the sign material; supersampling only on 1–2 hero signs (RILL's panel) after
§32 proves it fits.

**Cost.** Desktop figures only (above). No Quest figure for any of these. Measure §32 `spec_aa`,
`a2c_vs_test`, `msaa2_vs_4`.

**Stereo.** Specular sparkle is worse in VR because each eye sparkles differently, producing rivalry
[INF]; this is the strongest reason to pay for specular AA on hero materials.

**Verify.** §32.6 sparkle check: a 10 s head sway in front of the relay panel and a chain-link fence;
tester counts sparkle; paired with GPU deltas.

### 25. Fixed foveated rendering

**Evidence (beyond living_world/03 §2).** Adreno renders peripheral tiles at lower resolution; the
subsampled layout saves "about 30% to 40%" write bandwidth on XR content and reconstructs at sample time
[Q40 DEV]; RenderDoc's tile view shows merged, larger peripheral bins [Q15]. ETFR was introduced for
Quest Pro; savings depend on content and help fragment-heavy apps [Q29 DEV]; this research found no
Meta source listing ETFR for Quest 3S.

**Implementation [REC].** Treat FFR as fixed per world, set at load [G7]. Art rule: put readable text,
fine microdetail and thin alpha-tested geometry **near the centre of typical gaze** (eye-level, ahead),
not at the frame's edge where FFR blurs it. A2C edges in the periphery will look softer; accept it.

**Cost.** Meta example figures in living_world/03 §2 [G7]. Measure §32 `ffr` Off/Medium/High per
world; W002 (dark, low detail) may tolerate High.

**Verify.** §32 sweep; in-headset check that HUD-less diegetic text (wrist screen, signage) stays
legible when glanced at with the eyes, not the head.

### 26. Application SpaceWarp: the shader contract

**Evidence (beyond living_world/03).** The motion-vector pass renders at much lower resolution than the
eye buffer (Quest 2: 368×400 vs 1440×1584) and is "almost free"; memory ≈18 MB on Quest 3 (pre-alloc +
MV/depth swap chain); transparency, fast rotation and plain backgrounds artefact; materials without
motion vectors "stutter"; render UI on a separate compositor layer; controller latency may rise [Q27
FACT-DOC]. Unity's shader requirements [Q28]; particles not warped [G10].

**Implementation [REC].** (1) Add the XRMotionVectors pass to every ZIPTIDE shader now (§2). (2) For
vertex-animated machinery (cranes, flags), feed previous-frame positions through
`_ADD_PRECOMPUTED_VELOCITY` or accept judder; Meta suggests reusing the current position when the
previous one is hard [Q27]. (3) Keep diegetic UI on world geometry, and any floating UI on a compositor
layer [Q27]. (4) Enable only per heavy zone with a §32 verdict (living_world/03 §2: fallback, not
baseline). Controller latency matters for the Arc Caster; test aim feel with it on.

**Verify.** §32 `appsw` on the skiff ride and the zipline; Meta's MV overlay (`debug.oculus.MVOverlay`)
or RenderDoc to see missing motion vectors [Q27].

### 27. Half precision

**Evidence.** Adreno medium precision: "twice the performance" [Q2]. Android: pack 16-bit values into
pairs; use half for local positions, small-range UVs, normals, tangents, colours; keep **world positions
and large-range UVs** in 32-bit; conversions cost; scalar halves don't vectorise; HLSL `half` with DXC
needs `-enable-16bit-types` for true 16-bit [Q3 FACT-DOC]. Zioma: PBR artefacts at low precision, keep
epsilons ≥1e-4 [Q48].

**Implementation [REC].** In ZIPTIDE shaders: `float` for `positionWS`, camera position, fog ray maths
(§11), world-space UVs over big surfaces (water `uvW`), `_Time`; `half` for everything else. Clamp
roughness ≥ 0.045 perceptual before squaring [INF from Q48's epsilon warning]. Unity's URP includes
`real`/`half` types; check the compiled Vulkan SPIR-V in the editor's "Compile and show code" for
`RelaxedPrecision` decorations [INF].

**Cost.** Up to 2× ALU throughput per Qualcomm [Q2]; Zioma cites roughly 30–50% on 2015 phones, "not guaranteed" [Q48]. No Quest
ZIPTIDE figure. Measure §32 `fp16` (same shader compiled with `half` → `float` via a define).

**Verify.** §32 pair; visual: no banding in fog gradients over 200 m and no specular speckle at
smoothness 0.95.

### 28. Overdraw, alpha test and alpha blend on Adreno

**Evidence.** Early-Z rejects "at up to 4x the drawn pixel fill rate"; discard and A2C disable early-Z
and discard can disable LRZ; run discard shaders after opaque draws; prefer blending over discard for
combining passes [Q2]. LRZ can't take discard-writing draws during binning [G45]. Arm: alpha test
reduces occluders and should come after opaque draws [Q51 DEV]. Meta's older guidance said avoid alpha
test [G18] and use A2C instead of cutout [G15]; Golus explains A2C quality [Q1].

**The rule set [REC]** (resolves the apparent conflict between "use A2C" and "A2C disables early-Z"):
1. Opaque first (Unity's default queue order does this).
2. **Alpha-tested/A2C next** (queue AlphaTest 2450): fences, grates, wires, foliage cards. Keep their
   screen coverage small; they get no early-Z for themselves but don't spoil it for opaque geometry
   already drawn [INF from Q2].
3. Transparent/additive last, sorted back to front, with tight meshes (§18).
4. **Model, don't cut out**, anything larger than ~0.5 m² on screen: a chain-link fence that fills the
   view should be thin geometry or a solid panel with a painted pattern [INF].
5. Triangles ≥ 4 px on screen [Q2]; use LODs to enforce.

**Cost.** No Quest figures. Measure with the OVR Metrics GPU profiler stats (fill %, shader
instructions, texture stalls) [Q14] and RenderDoc per-pass timing [Q15] in §32 `overdraw`.

**Verify.** §32 pair on a fence-heavy W001 alley: A2C fence vs modelled fence.

### 29. Texture bandwidth

**Evidence.** Mipmaps "better coalesce texture fetches"; anisotropic is adaptive, on average "less than
double the cost of isotropic", worst case 16× is 16 times slower; compress all textures to reduce texture
stalls [Q2]. Memory power ≈ GPU power in a measured mobile game [Q41]. Mipmap streaming's budget counts
non-streamed textures too; check `Texture.desiredTextureMemory` [Q26]. OVR Metrics reports texture stalls
and filtering stats with the GPU profiler [Q14].

**Implementation [REC].** Mips on everything (living_world/03 §2); anisotropic **4×–8× only on floors,
walkways, water and canal walls** seen at grazing angles; **trilinear elsewhere**; sample count per
material ≤ 4 (albedo, normal, mask, lightmap) plus one optional (detail or parallax). Mipmap streaming
**on** for world textures with a budget set from a measured `desiredTextureMemory` + 15% [INF].

**Cost.** Measure §32 `aniso` and `sample_budget` with OVR Metrics texture-stall stats.

**Verify.** Texture stalls stat falls without a visible blur regression at grazing angles (floor
check in-headset).

### 30. Space travel specifics (cab, canopy, stars, the giant)

Applying the above to the ship sequences [REC]: the cab is the one place the player sits still and
studies surfaces for minutes, so it gets `_TIER_KEY`, detail normals, cavity and vertex AO (§1, §5–§7);
canopy glass per §17; stars as a **point-sprite mesh** on a far sphere (tiny additive quads, no texture)
rather than a starfield cubemap, so they stay sharp and twinkle by per-vertex noise [INF]; planets and
Lantern as far-plane meshes (living_world/03 §5.2, G63). Interkosmos 2000 shipped a "photorealistic
Earth" with stars from a moving shuttle at 72 fps on Quest 2 [Q47 DEV, description only].

### 31. What stays off on Quest 3S (additions to living_world/03 §7)

Volumetric fog by ray-march (needs depth reads, temporal history and blur passes [Q42]) · URP Decal
Projector in either mode (depth texture or DepthNormal prepass [G38]) · URP particle soft fade, camera
fade and distortion (depth texture [Q34]) · VFX Graph (not out of preview on mobile [Q50]) · GPU
Resident Drawer and Mesh LOD cross-fade on 6000.2 Forward (Forward+ / GRD needed [G30, Q49]) · POM on
large surfaces (8–50 dependent samples in the reference [Q6]) · per-eye planar reflections (extra pass
per eye [Q19]) · LOD cross-fade by alpha-test dither on dense city geometry (discard vs LRZ [Q2, Q12]).

---

## 32. Measurement protocol (MP-1: one repeatable Quest 3S A/B recipe)

Every "Verify" above runs this. It exists so that agents never quote a cost they didn't measure, and so
two runs a week apart are comparable.

**32.1 Device and build.**
- A **Quest 3S** (not a Quest 3: different display, same GPU), latest OS, battery above 80%, on charger
  off, room at normal temperature. Record OS build in the log.
- Release-like build: IL2CPP, ARM64, Vulkan, development build **off** for timing runs (a separate
  development build is used only for Frame Debugger and Unity Profiler captures).
- Every technique has a **runtime toggle** (global keyword or material swap) on a debug panel, so A and B
  run in the **same APK** (Red Matter's A/B debug menus with a fixed camera [G59]; Owlchemy's on-device
  A/B framework [G63]).
- Lock CPU and GPU levels before profiling where the SDK allows it, as Meta advises [G1]; record the
  levels actually observed in OVR Metrics.
- Dynamic resolution off while profiling [G5]; FFR at the world's shipping level unless FFR is the
  thing under test.

**32.2 Deterministic view.** The headset sits on a **fixed stand** (head pose constant); a test-only
`PerfRouteRunner` moves the XR Origin along a recorded spline at a fixed speed (default 1.5 m/s, the
movement-comfort figure Arm reports from nDreams [Q52]) and stops at named viewpoints for 10 s each. This test mode is the only
place the rig is moved by script; it never ships in play (freedom contract,
`FORGE_V_LIVING_STAGE.md` §0). Routes: `W001_canal_walk`, `W001_skiff`, `W001_zipline`,
`W002_descent`, `SPACE_cab`.

**32.3 Run shape.** Warm-up 3 min in the route's first view (thermal and shader cache). Then
**A B A B A B**, each run one full route pass (60–120 s). Alternating cancels slow thermal drift [INF].

**32.4 Capture.**
- **OVR Metrics Tool** CSV on, Advanced preset: app GPU time, GPU utilisation, CPU/GPU level, FPS, stale
  frames, early frames, foveation level, eye buffer size, power, available memory; plus the GPU-profiler
  stats (fill %, shader instructions, texture stalls) where available. Start/stop by ADB broadcast
  (`ENABLE_CSV` / `DISABLE_CSV`) [Q14].
- **Unity Profiler over ADB** (development build) for CPU main/render thread on one A and one B run.
- **RenderDoc for Oculus** single-frame capture at the worst viewpoint for A and B: render-stage trace
  for loads/stores and per-pass durations (per-draw timings are not reliable on tilers; the tool times
  render passes) [Q15].
- **Memory:** `adb shell dumpsys meminfo <package>` at the route's last viewpoint; `Texture.desiredTextureMemory`
  logged by the runner [Q26].

**32.5 Report.** The runner writes one line per run and one summary:
```
ZIPTIDE: PERF_AB technique=water_flow route=W001_skiff variant=B run=4 gpu_ms_p50=… gpu_ms_p95=… stale=… gpu_level=… temp=…
ZIPTIDE: PERF_AB_SUMMARY technique=water_flow delta_gpu_ms_p50=… delta_p95=… noise_ms=… mem_mb_delta=… verdict=keep|cut|inconclusive
```
`noise_ms` = the max−min spread of the three A runs. A delta smaller than `noise_ms` is
**inconclusive**, not "free". Raw CSVs go to the git-ignored evidence folder used by Game Forge V2
(PR #124 allows that folder), and the summary line goes into the Forge evidence record.

**32.6 Visual verdict.** For each pair, an in-headset **blind A/B**: the debug panel swaps at random,
the tester says "1" or "2" and why, three trials. Add the specific checks named in each section
(sparkle sway, parallax one-eye check, pop count, legibility glance). Screenshots via Meta Quest
Developer Hub capture for the record (a 2D capture can't show stereo; the verdict is the headset's).

**32.7 Decision rule [REC].** Keep a technique if its p95 GPU delta fits inside the remaining budget at
the route's worst viewpoint (living_world/03 §6: about 10 ms GPU at 90 Hz) **and** the blind A/B
prefers it 2 of 3 times. Cut or move it to a lower tier otherwise.

---

## 33. Ranked implementation table (value per cost)

Value = perceived production value for ZIPTIDE's first hour and signature scenes [INF]. Cost = runtime
cost class [INF from the sections above, unmeasured] plus build effort. Rank orders value ÷ total cost.

| Rank | Technique | § | Value | Runtime cost | Build effort | Evidence strength |
|---|---|---|---|---|---|---|
| 1 | Übershader with stereo, SRP-Batcher, FP16, MV pass, global world-state uniforms | 2, 27 | Very high (enables all below, prevents rework) | Negative to low | Medium (one shader) | FACT-DOC Q2 Q3 Q25 Q28 Q43 |
| 2 | Trim sheets with packed masks, density lock, per-instance variation | 8 | Very high | Low (fewer batches/textures) | Medium | DEV Q31 G74 G63 |
| 3 | ASTC per-class block table + memory logging | 22 | High (sharpness where studied, memory elsewhere) | Negative | Low | FACT-DOC Q4 Q5 Q44 |
| 4 | Analytic height fog with split extinction/in-scatter | 11 | High (depth, mood, hides LOD) | Very low | Low | DEV Q10 |
| 5 | Overdraw/alpha rule set (queue order, model don't cut, ≥4 px tris) | 28 | High (frame stability) | Negative | Low | FACT-DOC Q2 G45 Q51 |
| 6 | Lightweight PBR `_TIER_KEY` on reachable surfaces | 1 | High (things in hand look real) | Low | Low | DEV Q48 Q47 G24 |
| 7 | Bump-offset parallax on masonry, planks, grates | 9 | High (stereo depth on walls) | Low | Low | FACT-DOC Q36, STUDY Q7 |
| 8 | Interior mapping upgrade (atlas, mid-plane, LS-1 hook) | 10 | High (city scale and life) | Low | Low (shader exists) | DEV/STUDY Q46 G50 |
| 9 | Wet surface model tied to LS-5 wetness | 14 | High (Toxic City and cistern identity) | Low–medium | Medium | STUDY Q33, canon LS-5 |
| 10 | Water flow maps + baked shoreline + tide | 15 | High (signature, navigation) | Low–medium (+2 fetch, ~21 ALU per Valve) | Medium | DEV Q9 |
| 11 | Mesh decals in-module with multiply atlas | 16 | Medium–high | Low | Medium (tooling) | FACT-DOC G38 |
| 12 | Vertex AO on dynamic/instanced props | 5 | Medium (contact, grounding) | Very low | Low | DEV Q32 G59 |
| 13 | Cavity packed into mask | 6 | Medium | Zero (packed) | Low | INF, Q5 |
| 14 | Geometric specular AA on hero shaders | 24 | Medium–high (no sparkle rivalry) | Low (desktop: ~0.1 ms at 8K) | Low | STUDY Q8 |
| 15 | A2C with sharpened alpha for fences/grates | 24 | Medium | Low–medium (loses early-Z) | Low | DEV Q1, FACT-DOC Q2 |
| 16 | Static batching + selective instancing (no GRD on 6000.2) | 19 | Medium (CPU headroom) | Negative CPU, memory up | Low | FACT-DOC Q23 G30 |
| 17 | LOD without cross-fade, frozen on rails; Mesh LOD for props | 20 | Medium (no pops) | Negative | Low | FACT-DOC Q11 Q12 Q49, DEV G78 |
| 18 | Directional lightmaps in W002 only | 3 | Medium (relief under lamps) | Medium memory | Low (rebake) | FACT-DOC Q37 |
| 19 | Cone/ray-mesh light shafts with vertex-colour fades | 12 | Medium–high (mood) | Medium (overdraw) | Low | DEV G54 G57 |
| 20 | Custom steam particles (no depth texture) | 13 | Medium | Medium (overdraw) | Medium | FACT-DOC Q34 Q50 |
| 21 | Glass by distance (opaque far, premultiplied near, Arm refraction for small) | 17 | Medium (towers, canopy) | Medium near | Medium | DEV Q18 Q19 |
| 22 | Detail normals with distance fade | 7 | Medium (close inspection) | Low–medium (+1 fetch) | Low | FACT-DOC Q38 Q36 |
| 23 | Occlusion: baked in W002, zones in W001, PVS on rails | 21 | Medium (GPU/CPU headroom) | Varies (CPU per frame) | Medium | DEV Q20 Q21, FACT-DOC G40 |
| 24 | Light-probe placement rules (edges, hand height, anchors) | 4 | Medium | ~Zero | Low | INF, G18 |
| 25 | Texture bandwidth rules (aniso only on grazing surfaces, ≤4–5 samples, streaming) | 29 | Medium (thermal) | Negative | Low | FACT-DOC Q2 Q26, DEV Q41 |
| 26 | FFR art placement rules | 25 | Low–medium | Negative | Low | DEV Q40 |
| 27 | Space cab/stars/canopy package | 30 | High in flight, narrow scope | Low–medium | Medium | INF, DEV Q47 |
| 28 | POM on 1–3 hero quads | 9 | Low–medium | High per pixel | Low | STUDY Q6 |
| 29 | SpaceWarp enablement per heavy zone | 26 | High headroom if artefacts pass | Integration-heavy | High | FACT-DOC Q27 Q28 G8 |
| 30 | Shader supersampling for hero text | 24 | Low (one or two signs) | Unknown on mobile ("may" be much more [Q35]) | Low | DEV Q35 |

---

## 34. Open questions (for the PC Unity lane and Terry)

1. Does URP 17.2 on 6000.2 support Light Probe Proxy Volumes? This research assumed not (§4) and did not
   confirm it.
2. Which Particle System render alignment gives a single centre-eye orientation under multiview (§13)?
   Not found in the sources fetched; check on device.
3. Does the Vulkan MSAA resolve issue (G46) make 2× the right default on 3S? Run §32 `msaa2_vs_4`.
4. Static batching memory cost in W001 (§19): measure before committing.
5. Directional lightmaps in W002 vs W001 non-directional: confirm no system loads them additively.
6. Whether to keep the URP Lit tier at all for held items, or route everything through `Ziptide/Surface`
   (fewer variants vs Unity-maintained features).
7. Any shader work touches `Visuals/**`, owned by the PC lane under `CLAUDE.md`; this document is
   research only and changes nothing.
