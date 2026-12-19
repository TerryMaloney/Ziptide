# Pilot 26 local integration

## Scope of evidence

Terry's Pilot 25 report stays open in acceptance_matrix.json. Duet draft 128 at f0f6acc9 was reviewed separately, then copied as 29 additive files. The original analysis describes its own source. The QA checkout has additional assets, runtime classes and generated scenes. Verify both ends of each connection here. Never promote a fixture to scene evidence. Local changes reject textual booleans, require a target for a verdict and distinguish the staged version from the file Unity actually reads.

The pre-edit snapshot is D:/ZiptideAI/Pilot25-before26. The original local branch and index are retained. Use verified.json, status, the index and the tree together. The package hash in the Pilot 25 matrix identifies the prior playtest. No project-wide reset is part of this procedure.

## Player route and recovery

- Home and orbital salvage. Repair the ship, acquire half A from debris and choose the Toxic City dock. Test release and regrab of the yoke, throttle, swing and extension while flying. Use the same vessel at rest and underway.
- Toxic City. Find Dispatch, disable the five drones for credit, restore the relay and take the flats route to the wreck. Half B is separate from the optional log. Report at berth. Bring one half in each hand together, seat the joined key beside PUNCH IT and check the destination before launch. Test ordinary reloads at each milestone. No campaign flags are granted by the practice shortcut.
- W002 Cinder, Dry Cistern. Follow the gallery, restore the pump and read the basin. Check that the reward persists on return. Sandbox practice tests the location independently of campaign unlocks.
- To enter practice from Sandbox, stop any RILL lesson. Press Y, choose RILL, then Cinder QA twice within five seconds. From outside the lab an eligible RILL lesson can offer a confirmed trip to Sandbox. Check TEST SAVE after arrival. Exit the app completely and relaunch. Compare campaign flags and inventory. This is still a device test.

## Pilot 25 issues and local countermeasures

| Report | Local change or finding | Remaining check |
|---|---|---|
| 01 skiff | A downward ray could take an overhead surface. Canal steps now take the dock datum and constrain horizontal motion. Rejected exits can recall the dock. | Steer under crossings, push onto shore, press X in open water, walk and remount. |
| 02 cables | Inspect the saved city plus the runtime wreck. The Plaza ride has a hanging handle and a separate flat rider path. | Test both rides with a physical lean. The generic hanging-rider fixture is a different geometry model. |
| 03 climbing | Expanded the slab and added an assisted final release near the top with a clearance check. | Release from either hand. Check for motion discomfort. |
| 04 SpikeStalker | Traced local shot handling to PlayerStunReceiver.ApplyHit with armour, slow and feedback. | Let one bolt land, then dodge. Verify one consequence on impact and none on the miss. |
| 05 blade | MeleeGripCore supplies the same axis and roll for equip and reselection. Neutral hand target is 20 degrees above horizontal, tip forward. | Compare both hands, gaze changes and holster cycles. |
| 06 levers | Grab logic detached mounted parts. The prefab now uses XRSimpleInteractable and relative hand motion. | Regrab every lever while moving. |
| 07-10 vessel | New art stays under review. The bigger ship needs a different forward basis, deck anchors, collision, stair and toe motion, crane reach and landing envelope. | Verify every docking site and both suits before promotion. |
| 11-12 UI | First pass on field pages, hold tile, direct selection and flight presentation. Wrist entry and exit differ, with 180 ms grace. | Read at arm length, turn away, repeat. Check other panels and gesture calibration. |
| 13 travel | Routed the lane descent through its arrival presentation. Kept keyed Undertow and its beat cues. | Count visible transitions. Compare old and new feel, sound, haptics, load and comfort. |
| 14 guidance | RILL uses scene and inventory flags for a next action. A separate practice save is gated to the development app and Sandbox. | Check missing halves, out-of-order steps, restart and the normal route. |
| 15 performance | Local app trace and connected logcat are separate from compositor and human evidence. | Measure at dock, bridges, flight and crossing. Record absent metrics as unknown. |

