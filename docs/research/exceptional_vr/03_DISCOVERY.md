# 03 · Exploration and the healthy addiction to discovery

**Status:** RESEARCH ONLY, 2026-12-29 (Pilot 62). Docs only; no code, scene, asset or Unity change.
**Covers Pilot 62:** §7 exploration and discovery. **Source prefix:** X (sources table at the end of this file).
**Stacked on** PR #132 (`docs/research/aaa_production/`) and PR #131 (`docs/research/living_world/`); their source IDs are reused as is.

**Scope:** curiosity-driven
progression, wayfinding without markers, secrets, revisits, VR environmental puzzles, mystery
structure, scanning/journal systems, and concrete guidance for Toxic City (W001), the Dry Cistern
(W002) and travel between the Lantern moons.

**Labels.** [STUDY] measured or academic · [DEV] developer testimony · [FACT-DOC] official docs ·
[PRESS] journalism or analysis · **[INF]** this research's inference, not measured. Read status per source is in
the table at the end (F = read in full, P = partly, A = abstract or summary only).

**Not repeated here (already in the repo).** Discovery pacing on/off the job route and the 50 Toxic
City storytelling opportunities (`docs/research/living_world/04_ENVIRONMENTAL_STORYTELLING.md` §4–5);
the souvenir shelf, persistent marks and revisit rules "one thing new, one thing remembered, one
person who noticed" (`docs/research/aaa_production/08_PLAYER_ATTACHMENT.md` A1, A4, A6). Valve's
room-by-room playtest loop and item-pickup percentages are in a prior source
(roadtovr.com/valve-half-life-alyx-game-design-interview-robin-walker) and are only referenced.

**What already exists in code (checked 2026-12-29).** `WorldDiscoveryNodeRuntime` (touch-to-log node
with floating "TOUCH TO LOG" / "SIGNAL LOGGED" TextMesh and a haptic tick), `IScannable` +
`WristScanner` with `ScanKind {Enemy, Objective, Loot, Node}` blips, RILL's "the log" and follow-ups,
job steps such as `GoToMarker`, W001's relay seed ("signature older than this city"), W002's
glyph-plate that matches the W001 relay, the surface light-shaft landmark and the flooded digger rig
log ("the pumps were never for water").

---

## 0. The ten strongest findings

1. **Knowledge can be the whole progression system.** Outer Wilds' stated goal was a world where "the
   sole purpose of exploration is to answer questions" [X24 DEV]; its ship computer exists because
   every paper-prototype tester started writing clues on a notepad [X22 DEV]; it later became a
   visual "detective board" because the log's organisation "has a huge impact on how players
   interpret" information [X23 DEV].
2. **Curiosity peaks at half-certainty.** Curiosity followed an inverted U over confidence, peaking
   near 0.5; subjects waited 3.7 s longer per unit of curiosity to see an answer (n = 19/16/30)
   [X2 STUDY]. Design clues that leave the player about half-sure.
3. **Curiosity makes places memorable.** High-curiosity trivia was recalled 70.6% vs 54.1% after ~1 h
   and 45.9% vs 28.1% after a day [X3 STUDY]. In a desktop-VR room study, curiosity felt *before*
   entering a room predicted more spatial exploration and better sketch maps [X5 STUDY].
4. **Answers disappoint; open questions keep people coming back.** Attention to a question spikes at
   the answer and then drops below its earlier level [X1 STUDY/theory]. The famous Zeigarnik memory
   effect does **not** replicate (recall ratio 0.99, 38 studies), but people resume interrupted
   tasks 67% of the time [X6 STUDY]. Every answer should open the next question.
5. **Markers erode the map in the player's head.** More GPS use predicted worse spatial memory, fewer
   landmarks noticed and worse map drawing, dose-dependently (n = 50; 13 retested after ~3 years)
   [X10 STUDY]. In room-scale VR, an arrow beat a minimap and compass on speed and workload, but
   arrow users said they navigated from the aid, not memory (24 vs 3 reports) [X11 STUDY, preprint].
6. **Make landmarks pull, and let triangles hide.** Nintendo's BotW field team used three sizes of
   "triangle" (landmark, view-blocker, pacing) and placed structures of different visibility to
   "pull" players; spreading towers evenly felt linear in playtests and heat maps evened out after
   the change [X26 DEV, translated].
7. **In VR, everyone explores, so detail pays.** Valve reports that where 5–10% of Half-Life 2
   players explored one object, in VR "everyone looks at the vent" (prior Walker source); level
   designer Peters saw players "search every single corner" once a box sat on a table [X44 DEV]. VR players
   also scan a full 360° scene in about 19 s, mostly near the horizon [X15 STUDY].
8. **Make the discovery feel owned.** Tunic: one found secret turns a whole category into "a question
   mark"; a full-screen popup "can ruin any sense of wonder"; essential techniques get a full manual
   page, minor ones a hint [X30–X32 DEV]. Removing a HUD raised immersion for expert players
   (marginal, n = 24) [X16 STUDY].
9. **Fear and wonder come from what is just out of sight.** Unknown Worlds tuned visibility and fog per
   biome, unlocked faster movement to keep exploration from dragging, and kept story as "breadcrumbs
   you can choose to follow" [X39 DEV]; players are "enticed by something just out of sight" [X42 DEV].
10. **Kill the checklist.** Far Cry 5 removed towers and the minimap so players "pay attention to the
    world" and meet people to learn where to go [X52 DEV]. Phillips et al. coded 915 rewards in 60
    top games: only 12.6% were *access* (new places), most were *facility* (power, 36.7%) [X9 STUDY],
    so a knowledge-and-access economy is a real point of difference.

---

## 1. Curiosity science: what is measured

### 1.1 Information gaps and the half-certainty sweet spot

- **Information-gap theory.** A gap opens when a question becomes active and the answer is uncertain;
  curiosity grows with how *important* the answer is (stakes, self-relevance), how *salient* the
  context makes the question, and **epiphany potential** (one answer that resolves several open
  questions at once). Gaps whose possible answers are bad are avoided. Satisfying curiosity has a
  "belief resolution" dip: attention to an answered question falls below its earlier level
  [X1, theory paper building on Loewenstein 1994].
  - *For ZIPTIDE:* make the Foundry mystery feel *personal* to Cal (her ship can't leave until the
    relay works, W001) and tie clues so one late answer closes several. Follow every answer with a
    new, smaller question in the same breath. **[INF]** Keep the *possible answers* of kid-facing
    gaps non-threatening (wonder, not dread) to avoid avoidance.
- **Inverted U.** Kang et al. 2009: curiosity peaked when confidence was ~0.50 (peak between 0.45 and
  0.55 for about three quarters of subjects); curiosity correlated with uncertainty P(1–P) at
  r = .44; subjects spent tokens and waited extra time (3.7 s per unit) for answers; wrong guesses on
  high-curiosity items were remembered better a week or two later (d = 1.11) [X2 STUDY].
  - *For ZIPTIDE:* a good clue makes the player half-sure. Show the glyph plate in W002 *and* the
    matching glyph on the W001 relay, but never say what they mean.
- **Goldilocks.** Infants looked away least at events of intermediate information content [cited in
  X4 STUDY review]; children played longer with a toy whose workings were left ambiguous and
  discovered more functions without instruction [X4].
  - *For ZIPTIDE:* Architect machines should be partly legible (a lever, a socket, a dial you
    recognise) and partly strange.

