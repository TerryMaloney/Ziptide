# 07 · Opportunities, decision matrix and the smallest living universe

Scores 1–5. **Impact** = how much it changes what a player feels; **Cost** = development effort (5 = cheapest);
**Labour saved** = future authoring or QA labour it removes. All scores are [INF] judgement from the evidence in
01–06; "Proven here" says what this PR actually demonstrated.

## 1. Ranked opportunities

| # | Opportunity | Impact | Cost | Labour saved | Total | Proven here | Lane (as briefed) |
|---|---|---|---|---|---|---|---|
| 1 | **Layout lint on every WorldSpec** (slab through building, unrailed hazard crossing, clearance, hostile near spawn, off-walkable items) | 4 | 5 | 5 | 14 | [DEMO] on ToxicCity: 14 candidates | Cloud (report) → editor owner confirms |
| 2 | **Restore lever → visible consequence on return** (one broken utility per world, its occupations, a visit diff that changes objects) | 5 | 4 | 4 | 13 | [DEMO] universe scenarios S0–S4 | GPT/PC (Unity) + Claude art for the changed states |
| 3 | **Identity allocator for the 80-world catalogue** (landmark, sky, palette, sound, verb) | 4 | 5 | 4 | 13 | [DEMO] near-twins 6 → 0 | Cloud + Terry taste |
| 4 | **Far/dormant settlement simulation with catch-up on arrival** (no agents, keyed by day) | 5 | 3 | 3 | 11 | [DEMO] bounded, composes, 100/100 | GPT/PC (Unity port) |
| 5 | **Seed + delta saves with migrations and orphans** | 4 | 4 | 3 | 11 | [DEMO] 100/100, fixture F18 | GPT/PC |
| 6 | **Generated history traces as discovery fuel for the Board** (#133) | 3 | 4 | 4 | 11 | [DEMO] traces + clue rules | Claude art (trace props) + Story review |
| 7 | **Environment export into PR #139** (real colliders around a clip) | 3 | 5 | 3 | 11 | [DEMO] shape test | Cloud |
| 8 | **Cross-world consequences through a ledger** (W002 pumps → W001 water) | 4 | 4 | 2 | 10 | [DEMO] ledger works; effect small alone | GPT/PC + Story |
| 9 | Ambient agent re-planning (A*) and retiming for NPC walkers and carts | 3 | 4 | 3 | 10 | [DEMO] 1,041 → 0 swept collisions | GPT/PC |
| 10 | Specimens, souvenirs, outposts (optional systems in 03) | 3 | 3 | 2 | 8 | records only | later |
| 11 | Procedural job generation | 2 | 4 | 2 | 8 | [DEMO] repetitive (6 structures) | **not recommended as headline content** |
| 12 | Seamless planetary flight | 4 | 1 | 1 | 6 | not attempted | not recommended on Quest now |

## 2. The smallest implementation that gives the biggest feeling of a living universe

**One lever per world, one visible change on return, nothing simulated while you are away except a few numbers.**

1. Each world gets exactly one restorable utility with a canon or proposal completion flag (W001 already has the
   relay; W002 the pumps).
2. Each world has 2–4 settlement records (population, prosperity band, stock of food and water) and one rule set
   (`simulate.step`), run only on arrival as a catch-up from the last visit day.
3. Three visible prosperity bands, each mapped to a small set of object states an artist builds once per kit:
   *struggling* (shutters down, fewer lamps), *steady* (stalls open, lamps lit), *thriving* (extra stalls, music,
   crowd). Plus one object per restored utility (lamps on the relay mast, water running at a tap).
4. One cross-world link where canon already implies it (W002 pumps → W001 water).
5. The layout lint (opportunity 1) on every WorldSpec before any of this ships, so the new states do not land on
   top of a building.

Why this is the smallest: it needs no agents off-screen, no new job types, no new UI, three art states per kit,
and the Unity side is one save field and one catch-up call during travel. It answers the exact failure players
named in No Man's Sky, that nothing they did changed the next landing [LU3]. [INF] Cost hypotheses in 08.

## 3. Decision matrix for Terry

| # | Decision | Options | Recommendation |
|---|---|---|---|
| L1 | Adopt "one lever per world, visible change on return" as a world rule | yes / later / no | **Yes**; it is the smallest living-universe feeling and it reuses existing jobs |
| L2 | Run the layout lint on `docs/worldspecs` as a report (not a gate) | report now / gate later / no | **Report now**; the 14 ToxicCity candidates need an editor look first |
| L3 | Who confirms the 14 ToxicCity candidates in the editor | PC Claude / GPT | flagged only: lane conflict (GPT brief says GPT owns Unity; `CLAUDE.md` says PC Claude owns the editor) |
| L4 | Identity allocator for the 80-world catalogue | use it to propose, Terry picks / skip | **Propose, Terry picks**; record his picks in the taste log (#135) |
| L5 | Do simulated settlements belong in canon worlds | proposals only, labelled / allowed as canon after review / no | **Proposals only** until Story reviews each world |
| L6 | Where world data lives | factory JSON drafts WorldSpecs / Unity assets only | ties to the open JSON-vs-assets decision in #134; the factory only drafts either way |
| L7 | Generated jobs | allowed as side jobs / not used | **Side jobs only**, capped per world; never in the main path |
| L8 | Cross-world consequences | the W002 → W001 water link only for now / more / none | **W002 → W001 only**; it is implied by the W002 README |
| L9 | Crisis worlds (everything waits on the player) | allowed where chosen / never | **Allowed where chosen**, marked in the spec |

Hz stays as Terry left it: 72 now, 90 after headset numbers (GPT and Claude decide).
