# 08 · Player attachment: making ZIPTIDE feel like *yours*

**Research 8, Pilot 61.** How a small team makes players care about a place, a ship, a companion and
the marks they leave, and the attachment systems ZIPTIDE should build on owners that already exist.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `sources/SOURCES_L.md` (L-numbers) or PR #131's
`living_world/SOURCES.md` (E/N-numbers). **[INF]** is inference by this research; **[REC]** is a
recommendation. Every cost is [INF]; no source gives a frame-time or memory figure for any system here,
so each has a measurement method instead.

**Where this sits.** PR #131 covered the world reacting to the relay (`living_world/06`), NPC memory as
`NpcFacts` (`living_world/02` §4) and familiarity-before-change (E52). Forge V LS-6 owns **marks**
(`FORGE_V_LIVING_STAGE.md` §7). `PROGRESSION_AND_THE_LONG_GAME.md` §5 already designs the Salvager's
Almanac and a trophy shelf (`trophyMountPoints[]`). This document does not restate those. It adds the
evidence for *why* attachment forms, then gives each attachment system a data shape inside an existing
owner, a canon check and a test.

---

## 0. What ZIPTIDE already has (checked in the repo, 2026-12-29)

| Attachment asset | Where it lives | State |
|---|---|---|
| **Journey decals**: the hull accumulates up to 10 milestone decals from story flags (`W001_COMPLETE` → `decal_first_contract` … `C12_W068_COMPLETE` → `decal_journeys_end`); "the ship is a wearable save file" | `Content/Runtime/Ship/ShipLoadoutCore.cs` (`ShipJourneyDecals`), rebuilt by `ShipRefit` | Code + EditMode tests |
| **Cosmetic locker**: equip state as profile flags `COSM_EQUIP:<target>=<id>`; a look, never a stat | `Core/Runtime/CosmeticLocker.cs`, `CosmeticDefinition`, `QuartersRoom`; `docs/systems/QUARTERS.md` | Code; first drop authored |
| **Photos**: `CapturedPhoto` (world, yaw/pitch/fov, rating, subjectId, PNG file) | `PlayerProfile.photos` (`Core/Runtime/Persistence/PlayerProfile.cs`) | Save field exists |
| **RILL lines on flags, world entry, gate departure and cues**, including `SHIP_FIRST_BOARD`, `QUARTERS_FIRST_VISIT`, `SHIP_REFIT` | `Editor/Patching/RillLineAuthor.cs` | Shipped lines |
| **Choice tallies already declared**: `PLAYER_TRUSTED_RILL`, `PLAYER_IGNORED_RILL`, `PLAYER_HELPED_*`, `C7_RILL_CHOSE_NAME_A/B/C`, `C12_W063_ENDING_A..D` | `Core/Runtime/ZiptideFlags.cs` | Constants exist; most not yet granted |
| **Per-world save**: `WorldState` (discovered, owned, mines, plots, factory, job checkpoints, mission receipts) | `PlayerProfile.worlds` | Code |
| **Bunk keepsake** in W000 | `Editor/Patching/FirstHourSurfaceAuthor.cs` | Authored marker |
| **Marks** (`machine_lit`, `route_open`, `name_ledger`, `creature_truce`, `garden`) | `FORGE_V_LIVING_STAGE.md` §7 | Planned, no code |
| **NpcFacts** (per-person and per-city facts in the save) | `living_world/02` §4 | Proposed in PR #131 |
| **Almanac + trophy shelf** | `PROGRESSION_AND_THE_LONG_GAME.md` §5, §7 | Designed |

[INF] ZIPTIDE is unusually well placed: the persistence, the cosmetics seam, the decals and the RILL
trigger table all exist. What is missing is the **physical, hand-placed layer** (things you put
somewhere yourself), a **recurring cast that notices**, and **RILL lines keyed to the player's own
choices** rather than to story beats.

---

## 1. Evidence by topic

### 1.1 Why owned things feel valuable