### 1.2 Curiosity, memory and spatial maps

- Gruber, Gelman & Ranganath 2014 (*Neuron*): trivia recall 70.6% (high curiosity) vs 54.1% (low);
  one-day delay 45.9% vs 28.1%. Unrelated faces shown during high-curiosity waits were also
  remembered slightly better (Pr 42.4% vs 38.2%). Anticipation activity in midbrain (SN/VTA) and
  nucleus accumbens rose with curiosity [X3 STUDY; n ≈ 19 fMRI, ≈ 28 follow-up, inferred from df].
  - *For ZIPTIDE:* the 14 s waiting window mattered in the task. **[INF]** Place the incidental things
    you want remembered (a shortcut, a vendor, a lantern colour) *inside* the anticipation window
    before a reveal, e.g. along the approach to the relay vault.
- Cen, Teichert, Hodgetts & Gruber 2024 (*Communications Psychology*): 16 furnished rooms, each
  16 × 16 m, **desktop VR** (monitor, keyboard, mouse, not a headset). Curiosity rated *before*
  entering a room predicted path coverage (roaming entropy) in two experiments (n = 28 and 60);
  interest rated *after* predicted head-direction scanning. Pre-room curiosity predicted better
  sketch maps. Rooms were built so they could not be mapped from the doorway (partly hidden
  furniture, objects on the entrance wall). Stress tolerance strengthened the curiosity→exploration
  link [X5 STUDY]. Note: the university press release calls it VR; the paper is desktop.
  - *For ZIPTIDE:* the **threshold is the lever**. Let players see *what kind* of place lies ahead
    (the study showed room type from a pier) before they enter, and never let a room be read in full
    from its door.

### 1.3 Open loops: Zeigarnik is weak, resumption is strong

- Meta-analysis of 59 publications (Ghibellini & Meier 2025): no reliable memory advantage for
  interrupted tasks (mean recall ratio 0.99, n = 38 studies; dz = 0.15 where computable). The
  resumption tendency (Ovsiankina effect) held: 67% resumption across 21 studies, against 50% chance
  [X6 STUDY].
  - *For ZIPTIDE:* do not count on players *remembering* an open mystery. Count on them *wanting to
    resume* it, and keep a diegetic place that remembers for them (the ship board, §4.2).

### 1.4 Motivation and player types

- PENS (Ryan, Rigby & Przybylski 2006): autonomy and competence predicted enjoyment and wanting to
  play again across four studies (n = 89, 50, 58, 730); intuitive controls worked *through*
  competence; between people, autonomy was the strongest predictor of future play [X7 STUDY].
- Quantic Foundry's model (1.25 M respondents) places **Discovery** ("Explore. Tinker. Experiment.")
  beside **Design** under Creativity; its high-Discovery examples include Zelda, Riven and The Elder
  Scrolls [X19 FACT-DOC, model reference; no per-genre statistics given].
- To, Ali, Kaufman & Hammer 2016 split curiosity into five kinds: perceptual, manipulatory, complex or
  ambiguous, conceptual, adjustive-reactive; and map them to uncertainty types (solver's, hidden
  information, narrative anticipation) [X8 STUDY, theory].
  - *For ZIPTIDE:* a VR game is unusually strong at **manipulatory** curiosity (hands). Each world
    should have at least one of each of the five kinds (see the matrix in §4.1).
- Reward types (Phillips et al. 2015): six categories coded across 915 rewards in 60 games rated 80+:
  facility 36.7%, glory 20.1%, sensory 16.9%, access 12.6%, sustenance 8.3%, praise 5.4%; kappa
  0.885–0.957 [X9 STUDY].
  - *For ZIPTIDE:* weight optional discoveries toward **access** (a shortcut, a new route, a door),
    **knowledge** (a clue node) and **sensory** reward (a view, a sound), and keep "glory" (counters,
    percentages) out of exploration.

---

## 2. Techniques from shipped games

### 2.1 Outer Wilds: knowledge as the only key

- **Design goal.** "the sole purpose of exploration is to answer questions about the world" and the
  world "constantly makes references to things players can actually go out and discover"; avoid
  explicit objectives "without making the game feel aimless" [X24 DEV, Beachum]. The time loop
  exists to allow large dynamic systems and irreversible events [X24].
- **Prototype the mystery before the 3D.** Mobius tested the clue structure first as a paper game
  (locations as note cards, limited turns per round, designer as game master), then as a Processing
  text adventure with probe, telescope and ship computer, because flight training slowed tests
  [X22 DEV]. Two findings: every tester began writing clues on a notepad, so "the onboard ship
  computer should keep track of your discoveries"; and concentrated content overwhelmed people, so
  "a bit of downtime is actually necessary" to digest it [X22].
- **The log is a design surface.** Its organisation "has a huge impact on how players interpret"
  information, which led to a visual "detective board" (the shipped rumor mode) [X23 DEV].
  Secondary summary of the 2019 talk: curiosities linked by clues, undiscovered nodes shown as
  question marks; the original plan was three clues per curiosity on different planets; curiosity
  sources were "seeing a distant object, hearing about a distant object, a pattern break,
  contradicting information"; a playtest fix had the museum curator ask the player's plan once in
  space [X25 PRESS, blogger summary, not verbatim].
- **Wandering with intent.** Beachum wanted players to know whether they are wandering or pursuing,
  to "remove aimless wandering"; paths telegraph destinations ("leads to a tower in the distance");
  underground, trail markers and cryptic cues give "a little bit of information" rather than a coin
  flip; destination names are evocative rather than literal (not "Southern Observatory"); paths that
  break over time are designed with a fallback route for each failure; free-roam tests ask "Do
  players follow clues or do they just go crazy" [X20 DEV].
- **Art serves reading.** No markers means content must be "immediately identifiable when arriving";
  "the last thing we want is to make the players feel like they need to check every corner";
  designers annotate the greybox with walkable-path guides and **vision markers** ("a player needs to
  see X from position Y") for the artist [X21 DEV, Verneau].
  - *For ZIPTIDE:* adopt vision markers in Forge (§6, rule DISC-3) and the paper/text prototype of the
    rumor graph (§5.1).

### 2.2 Breath of the Wild and Tears of the Kingdom: gravity and triangles

- **Triangle rule** (CEDEC 2017 field-design talk, English translation): large triangles are
  landmarks; medium ones block the view and make players wonder what is behind; small ones set
  pace. Triangles reveal gradually; rectangles hide completely. Distinct variants are placed to
  pique interest and often hold Korok seeds. Layered reveals chain interest: hill, then bridge,
  then tower [X26 DEV].
- **Gravity.** Structures of different visibility and importance pull players in different
  directions and invite sidetracks; objective order changes with play style. An early plan spread
  towers evenly with events between: testers found it linear, guided and unappealing. Heat maps of
  early tests showed concentrated paths; after the change the distribution was "much more even".
  A "Game Over View" mapped deaths; field-task views plotted completion rates on the map [X26].
- **Analysis (not developer):** key settlements sit low (valleys, plains) and traversal makes going
  down easier than going up, so terrain draws players toward them [X27 PRESS].
- **Multiplicative play.** Fujibayashi's concept was to fill the world with "multiplicative game
  experiences using physics and chemistry"; art should "intuitively suggest possible physics and
  chemistry gameplay" [X28 DEV, Takizawa]. In TotK, ability times a rich world yields "a different
  experience for every player, every time"; there are "many moments where you can cheat in a good
  way"; the attach sound was tuned to give "a feeling of accomplishment" [X29 DEV].
  - *For ZIPTIDE:* the gravity glove, stun, scanner and zipline should combine on Architect machines
    and canal props so puzzles have more than one answer (§4.7).

### 2.3 Elden Ring and Dark Souls: see it, go there

- Miyazaki: a world "full of the joy of exploration of the unknown"; "mysterious situations that
  players would read about or hear about and want to go looking for"; "if I saw something over
  there, I'd want to actually be able to go over and explore it"; places described as depths and
  heights are explorable; mounted travel is encouraged but never forced [X36 DEV]. The open world
  let players meet "many unknowns and threats, at their liberty" [X37 DEV].
- Dark Souls: Firelink is a healing hub that "connects to many different places and has many hidden
  spots"; Anor Londo was "an area with no clear road", so players walk the buttresses [X38 DEV,
  Design Works translation].
  - *For ZIPTIDE:* the Scrapper is Cal's Firelink. **[INF]** Every Lantern moon you have been to
    should be visible from another, and anything visible in the canal skyline should be reachable
    in some later state.

