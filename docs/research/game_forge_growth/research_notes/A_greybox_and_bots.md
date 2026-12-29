> Research note for `docs/research/game_forge_growth/` (2026-12-29). Written by a cloud Claude research pass; read `../02_RESEARCH_REPORT.md` first. Tags: (M) measured or published, (T) testimony, (I) inference. Nothing here is measured on Ziptide.

# Topic A: Greybox-first generation, automated playtest bots, self-healing loops, Quest perf capture

Researched 29 Dec 2026 for a Unity 6 (6000.2, URP) Quest 3/3S VR game built by one developer with AI agents on one RTX 3060 12 GB PC.

Tags: **(M)** measured or published data, **(T)** developer or vendor testimony, **(I)** my own inference. Items older than 2023 are marked **[pre-2023]**. Every (M) and (T) item has a URL in brackets, and the full list is at the end.

---

## 0. Main finding

The biggest change since the "AI-Orchestrated Game Forge" text was written is on Meta's side. Since mid-2026, Meta ships tools that do much of the "Chaos Bot" and perf-telemetry layer, and they are aimed at Claude Code, Codex and Gemini CLI:

- **Meta XR Operator** (Aug 2026). An OpenXR API layer that exposes an MCP server at localhost:8720. Through it an agent can take screenshots, press controller buttons, move thumbsticks, set head pose, read the Unity hierarchy and register custom C# MCP tools. (T) [S1]
- **Meta VR CLI / hzdb.** More than 40 MCP tools for installing and launching builds, pulling logs and Perfetto traces, and agent skills such as Perfetto analysis. (T) [S2][S3][S4]
- **Meta XR Simulator v207.** Supports headless operation "with AI agents through Meta's VR CLI and Agentic Tools Skills." (T) [S5]

(I) For Ziptide, the cheapest path to a working "drop-in bot plus telemetry digest" is to put together free Meta and Unity pieces (Operator/Simulator, Unity Test Framework, NavMesh queries, OVR Metrics CSV, Perfetto) behind one JSON digest. Training RL agents is not the place to start.

---

## 1. Greybox-first generation and validation

### 1a. Generating layouts from constraints

- **Mission graph vs space graph (Dormans).** Level design is treated as a chain of model transformations. A *mission* (a flowchart of player tasks) is embedded into a *space* (the geography). Graph rewrite rules, such as lock-and-key, turn a linear task chain into branches, and because only permitted rewrites are used the level stays solvable. Shape grammars then refine the space. The workflow is mixed-initiative. (M/T) [S6] **[pre-2023, 2011]**
- **Lock-and-key abstraction.** Any blocker counts as a lock and any enabler as a key (items, upgrades, passwords, event flags). Hard gates must be solved; soft gates (for example a tough monster) can be bypassed. One key can open many locks and one lock can need many keys. The advice is to generate the high-level plan separately from the physical layout. (T) [S7] **[pre-2023, 2021]**
- **Cyclic generation (Unexplored).** The level starts as a 5×5 grid of graph nodes. The generator places start, goal and one large loop between them, picks one of 24 predefined cycle types (for example two alternative routes, or a hub with a locked exit), then adds minor cycles and dead ends until the target size is reached. The graph is converted to tiles by doubling the grid for corridors, then expanding it 5×. The floorplan generator uses about 5,000 rewrite rules. (M) [S8] **[pre-2023, 2021]** The write-up describes no explicit completability validation beyond keeping lock and key pairs consistent. (M) [S8]
- **LLM to constraint language to solver (Xu & Verbrugge, FDG 2025).** An LLM translates a natural-language brief into a structured level description language. Simulated annealing then solves the layout as a facility-layout problem, and a Unity agent playtests the result. (M) [S9]
  - Over 10,000 generated levels: 88.22% were valid; 950 failed on unreachable keys and 228 ran past the time limit.
  - LLM parsing accuracy on "relationship" constraints was only 25.38% across scenes (GPT-4o-mini).
  - (I) Use the LLM for intent-to-spec translation only, and let a deterministic solver plus checker own the geometry.
