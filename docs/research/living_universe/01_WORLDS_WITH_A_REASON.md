# 01 · Worlds with a reason to exist

**Labels:** [READ] a source we opened · [DEMO] this prototype's measured output · [INF] inference · [SPEC] speculation to test.

## 1. What the record says

1. **Mathematical variety is not perceived variety.** No Man's Sky made sure a reviewer "never saw the exact same
   thing twice", yet creatures soon read as variations and the loop became "land, gather, leave, repeat" [LU3, READ].
   A former Bethesda designer says Starfield's planets "start to feel very samey" and that this is where it "falls
   apart" [LU4, READ]. Kate Compton's name for this is the 10,000 bowls of oatmeal problem [LU22, secondary].
2. **Hand-crafted beats procedural when they must share a world.** Unknown Worlds spent months on procedural
   underwater areas, found they "felt less special" than crafted ones and "never played well together", and built
   one hand-crafted world [LU12, READ].
3. **Physics gives plausibility, not identity.** Elite's Stellar Forge evolves a disc, clumps it into orbits and
   applies chemistry by temperature "in a fraction of a second", and still needs artists to add "fine material
   detail and flair" and custom topography for gameplay [LU11, READ].
4. **History can be generated backwards.** Caves of Qud rolls life events first and rationalises causes after ("the
   effect causes the cause"); shared domains tie events together, and visited places become historic sites the
   player finds [LU5, READ]. Coherence comes largely from the player's interpretation, and the authors call their
   own evidence qualitative [LU5].
5. **Climate-style noise gives legible biomes.** Minecraft 1.18+ picks each area's biome as the nearest ideal point
   in a five-parameter climate space and drives terrain from the same map [LU15, READ].
6. **Small rule sets multiply.** Breath of the Wild's chemistry is three rules (elements change materials, elements
   change elements, materials don't change materials) [LU13, READ].

## 2. What that means for 80 worlds (principles)

- **P1 · A world is authored first, rolled second.** The spec says what the world is *for* (archetype, chapter,
  signature verb, identity pins, canon anchors); the seed only fills in. This is the Subnautica lesson [LU12] at
  catalogue scale: author the 80 reasons, generate the connective tissue. [INF]
- **P2 · Identity is a budget the catalogue allocates, not a dice roll per world.** Five axes the player reads in
  seconds: main landmark silhouette, sky, palette, sound bed, signature verb. [DEMO] With independent rolls, 100
  synthetic worlds had 6 near-twin pairs (similarity ≥ 0.7) and 62 pairs ≥ 0.6; a greedy max-min allocator over
  the same specs gave 0 and 28 (`results/BATCH_100.md`, `BATCH_100_ALLOCATOR.md`). The allocator respects any
  axis a spec pins, so canon worlds keep theirs.
- **P3 · Identity must be visible from the landing point.** The validator checks that the main landmark clears the
  terrain line from spawn (`landmark_not_visible`). [DEMO] 30 of 100 raw worlds failed it; repair raised or moved
  the landmark. [SPEC] Treat "landmark visible within 3 s of arrival" as a first-hour lint alongside PR #133's
  wayfinding rules (X26).
- **P4 · Every region needs a reason to visit.** `stale_region` flags reachable regions with nothing to find or do;
  `low_discovery_density` flags thin worlds. [DEMO] 9 of 100 raw worlds had at least one stale region.
- **P5 · History leaves objects, not text.** Each generated event leaves traces (a high-water mark, a painted
  border, a dead switchboard) placed in the world; discoveries grow from traces (Qud's historic sites [LU5]). Generated
  history never touches campaign threads: a canon guard refuses nine named threads from Story Bible v2
  (`tables.FORBIDDEN_THEMES`). [DEMO] Fixture F16 shows the guard refusing and repair declining to "fix" it.
- **P6 · Causality runs geology → water → resources → livelihoods → settlements → trade.** The generator follows
  that order on separate keyed streams, so a world's economy has a physical reason (Stellar Forge's lesson [LU11]),
  and editing one layer does not reshuffle the others (test `test_optional_subsystem_does_not_shift_other_layers`).

## 3. Discovery density and novelty exhaustion

[DEMO] In the 100-world batch the median world has 12.5 regions, 6 discoveries, 7 history traces and 3 alien
species. The job generator produced only **6 distinct job structures; the most common covered 31% of worlds**.
That is the Skyrim Radiant Story lesson reproduced: generic job quests tired players and Bethesda wrote more custom
content [LU9]. So generated jobs should be the floor, never the headline; each world's signature verb and its
authored contract carry the identity. [INF]

## 4. Recognisable in seconds: a proposed rule set (for the Forge)

| Rule | Check | Status |
|---|---|---|
| No two worlds in one chapter share 3 of 5 identity axes | `check_repetition` pairs ≥ 0.6 within a chapter | [DEMO] metric exists; chapter grouping is a small addition |
| Main landmark visible from spawn | `landmark_not_visible` | [DEMO] |
| Every reachable region has ≥ 1 reason to visit | `stale_region` | [DEMO] |
| Every curiosity has ≥ 3 clues from ≥ 2 sources (PR #133) | `clue_shortage` | [DEMO] |
| Discoveries change the object, not float text (PR #133 DISC-7) | `payoff.changesObject` field | [DEMO] field only |
| Generated text never names a campaign thread | `canon_violation` | [DEMO] |
| Ambient creatures are alien and dodge aim (Terry, Dec 29) | `earth_animal`, `dodgesAim` | [DEMO] |
