# 02 · Civilisations that continue without you

## 1. What the record says

- **Simulate only what a player could check.** Sunshine-Hill and Badler build a realistic simulation, then derive a
  cheap "perceptual simulation" that runs a small part of the world and claim it can be statistically
  indistinguishable [LU14, abstract].
- **Off-screen life is what makes Rain World feel alive.** "Outside of your frame they're all still alive": creatures
  hunt, fight over territory and move shelters; the team steered them with geometry, not scripts, and ran regions
  15–20 times to find trouble spots [LU10, READ].
- **Closed economies drain.** Ultima Online's ecology spawned everything from a fixed pool; players hoarded wool
  until "the central bank ran out of wool, and then couldn't spawn more sheep". Separately, the creature AI was cut
  for the cost of radial searches plus pathfinding [LU7, READ].
- **Free agents break authored quests.** Oblivion's NPCs killed a quest merchant for his stock, so the behaviour was
  toned down [LU8, READ]. Skyrim's Radiant Story limited job quests to fitting NPCs and capped how often reactions
  fire because they got "really silly" [LU9, READ].
- **Persistence at scale is a database problem.** Star Citizen persists every replicated entity per shard in a graph
  database and keeps stowed items global [LU16, READ].

## 2. The design (what the prototype implements)

**Hierarchy of distance** (`simulate.py`):

| Tier | Where | Cadence | Who runs it |
|---|---|---|---|
| near | the player's region | real time, full agents | Unity (not this prototype) |
| mid | other regions of this world | aggregate per hour, same rules | Unity, ported from `simulate.step` |
| far | visited worlds | one aggregate tick per day, computed on arrival | prototype [DEMO] |
| dormant | never visited | nothing; generate from seed and catch up from day 0 on first arrival | prototype [DEMO] |

**State per settlement:** population, prosperity 0–1, stock per good, short-days and low-days counters, an
8-entry memory of what the player did there. Utilities are online or broken. Resources regenerate. Species have a
logistic curve with a floor.

**A day:** resources regenerate → occupations produce (an occupation runs only if its utility reaches it through the
route graph and its inputs are in stock) → imports from other worlds arrive → trade moves surplus beyond a 3-day
reserve toward a 3-day target → people eat and drink → prosperity moves → people leave after 5 low days and
settle with the best trade partner → wildlife → events → wear on unlocked utilities.

**Determinism and catch-up.** Every roll is keyed by `(seed, absolute day, subject)`, so daily stepping composes:
`advance(advance(s,10),15) == advance(s,25)` (test, [DEMO]). Absences over 60 days run 7-day macro steps then 14
daily steps. [DEMO] On the fixture world, 300 days by macro steps stayed within 25% population and the same
prosperity band as 300 daily steps, for fewer rule evaluations (test `test_macro_catch_up_close_to_daily`). The
error bound is a prototype tolerance, not a tuned one.

**Causal chains.** Events carry causes: `rationing` cites a shortage condition; `families_leave` cites the earlier
rationing event; a `consequence` event cites the flag that fired it. The log is a 64-entry ring, so memory stays
bounded on Quest.

**Bounds (the UO and Oblivion lessons).** Every resource regenerates; species never fall below 20% of capacity;
settlements never fall below an authored floor; the simulation never writes a campaign flag and never changes a
locked entity. [DEMO] `test_bounds_and_campaign_authority` runs 1,000 days and checks all of these.

## 3. Restoring power or water, without destabilising the campaign

The campaign sets a flag (only the campaign does). Consequences listen for flags. A restore consequence sets a
utility online; occupations that need it start working; production, trade and prosperity follow over the next days;
a return visit shows the difference as objects (stalls open, lamps lit, music, more people) via `visit_diff`.

[DEMO] `results/universe_demo.json`, W001 reference with proposal livelihoods, day 60:

| Scenario | Bands at day 60 |
|---|---|
| S0 nothing restored | all four quarters struggling |
| S1 relay re-seated (canon flag `toxiccity_complete`) | all struggling (food is the binding constraint, not cargo) |
| S2 S1 + Dry Cistern pumps (cross-world water, proposal) | all struggling |
| S3 S2 + local power (proposal job) | Canal Row steady, others struggling |
| S4 S3 + local water (proposal job) | all four thriving |

This is a useful honest result: in the generated proposal economy, food growers need power, so the relay alone
does not lift Toxic Venice. A designer reading this table sees the bottleneck before building anything. [DEMO]

**Cross-world consequences without running dormant worlds.** W002's completion flag sends water to W001 through a
ledger; W001 receives it when next visited (`Universe.visit`). [DEMO] W002 left dormant until day 400 was generated,
caught up from day 0 and ended with its pumps online and a 15-event ring. Approximation: an import that started
mid-absence is applied from the start of the catch-up. [INF]

**Story authority rules** (proposed for every simulated system):

1. The simulation reads campaign flags and never writes them.
2. Locked entities (canon machines, markers, mission NPCs) never change state in the simulation.
3. No settlement holding a mission can fall below its floor.
4. The simulation may add reasons to return (a utility wears out, a market day), never remove an authored one.
5. Generated events never name a campaign thread.

## 4. Persistent memory

Each settlement keeps the last 8 things the player did there (`simulate.remember`), dated. [SPEC] Use them for
NPC barks and RILL follow-ups ("the pump keeper still talks about the day you fixed it"), but only through the
authored line system PR #133 specifies (speech governor S0–S5); memory picks which line, it never writes one.
