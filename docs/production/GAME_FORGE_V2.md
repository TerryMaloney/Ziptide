# Game Forge V2 | Opening campaign and reusable world review

**Read first:** docs/SYSTEM_MAP.md, current HANDOFF, storyboard/v2, BASE_GAME_WORLD_CONTENT_MATRIX and BASE_GAME_CONTENT_FACTORY_READINESS. Those own lore, scope and production policy. This layer checks playable sequences across existing systems. It never writes scenes, spawns a second job director or awards progress. The baseline prompts are mandatory design decisions, not mandatory activities. A quiet world can say "No driving: shafts are too narrow; use a tram" rather than add a pointless vehicle.

## Repeat for each world
1. Run python tools/project_context.py --all <concept> and inspect the opening scene, boot path, world pack, actual GUID-linked job chain, flags, exits and existing asset owners. Identify one visible local problem and one lasting change.
2. Run python tools/game_forge_gate.py --new W003. Review stdout; save as UTF-8 to docs/production/game_forge/W003.json ONLY for a new card. Do not overwrite the world's existing Unity content. Fill every answer, then register the ID in baseline.json worlds in campaign order. For branches spanning alternative campaigns, author separate dependencies; this validator models one linear guaranteed inventory, not mutually exclusive paths.
3. route rows = [id, target minutes, required facts, granted facts, action, recovery]. Facts are design-level milestones, not new save flags. extras = [id, departure beat, later rejoin beat, minutes, activity]. Required facts cannot come from extras. A beat may summarize several physical actions. Keep IDs stable; profile state, not a design card, authorizes travel.
4. steps = actual ordered job step IDs; bindings = expected serialized values per step. sceneFiles = scene path stems relative to Scenes, with distinctive tokens. assets = pack arrays with field matches and optional minimum. spec = optional WorldSpec stem. requires = actual pack flags. exit = expected exit scene. Use the source compiler or author, then regenerate and diff. Do not silently replace contract data to make a check green.
5. Run python tools/game_forge_gate.py --design (also local preflight). Then generate scenes and run python tools/game_forge_gate.py --review for a printable route and review sheet. Run python tools/worldspec_contract_gate.py and tools/dev_preflight.ps1. Review missing inputs, scene GUIDs, build list, sample supply, recipes and ambience. A token can be disabled; a marker may be unreachable. Check runtime separately. Tests: python -m unittest tools.tests.test_game_forge_gate.
6. Build the main route at player height first. Walk the alternate path both ways. Use HERO_AND_LEVEL_WORKFLOW.md for every close-up asset. Capture key poses, audio with music muted, interaction reach, recovery and the heaviest view. Tie each evidence entry to a check ID and a local report path with revision, APK hash, device, scene, outcome and time. Counts are references only, never approval.
7. Whenever a playtest reveals a missing rule, add one stable question to baseline.json checks. The checker reopens ALL registered cards until answered. If a defect is machine-testable, add a binding or invariant and a failing example in tools/tests/test_game_forge_gate.py. Update SYSTEM_MAP, WIRING_MAP and HANDOFF. Do not create another status board.

## Opening cut | 89 minute target, not observed time
Main 79 min plus Quay 4 and Works 6. Other detours replace time or extend the visit. No compulsory timer, farming wait, combat while steering or developer-room shortcut.

| Minutes | Experience and player decision | Evidence still needed |
|---|---|---|
| 0-11 | Repair and pilot SLV-01, brake to inspect a debris field, read the salvage beacon, secure half A and choose the city dock over home. | Seat and roof fit, low-motion recovery, beacon visible through canopy, reload with A, missing-A return. |
| 11-24 | See stranded ferries. Follow RILL into Dispatch. Choose rooftops and zipline or the covered bridge. Disable five drones. | Child finds cover, weapon, reload and exit without a spoken instruction. Confirm credited disables independently of evasion. |
| 24-33 | Optional skiff patrol; return to the bridge. Refit the cell at relay and restart traffic. | Quay arch clearance; check ship, skiff and player control ownership. World should visibly react. |
| 33-43 | Flats expedition: choose crawler or trail, follow smoke through breach. Read the log or take the direct route. | See wreck plan below; cannot require optional log or ammo to recover B. |
| 43-50 | Report, join the halves by hand, seat the key, punch through. | Distinguish job completion, A, B, joined and seated. Repeat after quit at every boundary. |
| 50-67 | Descend to gallery. Clear three drones in the current job. Read glowing seams and visit camp, grove and ruin in any order for three samples. | Confirm early pickup bank. Swarm is a design target, not counted as drones. |
| 67-82 | Follow pipes to works. Optional factory lesson. Pull panel, fit valve and restore flow. | Missing valve recovery, jam, partial batches, water and sound change. |
| 82-89 | Read the basin glyph echoing the relay, get paid, ride home. | Return to W000_DriftIn, retain inventory and first-clear receipt on restart. |

