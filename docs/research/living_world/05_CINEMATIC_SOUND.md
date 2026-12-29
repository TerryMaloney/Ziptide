# 05 · Cinematic sound design on Quest

**Research section 5.** How premium games build convincing acoustic places, and a practical audio
architecture for Toxic City on a standalone Quest, with instrumental-only music.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md` (E-numbers unless shown); **[REC]** is
this document's recommendation. All voice counts, timings and durations marked [REC] are starting
points to profile on a headset; none were measured.

---

## 1. Fit with what ZIPTIDE already decided

`docs/audio/AUDIO_PRODUCTION_MASTER_PLAN.md` is the audio law. This research **extends it, it does not
replace it.** Already decided there: one `ZiptideMix` mixer with Music / Ambience / SFX (UI, Hands,
Weapons, World, Creatures) / Voice / Comfort buses; Voice ducks Music −8 dB and Ambience −4 dB; Doppler
off; ≤24 voices hard cap with per-family caps; DSP buffer 1024; built-in panning first, the Meta XR
Audio spatializer as a measured later upgrade; no occlusion in v1; a caption twin for every cue whose
miss blocks progress or safety; *quiet is a feature*.

### Terry's music rule (2026-12-29)
Terry: agents "can put some music in", but he will handle "the musical aspect for the most part", and
**everything must be labelled as either something he put in or something an agent put in**, so that
once more of the game is complete he can pull up all the music, whoever made it, and perfect it.
Practical reading [REC]: every music file carries its maker in its record (Terry, or the agent and
tool that made it), alongside the provenance the licence manifest and PR #130's generator sidecars
already keep, and one list of all music shows the maker, status (placeholder or keeper) and where it
plays. Agent-made music follows his brief to GPT: instrumental, no vocals.

### The earlier conflict (choir), now Terry's call for his own tracks
GPT's brief states the creator's preference: **minimalist, memorable instrumental music; no singing,
vocal pads, choirs or musical vocalisations.** Two existing documents disagree:
- `docs/design/FIRST_HOUR_MUSIC_DIRECTION.md` §1a, the canonical score "genome", opens with *"Ethereal,
  wordless youthful choir chants, haunting airy vocals"*, and its K1 "trace" level keeps *"a faint,
  distant wordless choir"* in most worlds.
- Open draft PR #130 (`docs/audio/briefs/w001_toxic_venice.md`) gives Toxic Venice *"a sparse wordless
  women's folk choir"* and a choir chord at the relay-wrong moment.

**Recommendation [REC]:** if the no-vocals preference is current, amend the genome before PR #130
merges. Replace the choir thread with an instrumental carrier of the same "ancient" feeling: bowed
metal, glass harmonica, a solo cello or viola, or a slow analog-synth line. Keep everything else in
the genome (string drones, industrial synths, sub-bass, metallic tubular textures, quiet tide sounds).
For the local generator, keep `vocals, singing, choir, voice` in the negative prompt. Spoken dialogue
and NPC background speech are separate from music and are not affected.

---

## 2. What premium games do (evidence)

| Technique | What the evidence says | Evidence |
|---|---|---|
| **Sparse beds, rich emitters** | TLOU2 kept ambience beds deliberately sparse and put most sound on hundreds of positioned emitters: "the only way to hear the ambience of an area is to move around inside of it" | E29 [DEV] |
| **Fragmented, randomised ambience** | Limbo broke ambiences into fragments regenerated with random rate, volume, filter and pitch, and let "only selected objects make sound at any given instant" | E31 [DEV] |
| **Doorway transitions and outdoorness** | Half-Life: Alyx fades ambience through doorways and drives a global "how outdoors is the player?" value: outdoors full and open, indoors quieter and muffled. Its quad ambiences stay put when you turn and move when you walk | E26 [DEV] |
| **Acoustic zones** | TLOU2 authored reverb per region; the soundstage widens and narrows at open/enclosed transitions | E29 [DEV] |
| **Distance filtering** | Alien: Isolation filtered highs and lows by distance ("or the soundscape sounds wrong"); distant sounds narrow and widen as they approach. Alyx tied low-pass cutoff to distance per sound | E26, E27 [DEV] |
| **Occlusion approximations** | Unity's low-pass filter is designed for "a sound being emitted from behind a door"; TLOU routed enemy sound through doorway "portals" | E43 [FACT-DOC]; E28 [DEV] |
| **Reverb character** | Alyx recorded impulse responses in concrete bunkers; flutter echo reads as urban | E26 [DEV] |
| **Silence** | TLOU: silence is "a powerful narrative tool"; a naturally quiet world makes disturbances stand out. Alien: Isolation pulls ambience back near the threat so you hear your own breath | E27, E28 [DEV] |
| **Creatures** | Alien's vent sounds felt wrong when placed randomly and right when tied to its real position: "he actually is up there" | E27 [DEV] |
| **Crowds and walla** | Hitman's "fake crowd" counts people in an area and plays crowd sound there, deliberately unlocalisable. Spider-Man recorded walla groups and switches to solo lines on approach | E33 [DEV]; N51 [DEV] |
| **Audio-driven navigation** | Alyx's climax used a loud, directional, repeating sound from the goal, always audible and variably occluded. Ghost of Tsushima's wind travels on splines toward the objective | E26, E35 [DEV] |
| **Adaptive music** | Horizontal resequencing switches segments at marked points; Dead Space drove music and breathing from a 0–1 fear value; Red Dead Redemption hand-tuned almost 1,000 transitions; Journey's instrumentation grew as the player approached the goal | E37, E34, E32, E36 [DEV] |
| **Priority and voices** | Unity defaults: 32 real, 512 virtual voices. FMOD: few priority levels; high priority is never stolen. Wwise: limit per bus, lower priority with distance, kill finite sounds when virtual | E44 [FACT-DOC]; E45, E46 [FACT-DOC] |
| **VR comfort in audio** | Meta: spatial by default, separate sounds by frequency band to cut fatigue, "loud or jarring sounds can cause discomfort or even pain" | E40 [FACT-DOC] |
| **Spatializer** | The Meta XR Audio SDK gives HRTF object and ambisonic spatialisation and a shoebox room model; use one Room Acoustics component per scene, change it at runtime, add a separate reverb outdoors | E38, E39 [FACT-DOC] |
| **Heavy acoustics** | Steam Audio's ray-traced reflections are CPU-intensive and its GPU offload is Windows-only; bake if used at all | E47 [FACT-DOC] |

---

## 3. Toxic City sound map [REC]

| Zone | Bed (quiet) | Point emitters | Random one-shots | Reverb character |
|---|---|---|---|---|
| **Quay / Berth Six** | Open water, gentle wind | Crane winch, hull creak, mooring chain, your ship's idle hum ("the ship is a body") | Gull-like calls, distant hull clang, PA fragment | Open, short slap off hulls |
| **Canal One / zipline** | Water lap, low hiss of the toxic surface | Pump thump, drip lines, zipline cable sing | Skiff horn far off, splash, chain rattle | Water slap under bridges |
| **Dispatch plaza** | Murmur (walla, unlocalisable) | Contract board relay clicks, PA horn, kiosk fan | Hails across the canal, a laugh, a dog-like animal | Open square, stone |
| **Market Row** | Haggling walla, low | Stall fans, filter-pump hiss, sizzling stall | Shutter roll, coin drop, a child calling | Narrow street, hard flutter |
| **Colonnade** | Near-silence | Husk-Molter skitter tied to its real position | Husk crumble | Stone arcade, long tail |
| **Relay yard** | Electrical buzz with a missing beat (the fault) | The relay's dead-hum, arc snaps, transformer tick | Choir listener's headphones leaking static | Metal yard, short and bright |
| **Side alleys** | Close, muffled city | Cooking vent, radio behind a door | A voice behind a door | Tight, dull |
| **Tower lobby (through glass)** | Clean hum, faint music from a speaker (instrumental) | Polished security drone | None | Bright and sterile |
| **Tidal flats** | Wind, mud suck, far surf | Survey site instruments buzzing | Wreck groans | Huge and dry, no city |

**The silence rule [REC, E27, E28, E31]:** each zone keeps one quiet place (the colonnade, the end of
the mole) where the bed drops near zero and only one emitter speaks.

---

## 4. Quest audio architecture [REC]

### 4.1 Buses (extends the master plan's tree)
```
Master
├── Music          stems + segments (instrumental only)
├── Ambience
│   ├── Beds       one per zone, quiet
│   ├── Emitters   positioned loops
│   ├── OneShots   random scatter pool
│   └── Walla      crowd murmur, 1–2 voices, deliberately unlocalised (E33)
├── SFX            UI · Hands · Weapons · World · Creatures   (unchanged)
├── Voice          RILL chime now, VO and NPC barks later       (unchanged)
└── Comfort        alarms, loudness ceiling                     (unchanged)
```
Walla sits under Ambience, not Music, so the no-vocals music rule and the background-speech decision
stay separate.

### 4.2 Voice budget (inside the master plan's ≤24 hard cap)
| Priority | Contents | Voices | Rule |
|---|---|---|---|
| P0 never stolen | Own hands and tools, critical warnings, the relay goal sound | ~4 | FMOD-style: high priority never stolen (E45) |
| P1 | Nearby creatures, interactables, weapon discharge | ~6 | Matches master plan family caps |
| P2 | Music stems | 2–3 | Streaming, Vorbis (master plan §6) |
| P3 | Emitters and one-shots | ~8 | Priority drops with distance; finite sounds killed when inaudible (E46) |
| P4 | Walla and distant activity | 1–2 | Aggregate voices, not one per person (E33) |

Set Unity's real voice limit to the cap and let quiet sounds go virtual (E44). Cull emitters by
distance before they play (E46). Profile by voice count on device.

### 4.3 Zones and transitions
- Each zone is **one mixer snapshot** (bed levels, reverb send, listener low-pass) (E41) and, if the
  Meta spatializer is adopted, **one parameter set** for the single Room Acoustics component (E39).
- A global **outdoorness 0–1** value (E26) blends between snapshots at doorways and under bridges over
  0.5–2 s [REC]. Unity Reverb Zones are the fallback (E42).
- Use built-in panning first, as the master plan says; adopting the Meta spatializer is a measured
  upgrade, not a default.

### 4.4 Occlusion, cheaply (optional upgrade)
The master plan defers occlusion. If it is ever added [REC]: only for the few sounds that matter for
navigation or threat (the relay goal sound, the Husk-Molter, the stalker): one raycast per sound,
staggered across frames, lowering low-pass cutoff and volume when blocked (E43); doors drive the cutoff
directly. Nothing else gets occlusion.

### 4.5 Music system (instrumental only)
- **Horizontal:** segments with exit markers: explore, tension, combat, resolution (E37).
- **Vertical:** three or four stems (low drone, pulse, a solo instrument, high texture) faded by one
  **intensity 0–1** value (Dead Space's fear-value model, E34).
- **Restraint:** exploration often has no music at all; the environment carries it (E28, E31).
- **One motif that heals with the city:** a single instrument (cello, or bowed metal) whose relay theme
  is broken and incomplete before the repair and completes after it, the way Journey's orchestra grew
  toward the mountain (E36).
- **Ducking:** music ducks under warnings and the relay goal sound (E41).

### 4.6 Navigation and warning sounds
- **The relay's goal sound:** the dead relay emits a broken, rhythmic buzz with a missing beat. It is
  audible from the plaza, directional, and grows clearer on the job route (E26). After the repair the
  missing beat fills in: the sound *is* the before/after.
- **Warnings** live in their own frequency band (E40), never sharp transients at high level, and each
  has a caption twin (master plan §5).
- **Creature sounds** come from the creature's real position (E27); the canal stalker's wake is heard
  before it is seen.

---

## 5. Mechanical startup sequences [REC]

A startup is a short piece of music made of machine sounds. The relay's, in five layers, each starting
before the visual it belongs to (the master plan: "every ship state change is first an AUDIO event"):

1. **Seat:** a heavy mechanical clunk, then silence for about half a second (the held breath).
2. **Charge:** a capacitor whine rising in pitch over 2–3 s.
3. **Catch:** the transformer hum locks in; the missing beat in the goal sound fills.
4. **Spread:** relay clicks and answering chirps travel outward across the city, panned to where the
   lights will come on next (`06_THE_WORLD_REACTS.md` §3).
5. **Settle:** fans spin up, the PA finishes its frozen sentence, walla swells, then everything
   settles to a fuller, warmer bed than before.

Reuse the same five-layer grammar for the W000 coupler, the ship launch and every later repair, so the
player learns that sound means "it worked".

---

## 6. Things to avoid on Quest

- Runtime ray-traced acoustics (E47), per-person crowd voices, Doppler (master plan), hard 100% pans
  longer than a second (master plan §5), sustained pure tones over 30 s (master plan §5), and loud
  transients (E40).
- Audio logs as the main story channel (E17); keep any logs few, short and diegetic.
