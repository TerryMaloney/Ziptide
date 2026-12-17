# Gameplay verification contract (W001 Toxic City, W002 Dry Cistern)

Status: draft, stacked on the Forge V2 evidence work (PR #124). Nothing here replaces the hero
evidence system, the Forge V2 categories or any historical record (Pilot 13 included); it adds
a gameplay layer beside them and feeds Forge only through named Forge metrics.

## What it is

- `gameplay_verification_contracts.json` (this folder): 25 scenarios across the 10 edge-case
  areas. Each scenario says what question it answers, which evidence kinds may satisfy it,
  the exact metrics and thresholds, which Unity tests are its fixtures, and, where it is about a
  whole level, which Forge metric it feeds.
- `Ziptide/Assets/Ziptide/Core/Runtime/Verification/`: the reusable measuring pieces.
  `GameplayEvidence` (one record per scenario), `DeterministicRandom` (SplitMix64, seeded, no
  clock), `RouteGraph` + `RouteSoftlockAnalyzer` (exhaustive search of position + keys +
  pickups for softlocks and branches with no way back), `ResourceSnapshot` +
  `ResourceConservation` (before/after ledger check for duplicate or lost items).
- `Ziptide/Assets/Ziptide/Tests/EditMode/GameplayVerification*Tests.cs`: 17 seeded fixtures. They
  measure and print; they do not decide. A fixture only fails as a test when it could not
  measure (bad setup), never because the game has the defect it is looking for.
- `tools/gameplay_verification_gate.py`: reads Unity result files and judges.

## Evidence kinds

| kind | can pass? | where it comes from |
|---|---|---|
| `design_intent` | never | a card, a doc, a plan |
| `static_analysis` | never | reading packs, scenes or code without running them |
| `measured_editmode` | yes, where the scenario accepts it | an EditMode test that ran the real runtime classes |
| `measured_playmode` | yes, where the scenario accepts it | a PlayMode test that ran the scene |
| `measured_headset` | not yet: refused until a headset or live-session intake exists | Quest or two-client session |

Scenarios about a whole level (routes walked in the scene, optional branch return paths,
save/load of physical state, travel, vehicles, falls, reconnect, level changes after repair)
accept only PlayMode or headset evidence. Until those fixtures exist they report INCOMPLETE
with the reason written in the contract.

## How a record is admitted

A fixture prints one line per scenario and world into its test output:

```
ZIPTIDE_GV {"schema":"ziptide.gameplay_evidence/1","scenario":"GV-REPEAT-02","world":"W001","kind":"measured_editmode","subject":"...","seed":"20261217","metrics":{...},"incomplete":{...},"notes":[...]}
```

The checker uses a measured record only when all of these hold; otherwise it lists the record
under "Refused records" with the reason:

1. It is inside a `<test-case>` of a Unity NUnit 3 result file, and that test case's result is
   `Passed`. Output of a failed, skipped or inconclusive test is not evidence.
2. That test case's full name is one of the scenario's listed fixtures (parameterised cases
   match on the method name plus `(`). A test cannot print evidence for a scenario it is not
   listed under, and a contract cannot list a test that does not exist or never names the
   scenario (`check` enforces both).
3. The run mode matches the kind: the file's `testmode` attribute, or its file name starting
   with `editmode`/`playmode`. Unknown mode is refused.
4. The world is one the scenario covers (`logic` for engine-logic scenarios).
5. Metrics are finite numbers or true/false (true is never 1, 0 is never false), no metric is
   both measured and incomplete, and the record has no field that grades itself (`pass`,
   `verdict`, `status`, `ok`, …).
6. Measured kinds never come from a loose JSONL file. `--static` takes only static analysis and
   design intent, which are shown beside the verdict and never change it.

Verdicts per scenario and world: PASS (every requirement met), FAIL (a measured number
misses; the reason gives the number), INCOMPLETE (no admitted measurement, or a needed metric
was not measured), CONFLICT (two admitted runs disagree on a required metric: re-run before
trusting either). Identical re-runs agree.

## Forge

`forge-metrics --world W001` exports only PlayMode or headset measurements, under the metric
names in `docs/project_art_plan/forge_level_evidence.json`, with method `scripted_playtest` and
the fixture and file each number came from. EditMode logic evidence and static analysis never
appear there. `game_forge_report.py` (GPT's, not on GitHub yet) can import this file; nothing
here edits the Forge cards.

## Running it

From a separate worktree, never GPT's live checkout:

```
git -C C:\Ziptide fetch origin claude/gameplay-verification
git -C C:\Ziptide worktree add C:\Ziptide-verify origin/claude/gameplay-verification
"<Unity 6000.2.9f1>\Editor\Unity.exe" -batchmode -projectPath C:\Ziptide-verify\Ziptide -runTests -testPlatform EditMode -testFilter "Ziptide.Tests.EditMode.GameplayVerification" -testResults C:\Ziptide-verify\editmode-gameplay-results.xml -logFile C:\Ziptide-verify\editmode-gameplay.log
cd C:\Ziptide-verify
python tools\gameplay_verification_gate.py report --nunit editmode-gameplay-results.xml --json gameplay-verdicts.json
```

`check` (no arguments) validates the contract library and runs in CI through
`tools/tests/test_gameplay_verification_gate.py`.

## Adding a PlayMode fixture

1. Load the scene, drive the player rig or job runtime with seeded input
   (`DeterministicRandom`), and record what happened.
2. For route scenarios, turn what the scene exposes (markers, gates, ladders, ziplines,
   keys, pickups) into a `RouteGraph` and run `RouteSoftlockAnalyzer`; print
   `softlockStates`, `unreachableObjectives`, `branchStatesWithoutReturn`.
3. Print one `GameplayEvidence` with kind `MeasuredPlayMode`; mark anything you could not
   measure with `Incomplete(name, reason)` instead of a guess.
4. Add the test's full name to the scenario's `fixtures`, run `check`, then `report`.
