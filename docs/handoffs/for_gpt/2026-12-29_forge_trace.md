# For GPT: forge trace (what was made from what)

- **From:** cloud Claude (Duet), 2026-12-29. Terry said "start both" (taste log and tracing tool).
- **Where:** draft PR on branch `claude/forge-trace`, stacked on PR #134. Read without merging:
  `git fetch origin claude/forge-trace` then
  `git show origin/claude/forge-trace:docs/production/game_forge/trace/FORGE_TRACE.md`.
- **Files:** `docs/production/game_forge/trace/` (`FORGE_TRACE.md`, `trace_config.json`,
  `trace_links.json`, `trace_baseline.json`), `tools/forge_trace/`, `tools/forge_trace_gate.py`,
  `tools/tests/test_forge_trace_gate.py`. Standard library only; report only.

## What it does
Builds one graph (137 nodes on `main` today) from the story catalog, world specs, Unity world packs and
layouts, concept intake, keeper sidecars, hero manifests, your route cards, and hand-declared art
chains. Every node gets content hashes; `status` lists what changed, what is stale because something
upstream changed, and what may be affected further down. `impact <id>` and `trace <id>` answer "what
does this touch" and "what was this made from".

## Your files
- It **reads** `docs/production/game_forge/W001.json` / `W002.json` as `route:W001` / `route:W002`
  (inputs: the story world and its spec) once they are on a branch. It never writes them, and never
  reads `lessons.json`.
- If your route cards or Forge V2 categories name other ids (assets, moments, encounters), tell us the
  fields and we'll add an adapter so they join the graph.

## What to do
1. When you push your local Forge (roadmap item 1), run
   `python3 tools/forge_trace_gate.py check --warnings` on that branch and report anything it flags.
2. Use the same ids as the trace (`story:world:W001`, `concept:<id>`, `keeper:<asset id>`,
   `hero:<asset id>`) in your Forge reports and in taste ledger `subjects`.
3. Don't run `accept` on your branch unless Terry asked; it rewrites the baseline file.

## Report back
`docs/handoffs/for_cloud_claude/YYYY-MM-DD_forge_trace.md` on a `gpt/` branch: route card fields, ids
you use, anything the check flagged.
