# Hero evidence system

Status: **verification infrastructure, offline Python only.** No Unity runtime, scene, prefab or
paid-service changes. Owner: the verification lane (Claude cloud). Asset production (Claude PC,
Antigravity), gameplay integration (GPT) and acceptance (Terry) record evidence into it.

## Why it exists

SpikeStalker passed 1,720 Unity EditMode tests and still failed on the headset: it did not look like
its concept and it did not move like a living creature. Green tests answered questions nobody had
asked about likeness or movement, and nothing in the pipeline said that those questions were still
open.

The hero evidence system makes every hero-asset claim name its proof, pins that proof to the exact
sources it was taken from, and refuses to call an asset done while any required proof is missing,
stale, of the wrong kind, or rejected by a person in the headset.

## Files

| Path | What it is |
| --- | --- |
| `tools/hero_evidence_gate.py` | CLI: `check`, `local`, `new`, `fingerprint`, `stub`. |
| `tools/hero_evidence/core.py` | Manifests, fingerprints, placeholders, staleness, verdicts. |
| `tools/hero_evidence/validators.py` | One validator per requirement kind. |
| `tools/hero_evidence/frametiming.py` | Per-frame timing statistics from a raw headset capture. |
| `tools/hero_evidence/ingest.py` | Local ingestion: reports on the PC become evidence records in a local ledger. |
| `tools/hero_evidence/templates.py` | Makes a new manifest from an acceptance template. |
| `tools/hero_evidence/blender_report.py` | Blender export report contract: builds, checks and writes `ziptide.blender_export_report/1`. |
| `tools/art_pipeline/blender_export_report.py` | Runs in Blender: reimports an exported FBX/GLB, measures it and writes the report (`BLENDER_EXPORT_REPORT.md`). |
| `docs/project_art_plan/hero_evidence_policy.json` | Stages, lanes, reviewers, devices, evidence kinds, tier and motion rules, Terry's decisions. |
| `docs/project_art_plan/hero_assets/*.hero.json` | One manifest per hero asset. |
| `docs/project_art_plan/hero_templates/*.template.json` | Ship, vehicle, weapon, suit, machinery, creature and companion templates (`HERO_ACCEPTANCE_TEMPLATES.md`). |
| `docs/project_art_plan/LEVEL_QUALITY_CHECKLIST.md` | Reusable level-quality checklist (`hero_templates/level.template.json`). |
| `tools/tests/test_hero_evidence_gate.py` | Unit tests, run by CI with the other `test_*_gate.py` suites. |
| `tools/tests/test_blender_export_report_gate.py` | Export report contract and ingestion tests; the producer tests run only where `bpy` imports. |
| `tools/tests/fixtures/hero_evidence/spike_stalker_v01_pilot13.hero.json` | Frozen SpikeStalker v01 rejection, kept as a regression test. |

The gate is not wired into fast preflight for now; CI runs its unit tests.

Reused, not rebuilt: `tools/reference_plate.py` (PNG reading and concept-versus-render plate
metadata), `docs/project_art_plan/mk2_room_socket_manifest.json` (ship rooms, sockets, reach and
clearances, pulled in by reference), the Quest budget in `QUEST_ART_AUDIO_PERFORMANCE_BUDGET.md`,
and the stage order of `CONCEPT_TO_BUILT_PIPELINE.md`.

## How it works

### Stages

`contract → concept → geometry → rig → appearance → animation → gameplay → performance → acceptance`

Every source and every requirement sits in one stage. A requirement depends on the sources at its
own stage and every earlier stage, unless it lists `dependsOn`. So a new animation pack makes the
locomotion, performance and headset evidence stale, but leaves the geometry budget and the socket
audit current.

### Manifest

```json
{
  "schemaVersion": 1,
  "assetId": "spike_stalker",
  "displayName": "SpikeStalker",
  "tier": "C",
  "version": 1,
  "sources": [
    {"id": "concept_hero", "stage": "concept", "path": "concepts/x/hero.png", "sha256": "..."},
    {"id": "mesh", "stage": "geometry", "location": "external", "path": "art_intake/x/mesh.fbx", "sha256": "..."}
  ],
  "requirements": [
    {"id": "geometry.budget", "stage": "geometry", "kind": "metrics", "owner": "asset_production",
     "title": "Inside budget", "params": {"checks": [{"metric": "tris.lod0", "max": 20000}]}}
  ],
  "evidence": [],
  "evidenceLedger": "optional/path/to/x.evidence.json"
}
```

