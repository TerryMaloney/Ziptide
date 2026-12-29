# 02 · Scalable NPC intelligence

**Research section 2.** The smallest NPC system that makes a few people feel like a populated city,
on standalone Quest, built by one developer with AI agents.

Labels: **[FACT-DOC] [DEV] [STUDY] [PRESS]** cite `SOURCES.md`; **[REC]** is this document's
recommendation. Data contracts and pseudocode below are proposals, not existing code.

---

## 1. Fit with what ZIPTIDE already decided

Read before building anything here:

- `docs/design/CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4 already ranks four tiers (working machines,
  posted figures, a few walkers, distant crowd) and lists **standing rejections**: full crowd
  simulation, skeletal humanoid walk sets, facial animation, **NPC schedules and needs**,
  conversational NPCs, anything that can shove or block the player.
- `docs/project_art_plan/FORGE_V_LIVING_STAGE.md` §5 (LS-4) owns **distant** ambient society: ≤4 lanes,
  movers on baked paths, 2 Hz and 0.5 Hz updates, never inside near distance.
- The **freedom contract** (`FORGE_V_LIVING_STAGE.md` §0.4): nothing may take the camera, locomotion or
  input for drama.

**Where this research agrees:** the tier order, the rejection of full crowds, facial animation and
free conversation, and the distant-lane design are all supported by the evidence (N5, N9, N28, N44).

**Where it proposes a narrow change (for Terry to decide):** the evidence supports *coarse shift
phases* (three or four city-wide phases such as work, break, shelter, night) driving which stations
are open. That is much cheaper than per-NPC schedules and needs, and it is what makes the relay
restoration visible in the cast (`06_THE_WORLD_REACTS.md`). It does not add needs, pathfinding crowds
or conversation. **Decision needed: allow "shift phases" as an exception to the no-schedules rule.**

---

## 2. The research, topic by topic

| Topic | What the evidence says | Smallest useful version for ZIPTIDE [REC] |
|---|---|---|
| **Daily routines** | Real schedules exist in RDR2 and KCD (N34, N19) at huge cost; every feature must then be supported everywhere (N20); smoother simulation goes unnoticed (N41). Ultima VII had schedules in 1992 and "ambient AI can be done simply and cheaply" (N17) | City-wide **shift phase** (3–4 values) chooses which stations are open; no per-person clock |
| **Workstation reservations** | Sims objects advertise what they satisfy (N16); F.E.A.R. agents have only Goto, Animate, UseSmartObject (N15); Origins exposes routine states as gameplay (N9) | **Stations** with one occupant slot, an animation, a dwell range and a next-station list; a person reserves before walking |
| **Contextual conversation** | Valve's rule matcher picks the most specific line; anti-repeat by default; follow-up lines chosen after the previous line finishes (N1, N2) | A **bark table** in CSV/ScriptableObject, matched on concept + facts, with cooldowns |
| **Background social interaction** | Overheard chatter unrelated to the player sells a lived-in city (E16); paired lines end exchanges naturally (N1) | **Pair barks** at shared stations (two workers at the net rack), and walla audio for the rest |
| **Looking at the player** | Timed gaze beats random gaze (N14); eye contact makes people back away (N10, N11); look-at only works in narrow limits (N47); spread head turn down the spine, eyes last 15–20%, break with glances (N48) | **Glance**: turn head within a cone when the player enters social range, hold 0.8–1.5 s, look away, cooldown. Never track continuously |
| **Gesture and posture** | VR viewers mirror posture and look where characters gesture (N47); additive layers show states (hurt, carrying) with fewer clips (N48) | Two additive layers (carrying, wary) on one base idle; one **point** gesture used to direct attention |
| **Natural hesitation** | Hitman deliberately delays some reactions (N24); Alien's search doubles back on purpose (N25) | Random 0.2–0.8 s reaction delay; a "pause and look" beat at path corners |
| **Social spacing** | Personal space is kept in VR, more for faces than objects (N10, N11, N12); participants side-step and apologise to crowds (N13) | Workers keep ~1.2 m from the player, turn a shoulder, and **swap to another station** rather than push through |
| **Attention management** | Valve avoids threats from behind (N28); gestures and sound guide gaze (N47, O57) | Only one person may glance at the player at a time (a city-wide token) |
| **Reactions to combat** | Hitman's radius-and-angle behaviour zones with roles; precomputed panic routes (N24); KCD people stay home or arm after crime (N21) | One **event broadcast** with roles: flee to a shelter point, duck, watch from a doorway |
| **Reactions to restored infrastructure** | Far Cry's characters call with new work after outposts (E53); Kojima: traces of others make "I'm not the only one" (E56) | Same broadcast with a `relay_restored` event: cheer, open stalls, light lanterns, change bark facts |
| **Memory of the player** | RDR2 gang remembers trouble (N31); Skyrim watches ~30 player actions (N40); Valve facts can expire (N1) | Per-person and per-city **facts** in the save, read by the bark table |
| **Returning-player recognition** | Forge V LS-6 "marks" already render saved flags as visible changes (`FORGE_V_LIVING_STAGE.md` §7) | `seen_before` and `helped_relay` facts; the Dockmaster's greeting changes; one sign changes |
| **Fleeing and sheltering** | Precomputed exit and panic routes (N24); off-screen despawn only when out of attention (N36) | Authored **shelter points** (doorways, stall shutters); people vanish only inside a door |
| **Small crowds** | Saints & Sinners: 8–10 active on Quest, more off-screen by importance (N44) | Hard cap: **≤8 near people** in Toxic City, plus machines and distant lanes |
| **Distant pedestrians** | Unity crowds of thousands via cheap brains and LOD (N5); Forge V LS-4 lanes | **LS-4 lanes** only: silhouettes, position as a function of time, never approachable |
| **Animation variation** | Appearance clones are noticed, motion clones much less (N3); colour on head and torso is enough (N4) | One shared rig, 6–8 clips, tint and headgear variety; offset clip start times |
| **Simulation level of detail** | Origins: every frame within 80 m, slower beyond, 5–15 s when unseen (N9); simulation LOD research (N18) | Three levels: **near** (full), **far** (station logic at 2 Hz, no IK), **off** (state only) |
| **Event-driven behaviour** | Skyrim's watched actions (N40); Dishonored's mastermind roles (N26) | Everything above is driven by **events**, never polling for drama |

---

## 3. The minimum cast for Toxic City

| Tier | Count | What they do | Cost driver |
|---|---|---|---|
| **Hero** | 1–2 (Dockmaster; optionally a stall keeper) | Glance, bark with memory, one gesture, one greet verb response | Authored lines |
| **Workers** | 4–6 | Station cycling with reservations, pair barks, glance, shelter on events | Station placement |
| **Machines** | 4–8 | Crane, sweeper drone, skiff, lift cage, cargo drones; loops with stops | Paths and one sound each |
| **Distant** | 2–4 lanes (Forge V LS-4) | Silhouettes on far walkways and barges | Existing LS-4 rules |
| **Sound** | 1–2 walla voices | Unlocalisable crowd murmur near occupied areas | Audio only |

No source gives a validated headcount for "populated". The defensible claim is that shipped Quest
games work at about ten active characters (N44) and that audio, distant silhouettes and implication
extend the perceived population (N15, N51) [REC].

---

## 4. Data contracts (proposed)

All are ScriptableObjects resolved by string ID, per `CLAUDE.md` ("Gameplay resolves content by string
ID through factories/registries"). Names are proposals.

```yaml
# NpcArchetypeDefinition  — one per kind of person
id: tideborn_dockhand
bodyId: robed_rig_a              # shared rig; legs hidden by robe
variants:                        # salient-region variety (N4)
  hoodTints: [rust, teal, oilblack, faded_amber]
  headgear: [respirator_a, respirator_b, goggles, none]
  shoulderProps: [net_coil, tool_roll, none]
