# World factory batch: 100 synthetic worlds (master seed 65, identity allocator on)

**Evidence kind: DEMONSTRATED** (this prototype, run in a cloud container). Synthetic test worlds, not canon. Timings are CPython on a server, not a Quest.

- Worlds failing before repair: **100**; after repair: **0**
- Repairs applied: 4301
- Deterministic regeneration (same spec and seed gives a byte-identical world): 100/100
- Save round trip (save, regenerate, load, compare): 100/100
- Worlds whose return visit shows a visible change: 100/100
- Median generate+validate+repair: 206.95 ms; median 430 simulated days: 7.05 ms
- Simulation work: median 42.0 rule evaluations per simulated day (max 76.0); a 400-day absence costs a median 2940.0 evaluations

## Findings by code

| code | raw findings | worlds (raw) | after repair | worlds (after) |
|---|---|---|---|---|
| clue_shortage | 222 | 97 | 0 | 0 |
| contradictory_event | 7 | 7 | 0 | 0 |
| dependency_cycle | 7 | 7 | 0 | 0 |
| disconnected_economy | 14 | 10 | 0 | 0 |
| footprint_on_hazard | 4 | 3 | 0 | 0 |
| footprint_overlap | 725 | 99 | 0 | 0 |
| hostile_near_spawn | 11 | 9 | 0 | 0 |
| impossible_dependency | 20 | 14 | 0 | 0 |
| landmark_not_visible | 30 | 30 | 0 | 0 |
| moving_conflict | 229 | 42 | 0 | 0 |
| no_revisit_change | 18 | 18 | 0 | 0 |
| payoff_monotony | 2 | 2 | 0 | 0 |
| product_dead_end | 253 | 70 | 253 | 70 |
| route_clearance | 76 | 52 | 0 | 0 |
| route_crosses_hazard_unrailed | 49 | 26 | 0 | 0 |
| route_through_footprint | 2260 | 100 | 0 | 0 |
| stale_region | 10 | 9 | 0 | 0 |
| swept_collision | 1041 | 98 | 0 | 0 |
| unreachable_objective | 27 | 8 | 0 | 0 |
| unreachable_region | 40 | 9 | 0 | 0 |
| zone_center_in_hazard | 7 | 7 | 0 | 0 |

## Repetition across the catalogue

- Pairs at or above similarity 0.8: **0**
- Pairs at or above 0.5 / 0.6 / 0.7: 189 / 28 / 0 (of 4950 pairs)
- Mean nearest-neighbour similarity: 0.5567 (max 0.6396)
- Distinct full identities (landmark, sky, palette, sound, verb): 100/100
- Most reused landmarks: antenna_forest x7, root_bridge x6, cap_tower x6, spore_chimney x4, stilt_village x4
- Distinct job structures: 6; most common structure share: 0.31

## Medians per world

| entity | median |
|---|---|
| agents | 7.0 |
| consequences | 1.0 |
| discoveries | 6.0 |
| encounters | 4.0 |
| footprints | 22.0 |
| history | 6.0 |
| jobs | 2.0 |
| regions | 12.5 |
| routes | 16.0 |
| settlements | 3.0 |
| species | 3.0 |
| traces | 7.0 |
| trade | 2.0 |
| utilities | 2.0 |
