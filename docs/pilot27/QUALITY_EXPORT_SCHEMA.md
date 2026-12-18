# Quality export contract (`ziptide.quality_export.v1`)

This is what GPT's local scene exporter and runtime telemetry need to write so the Pilot 27
validators can run on real Ziptide content instead of fixtures. One JSON file can hold any subset
of the sections; the gate runs only the sections it finds.

```json
{
  "schema": "ziptide.quality_export.v1",
  "scene": "W001_HomeCanal",
  "provenance": {
    "input_kind": "scene_export",
    "source_commit": "<git HEAD of C:\\Ziptide-gpt>",
    "worktree_fingerprint": "<python3 tools/forge_provenance ... or tools/forge_quality evidence>",
    "worktree_dirty": true,
    "unity_version": "6000.2.9f1",
    "scene_hashes": {"Assets/Ziptide/Scenes/W001_HomeCanal.unity": "<sha256>"},
    "exporter": "QualityExport.cs vN",
    "apk_sha256": null
  },
  "human_scale": { "...": "see below" }
}
```

## `provenance.input_kind` decides the strongest claim a report can make

| input_kind | Highest verification method | Written by |
|---|---|---|
| `fixture` (default) | synthetic_fixture | hand-built test data |
| `source` | static_source_analysis | parsing files in git without Unity |
| `scene_export` | exported_scene_analysis | GPT's exporter reading a scene in the editor |
| `editor_run` | unity_execution | play mode or batch-mode run in Unity |
| `apk` | packaged_apk | build pipeline on a packaged APK (needs `apk_sha256`) |
| `headset_log` | headset_telemetry | `ZIPTIDE:` log lines pulled from the Quest |
| `acceptance_record` | human_acceptance | Terry's own written acceptance |

A document may claim less than its input kind allows, never more. Only `human_acceptance` can
close a headset complaint (`evidence.can_close_headset_complaint`).

## `human_scale` section

All positions are Unity world metres, Y up. `colliders`, `rules` and `player_profiles` sit at the
top level of the document (shared with other sections); the element lists sit under `human_scale`.
Boxes are upright with an optional yaw in degrees. `kind` is `solid`, `walkable`, `water`,
`trigger`, `ui` or `visual` (the last two are ignored by clearance checks).

```json
{
  "colliders": [
    {"name": "Corridor_WallL", "center": [-0.85,1.5,5.25], "size": [0.3,3,10.5], "yaw": 0, "kind": "solid"}
  ],
  "rules": {"small_vehicle_gate": {"door_width": 0.85, "provisional": false}},
  "player_profiles": [{"id": "tall_adult", "stature": 1.98}],
  "human_scale": {
    "profiles": ["child", "average_adult", "tall_adult_equipped", "seated_player"],
    "doors": [{"id": "MK2_CrewDoor", "center": [0,0,10.5], "yaw": 0,
               "clear_width": 1.2, "clear_height": 2.2, "classification": "interior"}],
    "boarding_gates": [{"id": "Skiff_BoardingGate", "classification": "small_vehicle_gate",
                        "center": [6,0,8], "yaw": 0}],
    "corridors": [{"id": "MK2_SpineCorridor", "path": [[0,0,0.5],[0,0,9.8]]}],
    "stairs": [{"id": "MK2_DeckStair", "bottom": [3,0,0], "top": [3,2.5,4], "hand_height": 0.9}],
    "ramps": [{"id": "CargoRamp", "path": [[6,0,-1.5],[6,0,0],[6,0.9,8.0],[6,0.95,10.0]]}],
    "controls": [{"id": "Helm_Throttle", "position": [0,1.1,11.75], "hands": "either",
                  "max_lean": 0.3, "own_colliders": ["Helm_Throttle_Body"],
                  "operator_points": [{"id": "helm_stand", "position": [0,0,11.3], "posture": "standing"}]}],
    "turning_spaces": [{"id": "CrewDoor_Approach", "position": [0,0,9.8]}],
    "moving_doors": [{"id": "MK2_CrewDoor_Leaf", "kind": "swing", "hinge": [-0.65,0,10.5],
                      "leaf_width": 1.3, "height": 2.3, "yaw_closed": 0, "open_angle": -100,
                      "frame_colliders": ["Corridor_WallL", "Corridor_WallR"],
                      "standing_zones": [{"name": "CrewDoor_UseSpot", "center": [0,1,9.9],
                                          "size": [0.8,2,0.6], "kind": "trigger"}]}],
    "climb_crests": [{"id": "Shanty_Climb_03", "holds": [[10,0.5,0],[10,1.0,0],[10,1.5,0]],
                      "top_edge": [10,3.0,0.1], "approach": [0,0,1], "top_depth": 1.0}]
  }
}
```

