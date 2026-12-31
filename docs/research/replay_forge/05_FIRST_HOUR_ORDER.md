# First hour: what happens if the player does things out of order

2026-12-31. A model of the code on `main` `cceb567` and on PR 119 (`gpt/pilot-checks-1212`, `983dc24c`). **Not run in Unity.**
Nothing was changed. Numbers: `docs/production/replay_forge/results/first_hour.json`.

## The problem

The tutorial has 22 beats in one fixed line. If an action happens before its beat, the tutorial ignores it. That is fine for things
that can be done again, such as shooting. Some actions only report **once**, so doing them early loses them.

**What a stall costs:** RILL's later teaching lines and the tutorial's completion flags. The job, travel and saves still work.

| Done early | Can it be done again? | `main` | PR 119 |
|---|---|---|---|
| Holster a tool | **Never, on that save** (`FirstHourHolsterSignal.cs`) | tutorial can never finish | same |
| Grab the bunk keepsake | After leaving the ship and returning | stalls | same |
| Open or repair the relay before scanning it | After leaving the city and returning | stalls | same |
| Finish the job before riding the zipline | After leaving, returning and redoing the job | stalls | same |
| Accept the job before the arrival look | After leaving and returning | stalls | **fixed** |
| Watch the creature early | After leaving and returning | stalls | **fixed** |

The holster case needs one action: a tool from the ship's rack goes in a holster before the player has looked at RILL.
Curious children are likely to do that, but how often is a guess until someone watches.

A player who does the opening properly and then follows only the city job's objective board stalls at the scan. The board asks for the
repair but never for a scan. RILL does hint at the scan, once, after a wait.

## What would fix it, in the model

1. Land PR 119's changes to these two files.
2. Remember one-shot actions that come early, and credit them when their beat arrives. `JobRuntime` already does this for repairs.
3. Remember them **only in their own world**. The ship's gate-coupler job sends the same signals as the city job. Remembering
   everything credited the ship's job as the city reward.
4. Count an already repaired relay as scanned, since a repaired machine cannot be scanned.

With all four, every order of actions can finish without leaving and redoing anything. Any three leave a stall or a false credit.

**Needs Terry's yes:** step 2 must survive quitting, so it adds a small record to the save. Step 4 skips a lesson for players who
already did the repair. Saves already stuck by an early holster can be spotted by the `FIRST_HOLSTER` flag without the beat's own flag.

## Limits

- The model covers order only. It ignores timing, distances, hints and whether each object works.
- Two more problems on `main` are outside it: the ship payoff can report too early, and quitting in the city can lose the "flew out" fact.
  PR 119 has code for both.
- It assumes the ship job saves its progress and the city job does not, as the authoring code has it. If the city job gets the same
  one-time saving, its repair and reward could also become once per save, which makes those stalls permanent.
