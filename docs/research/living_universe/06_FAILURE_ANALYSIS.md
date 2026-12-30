# 06 · Failure analysis

Failures are taken as seriously as successes. Each row: what happened, the source, and the rule the factory takes
from it.

## 1. Other games

| Failure | Source | Rule taken |
|---|---|---|
| Variety without wonder: never the same twice, yet repetitive; "land, gather, leave, repeat" | No Man's Sky at one year [LU3, READ] | identity is allocated across the catalogue (01 P2); every world needs a visible change on return (`no_revisit_change`) |
| Procedural planets "feel very samey"; travel between them tedious | Starfield, per a former Bethesda designer [LU4, READ] | generated space between authored places stays short; the authored reason comes first (P1) |
| Procedural areas "felt less special" and "never played well together" with crafted ones | Subnautica dev blog [LU12, READ] | canon worlds are imported and pinned; generation fills only labelled proposal layers around them |
| The ecology ran out: a closed pool the players hoarded | Ultima Online [LU7, READ] | every resource regenerates; species and populations have floors (tested) |
| Creature AI cut for radial search + pathfinding cost | Ultima Online [LU7, READ] | far and dormant tiers run no agents; agents exist only near the player |
| NPCs killed a quest merchant for his stock | Oblivion Radiant AI [LU8, READ] | the simulation never writes campaign flags and never changes a locked entity (tested) |
| Generic job quests tired players; reactions fired so often they got "really silly"; a system-run main quest "would play horribly" | Skyrim Radiant Story [LU9, READ] | generated jobs are the floor, never the story; the factory measures job-structure repetition (6 structures in 100 worlds) |
| Unpredictable self-interested AI frustrated players; no guidance at all did not work | Rain World [LU10, READ] | ambient creatures dodge aim (Terry); hostile zones never near spawn; discoveries always have clues |
| Physics alone is not enough for variety | Elite Dangerous [LU11, READ] | archetype and identity tables carry the look; generation carries the plausibility |
| Simulating many entities on one server lagged; only real players give representative load | Star Citizen [LU16, READ] | the prototype counts rule evaluations, but only a Quest 3S capture can say what they cost (08) |
| Coherence relies on player interpretation; evaluation qualitative | Caves of Qud's own paper [LU5, READ] | generated history is flavour and discovery fuel, never a load-bearing plot |

## 2. This prototype's own failures (found while building it)

| Failure | What happened | Fix or status |
|---|---|---|
| Cheap placement collides constantly | one-try building placement: 725 overlaps in 99 of 100 raw worlds | by design; validate + deterministic repair clears them; a careful placer would cut repairs, not change results |
| Path repair made new collisions | straight detours around one building cut corners of others | replaced with grid A* around inflated footprints + string-pulling; conservative inflation by a cell margin |
| Crisis worlds | a world where every food and water producer needs a broken utility collapses to its floor until the player acts | kept: it is a valid design ("the city needs you"), but a designer must choose it; see 02 §3 table |
| Restoration cycles | power can need water (steam) while water needs power: neither can be restored first | caught as `dependency_cycle` (7 of 100); repair adds a hand-cranked bootstrap |
| Event repair that broke meaning | first repair moved a founding event to the end of history to satisfy a bad cause | changed to drop the impossible cause and mark the event rationalised (Qud's method) |
| Templated jobs | 6 distinct job structures across 100 worlds | open; jobs should come from the world's signature verb and authored contracts (07) |
| Anchors vs layout | treating every canon name as fixed geometry blocked repairs in W002, whose README gives no coordinates | split "anchor" (canon identity) from "pinned" (geometry that may not move) |
| Macro catch-up drifts | 7-day steps are approximate | bounded by test (population within 25%, same prosperity band at 300 days); tune before shipping |

## 3. Risks if ZIPTIDE adopts this

| Risk | Likelihood | Mitigation |
|---|---|---|
| Generated layers read as filler next to authored worlds (the Subnautica problem) | high if overused | generate only connective layers; authored reason per world; Terry's taste log (#135) gates generated content |
| Simulation visibly breaks a mission | medium | locks + flag authority + floors, all tested; mission NPCs are always locked |
| Players never notice the simulation | medium | every consequence must change an object a returning player sees (`visit_diff`); measure with first-hour telemetry (#133) |
| Two sources of truth (factory JSON vs WorldSpec vs Unity assets) | high | the factory only drafts; the WorldSpec stays the law; ties to the open JSON-vs-assets decision in #134 |
| Lane conflict on who ports the simulation into Unity | open | flagged, not resolved (handoffs) |
