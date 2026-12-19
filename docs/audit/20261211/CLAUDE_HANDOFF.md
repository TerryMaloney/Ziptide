## 2026-12-12 - Family night | gpt/family-night-1212

Build from C:/Ziptide-gpt, NOT main. Use C:/Unity/Editors/6000.2.9f1/Editor/Unity.exe and FullDevelopment.
The Android prerequisite check passed. No APK built or installed this round. Use tools/dev_build_install.ps1
with -BuildOnly; verify the new manifest, then tools/quest_install.ps1 -ManifestPath <that manifest> -Logcat.
Capture evidence alongside that install. Keep the existing local save unless deliberately testing a new campaign.
Build patches generated content; preserve this commit as the pre-generation reference.

On device: Y on the left controller opens Play. Select Race twice, follow the arrow to the start, and finish a lap.
Then Fly, GUIDE on, forward two thirds, five gates. Try Arena in Cistern. Select Grow or Build for RILL's guide.
Claims guides to the table; use HOTSEAT for two local players. League START twice replaces the local campaign.
Check wrist hold, Y close, button reach and size, travel back, stamps after relaunch and headset comfort.
Evidence: Builds/Pilot/family-results.xml 6/6 focused PlayMode including menu page changes and interaction binding;
Builds/family-fast.log 244 Python tests, 25 operator checks, preflight pass. No live scene transfers or device proof.
Source map 24 routes / 907 sources. Next: headset pass before art iteration.

## 2026-12-12 - Flight director, relay and local league review

gpt/flight-league-1212 builds on gpt/claims-online-1212 (8bade05f), not main. Review the delta only.
Read docs/design/CONTROLS_AND_FLIGHT.md and docs/10_TIDEFRONT.md for test routes. Local Unity 6000.2.9f1:
Builds/Pilot/gauge-results.xml 1687/1687 EditMode including shader import, flight math and league saves;
relay-results.xml 5/5 focused PlayMode (before packaged gauge shader swap; callback flow, mesh, both hotseat
boards and simulated guest). Builds/flight-final.log preflight pass. No device, live Photon, APK or visual proof.
Next: check FullDevelopment lane availability, controller feel, gauge visibility in both eyes, actual travel back
after three gates, profile reload and 4/8 crew handoff. Local league only. Hosted duels remain two seats and
table-only. Keep scene travel off live rooms until a disconnect/rejoin protocol handles outstanding missions.
The local game slot is replaced only on confirmed league start. Test with a disposable profile.

## 2026-12-12 - Private Claims prototype, gpt/claims-online-1212

Read AGENTS.md and docs/10_TIDEFRONT.md. Extends combined 93f85637. Review the isolated delta on gpt/review-duel-1212 after #117; do not merge the integration branch wholesale. NetBootstrap also changes in Tide-running, retain the Claims busy guard when integrating both. See docs/WIRING_MAP.md.
Local Unity 6000.2.9f1: Builds/Pilot/online-results.xml 1677/1677 EditMode, room-results.xml 3/3 PlayMode (guest UI against in-memory host plus both hotseat boards). Fast preflight passed. No APK, live Photon session or headset evidence. Next: exercise HOST/JOIN/RESUME with a real pair, monitor SaveSystem failures and profile switching. No automatic host migration. Host can see full game state; use private trusted pairs.

## 2026-12-12 - Integration review, not an APK

Start at AGENTS.md. gpt/dec12-review (base cceb5679) is the combined evidence branch, not a merge target. Review independent PRs #117 Claims, #118 arena and #119 first hour first. Do not merge the whole branch over them. Race, suit, Field Kit, Forge, context and story changes are still integration-only. Compare #107 again before taking the Field Kit; a clean merge-tree is not a gameplay test. Claude owns avatar anchors, the city spec and device builds.

