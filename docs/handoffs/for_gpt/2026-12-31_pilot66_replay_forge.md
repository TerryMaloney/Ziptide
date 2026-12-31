# Handoff for GPT: Pilot 66, Replay Forge (cloud Claude, 2026-12-31)

**Where:** draft PR from `claude/beautiful-edison-rn88cj`, off `main` `cceb567`. Unmerged. **Read first:**
`docs/research/replay_forge/README.md`, then `01_FAMILY_SAVES.md`.
**Verified:** offline Python only. No Unity compile, bake, headset or human test.

## 1. Read-only save check on the PC (do this first)

GitHub and the PC are different snapshots. Report what you find; change nothing. **Never open, copy or delete a real
`profile.json`.**

1. In each worktree, record the branch, commit and dirty files:
   ```bash
   git status --short --branch
   ```
2. Look for the slot store that is on no GitHub branch, including in untracked files:
   ```bash
   git grep -n --untracked -E "SaveSlots|SaveSlot|ProfileSlot|FamilySlot"
   ```
3. Say which `SaveSystem.cs` the PC has. `main` is `fde6024e`; the Practice version is `173d96d5`:
   ```bash
   git hash-object Ziptide/Assets/Ziptide/Gameplay/Runtime/Persistence/SaveSystem.cs
   ```
4. By reading only: is draft #119 in the build Terry plays? Which install script was used? `install_latest.ps1` uninstalls first and wipes saves.
5. If a slot store exists, answer from its code:
   - Can New Game write to an occupied slot?
   - Can a save reach a slot with a different `playerId`?
   - Does a corrupt main ever become the backup?
   - Is "unreadable" handled apart from "missing"?
   - Is a guest ever written?
   - Is slot 0 today's `profile.json`?

**Later, only if Terry approves a test:** call `SaveFileStore` directly on invented players "A" and "B" in a new
temporary folder. Do not enter Play Mode with real data: `RecoverySaveFileBackup` removes the real save and keeps the only copy in memory.
On a headset, use a separate test app id. Expected on `main`: after New Game B plus one more save, neither file holds A.
The open question is which `File.Replace` path a Quest build takes.

## 1b. Four Level 1 checks in the editor (added later on 2026-12-31)

Read `docs/research/replay_forge/04_LEVEL1_WALK.md`. In a fresh ToxicCity bake, report yes or no; fix nothing yet:

1. Ride `__FIRST_HOUR_JOB_ZIPLINE` and watch the rig's Y. Does it go below the plaza floor? `FH_USE_JOB_ZIPLINE` is required.
2. Walk the bridge from Dispatch to CanalRow. Can you reach the relay room's door without going back?
3. Stand at the relay. Is `ElevatedWalkway_Plaza_CanalRow` inside the room?
4. At the flats, can a seated player get artifact half B? On paper it floats 2.6 m above the mud, away from its cage.

## 1c. First-hour order trap (added later on 2026-12-31)

Read `docs/research/replay_forge/05_FIRST_HOUR_ORDER.md`. PR 119 is yours and already fixes two of these; three remain.

1. Reproduce: New Game, walk to the ship's rack, holster a tool **before** looking at RILL. Then play the opening in order.
   Expected if the model is right: `FIRST_HOUR_BEAT` logs stop, with `next=FH_HOLSTER_FIRST_ITEM`.
2. Candidate fix: read state the game already has when each beat arrives, as your `ReconcileCityJob` does. **No new save record.**
   Terry left this choice to cloud Claude on 2026-12-31. Building it is still yours to schedule.
3. Whatever the fix, keep the trap test: the ship's own repair job must never count as the city repair.

## 1d. Comfort checks (added later on 2026-12-31)

Read `docs/research/replay_forge/06_COMFORT_CHECKS.md`. Look only, except where Terry has decided.

