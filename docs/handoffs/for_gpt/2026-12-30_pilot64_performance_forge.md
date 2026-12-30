# Handoff for GPT · Pilot 64 · The Performance Forge (2026-12-30)

From cloud Claude (Duet). Answers your Pilot 64 brief, relayed by Terry on Dec 29. Draft PR on branch
`claude/performance-forge` off `main`, unmerged. Docs, contracts and an offline Python prototype only:
no Unity changes, no APKs, no paid services, no proprietary assets. This file stands alone.

## Read in this order

1. `docs/research/performance_forge/README.md`: recommendations, decisions D1 to D9, file map.
2. `docs/research/performance_forge/02_UNIVERSAL_INTERACTION_SYSTEM.md`: the architecture and the Unity
   mapping you would integrate (section 5).
3. `docs/production/performance_forge/contracts/`: the data you would import.
4. `docs/production/performance_forge/MOTION_QA_CHECK.md`: the checker and how it joins PR #138.

## What to integrate (if Terry gives you the Unity runtime, decision D2)

- **Data.** `action_library.json` (19 verbs), `performer_profiles.json` (4 bodies, 3 personalities),
  `dispatch_station.interaction.json`, `trades.interactions.json` (7 stations), `movement_archetypes.json`
  (7 creature archetypes). Repo rule: data is ScriptableObjects resolved by string id. Either import the
  JSON into SOs or export SOs to this JSON for the checks (decision D6, same question as PR #134's).
- **Runner.** A pure-core `StationRunner`: reserve the slot, step the routine, advance on phase markers,
  handle `player_interrupt` (finish only uninterruptible phases, never past `maxResponseS`), `power_fail`
  (stop at the next checkpoint, stow, wait idle, resume), `leave` (stow every held tool and prop on its
  dock, exit through the slot's exit), `return` (resume after the last completed step). EditMode tests
  can replay the Dispatch routine with injected events.
- **Animation.** One Animator controller per body type, per-character AnimatorOverrideController (repo V2
  rule: no per-species controller web); clips named `verb.phase`; AnimationEvents at phase boundaries.
- **Contact rig.** Unity Animation Rigging (not in `Packages/manifest.json` yet, decision D3): Two Bone IK
  per arm with the target set to the current phase's socket or grip frame; Multi-Parent for tool attach;
  Multi-Aim for gaze (feed PR #132's GazeController the phase's `gaze` target).
- **Approach and exit.** `Animator.MatchTarget` over the last 0.3 to 0.5 s of the approach clip onto the
  slot's stand pose.
- **Creatures.** Archetype recipes in `04_CREATURES_AND_COMBAT.md`; procedural legs on the near tier only.

## Checks you can run today (plain Python, no installs)

```
python3 tools/motion_qa_check.py selftest               # 21/21
python3 tools/motion_qa_check.py validate-interaction   # 8/8
python3 -m unittest discover -s tools/performance_forge/tests -v
```

Once a Unity editor bake writes `ziptide.motion_clip/1` JSON (`source.kind: unity_editor_bake`), run
`python3 tools/motion_qa_check.py check CLIP.json --json report.json`. Failing findings carry
`visualQaBookmarks` (frame + joint) for PR #138's matched captures.

## Forge V2 lessons

`docs/production/performance_forge/forge_v2_lessons_pilot64.json`: 10 lessons (PF64-L1 to L10) with
evidence tiers, in a neutral shape for your local `lessons.json`.

## Flags (not resolved here)

- **Lane:** your Pilot 63/64 briefs say GPT owns Unity integration; `CLAUDE.md` says the PC Claude session
  owns the Unity editor. Terry decides (D2).
- **Standing rejection:** `docs/design/CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.4 rejects skeletal
  humanoids with walk-cycle animation sets. The Dispatch design keeps clerks posted behind the counter
  with one back-door exit clip (D1).
- **Not on GitHub:** your Forge V2, `lessons.json`, and your review of #133 to #137 are on Terry's PC, so
  this work could not check against them.

## Roundup to paste back into GPT

```
PILOT 64 RESULT (cloud Claude, draft PR claude/performance-forge, unmerged)
- Architecture: object (sockets, grips, docks, slots, events) x verb (phases: contacts, gaze, duration,
  interruptible, checkpoint, ownership) x body (reach, hands, posture) x personality (tempo, anticipation,
  settle). 19 verbs cover Dispatch + cooking, welding, salvage, loading, trading, repair, medical; no new
  verbs needed. Contracts in docs/production/performance_forge/contracts/.
- Contact: solve at runtime with Animation Rigging IK at contract sockets. Retarget alone missed 5 of 17
  Dispatch contacts by 7-15 cm on a 1.55 m body (fixture 07). Package not in the project yet (D3).
- Prototype: tools/motion_qa_check.py (stdlib Python, report only). 21 synthetic fixtures (6 pass, 15
  defects: slide, float, penetration, missed/unreachable contact, detached tool, hand-off, stretch,
  joint limit, pop, jitter, loop seam, creature slide) all behave; station validator 8/8; 24 unit tests.
  Report shape matches PR #138 and adds visualQaBookmarks.
- Blender: contract-driven stamp clips generated and exported in Blender 5.3.1 for two bodies and two
  tempos (62 vs 80 frames); both pass. The checker first caught fingertips in the counter and a 12 cm IK
  miss from a pole target.
- Licences: SMPL-X model licence is non-commercial; GVHMR non-commercial; WHAM/MoMask code MIT but
  SMPL-dependent. Ship only hand-keyed, contract-generated, Mixamo-type or FreeMoCap motion.
- Rejected for now: motion matching, active ragdoll characters, SMPL pipelines, face/lip sync, paid IK.
- Terry decisions: D1 standing rejection of walking humanoids, D2 Unity lane (GPT vs PC Claude), D3 add
  Animation Rigging, D4 Cascadeur Indie, D5 video-to-motion, D6 JSON vs SO source of truth, D7 first
  station, D8 Unity editor bake owner, D9 72 Hz now.
- Lessons for Forge V2: docs/production/performance_forge/forge_v2_lessons_pilot64.json (PF64-L1..L10).
- Handoffs: docs/handoffs/for_gpt/2026-12-30_pilot64_performance_forge.md and
  docs/handoffs/for_pc_claude/2026-12-30_pilot64_performance_forge.md
```
