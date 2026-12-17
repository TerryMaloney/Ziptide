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
| `tools/hero_evidence_gate.py` | CLI: `check`, `fingerprint`, `stub`. Runs in fast preflight. |
| `tools/hero_evidence/core.py` | Manifests, fingerprints, staleness, verdicts. |
| `tools/hero_evidence/validators.py` | One validator per requirement kind. |
| `docs/project_art_plan/hero_evidence_policy.json` | Stages, lanes, reviewers, devices, evidence kinds, tier rules. |
| `docs/project_art_plan/hero_assets/*.hero.json` | One manifest per hero asset. |
| `tools/tests/test_hero_evidence_gate.py` | Unit tests, run by CI with the other `test_*_gate.py` suites. |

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
| `dcc_measurement`, `unity_import_audit` | measurement | `tool` |
| `unity_editmode_tests`, `unity_playmode_tests` | automated | `tool`, counts |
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
| `INSUFFICIENT` | Records exist but none can count: wrong kind, reviewer not allowlisted, malformed. |
| `FAILED` | The record says fail, or a claimed pass fails its own numbers. |
| `REJECTED` | A person rejected it, and nothing has changed since. |

An asset is **accepted** only when every requirement is satisfied, **rejected** when any is failed
or rejected, and **incomplete** otherwise.

Three rules carry the SpikeStalker lesson:

1. **Kinds have authority.** A human-acceptance requirement accepts only `human_verdict` from an
   allowlisted reviewer (`terry`). 1,720 passing tests offered as likeness proof are refused by name.
2. **A rejection sticks to its sources.** A later pass with the same source fingerprint is still
   `REJECTED`: change the asset before asking again.
3. **Downstream passes over open upstream are flagged.** `DOWNSTREAM_PASS_OVER_OPEN_UPSTREAM` warns
   when, for example, gameplay tests pass while the concept and geometry are unproven.

Tier rules (policy `tierRules`) make sure a tier C or B+ hero manifest covers the stages it must,
and declares at least one human acceptance taken on a headset.

## Running it

```
python3 tools/hero_evidence_gate.py                          # check every *.hero.json
python3 tools/hero_evidence_gate.py check --manifest X.hero.json --json-report Builds/Reports/hero.json
python3 tools/hero_evidence_gate.py check --require-accepted spike_stalker   # promotion gate
python3 tools/hero_evidence_gate.py fingerprint X.hero.json rig.sockets      # which sources it rests on
```

Exit codes: 0 structure fine, 1 operational error, 2 validation failed (structure errors, an
`expectVerdict` mismatch, or `--require-accepted` not met). An asset that is merely incomplete does
not fail the default check, so the gate can run in preflight while assets are in progress; use
`--require-accepted` at promotion time.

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

### SpikeStalker (negative example) — `spike_stalker.hero.json`, expected **rejected**

Records exactly what is known: 1,720/1,720 EditMode tests passed; the same tests were offered as
likeness proof and are refused; Terry rejected likeness and movement on the headset. Everything else
(concept views, reference plate, budget, rig, sockets, captures, clip set, locomotion, Quest perf) is
missing. The sources are **placeholders**: no SpikeStalker files are on GitHub, so the hashes are
labelled placeholders until the PC session pins the real ones.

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
- Quest performance sub-budget and four headset acceptances (berth, cockpit, interior, in flight).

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

1. **Frame-rate floor.** Repo docs bind 72 fps; other notes mention 90. The examples use 72.
2. **Cockpit reach band.** `mk2_room_socket_manifest.json` says 0.55–0.95 m,
   `DEVICE_GATE_PRODUCTION_PACK.md` says 0.55–1.15 m. The checker follows the JSON.
3. **Budgets are proposed.** Ship numbers come from the hero ship production packet, creature
   numbers from the creature pipeline handoff; neither is ratified.
4. **SpikeStalker real sources.** The PC session needs to pin the real concept, mesh and prefab
   hashes, and the headset model used for Terry's verdict.
5. **Verdict authorship.** A transcribed `human_verdict` is trusted to the reviewer allowlist only.
   A stronger option is a signed or Terry-committed record.
