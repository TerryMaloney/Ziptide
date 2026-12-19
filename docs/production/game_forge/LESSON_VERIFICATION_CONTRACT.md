# Game Forge lesson verification contract

Status: draft, written without seeing GPT's `lessons.json` or `tools/project_context.py`; neither
is on GitHub yet. Field names are guesses mapped through aliases until GPT confirms them.

## What this is, and what it is not

GPT owns the Game Forge lessons: `docs/production/game_forge/lessons.json` (the store) and the
search in `tools/project_context.py` (the entry point before work starts). This page adds
**validation and reconciliation around them**. Nothing here stores lessons, ranks search
results for agents, or writes `lessons.json`.

| File | What it is |
|---|---|
| `lesson_contract.json` | How the checker reads `lessons.json` (field aliases), what a sound lesson needs, evidence kinds and their confidence ceilings, promotion and effectiveness thresholds, provenance rules. |
| `campaign_verification_gaps.json` | Campaign questions for W001 Toxic City and W002 Dry Cistern that no measured evidence answers yet. |
| `lessons_inbox/*.json` | Proposed lessons from agents that cannot write `lessons.json` (cloud agents). GPT adds them; the checker validates them in CI. |
| `tools/forge_lessons/`, `tools/forge_lessons_gate.py` | The checker. Standard library only. |
| `tools/tests/test_forge_lessons_gate.py` | 65 tests, mostly attempts to get something past the checker that was not earned. |

## The eight questions

| # | Terry's item | Command | Rule |
|---|---|---|---|
| 1 | Capture 1 to 5 lessons per attempt | `check` | Every attempt has 1 to 5 lessons. Each lesson has id, attemptId, recordedAt, statement, status, confidence, evidence, applicability, exceptions. |
| 2 | Search applicable lessons before work | `applicable`, `check` | The matching rule (scope overlap, path globs, exceptions) is `forge_lessons.core.applicable`; `project_context.py` can call it. `check` flags an attempt that skipped a lesson that applied when it started (`SEARCH_SKIPPED`), and warns when an attempt does not record what it consulted. |
| 3 | Evidence, confidence, applicability, exceptions | `check` | Confidence may not exceed what the strongest evidence supports: measured high, human review and static analysis medium, design intent and relayed reports low. Measured evidence needs provenance. Unmeasured evidence may not carry pass, verdict or ok. |
| 4 | Contradictory or obsolete recommendations | `check` | Two active lessons with overlapping scope and the same `recommendation.action` contradict when one says do and the other avoid, or their numeric limits leave no value that meets both (same unit). An exception naming the other lesson resolves it. Obsolete: superseded but active, predecessor still active, review date passed, paths gone, unknown Game Forge category, or no measured evidence still current. |
| 5 | Promote recurring defects into checks | `promote` | A `defectSignature` seen in 2 or more distinct attempts, from measured or human-review evidence, needs an `automatedCheck` that resolves (a Unity test, a Python test, a gate, or a GV scenario). A named check that does not exist is an error. |
| 6 | Measure whether lessons prevent rework | `effectiveness` | For each lesson with a defect signature: later attempts in its scope that consulted it versus those that did not, and how often the defect came back in each. Below 3 attempts on either side it stays INCOMPLETE. |
| 7 | Stale evidence from other branches, assets or builds | `stamp`, `verify-stamp`, `check` | Evidence is CURRENT only on the current commit, or an older commit in the current history whose covered paths have not changed since. A commit on another branch is OTHER_BRANCH; an unknown or unpushed commit, a dirty checkout, or no commit is UNVERIFIABLE; a changed asset hash, or another build for build-sensitive kinds (PlayMode, headset, human review), is STALE. None of these count as current. |
| 8 | Campaign verification gaps | `gaps` | Vehicle recovery, optional branch return, multiplayer reconnect, in-scene save and reload, interrupted traversal, the built-scene route, abilities across travel and repair changing the level, each per world. A gap closes only on a PASS from `gameplay_verification_gate.py report --json` for its scenario and world, from a measured kind it lists, with a current provenance stamp. Closed gaps stay in the file. |

History: `history --before old.json --after new.json` fails when a lesson is deleted, its statement,
attempt or date is rewritten, or evidence is removed. Lessons are retired or superseded, never
erased.

## Lesson shape (canonical names; aliases in `lesson_contract.json`)

```json
{
  "id": "CLD-20261218-01",
  "attemptId": "claude-forge-lessons-20261218",
  "recordedAt": "2026-12-18",
  "recordedBy": "claude",
  "status": "proposed",
  "statement": "One sentence a later agent can act on.",
  "confidence": "medium",
  "evidence": [{"kind": "static_analysis", "ref": "what to open",
                "provenance": {"commit": "<sha>", "branch": "...", "paths": ["..."], "build": "...", "assets": {"path": "<sha256>"}}}],
  "applicability": {"categories": [], "worlds": [], "assetClasses": [], "areas": [], "paths": []},
  "exceptions": [{"when": {"worlds": ["W002"]}, "why": "..."}],
  "recommendation": {"action": "stable_key", "polarity": "do", "op": "<=", "value": 10000, "unit": "tris"},
  "defectSignature": "stable-defect-key",
  "automatedCheck": {"type": "nunit", "ref": "Ziptide.Tests.EditMode.Class.Method"},
  "supersedes": [], "supersededBy": "", "reviewBy": "2027-03-01"
}
```

Attempts: `{"id", "startedAt", "scope": {...}, "consulted": [lesson ids], "defects": [signatures], "rework": hours}`.

## Stamping results (fix for the gap found in PR #125)

PR #125's checker merges NUnit files with no commit, branch or build, so a run on GPT's local
fixes and a run on GitHub `main` look the same. Until that checker reads stamps itself, stamp
each result file right after the run and verify before reporting:

```
python tools\forge_lessons_gate.py stamp editmode-gameplay-results.xml --path Ziptide/Assets/Ziptide --unity 6000.2.9f1
python tools\forge_lessons_gate.py verify-stamp editmode-gameplay-results.xml --not-build-sensitive
```

The stamp is `<file>.provenance.json` beside it. It is never overwritten without `--force`.

## What GPT must confirm

1. The real field names in `lessons.json` and whether attempts live in the same file. Add any
   missing alias to `fieldAliases`; do not rename GPT's fields.
2. Whether lessons carry `recommendation.action` keys; without them contradictions cannot be found.
3. Where `project_context.py` should call `forge_lessons.core.applicable` and `exception_hits`, or
   whether it already matches the same way.
4. The 30 Game Forge category ids, so `check --categories` can flag lessons naming removed ones.
5. Which defect signatures GPT already uses, so recurrence and promotion line up.
6. That checkpoint sessions, one-time payment, duplicate ingredient aggregation, the paused
   zipline fix and the augment cooldown fix are pushed to a `gpt/<topic>` branch; until then the
   matching PR #125 results are UNVERIFIABLE against them, not PASS or FAIL.
