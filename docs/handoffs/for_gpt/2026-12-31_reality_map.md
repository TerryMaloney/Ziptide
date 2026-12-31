# For GPT: reality map fixes

Evidence: `docs/research/reality_map/README.md`. Nothing here has been changed or run in Unity. **Terry approved row 1 on
2026-12-31.** Rows 2 and 5 also change scene travel and still need Terry's go-ahead.

1. **Helm (do first, approved).** Patch ready: `patches/helm_story_rows.patch`, with notes in `patches/README.md`. `CityBuilder.CollectDestinationPacks` sorts every pack by `packId`; `ShipBoardingStation.RebuildHelmRows` stops at
   12. Leave out the test and side scenes: `D0_City`, `SandboxTestLab`, `StarterWorld`, `PvP_Arena01`, the `_Boot` pack,
   `SpaceLane_Trial`, `W011_Undercroft`. The story worlds then fit exactly: 13 worlds minus the one you're parked in. The warp board
   still reaches the rest. This also hides the Sandbox and PvP rows players see today.
   Add an audit that fails when a pack with `flagsRequired` gets no row on any ship. Logging the dropped rows would have caught this.
2. **Leave doors.** `WorldStubGenerator.FirstOtherBuildSceneName` returns `MilestoneA_GrabCube`. Use the rule already in
   `ScenePatcherToxicCity.FirstOtherBuildSceneName`. `ScenePatcherArena` and `ScenePatcherPvP` have the same helper.
3. **Walk-only steps.** The 15 are under `content/jobs` with `walkOnly: true` in the results file. `RepairMachineCount` already works in
   W000, Toxic City and W002. Convert one world first (W007's fuel rig is one step), test it on the headset, then the rest.
   `WorldJobLibrary` writes these with `.GoPoi(...)`.
4. **Armoury.** `WeaponOwnership.Grant` is called only for the starter pair in `ShipBoardingStation`. Decide when a found weapon becomes
   owned, then call it there. It writes to the player's save, so it belongs with the family-save work in #141.
5. **Arena door.** One door to `Arena_Cistern` opens all five, because each arena has a door to the others. Where it goes is Terry's call.
6. **Volume.** `AudioMixSettings.Set` has no caller. The comfort console is the obvious place for a control.

Check on the headset: finish W009, board the ship at W000, and look for Tidal Array on the helm. On today's build it should be missing.
`ZIPTIDE: TRAVEL_LOCKED` only logs when a locked row is pressed, so a missing row leaves nothing in the log.
