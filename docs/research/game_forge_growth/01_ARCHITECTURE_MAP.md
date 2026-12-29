# 01 · What the Forge already has, against the "AI-Orchestrated Game Forge" architecture

Date: 2026-12-29. Source of the architecture: a Google search result Terry pasted into the Ziptide
channel the same day (sections 1 to 4 below follow its headings). It is treated as a list of ideas,
not as ground truth.

**How this was checked:** `main` at `cceb567`, plus the open draft PRs #122 to #133, read on GitHub.
GPT's local Game Forge V2 (its categories, `W001.json`/`W002.json` route cards, `lessons.json`,
`tools/game_forge_report.py`, `tools/project_context.py`, Story Bible v2 working copy, Experience
Direction Bible) is **not on GitHub** (newest `gpt/` branches are from Dec 12 and hold other work).
Rows that depend on it say **PC, not verified**: they come from what Terry relayed, not from files.

**Status words**

| Word | Meaning |
|---|---|
| **HAVE** | Exists on `main` and is used. |
| **HAVE (PR)** | Exists in an open draft PR, unmerged. |
| **PARTIAL** | Some of the idea exists; the row says what is missing. |
| **MISSING** | Nothing found in the repo or the PRs. |
| **PC** | Terry reported it exists in GPT's local folder; not visible here. |

**Headline:** Ziptide's Forge already has the hard parts most "AI game pipeline" write-ups skip:
validated data, a ratchet that turns every bug into a gate, determinism and lock hashes, evidence
tiers that refuse unmeasured claims, and a dependency/staleness auditor. What it lacks is the
**connective tissue** the pasted architecture describes: one traceability chain from story bible to
prefab that spans the *external* tools (Nano Banana, Tripo, Hunyuan, Blender), a greybox gate that
blocks art, an automated player and run digest, an automatic visual bouncer, a local model layer, and
a record of Terry's taste. The biggest single gap is not technical: half of the Forge lives only on
the PC, so no agent but GPT can see or check it.

---

## 1. Core stack and responsibilities

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Google Antigravity + desktop Unity orchestrate and run live tests | Desktop Unity is driven by the **PC Claude Code session** through `unity-mcp`. Gemini/Antigravity is a **review lane** that never opens Unity. GPT works in its own worktree and opens Unity only if Terry hands it over. No single orchestrator exists; Terry routes work by hand. | PARTIAL | `CLAUDE.md` "Agents, folders and branches"; `GEMINI.md` |
| GPT and Claude for architecture, C#, debugging, narrative-to-system | Both are in daily use with lanes (`gpt/<topic>`, `claude/<topic>`). Lane conflict open: GPT's briefs say GPT owns Unity integration, `CLAUDE.md` says PC Claude owns the editor. | HAVE (conflict open) | `CLAUDE.md`; `docs/OPERATOR_START_HERE.md`; PR #133 README §6 D10 |
| Nano Banana silhouette-first concept prompt packs | Prompt playbook with silhouette rules, concept intake manifest gated in CI, provenance manifest, prompt tests 02 to 09 with keeper verdicts. | HAVE | `docs/project_art_plan/CONCEPT_ART_PROMPT_PLAYBOOK.md`, `concept_intake_manifest.json` + `tools/concept_intake_gate.py`, `CONCEPT_ART_SOURCE_PROVENANCE_MANIFEST.md`, `PROMPT_TEST_*` |
| Tripo + local Blender on the GPU: decimation, UV/normal repair, socket empties | **Local Hunyuan3D-2 + Blender** route proven on the Scrapper hull (shape gen, cleanup, decimate, xatlas unwrap, Cycles bake) with scripts. Tripo intake plan exists. Blender **export report** measures tris, bones, sockets, clips, ground penetration, hashes. Cleanup scripts are per-asset, not one general headless recipe; sockets are checked, not placed. | PARTIAL | `tools/art_pipeline/hunyuan3d/` (README + 6 scripts); `docs/production/TRIPO_INTAKE_EXECUTION_PACKET.md`; PR #124 `tools/art_pipeline/blender_export_report.py`; PR #122 handoff |
| Local LLM + VLM utility layer (schema formatting, prompt expansion, zero-token visual QA) | None in the repo. Terry's PC already runs **Ollama** for other projects (the Hunyuan script waits for it to free VRAM), and local **Stable Audio** runs on the 3060 (PR #130). So the hardware path is proven; the Forge just doesn't use a local text or vision model. | MISSING | `tools/art_pipeline/hunyuan3d/README.md` step 2; PR #130 `tools/audio_gen/` |

