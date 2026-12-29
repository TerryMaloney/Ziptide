# 06 · Cinematic audio on Quest 3S

**Research 6 of the Pilot 61 pack.** How premium games make sound feel expensive, and an original sound
identity for ZIPTIDE's ships, gates, RILL, districts, machinery, combat and discovery, sized for a
standalone Quest 3S.

**Labels.** [FACT-DOC] official docs · [DEV] developer testimony · [STUDY] academic or measured ·
[PRESS] journalism · [INF] this research's inference · [REC] this research's recommendation.
Sources: `sources/SOURCES_A.md` (A-numbers) and PR #131's `living_world/SOURCES.md` (E-numbers).
**No CPU, memory or voice cost in this document was measured on a Quest.** Where no source gives a
figure, the text says "no published figure" and gives a way to measure it (§9).

**What this builds on, and does not repeat.** `docs/audio/AUDIO_PRODUCTION_MASTER_PLAN.md` (the audio
law: buses, ducking, import law, IDs, captions, licensing), `docs/audio/AUDIO_VERTICAL_SLICE_QUEUE.md`
(34 first-20-minute asset rows) and `living_world/05_CINEMATIC_SOUND.md` (Toxic City sound map, bus
tree, voice-priority table, outdoorness value, cheap occlusion, the five-layer startup grammar, things
to avoid). This document adds: dynamic-range strategy, loudness targets, acoustic scale, machine
personality, layered impacts, transitions, silence and fatigue evidence (§1); a sound identity per
family with motifs, behaviours and assets (§2–§7); mix rules (§8); Quest cost notes and tests (§9);
conflicts (§10).

**Hard rules carried in.** Music is instrumental only: no choir, no hums, no wordless singing, no
musical vocalisation of any kind. Every music row carries a maker label, **Terry-made** or
**agent-made** (Terry, 2026-12-29, `living_world/05 §1`). RILL's signature, machine "voices" and walla
are SFX/Voice, not music. All-ages, non-lethal: disables are discharge and power-down, never pain.
Freedom contract: no sound is allowed to take the camera, locomotion or input; sound *invites*
attention, it never forces it. Never explain W001's mysteries: the relay's wrong handshake, its nature,
Vex Bootstrapper, Cal's identity, the Trojan Project, the Foundry. The sound can be *wrong*; it never
says *why*.

---

## 1. What the evidence adds (beyond PR #131)

### 1.1 Dynamic range: automatic HDR versus authored range

| Finding | Evidence |
|---|---|
| DICE built HDR audio for *Battlefield: Bad Company* to mix with real-world level approximations and an adjustable range, freeing time for polish | A1 [DEV] (GDC 2009) |
| The idea in one line: "every sound is important, but not at the same time". The loudest active sound sets the top of a sliding window; quieter sounds duck or go virtual | A4 [DEV]; A2 [FACT-DOC] |
| The ear spans more than 130 dB; a typical room reproduces about 40–50 dB, which is why a window is needed at all | A3 [DEV] |
| Only the **transient** of the loudest sound should move the window; letting tails drive it causes audible pumping. Start from a normal mix and push only a handful of sounds over the threshold | A3, A4 [DEV] |
| UI, non-diegetic music and narration usually sit **outside** HDR; many games keep critical dialogue out too | A3 [DEV] |
| Naughty Dog **rejected** HDR for *The Last of Us*: HDR makes quiet sounds easier to hear, and "things are scarier when you're straining to hear them". They drove range from tension and mood instead ("Parametric Dynamic Range") | A5 [DEV] |
| *Doom* (2016) made weapons the top priority: "Weapon sounds never get ducked by anything, not even VO" | A7 [DEV] |
| *Dead Space* built its range on contrast: the quietest moment (first zero-G, only breath and boots) sits just before "the loudest room in the game"; its score could move into "a blaring dissonant cacophony" with gameplay | A9, A10 [DEV] |
| Alien: Isolation used "dynamic contrast" and runtime (not baked) processing for a cinematic mix; a sound a second late turns horror into comedy | A22 [DEV] |

**What it means for ZIPTIDE [INF].** ZIPTIDE is mostly exploration, repair and short stun fights, with
wonder beats. TLOU's authored range fits that better than Battlefield's automatic window: the beats that
matter (relay restart, the first ziptide, the cistern pumps) are authored, so their range can be
authored too. Unity's mixer has snapshots (E41) and the master plan already relies on its ducking; it
has no built-in HDR window [INF], and building one is cost without proof.

**[REC] "Authored range, one sidechain."** Five mixer snapshots carry the range (§8.1). One sidechain
duck covers the only automatic case worth having: the player's own weapon discharge briefly ducks
Ambience (the master plan already has −2 dB; §8.2 adds Music). Revisit a true HDR window only if a
listening test (§9.3) shows combat clutter that snapshots cannot fix.

### 1.2 Loudness targets for a headset

| Finding | Evidence |
|---|---|
| Sony ASWG (2012): console −23 LUFS, handheld −18 LUFS, ±2 LU; measure ≥30 min of representative play with a BS.1770 meter | A25 [DEV] |
| PlayStation guidance (Feb 2024): console −24 LUFS ±2, mobile/portable −18 LUFS ±2, true peak ≤ −1 dBTP, loudness range ≤ 20 LU; for a platform with no standard, compare reference titles | A26 [DEV] |
| No VR loudness standard exists; headphone-style listening raises hearing-safety stakes and fatigue shortens sessions | A27 [PRESS] |
| The WHO–ITU safe-listening standard leaves gaming devices "reserved for future study" | A30 [FACT-DOC] |
| Meta: volumes "comfortable for long-term listening"; "loud or jarring sounds can cause discomfort or even pain" | A17, E40 [FACT-DOC] |

**Conflict [INF].** The master plan sets −16 LUFS integrated for the golden route. That is 2 LU louder
than the nearest published platform figure for a portable device (−18 ±2, A26), and it sits at the top
edge of that tolerance. Quest 3S plays through open-ear speakers by default, which may justify more
level, but no source gives a Quest figure.