## Build order and boundaries

**1. W001 orbital salvage and the wreck.** ScenePatcherSpaceLane authors the dock and artifact_half_a. Verify generated local scene after patch; it is not tracked here. First teach braking with loose cargo and an optional ring shortcut. Frame a torn cargo bay against a planet limb, introduce a two-note homing sound, then use the same interval at the wreck. Check for an alternate path if flight is interrupted. Never duplicate SpaceSalvageItemRuntime ownership.

FlatsSiteAuthor already supplies breach, ramp, scatter, smoke and wreck 175 m from center. Story contract survey_flats is arrival, not possession. The revised guide points to B during report_berth when available; the pickup sits beside the tilted cage at nominal 1.05 m. Next: make the wreck its own little map. Park in the lee of the stack, choose to climb the broken spine and zip back or trace torn cables along the ground. A scanner sweep lights a damaged winch. Pull the loose fuse, align a replacement with the glowing notch, then lift a cage rib. Let a tool bypass or low ground lever perform the same release. Reveal the log and the signal in the silence. Before gating the existing collectible, verify a fallback release for old profiles, dropped tools, dismounted players and early pickup. Recheck ground, arm reach and clearance after any wreck art change. No second half, flag or quest.

**2. W002 should feel like a different game space.** Current generated pack owns pump, extractor, six plots, one socket and belt floor. WorldJobLibrary and WorldStubGenerator own generation. A zipline, pump-house shell, kiosk, director and travel station exist in scene data. The current second job step is three drones, not swarm. Both worlds currently reference DefaultCityAudioProfile. First replace the shared bed with a dedicated cistern loop and add pressure-dependent pipe rhythm, directional water drops and a low-flow to running-water transition. Keep glow marks readable when power drops. Give the eye one vertical landmark: distant daylight reflected in a dry gauge. At restart animate a rising waterline behind glass, re-light a service shortcut and make the glyph legible. Keep collision static until safe fallback is proven. Let the player return freely. Save-state restoration must set final visuals without replaying rewards.

**3. Make growth feed a useful machine.** Existing ship BloomWorks delivers a pod for one spore through BloomDelivery/FieldRewards. W002 gardens list dew_bulb, rust_fern and glass_reed, not proof of spore payout. Establish a renewable spore source or explain the return route before requiring this activity. Samples for the mission are not spendable mineral. The cistern_extractor feeds belt_pad_cistern_extractor; confirm mineral payout reaches profile. Show a see-through receiver, directional rollers and one deliberately reversible fault. Use physical tool sockets and ghost alignment, not text configuration.

Workbench design: two plant icons + two mineral icons -> one stun_charge_cell. The current RecipeDefinition is BioRefiner, 12 production ticks at 5 seconds, not instant hand crafting. Bench queues a job; use the minute to repair the pump. Inspect missing material with RILL, preview and cancel before payment. Consume through RecipeService and RewardRouter exactly once, persist in-flight progress, resume through ProductionGraph without two tick owners, dispense only on completion. Attach a usable nonlethal weapon sink with explicit empty, loaded and fired feedback before promising a combat benefit. GoldenMetaLoopTests covers simulation; a running bench, live graph tick owner and tool consumer were not verified. No generic item duplication or new currency. Keep first craft optional until clean-save, offline, interrupted spend, full bin, repeated claim and replay tests pass.

**4. Measure the experience.** For each route: new profile, experienced profile, short seated player and tall standing player. Time first self-directed action, each wrong turn, forced intervention, accidental input, voluntary detours and chosen replay. Ask the player to point to the destination, explain the last world change and show how to recover a missing item. If they cannot, fix cues before adding dialogue. Capture motion, hitches, audio clarity, hand occlusion and frame timing under load. Record failures even when static gates pass.

