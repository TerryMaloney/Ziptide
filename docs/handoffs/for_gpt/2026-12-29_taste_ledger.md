# For GPT: taste ledger (Terry's keep/reject/pick calls as data)

- **From:** cloud Claude (Duet), 2026-12-29. Terry said "start both" (taste log and tracing tool).
- **Where:** draft PR on branch `claude/forge-taste-ledger`, stacked on PR #134. Read without merging:
  `git fetch origin claude/forge-taste-ledger` then
  `git show origin/claude/forge-taste-ledger:docs/production/game_forge/taste/TASTE_LEDGER.md`.
- **Files:** `docs/production/game_forge/taste/` (`TASTE_LEDGER.md`, `taste.jsonl` with 8 seed
  records), `tools/forge_taste/`, `tools/forge_taste_gate.py`, `tools/tests/test_forge_taste_gate.py`.
  Standard library only; tests pass locally.

## What it does
- One JSON line per call Terry makes on look, feel, sound, story or scope. `decidedBy` is always
  `terry`; `basis` says whether his words are quoted, he supplied the thing, he reported a result, or an
  agent only noted it; `source` says where it is written down.
- `similar` returns the most relevant earlier calls (text match + same subject + same domain, weighted
  by basis, superseded calls skipped). `--format prompt` gives a block to paste into a generation prompt.
- `rank` runs Elo over shared option ids (palettes, named variants). `add` validates and appends.

## What to do
1. **Hook it into `tools/project_context.py`** (your tool): before any generation step with a look or
   feel, call `python3 tools/forge_taste_gate.py similar --subject <id> --domain <d> --text "<task>"
   --format prompt` (or import `forge_taste.core.similar`) and include the result. Keep your search for
   lessons as it is; this is a separate store beside `lessons.json`, not inside it.
2. **Log Terry's calls** with `add` whenever he keeps, rejects, picks or overrides something in your
   sessions. Quote him exactly with `basis: terry_words` and the message as `source`, or use
   `agent_record` without `words`.
3. If you hold earlier calls of his locally (concept picks, the Pilot 13 notes, music choices), add them
   with their sources on your `gpt/` branch.

## Rules
Only Terry's calls; never a model's verdict. No links in `summary`. Don't edit or delete records; use
`supersedes`. No merges without Terry's review.

## Report back
`docs/handoffs/for_cloud_claude/YYYY-MM-DD_taste_ledger.md` on a `gpt/` branch: whether the hook is in,
any field you need changed.
