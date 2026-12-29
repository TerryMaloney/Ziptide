# SOURCES_A — Research 6: Cinematic Audio

Prefix **A**. Pages were opened with a fetch tool on 2026-12-29 unless marked "search-confirmed".
PR #131 sources (`docs/research/living_world/SOURCES.md`) are reused by their IDs (E26 Half-Life: Alyx
sound, E27 Alien: Isolation, E28/E29 The Last of Us 1/2, E31 Limbo, E34 Dead Space 3 fear system,
E38–E47 Meta XR Audio SDK, Unity mixer/reverb/low-pass/audio settings, FMOD/Wwise voices, Steam Audio)
and are not re-listed here.

Classes: [FACT-DOC] official documentation · [DEV] developer testimony · [STUDY] academic/measured ·
[PRESS] journalism/analysis.

---

## Dynamic range, HDR audio, loudness

**A1. EA / Frostbite, "How HDR Audio Makes Battlefield: Bad Company Go Boom" (GDC 2009 session page) [DEV]**
URL: https://ea.com/frostbite/news/how-hdr-audio-makes-battlefield-bad-company-go-boom
- Session summary: Frostbite's HDR audio used real-world sound level approximations and an adjustable
  dynamic range to make the Bad Company mix easier and free time for polish. GDC 2009. The page gives no
  numbers and no mechanism detail.

**A2. Audiokinetic blog, "Wwise HDR: Overview and Best Practices for Game Mixing" [FACT-DOC]**
URL: https://www.audiokinetic.com/en/blog/wwise-hdr-overview-and-best-practices-for-game-mixing
- The top of the HDR window is the highest active voice volume; loud sounds duck quieter ones and ducks
  do not stack. Raising the window also raises the virtual-voice threshold. Example settings: ratio 2:1,
  envelope sensitivity 4–12, Active Range 0 for sounds that should not duck others; default loudness
  normalisation target −23 LUFS.

**A3. MCV/Develop, "Audiokinetic's Simon Ashby details what developers must realise to get the most from HDR audio" [DEV]**
URL: https://mcvuk.com/development-news/audio-special-getting-ready-for-hdr-audio
- Ear range above 130 dB vs a typical listening environment of about 40–50 dB. HDR suits 3D-world
  sounds; UI, non-diegetic music and narration usually sit outside it; many games keep critical dialogue
  out of HDR. Mainly the transient of the loudest sounds should move the window, not the tail.

**A4. Louis-Xavier Buffoni (Audiokinetic), "Finding your way with High Dynamic Range audio in Wwise," Designing Sound (2013) [DEV]**
URL: https://designingsound.org/2013/06/finding-your-way-with-high-dynamic-range-audio-in-wwise/
- Credits DICE (Clerwall, GDC 2009) with the idea: "every sound is important, but not at the same
  time." Start from a conventional mix and push only a handful of sounds over the threshold; prefer a
  finite ratio; bad ballistics cause pumping; edit an explosion's envelope to carve a brief silence
  before it.

**A5. Game Audio Network Guild, "The Mix in The Last of Us" (Phil Kovats, Jonathan Lanier) [DEV]**
URL: https://www.audiogang.org/?p=2615
- Naughty Dog rejected HDR for TLOU ("things are scarier when you're straining to hear them") and used
  "Parametric Dynamic Range" driven by tension and mood. Per-sound falloff curves; reverb-portal
  propagation; obstruction with "high SPL hear-through" (gunshots pass, voices muffle); an obstructed-
  dialogue sweetener (direct path unfiltered, reflections filtered); mixed from the first sound placed;
  final mix ~20 hours for a ~16-hour game.

**A6. GDC Vault, Jonathan Lanier, "Aural Immersion: Audio Technology in The Last of Us" (GDC 2014) [DEV]**
URL: https://www.gdcvault.com/play/1020444/Aural-Immersion-Audio-Technology-in
- Abstract only: believable but subtle immersion, tactical information, keeping key dialogue audible,
  occlusion/obstruction, dynamic mixing, environment leading the player.

