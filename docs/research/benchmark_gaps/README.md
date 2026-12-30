# Benchmark gaps: what ZIPTIDE is missing next to the best games

**Asked by Terry, 2026-12-29 11:15 PM PT:** "Okay all those games let's find five things that our game
is missing in both quest and in the classic games."

**Answer in one line:** ZIPTIDE has an unusually deep machine (worlds, jobs, eight tools, climbing,
ziplines, grapple, repair, arena vs bots, gardens, belts, RILL), but next to the best games it is
missing seven player-facing things. Three of them show up in **both** lists: **playing together**,
**boss fights** and a **score-and-retry run**. Quest adds **puzzle rooms** and a **reach-and-pull
tool**; the classics add **collecting you can show off** and **building your own stuff**.

Docs only. No code, scenes, prefabs, packages or settings change. Nothing here is merged without
Terry's review.

---

## 1. How this was checked

- **The game lists** are the ones already shown to Terry (Digital Trends 2023 top 50, TechRadar May
  2026 Quest list, VGTimes Dec 2026, PCGamesN). What each named game does well comes from general
  knowledge of those games; I did not re-check each feature this session.
- **ZIPTIDE today** was checked against `main` (`cceb567`) by reading the C# under
  `Ziptide/Assets/Ziptide/`, and against the open draft PRs, with #131-#140 read in full where they
  touch a gap. Every "has today" line below names the file it rests on.
- **Not on GitHub, so unverified:** GPT's local Forge V2, route cards and lessons; the "424 placed
  pieces" (Pilot 60); GPT's Pilot 62 close-out (window inhabitants, Scrapper fixes, 296/296 EditMode);
  any local profile or save-slot work on Terry's PC. If any of these already closes a gap, the gap
  shrinks; I could not see them.