clips: { idle: dockhand_idle, walk: shuffle_a, work: [haul, coil, tap_valve], react: [duck, look_up] }
personalSpaceMeters: 1.2         # keep-out from the player (N10–N13)
glance: { coneDeg: 70, holdSeconds: [0.8, 1.5], cooldownSeconds: [8, 20] }
barkSpeakerTag: dockhand
reactionDelaySeconds: [0.2, 0.8] # natural hesitation (N24)
```

```yaml
# WorkStationDefinition  — a smart object (N15, N16)
id: quay_crane_console
markerId: st_quay_crane          # scene marker, placed by patcher/author
openInPhases: [work]             # shift phases (see §1)
openInWorldStates: [relay_restored]   # Forge V LS-1 world state; empty = any
slots: 1
dwellSeconds: [25, 60]
clip: operate_console
lookTargets: [crane_hook]        # where the worker looks while working
next: [quay_net_rack, quay_ration_stall]
pairBarkWith: quay_net_rack      # optional two-person exchange
```

```yaml
# BarkRule  — Valve-style response rule (N1, N2). One row in a table.
id: dockmaster_greet_after_relay
concept: player_near             # what happened
speakerTag: dockmaster
criteria:                         # all must match; most criteria wins (specificity)
  - fact: relay_restored == true
  - fact: dockmaster.greeted_after_relay != true
