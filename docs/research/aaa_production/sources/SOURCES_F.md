# SOURCES_F — Research 7: VR Game Feel

Prefix **F**. Pages were opened with a fetch tool on 2026-12-29 unless marked "search-confirmed" or
"abstract only". PR #131 sources reused by ID and not re-listed: E11 (Road to VR, Robin Walker on Alyx design and ammo placement), E12 (Engadget, How Valve brought
Half-Life to VR), E13 (Road to VR, Half-Life: Alyx details), O3 (Game Informer, Valve on arms in VR),
E59 (Meta, Locomotion comfort and usability), E60 (Meta, Locomotion best practices).

Classes: [FACT-DOC] official documentation · [DEV] developer testimony · [STUDY] academic/measured ·
[PRESS] journalism/analysis.

---

## Weight and resistance illusions (academic)

**F1. Samad et al. (PDF hosted by Meta Research), "Pseudo-Haptic Weight: Changing the Perceived Weight of Virtual Objects By Manipulating Control-Display Ratio," CHI 2019 [STUDY]**
URL: https://research.facebook.com/file/208988017925238/Pseudo-Haptic-Weight-Changing-the-Perceived-Weight-of-Virtual-Objects-By-Manipulating-Control-Display-Ratio.pdf
- C/D ratios 0.7–1.3 tested while lifting a real 185 g cube (Exp. 1 n=8, 2AFC; Exp. 2 n=14, method of
  adjustment). Ratios below 1 feel heavier. Effect about ±5 g across the range, discriminable; model
  weights proprioception 0.82 and vision 0.18. No "unnoticeable" range established.

**F2. Rietzler et al. (Ulm University), "Breaking the Tracking: Enabling Weight Perception using Perceivable Tracking Offsets," CHI 2018 [STUDY]**
URL: https://www.uni-ulm.de/fileadmin/website_uni_ulm/iui.inst.100/institut/mitarbeiterbereiche/rietzler/Breaking_the_Tracking.pdf
- Displayed hand lags the tracked hand by a spring-like offset proportional to virtual weight, with an
  inertia term. Study 1 (n=10): offsets up to ~20–24 cm rated good, ~35–42 cm accepted. Study 2 (n=18):
  higher presence, immersion, enjoyment and felt weight than no simulation; 12/18 preferred it. 2AFC: 75%
  detection at 2.5 cm difference (8 cm base) and 3.6 cm (20 cm base). 4 cm ≈ 0.5 kg, 28 cm ≈ 3.5 kg
  (median guesses). Recommends < ~24 cm for longer interactions, relative not absolute weights, and
  "too heavy" as a natural limit.

**F3. Rietzler, Geiselhart, Frommel & Rukzio, "Conveying the Perception of Kinesthetic Feedback in Virtual Reality using State-of-the-Art Hardware," CHI 2018 [STUDY]**
URL: https://www.uni-ulm.de/fileadmin/website_uni_ulm/iui.inst.100/institut/mitarbeiterbereiche/rietzler/ConveyingThePerception.pdf
- Rift CV1 + Touch. Hand offset against resistance (pseudo-haptics) vs vibration vs both vs clipping.
  Offsets alone raised immersion and enjoyment; vibration alone did not; offset + vibration (frequency
  rising with offset) was strongest and best for telling resistance levels apart. Clipping was widely
  disliked. Vibration settings used: 200 Hz for 50 ms per collision (Study I), 150 Hz constant while
  touching (Study II). n=12 and n=20.

## Hands and grasping (academic)

**F4. Prachyabrued & Borst, "Design and Evaluation of Visual Interpenetration Cues in Virtual Grasping," IEEE TVCG 22(6), 2016 [STUDY]**
URL: https://vrlab.cmix.louisiana.edu/wp-content/uploads/2025/04/Prachyabrued_Borst_GraspCues_TVCG.pdf
- Eight cues, n=30. Two-hand (ghost) visual performed consistently well; the constrained outer hand
  performed worst; colour cues on the object or fingers were most preferred. No single cue matched the
  inner hand's performance while also beating the outer hand on preference.

**F5. Canales, Normoyle, Sun, Ye, Di Luca & Jörg, "Virtual Grasping Feedback and Virtual Hand Ownership," ACM SAP 2019 [STUDY]**
URL: https://www.uni-bamberg.de/fileadmin/cg/publications/canales19/Canales19_paper.pdf
- n=23, eight conditions. Tracked (penetrating) hands performed better; outer (non-penetrating) hands
  were preferred and trended toward higher ownership; a disappearing hand was worst for ownership and
  least preferred; two-hand ghost sat between.