## 2. End-to-end pipeline flow

### 2.1 Story bible ingestion (single source of truth)

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Hybrid: strict JSON/YAML for engine numbers + prose for tone | Canon is prose (`STORY_BIBLE.md`, `STORY_BIBLE_V2.md`, chapters, `WORLD_DATA.md`). Story v2's peoples, systems and 69-world catalog are generated as JSON from one Python source, including `forgeBiome` fields shaped for GPT's World Forge. World layouts are JSON specs compiled into Unity assets ("the spec is truth"). Engine numbers (palettes, budgets, recipes) live in C# ScriptableObjects and `Validate()` rules, not in the bible. | PARTIAL | `docs/storyboard/`; `tools/story/story_v2_catalog.py` → `docs/storyboard/v2/story_world_catalog_v2.json`; `docs/worldspecs/ToxicCity.spec.json` + `Editor/Spec/WorldSpecCompiler.cs`; `ForgePalettes`, `ForgeStyle` |
| Unique traceability ID on every entity, flowing to prefab, FBX, C# ScriptableObject | Stable IDs exist and are law in several places: world ids W000 to W068, item ids resolved by factory, `forgeRecipeId`, Art Registry ids, hero asset ids in `*.hero.json`, concept ids in the intake manifest. **No single chain** joins them: a concept image, its Tripo/Hunyuan output, the Blender export, the prefab and the SO are not linked by one id with hashes at each step. | PARTIAL | `docs/design/ART_REGISTRY.md`; `ArtModuleRegistry`; PR #123/#124 `hero_assets/*.hero.json` (source hashes); `concept_intake_manifest.json` |
| Story Bible v2 / Experience Direction Bible as working docs | v2 on `main`. GPT's later edits and the Experience Direction Bible are on the PC. | PARTIAL / PC | `docs/storyboard/STORY_BIBLE_V2.md`; PR #133 README "Not found on GitHub" |

### 2.2 Greybox-first simulation gate

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Instantiate primitives with collision, spawns and quest triggers before any art | Worlds are built from data by deterministic builders (WorldStub → CityBuilder → POI/dressing), with primitive proxies under a "fallback is sacred" law. So a greybox exists for every world by construction. | HAVE | `WorldSpecCompiler.cs` summary; `docs/project_art_plan/PROXY_CONTRACTS.md`; `ASSET_FORGE_MAP.md` |
| Automated traversal and pacing checks (travel time, sightlines, combat flow) | Data-only invariants (zones vs buildings, spawn marker, flags, exits) run in CI in about a second. Spec-vs-job contract gate. Softlock analyzer over route graphs (position + keys + pickups). Level evidence areas include navigation and encounter variety. Human-scale fit checks for 8 body profiles. **No navmesh travel-time or sightline metrics** computed from built scenes yet; most scene-level scenarios report INCOMPLETE. | PARTIAL | `tools/level_invariants_gate.py`; `tools/worldspec_contract_gate.py`; PR #125 `RouteSoftlockAnalyzer.cs`; PR #124 `forge_level_evidence.json`; PR #129 `tools/forge_quality/humanscale.py` |
| 3D art only after the greybox passes | No gate ties art minting to greybox status. Asset order is decided by plan docs and Terry. | MISSING | `docs/production/POST_HEADSET_WORLD_FACTORY_ORDER.md` (order by plan, not by gate) |
| Route cards per world | W001 Toxic City and W002 Dry Cistern route cards. | PC, not verified | memory of Terry's Dec 17 relay; PR #126 fixed the path to `docs/production/game_forge/W001.json` / `W002.json`, files absent |