- **Database-driven multi-floor 3D generation (Xu & Verbrugge, Aug 2025).** The LLM is used only offline, to build room, facility and mechanic databases. Generation is optimization plus a two-stage repair pass for navigability and playability. (M) [S10] I could not read the results numbers (the page was truncated).
- **Quality-diversity FPS maps (MAP-Elites, May 2026).** The method computes 46 topological features without simulation (walkable area, symmetry, loops, visibility-matrix statistics) and 23 emergent features from bot matches (pace, fight time and others), in Unity "Project Arena" with PyRibs. (M) [S11] No exact QD scores are given in the text.
- **Wave Function Collapse** is an alternative tile-level generator. Open-source Unity and C# implementations exist (for example DeBroglie, unity-wave-function-collapse-3d). [S12][S13] (I) WFC is suited to local detail such as kitbash props or district fill. It does not guarantee mission structure, so put it *under* a mission graph, never instead of one.

### 1b. Automated metrics on a greybox

- **Unity NavMesh queries** (Unity 6 core API plus the AI Navigation 2.0 package): `CalculatePath`, `SamplePosition`, `Raycast`, `FindClosestEdge`, `CalculateTriangulation`, runtime `NavMeshData` and links. (M, docs) [S14][S15] (I) These are enough to compute, headless in EditMode tests:
  - reachability of every spawn, key, objective and exit (path status complete or partial)
  - critical-path length and estimated travel time (path length ÷ locomotion speed)
  - dead-end count, from the triangulation as a graph
  - "orphan" interactables more than X m from the navmesh
- **Sightlines and stealth or combat feasibility.** Tremblay et al. (McGill) used RRT search through a time-extruded state space with occluded vision cones, implemented in Unity. They output success-path ratio (as a difficulty heuristic), completion time, kills, death states and heat maps. Example: 386 of 1,500 searches succeeded in a four-enemy level. (M) [S16] **[pre-2023, c.2014]**
- **Scale check.** Practitioner advice is to put a humanoid reference (a Unity capsule, 2 units tall and 1 wide) in every area, and to fly the viewport often to check sightlines. (T) [S17] **[pre-2023, 2017]**
  - (I) For VR, add comfort metrics: ceiling height, corridor width against the room-scale guardian, and drop heights.

### 1c. Gating art on blockout approval

- **Epic (UEFN docs).** Greybox first to catch scale and layout problems early. Iterate through playtests and add props and art "only after the level plays well." Check that vehicles fit, platforms are reachable and no area is boring. There is **no formal sign-off step**. (T) [S18]
- **Radiator blog.** Move to art once a "substantial" part of the level is blocked out and playtested. Don't export the greybox to a DCC tool (you lose in-engine editability). Document which dimensions are fixed for the art pass. (T) [S17] **[pre-2023]**
- (I) I found no published studio gate with numeric thresholds. The Forge gate has to be our own definition, for example: 100% of mission-graph nodes reachable, critical path within a set travel time, zero orphans, and bot coverage ≥ X%. Then only nodes that pass get a "mint art" ticket.

### 1d. Unity tooling status

- **ProBuilder** has a scripting API (`ShapeGenerator`, etc.), so an agent can create greybox meshes from code. [S19] (M, docs)
- **Unity AI (6.2)** replaced Muse. It has an Assistant (OpenAI GPT and Meta Llama models), Generators (sprites, textures, materials, animation, sound) and the Inference Engine (formerly Sentis). Actions use "Unity Points," which come with paid subscriptions or can be bought separately. (T) [S20] (I) It has no layout or greybox generator, and it costs money; not needed for this topic.
- **unity-mcp (CoplayDev).** MIT-licensed, about 50 tools (scenes, GameObjects, scripts, tests, profiling, builds), Unity 2021.3 to 6.x, clients include Claude Code and Gemini CLI. (T) [S21] (I) This is the bridge the PC Claude already uses, so greybox generation can be agent-driven today.

---

## 2. Automated playtesting bots

### 2a. Published results

