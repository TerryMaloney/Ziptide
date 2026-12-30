# 09 · Forge integration plan

The Forge (PR #134 map and roadmap) goes from story to game with Terry needed only for taste. This factory slots in
as three report-only tools and one data format. Nothing below is wired in by this PR.

## 1. Where it plugs in

| Forge stage (#134) | Factory piece | Input | Output | Gate? |
|---|---|---|---|---|
| World concept | `world_spec` + identity allocator | Terry's one-line reason for each world, chapter, archetype | a spec per world with an allocated identity Terry picks from | no (taste) |
| Greybox | `generate` + `validate` + `repair` | spec + seed | a generated world JSON with a findings report | no (report) |
| Greybox → WorldSpec | `worldspec_mapping.json` | generated world | a **draft** `*.spec.json` for a person to promote into `docs/worldspecs/` | the existing `worldspec_contract_gate.py` checks the promoted spec |
| Any WorldSpec change | `worldspec-scan` | `docs/worldspecs/*.spec.json` | layout candidates (slab through footprint, unrailed crossing, clearance, spawn safety, off-walkable items) | no (report) until the ToxicCity candidates are confirmed in the editor |
| Character and creature motion | `export_motion_environment` → PR #139 | a region's footprints | the `environment` block for `motion_qa_check.py` | #139's rules |
| Visual check | PR #138 bookmarks | motion findings | captures | #138's rules |
| Story review | canon guard, proposal labels | generated history and discoveries | nothing generated in a canon world is canon until reviewed | no |
| Taste | PR #135 taste log | Terry's keep/reject on identities, traces, discoveries | the allocator and archetype tables learn from them | no |
| Trace | PR #136 trace graph | spec → generated world → draft WorldSpec → Unity asset | one hashed chain per world | report |

## 2. Order (each step useful on its own)

1. Run `worldspec-scan` on ToxicCity; the editor owner looks at the 14 candidates (decision L3).
2. Write a spec for each world that has a README (reference specs, like W001 and W002 here) and let the allocator
   propose identities for the rest of the 80; Terry picks (decision L4).
3. Port `rng.py` and `simulate.step` to C# in `Ziptide.Core` (no Unity references), checked against
   `contracts/rng_golden_vectors.json` and a sample of `results/batch_100.json` sim outputs (owner: whoever holds the
   Unity lane, flagged).
4. Add one restorable utility, three prosperity bands and the catch-up call during travel to W001 and W002
   (the smallest implementation in 07 §2).
5. Only then consider generated side content (traces, discoveries) for worlds Story has reviewed.

## 3. What stays the same

- `docs/worldspecs` is still the law the WorldSpecCompiler reads; the factory never writes there.
- `TravelCoordinator.TravelTo` is still the only way to change scenes; catch-up runs inside that sequence.
- Locked contracts in `CLAUDE.md` are untouched. No new gate in CI (`tools/tests/test_*_gate.py` discovery does not
  pick up `tools/world_factory/tests`).
