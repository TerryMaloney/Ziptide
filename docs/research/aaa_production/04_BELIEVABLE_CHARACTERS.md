# 04 · Believable characters

**Research 4 of the Pilot 61 pack.** How a tiny team makes NPCs, a companion and creatures read as
alive on a standalone Quest 3S, and a practical Blender → Unity performance architecture for five
tiers: hero NPCs, workers, inhabitants, the companion RILL, and creatures.

Labels: **[FACT-DOC]** official documentation · **[DEV]** developer testimony · **[STUDY]** academic or
measured · **[PRESS]** journalism or analysis · **[INF]** inference by this research · **[REC]**
recommendation. New sources are `P*` in `sources/SOURCES_P.md`. PR #131 sources keep their IDs
(`N*`, `G*`, `E*`, `O*`, in `docs/research/living_world/SOURCES.md`).

**What this document does not repeat.** `living_world/01` (illusion of life, what players notice) and
`living_world/02` (NPC tiers, stations, bark tables, glance token, simulation LOD, data contracts)
already settled the *behaviour* layer: who exists, where they stand, what they say and when they
notice you. This document is the *body* layer underneath: how a head turns, how often an eye blinks,
what a listener does, how a line moves a mouth or a light, how much of that a Quest can afford, and
how it is proven.

---

## 0. Canon and standing rules this design obeys