### 2.4 Subnautica: depth, fear and soft structure

- Story as "breadcrumbs you can choose to follow"; visibility range and fog falloff tuned per biome
  as "a constant process"; slow swimming fixed by unlocking speed (fins, Seaglide, Seamoth) to
  reach depth; emotional reactions to big creatures and the dark drove a pivot away from "vague
  science mechanics"; rule: if it looks like a monster that wants to eat you, it probably is
  [X39 DEV, Cleveland].
- **Feedback at scale:** "hundreds of thousands" of in-game feedback tickets, each tagged with its
  exact world location; the team queried keywords and watched for spikes; a smiley mood rating gave
  a pulse [X39].
- The GDC 2019 talk covered design pillars, emotion in early prototypes, "mysterious tooltips", and
  **radio signals** to add structure to the sandbox [X40 DEV, session summary only].
- "We really don't want to explicitly tell you what to do, ever"; players are "enticed by something
  just out of sight" [X42 DEV, Kalina]. Subnautica 2 is "an exploration game first", survival
  supports it; the first game "made people feel really clever, like they were discovering
  everything on their own" [X41 DEV, Gallegos].
- Press account: a rescue beacon a kilometre away with a 45-minute real-time deadline; players who
  read a scanned log understood a later danger, those who rushed did not [X43 PRESS].
  - *For ZIPTIDE:* Dry Cistern's dark should be tuned per chamber (fog start/end, headlamp cone);
    the swarm and the dark carry the "just out of sight" tension; **radio-style signals** become
    RILL's frequency pings (§4.2), never map pins.

### 2.5 Tunic: secrets, manuals and soft gates

- Manual pages are collected gradually and "packed densely with information"; finding a secret in
  plain sight makes players feel "they made a real discovery"; teaching works best framed "as a
  mystery to be solved" [X30 DEV, Shouldice].
- Tiered placement: essential pages are in obvious places, others are harder, so knowledge can be
  "precisely" tuned; one bombable wall turns every wall into "a question mark"; locks have several
  answers (sword, bomb, baiting an enemy), "soft gates"; doors left open "just a crack", but too
  open sent players "bumbling around"; "CONTENT FOR NO ONE" such as fish flocking in the
  background [X31 DEV].
- Guidance scales with importance: minor mechanics get "a couple small references", essential ones
  "a full page"; a full-screen popup "can ruin any sense of wonder"; trust the player [X32 DEV].
  - *For ZIPTIDE:* RILL's log and the ship board follow the same tiers. Critical path facts are
    redundant and obvious; secrets are optional and partial.

### 2.6 Wayfinding without markers

- **Ghost of Tsushima.** The guiding wind began as an art goal and worked "almost flawless[ly]" in
  about a week of prototyping, then took two years to integrate with all systems [X33 DEV, Connell];
  the goal was "to keep the screen as clean as possible"; the wind can "find hidden secrets";
  players can opt into a more minimal display [X34 DEV]. Technically it drives cloth, grass and
  hundreds of thousands of particles [X35 DEV, GDC 2021 session summary].
- **Far Cry 5.** Towers removed "as a way of forcing me to interact with the people"; minimap removed
  so "you've got to actually pay attention to the world"; locals and towns point the way [X52 DEV,
  Holmes].
- **Disney weenies.** Landmarks that invite guests forward, effective through staging, size, form,
  colour and motion; **hubs** are where several weenies compete and a decision happens; reveal each
  weenie only where it is needed; always pay off arrival [X53 PRESS, designer blog].
- **Naughty Dog readability.** Separate floor from walls by colour and value; one consistent rule
  (every grabbable ledge in Uncharted 4 had a white edge); "create a set of rules the player can
  learn"; playability beats art when they conflict [X54 DEV, Teichmann].
- **Myst/Riven/Obduction.** A dagger draws the eye to a lower area; a creature flying to a house is a
  "larger and more dynamic hint"; "a flash of light on the other side of the world" can steer
  without words [X48 DEV, Miller]. Blow: in VR, holding the player's gaze in one direction can feel
  like "keeping the attention of a three year old" [X48].
- **Hollow Knight (press).** Cornifer sells a faint partial map; a quill must be bought to fill it in;
  the map only shows where you have been [X56 PRESS].
- **Firewatch (press).** A paper map and a compass you raise; the protagonist marks paths and circles
  areas by hand [X60 PRESS, blogger].

### 2.7 Scanning and logs

- **Metroid Prime.** The team "initially found it boring"; they made scanning more "collectable" and
  more useful against enemies; a retrospective says US players "hate scanning" while it was popular
  in Japan [X55 DEV, MIGS 2007 summary].
- **Red Matter.** A scanning device deciphers invented-language text; the claw grabs and turns dials;
  tool switching on the stick, use on the trigger [X45 DEV, Delgado].
  - *For ZIPTIDE:* scanning must *do* something (reveal a weak point, a translation fragment, a
    material for salvage), never just add an entry.

### 2.8 Deduction and epiphany

- **Obra Dinn.** Fates are confirmed only in batches of three correct answers, which "prevents most
  brute-force verification" [X57 PRESS]; Pope shifted the puzzle to identifying victims, "filling out
  a matrix of features", with clues placed in the environment; the cast shrank from a plausible
  120–200 to 60 [X58 PRESS; X59 DEV].
- **The Witness.** "modelling the feeling of epiphany with great care"; clearer, simpler puzzles
  strengthen it; the less arbitrary, "the more meaningful that epiphany is"; the world avoids
  "mental noise" so things "don't stand out unless we mean for them to"; "When you see something in
  a certain place, it feels intentional"; "In game design I really value clarity, and in fiction, I
  don't" [X49 DEV, Blow].
  - *For ZIPTIDE:* any deduction (e.g. which canal district a Trojan edit touched) confirms in
    batches. Keep Architect stonework visually quiet so one odd glyph reads as intentional.

### 2.9 VR-specific exploration and puzzles

- **Half-Life: Alyx.** Level designer Peters: after a table with a box was added, players "would try to
  just search every single corner"; a vent earlier players ignored got an item "because everybody
  wants to go over there" [X44 DEV]. (Prior source: Walker's 5–10% vs "everyone looks at the vent",
  room-by-room playtests, and pick-up percentages per item.)
