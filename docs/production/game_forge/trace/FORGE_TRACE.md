# Forge trace: what was made from what

Roadmap item 3 in `docs/research/game_forge_growth/03_ROADMAP.md` (PR #134).

**The question it answers:** "If this story entry, concept sheet, mesh or script changes, what else
has to change, and what has already gone out of date?" `ForgeStaleness` answers that for Forge recipes
inside Unity. This tool answers it across the whole chain, including files made outside Unity
(Nano Banana sheets, Hunyuan/Tripo meshes, Blender exports), using content hashes.

Report only. It never blocks a merge, never regenerates anything, and writes nothing except its own
baseline file. It reads GPT's route cards when they are on the branch, and never writes them.

## How it works

1. **Nodes** come from files already in the repo (the adapters in `tools/forge_trace/sources.py`):

| Adapter | Reads | Node ids |
|---|---|---|
| story catalog | `docs/storyboard/v2/story_world_catalog_v2.json` (producer `tools/story/story_v2_catalog.py`) | `story:system:<id>`, `story:people:<id>`, `story:world:W001` |
| world specs | `docs/worldspecs/*.spec.json` | `spec:ToxicCity` |
| Unity worlds | `Content/Worlds/Packs/*_WorldPack.asset`, `Content/City/Generated/*_Layout.asset` | `unity:pack:ToxicCity`, `unity:layout:W002_DryCistern` |
| concept intake | `docs/project_art_plan/concept_intake_manifest.json` | `concept:artifact_key` |
| keeper sidecars | `docs/project_art_plan/keeper_sidecars/*.json` | `keeper:machine.assembler.mk1` |
| hero manifests | `docs/project_art_plan/hero_assets/*.hero.json` (PRs #123/#124) | `hero:spike_stalker`, `hero:spike_stalker/export_fbx` |
| route cards | `docs/production/game_forge/Wnnn.json` (GPT's, when pushed) | `route:W001` |
| declared links | `trace_links.json` in this folder | anything; used for image-to-3D and Blender chains |

2. **Edges** are the obvious ones: a world depends on its system and people; a spec on its world; a
   pack or layout on its spec (producer `WorldSpecCompiler.cs`) or, with no spec, on its world; hero
   sources chain by stage (concept → geometry → rig → appearance → animation …, from
   `hero_evidence_policy.json`). Scenes named `Wnnn_...` map to that world; others are listed in
   `trace_config.json` (`ToxicCity` → `W001`).

3. **Hashes.** `out` = hash of the node's files (line endings normalised for text, so Windows and CI
   agree), its declared external hashes, and, for catalog entries, only that entry's JSON (so editing
   W005's text doesn't touch W001). `in` = hash of its inputs' `out` plus its producer script.

4. **Status** compares with `trace_baseline.json`:
   - **changed**: the node's own content differs.
   - **stale**: its content is the same but something it was made from changed (an input or its
     producer script). Remake or review it.
   - **may be affected**: further down from a changed or stale node. Once the stale node is remade,
     if its output comes out byte-identical, the ripple stops there (early cutoff).
   - **new** / **removed**.

## Commands

```
python3 tools/forge_trace_gate.py check [--warnings]
python3 tools/forge_trace_gate.py status
python3 tools/forge_trace_gate.py impact story:people:tideborn
python3 tools/forge_trace_gate.py trace unity:prefab:scrapper_hull
python3 tools/forge_trace_gate.py accept                 # after Terry is happy with the current state
python3 tools/forge_trace_gate.py accept --only art:scrapper_hull/mesh
python3 tools/forge_trace_gate.py export > graph.json
python3 tools/forge_trace_gate.py verify-external --asset-root C:\Ziptide    # on the PC
```

## Adding an art chain by hand

Until manifests cover every step, add the steps to `trace_links.json`:

```json
{"id": "art:<asset>/mesh", "kind": "generated_mesh",
 "paths": ["Ziptide/Assets/.../Asset_14k.fbx"],
 "external": [{"path": "art_intake/<asset>/raw.glb", "sha256": "<sha256 of the file>"}],
 "inputs": ["concept:<id>"], "producer": "tools/art_pipeline/<script>.py"}
```

Ids should match the taste ledger's `subjects` so a taste call and the chain it judged line up.

## Starting state (2026-12-29)

137 nodes, no errors. Ten warnings, all for concept and keeper images that were never archived with a
hash (the keeper sidecars already say so). The baseline was accepted at this branch's commit.

## Next steps (not built here)

- Override layers and `_locked` fields so regeneration can't overwrite Terry's hand edits outside Unity
  (the `lockedContentHash` law, applied to JSON and art files).
- Unity side: a `ScriptedImporter` with `DependsOnArtifact` so Unity reimports from changed JSON.
- A blocking mode, only after Terry decides what may run unattended.