line: "Lights are back. Dispatch says that was you."
captionId: bark.dockmaster.relay_1
cooldownSeconds: 0
speakOnce: true
sets: [dockmaster.greeted_after_relay = true]
followUp: { concept: rill_aside, delaySeconds: 1.2 }   # chosen when this line ends (N1)
```

```yaml
# WorldEventBroadcast  — Hitman-style behaviour zone (N24)
eventId: combat_started | toxic_surge | relay_restored | alarm
origin: <world position>
radiusMeters: 30
arcDeg: 360
roles:                            # each listener takes the first role it qualifies for
  - role: shelter   when: [tier == worker, has_shelter_within(15)]
  - role: watch     when: [tier == hero]
  - role: duck      when: [true]
expiresSeconds: 45
```

```yaml
# NpcFacts  — memory, persisted in the profile save under a namespaced key
city.relay_restored: true
city.combat_seen_in_market: 2026-12-29T…   # timestamps let facts expire (N1)
dockmaster.seen_player_count: 3
dockmaster.player_threatened: false
```

---

## 5. Runtime shape (pseudocode)

```text
NpcDirector (one per world scene, content-only — never in _Boot)
  tick near NPCs every frame, far NPCs at 2 Hz, off NPCs only on events
  glanceToken: only one NPC may glance at the player at a time

  on WorldEvent(e):
      for npc in npcsWithin(e.origin, e.radius):
          role = firstMatchingRole(e.roles, npc)
          npc.schedule(after = random(npc.reactionDelay), do = role)
      facts.apply(e)            # e.g. city.relay_restored = true
      barks.offer(concept = e.eventId)

  Npc.update(near):
      if state == walking:   follow authored lane to reserved station
      if state == working:   play station clip; count down dwell; maybe pair bark
      if dwell done:         release station; reserve next open station (phase + world state)
                             if none open: go to nearest shelter/door and despawn there
      if player within personalSpace: sidestep along lane or swap station (never push)
      if near and playerInGlanceCone and glanceToken free and cooldown done:
          take token; head IK to player for hold; release; set cooldown

  Barks.offer(concept, speaker?):
      query = {concept, speaker facts, city facts, world state}
      rule  = most-criteria match among rules not on cooldown (random tie-break)
      play line on speaker (3D, Voice bus) + caption; apply 'sets'; queue followUp
```

**Rules that keep it safe [REC]:**
- Spawn and despawn **only inside doors or out of view and out of recent attention**; never in the
  open where a glance back would catch it (N36, N44).
- People never block a doorway, ladder, zipline platform or the job route; a person in the way
  steps aside along their lane.
- Animator culling `CullUpdateTransforms` or `CullCompletely` off-screen (N52).
- Every bark has a caption twin (audio plan §5 in `AUDIO_PRODUCTION_MASTER_PLAN.md`).
- Logging in the house style: `ZIPTIDE: NPC_STATION npc=… station=… phase=…`,
  `ZIPTIDE: NPC_EVENT event=… listeners=…`, `ZIPTIDE: BARK id=… speaker=…`.

---

## 6. Build order (smallest first)

1. **Machines on loops** (crane, sweeper, skiff, lift). No new AI. Proves "the city works".
2. **The Dockmaster** with glance and a 20-line bark table. Proves "a person gave me the job".
3. **Bark table + facts** shared by all speakers, including RILL asides.
4. **Stations and 4 workers** in one district (the quay) with one pair bark.
5. **Event broadcast** with `combat_started` and `relay_restored`.
6. **Shift phases**, only if Terry approves the exception in §1.
7. Extend to Market Row and Dispatch plaza; add the LS-4 distant lanes when Forge V reaches LS-4.

Each step is independently shippable and headset-checkable.

---

## 7. Runtime generative AI: the evidence says no (for now)

**Verdict [REC]: do not run generative-AI dialogue on the headset or through a cloud service for
Toxic City NPCs.**

| Question | Evidence |
|---|---|
| Latency | Cloud demos took about 3 s per reply (N57, PRESS) or "a few seconds" (N56); local was about 300 ms but on a desktop RTX GPU (N56) |
| On-device Quest 3 | CPU-only, the highest error count of the devices tested, about 2.35 GB of memory and about 9.7% battery per 10 minutes, with no game rendering at the same time (N58, STUDY) |
| Studio view | Inworld's own manager: local inference that hurts rendering is "a nonstarter conversation for a lot of studios" (N55, DEV) |
| Quality and control | Ubisoft's NEO NPC needed toxicity filters and bias correction and was still a prototype (N53, DEV); testers found "guess the prompt" progression (N57); NPC autonomy broke Oblivion's quests (N39) |
| Reception | 55% of surveyed developers see AI's effect on games as negative (N60, PRESS); voice-actor concerns are public (N57) |
| Fit with canon | The tone charter is all-ages; RILL's voice is tightly authored (`STORY_BIBLE_V2.md` §5, §11) |

**Where AI does help, safely:** at authoring time. An agent can draft bark variants that Terry edits
into the bark table; nothing generative reaches the player at runtime.