- **The Room VR.** Weight and resistance had to be modelled so hands do not "flap uselessly" and
  objects do not feel "weightless"; in VR "the player's head is the camera", so the eye is guided
  by cues instead; "Leave some hard problems hard to add some grit" [X47 DEV, Meade].
- **Myst VR.** Grab "a knob and turn it"; controls placed so players need not "bend down"; sliding
  doors instead of hinged; optional puzzle randomisation for returning players [X46 DEV, Miller].
- **Into the Radius.** Anomalies are semi-passive until met; four rules: simple and small, limited
  area, independent, probes are the main way to interact; global anomalies must announce
  themselves and punish those who ignore them; cluster anomalies hold "highly valuable" artifacts
  and punish haste [X50 DEV]. Locations layer nature, 1987 infrastructure, the anomaly layer and
  explorer traces, with traces varying by distance from the centre [X51 DEV].
  - *For ZIPTIDE:* Bloom patches and Trojan "edit scars" can follow the ITR anomaly rules (small,
    self-contained, probed with the scanner or a thrown bolt, valuable salvage inside).

---

## 3. Wayfinding and interface research

| Finding | Numbers | Class |
|---|---|---|
| Habitual GPS use predicts worse spatial memory, fewer landmarks used and noticed, worse map drawing; dose-dependent over ~3 years | n = 50; landmarks noticed vs GPS experience r = −0.26; longitudinal hours of GPS vs map-drawing change r = −0.52 (n = 13, wide CIs) [X10] | [STUDY] |
| Room-scale VR maze, 20 s limit, fog ~2.5 m: Arrow > Minimap > Compass on composite navigation (0.49 / 0.31 / 0.15) and workload (TLX 25.9 / 31.3 / 37.2). Arrow users reported relying on the aid (24) not memory (3); unaided block reported memory most (39) | n = 42, 1,008 trials; learning not tested [X11] | [STUDY] preprint |
| Seated HMD with stick locomotion gave **worse** survey knowledge than desktop (cyclic order 13.9 vs 48.6; junctions 71.9 vs 84.4); authors blame missing body-based rotation and walking cues | n = 40 [X12] | [STUDY] |
| People navigate best in game levels whose street-network "entropy" matches where they grew up (grid vs organic) | n = 397,162, 38 countries [X13] | [STUDY] |
| Adding global landmarks did not significantly improve wayfinding in a mobile navigation game (preliminary) | very large online sample [X14] | [STUDY] |
| In 360° VR scenes, users finished exploring in ~19 s, ~50 fixations, attention clustered near the horizon; low-entropy scenes (few salient regions) drew attention faster; 70% of fixations fell in the 20% most salient regions | n = 169 [X15] | [STUDY] |
| Removing Battlefield 3's HUD did not hurt enjoyment; for experts, immersion rose (IEQ 133.8 vs 119.0, interaction p = 0.051), with higher cognitive involvement and control | n = 9 and 24 [X16] | [STUDY] |
| Diegetic ammo number on the weapon beat HUD ammo displays: 35% fewer dry-fire shots, ~20–26% faster reload; 70% preferred it | n = 20 [X17] | [STUDY] |
| Dynamic expressive lighting reduced players' scan time to find threats (no numbers given) | eye tracking, n not stated [X18] | [STUDY] poster |
| Coloured path lighting swayed path choice; red avoided, green or blue preferred | n = 10 lab + 171 online, student report [X61] | [STUDY] weak |

*For ZIPTIDE:*
- **No persistent arrow in exploration spaces.** An arrow is efficient but replaces the cognitive
  map [X10, X11]. Keep it only for accessibility or for a time-critical rescue, opt-in.
- **Rotation matters.** **[INF]** Physical turning builds better maps than stick turning [X12]. The
  canal skyline and the Lantern planet should be placed so that the player's *body* faces them at
  key decisions (e.g. a hub where you physically turn to see three weenies).
- **Global landmark plus local cues.** Lantern (the ringed giant) is a good orientation anchor, but
  [X14] warns that global landmarks alone may not improve route-finding. Local, district-specific
  cues (lantern colours, bridge shapes, sounds) must carry the route.
- **Data at the hand, not the eye corner.** If information must show, put it on Cal's tool or wrist
  [X17], not in a floating panel. The existing `WorldDiscoveryNodeRuntime` floating TextMesh
  ("TOUCH TO LOG") should become a physical light/sound state on the object (§6, DISC-7).

---

## 4. Guidance for ZIPTIDE

### 4.1 Discovery types and where each belongs

Eight discovery types, mapped to curiosity kinds [X8] and reward kinds [X9]. **[INF]** throughout.

| Type | Example in ZIPTIDE | Curiosity kind | Reward kind | W001 Toxic City | W002 Dry Cistern | Between moons |
|---|---|---|---|---|---|---|
| **Vista** (see it, go there) | the relay tower over the canals; the light-shaft far above | perceptual | sensory, access | tower and glass spires from the dock; Lantern rising over the roofs | the single surface shaft seen from the pump floor | Cinder visible from the Moss; the gate as a weenie in orbit |
| **Curiosity node** (open question) | relay signature older than the city; glyph plate matching the relay | conceptual | knowledge | relay vault | glyph-plate in the pump hall | a wreck's log naming another moon |
| **Shortcut** (opened from the far side) | a canal lock gate, a dropped ladder, a zipline you rig | conceptual | access | lock gate from CanalRow back to the dock | a pulley lift from the pump floor to the shaft mouth | a tide-current that shortens a later route |
| **Mechanism toy** (manipulatory) | a valve, crank or Architect socket that does something visible | manipulatory | sensory | bridge crank, lantern dimmer | sluice gate floods a channel | the Scrapper's own controls |
| **Salvage find** (physical, carried home) | an Architect tile, a Tideborn tool, a wreck log chip | ambiguous | facility or souvenir | market stalls, sunken barge | the flooded digger rig | derelicts between gates |
| **People and rumours** | a Tideborn who tells you where the old pumps go | conceptual | knowledge | dispatch hall, market | the pump keeper or rig crew radio | dock gossip on return |
| **Hazard puzzle** (risk/reward) | a Bloom cluster with salvage inside; a swarm nest | adjustive-reactive | facility | a toxic overflow pocket | a swarm nest with an ore vein | a debris field |
| **Content for no one** | fish flocking in a canal, a kid's chalk drawing, an echo | perceptual | sensory | everywhere, cheap | drips, bats, distant pump thrum | starfield detail, comms chatter |

### 4.2 The rumor graph: "the Board" on the Scrapper

Outer Wilds proved the log must exist and that its layout shapes understanding [X22, X23]; Tunic and
Ghost prove guidance can stay in the world [X30, X34]. ZIPTIDE spec **[INF, built on these]**:

**Diegetic form.** A physical board inside the Scrapper cockpit (a corkboard of salvaged sheet metal or
a dim Architect slate) that RILL projects onto. Each **curiosity** is a pinned object or photo-card;
each **clue** is a smaller card; strings show links. No floating 2D panel. Cards are physical
props the player can lift and turn (manipulatory curiosity). RILL's "the log" stays separate: it is
her incident tally and jokes; the Board is the shared mystery.

**Data model** (JSON beside the Forge route cards):

