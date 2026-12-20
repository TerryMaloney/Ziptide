# Ziptide system map

## Pilot 27 engineering scope

VehicleSafetyRuntime checks VehicleRuntime.OnCanal before probing ground. RestoreSupportedPose updates the rider, vehicle and steering state together. See PilotVesselTests and the 27B results.

Ship ? Pilot26Yard imports Scrapper04 and Skiff at unit scale. ScenePatcherSpaceLane binds ScrapperBoardingAndHelmRuntime, MountedControl, ScrapperGrabbingArmRuntime and ShipFlightRuntime. ToxicCityVehicleBuilder binds VehicleRuntime and SkiffWaterLockRuntime. Existing ground berths and standalone prefab remain legacy. FieldKit reads JobDirector and ShipCastOffRuntime. ToxicCityStageA batches static trim, ToxicCityStageB supplies signs and lamp lenses. Scope and verification are in docs/pilot27/LOCAL_INTEGRATION.md.


Read AGENTS.md first. This is a routing table, not certification. Source names below are exact file stems, checked by tools/project_context.py. Search a term there for local paths, declarations and tests. The right column is what to inspect or prove, not a claim it works on device. Missing locally? Check other worktrees before reimplementing.

| Need | Start with these files | Extension path / boundary |
|---|---|---|
| Startup, exposure, XR | ScenePatcherBoot RecoveryExposureProfile RecoveryRuntimeGate | _Boot owns the persistent rig. Check FullDevelopment vs GoldenSlice before diagnosing absent features. |
| Travel, worlds and mission identity | TravelCoordinator WorldRuntime WorldPackDefinition WorldPackValidator WorldGating | 69 catalog rows, 13 authored campaign packs. Preserve return path and spawn markers. Replay a round trip with the same profile. |
| Jobs and story | WreckLatchRuntime WreckLatchTests SpaceSalvageItemRuntime CollectibleRuntime MissionCheckpointSession JobCheckpointTests RepairPartSafetyRuntime KeySocketRuntime ArtifactJoinRuntime MiningRigRuntime WorkOrders LodgeDispatch MissionRewards JobDefinition JobDirector DispatchKiosk FirstHourW001Orchestrator FoundryShell JobRuntimeRepairTests WorldJobLibrary WorldStubGenerator RepairableMachine CityLandmarkAuthoringTests FirstHourContractAuthor RillLineLibrary | Cinder guide reads live steps; optional economy is not a job gate. Moss fleet reads credited relay progress or saved completion; cosmetic only. Trace author to live marker, completion receipt and resume. See architecture/MISSION_PERSISTENCE_CONTRACT.md. |
| Help, inventory and tutorial | LodgePlay FieldKit PlayerMenuRuntime RillCompanion WristScanner | Extend existing partial menu and RILL guides. Check device input conflicts and owner changes. |
| Profile and currency | PlayerProfile ProfileSerializer SaveSystem ResourceLedger | RewardRouter lives in ResourceLedger. Preserve idempotent receipts; test reload and old saves. |
| Game Forge V2 level contracts | WorldJobLibrary WorldStubGenerator FlatsSiteAuthor ScenePatcherSpaceLane | docs/production/GAME_FORGE_V2.md and tools/game_forge_gate.py. Scale and usable space required on every world card. Design coverage cannot prove device fit. |
| Definitions and crafting | DefinitionRegistry RecipeDefinition EconomyAuthor RecipeService ProductionGraph GoldenMetaLoopTests | Check IDs and Resources paths, producer and consumer. Legacy item, pack, skin and ship keys differ. |
| Abilities and progression | AugmentAuthor AugmentCore AugmentController FieldKit DashLocomotion JetPackAuthor JetPackView PlayerAvatarRig SuitAvatar VehicleRuntime | Mk2 uses JetBurn for visual state, hides on skiff. JetBurn thermal assist; AbilityMeter and SOCKET_Back: docs/production/GAME_FORGE_V2.md. FieldLoan in AugmentCore uses AugmentClock. FieldKit or AugmentPickupRuntime -> DashLocomotion for timed sprint/jet on foot in W001/W002/Sandbox. Separate from AugmentLoadout; no replication. Permanent Harvest Sense uses FieldRewards flags; no universal grant catalog. |
| Gardens, seeds and rewards | GardenAuthor GardenService GardenPlotRuntime WateringCanRuntime BloomWorks FieldKit | Plant state, delivery receipt, seed journal, ready indicator. Check interrupted delivery and duplicate payout. |
| Machines and conveyors | MachineDefinition BeltLattice BeltRoute BeltFloorRuntime BeltDispenserRuntime BeltFloorSave BeltBlueprintTests | Conveyor cells are NOT structural voxels. Check route, jam, blueprint and persistence. |
| Story world authoring | FoundryCatalog WorldSpecCompiler WorldLayoutLibrary CityLayoutDefinition ScenePatcherToxicCity | Compiler replaces lists; reconcile spec before reimport. Inspect actual layout and build hook, not just JSON. |
| Districts and architecture | CityBuilder RingCityBuilder BuildingBuilder BuildingStyleDefinition | CityBuilder.QuayFronts merges Moss facades, filters approaches, RailInset preserves exposed rail spans. Keep road anchors, doors and RNG order stable. Sample comparison omits full city bake. |
| Batch variants and skins | ForgeDrop ForgeDropStudio CosmeticAuthor CosmeticLocker | Drop Studio previews 13 families. All outputs are drafts. Promote through reviewed specs only. See production/FORGE_DROP_STUDIO.md. |
| Visual recipes and review | ForgeRecipeDefinition ForgeBaker ForgeDependencyAuditor ForgePhotoBooth ModelReview ArtModuleRegistry | Preserve locked work. Validate source, bake, actual visual consumer and headset cost. |
| Terrain and foliage | TerrainField ScatterField WorldExperienceBuilder WorldDressingBuilder TerrainChunks | Campaign bake uses first four. Phase 2 reuses Fbm and Poisson; Burst height buffers only, no live streamer. |
| Building and collapse | Blueprints WorldGridManager WorldGridTests | JSON to 3m socket placement to island events. No WFC, scene physics or player binding. See production/WORLD_FORGE_PHASE_1.md. |
| Pooling and chunk budgets | PoolCore GamePool FixedBank WorldTerrainTests | Elastic legacy vs preplaced hard cap. Separate bank per family. See production/WORLD_FORGE_PHASE_2.md. |
| Traversal and comfort | DashLocomotion ClimbRuntime GrappleAnchorRuntime ZiplineCore | Check rig authority, existing climb and input semantics before mantle work. |
| Heroes and companions | SuitAvatar SuitAvatarAuthor PlayerAvatarRig RillCompanion FirstHourObservationAdapter | LodgeRigs.json maps Goliath/Apex look IDs, owner-only glove view, full preview and remote pose fallback. JSON hardpoints are contracts only. |
| Creatures | SpikeMotionTests SpikeAuthor SpikeContracts SpikeStalkerCombatRuntime SpikeStalkerHitReactionRuntime CreatureDefinition CreatureVariantAuthor ForgeCreatureBody ForgeGaitMotor | Verify body, animation, spawn references, habitat and population costs. |
| Ships and vehicles | SalvageSkiffAuthor PilotVesselTests SkiffWaterLockRuntime ScenePatcherSpaceLane ShipBoardingStation ShipBoardingPresentationGuard ScrapperBoardingAndHelmRuntime ScrapperPrefabBuilder ApproachGauge FlightDirector ShipFlightRuntime FlightInputCore FlightCourseCore FlightSignals ShipDefinition ShipLoadoutCore ShipHullBuilder VehicleRuntime ShipCastOffRuntime VehicleAuthor VehicleDefinition ScrapperPrefabBuilder ScrapperGrabbingArmRuntime ScrapperBoardingAndHelmRuntime ScrapperInteriorPersistence | Keep doors, slots, seats, handling and saves compatible; definitions alone do not prove spawn. |
| Arena, race and multiplayer | ArenaLayoutDefinition BotBrain PvpNetHub SlipstreamCircuit SlipstreamLap | Separate local round logic from remote replication. Two clients required for paired claims. |
| Strategy | ClaimsLeague ConquestTableLeague ClaimsMatch PhotonClaimsLink ConquestTableOnline ClaimsMap ConquestTableRuntime ConquestCatalog ConquestRules ConquestSave ConquestMissionRuntime | Online: host saves, guest syncs; table only. Verify two devices before promotion. |
| Audio, sky and effects | ZiptideGateEffect TravelCoordinator AudioDirector VfxFactory VfxRecipeDefinition SkyVistaAuthor SkyVistaLibrary SkyVistaTexture SkyVistaRig ThemeAuthor | MossDusk painting via MossPanorama for w001_toxic_venice. Check pooled lifetime, scene transitions, shared materials, silent fallbacks. |
| Build, audit, headset | BuildAndroid RecoveryBuildAndroid WorldPackAuditRules | tools/dev_preflight.ps1 first. docs/QUEST_RECOVERY.md for device steps. Distinguish editor, APK and headset evidence. |