## Pilot 22: inscription and power contracts
docs/production/game_forge/foundry_script.json reserves IDs, not final artwork. Read rows left to right. Keep stable indices and use named phrases rather than random runes. Water_off = dormant pump / blocked water. Water_on = restored pump / active flow. Relay_signature appears unchanged on W001 relay and W002 pump; pair with three notes and sequential highlights. Use original shell icons for travel, job and vendor. Never require translation or color discrimination. First review 32 root silhouettes against the actual concept crops; derive state modifiers only after that. 16x16 atlas, F000 top left, 224 assigned cells, bottom two rows reserved, inset UVs with mip padding. Carve, light or weather the same mask. No random generator, mirroring, or gameplay glyphs as filler.
Current Runner and Jet Kit use FieldLoan. Add powers through AugmentAuthor, ItemFactory and an explicit tested consumer. Never grant by random item name. Preserve bypasses and avoid PvP until authority exists.
Run python tools/game_forge_report.py C:/Ziptide-pr124/docs/project_art_plan/forge_level_evidence.json. The producer hash covers the exporter, gate, worldspec contract, baseline, glyph registry and area library (compact sorted JSON of path to SHA256, library basename only). Scene and route bytes hashed separately. Only writes static bindings.json; incomplete metrics are deliberate, never use as device evidence. Run before playtests: newer incomplete reports may supersede older measurements.

## Wearable contract (Pilot 23)
Reuse SuitAvatar.BackMount for back accessories. One shared prefab, pivot at mount, +Y up and +Z forward, 1 unit per metre, no physics. If a new body does not fit, adjust the socket in its rig rather than duplicating every accessory. Test the extremes of reach, crouch, ceiling contact, seat and hand clearances. First person: hide the physical back item along with torso, show equipment in Cargo and use the ability meter. Full preview: show the actual pack, remove on expiry. Network observers need authoritative replicated equipment before enablement.
Pick a resource policy per effect: AugmentClock for timed grants; WeaponCharge for finite uses and recharge; JetBurn for feathered heat. AbilityMeter projects remaining reserve, warning and lock without writing health or armor. A charge adapter exists but player firearms do not consume that pool. Every new effect needs an input owner, early release, low warning, depletion, cooldown, scene reset, no-power route and an explicit network rule.

## Attempt loop: story bible to a playable build

Owner: whoever ships the change. The machine-readable lesson index is docs/production/game_forge/lessons.json. The handoff owns current status, not this index.

1. Read the approved bible and registry. Extract one promise to a player, canonical IDs, forbidden changes and the before/after state. Distinguish proposed lore. Example: a relay sound recurs at the pump without spelling out why.
2. Run python tools/project_context.py <topic> for each major noun. Inspect up to five matching lessons, actual producer, runtime owner, saved state, scene and current worktrees. Name one risk to test before starting. If missing a local-only asset, report that rather than inventing a replacement.
3. Build one low-cost playable slice. State route, sensory cue, bypass, failure/rejoin and reward. Use existing world cards, generators and hero intake. Assign separate owners for art, integration and independent verification. Never auto-promote an art candidate from a screenshot.
4. Test against the named revision and inputs. Distinguish static, simulation, imported asset, rendered, in-scene and headset evidence. A failed loop goes back to the smallest responsible stage; two identical failures trigger a design review before another expensive generation. Log wall time/cost if measured, not estimated usage. Keep originals for comparison.
5. Return one to five lessons per attempt, including failures. Reuse an existing ID or propose {id,tags,status,question,lesson,evidence}. Use verified for reproduced observations, reported for a handoff, hypothesis for an experiment, retired for obsolete advice. Include conditions that make the advice inapplicable. Never turn a taste call into an invariant. The integration owner merges duplicates, adds a test for reproducible defects, and adds recurring design questions to baseline and cards. Name applied IDs in HANDOFF or RESULT.
6. Review feel with humans: could a newcomer recover without reading? Which moment did they retell? Which cue should be quieter? Compare changes with the previous build. Only ship after the appropriate device and human checks. This is a production recipe, not an autonomous build service.


