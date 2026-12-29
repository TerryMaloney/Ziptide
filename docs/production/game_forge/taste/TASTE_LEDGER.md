# Taste ledger

Roadmap item 7 in `docs/research/game_forge_growth/03_ROADMAP.md` (PR #134).

**What it is:** one record per call Terry makes about how Ziptide looks, feels, sounds, reads or
plays: he kept something, rejected it, picked one option over others, overrode an agent's output, or
stated a standing preference. Before an agent generates concept art, a mesh, a level, music or lines,
it looks up the most similar earlier calls and shows them to the model. Terry's taste then compounds
from one generation to the next without training any model.

**What it is not:** not a lesson store (lessons stay in GPT's `lessons.json`), not rules or budgets
(those live in contracts and gates), and never a place for an agent's own opinions. Only Terry's calls.

Why retrieval first, training later: retrieving a person's own past items improved zero-shot model
output by 12.2% on average in LaMP (2023); a reward model trained on about 44,000 creative-writing
pairs still agreed with people only 78% of the time (LitBench, 2025). See `02_RESEARCH_REPORT.md`
section 7 in PR #134.

## Files

| File | What |
|---|---|
| `taste.jsonl` | The ledger. One JSON record per line; `//` lines are comments. |
| `tools/forge_taste_gate.py` | `check`, `similar`, `rank`, `stats`, `add`. Standard library only. |
| `tools/forge_taste/core.py` | Validation, lookup (BM25 + subject/domain boosts × basis weight), Elo. |
| `tools/tests/test_forge_taste_gate.py` | Tests; CI runs them, including a check of the real ledger. |

## A record

```json
{"schema": "ziptide.taste/1", "id": "taste-20261216-001", "decidedOn": "2026-12-16",
 "decidedBy": "terry", "kind": "reject", "domain": "creature", "basis": "terry_words",
 "summary": "droid rejected: stiff, doesn't walk, reads as a toy",
 "words": "<Terry's exact words, copied from the message>",
 "subjects": ["hero:droid"], "options": [], "chosen": [], "rejected": [],
 "tags": ["movement", "stylisation"], "source": {"kind": "chat", "ref": "<message id>"}}
```

| Field | Rule |
|---|---|
| `id` | `taste-YYYYMMDD-NNN`; `add` picks the next free one. |
| `decidedBy` | Always `terry`. The checker refuses anything else. |
| `kind` | `keep`, `reject`, `pick`, `override`, `preference`. |
| `domain` | One of: concept_art, model_3d, creature, animation, weapon, vehicle, level, lighting, vfx, audio, music, story, dialogue, ui, feel, comfort, performance, scope. |
| `basis` | How we know it was his call. `terry_words`: his words are quoted in `words`. `terry_supplied`: he supplied or chose the thing (a doc says so). `terry_reported`: he reported the result (for example a headset rejection). `agent_record`: an agent wrote the call down without his words. Lookups weight these 1.0 / 0.8 / 0.7 / 0.4. |
| `words` | Only Terry's exact words, only with `terry_words`. Never a paraphrase. |
| `summary` | One line in plain words: what was decided. No links. |
| `subjects` | Traceability ids: `W001`, `hero:spike_stalker`, `keeper:machine.assembler.mk1`, `concept:artifact_key`, `music:<asset id>`. Same ids as the forge trace (PR alongside this one). |
| `options` / `chosen` / `rejected` | For `pick`: two or more options `{id, label}`, the chosen ids, optionally the rejected ids. Shared option ids across decisions (palette ids, variant names) feed `rank`. |
| `source` | `{kind: chat|doc|pr|headset|commit, ref}`: where the call is written down. Required. |
| `supersedes` | Id of an earlier record this one replaces when Terry changes his mind. Lookups skip superseded records; nothing is deleted. |
| `note` | Optional; who backfilled it and from what. |

## Using it

```
python3 tools/forge_taste_gate.py check
python3 tools/forge_taste_gate.py similar --text "mechanical creature walk" --domain creature -k 5
python3 tools/forge_taste_gate.py similar --subject W001 --format prompt     # paste into a prompt
python3 tools/forge_taste_gate.py rank --domain concept_art
python3 tools/forge_taste_gate.py add --json '{"kind":"keep","domain":"music","basis":"terry_words",
  "summary":"keeps the Neon Horizon bed for Toxic City","words":"<exact words>",
  "subjects":["W001"],"source":{"kind":"chat","ref":"<message id>"}}'
```

`--format prompt` labels each line with its basis, so a model can't take an agent's note for
Terry's words.

## Rules for agents

1. Log a call when Terry makes it, in the same session: keep, reject, pick, override or a stated
   preference about look, feel, sound, story or scope. Use `add`; it validates before it writes.
2. Quote him exactly or don't quote him. If you only have a summary, use `agent_record`.
3. Always give `source`. A chat message id is best.
4. Never record your own taste, a reviewer model's verdict, or a relayed opinion from someone else.
5. Before generating anything with a look or feel, run `similar` for the subject and domain and put
   the result in the prompt.
6. When he changes his mind, add a new record with `supersedes`; don't edit or delete the old one.

## Seed records

Eight records were backfilled on 2026-12-29: seven concept keeper sets from the July prompt tests
(the docs say Terry supplied the final images; the keepers are still "proposed", not canon) and the
SpikeStalker v01 headset rejection Terry reported on 2026-12-17 (PR #123 fixture). None quote Terry,
because no exact words were in those sources.

## Later, not now

- A trained taste model (KTO LoRA on a 7–8B model) only after a few hundred records, and only if it
  beats `similar` on held-out calls.
- A spot check: every N automatic approvals, Terry sees one at random.
