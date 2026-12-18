# Quest frame-time evidence: what to trust, what to collect

## What the Pilot 25 numbers measure

`Core/Runtime/RuntimeHealthMonitor.cs` logs `ZIPTIDE: HEALTH fps=… low1=… dropped=…` every 30 s,
from `FrameStats` (720-sample ring of `Time.unscaledDeltaTime`).

| Property | Consequence |
|---|---|
| Source is main-thread frame-to-frame time | Shows when the app thread was late. Cannot tell CPU-bound from GPU-bound, and cannot see a frame the compositor dropped or reprojected while the app thread kept cadence. |
| Window is the last 720 frames (10 s at 72 Hz), reported every 30 s | Two thirds of each period is never seen. A hitch between reports can vanish. |
| Budget fixed at 1000/72 ms | Wrong if the build runs at 90 or 120 Hz; "dropped" is then undercounted or overcounted. |
| `dropped` counts frames over 1.5 × budget | A frame at 21 ms counts; at 72 Hz with vsync the real miss is ≥ 27.8 ms, so jitter is counted as a drop. |
| Reset on `sceneLoaded`; `Resources.UnloadUnusedAssets` runs 1.5 s later | The load sweep lands inside the first window of every scene, so the first report after a transition is not comparable to steady state. |
| `low1` is the 99th percentile frame time as FPS | With vsync, one missed frame = 27.8 ms = 36 FPS. 37–43 FPS means a few single missed frames per window. |

**Verdict:** good enough to raise an alarm and to compare two builds under the same route. Not
good enough as an acceptance criterion, because it cannot separate the cause and has known
miscounts. Use it alongside one of the sources below, never alone.

## Ground truth sources (no install on the headset beyond what Meta ships)

1. **VrApi logcat line** (always on): `adb logcat -s VrApi` prints once a second
   `FPS=72/72, Prd=…ms, Tear=0, Early=0, Stale=N, …, CPU4/GPU=…/…, …, App=…ms, GD=…ms`.
   - `Stale` = frames the compositor reused: the real dropped-frame count.
   - `App` = GPU time of the app's frame; `CPU&GPU` levels show throttling.
2. **OVR Metrics Tool** CSV (Meta's free app, already used by many Quest devs): per-frame app GPU,
   CPU, stale frames, thermal state. Installing it is Terry's call; it is not required.
3. **Unity `FrameTimingManager`** in a development build with *Frame Timing Stats* on:
   `cpuMainThreadFrameTime`, `cpuRenderThreadFrameTime`, `gpuFrameTime` per frame. This is a
   Player Setting change, so it is GPT's to add (report-only for an agent).

## Protocol for a Pilot 26 performance run

- Fix the route: `_Boot` → hub → Toxic City (skiff ride, zipline) → ship → W002 → hub. Same
  route every build; note the refresh rate the app requested (from the VrApi line).
- Capture `adb logcat -v threadtime -s VrApi Unity` for the whole route, plus a 10 s
  marker log line at each transition (`ZIPTIDE_PERF_MARK name=…`, a one-line addition GPT can make).
- Per segment (between marks), compute from VrApi: average FPS, stale frames per minute,
  p95 App GPU ms; from Unity: p99 frame time and the count of frames ≥ 2 × budget.
- Treat the first 3 s after each transition separately (loading spike), and report it as its own row.
- Record build hash, content fingerprint, scene and thermal level with every segment
  (`PROVENANCE.md`); a number without them is not evidence.

## Proposed acceptance (to be agreed with Terry and GPT)

| Segment | Target |
|---|---|
| Steady gameplay | stale ≤ 1 per minute; p95 App GPU ≤ 12.5 ms at 72 Hz |
| Transition (first 3 s) | no single frame ≥ 100 ms; stale ≤ 10 |
| Whole route | no thermal throttle level change |

## Likely sources of single missed frames to test first (not proven)

- `QuestDeviceCorrectionsRuntime`: `FindObjectsOfType<…>(true)` every 0.2 s.
- `Update`/`LateUpdate` bodies that call `FindObject*` (about 15 runtime files, for example
  `RingCourseLights`, `ShipFlightRuntime`, `InteriorCull`, `ZiptideGateEffect`, `HazardZone`,
  `StunBolt`); 209 `FindObject*` calls across 103 runtime files overall.
- The post-load `Resources.UnloadUnusedAssets` sweep.
- Runtime `new Material(...)` per spawned object (GC and SRP batcher breaks).

A Unity Profiler capture over a Development Build on device, around one of the low-percentile
windows, settles which of these matter. That is the single most useful next measurement.
