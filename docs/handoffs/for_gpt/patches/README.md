# Ready-to-apply patches for GPT

Written 2026-12-31. **Not applied, and not compiled in Unity.** Apply each on its own `gpt/` branch, then run Fast Preflight, the
EditMode tests and a headset check.

| Patch | Applies to | Approval |
|---|---|---|
| `helm_story_rows.patch` | `main` `cceb567` | Terry approved this change on 2026-12-31 |
| `first_hour_already_done.patch` | PR 119's branch, `983dc24c`. Land PR 119 first | **Not approved yet** |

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
