# Forge V2 spatial export: schema and the Unity adapter GPT needs to write

The checks in `tools/forge_spatial/` read one JSON document per scene (or per prefab). Today they
run on hand-built fixtures (`docs/pilot26/fixtures/*.json`, evidence tier `simulated`). They become
useful for acceptance only when a Unity editor adapter writes the same document from a real scene
(tier `editor_execution`). This file is the contract for that adapter. **No Unity code is in this
branch**: GPT owns the adapter, because it touches scenes, the rig and vehicles.

```
python3 tools/forge_spatial_gate.py check Ziptide/Library/ForgeSpatial/W001_ToxicCity.json --json-out out.json
python3 tools/forge_spatial_gate.py fixtures --write docs/pilot26/fixtures   # regenerate fixtures
```

Exit 1 when any critical or major finding exists. Each report says `claims_not_covered`:
rendered, packaged APK, headset and human visual evidence. A pass here never closes those.

## Coordinates and units

- Unity world space, metres, Y up. Yaw in degrees about +Y, Unity's sense.
- Boxes are **upright oriented boxes**: `center`, full `size`, `yaw`. For a `BoxCollider` use
  `transform.TransformPoint(center)`, `Vector3.Scale(size, lossyScale)`, `transform.eulerAngles.y`.
  For a collider tilted more than 2° off upright, or a `MeshCollider`, export its world `bounds` as
  `yaw 0` and add `"tags": ["aabb_approx"]`; the report will treat it conservatively.
- `kind`: `solid` (blocks), `walkable` (blocks, intended standing surface), `water` (navigable
  surface for water-only vehicles), `trigger`, `ui`, `visual` (render only, for comparisons).

## Top level

```json
{
  "schema": "ziptide.spatial_export.v1",
  "scene": "W001_ToxicCity",
  "provenance": { ... see below ... },
  "street_level": 0.0,
  "colliders": [ {"name": "...", "kind": "solid", "center": [x,y,z], "size": [w,h,d], "yaw": 0, "tags": []} ],
  "vehicles": [...], "ziplines": [...], "climbs": [...],
  "interiors": [...],
  "snapshots": [...], "ui_panels": [...], "grips": [...], "wrist_hud": [...]
}
```

Every section is optional; the gate runs the suites whose sections exist. `name` is the full
hierarchy path (`ShantyWedges/Wedge_0/Colliders/PlotA_S0`) so findings point at an object.

### provenance (required for anything above `simulated`)

```json
{
  "producer": "Ziptide.Editor.Forge.SpatialExporter",
  "evidence_tier": "editor_execution",
  "source_revision": "<git HEAD>",
  "worktree_dirty": true,
  "content_fingerprint": "<sha256 from tools/forge_provenance, see PROVENANCE.md>",
  "unity_version": "6000.2.9f1",
  "scene_path": "Assets/Ziptide/Scenes/W001_ToxicCity.unity",
  "scene_asset_hash": "<AssetDatabase.GetAssetDependencyHash(scene_path)>",
  "exported_at_utc": "2026-12-18T00:00:00Z"
}
```

The gate caps the tier at `editor_execution` whatever the document says.

## vehicles

One entry per `VehicleRuntime` in the scene.

| field | source in Unity |
|---|---|
| `vehicle_id`, `archetype`, `hover_height` | `VehicleDefinition.vehicleId`, `.archetype`, `.hoverHeight` |
| `position`, `yaw` | vehicle transform at rest |
| `water_only` | `true` for `Skiff` |
| `hull_size` | ride volume: hull bounds plus the seated rider (width, height, length) |
| `seat_local`, `seated_eye_above_seat` | `seat` local position; 0.75 by default |
| `mount_point` | `mountGrip` world position |
| `standing_points` | walkable points within 1.5 m of the mount grip (NavMesh sample or downward ray) |
| `controls` | name → world position of each grabbable control on the vehicle |
| `recovery_points` | dock/reset anchors a stranded rider can be returned to |
| `self_colliders` | names of colliders that belong to the vehicle |
| `route` | the authored loop (spline or waypoints) the vehicle is meant to travel |
| `drift_waypoints` | optional off-route path to probe (bank, nearest building) |
| `recorded_ticks` | optional, see below |