- Leave `clear_width` / `clear_height` out and the validator measures them from `colliders`
  (the report says `from colliders` vs `measured`).
- A sliding door uses `"kind": "slide"` and `slide_vector` instead of `open_angle`.
- `hands` is `either`, `both`, `left` or `right`. `posture` on an operator point is `standing`
  or `seated`; seated points are checked only with seated profiles and vice versa.
- `colliders` should be the **physics** colliders the player body actually meets
  (CharacterController / capsule layers), not render meshes.
- `classification` is per element (`interior`, `small_vehicle_gate`, `outdoor`); it chooses the
  rule set. Doors default to `interior`, boarding gates to `small_vehicle_gate`.

## What GPT's exporter needs to do

1. Walk the scene for colliders on the player-blocking layers and write each as an upright box
   (bounds in world space plus yaw when the collider is rotated only about Y).
2. Write doors, gates, corridors, stairs, ramps, controls, turning spaces, moving doors and climb
   crests from the markers the scene already has (interactables, door animators, climb volumes),
   or from a small `QualityMarker` component where none exist. Do not invent sizes.
3. Fill `provenance` from the actual checkout, including `worktree_dirty`.
4. Run `python3 tools/forge_quality_gate.py check export.json --json-out report.json`.

## `skiff_runs` section

```json
"skiff_runs": {
  "vehicle": {"vehicle_id": "tide_skiff", "hover_height": 0.5, "hull_size": [1.25, 0.9, 2.62],
              "seat_local": [0, 0.55, -0.2], "seated_eye_above_seat": 0.75},
  "colliders": [{"name": "Canal_Water", "center": [0,-0.5,20], "size": [6,1,40], "kind": "water"}],
  "docks": [{"id": "Dock_A", "position": [-1.5,0,3]}],
  "limits": {"waterline_tolerance": 0.15},
  "runs": [{"name": "bridge_pass", "dt_group": "optional: runs to compare across frame times",
            "ticks": [{"t": 0.028, "dt": 0.028, "pos": [0,0.5,2.1], "yaw": 0, "state_pos": [0,0.5,2.1],
                       "rider_eye": [0,1.8,1.9], "authority": "water", "speed": 0.3, "throttle": 1,
                       "controller": true, "mounted": true}]}]
}
```

Water must be exported as `kind: water` boxes (the canal surface collider or trigger). Events go on
a tick: `"event": "dismount"` with `"exit_point"`, `"event": "recover"` with `"recover_to"`.

## `ship_runs` section

