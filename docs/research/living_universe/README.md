# ZIPTIDE · Pilot 65: The Living Universe Forge

**Status:** RESEARCH + REPORT-ONLY PROTOTYPE, 2026-12-30. Draft PR, unmerged. No Unity edits, no APKs, no paid
services, no changes to shared gates or CI, no canon edits. Hypothetical worlds are labelled HYPOTHETICAL; every
generated record inside a canon world is labelled `proposal`.
**Requested by:** Terry, relaying GPT's *Pilot 65: The Living Universe Forge* (his relayed GPT prompts carry his
approval of their technical recommendations; nothing merges without his review).
**Branch:** `claude/living-universe-forge`, off `main` (not stacked). Builds on unmerged PRs #131–#139 by reference.

**Labels used everywhere:** [READ] a source we opened · [DEMO] demonstrated by this prototype · [INF] inference ·
[SPEC]/[HYP] speculation or hypothesis to test. No Quest measurements were taken.

---

## 1. The answer in one page

1. **Variety is not identity.** No Man's Sky and Starfield both produced endless difference that players read as
   sameness [LU3, LU4]; Subnautica dropped procedural areas because they "felt less special" next to crafted ones
   [LU12]. So ZIPTIDE's 80 worlds should each be **authored first (a reason, a signature verb, an identity) and
   rolled second**. A catalogue-level identity allocator cut near-twin pairs among 100 test worlds from 6 to 0
   (similarity ≥ 0.7) and from 62 to 28 (≥ 0.6). [DEMO]
2. **A living world needs only a few numbers while you are away.** Rain World keeps creatures alive off-screen
   [LU10]; Sunshine-Hill and Badler show you only need to simulate what a player could check [LU14]. Ultima Online's
   closed ecology drained and its AI cost too much [LU7]; Oblivion's free NPCs broke quests [LU8]. The prototype
   simulates settlements, trade, utilities and wildlife as bounded numbers, one tick per day, **only when the player
   arrives**, keyed by absolute day so catch-up is deterministic; it never writes campaign flags or touches locked
   entities. [DEMO]
3. **Restoring power or water must change what the next visit looks like.** In the W001 reference with proposal
   livelihoods, re-seating the relay alone leaves Toxic Venice struggling because food growers need power; restoring
   local power and water makes all four quarters thrive by day 60; the Dry Cistern's pumps send water through a
   cross-world ledger. A designer sees the bottleneck before anything is built. [DEMO]
4. **Spatial errors are cheap to find at layout level.** Modelling every connection exactly as CityBuilder builds it,
   the read-only scan of the real `ToxicCity.spec.json` finds **14 places where a walkway slab may run through a hero
   building or landmark** (three start inside RelayVault, which sits on its district anchor) and 2 collectibles
   outside any known walkable area. Candidates for an editor look, not confirmed defects. [DEMO]
5. **The factory works.** Spec + seed → regions, routes, settlements, livelihoods, history (events first, causes
   rationalised, as in Caves of Qud [LU5]), alien species, encounters, discoveries with ≥ 3 clues, jobs in the
   WORLD_DATA step vocabulary, consequences, ambient movers. On **100 test worlds**: 100 fail raw, 0 after
   deterministic repair (4,301 repairs); 100/100 byte-identical regenerations; 100/100 save round trips; 100/100
   show a visible change on return; 19 intentionally broken fixtures behave as expected, including two the repair
   must refuse (a campaign-thread leak and a moved canon building). [DEMO]

**The smallest implementation with the biggest living-universe feeling** (07 §2): one restorable utility per world,
2–4 settlement records simulated only on arrival, three visible prosperity bands built once per art kit, one
cross-world link canon already implies (W002 pumps → W001 water), and the layout lint on every WorldSpec first.

## 2. Documents

| File | Brief section | What is in it |
|---|---|---|
| `01_WORLDS_WITH_A_REASON.md` | 1 | identity in seconds, sameness, history as objects, density, rule set |
| `02_CIVILIZATIONS_WITHOUT_YOU.md` | 2 | distance tiers, the daily rules, catch-up, causal chains, story authority, the W001/W002 scenarios |
| `03_EXPLORATION_HOME_WONDER.md` | 3 | why players return, optional systems fed by the same records, travel and scale on Quest |
| `04_SPATIAL_INTELLIGENCE.md` | 4 | layout checks, swept volumes, clearance, moving obstacles, repair, the ToxicCity scan, link to #139 |
| `05_WORLD_FACTORY.md` | 5 | architecture, determinism, saves and migration, 100-world results, named worlds, fixtures, limits |
| `06_FAILURE_ANALYSIS.md` | — | other games' failures, this prototype's failures, adoption risks |
| `07_OPPORTUNITIES_AND_DECISIONS.md` | 6 | ranked opportunities (impact, cost, labour saved), smallest implementation, decisions L1–L9 |
| `08_QUEST_3S_COST_HYPOTHESES.md` | 6 | counts from the prototype and hypotheses to measure on a Quest 3S |
| `09_FORGE_INTEGRATION.md` | 6 | where each tool plugs into the Forge, in order |
| `SOURCES.md` | — | 28 external entries (13 read, 15 search only) + 6 repository sources |

Code and data: `tools/world_factory/` (generator, spatial, validate, repair, simulate, save, batch, fixtures,
report, tests), `tools/world_factory_check.py` (CLI), `docs/production/world_factory/` (`specs/`, `contracts/`,
`results/`). Handoffs: `docs/handoffs/for_gpt/2026-12-30_pilot65_living_universe_forge.md` and
`docs/handoffs/for_pc_claude/2026-12-30_pilot65_living_universe_forge.md`.

## 3. What already existed and was not repeated

- Curiosity, the Board, wayfinding, the Scrapper as home, keepsakes, rituals, first-hour metrics: PR #133.
- Quest rendering, cinematic audio, characters: PRs #131, #132. Ambient life and alien species per world: #137.
- Visual QA: #138. Joint-level motion QA and interaction contracts: #139 (extended here with an environment export).
- Taste log and trace graph: #135, #136. Forge map and handoff folder: #134.
- WORLD_DATA's five step verbs and the WorldSpec law (`docs/worldspecs`, `worldspec_contract_gate.py`): reused, not changed.

## 4. Canon kept

W001 geometry is imported read-only from `docs/worldspecs/ToxicCity.spec.json` and pinned; the W001 job table and
markers are copied from README §11 and checked unchanged after repair. W002 keeps the README's names, order, markers,
beats and pumps; counts the README leaves open stay null. Generated history never names a campaign thread (nine
threads guarded). No spoilers are explained. Ambient creatures are alien and dodge aim (Terry, Dec 29).

## 5. Open conflict (flagged, not resolved)

GPT's Pilot 65 brief says GPT owns Unity and Claude owns external character and environment production; the repo's
`CLAUDE.md` says the local PC Claude session owns the Unity editor. Each handoff names the Unity steps without
assigning them.

## 6. Terry's decisions

See 07 §3 (L1–L9). The two that unblock the most: **L1** (adopt one lever per world with a visible change on return)
and **L3** (who checks the 14 ToxicCity layout candidates in the editor).
