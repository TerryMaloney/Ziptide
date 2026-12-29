# 02 · Research: what could take the Forge to "story in, game out, Terry supplies taste"

Date: 2026-12-29. Three research passes (about 120 sources) sit in `research_notes/` with full
citations; this page is the synthesis. Every claim carries a tag:

- **(M)** measured or published data, with a source
- **(T)** developer or vendor testimony, with a source
- **(I)** inference by the author of this page; treat as a proposal

Nothing in this page was measured on Ziptide or on a Quest 3S. No benchmark here is invented; where a
number could not be found, the page says so. Source keys like `[A-S28]` point to `research_notes/A_*`
source S28, `[B-34]` to note B source 34, `[C-13]` to note C source 13.

---

## 0. The short version

1. **Make the language model translate, and let solvers and checks own the result.** The strongest
   published level-generation result has an LLM turn a brief into a constraint spec and a solver lay
   it out: 88.22% of 10,000 levels valid, while the LLM itself parsed relationship constraints right
   only 25.38% of the time (M) [A-S9]. A 2026 study of 10,400 single-pass LLM-written Unity scenes from
   local 7B to 30B models found **none** compiled into a runnable scene, and stricter schemas only
   changed the kind of error (M) [C-13]. (I) The Forge's existing shape (data → deterministic builders
   → gates) is the right one; extend it, don't replace it with free generation.
