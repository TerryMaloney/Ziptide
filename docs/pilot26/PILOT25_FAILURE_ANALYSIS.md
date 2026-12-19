# Pilot 25 failure analysis (15 issues)

**Read this first.** Everything here was read from GitHub `main` at `cceb56792a60` (Dec 12) plus
geometry simulation. Pilot 25 ran from GPT's local checkout (`C:\Ziptide-gpt`, build session
`20261217-191134-930-75fe88`, APK `8d4518a4…84a1`), which has changes GitHub does not. So:

- **"Mechanism"** means a mechanism that exists in `main`. It is a lead, not a root cause, until
  the line marked **Confirm locally** is checked against the Pilot 25 working tree and the
  **Headset evidence** line against the retained log or a capture.
- Where the feature named in the complaint does not exist in `main` at all, the entry says so and
  stops at what can honestly be said.
- Confidence is about the mechanism explaining Terry's symptom, not about the code reading.

## Four patterns behind several issues

| Pattern | Issues | What it looks like in code |
|---|---|---|
| **P1. Two or more writers own one value** | 1, 5 | Vehicle position: `VehicleRuntime._state`, `VehicleSafetyRuntime` (transform only), `SkiffWaterLockRuntime` (transform only). Sword grip: `ItemFactory.PoseGrip`, `MeleeWeaponRuntime.InstallSemanticHandGrip`, `BreakerBladeHandPoseRuntime.OnSelectEntered`. The last writer wins, and which one is last depends on timing. |
| **P2. Moving the rig origin, not the head** | 1, 6, 9 | `VehicleRuntime.FollowSeat`, `ShipFlightRuntime.TeleportRig`, `ShipBoardingStation.TeleportRig` set the XR origin to the seat. The camera keeps its room-scale offset inside the rig, so a player who leaned or stepped to press a button arrives that far from the seat: inside or past the console. |
| **P3. Checks that prove something other than the claim** | 1, 2, 3, 6 | `VehiclePlayabilityTests` assert strings in source files. `WorldReachabilityAuditRules` adds every zipline as a graph edge with no clearance test. These pass whatever the player experiences. |
| **P4. Create-only local assets** | 1, 14 | `Resources/Vehicles/*.asset` and `Content/City/Generated/W002_DryCistern_Layout.asset` are created once and never overwritten ("existing assets are the live truth"). The PC can run values nobody on GitHub can see. |

Spatial checks for P1–P3 are in `tools/forge_spatial/` (see `SPATIAL_EXPORT_SCHEMA.md`).

---

## 1. Toxic City boat launches the player to map height (critical)

Full write-up: `VEHICLE_LAUNCH_ANALYSIS.md`.

- **Producer / consumer:** `ToxicCityVehicleBuilder`, `RingCityBuilder`, `ShantyWedgePlanner` → `VehicleRuntime.Update/TryGroundYAt`, `VehicleSafetyRuntime.LateUpdate`, `SkiffWaterLockRuntime.FixedUpdate`.
- **Mechanism:** the ground ray starts 4 m above the boat and takes the highest surface under it; canal-side shanty roofs are inside that window, so the boat ratchets up a stack (simulated 0.25 → 16.4 m in five frames). The safety script snaps only the transform (P1), and the water lock is overwritten every frame.
- **Evidence for:** direct code reading; the July comment in `VehicleSafetyRuntime` records the same class of failure (hoverbike 0.8 → 10.7 m). **Against:** none in `main`; local changes unknown.
- **Confidence:** medium-high that this is the launch. **Repro:** steer the skiff onto the canal-side bank toward the inner row.
- **Smallest robust correction:** one position authority; probe from the current support plus a step limit; hull overlap test; water as a layer; recovery to dock.
- **Regression tests:** pure `SelectSupport` test, EditMode collider test, spatial gate `vehicle.*`.
- **Confirm locally:** `VehicleRuntime.cs`, `VehicleSafetyRuntime.cs`, `Resources/Vehicles/tide_skiff.asset` hover and roam values, `ToxicCityLayout.asset`.
- **Headset evidence:** Pilot 25 log tags `VEHICLE_VERTICAL_ESCAPE_RECOVER`, `VEHICLE_EYE_HEIGHT_REPAIRED`, `VEHICLE_DISMOUNT_BLOCKED`.

