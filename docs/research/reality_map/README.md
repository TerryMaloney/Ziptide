# Reality map: what is real, and what only looks finished

Read from the files on `claude/beautiful-edison-rn88cj` (game code and scenes as on `main` when the branch was cut).
Nothing was run in Unity or on a headset. Every row below was found by a tool and then read by hand.

## The short version

Most of the game is wired: 199 of the 203 component types in the game code get created somewhere. The gaps are mostly in content.
The one that matters most: **the story stops after the ninth world.**

| # | Looks finished | What happens | Size of fix |
|---|---|---|---|
| 1 | Worlds 10, 11 and 12 are built, with jobs and RILL lines | The ship's helm shows 12 rows and has 17 destinations, sorted by name. Tidal Array and The Hum fall off the end on every ship, and world 12 stays locked behind them | Small |
| 2 | Jobs say "Repair the fuel rig", "Restart turbine one", "Tune resonator bank" | 15 steps in 9 worlds finish when you walk up to the spot. In 7 of 13 worlds the whole job is walking | Medium |
| 3 | You earn 13 kinds of resource | Only credits can be spent, and only on one 40-credit mining rig per world | Design choice |
| 4 | Five arenas, a match board and three special guns | No door leads there. The arenas link only to each other, so only the developer warp board gets you in | Small |
| 5 | The ship's weapon drum stores your arsenal | Only the two starter weapons are ever marked as owned. Nothing you find is added | Small |
| 6 | Separate volume levels for music, ambience and more | They work, but no menu changes them | Small |
| 7 | Worlds 2 to 12 have a "Leave" door | It leads to the grab-cube test room. Toxic City had the same fault and was fixed; these were not. The field menu does get you home | Small |

## Partly built

- **Crafting.** Recipes, machines and a production graph exist and have tests. Nothing in the game calls them.
- **Hand mining.** Harvest nodes exist in code. None are placed. The automatic mining rigs do work.
- **Plant breeding.** Growing, watering and harvesting work. Crossing two plants is never called.
- **Harder enemies in later worlds.** Extra health is applied. Extra damage is calculated but never used.
- **Online play.** The code to send shots, hits, scores and walls is never called, so a match would not be shared.
- **Tide Pike.** The recipe puts it in the Chitinwall arena, but the saved arena file predates that and has no pike.
  `docs/TERRY_RUNBOOK.md` already lists the re-bake.
- **Job types.** "Deliver to a socket" and "shoot targets" work in code. No job uses them.
- **Sound.** One music file for the whole game. Everything else is generated in code. None of the 159 RILL and Cal lines has a voice clip.

## Not a fault

- 31 of the 159 spoken lines can't play yet. 26 belong to chapters 3 to 12, which aren't built. The other 5 wait on a flag that nothing
  sets: the first drone down (`FIRST_DRONE_DOWN`), the first Ziptide ride (`FIRST_ZIPTIDE_RIDDEN`, 2 lines) and "who is Vex?"
  (`VEX_NOTICED`, 2 lines).
  An earlier version of this page said 71 lines. That counted an old committed copy; the build writes 159.
- `DevMenu` is retired on purpose. `InventoryPersistence` and `JobCollectible` were replaced by newer code. The old
  `ShipArmouryRuntime` barrier is unused, but the ship's exit button uses its check and that works.
- Conveyor belts looked suspicious (`PlaceBeltFromHand` is never called). A newer method does the job. Belts work.

## Limits

- **Side door to 10, 11 and 12.** The strategy table in the Sandbox lab can launch a mission in any of them, even while they're
  locked. A player who found it could finish the story that way.
- "Reachable" assumes every job can be finished once you arrive. It doesn't check walking routes or fights.
- The tracer matches names generously. It can miss unused code; what it lists still has to be read. 81 methods are listed in the
  results file, and most are harmless helpers.
- The bake adds a flight scene and a cave that aren't committed. The flight scene takes the last helm row on some ships, but the
  same story worlds still drop off.
- The Golden test build only includes W000 and Toxic City, so it isn't affected by row 1.

## Rerun

```bash
python3 tools/reality_map_check.py selftest
```

```bash
python3 tools/reality_map_check.py travel
```

`run` rebuilds `docs/production/reality_map/results/reality_map.json`; `verify` shows what changed since. After a fix to row 1, `travel`
should list worlds 10 to 12, and `test_story_stops_after_w009_and_a_story_only_helm_fixes_it` should fail and be updated.
Advisory only, not in CI.
