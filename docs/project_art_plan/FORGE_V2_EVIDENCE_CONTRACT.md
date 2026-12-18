# Game Forge V2 evidence contract

How GPT's **Game Forge V2** (its local level framework, 30 categories as of 2026-12-17 per Terry's report, with the W001
Toxic City and W002 Dry Cistern route cards, on Terry's PC) hands its measurements to the hero evidence checker, so a level is judged by
one set of numbers whichever tool measured it.

This page does not replace Game Forge. Game Forge keeps its own categories, route cards and
workflow. The contract is one JSON file per route card per run, written into the level's evidence
inbox, plus a map from Game Forge's categories onto eight reusable evidence areas.

Status: **draft, written without seeing Game Forge V2.** It is not in this repository. Everything
below that names Game Forge's internals is an assumption for GPT to confirm (see the last section).
The synthetic reports in `tools/tests/test_forge_contract_gate.py` use invented category ids
C01..C27; the count is read from each report, so 30 (or any number) works unchanged.

## The pieces

| File | What it is |
|---|---|
| `docs/project_art_plan/forge_level_evidence.json` | The eight evidence areas, their checks and allowed methods. The one place the numbers live. |
| `docs/project_art_plan/hero_templates/level.template.json` | The level manifest template. Its eight area requirements read their checks from the library by reference. |
| `tools/hero_evidence/forge_report.py` | Reads and validates a route report. |
| `tools/hero_evidence/ingest.py` (`forge_route` adapter) | Turns each counted area into an evidence record in the local ledger. |
| `tools/hero_evidence_gate.py forge-check` | Shows what a report would count, without recording anything. |
| `LEVEL_QUALITY_CHECKLIST.md` | The same areas as tick boxes for a review or playtest. |

## The eight areas

| Area | Requirement | Methods that count |
|---|---|---|
| `navigation` | `geometry.navigation` | scene analysis, scripted playtest, human playtest |
| `interaction_recovery` | `gameplay.recovery` | scripted playtest, scene analysis, human playtest |
| `encounter_variety` | `gameplay.encounters` | scene analysis, scripted playtest, human playtest |
| `material_production` | `gameplay.material_production` | scripted playtest, scene analysis, human playtest |
| `crafting` | `gameplay.crafting` | scripted playtest, scene analysis, human playtest |
| `optional_branches` | `gameplay.optional_branches` | scene analysis, scripted playtest, human playtest |
| `campaign_continuity` | `gameplay.campaign_continuity` | scripted playtest only |
| `replayability` | `gameplay.replay` | scene analysis, scripted playtest, human playtest |

The metrics and thresholds are in `forge_level_evidence.json` and, in words, in
`LEVEL_QUALITY_CHECKLIST.md` sections 2 to 9. Every number is provisional until Terry confirms it.

Methods, from the library:

- **scripted_playtest**: a bot or replay plays the built scene and logs what happened.
- **scene_analysis**: a tool inspects the built scene (navmesh, colliders, placed objects) without
  playing it.
- **human_playtest**: a person plays the built scene and the log is recorded with timestamps; the
  numbers come from the log, not from memory.

What is **not** evidence, and is refused: what a route card says the level will contain (design
intent), a category marked done without the numbers, and any pass, score or verdict a framework
writes. The checker decides.

## The route report

Write one file per route card per run to:

```
<asset root>\Builds\HeroEvidence\<assetId>\forge\<anything>.json
```

where `<assetId>` is the level manifest's id (for example `w001_toxic_city`). The newest run (by
`run.endedAt`) speaks for each area, even if it measured less than an older one: an older run never
covers for a newer one that could not measure.

```json
{
  "schema": "ziptide.forge_route_report/1",
  "assetId": "w001_toxic_city",
  "producer": {"name": "game_forge_v2", "version": "2.0.0", "sha256": "<sha256 of the framework build>"},
  "routeCard": {"id": "W001", "path": "docs/production/game_forge/W001.json", "sha256": "<sha256>"},
  "scene": {"path": "Ziptide/Assets/Ziptide/Scenes/ToxicCity.unity", "sha256": "<sha256>"},
  "run": {"method": "scripted_playtest", "device": "editor",
          "startedAt": "2026-12-18T09:00:00-08:00", "endedAt": "2026-12-18T09:12:00-08:00"},
  "categoryMap": {
    "framework": "Game Forge V2",
    "count": 30,
    "categories": [
      {"id": "<Game Forge id>", "name": "Wayfinding", "areas": ["navigation"]},
      {"id": "<Game Forge id>", "name": "Lighting mood", "notCovered": "art direction, judged in the headset"}
    ]
  },
  "areas": {
    "navigation": {
      "method": "scene_analysis",
      "categories": ["<Game Forge id>"],
      "measurements": {"unreachableGoals": 0, "minCorridorWidthMeters": 1.6, "maxGapMeters": 2.4},
      "incomplete": {"criticalPathMinutes": "needs a scripted playtest; this run only inspected the navmesh"}
    }
  }
}
```

Field rules:

- `schema` exactly `ziptide.forge_route_report/1`.
- `assetId` must be the level manifest's id. A W002 report never fills W001.
- `producer.sha256`: the sha256 of the framework build that measured (for example of its entry
  script or a zip of the framework folder). It goes on the record so a later reader can tell which
  framework version produced the numbers.
- `routeCard` and `scene`: path relative to the asset root, exactly as the manifest's `route_card`
  and `scene` sources name them, and the sha256 of the file the run used. A report on another
  route card or scene is ignored. If either file has changed since the run, the evidence is
  **stale** until Game Forge measures again.
- `run.endedAt`: ISO time with a time zone. `run.device`: `editor`, `quest3s` and so on.
- `categoryMap` is required in every report and lists **all** of Game Forge's categories
  (`count` must equal the number listed). Each category either names the areas it measures or
  says in `notCovered` why it measures none. A category cannot do both, and cannot name an area
  that is not in the library.
- `areas.<area>`:
  - `method` must be one the library allows for that area.
  - `categories`: the Game Forge categories that measured it. Each must be mapped to this area in
    the report's own `categoryMap`.
  - `measurements`: numbers or true/false, under the library's metric names. Unknown names are
    ignored with a note, so a misspelled metric never stands in for a missing one.
  - `incomplete`: metric → reason, for anything this run could not measure. A metric that is both
    measured and incomplete counts as not measured. An empty reason counts as not measured.
  - `pass`, `passed`, `verdict`, `score`, `status`, `ok`, `result` and `grade` are ignored with a
    note.

An area that is not in the report, or does not meet these rules, records nothing: its requirement
stays `MISSING`. An area that counts but lacks a metric is `INSUFFICIENT` ("cannot prove yet").
An area whose numbers break a check is `FAILED`, and the level is rejected.

## Commands

One-time, per level (on the PC, in GPT's checkout):

```
python tools/hero_evidence_gate.py new --template level --asset-id w001_toxic_city --display-name "W001 Toxic City"
```

Then edit `docs/project_art_plan/hero_assets/w001_toxic_city.hero.json`: set the `route_card` source
path to the real card (Terry reports `docs/production/game_forge/W001.json`) and `scene` to
`Ziptide/Assets/Ziptide/Scenes/ToxicCity.unity`, relative to the asset root. Same for W002 Dry Cistern
(`docs/production/game_forge/W002.json`, `Ziptide/Assets/Ziptide/Scenes/Generated/W002_DryCistern.unity`).

See what a report would count, without recording anything:

```
python tools/hero_evidence_gate.py forge-check C:\Ziptide-gpt\Builds\HeroEvidence\w001_toxic_city\forge\w001_run.json
```

It prints `usable=yes|no`, how many of the eight areas count, which Game Forge categories cover
each, and each check as ok, not measured or FAILS.

Record it:

```
python tools/hero_evidence_gate.py local w001_toxic_city --asset-root C:\Ziptide-gpt --recorded-by gpt --pin
```

`--pin` records the route card's and scene's real sha256 in the manifest the first time. After
that, a changed route card or scene makes earlier evidence stale.

## What a Game Forge run cannot prove

A route report answers the eight areas only. Onboarding, accessibility, frame timing on the Quest,
Unity captures and Terry's three headset sign-offs (layout, comfort, replay) stay open until their
own evidence arrives. A level with all eight areas satisfied is still `incomplete`.

## What GPT must confirm before wiring this up

1. **The categories (30 as of 2026-12-17)**: their ids and names, and which of the eight areas each one measures. The
   map lives in each report so it can change, but an agreed default is worth writing down.
2. **Gaps**: any of the eight areas no Game Forge category measures yet. `forge-check` shows them
   as `not counted (no category)`. Either Game Forge grows a category or a Unity PlayMode test
   covers it.
3. **Route cards**: where W001 and W002 live, whether they are files that can be hashed, and the
   level ids to use (`w001_toxic_city` and `w002_dry_cistern` are suggestions). Terry reports
   the cards at `docs/production/game_forge/W001.json` and `W002.json`; they are not on GitHub yet.
4. **Scenes**: whether W001 and W002 are built Unity scenes yet, and their paths. A route card with
   no built scene can only be measured as design intent, which does not count.
5. **How runs are made**: which categories are scripted, which are scene analysis, which come from a
   human playtest log.
6. **Framework identity**: what `producer.version` and `producer.sha256` should hash.
7. **Metric names**: whether Game Forge already measures any of these under other names. Rename in
   the report, not in the library; if a metric is wrong for Ziptide, raise it with Terry and change
   the library in its own pull request.

## Recommended next steps

- Run `forge-check` on one real W001 report first; fix the report until it says `usable=yes`
  before running `local`.
- Keep the thresholds provisional until Terry has played W001 on the headset; then confirm or
  change them in `forge_level_evidence.json` in a reviewed pull request.
- Add a Unity PlayMode category for `campaign_continuity`: it rests on the boot/world travel and
  holster contracts, which a playtest inside one scene cannot see.