```json
"ship_runs": {
  "ship": {
    "id": "MK2", "hull": {"name": "Hull", "center": [0,1.5,0], "size": [4,3,10]},
    "interior_colliders": [{"name": "Wall_Port", "center": [-1.9,1.5,0], "size": [0.2,3,10]}],
    "seats": [{"id": "pilot", "local": [0,0,2.9], "eye_local": [0,1.22,2.9]}],
    "controls": [{"id": "Helm_Throttle", "local": [0.3,1.0,3.3]}],
    "equipment": [{"name": "Crate_A", "center": [0.4,0.4,-3], "size": [1,0.8,1]}],
    "landed_pose": {"ship_pos": [0,0.93,0], "ship_yaw": 0},
    "ramps": [{"id": "Stern_Ramp", "hinge": [0,0,-5], "length": 3, "width": 2, "closed_angle": 90,
               "open_angle": -18, "direction": -1, "frame_colliders": ["Ceiling","Deck"]}],
    "dock_approaches": [{"id": "Shipyard_Pad", "poses": [{"ship_pos": [0,12,-20], "ship_yaw": 0}],
                         "allowed_contacts": ["Ground"]}],
    "cranes": [{"id": "Cargo_Crane", "load_size": [1,1,1], "load_path": [[6,6,-9],[0,1.5,-9]],
                "ship_pose": {"ship_pos": [0,0.93,0], "ship_yaw": 0}, "allowed_contacts": ["Ground"]}]
  },
  "world_colliders": [{"name": "Ground", "center": [0,-0.5,0], "size": [60,1,60], "kind": "walkable"}],
  "runs": [{"name": "takeoff", "ticks": [{"t": 1.01, "dt": 0.0139, "mode": "flying", "ship_pos": [0,0.95,0.01],
            "ship_yaw": 0, "controls": {"Helm_Throttle": [0.3,1.95,3.31]},
            "helm": {"control": "Helm_Throttle", "grip": true, "held": true},
            "rider": {"seat": "pilot", "eye": [0,2.17,2.91]}, "events": [],
            "passengers": [{"id": "Crew_Mara", "profile": "tall_adult_equipped", "pos": [0.8,0.95,-0.99]}]}]}]
}
```

Ship-local coordinates: X right, Y up, Z toward the bow, origin at deck level. `seats[].local` is
the floor point under the seat. Passengers can give `local` (ship frame) or `pos` (rig frame);
`"moving": true` while they walk.

## `journey` section

The critical path as data. One object, or a list of them. See `JOURNEY.md` for what each check means.
Every step and link should carry `source`: the file (asset, script or design doc) it was read from.

```json
"journey": {
  "id": "first_hour",
  "start": {"location": "W000_ship", "flags": [], "items": []},
  "items": {
    "artifact_half_a": {"form": "holdable", "critical": true,
                        "witness_flag": "ARTIFACT_HALF_A", "spent_flag": "ARTIFACT_JOINED"}
  },
  "persistence": {"flags": "at_save_points", "items_on_reload": ["artifact_half_a"],
                  "items_on_travel": "holster_only", "reload_location": "saved"},
  "steps": [{"id": "salvage_find", "at": "SpaceLane", "kind": "pickup",
             "requires_flags": [], "forbid_flags": ["ARTIFACT_HALF_A"],
             "requires_items": [], "requires_held": [], "forbid_items": [],
             "consumes_items": [], "grants_flags": ["ARTIFACT_HALF_A"], "clears_flags": [],
             "grants_items": ["artifact_half_a"], "removes_items": [],
             "critical": true, "guidance": "FindGlow beacon", "saves": false,
             "reward": false, "reward_persists": "at_save_points", "repeatable": false,
             "hazard": false, "dev_only": false,
             "source": "SpaceSalvageItemRuntime.cs"}],
  "travel": [{"id": "lane_to_city", "from": "SpaceLane", "to": "W001",
              "requires_flags": ["ARTIFACT_HALF_A"], "forbid_flags": [], "requires_items": [],
              "autosave": true, "dev_only": false, "source": "W000_DriftInExit_WorldPack.asset"}],
  "objectives": [{"id": "find_the_hum", "shown_when_flags": ["ARTIFACT_HALF_A"],
                  "hidden_when_flags": [], "completed_by_flag": "ARTIFACT_HALF_B",
                  "guidance": "contract on the Dispatch board"}],
  "milestones": [{"id": "orbital_salvage", "flag": "ARTIFACT_HALF_A"}],
  "allowed_out_of_order": [["toxic_city_job", "second_half"]],
  "goal_flag": "W002_COMPLETE",
  "max_states": 200000
}
```

