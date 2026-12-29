> Research note for `docs/research/game_forge_growth/` (2026-12-29). Written by a cloud Claude research pass; read `../02_RESEARCH_REPORT.md` first. Tags: (M) measured or published, (T) testimony, (I) inference. Nothing here is measured on Ziptide.

# Research C: Dependency graph, story bible schema, taste learning, model routing, multi-agent coordination

Prepared 2026-12-29 for the Ziptide Game Forge. Labels: **(M)** measured or published data, **(T)** developer or vendor testimony, **(I)** my own inference. Every (M) and (T) item has a source number pointing to the list at the end. Items published before 2023 are marked **[pre-2023]**.

---

## 1. Dependency graph (DAG) and dirty-flag propagation

### What established systems do
- **Bazel** keys every build action by a SHA-256 hash of its declared inputs, command line and declared environment. Outputs go in a content-addressable store, also keyed by hash. Bazel only reuses a result when that hash matches. Bazel's own docs give a known hole: tools outside the workspace, such as a different compiler in `/usr/bin`, are not hashed, so they can produce wrong cache hits. (T) [1]
- **Salsa**, the engine behind rust-analyzer, splits values into *inputs*, which you set, and *derived queries*, which are pure functions of other values. It records which inputs each query read. When an input changes it rechecks downstream queries, and it uses **early cutoff**: if a recomputed value equals the old one, nothing further downstream is recomputed. (T, from the official rustc dev guide) [2]
- **"Build systems à la carte"** (Mokhov, Mitchell, Peyton Jones, ICFP 2018) **[pre-2023]** is a formal framework that places make, Shake, Bazel and others in one design space and recombines their parts. (M, peer-reviewed) [3] It is the best single reference for choosing between "verifying traces" (rebuild if an input hash changed) and "constructive traces" (fetch the output by hash).
- **DVC** skips a stage in `dvc.yaml` when its command, dependencies and parameters are unchanged. A "run cache" can restore outputs from an earlier identical run without recomputing. `always_changed: true` forces a stage to rerun. (T) [4]
- **Houdini PDG/TOPs** dirties work items starting at the whole graph, a single node or a single work item. That gives three granularities of invalidation. (T) [5]
- **Unity AssetDatabase:** a `ScriptedImporter` can call `ctx.DependsOnArtifact(guid)`, and Unity then reimports the dependent asset whenever the dependency's import result changes. Unity recommends GUIDs over paths because GUIDs survive moves and renames. (T, Unity 6.6 docs) [6] `AssetDatabase.GetAssetDependencyHash` exposes the hash Unity uses for this. (T) [7]
- **OpenUSD layering (LIVRPS/LIVERPS)** ranks opinions by strength: local, inherits, variants, (relocates), references, payloads, specializes. A stronger layer overrides a weaker one "without having to modify the original data". (T, NVIDIA Learn OpenUSD) [8]

### How to keep manual edits (I, built from the sources above)
1. **Override layers instead of in-place edits.** This is the USD idea [8] applied to JSON. Keep `generated/<id>.json` (machine-owned, always regenerable) and `overrides/<id>.json` (human-owned, never written by agents). The effective value is a deep merge with the override winning. Regenerating can never destroy taste decisions because they live in a separate file.
2. **Locked fields.** Inside the override file, a key such as `"_locked": ["palette.primary", "gravity"]` means the generator may *propose* a value for that field but must not apply it. A Python gate fails CI if a generated diff touches a locked path.
3. **Three-way merge for text artifacts such as C# or prose.** Store the last generated version as the *base*. When the generator runs again, merge `base → human-edited` with `base → new-generated`. `git merge-file` does exactly this and writes conflict markers on overlap [9]. Conflicts become a human-review item and are never resolved silently.
4. **Early cutoff saves the most money.** Hash the *normalised output* of each node, not only its inputs. If a story-bible prose edit leaves the extracted engine parameters byte-identical, the mesh, prefab and test nodes downstream stay clean [2]. That is how a typo fix avoids re-running Tripo or Blender.