## 2. Ziplines intersect buildings (major)

- **Producer:** `ScenePatcherToxicCity` (`__FIRST_HOUR_JOB_ZIPLINE`, Plaza anchor at walkway + 2.2 m to CanalRow + 6 m at walkway + 1.0 m), `ScenePatcherCavern`, `WorldStubGenerator`, `ScenePatcherSandbox`. **Consumer:** `ZiplineRuntime` (rig moved by the handle delta, `_rig.position += delta`, no collision), `ZiplineCore.ZiplineRide` (straight line A→B).
- **Mechanism:** anchors are placed from district anchors, and the cable is a straight line between them with nothing testing what lies between. The Toxic City job line crosses the ring city at 1–2 m above the walkway, under every shanty roof in its path. While riding, the rig is translated with no collision, so the player passes through whatever the cable passes through.
- **Evidence for:** no raycast, linecast or sweep in `ZiplineRuntime` or the patchers; the reachability audit counts the line as a connection without testing it (P3). **Against:** the line may happen to cross open ground in the shipped layout; only an export can tell.
- **Confidence:** medium. **Repro:** ride `__FIRST_HOUR_JOB_ZIPLINE`; or run `forge_spatial_gate.py check` on an export.
- **Smallest robust correction:** at author time, sweep a rider capsule along the cable (the `traversal.rider_clearance` rule) and either raise the end anchors or add a mid tower; fail the patch, not the ride. Do not add runtime collision to the ride.
- **Regression test:** spatial gate on the exported scene, every zipline, four player heights, ±0.2 m tracking offset, with back-slung equipment.
- **Confirm locally:** which zipline Terry rode (scene and object), and whether local patchers moved anchors.
- **Headset evidence:** a recorded ride in a passthrough-off capture is enough; geometry can be proven in the editor.

## 3. Climbing wall top-out is easy to fall from (major)

- **Producer:** `ClimbableSurface.BuildHolds`; walls added by `ScenePatcherCavern` (and local content). **Consumer:** `ClimbCoordinator.Update/EndGrip`.
- **Mechanism:** holds stop 0.2 m below the crest (`b.max.y - 0.2`) and sit on one face only. The rig is moved only by the driving hand's delta, so with a hand on the top hold pulled down to hip height the feet are still about 0.9–1.2 m below the crest. There is no mantle or top-out assist, and the release fling is off by default. On release, locomotion resumes with the body against the wall edge, and the character controller resolves that by dropping the player.
- **Evidence for:** code reading of hold placement and release. **Against:** the whole wall collider is the interactable, so a player can grab the top surface; that still leaves feet below the crest.
- **Confidence:** medium. **Repro:** climb any `ClimbableSurface`, release at the top.
- **Smallest robust correction:** a top-out assist: when the hands rise above the crest and the head passes the crest plane, move the rig onto the top floor at a point at least 0.6 m in from the edge (checked by a downward probe and a capsule overlap), and log `CLIMB_TOPOUT`.
- **Regression tests:** pure `ClimbGrip` top-out rule; spatial `traversal.crest_stability` and `crest_grip` on every exported climb.
- **Confirm locally:** which wall Terry used (main only builds them in Cavern), and whether GPT added a top-out locally.
- **Headset evidence:** needed for feel; geometry checks only show the floor and holds are adequate.

## 4. SpikeStalker shoots without obvious consequence (major)