| Rule | Where | Effect on this design |
|---|---|---|
| Standing rejection: "skeletal humanoids with walk-cycle animation sets · facial animation/lip sync · NPC schedules/needs · conversational NPCs" | `docs/design/CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.4 | The architecture below keeps faces masked and humans legless or posted. Lip sync appears only as an **optional, gated** layer for a future unmasked character, and §7 asks Terry before it is ever used. |
| Posted Dockmaster: robed silhouette, idle bob, head look-at, "glance, then look away", out of personal space | same doc §4.3 | The hero tier is built around exactly this. |
| RILL is a palm-scale orb with **one recessed lens-eye** and a repair panel; "no humanoid mouth, cartoon eyebrows"; four `RillState` colours drive eye iris + channel glow | `TIER_C_CONCEPT_QUEUE.md` §2f, `DEVICE_GATE_PRODUCTION_PACK.md` | RILL's "face" is a lens and channel light. No blendshape face. |
| RILL voice-light coupling from a **baked per-line amplitude envelope, no runtime FFT**; RILL floats on author marks, never pathfinds; never writes the player's head tracking | `FORGE_V_LIVING_STAGE.md` §4 | The voice layer for masked and orb speakers is a baked envelope, not audio analysis. |
| Creature V2: look-at ≤30° within 8 m, stun droop, statue LOD past 40 m, contact rig, spring bones, tell profile; imported heroes never own AI/health | `CREATURE_QUALITY_V2_LIFE_LEAP.md` V2.4–V2.10 | The creature tier reuses these envelopes and adds only gaze grammar and breathing. |
| Freedom contract: never take camera, locomotion or input | `FORGE_V_LIVING_STAGE.md` §0 | No character may block, grab or steer the player; no gaze "lock" that forces a look. |
| Hero evidence: ≤4 influences, every vertex weighted, clips in place ≤0.02 m, 72 FPS frame timing required | `HERO_ACCEPTANCE_TEMPLATES.md` (ref export) | Rig and export rules in §5 inherit these. |
| Cal is the player; first-person only, implied body | `CONCEPT_TO_BUILT_PIPELINE.md` "CAL" | Cal has no performance rig here. NPCs never characterise what Cal is (W001 README cast notes). |

---

## 1. The short answer

Believability on Quest is not a face budget. It is **timing**. The studies agree that gaze, blinks and
nods help only when they are *contingent* on what the other person is doing; random versions are no
better than nothing, and on a realistic body they are worse [P1, N14, P3, P10] [STUDY]. The cheapest
high-value body is therefore: a masked or non-human head that turns at the right moment, holds for
about as long as people like to be looked at, looks away while thinking or working, nods or settles
when the player acts, breathes, and shifts weight. All of that is a few bones and some timers.

The expensive things (photoreal faces, lip sync, performance capture) raise expectations that the rest
of the character then has to meet [P1, P13] [STUDY]. ZIPTIDE's respirators, hoods and orb companion
dodge that trap on purpose. Keep them.

---

## 2. Evidence by topic

### 2.1 Gaze: what to look at, and for how long

| Finding | Evidence |
|---|---|
| Gaze that follows conversational roles beat random gaze; random gaze was no better than voice only | N14, P1 [STUDY] |
| **Realism and behaviour must match.** For a higher-realism avatar, random gaze scored worst on face-to-face feel (2.2 vs 3.9 for inferred gaze); for a low-realism stick figure, inferred gaze actually *hurt*. Authors: "low fidelity appearance demands low fidelity behavior" | P1 [STUDY], 48 participants, CAVE and HMD |
| In an object-focused VR task, gaze faked from head orientation alone gave significantly lower task performance and more errors than static eyes; tracked gaze was best but not significantly better than static | P2 [STUDY] |
| Classic conversation statistics: speakers looked at listeners 41% of the time, listeners at speakers 75% (Argyle and Cook, as cited) | P3 [STUDY, cited] |
| Speakers alternate looking toward and away; listeners give long looks broken by brief glances away. Later work found turn-end "look back" less reliable than once thought (16% of turn endings in one corpus). Gaze is organised around *sequences*: when both people withdraw gaze, the exchange ended without expansion in 84% of cases; when both kept looking it expanded in 95% | P7 [STUDY] |
| People's preferred length of mutual gaze with a face on video averaged **3.3 s (SD 0.7 s)**, n=428 | P6 [STUDY] |
| Eye-only gaze shifts are limited to an oculomotor range of about 45–55°; the head carries the rest. In an agent study, **high head alignment toward the listener** made people feel more attended to and rate the agent more likeable and trustworthy; **gaze toward the shared object** improved what they remembered of it | P5 [STUDY], n=20 |
| Spread head turns down the spine with decreasing weight; the eyes do the last 15–20% | N48 [DEV] |
| Look-at "only works within fairly narrow limits" | N47 [DEV] |
| Valve's animators scripted character performance states visually (soldiers, headcrabs, antlions moving by which limbs were shot) [P40] [PRESS] |
| Naughty Dog's in-game faces use designer-placed look-at targets with hand-animated saccades layered on top "to suggest thought" | P14 [DEV] |
| Sony's Magic Lab showed a VR NPC system that coordinates eyes, head and body to show attentiveness and reacts to the player's pointing and the sound and motion around it | P17 [PRESS] |
| A survey of eye-gaze modelling for agents, robots and HCI (physiology, conversation, guidelines for animators) | P4 [STUDY, abstract only] |

**What this means [INF]:** two gaze modes matter for ZIPTIDE. *Affiliative* gaze (head and eyes on the
player) makes the player feel seen; *referential* gaze (looking at the ledger, the crane, the canal
while talking about it) makes the player look there and remember it [P5]. A hero NPC should switch
between them on purpose, not drift.

### 2.2 Saccades

Lee, Badler and Badler built a statistical eye-movement model from tracked conversation and tested it
against static and random eyes; 10 of 12 viewers chose the model as most natural, and static and
random did not differ from each other [P3] [STUDY].

| Parameter (from P3) | Value |
|---|---|
| Saccade duration | D = D0 + d·A with **D0 = 25 ms, d = 2.4 ms per degree** (literature 20–30 ms and 2–2.7 ms/deg) |
| Magnitude distribution | P = 15.7·e^(−A/6.9) (% chance for magnitude A in degrees); max 27.5° talking, 22.7° listening |
| Mean magnitude | 15.6° ± 11.9° talking; 13.8° ± 8.9° listening |
| Direction | weighted toward horizontal and vertical axes (0°, 90°, 180°, 270° ≈ 15–20% each; diagonals ≈ 6–8%) |
| Interval between saccades | listening with mutual gaze is much longer than talking (237.5 ± 47.1 vs 93.9 ± 94.9 **frames of their capture**); gaze-away intervals are short (13–28 frames) |

The frame rate of P3's capture was not extracted in this pass; convert those intervals to seconds only
after checking the paper. The *ratio* is the usable part: a listening character holds still on the
speaker for roughly 2.5 times longer between eye darts than a talking one [INF from P3].

### 2.3 Blinking

| Finding | Evidence |
|---|---|
| About 17 blinks/min at rest, 4–5/min while reading, about **26/min in conversation** (Bentivoglio et al. 1997, as cited) | P8 [STUDY, cited] |
| Talking raises blink rate (23.1 ± 2.1/min normal talking vs 19.2 ± 2.0/min mouthing without sound) | P8 [STUDY] |
| Listener blinks are read as signals. With identical nods, a virtual listener's **long blinks (607 ms) made speakers give substantially shorter answers** than short blinks (208 ms). Nobody noticed the blink difference | P9 [STUDY], n=40 |

**What this means [INF]:** blink rate is a mood dial (low while concentrating on a task, higher while
talking or anxious), and a long slow blink is a listener's "got it, wrap up." Only characters with
*visible* eyes need blinks. Opaque goggles and RILL's lens need a substitute (§4).

### 2.4 Listening, nods and mimicry

| Finding | Evidence |
|---|---|
| A listener agent whose nods and posture shifts were **contingent** on the speaker's voice and movement produced fewer speaker disfluencies (11.75 vs 22.17) and fewer fillers than the same amount of **non-contingent** feedback | P10 [STUDY], 12 pairs |
| An agent that copied participants' head movements **with a 4 s delay** was more persuasive and better liked, and nobody noticed the copying | P11 [STUDY] |
| People answer faster when the questioner looks at them and when a nod or shrug can do the job (see `05_DIALOGUE_AND_PERFORMANCE_BIBLE.md` [D1]) | D1 [STUDY] |
| Valve's Laidlaw: a silent protagonist's story is told "by the way the other characters treat him" | P20 [DEV] |

**What this means for a silent player [INF]:** Cal rarely speaks to NPCs, so "listening" in ZIPTIDE
means *watching the player's hands and actions*. The contingent signal is the player picking up the
crate, firing at a drone, or stepping into the booth, not their voice. A worker who glances at your
hands when you grab cargo, then gives a small nod, is doing what P10 measured.

### 2.5 Posture, breathing, weight shift and idles

| Finding | Evidence |
|---|---|
| Core idles that loop constantly should avoid quirks such as nose-scratching; save looks-around and checks for sporadic variants. Too little motion reads "frozen like a statue", too much "forced and unnatural" | P21 [DEV] (Jon Maine, Avalanche) |
| Naughty Dog's in-game face system used six breathing animations from small breaths to exhausted, mouth-open or closed depending on proximity to enemies, layered with eyes and body language | P14 [DEV] |
| Additive layers show states (hurt, carrying) with fewer clips | N48 [DEV] |
| Unity skips a zero-weight layer entirely; non-zero layers cost by what they play | P29 [FACT-DOC] |

### 2.6 Gestures

| Finding | Evidence |
|---|---|
| In a lecture-speech corpus, **83.1%** of non-referential gesture strokes overlapped a pitch-accented syllable | P12 [STUDY] |
| VR viewers look where characters gesture | N47 [DEV] |
| CD Projekt Red generated first-pass dialogue scenes from actor data, cinematic instructions and markers extracted from the voice audio, drawing on about 2,400 reusable dialogue animations; humans still chose composition, pacing and pose changes | P15 [DEV via PRESS] |

**What this means [INF]:** a gesture should land on the stressed word. That can be authored as a mark in
the line data (§4.4) once, then reused by every TTS or actor take of that line.

### 2.7 Faces, rigs and visemes (for reference, and for a future unmasked character)

| Item | What the documentation says |
|---|---|
| **ARKit face set** | 52 blendshape locations: 14 eye, 4 jaw, 23 mouth, 5 brow, 3 cheek, 2 nose, 1 tongue [P22] [FACT-DOC] |
| **Meta face tracking** | 70 FACS-based expressions (7 of them tongue) plus 15 visemes. Camera face tracking is Quest Pro only; **Audio To Expressions** runs on Quest 2, 3 and 3S and drives a face from the *user's* microphone. A character need not match the shape count: "a simple character could use just neutral and smile shapes" [P25, P26] [FACT-DOC] |
| **Oculus/Meta Lipsync visemes** | 15: sil, PP, FF, TH, DD, kk, CH, SS, nn, RR, aa, E, I, O, U [P23] [FACT-DOC] |
| **Oculus Lipsync for Unity** | Archived documentation, "no longer being updated"; recommends **precomputing visemes** to save CPU; targets Android and Windows [P24] [FACT-DOC] |
| **uLipSync** | MIT-licensed MFCC lip sync using Job System and Burst; vowel profiles A, I, U, E, O, N; can **bake** analysis to a ScriptableObject or AnimationClip; Android is not mentioned [P27] [FACT-DOC] |
| **Uncanny valley** | The best-supported route to eeriness is *perceptual mismatch*: e.g. artificial eyes on a humanlike face (or the reverse) produced negative affinity in all four studies that tested it [P13] [STUDY] |
| **Scale of an AAA face system** | Naughty Dog: "nearly 20" emotional states for 25 key characters, about 40 sculpted poses per set, around 15,000 poses in all [P14] [DEV]. Guerrilla: 168 heads in three years; lesson: "spent more time checking the content in-engine from various distances" [P16] [DEV] |
| **VR scrutiny** | Ready At Dawn: players can walk around a head and scrutinise it [P18] [DEV] (their GDC 2017 talk focused on procedural *hands*, the part players touch [P19] [DEV]); Valve limits time near humans and valued a non-human companion because its flaws are less exposed [N28] [DEV] |

**Verdict for ZIPTIDE [REC]:** none of this is needed for the first-hour cast. It is listed so that if a
future character must show a mouth, the cheapest correct path is known: a **viseme subset baked
offline** (5–6 vowel/closure shapes from uLipSync-style analysis, plus jaw), not ARKit 52 and not
runtime analysis. That needs Terry to lift the standing rejection first (§7, D-P1).

### 2.8 IK, look-at and contact (Unity)

| Tool | What it does | Source |
|---|---|---|
| **Multi-Aim Constraint** | Rotates a bone to face weighted sources, with min/max limits on the aim axis | P31 [FACT-DOC] |
| **Two Bone IK** | Arm or leg tip reaches a target with a hint for the bend; weights for position, rotation and hint | P32 [FACT-DOC] |
| **Damped Transform** | A bone follows a source's position and rotation with damping (lag) | P33 [FACT-DOC] |
| **OnAnimatorIK** | Built-in IK and look-at goals; requires a **Humanoid** avatar and the layer's **IK Pass** | P34 [FACT-DOC] |
| Creature contact | Creature V2.5 contact rig (raycast during planted phases, foot locks) | `CREATURE_QUALITY_V2_LIFE_LEAP.md` |

**[INF]** Legless robed humans need no foot IK at all; that is part of why the streetscape doc chose
them. Hand IK is worth it only where a hand touches something the player also touches (the
Dockmaster's ledger, a worker's crane lever).

### 2.9 Secondary motion

| Tool | Notes | Source |
|---|---|---|
| VRM SpringBone | Root bones, stiffness force, gravity power, sphere collider groups, and a "Center" transform that reduces shaking when the character moves | P39 [FACT-DOC] |
| Damped Transform | Built into Unity Animation Rigging; adequate for one or two lagging bones (a hood tip, a hanging tag) | P33 [FACT-DOC] |
| Creature V2.7 spring layer | Tiny fixed chain count, driven by MotionIntent, disabled at distance | `CREATURE_QUALITY_V2_LIFE_LEAP.md` |

No source gives a Quest cost for spring bones. Measure (§6).

### 2.10 Inexpensive crowds

| Technique | Evidence |
|---|---|
| Animator culling: `CullUpdateTransforms` stops retarget, IK and transform writes when unseen; `CullCompletely` stops animation | P28 [FACT-DOC] |
| Unity's own guidance: cull by renderers, one skinned mesh per character (two "could roughly double the rendering time"), fewest bones ("15 additional bones on a rig that already has 30 bones takes 50% longer to solve" in Generic), ≤4 influences, avoid scale curves, no root bone if no root motion | P29, P30 [FACT-DOC] |
| Meta's mobile-VR tech note: turn on GPU skinning; "Blend Weights should not be set to more than 2 bones" (an older note written for GLES3) | P35 [FACT-DOC, dated] |
| Unity's experimental Animation Instancing baked animation to textures and skinned on the GPU: **900 characters at 30 FPS vs about 150 with the stock path on an iPhone 6**; no transitions or animation layers; slightly higher GPU cost; texture cost N bones × 4 × M keys × 2 bytes per clip | P36 [DEV/FACT-DOC] |
| Vertex animation textures (VAT): bake per-vertex positions to a texture and play them in the vertex shader of an instanced static mesh; a free Unity baker offers a frame-blend subgraph (4 samples) | P37 [PRESS], P38 [DEV] |
| Saints & Sinners: 8–10 active characters on screen on Quest | N44 [DEV] |
| Clone perception: motion clones are much harder to spot than appearance clones; colour on head and torso is enough | N3, N4 [STUDY] |

**Conflict to resolve [INF]:** the hero templates require ≤4 influences per vertex; Meta's older note
says 2. Both are about cost, not correctness. Author for 4, and test 2 vs 4 on device (§6, test T3).

---

## 3. What to steal, ranked for ZIPTIDE

Ranked by perceived life per unit of cost on Quest 3S for a tiny team [REC, from §2].

| # | Technique | Why | Cost [INF] |
|---|---|---|---|
| 1 | **Contingent glance**: head and upper spine turn to the player *because* the player did something (entered range, grabbed cargo, fired) | Contingency is what the studies reward [P10, N14] | Low: one aim chain, timers |
| 2 | **Hold ~1–3 s, then look away on purpose** (to work, to the thing being discussed) | Preferred mutual gaze ≈3.3 s on video [P6]; staring is the uncanny failure (streetscape §4.3) | Low |
| 3 | **Referential gaze** while giving information | Improves recall of the referenced thing [P5] and steers the player's eye [N47] | Low |
| 4 | **Additive breathing + slow weight shift** on every posted human and creature | Kills "statue" [P21]; layer is free at zero weight [P29] | Low |
| 5 | **One gesture on the stressed word** of each hero line | 83% of beat gestures overlap accents [P12] | Low with marks in data |
| 6 | **Voice-driven light or valve** for masked and orb speakers (baked envelope) | Already canon for RILL; avoids lip sync entirely | Low (offline bake) |
| 7 | **Listening nod / long blink substitute** after the player acts | Contingent feedback [P10]; long blink = "got it" [P9] | Low |
| 8 | **Saccade jitter** on any visible eye or lens | Model beats static and random [P3]; ND uses hand-authored saccades [P14] | Low |
| 9 | **Spring/damped secondary** on hoods, tags, hoses, antennae | Mass and lag sell weight | Low–Med (measure) |
| 10 | **Delayed mirroring** of the player's head tilt by the hero NPC (4 s) | More liked, unnoticed [P11] | Low; optional |
| 11 | **Performance LOD**: full layers only near and visible; VAT or bob-and-lean beyond | Spend only where seen [N44, P28] | Saves cost |
| — | Faces, lip sync, ARKit sets, mocap | Raises expectations [P1, P13]; rejected by canon | High; not now |

---

## 4. The performance architecture

### 4.1 Layer stack (every tier uses a subset)

| Layer | Purpose | Authoring | Runtime driver |
|---|---|---|---|
| **L0 Base** | Locomotion or station clip (work loop, idle, posted stance) | Blender clips, in place | Animator base layer, or VAT/bob-and-lean for far tiers |
| **L1 Body additive** | Breathing (rate set by state), weight shift every 4–12 s [REC, tune], carry/wary posture | Additive clips authored as offsets from the base pose | Additive layer; weight from `PerformanceState` |
| **L2 Gaze** | Target choice → head/neck/spine distribution → eyes/lens last 15–20% [N48]; saccades [P3]; blinks [P8, P9] | Clamps and weights per rig in `CharacterPerformanceProfile` | `GazeController` (Multi-Aim chain or `OnAnimatorIK` look-at) |
| **L3 Gesture** | Point, dismiss, shrug, "wait", nod | Short upper-body clips with a stroke frame marked | Override layer masked to arms/upper spine, triggered from line marks |
| **L4 Voice** | Mouth, valve, light or lens pulse while speaking | Baked per-line envelope (and visemes only if D-P1 says yes) | `VoiceDriver` samples a curve by `AudioSource.time` |
| **L5 Secondary** | Hood tips, tags, hoses, antennae, RILL's float bob | `SPR_` bone chains | Damped Transform or one spring solver, disabled by LOD |
| **LOD governor** | Turns layers on and off by distance, visibility and a global budget | Thresholds in profile | `PerformanceLodGovernor` (one per scene) |

### 4.2 Gaze controller (pseudocode)

```
// Runs at the character's LOD rate (every frame near; 10 Hz mid; off far)
target = choose():
    if line.playing and line.mark == "ref:<socketId>"  -> socket (referential)      // P5
    elif playerEvent within 0.2–0.8 s and token free   -> player head (affiliative) // N24-style delay, living_world/02
    elif work clip wants hands                          -> work socket
    else                                                -> idle scan point (station list)
