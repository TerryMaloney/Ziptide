# 04 · Environmental storytelling

**Research section 4.** How places carry history and emotion, an original framework for ZIPTIDE, and
50 concrete opportunities for Toxic City that keep the campaign's mysteries closed.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md` (E-numbers unless shown); **[REC]** is
this document's recommendation.

---

## 1. What the evidence says

| Principle | Evidence |
|---|---|
| **The player reconstructs; the designer stages.** Environmental storytelling is "pull" narrative: the player asks *what happened here?* and the meaning lives between the clues. "It has to be possible to miss some things to make finding them meaningful." | E1, E2 [DEV]; E3 [STUDY] |
| **Show aftermath, not the event**: a crashed vehicle, a dropped piano. **Follow a predecessor's trail** ("Following Saknussemm"). Answer *where am I?* in about 15 seconds. Save the best dressing for destinations. Leave areas in shadow. | E4 [DEV] |
| **Every space has a function first.** BioShock's Rapture started each space from its fictional job, because arbitrary spaces confused navigation. | E7 [DEV] |
| **Retrofit shows history.** Blade Runner's city: systems "clapped on because the old one didn't work"; street level as leftover space under newer building. Prey layered corporate luxury over an older prison. | E21 [DEV]; E48 [DEV] |
| **Lived-in density comes from daily artifacts**; a home moves from sterile to lived-in to "the bark of a tree". Sparseness can also say "humanity is just scraping by". | E8, E9, E14 [DEV] |
| **Kits for structure, hero pieces for identity.** Players react faster to repeated *detail* than to repeated architecture. | E5 [DEV] |
| **Put the problem before the solution.** Lead players to the blockage first. Give the goal before branching the path. | E24, E25 [DEV] |
| **In VR, everyone looks under the desk.** Valve found nearly every VR player inspected the vent and the desk, so detail there pays; key items are lit subtly rather than painted yellow. | E11 [DEV]; E13 [PRESS] |
| **Essential information must be redundant** across spaces and artifacts. | E3 [STUDY] |
| **A change only matters in a place the player already knows.** Outer Wilds' crash-into-the-village opening failed because players didn't know the village yet. | E52 [DEV] |

**Known failures:** worlds "conveniently populated only by audio logs and corpses" [E18, PRESS];
audio logs as cheap, implausible telling [E17, PRESS]; repeated graffiti and decals losing impact
[E5, E16]; "anonymous" dressing that says nothing [E2]. No primary developer source was found for the
"skeleton tableau" cliché; it is critics' shorthand [E15, E18].

ZIPTIDE's tone charter already rules out the worst of these: all-ages, non-lethal, no gore, and
**every world has people** (`STORY_BIBLE_V2.md` §11). Toxic City tells its stories through the living,
not the dead.

---

## 2. An original framework: the Work Order

Cal is a repair technician; every space in ZIPTIDE can be written the way she would read it, as a
work order. Five fields, one line each, written **before** a space is dressed [REC, built on E4, E7,
E21, E24].

| Field | Question | Example (Canal One crane) |
|---|---|---|
| **Function** | What is this place for? | Lifts cargo from skiffs to the quay |
| **Fault** | What is wrong today, shown by its effects? | Frozen mid-lift since the relay dropped |
| **Last hands** | Who touched it last, and what did they leave? | The operator's mug and a half-filled manifest |
| **Now** | Who uses it today, and how? | Kids dare each other to touch the swinging crate |
| **Thread** | Which campaign thread does it feed, if any? | None (most spaces have none) |

**Five rules for using it [REC]:**
1. **One fault, shown three ways.** A fault reads through effect, sound and object (frozen crane, no
   motor hum, manifest stamped *pending clearance*). This is Jenkins' redundancy [E3].
2. **Mystery budget: at most one in five vignettes touches a campaign thread**, and never explains it.
   The rest are about people's lives. A city where everything is a clue is a puzzle box, not a place.
3. **People, not corpses.** Evidence of the living: laundry, chalk games, tally marks, queues of crates
   with names on them, a kettle. Nobody in Toxic City is found dead.
4. **Clues at hand height.** Under counters, in lockers, on workbenches, at the rail you lean on
   [E11]. Make them grabbable, with a sound [E13].
5. **The relay changes it.** Every Fault field that the relay outage explains gets an *after* state
   (`06_THE_WORLD_REACTS.md`). That gives the restoration hundreds of small payoffs for almost no cost.

