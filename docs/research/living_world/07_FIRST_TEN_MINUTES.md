# 07 · The first ten minutes

**Research section 7.** What outstanding immersive openings do, and a first ten minutes for ZIPTIDE
that fits the canonical first-level route.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md` (O-numbers unless shown); **[REC]** is
this document's recommendation.

---

## 1. What the evidence says

| Lesson | Evidence |
|---|---|
| **VR players want their hands busy, not a show.** Half-Life: Alyx's intro first ran 1–2 hours before the first gun, about 35 minutes of it choreographed scenes; VR testers fidgeted, threw cups and opened doors, so Valve cut it: "more of what players really want, which is interactions." | O1 [DEV] |
| **Long onboarding costs players.** Asgard's Wrath 2's creative director called its ~2-hour onboarding too long; "It's crucial to hook the players earlier." | O34, O35 [DEV] |
| **Fast fun keeps players.** In Meta's Action-game data, players with over 30 minutes on day one were three times as likely to return as those under 5. Up to 40% of new adult users sit for at least 10 minutes in their first month. | O54 [FACT-DOC, Meta internal data] |
| **Teach one skill at a time, three successful repetitions, no time pressure, reward at once.** | O54, O55, O57 [FACT-DOC] |
| **Show normal before the disruption.** Outer Wilds' crash-into-the-village opening "super didn't work" because players didn't know the village yet; Alyx gives a calm balcony before the arrest; The Last of Us builds warmth before chaos. | O19, O5, O17 [DEV/PRESS] |
| **Make the tutorial a real job.** Lone Echo opens on repairs with a companion who exists so embodiment doesn't feel lonely; Half-Life 2 teaches physics with "pick up that can". Portal testers called early chambers "a tutorial", so GLaDOS gave them purpose. | O26, O28, O8, O9 [DEV/PRESS] |
| **A character can be a voice and an object.** Schell Games had no character team; voice, a phone and pneumatic tubes stood in, and players still mourned characters they rarely saw. | O42 [DEV] |
| **Mystery early, exposition never.** Levine: "if you have a mediocre beginning, you're done"; BioShock's plane crash was a cheap late fix ("I wrote one line"); Naughty Dog: "exposition-y storytelling just gets in the way." | O15, O16, O18 [DEV] |
| **Comfort settings first; seated play supported.** Choose seated or standing early, e.g. in the tutorial; group comfort options. | O52, O54, O56 [FACT-DOC] |
| **Scripted movement is a sickness trigger.** Keep accelerations brief and rare; cut to black rather than animate heavy motion; Schell dropped a moving-train level after staff got sick; Lone Echo used short acceleration windows. | O52, O40, O42, O26 |
| **Fast flight shrinks scale.** EVE: Valkyrie scaled its world 1.5× and dialled feedback "up to 11"; big set pieces were missed because players looked elsewhere. | O49 [DEV] |
| **The vista is the reward after agency.** BioShock's Rapture reveal comes after the crash and the swim; Walkabout opens each course with a vista that answers "where am I?". | O16, O50 [DEV] |
| **Test with strangers.** Owlchemy: testers who know the game are "essentially useless" for first-time experience; Valve: no hints, watch silently. | O43, O6, O9 [DEV] |

---

## 2. Where ZIPTIDE already is

The canonical route is set (`docs/production/FIRST_LEVEL_PRODUCT_CONTRACT.md` §3, Phases A–D;
`docs/design/FIRST_HOUR_DIRECTORS_CUT.md` §5; `docs/design/LEVEL1_SPATIAL_SCRIPT.md` §1–2):
- **0–2:** `_Boot` title → New Game.
- **2–10:** W000 wake on Cal's ship → RILL → comfort console → move, grab, holster → **coupler repair**.
- **10–13:** helm → PUNCH IT → cast-off (no gate effect yet) → space lane.

The research **agrees with this shape**: hands before story, a real repair as the tutorial, a small
6 × 10 m ship that teaches hands not navigation, an eyeline chain instead of markers, and the launch
only after competence. The recommendations below fill the gaps GPT's brief names; they change no
order in the contract.

---

## 3. The first ten minutes, beat by beat [REC]

| Time | Beat | Brief element delivered | Evidence | Canon hook |
|---|---|---|---|---|
| **0:00–1:30** | Title in the Home Hub; New Game. One plain comfort question (seated or standing, comfort preset) before anything moves | Trust; comfort | O52, O54, O56 | Phase A; comfort console |
| **1:30–2:00** | Wake on the bunk. **First look: the porthole beside the bunk shows Lantern's rings drifting past**; the ship is tiny against it | Immediate visual impact; scale | O50 (vista answers *where am I*), E57 (vastness) | The viewport is deferred in the spatial script (`[∅]`); this argues for doing it first |
| **2:00–3:00** | Quarters clutter within arm's reach: 3–5 trinkets, the keepsake. Nothing asks anything yet | Agency; physical interaction | O1, O39 (players expect a working drawer) | Grab #1, holster |
| **3:00–3:30** | **RILL stirs** on the shoulder with one short orientation line; the lens tracks your hands, not your face, and flinches when you reach toward it | Memorable character moment | O26 (companion against loneliness), O42 (voice + object) | Phase B step 5. The locked boot line (*"Systems nominal. I think."*) stays at W001, per the W001 README; the W000 wording is story-lane data |
| **3:30–5:00** | The doorway frames the work bay; the coupler's amber fault lamp is the only moving light. Walk to it (movement taught by wanting to get there). Scan it: fault found | Mystery seed begins; teach scan | O8, O11 (learn by doing) | Phase B steps 7–9 |
| **5:00–6:00** | Pull the access panel. It's stuck. Smack it; it pops. RILL: *"Percussive maintenance. Incident log: one."* A small arc snaps from the live bus when the panel comes off (sparks, a haptic buzz, no damage) | A moment of danger, safely; humour | O7 (danger after competence), O57 (no threat while teaching) | RILL's "the log" (bible §5) |
| **6:00–8:00** | Retrieve and seat the part. **Choice: the proper spare from the locker (*to spec*) or a scavenged fit that RILL dislikes (*to need*).** Both work | A meaningful decision | O21 (Firewatch: light early choices build ownership) | Work orders, bible §4 (needs story-lane sign-off) |
| **8:00–8:30** | Press power. The **five-layer startup** (`05_CINEMATIC_SOUND.md` §5): clunk, whine, catch, spread, settle; lights run down the corridor to the helm ladder | A satisfying reward | O55 (reward at once), O41 (audio effort) | Phase B step 13 |
| **8:30–9:15** | As the coupler primes, it picks up a carrier: a clean tone on the coupler's speaker with an empty sender field. The humming wall answers faintly. RILL: one dry line, no explanation | Surprising environmental event; the unanswered question | O15, O18 (mystery, no exposition) | W000 catalog: *"It reads a frequency with no sender"* |
| **9:15–10:00** | Corridor lights lead to the helm. The V. Bootstrapper contract is waiting on the console: wreck clearance, oddly precise coordinates | Pull forward | O16 (one line can carry it) | Director's Cut §2b |
| **~10–13** | Board, PUNCH IT, cast-off from a stable cockpit frame | Scale, the first launch | O52, O40, O49 | Phase C |

**Unanswered question to leave open:** *who sends a signal to no one?* It joins the relay's wrong
handshake at minute ~39 without anyone connecting them.

---

## 4. Rules for these ten minutes [REC]

1. **Hands first.** Something grabbable within reach in the first 10 seconds of waking (O1, O39).
2. **Three reps of each verb.** Grab three things before the keepsake matters; scan twice before the
   coupler; seat the part as the third "insert" action (O55).
3. **No text panels.** Diegetic labels and RILL's short lines only; text stays in the focal area if any
   appears (O54, O49).
4. **The ship must feel like home before anything goes wrong** (O19). The fault is a chore, not a crisis.
5. **The launch is the riskiest comfort moment** (O42, O52). Cockpit as the stable frame, constant
   velocity, vignette, fade over any acceleration; the rig never parents to the hull (canon, Phase D).
6. **Make the first space vista big** (O49): scale up what the player flies past and give it feedback.
7. **Keep RILL dry and brief** (bible §5): a joke, then a real moment, then a joke.
8. **The meaningful decision must be cheap and honest.** Both parts work; the game only remembers
   which one you chose (bible §4).

---

## 5. Acceptance: test with people who have never seen it (O43)

- Time from waking to first grab: under 30 seconds.
- Nobody stands still asking "what do I do?" for more than 20 seconds.
- Coupler repaired by minute 9 for most first-time testers.
- Asked afterwards: they can say what the ship is, who RILL is, and one thing they don't understand
  (the signal). If they can't name a mystery, the seed is too quiet; if they can explain it, it's too
  loud.
- No comfort complaints through the launch, on both seated and standing presets.
