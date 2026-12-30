# 01 · What makes movement convincing

**Pilot 64, section 1.** What the strongest documented work says about believable movement, filtered for
a tiny team shipping on a standalone Quest 3S. Labels: **[FACT-DOC]** official documentation · **[DEV]**
developer talk or testimony · **[STUDY]** academic or measured · **[MEAS-LOCAL]** measured by this PR's
prototype on synthetic data · **[INF]** this research's inference · **[REC]** recommendation. Source IDs
`PF*` are in `SOURCES.md`.

**What this file does not repeat.** PR #132 `aaa_production/04_BELIEVABLE_CHARACTERS.md` already covers
gaze timing, saccades, blinks, listener nods, breathing, gestures, faces, the L0 to L5 layer stack and the
five NPC tiers, with sources. PR #131 `living_world/02` covers NPC tiers, stations and bark tables. This
file is the *physical* layer under both: contact, weight, timing and transitions.

> **How sources were used.** For GDC talks this pass confirmed the session listing (title, speaker,
> vault page). The summaries of what the talks teach are the widely reported core ideas, not a fresh
> transcript read, and are labelled **[DEV, listing verified]**. Documentation pages marked "page read"
> in `SOURCES.md` were read in this pass.

---

## 1. The short answer

Players forgive stylised bodies. They do not forgive **broken physics of contact**. A hand that misses
the handle, a foot that skates, a tool that floats a centimetre off the palm or a body that pops between
two clips reads as fake at any art level, and in VR the player is close enough to see it at 0.5 to 1.5 m
in stereo. What reads as alive is, in order of cost:

1. **Contact holds.** Feet stay planted while weight is on them; hands land on the exact handle; tools
   stay in the hand; hand-offs meet. This is mostly IK at known sockets, not more animation.
2. **Timing tells intent.** A windup before every action (anticipation), a settle after (follow-through),
   and a tempo that differs by character. This is phase timing data, not new clips.
3. **Weight shows in transitions.** Starting, stopping and turning carry momentum; heavy things load
   before they lift. This is short transition clips plus warping the root to the real target.
