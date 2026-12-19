# AUDIO WORKFLOW — local generation with Stable Audio Open

**Status:** tool built 2026-12-19 (`claude/audio-gen`). Sits under `AUDIO_PRODUCTION_MASTER_PLAN.md`
(buses, IDs, import law, licensing flow) and `docs/design/FIRST_HOUR_MUSIC_DIRECTION.md` (the cue
sheet, the two genome prompts, the kinship dial). This doc is only the *how to generate* part.

## 1. What it is, where it lives

| Thing | Location |
|---|---|
| Generator (in repo) | `tools/audio_gen/generate_music.py`, run through `tools/audio_gen/gen.ps1` |
| Python venv (Terry's PC, not in repo) | `C:\ZiptideAI\audio_gen\venv` (Python 3.11, torch CUDA 12.8) |
| Model weights cache | `%USERPROFILE%\.cache\huggingface\hub` (about 5 GB, downloaded on first run) |
| Default output (staging) | `C:\ZiptideAI\work\audio_gen\` — **outside the repo on purpose** |
| Model | `stabilityai/stable-audio-open-1.0`, fp16, 44.1 kHz stereo, at most 47 s per take |

Only the local desktop session (or Terry) can run it; cloud agents have no GPU.

## 2. One-time setup (Terry)

1. `tools/audio_gen/setup_audio_gen.ps1` (already done on 2026-12-19).
2. Sign in at huggingface.co and click **Agree** on the model page
   (https://huggingface.co/stabilityai/stable-audio-open-1.0). The model is gated.
3. Make a **Read** token (Settings → Access Tokens) and log in once:
   `& 'C:\ZiptideAI\audio_gen\venv\Scripts\hf.exe' auth login` (paste the token; answer **n** to
   "add as git credential"). The token is saved under `%USERPROFILE%\.cache\huggingface\token`.
   Agents never type or store the token.

## 3. Running it

```powershell
tools/audio_gen/gen.ps1 --name w000_wake --duration 45 --count 4 --loop `
  --prompt "Quiet atmospheric sci-fi ambience, deep string drones, soft industrial hum, ..."
```

| Flag | Default | Notes |
|---|---|---|
| `--prompt` | required | Tags: genre, instruments, BPM, mood, space (see §4). |
| `--negative_prompt` | `low quality, muddy, mono, distorted, vocals, singing` | **Remove `vocals, singing` when you want the choir** (Genome A/B). |
| `--duration` | 30 | 0.5 to 47 s. |
| `--count` | 1 | Takes; seeds are `seed, seed+1, …`. |
| `--seed` | random | Re-use a keeper's seed + prompt to reproduce or vary it. |
| `--loop` / `--crossfade` | off / 3 s | Generates `duration + crossfade`, then folds the tail into the head with an equal-power crossfade: sample-exact seam. |
| `--output_dir` | staging | Straight into Unity is allowed but see §6. |
| `--name` | prompt slug | Use the cue id: `w001_toxiccity_bed`, `boss_mimic_vault_p1`. |
| `--steps` | 100 | 50 for drafts, 200 for keepers. |
| `--guidance` | 7 | Lower (4-5) = looser and more natural; higher = more literal. |
| `--mono` | off | For 3D point-source SFX (import law §6). |
| `--peak_db` / `--no_normalize` | -1 dBFS | Peak only. LUFS matching happens at import. |
| `--force` | off | Skips the free-VRAM guard. |

Each take writes `<name>_s<seed>[_loop].wav` (16-bit PCM) and a `.json` sidecar with the prompt,
negative prompt, seed, steps, guidance, model, licence, GPU, timing and peak VRAM. **Keep the
sidecar with the WAV forever**; it is the provenance record §9 of the master plan requires.

Log tags (grep-able like the runtime ones): `ZIPTIDE: AUDIOGEN_GPU / AUDIOGEN_LOADED / AUDIOGEN_OK /
AUDIOGEN_RELEASED / AUDIOGEN_FAIL reason=…`.

## 3a. COMPOSER BRIEF FIRST — required before any music prompt (Terry, 2026-12-19)

Terry's verdict on the first quick-prompt sketches: "okay for now, not great". The rule from now on:
**work like a film composer scoring a scene, then prompt.** No music generation without a brief.

1. **Research the film answer.** Ask: if this environment and story beat were a scene in a film,
   how would it be scored? Look up (web search) real scores for comparable places and moments:
   which films, which composers, what instrumentation, tempo, harmony and production techniques they
   used, and why it works. At least three concrete references, with what each contributes.
2. **Read the story.** Pull the world's row from `docs/storyboard/v2/WORLD_CATALOG_V2.md`, its people,
   system and verb, plus `STORY_BIBLE_V2.md` for what the player knows and feels at that point.
   For a boss or set piece, also the encounter's stages.
3. **Write the brief** in `docs/audio/briefs/<cue_id>.md`, with these sections:
   - *Scene:* where, when (time of day, weather), what the player is doing, how long they stay.
   - *Emotional arc:* what the player should feel entering, after a minute and on the tenth loop.
   - *Story subtext:* what the music knows that the player doesn't yet (foreshadowing, motifs).
   - *Sound world:* the environment's own materials turned into instruments (canal water, neon hum,
     rusted pipes, crystal, Bloom), plus the score's instruments.
   - *Staging:* foreground / midground / background (the separation clause in
     `FIRST_HOUR_MUSIC_DIRECTION.md` §1a-C); what must stay empty so gameplay sound reads.
   - *Musical terms:* tempo, key/mode, meter, harmonic language, dynamics across the loop, kinship
     tier (K0-K3) and strand (A intimate / B soar / cyber).
   - *References:* the films/tracks from step 1 and the in-house references (below).
   - *Avoid:* what would break it (horror register, vocals, busy percussion under dialogue …).