**A7. ADSR Sounds, "The Sound Design of DOOM — Exclusive Q&A" (Ben Carney, Chad Mossholder; 2016) [DEV]**
URL: https://www.adsrsounds.com/news/the-sound-design-of-doom-exclusive-qa/
- Audio director Chris Hite's rule: "Weapon sounds never get ducked by anything, not even VO."
  Distorted, layered metal impacts for a chunky pickup; a simple synthetic hum for a forcefield described
  as "deadly and subtle"; authored at 96 kHz/24-bit, shipped at 48 kHz/16-bit.

**A8. Audiokinetic blog, "INSIDE — Game Audio Using Wwise" (Martin Stig Andersen, Jakob Schmid, Wwise Tour) [DEV]**
URL: https://www.audiokinetic.com/en/blog/inside-game-audio-using-wwise
- Synth sounds re-recorded through a human skull; quiet passages where footsteps are raised and the rest
  drops away; a voice sequencer for breathing (continuous and rhythmic modes); footstep/breath beat-
  matching; a 6-second shockwave cycle tied to a musical loop; reverb sends modulated by cover.

**A9. Game Informer, "Noises in the Dark: Exploring the Sounds of Dead Space" (2009) [DEV via PRESS]**
URL: https://gameinformer.com/b/features/archive/2009/12/11/feature-noises-in-the-dark-exploring-the-sounds-of-dead-space
- Fear emitters on enemies and doors (up to four music layers each, rising with proximity). Built on
  loud/soft and abrasive/smooth contrast: the quietest moment (first zero-G: breath and boot clanks)
  precedes "the loudest room in the game". Shortened, simplified loops plus a drifting "ambi-patch" so
  repeated passes differ; sourceless floating sounds; necromorph voices from five or six animals.

**A10. Designing Sound, "All About the Sound of Dead Space" (Don Veca, 2009) [DEV]**
URL: https://designingsound.org/2009/06/all-about-the-sound-of-dead-space/
- Score built from textures and mood that can move into "a blaring dissonant cacophony" with gameplay;
  most source material field-recorded by the team; analog synths and outboard processing for futuristic
  sounds.

## Machine personality and layering

**A11. A Sound Effect, "Titanfall 2" sound (Erik Kraber, Tyler Parsons, Rick Hernandez, Brad Snyder, Joshua Nelson; interview by Jennifer Walden) [DEV]**
URL: https://asoundeffect.com/titanfall-2-sound/
- BT's voice: confident, calm, warm, "just enough grit"; three simultaneous processing layers (cockpit
  speaker with tight reverb, external PA with bass, distortion and distance-dependent slap, helmet radio)
  blended by the player's situation. Robot families sound "related but distinct". Servo recordings from
  an Arduino rig; contact-mic machinery for weight. Procedural mix priority by friend/foe, aim direction
  and player health; occlusion so near threats stand out; ambience kept subtle.

**A12. Symbolic Sound, "Thinking through sound — Ben Burtt and the voice of WALL-E" (2024) [DEV]**
URL: https://news.symbolicsound.com/?p=4035
- "Always give the impression of what WALL-E was thinking through sound"; short phrases played like an
  instrument; synthesis artifacts kept; vocal sounds combined with the motors of arms, head and treads so
  every part of the machine contributes to expression.

**A13. A Sound Effect, "Robot sound design" (Dr Iain McGregor, Edinburgh Napier University) [STUDY/DEV]**
URL: https://asoundeffect.com/robot-sound-design
- High, variable pitch reads as excited; rising pitch as argumentative; slow falling pitch as
  hesitation or sadness; richer upper harmonics read as happy. A truncated sound suggests the device is
  inactive; standby uses a slow natural decay and a gentle rise on return. Beeps "quickly become an
  annoyance"; novel associative sounds work best.

**A14. A Sound Effect, "Game audio immersion" (guest article; author worked on an unnamed AAA title) [DEV]**
URL: https://www.asoundeffect.com/game-audio-immersion/
- Repetition causes listening fatigue; "the sweet spot between the boredom of monotony and the safety of
  recognition"; signature cues (coin, alert) should stay fixed. Doors split into handle/swing/sweetener/
  end layers: 5 variants per layer give 125 combinations (625 with the sweetener). A sound that stops can
  itself break immersion. Informal test: 19 players, out-of-tune ambience led players to quit a minute or
  two earlier (informal, not peer reviewed).

## Psychoacoustics

