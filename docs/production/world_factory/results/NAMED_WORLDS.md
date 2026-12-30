# Named worlds: W001 and W002 references, HX01-HX03 hypotheticals

**Evidence kind: DEMONSTRATED.** W001 and W002 are read-only references to canon: imported or anchored entities are never moved, and every generated layer is marked PROPOSAL. HX01-HX03 are HYPOTHETICAL, not canon.

## HX01 (hypothetical, ocean_platforms)

- Before repair: fail {'clue_shortage': 3, 'dependency_cycle': 1, 'footprint_overlap': 11, 'product_dead_end': 6, 'route_clearance': 1, 'route_through_footprint': 25, 'swept_collision': 6}
- After repair: pass {'product_dead_end': 6} (45 repairs)
- Identity: {'landmark': 'lantern_rig', 'sky': 'green_dawn', 'palette': 'coral_pink', 'soundBed': 'surf_wash', 'signatureVerb': 'steer_tides'}
- Counts: {'regions': 12, 'routes': 15, 'settlements': 3, 'utilities': 2, 'trade': 1, 'history': 8, 'traces': 7, 'species': 4, 'encounters': 7, 'discoveries': 6, 'jobs': 3, 'consequences': 2, 'footprints': 23, 'agents': 5}
- What restoring changes at once: ['Kanee Ward: fabricator back at work', 'Kanee Ward: hydro grower back at work', 'Kanee Ward: smelter back at work', 'Morka Works: fabricator back at work', 'Morka Works: smelter back at work', 'Qika Row: fabricator back at work']
- What a return visit 400 days later shows: ['Kanee Ward: more people (169 -> 221)', 'Morka Works: more people (147 -> 198)', 'Qika Row: fewer people (63 -> 22)', 'util:water: online -> broken', 'news: rationing at Qika Row (day 428)', 'news: rationing at Kanee Ward (day 429)', 'news: rationing at Qika Row (day 429)']

## HX02 (hypothetical, volcanic_foundry)

- Before repair: fail {'clue_shortage': 2, 'footprint_overlap': 4, 'landmark_not_visible': 1, 'moving_conflict': 7, 'route_through_footprint': 36, 'swept_collision': 17}
- After repair: pass {} (57 repairs)
- Identity: {'landmark': 'caldera_forge', 'sky': 'ash_red', 'palette': 'ember_orange', 'soundBed': 'geothermal_hiss', 'signatureVerb': 'reroute_power'}
- Counts: {'regions': 11, 'routes': 14, 'settlements': 4, 'utilities': 3, 'trade': 7, 'history': 10, 'traces': 11, 'species': 4, 'encounters': 4, 'discoveries': 5, 'jobs': 3, 'consequences': 2, 'footprints': 29, 'agents': 13}
- What restoring changes at once: ['pump station lit and humming', 'Yuzel Landing: dock hand back at work', 'relay mast lit and humming']
- What a return visit 400 days later shows: ['Yuzel Landing: steady -> struggling (shutters down, fewer lamps lit)', 'Yuzel Landing: fewer people (199 -> 49)', 'Pelven Ward: thriving -> struggling (shutters down, fewer lamps lit)', 'Pelven Ward: fewer people (132 -> 30)', 'Drasul Works: more people (64 -> 118)', 'Morka Works: thriving -> struggling (shutters down, fewer lamps lit)', 'Morka Works: fewer people (126 -> 29)', 'util:signal: online -> broken']

## HX03 (hypothetical, ice_shelf)

- Before repair: fail {'clue_shortage': 2, 'footprint_overlap': 4, 'product_dead_end': 2, 'route_through_footprint': 23, 'swept_collision': 1}
- After repair: pass {'product_dead_end': 2} (30 repairs)
- Identity: {'landmark': 'ice_cathedral', 'sky': 'aurora_sheet', 'palette': 'frost_cyan', 'soundBed': 'ice_groan', 'signatureVerb': 'map_echoes'}
- Counts: {'regions': 10, 'routes': 13, 'settlements': 2, 'utilities': 2, 'trade': 0, 'history': 6, 'traces': 5, 'species': 4, 'encounters': 6, 'discoveries': 5, 'jobs': 2, 'consequences': 1, 'footprints': 14, 'agents': 3}
- What restoring changes at once: ['pump station lit and humming']
- What a return visit 400 days later shows: ['Zannee Reach: more people (215 -> 398)', 'Reevey Works: more people (124 -> 234)', 'util:water: online -> broken', 'news: market day at Reevey Works (day 416)', 'news: market day at Zannee Reach (day 422)', 'news: market day at Reevey Works (day 422)']

## W001 (canon_reference, flooded_city)

