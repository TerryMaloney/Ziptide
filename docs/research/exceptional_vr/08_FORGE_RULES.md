# 08 · Reusable Forge rules (Pilot 62)

**Status:** proposals, 2026-12-29. Game Forge V2 is GPT's framework (local, 30 categories per Terry's 2026-12-17 report);
this page extends it and does not compete with it. The same 42 rules are machine-readable in
`forge_rules_pilot62.json` (`ziptide.forge_rule_proposals/1`).

**How each rule fits Forge V2.** `forgeArea` names one of the eight evidence areas in
`FORGE_V2_EVIDENCE_CONTRACT.md` (PR #124/#126: navigation, interaction_recovery, encounter_variety,
material_production, crafting, optional_branches, campaign_continuity, replayability). Rules marked
**(new)** need an area that does not exist yet: `companion`, `home`, `first_hour`, `comfort` and
`evidence integrity`. GPT decides whether each becomes a category check, an evidence-library metric, or a
lesson in `lessons.json` (the lesson gate in PR #127 can then track it). PR #132's extensions X1–X9
(`aaa_production/09` §4) stay as they are; these rules sit beside them and do not repeat them.

**Check types.** `data_lint` reads authored data · `scene_analysis` inspects a built scene · `editmode` /
`playmode` are Unity tests · `scripted_playtest` is a bot or replay run · `telemetry` reads the local
session summary · `measured_headset` needs the Quest 3S · `process` is a PR or review rule.

**Thresholds.** Numbers marked [HYP] in docs 02–07 stay provisional until Terry confirms them; a Forge
report should carry the measured value, not a pass flag (the contract already ignores `pass`/`score`).

## RILL (companion)

| Id | Rule | Check | Forge area | Evidence | Lane | Detail |
|---|---|---|---|---|---|---|
| F-RILL-1 | A RILL line is marked said only when its delivery finishes; a dropped or expired line is never latched. | editmode | companion (new) | repo audit | GPT | 02 §8.1, SPEC-1 |
| F-RILL-2 | RILL says nothing during climbing, zipline rides, vehicles at speed or combat, except S0 safety lines and short combat barks. | editmode+telemetry | companion (new) | R14, R33, R1 | GPT | SPEC-1 |
| F-RILL-3 | RILL never speaks over an NPC or Cal line within 8 m. | telemetry | companion (new) | R2, R4 | GPT | SPEC-1 |
| F-RILL-4 | Every RILL line declares tier, duration and topic; no authored line repeats within a save and no bark variant repeats within 30 minutes. | data_lint | companion (new) | R35 | Story + Cloud | SPEC-1 |
| F-RILL-5 | RILL never performs a puzzle or repair solution and never hints optional secrets, mysteries or caches. | data_lint+review | companion (new) | R41, R5, R6 | Story | SPEC-2 |
| F-RILL-6 | Every RILL line that names something in the world has a worldCueTarget the player can see; the lens turns to it 0.3-0.6 s before speaking. | data_lint+playmode | companion (new) | R1, R12, R27, R23 | GPT + Claude art | 02 §8.3, SPEC-3 |
| F-RILL-7 | Jokes: at most one per three ambient lines, never consecutive, none within 15 s of an emotional line. | data_lint+telemetry | companion (new) | R37 | Story | SPEC-1 |

## Discovery

| Id | Rule | Check | Forge area | Evidence | Lane | Detail |
|---|---|---|---|---|---|---|
| DISC-1 | Every authored space declares one question it raises and one thing a player can find there. | data_lint | optional_branches | X1, X5 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-2 | No room's full contents are visible from its entrance; the room's type is visible before entry. | scene_analysis | navigation | X5 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-3 | Greybox carries 'see X from Y' vision markers; the art pass keeps X visible from Y. | scene_analysis | navigation | X21 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-4 | Each district lists its large, medium and small view-blockers and at least two landmarks per hub. | data_lint | navigation | X26, X53 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-5 | Each traversal affordance has one visual rule used everywhere and never faked. | scene_analysis | navigation | X54 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-6 | Each curiosity has at least three clues from at least two sources; clues the critical path needs are redundant. | data_lint | campaign_continuity | X25 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-7 | No floating text for world discoveries; the object changes light, sound or shape; text only on the Board or Cal's tool. | scene_analysis | interaction_recovery | X16, X17, X32 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-8 | Every resolved curiosity opens at least one new blank card. | data_lint | campaign_continuity | X1, X6 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-9 | Every scannable returns a useful result, not only a record. | data_lint | optional_branches | X55 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-10 | Physical puzzles accept at least two tool combinations. | scripted_playtest | optional_branches | X29, X31 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-11 | No percentage, tally or completion icon for discoveries. | scene_analysis | replayability | X9, X52 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-12 | Every path changed on a revisit keeps a fallback route. | scene_analysis | navigation | X20 | Claude art + Story + GPT Forge | 03 §6 |
| DISC-13 | Every clue and Board card carries its campaign thread and the earliest chapter it may resolve; a clue may not resolve earlier. | data_lint | campaign_continuity | Story Bible v2 §3 | Claude art + Story + GPT Forge | 03 §6 |

## The Scrapper as home

| Id | Rule | Check | Forge area | Evidence | Lane | Detail |
|---|---|---|---|---|---|---|
| F-HOME-1 | No enemy spawn markers, damage decals or hazard volumes inside the Scrapper's living volumes in Chapters 0-1. | scene_analysis | home (new) | H15, H16 | GPT + Claude art | 04 §3 |
| F-HOME-2 | Every souvenir sets at least two of worldId, giverNpcId or rillLineId, and a player-action grantFlag. | data_lint | home (new) | H3, H4, H5 | GPT + Claude art | 04 §3 |
| F-HOME-3 | Placed keepsakes are kinematic in sockets; three trips and three reloads lose none and move none more than 1 mm. | playmode | home (new) | H5, H25 | GPT + Claude art | 04 §3 |
| F-HOME-4 | Every music asset has musicAuthor terry or agent and no vocal tag. | data_lint | home (new) | Terry 2026-12-29 music rule | GPT + Claude art | 04 §3 |
| F-HOME-5 | At least one visible home change per return for the first three returns. | data_lint | home (new) | H20 | GPT + Claude art | 04 §3 |
| F-HOME-6 | RILL makes at most one non-story remark per boarding, no exact repeat within three boardings. | editmode+telemetry | home (new) | H23 | GPT + Claude art | 04 §3 |

## First hour

| Id | Rule | Check | Forge area | Evidence | Lane | Detail |
|---|---|---|---|---|---|---|
| F-FH-1 | Every first-hour beat has an intended intensity 1-5; every beat of 4 or more is followed by a 30-90 s valley; no two 5s within 8 minutes. | data_lint | first_hour (new) | H42, H41 | Cloud + GPT | 04 §3, SPEC-6 |
| F-FH-2 | Each first-hour verb has authored intro, develop, twist and mastery beats. | data_lint | first_hour (new) | H44, H45 | Cloud + GPT | 04 §3, SPEC-6 |
| F-FH-3 | No mandatory text panel and no unskippable non-interactive sequence longer than 20 s in the first hour (threshold a hypothesis). | scene_analysis | first_hour (new) | H37 | Cloud + GPT | 04 §3, SPEC-6 |
| F-FH-4 | The session summary holds the beat timestamps, idle gaps and doff context and nothing outside the closed field list. | editmode | first_hour (new) | PLAYTEST_AND_TELEMETRY.md | Cloud + GPT | 04 §3, SPEC-6 |
| F-FH-5 | Natural stopping points and saves occur only after a success state. | data_lint | first_hour (new) | H41 | Cloud + GPT | 04 §3, SPEC-6 |

## Evidence, comfort and feel

| Id | Rule | Check | Forge area | Evidence | Lane | Detail |
|---|---|---|---|---|---|---|
| FORGE-PI-1 | A Quest performance number counts only with charging boost disabled, no pinned levels, release config and start temperature recorded. | measured_headset | evidence integrity (new) | Z21 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-2 | GPU time comes from OVR Metrics, ovrgpuprofiler or Perfetto, never from FrameTimingManager or Oculus Stats under OpenXR. | static_analysis | evidence integrity (new) | Z31, Z32 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-3 | Report the VRC floor (60 fps) and the house frame rule (72 or 90 Hz) separately. | data_lint | evidence integrity (new) | Z68 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-4 | Every authored reveal has a 'seen' measurement with a head cone of at least 25 degrees, never a ray. | scripted_playtest | first_hour (new) | Z15, Z16 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-5 | Every non-player camera motion has a lead-in cue and a comfort tag; vehicle views keep a fixed frame and a horizon. | scene_analysis | comfort (new) | Z10, K64, K65 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-6 | Text that must be read is at least 0.65 degrees tall at its intended distance on a 20 PPD display. | scene_analysis | comfort (new) | Z69 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-7 | Vision models triage glitches; they never gate a build and never judge visual regression. | process | evidence integrity (new) | 05 §1.3 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-8 | Acceptance tests are read-only to the agent that wrote the code; a different run re-executes them. | process | evidence integrity (new) | Z64 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-9 | A scene or prefab PR is not done without an assertion of what changed and a capture. | process | evidence integrity (new) | Z58, Z59 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-10 | A successful agent playthrough counts only once frozen into an actor-relative replay that re-runs with no model calls. | scripted_playtest | replayability | Z53 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |
| FORGE-PI-11 | Every hand interaction pairs an audio event and a haptic event fired in the same frame. | data_lint | interaction_recovery | K61, K25 | Cloud + GPT | 05 §8, SPEC-9, SPEC-10 |

## Suggested first five (cheap, stop bad evidence or live defects)

1. **FORGE-PI-1 and FORGE-PI-2**: every perf capture so far may be optimistic or measuring nothing on the GPU (05 Corr-1, Corr-3).
2. **F-RILL-1**: needed before any RILL governor can drop a line without losing it for the whole save.
3. **DISC-13**: the canon guard costs two fields and protects the truth ladder from every later clue.
4. **F-FH-1** (report-only in `first_hour_gate.py`): turns the first-hour pacing intent into a lint.
5. **FORGE-PI-8**: tests read-only to the agent that wrote the code (Z64).