- **EA SEED, curiosity-driven RL (2021).** 320 PPO agents with a count-based curiosity reward on position (a new state every 5 m) on a 500×500×50 m map. They reached 90% of about 25K reachable points in roughly 24 h, and found all planted bugs plus one real oversight. Outputs: visited-state maps, connectivity graphs, and "termination-state outlier" maps. (M) [S22] **[pre-2023]**
- **EA SEED, deep RL vs scripted navmesh agent (2021).** In this paper's sandbox, the RL agent found a missing-collider shortcut that the navmesh agent never found. Agents timed out in all five planted stuck areas. Training took 50M to 1B frames, at about 10K interactions per second on one GTX 1080 Ti server fed by four clients. Navmesh agents miss areas players rarely reach. (M) [S23] **[pre-2023]**
- **EA SEED, CCPT.** Curiosity plus imitation of expert trajectories. Reported to give higher coverage and bug discovery than baselines; the page gives no numbers. (T) [S24]
- **Ubisoft La Forge, deep-RL navigation (2020).** Soft Actor-Critic with LSTM. Success rates: 100% on a 100 m map, 93% on 300 m, and ≥90% on Hyper Scape maps up to 1 km. Motivation: navmesh links for double jumps and trampolines are laborious. (M) [S25] **[pre-2023]**
- **King, BAIT (talk published 2019).** A screenshot-driven bot: object detection clicks every element, screen similarity builds a state graph, and it runs localization (20+ languages) and render-defect checks. It traversed more than 4,500 Candy Crush levels. (T) [S26] **[pre-2023]**
- **TITAN, LLM test agent (Sept 2025).** GPT-4o with state abstraction, an action shortlist, reflection after 20 no-progress steps, and three oracles: crash, stuck-task and execution-time. On two commercial MMORPGs: 95% task completion, about 73% state coverage, and 82% of seeded bugs found, against about 45% for DRL and ReAct baselines. False-alarm rate about 30%. Reported deployed in eight QA pipelines. (M) [S27]
- **Riot, off-the-shelf agents (Nov 2026).** Hermes Agent or Codex CLI harnesses on a Godot RPG, using privileged game state rather than pixels. Best models found 31 of 48 planted bugs (64.6% recall). On the paper's game-solving benchmark, median cost per run was about $0.49 to $0.93 for most models, but its table lists one model (GPT-6 Astra) at about $13.60 per run (checked against the paper on 2026-12-29). A full-game trace was compiled into an HTN that replays in 7.6 min with **no model calls**. Combat was skipped, and many findings were recoverable navmesh issues. (M) [S28] (I) "Record an expensive LLM run once, then compile it into a cheap deterministic replay" is directly reusable.
- **Unity Automated QA "Game Crawler".** A random-action crawler with stuck detection and soak testing; runs from CI. The package is **preview (0.7.0-preview.2, docs Oct 2023)** and looks unmaintained. (T) [S29]
- **Exploratory-bot reporting pattern** (Game Developer blog, 2023): bots reset on falls or anomalies, share a coverage heat map, and report events, position, game state, video and perf graphs. No measured data. (T) [S30]

### 2b. Bots that drive a VR rig

- **Meta XR Operator** (experimental, Meta XR SDK v205). (T) [S1]
  - Requirements: Unity 6000.0.66f2+ and Meta XR Simulator, Windows recommended.
  - Stated limits: one aim-ray per hand (no finger data), no audio, screenshot-only (it cannot judge motion quality), too slow for real-time play, and use on a physical Quest needs extra setup.
  - (I) Good fit for the "does the scene load, can I grab the Arc Caster, does the HUD show" class of checks. Bad fit for "is combat fun."
- **Meta XR Simulator automation.** Three modes (T) [S31][S32]:
  - Zero-code record and replay with snapshot testing, recommended for CI smoke tests per PR or nightly, with no headset needed.
  - A programmatic mode: PlayMode NUnit tests launched via `Unity.exe -batchmode -runTests -testPlatform PlayMode -testResults`, with the synthetic-environment server started first. The documented example uses Unity 2022.3 and simulator v65, so it is old.
  - A hybrid of the two.
