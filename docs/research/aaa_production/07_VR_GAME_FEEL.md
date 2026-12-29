# 07 · VR game feel on Quest 3S

**Research 7 of the Pilot 61 pack.** What makes grabbing, weight, resistance, haptics, hands, weapons,
climbing, vehicles, physical controls, inventory and rewards feel expensive in VR, with tuning ranges
only where a source gives them and a test method everywhere else.

**Labels.** [FACT-DOC] official docs · [DEV] developer testimony · [STUDY] academic or measured ·
[PRESS] journalism · [INF] inference · [REC] recommendation. Sources: `sources/SOURCES_F.md`
(F-numbers) and PR #131's `living_world/SOURCES.md` (E/O-numbers). **Nothing here was measured on a
Quest 3S.** Study numbers come from other headsets (Rift CV1, Vive) and must be re-checked on Touch Plus
controllers.

**What already exists in the repo (aligned, not repeated).**
- `docs/design/HAPTIC_COVERAGE.md`: laws (owner owns its pulse, haptics never decide gameplay, pulse the
  hand that did the work, bounded continuous feedback), the verb inventory, P0/P1/P2 order. Only the
  wrist scanner has explicit tuned haptics (charge up to 0.6 amplitude in 0.03 s impulses; pulse 0.9 for
  0.12 s on both hands).
- `docs/design/WEAPON_FEEL_AND_ARSENAL.md`: no ADS, weapon smoothing, two-hand accuracy, 4-layer audio,
  shaped haptic envelope, gravity-glove ritual, smoothed throw velocity (3–5 frames, ×1.3–1.6), hitstop
  2–4 frames, no screen shake. **These numbers are unsourced in that doc**; §3 marks which need a test.
- `docs/design/COMFORT_AND_ACCESSIBILITY.md`: Cozy/Standard/Bold presets; zipline cap 5.5 / 8 / 8 m/s;
  vignette 1.0 / 0.6 / 0.15; haptic intensity 0 / 0.5 / 1.0; every motion source reports to
  `ComfortVignette`.
- `docs/design/CONTROL_SCHEME.md`: belt holsters (`BeltRig` + `HolsterSocketInteractor`), quick-swap on
  B, ping on left trigger.
- Code: `ZiplineCore` (kick 2 m/s, cap 8 m/s, gravity along cable, drag 0.15/s, always arrives),
  `ClimbCore` (rig moves by −hand delta, two-hand handoff with no jump, comfort-clamped fling),
  `BeltRig` (hips ±0.30 m, centre 0.09 m forward, hip height −0.65 m from the head).
- `FIRST_HOUR_DIRECTORS_CUT.md` §2.3: the artifact halves pull at ~20 cm, snap with strong haptics and
  seat with a deep clunk.

Rules carried in: non-lethal, all-ages; the freedom contract (no feel system ever moves the camera or
takes input); comfort presets apply to every new motion.

---

## 1. Evidence by topic

### 1.1 Grabbing

| Finding | Evidence |
|---|---|
| XRI 3.2 grab movement types trade latency for collision: **Instantaneous** follows every frame (lowest latency, passes through colliders), **Kinematic** moves in FixedUpdate (passes through non-Rigidbody colliders), **Velocity Tracking** collides but "can appear to lag behind" | F10 [FACT-DOC] |
| XRI offers Smooth/Tighten position and rotation, Attach Ease In Time, Predicted Visuals Transform and velocity limits | F10 [FACT-DOC] |
| Meta: confirm every pick-up immediately with visual and audio cues; hand posing, grab surfaces, snap and throw are Interaction SDK features | F11 [FACT-DOC] |
| Lone Echo hand-authored only the gun grip; every other pose is procedural so the hand conforms to any surface | F19 [DEV] |
| The Climb mapped the trigger to closing the hand: "look at where you want to go and then you pull the trigger" | F18 [DEV] |
| Be generous: accept grabs beyond the contact point, add stickiness to the current target, weight likely intent; but too much tolerance feels "floaty or mushy" | F12 [DEV] |
| Alyx's gravity gloves: highlight → trigger lock-on (the lock holds even if the hand drifts) → pull gesture; each stage has its own sound; the object's path adjusts to the hand rather than snapping | F13 [PRESS]; E12 [DEV] |