## Pilot 25 | expedition candidate
L002 / L004: distinguish cable, hand, feet and clearance. Bake -> verify actual import -> probe generated scene -> PlayMode -> Quest. Include a grounded alternate route. Every restoration needs an audible and visible world response, with silent checkpoint reconstruction. Each agent returns 1-5 concrete lessons with test/artifact, confidence and next check. Reuse prior IDs rather than duplicating.

## Pilot 25 lesson review
Use python tools/project_context.py --category wearables or a category from baseline.json checks. Run python tools/forge_lessons_gate.py check. Keep original search fields plus structured reviewStatus, references, attemptId, recordedAt, confidence, applicability, exceptions and defectSignature. Legacy import IDs and dates identify reconciliation only. Text references remain unmeasured and proposed until independently rechecked. A dirty stamp records provenance only. See lesson_contract.json. Duet proposals stay in lessons_inbox pending review.

## Scale and usable space | mandatory before art acceptance

Use the scale prompt on every world card. One Unity unit represents one metre. Record the art reference, intended function and human reference before modelling. A fixed number from a concept sheet needs confirmation against the player and the job. Keep the XR rig at its calibrated scale.

1. Lay out work zones at full size first. Mark boarding, standing, turning with gear, seated reach, cargo handling and exit. Record the intended dimensions in metres, the imported bounds after parent transforms, collider dimensions and the remaining clear width, height and depth after dressing. Attach a side view with a suited person, a deck plan and eye-level views from both directions.
2. Compare the docked, grounded and flying versions. Align visual decks, stairs, cutouts, doorways, sockets and collision. A ramp must connect two walkable surfaces. Test walking up, stopping, turning and coming back down. Reject any blocked view, false passage, disappearing persistent control or overlapping station.
3. Test short and tall players, seated and standing, both suits and attached gear. Keep hand controls at human reach when growing a hull. Sweep head, hands, body and gear through the complete moving route including bridges, turns, climb releases and landings. Test pause, dismount and recovery. Check the final populated scene after generation.
4. Record revision, APK hash, scene, state, measurements and headset verdict. Design coverage only verifies an answer exists. A player who cannot use the space reopens approval even if the mesh, sockets and automated checks pass.

### Pilot 25 | Terry's Quest 3S review, 17 December 2026

Build 20261217-191134-930-75fe88, SHA256 8d4518a45824d2ac9e6717ba7d09a2af5aee16d1c040563a5405dfa9e09584a1. Reopen scale, interaction and travel presentation. W002 remains unplayed. Review observations below are user reports unless a source is named.

- **Stranded rider, first priority.** Toxic City boat launched to map height and left the player unable to act. Reproduce at mount, stationary, under overhead geometry, against banks and during dismount. Trace hull, seat, rig, sampled collider, water and Y each frame. VehicleRuntime.TryGroundYAt casts from 4 m above the proposed position and can select an overhead surface. This is a hypothesis. Prove vertical stability and a usable way back to a safe dock even when no nearby ground is available.
- **Traversal.** City ziplines cross buildings. Check every cable against the final city including infill and the full rider envelope. Prior wreck and cistern centreline samples cannot clear city lines. The climb crest drops players too easily. Provide stable top-out, room to turn and a safe retry after releasing either hand.
- **Ship.** Grounded upper deck is cramped. Interior stations overlap and a cockpit ramp appears to enter the floor. Flight controls disappear after touch. Exercise each twice and after changing modes. ScrapperPrefabBuilder floor boxes are 4.50 x 7.20 m main and 3.05 x 2.40 m cockpit before furnishings. Compare concepts/ship_scavenger_mk1/ship_scavenger_hero_v1.png, ship_scavenger_ortho_sheet_v1.png and ship_S4_cockpit_v1.png. Preserve elevated bridge, lower working hull, engine and crane clearance. A pilot must be able to walk around the helm.
- **Skiff.** The concept in concepts/skiff_tide_mk1/skiff_ortho_sheet_v1.png shows a cargo workboat with a crane. The v01 art handoff reports about 3.13 x 1.44 m of visible hull. VehicleRuntime uses a 2.35 x 1.25 m hull box. Replan deck, cargo, rider, backrest, crane sweep and boarding first. Recheck canal width and turns. These figures describe the current design only.
- **Combat.** Sword grip orientation regressed. Compare both hands on draw, regrab, holster and travel. SpikeStalker fires without perceptible consequence. Trace bolt contact, player recognition, stun receiver and recovery. Verify an unmistakable visual, sound and haptic response on hit, distinguish misses and show whether training is harmless.
- **Interface.** Redesign typography, buttons, facing and hierarchy as a family. Test from the approach angle and at interaction distance in both eyes. Make wrist HUD easy to reveal and hold through natural forearm rotation without flicker. Confirm deliberate dismissal.
- **Travel and discovery.** Terry preferred the earlier Ziptide crossing and saw two different animations. Capture both triggers and compare side by side with the previous pilot. Identify intentional differences and prevent competing effects before selecting one preferred sequence. Explain the flight salvage half, wreck half, contract report, hand join, key socket and destination through visible next actions. Verify a first-time player can reach Dry Cistern unaided. Keep its gameplay verdict open.

