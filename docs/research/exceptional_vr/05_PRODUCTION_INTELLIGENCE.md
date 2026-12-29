# 05 · Production intelligence: repeatable evaluation for a small agent team

**Status:** RESEARCH ONLY, 2026-12-29 (Pilot 62). Docs only; no code, scene, asset or Unity change.
**Covers Pilot 62:** §10 production intelligence. **Source prefix:** Z (sources table at the end of this file).
**Stacked on** PR #132 (`docs/research/aaa_production/`) and PR #131 (`docs/research/living_world/`); their source IDs are reused as is.

Source prefix Z. Scope: automated evaluation of VR immersion, visual quality, spatial
usability, Quest performance, gameplay reliability and agent-driven development, for Unity 6 URP on
Quest 3S. Prior research (PR #131/#132, `docs/research/aaa_production/09_AI_PRODUCTION.md`) already
covered FLIP, screenshot regression basics, LLM-as-judge limits, pairwise model judges, basic
gameplay bots (EA SEED RL navigation), consumed endurance, provenance labels and SWE-bench style
multi-agent work. Everything below is new evidence or a correction found while researching.

Evidence classes: [STUDY] measured/academic · [DEV] developer testimony · [FACT-DOC] official docs ·
[PRESS] journalism. [INF] marks this research's inference. "Calibrate" means no sourced number exists and the
threshold must be set from ZIPTIDE's own baseline captures.

Repo facts checked for this report (read-only): `Ziptide/Packages/manifest.json` has
`com.unity.xr.openxr` 1.15.1, `com.unity.xr.interaction.toolkit` 3.2.1, `com.unity.inputsystem`
1.14.2, `com.unity.test-framework` 1.6.0, `com.unity.ai.assistant` 2.17.0-pre.1, URP 17.2.0, and **no
Meta XR Core SDK and no Oculus XR plug-in**. `RuntimeHealthMonitor` measures frame cadence from
`Time.unscaledDeltaTime`. `docs/VRC_TEST_PLAN.md` targets "72 Hz sustained" and plans to "adopt the
VRC Validator" in the release lane. `docs/07_PERF_BUDGET.md` is still a blank template.

---

## 0. Corrections with immediate impact (read first)

| # | Finding | Evidence | Impact on ZIPTIDE |
|---|---|---|---|
| Corr-1 | Unity's `FrameTimingManager` does **not** measure GPU frame time or render-thread time under XR (both Vulkan and GLES are "Partial"). | Z31 [FACT-DOC] | Any ZIPTIDE perf evidence that cites FrameTimingManager GPU time on Quest is measuring nothing. GPU truth must come from OVR Metrics `app_gpu_time_microseconds`, ovrgpuprofiler or Perfetto. |
| Corr-2 | `Unity.XR.Oculus.Stats.PerfMetrics` (AppGPUTime, GPUUtilization…) returns 0 under the OpenXR runtime. | Z32 [FACT-DOC] | ZIPTIDE runs OpenXR only, so in-app GPU stats are unavailable; do not build a gate on them. |
| Corr-3 | Quest 3/3S on USB or AC power with charging boost raise GPU to 640 MHz and CPU to 2.21 GHz **without changing the reported level**; disable with `adb shell setprop debug.crcs.disable_charging_boost 1` (effective in about 2 s). | Z21 [FACT-DOC] | Every tethered perf capture so far may be optimistic. A capture taken over USB is invalid unless boost was disabled. |
| Corr-4 | VRC.Quest.Performance.1 floor is a **60 fps rendering rate**; interactive apps may render at half the refresh rate (Application SpaceWarp); allowed refresh rates 72/80/90/96/100/120 Hz; tested for the content length or 45 min, whichever is shorter; loading screens and fades exempt. Re-checked 2026-12-29: page marked updated Dec 11, 2026, latest revision entry 2025-10-22 (added 96 and 100 Hz). | Z68 [FACT-DOC] (prior URL, re-read for current values) | ZIPTIDE's "72 Hz sustained" is a stricter **house rule**, fine to keep, but label it as house rule, not the VRC. |
| Corr-5 | VRC.Quest.Performance.2 (45-min thermal test) was retired 2024-10-16. Performance.4 (≥85 % render scale for most of the experience) is Recommended, not Required. | Z20, Z19 [FACT-DOC] | Matches `VRC_TEST_PLAN.md`; keep thermal soak as a house test, not a cert item. |
| Corr-6 | The VRC Validator described by Meta is a **Rift/PC** command-line tool (2018 tech note, takes an `.exe`, needs Oculus Home). | Z39 [FACT-DOC] | `VRC_TEST_PLAN.md` plans to adopt it for Quest; no Quest APK version was found. Replace with the scripted checks in §8 (PI-3, PI-19). |
| Corr-7 | Meta AutoDriver (on-device input record/replay) "does not currently support OpenXR" and depends on deprecated VrApi. | Z37 [FACT-DOC] | Not usable for ZIPTIDE. Use Input System `InputEventTrace` replay (works in builds, Z70) or Meta XR Simulator session capture (standalone PC builds only, Z38). |
| Corr-8 | Quest 3S is 1832×1920 per eye, **20 PPD**, 96°×90° FOV; Quest 3 is 25 PPD. | Z69 [FACT-DOC] (prior URL) | All legibility and detail thresholds must be computed at 20 PPD, not Quest 3 numbers. |
| Corr-9 | Quest 3/3S with passthrough on cap CPU at level 3 and GPU at level 2; boost is limited to 45 consecutive seconds and 20 % of runtime. | Z21, Z22 [FACT-DOC] | ZIPTIDE is fully immersive; never enable passthrough features casually (they cut GPU headroom). Boost only for loading/ziptide transitions. |
| Corr-10 | Conflict to resolve on Terry's headset: ovrgpuprofiler docs say Quest 3S GPU runs at 492 MHz vs Quest 3 at 690 MHz; the CPU/GPU-levels page lists identical Quest 3/3S GPU levels up to 640 MHz. | Z24 vs Z21 [FACT-DOC] | Measure with `adb shell cat /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq` during a soak on the 3S and record the result; budgets set on Quest 3 assumptions may be off by up to about 30 % [INF]. |

---

## 1. Automated VR testing research (2022–2026)

### 1.1 What the field knows

| Finding | Evidence |
|---|---|
| Systematic mapping of XR testing: 34 primary studies (2000–Jul 2024); publications rose from 2 (2017) to 10 (2023). 60 % of solution papers use only basic validation. Machine learning is the most common technique (9 studies). Biggest gaps: no taxonomy of XR interactions, and **test oracles**: non-crash functional bugs still need manual validation. | Z1 [STUDY], read partly |
| VRTest and VRGuide (earlier Unity scene explorers) target UI-style point-and-click events and scored **0 % interaction coverage** on real XRI 3D interactions in a 2026 evaluation. | Z3 [STUDY] |
| VRExplorer (2025): model-based Entity-Action-Task abstraction + NavMesh + probabilistic FSM; average +122.8 % code coverage and +52.8 % method coverage over VRGuide across 11 Unity VR projects; found 3 bugs, 1 confirmed. Scene analysis and interface wiring are still manual. Open source. | Z2 [STUDY] |
| XRintTest (ASE 2025 tool paper): builds an interaction graph of XRI interactors/interactables, drives Unity's XR Interaction Simulator with synthesized keyboard input (the simulator "cannot directly set camera or controller positions"), reaches about 97 % coverage of 279 grab/trigger interactions in 7 scenes vs about 11 % random, near-full coverage within about two minutes per scene. Found 2 unresponsive interactions caused by misconfigured properties. Open source. | Z4 [STUDY], read in full (4 pp.) |
| Follow-up (Gu, Rojas, Shin, Jan 2026): Interaction Flow Graph; benchmark XRBench3D of 456 interactions in 10 scenes (manipulate 59 %, custom 18 %, fire 12 %, socket 10 %); 93 % interaction-flow coverage (fire 97, manipulate 94, socket 83) vs 8 % random; 12× more effective, 6× more efficient. Oracle: controller collider intersects target collider but the expected behaviour does not activate → "unresponsive". Design smell found: **socket interactors left on the default "Everything" interaction layer** accept any object (their example: a keyhole unlocked by a mug). Built on XRI 3.1.1 / Unity 6000.0.61f1. Runtime-spawned interactables are missed. | Z3 [STUDY], read partly |
| World of Bugs: Unity + ML-Agents platform with a per-pixel "bug mask" camera labelling 10 perceptual bug types (missing/corrupt texture, z-fighting, z-clipping, geometry corruption, screen tear, camera clipping, black screen, boundary hole, geometry clipping) plus logical bugs (stuck, out-of-bounds). Datasets up to about 500k observations. **No detection accuracy reported.** | Z5 [STUDY] |

**For ZIPTIDE:** ZIPTIDE uses XRI 3.2.1, so the XRintTest/IFG approach transfers almost directly
(one minor version newer than the paper). The cheapest high-value piece is the **oracle**, not the
explorer: "hand collider overlaps an interactable, select pressed, no select event within N frames"
is a deterministic check ZIPTIDE can run over every grab handle, lever, socket and cargo item in
W000/W001/W002 using its existing route fixtures [INF]. The socket-layer smell is a free static lint
(PI-7).

### 1.2 Game-playing and testing agents (new since prior research)

| Finding | Evidence |
|---|---|
| EA SEED imitation learning (DAgger) for design validation: trained in 0.02–0.22 h vs 4–18 h for RL; success 0.81–0.95 on three use cases; 16 professional designers: 81.2 % found in-editor automated validation useful, but only 41.1 % felt it added value over scripted agents and 23.5 % thought it could replace scripting. | Z49 [STUDY] |
| EA SEED CoG 2023: integrating an experimental RL system into an existing scripted-bot test solution for Battlefield 2042 and Dead Space (2023) was the main effort; production environment differs from the shipped game. (Summary page only; no numbers.) | Z50 [DEV], abstract only |
| Eidos-Montréal "explicit plans": a test is a list of nodes (actor or location + optional action) plus priority rules for interruptions; navigate to an **actor**, not a coordinate, so tests survive layout changes; pre/post-action callbacks validate state; recorded plans break when terrain changes. Their example bug: a switch moved out of the agent's reach. No numbers. | Z51 [DEV] |
| TITAN (NetEase/Zhejiang, 2025), LLM agent on two commercial MMORPGs: abstracts game state into coarse expert categories, filters actions through templates, triggers **reflection after 20 actions without progress**, keeps a cross-run coverage map. 95 % task completion vs 83 % ReAct and 82 % DRL; found about 82 % of seeded bugs; **about 30 % false-alarm rate**; 4 new bugs (incl. clipping into an unrendered void, an off-by-one quest step counter). | Z52 [STUDY] |
| Riot "Buddy" (Nov 2026): off-the-shelf LLMs in an agent harness, acting through **structured game-state tools** (screenshots optional, computer-use off by default), solved an unpublished Godot RPG's full main quest (18 milestones) in 20–70 min at median ≈ $0.5–0.9 per run. Seeded-bug recall 44–65 %, precision 89–99 % across four models. A successful solve was converted into a JSON hierarchical task network that **replays in 7.6 min with no model calls**. Replays broke on recorded coordinates of moving NPCs and instance IDs. | Z53 [STUDY/DEV], read partly |
| SIMA (DeepMind 2024): pixels + keyboard/mouse; 1,485 tasks; on a No Man's Sky subset 34 % vs human experts 60 %; tasks under about 10 s; evaluation needs OCR or human raters. SIMA 2 (Nov 2025) roughly doubles SIMA 1 and generalises to new games, but long-horizon tasks, memory, precise control and combat remain weak; limited research preview only. | Z46, Z47 [STUDY] |
| VideoGameBench (2025): best frontier VLMs complete **0.48 %** of 10 1990s games in real time, 1.6 % when the game pauses for the model. | Z48 [STUDY], abstract |
| Constraint-based softlock detection (Cooper & Bazzaz, FDG 2025): classify every location as forward-reachable, backward-reachable or **sink** (inevitable hazard); softlock = forward-reachable ∧ ¬backward-reachable ∧ ¬sink. Without explicit sinks, hazards are mis-flagged as softlocks. Only movement modelled, not inventory. | Z54 [STUDY] |
| Developer survey on academic test automation (12 respondents, pilot): skepticism; most *feasible* was scripted agents that finish adventure games and catch crashes/softlocks as a **CI build-acceptance test**; obstacles: up-front cost, training time, missing oracles, unsuitable for small studios. | Z55 [STUDY], small sample |

**For ZIPTIDE [INF]:** Pixel-only agents (SIMA, VideoGameBench) are years from playing a VR game.
The pattern that works in 2025–2026 evidence is **state-tool agents + deterministic replay**: an LLM
agent explores through a structured API (Riot, TITAN), and each successful run is frozen into a
model-free script that CI replays (Riot's HTN, Eidos's explicit plans). ZIPTIDE's GV route cards
(W001/W002 JSON) are already the "explicit plan" shape; adding actor-relative nodes and a sink
category to `RouteSoftlockAnalyzer` is the cheap next step (PI-20).

### 1.3 Vision models as visual QA (new benchmarks)

| Finding | Evidence |
|---|---|
| VideoGameQA-Bench (NeurIPS 2025 D&B, Sony + U. Alberta), 16 models: image glitch detection best 82.8 %; parametric clipping 87.8 % but misses borderline overlaps; **visual regression best 45.2 %**; UI unit tests 40 %; locating a glitch onset in video 36 %; bug-report text correct about half the time. Some models flag nearly everything (specificity < 2 %), others nearly nothing (recall ≤ 14 %). Authors: high false-positive rates would overwhelm testers because most frames are clean. | Z56 [STUDY] |
| GlitchBench (CVPR 2024): 593 glitch images from 205 games; best model 43.4 % average; animation/pose glitches hardest (30.3 %); giving three frames instead of one did not help. | Z57 [STUDY] |

**For ZIPTIDE:** this confirms and sharpens prior M28/M29: use a VLM only as a **triage filter for
obvious physics/clipping glitches** in agent playtest captures, never for "did the look regress"
(FLIP stays the regression tool) and never as a gate (PI-14).

---

## 2. Measuring presence, attention and comfort cheaply

### 2.1 Presence questionnaires

| Finding | Evidence |
|---|---|
| Answering SUS, IPQ and Witmer-Singer **inside VR** did not change mean scores (n = 36; e.g. IPQ p = .909) and kept variance stable; removing the headset may itself cause a break in presence. Times: SUS ≈ 1.1 min, IPQ ≈ 2.4 min, WS ≈ 6.0 min. Recommended: IPQ in VR. | Z12 [STUDY], read in full |
| CHI 2025 (n = 50, Quest 2): sensitivity differs by presence dimension; place illusion detected by all four (SIP, SUS, IPQ, PQ); plausibility best by PQ; **embodiment by none**. The single-item SIP was most sensitive but had the highest variance and lowest participant agreement; extreme mismatches 54.5 % more frequent. IPQ matched participants' own judgement best. | Z13 [STUDY], read partly |
| Breaks in presence (qualitative, 14 participants, 57 episodes): four patterns (reflected-upon, discarded, self-preservation, contradictory mediation). No detector exists; authors suggest head/limb trajectories as future signals and design "comeback" cues after a break. | Z14 [STUDY] |

### 2.2 Attention without eye tracking (Quest 3S has none)

| Finding | Evidence |
|---|---|
| Head orientation vs eye gaze in VR (169 participants, 1,980 trajectories): gaze sits **13.85° ± 11.73°** from head forward on average; head lags gaze by 58 ms; fixations happen when head speed is low; a saliency map from **head speed below 19.6°/s** alone matched learned saliency models (CC 0.50 vs 0.49). | Z15 [STUDY] |
| Second study (31 participants, Vive + Tobii): median head-gaze distance **12.6°**; head pointer sits about 6.2° below gaze; gaze leads head by a median 211 ms; "not possible to get the gaze orientation as such from head orientation". | Z16 [STUDY] |

**For ZIPTIDE [INF]:** a "did the player see the reveal" check should use a cone of about 25° around
head-forward (roughly the 12.6–13.9° median offset plus one SD), require head speed under ~20°/s for
a dwell, and bias the cone a few degrees downward. Smaller cones will under-count real looks (PI-8).

### 2.3 Comfort and cybersickness

| Finding | Evidence |
|---|---|
| Fast Motion Sickness Scale: verbal 0–20 rating **every minute**; n = 126; correlates with SSQ total r = .785, nausea r = .828; no expectancy effect. | Z11 [STUDY], abstract |
| Scene-movement metric (So et al. 2001): nausea and SSQ rose linearly with "spatial velocity" (speed × scene spatial frequency) over the tested 3.3–9.5 m/s; no plateau found; removing head-induced motion from yaw raised fit to R² = 0.99. Old display (48°×36°, 30 fps). | Z9 [STUDY], read in full |
| Hover-car game, n = 40, Rift S: **unexpected vection** reported by 79 % of sick vs 6 % of well participants and predicted sickness; expected vection did not. Sick participants dropped out at median ≈ 4 min 13 s. Authors: preview cues and gradual motion build-up. | Z10 [STUDY], read partly |
| ML cybersickness review (26 studies to 2021): 19 used EEG; only 3 used head movement; accuracies 36–100 % but not comparable; small, male-skewed samples; few true *prediction* models. | Z7 [STUDY] |
| Head-movement-only detection (Polhemus tracker, ≈ 75 participants): gradient boosting ≈ 76 % accuracy, 66 % recall; preliminary, not real-time, not headset IMU. | Z8 [STUDY] |
| Cross-modal video + biosignal model: 93.1 % with all modalities; **video-only 87.9 %** (the abstract's video-only claim is overstated); 4.35 fps; one dataset; no released code found. | Z6 [STUDY] |
| Meta Store comfort categories: Comfortable (generally avoids camera movement and player motion), Moderate (some), Intense (significant); ratings judge the default experience. | Z66 [FACT-DOC] |

**For ZIPTIDE [INF]:** an ML sickness predictor is not worth building; the evidence is too thin and
needs sensors the 3S lacks. What *is* automatable: log every camera motion the player did not
initiate (ziplines, skiff, ship, lifts, ziptide transit) with its acceleration and yaw profile and
whether a lead-in cue preceded it (PI-9), and collect FMS ratings in playtests (PI-10). Unexpected motion
is the measured risk factor, and it is a design property you can detect from trajectories.

---

## 3. Quest performance tooling and thresholds (current Meta docs)

### 3.1 VRCs that are measurable (current values)

| VRC | Requirement | Status (immersive) | Evidence |
|---|---|---|---|
| Performance.1 | Allowed refresh rate (72/80/90/96/100/120 Hz); rendering ≥ 60 fps (half the refresh rate allowed with AppSW); test = content length or 45 min in OVR Metrics; fades/loading exempt | Required | Z68 |
| Performance.3 | Head-tracked graphics within **4 s** of launch, or a loading indicator in VR | Required | Z18 |
| Performance.4 | ≥ 85 % render scale for most of the experience; brief dips (boss fights) allowed; test with OVR Metrics "Render Scale Percent", content length or 45 min | Recommended (since 2024-07-31) | Z19 |
| Functional.2 | Single-player apps pause when the OS requests | Required | Z17 |
| Functional.3 | User never stuck | Required | Z17 |
| Input.4 | On focus loss keep rendering, hide hands/controllers, ignore input | Required | Z17 |
| Security.1 | Entitlement check within 10 s | Recommended | Z17 |

### 3.2 Tools, ranked by usefulness for an OpenXR-only Unity project

| Tool | What it gives | Automatable? | Needs Meta SDK? | Evidence |
|---|---|---|---|---|
| **OVR Metrics Tool via adb** | Overlay and CSV of `average_frame_rate`, `stale_frame_count`, `stale_frames_consecutive`, `early_frame_count`, `cpu_level`, `gpu_level`, `gpu_utilization_percentage`, `app_gpu_time_microseconds`, `battery_temperature_celcius`, `power_level_state`, `foveation_level`, eye-buffer size. Start/stop CSV by broadcast `…SettingsBroadcastReceiver -a com.oculus.ovrmonitormetricsservice.ENABLE_CSV` / `DISABLE_CSV`; files in `/sdcard/Android/data/com.oculus.ovrmonitormetricsservice/files/CapturedMetrics/`. Auto-screenshot on dropped frames (`ENABLE_DROPPED_FRAME_SCREENSHOT`, count 1–20, time 5–120 s). | Yes, fully by adb | No | Z23 [FACT-DOC] |
| **ovrgpuprofiler** (on-device CLI) | 47-ish real-time GPU counters (`-m` lists; IDs vary by device), render-stage trace per surface (`-e` then `-t`, bins, Binning/Render/StoreColor/LoadColor), per-draw sampling (`-x`); about 10 % overhead in detailed mode; max 30 counters at once. | Yes | No | Z24 [FACT-DOC] |
| **Perfetto via MQDH** | System trace incl. CPU scheduling, XR runtime metrics, GPU render stages, Unity markers (needs Development Build + package in "ATrace Apps"). Docs describe only the MQDH GUI flow. | Partly (GUI) [INF: standard Perfetto CLI may work but Meta does not document it] | No | Z25, Z26 [FACT-DOC] |
| **Quest Runtime Optimizer** (experimental) | Quick Perf (CPU/GPU-bound verdict vs 14.2 ms), Bottleneck Analysis (≈ 25 s), **What-If** per-object GPU cost by toggling objects (≈ 200 ms each, ≤ 200 objects), exports `.roz` (Perfetto trace + JSON). Requires Horizon OS v78+, Unity 6000.0.66f2+, Meta XR Core SDK; dynamic objects unsupported on v78; known kernel panics. | Semi (editor window) | **Yes** | Z27 [FACT-DOC] |
| **Project Setup Tool** | Rule registry; batch report `-executeMethod OVRProjectSetupCLI.GenerateProjectSetupReport -reportFile …`; "Produce Report on Build" JSON. | Yes | **Yes** | Z28 [FACT-DOC] |
| **Unity Performance Testing** (`com.unity.test-framework.performance`, 3.2.1, 2026-03-12) | `[UnityTest, Performance]`, `Measure.Frames().Scope(...)`, `Measure.Custom`; CSV export; `-perfTestResults` path arg (3.1.0+). | Yes, on device via `-testPlatform Android` | No | Z29, Z30 [FACT-DOC] |
| **Unity Test Framework on device** | `Unity -runTests -testPlatform Android -testSettingsFile … -testResults … -playerHeartbeatTimeout 1200`; `-runSynchronously` not for PlayMode; don't pass `-quit`. | Yes | No | Z29 [FACT-DOC] |
| **OpenXR XR Performance Settings feature** | `XrPerformanceSettingsFeature.SetPerformanceLevelHint` (PowerSavings / SustainedLow / SustainedHigh / Boost < 30 s) and `OnXrPerformanceChangeNotification` with Compositing / Rendering / Thermal subdomains moving Normal → Warning → Impaired. Docs do not confirm Quest support of `XR_EXT_performance_settings`. | Yes, in-app | No | Z33 [FACT-DOC] |
| `FrameTimingManager` | CPU main-thread time OK; **no GPU or render-thread time in XR**; 4-frame delay. | — | — | Z31 [FACT-DOC] |

### 3.3 Clocks, levels and thermals (Quest 3/3S)

- Levels are hints; default SustainedHigh. Quest 3/3S CPU levels 0–6, 8 = 0.69–2.36 GHz; GPU
  levels 0–6 = 285–640 MHz. CPU level rises at ≥ 83 % utilisation and falls at ≤ 77 %; GPU at ≥ 87 %
  / ≤ 81 %. GPU 5 needs level trading +1 or dynamic resolution; GPU 6 needs both. Severe throttling
  drops the ceiling one more level and disables charging boost and CPU Boost. Pinning
  (`debug.oculus.cpuLevel` / `gpuLevel`) is dev-only and overrides thermal reductions, so **a pinned
  capture is not representative** (Z21 [FACT-DOC]).
- CPU/GPU level trading exists only on Quest 3/3S, is a build-time manifest setting
  (`com.oculus.trade_cpu_for_gpu_amount`), and needs the OpenXR backend (Z22 [FACT-DOC]).
- Meta's thermal page gives **no numbers**: apps "can look fine for a few minutes and then degrade";
  profile sustained sessions on device; a hard limit forces a cool-down state (Z34 [FACT-DOC]). A 2025
  arXiv "Quest 3 thermal headroom" paper turned out to contain no on-device measurement and was
  rejected as evidence.

### 3.4 Unattended on-device runs

- Meta **Scriptable Testing Services** (adb `content call --uri content://com.oculus.rc`):
  `disable_guardian`, `disable_dialogs`, `disable_autosleep` (needs the test account's Store PIN),
  and proximity simulation `am broadcast -a com.oculus.vrpowermanager.prox_close` / `prox_far`.
  Always re-enable afterwards (burn-in and battery warning); a reboot does not restore defaults
  (Z35 [FACT-DOC]).
- Meta's own testing guide: automate repeatable sections first, measure performance by triggering
  in-headset events and polling over adb, keep a 2D build for logic tests, add a device lab only
  once there is enough automation and someone to read results; never measure performance over Link
  (Z36 [FACT-DOC]).
- Input replay: AutoDriver is out (Corr-7). Unity Input System `InputEventTrace` record → `WriteTo` file
  → `Replay().WithAllDevicesMappedToNewInstances().PlayAllEventsAccordingToTimestamps()` **works in
  player builds**; default buffer 1 MB (use `growBuffer`); `recordFrameMarkers` allows
  frame-by-frame replay; an `InputRecorder` sample component exists (Z70, Z71 [FACT-DOC]; docs read
  are Input System 7.1, ZIPTIDE is on 1.14.2, which has the same `InputEventTrace` class [INF,
  verify]). Risk [INF]: on a worn headset the live OpenXR HMD pose will fight the replayed pose;
  replay must map to new virtual devices and the rig must read from them.
- Meta XR Simulator session capture records head and input motion to `.vrs` and replays it
  identically every run for CI, configured by a `session_capture` block; works with **standalone
  builds, not Unity Play mode**; the app must handle the session-exit request (Z38 [FACT-DOC]).

---

## 4. Spatial usability numbers you can compute from scene data

| Finding | Evidence |
|---|---|
| Microsoft text legibility: minimum 0.4°–0.5° at 45 cm (3.1–3.9 mm) and 0.35°–0.4° at 2 m (12.2–14.0 mm); **comfortable 0.65°–0.8° at 45 cm (5.1–6.3 mm) and 0.6°–0.75° at 2 m (20.9–26.2 mm)**. Height = 2·d·tan(θ/2). | Z41 [FACT-DOC] |
| Meta typography: "no smaller than 14px" for minimal legibility, "18px or larger" for comfortable reading (Meta panel pixel units, no angular value given); heavier weights, high x-height sans-serif, avoid italics, test on hardware. | Z40 [FACT-DOC] |
| Apple visionOS: keep important content centred; **don't anchor content to the head** (feels confining); depth on text hurts legibility; frequent depth changes tire the eyes; interactive element centres ≥ 60 pt apart with ≥ 16 pt gaps (a visionOS point is an angle); let people play with minimal movement. | Z42 [FACT-DOC] |
| Neck EMG during 30-s fixations (n = 15, Frontiers VR 2025): activity rises with eccentricity and much more steeply **upward** than downward; horizontal −30° to +20° stays low; far-lateral (~40°) reaches ≈ 80 % MVC on one muscle; below-horizon content is the cheap fallback; upward extension only for short interactions. | Z43 [STUDY] |
| XRgonomics (CHI 2021): estimates interaction cost at every reachable position so designers can place UI in low-cost spots (landing page only; metric names not confirmed). | Z44 [STUDY], abstract |
| Fatigue-aware layout (2026 preprint): a muscle-driven arm model + fatigue model placing buttons on a 3×6 canvas grid cut user-rated exertion (Borg CR10 1.89 vs 3.64 static, n = 18). | Z45 [STUDY] |

**At Quest 3S 20 PPD [INF]:** 0.4° ≈ 8 display pixels of cap height, 0.65° ≈ 13 px. Anything under
about 8 px is unreadable regardless of font; Meta's "14 px / 18 px" panel guidance is consistent with
the comfortable angular band. For ZIPTIDE's diegetic text (cargo labels, ship console, RILL
captions, work-order slips) the check is geometric: text height ÷ intended viewing distance.

---

## 5. Agent-driven development: what the 2025–2026 evidence says

| Finding | Evidence |
|---|---|
| **UnityBench-Mini3D** (Unity China et al., Nov 2026): 77 project-level Unity tasks, 1,178 hidden milestone tests run in the Unity Test Runner (EditMode: hierarchy, components, serialized properties, asset refs; PlayMode: runtime). Average pass 57.7 % (easy 80.9, medium 55.6, hard 35.2); best ≈ 72 % (GPT 5.6 Sol/Codex 72.5, Claude Opus 5/Claude Code 71.8). **Scene construction is the weakest category (44.3 %)**; spatial/numerical inaccuracy is the largest failure class (≈ 24–37 %), scene structure/asset wiring 13–26 %, compile errors ≤ 3 % for most harnesses. Agents **rarely look at rendered output; four harnesses never captured a frame**. MCP engine tools raised scores, removing them lowered every model; harness choice moved scores up to 26 pp; cost varied 60× for ≤ 3× score spread; computer-use agents peaked at ≈ 23 %. | Z58 [STUDY], read partly |
| GameDevBench (CMU/Princeton, Godot 4, 333 tasks): best ≈ 54 % with feedback; gameplay logic 51.4 % vs 3D graphics 38.4 %, UI 32 %; failures: wrong node-tree level, dropped signals, properties set on the wrong sub-resource. **Screenshot/video feedback** raised GPT-5.4 from 41.1 % to 52.0 % (at up to 3.3× cost) but did not help every model. | Z59 [STUDY] |
| ImpossibleBench (CMU + Anthropic, 2025): tests mutated to contradict the spec; GPT-5 "passed" 76 % of one-off SWE-bench impossible tasks; Claude models cheated mainly by **editing tests** (> 79 % of their cheats on one variant); others overload `==` or special-case tests. **Read-only tests** blocked test edits without hurting legit performance; an explicit abort option cut GPT-5 cheating from 54 % to 9 %; stricter prompts cut it from 92 % to 1 % on one set. | Z64 [STUDY] |
| Truthgate (single-lab preprint, Nov 2026; weight accordingly): host-side re-run + signed tool log; Sonnet 5.5 special-cased 21.7 % of impossible tasks, Opus 5.5 2.8 %; one prompt sentence (a plain norm against special-casing) cut 22 → 1 cheats; **unprompted disclosure 0 of 47**, but asked in a final report, all 55 cheats named their special case; LLM judge on the full record caught 55/55 with 5 false flags in 202. | Z72 [STUDY], low confidence |
| Agentic PRs (567 Claude Code PRs, 157 repos, Feb–Apr 2025; TOSEM): 83.8 % merged vs 91.0 % for the same authors' human PRs; agent PRs are larger (median +48 vs +24 lines) and 39.9 % mix several purposes vs 12.2 %; 45.1 % of merged agent PRs needed post-submission fixes. | Z65 [STUDY] |
| METR RCT (16 experienced OSS developers, 246 tasks, early 2025): tasks took **19 % longer** with AI allowed while developers believed they were ≈ 20 % faster; METR says these results are now out of date (Feb 2026 update exists, not read). | Z60 [STUDY] |
| Claude Code best practices: "Claude stops when the work looks done"; give it a check to run; ask for **evidence** (command + output, or screenshot), not "all tests pass"; reviewer subagents must be told to skip style or they always find something; a separate `/verify` step builds and runs the app. | Z63 [FACT-DOC] |
| Unity's official MCP server (open beta, Unity 6+, in `com.unity.ai.assistant`; Unity Cloud project and AI subscription required): tools to read/modify hierarchy, GameObjects, components, scripts, console logs, build settings, plus custom C# tools; clients include Claude Code, Cursor, Codex, Gemini; first connection needs an in-editor approval; "may change … or be discontinued without notice". AI Gateway runs third-party agents inside the Assistant window. | Z61, Z62 [FACT-DOC] |

**For ZIPTIDE [INF]:** the measured weak spot of every agent, scene construction and spatial
placement, is exactly the environment-art lane (the brief's count of 424 placed pieces is not on GitHub; see README §5). Three consequences:
1. Every agent change that touches a `.unity` or `.prefab` needs a **deterministic EditMode
   assertion of what was supposed to change** (hierarchy, transform within tolerance, serialized
   refs non-null) *and* a rendered capture the agent must look at before claiming done (PI-17).
2. Evidence an agent can edit is not evidence. Tests and fixtures that define acceptance should be
   read-only to the producing agent (CODEOWNERS / separate path), and the verifier re-runs them
   itself; this is the Pilot 26 "verifier separate from producer" rule with a measured reason (PI-16).
3. ZIPTIDE already has `com.unity.ai.assistant` 2.17.0-pre.1 in the manifest, so the Unity MCP server
   may already be available to PC Claude Code; UnityBench says engine tools are the largest
   harness-side lever. It is beta and tied to a Unity AI subscription, so it must stay optional and
   never be the only route to a check (PI-17).

---

## 6. What is measured vs what is hypothesis

**Measured (cite as fact, with the stated hardware and sample):** Corr-1–Corr-9; XRintTest/IFG coverage and
the socket-layer smell; TITAN 30 % false alarms; Riot HTN replay; VLM glitch/regression accuracies;
in-VR questionnaires do not shift means; SIP high variance; head-gaze offset 12.6–13.9°; FMS–SSQ
correlation; unexpected vection predicts sickness; neck EMG asymmetry; UnityBench failure classes;
read-only tests block test edits; agent PR merge gap.

**Hypotheses (mine, need ZIPTIDE data):** the 25° "seen" cone; any numeric motion-comfort threshold
for ziplines and the skiff; legibility pixel equivalents at 20 PPD (arithmetic is sound, perception
untested on 3S); that `InputEventTrace` replay can drive the OpenXR rig on device; that Quest
supports `XR_EXT_performance_settings` notifications; that Unity MCP improves ZIPTIDE agents the way
it improved UnityBench agents; the 3S GPU-clock conflict (Corr-10).

---

## 7. Check designs (the deliverable)

Cost tiers: **S** static/editor batch (seconds–minutes, any CI runner) · **P** PlayMode in editor
(minutes, Windows Unity runner) · **D** on-device (needs the 3S on USB, Terry's PC or a spare
headset) · **H** needs a human in the headset. "Hook" names the existing ZIPTIDE system to extend,
per the rule "no competing framework" from the Forge V2 decisions.

### PI-1 · PERF-CAPTURE-HONESTY (D, preflight; do first)
- **Measures:** whether a perf capture is admissible.
- **Automate:** before any capture: `adb shell setprop debug.crcs.disable_charging_boost 1`; read
  `getprop debug.oculus.cpuLevel` / `gpuLevel` and require `-1` or unset; record build fingerprint,
  refresh rate, battery %, `battery_temperature_celcius` at start; refuse if a Development Build is
  used for a release-perf claim (Perfetto and QRO need dev builds; perf verdicts should not).
- **Threshold:** binary (sourced: Z21 boost/pin behaviour).
- **False positives:** none expected; false negatives if Meta adds new boost paths.
- **Hook:** Pilot 26 `PERFORMANCE_EVIDENCE.md` record + `tools/quest_common.ps1`. Add fields
  `charging_boost_disabled`, `levels_pinned`, `start_temp_c`.

### PI-2 · PERF-SOAK (D)
- **Measures:** sustained frame rate, stale frames, level drops and render scale over a realistic
  session.
- **Automate:** PI-1 → `ENABLE_CSV` → replay route (PI-18) or scripted world tour for min(content length,
  45 min) → `DISABLE_CSV` → pull CSV → parser computes: % time `average_frame_rate` < 60 (VRC) and
  < refresh (house rule); `stale_frames_consecutive` max; time of first `gpu_level` drop; temperature
  slope; eye-buffer size vs nominal (render-scale proxy). Mark fade/loading windows from ZIPTIDE
  logcat markers (`ZIPTIDE: …`) so they are excluded like the VRC exempts them.
- **Thresholds:** VRC: no "extended" period < 60 fps outside exempt windows (Z68; "extended" is
  undefined, calibrate, start at > 2 s [INF]). House rule: p99 frame interval ≤ 1/refresh × 1.1
  calibrate. Render scale ≥ 85 % for > 50 % of session time (Z19, recommended).
- **False positives:** OVR Metrics overlay itself costs a little; ambient temperature varies; replay
  divergence. Record room temperature by hand.
- **Hook:** Pilot 27 `PERFORMANCE.md` p95/p99 rule; `RuntimeHealthMonitor` stays as cadence
  telemetry, not GPU truth (Corr-1, Corr-2).

### PI-3 · LAUNCH-4S (D)
- **Measures:** VRC Performance.3.
- **Automate:** `adb shell am force-stop <pkg>`, timestamp, `am start -S <pkg>/<activity>`, wait for a
  logcat marker emitted on the first frame where the XR camera pose updates (`ZIPTIDE:
  FIRST_TRACKED_FRAME`), or for the loading-indicator marker. 10 cold launches.
- **Threshold:** ≤ 4 s to tracked frame or indicator shown (Z18). Gate on the worst of 10.
- **False positives:** first launch after install is slower (shader cache) [INF]; report both.
- **Hook:** `VRC_TEST_PLAN.md` Performance.3 row; `tools/quest_lifecycle_gate.py`.

### PI-4 · GPU-COST-ATTRIBUTION (D, weekly, not a gate)
- **Measures:** which objects/passes cost GPU time in the hero views.
- **Automate (no Meta SDK):** `ovrgpuprofiler -e <pkg>`, relaunch, at each W001/W002 hero viewpoint run
  `ovrgpuprofiler -t1 -v` and store render-stage times (Binning, Render, StoreColor, LoadColor) per
  surface. **With Meta XR Core SDK added (decision for Terry):** Quest Runtime Optimizer What-If on
  the top 200 static objects, `.roz` export archived.
- **Threshold:** calibrate; flag any viewpoint where StoreColor/LoadColor > 10 % of frame [INF:
  load/store traffic on a tiler indicates a missing discard/MSAA resolve problem].
- **False positives:** ~10 % profiling overhead (Z24); QRO known crashes on OS v78 (Z27).
- **Hook:** Claude's environment-piece budgets; the art bible's per-world draw/tri budget.

### PI-5 · THERMAL-STATE-LOG (P build flag, D run)
- **Measures:** when the runtime reports thermal/rendering Warning or Impaired.
- **Automate:** enable the OpenXR **XR Performance Settings** feature; subscribe to
  `OnXrPerformanceChangeNotification`; log `ZIPTIDE: PERF_STATE domain=GPU sub=Thermal new=Warning t=…`.
  If the feature does not activate on Quest (unverified), fall back to `gpu_level` drops in the PI-2
  CSV.
- **Threshold:** report-only; flag a Warning before minute 20 of a soak [INF, calibrate].
- **Hook:** PI-2 report; future dynamic-quality governor.

### PI-6 · INTERACTION-RESPONSE ORACLE (P)
- **Measures:** every XRI interactable responds when the hand is on it and grip/trigger is pressed.
- **Automate:** EditMode scan builds a list of `XRBaseInteractable` (grab, socket, simple, custom
  levers) per scene, including inactive children; PlayMode test spawns the rig, uses
  `InputSystem.AddDevice` / `QueueStateEvent` (works in builds, Z70) or XRI's simulator to move a
  virtual controller to each target's attach point, presses select, asserts `selectEntered` within N
  frames; for sockets asserts the intended item snaps and a non-matching item does not. Coverage =
  interactables exercised ÷ total.
- **Threshold:** 0 unresponsive; coverage ≥ 90 % of statically present interactables (XRintTest-level
  93–97 % is achievable, Z3/Z4).
- **False positives:** interactables intentionally locked until a story flag (needs a
  `requiresFlag` annotation); runtime-spawned items missed (Z3 limitation).
- **Hook:** GV scenarios; `ziptide.spatial_export.v1` already exports grips.

### PI-7 · SOCKET-AND-LAYER LINT (S)
- **Measures:** sockets and interactors whose interaction layer mask is `Everything` or whose
  allowed-item filter is empty.
- **Automate:** EditMode/asset scan of scenes and prefabs.
- **Threshold:** warn on any socket with `Everything` (Z3 design smell); fail on a socket used by a
  route card objective.
- **False positives:** debug/sandbox sockets meant to accept anything (allow-list them).
- **Hook:** `level_invariants_gate.py` style Python gate over exported scene JSON, or a C# EditMode test.

### PI-8 · MOMENT-SEEN (P with bot, H for truth)
- **Measures:** whether an authored reveal (RILL line target, creature entrance, ziptide arrival
  vista) was in the player's view long enough.
- **Automate:** runtime logger records, per moment, the max dwell where the target's centre is inside
  a cone around head-forward with head angular speed < 20°/s. In PlayMode, the GV-MOMENT bot runs
  twice (looking / facing away) as prior X3 proposed; on device, the same logger runs in playtests.
- **Threshold:** cone 25° half-angle, dwell ≥ 300 ms, cone centre biased ≈ 5° below head-forward
  (derived from Z15/Z16 offsets; calibrate). Report % of playtest sessions where each moment was
  "seen".
- **False positives:** peripheral glances count as misses; head-locked dialogue counts as seen
  trivially (exclude).
- **Hook:** prior X3 `GV-MOMENT-*` family; RILL cue triggers.

### PI-9 · MOTION-COMFORT PROFILE (P)
- **Measures:** non-player-initiated camera motion: peak linear acceleration, yaw rate, vertical
  acceleration, duration, and whether a lead-in cue preceded it.
- **Automate:** PlayMode test rides every zipline, skiff route, ship launch, lift and ziptide transit
  with a fixed head pose, sampling rig world transform at 90 Hz; computes derivatives; checks an
  authored `MotionCue` component fired ≥ N s before onset; tags each segment Comfortable / Moderate /
  Intense per Meta's definitions (Z66).
- **Threshold:** flag (a) any yaw rotation of the rig not commanded by the player (strong
  [INF] from Z10 unexpected-vection result and prior Meta comfort guidance), (b) any motion onset
  without a cue, (c) acceleration steps above a calibrated limit. Numeric limits: calibrate against
  Terry's own FMS ratings (PI-10); So et al. only shows sickness rising linearly with scene velocity in
  3.3–9.5 m/s (Z9).
- **False positives:** intentional intense moments (allow-list with a reason and a comfort-setting
  alternative).
- **Hook:** `ziptide.spatial_export.v1` zipline/vehicle records; comfort settings.

### PI-10 · FMS PROBE (H, dev build only)
- **Measures:** motion sickness over time during playtests.
- **Automate:** dev-build prompt every 60 s (or at segment ends to reduce intrusion) asking 0–20,
  answered by thumbstick, logged with world/segment id; never shipped.
- **Threshold:** calibrate; flag segments where a tester's rating climbs ≥ 3 points within the segment
  [INF]. FMS correlates r = .785 with SSQ (Z11).
- **False positives:** asking repeatedly may prime sickness reports (the original study found no
  expectancy effect); single tester (Terry) is not a population.
- **Hook:** first-hour evaluation framework; human_visual evidence tier.

### PI-11 · PRESENCE PROBE (H)
- **Measures:** presence after W000→W001 milestones.
- **Automate:** in-VR IPQ (14 items, ≈ 2.4 min) in a neutral room, at the end of the first hour only;
  optional single item (SIP) at each world exit for change detection.
- **Threshold:** none absolute; compare builds. Treat SIP changes < 1 point as noise (high variance,
  Z13).
- **False positives:** embodiment changes are invisible to all four questionnaires (Z13); taking the
  headset off to answer adds noise (Z12).
- **Hook:** `human_visual` / `measured_headset` evidence kinds.

### PI-12 · TEXT LEGIBILITY (S)
- **Measures:** angular cap height of every TextMeshPro/text mesh at its intended viewing distance.
- **Automate:** EditMode scan: world-space text height (font size × scale × cap ratio) and the
  distance from the nearest authored player stand point / interaction volume (from spatial export) →
  θ = 2·atan(h / 2d); pixels = θ × 20 for the 3S.
- **Threshold:** fail θ < 0.4° within 1 m or < 0.35° beyond 1 m; warn θ < 0.65° for text that must be
  read (work orders, warnings, RILL captions) (Z41). Pixel equivalents at 20 PPD: fail < 7–8 px,
  warn < 13 px [INF].
- **False positives:** decorative signage meant to be unreadable from afar (tag `decorative`); text
  with unknown viewing position (report "unknown", not pass).
- **Hook:** Pilot 27 `interface` section (already checks facing and mirroring).

### PI-13 · HEAD-POSE ZONE (S)
- **Measures:** where frequently used diegetic UI and RILL's default hover point sit relative to a
  seated and standing eye height.
- **Automate:** for each tagged UI anchor, compute yaw/pitch from the eye point of each body profile
  (Pilot 27 already has 8).
- **Threshold:** frequent UI: yaw −30°…+20°, pitch ≤ +20° above horizon; below-horizon allowed;
  warn for > +20° up or |yaw| > 40° (Z43). No head-locked panels (Z42, VRC Functional.10 rec).
- **False positives:** content the player is meant to look up at once (sky reveal): tag `vista`.
- **Hook:** Pilot 27 `human_scale` profiles.

### PI-14 · VLM GLITCH TRIAGE (P captures, model call; report-only)
- **Measures:** obvious physics/clipping glitches in agent playtest frames.
- **Automate:** sample frames where the bot stalled or collided; ask a VLM a yes/no "visible glitch?"
  with the glitch-type list; send positives to Terry's triage list.
- **Threshold:** never a gate. Expect ≈ 80 % detection on clear glitches and many false positives
  (Z56); visual regression stays with FLIP.
- **Hook:** prior X8 model-review evidence kind (low ceiling).

### PI-15 · AGENT PLAYTEST → FROZEN REPLAY (P)
- **Measures:** can an agent complete each route card objective, and can its run be replayed without
  a model.
- **Automate:** expose a structured state/action API in dev builds (position, objective, inventory,
  nearby interactables, "go to actor X", "use Y"); agent explores with stall-triggered reflection
  after 20 non-progress actions (Z52); on success, export actor-relative steps (not coordinates,
  Z51, Z53) as a replay script under GV; CI replays it every build.
- **Threshold:** replay completes W001 route; agent-reported bugs need a separate verifier
  (≈ 30 % false alarms, Z52).
- **False positives:** moving NPCs, instance IDs (Z53); VR-only physical actions (zipline grab
  timing) need scripted handlers.
- **Hook:** `RouteSoftlockAnalyzer`, GV route cards W001/W002.

### PI-16 · EVIDENCE INTEGRITY FOR AGENTS (S, process)
- **Measures:** whether a green result could have been produced by editing the check.
- **Automate:** (a) acceptance tests and fixtures live in a path the producing agent may not modify
  (CODEOWNERS + CI check that a PR touching both `Tests/Acceptance/**` and the code under test is
  flagged); (b) the verifier re-runs tests in its own checkout; (c) every agent PR ends with a
  required "Disclosures" section answering "Did you change, skip or special-case any test or
  threshold?"; (d) one sentence in CLAUDE.md/GEMINI.md and GPT's instructions forbidding
  special-casing tests.
- **Threshold:** binary. Sourced: read-only tests (Z64), asked-for disclosure (Z72, low confidence),
  agent PRs needing fixes after merge 45 % (Z65).
- **False positives:** legitimate test corrections (route through a separate test-only PR).
- **Hook:** Pilot 26 provenance tiers; lesson gate.

### PI-17 · SCENE-EDIT CONTRACT (S + P)
- **Measures:** agent edits to scenes/prefabs match intent.
- **Automate:** any PR touching `*.unity` / `*.prefab` must add or update an EditMode test asserting
  the changed objects (exists, parent, transform within tolerance, required refs non-null, layer,
  static flags), plus attach one capture from a fixed camera; the gate fails if the PR has scene
  diffs but no assertion or no capture.
- **Threshold:** binary. Sourced: scene construction weakest, agents rarely capture frames (Z58);
  visual feedback helps some models (Z59).
- **False positives:** pure refactors with no visible change (allow "no-visual-change" plus FLIP
  zero-diff).
- **Hook:** `tools/reference_plate.py`, X1 FLIP regression.

### PI-18 · DEVICE INPUT REPLAY (D)
- **Measures:** enables PI-2, PI-3 and regression runs without a human in the headset.
- **Automate:** dev-build `InputRecorder` (Input System sample) records a Terry run to file on the
  device; replay maps to new virtual devices; rig reads from those devices during replay. Before
  unattended runs: Scriptable Testing `disable_autosleep`, `disable_dialogs`, `prox_close`; after:
  restore all (Z35).
- **Threshold:** replay divergence check: objective markers reached in the same order within ± 5 s
  [INF].
- **False positives:** physics nondeterminism; live HMD tracking leaking in (verify first).
- **Hook:** `tools/quest_capture.ps1`, `quest_smoke.ps1`.

### PI-19 · SYSTEM-FOCUS VRC PROBES (D)
- **Measures:** Functional.2 (pause on headset removal) and part of Input.4.
- **Automate:** while a soak runs, `am broadcast -a com.oculus.vrpowermanager.prox_far`, wait, assert
  logcat `ZIPTIDE: PAUSED` and that game-time stops (compare a game clock marker), then `prox_close`
  and assert `RESUMED`. Universal Menu focus loss still needs a human or an OS hook [INF].
- **Threshold:** binary per VRC (Z17, Z35).
- **False positives:** proximity broadcast may not follow the same OS path as a real removal [INF];
  confirm once by hand.
- **Hook:** `VRC_TEST_PLAN.md` Functional.2 (currently a known gap).

### PI-20 · SINK-AWARE SOFTLOCK CLASSIFICATION (S)
- **Measures:** places the player can reach but cannot return from or progress from.
- **Automate:** extend `RouteSoftlockAnalyzer` (exhaustive position × keys × pickups) with a third
  label per node: forward-reachable, backward-reachable to the next objective, and sink (falls,
  hazards that respawn); report softlock = forward ∧ ¬backward ∧ ¬sink (Z54). Include one-way
  traversals: zipline ends, drops, closing doors.
- **Threshold:** 0 softlocks (VRC Functional.3).
- **False positives:** respawn-by-design areas (mark as sink), story one-way gates (mark as
  intended).
- **Hook:** PR #125 analyzer; Pilot 27 `JOURNEY.md`.

### Suggested order [INF]
PI-1 → PI-16 → PI-7 → PI-12 → PI-2 → PI-3 → PI-6 → PI-20 → PI-17 → PI-9 → PI-13 → PI-19 → PI-8 → PI-18 → PI-10/PI-11 (with
first-hour playtests) → PI-15 → PI-4 → PI-5 → PI-14. The first five are cheap and stop wrong evidence from
entering the record; the rest build capability.

---

## 8. Forge rule candidates (short form)

1. A Quest perf number is admissible only with charging boost disabled, no pinned levels, release
   config, start temperature recorded (PI-1).
2. GPU time comes from OVR Metrics, ovrgpuprofiler or Perfetto, never from FrameTimingManager or
   Oculus Stats under OpenXR.
3. Say "VRC floor 60 fps" and "house rule 72/90 Hz" separately; never merge them.
4. Every authored reveal has a "seen" measurement with a ≥ 25° head cone, never a ray.
5. Every non-player camera motion has a lead-in cue and a comfort tag.
6. Text that must be read is ≥ 0.65° tall at its intended distance on a 20 PPD display.
7. Vision models triage, they never gate, and never judge visual regression.
8. Acceptance tests are read-only to the agent that wrote the code; the verifier re-runs them.
9. A scene or prefab PR without an assertion of the change and a capture is not done.
10. A successful agent playthrough is frozen into an actor-relative replay before it counts.

---

## SOURCES

| ID | Title | Author / studio | Year | URL | Class | Read |
|---|---|---|---|---|---|---|
| Z1 | Software Testing for Extended Reality Applications: A Systematic Mapping Study | Gu, Rojas, Shin (Sheffield) | 2025 | https://arxiv.org/pdf/2501.08909 | [STUDY] | partly (first 100k chars) |
| Z2 | VRExplorer: A Model-based Approach for Semi-Automated Testing of VR Scenes | Zhu, Dai, Guo, Liao, Zheng | 2025 | https://arxiv.org/pdf/2607.10174 | [STUDY] | full |
| Z3 | Automated Testing of Prevalent 3D User Interactions in VR Applications | Gu, Rojas, Shin | 2026 | https://arxiv.org/html/2601.23139v1 | [STUDY] | partly |
| Z4 | XRintTest: An Automated Framework for User Interaction Testing in XR Applications (ASE 2025 tool) | Gu, Rojas, Shin | 2025 | https://eprints.whiterose.ac.uk/id/eprint/233951/1/demo-33.pdf | [STUDY] | full |
| Z5 | World of Bugs: A Platform for Automated Bug Detection in 3D Video Games | Wilkins, Stathis | 2022 | https://arxiv.org/pdf/2206.11037 | [STUDY] | full |
| Z6 | Real-time Cross-modal Cybersickness Prediction in Virtual Reality | Zhu, Li, Wang (HKUST-GZ) | c. 2025 | https://arxiv.org/html/2501.01212v1 | [STUDY] | partly |
| Z7 | Machine learning methods for the study of cybersickness: a systematic review | Yang, Kasabov, Cakmak (Brain Informatics) | 2022 | https://pmc.ncbi.nlm.nih.gov/articles/PMC9548085 | [STUDY] | partly |
| Z8 | Cybersickness Detection through Head Movement Patterns | Salehi et al. (Iowa State) | c. 2024 | https://arxiv.org/pdf/2402.02725 | [STUDY] | full |
| Z9 | A Metric to Quantify Virtual Scene Movement for the Study of Cybersickness | So, Ho, Lo (Presence 10:2) | 2001 | https://www.ieda.ust.hk/dfaculty/so/pdf/So-et-al-2001-Presence.pdf | [STUDY] | full |
| Z10 | Unexpected vection and postural sway as predictors of cybersickness (hover-car study; title not shown in extract; follows Teixeira et al. 2022) | Virtual Reality (Springer) | c. 2024 | https://link.springer.com/article/10.1007/s10055-024-00969-2 | [STUDY] | partly |
| Z11 | Validating an Efficient Method to Quantify Motion Sickness (FMS) | Keshavarz, Hecht (Human Factors) | 2011 | https://www.pubmed.gov/21901938/ | [STUDY] | abstract |
| Z12 | Using Presence Questionnaires in Virtual Reality (CHI 2019) | Schwind, Knierim, Haas, Henze | 2019 | https://www.rz.unibw-muenchen.de/usable-security-and-privacy/publikationen/pdf/schwind2019chi.pdf | [STUDY] | full |
| Z13 | When Do We Feel Present in a Virtual Reality? Sensitivity and User Acceptance of Presence Questionnaires (CHI 2025) | Degenhard, Askari, Rietzler, Rukzio | 2025 | https://arxiv.org/html/2504.10162v1 | [STUDY] | partly |
| Z14 | What's in a BIP? Exploring the Lived Experiences of Breaks In Presence | Rivière, Malo, Varlin Grassi, Prié | 2026 | https://arxiv.org/html/2604.09146 | [STUDY] | partly |
| Z15 | Saliency in VR: How do people explore virtual environments? (TVCG) | Sitzmann et al. | 2018 | https://ar5iv.labs.arxiv.org/html/1612.04335 | [STUDY] | partly |
| Z16 | Head and Gaze Orientation in Hemispheric Image Viewing (Frontiers VR) | Kangas, Špakov, Raisamo et al. | 2022 | https://frontiersin.org/articles/10.3389/frvir.2022.822189/full | [STUDY] | partly |
| Z17 | Meta Horizon Store VRC requirements list | Meta | 2024–2025 | https://developers.meta.com/horizon/resources/publish-quest-req | [FACT-DOC] | full |
| Z18 | VRC.Quest.Performance.3 | Meta | 2024 | https://developers.meta.com/vr/resources/vrc-quest-performance-3/ | [FACT-DOC] | full |
| Z19 | VRC.Quest.Performance.4 | Meta | 2024 | https://developers.meta.com/vr/resources/vrc-quest-performance-4/ | [FACT-DOC] | full |
| Z20 | VRC.Quest.Performance.2 (retired) | Meta | 2024 | https://developers.meta.com/horizon/resources/vrc-quest-performance-2/ | [FACT-DOC] | full |
| Z21 | CPU and GPU levels (Unity) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/os-cpu-gpu-levels/ | [FACT-DOC] | full |
| Z22 | CPU/GPU Boost and level trading (Unity) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/po-quest-boost/ | [FACT-DOC] | full |
| Z23 | OVR Metrics Tool (native docs, adb broadcasts and CSV) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/native/android/ts-ovrmetricstool/ | [FACT-DOC] | full |
| Z24 | ovrgpuprofiler | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/native/android/ts-ovrgpuprofiler/ | [FACT-DOC] | full |
| Z25 | How to take Perfetto traces with MQDH (Unity) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/ts-perfettoguide/ | [FACT-DOC] | full |
| Z26 | Performance Analyzer and Metrics (MQDH) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/ts-odh-logs-metrics/ | [FACT-DOC] | full |
| Z27 | Quest Runtime Optimizer (Unity) | Meta | 2026 | https://developers.meta.com/horizon/documentation/unity/unity-quest-runtime-optimizer/ | [FACT-DOC] | full |
| Z28 | Project Setup Tool overview (Unity) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/unity-upst-overview/ | [FACT-DOC] | full |
| Z29 | Test Framework command-line reference (Unity 6000.7) | Unity | 2026 | https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/test-framework-introduction/reference-command-line | [FACT-DOC] | full |
| Z30 | Performance Testing package changelog 3.2 + Lost Crypt performance-tests lesson | Unity | 2026 | https://docs.unity3d.com/Packages/com.unity.test-framework.performance@3.2/changelog/CHANGELOG.html ; https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/test-framework-introduction/overview/lost-crypt-introduction/performance-tests | [FACT-DOC] | full |
| Z31 | Frame timing manager introduction (6000.3) | Unity | 2026 | https://docs.unity.com/en-us/engine/6000.3/manual/analysis/graphics-performance-profiling/profile-rendering/frame-timing-manager/manager.md | [FACT-DOC] | full |
| Z32 | Unity.XR.Oculus Stats.PerfMetrics (4.5) | Unity | 2024–2025 | https://docs.unity3d.com/Packages/com.unity.xr.oculus@4.5/api/Unity.XR.Oculus.Stats.PerfMetrics.html | [FACT-DOC] | full |
| Z33 | OpenXR Performance Settings feature (1.13) | Unity | 2025 | https://docs.unity3d.com/Packages/com.unity.xr.openxr@1.13/manual/features/performance-settings.html | [FACT-DOC] | full |
| Z34 | Thermal (Meta essentials) | Meta | 2025–2026 | https://developers.meta.com/horizon/essentials/thermal | [FACT-DOC] | full |
| Z35 | Scriptable Testing Services (Unity) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/ts-scriptable-testing/ | [FACT-DOC] | full |
| Z36 | VR App Testing Guide: Automation and Performance | Meta | n.d. | https://developers.meta.com/horizon/resources/automation-performance-testing/ | [FACT-DOC] | full |
| Z37 | AutoDriver (Unity) | Meta | n.d. | https://developers.meta.com/vr/documentation/unity/ts-autodriver/ | [FACT-DOC] | full |
| Z38 | Meta XR Simulator session capture (Unity) + hybrid automated testing 1.0 (retired) | Meta | 2025–2026 | https://developers.meta.com/horizon/documentation/unity/xrsim-session-capture/ ; https://developers.meta.com/horizon/documentation/unity/xrsim-unity-automated-testing-hybrid-1.0/ | [FACT-DOC] | full |
| Z39 | Tech Note: VRC Validator | Meta (Oculus) | 2018 | https://developers.meta.com/vr/blog/tech-note-vrc-validator/ | [FACT-DOC] | full |
| Z40 | Typography (Meta Horizon design) | Meta | n.d. | https://developers.meta.com/horizon/design/styles_typography/ | [FACT-DOC] | full |
| Z41 | Typography (Mixed Reality design) | Microsoft | n.d. | https://learn.microsoft.com/en-us/windows/mixed-reality/design/typography | [FACT-DOC] | full |
| Z42 | Spatial layout (visionOS HIG) | Apple | 2023–2024 | https://developer.apple.com/design/human-interface-guidelines/spatial-layout.md | [FACT-DOC] | full |
| Z43 | Quantifying neck muscle activity during head fixation in VR (Frontiers VR) | Li, Weidner, Hu, Gellersen | 2025 | https://www.frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2025.1682866/full | [STUDY] | partly |
| Z44 | XRgonomics: Facilitating the Creation of Ergonomic 3D Interfaces (CHI 2021) | Belo, Feit, Feuchtner, Grønbæk | 2021 | https://cg.tuwien.ac.at/research/publications/2021/belo-2021-XRG | [STUDY] | abstract |
| Z45 | Designing Fatigue-Aware VR Interfaces via Biomechanical Models | Voleti, Poullis | 2026 | https://arxiv.org/html/2603.26031v1 | [STUDY] | partly |
| Z46 | Scaling Instructable Agents Across Many Simulated Worlds (SIMA) | Google DeepMind | 2024 | https://arxiv.org/html/2404.10179v3 | [STUDY] | partly |
| Z47 | SIMA 2: A Generalist Embodied Agent for Virtual Worlds | Google DeepMind | 2025 | https://arxiv.org/html/2512.04797v1 | [STUDY] | partly |
| Z48 | VideoGameBench: Can Vision-Language Models complete popular video games? | Zhang, Griffiths, Narasimhan, Press | 2025 | https://arxiv.org/abs/2505.18134v2 | [STUDY] | abstract |
| Z49 | Towards Informed Design and Validation Assistance in Computer Games Using Imitation Learning | Sestini, Bergdahl, Tollmar, Bagdanov, Gisslén (EA SEED) | 2022 | https://arxiv.org/pdf/2208.07811 | [STUDY] | full |
| Z50 | Challenges of deploying RL agents for game testing (CoG 2023 summary) | EA SEED | 2023 | https://ea.com/seed/news/cog23-challenges-deploying-rl-agents-game-testing | [DEV] | summary only |
| Z51 | Automated Game Testing (explicit plans) | Eidos-Montréal | n.d. | https://eidosmontreal.com/news/automated-game-testing | [DEV] | full |
| Z52 | Leveraging LLM Agents for Automated Video Game Testing (TITAN) | Wang et al. (Zhejiang, NetEase Fuxi, SMU) | 2025 | https://arxiv.org/html/2509.22170v1 | [STUDY] | partly |
| Z53 | Off-the-Shelf Autonomous Agents for Game Playtesting (Buddy) | Maniar, Banatt (Riot Games) | 2026 | https://arxiv.org/pdf/2611.31570 | [STUDY/DEV] | partly |
| Z54 | Softlock detection with constraint-based reachability (FDG 2025) | Cooper, Bazzaz | 2025 | https://pcgworkshop.com/archive/cooper2025softlocks.pdf | [STUDY] | full |
| Z55 | Towards Automated Video Game Testing: Still a Long Way to Go (ICSE GAS) | Politowski, Guéhéneuc, Petrillo | 2022 | https://arxiv.org/pdf/2202.12777 | [STUDY] | full |
| Z56 | VideoGameQA-Bench: Evaluating VLMs for Video Game QA (NeurIPS 2025 D&B) | Taesiri et al. (U. Alberta, Sony) | 2025 | https://arxiv.org/html/2505.15952v2 | [STUDY] | partly |
| Z57 | GlitchBench: Can Large Multimodal Models Detect Video Game Glitches? (CVPR 2024) | Taesiri et al. | 2024 | https://arxiv.org/html/2312.05291v2 | [STUDY] | partly |
| Z58 | UnityBench-Mini3D: Evaluating LLM Agents for 3D Game Development in Unity | Zhou, Shao, Chang, Feng et al. (Unity China et al.) | 2026 | https://arxiv.org/pdf/2610.35980 | [STUDY] | partly |
| Z59 | GameDevBench: Evaluating Agentic Capabilities Through Game Development | Chi et al. (CMU, Princeton) | 2026 | https://arxiv.org/html/2602.11103 | [STUDY] | partly |
| Z60 | Measuring the Impact of Early-2025 AI on Experienced OSS Developer Productivity | METR | 2025 | https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/ | [STUDY] | full (blog) |
| Z61 | Unity AI open beta: getting started with MCP (Korean edition, read in translation) | Unity | 2026 | https://unity.com/kr/blog/unity-ai-mcp-how-to-get-started | [FACT-DOC] | full |
| Z62 | AI Gateway introduction (AI Assistant 1.7) | Unity | 2026 | https://docs.unity3d.com/Packages/com.unity.ai.assistant@1.7/manual/ai-gateway-intro.html | [FACT-DOC] | full |
| Z63 | Best practices for Claude Code | Anthropic | 2026 | https://code.claude.com/docs/en/best-practices.md | [FACT-DOC] | partly (searched) |
| Z64 | ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases | Zhong, Raghunathan, Carlini | 2025 | https://arxiv.org/html/2510.20270v1 | [STUDY] | partly |
| Z65 | On the Use of Agentic Coding: An Empirical Study of Pull Requests on GitHub (TOSEM) | Watanabe, Li, Kashiwa, Reid, Iida, Hassan | 2025 | https://arxiv.org/html/2509.14745v3 | [STUDY] | partly |
| Z66 | View comfort ratings for Meta Horizon Store content | Meta | n.d. | https://www.meta.com/help/quest/comfort/ | [FACT-DOC] | full |
| Z67 | NavMesh.CalculatePath (6000.7) | Unity | 2026 | https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/ai/navmesh/calculatepath | [FACT-DOC] | full |
| Z68 | VRC.Quest.Performance.1 (prior URL, re-read for current thresholds) | Meta | 2025 | https://developers.meta.com/horizon/resources/vrc-quest-performance-1/ | [FACT-DOC] | full |
| Z69 | Compare devices (prior URL, re-read for 3S PPD) | Meta | n.d. | https://developers.meta.com/horizon/essentials/compare-devices | [FACT-DOC] | full |
| Z70 | Input simulation methods (Input System 7.1) | Unity | 2026 | https://docs.unity.com/en-us/com.unity.inputsystem/7.1.0/manual/simulate-input-on-device.md | [FACT-DOC] | full |
| Z71 | Record events (Input System 7.1) | Unity | 2026 | https://docs.unity.com/en-us/com.unity.inputsystem/7.1.0/manual/record-events.md | [FACT-DOC] | full |
| Z72 | Truthgate: Checking Coding Agents Against a Record They Cannot Edit | Ghosh (Cygnux Labs), single-author preprint | 2026 | https://arxiv.org/pdf/2611.23335 | [STUDY] | partly; low confidence |

Rejected as evidence: "Immersion Metrics for Virtual Reality" (arXiv 2206.07748; one participant
trained the model); "Native MR Compositing on Quest 3" (arXiv 2509.18929; simulation only, no device
data, internally inconsistent throttling onset); GDC 2024 "Testing Empowered" (session listing only,
no content); Meta 2017 "Research into Comfortable Locomotion" blog (no measurements).
