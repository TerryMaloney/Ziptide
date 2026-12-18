# Pilot 26 · Issue 1: Toxic City boat launches the player vertically

**Status:** source analysis plus simulation. Not yet confirmed against GPT's local checkout
(`C:\Ziptide-gpt`) or the Pilot 25 logcat. Everything below was read from GitHub `main` at
`cceb56792a60` (Dec 12). Lines marked **[confirm locally]** must be checked against the Pilot 25
working tree before anyone treats them as the cause.

| Field | Value |
|---|---|
| Defect ID | P25-01 |
| Symptom (Terry, Quest 3S, Pilot 25) | Riding the Toxic City boat launches the player straight up to roughly map height; they cannot recover. |
| Producer | `ToxicCityVehicleBuilder` (skiff spawn on the ring canal), `RingCityBuilder` (mudflat, visual-only canal, causeways, shanty wedges), `ShantyWedgePlanner` (storey heights) |
| Runtime consumers | `VehicleRuntime.Update` → `TryGroundYAt`; `VehicleSafetyRuntime.LateUpdate` → `TryGroundY`, `RecoverVehicle`, `RepairMountedEyeHeight`; `SkiffWaterLockRuntime.FixedUpdate` |
| Evidence tier so far | static inspection + simulated (`tools/forge_spatial`) |
| Confidence | Mechanism exists in main: **high**. That it is what Terry saw: **medium**, until the log tags below are read. |

## The mechanism

### M1. The ground probe reads 4 m above the boat (high confidence it exists)

`VehicleRuntime.TryGroundYAt` (`Ziptide/Assets/Ziptide/Ship/Runtime/VehicleRuntime.cs:490`) casts
`Physics.RaycastAll` from `pos + 4 m` straight down for 34 m on **all layers** (`~0`), sorts by
distance and takes the **nearest** hit that is not the vehicle or the rig. The nearest hit to a ray
that starts 4 m up is the **highest** surface in that window, so any collider whose top lies up to
4 m above the boat is treated as the ground. `Update` then sets
`y = groundY + hoverHeight` with no limit on the change.

Because the ray origin moves up with the boat, this ratchets. In Toxic City:

- The skiff rides at mudflat top (y = −0.30, `RingCityBuilder.BuildTidalFlat`) + 0.5 m hover
  (`VehicleAuthor`) ≈ 0.2 m, so the probe starts at ≈ 4.2 m.
- Inner shanty storeys are 3.2–4.4 m (base) and 2.7–3.3 m (upper), with up to 0.7 m overhang
  (`ShantyWedgePlanner` defaults). The 5-storey maximum is on the **inner row, the one beside the
  canal** (`MaxStoreysInner` lerps to `MaxStoreysOuter` going outward). Rows start ≈ 1.8 m past the
  canal edge (`canalRingRadius + canalWidth*0.7`). `Content/City/ToxicCityLayout.asset` (in git) sets
  ring radius 74 m, width 9 m and 4 radial canals, so tall stacks also line the radial canals.
- Every base-storey roof under 4.2 m is inside the window. Once on it, the next storey is inside
  the next window (Unity reports no hit for a box the ray starts inside, which is exactly what
  lets it skip the storey it is "in" and land on the one below its origin).

Simulated on a fixture built from those numbers (`toxic_city_canal_edge`), a rider who drifts onto
the outer bank goes **0.25 → 4.1 → 7.1 → 10.1 → 13.2 → 16.4 m in five frames (≈ 70 ms)**. That is
the "launched to map height" shape.

### M2. Two components own the boat's position (high confidence it exists)

`VehicleSafetyRuntime` (added Jul 28 for an earlier Quest bug where a hoverbike jumped from
y=0.8 to 10.7) runs in `LateUpdate` at order 10000. It:

- probes with the **same** 4 m overhead ray, so it shares M1's blind spot;
- on a step over 1.5 m snaps `transform` back to the last safe pose, but **never writes
  `VehicleRuntime._state`**. Next frame `Update` ticks from `_state`, puts the boat back on the
  roof and climbs again;
- moves the rider only in **Y** (`RepairMountedEyeHeight`), after `FollowSeat` has already moved
  the rider to the seat of the climbing `_state`.

Simulated with both components (`simulate_main_desync`): the visible boat stays at the canal, the
internal state climbs to 16.4 m, the two diverge by 18 m, the rider ends up ≈ 7.8 m sideways from
the boat they see, and `VEHICLE_VERTICAL_ESCAPE_RECOVER` fires every frame (95 times in the run).
Throttle then moves only the hidden state, which reads to a player as "stuck, cannot recover".

### M3. The skiff water lock does nothing while someone is riding (medium-high)

`SkiffWaterLockRuntime.FixedUpdate` nudges `transform.position` back toward water, but
`VehicleRuntime.Update` overwrites the transform from `_state` every frame. The push survives only
in the edge-block branch. So nothing stops a rider steering the skiff off the canal and into the
shanty rows, which is how M1 is reached.

### M4. The boat has no hull collision (high)

The only constraint on movement is the single centre ray. There is no box cast or overlap check for
the hull or the seated rider. A building taller than the probe window is driven straight through
(the ray starts inside it and finds the street below); a shorter one is climbed.

### M5. The authored loop is blocked by causeways (medium, design question)

`BuildCauseways` puts 4 decks **on** the ring canal (top y = 0.245). The legacy probe hops them as
a 0.5 m bump. Any correct step limit (I used 0.45 m) or hull check will stop the skiff at every
causeway, so the fix needs a design answer: raise the causeways into bridges with ride clearance
(≥ 2.2 m for a seated rider), cut a culvert, or accept a ramp.