The retained tail in C:/ZiptideAI/FamilyQA/pilot25after.log covers 19:51:03 to 19:52:53. It includes slow-frame warnings and no boat incident trace. Capture a continuous session next time.

## Pilot 26 | dimensions, city and interaction review

A scale review starts at the eyes and hands. Record metres, axes, ground, deck heights, usable clearance after furnishings, swept door and ramp space, reach by pose, air above the helmet and turning room in both suits. Check a child, a seated adult and a tall standing adult. Frame a player beside each concept comparison. Keep separate results for source, import, final physics and device. A clear source mesh can fail once the dock, back tanks and hand colliders are present.

### Toxic City district sequence

Use K1 aerial for silhouette, K3 at walking height and K6 for the dock approach. Keep the stranded ferries as the reason to restore the relay. From Plaza, read the gold Dispatch arch against cold haze. Let a warmer market edge and repeated lit windows lead toward Canal Row. Leave street sightlines open under the cable. Offer the bridge for deliberate travel and the elevated link for speed. Use the working quay's tall vents and narrow ports to signal the change from housing to machinery. Frame the relay against the skyline. At the edge, reduce density so smoke and the broken hull pull the eye across the flats. Return via the berth to see the consequence of restored traffic.

This pass adjusts frontage orientation, awnings, district light and industrial roof forms in the author, plus the crossing corridor. Recheck landmark visibility and contrast in headset. Additional rooftop loops, moving traffic response, fog tuning and a furnished art pass remain design work. Preserve five drone credits, relay, optional log, half B, report and the return path. A mission route must have an identifiable destination from each handoff even when a prop is collected early.

### Controls and cues

Use dark metal behind short bright type. Use cyan edges for interaction, gold for navigation and mint fill for progress. Keep symbol, text and movement cues redundant. Face the viewer and test at actual reach from each seat. Check idle, hover, press, held, disabled and restored feedback. A lever stays parented during both selection and release. A wrist turn should be forgiving on entry, stable while held and easy to dismiss. The wrist, field pages and flight panel are the first pass. Check other surfaces for matching type size and physical orientation before signing off.

### Crossing and evidence

Compare wake anticipation, pull, transit and emergence against the older synthesis and flash versions. Keep the non-keyed descent distinct from the keyed Undertow. One transition owns the full-screen effect at a time. Verify sound, haptics, loading blackout, low-motion options and horizon in the headset. Compare frame timing at berth, sky, crossing and arrival on the same APK. A Unity frame-time sample cannot establish compositor drops or player comfort.
### Geometry findings from the Pilot 26 candidate

The center sweep cleared the foreground wall by approximately 0.406 m. A 0.40 m gear radius plus a 0.20 m tracking offset intersected it. Include the off-center player, the actual handle and a walkable launch apron in cable checks. Keep the launch floor beneath both hands and the exit clear ahead. Retain the failed route as a counterexample.

The first ring sweep found four causeways and the approach street at water level. A centerline test must be supplemented by hull width, length, height, rotations and active equipment. The revised 8.50 x 3.24 m boat has a bounding-box diagonal of 9.10 m. A 9 m square basin needs a measured turn path or additional clearance. Prefer the measured waterline and deck height in the scene to values inferred from a drawing.