- Before repair: fail {'clue_shortage': 1, 'dependency_cycle': 1, 'footprint_overlap': 14, 'item_off_walkable': 3, 'moving_conflict': 1, 'product_dead_end': 4, 'route_through_footprint': 39, 'swept_collision': 10}
- After repair: fail {'item_off_walkable': 3, 'product_dead_end': 4, 'route_through_footprint': 14} (49 repairs)
- Identity: {'landmark': 'glass_towers', 'sky': 'sodium_haze', 'palette': 'rust_green', 'soundBed': 'industrial_drip', 'signatureVerb': 'reseat_relay'}
- Counts: {'regions': 7, 'routes': 8, 'settlements': 4, 'utilities': 3, 'trade': 4, 'history': 6, 'traces': 5, 'species': 6, 'encounters': 8, 'discoveries': 3, 'jobs': 3, 'consequences': 3, 'footprints': 33, 'agents': 10}
- Report-only findings on canon geometry (14), for a person to check in the editor:
  - `route_through_footprint` conn:CanalRow-Dispatch / hero:DispatchHall {'insideM': 7.78}
  - `route_through_footprint` conn:CanalRow-Dispatch / hero:RelayVault {'insideM': 8.4}
  - `route_through_footprint` conn:Colonnade-CanalRow / hero:RelayVault {'insideM': 6.5}
  - `route_through_footprint` conn:Colonnade-CanalRow / landmark:ColonnadeArch {'insideM': 3.5}
  - `route_through_footprint` conn:Dispatch-Market / hero:DispatchHall {'insideM': 9.47}
  - `route_through_footprint` conn:Plaza-CanalRow / hero:RelayVault {'insideM': 6.99}
  - `route_through_footprint` conn:Plaza-Colonnade / landmark:ColonnadeArch {'insideM': 4.51}
  - `route_through_footprint` conn:Plaza-Colonnade / landmark:GardenTower {'insideM': 12.17}
  - `route_through_footprint` conn:Plaza-Market / landmark:OligarchTower {'insideM': 12.52}
  - `route_through_footprint` conn:Quay-Shipyard / landmark:Crane {'insideM': 11.74}
  - `route_through_footprint` conn:Quay-Shipyard / landmark:QuayCrane {'insideM': 4.87}
  - `route_through_footprint` conn:Shipyard-Dispatch / hero:DispatchHall {'insideM': 1.49}
  - `route_through_footprint` conn:Shipyard-Dispatch / hero:ShipyardOffice {'insideM': 9.49}
  - `route_through_footprint` conn:Shipyard-Dispatch / landmark:Crane {'insideM': 1.24}
- What restoring changes at once: ['Market quarter (proposal): fabricator back at work', 'Shipyard crews (proposal): fabricator back at work', 'Shipyard crews (proposal): hydro grower back at work', 'Canal Row scavengers (proposal): fabricator back at work', 'Canal Row scavengers (proposal): hydro grower back at work', 'Plaza residents (proposal): hydro grower back at work']
- What a return visit 400 days later shows: ['Canal Row scavengers (proposal): fewer people (65 -> 23)', 'Market quarter (proposal): more people (174 -> 228)', 'Plaza residents (proposal): more people (145 -> 203)', 'Shipyard crews (proposal): fewer people (106 -> 18)', 'util:water: online -> broken', 'news: rationing at Canal Row scavengers (proposal) (day 429)', 'news: families leave at Market quarter (proposal) (day 429)', 'news: rationing at Plaza residents (proposal) (day 429)']

## W002 (canon_reference, underground_works)

- Before repair: fail {'clue_shortage': 2, 'footprint_overlap': 6, 'hostile_near_spawn': 1, 'impossible_dependency': 1, 'product_dead_end': 2, 'route_crosses_hazard_unrailed': 4, 'route_through_footprint': 28, 'swept_collision': 2}
- After repair: pass {'product_dead_end': 2} (43 repairs)
- Identity: {'landmark': 'light_shaft', 'sky': 'cavern_glow', 'palette': 'ink_blue', 'soundBed': 'cave_echo', 'signatureVerb': 'restart_pumps'}
- Counts: {'regions': 8, 'routes': 13, 'settlements': 1, 'utilities': 2, 'trade': 0, 'history': 8, 'traces': 7, 'species': 1, 'encounters': 2, 'discoveries': 4, 'jobs': 2, 'consequences': 2, 'footprints': 10, 'agents': 2}
- What a return visit 400 days later shows: ['Pump crew camp (proposal): fewer people (114 -> 49)', 'news: families leave at Pump crew camp (proposal) (day 424)', 'news: families leave at Pump crew camp (proposal) (day 427)', 'news: rationing at Pump crew camp (proposal) (day 429)']