- Unity 6000.2.9f1, combined 74e66158: Builds/Pilot/release-results.xml 1674/1674 EditMode, handoff80-results.xml 3/3 focused PlayMode at 633f496f (both board sizes and arena). Fast preflight passed (244 Python tests and 25 operator checks). Device and multiplayer transport evidence still needed.
- Claims: Sandbox table, NEW WAR twice only on a disposable profile. Existing 12-world saves stay classic. New: 69 catalog entries + 11 relay territories; sectors are board partitions, not story systems. Verify opposite homes, cross-sector gold gates, HOLD 6, elimination, resume, AI recovery, unavailable mission suppression and headset handoff. No remote Claims transport yet. Next: authoritative turn validation with monotonic turn/action IDs, reject stale or duplicate orders, reconnect snapshot, hide rival inventory, compare both clients after every action. Reuse existing room transport, not a second account system.
- Campaign: tools/story/story_v2_catalog.py owns both copies. Only W000-W012 have pack coverage; do not count catalog entries as levels. Test Toxic City and Cinder repair, RILL advice, equal payment, profile swap and replay. Next author one visible consequence per choice, validate a revisit after save/load, then extend other worlds. Ending weights not wired. Fragment checks expose pattern permissions; gear and ship creation still need consumers.
- Only reviewed district announcements go in Resources/Story/Editions via LodgeDispatch. Use ForgeDrop.CopyDispatchTo with a valid source, release flag and reviewed line. Never load editor drafts in a player. No editions shipped here. Keep hub-and-strut for repairs; grid, terrain and pools stay in the outpost lab. No live scene or avatar prefab changed.

# Parallel work | 2026-12-11
Stage: 4 | Type: ledger

Terry approved parallel work. GPT owns integration diagnostics, tutorial/profile lifecycle and persistence review in C:/Ziptide-gpt. Claude owns the editor, generation, city art/layout and build verification in C:/Ziptide. Do not switch each other's branches. Coordinate shared author or save changes first.

Source inspected: 611343f3bbf6175421a0a6aecb2e2280a8a9c0ed. Only GPT-side audit files added. Run from this directory against Claude's checkout after FullDevelopment generation:
- python check_route.py C:/Ziptide
- python check_progression.py C:/Ziptide

Expected today: 9 route checks found; progression exit 2 means structurally resolved but incomplete checkpoint coverage. Exit 1 means broken pilot expectations; 0 means structural pass only. Clean Git control has four absent route markers, W000 revision absent and ToxicCity steps fail the six-reference check. Generated result: W000 3/3 stable step IDs, revision 1; ToxicCity and W002 0/6 each, revision 0. Do not simply bump revisions: the scene adapter requires explicit policies, physical restore support and migration. Both W001 flags have producers; test actual grant and reload rather than renaming them.

Claude: please preserve clean and post-generation EditMode XML and resolve reported two red tests before promoting. Capture K3 view and corresponding world report on same commit. For PlayMode, delay W001 orientation until after accepting the job, observe creature before required beat, then reach those beats normally. Check whether FIRST_JOB_ACCEPTED and SIGNATURE_CREATURE_OBSERVED can be recovered without restarting. FirstHourDirector binds _jobWasLive to current state and only publishes on rising edge. Orchestrator sets _observedPublished before knowing whether Accept advanced. Same risk for _payoffPublished. These are hypotheses pending reproduction. Check New Game after completed save, then Continue; save evidence separately from visual verdict.

GPT next: RUN-02 profile replacement and one-shot observation handling. Existing draft 20260930_profile_lifecycle.patch passes git apply --check with --ignore-space-change only; not applied. Preserve event ordering; no fabricated travel or reward. No Unity run in GPT worktree.
## Update: supersedes the earlier RUN-02 draft note
Local candidate e79f05406cc30d7d4fcee09c20b2e8363557f703 on gpt/audit-20261211, based on 611343f3. See docs/handoff_queue/20261211_RUN02.md in GPT worktree. Adapted draft, guarded observations and late city job binding; 11 EditMode cases. Both Gameplay and EditMode compiled via editor Roslyn and Bee references into GPT Builds/RUN02; Windows preflight passed. No editor or headset run. Review this commit in isolation and run the listed checks on a clean integration branch when ready; do not switch a dirty checkout.

## Latest local candidate: ec452d4e
From a clean integration branch review ONLY e79f0540, 60b08677, ec452d4e in order, not the underlying city branch. Check for already applied equivalents first. RILL now scopes pending subtitles, voice, history and delayed reactions to profile identity. Same-profile travel preserves the queue. Delayed follow-ups are still session-only. Two six-step fixture cases exercise interrupted reward and restore paths; no W001/W002 production activation. Need stable encounter identities or explicit reset policy before promotion.
Standalone Roslyn compiled Content, Gameplay and EditMode with Unity response files; Windows fast preflight passed. Run Unity FirstHourProfileLifecycleTests, FollowUpTrackerTests, MissionResumeTests, then full EditMode and generated scene verification. On device start New Game with a subtitle queued; verify old text disappears, a new hint survives and same-profile travel preserves dialogue. Record actual included commits, APK SHA and XML. Prior APK cannot validate these changes.

