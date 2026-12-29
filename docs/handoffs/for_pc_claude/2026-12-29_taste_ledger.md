# For the PC Claude Code session: taste ledger

- **From:** cloud Claude (Duet), 2026-12-29. Terry said "start both" (taste log and tracing tool).
- **Where:** draft PR on branch `claude/forge-taste-ledger`, stacked on PR #134. Read without switching
  your working branch: `git fetch origin claude/forge-taste-ledger` then
  `git show origin/claude/forge-taste-ledger:docs/production/game_forge/taste/TASTE_LEDGER.md`.

## Why it matters to you
You run the asset work on the PC (Hunyuan/Tripo, Blender, Unity, headset tests), which is where Terry
makes most keep/reject calls. Each one should land in `docs/production/game_forge/taste/taste.jsonl`.

## What to do
1. When Terry keeps, rejects, picks or overrides something in your session (an asset in the headset, a
   concept, a mesh, a walk cycle, a sound), add a record:
   `python3 tools/forge_taste_gate.py add --json '{...}'` (see `TASTE_LEDGER.md` for fields). Quote his
   exact words with `basis: terry_words`, or use `agent_record` without `words`. Put the record in your
   own `claude/<topic>` branch's PR.
2. Before generating or regenerating an asset, run
   `python3 tools/forge_taste_gate.py similar --subject <id> --domain <domain> --text "<what you're making>" --format prompt`
   and follow what it returns unless Terry's current request says otherwise.
3. The asset bouncer (roadmap item 8) will calibrate against these records later, so record headset
   verdicts on assets even when they are a plain keep.

## Rules
Only Terry's calls; never your own or a reviewer model's verdict. Don't edit or delete records; use
`supersedes`. No merges without Terry's review.