### 2.3 Asset minting and the local "asset bouncer"

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Hero assets: Nano Banana → Tripo → headless Blender cleanup | Concept → measured visual spec → recipe plan → build + booth loop is the documented route; local Hunyuan path proven once (Scrapper). Creatures have no rig or animation intake; enemies slide by position (PR #122 finding). Creature/companion templates require clips, LODs, sockets and reject SpikeStalker v03 today. | PARTIAL | `CONCEPT_TO_BUILT_PIPELINE.md`; PR #122 `CREATURE_PIPELINE_HANDOFF.md`; PR #124 creature/companion templates, `hero_morphology.json`, `HERO_SEMANTIC_ROLES.md` |
| Blender renders a 4-angle wireframe + shaded contact sheet | For **procedural Forge recipes**, CI renders 7-angle turnarounds on every Forge push and an agent looks at them. A concept-vs-render comparison plate tool exists. For **external meshes**, a 4-view Blender preview script exists for Hunyuan output; no wireframe pass, no standard sheet. | PARTIAL | `.github/workflows/forge-photos.yml`; `Editor/Patching/ForgePhotoBooth.cs`; `tools/reference_plate.py`; `tools/art_pipeline/hunyuan3d/blender_preview.py` |
| Local VLM checks the sheet against the silhouette prompt and auto-retries | No VLM, no silhouette comparison, no auto-retry. Judgement is an agent looking at PNGs, then Terry. Hero evidence checker enforces engineering numbers (tris, bones, clips, LODs) deterministically. | MISSING (deterministic half HAVE (PR)) | PR #123/#124 `tools/hero_evidence_gate.py` |
| Background props from a local library of socket-tagged kitbash parts, styled by bible-driven shader params | The Forge builds props, buildings and creature bodies from **C# part libraries** with palette families, surface families and sockets, all deterministic and tested. That is kitbash, in code instead of Blender. Styling by palette family law, not by per-renderer shader values. | HAVE (styling PARTIAL) | `Editor/Patching/ForgeRecipeLibrary.cs`, `ForgeBodyLibrary.cs`, `Editor/Art/ForgeBuildingKit.cs`; `ART_DIRECTION_MASTER_PLAN.md` |

### 2.4 World assembly and the live "chaos bot"

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Forge compiles planets, biomes, NPCs and quests into scenes | WorldSpec compiler fans JSON specs into layout + world pack assets; builders make geometry. The full World Compiler (recipe → identity-bearing world in one session) is a plan. | PARTIAL | `WorldSpecCompiler.cs`; `docs/project_art_plan/FORGE_VI_WORLD_COMPILER.md` (planned) |
| A bot spawns into builds, traverses, tests abilities | PlayMode tests boot the **real rig** with a simulated controller pair and run a fixed New Game → W000 → Toxic City → W000 soak with frame sampling. That is a scripted route, not an exploring bot; no ability or interactable sweep. | PARTIAL | `Tests/PlayMode/RecoveryActualRigControllerSimulation.cs`, `RecoveryGoldenPerformanceRouteTests.cs` |
| Compact JSON telemetry digest (frame spikes, falls, missing colliders, console errors) | Runtime vitals print `ZIPTIDE: HEALTH fps= low1= dropped= …` to logcat; gameplay evidence records are one JSON line per scenario; provenance envelopes and fingerprints tie results to source + APK hash. No single per-run digest; device capture is by PowerShell scripts and hand. | PARTIAL | `Core/Runtime/RuntimeHealthMonitor.cs`; PR #125 `ZIPTIDE_GV` records; PR #128 `tools/forge_provenance/`; `tools/quest_capture.ps1`, `quest_smoke.ps1` |
| Immediate self-healing | No automatic fix loop. Fixes go through an agent session and PR. The circuit breaker (3 CI reds → stop) and "no merges without Terry's review" stand. | MISSING (by design so far) | `docs/OPERATOR_START_HERE.md` laws |

## 3. Bidirectional self-healing and feedback loops

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Dependency graph: Lore/Rule → Prompt Pack → Mesh → Prefab → C# config | For Forge recipes: every recipe carries story, world-rule and token refs; a pure, tested function answers "this ref changed, which assets are affected" and a report lists them. Does not cover concept images, prompt packs, Tripo/Hunyuan meshes or Blender exports. | PARTIAL | `Visuals/Runtime/Forge/ForgeStaleness.cs`; `Editor/Patching/ForgeDependencyAuditor.cs` → `Builds/Reports/FORGE_DEPENDENCY_REPORT.md` |
| Dirty-flagging, impact diff, protect manual edits | Impact buckets SafeAuto / Review / Breaking / Deprecated; `lockedContentHash` marks human-baked baselines that are never overwritten; create-only authoring; determinism required. **No hashing of upstream bible nodes**, so "dirty" is triggered by naming a changed ref, not detected. No proposed patches. | PARTIAL | `ForgeStaleness.cs`; `ForgeRecipeDefinition.cs`; `FORGE_VI_WORLD_COMPILER.md` §0 rail 3 |
| Reverse-engineer the canonical story bible schema from finished Forge work | Done once as method: the Slipway extracts a game-agnostic story method and bible template from Ziptide. Not a schema. | PARTIAL | `docs/slipway/STORY_GENESIS.md`, `STORY_BIBLE_TEMPLATE.md`; `docs/design/ONE_SHOT_FRAMEWORK.md` |
| Fine-tune a small local model on decomposed games/films as bible generator and critic | Nothing. | MISSING | |
| Log human overrides + playtest telemetry as preference pairs | Lessons (1 to 5 per attempt, evidence, confidence) are GPT's local store; the lesson gate validates them and promotes recurring defects into checks. Miss ledger and ratchet record failures. **Terry's taste calls** (keeper verdicts, rejections, headset verdicts) are scattered in docs, not captured as data. Kid playtest protocol is paper. | PARTIAL / PC | PR #127 `tools/forge_lessons_gate.py`; `lessons.json` (PC); `docs/MISS_LEDGER.md`; `docs/THE_RATCHET.md`; `PROMPT_TEST_*_VERDICT.md`; `docs/design/PLAYTEST_AND_TELEMETRY.md` |

## 4. Token and speed rules

| Brief says | Ziptide today | Status | Evidence |
|---|---|---|---|
| Diff-only edits from frontier models | Claude Code and GPT's Desktop Commander already edit by search/replace; no written rule or size cap. | PARTIAL | agent tooling |
| Strip logs to the stack trace before calling cloud models | `ZIPTIDE:` log tag contract keeps device logs greppable; CI verdict summarises runs into one page. No template-mining or dedup step. | PARTIAL | `CLAUDE.md` naming; `tools/ci_verdict.py`, `docs/CI_VERDICT.md` |
| Tiered routing: local GPU for JSON, boilerplate, first image QA | No routing; every step uses a frontier model or Terry. | MISSING | |

## 5. Where Ziptide is already past the pasted architecture

The brief has no equivalent for these, and they are the reason "things are actually starting to come
out good":

- **Evidence tiers that refuse unearned claims.** Design intent and static analysis can never pass a
  check; measured records must sit inside a passed test case; headset evidence is its own tier
  (PR #125 contract, PR #128 provenance, PR #129 evidence envelope).
- **The ratchet.** Every observed failure class becomes a permanent check (`THE_RATCHET.md`,
  `ONE_SHOT_FRAMEWORK.md` T1, PR #127 `promote`).
- **Determinism as a gate** and lock hashes, so regeneration is safe (`FORGE_VI_WORLD_COMPILER.md` §0).
- **Human-scale checks** for eight player profiles (PR #129).
- **"A model verdict can fail a world; only a headset verdict can promote one."** The brief's
  self-healing loop has no such brake; this one should stay.

## 6. A conflict to settle before building more

`docs/project_art_plan/ASSET_FORGE_MAP.md` ("Rejected", item 1, approved July 4) rejects a
Python/JSON-schema toolchain beside Unity, because a second source of truth "the gates can't see"
caused drift. Since then the project has grown exactly that layer: WorldSpec JSON on `main`, and
Python gates over JSON contracts in PRs #123 to #129 and GPT's Forge V2. The pasted architecture
assumes JSON/YAML is the source of truth. This needs Terry's call (see `README.md`, decision 1).
