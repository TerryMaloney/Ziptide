# Comfort: turning, flashing acid, and a build step that fails quietly

2026-12-31. Read from `main` `cceb567` and from CI logs. **Not run in Unity or on a headset.** Nothing was changed.
Numbers: `docs/production/replay_forge/results/comfort.json` and the `acid` part of `walk.json`.

## 1. The comfort console's turning choice does nothing

| Preset | The console sets | What the stick does |
|---|---|---|
| Cozy | snap 45° | smooth, 75° a second |
| Standard (default) | snap 30° | smooth, 75° a second |
| Bold | smooth, 120° a second | smooth, 75° a second |

- **Why:** `TurnModeCore.ApplySmoothOnlyWhenReady` (`PlayerSafetyRuntime.cs:28`) runs every 0.1 s. It switches every snap component off
  and sets every smooth one to 75. It was added on purpose, for the Golden route and an input crash. It never reads the preset.
- **It fits the device notes.** In the 2026-08-01 pass, turning felt "just slightly too slow" (quoted at `PlayerSafetyRuntime.cs:21`).
  Snap turning has no speed.
- **It breaks a written promise.** `COMFORT_AND_ACCESSIBILITY.md:87` says the default install is snap turn, and bases the store
  comfort rating on it. Meta also advises making smooth turning opt-in (RF13).
- The existing tests pass because each half is tested alone. No test picks a preset and then lets the 0.1 s check run.

**Trap for whoever fixes it:** the saved rig has two smooth-turn components, and the build contract asks for one. Removing the spare on
its own would leave Cozy and Standard with **no stick turning at all**, because the preset switches the last smooth one off while the
0.1 s check keeps snap off.

**Decision (Terry, 2026-12-31): smooth turning is the norm.** Most players do not get motion sick, so the gentle setting is not the default.
A player who needs it changes the setting. So the setting has to work, and today it does not.

**Candidate:** Standard (default) smooth at 75, as now. Bold smooth at 120. Cozy keeps snap 45° for players who choose it.
The 0.1 s check keeps guarding unready input, but serves the chosen preset. In the model this works on every version of the rig.
Whether Cozy should snap, or only turn more slowly, is worth one headset try.

**Ready patch:** `docs/handoffs/for_gpt/patches/comfort_turning.patch`. Its notes name a second trap in the build contract.

**What this costs:** `COMFORT_AND_ACCESSIBILITY.md:87` uses default snap turning to argue for a "Moderate" store rating. That argument needs
rewriting, and the rating may change.

### The other settings on the console

| Setting | Does the preset reach it? |
|---|---|
| Vignette, slide | yes |
| Zipline top speed (Cozy 5.5 m/s) | only on ziplines in the scene where the preset is picked. The console is on the ship, so the city zipline keeps its default of 8 m/s |
| Flight roll off, slower flight turning, lower flight boost (Cozy) | **no.** Nothing in the game reads these |
| Seated mode (+0.35 m), planned in the same document | not built |

For the zipline, the method that would fix it exists (`ComfortConsoleRuntime.ApplyCurrentToScene`), but nothing calls it.
So Cozy today means a stronger vignette and no slide boost. A player who gets sick easily is promised more than that.

## 2. The lit walk home goes through acid that flashes the whole view

`Acid_CanalRow` covers 16.8 m of the bridge from the relay back to Dispatch. That is the last lit leg of the job route, and the only
lit leg that crosses a hazard.

| Walking straight through, at 3 m/s | |
|---|---|
| Time | 16 s instead of 5.6 s |
| Full-view flashes | 40, up to 3 in one second |
| Dry way round | yes: 67 m over any solid ground, 184 m on streets and pads |

- **Why:** the acid renews a slow every 0.4 s, and every renewal restarts a flash that covers the view at 55%
  (`HazardZoneRuntime.cs:119`, `PlayerStunReceiver.cs:82`).
- **The project's own rule** forbids repeated flashes anywhere (`COMFORT_AND_ACCESSIBILITY.md:94-99`).
  The "flash intensity" option it asks for does not exist in the code.
- WCAG allows at most three flashes in one second (RF14). This is **at that limit, not over it**. The flash strength was not measured.
- Other sources add up: a drone hit while standing in acid adds its own flash.
- The acid does no damage. The spatial script does want the canal water to be a hazard, so the acid may be meant. The flashing is the problem.

**Candidate:** flash once on entering, then renew only the slow. Separately, decide whether the lit route should cross acid at all.

## 3. The boot scene's setup step fails quietly in CI

Every CI build of `main` checked (four, from 11 and 12 December) and this branch's build log the same line:
`[Ziptide] Boot: D2 patcher warning: Object reference not set to an instance of an object`

- `ScenePatcherBoot.cs:46-50` catches the error and carries on, so CI stays green. The step stops part-way, and the turn contract's
  success line (`TURN_CONTRACT_OK`) never appears.
- **Today's effect looks small.** The saved boot scene already holds most of what the step adds, and the belt adds the two safety scripts
  at runtime. The risk is later: any new change to that step may silently never reach the headset. The comment just below it describes
  that happening once before, with the player's height.
- **The exact line is unknown.** The log keeps only the message. Logging the whole exception would show it.
- Once that error is fixed, the turn contract would probably stop next with "expected exactly one smooth provider, found 2". See the trap above.

## Limits

This covers code order only. It assumes the turn input is ready and that nothing else drives these components.
Whether the flash feels harsh, and whether snap works on the headset, need a person.
