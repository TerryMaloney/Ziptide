# Composer brief — W001 Toxic Venice (ToxicCity)

**Cues:** `w001_canal_bed` (exploration loop; companion/alternate to Neon Horizon) ·
`w001_drone_fight` (combat layer for the feral-drone beat) · `w001_relay_wrong` (stinger: the relay
comes up wrong). Later, by zone: Shipyard, Dispatch, Plaza (towers), Market, CanalRow.
**Strand / tier:** A×cyber at K2 (signature story world). **Current test bed:** Terry's Suno track
"Neon Horizon" (`aud_music_w001_toxiccity_bed.ogg`), measured ≈99 BPM, G minor (librosa estimate,
low key confidence). New cues share its tempo and key so they can layer or alternate with it.
**Author:** Claude, 2026-12-19 (process: `AUDIO_WORKFLOW.md` §3a). **Status:** first draft, awaiting Terry.

## Scene

A Tideborn canal city on the Moss, a drowned moon of Lantern. Rusted mid-level walkways over glowing
green toxic canals; lanterns in every window; oligarch red-glass towers above and an old white stone
garden tower; fog; Lantern, a banded ringed giant, fills part of an overcast amber sky. People live and
work here, and you feel the class divide without exposition. Cal is broke, berthed, and can't leave
until a relay is fixed. RILL boots ("Systems nominal. I think."). Beats: Dispatch → contract → feral
maintenance drones at the Market and canals → re-seat the relay in the vault (it comes up *wrong*) →
paid, ship out, never return. Stay: 15–25 minutes.

## Emotional arc

- **Entering:** a working city at dusk, beautiful and grimy. Cyberpunk without the glamour: you're the
  hired help, not the hero.
- **After a minute:** belonging, the rhythm of work. Tideborn are proud fixers; the music has a
  craftsman's patience.
- **Tenth loop:** melancholy underneath. The towers above, the toxic water below; someone always
  lives downstream.
- **The drone fight:** urgent but not dark. Malfunctioning machines, not monsters (non-lethal canon).
- **The relay:** the floor drops out for five seconds. Something old and something foreign at once.

## Story subtext (what the music knows)

- The relay is really a *seal*, and its signature was written by a human edit. The W000 signal motif
  (D + E♭ minor ninth, sine) returns inside `w001_relay_wrong`, transposed to G + A♭ so it sits in
  this world's key. First callback of the mystery.
- The Tideborn canals follow ancient Architect channels: under the cyberpunk surface, something
  sacred and very old. A sparse wordless women's choir (folk-modal, not churchy) carries that.
- Tideborn are "superstitious about the gates": a folk element (a drone and a modal work-song
  phrase) belongs to them, not to the oligarchs.

## Film references (research, 2026-12-19)

| Film / score | What we take |
|---|---|
| *Blade Runner* (1982), Vangelis | The rain-city sound: the "sax" in Blade Runner Blues is a CS-80 patch played with aftertouch opening the filter; slow IV–I blues harmony; Roland string-machine pads. Warm melancholy, not cold. |
| *Blade Runner 2049* (2017), Zimmer & Wallfisch | Built on the same vintage synth (the CS-80); Zimmer: it has "a little dirt under the fingernails". The texture of the oligarch towers and the low brass weight. |
| *Ghost in the Shell* (1995), Kenji Kawai | Taiko drums plus a Bulgarian-style / Japanese folk choir over electronics: the ancient inside the machine. Its canal-city sequences are the closest film image to Toxic Venice. The choir layer and the combat percussion. |
| *Don't Look Now* (1973), Pino Donaggio (from memory, not researched today) | Venice's canals scored as grief: intimate piano and strings in a beautiful drowned city. The melancholy underneath. |
| *Prospect* (2018), Daniel L.K. Caldwell | Airy youthful choir, tense violins, drones: Terry's awe benchmark (shared DNA with Genome A). |
| *Annihilation* (2018), Barrow & Salisbury | A four-note motif first on acoustic guitar, later returning as an inhuman synth. The model for `w001_relay_wrong`: something familiar turned alien. |

## Sound world

- **The city as instrument:** canal water lapping under walkways, lantern mains-hum and buzz, rusted
  pipes and railings (bowed metal, struck metal), dock foghorn, drips, distant generator thrum, rain.
