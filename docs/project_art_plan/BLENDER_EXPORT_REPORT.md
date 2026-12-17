# Blender export report

`tools/art_pipeline/blender_export_report.py` measures an exported creature or asset file inside
Blender and writes a report that `tools/hero_evidence_gate.py local` reads (schema
`ziptide.blender_export_report/1`, see `HERO_EVIDENCE_SYSTEM.md`). It measures the file Unity will
import, by reimporting it into an empty scene, never the original `.blend`.

The rule it keeps: every property is either measured on that reimport or listed under
`incomplete` with the reason. It never writes a default, a guess or a placeholder. The checker reads
anything not measured as `INSUFFICIENT`, so a gap keeps the asset open instead of passing it.

## Running it

Blender 5.3.1 (the PC's version; tested here with the `bpy` 5.3.1 module):

```
blender -b --factory-startup -P tools/art_pipeline/blender_export_report.py -- \
    --file <asset root>/art_intake/<asset>/<version>/<file>.fbx \
    --asset-root <asset root> \
    --asset-id <manifest assetId> \
    --manifest docs/project_art_plan/hero_assets/<asset>.hero.json --source-id <source id> \
    --recorded-by <lane or agent>
```

Without `--out`, the report goes to `<asset root>/Builds/HeroEvidence/<asset-id>/blender/<file stem>.json`,
the inbox `local` reads. Then run `python tools/hero_evidence_gate.py local <asset-id> --asset-root <asset root>`.

Export and measure in one go, with the repo's Unity FBX settings (forward -Z, up Y, unit scale
applied, no leaf bones, every action baked as a take):

```
blender -b --factory-startup -P tools/art_pipeline/blender_export_report.py -- \
    --blend <scene>.blend --export-fbx <asset root>/art_intake/<asset>/<version>/<file>.fbx --asset-root <asset root> ...
```

| Option | Use |
| --- | --- |
| `--file` | The exported `.fbx`, `.glb` or `.gltf` to measure. Must be under `--asset-root`. |
| `--blend`, `--export-fbx` | Export from a scene first, then measure the new file. |
| `--asset-root` | Folder the manifest's source paths are relative to (the PC checkout or art folder). |
| `--manifest`, `--source-id` | Check the file is the one that manifest source names. Exit 2 and a `MANIFEST_MISMATCH` line if not; the report is still written. |
| `--texture`, `--source` | Extra files to hash into the report (textures not linked in the file, concept sheets). |
| `--socket-prefix` | Prefix of socket empties, stripped from their names (default `socket_`). |
| `--bone-sockets` | Also count bones named with the prefix as sockets. |
| `--forward-socket` | Socket that marks the front (default `head`, then `gaze`). For `ANCHOR_` naming pass the full name, e.g. `ANCHOR_HeadLook`. |
| `--collider-prefix` | Prefix of collision meshes (default `COL_` and `UCX_`; repeat to replace). They are listed as markers under their full names and left out of all render counts. |
| `--moving-part` | A part that must be its own object or bone (repeat). Without it, `movingPartsSeparate` stays incomplete. |
| `--clip-step` | Sample every Nth frame (default 1: every frame). |
| `--no-self-intersection` | Skip the triangle overlap test (slow on dense meshes); those fields become incomplete. |
| `--ground-tolerance`, `--in-place-drift` | Summary thresholds (provisional defaults 0.01 m and 0.02 m). |
| `--recorded-by` | Who ran it, written into `producer.recordedBy`. |

Exit codes: 0 report written, 1 could not run, 2 report written but the file is not the manifest's
source. The last line is machine-readable:
`BLENDER_EXPORT_REPORT WROTE <path> measured=<n> incomplete=<n> exit=<code>`.

## What it measures

All on the reimported file, Blender world axes (Z up, metres):

