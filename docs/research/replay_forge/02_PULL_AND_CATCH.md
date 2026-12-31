# Pull and catch: two ways to aim, same everything else

`tools/replay_forge/pull.py`: 72 steps a second, 14 situations, 200 seeds each, both methods on identical seeds.
**The players are invented**: hand shake, bias and timing are assumptions. Only the small player's reach is sourced (RF1).

- **Ray:** the first thing a thin ray hits when the trigger is pressed.
- **Cone:** the nearest visible prop within 5 degrees, chosen 0.1 s *before* the press.

## Results

"Got it" counts only props with a clear path to the hand, within 12 seconds.

| Situation | Got it, ray / cone % | Median s, ray / cone | Wrong first pick, ray / cone % | Missed catches per 100, ray / cone |
|---|---|---|---|---|
| Standing | 72 / 100 | 2.3 / 1.1 | 0 / 0 | 4 / 12 |
| Seated | 68 / 100 | 2.5 / 1.1 | 0 / 0.5 | 6 / 16 |
| Short reach (small player) | 29 / 100 | 6.7 / 1.4 | 0 / 0.5 | 9 / 29 |
| Hand shake x3 | 8 / 100 | 5.1 / 1.1 | 0.5 / 2.5 | 2 / 13 |
| Crossing objects | 76 / 100 | 2.6 / 1.1 | 1.5 / 0.5 | 5 / 9 |
| Walls | 78 / 100 | 2.7 / 1.1 | 0 / 1.5 | 5 / 8 |
| Closing shutter | 34 / 100 | 1.5 / 1.1 | 0 / 0 | 3 / 10 |
| Full hands | 59 / 99 | 3.7 / 1.9 | 0 / 0 | 3 / 12 |
| Cancelled mid-pull | 70 / 100 | 2.6 / 1.8 | 0 / 1 | 2 / 5 |
| First catch dropped on purpose | 73 / 100 | 3.0 / 2.5 | 0 / 0.5 | 37 / 101 |
| Moving carrier | 69 / 100 | 2.3 / 1.1 | 0 / 0 | 4 / 13 |
| Neighbours owned by an actor | 70 / 100 | 2.3 / 1.1 | 0 / 0 | 5 / 13 |
| Both hands want the same prop | 70 / 100 | 2.1 / 1.1 | 0 / 0 | 4 / 13 |
| Target owned by an actor | never moved | - | 0 / 0.5 | 0 / 0 |

The cone misses more catches because it reaches the catch far more often. The floor fallback works: dropped props are pulled again.

## How far to trust that

**The 100% is a ceiling in the model, not a forecast.** The invented aim error nearly always fits inside 5 degrees. What the sweeps show:

- **It depends on shaky hands.** At half the assumed shake the ray also gets 98%, only slower (1.7 s against 1.1 s).
- **Reading before the press does much of the work.** It takes the ray from 70% to 96%. It also removes the cone's 5% wrong first picks.
- **Stickiness showed no benefit.** Turning it off changed nothing that matters. Leave it out of the first build.

## Where it fails

| Failure | Evidence | What to do |
|---|---|---|
| **Crowded shelves.** The cone takes the wrong prop first 37% of the time when props are 9 to 14 cm apart and the player ignores the highlight; the ray, 3%. | `packed_shelf` sweep | Space pullable props at least 20 cm apart |
| **Grabbing a neighbour.** If an actor's prop is skipped, the cone pulls the one next to it in 21% of trials. | `owned_target` sweep | An owned prop blocks the choice and shows "not yours" (now the default; 0% first try) |
| **Visible but unreachable.** 1% to 16% of visible props have no clear path; 22% on the tightest shelf. | `seenButNoPath` | Do not highlight them, and show why |
| **Small player misses catches:** 30 per 100 with a tap. | catch sweep | Accept a hold too: 3 per 100, and 0 with a 0.6 s hover |
| **Your own dropped prop competes.** Two runs timed out after an emptied hand's prop landed underfoot. | `full_hands/135`, `/159` | Watch for it on the bench |

## Safety rules, checked every frame

Never enters a solid, takes an owned prop, exists twice, or moves the player. There were 0 breaks in 5,600 trials.
Each rule was then removed on purpose, and the checker caught all six. The wall rule is the hardest to trip: 15 of 120 seeds.

## In the way in Unity today

- `PlayerRigPersistence.cs:500` already gives a 2.5 m force grab that snaps to the hand. The pull must start beyond it or replace it on the bench.
- `AugmentController.TickMagnet` (`:217`) drags loose items with no wall or ownership check. Keep Magnet Palm off on the bench.
- Collectibles collect when *selected*, so the pull must not select until the catch.

## Only people can answer

1. Does the catch feel earned or automatic? Compare 0.15, 0.35 and 0.60 s hover.
2. How much do real hands shake here, seated and standing? Log aim angle only, no names. This replaces the biggest guess.
3. Do people notice the highlight without being told?
4. Is wrist flick or trigger alone easier for small hands? The model has no flick.
5. Do they ask to go again, unprompted?
6. Any discomfort from props flying at the face? Aim the arc at the hand, below eye line.