| Field | Meaning |
|---|---|
| `items.*.form` | `holdable`: a grabbable object exists; `abstract`: only a flag or an inventory entry |
| `items.*.witness_flag` / `spent_flag` | flag that says it was found / flag that says it was legitimately used up |
| `persistence.flags` | `at_save_points` (flags saved on `saves` steps and autosaving travel) or `immediate` |
| `persistence.items_on_reload` | `none`, `all`, or the list of item ids the profile keeps |
| `persistence.items_on_travel` | `all` or `holster_only` (a hand-held item can be left behind) |
| `steps.*.requires_held` | items that must be in a hand, not only owned; needs `form: holdable` |
| `steps.*.hazard` | an accident, such as dropping an item in the canal; never chosen on purpose |
| `steps.*.dev_only` + `available_in` + `writes_profile` + `separate_profile` | development shortcuts |
| `milestones` | in design order; the last one's flag is the goal unless `goal_flag` is set |

## `rooms` section

```json
"rooms": {
  "id": "pump_works", "entry": "Dock",
  "rooms": [{"id": "Control", "purpose": "pump controls", "optional": false, "accessible": true,
             "payoff": "",
             "interactions": [{"id": "pump_valve", "critical": true,
                               "approach": {"reachable": true, "stand_points": 3, "reason": null},
                               "exit": {"reachable": true, "reason": null}}]}],
  "connections": [{"from": "Dock", "to": "Hall", "two_way": true}]
}
```

`two_way` defaults to true; mark drops, one-way doors and closing gates `false`. `optional` defaults to
true; an optional dead end needs a `payoff`. `approach` and `exit` come from the human-scale checks on the
real scene (`stand_points` is how many valid standing spots reach the interaction).

## `interface` section

```json
"interface": {
  "id": "dock_hub",
  "viewpoints": [[0, 1.63, 2.0]],
  "thresholds": {"min_ray_angle_deg": 1.5, "min_touch_size": 0.03, "contact_reach": 0.63},
  "geometry": [{"name": "Crate_Stack", "center": [0.2, 1.2, 6.4], "size": [1.6, 2.4, 0.6], "kind": "solid"}],
  "elements": [
    {"id": "door_label_W002", "kind": "text", "label": "W002 DRY CISTERN", "owner": "WorldTravelStation",
     "position": [0, 2.3, 5], "right": [1, 0, 0], "up": [0, 1, 0], "lossy_scale": [1, 1, 1], "double_sided": true,
     "approach": [[0, 1.63, 2.0]]},
    {"id": "dev_menu", "kind": "panel", "role": "dev_warp_menu", "owner": "DevMenu", "active_in": ["development"],
     "follows_player": true, "dismiss": "gesture", "position": [-1.2, 1.6, 3.5], "right": [0.8, 0, 0.6], "up": [0, 1, 0]},
    {"id": "dock_arrow", "kind": "symbol", "position": [1.5, 2, 5], "glyph_dir": [1, 0, 0], "points_to": [8, 1, 5]},
    {"id": "punch_it", "kind": "control", "label": "PUNCH IT", "owner": "ShipCastOffRuntime",
     "interaction": {"modes": ["contact", "ray"], "volume": {"center": [0.3, 1.2, 2.45], "size": [0.12, 0.12, 0.12]},
                     "feedback": {"hover": ["outline"], "activate": ["visual", "haptic"]},
                     "repeatable": true, "cooldown_s": 0}}
  ],
  "events": [{"t": 1.02, "control": "punch_it", "kind": "activate"}],
  "hud": {"id": "right_arm_hud", "arm": "right",
          "configs": [{"id": "game", "display_axis": "+y", "text_right_axis": "-z", "text_up_axis": "+x",
                       "on_angle": 40, "off_angle": 55, "gaze_on_angle": 20, "gaze_off_angle": 35,
                       "dwell_s": 0.12, "hold_s": 0.25, "max_distance": 0.75, "max_elevation_deg": 10,
                       "source": "where the values were read"}],
          "limits": {"activation_latency_s": 0.35, "min_visible_s": 0.4},
          "trajectories": [{"name": "ladder", "activity": "climbing a ladder", "intent": [],
                            "samples": [{"t": 0, "head": [0, 1.63, 0], "head_fwd": [0, 0, 1], "wrist": [0.2, 1.1, 0.4],
                                         "wrist_right": [1, 0, 0], "wrist_up": [0, 1, 0]}]}]}
}
```