**[INF]** Snap grabs (Instantaneous or Kinematic, authored attach point) feel crisp and cheap; physics
grabs (Velocity Tracking) feel weighty but lag and can jitter. Most shipped premium games mix them by
object class rather than picking one.

### 1.2 Hands: presence, ghost hands, hands through walls

| Finding | Evidence |
|---|---|
| Tracked hands that pass into objects give the best grasp **performance**; hands held outside the object are **preferred** and trend toward higher ownership; a hand that disappears on grasp is worst (n=23) | F5 [STUDY] |
| A two-hand "ghost" (outer hand plus faint inner hand) performed consistently well; the constrained outer hand alone performed worst; colour cues were most preferred (n=30) | F4 [STUDY] |
| Clipping through immovable objects was widely disliked; a hand that stops at the surface (offset) was wanted instead | F3 [STUDY] |
| Valve dropped visible arms; invisible arms used only for physics; players "edit out" missing arms | O3 [DEV] |
| Bare floating hands felt odd in The Climb; adding wrists and gauntlets fixed it | F18 [DEV] |
| Red Matter 2 gives the player a tool shaped like the real controller, so pose and weight match and a mechanical pivot explains missing weight | F20 [PRESS] |
| Skydance calls it "visual haptics": hands that visibly stop on surfaces and react to weight make players accept positions that differ from their real hands | F17 [DEV] |

**[INF]** The evidence converges: **the visible hand should stop at surfaces** (preferred, better
ownership), with a faint ghost of the real hand shown only when the gap grows large (keeps performance).

### 1.3 Weight and inertia

| Finding | Evidence |
|---|---|
| A displayed hand that lags the real hand by a spring-like offset makes objects feel heavier; offsets up to ~20–24 cm rated good, ~35–42 cm accepted for short use; presence, immersion and enjoyment rose; 12 of 18 preferred it | F2 [STUDY] |
| Players detect offset differences of 2.5 cm (8 cm base) and 3.6 cm (20 cm base) at 75% | F2 [STUDY] |
| C/D ratios 0.7–1.3 shift perceived weight by about ±5 g on a 185 g object; vision weighs ~0.18 against proprioception ~0.82, so the effect is small but real | F1 [STUDY] |
| Design for **relative** weight (sword vs stick), not absolute; use "too heavy" as a natural limit | F2 [STUDY] |
| Skydance scales hand-controller strength by the held object's moment of inertia, and deliberately alters some masses (guns) for control: "Player experiences always trump 'realism'" | F17 [DEV] |
| Alyx applies inertia sway to heavy objects but **ignores it in the throw calculation**, so throws stay accurate | F13 [PRESS] |
| Alyx needs two hands for heavy crates; Valve avoided melee because force feedback is missing | F16 [DEV] |
| Boneworks gives every object real mass (player 82 kg); its cost is code, time and player fatigue in long sessions | F14, F15 [DEV] |

### 1.4 Resistance illusions (levers, valves, doors)

| Finding | Evidence |
|---|---|
| Hand offset against resistance alone raised immersion and enjoyment; vibration alone did not; **offset + vibration with frequency rising as the offset grows** was strongest and best for telling resistance levels apart | F3 [STUDY] |
| Rietzler's settings (Rift CV1 Touch): 200 Hz, 50 ms per collision; 150 Hz constant while touching | F3 [STUDY] |
| Offsets on static objects can grow without limit; plan an escape (e.g. switch to clipping, or release) when they get too large | F3 [STUDY] |
| Treat resistance as a mechanic: two hands to move something, hidden switches found by feel | F3 [STUDY] |
| Skydance's stab uses separate insertion and withdrawal curves along a constrained axis | F17 [DEV] |
| Red Matter 2's rotating grabber makes turning wheels easier than two real hands would | F20 [PRESS] |

### 1.5 Haptics on Quest 3S

