# 06 · Roadmap, ranked opportunities, failure modes, rejected approaches, Forge V2 lessons

**Pilot 64, section 7.** Labels as in `01`. Every step below is a proposal; nothing merges without
Terry's review, and nothing touches the live Unity project from this PR.

---

## 1. Implementation roadmap

Each stage ends in a check that a later stage can trust. Owners are suggestions; lane ownership in Unity
is decision D2.

| Stage | What | Done when | Suggested owner | Needs |
|---|---|---|---|---|
| **P0 (this PR)** | contracts, validator, motion checker, 21 fixtures, Blender demo, docs | `selftest` 21/21, `validate-interaction` 8/8, unit tests green | cloud Claude | — |
| **P1 Contract review** | Terry and the editor owner read the Dispatch contract; fix socket positions against the real W001 Dispatch Hall | sockets measured from the scene, validator still green | editor owner | D1, D7 |
| **P2 Package** | add `com.unity.animation.rigging` to the project | CI compiles; nothing else changes | editor owner | **D3** |
| **P3 Data in Unity** | SOs for verb, object, profile; importer from the JSON (or JSON exported from SOs) | EditMode tests round-trip the Dispatch contract | editor owner | **D6** |
| **P4 Runner (pure core)** | `StationRunner` state machine: reserve slot, step, interrupt, power fail, leave, resume | EditMode tests replay the Dispatch routine with injected events | editor owner | P3 |
| **P5 First clips** | Blender script generates first-pass `catch`, `extract`, `inspect`, `stamp`, `route` clips for the humanoid upper body from the contract; hand polish on inspect and press | every clip passes `motion_qa_check.py` on export | PC Claude (character assets, per GPT's brief) | P1 |
| **P6 Contact rig** | Two Bone IK ×2, Multi-Parent tool attach, Multi-Aim gaze; targets from the current phase | Unity editor bake of one Dispatch cycle passes the checker | editor owner | P2 to P5 |
| **P7 Headset pilot** | one clerk at Dispatch, seated and standing; interrupt, power fail, leave | Terry's call on feel; M1, M2, M5, M6 measured | Terry | P6 |
| **P8 Second body** | `humanoid_short` and one generic-rig resident on the same station | editor bake passes, no new clips | editor owner + PC Claude | P7 |
| **P9 Trades** | two more stations from `trades.interactions.json` (suggest trade counter, junction panel) | no new verbs; clips only for new verbs if any | all | P8 |
| **P10 Creatures** | one archetype (suggest `skittering_swarmer` for PR #137's Toxic Venice) with procedural legs | hexapod editor bake passes; M3 measured | editor owner | P2 |

## 2. Ranked opportunities (quality gained × labour saved)

Scores are judgement on a 1 to 5 scale [INF]; the ranking is the product.

| Rank | Opportunity | Quality | Labour saved | Why |
|---|---|---|---|---|
| 1 | **Contact IK at contract sockets** | 5 | 5 | Fixes the defect players see most (missed hands, floating tools) and lets one clip serve every station and body (fixture 07 shows why retargeting alone fails) |
| 2 | **Verb library + bodies + personalities as data** | 4 | 5 | 19 verbs covered 8 stations with no new verbs; personalities change timing for free (Blender demo: 62 vs 80 frames from one verb) |
| 3 | **Motion checker on every export** | 4 | 4 | Catches slides, pops, penetration, missed contacts and stretch in seconds, before a headset session (it caught two real generator bugs in the Blender demo) |
| 4 | **Contingent gaze from phase data** | 5 | 3 | Cheapest "alive" cue (PR #132 evidence); the verb already says where to look |
| 5 | **Interrupt and resume state machine** | 4 | 3 | The player feels noticed; one shape serves workers and creatures |
| 6 | **Procedural creature legs per archetype** | 4 | 4 | Non-humanoids without keyframing every case; Tripo gives most rig types only one walk (PR #122) |
| 7 | **Contract-driven first-pass clips in Blender** | 3 | 5 | Demonstrated; turns a socket list into a playable first pass |
| 8 | **Animation LOD and culling** | 2 | 3 | Keeps the frame budget as the hall fills |
| 9 | **Approach and exit by target matching** | 3 | 3 | `Animator.MatchTarget` lands the stand pose exactly from one clip |
| 10 | **Mixamo/AccuRIG base idles** | 2 | 3 | Free filler for generic motion |
| 11 | **Markerless capture (FreeMoCap) of Terry's own gestures** | 3 | 2 | Licence-clean; quality unproven; D5 |
| 12 | **Motion matching** | 4 | 1 | Rejected for now (§4) |

## 3. Failure modes to watch

| Failure | How it shows | Guard |
|---|---|---|
| Retarget without contact IK | hands hover near sockets; props snap into hands | fixture 07; contact IK (rank 1) |
| Sockets placed by eye in the level | a station that no body can reach | `validate-interaction` before animating; it caught the galley exchange 1 cm out of the tall creature's reach |
| Long uninterruptible phases | the worker ignores the player | budget check (`slow_interrupt_response`) |
| Ownership drift | a tool held by two hands, or never put back on leave | ownership simulation (`ownership_conflict`, `tool_without_dock`) |
| Slow skates | feet creep while the player watches a worker | drift test, not speed (fixture 21) |
| Thresholds that are not calibrated | false alarms or misses on real assets | everything is provisional; M5 calibrates hand gaps with Terry |
| Rounding and compression | marginal calls flip (fixture 07 gained a collider finding at millimetre rounding) | keep exports at 0.1 mm; check after Unity compression with an editor bake |
| Blender IK pole setup | wrist stops short of the target on every frame | Blender demo trap; check the export |
| A checker pass taken as quality | "it passed, ship it" | reports carry limits: feel, timing and appeal need the headset |
| Lane conflict | two agents build two runtimes | D2 before P3 |

## 4. Rejected approaches (for now) and why

| Approach | Why not now | Revisit when |
|---|---|---|
| **Motion matching** (For Honor, TLOU2 [PF1, PF6]) | needs a large locomotion database; memory grows linearly with data [PF7]; posted workers barely walk; no motion-matching package in the project | walking NPCs are approved (D1) and a mocap library exists |
| **Learned motion matching / neural controllers** [PF7] | training data and engineering we do not have; Quest CPU unknown | never for this team size, unless a licensed package appears |
| **Per-combination bespoke clips** | N × M × K clips; does not scale past a few stations | — |
| **Physics-driven active ragdoll characters** | Quest CPU, tuning cost, and the freedom contract (bodies that push) | a specific creature needs it |
| **SMPL-based video or text to motion for shipped content** | SMPL-X licence prohibits commercial products [PF20]; GVHMR licence non-commercial [PF21] | a commercial SMPL licence is bought (D5) |
| **Face rigs and lip sync** | standing rejection (§4.4); masked cast | Terry lifts it |
| **Walking humanoid crowds with walk-cycle sets** | standing rejection (§4.4) | D1 |
| **A universal "motion quality score"** | same stance as PR #138: narrow measurable questions only | — |
| **Paid IK assets (Final IK)** | no paid services; Animation Rigging is enough | — |

## 5. Forge V2 lessons

Also as data in `docs/production/performance_forge/forge_v2_lessons_pilot64.json` for GPT's local
`lessons.json` (format there is GPT's; this file uses a neutral shape).

1. **Contacts come from the contract, not the clip.** The clip author never decides which socket a hand
   touches; the verb and station do, and the checker derives the expectation.
2. **Retargeting preserves pose, not contact.** Always solve contact at runtime; never accept a
   retargeted clip without an editor bake check.
3. **Every verb phase declares interruptible, checkpoint and ownership.** Without them a station cannot
   respond to the player or be left safely.
4. **Validate stations before animating them.** Reach, bodies, power branches and docks are static
   questions; answer them in seconds.
5. **Measure drift for planted feet.** Per-frame speed thresholds miss slow skates.
6. **Check twice: the export and the runtime.** The export finds authoring errors; the editor bake finds
   IK and placement errors.
7. **Licences of body models outrank code licences.** An MIT repo that needs SMPL is not shippable.
8. **Keep the human for taste.** The checker answers physics; the headset answers feel.