**A15. Kolarik, Moore, Zahorik, Cirstea & Pardhan, "Auditory distance perception in humans: a review of cues, development, neuronal bases, and effects of sensory loss," Attention, Perception & Psychophysics 78 (2016) [STUDY]**
URL: https://pmc.ncbi.nlm.nih.gov/articles/PMC4744263
- Level falls ~6 dB per doubling of distance in free field (~4 dB in one reverberant auditorium).
  Direct-to-reverberant ratio (DRR) falls with distance and is most useful indoors. Distant sources lose
  high frequencies. Binaural level differences give distance up to ~1 m. Near sources are overestimated,
  far sources underestimated; judgments are most accurate around 1 m.

**A16. Ghazanfar, Neuhoff & Logothetis, "Auditory looming perception in rhesus monkeys," PNAS 99(24) (2002) [STUDY]**
URL: https://pmc.ncbi.nlm.nih.gov/articles/PMC137788
- Rising-intensity harmonic tones drew longer orienting than falling ones (about 9.99 s vs 4.37 s);
  the bias did not hold for white noise. Cites human work where listeners overestimate level change in
  rising tones.

## Meta, Unity, Android and middleware documentation

**A17. Meta, "Immersive sound" design guidelines [FACT-DOC]**
URL: https://developers.meta.com/horizon/design/immersive_sound/
- HRTFs replace panning; head-locked stereo music "should generally be avoided when possible"; keep
  important sounds audible at range; ~−6 dB per doubling; reverb is a key distance cue; localisation
  needs "significant frequency content above 1500 Hz"; low sounds are hard to locate and can use pan and
  attenuation; avoid pure tones; volumes "comfortable for long-term listening"; spatialisation has
  overhead, so measure.

**A18. Meta, "Meta XR Audio SDK features" (Unity) [FACT-DOC]**
URL: https://developers.meta.com/vr/documentation/unity/meta-xr-audio-sdk-features/
- HRTF spatialisation, room acoustics, near-field rendering within ~1 m, first-order ambisonics
  (AmbiX). Spatializer is "highly optimized" but costs more than plain 3D panning; audio runs on its own
  thread. Early reflections scale with distance. No CPU figures.

**A19. Meta, "Meta XR Acoustic Ray Tracing — Unity overview" [FACT-DOC]**
URL: https://developers.meta.com/horizon/documentation/unity/meta-xr-acoustic-ray-tracing-unity-overview/
- Geometry-based early reflections, reverb, occlusion, obstruction and diffraction, as "an alternative
  to the lightweight Shoebox Room Acoustics model." No cost figures on the page.

**A20. Keywords Studios / Sound Lab, "Batman VR soundscapes: capturing Gotham's gritty essence" (case study) [DEV]**
URL: https://www.keywordsstudios.com/en/case-studies/soundlab-batman-vr-soundscapes-capturing-gothams-gritty-essence
- Arkham Shadow (Wwise + Unity): pre-mixed 4-channel AmbiX beds with reverb and distant detail baked in,
  custom emitters that hand off from ambisonic to directional when the player leaves them; a few point
  emitters only for key objects; beds keep constant volume regardless of head movement.

**A21. Road to VR, "'Batman: Arkham Shadow' Behind-the-scenes — Insights & Artwork from Camouflaj" [DEV]**
URL: https://www.roadtovr.com/batman-arkham-shadow-behind-the-scenes-insights-artwork-from-camouflaj/
- Ryan Payton lists the game's "ray tracing-powered audio" among the features that landed well. (No
  technical detail or cost given.) Also used in SOURCES_F for traversal and combat.

**A22. MCV/Develop, Sam Cooper (Creative Assembly) on Alien: Isolation audio [DEV]**
URL: https://mcvuk.com/development-news/how-alien-isolation-is-using-audio-to-manipulate-player-emotions
- "Dynamic contrast" and nonlinear sounds; runtime rather than baked processing for a cinematic mix;
  convolution reverbs on then-new consoles; a sound a second late can turn horror into comedy, so timing
  is tuned iteratively.