| Finding | Evidence |
|---|---|
| Quest 3 and **Quest 3S** use wideband VCMs with frequency and amplitude control (Quest 2 is a fixed-frequency LRA); 3/3S output is slightly lower than Quest Pro | F6 [FACT-DOC] |
| VCMs operate "up to 500 Hz" | F7 [FACT-DOC] |
| `SetControllerVibration` amplitude 0–1 stops 2 s after the last call; parametric, PCM and amplitude-envelope APIs exist; system patterns include Grab, Release, Select, Success, Error | F8 [FACT-DOC] |
| Haptics SDK `.haptic` clips from Haptics Studio play at full fidelity on Touch Plus and adapt down on Quest 2 | F9 [FACT-DOC] |
| Guidelines: avoid overuse and long overlapping effects; build in pauses; sync with audio and visuals as one event; softer sounds, softer haptics; adjustable intensity; consistent patterns; recognition over recall | F6 [FACT-DOC] |
| Audio-haptic asynchrony thresholds (driving study, n=13): 87.7 ms audio-first, 123.4 ms haptic-first; about 20% notice ~50 ms audio-first, ~65 ms haptic-first | F29 [STUDY] |
| Haptics on the hand doing the action (the pump hand, not the trigger hand) | F21 [PRESS]; repo HAPTIC_COVERAGE law 3 |

### 1.6 Weapons

| Finding | Evidence |
|---|---|
| Two-handed play landed strongly with Valve's testers; reloading "under pressure feels different from reloading in an empty room", so test it in combat | O3 [DEV] |
| Arizona Sunshine's fully manual reload had "a few too many interactions"; button-eject plus collide-to-load shipped; interaction radii and cooldowns were the main tuning | F22 [DEV] |
| Some players "couldn't hit anything" with pure iron-sight physics; an aiming pointer was added | F22 [DEV] |
| Shotgun feel: a recognisable two-hand pump; forgiving slide-in loading; sounds that feel right over sounds that are real; haptics on the acting hand; a visible ejection; **the target's reaction must match the gun** | F21 [PRESS] |
| Be generous across fire and reload: aim from both hands with tolerance; weight the bolt handle over nearby controls; weight ammo over a flashlight when the chamber is empty | F12 [DEV] |
| Alyx's magazine shows ammo with lights; empty magazines go dark | F13 [PRESS] |

### 1.7 Climbing and grapples

| Finding | Evidence |
|---|---|
| The Climb: trigger to grip; wrists and gauntlets; reach beyond human limits is accepted | F18 [DEV] |
| Lone Echo: grabbing a surface locks the head 1:1 to the hand, so pulling moves the player | F19 [DEV] |
| Arkham Shadow: smooth stick for close exploration, grapple for long distance; locomotion is "one of the hardest problems"; keep attacks in front of the player; a GDC 2026 talk covers adapting locomotion and the grapple | F23 [DEV]; F24 (abstract) |
| Players predict self-driven motion better; keep acceleration brief and infrequent | E59, E60 [FACT-DOC] |

### 1.8 Vehicles, ziplines and comfort

| Finding | Evidence |
|---|---|
| "Users experience less discomfort when they can predict camera movement"; keep accelerations brief and infrequent; consistent frame rate | E59, E60 [FACT-DOC] |
| Subtle dynamic FOV restriction during motion kept people in VR longer and more comfortable, and most did not notice it | F27 [PRESS reporting STUDY] |
| A transparent cockpit rest frame reduced discomfort and sped acclimation without lowering presence | F28 [STUDY, abstract] |
| The repo already has a VRTP-style tunnelling note: replace the periphery with a static frame, exclude the cockpit from tunnelling | `VR_TECHNIQUE_RESEARCH.md` §6 |

### 1.9 Physical controls

| Finding | Evidence |
|---|---|
| Valve: buttons are "the least VR thing you can do"; usability over realism (doors open both ways) | E12 [DEV] |
| Red Matter 2: no on-screen UI; tools plug into terminals; the tool's visible buttons mirror the controller | F20 [PRESS] |
| Resistance: offset + rising-frequency vibration (§1.4) | F3 [STUDY] |
| Reduce the weight on dangerous controls (self-destruct, quit) | F12 [DEV] |

### 1.10 Inventory

