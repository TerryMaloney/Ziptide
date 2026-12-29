# 01 · New technique evidence from acclaimed games

**Status:** RESEARCH ONLY, 2026-12-29 (Pilot 62). Docs only; no code, scene, asset or Unity change.
**Covers Pilot 62:** §1 cinematic direction, §2 graphics, §3 physical presence, §4 believable people, §6 sound (new evidence and corrections only). **Source prefix:** K (sources table at the end of this file).
**Stacked on** PR #132 (`docs/research/aaa_production/`) and PR #131 (`docs/research/living_world/`); their source IDs are reused as is.

Source prefix K. Written 2026-12-29.
Scope: new technique evidence for cinematic VR direction, standalone graphics, physical presence (hands, tools,
weight, machinery, vehicles, holsters, weapons, haptics), believable people and creatures, companions, and sound
and music. Sources already in `prior_urls.txt` were skipped (for example the Road to VR Arkham Shadow pages 1–2,
Mogura GDC 2025 notes, the Into the Radius guest posts, the A Sound Effect Alyx and Titanfall 2 articles).

Evidence key: [STUDY] measured or academic · [DEV] developer testimony · [FACT-DOC] official documentation ·
[PRESS] journalism or analysis. This research's inferences are marked [INF]. "For ZIPTIDE" lines are hypotheses unless a
measured source backs them.

Caveats on reading depth: several GDC Vault talks are members-only, so only their abstracts were read (K2, K3, K32,
K78). The Valve developer-commentary transcript host (combineoverwiki) is blocked from this environment, so no new
Alyx commentary was used. Arizona Sunshine 2's dog Buddy has no public developer talk; what exists is interviews and
reviews (K9–K13).

---

## 0. Strongest new findings (ranked by value to ZIPTIDE)

1. **Arkham Shadow's Quest 3 lighting recipe is Unity and is public** (K1). Baked lightmaps plus a specular term
   rebuilt from the lightmap's dominant direction; per-character "custom SH probes" giving a three-point rig through
   `MaterialPropertyBlock` and `SphericalHarmonicsL2`; Subtractive mixed lighting; projected "fake" character shadows
   onto static geometry; reflection probes normalized by a lighting ratio; planar "reflection proxies". This is the
   closest published match to ZIPTIDE's stack (Unity 6 URP, Quest 3S). [DEV]
2. **"Hands stop at surfaces" has measured support, and "hands vanish while holding" has measured opposition**
   (K57, n=23). Outer (non-penetrating) hands were preferred and tended toward higher ownership; tracked
   (penetrating) hands were faster to grasp; the disappearing-hand condition was least preferred and lowest in
   ownership. This cuts against Owlchemy's "tomato presence" anecdote (K51, K52). [STUDY vs DEV]
3. **The virtual nose does not work; a world-fixed horizon and vehicle-fixed frames do** (K63 preregistered n=32:
   null; K65 n=22: earth-fixed horizon only; K64: cockpit frames cut nausea and disorientation). For Scrapper
   flight, skiffs and ziplines, use vehicle-fixed structure plus a stable horizon, not a head-locked anchor. [STUDY]
4. **Heavy valves and cranks can feel stiffer without hardware**: scaling hand-to-knob rotation down to a gain of
   0.67 went unnoticed; the just-noticeable step in resistance was about 0.81 (K58, n=20). [STUDY]
5. **Haptics should never lag the sound**: listeners detect audio-first asynchrony at about 13–26 ms, tactile-first
   at about 28–51 ms (K61, n=6). Fire the haptic in the same frame as the sound or slightly before. [STUDY]
6. **Generate haptics from the audio, owned by audio** (K25): Sanzaru made over 700 audio-driven haptic assets in
   Asgard's Wrath 2 with Meta Haptics Studio, routed through the audio middleware with shared parameters, and used
   haptics as the "sub" in cinematics, while warning against overuse in intense fights. [DEV]
7. **A companion relationship needs a reply channel** (K16, K20, K21): Titanfall 2 added dialogue options after
   playtesters spontaneously answered BT's "are you okay?"; the choice is an attitude, not a plot branch. [DEV]
8. **Non-verbal companion grammar** (K33–K35, K36): Quill makes eye contact, waits for the player's response,
   high-fives herself if left hanging, signs "calm down" at frantic waving, and points to hint because Moss has no
   UI hint system; Trico shows trust by distance and needs less coaxing as the bond grows. Directly usable for RILL's
   lens and body language. [DEV + PRESS analysis]
9. **Machinery feels better as a tool than as a bare hand** (K29): Red Matter 2's grabbers copy the shape of the
   player's controller, show which button the finger is on, hold tools so they can't be dropped, and put a visible
   pivot between tool and load to explain the missing weight. [PRESS + DEV quote]
10. **Ambience on Quest can be baked to ambisonics** (K7): Arkham Shadow's soundscape put most detail (neighbors
    arguing, radiators, pipes) into one ambisonic bed with reverb pre-mixed, keeping point emitters only for key
    visible objects; the brief was "everything that moved had to make a sound". [DEV-vendor]
11. **Sparse beats dense in VR horror mixing** (K48): Alien: Rogue Incursion shipped 9 reverb presets but used 5 for
    most of the game, removed ambience to make loud events land, used sidechains instead of combat states, and spent
    about 40% of mix time fixing when sounds trigger. [DEV]
12. **Music must not become a threat detector** (K47): Alien: Isolation's score reacts to what the player sees,
    not to the alien's proximity; the alien's own noises carry its intent. [DEV]
13. **Static light does not guide the eye; sound plus motion does** (K82, n=26): non-moving light cues produced no
    measurable attention; sounds pulled the view even from behind. [STUDY]
14. **Show the giant before you meet it** (K22, K75): Asgard's Wrath 2 shows "Fluffy" on the horizon early;
    Behemoth shows its giant as a moving mountain or a valley carved by its passing before the fight. [DEV + PRESS]
15. **Average VR sessions are short**: Skydance balances progression around a reported average session of
    30–40 minutes (K74). Owlchemy reports players misjudge time in VR by 4–5× (K52). [DEV]

---

## 1. Cinematic VR direction (anticipation, reveals, peaks, without taking the camera)

**1.1 Anticipation through distant scale.** Asgard's Wrath 2 lets the giant creature Fluffy appear on the horizon
early, building curiosity before the player reaches and climbs it (K22). Behemoth's first giant is seen as a moving
mountain in the distance, or as a valley its passing has carved, before the boss fight, where a foot stomp and
building-sized swings sell scale (K75). Don Carson (Walkabout) uses oversized detail outside a window, such as a
giant tentacle, to suggest scale beyond the space (K80).
- For ZIPTIDE [INF]: give Toxic City's signature creature a "seen before met" beat from the canal approach or the
  zipline: a silhouette, a wake in the canal, or damage it has left. Cost is one animated far LOD or impostor plus
  sound; no camera control is needed.

**1.2 Short, contained, then retired mechanics.** Titanfall 2's "Effect and Cause" began as a one-designer action
block; the team trimmed it rather than spreading it over the game, and a lead programmer judged that stretching
it "might have been a bad thing anyway" (K16). It was built as two stacked copies of the level with a teleport
between them, which roughly doubled art work but kept the tech simple (K16, K18, K19). It received more
development time than any other level (K19).
- For ZIPTIDE [INF]: a ziptide gate or a time-shifted district can be a short set-piece, and "two stacked copies
  plus teleport" is a cheap way to build a before/after reveal (Scrapper "changed ship" return, Toxic City
  repaired vs broken). Budget the doubled art.

**1.3 Prototype many small moments, keep few.** Respawn's action blocks: one designer, a few days to a week,
placeholder art, no constraints beyond fun; Zampella cites 100–200 made on the earlier project, with weak ones
dropped and standouts promoted (K17). Fukuda's campaign mix goal was "211": two parts pilot combat, one part
mobility and puzzles, one part titan combat (K16).
- For ZIPTIDE: an "action block" lane in Forge (1-week, greybox, one owner, kill or promote) fits the agent
  pipeline. Verification: count blocks made versus promoted; playtest each block for 5 minutes.