- **Score instruments:** CS-80-style brassy analog synth lead (expressive, filter-swelling), Roland-style
  string-machine pad, warm analog sub-bass, wordless women's folk choir (sparse), solo cello or viola
  for the melancholy, metallic and taiko-like percussion (combat only), detuned sine pair (relay).

## Staging (fg / mg / bg)

- **Bed foreground:** a slow CS-80-style lead phrase every 16 bars at most, otherwise empty so RILL
  subtitles, drones and the job board read.
- **Bed midground:** string-machine pad and slow cello line; canal-water texture.
- **Bed background:** analog sub-bass pulse on G at half-time (~50 BPM felt), lantern hum, rain.
- **Combat:** percussion and bass move to the foreground; choir and pad drop out (ADAPTIVE_AUDIO's
  0.7–1.0 row).

## Musical terms

- Bed: ≈99 BPM grid felt at half-time, G minor / G Dorian (the raised 6th is the Tideborn folk colour),
  slow IV–I blues motion (C–G, Vangelis), mezzo-piano, loop 45 s (Stable Audio) or 3+ min (Suno).
- Drone fight: 99 BPM, G minor, taiko + metallic percussion, pulsing analog bass, short string
  ostinato; urgent, heroic, kid-safe; clean loop.
- Relay wrong: 10–15 s, everything drops to a G drone, the G + A♭ sine pair appears, a choir chord
  hangs unresolved, silence.

## In-house references

Neon Horizon (Terry's cyberpunk reference; the current bed) · Genome A (`FIRST_HOUR_MUSIC_DIRECTION.md`
§1a: wordless choir, string drones, industrial synths, quiet tide sounds) · the old v1 cue
`w001_toxiccity_bed` prompt (§3 item 4) for the "toned-down" K2 recipe.

## Avoid

Club/EDM four-on-the-floor (it's a work city, not a nightclub) · glossy, clean synthwave · horror
stabs · gore or menace in combat (non-lethal) · vocals with words · bright busy hi-hats under RILL's
lines · anything that fights Neon Horizon's key if they ever play back to back.

## Prompt variants (compiled from this brief)

- **bed_a (Vangelis rain):** `Cinematic cyberpunk film score, rainy canal city at dusk, warm brassy
  analog CS-80 synth lead with slow filter swells, Roland string machine pads, deep analog sub-bass,
  rain and lapping water, slow blues chord motion, melancholic, beautiful, 99 BPM half-time, G minor,
  wide stereo, high quality, no drums`
- **bed_b (Kawai choir):** `Atmospheric sci-fi canal city score, sparse wordless female folk choir
  chant, low analog synth drones, metallic pipe resonances, dripping water, distant foghorn, ancient
  and mysterious, G dorian, 99 BPM, slow, spacious reverb, high quality stereo`
  (negative prompt: `low quality, muddy, distorted, lyrics, words, solo singer, drums`)
- **bed_c (melancholy cello):** `Melancholic cinematic score, solo cello melody over warm synth pad and
  sub-bass pulse, neon-lit flooded city, rain, lantern hum, beautiful yet dangerous, G minor, 99 BPM
  half-time, intimate, wide stereo, high quality, no percussion`
- **fight_a (taiko):** `Driving cinematic sci-fi combat cue, taiko drums and metallic percussion,
  pulsing analog synth bass, short urgent string ostinato, heroic, energetic, kid-friendly, no
  horror, 99 BPM, G minor, high quality stereo, seamless loop`
- **fight_b (cyber groove):** `Cyberpunk action groove, gritty analog bassline, punchy electronic
  drums with metal hits, brassy synth stabs, rising strings, urgent but fun, 99 BPM, G minor, high
  quality stereo`
- **relay_a (wrongness):** `Eerie sci-fi stinger, everything drops to a low drone, two pure detuned sine
  tones a semitone apart ring out, a soft choir chord hangs unresolved, then silence, mysterious,
  uncanny, not scary, high quality stereo` (choir negative prompt)
- **relay_b (Annihilation turn):** `Short uncanny cinematic sting, gentle acoustic guitar phrase that
  warps into an inhuman detuned synthesizer, deep sub drone, glassy shimmer, mystery, sci-fi, high
  quality stereo`