| Property | What | Checked by |
| --- | --- | --- |
| `triangles`, `vertices`, `meshObjects` | Totals | |
| `tris.lod0` … `tris.lodN`, `lodGroups` | Triangles per LOD group (`*_LOD<n>` names; all meshes are lod0 when there are none). Missing LODs are incomplete. | `metrics` (`tris.lod0`) |
| `materials`, `materialNames`, `emptyMaterialSlots` | Distinct materials used | `metrics` |
| `textureMaxPx`, `textures` | Largest side of the readable textures | `metrics` |
| `boundsMeters`, `heightMeters`, `originAtFeet` | Rest-pose bounds; lowest point on the ground and origin inside the footprint | `metrics` |
| `forwardAxisBlender`, `forwardAxis` | Footprint centre to the forward socket. Unity axes are derived for FBX only. | `metrics` (`forwardAxis`) |
| `movingPartsSeparate` | Every `--moving-part` is its own object or bone | `metrics` |
| `armatures`, `bones`, `boneNames` | Skeleton contents | `metrics` |
| `skinnedMeshRenderers`, `maxInfluences`, `verticesOverFourInfluences`, `unweightedVertices` | Skinning | `metrics` |
| `skeleton` | Per armature: object rotation and scale, root bone, its rest direction | |
| `fileAxes` | Up, front and unit scale the FBX file declares | |
| `sockets`, `socketParents` | Socket names and what each hangs from (`bone:<name>`, `object:<name>`, `scene_root`) | `sockets` |
| `clips` | Per take: frames, fps, duration, animated tracks and bones, loop seam, `loop`, root motion | `clip_set` |
| `rootMotion` | Largest root travel; clips with root motion and clips in place | `metrics` (`rootMotion.*`) |
| `clipping` | Every sampled frame of every clip: deepest point below the ground plane, triangle pairs passing through each other compared with the rest pose. Per-frame numbers are in `detail.clippingFrames`. | `metrics` (`clipping.*`) |

`loop` describes the animation data: the jump from the last frame back to the first is no bigger than
1.5 times the largest step inside the clip, root travel removed. Unity's own Loop Time flag is a
separate import setting; the Unity import audit checks it.

`forwardAxis` uses the rule both FBX importers follow (Blender `(x, y, z)` arrives in Unity as
`(-x, z, -y)`, so Blender -Y is Unity +Z). It is listed under `derived` with that rule. The Unity
import audit (`SpikeStalker.Import` or the asset's own category) is what confirms it inside Unity.

Blender's FBX importer can join a bone to its parent, and Blender then ignores that bone's animated
translation; Unity does not. The script unjoins every bone after import (rest pose unchanged) so the
clips play the way Unity plays them, and says so in `reimport.note`.

## What stays incomplete until someone measures it

- **Textures**, when no image texture is linked in the file and none is given with `--texture`.
- **LOD1 and LOD2**, when the file has no `*_LOD1` / `*_LOD2` objects.
- **`movingPartsSeparate`**, until the parts are named with `--moving-part`.
- **`forwardAxis`** for GLB files (the Unity side of glTF import is not FBX's rule).
- **Self-intersection** with `--no-self-intersection`.
- **Reach bands** (`reachMeters`, `rayReachMeters`): Unity-side, from the import audit.
- Anything Unity decides at import (Loop Time, root motion baking, avatar setup), and everything a
  person judges on the headset.

## Thresholds

The summary thresholds in the report (`thresholds`) are provisional and marked so. The report itself
passes or fails nothing; the hero manifest's requirements do. Only SpikeStalker's 14,500 triangles is
ratified.

## What runs where

- **CI** runs `tools/tests/test_blender_export_report_gate.py` without Blender: the report contract,
  the axis, loop, root-motion and clipping maths, and how `local` reads producer reports.
- **Anywhere Blender's Python is importable** (`pip install bpy==5.3.1`, or Blender's own Python) the
  same file also runs the producer on a synthetic creature
  (`tools/tests/fixtures/blender_export_report/build_fixture_creature.py`): export, reimport, then
  check triangles, forward axis, sockets, loops, root motion and a clip that dips through the floor.
  CI skips these five tests.
- **Only the PC** can measure the real exports (SpikeStalker, Skiff), because the files live there.
