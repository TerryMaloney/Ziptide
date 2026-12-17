# Level quality checklist

A reusable checklist for any Ziptide level or map, from a first blockout to a level Terry signs off
on the headset. It covers twelve areas: onboarding, navigation, interaction recovery, encounter
variety, material production, crafting, optional branches, campaign continuity, replayability,
accessibility, performance and the headset sign-off.

Use it two ways:

- **By hand**, at a review or a playtest: go down the boxes below.
- **As evidence**, with the hero evidence checker:
  `python3 tools/hero_evidence_gate.py new --template level --asset-id <id> --display-name "<name>"`
  makes a manifest (`hero_templates/level.template.json`) with one requirement per area. An area
  nobody measured stays `MISSING` or `INSUFFICIENT`; it never passes by default.

Sections 2 to 9 are the **reusable level evidence requirements**. Their checks live in one file,
`forge_level_evidence.json`, and both producers are judged by it:

- **Game Forge V2** (GPT's local level framework) writes a `ziptide.forge_route_report/1` file per
  route card per run. `FORGE_V2_EVIDENCE_CONTRACT.md` is the contract.
- **Unity PlayMode tests** in category `<assetId>.<Area>`, with the numbers as NUnit properties
  named `hero.<metric>` (see `HERO_EVIDENCE_SYSTEM.md`).

If a number below and `forge_level_evidence.json` ever disagree, the JSON is what the checker uses;
fix this page. Changing a number there makes earlier level evidence stale, on purpose.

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

The map makes sense: you can always tell where to go next, every goal can be reached, and the space
fits how the player moves ("not just blocks and gaps").

- [ ] Every goal reachable from the start (`unreachableGoals` = 0)
- [ ] Corridors at least 1.2 m wide (`minCorridorWidthMeters` ≥ 1.2, provisional)
- [ ] No gap wider than the movement allows (`maxGapMeters` ≤ 3.0, provisional; set it from the
      level's own movement, for example zipline or jump range)
- [ ] No dead end without a reason to go there (`deadEndsWithoutReward` = 0, provisional)
- [ ] Critical path takes 5 to 15 minutes (`criticalPathMinutes`, provisional)
- [ ] A landmark is in view at least every 10 s along the critical path
      (`secondsWithoutLandmarkInView` ≤ 10, provisional)
- [ ] Never more than 30 s without a cue to the next objective (`maxSecondsWithoutObjectiveCue` ≤ 30,
      provisional)

Area `navigation`, requirement `geometry.navigation` (it checks the built space, so it sits in the
geometry stage). Unity category `<assetId>.Navigation`.

## 3. Interaction recovery

Falling, dying, dropping a key item or fumbling an interaction costs little time and never traps
the player.

- [ ] No state the player cannot get out of (`softlockStates` = 0)
- [ ] Falling off the map brings the player back (`fallsRecovered` = true; 1 is not true)
- [ ] A key item dropped, thrown or lost can always be got back (`criticalItemsUnrecoverable` = 0)
- [ ] Every interaction answers: a sound, a haptic, a visible change (`interactionsWithoutFeedback` = 0,
      provisional)
- [ ] At most 90 s of progress lost on a failure (`maxSecondsLostOnFailure` ≤ 90, provisional)
- [ ] Back in play within 5 s (`respawnSeconds` ≤ 5, provisional)

Area `interaction_recovery`, requirement `gameplay.recovery`. Unity category `<assetId>.Recovery`.

## 4. Encounter variety

Different kinds of challenge, every attack readable, with room to breathe between them.

- [ ] At least three kinds of encounter, for example fight, traversal, puzzle (`encounterTypes` ≥ 3,
      provisional)
- [ ] At least two enemy types (`enemyArchetypes` ≥ 2, provisional)
- [ ] The same encounter never more than twice in a row (`maxSameEncounterInARow` ≤ 2, provisional)
- [ ] At least one quiet stretch between fights (`quietBeatsBetweenFights` ≥ 1, provisional)
- [ ] Every attack is telegraphed before it lands (`untelegraphedAttacks` = 0, provisional)

Area `encounter_variety`, requirement `gameplay.encounters`. Unity category `<assetId>.Encounters`.

## 5. Material production

The route provides the materials its crafting and building need, and the player sees them being
made.

- [ ] At least two kinds of material on the route (`materialTypesAvailable` ≥ 2, provisional)
- [ ] Every material source can be reached (`unreachableMaterialSources` = 0)
- [ ] Enough material for every craft the route requires (`materialShortfallForRequiredCrafts` = 0)
- [ ] First material within 2 minutes (`secondsToFirstMaterial` ≤ 120, provisional)
- [ ] Every production step shows or sounds that it worked (`productionStepsWithoutFeedback` = 0,
      provisional)

Area `material_production`, requirement `gameplay.material_production`. Unity category
`<assetId>.MaterialProduction`.

## 6. Crafting

Every craft the route requires can be made, is taught before it is needed, and is used.

- [ ] Every required recipe can be crafted here (`uncraftableRequiredRecipes` = 0)
- [ ] No recipe required before it is taught (`recipesRequiredBeforeTaught` = 0)
- [ ] Everything craftable has a use (`craftedItemsWithNoUse` = 0, provisional)
- [ ] No craft takes longer than 20 s (`maxCraftSeconds` ≤ 20, provisional)
- [ ] Every crafting step answers the player (`craftingStepsWithoutFeedback` = 0, provisional)

Area `crafting`, requirement `gameplay.crafting`. Unity category `<assetId>.Crafting`.

## 7. Optional branches

Side routes exist, reward the detour, and never trap the player or block the main route.

- [ ] At least two optional routes (`optionalRoutes` ≥ 2, provisional)
- [ ] At least one secret (`secrets` ≥ 1, provisional)
- [ ] Every optional branch has a reward (`optionalBranchesWithoutReward` = 0, provisional)
- [ ] No optional branch can trap the player (`optionalBranchesThatSoftlock` = 0)
- [ ] No optional branch blocks the critical path (`branchesBlockingCriticalPath` = 0)

Area `optional_branches`, requirement `gameplay.optional_branches`. Unity category
`<assetId>.OptionalBranches`. (Optional routes and secrets moved here from replayability.)

## 8. Campaign continuity

What the player carries in and earns here survives travel, saving and the next world. Only a
scripted playtest counts: a person cannot check save data by looking.

- [ ] What the player carried in arrives intact (`carriedStateRestored` = true)
- [ ] No holstered item lost on travel (`holsteredItemsLostOnTravel` = 0; locked contract 3)
- [ ] No progress flag lost on a reload (`progressFlagsLostOnReload` = 0)
- [ ] Nothing the level assumes on entry is missing (`entryAssumptionsUnmet` = 0)
- [ ] Story beats happen in order (`storyBeatsOutOfOrder` = 0)
- [ ] Every exit leads to a world that exists (`exitsToUndefinedWorld` = 0)

Area `campaign_continuity`, requirement `gameplay.campaign_continuity`. Unity category
`<assetId>.CampaignContinuity`.

## 9. Replayability

A second run has something to beat or something different.

- [ ] At least one objective with a score or time to beat (`scoredObjectives` ≥ 1, provisional)
- [ ] At least two things that change between runs, for example enemy mix or item placement
      (`variationSources` ≥ 2, provisional)
- [ ] The best result is kept (`bestResultRecorded` = true, provisional)

Area `replayability`, requirement `gameplay.replay`. Unity category `<assetId>.Replay`.

## 10. Accessibility and comfort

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

## 11. Performance

Measured on a Quest 3S from raw per-frame timing, never from an FPS average.

- [ ] Holds 72 FPS at the worst view for at least 60 s (`performance.frame_timing_72`, required;
      p95, p99 and dropped-frame limits provisional)
- [ ] 90 FPS reported (`performance.frame_timing_90`, does not block)
- [ ] Worst view at most 250 draw calls and 1,000,000 triangles, from the Dec 11 Quest budget
      (`drawCalls`, `trianglesInView`, provisional)
- [ ] Loads in 15 s or less (`loadSeconds` ≤ 15, provisional)

Headset capture `baseline_72` (and `enhanced_90`) in the inbox's `quest/` folder.

## 12. Sign-off on the headset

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
properties, for example `Property("hero.unreachableGoals", 0)`. For sections 2 to 9, Game Forge V2
can produce the same numbers instead (`FORGE_V2_EVIDENCE_CONTRACT.md`). Areas that need a person
(navigation feel, encounter pacing) can be measured in a scripted or logged human playtest and
still need Terry's headset verdict.
