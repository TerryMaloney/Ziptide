# 07 · Production specifications (Pilot 62)

**Status:** RESEARCH ONLY, 2026-12-29. These are build-ready *proposals*: data shapes, numbers and
acceptance checks for the top 30 (`06_TOP_30.md`). No runtime code is changed by this pack.

**Value labels.** **[SRC id]** the number comes from that source (with its own hardware and sample).
**[HYP]** a starting value proposed here, to be tuned in playtest; no source measured it. Every [HYP]
value has a test that can move it.

**Ownership.** Each spec names the system it extends. None adds a parallel system: RILL stays in
`RillLineAuthor` / `RillCompanion`, the first hour stays in `docs/first_hour/` and `FirstHourDirector`,
saves stay in `PlayerProfile`, level evidence stays in Game Forge V2 route reports.

---

## SPEC-1 · RILL speech governor (top 30 #2, #5)

**Prerequisites (GPT, before any new lines):**
1. Write `RILL_SAID_<id>` when a line **finishes delivering**, not when it is queued. Today a queued
   line that is later dropped would be latched as said for the whole save (repo: `RillCompanion.cs`
   `EnqueueMatching`, `EnqueueGateLine`, `SayById`).
2. Persist pending follow-ups as `(flag, crossingsRemaining)` in `PlayerProfile`
   (`COMPANION_MEMORY.md` §5 open item).
3. Expose one read-only `PlayerLoadState`: `combat`, `traversal` (climb / zipline / vehicle / airborne),
   `precisionHands` (socketing, tuning), `speechNearby` (NPC or Cal line within 8 m), `revealUntil`
   (time), `lastGripRelease`, `lastSocketSnap`.

**Per-line metadata (added to `RillLine`, authored in `RillLineAuthor`):**

```json
{
  "id": "w001_relay_seed",
  "tier": "S1",
  "durationSec": 3.4,
  "expiresAfterSec": null,
  "expiresOnFlag": null,
  "maxDelaySec": null,
  "topic": "relay",
  "requiresQuiet": true,
  "emotional": false,
  "resumeBridgeId": null,
  "worldCueTarget": "relay_panel_A"
}
```

**Tiers** (02 §8.1): S0 safety (≤ 2 s, interrupts S2–S5, expires in 2 s) · S1 story-critical (waits
for a quiet window, never expires) · S2 responsive to the player's own act (plays within 4 s at a task
boundary or drops) · S3 assist (hint ladder or requested scan only) · S4 ambient (quiet window
≥ duration + 3 s, budgeted) · S5 non-verbal (always allowed unless it blocks the task).

**Suppression (hard rules):**

| `PlayerLoadState` | Allowed | Everything else | Basis |
|---|---|---|---|
| combat | S0; combat barks ≤ 1.5 s, ≤ 1 per 10 s [HYP] | S1 deferred; S2 non-combat and S4 dropped | R1, R14 |
| traversal | S0 only | Deferred until landing + 1.5 s [HYP] | R14, R33 |
| speechNearby | nothing | Wait; S2 may drop | Overlap is never acceptable [HYP] |
| precisionHands | S5 only | Deferred to grip release or socket snap | R33 (task boundaries) |
| reveal | nothing for 10 s [HYP] | Deferred | #132 03 P1–P3 |

**Budgets [HYP, all tuned in playtest]:** ambient gap ≥ 60 s exploring, ≥ 120 s aboard the Scrapper;
per-topic cooldown 10 min; bark variants drawn without replacement, no repeat within 30 min (R35
repetition finding); at most 1 joke per 3 ambient lines, never consecutive, none within 15 s of an
emotional line (R37: jokes after 80% of turns drew "less frequent jokes"); S2 ≤ 1 per 20 s per category.

**Interrupt and resume:** a cut exchange stores `(exchangeId, lineIndex)`; at the next quiet window it
plays `resumeBridgeId` (topic restated in ≤ 6 words), then continues from the cut line (R4, God of War).
A cut S4 exchange drops after two interruptions; an S1 never drops.

**Settings:** RILL chatter Quiet (S0–S3) / Normal / Talkative; Hints Off / On request / Standard (R7:
Ragnarök added a reduced-hints option after launch).

**Acceptance:** EditMode tests for each suppression row; telemetry `rill.speech_during_traversal = 0`,
`rill.overlap_events = 0`, `rill.repeat_within_30min = 0`, `rill.lost_once_latch = 0`.

---

## SPEC-2 · Hint ladder (top 30 #6)

