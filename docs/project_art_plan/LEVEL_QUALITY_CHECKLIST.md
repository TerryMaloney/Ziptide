# Level quality checklist

A reusable checklist for any Ziptide level or map, from a first blockout to a level Terry signs off
on the headset. It covers seven areas: onboarding, navigation, encounter variety, recovery,
replayability, accessibility and performance.

Use it two ways:

- **By hand**, at a review or a playtest: go down the boxes below.
- **As evidence**, with the hero evidence checker:
  `python3 tools/hero_evidence_gate.py new --template level --asset-id <id> --display-name "<name>"`
  makes a manifest (`hero_templates/level.template.json`) with one requirement per area. Each is read
  from a Unity PlayMode test category `<assetId>.<Area>`, with the numbers as NUnit properties named
  `hero.<metric>` (see `HERO_EVIDENCE_SYSTEM.md`). An area nobody measured stays `MISSING` or
  `INSUFFICIENT`; it never passes by default.

**Every number here is provisional** unless it says otherwise. They are starting points to confirm
with Terry, and the checker prints them under "provisional numbers". The decided ones are Terry's
2026-12-17 numbers: Quest 3S at 72 FPS (required), 90 FPS (reported) and ray reach up to 1.15 m.

## 1. Onboarding

The player has something to do at once and meets each new idea safely before it is tested.

- [ ] First interaction within 20 s of control (`secondsToFirstInteraction` ≤ 20, provisional)
- [ ] No mechanic tested before it has been shown in a safe spot (`mechanicsTestedBeforeTaught` = 0)
- [ ] Nothing taught by text alone: every instruction also has a voice line, icon or demonstration
      (`textOnlyInstructions` = 0, provisional)

Unity category `<assetId>.Onboarding`. Requirement `gameplay.onboarding`.

## 2. Navigation

The map makes sense: you can always see where to go next, and the space fits how the player moves
("not just blocks and gaps").

- [ ] Every goal reachable from the start (`unreachableGoals` = 0)
- [ ] Corridors at least 1.2 m wide (`minCorridorWidthMeters` ≥ 1.2, provisional)
- [ ] No gap wider than the movement allows (`maxGapMeters` ≤ 3.0, provisional; set it from the
      level's own movement, for example zipline or jump range)
- [ ] No dead end without a reason to go there (`deadEndsWithoutReward` = 0, provisional)
- [ ] Critical path takes 5 to 15 minutes (`criticalPathMinutes`, provisional)
- [ ] A landmark is in view at least every 10 s along the critical path
      (`secondsWithoutLandmarkInView` ≤ 10, provisional)

Unity category `<assetId>.Navigation`. Requirement `geometry.navigation` (it checks the built space,
so it sits in the geometry stage).

## 3. Encounter variety

Different kinds of challenge, with room to breathe between them.

- [ ] At least three kinds of encounter, for example fight, traversal, puzzle (`encounterTypes` ≥ 3,
      provisional)
- [ ] At least two enemy types (`enemyArchetypes` ≥ 2, provisional)
- [ ] The same encounter never more than twice in a row (`maxSameEncounterInARow` ≤ 2, provisional)
- [ ] At least one quiet stretch between fights (`quietBeatsBetweenFights` ≥ 1, provisional)

Unity category `<assetId>.Encounters`. Requirement `gameplay.encounters`.

## 4. Recovery

Falling, dying or getting stuck costs little time and never traps the player.

- [ ] No state the player cannot get out of (`softlockStates` = 0)
- [ ] Falling off the map brings the player back (`fallsRecovered` = true)
- [ ] At most 90 s of progress lost on a failure (`maxSecondsLostOnFailure` ≤ 90, provisional)
- [ ] Back in play within 5 s (`respawnSeconds` ≤ 5, provisional)

Unity category `<assetId>.Recovery`. Requirement `gameplay.recovery`.

## 5. Replayability

A second run has something new or something to beat.

- [ ] At least two optional routes (`optionalRoutes` ≥ 2, provisional)
- [ ] At least one secret (`secrets` ≥ 1, provisional)
- [ ] At least one objective with a score or time to beat (`scoredObjectives` ≥ 1, provisional)

Unity category `<assetId>.Replay`. Requirement `gameplay.replay`.

## 6. Accessibility and comfort

Playable seated, with comfort options that work, and nothing a player can miss because they cannot
see a colour or hear a sound.

- [ ] Playable seated from start to end (`seatedPlayable` = true)
- [ ] Snap turn available (`snapTurnAvailable` = true)
- [ ] Comfort vignette available (`comfortVignetteAvailable` = true)
- [ ] The level never moves the player's view on its own (`forcedCameraMotion` = false)
- [ ] No signal by colour alone (`colorOnlySignals` = 0) or sound alone (`soundOnlySignals` = 0)
- [ ] Nothing to grab lower than 0.6 m (`minInteractableHeightMeters` ≥ 0.6, provisional)
- [ ] Pointed-at interactions within 1.15 m (`rayReachMeters` ≤ 1.15, Terry's 2026-12-17 number)

Unity category `<assetId>.Accessibility`. Requirement `gameplay.accessibility`.

## 7. Performance

Measured on a Quest 3S from raw per-frame timing, never from an FPS average.

- [ ] Holds 72 FPS at the worst view for at least 60 s (`performance.frame_timing_72`, required;
      p95, p99 and dropped-frame limits provisional)
- [ ] 90 FPS reported (`performance.frame_timing_90`, does not block)
- [ ] Worst view at most 250 draw calls and 1,000,000 triangles, from the Dec 11 Quest budget
      (`drawCalls`, `trianglesInView`, provisional)
- [ ] Loads in 15 s or less (`loadSeconds` ≤ 15, provisional)

Headset capture `baseline_72` (and `enhanced_90`) in the inbox's `quest/` folder.

## Sign-off on the headset

Tests and numbers never close a level by themselves. Terry decides on the headset:

- [ ] **Layout:** the map makes sense and you always know where to go next (`acceptance.layout_headset`)
- [ ] **Comfort:** comfortable to play through, seated and standing (`acceptance.comfort_headset`)
- [ ] **Replay:** worth playing again (`acceptance.replay_headset`)

Plus the start: Terry picks the layout to build from a top-down map with the critical path, landmarks,
checkpoints and optional routes marked (`concept.layout`, `concept.keeper`), and Unity captures in
game lighting of the entrance, each landmark, the critical-path overview and the darkest area
(`appearance.unity_captures`).

## What gameplay integration adds

The checklist only reads numbers; the Unity side has to produce them. For each area, a PlayMode test
in category `<assetId>.<Area>` that plays or inspects the level and writes its numbers as NUnit
properties, for example `Property("hero.unreachableGoals", 0)`. Areas that need a person
(navigation feel, encounter pacing) can be measured in a scripted playtest and still need Terry's
headset verdict.