- `right`/`up` are `transform.TransformVector(Vector3.right / Vector3.up)`: world axes with scale, so negative scale shows.
- `modes`: `ray`, `poke`, `contact` (a strike), `grab`. Only list modes an interactor on the real rig can use.
- `events.kind`: `hover_enter`, `hover_exit`, `select_enter`, `select_exit`, `select_rejected`, `activate`, `enabled`,
  `disabled`, `feedback` (with `channel`).
- HUD axes are wrist-local (`+x`, `-y`, ... or a vector); wrist forward is cross(right, up) as Unity computes it.
  `intent` lists `{"kind": "look", "from", "settled", "to"}` spans; anything shown outside a look counts as false.

## `performance_inventory` (batch 5)

```json
{
  "performance_inventory": {
    "id": "ToxicCity", "scene": "Assets/Ziptide/Scenes/ToxicCity.unity",
    "targets": {"tris": 150000, "materials": 60, "renderers": 900, "lights": 1, "texture_mb": 128},
    "reported_totals": [{"source": "audit run name", "tris": 202718, "materials": 114, "renderers": 1736}],
    "meshes": {"<guid>:<id>": {"name": "Win_Quad", "tris": 12, "vertices": 24}},
    "materials": {"<guid>:<id>": {"name": "City_408CBF", "shader": "Universal Render Pipeline/Lit",
                                  "render_queue": -1, "keywords": [], "instancing": false, "transparent": false,
                                  "properties": {"_Surface": 0}, "colors": {"_BaseColor": [0.25, 0.55, 0.75, 1]},
                                  "textures": {"_BaseMap": "<guid>"}}},
    "textures": {"<guid>": {"name": "FacadeAtlas", "width": 2048, "height": 2048, "format": "ASTC_6x6", "mips": true}},
    "renderers": [{"path": "__TOXIC_CITY_ROOT/District_Market/Win_001", "mesh": "<guid>:<id>",
                   "materials": ["<guid>:<id>"], "static": true, "lod_group": null, "lod_level": 0,
                   "position": [12, 8, 40], "bounds_size": [1, 1.2, 0.1], "kind": "MeshRenderer", "runtime": false}],
    "lights": [{"path": "Directional Light", "type": "directional", "mode": "realtime", "shadows": "soft", "range": 10}],
    "effects": [{"path": "__TOXIC_RIVERS/Flow_01", "kind": "particles", "max_particles": 500, "culling": "pause"}],
    "colliders": [{"path": "__TOXIC_RIVERS/RiverBed", "type": "mesh", "mesh": "<guid>:<id>", "tris": 12000,
                   "convex": false, "moving": false}]
  }
}
```

- Rows with `"active": false` are left out of every total, as the audit leaves out inactive objects.
- A renderer with `"mesh": null` (particle, line, trail) counts as a renderer with no triangles.
- `materials` equivalence is decided by `signature` if the exporter gives one, else by shader, queue,
  keywords, properties, colours and textures. A material with none of those is never called equivalent.
- `runtime: true` keeps a renderer out of combine suggestions (moved, toggled, animated or flickering).
- `limits` may override any value in `performance.DEFAULTS`.
- `tools/forge_quality_gate.py scene-inventory` writes this section from a committed `.unity` file
  (`input_kind: source`); see `PERFORMANCE.md` for what that parse cannot see.