- **Sources** are pinned by SHA-256. Repo sources are re-hashed on every check. External sources
  (PC-side FBX, prefabs outside git) are re-hashed when `--asset-root` points at the folder that
  holds them, for example `--asset-root C:\Ziptide` on the PC; in CI they are trusted as pinned.
- **Requirements** name a `kind`, an owning lane, and `params`. `accepts` narrows which evidence
  kinds can satisfy it; without it the kind's default list applies.
- **Params references.** Any params value can be `{"from": {"path", "pointer", "where", "pluck"}}`
  to read another repo JSON file. The ship's helm sockets, room ids, reach band and clearances come
  from `mk2_room_socket_manifest.json` this way, so there is one source of truth. The resolved
  values feed the requirement hash, so editing the room manifest makes the old evidence stale.
- **Evidence** may live in the manifest or in a separate ledger file, so producers can append without
  touching requirements.

### Evidence records

```json
{
  "id": "gameplay.editmode_suite.2026-12-10",
  "requirement": "gameplay.editmode_suite",
  "kind": "unity_editmode_tests",
  "status": "pass",
  "recordedAt": "2026-12-10",
  "recordedBy": "claude-pc",
  "tool": "Unity 6000.2.9f1 EditMode",
  "sourceFingerprint": "...",
  "requirementHash": "...",
  "measurements": {"total": 1720, "passed": 1720, "failed": 0},
  "artifacts": [{"role": "front", "path": "Builds/Reports/x.png", "location": "repo", "sha256": "..."}]
}
```

`status` is `pass`, `fail`, `pending` or `rejected`. Get a correct stub, with both fingerprints
already filled in, from the CLI instead of writing them by hand:

```
python3 tools/hero_evidence_gate.py stub docs/project_art_plan/hero_assets/spike_stalker.hero.json \
    gameplay.locomotion --kind unity_playmode_tests --recorded-by gpt --recorded-at 2026-12-18
```

Evidence kinds and what each must carry (from the policy):

| Kind | Authority | Must carry |
| --- | --- | --- |
| `concept_sheet`, `reference_plate`, `unity_capture` | artifact | artifacts with sha256 |
| `dcc_measurement`, `unity_import_audit`, `blender_export_report` | measurement | `tool` |
| `unity_editmode_tests`, `unity_playmode_tests` | automated | `tool`, counts |
| `forge_route_report` | automated | `tool`, `method`, `routeCardId`; the method must be one `forge_level_evidence.json` allows for that area |
| `device_capture` | device | `device`, `build` |
| `device_perf_capture` | device | `device`, `build`; expires after 30 days |
| `human_verdict` | human | `reviewer`, `aspect`, `statement` |

### Outcomes and verdicts

For each requirement the newest admissible record decides:

| Outcome | Meaning |
| --- | --- |
| `SATISFIED` | Current record passes its validator. |
| `MISSING` | Nothing recorded. |
| `PENDING` | Recorded as in progress. |
| `STALE` | Sources, requirement, an artifact file, or the record's age changed since it was taken. |
| `INSUFFICIENT` | Records exist but none can count: wrong kind, reviewer not allowlisted, malformed, numbers not given (a pass with no counts, FPS averages without frame timing), or it rests on placeholder sources. |
| `FAILED` | The record says fail, or a claimed pass fails its own numbers. |
| `REJECTED` | A person rejected it, and nothing has changed since. |

An asset is **accepted** only when every requirement is satisfied, **rejected** when any is failed
or rejected, and **incomplete** otherwise.

Three rules carry the SpikeStalker lesson:

1. **Kinds have authority.** A human-acceptance requirement accepts only `human_verdict` from an
   allowlisted reviewer (`terry`). 1,720 passing tests offered as likeness proof are refused by name.
2. **A rejection sticks to its sources.** A later pass with the same source fingerprint is still
   `REJECTED`: change the asset before asking again. A person's or a device's rejection is not made
   stale by editing the requirement or by age, only by new sources.
3. **Downstream passes over open upstream are flagged.** `DOWNSTREAM_PASS_OVER_OPEN_UPSTREAM` warns
   when, for example, gameplay tests pass while the concept and geometry are unproven.

Tier rules (policy `tierRules`) make sure a tier C or B+ hero manifest covers the stages it must,
declares at least one human acceptance taken on a headset, and says how it moves (`motion`). Tier C
must also prove Quest performance with real frame timing.

### Decisions Terry set (2026-12-17)

Recorded in the policy's `decisions` block:

| Decision | Value | Where the checker uses it |
| --- | --- | --- |
| Quest 3S baseline | 72 FPS sustained | `frame_timing` requirement, required |
| Enhanced target | 90 FPS | `frame_timing` requirement, optional (reported) |
| Primary cockpit reach | 0.55–0.95 m | `reachMeters` on hand-reached sockets |
| Secondary ray-accessible reach | up to 1.15 m | `rayReachMeters` on pointed-at sockets |
| SpikeStalker triangles | 14,500 max | `geometry.budget`, ratified |
| Other budgets | provisional | marked `provisional`, printed as "provisional numbers" |

### Moving assets need animation proof

Every manifest says `motion`: `static`, `animated` or `vehicle`. The policy's `motionRules` then
require, for `animated`, a `clip_set` requirement and a headset verdict on movement, and for
`vehicle`, a `clip_set` and a headset verdict on movement, in flight or handling. A manifest that is
missing one fails with `MOTION_ANIMATION_REQUIRED` or `MOTION_ACCEPTANCE_REQUIRED`. The `clip_set`
kind checks clip names, which must loop, and a minimum length in frames.

### Frame timing, not FPS averages

The `frame_timing` requirement kind accepts only device captures that carry per-frame statistics:
frame count, duration, p50/p95/p99/max frame time and dropped frames (missed refreshes). Its record
must include the raw per-frame file as an artifact with role `frame_times`, and the checker recomputes
the statistics from that file and refuses a record whose numbers do not match. A record with only
`fpsAverage` is `INSUFFICIENT`. Defaults: 72 Hz, at least 60 s, p95 within 5% of the refresh
interval, p99 within 1.5 times it, at most 1% dropped frames. These thresholds are provisional.

### Placeholders never pass

A source marked `placeholder: true`, or with an obviously fake hash (the empty-file hash, one or two
repeated characters, a short repeating pattern), is a placeholder. Evidence that rests on a
placeholder is `INSUFFICIENT` even if it says pass, and an asset with any placeholder source is never
accepted (`PLACEHOLDER_BLOCKS_ACCEPTANCE`). `local --pin` replaces placeholders with real hashes.

## Running it

```
python3 tools/hero_evidence_gate.py                          # check every *.hero.json
python3 tools/hero_evidence_gate.py check --manifest X.hero.json --json-report Builds/Reports/hero.json
python3 tools/hero_evidence_gate.py check --require-accepted spike_stalker   # promotion gate
python3 tools/hero_evidence_gate.py fingerprint X.hero.json rig.sockets      # which sources it rests on
```

Exit codes: 0 structure fine, 1 operational error, 2 validation failed (structure errors, an
`expectVerdict` mismatch, or `--require-accepted` not met). An asset that is merely incomplete does
not fail the default check; use `--require-accepted` at promotion time. `check --ledger X` (repeatable)
adds a local ledger's records to the check.

## Checking a local asset in one command

The models stay on the PC. On the machine that holds them:

```
python3 tools/hero_evidence_gate.py local spike_stalker --asset-root C:\Ziptide --recorded-by gpt
```

It reads every report in the asset's inbox, hashes every file it cites, writes evidence records to a
local ledger and prints the verdict. Only hashes, numbers and relative paths go into the ledger;
nothing is copied or uploaded. The last line is machine-readable:

```
HERO_EVIDENCE_LOCAL_VERDICT spike_stalker=INCOMPLETE exit=3
```

Exit codes: 0 accepted, 3 incomplete, 2 rejected or invalid, 1 could not run.

Options: `--inbox` (default `<asset-root>/Builds/HeroEvidence/<assetId>/`), `--ledger` (default
`ledger.hero-evidence.json` in the inbox), `--pin` (write the real source hashes into the manifest
and drop placeholder flags; the manifest is the only repo file it changes), `--json-report`,
`--today`. The inbox must be outside the repository or in a folder git ignores (the default
`Builds/HeroEvidence/` is ignored), so evidence inputs cannot be committed by accident. That lets a
checkout that also holds the art, such as `C:\Ziptide-gpt`, be its own asset root.

### Inbox layout and inputs

| Path in the inbox | Input | Becomes |
| --- | --- | --- |
| `unity/*.xml` | Unity Test Runner NUnit 3 XML, EditMode or PlayMode (from the `testmode` attribute or the file name) | test-suite records |
| `blender/*.json` | Blender export report, schema `ziptide.blender_export_report/1` | measurement records |
| `forge/*.json` | Game Forge V2 route report, schema `ziptide.forge_route_report/1` (`FORGE_V2_EVIDENCE_CONTRACT.md`) | one measurement record per counted level area |
| `visual/*.json` | `tools/reference_plate.py` metadata, with the SVG beside it | reference plate records |
| `visual/captures/*.png` | Unity captures; the file name is the role (`front.png`) | capture-set records |
| `quest/*.csv` + same-name `.json` | Per-frame timing from the headset, plus capture metadata | device perf records |
| `decisions/*.json` | Human decisions, schema `ziptide.hero_decision/1` | human verdict records |
| `asset_hashes.json` | Optional `{"files": {"<path under asset root>": "<sha256>"}}` for sources this PC cannot read | source hashes |