## Test bench

C:/ZiptideAI/FamilyQA holds build scripts, gameplay reports, importer checks and headset tools. Each final candidate requires an APK hash, matching QA package and signer, level markers, both zipline sweeps, bridge and pier checks. Install26.ps1 is a separate operation for the known Quest and profile only. It preserves the package data, checks the running app and starts the logger. Capture26.ps1 accepts an explicit session folder, checks the installed APK hash and tracks one player PID. Reconnect starts a new log. A missing interval is not a pass.

RuntimeHealthMonitor samples Unity frame deltas in the development QA app. frames-*.csv contains one-second aggregates by scene, a build GUID and pause markers. Read after the run from the app files directory. Exclude pause/resume intervals when estimating performance. The CSV has no controller or head poses. Confirm whether VrApi metrics are available on the actual headset before making compositor claims.

## Local verification sequence

1. Preserve the Pilot 25 backup before changing the working tree. Duet's isolated local worktree is C:/ZiptideAI/duet26-f0f6acc9. Keep other work untouched.
2. Run the two Unity suites and tools/tests with test_*_gate.py. Capture the local fingerprint including ignored Assets and the generated build session. A source hash can change during a scene bake. Keep pre-build, post-build and APK hashes separate.
3. The intermediate city at z=-19 cleared centered tests. The offset sweep in Shuttle26.json showed a 0.195 m equipment penetration. At z=-17.5, with an added 4.8 x 3 m apron, Shuttle26d.json checks 506 samples, four heights (1.20 to 1.95 m), three offsets and two radii. Run the Unity probe separately for the runtime wreck route, inclined shapes, dock return, 321 bridge samples and 1,440 tangent positions on the full ring. Its rectangular vessel envelope uses the earlier 9.05 m length as a margin. Turning, dynamic props and personal comfort need separate checks.
4. Inspect built assets and signer, run the probe again and keep the SHA-256 alongside the results. Earlier Pilot 26 packages are held for the wrong sword angle or the offset hit. The final package must include PlazaShuttleApron and its updated route.
5. The strict preflight previously failed A1 and D2 for SpaceLane_Trial and W011_Undercroft, plus D3 for W011. See preflight25mk.log and preflight26.log. The cave builder writes under Assets/Scenes outside the validator's Assets/Ziptide/Scenes root. Do not add fictional jobs, progression flags or intentional silence to clear a warning.

## Final fit yard and travel follow-up

The physical preview models are in Sandbox beyond the west edge. Their contract boxes and separate walkable ramp are present. The source project measured all 12 centerlines, including both stairs, on serialized colliders. No claim about player width, head tracking or movement follows from this test. Review in headset before changing the campaign. Door leaves, animation and finished materials are outstanding.

The runtime correction on the older Sandbox cable already raised 5.6 to 6.6. A separate guided tower path now starts with a hand-height grip and keeps the player above the top until clear. A rear rail gives a grip and a barrier. The wreck grip was moved 0.55 m inboard, 0.035 m upward and 0.08 m forward after a wider sweep found contact with the davit. Test a sideways lean and early release. Travel and artifact checks must run on the ordinary profile independently of practice.

The 4 m legacy probe still finds the four raised decks. The current canal movement only uses terrain following if there is no active canal channel. Inspect the channel and mount before assuming the controller will behave as intended. Override a previous conclusion if the actual log contradicts it.

### Sandbox inspection route

From the Sandbox spawn, look for the large ship and two gold strips at the west side. The Scrapper opens onto the strip at (-19.27, 0, -2). Walk the ramp into the hold, on to the salvage bay, up the starboard stair, then the port bridge stair. Check the view past the yoke. The skiff is parked on the same apron at (-21, 0, 7). Its underside is below the apron so evaluate deck scale, bench and overhead space here. Try steering only in Toxic City. The entire yard is stationary. Leave by the same ramp.