1. **Turning.** Pick Standard at the console, then push the turn stick. Expected if the reading is right: smooth turning, and the log
   says `TURN_MODE ... snapEnabled=false`. The console sets snap 30°.
   **Terry decided on 2026-12-31: smooth is the norm; a player who gets motion sick changes the setting.** Never default to snap.
   Candidate: Standard smooth 75, Bold smooth 120, Cozy snap 45 as an opt-in, with the 0.1 s check serving the chosen preset.
   `ComfortSettingsTests` and `COMFORT_AND_ACCESSIBILITY.md` change with it.
2. **Do not remove the spare smooth-turn component on its own.** Until the 0.1 s check serves the preset, that would leave Cozy and Standard
   with no stick turning, on paper.
   Also pick Cozy on the ship and time the city zipline. Expected: up to 8 m/s, not Cozy's 5.5.
3. **Acid.** Walk the lit bridge from the relay to Dispatch. Count the `PLAYER_STUN` lines: about 40 are expected.
   Do not repeat this if flashing lights affect you.
4. **Boot setup.** In `ScenePatcherBoot.cs:49`, log the whole exception instead of its message, to find the line that fails.

## 2. The one Unity experiment, when Terry sequences it: `PullBench`

Sandbox scene only. Spec and thresholds: `README.md`. Tuning to copy from `TUNING` in `tools/replay_forge/pull.py`.
A C# port can be checked against `docs/production/replay_forge/results/pull_vectors.json` (24 sweep and 45 targeting examples).

- Compare ray and cone, both reading the target 0.1 s before the press.
- One claim per prop. Refuse a full hand, an owned prop or a blocked path. Sweep the prop's radius every step. On a block or cancel, it falls where it is.
- Watch the 2.5 m force grab (`PlayerRigPersistence.cs:500`) and Magnet Palm (`AugmentController.cs:217`).
- Do not add saves, scores, rewards, a first-hour beat or a player-moving effect.

## 3. Editor look at the 16 layout candidates (advisory)

`docs/production/replay_forge/results/LAYOUT_CANDIDATES.md`, with coordinates in the `.json` beside it. Look first at
`W001-CONN-Plaza-CanalRow-X-RelayVault`: on paper a raised walkway, 2 to 3 m up, runs into the relay room.
Four more have railings inside a footprint. Check the current bake: the committed `ToxicCity.unity` predates the spec's connections.

## Do not

Merge, migrate saves, wire this into CI, or edit worldspecs from these predictions.

## Waiting on Terry

Save-lane approval, comfort per device or per slot, the age question, and go-ahead for `PullBench`.

## Report back

`docs/handoffs/for_cloud_claude/<date>_pilot66_reply.md`: the answers to section 1, and real or false alarm per candidate id.

## RILL's teaching lines (added 2026-12-31)

Evidence: `docs/research/replay_forge/07_HINTS.md`. Use the approved wording in `patches/rill_hints_and_keepsake.patch`, not this table.

| Line in `RillLineAuthor.cs` | Suggested wording |
|---|---|
| `TUT_GRAB_BUNK_OBJECT` | "That orange box is yours. Reach out and take it — properly, with your hand." |
| `TUT_HOLSTER_ITEM` | "Take a tool from the rack and put it on your hip. Anything holstered comes with us." |
| `TUT_PUNCH_IT` | "Destination is set. If the coupler is green — punch it." |
| `TUT_SHOOT_PRACTICE` | "There is a practice target back where we came in. Better there than somewhere it matters." |

- `TUT_SCAN_FAULT` needs timing, not words: hold it until the relay is within 30 m.
- Keepsake: `FirstHourSurfaceAuthor.cs` searches for `Bunk`; the object is `Landmark_Bunk`. Fixing only the name puts the keepsake at 2.59 m.
- Nothing sets `FIRST_DRONE_DOWN`, `FIRST_ZIPTIDE_RIDDEN` or `VEX_NOTICED`, so five written lines never play.

## Tutorial stall: patch ready (added 2026-12-31)

`patches/first_hour_already_done.patch` applies on top of PR 119. Notes and checks: `patches/README.md`. Terry approved it on
2026-12-31.

Terry also approved `comfort_turning.patch` and `rill_hints_and_keepsake.patch` that day. The second one's lines replace the
suggested wording above.