**1.4 Pacing structure from theme parks.** Carson: meet expectations, then exceed them; "accordion" the space
(alternate contained and open); plan a midpoint peak and a finale; vary intensity with simple pleasant stretches;
breadcrumb storytelling (a conquistador skeleton) that visitors assemble themselves; build one mechanic into each
place; characters as looping vignettes that need no interaction (K80).

**1.5 Avoid long static cutscenes.** Asgard's Wrath 2 avoids long static cutscenes, keeps them within a set
length, and uses small gameplay-like beats (IGN via K24, secondhand). Hubris avoids long cutscenes, uses film
lighting to highlight key elements, and stops players picking up objects near characters during a scene (K81).
Arkham Shadow punches toward an enemy to trigger a cinematic transition rather than stick movement (K4).
- For ZIPTIDE: during RILL story beats, freeze grabbability in a small radius around the speaker instead of
  locking the player. Cost is a trigger volume and an interaction-layer toggle.

**1.6 Guiding attention without camera control.** In a 360° film study (n=26), sound sources and moving objects
created significant gaze hotspots; non-moving lights did not; a flickering lamp placed high was ignored; guidance
was weakest at the start of a new scene; a sound placed near 180° took longer to win the gaze (K82) [STUDY].
- For ZIPTIDE: reveals should be cued by sound plus motion (RILL drifting toward it, a moving machine part, a
  bird), not by a static spotlight. Allow extra time when the target is behind the player or at scene start.

**1.7 Lenient interaction keeps cinematic flow.** Arkham Shadow completes a door knob turn after about half a turn,
builds locomotion into combat, reuses established conventions, and ships fewer features at higher quality (K1).
Camouflaj staff say they "diligently" studied other VR games and name AC Nexus, RE4 VR, Superhot, Saints &
Sinners, The Song in the Smoke and Asgard's Wrath 2 as references (K8).

---

## 2. Graphics and technical art on standalone Quest

**2.1 Arkham Shadow (Unity, Quest 3) — the recipe** (K1, from the GDC 2025 talk K2) [DEV]
- Static geometry: Unity lightmaps. Direct specular is evaluated along the lightmap's dominant light direction,
  multiplied by a luminance-derived mask with a minimum threshold and attenuation. This gives sheen on baked
  surfaces without realtime lights.
- Dynamic characters: Unity light probes (SH). "Custom probes" override SH per character through
  `MaterialPropertyBlock`, accumulating three sources with the `SphericalHarmonicsL2` API, giving each character a
  three-point light rig at probe cost.
- Mixed lighting: Subtractive mode. Static objects get direct light from the lightmap; dynamic objects get realtime
  direct light; indirect goes to lightmaps (static) and probes (dynamic).
- Character shadows on the static world ("fake shadows"): render shadow maps, render opaque forward, render a
  projection volume that reconstructs world position from depth and produces attenuation, blend into the frame
  buffer, then render transparents.
- Reflections: reflection probes with "cubemap normalization": SH stored at capture time; in the fragment shader the
  reflection is scaled by diffuse lighting at the fragment over diffuse lighting at the probe (vertex normal).
  Plus "reflection proxies": images of specific objects mirrored over a reflection plane into a screen-space
  buffer.
- Frame rate: a press interview quotes Payton on 72 fps on Quest 3 (K4) [PRESS; check before citing].
- For ZIPTIDE, ranked by cost [INF]:
  1. Probe normalization (shader math only; fixes probe reflections glowing in dark corners of canals and
     interiors). Low cost.
  2. Dominant-direction specular on baked surfaces (needs Directional lightmaps; one extra texture sample). Low.
  3. Per-character custom SH three-point rig for Cal's hands, RILL and named NPCs (CPU per renderer, no GPU
     lights). Low to medium.
  4. Projected character shadows onto baked ground (one shadow map plus a volume pass; replaces a realtime
     shadow light). Medium; relevant to the open "one realtime shadow" decision.
  5. Planar reflection proxies for canal water (only a few objects rendered mirrored). Medium to high; test
     against the frame budget.

**2.2 Bake with a fast GPU baker, preview live.** Survios used Lumen only in the editor and shipped precomputed GPU
bakes to Quest 3; a map bake fell to about 30 minutes from 4–8 hours (K49) [DEV]. Ultrawings 2 (Unity 6 URP) blends
lightmaps over a real-time time-of-day cycle without a fade or load, but adding more islands to its seamless world
would turn it into a "slideshow", so expansion needs hard loads (K69) [DEV].
- For ZIPTIDE: bake turnaround time is a production metric; time-of-day changes should use lightmap blending
  between a few baked sets rather than realtime GI.

**2.3 Red Matter on Quest.** Unreal's Proxy LOD for backgrounds cut draw calls; a team of eight built Red Matter
(K27) [DEV]. Press observation of Red Matter 2 on Quest 2: heavy use of bump and parallax mapping, refraction in
bottles and fogged glass, smooth round light fixtures, sloshing liquid shading (K28) [PRESS, no dev confirmation].

**2.4 Quest CPU hygiene from a melee game** (Ninja Legends, K87) [DEV]: pre-instantiate VFX (instantiation was
measured above 1 ms per effect at 72 fps); spread low-priority effect activations one per frame; move cut debris to
a physics layer that collides only with the environment; raise the CPU level just before a predictable spike.
- For ZIPTIDE: stun impacts, sparks, salvage breaks. Verify with OVR Metrics frame-time traces in the stun-heavy
  arena.

**2.5 Meta guidance** (K88) [FACT-DOC]: every extra pass (realtime shadows, bloom, HDR, blur) costs; put
text-heavy UI on compositor layers so it is sampled once; Application SpaceWarp doubles frame time but motion
vectors cost about 30% of the new frame and fast swings show artifacts.
**2.6 Unity 6 shader options for Quest** (K89) [FACT-DOC, Unity 6.5 docs]: skip shadow lookups and lighting for
back-facing surfaces, skip zero-attenuation lights, a point-light-only forward loop, light-loop unroll (URP Per
Object Limit = 1). Check whether 6000.2 exposes them before relying on them [INF].

**2.7 Arizona Sunshine 2 on Quest: physics rate risk.** A review observed physics on Quest running at about half
frame rate or lower, causing stuttering throws and frequent hand clipping, much less on tethered headsets (K12)
[PRESS]. Vertigo built a high-quality and a mobile version together and wrote its own physics in Unity (K11) [DEV].
- For ZIPTIDE: if `Time.fixedDeltaTime` is raised on Quest to save CPU, held objects and physics hands will clip.
  Test hand-to-object contact at the shipping fixed step.

---

## 3. Physical presence

**3.1 Hand rendering at contact (measured).** Canales et al. (SAP 2019, n=23, within-subjects) compared eight grasp
visualizations (K57) [STUDY]:
- Hands that stop at the surface ("outer hand") were preferred before and after use; they tended toward higher
  ownership; grasp was slower and grip looser than with penetrating tracked hands.
- Hands that disappear during the grasp were least preferred and scored lowest on "hands part of my body".
- Transparency and contact "dimples" did not improve performance or ownership.
- Authors' recommendation: outer hand when preference and ownership matter; tracked hand when speed matters;
  avoid disappearing hands.
- Contrast: Owlchemy's "tomato presence" (hide the hand while holding; presence transfers to the object) is
  presented as a playtest observation without data (K51, K52) [DEV]. nDreams' Sam Gage also cites it (K73).
