# Claude handoff: AAA-feel production (Pilot 61)

For **Claude Code on Terry's PC** (owns the Unity editor in `C:\Ziptide`) and any cloud Claude session.
Research only; nothing in this pack is a build instruction until Terry sequences it. Respect `CLAUDE.md`:
build settings, global material/shader changes, XR rig, input and scene travel are **report-only**, so
the first steps below are proposals to bring to Terry, not changes to make.

## PC lane: Phase 1, in order (each step re-measured)
1. **MP-1 baseline** (`02` §32): Quest 3S on a fixed stand, test-only scripted route, ABABAB runs, OVR
   Metrics CSV, RenderDoc for Oculus, Profiler over ADB, `dumpsys meminfo`. Log
   `ZIPTIDE: PERF_AB variant=… gpu_ms=… cpu_ms=…`. The test route runner never ships.
2. **`Ziptide/Surface` shader family** (`02` §2, §27): multiview, SRP Batcher, FP16, SpaceWarp
   motion-vector pass now, world-state as global uniforms (no variants per LS-1 state). Global shader
   change: report-only, ask Terry.
3. **Light bake** (`01` #1–6, `02` §3–4): lightmaps for static kit, probe groups along the route at hand
   and head height, box-projected reflection probes with specular occlusion, one key light per space,
   baked AO footprints. Directional lightmaps only in W002 (mode is per Lighting Settings asset; fine
   while worlds load with `LoadSceneMode.Single`). Owner and shadow choice wait on Terry (T3).
4. **Height fog, trim sheets, ASTC table, overdraw rules** (`02` §11, §8, §22, §28). Avoid URP soft
   particles, the Decal Projector, dithered LOD cross-fade on dense geometry and the GPU Resident Drawer
   on 6000.2 Forward.
5. **First moments** when Forge V LS-2 exists: DC-01 as the pilot (no creature or UI seams), then TC-01,
   using the `CinematicMomentDefinition` validator additions in `03` §5. Log
   `ZIPTIDE: MOMENT id=… phase=… seen=…`.

## PC lane: feel and characters (Phase 2)
- Hands stop at surfaces with a ghost past a threshold; valve/lever resistance as held-back hand plus
  rising vibration frequency; juice only on success; audio and haptics within ~50 ms (`07` §4, §5).
- Gaze controller with contingent glance, 1–3 s hold, saccade timing 25 ms + 2.4 ms/deg, blink rate by
  state, additive breathing and weight shift (`04` §4). Performance LOD: full layers only near and
  visible.
- Five mixer snapshots and one weapon sidechain; zone machine rhythms; RILL chime states (`06` §8, §3.3).

## Cloud lane (no Unity)
- Forge V2 X5, X8, X4 as Python and docs inside the existing contracts (`09` §4, §7).
- Metric scale lint and arm-fatigue reporting alongside Pilot 27's human-scale checks (`01` #14, `09` X9).
- X1 FLIP regression once PC captures 10 frozen W001 views; thresholds stay null until calibrated on
  Terry's first 20 calls.

## Canon and lanes
Do not explain W001's mysteries; no vocals in music; label music and voice by maker. Story lane owns
flags and final lines; Forge V owns world states, staged events, acts and marks; `Visuals/**` is the art
lane. Claim shared files before editing. Decisions waiting on Terry: `10` §4.
