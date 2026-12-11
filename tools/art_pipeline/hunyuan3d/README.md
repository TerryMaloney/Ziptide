# Local image-to-3D pipeline (Hunyuan3D-2 + Blender)

How the SLV-01 Scrapper hero hull (`Ziptide/Assets/Ziptide/Ship/Art/Scrapper/`) was made on Terry's PC
(RTX 3060 12 GB) on 2026-12-11. Everything runs locally; nothing is uploaded.

## Install (once, on Terry's PC)
| What | Where |
|---|---|
| Hunyuan3D-2 code + Python 3.11 venv | `C:\ZiptideAI\repos\Hunyuan3D-2` (`.venv`) — on the NVMe; D: is a USB drive and too slow for Python |
| Model weights (`tencent/Hunyuan3D-2mv`, `tencent/Hunyuan3D-2`, ~97 GB) | `D:\ZiptideAI\models` (set `HY3DGEN_MODELS` to it) |
| Blender 5.3.1 portable | `D:\ZiptideAI\tools\blender-5.3.1-windows-x64` |
| Pinned libs that load the 2025 weights | `torch 2.14.1+cu130`, `transformers==4.49.0`, `diffusers==0.33.1`, `huggingface_hub 0.36` (transformers 5.x renamed the DINOv2 layers and cannot load the checkpoint) |

**License:** Hunyuan3D is under the *Tencent Hunyuan Community License*, not standard open source. It
excludes use in the EU, UK and South Korea. Read it before shipping generated assets in a store build.

## Steps (Scrapper example)
1. `prep_scrapper_views.py <repo> <views_dir>` — cuts the four panels from the ortho sheet, removes the
   blueprint background, mirrors front/back so the claw stays on PORT in every view (the sheet disagrees
   with itself), writes square RGBA views + the hero image.
2. `run_scrapper_trials.ps1` — waits until the GPU has ~7 GB free (other projects' Ollama models share
   the card; it stops nothing), then runs `gen_shape.py` for 4-view, 3-view and single-image variants.
   ~3-4 min each, 5.7 GB peak. The 4-view multiview result was the most faithful.
3. `blender -b --factory-startup -P blender_preview.py -- <mesh.glb> <out.png>` — 4-view turnaround to judge.
4. `scrapper_cleanup.py -- <raw.glb> <out_dir> 14000 30000` — drops floating specks, scales to the hull
   length (12.3 m, the primitive hull's measured bounds), ground-aligns, decimates, exports FBX + GLB.
5. xatlas unwrap (in the venv: `trimesh` + `xatlas`, 2048 px, padding 6) → `scrapper_hull_14k_xatlas.obj`.
   Blender's own smart-unwrap shattered the reduced mesh into thousands of islands; xatlas gave 1,224
   charts at 75% use.
6. `scrapper_bake.py -- <raw.glb> <xatlas.obj> <out_dir> 2048` — bakes tangent normal (from the 942k
   generation) and AO on the GPU (Cycles/OptiX), exports the UV'd FBX.
7. In Unity: FBX + maps into `Ship/Art/...`, URP Lit material, prefab; `ShipHullKitLibrary` registers it
   with the ART REGISTRY and `ShipHullBuilder` fits it over the primitive graybox (colliders + ShipRefit
   skeleton stay; primitive renderers are disabled).

## Not done yet
- Painted albedo (Hunyuan3D-Paint needs the CUDA toolkit to build its rasterizer extension).
- Claw and legs as separate moving parts (today they are part of the one hull mesh).