| Finding | Evidence |
|---|---|
| People value what they assembled more than the same thing pre-built: IKEA-box builders bid $0.78 vs $0.48; Lego builders bid twice as much for their own set as a partner's | L1 [STUDY] |
| **The effect needs completion.** Unbuilding the Lego set, or stopping two steps before the end, removed most of it: "labor leads to love only when labor results in successful completion" | L1 [STUDY] |
| Owners ask roughly two to three and a half times what non-owners will pay for an identical mug; the gap survives repeated markets | L2 [STUDY] |
| Players form real attachment to in-game goods they call irreplaceable; their worry is losing control of them, not that they are digital | L3 [STUDY] |
| Autonomy and competence predict enjoyment and wanting to play again; relatedness adds to enjoyment where other people are present | L4 [STUDY] |

[INF] Design consequences: (1) let the player *finish* something and see it finished; (2) never undo or
reset a thing the player built or placed (L1's unbuild condition is the failure case); (3) make the
player feel the thing is safe (L3).

### 1.2 VR: the body makes ownership physical

| Finding | Evidence |
|---|---|
| Embodiment has three parts: self-location, agency, body ownership | L5 [STUDY] |
| Synchronous visual-motor feedback creates ownership of a virtual hand; extra realism (shadows) did not noticeably add to it | L6 [STUDY] |
| Owlchemy hid the hand while an object is held; "hand presence" moved to the held object ("tomato presence") | L7 [DEV] |
| Let players start social contact (most players waved at a Bot unprompted); keep characters at the edge of the play space; not too human | L8 [DEV] |
| PR #131: in VR "everyone looks at the vent, everyone pokes their head under the desk", so detail spent on spots players physically inspect is spent well | E11 [DEV] |

[INF] In VR an object the player carried in their own hand and set down on a shelf has been touched in
a way a menu item never is. That is the strongest cheap lever this research found: **ownership through
the hands.** It costs authoring, not rendering.

### 1.3 Home, ship and personalisation

| Finding | Evidence |
|---|---|
| Animal Crossing's team set out to make "a second place to live" rather than a game | L9 [DEV] |
| No Man's Sky's base building gave players an anchor that rewarded time invested; a home that travels (freighter) did not discourage exploring | L10 [PRESS] |
| Squadrons: the cockpit is the comfort frame of reference; damage shakes the cockpit, not the camera; hanging decorations swing to show inertia; the hangar hosts story and customisation | L11 [DEV] |
| Squadrons lets players hide other people's cosmetics: "some players aren't going to want to see any of that" | L12 [DEV] |
| Mass Effect 2's cabin details (model ships, a pet, a portrait turned face down) gave the hero humanity the bare cabin of the first game lacked | L13 [PRESS] |
| ME2's fish die unless fed after missions; ME3 added an automatic feeder | L14 [PRESS] |

[INF] Two lessons beyond "add decoration": a cockpit trinket that **swings with the ship's motion** does
double duty as a comfort anchor and a personal object (L11); and **care chores that punish absence**
were softened by the series that invented them (L14), which agrees with the long-game doc's existing ban
on login guilt.

### 1.4 Companions and recurring characters

| Finding | Evidence |
|---|---|
| Hades: "what would these characters talk about and what would they notice? Add those interactions"; "a simple system at heart, we just kept adding more types of conditions" | L16 [DEV] |
| Kasavin's target feeling: someone who will "notice and care that there was a small change about you" | L17 [DEV] |
| Reactive events are chosen by conditions and weights, so each player's sequence differs | L15 [DEV] |
| Elizabeth explored and touched the world herself instead of trailing the player; signalled with a sigh or "hmm" when she found something off-screen; look-at timers and cooldowns | L18 [DEV] |
| Ellie: "you can never hate Ellie": never costs the player cover, helps sometimes, "not an ammo dispenser", some lines only within about a metre | L19 [PRESS reporting DEV] |
| Lone Echo: "the game is about Jack and Liv, these two friends"; a companion so it was not "isolating"; players remembered it like real memories | L20 [DEV] |
| PR #131: Valve's rule matcher picks the most specific line and avoids repeats; facts can expire | N1 [DEV] |

[INF] Every companion source agrees on two rules: the companion **notices the specific player** and is
**never a cost** (blocking, nagging, failing the player). RILL already has the voice and the trigger
table; what it lacks is lines about *what this player did*.

### 1.5 Revisiting worlds

| Finding | Evidence |
|---|---|
| A change only lands where the player already knows the place (Outer Wilds' crash-first opening failed) | E52 [DEV] |
| Outer Wilds' loop lets planets fall apart and irreversible events happen; players collect knowledge, not abilities | L23 [DEV] |
| Found knowledge is "always valuable and steers them in the right direction"; physical places beat found text | L24 [DEV] |
| Team Cherry expected players to return often, so added "a lot of little secrets" and as many cross-connections as they could; a missed room rewards a returning player | L21 [DEV] |
| Returning with new moves is "one of the most interesting parts"; the late Crossroads was changed so the old area stays engaging | L22 [DEV] |
| Death Stranding: traces of others; liked structures "will remain" | E55 [PRESS], E56 [DEV] |
| Remembered experience tracks the peak and the end (pain research; transfer to games is inference) | E58 [STUDY] |

### 1.6 What no source measured

- No source opened here measures whether a **souvenir shelf** or **trophy room** increases play time,
  retention or reported attachment. Batman's trophy rooms, Subnautica's bases and Mass Effect 2's
  loyalty missions were searched but no page opened in this session supports a specific claim, so none
  is made (see `SOURCES_L.md`, last section).
- No VR study found here measures attachment to objects a player physically placed. §1.2's conclusion
  is [INF] built from L1, L5–L7.

---

## 2. Six design rules [REC]

1. **Notice, then reward.** A line that shows the world saw *this player's* choice beats a currency drop
   (L16, L17).
2. **Completion is sacred.** Nothing the player built, placed, repaired or named is ever reset, unbuilt or
   silently replaced (L1). Marks are idempotent (Forge V §7 already requires it).
3. **Hands before menus.** Every keepsake is a physical object the player can pick up, turn over and put
   down. Menus are an index of the shelf, not the shelf (L6, L7, E11).
4. **The ship is a frame and a home.** Personal objects in the cockpit sit in the stable near field and
   respond to the ship's motion; they never move the camera (L11, freedom contract).
5. **The companion is never a cost.** RILL never blocks the path, never repeats inside its cooldown,
   never scolds a choice the game said was neither good nor bad (L18, L19; bible §4).
6. **No absence penalty.** Nothing decays, dies or is lost because the player was away (L14,
   `PROGRESSION_AND_THE_LONG_GAME.md` §4 "no login guilt").

---

## 3. ZIPTIDE attachment systems

Every system below **extends an existing owner**. None adds a save file, a database or a second
persistence path. Where a save field is added, it is an additive field on `PlayerProfile` with a
`schemaVersion` bump, which is report-only work for the gameplay lane (`CLAUDE.md`: inventory
persistence and saves need confirmation).

### A1. Persistent marks you can point at (extends Forge V LS-6)

**What.** Forge V already defines five mark types. Two additions make marks *personal*, not just
"the machine is on":

| New mark type | What it renders | Example |
|---|---|---|
| `hand_placed` | An object the player set down in a world stays exactly where they set it, on return | The spare lantern the player hung on the relay yard rail in W001 is still there on the next visit |
| `repair_scar` | A visible patch or weld where the player's repair was done, in the player's livery colour | The relay panel carries a fresh bracket and a strip of the player's livery tape |

**Data shape (additive, inside existing owners).**

```yaml
# MarkDefinition (Forge V LS-6 vocabulary) — two new kinds, same resolver
id: w001_relay_scar
kind: repair_scar
worldId: W001
anchorMarkerId: relay_node          # an authored marker, never a scene path
requiresFlag: C1_W001_JOB_COMPLETE  # existing flag
tintFrom: cosmetic:ship_livery      # reads CosmeticLocker.GetEquipped(profile, "ship_livery")
```

```yaml
# hand_placed needs a position, so it needs one additive save field on the existing WorldState
WorldState.placedKeepsakes:          # List<PlacedKeepsake>, JsonUtility-friendly
  - { keepsakeId: lantern_spare, markerId: relay_yard_rail, localPos: [0.1, 1.02, 0.0], localYaw: 12 }
```

Only positions on **authored placement surfaces** (a marker with a small snap volume) are saved, so a
keepsake can never be saved inside a wall or under the world [REC]. A keepsake dropped anywhere else
follows the existing travel contract (loose items belong to their scene) and RILL says so once (the
shipped `react_first_release` line already does).

**Cost [INF].** CPU: one resolver pass at world load (the LS-6 resolver already planned). GPU: one
extra renderer per placed keepsake; cap at 3 per world [REC]. Memory: a few bytes per entry. Measure:
`ZIPTIDE: MARK id=… applied=…` (Forge V §7) on load, and OVR Metrics GPU time with 0 vs 3 keepsakes on
the W001 overlook.

**Canon check.** Marks render saved truth and never mutate geometry ownership (Forge V §7). The relay
scar must not reveal anything about the handshake; it is the player's repair, nothing more.

**Test.** EditMode: placing, saving, loading and re-applying gives one keepsake, at the same marker,
within 1 mm (idempotence + round trip). PlayMode: travel away and back, keepsake present. Headset:
Terry sees it from the place he left it.

### A2. A recurring cast that notices (extends `NpcFacts` from PR #131)

**What.** A small, fixed set of people the player meets more than once in the Lantern System, each of
whom remembers specific things. Roles, not new names: naming is the story lane's call.

| Role | First met | Remembers (NpcFacts keys) | Shows it by |
|---|---|---|---|
| The Dockmaster (W001, canon) | Report to the Dockmaster (W001 job step 1) | `dockmaster.seen_player_count`, `dockmaster.closed_to_need_count` | Greeting changes on return; after a "to need" close, a stamped manifest is left on the counter for the player to pick up |
| A Tideborn hauler | Quay, W001 | `hauler.helped_by_player` (relay "to need" variant from `living_world/06` §4) | Waves first next time (L8: players wave back); later turns up on Cinder (W002) hauling for the cistern contract |
| A Choir listener (canon people) | Relay station | `listener.chair_empty_seen` | The chair and notebook clue from `living_world/06` §3 continues in W002: the same notebook, still untranslated |
| A Lodge crew rival | Hangar or Proving Floors | `lodge_rival.last_result` | One line about the last arena result; never more than one per visit |

**Data shape.** NpcFacts as PR #131 proposed (namespaced keys in the profile save). One addition: a
`notice` bark concept that fires once per visit, chosen by most-specific match (N1), and a cap of **one
noticing line per NPC per visit** [REC] so noticing stays special (Cal's scarcity rule, `CAL_VOICE_AND_BARKS.md` §2).

**Cost [INF].** Bark lookup is a table query at event time; no per-frame cost. Audio memory is the VO
clips; Cal has no VO cast yet and RILL's VO is per-line, so captions carry new lines until cast. Measure:
`adb shell dumpsys meminfo` before and after loading a world's bark bank.

**Canon check.** "Every world has people" (bible §11). The listener's notebook stays untranslated
(brief rule 6). The Dockmaster's reaction to "to spec" vs "to need" must not label either good or bad
(bible §4): pleased by spec, grateful-but-wary by need, both warm.

**Test.** EditMode: facts set by events; most-specific line chosen; once-per-visit cap. Headset: on the
second visit Terry can say, unprompted, that someone remembered him (Forge V "done" test, §9).

### A3. Ship and quarters personalisation (extends `CosmeticLocker`, `QuartersRoom`, `ShipJourneyDecals`)

**What.** Three additions on the existing seams:

1. **Cockpit trinket slot** (Squadrons pattern, L11/L12). One hanging trinket and one dash item in the
   Scrapper's cockpit, chosen in the Quarters bays. The hanging trinket swings with the ship's
   acceleration using a cheap pendulum (a single damped spring on one bone), which reads as motion
   without touching the camera.
2. **Livery reaches the hand.** The equipped `ship_livery` accent tints the cockpit grab handles and the
   repair-scar tape (A1), so the colour the player chose is the colour of what they touch most.
3. **Journey decals get a story.** Each decal, when looked at from inside 1 m for a moment, triggers a
   one-time RILL line (A5) about that milestone. Decals already exist; this only adds lines.

**Data shape.** New `CosmeticKind` values `CockpitHang` and `CockpitDash` on the existing enum; equip
state stays `COSM_EQUIP:cockpit_hang=<id>` through `CosmeticLocker.Equip` (no new persistence). Ownership
stays `ownedFlag` on `CosmeticDefinition`. QUARTERS law holds: a look, never a stat.

**Cost [INF].** Two small meshes in the cockpit; one spring update per frame (negligible next to the
helm). Measure: Unity Profiler over ADB on the cockpit during a gate crossing, trinket on vs off.

**Canon check.** "The Scrapper is Cal's van" (bible §8): trinkets should look like things a tired
contract tech would hang in a van. "More liveries come from patternwrite" (bible §8): the first
trinkets come from jobs and salvage; later ones from patternwrite.

**Test.** EditMode: equip/unequip round trip (extends `CosmeticLockerTests`); pendulum amplitude
clamped (never more than 25° from rest [REC]); trinket never inside the 0.6 m comfort bubble's line of
sight to the helm read-outs. Headset: Terry's verdict that it feels like his ship.

### A4. The souvenir shelf (extends the trophy shelf in `PROGRESSION_AND_THE_LONG_GAME.md` §5)

**What.** The long-game doc's magnetic peg grid in the ship, filled with **souvenirs**: one physical
object per finished contract, granted by flags the game already sets. The player picks it up where it
is granted (in the world, by hand), carries it home in the holster or the ship's cargo, and places it
on any peg. The shelf remembers. Photos (`PlayerProfile.photos`) can be printed as small framed prints
for the same pegs.

**Original souvenir set for Chapters 0–1 [REC].**

| Souvenir | Granted by (existing flag) | Where the player finds it | Why it means something |
|---|---|---|---|
| Bunk keepsake | already in W000 | On the bunk | It is the first thing you touch in the game; it should be the first thing on the shelf |
| Relay fuse, scorched | `C1_W001_JOB_COMPLETE` | Left on the relay panel ledge after the repair | Proof of the first real contract; says nothing about the handshake |
| "Pending clearance" stamp | `W001_COMPLETE` | The Dockmaster's counter (A2) | The paperwork you made obsolete |
| Pump gauge, needle stuck | `C1_W002_JOB_COMPLETE` | Cinder's cistern | "These pumps died forty years ago" (shipped RILL line) made physical |
| Catch beacon lamp, dark | a `Cue` in the Catch corridor (`CATCH_DEAD_RING` fires today) | Floating near the dead ring | A piece of the sky you crossed |
| Peekbot brush head | `FIRST_DRONE_DOWN` | Drops from the disabled drone | Non-lethal: a part, not a trophy kill |
| Arc Caster spent cell | first Arc Caster chain (new flag) | Ejected by the gun | The kids' favourite gun (Terry's brief, Dec 11) leaves a token |

**Data shape.**

```yaml
# SouvenirDefinition : ScriptableObject, resolved by string id like every *Definition
id: souvenir_relay_fuse
displayName: Scorched relay fuse
grantFlag: C1_W001_JOB_COMPLETE      # existing flag; no new grant system
worldId: W001
spawnMarkerId: relay_panel_ledge
itemId: souvenir_relay_fuse          # ItemFactory creates it; holsterable so it can travel
shelfScale: 1.0                      # scale-honest (long-game doc §5)
rillLineId: souv_relay_fuse          # optional, A5
```

```text
# Shelf state: profile flags with a reserved prefix, the same pattern as CosmeticLocker
SHELF_MOUNT:<mountPointId>=<souvenirId>
SOUVENIR_OWNED:<souvenirId>          # set when first picked up, so a lost carry can be re-granted
```

Two rules keep the holster contract intact: (1) only holstered items travel, so a souvenir travels in
the holster like any item; (2) if a souvenir is lost (dropped in another world), the shelf re-grants it
at the ship's cargo hatch next boarding because `SOUVENIR_OWNED` is set [REC]. That honours L3 (players
fear losing irreplaceable things) without a second inventory.

**Cost [INF].** Each mounted souvenir is a small static mesh with a shared trim-sheet material; with 20
pegs, combine mounted souvenirs at shelf rebuild into a static batch. CPU: shelf rebuild only on boarding
and on place. Measure: draw calls in the Quarters with 0 vs 20 mounted (Frame Debugger in the editor,
then OVR Metrics on device).

**Canon check.** All souvenirs are parts and paperwork, never weapons taken from people, never creature
bodies (all-ages, non-lethal). None carries text that explains a mystery.

**Test.** EditMode: grant idempotence; mount/unmount; re-grant after loss; holster travel (existing
contract tests). PlayMode: place on a peg, travel twice, still there. Headset: Terry walks someone
through the shelf (the long-game doc's "walk a parent through" test) and names where each came from.

### A5. RILL relationship beats keyed to flags that exist

**What.** RILL lines about *the player's own choices and things*, using the existing triggers
(`FlagSet`, `WorldEnter`, `GateDeparture`, `Cue`). These are original proposals in RILL's shipped
register (dry, exact, few contractions), sized for two caption cards, and bracketed joke / real / joke
per bible §3b. Terry picks; nothing is canon until his read.

| Id (proposed) | Trigger | Line (original, proposed) | Rhythm |
|---|---|---|---|
| `souv_first_mount` | `FlagSet: SHELF_FIRST_MOUNT` (new) | "You put it on the shelf. Not in cargo. I am filing that under 'sentimental' until you tell me otherwise." | joke |
| `souv_relay_fuse` | `Cue: SOUVENIR_INSPECT_relay_fuse` (new) | "Your first fuse on this network. It held long enough. Most first things do." | real |
| `souv_shelf_five` | `FlagSet: SHELF_FIVE` (new) | "Five things on that shelf, and I was there for all of them. I would like that noted somewhere official." | real |
| `refit_trinket` | `FlagSet: COCKPIT_TRINKET_FIRST` (new) | "There is something swinging in my line of sight now. I have decided I like it. Do not change it." | joke |
| `order_need_first` | `FlagSet: WO_FIRST_TO_NEED` (new, from the work-order tally) | "Not to spec. To them. Dispatch will notice. So did I." | real |
| `order_spec_streak` | `FlagSet: WO_SPEC_STREAK_5` (new) | "Five to spec in a row. Very tidy. Incident log: unchanged. The other log: thinking." | joke (extends bible §5's line) |
| `order_listened` | `FlagSet: PLAYER_TRUSTED_RILL` (existing) | "You closed it my way. I will try not to be smug about it. I will fail." | joke |
| `return_w001` | `WorldEnter: W001` with `relay_restored` and visit count ≥ 2 | "Lamps are still on. That was us. I keep checking, in case it was not." | real |
| `decal_first_contract` | `Cue: DECAL_INSPECT_decal_first_contract` (A3) | "First contract. You were so careful with the panel. You are less careful now. Better, though." | joke / real |

**Canon checks.** Nothing here touches the twelve canonical arc beats, which stay exactly as shipped
(bible §5). No line explains the relay, Vex, the Trojan Project, the Foundry, Cal's identity or the
partner. `order_need_first` and `order_spec_streak` never say which close was right (bible §4). RILL
does not grow sentimental faster than her memory state allows: the "real" lines above are Dormant or
Stirring register (short, observational). Lines for Remembering and later states belong to the story
lane.

**Data shape.** New `RillLine` entries in `RillLineAuthor.cs` (the source of truth for RILL's lines).
New flags (`SHELF_FIRST_MOUNT`, `SHELF_FIVE`, `COCKPIT_TRINKET_FIRST`, `WO_FIRST_TO_NEED`,
`WO_SPEC_STREAK_5`) go in `ZiptideFlags.cs` (a claimed shared file). The work-order tally is the
open item `THE_TRANSMISSION.md` §9b named; bible §4 says the game tallies whether Cal listened to RILL,
which `PLAYER_TRUSTED_RILL` / `PLAYER_IGNORED_RILL` already name.

**Cost [INF].** Text and, later, VO clips. Measure VO memory as in A2.

**Test.** EditMode: each new line has a trigger that a real flag can set (`first_hour_binding_gate.py`-
style check); `once` lines fire once; cooldown between two RILL lines ≥ 20 s [REC]. Headset: Terry's
read of each line in context.

### A6. Revisit design: the Lantern System remembers you

**What.** Return visits are designed so the player sees their own history first (E52, L21, L22).

| Revisit rule [REC] | How |
|---|---|
| **Arrive facing your mark.** On return, the spawn marker faces the strongest mark (the lit relay, the hand-placed lantern) | Spawn yaw chosen from the mark list at load; no camera control after spawn |
| **One thing new, one thing remembered, one person who noticed** | Every revisit state (Forge V LS-1) must carry at least one new discovery (L21's missed-room reward), one mark, and one A2 notice line |
| **Changed with new verbs** | A route closed on the first visit opens to a tool earned later (L22): e.g. the lift in W001 reachable once the player has the tool that powers it |
| **See where you have been from where you are** | The Lantern System's moons are visible from each other (bible §7). If W001's relay is restored, Toxic City shows one extra steady amber light when seen from Cinder's sky [REC]; a single emissive point in the vista layer, derived per Forge V §0.5 |
| **Nothing decays while away** | Gardens grow (Forge V `garden` mark); nothing dies (rule 6) |

**Cost [INF].** The cross-world light is one emissive sprite in an existing skyscape layer; the spawn
yaw is a load-time choice. Measure: none needed beyond the skyscape's existing budget check; confirm in
a W002 sky capture pair.

**Canon check.** `W001_ToxicCity/STORY.md` says Cal does not return to W001 once she ships out;
`living_world/06` §8 left this to Terry. If W001 is not revisitable, A6's cross-world light still
works (you can see the city you lit, but not go back), which may be the more poignant answer. The
Prospect bar (`SKYSCAPE_DESIGN.md`) governs any sky change.

### A7. The endings use what the player kept (data linkage only)

Bible §9: "Every forged thing is remembered. … In the D ending, they are part of what the waking
Foundry becomes." [REC] Give the ending scenes read-only access to the shelf and the marks, so the
player's own objects appear in whichever ending they reach: for example, the shelf's contents visible
in the final ship interior. What each ending does with them is the story lane's decision; this research
only proposes that ending states *read* `SHELF_MOUNT:*` and the mark list, never write them.

---

## 4. Summary table

| System | Owner extended | New data | Report-only? | Cost [INF] | First test |
|---|---|---|---|---|---|
| A1 marks | Forge V LS-6 `MarkDefinition` | 2 mark kinds; `WorldState.placedKeepsakes` | Yes (save field) | Low: ≤3 renderers per world | Idempotence + round trip |
| A2 recurring cast | `NpcFacts` (PR #131 02) | Fact keys; `notice` concept | No (data) once NpcFacts exists | Low: table lookup | Once-per-visit cap |
| A3 ship/quarters | `CosmeticLocker`, `CosmeticDefinition`, `ShipJourneyDecals` | 2 `CosmeticKind` values | No | Low: 2 meshes, 1 spring | Locker round trip |
| A4 souvenir shelf | Trophy shelf design; flags; `ItemFactory` | `SouvenirDefinition`; `SHELF_MOUNT:` and `SOUVENIR_OWNED:` flags | Touches inventory travel: yes | Low–Med: batch at 20 pegs | Re-grant after loss |
| A5 RILL beats | `RillLineAuthor.cs`, `ZiptideFlags.cs` | ~9 lines, 5 flags | Shared file claim | Text only | Trigger reachability |
| A6 revisit | Forge V LS-1 states, skyscape | Spawn-yaw rule; one vista light | No | Negligible | Sheet pair first vs return |
| A7 endings | Ending states | Read-only access | Story lane | None | n/a |

Order [REC]: A5 (lines only) → A3 (seams exist) → A4 (biggest felt value) → A1 → A2 (after NpcFacts
lands) → A6 with the first revisit state → A7 with the endings.

---

## 5. Unresolved decisions for Terry

1. **Is W001 revisitable?** (carried from `living_world/06` §8). A6 works either way; the cross-world
   light is the fallback.
2. **Work-order tally flags.** Approve the `WO_*` flag names or let the story lane name them.
3. **Souvenir list.** Pick, cut or replace the seven Chapter 0–1 souvenirs; confirm the Arc Caster
   "spent cell" fits the gun.
4. **Re-grant rule.** Is a lost souvenir re-granted at the cargo hatch (recommended), or is losing it
   allowed to matter?
5. **Recurring roles.** Which roles get names, and who names them.
6. **RILL lines.** Each A5 line needs Terry's read before it enters `RillLineAuthor.cs`.