| Step | Starts when [HYP] | RILL does |
|---|---|---|
| HL0 | puzzle or machine job volume entered | nothing for ≥ 90 s **and** until ≥ 2 failed attempts or 60 s without a new interaction |
| HL1 | HL0 met | lens turns to the relevant part for 1.5 s, glow on it; no words |
| HL2 | 120 s after HL1, at a task boundary | one line restating a clue the world already showed |
| HL3 | 120 s after HL2 | "has a thought" glow (slow soft pulse, R32); player opts in by palm-up or tap |
| HL4 | player asks | a concrete next step, never the final action (R43: concrete beats abstract) |
| HL5 | player asks again | "Do you want the answer?", then states it; RILL never performs it (R41: 2.61 vs 6.16) |

Progress resets the timers; a solve resets the ladder. RILL never hints optional secrets, mysteries or
caches. The first-hour hesitation cues (`SayById` after a beat's hesitation interval) count as HL2.
**Acceptance:** per puzzle, % solved before any hint (target: majority) and median hint lines ≤ 1, read
from telemetry, not from testers' opinions (R6: Ragnarök testers did not report over-hinting).

---

## SPEC-3 · RILL body and space (top 30 #21)

| Parameter | Value | Basis |
|---|---|---|
| Station | front-side, 0.45–0.7 m from the head, 10–25° off gaze centre, biased toward travel direction | [HYP] scaled from R28–R31 (drone approach front, ~1.2 m) and R12 (Elizabeth goal-side) |
| Never | behind the head, or inside the comfort bubble (#132 LS-3 rule) | R29 (72% uncomfortable with rear approach) |
| Relocation | eased starts and stops; arcs around the head; peak ~0.5 m/s near the face | R28, R29 |
| Look before speaking | lens turns to the target 0.3–0.6 s before the line | R27 (fore-cue), R23 (eyes lead body 0.1 s vs 0.35 s) |
| Acknowledgement | when the player looks at her ≥ 0.5 s she turns to them and bobs once | R30 (student study, low weight) |
| Glow vocabulary | neutral · has a thought (slow soft pulse) · problem (push pulse) · working (ring fill); no red–green pairs; within canon `RillState` colours | R32 (light states raised correct reading 56% → 76%) |
| Distance by memory state | Dormant hovers furthest; each state closer; usefulness never changes | K36 (Trico stays closer as trust grows); R19 (no "cultivation" of usefulness) |
| Clip library | background layer (bob, iris micro-dilation, glow breath) + 8–12 triggered clips + gaze layer | R16 (Wheatley's small reusable puppet library), R23 |
| Palm call | RILL settles on an open palm with a light haptic tick | [HYP] from R18, R20 (Trico, Ico touch) |

**Claude art lane deliverables:** the 8–12 clips (look, double-take, squint, nod-bob, dip, startle,
settle-in-cradle, point-lean, shiver, glow-swell), cradle mesh, and lens/glow material states.

---

## SPEC-4 · The Board (top 30 #11–13)

Data lives beside the Forge route cards (proposed path `docs/production/game_forge/board/`), schema
`ziptide.board/1`:

```json
{
  "schema": "ziptide.board/1",
  "curiosities": [{
    "id": "cur_relay_signature",
    "label": "A handshake older than the city",
    "worlds": ["W001"],
    "campaignThread": "relay_signature",
    "mayResolveInChapter": 3,
    "opensOnResolve": ["cur_cistern_glyphs"]
  }],
  "clues": [{
    "id": "clue_glyph_plate_match",
    "pointsTo": "cur_relay_signature",
    "foundIn": "W002",
    "source": "scan",
    "missable": true,
    "rillLineId": "w002_glyph_match"
  }]
}
```

States per curiosity: `rumored → seen → explored → resolved` (stored as profile flags, `BOARD:<id>=<state>`).
Rules (03 §4.2): ≥ 3 clues from ≥ 2 sources per curiosity; evocative labels; unknown neighbours
show as blank cards; no counters or percentages; the player may pin one curiosity and RILL gives one
diegetic cue on arrival (lens turns toward the region; wrist scanner pitch rises facing it), opt-in only;
deductions confirm in batches; the Board updates only aboard. **Canon guard:** a lint fails any clue whose
resolution would land before `mayResolveInChapter` (Story Bible v2 §3 truth ladder).
First-hour example (inside canon, from `W001_ToxicCity/STORY.md` beat 4 and `W002_DryCistern/README.md`):
the relay's "older than this city" handshake opens a card; W002's glyph plate links to it and the digger
rig log ("the pumps were never for water") opens a new blank card. Nothing is answered in the first hour.

**Art:** card and pin props in one atlas, strings baked or one line renderer, a board frame in salvaged
sheet metal. **Quest cost [INF]:** a few dozen small meshes; updated only aboard.

---

## SPEC-5 · The Scrapper as home (top 30 #15–20)

| Item | Spec | Check |
|---|---|---|
| Safety contract | No enemy spawn markers, damage decals or hazard volumes in `ShipInterior` living volumes (quarters, bunk, shelf wall, galley) in Chapters 0–1; danger only seen through windows | F-HOME-1 static scan |
| Light | Warm interior key; cool exterior through the porthole; threshold light change at the airlock | Capture pair per boarding |
| Homecoming ritual | `HomecomingSequence` = hang tool hook → RILL cradle → manifest lever → 2–3 s rising count → payout chime; each step optional; payout arrives anyway after 60 s or on leaving the bay [HYP] | `homecoming_steps_done/4` ≥ 3 by the third return unprompted [HYP] |
| Permanence | Shelved or placed objects are kinematic in sockets; one object, one place; a lost-and-found crate re-grants anything that leaves the world | F-HOME-3: travel ×3, reload ×3, 0 lost, none moved > 1 mm |
| Ship's voice | Stable base hum; each repair adds one layer (coupler tick after W000, relay hum after W001, hopper rattle after W002) | Fatigue test (#132 06 §9.4) |
| Found music | Player prop plays instrumental tracks found in worlds; every track `musicAuthor ∈ {terry, agent}`, no vocal tag | F-HOME-4 data lint |
| Log plates | Brass plates by the helm count jobs, repairs, gates; tier shown by material (tin → brass → engraved) | Plates read from existing flags |
| Change schedule | ≥ 1 visible change per return for the first three returns, then ≥ 1 per chapter (04 HOME-11 table) | F-HOME-5 over the flag → change table |
| Gifts | One handmade, odd NPC gift per chapter; every souvenir sets ≥ 2 of `worldId`, `giverNpcId` / `rillLineId`, player-action `grantFlag` | F-HOME-2 lint |
| RILL aboard | Cradle; 3–4 silent routines (scan shelf, porthole hover, read plates, dim at bunk); ≤ 1 home remark per boarding, most specific first (a change the player made > an absence > nothing) | F-HOME-6 |
| Never destroy without return | Any story damage to the Scrapper is repaired by the player within the same chapter and leaves a mark | Story lint |

---

## SPEC-6 · First-hour scorecard (top 30 #7, #10)

**Extend `docs/first_hour/first_hour_beats.json`** (22 beats, 15 verbs today) with three optional
fields per beat, read by `tools/first_hour_gate.py` in report-only mode first:

```json
{
  "id": "FH_W001_ARRIVAL",
  "intendedIntensity": 4,
  "valleyAfterSec": [30, 90],
  "verbStages": {"zipline": "intro"}
}
```

New lint findings (report-only until Terry promotes them): a beat with `intendedIntensity ≥ 4` lacks a
valley of 30–90 s after it (F-FH-1; H42 Left 4 Dead relaxes 30–45 s, VR adds comfort recovery [HYP]);
two intensity-5 beats closer than 8 minutes [HYP]; a first-hour verb missing any of intro / develop /
twist / mastery (F-FH-2; H44, H45); a save trigger not on a success state (F-FH-5; H41).

**Metrics and gate:** FHM-1…FHM-15 and gate G1–G7 are in 04 §2.5 B and G. The headline is FHM-3: share
of first-time testers reaching `FH_FIRST_ZIPTIDE` in one sitting, target ≥ 80% [HYP; H31 case moved
51% → 78%]. All gate checks run on a Quest 3S, never the editor.

**Protocol:** rounds of 5–6 first-time players with fixes between rounds (H34); data-only fixes the same
day RITE-style (H36); 10–12 per variant for any A/B (H35). Before: SSQ (unweighted). During: silent
observation; FMS 0–20 spoken at beat boundaries (H47). After: IPQ inside VR (H53, H54), SSQ, the
five-minute interview (04 §2.5 C), the drawn experience curve (§2.5 D). Kids follow the existing family
rails only (short questions, comfort first).

---

## SPEC-7 · `SessionSummary` additions (top 30 #8)

Local file only; no positions over time; no network; each field added through the reviewed closed list
(`PLAYTEST_AND_TELEMETRY.md` §2–3).

| Field | Type | Source |
|---|---|---|
| `beat_reached_s.<FH id>` | float, once per beat | `FirstHourDirector` beat flags |
| `max_idle_gap_s_by_beat.<FH id>` | float | grab / use / lever / shoot / ride / place events |
| `doff_context` | last FH id + last log tag | existing take-off context |
| `homecoming_steps_done` | int 0–4 per boarding | SPEC-5 sockets |
| `rill_lines_heard`, `rill_line_repeats`, `rill_overlap_events`, `rill_speech_during_traversal` | ints | SPEC-1 governor |
| `hint_steps_reached.<puzzle id>` | int 0–5 | SPEC-2 |
| `comfort_events` | counts (vignette max, snap-turn bursts, preset changes) | comfort system |

---

## SPEC-8 · Ride comfort (top 30 #4)

| Rule | Value | Basis |
|---|---|---|
| Vehicle frame | canopy, struts or handlebar structure stays in the lower or side view in every ride | K64 STUDY (fixed cockpit frames reduced nausea) |
| Horizon | a world-fixed horizon line or far landmark visible during transit | K65 STUDY |
| No virtual nose | do not add a nose model as a comfort fix | K63 STUDY (preregistered replication: no effect) |
| Lead-in cue | every non-player motion (zipline start, skiff launch, ziptide entry) has a sound or visual cue ≥ 0.5 s before acceleration [HYP] | Z10 STUDY (unexpected vection predicted sickness) |
| Steering is not a cure | do not waive comfort rules because the player drives | K67 (abstract only: no driver–passenger difference) |
| Automated scan | PI-9 flags accelerations and yaw rates on ride trajectories with no preceding cue | 05 PI-9 |
| Human check | FMS/SSQ, ride vs control, 8 testers | 04 §2.3 |

---

## SPEC-9 · Machinery feel (top 30 #24, #25)

| Parameter | Value | Basis |
|---|---|---|
| Rotation gain, stiff valves and winches | 0.75–0.85 (virtual rotates less than the hand) | K58 STUDY (unnoticed to ~2/3; change noticed ~0.81); tested with a physical knob, check on controllers |
| Rotation gain, light controls | 1.0 | K58 |
| Audio–haptic sync | fire both in the same frame from one event; never let sound lead touch by > ~13 ms | K61 STUDY (sound-before-touch noticed at ~13–26 ms) |
| Haptic source | generate clips from the machine's own sound (Meta Haptics Studio), owned by audio | K25 DEV (700+ effects, Asgard's Wrath 2), K60 FACT-DOC |
| Hands | stop at surfaces with a faint ghost past a threshold; never hide the hand when holding | K57 STUDY |
| Tools in between | where Cal uses a tool (wrench, grabber), the tool takes the contact and explains missing weight | K29 DEV (Red Matter 2) |
| Lint | every interaction has an audio + haptic pair | GT-4 |

---

## SPEC-10 · Honest performance capture (top 30 #1)

```
adb shell setprop debug.crcs.disable_charging_boost 1   # Z21: boost raises clocks without changing the reported level
# start OVR Metrics CSV capture; record start temperature; release build; no pinned CPU/GPU levels
# GPU time from OVR Metrics app_gpu_time_microseconds, ovrgpuprofiler or Perfetto (Z31, Z32: FrameTimingManager GPU and Oculus Stats are not valid under OpenXR)
adb shell cat /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq  # once during a soak on Terry's 3S, to settle the 492 vs 640 MHz conflict (05 Corr-10)
```

Report two lines separately: **VRC floor** (≥ 60 fps rendering, half refresh allowed with AppSW; Z68,
re-checked 2026-12-29) and **house rule** (72 or 90 Hz, decision T1 in #132).

---

## SPEC-11 · Spatial lints at 20 PPD (top 30 #28)

| Check | Threshold | Basis |
|---|---|---|
| Text that must be read | cap height ≥ ~0.65° at its intended distance; flag < 0.5° | Z69 (Quest 3S 20 PPD); 05 §4 |
| Frequent UI pose | yaw within −30°…+20°, pitch ≤ +20° above horizon; no head-locked panels | Z43 (neck), Z42 (no head-locked panels) |
| "Was it seen" | head-forward cone ≥ 25° (head sits 12.6–13.9° from gaze on average), never a ray; dwell ≥ 0.5 s [HYP] | Z15, Z16 |
| Detail scale | features below a few mm shimmer; put detail at 2–20 cm | #132 01 (V46) |

---

## SPEC-12 · Character lighting recipe (top 30 #23)

From Camouflaj's Quest 3 talk (K1, DEV), ranked cheapest first [INF ranking]:
1. Baked lightmaps with directional data; sheen/specular rebuilt from the lightmap's dominant direction.
2. Probe reflections damped by a darkness term so dark interiors do not glow.
3. Per-character three-light rig rebuilt from light probes (key, fill, rim as SH-derived uniforms in a
   material property block), no realtime lights.
4. One projected character shadow onto the baked ground (blob for everything else).
5. Probe normalisation so dynamic characters match the baked scene.

Applies to Cal's hands, RILL, NPCs and the signature creature. Extends #132 matrix 2 (bake), 3 (house
shader) and 6 (probe specular). **Check:** before/after captures in a canal interior and a cistern
chamber; GPU ms from OVR Metrics per SPEC-10.
