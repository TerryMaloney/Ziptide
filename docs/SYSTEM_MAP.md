# Ziptide system map

Read AGENTS.md first. This is a routing table, not certification. Source names below are exact file stems, checked by tools/project_context.py. Search a term there for local paths, declarations and tests. The right column is what to inspect or prove, not a claim it works on device. Missing locally? Check other worktrees before reimplementing.

| Need | Start with these files | Extension path / boundary |
|---|---|---|
| Startup, exposure, XR | ScenePatcherBoot RecoveryExposureProfile RecoveryRuntimeGate | _Boot owns the persistent rig. Check FullDevelopment vs GoldenSlice before diagnosing absent features. |
| Travel, worlds and mission identity | TravelCoordinator WorldRuntime WorldPackDefinition WorldPackValidator WorldGating | 69 catalog rows, 13 authored campaign packs. Preserve return path and spawn markers. Replay a round trip with the same profile. |
| Jobs and story | WorkOrders LodgeDispatch MissionRewards JobDefinition JobDirector FirstHourContractAuthor RillLineLibrary | Trace author to live marker, completion receipt and resume. See architecture/MISSION_PERSISTENCE_CONTRACT.md. |
| Help, inventory and tutorial | LodgePlay FieldKit PlayerMenuRuntime RillCompanion WristScanner | Extend existing partial menu and RILL guides. Check device input conflicts and owner changes. |
| Profile and currency | PlayerProfile ProfileSerializer SaveSystem ResourceLedger | RewardRouter lives in ResourceLedger. Preserve idempotent receipts; test reload and old saves. |
| Definitions and crafting | DefinitionRegistry RecipeDefinition EconomyAuthor | Check IDs and Resources paths, producer and consumer. Legacy item, pack, skin and ship keys differ. |
| Abilities and progression | AugmentAuthor AugmentCore AugmentController FieldKit | Equip active/passive via AugmentLoadout and AugmentClock. Permanent Harvest Sense uses FieldRewards flags; no universal grant catalog. |
| Gardens, seeds and rewards | GardenAuthor GardenService GardenPlotRuntime BloomWorks FieldKit | Plant state, delivery receipt, seed journal, ready indicator. Check interrupted delivery and duplicate payout. |
| Machines and conveyors | MachineDefinition BeltLattice BeltRoute BeltFloorRuntime BeltBlueprintTests | Conveyor cells are NOT structural voxels. Check route, jam, blueprint and persistence. |
| Story world authoring | FoundryCatalog WorldSpecCompiler WorldLayoutLibrary CityLayoutDefinition ScenePatcherToxicCity | Compiler replaces lists; reconcile spec before reimport. Inspect actual layout and build hook, not just JSON. |
| Districts and architecture | CityBuilder RingCityBuilder BuildingBuilder BuildingStyleDefinition | Keep roads, anchors, doors and RNG order stable. Sample comparison omits full city bake. |
| Batch variants and skins | ForgeDrop ForgeDropStudio CosmeticAuthor CosmeticLocker | Drop Studio previews 13 families. All outputs are drafts. Promote through reviewed specs only. See production/FORGE_DROP_STUDIO.md. |
| Visual recipes and review | ForgeRecipeDefinition ForgeBaker ForgeDependencyAuditor ForgePhotoBooth ModelReview ArtModuleRegistry | Preserve locked work. Validate source, bake, actual visual consumer and headset cost. |
| Terrain and foliage | TerrainField ScatterField WorldExperienceBuilder WorldDressingBuilder TerrainChunks | Campaign bake uses first four. Phase 2 reuses Fbm and Poisson; Burst height buffers only, no live streamer. |
| Building and collapse | Blueprints WorldGridManager WorldGridTests | JSON to 3m socket placement to island events. No WFC, scene physics or player binding. See production/WORLD_FORGE_PHASE_1.md. |
| Pooling and chunk budgets | PoolCore GamePool FixedBank WorldTerrainTests | Elastic legacy vs preplaced hard cap. Separate bank per family. See production/WORLD_FORGE_PHASE_2.md. |
| Traversal and comfort | DashLocomotion ClimbRuntime GrappleAnchorRuntime ZiplineCore | Check rig authority, existing climb and input semantics before mantle work. |
| Heroes and companions | SuitAvatar SuitAvatarAuthor PlayerAvatarRig RillCompanion | LodgeRigs.json maps Goliath/Apex look IDs, head hiding, local hands and remote pose fallback. JSON hardpoints are contracts only. |
| Creatures | CreatureDefinition CreatureVariantAuthor ForgeCreatureBody ForgeGaitMotor | Verify body, animation, spawn references, habitat and population costs. |
| Ships and vehicles | ApproachGauge FlightDirector ShipFlightRuntime FlightCourseCore FlightSignals ShipDefinition ShipLoadoutCore ShipHullBuilder VehicleAuthor VehicleDefinition | Keep doors, slots, seats, handling and saves compatible; definitions alone do not prove spawn. |
| Arena, race and multiplayer | ArenaLayoutDefinition BotBrain PvpNetHub SlipstreamCircuit SlipstreamLap | Separate local round logic from remote replication. Two clients required for paired claims. |
| Strategy | ClaimsLeague ConquestTableLeague ClaimsMatch PhotonClaimsLink ConquestTableOnline ClaimsMap ConquestTableRuntime ConquestCatalog ConquestRules ConquestSave ConquestMissionRuntime | Online: host saves, guest syncs; table only. Verify two devices before promotion. |
| Audio, sky and effects | AudioDirector VfxFactory VfxRecipeDefinition SkyVistaAuthor ThemeAuthor | Check pooled lifetime, scene transitions, shared materials, silent fallbacks. |
| Build, audit, headset | BuildAndroid RecoveryBuildAndroid WorldPackAuditRules | tools/dev_preflight.ps1 first. docs/QUEST_RECOVERY.md for device steps. Distinguish editor, APK and headset evidence. |