- **Not in `main`.** No type, asset or string named SpikeStalker exists on GitHub. This is Pilot 25 local content.
- **What `main` suggests:** the existing ranged path (`StunBolt`) does 1 damage, a short slow and a flash, and counts a hit only when the bolt passes within `HitRadius` of `PlayerStunReceiver.HitPoint`. If a new enemy reuses it, the consequence is a slight slow, and misses aimed at the rig origin rather than the head show nothing.
- **Confidence:** low (no code). **Confirm locally:** the SpikeStalker attack code, what it calls on hit, and its aim target.
- **Smallest robust correction (direction only):** a hit must produce a consequence the player can perceive within 100 ms (haptic, armour or HUD change, sound) and the log line `ENEMY_HIT_PLAYER id=… dmg=… stun=…`.
- **Regression test:** PlayMode test fires at the player and asserts the receiver's state changed; spatial interaction suite has no role here.
- **Headset evidence:** essential: whether the shot is visible and the hit is felt.

## 5. Sword orientation regressed (critical)

- **Producer / consumer:** `ItemFactory.PoseGrip` (authoring) → `MeleeWeaponRuntime.InstallSemanticHandGrip` (Start) → `BreakerBladeHandPoseRuntime.OnSelectEntered` (on grab), added by `QuestDeviceCorrectionsRuntime.EnsureBreakerBladeCalibrators` every 0.2 s.
- **Mechanism (P1):** three components write the grip rotation. The last one, at grab time, builds the pose from the **camera's view direction at the moment of grabbing**, so the same sword is held differently depending on where the player was looking. It is attached only to weapons whose definition kind is `BreakerBlade`, so any other sword (or a new hero sword asset) gets the second writer's pose. Both writers depend on the `Muzzle` child; a replacement mesh without it falls back to the transform (`tip=NONE` in the log).
- **Evidence for:** the comments in these files record that this was "wrong ten times running" and that the factory value "never changed anything" because a later writer overrides it. **Against:** the local version may already have merged these.
- **Confidence:** medium-high for the mechanism class; which writer won in Pilot 25 needs the log.
- **Smallest robust correction:** one owner of the held pose: a single `HeldPose` definition per item (position and rotation relative to the OpenXR grip pose), applied once, not derived from the camera; delete the other two writers.
- **Regression tests:** EditMode test that the attach rotation is identical for two different camera yaws; spatial `interaction.grip_orientation` from a simulated grab.
- **Confirm locally:** the sword's item id and kind, whether its mesh has `Muzzle`, and which calibrators run.
- **Headset evidence:** log lines `MELEE_GRIP_SEMANTIC … tip=` and `BREAKER_BLADE_LIVE_CALIBRATED desired=… actual=…`; then Terry's eye.

## 6. Flight controls disappear after interaction (critical)

- **In `main`:** the helm (`ShipFlightRuntime.BuildHelm`) is press tiles (TAKE THE HELM, DOCK, RETURN HOME), not a stick and throttle. The MK2 cockpit's `control_throttle_primary` and similar sockets are in `mk2_room_socket_manifest.json`, so Pilot 25's controls are local.
- **Two mechanisms in `main` that would produce "disappears":**
  1. **P2:** `EnterFlight` calls `TeleportRig(_rig, transform.position + up*0.1)`. The camera keeps its offset within the rig, and the player was leaning toward the console to press the tile. They arrive that far forward, which can put the console behind or inside the head (clipped by the near plane).
  2. `WireManager` uses `FindObjectOfType<XRInteractionManager>()` when the tile is built. If that runs before `_Boot`'s manager exists, XRI creates or finds another one, and the rig's interactors can no longer select the tile after travel.
- **Confidence:** medium for (1) as "disappears visually"; low for (2) without the log.
- **Smallest robust correction:** move the rig so the **camera** lands on the seat eye point (`XROrigin.MoveCameraToWorldLocation` or the same arithmetic), in one shared helper used by every seat, helm and boarding teleport; resolve the interaction manager from `_Boot` explicitly.
- **Regression test:** spatial `interaction.*` snapshots before and after select and after travel; an EditMode test of the shared seat helper with a 0.5 m head offset.
- **Confirm locally:** the Pilot 25 cockpit controls and what runs on select.
- **Headset evidence:** a capture of the moment of pressing, and whether the controls are inactive or just out of view (the snapshot export tells which).

## 7. Cockpit ramp intersects the floor (major)