| Opening presentation | FoundryShell DroneRuntime BeltMinePortRuntime QuestDeviceCorrectionsRuntime PlayerSafetyRuntime CreatureRuntime | Grouped turned parts for cabins, machines and canal landmarks. Do not lower valid tracked adult eyes. Test both eyes and head motion on hardware. |

| Foundry inscriptions and route reports | ShellGlyphBaker WorldJobLibrary | tools/game_forge_report.py and tools/game_forge_gate.py; docs/production/game_forge/foundry_script.json; design registry, no rendered atlas yet. PR124 reader in separate checkout. |

| Crossing and sonic signature | TravelCoordinator ZiptideGateEffect AudioMixSettings WorldStubGenerator AudioDirector | tools/bake_undertow.py; docs/WIRING_MAP.md. Generated clips, three gate beats and W002 score. |


## Pilot 25 | expedition candidate
ExpeditionKit.cs owns W001 wreck dressing and W002 pump response. ExpeditionAuthor.Bake creates Resources/Expedition from Art/Pilot25. ExpeditionProbe.Run measures collision in local generated scenes, no scene save. See WIRING_MAP.

## Pilot 26 | start here for Quest regressions

- VehicleRuntime calls SkiffWaterLockRuntime and CanalWaterCore for canal movement. Exercise edge rejection, overhead geometry and dock fallback. ScrapperPrefabBuilder owns four mounted controls. MountedControl supplies relative hand input to ScrapperBoardingAndHelmRuntime and ScrapperGrabbingArmRuntime.
- ScenePatcherToxicCity and ToxicCityStageA own city layout and frontage. RingCityBuilder and CityBuilder share crossing geometry. ToxicCityVehicleBuilder places the skiff return pier. ZiplineRuntime owns cable and rider movement. ExpeditionKit creates the wreck route. ExpeditionProbe.CheckCity measures the baked scene with the runtime wreck present.
- FieldKit extends PlayerMenuRuntime. Check wrist pose, RILL page and Cinder QA here. SaveSystem owns the practice profile. TravelCoordinator remains the scene authority. ShipCastOffRuntime, ZiptideGateEffect and ReentryArrivalRuntime own different transition phases.
- QuestDeviceCorrectionsRuntime and MeleeGripCore own the sword correction and target respectively. SpikeStalkerCombatRuntime handles the bolt. ClimbRuntime handles last-hand release. RuntimeHealthMonitor reports Unity frame time.
- Local evidence runs through tools/forge_spatial_gate.py and tools/forge_provenance_gate.py. See docs/pilot26/LOCAL_INTEGRATION.md. A scene probe, CPU fixture, APK inspection and playtest cover distinct claims.
- Pilot26Yard and ScenePatcherSandbox own the QA yard. BuildAndroid calls PilotFingerprint after the scene bake. RuntimeHealthMonitor logs the digest at startup. SpatialExporter writes the Sandbox and city snapshots. ExpeditionProbe checks live physics.