Choose a reference axis for the hinge in the asset contract. Record two absolute local rotations and compare the resulting tip or toe positions. Measure colliders per part and preserve repeated labels by index. Publish a measured seated envelope for each suit and back item.

The 20 degree sword target is for the neutral grip. Look left on one grab and right on the next. The direction of the head should never select the weapon's angle.

### Pilot 26 lesson review

The Pilot 26 inbox preview validated five proposed records and one attempt against the ten local records. These are applications and extensions. Keep the proposed evidence separate from measured outcomes.

| Proposal | Existing coverage | Decision |
|---|---|---|
| P26-01 source-text assertions | L005 covers build identity | Add the evidence-tier check. A text assertion cannot establish gameplay. |
| P26-02 one writer | L009 and L010 cover surface and grip conflicts | Check handoff order in the pose chain and final authority during selection. Keep the reports linked to their distinct defects. |
| P26-03 tracked eye versus origin | L006 and L008 | Extend the room-scale offset test to both seat and exit. Retain existing lessons. |
| P26-04 sweep real geometry | L004 and L008 | Keep the new exporter and wider swept paths as tests for these lessons. |
| P26-05 local input fingerprint | L005 | Supplement the old commit stamp with the packaged content hash and a separate signed APK digest. |

The art reports supply five additional techniques. Keep a single layout driving plans and collision. Restrict import helpers to the objects they create. Use a shell for hollow hulls so openings stay open. Fit the largest worn equipment against the backrest. Sample gear behind the player rather than inflating the whole torso. The first two protect the pipeline, the third extends L004, and the last two extend L008. None of these changes promotes an inbox proposal to a player-verified result.

## Pilot 27 | Interior and vehicle production

Start from the layout and purpose graph. Generate geometry, collision, route plans, sockets and verification from the same data. Check actual exported meshes and Unity colliders with a child, tall adult and equipped adult. Measure openings at 0.3, 1 and 1.8 m above the floor. Walkable interiors require 1.2 by 2.2 m clear doors, 2.5 m corridors, 1 m stair width at hand height and 2.1 m route headroom. Primary pedestrian routes preserve at least the corridor width. Review smaller service paths separately. Record named Terry-approved exceptions. Test turning, loaded reach, moving envelopes and egress. Small craft target 1.2 m gates. The proposed 1 m lower limit needs physical review. The 0.9 m skiff remains under review.

Every room needs an entry path and a reason to visit. Check each dead end for a working payoff such as a station, view or reward. Match the gameplay owner to the socket. Test the same model at rest and underway. Version and hash each export, retain editable vector and procedural sources and log CC0 provenance. Review renders, atlas costs and pivot round trips before promotion. Keep visual approval and device results separate.

### Outdoor layout targets for new districts

Use 6 m clear streets with 4.5 m headroom, 3 m pedestrian routes with 2.6 m headroom, and 1.5 m service paths with 2.2 m headroom. Keep 3 m behind the 0.8 m quay edge band, 2 m square ladder landings and 1.1 m guards at exposed drops. Reserve 1.2 m boarding openings for crate routes. Keep crane sweeps outside occupied berths with an interlock and 0.5 m margin. These are design targets pending in-headset evaluation. See C:/ZiptideAI/FamilyQA/Pilot27_Claude_handoff.md for the full table.

## Pilot 28 | Quest playability and physical coherence

Use [Terry's headset register](../pilot28/QUEST_28B.md) for applicable design, interaction and regression checks on every world. Use [flight and HUD trials](../pilot28/FLIGHT_AND_HUD.md) for controllers, collisions, ship styles and feedback. Record the applicable IDs in each build handoff and carry open failures forward. Test geometry in motion, both controller hands, re-entry and headset legibility. A passing static walk does not accept the art or the gameplay.

- Prove physical support for both zip ends, climb holds, walls, articulated tools and landing pads. Test empty-space rejection, crest recovery and moving pivots.
- Use one height authority per vehicle mode and one owner per interaction. Check underpasses, voids, mounted hazards, exit and independent aiming.
- Gate crossing presentation separately from scene loading. Zones keep hands, worlds keep belts. No automatic change to campaign start.
- Require distinct arena goals, real per-weapon damage, species-specific decisions and recovery from obstruction. Check all returning-scene interactions and audio.