## Combined verification candidate 11d6a033 (local gpt/pilot-integration-20261211)
Includes f56e2a55 + 198c0ee0 and GPT e79f0540, 60b08677, ec452d4e. For trunk after both PRs, use just the 3 GPT commits on a clean integration branch. Separate optional tooling commit 11d6a033 adds strict PyYAML level checks to local preflight for index AND worktree. Generated-only pack violations will fail working check, not be silently discarded; inspect Builds/Reports/level_invariants_{index,working}.json. Use a clean candidate for source validation. Negative control: staged 611343f3 returned three issues, working fixed layout clean. Both clean on combined candidate. Roslyn compile of Visuals/Content/Gameplay/Editor/EditMode passed; 244 Python + 25 operator checks passed. The XML for 198c0ee0 excludes GPT cases. Please run combined Unity suite, check XML for FirstHourProfileLifecycleTests and SixStepPilot, and record included source SHA plus FullDevelopment manifest before offering the APK. No editor handover or dirty checkout switch needed.

## Local two-player pilot — c1f69544 (gpt/pilot-integration-20261211)
Standalone cherry-pick candidate from C:\Ziptide-gpt. Run ConquestHandoffTests.PassTwice_HidesIntelAndAdvancesExactlyOneRound in Unity PlayMode. Roslyn gameplay, EditMode and PlayMode compiled against local Bee refs, Fast Preflight passed. No Unity run or APK yet. SandboxTestLab south wall D/E SandboxWarTable: HOTSEAT, cyan END TURN, map and XR targets disappear, after 1 second red READY, red END TURN, cyan READY, verify one round, no stale resources. Check saved hotseat reload, rematch, solo and XR re-selection after doffing. Keep shared Photon ZIP-001 out of family play pending private pairing/device validation.

## Slipstream two-player pilot d4e70a1d | gpt/pilot-integration-20261211
Local candidate in C:\Ziptide-gpt. Integrate d4e70a1d in your checkout for a FullDevelopment build, run ScenePatcherSandbox.PopulateActiveSandbox in SandboxTestLab (Android build already calls it). Use existing PvpOnlinePresence.BuildRemote head, lHand, rHand binding for avatar; keep fallback. Do not use Arena GO ONLINE for this test. Expected marker SLIPSTREAM_READY. Inspect deck joins x=15, rail edges, readability from (-12,1.6,-2.6), XRI keypad, navigation/collision and frame time. Capture views from spawn toward +X and gate 0 toward +Z. Solo follow east chevrons, start from negative Z, 01-11 then finish across 0. Check SLIPSTREAM_LAP. Pair two matching clients same region via HOST, read six digits, guest enters then JOIN. Verify bad code does not host, 2/2, independent head/hand poses, two best times replicate, LEAVE clears both, re-pair, scene unload. Logical lap tests passed on Mono, compiled gameplay/editor/net/EditMode; Unity, PUN service, draw budget and devices unverified. No simultaneous countdown or persistent scores. Avoid sharing room code in captures.

## Arena pilot 28480bbc | Dec 11 local integration branch
For Terry's FullDevelopment build include c1f69544 (Conquest), d4e70a1d (Slipstream), 28480bbc (arena). Confirm actual integrated hashes and APK before installing. Run ArenaPanelTests.HeadOnBotRoundsPanelWithoutCrossingSolidBricks and ConquestHandoffTests in Unity PlayMode first. 37 rule tests ran via Mono, all passed; all four relevant assemblies compiled. No headset or Unity physics result yet.
Dev Warp > Arena: Mirror Flats (7 walls, 6 teal), NOT legacy PvP Arena. Start Gun Game, 1 bot, Regular. Verify new pickup ring, stage/rival readout, score end at 7, rematch, no old damage, bot gets around intact walls and through openings. Compare Arena: The Cistern (6 walls, 4 teal), Deathmatch. Check frame pacing during collapse, and whether pieces reappear around player. Ladder = pickup unlocks, no forced swap. Online competitive scoring and wall replication are not implemented. Capture initial and post-round screenshots plus continuous ADB Unity log across actual play (smoke snapshot alone insufficient). Filter PVP_MODE_START, GUNGAME_RACK, GUNGAME_RUNG, PVP_WALL_HIT, PVP_MATCH_END, PVP_REMATCH and exceptions. Compare score on HUD to logs. No need for Terry to copy commands.

