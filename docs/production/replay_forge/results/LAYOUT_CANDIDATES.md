# ToxicCity: the 16 advisory candidates from PR 140

Advisory only. Predictions come from the worldspec and builder code, not from a baked scene. Coordinates, corners, bounds and spec lines are in `layout_candidates.json`.

| id | PR 140 inside m | exact centreline inside m | clear left / right m | railing inside m | prediction |
|---|---|---|---|---|---|
| `W001-CONN-CanalRow-Dispatch-X-DispatchHall` | 7.78 | 0.3 | 0 / 2.36 | 5.72 | look first |
| `W001-CONN-CanalRow-Dispatch-X-RelayVault` | 8.4 | 5.41 | 0 / 0 | 7.2 | look first |
| `W001-CONN-Colonnade-CanalRow-X-ColonnadeArch` | 3.5 | 1.0 | 1.5 / 1.45 | 0.0 | probably harmless, blocks the straight line |
| `W001-CONN-Colonnade-CanalRow-X-RelayVault` | 6.5 | 4.01 | 0 / 0 | 0.0 | probably harmless, blocks the straight line |
| `W001-CONN-Dispatch-Market-X-DispatchHall` | 9.47 | 1.71 | 0 / 2.15 | 0.0 | probably harmless, blocks the straight line |
| `W001-CONN-Plaza-CanalRow-X-RelayVault` | 6.99 | 4.5 | 0 / 0 | 9.0 | look first |
| `W001-CONN-Plaza-Colonnade-X-ColonnadeArch` | 4.51 | 1.29 | 1.21 / 1.09 | 0.0 | probably harmless, blocks the straight line |
| `W001-CONN-Plaza-Colonnade-X-GardenTower` | 12.17 | 5.02 | 0.0 / 0.04 | 0.0 | probably harmless, blocks the straight line |
| `W001-CONN-Plaza-Market-X-OligarchTower` | 12.52 | 2.24 | 0 / 2.38 | 0.0 | probably harmless, blocks the straight line |
| `W001-CONN-Quay-Shipyard-X-Crane` | 11.74 | 4.48 | 0 / 0.35 | 3.44 | look first |
| `W001-CONN-Quay-Shipyard-X-QuayCrane` | 4.87 | 0.0 | 0 / 3.65 | 2.81 | look first |
| `W001-CONN-Shipyard-Dispatch-X-Crane` | 1.24 | 0.0 | 8.0 / 8.0 | 0.0 | likely false alarm |
| `W001-CONN-Shipyard-Dispatch-X-DispatchHall` | 1.49 | 0.0 | 8.0 / 8.0 | 0.0 | likely false alarm |
| `W001-CONN-Shipyard-Dispatch-X-ShipyardOffice` | 9.49 | 0.0 | 0 / 7.5 | 0.0 | likely false alarm |
| `W001-ITEM-artifact_half_b` | - | - | - | - | likely false alarm |
| `W001-ITEM-waker_log_flats` | - | - | - | - | likely false alarm |

## Why each one

- **`W001-CONN-CanalRow-Dispatch-X-DispatchHall`** (look first)
  - Look: 5.7 m of 1.1 m high railing lies inside the footprint.
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the building stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Dispatch's own ground pad, where buildings are expected.
  - May be a false alarm: 2.4 m of the slab's own width stays clear beside it.
- **`W001-CONN-CanalRow-Dispatch-X-RelayVault`** (look first)
  - Look: 7.2 m of 1.1 m high railing lies inside the footprint.
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the building stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on CanalRow's own ground pad, where buildings are expected.
  - May be a false alarm: up to 9.0 m of district ground is clear on one side of it.
- **`W001-CONN-Colonnade-CanalRow-X-ColonnadeArch`** (probably harmless, blocks the straight line)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Colonnade's own ground pad, where buildings are expected.
  - May be a false alarm: 1.5 m of the slab's own width stays clear beside it.
- **`W001-CONN-Colonnade-CanalRow-X-RelayVault`** (probably harmless, blocks the straight line)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the building stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on CanalRow's own ground pad, where buildings are expected.
  - May be a false alarm: up to 9.0 m of district ground is clear on one side of it.
  - May be a false alarm: it is an enterable building with a 1.4 m door on its Zn wall.