4. **Attention is contingent.** The head looks where the work is and at the player at the right moment
   (PR #132 covers the evidence). This is a look-at layer driven by the same phase data.
5. **Interruptions resolve.** The character stops at a sensible point, attends, and resumes where it
   left off. This is a small state machine with checkpoints.

None of these needs motion matching, mocap volume or a face rig. All five can be driven from one data
contract per verb, which is what section 2 (`02_UNIVERSAL_INTERACTION_SYSTEM.md`) builds.

## 2. Technique by technique

| Technique | What it is | What it buys | Evidence | For ZIPTIDE |
|---|---|---|---|---|
| **Animation layering** | Base clip plus additive or masked layers (breathing, carry, flinch, gesture) | Many states from few clips | PR #132 04 §2.5 (N48, P29) [DEV, FACT-DOC] | Already the plan (#132 L0 to L5). Keep. |
| **Inverse kinematics** | Solve a limb so its end lands on a target (two-bone for arms and legs, chain for tails) | Contact without new clips; one clip fits many bodies and many stations | Unity Animation Rigging constraints [PF11, FACT-DOC]; Ubisoft "IK Rig" [PF4, DEV listing verified] | **Core.** Two Bone IK at every socket contact; foot lock while planted. |
| **Contact correction** | Move the clip's contact point onto the real surface (ground height, handle position) at runtime | Clips authored on flat ground and generic props still land on real geometry | GDC "Fitting the World: A Biomechanical Approach to Foot IK" [PF5, DEV listing verified]; Unity blog prop interaction with Multi-Parent and IK targets [PF12, page read] | **Core.** Targets come from the interaction contract's sockets and grip frames. |
| **Motion warping** | Bend the root motion of a clip inside a window so it ends at a target position and facing | Approaches, vaults, catches and exits that land exactly, from one clip | Unreal Motion Warping: warp windows in a montage, named warp targets, skew warp [PF10, page read] | Use Unity's built-in `Animator.MatchTarget` (target matching over a normalised time window with a position and rotation weight mask) [PF17, FACT-DOC listing] for approach to slot, catch and exit. |
| **Smart objects** | The object, not the character, knows how it is used: slots, reservations, animations | One character system works every station | Unreal Smart Objects: "a set of activities in the level that can be used through a reservation system" [PF9, page read]; The Sims' advertised autonomous interactions [PF27, page read] | **Core.** Section 2. |
| **Inertialization** | Blend by decaying the pose offset at the switch instead of cross-fading two live clips | Transitions that keep momentum, and you evaluate one clip, not two | Bollo, GDC 2018 (Gears of War) [PF2, DEV listing verified]; Unreal ships an Inertialization anim node [PF2b, FACT-DOC listing] | Unity's Animator has no inertialization node. Use short cross-fades plus authored transition clips; revisit only if transitions look mushy on device. |
| **Motion matching** | Each few frames, search a large motion database for the pose and future trajectory that best fits the input | Very natural locomotion from unedited mocap | Clavet, GDC 2016 (For Honor) [PF1, DEV listing verified]; Mach, GDC 2021 (The Last of Us Part II) [PF6, DEV listing verified]; memory "generally scales linearly with the amount of data", which Learned Motion Matching was built to fix [PF7, page read] | **Rejected for now** (see `06_ROADMAP_OPPORTUNITIES_FAILURES.md` §4): needs a big locomotion database ZIPTIDE does not have, posted workers barely walk, and no first-party Unity package is in the project. |
| **Procedural animation** | Motion computed from rules (feet find the ground, body follows feet, chains follow a path) | Non-human creatures without keyframing every case | Rosen, GDC 2014 "An Indie Approach to Procedural Animation" (Overgrowth) [PF3, DEV listing verified]; Rain World's procedural creatures [PF8, DEV listing verified]; PR #134 notes B (spider reference, sphere-cast foot targets, per-leg IK) | **Core for creatures** (`04_CREATURES_AND_COMBAT.md`). |
| **Anticipation and follow-through** | A counter-move before an action and an overshoot and settle after | Intent is readable before the action lands; weight is felt after | Classic animation principles; PR #132 04 cites game practice [INF] | Encoded as phase tags (`anticipation`, `follow_through`, `settle`) with per-personality scales. |
| **Weight transfer and foot planting** | Hips over the stance foot, foot locked while loaded, lean into acceleration | Bodies that feel heavy and grounded | Contact correction sources above [DEV]; this PR's foot checks [MEAS-LOCAL] | Foot lock + hip drop on the near LOD tier only. |
| **Gaze** | Head and eyes look where attention is | The single cheapest "alive" cue | PR #132 04 §2.1 to §2.3 [STUDY] | Gaze target per verb phase (`gaze` field), handed to #132's GazeController. |
| **Breathing, idles, gestures** | Low-amplitude loops and sporadic idle breaks | Not a statue | PR #132 04 §2.5, §2.6 | Unchanged; driven by personality (`tired_night_shift` breathes heavier, settles longer). |
| **Interruptions and recovery** | Stop at a sensible point, attend, resume | The player feels noticed, not ignored | Smart object reservations and claim states [PF9]; this PR's checkpoint rule [INF] | Every verb declares interruptible phases and a resume checkpoint; the validator checks the response budget. |
| **Nonverbal personality** | The same action performed differently (tempo, size, hesitation) | Many characters from one clip set | [INF], supported by #132's evidence that contingent timing matters more than detail | `personalities` in `performer_profiles.json`: tempo, anticipation scale, overshoot, settle time, glance rate. |

## 3. What actually makes movement convincing (the synthesis)

**Contact before detail.** In this PR's synthetic tests the defects that a whole-motion glance misses are
the contact ones: a foot drifting 7.8 cm over 14 frames produced only **one** frame above the published
0.2 m/s foot-skate speed threshold, while accumulated drift caught it at 2.6 times the 3 cm limit
[MEAS-LOCAL, fixture 21; threshold source PF19]. Slow skates are the ones players see in VR (they stand
still and watch the worker), and per-frame speed metrics under-report them. The checker therefore uses
drift as the failure test and keeps the speed ratio as a calibration number only.

**Retargeting keeps the pose, not the contact.** Replaying an adult clip on a 1.55 m body kept every
pose and missed five of seventeen contract contacts by 7 to 15 cm, and the stamp visibly snapped into the
misplaced hand [MEAS-LOCAL, fixture 07]. Unity's Humanoid retargeting is muscle-space by design [PF18,
FACT-DOC listing]; it cannot know where the stamp dock is. Contact must be solved at runtime against the
station's sockets. This is the single most important architectural fact for "many characters, many
stations" [INF].

**Timing is data.** A brisk veteran and a careful rookie can share every clip if phase durations,
anticipation size and settle time are parameters. The verb library stores `durationS` ranges per phase
and the personality scales them [REC].

**Responsiveness is a design constraint, not polish.** If a phase cannot be interrupted, the player waits
through it. The Dispatch contract sets a 1.5 s response budget and the validator fails any verb whose
uninterruptible phases add up past it [REC; budget is inference, untested on players].

**Close range changes priorities.** At counter distance the player sees hands and the object in stereo;
at 10 m they see silhouette and timing. Spend IK, finger poses and secondary motion on the near tier,
and let the far tier be baked clips or vertex animation (PR #132 04 §2.10) [INF].

## 4. What this means for the pipeline

- Author **per-verb, per-phase clips in place** on a generic body and generic props; never per station.
- Put **sockets and grip frames on the objects**; solve contact with IK at runtime.
- Put **timing, interruptibility and ownership in data**, so a validator can check a station before
  anyone animates it, and a motion checker can check the result after.
- Verify contact **offline from exported samples** (this PR's checker), then verify feel **in the headset**.
