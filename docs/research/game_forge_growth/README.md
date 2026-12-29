# Game Forge growth: map, research and roadmap (docs only)

Date: 2026-12-29. Asked for by Terry: compare the Forge with an "AI-Orchestrated Game Forge & Story
Bible Architecture" he found, then research what would turn the Forge into a near-autonomous
story-to-game pipeline where he only supplies taste.

Nothing here changes code, scenes or Unity settings. Nothing was measured on a Quest.

## Read in this order

1. `01_ARCHITECTURE_MAP.md`: have / partial / missing for every part of the pasted architecture,
   each row citing a file or PR.
2. `02_RESEARCH_REPORT.md`: the cited synthesis, tagged measured (M), testimony (T), inference (I).
3. `03_ROADMAP.md`: 16 ranked items with effort and who does each.
4. `research_notes/`: the three full research notes (about 120 sources).
5. Handoffs: `docs/handoffs/for_gpt/2026-12-29_game_forge_growth.md` and
   `docs/handoffs/for_pc_claude/2026-12-29_game_forge_growth.md`.

## The five biggest gaps

1. **Half the Forge is only on the PC.** Forge V2 categories, route cards, `lessons.json`, the report
   and context tools: no other agent can read or check them.
2. **No end-to-end traceability chain.** Ids exist (worlds, items, recipes, hero assets, concepts),
   and Forge recipes already have a staleness auditor, but nothing links concept → generated mesh →
   Blender export → prefab with hashes, so a story change can't be traced through external tools.
3. **No greybox gate in front of art.** Worlds always have a proxy greybox, but no navmesh travel-time,
   reachability or comfort numbers decide when art may be made.
4. **No automated player or run digest.** There is a scripted real-rig soak route, but no interaction
   sweep, no replayed human route, no one-file digest a model or a gate can read.
5. **No local model layer and no record of Terry's taste.** Every judgement is a frontier model or
   Terry, and his keep/reject calls aren't stored as data the Forge can reuse.

## Build first

Get GPT's local Forge onto a `gpt/` branch, merge the handoff folder, start the taste ledger (all
small), then the forge graph (cloud Claude) and the greybox gate (PC Claude) in parallel.

## Decisions only Terry can make

1. **Source of truth.** `ASSET_FORGE_MAP.md` (July 4) rejected a Python/JSON-schema layer beside Unity.
   Since then WorldSpec JSON landed on `main` and PRs #123 to #129 plus GPT's Forge V2 built exactly
   that layer. Suggested: JSON/YAML is the authoring layer, compiled into ScriptableObjects by Unity
   importers the way WorldSpec already is, and the July rule is amended through the PIPELINE log.
2. **GPT pushes its local Forge** to a `gpt/forge-v2` branch as a draft PR, so it can be read and
   checked.
3. **Unity 6000.3 and Meta XR SDK v205.** Already open; it now also decides whether Meta's free agent
   test tools (XR Operator, VR CLI) and per-object styling can be used.
4. **What may run without you.** Suggested: generation retries, regenerating "SafeAuto" assets and
   report-only checks run unattended; anything visible in the headset still needs your verdict.
5. **Who orchestrates.** The pasted architecture puts Antigravity in charge; `CLAUDE.md` makes it a
   review lane. The GPT-vs-PC-Claude Unity lane question is also still open.
6. **Merge this PR early** (docs only) so `docs/handoffs/` reaches `main` and every agent reads
   handoffs from the same place.