- For ZIPTIDE: keep hands visible and stopped at surfaces for machinery, ladders and valves (the open "hands stop
  at surfaces" decision gets measured support). Consider a ghost tracked hand only for fast combat grabs.
  Verification: A/B on 8–10 testers, grab time and a 3-item ownership question.

**3.2 Tools that explain the missing feedback.** Red Matter 2 (K29) [PRESS with dev quote]:
- Grabbers shaped like the player's real controller (per platform) so pose and centre of gravity match.
- Buttons on the in-game tool show which one the finger rests on: a built-in control reminder.
- A single grab point is presented as a futuristic tool, not a crippled hand.
- A mechanical pivot between tool and object "insulates" the hand, explaining why weight isn't felt; heavy items
  move sluggishly through an inertia-like system.
- Tools live in the grabbers, so they can't be dropped; non-interactive objects are signalled by omission (a
  cabinet with its handles removed).
- Schaar: the best UI is no UI.
- For ZIPTIDE: Cal is a repair technician. A salvage multi-tool or clamp with a pivot head is a diegetic reason for
  weightless lifting and a place for the Scrapper's upgrade progression. Cost: art plus grab-point setup.

**3.3 Rotary machinery resistance without hardware.** Feick et al. "Turn-It-Up" (n=20, motorized proxy knob)
(K58) [STUDY]:
- Real rotation scaled down to virtual rotation (C/D gain ≤ 1) raises perceived resistance.
- Conservative detection threshold: gain 0.67 (SD 0.08); just-noticeable difference in resistance: 0.81
  (SD 0.06); haptic tick marks did not change thresholds.
- The illusion is visual, so it fails if the user looks away; keep hand and knob in view.
- For ZIPTIDE [INF]: stiff valves and rusted wheels use gain 0.75–0.85; free spinners use 1.0. The study used a
  physical knob; on controllers the effect is untested, so verify with a quick A/B.

**3.4 Interaction leniency and intent.** Valve adjusts hand position and grab timing to infer intent (K31);
Arkham completes actions early (half-turn door knob) (K1); Stormland lets climbing hands grab a wall from several
feet away, which also keeps faces off walls and reduces neck strain (K71) [PRESS].
- For ZIPTIDE: climbing and zipline mounts should snap from a generous radius. Verification: count failed grabs
  per minute in Toxic City climbs.

**3.5 Weight and traversal.** Hubris maps jump distance to how long the button is held; tuning took about six
months; arm-only climbing needed automation to feel right and was never "exactly right" (K81) [DEV]. Boneworks
designs for 1–2 hour sessions because physical play tires players, and wants mimed lifting of heavy items to look
believable to onlookers (K55) [DEV]. Bonelab derives avatar strength and speed from body proportions and
prioritizes fixes for 1–4 m avatars (K56) [DEV].

**3.6 Diegetic status and inventory.**
- Metro Awakening: the gas mask hangs on a backpack you reach over your shoulder for; fogged masks are wiped by
  hand; ammo is checked by pulling the clip, which is open so rounds are visible; UI is diegetic wherever
  possible (K14, K15) [DEV].
- Behemoth: in poison swamps you cover your mouth with your hand to stay safe (K74) [DEV].
- Into the Radius 2: weapon cleaning now needs some parts detached; cleaning brushes wear out and are replaced;
  cleaning oil is used faster; 16 guns in 9 calibers planned, fewer than ITR1 but each built from scratch (K40–K42)
  [DEV + PRESS].
- Alien: Rogue Incursion reloads by tipping the rifle, dropping the clip, racking a side lever; a tablet scrolls by
  touch; hard drives are inserted by hand (K50) [PRESS].
- Stormland: a dropped gun floats for a few seconds, then returns to its holster; a floating gun works as a third
  hand while rearranging holsters (K71) [PRESS].
- The Gallery's backpack: reach over the shoulder; about 400 PAX players found the gesture natural but could not
  swipe a carousel reliably, so the team returned to a fixed grid; dropping the grip button for the trigger also
  helped. Takeaway: fewer physical inputs gave more immersion (K72) [DEV].
- For ZIPTIDE [INF]: Cal's toxic-air filter wiped by hand, a respirator cover gesture in Toxic City gas, a
  stun-tool charge visible in a glass cell, a tool that floats and auto-returns, and a fixed-grid satchel. Avoid
  carousels.

**3.7 Haptics production.**
- Meta Haptics Studio turns WAV/OGG/MP3/AIFF into amplitude and frequency envelopes plus short emphasis
  transients; exports `.haptic` for the Unity Haptics SDK; auditions live on the headset (K60) [FACT-DOC]. Meta's
  design page: use haptics for confirmation, distinct error patterns, urgency, textures and resistance, always in
  sync with audio and visuals (K59) [FACT-DOC].
- Asgard's Wrath 2: haptics as a single pass after audio was final, bulk-imported, mostly auto-generated, over
  700 assets; ownership moved to the audio team after cross-discipline work gave inconsistent results; local audio
  parameters (bow string tension) drive the haptic through one shared parameter; haptics act as the "sub" for
  cinematic moments; caution against overuse in intense fights (K25) [DEV].
- Timing: auditory-tactile asynchrony is detected sooner when audio leads (about 13–26 ms) than when touch leads
  (about 28–51 ms) (K61, n=6, 25 ms bursts) [STUDY].
- Behemoth on PS VR2 used headset haptics for a throbbing-temples stamina warning (K75) [PRESS]. Quest has no
  headset haptics; use audio and controller pulses instead [INF].
- For ZIPTIDE: every machine verb (valve detent, latch, winch ratchet, gate lock) gets a sound and an
  auto-generated haptic from the same file, triggered in the same frame. Cost is low: Haptics Studio is free.
  Verification: an automated check that each interaction event has a paired audio and haptic asset.

**3.8 Accessibility in physical design** (Owlchemy, K53, K54) [DEV]: one-handed mode by turning off a controller;
adjustable-height work surfaces with a handle; a mode that makes the player small to reach low areas; puzzles that
pair colour with shape; subtitles with speaker name, portrait and an arrow toward the speaker; adjustable
handlebars; testing in person because body language shows confusion.

---

## 4. Vehicles and cockpit comfort

**4.1 Head-fixed anchors don't help; world- and vehicle-fixed ones do.**
- Original virtual-nose study: 41 participants; nose group played 94.2 s longer in one demo and 2.2 s in another;
  participants did not notice the nose (K62) [STUDY, press release; limited statistics].
- Preregistered replication (Yip et al. 2024, n=32, power > 90%): no effect (FMS 7.44 vs 7.53, p=0.92); any
  benefit unlikely to exceed 26%. Authors argue a head-fixed frame can't separate head rotation from simulated
  rotation, while a background frame such as a cockpit could (K63) [STUDY].
- Earth-fixed horizon (Hemmerich et al. 2020, n=22 after 8 dropouts for sickness): only the earth-fixed horizon
  reduced sickness; a moving horizon or a fixation cross did not (K65) [STUDY].
- VRCockpit (n=18 racing, n=10 FPS): four fixed frames around the player reduced nausea and disorientation without
  hurting immersion or performance (K64) [STUDY, small samples].
- For ZIPTIDE: the Scrapper's canopy struts and dash should be vehicle-fixed and always visible during ziptide
  transit; keep a readable horizon or large stable landmark when the ship banks; skiffs keep the bow and gunwales
  in the lower view.

**4.2 Control alone is not a cure.** In a yoked design, drivers and passengers did not differ in sickness incidence
(K67) [STUDY, abstract only]. Ultrawings' developer reports that hand-held stick and throttle removed his own
sickness (K69) [DEV, anecdote]. Treat "the player drives so it's fine" as unproven.

**4.3 Fast motion over low-contrast ground.** Stormland allows fast travel only over flat, low-contrast clouds so
fast optic flow stays in the lower visual field (K71) [PRESS analysis].
- For ZIPTIDE: zipline routes over open water or haze are more comfortable than routes past dense facades. Check
  routes with a "close high-contrast geometry within 2 m at speed" lint [INF].

**4.4 Flight assistance.** Iron Man VR computes up to a dozen forces per frame, preserves momentum, uses invisible
"bumpers" that predict and cushion collisions, and lowers thrust in tight spaces (K70) [DEV].
- For ZIPTIDE: Scrapper docking and canal skiffs get predictive bumpers and context-limited speed.