| Finding | Evidence |
|---|---|
| Body inventories risk fatigue and are hard to see; one developer: "A belt seems awkward, backpacks seem to stop the game, wrist-based seems the best so far"; all interviewed developers rejected 2D inventories | F26 [STUDY] |
| Grab a hip tool when the arm is down and the grab input fires, without exact contact | F12 [DEV] |
| Red Matter 2's grabber stores tools so they can't be dropped or lost | F20 [PRESS] |
| Arizona Sunshine moved ammo to a chest belt | F22 [DEV] |
| Alyx players tried to wear hats and open unopenable things; the world must answer the hand | O3 [DEV]; F13 [PRESS] |

### 1.11 Rewards and juice

| Finding | Evidence |
|---|---|
| In a pre-registered study (n=1,699), **success-dependent** feedback raised effectance, competence and curiosity; feedback **amplification alone reduced** them; curiosity best predicted enjoyment and playtime | F31 [STUDY] |
| Juiciness framework from 17 developers: large amounts of audiovisual feedback contributing to positive experience | F30 [STUDY, abstract] |
| Layered confirmation (sound, haptics, visual, target reaction) for every action | F21 [PRESS] |
| Ammo placement: "always feel like you have ammo, but never as much as you'd like" | E11 [DEV] |

**[INF]** Juice must be *earned and graded*: bigger feedback for better outcomes, not bigger feedback
everywhere (F31). The repo's "style/combo escalation" idea (`WEAPON_FEEL` §7.2) fits this; a constant
confetti layer would not.

---

## 2. Tuning table

"Cited" values come from a source and are quoted with their context. Everything else says **find by
test** and names the test (§3). Repo values are current settings, not evidence.

| # | Parameter | Cited range or current value | Source | Test method (§3) |
|---|---|---|---|---|
| T1 | Weight lag offset (visual hand behind real hand) for **held** objects | ≤ ~20–24 cm rated good for longer interactions; ≤ ~35–42 cm accepted for short ones (Rift CV1) | F2 | M2 method of adjustment on 3S; M1 2AFC for steps |
| T2 | Smallest weight step players notice | 2.5 cm offset difference at 8 cm base; 3.6 cm at 20 cm base (75% correct) | F2 | Use as the minimum gap between weight classes; confirm with M1 |
| T3 | C/D ratio for weight | 0.7–1.3 tested; ~±5 g effect; discriminable | F1 | Too small to carry ZIPTIDE weights alone; use with T1. M1 if used |
| T4 | Resistance vibration | 200 Hz / 50 ms per collision; 150 Hz constant while touching; frequency rising with offset (Rift CV1 Touch) | F3 | Re-tune on Touch Plus VCM (F6) with M3 preference test |
| T5 | Resistance offset cap before escape | none published; "can grow without limit" | F3 | Find by test: M2, stop when players report "stuck" or "broken" |
| T6 | Audio-haptic sync | keep under ~50 ms (≈20% notice at 50 ms audio-first, 65 ms haptic-first; driving context) | F29 | M5 latency capture on device |
| T7 | Haptic frequency range | VCM up to 500 Hz | F7 | Find by test per event: M3 |
| T8 | Haptic amplitude per event class | none published; repo scanner uses 0.6 ramp and 0.9 pulse | repo | M3 ranked preference; order micro < action < weapon < world (HAPTIC_COVERAGE §7) |
| T9 | Throw smoothing window | XRI allows up to 20 frames, example 0.25 s; Deck: regression over ~4 frames; repo: 3–5 frames | F10, F25, repo | M4 target-throw accuracy, two windows A/B |
| T10 | Throw velocity multiplier | repo ×1.3–1.6 (unsourced) | repo | M4 with adults and kids separately |
| T11 | Throw release detection | Deck: trigger pressure ~20% below its held peak (Vive triggers) | F25 | M4; Touch Plus grip vs trigger |
| T12 | Grab tolerance radius / stickiness | none published ("be generous", "don't go overboard") | F12 | M6 error-rate sweep at 3 radii |
| T13 | Attach ease-in time | XRI field exists, default not stated | F10 | M1 "which felt more solid?" |
| T14 | Zipline speed cap | repo 5.5 (Cozy) / 8 (Standard, Bold) m/s; no external cited value | repo | M7 SSQ + drop-out, 3 caps |
| T15 | Zipline kick / accel | repo kick 2 m/s, gravity along cable, drag 0.15/s; Meta: keep accelerations brief and infrequent | repo, E60 | M7 |
| T16 | Vignette strength during motion | repo 1.0 / 0.6 / 0.15; Fernandes & Feiner: subtle enough that most don't notice | repo, F27 | M7 + awareness question |
| T17 | Belt slot positions | repo hips ±0.30 m, centre +0.09 m, −0.65 m below head | repo | M6 blind-draw test across heights and seated |
| T18 | Hitstop on stun hit | repo 2–4 frames (unsourced) | repo | M1 with/without; watch for judder at 72/90 Hz |
| T19 | Two-hand accuracy gain | repo concept, no numbers | repo | M4 hit rate one- vs two-handed |
| T20 | Artifact join pull distance | repo ~20 cm | `FIRST_HOUR_DIRECTORS_CUT` | M6 with kids: % who join without a hint |

