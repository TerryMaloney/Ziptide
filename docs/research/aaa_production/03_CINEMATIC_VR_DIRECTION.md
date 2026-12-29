# 03 · Cinematic VR direction: drama without taking the camera

**Research 3 of Pilot 61.** How a VR game stages reveals, dread, wonder, humour and scale while the
player keeps their head, their feet and their hands; what to do when they miss it; twenty original
playable moments for Toxic City, the Dry Cistern and the ship; and a data shape that extends Forge V
instead of competing with it.

Sources: `sources/SOURCES_C.md` (C-numbers) plus PR #131 IDs (O, N, E) from
`docs/research/living_world/SOURCES.md`.
Labels: **[FACT-DOC]** official docs · **[DEV]** developer testimony · **[STUDY]** academic or
measured · **[PRESS]** journalism or analysis · **[INF]** inference by this research ·
**[REC]** recommendation. Every timing below is a [REC] starting point for a headset test, not a
measured value.

**What this document does not redo.** PR #131 already designed the relay restoration cascade
(`living_world/06` §4), the first ten minutes on the ship (`living_world/07` §3), the Toxic City
sound map and the five-layer startup (`living_world/05` §3, §5), the environmental-story list
(`living_world/04` §4) and the NPC cast (`living_world/02` §3). This document references those and
designs around them. It does not change the first-hour order in `FIRST_HOUR_DIRECTORS_CUT.md` §5.

---

## 0. The rules this work must fit (Terry-approved)

| Rule | Where | What it means for every moment below |
|---|---|---|
| **The freedom contract** | `FORGE_V_LIVING_STAGE.md` §0.4 | Nothing rotates the head, takes locomotion, teleports, or gates input for drama. A moment the player walks away from degrades gracefully (finish, dissolve, or persist static); no soft-lock. |
| **One closed grammar** | Forge V §3 (LS-2) | Every moment is one of `reveal · arrival · collapse · emergence · procession · signal · departure · aftermath`, ≤6 actors, ≤2 VFX systems, ≤1 active staged event + ≤2 ambient loops per world. No bespoke event MonoBehaviours. |
| **Staging owns only how change reads** | Forge V §0.6, §8 | Story flags, saves, creature AI, travel and `RILLCompanion` logic stay with their owners. The `StageDirector` plays actors it owns and **never live creatures**. |
| **RILL blocking** | Forge V §4 (LS-3) | `perch`, `orbit` (1.2–2.5 m, never inside 0.6 m, never behind the head), `lead`, `witness`. Look-at through the Creature-V2 channel. |
| **Awe Nodes** | Constitution, "Awe Node contract"; Forge IV §5 CP-5, §7 | Spatial opportunity, never a forced camera; declares anchor, safe look cone, near/mid/far/celestial layers, scale reference, audio, exit condition; hero spend releases afterwards. |
| **Depth** | Constitution Law 5 and "Prospect Depth Rubric" | Signature reveals score 8/9 with items 1–5 mandatory (near occluder, midground parallax, far anchor, embedded celestial, ground connection). |
| **Silence is authored** | Constitution Law 8; Forge IV §9 | Not every moment needs music, particles or a line. |
| **Light hierarchy and ceilings** | Constitution Law 6, "Existing hard ceilings", "Cinematic light standard" | One directional key, ≤2 no-shadow hero points that release, ≤6 VFX systems × ≤64 particles, brief reveal transparency ≤35% of view. |
| **Stable frame rate is quality** | Constitution Law 2 | A moment that drops frames is broken. (Frame target: see §7, open decision 1.) |
| **Music** | Brief rule 7; `living_world/05` §1 | Instrumental only, no choir, hums or wordless singing. Every music line below names **Terry-made** or **agent-made placeholder**. |
| **Tone** | `STORY_BIBLE_V2.md` §11 | All-ages, non-lethal, no corpses; wonder first, melancholy under, humour through RILL. |

---

## 1. Principles, with evidence

Each principle states the evidence first, then what ZIPTIDE does with it.

### P1. Players will miss things. Design for a share of them missing, not for the ideal player.
- About half of observers busy counting passes failed to see a person in a gorilla suit who was
  visible for nine seconds [STUDY, C7]. In a 360° study, motion alone left 2 of 7 viewers who never
  saw the target [STUDY, C1]. EVE: Valkyrie's huge carrier-laser finale was often missed because
  players looked elsewhere [DEV, O49].
- Brillhart: attention in VR is a set of "solid bets", never a certainty [DEV, C8].
- **[INF]** Any event carried on one channel only, during a task, will be missed by a large share of
  players. **[REC]** Every story-bearing moment gets two channels (sound plus sight) and a recovery
  plan (§3). Moments that carry canon information must be recoverable; pure spectacle may be missable.

### P2. Never take the head. Diegetic guidance works and costs less presence.
- Forced rotation had the lowest user experience and significantly more disorientation of eight
  guidance methods, while not being more accurate [STUDY, C5]. A diegetic firefly was rated more
  helpful than forced rotation, which may reduce presence [STUDY, C4 via C2/C3]. Diegetic cues give
  high presence; forced methods guarantee the view but can break the experience [STUDY, C2].
- Meta: users suffer less when they can predict camera movement; avoid "unnatural camera movements"
  [FACT-DOC, E59, O53].
- Sanzaru on Godscale: "We can't control when the players will use it", so every part of the arena
  had to look good from any view [DEV, C25]. **[INF]** The same holds for every staged moment: there
  is no "camera side" to hide.
- **[REC]** This matches the freedom contract (Forge V §0.4). No ZIPTIDE moment uses forced rotation,
  fade-to-look, or input lock, even "just once".

### P3. Sound turns the head; sight confirms the target.
- Audio plus visual cues brought all 7 viewers to the target within about 7 s; audio reaches viewers
  wherever they face [STUDY, C1]. Objects whose sound started produced attention hotspots the moment
  the sound began [STUDY, C3]. Lost used a bird's loud wing-flap to pull attention [DEV, C15].
- But generic HRTFs cause front-back and up-down confusion [STUDY, C10], and spatial audio is hard to
  follow in cluttered mixes [STUDY, C2]. Meta: design sounds in distinct frequency ranges because
  overlap tires listeners [FACT-DOC, E40].
- Valve kept the climax goal sound loud, directional, repeating and variably occluded so players
  always knew where the goal was [DEV, E26]. Alien: Isolation tied vent sounds to the alien's real
  position because random placement felt wrong [DEV, E27].
- **[REC]** The lead cue for any moment is a sound that starts at the event's location, in a band
  that is otherwise quiet at that moment, followed within about a second by something that moves or
  changes there (to resolve front-back confusion). Duck the bed under the cue; do not raise the cue
  above comfort (E40: loud sounds can cause discomfort).

### P4. Motion is the strongest visual lever; static light is the weakest.
- Object-to-follow was the best guidance on an HMD (median 4.0 of 5) [STUDY, C5]; viewers mostly
  follow moving objects, even off-screen [STUDY, C2]; a drifting feather was followed by most
  [STUDY, C3]. A static light drew no cluster and a high flickering lamp was named by nobody [STUDY,
  C3]. A peripheral flicker moved the eyes faster in the first 500 ms than an arrow, but some viewers
  missed it and some found it uncomfortable [STUDY, C6].
- **[REC]** Use something that travels toward the event (a skiff, a drone, a bird, a wave of light,
  RILL) rather than a light that sits there. Light *changes* help only when they move (a wave
  spreading), never as flicker. Lights are for wayfinding at rest (E25: lights at hall ends), motion is
  for "look now".

### P5. Characters' gaze and words carry attention, and being noticed creates presence.
- Viewers mostly follow a character's gaze out of frame [STUDY, C2]; 4 of 7 viewers turned on a
  character's spoken reference [STUDY, C1]. Being addressed by actors raised immersion ratings sharply
  (94% rating 4–5 versus 47%) [STUDY, C1]. An early Henry never looked at the viewer; the final one
  glances at them so they are not alone [DEV, C17; PRESS, C18]. Liv meets the player's eyes [PRESS,
  N46]. Inferred, turn-taking gaze beats random gaze [STUDY, N14].
- Close inspection is a risk: Valve limits time with close characters and found the non-human
  Vortigaunt "extra great" because flaws show less [DEV, N28]; Lone Echo "gambles" on Liv holding up
  when players "walk around that head and scrutinise" [DEV, C19].
- **[REC]** NPCs and RILL look at the event a beat before it happens (anticipation), then back at the
  player once it lands (acknowledgement). Keep hero faces at 2–4 m in staged moments; RILL, a drone
  with a lens, is the safest close actor ZIPTIDE has (cf. Vortigaunt, N28). Players bond with a small,
  simple companion without close facial performance: Moss testers encouraged Quill, tried to high-five
  and pet her, though her body was kept simple for budget [DEV, C20].

### P6. Show the bomb. Anticipation beats surprise in VR.
- Hitchcock: an unannounced bomb buys "fifteen seconds of surprise"; showing it first buys "fifteen
  minutes of suspense" [PRESS, C30]. Bordwell notes the idea is older than Hitchcock and that mystery
  endings are an exception [PRESS, C30].