**4.5 Cockpit controls with motion controllers.** VTOL VR uses a "soft lock" on stick and throttle so the hand can
drift and rest on the knee, subtle haptics on stick tilt, and an oversized cockpit and HUD because text must be
large and the player can't lean into the HUD (K68) [PRESS + DEV].

**4.6 Passive rides.** In a real in-car VR study (n=30), cues that anticipated turns and stops were reported to
ease sickness in interviews, but questionnaire differences were not significant; adding a demanding secondary task
increased workload and, for some, sickness (K66) [STUDY].
- For ZIPTIDE: during ziptide transit or a canal ride, preview turns with RILL or with lights on the track, and
  avoid demanding tasks while the ship moves.

---

## 5. Believable people and creatures

- **Alien: Isolation** (K46, K47) [DEV]: 70–80 animation sets; the head has its own animation layer so players
  read intent; the alien investigates secondary sources (a locker opening, an airlock); levels have no dead ends,
  multiple exits, under-floor routes; checkpoints consider both player and alien position; the alien learns to
  counter tools it has seen; the film's alien is on screen for about 3 of 117 minutes.
- **Alien: Rogue Incursion** (K49, K50) [DEV]: eyeless enemies hear but can't see, so noise drives encounters;
  xenomorphs perch and wait for the player's next move; "respect the Xenomorph"; not a horde shooter; animation
  layers keep blueprints reusable.
- **Subnautica** (K44, K45) [DEV]: no quest markers, a trail of breadcrumbs into the fog; distant silhouettes are
  ambiguous and most creatures are harmless; players who arrived with ocean phobias often overcame them after
  5–10 hours. Subnautica 2 makes leviathans invincible so tension never resolves into mastery (citing Alien:
  Isolation and SOMA), and plans ways to make creatures lose interest, such as feeders.
  - For ZIPTIDE (non-lethal): the signature creature can be undefeatable but avoidable, distractible and
    "fed"; stun is for small threats. This keeps fear without lethality.
- **Tales from the Galaxy's Edge** (K79) [DEV]: about 40 artists for about 18 months; ILM's Sim Stream compresses
  facial-capture and cloth data to run on Quest; animators add extra weight on top of mocap so aliens feel
  physical.
- **Walkabout** (K80): looping vignettes rather than interactive characters; a character who doesn't interact can
  still feel alive.
- **Thief VR** (K77) [DEV]: guards at eye level feel ominous at scale; hiding in rafters above patrols and holding
  still as guards pass are core tension beats; players read light, sound, patrols and overheard conversations.
- **Metro Awakening** (K14) [DEV]: players can peek and eavesdrop on enemy conversations; scattered small ammo
  pickups carry environmental stories about how they got there.
- **Half-Life: Alyx** (K31) [DEV]: gesture recognition (thumbs up, middle finger) was built but cut because it
  "didn't suit the story" and only worked on Index controllers; polish must not be critical path. Dirt under
  Alyx's nails; hands end at the wrist because hints of a wrist looked odd.

---

## 6. Companions (input for RILL)

**6.1 Titanfall 2 / BT-7274** (K16, K20, K21) [DEV]
- The buddy story was the one fixed element from the start. The player is stranded behind enemy lines, so BT is
  designed as reliable and safe.
- Early scripts made BT bossy; the team softened that.
- Players answered BT aloud when it asked if they were all right, so the team added quick attitude choices; the
  director says one-way communication rarely works in buddy or love stories.
- BT's voice arrived late, so an animator built the character through movement first (Kurosawa and western
  references).
- For RILL: give Cal a reflexive reply channel at RILL's check-ins (a two-option attitude pick, a nod gesture, or
  simply tapping RILL), and log the choice so follow-ups can reference it several crossings later.

**6.2 Moss / Quill** (K32–K35) [DEV]
- Eye contact with the reader; Quill waves or gestures, then waits for a response.
- Readable silhouettes (a waving hand breaks the body outline so it reads at distance).
- Opinions show thought: she signals "calm down" after too much waving, and high-fives herself if the player
  skips the high-five.
- Touch (high five, petting when hurt) is treated as the deepest communication.
- Hints come from pointing, because there is no UI hint system; this arose when she was "just standing there".
- Sign language was added because she can only squeak; it also helps deaf players.
- An ear reaction to the player's voice was cut because of animation pops.
- Moss's audio made Quill's world sound bigger from her scale, and recorded her injury heartbeat with a fetal
  doppler to provoke protectiveness (K83).
- For RILL (an orb with one lens): eye contact = lens tracks Cal's head on approach and before speaking; waiting =
  a hover-and-hold after asking; opinion = a small lens "squint" or recoil at reckless acts; hint = drifting
  toward and pointing the lens at the target after a delay instead of a marker. Tap/boop as touch. Pure
  animation and IK; low cost.

**6.3 The Last Guardian / Trico** (K36, K37) [PRESS analysis + DEV]
- Distance shows anxiety, closeness shows trust; early contact fails, trust grows through repeated contact.
- Coaxing that fades: early on Trico needs barrels to follow, later it stays close unprompted.
- Interdependence: each can do what the other can't.
- Petting calms and reconciles after a frenzy.
- For RILL [INF]: encode memory states (Dormant → Integrated) as default hover distance and how often RILL
  needs prompting; early RILL hangs back, later RILL waits by the door before Cal reaches it.

**6.4 Arizona Sunshine 2 / Buddy** (K9–K13) [DEV + PRESS]
- Developers call Buddy the soul of the sequel; Buddy gives the lone protagonist someone to talk to.
- Players pet him, tell him to sit, fetch and attack; previews show quick orders such as "nearest" or "fastest"
  target; Buddy fetches items from places the player can't reach.
- Reviewers report he is consistently helpful, but animations are "clunky at times"; a preview player began
  protecting him out of tactical and emotional concern.
- Small comedic affordances (pushing Buddy in a shopping cart, his tail wagging) are cited by the director.
- No public talk covers his AI or animation.
- For RILL: "fetch from where Cal can't reach" (a fuse behind a grate, a key in a vent) is a cheap, legible
  companion verb; one-button orders beat menus.

**6.5 Asgard's Wrath 2 followers** (K26) [DEV]: a "Synergy" system makes followers aware of what the player is
doing in combat; each follower unlocks puzzle or traversal verbs (making blocking stones vanish, summoning
steerable whirlwind blocks); followers transform into mounts; one is loyal and praising, the other transactional.

**6.6 Animal-companion lessons** (K38) [DEV]: some conflict and unpredictability make animals more endearing (a dog
too excited to hold still); never make them aggressive toward the player; central companions need far more
animation than background animals.

**6.7 Synthesis for RILL** [INF]
- Two-way channel (BT), non-verbal grammar (Quill), trust as distance (Trico), one physical utility verb (Buddy),
  awareness of the player's current action (AW2 Synergy).
- Restraint: Alyx's gesture system was cut as non-critical polish; Moss cut a reaction that popped. Ship only
  reactions that never glitch.

---

## 7. Sound and music (instrumental only)

**7.1 Ambience** (K7) [DEV-vendor]: Arkham Shadow baked most ambience into ambisonic (AmbiX) beds with reverb and
spatial cues pre-mixed; point emitters only for key visible objects; custom emitters cross-fade from 4-channel
ambisonic to directional as the player leaves them; consistent level under head movement; small mono or stereo
sounds for trinkets, lights, steam and electricity, because everything that moves must make a sound; low end
designed rich anyway for better headphones and Quest 3's speakers.
- For ZIPTIDE: one ambisonic bed per district zone (Toxic City canal, market, pump hall) plus about 10–20 point
  emitters for visible machines. Cheaper in voices than hundreds of emitters.