### Small Python recipe (I; about 150 lines in practice, no new dependency)
- `forge_graph.json`: nodes `{id, kind, inputs:[ids], producer:"tools/x.py", out_paths, out_hash, in_hash}`. IDs are the traceability IDs (`hero_ship_01`, `W002.route.card`).
- `in_hash = sha256(sorted input out_hash values + producer file hash + params)`. This is the Bazel action-key idea [1].
- `forge status` walks the graph in topological order, recomputes `in_hash` and marks a node **stale** where it differs from the stored value. It prints an impact list: "editing `story/factions.yaml#faction_a` dirties 3 prompt packs, 2 meshes, 1 ScriptableObject, 4 tests."
- `forge rebuild --only stale` runs producers. After each one, if the new `out_hash` equals the old, it stops propagating (early cutoff).
- On the Unity side, a small `ScriptedImporter` for `.forge.json` files that calls `DependsOnArtifact` [6] makes Unity reimport ScriptableObjects when their source JSON changes. Unity becomes the last DAG hop with no extra code in the editor loop.
- **Tool choice (I):** DVC is free (Apache-2.0), Python, and already does stage hashing, so it is worth a trial if Terry wants an off-the-shelf tool. Bazel and Buck2 are overkill for one developer on Windows. Houdini is commercial. A hand-rolled graph over the existing JSON contracts fits the current Forge best.

---

## 2. Story bible and machine-readable design schemas

### Formats that already exist
- **articy:draft** exports all project objects as XML (with an XSD schema) or JSON, filterable by template. A paid Unity importer exists. (T) [10] Cost: commercial licence. (I) Strong for writers, but it adds a second source of truth next to the repo.
- **Ink** (inkle) compiles to JSON and has an official Unity integration. (T) [11] Licence is MIT according to inkle's GitHub (T) [11].
- **Yarn Spinner** is open source on GitHub and free to install from source. The team asks commercial users to buy it on itch.io or the Unity Asset Store. Its line IDs (`line:xxxx`) give stable keys for localisation. (T) [12]
- (I) For Ziptide, keep **YAML/JSON plus JSON Schema** as the canonical bible, with dialogue in Ink or Yarn files referenced by ID. Ink or Yarn line IDs plug straight into the traceability ID chain. articy is only worth it if a human writer joins.

### Published results on LLMs turning design documents into games
- **Single-pass LLM → Unity scene scripts (2026):** 10,400 generations across 5 model/mode pairs (7B–30B local models), 26 goal patterns and 4 schema-strictness levels. **Zero** scripts compiled into a runnable scene. 90,673 compiler errors were recorded. Stricter schemas changed the *type* of error (the share of "grounding" errors, meaning invented Unity types or APIs, rose from 0.44 to 0.80) but not the outcome. (M) [13] (I) Lesson: a schema alone does not make local models write working Unity code. The compile-and-test repair loop and engine grounding (real API docs, existing project code) are what matter. This supports keeping C# with frontier models and local models on JSON.
- **GDD → Unity templates with a LoRA-tuned Llama-3-8B (2025):** human 0–5 ratings, with the fine-tuned model at 4.8 average versus Llama 4 Maverick at 4.7. Only three evaluators, no runtime testing, and synthetic training pairs. Reported failure modes: redundant code and hallucinated systems. (M, weak study) [14]
- **LLMs reading story structure:** on movie-synopsis trope detection, GPT-4 with chain-of-thought scored 15.33 F1 against a human 64.87. Asking about one trope per query raised GPT-4 to 27.1. Injected keyword sentences fooled GPT-4 63–80% of the time. In 43% of correct answers the reasoning was unsound. (M) [15] (I) A story critic should ask narrow, single-question checks ("Does beat 3 pay off the setup in beat 1? Quote both."), not "rate this story".
- **Emotional arcs:** 1,327 Project Gutenberg stories cluster into six basic arc shapes. (M) [16] **[pre-2023, 2016]**. (I) Cheap to use as a pacing descriptor field in the bible (`arc_shape: "man_in_hole"`).

### Schema practices (I)
- Every entity gets `id` (snake_case, immutable), `schema_version`, `source` (`terry` | `agent:<name>`, matching his music-labelling rule) and `status` (`draft` | `approved` | `locked`).
- Validate with JSON Schema in CI (the Python `jsonschema` package, MIT). Generate C# ScriptableObject classes from the schema so the IDs cannot drift.
- Keep prose blocks next to the numbers but never parse numbers out of prose. Prose is input to prompt packs only.

---

## 3. Learning one person's taste

