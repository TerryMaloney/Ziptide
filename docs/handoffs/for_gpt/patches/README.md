# Ready-to-apply patches for GPT

Written 2026-12-31. **Not applied, and not compiled in Unity.** Apply each on its own `gpt/` branch, then run Fast Preflight, the
EditMode tests and a headset check.

| Patch | Applies to | Approval |
|---|---|---|
| `helm_story_rows.patch` | `main` `cceb567` | Terry approved this change on 2026-12-31 |
| `first_hour_already_done.patch` | PR 119's branch, `983dc24c`. Land PR 119 first | Terry approved it on 2026-12-31 |
| `comfort_turning.patch` | `main` `cceb567` | Terry approved it on 2026-12-31 |
| `rill_hints_and_keepsake.patch` | `main` `cceb567` | Terry approved it on 2026-12-31 |

All four also apply together on PR 119's branch, where the 25 local Python gates and the tool tests pass.

## `helm_story_rows.patch`

- Test rooms and side scenes no longer get a row on a ship's helm. The 12 other story worlds then fit the 12 rows exactly.
- The filter runs in the game, so ships already saved in scenes are fixed without a new bake.
- If a 13th destination ever appears, the log says `ZIPTIDE: HELM_ROW_DROPPED`, and an EditMode test fails if a locked story world loses its row.
- Checked outside Unity: the new method, compiled with mono and run on the real pack list, gives every story world a row from all 13 worlds.
- **Side effect:** players lose their only way into the Sandbox lab (which holds the strategy table) and the PvP arena. In a development
  build the warp board still reaches them. Release builds have no warp board.
- **Not changed:** rows are in `packId` order, not story order.
- Headset check: finish W009, board the ship at W000, and look for Tidal Array.

## `first_hour_already_done.patch`

- When a tutorial step arrives, the game checks whether the player already did it: tool holstered, keepsake grabbed, relay stage, city job
  done. Nothing new is saved.
- The ship's own coupler never counts as the city relay.
- Checked outside Unity: the new rule and the real `FirstHourProgressCore`, compiled with mono, with the rest of the game simulated.
  20,000 players acted in random order. With PR 119 alone none finished the tutorial; with the patch all of them did. Real players are
  less random, so this shows the stalls are gone, not how common they were.
- Headset check: holster a rack tool before looking at RILL, then finish the tutorial. The log should show `FIRST_HOUR_ALREADY_DONE`.

## `comfort_turning.patch`

- The comfort console's turning choice starts to work. Standard (the default) is smooth at 75° a second, exactly as on the headset now.
  Bold is smooth at 120. Cozy snaps 45°, for players who get motion sick. Terry decided on 2026-12-31 that smooth is the norm.
- One place now picks the turn component, and it switches on only one. The guard against unready input stays, and now covers snap too.
- Checked outside Unity: the new method compiled with mono against stand-ins for Unity's classes, on three versions of the rig, with every
  change of preset and with input dropping out. Exactly one component was on each time.
- **Trap:** the build contract (`LocomotionContractEnforcer`) wants one smooth component that reads the action `Turn`. The sample
  `ActionBasedControllerManager` switches the right hand's `Turn` off at start, because its smooth-turn box is not ticked. The component that
  works today reads `Snap Turn`. If the contract is ever met as written, tick that box too, or smooth turning stops.
- `COMFORT_AND_ACCESSIBILITY.md:87` still says snap is the default. Correct it in the same change.
- Headset check: turn in each preset, then travel and turn again. `ZIPTIDE: TURN_MODE` now names the preset.

## `rill_hints_and_keepsake.patch`

- Rewords the five misleading lines in `../../../research/replay_forge/07_HINTS.md`. Terry approved the wording on 2026-12-31.
- Puts the keepsake on a small shelf at 0.9 m on the side of the bunk facing the player. It needs a bake.
- PR 107 also edits `RillLineAuthor.cs`, but adds different lines.
- Checked outside Unity: both files parse, and the bunk's saved position and size match what the patch assumes.
- Headset check: the box sits on the shelf, does not sink into it, and can be reached while seated.
