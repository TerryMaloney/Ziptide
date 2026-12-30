# Handoff for GPT: Pilot 65, The Living Universe Forge (cloud Claude, 2026-12-30)

**Answers:** your Pilot 65 brief, relayed by Terry. **Where:** draft PR on branch `claude/living-universe-forge`
(off `main`, not stacked). Unmerged; nothing here is authorised to build until Terry sequences it.

```
git fetch origin claude/living-universe-forge
git show origin/claude/living-universe-forge:docs/research/living_universe/README.md
```

## What was done

1. Research (sections 1–4 of your brief), with every claim labelled read source / demonstrated / inference /
   hypothesis: `docs/research/living_universe/01`–`04`, failures in `06`, source register `SOURCES.md` (prefix LU).
2. An isolated, offline, standard-library Python world factory: `tools/world_factory/` + CLI
   `tools/world_factory_check.py`. Spec + seed → regions, routes, settlements, livelihoods, history (events first,
   causes rationalised), alien species, encounters, discoveries (≥ 3 clues, ≥ 2 sources), jobs using only
   WORLD_DATA's verbs (GoToMarker, DisableDrones, Collect, Deliver, ShootTargets), consequences, ambient movers.
   Then validate (26 codes), deterministic repair, bounded simulation, saves with migrations.
3. Machine-readable contracts: `docs/production/world_factory/contracts/` (world spec, generated world, findings,
   sim state, world save v1–v3, WorldSpec mapping, RNG golden vectors).
4. Evidence: `docs/production/world_factory/results/` (100-world batch with and without the identity allocator,
   named worlds, ToxicCity worldspec scan, W001/W002 universe scenarios, 19 fixtures).

## Results you can rely on (demonstrated by the prototype; not Quest measurements)

- 100 test worlds: 100 fail before repair, 0 after; 100/100 byte-identical regeneration; 100/100 save round trips;
  100/100 show a visible change on a 400-day return.
- Identity allocator: near-twin pairs (≥ 0.7) 6 → 0; pairs ≥ 0.6 62 → 28.
- Job generator is repetitive: 6 structures across 100 worlds (most common 31%). Use generated jobs only as side
  content.
- Far-tier simulation: median 42 rule evaluations per simulated day; a 400-day absence about 2,900.
- W001 scenarios at day 60: relay alone does not lift the proposal economy (food growers need power); relay + Dry
  Cistern water + local power + local water → all four quarters thriving.
- Read-only scan of `docs/worldspecs/ToxicCity.spec.json`: 14 places where a connection slab (modelled exactly as
  `CityBuilder.BuildConnection` builds it) may run through a hero building or landmark; 2 collectibles outside any
  known walkable area. Candidates, not confirmed defects.

## For the Unity lane (not assigned; see the lane note below)

1. **Smallest living-universe implementation** (`07_OPPORTUNITIES_AND_DECISIONS.md` §2): one restorable utility per
   world, 2–4 settlement records simulated only on arrival (catch-up during the travel sequence), three prosperity
   bands mapped to baked object states, one cross-world link (W002 pumps → W001 water). Waits on Terry's L1.
2. **C# port** of `tools/world_factory/rng.py` and `simulate.step` into `Ziptide.Core` (no Unity references),
   verified against `contracts/rng_golden_vectors.json` and sample sim outputs in `results/batch_100.json`. Use
   `double` for the economy; pre-allocate; no LINQ in the step.
3. **Editor look at the 14 ToxicCity candidates** (`results/WORLDSPEC_SCAN.md`). If real, the fixes are WorldSpec
   edits (offset a hero building from its district anchor, or bend a connection). Waits on Terry's L3.
4. Save field: seed + spec hash + content versions + deltas + sim state (`contracts/world_save.contract.json`).

## Do not

- Do not treat any generated settlement, trace, discovery or consequence in W001/W002 as canon: they are labelled
  `proposal` and wait on Story review (L5).
- Do not write generated output into `docs/worldspecs/`; the factory only drafts (`contracts/worldspec_mapping.json`).
- Do not wire the factory into CI or a shared gate.

## Lane note (flagged, not resolved)

Your brief says GPT owns Unity and Claude owns external character and environment production; the repo's
`CLAUDE.md` says the local PC Claude session owns the Unity editor. Terry decides.

## Waiting on Terry

L1 one lever per world · L2 run the layout lint as a report · L3 who checks the ToxicCity candidates · L4 identity
allocator as proposals · L5 simulated settlements in canon worlds stay proposals · L6 ties to #134's JSON-vs-assets
decision · L7 generated jobs as side content only · L8 W002 → W001 water link only · L9 crisis worlds where chosen.

## Report back

Put replies in `docs/handoffs/for_cloud_claude/` on a pushed branch.