- **XRINTTEST (Univ. of Sheffield, 2025–26).** Parses a Unity XRI scene into an "Interaction Flow Graph," then greedily navigates and runs grab, trigger and socket sequences through the **XR Interaction Simulator**. It checks results with XRI event listeners, exceptions, and a "collider touches but never responds" oracle. Results: 93% interaction coverage against 8% for random input; it found two unresponsive interactables caused by `isTrigger` colliders, one of which manual testing had missed. (M) [S33]
  - The authors note the XR Interaction Simulator **cannot set controller positions directly**, so it is driven by generated key inputs. (T) [S33]
  - Limits: runtime-spawned interactables are not seen, and it does not check whether behaviour is semantically right.
  - (I) Ziptide is on XRI 3.2.1, so this approach maps almost one-to-one onto it.
- **Unity Input System record and replay.** `InputEventTrace` saves to file (`WriteTo`/`LoadFrom`) and replays with `PlayAllFramesOneByOne` (needs frame markers) or `PlayAllEventsAccordingToTimestamps`; device remapping is available for traces loaded from file. (M, docs) [S34]
  - (I) Record a human headset session once and replay it as a regression test. Expect pose drift wherever physics is not deterministic.
- **OpenXR Mock Runtime / Mock Environment** (Unity OpenXR plugin 1.17). Intended for native OpenXR extension tests. Unity says it "cannot be used as an interactive replacement for a physical XR device" and points to MockHMD, Meta XR Simulator or the Android XR Emulator instead. (T) [S35] (I) Not the right tool for gameplay bots.
- **VRScout (Univ. of Auckland, 2025).** Injects poses through a virtual OpenVR (SteamVR) driver and uses an imitation-learned Action Chunking Transformer trained on about 3.5 h of demonstrations per game. Runs at **35 Hz on an RTX 3060**, 60 Hz on a 4090. Beat Saber Expert at rank A. (M) [S36] (I) Proof that a 3060 can run a VR play policy. It is SteamVR-based and needs demonstrations, so it is a later-stage option.
- **ML-Agents.** Release 23 (Aug 2025), package 4.0.0, Apache-2.0, PyTorch; runs locally. (T) [S37] (I) Training on one 3060 is feasible for small sandboxes. SEED's coverage result used 320 agents for a day, so I would not plan on RL coverage at that scale.

### 2c. What telemetry digests teams emit (published examples)

- SEED: visited-state maps, exploration-boundary trajectories, connectivity graph, and termination-state outliers. [S22]
- TITAN: crash, stuck-task and execution-time anomaly reports, plus coverage memory of state-action pairs. [S27]
- Riot: a replayable trace converted to an HTN. [S28]
- Game Developer blog: event log, bot position and state, video, perf graph. [S30]
- (I) A proposed Ziptide digest (one JSON per run, small enough to paste into a model):
  - `build_sha`, `scene/route_card_id`, `bot_kind`, `duration_s`
  - `coverage_pct` (navmesh cells visited ÷ reachable)
  - `objectives` (each with `reached` and `t_s`)
  - `stuck[]` (position and seconds without progress over N m)
  - `falls_oob[]` (y below kill-plane, or off navmesh for more than T s)
  - `unresponsive_interactables[]` (the XRINTTEST oracle)
  - `exceptions[]` (deduplicated by stack-hash, with count)
  - `perf` (p50/p95/p99 frame ms, stale frames, CPU/GPU level from OVR Metrics, worst-5-s window)
  - `evidence_paths[]`, so a model only opens heavy artefacts when needed

---

## 3. Self-healing loops (test output fed back to an LLM)