### Methods and what the data says
- **Bradley-Terry reward model vs off-the-shelf judges on creative writing (LitBench, 2025):** 43,827 training pairs. Best off-the-shelf judge (Claude 3.7 Sonnet) reached 73.1% agreement with human preference. Gemma-3-12B reached 65.7% and Llama-3.1-8B 58.1%. A trained Bradley-Terry Llama-8B reward model reached 78%. In a human study, people picked the RM-preferred story 57% vs 41%. (M) [17] (I) Even with about 44k pairs the ceiling is around 78%. One person will produce hundreds of pairs, not tens of thousands, so a personal reward model will be noisy.
- **KTO** needs only a binary desirable/undesirable label rather than pairs. It matches or exceeds DPO from 1B to 30B parameters, and copes with up to 90% fewer desirable examples. (M) [18] (I) This fits Terry's real signal, which is accept/reject at headset tests, better than DPO's pairs.
- **Inference-time personalisation without training (USERALIGN, 2025):** selects among candidate outputs with about 19–49 pairwise questions per decision in simulation (94–100% win rate), and 82–90% in a human study. (M) [19] (I) Useful pattern: show two candidates, record the choice, and narrow quickly. Do not train anything.
- **Retrieval of a user's own history (LaMP, 2023):** adding retrieved profile items improved every task for fine-tuned models (23.5% average relative gain) and for zero-shot LLMs (12.2%), except one task. *Which* items are retrieved matters more than how many. (M) [20]
- **Reward hacking:** policy quality against a proxy reward model first rises, then falls as optimisation pressure grows, with predictable scaling. (M) [21] **[pre-2023 arXiv Oct 2022; ICML 2023]**.

### 12 GB feasibility
- Unsloth's own table: QLoRA 4-bit needs about 6 GB for 8B and 8.5 GB for 14B. 16-bit LoRA for 8B needs about 22 GB (out of reach). (T, vendor estimate, longer contexts need more) [22] Unsloth is free and open source (I: check the repo licence before use). Its requirements page does not list DPO/KTO support, so confirm that before planning on it (not verified here).

### Recommendation (I)
1. **Now (free, no training):** a "taste ledger", `docs/production/game_forge/taste.jsonl`. Each record has `{id, artifact, options, chosen, reason (Terry's words), date, tags}`. Before generating, retrieve the 5–10 most similar past decisions (BM25 or a small embedding model) as few-shot examples, following LaMP [20]. Lessons.json already does half of this.
2. **Pairwise picks:** use a simple Elo or Bradley-Terry fit (a few lines with `choix`, or hand-written) to rank *style variants*, such as palettes or weapon silhouettes. Keep it as data, not a model.
3. **Train only after about 300+ labelled accept/reject items** (I: a guess, no source gives a single-user minimum). Then try a KTO LoRA on a 7–8B model through Unsloth or TRL. Score it against held-out decisions and keep it only if it beats retrieval few-shot.
4. **Guard against Goodhart [21]:** never let a generator optimise against the taste model in a loop without a human sample. Every N automated approvals, show Terry a random one.

---

## 4. Model routing and token economy

- **RouteLLM (LMSYS, 2024):** routers trained on Chatbot Arena preference data cut cost by over 85% on MT-Bench, 45% on MMLU and 35% on GSM8K while keeping 95% of GPT-4's quality. The pair tested was GPT-4 (strong) and Mixtral 8x7B (weak). Code is open source. (M) [23]
- **FrugalGPT cascades (2023):** try cheap models first and escalate on low confidence. Reported to match GPT-4 with up to 98% cost reduction (best case). (M) [24]
- (I) For one developer, a *rule-based* router is enough and easier to trust than a learned one. Rules: JSON formatting, schema repair, log triage and lesson tagging go to the local model; C#, architecture and failing-test diagnosis go to frontier models. Escalate when the local output fails schema validation twice.

### Local models that fit 12 GB
- **Qwen3 8B Q4_K on an RTX 3060 12 GB:** 55.2 tok/s at 4K context, 31.9 at 32K. **Qwen3 14B Q4_K:** 31.2 tok/s at 4K, 22.7 at 16K. (T, the review site gives thin methodology) [25]
- **gpt-oss-20b:** Apache-2.0, 21B total and 3.6B active parameters, "runs within 16 GB of memory", similar to o3-mini on OpenAI's benchmarks. (T, vendor) [26] (I) On 12 GB it needs partial CPU offload, so expect much slower speeds. I found no measured 3060 figure.
- Gemma 3 12B appears in LitBench as a 65.7% story judge (M) [17]. I found no RTX 3060 speed figure from a source I trust.