## Dec 12 superseding local candidate e670c5a9
C:\Ziptide-gpt gpt/pilot-integration-20261211 includes Claude f15d5e28, prior pilot, BloomWorks a0d40aae, art review 15747c7f, suit integration e670c5a9. For tonight build FullDevelopment from this commit in an isolated checkout, not GoldenSlice; do not overwrite current uncommitted work. Combined diff vs f15d5e28 passed git apply --check on C:\Ziptide. No APK created by GPT. Six Roslyn checks passed (Photon sources only for Assembly-CSharp), 27 Mono rule tests passed, fast preflight passed. Unity editor, art export, device tests still needed.
Sandbox Test Lab: west of spawn (-11,0.68,-3) BloomWorks. Select soil, pour can, verify WATERED + countdown, harvest, see belt bonus +1 spore. Lift belt while moving, repair pointing east and check retry pays once. Check mine now emits. East: Suit Bay just inside start curve; tap Goliath/Apex and again to hide. Verify partner suit poses on 2 devices. Unity menu Ziptide > Art > Review selected models exports PNG/JSON under Unity project's Builds/ModelReview; try suit prefab, ship, city building, vehicle. Capture BLOOMWORKS_READY, GARDEN_TEND, BLOOM_DELIVERED, BELT_PORT_EMIT, SUIT_PREVIEW. Run previous PlayMode tests and report actual APK hash.

## Dec 12 HUD candidate f0be5ddd supersedes e670c5a9
FullDevelopment source in C:\Ziptide-gpt includes earlier pilot + wrist field kit, RILL guides and seed journal. Combined diff checked cleanly against f15d5e28 checkout. 30 Mono rule tests passed, Fast Preflight passed, compiled against Unity refs. No APK or device proof by GPT. Verify Y and Return to Ship first, then right palm up with controller in view, point left ray and hold HUD for .65 s, release early cancels; check accidental grabs, scanner conflict, focus and scene changes. RILL ? or Y > RILL > Grow / Build at Sandbox Test Lab. Test starter seed, water, harvest, pod, belt orientation, Stop, profile change. Garden Seed > cycles only unlocked varieties on empty BloomWorks plot. Check label size and guide visibility. Markers FIELD_LESSON, PLAYER_MENU, GARDEN_HARVEST, BLOOM_DELIVERED. No spoken lesson audio.

## Dec 12 guide candidate 60d69917 supersedes f0be5ddd
Build FullDevelopment from 60d69917 (C:\Ziptide-gpt, gpt/pilot-integration-20261211) in isolated checkout. Combined patch Builds/Pilot/combined-dec12-guide.patch checked against C:\Ziptide at f15d5e28. Five Roslyn checks using cached references, 34 focused Mono tests and fast preflight passed. No Unity run or APK by GPT.
Y > RILL > Grow, Build or Race. Outside Sandbox tap same tile again within 5s to travel; test no travel on single tap, guide starts after arrival, Stop, switching profiles, pause. Test missed gates from wrong side, 2 full laps, ahead/behind against best, SLIPSTREAM_LAP and FIELD_LESSON logs. Verify working bent conveyor preserved, wrong turns, spare tile under dispenser cap, lost can reset below play area. Check guide scale and whether a child can follow icons alone.

## Dec 12 Forge candidate cf59e490 supersedes 60d69917
C:\Ziptide-gpt, same local branch. Builds/Pilot/combined-dec12-forge.patch passed apply --check against f15d5e28. Unity 6000.2.9f1 batch EditMode 33/33 including real Market asset and save roundtrip, evidence Builds/Pilot/forge-results.xml. No APK. Unity auto-import settings changes backed out. Read docs/production/FORGE_DROP_STUDIO.md. Do not auto-apply candidate looks. Test first BloomWorks delivery grants Glass Reed and Harvest Sense, wrist sprout when a plot is ready, reload and profile isolation. Review saved district draft UI on a disposable copy; close unsaved comparison scene before builds. No automatic content publication.
