# 02 · A universal interaction system

**Pilot 64, section 2.** How different characters operate different equipment without bespoke animation
for every combination. Worked example: Dispatch. Same system shown on cooking, welding, salvage, loading,
trading, repair and medical assistance. Labels as in `01`. Status: **proposal, contracts and validator
working offline; nothing in Unity.**

Files: `docs/production/performance_forge/contracts/` (`action_library.json`, `performer_profiles.json`,
`dispatch_station.interaction.json`, `trades.interactions.json`, `interaction_contract.json`).
Validator: `python3 tools/motion_qa_check.py validate-interaction` (8 of 8 stations consistent).

---

## 1. The idea in one paragraph

Split every interaction into three things that vary independently: **the object** (where its sockets,
grips and docks are, what it needs power for, how a worker approaches and leaves), **the verb** (catch,
extract, inspect, stamp, route, weld_seam, lift_two_handed: phases with contacts, gaze, timing,
interruptibility and ownership changes) and **the body** (height, reach, hands, dominant side, posture,
tempo). Clips are authored once per verb phase per body type. The object supplies contact targets at
runtime, IK puts the hands and feet on them, and the personality layer changes timing. N objects × M
bodies × K personalities need **verbs × body types** clips, not N × M × K. This is the smart-object
pattern (Unreal Smart Objects [PF9]; The Sims' advertised interactions [PF27]) plus contact correction
(Animation Rigging [PF11, PF12]) plus target matching (Unreal Motion Warping [PF10]; Unity
`Animator.MatchTarget` [PF17]).

## 2. The three contracts

### 2.1 Verb (`ziptide.action_library/1`)

A verb has typed **params** (`socket`, `prop`, `tool`), required **effectors** (`hand_dominant`,
`hand_support`, `hands_both`, `head`, `body`, `mouth`, `manipulator`), and **phases**. Each phase has:

| Field | Meaning | Used by |
|---|---|---|
| `contacts` | effector + target (`param` socket or `param@grip` frame) + kind (`grip` holds for the window, `touch` lands at least once) | IK targets at runtime; derived contacts in the motion checker |
| `gaze` | which param the head looks at (`player`, `none`, `ahead` allowed) | PR #132's GazeController |
| `durationS` | [min, max] at tempo 1.0 | personality layer; response-budget check |
| `interruptible` | false = finishes before attending the player | interrupt state machine; budget check |
| `checkpoint` | safe place to resume after interrupt, power loss or return | resume logic; validator requires at least one |
| `takes` / `releases` / `transfers` | ownership changes (one owner per item) | ownership simulation in the validator; tool attach at runtime |
| `at` | the socket where a prop or tool contact happens (for static reach) | validator |
| `tags` | `anticipation`, `contact`, `impact`, `follow_through`, `settle`, `glance` | clip authoring brief; procedural accents |

19 verbs cover all eight stations in this PR. **No station needed a new verb** after Dispatch's five
plus the generic set (fetch_tool, stow_tool, use_tool, pick, place, operate, receive, hand_over,
touch_check, don, doff, lift_two_handed, set_down_two_handed, weld_seam).

### 2.2 Body (`ziptide.performer_profiles/1`)

Four bodies: `humanoid_adult`, `humanoid_short`, `biped_creature_tall`, `service_drone_one_arm`. A body
lists `shoulderHeightM`, `shoulderHalfWidthM`, `armReachM`, `leanReachM` (extra reach by bending at the
hips for targets below the shoulder), `minReachYM`, `postureDropM` per posture (crouch, kneel), `hands`
and `dominant`. **Personalities** are separate: `brisk_veteran`, `careful_rookie`, `tired_night_shift`
scale tempo, anticipation, overshoot, settle time and glance rate. Numbers are design values for static
checks, not measured anthropometry [INF].

### 2.3 Object (`ziptide.interaction_object/1`)

Sockets (object space: origin on the floor at the stand point, +Z toward the work, +Y up), props and
tools with grip frames and docks, **slots** (stand pose, posture, approach, exit, compatible bodies), a
**routine** of verb steps with bindings, and **events**: `player_interrupt` (response + `maxResponseS`),
`power_fail`, `leave`, `return`.

## 3. Dispatch, worked end to end

**The station** (`dispatch_station.interaction.json`): tube mouth `tube_out` (powered), `inspect_point`
in the lamp, `stamp_pad`, `stamp_dock`, `carrier_rack`, send tube `route_in` (powered), `exchange` across
the counter, `tray`, and an `exit` door behind the counter. Props: `carrier` (cylinder: grip `grip_mid`,
`cap`) and `slip` (card: `edge`). Tool: `stamp` (`handle`). Slot `clerk`: standing, faces the stamp pad,
torso turns before the arm past 35°, bodies adult, short, tall creature.

**The routine**, with what the body does in each phase:

| Step | Verb.phase | Effector → target | Gaze | Interruptible | Ownership |
|---|---|---|---|---|---|
| catch | anticipate | (none, hand rises toward the tube) | tube_out | yes | |
| | receive | dominant grips carrier@grip_mid at tube_out | carrier | **no, ≤0.3 s** | takes carrier |
| | settle ✓ | dominant keeps grip | carrier | yes | |
| extract | present | dominant grips carrier at inspect_point | carrier | yes | |
| | open | support touches carrier@cap | carrier | yes | |
| | pull | support grips slip@edge | slip | **no, ≤0.4 s** | takes slip (support) |
| | park ✓ | dominant touches carrier_rack | rack | yes | releases carrier |
| inspect | raise | support grips slip at inspect_point | slip | yes | |
| | read ✓ | support holds; personality shows here | slip | yes | |
| stamp | lay | support touches stamp_pad | pad | yes | releases slip |
| | fetch | dominant grips stamp@handle at dock | dock | yes | takes stamp |
| | windup | (anticipation) | pad | yes | |
| | press | dominant: grip stamp + touch pad | pad | **no, ≤0.2 s** | |
| | lift ✓, stow, pick ✓ | dominant to dock; support grips slip on pad | dock, slip | yes | releases stamp; takes slip |
| route | grab | dominant grips carrier at rack | rack | yes | takes carrier |
| | insert | support touches carrier@cap | carrier | yes | releases slip |
| | send | dominant touches route_in | route_in | **no, ≤0.35 s** | releases carrier |
| | watch ✓ | follow-through | route_in | yes | |

✓ = checkpoint. The validator confirms every binding resolves, every listed body reaches every contact
from the slot, the longest uninterruptible run is 0.4 s against a 1.5 s budget, ownership is consistent
(nothing held at the end of the loop), every powered socket has a `power_fail` response, and the stamp
has a dock to go back to when the clerk leaves.

**The player interrupts** (walks up, waves, offers an item at `exchange`): the current phase finishes if
it is uninterruptible (never more than the budget), a glance lands within 0.3 s, head then torso turn,
mutual gaze holds about 2 to 3 s (PR #132 P6: 3.3 s mean preferred), then the clerk resumes at the verb's
`resumeFrom` checkpoint. If the player offers a slip, `receive` then `hand_over` run on the same slot.

**Power fails** (relay goes down): any step bound to `tube_out` or `route_in` stops at its next
checkpoint; held items go to their docks; the `wait_power` idle runs (tap the dead tube, look up at the
lights, glance at the player, sag). When power returns the interrupted step resumes from its checkpoint.

**The clerk leaves** (shift end, story beat): finish or abort to the nearest checkpoint, stow the stamp
on `stamp_dock` and the carrier on `carrier_rack`, then walk to `exit`. Leaving never crosses the
player's side of the counter (freedom contract). Under the standing rejection of walking humanoids
(`CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.4) the exit is one authored step-and-turn clip through a door
behind the counter, not a walk-cycle set; see decision D1 in the README.

**Why it generalises:** the clerk's clips are `catch.*`, `extract.*`, `inspect.*`, `stamp.*`, `route.*`
for a humanoid upper body. A second Dispatch station with the tube on the left, a 1.55 m clerk, or a
two-metre resident with its own generic rig reuse every one of them: IK lands the hands on the new
sockets, the Humanoid Avatar retargets the poses, and personality changes the timing.

## 4. The same system, seven more trades

All seven validate with no new verbs (`trades.interactions.json`).

| Station | Verbs (in routine order) | What is new about it | What the validator caught while authoring |
|---|---|---|---|
| Galley stove (cooking) | fetch_tool, use_tool (stir), pick, place, stow_tool, pick, hand_over | powered burner, serve to the player | The tall creature's support hand was 0.96 m from the exchange (limit 0.95 m): dropped from the slot until the exchange moves 5 cm |
| Weld bench (welding) | don (mask), fetch_tool, weld_seam, stow_tool, touch_check, doff | a wearable the head owns; an uninterruptible run (≤1.2 s, inside budget) | nothing |
| Scrap heap (salvage) | fetch_tool, use_tool (pry), stow_tool, lift_two_handed, set_down_two_handed | crouch posture, heavy two-handed load | crouch only for bodies with a crouch drop |
| Crate stack (loading) | operate (brake), lift_two_handed, set_down_two_handed, operate | heavy load sets down before attending the player | the one-armed drone cannot do two-handed verbs (unit test) |
| Trade counter (trading) | receive, inspect, place, pick, hand_over | player-initiated exchange both ways | nothing |
| Junction panel (repair) | operate (latch), fetch_tool, use_tool (spanner), stow_tool, operate (test switch) | four bodies including a fully procedural one-armed drone | using a tool nobody fetched fails `tool_not_held` (unit test) |
| Clinic cot (medical) | touch_check (pulse), fetch_tool, use_tool (dose), stow_tool, pick, hand_over | kneel posture; the patient is a second, synchronised actor | nothing |

**Synchronised actors.** Hand-offs (clerk to player, medic to patient) are one phase boundary with an
ownership transfer and a meeting point. The motion checker verifies the meeting (`handoff_gap`), the
ownership swap (`handoff_owner_mismatch`) and that the prop does not teleport (`handoff_prop_jump`).
A paired actor (the patient) plays its reaction clips on the same phase markers; its sockets ride on its
pose, so contact targets move with it [REC].

## 5. Runtime architecture for Unity (proposal for the editor owner)

Nothing here is built. It is the shape the contracts were designed for, using only what Unity 6000.2
ships plus the Animation Rigging package (not yet in `Packages/manifest.json`: decision D3).

| Piece | Responsibility | Unity building block |
|---|---|---|
| `ActionDefinition` SO | one verb, imported from `action_library.json` | ScriptableObject (repo rule: data is SOs, resolved by string id) |
| `InteractionObjectDefinition` SO + `InteractionObject` MB | sockets as child transforms named by id; slots; routine; events | MonoBehaviour on the station prefab; sockets are Transforms |
| `PerformerProfile` SO | body + personality | ScriptableObject |
| `StationRunner` | owns the slot reservation, steps the routine, handles interrupt, power, leave, resume | plain C#, pure-core testable (repo law "pure-core-first"); emits phase events |
| Animator (one controller per body type) | plays `verb.phase` clips; per character an `AnimatorOverrideController` | Mecanim; repo V2 rule: no per-species controller web |
| Contact rig | Two Bone IK per arm with target = current contact socket or grip frame; Multi-Parent for tool attach; foot lock | Animation Rigging Two Bone IK, Multi-Parent, Multi-Aim [PF11, PF12] |
| Approach and exit | warp the last 0.3 to 0.5 s of the approach clip onto the slot stand pose | `Animator.MatchTarget` [PF17] |
| Gaze | target from the phase's `gaze`, player events from the interrupt layer | PR #132's GazeController |
| Phase markers | clip events at phase boundaries; the runner advances on them | AnimationEvents or normalised-time thresholds |
| LOD governor | contact rig and gaze only on the near tier; far tier plays baked clips | PR #132 `PerformanceLodGovernor`; `Animator.cullingMode` [PF15] |

**Ownership.** GPT's Pilot 63/64 briefs say GPT owns Unity integration; `CLAUDE.md` says the PC Claude
session owns the Unity editor. This PR does not resolve that (decision D2).

## 6. What this saves (estimate, not measured)

For 8 stations × 3 bodies × 3 personalities, bespoke clips would be 72 routine sets. Under this system the
clip budget is the verb phases per body type: about 60 phases across 19 verbs, for 2 rig types (Humanoid
Avatar shared by humans; one generic creature rig), plus approach, exit and wait-power idles. Roughly
**130 short clips instead of 72 full routines**, with most new stations needing **zero** new clips
[INF: a count, not a production measurement].
