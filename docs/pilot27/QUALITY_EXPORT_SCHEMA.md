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

All positions are Unity world metres, Y up. Boxes are upright with an optional yaw.

```json
"human_scale": {
  "classification_default": "interior",
  "profiles": ["child", "average_adult", "tall_adult_equipped", "seated_player"],
  "player_profiles": {"tall_adult": {"stature": 1.98}},
  "rules": {"small_vehicle_gate": {"door_width": 0.85}},
  "colliders": [
    {"name": "Wall_L", "center": [0,1.5,0], "size": [0.2,3,10], "yaw": 0, "kind": "solid"}
  ],
  "doors": [
    {"name": "CrewDoor", "classification": "interior", "center": [0,0,4], "forward": [0,0,1],
     "width": 1.2, "height": 2.2}
  ],
  "boarding_gates": [ {"name": "SkiffGate", "classification": "small_vehicle_gate", "center": [2,0,1], "forward": [1,0,0]} ],
  "corridors": [ {"name": "Spine", "path": [[0,0,0],[0,0,12]], "classification": "interior"} ],
  "stairs": [ {"name": "Companionway", "bottom": [3,0,2], "top": [3,2.6,5.5]} ],
  "ramps": [ {"name": "CargoRamp", "points": [[0,0,0],[0,0.4,3],[0,1.2,6]], "width": 2.0} ],
  "controls": [
    {"name": "Helm_Throttle", "position": [0,1.0,12.4], "operator": [0,0,11.3],
     "operator_facing": [0,0,1], "posture": "standing", "hands": "either"}
  ],
  "turning_spaces": [ {"name": "Galley", "center": [0,0,9.8]} ],
  "moving_doors": [
    {"name": "Hatch", "type": "swing", "hinge": [0.6,0,4], "closed_dir": [-1,0,0],
     "open_angle": 100, "width": 1.2, "height": 2.2, "frame": ["Frame_L","Frame_R"]}
  ],
  "standing_zones": [ {"name": "UseSpot", "center": [0,0.9,4.6], "size": [0.6,1.8,0.6]} ],
  "climb_crests": [
    {"name": "ShantyClimb", "holds": [[0,0.5,0],[0,1.4,0]], "lip": [0,3,0],
     "over": [0,0,1], "top_depth": 1.2}
  ]
}
```

- Leave `width`/`height` out and the validator measures them from `colliders`.
  Supplying both lets the report show where the declared and measured values disagree.
- `colliders` should be the **physics** colliders the player body actually meets
  (CharacterController / capsule layers), not render meshes.
- `classification` is per element; it chooses the rule set. Unclassified elements use
  `classification_default`.

## What GPT's exporter needs to do

1. Walk the scene for colliders on the player-blocking layers and write each as an upright box
   (bounds in world space plus yaw when the collider is rotated only about Y).
2. Write doors, gates, corridors, stairs, ramps, controls, turning spaces, moving doors and climb
   crests from the markers the scene already has (interactables, door animators, climb volumes),
   or from a small `QualityMarker` component where none exist. Do not invent sizes.
3. Fill `provenance` from the actual checkout, including `worktree_dirty`.
4. Run `python3 tools/forge_quality_gate.py check export.json --json-out report.json`.

Further sections (`skiff_runs`, `ship_runs`, `journey`, `rooms`, `interface`,
`performance_inventory`) are added by later Pilot 27 batches in this file.