if target == player:
    hold = clamp(normal(mean=profile.holdMean, sd), 0.8, profile.holdMax)  // holdMax ≤ ~3.3 s, P6
    after hold: target = work or ref; release glance token
yawPitch = solveDistributed(target, chain=[spine2:0.15, neck:0.30, head:0.35, eyes:0.20])  // N48
clampTo(profile.limits)   // Multi-Aim min/max, P31; eyes within OMR ~45–55° from head, P5
saccade timer: interval by mode (listening ≈2.5× talking, P3); amplitude from P = 15.7·e^(−A/6.9);
               duration = 25 ms + 2.4 ms·A (P3); apply to eyes/lens only
blink timer (visible eyes only): rate by state (≈17/min idle, ≈26/min talking, lower while working, P8);
               after a player action, 1 long blink (≈600 ms) instead of a short one (≈200 ms) (P9)
log on change: ZIPTIDE: PERF_GAZE id=<npc> mode=affiliative|referential|work hold=<s>
```

Rules [REC]: only one character in a district holds the player-gaze token at a time
(`living_world/02` §2); no continuous tracking; head yaw clamp tighter than eyes; gaze never "drags"
the player's view (freedom contract).

### 4.3 Masked and non-human substitutes for faces

| Faced behaviour | Masked human (respirator + goggles) | RILL (orb, one lens) | Creature |
|---|---|---|---|
| Eye contact | Head + upper spine turn; goggle lens catches a highlight | Lens turns; iris faces player | Sensor/head turn ≤30° within 8 m (V2.4) |
| Saccades | Small head micro-turns (a few degrees) [INF] | Lens micro-saccades between player's hands and face (`07_FIRST_TEN_MINUTES` §3:00 beat) | Sensor sweep jitter on alert |
| Blink | Goggle wipe or valve exhale gesture, rare [REC] | **Iris aperture close/open** (a blendshape or scale on the iris ring); long "blink" = acknowledgement [P9-inspired, INF] | Lid/plate flick where anatomy has one |
| Mouth while speaking | Respirator valve light or filter flap pulses on the baked envelope | Channel glow pulses on the baked envelope (canon) | Throat/jaw tell from `CreatureTellProfile` |
| Emotion | Posture: shoulders, head tilt, breath rate, gesture size | `RillState` colours + float height + lens aperture | Tell profile |

This keeps the realism of the behaviour level with the realism of the face, which is P1's rule.

### 4.4 Line data that drives performance

Every spoken line already lives in data (`RillLine`, `docs/systems/VOICE_PIPELINE.md`). Add, per line
[REC]:

```
VoiceLinePerformance (ScriptableObject, keyed by line id)
  envelope      : AnimationCurve  // 0..1 amplitude, baked offline from the final clip at 60 Hz
  marks         : [ {t: 0.42, kind: "gesture", id: "gesture_point"},   // on the stressed word, P12
                    {t: 0.40, kind: "ref", socket: "SOCK_crane_cab"},   // referential gaze, P5
                    {t: 1.90, kind: "look", target: "player"} ]          // look back at end of sequence, P7
  visemes       : optional baked track (only if D-P1 = yes)
