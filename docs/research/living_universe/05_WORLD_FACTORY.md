# 05 · The automated world factory (prototype)

**Status:** isolated, offline, report-only Python (standard library). No Unity edits, no shared gates touched,
not wired into CI. Code: `tools/world_factory/`, CLI `tools/world_factory_check.py`, tests
`tools/world_factory/tests/`. Contracts: `docs/production/world_factory/contracts/`. Results:
`docs/production/world_factory/results/`.

## 1. Architecture

```
world spec (what it is FOR)  +  seed (how it rolls)
        │
        ▼  generate.py — one keyed random stream per layer
 geography ─ routes ─ resources ─ history(events first) ─ utilities ─ settlements/livelihoods
 ─ trade ─ species ─ encounters ─ identity/landmarks ─ discoveries ─ jobs/markers ─ consequences ─ agents
        │
        ▼  validate.py — 26 finding codes, report only
 reachability · dependencies · economy · history · content · canon · spatial (spatial.py)
        │
        ▼  repair.py — deterministic; never touches pinned canon or imported geometry
        │
        ▼  simulate.py — bounded far/dormant simulation, consequences, visit diffs, universe ledger
        │
        ▼  save.py — seed + spec hash + content versions + deltas; v1→v2→v3 migrations; orphans
```

Two geometry modes: **procedural** (24 × 24 cells of 10 m, value-noise elevation and moisture, water by archetype)
and **import** (a real `docs/worldspecs/*.spec.json`, read-only, everything pinned).

## 2. Determinism, bounded simulation, save compatibility, version migration

| Property | How | Evidence |
|---|---|---|
| Same spec + seed → same world, byte for byte | integer-only FNV-1a + SplitMix64; every draw keyed by (seed, layer, local key); sorted iteration; rounded floats | [DEMO] 100/100 regenerations identical; golden vectors for a C# port in `contracts/rng_golden_vectors.json` |
| Editing one layer does not reshuffle others | keyed streams | [DEMO] toggling the optional `ambient_props` layer leaves every other record identical (test) |
| Simulation is bounded | faucets on every resource, species and population floors, ring buffers for events (64) and memory (8), stock caps | [DEMO] 1,000-day test |
| Catch-up is deterministic and composes | rolls keyed by absolute day | [DEMO] `advance(advance(s,10),15) == advance(s,25)` |
| Long catch-up is cheap | 7-day macro steps + 14 daily | [DEMO] within the test tolerance of daily stepping, fewer evaluations |
| Saves survive regeneration | save holds seed, spec hash, content versions, deltas by stable id | [DEMO] 100/100 round trips |
| Old saves load | v1→v2→v3 pure migrations; newer saves refused | [DEMO] fixture F18, test |
| Nothing is silently lost | deltas or sim entries for vanished ids become `orphans` and are logged | [DEMO] fixture F18 |

## 3. Results on 100 test worlds

Run: `python3 tools/world_factory_check.py batch --count 100` (master seed 65; 12 archetypes; chapters 1–12;
sizes 8–16 regions). Full tables: `results/BATCH_100.md` and `results/batch_100.json`. [DEMO]

- **Every raw world failed something; after repair none fails.** 100/100 raw worlds had at least one fail; 0/100
  after repair; 4,301 repairs logged.
- **What the cheap generator gets wrong most** (raw findings, worlds affected): slab through footprint (2,260, 100),
  swept collision (1,041, 98), footprint overlap (725, 99), clue shortage (222, 97), moving conflict (229, 42),
  route clearance (76, 52), unrailed hazard crossing (49, 26), landmark not visible (30, 30), impossible
  dependency (20, 14), no revisit change (18, 18), disconnected economy (14, 10), restoration cycle (7, 7),
  effect before cause (7, 7), inaccessible objective (27, 8), stale region (10, 9).
- **Left after repair:** only `product_dead_end` (info: a good made but not used or traded, 253 in 70 worlds).
  No fail or warn finding remains in any of the 100 worlds.
- **Repetition:** see 01 §2 (allocator off vs on). Job structures: 6 distinct, most common 31%.
- **Cost proxy:** median 42 rule evaluations per simulated day (max 76); a 400-day absence a median of about 2,900.
  Median generate + validate + repair about 0.2 s, median 430 simulated days about 7 ms, in CPython on a server (not a Quest number).

## 4. Toxic City, Dry Cistern and three contrasting hypothetical worlds

Run: `python3 tools/world_factory_check.py named` → `results/NAMED_WORLDS.md`. [DEMO]

| World | Status | What the factory did | After repair |
|---|---|---|---|
| **W001 Toxic Venice** | canon reference; geometry imported from `docs/worldspecs/ToxicCity.spec.json`; job and markers copied from README §11 | added proposal livelihoods in 4 districts, history traces, discoveries, a proposal power/water layer; checked everything | pinned canon untouched; 14 report-only slab-through-footprint candidates and 2 off-walkable collectibles left for a person (04 §4) |
| **W002 The Dry Cistern** | canon reference; README names and order, no coordinates (`layoutPinned: false`); counts the README leaves open stay null | procedural layout around the five named places; pumps anchored; cross-world water link to W001 (proposal) | clean |
| **HX01 Lantern Reef** | HYPOTHETICAL | tidal platforms on decks, reef economy | clean |
| **HX02 Cinder Orchard** | HYPOTHETICAL | foundry power feeding growers | clean |
| **HX03 Hollow Bell** | HYPOTHETICAL | low-gravity ice shelf, `lowgrav_jump` ability | clean |

The W001/W002 universe demo (`results/universe_demo.json`) is in 02 §3.

## 5. Intentionally broken fixtures (19, all pass)

`python3 tools/world_factory_check.py selftest` → `results/selftest.json`. F01 overlap · F02 narrow route · F03
unrailed acid crossing · F04 unreachable discovery · F05 missing item source · F06 missing marker (the repo's
JOB_MARKER_MISSING class) · F07 power↔water restoration cycle (repair: hand-cranked bootstrap) · F08 no water
anywhere · F09 effect before cause (repair: drop the impossible cause, Qud-style) · F10 empty region · F11 one clue
· F12 nest on spawn · F13 NPC walks through a wall (repair: A* re-plan) · F14 carts head-on (repair: retime) · F15
hidden landmark · F16 campaign-thread leak (**repair must refuse**) · F17 an imported W001 hero building moved in
memory (**canon guard reports, repair leaves it**) · F18 v1 save with an orphaned delta · F19 twin worlds
(allocator separates them).

## 6. How to run

```
python3 tools/world_factory_check.py generate docs/production/world_factory/specs/HX02_cinder_orchard.hypothetical.json --seed 65 --json out.json
python3 tools/world_factory_check.py batch --count 100 [--allocate] --json out.json --md out.md
python3 tools/world_factory_check.py named | worldspec-scan | universe-demo | selftest | golden-vectors
python3 -m unittest discover -s tools/world_factory/tests -v
```

## 7. Limits (what this prototype is not)

Plan-view geometry only (no heights except landmarks and terrain sampling); no interiors, doors or props; job
generator is templated (6 structures); economy numbers are untuned starting values; the visit diff describes
object changes in words, it does not build them; no Unity, no Quest measurement; WFC-style constraint solving
[LU23] was not tried (generate-then-repair was).