**Three time layers on every street [REC, from E21, E48]:** (1) the old build, including anything
older than the Tideborn; (2) the retrofit (pipes, pumps, hull-plate patches clapped on); (3) today
(rust, tide lines, tarps, salvage, lanterns). The relay yard is where all three meet.

---

## 3. Canon guardrails for this list

Read with `STORY_BIBLE_V2.md` §3 (truth ladder), `docs/storyboard/W001_ToxicCity/README.md`,
`docs/design/FIRST_HOUR_DIRECTORS_CUT.md` §2–2b and `docs/storyboard/THEMATIC_SPINE.md` §3.3:
- **Chapter 1 teaches only:** *it's a job; repairs behave wrong; a signal has no sender.*
- **Never stated in W001:** that the relay is a containment seal, that a human edit wrote its
  signature, who Vex Bootstrapper is, what Cal is, the Trojan Project, the Foundry, the partner.
- **The waker log stays untranslated** (`THEMATIC_SPINE.md` §3.3). So does the Choir's notebook below.
- **The spine is sacred** (`STORY_BIBLE_V2.md` §9): roads, gates, landmarks and walked routes never
  change; only lots, roofs and dressing do. The two "edition" hints below (#27, #44) use exactly that
  rule, so they become meaningful in Chapter 2 without saying anything now.
- Locations are the approved layout in `docs/design/LEVEL1_SPATIAL_SCRIPT.md` §3–3c.

---

## 4. Fifty opportunities for Toxic City

**Cost scale:** **S** = existing kit props, decals and text, about half a day · **M** = placement plus a
small authored interaction or before/after state, one to two days · **L** = a new mechanic or system.
**Payoff** names where it lands; "W001" means it pays off inside the level.

### The quay and Berth Six
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 1 | Berth Six bollard | A "6" stamped over a ground-off older number | Berths were renumbered; the city reuses everything | Scan shows both paint layers | S | Numbered-doors motif; the five empty berths "poem" (`THEMATIC_SPINE.md`) |
| 2 | Berths 1–5 | Each moored a different way (rope, chain, clamp); chalk day-tallies on every post | Ships waited here a long time; some never left | Run a hand along the tallies; one dry RILL line | S | The beacon thread walks these berths at min ~43 (Director's Cut §2.4) |
| 3 | Quay crane cab | A mug, a manifest clipped to the dash, a crate frozen mid-swing | Cargo clearance died mid-shift | Read the manifest: *pending clearance* | M | After the relay, the crane finishes the lift (06) |
| 4 | Taser barrel range | Cans with scorch rings of different ages; a tally board in Tideborn marks | Dock workers practise stuns on their breaks | The toy beat (canon); your score is added | S | Proving Floors foreshadow (sport, non-lethal) |
| 5 | Dockmaster's booth desk | Open ledger, a stamp, work orders stamped NO CLEARANCE, a cold kettle, a stopped fan | The booth is paralysed by the outage | Stamp a page (a physical gag) | S | After the relay: fan turns, kettle steams |
| 6 | Dockmaster's booth window | A sun-faded postcard of the glass towers | He wants to live up-tier | Look only | S | Class divide, character |
| 7 | Vehicle pad | Tyre tracks out through the sea-wall breach, none returning; an empty hook labelled *survey* | Someone drove out to the flats and didn't drive back | You take the keys from the next hook | S | The expedition (`LEVEL1_SPATIAL_SCRIPT.md` §3b) |
| 8 | Skiff dock | A skiff with a long dent smeared with hazard-stripe paint not its own | Something big shoulders boats here | Touch the dent; RILL notices the paint | S | The canal stalker (§3c) |
| 50 | Cal's ship hull at the berth | Scorch-and-patch history; a previous owner's name scratched off a plate | Cal's ship has had other lives | Scan the plate: nothing legible | S | The prior-owner waker-log line; the glowing socket later |

### Canal One and the zipline
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 9 | Zipline platform | Pulley worn bright on one side; children's height marks on the post | The zipline is a daily commute, not a ride | Add your own mark (stays as a Forge V LS-6 mark) | S | Every world has people; return visit |
| 10 | Canal One walls | Three tide lines in three colours (green, brown, white crust) | The water has changed over the years | Scan dates the lines | S | Forge V LS-5 tide act; Tideborn deep history (W017, W030) |
| 11 | Canal pilings (seen from the skiff) | Tideborn numbers painted on every piling; under the paint of the oldest, a machined glyph nobody painted | The city stands on something older | Scan: no maker, no date | S | W002 ("Architect works under Tideborn mines"); Chapter 3. Not explained |
| 12 | Drifting cargo pods | Sealed pods whose clearance tags all expired on the same day | The day the relay failed | Tow one in for salvage | S | Dates the outage; matches "the same week instruments died" outside the wall (§3b) |

### Dispatch plaza
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 13 | Contract board | Layers of old contracts; a few yellowed slips carry the same `>_` signer as today's | Bootstrapper has posted here for a long time | Peel layers by hand | S | The Vex thread (Director's Cut §2b). Never explained |
| 14 | Plaza centre | A lantern shrine where people leave small things they repaired (a clock, a mended cup) | Tideborn pride in fixing things | Leave something you repaired; it stays | M | Return visits (LS-6 mark); later gate superstition |
| 15 | Objective board | Chalk count of days without the relay, crossed off, with a joke drawing | People have been waiting | Read | S | After: wiped, and *LIGHTS!* chalked in |
| 16 | The sightline triple | The relay mast's red strobe is the only red light in the city | The fault is the goal | Free (canon layout) | S | After: steady amber like the lanterns |
| 17 | Leaning Tower | Abandoned straightening scaffold; a crane arm welded in as a permanent brace; *STILL STANDING* painted on it | They gave up fixing it and made it a symbol | Vista only | S | City north; pride |
| 47 | Dispatch PA | A berth announcement cut off mid-sentence, looping its last half-phrase | The PA froze when the relay dropped | Audio only | S | After: the PA finishes the sentence (06) |

### Market Row
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 18 | Stalls | Half shuttered with *back when the lights are*; one open filter stall with its price chalked three times higher | The outage is choking trade | Read | S | After: stalls reopen, price wiped down (06) |
| 19 | Ration stall queue | Empty crates in a line with names chalked on them | People hold their place without standing there | Read the names | S | More people than you see; after, the crates are gone |
| 20 | Shutters at drone height | Scorch arcs; a welded mesh guard over one stall | The feral drones have been bothering the market | The drone fight happens here | S | *"Maintenance units shouldn't bite back."* Why they turned stays open |
| 21 | Public respirator rack | A hook per household, a few empty | Respirator culture; some families are away | Take a filter? (no: only look) | S | Tideborn daily life |
| 22 | Walkway chalk game | Hopscotch drawn as a canal map, the relay mast drawn as a sun | Children live here; the relay is the centre of life | Hop it (it registers your steps) | S | After: a new drawing appears |

### Canal Two bridge and the colonnade
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 23 | Old toll booth on the ring-walk bridge | A drone repair bench; a downed drone with its maintenance badge polished | A local was trying to fix the drones, not destroy them | Scan the badge: it matches the patrol drones | M | Non-lethal canon; the *to need* way of working |
| 24 | Bridge railing | Charms made of relay fuse caps | The Tideborn attach meaning to the relay | Read | S | The Choir's relay devotion (W004) |
| 25 | Colonnade corners | Shed husks at three ages (canon passport) | The Husk-Molter has lived here a long time | Kick a husk; it crumbles | S | *Look before you commit* (creature passport) |
| 26 | Colonnade pillar | A worker's chalk icon: a husk with an eye, *look twice* | Locals know the trick | Read | S | Teaches the counter-verb diegetically |
| 27 | One colonnade pillar | Newer, unweathered stone with no mortar seam; local graffiti avoids it | Something was replaced and nobody did it | Scan: no maker mark | S | Chapter 2, *someone is changing the worlds*. Never explained in W001 |

### The relay yard
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 28 | Yard gate to the housing | The last technician's trail: chalk arrows, a taped splice, one glove, a job card: *relay reseated twice, keeps dropping, sig odd? call Dispatch* | Someone fixed it before and noticed something | Follow the trail; read the card | M | The relay reads wrong (canon seed); the predecessor trail (E4) |
| 29 | Relay housing | Water line above the breaker, a burnt junction; the seal plate behind is spotless | A mundane flood, around something that doesn't age | Scan → panel → part → power (canon ceremony) | M | The relay's true nature stays sealed (W001 README §6) |
| 30 | Beside the yard fence | A Choir listener's folding chair, headphones looped on the wire, a notebook of transcribed static with one line circled | Somebody listens to this relay | The notebook is untranslatable | S | The Choir, the Broadcast Tomb (W004). Never translated |
| 31 | Yard fence | Service tags from every technician, dated back decades; the oldest in a script nobody writes now | Deep time | Read | S | Chapter 3 |

### Side alleys and the harbor east mole (off-route)
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 32 | Side alley A | Laundry across the lane; cooking smoke from a vent; a numbered door with an unlit lantern | A family lives right here | Knock: a voice answers, the door stays shut | M | After: their lantern lights |
| 33 | Side alley B | A low window marked *DON'T OPEN, FUMES* in three handwritings; a pipe patched with a respirator mask | Improvised survival | Look | S | Atmosphere |
| 34 | East mole | A capsized dinghy with a wind-chime of keys; a waker-log inside (canon) | Someone tried to leave by water | Take the log; it stays untranslated | S | The waker thread (`THEMATIC_SPINE.md` §3.3) |
| 35 | End of the mole | A hand-made signal mirror aimed at the flats | Someone was signalling the survey crew | Turn it; it flashes once, softly | S | The expedition |
| 45 | An off-route lantern | One lantern burns in a dark alley where no job goes | Someone keeps a light for someone | Follow it to a small reward | S | Allow misses (E2) |

### The glass towers (up-tier)
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 36 | Tower lobby, seen through glass | Clean stone, a polished security drone that isn't feral, a *residents only* glyph; the lights stay on through the outage | Up-tier runs on its own power | Look only | S | Class divide |
| 37 | Tower windows | Interior-mapped rooms: warm and lit high up, dark low down | Who has power | Shader only | S | After: the low city lights up too (06) |
| 38 | Service lift on a tower face | Stuck between floors, loaded with food crates going up | The low city feeds the high one | Look | S | After: it moves |
| 39 | The glyph-locked arch (canon) | Lanterns that won't light; Tideborn offerings at its base; worn knee marks | People pray at a door that won't open | Touch: nothing | S | Chapter 2 tease (canon) |

### Sea wall, tidal flats and the survey skiff
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 40 | Sea-wall breach | Braced with hull plates from different ships, each with its name welded on | The city patched itself with its retired ships | Read the names | S | Tideborn salvage culture |
| 41 | Tidal flats | Rows of wreck ribs, all pointing at the city | Ships tried to make harbour | Vista (the postcard drive) | S | *"This place doesn't want you to leave"* |
| 42 | Survey site | A line of survey poles that ends abruptly; the last pole bent toward the cargo cage | The crew was measuring something when the instruments died | Grabbing half B kills the vehicle's instruments (canon) | M | The artifact |
| 43 | Survey skiff cabin | Three bunks, gear packed in order, a crew list with three names | They left in good order: alive, not lost | Read the list | S | Later Lodge or Wake Guild cameo. Not resolved |

### City-wide motifs and systems
| # | Location | Visual evidence | Implied story | Player interaction | Cost | Payoff |
|---|---|---|---|---|---|---|
| 44 | Market Row doors | The numbered doors skip a number; that stretch of wall is blank and newer | Same rule as #27: something here was redone | Count the doors | S | Chapter 2. Pairs with #27 |
| 46 | Downed feral drones | Each drops a task chip; its last orders list a sender field that is blank | Who sent these drones their orders? | Read the chip on the wrist scanner | M | Chapter 1's *a signal has no sender* (W000). Not explained |
| 48 | Windows citywide | Tideborn keep a lantern in every window (catalog); most are dark | The outage reaches every home | Look | S | The house-by-house lighting in 06 |
| 49 | A canal-wall mural | A painted whirlpool gate ringed with warding marks | Tideborn are wary of the gates | Look | S | The first Ziptide at min ~45: they were right to be wary |

**Totals:** 50 opportunities; 42 are **S**, 8 are **M**, none needs a new system. Mystery budget: 10 of
50 touch a campaign thread (#11, #13, #27, #29, #30, #31, #34, #39, #44, #46), inside the one-in-five
rule, and none states an answer.

---

## 5. Discovery pacing [REC]

- **On the job route** (lantern-marked): #3, #5, #13, #15, #16, #18, #20, #25–#29. Essential
  information here is redundant (E3): the outage reads from the crane, the board, the PA and the stalls.
- **One step off the route**: #2, #9, #19, #22–#24, #30, #47. Seen by most VR players (E11).
- **Off-route rewards**: #32–#35, #44, #45. Missable on purpose (E2).
- **Change pass**: everything with an *After* payoff is listed for the before/after state in
  `06_THE_WORLD_REACTS.md` §3.