```

The envelope and marks are produced by a batch tool from the final audio and the script's stress
marks, so swapping a TTS take for an actor take needs one rebake, no code (`05_…_BIBLE.md` §6).

### 4.5 Unity component sketch

```
CharacterPerformanceProfile : ScriptableObject   (id "perf.dockmaster", "perf.worker_quay", "perf.rill" …)
  tier, rigKind (HumanoidUpper | GenericOrb | Creature), layer flags, gaze chain + weights + clamps,
  hold mean/max, saccade + blink tables, breath rates by state, gesture clip ids, LOD distances
PerformanceDirector : MonoBehaviour        // one per character; reads profile by id via registry
  owns GazeController, BlinkSaccadeDriver, VoiceDriver, GestureLayer, SecondaryMotion
  listens to: NpcFacts/bark events (living_world/02 §4), PlayerActionEvents, VoiceLine start/stop
PerformanceLodGovernor : MonoBehaviour      // one per scene (not in _Boot)
  ranks characters by distance + visibility each 0.5 s; grants Full / Reduced / Off;
  Full cap = profile-set number, provisional, measured (§6); sets Animator.cullingMode (P28)
  logs: ZIPTIDE: PERF_LOD full=<n> reduced=<n> off=<n> frame=<ms>
```

Gameplay never reads performance components; performance reads gameplay events. Same law as
Creature V2 ("gameplay owns intent, visuals own pose").

### 4.6 The five tiers

| Tier | Body | Layers | Gaze | Voice layer | Notes |
|---|---|---|---|---|---|
| **Hero NPC** (Dockmaster; later stall keeper, shipyard mechanic) | Robed, respirator, goggles; **upper-body skinned rig**, no legs | L0–L5 | Affiliative ↔ referential switching; hold ≤ ~3 s; 4 s delayed head-tilt mirroring optional [P11] | Valve light/filter flap on envelope; gesture on stressed word | 1–2 per district. Ledger hand IK only if the player can see the hand touch it |
| **Worker** (dock loader, net rack, crane console) | Same rig family, apron/hood variants, tint on head and torso [N4] | L0–L3, L5 when near | Glance on player action, then back to the work socket | Envelope only on bark lines | 4–6 per district (`living_world/02` §3). Pair barks: second speaker looks at first [P7] |
| **Inhabitant / crowd** | Near: legless bob-and-lean robed walkers (streetscape §4.3). Far: VAT or rigid movers on LS-4 lanes | Near: L0 + L1 breath. Far: none | Near: pause-and-look at stalls; no player glance unless token free | None (walla is audio, `living_world/05`) | Far crowd never within reach (LS-4). VAT only if LS-4 needs visible limbs |
| **Companion (RILL)** | Orb, no skeleton: transform hierarchy `RILL_root > float > shell > lens > iris` | L1 float bob, L2 lens gaze, L4 channel glow, L5 lag | Lens watches the player's hands first (W000 beat), the player's face when speaking, the Awe anchor on reveal (LS-3) | Channel glow on envelope (canon) | Iris aperture is the blink. Never enters the comfort bubble; never behind the head (LS-3) |
| **Creature** | Creature V2 genomes or imported heroes | V2.3–V2.8 envelopes + L1 breathing + gaze grammar | Look-at ≤30° within 8 m (V2.4); sensor sweep saccades on alert; *stare* is allowed only as a telegraph | Voice grammar (V2.8) | No AnimatorController web (V2.6); imported heroes never own AI |

---

## 5. Blender rig and export requirements

All of these sit inside the existing hero export report and templates (PR #123/#124, ref copies). Names
are proposals and **provisional until Terry approves aliases**, as with SpikeStalker's.

| Requirement | Hero NPC / worker | RILL | Creature |
|---|---|---|---|
| Units and axes | Metres, as the export report checks | same | same |
| Skinned meshes | **One** per character [P30] | None (rigid parts) | One per body; separable parts allowed (e.g. Husk-Molter husk) |
| Influences | ≤4 per vertex, every vertex weighted (template); test 2 on device [P35] | — | same as hero |
| Bones (measure) | Proposed minimum: `root, pelvis, spine1, spine2, neck, head, clavicle_L/R, upperarm_L/R, forearm_L/R, hand_L/R` + 1–2 finger groups per hand + `SPR_` chains. No legs under robes | — | Body plan roles (`HERO_ACCEPTANCE_TEMPLATES` creature) |
| Sockets (empties) | `SOCK_head_gaze` (between goggles, +Z forward), `SOCK_voice` (valve), `SOCK_hand_R_grip`, `SOCK_hand_L_grip`, `SOCK_ref_*` on props they point at | `SOCK_lens`, `SOCK_voice` (channel centre), `SOCK_shoulder_perch` | Creature V2.2 socket map (gaze, mouth, weak points, feet, VFX, audio) |
| Blendshapes | Optional: `valve_open`, `goggle_glint` (or do both in the shader) | `iris_close` (0..1) | Only tells the tell profile needs |
| Secondary chains | Prefix `SPR_` (hood tip, tag, hose); ≤ a few chains per character [REC, measure] | `SPR_` none; float lag is code | V2.7 chains |
| Clips (clip roles) | `idle_base` (loop), `breath_add` (additive loop), `weightshift_add`, `listen_nod`, `glance_ack`, `gesture_point`, `gesture_dismiss`, `gesture_wait`, `work_<station>` (loop), `startle` | None (procedural) | V2 state vocabulary |
| Clip rules | In place ≤0.02 m (template `animation.in_place`); additive clips authored as offsets from `idle_base` frame 0; stroke frame named by a marker `STROKE` for gestures | — | Template ground-contact and self-intersection checks |
| No IK in export | Bake IK to FK; remove IK nodes before export [P30] | — | same |
| No scale curves | Avoid animated scale [P29] | Scale only for iris if not a blendshape | same |

Export report additions [REC]: count `SPR_` chains, list `STROKE` markers per gesture clip, and
report additive clips whose first frame differs from `idle_base` beyond a tolerance (a common cause of
popping when layers blend).

---

## 6. Budgets and how to measure them

**No source in this pass gives a per-character CPU or GPU cost for Unity skinned animation, Animation
Rigging constraints or spring bones on Quest 3S.** The only numbers below are cited ones; everything
else is "measure on device", with the method.

| Item | Cited figure | Status |
|---|---|---|
| Frame rate | 72 FPS sustained required; 90 reported (Terry, 2026-12-17) | Ratified (hero templates) |
| Active characters on screen | Saints & Sinners: 8–10 on Quest [N44]; `living_world/02`: ≤8 near people in Toxic City | Precedent + REC |
| Creature triangles | SpikeStalker 14,500 (the only ratified tri budget) | Ratified for that asset only |
| Influences | ≤4 (template, [P30]); Meta older note says 2 [P35] | Test |
| Bones | +15 bones on a 30-bone Generic rig = 50% longer solve [P29] | Unity figure; not a Quest timing |
| Crowd instancing | 900 vs ~150 characters at 30 FPS on iPhone 6 [P36] | Different device; direction only |

**Measurement plan (Quest 3S) [REC]:**

| Test | Method | Pass rule (provisional) |
|---|---|---|
| T1 Layer cost | Fixed camera path in the quay, 60 s, one hero + six workers. A/B each layer flag (L1…L5) off/on. Capture with OVR Metrics Tool (CPU and GPU frame time) and Unity Profiler over ADB (`Animator.Update`, `PreLateUpdate.DirectorUpdateAnimationEnd`, `MeshSkinning`/GPU skinning markers) | Each layer's delta logged as `ZIPTIDE: PERF_LAYER layer=L2 deltaCpuMs=… deltaGpuMs=…`; the full stack keeps `frame_timing_72` passing |
| T2 Full-tier cap | Raise the governor's Full cap 2 → 4 → 8 → 12 with all characters in view | Highest cap that still passes `frame_timing_72` becomes the provisional cap |
| T3 Influences | Same scene, Quality Skin Weights 2 vs 4 | Keep 4 unless the delta is material on device and the visual difference is not |
| T4 Culling | `CullUpdateTransforms` vs `CullCompletely` for workers turned away | Choose the cheapest with no visible pop when turning back |
| T5 Spring cost | 0 vs 3 vs 6 `SPR_` chains per worker × 6 workers | Pick the count, then lock it in the profile |
| T6 Memory | `adb shell dumpsys meminfo <package>` before/after loading the quay cast (VAT textures if used) | Report; fits the texture-memory line in `QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md` |

Note: the repo budget doc still says ≤120 draw calls and ≤150k visible triangles (Quest-1 era) while
the Dec 11 budget task used 250 / 1M; PR #131 already listed this as an open decision. Characters
should be measured, not fitted to either number.

---

## 7. How it plugs into Forge V2 hero evidence

The templates already have `creature` and `companion`. Add one **`character` template** (hero NPC and
worker share it, with a `role` param) and a few **performance requirements** that every animated
character class can opt into. Same rules as today: numbers come from tests or exports, never from a
framework's own verdict; Terry's headset verdict closes the asset.

| Requirement | Reads | Provisional check |
|---|---|---|
| `rig.performance_sockets` | Export report socket list | `SOCK_head_gaze`, `SOCK_voice` present (+ grips for hero) |
| `animation.performance_clips` | Export clip roles | `idle_base`, `breath_add`, `glance_ack`, ≥1 gesture with a `STROKE` marker |
| `animation.additive_base_match` | Export report | Additive first frames match `idle_base` within tolerance |
| `performance.gaze` | PlayMode category `<assetId>.Performance`, `hero.*` properties | `maxContinuousPlayerGazeSeconds` ≤ profile holdMax (≈3.3 s from P6); `gazeTokenViolations` = 0; `glanceAfterPlayerActionMs` within 200–800 ms; head yaw within clamp |
| `performance.idle_variety` | Same category | No sporadic variant repeats within N cycles; no visible loop seam (frame-diff at loop point) |
| `performance.voice_sync` | Same category | Envelope peak vs audio onset offset ≤ a provisional value (measure what reads right in the headset first) |
| `performance.lod` | Device run log (`ZIPTIDE: PERF_LOD`) | Full-tier count never exceeds the T2 cap; `frame_timing_72` passes with the cast present |
| `acceptance.presence_headset` | Terry, in the headset | Streetscape §7 D: "did a PERSON give it to you?" |
| `acceptance.comfort_headset` | Terry, in the headset | No character felt like it entered personal space or stared |

For **RILL**, the companion template's `gameplay.follow` already checks distance and blocking; add
`performance.lens_gaze` (lens on hands during the W000 beat, on face during lines, never sustained on
face more than holdMax) and `performance.voice_light` (envelope coupling present for every voiced
line, no runtime audio analysis, per LS-3's own test).

For **creatures**, nothing new is required beyond Creature V2 gates; `performance.gaze` can be adopted
per species once the pilot species passes (V2's own rule about promoting gates).

---

## 8. Open decisions for Terry

| ID | Decision | Recommendation |
|---|---|---|
| D-P1 | Keep the standing rejection of facial animation and lip sync for all near humans? | **Yes for now.** Masks are cheaper and safer [P1, P13]. Revisit only for a specific unmasked story character. |
| D-P2 | Dockmaster's goggles: opaque lenses (no eyes, head-only gaze) or visible eyes (blinks + saccades + eye shader)? | **Opaque with a glint.** Visible eyes invite the mismatch P13 warns about. |
| D-P3 | Do posted humans get an upper-body skinned rig (this doc) or stay fully rigid "bob-and-lean"? | **Upper-body rig for the Dockmaster and quay workers only**; rigid for walkers and far crowd. |
| D-P4 | Allow delayed head-tilt mirroring (P11) on the Dockmaster? | Optional; cheap; test in the headset. |
| D-P5 | Approve the proposed clip-role and socket aliases (§5)? | Same process as SpikeStalker's aliases. |
| D-P6 | Add the `character` template and `performance.*` requirements to hero evidence? | Yes, provisional numbers, after T1–T2 run. |

---

## 9. Not verified in this pass

- No Valve Alyx developer-commentary text on Russell, eye contact or facial work could be read (the
  community transcript page returned empty). Valve claims here come from PR #131 sources N28, N29.
- No Batman: Arkham Shadow, Asgard's Wrath 2, Red Matter 2 or Assassin's Creed Nexus source described
  their NPC performance tech; the pages fetched covered environments and team process only.
- No published Quest 3S timings for skinned characters, Animation Rigging constraints, spring bones,
  VAT or uLipSync on Android. All costs above are "measure on device".
- The capture frame rate in Lee et al. [P3] was not extracted; their inter-saccade intervals are given
  in frames.
- Whether Meta's body-tracking retargeting can be recorded into clips for NPC performances (a possible
  cheap "headset mocap" route) is not documented on the pages read [P26].
