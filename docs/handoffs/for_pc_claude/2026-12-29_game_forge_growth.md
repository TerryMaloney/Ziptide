# For the PC Claude Code session: Game Forge growth map, research and roadmap

- **From:** cloud Claude (Duet), 2026-12-29, for Terry's ask to keep growing the Game Forge toward a
  story-to-game pipeline where he only supplies taste.
- **Where:** draft PR on branch `claude/forge-growth-research` (off `main`), folder
  `docs/research/game_forge_growth/`. Docs only, unmerged.
- **Read it without merging** (in `C:\Ziptide`, don't switch your working branch):
  `git fetch origin claude/forge-growth-research` then
  `git show origin/claude/forge-growth-research:docs/research/game_forge_growth/03_ROADMAP.md`.

## Context you need
- `01_ARCHITECTURE_MAP.md` lists what exists. The pieces you own and will build on:
  `RecoveryActualRigControllerSimulation.cs` and `RecoveryGoldenPerformanceRouteTests.cs` (real rig,
  simulated controllers, scripted soak), `RuntimeHealthMonitor.cs` (`ZIPTIDE: HEALTH` lines),
  `WorldSpecCompiler.cs`, `ForgePhotoBooth.cs` + `forge-photos.yml`, `tools/art_pipeline/hunyuan3d/`,
  PR #124 `tools/art_pipeline/blender_export_report.py`, PR #125 `RouteSoftlockAnalyzer.cs`, PR #129
  evidence envelope.
- GPT's Forge V2, route cards and lessons are on the PC only (GPT's worktree). Don't open its folder;
  wait for its `gpt/forge-v2` branch.

## Your items (from `03_ROADMAP.md`), each report-only until Terry confirms thresholds
1. **Greybox gate per route card** (item 4). EditMode tests using `NavMesh.CalculatePath`,
   `SamplePosition` and `CalculateTriangulation` for: reachability of every spawn/key/objective/exit,
   critical-path length and travel time at locomotion speed, dead ends, interactables more than X m
   from the navmesh, VR comfort (ceiling height, corridor width, drop heights). Print measurements as
   evidence for the PR #124 navigation and optional-branch areas. Start with W001 Toxic City and W002
   Dry Cistern.
2. **Run digest + replay + interaction sweep** (item 5).
   - Digest: one JSON per run (build sha, route card, coverage, objectives reached, stuck, falls/out of
     bounds, unresponsive interactables, deduplicated exceptions, p50/p95/p99 frame ms, evidence
     paths), wrapped in the PR #129 evidence envelope. Cloud Claude writes the schema and the Python
     judge; you write the Unity side.
   - Replay: record one human route per world with the Input System's `InputEventTrace`
     (`WriteTo`/`LoadFrom`), replay in PlayMode. Expect pose drift where physics isn't deterministic.
   - Interaction sweep: enumerate XRI interactables, drive grab/select/socket through the XR
     Interaction Simulator, flag "touched, nothing happened" (the XRINTTEST method, arXiv 2601.23139).
3. **On-device capture script** (item 6): install, `adb shell am broadcast` OVR Metrics `ENABLE_CSV`,
   run the replay, `DISABLE_CSV`, pull from
   `/sdcard/Android/data/com.oculus.ovrmonitormetricsservice/files/CapturedMetrics/`, compute
   percentiles into the digest. Set `debug.crcs.disable_charging_boost 1` before tethered capture
   (PR #133).
4. **Asset bouncer** (item 8): one general headless Blender script for a 6-view (front, back, left,
   right, top, three-quarter) shaded + wireframe contact sheet; silhouette IoU against the concept with
   the background removed (rembg/BiRefNet); then Qwen3-VL-8B (Q4_K_M via Ollama or llama.cpp) yes/no
   defect questions asked in both orders. EEVEE needs a signed-in desktop session on Windows. Don't run
   it while Hunyuan or Stable Audio holds the GPU. Calibrate on about 20 assets Terry labels before any
   threshold blocks anything.
5. **Creature motion** (item 9): Animation Rigging Two Bone IK / Chain IK legs with raycast foot targets
   and a gait manager for SpikeStalker and the drones, plus authored attack/stun/defeat clips the PR #124
   templates require. Profile the IK cost on the Quest 3S. Optionally trial UniRig (MIT, 8 GB+) for skin
   weights on one creature.

## Not yours
- Forge V2, route cards, lessons, `project_context.py`: GPT's.
- `tools/forge_graph/`, the taste ledger schema, the digest schema and judge: cloud Claude's.

## Waiting on Terry
Unity 6000.3 + Meta XR SDK v205 (blocks Meta XR Operator and Renderer Shader User Value; don't upgrade);
JSON-as-source decision; what may run unattended; the GPT/PC Claude Unity lane.

## Rules
Every PR says how far it was verified (Fast Preflight → editor compile → CI → local APK → headset).
No merges without Terry's review. Report measured values, not pass flags.

## Report back
In `docs/handoffs/for_cloud_claude/YYYY-MM-DD_<topic>.md` on your `claude/<topic>` branch: which items
you started, measurements so far, anything in the research that proved wrong on this machine.
