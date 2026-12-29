# 04 · The Scrapper as home, and first-hour excellence

**Status:** RESEARCH ONLY, 2026-12-29 (Pilot 62). Docs only; no code, scene, asset or Unity change.
**Covers Pilot 62:** §8 player attachment, §9 first-hour excellence. **Source prefix:** H (sources table at the end of this file).
**Stacked on** PR #132 (`docs/research/aaa_production/`) and PR #131 (`docs/research/living_world/`); their source IDs are reused as is.

Source IDs use prefix **H**. Evidence classes: **[STUDY]**
measured/academic, **[DEV]** developer testimony, **[FACT-DOC]** official docs, **[PRESS]**
journalism/analysis. **[INF]** marks this research's inference; **[HYP]** marks a threshold or rule
proposed here with no source that measured it. Read status for each source is in the table at the end.

**Boundary with earlier research (not repeated here).**
- `docs/research/aaa_production/08_PLAYER_ATTACHMENT.md` (PR #132) already covers the IKEA effect,
  endowment, attachment to digital possessions, hand-based ownership, Squadrons cockpit trinkets,
  Mass Effect 2 cabin and fish, Hades/Elizabeth/Ellie companion noticing, revisit design, and seven
  systems A1–A7 (marks, recurring cast, cockpit trinket, souvenir shelf, RILL beats, revisit, endings).
- `docs/research/living_world/07_FIRST_TEN_MINUTES.md` (PR #131) covers Alyx's shortened intro,
  Asgard's Wrath 2's long onboarding, Meta's "30 minutes on day one → 3× return", one-skill-at-a-time,
  normal-before-disruption, test-with-strangers, and a beat table for minutes 0–10.
- `docs/design/FIRST_HOUR_DIRECTORS_CUT.md` §5 (minute-by-minute 0–70) and §10 (acceptance), and
  `docs/design/PLAYTEST_AND_TELEMETRY.md` (kid protocol, local-only `SessionSummary`, privacy rails).

This document adds: the **psychology of home** beyond ownership (place attachment, ritual, familiarity,
nostalgia, sound, coziness, the third place), **new game cases** (Sea of Thieves Milestones, Death
Stranding private room, Warframe Dormizones, Subnautica base, Into the Radius player behaviour,
Firewatch), and a **measured, instrument-level evaluation framework** for the first hour that fits the
existing `FirstHourDirector` (`FH_BEAT_` flags) and the privacy rails in `PLAYTEST_AND_TELEMETRY.md`.

---

# PART 1 — THE SCRAPPER AS HOME

## 1.1 Why a place becomes "home": the theory that is actually usable

| Finding | Evidence |
|---|---|
| Place attachment is best organised along three dimensions: **Person** (who is attached; individual or collective meaning), **Process** (affect, cognition — memories and meanings — and behaviour, especially proximity-seeking), **Place** (physical and social qualities). | H1 [STUDY, secondary summary], H2 [STUDY] |
| Scannell's follow-up work on what attachment gives people found 13 benefit categories; the most relevant to a ship are **memories, belonging, relaxation, comfort-security, activity support, freedom-control, privacy, aesthetics**. | H2 [STUDY] |
| **Place dependence** (a place is needed for what you do there) forms before **place identity** (the place is part of who you are); dependence grows with number of visits; newcomers form dependence first. | H1 [STUDY, secondary summary] |

**For ZIPTIDE [INF].** The Scrapper already has strong *dependence* (it is how you travel, store and
repair). The design gap is *identity*: the Process dimension says identity comes from **memories and
meanings stored in the place** and **proximity-seeking behaviour** (wanting to go back). So every home
feature should be checked against one question: *does it store a memory of this player's journey, or
does it make the player want to come back to it?* A feature that does neither (a generic decoration
shop) only adds dependence.

## 1.2 Objects that carry the self and a story

| Finding | Evidence |
|---|---|
| "Our possessions are a major contributor to and reflection of our identities." Objects join the self through **control/mastery**, **creation**, **knowing intimately**, and **contamination** (traits of a person pass to an object by contact: a gift from someone close). | H5 [STUDY, theory] |
| The house is "a symbolic body for the family"; possessions are a way of "storing the memories and feelings" of a past; **involuntary loss of possessions is felt as a loss of self**. | H5 [STUDY, theory] |
| "The cultivation of a collection is a purposeful self-defining act." | H5 [STUDY, theory] |
| Csikszentmihalyi & Rochberg-Halton's three-generation Chicago home study coded 7,875 meanings across 1,694 cherished objects (about four meanings per object), grouped as object-based (memories, experiences, utility, style) and person-based (self, family, friends). | H4 [STUDY, via H3 and the author page] |
| A 2016 design study (10 participants, 235 cherished possessions) found an object's emotional significance comes from **both** its fit with the owner's self **and** its place in their life story; **gifts from close people stayed cherished even when the owner disliked how they looked** ("cannot pull myself to put it away"); objects with **several meanings at once** were most significant; participants were reluctant to call digital possessions cherished, partly because they did not feel they owned them. | H3 [STUDY] |
| In a shared-AR study (N=28), **control over an object** raised the odds of feeling ownership by 68% and **possession** by 51%; **separation** from the object lowered them by 35%. | H12 [STUDY] |

**For ZIPTIDE [INF].**
1. A souvenir that only says "you finished contract X" carries one meaning. One that also carries a
   **person** (the Dockmaster stamped it; RILL picked it out) and a **place** (it smells of the canal,
   it still drips) carries three. Author souvenirs to **at least two of three meanings: where, who,
   what I did** (rule H-R2 below).
2. **Gifts from people matter even if ugly.** A small, odd object handed over by a recurring NPC is a
   stronger keepsake than a polished trophy. This extends `08_PLAYER_ATTACHMENT.md` A2/A4 with a new
   souvenir source.
3. **Never involuntarily take a home object away** (H5 loss-of-self; H12 separation). The prior doc's
   "completion is sacred" rule covers built things; this extends it to *placed and gifted* things.
4. **Ownership needs control.** The player must be able to move, re-hang and hold every home object
   (H12), not just view it. Menus that "equip" decor are weaker than a hand that places it.

## 1.3 Coziness: safety, abundance, softness — and a window onto danger

| Finding | Evidence |
|---|---|
| Coziness is an aesthetic that can be applied to any genre; it evokes "the fantasy of safety, abundance, and softness." Techniques: remove threats and stressful responsibility; needs visibly met (food, drink, warmth); low stakes; warm, low-contrast light; **enclosure with a clear threshold**; **a window onto the dangerous outside**. Danger *outside* the window increases coziness; danger that *enters* (rain through a broken window) destroys it. | H15 [DEV] |
| In Subnautica the player's base stays "clean, bright and operational" for most of the game — a "near sacrosanct safety" — while the ocean has "virtually no safe areas". The dread comes from **having to leave** the base to make progress. | H16 [STUDY] |
| A Subnautica 2 designer: "Everyone's little monkey brains like shelter and food." | H17 [PRESS quoting DEV] |
| Outer Wilds' creative lead framed the game as "NASA meets camping", meant to be "approachable and cozy", while capturing a ship that is a "tin can hurtling through space" with "only a tiny little sheet of metal" between you and vacuum. | H24 [PRESS quoting DEV] |

**For ZIPTIDE [INF].** The Scrapper is ZIPTIDE's Subnautica base and Outer Wilds campfire at once. Its
power as home depends on a **safety contract**: nothing hostile ever enters the living spaces
(quarters, galley/bunk, the shelf wall). Ship alerts (`SHIP_ALERT_AND_DAMAGE_FEEDBACK.md`) are
diegetic lights, klaxons and controller haptics in the **cockpit**; they should not reach the quarters
as damage, fire or intruders in the first chapters. The canopy and porthole are the "window onto
danger": the toxic canal, the debris field and the ziptide are seen *from* warmth. Rule H-R1.

## 1.4 Rituals and routine on return

| Finding | Evidence |
|---|---|
| Four experiments: performing a short, **fixed** ritual before eating raised enjoyment (chocolate: 5.95 vs 5.15 on a 7-point scale, N=52), savouring time (29.0 s vs 19.9 s, marginal) and willingness to pay ($0.59 vs $0.34). | H6 [STUDY] |
| The **same** gestures repeated identically (a ritual) beat equally elaborate **random** gestures (experienced enjoyment 4.80 vs 3.69, N=105); a **short delay** between ritual and consumption raised both anticipation and enjoyment (ritual + delay 5.20, the highest cell). | H6 [STUDY] |
| **Doing** the ritual yourself beat **watching** someone else do it (flavour 4.55 vs 3.75, N=40). The effect ran through **intrinsic interest** (N=87). | H6 [STUDY] |

Caveat: small samples, food not games, several effects marginal (H6's own analysis). Transfer to
ZIPTIDE is [INF].

**For ZIPTIDE [INF].** A **homecoming ritual** is cheap and evidence-shaped: the same 3–4 physical
steps every time the player boards (H6: fixed, not random), performed by the player's own hands (H6:
doing beats watching), followed by a short beat of anticipation before the payoff (H6: delay helps).
Specified as HOME-1 below. It must stay optional and fast (no forced chores; prior rule "no absence
penalty").

## 1.5 Familiarity, repetition and the sound of home

| Finding | Evidence |
|---|---|
| Meta-analysis of 208 experiments: repeated exposure reliably raises liking (r ≈ 0.26); the effect usually peaks within **10–20 presentations**; long series can produce satiation. | H9 [STUDY, secondary summary] |
| Later meta-analysis (268 curves, 81 articles): liking follows an **inverted U** with repetition for visual stimuli (not for auditory ones in that analysis). | H10 [STUDY, abstract] |
| Residents' place attachment correlated with hearing **everyday-life, leisure and traditional activity sounds** (r ≈ 0.16–0.24, N=354); sounds with a **moderate** gap between expected and heard level supported attachment; sounds matching expectation exactly (traffic, commercial) did not. Traditional sounds raised sense of place "by triggering memories". | H14 [STUDY] |
| Nostalgia increases social connectedness, self-continuity and meaning; it is triggered by loneliness, boredom and threat, and by **music and scent**; nostalgic memories are full of close others and momentous events. | H7 [STUDY] |
| Music-evoked nostalgia (N=226, 6,720 song presentations): 26% of presentations were at least somewhat nostalgic; **autobiographical salience** was the strongest predictor, then familiarity; listeners barely agreed on *which* songs (κ = .03): "Music-evoked nostalgia is idiosyncratic." | H8 [STUDY] |

**For ZIPTIDE [INF].**
1. **Home bed plus earned layers.** Keep a stable ship bed (hum, ventilation, hull ticks) that the
   player hears every boarding — familiarity is the point — but avoid one fixed loop heard hundreds of
   times (H9/H10 satiation). Add **small variable layers** and **earned layers**: each new module or
   repair adds its own voice to the bed (the coupler's tick after W000, the extractor's distant chug
   after W002). The bed then *is* a history of the player's work (H14: everyday activity sounds).
2. **Music tied to where it was found.** Nostalgia comes from autobiographical salience, not the music
   itself (H8). A ship music player whose instrumental tracks are **found in worlds** (a cassette from
   a Toxic City stall) ties each track to a remembered place and moment. Respects canon (instrumental
   only) and Terry's music labelling rule (each asset labelled Terry-made or agent-made).
3. **Homecoming after threat.** Nostalgia is triggered by threat and loneliness (H7); the first return
   to the ship after the first real danger (the W001 creature) is the natural moment for the warmest
   home sound and RILL's one real line.

## 1.6 The third place, regulars, and a crew that lives there

| Finding | Evidence |
|---|---|
| Online games meet Oldenburg's "third place" criteria, including **regulars** who set the tone and a **home away from home** where regulars "notice each other's absences" and check on one another. | H11 [STUDY] |
| Borderlands 3's creative director on Sanctuary III: NPCs "milling about, making small talk with you, really helps you believe that this ship is alive." Outer Worlds designer: it is satisfying "to grab a chunk of the game world and call it your own." Ship hubs change as companions join and quests finish; companions get rooms and routines. | H22 [PRESS quoting DEV] |
| Mass Effect's Normandy gave "a home, a mission hub, and… time to get to know your squadmates"; most ship conversations were optional; repeat talks felt like "dialogue-spewing answering machines". | H23 [PRESS] |
| Sea of Thieves was designed around a **shared** ship crewed by real players; Rare later added AI ship threats when players were absent. | H21 [PRESS quoting DEV] |

**For ZIPTIDE [INF].** ZIPTIDE is single-player, so the "regular" who notices is **RILL**, and later
the recurring cast (`08` A2). Two behaviours carry most of the effect: **noticing the player's return
and absence** (H11) and **visible routines when not addressed** (H22). Avoid the Normandy failure
(H23): RILL's home lines must not repeat inside a long cooldown; when she has nothing new, she does
something instead of saying something. Specified as HOME-10.

## 1.7 Game cases: what home features actually do (new to this research)

| Game | Technique | What it shows | Evidence |
|---|---|---|---|
| Sea of Thieves (Captaincy) | **Ship Milestones**: uncapped counters of what this crew did aboard *this* ship ("Provisions Cooked Aboard", "Repairs Made by Crew", "Buckets Bailed"); not retroactive; tiers shown by the **quality of a trophy's base, frame or plaque**; aim to "track the way you uniquely play". | A ship can record *how you live in it*, not only story beats; tier shown by material, not a number. | H20 [FACT-DOC/DEV] |
| Death Stranding | **Private room**: camera-driven idle behaviour (the character reacts to where you look), shower, collected figures on a shelf to inspect, room colour customisation; the character "acknowledges your presence". | A home's value can be an unhurried, reactive rest space, not a menu. | H18 [PRESS] |
| Warframe (Dormizone) | Decorations, displays, trophies; **"one Decoration in one location"** unless duplicates owned; window view swapped with **Vistagraphs** paired with **Audioscapes**. | Physical uniqueness (an object is in one place) and an explicit window-plus-sound as a home feature. | H19 [FACT-DOC] |
| Subnautica | Base stays clean and safe; dread lives outside. | The safety contract. | H16 [STUDY] |
| Into the Radius (VR) | Players report that items left "ANYWHERE in the radius or the hub will stay there forever"; they keep belongings on hub-room shelves and leave **lit flashlights as path markers**; one player whose beacons vanished from the base wrote "I'm so done with this game." A review: a jumbled backpack gets worse "as items clip into one another". | In VR, players use physical placement as memory and wayfinding; **one unexplained loss of a placed object can end a player's goodwill**; physics clutter is a real risk. | H25 [player forum], H26 [PRESS] |
| Firewatch | A choice in the world (taking the bottle) **reappears in the lookout tower** later. | The home quietly records choices made elsewhere. | H27 [analysis] |
| Mass Effect 2 | The first ship is destroyed at the start of ME2 and replaced. | Destroying the home is a heavy tool; H5 predicts it is felt as loss of self. | H23 [PRESS], H5 [STUDY] |
| Half-Life: Alyx | No persistent home or base; progression is linear chapter to chapter. | [INF] Alyx shows a superb first hour without a home; ZIPTIDE's home is an *addition* to that bar, not a substitute for hands-first density. | [INF] |

## 1.8 ZIPTIDE home techniques (each extends an existing owner; none duplicates `08` A1–A7)

Format per item: **What · Evidence · Implementation · Quest cost [INF] · Risk · Verification ·
Relevance to existing systems.**

### HOME-1 · The homecoming ritual (four steps, same every time)

- **What.** On boarding the Scrapper after a world: (1) hang the tool on its hook by the airlock,
  (2) RILL drifts to her cradle and clicks in, (3) the player pulls the **manifest lever** (or slots
  the contract chit) at the work bay, (4) a 2–3 s rising mechanical count before the payout chime and
  the hopper/credit tally. Each step is a physical hand action except RILL's.
- **Evidence.** Fixed sequence beats random (H6), self-performed beats watched (H6), a short delay
  raises anticipation and enjoyment (H6); proximity-seeking behaviour is part of attachment (H1).
- **Implementation.** Data: a `HomecomingSequence` list of four socket/lever ids in W000 markers; each
  step is optional and skippable by walking past (no gating). Payout already exists (mission receipts
  in `WorldState`); the ritual only *presents* it. RILL's cradle is a snap socket.
- **Quest cost.** Negligible: three sockets, one lever, one short audio stinger.
- **Risk.** Becomes a chore. Mitigation: never required; the payout also arrives if skipped (after
  60 s or on leaving the bay) [HYP].
- **Verification.** Telemetry counter `homecoming_steps_done/4` per boarding; target ≥ 3/4 by the
  third return without prompting [HYP]. Playtest question: "What do you do when you get back to the
  ship?" — the answer naming one of the steps = pass.
- **Relevance.** `ShipBoardingStation`, existing holster/socket verbs, `RillLineAuthor` cradle line,
  `FIRST_HOUR_DIRECTORS_CUT` §5 minute 63–68 ("glowing key socket · holo-map ticking").

### HOME-2 · The safety contract (coziness rules for the Scrapper interior)

- **What.** (a) No hostile entity, fire or damage decal ever appears in quarters, bunk or shelf wall
  in Chapters 0–1; (b) cockpit alerts stay in the cockpit; (c) warm, lower-contrast lighting inside
  versus the world outside; (d) a clear threshold (airlock cycle sound + light change) between outside
  and home; (e) the porthole/canopy shows the danger outside.
- **Evidence.** H15 (safety, enclosure, window onto danger; danger that enters destroys coziness),
  H16 (base as sacrosanct safety; dread lives outside).
- **Implementation.** A Forge rule (F-HOME-1 below) checked against W000 encounter data: no spawn
  markers inside `ShipInterior` volumes. Lighting: interior uses the warm key preset already used by
  `QuartersRoom` ("warm trim").
- **Quest cost.** None (authoring rule).
- **Risk.** Canon later needs a ship-in-danger story beat. Then make it **temporary and repaired by
  the player's hands**, and restore every placed object exactly (HOME-8).
- **Verification.** Static check over scene markers; playtest: ask "Where did you feel safe?" —
  "the ship" is the target answer.
- **Relevance.** `SHIP_ALERT_AND_DAMAGE_FEEDBACK.md` §1 (diegetic, cockpit-located alerts) already
  agrees; this only adds the spatial limit.

### HOME-3 · The ship's log plates (Sea of Thieves Milestones, in hardware)

- **What.** A riveted panel by the helm with 6–8 brass **counter plates** that tick physically:
  ziplines ridden, repairs made aboard, salvage hauled, gates crossed, drones disabled (non-lethal
  wording), seeds planted, kilometres flown. Tiers change the **plate material** (stamped tin → brass
  → engraved) rather than showing a number badge.
- **Evidence.** H20 (uncapped, not retroactive, tier by trophy material; "track the way you uniquely
  play"); H1 (memory stored in place); H5 (collections as self-definition).
- **Implementation.** Read-only view of counters that `SessionSummary` (planned) or profile flags
  already hold; plates are a single mesh with a material swap per tier and a mechanical digit wheel
  shader or 4-digit texture atlas.
- **Quest cost.** One draw call per plate row if atlased; text via one atlas; < 0.1 ms CPU on boarding
  refresh only [INF, measure with Profiler].
- **Risk.** Counter grind or "achievement list" feel. Mitigation: no rewards attached; tiers are
  cosmetic only; at most 8 plates.
- **Verification.** EditMode: plate tier from counter; idempotent refresh. Headset: player reads a
  plate unprompted (observer note).
- **Relevance.** `PlayerProfile`, `PLAYTEST_AND_TELEMETRY.md` §2 counters, `QUARTERS.md` "a look,
  never a stat".

### HOME-4 · Gifts from people (a souvenir source the prior plan lacks)

- **What.** Once per chapter, a recurring NPC (Dockmaster, hauler) **hands** Cal a small, slightly
  odd object (a bent canal token, a hand-drawn map of the quay, a dented thermos). It goes to the
  shelf like any souvenir.
- **Evidence.** Gifts stay cherished regardless of looks (H3); contamination by a close person (H5);
  nostalgia is social (H7).
- **Implementation.** Reuse `SouvenirDefinition` from `08` A4 with a `giverNpcId` field and a
  `NpcFacts` key; hand-off uses the existing grab verb.
- **Quest cost.** One small prop per chapter.
- **Risk.** Feels like a quest reward. Mitigation: never announced as a reward; no stat; one line.
- **Verification.** Post-session: "What's on your shelf and where did it come from?" Target: player
  names the giver for ≥ 1 object [HYP].
- **Relevance.** `08` A2 (recurring cast) + A4 (shelf), `living_world/02` NpcFacts.

### HOME-5 · Souvenir authoring rule: two of three meanings

- **What.** Every souvenir must carry at least two of: **where** (visibly of its world), **who**
  (a person or RILL is attached), **what I did** (the player's own act produced it).
- **Evidence.** Multi-meaning objects are most significant (H3); ~4 meanings per cherished object in
  H4.
- **Implementation.** A Forge lint over `SouvenirDefinition`: `worldId` (where), `giverNpcId` or
  `rillLineId` (who), `grantFlag` from a player action (what I did). Fail if fewer than 2 set.
- **Quest cost.** None.
- **Verification.** Lint in CI; it is a data check.
- **Relevance.** Extends the seven souvenirs in `08` A4; most already meet "where" + "what I did".

### HOME-6 · The ship's voice (sound bed + earned layers)

- **What.** Interior soundscape = stable bed (low hum, air) + a **layer per repaired or installed
  system** (coupler tick after W000, pump gurgle after W002 if the pump is brought home as a module,
  shelf-glass rattle when it has ≥ 5 items) + 3–5 sparse random one-shots (hull tick, kettle ping) with
  randomised timing. On first return from W001 the bed gains one new voice.
- **Evidence.** Familiarity builds liking but satiates (H9, H10); everyday activity sounds and
  moderate novelty support place attachment (H14); music/sound triggers nostalgia (H7).
- **Implementation.** Mixer group `Ship/Interior`; a list of `HomeLayer {flag, clip, gainDb}` read at
  boarding. Uses existing audio routing (`06_CINEMATIC_AUDIO.md` mixer).
- **Quest cost.** 3–6 looping voices, compressed (Vorbis), streamed or decompressed-on-load per audio
  budget; voice count within the existing budget [INF, measure with FMOD/Unity audio profiler voice
  count].
- **Risk.** Muddy mix. Mitigation: each layer ≤ −24 LUFS-short-term below dialogue [HYP], ducked under
  RILL.
- **Verification.** Blind A/B: testers asked "what changed on the ship?" after first return — ≥ half
  name a sound or the light [HYP].

### HOME-7 · The found-music player (instrumental only, labelled)

- **What.** A cassette/drum player in the quarters; tracks are physical items found in worlds; each
  shows where it was found. Default silence until the first is found.
- **Evidence.** Autobiographical salience drives music nostalgia; songs themselves don't (H8).
- **Implementation.** Each track is an `ItemDefinition` with `foundInWorldId` and a mandatory
  `musicAuthor` field = `terry` | `agent` (Terry's labelling rule). Instrumental only (canon).
- **Quest cost.** Streamed audio; one at a time.
- **Risk.** Agents producing music Terry wants to own. Mitigation: ship one Terry-made track slot and
  placeholders labelled `agent`; Terry replaces.
- **Verification.** Data lint (author field present; no vocal tag). Playtest: player plays a track
  unprompted on a return.

### HOME-8 · Uniqueness and permanence of placed objects

- **What.** An object exists in exactly one place (H19's "one Decoration in one location"); snap
  sockets only (no free physics on shelves); a placed object is **never** removed by the game; if a
  loose item is lost in a world, it is re-granted to a "lost and found" crate on the ship (extends `08`
  A4 re-grant to every keepsake, tools included).
- **Evidence.** H19; ITR players treat placement as memory and wayfinding, and one vanished item
  provoked quitting talk (H25); clipping clutter is a known VR failure (H26); loss of possession =
  loss of self (H5).
- **Implementation.** Socket + `SHELF_MOUNT:` flags (`08` A4). Physics on shelved items disabled
  (kinematic in socket); re-enable on grab.
- **Quest cost.** Lower than free physics: kinematic sockets cost nothing per frame.
- **Verification.** PlayMode round-trip tests (travel ×3, reload ×3: 0 lost, 0 moved > 1 mm).
- **Relevance.** `08` A1/A4; travel contract (only holstered items travel).

### HOME-9 · The window is a home feature, not a view

- **What.** The quarters porthole and the canopy always frame the current world when docked (H15
  window onto danger; H19 Vistagraphs). At dock in Toxic City, the porthole shows the canal lamps;
  after the relay repair, it shows them lit.
- **Evidence.** H15, H19; `HOME_HUB.md` already wants "a window to the current docked world".
- **Implementation.** Per-world dock skybox/vista card on the existing vista layer.
- **Quest cost.** One quad or a cubemap per world at dock; no realtime.
- **Verification.** Screenshot pair before/after repair at the same porthole (Forge capture).

### HOME-10 · RILL at home: routines, noticing, restraint

- **What.** RILL has a **cradle** (HOME-1) and 3–4 silent idle routines aboard (scanning the shelf,
  hovering at the porthole, "reading" the log plates, dimming when the player lies on the bunk). She
  makes **at most one** home remark per boarding, chosen most-specific-first: a change the player made
  > an absence ("You were gone a while.") > nothing. If no new line qualifies, she does a routine
  instead of speaking.
- **Evidence.** Regulars noticing absence (H11); living ship through routines (H22); repeated
  answering-machine dialogue is a known failure (H23).
- **Implementation.** `RillLineAuthor` lines with `once` + per-boarding cap; idle routines as a small
  animation set on the existing orb.
- **Quest cost.** Tiny (orb transform animation).
- **Verification.** Telemetry: `rill_lines_heard` per boarding ≤ 1 outside story beats; zero exact
  repeats inside 3 boardings [HYP].
- **Relevance.** Prior A5 supplies the *lines*; this supplies the *behaviour*.

### HOME-11 · A home-change schedule (what visibly changes, and when)

| When (flag) | What changes on the Scrapper | Meaning stored |
|---|---|---|
| `FH_BEAT_` coupler repaired (W000) | Coupler tick joins the sound bed; work-bay lamp from amber to green | "I fixed this ship" |
| W001 job complete | Relay fuse souvenir; porthole shows lit canal at dock; Dockmaster stamp | "I helped a city" |
| First ziptide / key seated | Key socket glows forever (Director's Cut §9.3) | "The ship chose this" |
| W002 complete | Hopper tally plate ticks; the seed's pot on the galley shelf | "It runs while I'm away" |
| ≥ 5 souvenirs | Shelf glass rattles faintly during flight; RILL's "five things" line (`08` A5) | Collection |
| First found music track | Music player unlocks | Autobiographical music |
| Every chapter | One NPC gift (HOME-4) | People |

[HYP] Target density: **at least one visible home change per return in the first three returns**,
then at least one per chapter.

### HOME-12 · Never destroy the home without giving it back

- **What.** If canon ever damages the Scrapper, the player repairs it by hand and every placed object
  returns exactly. No permanent loss of placed or gifted objects.
- **Evidence.** H5 (loss of self), H23 (ME2's ship destruction as tonal shift), H25 (one lost item →
  goodwill gone).
- **Verification.** Story review rule; save round-trip tests.

---

# PART 2 — FIRST-HOUR EXCELLENCE AND HOW TO MEASURE IT

## 2.1 What measured studies say about first hours (new to this research)

| Finding | Evidence |
|---|---|
| Grounded-theory study of 212 Amazon reviews, 35 first-hour reviews and 6 industry interviews: **momentary** positives ("wow") seldom lead to more play; **engaging** experiences (compelling narrative, novel mechanics, themes) do. Disengagement comes as **annoyances** (accumulate), **frustrations** (cause quitting: long setup, unbeatable first level, bad controls) and **tedium**. **Deal-breakers** override positives (e.g., unskippable cutscenes). Many quits were **information problems** (not knowing a cutscene was skippable). Players want clear direction early *and* self-discovery. Recommendation: treat **intrigue and information** as equal to fun; show the game's depth early (an unaffordable item, a "taste of power"). | H37 [STUDY] |
| A/B tests with 45,000+ players across three games: tutorials helped only the **complex** game (Foldit: context-sensitive tutorial gave 75% more levels and 29% more play time than none; 40% more levels than an up-front manual). In the two simpler games tutorials had no benefit; a help button **reduced** play time 15% in one; restricting player freedom gave no benefit. | H38 [STUDY] |
| VR wave shooter, N=39: a **context-sensitive** tutorial gave higher positive emotion, lower negative emotion and higher motivation than an instruction screen, with comparable immersion and performance. | H39 [STUDY, abstract] |
| VR, N=59: a "bullet time" tutorial (world slows while the prompt is shown, normal speed after a correct action) lowered cognitive load and raised perceived control versus an instruction screen and a plain context-sensitive prompt (small groups; check statistics before relying). | H40 [STUDY] |
| Identical casual-game sessions ordered differently: ending on **easy** screens made sessions rated more fun (19 vs 5 choices) and more likely to be chosen for replay (18 vs 6) in Match-3; ending conditions strongly changed remembered challenge across games (N=12 per study; effect on fun not universal). | H41 [STUDY] |
| Left 4 Dead's director estimates each player's **emotional intensity** (damage, incapacitation, nearby kills; decays over time) and cycles **Build Up → Sustain Peak (3–5 s) → Peak Fade → Relax (30–45 s)**, adjusting pacing, not difficulty: "Algorithm adjusts pacing, not difficulty." | H42 [DEV] |
| Halo's designer: the "30 seconds of fun" line is misread; the real idea is "a 3-second loop inside of a 30-second loop inside of a 3-minute loop that is always different"; "No 30 second stretch of Halo is ever repeated." | H43 [DEV] |
| Super Mario 3D Land's director: levels follow the four-panel-comic structure (kishōtenketsu): learn the mechanic, "a slightly more complicated scenario", a twist that "throws them for a loop", then "demonstrate… mastery". | H44 [PRESS quoting DEV] |
| Titanfall 2: most missions have a unique hook discarded afterwards (journalist's summary); designer on the time-swap device: "we take it away and leave you wanting more"; "it's going to get played by someone off the streets". Campaign prototyped as one-week "action blocks", each exploring one mechanic. | H45 [PRESS quoting DEV], H46 [PRESS quoting DEV] |

**For ZIPTIDE [INF].**
- H37 is the most relevant first-hour study found: it says the hook is **engagement and intrigue**,
  not wow. ZIPTIDE's first hour has many wows (gate, vista); the plan already carries intrigue (the
  carrier signal, "the key that knew you"). Measure **intrigue explicitly** (§2.4 Q3).
- H38/H39/H40: ZIPTIDE's verbs are physical and learnable by experiment (grab, holster, zipline), so
  **teach in context, no up-front manuals, no freedom locks**; reserve stronger help for the genuinely
  complex verbs (helm, scanner modes). A "slow world while prompt shows" variant is worth an A/B on
  the first combat (drones) [INF].
- H41: the session **ending** shapes remembered difficulty and wanting to replay. The Director's Cut
  already ends on the changed-ship payoff; also make every **natural stopping point** (save at gate
  transits) land after a success, not after a fail.
- H42/H43/H44/H45: pacing should be measured as **alternation** (peaks with relax periods) and **verb
  cadence** (each new verb gets introduce → develop → twist → master; then is varied, not repeated).

## 2.2 The commercial window: what the platforms and benchmarks say

| Finding | Evidence |
|---|---|
| **Steam**: refund within two weeks of purchase "and with less than two hours of playtime". | H28 [FACT-DOC] |
| **Meta Horizon Store**: refund within 14 days of purchase if "Played the content for less than 2 hours." | H29 [FACT-DOC] |
| GameAnalytics 2026 benchmarks (2025 data; 3,582 PC games, 16,262 mobile games): **PC D1 top-25% ≈ 15–16%**, PC D7 top-10% ≈ 10%; mobile D1 top-25% just above 30%; PC median session 18 min, median daily playtime 32–33 min. No VR breakdown. | H30 [PRESS summarising vendor data] |
| Meta case study (Forever Pets): only **51% of installers reached core gameplay**; redesigning onboarding from behavioural data raised it to **78%**. Recommended signals: where players quit a session, onboarding completion (share reaching core gameplay), post-session satisfaction prompt. | H31 [FACT-DOC/DEV] |
| Meta defines **time-to-fun** as launch to first meaningful action and says it influences session frequency and return rate; mid-core VR sessions of 15–30 min; players "tend to prefer 20-minute sessions" (no data given). | H32 [FACT-DOC] |
| Meta's developer benchmark dashboard compares weekly actives, conversion and crash rate against peers (segments need ≥ 15 apps); no public D1/D7 VR retention numbers. | H33 [FACT-DOC] |
| Prior: players with > 30 minutes on day one were 3× more likely to return than those under 5 minutes (Meta Action-game data). | O54 in `living_world/SOURCES.md` |

**For ZIPTIDE [INF].** On both stores the first **two hours** are the refund window, so the first hour
is literally the product's trial. No public VR D1 retention benchmark was found; ZIPTIDE should treat
**onboarding completion** (share of new players reaching the first ziptide, `FH_FIRST_ZIPTIDE`) as its
primary first-hour metric, which Meta's own case study shows is movable (51% → 78%).

## 2.3 Measurement instruments: what to use, when, and their known weaknesses

| Instrument | Measures | Length | Evidence on use | ZIPTIDE use [REC] |
|---|---|---|---|---|
| **FMS** (Fast Motion Sickness scale) | Sickness, spoken 0–20 | 1 number | Verbal rating each minute during exposure; correlates r = .785 with SSQ total, .828 with nausea (N=126) (H47); recommended for quick VR use (ρ = .865 with SSQ, N=33) (H48) | Ask at each **beat boundary** (≈ every 3–8 min) and immediately after launch, zipline and gate; stop rule at ≥ 10 [HYP] |
| **SSQ** (16 items) | Nausea, oculomotor (and disorientation) | ~1–2 min | Built for flight simulators (H48); 3-factor structure fits VR users poorly, two factors (nausea, oculomotor) fit better (N=867) (H49); weighted formula often misapplied; take a **pre** baseline (H50); 73% of a general sample scored "bad" *before* exposure under Stanney's > 20 cut-off (H51) | Pre and post, **unweighted** sum, report both factors; judge by **change from baseline**, not by cut-offs |
| Saredakis meta-analysis | Context | — | 55 studies, 3,016 people: pooled SSQ total 28.0; **gaming content highest (34.3)**; mean **drop-out from VR sickness 15.6%**; in one cited study SSQ rose with time (20 → 32 from 15 to 60 min) (H52) | Expect sickness to grow across the hour; budget comfort for minute 45–60, not just minute 5 |
| **IPQ** (igroup presence, 14 items) | Spatial presence, involvement, realism | ~2.4 min | Can be answered **inside VR** with no change in means; answering inside VR kept variance stable (N=36); recommended for reliability vs time (H53); most aligned with users' own sense of differences, best for place illusion (N=50, Quest 2) (H54) | Once, **in VR**, after the W001 arrival vista (place illusion peak) |
| SUS presence (6 items) | Presence | ~1.1 min | Sensitive to place illusion and involvement (H54) | Short alternative if IPQ is too long for kids |
| Witmer–Singer PQ (32 items) | Presence (plausibility) | ~6 min | Best for plausibility (H54) but long (H53) | Not in the first-hour battery |
| **miniPXI** (11 single items) | Functional + psychosocial player experience + enjoyment | ~1 min | Single items have poor–moderate test-retest reliability (ICC .37–.70; **Enjoyment .70 most stable; Immersion .37 least**), N=100 (H55) | Use Enjoyment + Curiosity + Clarity of Goals items only as trend signals; do not compare single-item constructs across builds |
| **PXI** (30 items) | 10 constructs | ~4–5 min | Validated across N=529; functional consequences partly mediate enjoyment through psychosocial ones (H56) | Use full PXI only for comparative builds (A/B) with adult testers |
| PENS | Autonomy, competence, relatedness | — | Prior research L4 (Ryan et al. 2006) | Optional |
| GEQ | — | — | A 2018 CHI PLAY systematic review and validation exists (H57, **title only read**); no claim made here | Do not adopt without reading H57 |
| Single item "Would you keep playing?" / NPS-style | Intention | seconds | NPS-type and appreciation items had good test-retest reliability (.79) in H55 | Ask at end of every session |

## 2.4 Playtest protocol (sample sizes, method, cadence)

| Question | Evidence | Rule for ZIPTIDE [REC] |
|---|---|---|
| How many testers per round? | Nielsen: 5 users find ~85% of problems if each finds ~31%; prefer **3 rounds of 5** with fixes between (H34). Macefield: problem discovery **3–20**, baseline **5–10**; comparisons **8–25**, baseline **10–12** (H35). Faulkner (via H35): 5 users found a minimum 55% (mean 85.6%); 10 users minimum 82%. Complex open tasks need more (H35). | Discovery rounds: **5–6 first-time players**; repeat after fixes; **10–12 per build** for any A/B decision (e.g., tutorial variant) |
| Fix between sessions? | RITE (Age of Empires II tutorial, 16 participants, 6 iterations): fix as soon as cause and fix are clear; 30 of 31 problems fixed; 20% of fixes needed re-fixing; verify with following participants (H36) | Use RITE on **data-only** changes (RILL line timing, marker placement, light lures) that can be rebuilt same day; code changes wait for the next round |
| Think aloud in VR? | Concurrent think-aloud worked in an immersive VR evaluation (N=24): same number of problems found per participant as in the real-world twin; it keeps a link to the real world (H58) | Concurrent think-aloud for **usability rounds**; **silent observation** for first-time *experience* rounds (prior O6/O9) because talking competes with presence [INF] |
| How did big studios run it? | Halo 3 lab: ~20 players per session; pop-up ratings every few minutes; telemetry of positions every 5 s; death heat maps; 3,000+ hours from ~600 players (H59) | **Adults only, with consent, local files**, and only if Terry approves; kids stay under the existing rails (no heat maps, no recordings) |
| Ask mid-session? | Pop-up ratings every few minutes (H59); in-VR questionnaires don't shift means (H53) | One spoken FMS number per beat boundary; nothing else mid-session |
| Who tests? | Strangers, not the team (prior O43) | Each round: ≥ 3 VR novices, ≥ 2 VR-experienced, ≥ 1 seated player [HYP] |

## 2.5 The ZIPTIDE first-hour evaluation framework

### A. The target emotional curve (from the Director's Cut §5, scored)

Intensity 1–5 is the **intended** level [HYP]; "Relax" rows are deliberate valleys (H42). Testers'
actual curve is reconstructed after play (§D).

| Min | Beat (existing ids where they exist) | Intended feeling | Intensity | Valley after? |
|---|---|---|---|---|
| 0–2 | Boot → New Game (`FH_BOOT_READY`) | trust | 1 | — |
| 2–5 | Wake, first grab, RILL (`FH_LOOK_AT_RILL`, `FH_MOVE_IN_QUARTERS`) | curiosity, "this is mine" | 2 | — |
| 5–10 | Coupler repair, small arc, startup | competence, small jolt | 3 | yes: corridor walk to helm |
| 10–13 | PUNCH IT, cast-off (`FH_INTERACT_HELM`) | release | 4 | yes: space lane cruise |
| 13–19 | Space sortie, THE FIND | wonder + "huh?" (intrigue) | 3 | — |
| 19–21 | W001 arrival vista (`FH_W001_ARRIVAL`) | awe | 4 | yes: dock walk |
| 21–25 | Toy beat (`FH_SHOOT_PRACTICE`) | play | 3 | — |
| 25–27 | Zipline (`FH_USE_JOB_ZIPLINE`) | thrill | 4 | yes: Dispatch |
| 27–39 | Contract: drones → signature creature → relay | tension → triumph | 5 | yes: reward + walk |
| 41–45 | The join, berth six | chills (intrigue peak) | 4 | — |
| 45–48 | First ziptide (`FH_FIRST_ZIPTIDE`) | THE peak | 5 | yes: arrival W002 |
| 48–61 | W002 cycle | ownership | 3 | — |
| 63–68 | Return to changed ship (`FH_CHANGED_SHIP_PAYOFF`) | warmth, pride (the end) | 3 (warm) | — |

**Shape rules [HYP, grounded in H41/H42].** (1) Every intensity ≥ 4 is followed by a valley of
**30–90 s** of low-threat, player-paced activity (L4D relaxes 30–45 s; VR adds comfort recovery).
(2) No two intensity-5 beats closer than **8 min**. (3) The session's last 5 minutes are warm and
successful (peak-end, H41).

### B. Mechanical metrics and thresholds

Sourced thresholds are marked with their ID; the rest are [HYP] set to be checked by the first rounds.

| # | Metric | How measured | Threshold | Source |
|---|---|---|---|---|
| FHM-1 | Time to first grab after wake | `FH_BEAT_` timestamp | ≤ 30 s | prior `07` §5 [HYP] |
| FHM-2 | **Time-to-fun** (launch → first player-initiated meaningful action) | first of grab/scan/lever after boot | ≤ 3 min from app launch incl. boot | Meta definition H32; value [HYP] |
| FHM-3 | **Onboarding completion** | share of first-time testers reaching `FH_FIRST_ZIPTIDE` in one sitting | ≥ 80% | Meta case 51% → 78% (H31); value [HYP] |
| FHM-4 | Reaching the end payoff | share reaching `FH_CHANGED_SHIP_PAYOFF` ≤ 75 min | ≥ 70% | [HYP] |
| FHM-5 | Longest stall | longest gap with no beat progress *and* no player-initiated interaction, outside valleys | ≤ 60 s median; no tester > 2 min | existing kid protocol uses "lost > 2 min" [HYP] |
| FHM-6 | Interaction gap | longest gap between player-initiated meaningful interactions (grab, use, lever, shoot, ride, place) outside cinematics/vistas | ≤ 45 s median per beat [HYP] | no measured source found (§2.7) |
| FHM-7 | Verb cadence | each first-hour verb (grab, holster, scan, lever, repair, shoot/stun, zipline, helm, place, plant) has intro → develop → twist → mastery within the hour | 4/4 stages for ≥ 6 verbs | H44, H45 |
| FHM-8 | "What do I do?" | observer count of spoken confusion | ≤ 1 per tester per hour | Director's Cut §10 ① |
| FHM-9 | Comfort | FMS max during the hour; SSQ change pre→post (unweighted) | FMS ≤ 5 for ≥ 90% of testers; no early quit from sickness; median SSQ change small and no tester stopping [HYP] | H47, H49–H52 (drop-out 15.6% is the meta-analysis baseline to beat) |
| FHM-10 | Presence | IPQ in VR after W001 arrival | Track per build; a drop of ≥ 0.4 points on the 7-point item mean between builds is a regression flag [HYP; H54 saw 0.4–0.9 between low/high conditions] | H53, H54 |
| FHM-11 | Intrigue | Q3 below: tester can name ≥ 1 mystery and cannot explain it | ≥ 80% | H37; prior `07` §5 |
| FHM-12 | Intention | "Would you keep playing right now?" (0–10) | median ≥ 8 [HYP] | H55 reliability of single intention items |
| FHM-13 | Recall of the home | "Describe your ship" — mentions a personal object, sound or change | ≥ 60% [HYP] | Part 1 |
| FHM-14 | Annoyances | observer tally of small irritations (H37) by type | no single type seen in ≥ 2 testers left unfixed | H37 |
| FHM-15 | Performance | frame-time, dropped frames per beat (OVR Metrics) | per `07_PERF_BUDGET.md` | existing |

### C. Post-session interview (5 minutes, fixed order, their words)

1. "What was the best moment?" (peak) — target: names the gate, the zipline, the creature or the
   changed ship.
2. "Was anything annoying or confusing?" (H37 annoyances/frustrations).
3. "Is there anything you don't understand yet that you want to find out?" (intrigue, H37) — pass if
   they name something and can't explain it.
4. "Tell me about your ship." (home, FHM-13).
5. "Did you feel dizzy or weird at any point? When?" (mandatory, existing rule).
6. "Would you keep playing right now? 0–10." (FHM-12)
7. Adults only: miniPXI Enjoyment, Curiosity, Clarity-of-Goals items; IPQ was done in VR.

### D. Reconstructed experience curve

After the interview, the tester draws a 0–5 line over a printed beat list (the table in §A). Overlay on
the intended curve. A beat that testers rate ≥ 2 points below intent in ≥ 2 of 5 testers is a fix
target; "a finding appearing twice = a real issue" (existing protocol rule). [HYP, method borrowed from
experience-sampling practice; no source tested this exact tool here.]

### E. Telemetry (local only, extends the planned `SessionSummary`)

Respects `PLAYTEST_AND_TELEMETRY.md` §2–3 exactly: counters and session-level values, no positions
over time, no network, file stays on device. Additions proposed (each needs the reviewed
`SESSION_SUMMARY_FIELD` change):

| Field | Type | Source in code | Why |
|---|---|---|---|
| `beat_reached_s[<FH id>]` | seconds since New Game, per beat, once | `FirstHourDirector` `FH_BEAT_` flags | FHM-1–FHM-4, curve timing |
| `max_idle_gap_s_by_beat[<FH id>]` | seconds | interaction events (grab/use/lever/shoot/ride/place) | FHM-5, FHM-6 |
| `homecoming_steps_done` | 0–4 per boarding | HOME-1 sockets | Part 1 |
| `rill_lines_heard`, `rill_line_repeats` | counts | `RillLineAuthor` ids | HOME-10, nagging |
| `comfort_events` (vignette max, snap-turn bursts, preset changes) | counts | existing comfort system | FHM-9 |
| `doff_context` | last `FH_` beat + last log tag | existing "takeoff context" | where they quit (H31) |
| `fms_spoken[<beat>]` | 0–20, typed by the observer into a dev panel or on paper | observer | FHM-9 |

### F. The battery, by tester type

| Tester | Before | During | After |
|---|---|---|---|
| Family / kids (existing rails) | Charge, one question for the session | Observe silently; coach only on comfort; note takeoff, stalls, delight | 60 s, three questions + comfort (existing) + Q3 intrigue + Q4 ship |
| Adult first-time testers (consenting) | SSQ (16, unweighted) | FMS spoken at beat boundaries; silent observation | IPQ in VR after W001 arrival; SSQ; interview §C; curve §D; miniPXI 3 items |
| Adult comparison round (A/B) | as above | as above | Full PXI (30) + IPQ; 10–12 per variant (H35) |

### G. Release gate for the first hour (all must pass on device, Quest 3S)

1. Mechanical: all `FH_BEAT_` beats fire in order (existing §10) and FHM-3 ≥ 80% across the last two
   rounds of ≥ 5 first-time testers.
2. Comfort: no tester stops for sickness in the last round; FMS ≤ 5 for ≥ 90% at every beat
   boundary.
3. Flow: FHM-5 and FHM-6 within thresholds for ≥ 4 of 5 testers.
4. Intrigue: FHM-11 ≥ 80%.
5. Home: FHM-13 ≥ 60%.
6. Ending: the last five minutes rated ≥ intended on the reconstructed curve by ≥ 4 of 5.
7. Annoyances: no unfixed annoyance type seen twice.

## 2.6 Measured vs hypothesis (summary)

- **Measured** (with sample and source): tutorials help complex games and context beats manuals
  (H38, H39); session endings shape remembered challenge (H41); FMS validity (H47, H48); SSQ structure
  and baseline problems (H49–H51); sickness grows with time and gaming content is worst, mean VR-
  sickness drop-out 15.6% (H52); in-VR presence questionnaires valid (H53); IPQ/SUS sensitivity
  (H54); miniPXI reliability (H55); problem-discovery sample sizes (H34, H35); RITE outcomes (H36);
  onboarding completion movable 51% → 78% (H31); refund windows (H28, H29); PC/mobile retention
  benchmarks (H30); rituals (H6); repetition and liking (H9, H10); soundscape and attachment (H14);
  music nostalgia (H8); ownership and control (H12).
- **Developer testimony**: L4D pacing phases (H42), Halo nested loops (H43), Mario four-step (H44),
  Titanfall hooks (H45, H46), coziness (H15), Sea of Thieves Milestones (H20).
- **Hypotheses** (this document's numbers): FHM-2, FHM-3, FHM-4, FHM-5, FHM-6, FHM-10, FHM-12, FHM-13 thresholds; curve shape
  rules; home-change density; HOME-1 skip timer; HOME-6 mix level.

## 2.7 Gaps (searched, not found)

- **"A meaningful interaction every N seconds."** No measured study or developer data was found. The
  most cited line ("30 seconds of fun") is, per its author, misread and describes nested loops, not a
  fixed interval (H43). FHM-6 is therefore a hypothesis to calibrate from the first two rounds.
- **Public VR retention benchmarks** (D1/D7 on Quest): none found; Meta's benchmark dashboard is
  private to developers (H33).
- **GEQ validation details**: the 2018 review (H57) could not be opened; nothing claimed.
- **VR studies of attachment to a personal virtual home** (as opposed to objects): none found; Lee &
  Yoon (H13) used desktop walkthrough videos of small rooms (shorter floor plans → more attachment, N=48,
  weak) — too thin to drive the Scrapper's layout.
- **Sea of Thieves / Rare quotes on ship attachment**, **Lone Echo Kronos station as home**, **Star
  Trek: Bridge Crew**, **Cyberpunk apartment**, **Stardew/Animal Crossing house upgrades** beyond prior
  L9: pages opened contained no usable developer testimony; nothing claimed.
- **Into the Radius onboarding complaints**: the review opened (H26) mentions a "steeper learning
  curve" around ammo and object handling, not the opening itself.

---

# 3. Reusable Forge rules (proposed for Game Forge V2)

| Id | Rule | Check type |
|---|---|---|
| F-HOME-1 | No enemy spawn markers, damage decals or hazard volumes inside `ShipInterior` living volumes (quarters, bunk, shelf wall) for Chapters 0–1 | static scene/data scan |
| F-HOME-2 | Every `SouvenirDefinition` sets ≥ 2 of {`worldId`, `giverNpcId`/`rillLineId`, player-action `grantFlag`} | data lint |
| F-HOME-3 | Shelved/placed keepsakes are kinematic in sockets; round-trip (travel ×3, reload ×3) loses 0 and moves none > 1 mm | PlayMode test |
| F-HOME-4 | Every music asset has `musicAuthor ∈ {terry, agent}` and no vocal tag | data lint |
| F-HOME-5 | ≥ 1 visible home change (flag-driven) per return for the first three returns | data check over flag → change table |
| F-HOME-6 | RILL ≤ 1 non-story line per boarding; no exact repeat within 3 boardings | EditMode + telemetry |
| F-FH-1 | Every first-hour beat has an intended intensity (1–5); every ≥ 4 is followed by a 30–90 s valley; no two 5s within 8 min | data lint over beat table |
| F-FH-2 | Each first-hour verb has authored intro/develop/twist/mastery beats | data lint over verb map |
| F-FH-3 | No mandatory text panel; no unskippable non-interactive sequence > 20 s in the first hour [HYP] | content scan |
| F-FH-4 | Session summary file contains the beat timestamps, idle gaps and doff context fields and nothing outside the closed list | EditMode + audit |
| F-FH-5 | Natural stopping points (saves) occur only after a success state | data lint over save triggers |

# 4. Prioritised recommendations (feed the Top 30 in 06)

1. **Adopt the first-hour release gate (§2.5 G)** with onboarding completion to `FH_FIRST_ZIPTIDE` as
   the headline metric. Evidence H31, H37; cost none.
2. **Add beat timestamps, idle gaps and doff context to `SessionSummary`** (§2.5 E). Evidence H31, H59;
   cost tiny; respects privacy rails.
3. **Comfort battery: pre/post SSQ (unweighted) + spoken FMS at beat boundaries**, judged by change.
   Evidence H47–H52.
4. **Playtest cadence: rounds of 5–6 strangers, RITE on data-only fixes, 10–12 per A/B.** H34–H36.
5. **Intrigue question in every session** (name a mystery you can't explain). H37.
6. **The safety contract for the Scrapper interior** (HOME-2, F-HOME-1). H15, H16.
7. **Homecoming ritual** (HOME-1). H6.
8. **Ship's voice: sound bed + earned layers** (HOME-6). H9, H10, H14.
9. **Permanence: one object, one place; nothing placed is ever lost** (HOME-8, F-HOME-3). H5, H19, H25.
10. **Ship's log plates** (HOME-3). H20.
11. **RILL home behaviour: cradle, silent routines, ≤ 1 remark per boarding** (HOME-10). H11, H22, H23.
12. **Gifts from people + two-of-three souvenir rule** (HOME-4, HOME-5). H3, H4, H5.
13. **Found-music player, instrumental, labelled** (HOME-7). H8.
14. **Pacing rules: valleys after peaks, end on success** (F-FH-1, F-FH-5). H41, H42.
15. **Verb cadence map** (introduce/develop/twist/master per verb; vary, don't repeat). H43–H45.

# 5. Integration notes

**For GPT (Unity integration and gameplay).** HOME-1 sockets and lever; HOME-2 as a Forge static check;
HOME-3 counters view; HOME-8 kinematic sockets and lost-and-found re-grant; HOME-10 RILL cradle and
per-boarding cap; `SessionSummary` fields in §2.5 E (reviewed closed list); F-FH-1/2/5 lints over beat,
verb and save data; dev-panel entry for observer FMS numbers. No new persistence path: everything
extends `PlayerProfile` flags, `WorldState`, `FirstHourDirector` and `RillLineAuthor`.

**For Claude (environment and character art).** Warm interior lighting vs cool exterior through the
porthole (HOME-2/9); airlock threshold light change; RILL's cradle and idle-routine poses; log plates in
three materials (tin, brass, engraved) on one atlas; the hook rack, manifest lever and lost-and-found
crate; one NPC gift prop per chapter that looks handmade and odd; music player and cassette props;
porthole vista cards per world with before/after repair variants.

---

# SOURCES

Read status: **full** = read in full or the relevant full text; **part** = read partly; **abs** =
abstract, summary page or search snippet only; **2nd** = known through a secondary page (stated).

| ID | Title | Author / studio | Year | URL | Class | Read |
|---|---|---|---|---|---|---|
| H1 | Place attachment (summary of Scannell & Gifford, "Defining place attachment: A tripartite organizing framework", J. Env. Psych. 30(1):1–10) | Wikipedia summarising Scannell & Gifford | 2010 (paper) | https://en.wikipedia.org/wiki/Place_attachment | [STUDY] | 2nd |
| H2 | The Bases of Bonding (PhD dissertation) | Leila Scannell, Univ. of Victoria | 2013 | https://dspace.library.uvic.ca/server/api/core/bitstreams/4a0dd6b3-2a1f-412f-acb7-ede92b023072/content | [STUDY] | part |
| H3 | "I wouldn't choose that key ring; it's not me": A Design Study of Cherished Possessions and the Self (OzCHI, DOI 10.1145/3010915.3010923) | Daniel Orth, Elise van den Hoven | year not on page (c. 2016) | https://opus.lib.uts.edu.au/bitstream/10453/68891/1/I%20wouldn%27t%20choose%20that%20key%20ring%3b%20it%27s%20not%20me%20-%20A%20Design%20Study%20of%20Cherished%20Possessions%20and%20the%20Self%20Symplectic.pdf | [STUDY] | full |
| H4 | The Meaning of Things: Domestic Symbols and the Self (author page; figures via H3) | Mihaly Csikszentmihalyi, Eugene Rochberg-Halton | 1981 | https://academicweb.nd.edu/~ehalton/meaningt.htm | [STUDY] | abs / 2nd |
| H5 | Possessions and the Extended Self (J. Consumer Research 15(2):139–168) | Russell W. Belk | 1988 | https://www.researchgate.net/profile/Russell-Belk/publication/24098554_Possessions_as_the_Extended_Self/links/0fcfd50d80f7a55b47000000/Possessions-as-the-Extended-Self.pdf | [STUDY] | part |
| H6 | Rituals Enhance Consumption (Psychological Science) | Kathleen Vohs, Yajin Wang, Francesca Gino, Michael Norton | 2013 | https://carlsonschool.umn.edu/sites/carlsonschool.umn.edu/files/2026-01/vohs-et-al-2013-rituals-enhance-consumption.pdf | [STUDY] | full |
| H7 | The sociality of personal and collective nostalgia (Eur. Rev. Soc. Psych. 30(1):123–173) | Constantine Sedikides, Tim Wildschut | 2019 | https://www.southampton.ac.uk/~crsi/Sedikides%20&%20Wildschut,%202019,%20ERSP.pdf | [STUDY] | part |
| H8 | Music-evoked nostalgia: affect, memory, and personality (Emotion) | Frederick Barrett, Kevin Grimm, Richard Robins, Tim Wildschut, Constantine Sedikides, Petr Janata | 2010 | https://www.southampton.ac.uk/~crsi/Barrett,%20grimm,%20Robins,%20Wildschut,%20Sedikides,%20&%20Janata,%202010,%20Emotion.pdf | [STUDY] | full |
| H9 | Mere-exposure effect (summary of Bornstein 1989, Psych. Bulletin 106(2):265–289) | Wikipedia summarising Bornstein | 1989 (paper) | https://en.wikipedia.org/wiki/Mere-exposure_effect | [STUDY] | 2nd |
| H10 | Meta-analysis of repeated exposure and liking (inverted U), APA 2017 | Montoya et al. (authors not shown on page) | 2017 | https://www.pubmed.gov/28263645/ | [STUDY] | abs |
| H11 | Where Everybody Knows Your (Screen) Name: Online Games as "Third Places" (JCMC 11(4)) | Constance Steinkuehler, Dmitri Williams | 2006 | https://academic.oup.com/jcmc/article/11/4/885/4617703 | [STUDY] | part |
| H12 | Investigating Psychological Ownership in a Shared AR Space | Dongyun Han, Donghoon Kim, Kangsoo Kim, Isaac Cho | 2023 | https://ar5iv.labs.arxiv.org/html/2308.13953 | [STUDY] | full |
| H13 | Effects of gender and personality on experience of small living spaces (Frontiers in VR) | Seo-Young Lee, So-Yeon Yoon | 2022 | https://frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2022.958829/pdf | [STUDY] | full |
| H14 | The Effect of Soundscape on Sense of Place for Residential Historical and Cultural Areas (Buildings 14(5):1394) | Z. Chen, M. Jin, Y. Zuo, P. Ding, X. Shi | 2024 | https://mdpi.com/2075-5309/14/5/1394 | [STUDY] | part |
| H15 | Designing for Coziness (Project Horseshoe group report) | Tanya X. Short, Daniel Cook, Chelsea Howe and others, Kitfox Games | n.d. | https://medium.com/kitfox-games/designing-for-coziness-d33d2519a59e | [DEV] | full |
| H16 | Too Afraid to Go Deeper: Pervasive Dread in Subnautica (Game Studies 24(4)) | Monica Evans | 2024 | https://gamestudies.org/2404/articles/evans | [STUDY] | part |
| H17 | Subnautica 2 designer on shelter and base building | PC Gamer, quoting Anthony Gallegos | n.d. | https://www.pcgamer.com/au/games/survival-crafting/everyones-little-monkey-brains-like-shelter-and-food-subnautica-2-designer-says-primal-instinct-is-the-reason-were-so-drawn-to-smashing-blocks-of-wood-into-weapons/ | [PRESS] | full |
| H18 | How Private Rooms Work (Death Stranding) | Joe Juba, Game Informer | 2019 | https://www.gameinformer.com/preview/2019/09/14/how-private-rooms-work | [PRESS] | full |
| H19 | Introducing Dormizones | Digital Extremes | n.d. | https://www.warframe.com/news/introducing-dormizones | [FACT-DOC] | full |
| H20 | An Update on Captaincy and Milestones | Rare (Shelley Preston) | n.d. | https://www.seaofthieves.com/news/milestones-update | [FACT-DOC]/[DEV] | full |
| H21 | Sea of Thieves retrospective: Life at Sea | Game Informer, quoting Mike Chapman | 2024 | https://www.gameinformer.com/feature/2024/04/29/sea-of-thieves-retrospective-life-at-sea | [PRESS] | part |
| H22 | There's no space like home: the allure of the video game spaceship hub | Wireframe, quoting Graeme Timmins (Gearbox), Scott Hafner (Obsidian) | n.d. | https://wireframe.raspberrypi.com/articles/theres-no-space-like-home-the-allure-of-the-video-game-spaceship-hub | [PRESS] | full |
| H23 | Mass Effect's Normandy is far more than a space-age touring car | Edge staff, GamesRadar | 2015 | https://www.gamesradar.com/mass-effects-normandy-far-more-space-age-touring-car/ | [PRESS] | full |
| H24 | Outer Wilds developers talk camping, space exploration | Sportskeeda, quoting Alex Beachum, Loan Verneau | n.d. | https://www.sportskeeda.com/esports/news-this-tin-can-hurtling-space-outer-wilds-developers-talk-camping-space-exploration-making-breaking-things | [PRESS] | full |
| H25 | Into the Radius VR: storage outside the backpack (Steam discussion) | Steam community players | 2021 | https://steamcommunity.com/app/1012790/discussions/0/4403925145416248507 | player forum (anecdotal) | full |
| H26 | 'Into the Radius' for Quest 2 Review | Scott Hayden, Road to VR | 2022 | https://roadtovr.com/into-the-radius-quest-2-review/ | [PRESS] | full |
| H27 | Firewatch Game Narrative Review (GDC 2021) | Patrick Butler | 2021 | https://media.gdcvault.com/GDC+2021/Patrick+Butler_GNR+final+draft.pdf | analysis | part |
| H28 | Steam Refunds | Valve | current | https://store.steampowered.com/steam_refunds | [FACT-DOC] | full |
| H29 | Refunds for apps and games purchased on Meta Horizon Store | Meta | current | https://www.meta.com/help/quest/articles/orders-and-purchases/returns/refunds-for-games-apps/ | [FACT-DOC] | full |
| H30 | GameAnalytics: Mobile and PC Game Benchmarks in 2026 | GameDev Reports summarising GameAnalytics | 2026 | https://gamedevreports.substack.com/p/gameanalytics-mobile-and-pc-game | [PRESS] (vendor data) | full |
| H31 | Build Faster, Earn More: The Lean Developer's Guide to Engagement and Retention on Meta Quest | Meta | n.d. | https://developers.meta.com/horizon/blog/build-faster-earn-more-developers-guide-to-engagement-and-retention-meta-quest/ | [FACT-DOC]/[DEV] | full |
| H32 | Growth Insights from APAC: Mid-core VR Games That Players Want to Return To | Meta | n.d. | https://developers.meta.com/vr/blog/growth-insights-series-apac-mid-core-VR-games-players-return-to/ | [FACT-DOC] | full |
| H33 | Metrics benchmarks (developer dashboard) | Meta | current | https://developers.meta.com/vr/resources/publish-metrics-benchmarks/ | [FACT-DOC] | full |
| H34 | Why You Only Need to Test with 5 Users | Jakob Nielsen, NN/g | 2000 | https://nngroup.com/articles/why-you-only-need-to-test-with-5-users/ | [DEV] (practitioner) | full |
| H35 | How To Specify the Participant Group Size for Usability Studies (J. Usability Studies 5(1)); includes Faulkner 2003 figures | Ritch Macefield | 2009 | https://uxpajournal.org/wp-content/uploads/sites/7/pdf/JUS_Macefield_Nov2009.pdf | [STUDY] | full |
| H36 | The Rapid Iterative Test and Evaluation Method (RITE) | Michael Medlock, Dennis Wixon, Mark Terrano, Ramon Romero, Bill Fulton (Microsoft) | year not on page (c. 2002) | https://jpattonassociates.com/wp-content/uploads/2015/04/rite_method.pdf | [STUDY]/[DEV] | full |
| H37 | The First Hour Experience: How the Initial Play can Engage (or Lose) New Players (CHI PLAY) | Gifford Cheung, Thomas Zimmermann, Nachiappan Nagappan | 2014 | https://microsoft.com/en-us/research/wp-content/uploads/2016/02/First20Hour20-20CHIPlay20201420-20preprint2.pdf | [STUDY] | full |
| H38 | The Impact of Tutorials on Games of Varying Complexity (CHI) | Erik Andersen, Eleanor O'Rourke, Yun-En Liu, Rich Snider, Jeff Lowdermilk, David Truong, Seth Cooper, Zoran Popović | 2012 | https://grail.cs.washington.edu/projects/game-abtesting/chi2012/chi2012.pdf | [STUDY] | full |
| H39 | The effects of context-sensitive tutorials in virtual reality games (CHI PLAY, pp. 367–375) | authors not shown on the record opened | 2017 | https://research-portal.uu.nl/en/publications/the-effects-of-context-sensitive-tutorials-in-virtual-reality-gam/ | [STUDY] | abs |
| H40 | Impact of Tutorial Modes with Different Time Flow Rates in Virtual Reality Games (PACM CGIT 7(1)) | Boyuan Chen, Xinan Yan, Xuning Hu, Dominic Kao, Hai-Ning Liang | 2024 | https://people.csail.mit.edu/dkao/pdf/I3D_2024_VR_Game_Tutorial.pdf | [STUDY] | full |
| H41 | Peak-End Effects on Player Experience in Casual Games (CHI) | Carl Gutwin, Christianne Rooke, Andy Cockburn, Regan Mandryk, Benjamin Lafreniere | 2016 | https://www.cs.mcgill.ca/~jeromew/data/COMP766/CHI2016/p5608-gutwin.pdf | [STUDY] | full |
| H42 | The AI Systems of Left 4 Dead | Michael Booth, Valve | 2009 | https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf | [DEV] | full |
| H43 | Half-Minute Halo: An Interview with Jaime Griesemer | Engadget (Joystiq), quoting Jaime Griesemer | 2011 | https://www.engadget.com/2011-07-14-half-minute-halo-an-interview-with-jaime-griesemer.html | [PRESS quoting DEV] | full |
| H44 | Super Mario 3D Land director shares level design inspirations | Nintendo Life, quoting Koichi Hayashida (from a Gamasutra interview) | 2012 | https://www.nintendolife.com/news/2012/04/super_mario_3d_land_director_shares_level_design_inspirations | [PRESS quoting DEV] | full |
| H45 | A behind-the-scenes look at the best mission in Titanfall 2 | Vice (Waypoint), quoting Jake Keating | n.d. | https://www.vice.com/en/article/a-behind-the-scenes-look-at-the-best-mission-in-titanfall-2 | [PRESS quoting DEV] | full |
| H46 | Talking Titanfall 2 with Respawn's Mackey McCandlish | TheSixthAxis | 2016 | https://www.thesixthaxis.com/2016/08/17/talking-titanfall-2-with-respawns-mackey-mccandlish/ | [PRESS quoting DEV] | full |
| H47 | Validating an efficient method to quantify motion sickness (Human Factors) | Behrang Keshavarz, Heiko Hecht | 2011 | https://www.pubmed.gov/21901938/ | [STUDY] | abs |
| H48 | Suitability and Comparison of Questionnaires Assessing VR-Induced Symptoms and Effects (Sensors 21(4):1185) | Andrej Somrak, Matevž Pogačnik, Jože Guna | 2021 | https://pmc.ncbi.nlm.nih.gov/articles/PMC7915458/ | [STUDY] | part |
| H49 | Arguing in Favor of Revising the SSQ Factor Structure for VR (Frontiers in Psychiatry 12:739742) | Stéphane Bouchard et al. | 2021 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8604025/ | [STUDY] | part |
| H50 | On the Usage of the Simulator Sickness Questionnaire for Virtual Reality Research | Pauline Bimberg, Tim Weissker, Alexander Kulik | 2020 | https://cgvr.cs.uni-bremen.de/teaching/vr_literatur/On%20the%20Usage%20of%20the%20Simulator%20Sickness%20Questionnaire%20for%20Virtual%20Reality%20Research%20-%20Bimberg,%20Weissker,%20Kulik,%202020.pdf | [STUDY] | full |
| H51 | The simulator sickness questionnaire, and the erroneous zero baseline assumption (Frontiers in VR 3:945800) | Poppy Brown, Pieter Spronck, Wendy Powell | 2022 | https://www.frontiersin.org/articles/10.3389/frvir.2022.945800 | [STUDY] | part |
| H52 | Factors Associated With Virtual Reality Sickness in Head-Mounted Displays: A Systematic Review and Meta-Analysis (Front. Hum. Neurosci.) | Dimitrios Saredakis et al. | 2020 | https://pmc.ncbi.nlm.nih.gov/articles/PMC7145389 | [STUDY] | part |
| H53 | Using Presence Questionnaires in Virtual Reality (CHI) | Valentin Schwind, Pascal Knierim, Nico Haas, Niels Henze | 2019 | https://www.rz.unibw-muenchen.de/usable-security-and-privacy/publikationen/pdf/schwind2019chi.pdf | [STUDY] | full |
| H54 | When Do We Feel Present in a Virtual Reality? Towards Sensitivity and User Acceptance of Presence Questionnaires (CHI '25) | Annalisa Degenhard, Ali Askari, Michael Rietzler, Enrico Rukzio | 2025 | https://arxiv.org/pdf/2504.10162 | [STUDY] | part |
| H55 | An Investigation of the Test-Retest Reliability of the miniPXI (PACM HCI CHI PLAY) | Aqeel Haider, Günter Wallner, Kathrin Gerling, Vero Vanden Abeele | 2024 | https://arxiv.org/html/2407.19516v1 | [STUDY] | part |
| H56 | Development and validation of the Player Experience Inventory (IJHCS 135:102370) | Vero Vanden Abeele, Katta Spiel, Lennart Nacke, Daniel Johnson, Kathrin Gerling | 2020 | https://lirias.kuleuven.be/retrieve/580761 | [STUDY] | full |
| H57 | Systematic Review and Validation of the Game Experience Questionnaire (GEQ) (CHI PLAY '18, pp. 257–270) | Effie Law, Florian Brühlmann, Elisa Mekler | 2018 | https://irf.fhnw.ch/entities/publication/aa7c48d2-a7cf-453b-8a96-9170498c1b90 | [STUDY] | title/metadata only |
| H58 | Using the Think Aloud Protocol in an Immersive Virtual Reality Evaluation of a Virtual Twin (SUI '22) | Xuesong Zhang, Adalberto Simeone | 2022 | https://aria.cs.kuleuven.be/papers/Zhang_SUI22.pdf | [STUDY] | full |
| H59 | Halo 3: How Microsoft Labs Invented a New Science of Play (Wired 15.09; read on a mirror) | Clive Thompson | 2007 | https://wirednews.pages.dev/2007/08/ff-halo-2 | [PRESS quoting DEV] | full (mirror) |
| H60 | That's Entertainment – Halo 3: the theory and practice of a research-design partnership (ACM Interactions 15(1)) | Dennis Wixon, Randy Pagulayan | c. 2008 (vol. 15) | https://www.microsoft.com/en-us/research/?p=588787 | [STUDY]/[DEV] | abs (metadata only) |

Prior sources referenced by ID only (not re-researched): `living_world/SOURCES.md` O6, O9, O43, O54;
`aaa_production/sources/SOURCES_L.md` L1, L3, L4, L9–L14.