### recorded_ticks (Play mode or device)

To test the real runtime instead of the model, add a development-only recorder that writes one
row per `Update` while mounted, and put the rows in `recorded_ticks`:

```json
{"t": 1.94, "state": [x,y,z], "transform": [x,y,z], "rig": [x,y,z], "surface": "PlotA_S0", "event": "VEHICLE_VERTICAL_ESCAPE_RECOVER"}
```

`state` is `VehicleRuntime._state.position` (needs an internal read-only accessor),
`transform` is `transform.position` after `VehicleSafetyRuntime.LateUpdate`, `rig` is the XR
origin position, `surface` is the collider `TryGroundYAt` chose. This is the trace that settles the
overhead-collider hypothesis: if `surface` names a roof whose top is above the previous `state.y`,
the legacy probe selected it.

## ziplines and climbs

```json
{"id": "zip_03", "cable": [[x,y,z], ...], "launch_floor": "<collider name>", "landing_floor": "<collider name>",
 "release_distance": 2.0, "fallback_route": "<name or null>"}
{"id": "wall_02", "crest": [x,y,z], "outward": [x,0,z], "top_floor_depth": 1.4, "lip_height": 0.05,
 "handhold_above_crest": 0.9, "guard_rail": true, "ceiling_above_top": null}
```

`cable` is the sampled spline the trolley follows (every 0.5 m or finer). `top_floor_depth` is the
walkable distance from the crest along `outward` (downward rays every 0.05 m until no hit within
0.2 m of crest height). The suite sweeps player heights 1.20, 1.55, 1.75 and 1.95 m with ±0.2 m
tracking offsets and a 0.40 m equipment radius.

## interiors

Local space of the ship or building root. Rectangles are `x0..x1`, `z0..z1` at height `y`.

```json
{"id": "mk2_upper_cockpit",
 "design_dimensions": {"length": 6.0, "width": 3.2, "height": 2.4},
 "imported_dimensions": {"length": 4.1, "width": 2.2, "height": 1.7},
 "floors": [{"name": "LowerDeck", "x0": 0, "x1": 6, "z0": 0, "z1": 3.2, "y": 0.0, "seated_only": false}],
 "ceilings": [{"name": "LowerCeiling", "x0": 0, "x1": 6, "z0": 0, "z1": 3.2, "y": 2.3}],
 "furnishings": [{"name": "CargoRack", "x0": 3.2, "x1": 4.4, "z0": 0, "z1": 2.55, "h": 1.8, "floor": "LowerDeck"}],
 "ramps": [{"name": "CockpitRamp", "from_floor": "LowerDeck", "to_floor": "UpperCockpit",
            "bottom": [x,y,z], "top": [x,y,z], "width": 0.9}],
 "doors": [{"name": "CockpitHatch", "width": 0.62, "height": 1.55}],
 "stations": [{"name": "Helm", "floor": "UpperCockpit", "at": [x,y,z]}],
 "controls": [{"name": "FlightStick", "at": [x,y,z], "seated_shoulder": [x,y,z]}],
 "collision_vs_visual": [{"name": "InteriorTrim", "visual": [x0,x1,z0,z1,y0,y1], "collision": [x0,x1,z0,z1,y0,y1]}],
 "self_overlaps": [["UpperCockpit", "LowerCeiling"]]}
```

- `design_dimensions` come from the concept sheet / `docs/project_art_plan` spec; `imported_dimensions`
  from `Renderer.bounds` of the imported model (Claude's Blender export report, PR #124, writes the
  same numbers on the asset side, so the two can be compared).
