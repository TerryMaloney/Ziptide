# The salvage route and the Mimic Vault

Both reuse the pull code. Both wait until the bench shows the action is worth it.

## Salvage route (`route.py`)

24 props in three waves: a calm shelf (9), a closing shutter (8), crossing clutter (7). The player stands or sits still.
The first pull starts the clock. The clock is optional and can be switched off mid-run. Restart is one action from any state.
The best result lives in memory and dies with the session. No reward, no save, no ability required.

| Player | Median seconds | Finished inside 90 s |
|---|---|---|
| Small | 81 | 87% (100% untimed, longest 96 s) |
| Teen | 59 | 100% |
| Adult | 61 | 100% |

These use cone targeting and hold-to-catch, 30 runs each. Bin time (1.3 to 1.9 s) is assumed, and nobody pauses to
think, so real runs will be longer. A first version with 16 props was too short (41 to 56 s). With the ray, almost nobody finished: 1 run of 45.

1,000 random sessions had no lost prop, stuck state or unclean restart. Route props that leave the bay return after 3 s.
**Only route props do this**: a player's own item never teleports.

## Mimic Vault (`vault.py`)

Existing canon (`ENEMIES_ENCOUNTERS_AND_BOSSES.md:110`): a panel snaps shut, it skitters, and latches must be stunned in order. No new canon is added.
**One difference to approve:** here the latches are *pulled*. The taser can stay as the written way.

1. **Anticipation:** it shakes for 0.6 s, then scoots sideways or away. It never comes closer than it started (2.0 m).
2. **Counterplay:** it holds still for 2.6 s while the right latch twitches. Pull it.
3. **Recovery:** a wrong latch only makes it snap and scoot. Progress stays. After two wrong tries the right latch glows plainly.
4. **Leaving:** walk away at any time. It waits, and remembers its latches until the scene reloads.

| Player | Median seconds | Wrong latches per run | Opened |
|---|---|---|---|
| Small | 7 | 0.7 | 100% |
| Teen | 5 | 0.1 | 100% |
| Adult | 5 | 0.2 | 100% |

It is short: a surprise, not a boss fight. At a 0.6 s hold the small player is too late 1.4 times per run, so keep 2 s or more.
The chance of reading the twitch (70% to 90%) is assumed.

**Checked across all 77 reachable states:** the relay can always start and finish; the vault is asleep before and during
the relay and wakes only after; it can always be opened bare-handed and always be left; it pays once, whatever the replay or reload.
Pulling the loot through the closed door failed in all 450 runs. Four deliberately broken versions were each caught.

**Reward rule:** receipt and payment go in the same save, as `MissionRewards` does. Do not copy `SalvageCacheRuntime`, which pays again on every load.