### Structured output
- **JSONSchemaBench (2025):** constrained decoding *improved* task accuracy versus unconstrained output for every framework tested (GSM8K: 80.1% unconstrained vs 82.4–83.8% constrained, Llama-3.1-8B). Guidance had the widest JSON Schema coverage. Outlines had the highest compile overhead (3.5–8.1 s). llama.cpp grammars cover less of JSON Schema. XGrammar had the most under-constrained failures. (M) [27]
- (I) Run llama.cpp server with `--json-schema` (or a GBNF grammar) on the Forge schemas, and keep schemas simple (no deep `oneOf`/`$ref` chains) so every engine can enforce them.

### Diff-based edits
- Aider: switching GPT-4 Turbo from search/replace to unified diffs raised its "laziness" benchmark from 20% to 61%. Turning off Aider's tolerant patch application caused 9× more edit errors. (M, Aider's own benchmark) [28] Aider now picks the edit format per model and offers an "architect/editor" split: one model plans and a second model only writes edits. (T) [29]
- (I) For Unity C#: require search/replace blocks or unified diffs from frontier models, apply them with a tolerant applier (Aider's lesson), and reject any edit that rewrites more than X% of a file unless asked.

### Prompt caching and log preprocessing
- Anthropic prompt caching: cache writes cost 1.25× base input price (5-minute TTL) or 2× (1-hour). Reads cost 0.05× to 0.1× of the base input price, depending on the model. Minimum cacheable prompt is 512 tokens on current models. (T, vendor docs) [30] (I) Put the stable prefix first (CLAUDE.md, schema, Forge contract) and the volatile task last.
- **Drain3** (Python) mines templates from streaming logs, masks variables with regex and persists its state. (T) [31] (I) Run Unity's Editor.log and test XML through Drain3, then send only *new* templates plus the first stack trace to a cloud model. The paste then holds one example per error template instead of thousands of repeated lines.

---

## 5. Multi-agent coordination

- **MAST (NeurIPS 2025):** 1,642 traces from 7 open-source multi-agent frameworks, with failure rates of 41%–86.7%. Failures split into system design (~44%), inter-agent misalignment (~32%) and task verification (~24%). Human agreement κ = 0.88. Clarifying roles added 9.4% success to ChatDev, and adding a final objective-verification step added 15.6%. MetaGPT had 60–68% fewer design and misalignment failures than ChatDev but 1.56× more verification failures. (M) [32]
- **AGENTS.md / CLAUDE.md context files (2026):** LLM-*generated* context files did not improve agent success (−0.5% to −2%, not significant) and raised cost by about 20%. Developer-written files gave +2.4% (not significant) and beat generated ones by about 7%. Repository overviews did not help agents find files. Specific conventions did get followed. (M) [33] (I) Keep CLAUDE.md, GEMINI.md and the handoff files short and human-approved, holding only rules and conventions, not architecture essays.
- **MCP for Unity (CoplayDev/unity-mcp):** MIT licence, Unity 2021.3–6.x, about 50 tools including `manage_scene`, `manage_gameobject`, `read_console` and `run_tests`. Not affiliated with Unity. (T) [34]
- **Blender MCP (ahujasid):** GPL-3.0 from v2.4.0 (MIT up to v2.3.4). It offers multi-angle, wireframe and X-ray views so the AI can check its own work, plus Tripo, Rodin and Hunyuan3D generation. `execute_blender_code` runs arbitrary Python, and the socket has **no authentication**, so keep it on localhost. (T) [35] (I) The licence change matters only if the add-on is redistributed. The multi-angle render tool is a ready-made input for the VLM "asset bouncer".
- (I) Patterns that match the MAST findings and the current Ziptide setup:
  1. **One owner per lane** (already in CLAUDE.md). MAST's biggest bucket is design and role confusion, and the current GPT-vs-PC-Claude Unity lane conflict is exactly that.
  2. **A verifier that is not the author.** MAST's largest single intervention gain was an objective-verification step [32]. The Python gates in CI already play this role. Extend them so every agent claim ("tests pass", "imported v03") must cite a run ID and artifact hash.
  3. **Handoffs as typed files, not chat:** `handoff/<task_id>.json` with `{owner, inputs (ids+hashes), done_when, evidence_required}`, checked by the same gates.
  4. **Termination rules:** step repetition and not knowing when to stop are the top MAST modes [32]. Give each autonomous loop a hard budget (attempts, tokens, minutes) and a "stuck → escalate to Terry" path.

---

