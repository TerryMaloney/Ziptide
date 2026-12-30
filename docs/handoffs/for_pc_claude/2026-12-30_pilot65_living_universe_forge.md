# Handoff for the PC Claude session: Pilot 65, The Living Universe Forge (cloud Claude, 2026-12-30)

**Where:** draft PR on branch `claude/living-universe-forge` (off `main`, not stacked). Unmerged. Report-only
Python and docs; no Unity, scene, prefab or asset changes; no CI or gate changes.

```
git fetch origin claude/living-universe-forge
git show origin/claude/living-universe-forge:docs/research/living_universe/README.md
```

## Read first

1. `docs/research/living_universe/README.md` (one-page answer, decisions).
2. `docs/research/living_universe/04_SPATIAL_INTELLIGENCE.md` §4 and `docs/production/world_factory/results/WORLDSPEC_SCAN.md`.
3. `docs/research/living_universe/07_OPPORTUNITIES_AND_DECISIONS.md` §2 (smallest implementation).

## Things that touch the editor (not assigned; lane note below)

1. **14 layout candidates in ToxicCity.** The scan models each connection as `CityBuilder.BuildConnection` builds it
   (one straight slab between district anchors, `width` wide) and finds slabs running through hero buildings or
   landmark boxes, for example: three connections start inside **RelayVault** (it sits on the CanalRow anchor, local
   0,0,0); `Plaza-Market` crosses **OligarchTower**'s base for about 12 m; `Shipyard-Dispatch` runs about 9.5 m
   inside **ShipyardOffice**. Also `artifact_half_b` and `waker_log_flats` (around x 150, z 85) sit outside every
   district and corridor in the spec. The scan cannot see doors, interiors, slab height against a tall landmark, or
   patcher additions, so a capture or an editor look decides. If real, fixes are WorldSpec edits; the existing
   `worldspec_contract_gate.py` still guards markers. Re-run: `python3 tools/world_factory_check.py worldspec-scan`.
2. **PR #139 environment.** `tools/world_factory/spatial.py export_motion_environment()` writes #139's
   `environment` block (floorY + AABB colliders with allowJoints) from real footprints, so a Dispatch clip can be
   checked against DispatchHall and its neighbours. Try it once #139 is reviewed.
3. **C# port and travel catch-up** (if this lane gets the Unity work): `rng.py` and `simulate.step` into
   `Ziptide.Core`, checked against `docs/production/world_factory/contracts/rng_golden_vectors.json`; catch-up runs
   inside `TravelCoordinator`'s travel sequence, never as a separate scene load.

## Run locally (standard library only)

```
python3 tools/world_factory_check.py selftest
python3 -m unittest discover -s tools/world_factory/tests -v
python3 tools/world_factory_check.py named
```

## Do not

- Do not copy generated W001/W002 settlements, traces, discoveries or consequences into scenes or WorldPacks; they
  are proposals until Story reviews them.
- Do not write factory output into `docs/worldspecs/`.

## Lane note (flagged, not resolved)

GPT's Pilot 65 brief says GPT owns Unity; `CLAUDE.md` says this session owns the Unity editor. Terry decides who
takes items 1 and 3.

## Waiting on Terry

L1 (one lever per world), L3 (who checks the ToxicCity candidates), and the rest of L1–L9 in `07` §3.

## Report back

Put replies in `docs/handoffs/for_cloud_claude/` on a pushed branch.
