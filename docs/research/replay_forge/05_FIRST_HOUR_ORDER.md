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

**Recommended, and it adds nothing to the save.** When a beat arrives, check whether the game already shows it was done.
PR 119 does this for the city job (`ReconcileCityJob`). Extend it:

1. Land PR 119's changes to these two files.
2. **Holster:** done if the save already has the `FIRST_HOLSTER` flag.
3. **Keepsake:** done if it was already grabbed on this visit to the ship.
4. **Relay:** done up to whatever stage the city's relay is at. A repaired relay counts as scanned.
5. **Reward:** done if the save already has the city-done flag.

In the model every order of actions can then finish without leaving or redoing anything. The ship's own repair job is never counted as
the city repair. **It also frees players who are already stuck:** all 20 different stuck saves the model can reach on `main` can finish.

The cost is that a player who already did something is not taught it again.

An earlier version of this page proposed remembering early actions in a new saved record. That also works, but it touches saves for no gain.

A ready patch for points 2 to 5 is in `docs/handoffs/for_gpt/patches/`.

## Seeing the changed ship

- On `main` the "changed ship" moment can be sent before the tutorial is ready for it, and is then lost until the app restarts.
  PR 119 fixes that.
- With PR 119 it completes about a quarter of a second after the player gets home, **whether or not they looked**. The change is a 0.3 m plate on
  the outside of the hull, about 20 m from where they arrive. Consider waiting until they look at it, or putting it in view.

## Limits

- The model covers order only. It ignores timing, distances, hints and whether each object works.
- One more problem on `main` is outside it: quitting in the city can lose the "flew out" fact. PR 119 has code for it.
- It assumes the ship job saves its progress and the city job does not, as the authoring code has it. If the city job gets the same
  one-time saving, its repair and reward could also become once per save, which makes those stalls permanent.
