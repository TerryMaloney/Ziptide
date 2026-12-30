# Pilot 64 · The Performance Forge

**Status: draft research PR with a working offline prototype. Unmerged. No live Unity changes, no APKs,
no paid services, no proprietary assets.** Requested by Terry (relayed GPT Pilot 64 brief, Dec 29, 2026).
Target: Unity 6000.2.9f1, URP, standalone Quest 3S, 72 Hz minimum with a path to 90 Hz.

Builds on PRs #131 to #138 (read first, not repeated): gaze, blink and NPC tiers are in #132 `04`; asset
tools in #134 notes B; the creature pipeline gap in #122; body plans and clip aliases in #124; the visual
check in #138.

## Executive recommendations

1. **Split every interaction into object, verb and body, as data.** Objects own sockets, grips, docks,
   slots and events; verbs own phases, contacts, gaze, timing, interruptibility and ownership; bodies own
   reach and hands; personalities own tempo. 19 verbs covered Dispatch and seven more trades with no new
   verb. Clip budget becomes verbs × rig types, not stations × characters.
2. **Solve contact at runtime with IK at the object's sockets.** Retargeting keeps the pose but loses the
   contact: replaying an adult clip on a 1.55 m body missed 5 of 17 contacts by 7 to 15 cm (fixture 07).
   Needs the Unity Animation Rigging package, which the project does not have yet (D3).
3. **Validate stations before animating, check motion after every export.** Both tools are in this PR and
   run in seconds with plain Python. The station validator found a socket 1 cm out of reach before any
   clip existed; the motion checker found two real bugs in the first Blender export.
4. **Generate first-pass clips from the contracts in Blender.** Demonstrated with Blender 5.3.1: one verb,
   two bodies, two personalities (62 vs 80 frames), both pass the checker. Polish by hand only the phases
   the player watches.
5. **Keep shipping content clear of SMPL-based motion models.** WHAM's code is MIT but needs SMPL; the
   SMPL-X model licence allows non-commercial research only; GVHMR's own licence is non-commercial. The
   licence-clean routes are hand keying, contract-driven generation, Mixamo-type libraries and FreeMoCap.
6. **Do not adopt motion matching now.** It needs a large locomotion database and posted workers barely
   walk. Revisit if walking NPCs are approved.
7. **Creatures get archetypes:** seven physical personalities with procedural legs on the near tier and a
   telegraph-first combat template; the motion checker finds creature foot skate without authored contacts.
8. **Respect the standing rejection** of walking humanoids with walk-cycle sets: posted workers behind
   counters, legs planted, one authored back-door exit (D1).

## Top findings

- **Contact is the believability floor; IK at known sockets is the cheap fix.** (`01`, fixture 07)
- **Slow foot skates evade the published speed metric:** 7.8 cm drift showed only 1 of 14 frames above
  0.2 m/s; drift caught it (fixture 21). The checker fails on drift and reports the speed ratio only for
  calibration.