### Smaller notes

- `FlightModel.Tick` clamps `position.magnitude` (3-D, including Y) to `laneRadius` (220 m for the
  skiff), centred on the world origin, not on the spawn. Harmless at the 62 m ring; worth knowing for
  the outer flats.
- `Resources/Vehicles/*.asset` is not in git (`VehicleAuthor` is create-only, "existing assets are
  the live truth"). The hover and roam values on Terry's PC may differ. **[confirm locally]**
- `VehiclePlayabilityTests` asserts strings in the source file (`StringAssert.Contains("MountGrip", …)`).
  They pass whatever the boat does. This is a direct example of the "thousands of tests passed" gap.

## Evidence

| For | Against / unknown |
|---|---|
| Probe origin and window read directly from source (M1). | GPT's local `VehicleRuntime.cs` / `VehicleSafetyRuntime.cs` may have changed since Dec 12. **[confirm locally]** |
| Storey heights from the planner's defaults fall inside the window; ring 74 m / width 9 m from the committed `ToxicCityLayout.asset`. | GPT's local layout asset may differ. **[confirm locally]** |
| The Jul 28 safety comment records the same symptom class on an earlier build. | Simulation is not physics: real colliders are mesh-merged per wedge for rendering but stay one box per storey for collision (`BuildWedges` comment), which matches the fixture. |
| The water lock / `_state` overwrite is unconditional in `Update`. | Which of M1-alone (safety missing or changed) vs M1+M2 happened decides what the player saw. Only the log can tell. |

## Reproduce

1. Simulation (cloud, no Unity): `python3 tools/forge_spatial_gate.py check docs/pilot26/fixtures/toxic_city_canal_edge.json`
2. Editor (GPT, Toxic City scene, Play mode, XR Device Simulator): mount `VehicleBay_tide_skiff`,
   steer to the **outer** bank toward a tall inner-row stack, hold throttle. Watch the Console for
   `VEHICLE_VERTICAL_ESCAPE_RECOVER` and compare `Vehicle_tide_skiff` transform with the rig.
3. Headset: same route on the Pilot 25 APK with `adb logcat -s Unity | findstr "ZIPTIDE: VEHICLE_ SKIFF_WATER"`.

## What the retained Pilot 25 log can settle today

Search the retained Pilot 25 log for these tags, in order:

| Tag | If present | If absent |
|---|---|---|
| `VEHICLE_MOUNT id=tide_skiff` | the session rode the skiff | issue may be another vehicle or the ramp/flight rig |
| `SKIFF_WATER state=aground pos=…` | the boat left the water (M3 path) | — |
| `VEHICLE_VERTICAL_ESCAPE_RECOVER … from=(x, Y, z)` | M1+M2; `Y` is the height the state climbed to | safety did not act: M1 alone, or safety changed locally |
| `VEHICLE_EYE_HEIGHT_REPAIRED` | rider was moved in Y only (M2) | — |
| `VEHICLE_EDGE_BLOCK` repeating | boat is on a roof with no ground in 30 m, or off the map | — |
| `VEHICLE_DISMOUNT_BLOCKED reason=no_safe_ground` | X step-off refused: the "cannot recover" | — |

## Smallest robust correction (for GPT; I have not changed runtime code)

1. **One position authority.** Add `VehicleRuntime.ResetPose(Vector3, Quaternion)` that writes
   `_state`, the transform and the seat together. `VehicleSafetyRuntime.RecoverVehicle` and
   `SkiffWaterLockRuntime` call it instead of writing `transform` directly (or the water test moves
   into `Update` as a rejection of non-navigable proposals using `CanalWaterCore.IsNavigable`).
2. **Supported probe.** Extract a pure `VehicleGroundCore.SelectSupport(hits, supportY, stepUp,
   stepDown, waterOnly)` in Core. Cast from `supportY + stepUp`, not `pos + 4`; reject any hit above
   `supportY + stepUp`; reject drops over `stepDown` (block, do not fall); use a Ground|Water layer
   mask, not `~0`. Use the same function in `VehicleSafetyRuntime`.
3. **Hull check.** `Physics.CheckBox` (or `BoxCast`) the hull plus seated-rider volume at the
   proposal before accepting it.
4. **Recovery.** A "return to dock" action on the wrist/menu that calls `ResetPose` at the bay;
   log `VEHICLE_RECOVER_TO_DOCK`.
5. **Causeways (design).** Decide bridge clearance or a portage before step limits ship, or the
   loop becomes impassable.

## Regression tests to add

- **EditMode, pure:** `VehicleGroundCore.SelectSupport` with the five-storey hit list from the
  fixture must return the water/mud, never a roof; a 0.3 m kerb is accepted; a 2 m drop is refused.
- **EditMode with colliders (Physics.SyncTransforms, no Play):** primitives for mudflat + one stack,
  a `VehicleRuntime` driven through a test seam `Step(throttle, steer, dt)` for 3 s toward the stack:
  assert `max(y) - startY ≤ stepUp`, `_state == transform` every step, rig within 0.05 m of seat.
- **Forge spatial gate:** `vehicle.vertical_step`, `vehicle.authority_desync`,
  `vehicle.overhead_ground_hazard`, `vehicle.route_clearance` on the exported Toxic City scene.
- Retire the string-only assertions in `VehiclePlayabilityTests` or mark them `static_inspection`.

## What still needs headset evidence

That the corrected boat stays on the water at 90 Hz with real tracking, that the rider's view never
jumps, that step-off works from every canal segment, and that the causeway decision reads well.
Simulation cannot supply any of those.