- **Not in `main` in that form** (`ShipBoardingStation` teleports you onto the deck; there is no walked ramp). Likely local MK2 interior.
- **Typical mechanism:** ramp bottom authored relative to the deck mesh's pivot, not its walk surface, so the bottom edge sits below the floor and the top does not meet the upper deck.
- **Smallest robust correction:** ramps authored from the two floor surfaces they join, not from coordinates.
- **Regression test:** `interior.ramp_floor_intersection`, `interior.ramp_connectivity`, `interior.ramp_slope` (fixture `ship_interior.json` shows a 0.12 m dip and a 65° ramp).
- **Confirm locally:** the cockpit builder or prefab. **Headset evidence:** none needed once exported geometry passes; Terry's look for acceptance.

## 8. Ship interior overlaps itself (major)

- **Mechanism class:** an upper deck placed below the lower room's ceiling, or furnishing modules placed by socket without a bounds test.
- **Smallest robust correction:** each room module declares its envelope; placement rejects overlap above 5 cm.
- **Regression test:** `interior.self_overlap` (both detected from floors/ceilings and reported by the exporter).
- **Confirm locally:** the MK2 interior assembly code or prefab. **Confidence:** low without it.

## 9. Upper cockpit too small (major)

- **Design reference exists:** `mk2_room_socket_manifest.json` sets interior clear height 2.1–2.5 m, primary corridor 1.1–1.5 m and cockpit control reach 0.55–0.95 m.
- **Mechanism class:** imported or kit-built cockpit scaled to the hull exterior rather than to the interior envelope, and P2 (player arrives off the seat, so it feels cramped).
- **Regression test:** `interior.headroom`, `interior.seated_headroom`, `interior.control_reach`, `interior.walkable_area`, measured against the manifest values.
- **Confirm locally:** measured cockpit dimensions in the Pilot 25 build. **Confidence:** low-medium.

## 10. Ship and boat scale inconsistent with concepts (major)

