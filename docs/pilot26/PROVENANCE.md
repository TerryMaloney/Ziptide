# Provenance and evidence tiers (Pilot 26)

Pilot 25 passed thousands of automated tests while the headset showed the defects. Two causes:
tests that proved something other than the claim (see `PILOT25_FAILURE_ANALYSIS.md`, pattern P3),
and evidence that could not be tied to the build Terry was holding. This file fixes the second.

Tool: `tools/forge_provenance_gate.py` (tests: `tools/tests/test_forge_provenance_gate.py`).

## 1. Content fingerprint: identify a build without pushing

```
python3 tools/forge_provenance_gate.py fingerprint            # Unity project folders
python3 tools/forge_provenance_gate.py fingerprint --json-out Builds/fingerprint.json
python3 tools/forge_provenance_gate.py manifest > mine.txt    # per-file lines, to diff two machines
```

- SHA-256 over every file in `Ziptide/Assets`, `Ziptide/Packages`, `Ziptide/ProjectSettings`:
  tracked, modified **and untracked** (create-only assets such as `Resources/Vehicles/*.asset`
  and `Content/City/Generated/*.asset` count). Ignored files count only with `--include-ignored`.
- Files are hashed as git would store them (line-ending filters applied), so:
  - the same bytes on GPT's PC and in CI give the same fingerprint;
  - committing a dirty tree later does **not** change it, so a result stamped before push still
    matches after push;
  - reverting an edit restores it.
- The record also says `base_commit`, `branch`, `worktree_dirty` and lists every modified and
  untracked file, so "dirty" is explicit, never hidden.

## 2. Tiers, and the rule that nothing is promoted

| Rank | Tier | What it is | Needs |
|---|---|---|---|
| 0 | `static` | reading source or data (including string-in-file tests) | fingerprint |
| 1 | `simulated` | Python models such as `tools/forge_spatial` fixtures | fingerprint |
| 2 | `editor_execution` | code ran in the Unity editor (EditMode or PlayMode, spatial export) | fingerprint |
| 3 | `rendered` | an image or video rendered from the editor | fingerprint |
| 4 | `packaged_apk` | measured in or from the built APK | fingerprint + APK SHA-256 |
| 5 | `real_headset` | measured on the Quest (logcat, capture, metrics) | APK SHA-256 |
| 6 | `human_visual` | Terry looked and accepted | APK SHA-256 |

A claim (for example `P25-05 sword.orientation`) declares the tier it needs. A result counts for a
claim only if it **names that claim**, is **at or above** the tier, **passed**, and comes from the
**same source fingerprint** (and, from `packaged_apk` up, the **same APK**). A failure from the same
source outweighs any pass (flaky counts as failed). There is no inference from a related claim.

States: `verified`; `verified_local` (same source, but uncommitted: valid for GPT's iteration,
not reproducible by anyone else); `insufficient_tier`; `failed`; `stale` (other source or build);
`unverified`.

## 3. Stamping and checking results

```
# after a run, next to its output file
python3 tools/forge_provenance_gate.py stamp Builds/ForgeSpatial/toxic_city.json \
    --tier editor_execution --claim P25-01.vehicle.cumulative_climb --scene W001_ToxicCity
python3 tools/forge_provenance_gate.py stamp captures/p26/sword.mp4 \
    --tier real_headset --claim P25-05.sword.orientation --apk Builds/Ziptide.apk --device "Quest 3S"

# before relying on them
python3 tools/forge_provenance_gate.py verify Builds/ForgeSpatial/*.json
python3 tools/forge_provenance_gate.py verify captures/p26/*.mp4 --apk Builds/Ziptide.apk --strict
```

- `stamp` writes `<result>.evidence.json` with the result's own SHA-256, the fingerprint, dirty
  flag and file lists, tier, claims, APK hash, scene and device. It refuses to overwrite an
  earlier stamp (history is kept).
- `verify` reports `CURRENT`, `CURRENT-LOCAL` (dirty but same source), `STALE`,
  `BUILD_MISMATCH` or `UNVERIFIABLE` (no stamp, or the result was edited after stamping).
  `--strict` treats `CURRENT-LOCAL` as a failure, for anything going into a PR or an acceptance.
- `judge claims.json` applies section 2 to a list of claims and stamped results.

## 4. What GPT adds to the Unity build (report-only for agents)

These touch the build pipeline, so they are GPT's to make:

1. Before `BuildPipeline.BuildPlayer`, run `fingerprint --json-out` and copy the JSON into
   `StreamingAssets/build_provenance.json`.
2. At boot, log one line: `ZIPTIDE_BUILD fingerprint=<64 hex> dirty=<true|false> base=<commit>`.
   Every logcat then names its source, and `stamp` can check that a log came from the APK it names.
3. After the build, write the APK's SHA-256 beside it (the build session id alone is not enough).
4. The spatial exporter (`SPATIAL_EXPORT_SCHEMA.md`) puts the same fingerprint in its `provenance`.

## 5. Reconciling PRs #123 to #127

| PR | Branch | Keeps | Gap found | Fix with this tool |
|---|---|---|---|---|
| #123 hero evidence checker | `claude/hero-evidence` | hero asset acceptance templates, frame timing parsing | `build` is free text read from capture metadata; an old APK's capture can satisfy a new build | require `real_headset` evidence stamped with `--apk`; checker calls `verify --strict` on each capture |
| #124 Blender export report | `claude/blender-export-report` (stacked on #123) | measured export bounds per hero asset (feeds `interior.scale_vs_design`) | report has no source fingerprint | stamp the report at `static` tier with the asset's claims |
| #125 gameplay verification W001/W002 | `claude/gameplay-verification` | scenario contracts and `ZIPTIDE_GV` record parsing | "provenance" means which test printed a record, not which build or source | stamp each run's output at `editor_execution` (or `real_headset` with `--apk`) |
| #126 Forge V2 doc fixes | `claude/forge-v2-contract-fixes` | W001 is Toxic City, real route card path | docs only; says 30 categories, GPT now has 31 incl. SCALE | update the count when merged |
| #127 lessons gate | `claude/forge-lessons` | lessons validation; `stamp` / `verify-stamp` by commit | dirty checkouts are always `UNVERIFIABLE`, and the dirty check ignores untracked files, so local builds can never be identified and create-only assets are invisible | accept a content fingerprint in the stamp: same fingerprint + dirty = `CURRENT-LOCAL` (shown, not hidden), untracked files counted |

The two `stamp` commands (#127 and this one) should become one: keep #127's command name and
lessons wiring, add this tool's fingerprint fields and tier. I have not edited the #127 branch;
that is a merge decision for Terry and GPT.

## 6. What this does not do

- It does not make a weak test strong. A `static` string check stays `static`, and the
  acceptance matrix will not let it close a `real_headset` claim.
- It does not check that the APK on the headset is the one stamped; the boot log line in
  section 4 is what ties them together.

## Pilot 26 local package binding

BuildAndroid captures a JSON content manifest in Library after scene baking and QA package selection. PilotFingerprint runs the local fingerprint command including ignored Assets. The QA build temporarily imports only the digest as a TextAsset. Cleanup removes that temporary input. RuntimeHealthMonitor reads the packaged digest at startup and logs QA_INPUTS beside the build GUID. The APK SHA-256 is measured after signing. Retain the manifest from the build log as well as the APK hash. Do not substitute a later local tree fingerprint when either regenerated files or restored PlayerSettings differ. The older lessons gate remains conservative with dirty changes.