- `visual` vs `collision`: renderer bounds vs collider bounds for the same object.
- `self_overlaps`: pairs of renderers whose bounds intersect by more than 5 cm when they should not
  (optional; the suite also finds floors inside the room below).

## snapshots, ui_panels, grips, wrist_hud

Taken in Play mode by an editor test that drives the XR Device Simulator or calls the
interactor's select API directly.

```json
{"label": "after_select", "interactables": [
  {"id": "FlightStick", "active": true, "enabled": true, "position": [x,y,z], "parent": "Cockpit",
   "parent_bounds": [x0,x1,y0,y1,z0,z1], "interaction_manager": true, "consumed": false}]}
```

- Take `before_select`, then select each control and take `after_select`, then travel or change
  mode (mount, dismount, scene travel) and take `after_travel` / `after_mode_change`.
- `active` = `gameObject.activeInHierarchy`; `enabled` = interactable `enabled`;
  `interaction_manager` = `interactionManager != null`; `parent_bounds` = renderer bounds of the parent.
- `consumed: true` marks a pickup that is meant to disappear.

```json
{"id": "WorldButton_Back", "position": [x,y,z], "face_normal": [x,y,z], "approach_from": [x,y,z], "text": true,
 "occluders": [{"name": "Crate", "center": [...], "size": [...], "yaw": 0}]}
```

`face_normal` is the direction the readable face looks toward: for a world-space Canvas,
`-canvas.transform.forward`. `approach_from` is the eye position where the player first sees it
(for vehicle and cockpit panels, the seated eye). `occluders` are colliders or renderers on the
line between them.

```json
{"id": "sword_blade", "expected_euler": [0,0,0], "actual_euler": [0,180,90], "tolerance_deg": 12, "attach_offset": [0,0,0.02]}
{"id": "WristHUD", "activation": "palm_up_dot", "threshold": 0.92, "hysteresis": 0.0, "dwell_s": 0.0, "samples": [0.95, 0.91, ...]}
```

`expected_euler` comes from the authored grip pose; `actual_euler` is the held object's rotation
relative to the hand after a simulated grab. `samples` is the activation value per frame from a
recorded hand motion (a few seconds of a real turn of the wrist is best).

## Suggested editor adapter shape (for GPT)

- `Ziptide.Editor.Forge.SpatialExporter` with `Export(Scene scene, string outPath)` and a batch
  entry `-executeMethod Ziptide.Editor.Forge.SpatialExporter.ExportFromCommandLine -forgeScene <path> -forgeOut <file>`.
- Output under `Ziptide/Library/ForgeSpatial/` (not committed); attach to the Forge result with
  `tools/forge_lessons_gate.py stamp` so the result carries commit and build provenance.
- The exporter reads only; it must not save the scene. Any helper on runtime types (for example a
  read-only `VehicleRuntime.DebugState`) should be `#if UNITY_EDITOR || DEVELOPMENT_BUILD`.

## Local Pilot 26 adapter

The draft above predates the local adapter. In an idle editor project, run Unity in batch mode using Ziptide.Editor.Forge.SpatialExporter.Run. Supply ZIPTIDE_REVISION from git rev-parse HEAD and ZIPTIDE_FAMILY_QA=1 for the preview yard. The method regenerates and saves SandboxTestLab, opens ToxicCity, creates the runtime wreck in memory and exports both under Ziptide/Library/ForgeSpatial. It runs the independent physics probe too.

The v1 additions are optional. A tilted box carries basis (three world-space unit axes), local-axis world lengths and center. Guided lines publish feet_path and grip_height separately from the cable. The gate sweeps the guided path without imposing a hanging-player assumption. Box checks cover active solid boxes and a Sandbox plane approximation. Static authored control anchors do not prove mounted ownership. Interactive snapshots, exact dynamic poses and device ticks still require separate collection. An empty check list is no evidence of a successful ride.

The skiff overhead rule probes the old 4 m ray. Keep those findings for regression coverage even now that CanalWaterCore and the dock height control the skiff. Verify real height and recovery under the four raised decks.
