# Antigravity Performance & QA Handoff (Phase 3 Proposal for GPT)

**Date:** 2026-12-14  
**Scope:** Deferred Unity asset / OpenXR / scene-patcher optimizations for Meta Quest 3S (targeting the 55–66 FPS dips down from 72 Hz).  
**Status:** Ready for GPT to apply inside Unity during the next build cycle. No `.asset`, `.unity`, or patcher files were modified by Antigravity.

---

## 1. Disable SSAO & Heavy Mobile Render Targets on Android (`URP-Balanced`)

**Observed config:**
- `Ziptide/ProjectSettings/QualitySettings.asset` (`m_PerPlatformDefaultQuality.Android: 1`) selects **Balanced** (`URP-Balanced.asset` + `URP-Balanced-Renderer.asset`).
- `Ziptide/Assets/Settings/URP-Balanced-Renderer.asset`:
  - `SSAO` renderer feature has `m_Active: 1` (`Downsample: 1`, `SampleCount: 4`, `AfterOpaque: 0`). On Quest 3S's tile-based GPU (stereo rendering), active SSAO triggers depth/normals + screen-space occlusion + blur passes every frame.
- `Ziptide/Assets/Settings/URP-Balanced.asset`:
  - `m_SupportsHDR: 1` (forces 16-bit float render targets & resolves on mobile tiles)
  - `m_MainLightShadowsSupported: 1`, `m_SoftShadowsSupported: 1`, `m_SoftShadowQuality: 2` (High), `m_MainLightShadowmapResolution: 1024`
  - `m_AdditionalLightsRenderingMode: 1` (Per-pixel, limit `2`)
  - Meanwhile, `SkyVistaRig.ApplyGrade()` enables `camData.renderPostProcessing = true` on `Camera.main` (ACES Tonemapping + ColorAdjustments + WhiteBalance).

**Recommended changes (apply in Unity Inspector / URP asset):**
1. **`URP-Balanced-Renderer.asset`:** Set `SSAO` `m_Active = 0` (disable SSAO on Quest). Keep `URP-Performant-Renderer.asset` as reference (`m_RendererFeatures: []`).
2. **`URP-Balanced.asset`:**
   - Set `m_SupportsHDR = 0` (verify `SkyGrade` ACES/ColorAdjustments look in LDR on headset; keep `m_ColorGradingLutSize = 16` or `32`).
   - Set `m_SoftShadowsSupported = 0` (hard shadows only, or lower `m_SoftShadowQuality` to Low `0`) and consider `m_AdditionalLightsRenderingMode = 0` (Disabled) or `2` (Per-Vertex) so `DroneRuntime` shock point lights and multi-light scenes (`W002_DryCistern.unity` has 3 lights) don't trigger per-pixel additional light passes.
   - Alternatively, switch `QualitySettings.asset` `m_PerPlatformDefaultQuality.Android` to `0` (`Performant`) if shadows are not required on Quest, and selectively enable hard shadows only if needed.

---

## 2. Enable OpenXR Fixed Foveated Rendering & Swapchain Optimizations

**Observed config (`Ziptide/Assets/XR/Settings/OpenXR Package Settings.asset`):**
- `m_renderMode: 1` (Single Pass Instanced — already optimal).
- `FoveatedRenderingFeature Android`: `m_enabled: 0` (disabled).
- `m_optimizeBufferDiscards: 0`, `m_optimizeMultiviewRenderRegions: 0`.

**Recommended changes (Project Settings > XR Plug-in Management > OpenXR > Android):**
1. Enable **Foveated Rendering** (`FoveatedRenderingFeature Android` `m_enabled = 1`) and set medium/high static foveation at boot (e.g. `UnityEngine.XR.XRSettings` / `Oculus` / `OpenXR` foveation level `0.5f–0.75f` depending on peripheral text legibility in `RILL` subtitles and `FlightGauge`).
2. Test enabling **Optimize Buffer Discards** (`m_optimizeBufferDiscards = 1`) and **Optimize Multiview Render Regions** (`m_optimizeMultiviewRenderRegions = 1`) on Quest 3S to reduce tile store/load bandwidth.

---

## 3. Deduplicate `SpaceLane_Trial` Materials & Light Shadows (`ScenePatcherSpaceLane.cs`)

**Observed scene stats (`Ziptide/Assets/Ziptide/Scenes/SpaceLane_Trial.unity`):**
- `786` GameObjects, `715` `MeshRenderer`s, **`710` separate embedded `Material` objects** (`Universal Render Pipeline/Lit`), `0` static GameObjects (`Static=0 / NonStatic=786`), `1` directional light with `LightShadows.Soft`.
- Root cause: `ScenePatcherSpaceLane.Paint(GameObject go, Color color)` (lines 838–850) allocates a brand-new `new Material(shader)` for every `Cube(...)` call.

**Recommended changes in `Ziptide/Assets/Ziptide/Editor/Patching/ScenePatcherSpaceLane.cs`:**
1. **Color-keyed material cache in `Paint(...)`:**
   - Maintain a `Dictionary<Color32, Material>` cleared at the start of `Populate()` (or save shared `.mat` assets under a generated materials folder, e.g. `Assets/Ziptide/Content/SpaceLane/Materials/`, via `AssetDatabase`).
   - Reuse the cached `Material` whenever `(Color32)color` matches so all matching rings, struts, and props share ~10–20 materials instead of 710.
2. **Static flags on non-moving dock geometry:**
   - In `BuildDock(Transform root)`, mark `DockPad` and `CockpitFrame` renderers static (`GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic)`) while leaving `LaneContent` dynamic (since `ShipFlightRuntime` moves `LaneContent`).
3. **Directional light shadows (`EnsureLighting`, line 757):**
   - Switch `light.shadows = LightShadows.Soft;` to `LightShadows.Hard` (or `LightShadows.None` if cockpit/rings read cleanly without shadows) to cut shadow-pass cost in `SpaceLane_Trial`.
4. Re-run `Ziptide > Worlds > Build Space Lane (Flight Trial)` (or `BuildAndroid.PatchScenesAndAudit`) so `SpaceLane_Trial.unity` re-serializes cleanly through the patcher.

---

## 4. Verification Checklist After Applying

- [ ] Run `Ziptide.Build.BuildAndroid.PatchScenesAndAudit` and verify 0 audit blockers.
- [ ] Run EditMode suite (especially `ResourceDisciplineTests`, `WaterTests`, `M0SystemicDeviceRegressionTests`, `RecoveryPlayabilityDeviceTests`, `FirstHourDirectorTests`).
- [ ] Capture Quest 3S frame timings (`FrameStats` / OVR Metrics Tool / `logcat`) in `ToxicCity`, `W002_DryCistern`, and `SpaceLane_Trial` before and after disabling SSAO + enabling FFR + material pooling.
