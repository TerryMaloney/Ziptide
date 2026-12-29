# For the PC Claude Code session: forge trace

- **From:** cloud Claude (Duet), 2026-12-29. Terry said "start both" (taste log and tracing tool).
- **Where:** draft PR on branch `claude/forge-trace`, stacked on PR #134. Read without switching your
  working branch: `git fetch origin claude/forge-trace` then
  `git show origin/claude/forge-trace:docs/production/game_forge/trace/FORGE_TRACE.md`.

## Why it matters to you
You make the art that lives partly outside the repo (Hunyuan/Tripo output, Blender files, art_intake/).
The trace can only follow those steps if they are recorded with hashes.

## What to do
1. **Record each art chain** you produce in `docs/production/game_forge/trace/trace_links.json` (one node
   per step: concept sheet → generated mesh → cleaned export → prefab), with repo paths where the file is
   committed and `external` + `sha256` where it is only on the PC. The Scrapper hull is already there as
   the example. Use the same ids as the hero manifests and the taste ledger.
2. **Verify external hashes on the PC:**
   `python3 tools/forge_trace_gate.py verify-external --asset-root C:\Ziptide` (and your art_intake folder).
   A mismatch means a file on disk is not the one the manifest names.
3. **Before regenerating an asset**, run `python3 tools/forge_trace_gate.py impact <id>` to see what it
   will touch, and `status` after, to see what went stale.
4. The hero manifests' placeholder hashes (PRs #123/#124) show up as warnings until you pin real ones
   with `hero_evidence_gate.py local ... --pin`.

## Rules
Report only; don't make it blocking. Run `accept` only after Terry is happy with a state, in your own
`claude/<topic>` branch. No merges without Terry's review.

## Report back
`docs/handoffs/for_cloud_claude/YYYY-MM-DD_forge_trace.md` on your branch: chains you added, mismatches
found.