```json
{
  "curiosity": {
    "id": "cur_relay_signature",
    "label_evocative": "A handshake older than the city",
    "worlds": ["W001"],
    "state": "rumored|seen|explored|resolved",
    "unlocks_question": ["cur_cistern_glyphs"],
    "campaign_thread": "trojan_edits",
    "may_resolve_in_chapter": 3
  },
  "clue": {
    "id": "clue_glyph_plate_match",
    "points_to": "cur_relay_signature",
    "found_in": "W002",
    "source": "scan|person|object|rill_observation|vista",
    "missable": true,
    "rill_line_id": "w002_glyph_match"
  }
}
```

**Rules.**
1. **Three clues per curiosity, from at least two worlds or two sources** (Outer Wilds' original
   rule, secondary [X25]); essential curiosities get redundant clues on the job route (living_world
   04 §5).
2. **Labels are evocative, not literal** ("A handshake older than the city", not "Trojan relay
   edit") [X20].
3. **Unknown neighbours show as blank cards** (question marks [X25]), so every answer visibly opens
   the next question [X1, X6].
4. **No auto-waypoint from the Board.** The player may *pin* one curiosity; RILL then gives one
   diegetic cue on arrival in a world (her lens turns and pulses toward the region; a frequency
   ping on the wrist scanner rises in pitch facing it). This is the Ghost "wind" for ZIPTIDE
   [X33, X34] and the Subnautica radio signal [X40]. Opt-in only.
5. **Confirmation in batches.** Where a curiosity has a deduction (which district was edited), the
   Board confirms only when several links are right, Obra Dinn style [X57].
6. **No completion percentage, no counters** on the Board [X9, X52 reasoning]. A resolved card
   physically changes (the photo develops, the glyph lights).
7. **Downtime by design.** The Board is reviewed in the Scrapper between gates, so the flight home is
   the digest time Outer Wilds found necessary [X22].
8. **Campaign canon guard.** Each card carries `campaign_thread` and `may_resolve_in_chapter`, so a
   validator blocks any clue that answers a mystery earlier than the Story Bible allows
   (`STORY_BIBLE_V2.md` §2: the edits are human-made, revealed later).

**First-hour Board (example, inside canon).** Card 1: "A handshake older than the city" (W001 relay,
RILL's line). Blank card linked to it. In W002, the glyph plate fills the blank card: "The same hand,
underground" and adds a new blank: "The pumps were never for water" (digger rig log). Nothing is
answered in the first hour; two questions are linked and one new one opens.

**Cost.** Low on Quest: a few dozen card meshes in one atlas, one line renderer or baked strings,
updated only in the Scrapper. **Risk:** players ignore the Board. **Verification:** §5.2 test T-3.

### 4.3 Wayfinding without markers, per space

**Toxic City (canal city).** **[INF]** using [X26, X53, X54, X20, X33]:
- **Large triangles:** the relay tower, the oligarch glass spires, Lantern itself. Each district hub
  should show at least two weenies in different directions so the player chooses (BotW gravity).
- **Medium triangles:** bridges, arched canal crossings, moored barges that hide what is beyond.
- **Small triangles:** stalls, crates, steps that set the walking pace.
- **One readable rule per affordance,** taught early and never broken (Naughty Dog): e.g. zipline
  anchors always carry the same brass cleat and amber lamp; climbable pipes always have the same
  painted collar. Lantern colours are a district language: the job route is the warm lantern line
  (already in living_world 04), off-route rewards sit behind a different lamp colour.
- **People point the way** (Far Cry 5): the dispatch clerk, a boat-hand and a stall keeper each name
  a place by description, not by marker.
- **Water as gravity:** **[INF]** canal flow and boat traffic drift toward the market hub; the eye
  follows moving boats (motion is a weenie cue [X53]).

**Dry Cistern (dark).** **[INF]** using [X39, X42, X20, X50, X18]:
- **The light-shaft is the north star:** always visible from decision points on the way down; the
  route back up is always "toward the light" (relief, not fear).
- **Breadcrumbs in light:** phosphor veins thicken toward unexplored chambers; the headlamp cone is
  tuned so the next doorway is just out of reach (Subnautica fog tuning per chamber).
- **Sound as landmark:** the dead pumps' resonance gets louder toward the pump floor; dripping marks
  side passages; the swarm's chitter marks danger.
- **Trail markers left by earlier crews** (Outer Wilds underground fix [X20]): chalk arrows, rope
  anchors and a broken lamp line from the abandoned digger crew; following them is a choice, not a
  marker.

**Between moons (space).** **[INF]** using [X36, X24, X22]:
- Every moon visited should be visible from the next; the gate (Broadcast Tomb) is the orbital
  weenie.
- Distance is digest time: short flights (Outer Wilds crossed its system in about 1–2 minutes per
  a secondary account [X25]) with the Board in reach of the pilot seat.
- Comms chatter and wreck beacons act as "hearing about a distant object" clues; none becomes a pin
  unless the player pins it.

### 4.4 Density and pacing targets

No primary source gives a universal discovery density. The numbers below are **hypotheses** anchored
to the cited measurements, to be tested (§5).

| Target | Value | Anchor |
|---|---|---|
| Something new per room or space | 1 new interaction or view per bounded space | Valve's per-room question (prior source); [X44] |
| A question visible on arrival | within the first ~20 s of entering a space, one high-salience thing invites approach | 19 s full-scene exploration in VR [X15]; Verneau "immediately identifiable" [X21] |
| Room not readable from its threshold | ≥1 interesting object hidden from the doorway | room design in [X5] |
| Half-sure clues | each clue should support at least two plausible readings | [X2] |
| Answers open questions | every resolved curiosity adds ≥1 new blank card | [X1, X6] |
| Downtime after a reveal | a quiet traversal or Scrapper beat after each major clue | [X22] |
| Optional reward mix | lean toward access, knowledge and sensory; facility items rare and memorable | [X9] |
| Secrets tiering | essentials obvious and redundant; optional secrets partial and missable | [X31, X32] |

### 4.5 Revisit rules (adds to aaa_production/08 A6)

- **Recontextualise, not just repopulate.** A revisit should turn a seen object into a question mark
  (Tunic's bombable wall) [X31]: after W002, the glyphs on W001's relay and on canal stones read as
  "the same hand". **[INF]** Paint those glyphs in W001 from day one, quiet and unremarked [X49].
- **Changes have a fallback route.** When a revisit state breaks or floods a path, design the
  alternative for each failure, as Mobius did for Brittle Hollow [X20].
- **Shortcuts from the far side.** A door or lock first seen locked opens from the other side on
  return (access reward [X9]); Firelink-style hub logic [X38].
- **Optional randomisation for replay.** **[INF]** For Architect puzzles, a "fresh eyes" variant on
  second visit, as Myst VR offers [X46].

### 4.6 Physical rewards: things you carry home

The souvenir shelf already exists in the plan (aaa_production/08 A4). New from this research:
- **Souvenirs that are also clues.** A found object should sit on the Board or the shelf *and* point
  somewhere (a W002 glyph tile that matches a socket in a later world). **[INF]** This joins
  attachment and curiosity: the object is a question you own.
- **Souvenirs that are also keys** (Tunic recontextualisation): a Tideborn lock key that, back home,
  opens a Scrapper locker; a sea-glass lantern lens that changes a ship lamp's colour.
- **Scanning must pay.** Each scan yields one of: a translated fragment, a weak point, a salvage
  value, or a Board clue. Never a bare encyclopedia entry [X55].

### 4.7 Environmental puzzles in VR

**[INF]** built on [X46, X47, X29, X31, X44, X50]:
- **Physical, reachable, weighted.** Knobs that turn, levers with resistance and a click, all usable
  standing or seated without bending; doors slide rather than swing [X46, X47].
- **More than one answer.** Each blocker should accept at least two of: gravity glove, stun, cutting
  or salvage tool, a thrown object, a person's help (TotK multiplicative, Tunic soft gates).
- **The head is the camera.** Guide attention with light, motion and sound before the puzzle, not
  with text [X47, X48].
- **Keep one hard puzzle per world optional** ("grit" [X47]), off the critical path.
- **Hazard puzzles follow anomaly rules:** small, self-contained, readable, probed first, reward
  inside [X50].

### 4.8 Anti-checklist rules

- No towers that reveal icons; no minimap; no "X of Y found" per district [X52, X9].
- Wrist scanner blips: **[INF]** `ScanKind.Loot` and `ScanKind.Node` blips should be short-range and
  require an active pulse (a choice), never always-on.
- Discovery is told by people, sound, light and the Board, in that order.
- RILL comments on a discovery **after** the player engages with it, never before (avoid spoiling the
  half-certainty [X2]).

### 4.9 Fear and wonder, all-ages

- **[INF]** The Dry Cistern borrows Subnautica's "just out of sight" tension [X42] but with
  non-lethal stakes: darkness, scale and sound, with a constant visible way back (the light-shaft).
- **[INF]** Keep the answers of kid-facing mysteries wonder-shaped [X1 valence]: what is down there is
  old and strange, not cruel.

---

## 5. Verification methods

### 5.1 Before building: test the mystery on paper

- **Paper / text prototype of the rumor graph** (Mobius method [X22]): cards for locations, clues read
  aloud by a game master, limited moves. Pass if ≥ 4 of 5 testers can state the open question in
  their own words and choose a next destination for a reason. **[INF]**
- **Automated graph checks** (agent-runnable, no headset): every curiosity reachable; ≥ 3 clues each;
  every critical-path clue non-missable and redundant; no clue resolves a thread before its
  `may_resolve_in_chapter`; every resolved node opens ≥ 1 new node.

### 5.2 In headset: measure exploration and memory

| Test | Method | Pass threshold **[INF]** | Anchor |
|---|---|---|---|
| T-1 Heat map | log head position every second; plot per district | paths spread across ≥ 2 routes from each hub; no single corridor holds > 70% of time | BotW heat maps [X26] |
| T-2 Pick-up and visit rates | per optional item and per curiosity node | each optional node found by 20–80% of testers (0% = hidden, 100% = not a secret) | Valve percentages (prior); [X44] |
| T-3 Board use | count Board opens and pins per session | most testers open the Board unprompted at least once in the first hour | [X22, X23] |
| T-4 Sketch map | after 20 min in Toxic City, draw the canal hub, relay and dock | relay and dock correctly placed relative to each other by most testers | [X10, X12, X5] |
| T-5 Curiosity at thresholds | ask "how curious are you about what's in there?" (1–10) at 3 doorways | rating ≥ 6 at the vault and pump hall | [X5] |
| T-6 Path entropy | compute roaming entropy per room from the position log | rooms flagged "explore" beat corridors | [X5] |
| T-7 Located feedback | in-game "note" button that stamps world position | used to find confusion hot spots | Subnautica [X39] |
| T-8 Arrival read | time from entering a space to first approach of its key object | ≤ ~20 s | [X15, X21] |

---

## 6. Forge rules (reusable)

- **DISC-1 Question per space.** Every authored space declares one question it raises and one thing a
  player can find there.
- **DISC-2 Threshold rule.** No room's full contents are visible from its entrance; the room type is
  visible before entry.
- **DISC-3 Vision markers.** Greybox carries "see X from Y" markers; the art pass must keep X visible
  from Y (Mobius [X21]).
- **DISC-4 Triangle inventory.** Each district lists its large, medium and small triangles and at least
  two weenies per hub [X26, X53].
- **DISC-5 One affordance, one look.** Each traversal affordance has one visual rule used everywhere and
  never faked [X54].
- **DISC-6 Three clues.** Each curiosity has ≥ 3 clues from ≥ 2 sources; critical clues redundant.
- **DISC-7 No floating text for discovery.** World discoveries change light, sound or shape on the
  object; text only on the Board or on Cal's tool [X16, X17, X32].
- **DISC-8 Answer opens a question.** Every resolution adds a new blank card [X1, X6].
- **DISC-9 Scan pays.** Every scannable returns a useful result, not just a record [X55].
- **DISC-10 Two answers per blocker.** Physical puzzles accept at least two tool combinations [X29, X31].
- **DISC-11 No glory counters in exploration.** No percentage, tally or completion icon for discoveries.
- **DISC-12 Fallback for every changed path** on revisits [X20].
- **DISC-13 Canon guard.** Every clue and Board card carries a campaign thread and the earliest chapter it
  may resolve.

---

## 7. Relevance to existing ZIPTIDE systems

- `WorldDiscoveryNodeRuntime`: keep the one-shot contract; swap the floating TextMesh for a
  light/sound state change; emit an event the Board can subscribe to (GPT lane).
- `WristScanner` / `IScannable`: add a scan result type that carries a Board clue id; make Loot/Node
  blips pulse-only and short-range (GPT lane).
- RILL lines and follow-ups: a clue card can carry `rill_line_id`, so her follow-ups several gates
  later reference the Board rather than the HUD.
- Forge route cards W001/W002: add `vision_markers`, `triangles`, `weenies` and `curiosity_nodes`
  fields (agreement needed with GPT's Forge V2 owner).
- Claude art lane: Board card props, glyph decals for W001 that W002 later recontextualises, trail
  markers for the digger crew, district lantern colour language, light-shaft and phosphor vein
  dressing.

---

## 8. Open questions for Terry

1. Is the Board in the Scrapper the right home, or should it live on RILL (projected) only?
2. Opt-in "pinned curiosity" cue from RILL: on by default for younger players, or off by default?
3. Do we accept no map at all in Toxic City, or a found paper map Cal annotates (Hollow Knight /
   Firewatch style)?
4. Which W001 glyphs may be placed now as quiet seeds for the W002 match, within canon?

---

## SOURCES

| ID | Title | Author / studio | Year | URL | Class | Read |
|---|---|---|---|---|---|---|
| X1 | Curiosity, Information Gaps, and the Utility of Knowledge (working paper) | Golman & Loewenstein | 2014 | https://www.cmu.edu/dietrich/sds/docs/golman/golman_loewenstein_curiosity.pdf | [STUDY] theory | P |
| X2 | The wick in the candle of learning | Kang, Hsu, Krajbich, Loewenstein, McClure, Wang, Camerer (Psychological Science) | 2009 | https://www.cmu.edu/dietrich/sds/docs/loewenstein/WickCandleLearning.pdf | [STUDY] | F |
| X3 | States of curiosity modulate hippocampus-dependent learning via the dopaminergic circuit | Gruber, Gelman, Ranganath (Neuron) | 2014 | https://pmc.ncbi.nlm.nih.gov/articles/PMC4252494 | [STUDY] | P |
| X4 | The psychology and neuroscience of curiosity | Kidd & Hayden (Neuron) | 2015 | https://pmc.ncbi.nlm.nih.gov/articles/PMC4635443 | [STUDY] review | P |
| X5 | Curiosity shapes spatial exploration and cognitive map formation in humans | Cen, Teichert, Hodgetts, Gruber (Communications Psychology) | 2024 | https://pmc.ncbi.nlm.nih.gov/articles/PMC11685098/ | [STUDY] | P |
| X5b | VR research explores curiosity and spatial memory (press release for X5) | Cardiff University | 2025 | https://www.cardiff.ac.uk/news/view/2905348-virtual-reality-research-explores-curiosity-and-spatial-memory | [PRESS] | F |
| X6 | Interruption, recall and resumption: a meta-analysis of the Zeigarnik and Ovsiankina effects | Ghibellini & Meier (Humanities & Social Sciences Communications) | 2025 | https://www.kog.psy.unibe.ch/e48276/e1785865/s41599-025-05000-w1_ger.pdf | [STUDY] | P |
| X7 | The motivational pull of video games: a self-determination theory approach | Ryan, Rigby, Przybylski (Motivation and Emotion) | 2006 | https://www.rochester.edu/warner/lida/wp-content/uploads/2022/11/02bfe513dd59366750000000.pdf | [STUDY] | P |
| X8 | Integrating Curiosity and Uncertainty in Game Design | To, Ali, Kaufman, Hammer (DiGRA/FDG) | 2016 | https://dl.digra.org/index.php/dl/article/download/793/793 | [STUDY] theory | F |
| X9 | Redefining Videogame Reward Types | Phillips, Johnson, Wyeth, Hides, Klarkowski (OzCHI) | 2015 | https://core.ac.uk/download/33508023.pdf | [STUDY] | F |
| X10 | Habitual use of GPS negatively impacts spatial memory during self-guided navigation | Dahmani & Bohbot (Scientific Reports) | 2020 | https://pmc.ncbi.nlm.nih.gov/articles/PMC7156656/ | [STUDY] | P |
| X11 | Actionable Guidance Outperforms Map and Compass Cues in Demanding Immersive VR Wayfinding | Varshney et al. (UC Santa Barbara), arXiv preprint | 2026 | https://arxiv.org/html/2603.17238v1 | [STUDY] preprint | P |
| X12 | Desktop VR Is Better Than Non-ambulatory HMD VR for Spatial Learning | Srivastava et al. (Frontiers in Robotics and AI) | 2019 | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7805926/ | [STUDY] | P |
| X13 | Entropy of city street networks linked to future spatial navigation ability | Coutrot et al. (Nature) | 2022 | https://eprints.lancs.ac.uk/id/eprint/169239 | [STUDY] | A |
| X14 | Usage of landmarks in virtual environments for wayfinding: influence of global landmarks | Yesiltepe, Dalton et al. (Space Syntax Symposium) | 2019 | https://research-portal.uea.ac.uk/en/publications/usage-of-landmarks-in-virtual-environments-for-wayfinding-researc/ | [STUDY] preliminary | A |
| X15 | How do people explore virtual environments? | Sitzmann, Serrano, Pavel, Agrawala, Gutierrez, Masia, Wetzstein | 2017 | https://arxiv.org/pdf/1612.04335 | [STUDY] | P |
| X16 | Removing the HUD: the impact of non-diegetic game elements and expertise on player involvement | Iacovides, Cox, Kennedy, Cairns, Jennett (CHI PLAY) | 2015 | https://discovery-pp.ucl.ac.uk/1470398/1/chip0179-iacovidesA.pdf | [STUDY] | F |
| X17 | Evaluating the effectiveness of HUDs and diegetic ammo displays in first-person shooter games | Peacocke, Teather, Carette, MacKenzie (IEEE GEM) | 2015 | https://www.csit.carleton.ca/~rteather/pdfs/GEM2015_HUDs.pdf | [STUDY] | F |
| X18 | Visually directing user's attention in interactive 3D environments (poster) | Seif El-Nasr & Rao (SIGGRAPH) | c.2004 | https://history.siggraph.org/wp-content/uploads/2023/01/2004-Poster-082-El-Nasr_Visually-Directing-Users-Attention-in-Interactive-3D-Environments.pdf | [STUDY] poster | F |
| X19 | Gamer Motivation Model Reference | Quantic Foundry | 2019 | https://quanticfoundry.com/wp-content/uploads/2019/04/Gamer-Motivation-Model-Reference.pdf | [FACT-DOC] | P |
| X20 | The Intentionality of Wandering (interview with Alex Beachum) | Mobius Digital | 2016 | https://www.mobiusdigitalgames.com/blog/the-intentionality-of-wandering | [DEV] | F |
| X21 | From Design to Art With Love | Loan Verneau, Mobius Digital | 2015 | https://www.mobiusdigitalgames.com/blog/from-design-to-art-with-love | [DEV] | F |
| X22 | Demaking Outer Wilds | "Alex", Mobius Digital | 2015 | https://www.mobiusdigitalgames.com/blog/demaking-outer-wilds | [DEV] | F |
| X23 | Planet Progress | Mobius Digital | 2017 | https://www.mobiusdigitalgames.com/blog/planet-progress | [DEV] | F |
| X24 | Road to the IGF: Alex Beachum's Outer Wilds | Game Developer (quotes Beachum) | n.d. | https://gamedeveloper.com/design/road-to-the-igf-alex-beachum-s-i-outer-wilds-i- | [DEV] via press | F |
| X25 | Learning design insights from Outer Wilds | rigdern (blog summary of Beachum talks) | n.d. | https://rigdern.github.io/a/learning-about-learning/learning-design-insights-from-outer-wilds/ | [PRESS] secondary | F |
| X26 | CEDEC 2017 BotW field design talks, inline translation | Nintendo talk, trans. Matt Walker, compiled by idbrii | 2017 | https://gist.github.com/idbrii/e39fe96279aa1670319bfa521d907399 | [DEV] translated | F |
| X27 | Breath of the Wild open world analysis: gravity to go forward | Nic Phan (Game Developer blog) | 2019 | https://gamedeveloper.com/design/breath-of-the-wild-open-world-analysis-gravity-to-go-forward | [PRESS] analysis | F |
| X28 | GDC 17: Designing Zelda: Breath of the Wild (Takizawa art direction) | Thumbsticks | 2017 | https://www.thumbsticks.com/gdc17-designing-zelda-breath-of-the-wild/ | [DEV] via press | P |
| X29 | Ask the Developer: Tears of the Kingdom, part 4 | Nintendo | 2023 | https://www.nintendo.com/sg/interview/totk/04.html | [DEV] | F |
| X30 | The creation of Tunic's invaluable in-game manual | Andrew Shouldice, PlayStation Blog | 2022 | https://blog.playstation.com/2022/09/21/the-creation-of-tunics-invaluable-in-game-manual/ | [DEV] | F |
| X31 | Designing content for "no one": an interview with the team behind Tunic | Game Developer | n.d. | https://www.gamedeveloper.com/design/designing-content-for-no-one-an-interview-with-the-team-behind-tunic | [DEV] via press | F |
| X32 | How TUNIC weaves wondrous worlds inspired by inscrutable NES manuals | Game Developer (Road to IGF 2023) | 2023 | https://www.gamedeveloper.com/road-to-igf-2023/how-tunic-weaves-wondrous-unknowable-worlds-inspired-by-inscrutable-nes-manuals | [DEV] via press | F |
| X33 | Ghost of Tsushima interview: guiding wind and SIE Japan Studio | USgamer (quotes Jason Connell) | n.d. | https://www.usgamer.net/articles/ghost-of-tsushima-interview-guiding-wind-sie-japan-studio | [DEV] via press | F |
| X34 | Ghost of Tsushima creative director interview: why no waypoints | Android Central (quotes Connell) | 2020 | https://www.androidcentral.com/ghost-tsushima-creative-director-interview | [DEV] via press | F |
| X35 | See how Ghost of Tsushima's guiding wind came to life (GDC 2021 session preview) | GDC / Bill Rockenbeck | 2021 | https://gdconf.com/news/see-how-ghost-tsushima’s-guiding-wind-came-life-gdc-2021 | [DEV] summary | F |
| X36 | Hidetaka Miyazaki interview: exploring the unknowns of Elden Ring | GamesRadar / Edge | n.d. | https://www.gamesradar.com/elden-ring-fromsoftware-hidetaka-miyazaki-interview | [DEV] via press | F |
| X37 | FromSoftware's Hidetaka Miyazaki on the secrets of Elden Ring's development | Xbox Wire | 2022 | https://news.xbox.com/en-us/2022/05/27/from-softwares-hidetaka-miyazaki-on-the-secrets-of-elden-rings-development/ | [DEV] | F |
| X38 | Dark Souls 1 Design Works interview (fan translation) | FromSoftware, hosted by Fextralife | n.d. | https://darksouls.wiki.fextralife.com/Dark+Souls+1+-+Design+Works+Interview | [DEV] translated | P |
| X39 | Subnautica game director says Early Access saved the studio | Fandom (quotes Charlie Cleveland) | n.d. | https://www.fandom.com/articles/subnautica-charlie-cleveland-interview | [DEV] via press | F |
| X40 | Dive deep into the design of Subnautica at GDC 2019 (session preview) | GDC | 2019 | https://gdconf.com/news/dive-deep-design-subnautica-gdc-2019 | [DEV] summary | F |
| X41 | Subnautica 2 devs say it's an exploration game first | PC Gamer (quotes Gallegos, MacDonald) | n.d. | https://www.pcgamer.com/uk/games/survival-crafting/subnautica-2-devs-say-its-an-exploration-game-first-expanding-on-the-first-games-masterclass-in-designing-player-driven-discovery/ | [DEV] via press | F |
| X42 | Subnautica: Below Zero interview | Inverse (quotes David Kalina) | n.d. | https://www.inverse.com/gaming/subnautica-below-zero-interview-twofer | [DEV] via press | F |
| X43 | Subnautica's hands-off approach to storytelling is brilliant | PC Gamer | n.d. | https://pcgamer.com/subnauticas-hands-off-approach-to-storytelling-is-brilliant | [PRESS] | F |
| X44 | Half-Life: Alyx rewards players who search everything | The Escapist (quotes Vanaman, Peters) | n.d. | https://escapistmagazine.com/half-life-alyx-search-everything-valve-sean-vanaman | [DEV] via press | F |
| X45 | Futuristic Cold War VR comes alive in Vertical Robot's Red Matter | Epic Games (quotes Tatiana Delgado) | 2018 | https://www.unrealengine.com/en-US/developer-interviews/futuristic-cold-war-virtual-reality-comes-alive-in-vertical-robot-s-red-matter | [DEV] | F |
| X46 | Myst VR: how Cyan Worlds is modernising a classic | UploadVR (quotes Rand Miller) | n.d. | https://uploadvr.com/myst-vr-how-cyan-worlds-modernizing-pc-gaming-classic/ | [DEV] via press | F |
| X47 | How Fireproof Games brought The Room to PS VR | Barry Meade, PlayStation Blog | n.d. | https://blog.playstation.com/?p=222489 | [DEV] | F |
| X48 | Dev on Dev: The Witness, Obduction creators trade notes | PlayStation Blog (Blow, Miller) | 2017 | https://blog.playstation.com/2017/08/24/dev-on-dev-the-witness-obduction-creators-trade-notes/ | [DEV] | F |
| X49 | The Witness: modeling epiphany | Game Developer (quotes Jonathan Blow) | n.d. | https://gamedeveloper.com/design/-i-the-witness-i-modeling-epiphany | [DEV] via press | F |
| X50 | ITR Dev Diary #5 (anomalies) | CM Games | n.d. | https://cm.games/stories/itr-dev-diary-5 | [DEV] | F |
| X51 | ITR Dev Diary #3 (world and story) | CM Games | n.d. | https://cm.games/stories/itr-dev-diary-3 | [DEV] | F |
| X52 | Ubisoft explains removing towers and mini-map from Far Cry 5 | COGconnected (quotes Drew Holmes) | 2017 | https://cogconnected.com/2017/06/ubisoft-explains-towers-map-far-cry-5/ | [DEV] via press | F |
| X53 | What Mario learned from Mickey Mouse, part 3: decision making and weenies | Game Developer blog | n.d. | https://gamedeveloper.com/design/what-mario-learned-from-mickey-mouse---part-3-decision-making-and-weenies | [PRESS] designer blog | F |
| X54 | Uncharted 4 artist shares tips on making your game more readable | Game Developer (quotes Martin Teichmann) | 2016 | https://gamedeveloper.com/design/-i-uncharted-4-i-artist-shares-tips-on-making-your-game-more-readable | [DEV] via press | F |
| X55 | MIGS 2007: Retro Studios on the journey of Metroid Prime | Game Developer | 2007 | https://www.gamedeveloper.com/game-platforms/migs-2007-retro-studios-on-the-journey-of-i-metroid-prime-i- | [DEV] via press | F |
| X56 | Hollow Knight's ingenious map system | AV Club (Moises Taveras) | n.d. | https://www.avclub.com/hollow-knights-ingenious-map-system-ensures-theres | [PRESS] | F |
| X57 | Exploring Return of the Obra Dinn's rule of three | Film Stories | n.d. | https://filmstories.co.uk/features/exploring-return-of-the-obra-dinns-rule-of-three/ | [PRESS] | F |
| X58 | Everything changed between Return of the Obra Dinn's demo and launch | PC Gamer (quotes Lucas Pope) | n.d. | https://www.pcgamer.com/everything-changed-between-return-of-the-obra-dinns-demo-and-launch | [DEV] via press | F |
| X59 | For Lucas Pope, Return of the Obra Dinn was a bunch of appealing design problems | Game Developer | n.d. | https://gamedeveloper.com/design/for-lucas-pope-i-return-of-the-obra-dinn-i-was-a-bunch-of-appealing-design-problems | [DEV] via press | F |
| X60 | How Firewatch's UI enhances player immersion | Abhishek Iyer (Game Developer blog) | 2018 | https://gamedeveloper.com/design/how-firewatch-s-ui-enhances-player-immersion | [PRESS] blogger | F |
| X61 | The influence of coloured lighting on navigational decision making in virtual environments | Pleszewska (Aalborg University student report) | n.d. | https://projekter.aau.dk/projekter/files/785545521/The_Influence_of_Colored_Lighting_on_Navigational_Decision_Making_in_Virtual_Environments.pdf | [STUDY] weak | P |

**Gaps.** No primary transcript of Beachum's GDC talks or Cleveland's GDC 2019 talk was readable (video
only); Outer Wilds' rumor-mode details beyond X23 are secondary (X25). No source gives a measured
discovery density per minute for any game; every density figure in §4.4 is a hypothesis. No primary
Red Matter 2 or Hollow Knight developer source on scanning or maps was found outside prior URLs.
