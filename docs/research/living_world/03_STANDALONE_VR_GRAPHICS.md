# 03 · Standalone VR graphics for Quest 3S (Unity 6 URP)

**Research section 3.** The highest-impact graphics improvements available to ZIPTIDE on Unity
6000.2.9f1, URP 17.2, OpenXR 1.15, standalone Quest 3 / 3S, and what to leave to desktop VR.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md` (G-numbers unless shown); **[REC]** is
this document's recommendation. **No ZIPTIDE frame was measured for this research.** Every millisecond
or percentage below is quoted from its source and is not a ZIPTIDE result.

---

## 1. Headline findings

1. **The biggest win is free: render straight to the screen.** HDR, post-processing, the depth and
   opaque textures, depth priming and SSAO all force extra copies on a tile-based mobile GPU. Unity and
   Meta both say to turn them off for untethered XR [G16, G26, G27, G43, G48]. Meta's older guidance
   puts each full-screen pass at about 1 ms of resolve on Quest 1-class hardware, and says HDR doubles
   resolve cost [G16, DEV].
2. **Bake the light, then buy back shine with reflection probes.** Baked lightmaps and light probes are
   the platform default [G18, G21, G22, G42]. With lights baked, view-dependent shine comes from
   reflection probes; Red Matter's developer named parallax-corrected reflections as a key depth cue
   [G59, DEV], and Asgard's Wrath 2's Quest 3 patch was praised for specularity that looks "less like
   cardboard" [G66, PRESS].
3. **Quest 3 upgrades in shipped games were mostly textures, filtering, draw distance, resolution and
   a few dynamic shadows** [G57, G58, G66, G70, DEV/PRESS], not new effects.
4. **Unity 6000.2 is an awkward version for Quest.** Stock Forward+ is slow on Quest before 6000.3
   unless you use Meta's URP fork [G17, FACT-DOC]; on-tile post-processing is native only from 6000.3
   [G11, G12]; Meta recommends 6000.4+ for Application SpaceWarp [G8]. GPU Resident Drawer requires
   Forward+ [G30].
5. **The repo's two performance budgets disagree with each other and with Meta** (§6).

---

## 2. Configuration first (nearly free, decides everything after)

| Setting | Recommendation | Evidence |
|---|---|---|
| Graphics API | **Vulkan** (needed for SpaceWarp, dynamic resolution, subsampled foveation) | G26, G27, G5, G6, G8 [FACT-DOC] |
| Stereo | **Multiview / single pass instanced**; every custom shader needs the stereo macros or it draws in one eye | G19, G26 |
| Render path | **Forward** on 6000.2 (Forward+ pays off from about 5 real-time lights and needs Meta's fork before 6000.3) | G17, G26 |
| Intermediate textures | HDR, post, depth texture, opaque texture, depth priming, SSAO: **off**; render scale 1.0 unless dynamic resolution is used | G16, G26, G27, G43, G48 |
| Hidden depth requests | Audit with the Render Graph Viewer: screen-space decals, soft particles, depth-faded water and Shader Graph Scene Depth nodes all silently turn the depth texture on | G26, G38 |
| MSAA | Start **4×** (Meta and Owlchemy use 4×; Unity's guide says 2× balances); A/B on device because of an open Vulkan MSAA resolve issue | G14, G15, G26, G46, G63 |
| Foveation | **Fixed foveated rendering**, Medium or High, set at scene load, not mid-scene; up to 25% gain in pixel-heavy apps, 6.5 / 11.5 / 21% at Low / Medium / High in Meta's example | G6, G7, G28 |
| Texture filtering | Mipmaps on everything, trilinear, anisotropic on floors and walls, mip bias −0.7 on hero textures | G15, G18 |
| Compression | ASTC, starting at 5×5 or 6×6, larger blocks for small-on-screen assets | G18, G20 |
| Shader warm-up | Compile or warm all variants at first launch (Red Matter) or pre-build the pipeline cache (Showdown) | G24, G59 |
| Variant stripping | Turn off unused URP Asset features so their variants strip | G41 |
| SpaceWarp | **A fallback for heavy moments, not a baseline**: particles are not warped and transparent objects artifact; every custom shader needs a motion-vector pass | G3, G8, G9, G10, G71 |

**Decision for later [REC]:** plan a move to **Unity 6000.3 LTS** before heavy graphics work. It brings
Quest-optimised Forward+ without a fork and native on-tile tonemapping and grading [G11, G12, G17]. Do
not build around Meta's 6000.2 forks: on 6000.2 the on-tile post fork breaks dynamic resolution and
SpaceWarp [G11]. This touches build settings, which are report-only under `CLAUDE.md`; Terry decides.

---

## 3. Lighting

| Technique | Quest fit | Recommendation [REC] | Evidence |
|---|---|---|---|
| Baked lightmaps | Core | Bake the city as **Baked** lights; resolution 5–10 texels/m to start; Scale In Lightmap down on hidden faces | G18, G21, G22, G23, G42 |
| Lighting mode | Subtractive cheapest; Shadowmask mid; Distance Shadowmask most costly | If one sun must shadow the player, skiff and creatures onto the city, use **Subtractive** | G33 |
| Directional lightmaps | Two textures, more memory | Hero surfaces within reach (canal walls, walkways, relay yard); non-directional elsewhere; measure | G24, G34 |
| Light probes | Proven on Quest | Dense Light Probe Groups along the job route, canal and zipline | G18, G23, G42 |
| Adaptive Probe Volumes | No Meta guidance; Unity's mobile per-vertex mode carries a "may still require further optimizations" warning | **Not yet** | G35, G36 |
| Real-time shadows | Expensive, but Quest 3 titles added one as a signature upgrade | One directional shadow, one cascade, short distance, few casters; first thing to cut; blob shadows as the cheap path | G16, G21, G57, G58, G68 |
| Vertex lighting | Low cost | Small moving glows (taser discharge, toxic flare) as per-vertex additional lights | G19 |
| Emissive glow | Platform guidance | Neon, lanterns, signage and the relay strobe as emissive, not lights | G22 |

---

## 4. Materials, decals and surfaces

| Technique | Why | Recommendation [REC] | Evidence |
|---|---|---|---|
| Shader tiers | Unlit < Baked Lit < Simple Lit < Lit in cost | Static city: a custom lightmapped shader with probe specular; dynamic props: Simple Lit; held hero items: Lit; distant: Unlit / Baked Lit | G23, G39, G66 |
| Box-projected reflection probes | Wet rust, glass and water read as materials | One probe per object, no blending, box projection in alleys and the relay yard; probes baked along canal segments | G17, G37, G59 |
| Trim sheets + atlases | Complexity without extra textures or draws | One trim sheet per kit (canal wall, walkway, hull, tower) | G53, G59, G63, G74 |
| Detail normals | One extra sample | Only on surfaces within ~2 m: rails, the skiff, the relay panel | REC |
| Vertex-colour weathering | Per-instance variety, no unique textures | Paint rust, grime and the tide line in vertex colour (sketch in §8) | [REC] |
| Specular anti-aliasing | Shimmering rust is very visible in VR | Geometric roughness from normal derivatives in the hero shader (Valve's method) | G55 |
| Alpha | Alpha test hurts Adreno's early depth; blending adds overdraw | Opaque wherever possible; alpha-to-coverage for fences and foliage cards | G15, G18, G20, G45 |
| Decals | URP decal projectors need the depth texture or a depth-normal prepass, bad on tile GPUs | **Mesh decals** (offset quads), batched and lightmapped | G38 |
| Colour | Muted colours "looked very flat in 3D" in RE4 VR; contrast gives depth | Keep toxic green against rust orange saturated; warm interior pockets against cold canals | G73 |

---

## 5. The Toxic City signature looks (high impact, low cost)

### 5.1 Toxic water (the canals)
No source documents Quest water specifically; this is a recommendation built on the constraints
[REC, from G8, G10, G16, G26]:
- **Opaque**, not transparent: the depth texture is off, planar reflection "tripled your draw calls"
  [G16], and transparency artifacts under SpaceWarp [G8, G10]. Opaque green sludge is also canon
  (`docs/storyboard/W001_ToxicCity/README.md` §4).
- Two scrolling normal maps, a Fresnel blend toward a box-projected probe, an emissive glow term, and
  foam from vertex colour or a baked "distance to wall" mask in UV2.
- Floating debris and the tide-line grime are separate opaque meshes and decals.
- The Forge V LS-5 tide act moves water height over minutes (`FORGE_V_LIVING_STAGE.md` §6); the
  shader does not need to know.

### 5.2 Fog, depth and the sky
- **Fog in the material, never a full-screen pass**: distance fog plus height fog that thickens over the
  water, tinted toward Lantern's colour with distance [REC; G16, G13: a full-screen pass costs resolve
  and loses foveation].
- **Depth cues in order** [REC, G59]: stereo parallax from real near geometry → grounding (baked AO and
  blob shadows) → fog fade → probe reflections → parallax between skyline layers.
- **Anything meant to feel 100–500 m away must be geometry or an impostor**, not painted into the sky:
  the sky reads at infinity, and flat cubemap portals lack stereo parallax [G25].
- **Lantern, the ringed giant**: a camera-locked far-plane mesh (Owlchemy moved sky work to a far
  quad's vertices [G63]); `docs/systems/SKYSCAPE_DESIGN.md` is the quality bar.

### 5.3 Distant architecture and windows
- **Interior mapping on tower windows**: a ray against three planes per pixel, "little performance"
  [G50]; lit and dark rooms at random give scale and life at night. Atlas variant per room (SimCity's
  approach) [G50].
- **Impostors** for the glass towers beyond ~150 m; octahedral looks best, spherical pops [G51]. Fog
  hides the switch. Freezing LOD between fixed action points saved Across the Valley 30% [G78] and
  suits the zipline and skiff rides.
- **Zone the city**: Asgard's Wrath 2 split environments into zones to run on the headset [G65];
  Arkham Shadow kept exteriors spartan and interiors dense [G67].

### 5.4 Industrial motion and light shafts
- **UV-scroll emissive** for pipes, warning strips, screens and the relay strobe; one sample plus time
  [REC].
- **Vertex animation** for cranes, flags, laundry and debris rafts; Owlchemy morphed meshes in the
  vertex shader to share draws [G52, G63].
- **Fake light shafts**: additive unlit cones or cards with edge and near-camera fade. Espire 2 shipped
  light shafts and "hundreds" of atmospheric particles on Quest 3 [G57]; a practitioner found true
  volumetrics "way too expensive" on Quest [G54]. Each card is overdraw: few of them.
- **Particles**: few, short-lived, small textures (Showdown cut particle textures to 256×256 [G24]);
  author mobile versions of effects rather than scaling desktop ones down [G71].

---

## 6. Performance budget: resolving the repo's conflict

| Source | Frame rate | Draw calls | Triangles |
|---|---|---|---|
| Repo: `docs/project_art_plan/QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md` (2026-06-14) | 72 fps | ≤120 target, 200 hard | ≤150k target, 200k hard |
| Earlier Duet thread budget (Dec 11, not in the repo) | 90 fps | ~250 | ~1M |
| Meta, Unity performance page [G1] | minimum 72 | Quest 3/3S busy 200–300 · medium 400–600 · light 700–1,000 | 1.3M–1.8M |
| Meta, device comparison [G2] | 72 target, **90 recommended** | under 200 | under 1.5M |
| Meta store rule VRC.Quest.Performance.1 [G3, O59] | refresh 72+; rendering ≥60 fps sustained over 45 min; half rate allowed with SpaceWarp | — | — |

**Reading [REC]:** the repo's 72 / 120 / 150k budget matches Quest 1-era guidance [G18] and would
over-constrain the city. A defensible Quest 3S budget, taking the stricter Meta figure each time:
- **90 Hz target**, with 72 Hz as a fallback for heavy zones (Asgard's Wrath 2 and Red Matter 2 both
  switch [G58, G66]); thermal throttling can force 72 anyway [O60].
- **≤200 draw calls** in normal play, ~250 at peaks.
- **≤1.0M visible triangles**.
- About 10 ms of GPU at 90 Hz, leaving compositor headroom (11.1 ms frame [G24, O60]).
- Validate with OVR Metrics on a **Quest 3S** (Meta's comparison page has no 3S column [G2]).

Most Quest 3S cost is **per pixel** (fragment cost × resolution × MSAA), so §2's configuration matters
more than either draw-call number. **Updating the budget doc is a Terry decision**; this research does
not change it.

---

## 7. Desktop VR only: do not port

Deferred rendering · depth prepass · HDR targets · full-screen bloom, depth of field, motion blur,
SSAO, SSR or screen-space fog · anything sampling the depth or opaque texture (soft particles,
screen-space refraction, depth-faded shores, screen-space or DBuffer decals) · real-time GI ·
volumetric fog · planar mirrors and stereo portals · multi-cascade soft shadows · geometry shaders ·
MSAA above 4× · Alyx-level unique asset density · many real-time lights
[G14, G16, G18, G24, G25, G26, G38, G43, G48, G56]. Half-Life: Alyx needed foveation, eye tracking and
16 GB of RAM to run on Valve's own standalone hardware [G56, DEV].

---

## 8. Shader sketches [REC]

Untested sketches for the lane that owns `Visuals/**` (Picasso / Forge). All material properties go in
`CBUFFER_START(UnityPerMaterial)` for the SRP Batcher [G32], and every shader needs the stereo instancing
macros. Shader Graph equivalents: Custom Function nodes for fog and interior mapping; only the URP Lit
and Unlit targets are SpaceWarp-compatible [G10].

```hlsl
// ZiptideCommon.hlsl — height + distance fog in the material, no full-screen pass
half3 ApplyZipFog(half3 col, float3 posWS)
{
    float3 v  = posWS - _WorldSpaceCameraPos;
    float  d  = length(v);
    float  hf = exp2(-max(posWS.y - _FogBaseY, 0) * _FogHeightFalloff);     // thick over the canals
    float  ff = 1 - exp2(-d * _FogDensity * hf);
    half3  fc = lerp(_FogColorNear, _FogColorFar, saturate(d / _FogFarDist)); // tint toward Lantern
    return lerp(col, fc, saturate(ff));
}
// In-shader tonemap/grade (replaces post until on-tile post is available)
half3 ZipGrade(half3 c){ c *= _Exposure; c = c / (1 + c);
    return saturate(lerp(dot(c, half3(0.299,0.587,0.114)).xxx, c, _Saturation) * _Tint); }
```

```hlsl
// Vertex-colour weathering: r = rust, g = grime, b = tide line / wet
half3 baseA  = SAMPLE_TEXTURE2D(_TrimMap,  sampler_TrimMap,  uv0).rgb;
half3 rust   = SAMPLE_TEXTURE2D(_RustTile, sampler_RustTile, uvWorld * _RustScale).rgb;
half  mask   = saturate((i.color.r - _RustNoiseBias + rust.g * 0.5) * _RustSharp);
half3 albedo = lerp(baseA, rust, mask) * lerp(1, _GrimeTint, i.color.g);
half  wet    = i.color.b;  half smooth = lerp(_Smooth, 0.9, wet);  albedo *= lerp(1, 0.6, wet);
```

```hlsl
// UV-scroll emissive with a gentle pulse (keep pulses slow: see 06 §5 flash rules)
float2 uvE = uv0 * _Emis_ST.xy + _Emis_ST.zw + _Time.y * _ScrollSpeed.xy;
half3  emi = SAMPLE_TEXTURE2D(_EmisMap, sampler_EmisMap, uvE).rgb * _EmisColor.rgb
           * (0.85 + 0.15 * sin(_Time.y * _PulseHz));
```

```hlsl
// Interior mapping (van Dongen, G50), one room per cell, atlas variant
float3 pos  = i.posOS / _RoomSize;   float3 dir = normalize(i.viewDirOS);
float3 cell = floor(pos);            float3 plane = cell + step(0, dir);
float3 t    = (plane - pos) / dir;   float tMin = min(t.x, min(t.y, t.z));
float3 hit  = pos + dir * tMin;
float  rnd  = frac(sin(dot(cell, float3(12.9898,78.233,37.719))) * 43758.5453);
// pick the face by the smallest t, map hit to that face's uv, choose atlas room by rnd;
// emissive *= step(_LitRatio, rnd)   -> lit/dark rooms; tie _LitRatio to the relay world state
```

```hlsl
// Opaque toxic water (no depth texture; SpaceWarp-safe)
half3 n1 = UnpackNormal(SAMPLE_TEXTURE2D(_N, sampler_N, uvW * _S1 + _Time.y * _V1));
half3 n2 = UnpackNormal(SAMPLE_TEXTURE2D(_N, sampler_N, uvW * _S2 + _Time.y * _V2));
half3 nWS  = normalize(half3(n1.xy + n2.xy, n1.z * n2.z).xzy);
half  fres = pow(1 - saturate(dot(nWS, viewWS)), 4);
half3 refl = GlossyEnvironmentReflection(reflect(-viewWS, nWS), posWS, 0.1, 1);
half  foam = smoothstep(0.6, 1.0, i.color.r) * SAMPLE_TEXTURE2D(_Foam, sampler_Foam, uvW*4 + _Time.y*0.05).r;
half3 col  = lerp(_DeepToxic, refl, fres * _ReflStr) + _GlowColor * _GlowStr + foam * _FoamColor;
```

```hlsl
// Fake light shaft card: additive, unlit, ZWrite Off, Blend One One
half edge  = pow(saturate(abs(dot(normalWS, viewWS))), _EdgePow);
half nearF = saturate((distToCam - _NearFadeStart) / _NearFadeLen);   // never clip through the face
half noise = SAMPLE_TEXTURE2D(_Noise, sampler_Noise, uv0 * _NS + _Time.y * _NV).r;
half3 col  = _ShaftColor.rgb * edge * nearF * saturate(1 - uv0.y) * lerp(0.6, 1, noise) * _Intensity;
```

---

## 9. Ranked list: impact per cost on Quest 3S [REC]

| Rank | Technique | Impact | Cost | Evidence |
|---|---|---|---|---|
| 1 | No intermediate textures (HDR, post, depth/opaque texture, SSAO off) | Very high (frame time) | Free | G16, G26, G27, G43, G48 |
| 2 | Vulkan + multiview + fixed foveation | High | Free–low | G7, G19, G26, G74 |
| 3 | Baked lightmaps + light probes | Very high (look and frame time) | Bake time, memory | G18, G21–G23, G33, G42 |
| 4 | Trim sheets, atlases, static batching, SRP Batcher | High (draws) | Authoring | G23, G31, G32, G53, G59, G63, G74 |
| 5 | 4× (or 2×) MSAA + mips + trilinear + floor anisotropic | High (clarity) | 0.5–1.5 ms per Meta | G14, G15, G63 |
| 6 | Box-projected reflection probes as specular | Very high (materials) | Low | G59, G66 |
| 7 | Opaque toxic water shader | Very high (signature) | Low | REC from G8, G10, G16, G26 |
| 8 | Interior mapping on towers | High (scale, life) | Low | G50 |
| 9 | Material fog + height fog + atmospheric tint | High (depth, hides LOD) | Very low | G59, REC |
| 10 | UV-scroll emissive + vertex-colour weathering | High (life, variety) | Very low | G22, REC |
| 11 | Impostors, skyline layers, far-plane giant, zones | High (vista) | Low | G51, G63, G65, G78 |
| 12 | Higher render scale or dynamic resolution, paid for by 1–11 | High (sharpness) | Medium | G4, G5, G14, G76 |
| 13 | Mesh decals | Medium | Low | G38 |
| 14 | Fake light shafts + sparse motes | Medium–high (mood) | Medium (overdraw) | G54, G57 |
| 15 | Geometric specular anti-aliasing | Medium | Low | G55 |
| 16 | One short real-time shadow (Subtractive) | High (grounding) | Medium–high | G16, G57, G58, G68 |
| 17 | SpaceWarp as a fallback | High headroom | High integration cost | G3, G8, G10, G71 |
| 18 | Vertex animation for machinery | Medium | Low–medium | G52, G63 |

## 10. Verify on a Quest 3S before relying on it

1. 2× against 4× MSAA on Vulkan, given Unity issue UUM-149765 (4× measured at ~5.0 ms on Vulkan against
   3.3 ms on GLES in Unity's report) [G46, G47].
2. Directional against non-directional lightmaps in ZIPTIDE's own shaders [G34].
3. Whether one Subtractive real-time shadow fits [G68].
4. SpaceWarp artifacts at skiff and zipline speeds [G8, G10].
5. Quest 3S memory for textures (3S RAM was not in the fetched sources).
6. One API path for foveation and dynamic resolution (Meta SDK or Unity OpenXR), not both [G5, G28, G29].
