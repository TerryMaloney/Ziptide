# Hero acceptance templates

Status: **design, offline Python only.** Each template is a ready-to-fill hero manifest for one class
of asset. It names every stage's proof, the Quest numbers Terry set on 2026-12-17, and the headset
verdicts that close the asset. The checker treats a filled template exactly like any other
`*.hero.json` (see `HERO_EVIDENCE_SYSTEM.md`).

## Classes

| Template | Motion | For | Headset verdicts |
| --- | --- | --- | --- |
| `ship.template.json` | vehicle | Flyable ship with a walkable interior and a helm | likeness, cockpit, interior, in flight |
| `vehicle.template.json` | vehicle | Ground or hover vehicle the player drives | likeness, handling |
| `weapon.template.json` | animated | Handheld weapon or tool | likeness, movement (fire and reload feel) |
| `suit.template.json` | animated | Wearable suit or armour | likeness, movement |
| `machinery.template.json` | animated | Machines the player stands near or uses | likeness, movement |
| `creature.template.json` | animated | Enemy or wildlife creature that walks, attacks and reacts | likeness, movement, combat read |
| `companion.template.json` | animated | Friendly creature or drone that stays with the player | likeness, movement, presence |
| `level.template.json` | static | A playable level or map, checked against `LEVEL_QUALITY_CHECKLIST.md` | layout, comfort, replay |

The creature template is built from SpikeStalker's manifest and keeps the Pilot 13 lesson (SpikeStalker
v01's headset rejection): passing tests never stand in for a headset verdict on likeness or movement.

### Creature and companion

Both declare a body plan and use `dependencyModel: 2` (`HERO_SEMANTIC_ROLES.md`). The creature
template refuses to start without one: `new --template creature --asset-id <id> --morphology
biped,mechanical` (one body: biped, quadruped, multi_legged, flying or aquatic, plus traits). The
companion defaults to `biped,companion`. Markers and actions are role-based (`socket_roles`,
`clip_roles`): the body plan brings its own (a biped needs two feet, a quadruped four), and
`params.required` adds the asset's own. Both are tier C, `animated`, and measure their exports with the Blender export report
(`BLENDER_EXPORT_REPORT.md`). On top of the usual stages they add three animation checks read from the
animation export:

| Requirement | Reads | Provisional limit |
| --- | --- | --- |
| `animation.ground_contact` | `clipping.maxGroundPenetrationMeters`, every frame of every clip | 0.02 m |
| `animation.self_intersection` (reported, does not block) | `clipping.maxNewSelfIntersectingPairs` beyond the rest pose | 0 |
| `animation.in_place` | `rootMotion.maxNetHorizontalMeters` | 0.02 m; drop it if the asset uses root motion |

`rig.skeleton` also requires every vertex weighted (`unweightedVertices` 0) and at most four
influences. The creature's gameplay tests are `<assetId>.Import`, `.Movement` and `.Combat`, with
the locomotion numbers (foot slide, clip speed, turn in place, attack telegraph) as `hero.*`
properties on the movement tests. The companion's are `.Import`, `.Follow` and `.Interact`, and
`gameplay.follow` reads follow distance, distance kept from the player's head, time spent blocking
the path, catch-up time, foot slide, that travel is not driven by setting the transform, and that
the companion never moves the player's camera. Every budget, socket and clip list is provisional.

### Level

Tier B+, `static`, dependency model 2: no rig or clip set. It turns `LEVEL_QUALITY_CHECKLIST.md`
into requirements, one per area. Eight of them (navigation, interaction recovery, encounter variety,
material production, crafting, optional branches, campaign continuity, replayability) take their
checks from `forge_level_evidence.json` and accept either a Game Forge V2 route report
(`FORGE_V2_EVIDENCE_CONTRACT.md`) or a Unity PlayMode category `<assetId>.<Area>` with `hero.*`
properties. Onboarding and accessibility come from PlayMode only. Plus 72 FPS frame timing and
Terry's verdicts on layout, comfort and replay in the headset. Set the `route_card` source to the
level's Game Forge route card after `new`.

## What every template carries

Every class except `level` is tier C and covers all nine stages (the level template skips rig and
animation):