- **SWE-agent (NeurIPS 2024).** A custom agent-computer interface (file editing, navigation, test execution) gave 12.5% pass@1 on SWE-bench and 87.7% on HumanEvalFix; the authors say interface design changes agent performance. (M) [S38] (I) The point is that the *tooling around the model* matters as much as the model, which supports investing in the digest format and the MCP tools.
- **Limits of self-repair (Olausson et al., ICLR 2024).** Once the cost of repair is counted, gains are "often modest, sometimes not present at all." The bottleneck is the model's ability to give feedback on its own code; a stronger feedback model helped substantially. (T, from abstract; numbers not read) [S39] (I) Have a *different* model (or a deterministic test) judge a fix than the one that wrote it. This is already the GPT/Claude cross-review pattern.
- **Play2Evolve (NUS Show Lab, 2026).** A builder agent, then playtest agents, then diagnosis (materials vs code), then candidate fixes kept only if verified without regressions, with an A/B judge against the incumbent, then "evolution" goals. GameCraft-Bench overall went 50.81 → 54.45 → 60.05; human-rated quality went 2.38 → 3.67. Coded playtest policies with "Behavior Skills" matched direct agent coverage at about 235K vs 1,002K tokens per game. (M) [S40] Limits: playtests miss later content, and evolution does not always improve things.
- **TITAN** feeds reflection into the next plan and logs structured reports for humans; about 30% false alarms. (M) [S27]
- **Meta XR Operator** describes an agent loop of writing code, building, launching, screenshotting and verifying, but publishes no success-rate data. (T) [S1]
- (I) Limits to design around:
  - false positives (about 30% in TITAN), so require a reproducing replay before any auto-fix
  - fixes that game the oracle (for example deleting the collider that keeps falling), so add regression gates and a diff-size cap
  - visual and feel issues that screenshot oracles cannot see (Meta's own limitation list)
  - nondeterministic physics in replays

---

## 4. Quest-specific automated performance capture

- **OVR Metrics Tool.** Fully scriptable over adb (M, docs) [S41]:
  - `adb shell am broadcast -n com.oculus.ovrmonitormetricsservice/.SettingsBroadcastReceiver -a com.oculus.ovrmonitormetricsservice.ENABLE_CSV` (and `DISABLE_CSV`)
  - `ENABLE_DROPPED_FRAME_SCREENSHOT --ei count N --ei time T`, which screenshots when stale frames stay ≥N for T s
  - `LOG_STATE`, which prints a JSON config to logcat
  - CSVs land in `/sdcard/Android/data/com.oculus.ovrmonitormetricsservice/files/CapturedMetrics/`
  - Basic preset: battery, CPU/GPU level, FPS, stale frames, utilization, app GPU time. Advanced adds foveation, eye-buffer size, timewarp GPU time, spacewarp FPS and max consecutive stale frames.
  - (I) This is the easiest on-device frame-time source for the digest: start CSV, run the bot route, stop, `adb pull`, compute percentiles in Python.
- **Perfetto.** Capture via MQDH. Add the bundle ID to "ATrace Apps" (needed for Unity detail) and use a **Development** build. Tracks include GPU metrics and render stages, CPU scheduling, XR runtime metrics and callstack sampling. (T) [S42] The guide gives **no command-line capture recipe**. Meta's CLI `perf` command captures and analyses Perfetto traces (their example is a 10 s trace with GPU data), and there is a Perfetto-analysis agent skill. (T) [S4][S3]
- **RenderDoc Meta Fork.** Tile-timeline render-stage traces, up to 48 GPU counters per draw call, and Vulkan shader stats. Needs Horizon OS v207+ and a development build. Quest 2/Pro/3/3S are supported. (T) [S43] Meta says an "AI-native RenderDoc" CLI and skill now exists. (T) [S4] I found no license terms.
- **Unity Profiler automation.** Player arguments: `-profiler-enable`, `-profiler-log-file x.raw`, `-profiler-capture-frame-count N`, `-profiler-maxusedmemory`. (M, docs) [S44] The docs don't confirm the Android syntax. (I) Pass them through adb's activity-start extras and test this before relying on it.
- **Unity Test Framework on device.** `-runTests -testPlatform Android -testResults results.xml`, with `-testCategory` and `-playerHeartbeatTimeout`; NUnit XML output. (M, docs) [S45]
- **Performance Testing package.** `Measure.Frames`, `Measure.ProfilerMarkers`, `Measure.Custom`, and the Benchmark Reporter for baseline-vs-result HTML. Example from the blog: 4× MSAA dropped FPS from ~55 to 32. (T) [S46] **[pre-2023 blog, 2018]**
- **logcat.** (I) Unity player logs go to logcat under the `Unity` tag, so `adb logcat -s Unity` filtered to `Exception|Error` and deduplicated by stack hash gives the exceptions block. This is unverified here; confirm on device.

---

## 5. What I would build first for Ziptide (all (I))

1. **Greybox gate in EditMode tests.** For each route card (W001/W002), check navmesh reachability, critical-path travel time, orphan objects and the VR comfort checks. This is cheap and deterministic, and it fits the existing `tools/game_forge_report.py` and route-card setup.
2. **XRI interaction sweep.** An XRINTTEST-style sweep: enumerate XRI interactables, drive them via the simulator, and flag non-responders.
3. **Recorded-route replay.** Record a human route once with `InputEventTrace`, replay it nightly in Meta XR Simulator, and diff against snapshots.
4. **On-device perf pass.** Install the APK via Meta VR CLI or adb, enable OVR Metrics CSV, replay the route, pull the CSV and Perfetto trace, then emit the digest.
5. **Exploratory sessions (optional).** Meta XR Operator for natural-language exploratory checks. **Blocker: Operator needs Meta XR SDK v205 and a Unity 6000.0.66f2+ editor. Meta's CLI blog also standardizes on Unity 6.3+ [S4], so it bears on the open Unity 6000.3 move decision.**
6. **Auto-fix rule.** Only auto-fix when a deterministic replay reproduces the issue. A second model reviews the diff, and no merges happen without Terry's review (existing rule).

## 6. Not found or unverified

- No published numeric studio "blockout approval" thresholds.
- No published success rates for Meta XR Operator fix loops.
- Licence terms for OVR Metrics Tool, RenderDoc Meta Fork and Meta XR Simulator are not stated on the pages read. Meta pages imply they are free downloads.
- Whether Meta XR Operator works with Unity 6000.2.9f1 plus XRI 3.2.1 (rather than OVR or Meta Interaction SDK) is not stated.
- No exact command-line Perfetto recipe for Quest in Meta's guide.
- Results numbers for the database-driven LLM level paper were not read (page truncated).

---

## Sources

- [S1] Meta XR Operator blog, 18 Aug 2026: https://developers.meta.com/horizon/blog/meta-xr-operator-close-the-build-test-verify-loop-for-vr/
- [S2] VR.org on hzdb and Quest Agentic Tools, 3 Jun 2026: https://vr.org/articles/meta-quest-agentic-tools-hzdb-native-vr-development
- [S3] Meta AI tooling overview (Unity): https://developers.meta.com/horizon/documentation/unity/ts-ai-tooling-overview/
- [S4] Meta, Accelerating your Unity VR workflow, 10 Jun 2026: https://developers.meta.com/horizon/blog/build-faster-and-earn-more-accelerate-unity-vr-workflow/
- [S5] Meta XR Simulator (Windows) 207.0 package page: https://developers.meta.com/vr/downloads/package/meta-xr-simulator-windows/207.0/?view=full_width
- [S6] Dormans 2011, Level Design as Model Transformation: https://www.pcgworkshop.com/archive/dormans2011design.pdf
- [S7] Boris the Brave, Lock and Key Dungeons (2021): https://www.boristhebrave.com/2021/02/27/lock-and-key-dungeons
- [S8] Boris the Brave, Dungeon Generation in Unexplored (2021): https://www.boristhebrave.com/2021/04/10/dungeon-generation-in-unexplored/
- [S9] Xu & Verbrugge, Constraint Is All You Need (FDG 2025): https://pcgworkshop.com/archive/xu2025constraint.pdf
- [S10] Xu & Verbrugge, Database-Driven 3D Level Generation with LLMs (2025): https://arxiv.org/html/2508.18533v1
- [S11] de Donato et al., FPS maps with MAP-Elites (2026): https://arxiv.org/pdf/2605.30570
- [S12] DeBroglie docs: https://docsearch.algolia.com/mcp/docs/repo/boristhebrave/debroglie
- [S13] unity-wave-function-collapse-3d: https://github.com/unitycoder/unity-wave-function-collapse-3d
- [S14] Unity 6 NavMesh API: https://docs.unity.com/en-us/engine/6000.0/script-reference/unityengine/ai/navmesh.md
- [S15] AI Navigation 2.0 changelog: https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/changelog/CHANGELOG.html
- [S16] Tremblay et al., Algorithmic Approach to Analyzing Combat and Stealth Games: https://www.cs.mcgill.ca/~jtremb59/Papers/CIG-2014-JTremblay.pdf
- [S17] Radiator blog, How to graybox (2017): https://www.blog.radiator.debacle.us/2017/09/how-to-graybox-blockout-3d-video-game.html
- [S18] Epic, Greyboxing in UEFN: https://dev.epicgames.com/documentation/en-us/uefn/greyboxing-in-unreal-editor-for-fortnite
- [S19] ProBuilder ShapeGenerator API: https://docs.unity3d.com/Packages/com.unity.probuilder@6.0/api/UnityEngine.ProBuilder.ShapeGenerator.html
- [S20] CG Channel on Unity AI in 6.2, 19 Aug 2025: https://www.cgchannel.com/?p=169508
- [S21] CoplayDev unity-mcp README: https://raw.githubusercontent.com/CoplayDev/unity-mcp/HEAD/README.md
- [S22] Gordillo et al., Curiosity-driven RL playtesting (2021): https://arxiv.org/pdf/2103.13798
- [S23] Bergdahl et al., Augmenting Automated Game Testing with Deep RL (2021): https://arxiv.org/pdf/2103.15819
- [S24] EA SEED, CCPT page: https://www.ea.com/seed/news/gameplay-testing-curiosity
- [S25] Ubisoft La Forge, Deep RL navigation (Dec 2020): https://www.ubisoft.com/fr-fr/studio/laforge/news/6bRtGllmfhuDqTHRS6KVLj/deep-reinforcement-learning-for-navigation-in-aaa-video-games
- [S26] InfoQ, Candy Crush QA AI saga (2019): https://www.infoq.com/articles/candy-crush-qa-ai-saga/
- [S27] TITAN, LLM agents for game testing (Sept 2025): https://arxiv.org/html/2509.22170v1
- [S28] Maniar & Banatt (Riot), Off-the-Shelf Autonomous Agents for Game Playtesting (Nov 2026): https://arxiv.org/pdf/2611.31570
- [S29] Unity Automated QA Game Crawler (preview): https://docs.unity3d.com/Packages/com.unity.automated-testing@0.7/manual/GameCrawler.html
- [S30] Game Developer, Testing Games with AI Bots (Oct 2023): https://www.gamedeveloper.com/programming/testing-games-with-ai-bots
- [S31] Meta XR Simulator automation testing (Unity): https://developers.meta.com/horizon/documentation/unity/xrsim-unity-automated-testing
- [S32] Meta XR Simulator programmatic tests (Unity): https://developers.meta.com/horizon/documentation/unity/xrsim-unity-automated-testing-programmatic
- [S33] Gu, Rojas & Shin, Automated Testing of Prevalent 3D User Interactions in VR: https://arxiv.org/pdf/2601.23139
- [S34] Unity Input System, record events: https://docs.unity.com/en-us/com.unity.inputsystem/7.1.0/manual/record-events
- [S35] Unity OpenXR Mock Environment: https://docs.unity3d.com/Packages/com.unity.xr.openxr@1.17/manual/mock-environment.html
- [S36] VRScout: https://arxiv.org/html/2511.00002v1
- [S37] ML-Agents README: https://raw.githubusercontent.com/Unity-Technologies/ml-agents/develop/Readme.md
- [S38] SWE-agent: https://arxiv.org/abs/2405.15793v3
- [S39] Olausson et al., Is Self-Repair a Silver Bullet?: https://arxiv.org/abs/2306.09896
- [S40] Play2Evolve, Playfulness as Feedback for Agentic Game Development: https://arxiv.org/pdf/2611.33457
- [S41] OVR Metrics Tool (Unity docs): https://developers.meta.com/horizon/documentation/unity/ts-ovrmetricstool/
- [S42] Meta Perfetto guide (Unity): https://developers.meta.com/horizon/documentation/unity/ts-perfettoguide/
- [S43] RenderDoc Meta Fork (Unity docs): https://developers.meta.com/horizon/documentation/unity/ts-renderdoc-for-oculus/
- [S44] Unity Profiler command-line arguments: https://docs.unity.com/en-us/engine/6000.7/manual/analysis/profiler/command-line-arguments
- [S45] Unity Test Framework command line: https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/test-framework-introduction/reference-command-line
- [S46] Unity blog, Performance benchmarking (2018): https://unity.com/blog/engine-platform/performance-benchmarking-in-unity-how-to-get-started