---

## 3. Test methods

All tests run on a Quest 3S with Touch Plus controllers, in a fixed test scene, with a build-number
log line. Participant counts below are **minimums for direction, not statistics** [INF]; the cited
studies used 8–30 people per experiment (F1–F5), which is the scale to aim for when a decision is
expensive.

| ID | Method | How | Players | Decide by |
|---|---|---|---|---|
| **M1** | 2-alternative forced choice | Show A then B (randomised order), ask "which felt heavier / more solid / better?". 10–20 trials per person | ≥ 8 | ≥ 75% choosing one = a real difference (F2 used 75%) |
| **M2** | Method of adjustment | Player turns a dial (thumbstick) until the effect feels "right" or "just too much". Record the value | ≥ 8 | Median and spread; ship near the median, below the "too much" lower quartile |
| **M3** | Ranked preference | 3–4 haptic or sound variants of one event, played blind, player ranks them | ≥ 6 incl. Terry and kids | Top rank by sum; any variant ranked last by kids is cut |
| **M4** | Task accuracy | Throw at / shoot at targets at 2, 5, 10 m; log hits and misses per setting | ≥ 6 | Higher hit rate, unless players call it "floaty" |
| **M5** | Latency capture | Record controller press (button event timestamp) vs audio and haptic start in a log (`ZIPTIDE: FEEL_SYNC evt=… audio_ms=… haptic_ms=…`); also a phone slow-motion video of the controller with a microphone | 1 | Under T6 |
| **M6** | Error-rate sweep | Repeated task (draw from belt without looking, grab a valve, join halves) at 3 tolerance values; count misses and wrong grabs | ≥ 6, include seated | Lowest wrong-grab rate without "mushy" reports |
| **M7** | Comfort | Simulator Sickness Questionnaire (SSQ) before and after a 10-minute ride loop; count early quits; ask "did the edges of your view change?" | ≥ 8 incl. sensitive players | No early quits on Standard; Cozy must suit the most sensitive player |

**Log style.** `ZIPTIDE: FEEL test=M1 param=weight_offset a=12 b=18 pick=b` — one line per trial, so a
headset session can be scored from `adb logcat` later.

---

## 4. ZIPTIDE recommendations

### 4.1 The Arc Caster (chain-lightning stun gun, draft PR #106; code not read in this pass)
- **Grip and draw.** Snap grab with an authored grip pose (Instantaneous or Kinematic, F10); the gun is
  a hero object at 30 cm from the eyes, so latency beats collision here [INF]. Holster draw gets a short
  "seat" haptic and the capacitor-settle sound (06 §6.2).
- **Trigger and charge.** Light pull = quick zap; hold = charge. Charge haptic rises in amplitude *and*
  frequency on Touch Plus (VCM, F6) so it feels like pressure building, capped below the discharge pulse
  (HAPTIC_COVERAGE law 5).
- **Discharge.** Sharp attack, fast decay on the firing hand only (law 3). No camera kick, no screen
  shake (`WEAPON_FEEL` §3). Express "recoil" as a small upward visual kick of the gun model that returns
  in ~150 ms [REC, tune with M1].
- **The chain you can feel.** Each chain hop adds one tiny haptic tick, synced with the audio hop tick
  (06 §6.2), within T6. The player feels "three hit" without looking.
