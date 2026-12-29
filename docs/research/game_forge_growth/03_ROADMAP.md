# 03 · Ranked roadmap: what to build next for the Forge

Date: 2026-12-29. Ranked by what unblocks the most later work for the least effort, on one PC with an
RTX 3060 12 GB and a tight budget. Effort: **S** one session, **M** two to four sessions, **L** a week
or more of sessions. "Who" follows the lanes in `CLAUDE.md`: **GPT** (its worktree, Forge V2 owner),
**PC Claude** (owns the Unity editor and Blender on the PC), **Cloud Claude** (GitHub branches only,
Python and docs, cannot run Unity), **Terry** (decisions, labels, headset verdicts).

Everything here is report-only first: a new check prints measurements, and becomes blocking only after
Terry confirms its thresholds. No step merges without Terry's review.

| # | What | Why it ranks here | Effort | Who | Depends on |
|---|---|---|---|---|---|
| 1 | **Put GPT's local Forge on GitHub**: Forge V2 category list, `W001.json`/`W002.json` route cards, `lessons.json`, `tools/game_forge_report.py`, `tools/project_context.py`, working Story Bible / Experience Direction Bible, on a `gpt/forge-v2` branch as a draft PR. | Half the Forge is invisible to every agent but GPT. PRs #124 to #127 were written against guessed field names. Nothing below can be wired properly until this is visible. | S | GPT (Terry OKs the push) | — |
| 2 | **Shared handoff folder** (`docs/handoffs/`, this PR) and the standing rule: every handoff for GPT or PC Claude is a file there. | Terry's ask: no more copy and paste. | S | Cloud Claude (done here), all agents follow | Terry merges it so it reaches `main` |
| 3 | **Forge graph, report-only**: `tools/forge_graph/` builds one traceability chain from bible entity → concept id → prompt pack → generated mesh → Blender export report → prefab/SO → tests, with `in_hash`/`out_hash` per node, stale list and impact report, early cutoff. Reads existing manifests (concept intake, hero manifests, story catalog, worldspecs, export reports); writes nothing they own. | Turns "the story changed, what breaks?" from a Forge-recipe-only answer into a whole-pipeline answer, and is the base for safe regeneration. Extends `ForgeStaleness`, doesn't replace it. | M | Cloud Claude builds; GPT confirms ids in its files | 1 |
| 4 | **Greybox gate per route card**: EditMode tests compute navmesh reachability, critical-path travel time, dead ends, orphan interactables and VR comfort numbers, emitted as evidence for the navigation and optional-branch areas. A "mint art" list only includes nodes that pass. | The pasted architecture's best idea, and cheap: the worlds already build from data with proxies. | M | PC Claude (Unity tests); Cloud Claude (Python judge + schema) | 1 for route cards |
| 5 | **Run digest + replay**: one JSON per run (coverage, objectives, stuck, falls, unresponsive interactables, deduped exceptions, p50/p95/p99 frame ms, evidence paths) inside the PR #129 evidence envelope; `InputEventTrace` recording of one human route per world replayed nightly; XRI interaction sweep with the "touched, nothing happened" oracle. | Gives the Forge eyes on the built game without Terry in the headset for every check, and is what any self-healing loop would read. | M–L | PC Claude; Cloud Claude writes the digest schema and judge | 4 helps |
| 6 | **On-device capture script**: install APK, OVR Metrics CSV on, run replay, pull CSV (and Perfetto where Meta's CLI allows), write into the digest. | Device numbers are the only ones that count for the 72/90 Hz rule. | S–M | PC Claude; Terry plugs in the headset | 5 |
| 7 | **Taste ledger**: `docs/production/game_forge/taste.jsonl` schema + gate; every keep/reject/override Terry makes (concept keepers, asset verdicts, headset verdicts) becomes a record; `project_context.py` retrieves similar past calls before generation. | Starts compounding Terry's taste today with no training and no cost. Backfill from the `PROMPT_TEST_*_VERDICT.md` keeper docs. | S | Cloud Claude (schema, gate, backfill); GPT (retrieval in `project_context.py`) | 1 |
| 8 | **Asset bouncer, report-only**: standard headless Blender contact sheet (6 views, shaded + wireframe), silhouette IoU against the background-removed concept, then a local Qwen3-VL-8B yes/no defect checklist asked in both orders; severe flags trigger a regenerate. | Catches obvious failures before Terry or a cloud model looks. Must be calibrated on about 20 assets Terry labels first. | M | PC Claude (Blender + GPU); Terry labels 20 assets | 7 for labels |
| 9 | **Creature motion fix**: procedural IK legs (Animation Rigging) + gait manager for SpikeStalker and drones, plus authored attack/stun/defeat clips; trial UniRig for skin weights on one creature. | The visible "Roblox-like sliding" problem; the creature templates (PR #124) will keep rejecting until clips exist. | M–L | PC Claude; Terry headset verdict | PR #122/#124 review |
| 10 | **Local utility model + rule router**: Ollama with Qwen3 8B or 14B, grammar-constrained JSON for schema repair, prompt expansion, lesson tagging; Drain3 log templating before anything goes to a cloud model; GPU jobs queued one at a time. | Saves tokens and keeps mechanical work off frontier models. | S–M | GPT or PC Claude | — |
| 11 | **Story bible machine layer**: JSON Schema for the story catalog with `id`, `schema_version`, `source`, `status`; narrow single-question story critic checks (local model). | Makes the bible a real top node of the graph (item 3). | S–M | Cloud Claude; GPT adopts in its Story Bible work | decision 1 |
| 12 | **Self-healing rules**: auto-fix only after a deterministic replay reproduces it; separate judge; diff cap; attempt/token/minute budgets; "stuck → ask Terry". Written into `OPERATOR_START_HERE.md` laws via the PIPELINE amendment log. | Lets loops run unattended without gaming the checks. | S | Cloud Claude drafts; Terry approves | 5 |
| 13 | **Meta XR Operator / VR CLI exploratory checks** | Free natural-language checks in the simulator ("can I grab the Arc Caster?"). Needs Meta XR SDK v205 and probably Unity 6.3. | L | PC Claude | decision 3 |
| 14 | **Bible-driven per-object styling** via Renderer Shader User Value | Bible palettes and weathering reach every prop without breaking batching. Needs 6000.3. | M | PC Claude | decision 3 |
| 15 | **Mission-graph world generator** (lock-and-key rewrite rules → route card → builders), with quality-diversity selection | The "levels above" step: many solvable, varied greyboxes per chapter. Build only after 3 to 5 work. | L | Cloud Claude (graph + solver in Python); PC Claude (builder side) | 3, 4, 5 |
| 16 | **Trained taste model** (KTO LoRA on 7–8B) | Only after a few hundred labelled calls, and only if it beats retrieval on held-out calls. | M | PC Claude or GPT | 7 plus months of labels |

## What to build first

Items 1, 2 and 7 this week (all S), then 3 and 4 in parallel (cloud Claude and PC Claude touch
different files). Items 5 and 6 next. Items 8 and 9 can start in parallel on the PC once the
contact-sheet script exists, because they share it.

## What not to build (yet)

- Free LLM generation of Unity scenes or levels without a solver and gates (section 0 of the report).
- RL coverage bots at the scale EA used (320 agents, a day per map).
- Any auto-merge. Draft PRs and Terry's review stay.
- A second store for lessons or a competing Forge framework. Everything extends Forge V2 and the
  existing gates.
