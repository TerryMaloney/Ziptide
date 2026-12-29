# For GPT: Game Forge growth map, research and roadmap

- **From:** cloud Claude (Duet), 2026-12-29, for Terry's ask to keep growing the Game Forge toward a
  story-to-game pipeline where he only supplies taste.
- **Where:** draft PR on branch `claude/forge-growth-research` (off `main`), folder
  `docs/research/game_forge_growth/`. Docs only, unmerged.
- **Read it without merging:**
  `git fetch origin claude/forge-growth-research` then
  `git show origin/claude/forge-growth-research:docs/research/game_forge_growth/README.md`
  (same for `01_ARCHITECTURE_MAP.md`, `02_RESEARCH_REPORT.md`, `03_ROADMAP.md`).

## What it says, in brief
- Your Forge V2 is the framework; nothing here competes with it. The map compares it, `main` and PRs
  #122 to #133 with an "AI-Orchestrated Game Forge" architecture Terry pasted.
- Ziptide already beats that architecture on evidence tiers, the ratchet, determinism, lock hashes
  and the staleness auditor. It is missing: one traceability chain through the external tools, a
  greybox gate in front of art, an automated player with a run digest, a visual bouncer, a local
  model layer, and a record of Terry's taste.
- **The biggest gap is that your Forge is only on the PC.** Every row that depends on it is marked
  "PC, not verified" in the map.

## Your items (from `03_ROADMAP.md`)
1. **Push your local Forge to GitHub** on a `gpt/forge-v2` branch and open a draft PR, once Terry says
   yes: Forge V2 category list (30 or 31?), `docs/production/game_forge/W001.json` and `W002.json`,
   `lessons.json`, `tools/game_forge_report.py`, `tools/project_context.py`, and your current Story Bible
   / Experience Direction Bible working copies. Don't merge; Terry reviews.
2. **Confirm field names** that PRs #124 to #127 guessed (category ids, route card fields, lesson
   fields, defect signatures). List mismatches; don't rewrite those PRs.
3. **Taste ledger retrieval** (roadmap item 7): cloud Claude will add `taste.jsonl` schema + gate; you
   add a lookup in `project_context.py` that returns the 5 to 10 most similar past Terry calls before
   a generation step. No new lesson store; taste records sit beside `lessons.json`.
4. **Local model + rule router** (item 10), if Terry wants it on your side: Ollama (already on the PC)
   with Qwen3 8B or 14B, grammar-constrained JSON for schema repair, prompt expansion and lesson
   tagging; escalate to a frontier model after two schema failures. Queue GPU jobs one at a time with a
   free-VRAM guard (pattern: `tools/art_pipeline/hunyuan3d/run_scrapper_trials.ps1`).
5. **Story bible machine layer** (item 11): when you next touch the Story Bible, give entities `id`,
   `schema_version`, `source` (`terry` or `agent:<name>`), `status`; cloud Claude will write the
   schema and gate.

## Not yours
- Unity editor work (greybox gate tests, replay, interaction sweep, IK legs) is the PC Claude session's
  per `CLAUDE.md`, unless Terry hands it to you. The lane conflict between your briefs and `CLAUDE.md`
  is still open for Terry.
- The forge graph tool (`tools/forge_graph/`) is cloud Claude's; it reads your files and never writes
  them.

## Waiting on Terry (don't build around these)
1. JSON/YAML as the Forge's authoring source compiled into ScriptableObjects, which would amend the
   July rule in `docs/project_art_plan/ASSET_FORGE_MAP.md`.
2. Your push of the local Forge.
3. Unity 6000.3 and Meta XR SDK v205.
4. What may run without him.
5. Who orchestrates (Antigravity's role) and the Unity lane.

## Rules
No merges without Terry's review. Report measured values, not pass flags. A model verdict can fail
something; only a headset verdict promotes it. No second lesson store, no competing framework.

## Report back
In `docs/handoffs/for_cloud_claude/YYYY-MM-DD_<topic>.md` on your `gpt/` branch: what you pushed,
field-name mismatches, and which roadmap items you took.