## Meta and Unity documentation

**F6. Meta, "Haptics design guidelines" (Unity) [FACT-DOC]**
URL: https://developers.meta.com/vr/documentation/unity/unity-haptics-design-guidelines/
- Quest 2: narrowband LRA, single frequency. Quest Pro, Quest 3 and **Quest 3S: wideband VCMs** with
  frequency and amplitude control; Quest 3/3S slightly lower intensity than Quest Pro. Avoid overuse and
  long overlapping effects; build in pauses; sync with audio and visuals as one event; softer sounds,
  softer haptics; make intensity adjustable; keep patterns consistent. No numeric values.

**F7. Meta, "Haptics technology" (design) [FACT-DOC]**
URL: https://developers.meta.com/vr/design/haptics-technology/
- Touch (LRA, fixed resonant frequency), Touch Pro and Touch Plus (wideband VCM, "slightly lower output
  intensity" for Touch Plus). VCMs operate "up to 500 Hz". No amplitude or latency figures.

**F8. Meta, "Unity haptics APIs" (OVRInput) [FACT-DOC]**
URL: https://developers.meta.com/vr/documentation/unity/unity-haptics-apis/
- `SetControllerVibration` amplitude 0–1, stops 2 s after the last call; parametric haptics (amplitude
  and frequency points, transients) on Quest 2 and later; PCM and amplitude-envelope APIs; system
  patterns (Success, Warning, Error, Hover, Press, Select, Deselect, Grab, Release).

**F9. Meta, "Unity Haptics SDK" [FACT-DOC]**
URL: https://developers.meta.com/vr/documentation/unity/unity-haptics-sdk/
- `.haptic` clips from Meta Haptics Studio played by `HapticClipPlayer`; Touch Pro and Touch Plus get
  high-fidelity PCM haptics; Quest 2 plays reduced fidelity (no frequency change); the SDK adapts per
  controller; no audio playback API.

**F10. Unity, "XR Grab Interactable" (XR Interaction Toolkit 3.2 manual) [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.xr.interaction.toolkit@3.2/manual/xr-grab-interactable.html
- Movement types: Velocity Tracking (collides; "can appear to lag behind"), Kinematic (FixedUpdate,
  passes through non-Rigidbody colliders), Instantaneous (every frame, lowest latency, passes through
  colliders). Smooth/Tighten position and rotation; Attach Ease In Time; Throw On Detach with Throw
  Smoothing Duration (up to 20 frames; example 0.25 s), smoothing curve, velocity scales; Predicted
  Visuals Transform; velocity limits.

**F11. Meta, "Hands" (design guidelines) [FACT-DOC]**
URL: https://developers.meta.com/horizon/design/hands/
- Give immediate visual and audio confirmation on pick-up; hand posing, grab surfaces, snap, throw as
  Interaction SDK features; neutral posture, elbows near hips, frequent elements close to the body.

**F12. Meta Horizon blog, "Be Generous: VR Design Tips to Reduce Player Frustration" [DEV]**
URL: https://developers.meta.com/vr/blog/be-generous-vr-design-tips-to-reduce-player-frustration/
- Grab tolerances beyond contact (e.g. a hip tool grabbable with the arm down), stickiness toward the
  current target, intent weighting, a worked fire-and-reload tolerance sequence, tighter volumes when a
  laser is visible, reduced weight on dangerous controls, optional precision, "don't go overboard"
  (floaty/mushy), multiple modes for limited mobility. No numbers.

## Shipped-game testimony and analysis

**F13. Road to VR, "VR Design Unpacked: The Incredible Details of 'Half-Life: Alyx'" (Inside XR Design) [PRESS]**
URL: https://www.roadtovr.com/these-details-make-half-life-alyx-unlike-any-other-vr-game-inside-xr-design/
- Gravity gloves: highlight → trigger lock-on → pull gesture; lock-on holds the target; each stage has
  its own sound; flight path adjusts to the hand without snapping. Inertia sway on heavy objects is
  ignored in the throw calculation. Magazine shows ammo by lights. (Same series as PR #131's E13; this is
  the canonical URL, page 1.)

**F14. Game Developer, "How classical game mechanics and physics converge in VR hit Boneworks" [DEV]**
URL: https://gamedeveloper.com/design/how-classical-game-mechanics-and-physics-converge-in-vr-hit-i-boneworks-i-
- Every object has real mass; the player body weighs 82 kg; physics approach "takes more code and more
  time"; puzzles that feel like exploits are working.

**F15. UploadVR, "Boneworks' body is the next step for VR game mechanics" [DEV via PRESS]**
URL: https://uploadvr.com/boneworks-body-vr-game-mechanic
- Heavy items must be acted out as heavy; Laatsch: "Eventually playing just gets way too tiring for long
  sessions."

**F16. UploadVR, "Half-Life: Alyx vs Boneworks physics" [DEV via PRESS]**
URL: https://uploadvr.com/half-life-alyx-boneworks-physics/
- Alyx needs two hands for heavy crates and barrels; Valve's Jason Mitchell: force feedback is the key
  limitation, so Valve chose not to emphasise melee-style interaction.

**F17. Unreal Engine tech blog, "Skydance Interactive shows how it injected VR physicality and melee combat in The Walking Dead: Saints & Sinners" [DEV]**
URL: https://www.unrealengine.com/tech-blog/skydance-interactive-shows-how-it-injected-vr-physicality-and-melee-combat-in-the-walking-dead-saints-sinners
- PID-driven physical hands with controller strength scaled by the held object's moment of inertia;
  some masses (guns) deliberately altered: "Player experiences always trump 'realism.'" Grip points and
  splines; hand distance trades heft for control; stab resistance via insertion/withdrawal curves;
  "visual haptics" when real force is impossible. No numbers.

**F18. Game Developer, "How The Climb helped Crytek get a firm handhold on VR" [DEV]**
URL: https://gamedeveloper.com/design/how-i-the-climb-i-helped-crytek-get-a-firm-handhold-on-vr
- Trigger closes the hand ("look at where you want to go and then you pull the trigger"); bare floating
  hands felt odd, wrists and gauntlets fixed it; disembodied hands over full-body IK; reach can exceed
  human limits without breaking immersion.

**F19. Road to VR, "'Lone Echo' Developer Shows Impressive Procedural Hand-posing System for VR" (Jake Copenhaver, GDC talk) [DEV via PRESS]**
URL: https://roadtovr.com/lone-echo-developer-shows-impressive-procedural-hand-posing-system-vr/
- Only the gun grip is hand-authored; all other hand poses are procedural for any surface; grabbing a
  surface locks the head 1:1 to the hand so pulling moves the player. GDC talk "It's All in the Hands"
  (gdcvault.com/play/1024240) is search-confirmed only.

**F20. Road to VR, "VR Design Unpacked: How These Clever Tools in 'Red Matter 2' Boost Immersion" [PRESS, with director quote]**
URL: https://roadtovr.com/these-clever-tools-make-vr-way-more-immersive-inside-xr-design/
- The grabber tool is modelled on the player's real controller so pose and weight match; a mechanical
  pivot explains missing weight; stored tools cannot be dropped or lost; rotating grabber makes wheels
  easier; Norman Schaar: "the best UI is no UI at all."

**F21. Road to VR, "VR Design Unpacked: The Best Shotguns in VR (and what makes them feel great)" [PRESS]**
URL: https://roadtovr.com/inside-xr-design-best-shotguns-in-vr-what-makes-them-great-feedback/
- Arizona Sunshine 2's shotgun: two-hand pump; forgiving slide-in shell loading; non-realistic but
  feeling-right pump sounds; haptics on the hand doing the action; shell ejects where it can be seen;
  target reactions must match the gun's power. Suggests full/nearly-full audio cues.

**F22. MCV/Develop, "Vertigo talks VR's arcade heritage, reinventing the reload and not asking too much of players" (Trevor Blom, 2016) [DEV]**
URL: https://www.mcvuk.com/business-news/publishing/vertigo-talks-vrs-arcade-heritage-reinventing-the-reload-and-not-asking-too-much-of-players/
- Fully manual reload had "a few too many interactions"; final: button eject, collide-to-load, later a
  chest ammo belt; aiming pointer added because some players "couldn't hit anything"; interaction radii
  and cooldowns were the main tuning; stable 90 fps required.

**F23. Road to VR, "'Batman: Arkham Shadow' Behind-the-scenes — Insights & Artwork from Camouflaj" [DEV]**
URL: https://www.roadtovr.com/batman-arkham-shadow-behind-the-scenes-insights-artwork-from-camouflaj/
- Ryan Darcey: smooth stick movement for close exploration, the grapple for long-distance travel; locomotion
  "one of the hardest problems"; boss attacks kept in front of the player; Batclaw "yoink" satisfaction.
  (Same page as SOURCES_A A21.)

**F24. GDC 2026 schedule, "Punching Across the Room in Batman: Arkham Shadow" (Ryan Darcey, Troy Johnsen) [DEV, abstract only]**
URL: https://schedule.gdconf.com/session/punching-across-the-room-in-batman-arkham-shadow/914380
- Abstract: translating freeflow combat to VR; adapting locomotion and gadgets (grapple, batarang,
  explosive gel). Talk content not read.

**F25. Charlie Deck, "Why throwing in VR sucks (and how to make it better)," Game Developer blog [DEV]**
URL: https://www.gamedeveloper.com/design/why-throwing-in-vr-sucks-and-how-to-make-it-better
- Measure velocity at the controller's centre of mass; a moving average feels "underwater", peak
  velocity misaims; linear regression over the last few frames (debug shows four) worked best; release
  when trigger pressure drops ~20% below its held peak.

**F26. Cmentowski, Krekhov & Krüger, "'I Packed My Bag and in It I Put...': A Taxonomy of Inventory Systems for Virtual Reality Games" (2021, arXiv/IEEE) [STUDY]**
URL: https://arxiv.org/pdf/2107.08434
- 12 developer interviews, 18 games analysed. Body-attached inventories risk fatigue and are hard to see;
  one developer: "A belt seems awkward, backpacks seem to stop the game, wrist-based seems the best so
  far." All interviewed developers rejected 2D inventories as immersion-breaking.

## Comfort for vehicles and ziplines

**F27. IEEE Spectrum, "Dynamic Field of View Restriction Makes Virtual Reality Less Barfy" (reporting Fernandes & Feiner, IEEE 3DUI 2016) [PRESS reporting STUDY]**
URL: https://spectrum.ieee.org/dynamic-field-of-view-restriction-makes-virtual-reality-less-barfy
- Subtle dynamic FOV restriction during motion; participants stayed longer and were more comfortable;
  most did not notice it (11 of 15 in the restrictor condition gave the lowest awareness rating).
  Exact restriction amounts not given in the article.

**F28. Zekun Cao, "The effect of rest frames on simulator sickness reduction," Duke University MS thesis (2017) [STUDY, abstract only]**
URL: https://dukespace.lib.duke.edu/items/aaf1a690-b387-4cc8-bcc8-997da539020a
- A transparent cockpit with a black net as a rest frame reduced discomfort and sped acclimation without
  lowering presence (abstract; sample size not shown).

## Multisensory timing and juice

**F29. "Detection Threshold of Audio-Haptic Asynchrony in a Driving Context" (arXiv 2307.05451, 2023) [STUDY]**
URL: https://arxiv.org/html/2307.05451v1
- n=13: thresholds 87.7 ms (audio first) and 123.4 ms (haptic first); ~20% noticed ~50 ms (audio first)
  and ~65 ms (haptic first). Cites Silva et al. (2013): undetected up to 92 ms audio-first, 110 ms
  audio-after. Driving context, not VR.

**F30. Hicks, Dickinson, Holopainen & Gerling, "Good Game Feel: An Empirically Grounded Framework for Juicy Design," DiGRA 2018 [STUDY, abstract only]**
URL: https://dl.digra.org/index.php/dl/article/view/936
- Framework from a survey of 17 developers; defines juiciness as large amounts of audiovisual feedback
  contributing to positive experience. Framework details not read.

**F31. Kao, Ballou, Gerling, Breitsohl & Deterding, "How does juicy game feedback motivate? Testing curiosity, competence, and effectance," CHI 2024 [STUDY]**
URL: https://spiral.imperial.ac.uk/entities/publication/253c32f5-d124-4a23-88b5-9aaaf114608d
- Pre-registered, n=1,699, action RPG. Success-dependent feedback enhanced all measured motives;
  amplification alone unexpectedly reduced effectance, competence and curiosity; curiosity best predicted
  enjoyment and playtime.

## Considered and not used
- IFIP 2019 paper on replicating shape, weight and recoil in VR shooting controllers: page blocked by bot
  protection; not cited.
- Lécuyer's pseudo-haptics survey (Presence 2009): only a keynote abstract loaded; not cited.
- Meta Haptics Studio / HapticClipPlayer reference pages: not opened beyond F9.
