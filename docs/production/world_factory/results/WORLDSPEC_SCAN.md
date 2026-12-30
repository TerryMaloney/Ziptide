# Read-only spatial scan of docs/worldspecs

**Evidence kind: DEMONSTRATED on canon data, at layout level.** The scan models each connection the way CityBuilder.BuildConnection builds it (one straight slab, anchor to anchor, `width` wide), hero buildings as their footprint, landmarks as `width` x `width` boxes. It cannot see doors, interiors, slab height against a tall landmark's base, or anything a patcher adds later, so every row is a candidate for an editor look, not a confirmed defect. Nothing was changed.

## docs/worldspecs/ToxicCity.spec.json

| code | severity | subjects | measured |
|---|---|---|---|
| route_through_footprint | fail | conn:CanalRow-Dispatch / hero:DispatchHall | {'insideM': 7.78} |
| route_through_footprint | fail | conn:CanalRow-Dispatch / hero:RelayVault | {'insideM': 8.4} |
| route_through_footprint | fail | conn:Colonnade-CanalRow / hero:RelayVault | {'insideM': 6.5} |
| route_through_footprint | fail | conn:Colonnade-CanalRow / landmark:ColonnadeArch | {'insideM': 3.5} |
| route_through_footprint | fail | conn:Dispatch-Market / hero:DispatchHall | {'insideM': 9.47} |
| route_through_footprint | fail | conn:Plaza-CanalRow / hero:RelayVault | {'insideM': 6.99} |
| route_through_footprint | fail | conn:Plaza-Colonnade / landmark:GardenTower | {'insideM': 12.17} |
| route_through_footprint | fail | conn:Plaza-Colonnade / landmark:ColonnadeArch | {'insideM': 4.51} |
| route_through_footprint | fail | conn:Plaza-Market / landmark:OligarchTower | {'insideM': 12.52} |
| route_through_footprint | fail | conn:Quay-Shipyard / landmark:Crane | {'insideM': 11.74} |
| route_through_footprint | fail | conn:Quay-Shipyard / landmark:QuayCrane | {'insideM': 4.87} |
| route_through_footprint | fail | conn:Shipyard-Dispatch / hero:ShipyardOffice | {'insideM': 9.49} |
| route_through_footprint | fail | conn:Shipyard-Dispatch / landmark:Crane | {'insideM': 1.24} |
| route_through_footprint | fail | conn:Shipyard-Dispatch / hero:DispatchHall | {'insideM': 1.49} |
| item_off_walkable | info | collectible:artifact_half_b | {'pos': [151.6, 87.5]} |
| item_off_walkable | info | collectible:waker_log_flats | {'pos': [148.4, 84.6]} |
