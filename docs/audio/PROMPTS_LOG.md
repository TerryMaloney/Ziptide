# PROMPTS LOG — every generated cue that mattered

One row per session or direction. Keepers also carry their JSON sidecar (exact prompt, seed, model).
Generator and rules: `AUDIO_WORKFLOW.md`. Takes live in `C:\ZiptideAI\work\audio_gen\` on Terry's PC
(not in git) until a keeper is imported through the master plan's §9 licensing flow.

## 2026-12-19 — test cue (Claude, local session)

`test_atmospheric_scifi_s1234.wav`, 15 s, 100 steps. Prompt: *Atmospheric cinematic sci-fi ambient
cue, deep orchestral string drones, soft industrial synth pads, metallic tubular textures, slow
pulsing sub-bass, distant water and tide sounds, 76 BPM, D minor, mysterious, beautiful yet
dangerous, wide stereo, high quality.* Purpose: verify CUDA, quality, memory release. Not a keeper.

## 2026-12-19 — Direction sketch: cyberpunk × Prospect awe (Terry's brief)

Brief: elements of cyberpunk mixed with the awe of the *Prospect* (2018) soundtrack. Five directions,
two seeded takes each (seeds 2026, 2027), 40 s seamless loops, 150 steps, guidance 7.
Folder: `C:\ZiptideAI\work\audio_gen\cyberprospect_20261219\`. **Status: awaiting Terry's pick.**

| Option | Idea | Prompt core |
|---|---|---|
| 1 Neon Canopy | Prospect's alien-forest awe with a warm neon arpeggio on top | slow warm analog synth arpeggio, neon cyberpunk pads, vast string drones, sub-bass pulse, rain, eerie alien forest, 76 BPM D minor, huge reverb |
| 2 Rust Cathedral | the awe half dominant: enormous drones, metal bells, a gritty pulse underneath | enormous low string drones, metallic tubular bells, gritty industrial synth bass, digital glitch, radio static, 70s analog, no drums |
| 3 Rain Signal | the cyberpunk half dominant: a driving bassline that opens into a string swell | pulsing analog bassline, ticking hi-hats, neon rain city, strings swell into vast awe, 90 BPM D minor |
| 4 Choir in the Static | Genome A's wordless choir over cyberpunk grit (vocals allowed in the negative prompt) | wordless choir pad, gritty synth bass, radio static, string drones, tide sounds, sacred awe, 76 BPM |
| 5 Dark Prospector | tension bed: modular pulse, insects, cold neon shimmer | low modular synth sequence, sparse metallic hits, sub drone, alien insects, neon shimmer, wilderness tension |

**Terry's verdict (2026-12-19):** "not great, okay for now." None picked. Cause: quick tag prompts
with no composer thinking behind them. New rule: composer brief first (`AUDIO_WORKFLOW.md` §3a).
Terry's cyberpunk reference is his Suno track "Neon Horizon", now the W001 Toxic City test bed.

## 2026-12-19 — Imported: Neon Horizon (Suno, Terry)

- `aud_music_w001_toxiccity_bed.ogg` → `ToxicCityAudioProfile` (W001 Toxic City). Terry: "fine at
  least for testing", will refine later.
- `aud_music_sandbox_bed.ogg` (second take) → `SandboxAudioProfile` (Sandbox Test Lab).
- Licence: `suno-neon-horizon` in the manifest, HOLD (free tier vs Pro at 2026-07-18 unrecorded).

## 2026-12-19 — Round 1 from composer briefs (W000 + W001)

First round under the brief-first rule. Briefs: `briefs/w000_drift_in.md`, `briefs/w001_toxic_venice.md`
(film research: Moon, Arrival, Prospect, Blade Runner, Blade Runner 2049, Ghost in the Shell,
Annihilation). Neon Horizon measured ≈99 BPM, G minor (librosa; low key confidence), so W001 cues use
it. Twelve variants (the prompt variants at the end of each brief), two takes each, seeds 1219/1220,
120 steps. Folder: `C:\ZiptideAI\work\audio_gen\briefs_round1_20261219\`. **Status: awaiting Terry.**