## Gaps and cautions (I)
- I found no published single-user minimum for taste fine-tuning. The 300-item threshold above is a guess.
- I found no trustworthy RTX 3060 speed figures for gpt-oss-20b or Gemma 3 12B.
- The Unity scene-generation study [13] tested only local models up to 30B. Frontier models with a compile-repair loop were not measured there.
- RouteLLM and FrugalGPT figures are best-case benchmark numbers on chat and QA tasks, not on game-development work.

## Sources
1. Bazel remote caching docs — https://bazel.build/remote/caching
2. rustc dev guide, "How Salsa works" — https://rustc-dev-guide.rust-lang.org/salsa.html
3. Mokhov, Mitchell, Peyton Jones, "Build systems à la carte", ICFP 2018 [pre-2023] — https://www.microsoft.com/en-us/research/publication/build-systems-la-carte
4. DVC, Running pipelines — https://doc.dvc.org/user-guide/pipelines/running-pipelines
5. Houdini PDG workItemDirtyType — https://www.sidefx.com/docs/houdini/tops/pdg/workItemDirtyType.html
6. Unity 6.6 AssetImportContext.DependsOnArtifact — https://docs.unity.com/en-us/engine/6000.6/script-reference/unityeditor/assetimporters/assetimportcontext/dependsonartifact
7. Unity AssetDatabase.GetAssetDependencyHash — https://docs.unity3d.com/ScriptReference/AssetDatabase.GetAssetDependencyHash.html
8. NVIDIA Learn OpenUSD, strength ordering — https://docs.nvidia.com/learn-openusd/latest/composition-basics/strength-ordering.html
9. git-merge-file manual — https://man.archlinux.org/man/git-merge-file.1.en
10. articy:draft technical exports — https://www.articy.com/en/articydraft/integration/techexports/
11. inkle ink / ink-unity-integration — https://github.com/inkle/ink and https://www.github.com/inkle/ink-unity-integration
12. Yarn Spinner FAQ — https://docs.yarnspinner.dev/faq
13. "Knowledge-Conditioned, Single-Pass LLM Synthesis of Executable Unity Game Scenes" (2026) — https://arxiv.org/pdf/2607.10187
14. "Automated Unity Game Template Generation from GDDs via NLP and Multi-Modal LLMs" (2025) — https://arxiv.org/html/2509.08847v1
15. "Unveiling Narrative Reasoning Limits of LLMs with Trope in Movie Synopses" (2024) — https://arxiv.org/html/2409.14324v1
16. Reagan et al., "The emotional arcs of stories are dominated by six basic shapes", EPJ Data Science 2016 [pre-2023] — https://arxiv.org/abs/1606.07772v3
17. LitBench (2025) — https://arxiv.org/pdf/2507.00769
18. KTO, Ethayarajh et al. (ICML 2024) — https://arxiv.org/html/2402.01306v4
19. Inference-Time Personalized Alignment / USERALIGN (2025) — https://arxiv.org/html/2511.02966v1
20. LaMP: When LLMs Meet Personalization (2023) — https://arxiv.org/html/2304.11406v4
21. Gao, Schulman, Hilton, "Scaling Laws for Reward Model Overoptimization" [pre-2023 arXiv; ICML 2023] — https://arxiv.org/abs/2210.10760
22. Unsloth requirements — https://www.unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements
23. RouteLLM blog (LMSYS, 2024) — https://lmsys.org/blog/2024-07-01-routellm/ ; paper https://arxiv.org/abs/2406.18665
24. FrugalGPT (2023) — https://arxiv.org/abs/2305.05176
25. Hardware Corner RTX 3060 12 GB LLM benchmarks — https://www.hardware-corner.net/gpu-llm-benchmarks/rtx-3060-12gb/
26. OpenAI, Introducing gpt-oss — https://openai.com/index/introducing-gpt-oss/
27. JSONSchemaBench (2025) — https://arxiv.org/html/2501.10868v3
28. Aider, "Unified diffs make GPT-4 Turbo 3X less lazy" — https://aider.chat/docs/unified-diffs.html
29. Aider edit formats — https://aider.chat/docs/more/edit-formats.html
30. Anthropic prompt caching docs — https://platform.claude.com/docs/build-with-claude/prompt-caching
31. Drain3 — https://github.com/logpai/Drain3
32. "Why Do Multi-Agent LLM Systems Fail?" (MAST, 2025) — https://arxiv.org/html/2503.13657v3
33. "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?" (2026) — https://arxiv.org/html/2602.11988
34. CoplayDev unity-mcp README — https://github.com/CoplayDev/unity-mcp
35. ahujasid blender-mcp README — https://github.com/ahujasid/blender-mcp
