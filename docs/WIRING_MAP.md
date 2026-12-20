# ZIPTIDE — THE WIRING MAP (authoritative)

## Pilot 27 QA wiring

VehicleSafetyRuntime checks VehicleRuntime.OnCanal before probing ground. RestoreSupportedPose updates the rider, vehicle and steering state together. See PilotVesselTests and the 27B results.

ZIPTIDE_FAMILY_QA=1 ? BuildAndroid and SpatialExporter ? ScenePatcherSpaceLane ? Pilot26Yard.Model ? ScrapperBoardingAndHelmRuntime ? ShipFlightRuntime physical controls. The fixed orbital deck uses a closed ramp. CityBuilder still loads ScrapperPrefabBuilder for ground berths. ToxicCityVehicleBuilder ? VehicleRuntime.UseWorkboat ? authored deck, seat, mount, footprint ? SkiffWaterLockRuntime. The inactive mode retains the earlier fallback. No new story flag, scene ID or save field. FieldKit ? JobDirector.Runtime.StepText and ShipCastOffRuntime.ReadyToLaunch. ZiptideGateEffect ? Undertow shader, existing Call and Answer audio and impulse schedule.


**Read this before changing anything that spans data → runtime.** It answers one question for every
system: *how is it wired, and how do I prove BOTH sides are connected?* Three models built in parallel;
the failure class this map kills is **"wired on one side but not the other"** (an authored library not
build-hooked, a string ID with no asset, a produced mesh with no consumer, a transport with no caller).

- **Status legend:** ✅ wired both sides (verified) · ⚠ one-sided gap (see `WIRING_AUDIT_FINDINGS.md`) ·
  🔵 intentional stub/envelope (deliberate, documented).