- **Hit confirm.** Success-dependent juice (F31): the confirmation tick and the target's reaction scale
  with the result (one hop = small; three hops = a bigger exhale and a salvage tumble). A miss gets a dry
  fizzle, not a celebration.
- **Target reaction.** Disabled drones must react as strongly as the gun sounds (F21): rotors wind down,
  a lurch, a drop. Otherwise the gun feels weak however good its sound.
- **Two hands.** Cupping the off-hand under the grip (`WEAPON_FEEL` §7.5 #2) tightens the arc spread and
  adds a support-hand haptic. Test with M4 (T19).
- **Overheat / reload.** Avoid a multi-step manual reload (F22). A vent: pull a slide back, a puff, the gun
  is ready. One gesture, generous tolerance (F12). Test under pressure, not in an empty room (O3).

### 4.2 The zipline (the game's namesake)
- **Grab.** The handle snaps to the hand (authored pose). Start haptic on ride begin, distinct arrival
  pulse, and a different subtle signal for early release (HAPTIC_COVERAGE rows already planned).
- **During the ride.** A *low, bounded* rumble that follows speed (law 5), not continuous full strength;
  add a tiny tick for each cable support passed, so speed is felt in rhythm rather than buzz [REC].
  Zipline whirr pitch tracks speed (vertical slice row).
- **Comfort.** Keep `ZiplineCore`'s guaranteed-arrival and kick; keep the preset caps until M7 says
  otherwise (T14). Keep vignette reporting. Make the cable and the far anchor visible before the ride so
  the motion is predictable (E59).
- **Weight.** When the player first grabs, the visible hand dips ~3–5 cm under the line before the ride
  starts [REC, check against T2]: a small "my weight is on this" cue.
- **Freedom contract.** The player can let go any time; early release is always allowed and never
  fails a mission (current design).

### 4.3 Valves, levers and cranks (repair verbs)
- **Resistance model** (F3): the visible hand stays on the handle while the real hand moves; the offset
  builds with the control's stiffness; vibration frequency rises with the offset; the control moves only
  when the offset passes its "breakaway" value. Stuck valves feel stuck.
- **Escape.** If the offset passes a cap (T5), release the grab with a soft clunk rather than clip (F3:
  clipping disliked). "It's stuck, try two hands" is a mechanic, not an error (F3, F2 "too heavy" as a
  natural limit).
- **Two-hand valves.** A rusted valve needs both hands; each hand's offset halves. Teaches the "two hands
  = strength" rule Alyx uses for crates (F16).
- **Ratchet feel.** Valves click in detents (a haptic tick + a click per detent); the last detent is a
  heavier "seat" clunk. Reuses the repair seat moment (`RepairableMachine.SeatPart()`, HAPTIC_COVERAGE).
- **Levers.** A two-stage throw: resistance to the halfway point, then the lever falls into place on its
  own with a clunk (the satisfying "over-centre" feel) [REC].
- **No buttons where a lever can live** (E12). The Scrapper's canon already calls for chunky levers and
  toggles (`SHIPS_AND_FACTIONS.md` §3).

### 4.4 The skiff (canal ride; reported as GPT-local work, not on GitHub)
- **Seat and rest frame.** The skiff's gunwales, a console and a rail stay in the near periphery as a
  rest frame (F28; `VR_TECHNIQUE_RESEARCH.md` §6); vignette per preset, excluding the boat itself.
- **Throttle and tiller as physical controls.** Lever throttle with detents (§4.3); tiller with mild
  resistance. Steering input stays player-driven; no automatic turns (E59: predictability).
- **Water feel.** A slow, low haptic swell on wave crossings, separated by rests (F6 "build in pauses");
  never continuous.
- **Accelerations.** Brief and infrequent (E60); speed changes ramp, never jump. Test with M7.
- **Drill-crawler** (cavern concept in `HARDWIRING_MASTER_PLAN.md`): same cockpit-as-rest-frame rule,
  slower speeds, the crawler's tread rhythm as a gentle haptic metronome.

### 4.5 The belt
- **Keep the belt**, but answer the evidence that belts can feel awkward (F26):
  1. **Generous draw** (F12): a draw succeeds when the hand is in the hip *region* and the arm is low,
     not only on exact socket contact. Test with M6 (T17).
  2. **Magnet nudge** near the socket (`WEAPON_FEEL` §7.6) with a light "lip" haptic when the item is in
     range; full "seat" haptic on accept (HAPTIC_COVERAGE P0 row).
  3. **Nothing is ever lost** (F20): an item dropped by accident returns to its holster after a few
     seconds (a pickup-tether), so kids never lose the Arc Caster.
  4. **Glanceable**: when the player looks down, the belt shows each slot's item silhouette; when they
     don't, the belt is quiet (no persistent UI, F20 "best UI is no UI").
  5. **Body height**: `hipHeightOffset` is relative to the head. Test standing tall, short and seated
     (the seated mode adds +0.35 m to the rig) with M6.

### 4.6 Climbing and the wrist scanner
- Climbing: keep `ClimbCore`'s rules. Add the Climb's visual fixes (wrists/gauntlets, F18) and a grip
  haptic that is a click on grab and nothing while holding (law 5).
- Scanner: already the best-tuned haptic in the game. Use it as the reference point for the amplitude
  order (micro < action < weapon < world).

### 4.7 Hands, globally
- **Hands stop at surfaces** (F3, F5); show a faint ghost of the real hand only when the gap exceeds the
  weight threshold (F4's two-hand result) [REC].
- **Wrists or cuffs on the hand models** (F18).
- **Physical hands only where weight matters** (valves, heavy salvage, two-hand objects); snap grabs for
  tools and weapons. Full Boneworks-style bodies cost code, time and player fatigue (F14, F15) [INF].

### 4.8 Rewards
- Every reward is **success-dependent and graded** (F31): salvage tumble size scales with what was
  earned; the reward toast lands with its sound (vertical slice); a three-hop chain stun pays more and
  sounds bigger.
- No amplification for its own sake: no confetti on ordinary pickups (F31).
- Keep players a little short of what they want (E11) for credits and Arc Caster charge.

---

## 5. Pseudocode sketches (short)

**Weight lag (F2 model, held objects).**
```
// per frame, for a held object with weight class w (kg-like, relative)
targetOffset = clamp(k * w, 0, maxOffset)          // maxOffset from T1 test (~0.20 m start)
offset = lerp(offset, targetOffset, 1 - exp(-dt / tau))   // tau from M2
visualHand = trackedHand - up * offset             // displayed hand sits below the real one
// throws ignore the offset (Alyx, F13): release velocity uses the tracked hand
```

**Valve resistance (F3 model).**
```
offset = distance(trackedHand, visualHandOnHandle)
haptic.amplitude = remap(offset, 0, cap, a0, a1)
haptic.frequency = remap(offset, 0, cap, f0, f1)   // rising with offset (F3); f within VCM range (F7)
if offset > breakaway: valve.rotate(step); emit detent click + tick; offset -> 0
if offset > cap: release grab; play soft clunk     // escape, never clip (F3)
```

---

## 6. Diagnostics

`ZIPTIDE: HAPTIC verb=<id> hand=<left|right|both> amp=<0..1> dur_ms=<n>` (HAPTIC_COVERAGE §5) ·
`ZIPTIDE: FEEL_GRAB item=<id> mode=<snap|physics> offset_cm=<n>` on grab and release only ·
`ZIPTIDE: FEEL_SYNC evt=<id> audio_ms=<n> haptic_ms=<n>` in test builds ·
`ZIPTIDE: FEEL test=<M#> …` for test trials. Never per frame.

---

## 7. Open decisions for Terry

| # | Decision | Recommendation |
|---|---|---|
| 1 | Hands stop at surfaces (with a ghost past a threshold) vs pass through | Stop at surfaces (F3, F5) |
| 2 | Weight lag on held salvage and two-hand objects | Yes, start small, test T1/T2 |
| 3 | Arc Caster reload: vent gesture vs cooldown only | One-gesture vent, tested under pressure |
| 4 | Belt items return when dropped | Yes (kid-friendly, F20) |
| 5 | Throw window and multiplier (repo numbers are unsourced) | Run M4 before tuning |
| 6 | Haptic amplitude order (micro < action < weapon < world) | Adopt; Terry's headset pass sets values (HAPTIC_COVERAGE §7) |