Each requirement says which input proves it with an `ingest` hint, for example
`{"from": "unity_playmode", "categories": ["SpikeStalker.Movement"]}`. A requirement that more than one
producer can answer takes a list of hints (the level template's eight areas take a Game Forge
route report or a PlayMode run). Unity hints pick test cases
by `categories` or `fullnamePrefix`; the newest run with matching cases counts. A test case can report
numbers with NUnit properties named `hero.<metric>` (for example `hero.roomsReached`); JSON values
are parsed. Human-acceptance requirements need no hint: a decision matches by `requirement` id or by
`aspect`.

Blender export report:

```json
{"schema": "ziptide.blender_export_report/1", "tool": "blender 4.2 export_report.py",
 "exportedAt": "2026-12-18T09:00:00Z",
 "file": {"path": "art_intake/spike_stalker/v02/spike_stalker_v02.glb", "sha256": "..."},
 "measurements": {"tris": {"lod0": 14200}, "materials": 2, "bones": 24,
                  "sockets": ["head", "weak_point"],
                  "clips": [{"name": "walk", "loop": true, "frames": 24}]}}
```

The report must name the exact source file and its hash; a report of another export is recorded as
stale. `tools/art_pipeline/blender_export_report.py` writes it (`BLENDER_EXPORT_REPORT.md`). A report
that breaks the contract (placeholder values, absolute paths, a property both measured and
incomplete) is ignored with a note. Properties a report lists under `incomplete` are noted against
each requirement that reads them and stay unmeasured, so that requirement is `INSUFFICIENT`.

Quest capture metadata, beside `quest/<name>.csv` (a `frame_time_ms` column, or a timestamp column
the reader differences; FPS-only files are refused):

```json
{"capture": "baseline_72", "device": "quest3s", "build": "0.9.2-dev", "refreshHz": 72,
 "capturedAt": "2026-12-18T10:00:00Z", "measurements": {"simultaneousCount": 3}}
```

Human decision:

```json
{"schema": "ziptide.hero_decision/1", "aspect": "likeness", "verdict": "accept",
 "reviewer": "terry", "device": "quest3s", "build": "0.9.2-dev",
 "statement": "That's the concept.", "decidedAt": "2026-12-18T11:00:00Z"}
```

`verdict` is `accept`, `reject` or `pending`. Only an allowlisted reviewer counts.

### Staleness of local inputs

An input that declares `sourceSha256` is compared with the current source hashes. Otherwise an input
older than the newest source file it depends on is recorded as stale. Ingested records carry full
UTC times, so a newer input always wins over an older one.

## Body plans, roles and the engineering track

Creatures and companions declare a body plan and use `socket_roles` / `clip_roles`; aliases need a
named reviewer's approval, and engineering evidence can stand while visual acceptance is open
(`dependencyModel: 2`). Full rules: `HERO_SEMANTIC_ROLES.md`.

## Acceptance templates

`hero_evidence_gate.py new --template <class> --asset-id <id> --display-name "<name>"` starts a new
manifest for a ship, vehicle, weapon, suit, machinery, creature, companion or level. See
`HERO_ACCEPTANCE_TEMPLATES.md`.

Each asset's output ends with `next for <lane>` lines naming what each lane owes.

## Lanes

| Lane | Who | Records |
| --- | --- | --- |
| `asset_production` | Claude PC, Antigravity | concept sheets, DCC measurements, import audits, clip sets |
| `gameplay_integration` | GPT | EditMode/PlayMode suites, traversal, collision, helm flow |
| `verification` | Claude cloud | reference plates, capture sets, device perf |
| `acceptance` | Terry | headset verdicts |

Agents may transcribe Terry's headset verdict into a `human_verdict` record, with his words in
`statement`. The checker can enforce the reviewer allowlist but cannot prove who wrote the record;
see open decisions.

## Examples

### SpikeStalker v03 — `spike_stalker.hero.json`, expected **incomplete**