- BioShock's level designer: lead the player to the problem before the solution [DEV, E24].
- **[INF]** A head that is free to wander is a head that can be warned. A cue that arrives before the
  event gives the player time to turn, which is the only reliable way to make them see the event
  itself. **[REC]** Each moment has a *lead* phase (2–8 s) whose only job is to turn heads: a sound,
  an NPC's glance, a light wave, RILL going still.

### P7. Dread is not knowing, at a distance, with release.
- "Horror, in large part, is about not knowing"; predictability "destroys the fear"; the alien did not
  need to be on screen the whole time [DEV, C28]. Tension needs "ebb and flow" and a "seesaw" of relief
  [DEV, C29]. Valve kept early threats at a distance or behind barriers and avoided enemies from behind
  on the "track" [DEV, N28]; Jeff's tension came from making players enter its space [DEV, C11]; too
  many deaths numbed players [DEV, C11].
- In VR, fear can overshoot: Capcom eased the tension curve after RE7 was called "too scary to play"
  [DEV, C27]; horror is subjective, and RE7 VR emphasised the central field of view to avoid
  overwhelming players [DEV, C26].
- Meta: LCD headsets cannot show dark levels below 13 of 255 in 8-bit sRGB [FACT-DOC, C34].
- **[REC]** ZIPTIDE dread is all-ages unease: a threat seen at distance or through a barrier, heard
  before seen, never behind the player, never a jump scare, always followed by release. Darkness is
  authored above the panel's dark floor so the eye reads shapes, not black crush.

### P8. Scale needs vastness, a reveal and a familiar yardstick, and VR stereo stops working far away.
- Awe in VR rose with vastness plus an unexpected reveal on a path; mountains were strongest; an
  Earth-from-space view lowered physical presence [STUDY, E57].
- Stereo depth sensitivity falls with distance (metres for trees, kilometres for mountains), so far
  scale comes from monocular cues: parallax, occlusion, relative size, lighting [FACT-DOC, C34].
- "Our brains were quick to accept scale" [DEV, C24]; EVE: Valkyrie scaled its world 1.5× because fast
  flight shrinks scale [DEV, O49]; "Large objects feel impressive, like a spaceship hovering in a room"
  [FACT-DOC, O53].
- Lowering virtual eye height made the same distances look longer [STUDY, C9]. **[INF]** ZIPTIDE must
  not change eye height (that is camera control), but it can put the player physically low (a skiff
  at the waterline, a cistern floor) or high (a zipline, an overlook) through level design.
- **[REC]** Every scale reveal has a near frame, a moving midground for parallax, a far mass with
  reduced contrast, and one object whose real size the player knows (a crane, a skiff, a person, their
  own ship). This is the Constitution's depth rubric; it is not optional for reveals.

### P9. Keep scenes short, interactive and interruptible. Long monologues fail in VR.
- Alyx's ~35 minutes of choreographed intro scenes made VR testers fidget and were cut [DEV, O1].
  Arkham Shadow's first-person monologues felt "painfully slow"; scenes mixed with interaction worked
  better [PRESS, C22]. Lost "just keeps on going" if you look away [PRESS, C16]; presence itself
  distracts ("no one is listening") [DEV, C15].
- Firewatch's conversations grew from "an interrupt heavy bark system" [DEV, C31]; lines should stay out
  of gameplay's way or become it [DEV, O22]. Explanation "bogged down" Episode Two and was cut [DEV,
  C13]. Portal: "Funny dialog is funny once" [DEV, O10].
- Mass Effect's slow elevators: banter was added, and a developer later regretted that they "trapped
  the player in a room and force fed it" [DEV, C33].
- **[REC]** No ZIPTIDE moment runs longer than about 45 s of authored timeline (Forge V's own example
  caps an arrival at 45 s). Lines are one breath long and can be cut off by the player walking away.

### P10. Let the player watch what they cannot change, rather than inviting futile input.
- Episode Two replaced a catch-Alyx scene where testers mashed use with one where the player watches
  helplessly; it was "far more effective" [DEV, C13].
- **[INF]** In VR the freedom contract means the player is never *made* helpless, but the lesson still
  holds: if the player cannot affect an event, do not put a grabbable handle on it. **[REC]** Staged
  actors are either clearly interactable (and then fully reactive) or clearly out of reach (across
  water, behind glass, far below).

### P11. Comedy in VR needs distance and timing; proximity turns it sad or threatening.
- Unseld: "If someone falls on their face right next to you, it's not funny" [DEV, C17]. Owlchemy
  anticipates absurd player actions and rewards them [DEV, O46]; characters sit at the edge of the
  play space so players opt in [DEV, O44].
