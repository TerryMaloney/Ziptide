# 01 · The illusion of life

**Research section 1.** How exceptional games make places feel inhabited and operational, what is
real simulation and what is staged, and what players notice, ignore, or catch out.

Citations are IDs in `SOURCES.md` (N = NPCs and living world, G = graphics, E = storytelling, sound
and reaction, O = openings and production). Labels on each claim:
**[FACT-DOC]** documentation · **[DEV]** developer testimony · **[STUDY]** experiment or measurement ·
**[PRESS]** journalism or analysis · **[REC]** this document's recommendation for ZIPTIDE.

---

## 1. The one-paragraph answer

Every game that feels alive, from Assassin's Creed to Saints & Sinners on Quest, keeps only a handful
of characters "real" and fakes the rest. Assassin's Creed Unity drew 10,000 people with 40 full AIs
[N5, DEV]; Origins only fully updates people within 80 m [N9, DEV]; Saints & Sinners caps Quest at 8–10
active characters [N44, DEV]. What sells life is not population. It is (1) things that **move with
purpose**, (2) a few people who **notice you** briefly and keep their distance, (3) **sound** from far
more people than you can see, and (4) a world that **changes because of what you did**. Players
forgive missing simulation they never watch [N41, DEV]; they do not forgive repeated lines [N42, PRESS],
things vanishing when they glance back [N36, PRESS], or people frozen in an endless loop [N17, DEV].

---

## 2. Game-by-game techniques (what was real, what was staged)

| Game | What it did | Real or staged | Evidence |
|---|---|---|---|
| **Half-Life: Alyx** | Rations face-to-face human contact; Russell is mostly a voice, the closest companion a non-human Vortigaunt; presence comes from interaction density (20–30 physics objects a room), not population | Staged presence, real interaction | N28, N29, O3 [DEV] |
| **Red Dead Redemption 2** | Real per-NPC days (work, bar, sleep), a greet/antagonise verb on the aim button, the gang remembering trouble you caused | Real, at enormous authoring cost ("peds have 80-page scripts") | N31–N34 [DEV, PRESS] |
| **GTA V** | Pedestrian archetypes and per-archetype reaction lines are the likely structure | Unconfirmed by Rockstar: illustration only | N35 [PRESS, speculative] |
| **Cyberpunk 2077** | Crowds and cars deleted when unobserved, including where players glance back | Staged, and caught out publicly | N36, N37 [PRESS, DEV] |
| **Oblivion / Skyrim** | Radiant AI gave NPCs real goals, then was toned down because it broke quests; Skyrim switched to ~30 watched player actions that spawn small reactions | Real goals, then curbed; event-driven reactions | N38–N41 [DEV] |
| **Dishonored** | "Less characters but each one a little deeper", rooms and notes that show who lives there; a hidden "mastermind" assigns guard roles | Mostly staged roles over simple agents | N26, N27 [DEV] |
| **Alien: Isolation** | A director that knows where you are steers an alien that must find you with its own senses; a menace gauge gives rest; search paths deliberately double back | Honest agent plus a staging layer | N25 [PRESS analysis] |
| **The Last of Us Part II** | Enemies with names who call to and mourn each other; a "vague knowledge" awareness state | Cheap data and lines that personalise a group | N43 [DEV, PRESS] |
| **Lone Echo** | One deeply animated companion who holds your gaze and reacts to your hands | Real, one character | N46 [PRESS], O26 [DEV] |
| **Saints & Sinners (Quest)** | 8–10 active characters on screen on Quest, a bigger off-screen pool processed by importance, always spawning out of view | Staged scale over a small real core | N44, G72 [DEV] |
| **Hitman** | Crowd agents on a tiny state machine that can be promoted to full AI; player actions emit radius-and-angle "behaviour zones"; precomputed panic routes; group "situations" with roles; deliberately delayed reactions | Mostly staged, promotable | N22–N24 [DEV, PRESS] |
| **Assassin's Creed Unity / Origins** | AI level of detail; swapping low and high detail people unnoticed; "crowd stations" (small staged incidents); Origins' virtual / bulk / real states | Real near you, staged beyond | N5–N9 [DEV] |
| **Kingdom Come: Deliverance II** | ~2,400 NPCs with routines that continue far away; routines change after crime; every feature must be supported everywhere ("only two NPCs own a horse") | Real, with a heavy support cost | N19–N21 [DEV] |
| **Spider-Man 1/2** | Street "vignettes" and random crimes; distant voices from recorded walla, switching to solo lines as you approach | Staged audio scale | N50, N51 [DEV] |
| **F.E.A.R.** | Three-state agents plus a planner; squad barks chosen after the squad decides, which reads as communication; lines that imply systems that don't exist | Staged, famously | N15 [DEV] |
| **The Sims** | Objects advertise which needs they satisfy; people pick the best offer | Real, and the root of "workstation" design | N16 [DEV] |
| **Metro Exodus, Star Wars Outlaws, Red Matter 2, Breath of the Wild (NPC schedules)** | No developer evidence on NPC or crowd technique was found in this pass | Not claimed here | N "not verified" list |

**Pattern across all of them [REC, from N5, N9, N19, N44]:** simulation is spent where the player can
see it. A small game should not simulate anything the player cannot observe.

---

## 3. What players notice, ignore, and catch out

### Noticed (evidence)
- **Faces, heads and upper bodies** get the first glances [N4, STUDY]. Duplicated *appearance* is spotted
  far more easily than duplicated *motion* [N3, STUDY]. Nearness makes both clones and people more
  noticeable [N3, N12, STUDY].