**A23. Unity 6 Manual, "Audio Clip Import Settings reference" [FACT-DOC]**
URL: https://docs.unity.com/en-us/engine/6000.0/manual/audio/reference/class-audio-clip
- Decompress On Load for small sounds; Vorbis decompressed uses ~10× the memory of compressed (ADPCM
  ~3.5×); Compressed In Memory decodes on the mixer thread (DSP CPU); Streaming decodes per instance with
  ~200 KB overhead per stream. PCM for short effects (lightest CPU); ADPCM for noisy, frequent sounds
  (footsteps, impacts, weapons; 3.5× smaller than PCM); Vorbis for medium effects and music.

**A24. Android Developers, "Improve audio performance" (Unity on Android XR) [FACT-DOC]**
URL: https://developer.android.com/develop/xr/unity/performance/audio?hl=ko
- Limit concurrent sources; spatialise only nearby sounds and pan distant ones; do not stream music from
  compressed asset bundles (spiky CPU); preload with Load in Background + Decompress On Load. No numbers.
  (Page is for Android XR, not Quest; applies by analogy.)

**A25. Designing Sound, "Video games and loudness standards: interview with Sony's Garry Taylor" (2012) [DEV]**
URL: https://designingsound.org/2012/07/30/video-games-and-loudness-standards-interview-with-sonys-garry-taylor/
- Sony ASWG: −23 LUFS for console, −18 LUFS for handheld (PS Vita), ±2 LU; measure at least 30 minutes
  of representative play with a BS.1770 meter; adapt loudness range to the target system.

**A26. Loïc Couthier & Danjeli Schembri (PlayStation Studios), "Mastering a Game with Wwise, Part 1" (Audiokinetic blog) [DEV]**
URL: https://audiokinetic.com/ko/blog/mastering-a-game-with-wwise-part1
- PlayStation guidance as of Feb 2024: console −24 LUFS ±2, mobile/portable −18 LUFS ±2, true peak
  ≤ −1 dBTP, loudness range ≤ 20 LU, measure ≥ 30 minutes across representative states. No headphone-
  specific target; for platforms without a standard, compare reference titles. (Read via the Korean-locale
  URL; the English URL failed to load.)

**A27. Alex Riviere, "Standardizing loudness in virtual reality," Game Developer blog (2016) [PRESS]**
URL: https://www.gamedeveloper.com/audio/standardizing-loudness-in-virtual-reality
- No VR loudness standard exists; headphone listening raises hearing-safety stakes; argues for consistent
  levels, a medium-to-high loudness range and avoiding fatigue. No measurements.

**A28. Audiokinetic blog, "Hellion — Sounds from Outer Space" [DEV]**
URL: https://www.audiokinetic.com/en/blog/sounds-from-outer-space-hellion-game
- In vacuum the player hears only through contact and vibration; an Atmosphere parameter tied to air
  pressure drives EQ, distortion, convolution, volumes and max distances; helmet/visor state changes the
  mix; material transmission faked with two small impulse responses (aluminium tube, metal bucket).

**A29. Microsoft Learn, "Project Acoustics Unreal and Wwise Design Tutorial" [FACT-DOC]**
URL: https://learn.microsoft.com/de-DE/gaming/acoustics/unreal-wwise-design
- Occlusion output in dB read through a designer curve (recommended linear 0 → −100 dB; −50 dB endpoint
  halves the effect); per-source Occlusion Multiplier, Wetness Adjustment, Decay Time Multiplier,
  Outdoorness Adjustment (−1 to +1). Reverb sends need their own distance rolloff. (German-locale URL;
  page content in English.)

**A30. ITU-T H.870 (03/2022) summary, "Guidelines for safe listening devices/systems" (WHO–ITU) [FACT-DOC]**
URL: https://www.itu.int/dms_pubrec/itu-t/rec/h/T-REC-H.870-202203-I!!SUM-HTM-E.htm
- Two exposure criteria (adults, children) on the equal-energy principle; dosimetry guidance; **gaming
  devices are "reserved for future study."** The summary states no numeric limits; the full text was not
  read here.

## Considered and not used
- PubMed 2798023 (room reflectance and perceived auditory distance): fetch was rate-limited twice; A15
  covers the same cues.
- Meta blog on the Arkham Shadow soundtrack (Kazuma Jinnouchi): page body did not load.
- Unreal Engine interview on Metro Awakening: page failed to load.
- A Sound Effect Elite Dangerous article: URL returned the site homepage.