| Stage | Requirement | Proof |
| --- | --- | --- |
| concept | `concept.views`, `concept.keeper` | Hashed concept views; Terry's keeper verdict |
| geometry | `geometry.budget`, `geometry.reference_plate` | Blender export report numbers; concept-versus-render plate |
| rig | class sockets (`rig.helm`, `rig.controls`, `rig.sockets`, `rig.interfaces`, `rig.interaction`) | Socket list from the export report, reach in metres |
| appearance | `appearance.unity_captures` | Named Unity captures (silhouettes, turnaround, class views such as cockpit or interior) |
| animation | `animation.clip_set` | Named clips with loop flags and frame counts |
| gameplay | class tests (traversal, collision, helm flow, mount, handling, grip, fire, equip, interaction) | Unity EditMode/PlayMode results by test category |
| performance | `performance.frame_timing_72` (required), `performance.frame_timing_90` (reported) | Raw per-frame timing from a Quest 3S |
| acceptance | class headset verdicts | Terry's decision taken on the headset |

### Numbers Terry set (2026-12-17)

- **Quest 3S baseline: 72 FPS sustained.** `frame_timing_72` is required. It needs at least 60 s of
  raw per-frame timing, p95 within 5% of the 13.9 ms refresh interval, p99 within 1.5 times it, and
  dropped frames at most 1%. The checker recomputes these from the raw file.
- **Enhanced target: 90 FPS.** `frame_timing_90` is optional: it is checked and reported but does not
  hold the asset back.
- **Primary cockpit reach: 0.55–0.95 m.** Used by every hand-reached control (helm, vehicle controls,
  suit wrist panel, machinery controls).
- **Secondary ray-accessible interactions: up to 1.15 m.** Displays and status panels the player
  points at use `rayReachMeters` `{"max": 1.15}` and are listed under `raySockets`.
- **Triangle budgets stay provisional** for every class. Each template marks them `provisional`, and
  the checker prints them under "provisional numbers" so nobody mistakes them for ratified limits.
  The only ratified budget so far is SpikeStalker's 14,500 triangles.

### Motion

A template's `motion` decides what the animation stage must prove. Weapons, suits and machinery are
`animated`: they need a clip set and a headset verdict on movement. Ships and vehicles are `vehicle`:
they need a clip set and a headset verdict on how they move in use (`in_flight` or `handling`). A
machine that never moves can be switched to `static`; then delete `animation.clip_set` and
`acceptance.movement_headset`.

## Making a manifest from a template

```
python3 tools/hero_evidence_gate.py new --list
python3 tools/hero_evidence_gate.py new --template ship --asset-id ship_mk3_courier --display-name "MK3 Courier"
```

This writes `docs/project_art_plan/hero_assets/ship_mk3_courier.hero.json` (use `--out` for another
path; it never overwrites). The new manifest has:

- every `{{assetId}}` and `{{displayName}}` filled in,
- `templateClass` and `templateVersion`, so later template changes can be traced,
- source hashes marked `placeholder: true`, which can never pass acceptance,
- no evidence.

Then, on the PC that holds the files:

1. Edit the source paths to the real files, if they differ from the template's layout.
2. Run `hero_evidence_gate.py local <assetId> --asset-root <folder> --pin` once the files exist. It
   pins the real hashes and drops the placeholder flags. Commit the manifest (hashes only).
3. Drop reports into the inbox and run `local` again whenever new proof arrives.

## Adapting a template

- **Sockets:** `params.sockets` lists the sockets the class always needs; add the asset's own.
  Essential hand controls go in `reachSockets` (checked against `reachMeters`), pointed-at panels in
  `raySockets` (checked against `rayReachMeters`). Socket lists are marked provisional until Terry
  confirms them per class.
- **Clips:** `params.clips` lists the required clip names, `params.looping` the ones that must loop,
  and `params.minFrames` the shortest allowed clip. Add clips the asset needs; never remove one
  without saying why in the manifest's `notes`.
- **Roles (creatures, companions):** `params.required` adds roles to the body plan's. The file's own
  names are mapped in `semanticMap` as proposed aliases; only Terry's approval makes them count, and
  only an approved waiver removes a role the body plan needs.
- **Tests:** each gameplay requirement's `ingest.categories` names the Unity test categories that
  prove it, for example `MK3Courier.Helm`. Gameplay integration adds those categories to the tests.
- **Headset verdicts:** add one `human_acceptance` per thing Terry must judge in the headset. Each
  names an `aspect`, which is how a decision file finds it.

## Versioning

Templates carry `template.templateVersion`. Changing a template does not touch manifests already
made from it. When a template gains a requirement that older assets should also meet, add it to
those manifests by hand; the change of requirement makes earlier evidence for that requirement stale,
which is intended.
