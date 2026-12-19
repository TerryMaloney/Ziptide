# Composer brief — W000 The Drift In

**Cues:** `w000_wake_bed` (loop) · `w000_gate_bloom` (stinger, the first awe shot) ·
`w000_signal_motif` (the frequency with no sender, a recurring 5–8 s gesture).
**Strand / tier:** A (intimate), K1 for the bed; B (soar) at K2 for the gate bloom.
**Author:** Claude, 2026-12-19 (process: `AUDIO_WORKFLOW.md` §3a). **Status:** first draft, awaiting Terry.

## Scene

Cal's own ship, a blue-collar salvage rig, as it slots into the Lantern network. Ship interior,
stable gravity, quiet machinery. The player learns to move, grab and holster, then primes the gate
coupler (the build/repair tutorial). RILL is dark: no companion voice, so the music is the only other
presence in the room. It ends when the Ziptide gate ring blooms open ahead (the game's first awe shot)
and the coupler reads a frequency that "shouldn't have a sender". Stay: 5–10 minutes, mostly hands-on.

## Emotional arc

- **Entering:** alone, half-awake, safe. A worker's ship at night: warm, worn, humming.
- **After a minute:** competence. The hands learn; the music must not compete with that.
- **Tenth loop:** still invisible. If the player notices the bed, it is too busy.
- **The gate:** the world suddenly gets enormous. The first time the score is allowed to *rise*.
- **The signal:** a small cold note in a warm room. Not fear; a question.

## Story subtext (what the music knows)

- The signal is a human test pulse from outside the Foundry (the Trojan Project). It is the first
  note of the whole mystery and will return in W001 (the relay), W003 (the crystals ring at the same
  frequency) and W004 (the Transmission). **Make it a motif:** one interval, always the same pitches,
  so later worlds can quote it. Proposal: a pure, slightly detuned tone pair a minor ninth apart
  (D + E♭), the only "wrong" interval in an otherwise consonant D-minor world.
- Cal is an Architect who wiped her own memory. The ship's hum can carry a faint, warm choir
  far underneath, "half-remembered" (K1 trace), as if the ship remembers something she doesn't.

## Film references (research, 2026-12-19)

| Film / score | What we take |
|---|---|
| *Moon* (2009), Clint Mansell | Minimal piano-led ambient for one person alone on a station: sparse notes, long space between them. The bed's foreground. |
| *Arrival* (2016), Jóhann Jóhannsson | Piano drones with "the sustain but no attack" built from tape loops; circular, slowly shifting layers. The bed's midground and the signal motif's treatment. |
| *Prospect* (2018), Daniel L.K. Caldwell | Airy youthful wordless choir in the foreground, tense violins, drones, real orchestra (Northwest Sinfonia). The gate-bloom stinger's voice; Terry's awe benchmark. |
| *Alien* (1979), Jerry Goldsmith, Nostromo waking (from memory, not researched today) | A ship waking up: empty corridors, low winds, tiny glints of melody. Pacing for the first minute. |

## Sound world

- **The ship as instrument:** the idle hum (about 55–60 Hz, sits with `aud.ship.idle_hum`), soft
  ventilation air, a slow hull creak, the coupler's capacitor whine. The score borrows their pitches:
  the sub drone sits on D, a fourth under the hum.
- **Score instruments:** felted piano or celesta (single notes), bowed string pad without attack
  (Arrival), a far wordless choir (K1 trace, almost inaudible), later full choir + strings (gate).
- **The signal:** pure sine tones, slightly detuned, no reverb at first, then a long reverb tail.

## Staging (fg / mg / bg)

- **Foreground:** nearly empty. One piano/celesta note every 4–8 bars. This is where the player's
  hands and the coupler sounds live.
- **Midground:** slow bowed-string / tape-drone pad, changing chord every 16+ bars.
- **Background:** sub drone on D plus warm ship-hum texture; the faint choir surfaces once a loop.

## Musical terms

- Bed: ~60 BPM felt (no pulse), D minor / D Dorian, 4/4 nominal, very slow harmonic rhythm
  (i – VI – iv – i over a minute), pianissimo throughout, no crescendo.
- Gate bloom: 30–40 s, starts from the bed's D drone, rises to a D major (Picardy) arrival as the ring
  opens; choir + strings + low brass swell; decays to the bed. K2, strand B.
- Signal motif: 5–8 s, D + E♭ sine pair, pianissimo, dry then wet.

## In-house references

`Zerogravity_Bloom_Favorite_1.wav` (tonal anchor: dreamy, floating); Genome A (`FIRST_HOUR_MUSIC_DIRECTION.md` §1a).

## Avoid

Percussion of any kind in the bed · arpeggiators or pulses (they read as "action") · melody that
competes with the tutorial · horror register (no dissonant stabs; the only dissonance is the signal) ·
vocals with words · anything bright or busy above 4 kHz in the bed.

## Prompt variants (compiled from this brief)

- **bed_a (Moon/Arrival):** `Minimal ambient film score for a lonely spaceship interior at night, sparse
  felt piano single notes with long silences, bowed string drone without attack, tape loop texture,
  warm low ship hum, deep sub-bass drone on D, D minor, 60 BPM, very slow, calm, intimate, spacious
  reverb, no percussion, no melody, high quality stereo`
- **bed_b (choir trace):** `Quiet cinematic sci-fi ambience, warm analog pad drone, soft bowed cello and
  viola sustained, distant faint wordless choir barely audible, gentle ventilation air and hull hum,
  D minor, slow, weightless, curious, half-asleep, no percussion, wide stereo, high quality`
  (negative prompt without `vocals, singing`: `low quality, muddy, distorted, lyrics, words, solo singer, drums, percussion`)
- **bed_c (celesta):** `Soft celesta and music box notes drifting over a deep sustained string drone and
  sub-bass, ambient sci-fi, empty corridors, calm wonder, D minor, 60 BPM, no drums, long reverb tail,
  high quality stereo`
- **gate_a (Prospect awe):** `Cinematic sci-fi awe cue, a vast gate of light opening in space, airy
  youthful wordless choir rising over full orchestral strings and low brass, deep sub-bass, swelling
  from a quiet D drone to a huge D major chord, then a long shimmering decay, majestic, emotional,
  high quality stereo` (choir negative prompt)
- **gate_b (strings first):** `Epic slow orchestral crescendo, divided strings rising in long notes,
  shimmering synth swell, low french horns, distant choir, wonder not threat, resolving to D major,
  long reverb tail, cinematic sci-fi, high quality stereo` (choir negative prompt)
