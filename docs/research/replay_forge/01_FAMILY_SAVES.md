# Family saves: what can be lost today

Traced at `main` `cceb567`. The model is `tools/replay_forge/saves.py`: in memory, synthetic, no file access.
**Nothing in the live save path was changed, and no migration is proposed.**

## Branch drift first

- `SaveSlots` (also `SaveSlot`, `ProfileSlot`, `FamilySlot`) is on **no GitHub branch and nowhere in history**. If it
  exists, it is only on the PC. GPT must check there before anyone writes a slot store.
- `SaveSystem.cs` has more than one live version. `main` holds blob `fde6024e`. `gpt/family-night-1212`,
  `claude/arena-multiplayer`, `claude/arena-coop` and `claude/gpt-wip-snapshot-20261219` hold `173d96d5`, which adds a
  `Practice` mode writing `cinder-practice.json`. It stays on until restart, so later progress that session goes there too.
- Draft #119 rebuilds the first-hour and RILL state for a new profile. `main` does not have it.

## The path

| Step | What happens | Where |
|---|---|---|
| New Game | Makes a fresh profile and saves it over `profile.json`, with no confirmation. The old file becomes `.bak`. | `HomeHubRuntime.cs:253`, `SaveSystem.cs:99` |
| Next autosave | Travel, pause or quit saves again. The `.bak` now holds the *new* player. | `TravelCoordinator.cs:201` |
| Continue | Loads whoever saved last, and never says who. | `HomeHubRuntime.cs:261` |
| Backup | One generation. `.tmp` is never read. | `SaveFileStore.cs:61-93` |
| Comfort | Device-level `PlayerPrefs`, so the next player inherits it. | `COMFORT_AND_ACCESSIBILITY.md` law 2 |
| Once-only events | `FirstHourDirector` reads finished beats once, at boot. | `FirstHourDirector.cs:81` |

## Test results

| Case | Today | Proposed design |
|---|---|---|
| New Game, then one autosave | **Previous player gone** | Kept |
| Wrong player presses Continue | **Given someone else's save** | Picks their own |
| Corrupt main, recover, save, corrupt again | **Gone**: the first bad main had replaced the good backup | Kept |
| Files unreadable for one boot, then two saves | **Gone**: unreadable is treated as empty | Refuses to save |
| Crash at every step of a save | 6 of 36 lose the player, all starting from a corrupt main | 0 of 34 |
| New player after a finished tutorial | **Inherits finished beats** (fixed in draft #119) | Clean |
| Roll back to the backup after a reward | Correct, when receipt and money share the file | Correct |
| Salvage cache over three scene loads | **Pays three times**: `_opened` is not saved (`SalvageCacheRuntime.cs:27`) | Pays once, with a receipt |
| Editor dies during a PlayMode save test | **Developer's save lost**: the copy is only in memory | Use a temporary folder |

2,000 seeded runs of random family life: today loses a player in **1,689**; the proposal in **0**. In one run (seed 1979)
the proposal stepped a player back further than the target, because two corruptions hit one save apart. That limit is
pinned by a test. The run mix is deliberately hostile, so 1,689 is not a real-world rate.

Also seen, not modelled: `tools/install_latest.ps1:73` always uninstalls first, which wipes saves. `quest_install.ps1` keeps them.

**Unknown:** which replace path a Quest build takes. The crash results cover three possibilities.

## Rules for the save lane (proposal)

1. One slot, one player id. A save for anyone else is refused.
2. New Game only fills an empty slot. If all four are full, play as a guest.
3. A corrupt main is set aside and never becomes the backup.
4. "Could not read" is not "empty": do not save, tell the player.
5. A guest is never written.

Removing rule 3 or 4 loses players in the fuzz. Rules 1 and 2 cover for each other: removing both loses 774 of 2,000.
`FAMILY_PROFILES.md` line 37 promises the backup gives one undo for a deleted slot. Today's backup lasts one autosave, so that needs a real undo.