- **Mechanism class (P4 plus pipeline):** vehicle and ship meshes fitted to placeholder bounds ("the hero look is fitted uniformly to their bounds", `ShipHullBuilder`), so a concept's proportions are lost when the placeholder was a different shape; the skiff hull size is not in the vehicle definition at all.
- **Smallest robust correction:** each hero asset carries its design dimensions (concept spec) and its imported bounds; the Blender export report (PR #124) already records the asset side. Compare in the gate.
- **Regression test:** `interior.scale_vs_design` (and the same rule for exteriors) with ±10 % major, ±25 % critical.
- **Confirm locally:** imported bounds of the Pilot 25 skiff, hoverbike and MK2.

## 11. World-space buttons and fonts poorly oriented and styled (major)

- **Mechanism:** 54 separate `AddComponent<TextMesh>()` sites (legacy TextMesh, built-in font, no shared style) against 8 TextMeshPro uses. Each builder picks its own size, colour and a local offset like `z = -0.55`, so a label faces whichever way its parent was placed. TextMesh is readable from one side only.
- **Confidence:** high that this explains "inconsistent styling"; medium for each mis-facing label until exported.
- **Smallest robust correction:** one `WorldLabel` factory (TMP, one font asset, sizes in metres from a reading-distance table, `face_normal` toward the authored approach point), and migrate the 54 sites.
- **Regression test:** `interaction.ui_backward`, `ui_angle`, `ui_occluded` for every world label and button in an export.
- **Headset evidence:** legibility at distance is a human visual call.

## 12. Wrist HUD activation unreliable and visually weak (major)

- **Not in `main`.** No wrist HUD exists on GitHub (`CreditsHud`, `PvpHud`, `ArmorHudCore` are not wrist-mounted).
- **Typical mechanism:** a palm-up dot test against one threshold with no hysteresis or dwell flickers near the threshold, and hand-tracking noise makes it worse.
- **Smallest robust correction:** enter at 0.92, exit below 0.80, 150 ms dwell, and a visible "about to open" state.
- **Regression test:** `interaction.hud_activation` / `hud_flicker` from recorded activation samples.
- **Confirm locally:** activation code and its thresholds. **Headset evidence:** a few seconds of recorded wrist motion.

## 13. Two Ziptide crossing presentations; the current one is worse (major)

- **In `main`:** `ZiptideGateEffect` wraps **every** `TravelCoordinator` travel (pillar whirlpool, flash, arrival). `ShipCastOffRuntime` plays its own star-streak take-off, then calls `TravelCoordinator`, which then plays the gate effect as well. Two presentations can play back to back, and which one Terry saw depends on how travel started.
- **Confidence:** medium that this is the duplication; which one is "earlier" and preferred is Terry's call.
- **Smallest robust correction:** one crossing presenter that takes a style argument, chosen by the caller; `TravelCoordinator` gets a flag to skip its own effect.
- **Regression test:** PlayMode test that a single travel logs exactly one `ZIPTIDE_GATE depart` (or one `FLIGHT_STREAKS`), never both.
- **Headset evidence:** Terry's pick between captures of each.

## 14. Dry Cistern progression hard to discover (major)

- **Producer:** `WorldLayoutLibrary.BuildW002DryCistern`, `WorldJobLibrary` (`w002_pumps`), `WorldLayoutLibrary.Experience("W002_DryCistern")`.
- **Mechanisms:**
  1. Contradictory art direction: the layout is an underground cave (near-black sky, fog colour almost black, density 0.045), while the experience pass makes it a 260 m drained canyon with a distant arch vista. With exponential fog at 0.045, contrast falls to 5 % at about 67 m, so anything beyond that, the vista included, is invisible.
  2. The job's legs name generic POI pockets (`camp_a`, `ruin`, `grove`) reused by six worlds, with text like "Reach the gallery camp" in a world whose districts are CisternMouth, GalleryB, DeepShaft and ChamberA.
  3. P4: the layout asset is create-only; the comment says Terry's machine keeps an older one until deleted by hand.
- **Confidence:** medium. **Repro:** start W002 with `toxiccity_complete` set; time to first objective.
- **Smallest robust correction:** each leg has a beacon visible above fog from the previous leg's end point; leg text names a place the player can see.
- **Regression test (new check, not yet built):** for each objective leg, path length from the previous point and whether a beacon is within fog visibility; target: next goal visible or marked within 10 s of arriving.
- **Confirm locally:** the W002 layout asset actually in use; job definition. **Headset evidence:** Terry's first-time run is the real test.

## 15. Quest frame-budget misses (major)

- **Telemetry source:** `RuntimeHealthMonitor` + `FrameStats`: `Time.unscaledDeltaTime` over a 720-frame window, reported every 30 s; budget fixed at 72 Hz; stats reset on scene load; `Resources.UnloadUnusedAssets` runs 1.5 s after each load, inside the next window.
- **Reading the Pilot 25 numbers (66–69 average, 1 % low 37–43):** a frame that misses vsync at 72 Hz lasts about 27.8 ms, i.e. 36 FPS. A 1 % low near 37–43 therefore means a handful of single missed frames in each 10 s window, not a sustained slowdown. An average of 66–69 means about 4–8 % of frames missed.
- **Where those misses may come from (unproven):** periodic whole-scene searches on the main thread (`QuestDeviceCorrectionsRuntime` runs `FindObjectsOfType<MeleeWeaponRuntime>(true)` every 0.2 s; 15 other `Update`/`LateUpdate` bodies call `Find*`), the post-load asset sweep, and GC from runtime-created materials.
- **Trust:** see `PERFORMANCE_EVIDENCE.md`. In short: this counter measures main-thread cadence and is a fair alarm, but it cannot split CPU from GPU, does not see compositor-side drops, overcounts "dropped" when frames jitter around 13.9 ms, and hard-codes 72 Hz.
- **Smallest robust correction:** collect VrApi or OVR Metrics data per scene and transition (protocol in that file) before changing code; then remove periodic scene searches.
- **Confirm locally:** refresh rate the build requests; whether local code changed the monitor.