- **Personal space is real in VR.** People keep more distance from virtual humans than from similar
  objects, more again when the character makes eye contact, and move furthest when a character
  invades their space [N10, N11, STUDY]. Arousal rose as characters approached, and plain human-sized
  cylinders triggered the same response as humanoids [N12, STUDY].
- **Gaze has to mean something.** Gaze timed to the conversation "significantly outperforms" random
  gaze; random gaze was no better than no avatar at all [N14, STUDY].
- **Gestures steer where VR players look** [N47, DEV].
- **In VR nearly everyone inspects the vent and looks under the desk**, unlike flat games where 75–80% of
  players ran past [O2, DEV]. Detail at hand and head height is seen by almost everyone.

### Ignored or forgiven
- Repeated *motion* across differently dressed bodies [N3, STUDY]; colour variation only on head and
  torso is as good as full-body variation [N4, STUDY].
- Simulation nobody watches. Bethesda found Skyrim's smoother Radiant AI was *less* noticed than
  Oblivion's glitchy one [N41, DEV].

### Caught out (immersion breakers with evidence)
| Breaker | Evidence |
|---|---|
| The same line again ("arrow in the knee") | N42 [PRESS] |
| Things vanishing when you glance back | N36 [PRESS] |
| Someone "fixing a wagon forever" | N17 [DEV] |
| Long passive scenes: VR players fidget, walk into and put their heads inside characters | N29, O1 [DEV] |
| Human close-ups that expose animation flaws (Valve limits time near humans) | N28 [DEV] |
| Look-at that "only works within fairly narrow limits" | N47 [DEV] |
| Popping in and out of view (Saints & Sinners spawns only off-screen) | N44 [DEV] |
| Physics bugs such as falling through floors are "far more jarring" in VR | O39 [DEV] |
| Characters that react to one thing are expected to react to everything ("an affordance nightmare") | O77 [DEV] |

T-posing, clipping and visible schedule teleports were not found as documented complaints in this
pass; they are obvious risks but not cited here.

---

## 4. The ten techniques that create the illusion, ranked for ZIPTIDE

Ranked by presence per unit of cost on a standalone Quest 3S, for a solo developer. [REC, built on
the cited evidence.]

| # | Technique | Why it works | Cost | Evidence |
|---|---|---|---|---|
| 1 | **Things that move with purpose**: cargo cranes, skiffs, sweeper drones, lift cages, laundry lines, on loops with stops | Motion is the strongest "alive" signal; machines have no faces to get wrong | Very low (position as a function of time) | N44, existing `CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §2.8 |
| 2 | **Contextual barks with anti-repeat memory** | Lines imply a world and systems you never built | Low (a table and a small matcher) | N1, N2, N15, N42 |
| 3 | **Ambient sound from more people than you see**: walla, hails across canals, radio chatter, PA | Audio scale at near-zero CPU | Very low | N51, E33 |
| 4 | **A brief look, then look away** | Being noticed is most of presence; staring backfires | Low (head IK on visible people only) | N10, N11, N14, N47, N48 |
| 5 | **Personal space**: people keep and adjust distance, turn a shoulder, step aside | VR users react bodily to it | Low (steering) | N10, N12, N13 |
| 6 | **Workstations** that a few people move between | "Working" reads as a functioning city | Low–medium | N16, N17, N9 |
| 7 | **Variety on hoods, masks and shoulders**, shared bodies and motion | Exactly where eyes land first | Low (tint and accessories) | N3, N4 |
| 8 | **One event broadcast** (alarm, fight, toxic surge, relay restored) with roles: flee, shelter, watch, cheer | One system makes the whole cast react together | Low–medium | N24 |
| 9 | **Simulation level of detail and off-screen spawning** | Spend cycles only where seen; never pop | Low | N5, N9, N18, N44, N52 |
| 10 | **Memory of the player**: helped, threatened, seen before | "The world sees the player" | Low (flags read by the bark table) | N1, N31, N40 |

Lower value per cost for ZIPTIDE now: full daily schedules (N20, N41) and runtime generative AI
(see `02_SCALABLE_NPC_INTELLIGENCE.md` §7).

---

## 5. What this means for Toxic City specifically

Toxic City already has the best possible fiction for a small cast. The Tideborn are canal salvagers
whose streets are toxic; the honest citizens are indoors or up-tier, the streets belong to machines,
dock workers and the desperate (`CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.2). Respirators and hoods hide
the face, which is the most expensive and most-watched part of a human [N4]. Valve leaned on the same
idea with a non-human companion [N28].

**The Toxic City recipe [REC]:**
1. **Machines first.** A crane at the quay that actually swings cargo; a sweeper drone on Market Row;
   one tide skiff on Canal One; a lift cage on a tower face. Each has a loop with stops and one sound.
2. **One hero person: the Dockmaster.** Posted at the booth, looks up when you arrive, looks back down
   at his ledger, says one line that knows what you just did.
3. **Four to six workers on stations**, each with two or three stations they reserve and move between
   (crane console, net rack, skiff mooring, pump valve, ration stall), never one endless loop.
4. **Distant silhouettes** on far walkways and barges, the Forge V LS-4 "ambient society" lanes that
   never come within reach (`FORGE_V_LIVING_STAGE.md` §5).
5. **Sound fills the rest:** canal hails, stall haggling, a PA reading berth numbers, laughter from
   behind a shutter.
6. **The relay changes all of it** (`06_THE_WORLD_REACTS.md`).

**Acceptance test [REC, matching the streetscape doc's own §7]:** stand still on Dispatch plaza for
30 seconds with your hands down. Count things that move with purpose (target: at least three in any
view), count voices you can hear but not see (at least two), and note whether anyone noticed you
(exactly one glance, not a stare).
