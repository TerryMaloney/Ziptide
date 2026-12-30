# 04 · Spatial intelligence

**Goal:** characters, creatures, buildings, machinery and player routes never intersect, and when a layout says
they would, a tool says where, and fixes it if the thing is not canon.

## 1. Where this sits next to PR #139

PR #139's motion checker works on joints in one clip: foot slide, penetration of axis-aligned colliders, reach,
hand-offs, bone stretch, joint limits. It takes an `environment` block (`floorY` + colliders with `allowJoints`)
but has no source for real set dressing. This pack adds the **layout level** and the bridge:

| Level | Tool | Sees |
|---|---|---|
| layout (metres, plan view) | `tools/world_factory/spatial.py` | footprints, corridor slabs, hazards, zones, items, moving agents |
| joint (per clip) | PR #139 `tools/motion_qa_check.py` | bones, contacts, props, colliders |
| pixels (per capture) | PR #138 `tools/visual_qa_check.py` | whether it shows, one eye or both |

`spatial.export_motion_environment()` writes PR #139's `environment` block from any region's footprints, so a
Dispatch clerk clip can be checked against the real DispatchHall and nearby buildings instead of hand-typed boxes.
[DEMO] Shape is tested against #139's field names (`test_motion_environment_matches_pr139_shape`). Running #139's
checker on it waits until #139 is reviewed (this branch is off `main`).

## 2. Checks (all report-only; repair only on non-pinned things)

| Code | What it asks | How |
|---|---|---|
| `footprint_overlap` | do two solid footprints share floor? | AABB overlap above 5 cm, minus contact exceptions |
| `route_through_footprint` | does a walkway slab run through a solid footprint? | **swept volume**: the slab is the segment swept by half its width (CityBuilder builds exactly that slab [REPO-1]); Liang–Barsky clip against each footprint |
| `route_crosses_hazard_unrailed` | does a ground slab cross a hazard with no railings? | clip against hazard rects; railings exist only on elevated, bridge or tier > 0 (CityBuilder) |
| `route_clearance` | can the widest agent that uses this route pass with margin? | width ≥ 2 × (agent radius + 0.3 m); carts 0.9 m, NPCs 0.3 m, player 0.25 m [INF] |
| `hostile_near_spawn` | is a hostile zone within the safe radius of the landing point? | circle distance |
| `zone_center_in_hazard` | do creatures spawn inside acid or water (not on a deck)? | point in rect |
| `item_off_walkable` | is an item outside every district, region, deck and corridor? | info only: other terrain may cover it |
| `swept_collision` | does a moving agent's path cut through a building? | the path swept by the agent radius, against footprints, excluding the agent's own start and end buildings |
| `moving_conflict` | do two agents occupy the same space at the same time? | sample both paths every 0.5 s over 120 s; minimum distance below summed radii |
| `footprint_on_hazard` | does a building stand in a hazard without a stilts rule? | stilts allowed for flooded, marsh, ocean and canopy archetypes |

Self-collision of a body is #139's `joint_limit` and `bone_stretch`; this pack does not duplicate it.

## 3. Procedural repair

| Defect | Repair (deterministic) |
|---|---|
| overlap, on hazard | nudge the later id outward on a golden-angle spiral until clear of footprints, slabs and hazards |
| slab through footprint | move the footprint if it can move; otherwise add a detour waypoint to the route |
| unrailed hazard crossing | make the slab a railed bridge |
| clearance | widen to the minimum |
| hostile at spawn, zone in hazard | move the zone to the farthest reachable region of its habitat |
| swept collision | **re-plan** the agent path with grid A* around footprints inflated by radius + a cell margin, then string-pull (the layout-level stand-in for a navmesh query; Recast erodes walkable area by agent radius [LU20]) |
| moving conflict | delay the later agent in 3 s steps until the pair is clear (contact exceptions skip planned meetings such as a hand-off at a stall) |

[DEMO] In 100 raw worlds: 2,260 slab-through-footprint findings in 100 worlds, 725 overlaps in 99, 1,041 swept
collisions in 98, 229 moving conflicts in 42; after repair, zero of each. The generator is deliberately cheap
(one placement try, three-sample crossing test), so these counts measure the architecture "generate cheap,
validate everything, repair deterministically", not a careful placer.

## 4. Demonstrated on canon data (read-only): ToxicCity.spec.json

`world_factory_check.py worldspec-scan` imports the real W001 worldspec at its real coordinates and runs the
layout checks without changing anything (`results/WORLDSPEC_SCAN.md`). [DEMO] It reports **14 places where a
connection slab, modelled exactly as CityBuilder builds it, runs through a hero building or landmark footprint**,
for example:

- `conn:CanalRow-Dispatch`, `conn:Colonnade-CanalRow` and `conn:Plaza-CanalRow` all start inside **RelayVault**,
  because RelayVault sits on the CanalRow district anchor (local 0,0,0) and every connection starts at the anchor.
- `conn:Plaza-Market` crosses the base of **OligarchTower** (6 m wide box at Plaza local 9,0,6) for about 12 m.
- `conn:Shipyard-Dispatch` runs about 9.5 m inside **ShipyardOffice**.

And 2 collectibles (`artifact_half_b`, `waker_log_flats`, around x 150, z 85) that sit outside every district and
corridor this layout knows about; walkable only if the experience terrain or another builder covers them.

These are **candidates for an editor look, not confirmed defects**: the scan cannot see doors, interiors, whether a
slab at walkway height passes under or into a tall landmark, or anything a patcher adds later. If they are real,
the fixes are small spec edits (offset a hero building from its district anchor, or bend a connection), and they
belong to whoever owns the WorldSpec and the editor. Nothing in canon was changed.

## 5. Semantic placement and dynamic obstacles (what is next)

- **Semantic rules** [SPEC]: stalls face a route within 6 m; machines sit within reach of their utility line; no
  placement inside the spawn safe radius; benches not facing walls. The record already has the fields (`kind`,
  `region`, `routes`); each rule is a few lines in `validate.py`.
- **Dynamic obstacles** [DEMO for carts and NPC walkers]: the moving-conflict check works on any time-parameterised
  path, so a crane arm, a moving platform or a drone patrol is one more agent record.
- **Contact exceptions** [DEMO]: pairs that are meant to touch (a hand-off at a stall, an NPC inside its own
  house) are listed in `contactExceptions` or `allowInside`, the same idea as #139's `allowJoints`.