- **Skipped because a PR already plans it:** hands that stop at surfaces and weight lag (#132 §07,
  #133 GT-2), the first ten minutes (#131 §07, #133 first-hour gate), RILL as a companion and the hint
  ladder (#133 §02, SPEC-2), voiced and funny dialogue (#132 §05), the Scrapper as a home and its
  souvenir shelf (#133 HOME-1 to 12), ambient life (#137), believable workers (#139), living worlds
  (#131, #140). Comfort presets and the standing/seated/child height contract already exist in code
  (`Core/Runtime/ComfortSettings.cs`, `Editor/Patching/PlayerRigHeightContractEnforcer.cs`).

---

## 2. The ten gaps at a glance

★ = shows up in both lists.

| # | Top Quest games do this | Top classic games do this |
|---|---|---|
| 1 | ★ Play together (G1) | ★ Play together (G1) |
| 2 | ★ Boss fights (G2) | ★ Boss fights (G2) |
| 3 | ★ A short run you can retry for a better score (G3) | ★ A short run you can retry for a better score (G3) |
| 4 | Puzzle rooms that teach one idea, then twist it (G4) | Collecting things you can show off (G6) |
| 5 | Reach out and pull things to your hand (G5) | Building your own stuff (G7) |

---

## 3. The gaps

### G1 ★ Play together (and keep each kid's game their own)

- **What the games do.** Quest: Arizona Sunshine 2 (the whole campaign in co-op), Beat Saber
  (multiplayer lobbies and party play). Classics: Mario Kart 8 Deluxe, Smash Ultimate, Wii Sports,
  Left 4 Dead 2, Halo 3, Minecraft. The best ones also let a small kid and a parent play the same
  game at different skill (Mario Kart's smart steering, Beat Saber's No Fail).
- **What ZIPTIDE has today.**
  - One save file: `SaveSystem.cs` writes a single `profile.json`, and **New Game in the home hub
    replaces it** (`HomeHubRuntime.cs`, `SaveSystem.Instance.StartNewProfile()`). If a second kid
    picks New Game, the first kid's progress is gone.
  - Arena vs bots with a ladder (`Multiplayer/Runtime/PvpProgression.cs`); online presence shows
    heads and hands but no shared combat (`docs/PROJECT_STATUS.md`); Claims has local hotseat on
    GPT's PR #117 (not on `main`).
  - A ping tool "co-op ready" (`PingTool.cs`), and comfort presets that are one per game, not one
    per kid.
  - The plan exists but is not built: `docs/design/PROGRESSION_AND_THE_LONG_GAME.md` §6 ranks
    pass-and-play with ghosts first, a phone "spotter" page second, two headsets only for the arena,
    online co-op never; `docs/design/GAP_AUDIT_JULY2026.md` GAP 4 asks for 3-4 named save slots.
    None of #131-#140 plans any of it.
- **Why it matters.** Terry's kids share the Quest. Today the game can't tell them apart, so the
  first sibling fight is over a lost save. Every classic on the list that families replay for years
  is a game people play together or take turns at.
- **Smallest first step.** Family save slots: 3 or 4 named bunks in the Scrapper ("whose bunk is
  this?"), each with its own save file, comfort preset and once-only RILL moments, plus a guest slot
  that never touches a story save. Pure save plumbing plus one pick screen. After that, pass-the-
  headset challenges with ghosts (G3) cost almost nothing.

### G2 ★ Boss fights

- **What the games do.** Quest: Asgard's Wrath 2, Batman: Arkham Shadow, Horizon Call of the
  Mountain (PS VR2). Classics: Shadow of the Colossus, Ocarina of Time, Super Mario 64, Dark Souls,
  Metroid Prime. A boss is a big, readable problem you solve in stages, and it's the moment kids
  retell.
- **What ZIPTIDE has today.** Seven creature behaviors plus a Warden that takes about ten taser hits
  (`Content/Runtime/Definitions/CreatureBaselines.cs` calls it a "mini-boss"). No boss runtime and no
  boss in any world. `docs/design/ENEMIES_ENCOUNTERS_AND_BOSSES.md` §5 already designs three
  non-lethal bosses (Salvage Titan, Hive-Warden, Mimic Vault) and a `BossRuntime` +
  `BossStageDefinition` shape (§9), marked DESIGN only. #132 has 20 cinematic moments, none a boss.
- **Why it matters.** Without a boss, a world ends on a machine turning on. A boss gives each chapter
  a peak and gives every tool a test. On Quest, Meta allows short render-scale dips during boss fights
  (#133 §05, Performance.4), so the budget can stretch there.
- **Smallest first step.** Build the cheapest one: the Mimic Vault, a chest that skitters away and
  has latches you stun in the right order. No threat spikes, so the youngest kids can win it. Start
  with a pure-C# stage core and EditMode tests (CI can check it), then one scene placement in an
  early world by the editor lane.

### G3 ★ A short run you can retry for a better score

- **What the games do.** Quest: Beat Saber, Superhot VR, Tetris Effect. Classics: Tetris, Pac-Man,
  Tony Hawk's Pro Skater 2, Celeste. Short, clear, scored, and you instantly want one more go.
- **What ZIPTIDE has today.** The arena modes and a ladder vs bots (`PvpModes.cs`,
  `PvpProgression.cs`). Ziplines, climbing and a grapple exist (`ClimbRuntime.cs`,
  `GrappleAnchorRuntime.cs`, zipline runtime). No timed course, no personal best outside the arena,
  no ghosts, no leaderboard anywhere. The ghost idea is designed (`PROGRESSION_AND_THE_LONG_GAME.md`
  §6.1) but not built, and no PR plans it.
- **Why it matters.** Story worlds are played once. A two-minute run is what kids replay between
  sessions and race each other at, and it shows off the traversal the game already has. It also fits
  short VR sessions.
- **Smallest first step.** One zipline-and-grapple course in Toxic City (or the Scrapper deck) with a
  start gate, a timer, a finish bell and a best time per bunk (needs G1). Ghost replays come second,
  on the same deterministic idea the arena engine already uses.

### G4 Puzzle rooms that teach one idea, then twist it (Quest)

- **What the games do.** Quest: I Expect You To Die, Red Matter 2, The Last Clockwinder, A
  Fisherman's Tale 2. (Portal 2 and the Zelda dungeons do it on flat screens too.) Each room
  introduces one idea safely, then twists it, then combines it with an earlier idea.
- **What ZIPTIDE has today.** Good puzzle parts: hands-on repair (pull panel, seat part, power on;
  `RepairableMachine.cs`), key sockets, choice stations, grapple anchors, belts, build sockets. #133
  §4.7 sets the rules for puzzles (physical, more than one answer, one optional hard puzzle per world)
  and SPEC-2 adds the hint ladder.
- **What the plan is missing.** No list of puzzle ideas and no teach-twist-combine ladder across the
  first worlds, and no single self-contained puzzle room. Today the repair jobs are the same three
  steps each time.
- **Why it matters.** Puzzles are what VR does better than any screen: your hands are the controller.
  They are also calm, non-lethal play that works for younger kids and short sessions.
- **Smallest first step.** A one-page puzzle ladder: 4 mechanics built only from existing parts
  (for example power routing, panel order, weight on a socket, grapple-to-reach), each placed as
  teach → twist → combine across W000-W004, then one I-Expect-You-To-Die-style room in the Scrapper
  built from those parts.

### G5 Reach out and pull things to your hand (Quest)

- **What the games do.** Half-Life: Alyx (gravity gloves), Batman: Arkham Shadow (the Batclaw
  "yoink"), BONELAB (force pull). Point, lock on, flick, and the object flies to your hand.
- **What ZIPTIDE has today.** A gravity *gun* that is a weapon: it downs and launches drones
  (`Content/Runtime/Items/GravityGunDefinition.cs`). The gravity *glove* is in the plan (the starter
  trio Scan Pulse → Taser → Gravity Glove in `docs/GAME_PLAN.md` M2; "missing" in
  `docs/STATE_OF_THE_GAME.md`) and #133 §03 expects puzzles to use it, but there is no code. #132 §07
  describes how Alyx's gloves feel; no PR plans building it.
- **Why it matters.** Kids have short arms and small play spaces, and things land on the floor. A pull
  tool means no bending, no walking into the guardian edge and no lost salvage. It's also the most
  copied "that's so cool" VR verb, and the enemy design's weight puzzle (Light / Medium / Heavy)
  needs it.
- **Smallest first step.** Highlight → trigger lock-on → flick to pull, for Light objects only,
  reusing the XRI ray and the eased reel in `GrappleReel` (`Content/Runtime/Traversal/GrappleCore.cs`). One sound per stage, as #132 §07 notes.

### G6 Collecting things you can show off (classics)

- **What the games do.** Pokémon HeartGold/SoulSilver (the Pokédex), Super Mario 64 (stars), Zelda
  BOTW (Korok seeds), Stardew Valley (the museum and bundles). Kids keep a list of what they have and
  chase the blanks.
- **What ZIPTIDE has today.** Story shards that absorb when grabbed (`CollectibleRuntime.cs`), a photo
  camera that detects what's in the shot (`PhotoSubjectDetector.cs`), a designed trophy shelf and a
  "photograph it before you salvage it" almanac (`PROGRESSION_AND_THE_LONG_GAME.md` §5), and #133's
  souvenir shelf (HOME-4, HOME-5, HOME-8). No creature or salvage book exists in code.
- **Where a PR pushes the other way.** #133 §4.8 says "no 'X of Y found' per district" and scans
  should never give "a bare encyclopedia entry". A Pokédex-style book with blanks runs into that rule.
  I think both can hold: a book per planet with silhouettes for what you haven't met, filled by your
  own photos, and no per-district counter. That's Terry's call (D2).
- **Why it matters.** With alien species different on every planet (Terry, Dec 29), a book of who
  you've met is the most natural reason for a kid to explore a world twice.
- **Smallest first step.** A creature book on the Scrapper shelf: one page per species, filled the
  first time the photo camera catches it, a silhouette until then.

### G7 Building your own stuff (classics)

- **What the games do.** Minecraft, The Sims 4, Fortnite (creative), Stardew Valley's farm. Kids make
  something that's theirs and show it to people.
- **What ZIPTIDE has today.** Build sockets where you pay and a mining rig rises on a fixed spot
  (`BuildSocketRuntime.cs`), a belt blueprint wand and conveyor runtimes (`Gameplay/Runtime/
  Automation/`), gardens, and #133's placed souvenirs. No free building: nowhere to snap parts
  together where you want. GPT's Dec 12 review parked World Forge, the closest thing to a builder.
- **Why it matters.** Creative building is the thing kids come back to after the story ends, and the
  Forge already makes kit pieces the game could hand to the player.
- **Smallest first step.** A small build plot on the Scrapper deck: a grid where existing kit pieces
  and belt parts snap, saved per bunk (needs G1). Decide first whether this stays parked (D3).

---

## 4. What to build first (recommendation)

1. **G1 family save slots.** It protects the kids' progress today and three other gaps depend on it.
2. **G5 the pull tool.** Small, kid-visible, and puzzles and enemy weights already assume it.
3. **G2 the Mimic Vault boss.** The design exists; the stage core can be built and tested in CI.
4. Then G3 one timed course, G4 the puzzle ladder, G6 the creature book, G7 only if Terry un-parks it.

## 5. Decisions only Terry can make

- **D1 Family save slots.** Saves are a report-only area in `CLAUDE.md` (inventory persistence), so a
  slot change needs Terry's yes. How many bunks (recommend 4 plus guest)?
- **D2 Creature book with blanks.** Allow a Pokédex-style book (silhouettes, no per-district counter),
  or keep #133's "no X of Y found" rule strictly?
- **D3 Building.** Un-park a small build plot, or keep building parked as GPT recommended on Dec 12?
- **D4 How far to take playing together.** Stay one-headset (save slots, pass-the-headset, ghosts,
  maybe a phone spotter page) as the July plan ranks it, or plan for two headsets? This is the same
  open release-scope item as `docs/PROJECT_TODO.md` ORG-05.
- **D5 Build order.** Accept the order in §4, or pick another first gap.

## 6. Who would build what (proposal)

| Gap | Pure C# core + EditMode tests (any lane, CI-checkable) | Scene / editor / headset (the Unity lane) |
|---|---|---|
| G1 | slot store, per-slot comfort and once-latches, migration of the old `profile.json` into slot 1 | bunk pick in the Scrapper |
| G2 | `BossStageDefinition`, stage machine for the Mimic Vault | placement in one early world, feel pass |
| G3 | run timer, best-per-slot, later ghost recording | course geometry, start and finish props |
| G4 | puzzle ladder doc (any lane) | the first puzzle room |
| G5 | lock-on and pull math on `GrappleReel` | hand feel, sounds, haptics |
| G6 | book data from photo subjects | the shelf book |
| G7 | grid snap and save (if D3 says yes) | the deck plot |

The Unity lane itself is still open (GPT's briefs say GPT owns Unity integration; `CLAUDE.md` says the
PC Claude session owns the editor). This doc doesn't settle it.
