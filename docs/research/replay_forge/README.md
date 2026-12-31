# Pilot 66: the first thing they ask to play again

**One-page verdict.** Cloud Claude (Duet), 2026-12-31, studied at `main` `cceb567`. Research and offline Python
prototypes only. No Unity, no headset, no human players, no real saves, nothing merged, nothing in CI.

## Verdict

**Pull-and-catch is the right action to test first, but nothing here proves it is fun.** Build one small sandbox
bench before any route, boss or first-hour change. Fix the family-save loss before the family plays on one headset.

| Question | Answer | How sure |
|---|---|---|
| Can one action suit a small child, a teen and an adult? | Plausible. In the model all three get the prop, with a median of 1.0 to 1.3 s. | Prototype only; human test needed |
| Which targeting? | A small cone that is read just before the press. | Ranking holds in the model; its size depends on assumed hand shake |
| Does it support a repeatable challenge? | A 24-prop route lands at 59 to 81 s with an optional clock. | Prototype only; replay desire untested |
| Does it support an optional encounter? | Yes on logic: no softlock, no double reward, asleep during the relay. | All 77 states checked; feel untested |
| Are family saves safe? | **No.** New Game followed by one autosave erases the previous player. | Read in code, reproduced in a model; not run on a device |

## The one Unity experiment: `PullBench`, sandbox only

Six light props, one wall, one prop owned by an actor, seated and standing. Compare **ray** and **cone**, *both* reading
the target 0.1 s before the press. The same 0.55 s flight, catch by tap **or** hold, 0.35 s hover. No saves, score, reward or first-hour hook.

- **Why both read early:** in the model that change alone lifts the ray from 70% to 96%. Testing against a ray without
  it would make the cone look better than it is.
- **Keep going if**, over 20 pulls per person per method, wrong picks stay under 5%, nobody needs help after the first
  minute, and at least half ask for another go unprompted. These thresholds are proposals.
- **Stop if** people prefer walking over and grabbing, or catches feel automatic.

## Sourced, guessed, and measured in a prototype

**Sourced** (depth of each source is in [SOURCES.md](SOURCES.md); most were read only as search extracts):
- Pressing a button moves the aim. That caused 30% of selection errors in one VR study (RF4).
- A 7-year-old's forward grip reach averages 50.7 cm; 1 in 20 reach less than 46.2 cm (RF1, table read directly).
- Catching a moving thing on time is measurably harder at 7 to 9 (RF8).
- Valve's gloves use point, flick, catch, from where you stand (RF3).

**Hypotheses:** the catch, not the pull, is the satisfying part. Instant restart matters more than score. Competence
and choice drive replay (RF9). Near-misses should *not* be engineered: they raise frustration and the urge to continue (RF10).

**Prototype results** (synthetic players, details in [02](02_PULL_AND_CATCH.md)): zero broken safety rules in 5,600
trials. Six deliberately broken builds were all caught.

## Decisions for Terry

1. **Age.** Meta says children under 10 cannot use Quest (RF2). This brief targets a seven-year-old. That is a parent
   and store-policy decision; no test with a seven-year-old is planned here. Start with adults and teens.
2. **Save slots.** Approve the save-lane work, and choose: comfort per device (`COMFORT_AND_ACCESSIBILITY.md` law 2)
   or per slot (`FAMILY_PROFILES.md`). The two documents disagree.
3. **Slot number.** `FAMILY_PROFILES.md` keeps today's file as slot 0 with no migration. Draft #141 says migrate it to
   slot 1. Recommendation: slot 0, no migration.

## Found while checking the layout: the Level 1 walk

Three paper findings on the road to the relay, all needing an editor look: the required zipline may pull the player below
ground, the direct bridge may miss the relay room's door, and a raised walkway runs into that room.
See [04 Level 1 walk](04_LEVEL1_WALK.md).

## Found while checking the first hour: the order trap

Holstering a tool before the tutorial asks for it stalls the tutorial for the rest of that save, on `main` and on PR 119.
The game stays playable, but RILL stops teaching. A fix that adds nothing to the save works in the model,
and also frees saves that are already stuck. See [05 First hour order](05_FIRST_HOUR_ORDER.md).

## Found while checking the walk home: comfort

- The console's turning choice does nothing: all three presets give the same smooth turning, although the default promises snap turning.
  Terry's decision: smooth is the norm, and a player who gets motion sick picks the gentler setting.
  Cozy's flight limits are never read, and its zipline limit does not reach the city.
- The lit walk home crosses acid that flashes the whole view about 40 times.
- The boot scene's setup step fails quietly in CI.

All three are read from code and logs. See [06 Comfort checks](06_COMFORT_CHECKS.md).

**Hints.** Five of RILL's 15 teaching lines point at the wrong thing or play in the wrong place. See [07 Hints](07_HINTS.md).

## Read next

[01 Family saves](01_FAMILY_SAVES.md) · [02 Pull and catch](02_PULL_AND_CATCH.md) · [03 Route and vault](03_ROUTE_AND_VAULT.md) · [04 Level 1 walk](04_LEVEL1_WALK.md) · [05 First hour order](05_FIRST_HOUR_ORDER.md) · [06 Comfort checks](06_COMFORT_CHECKS.md) · [07 Hints](07_HINTS.md) ·
[Layout candidates](../../production/replay_forge/results/LAYOUT_CANDIDATES.md) · [Forge lessons](../../production/replay_forge/forge_lessons.json) ·
handoffs for [GPT](../../handoffs/for_gpt/2026-12-31_pilot66_replay_forge.md) and [PC Claude](../../handoffs/for_pc_claude/2026-12-31_pilot66_replay_forge.md)

## Rerun

```bash
python3 tools/replay_forge_check.py selftest
```
```bash
python3 tools/replay_forge_check.py verify
```
```bash
python3 tools/replay_forge_check.py run
```

`selftest` takes seconds, `run` about a minute on 4 cores. One trial: `python3 tools/replay_forge_check.py seed cone walls 7`.