- **Companion docs:** `WIRING_AUDIT_FINDINGS.md` (the per-seam ledger + gaps) · `HOW_TO_CHANGE_ANYTHING.md`
  (the edit→then→verify table) · `BOARD_INDEX.md` (which board is the truth) · `00_LOCKED_CONTRACTS.md`
  (the rules you cannot break). This supersedes the *system-map* section of `CONNECTIONS_AND_RECOVERY.md`
  (that doc's root-cause table is still valid history).
- **Audited:** 2026-07-06 (Picasso/Fable 5), against `terry-local-wip`.

---

## Part 1 — The runtime spine (boot / rig / travel)

```
_Boot scene (build index 0, persistent — owns ALL runtime; NEVER a travel destination)
  XR Origin (DontDestroyOnLoad)
    ├─ Camera + L/R controllers + ray/direct interactors
    ├─ XRInteractionManager + InputActionManager        ← the ONE input owner (kept enabled across loads)
    ├─ Locomotion providers + CharacterController
    ├─ DashLocomotion        ← move/turn + jump(A)/sprint(L3)/autorun(2×L3)/crouch(R3)/slide
    └─ PlayerRigPersistence.Awake → EnsureXRIWiring + the ENSURE CHAIN (see §2-B):
         Belt · StunReceiver · CreditsHud · RillCompanion · PingTool · QuickSwap · PlayerAvatarRig
  TravelCoordinator (DontDestroyOnLoad)  ← the ONLY way to change scenes
  AudioDirector / SaveSystem / diagnostics (DontDestroyOnLoad)
  BootLoader.Start → TravelCoordinator.TravelTo(FirstWorldScene = W000_DriftIn, skipGate:true)

World / arena scene (W000…W012, ToxicCity, Arena_* — CONTENT ONLY, loaded Single)
  ├─ geometry / props / __SPAWN_PLAYER (SpawnMarkerRuntime)
  ├─ WorldRuntime (+ WorldDirector → SkyVistaRig/SkyPlanetRig theme)
  ├─ guns / creatures / drones / job objects / travel doors
  ├─ ShipCastOffRuntime (W000 only — PUNCH IT)
  └─ DevWarpBoard (dev builds — physical warp tiles beside spawn)
```

**Travel flow (every transition):** `TravelCoordinator.TravelTo(scene[, gatePos][, skipGate])` → **THE
ZIPTIDE departure** (gate FX + RILL line, wrapped in try/catch so it can NEVER strand `_travelling`;
skipped on cold boot) → save HOLSTERED inventory → `SceneManager.LoadScene(Single)` → teleport to
`__SPAWN_PLAYER` → `EnsureXRIWiring` → **THE ZIPTIDE arrival** → wait XRI ready → restore holstered →
`TRAVEL_OK`. Log tags: `BOOT_LOAD`, `TRAVEL_START/OK/FAIL`, `ZIPTIDE_GATE depart/arrive`, `GATE_FAIL`.

**The four locked rules** (`00_LOCKED_CONTRACTS`): (1) world scenes contain no rig/XRI/InputManager/
TravelCoordinator/AudioDirector; (2) `_Boot` is never a destination; (3) `TravelCoordinator.TravelTo` is
the only travel entry; (4) only holstered items travel.

## Part 2 — Assembly DAG (enforced by `DependencyValidator`)
`Core` (no deps) ← `Content` ← `Gameplay` ← `Visuals`(refs Core only) · `Multiplayer`(Core) · `Editor`,
`Platform.Quest`, `Tests`, `Ship` on top. `ZiptideNet/` = Assembly-CSharp (no asmdef) so it sees Photon +
Multiplayer without an asmdef cycle. **Core must never reference Visuals** (validator fails the build).

---

## Part 3 — THE SEAM TABLE (the core: producer → hook → consumer → verifier)

### A. Build-hook chain — every asset producer must be called in `Editor/Build/BuildAndroid.PatchScenesThenAPK`
*If an author isn't hooked, its assets ship stale/missing (the "nothing I fixed worked" class).* **All 17 are hooked ✅.**

| Producer (Editor/Patching) | Produces | Consumed by | Status |
|---|---|---|---|
| WorldLayoutLibrary · ArenaLayoutLibrary | world/arena layout `.asset` | scene patchers at build | ✅ |
| CreatureVariantAuthor | `Resources/Enemies/*` CreatureDefinition | CreatureRuntime by id | ✅ |
| BotProfileAuthor | `Resources/Bots/*` | PvpBot | ✅ |
| BuildingStyleAuthor · CosmeticAuthor · GardenAuthor · EconomyAuthor | style/cosmetic/plant/resource defs | city/garden/economy runtime | ✅ |
| RillLineAuthor | `Resources/Story/RillLines` | RillCompanion | ✅ |
| SkyVistaLibrary + SkyVistaAuthor | vista `.asset` + theme assignment | SkyVistaRig | ✅ |
| ForgeRecipeLibrary + ForgeAuthor | `Resources/Forge/*` recipes + item.forgeRecipeId | ForgeVisualApplier | ✅ |
| ForgeBodyLibrary | `Resources/Forge/Bodies/*` genomes | ForgeCreatureVisualApplier | ✅ |
| ForgeBaker | `Resources/ForgeBaked/*` (gitignored) | ForgeVisualApplier (prefers baked) | ✅ |
| ArenaWeaponAuthor | `Resources/Items/*` arena weapons | ItemFactory | ✅ |
| DevWorldManifestBuilder (Rebuild, LAST) | `Resources/DevWorldManifest` | DevMenu, DevWarpBoard, TravelCoordinator tint | ✅ |

### B. Rig-ensure chain — `Gameplay/.../Player/PlayerRigPersistence` ensures the `_Boot`-owned singletons
*Everything here must be ensured on the persistent rig, never baked per-scene (the old belt bug).*

| Component | Ensured in | Purpose | Verifier | Status |
|---|---|---|---|---|
| XRInteractionManager + InputActionManager | EnsureXRIWiring / EnsurePersistentInputActions | the one input owner | `XRI_READY` | ✅ |
| BeltRig (+ holster sockets) | EnsureBelt | holstered-item travel | `BELT_ENSURED` | ✅ |
| PlayerStunReceiver | EnsureStunReceiver | incoming-fire stun | `PLAYER_HIT` | ✅ |
| CreditsHud | EnsureCreditsHud | credits UI | — | ✅ |
| RillCompanion | EnsureRillCompanion | subtitles + gate lines + memory | `RILL_LINE` | ✅ |
| PingTool · QuickSwap · PlayerAvatarRig | EnsurePingTool | ping / weapon swap / player skin | `PING_AT`,`QUICK_SWAP`,`AVATAR_READY` | ✅ |

### C. String-ID registries (data → asset by ID; never hard refs)
| Registry | ID source | Resolves to | Status |
|---|---|---|---|
| ItemFactory | ItemDefinition.itemId / forgeRecipeId | `Resources/Items/*` + `Resources/Forge/*` | ✅ 5 guns mapped |
| CreatureRuntime | creatureId (zone data) | `Resources/Enemies/*` + behavior switch (CityBuilder.MakeCreature) | ✅ 10 defs |
| ForgeVisualApplier | recipeId | `Resources/Forge/<id>` (+ baked prefab) | ✅ |
| ForgeCreatureVisualApplier | creatureId | `Resources/Forge/Bodies/<id>` | 🔵 2 of 10 authored (rest primitive by design) |
| Melee/gravity items (BreakerBlade, TidePike, Sandbox_GravityGun) | itemId | primitive look — **no forge recipe** | 🔵 intentional (forge look = future polish) |

### D. Applier → consumer (every produced look has a runtime caller)
| Produced | Applier | Called by | Status |
|---|---|---|---|
| gun mesh/maps | ForgeVisualApplier.TryApply | ItemFactory on spawn | ✅ |
| creature skinned body | ForgeCreatureVisualApplier.TryApply | CreatureBehaviorBase.Awake | ✅ |
| creature gait | ForgeCreatureAnimator.Bind | ForgeCreatureVisualApplier | ✅ |

### E. Transport & self-bootstrap seams (the "install a hook / invoke the hook" pairs — A6's risk class)
| Install side | Invoke side | Status |
|---|---|---|
| `ZiptideNet/NetBootstrap` sets `PvpNetHub.OnlineStarter` (RuntimeInitialize, `#if ZIPTIDE_PHOTON`) | `ArenaLobbyBoard` GO ONLINE → `PvpNetHub.StartOnline` | ✅ |
| PhotonPvpLauncher.OnJoinedRoom → `PvpNetHub.SetTransport` | `PvpOnlinePresence` subscribes to `Active.OnPose` | ✅ |
| DevMenu / DevWarpBoard / NetBootstrap `[RuntimeInitializeOnLoadMethod]` | self-bootstrap (no external caller needed) | ✅ |
| ShipCastOffRuntime added by CityBuilder when `sceneName == "W000_DriftIn"` | PUNCH IT → TravelCoordinator | ✅ |

### F. Story flags (`ZiptideFlags`) — granted by completion, consumed by lines/gates/transmission
45 grant sites / 48 consume sites (roughly balanced). Canonical flag→beat map lives in the **story bible**
(`docs/storyboard/STORY_BIBLE.md` + `RillLineAuthor`). Flags for unbuilt worlds (W013+) are authored now
and fire when those worlds ship — 🔵 intentional. Not exhaustively both-sided here; see FINDINGS §F.

### G. Audit-gate coverage — `Editor/Audit/WorldAuditRunner` + rules (the automated wiring surface)
BLOCKER (fails build): world-rig-leak, spawn-safety, singleton-dup, travel-destination, city-geometry,
Forge-recipe-missing, Sky-vista. **WARN-ONLY (pending device baseline): WorldContent, PerfBudget,
Reachability.** ✅ **`Editor/Validation/WiringValidator` (+ EditMode test) NOW FAILS CI** on the
deterministic one-sided seams (build-hook orphan · item→recipe · genome→creature) — menu
`Ziptide → Validate wiring`. See FINDINGS "SAFEGUARDS — Phase 2".

### H. Scene / Build Settings
24 enabled scenes; `_Boot` index 0; boot target = `W000_DriftIn` (guarded by `BootConfigTests`). Every
enabled world/arena has `__SPAWN_PLAYER` + travel; every travel destination is an enabled scene.

---

## Part 4 — THE BOTH-SIDES LAW (how to add a wired system without breaking things)
When you add anything data-driven, you are adding a SEAM. Wire **both** sides in the SAME change, and add
the verifier, or it's a latent gap:
1. **Producer** — an author/library that writes the asset AND is called in `BuildAndroid.PatchScenesThenAPK`.
2. **Consumer** — the runtime that loads it by ID (Resources/registry/factory), never a hard asset ref.
3. **Verifier** — a `ZIPTIDE:` log tag, an EditMode test, or an audit rule that proves the link.
4. **Record it** — a row in this map + `HOW_TO_CHANGE_ANYTHING.md`.
If you can't name all four, you're about to ship a one-sided seam. `WIRING_AUDIT_FINDINGS.md` is the
running proof that every seam has all four.

## 2026-09-30 — W000 checkpoint and completion receipt wiring

| Producer | Consumer / ownership | Verification |
|---|---|---|
| WorldJobLibrary W000 semantic step/placement IDs, revision and replay policy | JobDirector opens MissionCheckpointSession before content spawning | Authoring shape guard; Unity scene generation/audit required |
| CollectibleRuntime placement and RepairableMachine stage changes | Session logical banks + physical snapshot | MissionResumeTests early pickup and four-stage round trips |
| Session completion | MissionRewards → RewardRouter + permanent WorldState receipt | Invalid/overflow batch, replay, legacy import and ledger-pruning cases |
| JobDirector LateUpdate and SaveSystem.BeforeSave | SaveFileStore atomic profile write | Preparation failure, disk retry and backup cases |
| Stored physical state | Pickup omission and silent RepairableMachine.RestoreStage | Presentation cases; XR/device gate still open |

Diagnostics: MISSION_RESTORED, MISSION_RESTORE_BLOCKED, MISSION_PROFILE_REPLACED,
MISSION_COMMIT_FAIL, MISSION_CHECKPOINT_SAVED, plus existing SAVE_OK/SAVE_FAIL tags.
See architecture/FIRST_CONTRACT_RESUME_20260930.md for supported scope and evidence boundaries.

## Private Claims prototype
ScenePatcherSandbox -> ConquestTableRuntime / ConquestTableOnline -> ClaimsMatch -> existing ConquestState and ConquestResolver.
NetBootstrap installs PhotonClaimsLink only with the existing Photon gate. Reliable event 42 uses CLAIMS1- rooms.
Host snapshot -> SaveSystem profile flag. Guest view -> table only. See docs/10_TIDEFRONT.md for restart and limitations.

## Flight and league integration
ScenePatcherSpaceLane -> ShipFlightRuntime -> FlightDirector + ApproachGauge (Resources/FlightGauge.shader).
FlightCourseCore -> FlightSignals.GateCleared -> ConquestMissionRuntime -> MissionAttempt -> ConquestTableRuntime.
ConquestTableLeague -> ClaimsLeague -> ConquestState / ConquestAI -> ConquestSave L and F records.
ClaimsMatch rejects league snapshots; local and remote modes have separate save boundaries.

## FullDevelopment Play
PlayerRigPersistence -> PlayerMenuRuntime (Y or FieldKit wrist) -> LodgePlay. First tap arms for six seconds.
Race/Grow/Build/Claims -> Teach -> SandboxTestLab -> RILL guide. Fly -> SpaceLane_Trial; Arena -> Arena_Cistern.
All use TravelCoordinator. Race finish, flight qualification, first delivery, guided belt completion and a local
Claims end-turn light five profile stamps. Arena is free play. No APK or device readiness inferred from menu tests.

### Pilot 05 - opening route
DispatchKiosk -> JobDirector.Runtime -> FirstHourW001Orchestrator (MOSS_GUIDE, target bearing and RillCompanion subtitle; not a mission writer). Look for the dome, antennae, then barrel roofs. Verify job resume and intro when skipping the comfort console. QuestDeviceCorrectionsRuntime samples once after travel; PlayerSafetyRuntime remains responsible for implausible poses. BeltDispenserRuntime -> BeltFloorRuntime.TurnModule -> BeltFloorSave.RecordTurn. WateringCanRuntime uses tilt or XR grab activation -> GardenPlotRuntime.TryTend -> GardenService. FoundryShell only owns render geometry. No new save keys.

### Pilot 06 / Canal Works
- CityBuilder.BuildDistrict consumes window RNG before QuayFronts. Only ToxicCity without a building style; decorative facades are culled at bridge/door approaches. Ground bridge rails end inside supported pads. Compare CANAL_FRONTS per district and regenerated audit; mesh is scene-owned. RingCityBuilder is separate. No navmesh routing implied.
- BeltFloorRuntime captures authored sections before overlay. A missing authored cell exposes a service socket; BeltDispenserRuntime driver uses RepairAt -> PlaceCellFromHand -> original persistence. Loose roller stays available; no salvage currency. Hand-built additions outside the original plan have no restore socket. TurnModule changes direction without clearing cargo.
- GardenPlotRuntime glyphs reflect seed, tend and readiness. DroneRuntime skimmer casing is visual-only; SkyVistaRig.AddIceBands shares the orbital body transform.

### First Light / Pilot 07
FirstHourW001Orchestrator.GuideCity -> OpenPort uses __TOXIC_CITY_ROOT/Connections/Bridge_CanalRow_Dispatch. Keep that authored link or update the binding. SignalOnline reads toxiccity_contract steps after a credited repair or W001_COMPLETE / toxiccity_complete. No new grant, movement, input or save. Missing bridge leaves direct marker guidance. FoundryShell.Loft uses aft-to-bow elliptical stations. Fleet and gate are runtime visuals outside static scene budgets. Verify sightlines, clearance and telemetry MOSS_FLEET, MOSS_SERVICE_RESTORED with tools/moss_playtest.py. Already complete profiles should not emit a new restore on entry.

### W002 / Second Spring (local Pilot 08)
WorldJobLibrary.SpecFor pins valve to works, not ruin. Generated pack -> JobDirector creates Machines, Collectibles, Gardens, BuildSockets. RepairableMachine owns stage, valve return and cosmetic gauges. FirstHourW001Orchestrator.GuideCinder shares bearing and RILL cue; same scene director and kiosk required. Root/child names are binding contracts until typed handles replace them. Optional grove and socket hints are proximity-based, not new progression. No restored river, defense event, planting requirement or key fix implied. CityLandmarkAuthoringTests verifies generated pack reach data only. Verify CRT on device: dropped valve, early sample, exact-once reward and resume. tools/moss_playtest.py reports ordered campaign landmarks by process; review actual travel between them and note partial saves.

### Return path / Homecoming
WorldStubGenerator.EnsureTravelStation -> W002_DryCisternExit_WorldPack -> WorldTravelStation -> TravelCoordinator -> W000_DriftIn. Cinder alone overrides FirstOtherBuildSceneName. Pilot 08's generated door targeted the test room. W000 still has a lab shortcut. The intended campaign starts at the helm, not that door. The flight dock has BOTH a home return and a station for ToxicCity; test the latter with artifact_half_a holstered. ToxicCity_WorldPack supplies artifact_half_b. KeySocketRuntime seats the joined key on the boarded ship for W002. Check mission flag toxiccity_complete independently: a launch gate and a story flag are different conditions.
tools/moss_playtest.py follows seven ordered indicators per process (ship / space / Moss / Moss receipt / Cinder / Cinder receipt / home). An intermediate home stop is optional. Review extra trips, lifecycle and key events separately; matching all seven is not proof of a first-time run. Partial saves should not be scored as failures.

### Pilot 10 / Undertow
Moss and Cinder use revision 1 one-time jobs. JobDirector.Checkpoints -> MissionCheckpointSession -> MissionRewards. Keep step IDs and placement IDs stable in generators and assets. Only new grants emit JOB_REWARD_GRANTED. Check MISSION_RESTORE_BLOCKED and MISSION_COMMIT_FAIL in moss_playtest.py.
Earned halves -> KeySocketRuntime berth recovery -> ArtifactJoinRuntime -> seat -> ShipCastOffRuntime -> TravelCoordinator -> ZiptideGateEffect / Resources/Undertow.shader. Ordinary flight keeps its wake. Check ARTIFACT_CRADLE, KEY_SEATED, ZIPTIDE_GATE and TRAVEL_OK on device. GPU EditMode captures prove isolated render only.

### Clear view / SLV-01
PlayerAvatarRig.Wear -> SuitAvatar.BindLocal -> only glove branches. RillCompanion.ShoulderPoint uses eye-relative clearance. ToxicCity_Theme -> SkyVistaRig -> Resources/MossDusk + MossPanorama, otherwise baked fallback. No second body on painted vista.
ScrapperPrefabBuilder -> Ship/Prefabs/SLV01_Scrapper -> ScrapperBoardingAndHelmRuntime -> ShipFlightRuntime -> FlightInputCore.WithHelm. Physical selection overrides only corresponding axes. Check launch versus cast-off owner and moving cockpit alignment on hardware. See project_art_plan/ANTIGRAVITY_HERO_BRIEFS.md.

### Pilot 12 / Quest regression follow-up
FirstHourObservationAdapter.ActiveBeatId -> RillCompanion.TutorialBearing while FH_LOOK_AT_RILL is tracking (18 degree cone, 0.75 seconds). Outside the tutorial ShoulderPoint limits idle/speech offset to ~21-31 degrees. Suit gloves unchanged.
ShipFlightRuntime.physicalHelmEnabled defaults off. Sticks own flight; optional physical axes only when explicitly enabled. Hold X/B for 0.55 s, release before next roll. PILOT_AXES reports input, centering gate and speed. Verify on Quest.
SkyVistaRig and MossPanorama use queue 2501 after the skybox and before transparent effects. RepairPartSafetyRuntime accepts a 20 cm home tolerance even on trays beyond the 3 m machine leash.

### SpikeStalker / Pilot 13
Editor Ziptide/Art/Build SpikeStalker (SpikeAuthor.Build) imports staged Art/Generated/SpikeStalker_Bot, remaps the two FBXs to Mat_SpikeStalker_Bot and corrects FBX empty offsets on the generated prefabs only. Run after changing source FBX or maps. Resources/Enemies/spike_stalker.asset uses the normal CreatureRuntime definitions. SandboxTestLab only, Editor/Development: WorldRuntime.Start -> active __SPAWN_enemy marker -> SpikeStalkerCombatRuntime.Place before nullable worldProfile. Look for SPIKE_SPAWN at (10.7,0,11.8). Existing CreatureRuntime controls hit/disable, signal and 12s reset. SpikeStalkerHitReactionRuntime uses property blocks, four reusable visual projectiles, no reward. SpikeContracts checks renderer/material, bones, anchors, hit geometry and heat. Separate headset proof still needed for reach, occlusion, actual frame cost and motion.

### Hero pilot 14 / local source, not deployed
SpikeStalkerCombatRuntime -> bounded home patrol or clear-sight approach to 5 m planar range. Travel drives temporary thigh/shin pose only on the clipless rig; remove fallback when adopting animation and coordinate right-arm ownership. SpikeMotionTests uses the Resources prefab in PlayMode. This is not a visual approval or evidence of sandbox pathing.
CityBuilder disables replaced hull proxies before adding SLV01_Scrapper. ShipBoardingStation, ShipBoardingPresentationGuard and ShipCastOffRuntime resolve Col_CockpitDeckFloor for that ship; no extra seat/rails. ScrapperPrefabBuilder and prefab must agree on ramp and roof. ShipBoardingStation.PlaceTrackedRig offsets tracked XZ only for deck hops, not flight seating. SpikeContracts includes an offset camera and centerline prefab collision check. Rebuild scenes before device testing; test visible hull, recenter, return, station rays, stair edges and launch separately.
SpikeAuthor.ReviewV02 builds an editor-only controller and candidate in Assets/Ziptide/Editor/SpikeReview/v02. SpikeMotionTests exercises both candidates. SpikeStalkerCombatRuntime uses clip states when a controller is assigned, procedural fallback otherwise. Do not substitute screenshots for device evidence.

### Local Spike cue review
SpikeMotionTests.ReviewClipsDriveBonesAndLaunch: set ZIPTIDE_SPIKE_CAPTURE to a fresh directory before Unity PlayMode to write warning, launch and impact PNGs. Controlled Unity frames only. SpikeStalkerCombatRuntime uses Resources/Audio/Spike/{step,charge,launch,impact} spatial cues and walk half stride 0.595 m. SpikeStalkerHitReactionRuntime swaps the review atlas during peak heat. Beacon is a transient effect; legacy prefab retains tint fallback. ScrapperBoardingAndHelmRuntime reads controls relative to local rest rotations.
Review v02 uses a BarrelTip under Hand_R from the generator barrel axis. Preserve the original FBX empties. Recheck handedness and socket against each new export; do not assume v03 matches.

Hero assets and level work: [read the workflow and W001 intake before editing](project_art_plan/HERO_AND_LEVEL_WORKFLOW.md).

VehicleRuntime.IsRiding -> SkiffWaterLockRuntime -> CanalRide (one local pilot) -> CanalStalkerBehavior. No scene scan; do not count proximity as boarding.

SkiffWaterLockRuntime -> QuayRun (CanalWaterCore.cs) -> reusable signal arch. CanalRide.TakeYaw and hull position feed VehicleRuntime before FlightModel.Tick so FixedUpdate bank corrections persist. Keep W001 on-foot route independent.

Pilot 18: QuayRun (gate plane crossing, hazard timers, dodges) -> SkiffWaterLockRuntime.Pursuit -> DroneThreatPresentationCore + reusable visual proxy. No DroneCombatBehavior or profile mutation. Separate real city enemies may still engage. Search ZIPTIDE: QUAY tag / evade / finish. Check short rider view, left and right starts, stop during charge, pause, bank recovery and dismount. Validate actual gate clearance and city patrol overlap before enabling rewards.

### Pilot 19 / Game Forge V2
docs/production/GAME_FORGE_V2.md -> game_forge/baseline.json and W001/W002 cards -> tools/game_forge_gate.py. --design is preflight; full checks require generated scenes. W001 WorldSpec -> flats_half -> JobDirector.PickupPosition (adds .9 m) -> survey_flats -> FirstHourW001Orchestrator prioritizes unclaimed B during report_berth. Quest clearance pending. W002 BioRefiner target uses existing RecipeDefinition -> RecipeService total per ID -> ProductionGraph only starts after successful debit -> RewardRouter. No live bench or weapon consumer asserted.

Pilot 20 local: ScenePatcherSpaceLane -> SpaceSalvageItemRuntime.WithinPass checks moving beacon relative to pilot (segments >=10m treated as resets); arm retains MaterialiseNow. Space beacon and WreckLatchRuntime share a two-note cue. W001 flats_half only: JobDirector -> CollectibleRuntime.Init -> split release (either order), nearby WAKER_LOG_FLATS shortcut or 25 s nearby assist. Only the existing pickup awards B. GuideCity reads IsOpen. Unfinished latch resets on reload; no new save fields. WreckLatchTests synthetic selects, not real grip reach. Verify log-first, late log, left/right alone, suspend, assist, marker after unlock and actual mission credit.

Pilot 21 local: staged SLV01_Scrapper/v02 -> Ship/Art/Scrapper (original GUIDs) -> ScrapperPrefabBuilder incl lever offsets and CargoRack_2 -> ship prefab. ShipBoardingStation takes native anchor XZ with floor proof; serialized cockpitLocalPos stays layout origin for panels, quarters, etc. ScenePatcherSpaceLane subtracts actual anchor, not legacy z3.45. Recheck old saves, beam clearance, helm release, reach and all four lever axes on device. Do not rerun the v01 Blender generator over v02.
SalvageSkiff/v01 -> Ship/Art/SalvageSkiff -> SalvageSkiffAuthor.Refresh (also rebuilds SLV) -> Resources/Vehicles/SalvageSkiffView -> VehicleRuntime.BuildSkiff; Quay finish plays Crane_Work. Preserve FBX local orientation, seat/hand offsets and 0.5 m hover until seeing foil submersion in motion. RillCompanion/v02 -> Resources/RillShell.json -> FitShell bronze materials except dynamic iris. PilotVesselTests checks runtime instantiation, hook motion, socket registration and shell.

Pilot22: AugmentAuthor -> Resources/Items -> ItemFactory.FindDefinition -> FieldKit Cargo / AugmentPickupRuntime -> DashLocomotion.Loan (FieldLoan in AugmentCore). Y > Cargo > Run or Jet. Hold L3 for 1.35x sprint window 12s or A at takeoff for up to .65s assist per jump over 15s. Shared 24s recharge. Travel clears; no save/network. W001/W002/Sandbox only. Check menu, climb, ride and ceiling at short/tall heights. W001 relay_signature -> W002 pump is planned only.

Pilot23 supersedes Pilot22 one-burn jump. FieldLoan.Jet -> DashLocomotion.HandleJump -> CharacterController; JetBurn heat and TimeMeter -> FieldKit.TickMeter + right haptic. JetPackAuthor.Bake -> Resources/Avatars/JetKit -> PlayerAvatarRig + SuitAvatar.ShowBack + SlipstreamCircuit display and Cargo miniature. Pack local and preview only. Test grab/menu/low ceiling, lock release, dip on relight, fall after 15s and skin swaps on Quest.

Pilot24: tools/bake_undertow.py (numpy) -> Resources/UndertowAudio/{Call,Answer,Pipe1..6} and Content/Audio/Clips/Understone.wav. TravelCoordinator -> ZiptideGateEffect -> Undertow.shader, Sfx and haptics, Cozy attenuation. F008/F009/F011 motif = bells 1,3,5 at 247.5,371.25,495 Hz. W002_DryCistern_WorldPack -> Understone.asset -> AudioDirector music; BiomeAmbience separate. No live bell hits wired yet. On PC audition Builds/UndertowPreview.wav (illustrative 333ms gap, actual load varies). Check RILL intelligibility, Sfx mute, Cozy, slow loads and both eyes.


## Pilot 25 | expedition candidate
ToxicCity WorldRuntime.Start -> __FLATS_EXPEDITION_SITE -> ExpeditionKit.Wreck uses marker offset, ladder and ZipBoard. JobDirector -> RepairableMachine.Init(cistern_pump) -> ExpeditionKit.Fit; RestoreStage before Start suppresses replay. Pipe1/3/5 automatic; repeat via six bells for optional gold glyphs. W002_DryCistern only: climb plus DeckPath. Sandbox dev spawn prefers Expedition/SpikeStalker_Bot v04; Enemies fallback. Do not infer v04 behavior from old prefab tests. See ExpeditionTests.

## Pilot 25 equipment
JetPackAuthor.Bake -> Resources/Avatars/JetKit -> SuitAvatar.BackMount / FieldKit preview / SlipstreamCircuit display. JetPackView reads JetBurn. VehicleRuntime suppresses the pack during skiff seating and releases it on either exit. Owner renderers stay hidden. No replicated loadout changes.

## Forge scale review
baseline.json checks.scale -> registered W001/W002 plans and new card templates -> game_forge_gate.coverage and --review -> measured headset verdict in GAME_FORGE_V2.md. Lesson matching uses the same category ID.

## Pilot 26 | checks across owners

- Inspect the authored canal channel and dock datum before VehicleRuntime starts. Test a bridge, blocked water edge, dismount, remount and recall. Verify free locomotion after exit.
- Follow each Scrapper lever from the builder through the prefab into both gameplay states. Confirm interactable type, local pivot, grip, release and second selection while moving.
- Bake ToxicCity, reopen it, construct the wreck and sweep both cable and body. Compare serialized endpoints inside the APK. Inspect supports and hand height separately.
- RILL in Sandbox with FullDevelopment, DevWarpBoard, the QA package and no lesson active exposes Cinder QA. Confirm twice in five seconds. SaveSystem saves normally before switching to a cloned profile and cinder-practice.json. TravelCoordinator loads W002. Restart the app to exit. Compare ordinary flags and inventory before and after. Test normal A, B, report, join, key seat and punch separately.
- City descent from SpaceLane_Trial uses the reentry arrival. Verify keyed travel still gets its gate, sound and haptics. Compare the same APK hash in the build manifest and the continuous capture.
- Verify RingCityBuilder causeways and CityBuilder southern road together. Check a 3.65 m air gap over the water and walk the approach in both directions. ToxicCityVehicleBuilder supplies SkiffLanding separately from the painted pad. Keep Duet's simulated fixtures separate from ExpeditionProbe and require an actual target hash for headset evidence.
- Follow the QA build from BuildAndroid through PilotFingerprint to Pilot26Fingerprint.txt in Resources. Check the packaged digest and QA_INPUTS on boot. SpatialExporter writes collider axes, guided feet and handle height. Check those against the independent ExpeditionProbe. Pilot26Yard builds the QA inspection models only. Confirm the full-size preview can be entered and exited on foot.