- **`W001-CONN-Dispatch-Market-X-DispatchHall`** (probably harmless, blocks the straight line)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the building stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Dispatch's own ground pad, where buildings are expected.
  - May be a false alarm: 2.1 m of the slab's own width stays clear beside it.
  - May be a false alarm: it is an enterable building with a 1.4 m door on its Zn wall.
- **`W001-CONN-Plaza-CanalRow-X-RelayVault`** (look first)
  - Look: the raised slab (y 2.0 to 3.0) passes through the building's volume (y 0 to 5.0).
  - Look: 9.0 m of 1.1 m high railing lies inside the footprint.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on CanalRow's own ground pad, where buildings are expected.
  - May be a false alarm: up to 9.0 m of district ground is clear on one side of it.
- **`W001-CONN-Plaza-Colonnade-X-ColonnadeArch`** (probably harmless, blocks the straight line)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Colonnade's own ground pad, where buildings are expected.
  - May be a false alarm: 1.2 m of the slab's own width stays clear beside it.
- **`W001-CONN-Plaza-Colonnade-X-GardenTower`** (probably harmless, blocks the straight line)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Plaza's own ground pad, where buildings are expected.
  - May be a false alarm: up to 18.5 m of district ground is clear on one side of it.
- **`W001-CONN-Plaza-Market-X-OligarchTower`** (probably harmless, blocks the straight line)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Plaza's own ground pad, where buildings are expected.
  - May be a false alarm: 2.4 m of the slab's own width stays clear beside it.
- **`W001-CONN-Quay-Shipyard-X-Crane`** (look first)
  - Look: 3.4 m of 1.1 m high railing lies inside the footprint.
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Shipyard's own ground pad, where buildings are expected.
  - May be a false alarm: up to 13.8 m of district ground is clear on one side of it.
- **`W001-CONN-Quay-Shipyard-X-QuayCrane`** (look first)
  - Look: 2.8 m of 1.1 m high railing lies inside the footprint.
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Quay's own ground pad, where buildings are expected.
  - May be a false alarm: 3.6 m of the slab's own width stays clear beside it.
- **`W001-CONN-Shipyard-Dispatch-X-Crane`** (likely false alarm)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the landmark stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Shipyard's own ground pad, where buildings are expected.
  - May be a false alarm: 8.0 m of the slab's own width stays clear beside it.
- **`W001-CONN-Shipyard-Dispatch-X-DispatchHall`** (likely false alarm)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the building stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Dispatch's own ground pad, where buildings are expected.
  - May be a false alarm: 8.0 m of the slab's own width stays clear beside it.
  - May be a false alarm: it is an enterable building with a 1.4 m door on its Zn wall.
- **`W001-CONN-Shipyard-Dispatch-X-ShipyardOffice`** (likely false alarm)
  - May be a false alarm: the slab's top is ground level (y 0.0), so it is the floor the building stands on, not a solid cutting it.
  - May be a false alarm: the slab runs anchor to anchor, and its last stretch lies on Shipyard's own ground pad, where buildings are expected.
  - May be a false alarm: 7.5 m of the slab's own width stays clear beside it.
  - May be a false alarm: it is an enterable building with a 1.4 m door on its Zn wall.
- **`W001-ITEM-artifact_half_b`** (likely false alarm)
  - May be a false alarm: RingCityBuilder builds a 190 m mudflat disc with a collider under this point; the spec scan cannot see it.
  - May be a false alarm: FlatsSiteAuthor puts the crashed skiff at radius 175 m, bearing 30 degrees, on purpose (docs/HANDOFF.md, B5).
- **`W001-ITEM-waker_log_flats`** (likely false alarm)
  - May be a false alarm: RingCityBuilder builds a 190 m mudflat disc with a collider under this point; the spec scan cannot see it.
  - May be a false alarm: FlatsSiteAuthor puts the crashed skiff at radius 175 m, bearing 30 degrees, on purpose (docs/HANDOFF.md, B5).