- **The project has no Animator, no clips, no NavMesh and no Animation Rigging package in code today**
  (PR #122 review, `Packages/manifest.json`). Everything here is additive.
- **The same state machine shape serves a clerk who is interrupted and a creature that is stunned:**
  interruptible phases, checkpoints, resume.
- **Measured vs estimated is explicit:** vendor numbers in `05` §3, estimates in `05` §4, and six device
  measurements (M1 to M6) that nobody has taken yet.

## What is in this PR

| Path | What |
|---|---|
| `docs/research/performance_forge/01_WHAT_MAKES_MOVEMENT_CONVINCING.md` | section 1: techniques and synthesis |
| `02_UNIVERSAL_INTERACTION_SYSTEM.md` | section 2: architecture, Dispatch end to end, seven trades, Unity mapping |
| `03_PRODUCTION_PIPELINE.md` | section 3: tools, licences, costs, RTX 3060, Blender demo, Blender-to-Unity workflow |
| `04_CREATURES_AND_COMBAT.md` | section 4: archetypes, procedural legs, telegraph and stagger |
| `05_VR_AND_PERFORMANCE.md` | section 5: perception, comfort, LOD, culling; measured vs estimated |
| `06_ROADMAP_OPPORTUNITIES_FAILURES.md` | roadmap P0 to P10, ranked opportunities, failure modes, rejected approaches, Forge V2 lessons |
| `SOURCES.md` | evidence and source register |
| `docs/production/performance_forge/contracts/` | machine-readable contracts: action library (19 verbs), performer profiles (4 bodies, 3 personalities), Dispatch station, 7 trade stations, movement archetypes (7), motion QA contract, interaction contract index |
| `docs/production/performance_forge/MOTION_QA_CHECK.md` | how to run the checker; every code with its threshold and source |
| `docs/production/performance_forge/fixtures/` | 21 original synthetic fixtures with expected results |
| `docs/production/performance_forge/examples/` | example reports |
| `docs/production/performance_forge/blender_demo/` | two clips exported from real Blender, their reports, FBX |
| `docs/production/performance_forge/forge_v2_lessons_pilot64.json` | 10 lessons for GPT's Forge V2 `lessons.json` |
| `tools/motion_qa_check.py`, `tools/performance_forge/` | the checker, validator, fixture generator, Blender exporter and demo, tests |
| `docs/handoffs/for_gpt/2026-12-30_pilot64_performance_forge.md` | GPT integration instructions and roundup |
| `docs/handoffs/for_pc_claude/2026-12-30_pilot64_performance_forge.md` | Claude production instructions |

## How to verify (about one second each, no installs)

```
python3 tools/motion_qa_check.py selftest               # 21/21 fixture cases behave as expected
python3 tools/motion_qa_check.py verify-fixtures        # fixtures match the generator
python3 tools/motion_qa_check.py validate-interaction   # 8/8 interaction objects are consistent
python3 -m unittest discover -s tools/performance_forge/tests -v   # 24 tests
```

The Blender demo needs Blender (or `pip install bpy` in a separate environment):
`blender -b -P tools/performance_forge/blender_demo.py -- --out DIR`.

The tests are isolated on purpose (not added to `tools/tests`, which CI runs), so this PR changes no shared
gate.

## Decisions for Terry

| # | Decision | Options | Recommendation |
|---|---|---|---|
| **D1** | Standing rejection of "skeletal humanoids with walk-cycle animation sets" (`CITY_STREETSCAPE_AND_AMBIENT_LIFE.md` §4.4) versus Pilot 63/64's believable working people | keep it (posted workers, planted legs, one back-door exit clip) · lift it for named NPCs | keep it for the Dispatch pilot |
| **D2** | Who builds the Unity runtime (StationRunner, contact rig) | GPT (Pilot 63/64 briefs say GPT owns Unity integration) · PC Claude (`CLAUDE.md` says it owns the editor) | decide before P3; this PR does not resolve it |
| **D3** | Add `com.unity.animation.rigging` to the project | add · keep IK hand-written | add (free Unity package; needed for contact IK) |
| **D4** | Cascadeur Indie (site lists $8/month billed yearly, $19 monthly; commercial use under $100k revenue) | buy · skip | skip for the pilot |
| **D5** | Video-to-motion | FreeMoCap (AGPL tool, local, our own recordings) · ask Meshcapade for a commercial SMPL licence · skip | skip for now; FreeMoCap later for Terry's own gestures |
| **D6** | Source of truth for contracts | JSON (validated here) with a ScriptableObject importer · SOs with JSON export for checks | ties to PR #134's open JSON-vs-July-art-rule decision; pick once for both |
| **D7** | First pilot station and character | Dispatch tube station with one W001 clerk · another station | Dispatch |
| **D8** | Who writes the exporters | Blender exporter (in this PR) + a Unity editor bake (not built) | the editor owner builds the bake once D2 is settled |
| **D9** | Tick rate | 72 Hz now, 90 Hz after measurements M1, M2 and M6 | as PR #137 recommends; you left Hz to GPT and Claude |

## Not verified in this pass

No Unity code, no device numbers, no player tests. GDC talk content was not re-read (listings only).
Cascadeur's page carries two conflicting free-plan lines. The Blender IK pole-target miss was worked around,
not explained. Thresholds are provisional until Terry calibrates hand gaps in the headset (M5).
