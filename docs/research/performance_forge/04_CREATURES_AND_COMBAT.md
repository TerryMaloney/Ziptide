# 04 · Creatures and combat

**Pilot 64, section 4.** Extending the system to non-human anatomy and fights. Labels as in `01`.
Contract: `docs/production/performance_forge/contracts/movement_archetypes.json` (seven archetypes).

**Builds on.** PR #122 (why the droid moves like a toy: no Animator, no clips, sine-wave Forge gait,
position written directly), PR #124 (`hero_morphology.json` body plans and clip roles, Terry-approved
aliases AimAnticipation, Discharge, Settle, Hit), `BESTIARY_BODY_CONTRACTS.md` (state vocabulary per
creature), `CREATURE_QUALITY_V2_LIFE_LEAP.md` (look-at ≤30° in 8 m, statue LOD past 40 m, contact rig,
spring bones), PR #137 (ambient alien species per world, dodge-aim). This file does not repeat them.

---

## 1. The short answer

Creatures get the same three-way split as workers: **body plan** (from `hero_morphology.json`),
**archetype** (a physical personality with a locomotion recipe and a combat timing template) and
**silhouette** (the art). Locomotion for anything with more than two legs, wings or a spine-chain is
**procedural on the near tier** and baked further out; attacks are short authored clips with a
data-driven telegraph. The motion checker verifies both (fixtures 20 and 21: a hexapod with no authored
contacts, contacts found from foot height).

## 2. Seven archetypes (personality first, anatomy second)

| Archetype | Feels like | Weight | Tempo, anticipation, overshoot | Locomotion recipe | Combat timing (windup / strike / recover, s) [INF] |
|---|---|---|---|---|---|
| `skittering_swarmer` | nervous, quick, many legs | light | 1.4 · 0.6 · 0.15 | tripod gait, raycast feet, two-bone IK per leg, body from foot plane; floor, wall, ceiling | 0.3 to 0.45 / 0.08 to 0.15 / 0.4 to 0.7 |
| `armored_charger` | a bull: slow to start, impossible to stop | heavy | 0.75 · 1.6 · 0.35 | walk, trot, gallop; lean into turns; 3-stride braking with an authored skid | 0.8 to 1.2 / 0.6 to 1.5 / 1.2 to 2.0 |
| `wall_clinger` | patient, still, then sudden | medium | 0.6 · 1.0 · 0 | 12 anchor feet on the wall plane | 0.3 (canon seam split) / 0.2 to 0.3 / 0.8 to 1.2 |
| `hover_drone` | buzzy, bobbing, mechanical | light | 1.1 · 0.9 · 0.2 | critically damped spring, bank from lateral acceleration, rigid parts | 0.5 to 0.8 / 0.1 to 0.2 / 0.5 to 0.9 |
| `stalking_biped` | deliberate, scanning | medium | 0.9 · 1.2 · 0.1 | stride matched to speed, foot lock, hip drop, turn-in-place clips | 0.45 to 0.7 / 0.12 to 0.25 / 0.6 to 1.0 |
| `glider_flyer` | swooping | light | 1.0 · 0.8 · 0.25 | flap or glide by climb rate, bank, warped landing to a perch | 0.6 to 0.9 / 0.2 to 0.3 / 0.6 to 1.0 |
| `slithering_serpent` | coiled, sudden | medium | 0.8 · 1.4 · 0.05 | follow-the-leader chain on the head's path | 0.6 to 1.0 / 0.1 to 0.2 / 0.8 to 1.2 |

Canon anchors: Dredge-Bull's 1.2 m closest approach and overshooting charge, Husk-Molter's 0.3 s seam-split
telegraph (both `BESTIARY_BODY_CONTRACTS.md`). Everything else is a starting value to tune in the headset.

## 3. Procedural legs, climbing, flying

- **Legs.** Each leg has a home point under its hip; when the foot strays past a step radius and its gait
  partner is planted, it lifts and arcs to a new home ahead along the velocity. Feet are placed by a
  ground ray; the body's height and tilt follow the average of the planted feet. This is the recipe in
  PR #134 notes B's spider reference and in Rosen's procedural talk [PF3, DEV listing verified]. The
  checker's foot rules apply unchanged: a procedural foot that slides while "planted" fails `foot_slide`.
- **Climbing.** Same legs, with the up-vector set by the surface normal under the body; wall-to-floor
  transitions rotate the up-vector over about 0.2 s [INF].
- **Flying.** A spring-damper follows a target point; bank comes from lateral acceleration, pitch from
  climb rate; take-off and landing are short clips with the last 0.3 to 0.5 s warped onto the perch
  (`Animator.MatchTarget` [PF17]).
- **Serpent and tails.** A chain follows the head's recorded path at fixed segment spacing; no physics.

## 4. Combat: telegraph, impact, stagger, death and recovery

| Beat | Rule | Driven by |
|---|---|---|
| **Telegraph** | pose + sound + light before every hit, never shorter than 0.3 s (longer for heavier archetypes); the hit lands only after the windup clip's marker | `attack_windup` clip + `windupS` range; repo rule "every attack has pose + sound + light before it lands" (PR #122 §4) |
| **Strike** | short, fast, with an `intentWindows: strike` mark so the checker allows the acceleration | `attack_strike` clip |
| **Recover** | long enough to punish; the creature is readable as vulnerable | `attack_recover` clip + `recoverS` |
| **Impact** | additive flinch by hit direction on light hits, whole-body on heavy | `hit_react` additive layer |
| **Stagger** | breaks the current attack, full body, archetype-specific (swarmer flips, charger kneels, drone spins and drops) | stagger clip; interrupt rule like the worker's checkpoints |
| **Pursuit** | approach to a standoff distance, circle, close for the strike; never end a move inside 1.2 m of the headset; never more than 2 attackers at once | archetype `pursuit` + shared limits |
| **Disable, death, recovery** | non-lethal disable by default (curl, drop, kneel), optional recovery if not finished | `stun_loop`, `defeat` roles |

**Interruption is the same problem as at Dispatch.** A creature mid-attack that is stunned is a verb
interrupted at a phase; recovery resumes from a checkpoint. One state machine shape serves both.

## 5. What the motion checker adds for creatures

- Foot rules work without authored contacts: contacts come from foot height (the Kimodo rule [PF19]),
  and slow skates are caught by drift (fixture 21: 7.8 cm drift with 1 of 14 frames over the speed
  threshold) [MEAS-LOCAL].
- `qaOverrides` per archetype (a charger may drift 5 cm while braking; a swarmer's feet may accelerate
  harder) keep the thresholds honest per body.
- Joint hinges (`expectSign`) catch knees bending the wrong way after a retarget.
- `intentWindows: strike` keeps fast attacks from reading as jitter.

## 6. Not verified in this pass

No creature archetype timing was tested on players or in the headset. No Quest cost was measured for
procedural legs (§5 of `05_VR_AND_PERFORMANCE.md` lists the measurement).