- **[REC]** Pratfalls happen at 3–6 m. Close humour is verbal (RILL's log) or a reaction to what *the
  player* did. Humour never punctures a canon mystery beat; it lands just after one (bible §5: a joke,
  a real moment, a joke).

### P12. Leave questions open. Explanation shrinks wonder.
- Edith Finch is deliberately not built around a solved-mystery payoff [DEV, C32]; Levine: immerse
  players in "the WTF of it" [DEV, O15]; Naughty Dog: "exposition-y storytelling just gets in the way"
  [DEV, O18]. Valve planned Alyx's ending to leave questions open [DEV, N28].
- **[REC]** Mystery moments show a fact and withhold its meaning. RILL may notice; nobody explains.

### P13. People remember the peak and the end.
- Remembered experience tracks the peak and the ending [STUDY, E58]; the transfer to games is
  inference (as PR #131 noted).
- **[REC]** Each world has one designated peak moment and one designed ending beat. Small moments
  between them should be cheap and many, not big and few.

---

## 2. The attention toolkit

Levers ranked by how reliably they turn a head, for ZIPTIDE's use. "Reliability" summarises the
evidence; none of it was measured on Quest 3S with ZIPTIDE content, so §6 gives the test.

| Lever | What it is in ZIPTIDE | Reliability evidence | Best for | Limits and comfort | Cost [INF] |
|---|---|---|---|---|---|
| **Sound onset at the event** | A sound starts where the event will happen (a crane groan, a horn, a drip) | Audio + visual: 7/7 within ~7 s [C1]; sound-start hotspots [C3]; Valve goal sound [E26] | Off-screen events; "look over there" | Front-back confusion with generic HRTF [C10]: pair with motion. Cluttered mixes hide it [C2]. No loud stingers [E40]. | Low: one emitter |
| **Moving object toward the event** | Skiff, drone, bird, light wave, RILL flying off | Best HMD method [C5]; followed even off-screen [C2]; feather followed [C3] | Leading the eye across 30–120° | Large objects crossing the view can cause vection [INF from O52: "world pulling" is a vection trigger]; keep them slow and partial | Low–Med: spline actor |
| **NPC gaze and pointing** | Worker looks up; Dockmaster nods toward the mast | Gaze followed [C2]; spoken reference 4/7 [C1]; motion + wave 6/7 [C1] | Social scenes; telling the player "this matters" | Needs the NPC itself to be in view first | Low if NPC exists (look-at channel) |
| **Voice reference** | RILL or an NPC names a direction or object | 4/7 turned on a spoken reference [C1] | Backup cue, missed-event recovery | Exposition risk [C13, O18]; one breath only | Low |
| **Light that travels** | A wave of lamps, a beam sweeping | Not tested directly; moving light cone produced hotspots [C3] | Restoration, reveals | ≤3 flashes/s, ramps ≥0.3 s [E62; living_world/06 §5] | Low: emissive params |
| **Static light / colour** | A lit doorway, an amber lantern | Static light drew no cluster [C3]; works for wayfinding at rest [E25, C13] | Where to go next, not "look now" | Must sit above dark floor [C34] | Very low |
| **Peripheral flicker** | Blinking lamp at view edge | Faster first glance but missed by some, uncomfortable for some [C6] | Avoid for drama | Photosensitivity [E62, E63] | Low but risky |
| **Framing by architecture** | Doorways, rails, bridges, canal gaps | Lights at hall ends, widening paths pull [E25]; critical elements in line of sight [C34]; Awe Node look cone (Constitution) | Reveals; making the "right" view the natural one | Never blocks routes (Awe Node pass criteria) | Free if planned early; costly later |
| **Gating by doors, lifts, vehicles** | A lift ride, a hatch, the zipline, the skiff | Jeff elevator a highlight [C11]; HL2 drop-downs force progress [C13]; NPCs as doors [E64] | Guaranteeing presence at a place and time | Must not trap: Mass Effect regret [C33]; freedom contract | Med: geometry + logic |
| **Look-trigger** | Event waits until the player faces it (with timeout) | Engine pattern exists [C14]; no study | Making sure the start is seen | Timeout required (never wait forever); facing ≠ seeing through walls [C14] | Low |
| **Haptics** | Controller rumble from a direction | Listed as a sense in the taxonomy [C2]; no reliability data found | Confirming, not directing | Not directional on Quest controllers [INF] | Very low |
| **Forced rotation, fade-to-look, input lock** | — | Lowest UX, more disorientation [C5]; less presence [C4] | **Never** (Forge V §0.4) | Banned | — |

**Order of operations for "look now" [REC]:** (1) sound onset at the event, in a quiet band; (2) within
≤1 s, something moves there or an NPC/RILL turns toward it; (3) only if the player is still facing away
after ~3 s, a voice reference; (4) the event itself starts on a look-trigger with a 4–6 s timeout;
(5) whatever they still miss is recovered (§3).

---

## 3. Missed-event recovery

Assume a share of players will miss any given moment (P1). Recovery is designed with the moment, not
patched later.

| Pattern | What it is | Forge V mapping | Use when | Example in §4 |
|---|---|---|---|---|
| **Hold** | The event waits for a look (look-trigger) with a timeout, then runs anyway | `trigger.lookTarget` + `lookTimeout_s` (new field, §5) | The start must be seen; the event is short | TC-04, DC-04 |
| **Re-stage** | A shorter version plays again later at a likelier spot | `repeat: once_per_state` with a second trigger, or a second event id | Spectacle with no canon content | SP-03 |
| **Echo** | The event leaves a sound or motion that continues after it, pointing back at it | Audio tail on the actor; ambient loop handoff | The event is brief but its location matters | DC-01, TC-03 |
| **Aftermath** | The event's results stay visible: something moved, opened, lit, broke | Forge V `aftermath` kind; `persist_static` converting to dressing; LS-6 mark | The event changes the world | TC-08, DC-05 |
| **NPC retell** | Someone mentions it afterwards, once, in a bark | Response-system fact (living_world/02; N1/N2), not the StageDirector | Social events; humour | TC-02, TC-04 |
| **RILL retell** | RILL logs it in one dry line, only if the player missed it | `RILLCompanion` owner reads a `missed` flag the director sets | Canon-adjacent beats | SP-02, DC-04 |
| **Loop** | The event becomes an ambient loop that recurs | `ambient_loop`, ≤2 per world | Living-world texture | SP-05 |

**Rules [REC]:**
1. **Canon-carrying moments must be recoverable through aftermath or a second channel.** A player who
   missed it must still be able to find the fact (DC-04's glyph match leaves the plate warm and
   scannable).
2. **Never re-stage a mystery identically.** A second showing turns wonder into a cutscene loop. Use
   echo or aftermath instead.
3. **Retell at most once, and only if missed.** The director knows whether the player's view cone
   held the event (§5 `seenTest`). A player who saw it gets no retell; RILL never narrates what they
   just watched (Portal: funny once, O10; Henry's narration criticised, C18).
4. **No penalty for missing.** Nothing is lost forever except optional spectacle.
5. **Walking away is a valid choice.** Interrupt behaviour follows Forge V §3 (`dissolve`,
   `complete_fast`, `persist_static`); the world never waits on the player to finish watching.
6. **Log every outcome** so tests can measure the miss rate (§5, §6).

---

## 4. Twenty playable cinematic moments

Template for every moment:
**Goal** emotional target · **Trigger** exact gameplay condition · **Beats** timing in seconds from
trigger · **Composition** where the player likely is and what frames it · **Audio** cues (music always
labelled) · **Freedom** what the player can do · **Recovery** if missed · **Build** Forge V kind, world
state, data fields, log tag · **Canon** what it must not reveal · **Comfort** risks and rules.

Common to all [REC]: light ramps ≥0.3 s; no flashes above 3 per second (E62); any line has a caption
twin (`living_world/06` §5); hero lights ≤2 and released at end; VFX ≤2 systems per event; RILL in
LS-3 blocking only. Lines in quotes are **original draft direction**; final wording belongs to the
story lane (`RillLineAuthor` data).

### 4.1 Toxic City (W001), eight moments

Placement uses `LEVEL1_SPATIAL_SCRIPT.md` §3 (city frame). None of these touches the relay cascade
(`living_world/06` §4); TC-08 sits after it.

---

#### TC-01 · First Breath on the Quay
- **Goal:** arrival wonder; "where am I?" answered in one look (E4, O50).
- **Trigger:** player's head passes the ship's ramp threshold at Berth Six for the first time
  (`flag: w001_first_arrival` unset; region `berth_six_ramp`).
- **Beats:** 0 s: ramp hydraulics settle with a hiss; fog bed is at full density. 1–2 s: a skiff horn
  sounds from Canal One, east, low and long. 2–8 s: the green fog band over the canal thins (fog
  density eased down ~30% over 6 s, act delta, not a cut); the Leaning Tower's upper half resolves
  north. 4 s: a tied-up skiff's crew member, 30 m east, coils a rope and glances at the ship. 8–14 s:
  a cargo pod on the quay crane sways once in the wind; gulls-equivalent (canal flyers, P3 cards)
  cross the tower. 14 s: settle; fog stays at the thinner arrival value for this visit.
- **Composition:** player at the top of the ramp, ~2 m above the quay. Near frame: the ramp's side
  struts and the ship's own hull plate. Midground: quay crates, crane, the skiff. Far: Leaning Tower
  (90 m) and the skyline ring with the banded giant partly behind haze. Scale reference: the crane
  and the worker. This is W001's "arrival" Awe Node (Constitution W001 proof standard).
- **Audio:** helmet/suit breath close; quay bed; the horn as lead cue (east, then the eye travels north
  with the fog). Music: none for the first 14 s (Law 8). Optional arrival stem after settle:
  **Terry-made** (agent-made placeholder allowed, labelled).
- **Freedom:** walk down the ramp at once; nothing waits. The toy beat (taser on the barrel) is 12 m
  away and stays reachable.
- **Recovery:** aftermath: the thinner fog stays; the tower remains the city's north. If the player
  turned back into the ship, the horn repeats once at 20 s (re-stage, no canon content).
- **Build:** Forge V `arrival`; actors: skiff crew (P2 worker), crane pod, flyer lane (LS-4 lane, not
  an actor); act delta on fog (LS-5 clamps); `aweNode: w001_arrival_quay`; `interrupt: complete_fast`;
  `repeat: once`. Log `ZIPTIDE: MOMENT id=tc01_first_breath phase=peak seen=1`.
- **Canon:** shows the city and the giant only; no glyph close-ups, no relay reveal (the mast's red
  strobe may be visible, unexplained).
- **Comfort:** fog thinning is slow; no player motion; the ramp height is real geometry, not an eye-
  height change (C9 caution).

---

#### TC-02 · "Yours?"
- **Goal:** humour plus first human contact; the city has people who notice you.
- **Trigger:** the dummy drone from the toy beat (`LEVEL1_SPATIAL_SCRIPT.md` §3, 8 m past the taser)
  is knocked into Canal One by any means (stun, shove, thrown), **or** the player stuns it 3 times.
- **Beats:** 0 s: splash; the drone fizzes in the green water. 1–3 s: a Tideborn dock worker 6 m away
  stops working, looks at the water, then at the player (gaze lead). 3–9 s: the worker fetches a boat
  hook, fishes the dripping drone out with effort, walks it over, sets it on the quay 2 m from the
  player. 9–11 s: the worker says one dry line (e.g. *"Yours? It floats better than the last one."*),
  walks back. 12 s: RILL, perched: *"Incident log: one. Not ours, technically."*
- **Composition:** quay edge; worker approaches to ~2 m (C1: 2 m is close but brief), stops outside
  the comfort bubble, never between player and ship.
- **Audio:** splash and fizz at the canal (sound lead); worker's footsteps louder for presence (C26);
  no music.
- **Freedom:** the player can walk off; the worker still returns the drone to the quay.
- **Recovery:** if the player left, the drone is found on the quay later with a tag tied to it
  (aftermath); the worker's bark is held as a fact and used once on next approach (NPC retell).
- **Build:** this is a reaction, so the worker is an NPC-system actor (`living_world/02` hero/worker
  tier) running a response rule; the StageDirector supplies only the hook and drone props as a
  `signal` kind if a staged path is needed. `repeat: once`. Log `ZIPTIDE: MOMENT id=tc02_yours
  phase=return seen=0|1`.
- **Canon:** no lore; the worker is Tideborn (bible §6).
- **Comfort:** the approaching NPC slows from 1.2 m/s to 0.5 m/s inside 4 m and stops at ~2 m
  (N10: people keep more distance from approaching agents).

---

#### TC-03 · Shadow over the Skiff
- **Goal:** traversal joy and scale; the city keeps living below you.
- **Trigger:** player is on the Canal One zipline and passes 40% of the 40 m run (~2.5 s into ~6 s).
- **Beats:** −4 s (on mounting): a skiff's motor starts under the bridge to the west (sound lead).
  0 s: the skiff noses out under the line, 6 m below, crossing at a right angle. 0.5–2 s: the player's
  shadow (or the zipline trolley's shadow; key light permitting) slides across the skiff's tarp;
  the pilot looks up and raises a hand. 2–4 s: skiff wake spreads; foam line catches the light.
  After: the skiff continues to the skiff dock at (16, 0, −48) and ties up.
- **Composition:** player looks down and ahead (zipline riders look at the landing); the skiff
  enters the lower-forward cone, not behind. Near: the cable and trolley in hand. Mid: skiff and water.
  Far: Dispatch plaza.
- **Audio:** motor rising from below; wave slap; no music (the zip's own whine is the music here).
- **Freedom:** the player controls the zip (canon locomotion); can let go at either end; nothing
  slows or speeds the ride.
- **Recovery:** echo: the skiff ties up below the landing, and its pilot is there with a one-line wave
  bark when the player passes. No re-stage.
- **Build:** `procession` with 1 actor (skiff, P2) on spline `path_canal_one_cross`, timed off the
  zipline's normalised progress (read-only from the traversal owner); `interrupt: complete_fast`;
  `repeat: once_per_state` (ambient skiff lane takes over afterwards). Log
  `ZIPTIDE: MOMENT id=tc03_shadow phase=cross seen=…`.
- **Canon:** none.
- **Comfort:** the skiff moves at ~4 m/s, below and perpendicular, so it fills little of the view
  and cannot read as the player moving (vection risk is low). Never time anything to the zip's
  fastest section that asks the player to look sideways.

---

#### TC-04 · Shutters on Market Row
- **Goal:** dread through anticipation; the city knows something you don't.
- **Trigger:** `relay_dark` state, contract step 2 active, player enters Market Row's south mouth
  (region `market_row_entry`), feral drones D1/D2 not yet disabled.
- **Beats:** 0 s: the street is half-open; two stall keepers talking. 1 s: far up the row (40 m), a
  sharp mechanical whine and a scrape (the drones' patrol sound, at their real position, E27).
  2–6 s: stall keepers stop mid-sentence, look up the row (gaze lead), then pull their shutters down
  one by one, the rolls travelling *away* from the player toward the sound (motion lead). 6–9 s: the
  row is shuttered and quiet; one shutter at 10 m stops 20 cm short and a pair of eyes watch the
  player from under it. 9 s+: the drones' lights appear at the far end (the encounter starts on the
  combat owner's terms).
- **Composition:** a 6 m street is a natural frame; the shutter wave is a moving line pointing up the
  row. The player is at the mouth, threat at 40 m in front (N28: never from behind).
- **Audio:** walla drops out stall by stall; the drone whine sits in a band free of the market bed;
  threat pulse stem may enter at 6 s: **Terry-made** (agent-made placeholder allowed, labelled).
- **Freedom:** the player can back out, take another route, or charge in; combat is owned by the
  drone/combat lane.
- **Recovery:** hold: the shutter wave starts on a look-trigger at the row (FOV ~60°, 1 s), timeout
  5 s, then runs anyway. Aftermath: shutters stay down until the drones are disabled, then the eyes-
  under-the-shutter keeper reopens and gives one bark (NPC retell; ties to `living_world/02` memory).
- **Build:** `procession` (shutter actors are dressing with an animated state, 4–6 actors, under the
  ≤6 cap); `trigger: {flag: contract_step_2, region: market_row_entry, lookTarget: market_row_far}`;
  `interrupt: persist_static` (shutters stay down, convert to state); world state `relay_dark` only.
  Log `ZIPTIDE: MOMENT id=tc04_shutters phase=lead|peak lookWaited_s=…`.
- **Canon:** drones' origin and their blank sender field stay unexplained (`living_world/06` §3).
- **Comfort:** no jump scare; threat at distance; no strobe (drone lights pulse ≤2 Hz).

---

#### TC-05 · The Molt
- **Goal:** wonder edged with dread; teach *look before you commit* by watching first.
- **Trigger:** player reaches the colonnade's observation rail (`LEVEL1_SPATIAL_SCRIPT.md` §3, ~15 m
  from the Husk-Molter's zone) before having stunned the creature.
- **Beats:** 0 s: near-silence (the colonnade's sound map, `living_world/05` §3). 1–3 s: a dry crackle
  from among the columns; three old husks are visible at their three ages (passport §2;
  `living_world/04` item 25). 3–10 s: an observation actor (a staged Husk-Molter, not the live one)
  crawls into a shaft of light, stops, ridge rises; its body splits along the back and it steps out of
  its own grey shell, which stays standing, still. 10–14 s: the fresh animal turns its amber eye toward
  the rail, holds 1 s, and skitters into the dark. 14 s+: the grey husk stands where it was.
- **Composition:** the rail is the near frame; columns give parallax; the shaft of light (a fake pool
  plus a no-shadow hero point, released at 14 s) isolates the stage at 12–15 m. RILL: `witness`
  (still, looking where the player looks).
- **Audio:** crackle as lead; molt as a layered dry tearing (no gore sounds); then silence. No music.
  RILL, after: *"So the one standing still is the empty one. Remember that."* (one breath; teaches the
  counter without a tutorial panel).
- **Freedom:** the player may stun the staged actor; if they do, it molts early and flees (same
  outcome, faster). They may leave.
- **Recovery:** aftermath: the fresh husk stays as dressing (fourth age); the lesson is re-taught by
  the live encounter anyway (passport §1). RILL's line only plays if the player watched (seen test).
- **Build:** Forge V `emergence`. **Seam:** the StageDirector may not play the live creature (Forge V
  §8), so the observation actor is a separate owned instance that despawns at 14 s; the ecology lane
  must agree that the live Husk-Molter is not active inside the colonnade until the moment ends (named
  claim required). `lights: {hero_points: 1}`; `vfx: [dust_puff]`. Log `ZIPTIDE: MOMENT
  id=tc05_molt phase=shed seen=…`.
- **Canon:** passport states are canon; no new biology.
- **Comfort:** creature at 12–15 m, never approaches the rail; tell windows per passport §4.

---

#### TC-06 · Hold Still
- **Goal:** silence and mystery; someone in this city listens to the relay.
- **Trigger:** `relay_dark`; player within 8 m of the Choir listener's chair by the relay-yard fence
  (`living_world/04` item 30) while the listener is present.
- **Beats:** 0 s: the listener sits with headphones, pencil moving. 1 s: they notice the player, raise
  one finger without looking (gesture). 2–6 s: they lift one headphone cup off and hold it toward the
  player at arm's length; from the cup, a faint, dry crackle with a rhythm that drops one beat (the
  relay's buzz with its missing beat, `living_world/06` §3 "Soundscape"). The city bed ducks by 6 dB.
  6–8 s: the listener writes one line in the notebook and circles it. 8 s: headphone back on; the
  bed returns. Nothing is said.
- **Composition:** the fence and relay mast above as the frame; listener at ~2.5 m, seated (lower than
  the player, less imposing).
- **Audio:** this is the moment's whole point: a ducked bed, one tiny source, then return (Law 8).
  No music. No dialogue.
- **Freedom:** walk away at any point; the listener goes back to writing.
- **Recovery:** aftermath: the notebook's circled line is visible (untranslated) if the player looks
  over the listener's shoulder later; after the cascade, the chair is empty and the notebook gone
  (`living_world/06` §3, "New discoveries"). No retell; this is optional.
- **Build:** `signal` kind; actor: listener (NPC system owns idle; staged gesture is a one-shot
  animation request), prop: headphone cup emitter; audio snapshot duck via the existing audio owner
  (Forge IV CP-8, no second music system). `repeat: once`. Log `ZIPTIDE: MOMENT id=tc06_hold_still
  phase=listen seen=…`.
- **Canon:** the notebook stays untranslated; the crackle is not explained; nobody names the Choir's
  belief (bible §6: they don't know what they worship).
- **Comfort:** the held cup stays ~0.8 m from the player's head, above the 0.5 m sustained-focus floor
  (C34). Ducking is gentle; no sudden loud return.

---

#### TC-07 · The Postcard
- **Goal:** scale and contrast; the whole city seen from outside, small and alive.
- **Trigger:** the expedition drive (`LEVEL1_SPATIAL_SCRIPT.md` §3b): the vehicle crosses 120 m past
  the sea-wall breach ramp onto the tidal flats, first time.
- **Beats:** 0 s: the wall's shadow ends; open mud, low sun. 2 s: behind and to the side, the city's
  PA horn sounds (distant, delayed). 3–10 s: a flock of canal flyers lifts off the flats ahead and
  wheels around the vehicle's left side toward the city, drawing the eye left and back (motion lead
  toward the view, without asking the player to turn fully behind). 10–20 s: the whole ring city sits
  on the horizon: Leaning Tower, relay mast's strobe, Berth Six's floodlights, haze between. The banded
  giant sits low beyond it. 20 s+: flyers settle on wreck ribs ahead.
- **Composition:** the vehicle's frame and windscreen pillars are the near occluder; wreck ribs give
  midground parallax as you drive; the city is the far anchor at 300–600 m; the giant is the embedded
  celestial. Scale references: the crane silhouettes and your own ship's lights in the city.
- **Audio:** vehicle bed; wind over the flats; the city reduced to one distant horn and a faint
  machinery pulse (audio distance, rubric item 8). Music: optional sparse exploration stem, **Terry-
  made** (agent-made placeholder allowed, labelled).
- **Freedom:** the player drives where they like; stopping to look is the reward. Nothing slows the
  vehicle.
- **Recovery:** the view persists for the whole drive and the return trip; the flock is a re-stageable
  ambient lane (LS-4) with no canon content.
- **Build:** `departure` kind (the player leaving the city frames the city) with a flyer flock actor
  group (P3 cards, ≤12 agents per LS-4 rules); Awe Node `w001_postcard_flats` purpose `crest`.
  `repeat: once_per_state`. Log `ZIPTIDE: MOMENT id=tc07_postcard phase=flock seen=…`.
- **Canon:** none beyond the visible city; the survey-skiff site's half B is canon and untouched.
- **Comfort:** the flock moves slower than the vehicle and occupies the side view only briefly; no
  scripted vehicle motion; comfort vignette rules belong to `VehicleSafetyRuntime`.

---

#### TC-08 · First Rain after the Lights
- **Goal:** emotional contrast and aftermath; the restored city breathes.
- **Trigger:** world state `relay_restored`, ≥90 s after the cascade's settle beat, player outdoors
  (not in the relay yard, not on the zipline). Plays at most once.
- **Beats:** 0 s: a cooler wind gust through Canal One (sound lead from the canal). 2–30 s: the act
  crossfades to a light spore-fall (Forge V LS-5 transition 30 s); lantern halos soften; wetness mask
  rises at ≤0.15 per minute (LS-5 clamp). 10 s: two workers under an awning hold out their palms; one
  laughs. 20 s: a vendor pulls a tarp over a now-open stall (the stall that was shuttered in TC-04).
  30 s+: the act holds; the city keeps working in it.
- **Composition:** wherever the player is outdoors; the best frame is Dispatch plaza with the three
  landmarks (relay mast now amber, Leaning Tower, Berth Six). No single look cone required.
- **Audio:** rain-on-tarp and canal patter layers; walla warms; music: the city's resolution/return
  stem at low level, **Terry-made** (agent-made placeholder allowed, labelled); no stinger.
- **Freedom:** full; this is weather.
- **Recovery:** aftermath by nature: the act persists for the visit and is saved (LS-5).
- **Build:** LS-5 act `w001_spore_fall`, not a staged event; the two worker reactions are ambient
  society barks (`living_world/02`). Log `ZIPTIDE: ACT world=W001 act=spore_fall t=…` (existing
  Forge V tag).
- **Canon:** no new information; it must not out-peak the cascade or the first Ziptide (Director's Cut
  §5: the gate is the hour's peak). Keep it soft.
- **Comfort:** precipitation within F3.5 caps; no lightning (Forge V §6 bans full-screen flashes);
  transparent coverage ≤20% sustained.

---

### 4.2 Dry Cistern (W002, Cinder), six moments

Canon order: arrival by the first Ziptide into the flooded gallery, the pump hall 40 m ahead lit by
one shaft of surface light (`LEVEL1_SPATIAL_SCRIPT.md` §4); rebuild → defend → grow → understand
(`FIRST_HOUR_DIRECTORS_CUT.md` §4). These moments sit inside that order.

---

#### DC-01 · The Late Drip
- **Goal:** scale through sound; how big is the dark?
- **Trigger:** 6 s after the ebb settles at arrival and the player has taken their first step (locomotion
  input or ≥0.5 m head translation), first visit.
- **Beats:** 0 s: the gallery is silent except the last grains settling (gate canon's restore grace note,
  `ZIPTIDE_GATE_VISUAL_DESIGN.md` §1b). 1 s: a single drop detaches from the cistern roof inside the
  shaft of surface light, visible as a falling glint. 1–3.8 s: it falls (~40 m, about 2.8 s of free
  fall). ~3.8 s: it lands in the pump-hall pool with a small, clear plip, and the hall answers with a
  long, layered tail (the reverb tells the size). 5–12 s: a second, then a third drop, irregular.
  These become the hall's ambient loop.
- **Composition:** the player faces the pump hall (arrival orientation from the ship's position);
  the light shaft is the only light (canon wayfinding: walk to the light). Near frame: the gallery
  arch; far: the hall wall lit by the shaft.
- **Audio:** the drop's *delay* is the scale cue: the eye sees the fall and the ear waits for the
  landing. Long tail reverb zone for the hall. No music for at least 60 s (Law 8; CP-8 silence rules).
- **Freedom:** full; walk to the light or explore the gallery.
- **Recovery:** echo: drops continue as an ambient loop with randomised timing (E31-style fragments,
  `living_world/05`); the scale cue reaches anyone who listens later.
- **Build:** `signal` kind for the first drop (1 VFX: single droplet + splash ring), then hand-off to
  an `ambient_loop`. `repeat: once`. Log `ZIPTIDE: MOMENT id=dc01_late_drip phase=land seen=…`.
- **Canon:** none.
- **Comfort:** the drop is tiny; silence is not empty (Constitution audio proof: "quiet-scene test");
  keep a faint suit/breath layer so silence does not read as broken audio.

---

#### DC-02 · Eyeshine
- **Goal:** dread, then relief; the dark is inhabited.
- **Trigger:** player first sweeps the headlamp (or scanner light) across the nest cavern's mouth
  (light cone intersects volume `nest_mouth` for ≥0.3 s), before the swarm is awake.
- **Beats:** 0 s: dozens of small eye-points reflect in the headlamp, low on the far wall (12–18 m).
  0.4 s: they blink out in a ripple from the centre outward (motion that travels). 1–3 s: a dry
  skitter that moves *away* from the player across the cavern (sound tied to real position, E27).
  3 s+: silence; one pair of eyes stays lit for 2 more seconds, then goes.
- **Composition:** the cavern mouth frames it; the headlamp is the player's own spotlight, so the reveal
  is under their control (they choose where to look; the eyes only exist where they look).
- **Audio:** skitter as a low-mid layer; a short low pulse as the eyes vanish; threat stem not yet.
- **Freedom:** total; the player owns the light. Shining back reveals only empty wall (aftermath).
- **Recovery:** if the player never sweeps the mouth, nothing is lost; the swarm wake in DC-03 carries
  the threat. Optional, missable by design.
- **Build:** `reveal` kind with one actor group (eye-point decals on a P2 card, no AI); look-trigger is
  the headlamp cone, not the head. `repeat: once`. **Seam:** this is not the live swarm (Forge V §8);
  the ecology lane keeps the swarm dormant until the pump restarts. Log `ZIPTIDE: MOMENT id=dc02_eyeshine
  phase=reveal`.
- **Canon:** swarm per W002 README §10; non-lethal; no corpses.
- **Comfort:** eyes at 12–18 m, below eye level, moving away; no rush toward the player; points are
  small (no large bright area).

---

#### DC-03 · Water Finds Its Voice
- **Goal:** triumph turning to unease (emotional contrast in one breath).
- **Trigger:** the pump restart job step completes (story owner sets `w002_pump_restarted`).
- **Beats:** 0 s: clunk; a deep pump stroke. 2–10 s: water climbs the dry channel from the pump toward
  the hall, a bright foam front moving along the floor (motion lead along the room). 6 s: the hall's
  reverb shortens as water fills the low channel (the acoustic space visibly and audibly changes).
  10 s: the pump settles into a steady two-beat rhythm (the "low pump-thrum that returns", W002 README
  §13). 12–14 s: under the rhythm, the swarm's skitter begins in three places at once, from the nest
  side only (in front of the player, never behind). 14 s: RILL rises from perch to orbit and turns
  toward the nest. Combat starts on the combat owner's terms (canon defend wave).
- **Composition:** player at the pump controls; the water front runs away from them along the
  channel, pulling the eye toward the hall, which is also where the swarm emerges. One gaze line
  carries both the triumph and the threat.
- **Audio:** the pump stroke as the downbeat; music: the restart may get a short resolution phrase that
  breaks off when the skitter starts, **Terry-made** (agent-made placeholder allowed, labelled). The
  break-off is the point: the score stops, the world keeps going.
- **Freedom:** full; the defend wave is the combat lane's.
- **Recovery:** aftermath: water stays in the channel for the rest of the visit and returns; the pump
  rhythm is the world's new bed.
- **Build:** `emergence` (water front as an animated material/vertex actor; swarm skitter emitters
  only; the live swarm belongs to the ecology/combat lane, Forge V §8). World state `w002_dry` →
  `w002_flowing` via LS-1. Log `ZIPTIDE: MOMENT id=dc03_water_voice phase=front|skitter`.
- **Canon:** "the pumps were never for water" (flooded digger rig log) stays unexplained.
- **Comfort:** the water front moves along the floor at walking pace, not toward the player; the swarm
  telegraphs from in front (N28, O32 "keep action in front of the player").

---

#### DC-04 · The Same Edge
- **Goal:** mystery, held quietly (the hour's third data point; Director's Cut §2.6).
- **Trigger:** player scans the pump-control glyph-plate (canon object) with the wrist scanner.
- **Beats:** 0 s: the scan line passes over the plate as with any scan. 0.5 s: the scanner's overlay
  draws the plate's outline, then pauses. 1–3 s: beside it, the scanner draws a second outline from its
  own memory: the key's fracture face, the same shape. The two outlines slide together and match.
  3 s: the plate's glyph grooves warm faintly (emissive ramp 0.6 s, not a flash). 3–6 s: RILL goes
  still (`witness`), lens on the plate, and says nothing. 6 s: Cal (optional bark; Cal speaks in canon,
  and Valve found a speaking protagonist helps players feel part of a scene [DEV, C12]): *"Huh."*
  8 s+: the scanner returns to normal.
- **Composition:** close object at 0.6–0.8 m in the player's hands' space; RILL at ~1.5 m to the side,
  looking at the plate, not the player. No wide shot: this moment is small on purpose.
- **Audio:** scanner ticks; when outlines match, all ambience ducks 4 dB for 2 s and a single low tone
  (non-musical, the coupler family) sounds once. No music.
- **Freedom:** the player can stop scanning mid-way; the overlay completes on the next scan.
- **Recovery:** hold: the overlay only advances while the scanner is on the plate (look-trigger is the
  scan beam). Aftermath: the plate's grooves stay faintly warm for the session; a later scan shows the
  match instantly. RILL retell (once, only if the player never completed the scan before leaving the
  hall): *"That plate. It had our edge on it."*
- **Build:** `reveal` kind; actor: scanner overlay (UI owner draws it; staging supplies timing only,
  per CP-9 cross-lane rule); prop emissive. Log `ZIPTIDE: MOMENT id=dc04_same_edge phase=match
  completed=…`.
- **Canon:** **must not** say what the key is, who cut it, or why the plate matches. No Architect
  name, no Foundry, no Cal-identity hint beyond the canon "it knew you" thread (Director's Cut §2.4).
- **Comfort:** overlay sits at ≥0.5 m (C34); warmth is a slow ramp.

---

#### DC-05 · The Swarm Leaves Like Smoke
- **Goal:** release and wonder after the defend wave (C29: tension needs release).
- **Trigger:** the defend wave ends (combat owner reports `w002_wave_cleared`), player alive and the
  machine intact (always true in non-lethal canon; if the machine was damaged, still plays).
- **Beats:** 0 s: the last stunned swarmers twitch awake (owned by ecology lane) and the live swarm
  despawns as they crawl into wall cracks. 1–4 s: from those cracks, a staged P3 "smoke" of distant
  swarmers streams up the shaft wall toward the surface light: a dark ribbon that thins as it rises.
  4–10 s: the ribbon passes through the shaft of light and turns briefly gold, then is gone. 10 s:
  silence; the pump rhythm returns to the front of the mix.
- **Composition:** the shaft of light is the frame; the player looks up 30–50° (the eye follows the
  ribbon, C5 object-to-follow). Scale: the ribbon against 40 m of wall.
- **Audio:** skitter fading upward (pan and filter with height); a soft air movement; no music, or the
  cistern's discovery stem entering after 10 s, **Terry-made** (agent-made placeholder allowed,
  labelled).
- **Freedom:** full; salvage sweep is available at once (canon).
- **Recovery:** echo: a few stragglers repeat the climb over the next minute; optional, no canon.
- **Build:** `departure` kind; actor: one P3 ribbon (particle strip or animated card, 1 VFX system).
  Seam with ecology lane on despawn timing. Log `ZIPTIDE: MOMENT id=dc05_smoke phase=rise seen=…`.
- **Canon:** swarm goes home; it is not killed.
- **Comfort:** looking up is a neck load: keep it under 50° and under 10 s; the ribbon moves away from
  the player.

---

#### DC-06 · The Light Moves
- **Goal:** tenderness and time; the ending beat of W002 (peak-end, E58).
- **Trigger:** the player plants the one seed (canon grow beat) in the garden plot.
- **Beats:** 0 s: the seed goes in; RILL's canon line about growing while you're gone plays (existing
  data). 2–40 s: the shaft of surface light, which has been still all visit, begins to creep across
  the floor toward the plot (the sun moving on Cinder's surface; key/pool position animates slowly).
  40 s: the light's edge reaches the plot. A light grazer (the roster's lantern creature, passport §1
  note) drifts down the shaft and settles at the edge of the light, 6 m away. 40 s+: it stays while the
  player remains near.
- **Composition:** the plot sits in the hall's floor; the shaft gives a frame; the moving light edge is
  a slow line pointing at the plot.
- **Audio:** pump rhythm low; water; the grazer's soft chime-like body sound (not musical, no voice);
  music: the return/home stem at low level, **Terry-made** (agent-made placeholder allowed, labelled).
- **Freedom:** full. The player can leave at any time; the hopper payout and gate home (canon) remain.
- **Recovery:** aftermath: on the next visit the light sits on the plot and the plant has grown one
  stage (Forge V LS-6 `garden` mark).
- **Build:** `aftermath` kind with one ambient actor (grazer, staged P2, not live AI); light move is a
  baked pool/emissive translation, not a real-time shadowed light. LS-6 mark `w002_first_seed`. Log
  `ZIPTIDE: MOMENT id=dc06_light_moves phase=reach`.
- **Canon:** "things grow while you're gone" is the canon hook; no explanation of Cinder's sky.
- **Comfort:** extremely slow light motion (no vection); the grazer never approaches closer than 4 m.

---

### 4.3 Space travel and the ship (W000, the Space Lane, transits), six moments

Placement uses `LEVEL1_SPATIAL_SCRIPT.md` §1–2, `LAUNCH_AND_ATMOSPHERE_TRANSITION.md`, `SUNRIG_CONTRACT.md`
and `ZIPTIDE_GATE_VISUAL_DESIGN.md`. None changes the first Ziptide spectacle or the launch veil; they
sit around them. The rig never parents to the hull; the camera never moves (canon, Phase D).

---

#### SP-01 · Loose Cargo
- **Goal:** humour that makes the ship feel like a real, slightly shabby home.
- **Trigger:** the first cast-off (min ~10–13): the moment the cast-off rails fire after PUNCH IT.
- **Beats:** 0 s: the hull shudders (haptics both hands). 0.5–2 s: behind the player, in the quarters,
  something falls with a clatter (sound lead, behind, but the event is comic, not a threat). 2–5 s: a
  trinket from the quarters (one the player handled in the first minutes, `living_world/07` §3) rolls
  into the cockpit and comes to rest against the player's foot position (visible when looking down).
  6 s: RILL: *"Incident log: two. The ship started it."*
- **Composition:** the cockpit is the stable frame; the trinket arrives in the lower forward view.
- **Audio:** clatter behind, rolling across the deck toward the front (sound travels toward the view).
  No music beyond the launch's own.
- **Freedom:** the player is flying; picking the trinket up is optional (it can be holstered or tossed).
- **Recovery:** aftermath: the trinket stays in the cockpit until moved.
- **Build:** `signal` kind; actor: the trinket prop (physics with a scripted nudge, ship-local space so it
  never moves the player). Reads which trinket the player touched most (save/gameplay owner, read-only).
  Log `ZIPTIDE: MOMENT id=sp01_loose_cargo phase=rest item=…`.
- **Canon:** RILL's "the log" (bible §5).
- **Comfort:** a falling sound from behind is mild; it must never be loud (E40). No added ship motion
  beyond the launch design.

---

#### SP-02 · The Debris Shell Hush
- **Goal:** anticipation before THE FIND (Director's Cut §2.1, canon); dread with wonder.
- **Trigger:** the player's ship comes to a stop (throttle zero, speed <1 m/s) inside the wreck's 12 m
  debris shell (`LEVEL1_SPATIAL_SCRIPT.md` §2).
- **Beats:** 0 s: engines idle down; the lane's ambience thins. 2 s: a large hull plate tumbling slowly
  in the shell touches another with a dull, ringing knock (sound at its real position). 3–8 s: the
  wreck's last working running light, on the hauler's spine 20 m away, blinks a slow fault pattern
  (≤1 Hz) and then steadies. 8 s+: the debris pieces turn slowly in the key light; the canon scan
  sequence proceeds (one piece doesn't scan; grabbing it kills the hum, canon).
- **Composition:** canopy frame as near occluder; debris as midground with parallax as the player
  leans; the hauler as far mass; the ringed giant (skybox, `SUNRIG_CONTRACT.md`) partly behind the wreck.
- **Audio:** only hull ticks, idle engine and the knock. No music. (Silence before the canon beat is
  the contrast that makes it land.)
- **Freedom:** the player may leave the shell, fly around, or scan at once; the hush does not wait.
- **Recovery:** none needed; the canon beat has its own flow. If the player never stops, nothing plays
  and the canon FIND still works.
- **Build:** `signal` kind; actors: the knock plate (already in the debris set) and the hauler's running
  light (emissive). Log `ZIPTIDE: MOMENT id=sp02_hush phase=knock`.
- **Canon:** must not change the FIND's lines or object; the artifact half stays unexplained; nothing
  hints at Vex Bootstrapper beyond the canon contract signature.
- **Comfort:** stopped ship, no motion; the blinking light is slow and small.

---

#### SP-03 · The Hauler Passes
- **Goal:** scale and a human wink; the lane is a working road.
- **Trigger:** first Space Lane sortie, after ring R3 is passed and before R4 (`LEVEL1_SPATIAL_SCRIPT.md`
  §2), if the player is above 50% throttle.
- **Beats:** −6 s: a low freight horn sounds far above and ahead (sound lead, high band, ahead). 0 s: a
  Tideborn freight hauler (~300 m long, P3 silhouette with lit windows) emerges from haze above the lane,
  at least 150 m away, moving slowly in the same direction. 4–12 s: its running lights and a row of lit
  windows pass overhead; in one window a figure raises a mug. 12–20 s: it recedes ahead toward the Moss.
- **Composition:** above and ahead, inside the canopy's upper frame (canopy struts as near occluder);
  the hauler crosses the frame slowly. Scale yardstick: the lit windows (person-sized) against the hull.
- **Audio:** horn and a deep, slow engine throb that is felt more than heard (low band; haptic pulse at
  0.5 Hz on both controllers). No music.
- **Freedom:** the player flies on; nothing changes the lane or the rings.
- **Recovery:** re-stage: if the player was below throttle threshold or looking down (seen test failed),
  a second, smaller hauler passes on the return leg. No canon content.
- **Build:** `procession` kind; actor: hauler (P3, impostor shell + emissive windows), spline outside the
  lane wall (`laneRadius`), so it can never collide. `repeat: once_per_state`. Log `ZIPTIDE: MOMENT
  id=sp03_hauler phase=overhead seen=…`.
- **Canon:** Tideborn hauling is their craft (bible §6).
- **Comfort:** big moving objects in view can create vection [INF; O52 lists "world pulling" as a vection trigger]: keep it ≥150 m
  away, moving the *same* direction as the player at lower relative speed, and in the upper view only
  (the cockpit floor and console stay stable in the lower view, O52 cockpit geometry).

---

#### SP-04 · Lantern's Shadow
- **Goal:** silence and wonder; the ship is small.
- **Trigger:** on any Lantern-system flight where the route crosses the ringed giant's shadow (data
  flag on the route; first time only), player at cruise.
- **Beats:** 0 s: the sun (SunRig) begins to slip behind the edge of Lantern's ring plane. 0–6 s: the
  key light dims over 6 s (no snap); hull specular fades. 6–20 s: the starfield brightens as the glare
  goes; the cabin's practical lights (console glow, the key socket after the first Ziptide) become the
  only light; the hull ticks as it cools. 20–40 s: the ring edge glows thin and bright; the sun
  returns slowly on the other side.
- **Composition:** the giant fills the side view; the canopy frame and cabin practicals are the near
  layer; ring particles as midground glints; stars as far.
- **Audio:** ambience drops to hull ticks and RILL's quiet servo; no line for the first 20 s. Optional,
  at 25 s, RILL: *"I like it when it's dark. Fewer things to fix."* Music: none, or a single sustained
  instrumental tone, **Terry-made** (agent-made placeholder allowed, labelled).
- **Freedom:** the player keeps full flight control; they can fly out of the shadow early.
- **Recovery:** aftermath only (the shadow is there on later flights); no retell. Spectacle, missable.
- **Build:** not a staged event: a SunRig key-intensity curve driven by flight position along the route
  (data), plus the audio owner's snapshot. Comfort: SunRig §4 (no flash, smooth transitions). Log
  `ZIPTIDE: MOMENT id=sp04_shadow phase=eclipse`.
- **Canon:** the giant and rings are canon (`CELESTIAL_SYSTEM_CANON.md`); nothing about the Shell.
- **Comfort:** the sun's return must be a slow ramp of the disc and flare (SunRig §4 caps); no glare
  spike.

---

#### SP-05 · Approach to the Moss
- **Goal:** arrival wonder from orbit; the city is real before you land.
- **Trigger:** first descent to W001 (re-entry from the space scene), after the veil clears below
  2,000 m altitude in the descent sequence (`LAUNCH_AND_ATMOSPHERE_TRANSITION.md` §4 reverse).
- **Beats:** 0 s: veil clears to green haze. 2–8 s: the haze parts in bands; first the skyline ring's
  tower tops, then the canals as thin bright lines. 6 s: the Berth Six floodlights switch on in sequence
  as the dock control hails (a radio chirp and a Dockmaster-voice line: *"Berth six, you're clear. Mind
  the crane."*), a moving line of light pointing at where you'll land. 8–20 s: the scripted descent
  (existing design) brings you down; the canal flyers lift as you pass the harbour wall.
- **Composition:** the cockpit frame is constant; the city occupies the forward-lower view; the giant
  sits behind and above in the canopy's upper frame.
- **Audio:** radio as lead; atmosphere roar easing; music: arrival stem may begin under the radio,
  **Terry-made** (agent-made placeholder allowed, labelled).
- **Freedom:** the descent is the existing comfort-designed sequence (player-initiated); this moment
  adds only world-side changes (floodlights, flyers, radio). It does not move the player.
- **Recovery:** aftermath: the floodlights stay on for the whole visit and become Berth Six's
  landmark (`LEVEL1_SPATIAL_SCRIPT.md` §3); the radio line has a caption twin. No re-stage.
- **Build:** `arrival` kind on the W001 side (floodlight actors, flyer lane), triggered by the travel
  owner's arrival event (read-only). Forge V §8: staging never travels the player. Log `ZIPTIDE: MOMENT
  id=sp05_approach phase=floodlights`.
- **Canon:** the Dockmaster is "gruff, transactional" (W001 STORY.md); no relay detail.
- **Comfort:** world motion during a descent is a known vection risk; the moment adds no new motion,
  and flyers stay small and far.

---

#### SP-06 · Ship Night
- **Goal:** the hour's ending beat (peak-end, E58): quiet after the peak, ownership, an open question.
- **Trigger:** return to the W000 ship interior after W002 (Director's Cut §2.7, min ~63–68), player
  enters the quarters.
- **Beats:** 0 s: the ship's lights step down to a night setting over 4 s (practicals at 40%). 4–10 s:
  the glow of the key socket (canon: it "glows faintly forever") is now the brightest thing; it throws a
  soft teal pool down the corridor into the quarters doorway. 10 s: the holo-map ticks (canon: the
  extractor and a deeper reading). 12 s: RILL drifts from the helm along the corridor and perches by
  the bunk (`perch`), lens dimmed. 15–25 s: silence except the hull and the socket's faint, steady tone.
  25 s: RILL's canon line (*"So. Do we tell anyone?"*). Hard save (canon).
- **Composition:** the doorway frames the corridor with the socket glow at its end: the ship's own
  architecture as the shot. The trinkets from minute two are where the player left them (or the one
  from SP-01 is in the cockpit).
- **Audio:** the coupler's tone, steady (contrast with its fault beat at minute eight); music: a short
  return/home phrase, **Terry-made** (agent-made placeholder allowed, labelled), or none.
- **Freedom:** full; the player can go back to the helm, play with trinkets, or exit to the menu.
- **Recovery:** the line plays when the player first comes within 3 m of RILL's perch if they skipped
  the quarters; the save happens regardless.
- **Build:** `aftermath` kind in W000; world state `ship_post_ziptide` (LS-1) for socket glow and night
  lighting; LS-3 RILL `perch`. Log `ZIPTIDE: MOMENT id=sp06_ship_night phase=line`.
- **Canon:** must not explain the key or the depth reading; no Transmission content; no Cal identity.
- **Comfort:** dim but above the dark floor (C34: avoid sRGB below 13/255 for areas the player must
  read); slow light changes only.

---

## 5. Data sketch: `CinematicMomentDefinition`

**Principle:** a moment is a Forge V staged event plus three things LS-2 does not yet declare: an
**attention plan**, a **recovery plan**, and a **seen test**. It does not replace `StageDirector`,
does not add a grammar kind, and does not own any live system. Paper schema only; SO fields at
implementation, resolved by string id; world content, never in `_Boot`.

```yaml
# CinematicMomentDefinition — wraps one Forge V LS-2 staged event (data only)
momentId: tc04_shutters
stagedEventId: w001_tc04_shutters        # the LS-2 event (kind, actors, marks, vfx, lights, interrupt, repeat)
worldId: W001
worldStates: [relay_dark]                 # LS-1 gate; empty = any
goal: dread                               # wonder | dread | humour | contrast | scale | tenderness | mystery
awe_node: null                            # optional CP-5 link when purpose is arrival/crest/threshold/quiet/return
trigger:
  flag: contract_step_2                   # story owner's flag (read-only)
  region: market_row_entry
  lookTarget: market_row_far              # optional; marker id
  lookFovDeg: 60
  lookHold_s: 1.0
  lookTimeout_s: 5.0                      # REQUIRED if lookTarget set; 0 is invalid (never wait forever)
attention:                                # ordered levers; validator checks lead before peak
  - { at: 0.0, lever: sound_onset, emitter: drone_whine_far, band: low_mid }
  - { at: 2.0, lever: npc_gaze,    actorTag: stall_keepers, target: market_row_far }
  - { at: 2.5, lever: motion,      actorTag: shutters, direction: away_from_player }
  - { at: 4.0, lever: voice_ref,   lineId: null, onlyIfNotFacing: true }   # optional backup
peak: { at: 6.0, label: row_shuttered }
seenTest:                                 # how the director decides "seen"
  target: market_row_far
  coneDeg: 50
  minSeconds: 1.5
  window: [2.0, 9.0]
recovery:
  - { pattern: hold }                     # uses trigger.lookTarget
  - { pattern: aftermath, persist: shutters_down_until: drones_cleared }
  - { pattern: npc_retell, fact: saw_shutters_drop, ifSeen: false, once: true }   # NPC system owns the line
canonGuard: [drone_origin, sender_field]  # topics this moment must not reveal (review checklist, not code)
comfort:
  maxFlashHz: 2.0                         # validated <= 3 (E62)
  minLightRamp_s: 0.3
  threatFrom: front                       # front | side; never behind
  nearestActor_m: 10.0                    # >= 0.6 (LS-3 bubble); >= 2.0 for NPC humans
music: { stem: w001_threat_pulse, maker: terry, placeholderAllowed: true }   # maker: terry | agent
captions: [cap_drone_whine]
budget: { heroPoints: 0, vfxSystems: 0, actors: 5 }   # must also pass LS-2 Validate()
```

**Validator additions [REC]** (alongside LS-2 `Validate()`): `lookTimeout_s > 0` whenever `lookTarget`
is set; first attention lever's `at` < `peak.at`; at least two different lever senses (sound +
visual) when `recovery` is empty; `comfort.threatFrom != behind`; `music.maker` present whenever a
stem is named; `music` never references an asset tagged as containing vocals; every `npc_retell` /
`rill_retell` names a fact owned by the NPC or RILL lane (the director only sets the `seen` fact).

**Runtime shape (pseudocode):**
```text
on trigger satisfied (flags, region) and world state matches:
    if lookTarget: wait until facing(lookTarget, fov) for lookHold_s or lookTimeout_s elapses
    StageDirector.Play(stagedEventId)            # existing LS-2 path, owns actors/lights/vfx
    schedule attention levers (audio via AudioDirector API, gaze via look-at channel requests)
    sample head-forward each frame in seenTest.window -> seen
    on event end or interrupt: publish fact moment_seen(momentId)=seen; apply recovery entries
log: ZIPTIDE: MOMENT id=<momentId> phase=<lead|peak|end|interrupt> seen=<0|1> lookWaited_s=<f>
```

**Ownership** follows Forge V §8 exactly: the moment layer writes one fact (`moment_seen`), sets no
story flags, never touches the rig transform or locomotion, and requests (never drives) RILL, NPC,
creature and audio behaviour through their owners.

---

## 6. How to verify (no published figures exist for any of this)

No source gives a "seen rate" for game moments on Quest. Measure it.

| What | How | Pass target [REC] |
|---|---|---|
| **Seen rate** | `ZIPTIDE: MOMENT … seen=` across first-time testers (O43: only first-timers count) | ≥70% for canon-carrying moments; ≥50% for spectacle; anything lower gets a stronger lead cue, not a camera grab |
| **Time to look** | Log head yaw/pitch from lead cue onset to first entry into the seen cone | Median ≤3 s for sound + motion leads (C1 saw ≤7 s with audio + visual) |
| **Recovery works** | Testers who missed a canon moment: can they state the fact afterwards? | ≥80% for DC-04 (glyph match) via aftermath |
| **Freedom contract** | EditMode tests: moment layer never writes rig transform, never calls locomotion; interrupt paths run headless (Forge V §3 acceptance) | 100% |
| **Comfort** | Post-session SSQ or a 1–5 comfort question after SP-03 and SP-05; flash audit with a Harding-style test (E63) on captured video | No regression vs baseline; zero flash failures |
| **Frame time** | OVR Metrics Tool overlay during each moment's peak, fixed tester path; RenderDoc/Meta Quest Developer Hub GPU capture at peak; A/B with the moment disabled | No frame below the project target during the peak (Constitution Law 2) |
| **Memory** | `adb shell dumpsys meminfo <package>` before/after a world's moments load | No growth that does not release when the moment ends |
| **Remembered** | Ask after the session: "tell me two things that happened in the city" | At least one named moment per tester; if they explain a mystery, it was too loud (living_world/07 §5) |

---

## 7. Unresolved decisions

1. **Frame-rate target.** The Constitution (Law 2) and Forge V say stable 72 Hz; the Dec 11 budget work
   for Quest 3/3S used 90 fps; PR #131 open decision 2 asks to update the budget doc. Moment budgets
   above are written relative to "the project target" until Terry picks one.
2. **Forge V grammar fit.** Every moment maps to an existing kind, but TC-02 (a reaction) and SP-04 /
   TC-08 (an act and a light curve) are not really staged events. Recommendation: keep them outside
   LS-2 (NPC response and LS-5 act respectively) and let `CinematicMomentDefinition` wrap any of
   staged event, act transition or NPC response. Needs a Forge V owner decision.
3. **Observation actors for live creatures (TC-05, DC-02, DC-05, DC-06).** Forge V forbids the
   StageDirector from playing live creatures. These moments use separate staged instances; the ecology
   lane must agree on suppression and despawn timing (named claim per Forge V §0.6).
4. **The music genome still names a wordless choir** (`FIRST_HOUR_MUSIC_DIRECTION.md` §1a, open PR
   #130). Every music line here is instrumental and labelled; the genome conflict is PR #131's open
   decision 1 and remains Terry's.
5. **Toxic City revisits** (PR #131 open decision). TC-08 and DC-06 assume the same visit or a return;
   if W001 is not revisitable, TC-08 still plays before the hangar walk.
6. **RILL and Cal draft lines** in §4 are direction only; the story lane owns final wording and must
   check them against `RillLineAuthor.cs` memory states (W001–W002: Dormant→Stirring).
7. **Look-trigger timeouts** (4–6 s) are guesses; tune on device from the time-to-look logs.

---

## 8. Ranked implementation order [REC]

Ranked by perceived value per cost [INF]: cheap, reusable moments first; moments that need a new seam
last.

| Rank | Moment | Why | Depends on |
|---|---|---|---|
| 1 | DC-01 The Late Drip | One emitter, one droplet, huge scale payoff; teaches the team the sound-lead pattern | W002 hall + reverb zone |
| 2 | TC-01 First Breath | The W001 arrival Awe Node already required by the Constitution | LS-5 fog delta, one skiff actor |
| 3 | SP-06 Ship Night | Ending beat with existing assets (socket, RILL line, lights) | LS-1 ship state |
| 4 | TC-06 Hold Still | Audio-only; no new art; strongest mystery per cost | Listener NPC, audio snapshot |
| 5 | SP-02 Debris Shell Hush | Silence before a canon beat; two existing props | Space Lane wreck |
| 6 | DC-04 The Same Edge | Canon beat that needs recovery; scanner overlay | CP-9 claim with UI owner |
| 7 | TC-04 Shutters | Teaches the anticipation pattern for every later threat | Shutter dressing states |
| 8 | DC-03 Water Finds Its Voice | Contrast beat; reuses water and LS-1 | W002 states |
| 9 | TC-03 Shadow over the Skiff | Joy; needs skiff spline | Skiff actor |
| 10 | SP-01 Loose Cargo | Humour; physics prop in ship space | Ship-local physics |
| 11 | DC-06 The Light Moves | Peak-end for W002; light translation | LS-6 garden mark |
| 12 | SP-04 Lantern's Shadow | SunRig curve | SunRig implementation |
| 13 | TC-07 The Postcard | Needs the expedition route | Vehicle route + flats |
| 14 | SP-03 The Hauler Passes | Needs an impostor hauler | P3 asset |
| 15 | SP-05 Approach to the Moss | Needs the descent sequence | Launch/descent build |
| 16 | TC-02 "Yours?" | Needs NPC response rules | living_world/02 system |
| 17 | TC-08 First Rain | Needs LS-5 acts | Forge V LS-5 |
| 18 | TC-05 The Molt | Needs ecology seam | Ecology claim |
| 19 | DC-02 Eyeshine | Needs headlamp-cone trigger | Headlamp owner |
| 20 | DC-05 The Swarm Leaves | Needs ecology despawn seam | Ecology claim |

---

## 9. Handoffs

**For GPT (route cards W001/W002, Game Forge V2):** add a `moments` list to each route card that
names moment ids at their route position (e.g. W001: `tc01_first_breath` at arrival, `tc04_shutters`
at Market Row entry). Do not add a new Forge category; the evidence these moments produce
(`ZIPTIDE: MOMENT … seen=`) belongs to whichever existing category covers narrative or presence
evidence. GPT should confirm the category id.

**For Claude PC (Unity):** nothing to build until Forge V LS-2 exists. When it does, start with the
validator additions in §5 and DC-01 as the pilot moment (no creature or UI seams).

**For the story lane:** review §4's draft lines and every "Canon" row; decide open decisions 2, 3, 5.

**For Terry:** decisions 1 (frame target) and 4 (music genome). Every music line in this document is a
slot for a Terry-made track; agent-made placeholders may fill them in builds and must be labelled.