v03 is a mechanical biped (`morphology: ["biped", "mechanical"]`, `dependencyModel: 2`). Its marker
and action contract comes from the body plan plus SpikeStalker's own extras. Terry approved four of
the clip names GPT's export uses on 2026-12-17 (`AimAnticipation` = attack_windup, `Discharge` =
attack_strike, `Settle` = attack_recover, `Hit` = hit_react; recorded with `approvedBy: terry`).
`ANCHOR_MuzzleRightHand` for vfx_windup is still a **proposed** alias. Actions with no clip at all
(alert, run, stun, defeat), the missing `audio_voice` marker and the missing LODs are real failures;
Terry decided on 2026-12-17 to keep them required. The manifest as it stood before the approvals is
frozen at `tools/tests/fixtures/hero_evidence/spike_stalker_v03_proposed.hero.json`.
The v01 headset rejections and the v02 reported records stay in the ledger unchanged. See
`HERO_SEMANTIC_ROLES.md`. The v02 manifest is frozen at
`tools/tests/fixtures/hero_evidence/spike_stalker_v02.hero.json`.

### Pilot 13 regression — `tools/tests/fixtures/hero_evidence/spike_stalker_v01_pilot13.hero.json`, expected **rejected**

SpikeStalker v01 frozen as it failed: 1,720/1,720 EditMode tests passed, the same tests were offered
as likeness proof and refused, and Terry rejected likeness and movement on the headset. Tests make
sure it stays rejected when requirements or policy change, and when a new pass arrives against the
same sources.

### MK2 Architect hero ship — `ship_mk2_architect_hero.hero.json`, expected **incomplete**

A spacecraft with interior traversal, collision and helm requirements:

- `rig.helm` and `rig.room_sockets`: every socket from `mk2_room_socket_manifest.json`, and essential
  controls inside the cockpit reach band.
- `gameplay.interior_traversal`: every room reached, clear height and corridor width at least the
  room manifest's minimums, no blocked segments.
- `gameplay.collision`: primitive colliders only, no hull mesh colliders, no clip-through points, no
  gaps in the walkable set.
- `gameplay.helm_flow`: board, sit, pick a destination, travel only through `TravelCoordinator`,
  player rig never parented to the ship.
- `rig.helm` also checks the ray-accessible displays (navigation, ship status) at up to 1.15 m.
- `animation.moving_parts`: reconfigure, privacy shutters and grabber arm clips (provisional).
- Frame timing at 72 Hz (required) and 90 Hz (reported), a load check, and four headset acceptances
  (berth, cockpit, interior, in flight).

Its concept views are satisfied by the four real keeper PNGs in `concepts/ship_mk2_architect/`.

## Extending it

- **New evidence kind:** add it to `evidenceKinds` in the policy.
- **New requirement kind:** register a validator and add the kind to `requirementKinds`:

```python
from hero_evidence import register_validator

@register_validator("silhouette_iou")
def silhouette_iou(req, evidence, ctx, manifest):
    floor = manifest.resolved_params[req["id"]]["min"]  # params with {"from": ...} already resolved
    iou = evidence.get("measurements", {}).get("iou")
    return [] if iou is not None and iou >= floor else [f"silhouette IoU {iou} below {floor}"]
```

  `req` is the requirement as written in the manifest. A validator returns a list of problems; an
  empty list means the record passes.
- **New asset:** copy a manifest, pin its sources, set `expectVerdict` only for teaching examples.

## Open decisions

1. **Pilot 13.** Terry confirmed on 2026-12-17: SpikeStalker v01's headset rejection. The fixture
   keeps it as history.
2. **Frame-timing thresholds.** 72 and 90 Hz are Terry's; the p95, p99, dropped-frame and 60 s
   duration limits are provisional.
3. **Budgets.** Only SpikeStalker's 14,500 triangles is ratified. Ship, vehicle, weapon, suit and
   machinery budgets, socket lists and clip lists are provisional.
4. **Blender export report producer.** Built (`BLENDER_EXPORT_REPORT.md`). Its summary thresholds are
   provisional. It has run on a synthetic creature only; the first real run is SpikeStalker v03 on
   the PC.
5. **Unity test categories.** Gameplay tests need the categories the manifests name
   (`SpikeStalker.Import`, `.Movement`, `.Combat`; `ShipMk2.Helm`, `.Traversal`, `.Collision`) and
   `hero.*` properties for the numbers.
6. **Verdict authorship.** A decision file is trusted to the reviewer allowlist only; the checker
   cannot prove Terry wrote it. A stronger option is a signed or Terry-committed decision.
7. **Staleness without declared hashes.** Inputs that do not declare `sourceSha256` are judged by
   file times, which a copy can change.