**7.2 Mixing for tension** (K48) [DEV]: room tone base plus texture loops; deliberately sparse ambience; capped
simultaneous assets; a separate one-shot per reload step so a half-finished reload still sounds right;
interaction-completion sounds placed in the world so players can walk to them; three combat priorities (weapon
feel, enemy voice, music); sidechains instead of combat states; mixing on headphones and Quest 3 speakers.

**7.3 Music must not leak AI state** (K47) [DEV]: Alien: Isolation scores what the player sees, not proximity;
dynamic layers keep the music from revealing position; alien sounds say attacking, searching or lost.
- For ZIPTIDE: the creature's own sounds carry its state; the score reacts to sightings and story beats.

**7.4 Diegetic vs non-diegetic** (K84) [DEV]: spatialized music reads as in the world, direct stereo reads as
outside; for non-diegetic score, fade gently and mix dry and warm so it feels inside the head; use stereo for
combat music so it doesn't compete with positional cues; a theme can move from stereo into an in-world radio the
player can switch off.
- For ZIPTIDE: the Scrapper's cockpit radio or a work-lamp speaker can carry the home theme diegetically; Cal can
  turn it off.

**7.5 Instrument identity** (K39) [PRESS quoting composer]: Outer Wilds gives each traveller an instrument; the
banjo carries the campfire "home" theme; the signalscope lets players track distant musical signals; tracks fade
into one another.
- For ZIPTIDE (no vocals): one solo instrument per district or per key NPC; a recurring "Scrapper" motif;
  a salvaged-radio "scanner" mechanic for finding distant music sources.

**7.6 Scale through instrument choice** (K83) [DEV]: Moss used small instruments (ukulele, dulcimer, harp,
accordion) for a small hero; binaural processing used selectively because accuracy can strip character.

**7.7 Adaptive layers** (K86) [DEV, Left 4 Dead 2]: drums signal presence, an instrument collage scales with
proximity or density, a synth figure answers player damage; many short loops recombine; simple musical meaning
reads better than complex.

**7.8 Object-based acoustic design on Quest 2** (K85) [STUDY-design, no user test]: a Unity + FMOD + Resonance
prototype used about 1,572 sound files across 8 environments; collision sounds used 35 files over four velocity
tiers. Useful as a size estimate for velocity-tiered impacts.

---

## 8. Production practice

- **Guided in-headset tours** (CM Games, K43) [DEV/PRESS]: a designer guides up to four colleagues through the build
  for under an hour (to limit sickness), about every two weeks, with voice chat and short clip capture; used for
  feedback, marketing angles and leadership reviews.
- **Fast bake loop** (K49): bake time is a measurable bottleneck; cutting it from hours to 30 minutes changes
  iteration.
- **Mix time** (K48): about 40% went to re-scripting when sounds play. Automated audio-trigger tests save mix time.
- **2D play mode** (K22): Sanzaru plays Asgard's Wrath 2 in 2D for fast iteration [DEV].
- **Post-launch scale** (K6): Camouflaj reports more than 10,000 code check-ins and about 2,000–3,000 bugs fixed
  after Arkham Shadow's launch [DEV].
- **Playtesting** (K90): Vertigo 2's solo developer ran about five months of recruited playtests and brought fresh
  testers near launch [DEV].
- **Session length**: Skydance balances progression around a reported 30–40 minute average VR session (K74);
  Boneworks expected 1–2 hour sessions (K55).
- **Accessibility testing** (K53): in person where possible; developers play with audio off to check subtitles.

---

## 9. Candidate recommendations for synthesis (evidence · implementation · Quest cost · risk · verification)

| # | Recommendation | Evidence | Implementation | Quest cost | Risk | Verification | ZIPTIDE systems |
|---|---|---|---|---|---|---|---|
| GT-1 | Adopt the Arkham Shadow lighting recipe | K1 [DEV] | Directional lightmaps + dominant-dir specular; per-character SH three-point via MPB; probe normalization; projected character shadows | Low–medium (shader math, one shadow map) | Custom URP shader maintenance across Unity updates | Before/after captures in canal interiors; GPU ms in RenderDoc / OVR Metrics | URP shaders, placed environment pieces, Cal hands, RILL |
| GT-2 | Hands stop at surfaces; never hide hands on grab | K57 [STUDY] vs K51 [DEV] | Physics or kinematic outer hand with tracked ghost when separation > X cm | Low (per-hand raycast/collider) | Slower grabs in combat | A/B, n≥8: grab time, ownership questions | XRI grab, climbing, machinery |
| GT-3 | Rotation gain for heavy machinery | K58 [STUDY] | Gain 0.75–0.85 on stiff valves/winches; 1.0 on light ones | Negligible | Untested on controllers | A/B "which is heavier" | Valves, gates, Scrapper winch |
| GT-4 | Audio-derived haptics, same-frame trigger | K25, K60 [DEV/DOC], K61 [STUDY] | Haptics Studio batch over machine SFX; one event fires both | Negligible | Overuse fatigue (K25) | Lint: every interaction has audio+haptic pair; timing log | Machinery, stun tool, zipline |
| GT-5 | Vehicle-fixed frame + horizon in transit | K63–K65 [STUDY] | Keep canopy/struts in view; stable horizon or landmark; no head-locked nose | None to low | Art clutter in view | SSQ/FMS on 8 testers, ride vs control | Scrapper flight, ziptide, skiff |
| GT-6 | Predictive collision bumpers, context speed | K70 [DEV] | Raycast-ahead avoidance forces; speed caps by volume | Low CPU | Feels "on rails" if strong | Crash counts; player rating | Scrapper, skiff, zipline end |
| GT-7 | RILL non-verbal grammar | K33–K36 [DEV/PRESS] | Lens look-at, wait-hover, squint, point-hint, tap response; distance by memory state | Low (IK + curves) | Repetition | Count hint success without markers | RILL states, follow-ups |
| GT-8 | Reply channel to RILL | K20, K21 [DEV] | Two attitude picks or tap/nod at check-ins; stored as flags | Low | Breaking dry tone | Reference rate in later follow-ups | Dialogue flags, follow-ups |
| GT-9 | One "fetch" utility verb for RILL | K9–K13 [DEV/PRESS] | RILL retrieves small items behind grates/vents | Medium (nav + anims) | Pathing failures | Automated fetch tests per placement | Salvage, puzzles |
| GT-10 | Ambisonic district beds + few emitters | K7 [DEV] | 1st-order AmbiX bed per zone, emitters for visible machines | Low voices | Bed doesn't track occluders | Voice count, blind listening test | Toxic City, Dry Cistern |
| GT-11 | Sparse mix, sidechain over states | K48 [DEV] | Duck ambience on loud events; cap concurrent sounds | Low | Too quiet | Loudness and voice-count capture | Audio mixer |
| GT-12 | Score reacts to sight, not proximity | K47 [DEV] | Music triggers from visibility/story, creature sounds carry state | None | Less "dynamic" feel | Testers can't locate creature from music | Signature creature |
| GT-13 | Avoidable, undefeatable signature creature | K45 [DEV], K47 | Distract/feed/hide verbs; stun only small threats | Design | Frustration | Death/fail counts, fear ratings | Non-lethal combat |
| GT-14 | "Seen before met" reveals with sound+motion | K22, K75, K82 | Far LOD silhouette + sound; motion cue, not static light | Low | Spoils surprise | Gaze heatmaps on reveal | First hour, creature |
| GT-15 | Short-lived set-piece mechanics; stacked level copies | K16, K19 [DEV] | Two copies + teleport for before/after | Double art for that space | Memory | Playtest; memory profile | Changed Scrapper, gates |
| GT-16 | Action-block lane in Forge | K17 [DEV] | 1-week greybox prototypes, kill or promote | None at runtime | Throwaway work | Ratio promoted; 5-min tests | Forge V2 |
| GT-17 | Generous grab radius on climb holds | K71, K31 | Remote grab on climb holds within ~1 m | Low | Over-assist | Failed grabs/min | Climbing, zipline mount |
| GT-18 | Fixed-grid satchel, fewer inputs | K72 [DEV] | Over-shoulder pull, grid slots, trigger only | Low | Small slot count | Time-to-retrieve | Inventory |
| GT-19 | Pool and stagger VFX | K87 [DEV] | Pre-instantiate, one activation per frame | Saves CPU | Memory | Frame-time spikes | Stun FX, sparks |
| GT-20 | In-headset guided tours | K43 [DEV] | Biweekly ≤1 h tour, ≤5 people, clips | None | Time cost | Notes and clips per tour | Terry + agents review |