**[REC]** Keep the master plan's true-peak law (≤ −1 dBTP, matches A26). Treat −18 LUFS ±2 as the starting
target and −16 as an alternative to test, with Terry's ear deciding: capture 30 minutes of the golden
route at both levels from the headset's speakers and from wired earbuds, and compare against two shipped
Quest titles played at default volume (A26's "reference titles" method). Keep loudness range ≤ 20 LU
(A26). Record the result in the master plan, not here.

### 1.3 Acoustic scale: how size is heard

| Cue | Evidence |
|---|---|
| Level falls ~6 dB per doubling of distance in free field, ~4 dB in one reverberant hall | A15 [STUDY]; A17 [FACT-DOC] |
| Direct-to-reverberant ratio (DRR) falls with distance; most useful indoors | A15 [STUDY] |
| Distant sources lose high frequencies; sounds with less top end seem farther away | A15 [STUDY] |
| Near-field (within ~1 m) is read from binaural level differences; the Meta SDK renders near-field within ~1 m | A15 [STUDY]; A18 [FACT-DOC] |
| Listeners overestimate near distances and underestimate far ones; most accurate near 1 m | A15 [STUDY] |
| Low sounds are hard to localise; localisation needs content above ~1.5 kHz | A17 [FACT-DOC] |
| Early reflections in the Meta SDK scale with distance: faint for near sources, near the direct level for far ones | A18 [FACT-DOC] |
| Rising-intensity harmonic sounds are treated as approaching and draw longer orienting than falling ones; the bias did not hold for noise | A16 [STUDY] |
| Alyx used the strider opening as its dynamic-range benchmark; scale and detail matter more in VR | E26 [DEV] |

**A recipe for "big" [INF, from the cues above].** No game source gives numeric pre-delay or tail values
for "big", so these are design inferences to tune by ear:
1. **Low end that is not localised** (sub and low-mid body) carries mass; a **localisable mid/high
   layer** (> ~1.5 kHz: rattles, hiss, chain) tells the player *where* (A17).
2. **Slow attack, long release** on the body layer; a fast attack reads as small and close.
3. **Lower DRR** (more reverb than direct) and **less top end** read as far; a big thing far away is
   quiet, dark and wet, not loud (A15).
4. **Pre-delay** separates the direct sound from the room: a short gap reads as a near wall, a longer gap
   as a big space (room-acoustics inference; no game source).
5. **Time**: big things take longer to start, stop and echo. The startup grammar (`living_world/05 §5`)
   is mostly about time.

### 1.4 Machine personality

| Finding | Evidence |
|---|---|
| WALL-E: "always give the impression of what WALL-E was thinking through sound"; short phrases played like an instrument; the motors of arms, head and treads join the voice so the whole machine expresses | A12 [DEV] |
| Pitch shape carries emotion: high, variable pitch = excited; rising = argumentative; slow falling = hesitant or sad; richer upper harmonics = happy | A13 [STUDY/DEV] |
| Power states have a grammar: a **truncated** sound means inactive; standby has a slow natural decay and a gentle rise on return | A13 |
| Beeps "quickly become an annoyance"; novel associative sounds work best | A13 |
| Titanfall 2's BT: three processing layers at once (cockpit speaker, external PA with distance slap, helmet radio) blended by where the player is; robot families "related but distinct" | A11 [DEV] |
| Doom: a simple synthetic hum can read "deadly and subtle at the same time" | A7 [DEV] |

**[INF]** A machine gets a personality from three things players can learn: a **timbre family**
(what it is made of), a **pitch contour** (what it feels) and a **rhythm** (how it works). ZIPTIDE gives
every machine family all three (§5).

### 1.5 Layered impacts and variation

| Finding | Evidence |
|---|---|
| Alyx: few hand-grab sounds for clarity, plus velocity-layered physics impacts; almost every object has its own shake sound | E26 [DEV]; E13 [PRESS] |
| Doors split into handle / swing / sweetener / end layers: 5 variants each gives 125 combinations (625 with sweetener). Layering costs voices, and the result must still sound like one kind of sound | A14 [DEV] |
| Titanfall 2 modelled weapons and machinery "from multiple perspectives and distances"; contact-mic recordings gave chassis weight | A11 [DEV] |
| Dead Space: necromorph voices from five or six animals; Doom: slightly distorted layered metal for chunk | A9, A7 [DEV] |
| The repo's weapon doc already specifies the Alyx-style head/body/LFE/tail model with 3–5 variations | `docs/design/WEAPON_FEEL_AND_ARSENAL.md` §1 Axis 3 |

**[REC] The ZIPTIDE impact stack.** Four layers, chosen per event, never all four by default:
**Transient** (0–30 ms, mono, spatialised, the "where"), **Body** (30–300 ms, the material),
**Low** (sub, non-spatialised, only for big events), **Tail** (the room, from the zone's reverb send
rather than baked, so it changes with the district). Short layers are PCM or ADPCM (A23). Randomise
each layer independently (A14) and keep one fixed **signature layer** for anything the player must
recognise (A14: fixed coin and alert cues).

### 1.6 Occlusion, obstruction and propagation

| Finding | Evidence |
|---|---|
| TLOU: reverb-portal propagation showed which door an enemy was nearer; "high SPL hear-through" let gunshots pass walls while voices stayed muffled; obstructed key dialogue kept its direct path unfiltered | A5 [DEV]; A6 (GDC 2014 abstract) |
| Titanfall 2: occlusion (attenuation + filtering) so nearer threats stand out | A11 [DEV] |
| Project Acoustics maps an occlusion value in dB through a designer curve (linear 0 → −100 dB recommended; −50 dB halves the effect) plus per-source multipliers and an outdoorness adjustment | A29 [FACT-DOC] |
| Meta's Acoustic Ray Tracing models geometry-based reflections, occlusion, obstruction and diffraction as an alternative to the "lightweight" shoebox model; the page gives no cost | A19 [FACT-DOC] |
| Arkham Shadow's director lists "ray tracing-powered audio" among the features that landed well | A21 [DEV] |

**[INF]** A Quest title shipped with geometry-aware audio, so it is feasible on this hardware class, but
no public figure says what it cost or what it displaced. ZIPTIDE's master plan defers occlusion; that
stays right for the slice.

**[REC]** When occlusion arrives, copy two TLOU ideas before any ray tracing: **hear-through by level**
(the relay's goal sound and alarms pass walls; walla does not) and **dialogue keeps its direct path**
(a RILL or NPC line behind a crate is quieter, never muffled into mush). Both are table values on the
existing cheap raycast plan (`living_world/05 §4.4`).

### 1.7 Reverberation and its cost

| Finding | Evidence |
|---|---|
| Meta SDK: one Room Acoustics component per scene, parameters changed at runtime; shoebox is the "lightweight" model | E39, A19 [FACT-DOC] |
| Arkham Shadow baked reverb and distant detail into pre-mixed 4-channel AmbiX beds, keeping only a few point emitters | A20 [DEV] |
| Hellion faked material transmission with two tiny impulse responses (an aluminium tube, a metal bucket) through convolution | A28 [DEV] |
| Alien: Isolation used convolution reverb on then-new consoles | A22 [DEV] |
| Alyx recorded impulse responses in concrete bunkers; flutter echo reads urban | E26 [DEV] |
| Steam Audio's ray-traced reflections are CPU-heavy, GPU offload Windows-only | E47 [FACT-DOC] |

**Cost on Quest: no published figure** for Unity's built-in reverb filter, a convolution reverb, or the
Meta shoebox on a Quest 3S. [INF] Convolution cost grows with impulse length; algorithmic reverb cost is
roughly fixed per instance; both run on the audio thread (A18), so they show up as DSP CPU in the Unity
Profiler's Audio module (A23), not as GPU time.

**[REC]** One shared reverb per zone on a send bus (never per source), algorithmic or shoebox first.
Use convolution only for a short "material" IR on hero moments (the Scrapper hull, the cistern shaft),
as Hellion did. Measure per §9.2 before adopting either.

### 1.8 Environmental transitions

| Finding | Evidence |
|---|---|
| Alyx fades ambience through doorways and drives a global "how outdoors is the player?" value | E26 [DEV] |
| Hellion's Atmosphere parameter (air pressure) progressively drives EQ, distortion, convolution, volumes and max distances; helmet state changes the mix | A28 [DEV] |
| Arkham Shadow's emitters hand off from ambisonic bed to directional sound as the player walks out of them | A20 [DEV] |
| Project Acoustics exposes an outdoorness adjustment from −1 to +1 per source | A29 [FACT-DOC] |

**[REC]** Keep PR #131's outdoorness 0–1 and add two more global values, each one parameter driving
several mixer controls (the Hellion pattern): **depth** 0–1 for the Dry Cistern (§4.2) and **pressure**
0–1 for the ship in space (§2.4). Three numbers cover every transition ZIPTIDE needs.

### 1.9 Silence

| Finding | Evidence |
|---|---|
| *Inside*: quiet passages raise the footsteps while everything else drops away, so the world's details become audible | A8 [DEV] |
| *Dead Space*: the quietest moment precedes the loudest room | A9 [DEV] |
| TLOU: tension comes from straining to hear | A5 [DEV] |
| A sound that stops (the fridge turning off) is itself noticed; a sudden change can break the soundscape | A14 [DEV] |
| Explosions can be preceded by a carved silence via the envelope | A4 [DEV] |

**[REC] Three kinds of silence, each authored.**
1. **The held breath** (0.3–0.8 s [REC, tune by ear]): before a big release, drop beds and music, keep
   the player's own hands and one machine. Used in every startup "seat" (§5.2) and the first ziptide.
2. **The listening room**: one quiet place per zone (PR #131's silence rule) where the bed is near zero
   and the player's own footsteps and hand sounds are raised slightly (the Inside move, A8).
3. **The world goes quiet**: a district-wide bed drop as a reaction, never as a cut. Fade over 1–2 s so
   it reads as the city holding its breath, not a bug (A14).

### 1.10 Auditory fatigue

| Finding | Evidence |
|---|---|
| Repetition causes listening fatigue; frequent sounds (steps, doors) matter more than rare ones; small annoyances add up to a "nuisance score" | A14 [DEV] |
| Dead Space shortened and simplified its loops and added a drifting patch so repeated passes differ | A9 [DEV] |
| Limbo regenerated fragmented ambience with random rate, volume, filter and pitch | E31 [DEV] |
| Avoid pure tones; separate sounds by frequency band to cut fatigue; keep volumes comfortable for long sessions | A17, E40 [FACT-DOC] |
| Beeps annoy quickly | A13 |

**[REC] Fatigue rules for ZIPTIDE** (each a checkable row):
- **Frequency slots.** Every always-on layer gets a band and no two share it in one zone: beds low and
  broad, machines mid, alarms in their own upper-mid band (E40), RILL in a clean slot above the beds
  (§3.3).
- **Repetition budget.** Any sound the player triggers more than ~30 times an hour (steps, grabs,
  holsters, zipline clips, Arc Caster shots) needs ≥ 4 variations per layer or two layers combined
  (A14). One fixed signature element stays the same so it is recognisable.
- **No pure tones** in loops (A17); the master plan's "no sustained pure tone > 30 s" stays.
- **The 45-minute test** (§9.4) is the fatigue gate.

### 1.11 Quest formats and voices

| Finding | Evidence |
|---|---|
| PCM for short effects (lightest CPU); ADPCM for noisy, frequent sounds (3.5× smaller than PCM, much lower CPU than Vorbis); Vorbis for medium effects and music | A23 [FACT-DOC] |
| Decompressed Vorbis uses ~10× its compressed memory (ADPCM ~3.5×); Compressed In Memory decodes on the mixer thread; each Streaming instance decodes separately with ~200 KB overhead | A23 [FACT-DOC] |
| Spatialise only nearby sounds; pan distant ones; limit concurrent sources; never stream music out of compressed bundles | A24 [FACT-DOC] |
| Meta's spatializer costs more than plain 3D panning; audio runs on its own thread | A18 [FACT-DOC] |

**[REC]** Amend the master plan's import law for impact-heavy families: frequent noisy one-shots
(steps, Arc Caster crackle, impacts, clatter) as **ADPCM + Decompress On Load** rather than Vorbis
q0.7 (A23 names exactly these). Keep PCM for sub-0.5 s UI and hand clicks. Music stays Streaming Vorbis.
This is an import-setting change only; measure memory before and after (§9.2).

---

## 2. Ships and Ziptide gate travel

Canon: the Scrapper is Cal's van, a utilitarian salvage rig with recycled parts, heat sinks, floodlights,
levers and toggle switches, a cab with roll cages and floor windows (`SHIPS_AND_FACTIONS.md` §3,
`STORY_BIBLE_V2.md` §8). The master plan says "the ship is a body" and every ship state change is first
an audio event. After the first ziptide the key stays seated in the hull socket and **glows faintly
forever** (`FIRST_HOUR_DIRECTORS_CUT.md` §2.7).

### 2.1 Sonic palette [REC]
Worn steel and aluminium panels, rubber seals, hydraulic sighs, a big low cooling fan, relay clicks,
heat-sink tick as metal cools, chain and cable on the cargo arm. Analog-warm: tape-saturated hum, not
clean digital tones. Wet: condensation drip in the cab, bilge slosh when it banks.

### 2.2 Signature motif (non-vocal) [REC]
**"Three and a settle."** Every ship state change is three mechanical events rising in pitch (clunk,
clunk, CLUNK, roughly a stepwise rise) and a settle (a hydraulic sigh that falls). Arming, landing gear,
hatch, cargo lock all use it with different materials. The player learns "three and a settle = the ship
did what I asked." The three-step rise is the ship's whole personality: dependable, a little stubborn.

### 2.3 Layers and behaviours

| Behaviour | Layers [REC] | Notes |
|---|---|---|
| **Cold start** (boarding, first wake) | Seat: master relay clunk, ~0.5 s held breath → Charge: inverter whine rising 2–3 s → Catch: the idle hum locks in, fan spins up → Spread: cab panels click on front to back, panned where they light → Settle: hydraulic sigh, heat-sink tick | Reuses PR #131's five-layer grammar so "startup = it worked" stays one language |
| **Idle** ("the body") | A low hum with a slow beat (two close partials beating, which avoids a pure tone, A17) + fan + random sparse ticks (ADPCM pool) | The beat is the "heartbeat-adjacent" idle the master plan asks for; slow enough not to read as a pulse alarm |
| **Idle, changed ship** (after W002) | Same idle plus a faint, clean high partial from the key socket, felt more than heard, panned to the socket | The changed ship is the story (`FIRST_HOUR_DIRECTORS_CUT` §9.3). It never explains; it is just *there* from then on |
| **Load / stress** (boost, heavy cargo, gate pull) | Hum pitch and fan rise with load; panel creaks from the strained side; a ratchet buzz in the floor | Pitch follows `speed01`; Cozy preset scales intensity down (vertical slice row `aud.flight.engine_state`) |
| **Damage / failure** | The idle's beat speeds and goes irregular; one panel rattles; the fan **truncates** (A13: truncated = inactive) then restarts | Caption twin `[SHIP ALERT]` per master plan §5 |
| **Shutdown** | Settle without the three: fan winds down over 3–4 s, relays release in reverse order, a last tick | Long release = big (§1.3) |

### 2.4 Gate travel: the first ziptide and every one after [REC]
Canon staging: PUNCH IT → cast-off rails → the `ZiptideGateEffect` erupts around the ship (26 pillars
off the hull, a whirlpool crest, the destination's palette tinting the tide) → arrival. Camera never
moves; the rig never parents. Existing rows: `aud.ship.punchit_armed`, `aud.ship.punchit_ignite`,
`aud.travel.crest_wash`, `aud.travel.arrival_settle`.

The design, in time order:
1. **Arm** (`punchit_armed`): the ship's "three and a settle", then the cab goes quiet except the key
   socket partial. Music, if any, drops out (held breath).
2. **Ignite**: the cast-off rails fire as a hard mechanical release (transient + body + low).
3. **The pull**: a water roar *built in reverse* (rising, not falling) under a sub swell. A16's looming
   bias says rising intensity reads as approaching; here the tide comes *to* the ship.
4. **The pillars**: 26 short tuned metal strikes, one per pillar, placed at each pillar's real position
   around the hull, arriving in sequence. Tuned to the gate's interval (§3.2). No Doppler (master plan);
   no hard pans held > 1 s (master plan §5).
5. **The crest**: the ship's hull creaks under load (§2.3 stress), the pressure value (§1.8) rises,
   high frequencies drop as if the hull were underwater, then everything stops for a beat.
6. **Arrival** (`arrival_settle`): the destination's bed fades in from its quietest element first, and
   the ship's idle resolves to the new world's bed key (vertical slice row).

**Mix rules.** The gate is the loudest authored event in the first hour; it sets the true-peak ceiling,
so it is mastered first and everything else is placed below it (the Alyx "strider as benchmark" idea,
E26). Gate flash photosensitivity limits (`COMFORT_AND_ACCESSIBILITY.md`) apply to its sound too: no
rapid repeated stabs.

**Space travel (cockpit in vacuum).** The cab is pressurised, so the player hears the ship, not space.
Outside sounds (debris, the Catch rings, other ships) reach the player only **through the hull**:
low-passed, resonant, felt as thumps (Hellion's contact-only model, A28). A ring passing close is a
hull groan, not a whoosh. The pressure value drives this.

### 2.5 Quest notes
Ship idle and gate are 2D/stereo beds plus a few 3D point sources; budget ≤ 6 voices at peak [REC] inside
the master plan's 24 cap. Gate pillars are 26 *events*, not 26 voices: fire them in a sequence with
`maxVoices`≈4 on the pillar family and let earlier ones finish (they are short). Cost: no published
figure; measure the gate sequence's DSP CPU peak (§9.2).

### 2.6 Ship asset list

| ID | Ch / Sp | Fmt [REC] | Label | Pri |
|---|---|---|---|---|
| aud.ship.relay_seat | M / 3D | PCM | SFX | P1 |
| aud.ship.inverter_charge | M / 3D | ADPCM | SFX | P1 |
| aud.ship.idle_hum (exists in queue) | S / 2D | Vorbis loop | SFX | P2 |
| aud.ship.idle_keyed | M / 3D at socket | Vorbis loop | SFX | P2 |
| aud.ship.state_three_settle.{arm,hatch,gear,cargo} | M / 3D | PCM | SFX | P1 |
| aud.ship.stress_creak.a–d | M / 3D | ADPCM | SFX | P2 |
| aud.ship.fan_truncate | M / 3D | PCM | SFX | P2 |
| aud.ship.shutdown | S / 2D | Vorbis | SFX | P3 |
| aud.travel.tide_pull_reverse | S / 2D | Vorbis | SFX | P1 |
| aud.travel.pillar_strike.01–06 (pitched set) | M / 3D | PCM | SFX | P1 |
| aud.travel.hull_contact.a–d | M / 3D | ADPCM | SFX | P2 |

---

## 3. Gates and RILL

### 3.1 Gates (the tide-gates as places, not just transit) [REC]
**Palette:** wet stone and old tuned metal; deep water moving through channels; a faint standing
resonance like a large tuned bar struck once long ago. Gates are Foundry work, older than any people, so
their timbre family is "too-clean": intervals that are exact, beats that never drift.

**Motif — "the gate interval":** two tones a wide interval apart, played by struck metal, never by
voice. Dormant gates sound only the lower tone, faintly, at long irregular gaps. An awake gate sounds
both. Do not tie the interval to any explained meaning.

| Behaviour | Sound [REC] |
|---|---|
| Dormant | Low tone every 20–40 s (randomised), water through channels, wind across the ring |
| Waking | The upper tone appears, quiet; channel water speeds; pillars begin ticking as they warm |
| Open (travel) | §2.4 |
| Closing | Upper tone falls away first, lower tone rings out long (big = long release, §1.3) |
| Wrong / interfered | **Reserved.** If a later world needs a gate that sounds wrong, the wrongness is a beat that drifts, never an explanation |

### 3.2 Gate asset list

| ID | Ch / Sp | Label | Pri |
|---|---|---|---|
| aud.gate.dormant_tone | M / 3D | SFX | P2 |
| aud.gate.wake_tone | M / 3D | SFX | P2 |
| aud.gate.channel_water_loop | M / 3D | SFX | P2 |
| aud.gate.pillar_warm_tick.a–d | M / 3D | SFX | P3 |
| aud.gate.close_ring | M / 3D | SFX | P3 |

### 3.3 RILL

Canon: RILL is the half-dead drone on Cal's shoulder, 40,000 years old, dry, glitchy, deadpan; its
memory arc runs Dormant → Stirring → Remembering → Unsealing → Integrated (`STORY_BIBLE.md`,
`RillLineAuthor.cs`). Subtitles carry every line; there is no VO cast (`RillLineAuthor.cs` header).
The master plan gives RILL a soft synth chime signature that precedes every subtitle and is its audio
caption (`aud.rill.signature`, `aud.rill.signature_end`). RILL sits at the shoulder, 2D, not a
localisation puzzle (master plan §4).

**What the evidence adds.** WALL-E's motors joined its voice (A12); power states read through
truncation and decay (A13); beeps annoy (A13); Titanfall's BT is one character heard through several
"speakers" (A11).

**Palette [REC]:** a small, slightly damaged machine: a micro-servo with a worn gear (one tooth that
catches), a tiny cooling fan that sometimes stutters, a capacitor tick, and the chime: a soft, bell-like
FM or glass tone, **instrumental, not vocal**, in a clean mid-high slot above the beds (§1.10).

**Signature: "the chime that doesn't finish."** The chime is a short three-note figure. How much of it
plays is RILL's state, so the arc is heard before it is read:

| Memory state | Chime | Servo / fan | Notes |
|---|---|---|---|
| Dormant | First note only, then a **truncation** (A13) and the servo's tooth-catch | Fan stutters every few lines | "Systems nominal. I think." already lives here |
| Stirring | Two notes; the third sometimes lands, sometimes not (random, ~1 in 4) | Servo smoother; stutter rarer | Questions leak through |
| Remembering | Three notes, with the third slightly detuned | Fan steady | The detune is the "almost remembering" |
| Unsealing | Three notes, in tune, plus a soft low partial | Quiet | |
| Integrated | Three notes and a gentle fall (A13: falling = calm, settled) | Near-silent | A peer, not an instrument |

**Behaviours [REC].**
- **Line start:** servo turn (RILL "looks" at Cal) → chime → subtitle. The servo is the WALL-E move: the
  body speaks first (A12).
- **Joke lines** (`Incident log: …`): a dry two-tick from the capacitor after the line, like a
  deadpan click. Same sound every time (signature, A14), so it becomes RILL's laugh without being a laugh.
- **Unprompted lines** (later arc): no servo turn; the chime arrives on its own. The absence is the
  tell.
- **Damage/stun near Cal:** fan stutter + truncated chime, no line. RILL is half-dead, not invulnerable.
- **Idle:** silent. A shoulder companion that hums all the time is the fastest route to fatigue (§1.10).
  At most a servo adjust every 60–120 s [REC], never during dialogue.

**Mix rules.** Voice bus. RILL's chime ducks Music −8 dB and Ambience −4 dB per the master plan. RILL
never ducks the player's weapon (§8.2). The chime's band must be checked against the Arc Caster crackle
and alarms so a RILL cue during combat stays readable (§9.3 test).

**When VO arrives (open decision).** Burtt built WALL-E's voice from a processed human performance
(A12). A processed spoken line for RILL is dialogue, not music, so the no-vocals music rule does not
forbid it; but it is a casting and tone decision for Terry, and the chime-and-servo signature should
stay either way as the caption twin.

**RILL asset list**

| ID | Ch / Sp | Label | Pri |
|---|---|---|---|
| aud.rill.signature (exists) → split into aud.rill.chime_n1/n2/n3 + aud.rill.chime_n3_detune | M / 2D | Voice (SFX, not music) | P1 |
| aud.rill.servo_turn.a–d | M / 2D near | Voice | P1 |
| aud.rill.servo_tooth_catch | M / 2D | Voice | P2 |
| aud.rill.fan_stutter.a–c | M / 2D | Voice | P2 |
| aud.rill.cap_tick_deadpan | M / 2D | Voice | P2 |
| aud.rill.low_partial (Unsealing+) | M / 2D | Voice | P3 |

---

## 4. Districts

### 4.1 Toxic City (W001, Toxic Venice on the Moss)
PR #131 already maps the nine zones (beds, emitters, one-shots, reverb) and the relay's missing-beat
goal sound (`living_world/05 §3, §4.6`). This section adds the **district signature** idea and the
transitions.

**Signature rhythm per zone [REC].** Each zone has one working machine whose rhythm is unique and
learnable, so a player with eyes closed can say where they are (Lynch's "districts", E19, carried into sound):

| Zone | Signature machine | Rhythm (example) | Key colour |
|---|---|---|---|
| Quay / Berth Six | Crane winch ratchet | three clicks and a long haul | Ship idle's key |
| Canal One | Pump thump | slow two-stroke, slightly uneven | Low, wet |
| Dispatch plaza | Contract-board relay | quick clicks in pairs | Bright mid |
| Market Row | Stall fans and a sizzle | steady whirr, random sizzle bursts | Busy mid |
| Colonnade | (none) | silence is the signature | — |
| Relay yard | The relay | the buzz with the missing beat | Off-key on purpose |
| Side alleys | Cooking vent | breathy fan, door rattle | Muffled |
| Tower lobby | Security drone's fan | perfectly even (sterile) | Clean, cold |
| Tidal flats | Survey instruments | sparse ticks far apart | Huge, dry |

**After the relay restart** (`living_world/05 §5`, `06 §3`): every signature machine picks up the
relay's now-complete beat for a few cycles, then returns to its own rhythm. The city "agrees" once.
This tells the player the repair mattered without a word, and explains nothing about the relay.

**Transitions.** Outdoorness (PR #131) handles bridges and doors. Zone signature machines are 3D point
sources with modest max distance (25 m per master plan World family), so moving between zones crossfades
naturally; no scripted swap is needed [INF].

### 4.2 Dry Cistern (W002, "Cinder" in v2)
Canon: pitch-black ancient waterworks under the city, headlamp-dependent, drop shafts, one surface
light-shaft as landmark, cistern pumps, an ore-bucket conveyor, a swarm nest, a flooded digger rig;
audio brief: "Dripping, deep reverb, low pump-thrum that returns as the machines come online;
skittering for the swarm" (`W002_DryCistern/README.md` §4, §12, §13).

**Palette [REC]:** water drops on stone at many depths; slow air movement down shafts; old masonry
ticking; the stonework's own resonance (a low, very long ring when something heavy strikes it);
the conveyor's buckets; the swarm's skitter.

**The depth value [REC].** One 0–1 value from the shaft mouth (0) to the pump floor (1) drives (Hellion
pattern, A28): reverb send and decay up; high-frequency air down; the surface light-shaft's faint
outside sound (wind, a distant city hum) fades out by depth 0.5; drip density up. One number makes the
descent audible.

**The drip clock (signature).** One drip near the shaft hub falls at a steady, slow interval. It is the
cistern's metronome: the player hears it on arrival, it continues under everything, and when the pumps
come back the pump-thrum locks to its tempo. **Don't** make it perfectly regular forever (fatigue,
§1.10): let it drift ±10% [REC] and pause occasionally.

**Behaviours.**
- **Dead pumps:** a faint, irregular metal tick as the pump casing settles; no hum.
- **Restart** (mission 4): the five-layer startup on the biggest machine in the game so far: very long
  charge, the thrum catches, then the drip clock, the conveyor and the pump all land on one beat. The
  reverb carries the restart down the shafts, so the player hears the city's water come back far away.
- **Swarm presence:** skitter tied to real positions (Alien: Isolation's vent rule, E27); the nest has
  its own bed that the swarm's skitter sits on, so silence near the nest is louder than skitter.
- **Glyph-plate:** the pump-control plate matches the relay's glyphs (`W002 README` §3). Its sound is
  the relay's missing beat, *played once, complete*, when the plate is first scanned. An echo, not an
  explanation: nothing says what the match means. [REC] (Do not add a line about it; Terry may veto if
  it reads as too strong a hint.)

### 4.3 District asset list

| ID | Ch / Sp | Label | Pri |
|---|---|---|---|
| aud.w001.sig.crane_ratchet | M / 3D | SFX | P2 |
| aud.w001.sig.pump_thump | M / 3D | SFX | P2 |
| aud.w001.sig.board_relay | M / 3D | SFX | P2 |
| aud.w001.sig.stall_fan_sizzle | M / 3D | SFX | P3 |
| aud.w001.sig.vent_fan | M / 3D | SFX | P3 |
| aud.w001.sig.tower_drone_fan | M / 3D | SFX | P3 |
| aud.w001.city_agrees (relay-restart response, per machine) | M / 3D | SFX | P2 |
| aud.w002.drip.a–h | M / 3D | SFX | P1 |
| aud.w002.drip_clock | M / 3D | SFX | P1 |
| aud.w002.shaft_air_loop | S / 2D | SFX | P1 |
| aud.w002.stone_ring | M / 3D | SFX | P2 |
| aud.w002.pump_dead_tick.a–c | M / 3D | SFX | P2 |
| aud.w002.pump_restart (5-layer set) | M / 3D | SFX | P1 |
| aud.w002.conveyor_bucket.a–d | M / 3D | SFX | P2 |
| aud.w002.glyph_answer | M / 3D | SFX | P2 |

---

## 5. Machinery

### 5.1 Three timbre families [REC]
Machines get their personality from **material, contour and rhythm** (§1.4). Three families cover
everything in Chapter 1:

| Family | Who made it (in fiction) | Material | Contour | Rhythm |
|---|---|---|---|---|
| **Patchwork** | Tideborn and Lodge repairs | Mixed metals, rubber, chain, cable ties | Rises with effort, sighs when done | Uneven, human |
| **Foundry** | The world-forge underneath (never explained) | Stone, glass, tuned metal | Flat, exact | Perfectly even, sometimes inhumanly long |
| **Corporate** | Tower interests, polished drones | Plastic, clean motors | Smooth, no character | Even and short |

A repaired Foundry machine (`to spec` vs `to need`, `STORY_BIBLE_V2` §4) could sound different by
closing choice: **to spec** returns the clean Foundry rhythm; **to need** keeps a Patchwork element (a
chain rattle, a rubber squeak) in its idle. [REC] This makes the player's choice audible in the world
without labelling it good or bad, and costs one extra idle variant per repairable machine.

### 5.2 Behaviour grammar (all machines)

| State | Rule [REC] | Evidence |
|---|---|---|
| Startup | PR #131's Seat → Charge → Catch → Spread → Settle, scaled by size (bigger = longer charge, longer settle) | `living_world/05 §5`; A13 |
| Idle | A loop of 8–12 s plus 1–3 random one-shot ticks (ADPCM pool); never a pure tone | A14, A17, A23 |
| Stress / load | Pitch and density rise with load; the localisable rattle comes from the strained part | §1.3 |
| Failure | **Truncation**: the idle cuts mid-cycle, a last mechanical event, silence | A13 |
| Broken (waiting for repair) | Sputter that never completes a cycle; 2 s gaps (master plan) | vertical slice `machine_broken_loop` |
| Repaired | The same machine's complete cycle; "healthy ≠ broken" blind-listenable (vertical slice test) | |

### 5.3 Machinery asset list (generic set; per-machine variants are data)

| ID | Label | Pri |
|---|---|---|
| aud.machine.patchwork.{seat,charge,catch,settle} | SFX | P1 |
| aud.machine.foundry.{seat,charge,catch,settle} | SFX | P2 |
| aud.machine.corporate.{seat,charge,catch,settle} | SFX | P3 |
| aud.machine.tick_pool.{patchwork,foundry,corporate}.a–f | SFX | P2 |
| aud.machine.truncate.{patchwork,foundry,corporate} | SFX | P2 |
| aud.machine.to_need_layer.a–c | SFX | P3 |

---

## 6. Combat (non-lethal)

Canon: Cal disables, never kills; disables are **discharge** (crackle, capacitor whine-down, clatter)
and creatures power down "like machines exhaling" (master plan §2). Enemies in the first hour: feral
drones (Peekbot), the swarm (W002), SpikeStalker (a mechanical biped), the canal stalker. The Arc Caster
is a chain-lightning stun gun (draft PR #106; its code was not readable in this pass).

### 6.1 Evidence that shapes combat sound
Doom never ducks weapons (A7); Titanfall ranks enemy sounds by threat and aim (A11); TLOU lets loud
sounds hear-through walls (A5); Alyx's few clear hand sounds plus layered impacts (E26); the repo's
4-layer weapon model (`WEAPON_FEEL_AND_ARSENAL.md` Axis 3); the shotgun lesson that the target's
reaction must match the gun or the gun fails (SOURCES_F F21).

### 6.2 The Arc Caster [REC]
**Palette:** capacitor whine, a dry electrical crack, ozone-y sizzle, a mechanical vent, metal ringing
where the arc lands. Bright but not harsh: crackle energy above ~2 kHz for localisation (A17), with the
painful 2–5 kHz region tamed by EQ [INF].

**Signature: the chain count you can hear.** Each jump of the chain adds one short "tick-crack", each a
step higher in pitch. Three hops = three rising ticks. The player hears how many targets were hit
without looking, and the rising contour reads as excitement (A13).

| Stage | Layers |
|---|---|
| Ready (draw from belt) | Capacitor settling whine, a soft click (paired with the holster haptic, F doc) |
| Trigger | Mechanical click at the hand (PCM, near-field) — the *only* layer at the gun that is never randomised |
| Charge (if held) | Whine rising; haptic rises with it (F doc §4.1) |
| Discharge | Transient crack at the muzzle (3D) + body sizzle + **Low** only on a full charge + **Tail** from the zone reverb send (the relay yard rings short and bright; the colonnade rings long) |
| Chain hop ×N | Tick-crack at each target, pitch +1 step per hop |
| Hit confirm | At the target (vertical slice `taser_hit` rule); distinct from the discharge |
| Vent / cooldown | A short exhale of air and a ticking cool-down; the gun is "breathing" |
| Overheat / dry | Truncated whine (A13) + dull click; never a buzzer |

**Mix:** the player's discharge is never ducked by Ambience or Music (A7); it may briefly duck them
(§8.2). RILL lines are not spoken over a discharge: if a RILL line is queued during combat, it waits for
a 1.5 s gap in player fire [REC].

### 6.3 Drones and creatures [REC]

| Enemy | Identity | Telegraph (≥1 s before attack, vertical slice law) | Disable ("exhale") |
|---|---|---|---|
| **Peekbot** (feral drone) | Two small rotors slightly out of tune (a beating hum, not a pure tone) + a shutter-blink click when it "looks" | Rotors rise in pitch and the shutter clicks fast | Rotors wind down unevenly, shutter half-closes, a light clatter as it lands |
| **Swarm** (W002) | Many tiny skitters; one shared aggregate voice per cluster, not one per bug | Skitter density rises, then a sharp collective stop (silence before the lunge; the `[CREATURE NEARBY]` caption still fires) | A spray of small clicks dropping in pitch, then silence |
| **SpikeStalker** (mechanical biped) | Heavy servo steps, a hydraulic hiss between steps, a slow scan whir | Servo whine rises and the step rhythm stops (it plants) | A long hydraulic sigh, servos releasing one by one, legs folding with a clank |
| **Canal stalker** | Its wake on water before it is seen (PR #131) | Wake stops; water drips off something rising | A slow bubbling exhale as it sinks back, then a calm ripple |

Creature families are "related but distinct" (A11): all share the discharge-and-exhale grammar so
disables read the same, but each has its own motor or body timbre.

### 6.4 Combat asset list

| ID | Ch / Sp | Fmt [REC] | Label | Pri |
|---|---|---|---|---|
| aud.weapon.arc.trigger_click | M / 3D near | PCM | SFX | P1 |
| aud.weapon.arc.charge_whine | M / 3D | ADPCM | SFX | P1 |
| aud.weapon.arc.crack.a–e | M / 3D | ADPCM | SFX | P1 |
| aud.weapon.arc.sizzle_body.a–d | M / 3D | ADPCM | SFX | P1 |
| aud.weapon.arc.low_full | M / 2D | ADPCM | SFX | P2 |
| aud.weapon.arc.hop_tick.01–06 (pitched) | M / 3D | PCM | SFX | P1 |
| aud.weapon.arc.vent | M / 3D | ADPCM | SFX | P2 |
| aud.weapon.arc.dry_truncate | M / 3D | PCM | SFX | P2 |
| aud.creature.peekbot.{rotor_loop,shutter.a–c,telegraph,exhale} | M / 3D | mixed | SFX | P1 |
| aud.creature.swarm.{cluster_loop,stop,exhale} | M / 3D | mixed | SFX | P1 |
| aud.creature.spikestalker.{step.a–f,hiss,scan,telegraph,exhale} | M / 3D | mixed | SFX | P2 |
| aud.creature.canal_stalker.{wake_loop,rise,exhale} | M / 3D | mixed | SFX | P2 |

---

## 7. Discovery and music

### 7.1 Discovery sounds [REC]
Discovery is the moment the player finds something nobody pointed at. Its sound has three parts:
1. **Before sight (lure):** a faint, localisable shimmer from the object, rising slowly as the player
   approaches (A16: rising harmonic sounds draw orienting). Only for authored finds; never on loot.
2. **Recognition (sight or scan):** the scanner lock (`aud.tool.scan_lock`, exists) plus the object's
   own sound.
3. **The beat after:** the world steps back: beds drop ~3–6 dB for 2–4 s [REC] (Dead Space contrast,
   A9; Inside's lift of small sounds, A8). This is the cheapest wonder cue there is.

**Salvage and rewards.** The reward toast lands with the sound (vertical slice). Salvage from a disabled
drone is a short tumble of parts, panned to the drone, not a UI chime.

**Vistas.** When the player first sees a big view (the Moss sky, the shaft light from below), do not
play a sting. Let the beds open (outdoorness up), add wind, and let music enter *after* the player has
looked, if Terry wants music there at all.

### 7.2 Music: instrumental only, maker-labelled

Music is Terry's lane. Agents may draft placeholders; every row says who makes it. No row may contain
voice, choir, hum or wordless singing. These are **slots** for Terry's direction, not finished tracks.

| Music ID | Use | Instruments (no vocals) | Maker | Status |
|---|---|---|---|---|
| mus.theme.tide | The main motif, all strands | Terry's choice; suggested carriers from PR #131: bowed metal, glass harmonica, solo cello or viola, analog synth | **Terry-made** | Slot |
| mus.w001.explore | Toxic City exploration (sparse; often absent) | Low strings drone, sub, metallic textures, tide sounds | **Terry-made** | Slot |
| mus.w001.relay_broken | Relay motif, incomplete | Solo cello or bowed metal, a phrase missing its last note | **Terry-made** | Slot |
| mus.w001.relay_whole | Relay motif, completed after the repair | Same instrument, phrase completes | **Terry-made** | Slot |
| mus.combat.stun_light | Short stun fights | Pulse, metallic percussion, sub | **Terry-made** | Slot |
| mus.travel.first_ziptide | The first ziptide (Genome B "soar" strand, instrumental) | Synth arpeggios, strings, French horn, sub | **Terry-made** | Slot |
| mus.w002.depth | Dry Cistern (mostly silence) | Very low drone, sparse metal | **Terry-made** | Slot |
| mus.sting.discovery_placeholder | Temporary stand-in until Terry's tracks exist | One soft bowed-metal swell, 3 s | **agent-made** | Placeholder |
| mus.sting.repair_placeholder | Temporary stand-in for repair completion | Two-note analog synth rise, 2 s | **agent-made** | Placeholder |
| mus.home.drift (exists as `aud.music.home_drift`) | Home Hub bed | Per `Zerogravity_Bloom_Favorite_1` reference | **Terry-made** | Slot |

**Generator rule (agent-made rows only):** negative prompt must keep `vocals, singing, choir, voice,
humming` (PR #131 §1). The sidecar records the maker label, tool, prompt and date (master plan §9).

---

## 8. Mix rules (additions to the master plan)

### 8.1 Five snapshots carry the range [REC]

| Snapshot | Beds | Emitters | Music | Player hands/tools | Reverb send |
|---|---|---|---|---|---|
| **Listen** (quiet places) | near 0 | one | off | +2 dB | as zone |
| **Explore** | normal | normal | low or off | normal | as zone |
| **Work** (repairs, scanning) | −3 dB | −2 dB except the machine being worked on | low | +1 dB | as zone |
| **Stun fight** | −4 dB | threat-ranked (A11) | on | normal | as zone |
| **Wonder** (gate, vista, discovery beat) | −6 dB then rise | key object only | Terry's call | normal | +3 dB |

Snapshot blends 0.5–2 s (matches PR #131's outdoorness timing); never a hard cut except the held breath.

### 8.2 Priority and ducking
- Player weapon discharge: never ducked by Ambience or Music (A7); it ducks Ambience −2 dB (master plan)
  and Music −2 dB [REC], 50 ms attack, 300 ms release [REC, tune by ear].
- Voice (RILL chime and future VO) ducks per master plan; does **not** duck player weapons.
- Comfort bus alarms are never ducked.
- Threat ranking for enemies: telegraphs > attacks aimed at the player > idle presence (A11).

### 8.3 Spatial
- Spatialise only within ~10–15 m [REC]; pan beyond (A24). Keep master plan max distances.
- Head-locked stereo music: Meta advises avoiding it where possible (A17). The master plan makes music
  2D. [REC] Keep 2D for the slice (cheap), and test a world-anchored quad music bed (the Alyx/Arkham
  fixed-rotation bed idea, E26, A20) for wonder moments only.

---

## 9. Quest cost, measurement and tests

### 9.1 Voice budget: a conflict to settle
- `QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md` (Quest-1 era, 2026-06-14): ≤ 8 voices target, 12 hard cap.
- `AUDIO_PRODUCTION_MASTER_PLAN.md`: ≤ 24 hard cap, ≤ 16 typical, per-family caps.
- Unity defaults 32 real / 512 virtual (E44). **No published figure** for a Quest 3S voice cost.
- [REC] Measure, then pick one number for both docs (PR #131 already flagged the budget doc as stale).

### 9.2 How to measure on a Quest 3S
| What | How |
|---|---|
| Audio DSP CPU | Unity Profiler over ADB, Audio module: DSP CPU and Streaming CPU (A23 names where decode lands). Fixed scene, fixed camera path, 60 s capture |
| Voice count | `AudioSettings` real voice count sampled per second, logged as `ZIPTIDE: AUD_VOICES real=N virtual=M` (no per-frame spam) |
| Spatializer cost | A/B: same scene, built-in panning vs Meta XR Audio SDK; compare DSP CPU and frame time in OVR Metrics Tool |
| Reverb cost | A/B: zone reverb off / Unity reverb filter on send / Meta shoebox; same capture |
| Memory | `adb shell dumpsys meminfo <package>` before and after import-setting changes (§1.11) |
| Gate peak | Record DSP CPU across `aud.travel.*` sequence; it is the worst case |

### 9.3 Listening tests
- **Blind state test:** play 5 s of a machine's idle; can the listener say broken / healthy / to-need?
  (extends the vertical slice's "healthy ≠ broken" row). Pass: ≥ 8 of 10 listeners [REC].
- **Combat readability:** during a three-drone stun fight, trigger a RILL chime and an alarm at random;
  listener presses a button on hearing each. Pass: no missed alarm; RILL chime heard ≥ 90% [REC].
- **Chain count:** fire chains of 1–4 hops off-screen; can listeners count hops by ear? Pass ≥ 80% [REC].
- **District by ear:** eyes closed in each Toxic City zone for 10 s; name the zone. Pass ≥ 6 of 9 zones
  for players who have played 20 minutes [REC].

### 9.4 Fatigue test (the gate for §1.10)
Two players play 45 minutes of the golden route on the headset speakers and 45 on earbuds. After each,
ask: which sounds did you start to notice repeating? Which annoyed you? Any sound you wanted to turn
off? Every sound named by both players gets more variations or a lower level before the next build.
Record LUFS and loudness range for the same run (§1.2).

---

## 10. Conflicts and decisions for Terry

| # | Item | Where | Recommendation |
|---|---|---|---|
| 1 | **Vocal music conflicts with the no-vocals rule** in three places: the score genome's wordless choir (`FIRST_HOUR_MUSIC_DIRECTION.md` §1a, §1a-B, §1a-C), PR #130's Toxic Venice choir brief, and `docs/design/ADAPTIVE_AUDIO.md` stem C ("Halo-style choir / solo strings") | repo docs | PR #131 flagged the first two; ADAPTIVE_AUDIO is new. Replace "choir" with an instrumental carrier in all three before any generator run |
| 2 | Loudness target −16 LUFS (master plan) vs −18 ±2 portable (A26) | master plan §3 | Test both (§1.2); Terry decides |
| 3 | Voice cap 8/12 vs 24/16 | two budget docs | Measure (§9) and set one number |
| 4 | Import law for frequent noisy one-shots: Vorbis vs ADPCM | master plan §6 | ADPCM per Unity's own guidance (A23) |
| 5 | Head-locked 2D music vs Meta's advice | master plan §4 vs A17 | Keep 2D for slice; test world-anchored bed for wonder beats |
| 6 | RILL's chime states and future VO casting | §3.3 | Adopt the five chime states now; VO is Terry's call |
| 7 | To-spec vs to-need audible in machine idles | §5.1 | Adopt for repairable machines (one variant each) |
| 8 | Music slots and maker labels | §7.2 | Terry confirms which slots he will make; agent placeholders are replaced, not kept |