4. **Compile the prompt** from the brief: the brief's nouns become tags in the §4 order; the Avoid
   list becomes the negative prompt. Several prompt variants from one brief, not one prompt.
5. **Generate, listen, log.** Every batch goes in `PROMPTS_LOG.md` with the brief's path and Terry's
   verdict. Revise the brief, not just the prompt.

The same brief feeds Suno/AIVA when a cue needs a real melody (§4).

**In-house references (Terry's):**
- **Cyberpunk:** "Neon Horizon" (Suno, now the W001 Toxic City test bed) is the cyberpunk reference.
- **Awe / wilderness:** the *Prospect* (2018) score; Genomes A/B in `FIRST_HOUR_MUSIC_DIRECTION.md`.
- **Tonal anchor:** `Zerogravity_Bloom_Favorite_1.wav` (dreamy, floating, mid-tempo).

## 3b. Music wired in the game today

| World pack | Profile | Clip | Status |
|---|---|---|---|
| `ToxicCity` (W001) | `ToxicCityAudioProfile` | `Clips/Music/aud_music_w001_toxiccity_bed.ogg` (Neon Horizon, 4:07 loop) | test only; licence on hold (`suno-neon-horizon`) |
| `Sandbox` (Sandbox Test Lab) | `SandboxAudioProfile` | `Clips/Music/aud_music_sandbox_bed.ogg` (Neon Horizon 2nd take, 4:34 loop) | test only; licence on hold |
| D0, W000, W002–W007, W009, W010, W012 | `DefaultCityAudioProfile` | `Zerogravity_Bloom_Favorite_1.wav` | placeholder |

Imported tracks with a fade-out get looped the same way: cut the fade, then a 4 s equal-power
crossfade of the tail into the head (`make_loop` in `generate_music.py`), then Vorbis q8 `.ogg`
(Unity imports Streaming + Vorbis 0.6). Use OGG rather than WAV when the source is already lossy.

## 4. Prompting Stable Audio Open (it is not Suno)

It was trained on Freesound and the Free Music Archive. What follows from that:

- **Strong:** ambient beds, drones, textures, risers, impacts, machine hums, water, wind, metallic
  hits, short stingers, percussion loops, sound effects. This is most of the master plan's §1 list.
- **Weak:** long melodic themes, a memorable hook, real choir words, anything over 47 s. The Tide
  motif and the title theme (`title_berth`, `ziptide_crossing`, `return_changed_ship`) stay with the
  Suno Pro / AIVA route in `FIRST_HOUR_MUSIC_DIRECTION.md` §0. Stable Audio can make their layers.
- **Prompt style:** comma-separated tags beat prose. Name the BPM, the instruments, the space and
  the use. Recommended order:
  `[genre/use], [lead instruments], [bed/texture], [tempo] BPM, [key], [mood words], [space/mix], [format]`
- **Words that help:** `high quality`, `stereo`, `ambient`, `cinematic`, `76 BPM`, `D minor`,
  `seamless loop`, `wide reverb`, `sub-bass drone`, `field recording`, `foley`.
- **Family coherence:** keep the first-hour defaults (`76 BPM, D minor`) in every music prompt until
  a keeper sets new ones (FIRST_HOUR_MUSIC_DIRECTION §1).

**Templates:**

- *World bed (K1):* `Atmospheric sci-fi ambient background score, deep orchestral string drones,
  soft industrial synth pads, metallic tubular textures, distant water and tide sounds, slow pulsing
  sub-bass, 76 BPM, D minor, patient, moody, beautiful yet dangerous, wide stereo, no percussion,
  seamless loop, high quality`
- *Choir layer (negative prompt without vocals):* `Ethereal wordless choir pad, airy youthful voices
  drifting, long reverb, distant, sacred, sci-fi, D minor, 76 BPM, high quality stereo`
  with `--negative_prompt "low quality, muddy, distorted, lyrics, words, solo singer"`
- *Combat / boss layer:* `Driving cinematic sci-fi combat groove, pounding taiko and metallic
  percussion, pulsing industrial synth bass, rising string ostinato, 76 BPM, D minor, urgent but
  heroic, kid-friendly, no horror, high quality stereo, seamless loop`
- *Stinger:* `Short cinematic sci-fi stinger, huge low brass and synth swell, metallic shimmer
  tail, single hit then long reverb decay, 8 seconds` (`--duration 8`, no `--loop`)
- *SFX:* `Electric taser discharge, sharp crackle, capacitor whine-down, metallic clatter, close
  foley, dry, high quality` (`--duration 2 --mono --count 6` for variants)

## 5. VRAM rules (12 GB RTX 3060, shared with everything)

- Measured 2026-12-19: model load 46 s, a 15 s take at 100 steps in 27 s, peak 5.5 GB VRAM, back to 0.01 GB allocated after unload. The script refuses to start
  with under 6 GB free (`AUDIOGEN_FAIL reason=low_vram`), empties the CUDA cache after every take
  and unloads the model at the end (`AUDIOGEN_RELEASED`).
- **Never** run it during a headless build (`dev_build_install.ps1`), a Hunyuan/Blender bake, or a
  device capture. Small runs beside an open Unity editor are fine.
- Batches: `--count` up to 8 at 100 steps is a normal session. Bigger sweeps go overnight, one
  process at a time (two processes load two copies of the model).

## 6. From take to game (the import path)

1. Generate into staging. Listen; keep about 1 in 4. Delete the rest.
2. A keeper goes to `Ziptide/Assets/Ziptide/Content/Audio/Clips/<Family>/` (`Music`, `Ambience`,
   `Stingers`, `Weapons`, …) **with its JSON sidecar** (rename both to the `aud.<family>.<event>` id
   style). The master plan names this folder; there is no `Assets/Audio/Music`.
3. Add the `original-work` entry (generator, model, date, prompt) to
   `docs/licensing/third_party_manifest.json` and a `docs/CREDITS.md` line, then
   `tools/third_party_license_gate.py` must pass.
4. Wire it: world beds go in the world's `AudioProfile` (clip, volume 0.35, crossfade 2 s).
   Stingers and boss layers wait for the stinger hooks / adaptive layer (`ADAPTIVE_AUDIO.md`).

**Licence (check the model page on the day you ship):** Stable Audio Open is under the Stability AI
Community License: commercial use is free while annual revenue stays under US$1M; above that you
need an enterprise licence. Output is AI-generated, so the same copyright note as Suno applies
(FIRST_HOUR_MUSIC_DIRECTION §0).

## 7. Coverage plan (proposed, for Terry's decision)

- **Every world gets a bed** (a 45 s seamless loop, or two layered loops for variety), built from
  its system's palette + the world's own line + its kinship tier. The ten systems in
  `docs/storyboard/v2/WORLD_CATALOG_V2.md` give ten palettes, so 69 worlds stay one family.
- **Big worlds that split into zones** (zone-split direction, 2026-12-18) get a bed per zone with
  its own time of day.
- **Combat layer per system** (one groove shared by its worlds) for the 0.7-1.0 ThreatLevel row of
  `ADAPTIVE_AUDIO.md`.
- **Bosses** (`ENEMIES_ENCOUNTERS_AND_BOSSES.md` §5: disable-in-stages): one bed per boss plus a
  stinger per stage clear and a "disassembled" finale stinger. The Lugnut mini-boss and the Mimic
  Vault are the first two.
- **Set pieces:** first Ziptide crossing, gate wakes, the Transmission fragments, the four endings
  (themes from the Suno/AIVA route; layers and stingers from here).