---

## 10. Measured vs hypothesis, and contradictions

- Measured: K57 (hand visualization), K58 (knob gain), K61 (audio–tactile timing), K63–K66 (rest frames, nose,
  in-car cues), K82 (attention cues), K67 (driver vs passenger, abstract only).
- Developer testimony with numbers: K25 (700+ haptics), K48 (9/5 reverb presets, 40% mix time), K49 (30-minute
  bakes), K47 (70–80 animation sets), K74 (30–40 min sessions), K87 (>1 ms VFX instantiation), K17 (100–200
  action blocks), K72 (~400 PAX testers).
- Contradiction 1: tomato presence (K51, K52, K73) vs Canales disappearing-hand results (K57). The study used a
  simple sphere and short exposure; Owlchemy's claim is anecdotal. Default to visible hands and test.
- Contradiction 2: the original virtual-nose result (K62) vs the preregistered replication (K63). Trust the
  replication.
- Contradiction 3: "controlling the vehicle prevents sickness" (K69 anecdote) vs no driver/passenger difference
  (K67). Treat as unproven.
- Unverified claims: Red Matter 2 visual techniques in K28 are press observation, not developer statements; the
  72 fps Arkham figure in K4 is a press paraphrase.

---

## SOURCES

| ID | Title | Author / studio | Year | URL | Class | Read |
|---|---|---|---|---|---|---|
| K1 | GDC 2025: Strategies and Considerations for Designing Incredible MR/VR Experiences (Arkham Shadow section) | Meta (Darcey, Call / Camouflaj) | 2025 | https://developers.meta.com/vr/blog/gdc-2025-design-strategies-considerations-tips-mr-vr-horizon-os/ | DEV / FACT-DOC | Full |
| K2 | Design and Rendering Strategies for Blockbuster VR Games: Batman: Arkham Shadow | Call, Darcey (Camouflaj) | 2025 | https://gdcvault.com/play/1035431/Design-and-Rendering-Strategies-for | DEV | Abstract |
| K3 | Punching Across the Room in Batman: Arkham Shadow | Darcey, Johnsen (Camouflaj) | 2026 | https://gdcvault.com/play/1035681/Punching-Across-the-Room-in | DEV | Abstract |
| K4 | Batman: Arkham Shadow interview | Pocket Tactics | 2024 | https://www.pockettactics.com/batman-arkham-shadow-interview | PRESS | Full |
| K5 | Batman: Arkham Shadow interview: the secrets to becoming the Batman in VR | GamingBible (Payton) | 2024 | https://www.gamingbible.com/features/batman-arkham-shadow-interview-065455-20240702 | PRESS | Full |
| K6 | Where does Camouflaj go after Batman? | UploadVR (Payton) | 2025 | https://www.uploadvr.com/where-does-camouflaj-go-after-batman/ | PRESS | Full |
| K7 | Sound Lab: Batman VR soundscapes capturing Gotham's gritty essence | Keywords Studios | 2024–25 | https://www.keywordsstudios.com/en/case-studies/soundlab-batman-vr-soundscapes-capturing-gothams-gritty-essence | DEV (vendor) | Full |
| K8 | Batman: Arkham Shadow behind-the-scenes, page 3 | Road to VR (Payton) | 2024 | https://www.roadtovr.com/batman-arkham-shadow-behind-the-scenes-insights-artwork-from-camouflaj/3 | PRESS | Full |
| K9 | Buddy Is Love, Buddy Is Life: interview with Trevor Blom | Dread Central | 2023 | https://www.dreadcentral.com/interviews/471083/buddy-is-love-buddy-is-life-an-interview-with-arizona-sunshine-2-technical-director-trevor-blom/ | PRESS | Full |
| K10 | Arizona Sunshine 2's director on its undead potential | Screen Rant (Deurloo) | 2023 | https://screenrant.com/arizona-sunshine-2-interview/ | PRESS | Full |
| K11 | Arizona Sunshine 2: interview with Peter Deurloo | ActuGaming | 2023 | https://www.actugaming.net/arizona-sunshine-2-notre-interview-avec-peter-deurloo-game-director-chez-vertigo-games-583236/ | PRESS | Full (French) |
| K12 | Arizona Sunshine 2 review | Road to VR | 2023 | https://www.roadtovr.com/arizona-sunshine-2-review-quest-pc-vr-psvr-2/ | PRESS | Full |
| K13 | Arizona Sunshine 2: Buddy kills (preview) | UploadVR | 2023 | https://www.uploadvr.com/arizona-sunshine-2-buddy-kills/ | PRESS | Full |
| K14 | Metro Awakening: adapting the post-apocalyptic survival horror for PS VR2 | PlayStation Blog (de Ronde, Louwe) | 2024 | https://blog.playstation.com/2024/07/10/metro-awakening-adapting-the-post-apocalyptic-survival-horror-for-ps-vr2/ | DEV | Full |
| K15 | Metro Awakening interview: bringing the horrors of Metro to VR | GamingBolt (Louwe) | 2024 | https://gamingbolt.com/metro-awakening-interview-bringing-the-horrors-of-metro-to-vr | PRESS | Full |
| K16 | The making of Titanfall 2 | GamesRadar (Fukuda, Haggerty) | 2017 | https://www.gamesradar.com/the-making-of-titanfall-2-how-building-blocks-buddy-robots-and-half-life-led-to-one-of-the-freshest-fps-in-years/ | PRESS | Full |
| K17 | Understanding Titanfall 2's action-block level prototyping process | Game Developer (Zampella via Glixel) | 2016 | https://gamedeveloper.com/design/understanding-i-titanfall-2-i-s-action-block-level-prototyping-process | PRESS | Full |
| K18 | Titanfall 2 Effect and Cause developer commentary | PCGamesN | 2017 | https://www.pcgamesn.com/titanfall-2/titanfall-2-effect-and-cause-commentary | PRESS | Full |
| K19 | The idea for Titanfall 2's most iconic level predates the series | Game Developer (Keating via Waypoint) | 2017 | https://gamedeveloper.com/design/the-idea-for-i-titanfall-2-i-s-most-iconic-level-predates-the-series-itself | PRESS | Full |
| K20 | Titanfall 2 dev explains dialogue options | Wccftech (Fukuda) | 2016 | https://wccftech.com/titanfall-2-dev-opens-cross-play-explains-team-added-dialogue-options-single-player/ | PRESS | Full |
| K21 | Titanfall 2 director discusses the campaign and telling a buddy story | Shacknews (Fukuda) | 2016 | https://www.shacknews.com/article/96350/titanfall-2-director-discusses-the-campaign-and-telling-a-buddy-story | PRESS | Full |
| K22 | Asgard's Wrath 2: how Sanzaru plans to bring AAA to the Quest | Mixed (Kraemer) | 2023 | https://mixed-news.com/en/asgards-wrath-2-aaa-interview-matt-kraemer/ | PRESS | Full |
| K23 | Asgard's Wrath 2 is the VR Zelda I've been waiting for | Android Central (Kraemer) | 2023 | https://www.androidcentral.com/gaming/virtual-reality/asgards-wrath-2-quest-interview | PRESS | Full |
| K24 | How Asgard's Wrath 2 devs crammed an open world into a headset (forum quoting IGN) | IconEra / IGN (Doran, Kraemer) | 2024 | https://icon-era.com/threads/how-asgards-wrath-2-devs-crammed-an-entire-open-world-into-a-vr-headset-also-gdc-meta-quest-3-panel-tidbits.10765 | PRESS (secondhand) | Full |
| K25 | Asgard's Wrath 2: a deep dive into the haptic design journey | Meta (Bartlett, Chen / Sanzaru) | 2024 | https://developers.meta.com/vr/blog/asgards-wrath2-and-haptics-studio/ | DEV | Full |
| K26 | Developer Diary: Mortal Heroes & Warrior Followers in Asgard's Wrath 2 | Meta (Kyle) | 2023 | https://www.meta.com/blog/asgards-wrath-2-heroes-followers-dev-diary/ | DEV | Full |
| K27 | Futuristic Cold War VR comes alive in Vertical Robot's Red Matter | Epic (Delgado) | 2018 | https://www.unrealengine.com/en-US/developer-interviews/futuristic-cold-war-virtual-reality-comes-alive-in-vertical-robot-s-red-matter | DEV | Full |
| K28 | Red Matter 2 has no right to look this good on Quest 2 | Android Central | 2022 | https://www.androidcentral.com/gaming/virtual-reality/red-matter-2-first-impressions | PRESS | Full |
| K29 | This clever immersion hack makes VR feel more real (Inside XR Design: Red Matter 2) | Road to VR (Schaar quote) | 2023 | https://www.roadtovr.com/?p=114918 | PRESS + DEV | Full |
| K30 | Between nostalgia and novelty: the Half-Life interview | valvearchive (Walker, Kinley) | 2020 | https://www.valvearchive.com/archive/Half-Life/Half-Life%20Alyx/Press%20Coverage/Web/2020-03-23%20-%20Between%20Nostalgia%20and%20Novelty%20The%20Half%20Life%20Interview/int.txt | PRESS | Full |
| K31 | Half-Life: Alyx almost had enemies who reacted to gestures | Kotaku (Kerry Davis) | 2021 | https://kotaku.com/half-life-alyx-almost-had-enemies-who-reacted-when-you-1846941509 | PRESS | Full |
| K32 | Animating Quill: Creating an Emotional Experience | Rick Lico (Polyarc) | 2018 | https://gdcvault.com/play/1025414/Animating-Quill-Creating-an-Emotional | DEV | Abstract |
| K33 | Meet the mouse who uses sign language to give hints | GamesRadar (Lico) | 2017 | https://www.gamesradar.com/au/meet-the-adorable-video-game-mouse-who-uses-sign-language-to-give-players-hints | PRESS | Full |
| K34 | Interview with Moss animation director Rick Lico | VRroom archive | 2018 | https://archive.vrroom.studio/?p=17841 | PRESS | Full |
| K35 | Moss devs talk about bringing Quill to life (summary of PS Blog) | GameSpace (Lico) | 2018 | https://www.gamespace.com/all-articles/news/moss-devs-talk-about-bringing-quill-to-life/ | PRESS | Full |
| K36 | How The Last Guardian makes you care about a bird dog | Kotaku | 2017 | https://kotaku.com/how-the-last-guardian-makes-you-care-about-a-bird-dog-1791523562 | PRESS (analysis) | Full |
| K37 | Projection Trico interview | genDESIGN (Ueda, Tanaka) | ~2019 | https://www.gendesign.co.jp/qa_01/interview01en.html | DEV | Full |
| K38 | Pixel pets: how game developers bring animals to life | Game Developer | n.d. | https://gamedeveloper.com/design/pixel-pets-how-game-developers-bring-animals-to-life | PRESS quoting DEV | Full |
| K39 | Everything but lost: the musical legacy of Outer Wilds | Game Developer (Prahlow) | 2025 | https://www.gamedeveloper.com/audio/everything-but-lost-exploring-the-mesmerising-musical-legacy-of-outer-wilds | PRESS quoting DEV | Full |
| K40 | Into the Radius 2 makes gun cleaning more hands-on | Mixed | 2026 | https://mixed-news.com/en/into-the-radius-2-update-gun-cleaning-mimic-ambush/ | PRESS | Full |
| K41 | ITR Dev Diary #1 | CM Games | 2023 | https://cm.games/stories/itr-dev-diary-1 | DEV | Full |
| K42 | ITR Dev Diary #4 (guns) | CM Games | 2024 | https://cm.games/stories/itr-dev-diary-4 | DEV | Full |
| K43 | How CM Games made development more immersive with guided tours | WN Hub | 2024 | https://wnhub.io/news/programming/item-45359 | PRESS / DEV | Full |
| K44 | Terror in the Deep Sea of Subnautica | PlayStation Blog (Huston) | 2018 | https://blog.playstation.com/2018/11/20/terror-in-the-deep-sea-of-subnautica/ | DEV | Full |
| K45 | Subnautica 2 tries to be more like Alien: Isolation | GamesRadar (Gallegos) | 2025 | https://www.gamesradar.com/games/survival/subnautica-2-tries-to-be-more-like-alien-isolation-than-silent-hill-2-which-is-why-the-leviathans-are-invincible-now/ | PRESS | Full |
| K46 | The technology of fear: Alien: Isolation | TechRadar (Hope) | 2014 | https://techradar.com/news/gaming/the-technology-of-fear-how-alien-isolation-will-scare-you-back-to-the-1970s-1267946 | PRESS | Full |
| K47 | 18 things we learned about Alien: Isolation | MCV/Develop (Napper, Lindop, McKellan) | 2014 | https://mcvuk.com/development-news/18-things-we-learned-about-alien-isolation-last-night | PRESS | Full |
| K48 | Alien: Rogue Incursion VR game audio | A Sound Effect (Dang, Schumann) | 2025 | https://www.asoundeffect.com/alien-rogue-incursion-vr-game-audio/ | DEV | Full |
| K49 | Survios uses UE5 on VR title Alien: Rogue Incursion | Epic (Silkin) | 2025 | https://www.unrealengine.com/en-US/developer-interviews/survios-uses-ue5-on-vr-title-alien-rogue-incursion | DEV | Full |
| K50 | Alien: Rogue Incursion preview interview | Digital Trends (Jefferson, White) | 2024 | https://digitaltrends.com/gaming/alien-rogue-incursion-preview-interview | PRESS | Full |
| K51 | Tomato Presence | Owlchemy Labs | n.d. | https://owlchemylabs.com/tomatopresence | DEV | Full |
| K52 | Job Simulator and the magic of hand presence | Road to VR (Schwartz, Reimer) | 2016 | https://roadtovr.com/job-simulator-magic-hand-presence/ | PRESS | Full |
| K53 | Accessible VR game design tips from Owlchemy Labs | Unity blog | 2022 | https://unity.com/blog/games/accessible-vr-game-design-tips-from-owlchemy-labs | DEV | Full |
| K54 | Building VR for everyone: accessibility in Dimensional Double Shift | Owlchemy Labs | 2025 | https://owlchemylabs.com/blog//2025-vr-accessibility-dimensional-double-shift | DEV | Full |
| K55 | How Boneworks turns your body into its key mechanic | GamesBeat (Laatsch) | 2020 | https://gamesbeat.com/how-boneworks-turns-your-body-into-its-key-mechanic/ | PRESS | Full |
| K56 | Bonelab dev reveals how custom avatars drive gameplay | Road to VR (Laatsch) | 2022 | https://roadtovr.com/?p=171242 | PRESS | Full |
| K57 | Virtual Grasping Feedback and Virtual Hand Ownership | Canales, Normoyle, Sun, Ye, Di Luca, Jörg (ACM SAP) | 2019 | https://www.uni-bamberg.de/fileadmin/cg/publications/canales19/Canales19_paper.pdf | STUDY | Full |
| K58 | Turn-It-Up: Pseudo-haptic Resistance and Detection Thresholds for Knobs in VR | Feick, Zenner, Ariza, Tang, Biyikli, Krüger | 2023 | https://www.dfki.de/fileadmin/user_upload/import/13469_Turn_It_Up__Pseudo_haptic_Resistance_and_Detection_Thresholds_for_Knobs_in_Virtual_Reality.pdf | STUDY | Full |
| K59 | Haptics overview (design) | Meta | 2025 | https://developers.meta.com/vr/design/haptics-overview/ | FACT-DOC | Full |
| K60 | Unity: Haptics Studio get started | Meta | 2025 | https://developers.meta.com/horizon/documentation/unity/unity-haptics-studio-get-started/ | FACT-DOC | Full |
| K61 | Perceptual aspects of auditory-tactile asynchrony | Altinsoy (Ruhr-Univ. Bochum) | ~2003 | https://tu-dresden.de/ing/elektrotechnik/ias/aha/ressourcen/dateien/professur/publikationen/Altinsoy2003_-_Perceptual_aspects_of_auditory-tactile_asynchrony.pdf | STUDY | Full |
| K62 | Virtual nose may reduce simulator sickness | Purdue (Whittinghill et al.) | 2015 | https://www.purdue.edu/newsroom/releases/2015/Q1/virtual-nose-may-reduce-simulator-sickness-in-video-games.html | STUDY (press release) | Full |
| K63 | Preregistered test of whether a virtual nose reduces cybersickness | Yip, Ng, Lau, Saunders (CRPI) | 2024 | https://pmc.ncbi.nlm.nih.gov/articles/PMC11522211 | STUDY | Full |
| K64 | VRCockpit: mitigating simulator sickness with egocentric 2D view frames | Chen, Shi, Monteiro, Baghaei, Liang | 2022 | https://ar5iv.arxiv.org/html/2205.07041 | STUDY | Full |
| K65 | Visually induced motion sickness on the horizon | Hemmerich, Keshavarz, Hecht (Frontiers VR) | 2020 | https://www.frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2020.582095/pdf | STUDY | Full |
| K66 | The way of water: interaction elements in in-car VR | Jeon et al. (Virtual Reality) | 2024 | https://link.springer.com/article/10.1007/s10055-024-01001-3 | STUDY | Full |
| K67 | Cybersickness in VR HMDs: sex differences and vehicle control | Curry, Li, Peterson, Stoffregen (IJHCI) | 2020 | https://experts.umn.edu/en/publications/cybersickness-in-virtual-reality-head-mounted-displays-examining-/ | STUDY | Abstract |
| K68 | Hands-on: VTOL VR (with developer interview) | Road to VR (Encarnacion) | 2017 | https://roadtovr.com/vtol-vr-hands-on-developer-interview-paolo-encarnacion/ | PRESS + DEV | Full |
| K69 | VR spotlight interview: Christopher Stockman, Bit Planet Games | UploadVR | 2025 | https://www.uploadvr.com/vr-spotlight-interview-christopher-stockman-bit-planet-games/ | PRESS / DEV | Full |
| K70 | How Marvel's Iron Man VR nails flying | PlayStation Blog (Camouflaj) | 2019 | https://blog.playstation.com/2019/07/18/how-marvels-iron-man-vr-nails-flying/ | DEV | Full |
| K71 | Inside VR Design: Stormland, page 2 | Road to VR | 2019 | https://www.roadtovr.com/inside-vr-design-stormland-weapons-locomotion-open-world-analysis/2/?amp=1 | PRESS (analysis) | Full |
| K72 | Finding the magic in VR-centric design: backpack inventory | Joel Green (The Gallery) | 2018 | https://www.gamedeveloper.com/design/finding-the-magic-in-vr-centric-design-backpack-inventory | DEV | Full |
| K73 | Immersive design interview with Sam Gage (nDreams) | Meta | n.d. | https://developers.meta.com/vr/blog/immersive-design-interview-with-sam-gage-principal-technical-designer-at-ndreams-/ | DEV | Full |
| K74 | Behemoth interview: inspirations, story, development | Gameranx (Murphy) | 2024 | https://gameranx.com/features/id/507031/article/behemoth-interview-inspirations-story-development-update-more/ | PRESS | Full |
| K75 | Skydance's Behemoth hands-on report | PlayStation Blog | 2024 | https://blog.playstation.com/2024/06/04/skydances-behemoth-hands-on-report/ | PRESS | Full |
| K76 | Skydance's Behemoth will make you duel with giants in VR | GamesBeat (Murphy) | 2024 | https://gamesbeat.com/skydances-behemoth-will-make-you-duel-with-giants-in-vr/ | PRESS | Full |
| K77 | Thief VR: Legacy of Shadow interview | Meta (Harding / Maze Theory) | 2025 | https://www.meta.com/en-gb/blog/thief-vr-legacy-of-shadow-interview/ | DEV | Full |
| K78 | Making Assassin's Creed Nexus VR comfortable and accessible | Palmieri (Ubisoft) | 2024 | https://schedule.gdconf.com/session/making-assassins-creed-nexus-vr-comfortable-and-accessible/900311 | DEV | Abstract |
| K79 | Living on the Edge (Tales from the Galaxy's Edge) | CGW (Koperwas / ILMxLAB) | 2021 | https://www.cgw.com/Publications/CGW/2021/April-May-June-2021/Living-on-the-Edge.aspx | PRESS quoting DEV | Full |
| K80 | Theme park to themed golf: interview with Don Carson | Meta | 2023 | https://developers.meta.com/vr/blog/walkabout-mini-golf-don-carson-interview-20000-leagues/ | DEV | Full |
| K81 | How Hubris combines movement and fidelity | Game Developer (Agemans) | 2022 | https://gamedeveloper.com/design/how-vr-title-hubris-combines-movement-and-fidelity-in-pursuit-of-total-immersion | PRESS quoting DEV | Full |
| K82 | Guiding the viewer in cinematic VR by diegetic cues | Rothe, Hußmann (LMU) | 2018 | https://www.medien.ifi.lmu.de/pubdb/publications/pub/rothe2018AVRdiegeticguiding/rothe2018AVRdiegeticguiding.pdf | STUDY | Full |
| K83 | Using VR audio to bring scale to Moss | Game Developer (Hodde, Graves) | 2018 | https://gamedeveloper.com/audio/using-vr-audio-to-bring-a-sense-of-scale-to-pint-sized-puzzler-i-moss-i- | PRESS quoting DEV | Full |
| K84 | Composing video game music for VR: diegetic versus non-diegetic | Winifred Phillips | 2018 | https://www.gamedeveloper.com/audio/composing-video-game-music-for-virtual-reality-diegetic-versus-non-diegetic | DEV | Full |
| K85 | Creating audio object-focused acoustic environments for room-scale VR | Popp, Murphy (Applied Sciences) | 2022 | https://mdpi.com/2076-3417/12/14/7306 | STUDY (design) | Partly (first 100k chars) |
| K86 | Interview with Valve's Mike Morasky | Audio Gang | 2011 | https://www.audiogang.org/interview-with-valves-mike-morasky/ | DEV | Full |
| K87 | Developer perspective: optimizing performance for fast-paced interactions on Quest | Meta (Coinflip Studios) | 2019 | https://developers.meta.com/horizon/blog/developer-perspective-optimizing-performance-for-fast-paced-interactions-on-quest/ | DEV | Full |
| K88 | Optimizing for success: developing for Meta Quest 3 (GDC) | Meta | 2024 | https://developers.meta.com/vr/blog/optimizing-for-success-meta-quest-3-gdc/ | FACT-DOC | Full |
| K89 | Configure shader optimizations for Meta Quest (Unity 6.5 manual) | Unity | 2026 | https://docs.unity.com/en-us/engine/6000.5/manual/xr/configuring-project-for/meta-quest-develop/graphics-optimization | FACT-DOC | Full |
| K90 | Vertigo 2 interview | UploadVR (Zulubo) | 2023 | https://www.uploadvr.com/vertigo-2-interview/ | PRESS | Full |

Core sources (strongest, use first): K1, K7, K16, K20, K25, K29, K33–K36, K47, K48, K57, K58, K61, K63–K65, K70,
K72, K80, K82, K84. Thin or secondhand (cite with care): K24, K28, K38, K67, K78, K90.