2. **Meta now ships much of the "chaos bot" layer for free, aimed at Claude Code, Codex and Gemini
   CLI**: Meta XR Operator (an MCP server that screenshots, presses buttons, sets head pose and reads
   the Unity hierarchy in Meta XR Simulator) and the Meta VR CLI (40+ MCP tools: install, logs,
   Perfetto traces) (T) [A-S1][A-S2][A-S4]. Operator needs Meta XR SDK v205 and Unity 6000.0.66f2+
   (T, checked on Meta's blog 2026-12-29) [A-S1], and Meta's CLI material standardises on Unity 6.3+
   (T) [A-S4]. (I) That makes the open Unity 6000.3 decision part of the Forge roadmap.
3. **Record expensive runs once, replay them forever.** Riot compiled one successful agent playthrough
   into a task network that replays the game in 7.6 minutes with no model calls (M) [A-S28].
4. **The cheapest automatic visual check is not "ask a model if it looks good".** Plain CLIP
   similarity scored near chance against human picks for image-to-3D (0.531) (M) [B-33] and at chance
   in a 2026 judge study (M) [B-35]. Binary defect questions to a VLM over six views catch most severe
   defects but still trail trained humans (M) [B-34]. Order-swapped questions are needed for stable
   verdicts (M) [B-35].
5. **Taste is data before it is a model.** Even with about 44,000 preference pairs, a trained creative
   writing reward model reached 78% agreement with people (M) [C-17]. Retrieving a person's own past
   decisions as examples improved zero-shot outputs by 12.2% on average in LaMP (M) [C-20]. (I) Start
   a taste ledger now; train nothing until there are hundreds of labelled calls.
6. **Self-repair helps less than it looks.** Gains are "often modest" once cost is counted, and the
   bottleneck is the model judging its own code (T, abstract) [A-S39]. Play2Evolve keeps only fixes
   verified without regressions against the current version (M) [A-S40]. (I) Auto-fix only after a
   deterministic replay reproduces the bug, and have a different model or a test judge the fix.

---

## 1. Story bible as the single source of truth

**What others do**
- Narrative tools export structured data: articy:draft to XML/JSON with schema (T, commercial)
  [C-10]; Ink compiles to JSON with an official Unity integration, MIT (T) [C-11]; Yarn Spinner line
  ids give stable keys for every line (T) [C-12].
- LLM story critique is weak on open questions: GPT-4 scored 15.33 F1 on trope detection against
  64.87 for humans; asking one trope per query raised it to 27.1 (M) [C-15].
- Six basic emotional-arc shapes cover 1,327 Gutenberg stories (M, 2016) [C-16].

**For Ziptide (I)**
- Keep prose canon where it is (`docs/storyboard/`). Add a **machine layer** in the
  `story_world_catalog_v2.json` pattern: every entity has `id` (immutable), `schema_version`,
  `source` (`terry` or `agent:<name>`, same rule as music labelling), `status`
  (`draft`/`approved`/`locked`). Validate with JSON Schema in CI (stdlib-only checks fit the
  existing gates).
- Never parse numbers out of prose. Numbers live in fields; prose only feeds prompt packs.
- Build the critic from **narrow, quotable questions** ("Does beat 3 pay off the setup in beat 1?
  Quote both.") rather than "rate this chapter". These can run on a local model.
- A pacing field per world (`arc_shape`) is cheap and lets the first-hour gate reason about valleys.

## 2. Traceability and the dependency graph (DAG)

**What others do**
- Bazel keys every action by a hash of its inputs, command and environment (T) [C-1]. Salsa recomputes
  only what read a changed input, and stops when a recomputed value is unchanged ("early cutoff")
  (T) [C-2]. "Build systems à la carte" (ICFP 2018) maps the design space (M) [C-3].
- DVC skips pipeline stages whose command, inputs and parameters are unchanged; free (T) [C-4].
- OpenUSD ranks layers by strength so a stronger layer overrides without editing the original
  (T) [C-8]. Unity's `ScriptedImporter` can declare `DependsOnArtifact`, so Unity reimports an asset
  when its source changes (T) [C-6].

**For Ziptide (I)**
- Extend the idea that already works (`ForgeStaleness`: "this ref changed, what is affected") from
  Forge recipes to the **whole chain**: bible entity → concept id → prompt pack → Tripo/Hunyuan output
  → Blender export report → prefab/SO → tests. Most links already carry ids and some carry hashes
  (hero manifests and the Blender export report hash their source files; concept intake has ids).
- A small Python `forge_graph` (report-only at first): nodes with `in_hash` (hash of input output-hashes
  + producer script hash + params) and `out_hash`; `status` lists stale nodes and the impact;
  `rebuild --only stale` stops propagating when an output hash is unchanged. A typo fix in the bible
  then never re-runs Tripo or Blender.
- **Protect Terry's edits with override layers, not hope**: machine-owned `generated/<id>.json`,
  human-owned `overrides/<id>.json` that always wins, `_locked` fields a gate defends, and
  `git merge-file` three-way merges for text, with conflicts sent to Terry. This is the existing
  `lockedContentHash` law applied outside Unity.

## 3. Greybox-first generation and the gate that blocks art

**What others do**
- Mission graph first, then space: lock-and-key rewrite rules keep levels solvable by construction
  (M, 2011) [A-S6]; cyclic generation in *Unexplored* builds levels from loops (M, 2021) [A-S8].
- LLM → constraint language → solver → bot playtest: 88.22% valid levels; LLM parsing of relationship
  constraints 25.38% (M) [A-S9].
- Quality-diversity search (MAP-Elites) over 46 geometry features and 23 bot-measured features to get
  varied FPS maps (M) [A-S11].
- Studios greybox first and add art "only after the level plays well", but publish no numeric sign-off
  (T) [A-S18][A-S17]. No numeric industry threshold was found.

**For Ziptide (I)**
- The Forge already builds every world from data with primitive proxies, so a greybox always exists.
  What is missing is the **gate**: per route card, compute in EditMode with Unity NavMesh queries
  (`CalculatePath`, `SamplePosition`, `CalculateTriangulation`) (M, docs) [A-S14]: reachability of
  every spawn/key/objective/exit, critical-path length and travel time, dead ends, orphan
  interactables, and VR comfort (ceiling height, corridor width, drop heights). Feed results into the
  existing navigation and optional-branch evidence areas (PR #124) and the softlock analyzer (PR #125).
- Only route-card nodes that pass get a "mint art" ticket. Thresholds are Ziptide's own and start
  provisional, like the rest of `forge_level_evidence.json`.
- Use an LLM only to turn Terry's or the bible's words into a mission graph/route card; let the
  builders and checks own geometry.

## 4. Asset minting, rigging and the visual bouncer

**Generators (as of Dec 2026)**
- Tripo P2.0 gives quads up to 25k faces; auto-rig covers several body types, but non-bipeds get only
  a "walk" preset, and free-plan outputs are not licensed for commercial use (T) [B-1][B-3].
- Meshy's creature "Smart Rig" cannot use its animation library (T) [B-6]. Rodin Gen-2 has 8k/18k quad
  presets at $0.40 per generation (T) [B-7].
- Local on 12 GB: Hunyuan3D 2.0 shape about 6 GB (T) [B-8], 2.1 shape about 10 GB but texture about
  21 GB (T) [B-10]; Stable Fast 3D about 7 GB (T) [B-15]. TRELLIS.2 officially needs 24 GB (M) [B-13].
  Hunyuan's licence excludes the EU, UK and South Korea (M, licence text) [B-9]; the repo's own
  Hunyuan README already flags this.

**Rigging and motion**
- Mixamo and AccuRIG are humanoid-only (M/T) [B-16][B-17]. UniRig (MIT, 8 GB+) predicts skeleton and
  skin weights, but its full paper checkpoints are not released (M, README) [B-21]. Text-to-motion
  models found are human-skeleton only (T) [B-23].
- Unity's Animation Rigging package has Two Bone IK, Chain IK and other constraints (M, docs) [B-25].
  (I) For SpikeStalker and drones, raycast-planted IK legs with a gait manager plus a few authored
  attack/stun/defeat clips fix "sliding" more cheaply than any AI animation service. The Quest cost
  is unmeasured.

**Blender cleanup recipe (I, built on Blender API docs [B-27])**: apply transforms and set origin at the
feet → merge by distance, delete loose, fill holes, recalc normals → remesh (QRemeshify or voxel +
decimate) → unwrap (xatlas already beat Blender smart-unwrap on the Scrapper, per the repo's own
README) → bake → `_LOD0/1/2` (Unity's automatic Mesh LOD does not reduce skinning cost, so creatures
need Blender LODs (M, docs) [B-30]) → `SOCKET_` and `COL_` empties → export → export report (PR #124).

**The bouncer: what judging methods are worth**
- GPT-4V pairwise multi-view judging reached Kendall τ 0.71 with humans against CLIP's 0.57 (M) [B-32].
- 3DGen-Bench (68k human votes): plain CLIP similarity 0.531 agreement, near chance (M) [B-33].
- 3D-DefectBench (2026): six RGB views are enough; model choice matters most; best VLM still trails
  humans; texture defects hardest (M) [B-34].
- A 2026 study needed both-order judging to get two VLM families to agree at κ 0.66 (M) [B-35].
- Qwen3-VL-8B at Q4_K_M is a 5.03 GB file plus a 0.75 to 1.16 GB vision projector (M, file sizes)
  [B-37], so it fits on the 3060, but not at the same time as a Hunyuan job.

**Proposed bouncer, cheapest first (I)**
1. Deterministic checks (already PR #123/#124): tris, bones, clips, LODs, sockets, bounds.
2. Silhouette IoU: background-removed concept mask (BiRefNet scored IoU 0.87 in Cloudflare's test
   (M) [B-39]) against a flat-black Blender front render. Calibrate the threshold on about 20 assets
   Terry labels; no published threshold exists.
3. Six-view shaded + wireframe contact sheet, then yes/no defect questions to a local VLM, asked in
   both orders. Retry generation on severe flags.
4. Never use CLIP similarity as pass/fail. Log every Terry override to recalibrate.

**Background props**: the C# part libraries already do kitbash. For bible-driven per-object tint and
weathering, Unity 6.3's Renderer Shader User Value keeps SRP Batcher batching where a
MaterialPropertyBlock breaks it (M, manual) [B-41]; Unity staff report about 5× faster than separate
materials (T) [B-42]. Needs the 6000.3 move.

## 5. The automated player and the run digest

**What others do**
- Curiosity RL (EA SEED) reached 90% coverage of a large map with 320 agents in about 24 h (M, 2021)
  [A-S22]. (I) Not a solo-developer tool.
- TITAN (LLM test agent) found 82% of seeded bugs with about 30% false alarms (M) [A-S27].
- Riot: off-the-shelf agents found 31 of 48 planted bugs; a winning trace compiled into a replay with
  no model calls (M) [A-S28].
- XRINTTEST parses an XRI scene into an interaction graph and drives the XR Interaction Simulator:
  93% interaction coverage against 8% for random input; it found unresponsive `isTrigger`
  interactables that manual testing missed (M) [A-S33]. Ziptide is on XRI 3.2.1.
- Unity Input System can record and replay input event traces (M, docs) [A-S34].
- VRScout ran a learned VR play policy at 35 Hz on an RTX 3060 (M) [A-S36].
- On Quest, OVR Metrics Tool CSV capture is scriptable over adb broadcasts (M, docs) [A-S41]; Perfetto
  capture is documented through MQDH or Meta's CLI (T) [A-S42][A-S4].

**For Ziptide (I)**, in order: (1) greybox gate (section 3); (2) XRI interaction sweep with the
"touched but nothing happened" oracle, which PR #133 also asks for; (3) record one human route per
world with `InputEventTrace`, replay it nightly; (4) on-device pass: install, OVR Metrics CSV, replay,
pull CSV and Perfetto; (5) **one JSON digest per run**: build sha, route card, coverage, objectives
reached, stuck, falls/out of bounds, unresponsive interactables, deduplicated exceptions, p50/p95/p99
frame time, evidence paths. Wrap it in the PR #129 evidence envelope so it is tied to the exact build.
(6) Meta XR Operator exploratory checks after the SDK/Unity decision.

## 6. Self-healing, carefully

- Interface design around a model changes results as much as the model (M) [A-S38].
- Self-repair gains are modest unless a stronger or separate model gives feedback (T) [A-S39].
- Play2Evolve: playtest → diagnose → candidate fixes kept only if verified with no regressions →
  A/B against the incumbent; human-rated quality rose from 2.38 to 3.67 on its benchmark (M) [A-S40].
- Multi-agent systems fail 41% to 87% of the time across seven frameworks; the biggest single gain
  came from adding a final step that checks the result against the goal (+15.6%) (M) [C-32].

**Rules for Ziptide (I)**: auto-fix only when a deterministic replay reproduces the issue; a different
model or a test judges the fix; cap diff size; hard budgets on attempts, tokens and minutes with a
"stuck → ask Terry" exit; keep "a model verdict can fail, only a headset verdict can promote".

## 7. Learning Terry's taste

- LitBench: best off-the-shelf judge 73.1% agreement on creative writing; a Bradley-Terry reward
  model trained on about 44k pairs, 78% (M) [C-17].
- KTO trains on yes/no labels instead of pairs and matches DPO from 1B to 30B (M) [C-18]. (I) That
  fits Terry's real signal: keep or reject.
- Inference-time selection with about 19 to 49 pairwise questions reached 82% to 90% in a human study
  (M) [C-19]. Retrieval of past choices helps (M) [C-20]. Optimising hard against a learned reward
  eventually makes results worse (M) [C-21].
- Unsloth reports QLoRA at about 6 GB for 8B and 8.5 GB for 14B models (T) [C-22].

**For Ziptide (I)**: (1) now: `taste.jsonl` with each call Terry makes (options, chosen, his words,
date, tags), retrieved as examples before any generation; (2) Elo or Bradley-Terry ranking for style
variants, kept as data; (3) consider a KTO LoRA only after a few hundred labelled calls (no published
single-user minimum exists; "about 300" is a guess) and only if it beats retrieval on held-out calls;
(4) every N automatic approvals, Terry sees one at random.

## 8. Model routing and token economy

- Learned routers cut cost 35% to 85% on chat benchmarks at 95% of GPT-4 quality (M) [C-23];
  cascades up to 98% best case (M) [C-24]. (I) Best cases on chat tasks, not game work; a rule-based
  router is easier to trust here.
- On an RTX 3060 12 GB, a review site reports Qwen3 8B at about 55 tok/s and 14B at about 31 tok/s at
  4K context (T, thin method) [C-25].
- Grammar-constrained JSON improved accuracy in JSONSchemaBench rather than hurting it (M) [C-27].
- Aider: unified diffs raised GPT-4 Turbo's laziness score from 20% to 61%; a strict patch applier
  caused 9× more edit errors than a tolerant one (M, Aider's benchmark) [C-28].
- Drain3 mines log templates so only new error types reach a cloud model (T) [C-31].
- Short, human-written context files beat generated ones; generated ones cost about 20% more without
  helping (M) [C-33].

**Rules for Ziptide (I)**: local model (Ollama, already installed on the PC) for JSON formatting,
schema repair, prompt expansion, log triage and lesson tagging, with grammar-constrained output;
frontier models for C#, architecture and failing-test diagnosis; escalate after two schema failures.
GPU jobs run one at a time (Hunyuan, Stable Audio, VLM, LLM), using the free-VRAM guard pattern already
in `tools/art_pipeline/hunyuan3d/run_scrapper_trials.ps1` and PR #130.

## 9. Levels above the pasted architecture

The pasted architecture stops at "self-healing". These go further, and each has evidence behind it:

1. **Mission graph as the spine of every world** (Dormans, Unexplored, FDG 2025): solvable by
   construction, varied by rewrite rules, checkable before a single mesh exists.
2. **Quality-diversity instead of single best**: generate many greyboxes and keep a spread across
   feature axes (pace, verticality, loopiness) so 80 worlds don't converge on one shape [A-S11].
3. **Replay compilation**: every expensive agent or human run becomes a free regression test [A-S28].
4. **An interaction oracle for VR** that finds dead grabs and sockets automatically [A-S33].
5. **Evidence-first everything**: Ziptide's tiers, provenance stamps and lesson promotion (PRs
   #125, #127, #128, #129) are already stronger than anything in the brief. Keep the rule that the
   Forge reports measured values, not "pass" flags.
6. **Taste as retrieval**: the Forge asks "what did Terry choose last time something like this came
   up?" before it generates, so his taste compounds without training a model.

## 10. Not verified, and why it matters

- Whether Meta XR Operator works with Unity 6000.2.9f1 and XRI 3.2.1 (rather than Meta's own
  interaction SDK). This decides whether the 6000.3 move is required for the bot layer.
- No independent measurement of Tripo or Meshy topology or rig success.
- Quest cost of procedural IK per creature.
- 12 GB claims for the TRELLIS.2 community fork and Hunyuan's low-VRAM texture mode.
- Licence terms for OVR Metrics Tool, RenderDoc Meta Fork and Meta XR Simulator (pages imply free).
- Anything in GPT's local Forge V2: categories, route cards, lessons, report tool.
